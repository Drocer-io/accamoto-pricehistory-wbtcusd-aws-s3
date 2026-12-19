# Parquet test fixture

`logs.parquet` is a copy of Drocer's checked-in synthetic logs fixture from
`testdata/parquet/logs.parquet` (Drocer issue #4401; 0BSD licence), SHA-256
`dc26ea7df327a91e481716f5dc52c26bd2b4e73d0e12809e4bacfda9ff588296`, 4,684
bytes.

It has two synthetic rows and the eleven-column AWS Public Blockchain Data
Ethereum v1.0 `logs` schema: `address`, `topics`, `data`,
`transaction_index`, `log_index`, `transaction_hash`, `block_number`,
`block_hash`, `block_timestamp`, `date` and `last_modified`, Snappy-compressed.
It is not a slice of an AWS object; the rows are fixed synthetic values. The
public objects used by the real-date test are much larger and are read from S3
separately.

The project's `source_probe` job reads this local `file://` root through the
same local Parquet wrapper used by the backfill and reports the object and row
counts. `tests/integration/source_fixture.sh` runs that probe.
