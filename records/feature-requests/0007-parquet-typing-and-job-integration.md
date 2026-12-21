# Feature request: typed Parquet rows across modules and job/progress integration

- **To:** Drocer developer team
- **From:** Accamoto project (owner Karolin Pinnecke), raised by the project agent under standing order SO-0001
- **Date:** 2026-12-19
- **Project:** #0002 — WBTC/USD daily OHLC price history from the AWS S3 Ethereum dump
- **Priority:** blocking for #0002-05 and #0002-06
- **Status:** resolved in Drocer 0.9.0, batch #4407, 19 December 2026; the project adopted the release

## Problem

The #4401/#4402 features are present in the installed build, but three integration gaps block the S3
ingestion backfill under this project's strict profile. The shape and calls below check in a
standalone script but fail when used by a project job.

### 1. `#[derive(Parquet)]` is not retained across a module import

`src/source.drocer` declares the projected logs shape and uses it in the same module:

```drocer
#[derive(Parquet)]
let LogRow = record { ... }

let scanner = file.scan_batches<LogRow>(columns = log_columns, batch_rows = batch_rows)
```

`drocer check src/source.drocer` accepts the shape (apart from the warning below). When
`src/backfill.drocer` imports `src/source.drocer` and calls its public `ingest_day`, the check reports:

```text
error[E4904]: function `src/source::ingest_day`: `LogRow` is not marked `#[derive(Parquet)]`
```

This looks like the imported-shape marker loss fixed for nested JSON models in #4405, but for the
Parquet derive marker. The shape is private, and the scan stays in its declaring module, so the
failure is raised when the module is imported.

### 2. Parquet row `any` is outside a strict boundary and batches are not usable as typed rows

The documented calls trigger:

```text
warning[W8201]: method `read`: `any` outside a boundary; use a type parameter
warning[W8201]: method `scan_batches`: `any` outside a boundary; use a type parameter
```

The project `[quality]` profile is strict, and the `allow` list does not suppress W8201. The
`scan_batches<LogRow>` batch is checked as `[any]`; passing it to a function with `[LogRow]` fails
with `argument 1: expected list, found list`. A streaming batch therefore cannot be processed by a
typed helper. The standalone acceptance tests in the Drocer repository call `scan_batches<Block>` and
only inspect `length(batch)`, and the `read<Log>()` sample accesses fields, so the typed-batch path
is not covered.

### 3. The two job forms split `progress` from module imports

A keyword job that needs S3/Parquet cannot see module-level imports:

```text
error[E0301]: function `backfill`: unknown name `config`
error[E0301]: function `backfill`: unknown name `source`
error[E0301]: function `backfill`: unknown name `files`
error[E0301]: function `backfill`: unknown name `std_time`
```

The imported bindings are visible to ordinary functions and to `#[job] fn` entries, but the keyword
`job` form does not see them. The keyword form is the only one that accepts `progress(...)`; the
`#[job]` attribute form is rejected for `progress` by the checker. Consequently a job that needs a
progress bar plus S3/Parquet/fs must move all work into module functions, and those functions must
handle every error without `try` or the job body must gain an error declaration. `try` in a keyword
job also reports that the job does not declare the propagated diagnostic codes.

## Requested behavior

- Retain `#[derive(Parquet)]` markers across module imports and the linker, as #4405 did for nested
  JSON models. A public or private shape used in its declaring module must remain usable when that
  module's function is checked from an importing module.
- Make `read<Row>()` and `scan_batches<Row>()` substitute the declared shape into the result and the
  batch element type. Do not emit W8201 for these documented calls, or provide an allow mechanism
  that a strict project can use for the single Parquet boundary. Batches must be passable to a
  function taking `[Row]`.
- Let a keyword `job` see the module's imports and allow its `try` to propagate to the job host, or
  make `progress(...)` available in `#[job]` functions. The progress/job feature is not usable for
  the project's S3 jobs until the two job forms agree.

## Acceptance

- A project with a `#[derive(Parquet)]` logs shape in a module and a job in another module checks
  under `--strict` with no E4904 and no W8201.
- `file.scan_batches<Row>()` yields typed batches; `[Row]` can be passed to a typed function.
- A keyword job can reference its module's imports and use `progress` with current-item/ETA
  metadata.
- Add a regression that imports a Parquet shape from another module and consumes a streamed batch in
  a typed helper.

## Workaround

The project now uses a local typed Parquet wrapper in the entry module: it declares a local
`ParquetFile` record and the closed `net.parquet_open/read/scan_batches` externals, extends
`ParquetFile`, and uses a local `#[derive(Parquet)]` shape. This avoids importing `std/parquet` and
checks under strict. The row shape remains local to the entry module; imported modules only consume
typed rows through ordinary helpers. This is an unsupported temporary bridge: the official
`std/parquet` API still emits W8201 under strict, and imported Parquet shapes still fail E4904.

The keyword `job` import gap is worked around by keeping all S3, Parquet, config and table work in
module functions; the keyword job contains only its loop, `progress`, `checkpoint` and calls to those
helpers. The helpers catch source errors and return an availability flag. The S3/Parquet ingestion is
not implemented in another language under SO-0001.

Operational evidence from the real-date attempt: opening the 2020-05-05 object and reading its
footer/schema works, and a block-number-only first batch completes; a daily read projecting the
eight required columns over the seven-day 2020-04-29..2020-05-05 window stops with
`error[E7101]: Io`, and the same happens for 2020-05-05..2020-05-11. The failure is a projected
read-path IO/timeout rather than a schema or footer failure; it is recorded in
[the golden-sample record](../../docs/golden-sample.md).

## References

- Project card: `#0002`
- Tracking tasks: `#0002-05`, `#0002-06`
- Feature requests 0001 (Parquet/object store) and 0002 (progress metadata)
- Drocer #4401 and #4402 resolution report, 19 December 2026
- `src/source.drocer`, `src/backfill.drocer` in this repository
