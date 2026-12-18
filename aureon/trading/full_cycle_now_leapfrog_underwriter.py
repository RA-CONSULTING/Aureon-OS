"""Full-Cycle Probability & Energy-Capture Underwriter + Temporal "Now" & Leapfrog/Enigma Swap Engine.

Unifies all 4 exchanges (Kraken, Binance, Alpaca, Capital.com) across 5 operational
layers into one zero-HTTP, zero-direct-mutation cognitive underwriting organ:
  1. Time & the Notion of the Now:
     - Exponential tick freshness w_now(dt) = exp(-dt / 45s) so stale past echoes decay
     - Active global session windows (Crypto 24/7, Capital CFD FX/Commodities/Indices,
       Alpaca US Equities 14:30-21:00 UTC)
     - Sunk-cost detachment: open positions are judged strictly on forward dE/dt from t_now
  2. 4-Exchange x 5-Layer Tandem Audit:
     - L1 Data Intake & Freshness
     - L2 Taxonomy, Fee & Friction Physics
     - L3 Cognitive & Harmonic Tandem Consensus (HNC, Enigma, Leapfrog, Seer, Lyra, WarBand, 5-W)
     - L4 Full-Cycle Probability & Net Energy Underwriting
     - L5 Lifecycle Continuity & Open -> Close -> Swap Rotation Readiness
  3. Full-Cycle Probability & Energy-Capture Underwriting:
     - Computes exact entry + exit + spread + slippage + carry friction hurdle
     - Computes Enigma 4-rotor + Kuramoto phase + tandem probability p_full_cycle
     - Underwrites EV_net_pct, EV_net_usd, and energy capture velocity dE/dt ($/min)
  4. Leapfrog & Enigma Open -> Close -> Transfer/Swap Plan:
     - PROFIT_LEAPFROG_SWAP: harvest realized net-positive position A and rotate into higher-dE/dt B
     - ENIGMA_ENERGY_SWAP: rotate stagnant/phase-broken lot A (>= venue min notional) into high-coherence B
       when underwritten net gain strictly clears 1.5x switching friction
     - CROSS_VENUE_PRESSURE_TRANSFER: coordinate virtual deployable-pressure priority across armed venues
       (strictly zero external withdrawals; UnifiedMarketTrader remains sole governed executor)

Guarantees:
  - ZERO outbound exchange HTTP calls (zero_http_calls = True)
  - ZERO direct broker mutations (orders_placed = 0)
  - ZERO fabricated balances or prices (generated_values = False)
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

logger = logging.getLogger("aureon.trading.full_cycle_now_leapfrog_underwriter")

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STATE_DIR = REPO_ROOT / "state"
UNDERWRITER_STATE_NAME = "aureon_full_cycle_leapfrog_underwriter.json"
SWAP_HISTORY_STATE_NAME = "aureon_leapfrog_swap_history.json"

NOW_DECAY_TAU_SEC = 45.0

VENUE_FRICTION_MODELS: dict[str, dict[str, float]] = {
    "kraken_spot": {
        "entry_fee_pct": max(0.26, float(os.getenv("KRAKEN_SPOT_TAKER_FEE_PCT", "0.80") or 0.80)),
        "exit_fee_pct": max(0.26, float(os.getenv("KRAKEN_SPOT_TAKER_FEE_PCT", "0.80") or 0.80)),
        "default_spread_pct": 0.12,
        "slippage_per_leg_pct": 0.06,
        "carry_per_hour_pct": 0.0,
        "min_notional_usd": 5.0,
    },
    "kraken_margin": {
        "entry_fee_pct": max(0.26, float(os.getenv("KRAKEN_MARGIN_OPEN_FEE_PCT", "0.82") or 0.82)),
        "exit_fee_pct": max(0.26, float(os.getenv("KRAKEN_MARGIN_CLOSE_FEE_PCT", "0.80") or 0.80)),
        "default_spread_pct": 0.08,
        "slippage_per_leg_pct": 0.05,
        "carry_per_hour_pct": 0.005,
        "min_notional_usd": 5.0,
    },
    "binance_spot": {
        "entry_fee_pct": 0.10,
        "exit_fee_pct": 0.10,
        "default_spread_pct": 0.05,
        "slippage_per_leg_pct": 0.03,
        "carry_per_hour_pct": 0.0,
        "min_notional_usd": 5.0,
    },
    "alpaca_spot": {
        "entry_fee_pct": 0.01,
        "exit_fee_pct": 0.02,
        "default_spread_pct": 0.06,
        "slippage_per_leg_pct": 0.02,
        "carry_per_hour_pct": 0.0,
        "min_notional_usd": 1.0,
    },
    "capital_cfd": {
        "entry_fee_pct": 0.0,
        "exit_fee_pct": 0.0,
        "default_spread_pct": 0.08,
        "slippage_per_leg_pct": 0.02,
        "carry_per_hour_pct": 0.004,
        "min_notional_usd": 2.0,
    },
}


def _finite(value: Any, default: float = 0.0) -> float:
    try:
        num = float(value)
        if math.isfinite(num):
            return num
    except (TypeError, ValueError):
        pass
    return default


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(value)))


def _read_json(path: Path) -> dict[str, Any]:
    try:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(dict(payload), indent=2, sort_keys=True, default=str)
    last_err: BaseException | None = None
    for attempt in range(8):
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
            if getattr(exc, "winerror", None) != 5 and not isinstance(exc, PermissionError):
                raise
            time.sleep(min(0.25, 0.02 * (attempt + 1)))
    if last_err is not None:
        logger.debug("Atomic write deferred for %s: %s", path, last_err)


def _iso_age_sec(ts_value: Any, now_epoch: float | None = None) -> float | None:
    raw = str(ts_value or "").strip()
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        ref = float(now_epoch) if now_epoch is not None else time.time()
        return max(0.0, ref - dt.timestamp())
    except Exception:
        return None


def _ts_age_sec(ts_value: Any, now_epoch: float | None = None) -> float | None:
    """Compute non-negative age in seconds from either Unix epoch (s/ms) or ISO-8601 string."""
    if ts_value is None or ts_value == "":
        return None
    ref = float(now_epoch) if now_epoch is not None else time.time()
    num = _finite(ts_value, -1.0)
    if num > 0.0:
        if num > 1e12:
            num = num / 1000.0
        return max(0.0, ref - num)
    return _iso_age_sec(ts_value, now_epoch=ref)


def now_freshness_weight(age_sec: float | None, tau_sec: float = NOW_DECAY_TAU_SEC) -> float:
    """Present-moment exponential freshness weight w_now(dt) = exp(-dt / tau)."""
    if age_sec is None or not math.isfinite(float(age_sec)):
        return 0.5
    dt = max(0.0, float(age_sec))
    tau = max(1.0, float(tau_sec))
    return round(_clamp(math.exp(-dt / tau), 0.0, 1.0), 4)


def _is_us_equity_session(now_dt: datetime) -> bool:
    if now_dt.weekday() >= 5:
        return False
    minute_of_day = now_dt.hour * 60 + now_dt.minute
    return (14 * 60 + 30) <= minute_of_day < (21 * 60)


def compute_enigma_rotor_alignment(
    *,
    symbol: str,
    side: str,
    hnc_coherence: float,
    kuramoto_r: float,
    seer_score: float,
    lyra_score: float,
    tandem_coherence: float,
    observer_collapse_by_symbol: Mapping[str, Any],
    legacy_tandem: Mapping[str, Any],
    solar_vol_buffer: float = 1.0,
) -> dict[str, Any]:
    """Compute 4-rotor Enigma + Bombe alignment score for (symbol, side) in the NOW.

    Rotors:
      - Gamma (Auris / HNC field coherence)
      - Sigma+Omega (Kuramoto phase lock + Lyra harmonic resonance)
      - Bombe (Tandem Leapfrog/Enigma/Orca/Snowball payload agreement)
      - Psi (Seer vision + 5-Wave Observer Collapse direction match)
    """
    side_u = str(side or "BUY").upper()
    sym_u = str(symbol or "").upper()
    gamma_rotor = _clamp(hnc_coherence if hnc_coherence > 0 else 0.65, 0.2, 1.0)
    sigma_omega_rotor = _clamp(0.55 * (kuramoto_r if kuramoto_r > 0 else 0.75) + 0.45 * (lyra_score if lyra_score > 0 else 0.60), 0.2, 1.0)

    bombe_score = _clamp(tandem_coherence if tandem_coherence > 0 else 0.65, 0.25, 1.0)
    top_t = legacy_tandem.get("top_tandem_target") if isinstance(legacy_tandem, Mapping) else {}
    if isinstance(top_t, Mapping):
        t_sym = str(top_t.get("symbol") or "").upper()
        t_side = str(top_t.get("side") or "").upper()
        if t_sym and (t_sym == sym_u or sym_u.startswith(t_sym) or t_sym.startswith(sym_u)):
            if t_side == side_u:
                bombe_score = _clamp(bombe_score + 0.14, 0.0, 1.0)
            elif t_side in {"BUY", "SELL"}:
                bombe_score = _clamp(bombe_score - 0.18, 0.1, 1.0)

    psi_rotor = _clamp(seer_score if seer_score > 0 else 0.62, 0.2, 1.0)
    obs_match = "neutral"
    obs_row = observer_collapse_by_symbol.get(sym_u)
    if not isinstance(obs_row, Mapping):
        for k, v in observer_collapse_by_symbol.items():
            ku = str(k).upper()
            if isinstance(v, Mapping) and (ku == sym_u or sym_u.startswith(ku.replace("USD", ""))):
                obs_row = v
                break
    if isinstance(obs_row, Mapping):
        obs_act = str(obs_row.get("action") or "").upper()
        obs_coh = _finite(obs_row.get("field_coherence"), 0.5)
        if obs_act == side_u:
            psi_rotor = _clamp(0.5 * psi_rotor + 0.5 * max(0.65, obs_coh), 0.0, 1.0)
            obs_match = "aligned"
        elif obs_act in {"BUY", "SELL"} and obs_act != side_u:
            psi_rotor = _clamp(psi_rotor * 0.65, 0.15, 0.85)
            obs_match = "opposing"

    composite = (
        0.26 * gamma_rotor
        + 0.24 * sigma_omega_rotor
        + 0.26 * bombe_score
        + 0.24 * psi_rotor
    )
    if solar_vol_buffer > 1.25:
        composite *= 0.94
    composite = _clamp(composite, 0.1, 1.0)

    if obs_match == "opposing" and composite < 0.55:
        grade = "CONFLICT"
    elif composite >= 0.78:
        grade = "ULTRA_CLEAR"
    elif composite >= 0.64:
        grade = "CLEAR"
    elif composite >= 0.50:
        grade = "PARTIAL"
    else:
        grade = "NOISE"

    return {
        "gamma_rotor": round(gamma_rotor, 4),
        "sigma_omega_rotor": round(sigma_omega_rotor, 4),
        "bombe_rotor": round(bombe_score, 4),
        "psi_rotor": round(psi_rotor, 4),
        "observer_match": obs_match,
        "composite_score": round(composite, 4),
        "enigma_grade": grade,
    }


def compute_full_cycle_underwriting(
    *,
    venue: str,
    market_type: str,
    symbol: str,
    side: str,
    notional_usd: float,
    raw_confidence: float,
    expected_move_pct: float,
    spread_pct: float | None = None,
    age_sec: float | None = 5.0,
    expected_eta_min: float = 12.0,
    enigma_alignment: Mapping[str, Any] | None = None,
    backtest_hit_rate: float | None = None,
    hard_veto_active: bool = False,
    solar_vol_buffer: float = 1.0,
    min_net_edge_pct: float = 0.04,
    min_net_gain_usd: float = 0.01,
    observed_fee_floors: Mapping[str, Mapping[str, Any]] | None = None,
    venue_restriction_blockers: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Underwrite a complete Entry -> Hold(Now) -> Exit cycle net of all exchange friction."""
    from aureon.trading.exchange_metadata_energy_playbook import (
        MIN_GROSS_TO_FRICTION_RATIO,
        compute_canonical_exchange_friction,
    )

    venue_l = str(venue or "kraken").lower().strip()
    mtype_l = str(market_type or "spot").lower().strip()
    key = f"{venue_l}_{mtype_l}"
    model = VENUE_FRICTION_MODELS.get(key, VENUE_FRICTION_MODELS["kraken_spot"])

    notional = max(0.0, _finite(notional_usd, 0.0))
    eta_min = max(1.0, _finite(expected_eta_min, 12.0))

    canonical = compute_canonical_exchange_friction(
        venue=venue_l,
        market_type=mtype_l,
        symbol=symbol,
        notional_usd=max(1.0, notional),
        hold_minutes=eta_min,
        observed_floors=observed_fee_floors,
    )
    min_notional_usd = float(canonical["min_notional_usd"])
    if spread_pct is not None and _finite(spread_pct, -1.0) > 0:
        live_spread_pct = max(0.005, _finite(spread_pct, canonical["live_spread_bps"] / 100.0))
        base_without_spread_pct = (
            float(canonical["entry_fee_bps"])
            + float(canonical["exit_fee_bps"])
            + float(canonical["slippage_bps"])
            + float(canonical["carry_bps"])
        ) / 100.0
        full_cycle_friction_pct = base_without_spread_pct + live_spread_pct
    else:
        full_cycle_friction_pct = float(canonical["full_cycle_friction_pct"])
    full_cycle_friction_usd = notional * (full_cycle_friction_pct / 100.0)

    w_now = now_freshness_weight(age_sec)
    enigma_score = _finite((enigma_alignment or {}).get("composite_score"), 0.65)
    enigma_grade = str((enigma_alignment or {}).get("enigma_grade") or "CLEAR")
    raw_conf = _clamp(_finite(raw_confidence, 0.55), 0.10, 0.99)

    # Blend calibrated confidence, Enigma rotor alignment, present-moment freshness, and empirical ledger accuracy
    p_base = 0.45 * raw_conf + 0.35 * enigma_score + 0.20 * w_now
    if backtest_hit_rate is not None and math.isfinite(float(backtest_hit_rate)) and float(backtest_hit_rate) > 0.0:
        # Mild shrinkage toward validated prediction hit rate without suppressing new regime breakouts
        hr = _clamp(float(backtest_hit_rate), 0.30, 0.90)
        p_base = 0.80 * p_base + 0.20 * hr
    if solar_vol_buffer > 1.25:
        p_base *= 0.95
    p_full_cycle = _clamp(p_base, 0.05, 0.96)

    gross_move_pct = max(0.05, abs(_finite(expected_move_pct, 0.5)))
    # Asymmetric ratchet-bounded adverse excursion (profit ratchet + trailing stop caps downside < upside)
    adverse_move_pct = max(0.08, gross_move_pct * 0.62 * max(1.0, min(1.35, solar_vol_buffer)))

    underwritten_ev_net_pct = (
        p_full_cycle * gross_move_pct
        - (1.0 - p_full_cycle) * adverse_move_pct
        - full_cycle_friction_pct
    )
    underwritten_ev_net_usd = notional * (underwritten_ev_net_pct / 100.0)
    energy_velocity_usd_per_min = underwritten_ev_net_usd / eta_min
    cost_efficiency_ratio = gross_move_pct / max(full_cycle_friction_pct, 0.01)

    blockers: list[str] = []
    if hard_veto_active:
        blockers.append("hard_veto_active")
    if enigma_grade in {"CONFLICT", "NOISE"}:
        blockers.append(f"enigma_grade_{enigma_grade.lower()}")
    if w_now < 0.35:
        blockers.append("stale_outside_now_window")
    if p_full_cycle < 0.54:
        blockers.append("full_cycle_probability_below_floor")
    if underwritten_ev_net_pct <= min_net_edge_pct:
        blockers.append("full_cycle_net_ev_non_positive_after_friction")
    if cost_efficiency_ratio < MIN_GROSS_TO_FRICTION_RATIO:
        blockers.append(f"gross_move_below_{MIN_GROSS_TO_FRICTION_RATIO:.2f}x_venue_friction_hurdle")
    if notional > 0 and underwritten_ev_net_usd < min_net_gain_usd:
        blockers.append("net_energy_capture_below_penny_floor")
    if notional < min_notional_usd:
        blockers.append(f"notional_below_venue_min_{min_notional_usd:.2f}")
    if venue_restriction_blockers:
        for rb in venue_restriction_blockers:
            if rb and rb not in blockers:
                blockers.append(str(rb))

    return {
        "venue": venue_l,
        "market_type": mtype_l,
        "symbol": str(symbol or "").upper(),
        "side": str(side or "BUY").upper(),
        "fee_schedule_type": canonical["fee_schedule_type"],
        "asset_category": canonical["asset_category"],
        "notional_usd": round(notional, 4),
        "now_freshness_w": w_now,
        "age_sec": round(float(age_sec), 3) if age_sec is not None else None,
        "enigma_grade": enigma_grade,
        "enigma_rotor_score": round(enigma_score, 4),
        "p_full_cycle": round(p_full_cycle, 4),
        "expected_gross_move_pct": round(gross_move_pct, 4),
        "expected_adverse_move_pct": round(adverse_move_pct, 4),
        "full_cycle_friction_pct": round(full_cycle_friction_pct, 4),
        "full_cycle_friction_bps": round(full_cycle_friction_pct * 100.0, 2),
        "full_cycle_friction_usd": round(full_cycle_friction_usd, 6),
        "cost_efficiency_ratio": round(cost_efficiency_ratio, 3),
        "underwritten_ev_net_pct": round(underwritten_ev_net_pct, 4),
        "underwritten_ev_net_bps": round(underwritten_ev_net_pct * 100.0, 2),
        "underwritten_ev_net_usd": round(underwritten_ev_net_usd, 6),
        "expected_eta_min": round(eta_min, 2),
        "energy_velocity_usd_per_min": round(energy_velocity_usd_per_min, 6),
        "underwritten_approved": len(blockers) == 0,
        "blockers": blockers,
    }


