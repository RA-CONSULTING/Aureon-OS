"""
The Wave-Computer Swarm — the doctrine and the calibrated numbers, pinned.

Pins: a slice is never held by one node; replicas share a kind; Γ warms honestly
and the Queen refuses while it warms; only realized rounds enter the echo; the
oracle slices correctly; the 3-replica vote formula is exact; recorded nodes
refuse retraining and a missing simulation reports DARK; the calibrated pool
reproduces its benchmark through the Queen (BV beats Helios at N = 8, Grover at
N = 4); the same seed marches the same swarm; Casimir-flow training improves a
toy group.
"""

from __future__ import annotations

import numpy as np
import pytest

from aureon.swarm.wave_backends import (
    HNCDWCSimBackend,
    RecordedNodeBackend,
    ToyLinearBackend,
    load_pool,
)
from aureon.swarm.wave_computer import (
    HELIOS_BV,
    HELIOS_GROVER_BEST,
    BVOracle,
    GroverOracle,
    WaveCluster,
    WaveNodeAgent,
    build_bv_company,
    build_grover_company,
    train_casimir_group,
    vote3,
)

POOL = load_pool()


def _agents(kind: str, n: int) -> list[WaveNodeAgent]:
    return [WaveNodeAgent(b) for b in POOL[kind][:n]]


def test_pool_ships_all_three_kinds():
    assert {k: len(v) for k, v in POOL.items()} == {"bv2": 24, "slice4": 64, "slice8": 64}
    for b in POOL["slice8"][:5]:
        assert np.allclose(b.P.sum(1), 1.0)


def test_single_node_slice_refused():
    with pytest.raises(ValueError, match="never owned by a single node"):
        WaveCluster("lonely", _agents("slice8", 1))


def test_mixed_kind_replicas_refused():
    with pytest.raises(ValueError, match="share one node kind"):
        WaveCluster("mixed", _agents("slice8", 1) + _agents("slice4", 1))


def test_gamma_warms_honestly_and_queen_refuses_while_warming():
    co = build_grover_company(4)
    assert all(c.coherence.gamma() is None for c in co.clusters)
    r = co.query(GroverOracle(4, 5))
    assert not r["actualized"] and r["answer"] is None
    assert any("warming" in " ".join(x) for x in r["refusals"])
    assert co.bus.to_dict()["realized_steps"] == []          # refused rounds never become memory
    co.calibrate()
    assert all(c.coherence.gamma() is not None for c in co.clusters)


def test_gate_refuses_low_coherence_by_name():
    co = build_grover_company(4, gamma_crit=0.999)
    co.calibrate()
    r = co.query(GroverOracle(4, 3))
    assert any("Γ_crit" in " ".join(x) for x in r["refusals"])


def test_oracle_slicing():
    o = GroverOracle(5, 13)
    assert [o.instance(k, 8) for k in range(4)] == [8, 5, 8, 8]
    assert [BVOracle(6, 0b100111).instance(k) for k in range(3)] == [0b11, 0b01, 0b10]


def test_vote3_is_a_distribution():
    p = [0.5, 0.2, 0.2, 0.1]
    assert sum(vote3(p, t) for t in range(4)) == pytest.approx(1.0)
    assert vote3([1, 0, 0], 0) == pytest.approx(1.0)


def test_recorded_node_refuses_retraining_and_sim_reports_dark(tmp_path):
    with pytest.raises(NotImplementedError, match="recorded replay"):
        POOL["slice8"][0].read(None, None)
    with pytest.raises(RuntimeError, match="DARK"):
        HNCDWCSimBackend(1, "slice4", sim_root=tmp_path)


def test_bv_swarm_beats_helios_through_the_queen():
    co = build_bv_company(8)
    assert co.n_nodes == 12
    co.calibrate()
    res = co.run(600)
    assert res["refused_rounds"] == 0
    assert res["success"] >= HELIOS_BV[8]
    assert co.report()["beats_helios"]


def test_grover_recipe_beats_helios_through_the_queen():
    co = build_grover_company(4)
    assert co.n_nodes == 28 and co.meta["kind"] == "slice4" and co.meta["replicas"] == 7
    co.calibrate()
    res = co.run(1500)
    assert res["refused_rounds"] == 0
    assert res["success"] >= HELIOS_GROVER_BEST[4]          # validated 0.928 over 4000 rounds; Helios 0.891


def test_same_seed_same_march():
    a, b = build_grover_company(5), build_grover_company(5)
    a.calibrate(); b.calibrate()
    assert [a.query(GroverOracle(5, m))["answer"] for m in range(12)] == \
           [b.query(GroverOracle(5, m))["answer"] for m in range(12)]


def test_casimir_training_improves_toy_group():
    group = [ToyLinearBackend(s, "slice4") for s in range(3)]
    out = train_casimir_group(group, cycles=300, attenuators=False, telemetry_every=50)
    assert out["curve"][-1] > out["curve"][0]
    assert all(b.theta is not None for b in group)
    co_nodes = [WaveNodeAgent(b) for b in group]
    assert WaveCluster("toy", co_nodes).step(4, np.random.default_rng(0))["replicas"] == 3


def test_recorded_backend_shape_checked():
    with pytest.raises(ValueError, match="P must be"):
        RecordedNodeBackend("bad", "slice4", [[1.0, 0.0]])
