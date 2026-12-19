# Feature request 0008: S3 projected Parquet read of AWS logs fails with E7101 Io

- **Project:** Accamoto #0002 (`wbtc_price_history`), tasks #0002-05/#0002-06/#0002-07
- **Reporter:** DeepSeek-V4.1-Flash for Karolin Pinnecke (hello@accamoto.com)
- **Date:** 2026-12-19
- **Priority:** blocking for production ingestion and the historical backfill
- **Drocer:** 0.9.0.preview (build 20261128-0), after adopting #4407

## Summary

The project's daily and backfill jobs cannot read the AWS Public Blockchain Data Ethereum `logs`
objects directly from S3. The eight-column projected Parquet read stops with:

```text
error[E7101]: no catalogue entry for this code
  = message: "Io"
  = code: "E7101"
```

The same object downloaded to local disk scans successfully with the same `std/parquet` shape,
`std/fs` file object store and eight-column projection. The AWS object's footer and schema read and
a block-number-only read work over S3. The issue is in the S3 projected range-read path, not in the
schema, the Parquet shape, the decoder or the file backend.

## Reproduction

A downloaded `2020-05-05` object (`114,915,774` bytes, 951,493 rows) and a `2020-07-01` object
(`142,145,314` bytes, 1,212,391 rows) were scanned locally with the eight required columns
(`address`, `topics`, `data`, `transaction_index`, `log_index`, `transaction_hash`, `block_number`,
`date`); both completed (about 9.5 s and 14.3 s in the probe, and the project's local golden job
decoded 2020-07-01 into 5 trades). The equivalent S3 daily runs:

```sh
drocer run daily_update --grant fs,net -- 2020-05-05
drocer run daily_update --grant fs,net -- 2020-05-11
```

stopped with `E7101 Io` under 0.7.0 and again under 0.9.0. The source projected read over S3 has
also been reported as taking more than 180 s for the first batch of all columns; the local
equivalent is seconds. The AWS `logs` objects are large (the test dates are 114–142 MB; later
objects exceed 300 MB and 1 GB).

## Requested behaviour

- Make the documented `std/parquet` projection over a `std/fs` S3 blob read the same objects
  reliably and within a practical time, or return a specific, diagnosable error for the failed
  range/page instead of the generic `E7101 Io`.
- If the object store cannot do efficient range reads for large projected columns, provide an
  explicit download-to-local-blob path (or documented cache) that the project can use without an
  external tool, while keeping the streaming API for smaller ranges.
- Keep the first-slice limits explicit; this request is specifically about the S3 projected read
  path for the AWS logs objects.

## Workaround in use for verification only

The project has a `golden_sample` job that reads a locally downloaded AWS Parquet directory with the
same shape and decoder, stores the candle and lets the normal export command print it. This is not
used by the production backfill/daily path. See `docs/golden-sample.md`. A Drocer-only download-to-local
cache would also need feature 0009 (job filesystem writes).

## Why this matters

The project's objective is daily WBTC/USD OHLC from the AWS S3 dump. The decoder is verified on real
AWS data, and feature 0007's type/job fixes are adopted, but production ingestion still cannot read
the objects directly from S3. No non-Drocer language was used, per SO-0001.

## Additional evidence (2026-12-19, later round)

A Drocer-only local-cache workaround is not currently possible either:

- The object store is available in jobs, but `files.object_store` from a command returns
  `error[unsupported]: Unsupported` (the export command uses only the table store).
- Inside a job, opening `s3://aws-public-blockchain` with `region = "us-east-2"` works, but
  `blob.read()` of the whole object returns `error[unsupported]: Unsupported`. The supported
  S3 blob path is range reads, which is the Parquet path that fails the projected scan. Without a
  region the object store itself returns `E7302 Network`, so the configured region is required.
- Jobs cannot write files (feature 0009), so even a partial download could not be persisted from a
  job.

This blocks the local-cache fallback as well as the direct S3 scan. A fix normally needs either an
efficient S3 projected read or a supported whole-object download plus job filesystem writes.
