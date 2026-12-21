# Write the supporting documents

Select only applicable pages from [the page patterns](../templates/pages.md). Give every page a single reader question. Distinguish a guided tutorial, a task recipe, an exact reference and a design explanation. A tutorial may choose one default. A reference must cover every supported value in scope.

For pipelines trace one record from source through validation and aggregation to output. Describe missing, zero, invalid, duplicate and late records separately where supported. Cite the tests that fix the boundaries. For a CLI include quoting, streams, exit behaviour and a failure example. For a service include request, response, permissions, retries and version compatibility. Do not extrapolate undocumented guarantees.

For maintainers connect setup to a focused test, then wider CI and review. For operators include detection, containment, recovery and a post-recovery check. Keep incident reporting private where the repository provides a private channel. Link to authoritative policy text unchanged.
