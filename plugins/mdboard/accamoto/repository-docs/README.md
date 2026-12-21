# accamoto/repository-docs

Use this local mdBoard artefact to audit, write or maintain a GitHub README and the repository documents it connects. The first deliverable is a reader who can verify a result and knows its limits.

Start with [the workflow](prompts/0-overview.md). For a concrete opening and migration plan see [the WBTC/USD example](templates/example.md).

From the repository root, with the package under the requested singular directory, run

```sh
pkg=plugin/mdboard/accamoto/repository-docs
mdboard artefact verify "$pkg/artefact.toml"
mdboard artefact show "$pkg/artefact.toml" --prompts --references
python3 "$pkg/scripts/check.py" "$pkg"
```

mdBoard scaffolds into plural `plugins/mdboard`. Use explicit paths here. Validation and display do not register the package. Install separately with the project's mdBoard workflow if discovery by ID is required. No lockfile is supplied. The artefact authors ordinary Markdown directly and requires no book build.

For an audit, request “Apply accamoto/repository-docs to the current checkout in audit mode. Return broken reader journeys, evidence and the smallest repair for each.” For authoring, specify the audience and writable paths. For maintenance, supply the changed contract or diff. No mode authorizes publishing or changing governance.
