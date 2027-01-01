#!/usr/bin/env python3
"""Tests for Aureon Sovereign CAD, BIM, Mechanical, NURBS, CAM, Sheet-Metal & ECAD Studio."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.cad_bim_market_intelligence import (
    audit_aureon_vs_cad_bim_leaders,
    scan_cad_bim_competitors_live,
)
from aureon.intelligence.sovereign_cad_bim_studio import (
    SovereignDraftingDXFEngine,
    SovereignSheetMetalAndECADEngine,
    generate_bim_ifc4_building,
    generate_cad_dxf_drawing,
    generate_parametric_mechanical_cad_assembly,
    run_sovereign_cad_bim_studio,
    validate_dxf_file,
    validate_ifc4_file,
    validate_step_file,
)
from aureon.intelligence.universal_quality_control_system import inspect_any_asset_qc


def test_cad_bim_market_recon_and_100pct_parity() -> None:
    recon = scan_cad_bim_competitors_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["leaders_total"] == 10
    assert recon["annual_cad_bim_rent_replaced_gbp"] >= 20000

    parity = audit_aureon_vs_cad_bim_leaders()
    assert parity["ok"] is True
    assert parity["total_capabilities"] == 20
    assert parity["after_parity_pct"] == 100.0
    assert parity["gaps_closed_count"] >= 16


def test_autocad_dxf_booleans_osnap_and_fail_closed_validation(tmp_path: Path) -> None:
    res = generate_cad_dxf_drawing(drawing_name="unit_test_plan", out_dir=tmp_path)
    assert res["ok"] is True
    assert res["dxf_validation"]["ok"] is True
    assert res["dxf_validation"]["layers_count"] >= 10
    assert res["dxf_validation"]["blocks_count"] >= 3
    assert res["geometry_ops"]["osnap_lock"]["snapped"] is True
    assert res["geometry_ops"]["constraints"]["ok"] is True

    # Shapely boolean difference exact area verification (10x10 - 4x4 = 84)
    diff = SovereignDraftingDXFEngine.boolean_op(
        [(0, 0), (10, 0), (10, 10), (0, 10)],
        [(3, 3), (7, 3), (7, 7), (3, 7)],
        op="difference",
    )
    assert diff["ok"] is True and abs(diff["area"] - 84.0) < 1e-3

    # Fail-closed validation on corrupt DXF
    bad_dxf = tmp_path / "corrupt.dxf"
    bad_dxf.write_text("0\nSECTION\n2\nBROKEN\n", encoding="utf-8")
    assert validate_dxf_file(bad_dxf)["ok"] is False
    assert inspect_any_asset_qc(bad_dxf, run_chrome=False)["ok"] is False


def test_revit_ifc4_navisworks_clash_auto_resolution_and_boq(tmp_path: Path) -> None:
    res = generate_bim_ifc4_building(project_name="Unit Test BIM Tower", out_dir=tmp_path)
    assert res["ok"] is True
    assert res["ifc_validation"]["ok"] is True
    assert res["ifc_validation"]["dangling_refs"] == 0
    assert res["clash_and_code_audit"]["clashes_detected_before"] >= 1
    assert res["clash_and_code_audit"]["clashes_remaining_after"] == 0
    assert res["boq_schedule"]["estimated_construction_total_gbp"] > 50000.0

    # Universal QC verifies valid IFC4 and rejects corrupt IFC4
    assert inspect_any_asset_qc(res["ifc_path"], run_chrome=False)["ok"] is True
    bad_ifc = tmp_path / "corrupt.ifc"
    bad_ifc.write_text("ISO-10303-21;\nDATA;\n#1=IFCPROJECT(#999);\nEND-ISO-10303-21;\n", encoding="utf-8")
    assert validate_ifc4_file(bad_ifc)["ok"] is False


def test_solidworks_step_nurbs_fea_cam_sheet_metal_and_ecad(tmp_path: Path) -> None:
    mech = generate_parametric_mechanical_cad_assembly(part_name="Unit_Flange", out_dir=tmp_path)
    assert mech["ok"] is True
    assert mech["step_validation"]["ok"] is True
    assert mech["step_validation"]["dangling_refs"] == 0
    assert mech["mass_and_fea"]["fea_pass"] is True
    assert mech["cnc_cam_gcode"]["ok"] is True

    # Universal QC passes STEP, Binary STL, OBJ, glTF 2.0 & CNC G-Code
    for p in (
        mech["step_validation"]["path"],
        mech["meshes"]["stl_path"],
        mech["meshes"]["obj_path"],
        mech["meshes"]["gltf_path"],
        mech["cnc_cam_gcode"]["path"],
    ):
        assert inspect_any_asset_qc(p, run_chrome=False)["ok"] is True

    # Corrupt STEP fails closed
    bad_step = tmp_path / "broken.step"
    bad_step.write_text("ISO-10303-21;\n#1=CLOSED_SHELL('x',(#404));\nEND-ISO-10303-21;\n", encoding="utf-8")
    assert validate_step_file(bad_step)["ok"] is False

    # Sheet-metal K-factor flat pattern + KiCad ECAD Manhattan router
    sm = SovereignSheetMetalAndECADEngine.unfold_sheet_metal_enclosure(tmp_path / "flat.dxf")
    assert sm["ok"] is True and sm["bend_allowance_mm"] > 5.0
    ecad = SovereignSheetMetalAndECADEngine.build_electrical_schematic_and_netlist(tmp_path)
    assert ecad["ok"] is True and ecad["drc_errors"] == 0 and ecad["nets_routed"] == 6


def test_full_cad_bim_studio_toolbox_and_borg_recall(tmp_path: Path) -> None:
    rep = run_sovereign_cad_bim_studio(allow_network=False, capture_chrome=False, sync_to_obsidian=False, out_dir=tmp_path)
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_CAD_BIM_WORLD_CLASS_LIVE"
    assert rep["universal_qc_gate"]["ok"] is True
    assert rep["blueprints"]["ok"] is True

    # Borg vault isolation test
    vpath = tmp_path / "borg_cad_test.jsonl"
    ass = BorgReplicatorEngine.assimilate_cad_bim_project({"project_name": "Test CAD", "parity_pct": 100.0, "qc_mean_score": 99.0}, vault_path=vpath)
    assert ass["ok"] is True
    rec = BorgReplicatorEngine.recall_cad_bim_projects(limit=5, vault_path=vpath)
    assert rec["total_in_vault"] == 1

    # UnifiedToolbox registration check
    tb = UnifiedToolbox()
    for tool_name in (
        "scan_cad_bim_competitors_live",
        "audit_aureon_vs_cad_bim_leaders",
        "generate_cad_dxf_drawing",
        "generate_bim_ifc4_building",
        "generate_parametric_mechanical_cad_assembly",
        "run_sovereign_cad_bim_studio",
    ):
        assert tb.inspect(tool_name)["ok"] is True
