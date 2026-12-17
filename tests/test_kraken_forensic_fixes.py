import json
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from aureon.data_feeds.asset_pair_taxonomy import compute_pair_pricing_structure
from aureon.exchanges import unified_market_trader as trader_mod
from aureon.exchanges.kraken_client import KrakenClient
from aureon.exchanges.kraken_fee_tracker import KrakenFeeTracker
from aureon.exchanges.kraken_margin_penny_trader import (
    ActiveTrade,
    KrakenMarginArmyTrader,
)
from aureon.trading.full_cycle_now_leapfrog_underwriter import (
    evaluate_leapfrog_enigma_swap,
)


def _fresh_provider_ticker(price: float, bid: float, ask: float) -> dict:
    now = time.time()
    return {
        "status": "live",
        "price": price,
        "bid": bid,
        "ask": ask,
        "lastPrice": price,
        "data_status": "live",
        "provider_timestamp": now,
        "source_timestamp": now,
    }


def test_kraken_cost_basis_chronological_exact_pair_and_no_margin_bleed():
    """Reproduces the exact DENT ($89.47 -> $8.07) and ST/AVAXST substring corruption bugs."""
    now = time.time()
    # Kraken returns TradesHistory newest-first; include an old 2024 closed lot at 11x price,
    # a margin trade, and a substring-colliding pair AVAXSTUSD.
    reverse_ordered_trades = {
        "T_NEW_DENT_BUY": {
            "pair": "DENTUSD",
            "type": "buy",
            "vol": "436312.85",
            "price": "0.0000185",
            "cost": "8.071787725",
            "fee": "0.064574",
            "margin": "0.0",
            "time": now - 3600,
        },
        "T_MARGIN_ETH": {
            "pair": "ETHUSDT",
            "type": "buy",
            "vol": "0.01",
            "price": "1375.0",
            "cost": "13.75",
            "fee": "0.11275",
            "margin": "6.875",
            "time": now - 4000,
        },
        "T_SUBSTRING_COLLISION": {
            "pair": "AVAXSTUSD",
            "type": "buy",
            "vol": "1000.0",
            "price": "0.0020",
            "cost": "2.00",
            "fee": "0.016",
            "margin": "0.0",
            "time": now - 5000,
        },
        "T_OLD_DENT_SELL": {
            "pair": "DENTUSD",
            "type": "sell",
            "vol": "500000.0",
            "price": "0.00019",
            "cost": "95.0",
            "fee": "0.76",
            "margin": "0.0",
            "time": now - 86400 * 60,
        },
        "T_OLD_DENT_BUY": {
            "pair": "DENTUSD",
            "type": "buy",
            "vol": "500000.0",
            "price": "0.00021",
            "cost": "105.0",
            "fee": "0.84",
            "margin": "0.0",
            "time": now - 86400 * 90,
        },
    }

    trader = trader_mod.UnifiedMarketTrader.__new__(trader_mod.UnifiedMarketTrader)
    dent_cb = trader._kraken_spot_cost_basis_from_trades("DENTUSD", reverse_ordered_trades)
    assert dent_cb["avg_entry_price"] == pytest.approx(0.0000185, rel=1e-4)
    assert dent_cb["total_cost"] == pytest.approx(8.071787725, rel=1e-4)
    assert dent_cb["total_fees"] == pytest.approx(0.064574, rel=1e-4)
    assert dent_cb["trade_count"] == 1
    assert dent_cb["observed_fee_rate"] >= 0.0079

    # Substring pair AVAXSTUSD must NEVER match STUSD
    st_cb = trader._kraken_spot_cost_basis_from_trades("STUSD", reverse_ordered_trades)
    assert st_cb == {}

    # Margin fills must NEVER contaminate spot cost basis
    eth_cb = trader._kraken_spot_cost_basis_from_trades("ETHUSD", reverse_ordered_trades)
    assert eth_cb == {}

    # Verify KrakenClient.calculate_cost_basis has the identical chronological & exact-pair fix
    kc = KrakenClient.__new__(KrakenClient)
    kc.dry_run = False
    kc.api_key = "test"
    kc.get_trades_history_dict = lambda **kwargs: reverse_ordered_trades
    kc_dent = kc.calculate_cost_basis("DENTUSD")
    assert kc_dent["avg_entry_price"] == pytest.approx(0.0000185, rel=1e-4)
    assert kc_dent["total_fees"] == pytest.approx(0.064574, rel=1e-4)
    assert kc.calculate_cost_basis("STUSD") is None
    assert kc.calculate_cost_basis("ETHUSD") is None


