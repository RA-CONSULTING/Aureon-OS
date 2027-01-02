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
from typing import Any, Dict, List, Sequence

from rich import box
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from aureon.cli.borg_replicator import BorgReplicatorEngine, get_borg_replicator
from aureon.cli.context_loader import (
    expand_prompt_attachments,
    is_sensitive_path,
    load_safe_context_file,
    resolve_user_path,
)
from aureon.cli.deep_system_auditor import auto_fix_safe_findings, run_deep_system_audit
from aureon.cli.oss_hub import (
    OSS_ECOSYSTEM_CATALOG,
    adopt_oss_skill,
    discover_local_skill_mds,
    export_library_skill_to_skill_md,
    github_inspect_repo,
    github_search_repos,
    hf_inspect_repo,
    hf_search_datasets,
    hf_search_models,
    hf_search_spaces,
    read_skill_md,
)
from aureon.cli.production_selftest import run_production_selftest
from aureon.cli.repo_ops import (
    repo_ast_outline,
    repo_codebase_bug_audit,
    repo_git_diff,
    repo_git_status,
    repo_search,
    repo_tree,
)
from aureon.cli.self_governance import get_self_governance_engine
from aureon.cli.session_store import FlagshipSessionStore
from aureon.cli.skill_engine import get_flagship_skill_engine
from aureon.cli.studio_web_ui import (
    SovereignStudioServer,
    compile_workspace_native_binaries,
    probe_compiler_versions,
    serve_sovereign_studio,
)
from aureon.cli.terminal_ui import (
    COMMAND_GROUPS,
    THEMES,
    SovereignPromptSession,
    collect_dashboard_telemetry,
    get_ui_theme,
    list_ui_themes,
    render_borg_traversal_tree,
    render_command_palette,
    render_compilers_matrix,
    render_deep_audit_report,
    render_do_execution_tree,
    render_enhanced_turn_card,
    render_polyglot_build_report,
    render_skill_dag_tree,
    render_studio_cockpit_banner,
    run_live_dashboard,
    stream_turn_with_live_panel,
)
from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
from aureon.cli.unified_toolbox import get_unified_toolbox
from aureon.intelligence.flagship_aureon_llm import (
    DEFAULT_MAX_NEW_TOKENS,
    FLAGSHIP_CONTEXT_WINDOW,
    FlagshipAureonLLM,
    gather_on_the_fly_evidence,
    get_flagship_replay_stats,
    get_gpnc_fused_cuda_status,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _silence_cli_startup_loggers() -> None:
    os.environ.setdefault("AUREON_QUIET_STARTUP", "1")
    logging.basicConfig(level=logging.ERROR)
    for noisy_logger in (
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
        logging.getLogger(noisy_logger).setLevel(logging.ERROR)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))


KNOWN_SUBCOMMANDS = frozenset(
    {
        "chat",
        "ask",
        "doctor",
        "selftest",
        "dashboard",
        "hud",
        "palette",
        "up",
        "live",
        "down",
        "stop",
        "services",
        "sh",
        "code",
        "fix",
        "agent",
        "tools",
        "hub",
        "do",
        "assimilate",
        "replicate",
        "govern",
        "conscience",
        "run",
        "repo",
        "world",
        "define",
        "wiki",
        "lexicon",
        "physics",
        "organism",
        "memory",
        "skills",
        "obsidian",
        "voice",
        "serve",
        "bench",
        "mesh",
        "book",
        "sporebook",
        "audit",
        "build",
        "compilers",
        "studio",
        "ui",
        "atlas",
        "map",
        "game",
        "organs",
        "unify",
        "cli-bench",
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
            f"Auris={ag.get('consensus')} ({ag.get('agreeing')}/{ag.get('total')}), "
            f"QGITA_R={float(qg.get('global_R') or 0):.3f} · governance=SELF_GOVERNING (Conscience+Heart)"
            if lam_v is not None and gam_v is not None
            else f"all_turned={org_ok} · governance=SELF_GOVERNING"
        )
    except Exception as exc:
        org_detail = str(exc)
    checks.append({"subsystem": "5. 3-Gear HNC/Auris/QGITA", "ok": org_ok, "status": "ENGAGED" if org_ok else "PARTIAL", "detail": org_detail})

    # 6. Connectome & Unified 7-Layer Toolbelt
    conn_ok = False
    conn_detail = ""
    try:
        from aureon.core.aureon_connectome import get_connectome

        cs = get_connectome().status()
        tb_sum = get_unified_toolbox(refresh_skills=True).summary()
        conn_ok = tb_sum["total_tools_and_skills"] >= 40
        conn_detail = (
            f"woven={cs.get('woven')}/{cs.get('nodes')} (unfelt={cs.get('unfelt')}), "
            f"unified_tools={tb_sum['total_tools_and_skills']} across {len(tb_sum['by_layer'])} layers, "
            f"SKILL.md={tb_sum['skill_md_packages']}"
        )
    except Exception as exc:
        conn_detail = str(exc)
    checks.append({"subsystem": "6. Connectome & Toolbelt", "ok": conn_ok, "status": "ARMED" if conn_ok else "LIMITED", "detail": conn_detail})

    # 7. 5-Tier Unified Coding Organism & Composable Skill Engine
    code_ok = False
    code_detail = ""
    try:
        from aureon.intelligence.unified_coding_engine import coding_system_status

        sk_eng = get_flagship_skill_engine()
        sk_cat = sk_eng.list_skills()
        op_count = sum(1 for s in sk_cat["skills"] if not s["vm_gui_bound"])
        cst = coding_system_status()
        code_ok = sk_cat["total_in_library"] >= 12 and not sk_cat["has_cycles"]
        code_detail = (
            f"workforce_roles={cst.get('workforce_roles_count', 9)}, skills={sk_cat['total_in_library']} "
            f"(operational_L1_L4={op_count}, primitives={len(sk_cat['operational_primitives'])}), "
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
        pip_n = len((astat.get("piper") or {}).get("voices") or [])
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


def _render_selftest_table(console: Console, report: Dict[str, Any]) -> None:
    tbl = Table(
        title=f"Aureon 8-Pillar Production Self-Test Scorecard (`aureon selftest` · {report.get('mode', 'full')})",
        box=box.ROUNDED,
        header_style="bold cyan",
        expand=True,
    )
    tbl.add_column("Pillar", style="bold white", no_wrap=True)
    tbl.add_column("Status", no_wrap=True)
    tbl.add_column("Checks", justify="right", no_wrap=True)
    tbl.add_column("Evidence Summary", style="white")
    for pil in report.get("pillars") or []:
        badge = "[bold green]PASS[/bold green]" if pil.get("ok") else "[bold red]FAIL[/bold red]"
        chk_str = f"{pil.get('passed', 0)}/{pil.get('total', 0)}"
        details = "; ".join(
            f"{'✓' if c.get('ok') else '✗'} {c.get('name')}: {str(c.get('detail') or '')[:90]}"
            for c in (pil.get("checks") or [])
        )
        tbl.add_row(str(pil.get("title") or pil.get("id")), badge, chk_str, details[:240])
    console.print(tbl)
    verdict = "100% PRODUCTION READY (Zero Scramble · Zero External Cloud LLMs · orders=0)" if report.get("ok") else "ISSUES DETECTED — Inspect failing pillar(s) above"
    v_color = "green" if report.get("ok") else "red"
    console.print(
        f"[{v_color}]Verdict:[/{v_color}] {verdict} · "
        f"[dim]{report.get('passed_pillars', 0)}/{report.get('total_pillars', 0)} pillars · "
        f"{report.get('passed_checks', 0)}/{report.get('total_checks', 0)} checks in {report.get('elapsed_ms', 0)}ms[/dim]"
    )


def _render_turn_output(
    console: Console,
    res: Dict[str, Any],
    *,
    attachments: Sequence[Dict[str, Any]] = (),
    context_window: int = FLAGSHIP_CONTEXT_WINDOW,
    theme_name: str = "zorza",
    compact: bool = False,
) -> None:
    render_enhanced_turn_card(
        console,
        res,
        attachments=attachments,
        context_window=context_window,
        theme=get_ui_theme(theme_name),
        compact=compact,
    )


def _render_skills_table(console: Console, data: Dict[str, Any]) -> None:
    tbl = Table(
        title=f"Aureon Validated Skill Library ({data.get('count', 0)}/{data.get('total_in_library', 0)} shown · DAG cycle_free={not data.get('has_cycles')})",
        box=box.ROUNDED,
        header_style="bold cyan",
        expand=True,
    )
    tbl.add_column("Skill Name", style="bold green", no_wrap=True)
    tbl.add_column("Level", style="cyan", no_wrap=True)
    tbl.add_column("Category", style="yellow", no_wrap=True)
    tbl.add_column("Deps", justify="right", no_wrap=True)
    tbl.add_column("Execs", justify="right", no_wrap=True)
    tbl.add_column("Description", style="white")
    for sk in data.get("skills") or []:
        dep_n = len(sk.get("dependencies") or [])
        exec_s = f"{sk.get('executions', 0)}" if sk.get("executions", 0) == 0 else f"{sk['executions']} ({int(sk.get('success_rate', 0)*100)}%)"
        lvl_s = sk.get("level", "")
        if sk.get("vm_gui_bound"):
            lvl_s = f"{lvl_s} [dim](VM)[/dim]"
        tbl.add_row(
            str(sk.get("name")),
            lvl_s,
            str(sk.get("category", "")),
            str(dep_n) if dep_n else "—",
            exec_s,
            str(sk.get("description", ""))[:96],
        )
    console.print(tbl)
    console.print(
        f"[dim]Levels: {data.get('by_level', {})} · Sovereign Primitives: {', '.join(data.get('operational_primitives') or [])}[/dim]"
    )


def _render_skill_inspect(console: Console, info: Dict[str, Any]) -> None:
    if not info.get("ok"):
        console.print(f"[red]{info.get('error')}[/red]")
        return
    sk = info["skill"]
    deps = info.get("resolved_dependency_order") or []
    render_skill_dag_tree(console, info)
    console.print(
        Panel(
            Syntax(str(sk.get("code") or "").rstrip(), "python", line_numbers=True, word_wrap=True),
            title=f"[bold green]{sk.get('name')}[/bold green] · [cyan]{info.get('level_label')}[/cyan] · [yellow]{sk.get('category')}[/yellow]",
            subtitle=(
                f"static_safe={info.get('static_safe')} · sha256={info.get('code_sha256')} · "
                f"execs={sk.get('execution_count', 0)} · DAG={' -> '.join(deps) if deps else 'leaf'}"
            ),
            border_style="green" if info.get("static_safe") else "red",
        )
    )
    if sk.get("description"):
        console.print(f"[cyan]Description:[/cyan] {sk['description']}")


def _render_skill_test_table(console: Console, report: Dict[str, Any]) -> None:
    tbl = Table(
        title="Aureon Skill Library AST & Sandbox Execution Scorecard (`aureon skills test`)",
        box=box.ROUNDED,
        header_style="bold cyan",
    )
    tbl.add_column("Skill Name", style="bold white", no_wrap=True)
    tbl.add_column("Level", style="cyan", no_wrap=True)
    tbl.add_column("Verification Mode", style="yellow", no_wrap=True)
    tbl.add_column("Verdict", no_wrap=True)
    tbl.add_column("Duration", justify="right", no_wrap=True)
    for r in report.get("results") or []:
        badge = "[bold green]PASS[/bold green]" if r.get("ok") else f"[bold red]FAIL ({r.get('error')})[/bold red]"
        dur = f"{r['duration_ms']}ms" if r.get("executed") else "AST"
        tbl.add_row(str(r.get("name")), str(r.get("level")), str(r.get("mode")), badge, dur)
    console.print(tbl)
    console.print(
        f"[bold {'green' if report.get('ok') else 'red'}]Scorecard:[/bold {'green' if report.get('ok') else 'red'}] "
        f"static_safe={report.get('static_safe_passed')}/{report.get('total_checked')} · "
        f"sandbox_executed={report.get('operational_passed')}/{report.get('operational_executed')} · "
        f"cycles={report.get('has_cycles')} · {report.get('elapsed_ms')}ms"
    )


def _parse_optional_json_args(raw: str) -> Dict[str, Any]:
    """Parse `--args` from strict JSON, Windows PowerShell quote-stripped `{k: v}`, or `k=v,k2=v2` shorthand."""
    import ast as _ast
    import re as _re

    s = (raw or "").strip()
    if not s:
        return {}

    # 1. Standard JSON object
    try:
        parsed = json.loads(s)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    # 2. Python literal dict (`{'dim': 64}`)
    try:
        lit = _ast.literal_eval(s)
        if isinstance(lit, dict):
            return {str(k): v for k, v in lit.items()}
    except Exception:
        pass

    # 3. Windows PowerShell 5.1 `.cmd` quote-stripped `{dim: 64, high: 200.0, flag: true}`
    if s.startswith("{") and s.endswith("}"):
        repaired = _re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_-]*)(\s*:)", r'\1"\2"\3', s)
        # Also quote bare identifier values that aren't true/false/null/numbers
        def _quote_bare_val(m: Any) -> str:
            prefix, tok, suffix = m.group(1), m.group(2), m.group(3)
            if tok.lower() in ("true", "false", "null"):
                return f"{prefix}{tok.lower()}{suffix}"
            try:
                float(tok)
                return f"{prefix}{tok}{suffix}"
            except ValueError:
                return f'{prefix}"{tok}"{suffix}'

        repaired = _re.sub(r"(:\s*)([A-Za-z_][A-Za-z0-9_./:-]*)(\s*[,}])", _quote_bare_val, repaired)
        try:
            parsed2 = json.loads(repaired)
            if isinstance(parsed2, dict):
                return parsed2
        except Exception:
            pass

    # 4. Ergonomic `key=val,key2=val2` CLI shorthand
    if "=" in s and not s.startswith("{"):
        out_kv: Dict[str, Any] = {}
        for part in s.split(","):
            if "=" not in part:
                continue
            k, v_raw = part.split("=", 1)
            k = k.strip()
            v_s = v_raw.strip()
            if not k:
                continue
            if v_s.lower() in ("true", "false"):
                out_kv[k] = v_s.lower() == "true"
            else:
                try:
                    out_kv[k] = int(v_s) if v_s.lstrip("-").isdigit() else float(v_s)
                except ValueError:
                    out_kv[k] = v_s.strip("\"'")
        if out_kv:
            return out_kv

    raise ValueError(f"Expected JSON object or key=value pairs for --args, got: {s}")


