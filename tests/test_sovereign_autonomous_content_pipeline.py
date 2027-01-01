#!/usr/bin/env python3
"""Tests for Aureon Sovereign Autonomous YouTube & LinkedIn Content Pipeline."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.integrations.docker_browser_vm import LINKEDIN_CHANNEL_URLS
from aureon.intelligence.sovereign_autonomous_content_pipeline import (
    CONTENT_TOPICS,
    MAX_POSTS_PER_DAY_PER_CHANNEL,
    MIN_HOURS_BETWEEN_POSTS_PER_CHANNEL,
    can_publish_channel,
    produce_youtube_and_linkedin_content_pack,
    publish_ready_content_packs,
    record_channel_publish,
    youtube_vault_readiness,
)


def test_18_unique_topics_across_3_channels() -> None:
    assert len(CONTENT_TOPICS) == 18
    slugs = [t["slug"] for t in CONTENT_TOPICS]
    titles = [t["title"] for t in CONTENT_TOPICS]
    assert len(set(slugs)) == 18
    assert len(set(titles)) == 18
    for ch in ("gary_profile", "aureon_zorza", "src_engineering"):
        assert ch in LINKEDIN_CHANNEL_URLS
        assert sum(1 for t in CONTENT_TOPICS if t["channel"] == ch) == 6


def test_dedupe_spacing_and_daily_cap_per_channel(tmp_path: Path) -> None:
    sp = tmp_path / "schedule.json"
    t0 = datetime(2027, 1, 1, 1, 0, 0, tzinfo=UTC)

    # First post on aureon_zorza allowed
    g1 = can_publish_channel("aureon_zorza", "Unique post alpha", now=t0, state_path=sp)
    assert g1["ok"] is True
    record_channel_publish("aureon_zorza", "Unique post alpha", now=t0, state_path=sp)

    # Exact duplicate blocked even on another channel / later time
    g_dup = can_publish_channel("src_engineering", "  unique   post ALPHA ", now=t0 + timedelta(hours=12), state_path=sp)
    assert g_dup["ok"] is False and g_dup["reason"] == "duplicate_content_hash"

    # Second post on same channel within < 6h blocked by spacing cooldown
    g_cool = can_publish_channel("aureon_zorza", "Unique post beta", now=t0 + timedelta(hours=2), state_path=sp)
    assert g_cool["ok"] is False and g_cool["reason"].startswith("spacing_cooldown:")

    # Independent channel allowed immediately with unique text
    g_src = can_publish_channel("src_engineering", "Unique SRC engineering post", now=t0 + timedelta(minutes=5), state_path=sp)
    assert g_src["ok"] is True

    # Posts 2 & 3 on aureon_zorza allowed after >= 6h spacing each; 4th hits 3/day cap
    for i in range(1, MAX_POSTS_PER_DAY_PER_CHANNEL):
        ti = t0 + timedelta(hours=MIN_HOURS_BETWEEN_POSTS_PER_CHANNEL * i + 0.1)
        gi = can_publish_channel("aureon_zorza", f"Unique post {i}", now=ti, state_path=sp)
        assert gi["ok"] is True
        record_channel_publish("aureon_zorza", f"Unique post {i}", now=ti, state_path=sp)

    g_cap = can_publish_channel("aureon_zorza", "Unique post 4th same day", now=t0 + timedelta(hours=22), state_path=sp)
    assert g_cap["ok"] is False and g_cap["reason"].startswith("daily_channel_cap_reached:")


def test_produce_and_honest_oauth_staging(tmp_path: Path) -> None:
    pack = produce_youtube_and_linkedin_content_pack(
        topic_index=0,
        channel="src_engineering",
        image_engine="procedural_editorial",
        allow_voice=False,
        video_width=1280,
        video_height=720,
        duration_sec=3.0,
        out_dir=tmp_path,
    )
    assert pack["ok"] is True
    assert pack["channel"] == "src_engineering"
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
    assert li["channel"] == "src_engineering"

    yt_stat = youtube_vault_readiness()
    assert yt_stat["service"] == "youtube_api"
    assert yt_stat["secrets_exposed"] is False

    pub = publish_ready_content_packs(max_packs=1, queue_dir=tmp_path, allow_docker_browser=False)
    assert pub["ok"] is True
    assert pub["packs_checked"] == 1

    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    keys = set(tb._entries.keys())
    assert {"autonomous_content_produce_pack", "autonomous_content_publish_ready", "youtube_oauth_status", "vm_docker_browser_linkedin_publish"}.issubset(keys)
