# Design options for parallel processing and prefetching in Drocer

Context: [feature request 0026](0026-bounded-prefetch-parallel-pipelines.md).

This note lists 15 possible directions, not 15 separate requests. The aim is to separate the
safest, most general foundations from larger language and runtime changes. The project needs to
overlap independent S3 reads, preferably across dates, without weakening the single writer,
checkpointing, deterministic output or the no-shared-mutable-state rule.

## At a glance

| # | Proposal | Parallelism / mechanism | Placement | Main trade-off |
| --- | --- | --- | --- | --- |
| 1 | Ordered bounded prefetch iterator | Data + I/O; producer closure runs ahead of an ordered consumer | `std/iter` or job built-in | Best general fit; needs effect isolation and backpressure |
| 2 | Pure parallel map | Data; same pure function over collection items | `std/collections` extension | Simple and safe, but pure work only |
| 3 | Parallel reduce/fold | Data; associative tree reduction | `std/collections` | Deterministic CPU wins; requires an associative contract |
| 4 | Parallel `for`/comprehension | Data/task sugar; ordered result production | Language built-in | Ergonomic, but arbitrary side effects would recreate shared state |
| 5 | Structured task scope | Task; child tasks joined or cancelled with the parent | Runtime + language | General and safe; substantial runtime work |
| 6 | Futures/promises with `await` | Task; detached or joined tasks | Language built-in | Flexible; task lifetime, error and effect tracking are hard |
| 7 | Worker pool / channels | Task; immutable messages between workers | Standard library/runtime | General messaging, but service-shaped and a big semantic addition |
| 8 | Job DAG / parallel steps | Task; independent read-only steps run concurrently | Job runtime | Fits jobs; needs scheduler and journal semantics |
| 9 | Parallel multi-job execution with isolated stores | Task/process; separate writers, later merge | CLI/job/store | Enables sharded backfills; biggest storage/consistency change |
| 10 | Batch external-call APIs | I/O data; host fans out over known reads | `std/fs`, `std/net`, `std/parquet` | Easiest S3/HTTP prefetch; no arbitrary per-item code |
| 11 | Parallel Parquet decode/filter | Data; batches/columns decode concurrently | `std/parquet` host | Hides both CPU and latency; preserve batch order |
| 12 | Bounded read-ahead handles | Prefetch; explicit range lookahead | `std/fs`, `std/net` | Low-risk I/O latency hiding; caller manages memory/releases |
| 13 | Automatic/adaptive loop prefetch | Prefetch; compiler/runtime speculates from loop shape | Language/runtime | Most transparent, least predictable; effect/order risk |
| 14 | Parallel store scans / scatter-gather | Data/prefetch; concurrent page or key fetches | `std/store` | Read-only scans and snapshots; no write parallelism |
| 15 | Distributed workers | Task/data; remote pure/read-only tasks and results | Runtime/remote execution | Long-term scale; auth, serialisation, retries and data movement |

## Recommended sequence

### Foundation

1. **Ordered bounded prefetch iterator** (1), with host-driven read-only producer closures and the
   consumer as the sole writer.
2. **Host read-ahead** (10, 11, 12): batch reads, concurrent range fetches and parallel batch decode.
   These hide latency without introducing script-visible concurrent mutations.
3. **Pure data-parallel collection operators** (2, 3): easy wins where CPU, not I/O, is dominant.

This is the smallest coherent set that answers the project's need: prefetch N dates, overlap S3
range reads and keep all candle/checkpoint writes ordered.

### Later, if general task parallelism is needed

- **Parallel `for`** (4) as syntax over the prefetch iterator, not as an unrestricted side-effect
  loop.
- **Structured task scope** (5) before futures (6): children have an explicit parent, cancellation is
  deterministic and the parent owns writes.
- **Job DAG / parallel steps** (8) for durable, observable job-level parallelism.
- **Worker pools/channels** (7) only if Drocer is also intended for long-lived service-style work.

### Long-term or separate architecture

- **Parallel multi-job execution** (9) enables sharded backfills, but separate writers require a
  store-level sharding/merge or transaction design. It is not a small extension of the current
  single-writer store.
- **Automatic prefetch** (13) should be opt-in or hint-driven, not an invisible code motion that
  changes effect/order semantics.
- **Distributed workers** (15) is a separate scale-out project.

## Constraints to settle before choosing an API

- **Effect rules:** read-only producers may use pure and external read effects; writes, checkpoints,
  progress, logging and job control remain with the consumer. The checker or runtime must enforce
  this, not just document it.
- **Ordering and errors:** results are input-ordered; a failed item is reported at its position and
  no later item is committed. Cancellation must stop outstanding work.
- **Backpressure and memory:** limit in-flight items and result buffering; a slow consumer must not
  make the queue grow without bound.
- **Progress:** distinguish queued, in-flight and consumed work; only consumed items advance the
  job progress/checkpoint.
- **Runtime shape:** the host may use worker threads or async tasks, but the script consumer remains
  logically single-threaded and value semantics stay unchanged.
- **Observability:** per-item retries, timing and queue depth need trace-friendly diagnostics.
- **Testing:** a slow fake external host must prove N-in-flight, order, bounded buffering, failure and
  cancellation behaviour.

## Project-specific fit

The backfill can become an ordered `prefetch` over dates: the producers call the read-only S3
ingestion function, and the consumer remains responsible for accumulation, candle upserts,
checkpoint updates and progress. That avoids parallel store writes entirely. The same job also
benefits from reader-level prefetch and parallel Parquet decode within one date.
