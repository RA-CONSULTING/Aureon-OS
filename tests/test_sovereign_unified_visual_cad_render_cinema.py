#!/usr/bin/env python3
"""Tests for Aureon Sovereign Unified Visual, Graphics, CAD, Render & Cinema Engine."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _UNIFIED_VISUAL_CAD_CINEMA_RE
from aureon.intelligence.sovereign_image_generator import generate_cad_guided_neural_image
from aureon.intelligence.sovereign_unified_visual_cad_render_cinema import (
    apply_depth_aware_bokeh,
    render_cad_mesh_multi_aov,
    run_unified_visual_cad_render_cinema,
    stage_cad_and_blueprint,
)


def test_stage1_cad_and_stage2_multi_aov_passes(tmp_path: Path) -> None:
    s1 = stage_cad_and_blueprint(tmp_path, part_name="Test_Flange_M120", outer_diameter_mm=120.0, bolt_count=6, mesh_segs=32, render_sheets=False)
    assert s1["ok"] is True
    assert s1["triangle_count"] > 500
    assert s1["validators"]["step"]["ok"] is True
    assert s1["validators"]["dxf"]["ok"] is True
    assert s1["validators"]["gcode"]["ok"] is True

    s2 = render_cad_mesh_multi_aov(s1["vertices"], s1["faces"], tmp_path, width=320, height=180, supersample=1)
    assert s2["ok"] is True
    assert 5.0 < s2["coverage_pct"] < 90.0
    depth = s2["arrays"]["depth_z"]
    assert depth.shape == (180, 320)
    assert np.isfinite(depth).all()
    assert float(depth.max()) <= 1.001
    for p_str in s2["paths"].values():
        assert Path(p_str).is_file()


def test_stage3_cad_guided_neural_offline_and_edge_metrics(tmp_path: Path) -> None:
    s1 = stage_cad_and_blueprint(tmp_path, part_name="Test_Flange_M100", outer_diameter_mm=100.0, bolt_count=4, mesh_segs=28, render_sheets=False)
    s2 = render_cad_mesh_multi_aov(s1["vertices"], s1["faces"], tmp_path, width=320, height=180, supersample=1)
    res = generate_cad_guided_neural_image(
        s2["paths"]["beauty_png"],
        "machined anodized titanium flange studio lighting",
        mask_path=s2["paths"]["fg_mask_png"],
        engine="procedural_editorial",
        lock_cad_geometry=True,
        assimilate_to_borg=False,
        out_dir=tmp_path / "neural",
        filename="hybrid.png",
    )
    assert res["ok"] is True
    assert res["engine_used"] == "procedural_editorial_relight"
    assert Path(res["image_png"]).is_file()
    assert res["hybrid_cad_preservation"]["edge_correlation"] > 0.75
    assert res["hybrid_cad_preservation"]["edge_iou"] > 0.45


def test_depth_aware_bokeh_keeps_focal_plane_sharper_than_backdrop() -> None:
    rng = np.random.default_rng(7)
    sharp_tex = rng.uniform(0.0, 1.0, (180, 320, 3)).astype(np.float32)
    depth = np.zeros((180, 320), dtype=np.float32)
    depth[45:135, 80:240] = 0.70  # crisp foreground subject
    out = apply_depth_aware_bokeh(sharp_tex, depth, max_blur_sigma=6.0, aperture_band=0.20)
    fg_lap = float(cv2.Laplacian((out[55:125, 95:225].mean(axis=2) * 255).astype(np.uint8), cv2.CV_32F).var())
    bg_lap = float(cv2.Laplacian((out[:35, :70].mean(axis=2) * 255).astype(np.uint8), cv2.CV_32F).var())
    assert fg_lap > bg_lap * 5.0


def test_end_to_end_offline_pipeline_and_toolbox_wiring(tmp_path: Path) -> None:
    res = run_unified_visual_cad_render_cinema(
        part_name="Test_Unified_Flange_M140",
        image_engine="procedural_editorial",
        render_width=480,
        render_height=270,
        render_video=True,
        video_width=1280,
        video_height=720,
        video_frames_per_act=12,
        allow_voice=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert res["ok"] is True
    assert res["verdict"] == "UNIFIED_PIPELINE_VERIFIED_LIVE"
    assert res["stage5_optics"]["hero_4k_resolution"] == "3840x2160"
    with Image.open(res["stage5_optics"]["hero_4k_png"]) as im4k:
        assert im4k.size == (3840, 2160)
    assert Path(res["stage4_foundry_graphics"]["glb_path"]).is_file()
    assert Path(res["stage6_video"]["mp4_path"]).is_file()
    assert Path(res["stage6_video"]["srt_path"]).is_file()
    assert Path(res["stage6_video"]["edl_path"]).is_file()
    assert res["stage6_video"]["frames"] >= 44
    assert res["stage7_qc"]["passed"] == res["stage7_qc"]["total"]
    assert Path(res["studio_cockpit_html"]).is_file()
    rep = json.loads((tmp_path / "latest_unified_visual_cad_render_cinema_report.json").read_text(encoding="utf-8"))
    assert rep["zero_cloud_apis"] is True

    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    keys = set(tb._entries.keys())
    assert {
        "unified_visual_cad_render_cinema_run",
        "unified_visual_cad_render_cinema_status",
        "image_generate_cad_guided_neural",
        "cad_render_multi_aov_passes",
    }.issubset(keys)
    assert _UNIFIED_VISUAL_CAD_CINEMA_RE.search("unify image generation graphics cad render and cinema")
