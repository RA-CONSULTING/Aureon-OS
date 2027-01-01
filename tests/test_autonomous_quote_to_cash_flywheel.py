#!/usr/bin/env python3
"""Tests for Aureon Autonomous Quote-to-Cash, Director-Email-Command & Business Daemon Flywheel."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import (
    _QUOTE_TO_CASH_FLYWHEEL_RE,
    try_autonomous_cli_dispatch,
)
from aureon.intelligence.autonomous_quote_to_cash_flywheel import (
    SovereignQuoteToCashLedger,
    classify_inbound_email_intelligence,
    qualify_business_mailbox_leads,
    run_autonomous_quote_to_cash_flywheel,
    scan_director_email_commands,
)
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_ai_email_intelligence_filters_cold_vendor_pitches_and_recognizes_director() -> None:
    # Real Vab Media LLC AI receptionist cold pitch -> MUST be filtered as OUTBOUND_VENDOR_PITCH!
    c_spam = classify_inbound_email_intelligence(
        sender="SRC Engineering website <enquiries@srcengineering.co.uk>",
        subject="Website enquiry from Jevr Jonas",
        body="Name: Jevr Jonas Company: Vab Media LLC. Every missed call at SRC Engineering is a potential booking. I made an AI receptionist.",
    )
    assert c_spam["classification"] == "OUTBOUND_VENDOR_PITCH"
    assert c_spam["is_vendor_spam"] is True
    assert c_spam["is_genuine_buyer_lead"] is False

    # Real Director approval email from gaxlec@gmail.com -> DIRECTOR_DIRECTIVE
    c_dir = classify_inbound_email_intelligence(
        sender="GARY LECKEY <gaxlec@gmail.com>",
        subject="Re: Aureon OS Web Agency Live Corporate Website Upgrade",
        body="I approve your publishing the new updated and I auto approval for what ever you need to do to carry out your mission",
    )
    assert c_dir["classification"] == "DIRECTOR_DIRECTIVE"
    assert c_dir["director_approval_detected"] is True

    # Real buyer enquiry -> GENUINE_BUYER_LEAD
    c_buy = classify_inbound_email_intelligence(
        sender="ops@belfastprecision.co.uk",
        subject="Need a quote for private AI workflow deployment",
        body="We are looking to hire a Belfast engineering team with a budget of £25,000 for private automation.",
    )
    assert c_buy["classification"] == "GENUINE_BUYER_LEAD"
    assert c_buy["is_genuine_buyer_lead"] is True
    assert c_buy["is_vendor_spam"] is False


def test_offline_director_scan_lead_qual_and_q2c_sqlite(tmp_path: Path) -> None:
    dc = scan_director_email_commands(allow_live=False)
    assert dc["ok"] is True
    assert dc["website_publish_approved_by_director"] is True
    assert dc["secrets_exposed"] is False

    lq = qualify_business_mailbox_leads(allow_live=False)
    assert lq["ok"] is True
    assert lq["vendor_spam_filtered_count"] == 2
    assert lq["security_alerts_count"] == 1

    ledger = SovereignQuoteToCashLedger(tmp_path / "q2c.sqlite3")
    row = ledger.upsert_deal(
        {
            "deal_id": "Q2C_TEST_01",
            "title": "UK Pilot Contract",
            "stream": "B2B_ENTERPRISE_PILOT",
            "target_counterparty": "Belfast Client",
            "owning_division": "DIV-04 Commercial",
            "gross_value_gbp": 24000.0,
            "win_probability_pct": 50.0,
            "stage": "INVOICED_SUMUP_READY",
            "payment_rail": "SUMUP_HOSTED_PAY",
            "invoice_number": "INV-001",
        }
    )
    assert len(row["deal_sha256"]) == 64
    assert row["weighted_cash_energy_gbp"] == 12000.0
    sm = ledger.summary()
    assert sm["deals_count"] == 1
    assert sm["gross_pipeline_gbp"] == 24000.0


def test_308_tools_zero_orphans_borg_cli_8ac_and_daemon(tmp_path: Path) -> None:
    tb = UnifiedToolbox()
    names = {t["name"] for t in tb.list_entries(include_vm=True)}
    expected = {
        "quote_to_cash_scan_director_email_commands",
        "quote_to_cash_qualify_mailbox_leads",
        "quote_to_cash_get_pipeline_state",
        "run_autonomous_quote_to_cash_flywheel",
    }
    assert expected.issubset(names)
    assert len(names) >= 308

    cov = audit_full_arsenal_coverage()
    assert cov["ok"] is True
    assert cov["total_tools_in_arsenal"] >= 308
    assert cov["unassigned_tools_count"] == 0
    assert cov["layers_covered"] == 7
    for tname in expected:
        assert _classify_tool_to_squad(tname, "intelligence_and_oss", []) == "S06_crm_sales_rpa"

    vpath = tmp_path / "borg_q2c.jsonl"
    ass = BorgReplicatorEngine.assimilate_quote_to_cash_flywheel(
        {
            "run_id": "q2c_test_01",
            "real_sumup_net_gbp": 6081.76,
            "q2c_gross_pipeline_gbp": 395000.0,
            "q2c_weighted_gbp": 106900.0,
            "vendor_spam_filtered": 2,
            "director_directives_verified": 1,
            "qc_mean_score": 100.0,
        },
        vault_path=vpath,
    )
    assert ass["ok"] is True
    rec = BorgReplicatorEngine.recall_quote_to_cash_flywheels(limit=3, vault_path=vpath)
    assert rec["total_in_vault"] == 1
    assert rec["matches"][0]["real_sumup_net_gbp"] == 6081.76

    prompt = "run the autonomous quote-to-cash flywheel and check director email approvals"
    assert _QUOTE_TO_CASH_FLYWHEEL_RE.search(prompt) is not None
    assert should_start_build_interview(prompt) is False

    rep = run_autonomous_quote_to_cash_flywheel(
        allow_live=False,
        send_director_digest=False,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "AUTONOMOUS_QUOTE_TO_CASH_FLYWHEEL_LIVE"
    assert rep["external_emails_auto_sent"] == 0
    assert rep["outgoing_payments_executed"] == 0
    assert rep["unbacked_remote_writes"] == 0
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()

    cli_res = try_autonomous_cli_dispatch(prompt, None, allow_network=False)
    assert cli_res is not None
    assert cli_res["ok"] is True
    assert cli_res["mode"] == "autonomous_quote_to_cash_flywheel"
    assert "unbacked_remote_writes=0" in cli_res["reply"]

    p_daemon = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "aureon_autonomous_business_daemon.py"), "--once", "--offline"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=45,
        check=False,
    )
    assert p_daemon.returncode == 0
    assert "AUTONOMOUS_QUOTE_TO_CASH_FLYWHEEL_LIVE" in p_daemon.stdout
