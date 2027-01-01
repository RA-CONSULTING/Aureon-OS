#!/usr/bin/env python3
"""Tests for Aureon Sovereign Live Revenue Mission Control, UK Lead Browser & Local PC Server."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _LIVE_MISSION_CONTROL_RE
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_live_revenue_mission_control import (
    SovereignMissionControlDB,
    dispatch_live_outreach_email,
    get_unified_live_dashboard_state,
    run_live_mission_control_cycle,
)


def test_mission_control_decision_chain_and_kill_switch(tmp_path: Path) -> None:
    dbp = tmp_path / "mc.db"
    db = SovereignMissionControlDB(db_path=dbp)
    db.log_decision(division="DIV-04", layer="operator", tool_name="test_tool", action="Browse", outcome="OK", value_gbp=50000.0)
    db.log_decision(division="DIV-05", layer="operator", tool_name="test_tool2", action="Draft", outcome="OK")
    assert db.verify_decision_chain()["ok"] is True

    # Tamper 1 row directly and confirm immediate SHA-256 detection
    with sqlite3.connect(str(dbp)) as con:
        con.execute("UPDATE live_decisions SET outcome=? WHERE decision_id=1", ("TAMPERED",))
    chk = db.verify_decision_chain()
    assert chk["ok"] is False
    assert chk["broken_id"] == 1


def test_mission_control_full_offline_cycle_and_kill_switch_block(tmp_path: Path) -> None:
    dbp = tmp_path / "mc_cycle.db"
    rep = run_live_mission_control_cycle(
        allow_live=False,
        create_gmail_drafts=False,
        send_live_proof_email=False,
        sync_to_obsidian=False,
        db_path=dbp,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "LIVE_REVENUE_MISSION_CONTROL_OPERATIONAL"
    assert rep["summary"]["leads_total"] >= 2
    assert rep["summary"]["emails_total"] >= 2
    assert rep["summary"]["decision_chain_ok"] is True
    assert rep["secrets_exposed"] is False

    st = get_unified_live_dashboard_state(db_path=dbp)
    assert st["ok"] is True
    assert st["kpis"]["leads_discovered"] >= 2
    eid = st["emails"][0]["email_id"]

    # Dry-run dispatch preview works cleanly
    dry = dispatch_live_outreach_email(email_id=eid, allow_live_send=False, db_path=dbp)
    assert dry["ok"] is True and dry["sent_live"] is False

    # Kill-switch blocks any send immediately
    SovereignMissionControlDB(db_path=dbp).set_control("kill_switch_engaged", True)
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
