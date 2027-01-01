#!/usr/bin/env python3
"""Tests for Aureon Live Autonomous Revenue, Contracts, Sales, Grants, Tenders & Outreach War Room."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _REVENUE_WAR_ROOM_RE, try_autonomous_cli_dispatch
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.live_autonomous_revenue_war_room import (
    LIVE_GRANT_AND_TENDER_PORTALS,
    SovereignRevenuePipelineCRM,
    generate_outreach_and_bid_packs,
    run_live_autonomous_revenue_war_room,
    scan_live_grants_and_tenders_portals,
)
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage


def test_eight_uk_ni_eu_portals_catalog_and_offline_scan() -> None:
    assert len(LIVE_GRANT_AND_TENDER_PORTALS) == 8
    res = scan_live_grants_and_tenders_portals(allow_network=False)
    assert res["ok"] is True
    assert res["portals_total"] == 8
    assert res["portals_live_verified"] == 0
    streams = {p["stream"] for p in res["portals"]}
    assert {"PUBLIC_TENDER", "UK_GRANT"}.issubset(streams)


def test_six_commercial_bid_and_outreach_packs_and_sqlite_crm(tmp_path: Path) -> None:
    packs = generate_outreach_and_bid_packs(out_dir=tmp_path)
    assert packs["ok"] is True
    assert packs["packs_count"] == 6
    for p in packs["packs"]:
        assert p["ok"] is True
        assert p["ai_screening_risk"] == "LOW"
        assert float(p["writing_score"]) >= 80.0
        assert Path(p["bid_pack_file"]).is_file()

    crm = SovereignRevenuePipelineCRM(tmp_path / "pipeline.sqlite3")
    for p in packs["packs"]:
        row = crm.upsert_opportunity(p)
        assert row["opp_id"] == p["opp_id"]
        assert len(row["entry_sha256"]) == 64

    summary = crm.pipeline_summary()
    assert summary["ok"] is True
    assert summary["opportunities_count"] == 6
    assert summary["gross_pipeline_gbp"] == 410000.0
    assert summary["weighted_expected_cash_energy_gbp"] > 100000.0
    assert summary["estimated_rdec_20pct_bonus_gbp"] > 0.0
    assert summary["total_projected_net_bank_energy_gbp"] > 60000.0
    assert set(summary["by_stream"].keys()) == {"INBOUND_LEAD", "UK_GRANT", "PUBLIC_TENDER", "B2B_ENTERPRISE_PILOT"}


def test_300_unified_tools_zero_orphans_and_borg_vault(tmp_path: Path) -> None:
    tb = UnifiedToolbox()
    names = {t["name"] for t in tb.list_entries(include_vm=True)}
    expected = {
        "revenue_war_room_scan_live_grants_and_tenders",
        "revenue_war_room_prepare_outreach_and_bids",
        "revenue_war_room_get_cash_energy_pipeline",
        "run_live_autonomous_revenue_war_room",
    }
    assert expected.issubset(names)
    assert len(names) >= 300

    cov = audit_full_arsenal_coverage()
    assert cov["ok"] is True
    assert cov["total_tools_in_arsenal"] >= 300
    assert cov["unassigned_tools_count"] == 0
    assert cov["layers_covered"] == 7
    assert cov["arsenal_coverage_pct"] == 100.0
    for tname in expected:
        assert _classify_tool_to_squad(tname, "intelligence_and_oss", []) == "S06_crm_sales_rpa"

    vpath = tmp_path / "borg_rev.jsonl"
    assimilated = BorgReplicatorEngine.assimilate_revenue_war_room(
        {
            "run_id": "rev_test_01",
            "portals_live_verified": 8,
            "opportunities_count": 6,
            "gross_pipeline_gbp": 410000.0,
            "weighted_cash_energy_gbp": 135300.0,
            "projected_net_bank_energy_gbp": 115000.0,
            "divisions_active": 6,
            "qc_mean_score": 97.5,
        },
        vault_path=vpath,
    )
    assert assimilated["ok"] is True
    recalled = BorgReplicatorEngine.recall_revenue_war_rooms(limit=3, vault_path=vpath)
    assert recalled["ok"] is True
    assert recalled["total_in_vault"] == 1
    assert recalled["matches"][0]["gross_pipeline_gbp"] == 410000.0
    assert recalled["matches"][0]["external_emails_auto_sent"] == 0


def test_cli_routing_interviewer_bypass_and_offline_end_to_end(tmp_path: Path) -> None:
    prompt = "put all agents on live autonomous execution to win contracts sales and grants and tenders"
    assert _REVENUE_WAR_ROOM_RE.search(prompt) is not None
    assert _REVENUE_WAR_ROOM_RE.search("win contacts sales and grants and tender") is not None
    assert should_start_build_interview(prompt) is False

    rep = run_live_autonomous_revenue_war_room(
        allow_network=False,
        allow_live_accounts=False,
        stage_gmail_review_draft=False,
        send_director_action_pack=False,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "LIVE_AUTONOMOUS_REVENUE_WAR_ROOM_ACTIVE"
    assert len(rep["divisions_execution"]) == 6
    assert all(d["ok"] for d in rep["divisions_execution"])
    assert rep["external_emails_auto_sent"] == 0
    assert rep["bank_transfers_executed"] == 0
    assert rep["ad_spend_authorized_gbp"] == 0.0
    assert rep["orders"] == 0
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()

    cli_res = try_autonomous_cli_dispatch(prompt, None, allow_network=False)
    assert cli_res is not None
    assert cli_res["ok"] is True
    assert cli_res["mode"] == "live_autonomous_revenue_war_room"
    assert "external_emails_auto_sent=0" in cli_res["reply"]
