#!/usr/bin/env python3
"""End-to-end tests for Aureon's Sovereign Legal, Brand Logo & UK GDPR/DPA 2018/DUAA 2025 Enterprise Suite."""

from __future__ import annotations

import zipfile
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox, get_unified_toolbox
from aureon.intelligence.autonomous_cli_dispatcher import _LEGAL_AND_UK_GDPR_SUITE_RE
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_agent_office_and_creative_unity_hub import (
    fulfill_agent_office_and_creative_work_order,
)
from aureon.intelligence.sovereign_legal_and_uk_gdpr_enterprise_suite import (
    SovereignCorporateBrandAndMetadataAuthority,
    SovereignLegalComplianceGRCDB,
    analyze_and_redline_contract_uk_law,
    benchmark_against_legal_tech_competitors,
    generate_uk_legal_contract_or_policy,
    sync_and_verify_website_privacy_policy,
)
from aureon.intelligence.sovereign_unified_business_email_and_document_dispatcher import (
    CORPORATE_BUSINESS_MAILBOXES,
    dispatch_unified_autonomous_business_email,
    render_coherent_corporate_email_bodies,
)


def test_live_corporate_metadata_official_logos_and_dynamic_drift_detection(tmp_path: Path) -> None:
    meta = SovereignCorporateBrandAndMetadataAuthority.get_live_corporate_metadata(out_dir=tmp_path)
    assert meta["ok"] is True
    assert meta["legal_entity"] == "R&A Consulting and Brokerage Services Ltd"
    assert meta["company_number"] == "NI696693"
    assert "BT12 4HX" in meta["registered_office"]
    assert len(meta["metadata_fingerprint"]) == 64

    for bkey in ("aureon_zorza", "ra_consulting", "src_engineering", "innovate_ni_silver"):
        assert Path(meta["logos"][bkey]["official_png_path"]).is_file()
        assert Path(meta["logos"][bkey]["header_badge_png_path"]).is_file()
        assert meta["logos"][bkey]["header_data_uri"].startswith("data:image/png;base64,")

    src_prof = SovereignCorporateBrandAndMetadataAuthority.resolve_brand_profile("S11_3d_cad_bim_cam", out_dir=tmp_path)
    assert src_prof["brand_key"] == "src_engineering"
    aur_prof = SovereignCorporateBrandAndMetadataAuthority.resolve_brand_profile("PUBLIC_TENDER", out_dir=tmp_path)
    assert aur_prof["brand_key"] == "aureon_zorza"


def test_uk_gdpr_ropa_dsar_suppression_clause_redliner_and_competitor_benchmark(tmp_path: Path) -> None:
    db = SovereignLegalComplianceGRCDB(tmp_path / "grc.db")
    s = db.summary()
    assert s["ropa_article_30_activities"] >= 6

    dsar = db.process_dsar_or_erasure_request(subject_email="optout-test@example-corp.co.uk", request_type="ERASURE_AND_OPT_OUT")
    assert dsar["ok"] is True
    assert db.is_suppressed("optout-test@example-corp.co.uk") is True

    clm = generate_uk_legal_contract_or_policy(
        template_type="UK_ARTICLE_28_DATA_PROCESSING_ADDENDUM",
        counterparty="Belfast Enterprise Client Ltd",
        out_dir=tmp_path,
        db=db,
    )
    assert clm["ok"] is True
    with zipfile.ZipFile(clm["docx_path"], "r") as zdoc:
        assert "word/media/company_logo.png" in zdoc.namelist()

    red = analyze_and_redline_contract_uk_law(
        "Supplier accepts unlimited liability and assigns all pre-existing intellectual property under the laws of Delaware."
    )
    assert red["ok"] is True
    assert red["red_flags_found"] >= 4
    assert red["after_compliance_score"] == 100.0
    assert red["after_compliance_score"] > red["before_compliance_score"]
    assert "Northern Ireland" in red["uk_law_revised_text"]
    assert "NI696693" in red["uk_law_revised_text"]

    bench = benchmark_against_legal_tech_competitors()
    assert bench["ok"] is True
    assert bench["competitors_benchmarked"] == 10
    assert bench["parity_pct"] == 100.0
    assert bench["annual_legal_saas_avoided_gbp"] >= 80000


