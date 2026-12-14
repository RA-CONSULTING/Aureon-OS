"""Regression tests for Organism-Wide Equity Energy-Pressure & Probability-Gated Dynamic Capability."""

from __future__ import annotations

import json
from pathlib import Path

from aureon.trading.dynamic_margin_sizer import DynamicMarginSizer, MarginCapitalSnapshot
from aureon.trading.equity_energy_pressure_engine import (
    compute_organism_energy_pressure,
    evaluate_probability_gated_capability,
)
from aureon.trading.temporal_now_goal_eta_engine import compute_metabolic_sustainability


def test_unapproved_probability_matrix_stays_conservative_never_escalates():
    dec = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="margin",
        venue_equity_usd=25.0,
        venue_free_usd=24.0,
        venue_reserve_usd=0.0,
        probability_approved=False,
        calibrated_probability=0.82,
        net_profit_probability=0.78,
        cost_efficiency_ratio=2.0,
        estimated_target_eta_sec=20.0,
        fast_money_score=0.90,
        boldness_multiplier=1.18,
        goal_urgency_multiplier=1.30,
        asset_category="crypto_major",
        pair_archetype="crypto_major_pair",
        exchange_max_leverage=5,
    )
    assert dec.tier == "CONSERVATIVE"
    assert dec.probability_approved is False
    assert dec.capital_risk_fraction <= 0.35
    assert dec.recommended_leverage <= 2
    assert dec.entry_min_margin_pct >= 260.0


def test_probability_approved_fast_capture_unlocks_surge_and_apex_within_category_caps():
    surge = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="margin",
        venue_equity_usd=25.0,
        venue_free_usd=24.0,
        probability_approved=True,
        calibrated_probability=0.70,
        net_profit_probability=0.66,
        cost_efficiency_ratio=1.45,
        estimated_target_eta_sec=75.0,
        fast_money_score=0.68,
        profit_velocity_score=0.64,
        boldness_multiplier=1.08,
        goal_urgency_multiplier=1.18,
        energy_flow_aligned=True,
        asset_category="crypto_major",
        pair_archetype="crypto_major_pair",
        exchange_max_leverage=5,
    )
    assert surge.tier == "PRESSURE_SURGE"
    assert 0.40 <= surge.capital_risk_fraction <= 0.78
    assert surge.recommended_leverage == 4
    assert surge.entry_min_margin_pct == 225.0

    apex_major = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="margin",
        venue_equity_usd=25.0,
        venue_free_usd=24.0,
        probability_approved=True,
        calibrated_probability=0.84,
        net_profit_probability=0.80,
        cost_efficiency_ratio=2.10,
        estimated_target_eta_sec=25.0,
        fast_money_score=0.82,
        profit_velocity_score=0.78,
        boldness_multiplier=1.12,
        goal_urgency_multiplier=1.22,
        energy_flow_aligned=True,
        asset_category="crypto_major",
        pair_archetype="crypto_major_pair",
        exchange_max_leverage=5,
    )
    assert apex_major.tier == "APEX_CONVICTION"
    assert apex_major.recommended_leverage == 5
    assert apex_major.entry_min_margin_pct == 200.0
    assert apex_major.capital_risk_fraction > surge.capital_risk_fraction

    # Memecoins remain capped at 2x even on APEX_CONVICTION
    apex_meme = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="margin",
        venue_equity_usd=25.0,
        venue_free_usd=24.0,
        probability_approved=True,
        calibrated_probability=0.84,
        net_profit_probability=0.80,
        cost_efficiency_ratio=2.10,
        estimated_target_eta_sec=25.0,
        fast_money_score=0.82,
        asset_category="memecoin",
        pair_archetype="memecoin_pair",
        exchange_max_leverage=5,
    )
    assert apex_meme.tier == "APEX_CONVICTION"
    assert apex_meme.recommended_leverage == 2

    # Stable peg pairs always blocked
    blocked = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="spot",
        venue_equity_usd=25.0,
        venue_free_usd=24.0,
        probability_approved=True,
        net_profit_probability=0.90,
        cost_efficiency_ratio=3.0,
        asset_category="stablecoin",
        pair_archetype="stable_peg_pair",
    )
    assert blocked.tier == "BLOCKED"
    assert blocked.capital_risk_fraction == 0.0


