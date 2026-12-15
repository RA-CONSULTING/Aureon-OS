"""Mock-only tests for the unified global energy flow ledger, probability backtester,
energy-aware calibration, emotional ingestion awareness, and reasoning sources.

Zero network access; all state lives in pytest tmp dirs.
"""

from __future__ import annotations

import json
from pathlib import Path

from aureon.core.organism_reasoning import build_market_taxonomy_reasoning_sources
from aureon.data_feeds.asset_pair_taxonomy import classify_instrument, taxonomy_bucket
from aureon.data_feeds.global_energy_flow_ledger import (
    compute_global_energy_flow,
    update_global_energy_flow,
)
from aureon.strategies.category_probability_calibrator import (
    build_calibrated_probability_matrix,
    calibrate_candidate_probability,
)
from aureon.strategies.unified_probability_backtester import (
    grade_matured_forecasts,
    load_history_validation_scores,
    record_forecasts,
    run_unified_backtest_cycle,
)


def _row(venue, pair, price, chg, vol, base="", quote="", bid=0.0, ask=0.0):
    return {
        "exchange": venue,
        "pair": pair,
        "base": base,
        "quote": quote,
        "price": price,
        "bid": bid,
        "ask": ask,
        "change24h": chg,
        "volume": vol,
    }


def _synthetic_cache() -> dict:
    rows = {
        "kraken:EURUSD": _row("kraken", "EURUSD", 1.10, 0.2, 1_000_000, "EUR", "USD", 1.0999, 1.1001),
        "kraken:BTCUSD": _row("kraken", "BTCUSD", 50_000.0, 3.0, 2_000_000_000.0, "BTC", "USD", 49_995.0, 50_005.0),
        "kraken:ETHEUR": _row("kraken", "ETHEUR", 2_000.0, -2.0, 1_000.0, "ETH", "EUR", 1_999.0, 2_001.0),
        "kraken:USDCUSD": _row("kraken", "USDCUSD", 1.0001, 0.0, 5_000_000.0, "USDC", "USD", 1.0, 1.0002),
        "kraken:PEPEUSD": _row("kraken", "PEPEUSD", 0.00001, 12.0, 10_000_000_000.0, "PEPE", "USD"),
        "binance:BTCUSDT": _row("binance", "BTCUSDT", 50_010.0, 2.5, 3_000_000_000.0, "BTC", "USDT", 50_000.0, 50_020.0),
        "binance:SOLBTC": _row("binance", "SOLBTC", 0.003, -1.0, 10_000.0, "SOL", "BTC"),
        "binance:FETUSDT": _row("binance", "FETUSDT", 1.5, -6.0, 2_000_000.0, "FET", "USDT"),
        "capital:GOLD": _row("capital", "GOLD", 2_400.0, 0.8, 24_000.0, "GOLD", "USD"),
        "capital:US100": _row("capital", "US100", 20_000.0, -0.5, 200_000.0, "US100", "USD"),
    }
    # Bare keys duplicate venue:pair rows in production unified_prices.json; they must be ignored.
    rows["BTCUSD"] = rows["kraken:BTCUSD"]
    rows["GOLD"] = rows["capital:GOLD"]
    return rows


def test_energy_flow_usd_normalization_reservoir_and_no_synthetic_volume():
    snap = compute_global_energy_flow(_synthetic_cache(), now=1_000_000.0)

    assert snap["instrument_count"] == 10  # bare keys ignored
    assert snap["zero_http_calls"] is True and snap["orders_placed"] == 0
    # USDCUSD is a stable peg -> reservoir only
    assert snap["stablecoin_reservoir"]["pair_count"] == 1
    assert snap["stablecoin_reservoir"]["energy_usd"] > 4_000_000
    assert "stablecoin" not in snap["buckets"]
    # Capital volume is synthetic -> never counted as energy
    assert snap["venues"]["capital"]["energy_usd"] == 0.0
    assert snap["volume_unavailable_instruments"] == 2
    # EUR quote normalized with EURUSD rate: 1000 * 1.10 = 1100 (ETHEUR)
    eth_rows = [c for c in snap["top_energy_carriers"] if c["pair"] == "ETHEUR"]
    assert eth_rows and abs(eth_rows[0]["energy_usd"] - 1_100.0) < 1e-6
    # BTC quote normalized with kraken BTCUSD price: 10000 * 50000 = 5e8 (SOLBTC)
    sol_rows = [c for c in snap["top_energy_carriers"] if c["pair"] == "SOLBTC"]
    assert sol_rows and abs(sol_rows[0]["energy_usd"] - 500_000_000.0) < 1e-3
    # Pressure signs
    assert snap["buckets"]["memecoin"]["pressure"] > 0
    assert snap["buckets"]["crypto_ai_depin"]["pressure"] < 0
    assert snap["flow_regime"] in {"LAMINAR", "TRANSITIONAL", "TURBULENT"}
    # Aggregates only: no trade IDs, no firm/bot attribution
    for carrier in snap["top_energy_carriers"]:
        assert not any(("trade" in k) or ("firm" in k) or ("bot" in k) for k in carrier)


