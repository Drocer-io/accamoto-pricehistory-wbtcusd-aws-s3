# Drocer parallel processing and prefetching: 15 implementation proposals

**Status:** handoff draft, card-ready  
**Date:** 2026-12-22  
**Target:** Drocer developer agent via mdBoard  
**Build context:** `drocer 0.10.0.preview`, rebuilt 2026-12-21, SHA-256
`0c5c08aee47bc4b25b9e4163f771588fc00f11b5da6491705213cc42aa86c70d`  
**Provenance:** raised from the WBTC/USD price-history backfill; this is a general-purpose
Drocer request, not a project-specific change. The same content is the source for feature request
0026 in that project.

This document is deliberately self-contained. It is a menu of 15 proposals, not a requirement to
implement all 15. It is structured so each `Pxx` section can become a card, with a small shared
foundation card first. Section 6 gives a suggested split and dependency order.

## 1. Context

Drocer jobs and commands run in a single logical execution context. The language explicitly has no
`parallel for`, no `spawn`, no thread handle and no shared mutable state. `std/process` runs a
child process synchronously, with a 60-second cap, and cannot launch a background prefetch worker.
Host functions can and do perform internal I/O, but there is no general way for a script or job to
overlap independent reads or run independent read-only work concurrently.

The motivating workload is a historical backfill of 2,418 independent UTC dates:

- each date scans an AWS S3 Parquet partition with roughly one million Ethereum log rows;
- the read is I/O-heavy; the single day is roughly 100–300 MB and is read through range requests;
- after decoding, the date produces one candle and one checkpoint update;
- the write/checkpoint phase is short and must stay strictly ordered and single-writer.

The project already moved its per-row pool filtering to a precomputed index and reduced one local
day to several seconds of CPU, but wall time is still dominated by serial S3 waits. Changing the
backfill to prefetch N date results would hide that latency while leaving writes in the consumer.
The same need arises in any I/O-bound job: fetch many independent inputs, process them in order,
then apply ordered effects.

This document therefore covers **data parallelism** (the same operation over many values or
batches), **task parallelism** (independent operation chains), and **prefetching** (starting I/O
before the consumer needs the result), with emphasis on the smallest general facility that preserves
Drocer's existing value, effect, writer and checkpoint model.

## 2. Goals

- A general, opt-in mechanism for bounded concurrent work and read-ahead that is reusable across
  jobs, commands, iterators, object stores and Parquet scans.
- Data-parallel operations for collections and columnar batches.
- Task-parallel mechanisms for independent read-only work, with structured lifetime and
  cancellation.
- Ordered, deterministic results where order is observable.
- Bounded memory and bounded in-flight work.
- Safe integration with the existing single writer, checkpointing, progress, grants, tracing and
  failure handling.
- No shared mutable state and no parallel writes to one store.

## 3. Non-goals

- Parallel writes to one data store or one table. Any sharded-write design is a separate store
  architecture (P09).
- Exposing threads, locks, atomics, shared cells or arbitrary mutable shared memory to Drocer
  Script.
- Detached background work that can outlive the consuming scope.
- Concurrency enabled implicitly by default.
- Distributed execution in the first delivery (P15 is long-term).
- Predicate pushdown and late materialization. Those are a separate, complementary data-reduction
  request; they reduce bytes read, whereas these proposals hide or parallelise the wait.
- Replacing `std/process` with a parallel process supervisor. Process execution remains a separate
  I/O effect.

## 4. Resolved cross-cutting semantics

These decisions apply to every proposal that supports concurrent producers, workers or readers.
They are deliberately stated once so each card can inherit them.

**D1 — Writer ownership.** The consumer/driver is the only caller allowed to mutate the data store,
set checkpoints, call `progress`, write logs or perform job-control effects. Producers/workers are
read-only. This is the invariant that lets the project keep one writer while reads overlap.

**D2 — Effect eligibility.** Producers may use pure computation and external **read** operations
(filesystem, network, object-store and Parquet reads). They may not write tables or stores, call
`progress`, mutate job/step state, write logs, run `std/process`, call `@sleep` or job-control
operations, or read a data-store snapshot unless a proposal explicitly provides one. The checker
must make this visible where the language supports effect annotations; the runtime must reject a
violation that reaches it. The exact annotation spelling is an implementation choice.

