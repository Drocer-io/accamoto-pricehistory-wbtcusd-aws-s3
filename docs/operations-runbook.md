# Operations runbook

This runbook covers the single always-on host deployment of batch `#0002`: setup, the initial
backfill, the daily update, the systemd timer, failure handling, the table-namespace migration and
the export. Commands run from the repository root. The Drocer binary must be the 21 December 2026
build with the #4410–#4422 changes and the follow-up extension-method and read-only project-run
fixes; check with `drocer info capabilities --json`, not the version banner.

## Prerequisites

- A persistent data directory, for example `/var/lib/wbtc-ohlc`.
- A Drocer production profile in `drocer.toml`:

  ```toml
  [data.profiles.prod]
  dir = "${DROCER_DATA}"
  mode = "production"
  ```

- `DROCER_DATA` pointing at that directory.
- The systemd `WorkingDirectory` is the project checkout. Project runs default the read root to that
  canonical current directory; set `DROCER_FS_READ_ROOTS` only when extra roots are needed.
- `DROCER_FS_WRITE_ROOTS` containing the checkout only if `export-wbtc-ohlc --out` is used.
- Network access to the public `aws-public-blockchain` S3 bucket in `us-east-2`. No credentials are
  used or required.
- A secret `WBTCO_ALERT_WEBHOOK` in `/etc/wbtc-ohlc.env` if webhook alerts are wanted.

The project source is readable at `/opt/accamoto-pricehistory-wbtcusd-aws-s3` in the unit examples;
adjust all paths to the host.

## First start

```sh
export DROCER_DATA=/var/lib/wbtc-ohlc
for file in src/*.drocer tests/*.drocer seeds/*.drocer; do
  drocer check --strict "$file"
  drocer lint --profile strict "$file"
done
drocer test
```

The backfill and the daily job both need `--grant fs,net`. The export needs `--grant fs,net`: `fs`
for the configuration read and any `--out` target, and `net` for the project table read through the
object-store host.

## Initial historical backfill

```sh
export DROCER_DATA=/var/lib/wbtc-ohlc
drocer --profile prod run backfill --grant fs,net
```

The job starts at `backfill_start_date` from `config.json` (2020-05-01), which is the lower bound
for finding the earliest qualifying trade, and ends at the previous UTC day. It processes one UTC
date at a time and skips dates with no qualifying swaps. Progress is written to the log stream with
the current date, percent, elapsed, rate and ETA; for example:

```text
backfill: 40% (940/2349) item=2026-01-01 elapsed=12.0s rate=78.3/day eta=18.0s
```

The job keeps its durable cursor in the job checkpoint key `"done"` (the last completed UTC date).
It can be interrupted and reruns from the next date. `--restart` clears the job checkpoint and starts
from the configured date again. An interrupted date is not written to the candle table; it is
processed again. A source failure leaves the day pending and the job stops with a warning; rerun the
job, or investigate the source and resume. The backfill has no per-batch cursor: a date is the unit
of completion and of resume.

The backfill writes only dates with qualifying WBTC/stablecoin swaps. The source logs are filtered
to the ten configured pools before swap decoding. The source has no predicate pushdown; the eight
required columns are projected and the Parquet page stream is read in batches.

## Daily update

```sh
export DROCER_DATA=/var/lib/wbtc-ohlc
drocer --profile prod run daily_update --grant fs,net
```

With no argument the job targets the previous UTC day. It recomputes that day and the previous
`correction_window_days - 1` days (six days for the configured seven-day window), upserting each
candle with fresh provenance. A manual repair can target a date:

```sh
drocer --profile prod run daily_update --grant fs,net -- 2020-05-05
```

The target date is the end of the correction window. A missing S3 object or a source/Parquet error
leaves that day without a new candle; the job logs a warning and returns. Its checkpoint key
`"failures"` counts consecutive runs with an unavailable day. The third consecutive failed run
panics, which makes the systemd service fail and run `wbtc-ohlc-alert.service`. A fully successful
run resets the counter to zero.

The 7-day window is the project's correction policy. It re-reads S3 rather than patching candles in
place from a price feed.

## systemd installation

The units are in [ops](../ops). They use `WorkingDirectory=/opt/accamoto-pricehistory-wbtcusd-aws-s3`
and `/usr/local/bin/drocer`; edit those paths for the host.

```sh
sudo cp ops/wbtc-ohlc-daily.service ops/wbtc-ohlc-daily.timer ops/wbtc-ohlc-alert.service /etc/systemd/system/
sudo cp ops/alert.sh /opt/accamoto-pricehistory-wbtcusd-aws-s3/ops/alert.sh
sudo install -m 0600 /dev/null /etc/wbtc-ohlc.env   # add WBTCO_ALERT_WEBHOOK=...
sudo systemctl daemon-reload
sudo systemctl enable --now wbtc-ohlc-daily.timer
systemctl list-timers wbtc-ohlc-daily.timer
```

The timer uses `OnCalendar=*-*-* 02:00:00 Europe/Berlin` and `Persistent=true`. The installed Drocer
scheduler is UTC-only and is not used for this schedule. At 02:00 Europe/Berlin the previous UTC day
is complete, so the default target is correct in both CET and CEST. The spring-forward day has no
02:00 local time; `Persistent=true` catches the missed run after the clock change. `systemd-analyze
calendar '*-*-* 02:00:00 Europe/Berlin'` validates the expression on a Linux host; the project was
authored on a macOS host where that tool is unavailable.

