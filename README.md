# WBTC/USD daily OHLC price history from the AWS S3 Ethereum dump

A Drocer project that turns the AWS Public Blockchain Data Ethereum `logs` table into a
USD-denominated daily WBTC/USD OHLC history, plus a JSON CLI export.

The project uses only Drocer. Missing Drocer capabilities were raised as Markdown feature requests
under standing order SO-0001; see [docs/feature-requests](docs/feature-requests/README.md) and
[docs/feature-requests/RESOLUTION.md](docs/feature-requests/RESOLUTION.md).

## Status

- Roadmap batch `#0002` is in `handover`; tasks `#0002-01` through `#0002-07` are done.
- The 21 December 2026 Drocer migration (#4410–#4422) is in progress: the named-error, object-style
  stdlib, strict-documentation and CLI changes are adopted; the new build's
  `date.add_days`/`decimal.power_of_ten` regression is feature request 0013.
- The exporter, the Uniswap v2/v3 decoders, the S3/Parquet ingestion, the historical backfill job and
  the 02:00 Europe/Berlin daily job are implemented.
- Feature requests 0001–0012 are resolved. Request 0013 is open and blocks the full target test
  suite on the current build.

## What it does

1. Reads the AWS Public Blockchain Data Ethereum `logs` table from S3, one UTC date partition at a
   time, with Snappy Parquet streaming and column projection.
2. Keeps logs from the configured WBTC/USDC and WBTC/USDT Uniswap v2/v3 pools and decodes the
   `Swap` events.
3. Aggregates qualifying trades into one UTC-day candle: first/max/min/last price, WBTC volume, USD
   volume, VWAP, trade count and first/last trade provenance.
4. Upserts the candle by date; days without qualifying swaps produce no candle.
5. Exports the candle table as a JSON document with metadata, an explicit `gaps` list and 8-decimal
   values.

## Repository layout

```text
src/
  config.drocer     nested config.json model and filesystem loader
  uniswap.drocer    v2/v3 Swap decoding, streaming TradeAccumulator, candle assembly
  candles.drocer    Candle table, append/upsert/read helpers
  export.drocer     export JSON renderer
  source.drocer     S3 object-store listing and pool filter
  backfill.drocer   historical backfill job, local Parquet wrapper, fixture probe
  daily.drocer      daily update job and rolling correction window
  main.drocer       export-wbtc-ohlc command
config.json         versioned project configuration
seeds/              development/test data
tests/              unit tests, Parquet fixture, integration scripts
ops/                systemd units and alert script
docs/               runbook, API/data dictionary, feature requests and golden sample
migrations/         schema/namespace migrations when needed
```

## Setup

Requirements: the 21 December 2026 Drocer build with the #4410–#4422 changes (named stdlib errors,
the object-oriented standard library, live job progress, read-only access and the default project
read root). The version banner may still read `0.10.0.preview`; feature detection should use
`drocer info capabilities --json`.

```sh
# from the repository root
drocer test
drocer apply seed export_candles                 # optional development data
drocer run export-wbtc-ohlc --grant fs
```

The configuration file is read through the filesystem host and requires `--grant fs`. Project runs
default the read root to the canonical current directory; an explicit `DROCER_FS_READ_ROOTS` still
controls scripts, tests and extra roots. S3 access uses `--grant net`; it is public anonymous
read-only. `@print` would also need `--grant stdio`, but the export returns its document and the jobs
use progress/logging. A relative `--out` still needs an explicit containing `DROCER_FS_WRITE_ROOTS`.

For a persistent deployment, enable a production profile in `drocer.toml`:

```toml
[data.profiles.prod]
dir = "${DROCER_DATA}"
mode = "production"
```

Set `DROCER_DATA` to the persistent data directory. The systemd example uses `/var/lib/wbtc-ohlc`.

## Configuration

`config.json` is a nested JSON document decoded by the `AppConfig` model in
[src/config.drocer](src/config.drocer). It holds:

- `symbol`, `interval`, `candle_timezone` (UTC), `algorithm_version`, `json_precision`;
- `source`: bucket, prefix, dataset version, region and tables;
- `tokens`: WBTC, USDC and USDT addresses and decimals;
- `pools`: the ten Uniswap v2/v3 WBTC/stablecoin pools with protocol, fee and token order;
- `schedule`: `02:00` and `Europe/Berlin`;
- `correction_window_days` (7) and `backfill_start_date` (2020-05-01).

Secrets are supplied from the environment, not from this file. The S3 source is anonymous.

## Data model

One row in `wbtc_price_history.candle` is one finalized UTC-day aggregation:

| Field | Type | Meaning |
| --- | --- | --- |
| `date` | date (key) | UTC day |
| `open`, `high`, `low`, `close` | decimal | first/max/min/last qualifying trade price |
| `volume_wbtc` | decimal | sum of WBTC traded |
| `volume_usd` | decimal | sum of USD stablecoin value |
| `vwap` | decimal | volume_usd / volume_wbtc |
| `trade_count` | i64 | number of qualifying swaps |
| `first_trade_ref`, `last_trade_ref` | string | block/tx/log provenance |
| `source_partition`, `source_version`, `algorithm_version` | string | dataset and algorithm provenance |

