"""Unit tests for canonical asset/pair taxonomy, dead-pair filtering, pricing structure,
cross-category correlation matrix, probability calibration, spot+margin dynamic sizing,
and organism reasoning source integration.
"""

from __future__ import annotations

import json
import time

from aureon.analytics.cross_asset_correlator import CrossAssetCorrelator
from aureon.core.organism_reasoning import build_market_taxonomy_reasoning_sources
from aureon.data_feeds.asset_pair_taxonomy import (
    classify_asset,
    classify_instrument,
    compute_pair_pricing_structure,
    is_active_binance_ticker_row,
    split_exchange_pair,
    summarize_substrate_taxonomy,
)
from aureon.data_feeds.ws_market_data_feeder import _extract_prices_and_tickers
from aureon.strategies.category_probability_calibrator import (
    build_calibrated_probability_matrix,
    calibrate_candidate_probability,
)
from aureon.trading.dynamic_margin_sizer import (
    DynamicMarginConfig,
    DynamicMarginSizer,
    MarginCapitalSnapshot,
)
from aureon.trading.unified_margin_brain import UnifiedMarginDecisionBrain


def test_longest_first_quote_splitting_eliminates_phantom_bases():
    assert split_exchange_pair("BTCTUSD", "binance") == ("BTC", "TUSD")
    assert split_exchange_pair("BTCFDUSD", "binance") == ("BTC", "FDUSD")
    assert split_exchange_pair("ETHBUSD", "binance") == ("ETH", "BUSD")
    assert split_exchange_pair("ZGBPZUSD", "kraken") == ("GBP", "USD")
    assert split_exchange_pair("XXBTZGBP", "kraken") == ("BTC", "GBP")
    assert split_exchange_pair("XETHZUSD", "kraken") == ("ETH", "USD")
    assert split_exchange_pair("PAXGUSD", "kraken") == ("PAXG", "USD")
    assert split_exchange_pair("XAUTUSD", "kraken") == ("XAUT", "USD")
    assert split_exchange_pair("DOTUSD", "kraken") == ("DOT", "USD")
    assert split_exchange_pair("SHIBUSD", "kraken") == ("SHIB", "USD")
    assert split_exchange_pair("FETUSD", "kraken") == ("FET", "USD")
    assert split_exchange_pair("1000PEPEUSDC", "binance") == ("1000PEPE", "USDC")


def test_dead_halted_binance_ticker_rows_filtered_while_minimal_rows_pass():
    now_ms = 1_800_000_000_000.0
    # Halted BREAK row like BTCTUSD: bid=0, ask=0, closeTime 22 days old
    halted = {
        "symbol": "BTCTUSD",
        "lastPrice": "74718.58",
        "bidPrice": "0.00000000",
        "askPrice": "0.00000000",
        "closeTime": now_ms - (531 * 3600 * 1000),
    }
    stale_only = {
        "symbol": "ETHBUSD",
        "lastPrice": "2300.0",
        "bidPrice": "2299.0",
        "askPrice": "2301.0",
        "closeTime": now_ms - (48 * 3600 * 1000),
    }
    live = {
        "symbol": "BTCUSDC",
        "lastPrice": "46650.13",
        "bidPrice": "46650.12",
        "askPrice": "46650.13",
        "closeTime": now_ms - 5000,
    }
    minimal_ws = {"s": "BTCUSDT", "c": "50000.0", "P": "1.5", "v": "12.0"}

    assert is_active_binance_ticker_row(halted, now_ms=now_ms) is False
    assert is_active_binance_ticker_row(stale_only, now_ms=now_ms) is False
    assert is_active_binance_ticker_row(live, now_ms=now_ms) is True
    assert is_active_binance_ticker_row(minimal_ws, now_ms=now_ms) is True


