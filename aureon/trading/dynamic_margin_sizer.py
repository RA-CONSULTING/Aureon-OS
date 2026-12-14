"""Dynamic collateral-aware margin sizing for Kraken spot margin.

The sizing model is intentionally conservative:
- live Kraken free margin is the hard source of truth;
- projected margin level must stay above the configured safety floor;
- tiny accounts can still trade if the pair minimum fits inside that live
  free margin and the projected margin-level gate passes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        if value in (None, ""):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _first_number(data: Mapping[str, Any], *keys: str) -> float:
    for key in keys:
        if key in data and data.get(key) not in (None, ""):
            return _as_float(data.get(key))
    return 0.0


@dataclass(frozen=True)
class MarginCapitalSnapshot:
    """Normalized view of Kraken /private/TradeBalance values."""

    equity: float
    free_margin: float
    margin_used: float
    unrealized_pnl: float = 0.0
    margin_level: float = 0.0
    trade_balance: float = 0.0

    @classmethod
    def from_trade_balance(cls, trade_balance: Mapping[str, Any]) -> "MarginCapitalSnapshot":
        equity = _first_number(trade_balance, "equity", "equity_value", "e")
        trade_bal = _first_number(trade_balance, "trade_balance", "tb")
        margin_used = _first_number(trade_balance, "margin_amount", "margin_used", "m")
        unrealized = _first_number(trade_balance, "unrealized_pnl", "n")
        margin_level = _first_number(trade_balance, "margin_level", "ml")

        has_free_margin = any(key in trade_balance for key in ("free_margin", "margin_free", "mf"))
        free_margin = _first_number(trade_balance, "free_margin", "margin_free", "mf")

        if equity <= 0 and trade_bal > 0:
            equity = trade_bal
        if not has_free_margin:
            free_margin = max(0.0, equity - margin_used)

        return cls(
            equity=max(0.0, equity),
            free_margin=max(0.0, free_margin),
            margin_used=max(0.0, margin_used),
            unrealized_pnl=unrealized,
            margin_level=max(0.0, margin_level),
            trade_balance=max(0.0, trade_bal),
        )


@dataclass(frozen=True)
class DynamicMarginConfig:
    max_free_margin_fraction: float = 0.70
    tiny_account_max_free_margin_fraction: float = 0.90
    tiny_account_equity_usd: float = 50.0
    entry_min_margin_pct: float = 250.0
    min_free_margin_usd: float = 5.0
    fallback_min_notional_usd: float = 5.0
    min_profit_target_usd: float = 0.05
    target_equity_fraction: float = 0.01


@dataclass(frozen=True)
class PositionSizePlan:
    approved: bool
    reason: str
    volume: float = 0.0
    notional: float = 0.0
    leverage: int = 1
    required_margin: float = 0.0
    free_margin_after: float = 0.0
    projected_margin_pct: float = 0.0
    max_safe_notional: float = 0.0
    min_notional: float = 0.0
    profit_target_usd: float = 0.0
    target_pct_equity: float = 0.0
    capability_tier: str = "STANDARD"
    probability_approved: bool = True
    capital_risk_fraction: float = 0.0
    capture_speed_score: float = 0.5
    energy_pressure_multiplier: float = 1.0


@dataclass(frozen=True)
class SpotSizePlan:
    """Unified category-, probability-, and cost-calibrated spot order size plan."""

    approved: bool
    reason: str
    quote_usd: float = 0.0
    volume: float = 0.0
    price: float = 0.0
    required_cash_with_reserve_usd: float = 0.0
    available_quote_usd: float = 0.0
    reserve_usd: float = 0.0
    estimated_entry_fee_usd: float = 0.0
    estimated_round_trip_cost_usd: float = 0.0
    profit_target_usd: float = 0.0
    sizing_multiplier: float = 1.0
    asset_category: str = "crypto"
    pair_archetype: str = "crypto_major_pair"
    capability_tier: str = "STANDARD"
    probability_approved: bool = True
    capital_risk_fraction: float = 0.0
    capture_speed_score: float = 0.5
    energy_pressure_multiplier: float = 1.0


_CATEGORY_MARGIN_LEVERAGE_CAP: dict[str, int] = {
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

_CATEGORY_SIZING_WEIGHT: dict[str, float] = {
    "stablecoin": 0.0,
    "memecoin": 0.65,
    "crypto_altcoin": 0.80,
    "crypto_gaming_nft": 0.82,
    "crypto_defi_rwa": 0.88,
    "crypto_ai_depin": 0.88,
    "crypto_l1_l2": 0.90,
    "crypto_major": 1.00,
    "crypto": 0.95,
    "equity": 1.00,
    "global_index": 1.00,
    "tokenized_precious_metal": 1.00,
    "commodity": 1.05,
    "fiat_currency": 1.05,
}


class DynamicMarginSizer:
    """Plan Kraken margin position size from live free margin and equity."""

    def __init__(self, config: DynamicMarginConfig | None = None):
        self.config = config or DynamicMarginConfig()

    def profit_target_usd(self, equity: float, max_target_usd: float) -> float:
        """Scale the profit target down for tiny accounts and up as equity grows."""
        equity = max(0.0, float(equity or 0.0))
        max_target = max(self.config.min_profit_target_usd, float(max_target_usd or 0.0))
        if equity <= 0:
            return self.config.min_profit_target_usd
        target = equity * self.config.target_equity_fraction
        return max(self.config.min_profit_target_usd, min(max_target, target))

    def pair_min_notional(self, price: float, ordermin: float, costmin: float = 0.0) -> float:
        price = max(0.0, float(price or 0.0))
        ordermin = max(0.0, float(ordermin or 0.0))
        costmin = max(0.0, float(costmin or 0.0))
        return max(costmin, ordermin * price, self.config.fallback_min_notional_usd)

    def max_safe_notional(
        self,
        snapshot: MarginCapitalSnapshot,
        leverage: float,
        free_margin_fraction: float,
        *,
        entry_min_margin_pct: float | None = None,
    ) -> float:
        if snapshot.equity <= 0 or leverage <= 0:
            return 0.0
        min_ml = max(200.0, float(entry_min_margin_pct if entry_min_margin_pct is not None else self.config.entry_min_margin_pct))
        max_margin_for_level = snapshot.equity * 100.0 / min_ml
        additional_margin_for_level = max_margin_for_level - snapshot.margin_used
        if additional_margin_for_level <= 0:
            return 0.0
        level_limited = additional_margin_for_level * leverage
        free_limited = snapshot.free_margin * max(0.0, min(1.0, free_margin_fraction)) * leverage
        return max(0.0, min(level_limited, free_limited))

    def plan(
        self,
        snapshot: MarginCapitalSnapshot,
        *,
        price: float,
        ordermin: float,
        lot_decimals: int,
        leverage: int,
        max_profit_target_usd: float,
        costmin: float = 0.0,
        split_slot: bool = False,
        asset_category: str | None = None,
        pair_archetype: str | None = None,
        calibrated_probability: float | None = None,
        round_trip_cost_pct: float | None = None,
        boldness_multiplier: float | None = None,
        capability_decision: Any = None,
    ) -> PositionSizePlan:
        price = float(price or 0.0)
        leverage = int(leverage or 1)
        lot_decimals = max(0, int(lot_decimals or 0))
        slot_fraction = 0.5 if split_slot else 1.0

        cap_tier = str(getattr(capability_decision, "tier", "STANDARD") or "STANDARD")
        cap_prob_ok = bool(getattr(capability_decision, "probability_approved", True)) if capability_decision is not None else True
        cap_speed = float(getattr(capability_decision, "capture_speed_score", 0.5) or 0.5) if capability_decision is not None else 0.5
        cap_mult = float(getattr(capability_decision, "sizing_multiplier", 1.0) or 1.0) if capability_decision is not None else 1.0
        cap_risk_frac = float(getattr(capability_decision, "capital_risk_fraction", 0.0) or 0.0) if capability_decision is not None else 0.0
        effective_min_margin_pct = self.config.entry_min_margin_pct
        if capability_decision is not None and cap_prob_ok and cap_tier in {"PRESSURE_SURGE", "APEX_CONVICTION"}:
            # Probability-approved high-velocity setups may use slightly deeper margin utilization
            # while maintaining a hard >=200% floor (well above Kraken's 80% margin call).
            effective_min_margin_pct = max(200.0, min(self.config.entry_min_margin_pct, float(getattr(capability_decision, "entry_min_margin_pct", self.config.entry_min_margin_pct) or self.config.entry_min_margin_pct)))
        elif capability_decision is not None and not cap_prob_ok:
            effective_min_margin_pct = max(self.config.entry_min_margin_pct, float(getattr(capability_decision, "entry_min_margin_pct", 260.0) or 260.0))

        target = self.profit_target_usd(snapshot.equity, max_profit_target_usd)
        target_pct = (target / snapshot.equity * 100.0) if snapshot.equity > 0 else 0.0
        min_notional = self.pair_min_notional(price, ordermin, costmin)

        if capability_decision is not None and cap_tier == "BLOCKED":
            return PositionSizePlan(
                False,
                str(getattr(capability_decision, "reason", "blocked_by_capability_gate") or "blocked_by_capability_gate"),
                min_notional=min_notional,
                profit_target_usd=target,
                target_pct_equity=target_pct,
                capability_tier=cap_tier,
                probability_approved=False,
                capital_risk_fraction=0.0,
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=0.0,
            )

        if str(pair_archetype or "").strip().lower() == "stable_peg_pair":
            return PositionSizePlan(
                False,
                "stable_peg_pair excluded from directional margin",
                min_notional=min_notional,
                profit_target_usd=target,
                target_pct_equity=target_pct,
                capability_tier="BLOCKED",
                probability_approved=False,
            )

        if asset_category is not None:
            cat_key = str(asset_category).strip().lower()
            cap = _CATEGORY_MARGIN_LEVERAGE_CAP.get(cat_key)
            if cap is not None and leverage > cap:
                leverage = max(1, cap)

        if price <= 0:
            return PositionSizePlan(False, "missing live price", min_notional=min_notional, profit_target_usd=target)
        if leverage <= 0:
            return PositionSizePlan(False, "invalid leverage", min_notional=min_notional, profit_target_usd=target)
        if snapshot.free_margin < self.config.min_free_margin_usd:
            return PositionSizePlan(
                False,
                f"free margin ${snapshot.free_margin:.2f} < minimum ${self.config.min_free_margin_usd:.2f}",
                min_notional=min_notional,
                profit_target_usd=target,
                target_pct_equity=target_pct,
                capability_tier=cap_tier,
                probability_approved=cap_prob_ok,
                capital_risk_fraction=cap_risk_frac,
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=cap_mult,
            )

        base_fraction = (
            self.config.tiny_account_max_free_margin_fraction
            if snapshot.equity <= self.config.tiny_account_equity_usd
            else self.config.max_free_margin_fraction
        )
        desired_margin_fraction = base_fraction * slot_fraction
        if capability_decision is not None and cap_risk_frac > 0.0:
            cat_weight = (
                _CATEGORY_SIZING_WEIGHT.get(str(asset_category).strip().lower(), 0.90)
                if asset_category is not None
                else 1.0
            )
            if cap_prob_ok and cap_tier in {"PRESSURE_SURGE", "APEX_CONVICTION"}:
                desired_margin_fraction = min(
                    1.0 * slot_fraction,
                    max(0.20 * slot_fraction, cap_risk_frac * slot_fraction * max(0.85, cat_weight)),
                )
            elif not cap_prob_ok or cap_tier == "CONSERVATIVE":
                desired_margin_fraction = min(
                    0.35 * slot_fraction,
                    max(0.10 * slot_fraction, cap_risk_frac * slot_fraction * cat_weight),
                )
            else:
                desired_margin_fraction = min(
                    0.85 * slot_fraction,
                    max(0.15 * slot_fraction, max(desired_margin_fraction * 0.75, cap_risk_frac * slot_fraction) * cat_weight),
                )
        elif any(v is not None for v in (asset_category, calibrated_probability, boldness_multiplier)):
            cat_weight = (
                _CATEGORY_SIZING_WEIGHT.get(str(asset_category).strip().lower(), 0.90)
                if asset_category is not None
                else 1.0
            )
            prob_scale = (
                max(0.55, min(1.15, 0.55 + max(0.0, min(1.0, float(calibrated_probability))) * 0.65))
                if calibrated_probability is not None
                else 1.0
            )
            bold_scale = (
                max(0.70, min(1.20, float(boldness_multiplier)))
                if boldness_multiplier is not None
                else 1.0
            )
            desired_margin_fraction = min(1.0 * slot_fraction, max(0.10 * slot_fraction, desired_margin_fraction * cat_weight * prob_scale * bold_scale))
        hard_margin_fraction = 1.0 * slot_fraction

        requested_notional = snapshot.free_margin * desired_margin_fraction * leverage
        max_safe = self.max_safe_notional(
            snapshot,
            leverage,
            hard_margin_fraction,
            entry_min_margin_pct=effective_min_margin_pct,
        )
        if max_safe <= 0:
            return PositionSizePlan(
                False,
                "projected margin level has no safe room",
                max_safe_notional=max_safe,
                min_notional=min_notional,
                profit_target_usd=target,
                target_pct_equity=target_pct,
                capability_tier=cap_tier,
                probability_approved=cap_prob_ok,
                capital_risk_fraction=round(desired_margin_fraction, 4),
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=cap_mult,
            )

        notional = min(requested_notional, max_safe)
        if notional < min_notional:
            if min_notional <= max_safe:
                notional = min_notional
            else:
                return PositionSizePlan(
                    False,
                    f"safe notional ${max_safe:.2f} < pair minimum ${min_notional:.2f}",
                    max_safe_notional=max_safe,
                    min_notional=min_notional,
                    profit_target_usd=target,
                    target_pct_equity=target_pct,
                    capability_tier=cap_tier,
                    probability_approved=cap_prob_ok,
                    capital_risk_fraction=round(desired_margin_fraction, 4),
                    capture_speed_score=cap_speed,
                    energy_pressure_multiplier=cap_mult,
                )

        volume = self._round_down(notional / price, lot_decimals)
        if volume < ordermin:
            volume = self._round_up(ordermin, lot_decimals)
        actual_notional = volume * price
        if actual_notional < min_notional:
            volume = self._round_up(min_notional / price, lot_decimals)
            actual_notional = volume * price

        if round_trip_cost_pct is not None and float(round_trip_cost_pct) > 0.0:
            est_rt_cost = actual_notional * (float(round_trip_cost_pct) / 100.0)
            target = max(target, round(est_rt_cost * 0.25, 6))
            target_pct = (target / snapshot.equity * 100.0) if snapshot.equity > 0 else 0.0

        required_margin = actual_notional / leverage
        projected_margin_pct = self._projected_margin_pct(snapshot, required_margin)
        free_after = snapshot.free_margin - required_margin

        if required_margin > snapshot.free_margin * hard_margin_fraction + 1e-9:
            return PositionSizePlan(
                False,
                "pair minimum requires more free margin than this slot can use",
                volume=volume,
                notional=actual_notional,
                leverage=leverage,
                required_margin=required_margin,
                free_margin_after=free_after,
                projected_margin_pct=projected_margin_pct,
                max_safe_notional=max_safe,
                min_notional=min_notional,
                profit_target_usd=target,
                target_pct_equity=target_pct,
                capability_tier=cap_tier,
                probability_approved=cap_prob_ok,
                capital_risk_fraction=round(desired_margin_fraction, 4),
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=cap_mult,
            )
        if actual_notional > max_safe + max(0.01, price * 10 ** -lot_decimals):
            return PositionSizePlan(
                False,
                "rounded volume exceeds safe notional",
                volume=volume,
                notional=actual_notional,
                leverage=leverage,
                required_margin=required_margin,
                free_margin_after=free_after,
                projected_margin_pct=projected_margin_pct,
                max_safe_notional=max_safe,
                min_notional=min_notional,
                profit_target_usd=target,
                target_pct_equity=target_pct,
                capability_tier=cap_tier,
                probability_approved=cap_prob_ok,
                capital_risk_fraction=round(desired_margin_fraction, 4),
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=cap_mult,
            )
        if projected_margin_pct < effective_min_margin_pct:
            return PositionSizePlan(
                False,
                f"projected margin {projected_margin_pct:.1f}% < required {effective_min_margin_pct:.0f}%",
                volume=volume,
                notional=actual_notional,
                leverage=leverage,
                required_margin=required_margin,
                free_margin_after=free_after,
                projected_margin_pct=projected_margin_pct,
                max_safe_notional=max_safe,
                min_notional=min_notional,
                profit_target_usd=target,
                target_pct_equity=target_pct,
                capability_tier=cap_tier,
                probability_approved=cap_prob_ok,
                capital_risk_fraction=round(desired_margin_fraction, 4),
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=cap_mult,
            )

        return PositionSizePlan(
            True,
            "approved",
            volume=volume,
            notional=actual_notional,
            leverage=leverage,
            required_margin=required_margin,
            free_margin_after=free_after,
            projected_margin_pct=projected_margin_pct,
            max_safe_notional=max_safe,
            min_notional=min_notional,
            profit_target_usd=target,
            target_pct_equity=target_pct,
            capability_tier=cap_tier,
            probability_approved=cap_prob_ok,
            capital_risk_fraction=round(desired_margin_fraction, 4),
            capture_speed_score=cap_speed,
            energy_pressure_multiplier=cap_mult,
        )

    def plan_spot(
        self,
        available_quote_usd: float,
        *,
        reserve_usd: float,
        min_quote_usd: float,
        max_quote_usd: float,
        price: float,
        entry_fee_rate: float = 0.004,
        round_trip_cost_pct: float = 0.0,
        asset_category: str = "crypto_major",
        pair_archetype: str = "crypto_major_pair",
        calibrated_probability: float = 0.60,
        boldness_multiplier: float = 1.0,
        min_notional_usd: float = 5.0,
        ordermin: float = 0.0,
        lot_decimals: int = 8,
        base_target_quote_usd: float | None = None,
        capability_decision: Any = None,
    ) -> SpotSizePlan:
        """Plan a unified category-, probability-, fee-, and reserve-aware spot order size."""
        avail = max(0.0, _as_float(available_quote_usd, 0.0))
        reserve = max(0.0, _as_float(reserve_usd, 0.0))
        px = max(0.0, _as_float(price, 0.0))
        fee_rate = max(0.0, _as_float(entry_fee_rate, 0.004))
        cat_key = str(asset_category or "crypto_major").strip().lower()
        arch_key = str(pair_archetype or "crypto_major_pair").strip().lower()
        lot_dec = max(0, int(lot_decimals or 8))

        cap_tier = str(getattr(capability_decision, "tier", "STANDARD") or "STANDARD")
        cap_prob_ok = bool(getattr(capability_decision, "probability_approved", True)) if capability_decision is not None else True
        cap_speed = float(getattr(capability_decision, "capture_speed_score", 0.5) or 0.5) if capability_decision is not None else 0.5
        cap_mult = float(getattr(capability_decision, "sizing_multiplier", 1.0) or 1.0) if capability_decision is not None else 1.0
        cap_risk_frac = float(getattr(capability_decision, "capital_risk_fraction", 0.0) or 0.0) if capability_decision is not None else 0.0

        if capability_decision is not None and cap_tier == "BLOCKED":
            return SpotSizePlan(
                approved=False,
                reason=str(getattr(capability_decision, "reason", "blocked_by_capability_gate") or "blocked_by_capability_gate"),
                price=px,
                available_quote_usd=avail,
                reserve_usd=reserve,
                asset_category=cat_key,
                pair_archetype=arch_key,
                capability_tier=cap_tier,
                probability_approved=False,
                capital_risk_fraction=0.0,
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=0.0,
            )

        if arch_key == "stable_peg_pair":
            return SpotSizePlan(
                approved=False,
                reason="stable_peg_pair excluded from directional spot trading",
                price=px,
                available_quote_usd=avail,
                reserve_usd=reserve,
                asset_category=cat_key,
                pair_archetype=arch_key,
                capability_tier="BLOCKED",
                probability_approved=False,
            )
        if px <= 0.0:
            return SpotSizePlan(
                approved=False,
                reason="missing live price",
                price=px,
                available_quote_usd=avail,
                reserve_usd=reserve,
                asset_category=cat_key,
                pair_archetype=arch_key,
                capability_tier=cap_tier,
                probability_approved=cap_prob_ok,
            )

        pair_floor = max(
            max(0.0, _as_float(min_quote_usd, 1.0)),
            max(0.0, _as_float(min_notional_usd, 0.0)),
            max(0.0, _as_float(ordermin, 0.0)) * px,
        )
        max_cap = max(pair_floor, _as_float(max_quote_usd, pair_floor))

        cat_weight = _CATEGORY_SIZING_WEIGHT.get(cat_key, 0.85)
        prob_clamped = max(0.0, min(1.0, _as_float(calibrated_probability, 0.60)))
        prob_scale = max(0.55, min(1.20, 0.55 + prob_clamped * 0.65))
        bold_scale = max(0.70, min(1.25, _as_float(boldness_multiplier, 1.0)))
        sizing_mult = round(max(0.40, min(1.30, cat_weight * prob_scale * bold_scale)), 4)

        deployable_after_reserve = max(0.0, (avail - reserve - 0.05) / (1.0 + fee_rate))
        if deployable_after_reserve < pair_floor:
            return SpotSizePlan(
                approved=False,
                reason=f"deployable spot cash ${deployable_after_reserve:.2f} < floor ${pair_floor:.2f}",
                price=px,
                available_quote_usd=avail,
                reserve_usd=reserve,
                sizing_multiplier=sizing_mult,
                asset_category=cat_key,
                pair_archetype=arch_key,
                capability_tier=cap_tier,
                probability_approved=cap_prob_ok,
                capital_risk_fraction=cap_risk_frac,
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=cap_mult,
            )

        if capability_decision is not None and cap_risk_frac > 0.0:
            dyn_cap = max(pair_floor, _as_float(getattr(capability_decision, "dynamic_max_quote_usd", max_cap), max_cap))
            if cap_prob_ok and cap_tier in {"PRESSURE_SURGE", "APEX_CONVICTION"}:
                # Probability matrix approved fast high-conviction capture: scale dynamically
                # with real venue deployable cash (always keeping survival reserve intact).
                max_cap = max(max_cap, min(deployable_after_reserve, dyn_cap))
                sizing_mult = round(max(0.40, min(1.90, cat_weight * cap_mult)), 4)
                desired_quote = max(pair_floor, min(max_cap, deployable_after_reserve * cap_risk_frac * max(0.85, cat_weight)))
            elif not cap_prob_ok or cap_tier == "CONSERVATIVE":
                sizing_mult = round(max(0.40, min(0.95, cat_weight * cap_mult)), 4)
                desired_quote = max(pair_floor, min(max_cap, deployable_after_reserve * cap_risk_frac))
            else:
                max_cap = max(max_cap, min(deployable_after_reserve, dyn_cap))
                sizing_mult = round(max(0.45, min(1.35, cat_weight * cap_mult)), 4)
                anchor = _as_float(base_target_quote_usd, max_cap * 0.70) if base_target_quote_usd is not None else max_cap * 0.70
                equity_target = deployable_after_reserve * cap_risk_frac
                desired_quote = max(pair_floor, min(max_cap, max(anchor * sizing_mult, equity_target * max(0.85, cat_weight))))
        else:
            anchor = _as_float(base_target_quote_usd, max_cap * 0.70) if base_target_quote_usd is not None else max_cap * 0.70
            desired_quote = max(pair_floor, min(max_cap, anchor * sizing_mult))

        planned_quote = round(max(pair_floor, min(desired_quote, deployable_after_reserve, max_cap)), 2)

        volume = self._round_down(planned_quote / px, lot_dec)
        if ordermin > 0.0 and volume < ordermin:
            volume = self._round_up(ordermin, lot_dec)
        actual_quote = round(volume * px, 4) if volume > 0.0 else planned_quote
        if actual_quote > deployable_after_reserve:
            actual_quote = round(deployable_after_reserve, 2)
            volume = self._round_down(actual_quote / px, lot_dec)

        entry_fee_usd = actual_quote * fee_rate
        rt_pct = _as_float(round_trip_cost_pct, 0.0)
        rt_cost_usd = actual_quote * (rt_pct / 100.0) if rt_pct > 0.0 else (entry_fee_usd * 2.0)
        profit_target = max(self.config.min_profit_target_usd, round(rt_cost_usd * 0.25, 4))
        req_with_reserve = actual_quote + entry_fee_usd + reserve
        eff_risk_frac = round(actual_quote / max(deployable_after_reserve, 1e-6), 4) if deployable_after_reserve > 0 else 0.0

        if req_with_reserve > avail + 1e-6 or actual_quote < pair_floor - 1e-4:
            return SpotSizePlan(
                approved=False,
                reason="spot quote size exceeds available cash after reserve and fees",
                quote_usd=actual_quote,
                volume=volume,
                price=px,
                required_cash_with_reserve_usd=round(req_with_reserve, 6),
                available_quote_usd=avail,
                reserve_usd=reserve,
                estimated_entry_fee_usd=round(entry_fee_usd, 6),
                estimated_round_trip_cost_usd=round(rt_cost_usd, 6),
                profit_target_usd=profit_target,
                sizing_multiplier=sizing_mult,
                asset_category=cat_key,
                pair_archetype=arch_key,
                capability_tier=cap_tier,
                probability_approved=cap_prob_ok,
                capital_risk_fraction=eff_risk_frac,
                capture_speed_score=cap_speed,
                energy_pressure_multiplier=cap_mult,
            )

        return SpotSizePlan(
            approved=True,
            reason="approved",
            quote_usd=round(actual_quote, 2),
            volume=volume,
            price=px,
            required_cash_with_reserve_usd=round(req_with_reserve, 6),
            available_quote_usd=avail,
            reserve_usd=reserve,
            estimated_entry_fee_usd=round(entry_fee_usd, 6),
            estimated_round_trip_cost_usd=round(rt_cost_usd, 6),
            profit_target_usd=profit_target,
            sizing_multiplier=sizing_mult,
            asset_category=cat_key,
            pair_archetype=arch_key,
            capability_tier=cap_tier,
            probability_approved=cap_prob_ok,
            capital_risk_fraction=eff_risk_frac,
            capture_speed_score=cap_speed,
            energy_pressure_multiplier=cap_mult,
        )

    @staticmethod
    def _projected_margin_pct(snapshot: MarginCapitalSnapshot, required_margin: float) -> float:
        total_margin = snapshot.margin_used + required_margin
        if snapshot.equity <= 0 or total_margin <= 0:
            return 0.0
        return snapshot.equity / total_margin * 100.0

    @staticmethod
    def _round_down(value: float, decimals: int) -> float:
        factor = 10 ** decimals
        return math.floor(max(0.0, value) * factor) / factor

    @staticmethod
    def _round_up(value: float, decimals: int) -> float:
        factor = 10 ** decimals
        return math.ceil(max(0.0, value) * factor) / factor
