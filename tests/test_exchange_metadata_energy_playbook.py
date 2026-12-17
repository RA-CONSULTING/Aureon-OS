import json
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from aureon.exchanges import unified_market_trader as trader_mod
from aureon.exchanges.kraken_margin_penny_trader import ActiveTrade, KrakenMarginArmyTrader
from aureon.trading.exchange_metadata_energy_playbook import (
    MIN_GROSS_TO_FRICTION_RATIO,
    audit_four_exchange_ground_truth,
    build_energy_maximization_playbook,
    compute_canonical_exchange_friction,
    observe_fill_fee_rates_bps,
    run_exchange_metadata_energy_playbook,
)
from aureon.trading.full_cycle_now_leapfrog_underwriter import compute_full_cycle_underwriting


def test_canonical_exchange_friction_separates_all_four_venues_and_instrument_classes():
    # Alpaca US Equity: 0 bps comm + proportional sub-bp SEC/TAF (never flat 25 bps penalty on $4 share)
    alp_eq = compute_canonical_exchange_friction(
        venue="alpaca", market_type="spot", symbol="NVDA", notional_usd=4.0, price=137.0, bid=136.98, ask=137.02
    )
    assert alp_eq["fee_schedule_type"] == "alpaca_us_equity"
    assert alp_eq["entry_fee_bps"] == 0.0
    assert alp_eq["full_cycle_friction_bps"] < 15.0

    # Alpaca Crypto: 25 bps/side = 50 bps RT + spread + slippage (never 3 bps equity fee!)
    alp_cry = compute_canonical_exchange_friction(
        venue="alpaca", market_type="spot", symbol="BTCUSD", notional_usd=10.0, price=70000.0
    )
    assert alp_cry["fee_schedule_type"] == "alpaca_crypto"
    assert alp_cry["entry_fee_bps"] == pytest.approx(25.0)
    assert alp_cry["full_cycle_friction_bps"] >= 55.0

    # Kraken Spot Crypto (80 bps/side) vs Kraken Stable/FX (20 bps/side) vs Kraken Margin (82+80 + carry)
    krk_spot = compute_canonical_exchange_friction(
        venue="kraken", market_type="spot", symbol="BTCUSD", notional_usd=10.0, price=70000.0
    )
    krk_fx = compute_canonical_exchange_friction(
        venue="kraken", market_type="spot", symbol="EURUSD", notional_usd=10.0, price=1.08
    )
    krk_mgn = compute_canonical_exchange_friction(
        venue="kraken", market_type="margin", symbol="ETHUSDT", notional_usd=10.0, price=1400.0, hold_minutes=240.0
    )
    assert krk_spot["full_cycle_friction_bps"] >= 165.0
    assert krk_fx["full_cycle_friction_bps"] < 65.0
    assert krk_mgn["full_cycle_friction_bps"] > krk_spot["full_cycle_friction_bps"]

    # Capital.com CFD: 0 bps commission, live tight spread
    cap_gold = compute_canonical_exchange_friction(
        venue="capital", market_type="cfd", symbol="GOLD", notional_usd=37.0, price=3717.61, bid=3717.36, ask=3717.86
    )
    assert cap_gold["entry_fee_bps"] == 0.0
    assert cap_gold["full_cycle_friction_bps"] < 15.0

    # Binance Spot: 10 bps/side
    bin_spot = compute_canonical_exchange_friction(
        venue="binance", market_type="spot", symbol="BTCUSDC", notional_usd=10.0, price=70000.0
    )
    assert bin_spot["entry_fee_bps"] == pytest.approx(10.0)
    assert 20.0 <= bin_spot["full_cycle_friction_bps"] <= 45.0


