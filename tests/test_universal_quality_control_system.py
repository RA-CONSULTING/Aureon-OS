"""Regression tests for Aureon Universal Asset Quality Control System (fail-closed detection + auto-remediation)."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.qc_industry_standards_research import scan_industry_qc_standards_live
from aureon.intelligence.universal_quality_control_system import (
    auto_remediate_and_certify_asset,
    inspect_3d_mesh_asset_qc,
    inspect_audio_asset_qc,
    inspect_code_and_document_qc,
    inspect_image_asset_qc,
    inspect_web_html_asset_qc,
    qc_certification_gate_check,
)


def test_qc_standards_and_fail_closed_defect_detection(tmp_path: Path) -> None:
    std = scan_industry_qc_standards_live(allow_network=False)
    assert std["ok"] is True and std["asset_classes_benchmarked"] == 6

    # 1. Fail-closed on flat blurry low-contrast image!
    bad_img = tmp_path / "blurry_flat.png"
    Image.new("RGB", (600, 600), (128, 128, 128)).save(bad_img)
    r_bad_img = inspect_image_asset_qc(bad_img)
    assert r_bad_img["ok"] is False and len(r_bad_img["defects"]) >= 2

    # Pass + beat industry benchmark on crisp high-contrast architectural image
    good_img = tmp_path / "crisp_studio.png"
    im = Image.new("RGB", (900, 600), (248, 250, 252))
    dr = ImageDraw.Draw(im)
    for i in range(18):
        dr.rectangle((30 + i * 46, 40, 64 + i * 46, 560), fill=(15, 23, 42) if i % 2 == 0 else (37, 99, 235))
    im.save(good_img)
    r_good_img = inspect_image_asset_qc(good_img)
    assert r_good_img["ok"] is True and r_good_img["verdict"] == "BEATS_INDUSTRY_STANDARD"

    # 2. Fail-closed on hard-clipped audio + Auto-Remediation fixes it cleanly!
    clipped_wav = tmp_path / "clipped.wav"
    t = np.linspace(0.0, 1.2, 28800, endpoint=False, dtype=np.float32)
    wave = np.clip(1.6 * np.sin(2.0 * np.pi * 220.0 * t) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 5.0 * t)), -1.0, 1.0)
    sf.write(str(clipped_wav), wave, 24000, subtype="PCM_16")
    r_clip = inspect_audio_asset_qc(clipped_wav)
    assert r_clip["ok"] is False and any("digital_clipping" in d for d in r_clip["defects"])

    rem_aud = auto_remediate_and_certify_asset(clipped_wav, out_dir=tmp_path / "rem")
    assert rem_aud["remediated"] is True and rem_aud["after"]["ok"] is True and rem_aud["after"]["metrics"]["peak_dbfs"] < -0.5

    # Also test soft image auto-remediation!
    soft_img = tmp_path / "soft.png"
    im.filter(ImageFilter.GaussianBlur(radius=3.0)).save(soft_img)
    rem_img = auto_remediate_and_certify_asset(soft_img, out_dir=tmp_path / "rem")
    assert rem_img["after"]["metrics"]["sharpness"] >= rem_img["before"]["metrics"]["sharpness"]

    # 3. Fail-closed on truncated corrupt binary STL & broken Python syntax + AI slop Markdown!
    bad_stl = tmp_path / "corrupt.stl"
    bad_stl.write_bytes(b"hdr".ljust(80, b" ") + struct.pack("<I", 10) + b"short")
    assert inspect_3d_mesh_asset_qc(bad_stl)["ok"] is False

    bad_py = tmp_path / "broken.py"
    bad_py.write_text("def " + "oops(:\n    pass\n", encoding="utf-8")
    assert inspect_code_and_document_qc(bad_py)["ok"] is False

    slop_md = tmp_path / "slop.md"
    slop_md.write_text("Let us delve into this game-changer in today's fast-paced world!", encoding="utf-8")
    r_slop = inspect_code_and_document_qc(slop_md)
    assert r_slop["ok"] is False and any("banned_ai_slop" in d for d in r_slop["defects"])

    # 4. Web HTML landmark check (pass on clean HTML)
    good_html = tmp_path / "clean.html"
    good_html.write_text('<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width"><title>Clean</title></head><body><h1>Studio</h1><img src="x.png" alt="Preview"/></body></html>', encoding="utf-8")
    assert inspect_web_html_asset_qc(good_html, run_chrome=False)["ok"] is True

    gate = qc_certification_gate_check([good_img, good_html], min_score=85.0, run_chrome=False)
    assert gate["ok"] is True and gate["passed"] == 2


def test_qc_toolbox_and_borg_wiring(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in (
        "scan_industry_qc_standards_live",
        "inspect_any_asset_qc",
        "auto_remediate_and_certify_asset",
        "qc_certification_gate_check",
        "run_universal_asset_quality_control_sweep",
    ):
        assert name in tb._entries

    b_res = BorgReplicatorEngine.assimilate_qc_certification(
        {"merkle_seal": "abc1234567890def", "assets_inspected": 28, "assets_passed": 28, "assets_beating_competitors": 26, "overall_mean_score": 96.4},
        vault_path=tmp_path / "qc_vault.jsonl",
    )
    assert b_res["ok"] is True and b_res["mycelia_folded"] is True
    assert BorgReplicatorEngine.recall_qc_certifications(vault_path=tmp_path / "qc_vault.jsonl")["total_in_vault"] == 1
    assert json.loads(Path(b_res["vault_path"]).read_text(encoding="utf-8").splitlines()[0])["overall_mean_score"] == 96.4