def test_energy_flow_share_delta_kinetic_and_history_trimming(tmp_path: Path):
    cache = _synthetic_cache()
    first = update_global_energy_flow(cache, state_dir=tmp_path, now=1_000.0, min_history_interval_s=20.0, max_history_lines=4)
    assert "price_memory" not in first
    latest = json.loads((tmp_path / "global_energy_flow.json").read_text(encoding="utf-8"))
    assert "price_memory" in latest and latest["price_memory"]["kraken:BTCUSD"] == 50_000.0

    # Move prices and shift memecoin volume
    cache2 = json.loads(json.dumps(cache))
    cache2["kraken:BTCUSD"]["price"] = 50_500.0
    cache2["binance:BTCUSDT"]["price"] = 50_510.0
    cache2["kraken:PEPEUSD"]["volume"] = 40_000_000_000.0
    second = update_global_energy_flow(cache2, state_dir=tmp_path, now=1_030.0, min_history_interval_s=20.0, max_history_lines=4)
    assert second["kinetic"]["instruments_compared"] > 0
    assert second["kinetic"]["interval_sec"] == 30.0
    assert second["buckets"]["crypto_major"]["kinetic_move_pct"] > 0
    assert second["buckets"]["memecoin"]["share_delta"] > 0
    assert second["rotation"]["rotation_intensity"] > 0
    assert second["rotation"]["dominant_inflow_bucket"] is not None

    hist_path = tmp_path / "global_energy_flow_history.jsonl"
    assert len(hist_path.read_text(encoding="utf-8").splitlines()) == 2
    # Below the min interval -> no new line
    update_global_energy_flow(cache2, state_dir=tmp_path, now=1_035.0, min_history_interval_s=20.0, max_history_lines=4)
    assert len(hist_path.read_text(encoding="utf-8").splitlines()) == 2
    # Many appends -> trimmed back to max_history_lines once headroom exceeded
    t = 1_035.0
    for _ in range(10):
        t += 25.0
        update_global_energy_flow(cache2, state_dir=tmp_path, now=t, min_history_interval_s=20.0, max_history_lines=4)
    lines = hist_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 5
    row = json.loads(lines[-1])
    assert set(row) >= {"t", "total_energy_usd", "net_flow_usd", "pressure", "regime", "buckets"}