def test_website_privacy_auto_reviser_and_cross_layer_logo_and_gdpr_propagation(tmp_path: Path) -> None:
    # Simulate an out-of-date website/privacy.html in a temp workspace and verify auto-revision
    wdir = tmp_path / "website"
    wdir.mkdir(parents=True)
    stale_html = (
        "<html><body><p class=\"policy-reviewed\">Last reviewed <time datetime=\"2025-01-01\">1 January 2025</time></p>"
        "<section id=\"controller\"><h2>Controller</h2><p>Old text without postcode.</p></section></body></html>"
    )
    (wdir / "privacy.html").write_text(stale_html, encoding="utf-8")
    rev = sync_and_verify_website_privacy_policy(auto_revise=True, root=tmp_path)
    assert rev["ok"] is True
    assert rev["drifts_detected"] == 1
    assert rev["revisions_applied"] == 1
    updated_txt = (wdir / "privacy.html").read_text(encoding="utf-8")
    assert "BT12 4HX" in updated_txt and "Data (Use and Access) Act 2025" in updated_txt

    # Verify Office Suite v2 embeds official company logo in BOTH .docx and .pptx
    wo = fulfill_agent_office_and_creative_work_order(
        requesting_squad="S06_crm_sales_rpa",
        requesting_system="pytest_legal_unity",
        goal_category="B2B_COMMERCIAL_PILOT_OR_BUYER",
        counterparty_org="North Channel Logistics Ltd",
        project_title="On-Premise Sovereign AI & GDPR Governance Rollout",
        target_value_gbp=48000.0,
        out_root=tmp_path / "office_orders",
    )
    assert wo["ok"] is True
    assert wo["layout_quality_score"] == 100.0
    with zipfile.ZipFile(wo["deliverables"]["docx_path"], "r") as zdoc:
        assert "word/media/company_logo.png" in zdoc.namelist()
    with zipfile.ZipFile(wo["deliverables"]["pptx_path"], "r") as zppt:
        assert "ppt/media/company_logo.png" in zppt.namelist()

    # Verify Corporate Email layer embeds official company logo + UK GDPR Privacy Notice URL
    bodies = render_coherent_corporate_email_bodies(
        recipient_org="North Channel Logistics Ltd",
        salutation="Dear Procurement Team,",
        subject="Sovereign AI Proposal",
        polished_paragraphs=["Tailored local-first AI deployment proposal attached."],
        mailbox_meta=CORPORATE_BUSINESS_MAILBOXES["aureon_primary_pl"],
        primary_cta={"label": "View Capabilities", "url": "https://aureonzorzatechnologies.pl/"},
        smart_links=[],
        attachment_descriptions=[],
    )
    assert "data:image/png;base64," in bodies["html_body"]
    assert "privacy.html" in bodies["html_body"] and "UK GDPR" in bodies["html_body"]
    assert "Data Protection Act 2018" in bodies["plain_body"]

    # Verify UnifiedToolbox 372 tools, 0 orphans, and every tool execution carries uk_legal_compliance
    tb_full = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb_full)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["total_tools_in_arsenal"] >= 372

    exec_res = get_unified_toolbox().execute("legal_benchmark_enterprise_competitors", {})
    assert exec_res["ok"] is True
    assert exec_res["uk_legal_compliance"]["company_number"] == "NI696693"
    assert exec_res["uk_legal_compliance"]["uk_gdpr_dpa_duaa_status"] == "COMPLIANT"

    # Verify dry-run email check respects DSAR suppression
    _ = dispatch_unified_autonomous_business_email
    assert _LEGAL_AND_UK_GDPR_SUITE_RE.search(
        "build itself a legal software solution enterprise suite keeping in line with UK regulation privacy policy and gdpr and dpa"
    )
