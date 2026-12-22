# Feature request 0025: S3 Parquet scan fails with `unsupported` on the 2021-03-15 object

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-22
- **Priority:** blocks the development backfill at date 2021-03-15 (13%)
- **Status:** Resolved
- **Drocer:** rebuilt 21 December 2026 build, SHA-256
  `0c5c08aee47bc4b25b9e4163f771588fc00f11b5da6491705213cc42aa86c70d`

## Summary

A backfill run using the rebuilt binary fails while reading the 2021-03-15 source partition with
`error[unsupported]: Unsupported`. The same object, downloaded from S3, scans and decodes correctly
through the local file path with the same binary and project source. The failure is therefore in the
S3 object-store/range path, not in the Parquet data or the project's pool filter.

## Evidence

The backfill with the current binary was at 318/2425 and item 2021-03-15 when it failed:

```text
backfill [━━━━━━━━...] 13% (318/2425)
2021-03-15 · elapsed 9h10m ...
error[unsupported]: Unsupported
```

A direct reproduction via `source.DayResult.ingest_day("2021-03-15", cfg)` with the same binary
also failed after 118 seconds with:

```text
error[unsupported]: Unsupported
```

The S3 object is:

```text
s3://aws-public-blockchain/v1.0/eth/logs/date=2021-03-15/part-00000-fb050dc7-e0a0-4905-b8c7-4b3a58ec283a-c000.snappy.parquet
size: 317,155,800 bytes
sha256: 2f8eb9c9818d6ca94be34b09d130fff48cc85e759654dbdda8cdcfb7b3f98209
```

The same downloaded object under a local `file://` root:

- `source_probe`: 1,831,517 rows, 6.5 s, ok
- `golden_sample`: 195 trades, 14.5 s, ok

The preceding 2021-03-14 partition (323,694,894 bytes) was completed by the same backfill run. The
failure occurs only with the S3 read path; the local Parquet scan and the full project decode path
both succeed. The project's pool-index optimization is active and is not the cause.

The current binary was built at 2026-12-21 21:36, before the backfill started, so the run used this
build. The S3 object/download itself is intact.

## Requested

- Fix the S3 object-store/range/Parquet scan path for this object.
- Check recent S3 range, prefetch, read-ahead or predicate changes for a path that returns an
  `unsupported` error on a valid range of this file.
- Add this object, or a reduced fixture containing the failing range/layout, as a regression test
  comparing S3 range reads with the local file path.

The checkpoint is at 2021-03-14; rerunning the backfill with this build will retry 2021-03-15 and is
expected to fail again.


## Resolution

The operator confirmed that feature request 0025 is resolved. The retry is running with the same
binary SHA-256
`0c5c08aee47bc4b25b9e4163f771588fc00f11b5da6491705213cc42aa86c70d`; no project-side change was
required. The local S3 object and project decode path remain verified as described above.