def test_feeder_extract_drops_halted_btctusd_and_keeps_live_bid_ask():
    now_ms = time.time() * 1000.0
    prices, cache = _extract_prices_and_tickers(
        [
            {
                "symbol": "BTCTUSD",
                "lastPrice": "74718.58",
                "bidPrice": "0.00000000",
                "askPrice": "0.00000000",
                "closeTime": now_ms - (531 * 3600 * 1000),
                "priceChangePercent": "0.0",
                "quoteVolume": "961689.0",
            },
            {
                "symbol": "BTCFDUSD",
                "lastPrice": "46700.0",
                "bidPrice": "46699.5",
                "askPrice": "46700.5",
                "closeTime": now_ms - 2000,
                "priceChangePercent": "1.2",
                "quoteVolume": "5000000.0",
            },
            {
                "symbol": "BTCUSDC",
                "lastPrice": "46680.0",
                "bidPrice": "46679.9",
                "askPrice": "46680.1",
                "closeTime": now_ms - 1000,
                "priceChangePercent": "1.1",
                "quoteVolume": "9000000.0",
            },
        ],
        binance_uk_mode=True,
    )

    assert "BTCT" not in prices
    assert "BTCFD" not in prices
    assert prices["BTC"] == 46680.0  # UK mode prefers USDC over FDUSD
    assert "BTCTUSD" not in cache
    assert cache["BTCFDUSD"]["base"] == "BTC"
    assert cache["BTCFDUSD"]["quote"] == "FDUSD"
    assert cache["BTCUSDC"]["bid"] == 46679.9
    assert cache["BTCUSDC"]["ask"] == 46680.1
    assert cache["BTCUSDC"]["asset_category"] == "crypto"
    assert cache["BTCUSDC"]["sub_category"] == "crypto_major"


def test_canonical_ontology_covers_all_requested_categories_and_blocks_stable_pegs():
    # Stablecoin-to-stablecoin / same-peg fiat pair -> non-directional
    usdc_usd = classify_instrument("USDCUSD", venue="kraken")
    assert usdc_usd["asset_category"] == "stablecoin"
    assert usdc_usd["pair_archetype"] == "stable_peg_pair"
    assert usdc_usd["directional_tradable"] is False

    fdusd_usdt = classify_instrument("FDUSDUSDT", venue="binance")
    assert fdusd_usdt["pair_archetype"] == "stable_peg_pair"
    assert fdusd_usdt["directional_tradable"] is False

    # Fiat / Forex pairs -> directional FX
    gbp_usd = classify_instrument("ZGBPZUSD", venue="kraken")
    assert gbp_usd["asset_category"] == "fiat_currency"
    assert gbp_usd["pair_archetype"] == "fiat_forex_pair"
    assert gbp_usd["directional_tradable"] is True
    assert gbp_usd["legacy_asset_class"] == "global_forex"

    # Memecoins
    pepe = classify_instrument("PEPEUSDC", venue="binance")
    assert pepe["asset_category"] == "memecoin"
    assert pepe["pair_archetype"] == "memecoin_pair"
    assert pepe["max_recommended_leverage"] == 2

    wif = classify_instrument("WIFUSD", venue="kraken")
    assert wif["asset_category"] == "memecoin"

    # Commodities & Tokenized Precious Metals (PAXG / XAUT)
    gold = classify_instrument("GOLD", venue="capital")
    assert gold["asset_category"] == "commodity"
    assert gold["pair_archetype"] == "commodity_pair"

    paxg = classify_instrument("PAXGUSD", venue="kraken")
    assert paxg["asset_category"] == "commodity"
    assert paxg["sub_category"] == "tokenized_precious_metal"
    assert paxg["pair_archetype"] == "tokenized_commodity_pair"
    assert paxg["legacy_asset_class"] == "commodities_energy_metals"

    # Crypto sub-sectors
    assert classify_asset("BTC", "kraken")["sub_category"] == "crypto_major"
    assert classify_asset("ARB", "binance")["sub_category"] == "crypto_l1_l2"
    assert classify_asset("AAVE", "kraken")["sub_category"] == "crypto_defi_rwa"
    assert classify_asset("RENDER", "binance")["sub_category"] == "crypto_ai_depin"
    assert classify_asset("SAND", "binance")["sub_category"] == "crypto_gaming_nft"
    assert classify_asset("NVDA", "alpaca")["asset_category"] == "equity"
    assert classify_asset("US100", "capital")["asset_category"] == "global_index"


