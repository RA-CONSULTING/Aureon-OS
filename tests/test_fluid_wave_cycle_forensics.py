"""Tests for Gary Leckey Fluid-Wave Cycle Forensics, 6-Factor Energy Shaper,
Deep Reasoning 6th Angle, and Organism-Wide Integration."""

from __future__ import annotations

import json
import math
from pathlib import Path

from aureon.autonomous.fluid_wave_cycle_forensics_engine import (
    CANONICAL_HISTORICAL_CYCLE_MARKERS,
    _detect_swing_markers,
    _dominant_fft_cycle_hours,
    _normalize_pct_shares,
    run_fluid_wave_cycle_forensics,
)
from aureon.intelligence.narrative_veracity_and_precursor_engine import (
    run_narrative_precursor_and_5w_reasoning,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_six_factor_normalization_sums_to_100() -> None:
    pcts = _normalize_pct_shares({
        "fluid_wave_dynamics": 0.72,
        "bots_and_institutions": 0.58,
        "fake_news_and_manipulation": 0.41,
        "geopolitical_and_macro_liquidity": 0.65,
        "space_weather_and_geomagnetic": 0.33,
        "organic_spot_and_harmonics": 0.29,
    })
    assert len(pcts) == 6
    assert abs(sum(pcts.values()) - 100.0) < 1e-6
    assert all(v > 0.0 for v in pcts.values())


def test_swing_marker_and_fft_cycle_extraction() -> None:
    # Construct a clean 72-point oscillating 24h cycle wave (step=1h, 3 full cycles)
    base_ms = 1796850000000
    pts = []
    for i in range(72):
        wave = 100.0 + 10.0 * math.sin(2.0 * math.pi * i / 24.0)
        pts.append({
            "time_start_ms": base_ms + i * 3_600_000,
            "open": wave,
            "high": wave * 1.005,
            "low": wave * 0.995,
            "close": wave,
            "volume": 1_000_000.0,
        })
    markers = _detect_swing_markers(pts, min_prominence_pct=2.0)
    assert len(markers) >= 3
    mtypes = {m["marker_type"] for m in markers}
    assert "SWING_HIGH" in mtypes
    assert "SWING_LOW" in mtypes

    closes = [p["close"] for p in pts]
    dom_h, sacred_name, sacred_align, ftcp = _dominant_fft_cycle_hours(closes, step_hours=1.0)
    assert 20.0 <= dom_h <= 28.0
    assert sacred_name == "DAILY_SOLAR_CLOCK_24H"
    assert sacred_align >= 0.80
    assert 0.0 <= ftcp <= 1.0


def test_fluid_wave_forensics_engine_end_to_end_live_or_slim() -> None:
    res = run_fluid_wave_cycle_forensics(root=REPO_ROOT, boot_mode=False, publish_bus=False, persist=False)
    assert res["generated_values"] is False
    assert res["zero_duplicate_api_calls"] is True
    assert res["orders_placed"] == 0
    assert res["execution_authority"] == "unified_market_trader_only"

    s = res["summary"]
    assert s["active"] is True
    assert s["calibrated"] is True
    assert s["gary_leckey_fluid_wave_active"] is True
    assert s["thinking_pathways_online"] == "7/7"
    assert s["canonical_historical_markers"] == len(CANONICAL_HISTORICAL_CYCLE_MARKERS)

    # 6-Factor Energy Shaper sums to 100%
    shares = res["six_factor_energy_shaper_pct"]
    assert len(shares) == 6
    assert abs(sum(shares.values()) - 100.0) < 1e-5
    assert s["dominant_energy_shaper"] in shares

    # 4-layer Harmonic Liquid Aluminium & Fluid physics present
    fl = res["fluid_dynamics"]
    wv = res["wave_dynamics"]
    assert fl["crypto_substrate_reynolds"] >= 0.0
    assert -1.0 <= fl["navier_stokes_flux_divergence"] <= 1.0
    assert 1.0 <= fl["thermal_diffusivity_mult"] <= 1.65
    assert len(wv["liquid_aluminium_exchange_layers"]) == 4

    # Historical analog matching & bounded future calibration
    analogs = res["nearest_historical_cycle_analogs"]
    assert len(analogs) == 3
    assert analogs[0]["similarity_score"] >= analogs[1]["similarity_score"]
    fc = res["future_calibration"]
    assert -0.25 <= fc["fluid_wave_future_bias"] <= 0.25
    assert 0.65 <= fc["fake_narrative_discount"] <= 1.0
    assert 1.0 <= fc["space_weather_vol_multiplier"] <= 1.65
    assert 0.70 <= fc["geopolitical_risk_haircut"] <= 1.0
    mh = fc["multi_horizon_calibration"]
    for h in ("5m", "15m", "1h", "4h", "24h", "7d"):
        assert h in mh
        assert -0.25 <= mh[h]["calibrated_directional_bias"] <= 0.25

    # Deep reasoning audit trace
    tp = res["thinking_patterns_audit"]
    assert tp["pathways_online"] == 7
    assert len(tp["deep_reasoning_chain"]) == 5


def test_5w_deep_reasoning_includes_sixth_fluid_wave_angle(tmp_path: Path) -> None:
    fwf = run_fluid_wave_cycle_forensics(root=REPO_ROOT, boot_mode=False, publish_bus=False, persist=False)
    res = run_narrative_precursor_and_5w_reasoning(
        root=tmp_path,
        prices={"BTC": 43800.0, "ETH": 1350.0, "GOLD": 2650.0, "SILVER": 30.5, "OIL_CRUDE": 78.2, "US500": 5950.0},
        changes={"BTC": -3.6, "ETH": -4.0, "GOLD": -1.2, "SILVER": -1.0, "OIL_CRUDE": 3.5, "US500": 1.1},
        energy_flow={"flow_regime": "TURBULENT", "global_pressure": -0.45},
        macro={"vix": 23.4, "dxy": 106.5, "dxy_change_pct": 1.0, "crypto_fear_greed": 8.0, "us10y_yield": 4.88},
        geo_news={"geopolitical_risk_index": 0.36, "regional_headlines": []},
        climate={"global_climate_stress_index": 0.20, "hubs_live": 8},
        microstructure={"aggregate_flow_bias": -0.22, "aggregate_manipulation_risk": 0.55},
        observer_collapse={"dominant_symbol": "BTCUSD", "dominant_action": "SELL", "mean_field_coherence": 0.68},
        solar_cme={"solar_cme_regime": "QUIET_BASELINE", "geomagnetic_stress_index": 0.21},
        fluid_wave_forensics=fwf,
        persist=False,
    )
    angles = res["all_angles_reasoning"]
    assert len(angles) == 6
    assert "fluid_wave_cycle_forensics_angle" in angles
    assert abs(sum(a["weight"] for a in angles.values()) - 1.0) < 0.01
    checks = res["synthesized_verdict"]["logic_consistency_checks"]
    assert checks["fluid_wave_physics_integrated"] is True
    assert "fluid_wave_future_calibration" in res["five_w_analysis"]["how"]


def test_fluid_wave_wired_into_organs_master_and_hf_allowlists() -> None:
    from aureon_fusion.organ_registry import ORGANS
    assert "fluid_wave_cycle_forensics" in ORGANS

    master_src = (REPO_ROOT / "aureon" / "launch" / "master.py").read_text(encoding="utf-8")
    assert '"fluid_wave": "organ/fluid_wave_cycle_forensics"' in master_src
    assert '"cycle_forensics": "organ/fluid_wave_cycle_forensics"' in master_src

    nginx_src = (REPO_ROOT / "deploy" / "huggingface" / "nginx.conf").read_text(encoding="utf-8")
    assert "frontier/fluid-wave-forensics" in nginx_src

    smoke_src = (REPO_ROOT / "deploy" / "huggingface" / "smoke.py").read_text(encoding="utf-8")
    assert "/api/frontier/fluid-wave-forensics" in smoke_src

    org_ts = (REPO_ROOT / "organismEngine.ts").read_text(encoding="utf-8")
    assert "organ/fluid_wave_cycle_forensics" in org_ts
