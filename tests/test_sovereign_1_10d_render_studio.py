#!/usr/bin/env python3
"""Pytest verification for Aureon-OS Sovereign 1D-10D Multi-Dimensional Render Studio."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.render_1_10d_market_intelligence import (
    RENDER_1_10D_MARKET_LEADERS,
    audit_aureon_vs_render_1_10d_leaders,
    scan_render_1_10d_market_leaders_live,
)
from aureon.intelligence.sovereign_1_10d_render_studio import (
    Sovereign1D2DProceduralMaterialEngine,
    Sovereign3DPathTracerAndAOVEngine,
    Sovereign4D5D6DHyperSpacetimeEngine,
    Sovereign7D8D9DHyperPolytopeAndSplatEngine,
    Sovereign10DCalabiYauStringEngine,
    generate_nd_hypercube,
    project_nd_to_2d,
    run_sovereign_1_10d_render_studio,
)


def test_render_1_10d_leaders_and_100_pct_parity() -> None:
    assert len(RENDER_1_10D_MARKET_LEADERS) == 10
    recon = scan_render_1_10d_market_leaders_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["leaders_total"] == 10
    assert recon["annual_render_studio_rent_replaced_gbp"] == 30200
    parity = audit_aureon_vs_render_1_10d_leaders()
    assert parity["ok"] is True
    assert parity["total_capabilities"] == 20
    assert parity["after_parity_count"] == 20
    assert parity["after_parity_pct"] == 100.0
    assert parity["gaps_closed_count"] == 18


def test_exact_nd_hypercube_geometry_1d_through_10d() -> None:
    for d in range(1, 11):
        verts, edges = generate_nd_hypercube(d)
        assert verts.shape == (1 << d, d)
        assert edges.shape == (d * (1 << (d - 1)), 2)
        if d >= 2:
            pts2, depth = project_nd_to_2d(verts, angle=0.55)
            assert pts2.shape == (1 << d, 2)
            assert np.all(np.isfinite(pts2))
            assert np.all(np.isfinite(depth))


def test_exact_e8_lie_group_240_roots_and_6720_edges() -> None:
    roots, edges = Sovereign7D8D9DHyperPolytopeAndSplatEngine.generate_e8_root_system()
    assert roots.shape == (240, 8)
    assert edges.shape == (6720, 2)
    norms = np.linalg.norm(roots, axis=1)
    assert np.allclose(norms, np.sqrt(2.0), atol=1e-9)


def test_1d_2d_and_3d_pbr_aovs_openusd_gltf(tmp_path: Path) -> None:
    r1 = Sovereign1D2DProceduralMaterialEngine.render_1d_harmonic_and_spline(tmp_path)
    assert r1["ok"] is True
    r2 = Sovereign1D2DProceduralMaterialEngine.render_2d_pbr_and_sdf_suite(tmp_path)
    assert r2["ok"] is True
    assert Path(r2["albedo_png"]).is_file()
    assert Path(r2["normal_png"]).is_file()

    r3 = Sovereign3DPathTracerAndAOVEngine.render_3d_pbr_and_aovs(tmp_path, width=320, height=180)
    assert r3["ok"] is True
    assert len(r3["aov_passes"]) == 6
    assert r3["openusd_valid"] is True
    assert r3["gltf_vertices"] > 100
    assert Path(r3["beauty_png"]).is_file()
    assert Path(r3["aov_contact_sheet_png"]).is_file()
    assert Path(r3["openusd_usda"]).is_file()
    assert Path(r3["gltf_path"]).is_file()


def test_4d_through_10d_render_engines(tmp_path: Path) -> None:
    r4 = Sovereign4D5D6DHyperSpacetimeEngine.render_4d_tesseract(tmp_path)
    assert r4["ok"] is True and r4["vertices"] == 16 and r4["edges"] == 32
    r5 = Sovereign4D5D6DHyperSpacetimeEngine.render_5d_spectral_lightfield(tmp_path)
    assert r5["ok"] is True and r5["vertices"] == 32 and r5["edges"] == 80
    r6 = Sovereign4D5D6DHyperSpacetimeEngine.render_6d_hexeract_and_brdf(tmp_path)
    assert r6["ok"] is True and r6["vertices"] == 64 and r6["edges"] == 192
    r7 = Sovereign7D8D9DHyperPolytopeAndSplatEngine.render_7d_hepteract_and_stokes(tmp_path)
    assert r7["ok"] is True and r7["vertices"] == 128 and r7["edges"] == 448
    r8 = Sovereign7D8D9DHyperPolytopeAndSplatEngine.render_8d_e8_and_octeract(tmp_path)
    assert r8["ok"] is True and r8["e8_roots"] == 240 and r8["e8_edges"] == 6720
    r9 = Sovereign7D8D9DHyperPolytopeAndSplatEngine.render_9d_enneract_and_gaussian_splats(tmp_path)
    assert r9["ok"] is True and r9["vertices"] == 512 and r9["gaussian_splats_rasterized"] == 240
    r10 = Sovereign10DCalabiYauStringEngine.render_10d_dekeract_and_calabi_yau(tmp_path)
    assert r10["ok"] is True and r10["vertices"] == 1024 and r10["edges"] == 5120 and r10["calabi_yau_sheets"] == 25


def test_borg_vault_and_toolbox_registration(tmp_path: Path) -> None:
    vp = tmp_path / "render_vault.jsonl"
    a = BorgReplicatorEngine.assimilate_1_10d_render_studio(
        {"parity_pct": 100.0, "e8_roots": 240, "dekeract_vertices": 1024, "qc_mean_score": 97.2},
        vault_path=vp,
    )
    assert a["ok"] is True
    rc = BorgReplicatorEngine.recall_1_10d_render_studios(limit=5, vault_path=vp)
    assert rc["total_in_vault"] == 1

    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    sm = tb.summary()
    assert sm["total_tools_and_skills"] >= 232
    names = {e["name"] for e in tb.list_entries(include_vm=True)}
    for req in (
        "render_1_10d_scan_leaders_live",
        "render_1_10d_audit_parity",
        "render_1d_2d_pbr_and_sdf",
        "render_3d_pbr_path_trace_and_aovs",
        "render_4d_to_6d_hyper_spectral_brdf",
        "render_7d_to_9d_e8_and_gaussian_splats",
        "render_10d_dekeract_and_calabi_yau",
        "run_sovereign_1_10d_render_studio",
    ):
        assert req in names


def test_end_to_end_1_10d_render_studio_offline(tmp_path: Path) -> None:
    rep = run_sovereign_1_10d_render_studio(
        allow_network=False,
        render_mp4=True,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_1_10D_RENDER_STUDIO_WORLD_CLASS_LIVE"
    assert rep["parity"]["after_parity_pct"] == 100.0
    assert rep["cinema_reel_mp4"]["ok"] is True
    assert Path(rep["cinema_reel_mp4"]["mp4_path"]).is_file()
    assert Path(rep["master_atlas_png"]).is_file()
    assert rep["universal_qc_gate"]["ok"] is True