def test_backtester_record_grade_brier_smoothing_and_expiry(tmp_path: Path):
    cache = {
        "kraken:BTCUSD": {"price": 100.0},
        "binance:FETUSDT": {"price": 10.0},
        "kraken:GONEUSD": {"price": 5.0},
    }
    matrix = {
        "top_calibrated_opportunities": [
            {"symbol": "BTCUSD", "venue": "kraken", "side": "BUY", "actionable": True, "asset_category": "crypto",
             "sub_category": "crypto_major", "net_profit_probability": 0.7, "calibrated_probability": 0.72,
             "break_even_move_pct": 0.5},
            {"symbol": "FETUSDT", "venue": "binance", "side": "SELL", "actionable": False, "asset_category": "crypto",
             "sub_category": "crypto_ai_depin", "net_profit_probability": 0.4, "calibrated_probability": 0.45,
             "break_even_move_pct": 0.5},
            {"symbol": "GONEUSD", "venue": "kraken", "side": "BUY", "actionable": False, "asset_category": "crypto",
             "sub_category": "crypto_altcoin", "net_profit_probability": 0.5, "calibrated_probability": 0.5,
             "break_even_move_pct": 0.5},
            {"symbol": "USDCUSD", "venue": "kraken", "side": "BUY", "actionable": True, "pair_archetype": "stable_peg_pair",
             "directional_tradable": False, "net_profit_probability": 0.9},
        ]
    }
    assert record_forecasts(matrix, cache, state_dir=tmp_path, now=0.0, horizon_sec=900) == 3
    # Pending dedupe by venue:pair:side
    assert record_forecasts(matrix, cache, state_dir=tmp_path, now=10.0, horizon_sec=900) == 0

    # Not matured yet
    early = grade_matured_forecasts(cache, state_dir=tmp_path, now=100.0)
    assert early["total_graded"] == 0 and early["truth_status"] == "warming_up" and early["pending_count"] == 3

    later_cache = {"kraken:BTCUSD": {"price": 101.0}, "binance:FETUSDT": {"price": 10.02}}
    graded = grade_matured_forecasts(later_cache, state_dir=tmp_path, now=1_000.0)
    assert graded["total_graded"] == 2
    assert graded["pending_count"] == 1  # GONEUSD missing price but not yet 3x horizon
    btc = graded["per_bucket"]["crypto_major"]
    assert btc["hits"] == 1 and btc["hit_rate"] == 1.0
    assert abs(btc["brier"] - (0.7 - 1.0) ** 2) < 1e-4
    assert abs(btc["smoothed_score"] - (1 + 5) / (1 + 10)) < 1e-4
    fet = graded["per_bucket"]["crypto_ai_depin"]  # SELL but price rose -> miss, direction miss
    assert fet["hits"] == 0 and fet["direction_hit_rate"] == 0.0
    assert abs(fet["brier"] - 0.16) < 1e-4
    assert graded["truth_status"] == "real_derived"

    expired = grade_matured_forecasts(later_cache, state_dir=tmp_path, now=3_000.0)
    assert expired["pending_count"] == 0 and expired["expired_no_price_count"] == 1

    scores = load_history_validation_scores(tmp_path)
    assert scores["crypto_major"] > 0.5 > scores["crypto_ai_depin"]

    summary = run_unified_backtest_cycle(matrix, later_cache, state_dir=tmp_path, now=4_000.0)
    assert summary["recorded_this_cycle"] == 2
    assert (tmp_path / "unified_probability_backtest.json").is_file()


def test_calibrator_energy_pressure_and_history_scores():
    tax = classify_instrument("SOLUSD", venue="kraken")
    common = dict(symbol="SOLUSD", venue="kraken", side="BUY", raw_confidence=0.6, change_pct=4.0,
                  price=150.0, bid=149.95, ask=150.05, taxonomy=tax)
    base = calibrate_candidate_probability(**common)
    up = calibrate_candidate_probability(**common, energy_flow_context={"bucket_pressure": 0.6})
    down = calibrate_candidate_probability(**common, energy_flow_context={"bucket_pressure": -0.6})
    assert base["factors"]["energy_adj"] == 0.0
    assert up["calibrated_probability"] > base["calibrated_probability"] > down["calibrated_probability"]
    sell_down = calibrate_candidate_probability(**{**common, "side": "SELL"}, energy_flow_context={"bucket_pressure": -0.6})
    assert sell_down["factors"]["energy_adj"] > 0

    cache = {"kraken:SOLUSD": {"exchange": "kraken", "pair": "SOLUSD", "price": 150.0, "bid": 149.95, "ask": 150.05,
                               "change24h": 1.0, "volume": 1e6}}
    bucket = taxonomy_bucket(tax)
    neutral = build_calibrated_probability_matrix(cache)
    boosted = build_calibrated_probability_matrix(
        cache,
        history_scores={bucket: 0.9},
        energy_flow={"buckets": {bucket: {"pressure": 0.5}}},
    )
    n_row = neutral["top_calibrated_opportunities"][0]
    b_row = boosted["top_calibrated_opportunities"][0]
    assert b_row["factors"]["history_adj"] > 0 and b_row["factors"]["energy_adj"] > 0
    assert b_row["calibrated_probability"] > n_row["calibrated_probability"]
    assert boosted["bucket_top_opportunities"]


