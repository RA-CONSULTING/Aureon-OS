"""Tests for Closed-Loop Global Energy Prediction, Self-Reward, PAVA Recalibration & Cognitive Flow Map."""

from __future__ import annotations

import json
from pathlib import Path

from aureon.autonomous.global_energy_prediction_engine import (
    _compute_proper_reward,
    apply_empirical_probability_calibration,
    compute_ece_and_brier,
    fit_pava_isotonic_bins,
    run_global_energy_prediction_cycle,
)
from aureon.strategies.category_probability_calibrator import calibrate_candidate_probability


def test_pava_isotonic_and_recalibration_cuts_brier_and_ece():
    # Simulate an overconfident model (predicts 0.85..0.95 while true hit rate is ~0.20)
    bin_counts = [0, 5, 10, 20, 30, 40, 60, 120, 400, 1000]
    bin_hits = [0, 0, 1, 2, 4, 6, 9, 20, 76, 210]
    pava = fit_pava_isotonic_bins(bin_counts, bin_hits, prior_rate=0.195)
    assert len(pava) == 10
    # Monotonic non-decreasing invariant
    for i in range(len(pava) - 1):
        assert pava[i] <= pava[i + 1] + 1e-9

    params = {
        "total_graded_samples": 1685,
        "global_realized_rate": 0.195,
        "pava_isotonic_bins": pava,
        "logit_temperature": 1.35,
        "logit_bias": -4.0,
        "bucket_posteriors": {
            "crypto_altcoin": {"n": 800, "bayesian_posterior": 0.24},
        },
        "bucket_credibility_weights": {"crypto_altcoin": 1.15},
    }
    raw_pairs = [(0.92, 1.0 if i < 21 else 0.0) for i in range(100)]
    raw_brier, raw_ece, _ = compute_ece_and_brier(raw_pairs)
    recal_pairs = [
        (apply_empirical_probability_calibration(p, params, bucket="crypto_altcoin"), y)
        for p, y in raw_pairs
    ]
    rec_brier, rec_ece, _ = compute_ece_and_brier(recal_pairs)
    assert rec_brier < raw_brier * 0.40
    assert rec_ece < raw_ece * 0.25

    # Verify category_probability_calibrator shrinks overconfident raw_confidence when calibration_params supplied
    cal = calibrate_candidate_probability(
        symbol="ETHUSDT",
        venue="binance",
        side="BUY",
        raw_confidence=0.92,
        change_pct=5.2,
        volume_24h_usd=25_000_000.0,
        price=3100.0,
        calibration_params=params,
    )
    assert cal["empirical_recalibration_applied"] is True
    assert cal["net_profit_probability"] < cal["uncalibrated_net_profit_probability"]
    assert cal["net_profit_probability"] < 0.45


def test_self_reward_proper_scoring_rewards_right_and_penalizes_overconfident_wrong():
    r_right_conf = _compute_proper_reward(0.85, hit=True, direction_hit=True)
    r_wrong_conf = _compute_proper_reward(0.85, hit=False, direction_hit=False)
    r_wrong_humble = _compute_proper_reward(0.30, hit=False, direction_hit=False)
    assert r_right_conf > 0.20
    assert r_wrong_conf < -0.45
    assert r_wrong_humble > r_wrong_conf  # Humble wrong loses far less than overconfident wrong


def test_closed_loop_energy_prediction_grades_rewards_and_maps_all_12_buckets(tmp_path: Path):
    sdir = tmp_path / "state"
    sdir.mkdir(parents=True, exist_ok=True)
    ef = {
        "total_energy_usd": 5_000_000_000.0,
        "global_pressure": 0.42,
        "breadth_up_ratio": 0.68,
        "flow_regime": "LAMINAR",
        "kinetic": {"volume_weighted_move_pct": 0.35},
        "rotation": {"dominant_inflow_bucket": "crypto_major", "dominant_outflow_bucket": "stablecoin"},
        "buckets": {
            "crypto_major": {"count": 10, "energy_usd": 2_000_000_000.0, "energy_share": 0.40, "pressure": 0.45, "breadth_up_ratio": 0.7, "avg_change_24h_pct": 2.4, "kinetic_move_pct": 0.2, "flow_state": "INFLOW"},
            "stablecoin": {"count": 5, "energy_usd": 1_000_000_000.0, "energy_share": 0.20, "pressure": -0.35, "breadth_up_ratio": 0.3, "avg_change_24h_pct": -0.1, "kinetic_move_pct": -0.1, "flow_state": "OUTFLOW"},
            "commodity": {"count": 4, "energy_usd": 500_000_000.0, "energy_share": 0.10, "pressure": 0.22, "breadth_up_ratio": 0.6, "avg_change_24h_pct": 1.1, "kinetic_move_pct": 0.1, "flow_state": "INFLOW"},
        },
    }
    (sdir / "global_energy_flow.json").write_text(json.dumps(ef), encoding="utf-8")

    t0 = 1_797_450_000.0
    snap1 = run_global_energy_prediction_cycle(root=tmp_path, boot_mode=True, publish_bus=False, wire_queen_systems=False, now=t0)
    assert snap1["generated_values"] is False
    assert snap1["zero_duplicate_api_calls"] is True
    assert snap1["orders_placed"] == 0
    assert snap1["summary"]["energy_flow_pending"] >= 10
    assert snap1["summary"]["buckets_mapped"] == 12
    assert snap1["cognitive_self_understanding"]["metacognitive_narrative"]

    # Advance 400s (> 300s 5m horizon) with matching energy flow -> 5m forecasts mature and earn positive reward
    ef["global_pressure"] = 0.55
    ef["buckets"]["crypto_major"]["pressure"] = 0.60
    ef["buckets"]["stablecoin"]["pressure"] = -0.45
    (sdir / "global_energy_flow.json").write_text(json.dumps(ef), encoding="utf-8")

    snap2 = run_global_energy_prediction_cycle(root=tmp_path, boot_mode=False, publish_bus=False, wire_queen_systems=False, now=t0 + 400.0)
    assert snap2["summary"]["energy_flow_graded_this_cycle"] >= 4
    assert snap2["summary"]["energy_flow_hit_rate"] is not None
    assert snap2["summary"]["energy_flow_hit_rate"] > 0.5
    assert snap2["summary"]["cumulative_reward_score"] > 0.0


def test_live_repo_global_energy_prediction_and_launcher_wiring():
    from aureon.launch.master import resolve_only
    from aureon_fusion.organ_registry import ORGANS

    assert "global_energy_prediction_engine" in ORGANS
    org = ORGANS["global_energy_prediction_engine"]
    assert org["module"] == "aureon.autonomous.global_energy_prediction_engine"
    assert org["env"]["AUREON_DISABLE_REAL_ORDERS"] == "1"

    names = [f"organ/{k}" for k in ORGANS]
    wanted, unknown = resolve_only("energy_predictions,nexus_codex,quackers", names)
    assert unknown == []
    assert "organ/global_energy_prediction_engine" in wanted

    snap = run_global_energy_prediction_cycle(boot_mode=False, publish_bus=False, wire_queen_systems=False)
    s = snap["summary"]
    assert s["total_graded_predictions_tracked"] >= 100
    assert s["recalibrated_brier_score"] < s["raw_brier_score"]
    assert s["recalibrated_ece"] < 0.08
    assert s["buckets_mapped"] == 12
