"""Organism-Wide Equity Energy-Pressure & Probability-Matrix Dynamic Capability Engine.

Models the real provider-observed capital (money/equity) across all connected
exchanges (Kraken Spot/Margin, Capital.com CFD, Alpaca, Binance) as **deployable
energy pressure** that the organism can dynamically concentrate and leverage to
capture net-positive market energy faster — strictly gated by the unified
probability matrix, capture velocity (ETA), exchange fee/spread hurdles, and
hard survival/margin safety floors.

Guarantees:
  - ZERO outbound exchange HTTP requests (reads local runtime & state snapshots).
  - ZERO direct broker order mutations (`orders_placed = 0`).
  - ZERO fabricated balances or synthetic fill history (`generated_values = False`).
  - High capital risk / surge / apex leverage NEVER unlocks unless the
    probability matrix explicitly approves the trade (`probability_approved=True`)
    and projected margin / survival reserves remain strictly protected.
"""

from __future__ import annotations

import json
import math
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
ENERGY_PRESSURE_STATE_PATH = STATE_DIR / "aureon_equity_energy_pressure.json"
ENERGY_PRESSURE_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / "aureon_equity_energy_pressure.json"
SCHEMA_VERSION = "aureon-equity-energy-pressure-v1"

# Target horizon anchor: £1,000,000 GBP by 6 March 2027 (UTC)
GOAL_TARGET_GBP = 1_000_000.0
GOAL_DEADLINE_UTC = datetime(2027, 3, 6, 0, 0, 0, tzinfo=timezone.utc)
GBP_TO_USD_DEFAULT = 1.27

# Hard category leverage caps (identical philosophy to DynamicMarginSizer)
CATEGORY_MAX_LEVERAGE: Dict[str, int] = {
    "stablecoin": 1,
    "memecoin": 2,
    "equity": 2,
    "crypto_altcoin": 3,
    "crypto_gaming_nft": 3,
    "crypto_l1_l2": 3,
    "crypto_defi_rwa": 3,
    "crypto_ai_depin": 3,
    "tokenized_precious_metal": 3,
    "crypto_major": 5,
    "crypto": 5,
    "commodity": 5,
    "fiat_currency": 5,
    "global_index": 5,
}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_iso() -> str:
    return _utc_now().isoformat()


def _finite(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _read_json(path: Path) -> Dict[str, Any]:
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
    encoded = json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n"
    tmp.write_text(encoded, encoding="utf-8")
    last_err: Optional[Exception] = None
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


@dataclass(frozen=True)
class DynamicCapabilityDecision:
    """Probability-matrix-gated dynamic capital pressure & leverage allocation."""

    tier: str  # BLOCKED | CONSERVATIVE | STANDARD | PRESSURE_SURGE | APEX_CONVICTION
    probability_approved: bool
    net_profit_probability: float
    calibrated_probability: float
    cost_efficiency_ratio: float
    capture_speed_score: float
    kelly_fraction: float
    capital_risk_fraction: float
    sizing_multiplier: float
    recommended_leverage: int
    entry_min_margin_pct: float
    dynamic_max_quote_usd: float
    venue_deployable_usd: float
    goal_urgency_multiplier: float
    boldness_multiplier: float
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tier": self.tier,
            "probability_approved": self.probability_approved,
            "net_profit_probability": round(self.net_profit_probability, 4),
            "calibrated_probability": round(self.calibrated_probability, 4),
            "cost_efficiency_ratio": round(self.cost_efficiency_ratio, 4),
            "capture_speed_score": round(self.capture_speed_score, 4),
            "kelly_fraction": round(self.kelly_fraction, 4),
            "capital_risk_fraction": round(self.capital_risk_fraction, 4),
            "sizing_multiplier": round(self.sizing_multiplier, 4),
            "recommended_leverage": int(self.recommended_leverage),
            "entry_min_margin_pct": round(self.entry_min_margin_pct, 1),
            "dynamic_max_quote_usd": round(self.dynamic_max_quote_usd, 2),
            "venue_deployable_usd": round(self.venue_deployable_usd, 2),
            "goal_urgency_multiplier": round(self.goal_urgency_multiplier, 4),
            "boldness_multiplier": round(self.boldness_multiplier, 4),
            "reason": self.reason,
        }


