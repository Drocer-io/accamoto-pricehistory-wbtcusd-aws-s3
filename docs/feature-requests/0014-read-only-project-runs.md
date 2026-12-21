# Feature request 0014: Read-only project run commands while a writer holds the data directory

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** was blocking the primary JSON export during the multi-day backfill
- **Status:** Resolved for the target on the 21 December 2026 build
- **Drocer:** 2026-12-21 build, SHA-256
  `4a952558cfffb8875f8c6469a2daecd3d0b32e8b7afd043f7bb43c47ce3d3eed`

## Summary

Batch #4418 allows the read-only **CLI** commands to inspect a committed snapshot while a writer
holds the data directory; `drocer list tables` works during the backfill. The project's read-only
`export-wbtc-ohlc` command (`#[read]`, JSON export) still fails with `E0703` in the same state.

## Evidence

With the dev backfill holding `.drocer/data/dev`:

```text
$ drocer list tables
... wbtc_price_history.candle ... 204 records
$ drocer run export-wbtc-ohlc --grant fs
error[E0703]: data directory `.../.drocer/data/dev` is locked by another process
```

The command is declared `#[read]`; it reads `config.json`, the candle table and the host clock, and
writes only stdout or an explicitly requested output file. It performs no store write.

## Requested

- Extend the #4418 read-only snapshot access to project `run` entries whose data effects are
  read-only (or to the project export command class), so the operator can export the current table
  while the backfill runs.
- Keep write runs and write effects exclusive. The reader should use the committed snapshot and not
  repair or advance the writer's directory.
- This is the project's primary JSON API; the current backfill is expected to run for roughly three
  days, so the export is unavailable for that period.

`drocer export record` handles individual records but is not a substitute for the project's
documented export command.

## Resolution

The 21 December 2026 build makes read-only project `run` entries snapshot-safe. With the dev
backfill holding `.drocer/data/dev`,
`drocer run export-wbtc-ohlc --grant fs,net --from 2020-07-01 --to 2020-07-01` returned the export
without waiting for the writer. The command's table read enters through the object-store host, so
it needs `net` as well as `fs`; writes remain exclusive. The target's export instructions now use
`--grant fs,net`.
