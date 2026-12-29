"""Unit tests for Full 24+ Domain / 43-Provider Coverage, 8 Live Zero-Key Streams,
17 Extended Layer 01 Collectors, and Autonomous `pull_the_thread` Chaining.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import aureon_fusion.open_domain_collectors as odc
import scripts.validation.validate_real_data_contract as vrdc
from aureon.intelligence.live_knowledge_streamer import LiveTopologicalWorldMemory
from aureon.intelligence.universal_open_source_hub import (
    CANONICAL_24_DOMAINS,
    LIVE_STREAM_IDS,
    OPEN_SOURCE_PROVIDER_CATALOG,
    UniversalOpenSourceHub,
    normalize_stream_frame_to_layer01,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_full_domain_coverage_audit_and_registry_validation() -> None:
    assert vrdc.validate_registry(REPO_ROOT) == []
    reg_ids = vrdc.registered_source_ids(REPO_ROOT)
    hub = UniversalOpenSourceHub()
    audit = hub.domain_coverage_audit(sample_streams=False)
    assert audit["ok"] is True
    assert audit["domains_total"] >= 24
    assert audit["domains_covered"] == audit["domains_total"]
    assert audit["coverage_ratio"] == 1.0
    assert audit["providers_total"] == len(OPEN_SOURCE_PROVIDER_CATALOG)
    assert audit["providers_total"] >= 40
    assert audit["websocket_sse_providers"] == 8
    assert audit["zero_key_all"] is True
    assert audit["orders"] == 0
    for prov in OPEN_SOURCE_PROVIDER_CATALOG:
        assert prov["registry_id"] in reg_ids, f"Unregistered provider {prov['registry_id']}"
    assert len(CANONICAL_24_DOMAINS) >= 24


def test_domain_planner_routes_all_12_extended_domains() -> None:
    hub = UniversalOpenSourceHub()
    cases = [
        ("Lookup CVE-2021-44228 in NVD and CISA KEV", "cybersecurity_cve"),
        ("Check the latest FastAPI release on PyPI and GitHub repositories", "software_packages_tech"),
        ("Latest Hacker News stories about Rust compilers", "software_packages_tech"),
        ("Recent U.S. Federal Register rules on artificial intelligence", "law_legislation_policy"),
        ("According to NIH PubChem, molecular formula of aspirin", "chemistry_molecules"),
        ("OpenFDA drug label indications and warnings for ibuprofen", "pharmacology_fda"),
        ("OpenStreetMap Nominatim coordinates of Giant's Causeway", "geography_cartography"),
        ("Where is the International Space Station orbiting and JPL CAD asteroids", "spaceflight_asteroids"),
        ("Give the IPA phonetics and dictionary definition of epistemology", "linguistics_dictionary"),
        ("Retrieve primary historical document Magna Carta from Wikisource", "primary_texts_wikisource"),
        ("Search Art Institute of Chicago for Starry Night and TVMaze Cosmos", "arts_culture_media"),
        ("ECB Frankfurter USD to EUR rates and UK National Grid generation mix", "fx_and_energy_grid"),
        ("Check the live ESPN English Premier League scoreboard", "live_sports"),
    ]
    for q, expected_dom in cases:
        plan = hub.plan_sources_for_query(q)
        assert plan["domain"] == expected_dom, f"Query {q!r} routed to {plan['domain']} instead of {expected_dom}"


def test_extended_collectors_parsing_and_fail_closed(monkeypatch: Any) -> None:
    # 1. NVD CVE 2.0
    monkeypatch.setattr(
        odc,
        "get_json",
        lambda *a, **kw: {
            "vulnerabilities": [
                {
                    "cve": {
                        "id": "CVE-2021-44228",
                        "published": "2021-12-10T10:15:09.143",
                        "descriptions": [{"lang": "en", "value": "Apache Log4j2 JNDI remote code execution vulnerability."}],
                        "metrics": {"cvssMetricV31": [{"cvssData": {"baseScore": 10.0, "baseSeverity": "CRITICAL"}}]},
                    }
                }
            ]
        },
    )
    nvd = odc.fetch_nvd_cve_layer01("Lookup CVE-2021-44228")
    assert len(nvd) == 1 and "CVSS 10.0 (CRITICAL)" in nvd[0]["snippet"] and nvd[0]["orders"] == 0

    # 2. NIH PubChem
    def stub_pubchem(url: str, **kw: Any) -> dict[str, Any]:
        if "/property/" in url:
            return {"PropertyTable": {"Properties": [{"CID": 2244, "MolecularFormula": "C9H8O4", "MolecularWeight": "180.16", "IUPACName": "2-acetyloxybenzoic acid"}]}}
        return {"InformationList": {"Information": [{"Description": "Aspirin is a salicylate analgesic and antiplatelet agent."}]}}

    monkeypatch.setattr(odc, "get_json", stub_pubchem)
    pc = odc.fetch_pubchem_layer01("molecular formula of aspirin")
    assert len(pc) == 1 and "C9H8O4" in pc[0]["snippet"] and "2-acetyloxybenzoic acid" in pc[0]["snippet"]

    # 3. ECB FX + UK National Grid
    def stub_fx_grid(url: str, **kw: Any) -> dict[str, Any]:
        if "frankfurter" in url:
            return {"amount": 1.0, "base": "USD", "date": "2026-12-29", "rates": {"EUR": 0.9379, "GBP": 0.7891}}
        return {"data": {"from": "2026-12-29T15:30Z", "to": "2026-12-29T16:00Z", "generationmix": [{"fuel": "wind", "perc": 44.2}, {"fuel": "nuclear", "perc": 15.1}]}}

    monkeypatch.setattr(odc, "get_json", stub_fx_grid)
    fxg = odc.fetch_fx_and_grid_layer01("ECB USD to EUR GBP exchange rates and UK National Grid generation mix", max_results=2)
    assert len(fxg) == 2
    assert "EUR=0.9379" in fxg[0]["snippet"]
    assert "wind=44.2%" in fxg[1]["snippet"]

    # 4. Fail-closed on stale payloads
    monkeypatch.setattr(odc, "get_json", lambda *a, **kw: {"stale": True})
    assert odc.fetch_nvd_cve_layer01("CVE-2021-44228") == []
    assert odc.fetch_pubchem_layer01("aspirin") == []
    assert odc.fetch_openfda_layer01("ibuprofen") == []
    assert odc.fetch_espn_sports_layer01("Premier League") == []


def test_all_8_live_streams_normalize_and_fold_into_mycelia() -> None:
    frames: dict[str, Any] = {
        "wikimedia_recentchange": {
            "wiki": "enwiki",
            "bot": False,
            "title": "Magna Carta",
            "server_url": "https://en.wikipedia.org",
            "comment": "Archival citation check",
            "timestamp": 1798560000,
        },
        "bluesky_jetstream": {
            "kind": "commit",
            "did": "did:plc:xyz987",
            "time_us": 1798560000000000,
            "commit": {
                "operation": "create",
                "collection": "app.bsky.feed.post",
                "rkey": "3postkey88",
                "record": {"langs": ["en"], "text": "European grid wind generation surpassed 44 percent this afternoon across North Sea interconnects."},
            },
        },
        "nostr_primal_ws": [
            "EVENT",
            "aureon1",
            {
                "id": "abcdef1234567890",
                "pubkey": "pub123",
                "created_at": 1798560000,
                "kind": 1,
                "content": "Decentralized cryptographic telemetry confirms real-time open relay synchronization across nodes.",
            },
        ],
        "mempool_btc_ws": {
            "mempoolInfo": {"loaded": True, "size": 175288, "bytes": 45739332, "total_fee": 2.0735},
            "blocks": [{"height": 931200, "tx_count": 3210}],
        },
        "binance_ws": {"e": "24hrMiniTicker", "E": 1798560000000, "s": "BTCUSDT", "c": "48200.0", "h": "49000.0", "l": "47900.0", "v": "19000.0"},
        "kraken_ws_v2": {"channel": "ticker", "data": [{"symbol": "ETH/USD", "bid": 1540.0, "ask": 1541.0, "last": 1540.5, "volume": 25000.0}]},
        "coinbase_ws": {"type": "ticker", "product_id": "BTC-USD", "price": "48150.0", "best_bid": "48149.0", "best_ask": "48151.0", "time": "2026-12-29T16:00:00Z"},
        "deribit_index_ws": {"jsonrpc": "2.0", "id": 1, "result": {"index_price": 48064.28, "estimated_delivery_price": 48064.28}, "usIn": 1798560000000000},
    }
    assert set(frames.keys()) == set(LIVE_STREAM_IDS)
    mem = LiveTopologicalWorldMemory()
    for sid, payload in frames.items():
        rec = normalize_stream_frame_to_layer01(sid, payload)
        assert rec is not None, f"Failed normalizing {sid}"
        assert rec["layer"] == "Layer 01" and rec["orders"] == 0 and rec["stale"] is False
        fold = mem.ingest_layer01_record(rec)
        assert fold["ok"] is True and fold["fold"]["chirp_emitted"] is True
    assert mem.stats()["active_simplices"] == 8


def test_pull_the_thread_chains_three_domains_with_shared_prime_faces() -> None:
    hub = UniversalOpenSourceHub()

    def stub_acquire(q: str, *, max_results: int = 2, sources: tuple[str, ...] = ()) -> dict[str, Any]:
        src = sources[0] if sources else "pubchem"
        db = {
            "pubchem": {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "nih_pubchem_pug_rest",
                "pinned_url": "https://pubchem.ncbi.nlm.nih.gov/compound/2244",
                "title": "PubChem CID 2244: Aspirin (C9H8O4)",
                "snippet": "NIH PubChem CID 2244 (Aspirin): Molecular Formula = C9H8O4, Molecular Weight = 180.16 g/mol, IUPAC = 2-acetyloxybenzoic acid.",
                "observedAt": "2026-12-29T16:00:00Z",
                "retrievedAt": "2026-12-29T16:00:01Z",
                "stale": False,
                "orders": 0,
                "observation_only": True,
            },
            "openfda": {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "us_fda_openfda_label",
                "pinned_url": "https://api.fda.gov/drug/label.json?search=aspirin",
                "title": "OpenFDA Drug Label: Aspirin",
                "snippet": "U.S. FDA OpenFDA drug label for Aspirin: analgesic indications and Reye syndrome / gastrointestinal bleeding warnings.",
                "observedAt": "2026-12-29T16:00:00Z",
                "retrievedAt": "2026-12-29T16:00:01Z",
                "stale": False,
                "orders": 0,
                "observation_only": True,
            },
            "pubmed": {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "ncbi_pubmed_eutils",
                "pinned_url": "https://pubmed.ncbi.nlm.nih.gov/39999999/",
                "title": "PubMed (2025): Low-dose aspirin cardiovascular prevention trial",
                "snippet": "PubMed peer-reviewed clinical trial evaluating aspirin antiplatelet cardiovascular outcomes.",
                "observedAt": "2026-12-29T16:00:00Z",
                "retrievedAt": "2026-12-29T16:00:01Z",
                "stale": False,
                "orders": 0,
                "observation_only": True,
            },
        }
        rec = db.get(src)
        return {"ok": rec is not None, "records": [rec] if rec else []}

    res = hub.pull_the_thread(
        "Pull the thread on aspirin PubChem molecular formula C9H8O4",
        depth=2,
        max_total_records=4,
        acquire_fn=stub_acquire,
    )
    assert res["ok"] is True
    assert res["orders"] == 0
    assert len(res["domains_covered"]) == 3
    assert set(res["domains_covered"]) == {"chemistry_molecules", "pharmacology_fda", "biomedical_pubmed"}
    assert len(res["records"]) == 3
    # All 3 simplices share the prime anchor for "aspirin" -> gcd > 1 shared faces!
    assert len(res["shared_faces"]) >= 2