def test_fee_drift_guard_raises_floor_from_live_fill_receipts(tmp_path: Path):
    sdir = tmp_path / "state"
    sdir.mkdir()
    exec_payload = {
        "results": [
            {
                "venue": "binance",
                "market_type": "spot",
                "symbol": "ETHUSDC",
                "result": {"filled_notional": 100.0, "fee": 0.25},  # 25 bps observed > 10 bps canonical!
            }
        ]
    }
    (sdir / "unified_exchange_execution_results.json").write_text(json.dumps(exec_payload), encoding="utf-8")

    floors = observe_fill_fee_rates_bps(sdir)
    assert floors["binance_spot"]["observed_bps"] == pytest.approx(25.0)
    assert floors["binance_spot"]["effective_taker_bps"] == pytest.approx(25.0)
    assert floors["binance_spot"]["fee_drift_detected"] is True

    fr = compute_canonical_exchange_friction(
        venue="binance", market_type="spot", symbol="ETHUSDC", notional_usd=10.0, observed_floors=floors
    )
    assert fr["entry_fee_bps"] >= 25.0
    assert fr["full_cycle_friction_bps"] >= 50.0


def test_anti_bleed_ratio_blocks_sub_135x_kraken_and_approves_high_efficiency_capital():
    # 1.50% move on Kraken (~1.72% friction -> ratio < 1.35x) MUST be blocked!
    krk_bad = compute_full_cycle_underwriting(
        venue="kraken",
        market_type="spot",
        symbol="BTCUSD",
        side="BUY",
        notional_usd=10.0,
        raw_confidence=0.88,
        expected_move_pct=1.50,
        age_sec=3.0,
        expected_eta_min=10.0,
    )
    assert krk_bad["underwritten_approved"] is False
    assert any("venue_friction_hurdle" in b or "non_positive" in b for b in krk_bad["blockers"])

    # 0.70% move on Capital GOLD (~0.10% friction -> ratio ~7x) clears cleanly!
    cap_good = compute_full_cycle_underwriting(
        venue="capital",
        market_type="cfd",
        symbol="GOLD",
        side="BUY",
        notional_usd=37.0,
        raw_confidence=0.85,
        expected_move_pct=0.70,
        spread_pct=0.015,
        age_sec=3.0,
        expected_eta_min=8.0,
    )
    assert cap_good["underwritten_approved"] is True
    assert cap_good["cost_efficiency_ratio"] >= MIN_GROSS_TO_FRICTION_RATIO


