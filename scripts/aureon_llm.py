#!/usr/bin/env python3
"""Unified Operational Flagship Aureon LLM CLI, Rich 32K Studio REPL, & OpenAI SSE Server.

Entrypoint wrapper around `aureon.cli.flagship_cli` preserving full backwards compatibility
for `scripts/aureon_llm.py` (`--repl`, `--serve`, one-shot prompts, and `build_flagship_http_server`)
while exposing all 14 operational subcommands (`chat`, `ask`, `doctor`, `code`, `agent`, `world`,
`physics`, `organism`, `memory`, `skills`, `obsidian`, `voice`, `serve`, `bench`).

Examples:
  python scripts/aureon_llm.py                      # Interactive Rich 32K Operational Studio REPL
  python scripts/aureon_llm.py doctor               # 10-organ operational readiness scorecard
  python scripts/aureon_llm.py code "Write a Fenwick tree class" -o fenwick.py
  python scripts/aureon_llm.py ask "Review @aureon/core/chirp_bus_ocdm.py"
  python scripts/aureon_llm.py world "active wildfires and atmospheric turbulence"
  python scripts/aureon_llm.py physics "Proton at v = 0.995c Lorentz factor and momentum"
  python scripts/aureon_llm.py agent --list-tools
  python scripts/aureon_llm.py serve --port 11436
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.cli.flagship_cli import (
    build_cli_parser,
    build_flagship_http_server,
    main,
    run_doctor,
    run_openai_server,
    run_operational_repl,
)

__all__ = [
    "build_cli_parser",
    "build_flagship_http_server",
    "main",
    "run_doctor",
    "run_openai_server",
    "run_operational_repl",
]

if __name__ == "__main__":
    raise SystemExit(main())