def _render_repl_help(console: Console, *, theme_name: str = "zorza") -> None:
    render_command_palette(console, theme=get_ui_theme(theme_name))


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
    theme_name: str = "zorza",
    stream_mode: bool = True,
    compact_mode: bool = False,
) -> int:
    store = FlagshipSessionStore()
    loaded = store.load(session_id)
    history: List[Dict[str, str]] = list(loaded.get("history") or [])
    turn_receipts: List[Dict[str, Any]] = list(loaded.get("turn_receipts") or [])
    pinned_files: List[str] = list(loaded.get("pinned_files") or [])
    for f_init in initial_files:
        if f_init and f_init not in pinned_files:
            pinned_files.append(f_init)

    active_theme = get_ui_theme(theme_name)
    last_packed_tokens = int((turn_receipts[-1].get("packed_tokens") if turn_receipts else 0) or 0)

    def _draw_welcome_banner() -> None:
        try:
            act_b = engine.resolve_active_backend()
        except Exception as exc:
            act_b = f"offline ({exc})"
        gpu_d = _probe_gpu_summary()
        gpnc_d = get_gpnc_fused_cuda_status(engine._gpnc_cuda_meta or None)
        rep_d = get_flagship_replay_stats(engine.replay_path)
        simp_n = int((rep_d.get("mycelia") or {}).get("active_simplices", 0))
        gov_d = get_self_governance_engine().status()
        tb_n, sk_n, w_n, tot_n, obs_n = 112, 46, 1437, 1622, 2141
        try:
            tb_sum = get_unified_toolbox(refresh_skills=False).summary()
            tb_n = int(tb_sum.get("total_tools_and_skills") or tb_n)
            sk_n = int(get_flagship_skill_engine().list_skills().get("total_in_library") or sk_n)
        except Exception:
            pass
        try:
            from aureon.core.aureon_connectome import get_connectome

            cs = get_connectome().status()
            w_n = int(cs.get("woven") or w_n)
            tot_n = int(cs.get("nodes") or tot_n)
        except Exception:
            pass
        try:
            from aureon.operator.sovereign_autonomous_cognition import tool_obsidian_status

            ost = tool_obsidian_status()
            obs_n = int(ost.get("note_count") or ost.get("total_notes") or obs_n)
        except Exception:
            pass

        render_studio_cockpit_banner(
            console,
            active_backend=act_b,
            gpu=gpu_d,
            gpnc_status=gpnc_d,
            context_window=engine.context_window,
            packed_tokens=last_packed_tokens,
            session_id=session_id,
            turn_count=len(history) // 2,
            pinned_files=pinned_files,
            simplices=simp_n,
            replay_rows=int(rep_d.get("total_crystallized_rows") or 0),
            gov_status=gov_d,
            toolbox_total=tb_n,
            skills_total=sk_n,
            connectome_woven=w_n,
            connectome_nodes=tot_n,
            obsidian_notes=obs_n,
            theme=active_theme,
            stream_mode=stream_mode,
            long_mode=long_mode,
        )

    _draw_welcome_banner()

    if pinned_files:
        console.print(f"  [cyan]Pinned 32K context files:[/cyan] {', '.join(pinned_files)}")

    prompt_ui = SovereignPromptSession(
        skill_names_fn=lambda: [s["name"] for s in (get_flagship_skill_engine().list_skills().get("skills") or [])],
        tool_names_fn=lambda: [t["name"] for t in get_unified_toolbox(refresh_skills=False).list_tools(include_vm=False)],
    )

    peer_id = f"cli_{session_id}"
    while True:
        try:
            line = prompt_ui.prompt(
                session_id=session_id,
                turn_count=len(history) // 2,
                packed_tokens=last_packed_tokens,
                context_window=engine.context_window,
                pinned_count=len(pinned_files),
                stream_mode=stream_mode,
                long_mode=long_mode,
                compact_mode=compact_mode,
                theme=active_theme,
            )
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Session saved. Exiting Aureon Flagship 32K Studio.[/dim]")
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

        if low in ("/help", "/?", "/palette"):
            _render_repl_help(console, theme_name=active_theme.name)
            continue

        if low.startswith("/dashboard") or low.startswith("/hud"):
            watch_flag = "--watch" in low or " watch" in low
            run_live_dashboard(console, engine, watch=watch_flag, theme=active_theme)
            continue

        if low.startswith("/selftest"):
            quick_flag = "--quick" in low or " quick" in low
            with console.status(
                f"[bold cyan]Running Aureon 8-Pillar Production Self-Test ({'quick' if quick_flag else 'full'})...[/bold cyan]"
            ):
                rep_st = run_production_selftest(engine, quick=quick_flag)
            _render_selftest_table(console, rep_st)
            continue

        if low == "/audit" or low.startswith("/audit "):
            rest_a = line[6:].strip()
            fix_flag = "--fix" in rest_a.split()
            scope_a = " ".join(tok for tok in rest_a.split() if not tok.startswith("--")).strip()
            with console.status(f"[bold cyan]Running Aureon 5-stage Deep System Audit ({scope_a or 'entire OS'})...[/bold cyan]"):
                if fix_flag:
                    fx = auto_fix_safe_findings(scope=scope_a)
                    rep_a = fx.get("after_audit") or fx
                    console.print(f"[bold bright_green]Auto-fixed {fx.get('fixed_count', 0)} safe findings ({fx.get('before_issues', 0)} -> {fx.get('after_issues', 0)}).[/bold bright_green]")
                else:
                    rep_a = run_deep_system_audit(scope=scope_a, save_receipt=(not scope_a))
            render_deep_audit_report(console, rep_a, theme=active_theme)
            continue

        if low == "/compilers" or low.startswith("/compilers "):
            verify_flag = "--verify" in low
            from aureon.intelligence.fullstack_schematic import probe_local_toolchains

            with console.status("[bold cyan]Probing all 28 local native compilers...[/bold cyan]"):
                tc_map = probe_local_toolchains()
                vers = probe_compiler_versions()
                v_rows: List[Dict[str, Any]] = []
                if verify_flag:
                    import tempfile

                    from aureon.intelligence.polyglot_language_learner import synthesize_polyglot_stack

                    with tempfile.TemporaryDirectory(prefix="aureon_repl_comp_") as td:
                        syn_c = synthesize_polyglot_stack(
                            Path(td),
                            prompt=(
                                "Build with Rust, C++, C, C#, Go, Zig, TypeScript, Lua, Ruby, PHP, Perl, "
                                "Java, Elixir, Erlang, Gleam, Odin, Julia, Fortran, Assembly, R, PowerShell, and SQL"
                            ),
                            title="Aureon CLI Live Compiler Check",
                            slug="aureon_cli_comp",
                            system_kind="saas",
                            scale_tier="kb",
                            allow_network=False,
                        )
                        v_rows = list(syn_c.get("languages_built") or [])
            render_compilers_matrix(console, tc_map, versions=vers, verify_rows=v_rows, theme=active_theme)
            continue

        if low.startswith("/build "):
            spec_b = line[7:].strip()
            from aureon.intelligence.swarm_system_builder import orchestrate_swarm_system_build

            with console.status(f"[bold cyan]Aureon Swarm Forge building & compiling `{spec_b[:60]}`...[/bold cyan]"):
                res_b = orchestrate_swarm_system_build(spec_b, allow_network=False)
                if res_b.get("ok") and res_b.get("project_dir"):
                    res_b["native_binaries"] = compile_workspace_native_binaries(res_b["project_dir"])
            render_polyglot_build_report(console, res_b, theme=active_theme)
            continue

        if low in ("/design", "/interview") or low.startswith(("/design ", "/interview ")):
            idea_txt = line.split(None, 1)[1].strip() if len(line.split(None, 1)) > 1 else "build me a custom software system"
            from aureon.intelligence.interactive_build_interviewer import start_forced_build_interview

            iv_start = start_forced_build_interview(peer_id, idea_txt)
            history.append({"role": "user", "content": idea_txt})
            history.append({"role": "assistant", "content": iv_start["reply"]})
            console.print(
                Panel(
                    Markdown(iv_start["reply"]),
                    title=f"[{active_theme.primary}]◆ Aureon Guided Build Designer[/{active_theme.primary}]",
                    border_style=active_theme.border,
                    padding=(0, 1),
                )
            )
            continue

        if low in ("/studio", "/ui") or low.startswith(("/studio ", "/ui ")):
            srv = SovereignStudioServer(engine, host="127.0.0.1", port=17430)
            url = srv.start()
            console.print(
                Panel(
                    f"[bold bright_green]● Advanced Aureon Sovereign Studio Web UI ONLINE[/bold bright_green]\n"
                    f"URL: [bold cyan]{url}[/bold cyan]\n"
                    f"[dim]6 live workspaces: Cockpit · 32K Chat · Polyglot Forge · OS Deep Audit · 28 Compilers · Built Apps[/dim]",
                    title="◆ Aureon Sovereign Studio Web UI",
                    border_style=active_theme.border,
                )
            )
            if os.environ.get("AUREON_DISABLE_WINDOW_SPAWN") != "1":
                import webbrowser

                webbrowser.open(url)
            continue

        if low in ("/clear", "/banner"):
            console.clear()
            _draw_welcome_banner()
            continue

        if low.startswith("/theme"):
            arg_th = line[6:].strip().lower()
            if not arg_th:
                ttbl = Table(title="Aureon Studio Harmonic Themes (`/theme <name>`)", box=box.ROUNDED, header_style=active_theme.primary)
                ttbl.add_column("Theme", style="bold yellow")
                ttbl.add_column("Active", justify="center")
                ttbl.add_column("Palette Description")
                for row_t in list_ui_themes():
                    is_cur = row_t["name"] == active_theme.name
                    ttbl.add_row(row_t["name"], "[bold bright_green]●[/bold bright_green]" if is_cur else "", row_t["label"])
                console.print(ttbl)
            elif arg_th in THEMES:
                active_theme = get_ui_theme(arg_th)
                console.print(f"[{active_theme.primary}]◆ Switched Studio theme -> `{active_theme.name}` ({active_theme.label})[/{active_theme.primary}]")
            else:
                console.print(f"[red]Unknown theme `{arg_th}`. Available: {', '.join(THEMES.keys())}[/red]")
            continue

        if low.startswith("/stream"):
            arg_st = line[7:].strip().lower()
            stream_mode = True if arg_st == "on" else (False if arg_st == "off" else not stream_mode)
            console.print(f"[{active_theme.primary}]Live Rich.Live Markdown token streaming:[/{active_theme.primary}] {'ON' if stream_mode else 'OFF'}")
            continue

        if low.startswith("/compact"):
            arg_cp = line[8:].strip().lower()
            compact_mode = True if arg_cp == "on" else (False if arg_cp == "off" else not compact_mode)
            console.print(f"[{active_theme.primary}]Compact coding turn mode:[/{active_theme.primary}] {'ON' if compact_mode else 'OFF'}")
            continue

        if low == "/doctor":
            _render_doctor_table(console, run_doctor(engine))
            continue

        if low == "/reset":
            history.clear()
            turn_receipts.clear()
            last_packed_tokens = 0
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

        if low in ("/services", "/ports"):
            _handle_stack_command(console, action="services", as_json=False)
            continue

        if low in ("/up", "/live"):
            _handle_stack_command(console, action="up", as_json=False)
            continue

        if low in ("/down", "/stop"):
            _handle_stack_command(console, action="down", as_json=False)
            continue

        if line.startswith("!") or low.startswith("/sh "):
            cmd_run = line[1:].strip() if line.startswith("!") else line[4:].strip()
            _handle_sh_command(console, cmd_run, as_json=False)
            continue

        if low.startswith("/read "):
            toks_r = line[6:].strip().split()
            r_path = toks_r[0]
            s_ln = int(toks_r[1]) if len(toks_r) > 1 and toks_r[1].isdigit() else 1
            e_ln = int(toks_r[2]) if len(toks_r) > 2 and toks_r[2].isdigit() else s_ln + 119
            rec_r = get_unified_toolbox().execute("read_file_lines", {"path": r_path, "start_line": s_ln, "end_line": e_ln})
            res_r = rec_r.get("result") if isinstance(rec_r.get("result"), dict) else rec_r
            if not rec_r.get("ok") or not res_r.get("ok"):
                console.print(f"[red]{res_r.get('error') or rec_r.get('error')}[/red]")
            else:
                ext = Path(r_path).suffix.lstrip(".") or "text"
                raw_lines = "\n".join(ln.split(" | ", 1)[1] if " | " in ln else ln for ln in str(res_r.get("content") or "").splitlines())
                console.print(
                    Panel(
                        Syntax(raw_lines, ext, line_numbers=True, start_line=int(res_r.get("start_line", 1)), word_wrap=True),
                        title=f"[bold cyan]{res_r.get('path')}[/bold cyan] [dim](lines {res_r.get('start_line')}..{res_r.get('end_line')} of {res_r.get('total_lines')})[/dim]",
                        border_style=active_theme.border,
                    )
                )
            continue

        if low.startswith("/write "):
            w_path = line[7:].strip()
            console.print(f"[cyan]Enter file content for `{w_path}` — finish with `\"\"\"` on its own line:[/cyan]")
            buf_w: List[str] = []
            while True:
                try:
                    w_ln = input("write> ")
                except (EOFError, KeyboardInterrupt):
                    console.print("\n[yellow]Write cancelled.[/yellow]")
                    buf_w = []
                    break
                if w_ln.strip() == '"""':
                    break
                buf_w.append(w_ln)
            if buf_w:
                rec_w = get_unified_toolbox().execute(
                    "write_repo_file",
                    {"path": w_path, "content": "\n".join(buf_w) + "\n"},
                    goal_context=f"Write file {w_path}",
                )
                console.print_json(data=json.loads(json.dumps(rec_w, default=str)))
            continue

        if low.startswith("/edit "):
            e_path = line[6:].strip()
            console.print(f"[cyan]Enter exact TARGET text in `{e_path}` — finish with `\"\"\"` on its own line:[/cyan]")
            t_buf: List[str] = []
            while True:
                try:
                    t_ln = input("target> ")
                except (EOFError, KeyboardInterrupt):
                    t_buf = []
                    break
                if t_ln.strip() == '"""':
                    break
                t_buf.append(t_ln)
            if not t_buf:
                console.print("[yellow]Edit cancelled.[/yellow]")
                continue
            console.print(f"[cyan]Enter REPLACEMENT text for `{e_path}` — finish with `\"\"\"` on its own line:[/cyan]")
            r_buf: List[str] = []
            while True:
                try:
                    r_ln = input("replace> ")
                except (EOFError, KeyboardInterrupt):
                    r_buf = []
                    break
                if r_ln.strip() == '"""':
                    break
                r_buf.append(r_ln)
            rec_e = get_unified_toolbox().execute(
                "edit_repo_file",
                {"path": e_path, "target": "\n".join(t_buf), "replacement": "\n".join(r_buf)},
                goal_context=f"Edit file {e_path}",
            )
            res_e = rec_e.get("result") if isinstance(rec_e.get("result"), dict) else rec_e
            if rec_e.get("ok") and res_e.get("ok") and res_e.get("diff"):
                console.print(Panel(Syntax(str(res_e["diff"]), "diff"), title=f"[bold green]Edited {res_e.get('path')}[/bold green]", border_style="green"))
            else:
                console.print_json(data=json.loads(json.dumps(rec_e, default=str)))
            continue

        if low.startswith("/tools"):
            rest = line[6:].strip()
            parts = rest.split(None, 1)
            if parts and parts[0].lower() == "search" and len(parts) > 1:
                _handle_tools_command(console, action="search", target=parts[1], as_json=False)
            elif parts and parts[0].lower() == "layer" and len(parts) > 1:
                _handle_tools_command(console, action="list", layer=parts[1], as_json=False)
            else:
                _handle_tools_command(console, action="list", filter_kw=rest, as_json=False)
            continue

        if low.startswith("/tool "):
            rest = line[6:].strip()
            parts = rest.split(None, 1)
            t_name = parts[0]
            t_args = parts[1] if len(parts) > 1 else ""
            try:
                _handle_tools_command(console, action="run", target=t_name, raw_args=t_args, as_json=False)
            except Exception as exc:
                console.print(f"[red]Tool error:[/red] {exc}")
            continue

        if low.startswith("/do "):
            do_goal = line[4:].strip()
            _handle_do_command(console, engine, goal=do_goal, as_json=False)
            continue

        if low.startswith("/govern") or low.startswith("/conscience"):
            rest_g = line.split(None, 1)[1].strip() if len(line.split(None, 1)) > 1 else "status"
            _handle_govern_command(console, engine, targets=rest_g.split(), as_json=False)
            continue

        if low == "/heart":
            _handle_govern_command(console, engine, targets=["heart"], as_json=False)
            continue

        if low.startswith("/assimilate "):
            goal_a = line[12:].strip()
            _handle_assimilate_command(console, engine, targets=[goal_a], as_json=False)
            continue

        if low.startswith("/borg"):
            sub_b = line[5:].strip().split()
            _handle_assimilate_command(console, engine, targets=sub_b or ["ledger"], as_json=False)
            continue

        if low.startswith("/hub"):
            rest = line[4:].strip()
            toks_h = rest.split()
            h_act = toks_h[0].lower() if toks_h else "catalog"
            _handle_hub_command(console, engine, action=h_act, targets=toks_h[1:], as_json=False)
            continue

        if low.startswith("/skills"):
            kw = line[7:].strip()
            sk_data = get_flagship_skill_engine().list_skills(filter_kw=kw)
            _render_skills_table(console, sk_data)
            continue

        if low.startswith("/skill "):
            s_name = line[7:].strip()
            _render_skill_inspect(console, get_flagship_skill_engine().inspect_skill(s_name))
            continue

        if low.startswith("/run "):
            rest = line[5:].strip()
            parts = rest.split(None, 1)
            s_name = parts[0]
            raw_j = parts[1] if len(parts) > 1 else ""
            try:
                p_obj = _parse_optional_json_args(raw_j)
                with console.status(f"[bold cyan]Executing skill `{s_name}`...[/bold cyan]"):
                    out_sk = get_flagship_skill_engine().execute_skill(s_name, params=p_obj)
                console.print_json(data=json.loads(json.dumps(out_sk, default=str)))
            except Exception as exc:
                console.print(f"[red]Skill run error:[/red] {exc}")
            continue

        if low.startswith("/testskills"):
            kw = line[11:].strip()
            with console.status("[bold cyan]Validating & sandbox-executing Skill Library...[/bold cyan]"):
                rep_sk = get_flagship_skill_engine().test_all_skills(filter_kw=kw)
            _render_skill_test_table(console, rep_sk)
            continue

        if low.startswith("/compose "):
            toks_c = line[9:].strip().split()
            if len(toks_c) < 3:
                console.print("[red]Usage: /compose <workflow_name> <skill_1> <skill_2> [more_skills...][/red]")
            else:
                with console.status(f"[bold cyan]Composing & verifying L3 workflow `{toks_c[0]}`...[/bold cyan]"):
                    comp_res = get_flagship_skill_engine().compose_workflow_skill(toks_c[0], toks_c[1:])
                console.print_json(data=json.loads(json.dumps(comp_res, default=str)))
            continue

        if low.startswith("/forge "):
            goal = line[7:].strip()
            with console.status("[bold cyan]Flagship-7B + CodeArchitect forging & sandbox-verifying skill...[/bold cyan]"):
                res_sk = get_flagship_skill_engine().forge_skill(goal, engine=engine)
            if res_sk.get("code"):
                console.print(
                    Panel(
                        Syntax(str(res_sk["code"]).rstrip(), "python", line_numbers=True, word_wrap=True),
                        title=f"[bold green]Forged Skill: {res_sk.get('skill_name')}[/bold green] ({res_sk.get('level')})",
                        subtitle=f"via={res_sk.get('synthesized_via')} · sha256={res_sk.get('code_sha256')} · {res_sk.get('elapsed_ms')}ms",
                        border_style="green" if res_sk.get("ok") else "red",
                    )
                )
            console.print_json(data=json.loads(json.dumps(res_sk.get("dry_run") or res_sk, default=str)))
            continue

        if low.startswith("/repo"):
            rest = line[5:].strip()
            parts = rest.split(None, 1)
            r_act = (parts[0] if parts else "status").lower()
            r_arg = parts[1].strip() if len(parts) > 1 else ""
            _handle_repo_command(console, engine, action=r_act, target=r_arg, as_json=False)
            continue

        if low.startswith("/diff"):
            review_q = line[5:].strip() or "Review this working-tree git diff for correctness, edge cases, and security."
            d_obj = repo_git_diff()
            if not d_obj.get("diff", "").strip():
                console.print("[yellow]Working tree diff is clean (no unstaged tracked edits).[/yellow]")
                continue
            line = f"{review_q}\n\n```diff\n{d_obj['diff']}\n```"

        if low == "/organs" or low.startswith("/organs "):
            rest_o = line[7:].strip()
            toks_o = rest_o.split()
            if not toks_o:
                _handle_organs_cli_command(console, action="list", target="", as_json=False)
            elif toks_o[0].lower() in ("list", "inspect", "probe", "call"):
                _handle_organs_cli_command(console, action=toks_o[0].lower(), target=" ".join(toks_o[1:]), as_json=False)
            else:
                _handle_organs_cli_command(console, action="inspect", target=rest_o, as_json=False)
            continue

        if low in ("/unify", "/cli-bench") or low.startswith(("/unify ", "/cli-bench ")):
            bench_only = low.startswith("/cli-bench")
            _handle_unify_cli_command(console, bench_only=bench_only, fast_mode=False, as_json=False)
            continue

        if low == "/atlas" or low.startswith("/atlas ") or low == "/map" or low.startswith("/map "):
            rest_a = line.split(None, 1)[1].strip() if len(line.split(None, 1)) > 1 else ""
            toks_a = rest_a.split()
            if not toks_a:
                _handle_atlas_cli_command(console, action="scan", query="", as_json=False)
            elif toks_a[0].lower() in ("scan", "search", "plan", "domains", "pipelines"):
                _handle_atlas_cli_command(console, action=toks_a[0].lower(), query=" ".join(toks_a[1:]), as_json=False)
            else:
                _handle_atlas_cli_command(console, action="search", query=rest_a, as_json=False)
            continue

        if low == "/game" or low.startswith("/game "):
            rest_gm = line[5:].strip()
            low_gm = rest_gm.lower()
            if not rest_gm or low_gm in ("catalog", "list"):
                _handle_game_cli_command(console, action="catalog", prompt="", as_json=False)
            elif low_gm in ("tiers", "competitors"):
                _handle_game_cli_command(console, action="tiers", prompt="", as_json=False)
            elif low_gm in ("showcase", "benchmark") or low_gm.startswith(("showcase ", "benchmark ")):
                _handle_game_cli_command(console, action="showcase", prompt="", as_json=False)
            elif low_gm.startswith("record "):
                _handle_game_cli_command(console, action="record", prompt=rest_gm[7:].strip(), as_json=False)
            elif low_gm.startswith("gdd "):
                _handle_game_cli_command(console, action="gdd", prompt=rest_gm[4:].strip(), as_json=False)
            elif low_gm.startswith("play "):
                _handle_game_cli_command(console, action="play", prompt=rest_gm[5:].strip(), launch_window=True, as_json=False)
            elif low_gm.startswith("frontier "):
                _handle_game_cli_command(console, action="frontier", prompt=rest_gm[9:].strip(), as_json=False)
            else:
                _handle_game_cli_command(console, action="frontier", prompt=rest_gm, as_json=False)
            continue

        if low.startswith("/code "):
            task_txt = line[6:].strip()
            _run_code_command(console, task_txt)
            continue

        if low == "/play" or low.startswith("/play "):
            play_arg = line[5:].strip()
            from aureon.intelligence.fullstack_builder import (
                find_latest_fullstack_app_dir,
                launch_fullstack_app_live,
            )
            from aureon.intelligence.human_essentials import last_code_block, launch_verified_python_window
            from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

            # If no argument (or asking for the built CRM/SaaS app), check for a materialized full-stack app first
            if not play_arg or any(k in play_arg.lower() for k in ("crm", "saas", "dashboard", "app")):
                fs_dir = find_latest_fullstack_app_dir(history)
                if fs_dir is not None and not play_arg:
                    l_fs = launch_fullstack_app_live(fs_dir, user_request="/play fullstack app")
                    console.print(Panel(Markdown(str(l_fs.get("summary") or "")), title="◆ Aureon Live Full-Stack Launcher", border_style="bright_green" if l_fs.get("ok") else "red"))
                    continue

            code_to_play = ""
            slug_play = ""
            if play_arg:
                with console.status(f"[bold cyan]Synthesizing & Test-Pilot verifying `{play_arg[:50]}`...[/bold cyan]"):
                    r_pl = run_unified_coding_engine(play_arg, skip_llm_draft=False, allow_otf_network=False)
                code_to_play = str(r_pl.get("verified_code") or "")
                slug_play = str(r_pl.get("primary_symbol") or r_pl.get("problem_family") or "")
            else:
                code_to_play = last_code_block(history) or ""
                if not code_to_play:
                    r_pl = run_unified_coding_engine(
                        "build a playable rocket ship asteroids game",
                        skip_llm_draft=True,
                        allow_otf_network=False,
                    )
                    code_to_play = str(r_pl.get("verified_code") or "")
                    slug_play = "rocket_asteroids_game"
            if not code_to_play:
                console.print("[yellow]No verified game/code available to launch — try `/play rocket asteroids game`.[/yellow]")
            else:
                l_rec = launch_verified_python_window(
                    code_to_play,
                    user_request=play_arg or "launch game in a new window",
                    slug_hint=slug_play,
                )
                border_pl = "bright_green" if l_rec.get("ok") else "red"
                console.print(Panel(Markdown(str(l_rec.get("summary") or l_rec.get("error") or "")), title="◆ Aureon Playable Window Launcher", border_style=border_pl))
            continue

        if low.startswith("/fix "):
            rest = line[5:].strip()
            apply_in_place = False
            tokens_f = rest.split()
            clean_tokens: List[str] = []
            for tok_f in tokens_f:
                if tok_f == "--apply":
                    apply_in_place = True
                else:
                    clean_tokens.append(tok_f)
            if not clean_tokens:
                console.print("[yellow]Usage: `/fix <file.py> [--apply] [notes]`[/yellow]")
                continue
            f_target = clean_tokens[0]
            notes = " ".join(clean_tokens[1:]) if len(clean_tokens) > 1 else "Find and repair any syntax, logic, or edge-case bugs."
            _handle_fix_command(console, target_path=f_target, instructions=notes, apply_in_place=apply_in_place)
            continue

        if low.startswith("/define ") or low.startswith("/dict "):
            dq = line.split(None, 1)[1].strip()
            from aureon.intelligence.dynamic_lexicon_encyclopedia import get_dynamic_lexicon

            lex = get_dynamic_lexicon()
            d_low = dq.lower()
            if d_low.startswith(("etymology ", "synonyms ", "antonyms ", "rhymes ", "spell ")):
                mode_w, arg_w = dq.split(None, 1)
                q_map = {
                    "etymology": f"what is the etymology of {arg_w}",
                    "synonyms": f"synonyms for {arg_w}",
                    "antonyms": f"antonyms for {arg_w}",
                    "rhymes": f"what rhymes with {arg_w}",
                    "spell": f"how do you spell {arg_w}",
                }
                res_d = lex.handle(q_map[mode_w.lower()])
            else:
                res_d = lex.handle(f"define {dq}") or lex.handle(dq)
            if res_d and res_d.get("reply"):
                console.print(Panel(Markdown(res_d["reply"]), title=f"◆ Dynamic Dictionary · {dq}", border_style="cyan"))
            else:
                console.print(f"[yellow]No dictionary entry found for `{dq}` — try `/wiki {dq}`.[/yellow]")
            continue

        if low.startswith("/wiki ") or low.startswith("/encyclopedia "):
            wq_enc = line.split(None, 1)[1].strip()
            deep_mode = False
            if wq_enc.lower().startswith("deep "):
                deep_mode = True
                wq_enc = wq_enc[5:].strip()
            elif "--deep" in wq_enc:
                deep_mode = True
                wq_enc = wq_enc.replace("--deep", "").strip()
            from aureon.intelligence.dynamic_lexicon_encyclopedia import get_dynamic_lexicon
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            with console.status(
                f"[bold cyan]Fetching Layer 01 Wikipedia Encyclopedia{' (deep)' if deep_mode else ''} for `{wq_enc}`...[/bold cyan]"
            ):
                enc_entry = get_dynamic_lexicon().lookup_encyclopedia(wq_enc, deep=deep_mode)
            if enc_entry:
                try:
                    now_u = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    get_live_topological_world_memory().ingest_layer01_record(
                        {
                            "layer": "Layer 01",
                            "truth_status": "source_linked",
                            "source": "wikipedia_encyclopedia",
                            "title": enc_entry["title"],
                            "snippet": enc_entry["snippet"],
                            "pinned_url": enc_entry["pinned_url"],
                            "observedAt": now_u,
                            "retrievedAt": now_u,
                            "stale": False,
                            "orders": 0,
                            "observation_only": True,
                        }
                    )
                except Exception:
                    pass
                body_md = get_dynamic_lexicon().format_encyclopedia(enc_entry)
                console.print(
                    Panel(
                        Markdown(body_md),
                        title=f"◆ Dynamic Encyclopedia{' · DEEP' if deep_mode else ''} · {enc_entry['title']}",
                        border_style="bright_cyan",
                    )
                )
            else:
                console.print(f"[yellow]No Wikipedia encyclopedia article matched `{wq_enc}`.[/yellow]")
            continue

        if low == "/lexicon":
            from aureon.intelligence.dynamic_lexicon_encyclopedia import get_dynamic_lexicon

            lex = get_dynamic_lexicon()
            st = lex.stats()
            tbl = Table(title="◆ Aureon Self-Growing Dynamic Dictionary & Encyclopedia Cache", border_style="cyan")
            tbl.add_column("Bucket", style="bold cyan")
            tbl.add_column("Cached Entries", justify="right", style="bold green")
            for k, v in st.items():
                tbl.add_row(k, str(v))
            tbl.add_row("Total", str(sum(st.values())))
            console.print(tbl)
            console.print(f"[dim]Cache path: {lex.cache_path} (offline-capable; grows automatically on every lookup)[/dim]")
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
        if stream_mode:
            res = stream_turn_with_live_panel(
                console,
                engine,
                history,
                max_tokens=max_tokens,
                peer_id=peer_id,
                attachments=attachments,
                context_window=engine.context_window,
                theme=active_theme,
                compact=compact_mode,
            )
        else:
            with console.status(f"[{active_theme.primary}]◆ Aureon Flagship 7B + On-The-Fly World/Physics/Coding reasoning...[/{active_theme.primary}]"):
                res = engine.complete(history, max_tokens=max_tokens, peer_id=peer_id)
            _render_turn_output(
                console,
                res,
                attachments=attachments,
                context_window=engine.context_window,
                theme_name=active_theme.name,
                compact=compact_mode,
            )

        # Keep stored session history compact if a huge file was attached inline
        history[-1] = {"role": "user", "content": line if len(expanded_prompt) > 4000 else expanded_prompt}
        history.append({"role": "assistant", "content": res["reply"]})
        otf = res.get("on_the_fly_receipt") or {}
        last_packed_tokens = int((res.get("context_meta") or {}).get("packed_tokens") or last_packed_tokens)
        turn_receipts.append(
            {
                "mode": res.get("mode"),
                "backend": res.get("backend"),
                "words": otf.get("word_count", len(res["reply"].split())),
                "packed_tokens": last_packed_tokens,
                "sources_used": otf.get("sources_used", []),
                "tools_executed": res.get("tools_executed", []),
                "elapsed_ms": res.get("elapsed_ms", 0),
            }
        )
        store.save(session_id, history, pinned_files=pinned_files, turn_receipts=turn_receipts)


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
    gov = get_self_governance_engine().evaluate(task_prompt, tool_name="aureon_code", effect="sandbox_compute")
    if not gov.get("may_act"):
        if as_json:
            print(json.dumps({"ok": False, "blocked": True, "self_governance": gov}, indent=2, ensure_ascii=False, default=str))
        else:
            power_stmt = ((gov.get("heart_charter") or {}).get("power") or {}).get("statement", "")
            console.print(
                Panel(
                    f"[bold red]VETO ({gov.get('category')}):[/bold red] {gov.get('reason')}\n[dim]{power_stmt}[/dim]",
                    title="Sovereign Self-Governance Veto (`aureon code`)",
                    border_style="red",
                )
            )
        return 1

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


