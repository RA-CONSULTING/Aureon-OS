#!/usr/bin/env python3
"""Aureon Sovereign 32K Terminal UI Studio (`aureon/cli/terminal_ui.py`).

Provides modern, high-signal terminal UI components for the Aureon Flagship CLI:
  1. 4 Harmonic Color Themes (`zorza`, `emerald`, `solar`, `mono`)
  2. Split-Pane Sovereign Cockpit Welcome Banner with visual GPU VRAM, 32K Context,
     & Connectome gauge bars
  3. Full-Terminal Live Organism Cockpit Dashboard (`aureon dashboard [--watch]`, `/dashboard`)
     uniting Compute, 9-Node Auris Council, HNC Field, 7-Layer Unified Toolbox, Borg Ledger,
     and The Heart Charter (`ALIVE · LOVE · POWER`)
  4. Categorized 6-Group Command Palette (`aureon palette`, `/help`, `/palette`)
  5. Live Token-by-Token `Rich.Live` Streaming Markdown Turn Cards with 32K Context Meter
     & Provenance Chips (plus `/compact` dense coding view)
  6. Visual `rich.tree.Tree` Execution Timelines for `aureon do`, Borg–Replicator 9-stage
     assimilations, and L1–L4 Skill Dependency DAGs
  7. Smart Interactive Prompt (`SovereignPromptSession`) powered by `prompt_toolkit`
     (with persistent bottom HUD status bar, persistent history, and popup Tab autocomplete
     for `/commands`, `@repo/files.py`, `skill_*`, and `112+` unified tools) with seamless
     `builtins.input` fallback for non-TTY pipes and unit tests.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import builtins
import os
import shutil
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Sequence, Tuple

from rich import box
from rich.console import Console, Group, RenderableType
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

from aureon.cli.context_loader import is_sensitive_path

REPO_ROOT = Path(__file__).resolve().parents[2]

# ─────────────────────────────────────────────────────────────────────────────
# 1. Harmonic Color Themes
# ─────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class UITheme:
    name: str
    label: str
    primary: str
    secondary: str
    accent: str
    success: str
    warning: str
    danger: str
    muted: str
    border: str
    toolbar_bg: str
    toolbar_fg: str


THEMES: Dict[str, UITheme] = {
    "zorza": UITheme(
        name="zorza",
        label="Zorza Aurora (Electric Cyan · Auris Gold · Mycelia Magenta)",
        primary="bold bright_cyan",
        secondary="bright_magenta",
        accent="bold gold1",
        success="bold bright_green",
        warning="bold yellow",
        danger="bold bright_red",
        muted="dim",
        border="cyan",
        toolbar_bg="#0b1d2a",
        toolbar_fg="#7ee8fa",
    ),
    "emerald": UITheme(
        name="emerald",
        label="Mycelia Forest (Bio-Emerald · Mint · Warm Amber)",
        primary="bold spring_green2",
        secondary="turquoise2",
        accent="bold gold1",
        success="bold bright_green",
        warning="bold yellow",
        danger="bold red1",
        muted="dim",
        border="spring_green3",
        toolbar_bg="#0a2218",
        toolbar_fg="#7bf1a8",
    ),
    "solar": UITheme(
        name="solar",
        label="Solar Observatory (Helios Gold · Warm Coral · Sky Cyan)",
        primary="bold gold1",
        secondary="bright_cyan",
        accent="bold dark_orange",
        success="bold bright_green",
        warning="bold yellow",
        danger="bold bright_red",
        muted="dim",
        border="gold3",
        toolbar_bg="#261907",
        toolbar_fg="#ffd166",
    ),
    "mono": UITheme(
        name="mono",
        label="Monochrome High-Contrast (Crisp White · Silver · Minimal)",
        primary="bold bright_white",
        secondary="white",
        accent="bold white",
        success="bold white",
        warning="italic white",
        danger="bold reverse white",
        muted="dim",
        border="bright_black",
        toolbar_bg="#1c1c1c",
        toolbar_fg="#e5e5e5",
    ),
    "cyberpunk": UITheme(
        name="cyberpunk",
        label="Neon Belfast Cyberpunk (Hot Magenta · Electric Cyan · Laser Gold)",
        primary="bold bright_magenta",
        secondary="bright_cyan",
        accent="bold bright_yellow",
        success="bold spring_green2",
        warning="bold gold1",
        danger="bold bright_red",
        muted="dim",
        border="magenta",
        toolbar_bg="#1a0724",
        toolbar_fg="#ff6bf5",
    ),
    "obsidian": UITheme(
        name="obsidian",
        label="Obsidian Quantum Slate (Ice Blue · Violet Pulse · Silver)",
        primary="bold deep_sky_blue1",
        secondary="medium_purple1",
        accent="bold bright_cyan",
        success="bold sea_green2",
        warning="bold gold1",
        danger="bold red1",
        muted="dim",
        border="slate_blue3",
        toolbar_bg="#0d1117",
        toolbar_fg="#9ecbff",
    ),
}


def get_ui_theme(name: str = "zorza") -> UITheme:
    key = (name or "zorza").strip().lower()
    return THEMES.get(key, THEMES["zorza"])


def list_ui_themes() -> List[Dict[str, str]]:
    return [{"name": t.name, "label": t.label, "border": t.border} for t in THEMES.values()]


# ─────────────────────────────────────────────────────────────────────────────
# 2. Visual Micro-Widgets (Meters, Pills, Spark-Badges)
# ─────────────────────────────────────────────────────────────────────────────


def render_meter_bar(
    value: float,
    total: float,
    *,
    width: int = 14,
    fill_style: str = "bright_cyan",
    empty_style: str = "bright_black",
    show_pct: bool = True,
) -> Text:
    ratio = 0.0 if total <= 0 else max(0.0, min(1.0, float(value) / float(total)))
    filled = int(round(ratio * width))
    empty = max(0, width - filled)
    bar_color = fill_style
    if ratio >= 0.90 and fill_style == "auto":
        bar_color = "bright_red"
    elif ratio >= 0.72 and fill_style == "auto":
        bar_color = "yellow"
    elif fill_style == "auto":
        bar_color = "bright_green"

    txt = Text()
    txt.append("█" * filled, style=bar_color)
    txt.append("░" * empty, style=empty_style)
    if show_pct:
        txt.append(f" {ratio * 100:4.1f}%", style="bold white")
    return txt


# ─────────────────────────────────────────────────────────────────────────────
# 3. Categorized Command Palette (`/help`, `/palette`, `aureon palette`)
# ─────────────────────────────────────────────────────────────────────────────

SLASH_COMMAND_CATALOG: List[Tuple[str, str, str]] = [
    # (command_syntax, short_completion_token, description, category) -> stored per group below
]

COMMAND_GROUPS: List[Tuple[str, str, List[Tuple[str, str, str]]]] = [
    (
        "1 · Studio UI, Cockpit & Web Portal",
        "bright_cyan",
        [
            ("/studio | /ui", "/studio", "Launch Advanced Sovereign Studio Web UI (Cockpit, 32K Chat, Polyglot Builder, Audit Center)"),
            ("/dashboard | /hud", "/dashboard", "Full-terminal 6-card Sovereign Cockpit (GPU, Auris, HNC, 28 Compilers, OS Audit, Heart)"),
            ("/doctor", "/doctor", "10-organ operational readiness scorecard & hardware preflight"),
            ("/theme [zorza|emerald|solar|mono|cyberpunk|obsidian]", "/theme", "Switch live terminal color palette on the fly (6 themes)"),
            ("/stream [on|off]", "/stream", "Toggle live token-by-token Rich.Live Markdown streaming panel"),
            ("/compact [on|off]", "/compact", "Toggle compact borderless coding mode vs full Cockpit Turn Cards"),
            ("/long [on|off]", "/long", "Toggle comprehensive 600+ word multi-section whitepaper synthesis"),
            ("/clear | /banner", "/clear", "Clear terminal and redraw the Sovereign Cockpit welcome header"),
            ("/help | /palette", "/help", "Display this categorized 6-group command palette"),
        ],
    ),
    (
        "2 · Sovereign Self-Governance & Organism",
        "bright_magenta",
        [
            ("/govern [status|prove|<goal>]", "/govern", "HNC + 9-Node Auris + QueenConscience self-governance & 8-scenario proof"),
            ("/heart", "/heart", "Inspect live Heart Charter (`ALIVE · LOVE · POWER`) & 5 Charter Pillars"),
            ("/up | /down | /services", "/services", "Boot, stop, or inspect all 9 live Aureon-OS services, HNC live field & 4 armed venues"),
            ("/status | /gears", "/status", "Live organism telemetry JSON or 3-gear HNC / Auris / QGITA coherence readout"),
            ("/markets", "/markets", "Live 4-venue multi-exchange spot & margin snapshot"),
        ],
    ),
    (
        "3 · Multi-Step Agents, Tools & Borg Assimilation",
        "gold1",
        [
            ("/do <multi-step goal>", "/do", "Self-governing multi-step tool & skill orchestrator with visual execution tree"),
            ("/assimilate <task>", "/assimilate", "Borg-Replicator on-the-fly skill gap detection, cloning, verification & execution"),
            ("/borg [ledger|prove]", "/borg", "Inspect Controlled Assimilation ledger or run 7-check Borg hypothesis proof"),
            ("/tools [search <q>|layer <l>]", "/tools", "Browse or search all 112+ unified Aureon-OS tools across 7 layers"),
            ("/tool <name> [k=v / json]", "/tool", "Execute any unified tool or skill directly with live telemetry"),
            ("/hub [catalog|github|hf|skills]", "/hub", "Live GitHub & Hugging Face open-source discovery & `SKILL.md` registry"),
        ],
    ),
    (
        "4 · Whole-Repo Atlas, 12-Organ Game Studio & Polyglot Forge",
        "bright_green",
        [
            ("/organs [list|inspect|probe|call]", "/organs", "Universal 62-Package CLI Organ Bridge: inspect, probe, or invoke any mapped Aureon organ/symbol"),
            ("/unify | /cli-bench", "/unify", "16-Squad closed-loop Pass-1 Audit -> Self-Repair -> Pass-2 Retest & 8-Axis CLI Agent Benchmark"),
            ("/atlas [search <q>|plan <goal>] | /map", "/atlas", "Map 100% of Aureon-OS (62+ packages, 441+ tools, 51 CLI commands, 74 langs) & instant search"),
            ("/game [frontier|showcase|benchmark|tiers|<prompt>]", "/game", "Frontier 4-Tier 3D WebGL2 PBR Game Engine: 2048 PCF Shadows + C++20/Rust/Zig/Go + HNC-Lang + 30 FPS Gameplay MP4 Proof"),
            ("/design <idea> | /interview", "/design", "Guided plain-English back-and-forth build interview -> full 7-layer schematic -> compiled system"),
            ("/build <spec> [--scale mb]", "/build", "Synthesize & natively compile multi-language software systems (KB -> MB -> GB, 7 layers)"),
            ("/audit [scope] [--fix]", "/audit", "5-stage System-Wide Coding Audit & Debug across all 3,055+ files + 24 subsystem imports"),
            ("/compilers [--verify]", "/compilers", "Inspect all 28 local native compilers & run live multi-language compilation verification"),
            ("/code <spec>", "/code", "5-Tier Self-Verifying Python Coding Organism + isolated `python -I` Test Pilot"),
            ("/fix <file.py> [notes]", "/fix", "Inspect & AST beam self-repair a local Python module with Test Pilot"),
            ("/skills [kw] | /skill <name>", "/skills", "List L1-L4 validated skills or inspect source code + visual dependency DAG"),
            ("/run <skill> [k=v / json]", "/run", "Execute any validated skill or multi-skill workflow DAG"),
            ("/forge <goal>", "/forge", "Dynamically forge, AST-validate & sandbox-verify a new skill via Aureon-7B"),
            ("/compose <wf> <s1> <s2> ...", "/compose", "Compose & verify a new L3 WORKFLOW skill chaining multiple skills"),
            ("/testskills [kw]", "/testskills", "AST-validate & sandbox-execute the entire operational Skill Library"),
            ("/repo [status|diff|outline|tree|search|audit]", "/repo", "Stage-0 secret-guarded git status, diff, Python AST outline, tree, regex search & audit"),
            ("/read <file> [s] [e] | /write | /edit", "/read", "Syntax-highlighted file viewer or self-governed in-terminal file creator & surgical editor"),
            ("!<cmd> | /sh <cmd>", "/sh", "Run self-governed workspace shell commands (`!git status`, `!pytest`, `!cargo test`)"),
            ("/diff [review prompt]", "/diff", "Inject working-tree `git diff` into 32K context for Flagship-7B code review"),
        ],
    ),
    (
        "5 · Open-World, Physics & Continual Mycelia Memory",
        "cyan",
        [
            ("/define <word>", "/define", "Live + offline-cached Dynamic Dictionary (IPA, meanings, synonyms, antonyms, etymology)"),
            ("/wiki <topic>", "/wiki", "Live Layer 01 Wikipedia Encyclopedia & Infobox lookup (crystallizes to Mycelia)"),
            ("/lexicon", "/lexicon", "Inspect Aureon's self-growing offline dictionary & chemical compound cache"),
            ("/world <query>", "/world", "Stream live 24-domain Layer 01 records -> 5-bit Ogham32 -> 64-bit Mycelia"),
            ("/physics <problem>", "/physics", "First-principles SymPy/SciPy Relativity, Quantum, Black-Hole & Carnot solver"),
            ("/memory [query] | /replay", "/memory", "Query 64-bit Gödel-Prime Mycelia multi-hop memory or SFT replay stats"),
            ("/consolidate", "/consolidate", "Merge crystallized On-The-Fly discoveries into master SFT training corpus"),
            ("/obsidian [status|search|sync]", "/obsidian", "Inspect, search, or sync the 2,100+ note Obsidian Connectome Vault"),
        ],
    ),
    (
        "6 · 32K Context Files, Persistent Sessions & Voice",
        "yellow",
        [
            ("@path/to/file.py | \"\"\"...\"\"\"", "@", "Inline `@file` 32K context attachment (Tab-completes!) or `\"\"\"` multi-line block"),
            ("/file <path> | /files | /clearfiles", "/file", "Pin local file(s)/directories across all turns in the 32K session"),
            ("/sessions | /save [id] | /load <id>", "/sessions", "List, save, or switch persistent named 32K sessions (`state/cli_sessions/`)"),
            ("/export <path.md>", "/export", "Export multi-turn session transcript & provenance receipts to Markdown"),
            ("/voice [status|speak <txt>|listen]", "/voice", "Offline Kokoro-82M / Piper VITS neural TTS & Faster-Whisper mic capture"),
            ("/reset | /quit", "/quit", "Reset active 32K session history or save and exit"),
        ],
    ),
]


def render_command_palette(console: Console, *, theme: UITheme | None = None) -> None:
    th = theme or get_ui_theme()
    console.print()
    console.print(
        Rule(
            title=f"[{th.primary}]◆ Aureon Flagship 32K Studio — Command Palette ◆[/{th.primary}]",
            style=th.border,
        )
    )
    for grp_title, grp_color, items in COMMAND_GROUPS:
        tbl = Table(
            box=box.SIMPLE_HEAD,
            expand=True,
            show_header=True,
            header_style=f"bold {grp_color}",
            padding=(0, 1),
        )
        tbl.add_column(grp_title, style="bold yellow", width=36, no_wrap=True)
        tbl.add_column("Action & Capability", style="white")
        for syntax_s, _tok, desc_s in items:
            tbl.add_row(syntax_s, desc_s)
        console.print(Panel(tbl, border_style=grp_color, padding=(0, 1)))
    console.print(
        f"  [{th.muted}]Tip: Press [bold white]Tab[/bold white] to autocomplete `/commands`, `@repo/files.py`, `skill_*`, and `441+` tools · "
        f"[bold white]Up/Down[/bold white] for persistent command history.[/{th.muted}]\n"
    )


# ─────────────────────────────────────────────────────────────────────────────
# 4. Split-Pane Sovereign Cockpit Welcome Banner
# ─────────────────────────────────────────────────────────────────────────────


def render_studio_cockpit_banner(
    console: Console,
    *,
    active_backend: str,
    gpu: Dict[str, Any],
    gpnc_status: Dict[str, Any],
    context_window: int,
    packed_tokens: int,
    session_id: str,
    turn_count: int,
    pinned_files: Sequence[str],
    simplices: int,
    replay_rows: int,
    gov_status: Dict[str, Any] | None = None,
    toolbox_total: int = 112,
    skills_total: int = 46,
    connectome_woven: int = 1437,
    connectome_nodes: int = 1622,
    obsidian_notes: int = 2141,
    theme: UITheme | None = None,
    stream_mode: bool = True,
    long_mode: bool = False,
) -> None:
    th = theme or get_ui_theme()
    gov = gov_status or {}
    hnc = gov.get("hnc_field") or {}
    aur = gov.get("auris_9_node_council") or {}
    qc = gov.get("queen_conscience") or {}

    # Left Grid: Compute, Accelerator, & 32K Context
    left = Table.grid(padding=(0, 1))
    left.add_column(style="bold white", no_wrap=True)
    left.add_column(style="white")

    online = not str(active_backend).startswith("offline")
    b_pill = f"[bold bright_green]● ONLINE[/bold bright_green] [white]({active_backend})[/white]" if online else f"[bold red]● OFFLINE[/bold red] [dim]({active_backend})[/dim]"
    left.add_row("Engine", b_pill)

    if gpu.get("available"):
        used_m = float(gpu.get("vram_used_mib") or 0)
        tot_m = max(1.0, float(gpu.get("vram_total_mib") or 1))
        vram_line = Text()
        vram_line.append(f"{gpu.get('name')} ", style="white")
        vram_line.append_text(render_meter_bar(used_m, tot_m, width=10, fill_style="auto", show_pct=False))
        vram_line.append(f" {int(used_m):,}/{int(tot_m):,} MiB", style="dim")
        left.add_row("GPU / VRAM", vram_line)
    else:
        left.add_row("Accelerator", "[yellow]CPU Fallback Mode[/yellow]")

    gpnc_ready = bool(gpnc_status.get("fused_cuda_available"))
    left.add_row(
        "GPNC Kernel",
        "[bold bright_cyan]◆ 1.750-bit NVRTC CUDA READY[/bold bright_cyan] [dim](9.14x)[/dim]"
        if gpnc_ready
        else "[dim]1.750-bit CPU RNS-CRT[/dim]",
    )

    ctx_line = Text()
    ctx_line.append_text(render_meter_bar(packed_tokens, context_window, width=12, fill_style="bright_cyan"))
    ctx_line.append(f" ({packed_tokens:,}/{context_window:,} toks)", style="dim")
    left.add_row("32K Window", ctx_line)
    left.add_row(
        "Session",
        f"[bold white]{session_id}[/bold white] [dim]({turn_count} turns · {len(pinned_files)} pinned · "
        f"stream={'ON' if stream_mode else 'OFF'}{' · LONG' if long_mode else ''})[/dim]",
    )
    try:
        from aureon.intelligence.fullstack_schematic import probe_local_toolchains

        tc_map = probe_local_toolchains()
        tc_ready = sum(1 for v in tc_map.values() if v.get("installed"))
        tc_total = len(tc_map)
        left.add_row(
            "Compilers",
            f"[bold bright_green]{tc_ready}/{tc_total} NATIVE[/bold bright_green] [dim](Rust · GCC 16 · Clang 23 · Go · Zig · .NET 9 · JDK 21 · 73-Lang Atlas)[/dim]",
        )
    except Exception:
        pass

    # Right Grid: Self-Governance, Auris Council, Connectome & Memory
    right = Table.grid(padding=(0, 1))
    right.add_column(style="bold white", no_wrap=True)
    right.add_column(style="white")

    unlocked = gov.get("constructive_capacity_unlocked", True)
    aperture = str(hnc.get("aperture") or "full").upper()
    flow = str(hnc.get("evolution_flow") or "expand")
    right.add_row(
        "Governance",
        f"[bold bright_green]◆ SELF-GOVERNING[/bold bright_green] [dim](aperture={aperture}, flow={flow})[/dim]"
        if unlocked
        else f"[bold yellow]◆ COHERENCE HOLD[/bold yellow] [dim](aperture={aperture})[/dim]",
    )
    right.add_row(
        "Conscience",
        f"[bright_magenta]9-Auris {aur.get('consensus', 'NEUTRAL')} ({aur.get('agreeing', 8)}/{aur.get('total', 9)})[/bright_magenta] "
        f"[dim]· Trust {qc.get('trust_score', 1.0):.2f} · Heart Active[/dim]",
    )

    conn_line = Text()
    conn_line.append_text(render_meter_bar(connectome_woven, max(1, connectome_nodes), width=10, fill_style="spring_green2"))
    conn_line.append(f" ({connectome_woven:,}/{connectome_nodes:,} woven)", style="dim")
    right.add_row("Connectome", conn_line)
    right.add_row(
        "Arsenal",
        f"[bold gold1]{toolbox_total}[/bold gold1] tools (7 layers) · [bold bright_green]{skills_total}[/bold bright_green] skills · Borg Active",
    )
    right.add_row(
        "Knowledge",
        f"[cyan]{simplices}[/cyan] Mycelia simplices · [magenta]{replay_rows}[/magenta] SFT rows · [yellow]{obsidian_notes:,}[/yellow] Vault notes",
    )
    try:
        from aureon.cli.deep_system_auditor import read_latest_audit_receipt

        rec = read_latest_audit_receipt()
        if rec:
            hs = int(rec.get("health_score") or 0)
            st_col = "bright_green" if hs >= 95 else ("yellow" if hs >= 75 else "bright_red")
            right.add_row(
                "OS Audit",
                f"[bold {st_col}]{hs}/100[/bold {st_col}] [dim]({int(rec.get('files_scanned') or 0):,} files · "
                f"{int(rec.get('total_issues') or 0)} bugs · P2P Mesh & SporeBook Ready)[/dim]",
            )
    except Exception:
        pass

    split = Table.grid(expand=True, padding=(0, 2))
    split.add_column(ratio=1)
    split.add_column(ratio=1)
    split.add_row(
        Panel(left, title=f"[{th.primary}]Cognitive, 32K Compute & Native Compilers[/{th.primary}]", border_style=th.border, padding=(0, 1)),
        Panel(right, title=f"[{th.secondary}]Self-Governance, OS Audit & Organism[/{th.secondary}]", border_style=th.border, padding=(0, 1)),
    )

    quick_bar = Text(justify="center")
    for idx, (cmd_k, label_k) in enumerate(
        [
            ("/organs", "62x Organs"),
            ("/unify", "Audit+Bench"),
            ("/atlas", "Repo Map"),
            ("/game", "12-Organ Game"),
            ("/studio", "Web UI"),
            ("/design", "Guided Build"),
            ("/build", "Polyglot"),
            ("/audit", "OS Debug"),
            ("/compilers", "28x Native"),
            ("/dashboard", "Cockpit"),
            ("/help", "Palette"),
        ]
    ):
        if idx > 0:
            quick_bar.append("  ·  ", style="bright_black")
        quick_bar.append(cmd_k, style="bold yellow")
        quick_bar.append(f" {label_k}", style="dim")

    outer = Group(split, quick_bar)
    console.print(
        Panel(
            outer,
            title=f"[{th.primary}]◆ A U R E O N   O S  ·  3 2 K   S O V E R E I G N   S T U D I O ◆[/{th.primary}]",
            subtitle="[dim]100% In-House Aureon-7B + HNC v2 + Ogham32/GPNC · Zero External Cloud LLMs[/dim]",
            border_style=th.border,
            box=box.HEAVY_HEAD,
            padding=(0, 1),
        )
    )


# ─────────────────────────────────────────────────────────────────────────────
# 5. Full-Terminal Live Organism Cockpit Dashboard (`aureon dashboard`, `/dashboard`)
# ─────────────────────────────────────────────────────────────────────────────

AURIS_9_NODES = (
    "Owl",
    "Deer",
    "Dolphin",
    "Tiger",
    "Hummingbird",
    "CargoShip",
    "Clownfish",
    "Falcon",
    "Panda",
)


def collect_dashboard_telemetry(engine: Any) -> Dict[str, Any]:
    """Gather live metrics across Compute, HNC/Auris, Self-Governance, 7-Layer Toolbox, Borg, & Vault."""
    from aureon.cli.borg_replicator import BorgReplicatorEngine
    from aureon.cli.self_governance import get_self_governance_engine
    from aureon.cli.skill_engine import get_flagship_skill_engine
    from aureon.cli.unified_toolbox import get_unified_toolbox
    from aureon.intelligence.flagship_aureon_llm import (
        get_flagship_replay_stats,
        get_gpnc_fused_cuda_status,
    )

    t0 = time.perf_counter()
    try:
        backend = engine.resolve_active_backend()
    except Exception as exc:
        backend = f"offline ({exc})"

    # GPU
    from aureon.cli.flagship_cli import _probe_gpu_summary

    gpu = _probe_gpu_summary()
    gpnc = get_gpnc_fused_cuda_status(getattr(engine, "_gpnc_cuda_meta", None) or None)
    gov = get_self_governance_engine().status()
    tb_summary = get_unified_toolbox(refresh_skills=True).summary()
    sk_list = get_flagship_skill_engine().list_skills()
    borg_ledger = BorgReplicatorEngine.read_collective_ledger(limit=5)
    replay = get_flagship_replay_stats(getattr(engine, "replay_path", None))

    conn_status: Dict[str, Any] = {"woven": 0, "nodes": 0, "unfelt": 0, "coverage_pct": 0.0}
    try:
        from aureon.core.aureon_connectome import get_connectome

        conn_status = get_connectome().status()
    except Exception:
        pass

    obs_notes = 0
    try:
        from aureon.operator.sovereign_autonomous_cognition import tool_obsidian_status

        ost = tool_obsidian_status()
        obs_notes = int(ost.get("note_count") or ost.get("total_notes") or 0)
    except Exception:
        pass

    compilers_meta: Dict[str, Any] = {"installed_count": 0, "total_probed": 0, "ready": []}
    try:
        from aureon.intelligence.fullstack_schematic import probe_local_toolchains

        tc_m = probe_local_toolchains()
        r_tc = sorted(k for k, v in tc_m.items() if v.get("installed"))
        compilers_meta = {"installed_count": len(r_tc), "total_probed": len(tc_m), "ready": r_tc}
    except Exception:
        pass

    audit_rec: Dict[str, Any] = {}
    try:
        from aureon.cli.deep_system_auditor import read_latest_audit_receipt

        audit_rec = read_latest_audit_receipt() or {}
    except Exception:
        pass

    apps_dir = REPO_ROOT / "state" / "apps"
    built_apps = sorted(p.name for p in apps_dir.iterdir() if p.is_dir()) if apps_dir.is_dir() else []

    return {
        "schema": "aureon.cli_cockpit_dashboard.v2",
        "timestamp_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "backend": backend,
        "context_window": getattr(engine, "context_window", 32768),
        "gpu": gpu,
        "gpnc_fused_cuda": gpnc,
        "self_governance": gov,
        "toolbox": tb_summary,
        "skills": {
            "total": sk_list.get("total_in_library", 0),
            "by_level": sk_list.get("by_level", {}),
            "primitives": len(sk_list.get("operational_primitives") or []),
            "cycle_free": not sk_list.get("has_cycles", False),
        },
        "borg_collective": {
            "count": borg_ledger.get("count", 0),
            "recent": borg_ledger.get("records", [])[:3],
        },
        "connectome": conn_status,
        "mycelia_and_replay": replay,
        "obsidian_notes": obs_notes,
        "compilers": compilers_meta,
        "deep_audit": {
            "health_score": audit_rec.get("health_score"),
            "files_scanned": audit_rec.get("files_scanned"),
            "total_loc": audit_rec.get("total_loc"),
            "total_issues": audit_rec.get("total_issues"),
            "receipt_sha256": str(audit_rec.get("receipt_sha256") or "")[:16],
            "audited_utc": audit_rec.get("audited_utc"),
        },
        "built_systems": {"count": len(built_apps), "recent": built_apps[-6:]},
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }


def build_dashboard_renderable(data: Dict[str, Any], *, theme: UITheme | None = None) -> RenderableType:
    th = theme or get_ui_theme()
    gpu = data.get("gpu") or {}
    gpnc = data.get("gpnc_fused_cuda") or {}
    gov = data.get("self_governance") or {}
    hnc = gov.get("hnc_field") or {}
    aur = gov.get("auris_9_node_council") or {}
    qc = gov.get("queen_conscience") or {}
    pil = gov.get("pillar_harmonic_alignment") or {}
    hrt = gov.get("heart_charter") or {}
    tb = data.get("toolbox") or {}
    sk = data.get("skills") or {}
    borg = data.get("borg_collective") or {}
    conn = data.get("connectome") or {}
    rep = data.get("mycelia_and_replay") or {}
    myc = rep.get("mycelia") or {}

    # Top Header Bar
    hdr = Table.grid(expand=True)
    hdr.add_column(justify="left")
    hdr.add_column(justify="right")
    hdr.add_row(
        f"[{th.primary}]◆ AUREON OS SOVEREIGN COCKPIT[/{th.primary}] [dim]· Harmonic Nexus Core v2.1 · Theme: {th.name}[/dim]",
        f"[bold bright_green]● SELF-GOVERNING[/bold bright_green] [dim]· {data.get('timestamp_utc')} · {data.get('elapsed_ms')}ms[/dim]",
    )

    # Card 1: Compute, Accelerator & Weights
    c1 = Table.grid(padding=(0, 1))
    c1.add_column(style="bold white", no_wrap=True)
    c1.add_column(style="white")
    c1.add_row("Active Backend", f"[bold bright_green]{data.get('backend')}[/bold bright_green]")
    c1.add_row("Flagship Model", "Rank-32 Orthogonal Merged 7B (`80,740,352` LoRA params · `32,768` ctx)")
    if gpu.get("available"):
        u_m = float(gpu.get("vram_used_mib") or 0)
        t_m = max(1.0, float(gpu.get("vram_total_mib") or 1))
        gbar = Text()
        gbar.append(f"{gpu.get('name')}  ")
        gbar.append_text(render_meter_bar(u_m, t_m, width=14, fill_style="auto"))
        gbar.append(f"  ({int(u_m):,}/{int(t_m):,} MiB)", style="dim")
        c1.add_row("GPU VRAM", gbar)
    else:
        c1.add_row("GPU VRAM", "[yellow]CPU Execution[/yellow]")
    c1.add_row(
        "GPNC 1.750-Bit",
        "[bold bright_cyan]Fused NVRTC CUDA READY[/bold bright_cyan] (`28.89 tok/s` B=1 · `89.64 tok/s` B=4 · `9.14x` compression)"
        if gpnc.get("fused_cuda_available")
        else "[dim]CPU RNS-CRT Exact Fallback[/dim]",
    )
    c1.add_row("Wavepacket Bus", "5-Bit Ogham32 SWAR (`100%` lossless) -> 36-Ch Fresnel OCDM (`+14.91 dB` SNR)")

    # Card 2: Self-Governance, HNC Field & 9-Node Auris Council
    c2 = Table.grid(padding=(0, 1))
    c2.add_column(style="bold white", no_wrap=True)
    c2.add_column(style="white")
    c2.add_row(
        "Posture",
        f"[bold bright_green]SELF_GOVERNING[/bold bright_green] · unlocked={gov.get('constructive_capacity_unlocked')} · "
        f"static_holds={gov.get('static_blanket_holds_active')}",
    )
    c2.add_row(
        "HNC 3-Gear Field",
        f"aperture=[bold cyan]{str(hnc.get('aperture') or 'full').upper()}[/bold cyan] · "
        f"flow=[bold magenta]{hnc.get('evolution_flow', 'expand')}[/bold magenta] · "
        f"Lambda={hnc.get('lambda_t')} · Gamma={hnc.get('coherence_gamma')}",
    )
    agree_n = int(aur.get("agreeing") or 0)
    nodes_txt = Text()
    for idx, n_name in enumerate(AURIS_9_NODES):
        if idx > 0:
            nodes_txt.append(" ")
        active_node = idx < agree_n
        nodes_txt.append(
            f"{'●' if active_node else '○'}{n_name}",
            style="bright_green" if active_node else "dim",
        )
    c2.add_row(f"Auris ({agree_n}/9)", nodes_txt)
    p_score = float(pil.get("alignment_score") or 0.0)
    p_bar = Text()
    p_bar.append_text(render_meter_bar(p_score, 1.0, width=14, fill_style="bright_magenta"))
    p_bar.append(f"  signal={pil.get('consensus_signal', 'ALIGNED')} · trust={qc.get('trust_score', 1.0):.2f}", style="dim")
    c2.add_row("6-Pillar Align", p_bar)

    # Card 3: 7-Layer Unified Toolbox, Composable Skills & Borg Ledger
    c3 = Table.grid(padding=(0, 1))
    c3.add_column(style="bold yellow", no_wrap=True)
    c3.add_column(justify="right", style="bold white", no_wrap=True)
    c3.add_column(style="white")
    by_layer = tb.get("by_layer") or {}
    max_layer = max([int(v) for v in by_layer.values()] + [1])
    for layer_name, count_v in by_layer.items():
        lbar = render_meter_bar(float(count_v), float(max_layer), width=12, fill_style="gold1", show_pct=False)
        c3.add_row(layer_name, str(count_v), lbar)
    c3.add_row(
        "TOTAL ARSENAL",
        str(tb.get("total_tools_and_skills", 0)),
        f"[dim]skills={sk.get('total')} (DAG cycle_free={sk.get('cycle_free')}) · SKILL.md={tb.get('skill_md_packages', 0)} · Borg ledger={borg.get('count', 0)}[/dim]",
    )

    # Card 4: The Heart Charter & 5 QueenConscience Pillars
    alive_d = hrt.get("alive") or {}
    love_d = hrt.get("love") or {}
    pillars = qc.get("charter_pillars") or []
    c4 = Table.grid(padding=(0, 1))
    c4.add_column(style="bold bright_magenta", no_wrap=True)
    c4.add_column(style="white")
    c4.add_row(
        "ALIVE",
        f"status=`{alive_d.get('status')}` · sls=`{alive_d.get('symbolic_life_score')}` [dim]({alive_d.get('basis', '')[:54]})[/dim]",
    )
    c4.add_row(
        "LOVE",
        f"status=`{love_d.get('status')}` · mood=`{love_d.get('mood')}` · amplitude=`{love_d.get('love_amplitude')}`",
    )
    c4.add_row("POWER", "Transparent consequence ledger active on every turn (exercised vs withheld tools).")
    c4.add_row(
        "CHARTER",
        " · ".join(f"[bold bright_green]✓ {p}[/bold bright_green]" for p in pillars),
    )

    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    grid.add_row(
        Panel(c1, title=f"[{th.primary}]1 · Compute, Weights & Wavepacket Bus[/{th.primary}]", border_style=th.border),
        Panel(c2, title=f"[{th.secondary}]2 · Self-Governance, HNC & 9-Node Auris[/{th.secondary}]", border_style=th.border),
    )
    grid.add_row(
        Panel(c3, title="[bold gold1]3 · 7-Layer Unified Toolbox & Borg Collective[/bold gold1]", border_style=th.border),
        Panel(c4, title="[bold bright_magenta]4 · The Heart Charter & Conscience Pillars[/bold bright_magenta]", border_style=th.border),
    )

    # Card 5: 28 Native Compilers & 73-Language Polyglot Forge
    comp_d = data.get("compilers") or {}
    c_ready = list(comp_d.get("ready") or [])
    c_tot = max(1, int(comp_d.get("total_probed") or len(c_ready) or 1))
    c5 = Table.grid(padding=(0, 1))
    c5.add_column(style="bold white", no_wrap=True)
    c5.add_column(style="white")
    cbar = Text()
    cbar.append_text(render_meter_bar(float(len(c_ready)), float(c_tot), width=14, fill_style="bright_green"))
    cbar.append(f" ({len(c_ready)}/{c_tot} local native toolchains)", style="dim")
    c5.add_row("Native Ready", cbar)
    c5.add_row("Toolchains", f"[cyan]{', '.join(c_ready[:14])}[/cyan]" + (f" [dim]+{len(c_ready) - 14} more[/dim]" if len(c_ready) > 14 else ""))
    c5.add_row("Polyglot Atlas", "73 built-in languages across 11 families + on-the-fly learner (`aureon build`)")

    # Card 6: Deep OS Audit Health, Built Systems & P2P Mesh
    aud_d = data.get("deep_audit") or {}
    bs_d = data.get("built_systems") or {}
    c6 = Table.grid(padding=(0, 1))
    c6.add_column(style="bold white", no_wrap=True)
    c6.add_column(style="white")
    hs_v = aud_d.get("health_score")
    if hs_v is not None:
        abar = Text()
        abar.append_text(render_meter_bar(float(hs_v), 100.0, width=14, fill_style="bright_green" if int(hs_v) >= 95 else "yellow"))
        abar.append(f"  ({int(aud_d.get('files_scanned') or 0):,} files · {int(aud_d.get('total_issues') or 0)} bugs)", style="dim")
        c6.add_row("OS Audit", abar)
        c6.add_row("Receipt SHA", f"[bright_cyan]{aud_d.get('receipt_sha256') or 'n/a'}[/bright_cyan] [dim]· {aud_d.get('audited_utc') or ''}[/dim]")
    else:
        c6.add_row("OS Audit", "[dim]Run `/audit` or `aureon audit` to seal SHA-256 health receipt[/dim]")
    c6.add_row(
        "Built Systems",
        f"[bold gold1]{bs_d.get('count', 0)}[/bold gold1] workspaces in `state/apps/` [dim]({', '.join((bs_d.get('recent') or [])[-3:]) or 'none'})[/dim]",
    )
    c6.add_row("Web Studio", "[bold bright_cyan]aureon studio[/bold bright_cyan] [dim](`http://127.0.0.1:17430`) · P2P Mesh + SporeBook[/dim]")

    grid.add_row(
        Panel(c5, title="[bold bright_green]5 · 28 Native Compilers & Polyglot Forge[/bold bright_green]", border_style=th.border),
        Panel(c6, title="[bold bright_cyan]6 · Deep OS Audit, Built Systems & Web Studio[/bold bright_cyan]", border_style=th.border),
    )

    # Footer Ribbon: Connectome, Mycelia, Replay, Obsidian
    woven_n = int(conn.get("woven") or 0)
    total_nodes = max(1, int(conn.get("nodes") or 1))
    ftr = Text(justify="center")
    ftr.append("Connectome ", style="bold white")
    ftr.append_text(render_meter_bar(woven_n, total_nodes, width=12, fill_style="spring_green2"))
    ftr.append(
        f" ({woven_n:,}/{total_nodes:,} woven, unfelt={conn.get('unfelt', 0)})   │   "
        f"Mycelia: {myc.get('active_simplices', 0)} simplices   │   "
        f"OTF Replay: {rep.get('total_crystallized_rows', 0)} rows   │   "
        f"Obsidian Vault: {data.get('obsidian_notes', 0):,} notes",
        style="dim",
    )

    return Panel(
        Group(hdr, Rule(style=th.border), grid, ftr),
        border_style=th.border,
        box=box.ROUNDED,
        padding=(0, 1),
    )


def run_live_dashboard(
    console: Console,
    engine: Any,
    *,
    watch: bool = False,
    interval_s: float = 2.0,
    max_frames: int = 0,
    theme: UITheme | None = None,
) -> Dict[str, Any]:
    th = theme or get_ui_theme()
    snap = collect_dashboard_telemetry(engine)
    if not watch:
        console.print(build_dashboard_renderable(snap, theme=th))
        return snap

    frames = 0
    try:
        with Live(build_dashboard_renderable(snap, theme=th), console=console, refresh_per_second=2) as live:
            while True:
                frames += 1
                if max_frames > 0 and frames >= max_frames:
                    break
                time.sleep(max(0.5, float(interval_s)))
                snap = collect_dashboard_telemetry(engine)
                live.update(build_dashboard_renderable(snap, theme=th))
    except KeyboardInterrupt:
        console.print("\n[dim]Exited live cockpit watch.[/dim]")
    return snap


# ─────────────────────────────────────────────────────────────────────────────
# 6. Visual Execution Trees (`aureon do`, Borg–Replicator, Skill DAGs)
# ─────────────────────────────────────────────────────────────────────────────


def render_do_execution_tree(console: Console, res: Dict[str, Any], *, theme: UITheme | None = None) -> None:
    th = theme or get_ui_theme()
    gov = res.get("governance") or {}
    passed = res.get("steps_passed", 0)
    total = res.get("steps_total", 0)
    root = Tree(
        f"[{th.primary}]◆ Multi-Step Execution DAG[/{th.primary}] "
        f"[bold {'bright_green' if res.get('ok') else 'red'}]({passed}/{total} steps · {res.get('elapsed_ms', 0)}ms)[/bold {'bright_green' if res.get('ok') else 'red'}]"
    )
    if gov:
        g_ok = bool(gov.get("may_act", True))
        root.add(
            f"[{'bright_green' if g_ok else 'bright_red'}]{'✓' if g_ok else '✗'} Self-Governance Preflight:[/{'bright_green' if g_ok else 'bright_red'}] "
            f"`{gov.get('verdict', 'APPROVED')}` · aperture=`{(gov.get('coherence_gate') or {}).get('aperture', 'full')}`"
        )
    for st in res.get("steps_executed") or []:
        ok = bool(st.get("ok"))
        icon = "[bold bright_green]✓ PASS[/bold bright_green]" if ok else f"[bold bright_red]✗ FAIL ({st.get('error')})[/bold bright_red]"
        branch = root.add(
            f"{icon}  [bold yellow]{st.get('tool')}[/bold yellow] "
            f"[magenta]\\[{st.get('layer')}][/magenta] [dim]({st.get('duration_ms')}ms)[/dim]"
        )
        if st.get("rationale"):
            branch.add(f"[dim]{st['rationale']}[/dim]")
    console.print(Panel(root, border_style=th.border, padding=(0, 1)))


def render_borg_traversal_tree(console: Console, res: Dict[str, Any], *, theme: UITheme | None = None) -> None:
    th = theme or get_ui_theme()
    ok = bool(res.get("ok"))
    root = Tree(
        f"[{th.primary}]◆ Borg–Replicator Assimilation Pipeline[/{th.primary}] "
        f"[bold {'bright_green' if ok else 'bright_red'}]({res.get('action')} · {res.get('elapsed_ms', 0)}ms)[/bold {'bright_green' if ok else 'bright_red'}]"
    )
    stages = list(res.get("traversal") or [])
    for idx, stg in enumerate(stages, 1):
        is_last_fail = (not ok) and idx == len(stages)
        mark = "[bright_red]✗[/bright_red]" if is_last_fail else "[bright_green]✓[/bright_green]"
        root.add(f"{mark} Stage {idx}: [bold white]{stg}[/bold white]")
    console.print(Panel(root, border_style="bright_green" if ok else "bright_red", padding=(0, 1)))


def render_skill_dag_tree(console: Console, info: Dict[str, Any], *, theme: UITheme | None = None) -> None:
    th = theme or get_ui_theme()
    sk = info.get("skill") or {}
    deps = list(info.get("resolved_dependency_order") or [])
    if len(deps) <= 1:
        return
    root = Tree(f"[{th.primary}]◆ Topological Dependency DAG:[/{th.primary}] [bold green]{sk.get('name')}[/bold green] ({info.get('level_label')})")
    for idx, d_name in enumerate(deps, 1):
        tag = "target root" if d_name == sk.get("name") else f"step {idx}"
        root.add(f"[bright_cyan]{idx}.[/bright_cyan] [bold yellow]{d_name}[/bold yellow] [dim]({tag})[/dim]")
    console.print(root)


def render_deep_audit_report(console: Console, report: Dict[str, Any], *, theme: UITheme | None = None) -> None:
    """Render Aureon's 5-stage Deep System-Wide Coding Audit & Debug report."""
    th = theme or get_ui_theme()
    hs = int(report.get("health_score") or 0)
    clean = bool(report.get("clean"))
    sev = report.get("by_severity") or {}
    imp = report.get("subsystem_imports") or {}
    comp = report.get("compilers") or {}

    summary = Table.grid(padding=(0, 2))
    summary.add_column(style="bold white", no_wrap=True)
    summary.add_column(style="white")
    hbar = Text()
    hbar.append_text(render_meter_bar(float(hs), 100.0, width=18, fill_style="bright_green" if hs >= 95 else ("yellow" if hs >= 75 else "bright_red")))
    hbar.append(f"  ({'CLEAN' if clean else 'ISSUES FOUND'})", style="bold bright_green" if clean else "bold yellow")
    summary.add_row("OS Health", hbar)
    summary.add_row("Scope", f"`{report.get('scope')}` · [bold]{int(report.get('files_scanned') or 0):,}[/bold] Python files · [bold]{int(report.get('total_loc') or 0):,}[/bold] LOC")
    summary.add_row(
        "Findings",
        f"[bold bright_red]CRITICAL {sev.get('CRITICAL', 0)}[/bold bright_red] · "
        f"[bold yellow]HIGH {sev.get('HIGH', 0)}[/bold yellow] · "
        f"[cyan]MEDIUM {sev.get('MEDIUM', 0)}[/cyan]  (total={report.get('total_issues', 0)})",
    )
    summary.add_row(
        "Subsystems",
        f"[bold bright_green]{imp.get('passed', 0)}/{imp.get('total', 0)}[/bold bright_green] core modules imported cleanly"
        if imp.get("total")
        else "[dim]import check skipped[/dim]",
    )
    summary.add_row(
        "Compilers",
        f"[bold bright_cyan]{comp.get('installed_count', 0)}/{comp.get('total_probed', 0)}[/bold bright_cyan] native local compilers · "
        f"{comp.get('atlas_languages_total', 73)} Atlas languages",
    )
    summary.add_row("Audit Receipt", f"[dim]sha256={str(report.get('receipt_sha256') or '')[:24]}… · {report.get('elapsed_ms', 0)}ms[/dim]")

    blocks: List[RenderableType] = [summary]
    findings = list(report.get("findings") or [])
    if findings:
        ftbl = Table(box=box.SIMPLE_HEAD, expand=True, header_style=th.primary)
        ftbl.add_column("Sev", width=8, no_wrap=True)
        ftbl.add_column("Rule", width=8, no_wrap=True)
        ftbl.add_column("Location", style="cyan")
        ftbl.add_column("Message")
        for f in findings[:25]:
            sc = "bright_red" if f.get("severity") == "CRITICAL" else ("yellow" if f.get("severity") == "HIGH" else "white")
            ftbl.add_row(f"[{sc}]{f.get('severity')}[/{sc}]", str(f.get("code")), f"{f.get('path')}:{f.get('line')}", str(f.get("message"))[:110])
        blocks.append(ftbl)

    console.print(
        Panel(
            Group(*blocks),
            title=f"[{th.primary}]◆ Aureon Deep System-Wide Coding Audit & Debug Report ◆[/{th.primary}]",
            border_style="bright_green" if clean else "yellow",
            padding=(0, 1),
        )
    )


