"""Unified Probability Forecast Ledger & Rolling Backtester.

Zero-HTTP, zero-order empirical grading loop for the calibrated probability matrix
across all 4 venues and all Aureon taxonomy buckets.

Records forward probability forecasts with their entry price and break-even hurdle,
grades matured forecasts once ``horizon_sec`` has elapsed against real unified prices,
computes Brier scores, hit rates, calibration curves, and Laplace-smoothed per-bucket
validation scores, and feeds those empirical scores back into
``category_probability_calibrator`` and ``unified_market_trader``.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from aureon.data_feeds.asset_pair_taxonomy import taxonomy_bucket

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
FORECAST_LEDGER_FILENAME = "unified_probability_forecast_ledger.json"
BACKTEST_SUMMARY_FILENAME = "unified_probability_backtest.json"

MAX_PENDING_FORECASTS = 400
MAX_GRADED_HISTORY = 3000
LAPLACE_PRIOR_N = 10.0
LAPLACE_PRIOR_MEAN = 0.5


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


def _resolve_state_dir(state_dir: Path | str | None) -> Path:
    return Path(state_dir) if state_dir is not None else STATE_DIR


def _load_ledger(state_dir: Path) -> dict[str, Any]:
    raw = _read_json_safe(state_dir / FORECAST_LEDGER_FILENAME)
    pending = raw.get("pending") if isinstance(raw.get("pending"), list) else []
    graded = raw.get("graded") if isinstance(raw.get("graded"), list) else []
    expired_cnt = int(_finite(raw.get("expired_no_price_count"), 0.0))
    return {
        "schema_version": 1,
        "updated_at": _finite(raw.get("updated_at"), 0.0),
        "pending": [p for p in pending if isinstance(p, dict)],
        "graded": [g for g in graded if isinstance(g, dict)],
        "expired_no_price_count": max(0, expired_cnt),
    }


def _lookup_price(ticker_cache: Mapping[str, Any], venue: str, pair: str) -> float:
    if not isinstance(ticker_cache, Mapping):
        return 0.0
    v = str(venue or "").lower().strip()
    p = str(pair or "").upper().strip()
    row = ticker_cache.get(f"{v}:{p}")
    if isinstance(row, Mapping):
        px = _finite(row.get("price"), 0.0)
        if px > 0.0:
            return px
    return 0.0


def _aggregate_group(records: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(records)
    if n <= 0:
        return {
            "n": 0,
            "hits": 0,
            "hit_rate": 0.0,
            "direction_hit_rate": 0.0,
            "brier": 0.25,
            "smoothed_score": round(LAPLACE_PRIOR_MEAN, 4),
        }
    hits = sum(1 for r in records if bool(r.get("hit")))
    dir_hits = sum(1 for r in records if bool(r.get("direction_hit")))
    brier_sum = sum(_finite(r.get("brier"), 0.25) for r in records)
    smoothed = (hits + LAPLACE_PRIOR_N * LAPLACE_PRIOR_MEAN) / (n + LAPLACE_PRIOR_N)
    return {
        "n": n,
        "hits": hits,
        "hit_rate": round(hits / n, 4),
        "direction_hit_rate": round(dir_hits / n, 4),
        "brier": round(brier_sum / n, 4),
        "smoothed_score": round(smoothed, 4),
    }


def _build_summary(
    ledger: Mapping[str, Any],
    *,
    now_ts: float,
    horizon_sec: int = 900,
) -> dict[str, Any]:
    pending = ledger.get("pending") if isinstance(ledger.get("pending"), list) else []
    graded = ledger.get("graded") if isinstance(ledger.get("graded"), list) else []
    expired_cnt = int(_finite(ledger.get("expired_no_price_count"), 0.0))

    total_graded = len(graded)
    if total_graded > 0:
        hits = sum(1 for r in graded if bool(r.get("hit")))
        dir_hits = sum(1 for r in graded if bool(r.get("direction_hit")))
        brier_sum = sum(_finite(r.get("brier"), 0.25) for r in graded)
        move_sum = sum(_finite(r.get("move_pct"), 0.0) for r in graded)
        hit_rate = round(hits / total_graded, 4)
        direction_hit_rate = round(dir_hits / total_graded, 4)
        brier_score = round(brier_sum / total_graded, 4)
        mean_move_pct = round(move_sum / total_graded, 4)
    else:
        hit_rate = 0.0
        direction_hit_rate = 0.0
        brier_score = 0.25
        mean_move_pct = 0.0

    by_bucket: dict[str, list[dict[str, Any]]] = {}
    by_venue: dict[str, list[dict[str, Any]]] = {}
    bins: dict[int, list[dict[str, Any]]] = {i: [] for i in range(10)}

    for rec in graded:
        b = str(rec.get("bucket") or "crypto_altcoin")
        v = str(rec.get("venue") or "unknown").lower()
        by_bucket.setdefault(b, []).append(rec)
        by_venue.setdefault(v, []).append(rec)
        p_net = max(0.0, min(0.999999, _finite(rec.get("p_net"), 0.5)))
        bin_idx = min(9, max(0, int(p_net * 10.0)))
        bins[bin_idx].append(rec)

    per_bucket = {b: _aggregate_group(recs) for b, recs in sorted(by_bucket.items())}
    per_venue = {v: _aggregate_group(recs) for v, recs in sorted(by_venue.items())}

    calibration_curve: list[dict[str, Any]] = []
    ece_acc = 0.0
    for idx in range(10):
        recs = bins[idx]
        if not recs:
            continue
        lo = idx / 10.0
        hi = (idx + 1) / 10.0
        pred_avg = sum(_finite(r.get("p_net"), 0.5) for r in recs) / len(recs)
        real_rate = sum(1.0 for r in recs if bool(r.get("hit"))) / len(recs)
        if total_graded > 0:
            ece_acc += (len(recs) / total_graded) * abs(pred_avg - real_rate)
        calibration_curve.append(
            {
                "p_bin": f"{lo:.1f}-{hi:.1f}",
                "n": len(recs),
                "predicted_avg": round(pred_avg, 4),
                "realized_rate": round(real_rate, 4),
            }
        )
    clim_brier = hit_rate * (1.0 - hit_rate) if total_graded > 0 else 0.25
    brier_skill_score = round(1.0 - (brier_score / clim_brier), 4) if clim_brier > 1e-6 else 0.0
    ece_score = round(ece_acc, 4)

    eff_horizon = int(horizon_sec)
    if pending:
        eff_horizon = int(_finite(pending[-1].get("horizon_sec"), float(horizon_sec)))
    elif graded:
        eff_horizon = int(_finite(graded[-1].get("horizon_sec"), float(horizon_sec)))

    return {
        "schema_version": 1,
        "generated_at": _utc_iso(now_ts),
        "updated_at": round(now_ts, 3),
        "horizon_sec": eff_horizon,
        "truth_status": "real_derived" if total_graded > 0 else "warming_up",
        "generated_values": False,
        "zero_http_calls": True,
        "orders_placed": 0,
        "total_graded": total_graded,
        "pending_count": len(pending),
        "expired_no_price_count": expired_cnt,
        "hit_rate": hit_rate,
        "direction_hit_rate": direction_hit_rate,
        "brier_score": brier_score,
        "ece": ece_score,
        "brier_skill_score": brier_skill_score,
        "mean_move_pct": mean_move_pct,
        "per_bucket": per_bucket,
        "per_venue": per_venue,
        "calibration_curve": calibration_curve,
    }


def record_forecasts(
    prob_matrix: Mapping[str, Any],
    ticker_cache: Mapping[str, Any],
    *,
    state_dir: Path | str | None = None,
    now: float | None = None,
    horizon_sec: int = 900,
    max_new: int = 40,
) -> int:
    """Record new calibrated probability forecasts into the pending ledger."""
    s_dir = _resolve_state_dir(state_dir)
    now_ts = time.time() if now is None else float(now)
    ledger = _load_ledger(s_dir)
    pending: list[dict[str, Any]] = ledger["pending"]

    existing_keys: set[str] = {
        f"{str(p.get('venue') or '').lower()}:{str(p.get('pair') or '').upper()}:{str(p.get('side') or '').upper()}"
        for p in pending
    }

    top_opps = (
        prob_matrix.get("top_calibrated_opportunities")
        if isinstance(prob_matrix, Mapping) and isinstance(prob_matrix.get("top_calibrated_opportunities"), list)
        else []
    )
    bucket_opps = (
        prob_matrix.get("bucket_top_opportunities")
        if isinstance(prob_matrix, Mapping) and isinstance(prob_matrix.get("bucket_top_opportunities"), list)
        else []
    )

    # Prioritize actionable rows from top_calibrated_opportunities, then up to 1 best row per bucket, then rest
    actionable_rows: list[Mapping[str, Any]] = []
    non_actionable_rows: list[Mapping[str, Any]] = []
    for row in top_opps:
        if not isinstance(row, Mapping):
            continue
        if bool(row.get("actionable")):
            actionable_rows.append(row)
        else:
            non_actionable_rows.append(row)

    per_bucket_rows: list[Mapping[str, Any]] = []
    seen_buckets_best: set[str] = set()
    for src in (bucket_opps, top_opps):
        for row in src:
            if not isinstance(row, Mapping):
                continue
            b = taxonomy_bucket(row)
            if b not in seen_buckets_best:
                seen_buckets_best.add(b)
                per_bucket_rows.append(row)

    ordered_candidates = actionable_rows + per_bucket_rows + non_actionable_rows

    added = 0
    cap_new = max(0, int(max_new))
    for row in ordered_candidates:
        if added >= cap_new or len(pending) >= MAX_PENDING_FORECASTS:
            break
        if str(row.get("pair_archetype") or "") == "stable_peg_pair" or not bool(row.get("directional_tradable", True)):
            continue
        if str(row.get("asset_category") or "") == "stablecoin" or _finite(row.get("hurdle_z"), 0.0) > 3.0:
            continue
        venue = str(row.get("venue") or "").lower().strip()
        pair = str(row.get("symbol") or row.get("pair") or "").upper().strip()
        side = str(row.get("side") or "BUY").upper().strip()
        if not venue or not pair or side not in {"BUY", "SELL"}:
            continue

        dedupe_key = f"{venue}:{pair}:{side}"
        if dedupe_key in existing_keys:
            continue

        entry_price = _lookup_price(ticker_cache, venue, pair)
        if entry_price <= 0.0:
            continue

        bucket = taxonomy_bucket(row)
        fid = hashlib.sha1(f"{venue}|{pair}|{side}|{now_ts}".encode("utf-8")).hexdigest()
        raw_p_net = _finite(
            row.get("uncalibrated_net_profit_probability", row.get("net_profit_probability")),
            0.5,
        )
        pending.append(
            {
                "id": fid,
                "venue": venue,
                "pair": pair,
                "bucket": bucket,
                "side": side,
                "entry_price": round(entry_price, 8),
                "raw_p_net": round(raw_p_net, 6),
                "p_net": round(_finite(row.get("net_profit_probability"), 0.5), 6),
                "p_cal": round(_finite(row.get("calibrated_probability"), 0.5), 6),
                "break_even_move_pct": round(_finite(row.get("break_even_move_pct"), 0.25), 6),
                "created_at": round(now_ts, 3),
                "horizon_sec": int(horizon_sec),
            }
        )
        existing_keys.add(dedupe_key)
        added += 1

    ledger["pending"] = pending[:MAX_PENDING_FORECASTS]
    ledger["updated_at"] = round(now_ts, 3)
    _write_json_atomic(s_dir / FORECAST_LEDGER_FILENAME, ledger)
    return added


def grade_matured_forecasts(
    ticker_cache: Mapping[str, Any],
    *,
    state_dir: Path | str | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    """Grade all matured forecasts against live ticker_cache prices and persist backtest summary."""
    s_dir = _resolve_state_dir(state_dir)
    now_ts = time.time() if now is None else float(now)
    ledger = _load_ledger(s_dir)
    pending: list[dict[str, Any]] = ledger["pending"]
    graded: list[dict[str, Any]] = ledger["graded"]
    expired_cnt = int(ledger.get("expired_no_price_count", 0))

    still_pending: list[dict[str, Any]] = []
    graded_now = 0
    expired_now = 0

    for rec in pending:
        created_at = _finite(rec.get("created_at"), 0.0)
        f_horizon = max(1.0, _finite(rec.get("horizon_sec"), 900.0))
        age = now_ts - created_at
        if age < f_horizon:
            still_pending.append(rec)
            continue

        venue = str(rec.get("venue") or "").lower().strip()
        pair = str(rec.get("pair") or "").upper().strip()
        entry_price = _finite(rec.get("entry_price"), 0.0)
        cur_price = _lookup_price(ticker_cache, venue, pair)

        if cur_price <= 0.0 or entry_price <= 0.0:
            if age > 3.0 * f_horizon:
                expired_cnt += 1
                expired_now += 1
            else:
                still_pending.append(rec)
            continue

        side = str(rec.get("side") or "BUY").upper().strip()
        sign = 1.0 if side == "BUY" else -1.0
        move_pct = ((cur_price - entry_price) / entry_price) * 100.0 * sign
        be_pct = _finite(rec.get("break_even_move_pct"), 0.25)
        p_net = _finite(rec.get("p_net"), 0.5)
        hit = bool(move_pct >= be_pct)
        direction_hit = bool(move_pct > 0.0)
        brier = (p_net - (1.0 if hit else 0.0)) ** 2

        graded.append(
            {
                **rec,
                "graded_at": round(now_ts, 3),
                "exit_price": round(cur_price, 8),
                "move_pct": round(move_pct, 6),
                "hit": hit,
                "direction_hit": direction_hit,
                "brier": round(brier, 6),
            }
        )
        graded_now += 1

    ledger["pending"] = still_pending[:MAX_PENDING_FORECASTS]
    ledger["graded"] = graded[-MAX_GRADED_HISTORY:]
    ledger["expired_no_price_count"] = expired_cnt
    ledger["updated_at"] = round(now_ts, 3)
    _write_json_atomic(s_dir / FORECAST_LEDGER_FILENAME, ledger)

    summary = _build_summary(ledger, now_ts=now_ts)
    summary["graded_this_cycle"] = graded_now
    summary["expired_this_cycle"] = expired_now
    _write_json_atomic(s_dir / BACKTEST_SUMMARY_FILENAME, summary)
    return summary


def run_unified_backtest_cycle(
    prob_matrix: Mapping[str, Any],
    ticker_cache: Mapping[str, Any],
    *,
    state_dir: Path | str | None = None,
    now: float | None = None,
    horizon_sec: int = 900,
    max_new: int = 40,
) -> dict[str, Any]:
    """Run one complete zero-HTTP backtest cycle: grade matured forecasts, record new ones, persist summary."""
    s_dir = _resolve_state_dir(state_dir)
    now_ts = time.time() if now is None else float(now)
    graded_summary = grade_matured_forecasts(ticker_cache, state_dir=s_dir, now=now_ts)
    recorded_now = record_forecasts(
        prob_matrix,
        ticker_cache,
        state_dir=s_dir,
        now=now_ts,
        horizon_sec=horizon_sec,
        max_new=max_new,
    )
    ledger = _load_ledger(s_dir)
    summary = _build_summary(ledger, now_ts=now_ts, horizon_sec=horizon_sec)
    summary["graded_this_cycle"] = int(graded_summary.get("graded_this_cycle", 0))
    summary["expired_this_cycle"] = int(graded_summary.get("expired_this_cycle", 0))
    summary["recorded_this_cycle"] = recorded_now
    _write_json_atomic(s_dir / BACKTEST_SUMMARY_FILENAME, summary)
    return summary


def load_history_validation_scores(state_dir: Path | str | None = None) -> dict[str, float]:
    """Load Laplace-smoothed per-bucket validation scores from unified_probability_backtest.json."""
    s_dir = _resolve_state_dir(state_dir)
    raw = _read_json_safe(s_dir / BACKTEST_SUMMARY_FILENAME)
    per_bucket = raw.get("per_bucket") if isinstance(raw.get("per_bucket"), Mapping) else {}
    scores: dict[str, float] = {}
    for bucket, info in per_bucket.items():
        if not isinstance(info, Mapping):
            continue
        score = _finite(info.get("smoothed_score"), -1.0)
        if 0.0 <= score <= 1.0:
            scores[str(bucket)] = score
    return scores
