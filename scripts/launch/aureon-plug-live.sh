#!/usr/bin/env bash
# One-command autonomous plug-and-play launcher for Aureon-OS + Built-In Aureon 7B LLM (Linux & macOS).
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv --copies .venv
  .venv/bin/python -m pip install -U pip
  .venv/bin/python -m pip install -e ".[operator]" -r requirements-linux.txt
fi

if [[ ! -x frontend/node_modules/.bin/vite ]] && command -v npm >/dev/null 2>&1; then
  npm ci --ignore-scripts --prefix frontend
fi

exec .venv/bin/python scripts/aureon_autonomous_plug_and_play.py "$@"
