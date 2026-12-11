"""Unified Global Energy Flow Ledger & Fluid Calibration Engine.

Computes a zero-HTTP, deterministic global energy & capital-flow ledger across all
4 unified venues (Kraken, Binance, Capital.com, Alpaca) from ``ws_cache/unified_prices.json``.

Key guarantees:
  - Zero outbound HTTP requests; zero orders placed.
  - Strict USD-normalization of quote volumes (EUR, GBP, BTC, ETH, BNB, SOL, XRP, etc.)
    exclusively for venues with real provider volume (Kraken, Binance).
  - Never fabricates volume for Capital.com or Alpaca; their instruments are tracked
    for directional price movement and tallied in ``volume_unavailable_instruments``.
  - Separates ``stable_peg_pair`` instruments into ``stablecoin_reservoir`` so peg
    turnover never pollutes directional category pressure or rotation math.
  - Computes per-bucket energy share, share delta, net flow, pressure, turbulence,
    viscosity, kinetic velocity, global Reynolds fluid regime, and rolling JSONL history.
"""

from __future__ import annotations

import json
import math
import os
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from aureon.data_feeds.asset_pair_taxonomy import (
    FIAT_CURRENCIES,
    STABLECOIN_PEG_MAP,
    classify_instrument,
    taxonomy_bucket,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
GLOBAL_ENERGY_FLOW_PATH = STATE_DIR / "global_energy_flow.json"
GLOBAL_ENERGY_FLOW_HISTORY_PATH = STATE_DIR / "global_energy_flow_history.jsonl"

REAL_VOLUME_VENUES: set[str] = {"kraken", "binance"}
USD_LIKE: set[str] = {
    "USD",
    "USDT",
    "USDC",
    "FDUSD",
    "TUSD",
    "BUSD",
    "USDP",
    "PYUSD",
    "RLUSD",
    "USDS",
    "USDE",
    "DAI",
    "USDG",
    "USD1",
}
CRYPTO_QUOTE_BASES: frozenset[str] = frozenset({"BTC", "ETH", "BNB", "SOL", "XRP"})
_VENUE_RATE_PRIORITY: dict[str, int] = {"kraken": 4, "binance": 3, "capital": 2, "alpaca": 1}


def _utc_iso(ts: float | None = None) -> str:
    if ts is None:
        return datetime.now(timezone.utc).isoformat()
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).isoformat()


