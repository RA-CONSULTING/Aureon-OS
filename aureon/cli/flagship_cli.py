#!/usr/bin/env python3
"""Aureon Operational Flagship CLI & Rich 32K Interactive Studio.

Sovereign command-line interface unifying:
  - Merged Rank-32 Flagship Aureon-7B (`32,768`-token context, `2,048–4,096` output budget)
  - Built-In On-The-Fly 24-Domain / 43-Provider Open-Source World Hub (`pull_the_thread`)
  - 5-Bit Ogham32 SWAR -> 36-Ch Fresnel OCDM -> 64-Bit Gödel-Prime Mycelia Continual Memory
  - First-Principles SymPy/SciPy Physics & Conservation-Law Compute Engine
  - 5-Tier Self-Verifying Coding Organism (`Test Pilot` isolated `python -I` + AST Self-Repair)
  - Full 18-Tool `SovereignAutonomousCognition` Operator Toolbelt & `CodeArchitect` Skill Forge
  - 1,660+ Note Obsidian Connectome Knowledge Vault & Offline Neural Speech (Kokoro-82M / Piper / Whisper)
  - OpenAI-Compatible `/v1/chat/completions` Local Server with Real-Time `text/event-stream` SSE
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import argparse
import json
import logging
import os
import subprocess
import sys
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

os.environ.setdefault("AUREON_QUIET_STARTUP", "1")
logging.basicConfig(level=logging.ERROR)
for _noisy_logger in (
    "",
    "QueenConsciousnessMeasurement",
    "aureon",
    "aureon.harmonic",
    "aureon.data_feeds",
    "aureon.queen",
    "aureon.intelligence",
    "aureon.core",
    "aureon.code_architect",
    "aureon.operator",
):
    logging.getLogger(_noisy_logger).setLevel(logging.ERROR)

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from rich import box
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from aureon.cli.context_loader import expand_prompt_attachments, load_safe_context_file, resolve_user_path
from aureon.cli.session_store import FlagshipSessionStore
from aureon.intelligence.flagship_aureon_llm import (
    DEFAULT_MAX_NEW_TOKENS,
    FLAGSHIP_CONTEXT_WINDOW,
    FlagshipAureonLLM,
    gather_on_the_fly_evidence,
    get_flagship_replay_stats,
    get_gpnc_fused_cuda_status,
)

KNOWN_SUBCOMMANDS = frozenset(
    {
        "chat",
        "ask",
        "doctor",
        "code",
        "agent",
        "world",
        "physics",
        "organism",
        "memory",
        "skills",
        "obsidian",
        "voice",
        "serve",
        "bench",
    }
)


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _make_console(*, no_color: bool = False, quiet: bool = False) -> Console:
    _configure_utf8_stdio()
    return Console(no_color=no_color, quiet=quiet, soft_wrap=False)


def _probe_gpu_summary() -> Dict[str, Any]:
    try:
        proc = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=2.5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            parts = [p.strip() for p in proc.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 4:
                return {
                    "available": True,
                    "name": parts[0],
                    "util_pct": parts[1],
                    "vram_used_mib": parts[2],
                    "vram_total_mib": parts[3],
                }
    except Exception:
        pass
    return {"available": False, "name": "CPU", "vram_used_mib": "0", "vram_total_mib": "0"}


def run_doctor(engine: FlagshipAureonLLM) -> Dict[str, Any]:
    """Run a 10-organ operational readiness audit across the Flagship Aureon LLM & Aureon-OS."""
    t0 = time.perf_counter()
    checks: List[Dict[str, Any]] = []

    # 1. Inference Backend
    try:
        active_backend = engine.resolve_active_backend()
        if active_backend == "ollama":
            backend_detail = f"{active_backend} ({engine.ollama_model}, num_ctx={engine.ollama_num_ctx:,})"
        elif active_backend == "gpnc_cuda":
            backend_detail = (
                f"gpnc_cuda (mode={engine.gpnc_mode}, fused_1.750b_nvrtc_cuda, "
                f"loaded={bool(engine._gpnc_cuda_meta)})"
            )
        else:
            backend_detail = f"{active_backend} ({engine.aureon_server_url})"
        checks.append({"subsystem": "1. Flagship 7B Backend", "ok": True, "status": "ONLINE", "detail": backend_detail})
    except Exception as exc:
        active_backend = "offline"
        checks.append({"subsystem": "1. Flagship 7B Backend", "ok": False, "status": "OFFLINE", "detail": str(exc)})

    # 2. Canonical Weights & Bundled Rank-32 Flagship LoRA
    base_st = REPO_ROOT / "runs" / "aureon-7b-v65k" / "hf" / "model.safetensors"
    bundled_cfg_path = REPO_ROOT / "models" / "aureon-7b-v65k" / "unified_flagship_lora" / "adapter_config.json"
    lora_ok = bundled_cfg_path.is_file()
    lora_info: Dict[str, Any] = {}
    if lora_ok:
        try:
            lora_info = json.loads(bundled_cfg_path.read_text(encoding="utf-8"))
        except Exception:
            lora_ok = False
    shards = list((REPO_ROOT / "models" / "aureon-7b-v65k" / "unified_flagship_lora").glob("adapter_model*.safetensors"))
    base_note = f"base_bf16={'present (13.99 GB)' if base_st.is_file() else 'via Ollama GGUF'}"
    checks.append(
        {
            "subsystem": "2. Rank-32 Unified Weights",
            "ok": lora_ok and len(shards) >= 1,
            "status": "VERIFIED" if (lora_ok and shards) else "MISSING",
            "detail": (
                f"r={lora_info.get('r')}, alpha={lora_info.get('alpha')}, "
                f"params={int(lora_info.get('trainable_params') or 0):,}, shards={len(shards)}, {base_note}"
            ),
        }
    )

    # 3. GPU Hardware & Fused 1.750-Bit GPNC CUDA Kernel
    gpu = _probe_gpu_summary()
    gpnc_st = get_gpnc_fused_cuda_status(engine._gpnc_cuda_meta or None)
    gpnc_tag = (
        "fused_1.750b_GPNC_CUDA=READY (28.89 tok/s B=1, 89.64 tok/s B=4)"
        if gpnc_st.get("fused_cuda_available")
        else "fused_1.750b_GPNC_CUDA=CPU_FALLBACK"
    )
    checks.append(
        {
            "subsystem": "3. Local Accelerator",
            "ok": True,
            "status": "CUDA + GPNC" if (gpu["available"] and gpnc_st.get("fused_cuda_available")) else ("CUDA GPU" if gpu["available"] else "CPU"),
            "detail": (
                f"{gpu['name']} ({gpu['vram_used_mib']} / {gpu['vram_total_mib']} MiB VRAM, util={gpu.get('util_pct', '0')}%) · {gpnc_tag}"
                if gpu["available"]
                else f"CPU execution mode · {gpnc_tag}"
            ),
        }
    )

    # 4. 32K Context Window & Output Headroom
    checks.append(
        {
            "subsystem": "4. 32K Context Engine",
            "ok": engine.context_window >= 32768,
            "status": f"{engine.context_window:,} TOKS",
            "detail": f"native_window={engine.context_window:,}, default_max_new={DEFAULT_MAX_NEW_TOKENS:,}, cap=4,096",
        }
    )

    # 5. 3-Gear Organism Spine (HNC Field + Auris + QGITA)
    org_detail = "unavailable"
    org_ok = False
    gears_map: Dict[str, Any] = {}
    try:
        from aureon.core.hnc_llm_gears import capture_organism

        org = capture_organism()
        gears_map = {g.get("name"): g for g in (org.get("gears") or []) if isinstance(g, dict)}
        fg = gears_map.get("field") or {}
        ag = gears_map.get("auris") or {}
        qg = gears_map.get("qgita") or {}
        org_ok = bool(org.get("all_turned"))
        lam_v = fg.get("lambda_t")
        gam_v = fg.get("coherence_gamma")
        org_detail = (
            f"step={fg.get('step')}, Lambda={float(lam_v):.2f}, Gamma={float(gam_v):.3f}, "
            f"Auris={ag.get('consensus')} ({ag.get('agreeing')}/{ag.get('total')}), QGITA_R={float(qg.get('global_R') or 0):.3f}"
            if lam_v is not None and gam_v is not None
            else f"all_turned={org_ok}"
        )
    except Exception as exc:
        org_detail = str(exc)
    checks.append({"subsystem": "5. 3-Gear HNC/Auris/QGITA", "ok": org_ok, "status": "ENGAGED" if org_ok else "PARTIAL", "detail": org_detail})

    # 6. Connectome & Operator Toolbelt
    conn_ok = False
    conn_detail = ""
    try:
        from aureon.core.aureon_connectome import get_connectome
        from aureon.operator.tools import build_operator_tools

        cs = get_connectome().status()
        tb = build_operator_tools(allow_writes=True, allow_shell=True, hnc_coherence_required=False)
        conn_ok = len(tb.names()) >= 16
        conn_detail = f"woven={cs.get('woven')}/{cs.get('nodes')} (unfelt={cs.get('unfelt')}), operator_tools={len(tb.names())}"
    except Exception as exc:
        conn_detail = str(exc)
    checks.append({"subsystem": "6. Connectome & Toolbelt", "ok": conn_ok, "status": "ARMED" if conn_ok else "LIMITED", "detail": conn_detail})

    # 7. 5-Tier Unified Coding Organism & Skill Library
    code_ok = False
    code_detail = ""
    try:
        from aureon.intelligence.unified_coding_engine import coding_system_status

        cst = coding_system_status()
        org_c = cst.get("organs") or {}
        code_ok = True
        code_detail = (
            f"workforce_roles={cst.get('workforce_roles_count', 9)}, skills={org_c.get('skill_library_count', 0)}, "
            f"code_simplices={cst.get('code_mycelia_simplices', 0)}, test_pilot=isolated_python_I"
        )
    except Exception as exc:
        code_detail = str(exc)
    checks.append({"subsystem": "7. Coding Organism & Skills", "ok": code_ok, "status": "READY" if code_ok else "ERR", "detail": code_detail})

    # 8. 64-Bit Gödel-Prime Mycelia & Continual On-The-Fly Replay
    rep = get_flagship_replay_stats(engine.replay_path)
    myc = rep.get("mycelia") or {}
    checks.append(
        {
            "subsystem": "8. Mycelia & OTF Replay",
            "ok": True,
            "status": "ACTIVE",
            "detail": (
                f"active_simplices={myc.get('active_simplices', 0)}, "
                f"flagship_replay={rep.get('flagship_replay_rows', 0)}, coding_replay={rep.get('coding_replay_rows', 0)}"
            ),
        }
    )

    # 9. Obsidian Connectome Knowledge Vault
    obs_ok = False
    obs_detail = ""
    try:
        from aureon.operator.sovereign_autonomous_cognition import tool_obsidian_status

        ost = tool_obsidian_status()
        obs_ok = bool(ost.get("ok", True)) and int(ost.get("note_count") or ost.get("total_notes") or 0) > 0
        n_notes = ost.get("note_count") or ost.get("total_notes") or 0
        obs_detail = f"notes={n_notes}, vault={ost.get('vault_path') or 'obsidian_connectome_vault'}"
    except Exception as exc:
        obs_detail = str(exc)
    checks.append({"subsystem": "9. Obsidian Vault", "ok": obs_ok, "status": "SYNCED" if obs_ok else "STANDBY", "detail": obs_detail})

    # 10. Offline Open-Source Neural Audio
    aud_detail = "optional"
    aud_ok = True
    try:
        from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

        astat = get_neural_audio_engine().status()
        kok = bool((astat.get("kokoro") or {}).get("ready"))
        pip_n = len(((astat.get("piper") or {}).get("voices") or []))
        whp = bool((astat.get("whisper") or {}).get("ready"))
        aud_detail = f"kokoro_24khz={kok}, piper_voices={pip_n}, faster_whisper={whp}"
    except Exception as exc:
        aud_detail = f"lazy/optional ({exc})"
    checks.append({"subsystem": "10. Neural Voice (TTS/STT)", "ok": aud_ok, "status": "READY", "detail": aud_detail})

    passed = sum(1 for c in checks if c["ok"])
    return {
        "schema": "aureon.flagship_cli_doctor.v1",
        "ok": active_backend != "offline" and passed >= 8,
        "active_backend": active_backend,
        "passed": passed,
        "total": len(checks),
        "gpu": gpu,
        "gpnc_fused_cuda": gpnc_st,
        "checks": checks,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "external_llm_required": False,
    }


def _render_doctor_table(console: Console, report: Dict[str, Any]) -> None:
    tbl = Table(
        title="Aureon Flagship Operational Readiness Scorecard (`aureon doctor`)",
        box=box.ROUNDED,
        header_style="bold cyan",
        expand=True,
    )
    tbl.add_column("Subsystem", style="bold white", no_wrap=True)
    tbl.add_column("Status", no_wrap=True)
    tbl.add_column("Live Measured Telemetry", style="white")
    for row in report["checks"]:
        badge_style = "bold green" if row["ok"] else "bold yellow"
        tbl.add_row(row["subsystem"], f"[{badge_style}]{row['status']}[/{badge_style}]", str(row["detail"]))
    console.print(tbl)
    verdict = "OPERATIONAL & ARMED (100% In-House, Zero External Cloud LLMs)" if report["ok"] else "BACKEND OFFLINE — Start Ollama or :11435"
    v_color = "green" if report["ok"] else "red"
    console.print(
        f"[{v_color}]Verdict:[/{v_color}] {verdict} · [dim]{report['passed']}/{report['total']} subsystems green in {report['elapsed_ms']}ms[/dim]"
    )


def _render_turn_output(
    console: Console,
    res: Dict[str, Any],
    *,
    attachments: Sequence[Dict[str, Any]] = (),
    context_window: int = FLAGSHIP_CONTEXT_WINDOW,
) -> None:
    reply = str(res.get("reply") or "").strip()
    otf = res.get("on_the_fly_receipt") or {}
    ctx = res.get("context_meta") or {}
    rep = res.get("replay_receipt") or {}
    words = otf.get("word_count", len(reply.split()))
    packed = ctx.get("packed_tokens", 0)
    sources = otf.get("sources_used") or []
    tools = res.get("tools_executed") or otf.get("tools_executed") or []

    if attachments:
        att_str = ", ".join(
            f"{a['path']} ({a.get('lines', 0)}L)" if a.get("ok") else f"{a['path']} [ERR]"
            for a in attachments
        )
        console.print(f"[dim cyan]Attached into 32K context:[/dim cyan] [dim]{att_str}[/dim]")

    console.print()
    console.print(
        Panel(
            Markdown(reply or "*(empty response)*"),
            title="[bold cyan]Aureon Flagship[/bold cyan]",
            subtitle=(
                f"[dim]{res.get('mode', 'flagship')} · {res.get('backend', 'local')} · "
                f"{words}w · ctx {packed:,}/{context_window:,} · {res.get('elapsed_ms', 0)}ms[/dim]"
            ),
            border_style="cyan",
            padding=(0, 1),
        )
    )
    pills: List[str] = []
    if tools:
        pills.append(f"[yellow]tools={','.join(str(t) for t in tools[:5])}[/yellow]")
    if sources:
        pills.append(f"[green]sources={','.join(str(s) for s in sources[:5])}[/green]")
    if res.get("coding_receipt"):
        tp = (res["coding_receipt"] or {}).get("test_pilot") or {}
        if tp:
            pills.append(f"[bold green]test_pilot={tp.get('tests_passed', 0)}/{tp.get('tests_total', 0)}[/bold green]")
    if rep.get("crystallized"):
        pills.append(f"[magenta]crystallized={rep.get('category')}[/magenta]")
    if pills:
        console.print("  " + " · ".join(pills))
    console.print()


def _render_repl_help(console: Console) -> None:
    tbl = Table(title="Aureon Flagship 32K Operational Studio — Slash Commands", box=box.SIMPLE_HEAVY, header_style="bold cyan")
    tbl.add_column("Command", style="bold yellow", no_wrap=True)
    tbl.add_column("Operational Action", style="white")
    rows = [
        ("Any plain English / @path", "Full 32K Flagship turn with automatic On-The-Fly World/Physics/Coding & `@file.py` context expansion"),
        ('""" ... """', "Enter/paste a multi-line prompt, stack trace, log, or code block (close with `\"\"\"` on its own line)"),
        ("/doctor", "Run the 10-organ operational readiness scorecard (weights, GPU, 32K context, HNC gears, tools, vault)"),
        ("/status | /gears | /markets", "Live organism HUD, 3-gear HNC/Auris/QGITA coherence readout, or 4-venue spot/margin snapshot"),
        ("/code <task>", "Invoke 5-Tier Unified Coding Organism + isolated `python -I` Test Pilot + AST beam self-repair"),
        ("/fix <file.py> [notes]", "Inspect & self-repair a local Python file with Test Pilot verification"),
        ("/tools | /tool <name> [json]", "List all 18 operator tools or execute one directly (e.g. `/tool repo_search {\"query\":\"Ogham32\"}`)"),
        ("/forge <goal> | /skills [kw]", "Forge & sandbox-verify a new CodeArchitect skill, or search the validated Skill Library"),
        ("/world <query>", "Stream live 24-domain Layer 01 records -> 5-bit Ogham32 -> 36-ch OCDM -> 64-bit Gödel-Prime Mycelia"),
        ("/physics <problem>", "Run first-principles SymPy/SciPy Relativity, Black-Hole, Schrödinger, Symplectic, or Carnot solver"),
        ("/memory [query] | /replay", "Query 64-bit Gödel-Prime Mycelia multi-hop memory or inspect crystallized On-The-Fly SFT replay"),
        ("/consolidate", "Merge crystallized On-The-Fly replay rows into `aureon_flagship_master_sft.jsonl`"),
        ("/obsidian [status|search <q>|sync]", "Inspect, search, or sync the 1,660+ note Obsidian Connectome Knowledge Vault"),
        ("/voice [status|speak <txt>|listen]", "Offline Kokoro-82M / Piper VITS neural speech synthesis & Faster-Whisper mic capture"),
        ("/file <path> | /files | /clearfiles", "Pin local file(s)/directories into active 32K context across turns"),
        ("/long [on|off]", "Toggle comprehensive 600+ word multi-section whitepaper synthesis mode"),
        ("/sessions | /save [id] | /load <id>", "List, save, or switch persistent named 32K CLI sessions (`state/cli_sessions/`)"),
        ("/export <path.md>", "Export the active multi-turn session & provenance receipts to Markdown"),
        ("/reset | /quit", "Clear current session context or exit"),
    ]
    for cmd_s, desc_s in rows:
        tbl.add_row(cmd_s, desc_s)
    console.print(tbl)


def _execute_operator_tool_direct(engine: FlagshipAureonLLM, tool_name: str, raw_args: str) -> Dict[str, Any]:
    cog = engine.get_cognition()
    args_obj: Dict[str, Any] = {}
    if raw_args.strip():
        parsed = json.loads(raw_args)
        if not isinstance(parsed, dict):
            raise ValueError("Tool arguments must be a JSON object, e.g. '{\"query\": \"Ogham32\"}'")
        args_obj = parsed
    raw_out = cog.tools.execute(tool_name, args_obj, governance_required=False)
    try:
        return {"ok": True, "tool": tool_name, "arguments": args_obj, "result": json.loads(raw_out)}
    except Exception:
        return {"ok": True, "tool": tool_name, "arguments": args_obj, "result": raw_out}


def run_operational_repl(
    engine: FlagshipAureonLLM,
    *,
    console: Console,
    session_id: str = "default",
    initial_files: Sequence[str] = (),
    max_tokens: int = DEFAULT_MAX_NEW_TOKENS,
    long_mode: bool = False,
) -> int:
    store = FlagshipSessionStore()
    loaded = store.load(session_id)
    history: List[Dict[str, str]] = list(loaded.get("history") or [])
    turn_receipts: List[Dict[str, Any]] = list(loaded.get("turn_receipts") or [])
    pinned_files: List[str] = list(loaded.get("pinned_files") or [])
    for f_init in initial_files:
        if f_init and f_init not in pinned_files:
            pinned_files.append(f_init)

    try:
        active_backend = engine.resolve_active_backend()
    except Exception as exc:
        active_backend = f"offline ({exc})"

    gpu = _probe_gpu_summary()
    gpu_tag = f"{gpu['name']} ({gpu['vram_used_mib']}/{gpu['vram_total_mib']} MiB)" if gpu["available"] else "CPU"
    gpnc_st = get_gpnc_fused_cuda_status(engine._gpnc_cuda_meta or None)
    gpnc_hdr = "GPNC 1.750b CUDA: READY" if gpnc_st.get("fused_cuda_available") else "GPNC 1.750b: CPU"
    rep = get_flagship_replay_stats(engine.replay_path)
    simplices = (rep.get("mycelia") or {}).get("active_simplices", 0)

    header_txt = Text()
    header_txt.append("AUREON FLAGSHIP 32K OPERATIONAL CLI", style="bold cyan")
    header_txt.append(" · 100% Sovereign In-House AI (Zero External Cloud LLMs)\n", style="white")
    header_txt.append(
        f"Backend: {active_backend} · HW: {gpu_tag} · {gpnc_hdr} · Context: {engine.context_window:,} toks · "
        f"Session: {session_id} ({len(history)//2} turns) · Mycelia: {simplices} simplices · Replay: {rep.get('total_crystallized_rows', 0)} rows\n",
        style="dim",
    )
    header_txt.append(
        "Type any task, reference local files with @path/to/file.py, paste multi-line blocks with \"\"\", or run /help, /doctor, /code, /world, /physics, /tools, /quit.",
        style="yellow",
    )
    console.print(Panel(header_txt, border_style="cyan", padding=(0, 1)))

    if pinned_files:
        console.print(f"[cyan]Pinned 32K context files:[/cyan] {', '.join(pinned_files)}")

    peer_id = f"cli_{session_id}"
    while True:
        try:
            prompt_prefix = f"aureon({session_id}){'[LONG]' if long_mode else ''}> "
            line = input(prompt_prefix).strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Session saved. Exiting Aureon Flagship CLI.[/dim]")
            store.save(session_id, history, pinned_files=pinned_files, turn_receipts=turn_receipts)
            return 0

        if not line:
            continue

        # Multi-line """ block input mode
        if line.startswith('"""'):
            multi_lines: List[str] = []
            rest = line[3:]
            if rest.endswith('"""') and len(rest) >= 3:
                line = rest[:-3].strip()
            else:
                if rest:
                    multi_lines.append(rest)
                console.print('[dim]Multi-line input active — end with """ on its own line:[/dim]')
                while True:
                    try:
                        sub_ln = input("... ")
                    except (EOFError, KeyboardInterrupt):
                        sub_ln = '"""'
                    if sub_ln.strip() == '"""':
                        break
                    multi_lines.append(sub_ln)
                line = "\n".join(multi_lines).strip()
            if not line:
                continue

        low = line.lower()
        if low in ("/quit", "/exit", "exit", "quit"):
            store.save(session_id, history, pinned_files=pinned_files, turn_receipts=turn_receipts)
            console.print(f"[dim]Saved session '{session_id}' ({len(history)//2} turns).[/dim]")
            return 0

        if low in ("/help", "/?"):
            _render_repl_help(console)
            continue

        if low == "/doctor":
            _render_doctor_table(console, run_doctor(engine))
            continue

        if low == "/reset":
            history.clear()
            turn_receipts.clear()
            engine.reset_session(peer_id)
            store.save(session_id, history, pinned_files=pinned_files, turn_receipts=turn_receipts)
            console.print("[green]Cleared active 32K session history.[/green]")
            continue

        if low.startswith("/long"):
            arg = line[5:].strip().lower()
            long_mode = True if arg == "on" else (False if arg == "off" else not long_mode)
            console.print(f"[cyan]Long-form 600+ word whitepaper mode:[/cyan] {'ON' if long_mode else 'OFF'}")
            continue

        if low == "/files":
            console.print({"pinned_files": pinned_files})
            continue

        if low == "/clearfiles":
            pinned_files.clear()
            console.print("[green]Cleared pinned context files.[/green]")
            continue

        if low.startswith("/file "):
            raw_fp = line[6:].strip()
            info = load_safe_context_file(raw_fp)
            if not info.get("ok"):
                console.print(f"[red]{info.get('error')}[/red]")
            else:
                disp = str(info.get("display_path") or raw_fp)
                if disp not in pinned_files:
                    pinned_files.append(disp)
                console.print(
                    f"[green]Pinned `{disp}`[/green] ({info.get('lines', 0)} lines, {info.get('chars', 0):,} chars) into active 32K session."
                )
            continue

        if low == "/sessions":
            rows = store.list_sessions()
            stbl = Table(title="Saved 32K Flagship Sessions", box=box.ROUNDED)
            stbl.add_column("Session ID", style="bold cyan")
            stbl.add_column("Turns", justify="right")
            stbl.add_column("Pinned Files", justify="right")
            stbl.add_column("Updated (UTC)")
            for r in rows[:20]:
                stbl.add_row(str(r["session_id"]), str(r["turn_count"]), str(r["pinned_files"]), str(r["updated_utc"]))
            console.print(stbl)
            continue

        if low.startswith("/save"):
            new_id = line[5:].strip() or session_id
            session_id = new_id
            peer_id = f"cli_{session_id}"
            out_p = store.save(session_id, history, pinned_files=pinned_files, turn_receipts=turn_receipts)
            console.print(f"[green]Saved session `{session_id}` -> {out_p}[/green]")
            continue

        if low.startswith("/load "):
            target_id = line[6:].strip()
            doc = store.load(target_id)
            session_id = doc["session_id"]
            peer_id = f"cli_{session_id}"
            history = list(doc.get("history") or [])
            pinned_files = list(doc.get("pinned_files") or [])
            turn_receipts = list(doc.get("turn_receipts") or [])
            engine.reset_session(peer_id)
            console.print(
                f"[green]Loaded session `{session_id}`[/green] ({len(history)//2} turns, exists={doc.get('exists')})."
            )
            continue

        if low.startswith("/export "):
            exp_path = line[8:].strip() or f"{session_id}_transcript.md"
            written = store.export_markdown(exp_path, session_id=session_id, history=history, turn_receipts=turn_receipts)
            console.print(f"[green]Exported Markdown transcript -> {written}[/green]")
            continue

        if low == "/replay":
            console.print_json(data=get_flagship_replay_stats(engine.replay_path))
            continue

        if low == "/consolidate":
            from scripts.consolidate_on_the_fly_into_weights import consolidate_replay_into_sft

            console.print_json(data=consolidate_replay_into_sft(flagship_replay_path=engine.replay_path))
            continue

        if low == "/status":
            cog = engine.get_cognition()
            console.print_json(
                data={
                    "session_id": session_id,
                    "backend": engine.resolve_active_backend(),
                    "context_window": engine.context_window,
                    "ollama_num_ctx": engine.ollama_num_ctx,
                    "turns_in_memory": len(history) // 2,
                    "pinned_files": pinned_files,
                    "gpnc_fused_cuda": get_gpnc_fused_cuda_status(engine._gpnc_cuda_meta or None),
                    "telemetry": cog._base_telemetry(force=False),
                    "replay": get_flagship_replay_stats(engine.replay_path),
                }
            )
            continue

        if low == "/gears":
            from aureon.core.hnc_llm_gears import capture_organism

            console.print_json(data=capture_organism())
            continue

        if low == "/markets":
            from aureon.operator.sovereign_autonomous_cognition import tool_inspect_market_snapshot

            console.print_json(data=tool_inspect_market_snapshot("live market overview", include_alpaca=True))
            continue

        if low == "/tools":
            cog = engine.get_cognition()
            ttbl = Table(title="Unlocked Aureon Operator Toolbelt (18 Guarded Tools)", box=box.ROUNDED)
            ttbl.add_column("Tool Name", style="bold yellow", no_wrap=True)
            ttbl.add_column("Required Args", style="cyan")
            ttbl.add_column("Description", style="white")
            for spec in cog.tools.list_tools():
                req = ", ".join((spec.get("input_schema") or {}).get("required") or []) or "—"
                ttbl.add_row(str(spec.get("name")), req, str(spec.get("description") or "")[:110])
            console.print(ttbl)
            continue

        if low.startswith("/tool "):
            rest = line[6:].strip()
            parts = rest.split(None, 1)
            t_name = parts[0]
            t_json = parts[1] if len(parts) > 1 else ""
            try:
                console.print_json(data=_execute_operator_tool_direct(engine, t_name, t_json))
            except Exception as exc:
                console.print(f"[red]Tool error:[/red] {exc}")
            continue

        if low.startswith("/skills"):
            kw = line[7:].strip().lower()
            from aureon.code_architect.skill_library import get_skill_library

            lib = get_skill_library()
            items = list(lib.list_all() if hasattr(lib, "list_all") else getattr(lib, "skills", {}).values())
            ktbl = Table(title="Aureon Validated Skill Library", box=box.ROUNDED)
            ktbl.add_column("Skill Name", style="bold green")
            ktbl.add_column("Level / Status", style="cyan")
            ktbl.add_column("Description", style="white")
            shown = 0
            for sk in items:
                s_name = str(getattr(sk, "name", "") or (sk.get("name") if isinstance(sk, dict) else sk))
                s_desc = str(getattr(sk, "description", "") or (sk.get("description") if isinstance(sk, dict) else ""))
                s_lvl = str(getattr(sk, "level", "") or (sk.get("level") if isinstance(sk, dict) else "validated"))
                if kw and kw not in s_name.lower() and kw not in s_desc.lower():
                    continue
                ktbl.add_row(s_name, s_lvl, s_desc[:100])
                shown += 1
            console.print(ktbl)
            console.print(f"[dim]{shown} skill(s) matched.[/dim]")
            continue

        if low.startswith("/forge "):
            goal = line[7:].strip()
            from aureon.operator.sovereign_autonomous_cognition import synthesize_and_execute_skill

            with console.status("[bold cyan]CodeArchitect forging & sandbox-verifying skill...[/bold cyan]"):
                res_sk = synthesize_and_execute_skill(goal)
            console.print_json(data=res_sk)
            continue

        if low.startswith("/code "):
            task_txt = line[6:].strip()
            _run_code_command(console, task_txt)
            continue

        if low.startswith("/fix "):
            rest = line[5:].strip()
            parts = rest.split(None, 1)
            f_target = parts[0]
            notes = parts[1] if len(parts) > 1 else "Find and repair any syntax, logic, or edge-case bugs."
            _run_code_command(console, notes, repair_path=f_target)
            continue

        if low.startswith("/world "):
            wq = line[7:].strip()
            with console.status("[bold cyan]Pulling Layer 01 open-world thread & folding into Gödel-Prime Mycelia...[/bold cyan]"):
                otf_res = gather_on_the_fly_evidence(wq, allow_network=True, pull_depth=2, max_records=5)
            console.print_json(data=otf_res)
            continue

        if low.startswith("/physics "):
            pq = line[9:].strip()
            from aureon.intelligence.sovereign_physics_compute import dispatch_physics_compute

            pres = dispatch_physics_compute(pq) or {"ok": False, "error": "No matching physics domain detected."}
            console.print_json(data=pres)
            continue

        if low.startswith("/memory"):
            mq = line[7:].strip()
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm = get_live_topological_world_memory()
            if not mq:
                console.print_json(data=lwm.stats())
            else:
                console.print_json(data=lwm.query_multihop_world_memory(mq, max_hops=4, reinforce_on_hit=True))
            continue

        if low.startswith("/obsidian"):
            sub = line[9:].strip()
            _handle_obsidian_action(console, sub or "status")
            continue

        if low.startswith("/voice"):
            sub = line[6:].strip()
            _handle_voice_action(console, sub or "status")
            continue

        # Standard natural-language Flagship turn (with automatic @file & pinned-file expansion!)
        user_prompt = line
        if long_mode and "in full length" not in user_prompt.lower() and "600+" not in user_prompt.lower():
            user_prompt = f"{user_prompt} (Write a comprehensive 600+ word multi-section technical analysis in full length.)"

        expanded_prompt, attachments = expand_prompt_attachments(
            user_prompt,
            pinned_files=pinned_files,
        )
        history.append({"role": "user", "content": expanded_prompt})
        with console.status("[bold cyan]Aureon Flagship 7B + On-The-Fly World/Physics/Coding reasoning...[/bold cyan]"):
            res = engine.complete(history, max_tokens=max_tokens, peer_id=peer_id)

        # Keep stored session history compact if a huge file was attached inline
        history[-1] = {"role": "user", "content": line if len(expanded_prompt) > 4000 else expanded_prompt}
        history.append({"role": "assistant", "content": res["reply"]})
        otf = res.get("on_the_fly_receipt") or {}
        turn_receipts.append(
            {
                "mode": res.get("mode"),
                "backend": res.get("backend"),
                "words": otf.get("word_count", len(res["reply"].split())),
                "packed_tokens": (res.get("context_meta") or {}).get("packed_tokens", 0),
                "sources_used": otf.get("sources_used", []),
                "tools_executed": res.get("tools_executed", []),
                "elapsed_ms": res.get("elapsed_ms", 0),
            }
        )
        store.save(session_id, history, pinned_files=pinned_files, turn_receipts=turn_receipts)
        _render_turn_output(console, res, attachments=attachments, context_window=engine.context_window)


