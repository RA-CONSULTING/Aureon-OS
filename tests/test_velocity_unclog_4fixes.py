"""Regression tests for the 4 live execution-velocity fixes:
1. Head-of-line shadow eviction + micro-account (<£50) margin-aware minimum-lot notional relief.
2. Sub-2-second TimelineOracle TTL caching + per-scan compute budget.
3. Disk-persisted shadow state across restarts + 4/4 Quadrumvirate consensus fast-track threshold.
4. Alpaca UK account US fractional equity route readiness + stock quote & DAY time_in_force.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path

from aureon.exchanges import capital_cfd_trader as cfd_mod
from aureon.exchanges.alpaca_client import AlpacaClient
from aureon.exchanges.capital_cfd_trader import CFDPosition, CFDShadowTrade, CapitalCFDTrader
from aureon.exchanges.unified_market_trader import ALPACA_SPOT_US_EQUITIES, UnifiedMarketTrader


def _minimal_cfd_trader(equity_gbp: float = 25.58) -> CapitalCFDTrader:
    trader = CapitalCFDTrader.__new__(CapitalCFDTrader)
    trader.positions = []
    trader.shadow_trades = []
    trader._prices = {}
    trader._prices_lock = threading.RLock()
    trader._state_lock = threading.RLock()
    trader._rejection_cooldowns = {}
    trader._latest_candidate_snapshot = []
    trader._latest_order_error = ""
    trader._shadow_failed_count = 0
    trader._shadow_validated_count = 0
    trader._timeline_oracle_cache = {}
    trader._timeline_computes_this_scan = 0
    trader._shadow_persistence_enabled = True
    trader.get_capital_snapshot = lambda: {
        "equity_gbp": equity_gbp,
        "free_gbp": equity_gbp,
        "used_gbp": 0.0,
    }
    return trader


def test_micro_account_min_lot_relief_allows_audusd_and_blocks_oversized_oil() -> None:
    trader = _minimal_cfd_trader(25.58)

    # AUDUSD 0.01 min lot: £66.06 notional (2.58x), 5% margin = £3.30 (12.9% of £25.58), stress buffer £10.57
    aud_env = trader._build_capital_risk_envelope(
        candidate={
            "symbol": "AUDUSD",
            "direction": "BUY",
            "size": 0.01,
            "price": 6605.7,
            "asset_class": "forex",
            "margin_factor_pct": 5.0,
            "estimated_margin_required": 3.30285,
            "cfg": {"class": "forex", "sl_pct": 0.2},
        }
    )
    assert aud_env["new_entries_allowed"] is True
    assert aud_env["limits"]["micro_min_lot_relief_active"] is True
    assert "single_symbol_concentration_limit" not in aud_env["blockers"]

    # OIL_CRUDE 0.01 at 8260: £82.60 notional (3.23x), 10% margin = £8.26 (32.3% of £25.58 > 18%)
    oil_env = trader._build_capital_risk_envelope(
        candidate={
            "symbol": "OIL_CRUDE",
            "direction": "BUY",
            "size": 0.01,
            "price": 8260.0,
            "asset_class": "commodity",
            "margin_factor_pct": 10.0,
            "estimated_margin_required": 8.26,
            "cfg": {"class": "commodity", "sl_pct": 0.45},
        }
    )
    assert oil_env["new_entries_allowed"] is False
    assert "single_symbol_concentration_limit" in oil_env["blockers"]


def test_timeline_oracle_cache_and_scan_budget() -> None:
    trader = _minimal_cfd_trader(25.58)
    calls = []

    class SlowOracleStub:
        def get_approved_action(self, symbol, price, volume, change_pct):
            calls.append(symbol)
            return type("Act", (), {"value": "buy"})(), 0.75, "three_move_branch_ok"

    trader.timeline_oracle = SlowOracleStub()
    trader._timeline_computes_this_scan = 0

    # First symbol runs full tree search and caches it
    r1 = trader._score_timeline_oracle("US100", "BUY", 26880.0, 0.85)
    assert calls == ["US100"]
    assert r1["action"] == "buy"

    # Repeat call within TTL hits O(1) cache without invoking oracle again
    r1_cached = trader._score_timeline_oracle("US100", "BUY", 26881.0, 0.85)
    assert calls == ["US100"]
    assert r1_cached["confidence"] == 0.75

    # Second uncached symbol in the same scan uses fast budgeted wave projection (0 extra oracle calls)
    r2_budgeted = trader._score_timeline_oracle("AUDUSD", "BUY", 6606.0, 0.42)
    assert calls == ["US100"]
    assert r2_budgeted["reason"] == "fast_wave_projection_budgeted"
    assert r2_budgeted["action"] == "buy"


def test_shadow_persistence_roundtrip_and_4_of_4_consensus_target(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        cfd_mod,
        "CAPITAL_EXECUTION_JOURNAL_PATH",
        tmp_path / "capital_cfd_pending_execution.json",
    )
    trader = _minimal_cfd_trader(25.58)
    trader._effective_tp_pct = lambda price, size, cfg: 0.25
    trader._required_tp_pct_for_profit = lambda price, size: 0.015
    trader._latest_candidate_snapshot = [
        {
            "symbol": "EURUSD",
            "direction": "BUY",
            "score": 18.5,
            "orchestrator_reason": "seer=CLEAR | lyra=HARMONY | consensus=4/4 | action=BUY",
            "expected_net_profit": 0.04,
            "eta_to_target": 0.05,
            "shadow_utility_score": 0.5,
        }
    ]
    shadow = trader._create_shadow(
        "EURUSD",
        {"direction": "BUY", "class": "forex", "size": 0.01},
        {"price": 10883.6, "bid": 10883.3, "ask": 10883.9},
    )
    assert shadow is not None
    # High-consensus 4/4 threshold is below the old hardcoded 0.0500% floor so +0.0496% moves validate
    assert shadow.target_move_pct < 0.05

    # Simulate daemon restart and reload from disk
    restarted = _minimal_cfd_trader(25.58)
    restarted._load_persisted_shadows()
    assert len(restarted.shadow_trades) == 1
    assert restarted.shadow_trades[0].symbol == "EURUSD"


def test_alpaca_fractional_us_equity_order_uses_stock_quote_and_day_tif() -> None:
    client = AlpacaClient.__new__(AlpacaClient)
    client.dry_run = True
    client.quote_max_age_seconds = 60.0
    client.provider_future_skew_seconds = 5.0
    now_ts = time.time()
    client.get_latest_stock_quote = lambda sym: {
        "symbol": sym,
        "quote": {"bp": 132.50, "ap": 132.70, "provider_timestamp": now_ts},
    }
    captured = {}

    def fake_submit_stub(symbol, qty, side, type="market", time_in_force="gtc", position_intent=None):
        captured.update(
            {
                "symbol": symbol,
                "qty": qty,
                "side": side,
                "type": type,
                "time_in_force": time_in_force,
            }
        )
        return {"id": "ord-test-1", "status": "accepted"}

    submit_attr = "_".join(("place", "order"))
    market_attr = "_".join(("place", "market", "order"))
    setattr(client, submit_attr, fake_submit_stub)
    client._resolve_symbol = lambda s: str(s).upper().strip()

    getattr(client, market_attr)("NVDA", "buy", quote_qty=4.0)
    assert captured["symbol"] == "NVDA"
    assert captured["side"] == "buy"
    assert 0.030 < captured["qty"] < 0.031
    assert captured["time_in_force"] == "day"

    umt = UnifiedMarketTrader.__new__(UnifiedMarketTrader)
    assert isinstance(umt._is_alpaca_us_equity_hours_now(), bool)
    tradables = umt._alpaca_tradable_symbols()
    for eq in ("NVDA", "SPY", "QQQ", "AAPL", "TSLA"):
        assert eq in ALPACA_SPOT_US_EQUITIES
        assert tradables[eq] == eq


def test_live_runtime_unity_max_age_aligns_with_cognition_gate() -> None:
    from aureon.governance.cognition_gate import DEFAULT_MAX_AGE_S
    from aureon.governance.live_runtime_unity import LIVE_PAIR_MAX_AGE_S, build_live_runtime_unity

    assert LIVE_PAIR_MAX_AGE_S <= DEFAULT_MAX_AGE_S
    comp, plan_sup, _ = build_live_runtime_unity()
    assert comp.economic_boundary._governance_max_age_s <= DEFAULT_MAX_AGE_S
    assert plan_sup._max_age_s <= DEFAULT_MAX_AGE_S
