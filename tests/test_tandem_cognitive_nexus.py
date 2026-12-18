"""Offline hermetic tests for the Unified Tandem Cognitive Nexus & cognitive seams."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from aureon.core.aureon_tandem_cognitive_nexus import (
    DEFAULT_STATE_REL,
    SUBFIELD_SOURCE,
    run_metatron_queen_auris_dialogue,
    run_tandem_cognitive_cycle,
)
from aureon.core.aureon_thought_bus import Thought, ThoughtBus
from aureon.core.hnc_field import blend_field, read_subfields
from aureon.core.metacognition_monitor import MetacognitionMonitor
from aureon.intelligence.dr_auris_throne import CosmicState, DrAurisThrone
from aureon.queen.queen_cortex import classify_topic
from aureon.saas.cognitive import field_producers


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _seed_tmp_state(root: Path) -> None:
    state = root / "state"
    _write_json(
        state / "aureon_research_solar_telemetry.json",
        {"truth_status": "live", "live_feeds_count": 7, "total_feeds_count": 7, "ionospheric_coherence": 0.84},
    )
    _write_json(
        state / "aureon_outer_solar_system_observatory.json",
        {
            "truth_status": "real_derived",
            "bodies_tracked": 15,
            "bodies_total": 15,
            "heliospheric_organism_coherence": 0.88,
            "barycenter_dynamics": {"sun_ssb_offset_solar_radii": 1.0708},
            "bodies": {"Voyager_1": {"r_helio_au": 172.68}},
            "dsn_telemetry": {"active_links_count": 10},
        },
    )
    _write_json(
        state / "aureon_solar_system_harmonic_synthesis.json",
        {
            "truth_status": "real_derived",
            "planetary_harmonic_organism_coherence": 0.83,
            "pefc_layer2_coherence_dynamics": {"psi_t": 0.81},
            "pefc_layer3_astronomical_forcing": {
                "catalog_objects_scored": 41,
                "dark_comets_on_sentry_count": 6,
                "top_harmonic_candidates": [{"full_name": "3I/ATLAS"}],
            },
        },
    )
    _write_json(
        state / "lyra_resonance_snapshot.json",
        {"truth_status": "real_derived", "unified_score": 0.79, "grade": "CLEAR_RESONANCE", "emotional_frequency": 528.0, "action": "HOLD"},
    )
    _write_json(
        state / "seer_vision_snapshot.json",
        {"truth_status": "real_derived", "unified_score": 0.82, "grade": "CLEAR_SIGHT", "action": "HOLD", "tactical_mode": "OBSERVE"},
    )
    _write_json(
        state / "quadrumvirate_consensus_snapshot.json",
        {"truth_status": "real_derived", "alignment_score": 0.85, "passed": True, "consensus_action": "HOLD"},
    )
    _write_json(
        state / "aureon_legacy_payloads_tandem.json",
        {"truth_status": "real_derived", "tandem_coherence": 0.77, "active_payload_count": 8, "total_payload_count": 8},
    )
    _write_json(
        state / "aureon_temporal_now_goal_eta.json",
        {"truth_status": "real_derived", "temporal_now_coherence": 0.80},
    )
    _write_json(
        state / "aureon_emotional_cognitive_state.json",
        {
            "truth_status": "real_derived",
            "emotional_coherence": 0.78,
            "dominant_emotion": "Wonder",
            "blended_emotional_frequency_hz": 528.0,
            "canonical_hnc_available": True,
        },
    )
    _write_json(
        state / "aureon_big_wheel_goal_nexus.json",
        {"truth_status": "real_derived", "wheel_goal_coherence": 0.76},
    )


def _isolate_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path / "traces"))
    monkeypatch.setenv("AUREON_HNC_TRACE_PATH", str(tmp_path / "absent_hnc_trace.jsonl"))
    monkeypatch.setenv("AUREON_METACOG_LAMBDA_PATH", str(tmp_path / "state" / "metacog_lambda.json"))
    monkeypatch.setenv("AUREON_AFFECT_LAMBDA_PATH", str(tmp_path / "state" / "affect_lambda.json"))
    monkeypatch.setenv("AUREON_INNER_WORK_LAMBDA_PATH", str(tmp_path / "state" / "inner_work_lambda.json"))
    monkeypatch.setenv("AUREON_PURSUIT_LAMBDA_PATH", str(tmp_path / "state" / "pursuit_lambda.json"))
    monkeypatch.setenv("AUREON_TANDEM_COGNITIVE_PATH", str(tmp_path / DEFAULT_STATE_REL))
    monkeypatch.setenv("AUREON_DISABLE_REAL_ORDERS", "1")
    monkeypatch.setenv("AUREON_READONLY_COGNITION", "1")


def test_tandem_cycle_fails_closed_no_data_when_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _isolate_env(tmp_path, monkeypatch)
    bus = ThoughtBus(persist_path=None)

    report = run_tandem_cognitive_cycle(
        root=tmp_path,
        bus=bus,
        refresh_live_hnc=False,
        refresh_solar_feeds=False,
        refresh_world_pillars=False,
        step_auris_throne=False,
        step_consciousness=False,
        force_wave_swarm=False,
        persist=False,
    )

    assert report["available"] is False
    assert report["truth_status"] == "no_data"
    assert report["generated_values"] is False
    assert report["orders_placed"] == 0
    assert report["active_organs_count"] == 0
    assert SUBFIELD_SOURCE not in read_subfields(bus)


def test_full_four_tier_tandem_lockstep_cycle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    from tests.hnc_live_envelope import live_field_envelope

    _isolate_env(tmp_path, monkeypatch)
    _seed_tmp_state(tmp_path)

    bus = ThoughtBus(persist_path=None)
    bus.publish(
        Thought(
            source="hnc_live_daemon",
            topic="symbolic.life.pulse",
            payload=live_field_envelope(
                0.76,
                0.86,
                0.71,
                provider_receipt="test.provider:tandem-nexus",
            ),
        )
    )

    report = run_tandem_cognitive_cycle(
        root=tmp_path,
        bus=bus,
        refresh_live_hnc=False,
        refresh_solar_feeds=False,
        refresh_world_pillars=False,
        step_auris_throne=False,
        step_consciousness=False,
        force_wave_swarm=False,
        persist=True,
    )

    # Metatron's Cube dialogue must run silently (no stdout spam)
    captured = capsys.readouterr()
    assert "DR. AURIS THRONE INPUT PROCESSING" not in captured.out

    assert report["available"] is True
    assert report["truth_status"] == "live"
    assert report["generated_values"] is False
    assert report["orders_placed"] == 0
    assert report["active_tiers_count"] == 4
    assert report["active_organs_count"] >= 14
    assert 0.0 < float(report["kuramoto_r"]) <= 1.0
    assert 0.0 < float(report["tandem_coherence"]) <= 1.0

    tiers = report["tiers"]
    # Tier 3 Queen neural stack verification
    t3 = tiers["queen_neural_stack"]
    assert t3["mycelium_mind"]["available"] is True
    assert t3["mycelium_mind"]["spores_created"] > 0
    assert t3["queen_cortex"]["available"] is True
    assert set(t3["queen_cortex"]["bands"].keys()) == {"delta", "theta", "alpha", "beta", "gamma"}
    assert t3["metatron_dialogue"]["available"] is True
    assert t3["metatron_dialogue"]["rounds_completed"] == 3
    assert t3["metatron_dialogue"]["geometric_truth_crystallized"] is True
    assert t3["queen_source_law"]["available"] is True
    assert t3["queen_source_law"]["action"] == "HOLD"
    assert t3["queen_source_law"]["platform_hold_enforced"] is True
    assert len(t3["queen_source_law"]["node_readings"]) == 9
    assert t3["queen_metacognition"]["available"] is True
    assert t3["queen_metacognition"]["reflection_window_len"] >= 3
    assert t3["queen_sentient_loop"]["available"] is True
    assert t3["hnc_human_loop"]["status"] == "event_driven_idle"

    # Tier 4 inward soul & 7-pane prism verification
    t4 = tiers["inward_soul_prism"]
    assert t4["metacognition_monitor"]["available"] is True
    assert t4["affect_monitor"]["available"] is True
    assert t4["inner_work"]["available"] is True
    assert t4["pursuit"]["available"] is True
    assert t4["soul_deliberation"]["available"] is True
    assert t4["soul_deliberation"]["executed"] is None
    assert "celtic_wisdom" in t4["soul_deliberation"]["voices_summary"]
    assert t4["cognition_pipeline"]["available"] is True

    # Subfields fused in whole-body blend
    subs = read_subfields(bus)
    for expected_src in (
        "outer_solar_system_observatory",
        "solar_harmonic_research",
        "harmonic_observer",
        "queen_mycelium_mind",
        "queen_cortex",
        "queen_source_law",
        "queen_metacognition",
        "queen_sentient_loop",
        "metacognition_monitor",
        "affect_monitor",
        "inner_work",
        "pursuit",
        SUBFIELD_SOURCE,
    ):
        assert expected_src in subs, f"missing subfield {expected_src}"

    blended = blend_field(bus)
    assert blended.available is True
    assert blended.contributors >= 13

    # Persisted tandem JSON + Signal #20 in MetacognitionMonitor
    state_file = tmp_path / DEFAULT_STATE_REL
    assert state_file.is_file()
    mon = MetacognitionMonitor(state_path=tmp_path / "state" / "metacog_verify_lambda.json")
    sa = mon.assess()
    assert "tandem_cognitive_nexus" in sa.signals
    assert sa.signals["tandem_cognitive_nexus"]["truth_status"] in {"live", "real_derived"}


def test_dr_auris_throne_publishes_subfield_only_when_live(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _isolate_env(tmp_path, monkeypatch)
    bus = ThoughtBus(persist_path=None)

    throne = object.__new__(DrAurisThrone)
    throne._thought_bus = bus  # noqa: SLF001
    throne._cycle_count = 1  # noqa: SLF001

    # 1. no_data state must NOT publish a subfield
    no_data_state = CosmicState(data_status="no_data", receipt_id="auris:no_data:test")
    throne._publish_state(no_data_state)  # noqa: SLF001
    assert "dr_auris_throne" not in read_subfields(bus)

    # 2. live receipted state MUST publish dr_auris_throne subfield
    live_state = CosmicState(
        data_status="live",
        truth_status="real_derived",
        receipt_id="auris:cosmic_state:abc123",
        coherence_gamma=0.87,
        consciousness_psi=0.73,
        consciousness_level="CONNECTED",
        gate_open=True,
    )
    live_state._symbolic_life_score = 0.79  # noqa: SLF001
    throne._publish_state(live_state)  # noqa: SLF001

    subs = read_subfields(bus)
    assert "dr_auris_throne" in subs
    assert subs["dr_auris_throne"]["symbolic_life_score"] == pytest.approx(0.79)
    assert subs["dr_auris_throne"]["coherence_gamma"] == pytest.approx(0.87)


def test_consciousness_module_readonly_guard_skips_live_traders(monkeypatch: pytest.MonkeyPatch) -> None:
    from aureon.core.aureon_consciousness_module import ConsciousnessModule

    monkeypatch.setenv("AUREON_DISABLE_REAL_ORDERS", "1")
    monkeypatch.setenv("AUREON_READONLY_COGNITION", "1")

    bus = ThoughtBus(persist_path=None)
    cm = ConsciousnessModule(bus=bus)
    assert cm._unified_trader is None  # noqa: SLF001
    assert cm._penny_hunter is None  # noqa: SLF001
    assert cm._capital_trader is None  # noqa: SLF001
    assert cm._runtime is None  # noqa: SLF001


def test_cortex_routing_metatron_no_data_and_producer_registry() -> None:
    assert classify_topic("solar.observatory.heliosphere") == "alpha"
    assert classify_topic("solar.harmonic.pefc") == "theta"
    assert classify_topic("metatron.cube.dialogue") == "theta"
    assert classify_topic("cognition.phase.boot") == "beta"
    assert classify_topic("organism.field.consensus") == "delta"

    empty_dial = run_metatron_queen_auris_dialogue(
        bus=None,
        solar_obs={},
        solar_harm={},
        auris_state={},
        seer_snap={},
        lyra_snap={},
        quad_snap={},
        cortex_state={},
    )
    assert empty_dial["available"] is False
    assert empty_dial["truth_status"] == "no_data"

    pm = field_producers({})
    sources = {p["source"] for p in pm["producers"]}
    assert {
        "dr_auris_throne",
        "outer_solar_system_observatory",
        "solar_harmonic_research",
        "hnc_wave_swarm",
        "tandem_cognitive_nexus",
    } <= sources
    assert pm["intended_count"] == len(pm["producers"]) >= 18


def test_logic_train_audit_wires_tandem_nexus_and_emotional_architecture(tmp_path: Path) -> None:
    from aureon.cognition.logic_train_audit import compute_logic_train

    repo_root = Path(__file__).resolve().parents[1]
    targets = (
        "aureon/core/aureon_tandem_cognitive_nexus.py",
        "aureon/intelligence/emotional_cognitive_architecture.py",
        "aureon/intelligence/dr_auris_throne.py",
    )
    for rel in targets:
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((repo_root / rel).read_text(encoding="utf-8"), encoding="utf-8")

    report = compute_logic_train(repo_root=tmp_path)
    by_mod = {s["module"]: s for s in report.sites}

    nexus = by_mod["aureon/core/aureon_tandem_cognitive_nexus.py"]
    assert nexus["wired"] is True
    assert nexus["via"] == "publish_subfield"

    emo = by_mod["aureon/intelligence/emotional_cognitive_architecture.py"]
    assert emo["wired"] is True

    auris = by_mod["aureon/intelligence/dr_auris_throne.py"]
    assert auris["wired"] is True
    assert auris["via"] == "publish_subfield"
