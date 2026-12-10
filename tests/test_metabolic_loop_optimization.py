"""Regression tests for cloud burn-rate sustainability & non-destructive loop velocity optimizations."""

from __future__ import annotations

import os
from unittest.mock import MagicMock

from aureon.exchanges import capital_cfd_trader as cfd
from aureon.exchanges.capital_cfd_trader import CFDPosition, CapitalCFDTrader
from aureon.exchanges.unified_market_trader import UnifiedMarketTrader
from aureon.trading.temporal_now_goal_eta_engine import compute_metabolic_sustainability


def test_metabolic_sustainability_tracks_cloud_burn_and_states() -> None:
    # Realized 24h £0.71 vs £15/month (£0.50/day) cloud cost -> SELF_SUSTAINING
    res = compute_metabolic_sustainability(
        capital_gbp=26.27,
        alpaca_usd=6.88,
        realized_24h_gbp=0.71,
        achievable_hourly_gbp=0.12,
        capital_used_margin_gbp=1.89,
        open_positions_count=1,
        monthly_cloud_cost_gbp=15.0,
        surplus_multiplier=3.0,
    )
    assert res["generated_values"] is False
    assert res["daily_burn_rate_gbp"] == 0.5
    assert res["daily_surplus_target_gbp"] == 1.5
    assert res["self_funding_ratio"] > 1.0
    assert res["metabolic_state"] == "SELF_SUSTAINING"
    assert res["deployable_above_reserve_gbp"] > 15.0
    assert res["cloud_runway_days_above_reserve"] > 30.0
    assert res["required_capture_eta_minutes"] > 0.0

    # Surplus thriving when realized 24h >= 3x daily cloud burn (£1.50+)
    thriving = compute_metabolic_sustainability(
        capital_gbp=30.0,
        alpaca_usd=10.0,
        realized_24h_gbp=1.80,
        achievable_hourly_gbp=0.20,
        monthly_cloud_cost_gbp=15.0,
        surplus_multiplier=3.0,
    )
    assert thriving["metabolic_state"] == "SURPLUS_THRIVING"

    # Starvation pressure when 0 realized & below projected break-even
    starving = compute_metabolic_sustainability(
        capital_gbp=25.0,
        alpaca_usd=6.0,
        realized_24h_gbp=0.0,
        achievable_hourly_gbp=0.01,
        monthly_cloud_cost_gbp=15.0,
        surplus_multiplier=3.0,
    )
    assert starving["metabolic_state"] == "STARVATION_PRESSURE"
    assert starving["capital_efficiency_urgency"] > 1.0


def test_capital_unrelated_slots_unblocked_while_same_symbol_stays_blocked(monkeypatch) -> None:
    monkeypatch.setattr(cfd, "CAPITAL_ALLOW_UNRELATED_SLOTS_ON_VISIBLE_READBACK", True)
    monkeypatch.setattr(cfd, "CAPITAL_AVOID_SWAP_WINDOW", False)

    trader = CapitalCFDTrader.__new__(CapitalCFDTrader)
    trader.client = MagicMock()
    trader._execution_journal_blocked = False
    trader._execution_journal_error = ""
    trader._ensure_execution_journal_state = lambda: None
    trader._write_execution_journal = lambda: True
    trader._latest_order_error = ""
    trader._unsettled_provider_positions = {
        "deal-gold-1": {
            "status": "pending_reconciliation",
            "reason": "broker_position_visible_terminal_fill_receipt_pending",
            "symbol": "GOLD",
        }
    }

    # Same symbol (GOLD) MUST stay blocked
    res_gold = trader._open_position("GOLD", {"direction": "BUY", "size": 0.01}, {"ask": 3800.0, "bid": 3799.5})
    assert res_gold is None
    assert trader._latest_order_error == "provider_position_inventory_pending_terminal_receipt_reconciliation"

    # Unrelated symbol (DE40) passes the unsettled-readback check and reaches preflight
    preflight_reached = []

    def fake_prepare(symbol, direction, cfg, ticker, size, action="open_live"):
        preflight_reached.append((symbol, direction))
        return {"ok": False, "reason": "stop_after_unsettled_gate_verified", "preflight": {"ok": True}}

    trader._prepare_live_trade_candidate = fake_prepare
    trader._capital_lifecycle_id = lambda *a, **kw: "olife-test"
    trader._capital_route_key = lambda s, d: f"capital:cfd:{s}:{d}"
    trader._latest_order_error = ""
    trader._open_position("DE40", {"direction": "BUY", "size": 0.003}, {"ask": 26000.0, "bid": 25999.0})
    assert preflight_reached == [("DE40", "BUY")]

    # Missing-close anomaly MUST still globally block all symbols
    trader._unsettled_provider_positions["deal-missing"] = {
        "status": "pending_reconciliation",
        "reason": "provider_position_absent_terminal_close_receipt_required",
        "symbol": "US100",
    }
    preflight_reached.clear()
    res_blocked = trader._open_position("DE40", {"direction": "BUY", "size": 0.003}, {"ask": 26000.0, "bid": 25999.0})
    assert res_blocked is None
    assert preflight_reached == []
    assert trader._latest_order_error == "provider_position_inventory_pending_terminal_receipt_reconciliation"


