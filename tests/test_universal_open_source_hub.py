"""Unit tests for UniversalOpenSourceHub, 20-provider registry, Layer 01 parsers,
gzip decompression, and 5-stream WebSocket/SSE -> Origami/Mycelia normalization.
"""

from __future__ import annotations

import gzip
from pathlib import Path
from typing import Any

import aureon_fusion.api_communion as api_comm
import scripts.validation.validate_real_data_contract as vrdc
from aureon.intelligence.live_knowledge_streamer import LiveTopologicalWorldMemory
from aureon.intelligence.universal_open_source_hub import (
    LIVE_STREAM_IDS,
    OPEN_SOURCE_PROVIDER_CATALOG,
    UniversalOpenSourceHub,
    normalize_stream_frame_to_layer01,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_real_data_sources_registry_validates_with_all_20_open_providers() -> None:
    findings = vrdc.validate_registry(REPO_ROOT)
    assert findings == []
    reg_ids = vrdc.registered_source_ids(REPO_ROOT)
    assert len(OPEN_SOURCE_PROVIDER_CATALOG) >= 40
    for prov in OPEN_SOURCE_PROVIDER_CATALOG:
        assert prov["zero_key"] is True
        assert prov["registry_id"] in reg_ids, f"Missing registry_id {prov['registry_id']}"


def test_universal_hub_domain_routing_covers_full_spectrum() -> None:
    hub = UniversalOpenSourceHub()

    p_fire = hub.plan_sources_for_query("Explain the history of the Great Fire of 1910 and 2023 Canadian wildfires")
    assert p_fire["domain"] == "wildfire_hazard_history"
    assert "wikipedia" in p_fire["rest_sources"] and "eonet" in p_fire["rest_sources"]

    p_cook = hub.plan_sources_for_query("Give me cooking instructions and ingredients for Spicy Arrabiata Penne")
    assert p_cook["domain"] == "cooking_howto"
    assert "cooking" in p_cook["rest_sources"] and "wikibooks" in p_cook["rest_sources"]

    p_geo = hub.plan_sources_for_query("What live geopolitical events happened moments ago across world news wires?")
    assert p_geo["domain"] == "geopolitics_breaking"
    assert "breaking_news" in p_geo["rest_sources"]
    assert "wikimedia_recentchange" in p_geo["live_streams"]
    assert "bluesky_jetstream" in p_geo["live_streams"]

    p_wx = hub.plan_sources_for_query("What is the current live weather and wind speed in Belfast and Tokyo?")
    assert p_wx["domain"] == "weather_live"
    assert p_wx["rest_sources"] == ["weather"]

    p_bio = hub.plan_sources_for_query("What peer-reviewed biomedical studies on PubMed examine wildfire smoke PM2.5 cardiovascular effects?")
    assert p_bio["domain"] == "biomedical_pubmed"
    assert "pubmed" in p_bio["rest_sources"]

    p_sch = hub.plan_sources_for_query("Find scholarly OpenAlex papers on boreal wildfire carbon emissions")
    assert p_sch["domain"] == "scholarly_openalex"
    assert "openalex" in p_sch["rest_sources"]

    p_book = hub.plan_sources_for_query("What notable books on the history of fire were written by Stephen J. Pyne?")
    assert p_book["domain"] == "books_bibliography"
    assert "openlibrary" in p_book["rest_sources"]

    p_wb = hub.plan_sources_for_query("According to World Bank open data, what is the latest global world GDP?")
    assert p_wb["domain"] == "macro_worldbank"
    assert "worldbank" in p_wb["rest_sources"]


def test_layer01_parsers_and_fail_closed_behavior(monkeypatch: Any) -> None:
    # 1. OpenAlex inverted-index abstract reconstruction
    inv = {"Boreal": [0], "wildfires": [1], "release": [2], "carbon": [3]}
    assert api_comm._reconstruct_openalex_abstract(inv) == "Boreal wildfires release carbon"

    # 2. TheMealDB recipe parsing
    def stub_meal(url: str, **kwargs: Any) -> dict[str, Any]:
        if "themealdb" in url:
            return {
                "meals": [
                    {
                        "idMeal": "52771",
                        "strMeal": "Spicy Arrabiata Penne",
                        "strCategory": "Vegetarian",
                        "strArea": "Italian",
                        "strIngredient1": "penne rigate",
                        "strMeasure1": "1 pound",
                        "strIngredient2": "olive oil",
                        "strMeasure2": "1/4 cup",
                        "strIngredient3": "garlic",
                        "strMeasure3": "3 cloves",
                        "strInstructions": "Bring a large pot of water to a boil. Cook penne until al dente and simmer with garlic and tomato sauce.",
                        "strSource": "https://www.themealdb.com/meal/52771",
                    }
                ]
            }
        return {}

    monkeypatch.setattr(api_comm, "get_json", stub_meal)
    cook_recs = api_comm._fetch_cooking_recipe_layer01("How to cook Spicy Arrabiata Penne", max_results=1)
    assert len(cook_recs) == 1
    assert cook_recs[0]["orders"] == 0
    assert cook_recs[0]["stale"] is False
    assert "penne rigate" in cook_recs[0]["snippet"].lower()
    assert "al dente" in cook_recs[0]["snippet"].lower()

    # 3. Breaking RSS RFC-2822 pubDate parsing
    rss_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<rss version='2.0'><channel><item>"
        "<title>UN Security Council convenes emergency diplomacy session</title>"
        "<link>https://news.un.org/en/story/2026/12/123456</link>"
        "<pubDate>Tue, 29 Dec 2026 15:10:00 GMT</pubDate>"
        "<description>Envoys met in New York for emergency ceasefire talks.</description>"
        "</item></channel></rss>"
    )
    items = api_comm._parse_rss_items_layer01(rss_xml, wire_name="UN News", feed_url="https://news.un.org/rss")
    assert len(items) == 1
    assert items[0]["observedAt"] == "2026-12-29T15:10:00Z"
    assert "UN Security Council" in items[0]["title"]

    # 4. World Bank macro parsing + stale fail-closed check
    monkeypatch.setattr(
        api_comm,
        "get_json",
        lambda *a, **kw: [
            {"lastupdated": "2026-12-16"},
            [{"country": {"value": "World"}, "indicator": {"value": "GDP (current US$)"}, "date": "2025", "value": 111000000000000.0}],
        ],
    )
    wb_recs = api_comm._fetch_worldbank_layer01("latest global world GDP")
    assert len(wb_recs) == 1
    assert "$111.00 trillion" in wb_recs[0]["snippet"]
    assert wb_recs[0]["orders"] == 0

    # Fail-closed when stale
    monkeypatch.setattr(api_comm, "get_json", lambda *a, **kw: {"stale": True, "results": []})
    assert api_comm._fetch_openalex_layer01("wildfire carbon") == []
    assert api_comm._fetch_open_meteo_layer01("weather in Belfast") == []


