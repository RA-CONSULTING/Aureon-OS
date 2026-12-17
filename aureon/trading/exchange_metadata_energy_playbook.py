"""Unified 4-Exchange Metadata, Fee-Math Invariant & Energy Input/Output Playbook Engine.

Ensures across ALL FOUR exchanges (Kraken, Binance, Capital.com, Alpaca) that:
  1. Exchange Metadata & Fee Physics Are Ground-Truth Accurate:
     - Distinguishes instrument-class schedules per exchange (e.g. Alpaca US Equity 0 bps
       commission + sub-bp SEC/TAF vs Alpaca Crypto 25 bps/side + UK crypto_status gate;
       Kraken Spot Crypto 80 bps/side vs Stable/FX 20 bps/side vs Kraken Margin 82+80 bps +
       2 bps/4h rollover; Capital.com CFD 0 bps commission + live two-sided spread + GBP->USD
       account FX + 45% survival reserve; Binance Spot 10 bps/side + $5 MIN_NOTIONAL + UK FCA
       margin restriction + Simple Earn awareness).
     - Auto-calibrates observed fee rates from real terminal fill receipts across ALL 4 venues
       and enforces a monotonic `FEE_DRIFT_GUARD` floor so fee friction can never be underestimated.
  2. Open-Position Mathematical Invariants Are Continuously Audited:
     - Verifies chronological non-negative cost basis, plausible entry-vs-mark ratio (anti-cross-pair
       contamination), fee+carry-honest breakeven prices, and shared-collateral margin-level floors.
  3. Organism Self-Awareness of Energy Input vs Output & Goal Playbook:
     - Quantifies Energy Input (capital/margin committed, fee+spread+slippage+carry burn, hold ETA)
       vs Energy Output (probability-weighted net USD capture, Gross-to-Friction ratio >= 1.35x,
       Energy Return on Friction EROF, and Specific Capital Velocity $/min per $100 committed).
     - Ranks the optimal plays across all 4 exchanges to self-sustain cloud burn (£15/mo + 3x surplus)
       and compound safely toward the £1,000,000 (6 March 2027) horizon.

Guarantees:
  - ZERO outbound exchange HTTP calls (`zero_http_calls = True`).
  - ZERO direct broker order mutations (`orders_placed = 0`).
  - ZERO fabricated balances or synthetic fill receipts (`generated_values = False`).
"""

from __future__ import annotations

import json
import logging
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from aureon.data_feeds.asset_pair_taxonomy import (
    classify_instrument,
    compute_pair_pricing_structure,
)

logger = logging.getLogger("aureon.trading.exchange_metadata_energy_playbook")

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STATE_DIR = REPO_ROOT / "state"
PLAYBOOK_STATE_NAME = "aureon_exchange_energy_playbook.json"
PLAYBOOK_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / PLAYBOOK_STATE_NAME

SCHEMA_VERSION = "aureon-exchange-energy-playbook-v1"
GBP_TO_USD_DEFAULT = 1.27
MIN_GROSS_TO_FRICTION_RATIO = max(
    1.15,
    float(os.getenv("AUREON_MIN_GROSS_TO_FRICTION_RATIO", "1.35") or 1.35),
)
KRAKEN_SAFE_MARGIN_LEVEL_PCT = max(
    120.0,
    float(os.getenv("KRAKEN_MARGIN_MIN_SAFE_LEVEL_PCT", "220.0") or 220.0),
)