def test_dynamic_sizer_scales_spot_and_margin_with_probability_tier_and_growing_equity():
    sizer = DynamicMarginSizer()

    # Spot comparison on $24.21 Kraken USDC ($3 reserve): APEX concentrates much more pressure than CONSERVATIVE
    cons_spot = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="spot",
        venue_equity_usd=24.21,
        venue_free_usd=24.21,
        venue_reserve_usd=3.0,
        probability_approved=False,
        net_profit_probability=0.45,
        cost_efficiency_ratio=0.90,
        min_trade_usd=5.0,
        env_max_quote_usd=12.0,
    )
    apex_spot = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="spot",
        venue_equity_usd=24.21,
        venue_free_usd=24.21,
        venue_reserve_usd=3.0,
        probability_approved=True,
        calibrated_probability=0.84,
        net_profit_probability=0.80,
        cost_efficiency_ratio=2.10,
        estimated_target_eta_sec=25.0,
        fast_money_score=0.82,
        min_trade_usd=5.0,
        env_max_quote_usd=12.0,
    )
    plan_cons = sizer.plan_spot(
        24.21,
        reserve_usd=3.0,
        min_quote_usd=5.0,
        max_quote_usd=12.0,
        price=10.0,
        calibrated_probability=0.45,
        capability_decision=cons_spot,
    )
    plan_apex = sizer.plan_spot(
        24.21,
        reserve_usd=3.0,
        min_quote_usd=5.0,
        max_quote_usd=12.0,
        price=10.0,
        calibrated_probability=0.80,
        capability_decision=apex_spot,
    )
    assert plan_cons.approved and plan_apex.approved
    assert plan_apex.quote_usd > plan_cons.quote_usd
    assert plan_apex.quote_usd > 12.0  # scales past static $12 cap when probability matrix approves!
    assert plan_apex.required_cash_with_reserve_usd <= 24.21 + 1e-6  # survival reserve preserved

    # As equity grows to $1,000, APEX scales automatically beyond static $12 cap
    apex_grown = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="spot",
        venue_equity_usd=1000.0,
        venue_free_usd=1000.0,
        venue_reserve_usd=3.0,
        probability_approved=True,
        calibrated_probability=0.84,
        net_profit_probability=0.80,
        cost_efficiency_ratio=2.10,
        estimated_target_eta_sec=25.0,
        fast_money_score=0.82,
        min_trade_usd=5.0,
        env_max_quote_usd=12.0,
    )
    plan_grown = sizer.plan_spot(
        1000.0,
        reserve_usd=3.0,
        min_quote_usd=5.0,
        max_quote_usd=12.0,
        price=10.0,
        calibrated_probability=0.80,
        capability_decision=apex_grown,
    )
    assert plan_grown.approved
    assert plan_grown.quote_usd > 350.0
    assert plan_grown.capability_tier == "APEX_CONVICTION"

    # Margin comparison: APEX unlocks higher safe leverage & notional while staying >= 200% margin level
    snap = MarginCapitalSnapshot(equity=24.26, free_margin=24.13, margin_used=0.0)
    apex_margin_cap = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="margin",
        venue_equity_usd=snap.equity,
        venue_free_usd=snap.free_margin,
        probability_approved=True,
        calibrated_probability=0.84,
        net_profit_probability=0.80,
        cost_efficiency_ratio=2.10,
        estimated_target_eta_sec=25.0,
        fast_money_score=0.82,
        asset_category="crypto_major",
        pair_archetype="crypto_major_pair",
        exchange_max_leverage=5,
    )
    cons_margin_cap = evaluate_probability_gated_capability(
        venue="kraken",
        market_type="margin",
        venue_equity_usd=snap.equity,
        venue_free_usd=snap.free_margin,
        probability_approved=False,
        net_profit_probability=0.42,
        cost_efficiency_ratio=0.85,
        asset_category="crypto_major",
        pair_archetype="crypto_major_pair",
        exchange_max_leverage=5,
    )
    m_apex = sizer.plan(
        snap,
        price=50000.0,
        ordermin=0.0001,
        lot_decimals=8,
        leverage=apex_margin_cap.recommended_leverage,
        max_profit_target_usd=1.0,
        costmin=5.0,
        asset_category="crypto_major",
        capability_decision=apex_margin_cap,
    )
    m_cons = sizer.plan(
        snap,
        price=50000.0,
        ordermin=0.0001,
        lot_decimals=8,
        leverage=cons_margin_cap.recommended_leverage,
        max_profit_target_usd=1.0,
        costmin=5.0,
        asset_category="crypto_major",
        capability_decision=cons_margin_cap,
    )
    assert m_apex.approved and m_cons.approved
    assert m_apex.leverage == 5
    assert m_cons.leverage == 2
    assert m_apex.notional > m_cons.notional * 2.0
    assert m_apex.projected_margin_pct >= 200.0
    assert m_cons.projected_margin_pct >= 260.0


