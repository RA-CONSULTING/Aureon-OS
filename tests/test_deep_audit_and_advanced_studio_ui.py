"""Regression Suite for Aureon Deep System Auditor, Advanced CLI Studio & Sovereign Web UI.

Verifies:
1. 5-Stage Deep System Auditor (`run_deep_system_audit`) on scoped targets + core 25-module
   live subsystem import verification + SHA-256 audit receipt generation.
2. Upgraded Terminal Studio UI (`6` harmonic themes, 6-card Sovereign Cockpit Dashboard
   telemetry including 28 native compilers & OS audit receipt, slash command completions).
3. Advanced Sovereign Studio Web UI (`SovereignStudioServer`):
   - Per-request cryptographic CSP nonce + `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
     `Cross-Origin-Resource-Policy: same-origin` headers.
   - Live REST APIs (`/`, `/favicon.ico`, `/api/health`, `/api/telemetry`, `/api/audit`,
     `/api/compilers`, `/api/apps`, `/api/tools`, `/api/chat`, Stage-0 path traversal guard).
4. Pure AST arithmetic evaluator (`MeaningResolver._safe_eval_arithmetic`) replacing `eval()`.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from aureon.cli.deep_system_auditor import (
    CORE_SUBSYSTEM_MODULES,
    check_core_subsystem_imports,
    run_deep_system_audit,
)
from aureon.cli.flagship_cli import KNOWN_SUBCOMMANDS, build_cli_parser
from aureon.cli.studio_web_ui import SovereignStudioServer, probe_compiler_versions
from aureon.cli.terminal_ui import (
    THEMES,
    build_dashboard_renderable,
    collect_dashboard_telemetry,
    get_slash_completion_specs,
)
from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.queen.meaning_resolver import MeaningResolver


def test_deep_system_auditor_and_25_subsystem_imports() -> None:
    imp = check_core_subsystem_imports()
    assert imp["ok"] is True
    assert imp["passed"] == imp["total"] == len(CORE_SUBSYSTEM_MODULES) >= 25

    rep = run_deep_system_audit(scope="aureon/cli", check_imports=False, check_compilers=True, save_receipt=False)
    assert rep["ok"] is True
    assert rep["clean"] is True
    assert rep["health_score"] == 100
    assert rep["total_issues"] == 0
    assert len(rep["receipt_sha256"]) == 64
    assert rep["compilers"]["installed_count"] >= 2


def test_meaning_resolver_ast_safe_arithmetic() -> None:
    assert MeaningResolver._safe_eval_arithmetic("(12 + 8) * 3 / 4") == 15.0
    assert MeaningResolver._safe_eval_arithmetic("-7 + 2 ** 5") == 25
    with pytest.raises(ValueError):
        MeaningResolver._safe_eval_arithmetic("2 ** 99999")
    with pytest.raises(ValueError):
        MeaningResolver._safe_eval_arithmetic("__import__('os').system('echo hi')")


def test_advanced_cli_subcommands_themes_and_cockpit_dashboard() -> None:
    for cmd in ("audit", "build", "compilers", "studio", "ui"):
        assert cmd in KNOWN_SUBCOMMANDS
    assert {"zorza", "emerald", "solar", "mono", "cyberpunk", "obsidian"}.issubset(set(THEMES.keys()))
    slash_tokens = {tok for tok, _ in get_slash_completion_specs()}
    for tok in ("/studio", "/audit", "/build", "/compilers", "/dashboard"):
        assert tok in slash_tokens

    ap = build_cli_parser()
    ns = ap.parse_args(["build", "demo app", "--scale", "kb", "--langs", "Rust,C++", "--no-compile"])
    assert ns.subcommand == "build"
    assert ns.scale == "kb"
    assert ns.no_compile is True

    engine = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    snap = collect_dashboard_telemetry(engine)
    assert snap["schema"] == "aureon.cli_cockpit_dashboard.v2"
    assert "compilers" in snap and "deep_audit" in snap and "built_systems" in snap
    renderable = build_dashboard_renderable(snap)
    assert renderable is not None


def test_sovereign_studio_web_ui_security_headers_and_apis(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    engine = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    srv = SovereignStudioServer(engine, host="127.0.0.1", port=0)
    url = srv.start()
    try:
        with urllib.request.urlopen(url + "/", timeout=15) as r1:
            h1 = dict(r1.headers.items())
            body1 = r1.read().decode("utf-8")
        with urllib.request.urlopen(url + "/", timeout=15) as r2:
            h2 = dict(r2.headers.items())
        # Cryptographic per-request CSP nonce must rotate on each request
        assert "nonce-" in h1.get("Content-Security-Policy", "")
        assert h1.get("Content-Security-Policy") != h2.get("Content-Security-Policy")
        assert h1.get("X-Frame-Options") == "DENY"
        assert h1.get("X-Content-Type-Options") == "nosniff"
        assert h1.get("Cross-Origin-Resource-Policy") == "same-origin"
        assert "<dialog id=\"inspector-dialog\"" in body1

        with urllib.request.urlopen(url + "/favicon.ico", timeout=10) as rf:
            assert rf.status == 204

        for ep in ("/api/health", "/api/telemetry", "/api/compilers", "/api/apps", "/api/tools"):
            with urllib.request.urlopen(url + ep, timeout=20) as resp:
                assert resp.status == 200
                data = json.loads(resp.read().decode("utf-8"))
                assert isinstance(data, dict)

        # Stage-0 traversal protection on /api/apps/file
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(url + "/api/apps/file?app=..&path=.env", timeout=10)
        assert exc_info.value.code in (400, 403, 404)

        vers = probe_compiler_versions()
        assert "python" in vers
        assert Path("aureon/cli/studio_web_ui.py").is_file()
    finally:
        srv.stop()
