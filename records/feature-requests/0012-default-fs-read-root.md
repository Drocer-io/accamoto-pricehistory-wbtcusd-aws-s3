# Feature proposal 0012: Default the filesystem read root to the current working directory

- **From:** Accamoto #0002 (`wbtc_price_history`)
- **To:** Drocer developer team
- **Date:** 2026-12-20
- **Priority:** usability; removes a repeated operation footgun
- **Drocer:** 0.10.0.preview (build 20261128-0)

## Proposal

When a project entry is run from the project directory with `--grant fs` and
`DROCER_FS_READ_ROOTS` is **not set**, default the filesystem read roots to the
current working directory. The result should be equivalent to:

```sh
export DROCER_FS_READ_ROOTS="$PWD"
drocer run <entry> --grant fs,net
```

as in:

```sh
$ cd /path/to/project
$ drocer run backfill --grant fs,net
```

The explicit `DROCER_FS_READ_ROOTS` environment variable would continue to
override the default when present. `DROCER_FS_WRITE_ROOTS` must **not** be
defaulted: writes should still require an explicit root. The `fs` grant itself
must still be required.

## Why

Project commands and jobs read files in their own directory, most immediately
`config.json`. Today the operator must remember a second, separate setup step:

```text
fs.read_text on "config.json" in job "backfill" (fs grant: granted,
DROCER_FS_READ_ROOTS: <unset>): DROCER_FS_READ_ROOTS is not set; no filesystem
root is configured
```

The grant was explicit, the command was run in the project, and the file is part
of that project; the failure is surprising and has already caused repeated
confusion (including a backfill run being started with the wrong profile under
`DROCER_DATA`). A default read root of the current directory matches the mental
model of "the project is the working directory" and removes the second step.

## Security boundary

- The operator already granted `fs` explicitly with `--grant fs`.
- The default covers only the current working directory; it does not grant
  arbitrary filesystem access.
- Write access remains deny-by-default and still requires
  `DROCER_FS_WRITE_ROOTS`.
- An explicit `DROCER_FS_READ_ROOTS` continues to control the roots when set.
  The defaults should not silently extend an explicitly supplied list.
- The default should use a canonicalized current directory and retain the
  existing `..`/symlink refusal rules for writes.

## Scope

- Project `run` entries (commands, jobs and main) that require `fs`.
- If `--project` is used, consider defaulting to the project directory rather
  than the process directory; the common case is the same directory.
- `--help`/the command reference should state the default so it is predictable.
- The default should be a project-run convenience, not a change to the general
  external-host root rules for scripts/tests.

## Acceptance

1. From a project directory, `drocer run backfill --grant fs,net` with
   `DROCER_FS_READ_ROOTS` unset reads `config.json` and runs without the
   environment variable.
2. An explicit `DROCER_FS_READ_ROOTS` is still honoured exactly as today.
3. No write root is defaulted; writing a file still needs a containing
   `DROCER_FS_WRITE_ROOTS`.
4. The error for a missing `fs` grant remains `E1201` and names `--grant fs`.
5. The default is documented in the CLI help and the external-interpreter
   chapter.

## Alternatives

- Keep the explicit environment variable only (status quo; causes the footgun).
- Add a `--read-root` flag (still requires the operator to remember a second
  step).
- Add a per-project setting in `drocer.toml` (useful for extra roots, but the
  current directory is the natural default and should work without configuration).
