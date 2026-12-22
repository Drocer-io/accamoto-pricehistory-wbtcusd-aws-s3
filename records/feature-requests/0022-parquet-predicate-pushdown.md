# Feature request 0022: Parquet predicate pushdown and late materialization for address filters

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** performance; avoids materializing almost all rows and several columns
- **Status:** Resolved in the 22 December 2026 build
- **Drocer:** 21 December 2026 build, SHA-256
  `7a67248bb83a12bf1de11b1387ec84ce6324a2dadc872050c0be1088008156b7`

## Summary

The AWS Ethereum `logs` objects contain about a million rows per UTC day across all contracts. Only
the project's ten configured pool addresses qualify. The project now builds a lowercased pool index
once and rejects non-pool rows before extracting their remaining fields, which reduced a full local
day from 28.9 s to 4.9 s CPU. The Parquet scan still reads all eight projected columns and
materializes every row for the script before that filter.

## Evidence

- The 1 July 2020 object has 951,493 rows in 136 MB and produced 13 configured-pool logs / 5 swaps.
- The 5 May 2020 object has 951,493 rows in 110 MB.
- After the project's pool-index optimization, the full local 1 July pipeline takes 4.9 s CPU while
  the bare projected Parquet scan takes 1.16 s. The S3 day still takes about two minutes.
- The source has no predicate pushdown; the address filter is evaluated only after reading and
  constructing rows.

## Requested

- Accept a predicate over projected columns in the Parquet scan API (for example,
  `address IN [configured pool addresses]`) and evaluate it in the reader.
- Late-materialize the other columns only for matching rows or row groups, rather than reading every
  column for every row.
- Use row-group and page statistics for pruning where the statistics can prove a partition has no
  matching address. Addresses are not ordered, so late materialization is the expected primary win.
- Return matching batches without exposing non-matching rows to the interpreter, while preserving
  deterministic batch order and exposing rows scanned versus matched.

This would reduce both the bytes read from S3 and the per-row projection/interpreter cost for the
backfill and daily jobs.


## Resolution

Delivered in the rebuilt 22 December 2026 build, SHA-256
`550673ac87845f2379bc70fbf4883c69ee34b794bd2d1aaf661298a32ae1647b`: `pq.in_list`,
`scan_batches(..., filter = ...)` and `scan_batches_stats` push a UTF-8 string IN predicate into the
reader. The reader prunes row groups from statistics, requests page indexes and late-materializes
the remaining columns only for matching rows. The project now pushes its lowercased configured-pool
`address IN` filter. The local 1 July 2020 day, which previously took 4.3 s on this build without
the filter, now takes 0.44 s and produces the same five trades.
