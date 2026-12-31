#!/usr/bin/env python3
"""Universal KB -> MB -> GB Build-Scale Telemetry, Polyglot Accounting, 7-Layer Mapper & Seam Verifier.

Computes 100% real, on-disk structural & footprint accounting for EVERY system Aureon-OS
builds — Games, Full-Stack SaaS Platforms, Desktop/Web Apps, and Interactive Websites —
spanning the full scale continuum from KB prototypes to MB studio packs to GB enterprise/AAA
architectures:

  1. Transparent Footprint Split (KB / MB / GB):
       - Source Code (exact files, lines, non-blank/non-comment LOC, bytes across ALL languages
         including Python, JS, TS, Rust, C++20, Go, GLSL, WGSL, SQL, Lua, Zig, C#, HTML5, CSS3,
         and any dynamically learned language)
       - Procedural 3D / Texture / Audio Assets (`.png`, `.bmp`, `.glb`, `.obj`, `.wav`, `.bin`)
       - Indexed SQLite Databases (`.db`, `.sqlite`)
  2. Structural Complexity Accounting (AST + static lexical parsing):
       - Classes, functions, ES exports/imports, REST API routes, SQL tables, HTML5 landmarks,
         CSS3 rules, shader entrypoints, and test assertions.
  3. 7-Layer Complex Architecture Stack (`L1 -> L7`):
       - L1: Persistence, SQL DDL, Data Warehouse & Blueprints
       - L2: Backend Server, REST API & Polyglot Microservices
       - L3: Core World, Domain, Routing & Native Compute Kernels
       - L4: Composable Systems, Shaders, Mechanics & Services
       - L5: UI, Graphics Renderer & Responsive Design System
       - L6: Procedural Assets, 3D Meshes, PBR Textures & Studio Audio
       - L7: Security, Polyglot Tests & Live Restart Back-Tests
  4. Cross-Layer Puzzle Seam Integrity (`verify_puzzle_seams`):
       - HTML relative asset links, ES module relative imports/exports, AND Frontend->Backend
         REST API bindings (`fetch("/api/...")` and helper wrappers like `api("/api/...")`).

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
_IGNORE_EXTS = {".db-wal", ".db-shm", ".pyc", ".pyo", ".ico"}

_BINARY_ASSET_EXTS: Dict[str, Tuple[str, str]] = {
    ".png": ("asset_texture", "PBR Textures (PNG/BMP)"),
    ".bmp": ("asset_texture", "PBR Textures (PNG/BMP)"),
    ".jpg": ("asset_texture", "PBR Textures (PNG/BMP)"),
    ".glb": ("asset_3d_mesh", "3D Meshes (glTF 2.0 GLB / OBJ)"),
    ".wav": ("asset_audio", "Studio Audio (PCM WAV)"),
    ".bin": ("asset_world_chunk", "3D World / Spatial Field Chunks (AURF BIN)"),
}

_DATABASE_EXTS: Dict[str, Tuple[str, str]] = {
    ".db": ("database_sqlite", "SQLite WAL + FTS5 Databases"),
    ".sqlite": ("database_sqlite", "SQLite WAL + FTS5 Databases"),
    ".sqlite3": ("database_sqlite", "SQLite WAL + FTS5 Databases"),
}

_LANG_MAP: Dict[str, Tuple[str, str]] = {
    ".js": ("javascript", "JavaScript (ES Modules)"),
    ".mjs": ("javascript", "JavaScript (ES Modules)"),
    ".ts": ("typescript", "TypeScript (Strict SDK)"),
    ".tsx": ("typescript", "TypeScript JSX"),
    ".py": ("python", "Python (Backend / Automation / Tests)"),
    ".html": ("html", "HTML5 (Semantic Markup)"),
    ".htm": ("html", "HTML5 (Semantic Markup)"),
    ".css": ("css", "CSS3 (Layout & Design System)"),
    ".rs": ("rust", "Rust (Native Systems Kernel)"),
    ".cpp": ("cpp", "C++20 (Native SIMD Core)"),
    ".hpp": ("cpp", "C++20 (Native SIMD Core)"),
    ".h": ("cpp", "C++20 (Native SIMD Core)"),
    ".go": ("go", "Go (Concurrent Microservice)"),
    ".glsl": ("glsl", "GLSL (WebGL2 PBR Shaders)"),
    ".wgsl": ("wgsl", "WGSL (WebGPU Compute Shaders)"),
    ".sql": ("sql", "SQL (Relational DDL & Views)"),
    ".lua": ("lua", "Lua 5.4 (Modding & Scripting)"),
    ".zig": ("zig", "Zig (Comptime Systems Kernel)"),
    ".cs": ("csharp", "C# (.NET 8 Engine Core)"),
    ".csproj": ("config", "Build Configs & Manifests"),
    ".obj": ("asset_3d_mesh", "3D Meshes (glTF 2.0 GLB / OBJ)"),
    ".ex": ("elixir", "Elixir (Learned — BEAM OTP)"),
    ".jl": ("julia", "Julia (Learned — Numerical JIT)"),
    ".nim": ("nim", "Nim (Learned — Compiled Systems)"),
    ".odin": ("odin", "Odin (Learned — Data-Oriented)"),
    ".gleam": ("gleam", "Gleam (Learned — Typed BEAM)"),
    ".hs": ("haskell", "Haskell (Learned — Pure Functional)"),
    ".kt": ("kotlin", "Kotlin (Learned — JVM OOP)"),
    ".swift": ("swift", "Swift (Learned — Compiled)"),
    ".sol": ("solidity", "Solidity (Learned — EVM Contract)"),
    ".rb": ("ruby", "Ruby (Learned — Dynamic OOP)"),
    ".scala": ("scala", "Scala (Learned — Functional OOP)"),
    ".mojo": ("mojo", "Mojo (Learned — AI SIMD)"),
    ".erl": ("erlang", "Erlang (Learned — Actor OTP)"),
    ".f90": ("fortran", "Fortran (Learned — HPC Array)"),
    ".v": ("vlang", "V (Learned — Systems)"),
    ".json": ("config", "Build Configs & Manifests"),
    ".toml": ("config", "Build Configs & Manifests"),
    ".yaml": ("config", "Build Configs & Manifests"),
    ".yml": ("config", "Build Configs & Manifests"),
    ".mod": ("config", "Build Configs & Manifests"),
    ".txt": ("config", "Build Configs & Manifests"),
    ".md": ("docs", "Markdown Docs"),
}

_LAYER_ORDER: List[Tuple[str, str, str]] = [
    ("L1", "Persistence, SQL DDL, Warehouse & Blueprints", "SQLite WAL/FTS5 warehouses, SQL schemas, manifests & build configs"),
    ("L2", "Backend Server, REST API & Polyglot Services", "Threaded HTTP/REST servers, Go gateways & local launchers"),
    ("L3", "Core World, Domain & Native Compute Kernels", "Core simulation/routing, Rust/C++/Zig/C#/TS SDK & learned-language kernels"),
    ("L4", "Composable Systems, Shaders & Mechanics", "Atomic ECS systems, GLSL/WGSL PBR/compute shaders, Lua mods, forms & audio"),
    ("L5", "UI, Graphics Renderer & Design System", "Semantic HTML5, responsive CSS3, Canvas/WebGL2 renderer & entry UI"),
    ("L6", "Procedural Assets, 3D Meshes, Textures & Audio", "PBR texture atlases, glTF 2.0/OBJ 3D meshes, studio WAV stems & terrain chunks"),
    ("L7", "Security, Polyglot Tests & Live Back-Tests", "Automated live HTTP + SQLite restart persistence & polyglot test suites"),
]


def format_human_bytes(n_bytes: int) -> str:
    """Format exact bytes cleanly as B / KB / MB / GB."""
    b = max(0, int(n_bytes))
    if b >= 1024 * 1024 * 1024:
        return f"{b / (1024.0 ** 3):.2f} GB"
    if b >= 1024 * 1024:
        return f"{b / (1024.0 ** 2):.2f} MB"
    if b >= 1024:
        return f"{b / 1024.0:.1f} KB"
    return f"{b} B"


def _classify_layer(rel_posix: str) -> str:
    low = rel_posix.lower()
    name = Path(low).name
    ext = Path(low).suffix
    if low.startswith("tests/") or name.startswith("test_") or name.endswith("_test.go") or "/tests/" in low:
        return "L7"
    if low.startswith("assets/") or ext in _BINARY_ASSET_EXTS or ext == ".obj":
        return "L6"
    if (
        ext in _DATABASE_EXTS
        or ext in (".sql", ".toml", ".csproj")
        or name in (
            "database.py",
            "blueprint.json",
            "schematic.json",
            "scale_manifest.json",
            "polyglot_manifest.json",
            "package.json",
            "vite.config.js",
            "tsconfig.json",
            "cargo.toml",
            "go.mod",
            "cmakelists.txt",
            "language_profile.json",
        )
    ):
        return "L1"
    if low.startswith(("backend/", "go_service/")) or name.startswith("launch_"):
        return "L2"
    if (
        low.startswith(("rust_engine/", "cpp_core/", "ts_sdk/", "zig_core/", "csharp_core/", "polyglot_"))
        or name in ("config.js", "levels.js", "world.js", "entities.js", "engine.js", "site_config.js", "router.js", "state.js", "app.js")
        or low.endswith("/core.js")
    ):
        return "L3"
    if (
        low.startswith(("shaders/", "scripts_lua/"))
        or ext in (".glsl", ".wgsl", ".lua")
        or name.startswith("system_")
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
    if ext in (".html", ".htm", ".css") or name in ("game.js", "renderer.js", "main.js"):
        return "L5"
    if ext == ".json":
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
        if lang_key in ("python", "elixir", "julia", "nim", "ruby", "mojo"):
            if s.startswith("#"):
                comment += 1
                continue
        elif lang_key in ("javascript", "typescript", "css", "rust", "cpp", "go", "glsl", "wgsl", "zig", "csharp", "odin", "gleam", "kotlin", "swift", "solidity", "scala", "vlang"):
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
        elif lang_key in ("sql", "lua", "haskell") and s.startswith("--"):
            comment += 1
            continue
    code = max(0, total - blank - comment)
    return total, code, comment, blank


def _inspect_file_symbols(text: str, lang_key: str, rel_posix: str) -> Dict[str, int]:
    """Parse real structural symbols across Python, JS/TS, Rust, C++, Go, Shaders, SQL, HTML, CSS."""
    sym: Dict[str, int] = {
        "classes": 0,
        "functions": 0,
        "es_exports": 0,
        "es_imports": 0,
        "api_routes": 0,
        "sql_tables": 0,
        "html_landmarks": 0,
        "css_rules": 0,
        "shaders": 0,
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
        sym["sql_tables"] = len(re.findall(r"CREATE\s+(?:VIRTUAL\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[a-zA-Z_][a-zA-Z0-9_]*", text, re.I))
        if "server.py" in rel_posix.lower():
            routes = set(re.findall(r'["\'](/api/[a-zA-Z0-9_./-]+)["\']', text))
            sym["api_routes"] = len(routes)
        if rel_posix.lower().startswith("tests/") or Path(rel_posix).name.startswith("test_"):
            sym["test_assertions"] = len(re.findall(r"\b(?:assert\s+|record\(|check\()", text))
    elif lang_key in ("javascript", "typescript"):
        sym["classes"] = len(re.findall(r"\b(?:class|interface)\s+[A-Z][A-Za-z0-9_]*", text))
        sym["functions"] = len(re.findall(r"\b(?:export\s+)?(?:async\s+)?function\s+[A-Za-z_$][A-Za-z0-9_$]*", text)) + len(
            re.findall(r"\bconst\s+[A-Za-z_$][A-Za-z0-9_$]*\s*=\s*(?:async\s*)?\([^)]*\)\s*=>", text)
        )
        sym["es_exports"] = len(re.findall(r"^\s*export\s+(?:default\s+|function|async\s+function|const|let|class|interface|type|\{)", text, re.M))
        sym["es_imports"] = len(re.findall(r"^\s*import\s+.+?\s+from\s+[\"']", text, re.M))
    elif lang_key == "html":
        sym["html_landmarks"] = len(re.findall(r"<(?:header|nav|main|section|article|aside|footer|dialog|canvas|form|table|search)\b", text, re.I))
    elif lang_key == "css":
        sym["css_rules"] = len(re.findall(r"[^{}@/\n][^{}\n]*\{", text))
    elif lang_key == "rust":
        sym["classes"] = len(re.findall(r"\b(?:pub\s+)?(?:struct|enum)\s+[A-Z][A-Za-z0-9_]*", text))
        sym["functions"] = len(re.findall(r"\b(?:pub\s+)?fn\s+[a-z_][a-zA-Z0-9_]*", text))
        sym["test_assertions"] = len(re.findall(r"\bassert(?:_eq|_ne)?!", text))
    elif lang_key == "cpp":
        sym["classes"] = len(re.findall(r"\b(?:class|struct)\s+[A-Z][A-Za-z0-9_]*", text))
        sym["functions"] = len(re.findall(r"\b[A-Za-z_][A-Za-z0-9_:<>]*\s+[A-Za-z_][A-Za-z0-9_:]*\s*\([^;]*\)\s*(?:const|noexcept)?\s*\{", text))
        sym["test_assertions"] = len(re.findall(r"\bassert\s*\(", text))
    elif lang_key == "go":
        sym["classes"] = len(re.findall(r"\btype\s+[A-Z][A-Za-z0-9_]*\s+struct\b", text))
        sym["functions"] = len(re.findall(r"\bfunc\s+[A-Za-z_][A-Za-z0-9_]*", text))
    elif lang_key in ("glsl", "wgsl"):
        sym["shaders"] = 1
        sym["functions"] = len(re.findall(r"\b(?:void|float|vec\d|fn)\s+[A-Za-z_][A-Za-z0-9_]*\s*\(", text))
    elif lang_key == "sql":
        sym["sql_tables"] = len(re.findall(r"CREATE\s+(?:VIRTUAL\s+)?(?:TABLE|VIEW)\s+(?:IF\s+NOT\s+EXISTS\s+)?[a-zA-Z_][a-zA-Z0-9_]*", text, re.I))
    elif lang_key in ("zig", "lua", "csharp", "elixir", "julia", "nim", "odin", "gleam", "solidity", "haskell"):
        sym["functions"] = len(re.findall(r"\b(?:pub\s+fn|fn|function|def|proc|contract)\s+[A-Za-z_][A-Za-z0-9_.]*", text))
    return sym


def _classify_scale_tier(total_bytes: int, total_lines: int, active_layers: int, code_type_count: int) -> Tuple[str, str]:
    gb = 1024 * 1024 * 1024
    mb = 1024 * 1024
    if total_bytes >= gb:
        return "GB_AAA_ENTERPRISE", "Gigabyte-Scale Studio / Enterprise Architecture"
    if total_bytes >= 100 * mb:
        return "HEAVY_MB_STUDIO", "Heavy Multi-Hundred-MB Studio Suite"
    if total_bytes >= mb and active_layers >= 5:
        return "MB_PRODUCTION_SUITE", "Megabyte-Scale Polyglot Production Suite"
    if total_lines >= 1600 and active_layers >= 5:
        return "FULL_SCALE_PRODUCTION", "Full-Scale Production Suite"
    if total_lines >= 800 and active_layers >= 4:
        return "MULTI_LAYER_SYSTEM", "Multi-Layer System Architecture"
    if total_lines >= 250 or active_layers >= 3 or code_type_count >= 3:
        return "MODULAR_APP", "Modular Multi-File Application"
    return "MICRO_PROTOTYPE", "Compact Prototype"


def verify_puzzle_seams(project_dir: str | Path) -> Dict[str, Any]:
    """Verify every cross-layer puzzle seam connects cleanly across HTML assets, ES imports/exports, and REST APIs."""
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

    # 3. Frontend REST API seams (`fetch("/api/...")` AND wrapper calls like `api("/api/...")`)
    srv_file = root / "backend" / "server.py"
    if srv_file.is_file():
        srv_src = srv_file.read_text(encoding="utf-8", errors="ignore")
        seen_apis: set[str] = set()
        for js_file in sorted(root.rglob("*.js")) + sorted(root.rglob("*.mjs")):
            if any(part in _IGNORE_DIRS for part in js_file.parts):
                continue
            txt = js_file.read_text(encoding="utf-8", errors="ignore")
            for ep in re.findall(r"""\b(?:fetch|fetchJson|api|apiFetch|requestJson)\(\s*[`"'](/api/[a-zA-Z0-9_.-]+)""", txt):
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
    """Scan a materialized project directory on disk and compute exact KB/MB/GB footprint, LOC, polyglot types & 7 layers."""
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
            "human_size": "0 B",
            "pct_lines": 0.0,
            "pct_bytes": 0.0,
            "files": [],
        }
        for lid, lname, lrole in _LAYER_ORDER
    }
    totals = {
        "files_count": 0,
        "source_files_count": 0,
        "asset_files_count": 0,
        "database_files_count": 0,
        "total_lines": 0,
        "code_lines": 0,
        "comment_lines": 0,
        "blank_lines": 0,
        "source_bytes": 0,
        "assets_bytes": 0,
        "database_bytes": 0,
        "total_bytes": 0,
        "total_kb": 0.0,
        "total_mb": 0.0,
        "total_gb": 0.0,
        "source_human": "0 B",
        "assets_human": "0 B",
        "database_human": "0 B",
        "total_human": "0 B",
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
        "shaders": 0,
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
            if rel_posix == "scale_manifest.json":
                continue

            try:
                n_bytes = int(p.stat().st_size)
            except Exception:
                continue
            layer_id = _classify_layer(rel_posix)

            is_binary_asset = ext in _BINARY_ASSET_EXTS
            is_db_file = ext in _DATABASE_EXTS
            is_obj_mesh = ext == ".obj"

            t_lines = c_lines = cm_lines = bl_lines = 0
            sym: Dict[str, int] = {}

            if is_binary_asset:
                lang_key, lang_label = _BINARY_ASSET_EXTS[ext]
                totals["asset_files_count"] += 1
                totals["assets_bytes"] += n_bytes
            elif is_db_file:
                lang_key, lang_label = _DATABASE_EXTS[ext]
                totals["database_files_count"] += 1
                totals["database_bytes"] += n_bytes
            else:
                lang_key, lang_label = _LANG_MAP.get(ext, (ext.lstrip(".") or "other", f"Code ({ext or 'text'})"))
                if is_obj_mesh:
                    totals["asset_files_count"] += 1
                    totals["assets_bytes"] += n_bytes
                else:
                    totals["source_files_count"] += 1
                    totals["source_bytes"] += n_bytes
                    # Read text cleanly only for non-giant source files
                    if n_bytes <= 8 * 1024 * 1024:
                        try:
                            text = p.read_text(encoding="utf-8", errors="ignore")
                            t_lines, c_lines, cm_lines, bl_lines = _count_lines_by_lang(text, lang_key)
                            sym = _inspect_file_symbols(text, lang_key, rel_posix)
                        except Exception:
                            pass

            files_detail.append({
                "path": rel_posix,
                "language": lang_key,
                "language_label": lang_label,
                "layer": layer_id,
                "total_lines": t_lines,
                "code_lines": c_lines,
                "bytes": n_bytes,
                "human_size": format_human_bytes(n_bytes),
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
                    "is_asset_or_db": bool(is_binary_asset or is_db_file or is_obj_mesh),
                    "files_count": 0,
                    "total_lines": 0,
                    "code_lines": 0,
                    "bytes": 0,
                    "kb": 0.0,
                    "human_size": "0 B",
                    "pct_lines": 0.0,
                    "pct_bytes": 0.0,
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
    totals["total_mb"] = round(totals["total_bytes"] / (1024.0 * 1024.0), 3)
    totals["total_gb"] = round(totals["total_bytes"] / (1024.0 ** 3), 4)
    totals["source_human"] = format_human_bytes(totals["source_bytes"])
    totals["assets_human"] = format_human_bytes(totals["assets_bytes"])
    totals["database_human"] = format_human_bytes(totals["database_bytes"])
    totals["total_human"] = format_human_bytes(totals["total_bytes"])

    denom_lines = max(1, totals["total_lines"])
    denom_bytes = max(1, totals["total_bytes"])

    code_types_sorted = sorted(
        [x for x in by_lang.values() if not x["is_asset_or_db"]],
        key=lambda x: (-x["total_lines"], x["language"]),
    )
    asset_types_sorted = sorted(
        [x for x in by_lang.values() if x["is_asset_or_db"]],
        key=lambda x: (-x["bytes"], x["language"]),
    )
    for bucket in (code_types_sorted, asset_types_sorted):
        for lg in bucket:
            lg["kb"] = round(lg["bytes"] / 1024.0, 2)
            lg["human_size"] = format_human_bytes(lg["bytes"])
            lg["pct_lines"] = round((lg["total_lines"] / denom_lines) * 100.0, 1)
            lg["pct_bytes"] = round((lg["bytes"] / denom_bytes) * 100.0, 1)

    layers_list: List[Dict[str, Any]] = []
    active_layers = 0
    for lid, _lname, _lrole in _LAYER_ORDER:
        ly = by_layer[lid]
        ly["kb"] = round(ly["bytes"] / 1024.0, 2)
        ly["human_size"] = format_human_bytes(ly["bytes"])
        ly["pct_lines"] = round((ly["total_lines"] / denom_lines) * 100.0, 1)
        ly["pct_bytes"] = round((ly["bytes"] / denom_bytes) * 100.0, 1)
        if ly["files_count"] > 0:
            active_layers += 1
        layers_list.append(ly)

    seams = verify_puzzle_seams(root)
    tier_code, tier_label = _classify_scale_tier(
        totals["total_bytes"],
        totals["total_lines"],
        active_layers,
        len(code_types_sorted),
    )

    polyglot_manifest: Dict[str, Any] = {}
    pm_path = root / "polyglot_manifest.json"
    if pm_path.is_file():
        try:
            polyglot_manifest = json.loads(pm_path.read_text(encoding="utf-8"))
        except Exception:
            polyglot_manifest = {}

    return {
        "schema": "aureon.build_scale_telemetry.v2",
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
        "asset_types_count": len(asset_types_sorted),
        "asset_types": asset_types_sorted,
        "layer_stack": layers_list,
        "complexity_symbols": symbols_total,
        "polyglot_summary": polyglot_manifest,
        "puzzle_seams": seams,
        "files": files_detail,
    }


def analyze_single_code_scale(code: str, *, filename: str = "app.py", lang: str = "python", title: str = "") -> Dict[str, Any]:
    """Compute exact LOC and AST symbol metrics for a single generated source file."""
    text = str(code or "")
    t_lines, c_lines, cm_lines, bl_lines = _count_lines_by_lang(text, lang)
    n_bytes = len(text.encode("utf-8"))
    sym = _inspect_file_symbols(text, lang, filename)
    tier_code, tier_label = _classify_scale_tier(n_bytes, t_lines, 1, 1)
    return {
        "schema": "aureon.build_scale_telemetry.v2",
        "measured_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "system_kind": "single_module",
        "title": title or filename,
        "scale_tier": tier_code,
        "scale_tier_label": tier_label,
        "totals": {
            "files_count": 1,
            "source_files_count": 1,
            "asset_files_count": 0,
            "database_files_count": 0,
            "total_lines": t_lines,
            "code_lines": c_lines,
            "comment_lines": cm_lines,
            "blank_lines": bl_lines,
            "source_bytes": n_bytes,
            "assets_bytes": 0,
            "database_bytes": 0,
            "total_bytes": n_bytes,
            "total_kb": round(n_bytes / 1024.0, 2),
            "total_mb": round(n_bytes / (1024.0 * 1024.0), 4),
            "total_gb": round(n_bytes / (1024.0 ** 3), 6),
            "source_human": format_human_bytes(n_bytes),
            "assets_human": "0 B",
            "database_human": "0 B",
            "total_human": format_human_bytes(n_bytes),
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
                "human_size": format_human_bytes(n_bytes),
                "pct_lines": 100.0,
                "files": [filename],
            }
        ],
        "asset_types_count": 0,
        "asset_types": [],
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
        "schema": "aureon.scale_manifest.v2",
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
    """Render a crisp KB -> MB -> GB Build Scale, Polyglot Code Types, Assets, 7-Layer Stack & Swarm section."""
    tot = scale_report.get("totals") or {}
    sym = scale_report.get("complexity_symbols") or {}
    seams = scale_report.get("puzzle_seams") or {}
    tier_label = scale_report.get("scale_tier_label") or "Modular Build"
    total_human = tot.get("total_human") or format_human_bytes(int(tot.get("total_bytes") or 0))
    src_human = tot.get("source_human") or format_human_bytes(int(tot.get("source_bytes") or 0))
    asset_human = tot.get("assets_human") or format_human_bytes(int(tot.get("assets_bytes") or 0))
    db_human = tot.get("database_human") or format_human_bytes(int(tot.get("database_bytes") or 0))

    lines: List[str] = [
        "### Build Scale, Code Types & Complex Layer Stack",
        (
            f"- **System Scale:** `{tier_label}` — **`{total_human}` total** "
            f"(Source Code `{src_human}` · Procedural 3D/Texture/Audio Assets `{asset_human}` · SQLite Data `{db_human}`) · "
            f"**`{tot.get('files_count', 0)}` files** · **`{tot.get('total_lines', 0):,}` total lines** "
            f"(`{tot.get('code_lines', 0):,}` code LOC) · **`{scale_report.get('code_types_count', 0)}` coding languages/types** · "
            f"**`{scale_report.get('active_layers_count', 0)}/{scale_report.get('total_layers_count', 7)}` architecture layers**"
        ),
    ]

    sym_parts: List[str] = []
    for key, label in (
        ("functions", "functions"),
        ("classes", "classes/structs"),
        ("es_exports", "ES exports"),
        ("es_imports", "ES imports"),
        ("shaders", "GPU shaders"),
        ("api_routes", "REST API routes"),
        ("sql_tables", "SQL tables/views"),
        ("html_landmarks", "HTML5 landmarks"),
        ("css_rules", "CSS3 rules"),
        ("test_assertions", "test assertions"),
    ):
        val = int(sym.get(key) or 0)
        if val > 0:
            sym_parts.append(f"`{val}` {label}")
    if sym_parts:
        lines.append("- **Structural Complexity:** " + " · ".join(sym_parts))

    # Polyglot Code Types breakdown
    code_types: Sequence[Dict[str, Any]] = scale_report.get("code_types") or []
    if code_types:
        lines.append("- **Coding Languages & Source Types Built:**")
        for ct in code_types:
            lines.append(
                f"  - **{ct['label']}**: `{ct['files_count']}` file(s) · `{ct['total_lines']:,}` lines "
                f"(`{ct['code_lines']:,}` LOC, `{ct['pct_lines']:.1f}%`) · `{ct['human_size']}`"
            )

    # Procedural Assets & Database Storage breakdown
    asset_types: Sequence[Dict[str, Any]] = scale_report.get("asset_types") or []
    if asset_types:
        lines.append("- **Procedural Assets & Indexed Data Footprint (`KB → MB → GB`):**")
        for at in asset_types:
            lines.append(
                f"  - **{at['label']}**: `{at['files_count']}` file(s) · `{at['human_size']}` (`{at['pct_bytes']:.1f}%` of total disk footprint)"
            )

    # Dynamically Learned Languages (if any!)
    poly = scale_report.get("polyglot_summary") or {}
    learned_list = [x for x in (poly.get("languages") or []) if x.get("newly_learned")]
    if learned_list:
        lines.append("- **Languages Learned On-the-Fly & Crystallized into Mycelia:**")
        for lr in learned_list:
            gid = f" · Mycelia Gödel `{lr['mycelia_godel_id']}`" if lr.get("mycelia_godel_id") else ""
            lines.append(
                f"  - **`{lr['name']}`** (`{lr.get('paradigm', 'systems')}` · {lr.get('verification', 'SYNTHESIZED')}{gid})"
            )

    # Complex Layer Stack (L1 -> L7)
    layer_stack: Sequence[Dict[str, Any]] = scale_report.get("layer_stack") or []
    active_stack = [ly for ly in layer_stack if int(ly.get("files_count") or 0) > 0]
    if active_stack:
        lines.append(f"- **Complex Layer Stack (`L1 → L{scale_report.get('total_layers_count', 7)}`):**")
        for ly in active_stack:
            flist = ", ".join(f"`{f}`" for f in (ly.get("files") or [])[:4])
            extra = f" +{len(ly['files']) - 4} more" if len(ly.get("files") or []) > 4 else ""
            pct_disp = float(ly["pct_bytes"]) if ly["layer_id"] == "L6" else float(ly["pct_lines"])
            lines.append(
                f"  - **`{ly['layer_id']}` {ly['name']}** `{_bar(pct_disp)}` "
                f"`{ly['human_size']}` · `{ly['total_lines']:,}` lines (`{ly['files_count']}` files): {flist}{extra}"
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

    # Swarm Puzzle-Assembly Drone Ledger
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
    "format_human_bytes",
    "format_scale_telemetry_markdown",
    "verify_puzzle_seams",
    "write_scale_manifest",
]
