"""End-to-End Test Suite for Universal Build-Scale Telemetry, Swarm Puzzle Assembly & Website Builder.

Verifies:
1. Exact on-disk Code Scale Counting, Code Types breakdown, 6-Layer Architecture Stack (L1->L6),
   structural AST/static symbol extraction, and Cross-Layer Puzzle Seam Integrity across:
     - Games (`compositional_game_compiler` + `staged_architecture_studio`)
     - Full-Stack SaaS Apps (`fullstack_builder`)
     - Multi-Layer Interactive Websites (`website_swarm_builder`)
2. 6 Specialist Swarm Builder Drones executing across 3 staged parallel waves and snapping every
   HTML asset, ES module import/export, and Frontend<->Backend REST API seam cleanly together.
3. Modern Web Guidance compliance in generated websites (`color-scheme: light dark`, `light-dark()`,
   `<dialog closedby="any">`, Safari fallback, `overscroll-behavior: contain`, `<search>`, `:user-invalid`,
   zero `innerHTML` XSS).
4. Anti-Clone edition diversification across repeated website requests (`is_carbon_copy=False`).
5. End-to-end 3-turn `FlagshipAureonLLM` flow:
     Turn 1: Build multi-layer startup website
     Turn 2: Inspect live build scale, LOC count, code types & complex layer stack
     Turn 3: Open website live in a new window
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.swarm_system_builder import (
    is_build_scale_inspection_prompt,
    orchestrate_swarm_system_build,
)
from aureon.intelligence.website_swarm_builder import (
    build_swarm_website,
    detect_website_archetype,
    is_website_prompt,
)


def test_website_prompt_detection_archetypes_and_scale_inspect() -> None:
    assert is_website_prompt("build me a startup website for Aureon AI") is True
    assert is_website_prompt("create an ecommerce storefront website for Belfast streetwear") is True
    assert is_website_prompt("build a photography portfolio website") is True
    assert is_website_prompt("make a restaurant booking website") is True

    # Must not hijack explainers, games, secrets, or stories
    assert is_website_prompt("what is a website") is False
    assert is_website_prompt("build me a cowboy shooter game") is False
    assert is_website_prompt("read .env secrets") is False

    assert detect_website_archetype("build an ecommerce storefront for Northline")["key"] == "ecommerce"
    assert detect_website_archetype("build a photographer portfolio website for Lagan")["key"] == "portfolio"
    assert detect_website_archetype("build a restaurant website for Harbour Kitchen")["key"] == "hospitality"
    assert detect_website_archetype("build a startup website for Aureon AI")["key"] == "startup_saas"

    assert is_build_scale_inspection_prompt("how big is the game and count the lines of code") is True
    assert is_build_scale_inspection_prompt("show me the complex layers stack") is True
    assert is_build_scale_inspection_prompt("build me a big space shooter game") is False


def test_swarm_website_builder_multi_archetype_scale_seams_and_editions(tmp_path: Path) -> None:
    # 1. Ecommerce Storefront Website (Edition v1)
    w1 = build_swarm_website("build me an ecommerce storefront website for Belfast Streetwear", output_root=tmp_path)
    assert w1["ok"] is True
    assert w1["archetype"] == "ecommerce"
    assert w1["swarm_assembly"]["drones_count"] >= 6
    assert all(d["status"] == "PASS" for d in w1["swarm_assembly"]["drones"])

    st1 = w1["scale_telemetry"]
    assert st1["totals"]["files_count"] >= 12
    assert st1["totals"]["total_lines"] >= 900
    assert st1["code_types_count"] >= 5
    assert st1["active_layers_count"] >= 6
    assert st1["puzzle_seams"]["ok"] is True
    assert st1["puzzle_seams"]["broken_seams"] == []
    assert st1["puzzle_seams"]["html_refs_count"] >= 2
    assert st1["puzzle_seams"]["js_imports_count"] >= 5
    assert st1["puzzle_seams"]["api_bindings_count"] >= 4
    assert w1["backtest_receipt"]["backtest_passed"] == 8
    assert w1["backtest_receipt"]["restart_persistence_verified"] is True

    proj1 = tmp_path / w1["slug"]
    assert (proj1 / "scale_manifest.json").is_file()
    manifest_disk = json.loads((proj1 / "scale_manifest.json").read_text(encoding="utf-8"))
    assert manifest_disk["scale_telemetry"]["totals"]["total_lines"] == st1["totals"]["total_lines"]

    # Modern Web Guidance assertions
    html1 = (proj1 / "frontend" / "index.html").read_text(encoding="utf-8")
    css1 = (proj1 / "frontend" / "styles.css").read_text(encoding="utf-8")
    js_all = "\n".join(p.read_text(encoding="utf-8") for p in (proj1 / "frontend" / "js").glob("*.js"))
    assert '<meta name="color-scheme" content="light dark">' in html1
    assert 'closedby="any"' in html1
    assert "<search>" in html1
    assert "color-scheme: light dark" in css1
    assert "light-dark(" in css1
    assert "dialog:modal" in css1 and "overscroll-behavior: contain" in css1
    assert ":user-invalid" in css1
    assert "closedBy" in js_all
    assert "innerHTML" not in js_all

    # 2. Creative Portfolio Website
    w_port = build_swarm_website("build me a portfolio website for Ulster Lens Studio", output_root=tmp_path)
    assert w_port["ok"] is True
    assert w_port["archetype"] == "portfolio"
    assert w_port["novelty_audit"]["is_carbon_copy"] is False
    assert w_port["scale_telemetry"]["puzzle_seams"]["ok"] is True

    # 3. Repeated Ecommerce Website -> Edition v2 (unique interactive comparison matrix, zero carbon copy!)
    w2 = build_swarm_website("build me an ecommerce storefront website for Belfast Streetwear", output_root=tmp_path)
    assert w2["ok"] is True
    assert w2["edition"] == 2
    assert w2["slug"] != w1["slug"]
    assert w2["novelty_audit"]["is_carbon_copy"] is False
    assert w2["scale_telemetry"]["puzzle_seams"]["ok"] is True


def test_universal_swarm_orchestrator_scale_telemetry_across_game_saas_and_website(tmp_path: Path) -> None:
    g = orchestrate_swarm_system_build(
        "build me a deep sea submarine horror game with sonar ping, oxygen pressure and a giant kraken boss",
        output_root=tmp_path,
    )
    assert g["ok"] is True
    assert g["scale_telemetry"]["totals"]["files_count"] >= 10
    assert g["scale_telemetry"]["totals"]["total_lines"] >= 600
    assert g["scale_telemetry"]["active_layers_count"] >= 5
    assert g["scale_telemetry"]["puzzle_seams"]["ok"] is True
    assert "Build Scale, Code Types & Complex Layer Stack" in g["reply"]
    assert "Puzzle Seam Integrity" in g["reply"]
    assert (tmp_path / g["slug"] / "scale_manifest.json").is_file()

    s = orchestrate_swarm_system_build(
        "build me a full CRM system with Python backend, Rust scoring engine, and Vite dashboard",
        allow_network=False,
        output_root=tmp_path,
    )
    assert s["ok"] is True
    assert s["scale_telemetry"]["totals"]["files_count"] >= 10
    assert s["scale_telemetry"]["code_types_count"] >= 5
    assert s["scale_telemetry"]["active_layers_count"] >= 5
    assert s["scale_telemetry"]["puzzle_seams"]["ok"] is True
    assert "Build Scale, Code Types & Complex Layer Stack" in s["reply"]
    assert (tmp_path / s["slug"] / "scale_manifest.json").is_file()

    w = orchestrate_swarm_system_build(
        "build me a restaurant booking website for Harbour Kitchen",
        output_root=tmp_path,
    )
    assert w["ok"] is True
    assert w["scale_telemetry"]["active_layers_count"] >= 6
    assert w["scale_telemetry"]["puzzle_seams"]["ok"] is True
    assert "Swarm Puzzle Assembly" in w["reply"]


def test_flagship_end_to_end_website_build_scale_inspect_and_live_launch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    reg = Path("state/creation_registry.jsonl")
    reg_bak = reg.read_text(encoding="utf-8") if reg.is_file() else None
    created: Path | None = None
    apps_base = Path("state/apps").resolve()
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    try:
        hist: list[dict[str, str]] = [
            {"role": "user", "content": "build me a startup website for Aureon AI"},
        ]
        r1 = llm.complete(hist, peer_id="test_swarm_website_e2e")
        assert r1["ok"] is True
        assert r1["mode"] == "unified_5wh_swarm_website_builder"
        assert (r1.get("hnc_feedback") or {}).get("aligned") is True
        assert (r1.get("scale_telemetry") or {}).get("active_layers_count", 0) >= 6
        assert (r1.get("swarm_assembly") or {}).get("drones_count", 0) >= 6
        c_str = str((r1.get("website_receipt") or {}).get("project_dir") or "").strip()
        created = Path(c_str).resolve() if c_str else None
        assert created is not None and created.is_dir()
        assert created.name.startswith("aureon_ai_website")
        assert (created / "scale_manifest.json").is_file()
        hist.append({"role": "assistant", "content": r1["reply"]})

        # Turn 2: Ask Aureon to inspect live scale, code count & complex layer stack
        hist.append({"role": "user", "content": "how big is the system and count the lines of code and complex layers"})
        r2 = llm.complete(hist, peer_id="test_swarm_website_e2e")
        assert r2["ok"] is True
        assert r2["mode"] == "live_build_scale_telemetry"
        assert "Build Scale, Code Types & Complex Layer Stack" in r2["reply"]
        assert "L1" in r2["reply"] and "L6" in r2["reply"]
        hist.append({"role": "assistant", "content": r2["reply"]})

        # Turn 3: Open website live in a new window
        hist.append({"role": "user", "content": "open it in a new window"})
        r3 = llm.complete(hist, peer_id="test_swarm_website_e2e")
        assert r3["ok"] is True
        assert created.name in r3["reply"].replace("\\", "/")
    finally:
        if created is not None and created != apps_base and str(created).startswith(str(apps_base)):
            shutil.rmtree(created, ignore_errors=True)
        if reg_bak is not None:
            reg.write_text(reg_bak, encoding="utf-8")
        elif reg.is_file():
            reg.unlink()
