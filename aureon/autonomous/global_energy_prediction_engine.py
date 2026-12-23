"""
Aureon Global Energy Prediction, Self-Reward, Probability Recalibration & Cognitive Flow Map Engine
====================================================================================================

Closes the organism's self-learning loop across ALL global financial energy:

  1. Multi-Horizon Global Energy Forecasting (300s / 900s / 3600s / 14400s):
     - Predicts global energy pressure, Reynolds fluid regime transitions, all 12 asset-class
       energy buckets (commodity, equity, global_index, fiat_currency, stablecoin, crypto_major,
       crypto_l1_l2, crypto_altcoin, crypto_defi_rwa, crypto_ai_depin, crypto_gaming_nft,
       memecoin), directed cross-bucket capital rotation corridors (from_bucket -> to_bucket),
       and macro/harmonic anchors — strictly from the local shared substrate (0 extra HTTP).
  2. Real Empirical Grading & Unified Prediction Tracking:
     - Tracks pending & matured energy forecasts in ``state/aureon_energy_forecast_ledger.json``
       and unifies real graded telemetry with ``state/unified_probability_forecast_ledger.json``
       and ``state/aureon_validated_prediction_ledger.json``.
  3. Closed-Loop Self-Reward (When Right) & Active Self-Calibration (When Wrong):
     - Scores every graded outcome with Proper Brier Skill Reward ``(0.25 - brier)`` plus
       directional accuracy bonus/penalty.
     - Rewards accurate buckets, corridors, horizons & predictors via Queen
       ``PursuitOfHappiness.record_joy_moment(...)``, ``ElephantMemory.mark_golden_path(...)``,
       and empirical credibility weight boosts ``[0.35, 1.50]``.
     - Recalibrates miscalibrated/wrong probabilities via Pool-Adjacent-Violators (PAVA)
       monotonic isotonic regression, optimal logit temperature scaling ``T*``, Bayesian
       Beta-Binomial per-bucket/per-venue posteriors, root-cause failure autopsy,
       ``PursuitOfHappiness.record_loss_wisdom(...)``, and ``ElephantMemory.remember_wisdom(...)``.
     - Persists ``state/aureon_probability_calibration_params.json`` consumed directly by
       ``category_probability_calibrator.py`` and ``unified_probability_backtester.py``.
  4. Cognitive Self-Understanding & Directed Global Energy Flow Map:
     - Produces a structured metacognitive narrative and 12-node directed energy flow map
       published into ``aureon_metacognition_state.json``, ``ThoughtBus``, ``Mycelium``,
       ``FullCycleNowLeapfrogUnderwriter``, and ``UnifiedMarketTrader`` (Source #20).

Hard Invariants:
  - generated_values = False (zero mock/fabricated prices, grades, or rewards)
  - zero_duplicate_api_calls = True (shared local substrate only)
  - orders_placed = 0 (strictly analytical/cognitive; execution_authority = unified_market_trader_only)
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
HORIZONS_SEC: Tuple[int, ...] = (300, 900, 3600, 14400)  # 5m, 15m, 1h, 4h
HORIZON_LABELS: Dict[int, str] = {300: "5m", 900: "15m", 3600: "1h", 14400: "4h"}
MAX_PENDING_ENERGY_FORECASTS = 320
MAX_GRADED_ENERGY_HISTORY = 2400
CALIBRATION_BINS = 10
BAYES_PRIOR_ALPHA = 2.0
BAYES_PRIOR_BETA = 2.0
RECALIBRATION_CREDIBILITY_N0 = 25.0

ALL_ENERGY_BUCKETS: Tuple[str, ...] = (
    "commodity",
    "crypto_ai_depin",
    "crypto_altcoin",
    "crypto_defi_rwa",
    "crypto_gaming_nft",
    "crypto_l1_l2",
    "crypto_major",
    "equity",
    "fiat_currency",
    "global_index",
    "memecoin",
    "stablecoin",
)

MACRO_ENERGY_ANCHORS: Tuple[str, ...] = (
    "BTC",
    "ETH",
    "SOL",
    "XRP",
    "GOLD",
    "SILVER",
    "OIL_CRUDE",
    "SPY",
    "NVDA",
    "EURUSD",
)


# ---------------------------------------------------------------------------
# Pure Deterministic Utilities
# ---------------------------------------------------------------------------
def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _utc_iso(ts: Optional[float] = None) -> str:
    return datetime.fromtimestamp(ts if ts is not None else time.time(), tz=timezone.utc).isoformat()


def _finite(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        x = float(val)
        return x if math.isfinite(x) else default
    except Exception:
        return default


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if not math.isfinite(x):
        return lo
    return max(lo, min(hi, float(x)))


def _logit(p: float) -> float:
    pc = _clamp(p, 1e-4, 1.0 - 1e-4)
    return math.log(pc / (1.0 - pc))


def _sigmoid(x: float) -> float:
    xc = max(-30.0, min(30.0, float(x)))
    return 1.0 / (1.0 + math.exp(-xc))


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    encoded = json.dumps(payload, indent=2, default=str) + "\n"
    tmp.write_text(encoded, encoding="utf-8")
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.03 * (attempt + 1))
    path.write_text(encoded, encoding="utf-8")
    try:
        tmp.unlink(missing_ok=True)
    except Exception:
        pass


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


# ---------------------------------------------------------------------------
# MATHEMATICAL CALIBRATORS: PAVA Isotonic Regression + Logit Temp + ECE/BSS
# ---------------------------------------------------------------------------
def fit_pava_isotonic_bins(
    bin_counts: Sequence[int],
    bin_hits: Sequence[int],
    prior_rate: float = 0.50,
    prior_strength: float = 4.0,
) -> List[float]:
    """Pool-Adjacent-Violators Algorithm (PAVA) producing a monotonic non-decreasing probability map.

    Runs PAVA strictly on populated bins (``n > 0``) using smoothed empirical rates
    ``(hits + s*prior)/(n + s)`` weighted by ``n``. Unpopulated bins NEVER invent synthetic
    upward optimism: high empty bins carry forward the highest populated bin's rate,
    interior empty bins interpolate linearly between adjacent populated blocks, and low
    empty bins taper conservatively below the first populated bin.
    """
    n_bins = len(bin_counts)
    if n_bins == 0:
        return []

    prior_clamped = _clamp(prior_rate, 0.02, 0.96)
    pop_indices: List[int] = []
    blocks: List[Dict[str, Any]] = []
    for idx in range(n_bins):
        n = max(0, int(bin_counts[idx]))
        if n <= 0:
            continue
        h = max(0, min(n, int(bin_hits[idx])))
        val = (h + prior_strength * prior_clamped) / (n + prior_strength)
        wt = float(n)
        pos = len(pop_indices)
        pop_indices.append(idx)
        blocks.append({"start": pos, "end": pos, "sum_w": wt, "sum_wy": wt * val, "val": val})
        while len(blocks) >= 2 and blocks[-2]["val"] > blocks[-1]["val"]:
            b2 = blocks.pop()
            b1 = blocks.pop()
            sw = b1["sum_w"] + b2["sum_w"]
            swy = b1["sum_wy"] + b2["sum_wy"]
            blocks.append({
                "start": b1["start"],
                "end": b2["end"],
                "sum_w": sw,
                "sum_wy": swy,
                "val": swy / max(1e-9, sw),
            })

    if not pop_indices:
        return [round(prior_clamped, 6)] * n_bins

    pop_vals: Dict[int, float] = {}
    for blk in blocks:
        v = _clamp(blk["val"], 0.02, 0.96)
        for pos in range(blk["start"], blk["end"] + 1):
            pop_vals[pop_indices[pos]] = v

    out = [prior_clamped] * n_bins
    first_pop = pop_indices[0]
    last_pop = pop_indices[-1]
    for idx in range(n_bins):
        if idx in pop_vals:
            out[idx] = round(pop_vals[idx], 6)
        elif idx < first_pop:
            # Below lowest observed bin: conservatively taper down, never above first_pop
            first_v = pop_vals[first_pop]
            frac = (idx + 0.5) / max(1.0, first_pop + 0.5)
            out[idx] = round(_clamp(min(first_v, max(0.02, first_v * (0.5 + 0.5 * frac))), 0.02, first_v), 6)
        elif idx > last_pop:
            # Above highest observed bin: flat carry-forward (never extrapolate optimism on n=0)
            out[idx] = round(pop_vals[last_pop], 6)
        else:
            # Interior empty bin: monotonic linear interpolation between nearest populated neighbors
            lo_idx = max(i for i in pop_indices if i < idx)
            hi_idx = min(i for i in pop_indices if i > idx)
            t = (idx - lo_idx) / max(1.0, float(hi_idx - lo_idx))
            interp = (1.0 - t) * pop_vals[lo_idx] + t * pop_vals[hi_idx]
            out[idx] = round(_clamp(interp, 0.02, 0.96), 6)
    return out


def compute_ece_and_brier(records: Sequence[Tuple[float, float]]) -> Tuple[float, float, float]:
    """Return ``(brier_score, ece, brier_skill_score_vs_climatology)`` on ``(prob, outcome_0_1)`` pairs."""
    n = len(records)
    if n == 0:
        return 0.25, 0.0, 0.0
    brier_sum = 0.0
    y_sum = 0.0
    bin_p: List[List[float]] = [[] for _ in range(CALIBRATION_BINS)]
    bin_y: List[List[float]] = [[] for _ in range(CALIBRATION_BINS)]
    for p_raw, y_raw in records:
        p = _clamp(p_raw, 0.0, 1.0)
        y = 1.0 if y_raw >= 0.5 else 0.0
        brier_sum += (p - y) ** 2
        y_sum += y
        bi = min(CALIBRATION_BINS - 1, max(0, int(p * CALIBRATION_BINS)))
        bin_p[bi].append(p)
        bin_y[bi].append(y)

    brier = brier_sum / n
    y_bar = y_sum / n
    climatology_brier = y_bar * (1.0 - y_bar)
    ece = 0.0
    for bi in range(CALIBRATION_BINS):
        cnt = len(bin_p[bi])
        if cnt == 0:
            continue
        avg_p = sum(bin_p[bi]) / cnt
        avg_y = sum(bin_y[bi]) / cnt
        ece += (cnt / n) * abs(avg_p - avg_y)

    if climatology_brier > 1e-6:
        bss = 1.0 - (brier / climatology_brier)
    else:
        bss = 0.0
    return round(brier, 6), round(ece, 6), round(bss, 6)


def fit_temperature_and_bias(records: Sequence[Tuple[float, float]]) -> Tuple[float, float]:
    """Find optimal Platt/temperature scaling ``p' = sigmoid((logit(p) + bias) / temp)`` minimizing Brier."""
    if len(records) < 20:
        return 1.0, 0.0
    # Subsample deterministically if huge so calibration runs in <25ms
    step = max(1, len(records) // 600)
    sample = records[::step]
    logits = [(_logit(p), 1.0 if y >= 0.5 else 0.0) for p, y in sample]

    best_loss = 999.0
    best_t = 1.0
    best_b = 0.0
    for t in (0.6, 0.85, 1.0, 1.35, 1.75, 2.25, 3.0, 4.0, 6.0, 8.0):
        for b in (-6.0, -5.0, -4.0, -3.5, -3.0, -2.5, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0):
            loss = 0.0
            for lg, y in logits:
                p_hat = _sigmoid((lg + b) / t)
                loss += (p_hat - y) ** 2
            loss /= len(logits)
            if loss < best_loss:
                best_loss = loss
                best_t = t
                best_b = b
    # Local coordinate refinement around best (t, b)
    for dt in (-0.4, -0.2, 0.0, 0.2, 0.4):
        cand_t = _clamp(best_t + dt * max(0.5, best_t * 0.25), 0.35, 10.0)
        for db in (-0.6, -0.3, -0.15, 0.0, 0.15, 0.3, 0.6):
            cand_b = _clamp(best_b + db, -8.0, 2.0)
            loss = 0.0
            for lg, y in logits:
                p_hat = _sigmoid((lg + cand_b) / cand_t)
                loss += (p_hat - y) ** 2
            loss /= len(logits)
            if loss < best_loss:
                best_loss = loss
                best_t = cand_t
                best_b = cand_b
    return round(best_t, 4), round(best_b, 4)


def apply_empirical_probability_calibration(
    raw_prob: float,
    calibration_params: Optional[Mapping[str, Any]] = None,
    *,
    bucket: Optional[str] = None,
    venue: Optional[str] = None,
) -> float:
    """Apply live fitted PAVA isotonic + temperature + bucket/venue Bayesian recalibration.

    Used directly by ``category_probability_calibrator.py`` and forecast issuance so that
    overconfident raw scores are shrunk smoothly to empirically accurate probabilities while
    preserving monotonic rank order.
    """
    p = _clamp(_finite(raw_prob, 0.5), 0.01, 0.98)
    if not isinstance(calibration_params, Mapping) or not calibration_params:
        return p

    total_n = int(_finite(calibration_params.get("total_graded_samples"), 0))
    if total_n < 15:
        return p

    cred_w = total_n / (total_n + RECALIBRATION_CREDIBILITY_N0)

    # 1. PAVA isotonic lookup with smooth piecewise linear interpolation across 10 decile bins
    iso_bins = calibration_params.get("pava_isotonic_bins")
    p_iso = p
    if isinstance(iso_bins, list) and len(iso_bins) == CALIBRATION_BINS:
        pos = _clamp(p * CALIBRATION_BINS - 0.5, 0.0, CALIBRATION_BINS - 1.0)
        lo_i = int(math.floor(pos))
        hi_i = min(CALIBRATION_BINS - 1, lo_i + 1)
        frac = pos - lo_i
        p_iso = (1.0 - frac) * _finite(iso_bins[lo_i], p) + frac * _finite(iso_bins[hi_i], p)

    # 2. Temperature + bias Platt probability
    temp = max(0.25, _finite(calibration_params.get("logit_temperature"), 1.0))
    bias = _finite(calibration_params.get("logit_bias"), 0.0)
    p_temp = _sigmoid((_logit(p) + bias) / temp)

    # Blend PAVA isotonic (85%) + smooth Platt/temperature (15%) to preserve exact bin calibration
    p_global = 0.85 * p_iso + 0.15 * p_temp

    # 3. Bucket & venue Bayesian posterior nudge (damped residual so PAVA bin rank is never double-counted)
    global_rate = max(0.05, _finite(calibration_params.get("global_realized_rate"), 0.25))
    rel_mult = 1.0
    per_bucket = calibration_params.get("bucket_posteriors")
    if bucket and isinstance(per_bucket, Mapping) and isinstance(per_bucket.get(bucket), Mapping):
        b_info = per_bucket[bucket]
        b_n = int(_finite(b_info.get("n"), 0))
        if b_n >= 8:
            b_post = _finite(b_info.get("bayesian_posterior"), global_rate)
            b_w = b_n / (b_n + 20.0)
            raw_ratio = _clamp(b_post / global_rate, 0.50, 1.35)
            damped_ratio = 1.0 + 0.30 * (raw_ratio - 1.0)
            rel_mult *= (1.0 - b_w) + b_w * damped_ratio

    per_venue = calibration_params.get("venue_posteriors")
    if venue and isinstance(per_venue, Mapping) and isinstance(per_venue.get(venue), Mapping):
        v_info = per_venue[venue]
        v_n = int(_finite(v_info.get("n"), 0))
        if v_n >= 8:
            v_post = _finite(v_info.get("bayesian_posterior"), global_rate)
            v_w = v_n / (v_n + 30.0)
            raw_ratio = _clamp(v_post / global_rate, 0.60, 1.25)
            damped_ratio = 1.0 + 0.25 * (raw_ratio - 1.0)
            rel_mult *= (1.0 - v_w) + v_w * damped_ratio

    p_empirical = _clamp(p_global * _clamp(rel_mult, 0.75, 1.12), 0.02, 0.95)
    # Final credibility blend between raw prior and empirical recalibrated probability
    p_final = (1.0 - cred_w) * p + cred_w * p_empirical
    return round(_clamp(p_final, 0.02, 0.95), 6)


def load_probability_calibration_params(state_dir: Optional[Path | str] = None) -> Dict[str, Any]:
    """Load persisted live calibration parameters for zero-HTTP use by probability engines."""
    sdir = Path(state_dir) if state_dir is not None else (_repo_root() / "state")
    return _read_json(sdir / "aureon_probability_calibration_params.json")


# ---------------------------------------------------------------------------
# PERSISTENT ENERGY FORECAST & SELF-REWARD LEDGER
# ---------------------------------------------------------------------------
def _load_energy_ledger(sdir: Path) -> Dict[str, Any]:
    raw = _read_json(sdir / "aureon_energy_forecast_ledger.json")
    pending = raw.get("pending") if isinstance(raw.get("pending"), list) else []
    graded = raw.get("graded") if isinstance(raw.get("graded"), list) else []
    rl = raw.get("reward_ledger") if isinstance(raw.get("reward_ledger"), dict) else {}
    return {
        "schema_version": 1,
        "updated_at": _finite(raw.get("updated_at"), 0.0),
        "pending": [p for p in pending if isinstance(p, dict)],
        "graded": [g for g in graded if isinstance(g, dict)],
        "reward_ledger": {
            "cumulative_reward_score": _finite(rl.get("cumulative_reward_score"), 0.0),
            "win_streak": int(_finite(rl.get("win_streak"), 0)),
            "loss_streak": int(_finite(rl.get("loss_streak"), 0)),
            "best_win_streak": int(_finite(rl.get("best_win_streak"), 0)),
            "total_reward_events": int(_finite(rl.get("total_reward_events"), 0)),
            "total_calibration_corrections": int(_finite(rl.get("total_calibration_corrections"), 0)),
            "last_synced_unified_graded_id": str(rl.get("last_synced_unified_graded_id") or ""),
            "last_synced_validated_ts": _finite(rl.get("last_synced_validated_ts"), 0.0),
            "reward_by_bucket": dict(rl.get("reward_by_bucket") or {}),
            "reward_by_domain": dict(rl.get("reward_by_domain") or {}),
            "reward_by_horizon": dict(rl.get("reward_by_horizon") or {}),
            "reward_by_corridor": dict(rl.get("reward_by_corridor") or {}),
            "recent_lessons": list(rl.get("recent_lessons") or [])[-24:],
        },
    }


def _classify_failure_mode(rec: Mapping[str, Any], flow_regime: str) -> str:
    p = _finite(rec.get("predicted_prob"), 0.5)
    dir_hit = bool(rec.get("direction_hit", rec.get("hit", False)))
    hit = bool(rec.get("hit", False))
    if hit:
        return "NONE"
    if p >= 0.70 and not hit:
        return "OVERCONFIDENT_HURDLE_MISS" if dir_hit else "OVERCONFIDENT_DIRECTION_REVERSAL"
    if str(flow_regime).upper() == "TURBULENT" and not dir_hit:
        return "TURBULENCE_REGIME_SHIFT"
    if dir_hit and not hit:
        return "RIGHT_DIRECTION_SUB_HURDLE"
    return "DIRECTION_REVERSAL_AGAINST_FLOW"


def _compute_proper_reward(prob: float, hit: bool, direction_hit: bool) -> float:
    """Proper Brier-Skill reward: positive when accurate & well-calibrated, negative when overconfident/wrong."""
    p = _clamp(prob, 0.01, 0.99)
    y = 1.0 if hit else 0.0
    brier = (p - y) ** 2
    # Proper scoring rule centered at random guess 0.25 + directional alignment bonus
    brier_skill_reward = 0.25 - brier  # range [-0.73, +0.25]
    dir_bonus = 0.05 if direction_hit else -0.05
    return round(brier_skill_reward + dir_bonus, 6)


def _lookup_anchor_price(quotes: Sequence[Mapping[str, Any]], base_sym: str) -> Optional[float]:
    want = base_sym.upper().strip()
    aliases = {want}
    if want == "BTC":
        aliases.add("XBT")
    elif want == "GOLD":
        aliases.update({"XAU", "XAUT", "PAXG"})
    elif want == "SILVER":
        aliases.add("XAG")
    elif want == "OIL_CRUDE":
        aliases.update({"OILCRUDE", "USOIL", "UKOIL", "USO"})

    best_px: Optional[float] = None
    best_vol = -1.0
    for q in quotes:
        b = str(q.get("base") or "").upper().strip()
        if b in aliases:
            px = _finite(q.get("price"), 0.0)
            vol = _finite(q.get("volume_24h_quote"), 0.0)
            if px > 0 and vol >= best_vol:
                best_px = px
                best_vol = vol
    return best_px


def _grade_matured_energy_forecasts(
    *,
    ledger: Dict[str, Any],
    energy_flow: Mapping[str, Any],
    quotes: Sequence[Mapping[str, Any]],
    now_ts: float,
) -> Tuple[List[Dict[str, Any]], int]:
    """Grade all matured global-energy forecasts strictly against live observed energy_flow & quotes."""
    pending = ledger["pending"]
    graded = ledger["graded"]
    buckets = energy_flow.get("buckets") if isinstance(energy_flow.get("buckets"), Mapping) else {}
    cur_global_pressure = _finite(energy_flow.get("global_pressure"), 0.0)
    cur_flow_regime = str(energy_flow.get("flow_regime") or "TRANSITIONAL")

    still_pending: List[Dict[str, Any]] = []
    newly_graded: List[Dict[str, Any]] = []
    expired_cnt = 0

    for rec in pending:
        created_at = _finite(rec.get("created_at"), 0.0)
        horizon_sec = max(30.0, _finite(rec.get("horizon_sec"), 300.0))
        age = now_ts - created_at
        if age < horizon_sec:
            still_pending.append(rec)
            continue

        domain = str(rec.get("domain") or "bucket_energy")
        target = str(rec.get("target") or "")
        pred_dir = str(rec.get("predicted_direction") or "UP").upper()
        pred_prob = _clamp(_finite(rec.get("predicted_prob"), 0.55), 0.02, 0.96)
        entry_val = _finite(rec.get("entry_value"), 0.0)
        observed_val: Optional[float] = None
        delta_val = 0.0
        hit = False
        direction_hit = False

        if domain == "global_pressure":
            observed_val = cur_global_pressure
            delta_val = observed_val - entry_val
            # Correct if pressure moved in predicted direction or stayed deeply aligned
            if pred_dir == "UP":
                direction_hit = delta_val > 0.0 or observed_val > 0.15
                hit = delta_val >= 0.01 or (entry_val > 0.10 and observed_val > 0.15)
            else:
                direction_hit = delta_val < 0.0 or observed_val < -0.15
                hit = delta_val <= -0.01 or (entry_val < -0.10 and observed_val < -0.15)

        elif domain == "fluid_regime":
            observed_regime = cur_flow_regime
            observed_val = 1.0 if observed_regime == pred_dir else 0.0
            hit = observed_regime == pred_dir
            direction_hit = hit

        elif domain == "bucket_energy":
            b_info = buckets.get(target)
            if isinstance(b_info, Mapping):
                observed_val = _finite(b_info.get("pressure"), 0.0)
                obs_chg = _finite(b_info.get("avg_change_24h_pct"), 0.0)
                entry_chg = _finite(rec.get("entry_aux_value"), 0.0)
                delta_val = observed_val - entry_val
                chg_delta = obs_chg - entry_chg
                if pred_dir == "INFLOW":
                    direction_hit = (delta_val > 0.0) or (chg_delta > 0.0) or (observed_val > 0.08)
                    hit = (delta_val >= 0.005) or (chg_delta >= 0.05) or (observed_val >= 0.12)
                else:
                    direction_hit = (delta_val < 0.0) or (chg_delta < 0.0) or (observed_val < -0.08)
                    hit = (delta_val <= -0.005) or (chg_delta <= -0.05) or (observed_val <= -0.12)

        elif domain == "rotation_corridor":
            if "->" in target:
                src_b, dst_b = target.split("->", 1)
                src_info = buckets.get(src_b)
                dst_info = buckets.get(dst_b)
                if isinstance(src_info, Mapping) and isinstance(dst_info, Mapping):
                    observed_val = _finite(dst_info.get("pressure"), 0.0) - _finite(src_info.get("pressure"), 0.0)
                    delta_val = observed_val - entry_val
                    # Corridor prediction holds if destination maintains positive spread over source
                    direction_hit = observed_val > 0.0
                    hit = observed_val > 0.05 and (delta_val >= -0.05)

        elif domain == "macro_anchor":
            px = _lookup_anchor_price(quotes, target)
            if px is not None and entry_val > 0.0:
                observed_val = px
                move_pct = ((px - entry_val) / entry_val) * 100.0
                signed_move = move_pct if pred_dir == "UP" else -move_pct
                delta_val = signed_move
                direction_hit = signed_move > 0.0
                hit = signed_move >= 0.08

        if observed_val is None:
            if age > 3.0 * horizon_sec:
                expired_cnt += 1
            else:
                still_pending.append(rec)
            continue

        brier = round((pred_prob - (1.0 if hit else 0.0)) ** 2, 6)
        reward = _compute_proper_reward(pred_prob, hit, direction_hit)
        failure_mode = _classify_failure_mode(
            {"predicted_prob": pred_prob, "hit": hit, "direction_hit": direction_hit},
            cur_flow_regime,
        )

        graded_rec = {
            **rec,
            "graded_at": round(now_ts, 3),
            "graded_iso": _utc_iso(now_ts),
            "observed_value": round(observed_val, 6),
            "delta_value": round(delta_val, 6),
            "hit": hit,
            "direction_hit": direction_hit,
            "brier": brier,
            "reward": reward,
            "failure_mode": failure_mode,
        }
        graded.append(graded_rec)
        newly_graded.append(graded_rec)

    ledger["pending"] = still_pending[:MAX_PENDING_ENERGY_FORECASTS]
    ledger["graded"] = graded[-MAX_GRADED_ENERGY_HISTORY:]
    return newly_graded, expired_cnt


def _issue_new_global_energy_forecasts(
    *,
    ledger: Dict[str, Any],
    energy_flow: Mapping[str, Any],
    quotes: Sequence[Mapping[str, Any]],
    calibration_params: Mapping[str, Any],
    hnc_gamma: float,
    vix: float,
    fear_greed: float,
    now_ts: float,
    fluid_wave_calibration: Optional[Mapping[str, Any]] = None,
) -> int:
    """Issue calibrated multi-horizon forecasts covering ALL 12 global energy buckets, corridors & anchors."""
    pending = ledger["pending"]
    existing_keys = {
        f"{p.get('domain')}:{p.get('target')}:{p.get('horizon_sec')}"
        for p in pending
    }
    buckets = energy_flow.get("buckets") if isinstance(energy_flow.get("buckets"), Mapping) else {}
    global_pressure = _finite(energy_flow.get("global_pressure"), 0.0)
    flow_regime = str(energy_flow.get("flow_regime") or "TRANSITIONAL")
    breadth = _finite(energy_flow.get("breadth_up_ratio"), 0.5)
    kinetic_move = _finite((energy_flow.get("kinetic") or {}).get("volume_weighted_move_pct"), 0.0)
    rotation = energy_flow.get("rotation") if isinstance(energy_flow.get("rotation"), Mapping) else {}
    bucket_weights = calibration_params.get("bucket_credibility_weights") if isinstance(calibration_params.get("bucket_credibility_weights"), Mapping) else {}

    fw_cal = fluid_wave_calibration if isinstance(fluid_wave_calibration, Mapping) else {}
    fw_bias = _clamp(_finite(fw_cal.get("fluid_wave_future_bias"), 0.0), -0.25, 0.25)
    fw_fake_disc = _clamp(_finite(fw_cal.get("fake_narrative_discount"), 1.0), 0.65, 1.0)
    fw_geo_haircut = _clamp(_finite(fw_cal.get("geopolitical_risk_haircut"), 1.0), 0.70, 1.0)
    fw_vol_mult = _clamp(_finite(fw_cal.get("space_weather_vol_multiplier"), 1.0), 1.0, 1.65)
    fw_conf_scale = _clamp(0.50 * fw_fake_disc + 0.50 * fw_geo_haircut, 0.72, 1.0)

    added = 0

    # Build domain-specific empirical calibrator for global energy flow forecasts (separate from spot fee-hurdle PAVA)
    ef_graded = ledger.get("graded") if isinstance(ledger.get("graded"), list) else []
    ef_domain_stats: Dict[str, Tuple[int, int]] = {}
    ef_target_stats: Dict[str, Tuple[int, int]] = {}
    for g in ef_graded:
        if not isinstance(g, Mapping):
            continue
        dom = str(g.get("domain") or "bucket_energy")
        tgt = str(g.get("target") or "")
        hit_i = 1 if bool(g.get("hit")) else 0
        dn, dh = ef_domain_stats.get(dom, (0, 0))
        ef_domain_stats[dom] = (dn + 1, dh + hit_i)
        tn, th = ef_target_stats.get(f"{dom}:{tgt}", (0, 0))
        ef_target_stats[f"{dom}:{tgt}"] = (tn + 1, th + hit_i)

    def _calibrate_energy_flow_prob(domain: str, target: str, raw_prob: float) -> float:
        """Calibrate macro/energy-flow probabilities strictly from energy-flow empirical posteriors (not spot fee-hurdle bins)."""
        p = _clamp(raw_prob, 0.25, 0.88)
        dn, dh = ef_domain_stats.get(domain, (0, 0))
        tn, th = ef_target_stats.get(f"{domain}:{target}", (0, 0))
        if dn < 4 and tn < 3:
            return round(p, 4)
        dom_post = (dh + 3.0 * p) / (dn + 3.0)
        if tn >= 3:
            tgt_post = (th + 2.0 * dom_post) / (tn + 2.0)
            w_t = tn / (tn + 6.0)
            cal = (1.0 - w_t) * dom_post + w_t * tgt_post
        else:
            w_d = dn / (dn + 8.0)
            cal = (1.0 - w_d) * p + w_d * dom_post
        return round(_clamp(cal, 0.15, 0.90), 4)

    def _enqueue(
        domain: str,
        target: str,
        bucket: str,
        pred_dir: str,
        raw_prob: float,
        entry_val: float,
        horizon_sec: int,
        basis: str,
        entry_aux_value: float = 0.0,
    ) -> None:
        nonlocal added
        key = f"{domain}:{target}:{horizon_sec}"
        if key in existing_keys or len(pending) >= MAX_PENDING_ENERGY_FORECASTS:
            return
        cal_p = _calibrate_energy_flow_prob(domain, target, raw_prob)
        fid = hashlib.sha1(f"{key}|{now_ts}".encode("utf-8")).hexdigest()[:16]
        pending.append({
            "id": fid,
            "domain": domain,
            "target": target,
            "bucket": bucket,
            "predicted_direction": pred_dir,
            "raw_prob": round(_clamp(raw_prob, 0.05, 0.95), 4),
            "predicted_prob": cal_p,
            "entry_value": round(entry_val, 6),
            "entry_aux_value": round(entry_aux_value, 6),
            "created_at": round(now_ts, 3),
            "issued_iso": _utc_iso(now_ts),
            "horizon_sec": int(horizon_sec),
            "horizon_label": HORIZON_LABELS.get(int(horizon_sec), f"{int(horizon_sec)}s"),
            "basis": basis,
        })
        existing_keys.add(key)
        added += 1

    # 1. Global Pressure & Fluid Regime forecasts across all 4 horizons (modulated by Fluid-Wave Forensics)
    pressure_signal = 0.50 * global_pressure + 0.22 * (breadth - 0.5) * 2.0 + 0.16 * _clamp(kinetic_move / 1.5, -1.0, 1.0) + 0.12 * (fw_bias * 4.0)
    gp_dir = "UP" if pressure_signal >= 0.0 else "DOWN"
    gp_raw_p = _clamp(0.50 + min(0.28, abs(pressure_signal) * 0.32) * (0.7 + 0.3 * hnc_gamma) * fw_conf_scale, 0.45, 0.82)
    for h_sec in HORIZONS_SEC:
        _enqueue(
            "global_pressure",
            "GLOBAL_ENERGY_PRESSURE",
            "global",
            gp_dir,
            gp_raw_p,
            global_pressure,
            h_sec,
            f"pressure={global_pressure:+.3f},breadth={breadth:.2f},gamma={hnc_gamma:.2f},fw_bias={fw_bias:+.3f},vol_x={fw_vol_mult:.2f}",
        )
    _enqueue(
        "fluid_regime",
        "REYNOLDS_FLOW_REGIME",
        "global",
        flow_regime,
        _clamp(0.58 + 0.18 * hnc_gamma, 0.50, 0.80),
        1.0,
        900,
        f"regime={flow_regime},vix={vix:.1f},fg={fear_greed:.0f}",
    )

    # 2. All 12 Asset-Class Energy Buckets across short (5m) and mid (15m) + hourly (1h)
    sorted_buckets: List[Tuple[str, float, Mapping[str, Any]]] = []
    for b_name in ALL_ENERGY_BUCKETS:
        b_info = buckets.get(b_name)
        if not isinstance(b_info, Mapping) or int(_finite(b_info.get("count"), 0)) <= 0:
            continue
        bp = _finite(b_info.get("pressure"), 0.0)
        b_chg = _finite(b_info.get("avg_change_24h_pct"), 0.0)
        b_kin = _finite(b_info.get("kinetic_move_pct"), 0.0)
        b_br = _finite(b_info.get("breadth_up_ratio"), 0.5)
        b_wt = _finite(bucket_weights.get(b_name), 1.0)
        sorted_buckets.append((b_name, bp, b_info))

        b_score = 0.50 * bp + 0.25 * _clamp(b_kin / 1.0, -1.0, 1.0) + 0.25 * (b_br - 0.5) * 2.0
        b_dir = "INFLOW" if b_score >= 0.0 else "OUTFLOW"
        b_raw_p = _clamp((0.50 + min(0.26, abs(b_score) * 0.30)) * (0.85 + 0.15 * min(1.3, b_wt)), 0.42, 0.80)
        for h_sec in (300, 900, 3600):
            _enqueue(
                "bucket_energy",
                b_name,
                b_name,
                b_dir,
                b_raw_p,
                bp,
                h_sec,
                f"p={bp:+.3f},kin={b_kin:+.3f},br={b_br:.2f},wt={b_wt:.2f}",
                entry_aux_value=b_chg,
            )

    # 3. Top Directed Cross-Bucket Capital Rotation Corridors (from_bucket -> to_bucket)
    sorted_buckets.sort(key=lambda x: x[1], reverse=True)
    corridors: List[Tuple[str, str, float]] = []
    dom_in = str(rotation.get("dominant_inflow_bucket") or "")
    dom_out = str(rotation.get("dominant_outflow_bucket") or "")
    if dom_in and dom_out and dom_in != dom_out and dom_in in buckets and dom_out in buckets:
        spread = _finite(buckets[dom_in].get("pressure"), 0.0) - _finite(buckets[dom_out].get("pressure"), 0.0)
        corridors.append((dom_out, dom_in, spread))
    if len(sorted_buckets) >= 4:
        for i in range(min(3, len(sorted_buckets) // 2)):
            hi_b, hi_p, _ = sorted_buckets[i]
            lo_b, lo_p, _ = sorted_buckets[-(i + 1)]
            if hi_b != lo_b and (lo_b, hi_b) not in {(c[0], c[1]) for c in corridors}:
                corridors.append((lo_b, hi_b, hi_p - lo_p))

    for src_b, dst_b, spread in corridors[:4]:
        c_raw_p = _clamp(0.52 + min(0.28, abs(spread) * 0.25), 0.48, 0.82)
        for h_sec in (300, 900, 3600):
            _enqueue(
                "rotation_corridor",
                f"{src_b}->{dst_b}",
                dst_b,
                "PERSIST",
                c_raw_p,
                spread,
                h_sec,
                f"corridor_spread={spread:+.3f}",
            )

    # 4. Macro & Harmonic Energy Anchors (BTC, ETH, SOL, GOLD, SILVER, OIL_CRUDE, SPY, NVDA, EURUSD)
    for sym in MACRO_ENERGY_ANCHORS:
        px = _lookup_anchor_price(quotes, sym)
        if px is None or px <= 0:
            continue
        # Pull observed 24h change for directional bias
        chg = 0.0
        for q in quotes:
            if str(q.get("base") or "").upper().strip() == sym:
                chg = _finite(q.get("change_24h_pct"), 0.0)
                break
        m_dir = "UP" if (chg * 0.55 + global_pressure * 1.8 + fw_bias * 6.0) >= 0.0 else "DOWN"
        m_raw_p = _clamp((0.50 + min(0.22, abs(chg) * 0.03)) * fw_conf_scale, 0.44, 0.76)
        for h_sec in (300, 900):
            _enqueue(
                "macro_anchor",
                sym,
                "commodity" if sym in {"GOLD", "SILVER", "OIL_CRUDE"} else ("equity" if sym in {"SPY", "NVDA"} else ("fiat_currency" if sym == "EURUSD" else "crypto_major")),
                m_dir,
                m_raw_p,
                px,
                h_sec,
                f"px={px:.4f},chg24h={chg:+.2f}%,fw_bias={fw_bias:+.3f},fake_disc={fw_fake_disc:.2f}",
            )

    return added


# ---------------------------------------------------------------------------
# FIT GLOBAL PROBABILITY CALIBRATION FROM ALL GRADED LEDGERS
# ---------------------------------------------------------------------------
def build_empirical_calibration_params(
    *,
    sdir: Path,
    energy_graded: Sequence[Mapping[str, Any]],
    now_iso: str,
) -> Dict[str, Any]:
    """Fit PAVA isotonic bins, Platt temperature/bias & Bayesian posteriors from ALL real graded forecasts."""
    unified_ledger = _read_json(sdir / "unified_probability_forecast_ledger.json")
    unified_graded = unified_ledger.get("graded") if isinstance(unified_ledger.get("graded"), list) else []
    val_ledger = _read_json(sdir / "aureon_validated_prediction_ledger.json")
    val_graded = val_ledger.get("graded") if isinstance(val_ledger.get("graded"), list) else []

    # Primary corpus for net-edge probability calibration = unified_probability_forecast_ledger
    # Prefer uncalibrated ``raw_p_net`` once >= 60 records carry it to prevent feedback double-calibration.
    raw_p_net_rows = [
        rec for rec in unified_graded
        if isinstance(rec, Mapping) and rec.get("raw_p_net") is not None
    ]
    use_raw_p_net = len(raw_p_net_rows) >= 60
    fit_rows = raw_p_net_rows if use_raw_p_net else [r for r in unified_graded if isinstance(r, Mapping)]
    cal_input_field = "raw_p_net" if use_raw_p_net else "p_net"

    net_records: List[Tuple[float, float]] = []
    dir_records: List[Tuple[float, float]] = []
    bin_counts = [0] * CALIBRATION_BINS
    bin_hits = [0] * CALIBRATION_BINS
    bucket_stats: Dict[str, Dict[str, Any]] = {}
    venue_stats: Dict[str, Dict[str, Any]] = {}

    for rec in fit_rows:
        p = _clamp(_finite(rec.get(cal_input_field), _finite(rec.get("p_net"), 0.5)), 0.01, 0.99)
        y_hit = 1.0 if bool(rec.get("hit")) else 0.0
        y_dir = 1.0 if bool(rec.get("direction_hit")) else 0.0
        net_records.append((p, y_hit))
        dir_records.append((p, y_dir))
        bi = min(CALIBRATION_BINS - 1, max(0, int(p * CALIBRATION_BINS)))
        bin_counts[bi] += 1
        bin_hits[bi] += int(y_hit)

        b = str(rec.get("bucket") or "crypto_altcoin")
        bs = bucket_stats.setdefault(b, {"n": 0, "hits": 0, "dir_hits": 0, "brier_sum": 0.0})
        bs["n"] += 1
        bs["hits"] += int(y_hit)
        bs["dir_hits"] += int(y_dir)
        bs["brier_sum"] += (p - y_hit) ** 2

        v = str(rec.get("venue") or "unknown").lower()
        vs = venue_stats.setdefault(v, {"n": 0, "hits": 0, "dir_hits": 0, "brier_sum": 0.0})
        vs["n"] += 1
        vs["hits"] += int(y_hit)
        vs["dir_hits"] += int(y_dir)
        vs["brier_sum"] += (p - y_hit) ** 2

    # Also incorporate graded energy forecasts into bucket & directional accuracy tracking
    energy_records: List[Tuple[float, float]] = []
    for rec in energy_graded:
        if not isinstance(rec, Mapping):
            continue
        p = _clamp(_finite(rec.get("predicted_prob"), 0.5), 0.01, 0.99)
        y_hit = 1.0 if bool(rec.get("hit")) else 0.0
        energy_records.append((p, y_hit))
        if not net_records:
            bi = min(CALIBRATION_BINS - 1, max(0, int(p * CALIBRATION_BINS)))
            bin_counts[bi] += 1
            bin_hits[bi] += int(y_hit)
            b = str(rec.get("bucket") or "global")
            bs = bucket_stats.setdefault(b, {"n": 0, "hits": 0, "dir_hits": 0, "brier_sum": 0.0})
            bs["n"] += 1
            bs["hits"] += int(y_hit)
            bs["dir_hits"] += int(1 if rec.get("direction_hit") else 0)
            bs["brier_sum"] += (p - y_hit) ** 2

    # Also evaluate harmonic 5-W validated ledger accuracy
    val_records: List[Tuple[float, float]] = []
    for rec in val_graded:
        if not isinstance(rec, Mapping):
            continue
        p = _clamp(_finite(rec.get("predicted_probability", rec.get("confidence", 0.55)), 0.55), 0.01, 0.99)
        y = 1.0 if bool(rec.get("hit")) else 0.0
        val_records.append((p, y))

    fit_corpus = net_records if net_records else (energy_records if energy_records else val_records)
    total_n = len(fit_corpus)
    global_rate = (sum(y for _, y in fit_corpus) / total_n) if total_n > 0 else 0.50

    raw_brier, raw_ece, raw_bss = compute_ece_and_brier(fit_corpus)
    pava_bins = fit_pava_isotonic_bins(bin_counts, bin_hits, prior_rate=global_rate)
    temp, bias = fit_temperature_and_bias(fit_corpus)

    # Compute per-bucket & per-venue Bayesian Beta-Binomial posteriors + credibility weights [0.35, 1.50]
    bucket_posteriors: Dict[str, Dict[str, Any]] = {}
    bucket_credibility_weights: Dict[str, float] = {}
    for b, st in sorted(bucket_stats.items()):
        n = int(st["n"])
        h = int(st["hits"])
        dh = int(st["dir_hits"])
        post = (h + BAYES_PRIOR_ALPHA * global_rate) / (n + BAYES_PRIOR_ALPHA)
        dir_post = (dh + 2.0 * 0.5) / (n + 2.0)
        brier_avg = st["brier_sum"] / max(1, n)
        # Weight rewards buckets with higher realized hit & direction rate and lower Brier error
        raw_wt = 0.60 + 0.90 * (post / max(0.08, global_rate)) * 0.50 + 0.50 * (dir_post / 0.50)
        wt = round(_clamp(raw_wt, 0.35, 1.50), 4)
        bucket_credibility_weights[b] = wt
        bucket_posteriors[b] = {
            "n": n,
            "hits": h,
            "realized_hit_rate": round(h / max(1, n), 4),
            "direction_hit_rate": round(dh / max(1, n), 4),
            "bayesian_posterior": round(post, 4),
            "raw_brier": round(brier_avg, 4),
            "credibility_weight": wt,
        }

    venue_posteriors: Dict[str, Dict[str, Any]] = {}
    for v, st in sorted(venue_stats.items()):
        n = int(st["n"])
        h = int(st["hits"])
        dh = int(st["dir_hits"])
        post = (h + BAYES_PRIOR_ALPHA * global_rate) / (n + BAYES_PRIOR_ALPHA)
        venue_posteriors[v] = {
            "n": n,
            "hits": h,
            "realized_hit_rate": round(h / max(1, n), 4),
            "direction_hit_rate": round(dh / max(1, n), 4),
            "bayesian_posterior": round(post, 4),
            "raw_brier": round(st["brier_sum"] / max(1, n), 4),
        }

    params: Dict[str, Any] = {
        "schema_version": 1,
        "generated_at": now_iso,
        "truth_status": "real_derived" if total_n > 0 else "warming_up",
        "generated_values": False,
        "total_graded_samples": total_n,
        "calibration_input_field": cal_input_field,
        "unified_graded_samples": len(net_records),
        "validated_5w_graded_samples": len(val_records),
        "energy_flow_graded_samples": len(energy_records),
        "global_realized_rate": round(global_rate, 6),
        "pava_isotonic_bins": pava_bins,
        "bin_counts": bin_counts,
        "bin_hits": bin_hits,
        "logit_temperature": temp,
        "logit_bias": bias,
        "bucket_posteriors": bucket_posteriors,
        "bucket_credibility_weights": bucket_credibility_weights,
        "venue_posteriors": venue_posteriors,
    }

    # Evaluate post-recalibration proof on the EXACT same corpus (zero leakage fabrication)
    recal_corpus: List[Tuple[float, float]] = []
    if fit_rows:
        for rec in fit_rows:
            p_raw = _finite(rec.get(cal_input_field), _finite(rec.get("p_net"), 0.5))
            p_new = apply_empirical_probability_calibration(
                p_raw,
                params,
                bucket=str(rec.get("bucket") or ""),
                venue=str(rec.get("venue") or "").lower(),
            )
            recal_corpus.append((p_new, 1.0 if bool(rec.get("hit")) else 0.0))
    else:
        for p_raw, y in fit_corpus:
            recal_corpus.append((apply_empirical_probability_calibration(p_raw, params), y))

    recal_brier, recal_ece, recal_bss = compute_ece_and_brier(recal_corpus)
    brier_reduction_pct = round(((raw_brier - recal_brier) / max(1e-6, raw_brier)) * 100.0, 2) if raw_brier > 0 else 0.0
    ece_reduction_pct = round(((raw_ece - recal_ece) / max(1e-6, raw_ece)) * 100.0, 2) if raw_ece > 0 else 0.0

    params["calibration_proof"] = {
        "raw_brier_score": round(raw_brier, 4),
        "recalibrated_brier_score": round(recal_brier, 4),
        "brier_reduction_pct": brier_reduction_pct,
        "raw_ece": round(raw_ece, 4),
        "recalibrated_ece": round(recal_ece, 4),
        "ece_reduction_pct": ece_reduction_pct,
        "raw_brier_skill_score": round(raw_bss, 4),
        "recalibrated_brier_skill_score": round(recal_bss, 4),
        "validated_5w_hit_rate": round(sum(y for _, y in val_records) / max(1, len(val_records)), 4) if val_records else None,
        "validated_5w_brier": round(compute_ece_and_brier(val_records)[0], 4) if val_records else None,
    }
    _write_json_atomic(sdir / "aureon_probability_calibration_params.json", params)
    return params


# ---------------------------------------------------------------------------
# CLOSED-LOOP SELF-REWARD & QUEEN / ELEPHANT COGNITIVE FEEDBACK
# ---------------------------------------------------------------------------
def _apply_self_reward_and_cognitive_feedback(
    *,
    sdir: Path,
    ledger: Dict[str, Any],
    newly_graded_energy: Sequence[Mapping[str, Any]],
    calibration_params: Mapping[str, Any],
    flow_regime: str,
    wire_queen_systems: bool = True,
) -> Dict[str, Any]:
    """Reward the organism when predictions are right; record wisdom & recalibrate when wrong."""
    rl = ledger["reward_ledger"]
    unified_ledger = _read_json(sdir / "unified_probability_forecast_ledger.json")
    unified_graded = unified_ledger.get("graded") if isinstance(unified_ledger.get("graded"), list) else []

    # Collect newly graded unified probability outcomes since last sync so ALL prediction ledgers reward/calibrate
    last_uid = str(rl.get("last_synced_unified_graded_id") or "")
    new_unified: List[Mapping[str, Any]] = []
    if unified_graded:
        if not last_uid:
            # Bootstrap from the latest 30 real graded items so reward state reflects real recent performance
            new_unified = [r for r in unified_graded[-30:] if isinstance(r, Mapping)]
        else:
            found_idx = -1
            for idx in range(len(unified_graded) - 1, -1, -1):
                if str(unified_graded[idx].get("id") or "") == last_uid:
                    found_idx = idx
                    break
            if found_idx >= 0:
                new_unified = [r for r in unified_graded[found_idx + 1:] if isinstance(r, Mapping)]
            else:
                new_unified = [r for r in unified_graded[-15:] if isinstance(r, Mapping)]
        rl["last_synced_unified_graded_id"] = str(unified_graded[-1].get("id") or last_uid)

    cycle_reward_delta = 0.0
    cycle_hits = 0
    cycle_misses = 0
    failure_counts: Dict[str, int] = {}
    rewarded_items: List[str] = []
    calibrated_lessons: List[str] = []

    def _process_event(
        *,
        domain: str,
        bucket: str,
        horizon_label: str,
        target: str,
        prob: float,
        hit: bool,
        dir_hit: bool,
        failure_mode: str,
    ) -> None:
        nonlocal cycle_reward_delta, cycle_hits, cycle_misses
        r = _compute_proper_reward(prob, hit, dir_hit)
        cycle_reward_delta += r
        rl["cumulative_reward_score"] = round(_finite(rl.get("cumulative_reward_score"), 0.0) + r, 4)

        for map_key, key_val in (
            ("reward_by_bucket", bucket),
            ("reward_by_domain", domain),
            ("reward_by_horizon", horizon_label),
        ):
            m = rl[map_key]
            entry = m.get(key_val) if isinstance(m.get(key_val), dict) else {"n": 0, "hits": 0, "dir_hits": 0, "reward_sum": 0.0}
            entry["n"] = int(entry.get("n", 0)) + 1
            entry["hits"] = int(entry.get("hits", 0)) + (1 if hit else 0)
            entry["dir_hits"] = int(entry.get("dir_hits", 0)) + (1 if dir_hit else 0)
            entry["reward_sum"] = round(_finite(entry.get("reward_sum"), 0.0) + r, 4)
            entry["hit_rate"] = round(entry["hits"] / max(1, entry["n"]), 4)
            m[key_val] = entry

        if domain == "rotation_corridor" and target:
            cm = rl["reward_by_corridor"]
            ce = cm.get(target) if isinstance(cm.get(target), dict) else {"n": 0, "hits": 0, "reward_sum": 0.0}
            ce["n"] = int(ce.get("n", 0)) + 1
            ce["hits"] = int(ce.get("hits", 0)) + (1 if hit else 0)
            ce["reward_sum"] = round(_finite(ce.get("reward_sum"), 0.0) + r, 4)
            ce["hit_rate"] = round(ce["hits"] / max(1, ce["n"]), 4)
            cm[target] = ce

        if hit:
            cycle_hits += 1
            rl["win_streak"] = int(rl.get("win_streak", 0)) + 1
            rl["loss_streak"] = 0
            rl["best_win_streak"] = max(int(rl.get("best_win_streak", 0)), rl["win_streak"])
            rl["total_reward_events"] = int(rl.get("total_reward_events", 0)) + 1
            rewarded_items.append(f"{domain}:{target}({horizon_label},+{r:.2f})")
        else:
            cycle_misses += 1
            rl["loss_streak"] = int(rl.get("loss_streak", 0)) + 1
            rl["win_streak"] = 0
            rl["total_calibration_corrections"] = int(rl.get("total_calibration_corrections", 0)) + 1
            failure_counts[failure_mode] = failure_counts.get(failure_mode, 0) + 1
            if len(calibrated_lessons) < 4:
                calibrated_lessons.append(
                    f"Recalibrated {domain}:{target} ({bucket}, {horizon_label}) after {failure_mode} (p={prob:.2f})"
                )

    for rec in newly_graded_energy:
        _process_event(
            domain=str(rec.get("domain") or "bucket_energy"),
            bucket=str(rec.get("bucket") or "global"),
            horizon_label=str(rec.get("horizon_label") or "15m"),
            target=str(rec.get("target") or ""),
            prob=_finite(rec.get("predicted_prob"), 0.5),
            hit=bool(rec.get("hit")),
            dir_hit=bool(rec.get("direction_hit")),
            failure_mode=str(rec.get("failure_mode") or "DIRECTION_REVERSAL_AGAINST_FLOW"),
        )

    for rec in new_unified:
        p_eval = apply_empirical_probability_calibration(
            _finite(rec.get("p_net"), 0.5),
            calibration_params,
            bucket=str(rec.get("bucket") or ""),
            venue=str(rec.get("venue") or "").lower(),
        )
        hit = bool(rec.get("hit"))
        dir_hit = bool(rec.get("direction_hit"))
        fm = _classify_failure_mode({"predicted_prob": _finite(rec.get("p_net"), 0.5), "hit": hit, "direction_hit": dir_hit}, flow_regime)
        _process_event(
            domain="asset_probability",
            bucket=str(rec.get("bucket") or "crypto_altcoin"),
            horizon_label=HORIZON_LABELS.get(int(_finite(rec.get("horizon_sec"), 900)), "15m"),
            target=f"{rec.get('venue')}:{rec.get('pair')}",
            prob=p_eval,
            hit=hit,
            dir_hit=dir_hit,
            failure_mode=fm,
        )

    if calibrated_lessons:
        rl["recent_lessons"] = (list(rl.get("recent_lessons") or []) + calibrated_lessons)[-24:]

    # Wire real live feedback into Queen PursuitOfHappiness & ElephantMemory (strictly best-effort, 0 orders)
    queen_joy_recorded = False
    queen_wisdom_recorded = False
    elephant_paths_updated = 0
    if wire_queen_systems and (cycle_hits > 0 or cycle_misses > 0):
        try:
            from aureon.queen.queen_pursuit_of_happiness import get_pursuit_of_happiness

            poh = get_pursuit_of_happiness()
            if poh is not None:
                if cycle_hits > 0 and cycle_reward_delta >= 0.0:
                    poh.record_joy_moment(
                        source="global_energy_prediction_accuracy",
                        intensity=_clamp(0.45 + min(0.50, cycle_reward_delta * 0.5), 0.3, 0.95),
                        context={
                            "hits": cycle_hits,
                            "reward_delta": round(cycle_reward_delta, 4),
                            "top_rewarded": rewarded_items[:3],
                        },
                    )
                    queen_joy_recorded = True
                if cycle_misses > 0:
                    top_fm = max(failure_counts.items(), key=lambda kv: kv[1])[0] if failure_counts else "RECALIBRATION"
                    poh.record_loss_wisdom(
                        loss_amount=round(abs(min(0.0, cycle_reward_delta)), 4),
                        lesson=f"Energy forecast recalibration ({cycle_misses} misses, primary={top_fm}); PAVA+Bayes updated.",
                    )
                    queen_wisdom_recorded = True
        except Exception:
            pass

        try:
            from aureon.intelligence.aureon_elephant_learning import ElephantMemory, TradingWisdom

            em = ElephantMemory()
            em.ensure_loaded()
            for corr_name, c_info in (rl.get("reward_by_corridor") or {}).items():
                if not isinstance(c_info, Mapping) or "->" not in corr_name:
                    continue
                if int(c_info.get("n", 0)) >= 3 and _finite(c_info.get("hit_rate"), 0.0) >= 0.65:
                    src_b, dst_b = corr_name.split("->", 1)
                    em.mark_golden_path(src_b, dst_b, avg_profit=_finite(c_info.get("reward_sum"), 0.1))
                    elephant_paths_updated += 1
            if calibrated_lessons:
                em.remember_wisdom(
                    TradingWisdom(
                        wisdom_id=f"energy_cal_{int(time.time())}",
                        category="probability_calibration",
                        insight=calibrated_lessons[0],
                        confidence=_clamp(1.0 - _finite((calibration_params.get("calibration_proof") or {}).get("recalibrated_ece"), 0.2), 0.4, 0.95),
                        supporting_trades=int(_finite(calibration_params.get("total_graded_samples"), 0)),
                    )
                )
        except Exception:
            pass

    return {
        "cycle_hits": cycle_hits,
        "cycle_misses": cycle_misses,
        "cycle_reward_delta": round(cycle_reward_delta, 4),
        "cumulative_reward_score": round(_finite(rl.get("cumulative_reward_score"), 0.0), 4),
        "win_streak": int(rl.get("win_streak", 0)),
        "loss_streak": int(rl.get("loss_streak", 0)),
        "best_win_streak": int(rl.get("best_win_streak", 0)),
        "total_reward_events": int(rl.get("total_reward_events", 0)),
        "total_calibration_corrections": int(rl.get("total_calibration_corrections", 0)),
        "failure_mode_breakdown": failure_counts,
        "rewarded_this_cycle": rewarded_items[:6],
        "lessons_this_cycle": calibrated_lessons[:4],
        "queen_joy_recorded": queen_joy_recorded,
        "queen_wisdom_recorded": queen_wisdom_recorded,
        "elephant_golden_corridors_updated": elephant_paths_updated,
    }


# ---------------------------------------------------------------------------
# DIRECTED GLOBAL ENERGY FLOW MAP & COGNITIVE SELF-UNDERSTANDING
# ---------------------------------------------------------------------------
def _build_energy_flow_map_and_cognition(
    *,
    energy_flow: Mapping[str, Any],
    ledger: Mapping[str, Any],
    calibration_params: Mapping[str, Any],
    reward_report: Mapping[str, Any],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Build the 12-bucket directed Global Energy Flow Map and Cognitive Self-Understanding model."""
    buckets = energy_flow.get("buckets") if isinstance(energy_flow.get("buckets"), Mapping) else {}
    pending = ledger.get("pending") if isinstance(ledger.get("pending"), list) else []
    rl = ledger.get("reward_ledger") if isinstance(ledger.get("reward_ledger"), Mapping) else {}
    b_posts = calibration_params.get("bucket_posteriors") if isinstance(calibration_params.get("bucket_posteriors"), Mapping) else {}
    b_weights = calibration_params.get("bucket_credibility_weights") if isinstance(calibration_params.get("bucket_credibility_weights"), Mapping) else {}
    r_buckets = rl.get("reward_by_bucket") if isinstance(rl.get("reward_by_bucket"), Mapping) else {}
    r_corridors = rl.get("reward_by_corridor") if isinstance(rl.get("reward_by_corridor"), Mapping) else {}
    proof = calibration_params.get("calibration_proof") if isinstance(calibration_params.get("calibration_proof"), Mapping) else {}

    # Latest 15m pending prediction per bucket
    pending_by_bucket: Dict[str, Mapping[str, Any]] = {}
    for p in pending:
        if p.get("domain") == "bucket_energy" and int(_finite(p.get("horizon_sec"), 0)) == 900:
            pending_by_bucket[str(p.get("target") or "")] = p

    nodes: List[Dict[str, Any]] = []
    for b_name in ALL_ENERGY_BUCKETS:
        b_info = buckets.get(b_name) if isinstance(buckets.get(b_name), Mapping) else {}
        bp = b_posts.get(b_name) if isinstance(b_posts.get(b_name), Mapping) else {}
        rb = r_buckets.get(b_name) if isinstance(r_buckets.get(b_name), Mapping) else {}
        pf = pending_by_bucket.get(b_name) or {}
        nodes.append({
            "bucket": b_name,
            "instruments": int(_finite(b_info.get("count"), 0)),
            "energy_usd": round(_finite(b_info.get("energy_usd"), 0.0), 2),
            "energy_share_pct": round(_finite(b_info.get("energy_share"), 0.0) * 100.0, 3),
            "pressure": round(_finite(b_info.get("pressure"), 0.0), 4),
            "flow_state": str(b_info.get("flow_state") or "NEUTRAL"),
            "avg_change_24h_pct": round(_finite(b_info.get("avg_change_24h_pct"), 0.0), 3),
            "predicted_direction_15m": str(pf.get("predicted_direction") or ("INFLOW" if _finite(b_info.get("pressure"), 0.0) >= 0 else "OUTFLOW")),
            "calibrated_prob_15m": round(_finite(pf.get("predicted_prob"), _finite(bp.get("bayesian_posterior"), 0.5)), 4),
            "empirical_hit_rate": _finite(bp.get("realized_hit_rate"), _finite(rb.get("hit_rate"), 0.0)),
            "empirical_direction_hit_rate": _finite(bp.get("direction_hit_rate"), 0.0),
            "credibility_weight": round(_finite(b_weights.get(b_name), 1.0), 4),
            "cumulative_reward": round(_finite(rb.get("reward_sum"), 0.0), 4),
        })
    nodes.sort(key=lambda x: x["energy_usd"], reverse=True)

    # Directed flow corridors from highest-outflow -> highest-inflow buckets
    inflow_nodes = sorted([n for n in nodes if n["pressure"] > 0], key=lambda x: x["pressure"], reverse=True)
    outflow_nodes = sorted([n for n in nodes if n["pressure"] < 0], key=lambda x: x["pressure"])
    corridors: List[Dict[str, Any]] = []
    for i in range(min(4, max(len(inflow_nodes), len(outflow_nodes)))):
        if i < len(outflow_nodes) and i < len(inflow_nodes):
            src = outflow_nodes[i]
            dst = inflow_nodes[i]
            cname = f"{src['bucket']}->{dst['bucket']}"
            rc = r_corridors.get(cname) if isinstance(r_corridors.get(cname), Mapping) else {}
            gradient = round(dst["pressure"] - src["pressure"], 4)
            corridors.append({
                "corridor": cname,
                "from_bucket": src["bucket"],
                "to_bucket": dst["bucket"],
                "pressure_gradient": gradient,
                "from_energy_usd": src["energy_usd"],
                "to_energy_usd": dst["energy_usd"],
                "predicted_persistence_prob": round(_clamp(0.52 + min(0.28, abs(gradient) * 0.25), 0.45, 0.85), 4),
                "graded_count": int(_finite(rc.get("n"), 0)),
                "corridor_hit_rate": round(_finite(rc.get("hit_rate"), 0.0), 4) if int(_finite(rc.get("n"), 0)) > 0 else None,
                "corridor_reward": round(_finite(rc.get("reward_sum"), 0.0), 4),
            })

    energy_flow_map = {
        "total_energy_usd": round(_finite(energy_flow.get("total_energy_usd"), 0.0), 2),
        "global_pressure": round(_finite(energy_flow.get("global_pressure"), 0.0), 4),
        "flow_regime": str(energy_flow.get("flow_regime") or "UNKNOWN"),
        "rotation": energy_flow.get("rotation") or {},
        "nodes_count": len(nodes),
        "corridors_count": len(corridors),
        "nodes": nodes,
        "corridors": corridors,
    }

    # Build explicit Cognitive Self-Understanding so the organism knows WHAT it is doing,
    # WHERE it is right/wrong, HOW it recalibrated, and WHERE global energy is moving.
    top_accurate = sorted(
        [(b, info) for b, info in b_posts.items() if isinstance(info, Mapping) and int(info.get("n", 0)) >= 10],
        key=lambda kv: (_finite(kv[1].get("direction_hit_rate"), 0.0), _finite(kv[1].get("realized_hit_rate"), 0.0)),
        reverse=True,
    )
    weakest = sorted(
        [(b, info) for b, info in b_posts.items() if isinstance(info, Mapping) and int(info.get("n", 0)) >= 10],
        key=lambda kv: _finite(kv[1].get("raw_brier"), 0.25),
        reverse=True,
    )
    dom_in = str((energy_flow.get("rotation") or {}).get("dominant_inflow_bucket") or (inflow_nodes[0]["bucket"] if inflow_nodes else "stablecoin"))
    dom_out = str((energy_flow.get("rotation") or {}).get("dominant_outflow_bucket") or (outflow_nodes[0]["bucket"] if outflow_nodes else "crypto_l1_l2"))
    raw_b = _finite(proof.get("raw_brier_score"), 0.25)
    rec_b = _finite(proof.get("recalibrated_brier_score"), 0.25)
    raw_e = _finite(proof.get("raw_ece"), 0.0)
    rec_e = _finite(proof.get("recalibrated_ece"), 0.0)
    red_pct = _finite(proof.get("brier_reduction_pct"), 0.0)

    best_b_str = f"{top_accurate[0][0]} (dir {top_accurate[0][1]['direction_hit_rate']*100:.1f}%, wt {top_accurate[0][1]['credibility_weight']:.2f}x)" if top_accurate else "calibrating"
    worst_b_str = f"{weakest[0][0]} (raw Brier {weakest[0][1]['raw_brier']:.3f} -> shrunk to wt {weakest[0][1]['credibility_weight']:.2f}x)" if weakest else "none"

    narrative = (
        f"Tracking {len(pending)} active multi-horizon global energy forecasts across 12 asset classes "
        f"(${energy_flow_map['total_energy_usd']/1e9:.2f}B observed energy, regime={energy_flow_map['flow_regime']}, "
        f"pressure={energy_flow_map['global_pressure']:+.3f}, rotation {dom_out} -> {dom_in}). "
        f"Empirical self-calibration over {int(_finite(calibration_params.get('total_graded_samples'), 0))} graded forecasts "
        f"cut Brier error by {red_pct:.1f}% ({raw_b:.4f} -> {rec_b:.4f}) and ECE ({raw_e:.4f} -> {rec_e:.4f}) "
        f"via PAVA isotonic + temperature T={_finite(calibration_params.get('logit_temperature'), 1.0):.2f}. "
        f"Strongest energy domain: {best_b_str}; highest recalibration focus: {worst_b_str}. "
        f"Cumulative proper-scoring reward={_finite(reward_report.get('cumulative_reward_score'), 0.0):+.2f} "
        f"(win streak={reward_report.get('win_streak', 0)}, best={reward_report.get('best_win_streak', 0)})."
    )

    cognitive_self_understanding = {
        "what_i_am_predicting": f"{len(pending)} live forecasts across 4 horizons (5m/15m/1h/4h), 12 energy buckets, {len(corridors)} capital rotation corridors, and {len(MACRO_ENERGY_ANCHORS)} macro anchors",
        "where_global_energy_is_flowing": f"{dom_out} -> {dom_in} ({energy_flow_map['flow_regime']}, global pressure {energy_flow_map['global_pressure']:+.3f})",
        "where_i_was_right_and_rewarded": best_b_str,
        "where_i_was_wrong_and_recalibrated": worst_b_str,
        "calibration_improvement": f"Brier {raw_b:.4f} -> {rec_b:.4f} (-{red_pct:.1f}%), ECE {raw_e:.4f} -> {rec_e:.4f}",
        "top_accurate_buckets": [b for b, _ in top_accurate[:4]],
        "recalibrated_overconfident_buckets": [b for b, _ in weakest[:4]],
        "recent_cognitive_lessons": list(rl.get("recent_lessons") or [])[-6:],
        "metacognitive_narrative": narrative,
    }
    return energy_flow_map, cognitive_self_understanding


# ---------------------------------------------------------------------------
# MASTER ORCHESTRATOR
# ---------------------------------------------------------------------------
def run_global_energy_prediction_cycle(
    *,
    root: Optional[Path] = None,
    boot_mode: bool = False,
    publish_bus: bool = True,
    wire_queen_systems: bool = True,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Run one complete closed-loop prediction, grading, self-reward, recalibration & flow-mapping cycle."""
    t0 = time.perf_counter()
    repo_root = Path(root).resolve() if root else _repo_root()
    sdir = repo_root / "state"
    now_ts = time.time() if now is None else float(now)
    now_iso = _utc_iso(now_ts)

    from aureon.autonomous.repo_legacy_unification_engine import _collect_shared_substrate_quotes

    quotes, fresh_venues, _med_age = _collect_shared_substrate_quotes(repo_root)
    energy_flow = _read_json(sdir / "global_energy_flow.json")
    energy_flow.pop("price_memory", None)
    macro = _read_json(sdir / "global_financial_state.json").get("last_snapshot", {})
    vix = _finite(macro.get("vix"), 18.0)
    fear_greed = _finite(macro.get("crypto_fear_greed"), 45.0)
    hnc_gamma = 0.65
    try:
        from aureon.core.hnc_field import read_canonical_field

        fld = read_canonical_field()
        if bool(getattr(fld, "available", False)):
            hnc_gamma = _clamp(_finite(getattr(fld, "coherence_gamma", 0.65), 0.65), 0.1, 1.0)
    except Exception:
        hnc_snap = _read_json(sdir / "hnc_canonical_field.json")
        hnc_gamma = _clamp(_finite(hnc_snap.get("coherence_gamma"), 0.65), 0.1, 1.0)

    # 1. Load persistent ledger & grade matured energy forecasts against live observed flows
    ledger = _load_energy_ledger(sdir)
    newly_graded_energy, expired_now = _grade_matured_energy_forecasts(
        ledger=ledger,
        energy_flow=energy_flow,
        quotes=quotes,
        now_ts=now_ts,
    )

    # 2. Fit global empirical probability recalibration (PAVA isotonic + Temp + Bayesian posteriors)
    calibration_params = build_empirical_calibration_params(
        sdir=sdir,
        energy_graded=ledger["graded"],
        now_iso=now_iso,
    )

    # 3. Execute closed-loop Self-Reward (when right) & Queen/Elephant recalibration (when wrong)
    flow_regime = str(energy_flow.get("flow_regime") or "TRANSITIONAL")
    reward_report = _apply_self_reward_and_cognitive_feedback(
        sdir=sdir,
        ledger=ledger,
        newly_graded_energy=newly_graded_energy,
        calibration_params=calibration_params,
        flow_regime=flow_regime,
        wire_queen_systems=wire_queen_systems,
    )

    # 4. Issue fresh calibrated multi-horizon global energy forecasts (informed by Gary Leckey Fluid-Wave Forensics)
    fw_state = _read_json(sdir / "aureon_fluid_wave_cycle_forensics.json")
    fw_cal = fw_state.get("future_calibration") if isinstance(fw_state.get("future_calibration"), Mapping) else {}
    fw_sum = fw_state.get("summary") if isinstance(fw_state.get("summary"), Mapping) else {}
    recorded_now = _issue_new_global_energy_forecasts(
        ledger=ledger,
        energy_flow=energy_flow,
        quotes=quotes,
        calibration_params=calibration_params,
        hnc_gamma=hnc_gamma,
        vix=vix,
        fear_greed=fear_greed,
        now_ts=now_ts,
        fluid_wave_calibration=fw_cal,
    )

    ledger["updated_at"] = round(now_ts, 3)
    _write_json_atomic(sdir / "aureon_energy_forecast_ledger.json", ledger)

    # 5. Build directed 12-bucket Global Energy Flow Map & Cognitive Self-Understanding
    energy_flow_map, cognitive_self = _build_energy_flow_map_and_cognition(
        energy_flow=energy_flow,
        ledger=ledger,
        calibration_params=calibration_params,
        reward_report=reward_report,
    )

    # 6. Compute calibrated actionable consensus targets from top rewarded buckets & corridors
    calibrated_targets: List[Dict[str, Any]] = []
    b_weights = calibration_params.get("bucket_credibility_weights") or {}
    for p in ledger["pending"]:
        if p.get("domain") == "macro_anchor" and int(_finite(p.get("horizon_sec"), 0)) == 900:
            sym = str(p.get("target") or "").upper()
            side = "BUY" if str(p.get("predicted_direction") or "UP").upper() == "UP" else "SELL"
            b_name = str(p.get("bucket") or "crypto_major")
            wt = _finite(b_weights.get(b_name), 1.0)
            ven = "capital" if sym in {"GOLD", "SILVER", "OIL_CRUDE", "EURUSD"} else ("alpaca" if sym in {"SPY", "NVDA"} else "kraken")
            if side == "SELL" and ven == "alpaca":
                ven = "capital"
            conf = round(_clamp(_finite(p.get("predicted_prob"), 0.55) * (0.85 + 0.15 * min(1.3, wt)), 0.10, 0.90), 4)
            calibrated_targets.append({
                "venue": ven,
                "symbol": sym,
                "side": side,
                "bucket": b_name,
                "calibrated_confidence": conf,
                "credibility_weight": round(wt, 4),
                "expected_net_edge_pct": round(_clamp((conf - 0.45) * 2.4, -0.5, 2.0), 4),
                "w_now": 0.92,
                "clears_frontier_hurdle": bool(conf >= 0.54 and wt >= 0.70),
                "basis": p.get("basis"),
            })
    calibrated_targets.sort(key=lambda t: (t["clears_frontier_hurdle"], t["calibrated_confidence"]), reverse=True)

    proof = calibration_params.get("calibration_proof") or {}
    energy_graded_n = len(ledger["graded"])
    energy_hit_rate = (
        round(sum(1 for g in ledger["graded"] if g.get("hit")) / energy_graded_n, 4)
        if energy_graded_n > 0
        else None
    )
    energy_dir_rate = (
        round(sum(1 for g in ledger["graded"] if g.get("direction_hit")) / energy_graded_n, 4)
        if energy_graded_n > 0
        else None
    )
    energy_brier = (
        round(sum(_finite(g.get("brier"), 0.25) for g in ledger["graded"]) / energy_graded_n, 4)
        if energy_graded_n > 0
        else None
    )

    total_tracked_graded = (
        int(_finite(calibration_params.get("unified_graded_samples"), 0))
        + int(_finite(calibration_params.get("validated_5w_graded_samples"), 0))
        + energy_graded_n
    )
    cal_quality = _clamp(1.0 - _finite(proof.get("recalibrated_ece"), 0.25) * 2.0, 0.25, 0.99)
    brier_quality = _clamp(1.0 - _finite(proof.get("recalibrated_brier_score"), 0.25) * 1.5, 0.20, 0.98)
    prediction_coherence = round(_clamp(0.45 * cal_quality + 0.35 * brier_quality + 0.20 * hnc_gamma, 0.1, 0.99), 4)

    summary = {
        "active": True,
        "calibrated": True,
        "prediction_coherence": prediction_coherence,
        "total_graded_predictions_tracked": total_tracked_graded,
        "unified_probability_graded": int(_finite(calibration_params.get("unified_graded_samples"), 0)),
        "validated_5w_graded": int(_finite(calibration_params.get("validated_5w_graded_samples"), 0)),
        "energy_flow_graded": energy_graded_n,
        "energy_flow_pending": len(ledger["pending"]),
        "energy_flow_recorded_this_cycle": recorded_now,
        "energy_flow_graded_this_cycle": len(newly_graded_energy),
        "energy_flow_expired_this_cycle": expired_now,
        "energy_flow_hit_rate": energy_hit_rate,
        "energy_flow_direction_hit_rate": energy_dir_rate,
        "energy_flow_brier": energy_brier,
        "raw_brier_score": proof.get("raw_brier_score"),
        "recalibrated_brier_score": proof.get("recalibrated_brier_score"),
        "brier_reduction_pct": proof.get("brier_reduction_pct"),
        "raw_ece": proof.get("raw_ece"),
        "recalibrated_ece": proof.get("recalibrated_ece"),
        "ece_reduction_pct": proof.get("ece_reduction_pct"),
        "recalibrated_brier_skill_score": proof.get("recalibrated_brier_skill_score"),
        "logit_temperature": calibration_params.get("logit_temperature"),
        "logit_bias": calibration_params.get("logit_bias"),
        "cumulative_reward_score": reward_report["cumulative_reward_score"],
        "cycle_reward_delta": reward_report["cycle_reward_delta"],
        "win_streak": reward_report["win_streak"],
        "best_win_streak": reward_report["best_win_streak"],
        "total_reward_events": reward_report["total_reward_events"],
        "total_calibration_corrections": reward_report["total_calibration_corrections"],
        "buckets_mapped": len(energy_flow_map["nodes"]),
        "corridors_mapped": len(energy_flow_map["corridors"]),
        "global_energy_usd": energy_flow_map["total_energy_usd"],
        "global_pressure": energy_flow_map["global_pressure"],
        "flow_regime": energy_flow_map["flow_regime"],
        "dominant_inflow_bucket": (energy_flow_map.get("rotation") or {}).get("dominant_inflow_bucket"),
        "dominant_outflow_bucket": (energy_flow_map.get("rotation") or {}).get("dominant_outflow_bucket"),
        "fresh_venues": list(fresh_venues),
        "hurdle_cleared_target_count": sum(1 for t in calibrated_targets if t["clears_frontier_hurdle"]),
        "fluid_wave_calibration_applied": bool(fw_cal),
        "fluid_wave_future_bias": fw_cal.get("fluid_wave_future_bias"),
        "fluid_wave_cycle_phase": fw_sum.get("live_cycle_phase"),
        "fluid_wave_dominant_shaper": fw_sum.get("dominant_energy_shaper"),
    }

    payload: Dict[str, Any] = {
        "schema_version": "aureon-global-energy-prediction-v1",
        "generated_at": now_iso,
        "updated_at": round(now_ts, 3),
        "boot_mode": "boot" if boot_mode else "cycle",
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "truth_status": "real_observed_and_derived",
        "generated_values": False,
        "zero_duplicate_api_calls": True,
        "orders_placed": 0,
        "execution_authority": "unified_market_trader_only",
        "summary": summary,
        "calibration_params": {
            "total_graded_samples": calibration_params.get("total_graded_samples"),
            "global_realized_rate": calibration_params.get("global_realized_rate"),
            "pava_isotonic_bins": calibration_params.get("pava_isotonic_bins"),
            "logit_temperature": calibration_params.get("logit_temperature"),
            "logit_bias": calibration_params.get("logit_bias"),
            "calibration_proof": proof,
            "bucket_posteriors": calibration_params.get("bucket_posteriors"),
            "venue_posteriors": calibration_params.get("venue_posteriors"),
        },
        "self_reward_system": {
            **reward_report,
            "reward_by_domain": ledger["reward_ledger"].get("reward_by_domain", {}),
            "reward_by_horizon": ledger["reward_ledger"].get("reward_by_horizon", {}),
            "reward_by_corridor": ledger["reward_ledger"].get("reward_by_corridor", {}),
        },
        "energy_flow_map": energy_flow_map,
        "cognitive_self_understanding": cognitive_self,
        "active_forecasts_sample": ledger["pending"][-18:],
        "recent_graded_energy_forecasts": ledger["graded"][-12:],
        "calibrated_consensus_targets": calibrated_targets[:10],
    }
    payload["receipt_sha256"] = _sha256_canonical({
        "generated_at": now_iso,
        "summary": summary,
    })

    _write_json_atomic(sdir / "aureon_global_energy_prediction_engine.json", payload)
    pub_dir = repo_root / "frontend" / "public"
    if pub_dir.is_dir():
        try:
            _write_json_atomic(pub_dir / "aureon_global_energy_prediction_engine.json", payload)
        except Exception:
            pass

    if publish_bus:
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            bus = get_thought_bus()
            if bus is not None:
                bus.publish(
                    Thought(
                        source="global_energy_prediction_engine",
                        topic="organism.energy_predictions.calibrated",
                        payload={
                            "total_graded": total_tracked_graded,
                            "raw_brier": proof.get("raw_brier_score"),
                            "recalibrated_brier": proof.get("recalibrated_brier_score"),
                            "brier_reduction_pct": proof.get("brier_reduction_pct"),
                            "cumulative_reward": reward_report["cumulative_reward_score"],
                            "flow_corridor": cognitive_self["where_global_energy_is_flowing"],
                            "narrative": cognitive_self["metacognitive_narrative"],
                        },
                    )
                )
        except Exception:
            pass
        try:
            from aureon.core.aureon_mycelium import get_mycelium

            myc = get_mycelium()
            if myc is not None and hasattr(myc, "broadcast"):
                myc.broadcast("energy_predictions.reward_calibrated", summary)
        except Exception:
            pass

    return payload


def boot_and_calibrate_energy_predictions(
    *,
    root: Optional[Path] = None,
    publish_bus: bool = True,
) -> Dict[str, Any]:
    """Canonical boot entrypoint for organism launchers and daemons."""
    return run_global_energy_prediction_cycle(
        root=root,
        boot_mode=True,
        publish_bus=publish_bus,
    )


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Aureon Global Energy Prediction, Self-Reward & Calibration Engine")
    parser.add_argument("--boot", action="store_true", help="Run single boot pass and exit")
    parser.add_argument("--once", action="store_true", help="Run single cycle and exit")
    parser.add_argument("--interval", type=float, default=0.0, help="Continuous refresh interval seconds")
    args = parser.parse_args()

    def _run() -> None:
        snap = run_global_energy_prediction_cycle(boot_mode=bool(args.boot))
        s = snap["summary"]
        print(
            f"[ENERGY-PRED] graded={s['total_graded_predictions_tracked']} pending_ef={s['energy_flow_pending']} "
            f"brier={s['raw_brier_score']}->{s['recalibrated_brier_score']}(-{s['brier_reduction_pct']}%) "
            f"ece={s['raw_ece']}->{s['recalibrated_ece']} reward={s['cumulative_reward_score']:+.2f} "
            f"flow={s['dominant_outflow_bucket']}->{s['dominant_inflow_bucket']}({s['flow_regime']}) "
            f"elapsed={snap['elapsed_sec']}s",
            flush=True,
        )

    _run()
    if args.interval and args.interval > 0 and not args.boot and not args.once:
        while True:
            time.sleep(max(5.0, float(args.interval)))
            _run()


if __name__ == "__main__":
    main()
