"""Permanent loopback runner for the Aureon plug-and-play stack cognition server (:8787)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import plug_and_play as p  # noqa: E402


def main() -> None:
    host = str(os.environ.get("AUREON_STACK_HOST") or "127.0.0.1").strip()
    port = int(os.environ.get("AUREON_STACK_PORT") or 8787)
    p.ensure_checkout_importable()
    from aureon.core.focus_director import get_focus_director

    get_focus_director(start_background=True)
    server = p.ThreadingHTTPServer((host, port), p.make_handler())
    print(f"Aureon stack health, cognition & FocusDirector WS/SSE listening on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
