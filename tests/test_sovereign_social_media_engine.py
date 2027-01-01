#!/usr/bin/env python3
"""Tests for Aureon Sovereign Autonomous Social Media, Advertising, Monitoring, Reply & Outreach Engine."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _SOCIAL_MEDIA_ENGINE_RE
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_social_media_engine import (
    SovereignSocialLedger,
    publish_social_content,
    run_sovereign_social_media_engine,
    scan_social_competitors_and_sectors,
)


def test_social_ledger_sha256_chain_and_tamper_detection(tmp_path: Path) -> None:
    db = tmp_path / "social_test.db"
    led = SovereignSocialLedger(db_path=db)
    led.append_audit("init_profiles", {"count": 4})
    led.append_audit("stage_campaigns", {"count": 6})
    assert led.verify_audit_chain()["ok"] is True

    # Tamper 1 row directly in SQLite and confirm instant cryptographic detection
    with sqlite3.connect(str(db)) as con:
        con.execute("UPDATE audit_chain SET payload_json=? WHERE seq=1", ('{"count":999}',))
    chk = led.verify_audit_chain()
    assert chk["ok"] is False
    assert chk["broken_seq"] == 1


def test_social_competitors_and_full_offline_pipeline(tmp_path: Path) -> None:
    res_scan = scan_social_competitors_and_sectors(allow_live=False)
    assert res_scan["ok"] is True
    assert res_scan["leaders_total"] == 10
    assert res_scan["annual_social_saas_replaced_gbp"] > 100000

    rep = run_sovereign_social_media_engine(
        allow_live=False,
        allow_live_publish_hf=False,
        allow_live_publish_linkedin=False,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path / "social_out",
        db_path=tmp_path / "social_out" / "social.db",
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_SOCIAL_MEDIA_ENGINE_LIVE_VERIFIED"
    assert rep["content_and_creatives"]["posts_staged_count"] == 6
    assert rep["content_and_creatives"]["all_low_ai_risk"] is True
    assert rep["ledger_summary"]["profiles_linked"] == 4
    assert rep["ledger_summary"]["spam_blocked"] >= 1
    assert rep["ledger_summary"]["pipeline_energy_target_gbp"] >= 400000.0
    assert rep["ledger_summary"]["audit_chain_ok"] is True
    assert rep["ad_spend_authorized"] == 0
    assert rep["fake_engagement_actions"] == 0
    assert rep["secrets_exposed"] is False
    assert Path(rep["command_center_ui"]["html_path"]).is_file()

    # Verify dry-run publisher & OWNER_CONTROL safety floor
    dry_hf = publish_social_content(
        platform="huggingface",
        allow_live_publish=False,
        db_path=tmp_path / "social_out" / "social.db",
    )
    assert dry_hf["ok"] is True
    assert dry_hf["published_live"] is False


def test_social_toolbox_registration_zero_orphans_and_cli_8sm() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = tb.execute("agent_ecosystem_full_arsenal_coverage", {})["result"]
    assert cov["total_tools_in_arsenal"] >= 320
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["unassigned_tools_count"] == 0

    for name in (
        "social_media_engine_run_full",
        "social_media_sync_profiles_and_monitor",
        "social_media_publish_content",
        "social_media_pipeline_energy_status",
    ):
        assert tb.inspect(name)["ok"] is True

    prompt = (
        "Now the Aureon os must build their social media autonomous engine "
        "linking my LinkedIn profiles and Hugging Face for autopilot posting content"
    )
    assert _SOCIAL_MEDIA_ENGINE_RE.search(prompt)
    assert not should_start_build_interview(prompt)
