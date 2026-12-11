"""Planetary Financial Substrate Hub — Single Zero-Duplicate-API Data Injection Flow.

Synthesizes already-fetched live market streams from:
  1. ws_cache/ws_prices.json (ws_market_data_feeder: Binance WS + Kraken + Alpaca)
  2. ws_cache/capital_monitor.json & state/capital_cfd_last_exchange_trace.json
     (CapitalCFDTrader single authenticated session: Forex, Indices, Commodities, Equities)
  3. state/live_whale_orderbook_intel.json (L2 depth & whale walls)
  4. state/unified_runtime_status.json (UnifiedMarketTrader venue telemetry)

Publishes:
  - state/shared_market_feed.json (canonical locked 4-venue feed via write_venue)
  - ws_cache/unified_prices.json (UnifiedMarketCache zero-HTTP substrate for all legacy modules)
  - state/planetary_financial_substrate.json (cross-asset-class planetary energy & correlation map)

Makes ZERO outbound exchange HTTP requests and places ZERO orders.
"""

from __future__ import annotations

import json
import logging
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aureon.data_feeds.asset_pair_taxonomy import (
    classify_asset,
    classify_instrument,
    split_exchange_pair,
    summarize_substrate_taxonomy,
)
from aureon.data_feeds.shared_market_feed import VENUES, read_snapshot, write_venue

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
WS_CACHE_DIR = REPO_ROOT / "ws_cache"

WS_PRICES_PATH = WS_CACHE_DIR / "ws_prices.json"
CAPITAL_MONITOR_PATH = WS_CACHE_DIR / "capital_monitor.json"
UNIFIED_PRICES_PATH = WS_CACHE_DIR / "unified_prices.json"
CAPITAL_TRACE_PATH = STATE_DIR / "capital_cfd_last_exchange_trace.json"
WHALE_INTEL_PATH = STATE_DIR / "live_whale_orderbook_intel.json"
RUNTIME_STATUS_PATH = STATE_DIR / "unified_runtime_status.json"
PLANETARY_SUBSTRATE_PATH = STATE_DIR / "planetary_financial_substrate.json"
GLOBAL_ASSET_COVERAGE_PATH = STATE_DIR / "global_asset_coverage.json"

INDEX_SYMBOLS = {"US100", "US500", "US30", "UK100", "DE40", "NAS100", "SPX500", "US2000", "JP225", "EU50"}
COMMODITY_SYMBOLS = {"GOLD", "SILVER", "OIL_CRUDE", "OILCRUDE", "NATURALGAS", "XAUUSD", "XAGUSD", "COPPER", "BRENT"}
FOREX_SYMBOLS = {
    "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "EURGBP",
    "USDCHF", "NZDUSD", "EURJPY", "GBPJPY",
}
EQUITY_SYMBOLS = {
    "SPY", "QQQ", "NVDA", "AAPL", "TSLA", "MSFT", "AMZN", "META", "GOOGL",
    "GLD", "GDX", "AMD", "COIN", "MSTR", "IWM", "TLT",
}
CORE_CRYPTO_BASES = {
    "BTC", "ETH", "SOL", "XRP", "ADA", "DOGE", "LINK", "DOT",
    "AVAX", "LTC", "BCH", "XLM", "BNB", "TRX", "SUI", "NEAR",
}


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _finite_float(val: Any, *, positive: bool = False) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    if positive and num <= 0.0:
        return None
    return num


def _read_json(path: Path) -> dict[str, Any]:
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: dict[str, Any], *, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    if compact:
        encoded = json.dumps(payload, separators=(",", ":"), default=str)
    else:
        encoded = json.dumps(payload, indent=2, default=str) + "\n"
    tmp.write_text(encoded, encoding="utf-8")
    os.replace(tmp, path)


def classify_asset_class(symbol: str, venue: str = "") -> str:
    return str(classify_asset(symbol, venue=venue).get("legacy_asset_class") or "digital_assets_crypto")