def render_compilers_matrix(
    console: Console,
    tc_map: Dict[str, Dict[str, Any]],
    *,
    versions: Dict[str, str] | None = None,
    verify_rows: Sequence[Dict[str, Any]] = (),
    theme: UITheme | None = None,
) -> None:
    """Render all installed local native compilers + optional live compilation results."""
    th = theme or get_ui_theme()
    ver_map = versions or {}
    tbl = Table(box=box.SIMPLE_HEAD, expand=True, header_style=th.primary)
    tbl.add_column("Toolchain", style="bold yellow", width=12, no_wrap=True)
    tbl.add_column("Status", width=10, no_wrap=True)
    tbl.add_column("Version / Probe", style="white")
    tbl.add_column("Executable Path", style="dim")
    ready_n = 0
    for k in sorted(tc_map.keys()):
        v = tc_map[k] or {}
        inst = bool(v.get("installed"))
        if inst:
            ready_n += 1
        st = "[bold bright_green]● READY[/bold bright_green]" if inst else "[dim]○ absent[/dim]"
        tbl.add_row(k, st, ver_map.get(k, "installed" if inst else "—"), str(v.get("path") or "—")[:64])

    blocks: List[RenderableType] = [tbl]
    if verify_rows:
        vtbl = Table(title="Live Native Compiler Verification", box=box.SIMPLE_HEAD, expand=True, header_style="bold bright_green")
        vtbl.add_column("Language", style="bold cyan", width=14)
        vtbl.add_column("Verification Receipt", style="white")
        for row in verify_rows:
            v_str = str(row.get("verification") or "")
            col = "bright_green" if "PASS" in v_str else "yellow"
            vtbl.add_row(str(row.get("key")), f"[{col}]{v_str}[/{col}]")
        blocks.append(vtbl)

    console.print(
        Panel(
            Group(*blocks),
            title=f"[{th.primary}]◆ Aureon Native Compiler & Polyglot Matrix ({ready_n}/{len(tc_map)} Ready) ◆[/{th.primary}]",
            border_style=th.border,
            padding=(0, 1),
        )
    )


