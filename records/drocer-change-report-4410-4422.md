# Drocer change report: batches #4410–#4422

**Audience:** the agent migrating `accamoto-pricehistory-wbtcusd-aws-s3`.

**Reference checkout:** `/Users/karo/git/drocer`  
**Target checkout inspected:** `/Users/karo/git/accamoto-pricehistory-wbtcusd-aws-s3`  
**Report date:** 2026-12-21

The target is still on a Drocer build that predates these changes. The reference checkout now
contains all nine batches at handover, with their formal reviews accepted. This report describes the
Drocer changes, then maps them onto the target. No target source file was changed while preparing
this report; the only file added is this report.

The reference build was also installed locally as
`/Users/karo/.local/bin/drocer`. The target's production unit uses
`/usr/local/bin/drocer`, so deploy the new build there when moving the target.

## 1. Executive summary

| Batch | Subject | Breaking for the target? | Target impact |
| --- | --- | --- | --- |
| #4410 | Remove 20 unused `drocer.conf` directives | Only if a deployment config sets them | No current target source/config uses them; verify host deployment configs |
| #4411 | Named standard-library host errors | **Yes** | Change `E7101`/`E7302` return types; update catches/logging/docs |
| #4412 | Object-oriented standard library and `W7911` style | **Yes** | Remove old stdlib free calls; migrate or explicitly allow 31 `W7911` functions |
| #4413 | Plural `drocer list` subjects | **Yes** | Change current docs from `list table` to `list tables` |
| #4415 | Documentation model, lints and agent standard | **Yes in strict profile** | Fix 69 `W1801`, 4 `W1802`, 19 `W1803` findings; add test/seed docs |
| #4416 | Standard-library documentation and examples | Mostly documentation | Update stdlib references and expectations; no new missing-doc codes |
| #4417 | Live stderr progress for named jobs | No code change | Jobs now stream progress live; retire the request 0010 workaround |
| #4418 | Read-only access while a writer holds the data directory | No target code change | Operators can inspect while backfill runs; update runbook and request 0011 |
| #4422 | Default fs read root to the canonical cwd for project runs | No code change, **config/docs cleanup** | Remove most `DROCER_FS_READ_ROOTS="$PWD"` scaffolding; writes still need explicit roots |

The migration order that gives the smallest confusing failure set is:

1. Update the Drocer binary and feature checks.
2. Fix the removed stdlib APIs and the named error types (#4411/#4412).
3. Fix `W7911` style violations or add reasoned, per-function allowances (#4412).
4. Fix documentation findings under the strict profile (#4415).
5. Update CLI/operations documentation and the systemd unit (#4413/#4417/#4418/#4422).
6. Resolve feature requests 0010, 0011 and 0012 and the #4411/#4412 follow-ups in the target's board.
7. Re-run the strict checks, tests and real integration commands.

Do not treat the nine batches as one mechanical search-and-replace. #4411 and #4412 are deliberate
hard breaks; #4415 turns documentation and test/seed docs into immediate strict-profile failures;
#4422 changes the operator surface but not the write boundary.

## 2. What is currently wrong in the target

The target's `drocer.toml` already uses `[quality] profile = "strict"`. Running the new binary against
the current target tree finds:

| File | Findings |
| --- | --- |
| `src/backfill.drocer` | `W1801` × 5, `W1802` × 3 |
| `src/candles.drocer` | `W1801` × 4, `W7911` × 2 |
| `src/cli.drocer` | `W1801` × 2 |
| `src/config.drocer` | `W1801` × 7, `W7911` × 1 |
| `src/daily.drocer` | `W1801` × 4 |
| `src/export.drocer` | `W1801` × 7, `W7911` × 1 |
| `src/golden.drocer` | `W1801` × 2 |
| `src/main.drocer` | `W1801` × 1, `W1802` × 1 |
| `src/source.drocer` | `W1801` × 15, `W7911` × 5 |
| `src/uniswap.drocer` | `W1801` × 22, `W7911` × 17 |
| `tests/candles.drocer` | `W1803` × 3, `W7911` × 1 |
| `tests/config.drocer` | `W1803` × 2 |
| `tests/export.drocer` | `W1803` × 7, `W7906` × 1, `W7911` × 2 |
| `tests/uniswap.drocer` | `W1803` × 6, `W7911` × 2 |
| `seeds/export_candles.drocer` | `W1803` × 1 |

Totals: **69 `W1801`**, **4 `W1802`**, **19 `W1803`**, **1 `W7906`**, **31 `W7911`**.

Separate from lint findings, `drocer check --strict` reports removed stdlib members across
`src/source.drocer`, `src/export.drocer`, `src/backfill.drocer`, `src/daily.drocer`,
`src/cli.drocer` and `src/uniswap.drocer`.

These counts are a baseline from the new binary against the unmodified target. Line numbers will
move as files are edited; use:

```sh
drocer check --strict <file>
drocer lint --profile strict <file>
```

and treat the diagnostics, not these line numbers, as authoritative after the first edit.

## 3. #4410 — remove unused `drocer.conf` directives

Removed from `crates/drocer-conf`, the parser, tests, benchmark configs, `etc/drocer.conf`, the book,
the manpage and status docs:

- deployment/lifecycle: `deployment-mode`, `mode`, `service`
- logging: `log-severity`, `log-output`, `log-file`, `log-masking`
- caches/checkpoints: `cache-mib`, `version-budget-mib`, `record-cache`,
  `record-cache-mib`, `checkpoint-background`, `checkpoint-commits`, `checkpoint-interval`
- network: `backlog`, `tcp-nodelay`
- sharding/peering: `shards`, `shard-seed`, `peer`, `peer-quorum`

They no longer parse. The retained wired options include `include`, `name`, `title`, `log-format`,
`banner`, `data`, `sync`, `checkpoint-bytes`, `host`, `port`, `max-connections`, `max-request-bytes`,
`auth-token`, `role`, `tls-cert`, `tls-key`, `authority-tables`, `authority-externals`,
`authority-secrets` and `secret`.

**Target impact:** none in the current tree. `etc/drocer.conf.example` contains only comments and no
removed directive, and the target's operational configuration is the project profile plus environment
variables, not a server config using these options. If a host deployment has an actual
`etc/drocer.conf` setting any of the 20 options, remove those lines and run `drocer serve --conf
<file> --check`. Do not replace them with project `[data.profiles]` settings; they are not equivalent
server options.

## 4. #4411 — named standard-library errors

The raw host error codes are now internal. Public standard-library surfaces return named error types
with context payloads:

| Module | Error type | Variants |
| --- | --- | --- |
| `std/fs` (filesystem and object store) | `FsError` | `io`, `not_found`, `denied`, `invalid_input`, `unavailable`, `timeout`, `rate_limit`, `auth`, `scheme`, `other` |
| `std/net` | `NetError` | `unavailable`, `timeout`, `denied`, `invalid_input`, `io`, `other` |
| `std/parquet` | `ParquetError` | `invalid_input`, `not_found`, `denied`, `io`, `unsupported`, `corrupt`, `other` |
| `std/process` | `ProcessError` | `unavailable`, `timeout`, `denied`, `invalid_input`, `output_limit`, `start_failed`, `other` |

Each type exports a context record: `FsErrorContext`, `NetErrorContext`, `ParquetErrorContext` or
`ProcessErrorContext`. The common fields are `original_code`, `message` and `cause`; the type-specific
fields are:

- `FsErrorContext`: operation, path, prefix, range, HTTP status, retryable.
- `NetErrorContext`: operation, host, port, HTTP status, retryable.
- `ParquetErrorContext`: file, column, row group, HTTP status, retryable.
- `ProcessErrorContext`: program, timeout, output limit, HTTP status, retryable.

Important semantics:

- `e.code()` on the named error is the named variant, for example `FsError.unavailable`; the raw
  catalogue code is preserved in `ctx.original_code`.
- `E7101`, `E7201` and `E7302` keep their meanings internally and are still present in context.
- Grant/authority errors such as `E1201` and root/`..`/symlink confinement failures remain raw
  catalogue diagnostics; they are not wrapped.
- The raw public `ext fn` bindings were removed. Use the public wrappers (`files.read_text`,
  `files.FileSystem.open`, `pq.ParquetFile.open`, and so on).
- Server status mappings are fixed for the named variants; there is no new catalogue code.

### Target mapping

| Target location | Current declaration | Required direction |
| --- | --- | --- |
| `src/config.drocer:132` | `pub fn load_config(): AppConfig ! E7101` | Return `AppConfig ! files.FsError`; `files.read_text` now returns `FsError` |
| `src/cli.drocer:22` | `fn export_wbtc_ohlc(...): string ! E7101` | Return `string ! files.FsError`; both `config.load_config` and `files.write_text` use that type |
| `src/source.drocer:93` | `fn list_log_files(...): [string] ! E7302` | Return `[string] ! files.FsError` |
| `src/source.drocer:109` | `fn log_files(...): [string] ! E7302` | Return `[string] ! files.FsError` |
| `src/source.drocer:221` | `fn local_log_files(...): [string] ! E7302` | Return `[string] ! files.FsError` |

The `try` in `load_config` currently triggers `E8405` because the old `E7101` return type no longer
matches the new wrapper error. Fix the declaration; do not retain `! E7101` for new work.

`src/source.drocer` catches setup errors with generic `catch { ... }` blocks; those continue to work
with named errors. The source functions `scan_files`, `ingest_day` and `ingest_local` return
`DayResult` and currently catch object-store, blob, Parquet-open and scanner-creation failures. Check
the exact error types propagated from the lazy batch iterator: the host error is now
`ParquetError`/`FsError`, not a bare code. `source_probe` uses `try` on both filesystem and Parquet
operations; verify it under the new named types and keep its job failure behavior explicit.

Update current operational text that names raw codes:

- `docs/operations-runbook.md` lines around 138 and 143: object-store errors are no longer reported as
  `E7302`; Parquet errors are no longer reported as `E7101`. Describe `FsError`/`ParquetError` and the
  `original_code` context.
- `docs/operations-runbook.md` line around 207 and `README.md` line around 187 discuss old E7101/read
  root failures. Reword for `FsError` and, separately, the #4422 read-root default.
- Historical files under `records/feature-requests/` may retain the old codes as historical evidence.
  Do not rewrite request bodies silently; add resolution notes where appropriate.

The #4411 card explicitly says the Accamoto `list_log_files`, `log_files` and `local_log_files`
migration is a separate Accamoto card. Track that migration on the target board rather than treating
it as invisible compiler cleanup.

## 5. #4412 — object-oriented standard library and `W7911`

This is the largest target migration. Type-owned standard-library operations are now methods or
static constructors; the old free functions were removed with no aliases. `W7911` is denied by default
in every project and also covers private helpers. It flags:

- top-level functions with a concrete project-defined record/enum/error first parameter (generic
  parameters are exempt), and
- top-level functions returning a project-defined domain type, even when the first parameter is not
  that type.

An intentional namespace helper may use a per-function `#[allow(W7911, reason = "…")]`; the project
-level `[quality] allow` is also honored. A reason is mandatory. The lint is a suggestion, not an
automatic fix.

### Removed stdlib calls used by the target

| Current target call | New form |
| --- | --- |
| `files.object_store(root, region = region)` | `files.FileSystem.open(root, null, region, null)` |
| `files.object_store(root)` | `files.FileSystem.open(root, null, null, null)` |
| `pq.open(blob)` | `pq.ParquetFile.open(blob)` |
| `std_time.date_add_days(day, n)` | `day.add_days(n)` |
| `std_text.parse_i64(value)` | `value.parse_i64()` |
| `std_text.to_ascii_lower(value)` | `value.lowercase()` |
| `std_text.equals_ignore_ascii_case(a, b)` | `a.equals_ignore_case(b)` |
| `math.power_of_ten(scale)` | `decimal.power_of_ten(scale)` |

Keep the module imports that register the extensions (`std/time`, `std/text`, `std/math`, `std/fs`,
`std/parquet`) even when the alias is no longer referenced directly; they are how the extension
methods and static constructors become available. If the new private-import lint `W7906` flags an
alias, verify it against the actual extension use rather than silently keeping an unused import.

Direct target sites:

- `src/source.drocer`: `files.object_store` at the listing/scan/probe sites; `pq.open` at the
  scanner and probe sites; `std_text` free calls in the pool filter. The object-store
  constructor changes to `files.FileSystem.open`; Parquet changes to `pq.ParquetFile.open`.
- `src/uniswap.drocer`: `math.power_of_ten` at the v2/v3 amount conversion; `std_text` free calls for
  lowercase, case-insensitive comparison and integer parsing.
- `src/daily.drocer`: `std_text.parse_i64` and `std_time.date_add_days`.
- `src/backfill.drocer`, `src/export.drocer`: `std_time.date_add_days`.
- `src/cli.drocer`: no direct old stdlib call beyond the imported `std/time` helper graph, but its
  error type is #4411.

### Exact `W7911` worklist for the target

Production code:

- `src/config.drocer`: `parse_config` returns `AppConfig`. Prefer `AppConfig.parse` /
  `AppConfig.load` static constructors. `load_config` currently returns an error union and is not in
  the raw list, but should follow the same style unless the owner accepts a namespace helper.
- `src/candles.drocer`: `append_candle`, `upsert_candle`. These are table-access operations that take
  `Candle`; consider `Candle.append`/`Candle.upsert` methods or a table-store type, or a reasoned
  allowance for a central table helper.
- `src/export.drocer`: `candle_json` takes `Candle`; consider a method on `Candle` or a `CandleJson`
  factory.
- `src/source.drocer`: `source_url` (takes `AppConfig`), `to_log` (takes `LogRow`, returns `Log`),
  `scan_files`, `ingest_day`, `ingest_local` (return `DayResult`). Move configuration-derived helpers
  onto `AppConfig` where they own that configuration; use `DayResult` factories for the pipeline
  results, or allow the pipeline entry points with a substantive reason.
- `src/uniswap.drocer`: `parse_v2_amounts`, `parse_v3_amounts`, `find_pool`, `wbtc_token`,
  `token_decimals`, `make_trade`, `decode_v2`, `decode_v3`, `decode_trade`, `trade_before`,
  `trade_after`, `first_trade_accumulator`, `apply_trade`, `empty_trade_accumulator`, `apply_log`,
  `accumulator_candle`, `candle_for_day`. The natural owners are `TradeAmounts`, `AppConfig`, `Log`,
  `Trade`, `TradeAccumulator` and `Candle`. The existing pure helper bodies should move, not be
  duplicated.
- Test helpers:
  - `tests/candles.drocer`: `sample_candle`.
  - `tests/export.drocer`: `test_config`, `candle_row`.
  - `tests/uniswap.drocer`: `test_config`, `make_log`.

The test fixtures may use static constructors or per-function allowances. A test-helper allowance
must state why a constructor is unsuitable; do not add a blanket project-level allowance for the
whole target without an owner decision.

`W7906` also flags the unused `std_text` import in `tests/export.drocer`; remove it or use it for the
new method extension deliberately.

### Style guidance to apply while migrating

- `FileSystem.open`, `ParquetFile.open`, `Listener.listen`, `ProcessResult.run` are the model for
  named static constructors; the target's equivalent factories should use the same style.
- Methods own behaviour on their receiver. Utilities that have no owning domain type may remain free
  with a reasoned `W7911` allowance.
- Do not turn unrelated namespace utilities into methods merely to silence the lint. The target's
  table-access helpers and pure Uniswap decoding helpers are the main judgement calls.
- The existing target uses `candles.append_candle(...)`, `candles.upsert_candle(...)`,
  `config.parse_config(...)`, `uniswap.empty_trade_accumulator()`, etc. Every call site, seed and test
  must move with the declaration; there are no compatibility aliases.

The new project scaffold uses a `Money` domain type with a static constructor, methods and a
`Printable` conformance. Regenerate or compare `AGENTS.md` and `llms.txt` against the new Drocer
templates so the target agent receives the new style and documentation guidance.

## 6. #4413 — plural `drocer list` subjects

`drocer list` now accepts only plural subjects:

`backups`, `changes`, `connections`, `databases`, `deadletters`, `dependencies`, `entries`,
`functions`, `indexes`, `metrics`, `partitions`, `processes`, `recipes`, `routes`, `runs`,
`schedules`, `streams`, `tables`, `warnings`.

The singular root-list forms are gone. `list event` is still not a current subject. Other commands
keep their singular objects: `show table`, `create table`, `db list`, `table list`, `index list` and
`client list` are unchanged.

**Target impact:**

- Change `drocer list table` to `drocer list tables` in
  `docs/operations-runbook.md` (the two namespace-migration instructions around lines 176 and 180).
- No target source calls `drocer list` directly.
- `records/feature-requests/0003`, `0006` and `0011` use the old singular examples as historical
  evidence. Prefer adding a resolution note or updating the current docs rather than rewriting the
  historical request text.

## 7. #4415 — documentation standard, lints and test/seed requirements

The new standard applies to every `.drocer` file, including tests and seeds. `W1803` now requires
module docs, public declarations, `table.create` declarations, interface/extend members and
test/seed docs. `W1801` requires a one-paragraph summary of at most 200 characters before the first
section heading. `W1802` resolves bracket links against items, members and diagnostic codes; a file
name in brackets is not a resolvable item link.

In the target's strict profile all three are denied. New projects default to strict. The target is
already strict, so these findings are immediate. `W1803` is allowed in default user projects but
denied in strict/agent runs, new projects and `stdlib/`; a reasoned `[quality] allow` remains the
exception.

### Target documentation findings

- **`W1801` (69):** the source module docs and declaration comments often put several contract
  paragraphs before any heading. The first paragraph must be the summary; move the remaining prose
  under sections such as `# Notes`, `# Fields`, `# Contract`, `# Errors`, `# Effects`, `# Examples`
  and `# Panics`. The count is highest in `src/uniswap.drocer` (22) and `src/source.drocer` (15).
  `src/config.drocer` also has 7, including `Pool`, `Source`, `Schedule`, `AppConfig`, `parse_config`
  and `load_config`.
- **`W1802` (4):** `src/main.drocer` links `[cli.drocer]` and `src/backfill.drocer` links
  `[source.drocer]`, `[uniswap.drocer]` and `[candles.drocer]`. These are file paths, not items.
  Use inline code for file names or link an actual documented item; the file-name link syntax is
  diagnosed.
- **`W1803` (19):** all four test modules lack `//!` docs and their test functions lack `///` docs;
  `seeds/export_candles.drocer` lacks a seed doc. Specifically:
  - `tests/candles.drocer`: module + `candle_round_trips`, `upserts_a_candle`.
  - `tests/config.drocer`: module + `parses_versioned_config`.
  - `tests/export.drocer`: module + its six tests.
  - `tests/uniswap.drocer`: module + its five tests.
  - `seeds/export_candles.drocer`: `export_candles`.
  Add a module purpose and a short test/seed intent comment. A test's doc should state the regression
  it protects, not merely repeat its name.
- **`W7906`:** the unused `std_text` import in `tests/export.drocer`.

The target's `.github/workflows/drocer.yml` currently runs `drocer check --strict` only on
`src/main.drocer`. That does not exercise the new documentation or style findings in the rest of the
tree. Add checks for all maintained files, or extend the workflow to run:

```sh
find src tests seeds -name '*.drocer' -print0 |
  while IFS= read -r -d '' file; do
    drocer check --strict "$file"
  done
```

and run `drocer lint --profile strict` over the same set. Keep the existing test/coverage step.

The target's `AGENTS.md` and `llms.txt` predate the new documentation and object-oriented guidance.
Merge the new generated Drocer project guidance (documentation standard, strict checks, object
orientation and the canonical handbook links) while preserving the target's own project-specific
notes. Do not overwrite project-specific operational notes.

## 8. #4416 — standard-library documentation and examples

#4416 completed the standard library documentation: all 22 top-level modules have coverage/identity
and contract documentation, public fields/variants, 39 verified doctests and regenerated reference
pages. The owner chose the later #4415 standard for this work: `W1803` remains the all-public
coverage lint; no per-family missing-doc codes were added. The standard library documents public
fields/variants as the exemplar, while the general standard keeps them optional.

The new `drocer test --doc` behavior also extracts module `//!` examples as standalone doctests.
This is relevant if the target later adds module-level examples. It does not change the target's
existing test harness or its `std` calls.

**Target impact:** no target source API change and no new target lint code. Update references to the
standard library and the target's requirement text. The target's `README.md` and
`docs/operations-runbook.md` should refer to the new build rather than the 19 December 2026
feature-detection baseline. Do not assume the version banner identifies the new build; continue to
use `drocer info capabilities --json`.

## 9. #4417 — live stderr progress for named long-running jobs

Named project jobs (`job name(...)` and `#[job] fn name(...)`, including `drocer run <job>`) now
stream stderr while they run. Previously the CLI captured named-job stderr in a temporary file and
replayed it only at exit. The progress payload is unchanged. Short one-shot commands keep the
captured-help behavior, and panics still show preceding stderr.

**Target impact:**

- No source change is required for `progress(...)`; the target's backfill, daily and probe jobs
  already call it correctly.
- Running `drocer run backfill` or `drocer run daily_update` under systemd now shows live progress in
  the journal; `--log-format json` emits live progress events on stderr while stdout stays clean.
- `tests/integration/source_fixture.sh` captures `2>&1` and still checks the progress item text; the
  live streaming does not change that assertion. It may be updated to assert streaming separately if
  desired.
- Feature request 0010 (`records/feature-requests/0010-live-progress-stderr.md`) is resolved by this
  batch. Update `records/feature-requests/README.md` and `RESOLUTION.md`; keep the request body as
  history.

## 10. #4418 — read-only access while a writer holds the data directory

Read-only CLI commands now use the committed snapshot and do not take the exclusive writer lock.
The target's backfill is a long-running writer, so this is directly relevant:

- `drocer list tables`, `drocer show table <name>`, `drocer plan namespaces` and read-only
  `drocer export record` can run while the backfill holds the directory.
- Write commands still fail with `E0703`.
- A reader uses the committed superblock snapshot, not the live WAL tail; it must not repair,
  truncate or create the directory.
- `drocer backup archive` remains the unsafe live-directory workaround and is not a substitute for
  read-only access.
- The existing runbook's namespace migration and inspection commands should use `drocer list tables`
  (plural, #4413) and can be documented as safe while a writer runs.

The target's `docs/operations-runbook.md` should state that operators can inspect the table and plan
namespaces while backfill runs, but writes still require stopping the writer. Feature request 0011
(`0011-read-only-data-directory-access.md`) is resolved; update the request index and resolution
record.

## 11. #4422 — default filesystem read root for project runs

For **project `run` entries** (`main`, commands and jobs) executed from the project directory, an
absent `DROCER_FS_READ_ROOTS` now means the canonical current working directory. This matches:

```sh
export DROCER_FS_READ_ROOTS="$PWD"
drocer run <entry> --grant fs,net
```

while making the `export` unnecessary for the common case.

The exact rules:

- The default is read-only and applies only to project `main`, command and job runs.
- Loose module/file runs, `sh`, `test`, `plan run` and the project process facets keep the old
  explicit-root rules.
- An explicitly set `DROCER_FS_READ_ROOTS`—including an empty value—wins; it is never extended by the
  default.
- `DROCER_FS_WRITE_ROOTS` is never defaulted. Writes still need an explicit containing root.
- The `fs` grant is still required; the default does not grant `fs`.
- The default root is the canonical current working directory, not the `--project` root.
- The root is configured directly on the run host, not injected into the process environment.

**Target impact:**

- `src/main.drocer` usage examples currently print `DROCER_FS_READ_ROOTS="$PWD" drocer run ...`.
  Remove the read-root prefix for project runs; keep the `--grant fs`/`fs,net` requirement and add
  the `--out` write-root note.
- `ops/wbtc-ohlc-daily.service` has `WorkingDirectory=/opt/...` and sets both
  `DROCER_FS_READ_ROOTS` and `DROCER_FS_WRITE_ROOTS`. The daily job reads the project config and S3
  and writes the store; it does not write through `fs`. The read-root variable can be removed. The
  write-root variable can also be removed for this unit unless the job later adds fs writes. Verify
  the unit under the new binary.
- `README.md` should remove the `$PWD` read-root prefixes from the setup/CLI examples that run
  project entries. Keep the `--out` write-root requirement.
- `docs/operations-runbook.md` prerequisites should no longer require `DROCER_FS_READ_ROOTS` for the
  project runs. Keep the production `DROCER_DATA`, S3 region and grant notes. The export examples can
  drop the read-root prefix.
- The `golden_sample` local fixture example uses `/tmp/wbtc-golden-2020-07-01` as an extra root. The
  default covers only the project cwd; keep an explicit environment list when an extra root is
  needed. If you set the variable, include both the project cwd and `/tmp/...` because an explicit
  value replaces the default.
- `docs/golden-sample.md` and the README known-limits text contain the old "unset
  `DROCER_FS_READ_ROOTS`" E7101 history. Reword current instructions for the new default and keep the
  historical note only if it remains useful.
- Feature request 0012 (`0012-default-fs-read-root.md`) is resolved; update the index/resolution
  record.
- `src/config.drocer` and `src/cli.drocer` doc comments currently say the config load needs a read
  root. Reword to "needs the fs grant; project runs default the read root to the cwd; explicit roots
  still control scripts/tests and extra roots."

Do **not** set a default write root as part of this migration. Do not test this by starting the
service with no working directory; systemd's `WorkingDirectory` is what supplies the default cwd.

## 12. Target migration worklist by file

| File | Required work |
| --- | --- |
| `src/config.drocer` | `FsError` return; consider `AppConfig.parse`/`load`; split 7 `W1801` docs; update read-root text |
| `src/cli.drocer` | `FsError` return; split 2 `W1801` docs; update read-root text |
| `src/candles.drocer` | Two `W7911` conversions or reasoned allowances; split 4 `W1801` docs |
| `src/export.drocer` | `date.add_days`; one `W7911`; split 7 `W1801` docs |
| `src/source.drocer` | Object-store/Parquet constructor replacements; named error returns; `std_text` method calls; 5 `W7911`; 15 `W1801` |
| `src/uniswap.drocer` | `date/text/math` API replacements; 17 `W7911`; 22 `W1801` |
| `src/backfill.drocer` | `date.add_days`; 5 `W1801`; fix 3 file-link `W1802` |
| `src/daily.drocer` | `date.add_days`; `parse_i64` method; 4 `W1801` |
| `src/golden.drocer` | 2 `W1801`; verify pipeline calls |
| `src/main.drocer` | Split module summary; replace `[cli.drocer]` link; remove read-root examples |
| `tests/candles.drocer` | Module + 2 test docs; `sample_candle` `W7911` |
| `tests/config.drocer` | Module + test docs; update `parse_config` calls |
| `tests/export.drocer` | Module + 6 test docs; remove unused `std_text`; 2 `W7911` |
| `tests/uniswap.drocer` | Module + 5 test docs; 2 `W7911`; update API calls |
| `seeds/export_candles.drocer` | Seed docs; update `append_candle` calls if converted |
| `docs/operations-runbook.md` | Plural list commands; named errors; read-root default; read-only investigation; version baseline |
| `docs/golden-sample.md` | Read-root default note; keep explicit `/tmp` root example |
| `records/feature-requests/README.md`, `RESOLUTION.md` | Resolve 0010, 0011, 0012; add #4411/#4412 follow-up notes |
| `README.md` | New build requirement; read-root examples; error names; feature-request status |
| `AGENTS.md`, `llms.txt` | New docs/object-style guidance; preserve project notes |
| `.github/workflows/drocer.yml` | Check/lint all maintained `.drocer` files; ensure new binary |
| `ops/wbtc-ohlc-daily.service` | Remove unnecessary read/write root variables; verify under new binary |
| `tests/integration/source_fixture.sh` | Verify with live progress; no required API change |

## 13. Verification commands

Run from the target root after each phase:

```sh
# API and documentation checks
drocer check --strict src/config.drocer
drocer check --strict src/cli.drocer
drocer check --strict src/candles.drocer
drocer check --strict src/export.drocer
drocer check --strict src/source.drocer
drocer check --strict src/backfill.drocer
drocer check --strict src/daily.drocer
drocer check --strict src/uniswap.drocer
drocer check --strict src/golden.drocer
drocer check --strict src/main.drocer
drocer check --strict tests/candles.drocer
drocer check --strict tests/config.drocer
drocer check --strict tests/export.drocer
drocer check --strict tests/uniswap.drocer
drocer check --strict seeds/export_candles.drocer

# Style and documentation lint, including tests and seeds
for file in src/*.drocer tests/*.drocer seeds/*.drocer; do
  drocer lint --profile strict "$file"
done

# Tests and the fixture probe
drocer test
./tests/integration/source_fixture.sh

# Project-run behavior after #4422 (no read-root environment)
drocer run export-wbtc-ohlc --grant fs
drocer run export-wbtc-ohlc --grant fs --out candles.json
# The local golden sample needs an extra /tmp root; keep an explicit list:
DROCER_FS_READ_ROOTS="$PWD:/tmp/wbtc-golden-2020-07-01" \
  drocer run golden_sample --grant fs,net -- 2020-07-01 "file:///tmp/wbtc-golden-2020-07-01"
```

Use the real S3 read only when `net` access is available; do not turn the target's CI into a
network-dependent test. The target's `docs/golden-sample.md` already records the real-date evidence.

Check the new binary's capabilities before starting:

```sh
drocer info capabilities --json
drocer list --help
drocer run --help
```

The new binary's version banner may still read `0.10.0.preview (build 20261128-0)` and may not carry a
git commit; use the capability output and the command behavior instead of the banner. The installed
local build is at `/Users/karo/.local/bin/drocer`; make sure CI/setup and the production
`/usr/local/bin/drocer` point at the new build.

## 14. Process and history notes

- #4411 explicitly records the Accamoto migration as a separate Accamoto card. Create or update
  target-board cards for the named-error migration, the #4412 object-style migration and the #4415
  documentation cleanup rather than hiding all of it in one commit.
- The owner's #4411 decisions preserve raw codes in `original_code`; do not replace the catalogue
  codes or invent a new `ObjectStoreError`.
- The #4412 hard break has no compatibility aliases. Do not keep old stdlib calls behind helper
  wrappers merely to avoid editing call sites; that recreates the removed API surface.
- #4415 field and variant documentation in the general standard is optional, but the target's
  existing record fields are already documented; preserve those docs. The strict failures in the
  target are about summaries, links, module docs and test/seed docs.
- #4416 deliberately did not add new missing-doc codes; do not expect a new `W1804` family from these
  batches.
- #4417 changes execution behavior only; do not add a progress workaround or tail a
  `drocer-stderr-*` file.
- #4418 allows readers while a writer runs; it does not make write commands concurrent, and it does
  not make `backup archive` safe.
- #4422 does not grant `fs`, does not default write roots, and does not extend an explicit
  `DROCER_FS_READ_ROOTS` list.

## 15. Drocer reference map and commits

| Batch | Reference files in `/Users/karo/git/drocer` | Main code commits |
| --- | --- | --- |
| #4410 | `.mdboard/cards/4410.md`; `crates/drocer-conf/src/lib.rs`; `etc/drocer.conf` | `ebaca1ad`, `67a6b46e` |
| #4411 | `.mdboard/cards/4411.md`; `stdlib/fs/fs.drocer`; `stdlib/net/net.drocer`; `stdlib/parquet/parquet.drocer`; `stdlib/process/process.drocer` | `58552321`, `5aa2ac00`, `ebe2e81b` |
| #4412 | `.mdboard/cards/4412.md`; `stdlib/{fs,parquet,time,text,math,core}`; `docs/book/src/ch17-script-modules.md`; `docs/book/src/agents-guide.md` | `8b7124d7`, `c9016eb3`, `7d4a45fa`, `5b0fd1d6`, `8d5f7e0c`, `f239206d` |
| #4413 | `.mdboard/cards/4413.md`; `crates/drocer-syntax/src/commands.rs`; CLI help goldens | `4db724da`, `65ad71f6`, `1b0a9b2d` |
| #4415 | `.mdboard/cards/4415.md`; `crates/drocer-syntax/src/docs.rs`; `crates/drocer-syntax/src/style.rs`; `docs/book/src/agents-guide.md`; `docs/book/src/ch17-script-modules.md` | `2fb0a218`, `d111873a`, `d108418d`, `bf62200c`, `b697432b`, `7ee08cc4` |
| #4416 | `.mdboard/cards/4416.md`; `stdlib/`; `docs/book/src/std/`; `docs/audits/2026-12-21-stdlib-documentation.md` | `7ce4e00c`, `7b8e0c52`, `4b61e85c`, `28bf1a6b`, `93f27e34`, `2225ef82` |
| #4417 | `.mdboard/cards/4417.md`; `crates/drocer-cli/src/monolith.rs`; `crates/drocer-cli/tests/stderr_stream.rs` | `bfc0fa06`, `8ed300af` |
| #4418 | `.mdboard/cards/4418.md`; `crates/drocer-cli/src/monolith.rs`; `crates/drocer-cli/tests/read_only_access.rs`; `docs/spec/data-directory.md` | `71bd631d`, `0c9bebf0` |
| #4422 | `.mdboard/cards/4422.md`; `crates/drocer-cli/src/monolith.rs`; `crates/drocer-cli/tests/projects.rs`; `docs/book/src/ch11-external.md`; `docs/book/src/ch21-script-jobs.md` | `7fdfa919`, `ef872078`, `71944153`, `1db726e2` |

Useful deeper references:

- [Drocer agent guide — documentation standard](/Users/karo/git/drocer/docs/book/src/agents-guide.md#8d-documentation-standard)
- [Drocer Chapter 17.12](/Users/karo/git/drocer/docs/book/src/ch17-script-modules.md#1712-documenting-a-module)
- [Drocer Chapter 11 — external interpreters/files](/Users/karo/git/drocer/docs/book/src/ch11-external.md)
- [Drocer Chapter 21 — jobs and commands](/Users/karo/git/drocer/docs/book/src/ch21-script-jobs.md)
- [Drocer Chapter 24 — standard library](/Users/karo/git/drocer/docs/book/src/ch24-script-stdlib.md)
- [Drocer generated standard-library pages](/Users/karo/git/drocer/docs/book/src/std)
- [Drocer per-module stdlib audit](/Users/karo/git/drocer/docs/audits/2026-12-21-stdlib-documentation.md)

## 16. Minimum definition of done for the target

- Every removed stdlib call is replaced with the new method/static constructor; no old free-call
  wrappers remain.
- Error-returning functions use `files.FsError` and/or `pq.ParquetError` as appropriate, with the
  named error semantics and context intact.
- `drocer check --strict` and `drocer lint --profile strict` are clean for every maintained source,
  test and seed file.
- `W7911` is either resolved by moving behaviour to its owning type or explicitly allowed per
  function with a substantive reason; no blanket allow is added silently.
- All 19 `W1803` test/seed findings are fixed, the 4 `W1802` file links are corrected, and the 69
  `W1801` summaries are split with headings.
- Current README/runbook/API/golden-sample docs use plural `drocer list tables`, named errors, the
  read-root default, live progress and the read-only access behavior.
- Feature requests 0010, 0011 and 0012 are recorded as resolved; #4411/#4412 have explicit target
  migration cards.
- The target's CI checks all maintained `.drocer` files with the new binary, not only `src/main.drocer`.
- The production service and local commands are tested with the new binary and no unnecessary
  `DROCER_FS_READ_ROOTS`/`DROCER_FS_WRITE_ROOTS` variables.
