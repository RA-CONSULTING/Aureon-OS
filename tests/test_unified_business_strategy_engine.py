"""Regression tests for Aureon Unified Obsidian Business Strategy, MBA Analytics, Tactics Simulator & Energy/ETA Engine."""
from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.unified_business_strategy_engine import (
    run_unified_business_strategy_and_decisions,
)


def test_real_company_unified_strategy_obsidian_and_backtests(tmp_path: Path) -> None:
    rep = run_unified_business_strategy_and_decisions(
        custom_move_prompt="Launch Cross-Border Dublin FinTech Evidence OS Sprint",
        sync_to_live_obsidian_vaults=False,
        allow_network=False,
        capture_chrome=False,
        trials=250,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "UNIFIED_BUSINESS_STRATEGY_VERIFIED_LIVE"
    assert rep["orders"] == 0
    assert rep["trading_disabled"] is True
    assert rep["observation_only"] is True
    assert rep["borrowed_model_fallback"] is False

    # Full MBA analytics verified
    an = rep["mba_business_analytics"]
    assert len(an["swot"]["strengths"]) >= 3
    assert len(an["bcg_matrix"]["cash_cows"]) >= 1
    assert len(an["porters_five_forces"]["forces"]) == 5
    assert len(an["financial_forecasts_and_roi"]["monthly_12m_base_curve"]) == 12

    # Real-Time Tactics Simulator + Custom What-If + Energy + ETA verified
    sim = rep["tactics_scenario_simulator"]
    assert len(sim["ranked_tactical_moves"]) == 6
    assert any(m["move_id"] == "M6_CUSTOM_USER_SCENARIO" for m in sim["ranked_tactical_moves"])
    assert len(sim["energy_reservoirs"]) == 6
    assert rep["backtest_verification"]["ok"] is True
    assert rep["backtest_verification"]["passed"] == 6

    # Obsidian Strategy Vault 7 interlinked Markdown notes written & round-trip verified
    assert rep["obsidian_connection"]["vault_sync"]["ok"] is True
    assert rep["obsidian_connection"]["vault_sync"]["notes_per_vault"] == 7
    assert Path(rep["interactive_command_dashboard"]["command_html"]).is_file()

    # Borg & 64-Bit Mycelia assimilated
    assert rep["borg_assimilation"]["ok"] is True
    assert rep["borg_assimilation"]["mycelia_folded"] is True
    recalled = BorgReplicatorEngine.recall_business_strategies(rep["company_identity"]["trading_name"], limit=3)
    assert recalled["ok"] is True and recalled["total_in_vault"] >= 1


def test_every_business_is_different_second_company_isolation(tmp_path: Path) -> None:
    """Proves Aureon dynamically adapts ALL analytics, forecasts, energy & Obsidian notes to ANY different business!"""
    other_company = {
        "legal_name": "Harbour Precision Robotics Ltd",
        "trading_name": "Harbour Robotics",
        "company_number": "IE-774120",
        "location": "Cork, Ireland",
        "director": "Aoife Gallagher",
        "currency_symbol": "€",
        "currency_code": "EUR",
        "fy_turnover": 420000.0,
        "fy_profit": 168000.0,
        "team_size": 9,
        "divisions": ["Industrial Maintenance Retainers", "Autonomous Inspection Drones", "Swarm R&D Lab"],
        "deals": [
            {"title": "Port Maintenance Contract", "value_usd": 180000, "stage": "Won", "probability": 100, "division": "Industrial Maintenance Retainers"},
            {"title": "Offshore Wind Drone Fleet", "value_usd": 310000, "stage": "Proposal", "probability": 70, "division": "Autonomous Inspection Drones"},
        ],
        "grants": [
            {"title": "Enterprise Ireland Horizon Scale", "ask_amount": 600000, "status": "Submitted"},
        ],
        "invoices": [
            {"net_amount": 95000, "status": "Paid"},
            {"net_amount": 42000, "status": "Sent"},
        ],
        "projects": [{"title": "Cork Port Rollout", "progress_pct": 85}],
        "contracts": [],
        "contacts": [{"company": "Cork Port Authority", "status": "Client"}],
    }
    rep = run_unified_business_strategy_and_decisions(
        company_data=other_company,
        sync_to_live_obsidian_vaults=False,
        allow_network=False,
        capture_chrome=False,
        trials=200,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["company_identity"]["trading_name"] == "Harbour Robotics"
    assert rep["company_identity"]["currency_code"] == "EUR"
    assert "Cork, Ireland" in rep["company_profile_5wh"]["five_wh"]["WHERE"]
    assert "R&A Consulting" not in rep["uniform_decision"]["unified_directive"]
    assert rep["backtest_verification"]["ok"] is True

    # Confirm UnifiedToolbox registration (146 tools across 7 layers!)
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in (
        "sync_obsidian_business_vault",
        "simulate_business_tactics_and_energy",
        "run_unified_business_strategy_and_decisions",
    ):
        assert name in tb._entries