def test_kraken_fee_tracker_observes_real_80bps_rate(tmp_path):
    mock_client = MagicMock()
    mock_client.get_trades_history.return_value = [
        {"cost": "10.0", "fee": "0.080", "margin": "0.0", "time": time.time() - 100},
        {"cost": "8.07", "fee": "0.06456", "margin": "0.0", "time": time.time() - 50},
    ]
    mock_client._private.return_value = {"error": ["EAPI:Invalid key"]}

    tracker = KrakenFeeTracker(kraken_client=mock_client)
    tracker._state_file = tmp_path / "fee_state.json"
    tracker.refresh(force=True)
    rates = tracker.get_fee_rates("BTCUSD")
    assert rates["taker"] >= 0.0080
    assert rates["maker"] >= 0.0040
    assert rates["taker"] * 2.0 >= 0.0160
    assert tracker._observed_taker_rate >= 0.0080


def test_kraken_pricing_taxonomy_reflects_160bps_round_trip():
    spot_pricing = compute_pair_pricing_structure("kraken", "spot", "BTCUSD", price=70000.0, quote_usd=10.0)
    assert spot_pricing["taker_fee_bps"] >= 80.0
    assert spot_pricing["round_trip_cost_bps"] >= 160.0

    margin_pricing = compute_pair_pricing_structure("kraken", "margin", "ETHUSDT", price=1400.0, quote_usd=10.0, leverage=2)
    assert margin_pricing["taker_fee_bps"] >= 80.0
    assert margin_pricing["round_trip_cost_bps"] >= 160.0


def test_underwriter_blocks_kraken_spot_loss_churn_enigma_swap(monkeypatch):
    monkeypatch.delenv("KRAKEN_SPOT_ALLOW_LOSS_SWAP", raising=False)
    position = {
        "venue": "kraken",
        "market_type": "spot",
        "symbol": "DENTUSD",
        "base_asset": "DENT",
        "entry_value_usd": 8.07,
        "current_value_usd": 6.68,
        "true_net_profit_usd": -1.39,
        "hold_seconds": 5400.0,
    }
    targets = [
        {
            "venue": "kraken",
            "market_type": "spot",
            "symbol": "SOLUSD",
            "side": "BUY",
            "underwritten_approved": True,
            "underwritten_ev_net_usd": 0.45,
            "energy_velocity_usd_per_min": 0.02,
            "p_full_cycle": 0.85,
        }
    ]
    d0 = evaluate_leapfrog_enigma_swap(
        position=position,
        same_venue_targets=targets,
        cross_venue_targets=[],
        observer_collapse_by_symbol={"DENTUSD": {"action": "SELL", "net_collapse_vector": -0.4}},
        tandem_coherence=0.90,
        recovery_swap_enabled=True,
    )
    assert d0["action"] == "HOLD_WAIT_NOW"
    assert d0["executable_now"] is False

    # Whereas a profitable Kraken Spot lot CAN still execute PROFIT_LEAPFROG_SWAP
    profitable_pos = dict(position, current_value_usd=9.50, true_net_profit_usd=1.20)
    d1 = evaluate_leapfrog_enigma_swap(
        position=profitable_pos,
        same_venue_targets=targets,
        cross_venue_targets=[],
        observer_collapse_by_symbol={"DENTUSD": {"action": "HOLD", "net_collapse_vector": 0.05}},
        tandem_coherence=0.90,
        recovery_swap_enabled=True,
    )
    assert d1["action"] == "PROFIT_LEAPFROG_SWAP"
    assert d1["executable_now"] is True