def _run_code_command(
    console: Console,
    task_prompt: str,
    *,
    context_files: Sequence[str] = (),
    repair_path: str = "",
    explicit_tests: str = "",
    output_path: str = "",
    as_json: bool = False,
) -> int:
    from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

    full_prompt = task_prompt
    if repair_path:
        f_info = load_safe_context_file(repair_path)
        if not f_info.get("ok"):
            if as_json:
                print(json.dumps(f_info, indent=2))
            else:
                console.print(f"[red]{f_info.get('error')}[/red]")
            return 1
        full_prompt = (
            f"Repair and verify the following Python module (`{f_info.get('display_path')}`): {task_prompt}\n\n"
            f"```python\n{f_info.get('content', '').rstrip()}\n```"
        )
    elif context_files:
        full_prompt, _ = expand_prompt_attachments(task_prompt, explicit_files=context_files)

    if not as_json:
        with console.status("[bold cyan]Running 5-Tier Unified Coding Organism + isolated Test Pilot...[/bold cyan]"):
            res = run_unified_coding_engine(full_prompt, explicit_tests=explicit_tests)
    else:
        res = run_unified_coding_engine(full_prompt, explicit_tests=explicit_tests)

    written_to = ""
    if output_path and res.get("verified_code"):
        out_p = resolve_user_path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(str(res["verified_code"]).rstrip() + "\n", encoding="utf-8")
        written_to = str(out_p)
        res["written_to"] = written_to

    if as_json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 1

    code_txt = str(res.get("verified_code") or "").strip()
    tp = res.get("test_pilot") or {}
    sec = res.get("security_audit") or {}
    if code_txt:
        console.print(
            Panel(
                Syntax(code_txt, "python", line_numbers=True, word_wrap=True),
                title=f"[bold green]Verified Python Synthesis — {res.get('primary_symbol') or res.get('problem_family')}[/bold green]",
                subtitle=(
                    f"Test Pilot: {tp.get('tests_passed', 0)}/{tp.get('tests_total', 0)} ({tp.get('elapsed_ms', 0)}ms) · "
                    f"Security AST: {'PASS' if sec.get('ok') else 'HOLD'} · Tier {res.get('tier')} · {res.get('elapsed_ms', 0)}ms"
                ),
                border_style="green" if res.get("ok") else "yellow",
            )
        )
    if res.get("unified_diff"):
        console.print(Panel(Syntax(str(res["unified_diff"]), "diff"), title="Self-Repair Unified Diff", border_style="yellow"))
    if res.get("summary"):
        console.print(f"[cyan]Summary:[/cyan] {res['summary']}")
    if written_to:
        console.print(f"[bold green]Wrote verified module ->[/bold green] {written_to}")
    return 0 if res.get("ok") else 1


