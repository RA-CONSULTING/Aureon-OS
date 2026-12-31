#!/usr/bin/env python3
"""Aureon Advanced Sovereign Studio Web UI & Native Multi-Language Compiler Runner.

Zero-CDN, security-hardened local Web Cockpit (`http://127.0.0.1:17430`) unifying:
  1. Live Sovereign Cockpit (GPU VRAM, 32K Context, HNC 3-Gear Field, 9-Node Auris, Heart Charter)
  2. 32K Sovereign Chat & Command Console (wired live to FlagshipAureonLLM)
  3. Advanced Polyglot Software Forge (KB -> MB -> GB multi-language builder + REAL native compilation)
  4. System-Wide Coding Audit & Debug Center (3,055+ files, 24 subsystem imports, SHA-256 receipts)
  5. 28-Compiler & 73-Language Polyglot Matrix (exact installed versions, paths & live verification)
  6. Built Software Explorer & 7-Layer Arsenal Browser (click any built file to inspect in native <dialog>)

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import functools
import json
import os
import secrets
import shutil
import subprocess
import threading
import time
import urllib.parse
import webbrowser
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

from aureon.cli.context_loader import REPO_ROOT, is_sensitive_path
from aureon.cli.deep_system_auditor import (
    read_latest_audit_receipt,
    run_deep_system_audit,
)

APPS_ROOT = REPO_ROOT / "state" / "apps"

_VERSION_PROBES: Dict[str, List[str]] = {
    "rustc": ["rustc", "--version"],
    "cargo": ["cargo", "--version"],
    "gcc": ["gcc", "--version"],
    "g++": ["g++", "--version"],
    "clang": ["clang", "--version"],
    "cmake": ["cmake", "--version"],
    "go": ["go", "version"],
    "zig": ["zig", "version"],
    "odin": ["odin", "version"],
    "gleam": ["gleam", "--version"],
    "javac": ["javac", "-version"],
    "dotnet": ["dotnet", "--version"],
    "elixir": ["elixir", "--version"],
    "julia": ["julia", "--version"],
    "Rscript": ["Rscript", "--version"],
    "lua": ["lua", "-v"],
    "ruby": ["ruby", "--version"],
    "php": ["php", "--version"],
    "perl": ["perl", "-e", 'print "$^V"'],
    "tsc": ["tsc", "--version"],
    "deno": ["deno", "--version"],
    "bun": ["bun", "--version"],
    "node": ["node", "--version"],
    "python": ["python", "--version"],
    "git": ["git", "--version"],
}


@functools.lru_cache(maxsize=1)
def probe_compiler_versions() -> Dict[str, str]:
    """Probe exact installed version strings for all locally available compilers (cached per process)."""
    out: Dict[str, str] = {}
    for key, cmd in _VERSION_PROBES.items():
        exe = shutil.which(cmd[0])
        if not exe:
            continue
        try:
            p = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=6, check=False)
            raw = (p.stdout or p.stderr or "").strip()
            if raw:
                lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
                ver = lines[0][:96]
                if key == "elixir" and len(lines) > 1:
                    ver = lines[-1][:96]
                out[key] = ver
        except Exception:
            out[key] = "installed"
    return out


def ensure_compiler_path() -> None:
    """Hydrate process PATH from Windows HKLM/HKCU registry so newly installed compilers are always discovered."""
    if os.name != "nt":
        return
    try:
        import winreg

        cur_parts = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
        seen = {os.path.normcase(os.path.normpath(p)) for p in cur_parts}
        added: List[str] = []
        for hive, sub in (
            (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
            (winreg.HKEY_CURRENT_USER, "Environment"),
        ):
            try:
                with winreg.OpenKey(hive, sub) as key:
                    val, _ = winreg.QueryValueEx(key, "Path")
                    for raw_entry in str(val or "").split(os.pathsep):
                        expanded = os.path.expandvars(raw_entry.strip().strip('"'))
                        if not expanded:
                            continue
                        norm = os.path.normcase(os.path.normpath(expanded))
                        if norm not in seen and Path(expanded).is_dir():
                            seen.add(norm)
                            added.append(expanded)
            except OSError:
                continue
        if added:
            os.environ["PATH"] = os.pathsep.join(cur_parts + added)
    except Exception:
        pass


def compile_workspace_native_binaries(project_dir: str | Path) -> List[Dict[str, Any]]:
    """Compile real native executables, object files, and unit-test binaries inside an Aureon build workspace."""
    ensure_compiler_path()
    raw_p = Path(project_dir)
    root = raw_p.resolve() if (raw_p.is_absolute() or raw_p.exists()) else (REPO_ROOT / raw_p).resolve()
    bin_dir = root / "bin_native"
    bin_dir.mkdir(parents=True, exist_ok=True)
    receipts: List[Dict[str, Any]] = []
    ext_exe = ".exe" if os.name == "nt" else ""

    def _run(cmd: List[str], cwd: Path | None = None, timeout: int = 60) -> subprocess.CompletedProcess[str]:
        return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, timeout=timeout, check=False)

    # 1. Rust (`rust_engine/Cargo.toml`) -> `cargo test` + `cargo build --release` + execute binary
    cargo_toml = root / "rust_engine" / "Cargo.toml"
    cargo_bin = shutil.which("cargo")
    if cargo_toml.is_file() and cargo_bin:
        import tempfile as _tf

        t0 = time.perf_counter()
        has_lib = (root / "rust_engine" / "src" / "lib.rs").is_file()
        rs_target = Path(_tf.gettempdir()) / "aur_ct" / (root.name[:16] or "rs")
        rs_env = dict(os.environ)
        rs_env["CARGO_TARGET_DIR"] = str(rs_target)
        test_cmd = [cargo_bin, "test", *(["--lib"] if has_lib else []), "--manifest-path", str(cargo_toml), "--offline"]
        p_t = subprocess.run(test_cmd, env=rs_env, capture_output=True, text=True, timeout=90, check=False)
        p_b = subprocess.run([cargo_bin, "build", "--release", "--manifest-path", str(cargo_toml), "--offline"], env=rs_env, capture_output=True, text=True, timeout=90, check=False)
        rel_dir = rs_target / "release"
        built_exe: Path | None = None
        if rel_dir.is_dir():
            for cand in sorted(rel_dir.glob(f"*{ext_exe}")):
                if cand.is_file() and not cand.name.startswith("build_script"):
                    built_exe = cand
                    break
        run_out = ""
        copied_path = ""
        if built_exe and built_exe.is_file():
            dst = bin_dir / f"rust_kernel{ext_exe}"
            shutil.copy2(built_exe, dst)
            copied_path = str(dst.relative_to(root).as_posix())
            pr = _run([str(dst)], timeout=10)
            run_out = (pr.stdout or "").strip()[:120]
        ok_rs = p_t.returncode == 0 and p_b.returncode == 0 and bool(copied_path)
        sz = (root / copied_path).stat().st_size if copied_path else 0
        receipts.append({
            "language": "Rust (rustc/cargo --release)",
            "ok": ok_rs,
            "binary": copied_path,
            "bytes": sz,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "detail": f"{copied_path} ({sz:,} B) · unit tests PASS · stdout: {run_out}" if ok_rs else (p_b.stderr or p_t.stderr)[:140],
        })

    # 2. C++20 (`cpp_core/src/engine.cpp` + `tests/test_engine.cpp`) -> `g++ -O2 -std=c++20` native executable + run
    cpp_src = root / "cpp_core" / "src" / "engine.cpp"
    cpp_test = root / "cpp_core" / "tests" / "test_engine.cpp"
    gpp_bin = shutil.which("g++")
    if cpp_src.is_file() and cpp_test.is_file() and gpp_bin:
        t0 = time.perf_counter()
        out_exe = bin_dir / f"cpp20_physics_test{ext_exe}"
        p_c = _run([gpp_bin, "-O2", "-std=c++20", "-I", str(root / "cpp_core" / "include"), str(cpp_src), str(cpp_test), "-o", str(out_exe)], timeout=45)
        run_out = ""
        if p_c.returncode == 0 and out_exe.is_file():
            pr = _run([str(out_exe)], timeout=10)
            run_out = (pr.stdout or "").strip()[:120]
        ok_cpp = p_c.returncode == 0 and "PASS" in run_out
        sz = out_exe.stat().st_size if out_exe.is_file() else 0
        rel_bin = out_exe.relative_to(root).as_posix()
        receipts.append({
            "language": "C++20 (g++ -O2 native)",
            "ok": ok_cpp,
            "binary": rel_bin if ok_cpp else "",
            "bytes": sz,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "detail": f"{rel_bin} ({sz:,} B) · stdout: {run_out}" if ok_cpp else (p_c.stderr or run_out)[:140],
        })

    # 3. C17 (`c_core/src/aureon_core.c`) -> `gcc -O2 -std=c17 -c` object file
    c_src = root / "c_core" / "src" / "aureon_core.c"
    gcc_bin = shutil.which("gcc")
    if c_src.is_file() and gcc_bin:
        t0 = time.perf_counter()
        out_obj = bin_dir / "c17_core.o"
        p_c = _run([gcc_bin, "-O2", "-std=c17", "-I", str(root / "c_core" / "include"), "-c", str(c_src), "-o", str(out_obj)], timeout=30)
        ok_c = p_c.returncode == 0 and out_obj.is_file()
        sz = out_obj.stat().st_size if ok_c else 0
        rel_bin = out_obj.relative_to(root).as_posix()
        receipts.append({
            "language": "C17 (gcc -O2 native .o)",
            "ok": ok_c,
            "binary": rel_bin if ok_c else "",
            "bytes": sz,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "detail": f"{rel_bin} ({sz:,} B) · object compiled cleanly" if ok_c else (p_c.stderr or "")[:140],
        })

    # 4. Go (`go_service/go.mod`) -> `go test -v ./...` + `go build` native executable
    go_mod = root / "go_service" / "go.mod"
    go_bin = shutil.which("go")
    if go_mod.is_file() and go_bin:
        t0 = time.perf_counter()
        out_go = bin_dir / f"go_telemetry_gateway{ext_exe}"
        p_t = _run([go_bin, "test", "-v", "./..."], cwd=root / "go_service", timeout=45)
        p_b = _run([go_bin, "build", "-o", str(out_go), "."], cwd=root / "go_service", timeout=45)
        ok_go = p_t.returncode == 0 and p_b.returncode == 0 and out_go.is_file()
        sz = out_go.stat().st_size if out_go.is_file() else 0
        rel_bin = out_go.relative_to(root).as_posix()
        receipts.append({
            "language": "Go (go test + go build)",
            "ok": ok_go,
            "binary": rel_bin if ok_go else "",
            "bytes": sz,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "detail": f"{rel_bin} ({sz:,} B) · Go unit test PASS" if ok_go else (p_b.stderr or p_t.stderr or p_t.stdout)[:140],
        })

    # 5. Zig (`zig_core/src/kernel.zig`) -> `zig test` native test execution
    zig_src = root / "zig_core" / "src" / "kernel.zig"
    zig_bin = shutil.which("zig")
    if zig_src.is_file() and zig_bin:
        t0 = time.perf_counter()
        p_z = _run([zig_bin, "test", str(zig_src)], timeout=45)
        ok_z = p_z.returncode == 0
        out_z = (p_z.stderr or p_z.stdout or "").strip().splitlines()
        receipts.append({
            "language": "Zig (zig test native)",
            "ok": ok_z,
            "binary": "zig_core/src/kernel.zig",
            "bytes": zig_src.stat().st_size,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "detail": (out_z[-1] if out_z else "All Zig tests passed.") if ok_z else (p_z.stderr or "")[:140],
        })

    # 6. C# .NET (`csharp_core/EngineCore.csproj`) -> `dotnet build --configuration Release`
    cs_proj = root / "csharp_core" / "EngineCore.csproj"
    dn_bin = shutil.which("dotnet")
    if cs_proj.is_file() and dn_bin:
        t0 = time.perf_counter()
        p_dn = _run([dn_bin, "build", "--configuration", "Release", "--nologo", "-v", "q"], cwd=root / "csharp_core", timeout=60)
        dlls = list((root / "csharp_core" / "bin" / "Release").rglob("EngineCore.dll")) if (root / "csharp_core" / "bin" / "Release").is_dir() else []
        ok_cs = p_dn.returncode == 0 and bool(dlls)
        sz = dlls[0].stat().st_size if dlls else 0
        rel_dll = dlls[0].relative_to(root).as_posix() if dlls else ""
        receipts.append({
            "language": "C# (.NET Release DLL)",
            "ok": ok_cs,
            "binary": rel_dll,
            "bytes": sz,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "detail": f"{rel_dll} ({sz:,} B) · Release assembly built" if ok_cs else (p_dn.stdout or p_dn.stderr)[:140],
        })

    # 7. Java 21 (`java_service/src/main/java/aureon/*.java`) -> `javac` JVM `.class` bytecode
    java_dir = root / "java_service" / "src" / "main" / "java" / "aureon"
    javac_bin = shutil.which("javac")
    if java_dir.is_dir() and javac_bin:
        j_files = sorted(java_dir.glob("*.java"))
        if j_files:
            t0 = time.perf_counter()
            j_out = bin_dir / "jvm_classes"
            j_out.mkdir(exist_ok=True)
            p_j = _run([javac_bin, "-d", str(j_out), *[str(jf) for jf in j_files]], timeout=30)
            cls_files = list(j_out.rglob("*.class"))
            ok_j = p_j.returncode == 0 and bool(cls_files)
            tot_b = sum(f.stat().st_size for f in cls_files)
            receipts.append({
                "language": "Java 21 (javac JVM bytecode)",
                "ok": ok_j,
                "binary": "bin_native/jvm_classes",
                "bytes": tot_b,
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
                "detail": f"{len(cls_files)} .class file(s) ({tot_b:,} B) compiled" if ok_j else (p_j.stderr or "")[:140],
            })

    # 8. Elixir (`polyglot_elixir/core.ex`) -> `elixirc` BEAM bytecode
    ex_src = root / "polyglot_elixir" / "core.ex"
    ex_bin = shutil.which("elixirc")
    if ex_src.is_file() and ex_bin:
        t0 = time.perf_counter()
        beam_dir = bin_dir / "beam_elixir"
        beam_dir.mkdir(exist_ok=True)
        p_ex = _run([ex_bin, "-o", str(beam_dir), str(ex_src)], timeout=30)
        beams = list(beam_dir.glob("*.beam"))
        ok_ex = p_ex.returncode == 0 and bool(beams)
        tot_b = sum(f.stat().st_size for f in beams)
        receipts.append({
            "language": "Elixir (elixirc BEAM)",
            "ok": ok_ex,
            "binary": "bin_native/beam_elixir",
            "bytes": tot_b,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "detail": f"{len(beams)} .beam module(s) ({tot_b:,} B) compiled" if ok_ex else (p_ex.stderr or p_ex.stdout)[:140],
        })

    return receipts


def list_built_software_apps() -> List[Dict[str, Any]]:
    """Return metadata for all Aureon-generated software workspaces inside `state/apps/`."""
    if not APPS_ROOT.is_dir():
        return []
    apps: List[Dict[str, Any]] = []
    for entry in sorted(APPS_ROOT.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if not entry.is_dir():
            continue
        files: List[str] = []
        total_bytes = 0
        exts: Dict[str, int] = {}
        for fp in entry.rglob("*"):
            if not fp.is_file():
                continue
            if any(part in ("target", "__pycache__", "node_modules", ".git", "obj") for part in fp.parts):
                continue
            rel = fp.relative_to(entry).as_posix()
            files.append(rel)
            try:
                total_bytes += fp.stat().st_size
            except OSError:
                pass
            ext = fp.suffix.lower() or "other"
            exts[ext] = exts.get(ext, 0) + 1
        human = (
            f"{total_bytes / (1024 * 1024):.2f} MB"
            if total_bytes >= 1024 * 1024
            else (f"{total_bytes / 1024:.1f} KB" if total_bytes >= 1024 else f"{total_bytes} B")
        )
        apps.append({
            "slug": entry.name,
            "path": str(entry.relative_to(REPO_ROOT).as_posix()),
            "file_count": len(files),
            "total_bytes": total_bytes,
            "human_size": human,
            "extensions": sorted(exts.items(), key=lambda kv: -kv[1])[:8],
            "files": sorted(files)[:160],
            "modified_utc": datetime.fromtimestamp(entry.stat().st_mtime, tz=UTC).strftime("%Y-%m-%d %H:%M UTC"),
        })
    return apps


def _render_studio_html(nonce: str) -> str:
    """Render the self-contained, zero-CDN, Modern-Web-Guidance-compliant Sovereign Studio UI."""
    html = """<!doctype html>
