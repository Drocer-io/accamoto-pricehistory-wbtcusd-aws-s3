# Feature request 0026: Bounded prefetch and parallel pipelines for I/O-bound jobs

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-22
- **Priority:** general-purpose I/O latency hiding and bounded parallel work
- **Status:** Partially delivered in the 22 December 2026 build
- **Drocer:** rebuilt 21 December 2026 build, SHA-256
  `0c5c08aee47bc4b25b9e4163f771588fc00f11b5da6491705213cc42aa86c70d`

## Summary

Drocer jobs can be I/O-bound, but the script runtime has no way to overlap independent reads. The
language explicitly has no `parallel for`, `spawn`, thread handle or shared mutable state, and
`std/process` is synchronous with a 60-second cap. This request asks for a general, host-managed
bounded prefetch/parallel-pipeline facility that preserves value semantics and keeps all writes in
the consumer.

## Motivation

The project's backfill is a serial loop over 2,418 independent dates. Each date reads an AWS S3
Parquet partition and then writes one candle and checkpoint entry. The S3 wait dominates wall time,
while the consumer's write/checkpoint phase is short and must remain single-writer.

The same pattern applies generally: fetch a series of independent inputs, process them in order,
and apply ordered side effects. A general primitive would let any job prefetch N upcoming inputs
without unstructured shared state.

## Proposed interface

A pull-based ordered prefetch iterator for jobs and iterators, conceptually:

```text
let results = prefetch(days, workers = 4) { |day| source.DayResult.ingest_day(day, cfg) }
for (result in results) {
    // consume in input order; write candles, checkpoint and progress here
}
```

Requirements:

- At most `workers` items are in flight; results are yielded in input order.
- The producer closure may use pure and external read-only effects. Store writes, checkpoint,
  progress, logging or other job-control effects must be rejected or unavailable in producers.
- The consumer remains the only writer/checkpoint/progress caller. Prefetched results are not
  durable; a crash or consumer error recomputes them.
- Backpressure bounds memory; no unbounded queue. Breaking the consumer cancels outstanding work.
- A producer error is reported at its input position; no later result is consumed or checkpointed.
- Results are data only; there is no shared mutable state between workers.

The host may implement this with worker threads or async host tasks; the script remains conceptually
single-threaded at the consumer boundary.

## Lower-level read-ahead

The same general facility should cover read-ahead inside a single object-store/Parquet scan:
bounded concurrent range reads and prefetch windows, preserving batch order and memory limits. That
hides S3 latency even when only one date is being processed.

## Verification

Add tests with a slow fake external host that prove `N` requests are in flight, order is preserved,
memory/backpressure is bounded, a failed item does not advance the checkpoint, and writes from a
producer are rejected.

This general request supersedes the narrower specific requests 0023 (S3 prefetch/concurrency) and
0024 (parallel date processing). Request 0022 (predicate pushdown/late materialization) remains a
separate data-reduction request. See [the 15-option design note](0026-parallelism-design-options.md)
for the overview and [the implementation handoff](0026-parallelism-proposals-handoff.md) for the
card-ready specification of all 15 proposals.


## Delivery status

The 22 December 2026 build, SHA-256
`550673ac87845f2379bc70fbf4883c69ee34b794bd2d1aaf661298a32ae1647b`, delivers the core ordered
`prefetch` iterator (P01), concurrent/prefetched Parquet scans (P11/P12), and adds `#[sharded]`
declarations plus the first lazy, still-sequential `parallel_map`. The project now uses P01 in the
backfill and daily jobs and P11/P12 in the source. The remaining proposals in the design note
(pure parallel collection operators, structured task scopes/futures, job DAGs, sharded stores and
distributed workers) remain open. See the [handoff](0026-parallelism-proposals-handoff.md).