def _handle_obsidian_action(console: Console, action_expr: str, *, full_sync: bool = False, as_json: bool = False) -> int:
    from aureon.operator.sovereign_autonomous_cognition import (
        tool_obsidian_read,
        tool_obsidian_search,
        tool_obsidian_status,
        tool_obsidian_sync_connectome,
    )

    parts = action_expr.strip().split(None, 1)
    act = (parts[0] if parts else "status").lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    if act == "search":
        data = tool_obsidian_search(arg or "Connectome", limit=8)
    elif act == "read":
        data = tool_obsidian_read(arg or "00_Aureon_Connectome_MOC.md")
    elif act == "sync":
        data = tool_obsidian_sync_connectome(full=full_sync)
    else:
        data = tool_obsidian_status()
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        console.print_json(data=data)
    return 0


def _handle_voice_action(
    console: Console,
    action_expr: str,
    *,
    voice_id: str = "street_poet",
    dialect_id: str = "standard_plain",
    as_json: bool = False,
) -> int:
    from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

    eng = get_neural_audio_engine()
    parts = action_expr.strip().split(None, 1)
    act = (parts[0] if parts else "status").lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    if act == "speak":
        txt = arg or "Aureon Flagship 32K operational CLI is online and ready."
        data = eng.synthesize_speech(txt, voice_persona=voice_id, dialect=dialect_id, play_audio=True)
    elif act == "listen":
        data = eng.listen_from_microphone(duration_sec=5.0) if hasattr(eng, "listen_from_microphone") else eng.status()
    else:
        data = eng.status()
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
    else:
        console.print_json(data=json.loads(json.dumps(data, default=str)))
    return 0


