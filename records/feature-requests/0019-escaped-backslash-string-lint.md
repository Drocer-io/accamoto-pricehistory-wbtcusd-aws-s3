# Feature request 0019: Strict lint loses a string boundary after an escaped trailing backslash

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** bug encountered while authoring test fixtures
- **Status:** Open
- **Drocer:** 21 December 2026 build, SHA-256
  `4a952558cfffb8875f8c6469a2daecd3d0b32e8b7afd043f7bb43c47ce3d3eed`

## Summary

A string literal ending in an escaped backslash immediately before its closing quote caused the
strict linter to mis-track the rest of the file. The test runner passed and `drocer check` compiled,
but `drocer lint --profile strict` reported a used helper as unused and reported a short function as
running to end of file.

## Evidence

In `tests/export.drocer`, this line appeared inside a test that passed:

```drocer
let generated = "2025\"01\\" + control_text()
```

The strict lint reported:

```text
error[W7906]: private function `control_text` is never used
error[W7902]: function `render_json_escapes_generated_at` has 69 lines (max_fn_lines = 60)
```

The latter measured from the function to the end of the file. Replacing the assignment with
`let generated = "prefix" + control_text()` made both findings disappear, while the test/check
parsers handled the original line correctly.

## Requested

- Fix the linter's string-end and line-map handling for a literal ending in an escaped backslash.
- Add a linter regression for a string containing an escaped quote followed by an escaped trailing
  backslash.