def test_kraken_margin_reconcile_includes_close_fee_and_rejects_cross_pair_breakeven(tmp_path):
    """Prevents BTC $46,045.09 breakeven from contaminating ETHUSDT $1,375.93 and ensures close fee is priced in."""
    state_path = tmp_path / "kraken_margin_army_state.json"
    corrupted_state = {
        "active_short": {
            "pair": "XBTUSDT",
            "side": "sell",
            "volume": 0.0002,
            "entry_price": 46500.0,
            "leverage": 2,
            "entry_fee": 0.12,
            "entry_time": time.time() - 7200,
            "order_id": "OLD-BTC-ORDER",
            "cost": 15.0,
            "breakeven_price": 46045.09,
            "profit_target_usd": 0.15,
        }
    }
    state_path.write_text(json.dumps(corrupted_state), encoding="utf-8")

    trader = KrakenMarginArmyTrader.__new__(KrakenMarginArmyTrader)
    trader.dry_run = False
    trader.active_long = None
    trader.active_short = None
    trader.active_trade = None
    trader.extra_active_longs = []
    trader.extra_active_shorts = []
    trader.completed_trades = []
    trader.total_profit = 0.0
    trader.total_trades = 0
    trader.winning_trades = 0
    trader.shadow_validated_count = 0
    trader.shadow_failed_count = 0
    trader.margin_pairs = {}
    trader._dynamic_profit_target_for_trade = lambda cost: 0.10
    trader._get_open_close_fee_rates = lambda pair: (0.0082, 0.0080)
    trader._start_stream_for = lambda sym: None
    trader._save_state = lambda: None

    mock_client = MagicMock()
    mock_client._int_to_alt = {"ETHUSDT": "ETHUSDT"}
    mock_client.get_open_margin_positions.return_value = [
        {
            "pair": "ETHUSDT",
            "side": "sell",
            "volume": 0.00626,
            "cost": 8.613,
            "fee": 0.0706,
            "leverage": "2",
            "open_time": time.time() - 4 * 3600,
            "order_id": "NEW-ETH-SHORT",
        }
    ]
    trader.client = mock_client

    import aureon.exchanges.kraken_margin_penny_trader as kmpt_mod
    old_sf = kmpt_mod.STATE_FILE
    kmpt_mod.STATE_FILE = str(state_path)
    try:
        trader._load_state()
    finally:
        kmpt_mod.STATE_FILE = old_sf

    assert trader.active_short is not None
    assert trader.active_short.pair == "ETHUSDT"
    # Must NOT have copied BTC $46,045.09 breakeven!
    assert trader.active_short.breakeven_price < trader.active_short.entry_price
    # Entry price ~$1375.88; round-trip fees (~$0.14) + rollover + $0.10 target => breakeven ~$1337
    assert 1250.0 < trader.active_short.breakeven_price < 1360.0


