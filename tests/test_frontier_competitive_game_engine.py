#!/usr/bin/env python3
"""End-to-end tests for Aureon Frontier 4-Tier 3D WebGL 2.0 PBR Game Engine, Gameplay Video Forensics & Market Benchmark."""

from __future__ import annotations

from pathlib import Path

from aureon.intelligence.frontier_webgl2_pbr_3d_runtime import (
    COMPETITIVE_GAME_TIERS,
    emit_frontier_3d_frontend,
    resolve_tier_spec_from_prompt,
)
from aureon.intelligence.sovereign_frontier_competitive_game_engine import (
    MARKET_COMPETITOR_BENCHMARK_MATRIX,
    build_frontier_competitive_game,
    validate_gameplay_video_forensics,
)


def test_tier_resolution_and_3d_webgl2_frontend_emission(tmp_path: Path) -> None:
    assert len(COMPETITIVE_GAME_TIERS) == 4
    assert len(MARKET_COMPETITOR_BENCHMARK_MATRIX) >= 8

    t2 = resolve_tier_spec_from_prompt("Tactical 3D mech fortress battle", tier_key="")
    assert t2["tier_number"] == 2
    t3 = resolve_tier_spec_from_prompt("6-DoF canyon jet flight interceptor", tier_key="")
    assert t3["tier_number"] == 3

    fe = emit_frontier_3d_frontend(tmp_path / "t4_check", resolve_tier_spec_from_prompt(tier_key="tier4"))
    assert fe["ok"] is True
    assert len(fe["js_modules_verified"]) == 4
    assert (tmp_path / "t4_check" / "frontend" / "index.html").is_file()


def test_full_frontier_3d_build_4compilers_and_live_gameplay_video_forensics(tmp_path: Path) -> None:
    res = build_frontier_competitive_game(
        "Chronos Citadel Boss Raid",
        tier_key="tier4",
        output_root=tmp_path,
        gameplay_duration_sec=2.5,
        use_gpu_art=False,
        allow_live_voice=False,
        launch_window=False,
    )
    assert res["ok"] is True
    nat = res["native_4compilers_and_hnclang"]
    assert nat["native_compilers_passed"] == 4
    assert nat["hnc_lang_anticheat"]["bit_exact_parity"] is True

    vp = res["live_gameplay_video_proof"]
    assert vp["ok"] is True
    assert len(vp["console_errors"]) == 0
    assert vp["engine_telemetry"]["instanced_entities"] >= 1200
    assert vp["engine_telemetry"]["draw_calls_per_frame"] <= 16

    vf = validate_gameplay_video_forensics(vp["gameplay_mp4"])
    assert vf["ok"] is True
    assert vf["zero_static_slide_certified"] is True
    assert vf["has_aac_audio_stream"] is True
    assert vf["mean_optical_flow_px"] >= 0.18
