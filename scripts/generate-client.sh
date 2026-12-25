#!/usr/bin/env bash
# Regenerate the frontend's API client. Run this after any API change.
set -euo pipefail
cd "$(dirname "$0")/.."

(cd backend && uv run --locked python -m moneybriz.export_openapi)
(cd frontend && npm run generate-client)
