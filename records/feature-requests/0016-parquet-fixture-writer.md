# Feature request 0016: A Parquet fixture writer or a Swap-log fixture builder

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** blocks a self-contained local source-to-candle fixture with qualifying swaps
- **Status:** Open
- **Drocer:** 21 December 2026 build, SHA-256
  `4a952558cfffb8875f8c6469a2daecd3d0b32e8b7afd043f7bb43c47ce3d3eed`

## Summary

The checked-in local Parquet fixture has two synthetic Transfer rows and no qualifying Uniswap swap.
Drocer exposes Parquet reading but no Parquet writing or fixture builder, so a local positive-swap
fixture can only be produced with external tooling.

## Evidence

`tests/fixtures/logs.parquet` has the eleven-column AWS `logs` schema, an address of `0xdeadbeef`
and Transfer topic data. It exercises projection and counting, not swap decoding. The project's
`std/parquet` surface scans existing objects; no writer appears in the stdlib.

A native end-to-end test with the local source path would need one object containing a Swap event
whose pool, token and data fields match the test configuration. Building that object from Drocer
would currently require an external Rust or Python Parquet writer.

## Requested

- Add a Parquet writer (or a test-only fixture builder) for typed records, sufficient to write the
  project's eight-column source projection and Snappy Parquet.
- Alternatively, document a supported Drocer-only route for generating local Parquet fixtures.

A small Swap fixture would let the source, decoder, accumulator and candle table be tested together
without S3.
