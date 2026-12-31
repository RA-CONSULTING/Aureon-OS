#!/usr/bin/env python3
"""Aureon Deep System-Wide Coding Audit & Autonomous Debug Engine (`aureon/cli/deep_system_auditor.py`).

Performs a 5-stage engineering audit across the entire Aureon-OS codebase (`3,054+` files):
  Stage 1: Full AST SyntaxError & SyntaxWarning sweep across `aureon/`, `scripts/`, `tests/`.
  Stage 2: Deep Runtime, Shadowing & Security Ruff bug audit (`F821/F822/F823/F601/F602/F632/
           F701/F702/F704/F706/F811`, `B006/B008/B012/B015/B018/B020/B023/B026/B031/B032/B033`,
           `E711/E712/E721`, `PLE*`, `S307` eval) with severity classification & OS Health Score.
  Stage 3: Live Core Subsystem Import & Integrity Matrix across CLI, Intelligence, P2P, Core,
           Plumber, and Queen subsystems.
  Stage 4: 28-Toolchain Local Native Compiler & 73-Language Polyglot Atlas Readiness Audit.
  Stage 5: Deterministic SHA-256 Audit Receipt persisted to `state/system_audit_receipt.json`
           for live CLI (`/audit`, `/dashboard`) and Advanced Sovereign Studio Web UI display.

Also provides safe, Stage-0-guarded auto-remediation (`auto_fix_safe_findings`) for mechanical
shadowed-import / lint issues with automatic before/after diff telemetry.

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import ast
import hashlib
import importlib
import json
import os
import subprocess
import sys
import time
import warnings
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List

from aureon.cli.context_loader import REPO_ROOT, is_sensitive_path, resolve_user_path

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

DEEP_AUDIT_RUFF_RULES = (
    "F821,F822,F823,F601,F602,F632,F701,F702,F704,F706,F811,"
    "B006,B008,B012,B015,B018,B020,B023,B026,B031,B032,B033,"
    "E711,E712,E721,PLE,S307"
)

_CRITICAL_RULES = frozenset({"SYNTAX", "F821", "F822", "F823", "F701", "F702", "F704", "F706", "S307"})
_HIGH_RULES = frozenset({"F601", "F602", "F632", "F811", "B012", "B023", "B033", "PLE0605", "PLE0100", "PLE0101"})

_CONFTEST_DYNAMIC_HARNESS_FILES = frozenset(
    {
        "tests/test_aureon_body.py",
        "tests/test_aureon_public_mcp.py",
    }
)

CORE_SUBSYSTEM_MODULES: List[str] = [
    "aureon.cli.repo_ops",
    "aureon.cli.deep_system_auditor",
    "aureon.cli.studio_web_ui",
    "aureon.cli.terminal_ui",
    "aureon.cli.self_governance",
    "aureon.cli.skill_engine",
    "aureon.cli.unified_toolbox",
    "aureon.cli.borg_replicator",
    "aureon.cli.production_selftest",
    "aureon.intelligence.flagship_aureon_llm",
    "aureon.intelligence.autonomous_cli_dispatcher",
    "aureon.intelligence.interactive_build_interviewer",
    "aureon.intelligence.enterprise_suite_builder",
    "aureon.intelligence.enterprise_pro_extensions",
    "aureon.intelligence.market_competitor_scanner",
    "aureon.intelligence.polyglot_language_learner",
    "aureon.intelligence.universal_language_atlas",
    "aureon.intelligence.fullstack_schematic",
    "aureon.intelligence.swarm_system_builder",
    "aureon.intelligence.procedural_scale_pipeline",
    "aureon.intelligence.build_scale_telemetry",
    "aureon.intelligence.hnc_feedback_loop",
    "aureon.intelligence.dynamic_lexicon_encyclopedia",
    "aureon.p2p.spore_protocol",
    "aureon.p2p.mycelial_spore_node",
    "aureon.p2p.sporebook_network",
    "aureon.p2p.sporebook_observer_web",
    "aureon.core.aureon_thought_bus",
    "aureon.plumber",
    "aureon.queen.meaning_resolver",
]

AUDIT_RECEIPT_PATH = REPO_ROOT / "state" / "system_audit_receipt.json"


def _classify_severity(code: str) -> str:
    c = (code or "").upper()
    if c in _CRITICAL_RULES or c.startswith("PLE"):
        return "CRITICAL" if c in _CRITICAL_RULES else "HIGH"
    if c in _HIGH_RULES:
        return "HIGH"
    return "MEDIUM"


def _ruff_executable() -> str:
    cand = Path(sys.executable).parent / ("ruff.exe" if os.name == "nt" else "ruff")
    return str(cand) if cand.is_file() else "ruff"


def _resolve_audit_targets(scope: str = "") -> tuple[List[Path], str, str | None]:
    raw_scope = (scope or "").strip()
    if raw_scope:
        resolved = resolve_user_path(raw_scope)
        try:
            rel = resolved.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            return [], raw_scope, f"Refusing audit scope outside repository root: {raw_scope}"
        sens, reason = is_sensitive_path(resolved)
        if sens:
            return [], raw_scope, f"Stage-0 guard blocked sensitive path ({reason}): {raw_scope}"
        if not resolved.exists():
            return [], raw_scope, f"Path does not exist: {raw_scope}"
        return [resolved], (rel if rel != "." else "."), None

    targets: List[Path] = []
    for default_dir in ("aureon", "scripts", "tests"):
        cand = REPO_ROOT / default_dir
        if cand.exists():
            targets.append(cand)
    return targets, "aureon,scripts,tests", None


def check_core_subsystem_imports() -> Dict[str, Any]:
    """Verify every core Aureon-OS subsystem imports cleanly without unhandled exceptions."""
    t0 = time.perf_counter()
    passed = 0
    results: List[Dict[str, Any]] = []
    for mod in CORE_SUBSYSTEM_MODULES:
        m0 = time.perf_counter()
        try:
            importlib.import_module(mod)
            passed += 1
            results.append({"module": mod, "ok": True, "elapsed_ms": int((time.perf_counter() - m0) * 1000)})
        except Exception as exc:
            results.append(
                {
                    "module": mod,
                    "ok": False,
                    "error": f"{type(exc).__name__}: {exc}",
                    "elapsed_ms": int((time.perf_counter() - m0) * 1000),
                }
            )
    return {
        "ok": passed == len(CORE_SUBSYSTEM_MODULES),
        "passed": passed,
        "total": len(CORE_SUBSYSTEM_MODULES),
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "modules": results,
    }


def run_deep_system_audit(
    scope: str = "",
    *,
    check_imports: bool = True,
    check_compilers: bool = True,
    save_receipt: bool = True,
) -> Dict[str, Any]:
    """Execute Aureon's 5-stage System-Wide Deep Coding Audit & Debug Diagnostic."""
    t0 = time.perf_counter()
    targets, scope_label, err = _resolve_audit_targets(scope)
    if err:
        return {"ok": False, "error": err, "scope": scope_label}

    # Stage 1: Full AST syntax + SyntaxWarning sweep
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
    total_loc = 0
    for fp in py_files:
        rel_s = fp.relative_to(REPO_ROOT).as_posix()
        try:
            src = fp.read_text(encoding="utf-8", errors="replace")
            total_loc += src.count("\n") + (1 if src else 0)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always", SyntaxWarning)
                ast.parse(src, filename=rel_s)
            for w in caught:
                if issubclass(w.category, SyntaxWarning):
                    syntax_warnings.append(
                        {"path": rel_s, "line": int(w.lineno or 0), "code": "SyntaxWarning", "severity": "MEDIUM", "message": str(w.message)}
                    )
        except SyntaxError as exc:
            syntax_errors.append(
                {"path": rel_s, "line": int(exc.lineno or 0), "code": "SYNTAX", "severity": "CRITICAL", "message": str(exc.msg)}
            )

    # Stage 2: Deep Ruff Runtime, Shadowing & Security Audit
    cmd = [
        _ruff_executable(),
        "check",
        *[str(t) for t in targets],
        "--select",
        DEEP_AUDIT_RUFF_RULES,
        "--output-format",
        "json",
    ]
    findings: List[Dict[str, Any]] = []
    by_rule: Dict[str, int] = {}
    by_severity: Dict[str, int] = {"CRITICAL": len(syntax_errors), "HIGH": 0, "MEDIUM": len(syntax_warnings)}
    try:
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=90, check=False)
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
                sev = _classify_severity(code)
                loc = item.get("location") or {}
                by_rule[code] = by_rule.get(code, 0) + 1
                by_severity[sev] = by_severity.get(sev, 0) + 1
                findings.append(
                    {
                        "path": rel_fn,
                        "line": int(loc.get("row") or 0),
                        "col": int(loc.get("column") or 0),
                        "code": code,
                        "severity": sev,
                        "message": str(item.get("message") or ""),
                        "fixable": bool(item.get("fix")),
                    }
                )
    except Exception as exc:
        return {"ok": False, "scope": scope_label, "error": f"deep ruff scan failed: {exc}"}

    # Stage 3: Live Core Subsystem Import Matrix
    subsystem_imports = check_core_subsystem_imports() if check_imports else {"ok": True, "passed": 0, "total": 0, "modules": []}

    # Stage 4: 28-Toolchain Native Compiler & Atlas Readiness Probe
    compilers_summary: Dict[str, Any] = {"installed_count": 0, "total_probed": 0, "ready": []}
    if check_compilers:
        try:
            from aureon.intelligence.fullstack_schematic import probe_local_toolchains
            from aureon.intelligence.polyglot_language_learner import format_universal_language_atlas_report

            tc = probe_local_toolchains()
            ready = sorted(k for k, v in tc.items() if v.get("installed"))
            atlas = format_universal_language_atlas_report()
            compilers_summary = {
                "installed_count": len(ready),
                "total_probed": len(tc),
                "ready": ready,
                "atlas_languages_total": int(atlas.get("total_atlas_languages") or 73),
                "atlas_compilers_ready": len(atlas.get("local_compilers_ready") or []),
            }
        except Exception as exc:
            compilers_summary["error"] = str(exc)

    total_issues = len(syntax_errors) + len(syntax_warnings) + len(findings)
    import_failures = max(0, int(subsystem_imports.get("total") or 0) - int(subsystem_imports.get("passed") or 0))
    penalty = (
        by_severity["CRITICAL"] * 20
        + by_severity["HIGH"] * 4
        + by_severity["MEDIUM"] * 1
        + import_failures * 15
    )
    health_score = max(0, min(100, 100 - penalty))

    report: Dict[str, Any] = {
        "schema": "aureon.deep_system_audit.v1",
        "ok": True,
        "clean": total_issues == 0 and import_failures == 0,
        "audited_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": scope_label,
        "files_scanned": len(py_files),
        "total_loc": total_loc,
        "health_score": health_score,
        "total_issues": total_issues,
        "by_severity": by_severity,
        "by_rule": by_rule,
        "syntax_errors": syntax_errors,
        "syntax_warnings": syntax_warnings,
        "findings": findings,
        "subsystem_imports": subsystem_imports,
        "compilers": compilers_summary,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "orders": 0,
        "observation_only": True,
    }
    digest = hashlib.sha256(
        json.dumps(
            {
                "scope": scope_label,
                "files_scanned": len(py_files),
                "total_issues": total_issues,
                "by_rule": by_rule,
                "imports_ok": subsystem_imports.get("ok"),
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    report["receipt_sha256"] = digest

    if save_receipt and not scope:
        try:
            AUDIT_RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
            AUDIT_RECEIPT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    return report


def auto_fix_safe_findings(scope: str = "") -> Dict[str, Any]:
    """Run safe mechanical Ruff auto-fixes for deep audit rules and return before/after delta."""
    before = run_deep_system_audit(scope, check_imports=False, check_compilers=False, save_receipt=False)
    if not before.get("ok"):
        return before
    targets, scope_label, err = _resolve_audit_targets(scope)
    if err:
        return {"ok": False, "error": err}
    cmd = [_ruff_executable(), "check", *[str(t) for t in targets], "--select", DEEP_AUDIT_RUFF_RULES, "--fix"]
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=90, check=False)
    after = run_deep_system_audit(scope, check_imports=True, check_compilers=True, save_receipt=(not scope))
    return {
        "ok": True,
        "scope": scope_label,
        "before_issues": before.get("total_issues", 0),
        "after_issues": after.get("total_issues", 0),
        "fixed_count": max(0, int(before.get("total_issues", 0)) - int(after.get("total_issues", 0))),
        "ruff_exit_code": proc.returncode,
        "after_audit": after,
    }


def read_latest_audit_receipt() -> Dict[str, Any] | None:
    if not AUDIT_RECEIPT_PATH.is_file():
        return None
    try:
        data = json.loads(AUDIT_RECEIPT_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


__all__ = [
    "AUDIT_RECEIPT_PATH",
    "CORE_SUBSYSTEM_MODULES",
    "DEEP_AUDIT_RUFF_RULES",
    "auto_fix_safe_findings",
    "check_core_subsystem_imports",
    "read_latest_audit_receipt",
    "run_deep_system_audit",
]
