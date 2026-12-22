# Feature request 0024: Parallel independent date processing for jobs and backfills

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** performance; the backfill is a serial loop over 2,418 independent dates
- **Status:** Superseded by 0026 (general bounded prefetch/parallel pipeline)
- **Drocer:** 21 December 2026 build, SHA-256
  `7a67248bb83a12bf1de11b1387ec84ce6324a2dadc872050c0be1088008156b7`

## Summary

The backfill processes one UTC date at a time. Each date is independent, but the job waits for one
date's S3 reads and decoding to finish before starting the next. Even with faster range reads, a
bounded worker pool over independent dates could overlap S3 latency and use more of the available
network and CPU.

## Evidence

- The current run has 2,418 dates remaining and completes roughly one date per 1.5–2.5 minutes.
- At the time of measurement, each date used about 27 seconds of CPU and 117 seconds of wall time;
  most of the time is waiting on S3.
- The job updates checkpoint `"done"` after each date and intends each date to be idempotent through
  candle upserts.

## Requested

- Provide a supported way for a job to process independent date partitions with a bounded number of
  workers while retaining safe checkpointing and resume behavior.
- Options that work for this project: a job-level parallel map over dates, or a documented data
  layout that permits parallel writers followed by a merge.
- Keep the writer/checkpoint semantics safe: a date is recorded only after its output is durable,
  and progress aggregates completed, in-flight and failed dates.
- Preserve deterministic final output and idempotent recomputation.

This should overlap network waits across dates and would combine well with request 0023.

## Superseded

This specific request is superseded by [0026](0026-bounded-prefetch-parallel-pipelines.md), which provides bounded parallel pipeline execution while keeping the consumer as the single writer.
