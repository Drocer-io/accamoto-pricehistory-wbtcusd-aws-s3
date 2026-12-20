# Feature request 0010: Live stderr progress for long-running jobs

- **Project:** Accamoto #0002 (`wbtc_price_history`)
- **Reporter:** DeepSeek-V4.1-Flash for Karolin Pinnecke (hello@accamoto.com)
- **Date:** 2026-12-20
- **Priority:** required by the project's progress/ETA requirement
- **Drocer:** 0.10.0.preview (build 20261128-0)

## Summary

The backfill and daily jobs call `progress(...)` for every UTC date. The events are produced, but
a long-running invocation shows nothing on the terminal because `drocer-cli` redirects stderr to a
temporary file (`with_captured_stderr` in `crates/drocer-cli/src/monolith.rs`) and only replays it
when the process exits. This is already recorded upstream as **R3801** ("Log lines and job progress
written during a long-running verb sit in the file until the process exits"); the project's
requirement that the initial bootstrap and daily update display progress with ETA is not met until
that is fixed.

## Evidence (2026-12-20, macOS, Drocer 0.10.0)

A dev backfill process was observed with its progress captured in a temp file. The live stderr file
contained:

```json
{"event":"progress","stage":"backfill","completed":0,"total":2397,"percent":0,"elapsed_ms":7,"item":"2020-05-28"}
{"event":"progress","stage":"backfill","completed":1,"total":2397,"percent":0,"elapsed_ms":113215,"item":"2020-05-29","rate":0.009,"eta_ms":271264286}
```

The events are correct (0/2397 and 1/2397; ETA about 75 h), but they sat in
`$TMPDIR/drocer-stderr-<pid>-<hash>` until exit. `--log-format json` did not change this because the
whole stderr descriptor is captured. A short job (`source_probe`, total 1) did print its progress
events because it exited immediately; the long backfill did not.

## Requested behaviour

- Stream stderr to its destination while the process runs, optionally teeing it for the help-page
  decision (the R3801 acceptance criteria).
- Or provide an explicit opt-out for long-running verbs. The help-page decision must still work and
  panic diagnostics must still be visible.
- Keep the existing `progress` payload fields; the project's progress calls are correct.

## Workaround used during diagnosis

Read the captured file directly:

```sh
lsof -p <pid> -a -d 2
# tail the reported drocer-stderr-... file
```

This is read-only and only useful for diagnosis; it is not a supported operator interface.
