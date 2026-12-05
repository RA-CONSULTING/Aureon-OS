"""
The Wave Relay — every thought travels the wave system, pinned.

Pins: carriers are deterministic and land in their family's Solfeggio band; vitality
matches whole words only; each thought is picked up by its band receiver with no
neighbour crosstalk; the vital monitor hears exactly the vital thoughts; the baton
passes strongest-first and vital handoffs reach the baton relay log; vital thoughts
chirp and every private-cursor listener hears each chirp; the pump keeps the ring
flowing past 511 chirps (and the ring stalls without it); bus delivery is unchanged;
a faulty receiver never breaks the relay; status is honest; the metacognition
monitor reads the relay's trace.
"""

from __future__ import annotations

import json
import uuid

import pytest

from aureon.core.aureon_chirp_bus import ChirpBus, ChirpType
from aureon.core.aureon_thought_bus import Thought, ThoughtBus
from aureon.swarm import wave_relay as WR


@pytest.fixture
def chirp():
    cb = ChirpBus(name=f"aureon_chirp_test_{uuid.uuid4().hex[:8]}", create=True)
    yield cb
    try:
        cb.ring.shm.unlink()
    except Exception:
        pass
    cb.ring.close()


@pytest.fixture
def relay(chirp, tmp_path, monkeypatch):
    from aureon.core import aureon_baton_link as bl

    monkeypatch.setattr(bl, "_BATON_LOG_PATH", tmp_path / "baton_relay.jsonl")
    bus = ThoughtBus(persist_path=None)
    r = WR.WaveRelay(bus=bus, chirp_bus=chirp, baton_per_s=1e9).install()
    return r


def test_carrier_is_deterministic_and_in_band():
    a = WR.encode_carrier("queen.snapshot")
    assert a == WR.encode_carrier("queen.snapshot")
    assert a.band == "LA" and 852.0 <= a.frequency <= 852.0 + WR.BAND_SPAN_HZ
    assert WR.encode_carrier("hnc.wave_swarm.recalibrate").band == "MI"
    unknown = WR.encode_carrier("zzz_new_family.x")
    assert unknown.band in WR.BANDS


def test_vitality_matches_whole_words_only():
    assert WR.encode_carrier("risk.alert").vital
    assert WR.encode_carrier("market.breach_alert").vital
    assert WR.encode_carrier("hnc.wave_swarm.calibration").vital
    assert not WR.encode_carrier("skill.update").vital          # "kill" inside "skill" is not vital
    assert WR.encode_carrier("market.tick", {"priority": "low"}).amplitude == 0.25


def test_band_receivers_pick_up_without_crosstalk(relay):
    bands = {r.name: r for r in relay.receivers}
    for fam_list in (fams for _, fams in WR.BANDS.values()):
        for fam in fam_list:
            c = WR.encode_carrier(f"{fam}.update")
            if c.vital:
                continue
            heard = [n for n, r in bands.items() if n.startswith("band_") and r.strength(c) >= r.threshold]
            assert heard == [f"band_{c.band}"], (fam, heard)


def test_every_thought_tapped_and_bus_delivery_unchanged(relay):
    got = []
    relay.bus.subscribe("queen.*", lambda t: got.append(t.id))
    ts = [Thought(source="t", topic=tp) for tp in ("queen.snapshot", "market.tick", "queen.goal", "wave.relay.x")]
    for t in ts:
        relay.bus.publish(t)
    assert got == [ts[0].id, ts[2].id]
    assert relay.stats["tapped"] == 3                              # wave.relay.* is the relay's own namespace


def test_vital_thought_chirps_batons_and_every_listener_hears(relay, chirp, tmp_path):
    l1, l2 = WR.ChirpListener(chirp.ring), WR.ChirpListener(chirp.ring)
    relay.bus.publish(Thought(source="t", topic="risk.alert", payload={"truth_status": "real_derived"}))
    p1, p2 = l1.poll(), l2.poll()
    assert len(p1) == len(p2) == 1 and p1[0].message_type == ChirpType.ALERT
    assert abs(p1[0].frequency - WR.encode_carrier("risk.alert").frequency) <= 0.5
    assert relay.stats["chirped"] == 1 and relay.receiver("vital_monitor").picked == 1
    rows = [json.loads(x) for x in (tmp_path / "baton_relay.jsonl").read_text().splitlines()]
    assert [r["to_system"] for r in rows][0] in ("band_UT", "vital_monitor")
    assert rows[0]["from_system"] == "thought_bus" and rows[1]["from_system"] == rows[0]["to_system"]


def test_pump_keeps_ring_flowing_past_capacity(relay, chirp):
    heard = []
    relay.on_chirp(heard.append)
    for i in range(1500):
        relay.bus.publish(Thought(source="t", topic="execution.order", payload={"i": i}))
        if i % 100 == 99:
            relay.pump_once()
    relay.pump_once()
    assert relay.stats["chirped"] == 1500 and relay.stats["chirp_undelivered"] == 0 and len(heard) == 1500


def test_ring_stalls_without_pump(relay):
    for i in range(600):
        relay.bus.publish(Thought(source="t", topic="execution.order", payload={"i": i}))
    assert relay.stats["chirped"] == 511 and relay.stats["chirp_undelivered"] == 89


def test_faulty_receiver_never_breaks_relay(relay):
    def boom(*_):
        raise RuntimeError("x")

    f0, bw = relay.tune_to("queen")
    node = relay.add_receiver("queen_ear", f0, bw, handler=boom)
    relay.bus.publish(Thought(source="t", topic="queen.snapshot"))
    assert node.picked == 1 and node.handler_errors == 1 and relay.stats["tapped"] == 1


def test_status_honest_and_metacognition_reads_relay(relay, tmp_path, monkeypatch):
    assert WR.WaveRelay().status()["truth_status"] == "no_data"
    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path))
    relay.bus.publish(Thought(source="t", topic="risk.alert"))
    row = relay.publish_status()
    assert row["truth_status"] == "real_derived" and row["vital_chirp_delivery"] == 1.0
    from aureon.core.metacognition_monitor import MetacognitionMonitor

    sig = MetacognitionMonitor(state_path=tmp_path / "m.json").assess().signals["wave_relay"]
    assert sig["truth_status"] == "real_derived" and sig["value"] == 1.0 and sig["tapped"] == 1
