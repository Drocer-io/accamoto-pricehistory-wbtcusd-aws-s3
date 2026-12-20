# Real-date sample and manual cross-check

## Source objects

Two AWS Public Blockchain Data Ethereum `logs` objects were downloaded and scanned with the project's
`std/parquet` shape and decoder:

- `2020-05-05`: `s3://aws-public-blockchain/v1.0/eth/logs/date=2020-05-05/`, 114,915,774 bytes,
  951,493 rows. A local scan found 0 logs at the ten configured pool addresses, so this date produces
  no candle. It is a no-trade sample.
- `2020-07-01`: `s3://aws-public-blockchain/v1.0/eth/logs/date=2020-07-01/`, 142,145,314 bytes,
  1,212,391 rows. A local scan found 13 configured-pool logs and 5 `Swap` topics, which produced the
  candle below.

Both objects have eleven nullable columns, Snappy compression, `topics` as a nullable list of
nullable strings and `date` as UTF-8 string. The project reads the eight columns it needs.

## Golden candle (2020-07-01)

The candle was produced from the downloaded object through the project's `golden_sample` job and
then exported with the normal export command:

```sh
curl -o /tmp/wbtc-golden-2020-07-01/logs-2020-07-01.parquet \
  'https://aws-public-blockchain.s3.us-east-2.amazonaws.com/v1.0/eth/logs/date=2020-07-01/part-00000-ac421047-fcb2-4aa7-aa6b-6be638f4a86c-c000.snappy.parquet'
DROCER_FS_READ_ROOTS="$PWD:/tmp/wbtc-golden-2020-07-01" \
  drocer run golden_sample --grant fs,net -- 2020-07-01 "file:///tmp/wbtc-golden-2020-07-01"
DROCER_FS_READ_ROOTS="$PWD" \
  drocer run export-wbtc-ohlc --grant fs --from 2020-07-01 --to 2020-07-01
```

Result from the export:

```json
{"date":"2020-07-01","open":9126.24728850,"high":9261.98983108,"low":9126.24728850,"close":9261.98983108,"volume_wbtc":0.01681201,"volume_usd":155.43281400,"vwap":9245.34389404,"trade_count":5}
```

The five trades are all configured Uniswap v2/v3 WBTC/stablecoin swaps. VWAP lies between low and
high and equals `volume_usd / volume_wbtc` (155.43281400 / 0.01681201 = 9245.34389404). The candle
row also carries the source partition, dataset version, algorithm version and first/last trade
references in `wbtc_price_history.candle`.

## Direct S3 validation

The earlier daily E7101 was the unset `DROCER_FS_READ_ROOTS` while reading `config.json`, not the S3
read; Drocer 0.10.0's detailed error made that explicit. With the read root set and the 0.10.0 S3
range-window fix, the daily job ran directly against S3 for target 2020-07-01:

```text
daily: 100% (7/7) item=2020-07-01 elapsed=764.9s rate=0.0/s eta=0.0s
daily: ok
```

The seven-day window 2020-06-25..2020-07-01 completed and the export produced the same 2020-07-01
candle shown above. The S3 projected read is therefore accepted; the local `golden_sample` job stays
as a verification helper. The full historical backfill uses the same reader and is an operational
run.

## Manual external cross-check

Public WBTC/USD references for 1 July 2020 put WBTC in the USD 9.2k area; for example the
[WBTC-USD history extract](https://huggingface.co/spaces/qywok/cryptocurrency_prediction/commit/2f549134b2d668304cbbced2dc63d3d989b238b0.diff?file=datasets%2FWBTC-USD.csv)
and [Coinranking's WBTC history](https://coinranking.com/coin/x4WXHge-vvFY+wrappedbtc-wbtc/historical-data?unit=months&page=2)
show BTC/WBTC around that level in early July 2020. The golden candle's low/high is
9,126.25–9,261.99 and its VWAP is 9,245.34, in the same range. This is a directional manual check,
not an exact match: the project's price is the set of qualifying Uniswap v2/v3 WBTC/stablecoin
trades, not a CEX-aggregate close. The 2020-05-05 no-trade result is consistent with the configured
Uniswap pools not being active in the source partition.

## Follow-up

When feature 0008 is fixed, rerun the daily/backfill path directly against S3 and compare the same
2020-07-01 candle. The `golden_sample` job is a verification helper, not the production path.
