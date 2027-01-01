"""Regression tests for Aureon Sovereign Photo & Video Editing Suite + 10-Product Market Intelligence."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import try_autonomous_cli_dispatch
from aureon.intelligence.photo_video_market_intelligence import (
    audit_aureon_vs_photo_video_editors,
    scan_photo_video_editors_live,
)
from aureon.intelligence.sovereign_photo_video_editor import (
    SovereignPhotoEditorEngine,
    _find_ffmpeg,
    chroma_key_green_screen_proof,
    photo_editor_develop_and_retouch,
    photo_editor_remove_background,
    video_editor_auto_caption_and_master,
    video_editor_auto_reframe_9x16,
    video_editor_grade_and_scopes,
)


def test_photo_video_market_recon_and_100pct_parity() -> None:
    recon = scan_photo_video_editors_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["products_analyzed"] == 10
    assert recon["estimated_annual_creative_rent_gbp"] > 2000

    audit = audit_aureon_vs_photo_video_editors()
    assert audit["ok"] is True
    assert audit["after_parity_pct"] == 100.0
    assert audit["gaps_closed_count"] == 12


def test_photo_and_video_editing_engines_end_to_end(tmp_path: Path) -> None:
    # Build synthetic high-contrast test photo (subject centered on bright backdrop)
    im = Image.new("RGB", (320, 240), (242, 245, 250))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((85, 45, 235, 195), radius=24, fill=(37, 99, 235), outline=(15, 23, 42), width=4)
    dr.ellipse((125, 85, 195, 155), fill=(245, 158, 11))
    src_png = tmp_path / "sample.png"
    im.save(src_png)

    # 1. Photo Develop + Blend + Inpaint + 2x Super-Res + Split PNG
    dev = photo_editor_develop_and_retouch(src_png, upscale_2x=True, out_dir=tmp_path)
    assert dev["ok"] is True
    assert dev["upscaled_2x_size"] == "640x480"
    assert Path(dev["before_after_split_png"]).is_file()

    # Verify all 6 Photoshop blend modes execute cleanly
    arr = np.asarray(im, dtype=np.uint8)
    for mode in ("normal", "multiply", "screen", "overlay", "soft_light", "lighten"):
        out = SovereignPhotoEditorEngine.blend_layer(arr, arr, mode=mode, opacity=0.5)
        assert out.shape == arr.shape

    # 2. GrabCut Transparent RGBA Cutout
    cut = photo_editor_remove_background(src_png, out_dir=tmp_path)
    assert cut["ok"] is True
    assert Image.open(cut["transparent_rgba_png"]).mode == "RGBA"

    # 3. Chroma-Key Green Screen VFX Proof
    ck = chroma_key_green_screen_proof(src_png, out_dir=tmp_path)
    assert ck["ok"] is True and ck["green_keyed_pct"] > 45.0

    # 4. Generate 2s test MP4 with audio via FFmpeg, then run DaVinci Grade+Scopes, 9:16 Reframe & Fairlight -14 LUFS!
    test_mp4 = tmp_path / "sample_video.mp4"
    ff = _find_ffmpeg()
    rc = subprocess.run(
        [
            ff, "-y",
            "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=2.5",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=2.5",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", str(test_mp4),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=30,
    ).returncode
    assert rc == 0 and test_mp4.is_file()

    vg = video_editor_grade_and_scopes(test_mp4, start_sec=0.0, duration_sec=2.0, speed=1.25, out_dir=tmp_path)
    assert vg["ok"] is True and Path(vg["scopes_png"]).is_file()

    vv = video_editor_auto_reframe_9x16(vg["graded_mp4"], out_dir=tmp_path)
    assert vv["ok"] is True and vv["probe"]["width"] == 720 and vv["probe"]["height"] == 1280

    vm = video_editor_auto_caption_and_master(vg["graded_mp4"], run_whisper=False, out_dir=tmp_path)
    assert vm["ok"] is True and vm["target_lufs"] == -14.0 and Path(vm["mastered_mp4"]).is_file()


def test_photo_video_toolbox_borg_and_cli_wiring(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in (
        "scan_photo_video_editors_live",
        "audit_aureon_vs_photo_video_editors",
        "photo_editor_develop_and_retouch",
        "photo_editor_remove_background",
        "video_editor_grade_and_scopes",
        "video_editor_auto_reframe_9x16",
        "video_editor_auto_caption_and_master",
        "run_full_photo_video_editor_suite_live",
    ):
        assert name in tb._entries

    b_res = BorgReplicatorEngine.assimilate_photo_video_edit_session(
        {"products_analyzed": 10, "after_parity_pct": 100.0},
        vault_path=tmp_path / "pv_vault.jsonl",
    )
    assert b_res["ok"] is True and b_res["mycelia_folded"] is True
    assert BorgReplicatorEngine.recall_photo_video_edit_sessions(vault_path=tmp_path / "pv_vault.jsonl")["total_in_vault"] == 1

    d_pv = try_autonomous_cli_dispatch("compare aureon against photoshop and davinci", engine=None)
    assert d_pv is not None and d_pv["ok"] is True and d_pv["mode"] == "photo_video_editor_parity_audit"
