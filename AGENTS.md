# Agent instructions

<!-- mdboard:agent-guidance:begin -->
## This project is managed with mdBoard

This repository uses **mdBoard** for human intent, agent execution, review and Git-backed
decisions. `mdboard` must be installed and on `PATH`. You are the **agent**; humans own intent and
decisions. The runbook is normative; this block is the compact entry point.

Read only what the step needs. The agent defaults are the safe compact forms:
`mdboard runbook --section <slug>` (sections: `mdboard runbook --list-sections`),
`mdboard context --compact`, `mdboard brief --compact`, `mdboard cards --summary` before a card
body, and `mdboard history <card> -n 20` (or `--since`). The full views are for humans and audits;
the full runbook only for the sections you need. `mdboard footprint` shows the byte/token
footprint of these surfaces.

The runbook is normative: it defines your authority, the state machines, review, meetings and
branch rules. `actions <card>` tells you what is legal before you act.

Rules:

1. Work only on the open `upstream` iteration; one agent writer holds the lease. Do not create
   feature branches or worktrees, except the per-task sub-agent worktree the runbook describes.
2. Use named mdBoard actions. Never edit cards, events, reports or generated files by hand.
3. Act autonomously only where the runbook allows: refine, estimate, break down, work and hand
   over a batch. Create an intent card only on explicit human instruction.
4. For every human-gated action, restate the effect, get the explicit decision and record the
   authoriser and the statement. Never invent consent.
5. Never merge `upstream -> nightly` or `nightly -> stable`; never release. Never self-approve or
   accept your own work.
6. Review is per batch at `handover`, not per task; the reviewer must differ from the intent
   owner. Changes return the batch to `doing` and create rework tasks.
7. One active batch in `breakdown`/`doing`; up to `[execution] max_working_tasks` (default 4) tasks
   may be `working` (the parent may work serially). Read the runbook's `batch-execution` section
   before parallel work.
8. Surface pending meeting gates in every brief; never silently drop a meeting.
9. Refuse illegal requests and offer the legal alternative; never delete a card, bypass a review or
   edit a generated file. Private content never goes to public text, issues or pull requests.
10. At meaningful boundaries run `mdboard brief --compact` and tell the human what changed, what
    needs them and what comes next.
11. Commit at task and batch boundaries with `mdboard commit -m "…"`; leave the tree clean.

Cost (DeepSeek and other LLMs): the context is re-sent on every model step, so read the compact
forms, do not re-read whole card bodies or the whole runbook, batch tool calls, keep sessions short
and let the harness compact. Delegate with a lean prompt: give a sub-agent the task card and its
dependencies, not the whole board (prefer the fork when the parent's context is needed). The
`costs` runbook section covers the harness-side session, compaction and cache behaviour and the
report advisory. Templates: keep the mandatory card/decision/report sections; the budgets are a
proposal of 8 KB, a decision 1 KB, a questionnaire question 1 KB and a report 6 KB.

The generated views `BOARD.md` and `ROADMAP.md` are retired (the `ROTATIONS.md` view stays). The
legacy files are removed by the project update: `mdboard update --accept-migration`. `mdboard
render` no longer writes them.

Useful commands:

```sh
mdboard runbook --section states
mdboard context --compact
mdboard brief --compact
mdboard actions '#0007'
mdboard cards --summary
mdboard footprint
mdboard commit -m "message"
mdboard upstream status
```

Documentation: https://mdboard.io/guide/ · Runbook guide: https://mdboard.io/guide/runbook ·
Repository: https://github.com/mdboard-io/mdboard
<!-- mdboard:agent-guidance:end -->

## Drocer project guidance

- Use the 21 December 2026 Drocer build; check features with `drocer info capabilities --json`.
- The project runs under `[quality] profile = "strict"`. Keep `drocer check --strict` and
  `drocer lint --profile strict` clean for every `src`, `tests` and `seeds` file.
- Documentation standard: a short one-paragraph summary before the first section heading; use
  `# Notes`, `# Fields`, `# Errors`, `# Effects` and `# Examples` for the rest. Tests and seeds
  carry module and declaration docs.
- Prefer extension methods and static constructors for project and stdlib operations. This project
  has no `W7911` allowances; keep behaviour on the type that owns it. Extension-registering imports
  (`std/time`, `std/text`, `std/math`, `std/fs`, `std/parquet`) stay even when their alias is not
  referenced. The current build counts the extension method call as the import's use, so no
  project-level `W7906` allowance is needed.
- Named stdlib errors use the error-first union form (`files.FsError ! T`, `pq.ParquetError ! T`);
  raw grant/authority and confinement diagnostics remain separate.
- Read project `run` entries from the current directory. Configuration/file reads need `--grant fs`;
  the project table and source object-store reads need `--grant net`; commands such as the export
  use `--grant fs,net`. Writes still need an explicit relative target and `DROCER_FS_WRITE_ROOTS`.
  Read-only CLI inspection and read-only project `run` entries can run while a named job holds the
  writer lock.
- Repository documentation is governed by the installed `accamoto/repository-docs` mdBoard artefact
  under `plugins/mdboard/accamoto/repository-docs/`; see [its README](plugins/mdboard/accamoto/repository-docs/README.md).
  Follow its audit/authoring prompts for README and `docs/` changes and run its local checker.
  `mdboard artefact status` checks installation freshness; the prompts are not run automatically.
- Reference: `drocer runbook`, `docs/book/src/agents-guide.md`, `docs/book/src/ch17-script-modules.md`.
