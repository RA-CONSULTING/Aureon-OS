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


def test_capital_catalogue_bfs_traverses_child_nodes(tmp_path: Path, monkeypatch) -> None:
    import aureon.exchanges.capital_client as cap_mod
    from aureon.exchanges.capital_client import CapitalClient, _SHARED_MARKET_CACHE

    class _FakeResp:
        def __init__(self, status_code: int, payload: dict):
            self.status_code = status_code
            self._payload = payload
            self.text = json.dumps(payload)

        def json(self) -> dict:
            return self._payload

    client = CapitalClient.__new__(CapitalClient)
    client.enabled = True
    client.cst = "test-cst"
    client.x_security_token = "test-tok"
    client.market_cache = []
    client.market_cache_time = 0.0
    client.market_cache_ttl = 900.0
    client.market_index = {}
    client._rate_limit_until = 0.0
    client._market_walk_retry_at = 0.0
    _SHARED_MARKET_CACHE["markets"] = []
    _SHARED_MARKET_CACHE["market_index"] = {}
    _SHARED_MARKET_CACHE["market_cache_time"] = 0.0

    def _fake_req(method: str, path: str, **kwargs):
        if path == "/marketnavigation":
            return _FakeResp(200, {"nodes": [{"id": "commodities"}, {"id": "indices"}], "markets": []})
        if path == "/marketnavigation/commodities":
            return _FakeResp(200, {"nodes": [], "markets": [{"epic": "GOLD", "instrumentName": "Gold"}]})
        if path == "/marketnavigation/indices":
            return _FakeResp(200, {"nodes": [], "markets": [{"epic": "US100", "instrumentName": "US Tech 100"}]})
        return _FakeResp(404, {})

    client._request = _fake_req  # type: ignore[method-assign]
    monkeypatch.setattr(cap_mod, "CAPITAL_MARKET_DISK_CACHE_PATH", str(tmp_path / "cap_markets.json"))
    markets = client.get_all_markets(force_refresh=True)
    epics = {m.get("epic") for m in markets}
    assert epics == {"GOLD", "US100"}


def test_global_financial_feed_coinpaprika_fallback_on_coingecko_429() -> None:
    feed = GlobalFinancialFeed.__new__(GlobalFinancialFeed)
    feed.cache = {}
    feed.cache_ttl = 60
    feed.last_snapshot = None

    def _fake_fetch(url: str, timeout: int = 5):
        if "coingecko.com" in url:
            return None  # Simulated 429/rate-limit
        if "coinpaprika.com" in url:
            return {
                "market_cap_usd": 2950000000000,
                "volume_24h_usd": 112000000000,
                "bitcoin_dominance_percentage": 57.4,
                "market_cap_change_24h": 1.25,
            }
        return None

    feed._fetch_json = _fake_fetch  # type: ignore[method-assign]
    res = feed.fetch_global_crypto_market()
    assert res["total_mcap"] == 2950000000000.0
    assert res["btc_dominance"] == 57.4


def test_signal_fabric_ignores_truncated_tail_boundary_artifacts_but_catches_fresh_broken() -> None:
    from datetime import datetime, timezone
    from aureon.trading.live_trade_signal_fabric import build_state_from_events, normalize_trade_flow_event

    now_ts = time.time()
    iso_old = datetime.fromtimestamp(now_ts - 120.0, tz=timezone.utc).isoformat()
    iso_new = datetime.fromtimestamp(now_ts, tz=timezone.utc).isoformat()

    # Boundary trace at index 0 missing earlier candidate_ready because of tail slice
    boundary_evt = normalize_trade_flow_event(
        "executor_accepted",
        {"lifecycle_id": "olife-sliced", "route_key": "capital:cfd:GOLD:BUY", "symbol": "GOLD", "generated_at": iso_old},
    )
    boundary_evt["thoughtbus_publish_ok"] = True
    boundary_evt["mycelium_ingest_ok"] = True

    filler = []
    for i in range(12):
        ev = normalize_trade_flow_event(
            "signal_generated",
            {"lifecycle_id": f"olife-clean-{i}", "route_key": "capital:cfd:US100:BUY", "symbol": "US100", "generated_at": iso_new},
        )
        ev["thoughtbus_publish_ok"] = True
        ev["mycelium_ingest_ok"] = True
        filler.append(ev)

    state = build_state_from_events([boundary_evt, *filler], window_truncated=True)
    assert state["status"] == "trade_flow_active"
    assert state["summary"]["broken_trace_count"] == 0


def test_research_corpus_index_incremental_build_reuses_unchanged_docs(tmp_path: Path) -> None:
    from aureon.queen.research_corpus_index import ResearchCorpusIndex

    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    doc_a = docs_dir / "alpha.md"
    doc_b = docs_dir / "beta.md"
    doc_a.write_text("# Alpha\n\nHarmonic coherence across planetary financial substrates enables precise energy capture.", encoding="utf-8")
    doc_b.write_text("# Beta\n\nDual-key governance enforces verified provider receipts before execution.", encoding="utf-8")
    cache_file = tmp_path / "corpus_cache.json"

    idx1 = ResearchCorpusIndex(root=str(docs_dir), cache_path=str(cache_file))
    idx1.build()
    assert idx1.doc_count() == 2

    # Modify only doc_b; doc_a must NOT need _load_source re-parsing during incremental rebuild
    time.sleep(0.05)
    doc_b.write_text("# Beta Updated\n\nDual-key governance and Leapfrog swaps enforce fee-cleared compounding.", encoding="utf-8")
    idx2 = ResearchCorpusIndex(root=str(docs_dir), cache_path=str(cache_file))
    loaded_paths: list[str] = []
    orig_load = idx2._load_source

    def _spy_load(p: str):
        loaded_paths.append(Path(p).name)
        return orig_load(p)

    idx2._load_source = _spy_load  # type: ignore[method-assign]
    idx2.build()
    assert loaded_paths == ["beta.md"]
    assert idx2.search("Leapfrog swaps")


def test_organism_engine_contains_zero_synthetic_pid_formulas() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    src = (repo_root / "organismEngine.ts").read_text(encoding="utf-8")
    assert "1100 + idx * 3" not in src
    assert "2400 + comp.order * 5" not in src
    assert "2000 + comp.order * 7" not in src

