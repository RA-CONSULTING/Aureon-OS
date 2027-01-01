#!/usr/bin/env python3
"""Permanent regression suite for Aureon Video-to-Text Converter & On-the-Fly Self-Learning Engine."""

from __future__ import annotations

import json
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolate_video_vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_BORG_VIDEO_VAULT_PATH", str(tmp_path / "borg_video_vault.jsonl"))
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")


def _make_narrated_test_mp4(out_mp4: Path, tmp_dir: Path) -> Path:
    """Create a real playable 2.5s H.264 MP4 WITH real synthesized speech audio + crisp on-screen text."""
    import imageio_ffmpeg

    from aureon.intelligence.creative_media_research_station import CameraAndVideoStudioEngine

    silent_mp4 = tmp_dir / "silent.mp4"
    r = CameraAndVideoStudioEngine.render_storyboard_video(
        [
            {
                "badge": "LESSON 1",
                "title": "Rust Compiler and SHA256 Security Audit",
                "subtitle": "Verify SQLite WAL persistence and OCR accuracy on every build",
                "duration_sec": 2.5,
            }
        ],
        silent_mp4,
        width=640,
        height=360,
        fps=8,
        verify_with_ocr=False,
    )
    assert r["ok"] is True

    wav_path = tmp_dir / "speech.wav"
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = 1; "
        f"$s.SetOutputToWaveFile('{str(wav_path)}'); "
        "$s.Speak('Always verify security audits and compile native Rust binaries for peak performance.'); "
        "$s.Dispose();"
    )
    p_tts = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=30, check=False)
    if p_tts.returncode == 0 and wav_path.is_file() and wav_path.stat().st_size > 1000:
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        p_mux = subprocess.run(
            [ff, "-y", "-i", str(silent_mp4), "-i", str(wav_path), "-c:v", "copy", "-c:a", "aac", "-shortest", str(out_mp4)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if p_mux.returncode == 0 and out_mp4.is_file():
            return out_mp4
    out_mp4.write_bytes(silent_mp4.read_bytes())
    return out_mp4


def test_video_to_text_speech_ocr_borg_mycelia_and_folder_dedup(tmp_path: Path) -> None:
    """Real narrated MP4 -> local Whisper STT + RapidOCR visual text -> Borg Vault + 64-bit Mycelia + folder dedup."""
    from aureon.cli.borg_replicator import BorgReplicatorEngine
    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.video_to_text_self_learner import (
        feed_videos_directory_to_learn,
        ingest_video_and_learn_on_the_fly,
        video_to_text_capabilities,
    )

    caps = video_to_text_capabilities()
    assert caps["stt_ready"] is True
    assert caps["ffmpeg_ready"] is True
    assert caps["neural_ocr_ready"] is True

    vid_dir = tmp_path / "inbox_videos"
    vid_dir.mkdir(parents=True, exist_ok=True)
    mp4 = _make_narrated_test_mp4(vid_dir / "aureon_self_upgrade_lesson.mp4", tmp_path)

    rep = ingest_video_and_learn_on_the_fly(
        mp4,
        focus_goal="Become the best local software engineering and security organism",
        max_keyframes=3,
        learn_to_borg=True,
        crystallize_sft=False,
        store_dir=tmp_path / "knowledge_out",
    )
    assert rep["ok"] is True
    assert rep["speech"]["word_count"] >= 4
    assert rep["visual_ocr"]["keyframes_analyzed"] >= 1
    assert len(rep["visual_ocr"]["full_ocr_text"]) >= 12
    assert Path(rep["artifacts"]["transcript_txt"]).is_file()
    assert Path(rep["artifacts"]["dossier_md"]).is_file()
    assert Path(rep["artifacts"]["dossier_json"]).is_file()
    assert len(rep["self_improvement"]["self_improvement_directives"]) >= 2

    borg = rep["borg_video_assimilation"]
    assert borg["ok"] is True
    assert borg["assimilated_new"] is True
    assert borg["mycelia_folded"] is True

    # Verify Borg recalls the watched video inside BOTH recall_video_lessons() AND borg_acquire_knowledge()!
    eng = BorgReplicatorEngine()
    rec = eng.recall_video_lessons("rust security audit", limit=3)
    assert rec["matches_count"] >= 1
    acq = eng.borg_acquire_knowledge("verify rust security audits for performance", allow_network=False)
    assert "borg_video_learning_vault" in (acq.get("sources_consulted") or [])

    # Verify folder batch feeder deduplicates already-learned SHA-256 video cleanly!
    batch = feed_videos_directory_to_learn(
        vid_dir,
        store_dir=tmp_path / "knowledge_out",
        crystallize_sft=False,
    )
    assert batch["ok"] is True
    assert batch["videos_found"] == 1
    assert batch["newly_learned_count"] == 0
    assert batch["skipped_already_learned_count"] == 1

    # Verify UnifiedToolbox exposes borg_recall_video_lessons cleanly
    tb = UnifiedToolbox()
    tr = tb.execute("borg_recall_video_lessons", {"query": "security", "limit": 3})
    assert tr["ok"] is True and tr["result"]["matches_count"] >= 1


def test_studio_app_video_to_text_api_endpoints(tmp_path: Path) -> None:
    """Interactive Studio Tab 6 API (`/api/video/learn` and `/api/borg/video-lessons`) works live over HTTP."""
    from aureon.intelligence.creative_arena_studio_app import create_creative_arena_server

    mp4 = _make_narrated_test_mp4(tmp_path / "studio_lesson.mp4", tmp_path)
    srv = create_creative_arena_server("127.0.0.1", 0, output_dir=tmp_path / "studio_out")
    port = int(srv.server_address[1])
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        req = urllib.request.Request(
            f"{base}/api/video/learn",
            data=json.dumps({"video_path": str(mp4), "focus_goal": "Upgrade Aureon", "max_keyframes": 2}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30.0) as r:
            res = json.loads(r.read().decode("utf-8"))
            assert r.status == 200 and res["ok"] is True and res["borg_video_assimilation"]["mycelia_folded"] is True

        with urllib.request.urlopen(f"{base}/api/borg/video-lessons", timeout=5.0) as r:
            vl = json.loads(r.read().decode("utf-8"))
            assert r.status == 200 and vl["total_in_vault"] >= 1
    finally:
        srv.shutdown()
        srv.server_close()
