# Feature request 0015: Test-mode filesystem and local object-store host with project-relative fixtures

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** blocks native coverage of configuration loading, Parquet ingestion and source fixtures
- **Status:** Open
- **Drocer:** 21 December 2026 build, SHA-256
  `4a952558cfffb8875f8c6469a2daecd3d0b32e8b7afd043f7bb43c47ce3d3eed`

## Summary

`drocer test` installs no external host, so project tests cannot read `config.json` or a local
`file://` Parquet fixture. The suite currently uses synthetic `Log` records for decoder tests and a
Bash wrapper for source-fixture verification.

## Evidence

A temporary project test with four cases was run with `drocer test`. Every external call returned
`unsupported`:

```text
$ drocer test ...
{"tests":4,"passed":0,"failed":4,
 "failures":[
   {"test":"reads_project_relative_text","error":"unsupported"},
   {"test":"opens_file_url_with_relative_path","error":"unsupported"},
   {"test":"opens_file_url_with_dot_relative_path","error":"unsupported"},
   {"test":"opens_absolute_file_url","error":"unsupported"}
 ]}
```

The four cases were `files.read_text("tests/fixtures/README.md")` and
`files.FileSystem.open` with the project fixture as a relative, dot-relative and absolute
`file://` root.

The target's `tests/integration/source_fixture.sh` therefore runs `source_probe` through Bash. The
99-test native suite cannot call `AppConfig.load`, `source.DayResult.ingest_day`,
`source.DayResult.ingest_local` or the source probe. The test for `source.LogRow.to_log` had to
construct rows directly after that conversion was made public.

## Requested

- Offer a scoped, read-only test host for `std/fs` and local `file://` object stores when a test
  declares `#[external]`, including project-relative roots for `tests/fixtures`. No S3 or arbitrary
  host filesystem access should be required.
- Alternatively, support recorded/replayed filesystem and object-store responses in project tests
  that keep the corpus offline.

This would let the configuration loader, Parquet projection and source-row filtering be tested
inside `drocer test`.
