#!/usr/bin/env python3
"""Pytest verification for Aureon-OS Sovereign Native 8K UHD-2 Cinematic Model System."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.cinematic_8k_market_intelligence import (
    CINEMA_8K_MARKET_LEADERS,
    audit_aureon_vs_8k_cinema_leaders,
    scan_8k_cinema_market_leaders_live,
)
from aureon.intelligence.sovereign_8k_cinematic_system import (
    CINEMA_8K_CAMERA_PROFILES,
    UHD_8K_H,
    UHD_8K_W,
    Sovereign8KCameraOpticsAndACESEngine,
    Sovereign8KCinemaShotlistEngine,
    Sovereign8KHeroModelAndTextureEngine,
    run_sovereign_8k_cinematic_system,
)


def test_8k_cinema_leaders_and_100_pct_parity() -> None:
    assert len(CINEMA_8K_MARKET_LEADERS) == 10
    recon = scan_8k_cinema_market_leaders_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["leaders_total"] == 10
    assert recon["annual_8k_cinema_rent_replaced_gbp"] == 46500
    parity = audit_aureon_vs_8k_cinema_leaders()
    assert parity["ok"] is True
    assert parity["total_capabilities"] == 20
    assert parity["after_parity_count"] == 20
    assert parity["after_parity_pct"] == 100.0
    assert parity["gaps_closed_count"] == 17


def test_6_cinema_camera_profiles_and_aces_optics() -> None:
    assert len(CINEMA_8K_CAMERA_PROFILES) == 6
    hdr = np.full((120, 160, 3), 0.65, dtype=np.float32)
    hdr[40:80, 60:100, :] = 1.8
    for pid in CINEMA_8K_CAMERA_PROFILES:
        out = Sovereign8KCameraOpticsAndACESEngine.apply_camera_profile(hdr, pid, add_grain=True)
        assert out.shape == (120, 160, 3)
        assert out.dtype == np.uint8


def test_8k_hero_model_udim_and_6shot_edl(tmp_path: Path) -> None:
    hero = Sovereign8KHeroModelAndTextureEngine.build_hero_model_and_8k_textures(tmp_path)
    assert hero["ok"] is True
    assert hero["hero_triangles"] > 4000
    assert Path(hero["glb_path"]).read_bytes()[:4] == b"glTF"
    assert "#usda 1.0" in Path(hero["openusd_usda"]).read_text(encoding="utf-8")
    with Image.open(hero["udim_8k_albedo_png"]) as im:
        assert im.size == (UHD_8K_W, UHD_8K_H)

    shots = Sovereign8KCinemaShotlistEngine.build_6shot_director_package("8K Test Film", tmp_path)
    assert shots["ok"] is True
    assert shots["shots_count"] == 6
    assert "TITLE: AUREON_8K_CINEMATIC_MASTER" in Path(shots["edl_path"]).read_text(encoding="utf-8")


def test_borg_vault_and_toolbox_248_tools(tmp_path: Path) -> None:
    vp = tmp_path / "cinema_8k_vault.jsonl"
    a = BorgReplicatorEngine.assimilate_8k_cinematic_system(
        {"parity_pct": 100.0, "resolution": "7680x4320", "encoder": "hevc_nvenc", "hero_triangles": 5664, "qc_mean_score": 97.5},
        vault_path=vp,
    )
    assert a["ok"] is True
    rc = BorgReplicatorEngine.recall_8k_cinematic_masters(limit=5, vault_path=vp)
    assert rc["total_in_vault"] == 1

    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    sm = tb.summary()
    assert sm["total_tools_and_skills"] >= 248
    names = {e["name"] for e in tb.list_entries(include_vm=True)}
    for req in (
        "cinema8k_scan_leaders_live",
        "cinema8k_audit_parity",
        "cinema8k_list_camera_profiles",
        "cinema8k_build_hero_model_and_udim",
        "cinema8k_generate_6shot_director_edl",
        "cinema8k_render_still_and_1to1_loupe",
        "cinema8k_render_hevc_nvenc_master_mp4",
        "run_sovereign_8k_cinematic_system",
    ):
        assert req in names


def test_end_to_end_native_8k_cinematic_system_offline(tmp_path: Path) -> None:
    rep = run_sovereign_8k_cinematic_system(
        render_8k_mp4=True,
        n_frames=36,
        allow_network=False,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_8K_CINEMATIC_SYSTEM_WORLD_CLASS_LIVE"
    assert rep["render_8k_master"]["still_8k_resolution"] == "7680x4320"
    assert rep["render_8k_master"]["video_8k_master"]["resolution"] == "7680x4320"
    assert rep["universal_qc_gate"]["ok"] is True
