#!/usr/bin/env python3
"""Tests for Aureon Sovereign Autonomous YouTube & LinkedIn Content Pipeline."""

from __future__ import annotations

import json
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.sovereign_autonomous_content_pipeline import (
    produce_youtube_and_linkedin_content_pack,
    publish_ready_content_packs,
    youtube_vault_readiness,
)


def test_produce_and_honest_oauth_staging(tmp_path: Path) -> None:
    pack = produce_youtube_and_linkedin_content_pack(
        topic_index=0,
        image_engine="procedural_editorial",
        allow_voice=False,
        video_width=1280,
        video_height=720,
        duration_sec=3.0,
        out_dir=tmp_path,
    )
    assert pack["ok"] is True
    assert Path(pack["thumbnail_png"]).is_file()
    assert Path(pack["video"]["mp4_path"]).is_file()
    assert Path(pack["srt_path"]).is_file()
    assert Path(pack["youtube_metadata_json"]).is_file()
    assert Path(pack["linkedin_post_json"]).is_file()
    assert pack["qc"]["thumbnail_ok"] is True
    assert pack["qc"]["video_ok"] is True

    meta = json.loads(Path(pack["youtube_metadata_json"]).read_text(encoding="utf-8"))
    assert meta["snippet"]["categoryId"] == "28"
    li = json.loads(Path(pack["linkedin_post_json"]).read_text(encoding="utf-8"))
    assert li["ai_screening_risk"] == "LOW"

    yt_stat = youtube_vault_readiness()
    assert yt_stat["service"] == "youtube_api"
    assert yt_stat["secrets_exposed"] is False

    pub = publish_ready_content_packs(max_packs=1, queue_dir=tmp_path)
    assert pub["ok"] is True
    assert pub["packs_checked"] == 1

    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    keys = set(tb._entries.keys())
    assert {"autonomous_content_produce_pack", "autonomous_content_publish_ready", "youtube_oauth_status"}.issubset(keys)