def test_capital_profit_ratchet_rides_wave_and_harvests_pullback(monkeypatch) -> None:
    monkeypatch.setattr(cfd, "CAPITAL_PROFIT_RATCHET_ENABLED", True)
    monkeypatch.setattr(cfd, "CAPITAL_PROFIT_RATCHET_KEEP_FRACTION", 0.65)
    monkeypatch.setattr(cfd, "CAPITAL_PROFIT_RATCHET_MAX_RIDE_GBP", 0.14)

    trader = CapitalCFDTrader.__new__(CapitalCFDTrader)
    trader._profit_ratchet_peaks = {}
    pos = CFDPosition(
        symbol="US100",
        deal_id="deal-ratchet-1",
        epic="US100",
        direction="BUY",
        size=0.003,
        entry_price=26000.0,
        tp_price=26200.0,
        sl_price=25800.0,
        asset_class="index",
        opened_at=0.0,
        current_price=26010.0,
    )

    # Tick 1: +£0.030 (above £0.01 floor, climbing -> rides wave)
    trader._capital_position_market_snapshot = lambda p: {"bid": 26010.0, "ask": 26011.0, "market_status": "TRADEABLE", "market_active_for_close": True}
    d1 = trader._capital_fast_profit_capture_decision(pos, 0.03)
    assert d1["should_close"] is False
    assert d1["profit_ratchet_state"] == "riding_wave"

    # Tick 2: climbs to +£0.090 -> updates peak & keeps riding
    trader._capital_position_market_snapshot = lambda p: {"bid": 26030.0, "ask": 26031.0, "market_status": "TRADEABLE", "market_active_for_close": True}
    d2 = trader._capital_fast_profit_capture_decision(pos, 0.09)
    assert d2["should_close"] is False
    assert d2["profit_ratchet_peak_gbp"] >= 0.089

    # Tick 3: pulls back to +£0.054 (<= 65% of £0.090 = £0.0585) -> harvests locked profit!
    trader._capital_position_market_snapshot = lambda p: {"bid": 26018.0, "ask": 26019.0, "market_status": "TRADEABLE", "market_active_for_close": True}
    d3 = trader._capital_fast_profit_capture_decision(pos, 0.054)
    assert d3["should_close"] is True
    assert d3["profit_ratchet_state"] == "ratchet_floor_harvest"


def test_alpaca_ignores_sub_quarter_dust_and_closes_exact_qty(monkeypatch) -> None:
    monkeypatch.setenv("ALPACA_SPOT_DUST_IGNORE_USD", "0.25")
    monkeypatch.setenv("ALPACA_SPOT_PROFIT_RATCHET_ENABLED", "0")

    umt = UnifiedMarketTrader.__new__(UnifiedMarketTrader)
    umt.alpaca = MagicMock()
    umt.alpaca.get_positions.return_value = [
        {"symbol": "META", "side": "long", "qty_available": "0.000000001", "market_value": "0.000001", "cost_basis": "0.000001", "current_price": "645.0"},
        {"symbol": "NVDA", "side": "long", "qty_available": "0.030295", "market_value": "4.10", "cost_basis": "4.00", "current_price": "135.33", "asset_class": "us_equity"},
    ]

    longs = umt._alpaca_open_long_symbols()
    assert "META" not in longs
    assert "NVDA" in longs

    captured = {}

    def fake_exec(side, symbol, quote_usd, *, exact_quantity=None):
        captured["side"] = side
        captured["symbol"] = symbol
        captured["exact_quantity"] = exact_quantity
        return {"ok": True, "result": {"id": "ord-1", "status": "filled", "submitted": True, "data_status": "live"}}

    umt._runtime_real_orders_allowed = lambda: True
    umt._governor = lambda: MagicMock(should_run_cycle=lambda *a, **kw: True)
    umt._execute_alpaca_spot_route = fake_exec
    umt._submission_receipt_state = lambda r: {"ok": True, "fill": {"data_status": "live"}}

    closed = umt._monitor_alpaca_spot_fast_profit()
    assert len(closed) == 1
    assert captured["symbol"] == "NVDA"
    assert captured["side"] == "SELL"
    assert abs(captured["exact_quantity"] - 0.030295) < 1e-9
