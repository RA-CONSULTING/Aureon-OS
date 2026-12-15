"""Regression tests for Solar/CME Harmonic Calibration, Open Macro Gap-Fillers,
Fake-News / Narrative-Manipulation Verification, Market-Implied Precursor Forecasting,
Validated Prediction Grading, and 5-W Multi-Angle Deep Reasoning.

100% offline/mock-only: zero outbound HTTP calls and zero exchange orders.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

from aureon.analytics.solar_cme_harmonic_calibrator import run_solar_cme_harmonic_calibration
from aureon.data_feeds.global_feed_audit_and_landscape import (
    build_global_data_feed_audit,
    refresh_open_macro_benchmarks,
)
from aureon.intelligence.narrative_veracity_and_precursor_engine import (
    analyze_news_veracity_and_manipulation,
    forecast_market_implied_event_precursors,
    run_narrative_precursor_and_5w_reasoning,
    update_validated_prediction_ledger,
)
from aureon.strategies.category_probability_calibrator import calibrate_candidate_probability


def _synthetic_yahoo_chart(base_price: float, hours: int = 96, drift: float = 0.002, wave: float = 0.01) -> Dict[str, Any]:
    now_hr = (int(datetime(2026, 12, 15, 18, 0, tzinfo=timezone.utc).timestamp()) // 3600) * 3600
    ts_list: List[int] = []
    closes: List[float] = []
    px = base_price
    for i in range(hours):
        t = now_hr - (hours - 1 - i) * 3600
        step = drift + wave * math.sin(i * 0.45)
        px = max(1.0, px * (1.0 + step))
        ts_list.append(t)
        closes.append(round(px, 4))
    return {
        "chart": {
            "result": [
                {
                    "meta": {"regularMarketPrice": closes[-1], "chartPreviousClose": closes[-2]},
                    "timestamp": ts_list,
                    "indicators": {"quote": [{"close": closes}]},
                }
            ]
        }
    }


def test_solar_cme_harmonic_calibrator_offline_end_to_end(tmp_path: Path):
    base_dt = datetime(2026, 12, 15, 18, 0, tzinfo=timezone.utc)

    kp_rows = [
        {"time_tag": (base_dt - timedelta(hours=3 * i)).strftime("%Y-%m-%dT%H:%M:%S"), "Kp": 5.33 if i % 4 == 0 else 1.67}
        for i in range(32, -1, -1)
    ]
    dst_rows = [
        {"time_tag": (base_dt - timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%S"), "dst": -55 if i % 6 == 0 else -5}
        for i in range(96, -1, -1)
    ]
    flares = [
        {
            "time_tag": (base_dt - timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "begin_time": (base_dt - timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "max_time": (base_dt - timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "max_class": "M2.4",
            "max_xrlong": 2.4e-5,
        },
        {
            "time_tag": (base_dt - timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "begin_time": (base_dt - timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "max_time": (base_dt - timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "max_class": "C5.1",
            "max_xrlong": 5.1e-6,
        },
    ]
    alerts = [
        {
            "product_id": "K05A",
            "issue_datetime": (base_dt - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"),
            "message": "ALERT: Geomagnetic K-index of 5 threshold reached — CME arrival observed",
        }
    ]
    scales = {
        "0": {"DateStamp": "2026-12-15", "TimeStamp": "18:00:00", "R": {"Scale": "1"}, "S": {"Scale": "0"}, "G": {"Scale": "1"}},
        "1": {"R": {"MinorProb": "35", "MajorProb": "5"}, "S": {"Prob": "5"}},
        "2": {"G": {"Scale": "1"}},
    }
    wind = [{"proton_speed": 580.0, "proton_density": 11.2}]
    mag = [{"bz_gsm": -9.5, "bt": 14.0}]
    usgs = {"features": [{"properties": {"mag": 6.1, "place": "Pacific Rim", "tsunami": 0}}]}

    btc_chart = _synthetic_yahoo_chart(90000.0, hours=96, drift=0.001, wave=0.012)
    eth_chart = _synthetic_yahoo_chart(3200.0, hours=96, drift=0.0012, wave=0.015)
    gold_chart = _synthetic_yahoo_chart(3700.0, hours=96, drift=0.0005, wave=0.004)
    silver_chart = _synthetic_yahoo_chart(43.0, hours=96, drift=0.0006, wave=0.006)

    def _mock_get(url: str) -> Any:
        if "noaa-scales" in url:
            return scales
        if "xray-flares" in url:
            return flares
        if "alerts.json" in url:
            return alerts
        if "noaa-planetary-k-index" in url:
            return kp_rows
        if "kyoto-dst" in url:
            return dst_rows
        if "rtsw_wind" in url:
            return wind
        if "rtsw_mag" in url:
            return mag
        if "earthquake.usgs.gov" in url:
            return usgs
        if "BTC-USD" in url:
            return btc_chart
        if "ETH-USD" in url:
            return eth_chart
        if "GC%3DF" in url:
            return gold_chart
        if "SI%3DF" in url:
            return silver_chart
        return None

    res = run_solar_cme_harmonic_calibration(root=tmp_path, force=True, json_getter=_mock_get, persist=True)
    assert res["truth_status"] == "real_derived"
    assert res["generated_values"] is False
    assert res["orders_placed"] == 0
    assert res["solar_cme_regime"] == "CME_STORM_WATCH"
    assert res["live_space_weather_telemetry"]["feeds_live"] == 7
    assert res["harmonic_correlations"]["overall_7d_hourly"]["BTC_ETH"]["corr"] > 0.90
    assert res["harmonic_correlations"]["overall_7d_hourly"]["GOLD_SILVER"]["corr"] > 0.90
    assert res["parallel_backtest_validation"]["total_asset_hours_graded"] >= 300
    b_adj = res["live_probability_field_calibration"]["bucket_probability_adjustments"]
    assert -0.05 <= b_adj["crypto_major"] <= 0.03
    assert (tmp_path / "state" / "aureon_solar_cme_harmonic_calibration.json").is_file()


def test_open_macro_benchmarks_closes_vix_dxy_us10y_gaps():
    def _mock_get(url: str) -> Any:
        if "%5EVIX" in url:
            return {"chart": {"result": [{"meta": {"regularMarketPrice": 24.5, "chartPreviousClose": 21.0}}]}}
        if "DX-Y.NYB" in url:
            return {"chart": {"result": [{"meta": {"regularMarketPrice": 105.4, "chartPreviousClose": 104.8}}]}}
        if "%5ETNX" in url:
            return {"chart": {"result": [{"meta": {"regularMarketPrice": 4.42, "chartPreviousClose": 4.35}}]}}
        return None

    bench = refresh_open_macro_benchmarks(force=True, json_getter=_mock_get)
    assert bench["truth_status"] == "real_observed"
    assert bench["feeds_live"] == 3
    assert bench["vix"] == 24.5
    assert bench["dxy"] == 105.4
    assert bench["us10y_yield"] == 4.42
    assert bench["vix_change_pct"] > 10.0


def test_narrative_veracity_flags_fake_news_and_tape_divergence():
    geo_news = {
        "regional_headlines": [
            {
                "title": "Federal Reserve issues FOMC monetary policy rate statement",
                "feed_id": "fed_official_press",
                "region": "AMERICAS",
                "category": "central_bank_primary",
                "entities": ["Federal Reserve"],
            },
            {
                "title": "Crude oil rallies sharply amid Middle East shipping tensions",
                "feed_id": "bbc_world_geopolitics",
                "region": "GLOBAL",
                "category": "geopolitics",
                "entities": [],
            },
            {
                "title": "Middle East shipping tensions push crude oil prices sharply higher",
                "feed_id": "aljazeera_mena_global",
                "region": "MENA_ENERGY",
                "category": "geopolitics_energy",
                "entities": [],
            },
            {
                "title": "SHOCKING INSIDER RUMOR: Bitcoin could crash to zero tonight!!",
                "feed_id": "cointelegraph_crypto",
                "region": "GLOBAL",
                "category": "crypto_digital_assets",
                "entities": [],
            },
        ]
    }
    # Live BTC tape & orderflow are strongly UP (+3.2%, flow_bias=+0.55) while single rumor screams crash!
    ver = analyze_news_veracity_and_manipulation(
        geo_news=geo_news,
        changes={"BTCUSD": 3.2},
        microstructure={
            "aggregate_flow_bias": 0.55,
            "aggregate_manipulation_risk": 0.62,
            "profiles_by_symbol": {"BTCUSD": {"flow_bias": 0.55, "manipulation_risk": 0.65}},
        },
    )
    assert ver["headlines_audited"] == 4
    assert ver["classification_counts"]["PRIMARY_INSTITUTIONAL"] == 1
    assert ver["classification_counts"]["CORROBORATED_FACTUAL"] >= 2
    assert ver["classification_counts"]["NARRATIVE_MARKET_DIVERGENCE_TRAP"] == 1
    assert ver["flagged_narrative_count"] >= 1
    assert ver["flagged_fake_or_manipulation_narratives"][0]["classification"] == "NARRATIVE_MARKET_DIVERGENCE_TRAP"


def test_precursor_forecaster_prediction_ledger_grading_and_5w_angles(tmp_path: Path):
    prices_t0 = {"BTCUSD": 90000.0, "ETHUSD": 3100.0, "GOLD": 3700.0, "SILVER": 43.0, "OIL_CRUDE": 78.0, "US500": 7000.0}
    changes_t0 = {"BTCUSD": -3.1, "ETHUSD": -4.0, "GOLD": 1.1, "SILVER": 1.6, "OIL_CRUDE": 2.4, "US500": -0.8}
    energy_flow = {"global_pressure": -0.35, "flow_regime": "RISK_OFF_OUTFLOW"}
    macro = {"vix": 26.2, "dxy": 106.0, "dxy_change_pct": 0.45, "us10y_yield": 4.48, "crypto_fear_greed": 12, "oil_change": 2.4, "gold_change": 1.1}
    geo_news = {
        "geopolitical_risk_index": 0.72,
        "regions": {"MENA_ENERGY": {"geo_risk_index": 0.85}, "AMERICAS": {"geo_risk_index": 0.30}},
        "public_entity_mentions": [{"entity": "Federal Reserve", "role": "central_bank", "mentions": 3}],
        "regional_headlines": [
            {"title": "OPEC warns on crude oil strait shipping disruption and sanctions", "feed_id": "oilprice_energy", "region": "MENA_ENERGY", "entities": ["OPEC+"]},
            {"title": "Sanctions threat lifts crude oil amid shipping disruption", "feed_id": "bbc_world_geopolitics", "region": "GLOBAL", "entities": []},
        ],
    }
    climate = {"global_climate_stress_index": 0.42, "energy_heating_cooling_demand_index": 0.50, "hubs_live": 8}
    micro = {"aggregate_flow_bias": -0.32, "aggregate_manipulation_risk": 0.25, "manipulation_alert_count": 0, "institutional_session": {"window": "LONDON_NY_OVERLAP"}, "profiles_by_symbol": {"BTCUSD": {"behavioral_archetype": "TWAP_DISTRIBUTION", "flow_bias": -0.35, "manipulation_risk": 0.25}}}
    obs = {
        "dominant_symbol": "BTCUSD",
        "dominant_action": "SELL",
        "mean_field_coherence": 0.76,
        "by_symbol": {
            "BTCUSD": {"net_collapse_vector": -0.45, "field_coherence": 0.78},
            "ETHUSD": {"net_collapse_vector": -0.50, "field_coherence": 0.75},
            "GOLD": {"net_collapse_vector": 0.35, "field_coherence": 0.72},
            "SILVER": {"net_collapse_vector": 0.40, "field_coherence": 0.70},
        },
    }
    solar_cme = {
        "solar_cme_regime": "QUIET_BASELINE",
        "geomagnetic_stress_index": 0.18,
        "live_space_weather_telemetry": {"current_kp": 2.0, "current_dst_nt": -8.0, "flares_7d_count": 10, "usgs_geophysical_earthquakes": {"available": True, "seismic_hazard_index": 0.2}},
        "parallel_backtest_validation": {"overall_brier_score": 0.22},
        "live_probability_field_calibration": {
            "volatility_buffer_multiplier": 1.0,
            "bucket_probability_adjustments": {"crypto_major": -0.02, "commodity": 0.015},
            "harmonic_bellwether_summary": {"btc_eth_corr_7d": 0.89},
        },
    }

    # Cycle 1 at t=1_000_000 -> records pending predictions and synthesizes 5-W + 5 angles
    res1 = run_narrative_precursor_and_5w_reasoning(
        root=tmp_path,
        prices=prices_t0,
        changes=changes_t0,
        energy_flow=energy_flow,
        macro=macro,
        geo_news=geo_news,
        climate=climate,
        microstructure=micro,
        observer_collapse=obs,
        solar_cme=solar_cme,
        now=1_000_000.0,
        persist=True,
    )
    assert set(res1["five_w_analysis"].keys()) == {"who", "what", "where", "when", "how"}
    angles = res1["all_angles_reasoning"]
    assert len(angles) == 5
    assert abs(sum(a["weight"] for a in angles.values()) - 1.0) < 0.01
    top_ids = [h["hypothesis_id"] for h in res1["market_implied_event_precursors"]["precursor_hypotheses"][:3]]
    assert "ENERGY_SUPPLY_OR_MENA_GEOPOLITICAL_ESCALATION" in top_ids or "MACRO_LIQUIDITY_OR_CENTRAL_BANK_RATE_REPRICING" in top_ids
    assert res1["validated_prediction_summary"]["pending_count"] >= 5

    # Cycle 2 at t=1_002_500 (after horizons elapse) -> real prices move in predicted directions!
    prices_t1 = {"BTCUSD": 88500.0, "ETHUSD": 3010.0, "GOLD": 3745.0, "SILVER": 43.9, "OIL_CRUDE": 79.8, "US500": 6940.0}
    res2 = run_narrative_precursor_and_5w_reasoning(
        root=tmp_path,
        prices=prices_t1,
        changes=changes_t0,
        energy_flow=energy_flow,
        macro=macro,
        geo_news=geo_news,
        climate=climate,
        microstructure=micro,
        observer_collapse=obs,
        solar_cme=solar_cme,
        now=1_002_500.0,
        persist=True,
    )
    vs = res2["validated_prediction_summary"]
    assert vs["total_graded"] >= 5
    assert vs["hit_rate"] is not None and vs["hit_rate"] >= 0.80
    assert vs["brier_score"] is not None and vs["brier_score"] < 0.25
    assert (tmp_path / "state" / "aureon_deep_reasoning_5w_angles.json").is_file()
    assert (tmp_path / "state" / "aureon_validated_prediction_ledger.json").is_file()

    # Check bounded solar + narrative calibration hooks into category_probability_calibrator
    base_cal = calibrate_candidate_probability(symbol="BTCUSD", venue="kraken", side="BUY", raw_confidence=0.65, price=90000.0, bid=89995.0, ask=90005.0, change_pct=2.0)
    guarded_cal = calibrate_candidate_probability(
        symbol="BTCUSD",
        venue="kraken",
        side="BUY",
        raw_confidence=0.65,
        price=90000.0,
        bid=89995.0,
        ask=90005.0,
        change_pct=2.0,
        solar_cme_context={"bucket_probability_adjustments": {"crypto_major": -0.03}},
        narrative_context={"recommended_confidence_delta": -0.04},
    )
    assert guarded_cal["factors"]["solar_cme_adj"] == -0.03
    assert guarded_cal["factors"]["narrative_adj"] == -0.04
    assert guarded_cal["calibrated_probability"] < base_cal["calibrated_probability"]

    # Verify audit includes gap_analysis and new feed categories
    audit = build_global_data_feed_audit(
        root=tmp_path,
        geo_news={"feed_health": [], "geopolitical_risk_index": 0.4, "sentiment": -0.1},
        climate={"truth_status": "real_observed", "hubs_live": 8, "global_climate_stress_index": 0.2, "energy_heating_cooling_demand_index": 0.2},
        solar_cme=solar_cme,
        macro_benchmarks={"vix": 26.2, "dxy": 106.0, "us10y_yield": 4.48},
        deep_reasoning_5w=res2,
        persist=False,
    )
    assert "gap_analysis" in audit
    feed_ids = {f["feed_id"]: f["status"] for f in audit["feeds"]}
    assert feed_ids["yahoo_cboe_vix_volatility"] == "live"
    assert feed_ids["yahoo_dxy_us_dollar_index"] == "live"
    assert feed_ids["yahoo_us10y_treasury_yield"] == "live"
    assert feed_ids["narrative_veracity_precursor_and_5w_reasoning"] == "live"
