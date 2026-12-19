# Real-date sample and manual cross-check

## Source sample

The public object for UTC `2020-05-05` was inspected with the Drocer object store and Parquet reader:

- `s3://aws-public-blockchain/v1.0/eth/logs/date=2020-05-05/part-00000-a88d5f27-1b13-41ac-9b88-fa3bf17ec5c6-c000.snappy.parquet`
- size 114,915,774 bytes; 951,493 rows; 11 columns; Snappy; one row group.
- All columns are nullable. `topics` is a list of nullable strings and had null list values (184);
  `date` is a UTF-8 string. The project projects `address`, `topics`, `data`, `transaction_index`,
  `log_index`, `transaction_hash`, `block_number` and `date`.

This is the real-date source evidence for the batch. The project's synthetic fixture
`tests/fixtures/logs.parquet` is schema-equivalent but is not a slice of this object.

## Golden candle attempt

On 2026-12-19 the daily job was run against the 2020-05-05 target:

```sh
drocer --actor agent run daily_update --grant fs,net -- 2020-05-05
```

The seven-day window was 2020-04-29 through 2020-05-05. The job stopped with
`error[E7101]: Io` before producing a candle; the run manifest is `src/runs/daily_update.json` with
`outcome: diagnostic` and `detail: E7101`. A second attempt targeting `2020-05-11` (window
2020-05-05..2020-05-11) also stopped with the same `error[E7101]: Io`. The same failure occurred
again on the released Drocer 0.9.0 build after adopting #4407. The block-number-only probe
of the 2020-05-05 object succeeded in the Drocer acceptance research, so the failure is in the
eight-column projected read path, not in opening the object or its footer. The day was left without
a new candle and is pending for a retry. The real-date **candle** sample is therefore not yet
recorded; this document records the source-level real-date sample and the failed attempts rather
than inventing values.

## Manual external cross-check

Public WBTC/USD references around 2020-05-05 put the price in the high-thousands: for example the
WBTC-USD history extract at
[this Hugging Face commit](https://huggingface.co/spaces/qywok/cryptocurrency_prediction/commit/2f549134b2d668304cbbced2dc63d3d989b238b0.diff?file=datasets%2FWBTC-USD.csv)
and the [Coinranking WBTC history](https://coinranking.com/coin/x4WXHge-vvFY+wrappedbtc-wbtc/historical-data?unit=months&page=2)
show trading around the USD 9k area in early May 2020. This is a manual directional check only:
the project computes a USD stablecoin price from every qualifying Uniswap v2/v3 trade, not a
CEX-aggregate close, so the Candle is expected to be in the same range but not identical to those
references. The exact comparison is blocked on the failed real-date run above.

## Follow-up

On a host with working S3 access, rerun the daily job for 2020-05-05:

```sh
drocer --profile prod run daily_update --grant fs,net -- 2020-05-05
drocer run export-wbtc-ohlc --grant fs --from 2020-05-05 --to 2020-05-05
```

Record the open/high/low/close, volumes, VWAP, trade count and first/last references, then compare
against the external reference. If the projected read continues to hit an IO error, verify the
projection/read timeout on the Parquet host path; the block-number-only probe and the schema/footer
read both work.
