#!/usr/bin/env python3
"""Tests for Aureon Sovereign Unified 7-Layer Live Revenue Mission Control (v2 + SSE)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _LIVE_MISSION_CONTROL_RE
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_live_revenue_mission_control import (
    SovereignMissionControlDB,
    check_replies_and_fire_due_followups,
    dispatch_live_outreach_email,
    get_unified_live_dashboard_state,
    run_live_mission_control_cycle,
)


def test_mission_control_decision_chain_and_tamper_detection(tmp_path: Path) -> None:
    dbp = tmp_path / "mc.db"
    db = SovereignMissionControlDB(db_path=dbp)
    db.log_decision(division="DIV-04", layer="operator", tool_name="test_tool", action="Browse", outcome="OK", value_gbp=50000.0)
    db.log_decision(division="DIV-05", layer="operator", tool_name="test_tool2", action="Draft", outcome="OK")
    assert db.verify_decision_chain()["ok"] is True

    with sqlite3.connect(str(dbp)) as con:
        con.execute("UPDATE live_decisions SET outcome=? WHERE decision_id=1", ("TAMPERED",))
    chk = db.verify_decision_chain()
    assert chk["ok"] is False
    assert chk["broken_id"] == 1


def test_mission_control_purge_noise_and_full_offline_v2_cycle(tmp_path: Path) -> None:
    dbp = tmp_path / "mc_cycle.db"
    db = SovereignMissionControlDB(db_path=dbp)
    # Seed noisy non-software facilities tender & portal helpdesk contact -> must be purged!
    db.upsert_lead(
        {
            "lead_id": "noise_fire_alarm",
            "source": "UK_CONTRACTS_FINDER",
            "temperature": "LIVE_TENDER_B2B",
            "organization": "University Example",
            "opportunity_title": "Fire Alarm Maintenance Service",
            "estimated_value_gbp": 150000.0,
            "contact_email": "estates@example.ac.uk",
            "fit_score": 90,
        }
    )
    db.upsert_lead(
        {
            "lead_id": "noise_multiquote",
            "source": "UK_CONTRACTS_FINDER",
            "temperature": "LIVE_TENDER_B2B",
            "organization": "College Example",
            "opportunity_title": "CRM Software Platform",
            "estimated_value_gbp": 200000.0,
            "contact_email": "support@multiquote.com",
            "fit_score": 95,
        }
    )
    purged = db.purge_non_icp_noise()
    assert purged == 2

    rep = run_live_mission_control_cycle(
        allow_live=False,
        create_gmail_drafts=False,
        send_live_proof_email=False,
        auto_fire_top_role_lead=False,
        sync_to_obsidian=False,
        db_path=dbp,
    )
    assert rep["ok"] is True
    assert rep["schema"] == "aureon.sovereign_live_mission_control.v2"
    assert rep["summary"]["leads_total"] >= 2
    assert rep["summary"]["web_pages_browsed"] >= 1
    assert rep["summary"]["emails_total"] >= 2
    assert rep["summary"]["decision_chain_ok"] is True
    assert rep["secrets_exposed"] is False

    fu = check_replies_and_fire_due_followups(allow_live=False, db_path=dbp)
    assert fu["ok"] is True

    st = get_unified_live_dashboard_state(db_path=dbp)
    assert st["ok"] is True
    assert len(st["layers_matrix"]) == 7
    assert len(st["web_browsing_log"]) >= 1
    eid = st["emails"][0]["email_id"]

    # Dry-run Day-0 and Day-3 follow-up preview
    dry0 = dispatch_live_outreach_email(email_id=eid, allow_live_send=False, db_path=dbp)
    assert dry0["ok"] is True and dry0["sent_live"] is False
    dry3 = dispatch_live_outreach_email(email_id=eid, allow_live_send=False, followup_step="DAY_3_FOLLOWUP", db_path=dbp)
    assert dry3["ok"] is True and dry3["step"] == "DAY_3_FOLLOWUP"

    # Duplicate Day-0 send to already-dispatched recipient is strictly blocked
    dup_db = tmp_path / "mc_dup.db"
    ddb = SovereignMissionControlDB(db_path=dup_db)
    ddb.upsert_lead({"lead_id": "ld_a", "source": "TEST", "temperature": "HIGH_FIT_ROLE_INBOX", "organization": "Org A", "opportunity_title": "AI Platform", "contact_email": "procurement@orga.gov.uk", "fit_score": 95})
    ddb.upsert_lead({"lead_id": "ld_b", "source": "TEST", "temperature": "HIGH_FIT_ROLE_INBOX", "organization": "Org A", "opportunity_title": "AI Platform v2", "contact_email": "procurement@orga.gov.uk", "fit_score": 96})
    for eid_x, lid_x in (("em_a", "ld_a"), ("em_b", "ld_b")):
        ddb.upsert_outreach_email({"email_id": eid_x, "lead_id": lid_x, "recipient_email": "procurement@orga.gov.uk", "recipient_org": "Org A", "subject": "Enquiry", "plain_body": "Hello", "html_body": "<p>Hello</p>", "ai_screening_risk": "LOW"})
    ddb.mark_dispatched_live("em_a", "<msg1@test>", "2027-01-04T09:00:00Z")
    blk_dup = dispatch_live_outreach_email(email_id="em_b", allow_live_send=False, db_path=dup_db)
    assert blk_dup["ok"] is False and blk_dup["blocked"] is True and "already contacted" in blk_dup["error"]

    # Kill-switch blocks any send immediately
    db.set_control("kill_switch_engaged", True)
    blk = dispatch_live_outreach_email(email_id=eid, allow_live_send=True, db_path=dbp)
    assert blk["ok"] is False and blk["blocked"] is True


def test_mission_control_toolbox_and_cli_8mc() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = tb.execute("agent_ecosystem_full_arsenal_coverage", {})["result"]
    assert cov["total_tools_in_arsenal"] >= 326
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["unassigned_tools_count"] == 0
    for name in (
        "mission_control_browse_live_web_leads",
        "mission_control_run_live_cycle",
        "mission_control_dispatch_live_outreach",
        "mission_control_dashboard_state",
    ):
        assert tb.inspect(name)["ok"] is True

    prompt = "Create a real-time local PC dashboard to watch all decisions in real time and live website browsing for leads"
    assert _LIVE_MISSION_CONTROL_RE.search(prompt)
    assert not should_start_build_interview(prompt)
