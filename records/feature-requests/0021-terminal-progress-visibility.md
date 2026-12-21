# Feature request 0021: Job progress must remain visible on the terminal

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** operator visibility; the job runs but the terminal shows no progress
- **Status:** Resolved in the rebuilt 21 December 2026 build
- **Drocer:** failing build was 21 December 2026, SHA-256
  `85a106e5c63756640416f4f0521ef75af2beb7bd11045b28b8b0a924e50a5693`

## Summary

A named project job must report progress on the operator's terminal while it runs. With the
updated binary, a job invoked as `drocer --profile dev run backfill …` runs correctly but its stderr
is captured instead of streamed, so the terminal remains silent. The progress reports are written to
a private capture file. The same job invoked as `drocer run backfill …` or
`drocer run backfill --profile dev …` streams normally. This is a regression of feature request
0010's live stderr/progress behaviour and the terminal visibility expected from a long-running
job.

## Evidence

The running dev command:

```text
$ drocer --profile dev run backfill --grant fs,net --restart
```

had fd 2 redirected to Drocer's private capture file rather than the terminal:

```text
drocer  34573 karo    2w   REG  ... /private/var/folders/.../T/drocer-stderr-34573-cbf7a5ce6edaa753
```

The capture file contained the progress reports:

```text
backfill: 0% (0/2425) item=2020-05-01 elapsed=0.0s rate=-- eta=--
backfill: 0% (1/2425) item=2020-05-02 elapsed=146.4s rate=0.0/s eta=354972.8s
```

Two control invocations of the `source_probe` job were run while the backfill held the store lock:

```text
drocer run source_probe --grant fs,net -- file:///tmp/wbtc-golden
drocer run source_probe --profile dev --grant fs,net -- file:///tmp/wbtc-golden
```

Both had fd 2 pointing at the normal outer stderr file and emitted their progress lines there. The
first verb in the failing invocation is `dev` (a CLI verb) from `--profile dev`, before `run`.

## Requested

- Stream a named project job's progress reports to the operator's terminal for every documented
  invocation form, including global options before `run`.
- Do not route a named job's stderr to a hidden capture file; keep the capture behaviour for
  ordinary commands and `main`.
- Keep the existing terminal two-line display, line mode for pipes, and JSON mode for log streams.
- Add regression tests for global options before `run` (`--profile`, `--project`, `--data`) and for
  the terminal, pipe and JSON forms.
- The production runbook's `drocer --profile prod run backfill` must also stream progress.

The workaround is to omit the explicit dev profile (it is the project default) or place the profile
after the entry, but the default invocation form should not be silent.


## Resolution

The rebuilt binary with SHA-256
`7a67248bb83a12bf1de11b1387ec84ce6324a2dadc872050c0be1088008156b7` displays the terminal
progress bar for `drocer --profile dev run backfill --grant fs,net`. The stderr-capture workaround is
no longer needed. The display refreshes when each date-completion progress report arrives; the
integer 1% step is a separate display-granularity question.