`append` is write-once; the daily and backfill paths use an upsert by date. The table is plain and
sorted by date. Days without a qualifying swap have no row; the exporter reports those dates in
`gaps` between the first and last selected candle.

## S3 layout

Source root: `s3://aws-public-blockchain/v1.0/eth/logs/`, region `us-east-2`.

```text
logs/date=YYYY-MM-DD/part-*.snappy.parquet
```

The API objects are large (for example, `2020-05-05` has one 114,915,774-byte object with 951,493
rows; later dates can exceed 1 GB). The `http` 8 MiB cap is not used: the `std/fs` object store reads
the Parquet footer and pages by range. The project projects only the eight columns it needs
(`address`, `topics`, `data`, `transaction_index`, `log_index`, `transaction_hash`, `block_number`,
`date`); all are nullable and `topics` is a list of nullable strings. The AWS `date` column is a
string, not a Drocer date.

## CLI and jobs

Commands use flags; jobs take positional arguments after `--` and are invoked by their snake_case
entry name.

```sh
# JSON export to stdout; --out writes the same document to a file
drocer run export-wbtc-ohlc --grant fs
DROCER_FS_WRITE_ROOTS="$PWD" \
  drocer run export-wbtc-ohlc --grant fs --out candles.json
drocer run export-wbtc-ohlc --from 2025-01-01 --to 2025-01-31 --grant fs

# Historical backfill (resumes from its "done" job checkpoint; use --restart to reset)
drocer run backfill --grant fs,net

# Daily update; with no target it uses the latest complete UTC day and a 7-day window
drocer run daily_update --grant fs,net
drocer run daily_update --grant fs,net -- 2020-05-05

# Local fixture probe
drocer run source_probe --grant fs,net -- "file://$PWD/tests/fixtures"

# Local real-date sample from a downloaded AWS object (verification helper)
DROCER_FS_READ_ROOTS="$PWD:/tmp/wbtc-golden" \
  drocer run golden_sample --grant fs,net -- 2020-07-01 "file:///tmp/wbtc-golden"
drocer run export-wbtc-ohlc --grant fs --from 2020-07-01 --to 2020-07-01
```

The exporter requires the configuration read and therefore `--grant fs`. `--from`/`--to` are
inclusive UTC date bounds. Values are 8-decimal JSON numbers; dates are ISO `YYYY-MM-DD`.

## Scheduling

Drocer's scheduler has no time-zone field (its cron is UTC). The daily job is therefore scheduled by
systemd at `02:00:00 Europe/Berlin`:

- [ops/wbtc-ohlc-daily.timer](ops/wbtc-ohlc-daily.timer) — the timer;
- [ops/wbtc-ohlc-daily.service](ops/wbtc-ohlc-daily.service) — `drocer run daily_update`;
- [ops/wbtc-ohlc-alert.service](ops/wbtc-ohlc-alert.service) — failure hook;
- [ops/alert.sh](ops/alert.sh) — sends the repeated-failure alert when `WBTCO_ALERT_WEBHOOK` is set.

Installation, production paths, failure handling and the table-namespace migration are in the
[operations runbook](docs/operations-runbook.md).

## Tests

```sh
drocer test                      # unit tests
./tests/integration/source_fixture.sh
```

The checked-in Parquet fixture is described in [tests/fixtures/README.md](tests/fixtures/README.md).
The real-date sample and manual cross-check are in [docs/golden-sample.md](docs/golden-sample.md).

## Known limits and feature requests

- The first-slice Parquet reader has no filters or predicate pushdown and reads projected column pages.
  The S3 projected-read performance fix (#4408) is accepted in Drocer 0.10.0; the direct 2020-07-01
  daily run succeeded and matches the local [golden sample](docs/golden-sample.md). The local
  `golden_sample` helper remains a verification tool.
- Project runs default the read root to the canonical current directory; an explicit
  `DROCER_FS_READ_ROOTS` wins and is not extended. Writes still need a relative target under an
  explicit containing `DROCER_FS_WRITE_ROOTS`; absolute paths are refused.
- Named time zones are not implemented in Drocer; Europe/Berlin is owned by systemd.
- The daily job tracks three consecutive incomplete runs in its checkpoint and panics on the third,
  which triggers the systemd failure alert. An unavailable day is left without a candle and retried
  on the next run.
- The backfill is a date-level cursor and repeats an interrupted date; an incomplete date is never
  written to the candle table.

## Documentation

- [Operations runbook](docs/operations-runbook.md)
- [API and data dictionary](docs/api-data-dictionary.md)
- [Real-date golden sample](docs/golden-sample.md)
- [Feature requests and resolution](docs/feature-requests/README.md)
- [Feature resolution record](docs/feature-requests/RESOLUTION.md)