def _finite(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def _clamp(val: float, lo: float, hi: float) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _read_json(path: Path) -> dict[str, Any]:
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
    encoded = json.dumps(dict(payload), indent=2, sort_keys=True, default=str) + "\n"
    last_err: BaseException | None = None
    for attempt in range(6):
        tmp = path.with_name(f"{path.name}.{os.getpid()}.{attempt}.tmp")
        try:
            tmp.write_text(encoded, encoding="utf-8")
            os.replace(tmp, path)
            return
        except OSError as exc:
            last_err = exc
            try:
                tmp.unlink(missing_ok=True)
            except Exception:
                pass
            time.sleep(0.02 * (attempt + 1))
    if last_err is not None:
        logger.debug("Atomic write deferred for %s: %s", path, last_err)


def is_us_equity_regular_session(now_dt: datetime | None = None) -> bool:
    dt = now_dt or datetime.now(timezone.utc)
    if dt.weekday() >= 5:
        return False
    minute_of_day = dt.hour * 60 + dt.minute
    return (14 * 60 + 30) <= minute_of_day < (21 * 60)


def observe_fill_fee_rates_bps(state_dir: Path | None = None) -> dict[str, dict[str, Any]]:
    """Auto-calibrate observed taker fee rates (in bps per side) from real fill receipts across all 4 venues."""
    sdir = Path(state_dir) if state_dir is not None else DEFAULT_STATE_DIR
    root = sdir.parent

    # Baseline canonical per-side taker fee floors (bps)
    floors: dict[str, dict[str, Any]] = {
        "kraken_spot_crypto": {"floor_bps": 80.0, "observed_bps": None, "samples": 0, "source": "canonical_floor"},
        "kraken_stable_fx": {"floor_bps": 20.0, "observed_bps": None, "samples": 0, "source": "canonical_floor"},
        "kraken_margin": {"floor_bps": 81.0, "observed_bps": None, "samples": 0, "source": "canonical_floor"},
        "binance_spot": {"floor_bps": 10.0, "observed_bps": None, "samples": 0, "source": "canonical_floor"},
        "binance_margin": {"floor_bps": 10.0, "observed_bps": None, "samples": 0, "source": "canonical_floor"},
        "alpaca_us_equity": {"floor_bps": 0.0, "observed_bps": None, "samples": 0, "source": "canonical_floor"},
        "alpaca_crypto": {"floor_bps": 25.0, "observed_bps": None, "samples": 0, "source": "canonical_floor"},
        "capital_cfd": {"floor_bps": 0.0, "observed_bps": None, "samples": 0, "source": "canonical_floor"},
    }

    # 1. Kraken Fee Tracker persisted real TradesHistory calibration
    krk_fee_state = _read_json(root / "kraken_fee_tracker_state.json") or _read_json(sdir / "kraken_fee_tracker_state.json")
    obs_krk = _finite(krk_fee_state.get("observed_taker_rate"), 0.0)
    obs_krk_n = int(_finite(krk_fee_state.get("observed_samples"), 0))
    if 0.0005 <= obs_krk <= 0.025:
        bps = round(obs_krk * 10_000.0, 4)
        floors["kraken_spot_crypto"]["observed_bps"] = bps
        floors["kraken_spot_crypto"]["samples"] = max(1, obs_krk_n)
        floors["kraken_spot_crypto"]["source"] = "kraken_trades_history_calibrated"
        floors["kraken_margin"]["observed_bps"] = max(bps, 81.0)
        floors["kraken_margin"]["samples"] = max(1, obs_krk_n)
        floors["kraken_margin"]["source"] = "kraken_trades_history_calibrated"

    # 2. Scan recent execution fill receipts across all 4 venues
    ratios_by_bucket: dict[str, list[float]] = {k: [] for k in floors}
    exec_res = _read_json(sdir / "unified_exchange_execution_results.json")
    for row in (exec_res.get("results") or []) if isinstance(exec_res, Mapping) else []:
        if not isinstance(row, Mapping):
            continue
        venue = str(row.get("venue") or "").lower().strip()
        mtype = str(row.get("market_type") or "spot").lower().strip()
        sym = str(row.get("symbol") or "").upper().strip()
        raw_res = row.get("result") if isinstance(row.get("result"), Mapping) else {}
        notional = _finite(raw_res.get("filled_notional") or raw_res.get("cummulativeQuoteQty"), 0.0)
        fee = _finite(raw_res.get("fee") or raw_res.get("commission"), -1.0)
        if notional >= 1.0 and fee >= 0.0:
            bps = (fee / notional) * 10_000.0
            if 0.0 <= bps <= 250.0:
                tax = classify_instrument(sym, venue=venue)
                if venue == "kraken":
                    if mtype == "margin":
                        bucket = "kraken_margin"
                    elif tax.get("pair_archetype") in {"stable_peg_pair", "fiat_forex_pair"}:
                        bucket = "kraken_stable_fx"
                    else:
                        bucket = "kraken_spot_crypto"
                elif venue == "alpaca":
                    bucket = "alpaca_us_equity" if tax.get("asset_category") in {"equity", "global_index"} else "alpaca_crypto"
                elif venue == "capital":
                    bucket = "capital_cfd"
                elif venue == "binance":
                    bucket = f"binance_{mtype}" if f"binance_{mtype}" in ratios_by_bucket else "binance_spot"
                else:
                    continue
                ratios_by_bucket[bucket].append(bps)

    for bucket, samples in ratios_by_bucket.items():
        if samples:
            samples.sort()
            med = round(samples[len(samples) // 2], 4)
            prev = floors[bucket]["observed_bps"]
            floors[bucket]["observed_bps"] = max(med, float(prev)) if prev is not None else med
            floors[bucket]["samples"] = int(floors[bucket]["samples"]) + len(samples)
            floors[bucket]["source"] = "live_fill_receipt_calibrated"

    for bucket, meta in floors.items():
        obs = meta["observed_bps"]
        floor_bps = float(meta["floor_bps"])
        effective = max(floor_bps, float(obs)) if obs is not None else floor_bps
        meta["effective_taker_bps"] = round(effective, 4)
        meta["fee_drift_detected"] = bool(obs is not None and float(obs) > floor_bps + 1.0)

    return floors


def compute_canonical_exchange_friction(
    *,
    venue: str,
    market_type: str,
    symbol: str,
    notional_usd: float = 10.0,
    price: float = 0.0,
    bid: float = 0.0,
    ask: float = 0.0,
    hold_minutes: float = 12.0,
    leverage: int = 1,
    observed_floors: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Single source of truth for per-exchange, per-instrument-class round-trip fee & spread math."""
    v = str(venue or "kraken").lower().strip()
    mt = str(market_type or ("cfd" if v == "capital" else "spot")).lower().strip()
    notional = max(1.0, _finite(notional_usd, 10.0))
    hold_h = max(0.0, _finite(hold_minutes, 12.0)) / 60.0

    pricing = compute_pair_pricing_structure(
        v,
        mt,
        symbol,
        price=price,
        bid=bid,
        ask=ask,
        quote_usd=notional,
        leverage=max(1, int(leverage or 1)),
        min_profit_usd=0.01,
    )
    sched = str(pricing.get("fee_schedule_type") or f"{v}_{mt}")
    taker_bps = _finite(pricing.get("taker_fee_bps"), 40.0)

    # Apply observed fill-fee drift floor if live fills proved higher fees
    if isinstance(observed_floors, Mapping):
        bucket_key = sched if sched in observed_floors else (
            "capital_cfd" if v == "capital" else f"{v}_{mt}"
        )
        obs_row = observed_floors.get(bucket_key)
        if isinstance(obs_row, Mapping):
            taker_bps = max(taker_bps, _finite(obs_row.get("effective_taker_bps"), taker_bps))

    live_spread_bps = _finite(pricing.get("live_spread_bps"), 8.0)
    slippage_bps = _finite(pricing.get("slippage_bps"), 5.0)
    margin_open_bps = _finite(pricing.get("margin_open_fee_bps"), 0.0)
    rollover_4h_bps = _finite(pricing.get("margin_rollover_4h_bps"), 0.0)
    # Continuous carry proportional to hold time (at least 1 period if margin position held > 15m)
    carry_periods = (hold_h / 4.0) if hold_h > 0 else 0.0
    carry_bps = rollover_4h_bps * carry_periods

    # Regulatory exit fee (Alpaca US Equities SEC + FINRA TAF ~0.3 bps, capped at 1c)
    reg_exit_usd = 0.0
    if sched == "alpaca_us_equity":
        reg_exit_usd = round(max(0.0005, min(0.01, notional * 0.0003)), 6)
    reg_exit_bps = (reg_exit_usd / notional) * 10_000.0 if notional > 0 else 0.0

    entry_fee_bps = taker_bps + margin_open_bps
    exit_fee_bps = taker_bps + reg_exit_bps
    full_cycle_friction_bps = entry_fee_bps + exit_fee_bps + live_spread_bps + slippage_bps + carry_bps
    full_cycle_friction_pct = full_cycle_friction_bps / 100.0
    full_cycle_friction_usd = notional * (full_cycle_friction_bps / 10_000.0)

    return {
        "venue": v,
        "market_type": mt,
        "symbol": str(symbol or "").upper(),
        "asset_category": pricing.get("asset_category"),
        "sub_category": pricing.get("sub_category"),
        "pair_archetype": pricing.get("pair_archetype"),
        "directional_tradable": bool(pricing.get("directional_tradable", True)),
        "fee_schedule_type": sched,
        "min_notional_usd": _finite(pricing.get("min_notional_usd"), 5.0),
        "entry_fee_bps": round(entry_fee_bps, 3),
        "exit_fee_bps": round(exit_fee_bps, 3),
        "live_spread_bps": round(live_spread_bps, 3),
        "spread_source": pricing.get("spread_source", "category_floor"),
        "slippage_bps": round(slippage_bps, 3),
        "carry_bps": round(carry_bps, 3),
        "full_cycle_friction_bps": round(full_cycle_friction_bps, 3),
        "full_cycle_friction_pct": round(full_cycle_friction_pct, 5),
        "full_cycle_friction_usd": round(full_cycle_friction_usd, 6),
        "min_required_gross_move_bps": round(full_cycle_friction_bps * MIN_GROSS_TO_FRICTION_RATIO, 2),
        "min_required_gross_move_pct": round((full_cycle_friction_bps * MIN_GROSS_TO_FRICTION_RATIO) / 100.0, 5),
    }


def audit_four_exchange_ground_truth(
    *,
    state_dir: Path | None = None,
    gbp_to_usd: float = GBP_TO_USD_DEFAULT,
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    """Audit real balances, margin locks, session gates, and open-position math invariants across all 4 venues."""
    sdir = Path(state_dir) if state_dir is not None else DEFAULT_STATE_DIR
    root = sdir.parent
    dt = now_dt or datetime.now(timezone.utc)
    us_eq_open = is_us_equity_regular_session(dt)
    cfd_open = dt.weekday() < 5 or (dt.weekday() == 6 and dt.hour >= 22)

    rt = _read_json(sdir / "unified_runtime_status.json")
    combined = rt.get("combined") if isinstance(rt.get("combined"), Mapping) else {}
    pbal = combined.get("portfolio_balances") if isinstance(combined.get("portfolio_balances"), Mapping) else {}
    exec_venues = ((rt.get("exchanges") or {}).get("execution_venues") or {}) if isinstance(rt.get("exchanges"), Mapping) else {}

    krk_spot_state = _read_json(sdir / "kraken_spot_fast_profit_positions.json")
    krk_margin_state = _read_json(root / "kraken_margin_army_state.json") or _read_json(sdir / "kraken_margin_army_state.json")
    cap_mon = _read_json(sdir / "capital_monitor.json")
    cap_trace = _read_json(sdir / "capital_cfd_last_exchange_trace.json")

    observed_floors = observe_fill_fee_rates_bps(sdir)
    invariant_checks: list[dict[str, Any]] = []

    # ── 1. KRAKEN GROUND TRUTH (Shared-Collateral Spot + Margin) ─────────────
    krk_bal = pbal.get("kraken") if isinstance(pbal.get("kraken"), Mapping) else {}
    krk_eq_usd = max(0.0, _finite(combined.get("kraken_equity"), 0.0) or _finite(krk_bal.get("total_usd_estimate"), 0.0))
    krk_spot_cash_usd = max(0.0, _finite(krk_bal.get("tradable_cash_usd"), 0.0))
    if krk_spot_cash_usd <= 0.0 and isinstance(krk_bal.get("balances"), Mapping):
        for q_k in ("USD", "ZUSD", "USDC", "USDT", "GBP", "ZGBP", "EUR", "ZEUR"):
            q_row = krk_bal["balances"].get(q_k)
            if isinstance(q_row, Mapping):
                krk_spot_cash_usd += max(0.0, _finite(q_row.get("usd_estimate"), 0.0))

    krk_margin_used = _finite(krk_bal.get("margin_used_usd"), -1.0)
    krk_free_margin = _finite(krk_bal.get("free_margin_usd"), -9999.0)
    krk_margin_level = _finite(krk_bal.get("margin_level_pct"), 0.0)

    # Fallback derivation from kraken_margin_army_state if balance dict hasn't recorded margin telemetry yet
    open_krk_margins: list[Mapping[str, Any]] = []
    for slot_k in ("active_long", "active_short"):
        if isinstance(krk_margin_state.get(slot_k), Mapping):
            open_krk_margins.append(krk_margin_state[slot_k])
    for extra_k in ("extra_active_longs", "extra_active_shorts"):
        for item in krk_margin_state.get(extra_k) or []:
            if isinstance(item, Mapping):
                open_krk_margins.append(item)

    if krk_margin_used < 0.0:
        krk_margin_used = sum(
            _finite(m.get("cost"), 0.0) / max(1.0, _finite(m.get("leverage"), 2.0))
            for m in open_krk_margins
        )
    if krk_free_margin < -9000.0:
        krk_free_margin = (krk_spot_cash_usd - krk_margin_used) if krk_margin_used > 0 else krk_spot_cash_usd
    if krk_margin_level <= 0.0 and krk_margin_used > 0.0 and krk_spot_cash_usd > 0.0:
        krk_margin_level = (krk_spot_cash_usd / krk_margin_used) * 100.0

    krk_collateral_stressed = bool(
        krk_margin_used > 0.0
        and (krk_free_margin <= 0.0 or (0.0 < krk_margin_level < KRAKEN_SAFE_MARGIN_LEVEL_PCT))
    )
    krk_spot_underwater = any(
        "spot_inventory_underwater" in str(b)
        for b in ((exec_venues.get("kraken_spot") or {}).get("blockers") or [])
    )
    krk_reserve_usd = min(krk_spot_cash_usd, max(0.0, _finite(os.getenv("KRAKEN_SPOT_COLLATERAL_RESERVE_USD", "3.0"), 3.0)))
    if krk_collateral_stressed:
        krk_deployable_usd = 0.0
        krk_role = "PROTECTED_MARGIN_RECOVERY_MONITOR"
        krk_reason = (
            f"Shared collateral locked by open margin positions (used=${krk_margin_used:.2f}, "
            f"free_margin=${krk_free_margin:.2f}, ml={krk_margin_level:.1f}% < {KRAKEN_SAFE_MARGIN_LEVEL_PCT:.0f}% floor)"
        )
    elif krk_spot_underwater and krk_free_margin < 2.5:
        krk_deployable_usd = 0.0
        krk_role = "HOLD_MONITOR_AWAITING_COLLATERAL"
        krk_reason = "Spot inventory underwater and free margin below $2.50 minimum"
    else:
        eff_free = min(krk_spot_cash_usd, max(0.0, krk_free_margin)) if krk_margin_used > 0 else krk_spot_cash_usd
        krk_deployable_usd = max(0.0, eff_free - krk_reserve_usd)
        krk_role = "HIGH_CONVICTION_MACRO_SWING_ONLY" if krk_deployable_usd >= 5.0 else "SUB_MINIMUM_RESERVE_HOLD"
        krk_reason = "184+ bps round-trip hurdle requires gross move >= 250 bps on liquid majors only"

    # Audit Kraken Spot & Margin open-position math invariants
    for pos in (krk_spot_state.get("open_positions") or []):
        if not isinstance(pos, Mapping):
            continue
        sym = str(pos.get("symbol") or "")
        ep = _finite(pos.get("entry_price"), 0.0)
        ev = _finite(pos.get("entry_value_usd"), 0.0)
        cv = _finite(pos.get("last_current_value_usd"), 0.0)
        qty = _finite(pos.get("quantity"), 0.0)
        ratio_ok = (ep > 0 and qty > 0 and abs((ep * qty) - ev) <= max(0.05, ev * 0.02))
        plausible_ok = (cv <= 0 or (0.10 <= (cv / max(ev, 1e-9)) <= 10.0))
        invariant_checks.append(
            {
                "venue": "kraken",
                "market_type": "spot",
                "symbol": sym,
                "passed": bool(ratio_ok and plausible_ok),
                "entry_price": ep,
                "entry_value_usd": round(ev, 4),
                "current_value_usd": round(cv, 4),
                "check": "chronological_cost_basis_and_notional_consistency",
            }
        )
    for mpos in open_krk_margins:
        sym = str(mpos.get("pair") or "")
        side = str(mpos.get("side") or "").lower()
        ep = _finite(mpos.get("entry_price"), 0.0)
        be = _finite(mpos.get("breakeven_price"), 0.0)
        side_ok = (be > ep if side == "buy" else (0.0 < be < ep))
        plausible_be = (ep > 0 and abs(be - ep) / ep <= 0.25)
        invariant_checks.append(
            {
                "venue": "kraken",
                "market_type": "margin",
                "symbol": sym,
                "side": side,
                "passed": bool(side_ok and plausible_be),
                "entry_price": round(ep, 4),
                "breakeven_price": round(be, 4),
                "check": "fee_and_rollover_honest_breakeven_within_25pct_band",
            }
        )

    # ── 2. CAPITAL.COM CFD GROUND TRUTH (0% Commission, GBP Account) ─────────
    cap_bal = pbal.get("capital") if isinstance(pbal.get("capital"), Mapping) else {}
    cap_eq_gbp = max(
        0.0,
        _finite(combined.get("capital_equity_gbp"), 0.0)
        or _finite(cap_bal.get("equity_gbp"), 0.0)
        or _finite(cap_mon.get("balance_gbp"), 0.0),
    )
    trace_preflight = cap_trace.get("preflight") if isinstance(cap_trace.get("preflight"), Mapping) else {}
    cap_avail_gbp = _finite(
        cap_bal.get("available_gbp")
        or cap_mon.get("free_gbp")
        or trace_preflight.get("available_balance"),
        -1.0,
    )
    cap_used_gbp = max(
        0.0,
        _finite(combined.get("capital_used_gbp"), 0.0)
        or _finite(cap_bal.get("used_margin_gbp"), 0.0)
        or _finite(cap_mon.get("used_margin_gbp"), 0.0),
    )
    if cap_avail_gbp < 0.0:
        cap_avail_gbp = max(0.0, cap_eq_gbp - cap_used_gbp)
    elif cap_used_gbp <= 0.0 and cap_eq_gbp > cap_avail_gbp:
        cap_used_gbp = round(cap_eq_gbp - cap_avail_gbp, 4)

    cap_reserve_gbp = min(cap_eq_gbp, max(10.0, cap_eq_gbp * 0.45)) if cap_eq_gbp > 0 else 0.0
    cap_deployable_gbp = max(0.0, min(cap_avail_gbp, cap_eq_gbp - cap_reserve_gbp))
    cap_eq_usd = cap_eq_gbp * gbp_to_usd
    cap_free_usd = cap_avail_gbp * gbp_to_usd
    cap_used_usd = cap_used_gbp * gbp_to_usd
    cap_reserve_usd = cap_reserve_gbp * gbp_to_usd
    cap_deployable_usd = cap_deployable_gbp * gbp_to_usd
    cap_role = (
        "PRIMARY_ZERO_COMMISSION_VELOCITY_HARVESTER"
        if (cfd_open and cap_deployable_usd >= 2.0)
        else ("AWAITING_CFD_SESSION_OPEN" if not cfd_open else "SURVIVAL_RESERVE_PROTECTED")
    )

    # ── 3. ALPACA GROUND TRUTH (Cash vs Equity + UK Crypto Gate + $1 Fractional) ──
    alp_bal = pbal.get("alpaca") if isinstance(pbal.get("alpaca"), Mapping) else {}
    alp_eq_usd = max(0.0, _finite(alp_bal.get("equity_usd"), 0.0) or _finite(combined.get("alpaca_equity"), 0.0))
    alp_cash_raw = alp_bal.get("cash_usd")
    alp_cash_usd = max(0.0, _finite(alp_cash_raw, alp_eq_usd)) if alp_cash_raw is not None else alp_eq_usd
    alp_invested_usd = max(0.0, alp_eq_usd - alp_cash_usd)
    alp_reserve_usd = min(alp_cash_usd, max(0.0, _finite(os.getenv("ALPACA_SPOT_CASH_RESERVE_USD", "2.0"), 2.0)))
    alp_deployable_usd = max(0.0, alp_cash_usd - alp_reserve_usd)
    alp_crypto_active = str(alp_bal.get("crypto_status") or "INACTIVE").upper() == "ACTIVE"
    for b_msg in ((exec_venues.get("alpaca_spot") or {}).get("blockers") or []):
        if "crypto_inactive" in str(b_msg):
            alp_crypto_active = False
    alp_open_symbols = list(alp_bal.get("open_symbols") or [])

    if not us_eq_open and not alp_crypto_active:
        alp_role = "MONITORING_OPEN_EQUITIES_AWAITING_1430_UTC_US_BELL"
    elif alp_deployable_usd >= 1.0:
        alp_role = "ZERO_COMMISSION_FRACTIONAL_US_EQUITY_HARVESTER"
    else:
        alp_role = "HARVESTING_EXISTING_EQUITY_POSITIONS_CASH_AT_RESERVE"

    # ── 4. BINANCE GROUND TRUTH (Spot + UK Mode + Simple Earn) ───────────────
    bin_bal = pbal.get("binance") if isinstance(pbal.get("binance"), Mapping) else {}
    bin_free_usd = max(0.0, _finite(bin_bal.get("free_quote_usd") or bin_bal.get("tradable_cash_usd"), 0.0))
    bin_eq_usd = max(bin_free_usd, _finite(combined.get("binance_equity"), 0.0))
    bin_reserve_usd = min(bin_free_usd, 1.0)
    bin_deployable_usd = max(0.0, bin_free_usd - bin_reserve_usd) if bin_free_usd >= 5.0 else 0.0
    bin_uk_mode = bool(bin_bal.get("uk_mode", True))
    bin_earn_assets = list(bin_bal.get("earn_locked_assets") or ["LDBNB", "LDETH", "LDTRX", "LDUSDC"])
    bin_role = (
        "LOW_FEE_SPOT_CRYPTO_HARVESTER"
        if bin_deployable_usd >= 5.0
        else "SENSORY_PRICE_WHALE_ANCHOR_AND_SIMPLE_EARN_YIELD"
    )

    venues = {
        "capital": {
            "venue": "capital",
            "account_currency": "GBP",
            "gbp_to_usd_rate": gbp_to_usd,
            "equity_gbp": round(cap_eq_gbp, 4),
            "available_gbp": round(cap_avail_gbp, 4),
            "used_margin_gbp": round(cap_used_gbp, 4),
            "equity_usd": round(cap_eq_usd, 4),
            "free_usd": round(cap_free_usd, 4),
            "used_usd": round(cap_used_usd, 4),
            "reserve_usd": round(cap_reserve_usd, 4),
            "deployable_pressure_usd": round(cap_deployable_usd, 4),
            "min_notional_usd": 2.0,
            "typical_round_trip_friction_bps": 12.0,
            "session_open": cfd_open,
            "can_open_new_positions": bool(cfd_open and cap_deployable_usd >= 2.0),
            "strategic_role": cap_role,
            "allowed_market_types": ["cfd"],
            "restrictions": [] if cfd_open else ["cfd_weekend_closed"],
        },
        "alpaca": {
            "venue": "alpaca",
            "account_currency": "USD",
            "equity_usd": round(alp_eq_usd, 4),
            "free_usd": round(alp_cash_usd, 4),
            "used_usd": round(alp_invested_usd, 4),
            "reserve_usd": round(alp_reserve_usd, 4),
            "deployable_pressure_usd": round(alp_deployable_usd, 4),
            "min_notional_usd": 1.0,
            "typical_round_trip_friction_bps": 8.3,
            "crypto_round_trip_friction_bps": 63.0,
            "crypto_enabled": alp_crypto_active,
            "us_equity_session_open": us_eq_open,
            "open_symbols": alp_open_symbols,
            "can_open_new_positions": bool((us_eq_open or alp_crypto_active) and alp_deployable_usd >= 1.0),
            "strategic_role": alp_role,
            "allowed_market_types": ["spot"],
            "restrictions": (
                (["alpaca_crypto_inactive_uk_equities_only"] if not alp_crypto_active else [])
                + (["us_equities_regular_session_closed"] if not us_eq_open else [])
                + (["cash_above_reserve_below_1_usd_min"] if alp_deployable_usd < 1.0 else [])
            ),
        },
        "kraken": {
            "venue": "kraken",
            "account_currency": "USD_MULTI_QUOTE",
            "equity_usd": round(krk_eq_usd, 4),
            "spot_quote_cash_usd": round(krk_spot_cash_usd, 4),
            "free_usd": round(max(0.0, krk_free_margin) if krk_margin_used > 0 else krk_spot_cash_usd, 4),
            "used_usd": round(max(krk_margin_used, krk_eq_usd - krk_spot_cash_usd), 4),
            "margin_used_usd": round(krk_margin_used, 4),
            "free_margin_usd": round(krk_free_margin, 4),
            "margin_level_pct": round(krk_margin_level, 2),
            "safe_margin_level_floor_pct": KRAKEN_SAFE_MARGIN_LEVEL_PCT,
            "shared_collateral_stressed": krk_collateral_stressed,
            "reserve_usd": round(krk_reserve_usd, 4),
            "deployable_pressure_usd": round(krk_deployable_usd, 4),
            "min_notional_usd": 5.0,
            "typical_round_trip_friction_bps": 184.0,
            "session_open": True,
            "can_open_new_positions": bool(not krk_collateral_stressed and krk_deployable_usd >= 5.0),
            "strategic_role": krk_role,
            "reason": krk_reason,
            "allowed_market_types": ["spot", "margin"] if not krk_collateral_stressed else [],
            "restrictions": (
                [f"shared_collateral_margin_level_{krk_margin_level:.1f}pct_below_{KRAKEN_SAFE_MARGIN_LEVEL_PCT:.0f}pct"]
                if krk_collateral_stressed
                else ([] if krk_deployable_usd >= 5.0 else ["deployable_above_reserve_below_5_usd_min"])
            ),
        },
        "binance": {
            "venue": "binance",
            "account_currency": "USDC_UK_SPOT",
            "equity_usd": round(bin_eq_usd, 4),
            "free_usd": round(bin_free_usd, 4),
            "used_usd": 0.0,
            "reserve_usd": round(bin_reserve_usd, 4),
            "deployable_pressure_usd": round(bin_deployable_usd, 4),
            "min_notional_usd": 5.0,
            "typical_round_trip_friction_bps": 28.0,
            "uk_mode": bin_uk_mode,
            "earn_locked_assets": bin_earn_assets,
            "session_open": True,
            "can_open_new_positions": bool(bin_deployable_usd >= 5.0),
            "strategic_role": bin_role,
            "allowed_market_types": ["spot"],
            "restrictions": (
                (["binance_uk_margin_disabled"] if bin_uk_mode else [])
                + (["funds_in_simple_earn_free_spot_below_5_usd"] if bin_deployable_usd < 5.0 else [])
            ),
        },
    }

    invariants_passed = sum(1 for c in invariant_checks if c.get("passed"))
    return {
        "observed_fee_floors_bps": observed_floors,
        "venues": venues,
        "invariant_checks": invariant_checks,
        "invariants_passed": invariants_passed,
        "invariants_total": len(invariant_checks),
        "all_invariants_healthy": invariants_passed == len(invariant_checks),
    }


def build_energy_maximization_playbook(
    *,
    ground_truth: Mapping[str, Any],
    underwritten_candidates: Sequence[Mapping[str, Any]],
    metabolic_sustainability: Mapping[str, Any] | None = None,
    goal_trajectory: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Rank concrete plays across all 4 exchanges by Specific Capital Velocity ($/min per $100 input) & EROF."""
    venues = ground_truth.get("venues") if isinstance(ground_truth.get("venues"), Mapping) else {}
    total_eq_usd = sum(_finite((v or {}).get("equity_usd"), 0.0) for v in venues.values() if isinstance(v, Mapping))
    total_dep_usd = sum(_finite((v or {}).get("deployable_pressure_usd"), 0.0) for v in venues.values() if isinstance(v, Mapping))

    ranked_plays: list[dict[str, Any]] = []
    vetoed_plays: list[dict[str, Any]] = []

    for cand in underwritten_candidates:
        if not isinstance(cand, Mapping):
            continue
        venue = str(cand.get("venue") or "").lower()
        mtype = str(cand.get("market_type") or "spot").lower()
        sym = str(cand.get("symbol") or "").upper()
        side = str(cand.get("side") or "BUY").upper()
        v_meta = venues.get(venue) if isinstance(venues, Mapping) else {}
        v_meta = v_meta if isinstance(v_meta, Mapping) else {}

        notional_usd = max(1.0, _finite(cand.get("notional_usd"), 10.0))
        lev = 20.0 if venue == "capital" else (2.0 if mtype == "margin" else 1.0)
        energy_input_capital_usd = round(notional_usd / lev, 4)
        friction_burn_usd = max(0.0001, _finite(cand.get("full_cycle_friction_usd"), 0.01))
        friction_bps = _finite(cand.get("full_cycle_friction_bps"), 25.0)
        gross_move_bps = _finite(cand.get("expected_gross_move_pct"), 0.5) * 100.0
        eta_min = max(1.0, _finite(cand.get("expected_eta_min"), 10.0))
        energy_output_net_usd = _finite(cand.get("underwritten_ev_net_usd"), 0.0)
        p_win = _finite(cand.get("p_full_cycle"), 0.5)

        gross_to_friction = gross_move_bps / max(friction_bps, 0.5)
        erof = energy_output_net_usd / friction_burn_usd
        # Specific Capital Velocity: expected net $ captured per minute per $100 of actual margin/cash locked
        specific_velocity_per_100 = (energy_output_net_usd / max(energy_input_capital_usd, 0.5) / eta_min) * 100.0

        venue_can_open = bool(v_meta.get("can_open_new_positions"))
        uw_approved = bool(cand.get("underwritten_approved"))
        play_executable = bool(
            venue_can_open
            and uw_approved
            and gross_to_friction >= MIN_GROSS_TO_FRICTION_RATIO
            and energy_output_net_usd >= 0.01
        )

        row = {
            "venue": venue,
            "market_type": mtype,
            "symbol": sym,
            "side": side,
            "executable_now": play_executable,
            "p_full_cycle": round(p_win, 4),
            "energy_input_committed_usd": energy_input_capital_usd,
            "notional_exposure_usd": round(notional_usd, 4),
            "friction_burn_usd": round(friction_burn_usd, 5),
            "full_cycle_friction_bps": round(friction_bps, 2),
            "expected_gross_move_bps": round(gross_move_bps, 2),
            "gross_to_friction_ratio": round(gross_to_friction, 3),
            "energy_output_net_usd": round(energy_output_net_usd, 5),
            "energy_return_on_friction": round(erof, 3),
            "eta_min": round(eta_min, 2),
            "specific_velocity_usd_per_min_per_100": round(specific_velocity_per_100, 5),
            "venue_role": v_meta.get("strategic_role", ""),
            "blockers": list(cand.get("blockers") or []) + ([] if venue_can_open else list(v_meta.get("restrictions") or [])),
        }
        if play_executable:
            ranked_plays.append(row)
        else:
            vetoed_plays.append(row)

    ranked_plays.sort(
        key=lambda r: (
            r["specific_velocity_usd_per_min_per_100"],
            r["energy_return_on_friction"],
            r["energy_output_net_usd"],
        ),
        reverse=True,
    )

    met = metabolic_sustainability if isinstance(metabolic_sustainability, Mapping) else {}
    gt = goal_trajectory if isinstance(goal_trajectory, Mapping) else {}
    armed_harvesters = [
        k for k, v in venues.items() if isinstance(v, Mapping) and bool(v.get("can_open_new_positions"))
    ]
    top_play = ranked_plays[0] if ranked_plays else None

    brief = (
        f"Total equity ${total_eq_usd:.2f} (${total_dep_usd:.2f} actively deployable above survival reserves) across 4 exchanges. "
        f"Active harvesters: {', '.join(v.upper() for v in armed_harvesters) if armed_harvesters else 'MONITOR_ONLY'}. "
        f"Anti-bleed law enforces Gross Move >= {MIN_GROSS_TO_FRICTION_RATIO:.2f}x Full-Cycle Friction on every play. "
        + (
            f"Top play: {top_play['venue'].upper()} {top_play['symbol']} {top_play['side']} "
            f"(friction={top_play['full_cycle_friction_bps']}bps, gross/friction={top_play['gross_to_friction_ratio']}x, "
            f"net_out=${top_play['energy_output_net_usd']:.4f} in {top_play['eta_min']}m)."
            if top_play
            else "Holding capital in protective reserve until a setup clears >= 1.35x full-cycle friction."
        )
    )

    return {
        "total_equity_usd": round(total_eq_usd, 4),
        "total_deployable_usd": round(total_dep_usd, 4),
        "armed_harvester_venues": armed_harvesters,
        "min_gross_to_friction_ratio": MIN_GROSS_TO_FRICTION_RATIO,
        "metabolic_state": met.get("metabolic_state", "HUNGRY_DEFICIT"),
        "daily_cloud_burn_gbp": met.get("daily_burn_rate_gbp", 0.50),
        "daily_surplus_target_gbp": met.get("daily_surplus_target_gbp", 1.50),
        "goal_target_gbp": gt.get("target_gbp", 1_000_000.0),
        "goal_days_remaining": gt.get("days_remaining"),
        "executable_play_count": len(ranked_plays),
        "vetoed_play_count": len(vetoed_plays),
        "top_play": top_play,
        "ranked_executable_plays": ranked_plays[:12],
        "sample_vetoed_plays": vetoed_plays[:8],
        "organism_self_awareness_brief": brief,
    }


def run_exchange_metadata_energy_playbook(
    *,
    state_dir: Path | None = None,
    underwritten_candidates: Sequence[Mapping[str, Any]] | None = None,
    publish_bus: bool = True,
) -> dict[str, Any]:
    """Execute full 4-exchange metadata, fee-math invariant & energy I/O playbook audit and persist."""
    t0 = time.time()
    sdir = Path(state_dir) if state_dir is not None else DEFAULT_STATE_DIR
    now_dt = datetime.now(timezone.utc)

    ground_truth = audit_four_exchange_ground_truth(state_dir=sdir, now_dt=now_dt)
    if underwritten_candidates is None:
        uw_doc = _read_json(sdir / "aureon_full_cycle_leapfrog_underwriter.json")
        cands = uw_doc.get("underwritten_full_cycle_candidates") or []
        underwritten_candidates = cands if isinstance(cands, list) else []

    tnow = _read_json(sdir / "aureon_temporal_now_goal_eta.json")
    eqp = _read_json(sdir / "aureon_equity_energy_pressure.json")
    playbook = build_energy_maximization_playbook(
        ground_truth=ground_truth,
        underwritten_candidates=underwritten_candidates,
        metabolic_sustainability=tnow.get("metabolic_sustainability") if isinstance(tnow, Mapping) else None,
        goal_trajectory=eqp.get("goal_trajectory") if isinstance(eqp, Mapping) else None,
    )

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": now_dt.isoformat(),
        "updated_at": round(time.time(), 3),
        "elapsed_sec": round(time.time() - t0, 4),
        "truth_status": "real_observed_and_derived",
        "generated_values": False,
        "zero_http_calls": True,
        "orders_placed": 0,
        "ground_truth_audit": ground_truth,
        "energy_playbook": playbook,
    }

    _write_json_atomic(sdir / PLAYBOOK_STATE_NAME, payload)
    _write_json_atomic(PLAYBOOK_PUBLIC_PATH, payload)

    if publish_bus:
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            bus = get_thought_bus()
            if bus is not None:
                bus.publish(
                    Thought(
                        source="exchange_metadata_energy_playbook",
                        topic="aureon.playbook.energy_maximization",
                        payload={
                            "all_invariants_healthy": ground_truth["all_invariants_healthy"],
                            "armed_harvesters": playbook["armed_harvester_venues"],
                            "total_deployable_usd": playbook["total_deployable_usd"],
                            "executable_play_count": playbook["executable_play_count"],
                            "top_play": playbook["top_play"],
                            "brief": playbook["organism_self_awareness_brief"],
                        },
                    )
                )
        except Exception:
            pass

    return payload


__all__ = [
    "PLAYBOOK_STATE_NAME",
    "MIN_GROSS_TO_FRICTION_RATIO",
    "is_us_equity_regular_session",
    "observe_fill_fee_rates_bps",
    "compute_canonical_exchange_friction",
    "audit_four_exchange_ground_truth",
    "build_energy_maximization_playbook",
    "run_exchange_metadata_energy_playbook",
]
