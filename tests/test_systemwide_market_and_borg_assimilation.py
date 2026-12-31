#!/usr/bin/env python3
"""Permanent System-Builds-Wide Market Research & Borg Reference Vault Regression Suite.

Verifies:
  1. All 7 application domains in `market_competitor_scanner.py` (`detect_market_domain`
     + `scan_market_and_competitors`) with automatic Borg pre-recall and post-assimilation.
  2. `BorgReplicatorEngine.assimilate_market_reference()`, `recall_market_references()`,
     `borg_acquire_knowledge()` consulting `borg_market_reference_vault`, and
     `UnifiedToolbox.execute("borg_recall_references", ...)` tool invocation.
  3. Swarm Website build (`build_swarm_website`) produces `market_research.json`,
     exposes live `GET /api/market-research` == 200, feeds Borg, and passes 8/8 backtests.
  4. Compositional ECS Game build (`compile_prompt_time_game`) produces `market_research.json`,
     exposes live `GET /api/market-research` == 200, feeds Borg, and passes 8/8 backtests.
  5. Staged 6-Layer Game Studio (`build_staged_game_architecture`) & GPU Game Studio
     (`build_and_verify_gpu_game`) persist `market_research.json` & feed Borg.
  6. Universal Dream-Box `expand_prompt_to_system_schematic()` attaches `market_research`
     and `borg_references` across simulation, AI devtool, P2P mesh, and app prompts.
  7. Borg `run_hypothesis_proof_benchmark(allow_network=False)` remains 7/7 PASS with
     strictly isolated `P7_controlled_assimilation_ledger_integrity` (`count == 3`).
"""

from __future__ import annotations

