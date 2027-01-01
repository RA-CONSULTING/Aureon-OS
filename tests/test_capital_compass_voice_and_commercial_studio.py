#!/usr/bin/env python3
"""Permanent regression tests for Follow-the-Money Capital Compass, Authentic Voice Mastering Studio,
and Unified 12-Clone Commercial Ecosystem (Build -> Produce -> Market -> Pitch -> Sell)."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.capital_compass_and_voice_studio import (
    AureonVoiceAndProductionStudio,
    run_follow_the_money_capital_compass,
    run_unified_commercial_ecosystem,
)
from aureon.intelligence.creative_arena_studio_app import create_creative_arena_server


def test_follow_the_money_capital_compass_is_strictly_observation_only_and_assimilates(tmp_path: Path) -> None:
    vault = tmp_path / "borg_capital_compass.jsonl"
    rep = run_follow_the_money_capital_compass(
        "Aureon Zorza Sovereign AI & Authentic Voice Studio",
        allow_network=False,
        assimilate_to_borg=True,
        compass_vault_path=vault,
    )
    assert rep["ok"] is True
    assert rep["mode"] == "DATA_COMPASS_ONLY"
    assert rep["orders"] == 0
    assert rep["trading_disabled"] is True
    assert rep["observation_only"] is True
    assert rep["borrowed_model_fallback"] is False
    assert len(rep["sector_capital_map"]) == 8
    assert rep["total_annual_incumbent_leak_usd"] > 100000
    assert rep["sector_capital_map"][0]["priority_rank"] == 1
    assert rep["borg_compass_assimilation"]["ok"] is True
    assert rep["borg_compass_assimilation"]["mycelia_folded"] is True

    recalled = BorgReplicatorEngine.recall_capital_compass("Voice", vault_path=vault)
    assert recalled["ok"] is True
    assert recalled["total_in_vault"] == 1


def test_authentic_voice_and_broadcast_acoustic_mastering_studio(tmp_path: Path) -> None:
    caps = AureonVoiceAndProductionStudio.capabilities()
    assert caps["ok"] is True
    assert caps["kokoro_studio_ready"] is True
    assert caps["kokoro_voice_count"] >= 50
    assert caps["piper_regional_ready"] is True
    assert caps["ffmpeg_mastering_mux_ready"] is True

    # 1. Kokoro-82M 24 kHz broadcast mastering with Faster-Whisper intelligibility check
    tr_k = AureonVoiceAndProductionStudio.produce_studio_voice_track(
        "Aureon Zorza authentic broadcast studio online. Zero cloud rent.",
        tmp_path,
        track_name="test_kokoro_master",
        profile="executive_pitch",
        verify_intelligibility=True,
    )
    assert tr_k["ok"] is True
    assert tr_k["engine"] == "kokoro-82m"
    assert tr_k["neural"] is True
    assert tr_k["mastering"]["broadcast_master_pass"] is True
    assert tr_k["mastering"]["clipped_samples"] == 0
    assert tr_k["mastering"]["true_peak_dbfs"] <= -0.9
    assert Path(tr_k["artifacts"]["master_wav"]).is_file()
    assert Path(tr_k["artifacts"]["master_mp3"]).is_file()
    assert tr_k["intelligibility_qa"]["ok"] is True
    assert tr_k["intelligibility_qa"]["transcribed_words"] >= 5

    # 2. Authentic Regional Irish voice via local Piper VITS
    tr_p = AureonVoiceAndProductionStudio.produce_studio_voice_track(
        "Built in Belfast to win the internet.",
        tmp_path,
        track_name="test_piper_irish",
        profile="regional_irish_studio",
        verify_intelligibility=False,
    )
    assert tr_p["ok"] is True
    assert tr_p["mastering"]["broadcast_master_pass"] is True
    assert tr_p["mastering"]["clipped_samples"] == 0


def test_unified_12_clone_commercial_ecosystem_end_to_end(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AUREON_BORG_CAPITAL_COMPASS_PATH", str(tmp_path / "compass.jsonl"))
    monkeypatch.setenv("AUREON_BORG_SPORE_LEAGUE_PATH", str(tmp_path / "league.jsonl"))
    eco_vault = tmp_path / "ecosystem.jsonl"

    rep = run_unified_commercial_ecosystem(
        company_name="Aureon Zorza Technologies",
        offer_goal="Sovereign Fortune-500 OS & Voice Production Studio",
        num_clones=12,
        max_rounds=8,
        allow_network=False,
        produce_media=True,
        verify_voice_stt=False,
        assimilate_to_borg=True,
        out_dir=tmp_path / "commercial_out",
        ecosystem_vault_path=eco_vault,
    )
    assert rep["ok"] is True
    assert rep["orders"] == 0
    assert rep["trading_disabled"] is True
    assert rep["observation_only"] is True
    assert rep["spore_league_summary"]["clone_count"] == 12
    assert rep["spore_league_summary"]["verdict"] == "WIN_THE_INTERNET_DOMINANCE"
    assert rep["spore_league_summary"]["receipt_chains_valid"] == "12/12"

    prod = rep["production_studio"]
    assert prod["produced"] is True
    assert prod["executive_pitch_audio"]["mastering"]["broadcast_master_pass"] is True
    assert prod["narrated_commercial_video"]["ok"] is True
    assert prod["narrated_commercial_video"]["audio_muxed"] is True
    assert Path(prod["narrated_commercial_video"]["video_mp4"]).is_file()

    gtm = rep["commercial_go_to_market"]
    assert len(gtm["pitch_deck_slides"]) == 10
    assert len(gtm["gtm_campaigns"]) >= 3
    assert len(gtm["sales_objection_battlecards"]) >= 3
    assert Path(gtm["deck_markdown_path"]).is_file()

    assert rep["borg_ecosystem_assimilation"]["ok"] is True
    assert rep["borg_ecosystem_assimilation"]["mycelia_folded"] is True


def test_toolbox_and_studio_tab8_routes(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AUREON_BORG_CAPITAL_COMPASS_PATH", str(tmp_path / "tab8_compass.jsonl"))
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    names = set(tb._entries.keys())
    for tool in (
        "follow_the_money_compass",
        "voice_acoustic_studio_master",
        "unified_commercial_ecosystem_run",
        "borg_recall_capital_compass",
    ):
        assert tool in names

    srv = create_creative_arena_server("127.0.0.1", 0, output_dir=tmp_path / "studio_out")
    port = int(srv.server_address[1])
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        base = f"http://127.0.0.1:{port}"
        with urllib.request.urlopen(f"{base}/", timeout=5.0) as r:
            html = r.read().decode("utf-8")
        assert "tab-commercial" in html
        assert "Money, Voice" in html

        req = urllib.request.Request(
            f"{base}/api/compass/run",
            data=json.dumps({"business_focus": "Sovereign AI & Voice Studio", "allow_network": False}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15.0) as r:
            cp = json.loads(r.read().decode("utf-8"))
        assert cp["ok"] is True and cp["orders"] == 0 and cp["trading_disabled"] is True
    finally:
        srv.shutdown()
        srv.server_close()