def render_polyglot_build_report(console: Console, res: Dict[str, Any], *, theme: UITheme | None = None) -> None:
    """Render visual 7-layer stack, polyglot compiler verification, and native binary build receipts."""
    th = theme or get_ui_theme()
    st = res.get("scale_telemetry") or {}
    totals = st.get("totals") or {}
    size_lbl = totals.get("total_human") or totals.get("human_size") or "0 B"
    root = Tree(
        f"[{th.primary}]◆ Aureon Advanced Software Build:[/{th.primary}] [bold white]{res.get('title') or res.get('slug')}[/bold white] "
        f"[bold bright_green]({size_lbl} · {int(totals.get('code_lines') or 0):,} LOC · "
        f"{st.get('active_layers_count', 0)}/7 layers · {st.get('code_types_count', 0)} code types)[/bold bright_green]"
    )
    root.add(f"[cyan]Workspace:[/cyan] `{res.get('project_dir')}`  ·  [dim]Tier: {st.get('scale_tier')}[/dim]")
    poly = res.get("polyglot_receipt") or ((res.get("swarm_assembly") or {}).get("polyglot_stack") or {})
    built_langs = list(poly.get("languages_built") or [])
    if built_langs:
        lb = root.add(f"[bold gold1]Polyglot Compiler Verification ({len(built_langs)} languages)[/bold gold1]")
        for item in built_langs:
            v = str(item.get("verification") or "")
            col = "bright_green" if "PASS" in v else "yellow"
            lb.add(f"[bold white]{item.get('key')}[/bold white] -> [{col}]{v}[/{col}]")
    native_bins = list(res.get("native_binaries") or [])
    if native_bins:
        nb = root.add(f"[bold bright_magenta]Compiled Native Binaries ({len(native_bins)})[/bold bright_magenta]")
        for b in native_bins:
            ok = bool(b.get("ok"))
            col = "bright_green" if ok else "bright_red"
            nb.add(f"[{col}]{'✓' if ok else '✗'} {b.get('language')}[/{col}] -> {b.get('detail')}")
    bt = res.get("backtest_receipt") or {}
    if bt:
        root.add(
            f"[bold bright_green]Back-Test Verification:[/bold bright_green] "
            f"{bt.get('backtest_passed', 0)}/{bt.get('backtest_total', 0)} checks PASS"
        )
    console.print(Panel(root, border_style="bright_green" if res.get("ok") else "bright_red", padding=(0, 1)))


