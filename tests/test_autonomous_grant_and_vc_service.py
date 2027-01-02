#!/usr/bin/env python3
"""Tests for Aureon's Self-Coded Autonomous Grant & Venture Capital Building & Submitting Service."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.connectors.grant_and_vc_live_connectors import (
    CompanyMetadataAndEvidenceConnector,
    RegionalNIAndEuropeanFrontierGrantConnector,
    is_verified_grant_or_vc_role_email,
)
from aureon.connectors.live_strategy_connectors import probe_all_live_connectors
from aureon.integrations.gdrive_content_archiver import classify_content_category
from aureon.intelligence.autonomous_cli_dispatcher import _AUTONOMOUS_GRANTS_VC_SERVICE_RE
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_autonomous_grant_and_vc_service import (
    GrantsAndVCPipelineDB,
    build_tailored_grant_or_vc_pack,
)


def test_company_metadata_dossier_unifies_ni696693_and_submitted_grant_protection() -> None:
    res = CompanyMetadataAndEvidenceConnector().build_company_dossier(allow_live_probes=False)
    assert res.available is True
    d = res.records[0]
    assert d["legal_entity"] == "R&A Consulting and Brokerage Services Ltd"
    assert d["companies_house_number"] == "NI696693"
    assert d["incorporation_date"] == "2023-04-26"
    assert d["under_5_years_old"] is True
    assert "Innovate NI" in d["government_innovation_recognition"]["award"]
    assert len(d["dossier_sha256"]) == 64
    prev_ids = d["verified_traction_and_evidence_discipline"]["previously_submitted_grant_ids"]
    assert "10209601" in prev_ids


def test_role_email_verification_accepts_official_roles_and_rejects_personal_or_assets() -> None:
    assert is_verified_grant_or_vc_role_email("enquiries@esa-bic.org.uk", expected_domain="esa-bic.org.uk") is True
    assert is_verified_grant_or_vc_role_email("hello@iqcapital.vc", expected_domain="iqcapital.vc") is True
    assert is_verified_grant_or_vc_role_email("john.partner@iqcapital.vc", expected_domain="iqcapital.vc") is False
    assert is_verified_grant_or_vc_role_email("logo@iqcapital.vc.png") is False


def test_regional_grant_connector_enforces_honest_statutory_fte_and_age_gating() -> None:
    d = CompanyMetadataAndEvidenceConnector().build_company_dossier(allow_live_probes=False).records[0]
    res = RegionalNIAndEuropeanFrontierGrantConnector().probe_and_evaluate(d, allow_network=False)
    by_id = {r["opportunity_id"]: r for r in res.records}
    assert by_id["GRANT-ESA-BIC-UK-2027"]["eligible_now"] is True
    assert by_id["GRANT-TECHSTART-NI-POC"]["eligible_now"] is True
    # InterTradeIreland Innovation Boost requires >=5 FTEs vs current 1 FTE -> honestly gated
    assert by_id["GRANT-ITI-INNOVATION-BOOST"]["eligible_now"] is False
    assert "GATED_MIN_FTE_5" in by_id["GRANT-ITI-INNOVATION-BOOST"]["eligibility_status"]


def test_build_tailored_grant_and_vc_packs_validates_docx_xlsx_pptx_and_ed25519_pdf(tmp_path: Path) -> None:
    d = CompanyMetadataAndEvidenceConnector().build_company_dossier(allow_live_probes=False).records[0]
    db = GrantsAndVCPipelineDB(tmp_path / "test_gvc.db")
    sample_opp = {
        "opportunity_id": "VC-IQ-CAPITAL-DEEPTECH",
        "category": "VENTURE_CAPITAL",
        "track_type": "VENTURE_CAPITAL_SEED",
        "funder": "IQ Capital",
        "title": "IQ Capital Seed Round — Sovereign AI Systems",
        "url": "https://iqcapital.vc/",
        "target_raise_gbp": 850000,
        "funding_rate_pct": 100,
        "thesis_fit": "Defensible 1.75-bit GPNC CUDA quantization & verifiable AI agents",
    }
    pack = build_tailored_grant_or_vc_pack(sample_opp, dossier=d, out_root=tmp_path, db=db)
    assert pack["ok"] is True
    assert pack["validations"]["docx_ok"] is True
    assert pack["validations"]["xlsx_ok"] is True
    assert pack["validations"]["xlsx_live_formulas"] >= 8
    assert pack["validations"]["pptx_ok"] is True
    assert pack["validations"]["pdf_ok"] is True
    assert pack["validations"]["ed25519_tamper_rejected"] is True
    assert pack["writing_score"] >= 80.0
    assert Path(pack["autofill_json_path"]).is_file()


def test_toolbox_arsenal_gdrive_category_and_cli_routing() -> None:
    assert classify_content_category("grant_esa_bic_application.docx") == "grants_vc"
    assert classify_content_category("seed_financial_model.xlsx") == "grants_vc"
    assert classify_content_category("investor_pitch_deck.pptx") == "grants_vc"
    assert classify_content_category("executive_brief.pdf") == "grants_vc"

    assert _AUTONOMOUS_GRANTS_VC_SERVICE_RE.search(
        "build the automous grant aplaictaions and building submitting service to apply for grants and venture capital"
    )

    pr = probe_all_live_connectors()
    assert "company_metadata_dossier" in pr["connectors"]
    assert "uk_ni_deeptech_venture_capital" in pr["connectors"]

    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["total_tools_in_arsenal"] >= 347
