"""Regression tests for Global Data Feed Audit, Climate/Geopolitical Landscape,
Microstructure Bot-Pattern & Manipulation Radar, SQLite History Archival, and
5-Wave Substrate Observer Collapse.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from aureon.analytics.microstructure_bot_and_collapse_engine import (
    active_institutional_session_window,
    analyze_symbol_microstructure,
    persist_observations_to_history_sqlite,
    run_substrate_observer_collapse,
)
from aureon.data_feeds.global_feed_audit_and_landscape import (
    CLIMATE_ECONOMY_HUBS,
    build_global_data_feed_audit,
    refresh_climate_and_physical_economy,
    refresh_regional_news_and_geopolitics,
)


def test_regional_news_geopolitics_and_climate_economy_mocked():
    sample_rss = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel>
      <item><title>Federal Reserve warns on tariff war and oil supply crisis as BlackRock ETF sees inflows</title></item>
      <item><title>Severe hurricane and heatwave disrupt Houston energy grid and shipping</title></item>
      <item><title>Bitcoin rally climbs as ECB signals stimulus recovery</title></item>
    </channel></rss>"""

    def fake_rss_get(url: str):
        if "guardian" in url:
            return None  # simulate one unreachable feed
        return sample_rss

    news = refresh_regional_news_and_geopolitics(force=True, http_getter=fake_rss_get)
    assert news["truth_status"] == "real_observed"
    assert news["generated_values"] is False
    assert news["feeds_live"] == news["feeds_total"] - 1
    assert news["geopolitical_risk_index"] > 0.0
    assert news["climate_news_index"] > 0.0
    assert "AMERICAS" in news["regions"]
    assert "EUROPE_UK" in news["regions"]
    assert "APAC" in news["regions"]
    assert "MENA_ENERGY" in news["regions"]
    entities = {e["entity"] for e in news["public_entity_mentions"]}
    assert {"Federal Reserve", "BlackRock", "European Central Bank"} <= entities

    fake_meteo = [
        {"current": {"temperature_2m": h["seasonal_norm_c"] + (12.0 if h["hub"] == "Houston" else 2.0), "wind_speed_10m": 55.0 if h["hub"] == "Singapore" else 12.0, "precipitation": 6.0 if h["hub"] == "London" else 0.0, "weather_code": 95 if h["hub"] == "Houston" else 1}}
        for h in CLIMATE_ECONOMY_HUBS
    ]
    clim = refresh_climate_and_physical_economy(force=True, json_getter=lambda url: fake_meteo)
    assert clim["truth_status"] == "real_observed"
    assert clim["hubs_live"] == len(CLIMATE_ECONOMY_HUBS)
    assert clim["global_climate_stress_index"] > 0.15
    assert clim["energy_heating_cooling_demand_index"] > 0.15


