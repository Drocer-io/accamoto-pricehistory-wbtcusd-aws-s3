# Feature requests 0001–0007: resolution record

- **Date:** 2026-12-19
- **Project:** #0002
- **Owner:** Karolin Pinnecke
- **Source:** Drocer roadmap #4401–#4406 resolution report, 19 December 2026

## Resolved

The Drocer developer team delivered all six requests in the build dated 19 December 2026 and the
owner accepted the six handover reviews (reviews `RV-4401-01-01` through `RV-4406-01-01`, accept
statement "I accept all pending reviews").

| Request | Resolution | How the project uses it |
| --- | --- | --- |
| 0001 S3/Parquet | Anonymous public S3 + streaming Parquet reader | `src/source.drocer` and the local reader wrapper in `src/backfill.drocer` / `src/daily.drocer` |
| 0002 progress metadata | `progress(stage, completed, total, item)` with host ETA/rate | progress per date in the backfill and daily jobs |
| 0003 kebab command | Kebab and snake command names | `drocer run export-wbtc-ohlc` and `export_wbtc_ohlc` both resolve |
| 0004 filesystem | `std/fs` members and command/job host | nested `config.json` read; `--out` atomic file writes |
| 0005 nested JSON | Imported nested models and seed state isolation | nested config model; seeded export tests use nested decode |
| 0006 table namespace | Root modules use `<root>.<table>` | `wbtc_price_history.candle`; migration runbook |

The project also adopted nested config JSON, removed the flat-config workaround and removed the
table-namespace helper comment. The installed version banner is still
`0.7.0.preview (build 20261128-0)`; feature detection uses `drocer info capabilities --json`.

## Open

[0007](0007-parquet-typing-and-job-integration.md): the official `std/parquet` API emits W8201
under a strict project (the `[quality] allow` list does not suppress a typechecker warning) and the
`#[derive(Parquet)]` marker is not retained when the shape is used from an importing module
(E4904). The keyword `job` form also does not see module-level imports while `progress` is
only available in that form. The project uses a local typed `net.parquet_*` wrapper, local shape
markers and module helpers for the workaround. The upstream fix remains wanted; no ingestion was
implemented in another language under SO-0001.

## Known limits carried forward

- The AWS public-bucket integration test is env-gated; offline tests use the checked-in synthetic
  `logs.parquet` fixture.
- The real-date sample is recorded in [docs/golden-sample.md](../golden-sample.md).
- Time zones are UTC-only in Drocer; Europe/Berlin is owned by the systemd timer.
