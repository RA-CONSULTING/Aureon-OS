#!/usr/bin/env python3
"""Tests for Aureon Executive Autopilot Mandate, Anti-Slop Corporate Email & Voice/Video Explainer Studio."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import (
    _EXECUTIVE_AUTOPILOT_BRIEFING_RE,
    try_autonomous_cli_dispatch,
)
from aureon.intelligence.company_structure_system import send_director_executive_briefing
from aureon.intelligence.executive_autopilot_briefing_studio import (
    ExecutiveAutopilotPolicyEngine,
    compose_formal_corporate_email,
    generate_executive_voice_and_video_briefing,
    run_executive_autopilot_briefing_studio,
)
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage


def test_mandate_persistence_formal_email_and_system_wide_upgrade(tmp_path: Path) -> None:
    eng = ExecutiveAutopilotPolicyEngine(tmp_path)
    mandate = eng.record_director_mandate(cadence_minutes=60, voice_and_video_updates=True)
    assert mandate["ok"] is True
    assert mandate["mandate_level"] == "FULL_EXECUTIVE_AUTOPILOT_WITH_LEGAL_SAFETY_FLOOR"
    assert len(mandate["mandate_sha256"]) == 64

    dec = eng.log_top_level_decision(
        run_id="auto_t1",
        category="TREASURY",
        title="SumUp Settled Payouts Reconciled",
        outcome="£6,081.76 reconciled into UK FRS 102 with £0.00 variance.",
        status="EXECUTED_ON_AUTOPILOT",
        financial_impact_gbp=6081.76,
    )
    assert len(dec["decision_sha256"]) == 64
    assert len(eng.recent_decisions(limit=5)) == 1

    em = compose_formal_corporate_email(
        subject="Aureon Executive Update",
        executive_summary=(
            "All six divisions completed today's operational cycle cleanly. "
            "We reconciled £6,081.76 in real SumUp net payouts to Zempler Bank with zero variance, "
            "filtered three cold vendor pitches from your mailboxes, and kept all eight UK and "
            "Northern Ireland grant portals verified live alongside your £395,000 pipeline."
        ),
        top_decisions=[dec],
        kpi={"sumup_net_gbp": 6081.76, "sumup_payouts": 633, "q2c_gross_gbp": 395000.0, "q2c_weighted_gbp": 106900.0, "portals_live": 8, "spam_filtered": 3, "total_tools": 312},
        run_id="auto_t1",
        out_dir=tmp_path,
    )
    assert em["ok"] is True
    assert em["ai_screening_risk"] == "LOW"
    assert em["has_ascii_slop"] is False
    assert len(em["inline_images"]) == 5
    assert len(em["extra_headers"]) >= 12
    assert "NI696693" in em["html_body"]
    assert "cid:aureon_crest" in em["html_body"]
    assert Path(em["preview_html_path"]).is_file()

    # Verify system-wide send_director_executive_briefing uses the new anti-slop HTML formatter!
    dry = send_director_executive_briefing(
        subject="System Wide Upgrade Check",
        executive_summary="All divisions executed cleanly with zero pending issues.",
        action_items=["Review staged quarterly packs"],
        high_priority_inquiries=[],
        system_snapshot={"total_tools": 312, "mailboxes_connected": 5},
        allow_live_send=False,
    )
    assert dry["ok"] is True
    assert dry["multipart_html"] is True
    assert dry["has_ascii_slop"] is False
    assert dry["inline_icons_count"] == 5


def test_real_mp3_voice_and_1080p_mp4_video_explainer(tmp_path: Path) -> None:
    media = generate_executive_voice_and_video_briefing(
        run_id="auto_media_t1",
        kpi={"sumup_net_gbp": 6081.76, "sumup_gross_gbp": 6207.11, "sumup_fees_gbp": 125.35, "sumup_payouts": 633, "q2c_gross_gbp": 395000.0, "q2c_weighted_gbp": 106900.0, "portals_live": 8, "spam_filtered": 3, "security_alerts": 5},
        top_decisions=[{"title": "SumUp Bank Reconciled", "outcome": "£6,081.76 reconciled.", "status": "EXECUTED_ON_AUTOPILOT"}],
        out_dir=tmp_path,
        allow_sapi=False,
    )
    assert media["ok"] is True
    assert Path(media["voice_mp3_path"]).is_file()
    assert Path(media["video_mp4_path"]).is_file()
    assert media["video_resolution"] == "1920x1080"
    assert media["voice_mp3_kb"] > 10.0
    assert media["video_mp4_kb"] > 30.0


def test_312_tools_zero_orphans_borg_and_cli_8ad(tmp_path: Path) -> None:
    tb = UnifiedToolbox()
    names = {t["name"] for t in tb.list_entries(include_vm=True)}
    expected = {
        "autopilot_record_director_mandate",
        "autopilot_generate_voice_and_video_explainer",
        "autopilot_compose_formal_corporate_email",
        "run_executive_autopilot_briefing_studio",
    }
    assert expected.issubset(names)
    assert len(names) >= 312

    cov = audit_full_arsenal_coverage()
    assert cov["ok"] is True
    assert cov["total_tools_in_arsenal"] >= 312
    assert cov["unassigned_tools_count"] == 0
    assert cov["layers_covered"] == 7
    for tname in expected:
        assert _classify_tool_to_squad(tname, "intelligence_and_oss", []) == "S01_executive_strategy"

    vpath = tmp_path / "borg_auto.jsonl"
    ass = BorgReplicatorEngine.assimilate_autopilot_briefing(
        {
            "run_id": "auto_t1",
            "mandate_level": "FULL_EXECUTIVE_AUTOPILOT_WITH_LEGAL_SAFETY_FLOOR",
            "writing_score": 96.5,
            "ai_screening_risk": "LOW",
            "voice_mp3_kb": 550.0,
            "video_mp4_kb": 1800.0,
            "decisions_logged": 4,
        },
        vault_path=vpath,
    )
    assert ass["ok"] is True
    rec = BorgReplicatorEngine.recall_autopilot_briefings(limit=3, vault_path=vpath)
    assert rec["total_in_vault"] == 1
    assert rec["matches"][0]["ai_screening_risk"] == "LOW"

    prompt = "activate full executive autopilot and send voice notes and video explainers with formal email signatures and icons"
    assert _EXECUTIVE_AUTOPILOT_BRIEFING_RE.search(prompt) is not None
    assert should_start_build_interview(prompt) is False

    rep = run_executive_autopilot_briefing_studio(
        allow_live=False,
        send_live_email=False,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "EXECUTIVE_AUTOPILOT_VOICE_VIDEO_EMAIL_LIVE"
    assert rep["corporate_email"]["has_ascii_slop"] is False
    assert rep["external_emails_auto_sent"] == 0
    assert rep["outgoing_payments_executed"] == 0

    cli_res = try_autonomous_cli_dispatch(prompt, None, allow_network=False)
    assert cli_res is not None
    assert cli_res["ok"] is True
    assert cli_res["mode"] == "executive_autopilot_briefing_studio"
    assert "ascii_slop=False" in cli_res["reply"]
