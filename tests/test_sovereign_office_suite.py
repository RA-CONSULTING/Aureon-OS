#!/usr/bin/env python3
"""Tests for Aureon Sovereign Office Productivity Suite (DOCX, XLSX, PPTX, PDF/PII/Ed25519 e-Sign, ICS/EML, Airtable/Forms/Notion, Visio)."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.office_suite_market_intelligence import (
    audit_aureon_vs_office_leaders,
    scan_office_market_leaders_live,
)
from aureon.intelligence.sovereign_office_suite import (
    SovereignExcelXLSXEngine,
    SovereignMailAndCalendarEngine,
    SovereignPDFAndESignEngine,
    SovereignPowerPointPPTXEngine,
    SovereignVisioDiagramEngine,
    SovereignWorkspaceDBAndFormsEngine,
    create_word_docx_document,
    run_sovereign_office_suite,
    validate_docx_file,
    validate_eml_file,
    validate_ics_file,
    validate_pdf_file,
    validate_pptx_file,
    validate_xlsx_file,
)
from aureon.intelligence.universal_quality_control_system import inspect_any_asset_qc


def test_office_market_recon_and_100pct_parity() -> None:
    recon = scan_office_market_leaders_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["leaders_total"] == 10
    assert recon["annual_rent_10_seat_team_gbp"] >= 25000

    parity = audit_aureon_vs_office_leaders()
    assert parity["ok"] is True
    assert parity["total_capabilities"] == 20
    assert parity["after_parity_pct"] == 100.0
    assert parity["gaps_closed_count"] >= 18


def test_word_excel_powerpoint_and_fail_closed_ooxml_validators(tmp_path: Path) -> None:
    w = create_word_docx_document(out_dir=tmp_path)
    assert w["ok"] is True and w["docx_validation"]["ok"] is True
    assert w["mail_merge"]["merged_count"] == 2
    assert w["track_changes"]["insertions_count"] >= 1

    x = SovereignExcelXLSXEngine.build_executive_financial_workbook(tmp_path)
    assert x["ok"] is True and x["xlsx_validation"]["live_formulas"] >= 20
    assert x["fy27_ebitda_gbp"] > 500000.0

    p = SovereignPowerPointPPTXEngine.build_executive_deck(tmp_path)
    assert p["ok"] is True and p["pptx_validation"]["slides"] == 6
    assert p["pptx_validation"]["notes_slides"] == 6

    # Universal QC verifies all real OOXML files & rejects corrupted zips fail-closed
    for fp in (w["docx_path"], x["xlsx_path"], p["pptx_path"], p["pdf_path"]):
        assert inspect_any_asset_qc(fp, run_chrome=False)["ok"] is True

    bad_docx = tmp_path / "broken.docx"
    bad_docx.write_bytes(b"not a zip")
    assert validate_docx_file(bad_docx)["ok"] is False
    assert inspect_any_asset_qc(bad_docx, run_chrome=False)["ok"] is False
    assert validate_xlsx_file(bad_docx)["ok"] is False
    assert validate_pptx_file(bad_docx)["ok"] is False
    assert validate_pdf_file(bad_docx)["ok"] is False


def test_pdf_pii_redaction_ed25519_esign_calendar_db_and_visio(tmp_path: Path) -> None:
    es = SovereignPDFAndESignEngine.create_watermarked_redacted_pdf_and_esign(tmp_path)
    assert es["ok"] is True
    assert es["pii_redactions_total"] == 4
    assert es["signatures_verified"] is True
    assert es["tamper_detection_verified"] is True

    mc = SovereignMailAndCalendarEngine.schedule_with_conflict_resolution_and_eml(tmp_path)
    assert mc["ok"] is True
    assert mc["conflicts_before"] >= 1 and mc["conflicts_after"] == 0
    assert validate_ics_file(mc["ics_path"])["ok"] is True
    assert validate_eml_file(mc["eml_path"])["ok"] is True

    db = SovereignWorkspaceDBAndFormsEngine.run_db_forms_and_minutes(tmp_path)
    assert db["ok"] is True and db["projects_count"] == 4 and db["forms_nps_score"] >= 50.0
    assert len(db["meeting_actions_extracted"]) == 3

    vis = SovereignVisioDiagramEngine.render_org_and_bpmn_diagrams(tmp_path)
    assert vis["ok"] is True and Path(vis["org_chart_svg"]).is_file() and Path(vis["bpmn_flow_svg"]).is_file()


def test_full_office_suite_office_layer_toolbox_and_borg_recall(tmp_path: Path) -> None:
    rep = run_sovereign_office_suite(allow_network=False, capture_chrome=False, sync_to_obsidian=False, out_dir=tmp_path)
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_OFFICE_SUITE_WORLD_CLASS_LIVE"
    assert rep["universal_qc_gate"]["ok"] is True

    # Borg vault isolation check
    vp = tmp_path / "borg_office_test.jsonl"
    ass = BorgReplicatorEngine.assimilate_office_suite_pack({"parity_pct": 100.0, "live_formulas": 20, "esign_verified": True, "qc_mean_score": 98.0}, vault_path=vp)
    assert ass["ok"] is True
    assert BorgReplicatorEngine.recall_office_suite_packs(limit=5, vault_path=vp)["total_in_vault"] == 1

    # Verify all 10 new tools sit inside UnifiedToolbox's `office` layer!
    tb = UnifiedToolbox()
    office_tools = tb.list_entries(layer="office")
    assert len(office_tools) >= 13
    for name in (
        "office_scan_market_leaders_live",
        "office_audit_parity",
        "office_create_word_docx",
        "office_create_excel_workbook",
        "office_create_powerpoint_deck",
        "office_create_pdf_and_esign",
        "office_schedule_ics_and_eml",
        "office_workspace_db_forms_minutes",
        "office_create_visio_diagrams",
        "office_run_sovereign_suite",
    ):
        insp = tb.inspect(name)
        assert insp["ok"] is True and insp["layer"] == "office"
