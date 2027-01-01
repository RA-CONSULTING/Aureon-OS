#!/usr/bin/env python3
"""Tests for Aureon Sovereign 4K UHD Cinematic Showcase & User Playbook Studio."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.sovereign_4k_showcase_cinema import (
    build_showcase_chapters,
    produce_sovereign_4k_cinematic_showcase,
)


def test_10_chapter_showcase_curriculum_completeness() -> None:
    chapters = build_showcase_chapters()
    assert len(chapters) == 10
    for idx, ch in enumerate(chapters, start=1):
        assert ch["number"] == idx
        assert len(ch["steps"]) == 3
        assert len(ch["metrics"]) == 4
        assert ch["cli_command"]
        assert ch["use_case"]
        assert ch["narration"]


def test_showcase_pipeline_renders_verified_video_playbook_and_qc(tmp_path: Path) -> None:
    rep = produce_sovereign_4k_cinematic_showcase(
        width=1280,
        height=720,
        fps=24,
        synthesize_voices=False,
        prefer_nvenc=True,
        capture_chrome=False,
        sync_to_obsidian=False,
        max_chapters=2,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_4K_SHOWCASE_CERTIFIED_LIVE"
    assert Path(rep["mp4_path"]).is_file()
    assert Path(rep["master_audio_wav"]).is_file()
    assert Path(rep["contact_sheet_png"]).is_file()
    assert Path(rep["companion_docs"]["playbook_pdf"]).is_file()
    assert Path(rep["companion_docs"]["playbook_md"]).is_file()
    assert Path(rep["companion_docs"]["srt_path"]).is_file()
    assert Path(rep["companion_docs"]["edl_path"]).is_file()
    assert rep["video_qc"]["ok"] is True
    assert rep["audio_qc"]["ok"] is True
    assert rep["universal_qc_gate"]["ok"] is True

    # Borg vault isolation test
    vpath = tmp_path / "borg_4k_test.jsonl"
    ass = BorgReplicatorEngine.assimilate_4k_showcase(
        {"resolution": "3840x2160", "fps": 24, "duration_sec": 120.0, "video_qc_score": 100.0, "audio_qc_score": 100.0},
        vault_path=vpath,
    )
    assert ass["ok"] is True
    rec = BorgReplicatorEngine.recall_4k_showcases(limit=5, vault_path=vpath)
    assert rec["total_in_vault"] == 1

    # UnifiedToolbox registration check
    tb = UnifiedToolbox()
    assert tb.inspect("list_4k_showcase_chapters")["ok"] is True
    assert tb.inspect("produce_sovereign_4k_cinematic_showcase")["ok"] is True
    assert tb.inspect("produce_complete_all_tools_4k_showcase")["ok"] is True


def test_complete_18_chapter_all_tools_100pct_coverage_and_render(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_4k_complete_arsenal_showcase import (
        build_complete_18_chapter_arsenal,
        produce_complete_all_tools_4k_showcase,
    )

    chapters, all_tools = build_complete_18_chapter_arsenal()
    assert len(chapters) == 18
    assert len(all_tools) >= 200
    assert sum(c["tool_count"] for c in chapters) == len(all_tools)
    assert len({t["layer"] for t in all_tools}) == 7

    rep = produce_complete_all_tools_4k_showcase(
        width=1280,
        height=720,
        fps=24,
        synthesize_voices=False,
        prefer_nvenc=True,
        capture_chrome=False,
        sync_to_obsidian=False,
        max_chapters=2,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_4K_ALL_TOOLS_SHOWCASE_CERTIFIED_LIVE"
    assert rep["tool_coverage_pct"] == 100.0
    assert Path(rep["companion_docs"]["reference_pdf"]).is_file()
    assert Path(rep["portal_ui"]["html_path"]).is_file()
