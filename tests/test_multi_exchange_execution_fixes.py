"""Mock-only regression tests for multi-exchange execution fixes:
1. Kraken spot $5 configurable floor (replacing hardcoded $63) + ASSETUSD->ASSETUSDC split + pair resolution.
2. Stale kraken_tick_inflight / capital_tick_inflight abandon recovery with run_id isolation.
3. Capital.com stale unidentified empty-deal_reference pending reconciliation cleanup (fail-closed when open).
4. Multi-venue candidate diversity in active_order_flow and round-robin executor interleaving.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path
from unittest.mock import MagicMock

from aureon.exchanges.capital_cfd_trader import CapitalCFDTrader
from aureon.exchanges.kraken_client import KrakenClient
from aureon.exchanges.unified_market_trader import UnifiedMarketTrader


def test_kraken_spot_allows_small_live_buy_and_blocks_below_5_usd(monkeypatch):
    monkeypatch.delenv("KRAKEN_SPOT_MIN_TRADE_USD", raising=False)
    monkeypatch.delenv("UNIFIED_KRAKEN_SPOT_MIN_QUOTE_USD", raising=False)
    client = KrakenClient.__new__(KrakenClient)
    client.dry_run = False
    client._resolve_pair = lambda sym: ("XBTUSDC", {"ordermin": "0.00005", "lot_decimals": 8})
    client.best_price = lambda sym: {"price": 50000.0}
    client._format_order_value = lambda v: f"{v:.8f}"
    submitted_calls = []

    def _fake_private(endpoint, params):
        submitted_calls.append((endpoint, dict(params)))
        return {"txid": ["OABCDE-12345-FGHIJK"], "descr": {"order": "buy 0.00016 XBTUSDC @ market"}}

    client._private = _fake_private
    client._submission_order_receipt = lambda res, **kw: {"orderId": res["txid"][0], "status": "submitted", "submitted": True}

    # $3.00 is below $5.00 Kraken floor -> blocked cleanly
    low = client.place_market_order("XBTUSDC", "buy", quote_qty=3.0)
    assert low.get("error") == "below_minimum_trade_value"
    assert low.get("min") == 5.0
    assert not submitted_calls

    # $8.00 passes the $5.00 floor (previously blocked by hardcoded $63.0) -> submitted
    ok = client.place_market_order("XBTUSDC", "buy", quote_qty=8.0)
    assert ok.get("orderId") == "OABCDE-12345-FGHIJK"
    assert len(submitted_calls) == 1


def test_kraken_spot_symbol_for_quote_does_not_mangle_assetusd():
    trader = UnifiedMarketTrader.__new__(UnifiedMarketTrader)
    assert trader._kraken_spot_symbol_for_quote("ASSETUSD", "USDC") == "ASSETUSDC"
    assert trader._kraken_spot_symbol_for_quote("BTCUSD", "USDC") == "XBTUSDC"
    assert trader._kraken_spot_symbol_for_quote("PAXGUSD", "USD") == "PAXGUSD"


def test_stale_kraken_tick_inflight_abandons_and_recovers(monkeypatch):
    import aureon.exchanges.unified_market_trader as umt

    monkeypatch.setattr(umt, "KRAKEN_TICK_TIMEOUT_SEC", 0.5)
    monkeypatch.setattr(umt, "KRAKEN_TICK_ABANDON_SEC", 2.0)

    trader = UnifiedMarketTrader.__new__(UnifiedMarketTrader)
    trader._kraken_tick_lock = threading.Lock()
    trader._kraken_tick_inflight = {
        "run_id": "stale-run-0",
        "running": True,
        "started_at": time.time() - 500.0,
        "started_at_iso": "2026-12-13T06:44:07",
        "timeout_sec": 0.5,
    }
    trader._latest_kraken_tick_state = {}
    mock_kraken = MagicMock()
    mock_kraken.tick.return_value = [{"symbol": "BTCUSD", "pnl": 0.05}]
    trader.kraken = mock_kraken

    closed, state = trader._run_kraken_tick_with_timeout()
    assert state["ok"] is True
    assert state["abandoned_prior_tick"] is True
    assert len(closed) == 1
    assert trader._kraken_tick_inflight["running"] is False


def test_capital_reconcile_clears_stale_unidentified_when_flat_and_keeps_when_open(tmp_path: Path):
    trader = CapitalCFDTrader.__new__(CapitalCFDTrader)
    trader._execution_journal_lock = threading.Lock()
    trader._execution_journal_loaded = True
    trader._execution_journal_blocked = False
    trader._execution_journal_error = ""
    trader._pending_execution_path = tmp_path / "pending.json"
    trader._pending_executions = {}
    trader._completed_executions = {}
    trader._write_execution_journal = lambda: True

    stale_pending = {
        "lifecycle_id": "olife-zombie-1",
        "purpose": "open_position",
        "symbol": "US100",
        "epic": "US100",
        "deal_reference": "",
        "submitted_at": time.time() - 600.0,
        "status": "pending_reconciliation",
    }
    trader._pending_executions["unidentified:olife-zombie-1"] = dict(stale_pending)

    # Case 1: broker shows US100 IS open -> must stay fail-closed (pending_reconciliation)
    mock_client_open = MagicMock()
    mock_client_open.get_positions.return_value = [{"market": {"epic": "US100"}, "position": {"size": 0.1}}]
    trader.client = mock_client_open
    out_open = trader._reconcile_pending_record(dict(stale_pending))
    assert out_open["status"] == "pending_reconciliation"
    assert "unidentified:olife-zombie-1" in trader._pending_executions

    # Case 2: broker confirms flat inventory -> expires cleanly out of pending
    mock_client_flat = MagicMock()
    mock_client_flat.get_positions.return_value = []
    trader.client = mock_client_flat
    out_flat = trader._reconcile_pending_record(dict(stale_pending))
    assert out_flat["status"] == "expired_without_open_inventory"
    assert out_flat["reason"] == "broker_inventory_flat_after_missing_deal_reference"
    assert "unidentified:olife-zombie-1" not in trader._pending_executions


def test_diverse_order_flow_and_round_robin_prevent_kraken_starvation():
    # 25 Kraken-only altcoins ranked ahead of Alpaca, Binance, Capital, and Kraken Margin rows
    ranked = []
    for i in range(25):
        ranked.append({
            "symbol": f"ALT{i}USD",
            "execution_routes": [{"venue": "kraken", "market_type": "spot", "symbol": f"ALT{i}USD", "ready": True}],
        })
    ranked.append({
        "symbol": "BTCUSD",
        "execution_routes": [
            {"venue": "kraken", "market_type": "spot", "symbol": "XBTUSD", "ready": True},
            {"venue": "kraken", "market_type": "margin", "symbol": "XBTUSD", "ready": True},
            {"venue": "alpaca", "market_type": "spot", "symbol": "BTC/USD", "ready": True},
            {"venue": "binance", "market_type": "spot", "symbol": "BTCUSDC", "ready": True},
        ],
    })
    ranked.append({
        "symbol": "GOLD",
        "execution_routes": [{"venue": "capital", "market_type": "cfd", "symbol": "GOLD", "ready": True}],
    })

    selected = UnifiedMarketTrader._select_diverse_order_flow(ranked, base_limit=20, per_venue_min=2)
    syms = [row["symbol"] for row in selected]
    # Top 20 order preserved verbatim at the front
    assert syms[:20] == [f"ALT{i}USD" for i in range(20)]
    # Multi-venue rows beyond index 20 are retained
    assert "BTCUSD" in syms
    assert "GOLD" in syms

    # Round-robin interleaving gives every ready venue a slot in the first 5 dispatches
    pairs = [(item, r) for item in selected for r in item["execution_routes"] if r["ready"]]
    ordered = UnifiedMarketTrader._interleave_by_venue(
        pairs,
        lambda p: f"{p[1]['venue']}:{p[1]['market_type']}",
    )
    first_five_venues = [f"{r['venue']}:{r['market_type']}" for _item, r in ordered[:5]]
    assert set(first_five_venues) == {
        "kraken:spot",
        "kraken:margin",
        "alpaca:spot",
        "binance:spot",
        "capital:cfd",
    }


def test_live_runtime_unity_supplies_kraken_margin_order_and_margin_close_plans():
    from types import SimpleNamespace
    from aureon.governance.live_runtime_unity import (
        LiveRuntimeUnityPlanSupplier,
        build_live_legacy_capabilities,
    )
    from aureon.trading.unified_exchange_client import (
        GovernedMultiExchangeClient,
        UnifiedEcosystemMutationRequest,
    )

    caps = build_live_legacy_capabilities()
    cap_ids = {c.capability_id for c in caps}
    assert "legacy-capability:unified-exchange:kraken:margin-order:entry" in cap_ids
    assert "legacy-capability:unified-exchange:kraken:margin-order:exit" in cap_ids
    assert "legacy-capability:unified-exchange:kraken:margin-close:quantity" in cap_ids
    assert "legacy-capability:unified-exchange:kraken:margin-close:full" in cap_ids
    # Verify all (source_file, source_symbol) pairs are unique so LegacyEconomicUnityGateway accepts them
    source_routes = [(c.source_file, c.source_symbol) for c in caps]
    assert len(source_routes) == len(set(source_routes))

    supplier = LiveRuntimeUnityPlanSupplier()
    supplier._current_provider_moment = lambda: SimpleNamespace(
        provider_receipt_ids=("receipt-test-1",),
        hnc_receipt_id="hnc-test-1",
        auris_receipt_id="auris-test-1",
        provider_moment_digest="a" * 64,
        source_timestamp=1_700_000_000.0,
    )

    req_open = UnifiedEcosystemMutationRequest.build(
        exchange="kraken",
        operation="MARGIN_ORDER",
        purpose="ENTRY",
        symbol="XBTUSDT",
        side="SELL",
        order_type="market",
        quantity="0.0005",
        reduce_only=False,
        leverage=2,
    )
    plan_open = supplier.supply_unity_plan(req_open)
    assert GovernedMultiExchangeClient._plan_matches(plan_open, req_open)
    assert plan_open.path == "/0/private/AddOrder"
    assert plan_open.operation == "MARGIN_ORDER"
    import json
    body_open = json.loads(plan_open.body_json)
    assert body_open == {
        "leverage": "2",
        "ordertype": "market",
        "pair": "XBTUSDT",
        "trading_agreement": "agree",
        "type": "sell",
        "volume": "0.0005",
    }

    req_close = UnifiedEcosystemMutationRequest.build(
        exchange="kraken",
        operation="MARGIN_CLOSE",
        purpose="CONTAINMENT",
        symbol="XBTUSDT",
        side="BUY",
        order_type="market",
        quantity="0.0005",
        reduce_only=True,
        leverage=2,
    )
    plan_close = supplier.supply_unity_plan(req_close)
    assert GovernedMultiExchangeClient._plan_matches(plan_close, req_close)
    assert plan_close.reduce_only is True
    assert plan_close.operation == "MARGIN_CLOSE"
    body_close = json.loads(plan_close.body_json)
    assert body_close == {
        "leverage": "2",
        "ordertype": "market",
        "pair": "XBTUSDT",
        "reduce_only": "true",
        "trading_agreement": "agree",
        "type": "buy",
        "volume": "0.0005",
    }


def test_hnc_field_tail_reader_handles_large_files_trailing_blanks_and_long_lines(tmp_path):
    from aureon.core.hnc_field import _read_last_nonempty_line

    trace = tmp_path / "trace.jsonl"
    # Multi-chunk file with trailing blank lines
    payload = '{"seq": 9999, "coherence_gamma": 0.742}\n'
    with trace.open("wb") as fh:
        for i in range(400):
            fh.write(f'{{"seq": {i}, "pad": "{"x" * 100}"}}\n'.encode("utf-8"))
        fh.write(payload.encode("utf-8"))
        fh.write(b"\n   \r\n\n")
    assert _read_last_nonempty_line(trace, initial_chunk_bytes=1024) == payload.strip()

    # Single line longer than initial_chunk_bytes
    long_trace = tmp_path / "long_trace.jsonl"
    long_line = '{"seq": 1, "blob": "' + ("z" * 10000) + '"}'
    long_trace.write_text(f'{{"seq": 0}}\n{long_line}\n', encoding="utf-8")
    assert _read_last_nonempty_line(long_trace, initial_chunk_bytes=1024) == long_line

    # Single-line tiny file without trailing newline
    tiny = tmp_path / "tiny.jsonl"
    tiny.write_text('{"seq": 1}', encoding="utf-8")
    assert _read_last_nonempty_line(tiny, initial_chunk_bytes=1024) == '{"seq": 1}'