def test_kraken_spot_blocks_illiquid_microcaps_wide_spreads_and_margin_stress(monkeypatch):
    monkeypatch.setenv("AUREON_LIVE_TRADING", "1")
    monkeypatch.setenv("AUREON_DISABLE_REAL_ORDERS", "0")
    monkeypatch.setenv("AUREON_DISABLE_EXCHANGE_MUTATIONS", "0")
    monkeypatch.setenv("DRY_RUN", "0")
    monkeypatch.setenv("KRAKEN_SPOT_ALLOW_ALL_PAIRS", "0")

    class StubKrakenClient:
        dry_run = False

        def exchange_info(self):
            return {
                "symbols": [
                    {"symbol": "CPOOLUSD", "baseAsset": "CPOOL", "quoteAsset": "USD"},
                    {"symbol": "STUSD", "baseAsset": "ST", "quoteAsset": "USD"},
                    {"symbol": "DENTUSD", "baseAsset": "DENT", "quoteAsset": "USD"},
                    {"symbol": "REPPOUSD", "baseAsset": "REPPO", "quoteAsset": "USD"},
                    {"symbol": "TAKEUSD", "baseAsset": "TAKE", "quoteAsset": "USD"},
                    {"symbol": "XBTUSD", "baseAsset": "XXBT", "quoteAsset": "USD"},
                    {"symbol": "ETHUSD", "baseAsset": "XETH", "quoteAsset": "USD"},
                ]
            }

        def get_ticker(self, symbol):
            if symbol == "ETHUSD":
                # 150 bps wide spread
                return _fresh_provider_ticker(price=2000.0, bid=1985.0, ask=2015.0)
            # Tight 2 bps spread
            return _fresh_provider_ticker(price=70000.0, bid=69993.0, ask=70007.0)

        def get_trade_balance(self):
            return {"m": 7.32, "ml": 89.57, "mf": -0.76, "e": 6.55}

        def get_open_margin_positions(self, do_calcs=False):
            return [{"pair": "ETHUSDT", "side": "sell", "volume": 0.006}]

        def place_margin_order(self, **kwargs):
            raise AssertionError("Must not submit margin order under guard")

        def place_market_order(self, **kwargs):
            raise AssertionError("Must not submit spot order under guard")

    trader = trader_mod.UnifiedMarketTrader.__new__(trader_mod.UnifiedMarketTrader)
    stub = StubKrakenClient()
    trader._kraken_spot_client = lambda: stub
    trader._runtime_real_orders_allowed = lambda: True
    trader._kraken_margin_leverage_for_route = lambda client, sym, side, preferred_override=None: 2
    trader._fresh_route_price_receipt = lambda venue, sym: _fresh_provider_ticker(
        price=2000.0 if sym == "ETHUSD" else 70000.0,
        bid=1985.0 if sym == "ETHUSD" else 69993.0,
        ask=2015.0 if sym == "ETHUSD" else 70007.0,
    )
    gov = MagicMock()
    gov.call.side_effect = lambda venue, bucket, key, fn, **kw: fn()
    trader._governor = lambda: gov

    # 1. Tradables scan excludes illiquid micro-caps
    tradables = trader._kraken_spot_tradable_symbols()
    for bad in ("CPOOLUSD", "STUSD", "DENTUSD", "REPPOUSD", "TAKEUSD"):
        assert bad not in tradables
    assert "BTCUSD" in tradables
    assert "ETHUSD" in tradables

    # 2. Direct buy of illiquid micro-cap blocked
    res_micro = trader._execute_kraken_spot_route("BUY", "CPOOLUSD", 8.0)
    assert res_micro["submitted"] is False
    assert "kraken_spot_illiquid_microcap_blocked" in res_micro["reason"]

    # 3. Direct buy of wide-spread pair blocked (> 35 bps)
    res_spread = trader._execute_kraken_spot_route("BUY", "ETHUSD", 8.0)
    assert res_spread["submitted"] is False
    assert "kraken_spot_spread_too_wide" in res_spread["reason"]

    # 4. Direct buy of liquid tight-spread BTC blocked while shared-collateral ml=89.57% < 220%
    res_ml = trader._execute_kraken_spot_route("BUY", "XBTUSD", 8.0)
    assert res_ml["submitted"] is False
    assert "kraken_shared_collateral_margin_level_below_safety_floor" in res_ml["reason"]

    # 5. Margin entry blocked when ml=89.57% < 220%
    res_m_ml = trader._execute_kraken_margin_route("SELL", "ETHUSDT", 8.0)
    assert res_m_ml["submitted"] is False
    assert "kraken_margin_level_below_safety_floor" in res_m_ml["reason"]

    # 6. Same-pair margin stacking blocked even when margin level is healthy
    stub.get_trade_balance = lambda: {"m": 2.0, "ml": 500.0, "mf": 40.0, "e": 50.0}
    res_m_stack = trader._execute_kraken_margin_route("SELL", "ETHUSDT", 8.0)
    assert res_m_stack["submitted"] is False
    assert "kraken_margin_same_pair_stack_blocked" in res_m_stack["reason"]