def test_pricing_structure_reflects_venue_schedules_spot_and_margin():
    krk_crypto = compute_pair_pricing_structure("kraken", "spot", "BTCUSD", price=46700.0, bid=46695.0, ask=46705.0, quote_usd=10.0)
    krk_fx = compute_pair_pricing_structure("kraken", "spot", "GBPUSD", price=1.294, bid=1.2939, ask=1.2941, quote_usd=10.0)
    krk_margin = compute_pair_pricing_structure("kraken", "margin", "BTCUSD", price=46700.0, bid=46695.0, ask=46705.0, quote_usd=10.0, leverage=3)
    bin_spot = compute_pair_pricing_structure("binance", "spot", "BTCUSDC", price=46700.0, bid=46699.5, ask=46700.5, quote_usd=10.0)
    cap_gold = compute_pair_pricing_structure("capital", "cfd", "GOLD", price=3712.0, bid=3711.8, ask=3712.2, quote_usd=10.0)

    assert krk_crypto["fee_schedule_type"] == "kraken_spot_crypto"
    assert krk_crypto["taker_fee_bps"] == 40.0
    assert krk_fx["fee_schedule_type"] == "kraken_stable_fx"
    assert krk_fx["taker_fee_bps"] == 20.0
    assert krk_margin["margin_open_fee_bps"] > 0.0
    assert krk_margin["margin_rollover_4h_bps"] > 0.0
    assert krk_margin["round_trip_cost_bps"] > krk_crypto["round_trip_cost_bps"]
    assert bin_spot["taker_fee_bps"] == 10.0
    assert bin_spot["round_trip_cost_bps"] < krk_crypto["round_trip_cost_bps"]
    assert cap_gold["taker_fee_bps"] == 0.0
    assert cap_gold["round_trip_cost_bps"] < bin_spot["round_trip_cost_bps"]


def test_cross_category_correlation_matrix_detects_gold_paxg_parity_and_meme_froth():
    corr = CrossAssetCorrelator()
    changes = {
        "BTCUSD": -1.2,
        "ETHUSD": -1.5,
        "PEPEUSD": 6.5,
        "WIFUSD": 4.8,
        "GOLD": 0.8,
        "PAXGUSD": 0.75,
        "NVDA": 2.1,
        "RENDERUSD": 1.6,
        "GBPUSD": 0.25,
    }
    prices = {"GOLD": 3710.0, "PAXGUSD": 3713.71}
    snap = corr.build_correlation_matrix_snapshot(changes, prices)

    assert snap["memecoin_froth_alert"] is True
    assert snap["correlation_regime"] == "MEME_SPECULATIVE_FROTH"
    assert snap["gold_tokenized_parity_bps"] == 10.0
    assert "memecoin" in snap["category_moves"]
    assert "crypto_ai_depin" in snap["category_moves"]

    leader_ctx = corr.get_leader_context("PAXGUSD", changes)
    assert leader_ctx["leader"] == "GOLD"
    assert leader_ctx["leader_alignment"] == "aligned"


