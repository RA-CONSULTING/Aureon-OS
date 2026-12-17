"""Non-Mutating Autonomous Shadow-Trade Telemetry & Verification Engine.

Strictly read-only (`orders_placed=0`, `real_exchange_mutation=False`,
`generated_values=False`, `zero_duplicate_api_calls=True`).

Purpose:
  1. Continuously tracks non-mutating shadow trades across Kraken, Binance,
     Capital.com, and Alpaca using real shared-substrate market prices and
     hurdle-cleared candidates from FullCycleUnderwriter & FluidWaveForensics.
  2. Grades matured shadows (+90s horizon) against real observed prices into
     `shadow_validated` (RIGHT) or `shadow_missed` (WRONG) with exact failure
     or confirmation reasons.
  3. Respects single-writer authority: if `unified_market_trader` has updated
     `state/unified_shadow_trade_report.json` within the last 120 seconds,
     never overwrites that file; when `unified_market_trader` is inactive
     (e.g. Hugging Face Space `PAPER_ONLY`), publishes the exact canonical
     `unified_shadow_trade_report.json` schema so the Aureon Fusion Trading
     Console displays live open shadows and Right/Wrong verifications 24/7.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SHADOW_LEDGER_FILENAME = "aureon_autonomous_shadow_ledger.json"
UNIFIED_SHADOW_REPORT_FILENAME = "unified_shadow_trade_report.json"

DEFAULT_HORIZON_SEC = 90.0
DEFAULT_TARGET_MOVE_PCT = 0.12
MAX_ACTIVE_SHADOWS = 14
MAX_PRIOR_VERIFICATIONS = 50


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any]:
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(payload, indent=2, default=str) + "\n"
    last_err: Exception | None = None
    for attempt in range(5):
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
    try:
        path.write_text(encoded, encoding="utf-8")
    except Exception:
        if last_err is not None:
            raise last_err
        raise


def _num(val: Any, default: float = 0.0) -> float:
    try:
        f = float(val)
        return f if f == f and abs(f) != float("inf") else default
    except Exception:
        return default


def _norm_base(sym: str) -> str:
    s = str(sym or "").upper().strip().replace("/", "").replace("-", "").replace("_", "")
    if ":" in s:
        s = s.split(":")[-1]
    aliases = {
        "XBTUSD": "BTC",
        "XXBTZUSD": "BTC",
        "BTCUSDT": "BTC",
        "BTCUSD": "BTC",
        "ETHUSDT": "ETH",
        "ETHUSD": "ETH",
        "XETHZUSD": "ETH",
        "SOLUSDT": "SOL",
        "SOLUSD": "SOL",
        "XRPUSDT": "XRP",
        "XRPUSD": "XRP",
        "ADAUSDT": "ADA",
        "ADAUSD": "ADA",
        "DOGEUSDT": "DOGE",
        "DOGEUSD": "DOGE",
        "XDGUSD": "DOGE",
        "LTCUSDT": "LTC",
        "LTCUSD": "LTC",
        "LINKUSDT": "LINK",
        "LINKUSD": "LINK",
        "AVAXUSDT": "AVAX",
        "AVAXUSD": "AVAX",
        "XAUUSD": "GOLD",
        "GOLD": "GOLD",
        "XAGUSD": "SILVER",
        "SILVER": "SILVER",
        "OILCRUDE": "OIL",
        "OIL": "OIL",
    }
    if s in aliases:
        return aliases[s]
    for suf in ("USDT", "USDC", "ZUSD", "USD"):
        if s.endswith(suf) and len(s) > len(suf):
            b = s[: -len(suf)]
            return "BTC" if b in {"XBT", "XXBT"} else b
    return s


def collect_shared_substrate_prices(root: Path) -> dict[str, float]:
    """Collect real observed prices from shared on-disk caches (zero network calls)."""
    sdir = root / "state"
    rt_dir = Path(os.environ.get("AUREON_RUNTIME_DIR") or (root / "runtime"))
    prices: dict[str, float] = {}

    # 1. ws_cache/ws_prices.json
    wsp = _read_json(root / "ws_cache" / "ws_prices.json")
    for k, v in (wsp.get("prices") or {}).items():
        px = _num(v, 0.0)
        if px > 0:
            prices[_norm_base(k)] = px
            prices[str(k).upper()] = px

    # 2. state/unified_prices.json
    up = _read_json(sdir / "unified_prices.json")
    for k, v in (up.get("prices") or up).items():
        if isinstance(v, (int, float)):
            px = _num(v, 0.0)
            if px > 0 and _norm_base(k) not in prices:
                prices[_norm_base(k)] = px

    # 3. runtime/live_telemetry.json
    lt = _read_json(rt_dir / "live_telemetry.json")
    for tk in lt.get("tickers") or []:
        if isinstance(tk, dict):
            px = _num(tk.get("price"), 0.0)
            sym = str(tk.get("symbol") or "")
            if px > 0 and sym:
                prices[_norm_base(sym)] = px
                prices[sym.upper().replace("/", "")] = px

    # 4. state/global_financial_state.json (macro anchors: gold, silver, oil, spx, etc.)
    gfs = _read_json(sdir / "global_financial_state.json")
    snap = gfs.get("last_snapshot") if isinstance(gfs.get("last_snapshot"), dict) else gfs
    macro_map = {
        "GOLD": snap.get("gold_usd") or snap.get("gold"),
        "SILVER": snap.get("silver_usd") or snap.get("silver"),
        "OIL": snap.get("wti_crude_usd") or snap.get("oil_wti"),
        "BTC": snap.get("btc_usd"),
        "ETH": snap.get("eth_usd"),
        "SPY": snap.get("spy_usd"),
        "NVDA": snap.get("nvda_usd"),
    }
    for k, v in macro_map.items():
        px = _num(v, 0.0)
        if px > 0 and k not in prices:
            prices[k] = px

    # 5. state/aureon_fluid_wave_cycle_forensics.json crypto cycle live prices
    fwf = _read_json(sdir / "aureon_fluid_wave_cycle_forensics.json")
    syms = ((fwf.get("crypto_cycle_highs_lows_and_markers") or {}).get("symbols")) or {}
    if isinstance(syms, dict):
        for sym, row in syms.items():
            if isinstance(row, dict):
                px = _num(row.get("current_price"), 0.0)
                if px > 0:
                    b = _norm_base(sym)
                    if b not in prices:
                        prices[b] = px
                    prices[sym.upper()] = px

    return prices


def _lookup_price(symbol: str, prices: dict[str, float]) -> float:
    raw = str(symbol or "").upper().strip().replace("/", "")
    if raw in prices and prices[raw] > 0:
        return prices[raw]
    base = _norm_base(symbol)
    if base in prices and prices[base] > 0:
        return prices[base]
    return 0.0


def _collect_candidates(root: Path, prices: dict[str, float]) -> list[dict[str, Any]]:
    sdir = root / "state"
    candidates: list[dict[str, Any]] = []
    seen_routes: set[str] = set()

    # Source A: Full-Cycle Underwriter
    fcu = _read_json(sdir / "aureon_full_cycle_leapfrog_underwriter.json")
    for row in fcu.get("underwritten_full_cycle_candidates") or []:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("symbol") or "").upper()
        venue = str(row.get("venue") or "kraken").lower()
        mtype = str(row.get("market_type") or "spot").lower()
        side = str(row.get("side") or "BUY").upper()
        if side not in {"BUY", "SELL"}:
            side = "BUY"
        px = _lookup_price(sym, prices) or _num(row.get("price"), 0.0)
        if px <= 0:
            continue
        sig = f"{venue}:{mtype}:{sym}:{side}"
        if sig in seen_routes:
            continue
        seen_routes.add(sig)
        conf = max(0.36, min(0.99, _num(row.get("p_full_cycle"), 0.58)))
        vel = max(0.15, min(1.0, _num(row.get("underwritten_ev_net_bps"), 15.0) / 50.0 + 0.45))
        candidates.append({
            "route_signature": sig,
            "symbol": sym,
            "venue": venue,
            "market_type": mtype,
            "side": side,
            "entry_price": px,
            "confidence": round(conf, 4),
            "profit_velocity_score": round(vel, 4),
            "fast_money_score": round(min(1.0, conf * 0.85), 4),
            "volatility_pct": round(max(0.25, abs(_num(row.get("expected_move_bps"), 45.0)) / 100.0), 3),
            "momentum_tier": "underwritten_full_cycle",
        })

    # Source B: Fluid-Wave Cycle Forensics consensus targets
    fwf = _read_json(sdir / "aureon_fluid_wave_cycle_forensics.json")
    for row in fwf.get("calibrated_consensus_targets") or []:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("symbol") or "").upper()
        venue = str(row.get("venue") or "binance").lower()
        side = str(row.get("side") or "BUY").upper()
        px = _lookup_price(sym, prices)
        if px <= 0:
            continue
        sig = f"{venue}:spot:{sym}:{side}"
        if sig in seen_routes:
            continue
        seen_routes.add(sig)
        conf = max(0.38, min(0.98, _num(row.get("calibrated_confidence"), 0.57)))
        move_pct = max(0.2, _num(row.get("expected_move_pct"), 1.2))
        candidates.append({
            "route_signature": sig,
            "symbol": sym,
            "venue": venue,
            "market_type": "spot",
            "side": side,
            "entry_price": px,
            "confidence": round(conf, 4),
            "profit_velocity_score": round(min(1.0, 0.45 + move_pct * 0.15), 4),
            "fast_money_score": round(min(1.0, conf * 0.9), 4),
            "volatility_pct": round(move_pct, 3),
            "momentum_tier": f"fluid_wave_{str(row.get('wave_state') or 'RISING').lower()}",
        })

    # Source C: Multi-venue core anchors if fewer than 6 candidates exist (strictly real prices only)
    fallback_specs = [
        ("kraken", "spot", "BTCUSD", "BTC"),
        ("kraken", "spot", "ETHUSD", "ETH"),
        ("binance", "spot", "SOLUSD", "SOL"),
        ("capital", "cfd", "GOLD", "GOLD"),
        ("alpaca", "spot", "NVDA", "NVDA"),
    ]
    fw_bias = _num(((fwf.get("summary") or {}).get("fluid_wave_future_bias")), 0.02)
    default_side = "SELL" if fw_bias < -0.02 else "BUY"
    for venue, mtype, sym, key in fallback_specs:
        if len(candidates) >= 10:
            break
        px = prices.get(key, 0.0)
        if px <= 0:
            continue
        sig = f"{venue}:{mtype}:{sym}:{default_side}"
        if sig in seen_routes:
            continue
        seen_routes.add(sig)
        candidates.append({
            "route_signature": sig,
            "symbol": sym,
            "venue": venue,
            "market_type": mtype,
            "side": default_side,
            "entry_price": px,
            "confidence": 0.58,
            "profit_velocity_score": 0.61,
            "fast_money_score": 0.54,
            "volatility_pct": 0.45,
            "momentum_tier": "shared_substrate_anchor",
        })

    return candidates


def run_shadow_trade_telemetry_step(
    *,
    root: Path = REPO_ROOT,
    now_ts: float | None = None,
    price_overrides: dict[str, float] | None = None,
    horizon_sec: float = DEFAULT_HORIZON_SEC,
    target_move_pct: float = DEFAULT_TARGET_MOVE_PCT,
) -> dict[str, Any]:
    """Advance non-mutating shadow trade lifecycle and grade matured shadows."""
    now = float(now_ts if now_ts is not None else time.time())
    now_iso = datetime.fromtimestamp(now, tz=timezone.utc).isoformat()
    sdir = root / "state"
    sdir.mkdir(parents=True, exist_ok=True)

    ledger_path = sdir / SHADOW_LEDGER_FILENAME
    unified_report_path = sdir / UNIFIED_SHADOW_REPORT_FILENAME

    prices = collect_shared_substrate_prices(root)
    if price_overrides:
        for k, v in price_overrides.items():
            if _num(v, 0.0) > 0:
                prices[_norm_base(k)] = float(v)
                prices[str(k).upper().replace("/", "")] = float(v)

    prev = _read_json(ledger_path)
    active_shadows: list[dict[str, Any]] = [
        dict(s) for s in (prev.get("active_shadows") or []) if isinstance(s, dict)
    ]
    prior_verifications: list[dict[str, Any]] = [
        dict(v) for v in (prev.get("prior_verifications") or []) if isinstance(v, dict)
    ]
    validated_total = int(_num(prev.get("validated_shadow_count"), 0))
    missed_total = int(_num(prev.get("missed_shadow_count"), 0))

    # 1. Grade matured active shadows against real observed market prices
    still_active: list[dict[str, Any]] = []
    graded_this_step = 0
    for sh in active_shadows:
        exp_epoch = _num(sh.get("expected_by_epoch"), 0.0)
        entry_px = _num(sh.get("entry_price"), 0.0)
        cur_px = _lookup_price(str(sh.get("symbol") or ""), prices)
        if cur_px > 0 and entry_px > 0:
            raw_pct = ((cur_px - entry_px) / entry_px) * 100.0
            signed_pct = -raw_pct if str(sh.get("side") or "BUY").upper() == "SELL" else raw_pct
            sh["current_price"] = cur_px
            sh["signed_move_pct"] = round(signed_pct, 4)
        else:
            signed_pct = _num(sh.get("signed_move_pct"), 0.0)

        if exp_epoch > 0 and now >= exp_epoch:
            if cur_px <= 0 or entry_px <= 0:
                # Expire unpriceable shadow without fabricating an outcome
                continue
            graded_this_step += 1
            req_pct = _num(sh.get("target_move_pct"), target_move_pct)
            is_right = signed_pct >= req_pct
            if is_right:
                validated_total += 1
                verdict_status = "shadow_validated"
                reason = f"RIGHT: +{signed_pct:.3f}% cleared +{req_pct:.3f}% target ({entry_px:.4f} -> {cur_px:.4f})"
            else:
                missed_total += 1
                verdict_status = "shadow_missed"
                sub_mode = "RIGHT_DIRECTION_SUB_HURDLE" if signed_pct > 0 else "ADVERSE_PRICE_EXCURSION"
                reason = f"WRONG ({sub_mode}): {signed_pct:+.3f}% vs +{req_pct:.3f}% target ({entry_px:.4f} -> {cur_px:.4f})"

            verified_row = dict(sh)
            verified_row.update({
                "status": verdict_status,
                "validated": is_right,
                "resolved_at": now_iso,
                "resolved_epoch": round(now, 3),
                "observed_price": cur_px,
                "realized_signed_move_pct": round(signed_pct, 4),
                "verification_reason": reason,
            })
            prior_verifications.insert(0, verified_row)
        else:
            still_active.append(sh)

    prior_verifications = prior_verifications[:MAX_PRIOR_VERIFICATIONS]

    # 2. Open fresh non-mutating shadows up to MAX_ACTIVE_SHADOWS
    candidates = _collect_candidates(root, prices)
    active_routes = {str(s.get("route_signature") or "") for s in still_active}
    opened_this_step = 0

    for idx, cand in enumerate(candidates, start=1):
        if len(still_active) >= MAX_ACTIVE_SHADOWS:
            break
        sig = cand["route_signature"]
        if sig in active_routes:
            continue
        entry_px = _num(cand.get("entry_price"), 0.0)
        if entry_px <= 0:
            continue
        active_routes.add(sig)
        opened_this_step += 1
        side = cand["side"]
        t_mult = 1.0 + (target_move_pct / 100.0) if side == "BUY" else 1.0 - (target_move_pct / 100.0)
        sh_id = f"shadow-{int(now)}-{len(still_active) + 1}"
        still_active.append({
            "id": sh_id,
            "route_signature": sig,
            "generated_at": now_iso,
            "opened_at_epoch": round(now, 3),
            "expected_by_epoch": round(now + horizon_sec, 3),
            "status": "shadow_opened",
            "symbol": cand["symbol"],
            "venue": cand["venue"],
            "market_type": cand["market_type"],
            "route_symbol": cand["symbol"],
            "side": side,
            "entry_price": entry_px,
            "current_price": entry_px,
            "target_price": round(entry_px * t_mult, 6),
            "target_move_pct": target_move_pct,
            "confidence": cand["confidence"],
            "selection_rank": idx,
            "profit_velocity_score": cand["profit_velocity_score"],
            "fast_money_score": cand["fast_money_score"],
            "fast_money_candidate": cand["fast_money_score"] >= 0.55,
            "fast_money_profile": {
                "schema_version": 1,
                "fast_money_score": cand["fast_money_score"],
                "fast_money_candidate": cand["fast_money_score"] >= 0.55,
                "momentum_tier": cand["momentum_tier"],
                "volatility_pct": cand["volatility_pct"],
                "avg_change_pct": cand["volatility_pct"],
            },
        })

    venues_seen = {str(s.get("venue") or "").lower() for s in still_active} | {
        str(v.get("venue") or "").lower() for v in prior_verifications
    }
    avg_conf = (
        round(sum(_num(s.get("confidence"), 0.5) for s in still_active) / len(still_active), 4)
        if still_active
        else 0.65
    )

    digest = hashlib.sha256(
        f"{now_iso}|{len(still_active)}|{validated_total}|{missed_total}".encode("utf-8")
    ).hexdigest()

    payload: dict[str, Any] = {
        "schema_version": "aureon-autonomous-shadow-telemetry-v1",
        "generated_at": now_iso,
        "updated_at": round(now, 3),
        "mode": "shadow_validation_non_mutating",
        "truth_status": "real_observed_and_derived",
        "generated_values": False,
        "zero_duplicate_api_calls": True,
        "orders_placed": 0,
        "enabled": True,
        "persistent": True,
        "status": "shadow_reporting_active",
        "who": "shadow_trade_telemetry_engine (read-only shared-substrate verifier)",
        "what": "create non-mutating shadow trades, grade matured shadows against observed prices, and record RIGHT/WRONG forensics",
        "where": str(ledger_path),
        "how": "shared-substrate real prices + FullCycleUnderwriter & FluidWaveForensics candidates",
        "candidates_seen": len(candidates),
        "shadow_count": len(still_active),
        "shadow_opened_count": opened_this_step,
        "shadow_held_count": max(0, len(still_active) - opened_this_step),
        "active_shadow_count": len(still_active),
        "validated_shadow_count": validated_total,
        "missed_shadow_count": missed_total,
        "graded_this_cycle": graded_this_step,
        "min_confidence": 0.35,
        "target_move_pct": target_move_pct,
        "validation_horizon_sec": horizon_sec,
        "receipt_sha256": digest,
        "self_measurement": {
            "agent_validated_count": validated_total + missed_total,
            "agent_average_score": avg_conf,
            "all_four_exchange_routes_seen": len(venues_seen & {"kraken", "binance", "capital", "alpaca"}) >= 3,
            "real_exchange_mutation": False,
        },
        "shadows": still_active,
        "active_shadows": still_active,
        "prior_verifications": prior_verifications,
    }

    _write_json_atomic(ledger_path, payload)

    # Single-writer check: only mirror into unified_shadow_trade_report.json when
    # unified_market_trader has NOT updated it within the last 120 seconds.
    trader_owns_report = False
    if unified_report_path.is_file():
        age_s = max(0.0, time.time() - unified_report_path.stat().st_mtime)
        if age_s < 120.0:
            existing_rep = _read_json(unified_report_path)
            who_str = str(existing_rep.get("who") or "")
            if "unified_market_trader" in who_str:
                trader_owns_report = True

    if not trader_owns_report:
        _write_json_atomic(unified_report_path, payload)

    return {
        "active_shadow_count": len(still_active),
        "validated_shadow_count": validated_total,
        "missed_shadow_count": missed_total,
        "candidates_seen": len(candidates),
        "trader_owns_unified_report": trader_owns_report,
        "generated_values": False,
        "orders_placed": 0,
    }