def _seed_minimal(root: Path) -> None:
    (root / "state").mkdir(parents=True, exist_ok=True)
    (root / "state" / "aureon_metacognition_state.json").write_text(json.dumps({"seer": {"unified_score": 0.7}}), encoding="utf-8")


def test_emotional_architecture_consumes_all_ingestion_layers(tmp_path: Path):
    from aureon.intelligence.emotional_cognitive_architecture import evaluate_emotional_cognitive_architecture

    minimal_root = tmp_path / "minimal"
    full_root = tmp_path / "full"
    _seed_minimal(minimal_root)
    _seed_minimal(full_root)

    snap = compute_global_energy_flow(_synthetic_cache(), now=1_000_000.0)
    snap["global_pressure"] = -0.8
    (full_root / "state" / "global_energy_flow.json").write_text(json.dumps(snap), encoding="utf-8")
    (full_root / "state" / "aureon_category_correlation_matrix.json").write_text(
        json.dumps({"correlation_regime": "SYNCHRONIZED_RISK_OFF", "memecoin_froth_alert": False}), encoding="utf-8"
    )
    (full_root / "state" / "aureon_asset_taxonomy_and_pricing.json").write_text(
        json.dumps({
            "taxonomy_summary": {"stablecoin_peg_health": {"status": "DEPEG_STRESS", "max_peg_deviation_bps": 80}},
            "calibrated_probability_matrix": {"actionable_pairs": 5, "evaluated_directional_pairs": 50},
        }),
        encoding="utf-8",
    )
    (full_root / "state" / "unified_probability_backtest.json").write_text(
        json.dumps({"total_graded": 40, "hit_rate": 0.3, "truth_status": "real_derived"}), encoding="utf-8"
    )

    minimal = evaluate_emotional_cognitive_architecture(root=minimal_root, reflect_subfields=False, persist=False)
    full = evaluate_emotional_cognitive_architecture(root=full_root, reflect_subfields=False, persist=False)

    assert minimal["market_structure_awareness"]["unified_available"] is False
    msa = full["market_structure_awareness"]
    assert msa["unified_available"] is True
    assert msa["correlation_regime"] == "SYNCHRONIZED_RISK_OFF"
    assert msa["backtest_graded"] == 40
    layers = {layer["layer"]: layer for layer in full["data_ingestion_awareness"]}
    assert len(layers) == 21
    assert "equity_energy_pressure" in layers
    assert "global_data_feed_audit" in layers
    assert "climate_geopolitical_landscape" in layers
    assert "microstructure_bot_radar" in layers
    assert "observer_collapse_matrix" in layers
    assert "solar_cme_harmonic_calibration" in layers
    assert "deep_reasoning_5w_angles" in layers
    assert "validated_prediction_ledger" in layers
    assert "data_packet_encyclopedia" in layers
    assert "institutional_gap_closer" in layers
    assert layers["global_energy_flow"]["fresh"] is True
    assert layers["unified_probability_backtest"]["fresh"] is True
    assert full["emotional_spectrum"]["fear"]["intensity"] > minimal["emotional_spectrum"]["fear"]["intensity"]
    assert "global_energy_flow.global_pressure" in full["emotional_spectrum"]["fear"]["provenance"]
    assert "unified_backtest.hit_rate" in full["emotional_spectrum"]["guilt"]["provenance"]
    assert full["orders_placed"] == 0


def test_reasoning_sources_include_energy_and_backtest_when_present(tmp_path: Path):
    (tmp_path / "state").mkdir(parents=True)
    assert "ENERGY" not in build_market_taxonomy_reasoning_sources(tmp_path)
    snap = compute_global_energy_flow(_synthetic_cache(), now=1_000_000.0)
    (tmp_path / "state" / "global_energy_flow.json").write_text(json.dumps(snap), encoding="utf-8")
    (tmp_path / "state" / "unified_probability_backtest.json").write_text(
        json.dumps({"total_graded": 3, "hit_rate": 0.66, "per_bucket": {"crypto_major": {"smoothed_score": 0.55}}}),
        encoding="utf-8",
    )
    sources = build_market_taxonomy_reasoning_sources(tmp_path)
    assert "ENERGY" in sources and "regime=" in sources["ENERGY"]
    assert "BACKTEST" in sources and "graded=3" in sources["BACKTEST"]