The units grant `fs` (configuration) and `net` (S3 and the project store). The alert hook runs only
after a failed service run. It writes through `logger` and posts to `WBTCO_ALERT_WEBHOOK` when that
secret is set; the three-run threshold is enforced by the job's checkpoint, not by the alert
script.

Logs:

```sh
journalctl -u wbtc-ohlc-daily.service -n 200 --no-pager
journalctl -u wbtc-ohlc-alert.service -n 50 --no-pager
drocer show run daily_update --data "$DROCER_DATA"
```

## Failure handling

- **Source unavailable / missing object / Parquet or S3 IO error.** The day is not completed. The
  daily job logs and counts the failure; the backfill stops. Rerun later. Check the S3 date prefix and
  the `journalctl` output. Object-store failures are `FsError` with the original `E7302` in
  `original_code`; Parquet failures are `ParquetError` with the original `E7101`.
- **A date with no qualifying swaps.** It gets no candle row. That is normal for early dates and for
  days with no WBTC/stablecoin v2/v3 swap; the exporter reports the date in `gaps` only if it lies
  between two selected candles.
- **A failed export.** `--out` uses an atomic replacement; a failure leaves the previous destination
  in place. A missing grant is `E1201`; the export needs both `fs` and `net`. A refused or confined
  write is raw `E7101` with the `fs.*` operation, target and cause in its message.
- **A failed job after a checkpoint.** Resume by re-running; `--restart` is the only way to clear the
  job cursor and start the backfill over.
- **A namespace warning W8610.** The store contains an old root-module phantom table. Follow the
  migration below.

## Table namespace migration

Drocer 0.7.0.preview before the #4406 fix wrote root-package tables under `src.<table>` from source
modules while seeds and tests used `<package>.<table>`. The current build writes
`wbtc_price_history.candle` everywhere. A store written by the pre-fix build may contain
`src.candle`.

```sh
drocer plan namespaces --data "$DROCER_DATA" --json
```

If the plan reports a rename `src.candle` to `wbtc_price_history.candle`, add a migration module
under `migrations/`:

```drocer
// migrations/0001_merge_src_candle.drocer
let steps = [rename_table("src.candle", "wbtc_price_history.candle")]
```

Then make a backup and apply it. In this build `drocer backup --to` writes a directory while
`drocer apply migration --backup` requires a regular file; archive the backup directory and pass
the archive:

```sh
drocer backup --to "$DROCER_DATA/backups/pre-namespace"
tar -czf "$DROCER_DATA/backups/pre-namespace.tar.gz" -C "$DROCER_DATA/backups" pre-namespace
drocer apply migration --data "$DROCER_DATA" --backup "$DROCER_DATA/backups/pre-namespace.tar.gz"
drocer list tables --data "$DROCER_DATA"
```

A merge into an existing target skips identical overlapping rows and refuses differing duplicate
keys before changing anything. Apply is idempotent. Verify the table name with `drocer list tables`.

## JSON export

```sh
drocer --profile prod run export-wbtc-ohlc --grant fs,net
drocer --profile prod run export-wbtc-ohlc --grant fs,net --from 2025-01-01 --to 2025-01-31
# --out is a relative target; the directory containing it must be a write root.
DROCER_FS_WRITE_ROOTS="$PWD" \
  drocer --profile prod run export-wbtc-ohlc --grant fs,net --out export.json
```

The command reads `config.json` for the metadata and the candle table for the data. Without `--out`
it prints the document to stdout. With `--out` the same document is written atomically and is also
returned on stdout. Values are 8-decimal JSON numbers; dates are ISO. The `generatedAt` field uses the
host clock. The format is the stable export contract; see the [API/data dictionary](api-data-dictionary.md).
Because the command is read-only, it reads a committed snapshot and can run while a backfill holds
the store; writes remain exclusive.

## Upgrades and known limits

Feature request 0007 was resolved by Drocer 0.9.0 (#4407): Parquet shapes are retained across
imports, row and batch types are typed, and both job forms see module imports and support `try` and
`progress`. The project now uses `std/parquet` in `src/source.drocer`; the earlier local wrapper has
been removed. Named time zones are not in Drocer; systemd owns Europe/Berlin.

The first-slice reader still has no filters or predicate pushdown. The S3 range-window fix is
accepted: the direct seven-day daily run for 2020-07-01 completed and matched the local golden
sample. Named jobs now stream stderr live, so the backfill and daily progress and their ETA are
visible in the journal; read-only inspection (`list tables`, `show table`, `plan namespaces`) can
run while a writer holds the data directory. Read-only project `run` entries now use the same
committed snapshot, so the export can run during a backfill; its table read still needs
`--grant net`. Feature requests 0013 and 0014 are resolved. Both `date.add_days` and
`decimal.power_of_ten` execute, and extension-registering imports count as uses, so the project has
no `W7906` allowance. Writes still need the writer stopped. Project runs default the read root to
the canonical current directory; an explicit `DROCER_FS_READ_ROOTS` wins and is not extended. Use
relative filesystem targets and an explicit `DROCER_FS_WRITE_ROOTS` for writes.
