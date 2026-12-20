# Feature request 0009: filesystem writes from a job fail with E7101 Io

- **Project:** Accamoto #0002 (`wbtc_price_history`)
- **Reporter:** DeepSeek-V4.1-Flash for Karolin Pinnecke (hello@accamoto.com)
- **Date:** 2026-12-19
- **Priority:** required for a Drocer-only local-download workaround for feature 0008
- **Drocer:** 0.9.0.preview (build 20261128-0)

## Summary

`files.write` / `files.write_text` from a `#[job]` fails with `error[E7101]: Io`, while the same
write from a command succeeds with the same grant and write root. Drocer's #4407 report and the
earlier feature-0004 resolution describe commands, jobs and `main` sharing the run host; this is a
remaining job-host difference.

## Reproduction

In a strict temp project a private `#[job] #[external] fn write_probe(out: string)` containing
`files.write_text(out, "hello")` was run with `--grant fs,net` and `DROCER_FS_WRITE_ROOTS` set to the
output directory:

```sh
drocer run write_probe --grant fs,net -- /tmp/.../write-probe.txt
# error[E7101]: no catalogue entry for this code
#   = message: "Io"
#   = code: "E7101"
```

The same job also failed when the target and write root were inside the project directory, so the
issue is not the `/tmp` symlink. The project's export command (`drocer run export-wbtc-ohlc --grant fs
--out ...`) writes the same kind of file successfully, and it is a command, not a job.

The project's `golden_sample` job originally used `files.write_text` to emit its JSON; it failed
with E7101 after the scan and was changed to store the candle in the table so the normal export
command can print it.

## Requested behaviour

- Let jobs use `files.write`, `files.write_text`, `files.append` and `files.append_text` under the
  same `--grant fs` / `DROCER_FS_WRITE_ROOTS` semantics as commands, or return a specific
  job-context error explaining the restriction.
- This is needed to build a Drocer-only download-to-local cache path (feature 0008) without an
  external `curl`/shell step, and for job-produced verification files.

## Workaround in use

The golden sample stores its candle in `wbtc_price_history.candle` and the normal export command
prints it. The S3 projected read itself remains the feature-0008 blocker. Object-store access from commands is
also currently unsupported, so the download step cannot be moved to a command without feature 0008.

## Resolution and correction (2026-12-20, Drocer 0.10.0)

The job-host gap claim is withdrawn. Drocer found that jobs already shared the `std/fs` host,
`--grant fs` and `DROCER_FS_WRITE_ROOTS` with commands and `main` for **relative** paths. The
reproduction used an absolute target, which the documented relative-path rule refuses. Valid
relative writes from both job forms work. The 0.10.0 change (from #4409) makes the refusal message
name the function, path, run, grant state, root variable and roots. The project uses relative
targets and correctly set roots; the clearer error is accepted.
