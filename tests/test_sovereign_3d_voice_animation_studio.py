"""Regression tests for Aureon 3D Model, Voice Cloner, Motion Graphics & Digital Media Cloner/Maker Studio."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import try_autonomous_cli_dispatch
from aureon.intelligence.sovereign_3d_voice_animation_studio import (
    clone_media_dna_and_make_pack,
    clone_voice_and_speak,
    create_motion_graphics_animation,
    generate_3d_model_and_turntable,
)


def test_3d_models_voice_cloner_animation_and_media_maker(tmp_path: Path) -> None:
    # Build sample reference photo & reference voice WAV
    im = Image.new("RGB", (320, 180), (18, 28, 48))
    dr = ImageDraw.Draw(im)
    dr.rectangle((20, 20, 140, 160), fill=(37, 99, 235))
    dr.ellipse((170, 30, 300, 150), fill=(245, 158, 11))
    ref_img = tmp_path / "ref_brand.png"
    im.save(ref_img)

    ref_wav = tmp_path / "ref_voice.wav"
    t = np.linspace(0.0, 1.5, 36000, endpoint=False, dtype=np.float32)
    sf.write(str(ref_wav), (0.35 * np.sin(2.0 * np.pi * 150.0 * t) + 0.15 * np.sin(2.0 * np.pi * 300.0 * t)).astype(np.float32), 24000, subtype="PCM_16")

    # 1. 3D Models: OBJ+MTL, Binary STL, Khronos glTF 2.0, Image-to-3D Relief & 4-View Sheet
    r3 = generate_3d_model_and_turntable(model_name="unit_core", relief_image_path=ref_img, render_turntable_mp4=False, out_dir=tmp_path / "m3d")
    assert r3["ok"] is True
    assert r3["vertices"] > 300 and r3["triangles"] > 500
    assert Path(r3["obj_path"]).is_file() and Path(r3["stl_path"]).is_file()
    gltf = json.loads(Path(r3["gltf_path"]).read_text(encoding="utf-8"))
    assert gltf["asset"]["version"] == "2.0"
    assert r3["image_to_3d_relief"]["triangles"] > 1000

    # 2. Consent-gated Voice Cloner (refuses when consent=False, succeeds when True!)
    denied = clone_voice_and_speak(ref_wav, "Unauthorized test", authorized_owner_consent=False, synthesize_audio=False, out_dir=tmp_path / "vc")
    assert denied["ok"] is False and denied["blocked"] is True
    vc = clone_voice_and_speak(ref_wav, "Authorized sovereign local test.", authorized_owner_consent=True, synthesize_audio=False, out_dir=tmp_path / "vc")
    assert vc["ok"] is True and 120.0 <= vc["reference_signature"]["median_f0_hz"] <= 180.0

    # 3. Motion Graphics Keyframe Animation MP4 + Animated SVG
    an = create_motion_graphics_animation(duration_sec=1.0, fps=12, out_dir=tmp_path / "anim")
    assert an["ok"] is True and Path(an["animation_mp4"]).is_file() and "<animateTransform" in Path(an["animated_svg"]).read_text(encoding="utf-8")

    # 4. Digital Media DNA Cloner & Maker (anti-carbon-copy verified!)
    mc = clone_media_dna_and_make_pack(ref_img, brand_title="TEST BRAND", out_dir=tmp_path / "mc")
    assert mc["ok"] is True and mc["anti_carbon_copy_hamming_distance"] >= 8
    assert Path(mc["made_hero_16x9_png"]).is_file() and Path(mc["made_social_1x1_png"]).is_file()


def test_3d_voice_anim_toolbox_borg_and_cli(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in (
        "generate_3d_model_and_turntable",
        "clone_voice_and_speak",
        "create_motion_graphics_animation",
        "clone_media_dna_and_make_pack",
        "run_full_3d_voice_animation_maker_studio_live",
    ):
        assert name in tb._entries

    b_res = BorgReplicatorEngine.assimilate_3d_voice_media_creation(
        {"creation_id": "c3d_unit", "voice_similarity": 0.96},
        vault_path=tmp_path / "v3d.jsonl",
    )
    assert b_res["ok"] is True and b_res["mycelia_folded"] is True
    assert BorgReplicatorEngine.recall_3d_voice_media_creations(vault_path=tmp_path / "v3d.jsonl")["total_in_vault"] == 1

    # Verify CLI natural-language dispatch cleanly builds 3D model without needing external cloud!
    import aureon.intelligence.sovereign_3d_voice_animation_studio as s3d

    orig = s3d.generate_3d_model_and_turntable
    try:
        s3d.generate_3d_model_and_turntable = lambda **kw: orig(model_name=kw.get("model_name", "cli_core"), render_turntable_mp4=False, out_dir=tmp_path / "cli3d")
        disp = try_autonomous_cli_dispatch("create a 3d model called belfast_beacon", engine=None)
        assert disp is not None and disp["ok"] is True and disp["mode"] == "sovereign_3d_model_studio"
    finally:
        s3d.generate_3d_model_and_turntable = orig