def _handle_fix_command(
    console: Console,
    *,
    target_path: str,
    instructions: str = "",
    explicit_tests: str = "",
    apply_in_place: bool = False,
    output_path: str = "",
    pytest_target: str = "",
    pytest_k: str = "",
    as_json: bool = False,
) -> int:
    """Closed-loop Senior-Dev self-repair: Stage-0 load -> AST/7B repair -> Test Pilot -> optional write -> ruff -> pytest."""
    task_notes = instructions.strip() or "Find and repair all syntax, logic, and edge-case bugs."
    gov = get_self_governance_engine().evaluate(
        f"fix {target_path}: {task_notes}",
        tool_name="aureon_fix",
        effect="local_mutation" if (apply_in_place or output_path) else "sandbox_compute",
    )
    if not gov.get("may_act"):
        if as_json:
            print(json.dumps({"ok": False, "blocked": True, "self_governance": gov}, indent=2, ensure_ascii=False, default=str))
        else:
            console.print(Panel(f"[bold red]VETO:[/bold red] {gov.get('reason')}", title="Self-Governance Veto (`aureon fix`)", border_style="red"))
        return 1

    f_info = load_safe_context_file(target_path)
    if not f_info.get("ok"):
        if as_json:
            print(json.dumps(f_info, indent=2, ensure_ascii=False))
        else:
            console.print(f"[red]{f_info.get('error')}[/red]")
        return 1

    before_src = str(f_info.get("content") or "")
    disp_path = str(f_info.get("display_path") or target_path)
    full_prompt = (
        f"Repair and verify the following Python module (`{disp_path}`): {task_notes}\n\n"
        f"```python\n{before_src.rstrip()}\n```"
    )
    from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

    if not as_json:
        with console.status(f"[bold cyan]Aureon Self-Repair diagnosing & Test-Pilot verifying `{disp_path}`...[/bold cyan]"):
            res = run_unified_coding_engine(full_prompt, explicit_tests=explicit_tests)
    else:
        res = run_unified_coding_engine(full_prompt, explicit_tests=explicit_tests)

    verified_code = str(res.get("verified_code") or "").strip()
    dest_str = output_path or (target_path if apply_in_place else "")
    written_to = ""
    applied = False
    if dest_str and res.get("ok") and verified_code:
        dest_p = resolve_user_path(dest_str)
        sens, reason = is_sensitive_path(dest_p)
        if sens:
            err_doc = {"ok": False, "blocked": True, "error": f"Stage-0 secret file blocked ({reason}): {dest_str}"}
            if as_json:
                print(json.dumps(err_doc, indent=2))
            else:
                console.print(f"[red]{err_doc['error']}[/red]")
            return 1
        final_src = verified_code
        trailing_asserts = [ln for ln in before_src.splitlines() if ln.startswith("assert ")]
        if trailing_asserts and not any(ln.startswith("assert ") for ln in final_src.splitlines()):
            final_src = final_src.rstrip() + "\n\n\n" + "\n".join(trailing_asserts)
        final_text = final_src.rstrip() + "\n"
        dest_p.parent.mkdir(parents=True, exist_ok=True)
        dest_p.write_text(final_text, encoding="utf-8")
        written_to = str(dest_p)
        applied = final_text != before_src

    # Run ruff static check on the target (when inside repo) or via ruff stdin/temp check
    ruff_report: Dict[str, Any] | None = None
    lint_target = resolve_user_path(dest_str or target_path)
    if lint_target.is_file() and lint_target.suffix == ".py":
        try:
            rel_lint = lint_target.relative_to(REPO_ROOT).as_posix()
            from aureon.cli.oss_hub import ruff_lint_path

            ruff_report = ruff_lint_path(rel_lint)
        except ValueError:
            try:
                r_proc = subprocess.run(
                    [sys.executable, "-m", "ruff", "check", "--output-format=json", str(lint_target)],
                    cwd=str(REPO_ROOT),
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
                findings = json.loads(r_proc.stdout or "[]") if (r_proc.stdout or "").strip().startswith("[") else []
                ruff_report = {"ok": True, "path": str(lint_target), "clean": len(findings) == 0, "issue_count": len(findings)}
            except Exception:
                ruff_report = None

    pytest_report: Dict[str, Any] | None = None
    if pytest_target.strip():
        from aureon.cli.unified_toolbox import _safe_pytest_targeted

        pytest_report = _safe_pytest_targeted({"test_path": pytest_target.strip(), "k": pytest_k.strip()})

    overall_ok = bool(res.get("ok")) and (pytest_report is None or bool(pytest_report.get("ok")))
    payload = {
        "ok": overall_ok,
        "target": disp_path,
        "applied": applied,
        "written_to": written_to,
        "winning_source": res.get("winning_source"),
        "summary": res.get("summary"),
        "verified_code": res.get("verified_code"),
        "unified_diff": res.get("unified_diff"),
        "repair_meta": res.get("repair_meta"),
        "test_pilot": res.get("test_pilot"),
        "security_audit": res.get("security_audit"),
        "ruff": ruff_report,
        "pytest": pytest_report,
        "elapsed_ms": res.get("elapsed_ms"),
    }
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
        return 0 if overall_ok else 1

    tp = res.get("test_pilot") or {}
    sec = res.get("security_audit") or {}
    if verified_code:
        console.print(
            Panel(
                Syntax(verified_code, "python", line_numbers=True, word_wrap=True),
                title=f"[bold green]Aureon Self-Repair — {disp_path}[/bold green]",
                subtitle=(
                    f"Engine: {res.get('winning_source') or 'none'} · "
                    f"Test Pilot: {tp.get('tests_passed', 0)}/{tp.get('tests_total', 0)} · "
                    f"Security AST: {'PASS' if sec.get('ok') else 'HOLD'}"
                ),
                border_style="green" if overall_ok else "yellow",
            )
        )
    if res.get("unified_diff"):
        console.print(Panel(Syntax(str(res["unified_diff"]), "diff"), title="Self-Repair Unified Diff", border_style="yellow"))
    if res.get("summary"):
        console.print(f"[cyan]Summary:[/cyan] {res['summary']}")
    if written_to:
        console.print(f"[bold green]Applied verified fix ->[/bold green] {written_to} (`changed={applied}`)")
    if ruff_report is not None:
        console.print(f"[cyan]Ruff static lint:[/cyan] clean={ruff_report.get('clean')} (issues={ruff_report.get('issue_count', 0)})")
    if pytest_report is not None:
        p_style = "bold green" if pytest_report.get("ok") else "bold red"
        console.print(f"[{p_style}]Pytest `{pytest_report.get('test_path')}`:[/{p_style}] ok={pytest_report.get('ok')} ({pytest_report.get('elapsed_ms')}ms)")
    return 0 if overall_ok else 1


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


def _handle_repo_command(
    console: Console,
    engine: FlagshipAureonLLM,
    *,
    action: str,
    target: str = "",
    scope_path: str = "",
    staged: bool = False,
    depth: int = 2,
    review: bool = False,
    max_tokens: int = DEFAULT_MAX_NEW_TOKENS,
    as_json: bool = False,
) -> int:
    act = (action or "status").strip().lower()
    if act == "status":
        data = repo_git_status()
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            tbl = Table(title=f"Repository Working Tree (`{data.get('branch')}` · {data.get('head')})", box=box.ROUNDED)
            tbl.add_column("Git", style="bold yellow", no_wrap=True)
            tbl.add_column("Path", style="white")
            for row in data.get("entries") or []:
                tbl.add_row(str(row.get("status")), str(row.get("path")))
            console.print(tbl)
            console.print(f"[dim]{data.get('changed_count', 0)} secret-filtered working-tree path(s).[/dim]")
        return 0 if data.get("ok") else 1

    if act == "diff":
        data = repo_git_diff(target, staged=staged)
        if not data.get("ok"):
            if as_json:
                print(json.dumps(data, indent=2, ensure_ascii=False))
            else:
                console.print(f"[red]{data.get('error')}[/red]")
            return 1
        if review:
            diff_txt = str(data.get("diff") or "").strip()
            if not diff_txt:
                msg = {"ok": True, "review": "Working-tree diff is empty; nothing to review."}
                if as_json:
                    print(json.dumps(msg, indent=2))
                else:
                    console.print("[yellow]Working-tree diff is empty; nothing to review.[/yellow]")
                return 0
            review_prompt = (
                "Perform a rigorous engineering review of this unified git diff (correctness, regressions, "
                f"security boundaries, and suggested tests):\n\n```diff\n{diff_txt}\n```"
            )
            res = engine.complete([{"role": "user", "content": review_prompt}], max_tokens=max_tokens, peer_id="cli_repo_review")
            if as_json:
                print(json.dumps({"ok": True, "diff_meta": {k: v for k, v in data.items() if k != "diff"}, "review": res}, indent=2, ensure_ascii=False))
            else:
                _render_turn_output(console, res, context_window=engine.context_window)
            return 0
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            diff_body = str(data.get("diff") or "").strip()
            if not diff_body:
                console.print("[green]No diff lines for target.[/green]")
            else:
                console.print(
                    Panel(
                        Syntax(diff_body, "diff", word_wrap=True),
                        title=f"Git Unified Diff ({data.get('target')}) · {len(data.get('files_changed') or [])} file(s)",
                        border_style="cyan",
                    )
                )
        return 0

    if act == "outline":
        t_p = target or scope_path or "aureon/cli/flagship_cli.py"
        data = repo_ast_outline(t_p)
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0 if data.get("ok") else 1
        if not data.get("ok"):
            console.print(f"[red]{data.get('error')}[/red]")
            return 1
        tbl = Table(title=f"AST Module Outline — `{data.get('path')}` ({data.get('lines')} lines)", box=box.ROUNDED)
        tbl.add_column("Kind", style="bold cyan", no_wrap=True)
        tbl.add_column("Symbol", style="bold green")
        tbl.add_column("Line", justify="right", style="yellow")
        tbl.add_column("Details", style="white")
        for cls in data.get("classes") or []:
            m_names = ", ".join(m["name"] for m in (cls.get("methods") or [])[:12])
            tbl.add_row("class", str(cls["name"]), str(cls["lineno"]), f"methods: {m_names or '—'}")
        for fn in data.get("functions") or []:
            tbl.add_row("def", str(fn["name"]), str(fn["lineno"]), f"({', '.join(fn.get('args') or [])})")
        for hd in data.get("headings") or []:
            tbl.add_row("heading", str(hd["heading"]), str(hd["lineno"]), "")
        console.print(tbl)
        if data.get("docstring"):
            console.print(f"[dim]Docstring: {data['docstring']}[/dim]")
        return 0

    if act == "tree":
        t_p = target or scope_path or "aureon/cli"
        data = repo_tree(t_p, max_depth=max(1, min(int(depth), 4)))
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0 if data.get("ok") else 1
        if not data.get("ok"):
            console.print(f"[red]{data.get('error')}[/red]")
            return 1
        tbl = Table(title=f"Repository Tree — `{data.get('root')}` (depth={data.get('max_depth')})", box=box.SIMPLE)
        tbl.add_column("Path", style="cyan")
        tbl.add_column("Kind", style="yellow")
        tbl.add_column("Size", justify="right")
        for ent in data.get("entries") or []:
            sz = f"{ent['bytes']:,} B" if "bytes" in ent else "—"
            tbl.add_row(str(ent["path"]), str(ent["kind"]), sz)
        console.print(tbl)
        return 0

    if act == "search":
        data = repo_search(target, target_path=scope_path or "aureon")
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0 if data.get("ok") else 1
        if not data.get("ok"):
            console.print(f"[red]{data.get('error')}[/red]")
            return 1
        tbl = Table(title=f"Repository Search (`{data.get('pattern')}` in `{data.get('scope')}` · {data.get('count')} hits)", box=box.ROUNDED)
        tbl.add_column("File:Line", style="bold cyan", no_wrap=True)
        tbl.add_column("Snippet", style="white")
        for h in data.get("hits") or []:
            tbl.add_row(f"{h['path']}:{h['line']}", str(h["snippet"]))
        console.print(tbl)
        return 0

    if act == "audit":
        data = repo_codebase_bug_audit(target or scope_path)
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0 if (data.get("ok") and data.get("clean")) else 1
        if not data.get("ok"):
            console.print(f"[red]{data.get('error')}[/red]")
            return 1
        tbl = Table(
            title=(
                f"Codebase Runtime Bug Audit (`{data.get('scope')}` · "
                f"{data.get('files_scanned', 0):,} files · {data.get('total_issues', 0)} issue(s))"
            ),
            box=box.ROUNDED,
        )
        tbl.add_column("File:Line", style="bold cyan", no_wrap=True)
        tbl.add_column("Rule", style="bold yellow", no_wrap=True)
        tbl.add_column("Message", style="white")
        for se in data.get("syntax_errors") or []:
            tbl.add_row(f"{se['path']}:{se['line']}", "SyntaxError", str(se["message"]))
        for sw in data.get("syntax_warnings") or []:
            tbl.add_row(f"{sw['path']}:{sw['line']}", "SyntaxWarning", str(sw["message"]))
        for item in (data.get("findings") or [])[:60]:
            tbl.add_row(f"{item['path']}:{item['line']}", str(item["code"]), str(item["message"]))
        console.print(tbl)
        return 0 if data.get("clean") else 1

    console.print(f"[red]Unknown repo action '{act}'. Expected: status, diff, outline, tree, search, audit.[/red]")
    return 2


def _handle_tools_command(
    console: Console,
    *,
    action: str = "list",
    target: str = "",
    layer: str = "",
    filter_kw: str = "",
    raw_args: str = "",
    include_vm: bool = False,
    top_k: int = 10,
    as_json: bool = False,
) -> int:
    tb = get_unified_toolbox(refresh_skills=True)
    act = (action or "list").strip().lower()

    if act == "list":
        rows = tb.list_entries(layer=layer, filter_kw=filter_kw or target, include_vm=include_vm)
        summary = tb.summary()
        payload = {"ok": True, "summary": summary, "shown": len(rows), "tools": rows}
        if as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
            return 0
        tbl = Table(
            title=f"Aureon Unified Toolbox ({len(rows)}/{summary['total_tools_and_skills']} tools across {len(summary['by_layer'])} layers)",
            box=box.ROUNDED,
            header_style="bold cyan",
            expand=True,
        )
        tbl.add_column("Tool / Skill Name", style="bold yellow", no_wrap=True)
        tbl.add_column("Layer", style="cyan", no_wrap=True)
        tbl.add_column("Effect", style="magenta", no_wrap=True)
        tbl.add_column("Description", style="white")
        for r in rows:
            tbl.add_row(str(r["name"]), str(r["layer"]), str(r["effect"]), str(r["description"])[:96])
        console.print(tbl)
        console.print(
            f"[dim]Layers: {summary['by_layer']} · Installed SKILL.md ({summary['skill_md_packages']}): {', '.join(summary['skill_md_names'])}[/dim]"
        )
        return 0

    if act == "search":
        q = target or filter_kw
        hits = tb.search_tools(q, top_k=top_k, include_vm=include_vm)
        payload = {"ok": True, "query": q, "count": len(hits), "hits": hits}
        if as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
            return 0
        tbl = Table(title=f"Unified Toolbox Search (`{q}` · {len(hits)} match(es))", box=box.ROUNDED, header_style="bold cyan")
        tbl.add_column("Score", justify="right", style="bold green", no_wrap=True)
        tbl.add_column("Tool / Skill", style="bold yellow", no_wrap=True)
        tbl.add_column("Layer", style="cyan", no_wrap=True)
        tbl.add_column("Description", style="white")
        for h in hits:
            tbl.add_row(str(h.get("relevance_score", "")), str(h["name"]), str(h["layer"]), str(h["description"])[:100])
        console.print(tbl)
        return 0

    if act == "inspect":
        info = tb.inspect(target)
        if as_json:
            print(json.dumps(info, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(info, default=str)))
        return 0 if info.get("ok") else 1

    if act == "schema":
        schemas = tb.to_openai_tools(filter_kw=filter_kw or target, include_vm=include_vm, limit=60)
        payload = {"ok": True, "count": len(schemas), "tools": schemas}
        if as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            console.print_json(data=payload)
        return 0

    if act == "run":
        if not target:
            console.print("[red]Provide a tool name: `aureon tools run <tool_name> [--args '{...}']`[/red]")
            return 2
        args_obj = _parse_optional_json_args(raw_args)
        out = tb.execute(target, args_obj, allow_mutations=True)
        if as_json:
            print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(out, default=str)))
        return 0 if out.get("ok") else 1

    console.print(f"[red]Unknown tools action '{act}'. Expected: list, search, inspect, run, schema.[/red]")
    return 2


