"""Unit tests for Natural-World Layer 01 collectors, Multi-Hop Prime Set-Cover,
Physarum selective forgetting/survival, atomic disk persistence, and zero-web-call
multi-hop metacognitive synthesis.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import aureon_fusion.api_communion as api_comm
from aureon.intelligence.live_knowledge_streamer import (
    LiveTopologicalWorldMemory,
    get_live_topological_world_memory,
)
from aureon.intelligence.unified_metacognitive_reasoner import (
    is_multihop_synthesis_prompt,
    run_unified_metacognitive_reasoning,
)


def _rec(title: str, snippet: str, url: str, source: str = "deep_reasoning_wikipedia_full") -> dict[str, Any]:
    return {
        "layer": "Layer 01",
        "truth_status": "source_linked",
        "source": source,
        "pinned_url": url,
        "title": title,
        "snippet": snippet,
        "observedAt": "2026-12-29T15:00:00Z",
        "retrievedAt": "2026-12-29T15:00:01Z",
        "stale": False,
        "orders": 0,
        "observation_only": True,
    }


def test_multihop_three_simplex_set_cover_and_conductance_thickening() -> None:
    mem = LiveTopologicalWorldMemory()
    assert mem.persist_path is None

    r1 = mem.ingest_layer01_record(
        _rec(
            "Mycorrhizal network",
            "Mycorrhizal fungal hyphae connect tree roots underground, exchanging fungal phosphorus and nitrogen for photosynthetic carbon sugars.",
            "https://en.wikipedia.org/wiki/Mycorrhizal_network",
        )
    )
    r2 = mem.ingest_layer01_record(
        _rec(
            "Coral bleaching",
            "Thermal stress expels photosynthetic zooxanthellae dinoflagellates from coral polyps, collapsing their mutualistic symbiosis.",
            "https://en.wikipedia.org/wiki/Coral_bleaching",
        )
    )
    r3 = mem.ingest_layer01_record(
        _rec(
            "Hydrothermal vent chemosynthesis",
            "Deep-sea hydrothermal vents sustain Riftia tube worms through symbiotic bacteria oxidizing hydrogen sulfide via chemosynthesis without sunlight.",
            "https://en.wikipedia.org/wiki/Hydrothermal_vent",
        )
    )
    assert r1["ok"] and r2["ok"] and r3["ok"]

    mh = mem.query_multihop_world_memory(
        "Compare mycorrhizal fungal nutrient exchange, coral zooxanthellae bleaching, and hydrothermal sulfide chemosynthesis",
        max_hops=4,
        reinforce_on_hit=True,
        flux=0.95,
    )
    assert mh["ok"] is True
    assert mh["web_calls"] == 0
    assert mh["orders"] == 0
    assert mh["hop_count"] == 3
    titles = {h["title"] for h in mh["hops"]}
    assert titles == {
        "Mycorrhizal network",
        "Coral bleaching",
        "Hydrothermal vent chemosynthesis",
    }
    # Every bridged hop must thicken Physarum conductance D_after > D_before
    for h in mh["hops"]:
        assert h["conductance_after"] > h["conductance_before"]
    # Joint simplicial LCM of 3 disjoint 4-prime simplices is an exact big-int > 1
    assert int(mh["joint_simplicial_lcm"]) > 1
    assert mh["joint_lcm_int_bits"] >= 20
    assert isinstance(mh["fits_uint64_register"], bool)
    assert len(mh["pairwise_shared_faces"]) == 3


def test_atomic_disk_persistence_roundtrip(tmp_path: Path) -> None:
    snap_file = tmp_path / "live_world_mem.json"
    mem1 = LiveTopologicalWorldMemory(persist_path=snap_file)
    res = mem1.ingest_layer01_record(
        _rec(
            "Physarum polycephalum",
            "Physarum polycephalum is an acellular slime mold that solves shortest-path mazes through tubular conductance feedback.",
            "https://en.wikipedia.org/wiki/Physarum_polycephalum",
        )
    )
    assert res["ok"] is True
    assert snap_file.exists()

    # Reload into a brand-new instance and verify exact simplex + conductance recovery
    mem2 = LiveTopologicalWorldMemory(persist_path=snap_file)
    assert mem2.stats()["active_simplices"] == 1
    gid = res["godel_id"]
    assert gid in mem2.records_by_godel
    assert mem2.records_by_godel[gid]["title"] == "Physarum polycephalum"
    assert abs(mem2.index.conductance[gid] - res["conductance"]) < 1e-5


def test_physarum_selective_forgetting_vs_reinforced_survival() -> None:
    mem = LiveTopologicalWorldMemory(prune_threshold=0.05)
    keep = mem.ingest_layer01_record(
        _rec(
            "Cryptochrome magnetoreception",
            "Migratory birds sense geomagnetic inclination via quantum radical-pair spin states in retinal cryptochrome flavoproteins.",
            "https://en.wikipedia.org/wiki/Magnetoreception",
        )
    )
    drop = mem.ingest_layer01_record(
        _rec(
            "Ephemeral glacier moraine",
            "Lateral moraine gravel ridges form along retreating alpine glacier margins.",
            "https://en.wikipedia.org/wiki/Moraine",
        )
    )
    assert keep["ok"] and drop["ok"]

    # Repeatedly reinforce cryptochrome while letting moraine decay passively
    for _ in range(18):
        mem.query_world_memory("cryptochrome magnetoreception", top_k=1, reinforce_on_hit=True, flux=1.2, dt=0.3)
        mem.decay_step(dt=1.0, decay=0.22)

    assert keep["godel_id"] in mem.records_by_godel
    assert drop["godel_id"] not in mem.records_by_godel
    assert mem.pruned_count >= 1


def test_nasa_eonet_and_gbif_layer01_parsing_and_fail_closed(monkeypatch: Any) -> None:
    # 1. Valid NASA EONET payload -> valid Layer 01 record
    def fake_eonet_ok(url: str, **kwargs: Any) -> dict[str, Any]:
        return {
            "events": [
                {
                    "id": "EONET_999",
                    "title": "Mount Etna Eruption",
                    "link": "https://eonet.gsfc.nasa.gov/api/v3/events/EONET_999",
                    "categories": [{"id": "volcanoes", "title": "Volcanoes"}],
                    "geometry": [{"date": "2026-12-29T12:00:00Z", "coordinates": [14.99, 37.75]}],
                }
            ]
        }

    monkeypatch.setattr(api_comm, "get_json", fake_eonet_ok)
    eonet_recs = api_comm._fetch_nasa_eonet_layer01("active volcanic events")
    assert len(eonet_recs) == 1
    assert eonet_recs[0]["layer"] == "Layer 01"
    assert eonet_recs[0]["stale"] is False
    assert eonet_recs[0]["orders"] == 0
    assert "Mount Etna Eruption" in eonet_recs[0]["snippet"]

    # 2. Stale EONET payload -> fail closed ([])
    monkeypatch.setattr(api_comm, "get_json", lambda *a, **kw: {"stale": True, "events": []})
    assert api_comm._fetch_nasa_eonet_layer01("active volcanic events") == []

    # 3. Valid GBIF Species Match payload -> valid Layer 01 record
    def fake_gbif_ok(url: str, **kwargs: Any) -> dict[str, Any]:
        return {
            "usageKey": 3214606,
            "scientificName": "Physarum polycephalum Schwein., 1822",
            "canonicalName": "Physarum polycephalum",
            "rank": "SPECIES",
            "status": "ACCEPTED",
            "confidence": 99,
            "matchType": "EXACT",
            "kingdom": "Protozoa",
            "phylum": "Mycetozoa",
            "class": "Myxomycetes",
            "order": "Physarales",
            "family": "Physaraceae",
            "genus": "Physarum",
        }

    monkeypatch.setattr(api_comm, "get_json", fake_gbif_ok)
    gbif_recs = api_comm._fetch_gbif_species_layer01("What is the GBIF taxonomy of Physarum polycephalum?")
    assert len(gbif_recs) == 1
    assert gbif_recs[0]["pinned_url"] == "https://www.gbif.org/species/3214606"
    assert "Protozoa" in gbif_recs[0]["snippet"]
    assert "Mycetozoa" in gbif_recs[0]["snippet"]
    assert gbif_recs[0]["orders"] == 0

    # 4. GBIF matchType=NONE -> fail closed ([])
    monkeypatch.setattr(api_comm, "get_json", lambda *a, **kw: {"matchType": "NONE"})
    assert api_comm._fetch_gbif_species_layer01("GBIF taxonomy of Nonexistentus fakus") == []


def test_unified_reasoner_zero_web_call_multihop_synthesis() -> None:
    assert is_multihop_synthesis_prompt(
        "Compare the symbiosis of mycorrhizal networks and hydrothermal vent chemosynthesis from memory"
    ) is True

    lwm = get_live_topological_world_memory()
    lwm.clear_memory()
    lwm.ingest_layer01_record(
        _rec(
            "Mycorrhizal network",
            "Mycorrhizal fungi link forest tree roots to trade soil phosphorus and nitrogen for photosynthetic carbon.",
            "https://en.wikipedia.org/wiki/Mycorrhizal_network",
        )
    )
    lwm.ingest_layer01_record(
        _rec(
            "Hydrothermal vent chemosynthesis",
            "Hydrothermal vent tube worms rely on endosymbiotic bacteria oxidizing hydrogen sulfide for chemosynthesis without sunlight.",
            "https://en.wikipedia.org/wiki/Hydrothermal_vent",
        )
    )
    lwm.ingest_layer01_record(
        _rec(
            "Physarum polycephalum",
            "Physarum polycephalum routes nutrients across decentralized tubular plasmodium networks by thickening high-flux conductance tubes.",
            "https://en.wikipedia.org/wiki/Physarum_polycephalum",
        )
    )

    fetch_called = {"count": 0}

    def fail_if_called(sq: str, q: str) -> None:
        fetch_called["count"] += 1
        raise AssertionError("Zero web fetches allowed when multi-hop memory covers all concepts!")

    good_llm = lambda *a, **kw: {
        "ok": True,
        "text": (
            "Across all three biological networks, mycorrhizal fungi trade soil phosphorus for tree carbon, "
            "hydrothermal vent chemosynthesis oxidizes hydrogen sulfide via symbiotic bacteria without sunlight, "
            "and Physarum polycephalum optimizes decentralized tubular conductance through flux reinforcement."
        ),
    }
    res = run_unified_metacognitive_reasoning(
        "Compare mycorrhizal fungal networks, hydrothermal sulfide chemosynthesis, and Physarum polycephalum tubular conductance from memory.",
        llm_query_fn=good_llm,
        fetch_fn=fail_if_called,
        max_subqueries=4,
    )
    assert res["ok"] is True
    assert fetch_called["count"] == 0
    assert res["web_fetches"] == 0
    assert res["memory_hits_used"] == 3
    assert res["multihop_memory"]["hop_count"] == 3
    assert res["five_w_reflection"]["verdict"] == "GROUNDED_7B_SYNTHESIS"
    assert res["orders"] == 0