**D3 — Order and errors.** Results are consumed in input order, regardless of completion order. A
producer failure is reported at the input position that produced it; earlier results remain valid,
no later result is consumed or committed, and outstanding work is cancelled. If a producer returns
an error as data, it is paired with that item rather than aborting unrelated in-flight work unless
the API explicitly chooses a fail-fast mode.

**D4 — Bounded concurrency and memory.** Concurrency is explicit (`workers`, default 1) and capped
by host limits. At most `workers` items are in flight and result buffering is bounded. A slow
consumer creates backpressure rather than an unbounded queue. `workers < 1` is invalid.

**D5 — Cancellation and lifetime.** Consumer break, error, job cancellation or scope exit cancels
outstanding work, drops unneeded buffered results and releases resources. Work cannot outlive its
consumer/scope. There is no detached task handle.

**D6 — Durability.** Prefetched or in-flight results are not durable and are not checkpointed.
The consumer applies a result and records the checkpoint only after that result is consumed. A
crash recomputes outstanding work. A prefetched result must never cause a duplicate committed
write if the consumer is replayed.

**D7 — Progress and diagnostics.** Only the consumer advances job progress, and progress counts
consumed items. Workers do not call `progress` or log. A host may expose queue/depth/retry
diagnostics through the consumer or trace context; per-item diagnostics are returned as data/errors
and logged by the consumer.

**D8 — Runtime shape.** The host may use worker threads, an async executor or a mixture. The
script consumer remains logically single-threaded and sees ordinary values. Each worker gets an
isolated evaluator/effect context; script values and mutable job state are not shared between
workers. Tracing and grants must be propagated or scoped explicitly.

**D9 — Determinism.** For identical inputs and external reads, the ordered output is independent
of worker scheduling. Scheduling may change timing, progress report timing and trace order, but
must not change committed results. Clock/random external reads can make worker values
nondeterministic; tests use deterministic fakes.

**D10 — Parallel reductions.** Parallel reduction is only defined for an associative/commutative
pure combining operation. Grouping may differ from a serial left fold, so floating-point and
non-associative decimal results may differ; the API must document this and the serial fold remains
the exact ordered alternative. No parallel reduction may be used where regrouping changes meaning.

**D11 — Store reads and writes.** Read-only store access requires a consistent snapshot or an
explicitly documented isolation level. Multiple jobs must not write the same store concurrently;
P09 handles isolation/merge separately.

**D12 — Compatibility and testing.** Features are opt-in and additive; existing serial APIs keep
their behaviour. Concurrency controls are capabilities/options with safe defaults. Tests use a
slow fake external host rather than wall-clock sleeps, and verify in-flight count, order, bounded
buffering, cancellation, errors, effect rejection and resource cleanup.

## 5. Proposal catalogue

Each section is a candidate card. "Layer" indicates where the implementation belongs; "Wave"
is a recommendation, not a sequencing requirement. The API spellings are illustrative; the
semantics and acceptance criteria are the contract.

| ID | Proposal | Type | Layer | Wave | Suggested card |
| --- | --- | --- | --- | --- | --- |
| P01 | Ordered bounded prefetch iterator | Data + I/O | `std/iter` and/or job built-in | 1 | C04 |
| P02 | Pure parallel map | Data | `std/collections` | 1 | C05 |
| P03 | Parallel reduce/fold | Data | `std/collections` | 1 | C05 |
| P04 | Parallel `for` / comprehension | Data/task sugar | Language | 2 | C06 |
| P05 | Structured task scope | Task | Runtime + language | 2 | C07 |
| P06 | Structured futures / `await` | Task | Language | Alternative | C09 |
| P07 | Worker pool / channels | Task | Standard library/runtime | Later | C10 |
| P08 | Job DAG / parallel steps | Task | Job runtime | 2 | C08 |
| P09 | Parallel multi-job / sharded stores | Task/process | CLI/job/store | Later | C11 |
| P10 | Batch external-call APIs | I/O data | `std/fs`, `std/net`, `std/parquet` | 1 | C02 |
| P11 | Parallel Parquet decode/filter | Data | `std/parquet` host | 1 | C03 |
| P12 | Bounded read-ahead handles | Prefetch | `std/fs`, `std/net` | 1 | C01 |
| P13 | Opt-in loop prefetch hint | Prefetch | Language/runtime | Later | C12 |
| P14 | Parallel store scans / scatter-gather | Data/prefetch | `std/store` | Later | C13 |
| P15 | Distributed workers | Task/data | Runtime/remote | Research | C14 |