def test_compute_organism_energy_pressure_and_metabolic_include_all_venues(tmp_path: Path):
    sdir = tmp_path / "state"
    sdir.mkdir(parents=True, exist_ok=True)
    (sdir / "unified_runtime_status.json").write_text(
        json.dumps(
            {
                "combined": {
                    "kraken_equity": 24.26,
                    "capital_equity_gbp": 25.97,
                    "alpaca_equity": 7.01,
                    "binance_equity": 0.0,
                    "portfolio_balances": {
                        "kraken": {"total_usd_estimate": 24.26, "tradable_cash_usd": 24.22}
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    (sdir / "aureon_emotional_cognitive_state.json").write_text(
        json.dumps({"boldness_sizing_multiplier": 1.08}), encoding="utf-8"
    )
    (sdir / "aureon_temporal_now_goal_eta.json").write_text(
        json.dumps({"metabolic_sustainability": {"metabolic_state": "HUNGRY_DEFICIT", "capital_efficiency_urgency": 1.15}}),
        encoding="utf-8",
    )
    (sdir / "unified_probability_backtest.json").write_text(
        json.dumps({"total_graded": 120, "hit_rate": 0.62}), encoding="utf-8"
    )
    (sdir / "global_energy_flow.json").write_text(
        json.dumps({"global_pressure": 0.28, "flow_regime": "RISK_ON_INFLOW"}), encoding="utf-8"
    )

    out = compute_organism_energy_pressure(root=tmp_path, persist=True)
    assert out["generated_values"] is False
    assert out["zero_http_calls"] is True
    assert out["orders_placed"] == 0
    gep = out["global_equity_pressure"]
    assert gep["total_equity_usd"] > 64.0
    assert gep["armed_venue_count"] == 3  # kraken, capital, alpaca
    assert (tmp_path / "state" / "aureon_equity_energy_pressure.json").is_file()
    assert (tmp_path / "frontend" / "public" / "aureon_equity_energy_pressure.json").is_file()

    # Metabolic sustainability now accounts for Kraken & Binance too
    meta_without_krk = compute_metabolic_sustainability(
        capital_gbp=25.97,
        alpaca_usd=7.01,
        realized_24h_gbp=0.0,
        achievable_hourly_gbp=0.05,
    )
    meta_with_krk = compute_metabolic_sustainability(
        capital_gbp=25.97,
        alpaca_usd=7.01,
        kraken_usd=24.26,
        binance_usd=10.0,
        realized_24h_gbp=0.0,
        achievable_hourly_gbp=0.05,
    )
    assert meta_with_krk["total_capital_gbp_equiv"] > meta_without_krk["total_capital_gbp_equiv"] + 20.0
    assert meta_with_krk["deployable_above_reserve_gbp"] > meta_without_krk["deployable_above_reserve_gbp"] + 15.0
