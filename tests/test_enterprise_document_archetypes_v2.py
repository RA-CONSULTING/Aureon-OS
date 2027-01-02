#!/usr/bin/env python3
"""End-to-end tests for Aureon's 8 Market-Leader Enterprise Document Archetypes & Cross-Layer Adaptations."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.unified_toolbox import get_unified_toolbox
from aureon.intelligence.sovereign_enterprise_document_archetypes import (
    ENTERPRISE_DOCUMENT_ARCHETYPES,
    list_enterprise_document_archetypes,
    resolve_document_archetype,
)
from aureon.intelligence.sovereign_unified_business_email_and_document_dispatcher import (
    package_context_documents_and_links,
)


def test_all_8_document_archetypes_resolve_cleanly() -> None:
    cat = list_enterprise_document_archetypes()
    assert cat["ok"] is True
    assert cat["archetypes_total"] == 8
    assert cat["market_leaders_benchmarked"] >= 10

    assert resolve_document_archetype(goal_category="PUBLIC_TENDER_OR_PROCUREMENT")["id"] == "RFP_TENDER_RESPONSE_PACK"
    assert resolve_document_archetype(goal_category="B2B_COMMERCIAL_PILOT_OR_BUYER")["id"] == "COMMERCIAL_SOW_AND_CPQ_PROPOSAL"
    assert resolve_document_archetype(goal_category="GRANT_OR_INNOVATION_FUNDING")["id"] == "GRANT_AND_RND_FUNDING_DOSSIER"
    assert resolve_document_archetype(goal_category="VENTURE_CAPITAL_OR_ACCELERATOR")["id"] == "VC_INVESTMENT_MEMO_AND_DATA_ROOM"
    assert resolve_document_archetype(requesting_squad="S11_3d_cad_bim_cam")["id"] == "ENGINEERING_CAD_MANUFACTURING_SPEC"
    assert resolve_document_archetype(goal_category="COMMERCIAL_INVOICE_OR_OPERATIONS")["id"] == "COMMERCIAL_TAX_INVOICE_AND_QUOTE"
    assert resolve_document_archetype(goal_category="EXECUTIVE_BOARD_PACK")["id"] == "EXECUTIVE_BOARD_AND_TREASURY_PACK"
    assert resolve_document_archetype(project_title="ISO 27001 & GDPR Security Whitepaper")["id"] == "SECURITY_ARCHITECTURE_WHITEPAPER"
    assert len(ENTERPRISE_DOCUMENT_ARCHETYPES) == 8


def test_email_packager_adapts_v2_one_pager_quote_and_archetype_files(tmp_path: Path) -> None:
    pkg = package_context_documents_and_links(
        intent="B2B_COMMERCIAL_PILOT_OR_BUYER",
        organization="Ulster Precision Manufacturing Ltd",
        opportunity_title="14-Day Private Local AI & Office Workflow Pilot",
        estimated_value_gbp=45000.0,
        out_dir=tmp_path,
    )
    assert pkg["ok"] is True
    names = [Path(p).name for p in pkg["attachments"]]
    assert any("executive_dossier_signed.pdf" in n for n in names)
    assert any("executive_one_pager.pdf" in n for n in names)
    assert any("commercial_quote_invoice.pdf" in n for n in names)
    assert any("best_specification.docx" in n for n in names)


def test_toolbox_office_v2_archetype_tools_execute_cleanly(tmp_path: Path) -> None:
    tb = get_unified_toolbox()
    ls_res = tb.execute("office_list_document_archetypes", {})
    assert ls_res["ok"] is True
    assert ls_res["result"]["archetypes_total"] == 8

    b_res = tb.execute(
        "office_build_archetype_pack",
        {
            "archetype": "SECURITY_ARCHITECTURE_WHITEPAPER",
            "counterparty_org": "Northern Ireland Healthcare Trust CISO",
            "project_title": "Air-Gapped Sovereign AI & GDPR Data Protection Whitepaper",
            "target_value_gbp": 95000.0,
            "out_root": str(tmp_path),
        },
    )
    assert b_res["ok"] is True
    assert b_res["result"]["document_archetype"] == "SECURITY_ARCHITECTURE_WHITEPAPER"
    assert b_res["result"]["layout_quality_score"] == 100.0

    aud = tb.execute("office_audit_document_layout_quality", {"deliverables": b_res["result"]["deliverables"]})
    assert aud["ok"] is True
    assert aud["result"]["ok"] is True
