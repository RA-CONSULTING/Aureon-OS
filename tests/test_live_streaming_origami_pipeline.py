"""Tests for Phase 1 (Layer 01 open-web collector) & Phase 2 (Origami folding + singleton ChirpBus + Godel-Prime Physarum Mycelia)."""

from __future__ import annotations

import json
import sys
from unittest import mock

import aureon.core.aureon_chirp_bus as chirp_bus_mod
from aureon.core.chirp_bus_ocdm import emit_ogham_swar_chirp
from aureon.intelligence.live_knowledge_streamer import (
    LiveGeometricKnowledgeStreamer,
    LiveTopologicalWorldMemory,
)
from aureon_fusion import api_communion

_SAMPLE_DDG_HTML = """
<html><body>
  <div class="result results_links web-result">
    <h2 class="result__title">
      <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Fschumann-report">
        Schumann Resonance Solar Storm Report
      </a>
    </h2>
    <a class="result__snippet">Earth ionosphere cavity mode peaked near 7.83 Hz during geomagnetic quiet conditions.</a>
  </div>
  <div class="result results_links web-result">
    <h2 class="result__title">
      <a class="result__a" href="https://nasa.gov/mission/solar-wind">
        NOAA NASA Solar Wind Telemetry
      </a>
    </h2>
    <a class="result__snippet">Live solar wind speed measured 412 km/s with Kp=1.0 and clean satellite provenance.</a>
  </div>
</body></html>
"""


def test_parse_duckduckgo_html_tags_layer01_and_orders_zero() -> None:
    recs = api_communion.parse_duckduckgo_html(
        _SAMPLE_DDG_HTML,
        query="schumann resonance solar wind",
        observed_at="2026-12-29T12:00:00Z",
        retrieved_at="2026-12-29T12:00:01Z",
        max_results=5,
    )
    assert len(recs) == 2
    assert recs[0]["pinned_url"] == "https://example.org/schumann-report"
    assert recs[0]["layer"] == "Layer 01"
    assert recs[0]["truth_status"] == "source_linked"
    assert recs[0]["observedAt"] == "2026-12-29T12:00:00Z"
    assert recs[0]["retrievedAt"] == "2026-12-29T12:00:01Z"
    assert recs[0]["stale"] is False
    assert recs[0]["orders"] == 0
    assert recs[0]["observation_only"] is True


def test_search_open_web_fails_closed_on_stale_or_captcha() -> None:
    with mock.patch.object(api_communion, "get_text", return_value={"stale": True, "stale_age_s": 99.0, "body": _SAMPLE_DDG_HTML}):
        out = api_communion.search_open_web("schumann")
    assert out["ok"] is False
    assert out["stale"] is True
    assert out["records"] == []
    assert out["orders"] == 0

    with mock.patch.object(api_communion, "get_text", return_value="<html><body>Bots use DuckDuckGo anomaly-modal</body></html>"):
        out2 = api_communion.search_open_web("schumann")
    assert out2["ok"] is False
    assert out2["reason"] == "blocked_or_anti_bot_gate"
    assert out2["records"] == []


def test_origami_folding_singleton_chirp_bus_and_godel_physarum() -> None:
    mem = LiveTopologicalWorldMemory(prune_threshold=0.10)
    bus_before = chirp_bus_mod.get_chirp_bus()
    recs = api_communion.parse_duckduckgo_html(
        _SAMPLE_DDG_HTML,
        query="schumann resonance",
        observed_at="2026-12-29T12:00:00Z",
        retrieved_at="2026-12-29T12:00:01Z",
    )
    r0 = mem.ingest_layer01_record(recs[0], flux=2.0, dt=0.5)
    assert r0["ok"] is True
    assert r0["orders"] == 0
    assert r0["fold"]["swar_words_u64"] >= 1
    assert r0["fold"]["ocdm_frame_bytes"] == 1024
    assert r0["fold"]["ocdm_noiseless_max_err"] < 1e-12
    assert r0["fold"]["singleton_bus_id"] == id(bus_before)

    # Confirm chirp_bus_ocdm uses the exact same singleton bus module
    ocdm_res = emit_ogham_swar_chirp("HNC Layer 01 live test = $100\\ok")
    assert ocdm_res["singleton_bus_id"] == id(bus_before)
    assert sys.modules["aureon.core.aureon_chirp_bus"] is chirp_bus_mod

    # Query via divisibility/GCD/LCM algebra
    hits = mem.query_world_memory("schumann ionosphere", top_k=2)
    assert hits
    assert hits[0]["godel_id"] == r0["godel_id"]
    assert hits[0]["shared_godel_gcd"] > 1
    assert hits[0]["simplicial_join_lcm"] >= hits[0]["godel_id"]

    # Repeated corroboration strengthens conductance without retraining
    d_first = hits[0]["conductance"]
    r0_again = mem.ingest_layer01_record(recs[0], flux=3.0, dt=0.5)
    assert r0_again["conductance"] > d_first

    # Format [TOOL_EVIDENCE] for 7B inference
    ev = mem.format_tool_evidence("schumann", top_k=1)
    assert "[TOOL_EVIDENCE] live_topological_world_memory" in ev
    assert "https://example.org/schumann-report" in ev

    # Snapshot round-trip
    snap = mem.export_snapshot_bytes()
    mem2 = LiveTopologicalWorldMemory()
    stats2 = mem2.import_snapshot_bytes(snap)
    assert stats2["active_simplices"] == 1
    assert json.loads(snap.decode("utf-8"))["orders"] == 0

    # Background decay prunes uncorroborated memory
    for _ in range(40):
        mem.decay_step(dt=1.0, decay=0.20)
    assert mem.stats()["active_simplices"] == 0