def test_microstructure_detects_spoof_twap_leadlag_and_wash_archetypes():
    session = active_institutional_session_window()

    # 1. Spoof layering trap: giant bid wall on book, but executed tape sells relentlessly
    spoof = analyze_symbol_microstructure(
        symbol="BTCUSD",
        bucket="crypto_major",
        kraken_bids=[(50000.0, 20.0), (49995.0, 1.0)],
        kraken_asks=[(50005.0, 1.0), (50010.0, 1.0)],
        kraken_trades=[{"price": 50000.0, "qty": 0.25, "side": "sell", "ts": 1000.0 + i * 2.0} for i in range(16)],
        binance_bids=[(50000.0, 15.0)],
        binance_asks=[(50005.0, 1.0)],
        binance_trades=[{"price": 49999.0, "qty": 0.25, "side": "sell", "ts": 1000.5 + i * 2.0} for i in range(16)],
        session_window=session,
    )
    assert spoof["behavioral_archetype"] == "SPOOF_LAYERING_TRAP"
    assert spoof["fade_manipulation_recommended"] is True
    assert spoof["forecast_direction"] == "SELL"
    assert spoof["attribution_basis"] == "public_microstructure_and_session_archetype_only"

    # 2. Algorithmic TWAP accumulator: regular 1.0s cadence + identical clip size + buy tape
    twap = analyze_symbol_microstructure(
        symbol="ETHUSD",
        bucket="crypto_major",
        kraken_bids=[(2000.0, 10.0), (1999.0, 10.0)],
        kraken_asks=[(2001.0, 10.0), (2002.0, 10.0)],
        kraken_trades=[{"price": 2001.0 + i * 0.1, "qty": 0.5, "side": "buy", "ts": 2000.0 + i * 1.0} for i in range(20)],
        binance_bids=[(2000.0, 10.0)],
        binance_asks=[(2001.0, 10.0)],
        binance_trades=[],
        session_window=session,
    )
    assert twap["behavioral_archetype"] == "ALGO_TWAP_ACCUMULATOR"
    assert twap["algo_cadence_score"] >= 0.90
    assert twap["clip_clustering_score"] >= 0.90
    assert twap["forecast_direction"] == "BUY"

    # 3. Cross-venue arbitrage sweep: Binance mid leads Kraken mid by +20 bps
    sweep = analyze_symbol_microstructure(
        symbol="SOLUSD",
        bucket="crypto_major",
        kraken_bids=[(100.00, 10.0)],
        kraken_asks=[(100.02, 10.0)],
        kraken_trades=[{"price": 100.01, "qty": 1.0, "side": "buy", "ts": 3000.0 + i} for i in range(6)],
        binance_bids=[(100.20, 10.0)],
        binance_asks=[(100.22, 10.0)],
        binance_trades=[],
        session_window=session,
    )
    assert sweep["behavioral_archetype"] == "CROSS_VENUE_ARBITRAGE_SWEEP"
    assert sweep["cross_venue_lead_lag_bps"] > 15.0
    assert sweep["forecast_direction"] == "BUY"

    # 4. Wash / ping-pong churn: balanced buy/sell repeated clips with zero displacement
    wash_trades = [
        {"price": 1.0000, "qty": 100.0, "side": "buy" if i % 2 == 0 else "sell", "ts": 4000.0 + i * 0.5}
        for i in range(20)
    ]
    wash = analyze_symbol_microstructure(
        symbol="XRPUSD",
        bucket="crypto_major",
        kraken_bids=[(0.9999, 500.0), (0.9998, 500.0)],
        kraken_asks=[(1.0001, 500.0), (1.0002, 500.0)],
        kraken_trades=wash_trades,
        binance_bids=[],
        binance_asks=[],
        binance_trades=[],
        session_window=session,
    )
    assert wash["wash_churn_score"] >= 0.40


