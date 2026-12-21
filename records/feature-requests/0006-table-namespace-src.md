# Feature request: root-package table namespace differs between `src`, `seeds` and `tests`

- **To:** Drocer developer team
- **From:** Accamoto project (owner Karolin Pinnecke), raised by the project agent under standing order SO-0001
- **Date:** 2026-12-19
- **Project:** #0002 — WBTC/USD daily OHLC price history from the AWS S3 Ethereum dump
- **Priority:** bug; workaround in use; affects every table in the project

## Problem

The book (section 20.5c, "Table namespaces") says every table belongs to the package that declares
its shape and is stored as `<package>.<table>`; the root package's tables are
`<root-package>.<table>`. This project's root package is `wbtc_price_history`, and its table shape
`Candle` is declared in `src/candles.drocer`:

```drocer
#[table(key = [date], kind = plain)]
pub let Candle = record { ... }
```

The installed `drocer 0.7.0.preview` (build `20261128-0`) resolves that shape to different table names
depending on which module references it:

- `@table(Candle)` and `@table(candles.Candle)` from modules under `src/` access `src.candle`.
- A direct `@table(candles.Candle)` from a seed under `seeds/` or a test under `tests/` accesses
  `wbtc_price_history.candle`.

`drocer list table` in this project shows both tables:

```text
src.candle                │ plain │ 2
wbtc_price_history.candle │ plain │ 2
```

The seed `seeds/export_candles.drocer` and the direct test `tests/candles.drocer` use the package
table. The export command in `src/export.drocer` read `src.candle`; it returned `"candles":[]` when
the seed wrote the package table directly. Routing the seed through a helper in
`src/candles.drocer` wrote `src.candle`, and the command then read the expected rows.

## Requested behavior

- A `#[table]` shape declared in a root-package module must resolve to the same
  `<root-package>.<table>` name for code in `src/`, `seeds/` and `tests/`. The `src/` directory must
  not become a namespace for the root package.
- `drocer list table` must show one table for the shape.
- Provide the namespacing/migration plan for existing data directories, including the remapping from
  the `src` namespace to the root-package namespace.
- Add a regression test with a root-package table written from a seed and read from a helper in
  `src/`, and the reverse.

## Acceptance

- In a project named `wbtc_price_history`, the `Candle` table declared in `src/candles.drocer` is
  stored as `wbtc_price_history.candle` for code in `src/`, `seeds/` and `tests/`.
- `drocer list table` does not show a second `src.candle` table.
- A seed and a test can read the same table that a command or job under `src/` reads.
- Existing stores can be migrated to the documented namespace without losing rows.

## Workaround

The project centralises all table access in `src/candles.drocer`:

- `append_candle` is the only write path used by seeds and tests.
- `read_candles` is the only read path used by the export command.

Both use the shape from `src/` and therefore the `src.candle` table. Direct `@table` references from
`seeds/` and `tests/` are kept only for the shape/key test; they write the separate
`wbtc_price_history.candle` table. The workaround is documented in the module comments and is removed
once the namespaces agree.

## References

- Project card: `#0002`
- Tracking task: `#0002-03`
- Drocer book section 20.5c, "Table namespaces"
- Table shape: `src/candles.drocer`
