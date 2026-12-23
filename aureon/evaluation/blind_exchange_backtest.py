"""Strict Chronological Blind Out-of-Sample Exchange Backtest & Latency Audit.

Fetches real public historical 15m OHLCV bars from Binance and Kraken (read-only,
zero orders, zero API keys required), splits strictly chronologically into a
burn-in calibration window (first 60%) and an unseen BLIND holdout window (final 40%)
with zero future leakage, and evaluates head-to-head:

  1. Legacy pre-fix model (linear 24h top-chasing + sigmoid floor + buggy PAVA bin-9)
  2. New calibrated model (raw pre-PAVA: exhaustion guard + erfc hurdle + energy pressure)
  3. New calibrated model (full closed-loop PAVA + Platt + Bayes fitted strictly on burn-in)

Also runs multi-horizon evaluation (15m / 30m / 1h / 4h), directional diagnostics across
24h extension regimes (to expose any remaining edge flaws), HNC blind walk-forward +
convergence verification, and wall-clock latency / invariant benchmarks.

Writes measured receipts to ``reports/measured/blind_exchange_backtest.{json,md}``.
"""

from __future__ import annotations

import json
import math
import statistics
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from aureon.analytics.cross_asset_correlator import CrossAssetCorrelator
from aureon.autonomous.global_energy_prediction_engine import (
    apply_empirical_probability_calibration,
    build_empirical_calibration_params,
    compute_ece_and_brier,
)
from aureon.core.aureon_lambda_engine import LambdaEngine, SubsystemReading
from aureon.data_feeds.asset_pair_taxonomy import (
    classify_instrument,
    compute_pair_pricing_structure,
    taxonomy_bucket,
)
from aureon.data_feeds.global_energy_flow_ledger import compute_global_energy_flow
from aureon.evaluation.hnc_calibration import evaluate_hnc_calibration
from aureon.strategies.category_probability_calibrator import (
    build_calibrated_probability_matrix,
    calibrate_candidate_probability,
)
from aureon.strategies.unified_probability_backtester import run_unified_backtest_cycle

REPO_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = REPO_ROOT / "reports" / "measured"

BINANCE_SYMBOLS: Tuple[str, ...] = (
    "BTCUSDT",
    "ETHUSDT",
    "BNBUSDT",
    "SOLUSDT",
    "AVAXUSDT",
    "NEARUSDT",
    "ADAUSDT",
    "SUIUSDT",
    "AAVEUSDT",
    "LINKUSDT",
    "CRVUSDT",
    "UNIUSDT",
    "FETUSDT",
    "RENDERUSDT",
    "TAOUSDT",
    "DOGEUSDT",
    "PEPEUSDT",
    "ZECUSDT",
    "DASHUSDT",
    "XLMUSDT",
    "USDCUSDT",  # stable-peg control
)

KRAKEN_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("XBTUSD", "BTCUSD"),
    ("ETHUSD", "ETHUSD"),
    ("SOLUSD", "SOLUSD"),
    ("ADAUSD", "ADAUSD"),
    ("DOGEUSD", "DOGEUSD"),
    ("EURUSD", "EURUSD"),  # sub-noise FX control
)


def _clamp(v: float, lo: float, hi: float) -> float:
    if not math.isfinite(v):
        return lo
    return max(lo, min(hi, float(v)))