def test_observer_collapse_feed_audit_and_sqlite_archival(tmp_path: Path):
    sdir = tmp_path / "state"
    sdir.mkdir(parents=True, exist_ok=True)
    db = sdir / "aureon_global_history.sqlite"
    con = sqlite3.connect(str(db))
    con.executescript(
        """
        CREATE TABLE market_bars (provider TEXT, venue TEXT, symbol TEXT);
        CREATE TABLE market_trades (provider TEXT, venue TEXT, symbol_id TEXT, symbol TEXT, trade_id TEXT PRIMARY KEY, side TEXT, size REAL, price REAL, ts_ms INTEGER, ingested_at_ms INTEGER, raw_json TEXT);
        CREATE TABLE macro_indicators (provider TEXT, series_id TEXT, series_name TEXT, category TEXT, region TEXT, frequency TEXT, units TEXT, observation_date_ms INTEGER, value REAL, ingested_at_ms INTEGER, raw_json TEXT, PRIMARY KEY (provider, series_id, observation_date_ms));
        CREATE TABLE sentiment (source TEXT, sentiment_id TEXT PRIMARY KEY, sentiment_type TEXT, symbol TEXT, value REAL, label TEXT, ts_ms INTEGER, ingested_at_ms INTEGER, raw_json TEXT);
        CREATE TABLE events (source TEXT, event_id TEXT PRIMARY KEY, event_type TEXT, symbol TEXT, venue TEXT, event_ts_ms INTEGER, ingested_at_ms INTEGER, raw_json TEXT);
        CREATE TABLE forecasts (model TEXT, forecast_id TEXT PRIMARY KEY, symbol TEXT, venue TEXT, as_of_ts_ms INTEGER, target_ts_ms INTEGER, ingested_at_ms INTEGER, raw_json TEXT);
        CREATE TABLE account_trades (trade_id TEXT PRIMARY KEY);
        """
    )
    con.commit()
    con.close()

    micro = {
        "truth_status": "real_observed",
        "symbols_profiled": 2,
        "live_trades_analyzed": 40,
        "aggregate_flow_bias": 0.45,
        "aggregate_bot_activity_index": 0.72,
        "aggregate_manipulation_risk": 0.65,
        "manipulation_alert_count": 1,
        "manipulation_alerts": [{"symbol": "BTCUSD", "archetype": "SPOOF_LAYERING_TRAP", "manipulation_risk": 0.65, "forecast_direction": "SELL", "fade_recommended": True}],
        "profiles_by_symbol": {
            "BTCUSD": {"symbol": "BTCUSD", "flow_bias": -0.70, "manipulation_risk": 0.65, "behavioral_archetype": "SPOOF_LAYERING_TRAP", "fade_manipulation_recommended": True},
            "ETHUSD": {"symbol": "ETHUSD", "flow_bias": 0.80, "manipulation_risk": 0.10, "behavioral_archetype": "ALGO_TWAP_ACCUMULATOR", "fade_manipulation_recommended": False},
        },
    }
    energy_flow = {"global_pressure": 0.45, "buckets": {"crypto_major": {"pressure": 0.55}, "commodity": {"pressure": 0.35}}}
    geo_news = {"truth_status": "real_observed", "geopolitical_risk_index": 0.55, "geopolitical_regime": "ELEVATED_GEOPOLITICAL_WATCH", "sentiment": 0.30, "headline_count": 30, "regions": {"GLOBAL": {"sentiment": 0.3}}, "feed_health": [{"id": "bbc_world", "region": "GLOBAL", "category": "geopolitics", "status": "live", "headlines": 10}]}
    climate = {"truth_status": "real_observed", "hubs_live": 8, "global_climate_stress_index": 0.42, "energy_heating_cooling_demand_index": 0.48, "climate_economy_regime": "ELEVATED_WEATHER_DEMAND"}

    collapse = run_substrate_observer_collapse(
        root=tmp_path,
        hnc_gamma=0.78,
        lyra_score=0.72,
        seer_score=0.70,
        energy_flow=energy_flow,
        microstructure=micro,
        geo_news=geo_news,
        climate=climate,
        prob_matrix={"top_calibrated_opportunities": [{"symbol": "ETHUSD", "side": "BUY", "net_profit_probability": 0.80}]},
        equity_pressure={"energy_pressure_index": 0.80, "goal_urgency_multiplier": 1.18},
        persist=True,
    )
    assert collapse["assets_collapsed"] == 10
    assert collapse["by_symbol"]["BTCUSD"]["action"] == "FADE_TRAP_SELL"
    assert collapse["by_symbol"]["ETHUSD"]["action"] in {"BUY", "STRONG_BUY"}

    ins = persist_observations_to_history_sqlite(
        db_path=db,
        trades=[{"venue": "KRAKEN", "symbol": "XBTUSD", "trade_id": "t1", "side": "buy", "qty": 0.1, "price": 50000.0, "ts": 1700000000.0}],
        macro={"crypto_fear_greed": 12, "btc_dominance_pct": 54.8},
        geo_news=geo_news,
        climate=climate,
        microstructure=micro,
        observer_collapse=collapse,
    )
    assert ins["inserted_trades"] == 1
    assert ins["inserted_macro"] >= 4
    assert ins["inserted_sentiment"] == 1
    assert ins["inserted_events"] == 1
    assert ins["inserted_forecasts"] >= 1

    audit = build_global_data_feed_audit(
        root=tmp_path,
        geo_news=geo_news,
        climate=climate,
        microstructure=micro,
        observer_collapse=collapse,
        persist=True,
    )
    assert audit["generated_values"] is False
    assert audit["orders_placed"] == 0
    assert audit["summary"]["categories_covered"] == 8
    assert (tmp_path / "state" / "aureon_global_data_feed_audit.json").is_file()
    assert (tmp_path / "state" / "aureon_climate_geopolitical_landscape.json").is_file()
