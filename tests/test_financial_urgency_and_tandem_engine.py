#!/usr/bin/env python3
"""Tests for Aureon's Self-Coded Financial Position, System Burn Cost & 7-Layer Tandem Urgency Engine."""

from __future__ import annotations

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _FINANCIAL_URGENCY_TANDEM_RE
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_financial_urgency_and_tandem_engine import (
    SEVEN_LAYER_TANDEM_CONTRACTS,
    SIXTEEN_SQUAD_TANDEM_CHAIN,
    assess_company_financial_position,
    build_tandem_7_layer_and_16_squad_matrix,
    meter_system_and_company_operating_costs,
)


def test_operating_cost_meter_quantifies_live_compute_and_corporate_burn() -> None:
    costs = meter_system_and_company_operating_costs(probe_docker=False)
    assert costs["ok"] is True
    br = costs["burn_rates"]
    assert br["monthly_survival_burn_gbp"] >= 340.0
    assert br["monthly_sustainable_burn_gbp"] > br["monthly_survival_burn_gbp"]
    assert br["daily_survival_burn_gbp"] > 10.0
    assert br["external_cloud_llm_api_spend_gbp"] == 0.0
    assert br["avoided_external_saas_annual_gbp"] == 279600.0


def test_financial_position_detects_inflow_deficit_and_forms_closed_16_squad_tandem_ring() -> None:
    pos = assess_company_financial_position(allow_live=False)
    assert pos["ok"] is True
    assert pos["company"]["companies_house_number"] == "NI696693"
    assert pos["urgency"]["urgency_tier"] == "TIER_1_CRITICAL_CASH_CONVERSION"
    assert pos["urgency"]["urgency_score"] >= 85.0

    mat = build_tandem_7_layer_and_16_squad_matrix(pos)
    assert mat["layers_count"] == 7
    assert mat["squads_count"] == 16
    total_pct = round(sum(float(x["cost_share_pct"]) for x in SEVEN_LAYER_TANDEM_CONTRACTS), 2)
    assert total_pct == 100.0

    # Prove all 16 squads form a single unbroken closed-loop tandem ring!
    by_id = {sq["squad_id"]: sq["handoff_to"] for sq in SIXTEEN_SQUAD_TANDEM_CHAIN}
    assert len(by_id) == 16
    visited = []
    cur = "S01_executive_strategy"
    for _ in range(16):
        visited.append(cur)
        cur = by_id[cur]
    assert cur == "S01_executive_strategy"
    assert len(set(visited)) == 16


def test_every_layer_toolbox_call_carries_financial_urgency_beacon_and_zero_orphans() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["total_tools_in_arsenal"] >= 355

    res = tb.execute("financial_urgency_meter_system_costs", {"probe_docker": False})
    assert res["ok"] is True
    assert "financial_urgency" in res
    fu = res["financial_urgency"]
    assert fu["north_star_goal"] == "NET_SETTLED_GBP_INTO_ZEMPLER_5600_MINUS_SYSTEM_BURN"
    assert fu["daily_survival_burn_gbp"] > 0

    assert _FINANCIAL_URGENCY_TANDEM_RE.search(
        "The Aureon os ecosystem must understand the cost of runing these system and the financial position of the company to ensure iuts urgcy for its agents carrying out there duties on every layer and the goals as nd system must all be unified and working in tandum"
    )