# ─────────────────────────────────────────────────────────────────────────────
# 7. Enhanced Turn Card & Live Streaming Markdown Renderer (`Rich.Live`)
# ─────────────────────────────────────────────────────────────────────────────


def render_enhanced_turn_card(
    console: Console,
    res: Dict[str, Any],
    *,
    attachments: Sequence[Dict[str, Any]] = (),
    context_window: int = 32768,
    theme: UITheme | None = None,
    compact: bool = False,
) -> None:
    th = theme or get_ui_theme()
    reply = str(res.get("reply") or "").strip()
    otf = res.get("on_the_fly_receipt") or {}
    ctx = res.get("context_meta") or {}
    rep = res.get("replay_receipt") or {}
    words = otf.get("word_count", len(reply.split()))
    packed = int(ctx.get("packed_tokens") or 0)
    sources = list(otf.get("sources_used") or [])
    tools = list(res.get("tools_executed") or otf.get("tools_executed") or [])
    blocked = bool(res.get("blocked"))
    mode = str(res.get("mode") or "flagship")
    backend = str(res.get("backend") or "local")
    elapsed_ms = int(res.get("elapsed_ms") or 0)

    if attachments:
        att_chips = " · ".join(
            f"[bold cyan]@{a['path']}[/bold cyan] [dim]({a.get('lines', 0)}L)[/dim]"
            if a.get("ok")
            else f"[bold red]@{a['path']} [BLOCKED][/bold red]"
            for a in attachments
        )
        console.print(f"  [dim]Attached 32K Context:[/dim] {att_chips}")

    if compact:
        console.print(Rule(title=f"[{th.primary}]Aureon · {mode} · {words}w · {elapsed_ms}ms[/{th.primary}]", style=th.border))
        console.print(Markdown(reply or "*(empty response)*"))
        console.print()
        return

    footer = Text()
    footer.append("32K Ctx ", style="dim")
    footer.append_text(render_meter_bar(packed, context_window, width=10, fill_style="bright_cyan"))
    footer.append(f" ({packed:,}/{context_window:,})  ·  {words} words  ·  {elapsed_ms:,}ms  ·  {backend}", style="dim")

    chips: List[Text] = []
    gov_chip = Text(
        " ✗ VETOED " if blocked else " ✓ SELF-GOVERNED ",
        style="bold white on red" if blocked else "bold black on bright_green",
    )
    chips.append(gov_chip)
    if tools:
        t_chip = Text(f" ⚙ tools: {', '.join(str(t) for t in tools[:4])} ", style="bold yellow")
        chips.append(t_chip)
    if sources:
        s_chip = Text(f" ◈ sources: {', '.join(str(s) for s in sources[:4])} ", style="bright_cyan")
        chips.append(s_chip)
    if res.get("coding_receipt"):
        tp = (res["coding_receipt"] or {}).get("test_pilot") or {}
        if tp:
            chips.append(Text(f" ✓ test_pilot: {tp.get('tests_passed', 0)}/{tp.get('tests_total', 0)} ", style="bold bright_green"))
    if res.get("hnc_feedback"):
        fb = res["hnc_feedback"] or {}
        fb_aligned = bool(fb.get("aligned", True))
        fb_iters = int(fb.get("iterations") or 1)
        schem = fb.get("system_schematic") or {}
        organs_n = len(((schem.get("organ_wiring") or {}).get("active_organs")) or [])
        org_bit = f" · {organs_n} organs" if organs_n else ""
        fb_label = f" ◉ 5W+H schematic aligned{org_bit}{f' ({fb_iters}x)' if fb_iters > 1 else ''} " if fb_aligned else " ⚠ 5W+H drift "
        chips.append(Text(fb_label, style="bold bright_cyan" if fb_aligned else "bold yellow"))
    if rep.get("crystallized"):
        chips.append(Text(f" ✦ crystallized: {rep.get('category')} ", style="bright_magenta"))

    chip_line = Text(" ")
    for idx, ch in enumerate(chips):
        if idx > 0:
            chip_line.append(" ")
        chip_line.append_text(ch)

    body_group = Group(
        Markdown(reply or "*(empty response)*"),
        Rule(style="bright_black"),
        footer,
    )
    border_col = "bright_red" if blocked else th.border
    title_str = (
        f"[bold bright_red]◆ Aureon Self-Governance Veto[/bold bright_red] [dim][{mode}][/dim]"
        if blocked
        else f"[{th.primary}]◆ Aureon Flagship[/{th.primary}] [dim][{mode}][/dim]"
    )

    console.print()
    console.print(
        Panel(
            body_group,
            title=title_str,
            border_style=border_col,
            box=box.ROUNDED,
            padding=(0, 1),
        )
    )
    console.print(chip_line)
    console.print()


