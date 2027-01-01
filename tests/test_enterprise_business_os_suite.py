#!/usr/bin/env python3
"""Permanent E2E test suite for Aureon-OS 10-Application Enterprise Business OS & CRM SaaS
and Guided Build Interviewer company metadata hydration."""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["AUREON_DISABLE_WINDOW_SPAWN"] = "1"


def test_enterprise_privacy_redaction_and_spec_hydration(tmp_path: Path) -> None:
    from aureon.intelligence.enterprise_suite_builder import (
        _redact_sensitive_text,
        build_enterprise_company_spec,
        is_enterprise_business_suite_request,
    )

    masked = _redact_sensitive_text("Sort 08-71-99 Acct: 10175600 VAT: 469976605 UTR 5851128031")
    assert "08-71-99" not in masked
    assert "10175600" not in masked
    assert "469976605" not in masked
    assert "5851128031" not in masked

    profile_file = tmp_path / "company.json"
    profile_file.write_text(
        json.dumps(
            {
                "legal_name": "R&A Consulting and Brokerage Services Ltd",
                "trading_name": "Aureon Zorza Technologies",
                "company_number": "NI696693",
                "location": "Belfast, Northern Ireland, UK",
                "currency_symbol": "£",
                "currency_code": "GBP",
                "vat_rate_pct": 20,
                "fy2026_turnover": 100497,
                "fy2026_profit": 59297,
            }
        ),
        encoding="utf-8",
    )

    assert is_enterprise_business_suite_request("build me a full crm saas and business software solution for my company")
    spec = build_enterprise_company_spec(
        "build full crm saas",
        vertical={"key": "crm", "title": "CRM", "slug": "crm"},
        build_context={"enterprise_suite": True, "metadata_file": str(profile_file)},
    )
    assert spec["legal_name"] == "R&A Consulting and Brokerage Services Ltd"
    assert spec["trading_name"] == "Aureon Zorza Technologies"
    assert spec["company_number"] == "NI696693"
    assert spec["currency_symbol"] == "£"
    assert spec["vat_rate_pct"] == 20


def test_guided_interview_company_metadata_and_live_tweak_and_build(tmp_path: Path) -> None:
    from aureon.intelligence.enterprise_suite_builder import is_enterprise_business_suite_request
    from aureon.intelligence.fullstack_builder import materialize_and_backtest_fullstack_app
    from aureon.intelligence.interactive_build_interviewer import (
        clear_interview,
        try_interactive_build_interview,
    )

    peer = "pytest_enterprise_walkthrough"
    clear_interview(peer)
    try:
        # Turn 1: Simple non-technical prompt triggers Guided Interview Round 1
        r1 = try_interactive_build_interview(
            "build me a full crm saas and business software solution for my company",
            peer_id=peer,
            prior_turns=[],
        )
        assert r1 is not None and r1["mode"] == "interactive_build_interview_q1"

        # Turn 2: Natural company answer preserves legal name, trading name, reg#, GBP, and enterprise suite flag
        r2 = try_interactive_build_interview(
            "It is for R&A Consulting and Brokerage Services Ltd trading as Aureon Zorza Technologies "
            "(NI696693, Belfast, GBP £). We need 2D all of the above: CRM contacts, brokerage pipeline, "
            "UKRI grants war room, UK VAT invoicing, projects, tickets, team tasks, 3C enterprise.",
            peer_id=peer,
            prior_turns=[{"role": "user", "content": "build me a full crm saas"}],
        )
        assert r2 is not None and r2["mode"] == "interactive_build_interview_schematic"
        sch2 = r2["extra"]["interview_schematic"]
        assert sch2["title"] == "R&A Consulting and Brokerage Services Ltd"
        assert sch2["trading_name"] == "Aureon Zorza Technologies"
        assert sch2["company_number"] == "NI696693"
        assert sch2["currency_code"] == "GBP"
        assert sch2["enterprise_suite"] is True

        # Turn 3: Live schematic tweak adds Evidence Vault + Live API WITHOUT overwriting legal company name
        r3 = try_interactive_build_interview(
            "Also add a Contracts & Evidence OS Compliance Vault for our team and a Live REST API Explorer.",
            peer_id=peer,
            prior_turns=[{"role": "user", "content": "t1"}, {"role": "assistant", "content": "a1"}],
        )
        assert r3 is not None and r3["mode"] == "interactive_build_interview_schematic"
        sch3 = r3["extra"]["interview_schematic"]
        assert sch3["title"] == "R&A Consulting and Brokerage Services Ltd"
        assert any("compliance vault" in f.lower() for f in sch3["features"])
        assert any("api explorer" in f.lower() for f in sch3["features"])
    finally:
        clear_interview(peer)

    # Materialize into isolated tmp_path and verify 14/14 Live HTTP + VAT + SHA-256 + Restart back-test + Cargo test
    assert is_enterprise_business_suite_request("build full crm saas", {"enterprise_suite": True})
    res = materialize_and_backtest_fullstack_app(
        "Build a 10-app enterprise CRM SaaS and business software suite for R&A Consulting and Brokerage Services Ltd "
        "trading as Aureon Zorza Technologies (NI696693, Belfast, GBP £) with Python, Rust, SQLite.",
        allow_network=False,
        output_root=tmp_path,
        build_context={
            "enterprise_suite": True,
            "company_profile": {
                "legal_name": "R&A Consulting and Brokerage Services Ltd",
                "trading_name": "Aureon Zorza Technologies",
                "company_number": "NI696693",
                "location": "Belfast, Northern Ireland, UK",
                "currency_symbol": "£",
                "currency_code": "GBP",
                "vat_rate_pct": 20,
            },
        },
    )
    assert res["ok"] is True, f"Build failed: {res.get('backtest_receipt')}"
    bt = res["backtest_receipt"]
    assert bt["security_audit_ok"] is True
    assert bt["js_syntax_ok"] is True
    assert bt["backtest_ok"] is True
    assert bt["backtest_passed"] == 24 and bt["backtest_total"] == 24
    assert bt["restart_persistence_verified"] is True
    assert (Path(res["project_dir"]) / "docs" / "FORTUNE500_SETUP_AND_WALKTHROUGH.md").is_file()
    assert "FAIL" not in str(bt.get("rust_check", ""))
