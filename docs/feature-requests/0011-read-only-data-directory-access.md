# Feature request 0011: Read-only access while a writer holds the data directory

- **Project:** Accamoto #0002 (`wbtc_price_history`)
- **Reporter:** DeepSeek-V4.1-Flash for Karolin Pinnecke (hello@accamoto.com)
- **Date:** 2026-12-20
- **Priority:** high; blocks inspection and export during a multi-day backfill
- **Drocer:** 0.10.0.preview (build 20261128-0)

## Summary

A read-only command cannot access the data directory while the backfill holds it. With the dev
backfill running (`drocer --profile dev run backfill --grant fs,net`), this command:

```sh
$ drocer list table
error[E0703]: data directory `/Users/karo/git/accamoto-pricehistory-wbtcusd-aws-s3/.drocer/data/dev` is locked by another process
```

fails even though it only reads. The Drocer CLI takes an exclusive data-directory lock for the
invocation; read-only access should be able to coexist with the writer (for example through a shared
lock or a read-only snapshot). The backfill is expected to run for roughly three days, so the
operator cannot inspect tables or export the current data while it runs.

## Evidence (2026-12-20)

- Backfill process: PID `35037`, `drocer --profile dev run backfill --grant fs,net --log-format json`.
- `drocer list table` returns `E0703` while that process is alive.
- The E0703 path is in `crates/drocer-cli/src/monolith.rs` (the data-directory lock around a verb);
  the lock is exclusive, not a shared/read-only lock.
- `--quiesce` exists for exclusive deployment operations and is not a read-mode solution.

## Requested behaviour

- Allow read-only verbs (`list`, `show`, `plan namespaces`, the read-only parts of the export path,
  and similar inspection commands) to use a data directory while a writer holds it, via a shared
  read lock or a consistent read-only snapshot.
- Keep writer-writer exclusion. Do not let a reader observe a torn write; WAL/snapshot semantics are
  appropriate.
- For commands that are genuinely write-only, retain `E0703`; the error should make the distinction
  clear.

## Workaround

Wait for the backfill to finish, or stop it. Copying the directory while the writer is active is not
a safe operator workaround because the WAL is live and the copy can be inconsistent; a supported
read-only snapshot is the desired fix.