def test_probability_calibration_blocks_stable_pegs_and_penalizes_sub_hurdle_trades():
    peg_cal = calibrate_candidate_probability(
        symbol="USDCUSD",
        venue="kraken",
        market_type="spot",
        side="BUY",
        raw_confidence=0.95,
        change_pct=0.05,
    )
    assert peg_cal["calibrated_probability"] == 0.0
    assert peg_cal["actionable"] is False
    assert peg_cal["reason"] == "stable_peg_non_directional"

    # Tight-spread Capital FX/Gold clears cost easily vs wide-spread sub-hurdle Kraken memecoin
    gold_cal = calibrate_candidate_probability(
        symbol="GOLD",
        venue="capital",
        market_type="cfd",
        side="BUY",
        raw_confidence=0.72,
        change_pct=0.9,
        price=3712.0,
        bid=3711.8,
        ask=3712.2,
        orderbook_alignment="aligned",
    )
    meme_noise_cal = calibrate_candidate_probability(
        symbol="PEPEUSD",
        venue="kraken",
        market_type="spot",
        side="BUY",
        raw_confidence=0.60,
        change_pct=0.15,
        price=0.00001,
        bid=0.00000995,
        ask=0.00001005,
        correlation_context={"leader_alignment": "opposed", "memecoin_froth_alert": True},
        orderbook_alignment="opposed",
    )
    assert gold_cal["actionable"] is True
    assert gold_cal["net_profit_probability"] > meme_noise_cal["net_profit_probability"]

    # Matrix builder over unified cache
    matrix = build_calibrated_probability_matrix(
        {
            "kraken:USDCUSD": {"exchange": "kraken", "pair": "USDCUSD", "base": "USDC", "quote": "USD", "price": 1.0001, "change24h": 0.01},
            "kraken:BTCUSD": {"exchange": "kraken", "pair": "BTCUSD", "base": "BTC", "quote": "USD", "price": 46700.0, "bid": 46695.0, "ask": 46705.0, "change24h": 2.4},
            "capital:GOLD": {"exchange": "capital", "pair": "GOLD", "base": "GOLD", "quote": "USD", "price": 3712.0, "bid": 3711.8, "ask": 3712.2, "change24h": 0.8},
        }
    )
    assert matrix["blocked_stable_peg_pairs"] == 1
    assert matrix["evaluated_directional_pairs"] == 2


def test_dynamic_sizing_applies_to_both_spot_and_margin_with_category_caps():
    sizer = DynamicMarginSizer(DynamicMarginConfig())

    # 1. Spot dynamic sizing: stable_peg blocked, memecoin sized smaller than crypto_major
    peg_spot = sizer.plan_spot(
        24.6,
        reserve_usd=3.0,
        min_quote_usd=5.0,
        max_quote_usd=12.0,
        price=1.0,
        asset_category="stablecoin",
        pair_archetype="stable_peg_pair",
    )
    assert peg_spot.approved is False

    major_spot = sizer.plan_spot(
        24.6,
        reserve_usd=3.0,
        min_quote_usd=5.0,
        max_quote_usd=12.0,
        price=46700.0,
        asset_category="crypto_major",
        pair_archetype="crypto_major_pair",
        calibrated_probability=0.78,
        base_target_quote_usd=10.0,
    )
    meme_spot = sizer.plan_spot(
        24.6,
        reserve_usd=3.0,
        min_quote_usd=5.0,
        max_quote_usd=12.0,
        price=0.00001,
        asset_category="memecoin",
        pair_archetype="memecoin_pair",
        calibrated_probability=0.52,
        base_target_quote_usd=10.0,
    )
    assert major_spot.approved is True
    assert meme_spot.approved is True
    assert major_spot.quote_usd > meme_spot.quote_usd
    assert major_spot.required_cash_with_reserve_usd <= 24.6

    # 2. Margin dynamic sizing: memecoin leverage capped at 2x, stable_peg rejected
    snap = MarginCapitalSnapshot(equity=24.6, free_margin=24.6, margin_used=0.0)
    meme_margin = sizer.plan(
        snap,
        price=0.10,
        ordermin=10.0,
        lot_decimals=4,
        leverage=5,
        max_profit_target_usd=1.0,
        costmin=5.0,
        asset_category="memecoin",
        pair_archetype="memecoin_pair",
        calibrated_probability=0.60,
        round_trip_cost_pct=1.10,
    )
    assert meme_margin.approved is True
    assert meme_margin.leverage == 2  # Capped from 5x to 2x for memecoins!

    peg_margin = sizer.plan(
        snap,
        price=1.0,
        ordermin=5.0,
        lot_decimals=4,
        leverage=2,
        max_profit_target_usd=1.0,
        pair_archetype="stable_peg_pair",
    )
    assert peg_margin.approved is False

    # 3. UnifiedMarginDecisionBrain vetoes stable_peg_pair
    brain = UnifiedMarginDecisionBrain()
    dec = brain.evaluate_candidate(
        {
            "pair": "USDC/USD",
            "side": "buy",
            "score": 8.0,
            "required_move_pct": 0.42,
            "estimated_fees": 0.04,
            "goal_score": 2.4,
            "eta_minutes": 3.0,
            "route_to_profit": 5.7,
            "spread_pct": 0.01,
            "profit_target_usd": 0.10,
        },
        {"confidence": 0.85, "probability": 0.80},
    )
    assert dec.approved is False
    assert "stable_peg_non_directional" in dec.vetoes