def test_transparent_gzip_decompression_helper() -> None:
    sample_xml = "<rss><channel><title>UN News</title></channel></rss>".encode("utf-8")
    compressed = gzip.compress(sample_xml)
    assert compressed[:2] == b"\x1f\x8b"
    assert gzip.decompress(compressed).decode("utf-8") == "<rss><channel><title>UN News</title></channel></rss>"


def test_all_5_live_stream_normalizers_pass_layer01_and_fold_into_mycelia() -> None:
    frames: dict[str, dict[str, Any]] = {
        "wikimedia_recentchange": {
            "wiki": "enwiki",
            "bot": False,
            "title": "2023 Canadian wildfires",
            "server_url": "https://en.wikipedia.org",
            "comment": "Updated boreal carbon emission citation",
            "timestamp": 1798558000,
        },
        "bluesky_jetstream": {
            "kind": "commit",
            "did": "did:plc:abc123xyz",
            "time_us": 1798558000000000,
            "commit": {
                "operation": "create",
                "collection": "app.bsky.feed.post",
                "rkey": "3postkey99",
                "record": {
                    "langs": ["en"],
                    "text": "Breaking international climate summit delegates signed a wildfire telemetry sharing pact moments ago.",
                },
            },
        },
        "binance_ws": {
            "e": "24hrMiniTicker",
            "E": 1798558000000,
            "s": "BTCUSDT",
            "c": "48500.25",
            "h": "49200.00",
            "l": "47900.00",
            "v": "12345.67",
        },
        "kraken_ws_v2": {
            "channel": "ticker",
            "data": [{"symbol": "BTC/USD", "bid": 48495.0, "ask": 48505.0, "last": 48500.0, "volume": 820.5}],
        },
        "coinbase_ws": {
            "type": "ticker",
            "product_id": "BTC-USD",
            "price": "48501.10",
            "best_bid": "48500.00",
            "best_ask": "48502.00",
            "time": "2026-12-29T15:20:00Z",
        },
    }

    mem = LiveTopologicalWorldMemory()
    assert set(frames.keys()) <= set(LIVE_STREAM_IDS)
    for sid, frame in frames.items():
        rec = normalize_stream_frame_to_layer01(sid, frame)
        assert rec is not None, f"Failed normalizing {sid}"
        assert rec["layer"] == "Layer 01"
        assert rec["stale"] is False
        assert rec["orders"] == 0
        assert rec["observation_only"] is True
        fold = mem.ingest_layer01_record(rec)
        assert fold["ok"] is True
        assert fold["fold"]["chirp_emitted"] is True
    assert mem.stats()["active_simplices"] == 5


def test_pm25_anchor_and_shared_prime_face_multihop_bridge() -> None:
    mem = LiveTopologicalWorldMemory()
    r1 = mem.ingest_layer01_record(
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "wikipedia_rest_api",
            "pinned_url": "https://en.wikipedia.org/wiki/2023_Canadian_wildfires",
            "title": "2023 Canadian wildfires",
            "snippet": "In 2023, record-setting wildfires burned across Canadian boreal forests and provinces.",
            "observedAt": "2026-12-29T15:00:00Z",
            "retrievedAt": "2026-12-29T15:00:01Z",
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }
    )
    r2 = mem.ingest_layer01_record(
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "ncbi_pubmed_eutils",
            "pinned_url": "https://pubmed.ncbi.nlm.nih.gov/41325566/",
            "title": "PubMed (2025 Nov 27): Health effects of wildfire PM2.5 in Latin American cities",
            "snippet": "PubMed PMID 41325566 (Biomedica). Biomedical study examining wildfire smoke PM2.5 cardiovascular and respiratory health risks.",
            "observedAt": "2026-12-29T15:00:00Z",
            "retrievedAt": "2026-12-29T15:00:01Z",
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }
    )
    assert r1["ok"] and r2["ok"]
    assert "pm2.5" in r2["entities"]

    mh = mem.query_multihop_world_memory(
        "From memory, connect what you just learned about wildfire smoke PM2.5 biomedical impacts with the 2023 Canadian wildfires history.",
        max_hops=4,
        reinforce_on_hit=True,
    )
    assert mh["ok"] is True
    assert mh["web_calls"] == 0
    assert mh["hop_count"] == 2
    for h in mh["hops"]:
        assert h["conductance_after"] > h["conductance_before"]

