# Feature request 0018: Clean inline unit tests in modules imported by production code

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** reduces unit-test placement and forces public API exposure
- **Status:** Open
- **Drocer:** 21 December 2026 build, SHA-256
  `4a952558cfffb8875f8c6469a2daecd3d0b32e8b7afd043f7bb43c47ce3d3eed`

## Summary

Inline `#[test]` functions in a module that is imported by other production entries produce
`W1701` for every importer. A project-level `[quality] allow` did not suppress the warnings. The
target removed tests from `src/uniswap.drocer`, `src/source.drocer` and `src/export.drocer` to keep
`drocer check --strict` and `drocer test` clean.

## Evidence

With inline tests in imported modules, `drocer check --strict` reported each test as a root-only
item in an imported module and `drocer test` printed 672 such warnings. The test runner still
executed the tests. Adding `#[allow(W1701, reason = "…")]` on the test functions and a project
`[quality] allow` entry did not remove the warnings.

To keep the suite clean, decoder and export tests moved to `tests/` and use public APIs. The
public `source.LogRow` and `LogRow.to_log` were exposed so the row projection could still be tested.

## Requested

- Treat inline tests as roots when the project test runner compiles each module, or provide a
  test-only visibility/marker that does not emit `W1701` on importers.
- Alternatively, allow project tests to suppress the import-time warning without hiding real
  root-only production items.

This keeps private unit tests beside private helpers and avoids widening the public API for tests.
