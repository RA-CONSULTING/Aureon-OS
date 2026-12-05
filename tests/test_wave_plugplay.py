"""Plug-and-play wave swarm: device profile, plan, AUREON-WAVE/1 rigs, ground-up build, self-written skill, real data."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from aureon.swarm import wave_bootstrap as WB
from aureon.swarm import wave_device as WD
from aureon.swarm import wave_realdata as WR
from aureon.swarm.wave_backends import (PROTOCOL, PhysicalNodeBackend, RecordedNodeBackend, RigEmulator,
                                        load_pool)


class FakeBus:
    def __init__(self):
        self.thoughts = []

    def publish(self, t):
        self.thoughts.append(t)


@pytest.fixture
def state(tmp_path, monkeypatch):
    monkeypatch.setenv("AUREON_WAVE_STATE_DIR", str(tmp_path / "wave_state"))
    monkeypatch.setenv("AUREON_WAVE_AUTOPROBE_SERIAL", "0")
    monkeypatch.setenv("AUREON_WAVE_REALDATA", "0")
    monkeypatch.delenv("AUREON_WAVE_NODES", raising=False)
    monkeypatch.delenv("AUREON_WAVE_BUILD_TARGET", raising=False)
    monkeypatch.delenv("AUREON_WAVE_BUILD_CYCLES", raising=False)
    return tmp_path / "wave_state"


def _best(kind="slice8"):
    from aureon.swarm.wave_computer import swarm_score

    nodes = load_pool()[kind]
    return max(nodes, key=lambda b: swarm_score(b.P, kind, WB.SCORE_K[kind]))


def _profile(**kw):
    base = WD.DeviceProfile(device_id="abcdef0123456789", hostname="h", os="Linux", os_release="x", machine="x86_64",
                            python="3", cpu_logical=8, cpu_usable=8, ram_total_gb=16.0, ram_available_gb=12.0,
                            disk_free_gb=50.0, load_1m=0.1, read_s=0.004)
    return replace(base, **kw)


# ── shipped physics = the official HNC-DWC package in aureon/wave/dwc/official ──
_OFFICIAL = Path(__file__).resolve().parents[1] / "aureon" / "wave" / "dwc" / "official" / "stages"


@pytest.mark.skipif(not _OFFICIAL.is_dir(), reason="official HNC-DWC package not vendored")
def test_shipped_physics_is_bit_identical_to_official_package():
    from aureon.swarm.wave_backends import HNCDWCSimBackend

    for kind, seed in (("slice8", 3001), ("slice4", 4001), ("bv2", 5001)):
        a, b = HNCDWCSimBackend(seed, kind), HNCDWCSimBackend(seed, kind, sim_root=_OFFICIAL)
        th = np.random.default_rng(seed).uniform(-np.pi, np.pi, a.n_params)
        assert np.array_equal(a._powers(th), b._powers(th))
    assert np.array_equal(a.emitter_only_start(np.random.default_rng(1)),
                          b.emitter_only_start(np.random.default_rng(1)))


# ── device profile & plan ──────────────────────────────────────────────────────
def test_profile_reads_this_device(state):
    p = WD.profile_device(state, benchmark=False)
    assert p.cpu_usable >= 1 and p.cpu_logical >= p.cpu_usable
    assert len(p.device_id) == 16 and p.os
    assert isinstance(p.serial_ports, list) and isinstance(p.sdrs, list)


def test_plan_scales_with_the_machine(monkeypatch):
    monkeypatch.delenv("AUREON_WAVE_BUILD", raising=False)
    monkeypatch.delenv("AUREON_WAVE_BUILD_WORKERS", raising=False)
    monkeypatch.delenv("AUREON_WAVE_BUILD_TARGET", raising=False)
    big = WD.plan_build(_profile())
    assert big.mode == "build" and big.workers == 7 and big.target == WD.DEFAULT_TARGET
    assert big.order == ["bv2", "slice8", "slice4"] and big.eta_hours > 0
    ram_capped = WD.plan_build(_profile(cpu_usable=16, ram_available_gb=2.3))
    assert ram_capped.workers == 3
    tiny = WD.plan_build(_profile(cpu_usable=1, ram_available_gb=1.0))
    assert tiny.mode == "replay_only" and tiny.workers == 0
    nophys = WD.plan_build(_profile(read_s=None))
    assert nophys.mode == "replay_only"
    monkeypatch.setenv("AUREON_WAVE_BUILD", "0")
    assert WD.plan_build(_profile()).mode == "replay_only"
    monkeypatch.delenv("AUREON_WAVE_BUILD")
    monkeypatch.setenv("AUREON_WAVE_BUILD_TARGET", "slice8:16,bogus:3")
    assert WD.plan_build(_profile()).target == {"slice8": 16}


def test_seeds_are_device_unique():
    a = WD.plan_build(_profile(device_id="aaaaaa0000000000"))
    b = WD.plan_build(_profile(device_id="bbbbbb0000000000"))
    assert a.seed_base != b.seed_base and a.plan_id != b.plan_id


# ── AUREON-WAVE/1 rigs ─────────────────────────────────────────────────────────
def test_rig_handshake_shots_and_counts():
    node = _best()
    emu = RigEmulator(node, seed=1).start()
    try:
        b = PhysicalNodeBackend(emu.endpoint)
        assert b.kind == "slice8" and b.substrate == "simulated" and b.declared_by_device
        assert 0 <= b.detect(3) < b.n_windows
        d = b.distribution(3, shots=400)
        assert abs(sum(d) - 1) < 1e-9 and np.argmax(d) == 3
        with pytest.raises(NotImplementedError):
            b.read(None)
    finally:
        emu.stop()


class _Script:
    """Fake transport: scripted replies."""

    def __init__(self, hello, counts=False):
        self.hello, self.counts, self.sent = hello, counts, []

    def request(self, line):
        self.sent.append(line)
        if line.startswith("HELLO"):
            return self.hello
        if line.startswith("COUNTS"):
            return "ERR unsupported"
        if line.startswith("SHOT"):
            return "DET 1"
        return "ERR"

    def close(self):
        pass


def test_rig_without_counts_falls_back_to_single_shots():
    t = _Script("NODE r1 bv2 physical 4")
    b = PhysicalNodeBackend("tcp://fake:1", transport=t)
    assert b.substrate == "physical"
    assert b.counts(0, 5) == [0, 5, 0, 0]
    assert sum(x.startswith("SHOT") for x in t.sent) == 5
    assert t.sent[0] == f"HELLO {PROTOCOL}"


def test_non_protocol_and_wrong_geometry_refused():
    with pytest.raises(ValueError):
        PhysicalNodeBackend("tcp://fake:1", transport=_Script("220 smtp ready"))
    with pytest.raises(ValueError):
        PhysicalNodeBackend("tcp://fake:1", transport=_Script("NODE r1 slice8 physical 5"))


def test_admission_rule_and_like_for_like_floor(state):
    good = WB.admit(_best().P, "slice8")
    assert good["admitted"] and not good["reasons"]
    bad = WB.admit(np.ones((9, 9)) / 9, "slice8")
    assert not bad["admitted"] and len(bad["reasons"]) == 2
    assert WB.admission_floor("slice8", 1000) <= WB.admission_floor("slice8") + 0.02


def test_rigs_discovered_admitted_and_in_pool(state):
    emu = RigEmulator(_best(), seed=2).start()
    try:
        found = WB.discover_rigs([emu.endpoint, "tcp://127.0.0.1:1"], autoprobe_serial=False)
        assert [f["ok"] for f in found] == [True, False] and "error" in found[1]
        rows = WB.admit_rigs(found, shots=2000)
        assert rows[0]["admitted"], rows[0]["reasons"]
        pool, comp = WB.load_device_pool()
        assert comp["slice8"]["rig"] == 1 and comp["slice8"]["shipped"] == 63 and len(pool["slice8"]) == 64
        assert pool["slice8"][0].origin == "rig"
        assert WB.pool_substrate(comp) == "simulated"           # the emulator declares simulated
        status = WB.build_status()
        assert status["rigs"][0]["admitted"]
    finally:
        emu.stop()


def test_substrate_roll_up():
    c = {"slice8": {"rig": 2, "device_built": 0, "shipped": 62, "physical": 2}}
    assert WB.pool_substrate(c) == "hybrid"
    assert WB.pool_substrate({"bv2": {"rig": 3, "device_built": 0, "shipped": 0, "physical": 3}}) == "physical"


# ── ground-up build ────────────────────────────────────────────────────────────
def test_tiny_build_measured_admitted_and_replaces_one_for_one(state, monkeypatch):
    monkeypatch.setenv("AUREON_WAVE_BUILD_CYCLES", "4")
    plan = WD.plan_build(_profile(), target={"slice8": 2}).to_dict()
    out = WB.train_groups(plan, workers=1)
    assert out["groups_trained"] == 1
    nodes = json.loads((state / "nodes_local.json").read_text())["nodes"]
    assert len(nodes) == 2 and all({"admitted", "gamma", "score", "floor", "theta", "P"} <= set(n) for n in nodes)
    assert all(n["origin"] == "device_built" and n["substrate"] == "simulated" for n in nodes)
    assert WB.train_groups(plan, workers=1)["groups_trained"] == 0           # resumable: nothing left
    # whatever the 4-cycle nodes scored, only admitted nodes may enter the pool
    _, comp = WB.load_device_pool()
    assert comp["slice8"]["device_built"] == sum(n["admitted"] for n in nodes)
    for n in nodes:                                                           # force-admit to test replacement
        n["admitted"] = True
    (state / "nodes_local.json").write_text(json.dumps({"nodes": nodes}))
    pool, comp = WB.load_device_pool()
    assert comp["slice8"] == {"rig": 0, "device_built": 2, "shipped": 62, "physical": 0}
    assert len(pool["slice8"]) == 64 and pool["slice8"][0].origin == "device_built"


def test_no_background_build_under_pytest(state, monkeypatch):
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "x")
    monkeypatch.delenv("AUREON_WAVE_BUILD_IN_TESTS", raising=False)
    r = WB.start_training(WD.plan_build(_profile(), target={"slice8": 8}).to_dict())
    assert r["ok"] and not r["started"] and "pytest" in r["reason"]


def test_replay_only_never_starts_training(state):
    plan = WD.plan_build(_profile(cpu_usable=1, ram_available_gb=1.0)).to_dict()
    r = WB.start_training(plan)
    assert r["ok"] and not r["started"] and "replay_only" in r["reason"]


# ── Aureon writes, validates and runs its own build skill ─────────────────────
def test_build_skill_written_validated_and_executed(state, monkeypatch, tmp_path):
    from aureon.code_architect.skill_library import SkillLibrary

    monkeypatch.setenv("AUREON_WAVE_BUILD", "0")
    lib = SkillLibrary(storage_dir=tmp_path / "skills")
    bus = FakeBus()
    out = WB.ensure_wave_swarm_built(bus=bus, library=lib)
    assert out["ok"] and out["path"] == "skill" and out["mode"] == "replay_only"
    rec = json.loads((state / "build_skill.json").read_text())
    assert rec["status"] == "validated" and not rec["static_errors"]
    sk = lib.get(rec["name"])
    assert sk is not None and sk.execution_count == 1 and "plug_and_play" in sk.tags
    assert "wave_train_nodes" not in rec["code"]                    # replay_only: no training step written
    assert any(t.topic == "wave.build.status" for t in bus.thoughts)


def test_blocked_skill_runs_direct_and_says_so(state, monkeypatch, tmp_path):
    from aureon.code_architect import validator as V
    from aureon.code_architect.skill_library import SkillLibrary

    real = V.SkillValidator.validate

    def _block(self, p):
        r = real(self, p)
        r.validated = False
        r.reasoning = "blocked in test"
        return r

    monkeypatch.setattr(V.SkillValidator, "validate", _block)
    monkeypatch.setenv("AUREON_WAVE_BUILD", "0")
    out = WB.ensure_wave_swarm_built(library=SkillLibrary(storage_dir=tmp_path / "skills"))
    assert out["ok"] and out["path"].startswith("skill blocked")
    assert json.loads((state / "build_skill.json").read_text())["status"] == "blocked"


def test_wave_primitives_are_in_the_architects_vocabulary():
    from aureon.code_architect.primitives import PRIMITIVE_NAMES, get_safe_globals

    g = get_safe_globals()
    for name in WB.wave_primitives():
        assert name in PRIMITIVE_NAMES and callable(g[name])


def test_opt_out(monkeypatch):
    monkeypatch.setenv("AUREON_WAVE_BOOTSTRAP", "0")
    assert WB.ensure_wave_swarm_built()["skipped"]


# ── real data ──────────────────────────────────────────────────────────────────
def _universe():
    rng = np.random.default_rng(5)
    rows = [{"symbol": f"P{i:02d}USD", "move": float(rng.uniform(-0.05, 0.05)), "volume_usd": 1e6 * (100 - i)}
            for i in range(80)]
    rows[17]["move"] = 0.31                                         # the biggest mover
    for k in range(8):
        rows[k]["move"] = abs(rows[k]["move"]) * (1 if k in (0, 3, 6) else -1)
    return WR.fetch_universe(64, rows=rows, source="injected")


def test_realdata_grover_and_bv_are_checked_against_truth():
    bus = FakeBus()
    r = WR.realdata_check(load_pool(), rounds=30, universe=_universe(), bus=bus)
    assert r["ok"] and r["verified_classically"] and r["substrate"] == "simulated"
    assert r["grover"]["truth_symbol"] == "P17USD" and r["grover"]["accuracy"] > 0.4
    assert all(a in (None, *[f"P{i:02d}USD" for i in range(64)]) for a in r["grover"]["answers"])
    assert r["bv"]["truth_bits"] == format(0b01001001, "08b") and r["bv"]["accuracy"] >= 0.9
    assert r["source"] == "injected" and "no speedup claim" in r["boundary"]
    assert any(t.topic == "wave.realdata.result" for t in bus.thoughts)


def test_realdata_without_market_is_honest(monkeypatch):
    def _down(*a, **k):
        raise ConnectionError("offline")

    monkeypatch.setattr(WR, "fetch_universe", _down)
    r = WR.realdata_check(load_pool(), rounds=5)
    assert r["ok"] is False and "no market data" in r["error"]


# ── the organ runs the device's pool ──────────────────────────────────────────
def test_organ_reports_composition_build_and_substrate(state, tmp_path, monkeypatch):
    from aureon.swarm import wave_metacognition as WM

    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path))
    plan = WD.plan_build(_profile(), target={"slice8": 8})
    (state).mkdir(parents=True, exist_ok=True)
    (state / "plan.json").write_text(json.dumps(plan.to_dict()))
    r = WM.WaveSwarmOrgan(state_path=tmp_path / "l.json").check(rounds=60)
    assert r.available and r.substrate == "simulated"
    assert r.composition["slice8"]["shipped"] == 64
    assert r.build["progress"]["slice8"] == {"target": 8, "built": 0, "admitted": 0}
    assert r.realdata is None                                       # AUREON_WAVE_REALDATA=0
