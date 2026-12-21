# Feature request: accept the documented kebab-case command invocation

- **To:** Drocer developer team
- **From:** Accamoto project (owner Karolin Pinnecke), raised by the project agent under standing order SO-0001
- **Date:** 2026-12-19
- **Project:** #0002 — WBTC/USD daily OHLC price history from the AWS S3 Ethereum dump
- **Priority:** required by the selected CLI contract; workaround available

## Problem

The selected CLI command is `export-wbtc-ohlc`, invoked as:

```sh
drocer run export-wbtc-ohlc
```

The installed `drocer 0.7.0.preview` (build `20261128-0`) cannot invoke that name. The function
`export_wbtc_ohlc` is listed correctly by `drocer list entry`:

```text
command   export_wbtc_ohlc    src/main.drocer             export-wbtc-ohlc
```

The last column is the invocation name promised by the documentation. It does not resolve:

```text
$ drocer run export-wbtc-ohlc
error[E8906]: no entry point `export-wbtc-ohlc`; `drocer list entry` names the project's entry points
```

Only the internal function name works:

```text
$ drocer run export_wbtc_ohlc
ok
```

The same behavior occurs for a command in a non-main module. The command book states that a
function name is turned into kebab-case and that both the group-qualified and bare forms resolve;
`drocer list entry` also prints the kebab-case form under `INVOKED BY`.

## Requested behavior

- Make `drocer run <kebab-case-name>` resolve every command, matching `drocer list entry` and the
  documented behavior.
- Keep the current `drocer run <function_name>` spelling working for compatibility.
- Preferably also support an explicit command alias/name attribute, so a project can pin a public
  CLI name independently of the internal function name.
- Add regression coverage for a multi-word command in both `src/main.drocer` and a module.

## Acceptance

- `drocer run export-wbtc-ohlc` and `drocer run export_wbtc_ohlc` both resolve to the same command
  for the same project.
- `drocer list entry` and command help show the accepted invocation names.
- A command in a module resolves by its displayed kebab-case name as well.

## Workaround

The project is implemented with the internal name `export_wbtc_ohlc` while this request is open. The
documentation will state that this is the working invocation under the installed binary.

## References

- Project card: `#0002`
- Tracking task: `#0002-04`
- Drocer command documentation (section 21.1, "A command's result is data") and `drocer list entry`