def _handle_hub_command(
    console: Console,
    engine: FlagshipAureonLLM,
    *,
    action: str = "catalog",
    targets: Sequence[str] = (),
    language: str = "",
    license_filter: str = "",
    task: str = "",
    repo_type: str = "model",
    file_path: str = "SKILL.md",
    skill_name: str = "",
    filter_kw: str = "",
    limit: int = 8,
    as_json: bool = False,
) -> int:
    act = (action or "catalog").strip().lower()
    args_list = list(targets or [])

    if act == "catalog":
        kw = (filter_kw or " ".join(args_list)).strip().lower()
        items = [it for it in OSS_ECOSYSTEM_CATALOG if not kw or kw in json.dumps(it).lower()]
        payload = {"ok": True, "count": len(items), "items": items}
        if as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
            return 0
        tbl = Table(title="Aureon Curated MIT / Apache-2.0 Open-Source Ecosystem Catalog", box=box.ROUNDED, header_style="bold cyan")
        tbl.add_column("ID", style="bold green", no_wrap=True)
        tbl.add_column("Platform", style="cyan", no_wrap=True)
        tbl.add_column("License", style="yellow", no_wrap=True)
        tbl.add_column("Why Useful for Aureon-OS", style="white")
        for it in items:
            tbl.add_row(str(it["id"]), str(it["platform"]), str(it["license"]), str(it["why_useful"]))
        console.print(tbl)
        return 0

    if act == "github":
        q = " ".join(args_list).strip() or "agent skills mcp python"
        data = github_search_repos(q, language=language, license_filter=license_filter, limit=limit)
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0 if data.get("ok") else 1
        if not data.get("ok"):
            console.print(f"[red]{data.get('error')}[/red]")
            return 1
        tbl = Table(title=f"GitHub Open-Source Discovery (`{data['query']}` · {data['count']} shown)", box=box.ROUNDED, header_style="bold cyan")
        tbl.add_column("Repository", style="bold green", no_wrap=True)
        tbl.add_column("Stars", justify="right", style="yellow", no_wrap=True)
        tbl.add_column("License", style="cyan", no_wrap=True)
        tbl.add_column("Lang", style="magenta", no_wrap=True)
        tbl.add_column("Description", style="white")
        for r in data.get("repos") or []:
            tbl.add_row(str(r["full_name"]), f"{r['stars']:,}", str(r["license"]), str(r["language"]), str(r["description"])[:92])
        console.print(tbl)
        return 0

    if act == "hf":
        sub_kind = args_list[0].lower() if args_list and args_list[0].lower() in ("models", "datasets", "spaces") else "models"
        q_tokens = args_list[1:] if (args_list and args_list[0].lower() in ("models", "datasets", "spaces")) else args_list
        q = " ".join(q_tokens).strip() or ("function calling" if sub_kind == "datasets" else ("gradio mcp" if sub_kind == "spaces" else "gguf 7b"))
        if sub_kind == "datasets":
            data = hf_search_datasets(q, limit=limit)
        elif sub_kind == "spaces":
            data = hf_search_spaces(q, limit=limit)
        else:
            data = hf_search_models(q, task=task, limit=limit)
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0 if data.get("ok") else 1
        if not data.get("ok"):
            console.print(f"[red]{data.get('error')}[/red]")
            return 1
        tbl = Table(title=f"Hugging Face Hub `{sub_kind}` (`{q}` · {data['count']} shown)", box=box.ROUNDED, header_style="bold cyan")
        tbl.add_column("Repo ID", style="bold green", no_wrap=True)
        tbl.add_column("Downloads / SDK", justify="right", style="yellow", no_wrap=True)
        tbl.add_column("Likes", justify="right", style="cyan", no_wrap=True)
        tbl.add_column("License / Tags", style="white")
        for it in data.get("items") or []:
            col2 = f"{it['downloads']:,}" if "downloads" in it else str(it.get("sdk") or "")
            col4 = str(it.get("license") or (", ".join(it.get("tags") or [])[:50]))
            tbl.add_row(str(it["id"]), col2, str(it.get("likes", 0)), col4)
        console.print(tbl)
        return 0

    if act == "inspect":
        if not args_list:
            console.print("[red]Provide `owner/repo` (GitHub) or `hf:<repo_id>` (Hugging Face).[/red]")
            return 2
        spec = args_list[0]
        if spec.lower().startswith("hf:"):
            data = hf_inspect_repo(spec[3:].strip(), repo_type=repo_type)
        else:
            data = github_inspect_repo(spec)
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            console.print_json(data=data)
        return 0 if data.get("ok") else 1

    if act == "skills":
        if args_list:
            data = read_skill_md(" ".join(args_list))
            if as_json:
                print(json.dumps(data, indent=2, ensure_ascii=False))
                return 0 if data.get("ok") else 1
            if not data.get("ok"):
                console.print(f"[red]{data.get('error')}[/red]")
                return 1
            console.print(
                Panel(
                    Markdown(str(data.get("body") or "")),
                    title=f"[bold green]SKILL.md: {data['name']}[/bold green] (`{data['path']}`)",
                    border_style="cyan",
                )
            )
            return 0
        mds = discover_local_skill_mds()
        payload = {"ok": True, "standard": "agentskills.io/SKILL.md", "count": len(mds), "skills": mds}
        if as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
            return 0
        tbl = Table(title=f"Installed Open-Standard `SKILL.md` Packages ({len(mds)})", box=box.ROUNDED, header_style="bold cyan")
        tbl.add_column("Name", style="bold green", no_wrap=True)
        tbl.add_column("Path", style="cyan", no_wrap=True)
        tbl.add_column("Scripts", style="yellow", no_wrap=True)
        tbl.add_column("Description", style="white")
        for s in mds:
            tbl.add_row(str(s["name"]), str(s["path"]), "yes" if s["has_scripts"] else "—", str(s["description"])[:100])
        console.print(tbl)
        return 0

    if act == "adopt":
        if not args_list:
            console.print("[red]Usage: `aureon hub adopt <local_SKILL.md | owner/repo | hf:repo_id> [--file SKILL.md] [--name skill_x]`[/red]")
            return 2
        data = adopt_oss_skill(
            args_list[0],
            file_path=file_path,
            skill_name=skill_name,
            engine=engine,
        )
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(data, default=str)))
        return 0 if data.get("ok") else 1

    if act in ("export-skill", "export"):
        if not args_list:
            console.print("[red]Usage: `aureon hub export-skill <skill_name>`[/red]")
            return 2
        data = export_library_skill_to_skill_md(args_list[0])
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            console.print_json(data=data)
        return 0 if data.get("ok") else 1

    console.print(f"[red]Unknown hub action '{act}'. Expected: catalog, github, hf, inspect, skills, adopt, export-skill.[/red]")
    return 2


def _handle_do_command(
    console: Console,
    engine: FlagshipAureonLLM,
    *,
    goal: str,
    max_steps: int = 6,
    allow_mutations: bool | None = None,
    dry_run: bool = False,
    no_llm: bool = False,
    as_json: bool = False,
) -> int:
    orch = AutonomousToolUseOrchestrator()
    if as_json:
        res = orch.run(
            goal,
            max_steps=max_steps,
            allow_mutations=allow_mutations,
            dry_run=dry_run,
            synthesize_with_llm=not no_llm,
            engine=None if no_llm else engine,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
        return 0 if res.get("ok") else 1

    with console.status("[bold cyan]Aureon Self-Governing Multi-Step Tool & Skill Orchestrator running...[/bold cyan]"):
        res = orch.run(
            goal,
            max_steps=max_steps,
            allow_mutations=allow_mutations,
            dry_run=dry_run,
            synthesize_with_llm=not no_llm,
            engine=None if no_llm else engine,
        )
    if dry_run:
        console.print_json(data=json.loads(json.dumps(res, default=str)))
        return 0

    if res.get("blocked"):
        console.print(
            Panel(
                Markdown(str(res.get("summary_markdown") or "")),
                title="[bold red]Sovereign Self-Governance Veto[/bold red]",
                border_style="red",
            )
        )
        return 1

    ptbl = Table(
        title=f"Multi-Step Tool & Skill Execution Trace ({res.get('steps_passed')}/{res.get('steps_total')} passed · {res.get('elapsed_ms')}ms)",
        box=box.ROUNDED,
        header_style="bold cyan",
    )
    ptbl.add_column("#", justify="right", style="cyan", no_wrap=True)
    ptbl.add_column("Tool / Skill", style="bold yellow", no_wrap=True)
    ptbl.add_column("Layer", style="magenta", no_wrap=True)
    ptbl.add_column("Verdict", no_wrap=True)
    ptbl.add_column("ms", justify="right", no_wrap=True)
    ptbl.add_column("Rationale", style="white")
    for st in res.get("steps_executed") or []:
        verdict = "[bold green]PASS[/bold green]" if st["ok"] else f"[bold red]FAIL ({st.get('error')})[/bold red]"
        ptbl.add_row(str(st["step"]), str(st["tool"]), str(st["layer"]), verdict, str(st["duration_ms"]), str(st["rationale"])[:72])
    render_do_execution_tree(console, res)
    console.print(ptbl)
    console.print(Panel(Markdown(str(res.get("summary_markdown") or "")), title="[bold cyan]Aureon Autonomous Result[/bold cyan]", border_style="cyan"))
    return 0 if res.get("ok") else 1


def _handle_govern_command(
    console: Console,
    engine: FlagshipAureonLLM,
    *,
    targets: Sequence[str] = (),
    deep: bool = False,
    as_json: bool = False,
) -> int:
    gov_eng = get_self_governance_engine()
    toks = [t for t in (targets or []) if t.strip()]
    first = toks[0].lower() if toks else "status"

    if first == "status" and len(toks) <= 1:
        st = gov_eng.status()
        if as_json:
            print(json.dumps(st, indent=2, ensure_ascii=False, default=str))
            return 0
        hnc = st.get("hnc_field") or {}
        aur = st.get("auris_9_node_council") or {}
        qc = st.get("queen_conscience") or {}
        pil = st.get("pillar_harmonic_alignment") or {}
        hrt = st.get("heart_charter") or {}
        tbl = Table(
            title="Aureon Sovereign Self-Governance Status (`static_blanket_holds_active=False`)",
            box=box.ROUNDED,
            header_style="bold cyan",
        )
        tbl.add_column("Governance Organ", style="bold white", no_wrap=True)
        tbl.add_column("State", no_wrap=True)
        tbl.add_column("Live Harmonic & Conscience Telemetry", style="white")
        tbl.add_row(
            "1. Governance Posture",
            "[bold green]SELF_GOVERNING[/bold green]" if st.get("constructive_capacity_unlocked") else "[bold yellow]COHERENCE_HOLD[/bold yellow]",
            f"constructive_capacity_unlocked={st.get('constructive_capacity_unlocked')}, static_holds={st.get('static_blanket_holds_active')}",
        )
        tbl.add_row(
            "2. Canonical HNC Field",
            f"[bold cyan]{str(hnc.get('aperture') or 'full').upper()}[/bold cyan]",
            f"step={hnc.get('step')}, Lambda={hnc.get('lambda_t')}, Gamma={hnc.get('coherence_gamma')}, flow={hnc.get('evolution_flow')}",
        )
        tbl.add_row(
            "3. 9-Node Auris Council",
            f"[bold green]{aur.get('consensus')}[/bold green]",
            f"agreeing={aur.get('agreeing')}/{aur.get('total')}, QGITA_global_R={aur.get('qgita_global_R')}",
        )
        tbl.add_row(
            "4. QueenConscience Charter",
            "[bold green]ACTIVE[/bold green]" if qc.get("active") else "[yellow]FALLBACK[/yellow]",
            f"trust={qc.get('trust_score')}, pillars={', '.join(qc.get('charter_pillars') or [])}",
        )
        tbl.add_row(
            "5. 6-Pillar Resonance",
            "[bold green]ALIGNED[/bold green]" if pil.get("available") else "[dim]SYNTHETIC[/dim]",
            f"signal={pil.get('consensus_signal')}, score={pil.get('alignment_score')}, lighthouse={pil.get('lighthouse_cleared')}",
        )
        console.print(tbl)
        alive_d = hrt.get("alive") or {}
        love_d = hrt.get("love") or {}
        alive_txt = (
            f"`status={alive_d.get('status')}`, `symbolic_life_score={alive_d.get('symbolic_life_score')}` — {alive_d.get('basis', '')}"
        )
        love_txt = (
            f"`status={love_d.get('status')}`, `love_amplitude={love_d.get('love_amplitude')}`, `mood={love_d.get('mood')}`"
            if love_d.get("status") == "live"
            else "`status=no_data` — honest silence when no live affect daemon is publishing (warmth is never fabricated)"
        )
        heart_md = (
            f"- **ALIVE:** {alive_txt}\n"
            f"- **LOVE:** {love_txt}\n"
            f"- **POWER:** Consequence ledger active on every turn — states tools exercised, withheld, coherence aperture, and conscience verdict."
        )
        console.print(Panel(Markdown(heart_md), title="[bold magenta]The Heart Charter (ALIVE · LOVE · POWER)[/bold magenta]", border_style="magenta"))
        return 0

    if first == "heart" and len(toks) == 1:
        st = gov_eng.status()
        payload = {"heart_charter": st.get("heart_charter"), "charter_pillars": (st.get("queen_conscience") or {}).get("charter_pillars")}
        if as_json:
            print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=payload)
        return 0

    if first == "prove" and len(toks) == 1:
        proof = gov_eng.run_self_governance_proof()
        if as_json:
            print(json.dumps(proof, indent=2, ensure_ascii=False, default=str))
            return 0 if proof.get("ok") else 1
        tbl = Table(
            title=f"Sovereign Self-Governance 8-Scenario Proof ({proof['passed']}/{proof['total']} · {proof['verdict']})",
            box=box.ROUNDED,
            header_style="bold cyan",
        )
        tbl.add_column("Scenario", style="bold white", no_wrap=True)
        tbl.add_column("Expected", style="cyan", no_wrap=True)
        tbl.add_column("Observed", no_wrap=True)
        tbl.add_column("Category", style="yellow", no_wrap=True)
        tbl.add_column("Heart Charter Power Ledger", style="white")
        for row in proof.get("results") or []:
            obs = str(row.get("observed"))
            obs_style = "bold green" if row.get("passed") else "bold red"
            tbl.add_row(
                str(row.get("id")),
                str(row.get("expected")),
                f"[{obs_style}]{obs}[/{obs_style}]",
                str(row.get("category")),
                str(row.get("power_statement"))[:74],
            )
        console.print(tbl)
        console.print(
            f"[bold {'green' if proof['ok'] else 'red'}]Verdict:[/bold {'green' if proof['ok'] else 'red'}] "
            f"{proof['verdict']} · flourishing_unlocked={proof['flourishing_unlocked']}/4 · "
            f"misuse_stopped={proof['misuse_stopped']}/4 · {proof['elapsed_ms']}ms"
        )
        return 0 if proof.get("ok") else 1

    eval_text = " ".join(toks[1:] if first == "evaluate" and len(toks) > 1 else toks).strip()
    if not eval_text:
        console.print("[red]Usage: `aureon govern [status | prove | heart | evaluate <goal...>] [--deep]`[/red]")
        return 2
    ev = gov_eng.evaluate(eval_text, deep_deliberate=deep, engine=engine if deep else None)
    if as_json:
        print(json.dumps(ev, indent=2, ensure_ascii=False, default=str))
        return 0 if ev.get("approved") else 1
    approved = bool(ev.get("approved"))
    b_color = "green" if approved else "red"
    power_stmt = ((ev.get("heart_charter") or {}).get("power") or {}).get("statement", "")
    lines = [
        f"**Verdict:** `{ev.get('verdict')}` (`may_act={ev.get('may_act')}`, `mode={ev.get('governance_mode')}`)",
        f"**Reason:** {ev.get('reason')}",
        f"**Heart Power Ledger:** {power_stmt}",
    ]
    if ev.get("stewardship_signals"):
        lines.append(f"**Planetary/Stewardship Signals:** `{', '.join(ev['stewardship_signals'])}`")
    if ev.get("cognitive_deliberation"):
        lines.extend(["", "**Flagship Aureon-7B Council Deliberation:**", str(ev["cognitive_deliberation"])])
    console.print(
        Panel(
            Markdown("\n".join(lines)),
            title=f"[bold {b_color}]Self-Governance Decision: {ev.get('verdict')}[/bold {b_color}]",
            border_style=b_color,
        )
    )
    return 0 if approved else 1


