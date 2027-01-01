#!/usr/bin/env python3
"""Tests for Aureon Sovereign Global Lead Sources, Compliance Gate & Deliverability Guard."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aureon.intelligence.sovereign_global_lead_sources import (
    DEFAULT_ALLOWED_COUNTRIES,
    apply_feedback,
    classify_inbound,
    compliance_gate_lead,
    fetch_global_leads,
    is_role_inbox,
    is_suppressed,
    lead_country,
    parse_pcs_releases,
    parse_ted_notices,
    parse_world_bank_notices,
    run_deliverability_guard,
    suppress,
)
from aureon.intelligence.sovereign_live_revenue_mission_control import SovereignMissionControlDB


def _future(days: int = 20) -> str:
    return (datetime.now(UTC) + timedelta(days=days)).strftime("%Y-%m-%d")


def test_multilingual_role_inbox_and_country_tag() -> None:
    for ok_addr in (
        "procurement@example.gov.uk",
        "upphandling@kalmar.se",
        "inkoop@gemeente.nl",
        "achats@mairie.fr",
        "tenders@council.ie",
        "hankinnat@kaupunki.fi",
    ):
        assert is_role_inbox(ok_addr) is True, ok_addr
    for bad_addr in ("jane.smith@example.com", "noreply@portal.eu", "do-not-reply@x.com", "postmaster@x.com", "not-an-email"):
        assert is_role_inbox(bad_addr) is False, bad_addr
    assert lead_country({"notes": "[CC:FRA] EU TED notice"}) == "FRA"
    assert lead_country({"notes": "legacy uk tender"}) == "GBR"
    assert "GBR" in DEFAULT_ALLOWED_COUNTRIES and "DEU" not in DEFAULT_ALLOWED_COUNTRIES


def test_parsers_ted_wb_pcs() -> None:
    dl = _future(15)
    ted = parse_ted_notices(
        {
            "notices": [
                {
                    "publication-number": "1001-2027",
                    "buyer-name": {"eng": ["City of Gothenburg"]},
                    "notice-title": {"eng": ["Cloud Data Platform"]},
                    "buyer-email": ["upphandling@goteborg.se"],
                    "buyer-country": ["SWE"],
                    "deadline-receipt-tender-date-lot": [f"{dl}+01:00"],
                    "estimated-value-lot": [200000],
                },
                {
                    "publication-number": "1002-2027",
                    "buyer-name": {"deu": ["Stadt Berlin"]},
                    "notice-title": {"deu": ["Software"]},
                    "buyer-email": ["vergabe@berlin.de"],
                    "buyer-country": ["DEU"],
                    "deadline-receipt-tender-date-lot": [dl],
                },
            ]
        }
    )
    assert len(ted) == 2
    assert ted[0]["contact_email"] == "upphandling@goteborg.se"
    assert ted[0]["_country"] == "SWE"
    assert ted[1]["_country"] == "DEU"

    wb = parse_world_bank_notices(
        {
            "procnotices": [
                {
                    "id": "OP999",
                    "contact_email": "procurement@agency.org",
                    "contact_organization": "Digital Agency",
                    "bid_description": "National Software Platform",
                    "contact_ctry_name": "Ireland",
                    "submission_deadline_date": f"{dl}T00:00:00Z",
                    "notice_type": "Invitation for Bids",
                }
            ]
        }
    )
    assert len(wb) == 1 and wb[0]["_country"] == "IRL"

    pcs = parse_pcs_releases(
        {
            "releases": [
                {
                    "tender": {"title": "AI Analytics", "tenderPeriod": {"endDate": dl}},
                    "buyer": {"name": "NHS Scotland"},
                    "parties": [{"contactPoint": {"email": "tenders@nhs.scot"}}],
                }
            ]
        }
    )
    assert len(pcs) == 1 and pcs[0]["contact_email"] == "tenders@nhs.scot"


def test_fetch_global_leads_gates_countries_role_and_suppression(tmp_path: Path) -> None:
    db = SovereignMissionControlDB(db_path=tmp_path / "mc.db")
    suppress(db, "tenders@council.ie", "OPT_OUT")
    dl = _future(15)

    def fake_http(url: str, *, data=None, headers=None, timeout=40.0):
        if "ted.europa.eu" in url:
            body = {
                "notices": [
                    {
                        "publication-number": "2001",
                        "buyer-name": {"eng": ["Dutch Gov"]},
                        "notice-title": {"eng": ["AI Platform"]},
                        "buyer-email": ["inkoop@rijksoverheid.nl"],
                        "buyer-country": ["NLD"],
                        "deadline-receipt-tender-date-lot": [dl],
                    },
                    {
                        "publication-number": "2002",
                        "buyer-name": {"eng": ["German City"]},
                        "notice-title": {"eng": ["ERP"]},
                        "buyer-email": ["vergabe@munich.de"],
                        "buyer-country": ["DEU"],
                        "deadline-receipt-tender-date-lot": [dl],
                    },
                    {
                        "publication-number": "2003",
                        "buyer-name": {"eng": ["Irish Council"]},
                        "notice-title": {"eng": ["Portal"]},
                        "buyer-email": ["tenders@council.ie"],
                        "buyer-country": ["IRL"],
                        "deadline-receipt-tender-date-lot": [dl],
                    },
                    {
                        "publication-number": "2004",
                        "buyer-name": {"eng": ["French Town"]},
                        "notice-title": {"eng": ["CRM"]},
                        "buyer-email": ["john.doe@town.fr"],
                        "buyer-country": ["FRA"],
                        "deadline-receipt-tender-date-lot": [dl],
                    },
                ]
            }
            return 200, json.dumps(body).encode()
        if "worldbank" in url:
            return 200, json.dumps({"procnotices": []}).encode()
        return 200, json.dumps({"releases": []}).encode()

    res = fetch_global_leads(db, ted_pages=1, days=7, http=fake_http)
    assert res["ok"] is True
    assert res["leads_stored"] == 1
    assert res["leads"][0]["contact_email"] == "inkoop@rijksoverheid.nl"
    assert res["rejected"].get("country_not_allowed:DEU", 0) >= 1
    assert res["rejected"].get("suppressed", 0) >= 1
    assert res["rejected"].get("no_role_mailbox_published", 0) >= 1
    assert compliance_gate_lead({"contact_email": "tenders@council.ie", "notes": "[CC:IRL]"}, db.get_controls(), db)["ok"] is False


def test_inbound_feedback_suppression_and_deliverability_guard(tmp_path: Path) -> None:
    db = SovereignMissionControlDB(db_path=tmp_path / "mc.db")
    known = {"procurement@alpha.gov.uk", "inkoop@beta.nl", "achats@gamma.fr"}
    assert classify_inbound("MAILER-DAEMON@host", "Undelivered Mail", "Failed to <procurement@alpha.gov.uk>", known)["kind"] == "bounce"
    assert classify_inbound("inkoop@beta.nl", "Re: Enquiry", "Please unsubscribe us from this list.", known)["kind"] == "opt_out"
    assert classify_inbound("achats@gamma.fr", "Re: Supplier Enquiry", "Thanks, please send your 2-page PDF.", known)["kind"] == "reply"
    assert classify_inbound("someone@random.com", "Hello", "Unrelated mail", known)["kind"] == "ignore"
    assert classify_inbound("noreply@alpha.gov.uk", "Auto", "Auto reply", known)["kind"] == "ignore"

    # Seed 25 dispatched emails + 2 bounces (8% bounce rate -> throttles cap to 25)
    for i in range(25):
        addr = f"proc{i}@org{i}.nl"
        db.upsert_lead({"lead_id": f"l{i}", "source": "EU_TED", "temperature": "HIGH_FIT_ROLE_INBOX", "organization": f"Org {i}", "opportunity_title": "AI", "contact_email": addr, "notes": "[CC:NLD]"})
        db.upsert_outreach_email(
            {
                "email_id": f"e{i}", "lead_id": f"l{i}", "sequence_step": "DAY_0_INTRO",
                "recipient_email": addr, "recipient_org": f"Org {i}", "subject": "Sub",
                "plain_body": "Body", "html_body": "<p>Body</p>", "followup_day3_body": "F3", "followup_day7_body": "F7",
                "writing_score": 95.0, "ai_screening_risk": "LOW", "bcc_director": "gaxlec@gmail.com", "status": "STAGED_READY",
            }
        )
        db.mark_dispatched_live(f"e{i}", f"msg{i}", "")
    db.set_control("daily_send_cap", 300)
    db.set_control("autopilot_dispatch_armed", True)

    fb = apply_feedback(
        db,
        [
            {"from": "MAILER-DAEMON@x", "subject": "Undelivered", "date": "d1", "body": "Recipient <proc0@org0.nl> failed"},
            {"from": "MAILER-DAEMON@x", "subject": "Undelivered", "date": "d2", "body": "Recipient <proc1@org1.nl> failed"},
            {"from": "proc2@org2.nl", "subject": "Re:", "date": "d3", "body": "Afmelden please remove me"},
        ],
    )
    assert fb["bounce"] == 2
    assert fb["opt_out"] == 1
    assert is_suppressed(db, "proc0@org0.nl") is True
    assert is_suppressed(db, "anyone@org2.nl") is True  # whole-domain opt-out!

    dg = run_deliverability_guard(db)
    assert dg["action"] == "throttled_cap_to_25"
    assert db.get_controls()["daily_send_cap"] == 25

    # Add 2 more bounces -> 4/25 = 16% -> pauses autopilot
    apply_feedback(
        db,
        [
            {"from": "MAILER-DAEMON@x", "subject": "Undelivered", "date": "d4", "body": "Recipient <proc3@org3.nl> failed"},
            {"from": "MAILER-DAEMON@x", "subject": "Undelivered", "date": "d5", "body": "Recipient <proc4@org4.nl> failed"},
        ],
    )
    dg2 = run_deliverability_guard(db)
    assert dg2["action"] == "paused_autopilot"
    assert db.get_controls()["autopilot_dispatch_armed"] is False