def compute_capture_speed_score(
    *,
    estimated_target_eta_sec: Optional[float] = None,
    fast_money_score: Optional[float] = None,
    profit_velocity_score: Optional[float] = None,
) -> float:
    """Score how rapidly a setup can capture net energy (1.0 = ultra-fast scalp)."""
    eta = _finite(estimated_target_eta_sec, 0.0)
    if eta <= 0.0:
        eta_component = 0.50
    elif eta <= 45.0:
        eta_component = 1.00
    elif eta <= 120.0:
        eta_component = 0.85
    elif eta <= 300.0:
        eta_component = 0.68
    elif eta <= 900.0:
        eta_component = 0.48
    else:
        eta_component = 0.25

    fm = _clamp(_finite(fast_money_score, 0.50), 0.0, 1.0) if fast_money_score is not None else eta_component
    pv = _clamp(_finite(profit_velocity_score, 0.50), 0.0, 1.0) if profit_velocity_score is not None else eta_component
    return round(_clamp(0.45 * eta_component + 0.35 * fm + 0.20 * pv, 0.0, 1.0), 4)


def evaluate_probability_gated_capability(
    *,
    venue: str,
    market_type: str,
    venue_equity_usd: float,
    venue_free_usd: float,
    venue_reserve_usd: float = 0.0,
    probability_approved: bool = False,
    calibrated_probability: float = 0.50,
    net_profit_probability: float = 0.50,
    cost_efficiency_ratio: float = 1.0,
    estimated_target_eta_sec: Optional[float] = None,
    fast_money_score: Optional[float] = None,
    profit_velocity_score: Optional[float] = None,
    backtest_smoothed_score: float = 0.50,
    boldness_multiplier: float = 1.0,
    goal_urgency_multiplier: float = 1.0,
    energy_flow_aligned: Optional[bool] = None,
    asset_category: str = "crypto_major",
    pair_archetype: str = "crypto_major_pair",
    exchange_max_leverage: int = 2,
    min_trade_usd: float = 5.0,
    env_max_quote_usd: Optional[float] = None,
) -> DynamicCapabilityDecision:
    """Map real venue equity + probability-matrix conviction + speed into a
    risk-bounded dynamic capital pressure and leverage decision.

    Core rule:
      Higher capital risk / faster energy capture is unlocked ONLY when the
      probability matrix approves the trade (`probability_approved=True`) AND
      expected move cleanly clears round-trip cost hurdles.
    """
    cat_key = str(asset_category or "crypto_major").strip().lower()
    arch_key = str(pair_archetype or "crypto_major_pair").strip().lower()
    mkt_key = str(market_type or "spot").strip().lower()

    equity = max(0.0, _finite(venue_equity_usd, 0.0))
    free = max(0.0, _finite(venue_free_usd, 0.0))
    reserve = max(0.0, _finite(venue_reserve_usd, 0.0))
    deployable = max(0.0, free - reserve)

    p_cal = _clamp(_finite(calibrated_probability, 0.50), 0.01, 0.96)
    p_net = _clamp(_finite(net_profit_probability, p_cal), 0.01, 0.95)
    cost_eff = max(0.0, _finite(cost_efficiency_ratio, 1.0))
    bt_score = _clamp(_finite(backtest_smoothed_score, 0.50), 0.15, 0.90)
    bold = _clamp(_finite(boldness_multiplier, 1.0), 0.75, 1.25)
    urgency = _clamp(_finite(goal_urgency_multiplier, 1.0), 0.90, 1.35)
    speed = compute_capture_speed_score(
        estimated_target_eta_sec=estimated_target_eta_sec,
        fast_money_score=fast_money_score,
        profit_velocity_score=profit_velocity_score,
    )

    # Blend empirical backtest reliability mildly into effective win probability
    p_eff = _clamp(p_net * 0.85 + bt_score * 0.15, 0.01, 0.95)

    if arch_key == "stable_peg_pair" or cat_key == "stablecoin":
        return DynamicCapabilityDecision(
            tier="BLOCKED",
            probability_approved=False,
            net_profit_probability=p_net,
            calibrated_probability=p_cal,
            cost_efficiency_ratio=cost_eff,
            capture_speed_score=speed,
            kelly_fraction=0.0,
            capital_risk_fraction=0.0,
            sizing_multiplier=0.0,
            recommended_leverage=1,
            entry_min_margin_pct=260.0,
            dynamic_max_quote_usd=0.0,
            venue_deployable_usd=deployable,
            goal_urgency_multiplier=urgency,
            boldness_multiplier=bold,
            reason="stable_peg_non_directional_excluded",
        )

    # Bounded fractional Kelly edge: f* = (p*b - q) / b, damped to half-Kelly
    payoff_ratio = max(0.55, min(3.5, cost_eff - 0.25))
    raw_kelly = max(0.0, (p_eff * payoff_ratio - (1.0 - p_eff)) / payoff_ratio)
    kelly_half = _clamp(raw_kelly * 0.50, 0.0, 0.45)

    cat_lev_cap = CATEGORY_MAX_LEVERAGE.get(cat_key, 3)
    ex_lev_cap = max(1, int(exchange_max_leverage or 1))
    hard_lev_cap = max(1, min(cat_lev_cap, ex_lev_cap))
    is_small_account = equity <= 150.0
    opposed_flow = energy_flow_aligned is False

    # Probability-matrix-gated capability tiers
    if not probability_approved or p_net < 0.48 or cost_eff < 1.0:
        tier = "CONSERVATIVE"
        base_frac = 0.28 if is_small_account else 0.18
        risk_frac = _clamp(base_frac * (0.75 + p_eff * 0.35) * min(1.0, bold), 0.15, 0.35)
        sizing_mult = _clamp(0.65 + p_eff * 0.35, 0.60, 0.92)
        rec_lev = min(2, hard_lev_cap) if mkt_key == "margin" else 1
        margin_floor = 260.0
        reason = "probability_matrix_unapproved_or_marginal_conserve_energy"
    elif p_net >= 0.74 and cost_eff >= 1.65 and speed >= 0.68 and not opposed_flow:
        tier = "APEX_CONVICTION"
        base_frac = (0.72 if is_small_account else 0.42) + kelly_half * (0.45 if is_small_account else 0.55)
        risk_frac = _clamp(base_frac * bold * (0.92 + 0.12 * urgency), 0.50, 0.90 if is_small_account else 0.65)
        sizing_mult = _clamp((1.45 + kelly_half * 0.90) * bold * (0.95 + 0.08 * urgency), 1.45, 1.90)
        rec_lev = min(5, hard_lev_cap) if mkt_key == "margin" else 1
        margin_floor = 200.0
        reason = "probability_matrix_apex_fast_capture_unlock"
    elif p_net >= 0.62 and cost_eff >= 1.25 and speed >= 0.52 and not opposed_flow:
        tier = "PRESSURE_SURGE"
        base_frac = (0.56 if is_small_account else 0.32) + kelly_half * (0.45 if is_small_account else 0.50)
        risk_frac = _clamp(base_frac * bold * (0.94 + 0.10 * urgency), 0.40, 0.78 if is_small_account else 0.55)
        sizing_mult = _clamp((1.20 + kelly_half * 0.75) * bold * (0.96 + 0.06 * urgency), 1.18, 1.60)
        rec_lev = min(4, hard_lev_cap) if mkt_key == "margin" else 1
        margin_floor = 225.0
        reason = "probability_matrix_surge_fast_capture_approved"
    else:
        tier = "STANDARD"
        base_frac = (0.40 if is_small_account else 0.24) + kelly_half * 0.35
        risk_frac = _clamp(base_frac * bold, 0.25, 0.58 if is_small_account else 0.42)
        sizing_mult = _clamp((0.95 + kelly_half * 0.55) * bold, 0.90, 1.22)
        rec_lev = min(3 if p_net >= 0.56 else 2, hard_lev_cap) if mkt_key == "margin" else 1
        margin_floor = 250.0
        reason = "probability_matrix_standard_approved"

    # Dynamic equity-proportional max quote (scales automatically as real equity grows!)
    floor_usd = max(1.0, _finite(min_trade_usd, 5.0))
    equity_based_cap = deployable * risk_frac
    if tier in {"PRESSURE_SURGE", "APEX_CONVICTION"}:
        # Allow probability-approved fast setups to scale beyond static micro env ceilings
        # while strictly respecting real venue deployable cash after reserve!
        dynamic_max_quote = max(floor_usd, min(deployable, max(equity_based_cap, _finite(env_max_quote_usd, floor_usd))))
    else:
        env_cap = _finite(env_max_quote_usd, 0.0)
        if env_cap > 0.0 and is_small_account:
            dynamic_max_quote = max(floor_usd, min(deployable, max(equity_based_cap, min(env_cap, deployable * 0.55))))
        else:
            dynamic_max_quote = max(floor_usd, min(deployable, equity_based_cap))

    if deployable < floor_usd:
        dynamic_max_quote = deployable

    return DynamicCapabilityDecision(
        tier=tier,
        probability_approved=bool(probability_approved),
        net_profit_probability=p_net,
        calibrated_probability=p_cal,
        cost_efficiency_ratio=cost_eff,
        capture_speed_score=speed,
        kelly_fraction=kelly_half,
        capital_risk_fraction=risk_frac,
        sizing_multiplier=sizing_mult,
        recommended_leverage=rec_lev,
        entry_min_margin_pct=margin_floor,
        dynamic_max_quote_usd=dynamic_max_quote,
        venue_deployable_usd=deployable,
        goal_urgency_multiplier=urgency,
        boldness_multiplier=bold,
        reason=reason,
    )