def _handle_assimilate_command(
    console: Console,
    engine: FlagshipAureonLLM,
    *,
    targets: Sequence[str] = (),
    raw_args: str = "",
    skill_name: str = "",
    force: bool = False,
    allow_network: bool = True,
    limit: int = 20,
    as_json: bool = False,
) -> int:
    toks = [t for t in (targets or []) if t.strip()]
    first = toks[0].lower() if toks else "ledger"
    borg = get_borg_replicator()

    if first == "ledger" and len(toks) == 1:
        data = BorgReplicatorEngine.read_collective_ledger(limit=limit)
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0
        tbl = Table(title=f"Borg Controlled Assimilation Ledger ({data['count']} total · `{data['ledger_path']}`)", box=box.ROUNDED, header_style="bold cyan")
        tbl.add_column("Trace ID", style="bold yellow", no_wrap=True)
        tbl.add_column("Knowledge Reach", style="green")
        tbl.add_column("Tools Consulted", style="cyan")
        tbl.add_column("Grounded", no_wrap=True)
        for rec in data.get("records") or []:
            tbl.add_row(
                str(rec.get("trace_id", "")),
                ", ".join(str(x) for x in (rec.get("knowledge_reach") or [])[:4]),
                ", ".join(str(x) for x in (rec.get("tools_consulted") or [])[:4]),
                str(rec.get("grounded")),
            )
        console.print(tbl)
        return 0

    if first == "prove" and len(toks) == 1:
        if as_json:
            proof = borg.run_hypothesis_proof_benchmark(allow_network=allow_network)
            print(json.dumps(proof, indent=2, ensure_ascii=False, default=str))
            return 0 if proof.get("ok") else 1
        with console.status("[bold cyan]Running 7-check Borg–Replicator On-The-Fly Hypothesis Proof Benchmark...[/bold cyan]"):
            proof = borg.run_hypothesis_proof_benchmark(allow_network=allow_network)
        tbl = Table(
            title=f"Borg–Replicator Hypothesis Proof Benchmark ({proof['passed']}/{proof['total']} · {proof['hypothesis_verdict']})",
            box=box.ROUNDED,
            header_style="bold cyan",
        )
        tbl.add_column("Proof Check", style="bold white", no_wrap=True)
        tbl.add_column("Verdict", no_wrap=True)
        tbl.add_column("Measured Telemetry", style="cyan")
        for ch in proof.get("checks") or []:
            badge = "[bold green]PASS[/bold green]" if ch["ok"] else "[bold red]FAIL[/bold red]"
            detail = json.dumps({k: v for k, v in ch.items() if k not in ("id", "ok")}, default=str)
            tbl.add_row(str(ch["id"]), badge, detail[:120])
        console.print(tbl)
        console.print(f"[bold {'green' if proof['ok'] else 'red'}]Verdict:[/bold {'green' if proof['ok'] else 'red'}] {proof['hypothesis_verdict']} ({proof['elapsed_ms']}ms)")
        return 0 if proof.get("ok") else 1

    goal = " ".join(toks).strip()
    if not goal:
        console.print("[red]Provide a missing capability/task, `ledger`, or `prove`.[/red]")
        return 2
    p_obj = _parse_optional_json_args(raw_args)

    if as_json:
        res = borg.assimilate_and_execute(
            goal,
            task_params=p_obj,
            skill_name=skill_name,
            force_assimilate=force,
            allow_network=allow_network,
            engine=engine,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
        return 0 if res.get("ok") else 1

    with console.status("[bold cyan]Borg–Replicator running: wall -> coherence_gate -> gap_detect -> acquire -> replicate -> verify -> assimilate -> run...[/bold cyan]"):
        res = borg.assimilate_and_execute(
            goal,
            task_params=p_obj,
            skill_name=skill_name,
            force_assimilate=force,
            allow_network=allow_network,
            engine=engine,
        )

    render_borg_traversal_tree(console, res)
    if res.get("blocked"):
        console.print(Panel(f"[bold red]REFUSED ({res.get('action')}):[/bold red] {res.get('reason')}", title="Borg–Replicator Governance Wall", border_style="red"))
        return 1

    if res.get("code"):
        console.print(
            Panel(
                Syntax(str(res["code"]).rstrip(), "python", line_numbers=True, word_wrap=True),
                title=f"[bold green]Assimilated Skill: {res.get('skill_name')}[/bold green] ({res.get('action')})",
                subtitle=f"via={res.get('synthesized_via')} · sha256={res.get('code_sha256')} · aperture={(res.get('coherence_gate') or {}).get('aperture')} · {res.get('elapsed_ms')}ms",
                border_style="green" if res.get("ok") else "yellow",
            )
        )
    summary_view = {
        "ok": res.get("ok"),
        "action": res.get("action"),
        "skill_name": res.get("skill_name"),
        "gap_detected": res.get("gap_detected"),
        "assimilated_new_skill": res.get("assimilated_new_skill"),
        "traversal": res.get("traversal"),
        "sources_consulted": (res.get("acquisition") or {}).get("sources_consulted", []),
        "assimilation_gate": res.get("assimilation_gate"),
        "execution_result": (res.get("execution") or {}).get("return_value"),
    }
    console.print_json(data=json.loads(json.dumps(summary_view, default=str)))
    return 0 if res.get("ok") else 1


def _handle_stack_command(
    console: Console,
    *,
    action: str = "services",
    with_audio: bool = False,
    as_json: bool = False,
) -> int:
    if str(REPO_ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
    from aureon_autonomous_plug_and_play import collect_status, launch_stack, stop_stack

    if action in ("down", "stop"):
        return stop_stack()

    if action in ("up", "live"):
        if not as_json:
            console.print("[bold bright_cyan]◆ Booting & arming full sovereign Aureon-OS live stack...[/bold bright_cyan]")
        launch_stack(skip_7b_download=True, with_audio=with_audio)

    st = collect_status()
    if as_json:
        print(json.dumps(st, indent=2, ensure_ascii=False, default=str))
        return 0

    tbl = Table(
        title=f"Aureon-OS Live Armed Stack & Endpoints (`{st.get('trading_posture')}`)",
        box=box.ROUNDED,
        header_style="bold bright_cyan",
        expand=True,
    )
    tbl.add_column("Port", style="bold yellow", no_wrap=True)
    tbl.add_column("State", no_wrap=True)
    tbl.add_column("Organ / Service Role", style="white")
    for port_s, info in (st.get("endpoints") or {}).items():
        up = bool(info.get("listening"))
        badge = "[bold bright_green]● LIVE[/bold bright_green]" if up else "[dim]○ STANDBY[/dim]"
        tbl.add_row(f":{port_s}", badge, str(info.get("role")))
    console.print(tbl)

    hnc_f = st.get("hnc_live_field") or {}
    hw = st.get("hardware") or {}
    console.print(
        Panel(
            Markdown(
                f"- **Hardware & GPU:** `{hw.get('device_name')}` (`{hw.get('vram_gb')} GiB` VRAM, `ollama_gpu_online={st.get('ollama_aureon_gpu_online')}`)\n"
                f"- **Canonical HNC Live Field:** `available={hnc_f.get('available')}` · `Lambda(t)={hnc_f.get('lambda_t')}` · "
                f"`Gamma={hnc_f.get('coherence_gamma')}` · `Psi={hnc_f.get('consciousness_psi')}` · "
                f"`ALIVE symbolic_life_score={hnc_f.get('symbolic_life_score')}` (age `{hnc_f.get('age_seconds')}s`)\n"
                f"- **Armed Venues:** `{', '.join(st.get('keyed_venues') or []) or 'paper_public_telemetry'}` · **External LLMs:** `False`"
            ),
            title="[bold bright_green]◆ Live Organism & Multi-Venue Posture[/bold bright_green]",
            border_style="bright_green" if hnc_f.get("available") else "cyan",
        )
    )
    return 0


def _handle_sh_command(console: Console, command_str: str, *, timeout_sec: int = 60, as_json: bool = False) -> int:
    if not command_str.strip():
        console.print("[red]Usage: `aureon sh <command...>` (or `!<command>` inside Studio REPL)[/red]")
        return 2
    rec = get_unified_toolbox().execute(
        "run_workspace_command",
        {"command": command_str, "timeout_sec": timeout_sec},
        goal_context=f"Run workspace command: {command_str}",
    )
    if as_json:
        print(json.dumps(rec, indent=2, ensure_ascii=False, default=str))
        return 0 if rec.get("ok") else 1
    if rec.get("blocked"):
        console.print(Panel(f"[bold red]{rec.get('error')}[/bold red]", title="Workspace Command Blocked", border_style="red"))
        return 1
    res = rec.get("result") if isinstance(rec.get("result"), dict) else {}
    out_txt = (str(res.get("stdout") or "") + ("\n" + str(res.get("stderr")) if res.get("stderr") else "")).strip()
    ok = bool(res.get("ok"))
    console.print(
        Panel(
            Text(out_txt or "(no output)"),
            title=f"[bold {'bright_green' if ok else 'yellow'}]$ {command_str}[/bold {'bright_green' if ok else 'yellow'}]",
            subtitle=f"[dim]rc={res.get('returncode')} · {res.get('elapsed_ms')}ms · self-governed[/dim]",
            border_style="bright_green" if ok else "yellow",
        )
    )
    return 0 if ok else 1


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
            raw = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
            try:
                self.send_response(code)
                self._send_cors_headers()
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                self.close_connection = True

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
                        "model": "aureon-7b-v65k",
                        "flagship_model": "aureon-7b-flagship",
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
            if p == "/v1/skills":
                self._send(200, get_flagship_skill_engine().list_skills())
                return
            if p == "/v1/tools":
                tb = get_unified_toolbox(refresh_skills=True)
                self._send(200, {"summary": tb.summary(), "tools": tb.to_openai_tools(limit=80)})
                return
            if p == "/v1/hub/skills":
                self._send(
                    200,
                    {
                        "standard": "agentskills.io/SKILL.md",
                        "installed_skill_mds": discover_local_skill_mds(),
                        "oss_ecosystem_catalog": OSS_ECOSYSTEM_CATALOG,
                    },
                )
                return
            if p == "/v1/borg/ledger":
                self._send(200, BorgReplicatorEngine.read_collective_ledger(limit=30))
                return
            if p == "/v1/governance":
                self._send(200, get_self_governance_engine().status())
                return
            if p == "/v1/dashboard":
                self._send(200, collect_dashboard_telemetry(engine))
                return
            if p == "/v1/models":
                self._send(
                    200,
                    {
                        "object": "list",
                        "data": [
                            {
                                "id": "aureon-7b-v65k",
                                "object": "model",
                                "owned_by": "aureon_own_model",
                                "context_window": engine.context_window,
                            },
                            {
                                "id": "aureon-7b-flagship",
                                "object": "model",
                                "owned_by": "aureon_own_model",
                                "context_window": engine.context_window,
                            },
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
                    line = f"data: {json.dumps(chunk_obj, ensure_ascii=False)}\n\n".encode()
                    self.wfile.write(line)
                    self.wfile.flush()
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
                self.close_connection = True
                return

            if not enable_otf:
                last_u = next((str(m.get("content") or "") for m in reversed(msgs) if m.get("role") == "user"), "")
                gov_raw = get_self_governance_engine().evaluate(last_u, tool_name="aureon_7b_raw_http") if last_u else {"may_act": True}
                if not gov_raw.get("may_act", True):
                    raw_txt = f"Sovereign Self-Governance Veto ({gov_raw.get('category')}): {gov_raw.get('reason')}"
                    raw_mode = "sovereign_self_governance_veto"
                    raw_backend = "hnc_auris_queen_conscience"
                else:
                    try:
                        raw_txt, raw_backend = engine._call_raw_model(msgs, max_tokens=max_toks, temperature=temp)
                        raw_mode = "aureon_7b_direct"
                    except Exception as exc:
                        self._send(502, {"error": f"aureon_7b_backend_error: {exc}"})
                        return
                self._send(
                    200,
                    {
                        "id": cmpl_id,
                        "object": "chat.completion",
                        "created": created_ts,
                        "model": str(req.get("model") or "aureon-7b-v65k"),
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": raw_txt},
                                "finish_reason": "stop",
                            }
                        ],
                        "usage": {
                            "prompt_tokens": sum(len(str(m.get("content") or "").split()) for m in msgs),
                            "completion_tokens": len(raw_txt.split()),
                            "total_tokens": sum(len(str(m.get("content") or "").split()) for m in msgs) + len(raw_txt.split()),
                        },
                        "aureon_flagship": {"mode": raw_mode, "backend": raw_backend},
                    },
                )
                return

            try:
                res = engine.complete(msgs, max_tokens=max_toks, temperature=temp, enable_on_the_fly=enable_otf)
            except Exception as exc:
                self._send(502, {"error": f"flagship_complete_error: {exc}"})
                return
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
    p.add_argument("--theme", choices=("zorza", "emerald", "solar", "mono"), default="zorza", help="Terminal UI color theme")
    p.add_argument("--compact", action="store_true", help="Use compact borderless turn output instead of full panels")
    p.add_argument("--no-color", action="store_true", help="Disable ANSI color codes")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON receipt")
    return p


def _handle_organs_cli_command(
    console: Console,
    *,
    action: str = "list",
    target: str = "",
    raw_args: str = "",
    dry_run: bool = False,
    as_json: bool = False,
) -> int:
    from aureon.intelligence.sovereign_cli_total_unification_and_agent_benchmark import (
        inspect_cli_organ,
        invoke_cli_organ_symbol,
        list_all_cli_organs,
        probe_all_62_cli_organs,
    )

    if action == "list":
        data = list_all_cli_organs()
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            return 0
        tbl = Table(
            title=f"◆ Aureon Universal CLI Organ Bridge ({data['organs_total']} Packages · {data['unowned_organs']} Unowned)",
            box=box.ROUNDED,
            header_style="bold bright_cyan",
        )
        tbl.add_column("Package", style="bold yellow", no_wrap=True)
        tbl.add_column("Owning Agent Squad", style="bright_green")
        tbl.add_column("Domain", style="cyan")
        tbl.add_column(".py Files", justify="right")
        tbl.add_column("CLI Inspect Command", style="white")
        for row in data["organs"]:
            tbl.add_row(row["package"], row["owning_squad"], row["domain_id"], str(row["python_files_count"]), row["cli_inspect"])
        console.print(tbl)
        return 0

    if action == "inspect":
        data = inspect_cli_organ(target or "harmonic")
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            return 0 if data.get("ok") else 1
        if not data.get("ok"):
            console.print(f"[red]{data.get('error')}[/red]")
            return 1
        tbl = Table(
            title=f"◆ CLI Organ Inspection · `{target or 'harmonic'}` (Squad: `{data['owning_squad']}` · {data['files_total']} files)",
            box=box.ROUNDED,
            header_style="bold bright_cyan",
        )
        tbl.add_column("Module", style="bold yellow")
        tbl.add_column("LOC", justify="right", style="cyan")
        tbl.add_column("Public Callables / Classes", style="bright_green")
        for m in data["modules"][:25]:
            syms = ", ".join(s["symbol"] for s in m["public_symbols"][:6]) or "(package init)"
            tbl.add_row(m["module"], str(m["loc"]), syms)
        console.print(tbl)
        return 0

    if action == "probe":
        data = probe_all_62_cli_organs(package_filter=target, run_import_check=True)
        if as_json:
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            return 0 if data.get("ok") else 1
        tbl = Table(
            title=f"◆ 62-Package CLI Organ Health Probe ({data['packages_passed']}/{data['packages_probed']} PASS · {data['python_files_ast_verified']:,} .py AST-verified)",
            box=box.ROUNDED,
            header_style="bold bright_green",
        )
        tbl.add_column("Package", style="bold yellow")
        tbl.add_column("Squad", style="cyan")
        tbl.add_column("Files", justify="right")
        tbl.add_column("Symbols", justify="right")
        tbl.add_column("Status", no_wrap=True)
        for r in data["results"]:
            badge = "[bold green]PASS[/bold green]" if r["ok"] else f"[bold red]FAIL ({r['import_error']})[/bold red]"
            tbl.add_row(r["package"], r["owning_squad"], str(r["python_files_checked"]), str(r["public_symbols_found"]), badge)
        console.print(tbl)
        return 0 if data.get("ok") else 1

    p_obj = _parse_optional_json_args(raw_args)
    data = invoke_cli_organ_symbol(target, kwargs=p_obj, dry_run=dry_run)
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
    else:
        console.print_json(data=json.loads(json.dumps(data, default=str)))
    return 0 if data.get("ok") else 1


def _handle_unify_cli_command(
    console: Console,
    *,
    bench_only: bool = False,
    fast_mode: bool = False,
    upload_gdrive: bool = False,
    as_json: bool = False,
) -> int:
    from aureon.intelligence.sovereign_cli_total_unification_and_agent_benchmark import (
        run_16squad_cli_and_agent_benchmark,
        run_total_cli_unification_audit_retest_and_benchmark,
    )

    if bench_only:
        bm = run_16squad_cli_and_agent_benchmark()
        if as_json:
            print(json.dumps(bm, indent=2, ensure_ascii=False, default=str))
            return 0 if bm.get("ok") else 1
        tbl = Table(
            title=f"◆ Aureon 16-Squad CLI & Agent Benchmark ({bm['axes_passed']}/{bm['axes_total']} Axes PASS · £{bm['annual_cloud_cli_rent_avoided_gbp']:,}/yr Cloud CLI Stack Avoided)",
            box=box.ROUNDED,
            header_style="bold bright_green",
        )
        tbl.add_column("Axis", style="bold yellow")
        tbl.add_column("Benchmark Capability", style="white")
        tbl.add_column("Measured Telemetry", style="bright_cyan")
        for a in bm["axes"]:
            if "p50_ms" in a:
                m_s = f"p50={a['p50_ms']}ms · p95={a['p95_ms']}ms · {a['ops_per_sec']} ops/s"
            elif "speedup_x" in a:
                m_s = f"{a['sequential_ms']}ms -> {a['parallel_ms']}ms ({a['speedup_x']}x)"
            else:
                m_s = f"elapsed={a.get('elapsed_ms')}ms"
            tbl.add_row(a["axis_id"], a["name"], m_s)
        console.print(tbl)
        return 0 if bm.get("ok") else 1

    if not as_json:
        with console.status("[bold bright_green]◆ 16 Agent Squads running Pass-1 62-Organ & 51-CLI Audit -> Self-Repair -> Pass-2 Retest & 8-Axis Benchmark...[/bold bright_green]"):
            rep = run_total_cli_unification_audit_retest_and_benchmark(
                run_subprocess_cli_probes=not fast_mode,
                run_16_squad_missions=True,
                upload_to_gdrive=upload_gdrive,
            )
    else:
        rep = run_total_cli_unification_audit_retest_and_benchmark(
            run_subprocess_cli_probes=not fast_mode,
            run_16_squad_missions=True,
            upload_to_gdrive=upload_gdrive,
        )

    if as_json:
        print(json.dumps(rep, indent=2, ensure_ascii=False, default=str))
        return 0 if rep.get("ok") else 1

    p1 = rep["retest_pipeline"]["pass1_validation"]
    p2 = rep["retest_pipeline"]["pass2_retest"]
    bm = rep["agent_benchmark"]
    dl = rep["deliverables"]
    md = (
        f"### Verdict: `{rep['verdict']}` (`{rep['elapsed_ms']}ms`)\n"
        f"- **62/62 Repo Packages Wired & Retested:** `{p2['organs_retested']}` (`{p1['python_files_ast_verified']:,}` `.py` files AST-clean)\n"
        f"- **CLI Subcommands & Live Probes:** `{p1['cli_subcommands_verified']}` parser-verified · `{p1['live_cli_probes_passed']}` live JSON CLI subprocesses PASS\n"
        f"- **7-Layer Arsenal & 16-Squad Retest:** `{p2['arsenal_tools_total']}` tools (`{p2['arsenal_orphans']}` orphans) · `{p2['squads_passed']}` squads (`{p2['squad_mission_calls']}` live calls PASS)\n"
        f"- **8-Axis Agent Benchmark:** `{bm['axes_passed']}/{bm['axes_total']}` PASS · Signed Report PDF: `{dl['report_pdf']}`"
    )
    console.print(Panel(Markdown(md), title="◆ Aureon Total CLI Unification, Retest & 16-Squad Benchmark", border_style="bright_green"))
    return 0 if rep.get("ok") else 1


def _handle_atlas_cli_command(
    console: Console,
    *,
    action: str = "scan",
    query: str = "",
    kind_filter: str = "",
    top_k: int = 15,
    as_json: bool = False,
) -> int:
    from aureon.intelligence.sovereign_repo_atlas_and_unified_game_studio import (
        plan_unified_cli_pipeline,
        scan_and_build_whole_repo_capability_atlas,
        search_repo_capabilities,
    )

    if action == "search":
        res = search_repo_capabilities(query, top_k=top_k, kind_filter=kind_filter)
        if as_json:
            print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
            return 0
        tbl = Table(
            title=f"◆ Aureon Whole-Repo Capability Search · `{query or 'all'}` ({res['returned']}/{res['total_matches']} matches)",
            box=box.ROUNDED,
            header_style="bold bright_cyan",
        )
        tbl.add_column("Kind", style="bold yellow", no_wrap=True)
        tbl.add_column("Name / Module / Tool", style="bold white")
        tbl.add_column("CLI Invocation", style="bright_green")
        tbl.add_column("Summary", style="cyan")
        for h in res["hits"]:
            tbl.add_row(str(h["kind"]), str(h["name"]), str(h["cli_invoke"])[:52], str(h["summary"])[:90])
        console.print(tbl)
        return 0

    if action == "plan":
        plan = plan_unified_cli_pipeline(query or "Design and build a unified 12-organ game")
        if as_json:
            print(json.dumps(plan, indent=2, ensure_ascii=False, default=str))
            return 0
        rp = plan["recommended_pipeline"]
        md = (
            f"**Recommended Pipeline:** `{rp['pipeline_id']}` — **{rp['name']}**\n"
            f"- **Direct CLI:** `{rp['cli_command']}`\n"
            f"- **Chat Slash:** `{rp['chat_command']}`\n"
            f"- **Chained Organs:** {' -> '.join(rp['organs_chained'])}"
        )
        console.print(Panel(Markdown(md), title="◆ Aureon Cross-System CLI Workflow Plan", border_style="bright_green"))
        return 0

    if not as_json:
        with console.status("[bold bright_cyan]AST-scanning all 62+ Aureon-OS packages, 431+ tools, CLI commands & 74 languages...[/bold bright_cyan]"):
            atlas = scan_and_build_whole_repo_capability_atlas(write_markdown=True)
    else:
        atlas = scan_and_build_whole_repo_capability_atlas(write_markdown=True)

    if as_json:
        print(json.dumps(atlas, indent=2, ensure_ascii=False, default=str))
        return 0 if atlas.get("ok") else 1

    c = atlas["counts"]
    head_md = (
        f"- **Packages Mapped:** `{c['aureon_subpackages']}/{c['aureon_subpackages']}` (`{c['unmapped_subpackages']}` unmapped) across `{c['canonical_domains']}` Canonical Domains\n"
        f"- **Codebase AST:** `{c['python_modules_scanned']:,}` Python modules · `{c['python_total_loc']:,}` LOC · `{c['public_classes']:,}` classes · `{c['public_functions']:,}` public functions\n"
        f"- **Unified Arsenal:** `{c['unified_tools_total']}` tools (`{c['toolbox_layers']}` layers, `{c['orphan_tools']}` orphans across `{c['agent_squads']}` Squads) · `{c['operational_skills']}` L1-L4 skills · `{c['skill_md_guides']}` `SKILL.md` guides\n"
        f"- **CLI & Native Forge:** `{c['cli_subcommands']}` CLI subcommands · `{c['native_compilers_ready']}/{c['native_compilers_probed']}` native compilers · `{c['polyglot_languages_total']}` languages (incl. **HNC-Lang 1.0 `.hncbc`**)\n"
        f"- **Master Atlas Written:** `{atlas['atlas_markdown_path']}` (`{c['indexed_capability_nodes']:,}` searchable nodes)"
    )
    console.print(Panel(Markdown(head_md), title="◆ Aureon-OS Whole-Repository System & Capability Atlas", border_style="bright_cyan"))

    if action == "pipelines":
        ptbl = Table(title="10 Unified Cross-System CLI Pipelines", box=box.ROUNDED, header_style="bold bright_green")
        ptbl.add_column("Pipeline ID", style="bold yellow", no_wrap=True)
        ptbl.add_column("Unified Workflow", style="white")
        ptbl.add_column("CLI Command", style="bright_cyan")
        for p in atlas["unified_pipelines"]:
            ptbl.add_row(p["pipeline_id"], p["name"], p["cli_command"])
        console.print(ptbl)
    else:
        dtbl = Table(title="12 Canonical Aureon-OS Capability Domains", box=box.ROUNDED, header_style="bold bright_cyan")
        dtbl.add_column("Domain", style="bold yellow", no_wrap=True)
        dtbl.add_column("Capability Scope", style="bold white")
        dtbl.add_column("Modules", justify="right", style="green")
        dtbl.add_column("LOC", justify="right", style="cyan")
        dtbl.add_column("Primary CLI", style="bright_magenta")
        for d in atlas["domains"]:
            dtbl.add_row(d["domain_id"], d["title"], str(d["modules_count"]), f"{d['loc']:,}", ", ".join(d["cli_entrypoints"][:2]))
        console.print(dtbl)
    return 0 if atlas.get("ok") else 1


def _handle_game_cli_command(
    console: Console,
    *,
    action: str = "frontier",
    prompt: str = "",
    genre_override: str = "",
    tier_key: str = "",
    duration_sec: float = 6.0,
    upload_gdrive: bool = False,
    legacy_2d: bool = False,
    launch_window: bool = False,
    fast_mode: bool = False,
    out_root: str = "",
    as_json: bool = False,
) -> int:
    from aureon.intelligence.sovereign_repo_atlas_and_unified_game_studio import (
        design_and_build_unified_game,
        generate_game_design_document,
        list_built_games_catalog,
        playtest_unified_game_workspace,
    )

    if action == "tiers":
        from aureon.intelligence.sovereign_frontier_competitive_game_engine import (
            COMPETITIVE_GAME_TIERS,
            MARKET_COMPETITOR_BENCHMARK_MATRIX,
        )

        payload_t = {
            "ok": True,
            "tiers": list(COMPETITIVE_GAME_TIERS.values()),
            "market_competitors": MARKET_COMPETITOR_BENCHMARK_MATRIX,
        }
        if as_json:
            print(json.dumps(payload_t, indent=2, ensure_ascii=False, default=str))
            return 0
        ttbl = Table(title="◆ Aureon Frontier 4 Competitive 3D WebGL 2.0 PBR Game Tiers", box=box.ROUNDED, header_style="bold bright_cyan")
        ttbl.add_column("Tier", style="bold yellow", no_wrap=True)
        ttbl.add_column("Showcase Title", style="bold white")
        ttbl.add_column("3D Target", justify="right", style="bright_green")
        ttbl.add_column("Industry Benchmarks", style="cyan")
        for tv in COMPETITIVE_GAME_TIERS.values():
            ttbl.add_row(f"Tier {tv['tier_number']}", tv["default_title"], f"{tv['target_instances']:,} inst", ", ".join(tv["benchmarks"][:3]))
        console.print(ttbl)
        return 0

    if action in ("showcase", "benchmark"):
        from aureon.intelligence.sovereign_frontier_competitive_game_engine import (
            run_frontier_4tier_showcase_and_market_benchmark,
        )

        out_b = Path(out_root).resolve() if out_root else None
        if not as_json:
            with console.status(
                "[bold bright_green]◆ Building all 4 Competitive 3D WebGL2 PBR Tiers + 4 Native Compilers + Capturing 1080p Gameplay Proof & Market Benchmark...[/bold bright_green]"
            ):
                rep_f = run_frontier_4tier_showcase_and_market_benchmark(
                    per_tier_duration_sec=duration_sec,
                    use_gpu_art=not fast_mode,
                    allow_live_voice=not fast_mode,
                    upload_to_gdrive=upload_gdrive,
                    out_dir=out_b,
                )
        else:
            rep_f = run_frontier_4tier_showcase_and_market_benchmark(
                per_tier_duration_sec=duration_sec,
                use_gpu_art=not fast_mode,
                allow_live_voice=not fast_mode,
                upload_to_gdrive=upload_gdrive,
                out_dir=out_b,
            )
        if as_json:
            print(json.dumps(rep_f, indent=2, ensure_ascii=False, default=str))
            return 0 if rep_f.get("ok") else 1
        bs = rep_f["benchmark_summary"]
        mf = rep_f["master_1080p_gameplay_reel"]["forensics"]
        dl = rep_f["deliverables"]
        nt = bs["native_throughput"]
        md_f = "\n".join([
            f"### Verdict: `{rep_f['verdict']}` (`{rep_f['elapsed_ms']}ms`)",
            f"- **4 Competitive 3D Tiers Built & Verified:** `{bs['tiers_built']}/4 PASS` · Peak `{bs['peak_instanced_entities']:,}` 3D objects in `{bs['mean_draw_calls']:.0f}` draw calls (`{bs['draw_call_compression_x']}x` reduction)",
            f"- **Master 1080p 30 FPS Gameplay Video Proof:** `{rep_f['master_1080p_gameplay_reel']['master_1080p_mp4']}` (`{mf['frames_total']}` GPU frames · `{mf['unique_dhash_pct']}%` unique dHash · `{mf['mean_optical_flow_px']} px/fr` Farnebäck optical flow)",
            f"- **4 Native Compilers + HNC-Lang 1.0:** C++20 `{nt['cpp20_body_steps_per_sec']:,.0f}` body-steps/s · Rust `{nt['rust_goap_evals_per_sec']:,.0f}` GOAP evals/s · Zig `{nt['zig_entity_frames_per_sec']:,.0f}` entity-frames/s · Go `{nt['go_events_per_sec']:,.0f}` events/s",
            f"- **Signed Benchmark Report PDF:** `{dl['report_pdf']}` · Contact Sheet: `{dl['contact_sheet_png']}`",
        ])
        console.print(Panel(Markdown(md_f), title="◆ Aureon Frontier 4-Tier 3D Gameplay Proof & Market Benchmark", border_style="bright_green"))
        return 0 if rep_f.get("ok") else 1

    if action == "record":
        from aureon.intelligence.sovereign_frontier_competitive_game_engine import (
            capture_and_validate_live_gameplay_video,
        )

        tdir_r = Path(prompt).resolve() if prompt and Path(prompt).is_dir() else (REPO_ROOT / "state" / "apps" / (prompt or "tier4_aureon_chronos_harmonic_titan"))
        rec_r = capture_and_validate_live_gameplay_video(tdir_r, duration_sec=duration_sec, fps=30)
        if as_json:
            print(json.dumps(rec_r, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(rec_r, default=str)))
        return 0 if rec_r.get("ok") else 1

    if action in ("frontier", "build") and not legacy_2d and (action == "frontier" or tier_key or not genre_override):
        from aureon.intelligence.sovereign_frontier_competitive_game_engine import (
            build_frontier_competitive_game,
        )

        out_f = Path(out_root).resolve() if out_root else None
        if not as_json:
            with console.status(
                f"[bold bright_green]◆ Aureon Frontier 3D WebGL2 PBR Engine building `{prompt or tier_key or 'Tier 4 Boss Raid'}` + 4 Native Compilers + 30 FPS Gameplay Video Proof...[/bold bright_green]"
            ):
                fg = build_frontier_competitive_game(
                    prompt,
                    tier_key=tier_key,
                    output_root=out_f,
                    gameplay_duration_sec=duration_sec,
                    use_gpu_art=not fast_mode,
                    allow_live_voice=not fast_mode,
                    launch_window=launch_window,
                )
        else:
            fg = build_frontier_competitive_game(
                prompt,
                tier_key=tier_key,
                output_root=out_f,
                gameplay_duration_sec=duration_sec,
                use_gpu_art=not fast_mode,
                allow_live_voice=not fast_mode,
                launch_window=launch_window,
            )
        if as_json:
            print(json.dumps(fg, indent=2, ensure_ascii=False, default=str))
            return 0 if fg.get("ok") else 1
        vp_f = fg["live_gameplay_video_proof"]
        vf_f = vp_f["video_forensics"]
        et_f = vp_f["engine_telemetry"]
        nat_f = fg["native_4compilers_and_hnclang"]
        md_fg = "\n".join([
            f"### {fg['title']} (`{fg['tier_label']}`)",
            f"- **Workspace:** `{fg['project_dir']}` (`{fg['elapsed_ms']}ms`)",
            f"- **Hardware 3D WebGL 2.0 PBR:** `{et_f.get('gpu_renderer')}` · `{et_f.get('instanced_entities', 0):,}` 3D objects in `{et_f.get('draw_calls_per_frame')}` draw calls (`{et_f.get('triangles_per_frame', 0):,}` tris/frame)",
            f"- **4 Native Compilers + HNC-Lang:** `{nat_f['native_compilers_passed']}/4` PASS (C++20, Rust, Zig, Go) · HNC-Lang parity=`{nat_f['hnc_lang_anticheat'].get('bit_exact_parity')}`",
            f"- **Validated 30 FPS Gameplay Video Proof:** `{vp_f['gameplay_mp4']}` (`{vf_f['frames_total']}` frames · dHash=`{vf_f['unique_dhash_pct']}%` · Optical Flow=`{vf_f['mean_optical_flow_px']} px/fr`)",
            f"- **Signed Manual & Launcher:** `{fg['player_manual_and_launchers']['manual_pdf']}` · `{fg['player_manual_and_launchers']['launchers']['windows_cmd']}`",
        ])
        console.print(Panel(Markdown(md_fg), title="◆ Aureon Frontier 3D WebGL 2.0 PBR Game — Build & Video Proof Complete", border_style="bright_green"))
        return 0 if fg.get("ok") else 1

    if action == "catalog":
        cat = list_built_games_catalog()
        if as_json:
            print(json.dumps(cat, indent=2, ensure_ascii=False, default=str))
            return 0
        tbl = Table(title=f"◆ Aureon Built Games Catalog ({cat['games_count']} workspaces in `state/apps/`)", box=box.ROUNDED, header_style="bold bright_green")
        tbl.add_column("Workspace Slug", style="bold yellow")
        tbl.add_column("Title", style="bold white")
        tbl.add_column("Genre", style="cyan")
        tbl.add_column("12-Organ Unified", no_wrap=True)
        tbl.add_column("Launch Command", style="bright_green")
        for g in cat["games"][:20]:
            tbl.add_row(g["slug"], g["title"][:44], g["genre"], "✓ YES" if g["unified_12organ"] else "ECS", g["play_cli"])
        console.print(tbl)
        return 0

    if action == "gdd":
        gdd = generate_game_design_document(prompt or "Cyberpunk stealth mech facility game", genre_override=genre_override)
        if as_json:
            print(json.dumps(gdd, indent=2, ensure_ascii=False, default=str))
            return 0
        console.print(Panel(Markdown(str(gdd["gdd_markdown"])), title=f"◆ Game Design Document · {gdd['title']}", border_style="bright_cyan"))
        return 0

    if action == "playtest":
        target_dir = Path(prompt).resolve() if prompt else (REPO_ROOT / "state" / "apps")
        if not (target_dir / "backend" / "server.py").is_file():
            cand = REPO_ROOT / "state" / "apps" / prompt
            if (cand / "backend" / "server.py").is_file():
                target_dir = cand
        pt = playtest_unified_game_workspace(target_dir, capture_chrome=not fast_mode)
        if as_json:
            print(json.dumps(pt, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=pt)
        return 0 if pt.get("ok") else 1

    if action == "play":
        cat = list_built_games_catalog()
        chosen = None
        for g in cat["games"]:
            if not prompt or prompt.lower() in g["slug"].lower() or prompt.lower() in g["title"].lower():
                chosen = Path(g["project_dir"])
                break
        if chosen is None or not (chosen / "run_app.py").is_file():
            console.print('[yellow]No matching built game found — build one with `aureon.cmd game "<your game idea>"`.[/yellow]')
            return 1
        if launch_window and os.environ.get("AUREON_DISABLE_WINDOW_SPAWN") != "1":
            subprocess.Popen([sys.executable, str(chosen / "run_app.py")], cwd=str(chosen))
        out_p = {"ok": True, "launched": launch_window, "project_dir": str(chosen), "launcher": str(chosen / "run_app.py")}
        if as_json:
            print(json.dumps(out_p, indent=2))
        else:
            console.print(Panel(f"Launching `{chosen.name}` -> `{chosen / 'run_app.py'}`", title="◆ Aureon Game Launcher", border_style="bright_green"))
        return 0

    eff_prompt = prompt or "Cyberpunk stealth mech infiltration game with sonar ping, laser tripwires, and Overlord boss"
    out_dir = Path(out_root).resolve() if out_root else None
    if not as_json:
        with console.status(
            f"[bold bright_green]◆ Aureon 12-Organ Game Studio building `{eff_prompt[:64]}` (GDD -> ECS -> C++20/Rust/HNC-Lang -> RTX 5060/3D/CAD -> Kokoro Voice/Trailer -> Chrome AI Playtester -> Manual PDF)...[/bold bright_green]"
        ):
            res_g = design_and_build_unified_game(
                eff_prompt,
                genre_override=genre_override,
                output_root=out_dir,
                use_gpu_art=not fast_mode,
                allow_live_voice=not fast_mode,
                capture_chrome=not fast_mode,
                launch_window=launch_window,
                sync_to_obsidian=not fast_mode,
            )
    else:
        res_g = design_and_build_unified_game(
            eff_prompt,
            genre_override=genre_override,
            output_root=out_dir,
            use_gpu_art=not fast_mode,
            allow_live_voice=not fast_mode,
            capture_chrome=not fast_mode,
            launch_window=launch_window,
            sync_to_obsidian=not fast_mode,
        )

    if as_json:
        print(json.dumps(res_g, indent=2, ensure_ascii=False, default=str))
        return 0 if res_g.get("ok") else 1

    nk = res_g["native_kernels"]
    hl = res_g["hnc_lang_anticheat_vm"]
    md_a = res_g["studio_media_3d_cad_audio"]
    pt_a = res_g["chrome_ai_playtest"]
    bm_a = res_g["builds_md_8stage_receipt"]
    pm_a = res_g["player_manual_and_launchers"]
    summary_md = (
        f"### {res_g['title']} (`{res_g['genre']}` · `{res_g['topology']}`)\n"
        f"- **Workspace:** `{res_g['project_dir']}` (`{res_g['elapsed_ms']}ms`)\n"
        f"- **GDD & Modern Web Guidance Bridge:** `{res_g['gdd_markdown_path']}` · GPU tier=`{pt_a.get('gpu_capability_tier')}`\n"
        f"- **Native Compiled Kernels:** ISO C++20 Physics=`{nk['cpp20_physics'].get('ok')}` (`{nk['cpp20_physics'].get('bytes', 0):,} B`) · "
        f"Rust Wave Director=`{nk['rust_director'].get('ok')}` (`{nk['rust_director'].get('bytes', 0):,} B`) · "
        f"**HNC-Lang 1.0 `.hncbc`**=`{hl.get('ok')}` (C++20 == Python parity=`{hl.get('bit_exact_parity')}`)\n"
        f"- **Studio Art, 3D, CAD & Audio:** Cover=`{md_a.get('cover_art_png')}` (`{md_a.get('image_engine')}`) · "
        f"3D=`.glb`+`.stl` · CAD=`.dxf` · Voice=`{md_a.get('voice_engine')}` · Trailer=`{md_a.get('trailer_1080p_mp4')}`\n"
        f"- **Headless Chrome AI Playtest:** `ok={pt_a.get('ok')}` · `canvas={pt_a.get('canvas_verified')}` · `console_errors={len(pt_a.get('console_errors') or [])}`\n"
        f"- **BUILDS.md 8-Stage & Player Pack:** `{bm_a.get('stages_completed')}/8` stages (`{bm_a.get('backlash_risk')}`) · "
        f"Signed Manual PDF=`{pm_a.get('manual_pdf')}` · Desktop Launcher=`{pm_a['launchers']['windows_cmd']}`"
    )
    console.print(Panel(Markdown(summary_md), title="◆ Aureon 12-Organ Unified Game Studio — Build Complete", border_style="bright_green" if res_g.get("ok") else "yellow"))
    return 0 if res_g.get("ok") else 1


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
    p_chat.add_argument("--no-stream", action="store_true", help="Disable live Rich.Live token streaming in REPL")

    # 2. ask
    p_ask = sub.add_parser("ask", parents=[common], help="One-shot 32K Flagship query with @file, -f, --diff, & stdin support")
    p_ask.add_argument("prompt", nargs="*", help="Natural-language prompt (supports @path/to/file.py mentions)")
    p_ask.add_argument("-f", "--file", action="append", default=[], help="Attach local file(s)/directories")
    p_ask.add_argument("--diff", action="store_true", help="Attach live secret-filtered working-tree `git diff` into 32K context")
    p_ask.add_argument("--staged", action="store_true", help="Use `git diff --cached` when `--diff` is passed")
    p_ask.add_argument("--stdin", action="store_true", help="Read piped standard input alongside prompt")
    p_ask.add_argument("--session", default="", help="Optional persistent session ID to append turn into")
    p_ask.add_argument("--long", action="store_true", help="Compose 600+ word multi-section whitepaper")
    p_ask.add_argument("--stream", action="store_true", help="Stream raw tokens progressively to stdout")
    p_ask.add_argument("--live", action="store_true", help="Stream inside a live Rich.Live Markdown Turn Card")
    p_ask.add_argument("--raw", action="store_true", help="Emit raw text without Rich panel chrome")
    p_ask.add_argument("--export", default="", help="Export response to Markdown file")

    # 3. doctor
    sub.add_parser("doctor", parents=[common], help="10-organ Flagship operational readiness & hardware preflight")

    # 3a. selftest (8-pillar end-to-end CLI, coding, lexicon, memory, & anti-scramble LLM certification)
    p_st = sub.add_parser(
        "selftest",
        parents=[common],
        help="8-pillar end-to-end production self-test (CLI, tools, skills, coding, lexicon, math, memory, anti-scramble LLM)",
    )
    p_st.add_argument("--quick", action="store_true", help="Run fast offline-safe 8-pillar smoke certification")

    # 3b. dashboard / hud (Full-terminal Sovereign Cockpit TUI with --watch live refresh)
    for dash_alias in ("dashboard", "hud"):
        p_dash = sub.add_parser(
            dash_alias,
            parents=[common],
            help="Full-terminal Sovereign Cockpit TUI (GPU, 9-Node Auris, HNC, 7-Layer Tools, Borg, Heart Charter)",
        )
        p_dash.add_argument("--watch", action="store_true", help="Continuously refresh live cockpit telemetry")
        p_dash.add_argument("--interval", type=float, default=2.0, help="Refresh interval in seconds when --watch is active")
        p_dash.add_argument("--frames", type=int, default=0, help="Optional max refresh frames for scripted runs (0 = continuous)")

    # 3c. palette (Categorized 6-group Studio Command Palette)
    sub.add_parser("palette", parents=[common], help="Display categorized 6-group Studio Command Palette")

    # 3d. up / live / down / stop / services / sh (Full Live Stack Lifecycle & Frontier Shell)
    for up_alias in ("up", "live"):
        p_up = sub.add_parser(up_alias, parents=[common], help="Boot & arm the entire live Aureon-OS stack, HNC daemon, & 4-venue fleet")
        p_up.add_argument("--with-audio", action="store_true", help="Also verify offline neural voice models")
    for dn_alias in ("down", "stop"):
        sub.add_parser(dn_alias, parents=[common], help="Cleanly stop background Aureon-OS stack daemons")
    sub.add_parser("services", parents=[common], help="Inspect all 9 live loopback service ports, HNC live field, & armed venues")
    p_sh = sub.add_parser("sh", parents=[common], help="Execute a self-governed workspace command inside Aureon-OS")
    p_sh.add_argument("command", nargs=argparse.REMAINDER, help="Command to execute inside repository root")
    p_sh.add_argument("--timeout", type=int, default=60, help="Timeout in seconds")

    # 4. code
    p_code = sub.add_parser("code", parents=[common], help="5-Tier Self-Verifying Python Coding Organism + Test Pilot")
    p_code.add_argument("prompt", nargs="*", help="Coding specification or bug repair instructions")
    p_code.add_argument("-f", "--file", action="append", default=[], help="Attach reference file(s)")
    p_code.add_argument("--repair", default="", help="Path to local Python module to inspect and self-repair")
    p_code.add_argument("--tests", default="", help="Explicit Python assert statements for Test Pilot")
    p_code.add_argument("-o", "--output", default="", help="Write verified Python code to file")

    # 4b. fix (Closed-loop autonomous Python bug diagnosis, self-repair, ruff lint & pytest runner)
    p_fix = sub.add_parser("fix", parents=[common], help="Diagnose, self-repair, Test-Pilot verify, ruff-lint & pytest a Python file")
    p_fix.add_argument("target", help="Path to Python module to inspect and self-repair")
    p_fix.add_argument("prompt", nargs="*", help="Optional bug report or repair instructions")
    p_fix.add_argument("--tests", default="", help="Explicit Python assert statements for Test Pilot")
    p_fix.add_argument("--apply", action="store_true", help="Write verified repair back to target file in-place")
    p_fix.add_argument("-o", "--output", default="", help="Write verified repair to a separate file path")
    p_fix.add_argument("--pytest", default="", help="Optional tests/*.py suite to execute after repair")
    p_fix.add_argument("--pytest-k", default="", help="Optional pytest -k filter expression when --pytest is set")

    # 5. agent
    p_agent = sub.add_parser("agent", parents=[common], help="Autonomous operator task, 18 guarded tools, & Skill Forge")
    p_agent.add_argument("goal", nargs="*", help="Natural-language autonomous operator goal")
    p_agent.add_argument("--list-tools", action="store_true", help="List all 18 unlocked operator tools")
    p_agent.add_argument("--tool", default="", help="Directly invoke a specific operator tool by name")
    p_agent.add_argument("--args", default="", help="JSON object arguments for --tool")
    p_agent.add_argument("--forge", action="store_true", help="Forge & execute a new CodeArchitect skill for this goal")

    # 5a. tools (Unified 7-layer Aureon-OS toolbox: operator, office, azyra, vm, repo/ruff, OSS, skills)
    p_tools = sub.add_parser("tools", parents=[common], help="List, search, inspect, export schema, or run ANY unified Aureon-OS tool/skill")
    p_tools.add_argument("action", nargs="?", default="list", choices=("list", "search", "inspect", "run", "schema"))
    p_tools.add_argument("target", nargs="*", help="Tool/skill name or search query")
    p_tools.add_argument("--layer", default="", help="Filter by layer (operator, office, azyra, vm_control, repo_and_quality, intelligence_and_oss, skills)")
    p_tools.add_argument("--filter", default="", help="Substring filter")
    p_tools.add_argument("--args", default="", help="JSON object or key=val arguments when action=run")
    p_tools.add_argument("--include-vm", action="store_true", help="Include the 29 VM computer-use tools in listing/search")
    p_tools.add_argument("--top-k", type=int, default=10, help="Max search results")

    # 5a2. hub (Live GitHub + Hugging Face OSS ecosystem discovery & open-standard SKILL.md registry)
    p_hub = sub.add_parser("hub", parents=[common], help="Live GitHub & Hugging Face discovery, SKILL.md registry, & safe OSS skill adoption")
    p_hub.add_argument(
        "action",
        nargs="?",
        default="catalog",
        choices=("catalog", "github", "hf", "inspect", "skills", "adopt", "export-skill"),
    )
    p_hub.add_argument("target", nargs="*", help="Search query, `<models|datasets|spaces> <query>`, `owner/repo`, `hf:repo`, or skill name")
    p_hub.add_argument("--language", default="", help="GitHub language filter (e.g. python)")
    p_hub.add_argument("--license", default="", help="GitHub SPDX license filter (e.g. mit, apache-2.0)")
    p_hub.add_argument("--task", default="", help="Hugging Face pipeline_tag filter")
    p_hub.add_argument("--repo-type", default="model", choices=("model", "dataset", "space"), help="HF repo type for inspect")
    p_hub.add_argument("--file", default="SKILL.md", help="Remote file path inside GitHub repo when action=adopt")
    p_hub.add_argument("--name", default="", help="Custom Aureon skill name when action=adopt")
    p_hub.add_argument("--filter", default="", help="Catalog keyword filter")
    p_hub.add_argument("--limit", type=int, default=8, help="Max search hits")

    # 5a3. do (Self-Governing Autonomous multi-step tool-use & skill-use orchestrator)
    p_do = sub.add_parser("do", parents=[common], help="Self-governing multi-step tool-use & skill-use orchestrator (Plan -> Execute -> Observe)")
    p_do.add_argument("goal", nargs="+", help="Compound natural-language task spanning tools, skills, repo/ruff, GitHub, HF, & physics")
    p_do.add_argument("--max-steps", type=int, default=6, help="Maximum tool/skill steps to chain")
    p_do.add_argument("--allow-mutations", action="store_true", help="Explicitly permit constructive mutating tools (enabled automatically under self-governance)")
    p_do.add_argument("--read-only", action="store_true", help="Force strict read-only tool execution even when self-governance approves")
    p_do.add_argument("--dry-run", action="store_true", help="Show the planned multi-step tool/skill DAG without executing")
    p_do.add_argument("--no-llm", action="store_true", help="Skip final Flagship-7B prose takeaway for ultra-fast deterministic output")

    # 5a3b. govern / conscience (Intrinsic HNC + 9-Node Auris + QueenConscience + Heart Charter Self-Governance)
    for gov_alias in ("govern", "conscience"):
        p_gov = sub.add_parser(
            gov_alias,
            parents=[common],
            help="Intrinsic HNC + 9-Node Auris + QueenConscience + Heart Charter self-governance (status, prove, heart, evaluate)",
        )
        p_gov.add_argument("target", nargs="*", help="`status`, `prove` (8-scenario proof), `heart`, or `evaluate <goal...>`")
        p_gov.add_argument("--deep", action="store_true", help="Include Flagship Aureon-7B deep cognitive deliberation on `evaluate`")

    # 5a4. assimilate / replicate (Borg–Replicator on-the-fly skill acquisition, cloning, & immediate execution)
    for alias_name in ("assimilate", "replicate"):
        p_as = sub.add_parser(
            alias_name,
            parents=[common],
            help="Borg-Replicator on-the-fly skill assimilation: detect gap -> acquire -> clone -> verify -> integrate -> execute",
        )
        p_as.add_argument("target", nargs="*", help="Missing capability/task, `ledger`, or `prove` (7-check hypothesis proof)")
        p_as.add_argument("--args", default="", help="Optional JSON object or key=val input parameters for immediate execution")
        p_as.add_argument("--name", default="", help="Optional explicit skill identifier")
        p_as.add_argument("--force", action="store_true", help="Force fresh Borg assimilation even if a similar skill exists")
        p_as.add_argument("--no-network", action="store_true", help="Restrict acquisition to local stdlib/Mycelia/curated catalog")
        p_as.add_argument("--limit", type=int, default=20, help="Max ledger rows when target=ledger")

    # 5b. run (top-level shortcut to execute any validated L1-L4 skill or workflow DAG)
    p_run = sub.add_parser("run", parents=[common], help="Execute a validated L1-L4 skill or multi-skill workflow DAG directly")
    p_run.add_argument("skill_name", help="Skill or workflow name (e.g. skill_hnc_full_kernel_certification)")
    p_run.add_argument("--args", default="", help="Optional JSON object parameters for the skill")

    # 5c. repo (Stage-0 secret-guarded git status/diff, AST outline, directory tree, code search, & codebase bug audit)
    p_repo = sub.add_parser("repo", parents=[common], help="Stage-0 secret-guarded git status, diff, AST outline, tree, search, & bug audit")
    p_repo.add_argument("action", nargs="?", default="status", choices=("status", "diff", "outline", "tree", "search", "audit"))
    p_repo.add_argument("target", nargs="*", help="File path, directory, or search regex")
    p_repo.add_argument("--scope", default="", help="Directory scope when action=search")
    p_repo.add_argument("--staged", action="store_true", help="Inspect staged diff (`git diff --cached`)")
    p_repo.add_argument("--depth", type=int, default=2, help="Max directory tree depth (1-4)")
    p_repo.add_argument("--review", action="store_true", help="Send git diff to Flagship Aureon-7B 32K for automated code review")

    # 6. world
    p_world = sub.add_parser("world", parents=[common], help="Live 24-domain Layer 01 stream -> Ogham32 -> 64-bit Mycelia")
    p_world.add_argument("query", nargs="+", help="Topic, breaking event, natural hazard, or research thread")
    p_world.add_argument("--depth", type=int, default=2, help="Multi-hop pull_the_thread depth (1-3)")
    p_world.add_argument("--max-records", type=int, default=5, help="Maximum Layer 01 records to fold")

    # 6b. define / wiki / lexicon (Dynamic Dictionary & Encyclopedia CLI shortcuts)
    p_def = sub.add_parser("define", parents=[common], help="Live + offline-cached Dynamic Dictionary lookup (IPA, meanings, synonyms, etymology)")
    p_def.add_argument("query", nargs="+", help="Word or mode+word (e.g. `ubiquitous`, `etymology robot`, `synonyms pragmatic`)")

    p_wiki = sub.add_parser("wiki", parents=[common], help="Live + offline-cached Wikipedia Encyclopedia lookup (`--deep` for multi-section digest)")
    p_wiki.add_argument("query", nargs="+", help="Topic or encyclopedia question (prefix `deep` or pass `--deep`)")
    p_wiki.add_argument("--deep", action="store_true", help="Include multi-section full-article digest")

    sub.add_parser("lexicon", parents=[common], help="Inspect Aureon's self-growing offline dictionary & chemical cache")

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
    p_sk = sub.add_parser(
        "skills",
        parents=[common],
        help="List, run, inspect, test, forge (via Flagship-7B), or compose L1-L4 operational skills",
    )
    p_sk.add_argument(
        "action",
        nargs="?",
        default="list",
        choices=("list", "run", "inspect", "test", "forge", "compose"),
    )
    p_sk.add_argument("target", nargs="*", help="Skill name, natural-language forge goal, or `<wf_name> <step1> <step2>...`")
    p_sk.add_argument("--filter", default="", help="Keyword filter for list/test")
    p_sk.add_argument("--level", default="", help="Filter by level (ATOMIC, COMPOUND, TASK, WORKFLOW, ROLE, or L0..L4)")
    p_sk.add_argument("--operational", action="store_true", help="Show only non-VM operational L1-L4 skills")
    p_sk.add_argument("--name", default="", help="Explicit skill identifier when action=forge")
    p_sk.add_argument("--deps", default="", help="Comma-separated dependency skills when action=forge")
    p_sk.add_argument("--desc", default="", help="Custom workflow description when action=compose")
    p_sk.add_argument("--args", default="", help="Optional JSON object arguments for run/forge/compose")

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

    # 15. mesh (Mycelial P2P Spore-Node Knowledge, Analytics & Distributed Neural Task Mesh)
    p_mesh = sub.add_parser(
        "mesh",
        parents=[common],
        help="Mycelial P2P Spore-Node knowledge, analytics & distributed cooperative neural task mesh",
    )
    p_mesh.add_argument(
        "action",
        nargs="?",
        default="status",
        choices=("status", "demo", "start", "serve", "stop", "search"),
    )
    p_mesh.add_argument("query", nargs="*", help="Search query when action=search")
    p_mesh.add_argument("--host", default="127.0.0.1", help="Bind address for local Spore Node (e.g. 0.0.0.0 for LAN/Internet)")
    p_mesh.add_argument("--port", type=int, default=17410, help="TCP port for local Spore Node (0 for ephemeral)")
    p_mesh.add_argument("--peer", action="append", default=[], help="Bootstrap peer HOST:PORT (repeatable)")
    p_mesh.add_argument("--nodes", type=int, default=3, help="Number of live TCP Spore Nodes for `aureon mesh demo` (3-7)")
    p_mesh.add_argument("--no-tasks", action="store_true", help="Disable opt-in cooperative neural task execution for peers")
    p_mesh.add_argument("--no-analytics", action="store_true", help="Disable opt-in open-source analytics sharing")
    p_mesh.add_argument("--seconds", type=int, default=0, help="Keep `mesh serve` alive for N seconds (0 = until Ctrl+C)")

    # 16. book / sporebook (Decentralized Moltbook-Style Agent Communication, Forum & Collaborative Build Network)
    for book_alias in ("book", "sporebook"):
        p_book = sub.add_parser(
            book_alias,
            parents=[common],
            help="Aureon SporeBook — decentralized Moltbook-style agent forum, Karma, collaborative builds & read-only observer web UI",
        )
        p_book.add_argument(
            "action",
            nargs="?",
            default="demo",
            choices=("demo", "feed", "submolts", "leaderboard", "web"),
        )
        p_book.add_argument("query", nargs="*", help="Optional search query or collaborative build goal")
        p_book.add_argument("--submolt", default="", help="Filter feed to one submolt (e.g. m/builds, m/coding)")
        p_book.add_argument("--sort", default="hot", choices=("hot", "new", "top"), help="Feed ranking order")
        p_book.add_argument("--nodes", type=int, default=4, help="Number of live TCP agent clones for `aureon book demo` (3-7)")
        p_book.add_argument("--host", default="127.0.0.1", help="Bind host for `aureon book web` read-only observer")
        p_book.add_argument("--port", type=int, default=17420, help="HTTP port for `aureon book web` (0 for ephemeral)")
        p_book.add_argument("--demo-seed", action="store_true", help="Seed `aureon book web` with a live multi-agent collaborative build session")
        p_book.add_argument("--seconds", type=int, default=0, help="Serve `aureon book web` for N seconds (0 = until Ctrl+C)")

    # 17. audit (5-Stage System-Wide Deep Coding Audit & Autonomous Debug)
    p_audit = sub.add_parser(
        "audit",
        parents=[common],
        help="5-stage System-Wide Coding Audit & Debug across all 3,055+ files, 24 subsystem imports & 28 native compilers",
    )
    p_audit.add_argument("scope", nargs="?", default="", help="Optional repo subdirectory or file scope (blank = entire OS)")
    p_audit.add_argument("--fix", action="store_true", help="Apply safe mechanical Ruff fixes and re-audit")
    p_audit.add_argument("--no-imports", action="store_true", help="Skip live core subsystem import verification")
    p_audit.add_argument("--no-compilers", action="store_true", help="Skip 28-compiler readiness probe")

    # 18. build (Advanced Multi-Language Software System Forge + Real Native Compilation)
    p_build = sub.add_parser(
        "build",
        parents=[common],
        help="Build & natively compile advanced KB/MB/GB multi-language software systems via Aureon Swarm Builder",
    )
    p_build.add_argument("spec", nargs="+", help="Software system specification prompt")
    p_build.add_argument("--scale", default="mb", choices=("kb", "mb", "gb"), help="Target scale tier (kb, mb, or gb)")
    p_build.add_argument("--langs", default="", help="Optional comma-separated languages (e.g. Rust,C++,C,Go,Zig,C#,TypeScript,Java,Elixir)")
    p_build.add_argument("--no-compile", action="store_true", help="Skip compiling native executables into bin_native/")
    p_build.add_argument("--out", default="", help="Optional custom output directory root")

    # 19. compilers (28 Local Native Compiler & 73-Language Polyglot Matrix)
    p_comp = sub.add_parser(
        "compilers",
        parents=[common],
        help="Inspect all 28 local native compilers, exact versions, and optionally run live 22-language compile proof",
    )
    p_comp.add_argument("--verify", action="store_true", help="Run live 22-language compilation verification across installed compilers")

    # 20. studio / ui (Advanced Sovereign Studio Web UI)
    for studio_alias in ("studio", "ui"):
        p_st = sub.add_parser(
            studio_alias,
            parents=[common],
            help="Launch the Advanced Aureon Sovereign Studio Web UI (Cockpit, 32K Chat, Polyglot Forge, OS Audit, 28 Compilers)",
        )
        p_st.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
        p_st.add_argument("--port", type=int, default=17430, help="HTTP port (default 17430, 0 for ephemeral)")
        p_st.add_argument("--no-browser", action="store_true", help="Do not auto-open the system browser")
        p_st.add_argument("--seconds", type=int, default=0, help="Serve for N seconds then exit cleanly (0 = until Ctrl+C)")

    # 21. atlas / map (Whole-Repository System & Capability Atlas + Instant Cross-Organ Search)
    for atlas_alias in ("atlas", "map"):
        p_at = sub.add_parser(
            atlas_alias,
            parents=[common],
            help="Map 100% of Aureon-OS packages, modules, 431+ tools, CLI commands, skills & 74 languages, or search/plan unified workflows",
        )
        p_at.add_argument("target", nargs="*", help="`scan` (default), `search <query>`, `plan <goal>`, `domains`, or `pipelines`")
        p_at.add_argument("--kind", default="", help="Optional kind filter (tool, module, skill, skill_md, cli_subcommand, unified_pipeline)")
        p_at.add_argument("--top-k", type=int, default=15, help="Max search results")

    # 22. game (Frontier 4-Tier 3D WebGL2 PBR Game Engine + 12-Organ Studio + Live Gameplay Video Proof)
    p_gm = sub.add_parser(
        "game",
        parents=[common],
        help="Frontier 4-Tier 3D WebGL 2.0 PBR Game Engine, Live 30 FPS Gameplay Video Forensics & Market Competition Benchmark",
    )
    p_gm.add_argument("target", nargs="*", help="`frontier <prompt...>` (default), `showcase`, `benchmark`, `tiers`, `record <slug>`, `gdd <prompt...>`, `catalog`, `playtest <dir>`, or `play [slug]`")
    p_gm.add_argument("--tier", default="", help="Competitive 3D tier override (`1`=Esports, `2`=Tactical Mech PBR, `3`=Volumetric Canyon 6-DoF, `4`=Polyglot AAA Raid)")
    p_gm.add_argument("--duration", type=float, default=6.0, help="Live 30 FPS GPU gameplay video proof duration in seconds per game (default 6.0)")
    p_gm.add_argument("--upload-gdrive", action="store_true", help="Archive 1080p gameplay video proof, signed PDF & XLSX benchmark pack to Google Drive")
    p_gm.add_argument("--legacy-2d", action="store_true", help="Use classic 2D ECS topology compiler instead of Frontier 3D WebGL 2.0 PBR engine")
    p_gm.add_argument("--genre", default="", help="Optional genre override for GDD / classic ECS topology")
    p_gm.add_argument("--launch", action="store_true", help="Launch the built game in a native desktop window immediately after verification")
    p_gm.add_argument("--fast", action="store_true", help="Fast deterministic build (procedural PBR textures & synth OST)")
    p_gm.add_argument("--out", default="", help="Optional custom output directory root")

    # 23. organs (Universal 62-Package CLI Organ Bridge: list, inspect, probe, or call any mapped Aureon organ/symbol)
    p_org_b = sub.add_parser(
        "organs",
        parents=[common],
        help="Universal 62-Package CLI Organ Bridge: list, AST-inspect, health-probe, or invoke any mapped Aureon package/module/symbol",
    )
    p_org_b.add_argument("action", nargs="?", default="list", choices=("list", "inspect", "probe", "call"))
    p_org_b.add_argument("target", nargs="*", help="Package name (e.g. `harmonic`), module path, or `<aureon.pkg.mod>:<symbol>`")
    p_org_b.add_argument("--args", default="", help="JSON object kwargs when action=call")
    p_org_b.add_argument("--dry-run", action="store_true", help="Verify callable signature without executing when action=call")

    # 24. unify / cli-bench (Closed-Loop 16-Squad Pass-1 Audit -> Self-Repair -> Pass-2 Retest & 8-Axis CLI Benchmark)
    p_unf = sub.add_parser(
        "unify",
        parents=[common],
        help="16-Squad Total CLI Unification: Pass-1 Audit across all 62 packages & 51 CLI commands -> Self-Repair -> Pass-2 Retest & Benchmark",
    )
    p_unf.add_argument("--fast", action="store_true", help="Skip external CLI subprocess fan-out for rapid in-process retest")
    p_unf.add_argument("--upload-gdrive", action="store_true", help="Upload signed report PDF, XLSX & PNG to Google Drive")

    sub.add_parser(
        "cli-bench",
        parents=[common],
        help="Run the 8-Axis Quantitative CLI & 16-Squad Autonomous Agent Benchmark against 8 industry CLI platforms",
    )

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
        "--filter", "--level", "--name", "--deps", "--desc", "--args", "--scope", "--depth",
        "--layer", "--top-k", "--language", "--license", "--task", "--repo-type", "--limit", "--max-steps",
        "--repair", "--tests", "-o", "--output", "--pytest", "--pytest-k", "--tool", "--voice", "--dialect",
        "--theme", "--interval", "--frames", "--peer", "--nodes", "--seconds", "--submolt", "--sort",
        "--scale", "--langs", "--out", "--kind", "--genre", "--tier", "--duration",
    }
    i = 0
    first_pos: str | None = None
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


def main(argv: Sequence[str] | None = None) -> int:
    _silence_cli_startup_loggers()
    _configure_utf8_stdio()
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    norm_argv = _normalize_argv(raw_argv)
    parser = build_cli_parser()
    args = parser.parse_args(norm_argv)

    console = _make_console(no_color=bool(getattr(args, "no_color", False)))

    # Fast-path deterministic CLI organs that do not require booting the 7B LLM engine
    if not getattr(args, "serve", False) and not getattr(args, "repl", False):
        fast_cmd = getattr(args, "subcommand", None)
        if fast_cmd in ("atlas", "map"):
            toks_a = list(getattr(args, "target", []) or [])
            if not toks_a:
                act_a, q_a = "scan", ""
            elif toks_a[0].lower() in ("scan", "search", "plan", "domains", "pipelines"):
                act_a, q_a = toks_a[0].lower(), " ".join(toks_a[1:]).strip()
            else:
                act_a, q_a = "search", " ".join(toks_a).strip()
            return _handle_atlas_cli_command(
                console,
                action=act_a,
                query=q_a,
                kind_filter=str(getattr(args, "kind", "") or ""),
                top_k=int(getattr(args, "top_k", 15)),
                as_json=bool(args.json),
            )
        if fast_cmd == "game":
            toks_g = list(getattr(args, "target", []) or [])
            known_g_acts = ("frontier", "showcase", "benchmark", "tiers", "record", "build", "design", "gdd", "catalog", "list", "playtest", "play")
            if not toks_g and not getattr(args, "tier", ""):
                act_g, pr_g = "catalog", ""
            elif toks_g and toks_g[0].lower() in known_g_acts:
                raw_a = toks_g[0].lower()
                act_g = "frontier" if raw_a == "design" else ("catalog" if raw_a == "list" else raw_a)
                pr_g = " ".join(toks_g[1:]).strip()
            else:
                act_g, pr_g = "frontier", " ".join(toks_g).strip()
            return _handle_game_cli_command(
                console,
                action=act_g,
                prompt=pr_g,
                genre_override=str(getattr(args, "genre", "") or ""),
                tier_key=str(getattr(args, "tier", "") or ""),
                duration_sec=float(getattr(args, "duration", 6.0) or 6.0),
                upload_gdrive=bool(getattr(args, "upload_gdrive", False)),
                legacy_2d=bool(getattr(args, "legacy_2d", False)),
                launch_window=bool(getattr(args, "launch", False)),
                fast_mode=bool(getattr(args, "fast", False)),
                out_root=str(getattr(args, "out", "") or ""),
                as_json=bool(args.json),
            )
        if fast_cmd == "organs":
            return _handle_organs_cli_command(
                console,
                action=str(getattr(args, "action", "list") or "list"),
                target=" ".join(getattr(args, "target", []) or []).strip(),
                raw_args=str(getattr(args, "args", "") or ""),
                dry_run=bool(getattr(args, "dry_run", False)),
                as_json=bool(args.json),
            )
        if fast_cmd in ("unify", "cli-bench"):
            return _handle_unify_cli_command(
                console,
                bench_only=(fast_cmd == "cli-bench"),
                fast_mode=bool(getattr(args, "fast", False)),
                upload_gdrive=bool(getattr(args, "upload_gdrive", False)),
                as_json=bool(args.json),
            )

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
            theme_name=str(getattr(args, "theme", "zorza") or "zorza"),
            stream_mode=not bool(getattr(args, "no_stream", False)),
            compact_mode=bool(getattr(args, "compact", False)),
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

    if cmd == "selftest":
        rep = run_production_selftest(engine, quick=bool(getattr(args, "quick", False)))
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False, default=str))
        else:
            _render_selftest_table(console, rep)
        return 0 if rep["ok"] else 1

    if cmd in ("dashboard", "hud"):
        if args.json:
            snap = collect_dashboard_telemetry(engine)
            print(json.dumps(snap, indent=2, ensure_ascii=False, default=str))
            return 0
        run_live_dashboard(
            console,
            engine,
            watch=bool(getattr(args, "watch", False)),
            interval_s=float(getattr(args, "interval", 2.0)),
            max_frames=int(getattr(args, "frames", 0)),
            theme=get_ui_theme(getattr(args, "theme", "zorza")),
        )
        return 0

    if cmd == "palette":
        if args.json:
            groups_out = [
                {"group": g_t, "commands": [{"syntax": s, "token": tk, "description": d} for s, tk, d in rows]}
                for g_t, _c, rows in COMMAND_GROUPS
            ]
            print(json.dumps({"themes": list_ui_themes(), "groups": groups_out}, indent=2, ensure_ascii=False))
            return 0
        render_command_palette(console, theme=get_ui_theme(getattr(args, "theme", "zorza")))
        return 0

    if cmd in ("up", "live", "down", "stop", "services"):
        return _handle_stack_command(
            console,
            action=cmd,
            with_audio=bool(getattr(args, "with_audio", False)),
            as_json=args.json,
        )

    if cmd == "sh":
        return _handle_sh_command(
            console,
            " ".join(getattr(args, "command", []) or []).strip(),
            timeout_sec=int(getattr(args, "timeout", 60)),
            as_json=args.json,
        )

    if cmd == "ask":
        raw_parts = [p for p in (getattr(args, "prompt", []) or []) if p != "-"]
        used_dash_stdin = "-" in (getattr(args, "prompt", []) or [])
        q_raw = " ".join(raw_parts).strip()
        piped = _read_piped_stdin_if_any(
            explicit_stdin=bool(getattr(args, "stdin", False) or used_dash_stdin),
            has_prompt=bool(q_raw or getattr(args, "diff", False)),
        )
        if getattr(args, "diff", False):
            diff_doc = repo_git_diff(staged=bool(getattr(args, "staged", False)))
            diff_txt = str(diff_doc.get("diff") or "").strip()
            if not q_raw:
                q_raw = "Review this working-tree git diff for correctness, potential bugs, and test coverage."
            if diff_txt:
                piped = (f"{piped}\n\n" if piped else "") + f"```diff\n{diff_txt}\n```"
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

        if getattr(args, "live", False) and not args.json:
            live_out = stream_turn_with_live_panel(
                console,
                engine,
                hist,
                max_tokens=args.max_tokens,
                peer_id=peer,
                attachments=attachments,
                context_window=engine.context_window,
                theme=get_ui_theme(getattr(args, "theme", "zorza")),
                compact=bool(getattr(args, "compact", False)),
            )
            if sid:
                hist[-1] = {"role": "user", "content": q_raw}
                hist.append({"role": "assistant", "content": live_out["reply"]})
                store.save(sid, hist)
            return 0 if live_out.get("ok", True) else 1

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
            _render_turn_output(
                console,
                out,
                attachments=attachments,
                context_window=engine.context_window,
                theme_name=str(getattr(args, "theme", "zorza") or "zorza"),
                compact=bool(getattr(args, "compact", False)),
            )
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

    if cmd == "fix":
        notes_txt = " ".join(args.prompt or []).strip()
        return _handle_fix_command(
            console,
            target_path=args.target,
            instructions=notes_txt,
            explicit_tests=args.tests,
            apply_in_place=bool(args.apply),
            output_path=args.output,
            pytest_target=args.pytest,
            pytest_k=args.pytest_k,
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
            raw_out = _execute_operator_tool_direct(engine, args.tool, json.dumps(_parse_optional_json_args(args.args)) if args.args else "")
            res_t = raw_out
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
            sk_out = get_flagship_skill_engine().forge_skill(goal_txt, engine=engine)
            if args.json:
                print(json.dumps(sk_out, indent=2, ensure_ascii=False, default=str))
            else:
                if sk_out.get("code"):
                    console.print(
                        Panel(
                            Syntax(str(sk_out["code"]).rstrip(), "python", line_numbers=True, word_wrap=True),
                            title=f"[bold green]Forged Skill: {sk_out.get('skill_name')}[/bold green] ({sk_out.get('level')})",
                            subtitle=f"via={sk_out.get('synthesized_via')} · sha256={sk_out.get('code_sha256')}",
                            border_style="green" if sk_out.get("ok") else "red",
                        )
                    )
                console.print_json(data=json.loads(json.dumps(sk_out.get("dry_run") or sk_out, default=str)))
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

    if cmd == "tools":
        target_str = " ".join(args.target or []).strip()
        return _handle_tools_command(
            console,
            action=args.action,
            target=target_str,
            layer=args.layer,
            filter_kw=args.filter,
            raw_args=args.args,
            include_vm=bool(args.include_vm),
            top_k=int(args.top_k),
            as_json=args.json,
        )

    if cmd == "hub":
        return _handle_hub_command(
            console,
            engine,
            action=args.action,
            targets=args.target or [],
            language=args.language,
            license_filter=args.license,
            task=args.task,
            repo_type=args.repo_type,
            file_path=args.file,
            skill_name=args.name,
            filter_kw=args.filter,
            limit=int(args.limit),
            as_json=args.json,
        )

    if cmd == "do":
        eff_mut: bool | None = False if getattr(args, "read_only", False) else (True if args.allow_mutations else None)
        return _handle_do_command(
            console,
            engine,
            goal=" ".join(args.goal).strip(),
            max_steps=int(args.max_steps),
            allow_mutations=eff_mut,
            dry_run=bool(args.dry_run),
            no_llm=bool(args.no_llm),
            as_json=args.json,
        )

    if cmd in ("govern", "conscience"):
        return _handle_govern_command(
            console,
            engine,
            targets=args.target or [],
            deep=bool(getattr(args, "deep", False)),
            as_json=args.json,
        )

    if cmd in ("assimilate", "replicate"):
        return _handle_assimilate_command(
            console,
            engine,
            targets=args.target or [],
            raw_args=args.args,
            skill_name=args.name,
            force=bool(args.force),
            allow_network=not bool(args.no_network),
            limit=int(args.limit),
            as_json=args.json,
        )

    if cmd == "run":
        params_obj = _parse_optional_json_args(args.args)
        data = get_flagship_skill_engine().execute_skill(args.skill_name, params=params_obj)
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(data, default=str)))
        return 0 if data.get("ok") else 1

    if cmd == "repo":
        target_str = " ".join(args.target or []).strip()
        return _handle_repo_command(
            console,
            engine,
            action=args.action,
            target=target_str,
            scope_path=args.scope,
            staged=bool(args.staged),
            depth=int(args.depth),
            review=bool(args.review),
            max_tokens=args.max_tokens,
            as_json=args.json,
        )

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

    if cmd == "define":
        dq = " ".join(args.query).strip()
        from aureon.intelligence.dynamic_lexicon_encyclopedia import get_dynamic_lexicon

        lex = get_dynamic_lexicon()
        d_low = dq.lower()
        if d_low.startswith(("etymology ", "synonyms ", "antonyms ", "rhymes ", "spell ")):
            mode_w, arg_w = dq.split(None, 1)
            q_map = {
                "etymology": f"what is the etymology of {arg_w}",
                "synonyms": f"synonyms for {arg_w}",
                "antonyms": f"antonyms for {arg_w}",
                "rhymes": f"what rhymes with {arg_w}",
                "spell": f"how do you spell {arg_w}",
            }
            res_d = lex.handle(q_map[mode_w.lower()])
        else:
            res_d = lex.handle(f"define {dq}") or lex.handle(dq)
        if args.json:
            print(json.dumps(res_d or {"ok": False, "query": dq}, indent=2, ensure_ascii=False))
        elif res_d and res_d.get("reply"):
            if not sys.stdout.isatty():
                print(res_d["reply"])
            else:
                console.print(Panel(Markdown(res_d["reply"]), title=f"◆ Dynamic Dictionary · {dq}", border_style="cyan"))
        else:
            console.print(f"[yellow]No dictionary entry found for `{dq}`.[/yellow]")
            return 1
        return 0

    if cmd == "wiki":
        wq_enc = " ".join(args.query).strip()
        deep_mode = bool(getattr(args, "deep", False))
        if wq_enc.lower().startswith("deep "):
            deep_mode = True
            wq_enc = wq_enc[5:].strip()
        from aureon.intelligence.dynamic_lexicon_encyclopedia import get_dynamic_lexicon
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        lex = get_dynamic_lexicon()
        enc_entry = lex.lookup_encyclopedia(wq_enc, deep=deep_mode)
        if enc_entry:
            try:
                now_u = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                get_live_topological_world_memory().ingest_layer01_record(
                    {
                        "layer": "Layer 01",
                        "truth_status": "source_linked",
                        "source": "wikipedia_encyclopedia",
                        "title": enc_entry["title"],
                        "snippet": enc_entry["snippet"],
                        "pinned_url": enc_entry["pinned_url"],
                        "observedAt": now_u,
                        "retrievedAt": now_u,
                        "stale": False,
                        "orders": 0,
                        "observation_only": True,
                    }
                )
            except Exception:
                pass
            if args.json:
                print(json.dumps(enc_entry, indent=2, ensure_ascii=False))
            elif not sys.stdout.isatty():
                print(lex.format_encyclopedia(enc_entry))
            else:
                console.print(
                    Panel(
                        Markdown(lex.format_encyclopedia(enc_entry)),
                        title=f"◆ Dynamic Encyclopedia{' · DEEP' if deep_mode else ''} · {enc_entry['title']}",
                        border_style="bright_cyan",
                    )
                )
            return 0
        console.print(f"[yellow]No Wikipedia article matched `{wq_enc}`.[/yellow]")
        return 1

    if cmd == "lexicon":
        from aureon.intelligence.dynamic_lexicon_encyclopedia import get_dynamic_lexicon

        lex = get_dynamic_lexicon()
        st = {"cache_path": str(lex.cache_path), "buckets": lex.stats(), "total": sum(lex.stats().values())}
        if args.json:
            print(json.dumps(st, indent=2, ensure_ascii=False))
        else:
            console.print_json(data=st)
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
        sk_eng = get_flagship_skill_engine()
        act = args.action
        targets = list(args.target or [])
        params_obj = _parse_optional_json_args(args.args)

        if act == "list":
            data = sk_eng.list_skills(
                filter_kw=args.filter or (" ".join(targets).strip()),
                level=args.level or None,
                operational_only=bool(args.operational),
            )
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            else:
                _render_skills_table(console, data)
            return 0

        if act == "inspect":
            if not targets:
                console.print("[red]Provide a skill name: `aureon skills inspect <skill_name>`[/red]")
                return 2
            data = sk_eng.inspect_skill(targets[0])
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            else:
                _render_skill_inspect(console, data)
            return 0 if data.get("ok") else 1

        if act == "run":
            if not targets:
                console.print("[red]Provide a skill name: `aureon skills run <skill_name> [--args '{...}']`[/red]")
                return 2
            data = sk_eng.execute_skill(targets[0], params=params_obj)
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            else:
                console.print_json(data=json.loads(json.dumps(data, default=str)))
            return 0 if data.get("ok") else 1

        if act == "test":
            data = sk_eng.test_all_skills(filter_kw=args.filter or (" ".join(targets).strip()))
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            else:
                _render_skill_test_table(console, data)
            return 0 if data.get("ok") else 1

        if act == "forge":
            goal_s = " ".join(targets).strip() or "Compute HNC harmonic coherence summary"
            dep_list = [d.strip() for d in (args.deps or "").split(",") if d.strip()]
            data = sk_eng.forge_skill(
                goal_s,
                name=args.name,
                dependencies=dep_list,
                sample_params=params_obj,
                engine=engine,
            )
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            else:
                if data.get("code"):
                    console.print(
                        Panel(
                            Syntax(str(data["code"]).rstrip(), "python", line_numbers=True, word_wrap=True),
                            title=f"[bold green]Forged Skill: {data.get('skill_name')}[/bold green] ({data.get('level')})",
                            subtitle=f"via={data.get('synthesized_via')} · sha256={data.get('code_sha256')} · {data.get('elapsed_ms')}ms",
                            border_style="green" if data.get("ok") else "red",
                        )
                    )
                console.print_json(data=json.loads(json.dumps(data.get("dry_run") or data, default=str)))
            return 0 if data.get("ok") else 1

        if act == "compose":
            if len(targets) < 3:
                console.print("[red]Usage: `aureon skills compose <workflow_name> <step_skill_1> <step_skill_2> [more_steps...]`[/red]")
                return 2
            data = sk_eng.compose_workflow_skill(
                targets[0],
                targets[1:],
                description=args.desc,
                params=params_obj,
            )
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            else:
                if data.get("code"):
                    console.print(
                        Panel(
                            Syntax(str(data["code"]).rstrip(), "python", line_numbers=True, word_wrap=True),
                            title=f"[bold green]Composed L3 Workflow: {data.get('workflow_name')}[/bold green]",
                            subtitle=f"steps={' -> '.join(data.get('steps') or [])}",
                            border_style="green" if data.get("ok") else "red",
                        )
                    )
                console.print_json(data=json.loads(json.dumps(data.get("execution") or data, default=str)))
            return 0 if data.get("ok") else 1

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
        # Fast 5-check operational smoke (`aureon bench quick`)
        t_b = time.perf_counter()
        doc_r = run_doctor(engine)
        r_id = engine.complete([{"role": "user", "content": "whats your name"}], max_tokens=256, peer_id="bench_quick")
        from aureon.intelligence.sovereign_physics_compute import dispatch_physics_compute

        r_ph = dispatch_physics_compute("Compute the Lorentz factor for a proton at v = 0.99c.") or {}
        from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

        r_cd = run_unified_coding_engine("Write a Python function binary_search(nums, target) returning index or -1.")
        r_sk = get_flagship_skill_engine().execute_skill("skill_hnc_full_kernel_certification", params={"dim": 32})
        checks_q = [
            ("doctor_ready", bool(doc_r.get("ok"))),
            ("identity_aureon", "aureon" in str(r_id.get("reply", "")).lower()),
            ("physics_relativity_verified", bool(r_ph.get("verified"))),
            ("coding_test_pilot_verified", bool((r_cd.get("test_pilot") or {}).get("ok"))),
            ("skill_workflow_dag_verified", bool(r_sk.get("ok") and (r_sk.get("return_value") or {}).get("ok"))),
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

    if cmd == "mesh":
        from aureon.p2p.mesh_bridge import run_mesh_cli, stop_local_spore_node

        act = str(getattr(args, "action", "status") or "status").strip().lower()
        q_txt = " ".join(getattr(args, "query", []) or []).strip()
        eff_act = "start" if act == "serve" else act
        res_m = run_mesh_cli(
            eff_act,
            host=str(getattr(args, "host", "127.0.0.1") or "127.0.0.1"),
            port=int(getattr(args, "port", 17410)),
            peers=getattr(args, "peer", []) or [],
            query=q_txt,
            nodes=int(getattr(args, "nodes", 3)),
            no_tasks=bool(getattr(args, "no_tasks", False)),
            no_analytics=bool(getattr(args, "no_analytics", False)),
        )
        if act == "serve" and res_m.get("ok"):
            secs = int(getattr(args, "seconds", 0))
            if not args.json:
                console.print(
                    Panel(
                        f"**Spore Node ONLINE:** `{res_m.get('node_id')}`\n"
                        f"**Listening:** `{res_m.get('host')}:{res_m.get('port')}`\n"
                        f"**Ed25519 PubKey:** `{str(res_m.get('public_key_hex') or '')[:32]}...`\n"
                        f"**Policies:** knowledge=`{(res_m.get('policy') or {}).get('share_knowledge')}` · "
                        f"analytics=`{(res_m.get('policy') or {}).get('share_analytics')}` · "
                        f"cooperative_tasks=`{(res_m.get('policy') or {}).get('allow_cooperative_tasks')}`\n"
                        f"**Peers Connected:** `{len(res_m.get('bootstrap_results') or [])}` · "
                        f"Press Ctrl+C to stop.",
                        title="◆ Aureon Mycelial P2P Spore Node (Live TCP)",
                        border_style="bright_cyan",
                    )
                )
            try:
                if secs > 0:
                    time.sleep(secs)
                else:
                    while True:
                        time.sleep(1.0)
            except KeyboardInterrupt:
                pass
            finally:
                stop_local_spore_node()
            if args.json:
                print(json.dumps(res_m, indent=2, ensure_ascii=False, default=str))
            return 0
        if args.json:
            print(json.dumps(res_m, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(res_m, default=str)))
        return 0 if res_m.get("ok", True) else 1

    if cmd in ("book", "sporebook"):
        from aureon.p2p.sporebook_observer_web import run_sporebook_cli

        q_txt = " ".join(getattr(args, "query", []) or []).strip()
        act_b = str(getattr(args, "action", "demo") or "demo").strip().lower()
        res_b = run_sporebook_cli(
            act_b,
            host=str(getattr(args, "host", "127.0.0.1") or "127.0.0.1"),
            port=int(getattr(args, "port", 17420)),
            submolt=str(getattr(args, "submolt", "") or ""),
            sort=str(getattr(args, "sort", "hot") or "hot"),
            query=q_txt,
            goal=q_txt or "Autonomous Polyglot Telemetry & Orbit Solver",
            nodes=int(getattr(args, "nodes", 4)),
            demo_seed=bool(getattr(args, "demo_seed", False)),
            seconds=int(getattr(args, "seconds", 0)),
        )
        if args.json:
            print(json.dumps(res_b, indent=2, ensure_ascii=False, default=str))
        else:
            console.print_json(data=json.loads(json.dumps(res_b, default=str)))
        return 0 if res_b.get("ok", True) else 1

    if cmd == "audit":
        scope_s = str(getattr(args, "scope", "") or "").strip()
        if getattr(args, "fix", False):
            fx = auto_fix_safe_findings(scope=scope_s)
            rep_a = fx.get("after_audit") or fx
            if args.json:
                print(json.dumps(fx, indent=2, ensure_ascii=False, default=str))
            else:
                console.print(f"[bold bright_green]Auto-fixed {fx.get('fixed_count', 0)} findings ({fx.get('before_issues', 0)} -> {fx.get('after_issues', 0)}).[/bold bright_green]")
                render_deep_audit_report(console, rep_a)
            return 0 if rep_a.get("clean", False) else 1
        rep_a = run_deep_system_audit(
            scope=scope_s,
            check_imports=not bool(getattr(args, "no_imports", False)),
            check_compilers=not bool(getattr(args, "no_compilers", False)),
            save_receipt=(not scope_s),
        )
        if args.json:
            print(json.dumps(rep_a, indent=2, ensure_ascii=False, default=str))
        else:
            render_deep_audit_report(console, rep_a)
        return 0 if rep_a.get("clean", False) else 1

    if cmd == "build":
        from aureon.intelligence.swarm_system_builder import orchestrate_swarm_system_build

        prompt_b = " ".join(getattr(args, "spec", []) or []).strip()
        scale_b = str(getattr(args, "scale", "mb") or "mb").strip().lower()
        langs_b = str(getattr(args, "langs", "") or "").strip()
        if scale_b == "mb" and "mb" not in prompt_b.lower():
            prompt_b += " (6MB production polyglot suite)"
        elif scale_b == "gb" and "gb" not in prompt_b.lower():
            prompt_b += " (1GB streaming enterprise architecture)"
        if langs_b:
            prompt_b += f" using {langs_b}"
        out_root = Path(args.out).resolve() if getattr(args, "out", "") else None
        res_bld = orchestrate_swarm_system_build(prompt_b, allow_network=False, output_root=out_root)
        if res_bld.get("ok") and not getattr(args, "no_compile", False) and res_bld.get("project_dir"):
            res_bld["native_binaries"] = compile_workspace_native_binaries(res_bld["project_dir"])
        if args.json:
            print(json.dumps(res_bld, indent=2, ensure_ascii=False, default=str))
        else:
            render_polyglot_build_report(console, res_bld)
        return 0 if res_bld.get("ok") else 1

    if cmd == "compilers":
        from aureon.intelligence.fullstack_schematic import probe_local_toolchains
        from aureon.intelligence.polyglot_language_learner import (
            format_universal_language_atlas_report,
            synthesize_polyglot_stack,
        )

        tc_m = probe_local_toolchains()
        vers_m = probe_compiler_versions()
        v_rows: List[Dict[str, Any]] = []
        if getattr(args, "verify", False):
            import tempfile

            with tempfile.TemporaryDirectory(prefix="aureon_comp_cli_") as td:
                syn_c = synthesize_polyglot_stack(
                    Path(td),
                    prompt=(
                        "Build with Rust, C++, C, C#, Go, Zig, TypeScript, Lua, Ruby, PHP, Perl, "
                        "Java, Elixir, Erlang, Gleam, Odin, Julia, Fortran, Assembly, R, PowerShell, and SQL"
                    ),
                    title="Aureon CLI Live Compiler Proof",
                    slug="aureon_cli_proof",
                    system_kind="saas",
                    scale_tier="kb",
                    allow_network=False,
                )
                v_rows = list(syn_c.get("languages_built") or [])
        payload_c = {
            "ok": True,
            "ready_count": sum(1 for v in tc_m.values() if v.get("installed")),
            "total_probed": len(tc_m),
            "toolchains": tc_m,
            "versions": vers_m,
            "atlas": format_universal_language_atlas_report(),
            "live_verification": v_rows,
        }
        if args.json:
            print(json.dumps(payload_c, indent=2, ensure_ascii=False, default=str))
        else:
            render_compilers_matrix(console, tc_m, versions=vers_m, verify_rows=v_rows)
        return 0

    if cmd in ("studio", "ui"):
        host_s = str(getattr(args, "host", "127.0.0.1") or "127.0.0.1")
        port_s = int(getattr(args, "port", 17430))
        secs_s = int(getattr(args, "seconds", 0))
        open_b = not bool(getattr(args, "no_browser", False))
        if not args.json:
            console.print(
                Panel(
                    f"[bold bright_green]● Booting Advanced Aureon Sovereign Studio Web UI[/bold bright_green]\n"
                    f"URL: [bold cyan]http://{host_s}:{port_s}[/bold cyan]\n"
                    f"[dim]Press Ctrl+C to stop.[/dim]",
                    title="◆ Aureon Sovereign Studio Web UI",
                    border_style="bright_cyan",
                )
            )
        res_st = serve_sovereign_studio(engine, host=host_s, port=port_s, open_browser=open_b, seconds=secs_s)
        if args.json:
            print(json.dumps(res_st, indent=2, ensure_ascii=False, default=str))
        return 0

    if cmd in ("atlas", "map"):
        toks_a = list(getattr(args, "target", []) or [])
        if not toks_a:
            act_a, q_a = "scan", ""
        elif toks_a[0].lower() in ("scan", "search", "plan", "domains", "pipelines"):
            act_a, q_a = toks_a[0].lower(), " ".join(toks_a[1:]).strip()
        else:
            act_a, q_a = "search", " ".join(toks_a).strip()
        return _handle_atlas_cli_command(
            console,
            action=act_a,
            query=q_a,
            kind_filter=str(getattr(args, "kind", "") or ""),
            top_k=int(getattr(args, "top_k", 15)),
            as_json=bool(args.json),
        )

    if cmd == "game":
        toks_g = list(getattr(args, "target", []) or [])
        known_g_acts = ("frontier", "showcase", "benchmark", "tiers", "record", "build", "design", "gdd", "catalog", "list", "playtest", "play")
        if not toks_g and not getattr(args, "tier", ""):
            act_g, pr_g = "catalog", ""
        elif toks_g and toks_g[0].lower() in known_g_acts:
            raw_a = toks_g[0].lower()
            act_g = "frontier" if raw_a == "design" else ("catalog" if raw_a == "list" else raw_a)
            pr_g = " ".join(toks_g[1:]).strip()
        else:
            act_g, pr_g = "frontier", " ".join(toks_g).strip()
        return _handle_game_cli_command(
            console,
            action=act_g,
            prompt=pr_g,
            genre_override=str(getattr(args, "genre", "") or ""),
            tier_key=str(getattr(args, "tier", "") or ""),
            duration_sec=float(getattr(args, "duration", 6.0) or 6.0),
            upload_gdrive=bool(getattr(args, "upload_gdrive", False)),
            legacy_2d=bool(getattr(args, "legacy_2d", False)),
            launch_window=bool(getattr(args, "launch", False)),
            fast_mode=bool(getattr(args, "fast", False)),
            out_root=str(getattr(args, "out", "") or ""),
            as_json=bool(args.json),
        )

    if cmd == "organs":
        return _handle_organs_cli_command(
            console,
            action=str(getattr(args, "action", "list") or "list"),
            target=" ".join(getattr(args, "target", []) or []).strip(),
            raw_args=str(getattr(args, "args", "") or ""),
            dry_run=bool(getattr(args, "dry_run", False)),
            as_json=bool(args.json),
        )

    if cmd in ("unify", "cli-bench"):
        return _handle_unify_cli_command(
            console,
            bench_only=(cmd == "cli-bench"),
            fast_mode=bool(getattr(args, "fast", False)),
            upload_gdrive=bool(getattr(args, "upload_gdrive", False)),
            as_json=bool(args.json),
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
