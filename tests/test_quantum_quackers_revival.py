"""Tests for the Quantum Quackers 12-Layer Revival & Frontier v2.3 Calibration Mesh."""

from __future__ import annotations

import json
from pathlib import Path

from aureon.autonomous.quantum_quackers_revival_engine import (
    PROVINCIAL_DUCK_COMMANDOS,
    SharedSubstrateClientAdapter,
    boot_and_calibrate_quantum_quackers,
    compute_auris_9node_master_equation,
    compute_duck_sauce_decision_fusion,
    compute_fire_starter_and_inferno,
    compute_prism_and_rainbow_bridge,
    run_quantum_quackers_revival_mesh,
)
from aureon.launch.master import resolve_only
from aureon.strategies.quantum_quackers import QuantumQuackers
from aureon.trading.full_cycle_now_leapfrog_underwriter import run_full_cycle_underwriter
from aureon_fusion.organ_registry import ORGAN_ORDER, ORGANS

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_quantum_quackers_core_math_prism_firestarter_duck_sauce_deterministic() -> None:
    sample_quotes = [
        {"venue": "kraken", "pair": "BTCUSD", "base": "BTC", "price": 88500.0, "change_24h_pct": 4.2, "volume_24h_quote": 8_000_000.0, "age_sec": 3.0},
        {"venue": "binance", "pair": "ETHUSDT", "base": "ETH", "price": 3120.0, "change_24h_pct": 6.1, "volume_24h_quote": 5_000_000.0, "age_sec": 4.0},
        {"venue": "capital", "pair": "GOLD", "base": "GOLD", "price": 2680.0, "change_24h_pct": -1.8, "volume_24h_quote": 2_000_000.0, "age_sec": 2.0},
        {"venue": "alpaca", "pair": "NVDA", "base": "NVDA", "price": 142.0, "change_24h_pct": 3.4, "volume_24h_quote": 9_000_000.0, "age_sec": 5.0},
    ]

    auris = compute_auris_9node_master_equation(sample_quotes, now_ts=1797420000.0)
    assert auris["active"] is True
    assert auris["symbols_evaluated"] == 4
    assert auris["mean_lambda"] > 0
    assert 0.0 < auris["mean_coherence"] <= 1.0

    prism = compute_prism_and_rainbow_bridge(
        mean_coherence=auris["mean_coherence"],
        hnc_gamma=0.78,
        lyra_hz=528.0,
        fear_greed=42.0,
        dominant_emotion="HOPE",
    )
    assert prism["active"] is True
    assert 110.0 <= prism["prism_levels"]["L5_output_hz"] <= 963.0
    assert prism["rainbow_bridge_band"]

    fire_clear = compute_fire_starter_and_inferno(sample_quotes, hnc_gamma=0.80, hard_veto=False)
    fire_veto = compute_fire_starter_and_inferno(sample_quotes, hnc_gamma=0.80, hard_veto=True)
    assert fire_clear["velocity_factor"] >= 1.0
    assert fire_veto["inferno_armed"] is False
    assert fire_veto["intensity"] <= 0.25

    fusion = compute_duck_sauce_decision_fusion(
        model_ensemble_prob=0.68,
        news_sentiment=0.35,
        coherence_gamma=0.82,
        qgita_l=0.65,
    )
    assert fusion["weights"] == {"ensemble": 0.60, "sentiment": 0.20, "coherence": 0.20}
    assert fusion["fused_action"] == "BUY"
    assert 0.0 < fusion["quarter_kelly_sized"] <= 0.25
    assert fusion["fibonacci_cooldown_min"] == 13
    assert fusion["fibonacci_timeout_sec"] == 1440

    # Shared-substrate QuantumQuackers zero-HTTP scan
    adapter = SharedSubstrateClientAdapter(sample_quotes)
    qq = QuantumQuackers(initial_balance=100.0, dry_run=True, client=adapter)
    assert qq.ingest_shared_quotes(sample_quotes) == 4
    ducks = qq.find_frontier_ducks(min_momentum_pct=1.0)
    assert len(ducks) >= 3
    assert set(PROVINCIAL_DUCK_COMMANDOS.keys()) == {"kraken", "binance", "alpaca", "capital"}


def test_quantum_quackers_launcher_and_organ_registry_wired() -> None:
    assert "quantum_quackers_mesh" in ORGANS
    assert "quantum_quackers_mesh" in ORGAN_ORDER
    assert ORGANS["quantum_quackers_mesh"]["env"]["AUREON_DISABLE_REAL_ORDERS"] == "1"
    assert ORGANS["quantum_quackers_mesh"]["env"]["AUREON_SHARED_SUBSTRATE_ONLY"] == "1"
    wanted, unknown = resolve_only(
        "quackers,legacy_unification",
        ["organ/quantum_quackers_mesh", "organ/repo_legacy_unification"],
    )
    assert unknown == []
    assert wanted == ["organ/quantum_quackers_mesh", "organ/repo_legacy_unification"]


def test_quantum_quackers_12layer_revival_boot_and_underwriter_tandem() -> None:
    res = boot_and_calibrate_quantum_quackers(root=REPO_ROOT)
    assert res["generated_values"] is False
    assert res["orders_placed"] == 0
    assert res["zero_duplicate_api_calls"] is True
    assert res["execution_authority"] == "unified_market_trader_only"
    assert len(str(res.get("receipt_sha256") or "")) == 64

    summary = res["summary"]
    assert summary["layers_online"] == 12
    assert summary["layers_total"] == 12
    assert summary["layers_calibrated"] == 12
    assert summary["v14_peak_score"] > 0
    assert summary["provincial_commandos_online"] >= 3
    assert summary["temporal_ladder_tiers_total"] == 22
    assert summary["temporal_ladder_tiers_active"] >= 16

    state_file = REPO_ROOT / "state" / "aureon_quantum_quackers_mesh.json"
    assert state_file.is_file()
    persisted = json.loads(state_file.read_text(encoding="utf-8"))
    assert persisted["summary"]["layers_online"] == 12

    honey_file = REPO_ROOT / "state" / "aureon_honey_pot.json"
    assert honey_file.is_file()
    honey = json.loads(honey_file.read_text(encoding="utf-8"))
    assert honey["generated_values"] is False

    # Verify tandem integration into FullCycleNowLeapfrogUnderwriter
    uw = run_full_cycle_underwriter(state_dir=REPO_ROOT / "state", publish_bus=False)
    assert uw["summary"]["quantum_quackers_layers_online"] == 12
    assert uw["summary"]["quantum_quackers_layers_total"] == 12

    # Incremental pass remains consistent
    inc = run_quantum_quackers_revival_mesh(root=REPO_ROOT, boot_mode=False)
    assert inc["summary"]["layers_online"] == 12
