#!/usr/bin/env python3
"""Tests for Aureon Sovereign Promotional Studio, GitHub README Upgrader & Hugging Face Sync Engine."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _PROMO_GITHUB_HF_SYNC_RE
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_promotional_release_engine import (
    run_sovereign_promotional_release_engine,
)


def test_promo_release_engine_offline_idempotent(tmp_path: Path) -> None:
    fake_readme = tmp_path / "README.md"
    fake_readme.write_text("# Aureon OS\n\n## Quick start in five minutes\n\nHello.\n", encoding="utf-8")

    rep1 = run_sovereign_promotional_release_engine(
        allow_live=False,
        update_readme=True,
        upload_huggingface=False,
        sync_to_obsidian=False,
        readme_path=fake_readme,
        media_dir=tmp_path / "media",
        out_dir=tmp_path / "out",
    )
    assert rep1["ok"] is True
    assert rep1["verdict"] == "PROMOTIONAL_KIT_GITHUB_AND_HF_ALIGNED"
    assert rep1["github_readme"]["action"] == "inserted"
    assert rep1["press_kit"]["ai_screening_risk"] == "LOW"
    assert Path(rep1["audio_video"]["mp4_path"]).is_file()
    assert Path(rep1["audio_video"]["mp3_path"]).is_file()
    assert "gaxlec@gmail.com" not in fake_readme.read_text(encoding="utf-8").lower()

    # Second run refreshes idempotently without duplicating the showcase section
    rep2 = run_sovereign_promotional_release_engine(
        allow_live=False,
        update_readme=True,
        upload_huggingface=False,
        sync_to_obsidian=False,
        readme_path=fake_readme,
        media_dir=tmp_path / "media",
        out_dir=tmp_path / "out",
    )
    assert rep2["ok"] is True
    assert rep2["github_readme"]["action"] == "refreshed"
    assert fake_readme.read_text(encoding="utf-8").count("AUREON_PROMO_SHOWCASE_2027_START") == 1


def test_promo_release_toolbox_and_cli_8pr() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    for name in ("promo_release_build_assets_and_sync_github_hf", "promo_release_status"):
        assert tb.inspect(name)["ok"] is True

    prompt = "Update the GitHub README showcasing all capabilities and create all the promotional material"
    assert _PROMO_GITHUB_HF_SYNC_RE.search(prompt)
    assert not should_start_build_interview(prompt)
