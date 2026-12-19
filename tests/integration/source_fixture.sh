#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

output=$(drocer --actor agent run source_probe --grant fs,net -- "file://$PWD/tests/fixtures" 2>&1)
if [[ "$output" != *"item=objects=1 rows=2"* ]]; then
  echo "$output" >&2
  echo "source fixture failed: expected objects=1 rows=2" >&2
  exit 1
fi
echo "source fixture ok: objects=1 rows=2"
