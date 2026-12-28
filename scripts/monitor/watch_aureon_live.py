#!/usr/bin/env python3
"""Live Aureon-OS Continuous Organism, Voice & Autonomy Terminal Monitor.

Usage:
  python scripts/monitor/watch_aureon_live.py --once
  python scripts/monitor/watch_aureon_live.py --interval 3
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _tail_jsonl(path: Path, limit: int = 5) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    try:
        for line in reversed(path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit * 3 :]):
            s = line.strip()
            if not s.startswith("{"):
                continue
            obj = json.loads(s)
            if isinstance(obj, dict):
                rows.append(obj)
            if len(rows) >= limit:
                break
    except Exception:
        pass
    return rows


def collect_snapshot(harness_url: str = "http://127.0.0.1:8792") -> dict[str, Any]:
    snap: dict[str, Any] = {
        "ts_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "harness_url": harness_url,
    }
    try:
        r = requests.get(f"{harness_url.rstrip('/')}/api/monitor", timeout=5)
        if r.status_code == 200:
            snap["monitor"] = r.json()
            snap["harness_online"] = True
            return snap
    except Exception as exc:
        snap["harness_online"] = False
        snap["harness_error"] = str(exc)

    # Local state fallback if harness server is offline
    from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

    snap["neural_audio"] = get_neural_audio_engine().status()
    snap["recent_voice"] = _tail_jsonl(REPO_ROOT / "state" / "voice_activity_feed.jsonl", 5)
    snap["recent_mutations"] = _tail_jsonl(REPO_ROOT / "state" / "autonomy_audit.jsonl", 5)
    return snap


def render_snapshot(snap: dict[str, Any]) -> str:
    mon = snap.get("monitor") or {}
    tel = mon.get("telemetry") or {}
    hnc = tel.get("hnc") or {}
    auris = tel.get("auris") or {}
    conn = tel.get("connectome") or {}
    auto = tel.get("autonomy") or {}
    na = mon.get("neural_audio") or snap.get("neural_audio") or {}
    mic = mon.get("mic") or {}
    desk = mon.get("desktop") or {}
    voices = mon.get("recent_voice_turns") or snap.get("recent_voice") or []
    muts = mon.get("recent_mutations") or snap.get("recent_mutations") or []
    stories = mon.get("authored_stories") or []

    lines = [
        f"=== AUREON-OS LIVE ORGANISM & VOICE MONITOR [{snap['ts_utc']}] ===",
        f"7B GPU    : {tel.get('model', 'aureon-7b-v65k')} ({tel.get('aureon_7b_device', 'cuda')}) | borrowed_fallback=False",
        f"Autonomy  : mode={auto.get('mode', 'full')} | may_act={auto.get('may_act')} | live_trading={auto.get('live_trading')} | tools={auto.get('tool_count')}/18",
        f"HNC Field : step={hnc.get('step')} | Lambda={hnc.get('lambda_t')} | Gamma={hnc.get('coherence_gamma')} ({hnc.get('coherence_verdict')}) | Psi={hnc.get('consciousness_psi')}",
        f"Auris/Conn: Auris={auris.get('consensus')} ({auris.get('agreeing')}/{auris.get('total')}) | Connectome={conn.get('woven')}/{conn.get('nodes')} woven (unfelt={conn.get('unfelt')})",
        f"Neural TTS: kokoro={((na.get('kokoro') or {}).get('ready'))} (24kHz) | piper={((na.get('piper') or {}).get('ready'))} ({len(((na.get('piper') or {}).get('voices') or []))} voices)",
        f"Local STT : whisper={((na.get('whisper') or {}).get('ready'))} | silero_vad={((na.get('silero_vad') or {}).get('ready'))} | mic_listener={mic.get('running', False)}",
        f"Desktop   : armed={desk.get('armed', False)} | dry_run={desk.get('dry_run', True)} | emergency_stopped={desk.get('emergency_stopped', False)}",
        f"Stories   : {len(stories)} authored manuscript(s) in state/authored_stories/",
    ]
    if voices:
        lines.append("--- Recent Voice Exchanges ---")
        for v in voices[:4]:
            lines.append(
                f"  [{v.get('tts_backend') or 'voice'}] heard: {str(v.get('heard', ''))[:70]} -> {str(v.get('spoken') or v.get('reply', ''))[:95]}"
            )
    if muts:
        lines.append("--- Recent Live Mutations ---")
        for m in muts[:4]:
            lines.append(f"  [{m.get('event') or m.get('type')}] {json.dumps(m, default=str)[:115]}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Live Aureon-OS Organism & Voice Monitor")
    parser.add_argument("--once", action="store_true", help="Print one snapshot and exit")
    parser.add_argument("--json", action="store_true", help="Print raw JSON snapshot")
    parser.add_argument("--interval", type=float, default=3.0, help="Refresh interval seconds")
    parser.add_argument("--url", type=str, default="http://127.0.0.1:8792", help="Harness server URL")
    args = parser.parse_args()

    while True:
        snap = collect_snapshot(args.url)
        if args.json:
            print(json.dumps(snap, indent=2, default=str), flush=True)
        else:
            if not args.once:
                os.system("cls" if os.name == "nt" else "clear")
            print(render_snapshot(snap), flush=True)
        if args.once:
            return 0
        try:
            time.sleep(max(1.0, args.interval))
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
