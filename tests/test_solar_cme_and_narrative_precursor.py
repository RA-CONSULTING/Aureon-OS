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


def test_data_packet_encyclopedia_cross_phase_and_bus(tmp_path: Path):
    from aureon.data_feeds.aureon_data_packet_encyclopedia import (
        build_data_packet_encyclopedia,
        compute_cross_phase_correlations,
        refresh_extended_observatory_and_market_feeds,
    )

    # Seed mock exchange ws_cache & state files
    (tmp_path / "ws_cache").mkdir(parents=True, exist_ok=True)
    (tmp_path / "state").mkdir(parents=True, exist_ok=True)
    (tmp_path / "ws_cache" / "unified_prices.json").write_text(
        json.dumps(
            {
                "ticker_cache": {
                    "kraken:BTCUSD": {"exchange": "kraken", "pair": "BTCUSD", "quote": "USD", "price": 90000.0, "change24h": 2.4},
                    "binance:ETHUSDT": {"exchange": "binance", "pair": "ETHUSDT", "quote": "USDT", "price": 3200.0, "change24h": 1.8},
                    "alpaca:AAPL": {"exchange": "alpaca", "pair": "AAPL", "quote": "USD", "price": 230.0, "change24h": 0.9},
                }
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "ws_cache" / "capital_monitor.json").write_text(
        json.dumps({"tickers": {"GOLD": {"price": 3710.0, "change_pct": 1.2, "asset_class": "commodity"}}}),
        encoding="utf-8",
    )
    (tmp_path / "state" / "global_financial_state.json").write_text(
        json.dumps({"last_snapshot": {"vix": 22.0, "dxy": 105.5, "us10y_yield": 4.82, "crypto_fear_greed": 25, "risk_on_off": "RISK_OFF"}}),
        encoding="utf-8",
    )

    def _mock_ext(url: str) -> Any:
        if "solar_regions" in url:
            return [{"observed_date": "2026-12-15", "region": 4587, "location": "S03W10", "mag_class": "Beta", "area": 120, "m_flare_probability": 25, "x_flare_probability": 5}]
        if "f107_cm_flux" in url:
            return [{"time_tag": "2026-12-15T17:00:00", "flux": 142.0}]
        if "integral-protons" in url:
            return [{"energy": ">=10 MeV", "flux": 0.42}, {"energy": ">=1 MeV", "flux": 12.5}]
        if "enlil_time_series" in url:
            return [{"time_tag": "2026-12-19T12:00:00", "earth_particles_per_cm3": 14.5, "v_r": 620.0}]
        if "frankfurter" in url:
            return {"base": "USD", "date": "2026-12-15", "rates": {"EUR": 0.92, "GBP": 0.78, "JPY": 152.0}}
        if "fees/recommended" in url:
            return {"fastestFee": 5, "halfHourFee": 3, "hourFee": 2, "economyFee": 1}
        if "mining/hashrate" in url:
            return {"hashrates": [{"avgHashrate": 980e18}]}
        if "llama.fi" in url:
            return [{"name": "Ethereum", "tvl": 65e9}, {"name": "Solana", "tvl": 12e9}]
        if "premiumIndex" in url:
            return {"symbol": "BTCUSDT", "markPrice": "90010", "indexPrice": "90000", "lastFundingRate": "0.0001"}
        if "deribit.com" in url:
            return {"result": {"data": [[1797102000000, 62.0, 63.0, 61.5, 62.4]]}}
        if "finance.yahoo.com" in url:
            px = 4.30 if "%5EIRX" in url else 75.0
            return {"chart": {"result": [{"meta": {"regularMarketPrice": px, "chartPreviousClose": px * 0.99, "currency": "USD"}}]}}
        return None

    ext = refresh_extended_observatory_and_market_feeds(force=True, json_getter=_mock_ext, now=1_797_300_000.0)
    assert ext["solar_observatories"]["f107_solar_radio_flux_sfu"] == 142.0
    assert ext["solar_observatories"]["enlil_peak_wind_km_s"] == 620.0
    assert ext["ecb_sovereign_fx"]["currencies_count"] == 3
    assert ext["onchain_and_defi"]["btc_hashrate_eh_s"] == 980.0
    assert ext["crypto_derivatives_and_vol"]["deribit_btc_dvol_iv"] == 62.4

    enc = build_data_packet_encyclopedia(
        root=tmp_path,
        geo_news={"feeds_live": 13, "headline_count": 130, "geopolitical_risk_index": 0.45, "sentiment": -0.1},
        climate={"hubs_live": 8, "global_climate_stress_index": 0.25, "energy_heating_cooling_demand_index": 0.30, "climate_economy_regime": "BENIGN_PHYSICAL_CLIMATE"},
        microstructure={"symbols_profiled": 6, "live_trades_analyzed": 480, "aggregate_flow_bias": 0.2, "manipulation_alert_count": 0},
        observer_collapse={"dominant_symbol": "BTCUSD", "dominant_action": "BUY", "mean_field_coherence": 0.72},
        solar_cme={"solar_cme_regime": "QUIET_BASELINE", "geomagnetic_stress_index": 0.20, "live_space_weather_telemetry": {"feeds_live": 7, "current_kp": 2.0, "usgs_geophysical_earthquakes": {"available": True, "count_24h": 12, "max_magnitude": 5.2, "seismic_hazard_index": 0.2}}},
        deep_reasoning_5w={"synthesized_verdict": {"dominant_angle": "bull_expansion_angle"}, "narrative_veracity_and_manipulation": {"mean_veracity_score": 0.85, "flagged_narrative_count": 1}},
        extended_feeds=ext,
        publish_bus=False,
        persist=True,
        now=1_797_300_000.0,
    )
    assert enc["generated_values"] is False
    assert enc["orders_placed"] == 0
    assert enc["summary"]["domains_covered"] == 10
    assert enc["summary"]["live_data_packets"] >= 16
    assert enc["summary"]["yield_curve_10y_3m_spread"] == 0.52
    assert 0.0 <= enc["cross_phase_correlations"]["kuramoto_order_parameter_R"] <= 1.0
    assert enc["gaps_and_remediation_roadmap"]["open_and_configured_coverage_pct"] >= 80.0
    assert (tmp_path / "state" / "aureon_data_packet_encyclopedia.json").is_file()
    assert (tmp_path / "frontend" / "public" / "aureon_data_packet_encyclopedia.json").is_file()

    # Check exact Kuramoto in-phase (R=1.0) vs exact anti-phase (R=0.0) math
    locked = compute_cross_phase_correlations({"A": {"theta_rad": 0.0}, "B": {"theta_rad": 0.0}}, {})
    anti = compute_cross_phase_correlations({"A": {"theta_rad": 0.0}, "B": {"theta_rad": math.pi}}, {})
    assert locked["kuramoto_order_parameter_R"] == 1.0
    assert anti["kuramoto_order_parameter_R"] == 0.0


def test_institutional_observatory_gap_closer_all_7_stacks_offline(tmp_path: Path):
    from aureon.data_feeds.aureon_institutional_observatory_gap_closer import (
        refresh_institutional_and_observatory_gap_closer,
    )
    from aureon.data_feeds.aureon_data_packet_encyclopedia import build_data_packet_encyclopedia

    (tmp_path / ".env").write_text("NASA_API_KEY=TEST_OFFLINE_KEY\n", encoding="utf-8")

    def _mock_get(url: str):
        if "api.nasa.gov/DONKI/CME" in url:
            return 200, json.dumps([{"activityID": "CME-1", "startTime": "2026-12-15T12:00Z", "cmeAnalyses": [{"speed": 910, "halfAngle": 45, "enlilList": [{"isEarthGB": True}]}], "note": "Earth-directed"}]).encode()
        if "api.nasa.gov/DONKI/GST" in url:
            return 200, b"[]"
        if "cmecat.txt" in url:
            return 200, b":Issued: Tue Dec 15 19:54:54 2026\n0001 | 2026/12/15 12:00 | 05 | 120 | 45 | 850 | II\n"
        if "rates/all/latest.json" in url:
            return 200, json.dumps({"refRates": [{"type": "SOFR", "percentRate": 4.14, "effectiveDate": "2026-12-14"}, {"type": "EFFR", "percentRate": 4.14}]}).encode()
        if "soma/summary.json" in url:
            return 200, json.dumps({"soma": {"summary": [{"asOfDate": "2026-12-02", "total": "6350000000000"}, {"asOfDate": "2026-12-09", "total": "6365000000000"}]}}).encode()
        if "reverserepo" in url:
            return 200, json.dumps({"repo": {"operations": [{"operationType": "Reverse Repo", "operationDate": "2026-12-15", "totalAmtAccepted": 500000000}]}}).encode()
        if "operating_cash_balance" in url:
            return 200, json.dumps({"data": [{"record_date": "2026-12-11", "account_type": "Treasury General Account (TGA) Closing Balance", "open_today_bal": "800000"}]}).encode()
        if "debt_to_penny" in url:
            return 200, json.dumps({"data": [{"record_date": "2026-12-11", "tot_pub_debt_out_amt": "40808000000000"}, {"record_date": "2026-12-10", "tot_pub_debt_out_amt": "40806000000000"}]}).encode()
        if "FinFutWk.txt" in url:
            row = ['"BITCOIN - CHICAGO MERCANTILE EXCHANGE"', "261208", "2026-12-08", "0", "CME", "0", "0", "20000", "1000", "2000", "0", "8000", "2000", "0", "5000", "4000"]
            return 200, (",".join(row) + "\n").encode()
        if "deafut.txt" in url:
            row = ['"GOLD - COMMODITY EXCHANGE INC."', "261208", "2026-12-08", "0", "CMX", "0", "0", "350000", "210000", "50000", "0", "50000", "230000", "0"]
            return 200, (",".join(row) + "\n").encode()
        if "get_book_summary_by_currency" in url:
            return 200, json.dumps({"result": [{"instrument_name": "BTC-27DEC26-90000-C", "open_interest": 100.0, "volume": 10.0}, {"instrument_name": "BTC-27DEC26-80000-P", "open_interest": 80.0, "volume": 8.0}]}).encode()
        if "openInterest" in url:
            return 200, json.dumps({"openInterest": "110000.0"}).encode()
        if "topLongShortPositionRatio" in url:
            return 200, json.dumps([{"longShortRatio": "1.85", "longAccount": "0.65"}]).encode()
        if "takerlongshortRatio" in url:
            return 200, json.dumps([{"buySellRatio": "1.12"}]).encode()
        if "stablecoins.llama.fi" in url:
            return 200, json.dumps({"peggedAssets": [{"symbol": "USDT", "circulating": {"peggedUSD": 172e9}, "circulatingPrevDay": {"peggedUSD": 171.9e9}, "circulatingPrevWeek": {"peggedUSD": 171.0e9}}]}).encode()
        if "api.etherscan.io" in url:
            return 200, json.dumps({"status": "1", "result": {"LastBlock": "26638253", "SafeGasPrice": "0.16", "ProposeGasPrice": "1.0"}}).encode()
        if "finance.yahoo.com" in url:
            px = 25.0 if "VIX9D" in url else (24.0 if "%5EVIX?" in url else (25.2 if "VIX3M" in url else (144.0 if "SKEW" in url else (76.0 if "/HYG" in url else (104.0 if "/LQD" in url else 11.5)))))
            return 200, json.dumps({"chart": {"result": [{"meta": {"regularMarketPrice": px, "chartPreviousClose": px * 0.99}}]}}).encode()
        if "gdacs.org" in url:
            return 200, b"<rss><channel><item><title>Red Tropical Cyclone alert in Indian Ocean</title></item><item><title>Orange Flood alert in Europe</title></item></channel></rss>"
        if "getElevatedVolcanoes" in url:
            return 200, json.dumps([{"volcano_name": "Kilauea", "obs_abbr": "hvo", "alert_level": "WATCH", "color_code": "ORANGE"}]).encode()
        return 404, b""

    res = refresh_institutional_and_observatory_gap_closer(
        root=tmp_path, force=True, http_getter=_mock_get, persist=True, now=1_797_300_000.0
    )
    assert res["stacks_live"] == 7
    assert res["stacks_total"] == 7
    assert res["coverage_ratio"] == 1.0
    assert res["orders_placed"] == 0
    assert res["generated_values"] is False
    assert res["nasa_donki_and_sidc_cme"]["nasa_donki_earth_directed_count"] == 1
    assert res["fed_treasury_net_liquidity"]["fed_net_liquidity_trillion_usd"] == 5.5645
    assert res["cftc_institutional_cot"]["contracts_tracked"] == 2
    assert res["options_and_futures_depth"]["deribit_btc_options"]["put_call_oi_ratio"] == 0.8
    assert res["onchain_stablecoins_and_eth_gas"]["eth_mainnet_gas_gwei"] == 1.0
    assert res["equity_vol_curve_credit_shipping"]["vix_term_structure_regime"] == "FLAT_CAUTION"
    assert res["gdacs_disasters_and_usgs_volcanoes"]["gdacs_red_alert_count"] == 1
    assert (tmp_path / "state" / "aureon_institutional_gap_closer.json").is_file()

    # Verify all 7 new packets appear live inside the Encyclopedia (26 total packets when all inputs present)
    enc = build_data_packet_encyclopedia(
        root=tmp_path,
        gap_closer=res,
        extended_feeds={"solar_observatories": {}, "ecb_sovereign_fx": {"status": "live", "currencies_count": 29}, "onchain_and_defi": {"btc_mempool_status": "live", "defi_status": "live", "defi_total_tvl_usd": 58e9}, "crypto_derivatives_and_vol": {"binance_perp_btc": {"status": "live"}, "deribit_btc_dvol_iv": 70.0}, "macro_commodities_and_curve": {"copper_industrial": {"status": "live", "price": 5.3}}},
        publish_bus=False,
        persist=False,
    )
    assert enc["summary"]["total_data_packets_cataloged"] == 26
    assert enc["summary"]["fed_net_liquidity_trillion_usd"] == 5.5645
    assert enc["summary"]["btc_put_call_oi_ratio"] == 0.8