### P01 — Ordered bounded prefetch iterator

**Type/layer:** data + I/O; `std/iter` extension and/or a job-only built-in. **Wave:** 1 (core).
**Depends on:** the shared runner/effect contract C00.

**Intent.** Let a consumer prefetch up to N upcoming results while it processes the current one,
without exposing concurrency to the consumer or allowing workers to write.

**Illustrative API.**

```text
let results = prefetch(days, workers = 4) { day -> source.DayResult.ingest_day(day, cfg) }
for (result in results) {
    // consume one result in input order
    // write candle, set checkpoint, progress
}
```

The iterator should yield enough information to associate each result with its input item (or the
consumer can iterate input and results in lockstep). The exact wrapper is an API choice.

**Required behaviour.**

- At most `workers` producer evaluations are in flight. Producer results are consumed in input
  order; slow consumers apply backpressure.
- Producers use only pure and external read-only effects (D2). The consumer remains the only
  writer/checkpoint/progress caller (D1, D7).
- A producer error surfaces at its item position; no later item is committed; earlier consumed work
  remains durable. Breaking the consumer cancels outstanding work (D3, D5).
- A prefetched result is not durable; if the job stops before consumption it is recomputed (D6).
- The API must not depend on worker completion order and must not expose shared mutable state.

**Implementation route.** Host-managed task group with a bounded input window, ordered result
buffer and cancellation token. The producer closure may be evaluated in isolated evaluator contexts
or an equivalent host task abstraction. Consumer iteration is pull-based.

**Acceptance.**

- With a fake slow external producer and 20 items, `workers = 4`, at most 4 are in flight; results
  are ordered; the observed overlap is real.
- A slow consumer never allows more than the configured queued/in-flight bound.
- A failing item at position k yields/raises at k; positions after k are never consumed or
  checkpointed; positions before k survive.
- Consumer break/error cancels remaining workers; no thread/context/resource leak.
- A producer that attempts a store write, checkpoint, progress or log is rejected by check or
  runtime.

**Not in this card:** parallel writes, unstructured detached tasks, store snapshots, remote
workers, automatic scheduling.

### P02 — Pure parallel map

**Type/layer:** data; `std/collections` extension. **Wave:** 1. **Depends on:** C00.

**Intent.** Evaluate one pure function over collection items concurrently and return a list in
input order. This is the simplest data-parallel operation and does not introduce I/O.

**Illustrative API.**

```text
let squares = numbers.par_map(workers = 4) { n -> n * n }
```

**Required behaviour.**

- The function must be pure: no external effects, no store access, no writes, no logging/progress.
  If callers need external reads, use P01, not P02.
- Input and result lists preserve order; at most `workers` items are evaluated at once.
- Exceptions/errors from the pure function are reported deterministically; no partial mutable
  output is exposed. The input list is immutable.
- `workers = 1` behaves as a serial map; empty/single lists are valid.

**Implementation route.** Host-side parallel evaluation of pure closures over isolated evaluator
contexts; no host I/O. Could share the C00 worker runner but no effect context is needed for pure
code.

**Acceptance.** Ordered results for mixed sizes; max in-flight respected; pure results equal the
serial map; effect use rejected; no input mutation.

**Not in this card:** external reads, I/O prefetch, parallel reduce, ordered side effects.

### P03 — Parallel reduce/fold

**Type/layer:** data; `std/collections` extension. **Wave:** 1. **Depends on:** C00.

**Intent.** Reduce a collection with a pure associative/commutative operation using tree/partition
reduction, without a shared mutable accumulator.

**Illustrative API.**

```text
let total = values.par_reduce(workers = 4, identity = 0) { a, b -> a + b }
```

**Required behaviour.**

- The combine operation is pure and must be associative (commutative if the API advertises
  unordered partitioning); the identity is required and tested.
- Results are deterministic for the documented algebra. Grouping may differ from serial left fold;
  see D10 for floating-point/decimal caveats.
