# Feature request: nested JSON models across module boundaries

- **To:** Drocer developer team
- **From:** Accamoto project (owner Karolin Pinnecke), raised by the project agent under standing order SO-0001
- **Date:** 2026-12-19
- **Project:** #0002 — WBTC/USD daily OHLC price history from the AWS S3 Ethereum dump
- **Priority:** bug; workaround in use

## Problem

`json.decode` can decode a record with nested `#[derive(Json)]` fields when the call and the model
definitions are in the same module. When the same decode function is called from another module, the
nested model descriptor is lost.

Minimal reproduction:

```drocer
// src/models.drocer
#[derive(Json)]
pub let Inner = record { pub a: string, pub version: string }

#[derive(Json)]
pub let Outer = record { pub inner: Inner, pub n: i64 }

pub fn parse(text: string): Outer = json.decode(text, Outer)
```

```drocer
// src/probe.drocer
let models = @import("./models.drocer")
fn main() {
    let value = models.parse("{{\"inner\":{{\"a\":\"x\",\"version\":\"v\"}},\"n\":1}}")
    @print(value.inner.a)
}
```

The direct decode inside `models.drocer` works. The cross-module call fails with:

```text
error[decode_mismatch]: DecodeMismatch { path: "$.inner", expected: "src/models::Inner", found: "object" }
```

A flat JSON model (scalar fields and scalar lists) decodes correctly across modules, and a
non-module-local test of the same shapes works.

## Additional evidence from #0002-03

The nested descriptor problem is not limited to a decode call in another module. In
`tests/export.drocer`, an `ExportDocument` containing `candles: [CandleJson]` decodes correctly when
the test builds its fixture rows in memory. The same test also carries `#[uses_seed("export_candles")]`;
that seed writes the project's `Candle` table. With the seed applied, decoding the same in-memory
fixture fails with `missing_field`. The missing fields are the table-only provenance fields on
`Candle`, which the JSON fixture does not contain. The command's raw JSON is identical to the fixture
in both cases.

The test therefore validates the seeded command output by comparing the raw document and asserting
its fields, while the schema is validated by the unseeded nested `json.decode` tests.

## Requested behavior

- Preserve nested JSON model descriptors across module boundaries for `json.decode`, whether the
  decode happens in the defining module or in a caller.
- Add a regression test with `Inner`/`Outer` definitions in one module and the `json.decode` call in
  another.
- Add a regression test where a test applies a `#[uses_seed]` that writes a table whose shape shares
  fields with the nested JSON model, and confirm that the nested model still resolves to itself.

## Workaround

The project currently uses a flat JSON model (parallel scalar arrays) and rebuilds the nested settings
records in Script. This keeps the versioned configuration parseable, at the cost of readability.

## References

- Project card: `#0002`
- Tracking task: `#0002-01`
- Configuration module: `src/config.drocer`
