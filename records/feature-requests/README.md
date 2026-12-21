# Feature-request archive for #0002

The project agent raises these requests to the human operator for the Drocer developer team, as
required by standing order SO-0001.

| File | Capability | Priority |
| --- | --- | --- |
| [0001-s3-parquet-streaming.md](0001-s3-parquet-streaming.md) | Native anonymous S3 object-store streaming and Parquet reading for the AWS Ethereum dataset | Blocking |
| [0002-progress-eta.md](0002-progress-eta.md) | Progress metadata for the current item, elapsed time, rate and ETA | Required by the project specification |
| [0003-cli-command-kebab-case.md](0003-cli-command-kebab-case.md) | The documented kebab-case command invocation (`drocer run export-wbtc-ohlc`) | Required by the selected CLI contract; snake_case workaround available |
| [0004-filesystem-read.md](0004-filesystem-read.md) | `std/fs` filesystem access so the versioned configuration can be read and `--out` can write files | Blocking for the runtime config loader and the export `--out` option |
| [0005-cross-module-nested-json.md](0005-cross-module-nested-json.md) | Nested JSON models must decode across module boundaries and must not be replaced by a table shape | Bug; flat-config workaround and raw-document test assertions in use |
| [0006-table-namespace-src.md](0006-table-namespace-src.md) | Root-package tables must use one `<package>.<table>` namespace from `src`, `seeds` and `tests` | Bug; centralised table helpers in use |
| [0007-parquet-typing-and-job-integration.md](0007-parquet-typing-and-job-integration.md) | Typed Parquet rows across module imports and job/progress integration | Resolved in Drocer 0.9.0 (#4407); project adopted |
| [0008-s3-projected-parquet-read.md](0008-s3-projected-parquet-read.md) | S3 projected Parquet range read of the AWS logs objects | Accepted in Drocer 0.10.0; direct S3 daily verified; original E7101 was the unset read root |
| [0009-job-filesystem-write.md](0009-job-filesystem-write.md) | Filesystem writes from a job | Retracted as a job-host gap; 0.10.0 adds precise error detail; use relative paths |
| [0010-live-progress-stderr.md](0010-live-progress-stderr.md) | Live stderr/progress for long-running jobs | Resolved in the 21 December 2026 build (#4417); jobs stream stderr live |
| [0011-read-only-data-directory-access.md](0011-read-only-data-directory-access.md) | Read-only access while a writer holds the data directory | Resolved in the 21 December 2026 build (#4418); read-only snapshot access |
| [0012-default-fs-read-root.md](0012-default-fs-read-root.md) | Default the read root to the current working directory | Resolved in the 21 December 2026 build (#4422); project runs default to cwd |
| [0013-oo-methods-unsupported.md](0013-oo-methods-unsupported.md) | date.add_days / decimal.power_of_ten and extension-import W7906 | Resolved in the 21 December 2026 build; both methods work and extension imports count as uses |
| [0014-read-only-project-runs.md](0014-read-only-project-runs.md) | Read-only project export while a writer holds the data directory | Resolved in the 21 December 2026 build; read-only project runs use a committed snapshot |

Resolution: requests 0001–0006 were delivered in the Drocer build dated 19 December 2026 and are
accepted by the owner; see [RESOLUTION.md](RESOLUTION.md). Request 0007 was resolved by Drocer 0.9.0
(batch #4407): the project now uses `std/parquet`, imported Parquet shape markers and direct job
imports/`try`/`progress`. Request 0008 is accepted and request 0009 is retracted. Requests 0010–0014
are resolved in the 21 December 2026 build.

Evidence for the current state was taken with the installed `drocer 0.10.0.preview` (build
`20261128-0`) on 2026-12-21; the version banner does not identify the new build reliably.