- Empty input returns identity; one item returns that item combined with identity as specified;
  at most `workers` partitions may be reduced concurrently.
- No external effects, store access, writes or progress in the combine operation.

**Implementation route.** Partition input, reduce partitions in workers, combine partition results
in the parent (or a tree) under the documented contract. Optionally expose `par_fold` only if it
provides an ordered exact-fold contract; the default is the associative reduce.

**Acceptance.** Integer sum, string concatenation with a suitable identity, empty/single lists,
deterministic results across worker counts; non-associative documentation test; effect rejection.

**Not in this card:** general ordered left folds, I/O, side effects, shared accumulators.

### P04 — Parallel `for` / comprehension

**Type/layer:** data/task sugar; language built-in. **Wave:** 2. **Depends on:** P01/P02 and C00.

**Intent.** Offer the familiar "parallel for" surface as deterministic result-producing syntax,
without turning it into an unrestricted side-effect loop.

**Illustrative API.**

```text
let results = par_for (item in items, workers = 4) { item -> produce(item) }
```

**Required behaviour.**

- The body is an expression producing one result per input; results are ordered. It is sugar over
  P01 (if reads are used) or P02 (if pure).
- Arbitrary store writes, checkpoints, progress and logging are rejected in the body. To apply
  ordered effects, consume the results and write in the caller.
- Input order, errors, cancellation, bounded in-flight work and D1–D12 semantics are inherited.
- The serializer/checker must make the restriction visible; a `par_for` must not silently become a
  general side-effect parallel loop.

**Implementation route.** Lower to the prefetch iterator or pure parallel map, depending on the
body's effects. Syntax can be a statement/comprehension built-in or a stdlib macro-like construct;
the semantics above are the requirement.

**Acceptance.** Same outputs as a serial map/read; no write effects allowed; worker limit; order;
error/cancel cases.

**Not in this card:** arbitrary side-effect `for`, unordered execution, store writes.

### P05 — Structured task scope

**Type/layer:** task; runtime plus language. **Wave:** 2. **Depends on:** C00.

**Intent.** Run independent read-only tasks concurrently inside a lexical scope, join them before
exit, and cancel siblings on failure. This is the safe general task-parallelism foundation.

**Illustrative API.**

```text
let value = scope {
    let a = task { read_a() }
    let b = task { read_b() }
    (await a) + (await b)
}
```

The spelling can use task handles or a structured block; the scope owns the tasks.

**Required behaviour.**

- Child tasks are read-only and obey D1/D2. The scope waits for all children before returning.
- The first error cancels siblings and is reported to the parent; results from successfully joined
  children are available only if the API chooses to expose partial results. No child may escape the
  scope.
- No writes, checkpoint, progress, logging or job control inside child tasks. The parent applies
  writes after the scope returns.
- Cancellation, resource cleanup, and nested scopes are defined. There is no detached task handle
  and no unawaited child at scope exit.

**Implementation route.** Host task group/structured concurrency runtime, with isolated effect
contexts and child result handles. The interpreter remains logically single-threaded at the parent.

**Acceptance.** Two slow reads overlap; join waits for both; one failure cancels the other; no child
write allowed; handles cannot escape; cancellation on parent unwind; no leaks.

**Not in this card:** writes inside tasks, transactions, detached tasks, channels, remote workers.

### P06 — Structured futures / `await`

**Type/layer:** task; language. **Wave:** alternative/design spike. **Depends on:** P05 direction.

**Intent.** Provide first-class future values for read-only work when a structured-scope-only API is
not expressive enough (for example, storing a pending read and choosing which one to await).

**Illustrative API.**

```text
let f = async { read_a() }
let g = async { read_b() }
let first = await f
```

**Required behaviour.**

- Futures are **scoped**: a future must be awaited or cancelled before its owning scope exits.
  Detached/escaping futures are not part of the first version.
- Future creation starts only read-only work (D2); writes/checkpoint/progress/logging remain in the
  consumer. Await propagates errors; cancellation is explicit and structured.
- A join/all combinator returns ordered results and cancels on failure as specified.
- No future value may escape a job or cross a checkpoint boundary.

**Implementation route.** Host async task values with scoped lifetime tracking and effect
restrictions. This is a larger semantic addition than P05 and is an alternative to, not a
prerequisite for, P05.

