# Feature request: Drocer Script filesystem reading (`std/fs`)

- **To:** Drocer developer team
- **From:** Accamoto project (owner Karolin Pinnecke), raised by the project agent under standing order SO-0001
- **Date:** 2026-12-19
- **Project:** #0002 — WBTC/USD daily OHLC price history from the AWS S3 Ethereum dump
- **Priority:** blocking for loading the versioned project configuration

## Problem

The project keeps its versioned settings in a checked-in `config.json`. A Drocer command or job must be
able to read that file before parsing it.

The installed `drocer 0.7.0.preview` (build `20261128-0`) does not provide the documented filesystem
functions:

- `drocer search std "fs.read"` exposes only the `std/fs` module and its `FileInfo` record; the
  documented `fs.read`, `fs.read_text`, `fs.write`, `fs.write_text`, `fs.stat`, `fs.list` and
  `fs.remove` members are absent.
- `let fs = @import("std/fs")` followed by `fs.read_text("config.json")` fails with
  `E1705: std/fs has no member read_text`.
- Declaring the documented extern locally does check:
  `ext fn fs.read_text(path: string): string ! E7101`.
  Running a command that calls it with `--grant fs` and
  `DROCER_FS_READ_ROOTS="$PWD"` fails with `error[unsupported]: Unsupported`.
- The book (chapter 11, "Files") describes root-confined filesystem calls with grants; the host does
  not implement them in this build.

## Required capability

- Implement the documented filesystem externals (`fs.read`, `fs.read_text`, `fs.write`,
  `fs.write_text`, `fs.append`, `fs.append_text`, `fs.stat`, `fs.list`, `fs.remove`) and expose their
  declarations from `std/fs`.
- Preserve the documented safety contract: relative paths, `DROCER_FS_READ_ROOTS` /
  `DROCER_FS_WRITE_ROOTS`, `--grant fs`, no `..` or symlink escapes, bounded reads, atomic writes,
  and the appropriate error codes.
- Provide a working way for a project command or job to load a checked-in configuration file (the
  filesystem primitive is sufficient; a dedicated project-config loader would be welcome).

## Acceptance

- A Drocer command with `--grant fs` and `DROCER_FS_READ_ROOTS` set can read and return the contents of
  `config.json` in this repository.
- `@import("std/fs")` exposes the documented functions and their signatures.
- Tests cover a successful read, a missing file, root confinement and the read cap.
- The project can load its versioned configuration through the implemented path.

## Workaround

The current project keeps the configuration parser and validates the same document through a supplied
JSON string. The runtime loader remains blocked on this capability.

## References

- Project card: `#0002`
- Tracking task: `#0002-01`
- Drocer book chapter 11, "Files"
