# API and data dictionary

## Source

`config.json` -> `source`:

| Field | Value |
| --- | --- |
| bucket | `aws-public-blockchain` |
| prefix | `v1.0/eth` |
| version | `v1.0` |
| region | `us-east-2` |
| tables | `["logs"]` |
| anonymous | `true` |

The project reads `s3://aws-public-blockchain/v1.0/eth/logs/date=YYYY-MM-DD/part-*.snappy.parquet`
with the anonymous read-only object store. The source is an AWS Public Blockchain Data snapshot of
finalized Ethereum data. The `logs` objects are Snappy Parquet with eleven nullable columns:

| Column | Parquet / Script type | Used |
| --- | --- | --- |
| address | string | yes |
| topics | list of nullable strings | yes |
| data | string | yes |
| transaction_index | i64 | yes |
| log_index | i64 | yes |
| transaction_hash | string | yes |
| block_number | i64 | yes |
| block_hash | string | no |
| block_timestamp | timestamp[ns] | no |
| date | string (UTF-8) | yes |
| last_modified | timestamp[ns] | no |

The Parquet reader supports uncompressed and Snappy pages, PLAIN/RLE/bit-packed/dictionary
encodings, primitives, lists and timestamps. It is read-only, unencrypted, filterless and
projection-only; there is no predicate pushdown. The AWS `date` value is a string. A missing source
value is modeled as null; records with null required fields are skipped.

The date partition is the UTC day. The source has no block-finality filter in the read path: the
daily job uses the previous complete UTC day and the backfill stops at it. The metrics are computed
from the finalized daily partition.

## Candle table

Table: `wbtc_price_history.candle`, plain, key `date`.

| Field | Type | Nullable | Description |
| --- | --- | --- | --- |
| date | date | no | UTC day key |
| open | decimal | no | price of the first qualifying trade in block/transaction/log order |
| high | decimal | no | maximum qualifying trade price |
| low | decimal | no | minimum qualifying trade price |
| close | decimal | no | price of the last qualifying trade |
| volume_wbtc | decimal | no | sum of WBTC amounts |
| volume_usd | decimal | no | sum of USD stablecoin amounts |
| vwap | decimal | no | volume_usd / volume_wbtc (18-decimal division) |
| trade_count | i64 | no | number of qualifying swaps |
| first_trade_ref | string | no | `block:<n> tx:<hash> log:<n>` of the first trade |
| last_trade_ref | string | no | reference of the last trade |
| source_partition | string | no | `<prefix>/logs/date=<date>` |
| source_version | string | no | configured dataset version (`v1.0`) |
| algorithm_version | string | no | configured algorithm version (`1`) |

`date` is the logical key. `append` is write-once; the ingestion paths use
`upsert_candle`, which updates the existing row's data and provenance. There is no `revision`
column; the seven-day correction window is the project's correction policy. A day with no qualifying
swap has no row. The first and last trade references and the OHLC ordering use block number,
transaction index, then log index.

## Trade aggregation

- Tokens: WBTC (8 decimals), USDC (6), USDT (6).
- Pools: Uniswap v2 and v3 WBTC/USDC and WBTC/USDT pools from the configuration; v3 fee tiers 100,
  500, 3000 and 10000.
- Decoding: v2 `Swap` topic `0xd78ad95f...` and v3 `Swap` topic `0xc42079f9...`; amounts are signed
  two's-complement words. Prices are USD stablecoin per WBTC; no minimum trade size and no
  stablecoin-vs-stablecoin pools are included.
- The `TradeAccumulator` is incrementally applied in batch order. It keeps the first/last order keys
  and prices, high/low, volumes and trade count. It is not serialized into the backfill checkpoint;
  the backfill checkpoint is a date cursor.
- `accumulator_candle` emits a candle only when at least one trade was applied.

## Export JSON

The top-level object is:

