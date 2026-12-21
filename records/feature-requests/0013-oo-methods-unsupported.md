# Feature request 0013: date.add_days/decimal.power_of_ten are unsupported and extension imports are flagged unused

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** was blocking for the target's tests and the #4412 migration
- **Status:** Resolved for the target on the 21 December 2026 build
- **Drocer:** 2026-12-21 build, `/Users/karo/.local/bin/drocer`, SHA-256
  `4a952558cfffb8875f8c6469a2daecd3d0b32e8b7afd043f7bb43c47ce3d3eed`

## Summary

The new object-oriented stdlib methods selected by the #4412 migration fail at runtime with
`unsupported` in the target's test profile, and the required extension imports are reported as
unused by `W7906`.

## Evidence

A minimal test in the target tree:

```drocer
let time = @import("std/time")
#[test]
fn date_loop() {
    let d: date = "2025-01-01"
    assert(d.add_days(1) == "2025-01-02")
}
```

fails with:

```text
{"test":"date_loop","error":"unsupported"}
```

A second probe using `std/math` and `std/text`:

- `decimal.power_of_ten(2)` → `unsupported`
- `"A".lowercase()` → passes
- `"a".equals_ignore_case("A")` → passes
- `"2".parse_i64()` → passes
- `json.decode` of a decimal record → passes

The target's `tests/export.drocer` tests that reach `date.add_days` through `gap_dates` fail with
`unsupported`; the `tests/uniswap.drocer` swap tests that reach `decimal.power_of_ten` fail the same
way. The tests passed on the previous build with the old `std_time.date_add_days` /
`math.power_of_ten` calls.

The target also sees `W7906` on `std/time`, `std/text` and `std/math` imports even though their
extension methods are used. Removing the import makes the extension methods unknown; keeping it
fails the strict lint. #4412 says to keep the imports that register extensions, so the target needs a
way to satisfy both.

Affected target calls:

- `src/backfill.drocer`, `src/daily.drocer`, `src/export.drocer`: `date.add_days`
- `src/uniswap.drocer`: `decimal.power_of_ten`
- `std/time` / `std/math` extension imports flagged `W7906`

## Requested

- Make `date.add_days` and `decimal.power_of_ten` work in the normal test/project runtime, or
  document the correct import/registration pattern if a different module import is required.
- Either count the extension-registering imports as used, or document/implement a supported
  per-import allowance for `W7906` so `drocer lint --profile strict` can be clean.
- Add regressions for both methods in test mode.

The target can then finish the #4412 migration and run its full test suite.

## Resolution

The 21 December 2026 build returns results for both methods in normal test execution; the target's
full suite passes 14 tests. The build also counts an extension method call as a use of the import
that registers it, so the target removed its project-level `W7906` allowance. No workaround remains
in the target.
