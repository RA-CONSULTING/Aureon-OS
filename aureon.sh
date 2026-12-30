#!/usr/bin/env bash
set -euo pipefail
AUREON_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -x "${AUREON_ROOT}/.venv/bin/python" ]]; then
  exec "${AUREON_ROOT}/.venv/bin/python" -m aureon.cli "$@"
fi
exec python3 -m aureon.cli "$@"
