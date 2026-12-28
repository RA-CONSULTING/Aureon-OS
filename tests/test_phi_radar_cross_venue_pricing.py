"""Regression tests for Phi-Radar cross-venue position pricing and scale guards."""

from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
RADAR_DIR = ROOT / "aureon_radar"


def _load_module(name: str, filename: str):
    if str(RADAR_DIR) not in sys.path:
        sys.path.insert(0, str(RADAR_DIR))
    existing = sys.modules.get(name)
    existing_file = getattr(existing, "__file__", None) if existing is not None else None
    target = (RADAR_DIR / filename).resolve()
    if existing_file and Path(existing_file).resolve() == target:
        return existing
    spec = importlib.util.spec_from_file_location(name, target)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _minimal_radar(phi):
    radar = phi.AureonPhiRadar.__new__(phi.AureonPhiRadar)
    radar.live_positions = []
    radar.honey_ladder = SimpleNamespace(honey_pot=None, max_hold_seconds=3600)
    radar.router = SimpleNamespace()
    radar._dtp_should_exit = lambda pot, px: (False, "no dtp")
    return radar


def _alpaca_pot(symbol: str, entry: float, target: float):
    return SimpleNamespace(
        active=True,
        deal_id=symbol,
        symbol=symbol,
        direction="LONG",
        entry_price=entry,
        target_price=target,
        size=0.002,
        opened_at=time.time(),
        max_hold_seconds=3600,
        venue="alpaca",
    )


def test_alpaca_positions_use_alpaca_marks_and_ignore_unscaled_capital_quotes():
    phi = _load_module("aureon_phi_radar_cross_venue_test", "aureon_phi_radar.py")
    radar = _minimal_radar(phi)

    msft = _alpaca_pot("MSFT", entry=465.87, target=698.81)
    meta = _alpaca_pot("META", entry=730.77, target=1096.15)
    radar.live_positions = [msft, meta]

    # Poisoned Capital.com prices must never be used for Alpaca positions.
    poisoned = {"MSFT": 46500.0, "META": 2278.0}
    radar._get_price = lambda sym, **_kw: poisoned[sym]

    close_calls = []
    radar.router.close_position = lambda **kw: (close_calls.append(kw), {"success": True})[1]
    radar.router.get_open_positions = lambda: [
        {
            "deal_id": "MSFT",
            "symbol": "MSFT",
            "direction": "BUY",
            "size": 0.002,
            "entry_price": 465.87,
            "current_price": 465.00,
            "unrealized_plpc": -0.0018,
            "venue": "alpaca",
        },
        {
            "deal_id": "META",
            "symbol": "META",
            "direction": "BUY",
            "size": 0.002,
            "entry_price": 730.77,
            "current_price": 731.00,
            "unrealized_plpc": 0.0003,
            "venue": "alpaca",
        },
    ]

    radar._check_honey_pot()

    assert close_calls == []
    assert [p.symbol for p in radar.live_positions] == ["MSFT", "META"]


def test_scale_guard_blocks_unverified_jump_fail_closed(monkeypatch):
    phi = _load_module("aureon_phi_radar_cross_venue_test", "aureon_phi_radar.py")
    price_feed = _load_module("aureon_price_feed", "aureon_price_feed.py")
    radar = _minimal_radar(phi)

    msft = _alpaca_pot("MSFT", entry=465.0, target=470.0)
    radar.live_positions = [msft]

    close_calls = []
    radar.router.close_position = lambda **kw: (close_calls.append(kw), {"success": True})[1]
    radar.router.get_open_positions = lambda: []
    radar.router._alpaca_adapter = lambda: None

    # Even if the fallback public feed somehow returned an unscaled 100x quote
    # without broker PnL confirmation, SCALE_GUARD must refuse the exit.
    monkeypatch.setattr(price_feed, "get_price", lambda sym, **_kw: 46500.0)

    radar._check_honey_pot()

    assert close_calls == []
    assert [p.symbol for p in radar.live_positions] == ["MSFT"]


def test_price_feed_us_equity_scaling_and_epic_mismatch_rejection(monkeypatch):
    price_feed = _load_module("aureon_price_feed", "aureon_price_feed.py")
    price_feed._price_cache.clear()

    assert price_feed.CAPITAL_SCALE["MSFT"] == 0.01
    assert price_feed.CAPITAL_SCALE["AMD"] == 0.01
    assert price_feed.CAPITAL_SCALE["AMZN"] == 0.01

    yahoo_refs = {"MSFT": 465.0, "META": 730.77}
    monkeypatch.setattr(price_feed, "_fetch_yahoo", lambda sym: yahoo_refs.get(sym.upper()))

    class _FakeCapitalConnector:
        def get_ticker(self, sym):
            if sym == "MSFT":
                return {"price": 46500.0}
            if sym == "META":
                return {"price": 2278.0}
            return None

    fake = _FakeCapitalConnector()
    msft_px = price_feed.get_price("MSFT", capital_connector=fake, prefer_capital=True)
    meta_px = price_feed.get_price("META", capital_connector=fake, prefer_capital=True)

    assert msft_px == pytest.approx(465.0)
    assert meta_px == pytest.approx(730.77)