```json
{
  "schemaVersion": "1",
  "symbol": "WBTC/USD",
  "interval": "1d",
  "timezone": "UTC",
  "generatedAt": "2026-12-19T17:52:17.170686Z",
  "source": "s3://aws-public-blockchain/v1.0/eth",
  "algorithmVersion": "1",
  "gaps": ["2025-01-02"],
  "candles": [
    {
      "date": "2025-01-01",
      "open": 100.00000000,
      "high": 100.00000000,
      "low": 101.00000000,
      "close": 101.00000000,
      "volume_wbtc": 1.00000000,
      "volume_usd": 100000.00000000,
      "vwap": 100.00000000,
      "trade_count": 1
    }
  ]
}
```

Metadata fields come from the project configuration (`symbol`, `interval`, `candle_timezone`,
`source.bucket` + `source.prefix`, `algorithm_version`, `json_precision`). `schemaVersion` is the
export contract version (1). `generatedAt` is the host clock (`time.now()`), RFC3339 UTC.
`gaps` lists UTC dates strictly between the first and last selected candle that have no row. It is
computed from the selected rows, not from the source. Candle values are rendered with
`json_precision` decimal places (8). `--from`/`--to` are inclusive date filters; the table is sorted
by date. The command returns the document as data; `--out` writes the same string atomically.

## Configuration

The nested `config.json` is decoded by `config.AppConfig`:

| Field | Type | Description |
| --- | --- | --- |
| symbol, interval, candle_timezone | string | export metadata and UTC day choice |
| source | record | bucket, prefix, version, region, tables, anonymous |
| tokens | [record] | symbol, address, decimals |
| pools | [record] | address, protocol, fee, token0, token1 |
| schedule | record | time, timezone |
| correction_window_days | i64 | daily recompute window (7) |
| backfill_start_date | string | inclusive lower bound for the backfill (2020-05-01 in this build's config) |
| algorithm_version | string | candle provenance and export metadata |
| json_precision | i64 | export decimal places (8) |

The config is read through `std/fs`; `load_config()` is external and the command/job needs
`--grant fs` and a read root. The candle table and source enter through the object-store host and
need `--grant net`. Secrets are environment variables, not config fields.

## Entry points

| Entry | Kind | Arguments | Grants | Output/effect |
| --- | --- | --- | --- | --- |
| `export-wbtc-ohlc` (`export_wbtc_ohlc`) | command | `--from`, `--to` dates; `--out` path | `fs,net`; `fs` write root for `--out` | JSON document on stdout, optional atomic file |
| `backfill` | job | none | `fs,net` | date cursor in job checkpoint `"done"`; candles upserted; progress per date |
| `daily_update` | job | optional positional `target` date | `fs,net` | 7-day window ending at target (default previous UTC day); checkpoint `"failures"` |
| `source_probe` | job | positional local/S3 object-store root | `fs,net` | progress item `objects=N rows=M` |
| `golden_sample` | job | positional UTC date and local Parquet directory | `fs,net` | upserts one candle; then use the normal export |

The export is read-only and uses a committed snapshot, so it can run while a writer holds the data
directory. It still needs `net` for the table read through the object-store host.

Jobs are invoked by their snake_case entry name; arguments are positional after `--`. Commands use
flags. The source probe is a local `file://` or S3 root test helper. The backfill cursor is
`<job checkpoint>/done`; `--restart` clears it. The daily failure counter is `failures`; three
consecutive incomplete windows cause a panic and the systemd failure hook.

## Storage and migration

The root package namespace is `wbtc_price_history`; the candle table is
`wbtc_price_history.candle`. Pre-#4406 stores may contain `src.candle`. The plan/migration/backup
procedure is in the [operations runbook](operations-runbook.md#table-namespace-migration). Generated
job manifests live in `src/runs/` (git-ignored); `.drocer/` is local tooling state. The development
seed is applied with `drocer apply seed export_candles`.

## Known limits

Drocer 0.9.0 (#4407) resolves the Parquet shape/typing and job/progress integration gaps; the shared
reader is now `src/source.drocer` with a private `#[derive(Parquet)]` row shape. Drocer time zones
are UTC-only; systemd owns Europe/Berlin. The source object-store API has no Parquet predicate
pushdown and reads projected column pages. The S3 projected-read fix is accepted in Drocer 0.10.0; the direct 2020-07-01 daily run matched
the local `golden_sample` result. Filesystem targets are relative to configured roots; absolute
paths are refused (feature 0009 clarified the error). The backfill/date cursor is date-level, not batch-level.
