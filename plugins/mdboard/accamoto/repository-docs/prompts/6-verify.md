# Test what readers will do

Run the packaged checker on the package, then on the repository with explicit published entry files, for example

```sh
python3 plugins/mdboard/accamoto/repository-docs/scripts/check.py . README.md docs/api-data-dictionary.md docs/operations-runbook.md
```

It checks relative inline Markdown files, image alt text, fence balance and H1 count. Check anchors, reference-style links, HTML, external destinations, exact filename case and rendering separately. Follow each route both ways. Check that the target answers the promised question.

Use a disposable checkout for permitted examples. Record versions, command, status, relevant output and changed files. Compare against the text. Exercise a documented safe failure and recovery. Never run untrusted snippets, production jobs, paid downloads or destructive resets for a documentation check. Check sample payloads against schema and tests. Review the diff for secrets, unrelated edits and stale references.

Block a ready verdict for broken first steps, incorrect contracts, dangerous omissions or dead essential links. Distinguish failed checks from checks you could not run.
