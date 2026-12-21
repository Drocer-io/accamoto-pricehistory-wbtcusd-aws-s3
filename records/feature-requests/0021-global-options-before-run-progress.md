# Feature request 0021: Named-job live progress is lost when a global option precedes `run`

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-21
- **Priority:** blocks live progress on the documented `--profile` invocation; the job still runs
- **Status:** Open
- **Drocer:** 21 December 2026 build, SHA-256
  `85a106e5c63756640416f4f0521ef75af2beb7bd11045b28b8b0a924e50a5693`

## Summary

With the updated binary, a named project job invoked as `drocer --profile dev run backfill …` runs
correctly but its stderr is captured instead of streamed to the terminal. Progress is therefore not
visible. The same job invoked as `drocer run backfill …` or `drocer run backfill --profile dev …`
streams normally. This is a regression of feature request 0010's live stderr/progress behaviour.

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

- When deciding whether `drocer run` targets a named project job, skip global option values before
  `run` so `--profile`, `--project`, `--data` and similar global forms keep live stderr.
- Add regression tests for global options before `run`, not only for `run --profile dev job`.
- Keep the stderr capture behaviour for ordinary commands and `main`.

The workaround is to omit the explicit dev profile (it is the project default) or place the profile
after the entry, but the production runbook's `drocer --profile prod run backfill` must also stream
progress.
