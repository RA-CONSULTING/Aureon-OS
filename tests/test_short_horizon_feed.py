from __future__ import annotations

import time

import pytest

from aureon.data_feeds.unified_ws_feed import (
    NormalizedTick,
    UnifiedWSFeed,
    binance_subscription_symbol,
    denormalize_symbol,
    parse_coinbase_ticks,
)


def _tick(*, exchange: str, symbol: str, bid: float, ask: float, age: float = 0.0) -> NormalizedTick:
    now = time.time()
    return NormalizedTick(
        symbol=symbol,
        exchange=exchange,
        bid=bid,
        ask=ask,
        last=(bid + ask) / 2.0,
        volume_24h=100.0,
        source_timestamp=now - age,
        received_at=now,
        raw_symbol=symbol.replace("/", ""),
    )


def _isolated_feed() -> UnifiedWSFeed:
    feed = object.__new__(UnifiedWSFeed)
    feed.ticks = {}
    feed.ticks_by_exchange = {}
    feed.callbacks = []
    feed.thought_bus = None
    feed.hft_engine = None
    feed.harmonic_field = None
    return feed


def test_binance_subscription_maps_usd_to_observed_usdt_pair() -> None:
    assert binance_subscription_symbol("BTC/USD") == "BTCUSDT"
    assert binance_subscription_symbol("BTC/USDT") == "BTCUSDT"
    assert binance_subscription_symbol("ETH/BTC") == "ETHBTC"


def test_denormalize_symbol_handles_long_coinbase_bases() -> None:
    assert denormalize_symbol("BTC/USD", "coinbase") == "BTC-USD"
    assert denormalize_symbol("MATIC/USD", "coinbase") == "MATIC-USD"
    assert denormalize_symbol("BONK/USD", "coinbase") == "BONK-USD"
    assert denormalize_symbol("BTC/USD", "kraken") == "XBT/USD"
    assert denormalize_symbol("BTC/USD", "binance") == "BTCUSD"


def test_coinbase_advanced_trade_envelope_is_normalized() -> None:
    message = {
        "channel": "ticker",
        "timestamp": "2026-12-07T14:45:17.352379666Z",
        "sequence_num": 2,
        "events": [
            {
                "type": "update",
                "tickers": [
                    {
                        "type": "ticker",
                        "product_id": "BTC-USD",
                        "price": "46658.83",
                        "best_bid": "46658.31",
                        "best_ask": "46658.32",
                        "volume_24_h": "28546.4",
                        "price_percent_chg_24_h": "1.1",
                    }
                ],
            }
        ],
    }
    ticks = parse_coinbase_ticks(message, received_at=100.0)
    assert len(ticks) == 1
    tick = ticks[0]
    assert tick.exchange == "coinbase"
    assert tick.symbol == "BTC/USD"
    assert tick.bid == 46658.31
    assert tick.ask == 46658.32
    assert tick.volume_24h == 28546.4
    assert tick.source_timestamp == pytest.approx(1796654717.352379)
    assert tick.received_at == 100.0


def test_feed_keeps_latest_tick_per_venue_and_best_fresh_across_venues() -> None:
    feed = _isolated_feed()
    binance = _tick(exchange="binance", symbol="BTC/USDT", bid=100.0, ask=100.2)
    coinbase = _tick(exchange="coinbase", symbol="BTC/USD", bid=100.1, ask=100.12)
    feed._emit(binance)
    feed._emit(coinbase)

    assert feed.ticks["BTC/USDT"] is binance
    assert feed.ticks["BTC/USD"] is coinbase
    assert feed.ticks_by_exchange[("binance", "BTC/USDT")] is binance
    assert feed.ticks_by_exchange[("coinbase", "BTC/USD")] is coinbase
    assert feed.get_best_tick("BTC/USD") is coinbase
    assert feed.get_fresh_ticks("BTC/USD") == [coinbase]
    assert feed.get_fresh_ticks("BTC/USDT") == [binance]


def test_fresh_tick_accessor_excludes_stale_unknown_time() -> None:
    feed = _isolated_feed()
    stale = _tick(exchange="kraken", symbol="BTC/USD", bid=99.9, ask=100.1, age=120.0)
    fresh = _tick(exchange="coinbase", symbol="BTC/USD", bid=100.0, ask=100.1)
    feed._emit(stale)
    feed._emit(fresh)
    assert feed.get_fresh_ticks("BTC/USD") == [fresh]
    assert feed.get_best_tick("BTC/USD") is fresh
