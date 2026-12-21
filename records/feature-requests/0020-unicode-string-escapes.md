# Feature request 0020: Documented `\uXXXX` string escapes are rejected

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** bug affecting JSON control-character fixtures and string encoding
- **Status:** Open
- **Drocer:** 21 December 2026 build, SHA-256
  `4a952558cfffb8875f8c6469a2daecd3d0b32e8b7afd043f7bb43c47ce3d3eed`

## Summary

The reference grammar documents `\u` followed by four hexadecimal digits in string literals, but all
`\uXXXX` escapes tested are rejected with `E0301: invalid unicode escape`.

## Evidence

Both source escape and printable Unicode escapes fail:

```drocer
let a = "\u0000"
let b = "\u0041"
let c = "\u00e9"
```

Each check reports:

```text
error[E0301]: invalid unicode escape
```

The target needed a JSON string containing U+0000 through U+001F to test escaping. Because string
literals could not express those characters, the fixture was constructed by decoding JSON text
through `json.decode`, and the production export code uses the same workaround to materialize its
control-character table.

## Requested

- Implement the documented `\uXXXX` escape in string and character literals, including surrogate-pair
  handling described in the reference, or correct the documentation if the syntax is intentionally
  unsupported.

This would remove the JSON-decode workaround from test and export code.