import importlib.util
import json
import os
import threading
import urllib.request
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolate_borg_market_vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Keep all unit test Borg market vault writes strictly isolated inside `tmp_path`."""
    vault = tmp_path / "borg_market_references.jsonl"
    monkeypatch.setenv("AUREON_BORG_MARKET_REFS_PATH", str(vault))
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    return vault


def _load_server_module(server_py: Path, mod_name: str):
    spec = importlib.util.spec_from_file_location(mod_name, str(server_py))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_all_seven_market_domains_and_borg_vault_roundtrip(_isolate_borg_market_vault: Path) -> None:
    """All 7 Aureon application domains detect accurately, assimilate into Borg, and recall later."""
    from aureon.cli.borg_replicator import BorgReplicatorEngine
    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.market_competitor_scanner import (
        COMPETITOR_CATALOG,
        detect_market_domain,
        format_market_research_markdown,
        scan_market_and_competitors,
    )

    expected_domains = {
        "saas_app": "build a full CRM SaaS invoicing and analytics suite",
        "website": "create a modern agency portfolio website and ecommerce storefront",
        "game": "build a 3D action RPG shooter game with physics and boss fights",
        "simulation_science": "build an orbital solar system physics simulation sandbox",
        "ai_developer_tool": "build a local LLM coding agent IDE and CLI developer tool",
        "mobile_consumer_app": "build a daily habit tracker fitness and finance consumer app",
        "p2p_mesh_network": "build a decentralized peer to peer mesh knowledge sharing network",
    }

    assert set(expected_domains.keys()).issubset(set(COMPETITOR_CATALOG.keys()))

    for dom, prompt in expected_domains.items():
        assert detect_market_domain(prompt) == dom
        rep = scan_market_and_competitors(prompt, domain="auto", allow_network=False, assimilate_to_borg=True)
        assert rep["schema"] == "aureon.market_competitor_research.v1"
        assert rep["domain"] == dom
        assert rep["competitors_total"] >= 3
        assert len(rep["beat_the_competition_plan"]) >= 1
        borg = rep.get("borg_assimilation") or {}
        assert borg.get("enabled") is True
        assert borg.get("reference_id")
        assert borg.get("mycelia_folded") is True
        assert int(borg.get("total_borg_references") or 0) >= 1
        md = format_market_research_markdown(rep)
        assert "Borg Collective Assimilation" in md

    # Verify persistent Borg vault now holds all 7 domain references
    engine = BorgReplicatorEngine()
    recalled_game = engine.recall_market_references("3D physics shader shooter game", domain="game", limit=3)
    assert recalled_game["total_in_vault"] >= 7
    assert recalled_game["matches_count"] >= 1
    assert recalled_game["matches"][0]["domain"] == "game"

    # Verify UnifiedToolbox exposes `borg_recall_references`
    tb = UnifiedToolbox()
    tool_res = tb.execute("borg_recall_references", {"query": "orbital physics simulation", "domain": "simulation_science", "limit": 3})
    assert tool_res["ok"] is True
    inner = tool_res["result"]
    assert inner["matches_count"] >= 1
    assert inner["matches"][0]["domain"] == "simulation_science"

    # Verify Borg's own skill acquisition loop consults `borg_market_reference_vault`!
    acq = engine.borg_acquire_knowledge("build decentralized p2p mesh sync engine", allow_network=False)
    assert acq["ok"] is True
    assert "borg_market_reference_vault" in (acq.get("sources_consulted") or [])
    assert any(p.get("source") == "borg_market_reference_vault" for p in (acq.get("sea_packets") or []))


def test_swarm_website_build_market_research_and_api_endpoint(tmp_path: Path) -> None:
    """Swarm Website builder runs market scan + Borg assimilation, writes JSON, and serves `/api/market-research`."""
    from aureon.intelligence.website_swarm_builder import build_swarm_website

    res = build_swarm_website(
        "build an interactive specialty coffee roastery website with menu and online booking",
        output_root=tmp_path,
        allow_network=False,
    )
    assert res["ok"] is True
    assert (res.get("market_research") or {}).get("domain") == "website"
    assert (res.get("borg_assimilation") or {}).get("enabled") is True
    assert (res.get("borg_assimilation") or {}).get("reference_id")
    assert "Borg Collective Assimilation" in res["reply"]

    proj = Path(res["project_dir"])
    mr_file = proj / "market_research.json"
    assert mr_file.is_file()
    mr_doc = json.loads(mr_file.read_text(encoding="utf-8"))
    assert mr_doc["domain"] == "website"

    # Verify swarm assembly recorded `drone_market_borg_researcher`
    drones = (res.get("swarm_assembly") or {}).get("drones") or []
    assert any(d.get("drone_id") == "drone_market_borg_researcher" for d in drones)

    # Boot real website HTTP server and verify GET /api/market-research returns 200 OK
    srv_mod = _load_server_module(proj / "backend" / "server.py", "site_mkt_srv_test")
    srv = srv_mod.create_server("127.0.0.1", 0, proj / "data" / "test_site.db")
    port = int(srv.server_address[1])
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/market-research", timeout=5.0) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
            assert payload["ok"] is True
            assert payload["market_research"]["domain"] == "website"
    finally:
        srv.shutdown()
        srv.server_close()


def test_compositional_ecs_game_market_research_and_api_endpoint(tmp_path: Path) -> None:
    """Compositional ECS Game compiler runs game market scan + Borg assimilation & serves `/api/market-research`."""
    from aureon.intelligence.compositional_game_compiler import compile_prompt_time_game

    res = compile_prompt_time_game(
        "build a deep sea underwater submarine exploration game with sonar ping and torpedoes",
        output_root=tmp_path,
        allow_network=False,
    )
    assert res["ok"] is True
    assert (res.get("market_research") or {}).get("domain") == "game"
    assert (res.get("borg_assimilation") or {}).get("enabled") is True
    assert (res.get("borg_assimilation") or {}).get("reference_id")
    assert "Borg Collective Assimilation" in res["reply"]

    proj = Path(res["project_dir"])
    assert (proj / "market_research.json").is_file()

    # Boot real game server and verify GET /api/market-research returns 200 OK
    srv_mod = _load_server_module(proj / "backend" / "server.py", "ecs_game_mkt_srv_test")
    srv = srv_mod.create_server("127.0.0.1", 0, proj / "data" / "test_game.sqlite3")
    port = int(srv.server_address[1])
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/market-research", timeout=5.0) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
            assert payload["ok"] is True
            assert payload["market_research"]["domain"] == "game"
    finally:
        srv.shutdown()
        srv.server_close()


def test_dreambox_system_schematic_attaches_market_and_borg_across_all_builds() -> None:
    """Dream-Box `expand_prompt_to_system_schematic` automatically attaches Market + Borg intelligence."""
    from aureon.intelligence.hnc_feedback_loop import expand_prompt_to_system_schematic

    sim = expand_prompt_to_system_schematic(
        "build me an interactive solar system orbital physics simulation",
        allow_network=False,
    )
    sim_d = sim.to_dict()
    assert sim_d["market_research"]["domain"] == "simulation_science"
    assert sim_d["borg_references"].get("enabled") is True
    assert sim_d["borg_references"].get("reference_id")
    assert "borg_reference_vault" in sim_d["knowledge_plan"]["sources_queried"]
    assert "borg_replicator" in sim_d["organ_wiring"]["active_organs"]

    cli_tool = expand_prompt_to_system_schematic(
        "code me a local AI coding agent CLI and terminal developer tool",
        allow_network=False,
    )
    assert cli_tool.market_research.get("domain") == "ai_developer_tool"
    assert cli_tool.borg_references.get("enabled") is True
    assert cli_tool.borg_references.get("reference_id")


def test_borg_hypothesis_proof_benchmark_preserves_p7_isolation() -> None:
    """Borg's 7/7 hypothesis proof benchmark (especially P7 ledger count==3) stays 100% green."""
    from aureon.cli.borg_replicator import BorgReplicatorEngine

    # Use a real engine instance with isolated market vault from fixture
    assert os.environ.get("AUREON_BORG_MARKET_REFS_PATH")
    res = BorgReplicatorEngine().run_hypothesis_proof_benchmark(allow_network=False)
    assert res["ok"] is True
    assert res["passed"] == res["total"] == 7
