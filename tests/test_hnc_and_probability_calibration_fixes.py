"""Regression tests for HNC Master-Equation stability calibration and
unified/5W probability calibration fixes (zero network, zero orders).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from aureon.autonomous.global_energy_prediction_engine import (
    apply_empirical_probability_calibration,
    build_empirical_calibration_params,
    fit_pava_isotonic_bins,
)
from aureon.intelligence.narrative_veracity_and_precursor_engine import (
    update_validated_prediction_ledger,
)
from aureon.strategies.category_probability_calibrator import (
    build_calibrated_probability_matrix,
    calibrate_candidate_probability,
)
from aureon.strategies.unified_probability_backtester import record_forecasts


def test_pava_unpopulated_high_bin_never_inflates_above_last_populated_bin():
    # Exact bin shape observed on live ledger where bin 9 (0.9-1.0) had n=0
    bin_counts = [143, 144, 853, 399, 97, 571, 677, 56, 60, 0]
    bin_hits = [5, 22, 200, 63, 17, 92, 134, 5, 0, 0]
    pava = fit_pava_isotonic_bins(bin_counts, bin_hits, prior_rate=0.184)
    assert len(pava) == 10
    for i in range(len(pava) - 1):
        assert pava[i] <= pava[i + 1] + 1e-9
    # Bin 9 has zero evidence -> must flat carry-forward bin 8, never jump to 0.567!
    assert pava[9] == pava[8]
    assert pava[9] < 0.25

    params = {
        "total_graded_samples": 3000,
        "global_realized_rate": 0.184,
        "pava_isotonic_bins": pava,
        "logit_temperature": 3.0,
        "logit_bias": -4.0,
        "bucket_posteriors": {
            "crypto_l1_l2": {"n": 1000, "bayesian_posterior": 0.224},
        },
        "venue_posteriors": {
            "binance": {"n": 2700, "bayesian_posterior": 0.189},
        },
    }
    p_hi = apply_empirical_probability_calibration(
        0.92, params, bucket="crypto_l1_l2", venue="binance"
    )
    assert p_hi < 0.32


def test_calibrator_penalizes_24h_blowoff_chasing_and_blocks_sub_noise_hurdles():
    moderate = calibrate_candidate_probability(
        symbol="SOLUSDT",
        venue="binance",
        side="BUY",
        raw_confidence=0.58,
        change_pct=4.0,
        volume_24h_usd=50_000_000.0,
        price=150.0,
    )
    blowoff = calibrate_candidate_probability(
        symbol="SOLUSDT",
        venue="binance",
        side="BUY",
        raw_confidence=0.58,
        change_pct=35.0,
        volume_24h_usd=50_000_000.0,
        price=150.0,
    )
    assert blowoff["factors"]["exhaustion_adj"] < 0.0
    assert blowoff["calibrated_probability"] < moderate["calibrated_probability"]

    # Sub-noise spot FX pair with break-even >> 15m sigma must not be actionable
    fx = calibrate_candidate_probability(
        symbol="EURUSD",
        venue="kraken",
        side="BUY",
        raw_confidence=0.60,
        change_pct=0.2,
        volume_24h_usd=5_000_000.0,
        price=1.08,
    )
    assert fx["actionable"] is False
    assert fx["net_profit_probability"] < 0.05


def test_matrix_and_backtester_record_raw_p_net_and_avoid_double_calibration(tmp_path: Path):
    cache = {
        "binance:SOLUSDT": {
            "exchange": "binance",
            "pair": "SOLUSDT",
            "price": 150.0,
            "bid": 149.95,
            "ask": 150.05,
            "change24h": 5.0,
            "volume": 20_000_000.0,
        },
        "binance:PUMPUSDT": {
            "exchange": "binance",
            "pair": "PUMPUSDT",
            "price": 1.0,
            "bid": 0.999,
            "ask": 1.001,
            "change24h": 42.0,
            "volume": 10_000_000.0,
        },
        "kraken:EURUSD": {
            "exchange": "kraken",
            "pair": "EURUSD",
            "price": 1.08,
            "bid": 1.0799,
            "ask": 1.0801,
            "change24h": 0.1,
            "volume": 5_000_000.0,
        },
    }
    matrix = build_calibrated_probability_matrix(cache)
    by_sym = {r["symbol"]: r for r in matrix["top_calibrated_opportunities"]}
    # Overextended +42% coin should have lower calibrated probability than healthy +5% trend
    assert by_sym["PUMPUSDT"]["calibrated_probability"] < by_sym["SOLUSDT"]["calibrated_probability"]

    added = record_forecasts(matrix, cache, state_dir=tmp_path, now=1000.0)
    assert added >= 1
    ledger = json.loads((tmp_path / "unified_probability_forecast_ledger.json").read_text(encoding="utf-8"))
    pairs = {p["pair"] for p in ledger["pending"]}
    assert "EURUSD" not in pairs  # hurdle_z > 3.0 excluded from directional forecast ledger
    for p in ledger["pending"]:
        assert "raw_p_net" in p

    # Build >= 60 graded rows with raw_p_net != p_net and verify fitter uses raw_p_net
    graded_rows = []
    for i in range(80):
        raw_p = 0.25 + 0.55 * (i / 79.0)
        hit = (i % 4 == 0)
        graded_rows.append(
            {
                "id": f"id-{i}",
                "venue": "binance",
                "pair": "SOLUSDT",
                "bucket": "crypto_l1_l2",
                "side": "BUY",
                "raw_p_net": round(raw_p, 6),
                "p_net": 0.22,  # already recalibrated flat value
                "hit": hit,
                "direction_hit": hit,
            }
        )
    (tmp_path / "unified_probability_forecast_ledger.json").write_text(
        json.dumps({"pending": [], "graded": graded_rows}), encoding="utf-8"
    )
    params = build_empirical_calibration_params(sdir=tmp_path, energy_graded=[], now_iso="2026-12-23T09:00:00Z")
    assert params["calibration_input_field"] == "raw_p_net"
    assert sum(1 for c in params["bin_counts"] if c > 0) >= 5


def test_validated_prediction_ledger_skips_frozen_prices_and_shrinks_precursors(tmp_path: Path):
    sdir = tmp_path / "state"
    sdir.mkdir(parents=True, exist_ok=True)
    # Seed 20 historical graded precursor misses (10% real hit rate) to verify empirical shrinkage
    seed_graded = [
        {
            "prediction_id": f"p{i}",
            "prediction_type": "event_precursor",
            "hypothesis_id": "ENERGY_SUPPLY_OR_MENA_GEOPOLITICAL_ESCALATION",
            "predicted_probability": 0.70,
            "hit": i < 2,
            "brier": 0.09 if i < 2 else 0.49,
        }
        for i in range(20)
    ]
    (sdir / "aureon_validated_prediction_ledger.json").write_text(
        json.dumps({"pending": [], "graded": seed_graded}), encoding="utf-8"
    )

    prices_t0 = {"BTCUSD": 90000.0, "ETHUSD": 3100.0, "GOLD": 3700.0, "SILVER": 43.0}
    changes_t0 = {"BTCUSD": 1.2, "ETHUSD": 1.5, "GOLD": 0.1, "SILVER": 0.1}
    precursors = {
        "precursor_hypotheses": [
            {
                "hypothesis_id": "ENERGY_SUPPLY_OR_MENA_GEOPOLITICAL_ESCALATION",
                "predicted_news_or_event": "Oil disruption",
                "probability": 0.70,
                "expected_news_keywords": ["oil", "opec"],
                "expected_asset_impacts": {"GOLD": "UP"},
            }
        ]
    }
    obs = {
        "by_symbol": {
            "BTCUSD": {"net_collapse_vector": 0.3, "field_coherence": 0.7},
            "ETHUSD": {"net_collapse_vector": 0.3, "field_coherence": 0.7},
            "GOLD": {"net_collapse_vector": 0.2, "field_coherence": 0.7},
            "SILVER": {"net_collapse_vector": 0.2, "field_coherence": 0.7},
        }
    }

    res1 = update_validated_prediction_ledger(
        root=tmp_path,
        prices=prices_t0,
        changes=changes_t0,
        precursors=precursors,
        observer_collapse=obs,
        narrative_veracity={"_corroborated_titles": []},
        geo_news={"regional_headlines": []},
        now=1_000_000.0,
        persist=True,
    )
    assert res1["empirical_calibration_applied"] is True
    prec_pending = [p for p in res1["pending"] if p["prediction_type"] == "event_precursor"][0]
    # 0.70 raw shrunk toward 2/20=0.10 empirical hit rate -> (2 + 12*0.70)/32 = 0.325
    assert prec_pending["raw_predicted_probability"] == 0.7
    assert prec_pending["predicted_probability"] < 0.36

    # Advance past 2x horizon with BTC moving UP, but GOLD/SILVER completely frozen!
    prices_t1 = {"BTCUSD": 90400.0, "ETHUSD": 3120.0, "GOLD": 3700.0, "SILVER": 43.0}
    res2 = update_validated_prediction_ledger(
        root=tmp_path,
        prices=prices_t1,
        changes=changes_t0,
        precursors=precursors,
        observer_collapse=obs,
        narrative_veracity={"_corroborated_titles": []},
        geo_news={"regional_headlines": []},
        now=1_003_500.0,
        persist=True,
    )
    # BTC & ETH graded as hits; frozen GOLD & SILVER expired cleanly without false misses!
    assert res2["expired_frozen_price_count"] == 2
    assert res2["by_type"]["harmonic_asset"]["n"] == 2
    assert res2["by_type"]["harmonic_asset"]["hits"] == 2


def test_hnc_calibration_enforces_damped_stability_island_on_drifting_trace(tmp_path: Path):
    pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    from aureon.evaluation.hnc_calibration import STABLE_BETA, evaluate_hnc_calibration

    # Synthesize a unit-root drift-saturated trace (~14,000) mirroring legacy beta=1.0 runaway
    sdir = tmp_path / "state"
    sdir.mkdir(parents=True, exist_ok=True)
    trace_path = sdir / "hnc_live_trace.jsonl"
    hist = [14000.0 + 0.068 * i + 0.4 * math.sin(0.3 * i) for i in range(15)]
    lines = []
    for step in range(1, 350):
        sub = 0.34 + 0.20 * math.sin(2.0 * math.pi * 0.00783 * step) + 0.15 * math.sin(2.0 * math.pi * 0.528 * step)
        lam = sub + 0.35 + 1.0 * hist[-10]
        hist.append(lam)
        lines.append(json.dumps({"step": step, "ts": 1_798_000_000.0 + step * 5.0, "lambda_t": lam}))
    trace_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = evaluate_hnc_calibration(
        tmp_path,
        sources=("state/hnc_live_trace.jsonl",),
        dry_run=False,
        write=False,
    )
    assert report["status"] == "pass"
    assert report["installed"] is True
    assert report["fit"]["trace_drift_saturated"] is True
    installed = report["fit"]["installed_params"]
    assert STABLE_BETA[0] <= installed["beta"] <= STABLE_BETA[1]
    assert installed["beta"] < 1.0
    assert installed["alpha"] >= 0.05
    assert report["fit"]["equilibrium_check"]["observer_tanh_max"] < 0.985
    assert report["acceptance"]["observer_active_not_saturated"] is True
    assert (tmp_path / "state" / "hnc_fitted_params.json").is_file()
    assert (tmp_path / "aureon_fusion" / "state" / "hnc_fitted_params.json").is_file()


def test_qgita_framework_scale_and_cadence_invariant_and_high_snr_detection():
    pytest.importorskip("numpy")
    from aureon.evidence import qgita as qev
    from aureon.wisdom.aureon_qgita_framework import QGITAMarketAnalyzer

    # 1. Real 15m unix timestamps on BTC ($88,000) vs PEPE ($0.00001) must both detect FTCPs
    base_wave = [1.0 + 0.04 * math.sin(i / 8.0) + (0.09 if i == 8 else 0.0) for i in range(180)]
    for scale in (88_000.0, 0.00001):
        az = QGITAMarketAnalyzer()
        for i, v in enumerate(base_wave):
            az.feed_price(v * scale, timestamp=1_798_000_000.0 + i * 900.0)
        res = az.analyze()
        assert res["stage1"]["ftcp_count"] >= 1
        assert res["stage2"]["lhe_count"] >= 1

    # 2. High-SNR (24dB) planted impulse detection must hit 100/100 on BOTH Stage 1 FTCP & Stage 2 LHE
    idx = qev._sites(180)["tight_lattice"]["sample"]
    amp = qev._amplitude(24)
    det_ftcp = det_lhe = 0
    for trial in range(100):
        sig = list(qev._noise(2000 + trial, 180))
        sig[idx] += amp
        rs = qev._analyze(sig)
        if rs["ftcp_count"] > 0:
            det_ftcp += 1
        if rs["lhe_count"] > 0:
            det_lhe += 1
    assert det_ftcp == 100
    assert det_lhe == 100


def test_hnc_440hz_distortion_reachable_and_auris_9_nodes_active():
    from aureon.strategies.hnc_master_protocol import HarmonicNexusCore
    from aureon.wisdom.aureon_qgita import AurisState, execute_auris_loop

    hnc = HarmonicNexusCore()
    # CRYPTO base=528Hz; -44% drop -> 440Hz distortion band (previously unreachable behind >250Hz)
    res = hnc.analyze_symbol("BTCUSDT", [100.0, 78.0, 56.0], volume=1e8, market_type="CRYPTO")
    assert res["harmonic_state"] == "DISTORTION"
    assert res["is_harmonic"] is False

    st = execute_auris_loop(
        AurisState({"time": 100, "price": 90000.0, "high": 91000.0, "low": 89000.0, "volume": 1e9, "change_pct": 3.5})
    )
    assert abs(st.inerchaVector) > 0.5
    assert st.smoothedMomentum != 0.0
    assert st.synapseStrength > 0.7


def test_calibrator_wires_qgita_hnc_auris_confluence_and_distortion_block():
    base = calibrate_candidate_probability(
        symbol="SOLUSDT",
        venue="binance",
        side="BUY",
        raw_confidence=0.58,
        change_pct=3.0,
        volume_24h_usd=50_000_000.0,
        price=150.0,
    )
    aligned = calibrate_candidate_probability(
        symbol="SOLUSDT",
        venue="binance",
        side="BUY",
        raw_confidence=0.58,
        change_pct=3.0,
        volume_24h_usd=50_000_000.0,
        price=150.0,
        qgita_hnc_context={
            "direction": "BULLISH",
            "lhe_count": 2,
            "lighthouse_intensity": 0.55,
            "hnc_harmonic_state": "LOVE",
            "hnc_coherence_gamma": 0.80,
            "auris_synapse": 0.85,
            "auris_tiger_cut": False,
        },
    )
    distorted = calibrate_candidate_probability(
        symbol="SOLUSDT",
        venue="binance",
        side="BUY",
        raw_confidence=0.58,
        change_pct=3.0,
        volume_24h_usd=50_000_000.0,
        price=150.0,
        qgita_hnc_context={
            "direction": "BEARISH",
            "lhe_count": 1,
            "lighthouse_intensity": 0.55,
            "hnc_harmonic_state": "DISTORTION",
            "hnc_coherence_gamma": 0.80,
            "auris_synapse": 0.85,
            "auris_tiger_cut": False,
        },
    )
    assert aligned["qgita_hnc_aligned"] is True
    assert aligned["factors"]["qgita_hnc_adj"] > 0.0
    assert aligned["calibrated_probability"] > base["calibrated_probability"]
    assert distorted["actionable"] is False
    assert distorted["factors"]["qgita_hnc_adj"] < 0.0


