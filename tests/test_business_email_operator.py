"""Tests for Aureon's Business Email Operator (offline, mocked gmail CLI)."""
from __future__ import annotations

from unittest.mock import patch

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.integrations import business_email_operator as beo

TABLE = (
    "ID                From                            Subject                                   Date\n"
    "----------------  ------------------------------  ----------------------------------------  ----\n"
    "1a2d1b9e7fdf21e6  Vercel <notifications@verce...  Production deployment failed for aure...  Fri, 1 Jan 2027\n"
    "1a2b8c01848a7a1b  Andrew Kemeklis <andrew.kem...  Re: Research Collaboration?               Sun, 27 Dec 2026\n"
    "1a2d1a90b119e5f8  BookBub <info@bookbub.com>      Your ebook bargains for Friday            Fri, 1 Jan 2027\n"
)


def test_parse_and_triage():
    rows = beo.parse_message_table(TABLE)
    assert len(rows) == 3
    cats = [beo.triage_message(r)["category"] for r in rows]
    assert cats == ["ops_alert", "lead_or_client", "newsletter_or_promo"]


def test_monitor_read_drafts_and_triage_summary():
    raw_msg = (
        "Date: Fri, 1 Jan 2027 14:49:10 +0000\n"
        "From: Vercel <notifications@vercel.com>\n"
        "To: gaxlec@gmail.com\n"
        "Subject: Production deployment failed for aureon-trading\n"
        "---\nBuild error: uv pip install exited with 1\n"
    )
    raw_drafts = "ID  SUBJECT\nr999111222  Draft reply to Andrew Kemeklis\n"

    def fake(args, timeout=30):
        if args[1] == "search":
            return True, TABLE, ""
        if args[1] == "get":
            return True, raw_msg, ""
        if args[1] == "drafts":
            return True, raw_drafts, ""
        return False, "", "unexpected"

    with patch.object(beo, "_run", side_effect=fake):
        summ = beo.triage_and_summarize_inbox(max_messages=5, read_top_urgent=True)
    assert summ["ok"] and summ["total"] == 3
    assert len(summ["high_priority"]) == 2
    assert summ["messages"][-1]["priority"] == "LOW"
    assert summ["top_urgent_preview"]["ok"] is True
    assert "uv pip install" in summ["top_urgent_preview"]["body"]
    assert summ["drafts_summary"]["count"] == 1


def test_send_requires_approval_else_draft():
    calls = []

    def fake(args, timeout=30):
        calls.append(args[1])
        return True, "Sent: ID=abc123def456 Thread=abc", ""

    with patch.object(beo, "_run", side_effect=fake):
        d = beo.create_business_email_draft(to="a@example.com", subject="Hi 50%", body="x")
        s = beo.send_business_email(to="a@example.com", subject="Hi", body="x", approved=True)
    assert d["action"] == "draft_created" and calls[0] == "create-draft"
    assert s["action"] == "sent" and calls[1] == "send"
    assert beo.send_business_email(to="bad", subject="x", body="y")["ok"] is False


def test_custom_domain_mailbox_fails_closed_without_approval_or_vault():
    blocked = beo.send_custom_domain_email(to="a@example.com", subject="Test", body="Hi", approved=False)
    assert blocked["ok"] is False and blocked.get("blocked") is True
    with patch.object(beo, "_load_custom_mailbox_runtime", return_value=None):
        st = beo.test_custom_domain_mailbox_connection()
        mon = beo.monitor_custom_domain_inbox()
    assert st["ok"] is False and st["configured"] is False and st["secrets_exposed"] is False
    assert mon["ok"] is False and mon["configured"] is False


def test_all_business_email_and_website_tools_registered():
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 276
    for name, layer, eff in (
        ("office_monitor_business_inbox", "office", "read_only"),
        ("office_monitor_all_business_mailboxes", "office", "read_only"),
        ("office_read_business_email", "office", "read_only"),
        ("office_list_business_drafts", "office", "read_only"),
        ("office_create_business_email_draft", "office", "external_mutation"),
        ("office_send_business_email", "office", "external_mutation"),
        ("office_business_email_roundtrip_selftest", "office", "external_mutation"),
        ("website_audit_corporate_site", "operator", "read_only"),
        ("website_check_live_vs_local_drift", "operator", "read_only"),
        ("website_build_homepl_release_package", "operator", "local_mutation"),
        ("business_credential_vault_status", "operator", "read_only"),
    ):
        info = tb.inspect(name)
        assert info["ok"], f"Missing tool {name}"
        assert info["layer"] == layer
        assert info["effect"] == eff