def test_kraken_spot_profit_ratchet_rides_winner_and_locks_65pct(monkeypatch):
    monkeypatch.setenv("KRAKEN_SPOT_PROFIT_RATCHET_ENABLED", "1")
    trader = trader_mod.UnifiedMarketTrader.__new__(trader_mod.UnifiedMarketTrader)
    trader._runtime_real_orders_allowed = lambda: True
    trader._observed_kraken_spot_fee_rate = 0.008

    pos = {
        "id": "P_RATCHET",
        "symbol": "XBTUSD",
        "quantity": 0.0001,
        "entry_value_usd": 10.0,
        "entry_fee_usd": 0.08,
        "opened_at_epoch": time.time() - 60.0,
    }
    # At $102,100: exit_value=$10.21, exit_fee=$0.08168, true_net = 0.21 - 0.08 - 0.08168 = +$0.04832
    d1 = trader._kraken_spot_fast_profit_decision(pos, 102100.0)
    assert d1["true_net_profit_usd"] == pytest.approx(0.04832, abs=1e-4)
    assert d1["ready_to_capture"] is False
    assert "profit_ratchet_riding_winner" in d1["blockers"]
    assert pos["peak_net_profit_usd"] == pytest.approx(0.04832, abs=1e-4)

    # Price climbs to $102,300 -> new peak ~$0.06816, still riding winner
    d2 = trader._kraken_spot_fast_profit_decision(pos, 102300.0)
    assert d2["ready_to_capture"] is False
    assert pos["peak_net_profit_usd"] > 0.065

    # Price retraces to $102,000 -> true_net ~$0.0384 <= 65% of $0.06816 ($0.0443) -> HARVEST!
    d3 = trader._kraken_spot_fast_profit_decision(pos, 102000.0)
    assert d3["ready_to_capture"] is True
    assert d3["reason"] == "capture_spot_true_profit_after_costs"


def test_kraken_margin_accepts_negative_free_margin_when_positions_open_and_caps_micro_target():
    """Bug #8: When Kraken margin_level < 100% (e.g. ml=89.57%, mf=-$0.76), Kraken MUST stay online."""
    trader = KrakenMarginArmyTrader.__new__(KrakenMarginArmyTrader)
    now = time.time()
    stressed_receipt = {
        "data_status": "live",
        "truth_status": "real_observed",
        "generated_values": False,
        "source_id": "kraken_trade_balance:ZUSD",
        "received_at": now,
        "equity_value": 6.55,
        "trade_balance": 7.59,
        "margin_amount": 7.32,
        "unrealized_pnl": -1.04,
        "cost_basis": 13.61,
        "floating_valuation": 14.65,
        "free_margin": -0.76,
        "margin_level": 89.57,
    }
    validated = trader._validate_trade_balance_receipt(stressed_receipt)
    assert validated["free_margin"] == pytest.approx(-0.76)
    assert validated["margin_level"] == pytest.approx(89.57)

    # Corrupt negative free_margin with zero open margin must still raise
    corrupt_receipt = dict(stressed_receipt, margin_amount=0.0, free_margin=-5.0)
    with pytest.raises(RuntimeError, match="invalid negative balances"):
        trader._validate_trade_balance_receipt(corrupt_receipt)

    # Micro-lot $5 margin trade target must never fall back to $1.27 (25% target!)
    trader._get_margin_capital = MagicMock(side_effect=RuntimeError("bootstrapping"))
    target = trader._dynamic_profit_target_for_trade(5.0)
    assert 0.05 <= target <= 0.13

