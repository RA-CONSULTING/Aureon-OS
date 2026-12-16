"""Verification tests for Whole-Repo Legacy Unification, Frontier Calibration & Launch Wiring."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from aureon.analytics.aureon_multi_horizon_waveform_model import (
    _candidate_db_symbols,
    _query_history_bars,
)
from aureon.autonomous.repo_legacy_unification_engine import (
    boot_and_calibrate_repo_legacy_systems,
    calibrate_legacy_signal_to_frontier,
    compute_now_weight,
    run_repo_legacy_unification,
)
from aureon.launch.master import build_inventory, component_names, resolve_only
from aureon.trading.full_cycle_now_leapfrog_underwriter import run_full_cycle_underwriter

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_frontier_calibration_respects_venue_hurdles_now_decay_and_veto() -> None:
    fresh_cap = calibrate_legacy_signal_to_frontier(
        raw_confidence=0.82,
        expected_move_pct=0.50,
        venue="capital",
        age_sec=3.0,
        hnc_gamma=0.78,
        kuramoto_r=0.84,
        seer_score=0.74,
        lyra_score=0.72,
        hard_veto=False,
    )
    assert fresh_cap["clears_frontier_hurdle"] is True
    assert fresh_cap["w_now"] > 0.90
    assert fresh_cap["expected_net_edge_pct"] == pytest.approx(0.38, abs=1e-4)

    # Same 0.50% gross move fails Kraken's 0.68% round-trip fee/spread/slippage hurdle
    kraken_blocked = calibrate_legacy_signal_to_frontier(
        raw_confidence=0.82,
        expected_move_pct=0.50,
        venue="kraken",
        age_sec=3.0,
        hnc_gamma=0.78,
        kuramoto_r=0.84,
        seer_score=0.74,
        lyra_score=0.72,
        hard_veto=False,
    )
    assert kraken_blocked["clears_frontier_hurdle"] is False
    assert kraken_blocked["expected_net_edge_pct"] < 0.0

    # Stale quote outside the NOW window decays and fails hurdle
    stale_cap = calibrate_legacy_signal_to_frontier(
        raw_confidence=0.82,
        expected_move_pct=1.20,
        venue="capital",
        age_sec=180.0,
        hnc_gamma=0.78,
        kuramoto_r=0.84,
        seer_score=0.74,
        lyra_score=0.72,
        hard_veto=False,
    )
    assert stale_cap["w_now"] < 0.10
    assert stale_cap["clears_frontier_hurdle"] is False
    assert compute_now_weight(0.0) == 1.0

    # Hard veto blocks clearance and tightens confidence
    vetoed = calibrate_legacy_signal_to_frontier(
        raw_confidence=0.85,
        expected_move_pct=1.50,
        venue="capital",
        age_sec=2.0,
        hnc_gamma=0.78,
        kuramoto_r=0.84,
        seer_score=0.74,
        lyra_score=0.72,
        hard_veto=True,
    )
    assert vetoed["clears_frontier_hurdle"] is False
    assert vetoed["calibrated_confidence"] < fresh_cap["calibrated_confidence"]


def test_canonical_launcher_and_organ_registry_include_unification_organs() -> None:
    from aureon_fusion.organ_registry import ORGAN_ORDER, ORGANS

    assert "world_view_analytics_daemon" in ORGANS
    assert "repo_legacy_unification" in ORGANS
    assert "world_view_analytics_daemon" in ORGAN_ORDER
    assert "repo_legacy_unification" in ORGAN_ORDER

    components, note = build_inventory(REPO_ROOT)
    assert note is None
    names = component_names(components)
    assert "organ/world_view_analytics_daemon" in names
    assert "organ/repo_legacy_unification" in names

    chosen, unknown = resolve_only("legacy_unification,world_view", names)
    assert unknown == []
    assert chosen == ["organ/repo_legacy_unification", "organ/world_view_analytics_daemon"]


def test_indexed_waveform_history_query_uses_variant_lookup(tmp_path: Path) -> None:
    variants = _candidate_db_symbols("BTCUSD")
    assert "BTC/USD" in variants
    assert "BTCUSDT" in variants
    assert "XBTUSD" in variants

    db_path = tmp_path / "hist.sqlite"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE market_bars (
            provider TEXT, venue TEXT, symbol_id TEXT, symbol TEXT,
            period_id TEXT, time_start_ms INTEGER, time_end_ms INTEGER,
            open REAL, high REAL, low REAL, close REAL, volume REAL
        )
        """
    )
    conn.execute("CREATE INDEX idx_market_bars_symbol_time ON market_bars(symbol, time_start_ms)")
    conn.execute(
        "INSERT INTO market_bars VALUES ('kraken','kraken','KRAKEN_BTC','BTC/USD','1h',1700000000000,1700003600000,65000,65500,64800,65200,120.5)"
    )
    conn.commit()
    conn.close()

    rows = _query_history_bars(symbols=["BTCUSD"], since_ms=1690000000000, db_path=db_path)
    assert len(rows["BTCUSD"]) == 1
    assert rows["BTCUSD"][0].close == pytest.approx(65200.0)


def test_whole_repo_legacy_unification_awakens_all_16_families_and_feeds_underwriter() -> None:
    res = boot_and_calibrate_repo_legacy_systems(root=REPO_ROOT)
    assert res["generated_values"] is False
    assert res["orders_placed"] == 0
    assert res["zero_duplicate_api_calls"] is True
    assert res["execution_authority"] == "unified_market_trader_only"
    assert len(str(res.get("receipt_sha256") or "")) == 64

    summary = res["summary"]
    assert summary["aureon_subpackages_unified"] >= 55
    assert summary["legacy_families_online"] == 20
    assert summary["legacy_families_total"] == 20
    assert summary["legacy_families_calibrated"] == 20
    assert summary["dormant_organs_revived"] == 9
    assert summary["dormant_organs_total"] == 9
    assert summary["scripts_cataloged"] >= 200
    assert summary["scripts_syntax_verified"] == summary["scripts_cataloged"]
    assert summary["connectome_coverage_pct"] >= 80.0
    assert summary["state_artifacts_stale_remaining"] == 0

    state_file = REPO_ROOT / "state" / "aureon_repo_legacy_unification.json"
    assert state_file.is_file()
    persisted = json.loads(state_file.read_text(encoding="utf-8"))
    assert persisted["summary"]["legacy_families_online"] == 20

    # Verify runtime cycle stays fast & consistent and feeds FullCycleNowLeapfrogUnderwriter
    cycle_res = run_repo_legacy_unification(root=REPO_ROOT, boot_mode=False, publish_bus=False)
    assert cycle_res["summary"]["legacy_families_online"] == 20

    uw = run_full_cycle_underwriter(state_dir=REPO_ROOT / "state", publish_bus=False)
    assert uw["summary"]["repo_legacy_families_online"] == 20
    assert uw["summary"]["repo_legacy_families_total"] == 20
    assert uw["summary"]["repo_connectome_coverage_pct"] >= 80.0
    assert uw["summary"]["quantum_quackers_layers_online"] == 12
    assert uw["summary"]["quantum_quackers_layers_total"] == 12
    assert uw["summary"]["nexus_codex_layers_online"] == 10
    assert uw["summary"]["nexus_codex_layers_total"] == 10
    assert uw["summary"]["energy_predictions_graded"] >= 100
