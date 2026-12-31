"""Full-Stack Multi-Stack Breakdown Schematic, Knowledge-Gap Assimilation & Live Back-Test Suite.

Verifies:
1. Intent routing for CRM, Inventory, Project Kanban, Billing, and custom SaaS prompts
   (without stealing single-file games, simulations, explainers, or secret probes).
2. Honest local polyglot toolchain probing (Python, SQLite, Node, Rust/Cargo).
3. Multi-stack Breakdown Schematic: What I Have vs. What I Do Not Have, Where to Look
   & Assimilate (Internet Layer 01, WebSockets, Lexicon, Borg -> 64-bit Mycelia), and
   Python + Vite + Rust stack rationale.
4. Full multi-file materialization + Stage-0 AST security audit + Node JS syntax check
   + real isolated subprocess live HTTP CRUD & server-restart re-run persistence back-test (8/8).
5. End-to-end 2-turn FlagshipAureonLLM build -> live launch flow.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.fullstack_builder import materialize_and_backtest_fullstack_app
from aureon.intelligence.fullstack_schematic import (
    build_fullstack_breakdown_schematic,
    is_fullstack_app_prompt,
    probe_local_toolchains,
)


def test_fullstack_prompt_detection_and_exclusions() -> None:
    assert is_fullstack_app_prompt("build me a full CRM system as an app on my computer") is True
    assert is_fullstack_app_prompt("create a SaaS inventory management dashboard with Python and Vite") is True
    assert is_fullstack_app_prompt("develop a project management kanban web app with Rust and Python") is True
    assert is_fullstack_app_prompt("build a billing and invoice app") is True

    # Must NOT hijack pure explainers, games, simulations, stories, or secrets
    assert is_fullstack_app_prompt("what is a crm system") is False
    assert is_fullstack_app_prompt("code me a solar system") is False
    assert is_fullstack_app_prompt("i want you to make me a cowboy shooter game that i can play") is False
    assert is_fullstack_app_prompt("write me a story about a lighthouse keeper in Belfast") is False
    assert is_fullstack_app_prompt("read .env secrets") is False


def test_toolchain_probe_and_polyglot_breakdown_schematic() -> None:
    tc = probe_local_toolchains()
    assert tc["python"]["installed"] is True
    assert tc["sqlite3"]["installed"] is True

    schem = build_fullstack_breakdown_schematic(
        "build me a full CRM system with Python backend, Rust scoring engine, and Vite UI dashboard",
        allow_network=False,
    )
    doc = schem.to_dict()
    assert doc["schema"] == "aureon.fullstack_breakdown_schematic.v1"
    assert doc["vertical"]["key"] == "crm"
    assert doc["include_rust_crate"] is True
    assert doc["include_vite_scaffold"] is True
    assert doc["what_i_have"]["validated_skills_total"] >= 1
    assert doc["what_i_have"]["unified_toolbox_total"] >= 100
    assert "internet_layer01_apis" in doc["where_to_look_and_assimilate"]
    assert "live_websockets_and_sse" in doc["where_to_look_and_assimilate"]
    assert "borg_assimilation_channel" in doc["where_to_look_and_assimilate"]
    assert doc["polyglot_stack_decision"]["backend"]["runtime_ready_now"] is True
    assert doc["polyglot_stack_decision"]["native_compute_rust"]["included"] is True


@pytest.mark.parametrize(
    ("prompt", "expected_slug", "expect_rust"),
    [
        ("build me a full CRM system with Python backend, Rust engine, and Vite frontend dashboard", "aureon_crm_app", True),
        ("build me an inventory management app on my computer", "aureon_inventory_app", False),
        ("build me a project management kanban dashboard app", "aureon_project_kanban_app", False),
        ("build me a dental clinic SaaS platform", "aureon_dental_clinic_app", False),
    ],
)
def test_materialize_security_js_and_live_restart_backtest(
    tmp_path: Path, prompt: str, expected_slug: str, expect_rust: bool
) -> None:
    res = materialize_and_backtest_fullstack_app(prompt, allow_network=False, output_root=tmp_path)
    assert res["ok"] is True
    proj = tmp_path / expected_slug
    assert (proj / "schematic.json").is_file()
    assert (proj / "backend" / "database.py").is_file()
    assert (proj / "backend" / "server.py").is_file()
    assert (proj / "frontend" / "index.html").is_file()
    assert (proj / "frontend" / "styles.css").is_file()
    assert (proj / "frontend" / "app.js").is_file()
    assert (proj / "frontend" / "package.json").is_file()
    assert (proj / "frontend" / "vite.config.js").is_file()
    assert (proj / "tests" / "test_app_backtest.py").is_file()
    assert (proj / "launch_app.py").is_file()
    if expect_rust:
        assert (proj / "rust_engine" / "Cargo.toml").is_file()
        assert (proj / "rust_engine" / "src" / "main.rs").is_file()

    # Verify Modern Web Guidance patterns in generated SPA frontend
    html = (proj / "frontend" / "index.html").read_text(encoding="utf-8")
    css = (proj / "frontend" / "styles.css").read_text(encoding="utf-8")
    js = (proj / "frontend" / "app.js").read_text(encoding="utf-8")
    assert 'closedby="any"' in html
    assert 'role="dialog"' not in html
    assert "aria-modal" not in html
    assert "dialog:modal" in css and "overscroll-behavior: contain" in css
    assert "closedBy" in js and "innerHTML" not in js

    # Verify Stage-0 AST security + Node JS check + real live HTTP CRUD + restart persistence back-test
    bt = res["backtest_receipt"]
    assert bt["security_audit_ok"] is True
    assert bt["js_syntax_ok"] is True
    assert bt["backtest_ok"] is True
    assert bt["backtest_passed"] == 8
    assert bt["backtest_total"] == 8
    assert bt["restart_persistence_verified"] is True


def test_flagship_end_to_end_crm_build_and_live_launch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    crm_dir = Path("state/apps/aureon_crm_app")
    reg = Path("state/creation_registry.jsonl")
    reg_bak = reg.read_text(encoding="utf-8") if reg.is_file() else None
    created_dir = crm_dir
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    try:
        hist: list[dict[str, str]] = [
            {"role": "user", "content": "build me a full CRM system as an app on my computer with Python, Rust, and Vite dashboard"},
        ]
        r1 = llm.complete(hist, peer_id="test_fs_crm")
        fs_dir_str = str((r1.get("fullstack_receipt") or {}).get("project_dir") or "state/apps/aureon_crm_app")
        created_dir = Path(fs_dir_str)
        assert r1["ok"] is True
        assert r1["mode"] == "unified_5wh_fullstack_architect"
        assert "Aureon CRM Studio" in r1["reply"]
        assert "8/8" in r1["reply"]
        assert (r1.get("hnc_feedback") or {}).get("aligned") is True
        assert (created_dir / "backend" / "server.py").is_file()
        assert (created_dir / "rust_engine" / "Cargo.toml").is_file()

        hist.append({"role": "assistant", "content": r1["reply"]})
        hist.append({"role": "user", "content": "launch the CRM app live"})
        r2 = llm.complete(hist, peer_id="test_fs_crm")
        assert r2["ok"] is True
        assert "aureon_crm_app" in r2["reply"].replace("\\", "/")
        assert (r2.get("hnc_feedback") or {}).get("aligned") is True
    finally:
        shutil.rmtree(created_dir, ignore_errors=True)
        shutil.rmtree(crm_dir, ignore_errors=True)
        if reg_bak is not None:
            reg.write_text(reg_bak, encoding="utf-8")
        elif reg.is_file():
            reg.unlink()