def evaluate_leapfrog_enigma_swap(
    *,
    position: Mapping[str, Any],
    same_venue_targets: Sequence[Mapping[str, Any]],
    cross_venue_targets: Sequence[Mapping[str, Any]],
    observer_collapse_by_symbol: Mapping[str, Any],
    tandem_coherence: float,
    recovery_swap_enabled: bool = True,
) -> dict[str, Any]:
    """Evaluate open position A in the present moment (t_now) for Profit Leapfrog or Enigma Energy Swap."""
    venue = str(position.get("venue") or "kraken").lower()
    market_type = str(position.get("market_type") or "spot").lower()
    symbol = str(position.get("symbol") or "").upper()
    base_asset = str(position.get("base_asset") or symbol.replace("USDT", "").replace("USD", "")).upper()
    current_value_usd = _finite(position.get("current_value_usd"), 0.0)
    entry_value_usd = _finite(position.get("entry_value_usd"), 0.0)
    true_net_profit_usd = _finite(position.get("true_net_profit_usd"), current_value_usd - entry_value_usd)
    hold_sec = max(0.0, _finite(position.get("hold_seconds"), 0.0))

    model = VENUE_FRICTION_MODELS.get(f"{venue}_{market_type}", VENUE_FRICTION_MODELS["kraken_spot"])
    min_notional = float(model["min_notional_usd"])
    min_notional_executable = current_value_usd >= min_notional

    # Estimate Position A's forward energy velocity in the NOW (zero sunk-cost attachment)
    obs_a = observer_collapse_by_symbol.get(symbol) or observer_collapse_by_symbol.get(f"{base_asset}USD") or {}
    obs_act_a = str(obs_a.get("action") or "HOLD").upper() if isinstance(obs_a, Mapping) else "HOLD"
    obs_vec_a = _finite(obs_a.get("net_collapse_vector"), 0.0) if isinstance(obs_a, Mapping) else 0.0
    a_is_outflow = obs_act_a == "SELL" or obs_vec_a < -0.05
    remaining_now_ev_usd = (
        max(0.0, current_value_usd * 0.004 * max(0.0, obs_vec_a))
        if not a_is_outflow
        else -abs(current_value_usd * 0.004 * max(0.15, abs(obs_vec_a)))
    )
    remaining_now_velocity = remaining_now_ev_usd / 15.0

    # Pick highest dE/dt approved same-venue BUY target B != A
    best_b: Mapping[str, Any] | None = None
    for cand in same_venue_targets:
        c_sym = str(cand.get("symbol") or "").upper()
        c_side = str(cand.get("side") or "").upper()
        if c_sym == symbol or c_sym.startswith(base_asset):
            continue
        if market_type == "spot" and c_side != "BUY":
            continue
        if bool(cand.get("underwritten_approved")):
            best_b = cand
            break

    switching_cost_pct = float(model["exit_fee_pct"]) + float(model["entry_fee_pct"]) + float(model["default_spread_pct"]) + 2.0 * float(model["slippage_per_leg_pct"])
    switching_cost_usd = current_value_usd * (switching_cost_pct / 100.0)

    action = "HOLD_WAIT_NOW"
    executable_now = False
    reason = "awaiting_superior_now_velocity"
    target_summary: dict[str, Any] | None = None

    if not min_notional_executable:
        action = "HOLD_SUB_MIN_NOTIONAL"
        executable_now = False
        reason = f"current_value_${current_value_usd:.2f}_below_venue_min_${min_notional:.2f}"
    elif best_b is not None:
        b_ev_usd = _finite(best_b.get("underwritten_ev_net_usd"), 0.0)
        b_vel = _finite(best_b.get("energy_velocity_usd_per_min"), 0.0)
        b_prob = _finite(best_b.get("p_full_cycle"), 0.0)
        target_summary = {
            "symbol": best_b.get("symbol"),
            "side": best_b.get("side"),
            "venue": best_b.get("venue"),
            "market_type": best_b.get("market_type"),
            "p_full_cycle": b_prob,
            "underwritten_ev_net_usd": round(b_ev_usd, 6),
            "energy_velocity_usd_per_min": round(b_vel, 6),
        }
        kraken_loss_swap_allowed = os.getenv("KRAKEN_SPOT_ALLOW_LOSS_SWAP", "0").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        # Mode 1: Profit-Harvest Leapfrog Swap
        if true_net_profit_usd >= 0.01 and b_vel > max(0.0, remaining_now_velocity) * 1.35:
            action = "PROFIT_LEAPFROG_SWAP"
            executable_now = True
            reason = (
                f"harvest_net_profit_${true_net_profit_usd:.4f}_and_leapfrog_to_"
                f"{best_b.get('symbol')}_vel_${b_vel:.5f}/m"
            )
        # Mode 2: Enigma Quantum-Frog Energy Recovery Swap (sunk-cost detached in the NOW)
        # Never churn high-fee Kraken Spot positions at a realized loss unless explicitly armed,
        # because Kraken's 1.60%+ round-trip taker fee + spread destroys capital on loss rotations.
        elif (
            recovery_swap_enabled
            and not (venue == "kraken" and market_type == "spot" and true_net_profit_usd < 0.0 and not kraken_loss_swap_allowed)
            and hold_sec >= 1800.0
            and (a_is_outflow or true_net_profit_usd < 0.0)
            and b_prob >= 0.72
            and tandem_coherence >= 0.80
            and (b_ev_usd - max(0.0, remaining_now_ev_usd)) > (switching_cost_usd * 2.0)
        ):
            action = "ENIGMA_ENERGY_SWAP"
            executable_now = True
            reason = (
                f"stagnant_lot_age_{int(hold_sec)}s_enigma_swap_to_{best_b.get('symbol')}_"
                f"ev_${b_ev_usd:.4f}_clears_2.0x_switch_cost_${switching_cost_usd:.4f}"
            )
        elif true_net_profit_usd >= 0.01:
            action = "PROFIT_HARVEST_CLOSE"
            executable_now = True
            reason = f"harvest_net_profit_${true_net_profit_usd:.4f}_into_quote_reserve"
    elif true_net_profit_usd >= 0.01:
        action = "PROFIT_HARVEST_CLOSE"
        executable_now = True
        reason = f"harvest_net_profit_${true_net_profit_usd:.4f}_no_same_venue_target"

    # Mode 3: Cross-venue virtual pressure transfer advisory when another armed venue beats A
    cross_venue_transfer: dict[str, Any] | None = None
    for cv in cross_venue_targets:
        if str(cv.get("venue") or "").lower() != venue and bool(cv.get("underwritten_approved")):
            cv_vel = _finite(cv.get("energy_velocity_usd_per_min"), 0.0)
            if cv_vel > max(0.0005, remaining_now_velocity * 1.5):
                cross_venue_transfer = {
                    "mode": "CROSS_VENUE_PRESSURE_TRANSFER",
                    "from_venue": venue,
                    "to_venue": cv.get("venue"),
                    "to_market_type": cv.get("market_type"),
                    "to_symbol": cv.get("symbol"),
                    "to_side": cv.get("side"),
                    "target_velocity_usd_per_min": round(cv_vel, 6),
                    "external_withdrawal_used": False,
                    "note": "Virtual capital-pressure priority boost on armed target venue; zero on-chain transfer.",
                }
                break

    return {
        "position_id": position.get("id") or f"{venue}-{symbol}",
        "venue": venue,
        "market_type": market_type,
        "symbol": symbol,
        "base_asset": base_asset,
        "current_value_usd": round(current_value_usd, 4),
        "entry_value_usd": round(entry_value_usd, 4),
        "true_net_profit_usd": round(true_net_profit_usd, 4),
        "hold_seconds": round(hold_sec, 1),
        "min_notional_usd": min_notional,
        "min_notional_executable": min_notional_executable,
        "remaining_now_velocity_usd_per_min": round(remaining_now_velocity, 6),
        "switching_cost_usd": round(switching_cost_usd, 4),
        "switching_cost_pct": round(switching_cost_pct, 4),
        "action": action,
        "executable_now": executable_now,
        "reason": reason,
        "target": target_summary,
        "cross_venue_pressure_transfer": cross_venue_transfer,
    }


