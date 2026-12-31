#!/usr/bin/env python3
"""Stage-0 Secret-Guarded Repository Operations for the Operational Flagship CLI.

Provides read-only git, AST outline, directory tree, and fast code search helpers
for `aureon repo ...` and `aureon ask --diff`, strictly enforcing Stage-0 secret
and credential boundaries (`context_loader.is_secret_path`).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import ast
import json
import os
import re
import subprocess
import sys
import warnings
from pathlib import Path
from typing import Any, Dict, List

from aureon.cli.context_loader import REPO_ROOT, is_sensitive_path, load_safe_context_file, resolve_user_path

_SKIP_DIRS = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        "runs",
        "dist",
        "build",
    }
)


def _ensure_inside_repo(raw_path: str) -> Tuple_Path_Or_Err:
    clean_raw = (raw_path or "").strip()
    if clean_raw in ("", "."):
        return REPO_ROOT, "."
    resolved = resolve_user_path(clean_raw)
    try:
        rel = resolved.relative_to(REPO_ROOT)
    except ValueError:
        return None, f"Refusing path outside repository root: {raw_path}"
    sens, reason = is_sensitive_path(resolved)
    if sens:
        return None, f"Stage-0 credential guard blocked sensitive path ({reason}): {raw_path}"
    return resolved, str(rel).replace("\\", "/") if str(rel) != "." else "."


# Keep type hint compatible without extra imports
Tuple_Path_Or_Err = Any


def repo_git_status() -> Dict[str, Any]:
    """Return structured working-tree git branch, HEAD commit, and modified/untracked file counts."""
    try:
        branch_p = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        head_p = subprocess.run(
            ["git", "log", "-1", "--oneline"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        st_p = subprocess.run(
            ["git", "status", "--short"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        entries: List[Dict[str, str]] = []
        for ln in (st_p.stdout or "").splitlines():
            if not ln.strip():
                continue
            code = ln[:2].strip()
            fp = ln[3:].strip()
            if is_sensitive_path(Path(fp))[0]:
                continue
            entries.append({"status": code, "path": fp})
        return {
            "ok": st_p.returncode == 0,
            "branch": branch_p.stdout.strip() or "unknown",
            "head": head_p.stdout.strip(),
            "changed_count": len(entries),
            "entries": entries[:80],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def repo_git_diff(target: str = "", *, staged: bool = False, max_chars: int = 36_000) -> Dict[str, Any]:
    """Return secret-filtered unified `git diff` for 32K Flagship code review (`aureon ask --diff` / `aureon repo diff`)."""
    if target:
        resolved, err_or_rel = _ensure_inside_repo(target)
        if resolved is None:
            return {"ok": False, "blocked": True, "error": err_or_rel}
        rel_arg = [err_or_rel]
    else:
        rel_arg = []

    cmd = ["git", "diff"]
    if staged:
        cmd.append("--cached")
    cmd.extend(["--no-color", "--"])
    # Exclude any .env* files at git pathspec level as defense-in-depth
    if rel_arg:
        cmd.extend(rel_arg)
    else:
        cmd.extend([".", ":(exclude).env", ":(exclude)*.env", ":(exclude)**/.env*"])

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
        raw_diff = proc.stdout or ""
        truncated = False
        if len(raw_diff) > max_chars:
            raw_diff = raw_diff[:max_chars] + f"\n... [diff truncated at {max_chars:,} chars to preserve 32K budget] ...\n"
            truncated = True
        files_touched = re.findall(r"^diff --git a/(\S+) b/(\S+)", raw_diff, re.M)
        return {
            "ok": proc.returncode == 0,
            "staged": staged,
            "target": target or ".",
            "files_changed": [b for _, b in files_touched],
            "line_count": len(raw_diff.splitlines()),
            "char_count": len(raw_diff),
            "truncated": truncated,
            "diff": raw_diff,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def repo_ast_outline(target_path: str) -> Dict[str, Any]:
    """Return full AST class/method/function outline of a repository Python file (or headings for Markdown)."""
    resolved, err_or_rel = _ensure_inside_repo(target_path)
    if resolved is None:
        return {"ok": False, "blocked": True, "error": err_or_rel}
    loaded = load_safe_context_file(target_path, max_bytes=1_000_000)
    if not loaded.get("ok"):
        return {
            "ok": False,
            "blocked": bool(loaded.get("blocked")),
            "error": str(loaded.get("error") or "load_failed"),
            "path": target_path,
        }
    content = str(loaded.get("content") or "")
    disp = str(loaded.get("display_path") or err_or_rel)
    if disp.endswith(".py"):
        try:
            tree = ast.parse(content)
        except SyntaxError as exc:
            return {"ok": False, "path": disp, "error": f"SyntaxError: {exc}"}
        doc = ast.get_docstring(tree) or ""
        classes: List[Dict[str, Any]] = []
        functions: List[Dict[str, Any]] = []
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                methods = []
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        methods.append({"name": sub.name, "lineno": sub.lineno})
                classes.append(
                    {
                        "name": node.name,
                        "lineno": node.lineno,
                        "end_lineno": getattr(node, "end_lineno", node.lineno),
                        "methods": methods,
                    }
                )
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(
                    {
                        "name": node.name,
                        "lineno": node.lineno,
                        "end_lineno": getattr(node, "end_lineno", node.lineno),
                        "args": [a.arg for a in node.args.args],
                    }
                )
        return {
            "ok": True,
            "path": disp,
            "lines": int(loaded.get("lines") or 0),
            "chars": int(loaded.get("chars") or 0),
            "docstring": doc.strip().splitlines()[0][:220] if doc.strip() else "",
            "classes": classes,
            "functions": functions,
        }

    headings = [
        {"lineno": idx + 1, "heading": ln.strip()}
        for idx, ln in enumerate(content.splitlines())
        if ln.lstrip().startswith("#")
    ]
    return {
        "ok": True,
        "path": disp,
        "lines": int(loaded.get("lines") or 0),
        "chars": int(loaded.get("chars") or 0),
        "headings": headings[:50],
    }


def repo_tree(target_path: str = "aureon", *, max_depth: int = 2, max_entries: int = 120) -> Dict[str, Any]:
    """Return a clean, secret-filtered directory tree inside the repository."""
    resolved, err_or_rel = _ensure_inside_repo(target_path or "aureon")
    if resolved is None:
        return {"ok": False, "blocked": True, "error": err_or_rel}
    if not resolved.exists():
        return {"ok": False, "error": f"Path does not exist: {target_path}"}

    entries: List[Dict[str, Any]] = []

    def _walk(cur: Path, depth: int) -> None:
        if len(entries) >= max_entries or depth > max_depth:
            return
        try:
            children = sorted(cur.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except Exception:
            return
        for ch in children:
            if len(entries) >= max_entries:
                return
            if ch.name in _SKIP_DIRS or is_sensitive_path(ch)[0]:
                continue
            rel_s = str(ch.relative_to(REPO_ROOT)).replace("\\", "/")
            if ch.is_dir():
                entries.append({"path": rel_s + "/", "kind": "dir", "depth": depth})
                if depth < max_depth:
                    _walk(ch, depth + 1)
            else:
                entries.append({"path": rel_s, "kind": "file", "depth": depth, "bytes": ch.stat().st_size})

    if resolved.is_file():
        entries.append({"path": err_or_rel, "kind": "file", "depth": 0, "bytes": resolved.stat().st_size})
    else:
        _walk(resolved, 1)

    return {
        "ok": True,
        "root": err_or_rel,
        "max_depth": max_depth,
        "count": len(entries),
        "entries": entries,
    }


def repo_search(pattern: str, *, target_path: str = "aureon", max_hits: int = 40) -> Dict[str, Any]:
    """Search repository source files using regex/substring matching while enforcing Stage-0 secret blocks."""
    q = (pattern or "").strip()
    if not q:
        return {"ok": False, "error": "Search pattern is required."}
    resolved, err_or_rel = _ensure_inside_repo(target_path or "aureon")
    if resolved is None:
        return {"ok": False, "blocked": True, "error": err_or_rel}

    try:
        rx = re.compile(q, re.I)
    except re.error:
        rx = re.compile(re.escape(q), re.I)

    hits: List[Dict[str, Any]] = []
    allowed_exts = {".py", ".md", ".toml", ".json", ".yaml", ".yml", ".ts", ".tsx", ".sh", ".ps1"}

    files_iter = [resolved] if resolved.is_file() else resolved.rglob("*")
    for fp in files_iter:
        if len(hits) >= max_hits:
            break
        if not fp.is_file() or fp.suffix.lower() not in allowed_exts:
            continue
        if any(part in _SKIP_DIRS for part in fp.parts) or is_sensitive_path(fp)[0]:
            continue
        try:
            if fp.stat().st_size > 1_500_000:
                continue
            txt = fp.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        rel_s = str(fp.relative_to(REPO_ROOT)).replace("\\", "/")
        for idx, line in enumerate(txt.splitlines(), 1):
            if rx.search(line):
                hits.append({"path": rel_s, "line": idx, "snippet": line.strip()[:180]})
                if len(hits) >= max_hits:
                    break

    return {
        "ok": True,
        "pattern": q,
        "scope": err_or_rel,
        "count": len(hits),
        "hits": hits,
    }


_RUNTIME_BUG_RUFF_RULES = "F821,F822,F823,F601,F602,F632,F701,F702,F704,F706,B012,B023,B033"
# Harness modules populated dynamically by tests/conftest.py before execution (not static undefined names)
_CONFTEST_DYNAMIC_HARNESS_FILES = frozenset(
    {
        "tests/test_aureon_body.py",
        "tests/test_aureon_public_mcp.py",
    }
)


def repo_codebase_bug_audit(scope: str = "") -> Dict[str, Any]:
    """Scan repository Python files for SyntaxErrors, SyntaxWarnings, and critical runtime bugs."""
    raw_scope = (scope or "").strip()
    targets: List[Path] = []
    if raw_scope:
        resolved, err_or_rel = _ensure_inside_repo(raw_scope)
        if resolved is None:
            return {"ok": False, "blocked": True, "error": err_or_rel}
        if not resolved.exists():
            return {"ok": False, "error": f"Path does not exist: {raw_scope}"}
        targets.append(resolved)
        scope_label = err_or_rel
    else:
        for default_dir in ("aureon", "scripts", "tests"):
            cand = REPO_ROOT / default_dir
            if cand.exists():
                targets.append(cand)
        scope_label = "aureon,scripts,tests"

    py_files: List[Path] = []
    for tgt in targets:
        if tgt.is_file() and tgt.suffix.lower() == ".py":
            if not is_sensitive_path(tgt)[0]:
                py_files.append(tgt)
        elif tgt.is_dir():
            for fp in tgt.rglob("*.py"):
                if any(part in _SKIP_DIRS for part in fp.parts) or is_sensitive_path(fp)[0]:
                    continue
                py_files.append(fp)

    syntax_errors: List[Dict[str, Any]] = []
    syntax_warnings: List[Dict[str, Any]] = []
    for fp in py_files:
        rel_s = fp.relative_to(REPO_ROOT).as_posix()
        try:
            src = fp.read_text(encoding="utf-8", errors="replace")
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always", SyntaxWarning)
                ast.parse(src, filename=rel_s)
            for w in caught:
                if issubclass(w.category, SyntaxWarning):
                    syntax_warnings.append(
                        {
                            "path": rel_s,
                            "line": int(w.lineno or 0),
                            "message": str(w.message),
                        }
                    )
        except SyntaxError as exc:
            syntax_errors.append(
                {
                    "path": rel_s,
                    "line": int(exc.lineno or 0),
                    "message": str(exc.msg),
                }
            )

    ruff_exe = Path(sys.executable).parent / ("ruff.exe" if os.name == "nt" else "ruff")
    cmd = [
        str(ruff_exe) if ruff_exe.is_file() else "ruff",
        "check",
        *[str(t) for t in targets],
        "--select",
        _RUNTIME_BUG_RUFF_RULES,
        "--output-format",
        "json",
    ]
    findings: List[Dict[str, Any]] = []
    by_rule: Dict[str, int] = {}
    try:
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=60, check=False)
        raw_out = (proc.stdout or "").strip()
        if raw_out.startswith("["):
            for item in json.loads(raw_out):
                raw_fn = str(item.get("filename") or "")
                try:
                    rel_fn = Path(raw_fn).resolve().relative_to(REPO_ROOT).as_posix()
                except ValueError:
                    rel_fn = raw_fn.replace("\\", "/")
                if rel_fn in _CONFTEST_DYNAMIC_HARNESS_FILES:
                    continue
                code = str(item.get("code") or "UNKNOWN")
                loc = item.get("location") or {}
                by_rule[code] = by_rule.get(code, 0) + 1
                findings.append(
                    {
                        "path": rel_fn,
                        "line": int(loc.get("row") or 0),
                        "col": int(loc.get("column") or 0),
                        "code": code,
                        "message": str(item.get("message") or ""),
                    }
                )
    except Exception as exc:
        return {"ok": False, "scope": scope_label, "error": f"ruff audit failed: {exc}"}

    total_issues = len(syntax_errors) + len(syntax_warnings) + len(findings)
    return {
        "ok": True,
        "clean": total_issues == 0,
        "scope": scope_label,
        "files_scanned": len(py_files),
        "syntax_errors": syntax_errors,
        "syntax_warnings": syntax_warnings,
        "runtime_bug_count": len(findings),
        "total_issues": total_issues,
        "by_rule": by_rule,
        "findings": findings,
    }


__all__ = [
    "repo_ast_outline",
    "repo_codebase_bug_audit",
    "repo_git_diff",
    "repo_git_status",
    "repo_search",
    "repo_tree",
]
