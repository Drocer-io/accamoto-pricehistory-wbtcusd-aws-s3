# Feature request 0023: Concurrent and prefetched S3 range reads for Parquet scans

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** performance; S3 wait is the largest share of each backfill day
- **Status:** Delivered in 22 December 2026 build; superseded by 0026 (general bounded prefetch/parallel pipeline)
- **Drocer:** 21 December 2026 build, SHA-256
  `7a67248bb83a12bf1de11b1387ec84ce6324a2dadc872050c0be1088008156b7`

## Summary

The backfill spends most of its wall time waiting on S3. A direct 16 MB range read from the same
public bucket measured about 3 MB/s, but the project's source scan effectively processes roughly
0.8–1 MB/s of object data and spends about 90 seconds per day waiting. The Parquet reader currently
appears to fetch its bounded range windows without enough read-ahead or concurrency to keep the
link busy.

## Evidence

- Current backfill at the time of measurement: about 27 seconds of CPU and 117 seconds of wall time
  per completed date (before the project-side pool-index optimization).
- After the project optimization, the full local 1 July 2020 day is 4.9 s CPU. The remaining wall
  time is S3.
- `curl` over a 16 MB byte range of the 5 May 2020 AWS object: 5.52 s, 3.0 MB/s.
- The project uses the object-store range-read path with bounded 4 MiB windows; source objects for
  later dates can exceed 1 GB.

## Requested

- Add bounded read-ahead and concurrent S3 range requests in the Parquet object-store reader so a
  scan can keep more requests in flight without unbounded memory.
- Expose a concurrency/prefetch tuning knob (with a safe default) and useful read/retry statistics.
- Allow independent objects in one date partition to be scanned concurrently and merged in a
  deterministic order.
- Preserve range-read correctness, retry behavior, and deterministic batch ordering.

This would target the largest remaining cost in the historical backfill.

## Superseded

This specific request is superseded by [0026](0026-bounded-prefetch-parallel-pipelines.md), which generalizes bounded prefetch and parallel execution for jobs and object-store scans.


## Delivery

The 22 December 2026 build, SHA-256
`550673ac87845f2379bc70fbf4883c69ee34b794bd2d1aaf661298a32ae1647b`, adds `concurrency` and
`prefetch` to `std/parquet` scans. `prefetch` bounds 4 MiB range windows read ahead; `concurrency`
bounds simultaneous requests. The project uses 4 and 8 per file and four date workers. This specific
request is still superseded by the general 0026, but its narrow capability is now available.
