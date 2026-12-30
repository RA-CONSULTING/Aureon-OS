#!/usr/bin/env python3
"""Turnkey Autonomous Plug-and-Play Launcher for Aureon-OS + Built-In Aureon 7B LLM.

Brings up the full sovereign Aureon-OS stack 100% in-house with zero external LLM APIs:
  1. Stages bundled in-repo `models/aureon-7b-v65k` (tokenizer, config, 40.37M
     `conversational_lora` adapter) and `models/aureon-hnc-v2-ogham32` (Ogham32 + GPNC
     1.750-bit prime-compressed HNC v2 model), and ensures canonical `aureon-7b-v65k`
     weights are verified in `runs/aureon-7b-v65k/hf/`.
  2. Auto-detects CUDA GPU (4-bit NF4 quantization on >= 6 GB VRAM) vs CPU fallback and
     starts the local Aureon 7B inference server (`127.0.0.1:11435`) with GPU JSON
     organism contract decoding.
  3. Starts the Sovereign Autonomous Agent Harness & Living Entity Loop (`127.0.0.1:8792`)
     with full natural-language tool/skill/code/API execution and offline neural voice.
  4. Starts the canonical Aureon-OS master organism & supervised fleet (`:5173` Unified
     Console, `:8790` Operator Gateway, `:8791` Market Status, `:8077` Public MCP,
     `:8799` ThoughtBus, HNC/Auris/QGITA 3-gear reasoning, and 4-venue multi-exchange
     execution — automatically live-armed when exchange keys are configured in `.env`,
     or paper/public-telemetry mode when `.env` keys are blank).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = REPO_ROOT / "state" / "plug_live"
PIDS_FILE = STATE_DIR / "pids.json"
LOGS_DIR = STATE_DIR / "logs"

EXPECTED_PORTS: tuple[tuple[int, str], ...] = (
    (11434, "Ollama GPU Engine (Merged Rank-32 Aureon-7B 32K GGUF)"),
    (11435, "Aureon 7B In-House LLM Server (/v1/chat/completions)"),
    (8792, "Sovereign Autonomous Agent Harness & Entity Loop"),
    (5173, "Unified React Console UI"),
    (8790, "Aureon Operator Gateway"),
    (8791, "Unified Multi-Exchange Status Server"),
    (8799, "Organism Circulation ThoughtBus"),
    (8888, "Orca Command Center"),
    (13002, "Mind Thought-Action Hub"),
    (13012, "Mind Neural Canvas"),
    (13337, "Harmonic Wave Dashboard"),
)


def _ollama_aureon_online() -> bool:
    if not _port_listening(11434):
        return False
    tags = _http_json("http://127.0.0.1:11434/api/tags", timeout=2.5)
    if not isinstance(tags, dict):
        return False
    models = tags.get("models") or []
    return any("aureon" in str(m.get("name") or "").lower() for m in models if isinstance(m, dict))


def _hnc_field_snapshot() -> dict[str, Any]:
    """Read latest HNC live trace entry directly via pure stdlib JSON tail (zero heavy imports)."""
    trace_path = REPO_ROOT / "state" / "hnc_live_trace.jsonl"
    try:
        if not trace_path.is_file():
            return {"available": False, "reason": "trace_missing"}
        with trace_path.open("rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            if size == 0:
                return {"available": False, "reason": "trace_empty"}
            fh.seek(max(0, size - 16384), os.SEEK_SET)
            lines = [ln for ln in fh.read().decode("utf-8", errors="replace").splitlines() if ln.strip()]
        if not lines:
            return {"available": False, "reason": "trace_empty"}
        rec = json.loads(lines[-1])
        recv_ts = float(rec.get("received_at") or rec.get("source_timestamp") or 0.0)
        age = round(max(0.0, time.time() - recv_ts), 2) if recv_ts > 0 else None
        fresh = age is not None and age <= 300.0
        return {
            "available": fresh,
            "step": rec.get("step"),
            "receipt_id": rec.get("receipt_id", ""),
            "lambda_t": rec.get("lambda_t"),
            "coherence_gamma": rec.get("coherence_gamma"),
            "consciousness_psi": rec.get("consciousness_psi"),
            "consciousness_level": rec.get("consciousness_level"),
            "symbolic_life_score": rec.get("symbolic_life_score"),
            "age_seconds": age,
        }
    except Exception as exc:
        return {"available": False, "error": str(exc)}


def _port_listening(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _http_json(url: str, timeout: float = 4.0) -> dict[str, Any] | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return None
    return None


def _load_dotenv_into_dict(env_path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not env_path.is_file():
        return out
    for raw in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and ((v[0] == v[-1] == '"') or (v[0] == v[-1] == "'")):
            v = v[1:-1]
        if k:
            out[k] = v
    return out


def _has_complete_exchange_keys(env_map: dict[str, str]) -> list[str]:
    venues: list[str] = []
    if env_map.get("CAPITAL_API_KEY") and env_map.get("CAPITAL_IDENTIFIER") and env_map.get("CAPITAL_PASSWORD"):
        venues.append("capital")
    if (env_map.get("KRAKEN_API_KEY") and env_map.get("KRAKEN_API_SECRET")):
        venues.append("kraken")
    if (env_map.get("ALPACA_API_KEY") or env_map.get("APCA_API_KEY_ID")) and (
        env_map.get("ALPACA_SECRET_KEY") or env_map.get("APCA_API_SECRET_KEY")
    ):
        venues.append("alpaca")
    if env_map.get("BINANCE_API_KEY") and env_map.get("BINANCE_API_SECRET"):
        venues.append("binance")
    return venues


def _detect_cuda() -> dict[str, Any]:
    """Fast stdlib `nvidia-smi` probe (<30ms, zero torch import overhead or warnings)."""
    try:
        proc = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=2.5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            parts = [p.strip() for p in proc.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 2:
                vram_gb = round(float(parts[1]) / 1024.0, 2)
                bnb_dir = REPO_ROOT / ".venv" / "Lib" / "site-packages" / "bitsandbytes"
                has_bnb = bnb_dir.is_dir() or (REPO_ROOT / ".venv" / "lib").is_dir()
                return {"cuda": True, "device_name": parts[0], "vram_gb": vram_gb, "bitsandbytes": has_bnb}
    except Exception:
        pass
    return {"cuda": False, "device_name": "cpu", "vram_gb": 0.0, "bitsandbytes": False}


def _spawn_detached(name: str, cmd: list[str], env: dict[str, str]) -> int:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / f"{name}.log"
    fh = log_path.open("a", encoding="utf-8")
    kwargs: dict[str, Any] = {
        "cwd": str(REPO_ROOT),
        "env": env,
        "stdout": fh,
        "stderr": subprocess.STDOUT,
        "stdin": subprocess.DEVNULL,
    }
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200) | getattr(
            subprocess, "DETACHED_PROCESS", 0x00000008
        )
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(cmd, **kwargs)
    return int(proc.pid)


def collect_status() -> dict[str, Any]:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    from bootstrap_aureon_llm import inspect_llm_status

    env_file = REPO_ROOT / ".env"
    merged_env = {**os.environ, **_load_dotenv_into_dict(env_file)}
    armed_venues = _has_complete_exchange_keys(merged_env)
    ports = {
        str(port): {"listening": _port_listening(port), "role": role}
        for port, role in EXPECTED_PORTS
    }
    readyz = _http_json("http://127.0.0.1:11435/readyz")
    autonomy = _http_json("http://127.0.0.1:8792/api/autonomy")
    return {
        "schema": "aureon.autonomous_plug_and_play_status.v1",
        "external_llm": False,
        "inhouse_llm": inspect_llm_status(verify_sha256=False),
        "hardware": _detect_cuda(),
        "ollama_aureon_gpu_online": _ollama_aureon_online(),
        "hnc_live_field": _hnc_field_snapshot(),
        "dotenv_present": env_file.is_file(),
        "keyed_venues": armed_venues,
        "trading_posture": (
            f"live_armed ({', '.join(armed_venues)})"
            if armed_venues
            else "paper_public_telemetry (add venue keys to .env to arm live orders)"
        ),
        "llm_server_11435": readyz,
        "agent_harness_8792": autonomy,
        "endpoints": ports,
    }


def stop_stack() -> int:
    stopped: list[int] = []
    if PIDS_FILE.is_file():
        try:
            recorded = json.loads(PIDS_FILE.read_text(encoding="utf-8"))
        except Exception:
            recorded = {}
        for _name, pid in (recorded.get("pids") or {}).items():
            if not isinstance(pid, int) or pid <= 0:
                continue
            try:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                else:
                    os.kill(pid, 15)
                stopped.append(pid)
            except Exception:
                pass
        PIDS_FILE.unlink(missing_ok=True)
    subprocess.run(
        [sys.executable, "-m", "aureon.launch.master", "--stop"],
        cwd=str(REPO_ROOT),
        check=False,
    )
    print(json.dumps({"stopped_pids": stopped, "ok": True}, indent=2))
    return 0


def launch_stack(*, skip_7b_download: bool = False, with_audio: bool = False, keepalive: bool = False) -> int:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    env_file = REPO_ROOT / ".env"
    env_example = REPO_ROOT / ".env.example"
    if not env_file.is_file() and env_example.is_file():
        shutil.copy2(env_example, env_file)
        print("[aureon] Created local .env from .env.example (edit .env to add exchange keys).", flush=True)

    # 1. Stage bundled models & optionally download canonical 7B base weights
    boot_args = [sys.executable, str(REPO_ROOT / "scripts" / "bootstrap_aureon_llm.py")]
    if skip_7b_download:
        boot_args.append("--stage-only")
    if with_audio:
        boot_args.append("--with-audio")
    subprocess.run(boot_args, cwd=str(REPO_ROOT), check=True)

    # Build child environment
    child_env = {**os.environ, **_load_dotenv_into_dict(env_file)}
    child_env["PYTHONUTF8"] = "1"
    child_env["PYTHONUNBUFFERED"] = "1"
    child_env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO_ROOT), str(REPO_ROOT / "training"), str(REPO_ROOT / "scripts"), str(REPO_ROOT / "mcp")]
    )
    child_env["AUREON_AUTONOMY_MODE"] = "full"
    child_env["AUREON_CODE_AUTO_APPROVE"] = "1"
    child_env["AUREON_ENTITY_LOOP_AUTOSTART"] = "1"
    child_env["AUREON_LLM_BASE_URL"] = "http://127.0.0.1:11435/v1"
    child_env["AUREON_LLM_MODEL"] = "aureon-7b-v65k"

    armed_venues = _has_complete_exchange_keys(child_env)
    if armed_venues:
        child_env.update(
            {
                "AUREON_LIVE_TRADING": "1",
                "AUREON_FUSION_ARM_LIVE": "1",
                "AUREON_DISABLE_REAL_ORDERS": "0",
                "AUREON_DISABLE_EXCHANGE_MUTATIONS": "0",
                "AUREON_ORDER_INTENT_PUBLISH": "1",
                "AUREON_UNIFIED_ORDER_EXECUTOR": "1",
                "AUREON_DRY_RUN": "0",
                "DRY_RUN": "0",
                "LIVE": "1",
                "CONFIRM_LIVE": child_env.get("CONFIRM_LIVE") or "yes",
                "AUREON_ORDER_AUTHORITY_MODE": child_env.get("AUREON_ORDER_AUTHORITY_MODE")
                or "intent_only_runtime_gated",
                "AUREON_ORDER_TICKET_REQUIRES_EXECUTOR": "1",
                "AUREON_AUDIT_MODE": "0",
            }
        )

    pids: dict[str, int] = {}

    # 2. Start local Aureon 7B server (:11435) if not already listening.
    # On single <= 10.5 GB VRAM GPUs where Ollama already holds the merged Rank-32 Aureon-7B GGUF in VRAM,
    # serve :11435 via the zero-extra-VRAM Flagship 32K OpenAI bridge so every organ shares one warm GPU model without OOM.
    model_weights = REPO_ROOT / "runs" / "aureon-7b-v65k" / "hf" / "model.safetensors"
    hw = _detect_cuda()
    if not _port_listening(11435):
        if _ollama_aureon_online() and (not hw["cuda"] or hw["vram_gb"] <= 10.5):
            bridge_cmd = [
                sys.executable,
                "-u",
                "-m",
                "aureon.cli",
                "serve",
                "--backend",
                "ollama",
                "--host",
                "127.0.0.1",
                "--port",
                "11435",
            ]
            pids["aureon_7b_server"] = _spawn_detached("aureon_7b_server", bridge_cmd, child_env)
            print(
                f"[aureon] Started VRAM-shared Flagship Aureon-7B 32K server (:11435 -> Ollama GPU) PID={pids['aureon_7b_server']}",
                flush=True,
            )
        elif model_weights.is_file():
            chat_cmd = [
                sys.executable,
                "-u",
                str(REPO_ROOT / "training" / "aureon_chat_server.py"),
                "--model",
                "runs/aureon-7b-v65k/hf",
                "--model-name",
                "aureon-7b-v65k",
                "--host",
                "127.0.0.1",
                "--port",
                "11435",
                "--lora-adapter",
                "runs/aureon-7b-v65k/conversational_lora",
                "--expected-weight-sha256",
                "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb",
                "--expected-weight-size",
                "13990806664",
                "--model-revision",
                "0757a7bdc36b190e9641a4cf421f89b9c66fab05",
            ]
            if (
                (REPO_ROOT / "runs" / "aureon-7b-v65k" / "coding_lora" / "adapter_config.json").is_file()
                or (REPO_ROOT / "models" / "aureon-7b-v65k" / "coding_lora" / "adapter_config.json").is_file()
            ):
                chat_cmd.extend(["--coding-lora", "runs/aureon-7b-v65k/coding_lora"])
            if hw["cuda"]:
                chat_cmd.append("--require-cuda")
                if hw["bitsandbytes"]:
                    chat_cmd.extend(["--quantize", "4bit"])
            llm_env = dict(child_env)
            llm_env["HF_HUB_OFFLINE"] = "1"
            llm_env["TRANSFORMERS_OFFLINE"] = "1"
            pids["aureon_7b_server"] = _spawn_detached("aureon_7b_server", chat_cmd, llm_env)
            print(f"[aureon] Started in-house Aureon 7B server (:11435) PID={pids['aureon_7b_server']}", flush=True)

    # 2b. Start Canonical HNC Live Field Daemon (continuous 5s Lambda(t), Gamma, Psi & Symbolic Life Score)
    hnc_snap = _hnc_field_snapshot()
    if not hnc_snap.get("available") or (hnc_snap.get("age_seconds") or 9999) > 30.0:
        pids["hnc_live_daemon"] = _spawn_detached(
            "hnc_live_daemon",
            [sys.executable, "-u", "-m", "aureon.core.hnc_live_daemon"],
            child_env,
        )
        print(f"[aureon] Started Canonical HNC Live Field Daemon PID={pids['hnc_live_daemon']}", flush=True)

    # 3. Start Sovereign Autonomous Agent Harness & Entity Loop (:8792)
    if not _port_listening(8792):
        harness_cmd = [
            sys.executable,
            "-u",
            str(REPO_ROOT / "scripts" / "talk_to_aureon.py"),
            "--serve",
            "--port",
            "8792",
        ]
        pids["sovereign_agent_harness"] = _spawn_detached(
            "sovereign_agent_harness", harness_cmd, child_env
        )
        print(
            f"[aureon] Started Sovereign Agent Harness & Entity Loop (:8792) PID={pids['sovereign_agent_harness']}",
            flush=True,
        )

    # 4. Boot canonical Aureon-OS master organism & Unified Console (:5173, :8790, :8791, :8077, :8799, 46 organs)
    if not _port_listening(5173) or not _port_listening(8790):
        master_env = dict(child_env)
        master_env.setdefault("AUREON_SKIP_DOCKER_BUILD", "1")
        pids["aureon_master"] = _spawn_detached(
            "aureon_master",
            [sys.executable, "-u", "-m", "aureon.launch.master"],
            master_env,
        )
        print(f"[aureon] Started canonical Aureon-OS master launcher PID={pids['aureon_master']}", flush=True)

    if pids:
        PIDS_FILE.write_text(json.dumps({"pids": pids, "ts": time.time()}, indent=2), encoding="utf-8")

    # Wait briefly for endpoints to come up
    deadline = time.time() + 45.0
    while time.time() < deadline:
        if _port_listening(8792) and (_port_listening(11435) or not model_weights.is_file()):
            break
        time.sleep(1.5)

    status = collect_status()
    print(json.dumps(status, indent=2, sort_keys=True))
    print("\n=== AUREON-OS SOVEREIGN AUTONOMOUS STACK READY ===", flush=True)
    print("  Unified Console UI : http://127.0.0.1:5173/", flush=True)
    print("  Agent Harness UI   : http://127.0.0.1:5173/console/agent-harness (API: http://127.0.0.1:8792/)", flush=True)
    print("  Aureon 7B LLM API  : http://127.0.0.1:11435/v1 (100% in-house, zero external LLMs)", flush=True)
    print("  CLI Studio REPL    : .\\aureon.cmd", flush=True)
    if keepalive:
        print("[aureon] Self-healing supervisor watchdog active (stop cleanly with `aureon down`).", flush=True)
        try:
            while PIDS_FILE.is_file():
                time.sleep(10.0)
                if not PIDS_FILE.is_file():
                    break
                try:
                    changed = False
                    if not _port_listening(11435) and _ollama_aureon_online():
                        pids["aureon_7b_server"] = _spawn_detached(
                            "aureon_7b_server",
                            [sys.executable, "-u", "-m", "aureon.cli", "serve", "--backend", "ollama", "--host", "127.0.0.1", "--port", "11435"],
                            child_env,
                        )
                        print(f"[aureon-watchdog] Respawned :11435 Flagship server PID={pids['aureon_7b_server']}", flush=True)
                        changed = True
                    if not _port_listening(8792):
                        pids["sovereign_agent_harness"] = _spawn_detached(
                            "sovereign_agent_harness",
                            [sys.executable, "-u", str(REPO_ROOT / "scripts" / "talk_to_aureon.py"), "--serve", "--port", "8792"],
                            child_env,
                        )
                        print(f"[aureon-watchdog] Respawned :8792 Sovereign Agent Harness PID={pids['sovereign_agent_harness']}", flush=True)
                        changed = True
                    hnc_chk = _hnc_field_snapshot()
                    if not hnc_chk.get("available") or (hnc_chk.get("age_seconds") or 9999) > 180.0:
                        pids["hnc_live_daemon"] = _spawn_detached(
                            "hnc_live_daemon",
                            [sys.executable, "-u", "-m", "aureon.core.hnc_live_daemon"],
                            child_env,
                        )
                        print(f"[aureon-watchdog] Respawned Canonical HNC Live Daemon PID={pids['hnc_live_daemon']}", flush=True)
                        changed = True
                    if changed:
                        PIDS_FILE.write_text(json.dumps({"pids": pids, "ts": time.time()}, indent=2), encoding="utf-8")
                except Exception as exc:
                    print(f"[aureon-watchdog] transient check warning: {exc}", flush=True)
        except KeyboardInterrupt:
            pass
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="One-command autonomous plug-and-play launcher for Aureon-OS + in-house Aureon 7B LLM."
    )
    parser.add_argument("--status", action="store_true", help="Print live JSON readiness across LLM, organs, and endpoints.")
    parser.add_argument("--check", action="store_true", help="Alias for --status (non-mutating readiness check).")
    parser.add_argument("--stop", action="store_true", help="Stop recorded plug-live daemons and master stack.")
    parser.add_argument("--keepalive", action="store_true", help="Hold supervisor open so daemon children persist in managed shells.")
    parser.add_argument(
        "--skip-7b-download",
        action="store_true",
        help="Stage bundled in-repo models (LoRA + HNC v2 + tokenizer) without downloading the 13.99 GB 7B base weights.",
    )
    parser.add_argument(
        "--with-audio",
        action="store_true",
        help="Also bootstrap offline open-source neural voice models (Kokoro-82M, Piper, Faster-Whisper).",
    )
    args = parser.parse_args(argv)

    if args.status or args.check:
        print(json.dumps(collect_status(), indent=2, sort_keys=True))
        return 0
    if args.stop:
        return stop_stack()
    return launch_stack(
        skip_7b_download=args.skip_7b_download,
        with_audio=args.with_audio,
        keepalive=bool(args.keepalive),
    )


if __name__ == "__main__":
    raise SystemExit(main())
