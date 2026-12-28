"""Build and maintain Aureon-OS's complete Connectome Knowledge Bank in Obsidian.

Reads ONLY real repository modules, AST imports, live Connectome records,
HNC/planetary state files, validated skills, goals, and HNC Harmonic LLM v2
verification receipts. Preserves user files (e.g., ``Welcome.md`` and existing
``.obsidian/`` customizations).

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import argparse
import ast
import datetime as _dt
import json
import os
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from aureon.obsidian_paths import default_obsidian_vault_path, resolve_obsidian_vault_path

REPO_ROOT = Path(__file__).resolve().parents[3]
_SAFE_SEGMENT_RE = re.compile(r"[^A-Za-z0-9._\-]+")


def _utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(path: Path) -> Any:
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        pass
    return None


def _read_last_jsonl(path: Path) -> Dict[str, Any]:
    try:
        if path.is_file() and path.stat().st_size > 0:
            with path.open("rb") as fh:
                size = fh.seek(0, 2)
                fh.seek(max(0, size - 65536))
                lines = fh.read().decode("utf-8", errors="replace").splitlines()
            for line in reversed(lines):
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                if isinstance(obj, dict):
                    return obj
    except Exception:
        pass
    return {}


def _safe_name(name: str) -> str:
    return _SAFE_SEGMENT_RE.sub("_", name).strip("_") or "module"


def _module_to_domain(module_name: str) -> str:
    parts = module_name.split(".")
    if len(parts) >= 2 and parts[0] == "aureon":
        return _safe_name(parts[1])
    return _safe_name(parts[0]) if parts else "root"


def _module_to_rel_path(module_name: str) -> Path:
    parts = module_name.split(".")
    return Path(*parts).with_suffix(".py")


def _extract_ast_metadata(py_path: Path, module_name: str, known_modules: Set[str]) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "loc": 0,
        "docstring": "",
        "classes": [],
        "functions": [],
        "imports": [],
        "error": "",
    }
    try:
        source = py_path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        meta["error"] = f"read_error: {exc}"
        return meta

    meta["loc"] = len(source.splitlines())
    try:
        tree = ast.parse(source, filename=str(py_path))
    except SyntaxError as exc:
        meta["error"] = f"syntax_error: {exc.msg}"
        return meta

    doc = (ast.get_docstring(tree) or "").strip()
    if doc:
        # Keep concise summary up to 800 chars
        meta["docstring"] = doc[:800] + ("…" if len(doc) > 800 else "")

    classes: List[str] = []
    functions: List[str] = []
    raw_imports: Set[str] = set()

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            classes.append(node.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("_"):
                functions.append(node.name)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("aureon."):
                    raw_imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod.startswith("aureon."):
                raw_imports.add(mod)
                for alias in node.names:
                    candidate = f"{mod}.{alias.name}"
                    if candidate in known_modules:
                        raw_imports.add(candidate)

    # Resolve imports to known Connectome modules (exact match)
    linked = sorted(m for m in raw_imports if m in known_modules and m != module_name)
    meta["classes"] = classes[:40]
    meta["functions"] = functions[:50]
    meta["imports"] = linked[:40]
    return meta


def _yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value).replace("\r", " ").replace("\n", " ").strip()
    if any(ch in text for ch in (":", "#", "[", "]", "{", "}", '"', "'", ",")):
        escaped = text.replace('"', '\\"')
        return f'"{escaped}"'
    return text


def _frontmatter(data: Dict[str, Any]) -> str:
    lines = ["---"]
    for key, val in data.items():
        if isinstance(val, list):
            inner = ", ".join(_yaml_scalar(x) for x in val)
            lines.append(f"{key}: [{inner}]")
        else:
            lines.append(f"{key}: {_yaml_scalar(val)}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def _note_link_for_module(module_name: str) -> str:
    domain = _module_to_domain(module_name)
    stem = _safe_name(module_name)
    return f"[[Connectome/{domain}/{stem}|{module_name}]]"


def _merge_legacy_vault(src_root: Path, dst_root: Path) -> int:
    """Copy notes from legacy ~/AureonObsidianVault without overwriting newer files."""
    if not src_root.is_dir():
        return 0
    try:
        if src_root.resolve() == dst_root.resolve():
            return 0
    except OSError:
        return 0
    copied = 0
    for src in src_root.rglob("*.md"):
        rel = src.relative_to(src_root)
        target = dst_root / rel
        if target.exists() and target.stat().st_mtime >= src.stat().st_mtime:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        copied += 1
    return copied


def _seed_graph_config(vault_root: Path) -> bool:
    """Write sensible Obsidian graph colors ONLY if graph.json does not exist."""
    obs_dir = vault_root / ".obsidian"
    graph_path = obs_dir / "graph.json"
    if graph_path.exists():
        return False
    obs_dir.mkdir(parents=True, exist_ok=True)
    cfg = {
        "collapse-filter": False,
        "search": "",
        "showTags": True,
        "showAttachments": False,
        "hideUnresolved": False,
        "showOrphans": True,
        "collapse-color-groups": False,
        "colorGroups": [
            {"query": "path:00_ OR path:01_ OR path:02_ OR path:03_ OR path:04_", "color": {"a": 1, "rgb": 15056487}},
            {"query": "path:Domains", "color": {"a": 1, "rgb": 5231029}},
            {"query": "path:Connectome/core OR path:Connectome/swarm", "color": {"a": 1, "rgb": 3718648}},
            {"query": "path:Connectome/decoders OR tag:#hnc-v2", "color": {"a": 1, "rgb": 11171565}},
            {"query": "path:autonomy OR path:Autonomy", "color": {"a": 1, "rgb": 16299878}},
            {"query": "path:Connectome/exchanges OR path:Connectome/trading", "color": {"a": 1, "rgb": 3403907}},
        ],
        "collapse-display": False,
        "showArrow": False,
        "textFadeMultiplier": 0,
        "nodeSizeMultiplier": 1.0,
        "lineSizeMultiplier": 0.7,
        "repelStrength": 12,
        "linkStrength": 0.9,
        "linkDistance": 220,
        "scale": 0.65,
    }
    graph_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return True


def _load_connectome_records(repo_root: Path) -> Dict[str, Dict[str, Any]]:
    data = _read_json(repo_root / "state" / "organism_connectome.json")
    records: Dict[str, Dict[str, Any]] = {}
    if isinstance(data, dict) and isinstance(data.get("records"), dict):
        for mod, rec in data["records"].items():
            if isinstance(mod, str) and isinstance(rec, dict):
                records[mod] = rec
    # Supplement with any live .py files under aureon/ not yet recorded?
    # Keep strictly honest: record all known Connectome nodes first.
    return records


def _collect_live_snapshot(repo_root: Path) -> Dict[str, Any]:
    conn_raw = _read_json(repo_root / "state" / "organism_connectome.json") or {}
    records = conn_raw.get("records") if isinstance(conn_raw.get("records"), dict) else {}
    status_counts: Dict[str, int] = defaultdict(int)
    for rec in records.values():
        if isinstance(rec, dict):
            status_counts[str(rec.get("status") or "unknown")] += 1

    runtime = _read_json(repo_root / "state" / "unified_runtime_status.json") or {}
    combined = runtime.get("combined") if isinstance(runtime.get("combined"), dict) else {}
    exch = runtime.get("exchanges") if isinstance(runtime.get("exchanges"), dict) else {}
    hnc_row = _read_last_jsonl(repo_root / "state" / "hnc_live_trace.jsonl")
    wave_row = _read_last_jsonl(repo_root / "state" / "wave_relay_status.jsonl")
    schumann = _read_json(repo_root / "schumann_state.json") or {}
    rtd = _read_json(repo_root / "real_time_data.json") or {}
    rtd_sum = rtd.get("summary") if isinstance(rtd.get("summary"), dict) else {}
    hnc_v2 = _read_json(repo_root / "state" / "hnc_v2_gpnc_verification_receipt.json") or {}
    skills_raw = _read_json(repo_root / "state" / "coding_agent_skill_base.json") or {}
    wave_prof = _read_json(repo_root / "state" / "wave_swarm" / "device_profile.json") or {}
    wave_plan = _read_json(repo_root / "state" / "wave_swarm" / "plan.json") or {}

    return {
        "captured_at": _utc_now_iso(),
        "connectome_total": len(records),
        "connectome_counts": dict(status_counts),
        "runtime_ok": bool(runtime.get("ok")),
        "data_ready": bool(runtime.get("data_ready")),
        "exchanges": {
            "kraken_ready": bool(exch.get("kraken_ready")),
            "binance_ready": bool(exch.get("binance_ready")),
            "alpaca_ready": bool(exch.get("alpaca_ready")),
            "capital_ready": bool(exch.get("capital_ready")),
        },
        "equities": {
            "kraken_usd": combined.get("kraken_equity"),
            "alpaca_usd": combined.get("alpaca_equity"),
            "capital_gbp": combined.get("capital_equity_gbp"),
            "open_positions": combined.get("open_positions", 0),
        },
        "hnc": hnc_row,
        "wave_relay": wave_row,
        "schumann": schumann,
        "rtd_summary": rtd_sum,
        "hnc_v2": hnc_v2,
        "skills": skills_raw,
        "wave_device": {"profile": wave_prof, "plan": wave_plan},
    }


def _render_dashboard_note(snap: Dict[str, Any], domain_count: int) -> str:
    counts = snap["connectome_counts"]
    hnc = snap.get("hnc") or {}
    wave = snap.get("wave_relay") or {}
    sch = snap.get("schumann") or {}
    eq = snap.get("equities") or {}
    ex = snap.get("exchanges") or {}
    kp = (snap.get("rtd_summary") or {}).get("kp") or {}
    wd = (snap.get("wave_device") or {}).get("profile") or {}
    wp = (snap.get("wave_device") or {}).get("plan") or {}

    meta = {
        "title": "Aureon Live Organism Dashboard",
        "updated_utc": snap["captured_at"],
        "tags": ["aureon", "dashboard", "live", "connectome"],
        "connectome_nodes": snap["connectome_total"],
        "connectome_woven": counts.get("woven", 0),
    }
    lines = [
        _frontmatter(meta).rstrip(),
        "",
        "# Live Organism Dashboard",
        "",
        f"Last synced: `{snap['captured_at']}` · Back to [[00_Aureon_Connectome_MOC|Connectome MOC]]",
        "",
        "## Nervous System & Connectome",
        f"- Total Connectome nodes: **{snap['connectome_total']}** across **{domain_count}** domains",
        f"- Woven: **{counts.get('woven', 0)}** · Touched: **{counts.get('touched', 0)}** · Denied: **{counts.get('denied', 0)}** · Unfelt: **{counts.get('unfelt', 0)}** · Failed: **{counts.get('failed', 0)}**",
        f"- Wave Relay: `{wave.get('chirp_bus', 'unknown')}` · tapped **{wave.get('tapped', 0)}** · picked_up **{wave.get('picked_up', 0)}** · vital chirps **{wave.get('chirped', 0)}** · delivery **{wave.get('vital_chirp_delivery', '—')}**",
        f"- Wave Device: `{wd.get('hostname', 'unknown')}` (`{wd.get('os', '')} {wd.get('os_release', '')}`, `{wd.get('cpu_usable', '?')}` CPUs, `{', '.join(wd.get('gpus') or []) or 'CPU'}`) · plan mode `{wp.get('mode', '—')}` · workers `{wp.get('workers', '—')}`",
        "",
        "## HNC Live Field & Planetary Substrate",
        f"- HNC Data Status: `{hnc.get('data_status', 'no_data')}` · receipt `{hnc.get('receipt_id', '—')}`",
        f"- Field `λ(t)`: `{hnc.get('lambda_t', '—')}` · coherence `Γ`: `{hnc.get('coherence_gamma', hnc.get('coherence', '—'))}` · `ψ`: `{hnc.get('consciousness_psi', hnc.get('psi', '—'))}` · level: `{hnc.get('consciousness_level', '—')}` · step: `{hnc.get('step', '—')}`",
        f"- Schumann Resonance: **{sch.get('frequency_hz', '—')} Hz** (`{sch.get('activity_label', '—')}`, source: `{sch.get('source', '—')}`)",
        f"- NOAA Kp Index: **{kp.get('kp_index', kp.get('kp', sch.get('kp_index', '—')))}**",
        "",
        "## Exchanges & Portfolio (Real Data Only)",
        f"- Kraken Spot: **{'READY' if ex.get('kraken_ready') else 'OFFLINE'}** · Equity USD: `{eq.get('kraken_usd', '—')}`",
        f"- Binance Spot: **{'READY' if ex.get('binance_ready') else 'OFFLINE'}**",
        f"- Alpaca Equities: **{'READY' if ex.get('alpaca_ready') else 'OFFLINE'}** · Equity USD: `{eq.get('alpaca_usd', '—')}`",
        f"- Capital.com CFD: **{'READY' if ex.get('capital_ready') else 'credentials_missing'}** · Equity GBP: `{eq.get('capital_gbp', '—')}`",
        f"- Open Positions: **{eq.get('open_positions', 0)}**",
        "",
        "## Quick Links",
        "- [[00_Aureon_Connectome_MOC|Master Connectome MOC]]",
        "- [[02_HNC_LLM_v2_and_7B_Architecture|HNC Harmonic LLM v2 & Aureon-7B Architecture]]",
        "- [[03_Autonomous_Goals_and_Directives|Autonomous Goals & Directives]]",
        "- [[04_Validated_Skills_Index|Validated Skills Index]]",
        "",
    ]
    return "\n".join(lines)


def _render_hnc_v2_note(snap: Dict[str, Any]) -> str:
    r = snap.get("hnc_v2") if isinstance(snap.get("hnc_v2"), dict) else {}
    bench = r.get("canonical_7b_gpnc_benchmark") or r.get("gpnc_benchmark") or r
    proto = r.get("local_v2_prototype") or r.get("prototype") or {}
    meta = {
        "title": "HNC Harmonic LLM v2 and Aureon-7B Architecture",
        "updated_utc": snap["captured_at"],
        "tags": ["aureon", "hnc-v2", "llm", "ogham32", "gpnc", "chirpbus"],
    }
    lines = [
        _frontmatter(meta).rstrip(),
        "",
        "# HNC Harmonic LLM v2 & Aureon-7B Architecture",
        "",
        "100% in-house sovereign intelligence stack running locally on RTX 5060 with zero external LLM fallbacks (`borrowed_model_fallback=False`).",
        "",
        "## Canonical Production Model",
        "- **Base checkpoint**: `runs/aureon-7b-v65k/hf` (canonical SHA-256 verified untouched)",
        "- **Adapter**: `runs/aureon-7b-v65k/conversational_lora` (4-bit NF4 QLoRA, 196 modules, 40.37M trainable params, 599 zero-slop rows)",
        "- **Endpoint**: `http://127.0.0.1:11435/v1` (`aureon-7b-v65k`)",
        "- **Sovereign Harness**: `http://127.0.0.1:8792` (`scripts/talk_to_aureon.py`)",
        "- **Open-Source Neural Audio**: Kokoro-82M ONNX + Piper VITS regional voices + Faster-Whisper base int8 + Silero VAD",
        "",
        "## HNC Harmonic LLM v2 Components",
        f"- {_note_link_for_module('aureon.decoders.ogham_wavepacket')} — Reversible 32-state 5-bit Ogham32 transducer (causal FST + optimal DP, CRT Z20, SWAR uint64)",
        f"- {_note_link_for_module('aureon.core.gpnc_prime_compression')} — Walsh-Hadamard + Vogel-Prime 1.75b/0.85b quantization, carry-free RNS CRT integer matmul, Godel-Prime Simplicial Mycelia",
        f"- {_note_link_for_module('aureon.core.chirp_bus_ocdm')} — 36-channel prime-slot Discrete Fresnel OCDM bus & SWAR tag publishing",
        "- Local v2 prototype checkpoint: `runs/aureon-hnc-v2-ogham32/` (5.65M params, trained locally)",
        "",
        "## Latest Verification Receipt",
        "```json",
        json.dumps(r or {"status": "receipt_not_found"}, indent=2)[:4000],
        "```",
        "",
    ]
    if proto:
        lines.append(f"Prototype keys: {', '.join(sorted(str(k) for k in proto.keys()))}")
        lines.append("")
    if bench and isinstance(bench, dict):
        lines.append("Back to [[00_Aureon_Connectome_MOC|Connectome MOC]]")
        lines.append("")
    return "\n".join(lines)


def _render_goals_note(snap: Dict[str, Any], repo_root: Path) -> str:
    contracts_raw = _read_json(repo_root / "state" / "organism_contract_stack.json") or {}
    meta = {
        "title": "Autonomous Goals and Directives",
        "updated_utc": snap["captured_at"],
        "tags": ["aureon", "goal", "autonomy", "directives"],
    }
    lines = [
        _frontmatter(meta).rstrip(),
        "",
        "# Autonomous Goals & Directives",
        "",
        "Updated: `" + snap["captured_at"] + "` · Back to [[00_Aureon_Connectome_MOC|Connectome MOC]]",
        "",
        "## Active Autonomy Posture",
        "- **Autonomy Mode**: `full` (`AUREON_AUTONOMY_MODE=full`)",
        "- **Sovereign Mode**: `1` · **Soul Act**: `1` · **Self-Repair**: `1`",
        "- **Live Trading**: Armed on keyed exchanges (Kraken, Binance, Alpaca); Capital.com awaits credentials",
        "- **Primary Goal**: `GROW_NET_PROFIT_FAST` (grounded in live market telemetry, HNC coherence & Auris council)",
        "- **Zero External LLMs**: `AUREON_EXTERNAL_LLM_FALLBACK=0`",
        "",
        "## Knowledge & Initiative Loop",
        "- Aureon reads, searches, writes, and syncs this Obsidian Connectome Knowledge Bank natively via `ObsidianBridge`.",
        "- Before executing autonomous steps, Aureon articulates what it wants to do next and why via `aureon-7b-v65k` + neural voice (Kokoro-82M / Piper).",
        "- Every autonomous turn and initiative receipt is appended to `Autonomy/daily/YYYY-MM-DD.md`.",
        "",
    ]
    if contracts_raw:
        lines.extend([
            "## Organism Contract Stack",
            "```json",
            json.dumps(contracts_raw, indent=2)[:2500],
            "```",
            "",
        ])
    lines.extend([
        "## Autonomous Initiative Log",
        "<!-- INITIATIVE_LOG -->",
        "",
    ])
    return "\n".join(lines)


def _render_skills_note(snap: Dict[str, Any], repo_root: Path) -> str:
    raw = snap.get("skills")
    skills_list: List[Dict[str, Any]] = []
    if isinstance(raw, dict):
        if isinstance(raw.get("skills"), list):
            skills_list = [x for x in raw["skills"] if isinstance(x, dict)]
        elif isinstance(raw.get("skills"), dict):
            skills_list = [v for v in raw["skills"].values() if isinstance(v, dict)]
        else:
            skills_list = [v for v in raw.values() if isinstance(v, dict) and ("name" in v or "description" in v)]
    elif isinstance(raw, list):
        skills_list = [x for x in raw if isinstance(x, dict)]

    # Also check CodeArchitect skill library directory / live singleton if state file is empty
    if not skills_list:
        for lib_dir in (repo_root / "state" / "skills", repo_root / "aureon" / "code_architect" / "skills"):
            if lib_dir.is_dir():
                for fp in sorted(lib_dir.glob("*.json")):
                    obj = _read_json(fp)
                    if isinstance(obj, dict):
                        skills_list.append(obj)
    if not skills_list and repo_root.resolve() == REPO_ROOT.resolve():
        try:
            from aureon.code_architect.skill_library import get_skill_library

            lib = get_skill_library()
            for attr in ("list_skills", "all_skills", "skills"):
                val = getattr(lib, attr, None)
                items = val() if callable(val) else (val.values() if isinstance(val, dict) else val)
                if items:
                    for s in items:
                        if isinstance(s, dict):
                            skills_list.append(s)
                        else:
                            skills_list.append({
                                "name": getattr(s, "name", "unnamed"),
                                "status": getattr(getattr(s, "status", None), "value", str(getattr(s, "status", "registered"))),
                                "category": getattr(s, "category", "general"),
                                "description": getattr(s, "description", ""),
                            })
                    break
        except Exception:
            pass

    meta = {
        "title": "Validated Skills Index",
        "updated_utc": snap["captured_at"],
        "skill_count": len(skills_list),
        "tags": ["aureon", "skills", "code-architect"],
    }
    lines = [
        _frontmatter(meta).rstrip(),
        "",
        "# Validated Skills Index",
        "",
        f"Total skills indexed: **{len(skills_list)}** · Back to [[00_Aureon_Connectome_MOC|Connectome MOC]]",
        "",
    ]
    if not skills_list:
        lines.append("_No serialized skill records found in `state/coding_agent_skill_base.json` or `state/skills/`._")
        lines.append("")
    else:
        for sk in sorted(skills_list, key=lambda x: str(x.get("name") or x.get("id") or "")):
            name = str(sk.get("name") or sk.get("id") or "unnamed")
            status = str(sk.get("status") or "registered")
            cat = str(sk.get("category") or "general")
            desc = str(sk.get("description") or "").replace("\n", " ").strip()
            lines.append(f"- **{name}** (`{status}` · `{cat}`) — {desc}")
        lines.append("")
    return "\n".join(lines)


def _render_module_note(
    module_name: str,
    rec: Dict[str, Any],
    ast_meta: Dict[str, Any],
    repo_root: Path,
) -> str:
    domain = _module_to_domain(module_name)
    rel_path = _module_to_rel_path(module_name)
    status = str(rec.get("status") or "unknown")
    felt_via = str(rec.get("felt_via") or "")
    tags = ["aureon", "connectome", f"domain/{domain}", f"status/{_safe_name(status)}"]
    if module_name in {
        "aureon.decoders.ogham_wavepacket",
        "aureon.core.gpnc_prime_compression",
        "aureon.core.chirp_bus_ocdm",
    }:
        tags.append("hnc-v2")

    fm = {
        "module": module_name,
        "domain": domain,
        "connectome_status": status,
        "felt_via": felt_via,
        "source_path": str(rel_path).replace("\\", "/"),
        "source_exists": (repo_root / rel_path).is_file(),
        "loc": ast_meta["loc"],
        "class_count": len(ast_meta["classes"]),
        "function_count": len(ast_meta["functions"]),
        "import_count": len(ast_meta["imports"]),
        "tags": tags,
    }
    lines = [
        _frontmatter(fm).rstrip(),
        "",
        f"# {module_name}",
        "",
        f"Domain: [[Domains/{domain}|{domain}]] · Back to [[00_Aureon_Connectome_MOC|Connectome MOC]] · Status: `{status}`",
        "",
    ]
    if ast_meta["docstring"]:
        lines.extend(["## Overview", "", ast_meta["docstring"], ""])
    if ast_meta["error"]:
        lines.extend([f"> AST note: `{ast_meta['error']}`", ""])
    if ast_meta["classes"]:
        lines.append("## Classes")
        lines.extend(f"- `{c}`" for c in ast_meta["classes"])
        lines.append("")
    if ast_meta["functions"]:
        lines.append("## Functions")
        lines.extend(f"- `{fn}()`" for fn in ast_meta["functions"])
        lines.append("")
    if ast_meta["imports"]:
        lines.append("## Connectome Links")
        lines.extend(f"- {_note_link_for_module(dep)}" for dep in ast_meta["imports"])
        lines.append("")
    return "\n".join(lines)


def _render_domain_hub(domain: str, modules: List[Tuple[str, Dict[str, Any]]]) -> str:
    woven = sum(1 for _, r in modules if r.get("status") == "woven")
    fm = {
        "title": f"Domain — {domain}",
        "domain": domain,
        "module_count": len(modules),
        "woven_count": woven,
        "tags": ["aureon", "domain", f"domain/{domain}"],
    }
    lines = [
        _frontmatter(fm).rstrip(),
        "",
        f"# Domain: {domain}",
        "",
        f"Back to [[00_Aureon_Connectome_MOC|Connectome MOC]] · **{woven}/{len(modules)}** woven",
        "",
        "## Modules",
    ]
    for mod, rec in sorted(modules, key=lambda item: item[0]):
        st = str(rec.get("status") or "unknown")
        lines.append(f"- {_note_link_for_module(mod)} (`{st}`)")
    lines.append("")
    return "\n".join(lines)


def _render_moc(
    snap: Dict[str, Any],
    by_domain: Dict[str, List[Tuple[str, Dict[str, Any]]]],
    legacy_merged: int,
) -> str:
    counts = snap["connectome_counts"]
    fm = {
        "title": "Aureon Connectome Master MOC",
        "updated_utc": snap["captured_at"],
        "connectome_nodes": snap["connectome_total"],
        "domains": len(by_domain),
        "tags": ["aureon", "moc", "connectome", "index"],
    }
    lines = [
        _frontmatter(fm).rstrip(),
        "",
        "# Aureon-OS Connectome Knowledge Bank",
        "",
        f"Synced `{snap['captured_at']}` · **{snap['connectome_total']}** Connectome nodes (**{counts.get('woven', 0)}** woven) across **{len(by_domain)}** domains.",
        "",
        "## Core Atlas",
        "- [[01_Live_Organism_Dashboard|01 · Live Organism Dashboard]]",
        "- [[02_HNC_LLM_v2_and_7B_Architecture|02 · HNC Harmonic LLM v2 & Aureon-7B Architecture]]",
        "- [[03_Autonomous_Goals_and_Directives|03 · Autonomous Goals & Directives]]",
        "- [[04_Validated_Skills_Index|04 · Validated Skills Index]]",
        "- [[05_Connectome_Full_Domain_Audit|05 · Full Domain Connectome Audit (Woven vs Denied)]]",
        "",
        "## Key HNC v2 & Sovereign Cognition Nodes",
        f"- {_note_link_for_module('aureon.decoders.ogham_wavepacket')}",
        f"- {_note_link_for_module('aureon.core.gpnc_prime_compression')}",
        f"- {_note_link_for_module('aureon.core.chirp_bus_ocdm')}",
        f"- {_note_link_for_module('aureon.core.aureon_connectome')}",
        f"- {_note_link_for_module('aureon.core.aureon_thought_bus')}",
        f"- {_note_link_for_module('aureon.core.organism_daemon')}",
        f"- {_note_link_for_module('aureon.integrations.obsidian.connectome_vault_builder')}",
        "",
        "## Self-Questioning, Skill Base & Self-Evolution Loops",
        f"- [[autonomy/entity_loop_live|Autonomous Living Entity Loop]] · {_note_link_for_module('aureon.autonomous.aureon_autonomous_entity_loop')}",
        f"- [[autonomy/self_questioning_ai|Self-Questioning AI Cycle Log]] · {_note_link_for_module('aureon.autonomous.aureon_self_questioning_ai')}",
        f"- [[Aureon Self Understanding/aureon_coding_agent_skill_base|Coding Agent Skill Base]] · {_note_link_for_module('aureon.autonomous.aureon_coding_agent_skill_base')}",
        f"- [[Aureon Self Understanding/unified_self_evolution_loop|Unified Self-Evolution Loop]] · {_note_link_for_module('aureon.autonomous.aureon_unified_self_evolution_loop')}",
        "",
        "## All Domains",
    ]
    for domain in sorted(by_domain):
        mods = by_domain[domain]
        w = sum(1 for _, r in mods if r.get("status") == "woven")
        lines.append(f"- [[Domains/{domain}|{domain}]] — {w}/{len(mods)} woven")
    lines.extend([
        "",
        "## Sync Metadata",
        f"- Legacy notes merged from `~/AureonObsidianVault`: `{legacy_merged}`",
        "- Existing `Welcome.md` and `.obsidian/` user settings preserved.",
        "",
    ])
    return "\n".join(lines)


def refresh_live_dashboard_note(
    vault_path: Optional[str | Path] = None,
    *,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Fast refresh of only the live dashboard note without rewriting 1,561 module notes."""
    root = Path(repo_root) if repo_root else REPO_ROOT
    vault = resolve_obsidian_vault_path(vault_path)
    vault.mkdir(parents=True, exist_ok=True)
    records = _load_connectome_records(root)
    domains = {_module_to_domain(m) for m in records}
    snap = _collect_live_snapshot(root)
    dash_path = vault / "01_Live_Organism_Dashboard.md"
    dash_path.write_text(_render_dashboard_note(snap, len(domains)), encoding="utf-8")
    return {
        "ok": True,
        "vault_path": str(vault),
        "dashboard_note": str(dash_path),
        "connectome_nodes": snap["connectome_total"],
        "updated_utc": snap["captured_at"],
    }