def compute_organism_energy_pressure(
    *,
    root: Optional[Path] = None,
    gbp_to_usd: float = GBP_TO_USD_DEFAULT,
    persist: bool = True,
) -> Dict[str, Any]:
    """Synthesize the organism-wide equity/energy pressure snapshot across all 4 venues.

    Reads real live balances from `state/unified_runtime_status.json`,
    `state/capital_monitor.json`, `state/compound_king_state.json`,
    `state/aureon_temporal_now_goal_eta.json`, `state/aureon_emotional_cognitive_state.json`,
    `state/unified_probability_backtest.json`, and `state/global_energy_flow.json`.
    """
    base = (root or REPO_ROOT).resolve()
    sdir = base / "state"
    now = time.time()
    now_iso = _utc_iso()

    rt = _read_json(sdir / "unified_runtime_status.json")
    combined = rt.get("combined") if isinstance(rt.get("combined"), Mapping) else {}
    pbal = combined.get("portfolio_balances") if isinstance(combined.get("portfolio_balances"), Mapping) else {}
    cap_mon = _read_json(sdir / "capital_monitor.json")
    king = _read_json(sdir / "compound_king_state.json")
    tnow = _read_json(sdir / "aureon_temporal_now_goal_eta.json")
    emo = _read_json(sdir / "aureon_emotional_cognitive_state.json")
    bt = _read_json(sdir / "unified_probability_backtest.json")
    eflow = _read_json(sdir / "global_energy_flow.json")

    # 1. Real per-venue equity, used margin/positions & free cash (ZERO fabricated balances)
    from aureon.trading.exchange_metadata_energy_playbook import audit_four_exchange_ground_truth

    gt = audit_four_exchange_ground_truth(state_dir=sdir, gbp_to_usd=gbp_to_usd)
    gt_venues = gt.get("venues") if isinstance(gt.get("venues"), Mapping) else {}

    krk_gt = gt_venues.get("kraken") if isinstance(gt_venues.get("kraken"), Mapping) else {}
    cap_gt = gt_venues.get("capital") if isinstance(gt_venues.get("capital"), Mapping) else {}
    alp_gt = gt_venues.get("alpaca") if isinstance(gt_venues.get("alpaca"), Mapping) else {}
    bin_gt = gt_venues.get("binance") if isinstance(gt_venues.get("binance"), Mapping) else {}

    kraken_equity_usd = _finite(krk_gt.get("equity_usd"), 0.0)
    kraken_free_usd = _finite(krk_gt.get("free_usd"), 0.0)
    kraken_used_usd = _finite(krk_gt.get("used_usd"), 0.0)
    kraken_reserve_usd = _finite(krk_gt.get("reserve_usd"), 0.0)
    kraken_deployable_usd = _finite(krk_gt.get("deployable_pressure_usd"), 0.0)

    capital_equity_gbp = _finite(cap_gt.get("equity_gbp"), 0.0)
    capital_reserve_gbp = _finite(cap_gt.get("reserve_usd"), 0.0) / max(gbp_to_usd, 0.01)
    capital_equity_usd = _finite(cap_gt.get("equity_usd"), 0.0)
    capital_free_usd = _finite(cap_gt.get("free_usd"), 0.0)
    capital_used_usd = _finite(cap_gt.get("used_usd"), 0.0)
    capital_deployable_usd = _finite(cap_gt.get("deployable_pressure_usd"), 0.0)

    alpaca_equity_usd = _finite(alp_gt.get("equity_usd"), 0.0)
    alpaca_free_usd = _finite(alp_gt.get("free_usd"), 0.0)
    alpaca_used_usd = _finite(alp_gt.get("used_usd"), 0.0)
    alpaca_reserve_usd = _finite(alp_gt.get("reserve_usd"), 0.0)
    alpaca_deployable_usd = _finite(alp_gt.get("deployable_pressure_usd"), 0.0)

    binance_equity_usd = _finite(bin_gt.get("equity_usd"), 0.0)
    binance_free_usd = _finite(bin_gt.get("free_usd"), 0.0)
    binance_used_usd = _finite(bin_gt.get("used_usd"), 0.0)
    binance_reserve_usd = _finite(bin_gt.get("reserve_usd"), 0.0)
    binance_deployable_usd = _finite(bin_gt.get("deployable_pressure_usd"), 0.0)

    total_equity_usd = kraken_equity_usd + capital_equity_usd + alpaca_equity_usd + binance_equity_usd
    total_equity_gbp = total_equity_usd / max(gbp_to_usd, 0.01)
    total_free_usd = kraken_free_usd + capital_free_usd + alpaca_free_usd + binance_free_usd
    total_used_usd = capital_used_usd + kraken_used_usd + alpaca_used_usd + binance_used_usd
    total_deployable_usd = kraken_deployable_usd + capital_deployable_usd + alpaca_deployable_usd + binance_deployable_usd
    utilization_ratio = _clamp(total_used_usd / max(total_equity_usd, 1e-6), 0.0, 1.0) if total_equity_usd > 0 else 0.0
    idle_pressure_ratio = _clamp(1.0 - utilization_ratio, 0.0, 1.0)

    # 2. Goal ETA & Metabolic Urgency Pressure (£1,000,000 by 6 March 2027)
    days_remaining = max(1.0, (GOAL_DEADLINE_UTC - _utc_now()).total_seconds() / 86400.0)
    if total_equity_gbp > 0.0 and total_equity_gbp < GOAL_TARGET_GBP:
        required_daily_compound_pct = ((GOAL_TARGET_GBP / total_equity_gbp) ** (1.0 / days_remaining) - 1.0) * 100.0
    else:
        required_daily_compound_pct = 0.0

    metabolic = tnow.get("metabolic_sustainability") if isinstance(tnow.get("metabolic_sustainability"), Mapping) else {}
    metabolic_state = str(metabolic.get("metabolic_state") or "HUNGRY_DEFICIT")
    metabolic_urgency = _clamp(_finite(metabolic.get("capital_efficiency_urgency"), 1.10), 0.85, 1.30)

    # Higher required compound rate + idle deployable energy raises goal urgency (strictly bounded!)
    compound_pressure = _clamp(required_daily_compound_pct / 25.0, 0.0, 1.0)
    goal_urgency_multiplier = round(
        _clamp(0.95 + (0.20 * compound_pressure) + (0.15 * idle_pressure_ratio) * (metabolic_urgency / 1.15), 0.95, 1.35),
        4,
    )

    boldness = _clamp(_finite(emo.get("boldness_sizing_multiplier"), 1.0), 0.85, 1.25)
    bt_hit_rate = _finite(bt.get("hit_rate"), 0.50)
    bt_graded = int(_finite(bt.get("total_graded"), 0))
    market_pressure = _finite(eflow.get("global_pressure"), 0.0)
    flow_regime = str(eflow.get("flow_regime") or "UNKNOWN")

    # Organism energy-pressure index: how much deployable pressure + urgency + market clarity we hold
    energy_pressure_index = round(
        _clamp(
            0.35 * (1.0 if total_deployable_usd >= 5.0 else (total_deployable_usd / 5.0))
            + 0.25 * idle_pressure_ratio
            + 0.20 * compound_pressure
            + 0.20 * _clamp(0.5 + abs(market_pressure), 0.0, 1.0),
            0.0,
            1.0,
        ),
        4,
    )

    if total_deployable_usd < 5.0:
        capability_mode = "PROTECTIVE"
    elif goal_urgency_multiplier >= 1.20 and boldness >= 1.0:
        capability_mode = "APEX_VELOCITY"
    elif goal_urgency_multiplier >= 1.05:
        capability_mode = "PRESSURE_HARVEST"
    else:
        capability_mode = "BALANCED"

    def _venue_row(
        name: str,
        eq_usd: float,
        free_usd: float,
        res_usd: float,
        dep_usd: float,
        *,
        max_lev: int,
        note: str,
    ) -> Dict[str, Any]:
        share = (eq_usd / total_equity_usd) if total_equity_usd > 0 else 0.0
        return {
            "venue": name,
            "equity_usd": round(eq_usd, 4),
            "free_usd": round(free_usd, 4),
            "reserve_usd": round(res_usd, 4),
            "deployable_pressure_usd": round(dep_usd, 4),
            "pressure_share_pct": round(share * 100.0, 2),
            "max_safe_leverage": max_lev,
            "armed_for_dynamic_pressure": bool(dep_usd >= 5.0),
            "note": note,
        }

    venues_pressure = {
        "kraken": _venue_row(
            "kraken",
            kraken_equity_usd,
            kraken_free_usd,
            kraken_reserve_usd,
            kraken_deployable_usd,
            max_lev=5,
            note="Spot USDC + collateralized Margin up to 5x on probability-approved majors",
        ),
        "capital": _venue_row(
            "capital",
            capital_equity_usd,
            capital_free_usd,
            capital_reserve_gbp * gbp_to_usd,
            capital_deployable_usd,
            max_lev=20,
            note="Leveraged CFD Indices/FX/Commodities governed by survival reserve & stress envelope",
        ),
        "alpaca": _venue_row(
            "alpaca",
            alpaca_equity_usd,
            alpaca_free_usd,
            alpaca_reserve_usd,
            alpaca_deployable_usd,
            max_lev=1,
            note="US Equities Spot ($1.00 fractional min; UK crypto inactive; arms during 14:30-21:00 UTC US session)",
        ),
        "binance": _venue_row(
            "binance",
            binance_equity_usd,
            binance_free_usd,
            binance_reserve_usd,
            binance_deployable_usd,
            max_lev=1,
            note="Spot ready once Simple Earn balances are redeemed to free spot wallet",
        ),
    }

    payload: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": now_iso,
        "updated_at": round(now, 3),
        "truth_status": "real_derived" if total_equity_usd > 0 else "no_data",
        "generated_values": False,
        "zero_http_calls": True,
        "orders_placed": 0,
        "principle": (
            "Exchange equity is deployable energy pressure: concentrate higher capital risk and "
            "safe leverage into fast-ETA opportunities ONLY when approved by the probability matrix, "
            "while preserving hard survival reserves and margin floors."
        ),
        "dynamic_capability_mode": capability_mode,
        "energy_pressure_index": energy_pressure_index,
        "goal_urgency_multiplier": goal_urgency_multiplier,
        "boldness_multiplier": round(boldness, 4),
        "metabolic_state": metabolic_state,
        "global_equity_pressure": {
            "total_equity_usd": round(total_equity_usd, 4),
            "total_equity_gbp": round(total_equity_gbp, 4),
            "total_free_usd": round(total_free_usd, 4),
            "total_used_usd": round(total_used_usd, 4),
            "total_deployable_pressure_usd": round(total_deployable_usd, 4),
            "pressure_utilization_pct": round(utilization_ratio * 100.0, 2),
            "idle_pressure_pct": round(idle_pressure_ratio * 100.0, 2),
            "armed_venue_count": sum(1 for v in venues_pressure.values() if v["armed_for_dynamic_pressure"]),
        },
        "goal_trajectory": {
            "target_gbp": GOAL_TARGET_GBP,
            "deadline_utc": GOAL_DEADLINE_UTC.isoformat(),
            "days_remaining": round(days_remaining, 2),
            "required_daily_compound_pct": round(required_daily_compound_pct, 4),
        },
        "probability_matrix_posture": {
            "backtest_graded": bt_graded,
            "backtest_hit_rate": round(bt_hit_rate, 4),
            "flow_regime": flow_regime,
            "global_market_pressure": round(market_pressure, 4),
            "tier_thresholds": {
                "CONSERVATIVE": "unapproved OR p_net < 0.48 OR cost_eff < 1.0 (15%-35% deployable, <=2x margin, >=260% ML)",
                "STANDARD": "approved AND 0.48 <= p_net < 0.62 (25%-58% deployable, <=3x margin, >=250% ML)",
                "PRESSURE_SURGE": "approved AND p_net >= 0.62 AND cost_eff >= 1.25 AND speed >= 0.52 (40%-78% deployable, <=4x margin, >=225% ML)",
                "APEX_CONVICTION": "approved AND p_net >= 0.74 AND cost_eff >= 1.65 AND speed >= 0.68 (50%-90% deployable, <=5x margin, >=200% ML)",
            },
        },
        "venues": venues_pressure,
    }

    if persist:
        _write_json_atomic(base / "state" / "aureon_equity_energy_pressure.json", payload)
        _write_json_atomic(base / "frontend" / "public" / "aureon_equity_energy_pressure.json", payload)

    return payload


__all__ = [
    "ENERGY_PRESSURE_STATE_PATH",
    "ENERGY_PRESSURE_PUBLIC_PATH",
    "DynamicCapabilityDecision",
    "compute_capture_speed_score",
    "evaluate_probability_gated_capability",
    "compute_organism_energy_pressure",
]
