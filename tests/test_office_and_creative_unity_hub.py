#!/usr/bin/env python3
"""Tests for Aureon's Agent-Driven Office Suite & Creative Studio Task Bus & Best-Version Production Hub."""

from __future__ import annotations

import zipfile
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _OFFICE_AND_CREATIVE_UNITY_RE
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_agent_office_and_creative_unity_hub import (
    AgentOfficeCreativeTaskBusDB,
    fulfill_agent_office_and_creative_work_order,
)


def test_agent_work_order_runs_creative_tournament_and_embeds_visual_in_best_office_docs(tmp_path: Path) -> None:
    db = AgentOfficeCreativeTaskBusDB(tmp_path / "bus.db")
    res = fulfill_agent_office_and_creative_work_order(
        requesting_squad="S06_crm_sales_rpa",
        requesting_system="pytest_agent_bus",
        goal_category="PUBLIC_TENDER_OR_PROCUREMENT",
        counterparty_org="Belfast Digital Transformation Authority",
        project_title="Local-First Sovereign AI & Evidence Platform",
        target_value_gbp=125000.0,
        out_root=tmp_path,
        db=db,
    )
    assert res["ok"] is True
    assert res["creative_candidates_tested"] >= 3
    assert res["creative_winner_qc_score"] >= 85.0
    assert res["office_best_writing_score"] > res["office_v1_writing_score"]
    assert res["office_score_gain"] > 0.0
    assert res["creative_embedded_in_office"] is True
    assert res["validations"]["ed25519_tamper_rejected"] is True
    assert res["validations"]["xlsx"]["live_formulas"] >= 10
    assert res["validations"]["pdf"]["pages"] == 2
    assert res["validations"]["ics"]["ok"] is True

    # Physically verify Creative Studio PNG is embedded inside both .docx and .pptx OOXML archives
    with zipfile.ZipFile(res["deliverables"]["docx_path"], "r") as zdoc:
        assert "word/media/creative_fig1.png" in zdoc.namelist()
    with zipfile.ZipFile(res["deliverables"]["pptx_path"], "r") as zppt:
        assert "ppt/media/creative_slide2.png" in zppt.namelist()

    s = db.summary()
    assert s["completed_best_version_orders"] == 1
    assert s["cross_embedded_creative_in_office_count"] == 1


def test_engineering_squad_work_order_unifies_parametric_cad_step_dxf_with_office_suite(tmp_path: Path) -> None:
    res = fulfill_agent_office_and_creative_work_order(
        requesting_squad="S11_3d_cad_bim_cam",
        requesting_system="src_engineering_agent",
        goal_category="ENGINEERING_CAD_BIM_OR_INDUSTRIAL",
        counterparty_org="SRC Engineering Aerospace Counterparty",
        project_title="Parametric Ti-6Al-4V Flange STEP AP214 & Blueprint Pack",
        target_value_gbp=68000.0,
        out_root=tmp_path,
    )
    assert res["ok"] is True
    assert Path(res["deliverables"]["step_ap214"]).is_file()
    assert Path(res["deliverables"]["dxf_blueprint"]).is_file()
    assert Path(res["deliverables"]["cnc_gcode"]).is_file()
    assert Path(res["deliverables"]["brief_pdf_path"]).is_file()


def test_unified_toolbox_363_tools_zero_orphans_and_cli_routing() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["total_tools_in_arsenal"] >= 363

    assert _OFFICE_AND_CREATIVE_UNITY_RE.search(
        "Aureons os office suite needs to be getting tasks from the agents and systems so it can create the best version of what every documents the agents require that goes for the create studio"
    )
