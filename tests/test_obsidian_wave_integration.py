"""Integration tests: root shims <-> canonical aureon.wave, harmonic field bridge, thought bus telemetry."""

import math
import time

import numpy as np
import pytest

import obsidian_wave
from aureon.wave import WaveLiveRun
from aureon.wave.converter import convert_obsidian_substrate
from aureon.wave.substrate_bridge import (
    bridge_state,
    build_harmonic_reality_field,
    emit_bridge_telemetry,
)

OBSIDIAN_FIXTURE = {
    "sample_id": "obs_fixture_01",
    "source_kind": "test-fixture",
    "sio2_wt_pct": 73.5,
    "fe3o4_vol_frac": 0.045,
    "epsilon_r": 6.0,
    "tan_delta": 0.015,
    "density_kg_m3": 2400.0,
    "velocity_m_s": 5800.0,
    "plate_thickness_m": 0.012,
    "roughness_std_m": 0.0008,
}


def test_shim_parity():
    """The original import surface (obsidian_wave.*) resolves to canonical modules."""
    from aureon.wave import run_full_gate_audit as canonical_gate

    assert obsidian_wave.run_full_gate_audit is canonical_gate
    bad_a = obsidian_wave.convert_obsidian_substrate({"sample_id": "parity", "source_kind": "unknown"})
    bad_b = convert_obsidian_substrate({"sample_id": "parity", "source_kind": "unknown"})
    assert bad_a.rejection_reason == bad_b.rejection_reason == "invalid_or_missing_provenance"
    assert bad_a.provenance.digest_sha256 == bad_b.provenance.digest_sha256
    assert bad_a.harmonic_packet is None and bad_b.physical_packet is None


def test_bridge_reflects_packet_modes_exactly():
    conv = convert_obsidian_substrate(OBSIDIAN_FIXTURE)
    packet = conv.harmonic_packet
    assert packet is not None
    field = build_harmonic_reality_field(packet)

    substrate = field.substrate
    assert [m.frequency for m in substrate.modes] == list(packet.mode_frequencies_hz)
    total = sum(float(w) for w in packet.mode_weights)
    expected = [float(w) / total for w in packet.mode_weights]
    assert np.allclose([m.weight for m in substrate.modes], expected, atol=1e-12)

    # The Nyquist auto-correction must stay above 2x the highest packet mode.
    assert field.sample_rate > 2.0 * max(packet.mode_frequencies_hz)

    for _ in range(101):  # house metrics refresh every 100 steps
        field.step()
    state = field.get_state()
    for key in ("coherence", "boundedness", "echo_strength"):
        assert key in state
        assert math.isfinite(float(state[key]))


def test_bridge_rejects_unknown_overrides():
    packet = convert_obsidian_substrate(OBSIDIAN_FIXTURE).harmonic_packet
    with pytest.raises(TypeError):
        build_harmonic_reality_field(packet, frobnicator=1.0)
    # Valid overrides construct cleanly (the field logs g=1.25; it keeps no public attr).
    field = build_harmonic_reality_field(packet, g=1.25)
    assert [m.frequency for m in field.substrate.modes] == list(packet.mode_frequencies_hz)


def test_bridge_state_holds_unmapped_parameters():
    packet = convert_obsidian_substrate(OBSIDIAN_FIXTURE).harmonic_packet
    state = bridge_state(packet)
    for key in ("damping_ratio", "saturating_nonlinearity_gain", "memory_delay_steps", "dipole_coupling_matrix"):
        assert key in state["held"]
        assert state["claims"][key] == "hold"
    assert state["claims"]["mode_wiring"] == "measured"
    assert len(state["packet_sha256"]) == 64
    assert state == bridge_state(packet)  # deterministic digest + wiring report


def test_bridge_telemetry_reaches_thought_bus():
    """get_recent() returns plain thought dicts; the bus singleton journal is pinned per-test by conftest."""
    from aureon.core.aureon_thought_bus import get_thought_bus

    packet = convert_obsidian_substrate(OBSIDIAN_FIXTURE).harmonic_packet
    emitted = emit_bridge_telemetry(packet)
    assert emitted is not None
    assert getattr(emitted, "topic", "") == "obsidian_wave.bridge"
    recent = get_thought_bus().get_recent(50)
    topics = [
        item.get("topic", "") if isinstance(item, dict) else getattr(item, "topic", "")
        for item in recent
    ]
    assert "obsidian_wave.bridge" in topics


def test_live_run_loop_steps_and_reconfigures():
    run = WaveLiveRun(modality="rf", closed_loop=True, target_ch=2)
    run.start()
    snap = {"step": 0}
    try:
        deadline = time.time() + 10.0
        while time.time() < deadline:
            snap = run.snapshot()
            if snap["step"] > 0:
                break
            time.sleep(0.1)
        assert snap["step"] > 0
        assert snap["error"] is None
        assert len(snap["phases"]) == 8 and len(snap["intensities"]) == 4
        assert snap["plate"] is not None and len(snap["plate"]["masks"]) == 4
        assert len(snap["snr_history"]) == min(snap["step"], 240)
        cfg = run.reconfigure(modality="acoustic", closed_loop=False, target_ch=0)
        assert cfg["modality"] == "acoustic" and cfg["closed_loop"] is False and cfg["target_ch"] == 0
        snap2 = run.snapshot()
        assert snap2["config"]["modality"] == "acoustic"
    finally:
        run.stop()
