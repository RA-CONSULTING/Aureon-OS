#!/usr/bin/env python3
"""Tests for Aureon's Unified Autonomous Business Email, 3-Layer Grammar, Document & Smart-Link Engine."""

from __future__ import annotations

import inspect
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import (
    _UNIFIED_BUSINESS_EMAIL_COHERENCE_RE,
)
from aureon.intelligence.company_structure_system import DIRECTOR_COMMS_POLICY
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_autonomous_grant_and_vc_service import (
    run_sovereign_autonomous_grant_and_vc_service,
)
from aureon.intelligence.sovereign_live_revenue_mission_control import (
    run_live_mission_control_cycle,
)
from aureon.intelligence.sovereign_unified_business_email_and_document_dispatcher import (
    UNIFIED_EMAIL_COHERENCE_POLICY,
    classify_communication_intent,
    dispatch_unified_autonomous_business_email,
    package_context_documents_and_links,
    run_three_layer_professional_grammar_pipeline,
    select_optimal_business_mailbox,
)


def test_four_corporate_mailboxes_routing_and_zero_draft_coherence() -> None:
    assert UNIFIED_EMAIL_COHERENCE_POLICY["create_gmail_drafts"] is False
    assert UNIFIED_EMAIL_COHERENCE_POLICY["never_send_external_from_gmail"] is True
    assert "AUTONOMOUS" in DIRECTOR_COMMS_POLICY["external_third_party_send_policy"]

    # Verify Mission Control and Grant/VC defaults have eliminated Gmail draft fallbacks!
    mc_sig = inspect.signature(run_live_mission_control_cycle)
    assert mc_sig.parameters["create_gmail_drafts"].default is False
    assert mc_sig.parameters["auto_fire_top_role_lead"].default is True

    gvc_sig = inspect.signature(run_sovereign_autonomous_grant_and_vc_service)
    assert gvc_sig.parameters["create_gmail_drafts_for_portals"].default is False

    # Verify domain-intelligent corporate mailbox selection across all 4 desks
    assert (
        select_optimal_business_mailbox(intent="PUBLIC_TENDER_OR_PROCUREMENT")["address"]
        == "aureon@aureonzorzatechnologies.pl"
    )
    assert (
        select_optimal_business_mailbox(intent="VENTURE_CAPITAL_OR_ACCELERATOR")["address"]
        == "gary@aureonzorzatechnologies.com"
    )
    assert (
        select_optimal_business_mailbox(
            intent="", topic_text="Structural CAD BIM & CNC Mechanical Engineering Quote"
        )["address"]
        == "enquiries@srcengineering.co.uk"
    )
    assert (
        select_optimal_business_mailbox(intent="COMMERCIAL_INVOICE_OR_OPERATIONS")["address"]
        == "admin@aureonzorzatechnologies.pl"
    )


def test_three_layer_grammar_gate_and_context_aware_pdfs_docs_links(tmp_path: Path) -> None:
    gram = run_three_layer_professional_grammar_pipeline(
        subject="Supplier Enquiry: Local-First AI & Data Platform — Aureon Zorza (NI696693)",
        paragraphs=[
            "We reviewed your published tender for a local-first artificial intelligence and software platform.",
            "R&A Consulting and Brokerage Services Ltd (NI696693, Belfast) delivers verified local software modules with tamper-chained audit receipts.",
        ],
        dialect="en-GB",
    )
    assert gram["ok"] is True
    assert gram["overall_writing_score"] >= 90.0
    assert gram["ai_screening_risk"] == "LOW"
    assert len(gram["polished_paragraphs"]) == 2

    # Verify VC intent attaches .pdf + .pptx + .xlsx + 3 links
    vc_pkg = package_context_documents_and_links(
        intent="VENTURE_CAPITAL_OR_ACCELERATOR",
        organization="DeepTech Seed Fund",
        opportunity_title="Seed Investment — Sovereign AI OS",
        estimated_value_gbp=500000.0,
        out_dir=tmp_path / "vc",
    )
    exts_vc = {Path(p).suffix.lower() for p in vc_pkg["attachments"]}
    assert {".pdf", ".pptx", ".xlsx"} <= exts_vc
    assert len(vc_pkg["smart_links"]) >= 3

    # Verify >=£50k Public Tender intent attaches signed .pdf + .docx specification + smart links
    td_pkg = package_context_documents_and_links(
        intent="PUBLIC_TENDER_OR_PROCUREMENT",
        organization="Northern Ireland Digital Directorate",
        opportunity_title="Managed AI & Software Platform",
        estimated_value_gbp=85000.0,
        source_url="https://www.contractsfinder.service.gov.uk/Notice/test",
        out_dir=tmp_path / "tender",
    )
    exts_td = {Path(p).suffix.lower() for p in td_pkg["attachments"]}
    assert {".pdf", ".docx"} <= exts_td
    assert len(td_pkg["smart_links"]) >= 3

    # Verify dry-run dispatch confirms sent_as_draft is strictly False
    dry = dispatch_unified_autonomous_business_email(
        to="tenders@example-public-buyer.gov.uk",
        recipient_org="Example Public Buyer",
        subject="Supplier Capability Note — NI696693",
        paragraphs=["Concise capability overview for your published digital platform notice."],
        opportunity_title="Digital Platform Notice",
        include_documents=False,
        allow_live_send=False,
        db_path=tmp_path / "mail.db",
    )
    assert dry["ok"] is True
    assert dry["sent_as_draft"] is False
    assert dry["sender_mailbox"] == "aureon@aureonzorzatechnologies.pl"


def test_unified_toolbox_and_cli_routing_359_tools_zero_orphans() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["total_tools_in_arsenal"] >= 359

    assert classify_communication_intent(opportunity_title="Innovate UK Smart Grant") == "GRANT_OR_INNOVATION_FUNDING"
    assert _UNIFIED_BUSINESS_EMAIL_COHERENCE_RE.search(
        "emails need to be sent via the business emails and automously sent not as grafts and sent correct with professional grammer layers and PDFs"
    )