def _finite(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def _clamp(val: float, lo: float = -1.0, hi: float = 1.0) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _read_json_safe(path: Path) -> dict[str, Any]:
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    encoded = json.dumps(payload, indent=2, default=str) + "\n"
    tmp.write_text(encoded, encoding="utf-8")
    last_err: Exception | None = None
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as exc:
            last_err = exc
            time.sleep(0.03 * (attempt + 1))
    try:
        path.write_text(encoded, encoding="utf-8")
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    except Exception:
        if last_err is not None:
            raise last_err
        raise


def _write_text_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    last_err: Exception | None = None
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as exc:
            last_err = exc
            time.sleep(0.03 * (attempt + 1))
    try:
        path.write_text(text, encoding="utf-8")
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    except Exception:
        if last_err is not None:
            raise last_err
        raise


def _build_quote_usd_rates(parsed_rows: list[dict[str, Any]]) -> dict[str, float]:
    """Derive quote-currency -> USD conversion rates solely from unified ticker cache rows."""
    rates: dict[str, float] = {q: 1.0 for q in USD_LIKE}
    best_prio: dict[str, int] = {q: 10 for q in USD_LIKE}

    for item in parsed_rows:
        base = item["base"]
        quote = item["quote"]
        price = item["price"]
        venue = item["venue"]
        prio = _VENUE_RATE_PRIORITY.get(venue, 0)

        # Fiat X priced in USD-like (e.g. EURUSD -> EUR = price)
        if base in FIAT_CURRENCIES and base != "USD" and quote in USD_LIKE and price > 0.0:
            if prio >= best_prio.get(base, -1):
                rates[base] = price
                best_prio[base] = prio
        # USD priced in Fiat X (e.g. USDJPY -> JPY = 1 / price)
        elif base == "USD" and quote in FIAT_CURRENCIES and quote != "USD" and price > 0.0:
            if prio >= best_prio.get(quote, -1):
                rates[quote] = 1.0 / price
                best_prio[quote] = prio
        # Crypto quote bases (BTC/ETH/BNB/SOL/XRP) priced in USD-like (prefer kraken then binance)
        elif base in CRYPTO_QUOTE_BASES and quote in USD_LIKE and price > 0.0:
            if prio > best_prio.get(base, -1):
                rates[base] = price
                best_prio[base] = prio

    # Propagate fiat rates to fiat-pegged stablecoins (e.g. EURC/EURT/EURI -> EUR rate)
    for stable_code, peg_ccy in STABLECOIN_PEG_MAP.items():
        if stable_code not in rates and peg_ccy in rates:
            rates[stable_code] = rates[peg_ccy]

    return rates


def compute_global_energy_flow(
    ticker_cache: Mapping[str, Any],
    *,
    previous: Mapping[str, Any] | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    """Compute a unified global energy flow and fluid-regime snapshot from ticker_cache."""
    now_ts = time.time() if now is None else float(now)
    prev_map = previous if isinstance(previous, Mapping) else {}
    prev_buckets = prev_map.get("buckets") if isinstance(prev_map.get("buckets"), Mapping) else {}
    prev_price_mem = prev_map.get("price_memory") if isinstance(prev_map.get("price_memory"), Mapping) else {}
    prev_updated_at = _finite(prev_map.get("updated_at"), 0.0)
    interval_sec = (now_ts - prev_updated_at) if prev_updated_at > 0.0 else 0.0
    kinetic_valid = bool(prev_price_mem) and (5.0 <= interval_sec <= 900.0)

    # First pass: parse & deduplicate venue:pair entries with price > 0
    seen: set[str] = set()
    parsed_rows: list[dict[str, Any]] = []
    for raw_key, entry in (ticker_cache or {}).items():
        if not isinstance(entry, Mapping):
            continue
        k_str = str(raw_key)
        if ":" not in k_str:
            continue
        venue = str(entry.get("exchange") or k_str.split(":", 1)[0]).lower().strip()
        pair = str(entry.get("pair") or k_str.split(":", 1)[-1]).upper().strip()
        if not venue or not pair:
            continue
        dedup_key = f"{venue}:{pair}"
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        price = _finite(entry.get("price"), 0.0)
        if price <= 0.0:
            continue

        bid = _finite(entry.get("bid"), 0.0)
        ask = _finite(entry.get("ask"), 0.0)
        spread_bps: float | None = None
        if ask > bid > 0.0:
            mid = (ask + bid) / 2.0
            if mid > 0.0:
                spread_bps = min(500.0, max(0.0, ((ask - bid) / mid) * 10_000.0))

        chg = _finite(entry.get("change24h", entry.get("change_24h", entry.get("change_pct"))), 0.0)
        raw_vol = max(0.0, _finite(entry.get("volume", entry.get("volume_24h")), 0.0))

        tax = classify_instrument(
            pair,
            base=str(entry.get("base") or ""),
            quote=str(entry.get("quote") or ""),
            venue=venue,
        )
        bucket = taxonomy_bucket(tax)

        parsed_rows.append(
            {
                "key": dedup_key,
                "venue": venue,
                "pair": pair,
                "base": str(tax.get("base") or ""),
                "quote": str(tax.get("quote") or "USD").upper(),
                "bucket": bucket,
                "pair_archetype": str(tax.get("pair_archetype") or "crypto_alt_pair"),
                "directional_tradable": bool(tax.get("directional_tradable", True)),
                "price": price,
                "chg": chg,
                "raw_vol": raw_vol,
                "spread_bps": spread_bps,
            }
        )

    quote_rates = _build_quote_usd_rates(parsed_rows)

    # Accumulators
    reservoir_energy_usd = 0.0
    reservoir_pair_count = 0

    directional_energy_usd = 0.0
    net_directional_flow_usd = 0.0
    directional_count = 0
    directional_up_count = 0
    spiky_count = 0
    volume_observed_count = 0
    volume_unavailable_count = 0

    global_vw_chg_num = 0.0
    global_vw_chg_den = 0.0
    global_eq_chg_sum = 0.0

    kinetic_vw_num = 0.0
    kinetic_vw_den = 0.0
    kinetic_eq_sum = 0.0
    kinetic_compared = 0

    bucket_acc: dict[str, dict[str, Any]] = {}
    venue_acc: dict[str, dict[str, Any]] = {}
    quote_energy: dict[str, float] = {}
    directional_carriers: list[dict[str, Any]] = []
    mem_candidates: list[tuple[int, float, str, float]] = []

    for item in parsed_rows:
        venue = item["venue"]
        pair = item["pair"]
        quote = item["quote"]
        bucket = item["bucket"]
        price = item["price"]
        chg = item["chg"]
        spread_bps = item["spread_bps"]
        is_stable_peg = item["pair_archetype"] == "stable_peg_pair" or not item["directional_tradable"]

        if venue in REAL_VOLUME_VENUES:
            q_rate = quote_rates.get(quote, 0.0)
            vol_usd = item["raw_vol"] * q_rate if q_rate > 0.0 else 0.0
            volume_observed_count += 1
        else:
            vol_usd = 0.0
            volume_unavailable_count += 1

        if vol_usd > 0.0:
            quote_energy[quote] = quote_energy.get(quote, 0.0) + vol_usd

        # Track price memory priority (1 = capital/alpaca always kept; 0 = ranked by energy_usd)
        is_always_keep = 1 if venue in {"capital", "alpaca"} else 0
        mem_candidates.append((is_always_keep, vol_usd, item["key"], price))

        # Venue accumulator
        v_stat = venue_acc.setdefault(
            venue,
            {
                "count": 0,
                "directional_count": 0,
                "energy_usd": 0.0,
                "dir_energy_usd": 0.0,
                "net_flow_usd": 0.0,
                "chgs": [],
                "max_abs_move_liquid_pct": 0.0,
            },
        )
        v_stat["count"] += 1
        v_stat["energy_usd"] += vol_usd

        if is_stable_peg:
            reservoir_energy_usd += vol_usd
            reservoir_pair_count += 1
            continue

        # Directional instrument
        directional_count += 1
        flow_usd = vol_usd * _clamp(chg / 100.0, -1.0, 1.0)
        directional_energy_usd += vol_usd
        net_directional_flow_usd += flow_usd
        global_eq_chg_sum += chg
        if vol_usd > 0.0:
            global_vw_chg_num += vol_usd * chg
            global_vw_chg_den += vol_usd
        if chg > 0.0:
            directional_up_count += 1
        if abs(chg) >= 5.0:
            spiky_count += 1

        # Venue directional stats
        v_stat["directional_count"] += 1
        v_stat["dir_energy_usd"] += vol_usd
        v_stat["net_flow_usd"] += flow_usd
        v_stat["chgs"].append(chg)
        if venue in REAL_VOLUME_VENUES:
            if vol_usd >= 250_000.0:
                v_stat["max_abs_move_liquid_pct"] = max(v_stat["max_abs_move_liquid_pct"], abs(chg))
        else:
            v_stat["max_abs_move_liquid_pct"] = max(v_stat["max_abs_move_liquid_pct"], abs(chg))

        # Bucket stats
        b_stat = bucket_acc.setdefault(
            bucket,
            {
                "count": 0,
                "energy_usd": 0.0,
                "net_flow_usd": 0.0,
                "up_count": 0,
                "chgs": [],
                "spread_vw_num": 0.0,
                "spread_vw_den": 0.0,
                "spreads_eq": [],
                "k_vw_num": 0.0,
                "k_vw_den": 0.0,
                "k_eq_sum": 0.0,
                "k_cnt": 0,
            },
        )
        b_stat["count"] += 1
        b_stat["energy_usd"] += vol_usd
        b_stat["net_flow_usd"] += flow_usd
        b_stat["chgs"].append(chg)
        if chg > 0.0:
            b_stat["up_count"] += 1
        if spread_bps is not None:
            b_stat["spreads_eq"].append(spread_bps)
            if vol_usd > 0.0:
                b_stat["spread_vw_num"] += vol_usd * spread_bps
                b_stat["spread_vw_den"] += vol_usd

        # Kinetic move vs previous price memory
        if kinetic_valid:
            prev_p = _finite(prev_price_mem.get(item["key"]), 0.0)
            if prev_p > 0.0:
                k_move = ((price - prev_p) / prev_p) * 100.0
                kinetic_compared += 1
                kinetic_eq_sum += k_move
                b_stat["k_cnt"] += 1
                b_stat["k_eq_sum"] += k_move
                if vol_usd > 0.0:
                    kinetic_vw_num += vol_usd * k_move
                    kinetic_vw_den += vol_usd
                    b_stat["k_vw_num"] += vol_usd * k_move
                    b_stat["k_vw_den"] += vol_usd

        directional_carriers.append(
            {
                "venue": venue,
                "pair": pair,
                "bucket": bucket,
                "price": round(price, 8),
                "change_24h_pct": round(chg, 4),
                "energy_usd": round(vol_usd, 2),
            }
        )

    total_energy_usd = directional_energy_usd + reservoir_energy_usd
    reservoir_share = (reservoir_energy_usd / total_energy_usd) if total_energy_usd > 0.0 else 0.0

    # Build finalized buckets
    buckets_out: dict[str, dict[str, Any]] = {}
    for bucket, stat in sorted(bucket_acc.items()):
        cnt = int(stat["count"])
        b_energy = float(stat["energy_usd"])
        b_net = float(stat["net_flow_usd"])
        b_share = (b_energy / directional_energy_usd) if directional_energy_usd > 0.0 else 0.0
        prev_b = prev_buckets.get(bucket) if isinstance(prev_buckets.get(bucket), Mapping) else {}
        prev_share = _finite(prev_b.get("energy_share"), 0.0) if prev_b else 0.0
        share_delta = (b_share - prev_share) if prev_b else 0.0

        chgs = stat["chgs"]
        avg_chg = (sum(chgs) / len(chgs)) if chgs else 0.0
        turb = statistics.pstdev(chgs) if len(chgs) >= 2 else 0.0

        if b_energy > 0.0:
            pressure = _clamp((b_net / b_energy) / 0.05, -1.0, 1.0)
        elif cnt > 0:
            pressure = _clamp(avg_chg / 5.0, -1.0, 1.0)
        else:
            pressure = 0.0

        if stat["spread_vw_den"] > 0.0:
            viscosity = stat["spread_vw_num"] / stat["spread_vw_den"]
        elif stat["spreads_eq"]:
            viscosity = sum(stat["spreads_eq"]) / len(stat["spreads_eq"])
        else:
            viscosity = 0.0

        if stat["k_vw_den"] > 0.0:
            k_move_b = stat["k_vw_num"] / stat["k_vw_den"]
        elif stat["k_cnt"] > 0:
            k_move_b = stat["k_eq_sum"] / stat["k_cnt"]
        else:
            k_move_b = 0.0

        flow_state = "INFLOW" if pressure >= 0.08 else "OUTFLOW" if pressure <= -0.08 else "BALANCED"

        buckets_out[bucket] = {
            "count": cnt,
            "energy_usd": round(b_energy, 2),
            "energy_share": round(b_share, 6),
            "share_delta": round(share_delta, 6),
            "net_flow_usd": round(b_net, 2),
            "pressure": round(pressure, 4),
            "breadth_up_ratio": round((stat["up_count"] / cnt) if cnt > 0 else 0.0, 4),
            "avg_change_24h_pct": round(avg_chg, 4),
            "turbulence_pct": round(turb, 4),
            "viscosity_bps": round(viscosity, 2),
            "kinetic_move_pct": round(k_move_b, 4),
            "flow_state": flow_state,
        }

    # Build finalized venues
    venues_out: dict[str, dict[str, Any]] = {}
    for venue, stat in sorted(venue_acc.items()):
        v_energy = float(stat["energy_usd"])
        v_dir_energy = float(stat["dir_energy_usd"])
        v_net = float(stat["net_flow_usd"])
        v_chgs = stat["chgs"]
        v_avg_chg = (sum(v_chgs) / len(v_chgs)) if v_chgs else 0.0
        if v_dir_energy > 0.0:
            v_pressure = _clamp((v_net / v_dir_energy) / 0.05, -1.0, 1.0)
        elif v_chgs:
            v_pressure = _clamp(v_avg_chg / 5.0, -1.0, 1.0)
        else:
            v_pressure = 0.0
        venues_out[venue] = {
            "count": int(stat["count"]),
            "directional_count": int(stat["directional_count"]),
            "energy_usd": round(v_energy, 2),
            "energy_share": round((v_energy / total_energy_usd) if total_energy_usd > 0.0 else 0.0, 6),
            "net_flow_usd": round(v_net, 2),
            "pressure": round(v_pressure, 4),
            "max_abs_move_liquid_pct": round(float(stat["max_abs_move_liquid_pct"]), 4),
        }

    # Quote liquidity breakdown
    quote_total = sum(quote_energy.values())
    quote_liquidity_out: dict[str, dict[str, Any]] = {}
    for q_code, q_usd in sorted(quote_energy.items(), key=lambda kv: kv[1], reverse=True):
        quote_liquidity_out[q_code] = {
            "energy_usd": round(q_usd, 2),
            "share": round((q_usd / quote_total) if quote_total > 0.0 else 0.0, 6),
        }

    # Global pressure & fluid calibration
    if directional_energy_usd > 0.0:
        global_pressure = _clamp((net_directional_flow_usd / directional_energy_usd) / 0.05, -1.0, 1.0)
    elif directional_count > 0:
        global_pressure = _clamp((global_eq_chg_sum / directional_count) / 5.0, -1.0, 1.0)
    else:
        global_pressure = 0.0

    global_vw_avg_chg = (
        (global_vw_chg_num / global_vw_chg_den)
        if global_vw_chg_den > 0.0
        else ((global_eq_chg_sum / directional_count) if directional_count > 0 else 0.0)
    )

    fluid_visc_num = 0.0
    fluid_visc_den = 0.0
    fluid_turb_num = 0.0
    fluid_turb_den = 0.0
    eq_visc: list[float] = []
    eq_turb: list[float] = []
    for info in buckets_out.values():
        b_e = float(info["energy_usd"])
        b_v = float(info["viscosity_bps"])
        b_t = float(info["turbulence_pct"])
        if b_v > 0.0:
            eq_visc.append(b_v)
        if info["count"] > 0:
            eq_turb.append(b_t)
        if b_e > 0.0:
            if b_v > 0.0:
                fluid_visc_num += b_e * b_v
                fluid_visc_den += b_e
            fluid_turb_num += b_e * b_t
            fluid_turb_den += b_e

    fluid_viscosity_bps = (
        (fluid_visc_num / fluid_visc_den)
        if fluid_visc_den > 0.0
        else ((sum(eq_visc) / len(eq_visc)) if eq_visc else 0.0)
    )
    fluid_turbulence_pct = (
        (fluid_turb_num / fluid_turb_den)
        if fluid_turb_den > 0.0
        else ((sum(eq_turb) / len(eq_turb)) if eq_turb else 0.0)
    )
    reynolds_index = (abs(global_vw_avg_chg) + fluid_turbulence_pct) / max(fluid_viscosity_bps / 100.0, 0.01)
    if fluid_turbulence_pct < 2.0 and reynolds_index < 50.0:
        fluid_regime = "LAMINAR"
    elif reynolds_index < 120.0:
        fluid_regime = "TRANSITIONAL"
    else:
        fluid_regime = "TURBULENT"

    # Rotation
    rot_candidates = [
        (b, info)
        for b, info in buckets_out.items()
        if int(info["count"]) > 0 and float(info["energy_share"]) >= 0.01
    ]
    if not rot_candidates:
        rot_candidates = [(b, info) for b, info in buckets_out.items() if int(info["count"]) > 0]
    if rot_candidates:
        dom_in = max(rot_candidates, key=lambda kv: (float(kv[1]["pressure"]), float(kv[1]["energy_usd"])))[0]
        dom_out = min(rot_candidates, key=lambda kv: (float(kv[1]["pressure"]), -float(kv[1]["energy_usd"])))[0]
    else:
        dom_in = None
        dom_out = None
    rotation_intensity = sum(abs(float(info["share_delta"])) for info in buckets_out.values()) / 2.0

    # Kinetic summary
    if kinetic_valid and kinetic_compared > 0:
        k_vw = (kinetic_vw_num / kinetic_vw_den) if kinetic_vw_den > 0.0 else (kinetic_eq_sum / kinetic_compared)
        kinetic_out = {
            "interval_sec": round(interval_sec, 2),
            "volume_weighted_move_pct": round(k_vw, 4),
            "instruments_compared": kinetic_compared,
        }
    else:
        kinetic_out = {
            "interval_sec": 0.0,
            "volume_weighted_move_pct": 0.0,
            "instruments_compared": 0,
        }

    # Top 12 energy carriers (instrument aggregates only; no trade IDs or firm/bot labels)
    directional_carriers.sort(key=lambda r: (float(r["energy_usd"]), abs(float(r["change_24h_pct"]))), reverse=True)
    top_carriers = directional_carriers[:12]

    # Price memory capped to 4,000 highest-energy + all capital/alpaca
    always_rows = [row for row in mem_candidates if row[0] == 1]
    other_rows = [row for row in mem_candidates if row[0] == 0]
    other_rows.sort(key=lambda r: r[1], reverse=True)
    other_cap = max(0, 4000 - len(always_rows))
    price_memory: dict[str, float] = {}
    for _prio, _e, k, px in always_rows + other_rows[:other_cap]:
        price_memory[k] = px

    return {
        "schema_version": 1,
        "generated_at": _utc_iso(now_ts),
        "updated_at": round(now_ts, 3),
        "truth_status": "real_derived" if parsed_rows else "no_data",
        "generated_values": False,
        "zero_http_calls": True,
        "orders_placed": 0,
        "instrument_count": len(parsed_rows),
        "directional_instrument_count": directional_count,
        "volume_observed_instrument_count": volume_observed_count,
        "volume_unavailable_instruments": volume_unavailable_count,
        "total_energy_usd": round(total_energy_usd, 2),
        "directional_energy_usd": round(directional_energy_usd, 2),
        "net_directional_flow_usd": round(net_directional_flow_usd, 2),
        "global_pressure": round(global_pressure, 4),
        "breadth_up_ratio": round((directional_up_count / directional_count) if directional_count > 0 else 0.0, 4),
        "spiky_ratio": round((spiky_count / directional_count) if directional_count > 0 else 0.0, 4),
        "flow_regime": fluid_regime,
        "fluid": {
            "viscosity_bps": round(fluid_viscosity_bps, 2),
            "turbulence_pct": round(fluid_turbulence_pct, 4),
            "reynolds_index": round(reynolds_index, 2),
            "regime": fluid_regime,
        },
        "kinetic": kinetic_out,
        "stablecoin_reservoir": {
            "energy_usd": round(reservoir_energy_usd, 2),
            "pair_count": reservoir_pair_count,
            "share_of_total": round(reservoir_share, 6),
        },
        "rotation": {
            "dominant_inflow_bucket": dom_in,
            "dominant_outflow_bucket": dom_out,
            "rotation_intensity": round(rotation_intensity, 6),
        },
        "buckets": buckets_out,
        "venues": venues_out,
        "quote_liquidity": quote_liquidity_out,
        "top_energy_carriers": top_carriers,
        "price_memory": price_memory,
    }


def update_global_energy_flow(
    ticker_cache: Mapping[str, Any],
    *,
    state_dir: Path | str | None = None,
    now: float | None = None,
    min_history_interval_s: float = 20.0,
    max_history_lines: int = 2880,
) -> dict[str, Any]:
    """Compute, persist, and append history for global_energy_flow.json. Returns summary without price_memory."""
    s_dir = Path(state_dir) if state_dir is not None else STATE_DIR
    latest_path = s_dir / "global_energy_flow.json"
    history_path = s_dir / "global_energy_flow_history.jsonl"

    now_ts = time.time() if now is None else float(now)
    previous = _read_json_safe(latest_path)
    snapshot = compute_global_energy_flow(ticker_cache, previous=previous, now=now_ts)

    prev_last_history_t = _finite(previous.get("last_history_t"), 0.0)
    should_append = bool(snapshot.get("instrument_count", 0) > 0) and (
        prev_last_history_t <= 0.0 or (now_ts - prev_last_history_t) >= float(min_history_interval_s)
    )

    if should_append:
        snapshot["last_history_t"] = round(now_ts, 3)
        hist_line = json.dumps(
            {
                "t": round(now_ts, 3),
                "total_energy_usd": snapshot["total_energy_usd"],
                "net_flow_usd": snapshot["net_directional_flow_usd"],
                "pressure": snapshot["global_pressure"],
                "regime": snapshot["flow_regime"],
                "buckets": {
                    b: [round(float(info["energy_share"]), 6), round(float(info["pressure"]), 4)]
                    for b, info in (snapshot.get("buckets") or {}).items()
                },
            },
            separators=(",", ":"),
        )
        history_path.parent.mkdir(parents=True, exist_ok=True)
        with history_path.open("a", encoding="utf-8") as fh:
            fh.write(hist_line + "\n")

        # Trim when exceeding max_history_lines + headroom (320 at production 2880, scaled for small test limits)
        cap = max(1, int(max_history_lines))
        headroom = min(320, max(1, cap // 4)) if cap < 320 else 320
        try:
            lines = history_path.read_text(encoding="utf-8").splitlines()
            if len(lines) > cap + headroom:
                kept = lines[-cap:]
                _write_text_atomic(history_path, "\n".join(kept) + "\n")
        except Exception:
            pass
    else:
        snapshot["last_history_t"] = prev_last_history_t

    _write_json_atomic(latest_path, snapshot)

    summary = dict(snapshot)
    summary.pop("price_memory", None)
    return summary
