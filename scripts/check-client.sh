#!/usr/bin/env bash
# Fail if the committed API client doesn't match the backend.
set -euo pipefail
cd "$(dirname "$0")/.."

scripts/generate-client.sh

changes="$(git status --porcelain --untracked-files=all -- frontend/openapi.json frontend/src/client)"
if [[ -n "$changes" ]]; then
  echo "The generated client is out of date. Run scripts/generate-client.sh and commit the result:" >&2
  echo "$changes" >&2
  exit 1
fi