**Acceptance.** Overlap; await result/error; cancellation; unawaited future at scope exit is a
diagnostic/error; no writes; no escape; no leaks.

**Not in this card:** detached tasks, remote futures, shared mutable state, parallel store writes.

### P07 — Worker pool / channels

**Type/layer:** task; standard library/runtime. **Wave:** later. **Depends on:** C00 and P05 ideas.

**Intent.** Support a long-lived pool of read-only workers exchanging immutable messages through
bounded channels, for service-shaped or repeated-task workloads.

**Illustrative API.** A host-owned `Pool` with bounded `send`/`recv`, immutable message values,
worker closure, graceful shutdown, and error propagation. The exact API is design work.

**Required behaviour.**

- Bounded queues and backpressure; worker count explicit; no shared mutable cells.
- Messages are immutable values; workers return values/results, not mutations of parent state.
- Shutdown/cancel drains or aborts by a defined policy; errors and closed channels are observable.
- No store writes/checkpoint/progress inside workers; no `std/process` background execution.
- Deadlock/slow-consumer behaviour must be specified and tested.

**Implementation route.** Host channels/queues and worker evaluator contexts; possibly built on C00
and P05. This is not needed for a batch backfill and is a larger service-oriented API.

**Acceptance.** N workers process a bounded stream; backpressure; shutdown; worker error; closed
channel; no shared-state access; no leaks.

**Not in this card:** shared channels with mutable objects, service daemon lifecycle, writes.

### P08 — Job DAG / parallel steps

**Type/layer:** task; job runtime. **Wave:** 2. **Depends on:** C00, P05 support.

**Intent.** Let a job declare independent read-only steps and run them concurrently, while keeping
write steps and checkpoints serialized and journaled.

**Illustrative API.** A job graph/step declaration where each node has dependencies, effects and a
checkpoint identity. Read-only nodes without dependency edges may run concurrently; write nodes are
scheduled in a serialized stage.

**Required behaviour.**

- Independent read nodes may overlap; a node starts only after dependencies are complete.
- Write nodes run one at a time in a deterministic order; no parallel writes to the store.
- Each completed node and its idempotence key are journaled; resume skips completed nodes and
  recomputes incomplete/read-only work. A failed node cancels dependants/siblings as defined.
- Progress identifies node and consumed/completed work. Validation rejects a graph whose write
  nodes would be concurrent or whose reads lack the allowed effect grants.

**Implementation route.** Job-runtime scheduler over P05/C00, reusing the existing `step`/journal
format where possible. The DAG must be observable in job records/traces.

**Acceptance.** Two independent slow read nodes overlap; a write node waits; failure cancels;
resume skips completed nodes; two write nodes never overlap; progress is accurate.

**Not in this card:** parallel store writes, distributed scheduling, automatic DAG discovery from
imperative code.

### P09 — Parallel multi-job / sharded stores

**Type/layer:** task/process and store/CLI architecture. **Wave:** later. **Depends on:** store
sharding/merge design.

**Intent.** Run multiple independent jobs concurrently for different item/date ranges without
parallel writing to one store. This is the architecture needed for a truly parallel large backfill.

**Minimal shape.** A job/run can be assigned a shard (for example shard *i* of *n* or an explicit
date range). Each shard uses an isolated store/profile, maintains its own checkpoint, and later
merges into the destination store through a deterministic merge job. The merge/unique-key semantics
are explicitly defined (for example idempotent upsert per candle key). Shards must be disjoint for
the written keys.

**Required behaviour.**

- No two writers open the same store writable at once. Shards write separate stores.
- Shard assignment, checkpointing, failure/retry and completeness are explicit; gaps/overlaps are
  detected and reported.
- Merge is deterministic and idempotent; conflicts have a defined policy, not "last worker wins".
- Progress/reporting aggregates shards without confusing per-shard progress with global progress.
- This is a store/CLI architecture, not a change to P01/P05.

**Implementation route.** CLI/job shard arguments, per-shard profiles/checkpoint keys, a manifest,
and a merge job. Requires store-level design for multi-store reads/merges. Do not implement by
removing the single-writer lock.

