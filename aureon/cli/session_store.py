"""Persistent 32K multi-turn CLI session store & Markdown transcript exporter."""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SESSIONS_DIR = REPO_ROOT / "state" / "cli_sessions"


def _sanitize_session_id(raw_id: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_.-]+", "_", (raw_id or "default").strip()).strip("_.")
    return clean[:64] or "default"


class FlagshipSessionStore:
    """Manage persistent named CLI sessions and rich Markdown transcript exports."""

    def __init__(self, sessions_dir: Path = DEFAULT_SESSIONS_DIR) -> None:
        self.sessions_dir = Path(sessions_dir)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    def path_for(self, session_id: str) -> Path:
        return self.sessions_dir / f"{_sanitize_session_id(session_id)}.json"

    def save(
        self,
        session_id: str,
        history: List[Dict[str, str]],
        *,
        pinned_files: List[str] | None = None,
        turn_receipts: List[Dict[str, Any]] | None = None,
        metadata: Dict[str, Any] | None = None,
    ) -> Path:
        sid = _sanitize_session_id(session_id)
        doc = {
            "schema": "aureon.flagship_cli_session.v1",
            "session_id": sid,
            "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "turn_count": sum(1 for m in history if m.get("role") == "user"),
            "pinned_files": list(pinned_files or []),
            "metadata": dict(metadata or {}),
            "history": list(history),
            "turn_receipts": list(turn_receipts or [])[-50:],
        }
        out = self.path_for(sid)
        out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return out

    def load(self, session_id: str) -> Dict[str, Any]:
        p = self.path_for(session_id)
        if not p.is_file():
            return {
                "session_id": _sanitize_session_id(session_id),
                "history": [],
                "pinned_files": [],
                "turn_receipts": [],
                "exists": False,
            }
        data = json.loads(p.read_text(encoding="utf-8"))
        data["exists"] = True
        return data

    def list_sessions(self) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for f in sorted(self.sessions_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
                rows.append(
                    {
                        "session_id": doc.get("session_id") or f.stem,
                        "turn_count": int(doc.get("turn_count") or 0),
                        "updated_utc": doc.get("updated_utc") or "",
                        "pinned_files": len(doc.get("pinned_files") or []),
                        "path": str(f),
                    }
                )
            except Exception:
                continue
        return rows

    def export_markdown(
        self,
        export_path: str | Path,
        *,
        session_id: str,
        history: List[Dict[str, str]],
        turn_receipts: List[Dict[str, Any]] | None = None,
    ) -> Path:
        target = Path(export_path)
        if not target.is_absolute():
            target = (Path.cwd() / target).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        lines: List[str] = [
            f"# Aureon Flagship 32K Session Transcript — `{session_id}`",
            "",
            f"- **Exported**: `{now_utc}`",
            f"- **Turns**: `{sum(1 for m in history if m.get('role') == 'user')}`",
            "- **Runtime**: `Aureon-OS Unified Flagship 7B (32,768-Token Context, Zero External Cloud LLMs)`",
            "",
            "---",
            "",
        ]
        receipts = list(turn_receipts or [])
        turn_idx = 0
        for msg in history:
            role = str(msg.get("role") or "user").lower()
            content = str(msg.get("content") or "").strip()
            if role == "user":
                turn_idx += 1
                lines.append(f"## Turn {turn_idx} — Operator")
                lines.append("")
                lines.append(content)
                lines.append("")
            elif role == "assistant":
                lines.append(f"### Aureon Flagship")
                lines.append("")
                lines.append(content)
                lines.append("")
                if turn_idx - 1 < len(receipts):
                    r = receipts[turn_idx - 1]
                    lines.append(
                        f"> `mode={r.get('mode')}` · `backend={r.get('backend')}` · "
                        f"`ctx={r.get('packed_tokens', 0)}/32768` · `words={r.get('words', 0)}` · "
                        f"`sources={r.get('sources_used', [])}` · `{r.get('elapsed_ms', 0)}ms`"
                    )
                    lines.append("")
                lines.append("---")
                lines.append("")
        target.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        return target
