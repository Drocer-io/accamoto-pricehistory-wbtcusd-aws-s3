# WBTC/USD daily candles from Ethereum swap logs

This project derives a daily WBTC/USD OHLC series from Ethereum logs in the AWS Public Blockchain
Data dataset. It selects the ten configured Uniswap v2 and v3 WBTC/stablecoin pools, decodes their
swap events, aggregates them by UTC day and exports the candles as JSON. Only trades at those pools
contribute; a day with no qualifying swap has no candle, not a zero price.

[Try it](#try-it) · [How it works](#how-it-works) · [Interpret the result](#interpret-the-result) · [Operate](#operate) · [Contribute](#contribute)

## Try it

Requirements: Drocer 0.10.0 preview or later, Bash and this checkout. The test suite is the
compatibility check and does not use S3 or write the project data directory.

From the repository root:

```sh
drocer test
```

The suite reports 106 tests, 106 passed and 0 failed. It combines inline unit tests for job date and
checkpoint helpers with integration tests for the configuration model, Candle storage, source-row
projection, Uniswap v2/v3 decoding and aggregation, JSON export, and the stored end-to-end pipeline.
It also includes adversarial-input tests and targeted regressions. It does not prove live S3
access, the job or CLI process boundary, or the accuracy of a real day.

The Parquet input path has a separate local check. It reads one synthetic object containing two
rows:

```sh
bash tests/integration/source_fixture.sh
```

Expected output:

```text
source fixture ok: objects=1 rows=2
```

This checks the local Parquet shape and column projection. S3 access, swap decoding and candle
accuracy are outside that check. If either command fails, compare the checkout and the Drocer
version with the requirements; the fixture documentation is in
[tests/fixtures/README.md](tests/fixtures/README.md).

## How it works

The project processes one UTC date at a time:

1. `src/source.drocer` lists the date partition and scans eight Parquet columns with a pushed-down
   `address IN` filter built from the configured pool addresses. The reader late-materializes the
   other columns only for matching rows; a precomputed lowercased pool index still rejects any
   unexpected address before its remaining fields are extracted.
2. `src/uniswap.drocer` decodes Uniswap v2 and v3 `Swap` events, converts both token amounts to
   human units and accumulates them in block, transaction and log order. Malformed or out-of-range
   words, same-sign v3 amounts, unsupported protocols and pools without exactly one WBTC side are
   ignored.
3. The per-day accumulator records the first and last prices, high and low, the WBTC and USD
   volumes and the trade count. It emits a `Candle` only after at least one qualifying trade.
4. `src/candles.drocer` stores one row per UTC date. `src/export.drocer` renders the JSON contract
   and reports dates without a candle inside the selected range as gaps.

`src/backfill.drocer` and `src/daily.drocer` wire the source to the table. `src/cli.drocer` defines
the export command. Source reads use range reads for Parquet footers and column pages; the reader
has no predicate pushdown and the project projects only the eight columns it needs.

## Interpret the result

One row in `wbtc_price_history.candle` is one finalized UTC-day aggregation. Its fields, units and
provenance are defined in the [API and data dictionary](docs/api-data-dictionary.md). A day without
a qualifying swap has no row.

The `open` and `close` are the first and last qualifying trade prices in block, transaction and log
order. `high` and `low` bound those trades. `volume_wbtc` and `volume_usd` are the sums of the two
token amounts, and `vwap` is `volume_usd / volume_wbtc`. `trade_count` is the number of qualifying
swaps. The exporter reports a date with no row as a gap only when it lies between two selected
candles.

### A real day

The [golden sample](docs/golden-sample.md) records 1 July 2020: the source partition contained 13
logs at configured pool addresses and five `Swap` topics, which produced five trades. The sample
on 5 May 2020 had no matching pool logs and therefore no candle. Treat a missing candle separately
from a zero price, and check source completeness before attributing a gap to trading activity.

### Export

After the backfill has populated storage, export the selected inclusive UTC dates:

```sh
drocer run export-wbtc-ohlc --grant fs,net --from 2020-07-01 --to 2020-07-01
```

The exporter reads `config.json` and the candle table. JSON values are 8-decimal numbers and dates
are ISO `YYYY-MM-DD`; `generatedAt` uses the host clock. String fields, including `generatedAt` and
configuration metadata, are JSON-escaped. `--out` writes the same document atomically and requires a
write root. The command is read-only and reads a committed snapshot, so it can run while a backfill
holds the data directory; writes remain exclusive.

The complete document shape, field semantics and gap rules are in the
[API and data dictionary](docs/api-data-dictionary.md).

### Source objects

Source root: `s3://aws-public-blockchain/v1.0/eth/logs/`, region `us-east-2`.

```text
logs/date=YYYY-MM-DD/part-*.snappy.parquet
```

Each object has eleven nullable columns; the project reads the eight it needs (`address`, `topics`,
`data`, `transaction_index`, `log_index`, `transaction_hash`, `block_number` and `date`). `topics`
is a list of nullable strings and the AWS `date` column is a UTF-8 string. The objects are large:
the 5 May 2020 object has 951,493 rows in 114,915,774 bytes, and later dates can exceed 1 GB. The
reader fetches the Parquet footer and column pages by range, pushes the configured-pool `address IN`
filter into the scan, and late-materializes the other columns. It does not download the whole
object.

## Operate

The commands in this section use the default development profile and write to `.drocer/data/dev`.
The systemd deployment uses a production profile and `DROCER_DATA`; the
[operations runbook](docs/operations-runbook.md) covers installation, recovery and failure
handling.

### Historical backfill

The backfill starts at `backfill_start_date` and ends at the previous UTC day. It prefetches up to
four date scans while the job consumes their results in order, skips dates with no qualifying
swaps and writes a candle only after the full date finishes. Its checkpoint stores the last
completed date, so an interrupted run resumes at the next date; `--restart` clears that cursor and
starts at the configured date again.

```sh
drocer run backfill --grant fs,net
```

The backfill can still take time: S3 range reads dominate even with the pool filter, four-date
prefetch and concurrent Parquet range reads. Do not run another writing job against the same store
while it is active.

### Daily update

With no argument, the daily job targets the previous UTC day and recomputes that day plus the
previous six days of the seven-day correction window. It prefetches up to four dates, upserts each
candle with fresh provenance and keeps the failure-counter semantics unchanged.
A manual repair uses the target date as the end of the window:

```sh
drocer run daily_update --grant fs,net
drocer run daily_update --grant fs,net -- 2020-05-05
```

A missing S3 object or source error leaves that day without a new candle. The job counts
consecutive incomplete windows, and the third consecutive failure makes the service fail and run
the alert hook. A successful run resets the counter.

### Schedule

The daily job is scheduled by a systemd timer at `02:00 Europe/Berlin` and uses the production
profile. The jobs select UTC days, while systemd owns the local wall-clock schedule.

The timer, daily service and failure hook are in [ops/wbtc-ohlc-daily.timer](ops/wbtc-ohlc-daily.timer),
[ops/wbtc-ohlc-daily.service](ops/wbtc-ohlc-daily.service) and
[ops/wbtc-ohlc-alert.service](ops/wbtc-ohlc-alert.service). The alert helper is
[ops/alert.sh](ops/alert.sh).

### Configuration

[config.json](config.json) is decoded by the `AppConfig` model in [src/config.drocer](src/config.drocer).
It holds the symbol, interval, UTC candle timezone, algorithm version and JSON precision; the S3
source; the WBTC, USDC and USDT tokens; the ten Uniswap v2/v3 pools; the schedule; the seven-day
correction window and the backfill start date. The S3 source is anonymous, and the configuration
contains no credentials.

A production deployment enables the commented profile in [drocer.toml](drocer.toml):

```toml
[data.profiles.prod]
dir = "${DROCER_DATA}"
mode = "production"
```

Set `DROCER_DATA` to the persistent directory and select the profile with `--profile prod`.

### Limits

- Only the ten configured pools and their WBTC/stablecoin pairs contribute. Prices are DEX swap
  prices, not a centralized-exchange aggregate.
- Jobs use UTC days. The systemd timer supplies the Europe/Berlin schedule.
- The source reader has no filters or predicate pushdown; it reads the eight projected columns for
  each selected date.
- The backfill cursor is date-level. An interrupted date is processed again in full.
- Days without a qualifying swap have no row. Gaps are reported only between selected candles.
- The seven-day correction window re-reads source data; the table has no per-candle revision
  history.
- The export reads a committed snapshot while a backfill is active; writes remain exclusive.

## Contribute

Use the strict profile for every maintained file, not only the entry modules:

```sh
for file in src/*.drocer tests/*.drocer seeds/*.drocer; do
  drocer check --strict "$file"
  drocer lint --profile strict "$file"
done
drocer test
bash tests/integration/source_fixture.sh
```

The [strict CI workflow](.github/workflows/drocer-strict.yml) runs `check --strict` and
`lint --profile strict` over `src`, `tests` and `seeds`, the full `drocer test` suite and
`tests/integration/source_fixture.sh` on pull requests and pushes to `upstream`, `nightly` and
`stable`. The [generated Drocer workflow](.github/workflows/drocer.yml) additionally produces
coverage, SARIF diagnostics and a review on pull requests. The fixture check uses the checked-in
Parquet object. The real-date sample and its manual cross-check are in
[docs/golden-sample.md](docs/golden-sample.md).

### Repository layout

```text
src/
  config.drocer     nested config.json model and filesystem loader
  uniswap.drocer    v2/v3 Swap decoding, streaming TradeAccumulator, candle assembly
  candles.drocer    Candle table, append/upsert/read helpers
  export.drocer     export JSON renderer
  source.drocer     S3 object-store listing and pool filter
  backfill.drocer   historical backfill job and local Parquet wrapper
  daily.drocer      daily update job and rolling correction window
  golden.drocer     local real-date verification helper
  cli.drocer        export command
  main.drocer       default entry and usage
config.json         versioned project configuration
seeds/              development/test data
tests/              unit tests, Parquet fixture and integration scripts
ops/                systemd units and alert script
docs/               runbook, API/data dictionary and golden sample
migrations/         schema migrations when needed
.github/            CI workflows
```

### Documentation

- [Operations runbook](docs/operations-runbook.md)
- [API and data dictionary](docs/api-data-dictionary.md)
- [Golden sample and manual cross-check](docs/golden-sample.md)
