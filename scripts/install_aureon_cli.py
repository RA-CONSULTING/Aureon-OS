#!/usr/bin/env python3
"""Install `aureon` and `aureon-llm` operational CLI shims into `.venv` (and optional `~/.local/bin`).

Leaves `pyproject.toml` `[project.scripts]` untouched so wheel packaging contracts remain green,
while enabling `aureon` and `aureon-llm` directly inside activated virtualenvs or user PATH.
"""

from __future__ import annotations

import argparse
import json
import os
import stat
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]


def install_cli_shims(*, include_user_bin: bool = False) -> Dict[str, List[str]]:
    installed: List[str] = []
    is_win = os.name == "nt"

    venv_bin = REPO_ROOT / ".venv" / ("Scripts" if is_win else "bin")
    targets = [venv_bin]
    if include_user_bin:
        targets.append(Path.home() / ".local" / "bin")

    for t_dir in targets:
        if not t_dir.exists() and t_dir == venv_bin:
            continue
        t_dir.mkdir(parents=True, exist_ok=True)
        if is_win:
            py_exe = REPO_ROOT / ".venv" / "Scripts" / "python.exe"
            cmd_body = (
                "@echo off\r\n"
                f'if exist "{py_exe}" (\r\n'
                f'    "{py_exe}" -m aureon.cli %*\r\n'
                "    exit /b %ERRORLEVEL%\r\n"
                ")\r\n"
                f'python "{REPO_ROOT / "scripts" / "aureon_llm.py"}" %*\r\n'
                "exit /b %ERRORLEVEL%\r\n"
            )
            for name in ("aureon.cmd", "aureon-llm.cmd"):
                dest = t_dir / name
                dest.write_text(cmd_body, encoding="utf-8")
                installed.append(str(dest))
        else:
            py_exe = REPO_ROOT / ".venv" / "bin" / "python"
            sh_body = (
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                f'if [[ -x "{py_exe}" ]]; then\n'
                f'  exec "{py_exe}" -m aureon.cli "$@"\n'
                "fi\n"
                f'exec python3 "{REPO_ROOT / "scripts" / "aureon_llm.py"}" "$@"\n'
            )
            for name in ("aureon", "aureon-llm"):
                dest = t_dir / name
                dest.write_text(sh_body, encoding="utf-8")
                dest.chmod(dest.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                installed.append(str(dest))

    return {"installed_shims": installed}


def main() -> int:
    ap = argparse.ArgumentParser(description="Install aureon and aureon-llm CLI shims")
    ap.add_argument("--user-bin", action="store_true", help="Also install shims into ~/.local/bin")
    args = ap.parse_args()
    out = install_cli_shims(include_user_bin=args.user_bin)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