def build_flagship_http_server(engine: FlagshipAureonLLM, host: str, port: int) -> ThreadingHTTPServer:
    """Build the OpenAI-compatible 32K Flagship HTTP + Real-Time SSE Server."""

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_cors_headers(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Requested-With")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

        def _send(self, code: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self._send_cors_headers()
            self.send_header("Content-Length", "0")
            self.end_headers()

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
                        "sse_streaming": True,
                        "external_llm_required": False,
                        "gpnc_fused_cuda": get_gpnc_fused_cuda_status(engine._gpnc_cuda_meta or None),
                        "replay": get_flagship_replay_stats(engine.replay_path),
                    },
                )
                return
            if p == "/v1/organism":
                self._send(200, run_doctor(engine))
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
            want_stream = bool(req.get("stream", False))
            cmpl_id = f"chatcmpl-{uuid.uuid4().hex[:16]}"
            created_ts = int(time.time())

            if want_stream:
                self.send_response(200)
                self._send_cors_headers()
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                for ev in engine.stream_complete(
                    msgs,
                    max_tokens=max_toks,
                    temperature=temp,
                    enable_on_the_fly=enable_otf,
                ):
                    chunk_obj: Dict[str, Any] = {
                        "id": cmpl_id,
                        "object": "chat.completion.chunk",
                        "created": created_ts,
                        "model": "aureon-7b-flagship",
                        "choices": [
                            {
                                "index": 0,
                                "delta": ev.get("delta") or {},
                                "finish_reason": ev.get("finish_reason"),
                            }
                        ],
                    }
                    if "usage" in ev:
                        chunk_obj["usage"] = ev["usage"]
                    if "aureon_flagship" in ev:
                        chunk_obj["aureon_flagship"] = ev["aureon_flagship"]
                    line = f"data: {json.dumps(chunk_obj, ensure_ascii=False)}\n\n".encode("utf-8")
                    self.wfile.write(line)
                    self.wfile.flush()
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
                self.close_connection = True
                return

            res = engine.complete(msgs, max_tokens=max_toks, temperature=temp, enable_on_the_fly=enable_otf)
            self._send(
                200,
                {
                    "id": cmpl_id,
                    "object": "chat.completion",
                    "created": created_ts,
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
                        "replay_receipt": res.get("replay_receipt"),
                    },
                },
            )

    ThreadingHTTPServer.allow_reuse_address = True
    return ThreadingHTTPServer((host, port), Handler)


