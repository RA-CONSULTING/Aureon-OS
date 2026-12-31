#!/usr/bin/env python3
"""Universal Build-Scale Telemetry, Code-Type Accounting, Layer-Stack Mapper & Puzzle Seam Verifier.

Computes 100% real, on-disk structural accounting for EVERY system Aureon-OS builds —
whether a multi-layer GPU Game, a Full-Stack SaaS Platform, a Desktop/Web App, or a
Multi-Page Interactive Website:

  1. Exact Code Accounting (scanned directly from materialized files on disk):
       - Total files, total lines, executable non-blank/non-comment LOC, comment lines,
         blank lines, bytes, and KB.
       - Per-language / code-type breakdown (JavaScript ES Modules, Python, HTML5, CSS3,
         Rust, SQL, Config/JSON/TOML) with file counts, LOC, % share, and KB.
  2. Structural Complexity Accounting (AST + static lexical analysis):
       - Classes, functions, ES exports/imports, REST API routes, SQLite tables,
         HTML5 landmarks, CSS rule blocks, and automated test assertions.
  3. 6-Layer Complex Architecture Stack Mapping (L1 -> L6):
       - L1: Persistence, Data Schema & Blueprints
       - L2: Backend Server, REST API & Native Compute
       - L3: Core World, Domain Engine & Routing
       - L4: Composable Systems, Mechanics, Audio & Services
       - L5: UI, Graphics Renderer, Markup & Design System
       - L6: Security, Verification & Live Back-Tests
  4. Puzzle Seam Integrity Verification (`verify_puzzle_seams`):
       - Verifies that every HTML `<script>`/`<link>` asset path resolves on disk,
         every JS relative ES `import` resolves to an existing module whose exports match,
         and every frontend `/api/...` fetch call binds to a real backend route.

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import ast
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

_IGNORE_DIRS = {"__pycache__", "node_modules", ".git", "target", ".venv", "dist", ".pytest_cache"}
_IGNORE_EXTS = {".db", ".db-wal", ".db-shm", ".sqlite", ".sqlite3", ".pyc", ".pyo", ".png", ".jpg", ".ico", ".wasm"}

_LANG_MAP: Dict[str, Tuple[str, str]] = {
    ".js": ("javascript", "JavaScript (ES Modules)"),
    ".mjs": ("javascript", "JavaScript (ES Modules)"),
    ".ts": ("typescript", "TypeScript"),
    ".tsx": ("typescript", "TypeScript JSX"),
    ".py": ("python", "Python (Backend / Automation / Tests)"),
    ".html": ("html", "HTML5 (Semantic Markup)"),
    ".htm": ("html", "HTML5 (Semantic Markup)"),
    ".css": ("css", "CSS3 (Layout & Design System)"),
    ".rs": ("rust", "Rust (Native Compute Crate)"),
    ".sql": ("sql", "SQL (Relational Schema)"),
    ".json": ("config", "JSON / TOML (Blueprints & Manifests)"),
    ".toml": ("config", "JSON / TOML (Blueprints & Manifests)"),
    ".yaml": ("config", "Config (YAML)"),
    ".yml": ("config", "Config (YAML)"),
    ".md": ("docs", "Markdown Docs"),
}

_LAYER_ORDER: List[Tuple[str, str, str]] = [
    ("L1", "Persistence, Schema & Blueprints", "SQLite WAL schemas, seed data, manifests & build configs"),
    ("L2", "Backend Server, API & Native Compute", "Threaded HTTP/REST servers, launchers & optional Rust crates"),
    ("L3", "Core World, Domain & Routing Engine", "Config, multi-level worlds, entity physics, state & SPA router"),
    ("L4", "Composable Systems, Mechanics & Services", "Atomic ECS systems, rigs, Web Audio, forms/API & edition layers"),
    ("L5", "UI, Graphics Renderer & Design System", "Semantic HTML5, responsive CSS3, Canvas/3D renderer & entry UI"),
    ("L6", "Security, QA & Live Back-Tests", "Automated live HTTP + SQLite restart persistence verification"),
]


def _classify_layer(rel_posix: str) -> str:
    low = rel_posix.lower()
    name = Path(low).name
    if low.startswith("tests/") or name.startswith("test_"):
        return "L6"
    if (
        name in ("database.py", "blueprint.json", "schematic.json", "scale_manifest.json", "package.json", "vite.config.js", "cargo.toml")
        or name.endswith(".sql")
        or name.endswith(".toml")
    ):
        return "L1"
    if low.startswith("rust_engine/") or name.endswith(".rs"):
        return "L4"
    if low.startswith("backend/") or name.startswith("launch_"):
        return "L2"
    if (
        name in ("config.js", "levels.js", "world.js", "entities.js", "engine.js", "site_config.js", "router.js", "state.js", "app.js")
        or low.endswith("/core.js")
    ):
        return "L3"
    if (
        name.startswith("system_")
        or name in (
            "edition_systems.js",
            "edition_features.js",
            "archetype_module.js",
            "rig.js",
            "audio.js",
            "components.js",
            "forms_api.js",
            "theme_motion.js",
            "api_client.js",
            "analytics.js",
        )
    ):
        return "L4"
    if name.endswith((".html", ".htm", ".css")) or name in ("game.js", "renderer.js", "main.js"):
        return "L5"
    if low.endswith(".json"):
        return "L1"
    return "L4"


def _count_lines_by_lang(text: str, lang_key: str) -> Tuple[int, int, int, int]:
    """Return (total_lines, code_lines, comment_lines, blank_lines)."""
    lines = text.splitlines()
    total = len(lines)
    blank = 0
    comment = 0
    in_block = False
    for ln in lines:
        s = ln.strip()
        if not s:
            blank += 1
            continue
        if lang_key == "python":
            if s.startswith("#"):
                comment += 1
                continue
        elif lang_key in ("javascript", "typescript", "css", "rust"):
            if in_block:
                comment += 1
                if "*/" in s:
                    in_block = False
                continue
            if s.startswith("//"):
                comment += 1
                continue
            if s.startswith("/*"):
                comment += 1
                if "*/" not in s:
                    in_block = True
                continue
        elif lang_key == "html":
            if s.startswith("<!--"):
                comment += 1
                continue
        elif lang_key == "sql" and s.startswith("--"):
            comment += 1
            continue
    code = max(0, total - blank - comment)
    return total, code, comment, blank


def _inspect_file_symbols(text: str, lang_key: str, rel_posix: str) -> Dict[str, int]:
    """Parse real structural symbols (classes, functions, exports, routes, SQL tables, assertions)."""
    sym: Dict[str, int] = {
        "classes": 0,
        "functions": 0,
        "es_exports": 0,
        "es_imports": 0,
        "api_routes": 0,
        "sql_tables": 0,
        "html_landmarks": 0,
        "css_rules": 0,
        "test_assertions": 0,
    }
    if lang_key == "python":
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    sym["classes"] += 1
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    sym["functions"] += 1
        except SyntaxError:
            pass
        sym["sql_tables"] = len(re.findall(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[a-zA-Z_][a-zA-Z0-9_]*", text, re.I))
        if "server.py" in rel_posix.lower():
            routes = set(re.findall(r'["\'](/api/[a-zA-Z0-9_./-]+)["\']', text))
            sym["api_routes"] = len(routes)
        if rel_posix.lower().startswith("tests/") or Path(rel_posix).name.startswith("test_"):
            sym["test_assertions"] = len(re.findall(r"\b(?:assert\s+|record\(|check\()", text))
    elif lang_key in ("javascript", "typescript"):
        sym["classes"] = len(re.findall(r"\bclass\s+[A-Z][A-Za-z0-9_]*", text))
        sym["functions"] = len(re.findall(r"\b(?:export\s+)?(?:async\s+)?function\s+[A-Za-z_$][A-Za-z0-9_$]*", text)) + len(
            re.findall(r"\bconst\s+[A-Za-z_$][A-Za-z0-9_$]*\s*=\s*(?:async\s*)?\([^)]*\)\s*=>", text)
        )
        sym["es_exports"] = len(re.findall(r"^\s*export\s+(?:default\s+|function|async\s+function|const|let|class|\{)", text, re.M))
        sym["es_imports"] = len(re.findall(r"^\s*import\s+.+?\s+from\s+[\"']", text, re.M))
    elif lang_key == "html":
        sym["html_landmarks"] = len(re.findall(r"<(?:header|nav|main|section|article|aside|footer|dialog|canvas|form|table)\b", text, re.I))
    elif lang_key == "css":
        sym["css_rules"] = len(re.findall(r"[^{}@/\n][^{}\n]*\{", text))
    elif lang_key == "rust":
        sym["classes"] = len(re.findall(r"\b(?:pub\s+)?(?:struct|enum)\s+[A-Z][A-Za-z0-9_]*", text))
        sym["functions"] = len(re.findall(r"\b(?:pub\s+)?fn\s+[a-z_][a-zA-Z0-9_]*", text))
        sym["test_assertions"] = len(re.findall(r"\bassert(?:_eq|_ne)?!", text))
    return sym


def _classify_scale_tier(total_lines: int, active_layers: int, code_type_count: int) -> Tuple[str, str]:
    if total_lines >= 3000 and active_layers >= 5:
        return "MEGA_SCALE", "Mega-Scale Multi-Layer Architecture"
    if total_lines >= 1600 and active_layers >= 5:
        return "FULL_SCALE_PRODUCTION", "Full-Scale Production Suite"
    if total_lines >= 800 and active_layers >= 4:
        return "MULTI_LAYER_SYSTEM", "Multi-Layer System Architecture"
    if total_lines >= 250 or active_layers >= 3 or code_type_count >= 3:
        return "MODULAR_APP", "Modular Multi-File Application"
    return "MICRO_PROTOTYPE", "Compact Prototype"


def verify_puzzle_seams(project_dir: str | Path) -> Dict[str, Any]:
    """Verify every puzzle seam connects cleanly across HTML assets, ES imports/exports, and REST APIs."""
    root = Path(project_dir)
    if not root.is_dir():
        return {"ok": False, "seams_checked": 0, "seams_passed": 0, "broken_seams": ["missing_project_dir"]}

    seams_checked = 0
    seams_passed = 0
    broken: List[str] = []
    html_refs: List[str] = []
    js_imports: List[str] = []
    api_bindings: List[str] = []

    # 1. HTML relative asset seams (`src="..."`, `href="..."`)
    for html_file in sorted(root.rglob("*.html")):
        if any(part in _IGNORE_DIRS for part in html_file.parts):
            continue
        txt = html_file.read_text(encoding="utf-8", errors="ignore")
        for attr, ref in re.findall(r"""\b(src|href)\s*=\s*["']([^"']+)["']""", txt, re.I):
            clean = ref.strip().split("?")[0].split("#")[0]
            if not clean or clean.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "/")):
                continue
            target = (html_file.parent / clean).resolve()
            seams_checked += 1
            rel_html = str(html_file.relative_to(root)).replace("\\", "/")
            if target.is_file():
                seams_passed += 1
                html_refs.append(f"{rel_html} -> {clean}")
            else:
                broken.append(f"HTML {attr} missing: {rel_html} -> {clean}")

    # 2. JavaScript ES module relative `import` seams + exported symbol check
    export_cache: Dict[Path, str] = {}
    for js_file in sorted(root.rglob("*.js")) + sorted(root.rglob("*.mjs")):
        if any(part in _IGNORE_DIRS for part in js_file.parts):
            continue
        txt = js_file.read_text(encoding="utf-8", errors="ignore")
        rel_js = str(js_file.relative_to(root)).replace("\\", "/")
        for m in re.finditer(r"""import\s+([^;]+?)\s+from\s+["'](\.[^"']+)["']""", txt, re.S):
            clause, spec = m.group(1).strip(), m.group(2).strip()
            target = (js_file.parent / spec).resolve()
            seams_checked += 1
            if not target.is_file():
                broken.append(f"JS import missing module: {rel_js} -> {spec}")
                continue
            if target not in export_cache:
                export_cache[target] = target.read_text(encoding="utf-8", errors="ignore")
            target_src = export_cache[target]
            # Verify named imports `{ a, b }` actually exist as exports in the target module
            m_named = re.search(r"\{([^}]+)\}", clause)
            missing_syms: List[str] = []
            if m_named:
                for raw_tok in m_named.group(1).split(","):
                    tok = raw_tok.strip()
                    if not tok:
                        continue
                    orig = tok.split(" as ")[0].strip()
                    if not orig:
                        continue
                    pat = rf"(?:export\s+(?:async\s+)?(?:function|const|let|var|class)\s+{re.escape(orig)}\b|export\s*\{{[^}}]*\b{re.escape(orig)}\b)"
                    if not re.search(pat, target_src):
                        missing_syms.append(orig)
            if missing_syms:
                broken.append(f"JS import missing export(s) {missing_syms}: {rel_js} -> {spec}")
            else:
                seams_passed += 1
                js_imports.append(f"{rel_js} -> {spec}")

    # 3. Frontend fetch('/api/...') -> Backend `backend/server.py` route seams
    srv_file = root / "backend" / "server.py"
    if srv_file.is_file():
        srv_src = srv_file.read_text(encoding="utf-8", errors="ignore")
        seen_apis: set[str] = set()
        for js_file in sorted(root.rglob("*.js")) + sorted(root.rglob("*.mjs")):
            if any(part in _IGNORE_DIRS for part in js_file.parts):
                continue
            txt = js_file.read_text(encoding="utf-8", errors="ignore")
            for ep in re.findall(r"""fetch\(\s*[`"'](/api/[a-zA-Z0-9_.-]+)""", txt):
                if ep in seen_apis:
                    continue
                seen_apis.add(ep)
                seams_checked += 1
                if ep in srv_src:
                    seams_passed += 1
                    api_bindings.append(f"UI -> {ep} -> backend/server.py")
                else:
                    broken.append(f"Frontend API seam unbound in backend/server.py: {ep}")

    return {
        "ok": len(broken) == 0,
        "seams_checked": seams_checked,
        "seams_passed": seams_passed,
        "broken_seams": broken,
        "html_refs_count": len(html_refs),
        "js_imports_count": len(js_imports),
        "api_bindings_count": len(api_bindings),
        "api_bindings": api_bindings[:12],
    }


def analyze_project_scale(
    project_dir: str | Path,
    *,
    system_kind: str = "system",
    title: str = "",
) -> Dict[str, Any]:
    """Scan a materialized project directory on disk and compute exact LOC, code types, layers & seams."""
    root = Path(project_dir)
    files_detail: List[Dict[str, Any]] = []
    by_lang: Dict[str, Dict[str, Any]] = {}
    by_layer: Dict[str, Dict[str, Any]] = {
        lid: {
            "layer_id": lid,
            "name": lname,
            "role": lrole,
            "files_count": 0,
            "total_lines": 0,
            "code_lines": 0,
            "bytes": 0,
            "kb": 0.0,
            "pct_lines": 0.0,
            "files": [],
        }
        for lid, lname, lrole in _LAYER_ORDER
    }
    totals = {
        "files_count": 0,
        "total_lines": 0,
        "code_lines": 0,
        "comment_lines": 0,
        "blank_lines": 0,
        "total_bytes": 0,
        "total_kb": 0.0,
    }
    symbols_total: Dict[str, int] = {
        "classes": 0,
        "functions": 0,
        "es_exports": 0,
        "es_imports": 0,
        "api_routes": 0,
        "sql_tables": 0,
        "html_landmarks": 0,
        "css_rules": 0,
        "test_assertions": 0,
    }

    if root.is_dir():
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            if any(part in _IGNORE_DIRS for part in p.parts):
                continue
            ext = p.suffix.lower()
            if ext in _IGNORE_EXTS:
                continue
            rel_posix = str(p.relative_to(root)).replace("\\", "/")
            # Do not double-count scale_manifest.json itself if already written from a previous scan
            if rel_posix == "scale_manifest.json":
                continue
            try:
                raw_bytes = p.read_bytes()
                text = raw_bytes.decode("utf-8", errors="ignore")
            except Exception:
                continue
            lang_key, lang_label = _LANG_MAP.get(ext, ("other", f"Other ({ext or 'text'})"))
            layer_id = _classify_layer(rel_posix)
            t_lines, c_lines, cm_lines, bl_lines = _count_lines_by_lang(text, lang_key)
            n_bytes = len(raw_bytes)
            sym = _inspect_file_symbols(text, lang_key, rel_posix)

            files_detail.append({
                "path": rel_posix,
                "language": lang_key,
                "language_label": lang_label,
                "layer": layer_id,
                "total_lines": t_lines,
                "code_lines": c_lines,
                "bytes": n_bytes,
                "kb": round(n_bytes / 1024.0, 2),
                "symbols": {k: v for k, v in sym.items() if v > 0},
            })

            totals["files_count"] += 1
            totals["total_lines"] += t_lines
            totals["code_lines"] += c_lines
            totals["comment_lines"] += cm_lines
            totals["blank_lines"] += bl_lines
            totals["total_bytes"] += n_bytes

            for sk, sv in sym.items():
                symbols_total[sk] = symbols_total.get(sk, 0) + sv

            if lang_key not in by_lang:
                by_lang[lang_key] = {
                    "language": lang_key,
                    "label": lang_label,
                    "files_count": 0,
                    "total_lines": 0,
                    "code_lines": 0,
                    "bytes": 0,
                    "kb": 0.0,
                    "pct_lines": 0.0,
                    "files": [],
                }
            lg = by_lang[lang_key]
            lg["files_count"] += 1
            lg["total_lines"] += t_lines
            lg["code_lines"] += c_lines
            lg["bytes"] += n_bytes
            lg["files"].append(rel_posix)

            ly = by_layer[layer_id]
            ly["files_count"] += 1
            ly["total_lines"] += t_lines
            ly["code_lines"] += c_lines
            ly["bytes"] += n_bytes
            ly["files"].append(rel_posix)

    totals["total_kb"] = round(totals["total_bytes"] / 1024.0, 2)
    denom = max(1, totals["total_lines"])

    code_types_sorted = sorted(by_lang.values(), key=lambda x: (-x["total_lines"], x["language"]))
    for lg in code_types_sorted:
        lg["kb"] = round(lg["bytes"] / 1024.0, 2)
        lg["pct_lines"] = round((lg["total_lines"] / denom) * 100.0, 1)

    layers_list: List[Dict[str, Any]] = []
    active_layers = 0
    for lid, _lname, _lrole in _LAYER_ORDER:
        ly = by_layer[lid]
        ly["kb"] = round(ly["bytes"] / 1024.0, 2)
        ly["pct_lines"] = round((ly["total_lines"] / denom) * 100.0, 1)
        if ly["files_count"] > 0:
            active_layers += 1
        layers_list.append(ly)

    seams = verify_puzzle_seams(root)
    tier_code, tier_label = _classify_scale_tier(totals["total_lines"], active_layers, len(code_types_sorted))

    return {
        "schema": "aureon.build_scale_telemetry.v1",
        "measured_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "system_kind": system_kind,
        "title": title or root.name,
        "project_dir": str(root).replace("\\", "/"),
        "scale_tier": tier_code,
        "scale_tier_label": tier_label,
        "totals": totals,
        "active_layers_count": active_layers,
        "total_layers_count": len(_LAYER_ORDER),
        "code_types_count": len(code_types_sorted),
        "code_types": code_types_sorted,
        "layer_stack": layers_list,
        "complexity_symbols": symbols_total,
        "puzzle_seams": seams,
        "files": files_detail,
    }


def analyze_single_code_scale(code: str, *, filename: str = "app.py", lang: str = "python", title: str = "") -> Dict[str, Any]:
    """Compute exact LOC and AST symbol metrics for a single generated source file."""
    text = str(code or "")
    t_lines, c_lines, cm_lines, bl_lines = _count_lines_by_lang(text, lang)
    n_bytes = len(text.encode("utf-8"))
    sym = _inspect_file_symbols(text, lang, filename)
    tier_code, tier_label = _classify_scale_tier(t_lines, 1, 1)
    return {
        "schema": "aureon.build_scale_telemetry.v1",
        "measured_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "system_kind": "single_module",
        "title": title or filename,
        "scale_tier": tier_code,
        "scale_tier_label": tier_label,
        "totals": {
            "files_count": 1,
            "total_lines": t_lines,
            "code_lines": c_lines,
            "comment_lines": cm_lines,
            "blank_lines": bl_lines,
            "total_bytes": n_bytes,
            "total_kb": round(n_bytes / 1024.0, 2),
        },
        "active_layers_count": 1,
        "total_layers_count": len(_LAYER_ORDER),
        "code_types_count": 1,
        "code_types": [
            {
                "language": lang,
                "label": _LANG_MAP.get(Path(filename).suffix.lower(), (lang, lang.capitalize()))[1],
                "files_count": 1,
                "total_lines": t_lines,
                "code_lines": c_lines,
                "bytes": n_bytes,
                "kb": round(n_bytes / 1024.0, 2),
                "pct_lines": 100.0,
                "files": [filename],
            }
        ],
        "layer_stack": [],
        "complexity_symbols": sym,
        "puzzle_seams": {"ok": True, "seams_checked": 0, "seams_passed": 0, "broken_seams": []},
        "files": [{"path": filename, "language": lang, "layer": "L3", "total_lines": t_lines, "code_lines": c_lines, "bytes": n_bytes}],
    }


def write_scale_manifest(
    project_dir: str | Path,
    scale_report: Dict[str, Any],
    *,
    swarm_report: Dict[str, Any] | None = None,
) -> Path:
    """Persist exact `scale_manifest.json` inside the materialized build directory."""
    root = Path(project_dir)
    payload: Dict[str, Any] = {
        "schema": "aureon.scale_manifest.v1",
        "scale_telemetry": scale_report,
    }
    if swarm_report is not None:
        payload["swarm_assembly"] = swarm_report
    out = root / "scale_manifest.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out


def _bar(pct: float, width: int = 10) -> str:
    filled = max(0, min(width, int(round((pct / 100.0) * width))))
    return ("█" * filled) + ("░" * (width - filled))


def format_scale_telemetry_markdown(
    scale_report: Dict[str, Any],
    *,
    swarm_report: Dict[str, Any] | None = None,
) -> str:
    """Render a crisp, high-signal Build Scale, Code Types, Complex Layer Stack & Swarm Assembly section."""
    tot = scale_report.get("totals") or {}
    sym = scale_report.get("complexity_symbols") or {}
    seams = scale_report.get("puzzle_seams") or {}
    tier_label = scale_report.get("scale_tier_label") or "Modular Build"

    lines: List[str] = [
        "### Build Scale, Code Types & Complex Layer Stack",
        (
            f"- **System Scale:** `{tier_label}` — **`{tot.get('files_count', 0)}` files** · "
            f"**`{tot.get('total_lines', 0):,}` total lines** (`{tot.get('code_lines', 0):,}` code LOC) · "
            f"**`{tot.get('total_kb', 0.0):.1f} KB`** · "
            f"**`{scale_report.get('code_types_count', 0)}` code types** · "
            f"**`{scale_report.get('active_layers_count', 0)}/{scale_report.get('total_layers_count', 6)}` architecture layers**"
        ),
    ]

    sym_parts: List[str] = []
    for key, label in (
        ("functions", "functions"),
        ("classes", "classes"),
        ("es_exports", "ES exports"),
        ("es_imports", "ES imports"),
        ("api_routes", "REST API routes"),
        ("sql_tables", "SQLite tables"),
        ("html_landmarks", "HTML5 landmarks"),
        ("css_rules", "CSS3 rules"),
        ("test_assertions", "test assertions"),
    ):
        val = int(sym.get(key) or 0)
        if val > 0:
            sym_parts.append(f"`{val}` {label}")
    if sym_parts:
        lines.append("- **Structural Complexity:** " + " · ".join(sym_parts))

    # Code Types breakdown
    code_types: Sequence[Dict[str, Any]] = scale_report.get("code_types") or []
    if code_types:
        lines.append("- **Code Types Required & Built:**")
        for ct in code_types:
            lines.append(
                f"  - **{ct['label']}**: `{ct['files_count']}` file(s) · `{ct['total_lines']:,}` lines "
                f"(`{ct['code_lines']:,}` LOC, `{ct['pct_lines']:.1f}%`) · `{ct['kb']:.1f} KB`"
            )

    # Complex Layer Stack (L1 -> L6)
    layer_stack: Sequence[Dict[str, Any]] = scale_report.get("layer_stack") or []
    active_stack = [ly for ly in layer_stack if int(ly.get("files_count") or 0) > 0]
    if active_stack:
        lines.append("- **Complex Layer Stack (`L1 → L6`):**")
        for ly in active_stack:
            flist = ", ".join(f"`{f}`" for f in (ly.get("files") or [])[:5])
            extra = f" +{len(ly['files']) - 5} more" if len(ly.get("files") or []) > 5 else ""
            lines.append(
                f"  - **`{ly['layer_id']}` {ly['name']}** `{_bar(float(ly['pct_lines']))}` "
                f"`{ly['total_lines']:,}` lines (`{ly['pct_lines']:.1f}%`, `{ly['files_count']}` files): {flist}{extra}"
            )

    # Puzzle Seam Verification
    s_chk = int(seams.get("seams_checked") or 0)
    s_pass = int(seams.get("seams_passed") or 0)
    s_ok = bool(seams.get("ok", True))
    lines.append(
        f"- **Puzzle Seam Integrity:** `{'PASS' if s_ok else 'FAIL'}` (`{s_pass}/{s_chk}` cross-layer seams wired — "
        f"`{seams.get('html_refs_count', 0)}` HTML asset links, `{seams.get('js_imports_count', 0)}` ES module import/export links, "
        f"`{seams.get('api_bindings_count', 0)}` Frontend↔Backend REST API bindings)"
    )

    # Swarm Puzzle-Assembly Drone Ledger (if orchestrated via SwarmSystemBuilder)
    if swarm_report:
        drones: Sequence[Dict[str, Any]] = swarm_report.get("drones") or []
        if drones:
            lines.append(
                f"- **Swarm Puzzle Assembly (`{len(drones)}` Specialist Drones · `{swarm_report.get('execution_mode', 'staged_parallel')}` · `{swarm_report.get('elapsed_ms', 0)} ms`):**"
            )
            for dr in drones:
                lines.append(
                    f"  - **`{dr['drone_id']}`** (`{dr['layer']}` · `{dr['status']}` · `{dr['files_count']}` files · `{dr['lines']:,}` lines): {dr['piece']}"
                )

    return "\n".join(lines)


__all__ = [
    "analyze_project_scale",
    "analyze_single_code_scale",
    "format_scale_telemetry_markdown",
    "verify_puzzle_seams",
    "write_scale_manifest",
]