def test_ground_truth_audit_and_energy_playbook_across_all_four_exchanges(tmp_path: Path):
    sdir = tmp_path / "state"
    sdir.mkdir()

    # Simulate exact live 4-exchange truth
    (sdir / "unified_runtime_status.json").write_text(
        json.dumps(
            {
                "combined": {
                    "kraken_equity": 14.46,
                    "capital_equity_gbp": 30.38,
                    "alpaca_equity": 7.01,
                    "portfolio_balances": {
                        "kraken": {
                            "tradable_cash_usd": 7.57,
                            "margin_used_usd": 7.32,
                            "free_margin_usd": -0.76,
                            "margin_level_pct": 89.57,
                        },
                        "capital": {
                            "equity_gbp": 30.38,
                            "available_gbp": 22.83,
                            "used_margin_gbp": 7.55,
                        },
                        "alpaca": {
                            "cash_usd": 3.01,
                            "equity_usd": 7.01,
                            "crypto_status": "INACTIVE",
                            "open_symbols": ["NVDA"],
                        },
                        "binance": {
                            "uk_mode": True,
                            "free_quote_usd": 0.0,
                            "earn_locked_assets": ["LDBNB", "LDETH", "LDTRX", "LDUSDC"],
                        },
                    },
                },
                "exchanges": {"execution_venues": {}},
            }
        ),
        encoding="utf-8",
    )
    # Valid repaired Kraken spot & margin positions
    (sdir / "kraken_spot_fast_profit_positions.json").write_text(
        json.dumps(
            {
                "open_positions": [
                    {
                        "symbol": "DENTUSD",
                        "quantity": 436312.85,
                        "entry_price": 0.0000185,
                        "entry_value_usd": 8.0718,
                        "last_current_value_usd": 6.85,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "kraken_margin_army_state.json").write_text(
        json.dumps(
            {
                "active_short": {
                    "pair": "ETHUSDT",
                    "side": "sell",
                    "entry_price": 1375.93,
                    "breakeven_price": 1334.05,
                    "cost": 5.0,
                    "leverage": 2,
                }
            }
        ),
        encoding="utf-8",
    )

    # US session open (Thu 16:00 UTC)
    us_open_dt = datetime(2026, 12, 17, 16, 0, tzinfo=timezone.utc)
    gt = audit_four_exchange_ground_truth(state_dir=sdir, now_dt=us_open_dt)
    assert gt["all_invariants_healthy"] is True
    assert gt["invariants_passed"] == 2

    v = gt["venues"]
    # Kraken shared collateral stressed -> $0 deployable!
    assert v["kraken"]["shared_collateral_stressed"] is True
    assert v["kraken"]["deployable_pressure_usd"] == 0.0
    assert v["kraken"]["can_open_new_positions"] is False

    # Alpaca distinguishes cash ($3.01) vs equity ($7.01) -> $1.01 deployable!
    assert v["alpaca"]["free_usd"] == pytest.approx(3.01)
    assert v["alpaca"]["used_usd"] == pytest.approx(4.00)
    assert v["alpaca"]["deployable_pressure_usd"] == pytest.approx(1.01)
    assert v["alpaca"]["crypto_enabled"] is False
    assert v["alpaca"]["can_open_new_positions"] is True

    # Capital reflects real used margin (£7.55) & available (£22.83)
    assert v["capital"]["used_margin_gbp"] == pytest.approx(7.55)
    assert v["capital"]["can_open_new_positions"] is True

    # Binance Simple Earn -> $0 deployable
    assert v["binance"]["deployable_pressure_usd"] == 0.0
    assert v["binance"]["can_open_new_positions"] is False

    # Playbook ranks Capital GOLD CFD above Alpaca NVDA and vetoes Kraken while stressed
    cands = [
        compute_full_cycle_underwriting(
            venue="capital", market_type="cfd", symbol="GOLD", side="BUY",
            notional_usd=37.0, raw_confidence=0.86, expected_move_pct=0.80, spread_pct=0.015, age_sec=2.0, expected_eta_min=6.0,
        ),
        compute_full_cycle_underwriting(
            venue="alpaca", market_type="spot", symbol="AAPL", side="BUY",
            notional_usd=1.01, raw_confidence=0.84, expected_move_pct=1.40, spread_pct=0.03, age_sec=2.0, expected_eta_min=15.0,
        ),
        compute_full_cycle_underwriting(
            venue="kraken", market_type="margin", symbol="BTCUSD", side="BUY",
            notional_usd=10.0, raw_confidence=0.88, expected_move_pct=3.20, age_sec=2.0, expected_eta_min=30.0,
        ),
    ]
    pb = build_energy_maximization_playbook(ground_truth=gt, underwritten_candidates=cands)
    assert pb["top_play"]["venue"] == "capital"
    assert pb["top_play"]["symbol"] == "GOLD"
    assert all(p["venue"] != "kraken" for p in pb["ranked_executable_plays"])
    assert "Anti-bleed law" in pb["organism_self_awareness_brief"]

    # Corrupt cross-pair breakeven MUST trip invariant check!
    (tmp_path / "kraken_margin_army_state.json").write_text(
        json.dumps(
            {
                "active_short": {
                    "pair": "ETHUSDT",
                    "side": "sell",
                    "entry_price": 1375.93,
                    "breakeven_price": 46045.09,
                    "cost": 5.0,
                    "leverage": 2,
                }
            }
        ),
        encoding="utf-8",
    )
    gt_bad = audit_four_exchange_ground_truth(state_dir=sdir, now_dt=us_open_dt)
    assert gt_bad["all_invariants_healthy"] is False


def test_kraken_tick_monitors_extra_shorts_and_skips_heavy_scan_when_margin_locked():
    trader = KrakenMarginArmyTrader.__new__(KrakenMarginArmyTrader)
    trader.orchestrator = None
    trader.active_long = None
    trader.extra_active_longs = []
    t1 = ActiveTrade(pair="ETHUSDT", side="sell", volume=0.0036, entry_price=1375.93, leverage=2, entry_fee=0.041, entry_time=time.time(), order_id="O1", cost=5.0, breakeven_price=1334.0)
    t2 = ActiveTrade(pair="ETHUSDT", side="sell", volume=0.0062, entry_price=1375.63, leverage=2, entry_fee=0.071, entry_time=time.time(), order_id="O2", cost=8.61, breakeven_price=1334.0)
    trader.active_short = t1
    trader.extra_active_shorts = [t2]
    trader.shadow_trades = []
    trader._self_heal_stream_if_stale = lambda: None
    monitored_ids = []
    trader.monitor_position = lambda trade=None: (monitored_ids.append(trade.order_id), None)[1]
    trader._get_margin_capital = lambda force=False: SimpleNamespace(margin_used=7.32, free_margin=0.0, margin_level=89.57, equity=6.55)
    trader.find_best_target = MagicMock(side_effect=AssertionError("Must NOT run 75s entry scan when ml=89.57%!"))

    closed = trader.tick()
    assert closed == []
    assert monitored_ids == ["O1", "O2"]
    trader.find_best_target.assert_not_called()


def test_alpaca_spot_blocks_duplicate_stacking_and_allows_1usd_fractional_clamping(monkeypatch):
    monkeypatch.setenv("ALPACA_SPOT_CASH_RESERVE_USD", "2.00")
    monkeypatch.setenv("ALPACA_SPOT_MIN_QUOTE_USD", "1.00")
    monkeypatch.setenv("ALPACA_SPOT_DYNAMIC_SIZING", "0")

    submitted_orders = []

    class StubAlpaca:
        def get_account(self):
            return {"cash": "3.05", "equity": "7.05"}

        def place_market_order(self, symbol, side, quote_qty=None, quantity=None):
            submitted_orders.append((symbol, side, quote_qty, quantity))
            now = time.time()
            return {
                "orderId": "ALP-FRAC-1",
                "status": "FILLED",
                "data_status": "live",
                "fill_receipt_complete": True,
                "eligible_for_learning": True,
                "provider_timestamp": now,
                "filled_qty": round(float(quote_qty) / 200.0, 6),
                "filled_avg_price": 200.0,
                "filled_notional": float(quote_qty),
                "fee": 0.0,
            }

    trader = trader_mod.UnifiedMarketTrader.__new__(trader_mod.UnifiedMarketTrader)
    stub = StubAlpaca()
    trader.alpaca = stub
    trader._runtime_real_orders_allowed = lambda: True
    trader._alpaca_open_long_symbols = lambda: {"NVDA"}
    trader._fresh_route_price_receipt = lambda venue, sym: {
        "status": "live",
        "data_status": "live",
        "price": 200.0,
        "provider_timestamp": time.time(),
    }
    trader._governed_client_for = lambda venue: stub
    trader._note_order_attempt = lambda *a, **kw: None

    # 1. Duplicate BUY on already-open NVDA must be blocked cleanly
    res_dup = trader._execute_alpaca_spot_route("BUY", "NVDA", 4.0)
    assert res_dup["submitted"] is False
    assert "alpaca_spot_position_already_open:NVDA" in res_dup["reason"]

    # 2. Fresh symbol AAPL with $3.05 cash ($2.00 reserve -> $1.04 deployable) clamps $4.00 request cleanly to $1.04!
    res_frac = trader._execute_alpaca_spot_route("BUY", "AAPL", 4.0)
    assert res_frac["submitted"] is True
    assert submitted_orders[0][0] == "AAPL"
    assert 1.00 <= submitted_orders[0][2] <= 1.05