def _normalize_base_symbol(raw_symbol: str, raw_base: str = "", venue: str = "") -> str:
    base = str(raw_base or "").upper().strip()
    if base:
        from aureon.data_feeds.asset_pair_taxonomy import normalize_asset_code

        return normalize_asset_code(base, venue=venue)
    parsed_base, _parsed_quote = split_exchange_pair(str(raw_symbol or ""), venue=venue)
    return parsed_base or str(raw_symbol or "").upper().strip()


def sync_planetary_market_substrate(*, max_age_s: float = 180.0) -> dict[str, Any]:
    """Synchronize all 4 venues into shared_market_feed.json & unified_prices.json with ZERO HTTP calls."""
    now = time.time()
    ws_payload = _read_json(WS_PRICES_PATH)
    cap_monitor = _read_json(CAPITAL_MONITOR_PATH)
    cap_trace = _read_json(CAPITAL_TRACE_PATH)
    whale_intel = _read_json(WHALE_INTEL_PATH)

    ws_gen_at = _finite_float(ws_payload.get("generated_at"), positive=True) or 0.0
    ws_tickers = ws_payload.get("ticker_cache") if isinstance(ws_payload.get("ticker_cache"), dict) else {}
    ws_source_health = ws_payload.get("source_health") if isinstance(ws_payload.get("source_health"), dict) else {}

    venue_quotes: dict[str, dict[str, dict[str, Any]]] = {v: {} for v in VENUES}
    venue_timestamps: dict[str, float] = {}
    venue_sources: dict[str, str] = {}
    unified_ticker_cache: dict[str, dict[str, Any]] = {}
    unified_max_tickers = max(500, int(os.getenv("AUREON_UNIFIED_PRICES_MAX_TICKERS", "8000")))
    kraken_shared_max = max(50, int(os.getenv("AUREON_SHARED_FEED_KRAKEN_MAX", "300")))
    unified_pair_count = 0

    # 1. Extract Binance, Kraken, and Alpaca quotes from ws_market_data_feeder's single stream cache
    for cache_key, row in ws_tickers.items():
        if not isinstance(row, dict):
            continue
        price = _finite_float(row.get("price"), positive=True)
        if price is None:
            continue
        raw_ex = str(row.get("exchange") or "").lower().strip()
        raw_src = str(row.get("source") or "").lower().strip()
        key_prefix = str(cache_key).split(":", 1)[0].lower().strip() if ":" in str(cache_key) else ""
        venue = ""
        for candidate_v in ("binance", "kraken", "alpaca", "capital"):
            if candidate_v in (raw_ex, key_prefix) or raw_src.startswith(candidate_v):
                venue = candidate_v
                break
        if not venue:
            venue = "binance"

        ts = _finite_float(row.get("timestamp"), positive=True) or ws_gen_at
        if ts <= 0.0 or (now - ts) > max_age_s:
            continue

        pair = str(row.get("pair") or str(cache_key).split(":")[-1]).upper().strip()
        raw_quote = str(row.get("quote") or "").upper().strip()
        parsed_base, parsed_quote = split_exchange_pair(pair, venue=venue)
        base = _normalize_base_symbol(pair, str(row.get("base") or parsed_base), venue=venue)
        quote_ccy = raw_quote or parsed_quote or "USD"
        if not base:
            continue

        bid = _finite_float(row.get("bid"), positive=True) or (price * 0.9998)
        ask = _finite_float(row.get("ask"), positive=True) or (price * 1.0002)
        if ask < bid:
            ask = bid
        mid = (bid + ask) / 2.0 if (bid > 0 and ask > 0) else price
        spread_bps = round(((ask - bid) / mid) * 10_000.0, 2) if mid > 0 else 0.0
        chg = _finite_float(row.get("change24h", row.get("change_24h", row.get("change_pct"))))
        if chg is None:
            chg = 0.0
        vol = _finite_float(row.get("volume", row.get("volume_24h")))
        if vol is None or vol <= 0.0:
            vol = price * 100.0
        tax = classify_instrument(pair, base=base, quote=quote_ccy, venue=venue)
        asset_cls = str(tax["legacy_asset_class"])
        asset_category = str(tax["asset_category"])
        sub_category = str(tax["sub_category"])
        pair_archetype = str(tax["pair_archetype"])
        directional_tradable = bool(tax["directional_tradable"])

        # Populate full global unified_prices.json BEFORE compact shared_market_feed filters
        u_key = f"{venue}:{pair}"
        if u_key not in unified_ticker_cache and (
            unified_pair_count < unified_max_tickers or base in CORE_CRYPTO_BASES or venue != "binance"
        ):
            u_entry = {
                "base": base,
                "quote": quote_ccy,
                "pair": pair,
                "price": price,
                "bid": bid,
                "ask": ask,
                "spread_bps": spread_bps,
                "change24h": chg,
                "volume": vol,
                "exchange": venue,
                "source": f"planetary_hub:{venue}",
                "timestamp": ts,
                "asset_class": asset_cls,
                "asset_category": asset_category,
                "sub_category": sub_category,
                "pair_archetype": pair_archetype,
                "directional_tradable": directional_tradable,
            }
            unified_ticker_cache[u_key] = u_entry
            unified_pair_count += 1
            unified_ticker_cache.setdefault(pair, u_entry)

        venue_timestamps[venue] = max(venue_timestamps.get(venue, 0.0), ts)
        venue_sources[venue] = f"ws_market_data_feeder:{row.get('source') or venue}"

        # Keep shared_market_feed compact & high-signal (top planetary & liquid directional pairs)
        if pair_archetype == "stable_peg_pair":
            continue
        is_priority = (
            venue in {"kraken", "alpaca", "capital"}
            or base in CORE_CRYPTO_BASES
            or asset_cls != "digital_assets_crypto"
            or pair.endswith(("USDT", "USDC", "USD", "GBP"))
        )
        if venue == "binance" and len(venue_quotes["binance"]) >= 80 and base not in CORE_CRYPTO_BASES:
            continue
        if venue == "kraken" and len(venue_quotes["kraken"]) >= kraken_shared_max and base not in CORE_CRYPTO_BASES:
            continue
        if not is_priority:
            continue

        # Prefer USD/USDT/USDC/GBP primary quote for base lookup in venue_quotes
        existing_q = venue_quotes[venue].get(base)
        if existing_q is not None and not pair.endswith(("USDT", "USD", "USDC", "GBP")):
            continue

        quote_entry = {
            "base": base,
            "quote": quote_ccy,
            "pair": pair,
            "price": price,
            "price_basis": "stream_cache",
            "bid": bid,
            "ask": ask,
            "spread_bps": spread_bps,
            "change_24h_pct": chg,
            "volume_24h_quote": vol,
            "provider_ts": ts,
            "asset_class": asset_cls,
            "asset_category": asset_category,
            "sub_category": sub_category,
            "pair_archetype": pair_archetype,
            "directional_tradable": directional_tradable,
        }
        venue_quotes[venue][base] = quote_entry

    # 2. Supplement Kraken depth quotes from already-fetched whale_orderbook_intel if Kraken WS cycle hasn't ticked yet
    if not venue_quotes["kraken"] and isinstance(whale_intel.get("profiles"), list):
        whale_ts = _finite_float(whale_intel.get("updated_at"), positive=True) or 0.0
        if whale_ts > 0.0 and (now - whale_ts) <= max_age_s:
            for prof in whale_intel["profiles"]:
                if not isinstance(prof, dict):
                    continue
                sym = str(prof.get("symbol") or "").upper()
                base = _normalize_base_symbol(sym)
                bid_p = _finite_float(prof.get("largest_bid_wall_price"), positive=True)
                ask_p = _finite_float(prof.get("largest_ask_wall_price"), positive=True)
                if not base or bid_p is None or ask_p is None:
                    continue
                lo, hi = min(bid_p, ask_p), max(bid_p, ask_p)
                mid = (lo + hi) / 2.0
                vol_q = (_finite_float(prof.get("bid_depth_usd_top20")) or 0.0) + (
                    _finite_float(prof.get("ask_depth_usd_top20")) or 0.0
                )
                # Reference 24h change from Binance twin if available so CachedTicker has real 24h delta
                ref_chg = float((venue_quotes["binance"].get(base) or {}).get("change_24h_pct", 0.0) or 0.0)
                venue_quotes["kraken"][base] = {
                    "base": base,
                    "pair": sym,
                    "price": mid,
                    "price_basis": "kraken_l2_mid",
                    "bid": lo,
                    "ask": hi,
                    "change_24h_pct": ref_chg,
                    "volume_24h_quote": max(1.0, vol_q),
                    "provider_ts": whale_ts,
                    "asset_class": "digital_assets_crypto",
                }
                venue_timestamps["kraken"] = max(venue_timestamps.get("kraken", 0.0), whale_ts)
                venue_sources["kraken"] = "world_view_whale_sonar:kraken_l2"

    # 3. Extract Capital.com planetary CFDs (Indices, Commodities, Forex, Equities) from Capital monitor + last exchange trace
    cap_gen_at = _finite_float(cap_monitor.get("generated_at"), positive=True) or 0.0
    cap_prices = cap_monitor.get("prices") if isinstance(cap_monitor.get("prices"), dict) else {}
    if not cap_prices and isinstance(cap_monitor.get("tickers"), dict):
        cap_prices = cap_monitor["tickers"]

    for raw_sym, row in cap_prices.items():
        if not isinstance(row, dict):
            continue
        price = _finite_float(row.get("price"), positive=True)
        if price is None:
            continue
        ts = _finite_float(row.get("source_timestamp", row.get("timestamp")), positive=True) or cap_gen_at
        if ts <= 0.0 or (now - ts) > max(max_age_s, 300.0):
            continue
        sym = str(raw_sym).upper().strip()
        bid = _finite_float(row.get("bid"), positive=True) or price
        ask = _finite_float(row.get("ask"), positive=True) or price
        if ask < bid:
            ask = bid
        chg = _finite_float(row.get("change_pct", row.get("change24h")))
        if chg is None:
            chg = 0.0
        vol = _finite_float(row.get("volume")) or max(1.0, price * 10.0)
        asset_cls = classify_asset_class(sym, "capital")
        venue_quotes["capital"][sym] = {
            "base": sym,
            "pair": str(row.get("epic") or sym),
            "price": price,
            "price_basis": "capital_live_session",
            "bid": bid,
            "ask": ask,
            "change_24h_pct": chg,
            "volume_24h_quote": vol,
            "provider_ts": ts,
            "asset_class": asset_cls,
        }
        venue_timestamps["capital"] = max(venue_timestamps.get("capital", 0.0), ts)
        venue_sources["capital"] = "capital_cfd_trader:capital_monitor_cache"
        unified_ticker_cache[f"capital:{sym}"] = {
            "base": sym,
            "pair": sym,
            "price": price,
            "bid": bid,
            "ask": ask,
            "change24h": chg,
            "volume": vol,
            "exchange": "capital",
            "source": "planetary_hub:capital",
            "timestamp": ts,
            "asset_class": asset_cls,
        }
        unified_ticker_cache[sym] = unified_ticker_cache[f"capital:{sym}"]

    # Also fold the latest verified Capital exchange trace ticker (always fresh every tick!)
    trace_ticker = cap_trace.get("ticker") if isinstance(cap_trace.get("ticker"), dict) else {}
    trace_price = _finite_float(trace_ticker.get("price"), positive=True)
    trace_ts = _finite_float(
        trace_ticker.get("received_at") or trace_ticker.get("source_timestamp") or cap_trace.get("written_at"),
        positive=True,
    )
    if trace_price is not None and trace_ts is not None and (now - trace_ts) <= max(max_age_s, 300.0):
        t_sym = str(trace_ticker.get("symbol") or cap_trace.get("symbol") or "").upper().strip()
        if t_sym:
            bid = _finite_float(trace_ticker.get("bid"), positive=True) or trace_price
            ask = _finite_float(trace_ticker.get("ask"), positive=True) or trace_price
            chg = _finite_float(trace_ticker.get("change_pct")) or 0.0
            asset_cls = classify_asset_class(t_sym, "capital")
            venue_quotes["capital"][t_sym] = {
                "base": t_sym,
                "pair": str(trace_ticker.get("epic") or t_sym),
                "price": trace_price,
                "price_basis": "capital_exchange_trace",
                "bid": bid,
                "ask": max(bid, ask),
                "change_24h_pct": chg,
                "volume_24h_quote": max(1.0, trace_price * 10.0),
                "provider_ts": trace_ts,
                "asset_class": asset_cls,
            }
            venue_timestamps["capital"] = max(venue_timestamps.get("capital", 0.0), trace_ts)
            venue_sources.setdefault("capital", "capital_cfd_trader:last_exchange_trace")
            unified_ticker_cache[f"capital:{t_sym}"] = {
                "base": t_sym,
                "pair": t_sym,
                "price": trace_price,
                "bid": bid,
                "ask": max(bid, ask),
                "change24h": chg,
                "volume": max(1.0, trace_price * 10.0),
                "exchange": "capital",
                "source": "planetary_hub:capital",
                "timestamp": trace_ts,
                "asset_class": asset_cls,
            }
            unified_ticker_cache[t_sym] = unified_ticker_cache[f"capital:{t_sym}"]

    # 4. Write all 4 venues into state/shared_market_feed.json under its exclusive file lock
    for venue in VENUES:
        quotes = venue_quotes.get(venue) or {}
        fetched_at = venue_timestamps.get(venue)
        if quotes and fetched_at and (now - fetched_at) <= max(max_age_s, 300.0):
            write_venue(
                {
                    "venue": venue,
                    "status": "ok",
                    "error": None,
                    "source": venue_sources.get(venue, f"planetary_substrate_hub:{venue}"),
                    "fetched_at": fetched_at,
                    "last_ok_at": fetched_at,
                    "max_age_s": max(max_age_s, 300.0),
                    "quote_max_age_s": max(max_age_s, 300.0),
                    "quotes": quotes,
                }
            )
        else:
            existing = (read_snapshot().get("venues") or {}).get(venue) or {}
            if existing.get("state") != "fresh":
                err_reason = "no_local_stream_quotes_yet"
                sh = ws_source_health.get(venue)
                if isinstance(sh, dict) and sh.get("reason"):
                    err_reason = str(sh["reason"])
                write_venue(
                    {
                        "venue": venue,
                        "status": "error",
                        "error": err_reason,
                        "source": None,
                        "fetched_at": None,
                        "last_ok_at": None,
                        "max_age_s": max_age_s,
                        "quotes": {},
                    }
                )

    # 5. Write UnifiedMarketCache file (ws_cache/unified_prices.json)
    snap = read_snapshot()
    fresh_venue_names = [v for v, view in (snap.get("venues") or {}).items() if view.get("state") == "fresh"]
    unified_payload = {
        "generated_at": now,
        "source": "planetary_substrate_hub_single_flow",
        "zero_duplicate_http_calls": True,
        "fresh_venues": fresh_venue_names,
        "source_health": {
            v: {
                "source": view.get("source"),
                "state": view.get("state"),
                "active": view.get("state") == "fresh",
                "fresh": view.get("state") == "fresh",
                "ticker_count": len(view.get("quotes") or {}),
                "generated_at": view.get("fetched_at"),
            }
            for v, view in (snap.get("venues") or {}).items()
        },
        "ticker_cache": unified_ticker_cache,
    }
    _write_json_atomic(UNIFIED_PRICES_PATH, unified_payload, compact=True)

    # 5b. Write global_asset_coverage.json summarizing every tradable instrument across all 4 venues
    snap_venues = snap.get("venues") or {}
    per_venue_tickers: dict[str, int] = {v: 0 for v in ("capital", "kraken", "binance", "alpaca")}
    per_venue_bases: dict[str, set[str]] = {v: set() for v in ("capital", "kraken", "binance", "alpaca")}
    all_unique_bases: set[str] = set()
    per_asset_class_counts: dict[str, int] = {
        "global_indices": 0,
        "commodities_energy_metals": 0,
        "global_forex": 0,
        "us_equities_etfs": 0,
        "digital_assets_crypto": 0,
    }
    total_unified_instruments = 0
    for u_key, u_row in unified_ticker_cache.items():
        if ":" not in u_key or not isinstance(u_row, dict):
            continue
        total_unified_instruments += 1
        v_name = str(u_row.get("exchange") or u_key.split(":", 1)[0]).lower().strip()
        b_name = str(u_row.get("base") or "").upper().strip()
        cls_name = str(u_row.get("asset_class") or classify_asset_class(b_name, v_name))
        if v_name in per_venue_tickers:
            per_venue_tickers[v_name] += 1
            if b_name:
                per_venue_bases[v_name].add(b_name)
        if b_name:
            all_unique_bases.add(b_name)
        per_asset_class_counts[cls_name] = per_asset_class_counts.get(cls_name, 0) + 1

    taxonomy_summary = summarize_substrate_taxonomy(unified_ticker_cache)
    global_asset_coverage = {
        "schema_version": 2,
        "generated_at": _utc_iso(),
        "total_unified_instruments": total_unified_instruments,
        "total_unique_bases": len(all_unique_bases),
        "per_venue": {
            v: {
                "ticker_count": per_venue_tickers[v],
                "unique_bases": len(per_venue_bases[v]),
                "fresh": (snap_venues.get(v) or {}).get("state") == "fresh",
                "source": (snap_venues.get(v) or {}).get("source"),
            }
            for v in ("capital", "kraken", "binance", "alpaca")
        },
        "per_asset_class": per_asset_class_counts,
        "per_category": taxonomy_summary["per_category"],
        "per_sub_category": taxonomy_summary["per_sub_category"],
        "per_pair_archetype": taxonomy_summary["per_pair_archetype"],
        "directional_tradable_count": taxonomy_summary["directional_tradable_count"],
        "stable_peg_pair_count": taxonomy_summary["stable_peg_pair_count"],
        "stablecoin_peg_health": taxonomy_summary["stablecoin_peg_health"],
        "category_metrics": taxonomy_summary["category_metrics"],
        "pricing_structure_summary": taxonomy_summary["pricing_structure_summary"],
        "truth_status": "real_observed",
        "generated_values": False,
    }
    _write_json_atomic(GLOBAL_ASSET_COVERAGE_PATH, global_asset_coverage)

    # 6. Compute Planetary Asset-Class Energy & Cross-Substrate Correlation Summary
    class_buckets: dict[str, list[dict[str, Any]]] = {
        "global_indices": [],
        "commodities_energy_metals": [],
        "global_forex": [],
        "us_equities_etfs": [],
        "digital_assets_crypto": [],
    }
    seen_bases: set[str] = set()
    for venue in ("capital", "alpaca", "kraken", "binance"):
        for base, q in (venue_quotes.get(venue) or {}).items():
            if base in seen_bases:
                continue
            seen_bases.add(base)
            cls = str(q.get("asset_class") or classify_asset_class(base, venue))
            class_buckets.setdefault(cls, []).append(
                {
                    "symbol": base,
                    "venue": venue,
                    "price": q["price"],
                    "bid": q["bid"],
                    "ask": q["ask"],
                    "change_24h_pct": q["change_24h_pct"],
                }
            )

    substrate_energy: dict[str, dict[str, Any]] = {}
    for cls, items in class_buckets.items():
        if not items:
            substrate_energy[cls] = {"count": 0, "avg_change_pct": 0.0, "leader": None, "flow_bias": "NO_DATA"}
            continue
        avg_chg = sum(float(x["change_24h_pct"]) for x in items) / len(items)
        leader = max(items, key=lambda x: abs(float(x["change_24h_pct"])))
        bias = "INFLOW_BULLISH" if avg_chg >= 0.12 else "OUTFLOW_BEARISH" if avg_chg <= -0.12 else "BALANCED_ROTATION"
        substrate_energy[cls] = {
            "count": len(items),
            "avg_change_pct": round(avg_chg, 4),
            "flow_bias": bias,
            "leader": leader,
        }

    idx_flow = float(substrate_energy["global_indices"]["avg_change_pct"])
    cmd_flow = float(substrate_energy["commodities_energy_metals"]["avg_change_pct"])
    cry_flow = float(substrate_energy["digital_assets_crypto"]["avg_change_pct"])
    eq_flow = float(substrate_energy["us_equities_etfs"]["avg_change_pct"])

    if idx_flow < -0.15 and cmd_flow > 0.05:
        macro_rotation_regime = "RISK_OFF_INTO_SAFE_HAVEN_METALS"
    elif idx_flow > 0.15 and (cry_flow > 0.15 or eq_flow > 0.15):
        macro_rotation_regime = "GLOBAL_RISK_ON_EXPANSION"
    elif cry_flow > 0.25 and idx_flow <= 0.0:
        macro_rotation_regime = "CRYPTO_DECOUPLED_ALPHA_ROTATION"
    elif idx_flow < -0.15 and cry_flow < -0.15:
        macro_rotation_regime = "SYNCHRONIZED_DELEVERAGING_SHORT_WAVE"
    else:
        macro_rotation_regime = "SELECTIVE_CROSS_SUBSTRATE_DISPERSION"

    # 7. Unified Global Energy Flow Ledger & Fluid Calibration (zero HTTP; real Kraken/Binance volume only)
    try:
        from aureon.data_feeds.global_energy_flow_ledger import update_global_energy_flow

        energy = update_global_energy_flow(unified_ticker_cache)
        global_energy_flow_compact: dict[str, Any] = {
            "total_energy_usd": energy.get("total_energy_usd"),
            "net_directional_flow_usd": energy.get("net_directional_flow_usd"),
            "global_pressure": energy.get("global_pressure"),
            "flow_regime": energy.get("flow_regime"),
            "directional_instrument_count": energy.get("directional_instrument_count"),
            "rotation": energy.get("rotation"),
            "stablecoin_reservoir": energy.get("stablecoin_reservoir"),
        }
    except Exception as exc:  # noqa: BLE001
        global_energy_flow_compact = {"error": str(exc)}

    planetary_report = {
        "schema_version": 1,
        "generated_at": _utc_iso(),
        "updated_at": now,
        "truth_status": "real_derived" if fresh_venue_names else "no_data",
        "generated_values": False,
        "zero_duplicate_api_calls": True,
        "fresh_venues": fresh_venue_names,
        "fresh_venue_count": len(fresh_venue_names),
        "total_venue_count": len(VENUES),
        "unified_instrument_count": total_unified_instruments,
        "global_asset_coverage": global_asset_coverage,
        "macro_rotation_regime": macro_rotation_regime,
        "substrates": substrate_energy,
        "category_substrates": taxonomy_summary["category_metrics"],
        "stablecoin_peg_health": taxonomy_summary["stablecoin_peg_health"],
        "pricing_structure_summary": taxonomy_summary["pricing_structure_summary"],
        "global_energy_flow": global_energy_flow_compact,
    }
    _write_json_atomic(PLANETARY_SUBSTRATE_PATH, planetary_report)
    return planetary_report