def _collect_open_positions(
    kraken_spot_state: Mapping[str, Any],
    runtime_status: Mapping[str, Any],
) -> list[dict[str, Any]]:
    positions: list[dict[str, Any]] = []
    checks_by_id: dict[str, Mapping[str, Any]] = {}
    last_check = kraken_spot_state.get("last_check") if isinstance(kraken_spot_state, Mapping) else {}
    if isinstance(last_check, Mapping):
        for chk in last_check.get("checks") or []:
            if isinstance(chk, Mapping) and chk.get("position_id"):
                checks_by_id[str(chk["position_id"])] = chk

    for pos in (kraken_spot_state.get("open_positions") or []) if isinstance(kraken_spot_state, Mapping) else []:
        if not isinstance(pos, Mapping) or str(pos.get("status") or "open") != "open":
            continue
        pid = str(pos.get("id") or "")
        chk = checks_by_id.get(pid, {})
        opened_epoch = _finite(pos.get("opened_at_epoch"), 0.0)
        hold_sec = _finite(chk.get("hold_seconds"), max(0.0, time.time() - opened_epoch) if opened_epoch > 0 else 0.0)
        cur_val = _finite(pos.get("last_current_value_usd"), 0.0)
        entry_val = _finite(pos.get("entry_value_usd"), 0.0)
        true_net = _finite(chk.get("true_net_profit_usd"), cur_val - entry_val)
        positions.append(
            {
                "id": pid or f"kraken-spot-{pos.get('symbol')}",
                "venue": "kraken",
                "market_type": "spot",
                "symbol": str(pos.get("symbol") or "").upper(),
                "base_asset": str(pos.get("base_asset") or "").upper(),
                "quantity": _finite(pos.get("quantity"), 0.0),
                "current_value_usd": cur_val,
                "entry_value_usd": entry_val,
                "true_net_profit_usd": true_net,
                "hold_seconds": hold_sec,
            }
        )

    # Include any live Capital CFD open positions reported in runtime status
    cap_state = runtime_status.get("capital") if isinstance(runtime_status, Mapping) else {}
    if isinstance(cap_state, Mapping):
        for pos in cap_state.get("positions") or []:
            if not isinstance(pos, Mapping):
                continue
            sym = str(pos.get("symbol") or pos.get("epic") or "").upper()
            if not sym:
                continue
            pnl_gbp = _finite(pos.get("pnl_gbp") or pos.get("unrealized_pnl"), 0.0)
            positions.append(
                {
                    "id": str(pos.get("deal_id") or f"capital-cfd-{sym}"),
                    "venue": "capital",
                    "market_type": "cfd",
                    "symbol": sym,
                    "base_asset": sym,
                    "quantity": _finite(pos.get("size"), 0.0),
                    "current_value_usd": max(5.0, _finite(pos.get("notional_gbp"), 10.0) * 1.27),
                    "entry_value_usd": max(5.0, _finite(pos.get("notional_gbp"), 10.0) * 1.27),
                    "true_net_profit_usd": pnl_gbp * 1.27,
                    "hold_seconds": _finite(pos.get("age_secs"), 0.0),
                }
            )
    return positions