**Acceptance.** Two shards process disjoint ranges into separate stores; merge yields a complete
union; resume/retry works; overlap/gap detection; no concurrent writer to one store.

**Not in this card:** parallel writers to one store, distributed consensus, remote workers.

### P10 — Batch external-call APIs

**Type/layer:** I/O data; `std/fs`, `std/net`, `std/parquet` host functions. **Wave:** 1.
**Depends on:** C00 (shared executor may be optional).

**Intent.** Provide ordered batch forms of common read-only calls so the host can fan out known
reads without exposing arbitrary worker closures.

**Illustrative API.**

```text
let results = fs.read_many(requests, workers = 4)
let replies = net.get_many(urls, workers = 4, limits = limits)
let metadata = pq.metadata_many(paths, workers = 4)
```

Each result is paired with its request index and either a value or a typed error.

**Required behaviour.**

- Bounded concurrency, ordered results, per-item errors, request-level timeouts and memory caps.
- No user closures, no writes, no store access, no progress/logging. These calls are read-only and
  reusable across commands/jobs.
- Large Parquet objects are not returned as one batch; use P11/P01 for streaming scans. Batch APIs
  document their size limits and stream/chunk policy.

**Implementation route.** Host fan-out over existing external operations; reuse C00 executor where
available. Results are ordered by request index; errors are data.

**Acceptance.** N slow fake reads overlap; results ordered; one bad item fails only its position;
memory/output caps enforced; no writes; grants preserved.

**Not in this card:** arbitrary per-item processing (P01), parallel Parquet scan (P11), streaming
huge blobs.

### P11 — Parallel Parquet decode/filter

**Type/layer:** data; `std/parquet` host reader. **Wave:** 1. **Depends on:** C00, optionally P12.

**Intent.** Decode and optionally filter Parquet batches/columns concurrently inside the reader,
while preserving batch order and bounded memory.

**Illustrative API.** Add options to the existing scan API, for example:

```text
scan_batches(paths, columns, batch_rows, workers = 4, prefetch_batches = 8)
```

**Required behaviour.**

- Up to `workers` batches/column segments decode concurrently; the scanner yields batches in the
  existing order. Optional `prefetch_batches` bounds read-ahead.
- No script concurrency; this is host-level. Grants, error types and cancellation match the current
  reader. No writes.
- Bounded memory by batch count/bytes; a slow consumer applies backpressure. Predicate pushdown and
  late materialization remain separate; if added, their semantics must not change result order.
- Metrics/exceptions identify the batch/segment and preserve the reader's typed errors.

**Implementation route.** Parallel worker pool inside the Parquet scanner, shared with C00 where
possible; per-worker decoder contexts; ordered output queue. The API can be an option rather than
a new scan type.

**Acceptance.** Output of serial vs parallel scan is identical for a representative Parquet file;
order preserved; max decode concurrency respected; memory bound; error/cancel; no writes; S3/local
paths both covered.

**Not in this card:** predicate pushdown, parallel writes, script-side parallel decoding.

### P12 — Bounded read-ahead handles

**Type/layer:** prefetch; `std/fs`, `std/net` handles. **Wave:** 1. **Depends on:** C00 or a
host I/O facility.

**Intent.** Let a consumer announce upcoming ranges before it needs them, so range GETs overlap
with reading/decoding, without changing read semantics.

**Illustrative API.**

```text
let handle = files.open(url)
handle.prefetch(offset, length, workers = 4)
let bytes = handle.read(offset, length)
```

The exact handle name/ownership is an API choice.

**Required behaviour.**

- Prefetch requests are hints for bounded ranges; returned data must be exactly what a normal read
  would return. Offsets/read semantics are unchanged.
- At most `workers` ranges are in flight; memory is bounded and prefetched data can be released.
  Errors are retained for the corresponding read; cancellation is explicit.
- No writes, store access, progress/logging. Grants apply. Callers may use prefetch with P01 or P11
  but no shared mutable state is exposed.
- A failed hint must not corrupt a subsequent read; the consumer can retry/fallback.

**Implementation route.** Host range-read queue in the object-store/file handle, with completion
futures internal to the handle and an explicit `release`/bounded cache. No script concurrency.

**Acceptance.** N ranges overlap; correctness equals serial reads; memory bound; error/cancel;
fallback on hint failure; no writes.

