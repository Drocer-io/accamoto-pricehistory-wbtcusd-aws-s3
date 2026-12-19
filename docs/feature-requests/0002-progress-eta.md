# Feature request: progress metadata for current item, elapsed time, rate and ETA

- **To:** Drocer developer team
- **From:** Accamoto project (owner Karolin Pinnecke), raised by the project agent under standing order SO-0001
- **Date:** 2026-12-19
- **Project:** #0002 — WBTC/USD daily OHLC price history from the AWS S3 Ethereum dump
- **Priority:** required by the project specification; non-blocking for the core logic

## Problem

The project specification requires a progress bar with ETA for both the initial historical backfill
and the daily update. Each reported progress step must show the current date, percent complete,
elapsed time, rate and ETA.

The installed `progress(stage, completed, total)` builtin renders only the stage, percentage and
`completed/total`. A 20-step probe job produced these non-interactive lines:

```text
probe: 10% (2/20)
probe: 20% (4/20)
...
probe: 100% (20/20)
probe: ok
```

The interactive terminal output rewrites the same fields in place; it does not add elapsed time,
rate, ETA or a current-item label. The progress host already knows the start time and can compute
elapsed/rate/ETA from `completed/total`, but those facts are not exposed or rendered. A changing
date cannot be encoded in the stage name without creating a new progress entry for each date.

## Requested behavior

- Let a job report a **current item** (for example the UTC date being processed) alongside
  `completed/total`.
- Have the host render **elapsed time, rate and ETA** in the interactive bar and in the periodic
  non-interactive log lines.
- Keep progress on standard error and never on standard output.
- Include the fields in `--log-format json` progress events.

A possible shape is an optional fourth argument such as `progress(stage, completed, total, item)` with
host-computed elapsed/rate/ETA, or a structured progress record. The exact API is for the developer
team to choose; the required visible facts are current item/date, percent, elapsed, rate and ETA.

## Acceptance

- A job with more than one current item shows the current item/date, percent, elapsed, rate and ETA
  in the interactive line and in the non-interactive lines.
- `--log-format json` progress events carry those facts.
- The existing `progress(stage, completed, total)` call remains valid.
- Progress still never appears on standard output, including when a command's data output is used in
  a pipeline.

## References

- Project card: `#0002`
- Tracking task: `#0002-04`
- Drocer book section 21.3b (Progress) and the progress builtin documentation
