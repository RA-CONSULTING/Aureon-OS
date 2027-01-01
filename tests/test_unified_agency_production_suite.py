#!/usr/bin/env python3
"""Permanent regression tests for Aureon's 8-Stage Unified Agency Production Suite
(SEO Engine, Multi-Act 3-Voice Script Writer, 8-Scene Frontier Animation Designer, SRT/VTT & Thumbnail)."""

from __future__ import annotations

import threading
import urllib.request
from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.capital_compass_and_voice_studio import run_follow_the_money_capital_compass
from aureon.intelligence.creative_arena_studio_app import create_creative_arena_server
from aureon.intelligence.frontier_brand_cinema_studio import _select_brand_dna
from aureon.intelligence.unified_agency_production_suite import (
    AureonCommercialScriptWriter,
    AureonFrontierAnimationDesigner,
    AureonSEOAndDistributionEngine,
    run_unified_agency_production_suite,
)


def test_seo_script_writer_and_animation_designer_8_act_pack(tmp_path: Path) -> None:
    compass = run_follow_the_money_capital_compass("Aureon Zorza", allow_network=False, assimilate_to_borg=False)
    scr = AureonCommercialScriptWriter.write_screenplay(
        brand_name="Aureon Zorza Technologies",
        brief="Full sovereign Business OS & Studio",
        compass=compass,
        competitors=("Salesforce", "Adobe CC", "ElevenLabs"),
        format_preset="flagship_8_act",
    )
    assert scr["ok"] is True
    assert scr["acts_count"] == 8
    assert len(scr["cast_roles"]) == 3
    assert scr["copy_anti_slop_audit"]["passed"] is True
    assert scr["copy_anti_slop_audit"]["slop_cliches_detected"] == []

    _tk, dna = _select_brand_dna("Aureon Zorza Technologies", "Full sovereign Business OS & Studio")
    bp = AureonFrontierAnimationDesigner.design_motion_blueprint(scr["acts"], dna)
    assert bp["distinct_scene_engines"] == 8
    assert bp["total_acts"] == 8

    seo = AureonSEOAndDistributionEngine.build_seo_package(
        brand_name="Aureon Zorza Technologies",
        brief="Full sovereign Business OS & Studio",
        dream_nouns=("sovereign", "business", "studio"),
        compass=compass,
        competitors=("Salesforce", "Adobe CC", "ElevenLabs"),
        acts=scr["acts"],
    )
    assert seo["ok"] is True
    assert len(seo["youtube_chapters"]) == 8
    assert len(seo["keywords"]["primary"]) >= 4
    assert len(seo["schema_org_json_ld"]["@graph"]) == 3

    thumb = AureonSEOAndDistributionEngine.render_high_ctr_thumbnail(
        brand_name="Aureon Zorza Technologies",
        headline_top="Replace Cloud SaaS Locally",
        headline_big="$236K/YR SAVED",
        proof_badge="16 APPS · 12 CLONES · £0/MO",
        brand_dna=dna,
        out_png=tmp_path / "thumb.png",
    )
    assert thumb["ok"] is True
    assert Path(thumb["thumbnail_png"]).is_file()
    assert float(thumb["wcag_max_contrast"] or 0) >= 4.5


def test_unified_agency_full_8_stage_production_end_to_end(tmp_path: Path) -> None:
    vault = tmp_path / "borg_agency.jsonl"
    rep = run_unified_agency_production_suite(
        brand_name="Aureon Zorza Technologies",
        campaign_brief="Full sovereign Fortune-500 AI Business OS & broadcast voice cinema studio",
        format_preset="flagship_8_act",
        brand_theme="auto",
        aspects=("16:9",),
        fps=6,
        allow_network=False,
        verify_voice_stt=False,
        assimilate_to_borg=True,
        out_dir=tmp_path / "agency_out",
        vault_path=vault,
    )
    assert rep["ok"] is True
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["verdict"] == "UNIFIED_AGENCY_MASTER_READY"
    assert rep["agency_master_ready"] is True
    assert rep["overall_anti_slop_score"] >= 90.0

    # All 8 collaborative stages completed
    assert len(rep["staged_pipeline_log"]) == 8
    assert all(s["ok"] is True for s in rep["staged_pipeline_log"])

    # 3 distinct neural voices + full-length (>= 55s) broadcast mastered audio + SRT/VTT captions
    ap = rep["audio_post_production"]
    assert ap["distinct_voices_count"] == 3
    assert ap["mastering"]["duration_sec"] >= 55.0
    assert ap["mastering"]["broadcast_master_pass"] is True
    assert ap["mastering"]["clipped_samples"] == 0
    subs = rep["seo_and_distribution"]["subtitles"]
    assert Path(subs["srt_path"]).is_file()
    assert Path(subs["vtt_path"]).is_file()
    assert subs["cue_count"] == 8

    # All 8 distinct Act keyframes + verified MP4
    ex = rep["multi_aspect_exports"][0]
    assert ex["ok"] is True and ex["audio_muxed"] is True
    assert Path(ex["video_mp4"]).is_file()
    assert len(ex["act_keyframes"]) == 8
    assert ex["anti_slop_audit"]["passed"] is True
    assert ex["anti_slop_audit"]["optical_and_motion"]["dynamic_motion_confirmed"] is True

    # Borg + 64-bit Mycelia assimilation
    assert rep["borg_agency_assimilation"]["ok"] is True
    assert rep["borg_agency_assimilation"]["mycelia_folded"] is True
    rec = BorgReplicatorEngine.recall_agency_productions("Aureon", vault_path=vault)
    assert rec["ok"] is True and rec["total_in_vault"] == 1


def test_toolbox_and_studio_tab9_unified_agency_wired(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in ("unified_agency_studio_produce", "seo_distribution_pack_build", "commercial_script_and_animation_design"):
        assert name in tb._entries

    srv = create_creative_arena_server("127.0.0.1", 0, output_dir=tmp_path / "studio_out")
    port = int(srv.server_address[1])
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5.0) as r:
            html = r.read().decode("utf-8")
        assert "btn-build-agency" in html
        assert "cnt-thumb-img" in html
        assert "cnt-seo-out" in html
    finally:
        srv.shutdown()
        srv.server_close()