**Not in this card:** whole-file eager download, prefetch of future files/jobs, parallel writes.

### P13 — Opt-in loop prefetch hint

**Type/layer:** prefetch; language/compiler/runtime. **Wave:** later. **Depends on:** P01 (and
possibly P11).

**Intent.** Offer a safe, explicit way to let the runtime prefetch upcoming calls in a loop without
hand-writing a `prefetch` expression.

**Refined scope.** An explicit hint (for example on a function/loop or a wrapper call) marks a
read-only loop as prefetchable. The runtime may inspect its independent read-only iterations and
apply P01/P11 semantics. There is **no implicit automatic prefetch by default**; if static/runtime
analysis cannot prove independence and read-only effects, it falls back to serial execution and
reports the missed hint in diagnostics.

**Required behaviour.**

- The hint is opt-in; without it, loops remain serial. Only pure/read-only external work is
  eligible. Write loops, checkpoint/progress loops and store loops are rejected.
- The hint cannot change order, error position or effect ownership; it only overlaps the existing
  independent iterations. D1–D12 apply.
- The hint's fallback path must be explicit and tested; adding the hint must never change results.

**Implementation route.** Compiler/runtime lowering to P01/P11 with a guarded analysis pass;
initially perhaps a wrapper/builtin instead of annotations. This is an optimization feature, not a
prerequisite for P01.

**Acceptance.** Hinted loop overlaps N reads with correct order; unhinted loop stays serial;
write-effect loops rejected; analysis failure falls back; no result change.

**Not in this card:** fully automatic code motion across arbitrary loops, concurrent writes,
implicit background work.

### P14 — Parallel store scans / scatter-gather

**Type/layer:** data/prefetch; `std/store`. **Wave:** later. **Depends on:** store snapshot/version
design.

**Intent.** Make read-only store scans and point lookups overlap page/key fetches while seeing one
consistent snapshot.

**Illustrative API.** An option on read-only scan/get operations such as `workers` and
`prefetch_pages`, returning results in the existing order (or a documented deterministic order).

**Required behaviour.**

- Reads use a single consistent store snapshot/version; no worker writes. At most `workers` pages/
  keys in flight; bounded read-ahead. Result order and duplicate handling match the serial API.
- Snapshot lifetime, expiry, retry and error semantics are explicit. Writes remain serialized and
  cannot interleave with the snapshot.
- This does not enable parallel writes; it is read-only scatter-gather.

**Implementation route.** Snapshot-aware store scan executor over page/key reads; likely an
extension of C00, separate from store transaction/writer architecture.

**Acceptance.** Parallel and serial scans return identical records at a fixed snapshot; order;
concurrency/memory bounds; snapshot isolation; error/cancel; no writes.

**Not in this card:** parallel transactions, parallel writes, cross-store consistency.

### P15 — Distributed workers

**Type/layer:** task/data; runtime/remote execution. **Wave:** research. **Depends on:** P05/P06
semantics, serialization and security design.

**Intent.** Offload pure/read-only work to remote workers for scale beyond one host, while keeping
writes local and ordered.

**Minimal shape.** A remote read-only task closure and its arguments are serialized or content-
addressed; results/errors are returned; the parent consumes in order. Authentication, transport
(TLS), bounded queues, retries, timeouts and resource limits are specified. Remote workers may not
write to the local store or hold shared mutable state.

**Required behaviour.**

- Only pure/read-only tasks are remote; writes/checkpoint/progress/logging are local. Results
  preserve item order and D3/D5 semantics. Loss of workers cancels/retries by a defined policy.
- Capability/grant model covers remote network and allowed code; trace contexts propagate. No
  arbitrary remote process spawn.
- This is a separate distribution project, not a first implementation of P01–P14.

**Implementation route.** Remote executor protocol and task serializer; possibly built on a
structured task/future layer. Requires security review and operational tooling.

**Acceptance (research-grade).** Remote read result equals local; ordered results; failure/retry/
cancel; auth; no writes; resource caps; observability. Do not start this card before local
foundations are stable.

**Not in this card:** remote writes, distributed transactions, shared memory, code shipping without
review.

## 6. Suggested mdBoard card split

