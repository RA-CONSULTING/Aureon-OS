#!/usr/bin/env python3
"""Pytest verification for Aureon-OS Sovereign Describe-It & Image-to-3D Asset Foundry."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.asset_3d_foundry_market_intelligence import (
    ASSET_3D_FOUNDRY_MARKET_LEADERS,
    audit_aureon_vs_3d_foundry_leaders,
    scan_3d_foundry_market_leaders_live,
)
from aureon.intelligence.sovereign_3d_asset_foundry import (
    STYLE_PRESETS,
    Sovereign3DPrintPrepEngine,
    SovereignImageTo3DReconstructor,
    SovereignMultiEngineExporter,
    SovereignRetopoLODAndRiggingEngine,
    SovereignStyleAndPBRBaker,
    SovereignTextTo3DSynthesizer,
    run_sovereign_3d_asset_foundry,
    voxelize_mesh,
)


def test_3d_foundry_leaders_and_100_pct_parity() -> None:
    assert len(ASSET_3D_FOUNDRY_MARKET_LEADERS) == 10
    recon = scan_3d_foundry_market_leaders_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["leaders_total"] == 10
    assert recon["annual_3d_foundry_rent_replaced_gbp"] == 7380
    parity = audit_aureon_vs_3d_foundry_leaders()
    assert parity["ok"] is True
    assert parity["total_capabilities"] == 20
    assert parity["after_parity_count"] == 20
    assert parity["after_parity_pct"] == 100.0
    assert parity["gaps_closed_count"] == 18


def test_describe_it_all_6_archetypes_and_8_style_presets() -> None:
    assert len(STYLE_PRESETS) == 8
    prompts = [
        ("Armored sci-fi mech robot hero", "mech_robot"),
        ("Cyberpunk plasma rifle weapon", "weapon_prop"),
        ("Luxury glass potion bottle chalice", "vessel_ecommerce"),
        ("Orbital fighter spaceship jet", "vehicle_craft"),
        ("Medieval fantasy castle tower", "architecture_mod"),
        ("Royal dragon crest medallion", "crest_medallion"),
    ]
    for text, expected_arch in prompts:
        m = SovereignTextTo3DSynthesizer.synthesize_from_description(text, style_preset="stylized_pbr")
        assert m.archetype == expected_arch
        assert len(m.vertices) >= 32
        assert len(m.faces) >= 48
        assert m.uvs.shape == (len(m.vertices), 2)

    vox = SovereignTextTo3DSynthesizer.synthesize_from_description("Fantasy castle tower", style_preset="voxel_mod")
    assert vox.style_preset == "voxel_mod"
    assert len(vox.faces) >= 120


def test_upload_image_to_3d_watertight_volume_and_3d_print_prep(tmp_path: Path) -> None:
    src = SovereignImageTo3DReconstructor.create_sample_upload_image(tmp_path / "concept.png")
    mesh, meta = SovereignImageTo3DReconstructor.reconstruct_from_image(src, grid_res=40)
    assert meta["foreground_coverage_pct"] > 15.0
    assert len(mesh.faces) > 1000
    assert float(mesh.uvs.min()) >= 0.0 and float(mesh.uvs.max()) <= 1.0

    pr = Sovereign3DPrintPrepEngine.analyze_for_3d_printing(mesh, target_height_mm=120.0)
    assert pr["ok"] is True
    assert pr["watertight_manifold"] is True
    assert pr["open_boundary_edges"] == 0
    assert pr["volume_cm3"] > 1.0
    assert pr["fdm_pla_grams"] > 0.5


def test_lod_chain_15_bone_autorig_pbr_and_7_engine_exports(tmp_path: Path) -> None:
    hero = SovereignTextTo3DSynthesizer.synthesize_from_description("Armored mech sentinel", style_preset="photoreal_pbr")
    vox, vox_list = voxelize_mesh(hero, grid_res=12)
    assert len(vox_list) > 20

    lods = SovereignRetopoLODAndRiggingEngine.generate_lod_chain(hero)
    assert lods["stats"]["lod0_triangles"] > lods["stats"]["lod1_triangles"] > lods["stats"]["lod2_triangles"]

    rig = SovereignRetopoLODAndRiggingEngine.auto_rig_15_bone_skeleton(hero, tmp_path / "rig.json")
    assert rig["bones_count"] == 15
    assert rig["max_weight_norm_error"] < 1e-4

    pbr = SovereignStyleAndPBRBaker.bake_pbr_maps(tmp_path, style_preset="cyberpunk_neon")
    assert Path(pbr["albedo_png"]).is_file() and Path(pbr["normal_png"]).is_file()

    g = SovereignMultiEngineExporter.export_gltf_and_glb(hero, tmp_path / "h.gltf", tmp_path / "h.glb")
    assert Path(g["glb_path"]).read_bytes()[:4] == b"glTF"

    o = SovereignMultiEngineExporter.export_obj_mtl(hero, tmp_path / "h.obj", tmp_path / "h.mtl")
    assert Path(o["obj_path"]).is_file() and Path(o["mtl_path"]).is_file()

    pr = Sovereign3DPrintPrepEngine.analyze_for_3d_printing(hero, target_height_mm=100.0)
    s3 = SovereignMultiEngineExporter.export_stl_and_3mf(pr["vertices_mm"], hero.faces, tmp_path / "h.stl", tmp_path / "h.3mf", title="hero")
    with zipfile.ZipFile(s3["threemf_path"], "r") as zf:
        assert "3D/3dmodel.model" in zf.namelist()

    pack = SovereignMultiEngineExporter.export_usda_usdz_fbx_godot_mod_pack(hero, vox_list, Path(g["glb_path"]), tmp_path)
    assert pack["engines_supported"] == 7
    assert Path(pack["fbx_path"]).read_text(encoding="utf-8").startswith("; FBX 7.4.0")
    assert "[gd_scene" in Path(pack["godot_tscn_path"]).read_text(encoding="utf-8")
    mc = json.loads(Path(pack["minecraft_mod_json"]).read_text(encoding="utf-8"))
    assert len(mc["elements"]) > 10
    with zipfile.ZipFile(pack["usdz_path"], "r") as zf:
        assert any(n.endswith(".usda") for n in zf.namelist())


def test_borg_vault_and_toolbox_240_tools(tmp_path: Path) -> None:
    vp = tmp_path / "foundry_vault.jsonl"
    a = BorgReplicatorEngine.assimilate_3d_asset_foundry(
        {"parity_pct": 100.0, "text_to_3d_tris": 2400, "image_to_3d_tris": 3800, "print_watertight": True, "qc_mean_score": 96.5},
        vault_path=vp,
    )
    assert a["ok"] is True
    rc = BorgReplicatorEngine.recall_3d_asset_foundries(limit=5, vault_path=vp)
    assert rc["total_in_vault"] == 1

    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    sm = tb.summary()
    assert sm["total_tools_and_skills"] >= 240
    names = {e["name"] for e in tb.list_entries(include_vm=True)}
    for req in (
        "asset3d_scan_foundry_leaders_live",
        "asset3d_audit_foundry_parity",
        "asset3d_list_style_presets",
        "asset3d_describe_text_to_3d",
        "asset3d_upload_image_to_3d",
        "asset3d_retopo_lod_and_autorig",
        "asset3d_print_prep_and_export_3mf_stl",
        "run_sovereign_3d_asset_foundry",
    ):
        assert req in names


def test_end_to_end_3d_asset_foundry_offline(tmp_path: Path) -> None:
    rep = run_sovereign_3d_asset_foundry(
        allow_network=False,
        render_mp4=True,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_3D_ASSET_FOUNDRY_WORLD_CLASS_LIVE"
    assert rep["parity"]["after_parity_pct"] == 100.0
    assert rep["turntable_mp4"]["ok"] is True
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["studio_ui"]["html_path"]).is_file()