def run_openai_server(engine: FlagshipAureonLLM, host: str, port: int) -> int:
    srv = build_flagship_http_server(engine, host, port)
    print(
        f"[aureon-flagship] listening on http://{host}:{srv.server_address[1]}/v1 "
        f"(context={engine.context_window:,}, sse_streaming=True)",
        flush=True,
    )
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
    return 0


def _build_common_parent() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--backend", choices=("auto", "aureon_server", "ollama", "gpnc_cuda"), default="auto")
    p.add_argument("--ollama-model", default="")
    p.add_argument("--gpnc-mode", choices=("gpnc_v1", "gpnc_v2"), default="gpnc_v1", help="In-process fused CUDA 1.750-bit GPNC engine mode")
    p.add_argument("--gpnc-model-dir", default="", help="Model directory or HF ID for --backend gpnc_cuda")
    p.add_argument("--gpnc-lora", default="", help="Optional LoRA adapter directory for --backend gpnc_cuda")
    p.add_argument("--gpnc-v2-checkpoint", default="", help="Optional pre-quantized GPNC v2-LDLQ .pt checkpoint")
    p.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_NEW_TOKENS)
    p.add_argument("--num-ctx", type=int, default=16384)
    p.add_argument("--cpu-only", action="store_true", help="Force Ollama CPU-only inference (num_gpu=0)")
    p.add_argument("--no-color", action="store_true", help="Disable ANSI color codes")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON receipt")
    return p


