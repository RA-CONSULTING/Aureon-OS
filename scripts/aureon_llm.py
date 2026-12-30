#!/usr/bin/env python3
"""One-Command Unified Flagship Aureon LLM CLI, 32K REPL, & OpenAI-Compatible Local Server.

Runs the merged Flagship Aureon-7B model (conversational + HNC research + coding)
with Aureon-OS's full On-The-Fly Intelligence System enabled automatically:
  - 32,768-token context window + 2,048–4,096 token output budget
  - 24-domain / 20-provider zero-key Live Open-Source World Hub (`pull_the_thread`)
  - 5-bit Ogham32 SWAR -> 36-ch OCDM -> ChirpBus -> 64-bit Godel-Prime Mycelia memory
  - Self-verifying Python Coding Workforce + Isolated `Test Pilot` + AST Self-Repair
  - Auto-connects to local `aureon_chat_server` (:11435) OR local Ollama
    (`hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M`) with ZERO external cloud LLM APIs.

Usage:
  python scripts/aureon_llm.py "Explain recent wildfire events and write a verified Fenwick tree in Python"
  python scripts/aureon_llm.py --repl
  python scripts/aureon_llm.py --serve --port 11436
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

os.environ.setdefault("AUREON_QUIET_STARTUP", "1")
logging.basicConfig(level=logging.ERROR)
logging.getLogger().setLevel(logging.ERROR)

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.intelligence.flagship_aureon_llm import (
    DEFAULT_MAX_NEW_TOKENS,
    FLAGSHIP_CONTEXT_WINDOW,
    FlagshipAureonLLM,
)


def run_repl(engine: FlagshipAureonLLM, *, max_tokens: int) -> int:
    backend = engine.resolve_active_backend()
    print(
        f"Aureon Flagship LLM — Unified 7B + On-The-Fly World/Coding/Mycelia Engine "
        f"[backend={backend} | context={engine.context_window:,} tokens | max_new={max_tokens:,}]"
    )
    print("Commands: /status, /reset, /quit\n")
    history: List[Dict[str, str]] = []
    while True:
        try:
            line = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            return 0
        if not line:
            continue
        if line.lower() in ("/quit", "/exit"):
            return 0
        if line.lower() == "/reset":
            history.clear()
            engine.reset_session("flagship_repl")
            print("[session history cleared]\n")
            continue
        if line.lower() == "/status":
            print(
                json.dumps(
                    {
                        "backend": engine.resolve_active_backend(),
                        "context_window": engine.context_window,
                        "ollama_num_ctx": engine.ollama_num_ctx,
                        "turns_in_memory": len(history),
                        "on_the_fly_enabled": True,
                    },
                    indent=2,
                )
            )
            continue

        history.append({"role": "user", "content": line})
        out = engine.complete(history, max_tokens=max_tokens)
        reply = out["reply"]
        history.append({"role": "assistant", "content": reply})
        otf = out.get("on_the_fly_receipt") or {}
        ctx = out.get("context_meta") or {}
        print(f"\nAureon>\n{reply}\n")
        print(
            f"  [{out['mode']} | backend={out['backend']} | words={otf.get('word_count', len(reply.split()))} | "
            f"ctx={ctx.get('packed_tokens', 0)}/{engine.context_window} toks | "
            f"sources={otf.get('sources_used') or []} | {out['elapsed_ms']}ms]\n"
        )


def run_openai_server(engine: FlagshipAureonLLM, host: str, port: int) -> int:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _send(self, code: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            p = self.path.split("?", 1)[0].rstrip("/")
            if p in ("/healthz", "/readyz"):
                self._send(
                    200,
                    {
                        "ok": True,
                        "ready": True,
                        "model": "aureon-7b-flagship",
                        "backend": engine.resolve_active_backend(),
                        "context_window": engine.context_window,
                        "on_the_fly_enabled": True,
                        "external_llm_required": False,
                    },
                )
                return
            if p == "/v1/models":
                self._send(
                    200,
                    {
                        "object": "list",
                        "data": [
                            {
                                "id": "aureon-7b-flagship",
                                "object": "model",
                                "owned_by": "aureon_own_model",
                                "context_window": engine.context_window,
                            }
                        ],
                    },
                )
                return
            self._send(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path.split("?", 1)[0].rstrip("/") != "/v1/chat/completions":
                self._send(404, {"error": "not found"})
                return
            length = int(self.headers.get("Content-Length", "0") or 0)
            req = json.loads(self.rfile.read(length).decode("utf-8"))
            msgs = req.get("messages") or []
            max_toks = int(req.get("max_tokens") or DEFAULT_MAX_NEW_TOKENS)
            temp = float(req.get("temperature") if req.get("temperature") is not None else 0.2)
            enable_otf = bool(req.get("enable_on_the_fly", True))
            res = engine.complete(msgs, max_tokens=max_toks, temperature=temp, enable_on_the_fly=enable_otf)
            self._send(
                200,
                {
                    "id": f"chatcmpl-{uuid.uuid4().hex[:16]}",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": "aureon-7b-flagship",
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": res["reply"]},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {
                        "prompt_tokens": (res.get("context_meta") or {}).get("packed_tokens", 0),
                        "completion_tokens": len(res["reply"].split()),
                        "total_tokens": (res.get("context_meta") or {}).get("packed_tokens", 0)
                        + len(res["reply"].split()),
                    },
                    "aureon_flagship": {
                        "mode": res["mode"],
                        "backend": res["backend"],
                        "context_meta": res.get("context_meta"),
                        "on_the_fly_receipt": res.get("on_the_fly_receipt"),
                        "coding_receipt": res.get("coding_receipt"),
                    },
                },
            )

    ThreadingHTTPServer.allow_reuse_address = True
    srv = ThreadingHTTPServer((host, port), Handler)
    print(f"[aureon-flagship] listening on http://{host}:{port}/v1 (context={engine.context_window:,})", flush=True)
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Unified Flagship Aureon-7B + On-The-Fly World & Coding Engine")
    ap.add_argument("prompt", nargs="*", help="One-shot prompt to run")
    ap.add_argument("--repl", action="store_true", help="Interactive multi-turn 32K REPL")
    ap.add_argument("--serve", action="store_true", help="Start OpenAI-compatible /v1/chat/completions server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=11436)
    ap.add_argument("--backend", choices=("auto", "aureon_server", "ollama"), default="auto")
    ap.add_argument("--ollama-model", default="hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M")
    ap.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_NEW_TOKENS)
    ap.add_argument("--num-ctx", type=int, default=16384)
    ap.add_argument("--cpu-only", action="store_true", help="Force Ollama CPU-only inference (num_gpu=0)")
    ap.add_argument("--json", action="store_true", help="Emit full JSON receipt on one-shot runs")
    args = ap.parse_args()

    engine = FlagshipAureonLLM(
        backend=args.backend,
        ollama_model=args.ollama_model,
        context_window=FLAGSHIP_CONTEXT_WINDOW,
        ollama_num_ctx=args.num_ctx,
        force_cpu_ollama=args.cpu_only,
    )

    if args.serve:
        return run_openai_server(engine, args.host, args.port)
    if args.repl or not args.prompt:
        return run_repl(engine, max_tokens=args.max_tokens)

    query = " ".join(args.prompt).strip()
    out = engine.complete([{"role": "user", "content": query}], max_tokens=args.max_tokens)
    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(out["reply"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