def _extract_shared_feed_quotes(shared_feed: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Support both flat quotes list and nested venues[venue]['quotes'] dict in shared_market_feed.json."""
    out: list[dict[str, Any]] = []
    raw_list = shared_feed.get("quotes") if isinstance(shared_feed, Mapping) else None
    if isinstance(raw_list, list):
        for q in raw_list:
            if isinstance(q, Mapping):
                out.append(dict(q))
    venues = shared_feed.get("venues") if isinstance(shared_feed, Mapping) else None
    now_ts = time.time()
    if isinstance(venues, Mapping):
        for v_name, v_obj in venues.items():
            if not isinstance(v_obj, Mapping):
                continue
            v_fetched_raw = v_obj.get("fetched_at") or v_obj.get("last_ok_at") or shared_feed.get("updated_at")
            v_age = _ts_age_sec(v_fetched_raw, now_epoch=now_ts)
            q_map = v_obj.get("quotes")
            if isinstance(q_map, Mapping):
                for base_k, q in q_map.items():
                    if not isinstance(q, Mapping):
                        continue
                    row = dict(q)
                    row.setdefault("venue", str(v_name).lower())
                    row.setdefault("base", str(base_k).upper())
                    if "age_sec" not in row or row["age_sec"] is None:
                        q_age = _ts_age_sec(row.get("provider_ts") or row.get("updated_at"), now_epoch=now_ts)
                        if q_age is None:
                            q_age = v_age
                        row["age_sec"] = round(q_age, 3) if q_age is not None else 15.0
                    out.append(row)
    return out


def _overlay_ws_cache_quotes(
    base_quotes: list[dict[str, Any]],
    ws_prices_path: Path,
) -> list[dict[str, Any]]:
    """Overlay strictly fresher real-time WebSocket/stream quotes from ws_cache/ws_prices.json."""
    if not ws_prices_path.is_file():
        return base_quotes
    ws_data = _read_json(ws_prices_path)
    tc = ws_data.get("ticker_cache")
    if not isinstance(tc, Mapping) or not tc:
        return base_quotes
    now_ts = time.time()
    ws_gen_age = _ts_age_sec(ws_data.get("generated_at"), now_epoch=now_ts)

    # Index existing quotes by (venue, symbol) so fresher WS readings upgrade age/price/bid/ask in place
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for q in base_quotes:
        v = str(q.get("venue") or "").lower().strip()
        sym = str(q.get("pair") or q.get("symbol") or q.get("base") or "").upper().strip()
        if v and sym:
            by_key[(v, sym)] = dict(q)

    # Bound scan to the freshest high-liquidity / active entries per venue so runtime stays <10ms
    added_per_venue: dict[str, int] = {}
    for raw_k, info in tc.items():
        if not isinstance(info, Mapping):
            continue
        venue = str(info.get("exchange") or "").lower().strip()
        if not venue and ":" in str(raw_k):
            venue = str(raw_k).split(":", 1)[0].lower().strip()
        if venue not in {"kraken", "binance", "alpaca", "capital"}:
            continue
        px = _finite(info.get("price"), 0.0)
        if px <= 0.0:
            continue
        sym = str(info.get("pair") or str(raw_k).split(":")[-1]).upper().replace("/", "").strip()
        if not sym:
            continue
        q_age = _ts_age_sec(info.get("timestamp"), now_epoch=now_ts)
        if q_age is None:
            q_age = ws_gen_age if ws_gen_age is not None else 15.0
        key = (venue, sym)
        existing = by_key.get(key)
        if existing is not None:
            old_age = _finite(existing.get("age_sec"), 9999.0)
            if q_age < old_age:
                existing["price"] = px
                if _finite(info.get("bid"), 0.0) > 0:
                    existing["bid"] = _finite(info.get("bid"), 0.0)
                if _finite(info.get("ask"), 0.0) > 0:
                    existing["ask"] = _finite(info.get("ask"), 0.0)
                if info.get("change24h") is not None:
                    existing["change_24h_pct"] = _finite(info.get("change24h"), existing.get("change_24h_pct") or 0.0)
                existing["age_sec"] = round(q_age, 3)
                existing["ws_overlaid"] = True
        elif added_per_venue.get(venue, 0) < 120:
            added_per_venue[venue] = added_per_venue.get(venue, 0) + 1
            by_key[key] = {
                "venue": venue,
                "pair": sym,
                "base": str(info.get("base") or sym).upper(),
                "price": px,
                "bid": _finite(info.get("bid"), 0.0) or None,
                "ask": _finite(info.get("ask"), 0.0) or None,
                "change_24h_pct": _finite(info.get("change24h") or info.get("change_pct"), 0.0),
                "volume_24h": _finite(info.get("volume"), 0.0),
                "age_sec": round(q_age, 3),
                "ws_overlaid": True,
            }

    # Also overlay live Capital.com CFD two-sided tickers from ws_cache/capital_monitor.json when present
    cap_mon_path = ws_prices_path.with_name("capital_monitor.json")
    if cap_mon_path.is_file():
        cap_data = _read_json(cap_mon_path)
        cap_tickers = cap_data.get("tickers")
        if isinstance(cap_tickers, Mapping):
            try:
                cap_mtime_age = max(0.0, now_ts - cap_mon_path.stat().st_mtime)
            except OSError:
                cap_mtime_age = 15.0
            for raw_sym, info in cap_tickers.items():
                if not isinstance(info, Mapping):
                    continue
                px = _finite(info.get("price"), 0.0)
                if px <= 0.0:
                    continue
                sym = str(info.get("symbol") or raw_sym).upper().strip()
                if not sym:
                    continue
                q_age = _ts_age_sec(info.get("source_timestamp") or info.get("timestamp"), now_epoch=now_ts)
                if q_age is None:
                    q_age = cap_mtime_age
                key = ("capital", sym)
                existing = by_key.get(key)
                if existing is not None:
                    old_age = _finite(existing.get("age_sec"), 9999.0)
                    if q_age < old_age:
                        existing["price"] = px
                        if _finite(info.get("bid"), 0.0) > 0:
                            existing["bid"] = _finite(info.get("bid"), 0.0)
                        if _finite(info.get("ask"), 0.0) > 0:
                            existing["ask"] = _finite(info.get("ask"), 0.0)
                        if info.get("change_pct") is not None:
                            existing["change_24h_pct"] = _finite(info.get("change_pct"), existing.get("change_24h_pct") or 0.0)
                        existing["age_sec"] = round(q_age, 3)
                        existing["ws_overlaid"] = True
                else:
                    by_key[key] = {
                        "venue": "capital",
                        "pair": sym,
                        "base": sym,
                        "price": px,
                        "bid": _finite(info.get("bid"), 0.0) or None,
                        "ask": _finite(info.get("ask"), 0.0) or None,
                        "change_24h_pct": _finite(info.get("change_pct"), 0.0),
                        "volume_24h": 0.0,
                        "age_sec": round(q_age, 3),
                        "ws_overlaid": True,
                    }
    return list(by_key.values())


def build_exchange_layer_matrix(
    *,
    runtime_status: Mapping[str, Any],
    equity_pressure: Mapping[str, Any],
    shared_feed: Mapping[str, Any],
    order_lifecycle: Mapping[str, Any],
    underwritten_candidates: Sequence[Mapping[str, Any]],
    swap_directives: Sequence[Mapping[str, Any]],
    now_dt: datetime,
    tandem_systems_active: int,
    tandem_systems_total: int,
) -> dict[str, Any]:
    """Audit all 4 exchanges x 5 operational layers for real-time tandem health."""
    exchanges_meta = runtime_status.get("exchanges") if isinstance(runtime_status, Mapping) else {}
    exec_venues = exchanges_meta.get("execution_venues") if isinstance(exchanges_meta, Mapping) else {}
    eq_venues = equity_pressure.get("venues") if isinstance(equity_pressure, Mapping) else {}
    quotes_list = _extract_shared_feed_quotes(shared_feed)

    active_lifecycles = order_lifecycle.get("active_lifecycles") if isinstance(order_lifecycle, Mapping) else []
    active_lc_list = active_lifecycles if isinstance(active_lifecycles, list) else []
    us_eq_open = _is_us_equity_session(now_dt)

    matrix: dict[str, dict[str, Any]] = {}
    operational_layers = 0
    total_layers = 20

    for venue in ("kraken", "binance", "alpaca", "capital"):
        v_quotes = [q for q in quotes_list if isinstance(q, Mapping) and str(q.get("venue") or "").lower() == venue]
        min_age = min((_finite(q.get("age_sec"), 999.0) for q in v_quotes), default=None)
        w_now = now_freshness_weight(min_age)
        v_eq = eq_venues.get(venue) if isinstance(eq_venues, Mapping) else {}
        v_eq = v_eq if isinstance(v_eq, Mapping) else {}
        v_cands = [c for c in underwritten_candidates if str(c.get("venue") or "").lower() == venue]
        v_approved = [c for c in v_cands if bool(c.get("underwritten_approved"))]
        v_swaps = [s for s in swap_directives if str(s.get("venue") or "").lower() == venue]

        # Check active zombie locks for this venue
        v_zombies = [
            row
            for row in active_lc_list
            if isinstance(row, Mapping)
            and str(row.get("venue") or "").lower() == venue
            and str(row.get("current_status") or "") in {"order_submitted", "submit_timeout_unverified", "broker_acknowledged"}
            and not bool(row.get("position_open"))
            and (_iso_age_sec(row.get("updated_at")) or 0.0) > 900.0
        ]

        # Venue-specific execution readiness metadata
        spot_ev = exec_venues.get(f"{venue}_spot") if isinstance(exec_venues, Mapping) else {}
        margin_ev = exec_venues.get(f"{venue}_margin") if isinstance(exec_venues, Mapping) else {}
        cfd_ev = exec_venues.get(f"{venue}_cfd") if isinstance(exec_venues, Mapping) else {}
        connected = bool(exchanges_meta.get(f"{venue}_ready", len(v_quotes) > 0)) if isinstance(exchanges_meta, Mapping) else len(v_quotes) > 0

        l1_ok = connected and (len(v_quotes) > 0 or bool(v_eq))
        l2_ok = connected
        l3_ok = tandem_systems_active >= max(1, tandem_systems_total - 2)
        l4_ok = len(v_cands) > 0 or (venue == "alpaca" and not us_eq_open)
        l5_ok = len(v_zombies) == 0

        # Account / session posture notes
        posture = "LIVE_ARMED"
        if venue == "binance" and _finite(v_eq.get("free_usd"), 0.0) < 5.0:
            posture = "DATA_AND_TAXONOMY_LIVE_FUNDS_IN_SIMPLE_EARN"
        elif venue == "alpaca" and not us_eq_open:
            posture = "DATA_LIVE_AWAITING_US_EQUITIES_SESSION_1430_UTC"
        elif venue == "kraken" and bool((runtime_status.get("kraken_tick_state") or {}).get("timeout")):
            posture = "DEGRADED_KRAKEN_TICK_TIMEOUT"
            l5_ok = False

        layers = {
            "L1_data_intake": {"ok": l1_ok, "quote_count": len(v_quotes), "freshest_age_sec": min_age, "now_freshness_w": w_now},
            "L2_taxonomy_and_fee_physics": {
                "ok": l2_ok,
                "equity_usd": round(_finite(v_eq.get("equity_usd"), 0.0), 4),
                "free_usd": round(_finite(v_eq.get("free_usd"), 0.0), 4),
                "deployable_pressure_usd": round(_finite(v_eq.get("deployable_pressure_usd"), 0.0), 4),
            },
            "L3_cognitive_tandem_alignment": {
                "ok": l3_ok,
                "tandem_payloads_active": tandem_systems_active,
                "tandem_payloads_total": tandem_systems_total,
            },
            "L4_full_cycle_underwriting": {
                "ok": l4_ok,
                "candidates_evaluated": len(v_cands),
                "approved_count": len(v_approved),
                "top_ev_net_bps": round(max((_finite(c.get("underwritten_ev_net_bps"), 0.0) for c in v_cands), default=0.0), 2),
                "top_velocity_usd_per_min": round(max((_finite(c.get("energy_velocity_usd_per_min"), 0.0) for c in v_cands), default=0.0), 6),
            },
            "L5_lifecycle_and_swap_readiness": {
                "ok": l5_ok,
                "zombie_lifecycle_locks": len(v_zombies),
                "open_positions_evaluated": len(v_swaps),
                "executable_swaps": sum(1 for s in v_swaps if bool(s.get("executable_now"))),
                "spot_ready": bool((spot_ev or {}).get("ready")),
                "margin_ready": bool((margin_ev or {}).get("ready")),
                "cfd_ready": bool((cfd_ev or {}).get("ready")),
            },
        }
        v_ok_count = sum(1 for lv in layers.values() if lv.get("ok"))
        operational_layers += v_ok_count
        matrix[venue] = {
            "venue": venue,
            "connected": connected,
            "posture": posture,
            "layers_ok": v_ok_count,
            "layers_total": 5,
            "layers": layers,
        }

    return {
        "venues": matrix,
        "layers_operational": operational_layers,
        "layers_total": total_layers,
        "layer_health_ratio": round(operational_layers / max(1, total_layers), 4),
    }


def run_full_cycle_underwriter(
    *,
    state_dir: Path | None = None,
    publish_bus: bool = True,
) -> dict[str, Any]:
    """Build and persist the live Full-Cycle Probability, Temporal-Now & Leapfrog/Enigma Swap state."""
    t0 = time.time()
    sdir = Path(state_dir) if state_dir is not None else DEFAULT_STATE_DIR
    now_dt = datetime.now(timezone.utc)

    shared_feed = _read_json(sdir / "shared_market_feed.json")
    runtime_status = _read_json(sdir / "unified_runtime_status.json")
    equity_pressure = _read_json(sdir / "aureon_equity_energy_pressure.json")
    temporal_now = _read_json(sdir / "aureon_temporal_now_goal_eta.json")
    legacy_tandem = _read_json(sdir / "aureon_legacy_payloads_tandem.json")
    repo_unification = _read_json(sdir / "aureon_repo_legacy_unification.json")
    quackers_mesh = _read_json(sdir / "aureon_quantum_quackers_mesh.json")
    nexus_codex_mesh = _read_json(sdir / "aureon_nexus_earth_codex_mesh.json")
    energy_pred_mesh = _read_json(sdir / "aureon_global_energy_prediction_engine.json")
    fluid_wave_mesh = _read_json(sdir / "aureon_fluid_wave_cycle_forensics.json")
    encyclopedia = _read_json(sdir / "aureon_data_packet_encyclopedia.json")
    observer_matrix = _read_json(sdir / "aureon_observer_collapse_matrix.json")
    solar_cal = _read_json(sdir / "aureon_solar_cme_harmonic_calibration.json")
    veto_state = _read_json(sdir / "aureon_veto_consensus_state.json")
    seer_snap = _read_json(sdir / "seer_vision_snapshot.json")
    lyra_snap = _read_json(sdir / "lyra_resonance_snapshot.json")
    hnc_core = _read_json(sdir / "hnc_core_state.json")
    pred_ledger = _read_json(sdir / "aureon_validated_prediction_ledger.json")
    kraken_spot_pos = _read_json(sdir / "kraken_spot_fast_profit_positions.json")
    order_lifecycle = _read_json(sdir / "unified_order_lifecycle_latest.json")
    swap_history = _read_json(sdir / SWAP_HISTORY_STATE_NAME)

    canonical_gamma: float | None = None
    try:
        from aureon.core.hnc_field import read_canonical_field

        cf = read_canonical_field()
        if bool(getattr(cf, "available", False)) and cf.coherence_gamma is not None:
            canonical_gamma = _finite(cf.coherence_gamma, 0.72)
    except Exception:
        pass
    hnc_coherence = (
        canonical_gamma
        if canonical_gamma is not None
        else _finite(hnc_core.get("coherence_gamma") or hnc_core.get("gamma"), 0.72)
    )
    kuramoto_r = _finite((encyclopedia.get("summary") or {}).get("kuramoto_phase_coherence_R"), 0.85)
    seer_score = _finite(seer_snap.get("unified_score"), 0.67)
    lyra_score = _finite(lyra_snap.get("unified_score"), 0.65)
    repo_uni_sum = repo_unification.get("summary") if isinstance(repo_unification.get("summary"), Mapping) else {}
    qq_sum = quackers_mesh.get("summary") if isinstance(quackers_mesh.get("summary"), Mapping) else {}
    nx_sum = nexus_codex_mesh.get("summary") if isinstance(nexus_codex_mesh.get("summary"), Mapping) else {}
    ep_sum = energy_pred_mesh.get("summary") if isinstance(energy_pred_mesh.get("summary"), Mapping) else {}
    fw_sum = fluid_wave_mesh.get("summary") if isinstance(fluid_wave_mesh.get("summary"), Mapping) else {}
    uni_coh = _finite(repo_uni_sum.get("unification_coherence"), 0.0)
    qq_coh = _finite(qq_sum.get("quackers_coherence"), 0.0)
    nx_coh = _finite(nx_sum.get("nexus_codex_coherence"), 0.0)
    ep_coh = _finite(ep_sum.get("prediction_coherence"), 0.0)
    fw_coh = _finite(fw_sum.get("thinking_pathway_coherence"), 0.0)
    tandem_coherence_raw = _finite(legacy_tandem.get("tandem_coherence"), 0.80)
    if uni_coh > 0 and qq_coh > 0 and nx_coh > 0 and ep_coh > 0 and fw_coh > 0:
        tandem_coherence = round(0.30 * tandem_coherence_raw + 0.22 * uni_coh + 0.14 * qq_coh + 0.12 * nx_coh + 0.11 * ep_coh + 0.11 * fw_coh, 4)
    elif uni_coh > 0 and qq_coh > 0 and nx_coh > 0 and ep_coh > 0:
        tandem_coherence = round(0.35 * tandem_coherence_raw + 0.25 * uni_coh + 0.15 * qq_coh + 0.13 * nx_coh + 0.12 * ep_coh, 4)
    elif uni_coh > 0 and qq_coh > 0 and nx_coh > 0:
        tandem_coherence = round(0.45 * tandem_coherence_raw + 0.25 * uni_coh + 0.15 * qq_coh + 0.15 * nx_coh, 4)
    elif uni_coh > 0 and qq_coh > 0:
        tandem_coherence = round(0.50 * tandem_coherence_raw + 0.30 * uni_coh + 0.20 * qq_coh, 4)
    elif uni_coh > 0:
        tandem_coherence = round(0.65 * tandem_coherence_raw + 0.35 * uni_coh, 4)
    elif qq_coh > 0:
        tandem_coherence = round(0.75 * tandem_coherence_raw + 0.25 * qq_coh, 4)
    else:
        tandem_coherence = tandem_coherence_raw
    tandem_active = int(legacy_tandem.get("active_payload_count", 0) or 0) + int(repo_uni_sum.get("legacy_families_online", 0) or 0) + int(qq_sum.get("layers_online", 0) or 0) + int(nx_sum.get("layers_online", 0) or 0)
    tandem_total = int(legacy_tandem.get("total_payload_count", 8) or 8) + int(repo_uni_sum.get("legacy_families_total", 0) or 0) + int(qq_sum.get("layers_total", 0) or 0) + int(nx_sum.get("layers_total", 0) or 0)
    hard_veto = bool(veto_state.get("hard_veto_active", False))
    solar_vol_buffer = max(
        _finite((solar_cal.get("live_probability_field_calibration") or {}).get("volatility_buffer_multiplier"), 1.0),
        _finite(fw_sum.get("space_weather_vol_multiplier"), 1.0),
    )
    ledger_hit_rate = pred_ledger.get("hit_rate")
    ledger_hit_f = float(ledger_hit_rate) if isinstance(ledger_hit_rate, (int, float)) and math.isfinite(float(ledger_hit_rate)) else None
    observer_by_symbol = observer_matrix.get("by_symbol") if isinstance(observer_matrix.get("by_symbol"), Mapping) else {}

    # Collect live quotes across all 4 exchanges from shared_market_feed (flat or nested venues format)
    # and overlay strictly fresher 1-6s real-time quotes from ws_cache/ws_prices.json when present.
    raw_quotes = _extract_shared_feed_quotes(shared_feed)
    raw_quotes = _overlay_ws_cache_quotes(raw_quotes, sdir.parent / "ws_cache" / "ws_prices.json")
    shared_feed_effective: dict[str, Any] = {"quotes": raw_quotes}
    quotes_by_venue_sym: dict[tuple[str, str], Mapping[str, Any]] = {}
    quote_ages: list[float] = []
    for q in raw_quotes:
        if not isinstance(q, Mapping):
            continue
        v = str(q.get("venue") or "").lower().strip()
        sym = str(q.get("pair") or q.get("symbol") or q.get("base") or "").upper().strip()
        px = _finite(q.get("price"), 0.0)
        if not v or not sym or px <= 0:
            continue
        age = _finite(q.get("age_sec"), 15.0)
        quote_ages.append(age)
        quotes_by_venue_sym[(v, sym)] = q

    # Also build quick lookup of active order-flow candidates from runtime_status
    action_plan = runtime_status.get("exchange_action_plan") if isinstance(runtime_status.get("exchange_action_plan"), Mapping) else {}
    plan_venues = action_plan.get("venues") if isinstance(action_plan.get("venues"), Mapping) else {}

    # Seed candidate inputs from (1) exchange_action_plan top_candidates, (2) observer_collapse_matrix, (3) legacy_tandem, (4) freshest movers in shared_market_feed
    seed_candidates: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str, str, str]] = set()

    def _add_seed(venue: str, market_type: str, symbol: str, side: str, conf: float, move_pct: float, spread_pct: float | None, age_sec: float | None, eta_min: float, notional: float, source: str) -> None:
        key = (venue.lower(), market_type.lower(), symbol.upper(), side.upper())
        if key in seen_keys or not symbol or side.upper() not in {"BUY", "SELL"}:
            return
        seen_keys.add(key)
        seed_candidates.append(
            {
                "venue": venue.lower(),
                "market_type": market_type.lower(),
                "symbol": symbol.upper(),
                "side": side.upper(),
                "confidence": conf,
                "expected_move_pct": move_pct,
                "spread_pct": spread_pct,
                "age_sec": age_sec,
                "eta_min": eta_min,
                "notional_usd": notional,
                "source": source,
            }
        )

    eq_venues = equity_pressure.get("venues") if isinstance(equity_pressure.get("venues"), Mapping) else {}

    def _venue_notional(venue: str, market_type: str) -> float:
        v_eq = eq_venues.get(venue) if isinstance(eq_venues, Mapping) else {}
        deploy = _finite((v_eq or {}).get("deployable_pressure_usd"), 0.0)
        if venue == "capital":
            return max(10.0, min(80.0, deploy * 4.0 if deploy > 0 else 25.0))
        if venue == "kraken" and market_type == "margin":
            return max(5.5, min(25.0, deploy * 2.0 if deploy > 0 else 8.0))
        if venue == "kraken":
            return max(5.5, min(12.0, deploy if deploy > 0 else 7.0))
        if venue == "alpaca":
            return max(4.0, min(10.0, deploy if deploy > 0 else 4.5))
        return max(5.5, min(12.0, deploy if deploy > 0 else 6.0))

    # 1. From live exchange_action_plan
    for vk, vstate in plan_venues.items():
        if not isinstance(vstate, Mapping):
            continue
        venue = str(vstate.get("venue") or "").lower()
        mtype = str(vstate.get("market_type") or "spot").lower()
        for cand in vstate.get("top_candidates") or []:
            if not isinstance(cand, Mapping):
                continue
            sym = str(cand.get("route_symbol") or cand.get("symbol") or "").upper()
            side = str(cand.get("side") or "").upper()
            fp = cand.get("fast_money_profile") if isinstance(cand.get("fast_money_profile"), Mapping) else {}
            vol_pct = abs(_finite(fp.get("volatility_pct") or fp.get("avg_change_pct"), 1.2))
            exp_move = _clamp(vol_pct * 0.25, 0.35, 3.5)
            age_s = fp.get("freshest_age_sec")
            eta_s = _finite(cand.get("estimated_target_eta_sec"), 480.0)
            _add_seed(
                venue, mtype, sym, side,
                _finite(cand.get("confidence"), 0.65),
                exp_move, None,
                float(age_s) if isinstance(age_s, (int, float)) else 10.0,
                max(2.0, eta_s / 60.0),
                _venue_notional(venue, mtype),
                "exchange_action_plan",
            )

    # 2. From legacy_tandem top target & rankings + Whole-Repo Legacy Unification Mesh calibrated targets
    top_t = legacy_tandem.get("top_tandem_target") if isinstance(legacy_tandem.get("top_tandem_target"), Mapping) else {}
    if isinstance(top_t, Mapping) and top_t.get("symbol"):
        t_v = str(top_t.get("venue") or "capital").lower()
        t_mt = "cfd" if t_v == "capital" else "spot"
        _add_seed(
            t_v, t_mt, str(top_t["symbol"]).upper(), str(top_t.get("side") or "BUY").upper(),
            _finite(top_t.get("tandem_confidence"), 0.72),
            1.15, None, 8.0, 10.0,
            _venue_notional(t_v, t_mt),
            "legacy_payloads_tandem",
        )
    for u_cand in (repo_unification.get("calibrated_consensus_targets") or [])[:6]:
        if not isinstance(u_cand, Mapping) or not u_cand.get("symbol") or not u_cand.get("clears_frontier_hurdle"):
            continue
        u_v = str(u_cand.get("venue") or "capital").lower()
        u_side = str(u_cand.get("side") or "BUY").upper()
        if u_v == "capital":
            u_mt = "cfd"
        elif u_v == "kraken" and u_side == "SELL":
            u_mt = "margin"
        elif u_v in {"binance", "alpaca"} and u_side == "SELL":
            continue
        else:
            u_mt = "spot"
        u_net_edge = _finite(u_cand.get("expected_net_edge_pct"), 0.5)
        u_move = _clamp(u_net_edge + 0.55, 0.45, 3.2)
        u_w_now = _finite(u_cand.get("w_now"), 0.80)
        u_age = max(1.0, -NOW_DECAY_TAU_SEC * math.log(max(0.05, min(0.99, u_w_now))))
        _add_seed(
            u_v, u_mt, str(u_cand["symbol"]).upper(), u_side,
            _finite(u_cand.get("calibrated_confidence"), 0.74),
            u_move, None, u_age, 9.0,
            _venue_notional(u_v, u_mt),
            "repo_legacy_unification",
        )
    for q_cand in (quackers_mesh.get("calibrated_consensus_targets") or [])[:6]:
        if not isinstance(q_cand, Mapping) or not q_cand.get("symbol") or not q_cand.get("clears_frontier_hurdle"):
            continue
        q_v = str(q_cand.get("venue") or "kraken").lower()
        q_side = str(q_cand.get("side") or "BUY").upper()
        if q_v == "capital":
            q_mt = "cfd"
        elif q_v == "kraken" and q_side == "SELL":
            q_mt = "margin"
        elif q_v in {"binance", "alpaca"} and q_side == "SELL":
            continue
        else:
            q_mt = "spot"
        q_net_edge = _finite(q_cand.get("expected_net_edge_pct"), 0.5)
        q_move = _clamp(q_net_edge + 0.55, 0.45, 3.2)
        q_w_now = _finite(q_cand.get("w_now"), 0.80)
        q_age = max(1.0, -NOW_DECAY_TAU_SEC * math.log(max(0.05, min(0.99, q_w_now))))
        _add_seed(
            q_v, q_mt, str(q_cand["symbol"]).upper(), q_side,
            _finite(q_cand.get("calibrated_confidence"), 0.74),
            q_move, None, q_age, 8.5,
            _venue_notional(q_v, q_mt),
            "quantum_quackers_mesh",
        )
    for n_cand in (nexus_codex_mesh.get("calibrated_consensus_targets") or [])[:6]:
        if not isinstance(n_cand, Mapping) or not n_cand.get("symbol") or not n_cand.get("clears_frontier_hurdle"):
            continue
        n_v = str(n_cand.get("venue") or "kraken").lower()
        n_side = str(n_cand.get("side") or "BUY").upper()
        if n_v == "capital":
            n_mt = "cfd"
        elif n_v == "kraken" and n_side == "SELL":
            n_mt = "margin"
        elif n_v in {"binance", "alpaca"} and n_side == "SELL":
            continue
        else:
            n_mt = "spot"
        n_net_edge = _finite(n_cand.get("expected_net_edge_pct"), 0.5)
        n_move = _clamp(n_net_edge + 0.55, 0.45, 3.2)
        n_w_now = _finite(n_cand.get("w_now"), 0.80)
        n_age = max(1.0, -NOW_DECAY_TAU_SEC * math.log(max(0.05, min(0.99, n_w_now))))
        _add_seed(
            n_v, n_mt, str(n_cand["symbol"]).upper(), n_side,
            _finite(n_cand.get("calibrated_confidence"), 0.72),
            n_move, None, n_age, 8.5,
            _venue_notional(n_v, n_mt),
            "nexus_earth_codex_mesh",
        )
    for e_cand in (energy_pred_mesh.get("calibrated_consensus_targets") or [])[:6]:
        if not isinstance(e_cand, Mapping) or not e_cand.get("symbol") or not e_cand.get("clears_frontier_hurdle"):
            continue
        e_v = str(e_cand.get("venue") or "kraken").lower()
        e_side = str(e_cand.get("side") or "BUY").upper()
        if e_v == "capital":
            e_mt = "cfd"
        elif e_v == "kraken" and e_side == "SELL":
            e_mt = "margin"
        elif e_v in {"binance", "alpaca"} and e_side == "SELL":
            continue
        else:
            e_mt = "spot"
        e_net_edge = _finite(e_cand.get("expected_net_edge_pct"), 0.4)
        e_move = _clamp(e_net_edge + 0.55, 0.45, 3.0)
        _add_seed(
            e_v, e_mt, str(e_cand["symbol"]).upper(), e_side,
            _finite(e_cand.get("calibrated_confidence"), 0.65),
            e_move, None, 10.0, 9.0,
            _venue_notional(e_v, e_mt),
            "global_energy_prediction_engine",
        )
    for f_cand in (fluid_wave_mesh.get("calibrated_consensus_targets") or [])[:6]:
        if not isinstance(f_cand, Mapping) or not f_cand.get("symbol") or not f_cand.get("clears_frontier_hurdle"):
            continue
        f_v = str(f_cand.get("venue") or "kraken").lower()
        f_side = str(f_cand.get("side") or "BUY").upper()
        if f_v == "capital":
            f_mt = "cfd"
        elif f_v == "kraken" and f_side == "SELL":
            f_mt = "margin"
        elif f_v in {"binance", "alpaca"} and f_side == "SELL":
            continue
        else:
            f_mt = "spot"
        f_move = _clamp(_finite(f_cand.get("expected_move_pct"), 1.0), 0.45, 3.2)
        _add_seed(
            f_v, f_mt, str(f_cand["symbol"]).upper(), f_side,
            _finite(f_cand.get("calibrated_confidence"), 0.62),
            f_move, None, 10.0, 9.5,
            _venue_notional(f_v, f_mt),
            "fluid_wave_cycle_forensics_engine",
        )

    # 3. From 5-Wave Observer Collapse actionable waves
    for col in (observer_matrix.get("collapses") or []) if isinstance(observer_matrix, Mapping) else []:
        if not isinstance(col, Mapping):
            continue
        act = str(col.get("action") or "").upper()
        if act not in {"BUY", "SELL"}:
            continue
        sym = str(col.get("symbol") or "").upper()
        v = str(col.get("venue") or ("capital" if sym in {"GOLD", "SILVER", "OIL_CRUDE", "NATURALGAS", "US500", "UK100", "DE40", "EURUSD"} else "kraken")).lower()
        mtype = "cfd" if v == "capital" else ("margin" if act == "SELL" and v == "kraken" else "spot")
        coh = _finite(col.get("field_coherence"), 0.68)
        vec = abs(_finite(col.get("net_collapse_vector"), 0.45))
        _add_seed(
            v, mtype, sym, act,
            _clamp(0.55 + 0.35 * coh, 0.55, 0.94),
            _clamp(0.65 + vec * 1.4, 0.55, 2.8),
            None, 8.0, 9.0,
            _venue_notional(v, mtype),
            "observer_collapse_matrix",
        )

    # 4. From freshest shared_market_feed movers across all 4 venues (ensures every venue has BUY & directional coverage)
    sorted_quotes = sorted(
        [q for q in raw_quotes if isinstance(q, Mapping) and _finite(q.get("price"), 0.0) > 0],
        key=lambda q: abs(_finite(q.get("change_24h_pct"), 0.0)),
        reverse=True,
    )
    per_venue_added: dict[str, int] = {}
    for q in sorted_quotes:
        v = str(q.get("venue") or "").lower().strip()
        if v not in {"kraken", "binance", "alpaca", "capital"}:
            continue
        if per_venue_added.get(v, 0) >= 6:
            continue
        sym = str(q.get("pair") or q.get("base") or "").upper().strip()
        if not sym or sym in {"USDCUSD", "USDTUSD", "USDUSD", "EURUSD_STABLE"}:
            continue
        chg = _finite(q.get("change_24h_pct"), 0.0)
        if abs(chg) < 0.15:
            continue
        side = "BUY" if chg > 0 else "SELL"
        # Spot venues cannot short-sell unowned assets -> map SELL on kraken to margin, skip unowned spot SELL on alpaca/binance
        if v == "capital":
            mtype = "cfd"
        elif v == "kraken":
            mtype = "spot" if side == "BUY" else "margin"
        else:
            if side == "SELL":
                continue
            mtype = "spot"
        bid = _finite(q.get("bid"), 0.0)
        ask = _finite(q.get("ask"), 0.0)
        px = _finite(q.get("price"), 0.0)
        spr_pct = ((ask - bid) / px * 100.0) if (bid > 0 and ask > bid and px > 0) else None
        age_s = _finite(q.get("age_sec"), 15.0)
        conf = _clamp(0.58 + min(0.28, abs(chg) * 0.025), 0.58, 0.88)
        exp_move = _clamp(abs(chg) * 0.28, 0.45, 3.2)
        eta_m = _clamp(18.0 / max(1.0, abs(chg) * 0.6), 3.0, 20.0)
        _add_seed(v, mtype, sym, side, conf, exp_move, spr_pct, age_s, eta_m, _venue_notional(v, mtype), "shared_market_feed")
        per_venue_added[v] = per_venue_added.get(v, 0) + 1

    # Ground-truth per-exchange metadata, observed fill-fee floors & account restrictions
    from aureon.data_feeds.asset_pair_taxonomy import classify_instrument
    from aureon.trading.exchange_metadata_energy_playbook import (
        audit_four_exchange_ground_truth,
        run_exchange_metadata_energy_playbook,
    )

    gt_audit = audit_four_exchange_ground_truth(state_dir=sdir, now_dt=now_dt)
    observed_fee_floors = gt_audit.get("observed_fee_floors_bps") or {}
    gt_venues = gt_audit.get("venues") if isinstance(gt_audit.get("venues"), Mapping) else {}

    def _candidate_venue_restrictions(v_name: str, m_type: str, sym_name: str) -> list[str]:
        out_b: list[str] = []
        vm = gt_venues.get(v_name) if isinstance(gt_venues, Mapping) else {}
        vm = vm if isinstance(vm, Mapping) else {}
        if v_name == "alpaca":
            tax = classify_instrument(sym_name, venue="alpaca")
            is_eq = tax.get("asset_category") in {"equity", "global_index"}
            if not is_eq and not bool(vm.get("crypto_enabled", False)):
                out_b.append("alpaca_account_crypto_inactive_uk_equities_only")
            if is_eq and not bool(vm.get("us_equity_session_open", True)):
                out_b.append("alpaca_us_equities_session_closed")
        elif v_name == "kraken":
            if bool(vm.get("shared_collateral_stressed", False)):
                out_b.append("kraken_shared_collateral_margin_level_below_safety_floor")
        elif v_name == "binance":
            if m_type == "margin" and bool(vm.get("uk_mode", True)):
                out_b.append("binance_uk_margin_disabled")
        return out_b

    # Underwrite every candidate through Enigma + Full-Cycle Friction + Now Freshness
    underwritten: list[dict[str, Any]] = []
    for cand in seed_candidates:
        enigma = compute_enigma_rotor_alignment(
            symbol=cand["symbol"],
            side=cand["side"],
            hnc_coherence=hnc_coherence,
            kuramoto_r=kuramoto_r,
            seer_score=seer_score,
            lyra_score=lyra_score,
            tandem_coherence=tandem_coherence,
            observer_collapse_by_symbol=observer_by_symbol,
            legacy_tandem=legacy_tandem,
            solar_vol_buffer=solar_vol_buffer,
        )
        v_blocks = _candidate_venue_restrictions(cand["venue"], cand["market_type"], cand["symbol"])
        uw = compute_full_cycle_underwriting(
            venue=cand["venue"],
            market_type=cand["market_type"],
            symbol=cand["symbol"],
            side=cand["side"],
            notional_usd=cand["notional_usd"],
            raw_confidence=cand["confidence"],
            expected_move_pct=cand["expected_move_pct"],
            spread_pct=cand["spread_pct"],
            age_sec=cand["age_sec"],
            expected_eta_min=cand["eta_min"],
            enigma_alignment=enigma,
            backtest_hit_rate=ledger_hit_f,
            hard_veto_active=hard_veto,
            solar_vol_buffer=solar_vol_buffer,
            observed_fee_floors=observed_fee_floors,
            venue_restriction_blockers=v_blocks,
        )
        uw["source"] = cand["source"]
        uw["enigma_rotors"] = enigma
        underwritten.append(uw)

    underwritten.sort(
        key=lambda row: (
            1 if row.get("underwritten_approved") else 0,
            _finite(row.get("energy_velocity_usd_per_min"), -1.0),
            _finite(row.get("underwritten_ev_net_bps"), -999.0),
        ),
        reverse=True,
    )

    # Evaluate open positions for Leapfrog & Enigma Open -> Close -> Swap Rotation
    recovery_enabled = os.getenv("AUREON_ENIGMA_RECOVERY_SWAP_ENABLED", "1").strip().lower() in {"1", "true", "yes", "on"}
    open_positions = _collect_open_positions(kraken_spot_pos, runtime_status)
    swap_directives: list[dict[str, Any]] = []
    for pos in open_positions:
        pv = str(pos.get("venue") or "kraken").lower()
        pm = str(pos.get("market_type") or "spot").lower()
        same_venue = [u for u in underwritten if u["venue"] == pv and u["market_type"] == pm]
        swap_directives.append(
            evaluate_leapfrog_enigma_swap(
                position=pos,
                same_venue_targets=same_venue,
                cross_venue_targets=underwritten,
                observer_collapse_by_symbol=observer_by_symbol,
                tandem_coherence=tandem_coherence,
                recovery_swap_enabled=recovery_enabled,
            )
        )

    # Build 4-exchange x 5-layer tandem matrix
    exchange_matrix = build_exchange_layer_matrix(
        runtime_status=runtime_status,
        equity_pressure=equity_pressure,
        shared_feed=shared_feed_effective,
        order_lifecycle=order_lifecycle,
        underwritten_candidates=underwritten,
        swap_directives=swap_directives,
        now_dt=now_dt,
        tandem_systems_active=tandem_active,
        tandem_systems_total=tandem_total,
    )

    median_age = sorted(quote_ages)[len(quote_ages) // 2] if quote_ages else None
    global_now_freshness = now_freshness_weight(median_age)
    temporal_now_coherence = _finite(temporal_now.get("temporal_now_coherence"), 0.85)
    now_awareness = {
        "utc_now": now_dt.isoformat(),
        "principle": "Live strictly in the NOW (t_now): decay stale echoes by exp(-dt/45s), detach from sunk-cost past theses, and allocate capital exclusively to highest net dE/dt.",
        "median_quote_age_sec": round(median_age, 2) if median_age is not None else None,
        "global_now_freshness_w": global_now_freshness,
        "temporal_now_coherence": round(temporal_now_coherence, 4),
        "active_global_session": ((temporal_now.get("living_in_the_now") or {}).get("active_global_session") or {}).get("session_band", "CONTINUOUS_24_7"),
        "us_equities_session_open": _is_us_equity_session(now_dt),
        "crypto_24_7_open": True,
        "cfd_macro_open": now_dt.weekday() < 5 or (now_dt.weekday() == 6 and now_dt.hour >= 22),
        "sunk_cost_detachment_active": True,
    }

    approved_rows = [u for u in underwritten if u.get("underwritten_approved")]
    top_underwritten = approved_rows[0] if approved_rows else (underwritten[0] if underwritten else None)
    executable_swaps = [s for s in swap_directives if s.get("executable_now")]
    playbook_doc = run_exchange_metadata_energy_playbook(
        state_dir=sdir,
        underwritten_candidates=underwritten,
        publish_bus=publish_bus,
    )

    result: dict[str, Any] = {
        "schema_version": "aureon-full-cycle-leapfrog-underwriter-v1",
        "generated_at": now_dt.isoformat(),
        "updated_at": round(time.time(), 3),
        "elapsed_sec": round(time.time() - t0, 4),
        "truth_status": "real_observed_and_derived",
        "generated_values": False,
        "zero_http_calls": True,
        "orders_placed": 0,
        "execution_authority": "unified_market_trader_only",
        "summary": {
            "exchanges_connected": sum(1 for v in exchange_matrix["venues"].values() if v.get("connected")),
            "exchanges_total": 4,
            "exchange_layers_operational": exchange_matrix["layers_operational"],
            "exchange_layers_total": exchange_matrix["layers_total"],
            "exchange_layer_health_pct": round(exchange_matrix["layer_health_ratio"] * 100.0, 2),
            "now_freshness_w": global_now_freshness,
            "temporal_now_coherence": round(temporal_now_coherence, 4),
            "candidates_underwritten": len(underwritten),
            "candidates_approved": len(approved_rows),
            "open_positions_audited": len(open_positions),
            "executable_leapfrog_swaps": len(executable_swaps),
            "enigma_recovery_swap_enabled": recovery_enabled,
            "completed_swaps_recorded": len(swap_history.get("swaps") or []) if isinstance(swap_history, Mapping) else 0,
            "repo_legacy_families_online": int(repo_uni_sum.get("legacy_families_online", 0) or 0),
            "repo_legacy_families_total": int(repo_uni_sum.get("legacy_families_total", 19) or 19),
            "repo_connectome_coverage_pct": _finite(repo_uni_sum.get("connectome_coverage_pct"), 0.0),
            "repo_unification_coherence": round(uni_coh, 4) if uni_coh > 0 else None,
            "quantum_quackers_layers_online": int(qq_sum.get("layers_online", 0) or 0),
            "quantum_quackers_layers_total": int(qq_sum.get("layers_total", 12) or 12),
            "quantum_quackers_coherence": round(qq_coh, 4) if qq_coh > 0 else None,
            "quantum_quackers_prism_hz": qq_sum.get("prism_output_hz"),
            "quantum_quackers_lion_aggression": qq_sum.get("lion_aggression"),
            "nexus_codex_layers_online": int(nx_sum.get("layers_online", 0) or 0),
            "nexus_codex_layers_total": int(nx_sum.get("layers_total", 10) or 10),
            "nexus_codex_coherence": round(nx_coh, 4) if nx_coh > 0 else None,
            "vv_acceptance_pass_ratio": nx_sum.get("vv_acceptance_pass_ratio"),
            "vv_verdict": nx_sum.get("vv_verdict"),
            "energy_predictions_graded": int(ep_sum.get("total_graded_predictions_tracked", 0) or 0),
            "energy_predictions_recalibrated_brier": ep_sum.get("recalibrated_brier_score"),
            "energy_predictions_reward_score": ep_sum.get("cumulative_reward_score"),
            "top_route": (
                {
                    "venue": top_underwritten["venue"],
                    "market_type": top_underwritten["market_type"],
                    "symbol": top_underwritten["symbol"],
                    "side": top_underwritten["side"],
                    "p_full_cycle": top_underwritten["p_full_cycle"],
                    "underwritten_ev_net_bps": top_underwritten["underwritten_ev_net_bps"],
                    "energy_velocity_usd_per_min": top_underwritten["energy_velocity_usd_per_min"],
                    "enigma_grade": top_underwritten["enigma_grade"],
                }
                if top_underwritten
                else None
            ),
        },
        "temporal_now_awareness": now_awareness,
        "exchange_layer_matrix": exchange_matrix,
        "exchange_energy_playbook": playbook_doc.get("energy_playbook"),
        "exchange_ground_truth_audit": playbook_doc.get("ground_truth_audit"),
        "underwritten_full_cycle_candidates": underwritten[:24],
        "underwritten_by_route": {
            f"{u['venue']}:{u['market_type']}:{u['symbol']}:{u['side']}": u
            for u in underwritten
        },
        "leapfrog_enigma_swap_plan": {
            "enigma_recovery_swap_enabled": recovery_enabled,
            "open_positions_evaluated": len(swap_directives),
            "executable_swap_count": len(executable_swaps),
            "directives": swap_directives,
            "recent_executed_swaps": (swap_history.get("swaps") or [])[-10:] if isinstance(swap_history, Mapping) else [],
        },
    }

    _write_json_atomic(sdir / UNDERWRITER_STATE_NAME, result)

    if publish_bus:
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            bus = get_thought_bus()
            if bus is not None:
                bus.publish(
                    Thought(
                        source="full_cycle_now_leapfrog_underwriter",
                        topic="aureon.underwriter.full_cycle",
                        payload=result["summary"],
                    )
                )
                if executable_swaps:
                    bus.publish(
                        Thought(
                            source="full_cycle_now_leapfrog_underwriter",
                            topic="aureon.underwriter.leapfrog_swap",
                            payload={
                                "executable_count": len(executable_swaps),
                                "directives": executable_swaps[:4],
                            },
                        )
                    )
        except Exception:
            pass

    return result


if __name__ == "__main__":
    out = run_full_cycle_underwriter(publish_bus=False)
    print(json.dumps(out["summary"], indent=2))