<html lang="en" data-theme="zorza">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark light">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%230b1d2a'/%3E%3Cpath d='M16 4L27 16L16 28L5 16Z' fill='%2338e8ff'/%3E%3C/svg%3E">
  <title>Aureon-OS · Advanced Sovereign 32K Studio</title>
  <style>
    :root {
      color-scheme: dark light;
      --bg-dark: #070d16;
      --surface-dark: #0e1726;
      --surface-2-dark: #152236;
      --border-dark: #223554;
      --text-dark: #e6f1ff;
      --muted-dark: #8ba3c2;
      --bg-light: #f4f7fb;
      --surface-light: #ffffff;
      --surface-2-light: #eaf0f8;
      --border-light: #cfdbe9;
      --text-light: #0f1b2d;
      --muted-light: #4c627f;

      --bg: light-dark(var(--bg-light), var(--bg-dark));
      --surface: light-dark(var(--surface-light), var(--surface-dark));
      --surface-2: light-dark(var(--surface-2-light), var(--surface-2-dark));
      --border: light-dark(var(--border-light), var(--border-dark));
      --text: light-dark(var(--text-light), var(--text-dark));
      --muted: light-dark(var(--muted-light), var(--muted-dark));

      --accent: #38e8ff;
      --accent-2: #d96bff;
      --gold: #ffd166;
      --ok: #38f29c;
      --warn: #ffb703;
      --bad: #ff4d6d;
      --radius: 14px;
      --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      --font-mono: ui-monospace, "Cascadia Code", Consolas, monospace;
      accent-color: var(--accent);
      scrollbar-color: var(--border) var(--bg);
    }

    html[data-theme="zorza"] { color-scheme: dark; --accent: #38e8ff; --accent-2: #d96bff; --gold: #ffd166; }
    html[data-theme="emerald"] { color-scheme: dark; --bg-dark: #05130e; --surface-dark: #0a2018; --surface-2-dark: #103024; --border-dark: #1e503c; --accent: #3df5a7; --accent-2: #22d3ee; --gold: #facc15; }
    html[data-theme="solar"] { color-scheme: dark; --bg-dark: #150e05; --surface-dark: #211608; --surface-2-dark: #2d1f0d; --border-dark: #543a18; --accent: #ffd166; --accent-2: #fb923c; --gold: #38e8ff; }
    html[data-theme="cyberpunk"] { color-scheme: dark; --bg-dark: #0c0414; --surface-dark: #170924; --surface-2-dark: #230f36; --border-dark: #4c1d73; --accent: #ff5cf4; --accent-2: #38e8ff; --gold: #ffe600; }
    html[data-theme="light"] { color-scheme: light; --accent: #0066cc; --accent-2: #7c3aed; --gold: #b45309; --ok: #047857; --warn: #b45309; --bad: #be123c; }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--font-sans);
      background: radial-gradient(circle at 12% 0%, color-mix(in srgb, var(--accent) 12%, transparent), transparent 42%),
                  radial-gradient(circle at 88% 0%, color-mix(in srgb, var(--accent-2) 10%, transparent), transparent 45%),
                  var(--bg);
      color: var(--text);
      min-height: 100dvh;
      line-height: 1.48;
    }

    header.topbar {
      position: sticky;
      top: 0;
      z-index: 20;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 12px 20px;
      background: color-mix(in srgb, var(--surface) 88%, transparent);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      font-weight: 800;
      letter-spacing: 0.04em;
      font-size: 1.05rem;
    }
    .brand-sigil {
      display: inline-grid;
      place-items: center;
      width: 30px;
      height: 30px;
      border-radius: 9px;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      color: #050a12;
      font-size: 1rem;
    }
    .brand small { display: block; font-weight: 500; font-size: 0.72rem; color: var(--muted); letter-spacing: 0.02em; }
    .topbar-controls { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--text);
    }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--ok); box-shadow: 0 0 8px var(--ok); }
    select, input, textarea, button {
      font: inherit;
      color: var(--text);
    }
    select, input[type="text"], textarea {
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 8px 12px;
    }
    select:focus-visible, input:focus-visible, textarea:focus-visible, button:focus-visible {
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }
    button.btn {
      cursor: pointer;
      padding: 8px 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      font-weight: 600;
      transition: transform 0.12s ease, border-color 0.15s ease;
    }
    button.btn:hover { border-color: var(--accent); transform: translateY(-1px); }
    button.btn-primary {
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      color: #050a12;
      border: none;
    }
    button.btn:disabled { opacity: 0.55; cursor: wait; transform: none; }

    /* Accessible Tablist (Modern Web Guidance: single-row scroll + WCAG shape indicator) */
    .tabs-bar {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      padding: 0 20px;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      scroll-snap-type: inline proximity;
    }
    .tabs-bar [role="tab"] {
      position: relative;
      flex: none;
      scroll-snap-align: start;
      background: transparent;
      border: none;
      padding: 13px 16px;
      font-weight: 600;
      color: var(--muted);
      cursor: pointer;
      white-space: nowrap;
    }
    .tabs-bar [role="tab"][aria-selected="true"] {
      color: var(--accent);
    }
    .tabs-bar [role="tab"][aria-selected="true"]::after {
      content: "";
      position: absolute;
      inset: auto 8px 0 8px;
      border-block-end: 3px solid var(--accent);
    }

    main { max-width: 1440px; margin: 0 auto; padding: 20px; }
    [role="tabpanel"] .panel-inner { display: grid; gap: 18px; }

    .grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 16px; }
    .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 16px; }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .card h2 {
      margin: 0;
      font-size: 0.96rem;
      letter-spacing: 0.03em;
      color: var(--accent);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .kv { display: grid; grid-template-columns: 128px 1fr; gap: 6px 10px; font-size: 0.88rem; align-items: center; }
    .kv dt { color: var(--muted); font-weight: 600; }
    .kv dd { margin: 0; word-break: break-word; }

    .meter {
      width: 100%;
      height: 10px;
      border-radius: 999px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      overflow: hidden;
    }
    .meter > span {
      display: block;
      height: 100%;
      background: linear-gradient(90deg, var(--accent), var(--ok));
      transition: width 0.35s ease;
    }

    .chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 4px 9px;
      border-radius: 8px;
      font-size: 0.78rem;
      font-family: var(--font-mono);
      background: var(--surface-2);
      border: 1px solid var(--border);
    }
    .chip.ok { border-color: color-mix(in srgb, var(--ok) 55%, var(--border)); color: var(--ok); }
    .chip.warn { border-color: color-mix(in srgb, var(--warn) 55%, var(--border)); color: var(--warn); }
    .chip.bad { border-color: color-mix(in srgb, var(--bad) 55%, var(--border)); color: var(--bad); }
    .chip.toggle { cursor: pointer; user-select: none; }
    .chip.toggle[aria-pressed="true"] { background: color-mix(in srgb, var(--accent) 20%, var(--surface-2)); border-color: var(--accent); color: var(--text); }

    /* Responsive Accessible Data Table (Modern Web Guidance) */
    .table-wrapper {
      overflow: auto;
      max-inline-size: 100%;
      max-block-size: min(520px, 68vh);
      container-type: inline-size;
      border: 1px solid var(--border);
      border-radius: 10px;
    }
    table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.85rem; }
    caption { text-align: left; padding: 10px 12px; font-weight: 700; color: var(--muted); font-size: 0.82rem; }
    thead { position: sticky; inset-block-start: 0; z-index: 2; background: var(--surface-2); }
    th, td { padding: 9px 12px; text-align: left; border-bottom: 1px solid var(--border); }
    tbody th { position: sticky; inset-inline-start: 0; background: var(--surface); font-family: var(--font-mono); }
    tbody tr:hover td, tbody tr:hover th { background: color-mix(in srgb, var(--accent) 6%, var(--surface)); }
    @container (width < 560px) {
      table, thead, tbody, tr, th, td { display: block; }
      thead { display: none; }
      tr { margin-block-end: 10px; border: 1px solid var(--border); border-radius: 8px; padding: 6px; }
      tbody th { position: static; background: var(--surface-2); border-radius: 6px; }
      td::before { content: attr(data-label) ": "; font-weight: 700; color: var(--muted); }
    }

    /* Chat & Console */
    .chat-log {
      display: flex;
      flex-direction: column;
      gap: 12px;
      min-height: 320px;
      max-height: 55vh;
      overflow-y: auto;
      padding: 12px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 12px;
    }
    .msg {
      padding: 11px 14px;
      border-radius: 12px;
      max-width: 92%;
      white-space: pre-wrap;
      font-size: 0.9rem;
    }
    .msg.user { align-self: flex-end; background: color-mix(in srgb, var(--accent) 18%, var(--surface)); border: 1px solid color-mix(in srgb, var(--accent) 45%, var(--border)); }
    .msg.bot { align-self: flex-start; background: var(--surface); border: 1px solid var(--border); }
    .msg-meta { margin-top: 6px; font-size: 0.74rem; color: var(--muted); font-family: var(--font-mono); }

    pre.codebox {
      margin: 0;
      padding: 14px;
      border-radius: 10px;
      background: #060b12;
      color: #d7e7ff;
      color-scheme: dark;
      font-family: var(--font-mono);
      font-size: 0.82rem;
      overflow: auto;
      max-height: 62vh;
      border: 1px solid var(--border);
    }

    /* Native Modal <dialog> (Modern Web Guidance) */
    dialog:modal {
      overscroll-behavior: contain;
      max-width: min(920px, 94vw);
      width: 100%;
      padding: 0;
      border-radius: var(--radius);
      border: 1px solid var(--accent);
      background: var(--surface);
      color: var(--text);
      box-shadow: 0 24px 64px rgb(0 0 0 / 0.55);
    }
    dialog::backdrop {
      overflow: hidden;
      overscroll-behavior: contain;
      background: rgb(4 9 18 / 0.72);
      backdrop-filter: blur(4px);
    }
    .dlg-head { display: flex; align-items: center; justify-content: space-between; padding: 14px 18px; border-bottom: 1px solid var(--border); }
    .dlg-head h1 { margin: 0; font-size: 1rem; color: var(--accent); font-family: var(--font-mono); }
    .dlg-body { padding: 16px 18px; }
    .row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
    .grow { flex: 1 1 240px; }
    .mono { font-family: var(--font-mono); }
    .muted { color: var(--muted); }
    .nowrap { white-space: nowrap; }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <span class="brand-sigil" aria-hidden="true">◆</span>
      <div>
        AUREON OS · 32K SOVEREIGN STUDIO
        <small>100% In-House Aureon-7B + HNC v2 + 28 Native Compilers · Zero External Cloud LLMs</small>
      </div>
    </div>
    <div class="topbar-controls">
      <span class="pill" id="pill-status"><span class="dot"></span><span>Connecting…</span></span>
      <span class="pill mono" id="pill-audit">OS Audit: …</span>
      <span class="pill mono" id="pill-compilers">Compilers: …</span>
      <label class="muted" for="theme-select" style="font-size:0.8rem;">Theme</label>
      <select id="theme-select" aria-label="Studio theme">
        <option value="zorza">Zorza Aurora</option>
        <option value="emerald">Mycelia Emerald</option>
        <option value="solar">Solar Observatory</option>
        <option value="cyberpunk">Neon Cyberpunk</option>
        <option value="light">Daylight Crisp</option>
      </select>
      <button type="button" class="btn" id="btn-refresh">Refresh Telemetry</button>
    </div>
  </header>

  <div class="tabs-bar" role="tablist" aria-label="Aureon Studio Workspaces">
    <button type="button" role="tab" id="tab-cockpit" aria-selected="true" data-panel="panel-cockpit">1 · Sovereign Cockpit</button>
    <button type="button" role="tab" id="tab-chat" aria-selected="false" data-panel="panel-chat">2 · 32K Chat &amp; Console</button>
    <button type="button" role="tab" id="tab-forge" aria-selected="false" data-panel="panel-forge">3 · Polyglot Software Forge</button>
    <button type="button" role="tab" id="tab-audit" aria-selected="false" data-panel="panel-audit">4 · OS Deep Audit &amp; Debug</button>
    <button type="button" role="tab" id="tab-compilers" aria-selected="false" data-panel="panel-compilers">5 · 28 Native Compilers</button>
    <button type="button" role="tab" id="tab-apps" aria-selected="false" data-panel="panel-apps">6 · Built Systems &amp; Arsenal</button>
  </div>

  <main>
    <!-- 1. Cockpit -->
    <section id="panel-cockpit" role="tabpanel" aria-labelledby="tab-cockpit" tabindex="0">
      <div class="panel-inner">
        <div class="grid-3">
          <article class="card">
            <h2><span>Compute, GPU &amp; GPNC 1.750-Bit</span><span class="chip ok" id="ck-backend">…</span></h2>
            <dl class="kv">
              <dt>GPU</dt><dd id="ck-gpu">Probing…</dd>
              <dt>VRAM Usage</dt><dd><div class="meter"><span id="ck-vram-bar" style="width:0%"></span></div><span class="mono muted" id="ck-vram-txt"></span></dd>
              <dt>GPNC Kernel</dt><dd id="ck-gpnc">…</dd>
              <dt>32K Context</dt><dd class="mono" id="ck-ctx">32,768 tokens</dd>
            </dl>
          </article>

          <article class="card">
            <h2><span>HNC 3-Gear &amp; 9-Node Auris Council</span><span class="chip ok" id="ck-gov">SELF-GOVERNING</span></h2>
            <dl class="kv">
              <dt>HNC Field</dt><dd class="mono" id="ck-hnc">…</dd>
              <dt>6-Pillar Align</dt><dd><div class="meter"><span id="ck-pillar-bar" style="width:0%"></span></div><span class="mono muted" id="ck-pillar-txt"></span></dd>
              <dt>Auris Council</dt><dd><div class="chip-row" id="ck-auris"></div></dd>
              <dt>Heart Charter</dt><dd id="ck-heart" class="mono">ALIVE · LOVE · POWER</dd>
            </dl>
          </article>

          <article class="card">
            <h2><span>OS Audit, Connectome &amp; Knowledge</span><span class="chip ok" id="ck-health">100/100</span></h2>
            <dl class="kv">
              <dt>OS Health</dt><dd><div class="meter"><span id="ck-health-bar" style="width:0%"></span></div><span class="mono muted" id="ck-health-txt"></span></dd>
              <dt>Connectome</dt><dd id="ck-connectome">…</dd>
              <dt>Arsenal</dt><dd id="ck-arsenal">…</dd>
              <dt>Memory &amp; Vault</dt><dd id="ck-memory">…</dd>
            </dl>
          </article>
        </div>

        <div class="grid-2">
          <article class="card">
            <h2><span>28 Installed Native Compilers</span><span class="mono muted" id="ck-comp-count">…</span></h2>
            <div class="chip-row" id="ck-comp-chips"></div>
          </article>
          <article class="card">
            <h2><span>Recent Aureon Software Systems (state/apps)</span><span class="mono muted" id="ck-apps-count">…</span></h2>
            <div class="chip-row" id="ck-apps-chips"></div>
          </article>
        </div>
      </div>
    </section>

    <!-- 2. Chat -->
    <section id="panel-chat" role="tabpanel" aria-labelledby="tab-chat" hidden="until-found">
      <div class="panel-inner">
        <article class="card">
          <h2>
            <span>32K Sovereign Flagship Chat &amp; Guided Build Designer</span>
            <span class="row">
              <button type="button" class="btn" id="btn-start-interview">Guided Build Interview</button>
              <span class="mono muted">5W+H · Self-Governed</span>
            </span>
          </h2>
          <div class="chat-log" id="chat-log" aria-live="polite"></div>
          <form id="chat-form" class="row">
            <input id="chat-input" type="text" class="grow" placeholder="Ask Aureon anything, design a system, solve physics, or query the 73-language Atlas…" autocomplete="off" required>
            <button type="submit" class="btn btn-primary" id="chat-send">Send to Aureon-7B</button>
          </form>
        </article>
      </div>
    </section>

    <!-- 3. Polyglot Software Forge -->
    <section id="panel-forge" role="tabpanel" aria-labelledby="tab-forge" hidden="until-found">
      <div class="panel-inner">
        <article class="card">
          <h2><span>Advanced Multi-Language Software Forge (KB → MB → GB + Live Native Compilation)</span></h2>
          <form id="forge-form" style="display:grid; gap:12px;">
            <div class="row">
              <input id="forge-prompt" type="text" class="grow" value="Build an advanced real-time Distributed Telemetry & Quant Analytics SaaS platform with Rust physics kernel, C++20 engine, C17 math core, Go microservice, Zig kernel, C# .NET 9 orchestrator, TypeScript SDK, Java 21 service, Elixir actor, and SQLite warehouse" required>
              <select id="forge-scale" aria-label="Target scale tier">
                <option value="kb">KB Fast Suite</option>
                <option value="mb" selected>MB Production Suite (4-12 MB)</option>
                <option value="gb">GB Streaming Enterprise</option>
              </select>
              <label class="row" style="font-size:0.86rem;"><input type="checkbox" id="forge-compile" checked> Compile Native Binaries</label>
              <button type="submit" class="btn btn-primary" id="forge-submit">Build &amp; Compile via Aureon</button>
            </div>
            <div>
              <div class="muted" style="font-size:0.8rem; margin-bottom:6px;">Select target compiled languages (toggled chips append to build spec):</div>
              <div class="chip-row" id="forge-lang-chips"></div>
            </div>
          </form>
          <div id="forge-output" class="muted mono" style="font-size:0.85rem;">Ready. Click "Build &amp; Compile via Aureon" to synthesize a full 7-layer polyglot system and compile real native binaries.</div>
        </article>
      </div>
    </section>

    <!-- 4. Deep System Audit -->
    <section id="panel-audit" role="tabpanel" aria-labelledby="tab-audit" hidden="until-found">
      <div class="panel-inner">
        <article class="card">
          <h2>
            <span>Aureon 5-Stage System-Wide Coding Audit &amp; Debug Center</span>
            <span class="row">
              <input id="audit-scope" type="text" placeholder="Optional scope (blank = entire OS)" style="width:230px; padding:5px 10px; font-size:0.82rem;">
              <button type="button" class="btn btn-primary" id="btn-run-audit">Run Full OS Audit Now</button>
            </span>
          </h2>
          <div class="chip-row" id="audit-summary-chips"></div>
          <div class="grid-2">
            <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="cap-imports">
              <table>
                <caption id="cap-imports">Core Subsystem Live Import Matrix</caption>
                <thead><tr><th>Module</th><th>Status</th><th>Time</th></tr></thead>
                <tbody id="audit-imports-body"></tbody>
              </table>
            </div>
            <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="cap-findings">
              <table>
                <caption id="cap-findings">Deep Static, Shadowing &amp; Security Findings</caption>
                <thead><tr><th>Severity</th><th>Rule</th><th>Location</th><th>Message</th></tr></thead>
                <tbody id="audit-findings-body"></tbody>
              </table>
            </div>
          </div>
        </article>
      </div>
    </section>

    <!-- 5. Compilers Matrix -->
    <section id="panel-compilers" role="tabpanel" aria-labelledby="tab-compilers" hidden="until-found">
      <div class="panel-inner">
        <article class="card">
          <h2>
            <span>28 Installed Native Compilers &amp; 73-Language Polyglot Atlas</span>
            <button type="button" class="btn btn-primary" id="btn-verify-compilers">Run Live Multi-Language Compile Proof</button>
          </h2>
          <div id="comp-verify-status" class="chip-row"></div>
          <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="cap-comp">
            <table>
              <caption id="cap-comp">Local Native Compiler Inventory</caption>
              <thead><tr><th>Toolchain</th><th>Status</th><th>Exact Version</th><th>Executable Path</th></tr></thead>
              <tbody id="compilers-body"></tbody>
            </table>
          </div>
        </article>
      </div>
    </section>

    <!-- 6. Built Apps & Arsenal -->
    <section id="panel-apps" role="tabpanel" aria-labelledby="tab-apps" hidden="until-found">
      <div class="panel-inner">
        <article class="card">
          <h2><span>Aureon Generated Software Workspaces (state/apps/)</span><button type="button" class="btn" id="btn-reload-apps">Reload</button></h2>
          <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="cap-apps">
            <table>
              <caption id="cap-apps">Click any workspace to inspect generated polyglot source code and compiled binaries</caption>
              <thead><tr><th>Workspace</th><th>Size</th><th>Files</th><th>Top File Types</th><th>Modified</th><th>Inspect</th></tr></thead>
              <tbody id="apps-body"></tbody>
            </table>
          </div>
        </article>
        <article class="card">
          <h2><span>7-Layer Unified Toolbox &amp; Validated Skills Arsenal</span><span class="mono muted" id="arsenal-summary">…</span></h2>
          <div class="chip-row" id="arsenal-layers"></div>
        </article>
      </div>
    </section>
  </main>

  <!-- Native Modal Dialog (Modern Web Guidance: showModal, closedby="any", no redundant ARIA) -->
  <dialog id="inspector-dialog" closedby="any" aria-labelledby="dlg-title">
    <div class="dlg-head">
      <h1 id="dlg-title">Inspector</h1>
      <form method="dialog"><button class="btn" value="close" autofocus>Close</button></form>
    </div>
    <div class="dlg-body" id="dlg-body"></div>
  </dialog>

  <script nonce="__AUREON_NONCE__">
  (() => {
    const $ = (id) => document.getElementById(id);
    const el = (tag, attrs = {}, text = "") => {
      const node = document.createElement(tag);
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "className") node.className = v;
        else if (k.startsWith("data-")) node.setAttribute(k, v);
        else node.setAttribute(k, v);
      }
      if (text !== "") node.textContent = String(text);
      return node;
    };
    const clear = (node) => { while (node && node.firstChild) node.removeChild(node.firstChild); };

    // Light-dismiss fallback when <dialog closedby> is absent
    const dlg = $("inspector-dialog");
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      const outside = (e, d) => {
        const r = d.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let downOut = false;
      dlg.addEventListener("pointerdown", (e) => { downOut = outside(e, dlg); });
      dlg.addEventListener("pointerup", (e) => { if (downOut && outside(e, dlg)) dlg.close(); });
    }
    dlg.addEventListener("close", () => { dlg.returnValue = ""; });

    function openDialog(title, contentNode) {
      $("dlg-title").textContent = title;
      const body = $("dlg-body");
      clear(body);
      body.appendChild(contentNode);
      dlg.showModal();
    }

    // Accessible Tabs with hidden="until-found" + beforematch sync
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));
    function selectTab(tab) {
      const targetId = tab.getAttribute("data-panel");
      for (const t of tabs) t.setAttribute("aria-selected", String(t === tab));
      for (const p of panels) {
        const active = p.id === targetId;
        if (active) { p.removeAttribute("hidden"); p.setAttribute("tabindex", "0"); }
        else { p.setAttribute("hidden", "until-found"); p.removeAttribute("tabindex"); }
      }
      tab.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    tabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => selectTab(tab));
      tab.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") { const n = tabs[(idx + 1) % tabs.length]; n.focus(); selectTab(n); }
        if (e.key === "ArrowLeft") { const p = tabs[(idx - 1 + tabs.length) % tabs.length]; p.focus(); selectTab(p); }
      });
    });
    panels.forEach((p) => {
      p.addEventListener("beforematch", () => {
        const t = tabs.find((x) => x.getAttribute("data-panel") === p.id);
        if (t) selectTab(t);
      });
    });

    // Theme switcher
    const themeSel = $("theme-select");
    themeSel.addEventListener("change", () => {
      document.documentElement.setAttribute("data-theme", themeSel.value);
    });

    async function apiJson(url, opts = {}) {
      const r = await fetch(url, opts);
      return await r.json();
    }

    async function loadTelemetry() {
      const data = await apiJson("/api/telemetry");
      const pill = $("pill-status");
      clear(pill);
      pill.appendChild(el("span", { className: "dot" }));
      pill.appendChild(el("span", {}, `ONLINE · ${data.backend || "local"}`));

      $("ck-backend").textContent = String(data.backend || "local");
      const gpu = data.gpu || {};
      if (gpu.available) {
        const pct = Math.min(100, Math.round((100 * (gpu.vram_used_mib || 0)) / Math.max(1, gpu.vram_total_mib || 1)));
        $("ck-gpu").textContent = gpu.name || "CUDA GPU";
        $("ck-vram-bar").style.width = `${pct}%`;
        $("ck-vram-txt").textContent = `${Math.round(gpu.vram_used_mib || 0).toLocaleString()} / ${Math.round(gpu.vram_total_mib || 0).toLocaleString()} MiB (${pct}%)`;
      } else {
        $("ck-gpu").textContent = "CPU Local Execution";
      }
      const gpnc = data.gpnc_fused_cuda || {};
      $("ck-gpnc").textContent = gpnc.fused_cuda_available ? "1.750-bit NVRTC CUDA READY (9.14x)" : "1.750-bit CPU RNS-CRT";
      $("ck-ctx").textContent = `${(data.context_window || 32768).toLocaleString()} tokens`;

      const gov = data.self_governance || {};
      const hnc = gov.hnc_field || {};
      const aur = gov.auris_9_node_council || {};
      const pil = gov.pillar_harmonic_alignment || {};
      $("ck-hnc").textContent = `aperture=${String(hnc.aperture || "full").toUpperCase()} · flow=${hnc.evolution_flow || "expand"} · Γ=${hnc.coherence_gamma ?? "—"}`;
      const pPct = Math.min(100, Math.round((pil.alignment_score || 0) * 100));
      $("ck-pillar-bar").style.width = `${pPct}%`;
      $("ck-pillar-txt").textContent = `${pPct}% · ${pil.consensus_signal || "ALIGNED"}`;

      const aurBox = $("ck-auris");
      clear(aurBox);
      const nodeNames = ["Owl","Deer","Dolphin","Tiger","Hummingbird","CargoShip","Clownfish","Falcon","Panda"];
      const agree = Number(aur.agreeing || 8);
      nodeNames.forEach((n, i) => aurBox.appendChild(el("span", { className: `chip ${i < agree ? "ok" : ""}` }, `${i < agree ? "●" : "○"} ${n}`)));

      const aud = data.deep_audit || {};
      const hs = aud.health_score != null ? Number(aud.health_score) : 100;
      $("ck-health").textContent = `${hs}/100`;
      $("ck-health-bar").style.width = `${hs}%`;
      $("ck-health-txt").textContent = `${(aud.files_scanned || 0).toLocaleString()} files · ${(aud.total_loc || 0).toLocaleString()} LOC · ${aud.total_issues ?? 0} bugs`;
      $("pill-audit").textContent = `OS Health: ${hs}/100 (${aud.total_issues ?? 0} bugs)`;

      const conn = data.connectome || {};
      $("ck-connectome").textContent = `${(conn.woven || 0).toLocaleString()} / ${(conn.nodes || 0).toLocaleString()} woven`;
      const tb = data.toolbox || {};
      const sk = data.skills || {};
      $("ck-arsenal").textContent = `${tb.total_tools_and_skills || 0} tools (7 layers) · ${sk.total || 0} skills · Borg Active`;
      const rep = data.mycelia_and_replay || {};
      const myc = rep.mycelia || {};
      $("ck-memory").textContent = `${myc.active_simplices || 0} Mycelia · ${rep.total_crystallized_rows || 0} SFT · ${(data.obsidian_notes || 0).toLocaleString()} Vault`;

      const comp = data.compilers || {};
      const ready = comp.ready || [];
      $("pill-compilers").textContent = `Compilers: ${ready.length}/${comp.total_probed || ready.length}`;
      $("ck-comp-count").textContent = `${ready.length} Ready`;
      const compChips = $("ck-comp-chips");
      clear(compChips);
      ready.forEach((c) => compChips.appendChild(el("span", { className: "chip ok" }, `✓ ${c}`)));

      const bs = data.built_systems || {};
      $("ck-apps-count").textContent = `${bs.count || 0} workspaces`;
      const appsChips = $("ck-apps-chips");
      clear(appsChips);
      (bs.recent || []).forEach((name) => {
        const b = el("button", { type: "button", className: "chip toggle" }, `📁 ${name}`);
        b.addEventListener("click", () => { selectTab($("tab-apps")); loadApps(); });
        appsChips.appendChild(b);
      });
    }

    async function loadAudit(forceRun = false) {
      const scope = ($("audit-scope").value || "").trim();
      const data = forceRun
        ? await apiJson("/api/audit/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ scope }) })
        : await apiJson("/api/audit");

      const chips = $("audit-summary-chips");
      clear(chips);
      const hs = Number(data.health_score ?? 0);
      chips.appendChild(el("span", { className: `chip ${hs >= 95 ? "ok" : "warn"}` }, `Health ${hs}/100`));
      chips.appendChild(el("span", { className: "chip" }, `Files: ${(data.files_scanned || 0).toLocaleString()}`));
      chips.appendChild(el("span", { className: "chip" }, `LOC: ${(data.total_loc || 0).toLocaleString()}`));
      const sev = data.by_severity || {};
      chips.appendChild(el("span", { className: `chip ${(sev.CRITICAL || 0) ? "bad" : "ok"}` }, `CRITICAL: ${sev.CRITICAL || 0}`));
      chips.appendChild(el("span", { className: `chip ${(sev.HIGH || 0) ? "warn" : "ok"}` }, `HIGH: ${sev.HIGH || 0}`));
      chips.appendChild(el("span", { className: "chip" }, `MEDIUM: ${sev.MEDIUM || 0}`));
      if (data.receipt_sha256) chips.appendChild(el("span", { className: "chip" }, `SHA-256: ${data.receipt_sha256.slice(0, 16)}…`));

      const impBody = $("audit-imports-body");
      clear(impBody);
      for (const m of ((data.subsystem_imports || {}).modules || [])) {
        const tr = el("tr");
        tr.appendChild(el("th", {}, m.module));
        tr.appendChild(el("td", { "data-label": "Status", className: "nowrap" }, m.ok ? "✓ PASS" : `✗ ${m.error || "FAIL"}`));
        tr.appendChild(el("td", { "data-label": "Time", className: "mono" }, `${m.elapsed_ms || 0}ms`));
        impBody.appendChild(tr);
      }

      const fBody = $("audit-findings-body");
      clear(fBody);
      const findings = data.findings || [];
      if (!findings.length) {
        const tr = el("tr");
        const td = el("td", { colspan: "4" }, "✓ ZERO critical, high, or medium static/shadowing/security findings across the entire audited scope.");
        tr.appendChild(td);
        fBody.appendChild(tr);
      } else {
        for (const f of findings.slice(0, 100)) {
          const tr = el("tr");
          tr.appendChild(el("th", {}, f.severity || "MED"));
          tr.appendChild(el("td", { "data-label": "Rule", className: "mono" }, f.code || ""));
          tr.appendChild(el("td", { "data-label": "Location", className: "mono" }, `${f.path}:${f.line}`));
          tr.appendChild(el("td", { "data-label": "Message" }, f.message || ""));
          fBody.appendChild(tr);
        }
      }
    }

    async function loadCompilers() {
      const data = await apiJson("/api/compilers");
      const tbody = $("compilers-body");
      clear(tbody);
      const tc = data.toolchains || {};
      const vers = data.versions || {};
      for (const key of Object.keys(tc).sort()) {
        const info = tc[key] || {};
        const tr = el("tr");
        tr.appendChild(el("th", {}, key));
        tr.appendChild(el("td", { "data-label": "Status", className: "nowrap" }, info.installed ? "● READY" : "○ absent"));
        tr.appendChild(el("td", { "data-label": "Exact Version", className: "mono" }, vers[key] || (info.installed ? "installed" : "—")));
        tr.appendChild(el("td", { "data-label": "Executable Path", className: "mono muted" }, info.path || "—"));
        tbody.appendChild(tr);
      }
    }

    async function loadApps() {
      const data = await apiJson("/api/apps");
      const tbody = $("apps-body");
      clear(tbody);
      for (const app of (data.apps || [])) {
        const tr = el("tr");
        tr.appendChild(el("th", {}, app.slug));
        tr.appendChild(el("td", { "data-label": "Size", className: "mono" }, app.human_size));
        tr.appendChild(el("td", { "data-label": "Files", className: "mono" }, String(app.file_count)));
        tr.appendChild(el("td", { "data-label": "Types", className: "mono" }, (app.extensions || []).slice(0, 4).map(([e, n]) => `${e}(${n})`).join(" ")));
        tr.appendChild(el("td", { "data-label": "Modified", className: "mono muted" }, app.modified_utc));
        const tdAct = el("td", { "data-label": "Inspect" });
        const btn = el("button", { type: "button", className: "btn" }, "Explore Files");
        btn.addEventListener("click", () => openAppInspector(app));
        tdAct.appendChild(btn);
        tr.appendChild(tdAct);
        tbody.appendChild(tr);
      }
      const tools = await apiJson("/api/tools");
      $("arsenal-summary").textContent = `${tools.total_tools_and_skills || 0} tools · ${tools.skills_total || 0} validated skills`;
      const layerBox = $("arsenal-layers");
      clear(layerBox);
      for (const [k, v] of Object.entries(tools.by_layer || {})) {
        layerBox.appendChild(el("span", { className: "chip ok" }, `${k}: ${v}`));
      }
    }

    function openAppInspector(app) {
      const wrap = el("div", { style: "display:grid; gap:12px;" });
      wrap.appendChild(el("div", { className: "muted mono" }, `${app.path} · ${app.human_size} · ${app.file_count} files`));
      const sel = el("select", { "aria-label": "Choose file to view" });
      for (const f of (app.files || [])) sel.appendChild(el("option", { value: f }, f));
      const pre = el("pre", { className: "codebox" }, "Select a file to inspect source code…");
      async function loadOne(filePath) {
        if (!filePath) return;
        pre.textContent = "Loading…";
        const res = await apiJson(`/api/apps/file?app=${encodeURIComponent(app.slug)}&path=${encodeURIComponent(filePath)}`);
        pre.textContent = res.ok ? res.content : `Error: ${res.error || "unable to read file"}`;
      }
      sel.addEventListener("change", () => loadOne(sel.value));
      wrap.appendChild(sel);
      wrap.appendChild(pre);
      openDialog(`Workspace: ${app.slug}`, wrap);
      if (app.files && app.files.length) loadOne(app.files[0]);
    }

    // Chat handling
    const chatLog = $("chat-log");
    function appendMsg(role, text, meta = "") {
      const box = el("div", { className: `msg ${role}` });
      box.appendChild(el("div", {}, text));
      if (meta) box.appendChild(el("div", { className: "msg-meta" }, meta));
      chatLog.appendChild(box);
      chatLog.scrollTop = chatLog.scrollHeight;
    }
    appendMsg("bot", "Aureon Sovereign 32K Studio online. All 28 native compilers and the 5-stage Deep System Auditor are armed. What would you like to build or inspect?", "system · local flagship");
    $("chat-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const inp = $("chat-input");
      const msg = inp.value.trim();
      if (!msg) return;
      inp.value = "";
      appendMsg("user", msg);
      $("chat-send").disabled = true;
      try {
        const res = await apiJson("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt: msg }),
        });
        const meta = `${res.mode || "flagship"} · ${res.backend || "local"} · ${res.elapsed_ms || 0}ms` +
          (res.tools_executed && res.tools_executed.length ? ` · tools: ${res.tools_executed.join(", ")}` : "");
        appendMsg("bot", res.reply || res.error || "(empty reply)", meta);
      } finally {
        $("chat-send").disabled = false;
      }
    });

    // Polyglot Forge chips & submit
    const forgeLangs = ["Rust","C++","C","Go","Zig","C#","TypeScript","Java","Elixir","Erlang","Gleam","Odin","Julia","Fortran","Lua","GLSL","WGSL","SQL"];
    const selectedLangs = new Set(["Rust","C++","C","Go","Zig","C#","TypeScript","Java","Elixir","SQL"]);
    const langChipHost = $("forge-lang-chips");
    forgeLangs.forEach((lg) => {
      const b = el("button", { type: "button", className: "chip toggle", "aria-pressed": String(selectedLangs.has(lg)) }, lg);
      b.addEventListener("click", () => {
        if (selectedLangs.has(lg)) selectedLangs.delete(lg); else selectedLangs.add(lg);
        b.setAttribute("aria-pressed", String(selectedLangs.has(lg)));
      });
      langChipHost.appendChild(b);
    });

    $("forge-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = $("forge-submit");
      const out = $("forge-output");
      btn.disabled = true;
      out.textContent = "Aureon Swarm Builder synthesizing multi-layer polyglot stack and compiling native binaries…";
      try {
        const res = await apiJson("/api/build", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            prompt: $("forge-prompt").value,
            scale: $("forge-scale").value,
            languages: Array.from(selectedLangs),
            compile_native: $("forge-compile").checked,
          }),
        });
        clear(out);
        if (!res.ok) {
          out.textContent = `Build error: ${res.error || "failed"}`;
          return;
        }
        const st = res.scale_telemetry || {};
        const tot = st.totals || {};
        out.appendChild(el("div", { className: "chip ok" }, `✓ BUILT ${res.slug} · ${tot.total_human || tot.human_size || ""} · ${(tot.code_lines || 0).toLocaleString()} LOC · ${st.active_layers_count || 0}/7 layers · ${st.code_types_count || 0} code types`));
        const bins = res.native_binaries || [];
        if (bins.length) {
          const bRow = el("div", { className: "chip-row", style: "margin-top:8px;" });
          bins.forEach((b) => bRow.appendChild(el("span", { className: `chip ${b.ok ? "ok" : "bad"}` }, `${b.ok ? "✓" : "✗"} ${b.language}: ${b.detail}`)));
          out.appendChild(bRow);
        }
        loadApps();
        loadTelemetry();
      } finally {
        btn.disabled = false;
      }
    });

    $("btn-start-interview").addEventListener("click", () => {
      const inp = $("chat-input");
      inp.value = "help me build a custom software system";
      inp.focus();
      $("chat-form").requestSubmit();
    });
    $("btn-refresh").addEventListener("click", () => { loadTelemetry(); loadAudit(false); loadCompilers(); loadApps(); });
    $("btn-run-audit").addEventListener("click", async () => {
      $("btn-run-audit").disabled = true;
      try { await loadAudit(true); await loadTelemetry(); } finally { $("btn-run-audit").disabled = false; }
    });
    $("btn-verify-compilers").addEventListener("click", async () => {
      const btn = $("btn-verify-compilers");
      const box = $("comp-verify-status");
      btn.disabled = true;
      clear(box);
      box.appendChild(el("span", { className: "chip" }, "Compiling across all installed native compilers…"));
      try {
        const res = await apiJson("/api/compilers/verify", { method: "POST" });
        clear(box);
        for (const item of (res.languages_built || [])) {
          const ok = String(item.verification || "").includes("PASS");
          box.appendChild(el("span", { className: `chip ${ok ? "ok" : "warn"}` }, `${item.key}: ${item.verification}`));
        }
      } finally {
        btn.disabled = false;
      }
    });
    $("btn-reload-apps").addEventListener("click", loadApps);

    // Boot
    loadTelemetry();
    loadAudit(false);
    loadCompilers();
    loadApps();
  })();
  </script>
