#!/usr/bin/env bash
# Go back to an earlier copy of the data. Stop MoneyBriz first.
set -euo pipefail
cd "$(dirname "$0")/backend"
exec uv run --locked python -m moneybriz.restore
