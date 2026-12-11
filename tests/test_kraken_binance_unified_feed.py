"""Unit tests for Kraken optional-ml receipts, all-pairs feed, unified global hub, and account-truth Binance gating."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest

from aureon.data_feeds import planetary_substrate_hub as hub
from aureon.data_feeds.ws_market_data_feeder import (
    _extract_kraken_prices_and_tickers,
    _split_kraken_pair,
)
from aureon.exchanges.kraken_client import KrakenClient
from aureon.exchanges.kraken_margin_penny_trader import KrakenMarginArmyTrader
from aureon.exchanges.unified_market_trader import UnifiedMarketTrader
from aureon.trading.dynamic_margin_sizer import MarginCapitalSnapshot


def test_kraken_get_trade_balance_accepts_missing_ml_and_rejects_missing_m(monkeypatch: pytest.MonkeyPatch) -> None:
    client = KrakenClient.__new__(KrakenClient)
    client.dry_run = False

    # Realistic Kraken TradeBalance response when zero margin positions are open (no `ml` field)
    monkeypatch.setattr(
        client,
        "_private",
        lambda path, params=None: {
            "eb": "24.5700",
            "tb": "24.5400",
            "m": "0.0000",
            "n": "0.0000",
            "c": "0.0000",
            "v": "0.0000",
            "e": "24.5400",
            "mf": "24.5400",
            "uv": "0.0000",
        },
    )
    receipt = client.get_trade_balance("ZUSD")
    assert receipt["data_status"] == "live"
    assert receipt["truth_status"] == "real_observed"
    assert receipt["generated_values"] is False
    assert receipt["equity_value"] == pytest.approx(24.54)
    assert receipt["free_margin"] == pytest.approx(24.54)
    assert receipt["margin_level"] is None
    assert receipt["equivalent_balance"] == pytest.approx(24.57)
    assert receipt["source_id"] == "kraken_trade_balance:ZUSD"

    snap = MarginCapitalSnapshot.from_trade_balance(receipt)
    assert snap.equity == pytest.approx(24.54)
    assert snap.free_margin == pytest.approx(24.54)
    assert snap.margin_level == 0.0

    # Missing required field `m` must still return no_data
    monkeypatch.setattr(
        client,
        "_private",
        lambda path, params=None: {
            "tb": "24.5400",
            "n": "0.0000",
            "c": "0.0000",
            "v": "0.0000",
            "e": "24.5400",
            "mf": "24.5400",
        },
    )
    incomplete = client.get_trade_balance("ZUSD")
    assert incomplete["data_status"] == "no_data"
    assert incomplete["truth_status"] == "no_data"


def test_kraken_validate_trade_balance_receipt_allows_none_ml_and_rejects_negative() -> None:
    trader = KrakenMarginArmyTrader.__new__(KrakenMarginArmyTrader)
    base_receipt = {
        "data_status": "live",
        "truth_status": "real_observed",
        "generated_values": False,
        "source_id": "kraken_trade_balance:ZUSD",
        "received_at": time.time(),
        "equity_value": 24.54,
        "trade_balance": 24.54,
        "margin_amount": 0.0,
        "unrealized_pnl": 0.0,
        "cost_basis": 0.0,
        "floating_valuation": 0.0,
        "free_margin": 24.54,
        "margin_level": None,
    }
    validated = trader._validate_trade_balance_receipt(base_receipt)
    assert validated["margin_level"] is None
    assert validated["equity_value"] == pytest.approx(24.54)

    bad_receipt = dict(base_receipt, margin_level=-10.0)
    with pytest.raises(RuntimeError, match="margin_level"):
        trader._validate_trade_balance_receipt(bad_receipt)


@pytest.mark.parametrize(
    "pair,expected",
    [
        ("ZGBPZUSD", ("GBP", "USD")),
        ("XXBTZGBP", ("BTC", "GBP")),
        ("XETHZUSD", ("ETH", "USD")),
        ("SOLGBP", ("SOL", "GBP")),
        ("XETHXXBT", ("ETH", "BTC")),
    ],
)
def test_split_kraken_pair_and_gbpusd_ticker_extraction(pair: str, expected: tuple[str, str]) -> None:
    assert _split_kraken_pair(pair) == expected

    prices, ticker_cache = _extract_kraken_prices_and_tickers(
        {
            "ZGBPZUSD": {
                "c": ["1.2715", "10.0"],
                "b": ["1.2712", "1", "1.0"],
                "a": ["1.2718", "1", "1.0"],
                "o": "1.2680",
                "v": ["5000.0", "12000.0"],
            }
        }
    )
    assert "GBPUSD" in ticker_cache
    assert "kraken:GBPUSD" in ticker_cache
    assert prices["GBP"] == pytest.approx(1.2715)
    assert ticker_cache["GBPUSD"]["base"] == "GBP"
    assert ticker_cache["GBPUSD"]["quote"] == "USD"


def test_planetary_hub_captures_all_instruments_and_writes_coverage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = time.time()
    ws_tickers: dict[str, dict[str, Any]] = {}
    for i in range(1200):
        sym = f"BTOK{i:04d}USDT"
        ws_tickers[f"binance:{sym}"] = {
            "price": 1.0 + (i % 100) * 0.01,
            "bid": 0.999,
            "ask": 1.001,
            "change24h": 0.5,
            "volume": 50000.0,
            "base": f"BTOK{i:04d}",
            "quote": "USDT",
            "exchange": "binance",
            "source": "binance_ws",
            "timestamp": now,
            "pair": sym,
        }
    for i in range(400):
        sym = f"KTOK{i:04d}USD"
        ws_tickers[f"kraken:{sym}"] = {
            "price": 2.0 + (i % 50) * 0.02,
            "bid": 1.999,
            "ask": 2.001,
            "change24h": 0.25,
            "volume": 25000.0,
            "base": f"KTOK{i:04d}",
            "quote": "USD",
            "exchange": "kraken",
            "source": "kraken_public_rest",
            "timestamp": now,
            "pair": sym,
        }

    ws_path = tmp_path / "ws_prices.json"
    ws_path.write_text(
        json.dumps({"generated_at": now, "ticker_cache": ws_tickers, "source_health": {}}),
        encoding="utf-8",
    )
    unified_path = tmp_path / "unified_prices.json"
    coverage_path = tmp_path / "global_asset_coverage.json"
    planetary_path = tmp_path / "planetary_financial_substrate.json"

    monkeypatch.setattr(hub, "WS_PRICES_PATH", ws_path)
    monkeypatch.setattr(hub, "UNIFIED_PRICES_PATH", unified_path)
    monkeypatch.setattr(hub, "CAPITAL_MONITOR_PATH", tmp_path / "capital_monitor.json")
    monkeypatch.setattr(hub, "CAPITAL_TRACE_PATH", tmp_path / "capital_trace.json")
    monkeypatch.setattr(hub, "WHALE_INTEL_PATH", tmp_path / "whale_intel.json")
    monkeypatch.setattr(hub, "PLANETARY_SUBSTRATE_PATH", planetary_path)
    monkeypatch.setattr(hub, "GLOBAL_ASSET_COVERAGE_PATH", coverage_path)

    written_venues: dict[str, dict[str, Any]] = {}

    def fake_write_venue(payload: dict[str, Any]) -> None:
        v = str(payload["venue"])
        written_venues[v] = dict(payload)

    def fake_read_snapshot() -> dict[str, Any]:
        return {
            "venues": {
                v: {
                    "state": "fresh" if row.get("status") == "ok" else "error",
                    "source": row.get("source"),
                    "fetched_at": row.get("fetched_at"),
                    "quotes": row.get("quotes") or {},
                }
                for v, row in written_venues.items()
            }
        }

    monkeypatch.setattr(hub, "write_venue", fake_write_venue)
    monkeypatch.setattr(hub, "read_snapshot", fake_read_snapshot)

    report = hub.sync_planetary_market_substrate(max_age_s=180.0)

    unified = json.loads(unified_path.read_text(encoding="utf-8"))
    venue_pair_keys = [k for k in unified["ticker_cache"] if ":" in k]
    assert len(venue_pair_keys) >= 1600

    binance_shared_quotes = written_venues["binance"]["quotes"]
    non_core_binance = [b for b in binance_shared_quotes if b not in hub.CORE_CRYPTO_BASES]
    assert len(non_core_binance) <= 80

    kraken_shared_quotes = written_venues["kraken"]["quotes"]
    non_core_kraken = [b for b in kraken_shared_quotes if b not in hub.CORE_CRYPTO_BASES]
    assert len(non_core_kraken) <= 300

    assert coverage_path.is_file()
    cov = json.loads(coverage_path.read_text(encoding="utf-8"))
    assert cov["total_unified_instruments"] >= 1600
    assert cov["per_venue"]["binance"]["ticker_count"] == 1200
    assert cov["per_venue"]["kraken"]["ticker_count"] == 400
    assert cov["truth_status"] == "real_observed"
    assert cov["generated_values"] is False
    assert report["global_asset_coverage"]["total_unified_instruments"] == cov["total_unified_instruments"]


def test_binance_spot_route_gate_uses_account_truth_and_simple_earn_diagnostics() -> None:
    allowed = {"BTCUSDC", "ETHUSDC", "SOLUSDC"}

    # UK account with canTrade=True, allowed symbol, and free quote >= $5 -> READY
    diag_ready = {
        "network_ok": True,
        "account_ok": True,
        "can_trade": True,
        "account_type": "SPOT",
        "uk_mode": True,
        "uk_allowed_pair_count": len(allowed),
        "free_quote_balances": {"USDC": 25.0, "USDT": 0.0, "GBP": 0.0, "USD": 0.0},
        "earn_locked_assets": [],
    }
    ok, blockers = UnifiedMarketTrader._binance_spot_route_gate(diag_ready, "BTCUSDC", allowed)
    assert ok is True
    assert blockers == []

    # UK account with all funds in Simple Earn (free = 0) -> truthful free-balance blocker
    diag_earn = dict(
        diag_ready,
        free_quote_balances={"USDC": 0.0, "USDT": 0.0, "GBP": 0.0, "USD": 0.0},
        earn_locked_assets=["LDBNB", "LDETH", "LDTRX", "LDUSDC"],
    )
    ok_earn, blockers_earn = UnifiedMarketTrader._binance_spot_route_gate(diag_earn, "BTCUSDC", allowed)
    assert ok_earn is False
    assert any("binance_spot_free_quote_balance_insufficient" in b for b in blockers_earn)
    assert any("LDUSDC" in b for b in blockers_earn)

    # Symbol not in account's TRD_GRP allowed set -> not_permitted blocker
    ok_unperm, blockers_unperm = UnifiedMarketTrader._binance_spot_route_gate(diag_ready, "BTCUSDT", allowed)
    assert ok_unperm is False
    assert blockers_unperm == ["binance_symbol_not_permitted_for_account_trade_group"]

    # Legacy diag without new keys + uk_mode=False -> ready
    legacy_non_uk = {"network_ok": True, "account_ok": True, "uk_mode": False}
    assert UnifiedMarketTrader._binance_spot_route_gate(legacy_non_uk, "BTCUSDT", None) == (True, [])

    # Legacy diag without new keys + uk_mode=True -> preserves legacy binance_spot_uk_restricted blocker
    legacy_uk = {"network_ok": True, "account_ok": True, "uk_mode": True}
    assert UnifiedMarketTrader._binance_spot_route_gate(legacy_uk, "BTCUSDC", None) == (
        False,
        ["binance_spot_uk_restricted"],
    )
