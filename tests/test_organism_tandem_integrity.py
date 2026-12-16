from __future__ import annotations

import json
import os
import threading
import time
import uuid
from pathlib import Path
from unittest.mock import patch

from aureon.command_centers.aureon_strategic_war_planner import BoardState, LookbackEngine
from aureon.core.aureon_chirp_bus import (
    ChirpDirection,
    ChirpPacket,
    ChirpRingBuffer,
    ChirpType,
    _segment_size_matches,
    ring_segment_size,
)
from aureon.data_feeds.global_financial_feed import GlobalFinancialFeed
from aureon.harmonic.aureon_hft_harmonic_mycelium import HFTHarmonicEngine
from aureon.intelligence.aureon_unified_decision_engine import (
    DecisionReason,
    DecisionType,
    SignalInput,
    UnifiedDecisionEngine,
)
from aureon.portfolio.aureon_real_portfolio_tracker import (
    _operational_io_suppressed,
    _suppressed_portfolio_view,
)
from aureon.trading.full_cycle_now_leapfrog_underwriter import run_full_cycle_underwriter


def test_chirp_bus_initializes_and_roundtrips_on_current_platform() -> None:
    expected = ring_segment_size(512)
    assert _segment_size_matches(expected, expected) is True
    assert _segment_size_matches(0, expected) is False
    assert _segment_size_matches(expected + 16384, expected) is False

    seg_name = f"aureon_test_tandem_{uuid.uuid4().hex[:12]}"
    owner = ChirpRingBuffer(name=seg_name, create=True)
    attacher = None
    try:
        assert owner._initialized is True
        attacher = ChirpRingBuffer(name=seg_name, create=False)
        assert attacher._initialized is True
        pkt = ChirpPacket(
            message_type=ChirpType.OPPORTUNITY,
            direction=ChirpDirection.UP,
            coherence=0.92,
            confidence=0.88,
            symbol_id=42,
        ).to_bytes()
        assert owner.write(pkt) is True
        assert attacher.read() == pkt
    finally:
        if attacher is not None:
            attacher.close()
        owner.close()


def test_real_portfolio_tracker_suppresses_io_in_shared_substrate_mode() -> None:
    with patch.dict(os.environ, {"AUREON_SHARED_SUBSTRATE_ONLY": "1"}, clear=False):
        assert _operational_io_suppressed() is True
    view = _suppressed_portfolio_view()
    for key in ("total_usd", "pnl", "cumulative_net", "pnl_pct"):
        assert key in view


def test_hft_harmonic_engine_initializes_inside_worker_thread_without_event_loop() -> None:
    result: dict[str, object] = {}

    def _worker() -> None:
        try:
            eng = HFTHarmonicEngine()
            result["ok"] = eng.event_loop is not None
        except Exception as exc:
            result["err"] = repr(exc)

    t = threading.Thread(target=_worker, name="test-hft-worker-thread")
    t.start()
    t.join(timeout=15.0)
    assert not t.is_alive()
    assert result.get("err") is None
    assert result.get("ok") is True


def test_unified_decision_engine_reports_nonzero_directional_confidence_for_sell() -> None:
    eng = UnifiedDecisionEngine()
    eng.add_signal(SignalInput("seer_oracle", "XAUUSD", "bearish", 0.85))
    eng.add_signal(SignalInput("momentum_scanner", "XAUUSD", "bearish", 0.75))

    bull_c, bear_c, direction = eng.analyze_directional_signals("XAUUSD")
    assert direction == "bearish"
    assert bull_c == 0.0
    assert bear_c > 0.70

    # SELL decision must carry true bearish conviction (~0.80), never 0.00
    sell_dec = eng.generate_decision("XAUUSD", DecisionType.SELL, DecisionReason.SIGNAL_STRENGTH)
    assert sell_dec is not None
    assert sell_dec.confidence > 0.70

    # BUY decision on purely bearish signals must still be blocked by risk gate
    buy_dec = eng.generate_decision("XAUUSD", DecisionType.BUY, DecisionReason.SIGNAL_STRENGTH)
    assert buy_dec is None


def test_global_financial_feed_yahoo_v8_chart_fallback_when_v7_empty() -> None:
    feed = GlobalFinancialFeed.__new__(GlobalFinancialFeed)
    feed.cache = {}
    feed.cache_ttl = 60

    def _fake_fetch(url: str, timeout: int = 5):
        if "/v7/finance/quote" in url:
            return None
        if "%5EVIX" in url:
            return {"chart": {"result": [{"meta": {"regularMarketPrice": 24.5, "chartPreviousClose": 20.0}}]}}
        if "DX-Y.NYB" in url:
            return {"chart": {"result": [{"meta": {"regularMarketPrice": 105.8, "chartPreviousClose": 105.0}}]}}
        return None

    feed._fetch_json = _fake_fetch  # type: ignore[method-assign]
    quotes = feed.fetch_yahoo_quotes("^VIX,^DXY")
    assert quotes["^VIX"]["price"] == 24.5
    assert quotes["^DXY"]["price"] == 105.8
    assert quotes["^VIX"]["change_pct"] > 20.0


def test_full_cycle_underwriter_overlays_fresh_ws_cache_quotes(tmp_path: Path) -> None:
    state_dir = tmp_path / "state"
    ws_dir = tmp_path / "ws_cache"
    state_dir.mkdir(parents=True)
    ws_dir.mkdir(parents=True)

    stale_ts = time.time() - 180.0
    fresh_ts = time.time() - 2.0
    (state_dir / "shared_market_feed.json").write_text(
        json.dumps(
            {
                "updated_at": stale_ts,
                "venues": {
                    "kraken": {
                        "fetched_at": stale_ts,
                        "quotes": {
                            "SOL": {"pair": "SOLUSD", "price": 140.0, "bid": 139.9, "ask": 140.1, "change_24h_pct": 1.0},
                        },
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    (ws_dir / "ws_prices.json").write_text(
        json.dumps(
            {
                "generated_at": fresh_ts,
                "ticker_cache": {
                    "kraken:SOLUSD": {
                        "exchange": "kraken",
                        "pair": "SOLUSD",
                        "base": "SOL",
                        "price": 152.0,
                        "bid": 151.95,
                        "ask": 152.05,
                        "change24h": 3.5,
                        "timestamp": fresh_ts,
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    (ws_dir / "capital_monitor.json").write_text(
        json.dumps(
            {
                "tickers": {
                    "SILVER": {
                        "symbol": "SILVER",
                        "price": 32.5,
                        "bid": 32.49,
                        "ask": 32.51,
                        "change_pct": 1.8,
                        "source_timestamp": fresh_ts,
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    out = run_full_cycle_underwriter(state_dir=state_dir, publish_bus=False)
    assert out["summary"]["now_freshness_w"] > 0.85
    cap_l1 = out["exchange_layer_matrix"]["venues"]["capital"]["layers"]["L1_data_intake"]
    assert cap_l1["now_freshness_w"] > 0.85


def test_war_planner_lookback_exits_insufficient_data_with_two_states() -> None:
    lb = LookbackEngine()
    now = time.time()
    lb.record_state(BoardState(timestamp=now - 60.0, symbol="BTCUSD", current_price=88000.0, momentum_1m=0.1, volume_ratio=1.0))
    lb.record_state(BoardState(timestamp=now, symbol="BTCUSD", current_price=88880.0, momentum_1m=0.35, volume_ratio=1.4))
    pred = lb.predict_forward("BTCUSD")
    assert pred["pattern"] != "INSUFFICIENT_DATA"
    assert pred["confidence"] > 0.0