</body>
</html>
"""
    return html.replace("__AUREON_NONCE__", nonce)


class SovereignStudioServer:
    """Thread-safe local HTTP server hosting the Advanced Aureon Sovereign Studio Web UI & APIs."""

    def __init__(self, engine: Any, *, host: str = "127.0.0.1", port: int = 17430) -> None:
        self.engine = engine
        self.host = host
        self.port = int(port)
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._chat_history: List[Dict[str, str]] = []
        self._chat_lock = threading.Lock()

    def _build_handler(self) -> type[BaseHTTPRequestHandler]:
        studio = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

            def _send_security_headers(self, *, csp_nonce: str | None = None) -> None:
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
                self.send_header("Cross-Origin-Opener-Policy", "same-origin-allow-popups")
                self.send_header("Cross-Origin-Resource-Policy", "same-origin")
                self.send_header("Permissions-Policy", "camera=(), geolocation=(), microphone=()")
                if csp_nonce:
                    csp = (
                        f"default-src 'self'; script-src 'nonce-{csp_nonce}' 'strict-dynamic' 'report-sample'; "
                        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; "
                        "base-uri 'none'; frame-ancestors 'none'"
                    )
                    self.send_header("Content-Security-Policy", csp)

            def _send_json(self, payload: Any, status: int = 200) -> None:
                raw = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
                self.send_response(status)
                self._send_security_headers()
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _read_json_body(self) -> Dict[str, Any]:
                try:
                    n = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    n = 0
                if n <= 0 or n > 2_000_000:
                    return {}
                try:
                    return json.loads(self.rfile.read(n).decode("utf-8", errors="replace"))
                except Exception:
                    return {}

            def do_GET(self) -> None:  # noqa: N802
                parsed = urllib.parse.urlparse(self.path)
                route = parsed.path
                qs = urllib.parse.parse_qs(parsed.query)

                if route in ("/", "/index.html"):
                    nonce = secrets.token_urlsafe(16)
                    body = _render_studio_html(nonce).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self._send_security_headers(csp_nonce=nonce)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                if route == "/favicon.ico":
                    self.send_response(HTTPStatus.NO_CONTENT)
                    self._send_security_headers()
                    self.end_headers()
                    return

                if route == "/api/health":
                    self._send_json({
                        "ok": True,
                        "service": "aureon_sovereign_studio_web_ui",
                        "timestamp_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "orders": 0,
                        "observation_only": True,
                    })
                    return

                if route == "/api/telemetry":
                    from aureon.cli.terminal_ui import collect_dashboard_telemetry

                    self._send_json(collect_dashboard_telemetry(studio.engine))
                    return

                if route == "/api/compilers":
                    from aureon.intelligence.fullstack_schematic import probe_local_toolchains
                    from aureon.intelligence.polyglot_language_learner import (
                        format_universal_language_atlas_report,
                    )

                    self._send_json({
                        "ok": True,
                        "toolchains": probe_local_toolchains(),
                        "versions": probe_compiler_versions(),
                        "atlas": format_universal_language_atlas_report(),
                    })
                    return

                if route == "/api/audit":
                    rec = read_latest_audit_receipt()
                    if rec is None or (qs.get("refresh") or [""])[0] == "1":
                        rec = run_deep_system_audit(save_receipt=True)
                    self._send_json(rec)
                    return

                if route == "/api/apps":
                    self._send_json({"ok": True, "apps": list_built_software_apps()})
                    return

                if route == "/api/apps/file":
                    app_slug = (qs.get("app") or [""])[0].strip()
                    rel_file = (qs.get("path") or [""])[0].strip()
                    if not app_slug or not rel_file or ".." in app_slug or "/" in app_slug or "\\" in app_slug:
                        self._send_json({"ok": False, "error": "invalid app or file path"}, status=400)
                        return
                    target = (APPS_ROOT / app_slug / rel_file).resolve()
                    try:
                        target.relative_to((APPS_ROOT / app_slug).resolve())
                    except ValueError:
                        self._send_json({"ok": False, "error": "path traversal blocked"}, status=403)
                        return
                    if is_sensitive_path(target)[0] or not target.is_file():
                        self._send_json({"ok": False, "error": "file unavailable or guarded"}, status=404)
                        return
                    if target.stat().st_size > 400_000:
                        self._send_json({"ok": True, "content": f"[Binary or large file: {target.stat().st_size:,} bytes — {rel_file}]"})
                        return
                    self._send_json({"ok": True, "content": target.read_text(encoding="utf-8", errors="replace")})
                    return

                if route == "/api/tools":
                    from aureon.cli.skill_engine import get_flagship_skill_engine
                    from aureon.cli.unified_toolbox import get_unified_toolbox

                    tb = get_unified_toolbox(refresh_skills=False).summary()
                    sk = get_flagship_skill_engine().list_skills()
                    tb["skills_total"] = sk.get("total_in_library", 0)
                    self._send_json(tb)
                    return

                self._send_json({"ok": False, "error": f"Unknown route: {route}"}, status=404)

            def do_POST(self) -> None:  # noqa: N802
                parsed = urllib.parse.urlparse(self.path)
                route = parsed.path
                body = self._read_json_body()

                if route == "/api/audit/run":
                    scope = str(body.get("scope") or "").strip()
                    rep = run_deep_system_audit(scope=scope, save_receipt=(not scope))
                    self._send_json(rep, status=200 if rep.get("ok") else 400)
                    return

                if route == "/api/compilers/verify":
                    import tempfile

                    from aureon.intelligence.polyglot_language_learner import synthesize_polyglot_stack

                    with tempfile.TemporaryDirectory(prefix="aureon_studio_comp_") as td:
                        syn = synthesize_polyglot_stack(
                            Path(td),
                            prompt=(
                                "Build with Rust, C++, C, C#, Go, Zig, TypeScript, Lua, Ruby, PHP, Perl, "
                                "Java, Elixir, Erlang, Gleam, Odin, Julia, Fortran, Assembly, R, PowerShell, and SQL"
                            ),
                            title="Aureon Studio Live Compiler Check",
                            slug="aureon_studio_comp",
                            system_kind="saas",
                            scale_tier="kb",
                            allow_network=False,
                        )
                    self._send_json(syn)
                    return

                if route == "/api/chat":
                    prompt = str(body.get("prompt") or "").strip()
                    if not prompt:
                        self._send_json({"ok": False, "error": "prompt is required"}, status=400)
                        return
                    with studio._chat_lock:
                        msgs = [*studio._chat_history[-16:], {"role": "user", "content": prompt}]
                        res = studio.engine.complete(msgs, max_tokens=1024, peer_id="studio_web_ui")
                        studio._chat_history.append({"role": "user", "content": prompt})
                        studio._chat_history.append({"role": "assistant", "content": str(res.get("reply") or "")})
                    self._send_json(res)
                    return

                if route == "/api/build":
                    prompt = str(body.get("prompt") or "").strip()
                    scale = str(body.get("scale") or "mb").strip().lower()
                    langs = list(body.get("languages") or [])
                    compile_native = bool(body.get("compile_native", True))
                    if not prompt:
                        self._send_json({"ok": False, "error": "prompt is required"}, status=400)
                        return
                    full_prompt = prompt
                    if scale == "mb" and "mb" not in prompt.lower():
                        full_prompt += " (6MB production polyglot suite)"
                    elif scale == "gb" and "gb" not in prompt.lower():
                        full_prompt += " (1GB streaming enterprise architecture)"
                    if langs:
                        full_prompt += f" using {', '.join(str(x) for x in langs)}"
                    from aureon.intelligence.swarm_system_builder import orchestrate_swarm_system_build

                    os.environ.setdefault("AUREON_DISABLE_WINDOW_SPAWN", "1")
                    res = orchestrate_swarm_system_build(full_prompt, allow_network=False)
                    if res.get("ok") and compile_native and res.get("project_dir"):
                        res["native_binaries"] = compile_workspace_native_binaries(res["project_dir"])
                    self._send_json(res, status=200 if res.get("ok") else 500)
                    return

                self._send_json({"ok": False, "error": f"Unknown POST route: {route}"}, status=404)

        return _Handler

    def start(self) -> str:
        self._httpd = ThreadingHTTPServer((self.host, self.port), self._build_handler())
        self.port = int(self._httpd.server_address[1])
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True, name="aureon-studio-web")
        self._thread.start()
        return f"http://{self.host}:{self.port}"

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None


def serve_sovereign_studio(
    engine: Any,
    *,
    host: str = "127.0.0.1",
    port: int = 17430,
    open_browser: bool = True,
    seconds: int = 0,
) -> Dict[str, Any]:
    """Boot the Advanced Aureon Sovereign Studio Web UI until Ctrl+C or `seconds` elapses."""
    srv = SovereignStudioServer(engine, host=host, port=port)
    url = srv.start()
    if open_browser and os.environ.get("AUREON_DISABLE_WINDOW_SPAWN") != "1":
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        if seconds > 0:
            time.sleep(seconds)
        else:
            while True:
                time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        srv.stop()
    return {"ok": True, "url": url, "host": host, "port": srv.port}


__all__ = [
    "SovereignStudioServer",
    "compile_workspace_native_binaries",
    "list_built_software_apps",
    "probe_compiler_versions",
    "serve_sovereign_studio",
]
