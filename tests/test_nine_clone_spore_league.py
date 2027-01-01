#!/usr/bin/env python3
"""Permanent regression tests for the 9-Clone Corporate Spore P2P Business War-Game League."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.creative_arena_studio_app import create_creative_arena_server
from aureon.intelligence.nine_clone_spore_league import run_nine_clone_spore_p2p_league


def test_nine_clone_spore_league_boots_real_ed25519_p2p_mesh_and_wins_internet(tmp_path: Path) -> None:
    vault = tmp_path / "borg_9clone_spore_league.jsonl"
    rep = run_nine_clone_spore_p2p_league(
        "Aureon Zorza Technologies — Sovereign Fortune-500 AI Business OS",
        num_clones=9,
        max_rounds=8,
        allow_network=False,
        assimilate_to_borg=True,
        league_vault_path=vault,
    )

    assert rep["ok"] is True
    assert rep["clone_count"] == 9
    assert rep["verdict"] == "WIN_THE_INTERNET_DOMINANCE"
    assert rep["win_the_internet_achieved"] is True
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["borrowed_model_fallback"] is False

    im = rep["initial_metrics"]
    fm = rep["final_metrics"]
    assert fm["win_internet_probability"] >= 0.95
    assert fm["win_internet_probability"] > im["win_internet_probability"]
    assert fm["clones_beating_world"] == 9
    assert fm["hnc_coherence_gamma"] >= 0.92
    assert fm["min_clone_score"] >= 0.88

    p2p = rep["spore_p2p_telemetry"]
    assert p2p["mesh"]["nodes_online"] == 9
    assert p2p["mesh"]["links_established"] >= 9
    assert p2p["ed25519_signed_spores_broadcast"] >= 3
    assert p2p["live_tcp_direct_acks"] > 0
    assert p2p["verified_peer_spore_deliveries"] >= 9
    assert p2p["sporebook_posts_published"] >= 3
    assert p2p["sporebook_peer_votes_cast"] >= 6
    assert p2p["all_receipt_chains_valid"] is True
    assert p2p["receipt_chains_valid"] == "9/9"

    lb = rep["clone_leaderboard"]
    assert len(lb) == 9
    assert [c["internal_rank"] for c in lb] == list(range(1, 10))
    assert len({c["node_id"] for c in lb}) == 9
    assert all(c["beats_world"] is True for c in lb)
    assert max(c["elo"] for c in lb) > min(c["elo"] for c in lb)

    borg = rep["borg_league_assimilation"]
    assert borg["ok"] is True
    assert borg["assimilated"] is True
    assert borg["mycelia_folded"] is True

    recalled = BorgReplicatorEngine.recall_spore_league_playbooks("Fortune-500", vault_path=vault)
    assert recalled["ok"] is True
    assert recalled["total_in_vault"] == 1
    assert recalled["matches_count"] == 1


def test_minimum_nine_clones_enforced_and_12_clone_expansion(tmp_path: Path) -> None:
    rep_min = run_nine_clone_spore_p2p_league(
        "Minimum 9 Clones Floor Check",
        num_clones=3,
        max_rounds=1,
        allow_network=False,
        assimilate_to_borg=False,
    )
    assert rep_min["ok"] is True
    assert rep_min["clone_count"] == 9
    assert rep_min["rounds_executed"] == 1
    assert rep_min["spore_p2p_telemetry"]["receipt_chains_valid"] == "9/9"

    rep_12 = run_nine_clone_spore_p2p_league(
        "Full 12-Division Corporate Expansion",
        num_clones=12,
        max_rounds=1,
        allow_network=False,
        assimilate_to_borg=False,
    )
    assert rep_12["ok"] is True
    assert rep_12["clone_count"] == 12
    assert len(rep_12["clone_leaderboard"]) == 12
    assert rep_12["spore_p2p_telemetry"]["receipt_chains_valid"] == "12/12"


def test_unified_toolbox_exposes_nine_clone_league_tools() -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    names = set(tb._entries.keys())
    assert "nine_clone_spore_league" in names
    assert "borg_recall_spore_league" in names
    res = tb.execute("borg_recall_spore_league", {"query": "", "limit": 3})
    assert res.get("ok") is True
    assert (res.get("result") or {}).get("ok") is True


def test_creative_arena_studio_tab7_league_routes(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AUREON_BORG_SPORE_LEAGUE_PATH", str(tmp_path / "studio_league.jsonl"))
    srv = create_creative_arena_server("127.0.0.1", 0, output_dir=tmp_path / "studio_out")
    port = int(srv.server_address[1])
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        base = f"http://127.0.0.1:{port}"
        with urllib.request.urlopen(f"{base}/", timeout=5.0) as r:
            html = r.read().decode("utf-8")
        assert "tab-league" in html
        assert "9-Clone Spore League" in html

        req = urllib.request.Request(
            f"{base}/api/league/run",
            data=json.dumps({"company_goal": "Studio Tab 7 Test", "num_clones": 9, "max_rounds": 8}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30.0) as r:
            rep = json.loads(r.read().decode("utf-8"))
        assert rep["ok"] is True
        assert rep["verdict"] == "WIN_THE_INTERNET_DOMINANCE"
        assert rep["clone_count"] == 9

        with urllib.request.urlopen(f"{base}/api/borg/spore-league", timeout=5.0) as r:
            v = json.loads(r.read().decode("utf-8"))
        assert v["ok"] is True
        assert v["total_in_vault"] >= 1

        with urllib.request.urlopen(f"{base}/api/borg/overview", timeout=5.0) as r:
            ov = json.loads(r.read().decode("utf-8"))
        assert ov["ok"] is True
        assert "spore_league" in ov
    finally:
        srv.shutdown()
        srv.server_close()
