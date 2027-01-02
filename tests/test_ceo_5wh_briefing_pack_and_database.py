#!/usr/bin/env python3
"""End-to-end verification for Aureon CEO-Level 5W+H Structured Briefs, Anti-Overload Cognitive Budget, CEO Pack & Operational Database."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def test_ceo_5wh_database_sync_and_explicit_time_who_what_where_when_how(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_ceo_5wh_briefing_and_ledger_engine import (
        query_ceo_5wh_ledger,
        synchronize_ceo_5wh_database_from_live_systems,
    )

    db_file = tmp_path / "ceo_5wh_test.db"
    snap = synchronize_ceo_5wh_database_from_live_systems(db_path=db_file)
    assert snap["ok"] is True
    c = snap["counts"]
    assert c["done_total"] >= 1
    assert c["going_on_total"] >= 1
    assert c["agent_divisions_rolled_up"] == 6
    assert c["systems_built_total"] >= 1

    required_5wh = (
        "time_utc",
        "time_belfast",
        "who_agent_or_division",
        "who_counterparty",
        "what_action",
        "where_channel_or_system",
        "when_milestone_or_due",
        "how_method_and_proof",
    )
    for row in snap["done"] + snap["going_on"] + snap["needs_to_be_done"]:
        for col in required_5wh:
            assert str(row.get(col) or "").strip(), f"Missing 5W+H field {col} in {row}"

    q_done = query_ceo_5wh_ledger(pillar="DONE", limit=5, sync_first=False, db_path=db_file)
    assert q_done["ok"] is True
    assert len(q_done["done"]) <= 5


def test_anti_overload_cognitive_budget_and_delta_deduplication(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_ceo_5wh_briefing_and_ledger_engine import (
        MAX_CEO_PROSE_WORDS,
        SovereignCEO5WHLedgerDB,
        enforce_ceo_anti_overload_budget,
        log_custom_5wh_or_reply_event,
    )

    db_file = tmp_path / "overload_test.db"
    # Log 55 synthetic items + 8 reply outcomes to stress-test anti-overload filtering
    for i in range(55):
        stage = "DONE" if i < 25 else ("GOING_ON" if i < 40 else "NEEDS_TO_BE_DONE")
        log_custom_5wh_or_reply_event(
            record_type="5wh_item",
            payload={
                "item_id": f"stress_item_{i:03d}",
                "lifecycle_stage": stage,
                "category": "REVENUE",
                "materiality_score": 40 + (i % 58),
                "requires_ceo_action": (i == 54),
                "who_agent_or_division": "DIV-04 · S06 Commercial SDR",
                "who_counterparty": f"Enterprise Buyer #{i}",
                "what_action": f"Executed commercial action #{i} with verified delivery",
                "where_channel_or_system": "aureon@aureonzorzatechnologies.pl -> Buyer",
                "when_milestone_or_due": "02 Jan 2027 09:30 GMT",
                "how_method_and_proof": f"SMTP 587 STARTTLS receipt #{i}",
            },
            db_path=db_file,
        )
    for j in range(8):
        log_custom_5wh_or_reply_event(
            record_type="reply_outcome",
            payload={
                "reply_id": f"stress_reply_{j:02d}",
                "who_replied": f"Director Contact #{j}",
                "who_org": f"Client Org #{j}",
                "where_mailbox_or_channel": "gary@aureonzorzatechnologies.com",
                "subject_or_topic": f"Pilot Proposal Follow-Up #{j}",
                "reply_classification": "WARM_BUYER_REPLY",
                "what_came_of_it": "Auto-follow-ups halted; 45m pilot walkthrough slot offered.",
                "next_step_when": "Next Tuesday 10:00 GMT",
                "pipeline_impact_gbp": 45000.0,
            },
            db_path=db_file,
        )

    db = SovereignCEO5WHLedgerDB(db_path=db_file)
    snap = db.snapshot()
    assert snap["counts"]["total_database_records"] == 63

    bud = enforce_ceo_anti_overload_budget(snap, max_rows_per_section=5)
    assert bud["ok"] is True
    assert bud["bluf_word_count"] <= MAX_CEO_PROSE_WORDS
    assert bud["estimated_read_time_sec"] <= 90
    assert len(bud["done_top"]) == 5
    assert len(bud["going_on_top"]) == 5
    assert len(bud["needs_to_be_done_top"]) == 5
    assert len(bud["replies_and_outcomes_top"]) == 5
    assert bud["overload_items_compressed_to_ledger"] >= 40

    # Mark the initial Top-5 DONE items as reported, then confirm fresh unreported DONE items rise to the top next cycle!
    first_done_ids = [r["item_id"] for r in bud["done_top"]]
    db.record_brief_edition(
        {
            "brief_id": "CEO-TEST-001",
            "issued_utc": "2027-01-02T09:45:00Z",
            "prose_words": bud["bluf_word_count"],
            "reading_time_sec": bud["estimated_read_time_sec"],
            "overload_prevented_items": bud["overload_items_compressed_to_ledger"],
            "done_count": 25,
            "going_on_count": 15,
            "needs_done_count": 15,
            "replies_count": 8,
            "builds_count": 0,
            "pdf_pack_path": "pack.pdf",
            "xlsx_ledger_path": "ledger.xlsx",
            "docx_memo_path": "memo.docx",
            "standards_score": 100.0,
            "sha256_seal": "abc123",
        },
        reported_done_ids=first_done_ids,
    )
    bud2 = enforce_ceo_anti_overload_budget(db.snapshot(), max_rows_per_section=5)
    second_done_ids = [r["item_id"] for r in bud2["done_top"]]
    assert set(first_done_ids).isdisjoint(set(second_done_ids))


def test_forge_ceo_pack_two_page_signed_pdf_five_tab_xlsx_and_docx(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_ceo_5wh_briefing_and_ledger_engine import (
        forge_ceo_executive_briefing_pack,
    )
    from aureon.intelligence.sovereign_office_suite import (
        validate_docx_file,
        validate_pdf_file,
        validate_xlsx_file,
    )

    rep = forge_ceo_executive_briefing_pack(
        max_rows_per_section=5,
        upload_to_gdrive=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
        db_path=tmp_path / "pack_ledger.db",
    )
    assert rep["ok"] is True
    assert rep["standards_audit"]["standards_score"] == 100.0
    assert rep["secrets_exposed"] is False

    dl = rep["deliverables"]
    pdf_p = Path(dl["pdf_pack_path"])
    cert_p = Path(dl["pdf_ed25519_cert_path"])
    xlsx_p = Path(dl["xlsx_ledger_path"])
    docx_p = Path(dl["docx_memo_path"])

    pdf_v = validate_pdf_file(pdf_p)
    assert pdf_v["ok"] is True and pdf_v["pages"] == 2

    cert = json.loads(cert_p.read_text(encoding="utf-8"))
    pub = serialization.load_pem_public_key(cert["public_key_pem"].encode("ascii"))
    assert isinstance(pub, Ed25519PublicKey)
    pub.verify(bytes.fromhex(cert["ed25519_signature_hex"]), pdf_p.read_bytes())

    xlsx_v = validate_xlsx_file(xlsx_p)
    assert xlsx_v["ok"] is True
    with zipfile.ZipFile(xlsx_p) as zf:
        wb_xml = zf.read("xl/workbook.xml").decode("utf-8")
        assert wb_xml.count("<sheet ") == 5

    docx_v = validate_docx_file(docx_p)
    assert docx_v["ok"] is True


def test_email_embedding_mission_control_cli_and_390_tools_zero_orphans(tmp_path: Path) -> None:
    from aureon.cli.unified_toolbox import get_unified_toolbox
    from aureon.intelligence.autonomous_cli_dispatcher import _CEO_5WH_BRIEFING_PACK_RE
    from aureon.intelligence.executive_autopilot_briefing_studio import compose_formal_corporate_email
    from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
    from aureon.intelligence.sovereign_live_revenue_mission_control import get_unified_live_dashboard_state

    tb = get_unified_toolbox()
    sm = tb.summary()
    assert sm["total_tools_and_skills"] >= 390
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0

    res = tb.execute("ceo_brief_query_5wh_ledger", {"pillar": "ALL", "limit": 4})
    assert res["ok"] is True
    assert res["omnilayer_qc_and_compliance"]["qc_active"] is True

    em = compose_formal_corporate_email(
        subject="CEO 5W+H Verification Update",
        executive_summary="Operating summary for R&A Consulting and Brokerage Services Ltd in Belfast.",
        top_decisions=[{"title": "Verified 5W+H Pack", "outcome": "2-page PDF and 5-tab Excel ready.", "status": "EXECUTED_ON_AUTOPILOT"}],
        kpi={"sumup_net_gbp": 6081.76, "sumup_payouts": 633, "q2c_gross_gbp": 395000.0, "q2c_weighted_gbp": 106900.0, "portals_live": 8, "spam_filtered": 3, "total_tools": 390},
        run_id="test_ceo_email_01",
        out_dir=tmp_path / "email_out",
    )
    assert em["ok"] is True
    assert "What&rsquo;s Been Done" in em["html_body"]
    assert "Who Replied &amp; What Came Of It" in em["html_body"]
    assert "WHAT'S BEEN DONE:" in em["plain_body"]
    assert "X-Aureon-CEO-Brief-ID" in em["extra_headers"]

    mc_state = get_unified_live_dashboard_state()
    assert mc_state["kpis"]["unified_tools_total"] >= 390
    assert mc_state["ceo_5wh_briefing"]["ok"] is True

    assert _CEO_5WH_BRIEFING_PACK_RE.search("ensure briefs are structured correctly for CEO level and who replied and what came of it")