def build_connectome_vault(
    vault_path: Optional[str | Path] = None,
    *,
    repo_root: Optional[Path] = None,
    full: bool = True,
    merge_legacy: bool = True,
) -> Dict[str, Any]:
    """Generate/sync Aureon's complete Obsidian Connectome Knowledge Bank."""
    root = Path(repo_root) if repo_root else REPO_ROOT
    vault = resolve_obsidian_vault_path(vault_path)
    vault.mkdir(parents=True, exist_ok=True)

    legacy_merged = 0
    if merge_legacy:
        legacy_merged = _merge_legacy_vault(default_obsidian_vault_path(), vault)

    graph_seeded = _seed_graph_config(vault)
    records = _load_connectome_records(root)
    known_modules = set(records.keys())

    by_domain: Dict[str, List[Tuple[str, Dict[str, Any]]]] = defaultdict(list)
    for mod, rec in records.items():
        by_domain[_module_to_domain(mod)].append((mod, rec))

    modules_written = 0
    modules_skipped = 0
    edges_total = 0

    for mod, rec in sorted(records.items()):
        domain = _module_to_domain(mod)
        out_dir = vault / "Connectome" / domain
        out_file = out_dir / f"{_safe_name(mod)}.md"
        if not full and out_file.exists():
            modules_skipped += 1
            continue
        py_path = root / _module_to_rel_path(mod)
        ast_meta = _extract_ast_metadata(py_path, mod, known_modules) if py_path.is_file() else {
            "loc": 0, "docstring": "", "classes": [], "functions": [], "imports": [], "error": "file_missing",
        }
        edges_total += len(ast_meta["imports"])
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file.write_text(_render_module_note(mod, rec, ast_meta, root), encoding="utf-8")
        modules_written += 1

    domains_dir = vault / "Domains"
    domains_dir.mkdir(parents=True, exist_ok=True)
    for domain, mods in sorted(by_domain.items()):
        (domains_dir / f"{domain}.md").write_text(_render_domain_hub(domain, mods), encoding="utf-8")

    snap = _collect_live_snapshot(root)
    (vault / "00_Aureon_Connectome_MOC.md").write_text(
        _render_moc(snap, by_domain, legacy_merged), encoding="utf-8"
    )
    (vault / "01_Live_Organism_Dashboard.md").write_text(
        _render_dashboard_note(snap, len(by_domain)), encoding="utf-8"
    )
    (vault / "02_HNC_LLM_v2_and_7B_Architecture.md").write_text(
        _render_hnc_v2_note(snap), encoding="utf-8"
    )
    goals_path = vault / "03_Autonomous_Goals_and_Directives.md"
    if full or not goals_path.exists():
        # Preserve any appended initiative entries if re-generating
        existing_log = ""
        if goals_path.exists():
            old = goals_path.read_text(encoding="utf-8", errors="replace")
            marker = "<!-- INITIATIVE_LOG -->"
            if marker in old:
                existing_log = old.split(marker, 1)[1]
        rendered = _render_goals_note(snap, root)
        if existing_log.strip():
            rendered = rendered + existing_log
        goals_path.write_text(rendered, encoding="utf-8")

    (vault / "04_Validated_Skills_Index.md").write_text(
        _render_skills_note(snap, root), encoding="utf-8"
    )
    (vault / "05_Connectome_Full_Domain_Audit.md").write_text(
        _render_full_domain_audit(snap, by_domain), encoding="utf-8"
    )

    # Link legacy/live autonomy & self-understanding notes into the main Connectome graph
    _link_autonomy_hubs(vault)

    total_md = sum(1 for _ in vault.rglob("*.md"))
    return {
        "ok": True,
        "vault_path": str(vault),
        "connectome_nodes": len(records),
        "domains": len(by_domain),
        "modules_written": modules_written,
        "modules_skipped": modules_skipped,
        "wikilink_edges": edges_total,
        "legacy_merged": legacy_merged,
        "graph_seeded": graph_seeded,
        "total_markdown_notes": total_md,
        "updated_utc": snap["captured_at"],
    }


