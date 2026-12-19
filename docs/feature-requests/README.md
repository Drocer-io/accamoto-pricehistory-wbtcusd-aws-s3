# Drocer feature requests for #0002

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
| [0007-parquet-typing-and-job-integration.md](0007-parquet-typing-and-job-integration.md) | Typed Parquet rows across module imports and job/progress integration | Upstream fix still wanted; strict local-wrapper workaround in use |

Resolution: requests 0001–0006 were delivered in the Drocer build dated 19 December 2026 and are
accepted by the owner; see [RESOLUTION.md](RESOLUTION.md). Request 0007 is open: the official
`std/parquet` API still emits W8201 under strict and loses its shape marker across imports. The
project uses a strict-safe local `net.parquet_*` wrapper as described in that request.

Evidence was taken with the installed `drocer 0.7.0.preview` (build `20261128-0`) on 2026-12-19.
