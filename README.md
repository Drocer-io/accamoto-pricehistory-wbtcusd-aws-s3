# WBTC/USD daily candles from Ethereum swap logs

This Drocer project reads Ethereum logs from the AWS Public Blockchain Data dataset and exports
daily WBTC/USD open, high, low and close prices as JSON. Each day uses UTC. The configured pools
determine which trades contribute. A day without qualifying trades can have no candle, and the
project does not treat a missing candle as a zero price.

[Try it](#try-it) · [Interpret the result](#interpret-the-result) · [Operate](#operate) · [Contribute](#contribute)

## Try it

The current 21 December 2026 Drocer build passes the full unit suite, and the strict checks and
lint are clean for all maintained files. Feature requests 0013 and 0014 are resolved on this build.

From the repository root, use Bash and a Drocer build supporting the project's Parquet reader,
filesystem host and command resolution. The unit suite needs no S3 access and does not write the
project data directory:

```sh
drocer test
```

The suite reports 14 tests, 14 passed and 0 failed. This checks the configuration model, the Candle
table, the Uniswap v2/v3 decoders and the JSON export. It does not prove live S3 access or the
accuracy of a real day. If it fails, check the installed build with
`drocer info capabilities --json` before changing the project.

### Check the local reader

The Parquet input path has a separate local check. It reads a synthetic object containing two rows
and needs the local fixture, not the public S3 bucket:

```sh
bash tests/integration/source_fixture.sh
```

The check expects the success line:

```text
source fixture ok: objects=1 rows=2
```

The reader found one synthetic Parquet object containing two rows. This checks the input format. It
leaves live S3 access, swap decoding and candle accuracy untested. If the check fails, confirm that
Drocer is on `PATH` and compare the fixture against the checksum in
[tests/fixtures/README.md](tests/fixtures/README.md). The check is read-only and can run while a
backfill holds the data directory.

### Setup

The build requirement is the 21 December 2026 Drocer build with the #4410–#4422 changes and the
follow-up extension-method and read-only project-run fixes: named stdlib errors, the
object-oriented standard library, live job progress, read-only access and the default project
read root. The version banner may still read `0.10.0.preview`; feature detection should use
`drocer info capabilities --json`.

The configuration file is read through the filesystem host and requires `--grant fs`; the project
table and the S3 source enter through the object-store host and require `--grant net`. Commands
that read both run with `--grant fs,net`. Project runs default the read root to the canonical
current directory; an explicit `DROCER_FS_READ_ROOTS` still controls scripts, tests and extra
roots. S3 access is public anonymous read-only. A relative `--out` still needs an explicit
containing `DROCER_FS_WRITE_ROOTS`.

The optional development seed writes candles to the project data directory:

```sh
drocer apply seed export_candles
```

For a persistent deployment, enable a production profile in [drocer.toml](drocer.toml):

```toml
[data.profiles.prod]
dir = "${DROCER_DATA}"
mode = "production"
```

Set `DROCER_DATA` to the persistent data directory. The systemd example uses `/var/lib/wbtc-ohlc`.

## Interpret the result

### Interpret a real day

The scan documented in [docs/golden-sample.md](docs/golden-sample.md) found 13 logs at configured
pool addresses on 1 July 2020, including five with a Swap topic. On 5 May 2020 the scan found no
matching pool logs. Treat that missing candle separately from a zero price. Check source
completeness before attributing a gap to trading activity.

One row in `wbtc_price_history.candle` is one finalized UTC-day aggregation. Its fields, types,
units and provenance are in the [API and data dictionary](docs/api-data-dictionary.md). `append` is
write-once; the daily and backfill paths upsert by date. The table is plain and sorted by date. Days
without a qualifying swap have no row; the exporter reports those dates in `gaps` between the first
and last selected candle.

### Export a populated day

The exporter reads the configuration and the candle table. Populate storage first, then export the
selected inclusive UTC dates:

```sh
# after a backfill or seed has populated the table
drocer run export-wbtc-ohlc --grant fs,net --from 2020-07-01 --to 2020-07-01
```

The same document is written to a file with `--out`; a relative target needs a write root. Values
are 8-decimal JSON numbers and dates are ISO `YYYY-MM-DD`. The command reads a committed snapshot,
so it can run while a backfill holds the data directory; writes remain exclusive.

### Source layout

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

## Operate

The first useful operator task is the historical backfill. It reads S3 and writes the candle table;
it resumes from its job checkpoint and can take days. Stop other writers before a maintenance or
verification run:

```sh
drocer run backfill --grant fs,net
```

The scheduled update runs the same pipeline for the latest complete UTC day and a seven-day
correction window:

```sh
drocer run daily_update --grant fs,net
```

Drocer's scheduler has no time-zone field (its cron is UTC), so the deployment schedules the daily
job with systemd at `02:00:00 Europe/Berlin`. Installation, production paths, failure handling, the
table-namespace migration and recovery are in the
[operations runbook](docs/operations-runbook.md). The timer and service are in
[ops/wbtc-ohlc-daily.timer](ops/wbtc-ohlc-daily.timer) and
[ops/wbtc-ohlc-daily.service](ops/wbtc-ohlc-daily.service); the failure hook and alert script are in
[ops/wbtc-ohlc-alert.service](ops/wbtc-ohlc-alert.service) and [ops/alert.sh](ops/alert.sh).

### Configuration

[config.json](config.json) is a nested JSON document decoded by the `AppConfig` model in
[src/config.drocer](src/config.drocer). It holds the symbol, interval, UTC candle timezone, algorithm
version and JSON precision; the S3 source; the WBTC, USDC and USDT tokens; the ten Uniswap v2/v3
pools; the schedule; the seven-day correction window and the backfill start date. Secrets are
supplied from the environment, not from this file; the S3 source is anonymous.

### Known limits and feature requests

- The first-slice Parquet reader has no filters or predicate pushdown and reads projected column
  pages. The S3 projected-read performance fix (#4408) is accepted; the direct 2020-07-01 daily run
  succeeded and matches the local [golden sample](docs/golden-sample.md). The local `golden_sample`
  helper remains a verification tool.
- Project runs default the read root to the canonical current directory; an explicit
  `DROCER_FS_READ_ROOTS` wins and is not extended. Writes still need a relative target under an
  explicit containing `DROCER_FS_WRITE_ROOTS`; absolute paths are refused.
- Read-only CLI and project `run` commands can inspect a committed snapshot while a writer holds
  the data directory; only writes remain exclusive. The project export reads the table through the
  object-store host and therefore needs `--grant net` in addition to `--grant fs`.
- Named time zones are not implemented in Drocer; Europe/Berlin is owned by systemd.
- The daily job tracks three consecutive incomplete runs in its checkpoint and panics on the third,
  which triggers the systemd failure alert. An unavailable day is left without a candle and retried
  on the next run.
- The backfill is a date-level cursor and repeats an interrupted date; an incomplete date is never
  written to the candle table.

Feature requests and their resolution are recorded in
[docs/feature-requests](docs/feature-requests/README.md) and
[docs/feature-requests/RESOLUTION.md](docs/feature-requests/RESOLUTION.md). Requests 0013 and 0014
are resolved by the current build.

## Contribute

### Checks and tests

Use the strict profile for every maintained file, not only the entry modules:

```sh
for file in src/*.drocer tests/*.drocer seeds/*.drocer; do
  drocer check --strict "$file"
  drocer lint --profile strict "$file"
done
drocer test
bash tests/integration/source_fixture.sh
```

The repository's [strict CI workflow](.github/workflows/drocer-strict.yml) runs the same checks and
lint over `src`, `tests` and `seeds`. The fixture check is read-only and can run while a backfill
holds the data directory. The S3 integration test is
environment-gated; offline tests use the checked-in synthetic fixture. The real-date sample and
manual cross-check are in [docs/golden-sample.md](docs/golden-sample.md).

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
tests/              unit tests, Parquet fixture, integration scripts
plugins/            installed mdBoard documentation artefact
ops/                systemd units and alert script
docs/               runbook, API/data dictionary, feature requests and golden sample
migrations/         schema/namespace migrations when needed
.github/            strict CI workflow
```

### Documentation workflow

The repository carries the local mdBoard artefact `accamoto/repository-docs` under
[plugins/mdboard/accamoto/repository-docs](plugins/mdboard/accamoto/repository-docs/README.md). Use
it for README and linked repository-documentation work: follow its audit/authoring prompts and its
local Markdown checker. `mdboard artefact status` reports whether the installed package is fresh.
This is a prompt and reference package; it is not a background job.

The documentation set is:

- [Operations runbook](docs/operations-runbook.md)
- [API and data dictionary](docs/api-data-dictionary.md)
- [Real-date golden sample](docs/golden-sample.md)
- [Feature requests and resolution](docs/feature-requests/README.md)
- [Feature resolution record](docs/feature-requests/RESOLUTION.md)

The project uses only Drocer. Missing Drocer capabilities are raised as Markdown feature requests
under standing order SO-0001. The repository's agent guidance is in [AGENTS.md](AGENTS.md); the short
agent entry point is [llms.txt](llms.txt).
