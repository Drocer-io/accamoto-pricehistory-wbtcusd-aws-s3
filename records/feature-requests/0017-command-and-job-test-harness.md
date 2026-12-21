# Feature request 0017: Native command and job integration test harness

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** blocks native CLI and job integration tests
- **Status:** Open
- **Drocer:** 21 December 2026 build, SHA-256
  `4a952558cfffb8875f8c6469a2daecd3d0b32e8b7afd043f7bb43c47ce3d3eed`

## Summary

Drocer tests exercise functions and the store, but cannot invoke project commands or jobs, set a
test clock for a job, set grants, or capture process exit, stdout/stderr and written artifacts.
Those checks currently require Bash.

## Evidence

The target has a `source_fixture.sh` wrapper to run the `source_probe` job against a local fixture.
The project's backfill, daily-update, export command, checkpoint retry threshold, read-only snapshot
behaviour and `--out` write-root confinement have no native process-level tests. The 99-test native
suite tests the underlying pure and table behaviour but not those entry points.

## Requested

- Provide an in-process test harness that can invoke a project command or job with an isolated data
  directory, explicit grants, a pinned clock and captured stdout, stderr, exit code and written
  files.
- Allow a test to supply a controlled local source or object-store root for a job, so backfill and
  daily retry/checkpoint logic can run without S3.
- Include write-root and symlink confinement assertions in the command/job result.

The existing shell checks can then be retired rather than extended.