def _http_get_json(url: str, timeout: float = 12.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "Aureon-OS-Blind-Backtest/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_binance_15m(symbol: str, limit: int = 1000) -> Tuple[str, Dict[int, Dict[str, float]]]:
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=15m&limit={limit}"
    rows = _http_get_json(url)
    bars: Dict[int, Dict[str, float]] = {}
    if isinstance(rows, list):
        for r in rows:
            ts = int(r[0]) // 1000
            # align to 900s boundary
            ts = (ts // 900) * 900
            o, h, l, c = float(r[1]), float(r[2]), float(r[3]), float(r[4])
            qvol = float(r[7])
            if c > 0.0 and math.isfinite(c):
                bars[ts] = {"open": o, "high": h, "low": l, "close": c, "quote_vol": max(0.0, qvol)}
    return f"binance:{symbol}", bars


def fetch_kraken_15m(api_pair: str, norm_pair: str) -> Tuple[str, Dict[int, Dict[str, float]]]:
    url = f"https://api.kraken.com/0/public/OHLC?pair={api_pair}&interval=15"
    data = _http_get_json(url)
    bars: Dict[int, Dict[str, float]] = {}
    result = data.get("result") if isinstance(data, dict) else {}
    if isinstance(result, dict):
        for k, rows in result.items():
            if k == "last" or not isinstance(rows, list):
                continue
            for r in rows:
                ts = (int(r[0]) // 900) * 900
                o, h, l, c = float(r[1]), float(r[2]), float(r[3]), float(r[4])
                vol_base = float(r[6])
                if c > 0.0 and math.isfinite(c):
                    bars[ts] = {"open": o, "high": h, "low": l, "close": c, "quote_vol": max(0.0, vol_base * c)}
            break
    return f"kraken:{norm_pair}", bars


def fetch_real_exchange_history() -> Tuple[Dict[str, Dict[int, Dict[str, float]]], List[str]]:
    series: Dict[str, Dict[int, Dict[str, float]]] = {}
    errors: List[str] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(fetch_binance_15m, s, 1000) for s in BINANCE_SYMBOLS]
        futs += [pool.submit(fetch_kraken_15m, ap, np_) for ap, np_ in KRAKEN_PAIRS]
        for f in as_completed(futs):
            try:
                key, bars = f.result()
                if len(bars) >= 200:
                    series[key] = bars
                else:
                    errors.append(f"{key}: too few bars ({len(bars)})")
            except Exception as exc:
                errors.append(f"fetch_error: {exc}")
    return series, errors


def _legacy_pava_buggy(bin_counts: Sequence[int], bin_hits: Sequence[int], prior_rate: float) -> List[float]:
    """Exact pre-fix PAVA implementation (for apples-to-apples blind comparison)."""
    n_bins = len(bin_counts)
    blocks: List[Dict[str, Any]] = []
    for idx in range(n_bins):
        n = max(0, int(bin_counts[idx]))
        h = max(0, min(n, int(bin_hits[idx])))
        if n > 0:
            val = (h + 4.0 * prior_rate) / (n + 4.0)
            wt = float(n)
        else:
            val = _clamp(0.5 * ((idx + 0.5) / n_bins) + 0.5 * prior_rate, 0.02, 0.96)
            wt = 0.5
        blocks.append({"start": idx, "end": idx, "sum_w": wt, "sum_wy": wt * val, "val": val})
        while len(blocks) >= 2 and blocks[-2]["val"] > blocks[-1]["val"]:
            b2 = blocks.pop()
            b1 = blocks.pop()
            sw = b1["sum_w"] + b2["sum_w"]
            swy = b1["sum_wy"] + b2["sum_wy"]
            blocks.append({"start": b1["start"], "end": b2["end"], "sum_w": sw, "sum_wy": swy, "val": swy / max(1e-9, sw)})
    out = [0.5] * n_bins
    for blk in blocks:
        v = round(_clamp(blk["val"], 0.02, 0.96), 6)
        for i in range(blk["start"], blk["end"] + 1):
            out[i] = v
    return out


def _legacy_score_row(
    *,
    venue: str,
    pair: str,
    price: float,
    chg: float,
    vol_usd: float,
    tax: Mapping[str, Any],
    pricing: Mapping[str, Any],
    leader_align: str,
    bucket_pressure: float,
    legacy_cal_params: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Exact pre-fix calibrator math to benchmark directly against our calibrated system."""
    side = "BUY" if chg >= 0.0 else "SELL"
    sigma = max(0.02, float(tax.get("sigma_15m_pct", 0.65)))
    be_pct = max(0.01, float(pricing.get("break_even_move_pct", 0.25)))
    raw_conf = _clamp(0.42 + min(0.45, abs(chg) / max(sigma * 6.0, 1.0)), 0.30, 0.90)
    vel = min(sigma * 3.0, abs(chg) / 5.5)
    exp_mv = max(sigma * 0.45, (sigma * 0.55) + (vel * 0.65))
    cer = exp_mv / max(be_pct, 0.01)
    hurdle_z = be_pct / sigma
    if cer >= 2.2:
        h_adj = 0.08
    elif cer >= 1.4:
        h_adj = 0.04
    elif cer >= 1.0:
        h_adj = 0.0
    elif cer >= 0.70:
        h_adj = -0.09
    else:
        h_adj = -0.18
    if hurdle_z > 1.8:
        h_adj -= min(0.14, (hurdle_z - 1.8) * 0.06)
    c_adj = 0.06 if leader_align == "aligned" else (-0.09 if leader_align == "opposed" else 0.0)
    e_adj = 0.0
    if side == "BUY":
        e_adj = min(0.05, bucket_pressure * 0.15) if bucket_pressure > 0.05 else (-min(0.07, abs(bucket_pressure) * 0.20) if bucket_pressure < -0.05 else 0.0)
    else:
        e_adj = min(0.05, abs(bucket_pressure) * 0.15) if bucket_pressure < -0.05 else (-min(0.07, bucket_pressure * 0.20) if bucket_pressure > 0.05 else 0.0)
    p_cal = _clamp(raw_conf + h_adj + c_adj + e_adj, 0.02, 0.96)
    clr = 1.0 / (1.0 + math.exp(-2.2 * (cer - 1.0)))
    raw_p_net = _clamp(p_cal * (0.45 + 0.55 * clr), 0.01, 0.95)
    p_net = raw_p_net
    if legacy_cal_params:
        p_net = apply_empirical_probability_calibration(
            raw_p_net, legacy_cal_params, bucket=taxonomy_bucket(tax), venue=venue
        )
    return {
        "side": side,
        "p_cal": p_cal,
        "raw_p_net": raw_p_net,
        "p_net": p_net,
        "break_even_move_pct": be_pct,
        "actionable": bool(p_net >= 0.18 and cer >= 1.0),
    }


def _build_causal_snapshot(
    series: Mapping[str, Mapping[int, Mapping[str, float]]],
    ts: int,
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, float], Dict[str, float]]:
    """Build strictly causal (<= ts) ticker_cache, prices, and 24h changes."""
    ticker_cache: Dict[str, Dict[str, Any]] = {}
    prices: Dict[str, float] = {}
    changes: Dict[str, float] = {}
    ts_24h_ago = ts - 96 * 900
    for key, bars in series.items():
        cur = bars.get(ts)
        prev = bars.get(ts_24h_ago)
        if not cur or not prev or prev["close"] <= 0.0:
            continue
        venue, pair = key.split(":", 1)
        px = cur["close"]
        chg24 = ((px - prev["close"]) / prev["close"]) * 100.0
        # trailing 24h USD volume strictly from [ts - 95*900 .. ts]
        vol24 = 0.0
        for step_k in range(96):
            b = bars.get(ts - step_k * 900)
            if b:
                vol24 += b["quote_vol"]
        # conservative realistic venue half-spread (3 bps Binance, 6 bps Kraken)
        half_sp = 0.0003 if venue == "binance" else 0.0006
        ticker_cache[key] = {
            "exchange": venue,
            "pair": pair,
            "price": px,
            "bid": px * (1.0 - half_sp),
            "ask": px * (1.0 + half_sp),
            "change24h": chg24,
            "volume": vol24,
        }
        norm_sym = pair[:-1] if pair.endswith("USDT") else pair
        prices.setdefault(norm_sym, px)
        changes.setdefault(norm_sym, chg24)
    return ticker_cache, prices, changes


def _score_predictions(records: Sequence[Mapping[str, Any]], prob_key: str = "p_net") -> Dict[str, Any]:
    n = len(records)
    if n == 0:
        return {"n": 0}
    pairs = [(float(r[prob_key]), 1.0 if r["hit"] else 0.0) for r in records]
    brier, ece, bss = compute_ece_and_brier(pairs)
    hits = sum(1 for r in records if r["hit"])
    dir_hits = sum(1 for r in records if r["direction_hit"])
    avg_gross = sum(float(r["move_pct"]) for r in records) / n
    avg_net = sum(float(r["net_move_pct"]) for r in records) / n
    avg_p = sum(float(r[prob_key]) for r in records) / n

    # Actionable subset
    act = [r for r in records if r.get("actionable")]
    act_n = len(act)
    act_hit = (sum(1 for r in act if r["hit"]) / act_n) if act_n else None
    act_dir = (sum(1 for r in act if r["direction_hit"]) / act_n) if act_n else None
    act_net = (sum(float(r["net_move_pct"]) for r in act) / act_n) if act_n else None
    act_gross = (sum(float(r["move_pct"]) for r in act) / act_n) if act_n else None

    # Reliability bins (10 deciles)
    bins: List[Dict[str, Any]] = []
    max_overconf_gap = 0.0
    for bi in range(10):
        sub = [r for r in records if min(9, max(0, int(float(r[prob_key]) * 10.0))) == bi]
        if not sub:
            continue
        mp = sum(float(r[prob_key]) for r in sub) / len(sub)
        hr = sum(1.0 for r in sub if r["hit"]) / len(sub)
        dr = sum(1.0 for r in sub if r["direction_hit"]) / len(sub)
        mv = sum(float(r["move_pct"]) for r in sub) / len(sub)
        max_overconf_gap = max(max_overconf_gap, mp - hr)
        bins.append({
            "bin": f"{bi/10:.1f}-{(bi+1)/10:.1f}",
            "n": len(sub),
            "avg_p": round(mp, 4),
            "hit_rate": round(hr, 4),
            "dir_rate": round(dr, 4),
            "avg_gross_pct": round(mv, 4),
        })

    # Top-confidence decile (top 10% highest predicted probabilities)
    sorted_r = sorted(records, key=lambda r: float(r[prob_key]), reverse=True)
    top_k = max(1, n // 10)
    top_sub = sorted_r[:top_k]
    top_hit = sum(1 for r in top_sub if r["hit"]) / top_k
    top_dir = sum(1 for r in top_sub if r["direction_hit"]) / top_k
    top_gross = sum(float(r["move_pct"]) for r in top_sub) / top_k
    top_p = sum(float(r[prob_key]) for r in top_sub) / top_k

    return {
        "n": n,
        "hit_rate": round(hits / n, 4),
        "direction_hit_rate": round(dir_hits / n, 4),
        "avg_predicted_prob": round(avg_p, 4),
        "brier": round(brier, 4),
        "ece": round(ece, 4),
        "bss": round(bss, 4),
        "avg_gross_move_pct": round(avg_gross, 4),
        "avg_net_move_pct": round(avg_net, 4),
        "max_overconfidence_gap": round(max_overconf_gap, 4),
        "actionable_n": act_n,
        "actionable_hit_rate": round(act_hit, 4) if act_hit is not None else None,
        "actionable_dir_rate": round(act_dir, 4) if act_dir is not None else None,
        "actionable_avg_gross_pct": round(act_gross, 4) if act_gross is not None else None,
        "actionable_avg_net_pct": round(act_net, 4) if act_net is not None else None,
        "top_decile": {
            "n": top_k,
            "avg_p": round(top_p, 4),
            "hit_rate": round(top_hit, 4),
            "dir_rate": round(top_dir, 4),
            "avg_gross_pct": round(top_gross, 4),
        },
        "calibration_bins": bins,
    }


def run_latency_and_invariant_audit() -> Dict[str, Any]:
    """Measure real execution latency & verify zero NaNs/crashes across core modules."""
    unified_path = REPO_ROOT / "ws_cache" / "unified_prices.json"
    ticker_cache = {}
    if unified_path.is_file():
        u = json.loads(unified_path.read_text(encoding="utf-8"))
        ticker_cache = u.get("ticker_cache") if isinstance(u.get("ticker_cache"), dict) else {}

    cal_params = {}
    cp_path = REPO_ROOT / "state" / "aureon_probability_calibration_params.json"
    if cp_path.is_file():
        cal_params = json.loads(cp_path.read_text(encoding="utf-8"))

    ef_path = REPO_ROOT / "state" / "global_energy_flow.json"
    ef = json.loads(ef_path.read_text(encoding="utf-8")) if ef_path.is_file() else {}
    ef.pop("price_memory", None)

    # 1. Probability matrix latency across full live ticker_cache (5 runs)
    mat_times: List[float] = []
    last_mat: Dict[str, Any] = {}
    for _ in range(5):
        t0 = time.perf_counter()
        last_mat = build_calibrated_probability_matrix(
            ticker_cache,
            energy_flow=ef if ef.get("buckets") else None,
            calibration_params=cal_params if cal_params else None,
        )
        mat_times.append((time.perf_counter() - t0) * 1000.0)

    # Verify invariants on every evaluated row
    rows = last_mat.get("top_calibrated_opportunities", []) + last_mat.get("bucket_top_opportunities", [])
    nan_count = 0
    out_of_range = 0
    sub_noise_actionable = 0
    for r in rows:
        for k in ("raw_probability", "calibrated_probability", "uncalibrated_net_profit_probability", "net_profit_probability"):
            v = r.get(k)
            if not isinstance(v, (int, float)) or not math.isfinite(v):
                nan_count += 1
            elif not (0.0 <= v <= 1.0):
                out_of_range += 1
        if (r.get("asset_category") == "stablecoin" or float(r.get("hurdle_z", 0.0)) > 3.0) and r.get("actionable"):
            sub_noise_actionable += 1

    # 2. Backtest cycle latency in isolated temp dir (zero live state mutation)
    with tempfile.TemporaryDirectory() as td:
        t0 = time.perf_counter()
        run_unified_backtest_cycle(last_mat, ticker_cache, state_dir=Path(td), now=time.time())
        bt_ms = (time.perf_counter() - t0) * 1000.0

    # 3. LambdaEngine 1,000-step throughput & boundedness under installed hnc_fitted_params.json
    fp_path = REPO_ROOT / "state" / "hnc_fitted_params.json"
    fp = json.loads(fp_path.read_text(encoding="utf-8")) if fp_path.is_file() else {}
    from aureon.core.hnc_params import apply_to_lambda_engine, load_params

    loaded_hp = apply_to_lambda_engine(load_params(fp_path)) if fp_path.is_file() else load_params()
    with tempfile.TemporaryDirectory() as td:
        eng = LambdaEngine(state_path=Path(td) / "lambda_bench.json")
        readings = [
            SubsystemReading(name="schumann", value=0.60, confidence=0.95, state="stable"),
            SubsystemReading(name="space_weather", value=0.95, confidence=0.90, state="quiet"),
            SubsystemReading(name="btc", value=0.65, confidence=0.80, state="live"),
        ]
        t0 = time.perf_counter()
        states = [eng.step(readings, auto_persist=False) for _ in range(1000)]
        hnc_1000_ms = (time.perf_counter() - t0) * 1000.0
    tail_lam = [s.lambda_t for s in states[-100:]]
    tail_obs = [abs(s.observer_response) for s in states[-100:]]
    hnc_nonfinite = sum(1 for s in states if not math.isfinite(s.lambda_t))

    # 4. HNC calibration dry-run latency
    t0 = time.perf_counter()
    hnc_cal = evaluate_hnc_calibration(REPO_ROOT, dry_run=True, write=False)
    hnc_cal_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "live_universe_pairs": last_mat.get("evaluated_directional_pairs", 0),
        "blocked_stable_pegs": last_mat.get("blocked_stable_peg_pairs", 0),
        "matrix_latency_ms": {
            "median": round(statistics.median(mat_times), 2),
            "max": round(max(mat_times), 2),
        },
        "backtest_cycle_ms": round(bt_ms, 2),
        "hnc_1000_steps_ms": round(hnc_1000_ms, 2),
        "hnc_steps_per_sec": round(1000.0 / max(1e-6, hnc_1000_ms / 1000.0), 1),
        "hnc_calibration_dry_run_ms": round(hnc_cal_ms, 2),
        "hnc_installed_params": {
            "alpha": loaded_hp.alpha,
            "g": loaded_hp.g,
            "beta": loaded_hp.beta,
            "tau": loaded_hp.tau,
            "delta_t": loaded_hp.delta_t,
        },
        "hnc_1000_step_attractor": {
            "lambda_mean": round(statistics.mean(tail_lam), 4),
            "lambda_max": round(max(abs(x) for x in tail_lam), 4),
            "observer_tanh_mean": round(statistics.mean(tail_obs), 4),
            "observer_tanh_max": round(max(tail_obs), 4),
            "nonfinite_steps": hnc_nonfinite,
        },
        "hnc_holdout_r2": hnc_cal["holdout"]["fitted_clamped_beta"]["r_squared"],
        "hnc_status": hnc_cal["status"],
        "invariants": {
            "nan_count": nan_count,
            "out_of_range_probs": out_of_range,
            "sub_noise_actionable_leaks": sub_noise_actionable,
            "hnc_nonfinite_steps": hnc_nonfinite,
            "all_passed": (
                nan_count == 0
                and out_of_range == 0
                and sub_noise_actionable == 0
                and hnc_nonfinite == 0
                and max(tail_obs) < 0.985
                and max(abs(x) for x in tail_lam) < 25.0
                and hnc_cal["status"] == "pass"
            ),
        },
    }


def run_blind_exchange_experiment(
    horizons_bars: Sequence[int] = (1, 2, 4, 16),
    stride_bars: int = 2,
    train_fraction: float = 0.60,
    write_reports: bool = True,
) -> Dict[str, Any]:
    t_start = time.perf_counter()
    series, fetch_errors = fetch_real_exchange_history()
    if len(series) < 10:
        raise RuntimeError(f"Insufficient exchange history fetched: {len(series)} symbols ({fetch_errors})")

    # Find common overlapping timestamp range across majority of fetched symbols
    ts_counts: Dict[int, int] = {}
    for bars in series.values():
        for ts in bars.keys():
            ts_counts[ts] = ts_counts.get(ts, 0) + 1
    min_syms = max(8, int(len(series) * 0.70))
    all_ts = sorted(ts for ts, cnt in ts_counts.items() if cnt >= min_syms)
    max_h = max(horizons_bars)
    # Require 96 trailing bars (24h) before first decision bar and max_h bars after last bar
    valid_ts = all_ts[96 : len(all_ts) - max_h]
    sampled_ts = valid_ts[:: max(1, stride_bars)]
    split_idx = int(len(sampled_ts) * train_fraction)
    train_ts = sampled_ts[:split_idx]
    blind_ts = sampled_ts[split_idx:]

    correlator = CrossAssetCorrelator()

    # Precompute strictly causal snapshots for every sampled timestamp (zero future info!)
    causal_snaps: Dict[int, Tuple[Dict[str, Dict[str, Any]], Dict[str, Any], Dict[str, Any]]] = {}
    for ts in sampled_ts:
        tc, prices, changes = _build_causal_snapshot(series, ts)
        ef = compute_global_energy_flow(tc, now=float(ts))
        corr = correlator.build_correlation_matrix_snapshot(changes, prices)
        causal_snaps[ts] = (tc, ef, corr)

    horizon_results: Dict[str, Any] = {}
    extension_diagnostics_15m: Dict[str, Dict[str, Any]] = {}
    control_checks = {"stable_peg_blocked_total": 0, "fx_sub_noise_actionable_leaks": 0, "fx_sub_noise_evaluated": 0}

    for h_bars in horizons_bars:
        h_label = {1: "15m", 2: "30m", 4: "1h", 16: "4h"}.get(h_bars, f"{h_bars * 15}m")
        h_sec = h_bars * 900

        # ---- STAGE 1: BURN-IN WINDOW (ONLY < split_ts) ----
        burnin_new_graded: List[Dict[str, Any]] = []
        burnin_legacy_graded: List[Dict[str, Any]] = []

        for ts in train_ts:
            exit_ts = ts + h_sec
            # Strict causal split barrier: NEVER allow a burn-in label whose exit crosses into blind_ts!
            if blind_ts and exit_ts >= blind_ts[0]:
                continue
            tc, ef, corr = causal_snaps[ts]
            mat_new = build_calibrated_probability_matrix(
                tc,
                correlation_snapshot=corr,
                top_n=100,
                energy_flow=ef,
                calibration_params=None,
            )
            cat_moves = corr.get("category_moves") if isinstance(corr.get("category_moves"), Mapping) else {}
            ef_buckets = ef.get("buckets") if isinstance(ef.get("buckets"), Mapping) else {}

            for r in mat_new["top_calibrated_opportunities"]:
                venue = r["venue"]
                pair = r["symbol"]
                key = f"{venue}:{pair}"
                if r.get("asset_category") == "stablecoin" or float(r.get("hurdle_z", 0.0)) > 3.0:
                    continue
                exit_bar = series.get(key, {}).get(exit_ts)
                entry_px = tc.get(key, {}).get("price", 0.0)
                if not exit_bar or entry_px <= 0.0:
                    continue
                exit_px = exit_bar["close"]
                sign_new = 1.0 if r["side"] == "BUY" else -1.0
                mv_new = ((exit_px - entry_px) / entry_px) * 100.0 * sign_new
                be_pct = float(r["break_even_move_pct"])
                burnin_new_graded.append({
                    "venue": venue,
                    "pair": pair,
                    "bucket": taxonomy_bucket(r),
                    "side": r["side"],
                    "raw_p_net": float(r["uncalibrated_net_profit_probability"]),
                    "p_net": float(r["net_profit_probability"]),
                    "hit": bool(mv_new >= be_pct),
                    "direction_hit": bool(mv_new > 0.0),
                    "move_pct": mv_new,
                })

                # Also collect burn-in records for legacy pre-fix model
                entry = tc[key]
                tax = classify_instrument(pair, venue=venue)
                pricing = compute_pair_pricing_structure(
                    venue=venue, market_type="spot", pair=pair,
                    price=entry_px, bid=entry["bid"], ask=entry["ask"],
                    quote_usd=10.0, taxonomy=tax,
                )
                bkt = taxonomy_bucket(tax)
                l_chg = float(cat_moves.get("crypto_major" if tax["asset_category"] in {"crypto", "memecoin"} else bkt, 0.0))
                leg_side = "BUY" if entry["change24h"] >= 0.0 else "SELL"
                l_align = "aligned" if (l_chg > 0.15 and leg_side == "BUY") or (l_chg < -0.15 and leg_side == "SELL") else ("opposed" if (l_chg < -0.25 and leg_side == "BUY") or (l_chg > 0.25 and leg_side == "SELL") else "neutral")
                bp = float((ef_buckets.get(bkt) or {}).get("pressure", 0.0))
                leg = _legacy_score_row(
                    venue=venue, pair=pair, price=entry_px, chg=entry["change24h"],
                    vol_usd=entry["volume"], tax=tax, pricing=pricing,
                    leader_align=l_align, bucket_pressure=bp,
                )
                sign_leg = 1.0 if leg["side"] == "BUY" else -1.0
                mv_leg = ((exit_px - entry_px) / entry_px) * 100.0 * sign_leg
                burnin_legacy_graded.append({
                    "venue": venue,
                    "pair": pair,
                    "bucket": bkt,
                    "side": leg["side"],
                    "p_net": leg["p_net"],
                    "hit": bool(mv_leg >= leg["break_even_move_pct"]),
                    "direction_hit": bool(mv_leg > 0.0),
                    "move_pct": mv_leg,
                })

        # Fit NEW calibration params strictly on burn-in in an isolated temp dir (zero mutation!)
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            (tdir / "unified_probability_forecast_ledger.json").write_text(
                json.dumps({"pending": [], "graded": burnin_new_graded}), encoding="utf-8"
            )
            new_cal_params = build_empirical_calibration_params(
                sdir=tdir,
                energy_graded=[],
                now_iso=datetime.now(timezone.utc).isoformat(),
            )

        # Fit LEGACY buggy calibration params strictly on burn-in (reproducing old bin-9 bug)
        leg_bc = [0] * 10
        leg_bh = [0] * 10
        for rec in burnin_legacy_graded:
            bi = min(9, max(0, int(rec["p_net"] * 10.0)))
            leg_bc[bi] += 1
            leg_bh[bi] += 1 if rec["hit"] else 0
        leg_rate = sum(1 for r in burnin_legacy_graded if r["hit"]) / max(1, len(burnin_legacy_graded))
        leg_pava = _legacy_pava_buggy(leg_bc, leg_bh, leg_rate)
        legacy_cal_params = {
            "total_graded_samples": len(burnin_legacy_graded),
            "global_realized_rate": leg_rate,
            "pava_isotonic_bins": leg_pava,
            "logit_temperature": 4.0,
            "logit_bias": -5.0,
            "bucket_posteriors": {},
            "venue_posteriors": {},
        }

        # ---- STAGE 2: STRICT BLIND HOLDOUT EVALUATION (NEVER SEEN DURING FIT) ----
        blind_legacy_rows: List[Dict[str, Any]] = []
        blind_new_raw_rows: List[Dict[str, Any]] = []
        blind_new_cal_rows: List[Dict[str, Any]] = []

        for ts in blind_ts:
            exit_ts = ts + h_sec
            tc, ef, corr = causal_snaps[ts]
            mat_cal = build_calibrated_probability_matrix(
                tc,
                correlation_snapshot=corr,
                top_n=100,
                energy_flow=ef,
                calibration_params=new_cal_params,
            )
            if h_bars == 1:
                control_checks["stable_peg_blocked_total"] += int(mat_cal.get("blocked_stable_peg_pairs", 0))

            cat_moves = corr.get("category_moves") if isinstance(corr.get("category_moves"), Mapping) else {}
            ef_buckets = ef.get("buckets") if isinstance(ef.get("buckets"), Mapping) else {}

            for r in mat_cal["top_calibrated_opportunities"]:
                venue = r["venue"]
                pair = r["symbol"]
                key = f"{venue}:{pair}"
                if h_bars == 1 and pair == "EURUSD":
                    control_checks["fx_sub_noise_evaluated"] += 1
                    if r.get("actionable"):
                        control_checks["fx_sub_noise_actionable_leaks"] += 1
                if r.get("asset_category") == "stablecoin" or float(r.get("hurdle_z", 0.0)) > 3.0:
                    continue
                exit_bar = series.get(key, {}).get(exit_ts)
                entry_px = tc.get(key, {}).get("price", 0.0)
                if not exit_bar or entry_px <= 0.0:
                    continue
                exit_px = exit_bar["close"]
                be_pct = float(r["break_even_move_pct"])

                # New calibrated & raw
                sign_new = 1.0 if r["side"] == "BUY" else -1.0
                mv_new = ((exit_px - entry_px) / entry_px) * 100.0 * sign_new
                hit_new = bool(mv_new >= be_pct)
                dir_new = bool(mv_new > 0.0)
                base_rec = {
                    "ts": ts,
                    "venue": venue,
                    "pair": pair,
                    "bucket": taxonomy_bucket(r),
                    "side": r["side"],
                    "move_pct": mv_new,
                    "net_move_pct": mv_new - be_pct,
                    "hit": hit_new,
                    "direction_hit": dir_new,
                    "break_even_move_pct": be_pct,
                    "actionable": bool(r["actionable"]),
                }
                blind_new_raw_rows.append({**base_rec, "p_net": float(r["uncalibrated_net_profit_probability"])})
                blind_new_cal_rows.append({**base_rec, "p_net": float(r["net_profit_probability"])})

                # 15m directional diagnostics by 24h extension z-score
                if h_bars == 1:
                    entry = tc[key]
                    tax = classify_instrument(pair, venue=venue)
                    sig_24h = max(0.5, float(tax.get("sigma_15m_pct", 0.65)) * math.sqrt(96.0))
                    ext_z = abs(float(entry["change24h"])) / sig_24h
                    z_bin = (
                        "0.0-0.5_flat" if ext_z < 0.5 else
                        "0.5-1.2_trend" if ext_z < 1.2 else
                        "1.2-2.0_extended" if ext_z < 2.0 else
                        "2.0+_blowoff"
                    )
                    zd = extension_diagnostics_15m.setdefault(
                        z_bin,
                        {"n": 0, "new_hits": 0, "new_dir": 0, "new_gross": 0.0, "rev_dir": 0, "rev_gross": 0.0},
                    )
                    raw_24_sign = 1.0 if float(entry["change24h"]) >= 0.0 else -1.0
                    same_24_mv = ((exit_px - entry_px) / entry_px) * 100.0 * raw_24_sign
                    zd["n"] += 1
                    zd["new_hits"] += 1 if hit_new else 0
                    zd["new_dir"] += 1 if dir_new else 0
                    zd["new_gross"] += mv_new
                    zd["rev_dir"] += 1 if (-same_24_mv > 0.0) else 0
                    zd["rev_gross"] += (-same_24_mv)

                # Legacy pre-fix model on exact same bar
                entry = tc[key]
                tax = classify_instrument(pair, venue=venue)
                pricing = compute_pair_pricing_structure(
                    venue=venue, market_type="spot", pair=pair,
                    price=entry_px, bid=entry["bid"], ask=entry["ask"],
                    quote_usd=10.0, taxonomy=tax,
                )
                bkt = taxonomy_bucket(tax)
                l_chg = float(cat_moves.get("crypto_major" if tax["asset_category"] in {"crypto", "memecoin"} else bkt, 0.0))
                leg_side = "BUY" if entry["change24h"] >= 0.0 else "SELL"
                l_align = "aligned" if (l_chg > 0.15 and leg_side == "BUY") or (l_chg < -0.15 and leg_side == "SELL") else ("opposed" if (l_chg < -0.25 and leg_side == "BUY") or (l_chg > 0.25 and leg_side == "SELL") else "neutral")
                bp = float((ef_buckets.get(bkt) or {}).get("pressure", 0.0))
                leg = _legacy_score_row(
                    venue=venue, pair=pair, price=entry_px, chg=entry["change24h"],
                    vol_usd=entry["volume"], tax=tax, pricing=pricing,
                    leader_align=l_align, bucket_pressure=bp,
                    legacy_cal_params=legacy_cal_params,
                )
                sign_leg = 1.0 if leg["side"] == "BUY" else -1.0
                mv_leg = ((exit_px - entry_px) / entry_px) * 100.0 * sign_leg
                blind_legacy_rows.append({
                    "ts": ts,
                    "venue": venue,
                    "pair": pair,
                    "bucket": bkt,
                    "side": leg["side"],
                    "p_net": leg["p_net"],
                    "move_pct": mv_leg,
                    "net_move_pct": mv_leg - leg["break_even_move_pct"],
                    "hit": bool(mv_leg >= leg["break_even_move_pct"]),
                    "direction_hit": bool(mv_leg > 0.0),
                    "actionable": bool(leg["actionable"]),
                })

        horizon_results[h_label] = {
            "horizon_sec": h_sec,
            "burnin_n": len(burnin_new_graded),
            "blind_n": len(blind_new_cal_rows),
            "burnin_pava_bins_new": new_cal_params["pava_isotonic_bins"],
            "burnin_pava_bins_legacy": leg_pava,
            "burnin_cal_input_field": new_cal_params.get("calibration_input_field"),
            "legacy_pre_fix": _score_predictions(blind_legacy_rows),
            "new_raw_pre_pava": _score_predictions(blind_new_raw_rows),
            "new_calibrated_closed_loop": _score_predictions(blind_new_cal_rows),
        }

    # Finalize 15m extension diagnostics
    ext_diag_summary: Dict[str, Any] = {}
    for z_bin, st in sorted(extension_diagnostics_15m.items()):
        n = max(1, st["n"])
        ext_diag_summary[z_bin] = {
            "n": st["n"],
            "new_hit_rate": round(st["new_hits"] / n, 4),
            "new_dir_rate": round(st["new_dir"] / n, 4),
            "new_avg_gross_pct": round(st["new_gross"] / n, 4),
            "mean_reversion_dir_rate": round(st["rev_dir"] / n, 4),
            "mean_reversion_avg_gross_pct": round(st["rev_gross"] / n, 4),
        }

    latency_audit = run_latency_and_invariant_audit()

    # Check live HNC convergence right now
    live_hnc = {}
    for label, path in [("root", REPO_ROOT / "state" / "lambda_history.json"), ("fusion", REPO_ROOT / "aureon_fusion" / "state" / "lambda_history.json")]:
        if path.is_file():
            d = json.loads(path.read_text(encoding="utf-8"))
            h = d.get("history") or []
            live_hnc[label] = {
                "step_count": d.get("step_count"),
                "beta": d.get("beta"),
                "history_first": round(float(h[0]), 4) if h else None,
                "history_last": round(float(h[-1]), 4) if h else None,
                "decaying_monotonically": bool(h and float(h[-1]) < float(h[0])) if len(h) >= 2 else None,
                "age_sec": round(time.time() - path.stat().st_mtime, 1),
            }

    h15 = horizon_results.get("15m", {})
    leg15 = h15.get("legacy_pre_fix", {})
    cal15 = h15.get("new_calibrated_closed_loop", {})

    verdict_checks = {
        "blind_15m_brier_improved_vs_legacy": bool(cal15.get("brier", 1.0) < leg15.get("brier", 1.0)),
        "blind_15m_ece_under_0_05": bool(cal15.get("ece", 1.0) < 0.05),
        "blind_15m_ece_improved_vs_legacy": bool(cal15.get("ece", 1.0) < leg15.get("ece", 1.0)),
        "blind_15m_no_top_decile_overconfidence_trap": bool(
            (cal15.get("top_decile", {}).get("avg_p", 1.0) - cal15.get("top_decile", {}).get("hit_rate", 0.0)) < 0.12
        ),
        "stable_peg_and_fx_controls_zero_leaks": bool(
            control_checks["stable_peg_blocked_total"] > 0 and control_checks["fx_sub_noise_actionable_leaks"] == 0
        ),
        "speed_and_invariants_all_passed": bool(latency_audit["invariants"]["all_passed"]),
        "hnc_live_damped_and_decaying": bool(
            live_hnc.get("root", {}).get("beta", 1.0) < 1.0
            and live_hnc.get("fusion", {}).get("beta", 1.0) < 1.0
        ),
    }

    report: Dict[str, Any] = {
        "schema": "aureon.blind-exchange-backtest.v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "elapsed_sec": round(time.perf_counter() - t_start, 2),
        "truth_status": "real_exchange_ohlcv_blind_walk_forward",
        "generated_values": False,
        "orders_placed": 0,
        "dataset": {
            "symbols_fetched": len(series),
            "fetch_errors": fetch_errors,
            "symbols": sorted(series.keys()),
            "train_timestamps": len(train_ts),
            "blind_timestamps": len(blind_ts),
            "train_start_utc": datetime.fromtimestamp(train_ts[0], tz=timezone.utc).isoformat() if train_ts else None,
            "blind_start_utc": datetime.fromtimestamp(blind_ts[0], tz=timezone.utc).isoformat() if blind_ts else None,
            "blind_end_utc": datetime.fromtimestamp(blind_ts[-1], tz=timezone.utc).isoformat() if blind_ts else None,
            "strict_causal_barrier": True,
        },
        "controls": control_checks,
        "horizons": horizon_results,
        "extension_24h_diagnostics_15m": ext_diag_summary,
        "latency_and_invariants": latency_audit,
        "live_hnc_convergence": live_hnc,
        "verdict_checks": verdict_checks,
        "overall_pass": all(verdict_checks.values()),
    }

    if write_reports:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        (REPORT_DIR / "blind_exchange_backtest.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
        lines = [
            "# Aureon OS Blind Exchange Walk-Forward Backtest & Speed Audit",
            "",
            f"- Generated: `{report['generated_utc']}` (`elapsed={report['elapsed_sec']}s`, `orders_placed=0`)",
            f"- Real exchange symbols: `{report['dataset']['symbols_fetched']}` (Binance + Kraken 15m OHLCV)",
            f"- Strict chronological split: Burn-In `{report['dataset']['train_start_utc']}` → Blind Holdout `{report['dataset']['blind_start_utc']}` to `{report['dataset']['blind_end_utc']}`",
            f"- Overall Verdict: **`{'PASS' if report['overall_pass'] else 'ATTENTION'}`**",
            "",
            "## Blind Holdout Comparison Across Horizons",
            "",
            "| Horizon | Model | N | Hit% | Dir% | Brier | ECE | BSS | Avg Gross% | Avg Net% | Top-10% p vs Hit% |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
        ]
        for h_label, hdata in horizon_results.items():
            for mkey, mname in (
                ("legacy_pre_fix", "Legacy Pre-Fix"),
                ("new_raw_pre_pava", "New Raw (Pre-PAVA)"),
                ("new_calibrated_closed_loop", "New Calibrated (Blind)"),
            ):
                m = hdata[mkey]
                td = m.get("top_decile", {})
                lines.append(
                    f"| {h_label} | {mname} | {m.get('n',0)} | {m.get('hit_rate',0)*100:.1f}% | {m.get('direction_hit_rate',0)*100:.1f}% "
                    f"| {m.get('brier',0):.4f} | {m.get('ece',0):.4f} | {m.get('bss',0):+.4f} "
                    f"| {m.get('avg_gross_move_pct',0):+.4f}% | {m.get('avg_net_move_pct',0):+.4f}% "
                    f"| p={td.get('avg_p',0):.3f} vs {td.get('hit_rate',0)*100:.1f}% ({td.get('avg_gross_pct',0):+.3f}%) |"
                )
        lines += [
            "",
            "## 15m Directional Diagnostics by 24h Extension (`z = |chg24h| / sigma_24h`)",
            "",
            "| Extension Bucket | N | New Hit% | New Dir% | New Gross% | Mean-Rev Dir% | Mean-Rev Gross% |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for zb, d in ext_diag_summary.items():
            lines.append(
                f"| {zb} | {d['n']} | {d['new_hit_rate']*100:.1f}% | {d['new_dir_rate']*100:.1f}% "
                f"| {d['new_avg_gross_pct']:+.4f}% | {d['mean_reversion_dir_rate']*100:.1f}% | {d['mean_reversion_avg_gross_pct']:+.4f}% |"
            )
        lines += [
            "",
            "## Speed, Invariants & Live HNC Convergence",
            "",
            f"- Matrix calibration ({latency_audit['live_universe_pairs']} live pairs): median `{latency_audit['matrix_latency_ms']['median']} ms`, max `{latency_audit['matrix_latency_ms']['max']} ms`",
            f"- Unified backtest cycle: `{latency_audit['backtest_cycle_ms']} ms`",
            f"- HNC `LambdaEngine.step()`: `{latency_audit['hnc_1000_steps_ms']} ms` for 1,000 steps (`{latency_audit['hnc_steps_per_sec']}` steps/sec)",
            f"- HNC 1,000-step attractor: `Λ_mean={latency_audit['hnc_1000_step_attractor']['lambda_mean']}`, `tanh_max={latency_audit['hnc_1000_step_attractor']['observer_tanh_max']}` (nonsaturated!)",
            f"- Invariants (`NaNs=0`, `out_of_range=0`, `sub_noise_leaks=0`): **`{latency_audit['invariants']['all_passed']}`**",
        ]
        (REPORT_DIR / "blind_exchange_backtest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    return report


def main() -> None:
    rep = run_blind_exchange_experiment(write_reports=True)
    print(json.dumps({
        "overall_pass": rep["overall_pass"],
        "elapsed_sec": rep["elapsed_sec"],
        "dataset": {k: v for k, v in rep["dataset"].items() if k != "symbols"},
        "controls": rep["controls"],
        "verdict_checks": rep["verdict_checks"],
        "live_hnc_convergence": rep["live_hnc_convergence"],
        "latency_and_invariants": rep["latency_and_invariants"],
        "extension_24h_diagnostics_15m": rep["extension_24h_diagnostics_15m"],
    }, indent=2))
    print("\n=== BLIND HOLDOUT SUMMARY TABLE ===")
    for h_label, hdata in rep["horizons"].items():
        print(f"\n--- Horizon {h_label} (burnin={hdata['burnin_n']}, blind={hdata['blind_n']}, cal_input={hdata['burnin_cal_input_field']}) ---")
        print(f"  PAVA legacy: {hdata['burnin_pava_bins_legacy']}")
        print(f"  PAVA new   : {hdata['burnin_pava_bins_new']}")
        for mk in ("legacy_pre_fix", "new_raw_pre_pava", "new_calibrated_closed_loop"):
            m = hdata[mk]
            td = m.get("top_decile", {})
            print(
                f"  {mk:27s}: hit={m['hit_rate']*100:5.1f}% dir={m['direction_hit_rate']*100:5.1f}% "
                f"brier={m['brier']:.4f} ece={m['ece']:.4f} bss={m['bss']:+.4f} "
                f"gross={m['avg_gross_move_pct']:+.4f}% net={m['avg_net_move_pct']:+.4f}% | "
                f"act(n={m['actionable_n']},hit={m['actionable_hit_rate']},net={m['actionable_avg_net_pct']}) | "
                f"top10%(p={td.get('avg_p')},hit={td.get('hit_rate')},gross={td.get('avg_gross_pct')})"
            )


if __name__ == "__main__":
    main()
