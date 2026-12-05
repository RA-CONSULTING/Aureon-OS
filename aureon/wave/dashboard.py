"""Browser dashboard for the live obsidian-wave substrate (aiohttp, house pattern).

Serves a self-contained page plus two JSON endpoints backed by the shared
WaveLiveRun loop (no synthetic data):

    GET  /            -> dashboard.html (detector bars, phase dials, SNR trace,
                         plate cross-section, gate chips, HNC telemetry)
    GET  /api/state   -> current loop snapshot
    POST /api/config  -> hot-swap modality / closed_loop / shuffle_null / target_ch

Port convention follows the repo's dashboards: default 13337, overridable via
``AUREON_OBSIDIAN_WAVE_PORT`` or ``--port``; binds 127.0.0.1 only (8790 stays
reserved for the operator gateway). CLI: ``python -m aureon.wave.dashboard``.
"""

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

import argparse
import asyncio
import json
import os
import threading
from pathlib import Path
from typing import Any

from aiohttp import web

from .live_state import WaveLiveRun

DASHBOARD_HTML_PATH = Path(__file__).with_name("dashboard.html")
DWC_STATUS_PATH = Path(__file__).resolve().parents[2] / "state" / "dwc_live_status.json"
DEFAULT_PORT = 13337
PORT_ENV = "AUREON_OBSIDIAN_WAVE_PORT"
_CONFIG_KEYS = ("modality", "closed_loop", "shuffle_null", "target_ch")


def create_app(run: WaveLiveRun) -> web.Application:
    """aiohttp application factory (kept testable: pass any WaveLiveRun)."""
    app = web.Application()
    html = DASHBOARD_HTML_PATH.read_text(encoding="utf-8")

    async def index(request: web.Request) -> web.Response:
        return web.Response(text=html, content_type="text/html")

    async def state(request: web.Request) -> web.Response:
        return web.json_response(run.snapshot())

    async def dwc_state(request: web.Request) -> web.Response:
        try:
            payload = json.loads(DWC_STATUS_PATH.read_text(encoding="utf-8"))
        except Exception:
            return web.json_response({"ok": False, "error": "dwc_status_unavailable"}, status=503)
        return web.json_response(payload)

    async def config(request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "invalid_json_body"}, status=400)
        changes = {key: payload[key] for key in _CONFIG_KEYS if key in payload}
        try:
            cfg = run.reconfigure(**changes)
        except (TypeError, ValueError) as exc:
            return web.json_response({"ok": False, "error": str(exc)}, status=400)
        return web.json_response({"ok": True, "config": cfg})

    app.router.add_get("/", index)
    app.router.add_get("/api/state", state)
    app.router.add_get("/api/dwc/state", dwc_state)
    app.router.add_post("/api/config", config)
    return app


def start_background_server(
    run: WaveLiveRun,
    *,
    host: str = "127.0.0.1",
    port: int = 0,
    timeout: float = 10.0,
) -> tuple[threading.Thread, dict[str, Any], threading.Event]:
    """
    Run the dashboard on its own event loop thread (ephemeral port when port=0).
    Returns (thread, context-dict with 'port', stop_event). Used by tests and by
    the TUI's --serve option.
    """
    loop = asyncio.new_event_loop()
    ready = threading.Event()
    stop_evt = threading.Event()
    ctx: dict[str, Any] = {"port": None, "error": None}

    def _target() -> None:
        asyncio.set_event_loop(loop)
        runner = web.AppRunner(create_app(run))

        async def _setup() -> None:
            await runner.setup()
            site = web.TCPSite(runner, host, port)
            await site.start()
            ctx["port"] = int(site._server.sockets[0].getsockname()[1])

        try:
            loop.run_until_complete(_setup())
            ready.set()
            while not stop_evt.is_set():
                loop.run_until_complete(asyncio.sleep(0.05))
            loop.run_until_complete(runner.cleanup())
        except Exception as exc:
            ctx["error"] = exc
            ready.set()
        finally:
            loop.close()

    thread = threading.Thread(target=_target, daemon=True, name="obsidian-wave-dashboard")
    thread.start()
    if not ready.wait(timeout=timeout):
        stop_evt.set()
        raise RuntimeError(f"dashboard_server_start_timeout:{ctx.get('error')}")
    if ctx["error"] is not None:
        raise RuntimeError(f"dashboard_server_start_failed:{ctx['error']}")
    return thread, ctx, stop_evt


def stop_background_server(thread: threading.Thread, stop_event: threading.Event) -> None:
    stop_event.set()
    thread.join(timeout=10.0)


def _resolve_port(requested: int | None) -> int:
    if requested is not None:
        return int(requested)
    return int(os.environ.get(PORT_ENV, DEFAULT_PORT))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aureon obsidian-wave live dashboard (browser)")
    parser.add_argument("--modality", default="rf", choices=sorted(("rf", "acoustic")))
    parser.add_argument("--port", type=int, default=None, help=f"default: ${PORT_ENV} or {DEFAULT_PORT}")
    parser.add_argument("--open-loop", action="store_true", help="start in open-loop (unsteered) mode")
    parser.add_argument("--shuffle-null", action="store_true", help="start on the shuffled-geometry null arm")
    parser.add_argument("--target-ch", type=int, default=2, choices=(0, 1, 2, 3))
    args = parser.parse_args(argv)
    port = _resolve_port(args.port)

    run = WaveLiveRun(
        modality=args.modality,
        closed_loop=not args.open_loop,
        shuffle_null=args.shuffle_null,
        target_ch=args.target_ch,
        enable_status_telemetry=True,
    )
    run.start()
    app = create_app(run)
    print(f"Aureon Obsidian Wave dashboard -> http://127.0.0.1:{port}/  (Ctrl-C to stop)")
    try:
        web.run_app(app, host="127.0.0.1", port=port, print=None)
    finally:
        run.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