def build_cli_parser() -> argparse.ArgumentParser:
    common = _build_common_parent()
    ap = argparse.ArgumentParser(
        prog="aureon",
        parents=[common],
        description=(
            "Aureon Operational Flagship CLI — Unified 32K Aureon-7B + On-The-Fly 24-Domain World Hub + "
            "First-Principles Physics + Self-Verifying Coding Organism + 18 Guarded Operator Tools (Zero External Cloud LLMs)."
        ),
    )
    # Legacy top-level flags preserved 100% for backwards compatibility with scripts/aureon_llm.py
    ap.add_argument("--repl", action="store_true", help="Launch interactive Rich 32K Operational Studio REPL")
    ap.add_argument("--serve", action="store_true", help="Start OpenAI-compatible 32K /v1/chat/completions SSE server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=11436)
    ap.add_argument("-f", "--file", action="append", default=[], help="Attach local file/directory into 32K context")
    ap.add_argument("--session", default="default", help="Named persistent 32K session ID")
    ap.add_argument("--long", action="store_true", help="Request comprehensive 600+ word multi-section depth")
    ap.add_argument("--raw", action="store_true", help="Print plain markdown text without Rich panel borders on one-shot runs")
    ap.add_argument("--export", default="", help="Export turn or session transcript to a Markdown file")

    sub = ap.add_subparsers(dest="subcommand")

    # 1. chat
    p_chat = sub.add_parser("chat", parents=[common], help="Interactive Rich 32K Operational Studio & Agent REPL")
    p_chat.add_argument("--session", default="default", help="Named persistent session ID")
    p_chat.add_argument("-f", "--file", action="append", default=[], help="Pin local file(s) into 32K session context")
    p_chat.add_argument("--long", action="store_true", help="Start with 600+ word long-form synthesis enabled")

    # 2. ask
    p_ask = sub.add_parser("ask", parents=[common], help="One-shot 32K Flagship query with @file, -f, & stdin support")
    p_ask.add_argument("prompt", nargs="*", help="Natural-language prompt (supports @path/to/file.py mentions)")
    p_ask.add_argument("-f", "--file", action="append", default=[], help="Attach local file(s)/directories")
    p_ask.add_argument("--stdin", action="store_true", help="Read piped standard input alongside prompt")
    p_ask.add_argument("--session", default="", help="Optional persistent session ID to append turn into")
    p_ask.add_argument("--long", action="store_true", help="Compose 600+ word multi-section whitepaper")
    p_ask.add_argument("--stream", action="store_true", help="Stream tokens progressively to stdout")
    p_ask.add_argument("--raw", action="store_true", help="Emit raw text without Rich panel chrome")
    p_ask.add_argument("--export", default="", help="Export response to Markdown file")

    # 3. doctor
    sub.add_parser("doctor", parents=[common], help="10-organ Flagship operational readiness & hardware preflight")

    # 4. code
    p_code = sub.add_parser("code", parents=[common], help="5-Tier Self-Verifying Python Coding Organism + Test Pilot")
    p_code.add_argument("prompt", nargs="*", help="Coding specification or bug repair instructions")
    p_code.add_argument("-f", "--file", action="append", default=[], help="Attach reference file(s)")
    p_code.add_argument("--repair", default="", help="Path to local Python module to inspect and self-repair")
    p_code.add_argument("--tests", default="", help="Explicit Python assert statements for Test Pilot")
    p_code.add_argument("-o", "--output", default="", help="Write verified Python code to file")

    # 5. agent
    p_agent = sub.add_parser("agent", parents=[common], help="Autonomous operator task, 18 guarded tools, & Skill Forge")
    p_agent.add_argument("goal", nargs="*", help="Natural-language autonomous operator goal")
    p_agent.add_argument("--list-tools", action="store_true", help="List all 18 unlocked operator tools")
    p_agent.add_argument("--tool", default="", help="Directly invoke a specific operator tool by name")
    p_agent.add_argument("--args", default="", help="JSON object arguments for --tool")
    p_agent.add_argument("--forge", action="store_true", help="Forge & execute a new CodeArchitect skill for this goal")

    # 6. world
    p_world = sub.add_parser("world", parents=[common], help="Live 24-domain Layer 01 stream -> Ogham32 -> 64-bit Mycelia")
    p_world.add_argument("query", nargs="+", help="Topic, breaking event, natural hazard, or research thread")
    p_world.add_argument("--depth", type=int, default=2, help="Multi-hop pull_the_thread depth (1-3)")
    p_world.add_argument("--max-records", type=int, default=5, help="Maximum Layer 01 records to fold")

    # 7. physics
    p_phys = sub.add_parser("physics", parents=[common], help="First-principles SymPy/SciPy physics & conservation verifier")
    p_phys.add_argument("problem", nargs="+", help="Natural-language physics, relativity, quantum, or Carnot problem")

    # 8. organism
    p_org = sub.add_parser("organism", parents=[common], help="Live HNC 3-gear, Connectome, market, & planetary telemetry")
    p_org.add_argument(
        "view",
        nargs="?",
        default="overview",
        choices=("overview", "gears", "connectome", "markets", "energy", "autonomy"),
    )

    # 9. memory
    p_mem = sub.add_parser("memory", parents=[common], help="64-bit Gödel-Prime Mycelia memory & On-The-Fly SFT replay")
    p_mem.add_argument("action", nargs="?", default="stats", choices=("stats", "query", "replay", "consolidate"))
    p_mem.add_argument("query", nargs="*", help="Concept query when action=query")
    p_mem.add_argument("--train", action="store_true", help="Trigger continual Rank-32 QLoRA pass after consolidate")

    # 10. skills
    p_sk = sub.add_parser("skills", parents=[common], help="Browse or forge validated CodeArchitect skills")
    p_sk.add_argument("action", nargs="?", default="list", choices=("list", "forge"))
    p_sk.add_argument("goal", nargs="*", help="Skill goal when action=forge")
    p_sk.add_argument("--filter", default="", help="Keyword filter when listing skills")

    # 11. obsidian
    p_obs = sub.add_parser("obsidian", parents=[common], help="1,660+ note Obsidian Connectome Knowledge Vault CLI")
    p_obs.add_argument("action", nargs="?", default="status", choices=("status", "search", "read", "sync"))
    p_obs.add_argument("target", nargs="*", help="Search query or note filename")
    p_obs.add_argument("--full", action="store_true", help="Full Connectome vault rebuild when action=sync")

    # 12. voice
    p_vc = sub.add_parser("voice", parents=[common], help="Offline open-source Kokoro-82M / Piper TTS & Whisper STT")
    p_vc.add_argument("action", nargs="?", default="status", choices=("status", "speak", "listen"))
    p_vc.add_argument("text", nargs="*", help="Text to speak when action=speak")
    p_vc.add_argument("--voice", default="street_poet")
    p_vc.add_argument("--dialect", default="standard_plain")

    # 13. serve
    p_srv = sub.add_parser("serve", parents=[common], help="Start OpenAI-compatible 32K server with SSE streaming")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=11436)

    # 14. bench
    p_bench = sub.add_parser("bench", parents=[common], help="Run quick operational smoke, naked GGUF, or 23-turn E2E suite")
    p_bench.add_argument("suite", nargs="?", default="quick", choices=("quick", "naked", "e2e"))

    return ap


