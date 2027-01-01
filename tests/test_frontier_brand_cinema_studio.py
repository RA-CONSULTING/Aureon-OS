#!/usr/bin/env python3
"""Permanent regression tests for Aureon's 6-Stage Frontier Brand Motion-Graphics Cinema Studio."""

from __future__ import annotations

import threading
import urllib.request
from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.creative_arena_studio_app import create_creative_arena_server
from aureon.intelligence.frontier_brand_cinema_studio import run_staged_frontier_brand_cinema


def test_six_stage_frontier_brand_cinema_end_to_end(tmp_path: Path) -> None:
    vault = tmp_path / "borg_frontier_cinema.jsonl"
    rep = run_staged_frontier_brand_cinema(
        brand_name="Aureon Zorza Technologies",
        campaign_brief="Outperform bloated cloud AI, SaaS and voice APIs with sovereign 16-app OS and 12-clone P2P league",
        brand_theme="auto",
        aspects=("16:9", "9:16"),
        fps=16,
        allow_network=False,
        verify_voice_stt=True,
        assimilate_to_borg=True,
        out_dir=tmp_path / "cinema_out",
        vault_path=vault,
    )

    assert rep["ok"] is True
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["borrowed_model_fallback"] is False
    assert rep["verdict"] == "FRONTIER_BRAND_CINEMA_READY"
    assert rep["frontier_cinema_ready"] is True
    assert rep["overall_anti_slop_score"] >= 90.0

    # Verify all 6 collaborative stages executed and passed
    stages = rep["staged_pipeline_log"]
    assert len(stages) == 6
    assert all(s["ok"] is True for s in stages)
    assert rep["dream_engine_schematic"]["key_nouns"]
    assert rep["market_and_money_inspiration"]["total_annual_incumbent_leak_usd"] > 100000

    # Verify Multi-Voice Cast + Cinematic Score + SFX + Sidechain Ducking (-14 LUFS, 0 clips)
    ap = rep["audio_post_production"]
    assert ap["ok"] is True
    assert ap["distinct_voices_count"] >= 2
    assert len(ap["act_timings"]) == 4
    assert ap["cinematic_score_and_sfx"]["enabled"] is True
    assert ap["cinematic_score_and_sfx"]["sidechain_ducking_db"] == -11.0
    assert ap["mastering"]["broadcast_master_pass"] is True
    assert ap["mastering"]["clipped_samples"] == 0
    assert Path(ap["artifacts"]["master_wav"]).is_file()
    assert Path(ap["artifacts"]["master_mp3"]).is_file()
    assert ap["intelligibility_qa"]["ok"] is True
    assert ap["intelligibility_qa"]["transcribed_words"] >= 15

    # Verify both 16:9 and 9:16 Frontier Motion-Graphics Exports + 4 distinct Act keyframes each
    exports = rep["multi_aspect_exports"]
    assert len(exports) == 2
    for ex in exports:
        assert ex["ok"] is True
        assert ex["audio_muxed"] is True
        assert Path(ex["video_mp4"]).is_file()
        assert len(ex["act_keyframes"]) == 4
        assert all(Path(kf).is_file() for kf in ex["act_keyframes"])
        au = ex["anti_slop_audit"]
        assert au["passed"] is True
        assert au["optical_and_motion"]["dynamic_motion_confirmed"] is True
        assert au["optical_and_motion"]["max_wcag_contrast_ratio"] >= 4.5
        assert au["optical_and_motion"]["ocr_legible_chars"] >= 40

    # Verify Borg & 64-bit Mycelia assimilation
    assert rep["borg_content_assimilation"]["ok"] is True
    assert rep["borg_content_assimilation"]["mycelia_folded"] is True
    rec = BorgReplicatorEngine.recall_content_campaigns("Aureon", vault_path=vault)
    assert rec["ok"] is True and rec["total_in_vault"] == 1


def test_toolbox_and_studio_tab9_frontier_cinema_wired(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    assert "frontier_brand_cinema_produce" in tb._entries

    srv = create_creative_arena_server("127.0.0.1", 0, output_dir=tmp_path / "studio_out")
    port = int(srv.server_address[1])
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5.0) as r:
            html = r.read().decode("utf-8")
        assert "btn-build-frontier" in html
        assert "Frontier Brand Motion-Graphics Cinema" in html
        assert "cnt-filmstrip" in html
    finally:
        srv.shutdown()
        srv.server_close()