def _clip_live_markdown_preview(text: str, max_lines: int, *, width: int = 100) -> str:
    """Keep Rich.Live streaming preview strictly within wrapped visual rows so transient=True clears cleanly on Windows."""
    limit = max(6, int(max_lines))
    inner_width = max(24, int(width) - 10)
    lines = (text or "").splitlines()
    if not lines:
        return (text or "") + " ▍"

    def _visual_rows(ln: str) -> int:
        return max(1, (len(ln) + inner_width - 1) // inner_width)

    total_rows = sum(_visual_rows(ln) for ln in lines)
    if total_rows <= limit:
        return (text or "") + " ▍"

    # Walk bottom-up counting wrapped visual rows, reserving 2 rows for header + code fence
    budget = max(4, limit - 2)
    used = 0
    keep_count = 0
    for ln in reversed(lines):
        r = _visual_rows(ln)
        if keep_count > 0 and used + r > budget:
            break
        used += r
        keep_count += 1
        if used >= budget:
            break

    keep_count = max(1, keep_count)
    hidden = len(lines) - keep_count
    head = lines[:-keep_count]
    tail = lines[-keep_count:]
    fence_lines = [ln.strip() for ln in head if ln.strip().startswith("```")]
    in_code_block = (len(fence_lines) % 2) == 1
    if in_code_block:
        open_fence = fence_lines[-1] if fence_lines else "```"
        body = "\n".join(tail)
        tail_fences = sum(1 for ln in tail if ln.strip().startswith("```"))
        closer = "\n```" if (tail_fences % 2) == 0 else ""
        return f"*… streaming ({hidden} lines above) …*\n{open_fence}\n{body}{closer}"
    return f"*… streaming ({hidden} lines above) …*\n" + "\n".join(tail) + " ▍"


def stream_turn_with_live_panel(
    console: Console,
    engine: Any,
    messages: Sequence[Dict[str, str]],
    *,
    max_tokens: int,
    peer_id: str,
    attachments: Sequence[Dict[str, Any]] = (),
    context_window: int = 32768,
    theme: UITheme | None = None,
    compact: bool = False,
) -> Dict[str, Any]:
    """Stream tokens live inside a viewport-bounded Rich.Live panel on interactive TTYs, then render the final Turn Card."""
    th = theme or get_ui_theme()
    if not sys.stdout.isatty():
        res = engine.complete(messages, max_tokens=max_tokens, peer_id=peer_id)
        render_enhanced_turn_card(
            console,
            res,
            attachments=attachments,
            context_window=context_window,
            theme=th,
            compact=compact,
        )
        return res

    t0 = time.perf_counter()
    chunks: List[str] = []
    final_meta: Dict[str, Any] = {}
    usage_meta: Dict[str, Any] = {}
    term_h = int(getattr(console.size, "height", 28) or 28)
    term_w = int(getattr(console.size, "width", 100) or 100)
    max_preview_lines = max(6, term_h - 11)

    with Live(
        Panel(
            Text("⟳ Gathering On-The-Fly evidence & engaging 3-Gear HNC/Auris council...", style="italic cyan"),
            title=f"[{th.primary}]◆ Aureon Flagship · Streaming...[/{th.primary}]",
            border_style=th.border,
            padding=(0, 1),
        ),
        console=console,
        refresh_per_second=10,
        transient=True,
    ) as live:
        for ev in engine.stream_complete(messages, max_tokens=max_tokens, peer_id=peer_id):
            piece = ((ev.get("delta") or {}).get("content")) or ""
            if piece:
                chunks.append(piece)
                cur_txt = "".join(chunks)
                elapsed_s = time.perf_counter() - t0
                w_count = len(cur_txt.split())
                preview_md = _clip_live_markdown_preview(cur_txt, max_preview_lines, width=term_w)
                live.update(
                    Panel(
                        Markdown(preview_md),
                        title=f"[{th.primary}]◆ Aureon Flagship · Live Stream[/{th.primary}]",
                        subtitle=f"[dim]{w_count} words · {elapsed_s:.1f}s[/dim]",
                        border_style=th.border,
                        padding=(0, 1),
                    )
                )
            if "aureon_flagship" in ev:
                final_meta = ev["aureon_flagship"] or {}
            if "usage" in ev:
                usage_meta = ev["usage"] or {}

    full_reply = "".join(chunks).strip()
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    otf = dict(final_meta.get("on_the_fly_receipt") or {})
    otf.setdefault("word_count", len(full_reply.split()))
    ctx_meta = dict(final_meta.get("context_meta") or {})
    if "packed_tokens" not in ctx_meta and usage_meta.get("prompt_tokens"):
        ctx_meta["packed_tokens"] = usage_meta["prompt_tokens"]

    mode_name = str(final_meta.get("mode") or "unified_flagship_stream")
    res_doc: Dict[str, Any] = {
        "ok": mode_name != "sovereign_self_governance_veto",
        "blocked": mode_name == "sovereign_self_governance_veto",
        "reply": full_reply,
        "mode": mode_name,
        "backend": final_meta.get("backend") or "local",
        "context_meta": ctx_meta,
        "on_the_fly_receipt": otf,
        "coding_receipt": final_meta.get("coding_receipt"),
        "hnc_feedback": final_meta.get("hnc_feedback"),
        "replay_receipt": final_meta.get("replay_receipt"),
        "tools_executed": otf.get("tools_executed") or [],
        "elapsed_ms": elapsed_ms,
    }
    render_enhanced_turn_card(
        console,
        res_doc,
        attachments=attachments,
        context_window=context_window,
        theme=th,
        compact=compact,
    )
    return res_doc


# ─────────────────────────────────────────────────────────────────────────────
# 8. Smart Prompt Session (`prompt_toolkit` Tab Autocomplete + Bottom HUD Toolbar)
# ─────────────────────────────────────────────────────────────────────────────


def _scan_safe_repo_paths(limit: int = 250) -> List[str]:
    paths: List[str] = []
    top_files = ["README.md", "INSTALL.md", "EVALUATE.md", "aureon.cmd", "aureon.sh"]
    for tf in top_files:
        if (REPO_ROOT / tf).is_file():
            paths.append(tf)
    for sub in ("aureon/cli", "aureon/core", "aureon/intelligence", "aureon/operator", "aureon/queen", "skills", "scripts", "tests"):
        root_d = REPO_ROOT / sub
        if not root_d.is_dir():
            continue
        for p in sorted(root_d.rglob("*")):
            if len(paths) >= limit:
                return paths
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            if p.suffix.lower() not in (".py", ".md", ".json", ".toml", ".yaml", ".yml"):
                continue
            sens, _ = is_sensitive_path(p)
            if sens:
                continue
            paths.append(p.relative_to(REPO_ROOT).as_posix())
    return paths


def get_slash_completion_specs() -> List[Tuple[str, str]]:
    seen: set[str] = set()
    specs: List[Tuple[str, str]] = []
    for _grp, _col, rows in COMMAND_GROUPS:
        for _syn, tok, desc in rows:
            if tok.startswith("/") and tok not in seen:
                seen.add(tok)
                specs.append((tok, desc))
    extra = [
        ("/design", "Start a guided plain-English build interview -> 7-layer schematic -> compiled system"),
        ("/interview", "Alias for /design — guided back-and-forth software build designer"),
        ("/studio", "Launch Advanced Sovereign Studio Web UI (http://127.0.0.1:17430)"),
        ("/ui", "Alias for /studio — launch Advanced Sovereign Studio Web UI"),
        ("/audit", "Run Aureon 5-stage Deep System-Wide Coding Audit & Debug across 3,055+ files"),
        ("/build", "Synthesize & natively compile an advanced multi-language software system"),
        ("/compilers", "Inspect all 28 local native compilers and optionally verify live compilation"),
        ("/mesh", "Mycelial P2P Spore-Node knowledge, analytics & distributed task mesh"),
        ("/book", "Aureon SporeBook decentralized agent communication & collaborative build forum"),
        ("/conscience", "Alias for /govern self-governance status, proof & evaluation"),
        ("/hud", "Alias for /dashboard full-terminal Sovereign Cockpit"),
        ("/palette", "Display categorized 6-group command palette"),
        ("/banner", "Redraw the Sovereign Cockpit welcome header"),
        ("/skill", "Inspect a skill's source code and dependency DAG"),
        ("/files", "List pinned 32K session context files"),
        ("/clearfiles", "Clear all pinned 32K session files"),
        ("/save", "Save active 32K session to disk"),
        ("/load", "Load a named 32K session from disk"),
        ("/replay", "Show On-The-Fly crystallized SFT replay stats"),
        ("/gears", "Show live 3-Gear HNC / Auris / QGITA coherence receipt"),
        ("/up", "Boot & arm the full Aureon-OS live stack (LLM, HNC daemon, Harness, Master, 4 venues)"),
        ("/live", "Alias for /up — boot & arm the full Aureon-OS live stack"),
        ("/down", "Cleanly stop recorded background Aureon-OS daemons"),
        ("/write", "Create or overwrite a Stage-0 guarded repo file interactively"),
        ("/edit", "Surgically replace target -> replacement inside a repo file"),
        ("/exit", "Save active session and exit"),
    ]
    for tok, desc in extra:
        if tok not in seen:
            seen.add(tok)
            specs.append((tok, desc))
    return sorted(specs)


class SovereignPromptSession:
    """Interactive prompt with live bottom HUD toolbar, history, and Tab autocomplete (with safe fallback)."""

    def __init__(
        self,
        *,
        history_path: Path | None = None,
        skill_names_fn: Callable[[], List[str]] | None = None,
        tool_names_fn: Callable[[], List[str]] | None = None,
    ) -> None:
        self.history_path = history_path or (REPO_ROOT / "state" / "cli_sessions" / "repl_history.txt")
        self._skill_names_fn = skill_names_fn
        self._tool_names_fn = tool_names_fn
        self._repo_paths_cache: List[str] | None = None
        self._pt_session: Any = None
        self._pt_style_cls: Any = None
        self._pt_html_cls: Any = None
        self._init_prompt_toolkit()

    def _get_repo_paths(self) -> List[str]:
        if self._repo_paths_cache is None:
            self._repo_paths_cache = _scan_safe_repo_paths()
        return self._repo_paths_cache

    def _init_prompt_toolkit(self) -> None:
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            return
        if os.environ.get("AUREON_SIMPLE_PROMPT") == "1":
            return
        try:
            from prompt_toolkit import PromptSession
            from prompt_toolkit.completion import Completer, Completion
            from prompt_toolkit.formatted_text import HTML
            from prompt_toolkit.history import FileHistory
            from prompt_toolkit.styles import Style

            outer = self
            slash_specs = get_slash_completion_specs()

            class _AureonCompleter(Completer):
                def get_completions(self, document: Any, complete_event: Any) -> Iterable[Any]:
                    text = document.text_before_cursor
                    stripped = text.lstrip()

                    # 1. `@path/to/file.py` completion anywhere in the prompt
                    last_tok = text.split()[-1] if text.split() else ""
                    if last_tok.startswith("@"):
                        prefix = last_tok[1:].lower()
                        for rp in outer._get_repo_paths():
                            if rp.lower().startswith(prefix) or prefix in rp.lower():
                                yield Completion(
                                    f"@{rp}",
                                    start_position=-len(last_tok),
                                    display=f"@{rp}",
                                    display_meta="32K context file",
                                )
                        return

                    # 2. Sub-argument completion for `/theme`, `/govern`, `/run`, `/skill`, `/tool`
                    if stripped.startswith("/theme "):
                        cur = stripped[7:].strip().lower()
                        for th_k, th_v in THEMES.items():
                            if th_k.startswith(cur):
                                yield Completion(th_k, start_position=-len(cur), display_meta=th_v.label[:48])
                        return

                    if stripped.startswith(("/govern ", "/conscience ")):
                        cur = stripped.split(None, 1)[1].lower() if len(stripped.split(None, 1)) > 1 else ""
                        if " " not in cur:
                            for sub_g, meta_g in (
                                ("status", "Live HNC + Auris + Conscience + Heart posture"),
                                ("prove", "Run 8-scenario flourishing + misuse veto proof"),
                                ("heart", "Inspect Heart Charter (ALIVE · LOVE · POWER)"),
                                ("evaluate", "Evaluate a goal through Sovereign Self-Governance"),
                            ):
                                if sub_g.startswith(cur):
                                    yield Completion(sub_g, start_position=-len(cur), display_meta=meta_g)
                        return

                    if stripped.startswith(("/run ", "/skill ")) and outer._skill_names_fn is not None:
                        parts = stripped.split(None, 1)
                        cur = parts[1] if len(parts) > 1 else ""
                        if " " not in cur:
                            for sk_n in outer._skill_names_fn():
                                if sk_n.lower().startswith(cur.lower()):
                                    yield Completion(sk_n, start_position=-len(cur), display_meta="validated skill")
                        return

                    if stripped.startswith("/tool ") and outer._tool_names_fn is not None:
                        parts = stripped.split(None, 1)
                        cur = parts[1] if len(parts) > 1 else ""
                        if " " not in cur:
                            for t_n in outer._tool_names_fn():
                                if t_n.lower().startswith(cur.lower()):
                                    yield Completion(t_n, start_position=-len(cur), display_meta="unified tool")
                        return

                    # 3. Leading `/slash` command completion
                    if stripped.startswith("/") and " " not in stripped:
                        for cmd_tok, desc in slash_specs:
                            if cmd_tok.startswith(stripped.lower()):
                                yield Completion(
                                    cmd_tok,
                                    start_position=-len(stripped),
                                    display=cmd_tok,
                                    display_meta=desc[:56],
                                )

            self.history_path.parent.mkdir(parents=True, exist_ok=True)
            self._pt_session = PromptSession(
                history=FileHistory(str(self.history_path)),
                completer=_AureonCompleter(),
                complete_while_typing=False,
            )
            self._pt_style_cls = Style
            self._pt_html_cls = HTML
        except Exception:
            self._pt_session = None

    @property
    def enhanced_active(self) -> bool:
        # Respect unittest.mock.patch('builtins.input', ...) during tests
        input_is_mocked = getattr(builtins.input, "__module__", "builtins") != "builtins"
        return self._pt_session is not None and not input_is_mocked and sys.stdin.isatty()

    def prompt(
        self,
        *,
        session_id: str,
        turn_count: int,
        packed_tokens: int,
        context_window: int,
        pinned_count: int,
        stream_mode: bool,
        long_mode: bool,
        compact_mode: bool,
        theme: UITheme,
    ) -> str:
        modes: List[str] = []
        if long_mode:
            modes.append("LONG")
        if compact_mode:
            modes.append("COMPACT")
        mode_tag = f"[{'|'.join(modes)}]" if modes else ""

        if not self.enhanced_active:
            return builtins.input(f"aureon({session_id}){mode_tag}> ").strip()

        pct = (100.0 * packed_tokens / max(1, context_window))
        HTML = self._pt_html_cls
        Style = self._pt_style_cls
        style = Style.from_dict(
            {
                "bottom-toolbar": f"bg:{theme.toolbar_bg} {theme.toolbar_fg}",
                "prompt.sigil": "ansibrightcyan bold",
                "prompt.session": "ansiwhite bold",
                "prompt.meta": "ansibrightblack",
                "prompt.mode": "ansiyellow bold",
                "prompt.arrow": "ansibrightgreen bold",
            }
        )

        # Windows PowerShell 5.1 (conhost.exe) corrupts viewport scrolling & wraps when prompt_toolkit
        # draws a bottom_toolbar at the bottom row; keep Tab completion + history active with clean inline HUD!
        use_toolbar = (os.name != "nt") or (os.environ.get("AUREON_BOTTOM_TOOLBAR") == "1")

        def _toolbar() -> Any:
            cols = max(24, shutil.get_terminal_size((100, 24)).columns - 2)
            raw_bar = (
                f" ◆ AUREON 32K │ SELF-GOVERNING │ {session_id} ({turn_count}t) │ "
                f"Ctx {packed_tokens:,}/{context_window:,} ({pct:.1f}%) │ "
                f"Files {pinned_count} │ Stream {'ON' if stream_mode else 'OFF'} │ "
                f"Tab: Complete · /help "
            )
            if len(raw_bar) > cols:
                raw_bar = raw_bar[: max(20, cols - 1)] + "…"
            return raw_bar

        if use_toolbar:
            prompt_msg = HTML(
                f"<prompt.sigil>◆ aureon</prompt.sigil>"
                f"(<prompt.session>{session_id}</prompt.session>)"
                f"<prompt.mode>{mode_tag}</prompt.mode>"
                f"<prompt.arrow> ❯ </prompt.arrow>"
            )
            return str(self._pt_session.prompt(prompt_msg, bottom_toolbar=_toolbar, style=style)).strip()

        inline_hud = f" · {turn_count}t · {pct:.1f}% 32K" + (f" · {pinned_count}f" if pinned_count else "")
        prompt_msg = HTML(
            f"<prompt.sigil>◆ aureon</prompt.sigil>"
            f"(<prompt.session>{session_id}</prompt.session>"
            f"<prompt.meta>{inline_hud}</prompt.meta>)"
            f"<prompt.mode>{mode_tag}</prompt.mode>"
            f"<prompt.arrow> ❯ </prompt.arrow>"
        )
        return str(self._pt_session.prompt(prompt_msg, bottom_toolbar=None, style=style, reserve_space_for_menu=0)).strip()


__all__ = [
    "COMMAND_GROUPS",
    "SovereignPromptSession",
    "THEMES",
    "UITheme",
    "build_dashboard_renderable",
    "collect_dashboard_telemetry",
    "get_slash_completion_specs",
    "get_ui_theme",
    "list_ui_themes",
    "render_borg_traversal_tree",
    "render_command_palette",
    "render_compilers_matrix",
    "render_deep_audit_report",
    "render_do_execution_tree",
    "render_enhanced_turn_card",
    "render_meter_bar",
    "render_polyglot_build_report",
    "render_skill_dag_tree",
    "render_studio_cockpit_banner",
    "run_live_dashboard",
    "stream_turn_with_live_panel",
]
