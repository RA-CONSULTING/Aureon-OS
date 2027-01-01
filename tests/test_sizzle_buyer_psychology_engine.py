#!/usr/bin/env python3
"""Permanent regression tests for Aureon's Human Buyer Psychology & 'Sell the Sizzle' Self-Advancement Engine."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.capital_compass_and_voice_studio import run_follow_the_money_capital_compass
from aureon.intelligence.sizzle_buyer_psychology_engine import (
    DeepNeuralSizzleAdvancer,
    SizzlePersuasionGate,
)


def test_sizzle_gate_rejects_robotic_sausage_spec_sheet() -> None:
    robotic = (
        "Our observation-only system uses Ed25519 peer-to-peer sockets, SQLite, 28 compilers, "
        "24 kHz audio at minus 14 LUFS with sidechain ducking, RapidOCR, OpenCV, and SHA-256 JSON-LD."
    )
    au = SizzlePersuasionGate.audit_human_sizzle(robotic)
    assert au["ok"] is True
    assert au["passed"] is False
    assert au["verdict"] == "TOO_ROBOTIC_SELLING_SAUSAGE"
    assert len(au["robotic_jargon_hits"]) >= 8
    assert au["human_sizzle_score"] < 30.0
    assert len(au["critique_notes"]) >= 3


def test_deep_neural_sizzle_self_advancement_and_borg_assimilation(tmp_path: Path) -> None:
    vault = tmp_path / "borg_sizzle.jsonl"
    compass = run_follow_the_money_capital_compass("Aureon Zorza", allow_network=False, assimilate_to_borg=False)
    rep = DeepNeuralSizzleAdvancer.craft_and_self_advance_sizzle_screenplay(
        brand_name="Aureon Zorza Technologies",
        brief="Help business owners stop renting 10 cloud subscriptions and own their whole powerhouse locally",
        compass=compass,
        competitors=("Salesforce", "Adobe", "ElevenLabs"),
        format_preset="flagship_8_act",
        allow_neural_llm=False,
        assimilate_advancement=True,
        vault_path=vault,
    )
    assert rep["ok"] is True
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["verdict"] == "HUMAN_SIZZLE_MASTER_READY"
    assert rep["sizzle_gate_passed"] is True
    assert rep["acts_count"] == 8
    assert len(rep["cast_roles"]) == 3

    delta = rep["self_advancement_delta"]
    assert delta["baseline_sausage_score"] < 30.0
    assert delta["advanced_sizzle_score"] >= 95.0
    assert delta["score_gain"] >= 65.0
    assert delta["jargon_eliminated_count"] >= 8
    assert delta["remaining_jargon"] == []

    bp = rep["buyer_psychology_profile"]
    assert "godel_prime_64bit_mycelia" in bp["organs_consulted"]
    assert "hnc_heart_resonance_governance" in bp["organs_consulted"]
    assert len(bp["sausage_to_sizzle_translations"]) >= 5

    assert rep["borg_sizzle_assimilation"]["ok"] is True
    assert rep["borg_sizzle_assimilation"]["mycelia_folded"] is True
    rec = BorgReplicatorEngine.recall_sizzle_playbooks("Aureon", vault_path=vault)
    assert rec["ok"] is True and rec["total_in_vault"] == 1


def test_unified_toolbox_exposes_sizzle_tools() -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    assert "sizzle_buyer_psychology_engine" in tb._entries
    assert "audit_human_sizzle_vs_sausage" in tb._entries
    r = tb.execute("audit_human_sizzle_vs_sausage", {"spoken_text": "Our Ed25519 SQLite compilers run at -14 LUFS."})
    assert r["ok"] is True
    assert r["result"]["passed"] is False
