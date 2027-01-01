#!/usr/bin/env python3
"""Permanent regression tests for Aureon's Anti-Slop Commercial Content & AI Avatar Studio."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.anti_slop_content_studio import (
    AntiSlopQualityGate,
    create_anti_slop_content_campaign,
)
from aureon.intelligence.creative_arena_studio_app import create_creative_arena_server


def test_anti_slop_gate_rejects_generic_ai_slop_cliches() -> None:
    slop = (
        "In today's fast-paced digital landscape, let's delve into a game-changer solution "
        "to unlock the power of seamless synergy and elevate your journey through a rich tapestry."
    )
    audit = AntiSlopQualityGate.audit_copy(slop)
    assert audit["ok"] is True
    assert audit["passed"] is False
    assert audit["verdict"] == "REJECTED_AI_SLOP_COPY"
    assert len(audit["slop_cliches_detected"]) >= 5
    assert audit["copy_craft_score"] < 50.0


def test_anti_slop_avatar_dynamic_frames_campaign_16x9_and_9x16(tmp_path: Path) -> None:
    vault = tmp_path / "borg_content.jsonl"
    rep = create_anti_slop_content_campaign(
        brand_name="Aureon Zorza Technologies",
        offer_topic="Replace $48,000/yr cloud SaaS and voice API rent locally",
        persona_key="executive_director",
        aspects=("16:9", "9:16"),
        sales_framework="proof_first_b2b",
        allow_network=False,
        verify_voice_stt=True,
        assimilate_to_borg=True,
        out_dir=tmp_path / "content_out",
        vault_path=vault,
    )
    assert rep["ok"] is True
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["verdict"] == "ANTI_SLOP_MARKET_READY"
    assert rep["anti_slop_gate_passed"] is True
    assert rep["overall_anti_slop_score"] >= 88.0

    copy_pkg = rep["sales_copy_package"]
    assert copy_pkg["copy_anti_slop_audit"]["passed"] is True
    assert copy_pkg["copy_anti_slop_audit"]["slop_cliches_detected"] == []
    assert copy_pkg["copy_anti_slop_audit"]["concrete_proof_points"] >= 3
    assert len(copy_pkg["ab_hook_variants"]) == 3

    vm = rep["voice_studio_master"]
    assert vm["ok"] is True
    assert vm["mastering"]["broadcast_master_pass"] is True
    assert vm["mastering"]["clipped_samples"] == 0
    assert vm["intelligibility_qa"]["ok"] is True
    assert vm["intelligibility_qa"]["transcribed_words"] >= 10

    exports = rep["multi_aspect_exports"]
    assert len(exports) == 2
    by_asp = {e["aspect"]: e for e in exports}
    assert by_asp["16:9"]["width"] == 1280 and by_asp["16:9"]["height"] == 720
    assert by_asp["9:16"]["width"] == 720 and by_asp["9:16"]["height"] == 1280
    for asp, ex in by_asp.items():
        assert ex["ok"] is True, asp
        assert ex["audio_muxed"] is True, asp
        assert Path(ex["video_mp4"]).is_file(), asp
        assert Path(ex["preview_png"]).is_file(), asp
        au = ex["anti_slop_audit"]
        assert au["passed"] is True, f"{asp}: {au}"
        assert au["optical_and_motion"]["dynamic_motion_confirmed"] is True, asp
        assert au["optical_and_motion"]["max_wcag_contrast_ratio"] >= 4.5, asp
        assert au["optical_and_motion"]["ocr_legible_chars"] >= 24, asp

    assert rep["borg_content_assimilation"]["ok"] is True
    assert rep["borg_content_assimilation"]["mycelia_folded"] is True
    recalled = BorgReplicatorEngine.recall_content_campaigns("Aureon", vault_path=vault)
    assert recalled["ok"] is True and recalled["total_in_vault"] == 1


def test_toolbox_and_studio_tab9_routes(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AUREON_BORG_CONTENT_STUDIO_PATH", str(tmp_path / "tab9_content.jsonl"))
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    names = set(tb._entries.keys())
    for tool in ("content_studio_create_campaign", "anti_slop_quality_audit", "borg_recall_content_campaigns"):
        assert tool in names

    srv = create_creative_arena_server("127.0.0.1", 0, output_dir=tmp_path / "studio_out")
    port = int(srv.server_address[1])
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        base = f"http://127.0.0.1:{port}"
        with urllib.request.urlopen(f"{base}/", timeout=5.0) as r:
            html = r.read().decode("utf-8")
        assert "tab-content" in html
        assert "Content &amp; Avatar Studio" in html

        req = urllib.request.Request(
            f"{base}/api/content/audit-copy",
            data=json.dumps({"script_text": "Delve into our game-changer digital landscape."}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10.0) as r:
            au = json.loads(r.read().decode("utf-8"))
        assert au["passed"] is False and au["verdict"] == "REJECTED_AI_SLOP_COPY"
    finally:
        srv.shutdown()
        srv.server_close()