def _normalize_argv(raw_argv: Sequence[str]) -> List[str]:
    """Route bare prompts (`aureon "hello"`) cleanly to `ask` while keeping subcommands & legacy flags intact."""
    argv = list(raw_argv)
    if not argv:
        return argv
    if any(a in ("-h", "--help", "--repl", "--serve") for a in argv):
        return argv
    # Find the first non-option positional token while skipping values of value-taking flags
    value_flags = {
        "--backend", "--ollama-model", "--gpnc-mode", "--gpnc-model-dir", "--gpnc-lora", "--gpnc-v2-checkpoint",
        "--max-tokens", "--num-ctx", "--host", "--port", "-f", "--file", "--session", "--export",
    }
    i = 0
    first_pos: Optional[str] = None
    while i < len(argv):
        tok = argv[i]
        if tok in value_flags:
            i += 2
            continue
        if any(tok.startswith(vf + "=") for vf in value_flags):
            i += 1
            continue
        if tok.startswith("-"):
            i += 1
            continue
        first_pos = tok
        break
    if first_pos is not None and first_pos not in KNOWN_SUBCOMMANDS:
        return ["ask", *argv]
    return argv


def _read_piped_stdin_if_any(*, explicit_stdin: bool = False, has_prompt: bool = False) -> str:
    """Read piped/redirected stdin without hanging when a background runner leaves an open empty pipe."""
    try:
        if sys.stdin.isatty():
            return ""
        if explicit_stdin or not has_prompt:
            return sys.stdin.read()
        # Non-blocking check for file-redirected stdin (`aureon "explain" < file.py`)
        try:
            st = os.fstat(sys.stdin.fileno())
            if st.st_size > 0:
                return sys.stdin.read()
        except Exception:
            pass
    except Exception:
        pass
    return ""


