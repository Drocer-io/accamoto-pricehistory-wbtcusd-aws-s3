# Supporting page patterns

Use each H2 below as a possible standalone page title. Replace the questions with verified content. Begin each page with its audience, goal and entry conditions. End with a success check and links to the next task and root.

## Complete a task

1. What must already exist and which permissions are needed?
2. Which command changes which resource? Can the operation be repeated?
3. What output confirms success and how can the change be undone?

## Understand an interface

| Name | Type and unit | Required or default | Constraints | Example |
| --- | --- | --- | --- | --- |
| <field or flag> | <type, precision, zone> | <absence semantics> | <range or enum> | <tested value> |

Show a minimal valid example, a boundary value and one rejected input. Document ordering, nulls, error handling, compatibility and source of truth. Keep the table and sample in sync.

## Follow one record

Show the source identifier, one transformation at a time, rejection conditions, persisted state and exported representation. Describe ownership at each boundary. Explain one design tradeoff and the test that protects the invariant. Draw a diagram only when branches or component boundaries clarify the path.

## Recover a failed run

| Symptom | Read-only diagnostic | Likely cause | Safe action | Confirmation |
| --- | --- | --- | --- | --- |
| <observed text> | <command> | <condition> | <bounded repair> | <expected state> |

Explain checkpoint scope, concurrency, backup, rollback and escalation where applicable. Separate routine retries from destructive operations. State when to stop.

## Reproduce a measurement

Record revision, platform, input selection, sample size, cache state, command, repetitions, variability, baseline and exclusions. For a data sample include provenance and an independent cross-check. State which conclusions the example cannot support.

## Change the project

List toolchain, setup cost, targeted test, formatting, full checks, generated files and review route. Use existing contribution and security policies. Indicate where to ask for help and what evidence to provide without disclosing secrets.