The cleanest split is **one card per proposal**, plus one shared foundation card. Cards C01–C14
cover P01–P15 except that P02/P03 share C05 and the MVP is deliberately small.

| Card | Covers | Depends on | Ready for grooming |
| --- | --- | --- | --- |
| C00 | Shared executor contract: effect eligibility, isolated worker contexts, bounded queue, cancellation, fake slow host/test harness, tracing hooks | none | Wave 0, first |
| C01 | P12 read-ahead handles | C00 | Wave 1 |
| C02 | P10 batch external-call APIs | C00 (may share runner) | Wave 1 |
| C03 | P11 parallel Parquet decode/filter | C00, optionally C01 | Wave 1 |
| C04 | P01 ordered bounded prefetch iterator | C00 | Wave 1, central |
| C05 | P02 pure parallel map + P03 parallel reduce | C00 | Wave 1 |
| C06 | P04 parallel `for`/comprehension sugar | C04/C05 | Wave 2 |
| C07 | P05 structured task scope | C00 | Wave 2 |
| C08 | P08 job DAG / parallel steps | C00, C07 and job runtime | Wave 2 |
| C09 | P06 structured futures | P05 direction; choose versus C07 | Alternative |
| C10 | P07 worker pool/channels | C00, C07 ideas | Later |
| C11 | P09 parallel multi-job/sharded stores | store/CLI sharding design | Later |
| C12 | P13 opt-in loop prefetch hint | C04 | Later |
| C13 | P14 parallel store scans | C00, store snapshot | Later |
| C14 | P15 distributed workers | C09/C00, remote security | Research |

**Dependency order.**

```text
C00
 ├─ C01 P12
 ├─ C02 P10
 ├─ C03 P11
 ├─ C04 P01 ── C06 P04 / C12 P13
 │            └─ C05 P02/P03
 ├─ C07 P05 ── C08 P08
 │            └─ C09 P06 alternative
 ├─ C10 P07 (later)
 ├─ C13 P14 (store snapshot)
 └─ C11 P09 (store/CLI architecture)

C14 P15 (research; after local task semantics)
```

**Recommended MVP.** Implement **C00 + C04 + C01 + C02 + C03**. This gives the motivating job an
ordered prefetch of date results, read-ahead within S3, batch read calls and parallel Parquet
decode, while keeping the consumer's writes/checkpoint/progress serial. C05 is a safe CPU-only
follow-on. Do not start P09/P15 before the simpler local facilities are stable.

**Cards must decide, not reopen:** API spelling, whether to use threads or async work internally,
exact default concurrency, and whether P06 is ever needed if P05 suffices. **Cards must not
reopen:** D1–D12 (single writer, read-only producers, ordering, boundedness, cancellation,
durability, no shared mutable state).

## 7. Cross-cutting acceptance tests

- A fake slow external host with deterministic barriers proves actual overlap and exact in-flight
  counts without wall-clock sleeps.
- Ordered outcomes under randomized completion order; errors at the correct input position; no
  committed work after failure.
- Backpressure at the configured queue bound; cancellation and leak checks.
- Effect-check tests for each forbidden operation (write, checkpoint, progress, log, process,
  job-control) inside producers/workers.
- Serial/parallel equivalence for pure map, reduce, Parquet decode and store reads; documented
  floating/decimal exception for parallel reduce.
- Job-level tests for checkpoint durability, replay/idempotence, progress counts and no duplicate
  writes.
- Trace/diagnostic tests for queue depth, retries and item identity.

## 8. Open implementation choices (not semantic blockers)

1. Exact syntax and naming (`prefetch`, `par_map`, `scope`, handles) and whether the API lives in
   `std/iter`, `std/collections`, a new module or a job built-in.
2. Worker runtime: OS threads, async tasks or a hybrid; and the per-worker interpreter isolation
   mechanism.
3. Default worker count and host-level ceiling; the project expects an explicit `workers` setting,
   but a safe default must be documented.
4. Whether P02/P03 accept external read-only closures; the semantic contract here reserves external
   reads for P01.
5. The P01 result wrapper (result only, or item+result) and error representation.
6. Whether P05 or P06 is the preferred task surface; both must not be introduced without a decision.
7. Store snapshot implementation for P14 and shard/merge mechanics for P09.

None of these changes D1–D12 or the acceptance criteria above.
