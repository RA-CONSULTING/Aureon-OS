"""
The Wave-Swarm Organ — the calibrated patch inside the organism's thought processes, pinned.

Pins: the self-check is measured through the QueenGate and stamped (real_derived,
substrate=simulated, recipe intact); a breath writes the trace, the sub-field and the
calibration thought; the MetacognitionMonitor reads it as signal ``wave_swarm``; the
Queen's metacognition and the field blend see the sub-field; recipe drift is named and
raises a recalibration concern; stale rows are no_data; opt-out and cadence hold;
status() only reads.
"""

from __future__ import annotations

import time

import pytest

import aureon.swarm.wave_computer as W
from aureon.swarm import wave_metacognition as WM


class _Bus:
    def __init__(self):
        self.thoughts = []

    def publish(self, t):
        self.thoughts.append(t)

    def recall(self, topic, limit=200):
        return [t for t in self.thoughts if t.topic == topic][-limit:]


@pytest.fixture
def organ(tmp_path, monkeypatch):
    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path))
    monkeypatch.setenv("AUREON_WAVE_SWARM_ROUNDS", "120")
    monkeypatch.setenv("AUREON_WAVE_SWARM_EVERY", "1")
    monkeypatch.setenv("AUREON_WAVE_STATE_DIR", str(tmp_path / "wave_state"))   # no device build state
    monkeypatch.setenv("AUREON_WAVE_REALDATA", "0")                            # no network in unit tests
    return WM.WaveSwarmOrgan(state_path=tmp_path / "wave_lambda.json")


def test_calibrated_patch_is_intact():
    fp = WM.recipe_fingerprint()
    assert fp["intact"], fp["drift"]
    assert fp["pool_sha256"] == WM.CALIBRATED_POOL_SHA256


def test_self_check_is_measured_and_stamped(organ):
    r = organ.check()
    assert r.available and r.truth_status == "real_derived" and r.substrate == "simulated"
    assert r.recipe_intact is True
    assert {(s["task"], s["N"]) for s in r.sentinels} == {("grover", 6), ("bv", 8)}
    assert r.gamma_min >= W.WAVE_GAMMA_CRIT
    assert 0.0 <= r.health <= 1.0
    assert all(s["refused_rounds"] == 0 for s in r.sentinels)


def test_breath_writes_trace_subfield_and_thought(organ, tmp_path):
    bus = _Bus()
    r = organ.breathe(bus=bus)
    assert r.available and r.coherence_gamma is not None
    topics = [t.topic for t in bus.thoughts]
    assert "symbolic.life.subfield" in topics and "hnc.wave_swarm.calibration" in topics
    sub = [t for t in bus.thoughts if t.topic == "symbolic.life.subfield"][0]
    assert sub.source == WM.SUBFIELD_SOURCE
    row = WM.read_latest_calibration()
    assert row is not None and row["recipe_version"] == WM.RECIPE_VERSION
    from aureon.core.hnc_field import read_subfields
    assert WM.SUBFIELD_SOURCE in read_subfields(bus=bus)


def test_metacognition_monitor_reads_wave_swarm(organ, tmp_path, monkeypatch):
    monkeypatch.setenv("AUREON_METACOG_LAMBDA_PATH", str(tmp_path / "metacog.json"))
    organ.breathe(bus=_Bus())
    from aureon.core.metacognition_monitor import MetacognitionMonitor

    sig = MetacognitionMonitor(state_path=tmp_path / "metacog.json").assess().signals["wave_swarm"]
    assert sig["truth_status"] == "real_derived" and sig["substrate"] == "simulated"
    assert sig["recipe_intact"] is True and 0.0 <= sig["value"] <= 1.0


def test_recipe_drift_is_named_and_raises_concern(organ, monkeypatch):
    monkeypatch.setattr(W, "HNC_CYCLES", 12000)
    bus = _Bus()
    r = organ.breathe(bus=bus)
    assert r.recipe_intact is False and r.state == "needs_recalibration"
    assert any("HNC_CYCLES" in c for c in r.concerns)
    rec = [t for t in bus.thoughts if t.topic == "hnc.wave_swarm.recalibrate"]
    assert rec and any("HNC_CYCLES" in c for c in rec[0].payload["concerns"])


def test_stale_row_is_no_data(organ, monkeypatch, tmp_path):
    from aureon.core.bus_trace import append_trace

    append_trace(WM.TRACE_NAME, {"available": True, "health": 0.9, "ts": time.time() - 2 * WM.STALE_AFTER_S})
    assert WM.read_latest_calibration() is None
    from aureon.core.metacognition_monitor import MetacognitionMonitor

    sig = MetacognitionMonitor(state_path=tmp_path / "m.json").assess().signals["wave_swarm"]
    assert sig["truth_status"] == "no_data"


def test_opt_out_and_cadence(organ, monkeypatch):
    monkeypatch.setenv("AUREON_WAVE_SWARM_BREATH", "0")
    assert organ.breathe(bus=_Bus()) is None
    monkeypatch.setenv("AUREON_WAVE_SWARM_BREATH", "1")
    monkeypatch.setenv("AUREON_WAVE_SWARM_EVERY", "3")
    org2 = WM.WaveSwarmOrgan(state_path=organ._engine._state_path)
    first = org2.breathe(bus=_Bus())
    assert org2.breathe(bus=_Bus()) is first and org2.breathe(bus=_Bus()) is first
    assert org2._checks == 1


def test_status_only_reads(organ):
    before = organ._checks
    s = organ.status()
    assert organ._checks == before
    assert s["truth_status"] in ("no_data", "real_derived")
