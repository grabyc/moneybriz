#!/usr/bin/env bash
# Install, build and start MoneyBriz at http://127.0.0.1:8000
set -euo pipefail
cd "$(dirname "$0")"

wanted="$(cat .nvmrc)"
found="$(node --version 2>/dev/null || echo none)"
if [[ "${found%%.*}" != "v${wanted%%.*}" ]]; then
  echo "MoneyBriz needs Node ${wanted%%.*}, but found: $found. Run 'nvm install' in this folder, then try again." >&2
  exit 1
fi
if ! command -v uv >/dev/null; then
  echo "MoneyBriz needs uv. See https://docs.astral.sh/uv/" >&2
  exit 1
fi

# Reinstall frontend packages only when the lock file has changed.
if [[ frontend/package-lock.json -nt frontend/node_modules/.package-lock.json ]]; then
  (cd frontend && npm ci --no-fund --no-audit)
fi
(cd frontend && npm run build)

cd backend
exec uv run --locked python -m moneybriz
