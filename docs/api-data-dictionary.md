# API and data dictionary

This reference defines the S3 input, the `wbtc_price_history.candle` table, trade aggregation and the
JSON export contract. Dates are UTC calendar days.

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

| Column | Parquet / script type | Used |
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

The source objects are Snappy-compressed Parquet. The project projects the eight used columns and
pushes a lowercased `address IN` filter built from the configured pool addresses into the scan; the
reader prunes row groups where statistics allow and late-materializes the other columns only for
matching rows. The filter is an exact UTF-8 string comparison. The AWS logs store lowercase
addresses, and `AppConfig.pool_addresses` lowercases the configured addresses for the filter. A
null in a projected required field skips the record. The AWS `date` value is a UTF-8 string, not a
date. The public `source.LogRow` projection mirrors these eight optional columns. The source hot
path still builds a lowercased `AppConfig.pool_index` once per scan and calls
`LogRow.to_log_with_pools` for each row, rejecting non-pool addresses before reading the remaining
fields. `LogRow.to_log` is the single-row convenience form that builds the index. Both convert a
complete, null-free row from a configured pool into the decoder's `Log` shape and reject missing
fields, null topic elements or an unconfigured address.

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

`date` is the logical key. `append` is write-once; the ingestion paths update an existing row by
date. There is no `revision` column; the seven-day correction window is the project's correction
policy. A day with no qualifying swap has no row. The first and last trade references and the OHLC
ordering use block number, transaction index, then log index.

## Trade aggregation

- Tokens: WBTC (8 decimals), USDC (6), USDT (6).
- Pools: Uniswap v2 and v3 WBTC/USDC and WBTC/USDT pools from the configuration; v3 fee tiers 100,
  500, 3000 and 10000.
- Decoding: v2 `Swap` topic `0xd78ad95f...` and v3 `Swap` topic `0xc42079f9...`. ABI words must be
  exactly 64 hexadecimal characters after an optional `0x`; hexadecimal is case-insensitive and
  invalid characters are rejected. v2 amounts are unsigned words in the signed 64-bit range. v3
  amounts are signed two's-complement words whose magnitudes fit the signed 64-bit range; the two
  sides must have opposite signs. A pool must contain exactly one configured WBTC address, and both
  tokens must have positive configured decimals. Prices are USD stablecoin per WBTC; there is no
  minimum trade size and no stablecoin-versus-stablecoin pool.
- The `TradeAccumulator` is incrementally applied in batch order. It keeps the first/last order keys
  and prices, high/low, volumes and trade count. It is not serialized into the backfill checkpoint;
  the backfill checkpoint is a date cursor.
- `TradeAccumulator.to_candle` emits a candle only when at least one trade was applied.

## Export JSON

The top-level object is:

```json
{
  "schemaVersion": "1",
  "symbol": "WBTC/USD",
  "interval": "1d",
  "timezone": "UTC",
  "generatedAt": "2026-12-21T07:30:00Z",
  "source": "s3://aws-public-blockchain/v1.0/eth",
  "algorithmVersion": "1",
  "gaps": ["2025-01-02"],
  "candles": [
    {
      "date": "2025-01-01",
      "open": 100.00000000,
      "high": 104.00000000,
      "low": 99.00000000,
      "close": 103.00000000,
      "volume_wbtc": 2.00000000,
      "volume_usd": 202.00000000,
      "vwap": 101.00000000,
      "trade_count": 2
    },
    {
      "date": "2025-01-03",
      "open": 103.00000000,
      "high": 106.00000000,
      "low": 102.00000000,
      "close": 105.00000000,
      "volume_wbtc": 1.50000000,
      "volume_usd": 157.50000000,
      "vwap": 105.00000000,
      "trade_count": 3
    }
  ]
}
```

Metadata fields come from the project configuration (`symbol`, `interval`, `candle_timezone`,
`source.bucket` + `source.prefix`, `algorithm_version`, `json_precision`). `schemaVersion` is the
export contract version (1). `generatedAt` is the host clock in RFC3339 UTC. All string fields,
including `generatedAt`, are JSON-escaped. `gaps` lists UTC dates
strictly between the first and last selected candle that have no row. It is computed from the
selected rows, not from the source. Candle values are rendered with `json_precision` decimal places
(8). `--from`/`--to` are inclusive date filters; rows are sorted by date. The command returns the
document as data; `--out` writes the same string atomically.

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
| backfill_start_date | string | inclusive lower bound for the backfill (2020-05-01) |
| algorithm_version | string | candle provenance and export metadata |
| json_precision | i64 | export decimal places (8) |

The S3 source is anonymous. Secrets are environment variables, not configuration fields.

## Entry points

| Entry | Kind | Arguments | Grants | Output/effect |
| --- | --- | --- | --- | --- |
| `export-wbtc-ohlc` (`export_wbtc_ohlc`) | command | `--from`, `--to` dates; `--out` path | `fs,net`; `fs` write root for `--out` | JSON document on stdout, optional atomic file |
| `backfill` | job | none | `fs,net` | date cursor in job checkpoint `"done"`; candles upserted; progress per date |
| `daily_update` | job | optional positional `target` date | `fs,net` | 7-day window ending at target (default previous UTC day); checkpoint `"failures"` |
| `source_probe` | job | positional local/S3 object-store root | `fs,net` | progress item `objects=N rows=M` |
| `golden_sample` | job | positional UTC date and local Parquet directory | `fs,net` | upserts one candle; then use the normal export |

The export is read-only and uses a committed snapshot, so it can run while a writer holds the data
directory. It needs `net` for the table read through the object-store host.

The source probe is a local `file://` or S3 root verification helper. The backfill cursor is
`<job checkpoint>/done`; `--restart` clears it. The daily failure counter is `failures`; three
consecutive incomplete windows cause a panic and the systemd failure hook.

## Storage

The root package namespace is `wbtc_price_history`; the candle table is
`wbtc_price_history.candle`.

## Limits

- Only the ten configured pools and their WBTC/stablecoin pairs contribute.
- A day with no qualifying swap has no row. `gaps` contains only dates between selected candles.
- Candle days are UTC. The systemd timer owns the Europe/Berlin schedule.
- The source reader has no filters or predicate pushdown and reads the eight projected columns.
- The backfill cursor is date-level; an interrupted date is processed again in full.
- The daily correction window re-reads seven UTC days. The table has no per-candle revision history.
- The export reads a committed snapshot while a backfill is active; writes remain exclusive.
