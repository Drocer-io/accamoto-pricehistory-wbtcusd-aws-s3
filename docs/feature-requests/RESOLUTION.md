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

## Resolved later

[0007](0007-parquet-typing-and-job-integration.md) was resolved by Drocer 0.9.0 in batch #4407 on
19 December 2026: imported Parquet shape markers are retained, `read`/`scan_batches` rows and batches
are typed, and both job forms see module imports and support `try` and `progress`. The project
adopted the release: the shared reader is now in `src/source.drocer` using `std/parquet`, and the
earlier local `net.parquet_*` wrapper and job-helper workaround were removed. No ingestion was
implemented in another language under SO-0001.

## Known limits carried forward

- The AWS public-bucket integration test is env-gated; offline tests use the checked-in synthetic
  `logs.parquet` fixture.
- The real-date sample is recorded in [docs/golden-sample.md](../golden-sample.md).
- Time zones are UTC-only in Drocer; Europe/Berlin is owned by the systemd timer.

## Later requests 0008 and 0009

- **0008** (S3 projected range read): implemented and accepted in Drocer 0.10.0. The project's
  direct seven-day S3 daily run for 2020-07-01 succeeded and matched the local golden candle. The
  earlier daily E7101 was found to be the unset `DROCER_FS_READ_ROOTS`, not the S3 read.
- **0009** (job filesystem writes): retracted as a job-host gap. The reported failure used an
  absolute target; jobs already support relative writes under configured roots. Drocer 0.10.0
  added the precise refusal message, which is accepted.
