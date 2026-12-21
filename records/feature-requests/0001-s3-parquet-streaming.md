# Feature request: native S3 object-store streaming and Parquet reading

- **To:** Drocer developer team
- **From:** Accamoto project (owner Karolin Pinnecke), raised by the project agent under standing order SO-0001
- **Date:** 2026-12-19
- **Project:** #0002 — WBTC/USD daily OHLC price history from the AWS S3 Ethereum dump
- **Priority:** blocking

## Problem

The project must read the AWS Public Blockchain Data Ethereum v1.0 dataset directly from S3. The installed
Drocer `0.7.0.preview` (build `20261128-0`) has no native S3 object-store access and no Parquet reader.

Evidence:

- `drocer info capabilities --json` lists only `std/text` through `std/regex`; there is no
  `std/parquet`, `std/arrow` or object-store module.
- `@import("std/parquet")` fails with `E1501`: it is not a standard-library module.
- `drocer search std parquet` returns no hits.
- `drocer import record` and `drocer export record` accept only CSV and JSONL; there is no stream
  import/export path for S3 or Parquet.
- The book describes `std/parquet` read/write and object stores (`s3`, `gs`, `az`, `file`) in
  chapter 32, but those capabilities are not present in the installed binary.
- The only network primitive is `http.get`/`http.post`, whose response body is capped at 8 MiB.
  The daily Parquet objects are far larger. For example:
  - `v1.0/eth/logs/date=2020-05-05/part-00000-a88d5f27-1b13-41ac-9b88-fa3bf17ec5c6-c000.snappy.parquet`
    is 114,915,774 bytes.
  - `v1.0/eth/logs/date=2024-01-01/part-00000-65d15171-344d-4c3b-876e-d6a0f9d107f2-c000.snappy.parquet`
    is 448,303,273 bytes.
  - `v1.0/eth/logs/date=2026-12-17/part-00000-71edb576-ca21-4a5a-8b7f-8c0eb1df81af-c000.snappy.parquet`
    is 1,307,436,905 bytes.
- The dataset is partitioned by `date=YYYY-MM-DD` and the objects are Snappy-compressed Parquet.

A sample of the `logs` schema, read from the public
`v1.0/eth/logs/date=2015-08-08/part-00000-a889f5a0-1b8a-4195-9de1-0d8d7e1b519c-c000.snappy.parquet`
file, is:

```text
address: string
topics: list<element: string>
data: string
transaction_index: int64
log_index: int64
transaction_hash: string
block_number: int64
block_hash: string
block_timestamp: timestamp[ns]
date: string
last_modified: timestamp[ns]
```

The backfill and the daily job both need `logs` at minimum. `blocks` and `transactions` may be
needed for block finality and timestamp checks.

## Required capability

- **Public anonymous S3 access:** list prefixes and delimiters with pagination, read object metadata,
  and GET/range/stream object bytes without credentials. Credentials/IAM-role support can follow.
- **Streaming Parquet reading:** read the footer, row groups and column chunks; support Snappy
  compression, plain/dictionary/RLE encodings, nested `list<string>` fields and `timestamp[ns]`
  columns; allow column projection and streaming rows instead of loading a whole object.
- **Large-object support:** no 8 MiB response cap on object/range reads.
- **Script integration:** usable from Drocer jobs and commands, for example through `std/parquet` plus
  an object-store handle, or through an `import stream`/external-table path.
- **Offline tests and a local fixture path** so the reader can be tested without network access.

## Acceptance

- A Drocer job can list and read a public S3 Parquet partition and iterate its rows without loading the
  whole object.
- The sample `logs` schema above reads correctly, including `topics` and timestamps.
- Objects larger than 8 MiB, including multi-hundred-MB files, are readable.
- The capability is documented and covered by an offline fixture test and a public-bucket integration
  test.
- Existing CSV/JSONL import/export and HTTP behavior remain unchanged.

## Temporary workaround

None. Under SO-0001 this project will not implement the ingestion in another language. The
language-independent core (swap decoding, candle aggregation, JSON export) can proceed while this
request is open.

## References

- Project card: `#0002`
- Tracking task: `#0002-04`
- Drocer book chapters 11 (external HTTP limits) and 32 (Parquet and object stores)
- AWS Public Blockchain Data manifest: `s3://aws-public-blockchain/manifest.json` (Ethereum v1.0 tables:
  `blocks`, `contracts`, `logs`, `token_transfers`, `traces`, `transactions`; liveness daily, 0-day lag)