def test_summarize_substrate_taxonomy_and_organism_reasoning_sources(tmp_path):
    summary = summarize_substrate_taxonomy(
        {
            "kraken:USDCUSD": {"exchange": "kraken", "pair": "USDCUSD", "base": "USDC", "quote": "USD", "price": 1.0002, "change24h": 0.01},
            "kraken:XXBTZUSD": {"exchange": "kraken", "pair": "XXBTZUSD", "base": "BTC", "quote": "USD", "price": 46700.0, "bid": 46695.0, "ask": 46705.0, "change24h": 1.5},
            "binance:PEPEUSDC": {"exchange": "binance", "pair": "PEPEUSDC", "base": "PEPE", "quote": "USDC", "price": 0.00001, "bid": 0.00000999, "ask": 0.00001001, "change24h": 4.2},
            "kraken:PAXGUSD": {"exchange": "kraken", "pair": "PAXGUSD", "base": "PAXG", "quote": "USD", "price": 3712.0, "change24h": 0.6},
            "capital:GBPUSD": {"exchange": "capital", "pair": "GBPUSD", "base": "GBPUSD", "quote": "USD", "price": 1.294, "change24h": 0.2},
        }
    )
    assert summary["per_category"]["stablecoin"] == 1
    assert summary["per_category"]["memecoin"] == 1
    assert summary["per_category"]["commodity"] == 1
    assert summary["per_category"]["fiat_currency"] == 1
    assert summary["per_sub_category"]["crypto_major"] == 1
    assert summary["stable_peg_pair_count"] == 1
    assert summary["directional_tradable_count"] == 4
    assert summary["stablecoin_peg_health"]["status"] == "STABLE_PEG_INTACT"

    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "global_asset_coverage.json").write_text(
        json.dumps({"total_unified_instruments": 5, **summary}),
        encoding="utf-8",
    )
    (state_dir / "aureon_asset_taxonomy_and_pricing.json").write_text(
        json.dumps(
            {
                "taxonomy_summary": summary,
                "pricing_structure_summary": summary["pricing_structure_summary"],
                "calibrated_probability_matrix": {"evaluated_directional_pairs": 4, "actionable_pairs": 3, "blocked_stable_peg_pairs": 1},
            }
        ),
        encoding="utf-8",
    )
    (state_dir / "aureon_category_correlation_matrix.json").write_text(
        json.dumps({"correlation_regime": "GLOBAL_RISK_ON_CASCADE", "macro_regime": "RISK_ON", "memecoin_beta_vs_btc": 1.8, "memecoin_froth_alert": False, "category_moves": {"crypto_major": 1.5}}),
        encoding="utf-8",
    )

    sources = build_market_taxonomy_reasoning_sources(tmp_path)
    assert set(sources.keys()) == {"TAXONOMY", "CORRELATION", "PROBABILITY", "PRICING"}
    assert "stable_peg_excluded=1" in sources["TAXONOMY"]
    assert "GLOBAL_RISK_ON_CASCADE" in sources["CORRELATION"]
    assert "actionable=3" in sources["PROBABILITY"]
    assert "kraken_spot_crypto" in sources["PRICING"]
