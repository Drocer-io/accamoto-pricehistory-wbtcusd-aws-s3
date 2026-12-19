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

## Requested behavior

- Preserve nested JSON model descriptors across module boundaries for `json.decode`, whether the
  decode happens in the defining module or in a caller.
- Add a regression test with `Inner`/`Outer` definitions in one module and the `json.decode` call in
  another.

## Workaround

The project currently uses a flat JSON model (parallel scalar arrays) and rebuilds the nested settings
records in Script. This keeps the versioned configuration parseable, at the cost of readability.

## References

- Project card: `#0002`
- Tracking task: `#0002-01`
- Configuration module: `src/config.drocer`