def test_ingest_rejects_stale_and_non_zero_orders() -> None:
    mem = LiveTopologicalWorldMemory()
    bad_stale = {
        "pinned_url": "https://example.org/x",
        "title": "X",
        "snippet": "Test snippet text here.",
        "observedAt": "2026-12-29T12:00:00Z",
        "retrievedAt": "2026-12-29T12:00:01Z",
        "stale": True,
        "orders": 0,
        "observation_only": True,
    }
    assert mem.ingest_layer01_record(bad_stale)["ok"] is False

    bad_orders = dict(bad_stale, stale=False, orders=1)
    assert mem.ingest_layer01_record(bad_orders)["ok"] is False


def test_streamer_coordinates_open_web_into_memory() -> None:
    mem = LiveTopologicalWorldMemory()
    streamer = LiveGeometricKnowledgeStreamer(world_memory=mem)
    fake_search = lambda q, max_results=3, ttl_s=300.0: {
        "ok": True,
        "stale": False,
        "records": api_communion.parse_duckduckgo_html(
            _SAMPLE_DDG_HTML,
            query=q,
            observed_at="2026-12-29T12:00:00Z",
            retrieved_at="2026-12-29T12:00:01Z",
            max_results=max_results,
        ),
    }
    out = streamer.stream_open_web_query("solar wind schumann", max_results=2, search_fn=fake_search)
    assert out["ok"] is True
    assert out["ingested_count"] == 2
    assert out["orders"] == 0
    assert out["observation_only"] is True
    # Live singleton ChirpBus emission verified
    assert out["ingested"][0]["fold"]["chirp_emitted"] is True


def test_capture_unseen_knowledge_and_physarum_recall_thickening() -> None:
    mem = LiveTopologicalWorldMemory()
    streamer = LiveGeometricKnowledgeStreamer(world_memory=mem)
    fake_acquire = lambda q, max_results=2, ttl_s=300.0, sources=None: {
        "ok": True,
        "stale": False,
        "sources_tried": ["wikipedia"],
        "records": [
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "wikipedia_rest_api",
                "pinned_url": "https://en.wikipedia.org/wiki/Tardigrade",
                "title": "Tardigrade",
                "snippet": "Tardigrades are water-dwelling eight-legged micro-animals capable of cryptobiosis in a tun state.",
                "observedAt": "2026-12-29T13:30:00Z",
                "retrievedAt": "2026-12-29T13:30:01Z",
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        ],
    }
    cap = streamer.capture_unseen_knowledge("What are tardigrades?", acquire_fn=fake_acquire)
    assert cap["ok"] is True
    assert cap["ingested_count"] == 1
    assert cap["orders"] == 0
    assert cap["observation_only"] is True
    assert cap["ingested"][0]["fold"]["chirp_emitted"] is True
    assert "Tardigrade" in cap["evidence_text"]

    # Singular/plural cross-query matches without new web calls and thickens Physarum conductance D
    hits = mem.query_world_memory("How do tardigrades survive cryptobiosis?", top_k=2, reinforce_on_hit=True)
    assert len(hits) == 1
    assert hits[0]["title"] == "Tardigrade"
    assert hits[0]["conductance"] > hits[0]["conductance_before"]
    assert len(mem.list_simplices()) == 1


def test_acquire_open_web_layer01_empty_fails_closed() -> None:
    res = api_communion.acquire_open_web_layer01("   ")
    assert res["ok"] is False
    assert res["reason"] == "empty_query"
    assert res["orders"] == 0
    assert res["observation_only"] is True