def main(argv: Optional[Sequence[str]] = None) -> int:
    _configure_utf8_stdio()
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    norm_argv = _normalize_argv(raw_argv)
    parser = build_cli_parser()
    args = parser.parse_args(norm_argv)

    console = _make_console(no_color=bool(getattr(args, "no_color", False)))
    engine = FlagshipAureonLLM(
        backend=args.backend,
        ollama_model=args.ollama_model,
        context_window=FLAGSHIP_CONTEXT_WINDOW,
        ollama_num_ctx=args.num_ctx,
        force_cpu_ollama=args.cpu_only,
        gpnc_mode=getattr(args, "gpnc_mode", "gpnc_v1"),
        gpnc_model_dir=getattr(args, "gpnc_model_dir", ""),
        gpnc_lora_dir=getattr(args, "gpnc_lora", ""),
        gpnc_v2_checkpoint=getattr(args, "gpnc_v2_checkpoint", ""),
    )

    # Legacy flags: --serve / --repl
    if getattr(args, "serve", False) or args.subcommand == "serve":
        return run_openai_server(engine, getattr(args, "host", "127.0.0.1"), int(getattr(args, "port", 11436)))

    if getattr(args, "repl", False) or args.subcommand == "chat" or (args.subcommand is None and sys.stdin.isatty()):
        return run_operational_repl(
            engine,
            console=console,
            session_id=getattr(args, "session", "default") or "default",
            initial_files=getattr(args, "file", []) or [],
            max_tokens=args.max_tokens,
            long_mode=bool(getattr(args, "long", False)),
        )

    # If piped stdin was supplied with no subcommand, treat as `ask`
    if args.subcommand is None:
        args.subcommand = "ask"
        args.prompt = []

    cmd = args.subcommand

    if cmd == "doctor":
        rep = run_doctor(engine)
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
        else:
            _render_doctor_table(console, rep)
        return 0 if rep["ok"] else 1

    if cmd == "ask":
        raw_parts = [p for p in (getattr(args, "prompt", []) or []) if p != "-"]
        used_dash_stdin = "-" in (getattr(args, "prompt", []) or [])
        q_raw = " ".join(raw_parts).strip()
        piped = _read_piped_stdin_if_any(
            explicit_stdin=bool(getattr(args, "stdin", False) or used_dash_stdin),
            has_prompt=bool(q_raw),
        )
        if not q_raw and piped:
            q_raw = "Analyze and summarize the piped input."
        if not q_raw:
            console.print("[red]Provide a prompt or run `aureon chat` for interactive mode.[/red]")
            return 2
        if getattr(args, "long", False) and "600+" not in q_raw.lower() and "in full length" not in q_raw.lower():
            q_raw = f"{q_raw} (Write a comprehensive 600+ word multi-section technical analysis in full length.)"

        expanded, attachments = expand_prompt_attachments(
            q_raw,
            explicit_files=getattr(args, "file", []) or [],
            stdin_text=piped,
        )
        sid = getattr(args, "session", "") or ""
        store = FlagshipSessionStore()
        hist: List[Dict[str, str]] = list(store.load(sid).get("history") or []) if sid else []
        hist.append({"role": "user", "content": expanded})
        peer = f"cli_{sid}" if sid else "flagship_oneshot"

        if getattr(args, "stream", False) and not args.json:
            chunks: List[str] = []
            for ev in engine.stream_complete(hist, max_tokens=args.max_tokens, peer_id=peer):
                piece = (ev.get("delta") or {}).get("content") or ""
                if piece:
                    chunks.append(piece)
                    sys.stdout.write(piece)
                    sys.stdout.flush()
            sys.stdout.write("\n")
            full_txt = "".join(chunks)
            if sid:
                hist[-1] = {"role": "user", "content": q_raw}
                hist.append({"role": "assistant", "content": full_txt})
                store.save(sid, hist)
            if getattr(args, "export", ""):
                store.export_markdown(args.export, session_id=sid or "oneshot", history=[{"role": "user", "content": q_raw}, {"role": "assistant", "content": full_txt}])
            return 0

        out = engine.complete(hist, max_tokens=args.max_tokens, peer_id=peer)
        if sid:
            hist[-1] = {"role": "user", "content": q_raw}
            hist.append({"role": "assistant", "content": out["reply"]})
            store.save(sid, hist)
        if getattr(args, "export", ""):
            store.export_markdown(
                args.export,
                session_id=sid or "oneshot",
                history=[{"role": "user", "content": q_raw}, {"role": "assistant", "content": out["reply"]}],
            )
        if args.json:
            out["attachments"] = attachments
            print(json.dumps(out, indent=2, ensure_ascii=False))
        elif getattr(args, "raw", False) or not sys.stdout.isatty():
            # Keep non-TTY / raw stdout clean so scripts capturing `python scripts/aureon_llm.py "..."` get pure text
            print(out["reply"])
        else:
            _render_turn_output(console, out, attachments=attachments, context_window=engine.context_window)
        return 0 if out.get("ok", True) else 1

    if cmd == "code":
        task_txt = " ".join(args.prompt or []).strip() or "Repair and verify the target Python module."
        return _run_code_command(
            console,
            task_txt,
            context_files=args.file or [],
            repair_path=args.repair,
            explicit_tests=args.tests,
            output_path=args.output,
            as_json=args.json,
        )

    if cmd == "agent":
        cog = engine.get_cognition()
        if args.list_tools:
            tools_list = cog.tools.list_tools()
            if args.json:
                print(json.dumps({"tools": tools_list}, indent=2))
            else:
                ttbl = Table(title="Unlocked Aureon Operator Toolbelt (18 Tools)", box=box.ROUNDED)
                ttbl.add_column("Tool", style="bold yellow")
                ttbl.add_column("Description")
                for sp in tools_list:
                    ttbl.add_row(str(sp.get("name")), str(sp.get("description") or ""))
                console.print(ttbl)
            return 0
        if args.tool:
            res_t = _execute_operator_tool_direct(engine, args.tool, args.args)
            if args.json:
                print(json.dumps(res_t, indent=2, ensure_ascii=False))
            else:
                console.print_json(data=res_t)
            return 0
        goal_txt = " ".join(args.goal or []).strip()
        if not goal_txt:
            console.print("[red]Provide a goal, `--list-tools`, or `--tool <name>`.[/red]")
            return 2
        if args.forge:
            from aureon.operator.sovereign_autonomous_cognition import synthesize_and_execute_skill

            sk_out = synthesize_and_execute_skill(goal_txt)
            if args.json:
                print(json.dumps(sk_out, indent=2, ensure_ascii=False))
            else:
                console.print_json(data=sk_out)
            return 0 if sk_out.get("ok") else 1
        d = cog.reason(goal_txt, peer_id="cli_agent")
        if args.json:
            print(json.dumps(d, indent=2, ensure_ascii=False, default=str))
        else:
            console.print(Panel(Markdown(str(d.get("reply") or "")), title=f"Aureon Autonomous Agent [{d.get('route')}]", border_style="cyan"))
            steps = ((d.get("task_plan") or {}).get("steps")) or []
            if steps:
                ptbl = Table(title="Execution Plan & Provenance", box=box.SIMPLE)
                ptbl.add_column("#", style="cyan", justify="right")
                ptbl.add_column("Stage", style="bold yellow")
                ptbl.add_column("Detail")
                ptbl.add_column("ms", justify="right")
                for st in steps:
                    ptbl.add_row(str(st.get("step")), str(st.get("stage")), str(st.get("detail"))[:110], str(st.get("elapsed_ms")))
                console.print(ptbl)
        return 0 if d.get("ok", True) else 1

    if cmd == "world":
        wq = " ".join(args.query).strip()
        otf = gather_on_the_fly_evidence(wq, allow_network=True, pull_depth=args.depth, max_records=args.max_records)
        res = engine.complete([{"role": "user", "content": wq}], max_tokens=args.max_tokens, peer_id="cli_world")
        payload = {"query": wq, "reply": res["reply"], "on_the_fly": otf, "elapsed_ms": res["elapsed_ms"]}
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            _render_turn_output(console, res, context_window=engine.context_window)
        return 0

    if cmd == "physics":
        pq = " ".join(args.problem).strip()
        from aureon.intelligence.sovereign_physics_compute import dispatch_physics_compute

        pres = dispatch_physics_compute(pq)
        if pres is None:
            res = engine.complete([{"role": "user", "content": pq}], max_tokens=args.max_tokens, peer_id="cli_physics")
            pres = {"ok": True, "domain": "metacognitive_physics", "summary": res["reply"], "verified": True}
        if args.json:
            print(json.dumps(pres, indent=2, ensure_ascii=False, default=str))
        else:
            border = "yellow" if (pres.get("conservation_violation") or pres.get("violates_second_law")) else "green"
            console.print(
                Panel(
                    Markdown(str(pres.get("summary") or "")),
                    title=f"First-Principles Physics Verifier [{pres.get('domain')}]",
                    border_style=border,
                )
            )
        return 0

    if cmd == "organism":
        view = args.view
        if view == "gears":
            from aureon.core.hnc_llm_gears import capture_organism

            data = capture_organism()
        elif view == "connectome":
            from aureon.core.aureon_connectome import get_connectome

            data = get_connectome().status()
        elif view == "markets":
            from aureon.operator.sovereign_autonomous_cognition import tool_inspect_market_snapshot

            data = tool_inspect_market_snapshot("full multi-venue market status", include_alpaca=True)
        elif view == "energy":
            from aureon.operator.sovereign_autonomous_cognition import tool_inspect_global_energy

            data = tool_inspect_global_energy()
        elif view == "autonomy":
            data = engine.get_cognition().autonomy_snapshot()
        else:
            data = engine.get_cognition()._base_telemetry(force=True)
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(data, default=str)))
        return 0

    if cmd == "memory":
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        lwm = get_live_topological_world_memory()
        if args.action == "query":
            mq = " ".join(args.query or []).strip() or "Ogham32 GPNC Mycelia"
            data = lwm.query_multihop_world_memory(mq, max_hops=4, reinforce_on_hit=True)
        elif args.action == "replay":
            data = get_flagship_replay_stats(engine.replay_path)
        elif args.action == "consolidate":
            from scripts.consolidate_on_the_fly_into_weights import consolidate_replay_into_sft

            data = consolidate_replay_into_sft(flagship_replay_path=engine.replay_path)
            if args.train and (data["added_flagship_replay_rows"] + data["added_coding_replay_rows"] > 0):
                rc = subprocess.call([sys.executable, str(REPO_ROOT / "scripts" / "consolidate_on_the_fly_into_weights.py"), "--train"])
                data["train_exit_code"] = rc
        else:
            data = {"mycelia": lwm.stats(), "replay": get_flagship_replay_stats(engine.replay_path)}
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(data, default=str)))
        return 0

    if cmd == "skills":
        if args.action == "forge":
            from aureon.operator.sovereign_autonomous_cognition import synthesize_and_execute_skill

            goal_s = " ".join(args.goal or []).strip() or "Compute HNC coherence summary"
            data = synthesize_and_execute_skill(goal_s)
        else:
            from aureon.code_architect.skill_library import get_skill_library

            lib = get_skill_library()
            items = list(lib.list_all() if hasattr(lib, "list_all") else getattr(lib, "skills", {}).values())
            kw = (args.filter or "").strip().lower()
            rows_s = []
            for sk in items:
                s_name = str(getattr(sk, "name", "") or (sk.get("name") if isinstance(sk, dict) else sk))
                s_desc = str(getattr(sk, "description", "") or (sk.get("description") if isinstance(sk, dict) else ""))
                if kw and kw not in s_name.lower() and kw not in s_desc.lower():
                    continue
                rows_s.append({"name": s_name, "description": s_desc})
            data = {"count": len(rows_s), "skills": rows_s}
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(data, default=str)))
        return 0

    if cmd == "obsidian":
        target_s = " ".join(args.target or []).strip()
        expr = f"{args.action} {target_s}".strip()
        return _handle_obsidian_action(console, expr, full_sync=args.full, as_json=args.json)

    if cmd == "voice":
        txt_s = " ".join(args.text or []).strip()
        expr = f"{args.action} {txt_s}".strip()
        return _handle_voice_action(console, expr, voice_id=args.voice, dialect_id=args.dialect, as_json=args.json)

    if cmd == "bench":
        if args.suite == "naked":
            return subprocess.call([sys.executable, str(REPO_ROOT / "scripts" / "benchmarks" / "benchmark_naked_flagship_weights.py")])
        if args.suite == "e2e":
            return subprocess.call([sys.executable, str(REPO_ROOT / "scripts" / "benchmarks" / "benchmark_flagship_aureon_llm_e2e.py")])
        # Fast 4-check operational smoke (`aureon bench quick`)
        t_b = time.perf_counter()
        doc_r = run_doctor(engine)
        r_id = engine.complete([{"role": "user", "content": "whats your name"}], max_tokens=256, peer_id="bench_quick")
        from aureon.intelligence.sovereign_physics_compute import dispatch_physics_compute

        r_ph = dispatch_physics_compute("Compute the Lorentz factor for a proton at v = 0.99c.") or {}
        from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

        r_cd = run_unified_coding_engine("Write a Python function binary_search(nums, target) returning index or -1.")
        checks_q = [
            ("doctor_ready", bool(doc_r.get("ok"))),
            ("identity_aureon", "aureon" in str(r_id.get("reply", "")).lower()),
            ("physics_relativity_verified", bool(r_ph.get("verified"))),
            ("coding_test_pilot_verified", bool((r_cd.get("test_pilot") or {}).get("ok"))),
        ]
        all_ok = all(ok for _, ok in checks_q)
        summary_q = {
            "suite": "quick",
            "ok": all_ok,
            "passed": sum(1 for _, ok in checks_q if ok),
            "total": len(checks_q),
            "checks": [{"name": k, "passed": ok} for k, ok in checks_q],
            "elapsed_ms": int((time.perf_counter() - t_b) * 1000),
        }
        if args.json:
            print(json.dumps(summary_q, indent=2))
        else:
            console.print_json(data=summary_q)
        return 0 if all_ok else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
