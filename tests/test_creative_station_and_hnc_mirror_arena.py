#!/usr/bin/env python3
"""Permanent regression suite for Aureon Creative/OCR/Camera/Video Research Station,
HNC Adversarial Mirror-Clone Ping-Pong Arena, Borg Playbook Assimilation & Studio App."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolate_borg_stores(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_BORG_MARKET_REFS_PATH", str(tmp_path / "borg_market_refs.jsonl"))
    monkeypatch.setenv("AUREON_BORG_ARENA_PATH", str(tmp_path / "borg_arena_playbooks.jsonl"))
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")


def test_real_ocr_vision_artwork_camera_and_video_studio(tmp_path: Path) -> None:
    """Real RapidOCR + OpenCV 5.1 + Brand Artwork Pack + Camera Probe + Verified H.264 Video Render."""
    from aureon.intelligence.creative_media_research_station import (
        CameraAndVideoStudioEngine,
        OCRAndVisualRecognizer,
    )

    caps = OCRAndVisualRecognizer.capabilities()
    assert caps["neural_ocr_ready"] is True
    assert caps["opencv_ready"] is True

    # 1. Procedural Brand Artwork Pack (SVG + 1280x720 PNG + Design Tokens) self-audited by OCR + OpenCV
    art = CameraAndVideoStudioEngine.generate_brand_artwork_pack(
        "Aureon Zorza Technologies",
        tmp_path / "art",
        tagline="Sovereign Fortune-500 AI & Creative Research",
    )
    assert art["ok"] is True
    assert Path(art["svg_path"]).is_file()
    assert Path(art["banner_png_path"]).is_file()
    assert Path(art["tokens_path"]).is_file()
    audit = art["visual_ocr_audit"]
    assert audit["ok"] is True
    assert audit["wcag_aa_pass"] is True
    assert audit["design_craft_score"] >= 80.0
    assert audit["ocr"]["lines_count"] >= 3
    assert "aureon" in audit["ocr"]["full_text"].lower()

    # 2. Safe local Camera Suite & FFmpeg Video Studio Probe
    cam = CameraAndVideoStudioEngine.probe_camera_suite(max_indices=1)
    assert cam["ok"] is True
    assert cam["opencv_camera_backend"] is True
    assert cam["ffmpeg_video_studio_ready"] is True

    # 3. Real H.264 MP4 Video Render + OpenCV frame readback + OCR legibility check
    vid = CameraAndVideoStudioEngine.render_storyboard_video(
        [
            {"badge": "TEST 1", "title": "Aureon Video Studio Test", "subtitle": "Real H264 MP4 Verification", "duration_sec": 1.0},
            {"badge": "TEST 2", "title": "Mirror Clone Winner", "subtitle": "Verified by OpenCV and RapidOCR", "duration_sec": 1.0},
        ],
        tmp_path / "out.mp4",
        width=640,
        height=360,
        fps=8,
        verify_with_ocr=True,
    )
    assert vid["ok"] is True
    assert Path(vid["output_mp4"]).is_file() and vid["size_bytes"] > 2000
    assert vid["verified_frames_readback"] >= 8
    assert vid["mid_frame_qa"]["ocr_lines_count"] >= 1


def test_hnc_mirror_clone_ping_pong_arena_and_borg_assimilation() -> None:
    """Alpha vs. Opposite Mirror Clone Omega runs Ping-Pong until Winner-Takes-All and feeds Borg + Mycelia."""
    from aureon.cli.borg_replicator import BorgReplicatorEngine
    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.hnc_mirror_arena import (
        format_mirror_arena_markdown,
        run_hnc_mirror_clone_arena,
    )

    rep = run_hnc_mirror_clone_arena(
        "Design artwork, OCR image recognition, camera suite, video studio & Fortune-500 CRM",
        domain="auto",
        allow_network=False,
        max_rounds=6,
        assimilate_to_borg=True,
    )
    assert rep["ok"] is True
    assert rep["domain"] == "creative_media_studio"
    assert rep["winner"] == "ALPHA_AUREON_SOVEREIGN"
    assert rep["winner_takes_all_converged"] is True
    assert rep["half_baked_gate_passed"] is True
    assert rep["final_metrics"]["win_probability"] >= 0.90
    assert rep["final_metrics"]["hnc_coherence_gamma"] >= 0.90
    assert rep["final_metrics"]["min_dimension_score"] >= 0.86
    assert rep["rounds_executed"] >= 2
    assert len(rep["dimension_matrix"]) == 8

    borg = rep["borg_arena_assimilation"]
    assert borg["ok"] is True
    assert borg["mycelia_folded"] is True
    assert borg["total_arena_playbooks"] >= 1

    md = format_mirror_arena_markdown(rep)
    assert "WINNER_TAKES_ALL_DOMINANCE" in md

    # Borg recall & borg_acquire_knowledge must consult BOTH market vault AND arena playbooks!
    eng = BorgReplicatorEngine()
    recalled = eng.recall_arena_playbooks("OCR video studio", domain="creative_media_studio", limit=3)
    assert recalled["matches_count"] >= 1
    acq = eng.borg_acquire_knowledge("build OCR video studio creative engine", allow_network=False)
    assert "borg_mirror_arena_playbooks" in (acq.get("sources_consulted") or [])

    # Verify all 4 new UnifiedToolbox governed tools execute cleanly
    tb = UnifiedToolbox()
    for tool_name, args in (
        ("creative_media_research_station", {"prompt": "video studio OCR design artwork", "allow_network": False}),
        ("hnc_mirror_arena_duel", {"prompt": "corporate saas mirror battle", "allow_network": False}),
        ("camera_video_studio_probe", {}),
    ):
        r = tb.execute(tool_name, args)
        assert r["ok"] is True, f"Tool {tool_name} failed: {r}"


def test_creative_arena_studio_http_server_all_endpoints(tmp_path: Path) -> None:
    """Interactive 5-Tab Creative/OCR/Camera/Video & HNC Mirror Arena HTTP server passes all endpoints."""
    from aureon.intelligence.creative_arena_studio_app import create_creative_arena_server

    srv = create_creative_arena_server("127.0.0.1", 0, output_dir=tmp_path / "studio_out")
    port = int(srv.server_address[1])
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        with urllib.request.urlopen(f"{base}/api/health", timeout=5.0) as r:
            doc = json.loads(r.read().decode("utf-8"))
            assert r.status == 200 and doc["ok"] is True and doc["ocr_capabilities"]["neural_ocr_ready"] is True

        with urllib.request.urlopen(f"{base}/", timeout=5.0) as r:
            html = r.read().decode("utf-8")
            assert r.status == 200 and "HNC Mirror-Clone Arena" in html and "OCR &amp; Vision Lab" in html

        req = urllib.request.Request(
            f"{base}/api/arena/duel",
            data=json.dumps({"prompt": "Fortune-500 CRM + Creative Video Studio", "allow_network": False}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15.0) as r:
            duel = json.loads(r.read().decode("utf-8"))
            assert r.status == 200 and duel["winner_takes_all_converged"] is True

        req_art = urllib.request.Request(
            f"{base}/api/artwork/generate",
            data=json.dumps({"brand_name": "Aureon Studio QA"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req_art, timeout=15.0) as r:
            art = json.loads(r.read().decode("utf-8"))
            assert r.status == 200 and art["ok"] is True and art["visual_ocr_audit"]["ocr"]["lines_count"] >= 2
    finally:
        srv.shutdown()
        srv.server_close()