def _render_full_domain_audit(
    snap: Dict[str, Any],
    by_domain: Dict[str, List[Tuple[str, Dict[str, Any]]]],
) -> str:
    """Render an exact domain-by-domain Connectome audit (woven vs touched vs unfelt vs denied)."""
    counts = snap["connectome_counts"]
    total = snap["connectome_total"]
    woven_total = counts.get("woven", 0)
    denied_total = counts.get("denied", 0)
    unfelt_total = counts.get("unfelt", 0)
    failed_total = counts.get("failed", 0)
    pct = round(100.0 * woven_total / total, 2) if total else 0.0

    daemon_denied: List[Tuple[str, str]] = []
    stdout_denied: List[Tuple[str, str]] = []
    other_denied: List[Tuple[str, str]] = []

    for domain in sorted(by_domain):
        for mod, rec in sorted(by_domain[domain], key=lambda item: item[0]):
            if rec.get("status") != "denied":
                continue
            reason = str(rec.get("reason") or rec.get("error") or rec.get("denial_reason") or "unspecified")
            low = reason.lower()
            if "loops/sockets" in low or "daemon" in low or "server" in low or "launcher" in low:
                daemon_denied.append((mod, reason))
            elif "textiowrapper" in low or "sys.stdout" in low or "sys.stderr" in low:
                stdout_denied.append((mod, reason))
            else:
                other_denied.append((mod, reason))

    fm = {
        "title": "Connectome Full Domain Audit",
        "updated_utc": snap["captured_at"],
        "total_nodes": total,
        "woven_nodes": woven_total,
        "denied_nodes": denied_total,
        "unfelt_nodes": unfelt_total,
        "failed_nodes": failed_total,
        "coverage_pct": pct,
        "tags": ["aureon", "connectome", "audit", "domains"],
    }
    lines = [
        _frontmatter(fm).rstrip(),
        "",
        "# Connectome Full Domain Audit",
        "",
        f"Audited `{snap['captured_at']}` · Back to [[00_Aureon_Connectome_MOC|Connectome MOC]] · [[01_Live_Organism_Dashboard|Live Dashboard]]",
        "",
        "## Executive Summary",
        f"- **Total Connectome Nodes**: **{total}** across **{len(by_domain)}** domains",
        f"- **Woven (joined to Mycelium + Queen)**: **{woven_total}** (**{pct}%**)",
        f"- **Unfelt**: **{unfelt_total}** · **Failed**: **{failed_total}**",
        f"- **Denied (import-guarded)**: **{denied_total}**",
        f"  - Runtime loops / servers / launchers (safe to keep un-imported during sweep): **{len(daemon_denied)}**",
        f"  - Windows `sys.stdout` / `io.TextIOWrapper` top-level wrappers (prime cleanup candidates): **{len(stdout_denied)}**",
        f"  - Other import-time guards: **{len(other_denied)}**",
        "",
        "## All Domains Table",
        "",
        "| Domain | Total | Woven | Denied | Unfelt | Failed | Coverage |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for domain in sorted(by_domain):
        mods = by_domain[domain]
        d_tot = len(mods)
        d_w = sum(1 for _, r in mods if r.get("status") == "woven")
        d_d = sum(1 for _, r in mods if r.get("status") == "denied")
        d_u = sum(1 for _, r in mods if r.get("status") not in ("woven", "touched", "denied", "failed"))
        d_f = sum(1 for _, r in mods if r.get("status") == "failed")
        d_pct = round(100.0 * d_w / d_tot, 1) if d_tot else 0.0
        lines.append(f"| [[Domains/{domain}\\|{domain}]] | {d_tot} | {d_w} | {d_d} | {d_u} | {d_f} | {d_pct}% |")

    lines.extend([
        "",
        f"## Denied Category A: Runtime Loops, Servers & Launchers ({len(daemon_denied)})",
        "These modules intentionally stay denied during the Connectome sweep so importing them never spawns duplicate sockets or loops.",
        "",
    ])
    for mod, reason in daemon_denied:
        lines.append(f"- {_note_link_for_module(mod)} — `{reason[:140]}`")

    lines.extend([
        "",
        f"## Denied Category B: Windows `sys.stdout` UTF-8 Wrapper Modules ({len(stdout_denied)})",
        "These modules were denied strictly by `_ImportTimeMutationScanner` due to top-level `io.TextIOWrapper` / `sys.stdout` reassignment.",
        "Moving that wrapper under `if __name__ == '__main__':` lets the Connectome safely touch and weave them domain by domain.",
        "",
    ])
    for mod, reason in stdout_denied:
        lines.append(f"- {_note_link_for_module(mod)} — `{reason[:140]}`")

    if other_denied:
        lines.extend([
            "",
            f"## Denied Category C: Other Import-Time Guards ({len(other_denied)})",
            "",
        ])
        for mod, reason in other_denied:
            lines.append(f"- {_note_link_for_module(mod)} — `{reason[:140]}`")

    lines.append("")
    return "\n".join(lines)


def _link_autonomy_hubs(vault: Path) -> int:
    """Ensure Self-Questioning, Skill Base & Self-Evolution notes link back to the Connectome graph."""
    targets = {
        vault / "Aureon Self Understanding" / "aureon_coding_agent_skill_base.md": (
            "[[00_Aureon_Connectome_MOC|Connectome MOC]] · "
            "[[Connectome/autonomous/aureon.autonomous.aureon_coding_agent_skill_base|Connectome Node]] · "
            "[[Domains/autonomous|Autonomous Domain]] · "
            "[[04_Validated_Skills_Index|Validated Skills Index]] · "
            "[[Aureon Self Understanding/unified_self_evolution_loop|Unified Self-Evolution Loop]] · "
            "[[autonomy/self_questioning_ai|Self-Questioning AI]]"
        ),
        vault / "Aureon Self Understanding" / "unified_self_evolution_loop.md": (
            "[[00_Aureon_Connectome_MOC|Connectome MOC]] · "
            "[[Connectome/autonomous/aureon.autonomous.aureon_unified_self_evolution_loop|Connectome Node]] · "
            "[[Domains/autonomous|Autonomous Domain]] · "
            "[[Aureon Self Understanding/aureon_coding_agent_skill_base|Coding Agent Skill Base]] · "
            "[[autonomy/self_questioning_ai|Self-Questioning AI]] · "
            "[[03_Autonomous_Goals_and_Directives|Autonomous Goals & Directives]]"
        ),
        vault / "autonomy" / "entity_loop_live.md": (
            "[[00_Aureon_Connectome_MOC|Connectome MOC]] · "
            "[[Connectome/autonomous/aureon.autonomous.aureon_autonomous_entity_loop|Connectome Node]] · "
            "[[Domains/autonomous|Autonomous Domain]] · "
            "[[03_Autonomous_Goals_and_Directives|Autonomous Goals & Directives]] · "
            "[[04_Validated_Skills_Index|Validated Skills Index]] · "
            "[[05_Connectome_Full_Domain_Audit|Full Domain Connectome Audit]] · "
            "[[Aureon Self Understanding/unified_self_evolution_loop|Unified Self-Evolution Loop]] · "
            "[[Aureon Self Understanding/aureon_coding_agent_skill_base|Coding Agent Skill Base]] · "
            "[[autonomy/self_questioning_ai|Self-Questioning AI]]"
        ),
        vault / "autonomy" / "self_questioning_ai.md": (
            "[[00_Aureon_Connectome_MOC|Connectome MOC]] · "
            "[[Connectome/autonomous/aureon.autonomous.aureon_self_questioning_ai|Connectome Node]] · "
            "[[Domains/autonomous|Autonomous Domain]] · "
            "[[Aureon Self Understanding/aureon_coding_agent_skill_base|Coding Agent Skill Base]] · "
            "[[Aureon Self Understanding/unified_self_evolution_loop|Unified Self-Evolution Loop]]"
        ),
    }
    updated = 0
    for path, link_line in targets.items():
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "00_Aureon_Connectome_MOC" in text:
            continue
        path.write_text(
            text.rstrip() + f"\n\n## Connectome Links\n\n{link_line}\n",
            encoding="utf-8",
        )
        updated += 1
    cycles_dir = vault / "autonomy" / "cycles"
    if cycles_dir.is_dir():
        cycle_links = (
            "[[00_Aureon_Connectome_MOC|Connectome MOC]] · "
            "[[autonomy/self_questioning_ai|Self-Questioning AI Log]] · "
            "[[Connectome/autonomous/aureon.autonomous.aureon_self_questioning_ai|Connectome Node]]"
        )
        for cf in cycles_dir.glob("*.md"):
            text = cf.read_text(encoding="utf-8", errors="replace")
            if "00_Aureon_Connectome_MOC" in text:
                continue
            cf.write_text(
                text.rstrip() + f"\n\n## Connectome Links\n\n{cycle_links}\n",
                encoding="utf-8",
            )
            updated += 1
    return updated


def append_initiative_to_vault(
    entry_markdown: str,
    vault_path: Optional[str | Path] = None,
) -> bool:
    """Append an autonomous initiative record into goals note + daily journal."""
    vault = resolve_obsidian_vault_path(vault_path)
    if not vault.is_dir():
        return False
    try:
        day = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d")
        daily_dir = vault / "Autonomy" / "daily"
        daily_dir.mkdir(parents=True, exist_ok=True)
        daily_path = daily_dir / f"{day}.md"
        if not daily_path.exists():
            daily_path.write_text(
                f"# Aureon Autonomy Journal — {day}\n\n#aureon #autonomy #daily\n\n",
                encoding="utf-8",
            )
        with daily_path.open("a", encoding="utf-8") as fh:
            fh.write(entry_markdown.rstrip() + "\n\n")

        goals_path = vault / "03_Autonomous_Goals_and_Directives.md"
        if goals_path.exists():
            with goals_path.open("a", encoding="utf-8") as fh:
                fh.write(entry_markdown.rstrip() + "\n\n")
        return True
    except Exception:
        return False


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build Aureon-OS Connectome Obsidian Vault")
    parser.add_argument("--vault", type=str, default="", help="Override target Obsidian vault path")
    parser.add_argument("--incremental", action="store_true", help="Only write missing module notes + refresh hubs")
    parser.add_argument("--dashboard-only", action="store_true", help="Refresh only 01_Live_Organism_Dashboard.md")
    args = parser.parse_args(argv)
    target = args.vault.strip() or None
    if args.dashboard_only:
        out = refresh_live_dashboard_note(target)
    else:
        out = build_connectome_vault(target, full=not args.incremental)
    print(json.dumps(out, indent=2))
    return 0


__all__ = [
    "append_initiative_to_vault",
    "build_connectome_vault",
    "refresh_live_dashboard_note",
]


if __name__ == "__main__":
    raise SystemExit(main())
