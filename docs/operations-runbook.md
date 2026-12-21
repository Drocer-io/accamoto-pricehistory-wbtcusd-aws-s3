# Operations runbook

This runbook covers the single-host deployment of the WBTC/USD series: prerequisites, first start,
the historical backfill, the daily update, the systemd timer, failure handling and the JSON export.
Commands run from the repository root. The examples use `/opt/accamoto-pricehistory-wbtcusd-aws-s3`
as the checkout and `/var/lib/wbtc-ohlc` as the data directory; adjust the paths to the host.

## Prerequisites

- A persistent data directory, for example `/var/lib/wbtc-ohlc`.
- A production profile in `drocer.toml`:

  ```toml
  [data.profiles.prod]
  dir = "${DROCER_DATA}"
  mode = "production"
  ```

- `DROCER_DATA` pointing at that directory.
- The systemd `WorkingDirectory` set to the project checkout. The jobs read `config.json` from that
  directory.
- `DROCER_FS_WRITE_ROOTS` containing the target directory only if `export-wbtc-ohlc --out` is used.
- Network access to the public `aws-public-blockchain` S3 bucket in `us-east-2`. No credentials are
  used or required.
- A secret `WBTCO_ALERT_WEBHOOK` in `/etc/wbtc-ohlc.env` if webhook alerts are wanted.
- Drocer 0.10.0 preview or later on the host.

The deployment units in `ops/` use the production profile and run from this checkout.

## First start

```sh
export DROCER_DATA=/var/lib/wbtc-ohlc
for file in src/*.drocer tests/*.drocer seeds/*.drocer; do
  drocer check --strict "$file"
  drocer lint --profile strict "$file"
done
drocer test
```

The backfill and daily job both need `--grant fs,net`: `fs` for the configuration and local files,
and `net` for S3 and the project store. The export needs both grants for the same reasons.

## Historical backfill

```sh
export DROCER_DATA=/var/lib/wbtc-ohlc
drocer --profile prod run backfill --grant fs,net
```

The job starts at `backfill_start_date` from `config.json` (2020-05-01), which is the lower bound
for finding the earliest qualifying trade, and ends at the previous UTC day. It processes one UTC
date at a time and skips dates with no qualifying swaps. Progress is written to the log stream with
the current date, percent, elapsed time, rate and ETA; for example:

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

The seven-day window is the project's correction policy. It re-reads S3 rather than patching
candles in place from a price feed.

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

The timer uses `OnCalendar=*-*-* 02:00:00 Europe/Berlin` and `Persistent=true`. The timer is the
deployment's only scheduler; the jobs themselves target UTC days. At 02:00 Europe/Berlin the previous
UTC day is complete, so the default target is correct in both CET and CEST. The spring-forward day
has no 02:00 local time; `Persistent=true` catches the missed run after the clock change. Validate the
expression on the Linux host:

```sh
systemd-analyze calendar '*-*-* 02:00:00 Europe/Berlin'
```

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

- **Source unavailable, missing object, or Parquet/S3 error.** The day is not completed. The daily
  job logs and counts the failure; the backfill stops. Rerun later. Check the S3 date prefix and the
  `journalctl` output; object-store and Parquet errors carry the operation, path and original cause.
- **A date with no qualifying swaps.** It gets no candle row. That is normal for early dates and for
  days with no WBTC/stablecoin v2/v3 swap; the exporter reports the date in `gaps` only if it lies
  between two selected candles.
- **A failed export.** `--out` uses an atomic replacement; a failure leaves the previous destination
  in place. The export needs both grants. A refused or confined write reports the target and cause.
- **A failed job after a checkpoint.** Resume by re-running; `--restart` is the only way to clear the
  job cursor and start the backfill over.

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

## Operational limits

- Only the ten configured pools and their WBTC/stablecoin pairs contribute.
- Candle days are UTC. The systemd timer owns the Europe/Berlin schedule.
- The source reader has no filters or predicate pushdown; it projects the eight required columns.
- The backfill cursor is date-level. An interrupted date is processed again in full.
- The daily correction window re-reads seven UTC days; the table has no per-candle revision history.
- The export reads a committed snapshot while a backfill is active; writes remain exclusive.
