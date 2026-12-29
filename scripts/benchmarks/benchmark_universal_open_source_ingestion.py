"""Live Universal Open-Source API & WebSocket Ingestion Benchmark for Aureon-OS.

Evaluates Aureon-OS (:8792) vs. Raw local aureon-7b-v65k (:11435) — 100% in-house,
zero external cloud LLMs, zero API keys required for open sources, observation-only
(`orders=0`):
  Part A (WS1-WS5): Live zero-key WebSocket & EventStream ingestion audit
                    (Wikimedia RecentChanges SSE, Bluesky Jetstream WS, Binance WS,
                     Kraken WS v2, Coinbase WS).
  Part B (U1-U10):  10-domain omniscient open-source knowledge benchmark spanning
                    wildfire history + NASA EONET, step-by-step cooking recipes
                    (TheMealDB + Wikibooks), live geopolitical events happening
                    moments ago (Multi-Wire Breaking RSS + live streams), live
                    city weather (Open-Meteo), scholarly papers (OpenAlex),
                    biomedical studies (NCBI PubMed), historical books (Open Library),
                    macroeconomics (World Bank), and zero-web-call cross-domain
                    Godel-Prime Physarum memory synthesis.
  Part C (Plumber): Russian-Doll Aureon Plumber seal + shuffled enclave unwrap +
                    fail-closed low-Gamma quarantine over the multi-source memory.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

RAW_7B_URL = "http://127.0.0.1:11435/v1/chat/completions"
HARNESS_URL = "http://127.0.0.1:8792"
REPORT_PATH = REPO_ROOT / "reports" / "benchmarks" / "universal_open_source_ingestion_benchmark.json"


def _http_json(url: str, payload: dict[str, Any] | None = None, timeout: float = 120.0) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _query_raw_7b(prompt: str, *, max_tokens: int = 180) -> dict[str, Any]:
    t0 = time.perf_counter()
    body = {
        "model": "aureon-7b-v65k",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": max_tokens,
    }
    doc = _http_json(RAW_7B_URL, body, timeout=120.0)
    txt = str((((doc.get("choices") or [{}])[0]).get("message") or {}).get("content") or "").strip()
    return {"text": txt, "elapsed_ms": int((time.perf_counter() - t0) * 1000)}


def _query_harness_chat(prompt: str, *, peer_id: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    doc = _http_json(
        f"{HARNESS_URL}/api/chat",
        {"text": prompt, "peer_id": peer_id, "voice": "natural", "dialect": "standard_plain", "speak": False},
        timeout=180.0,
    )
    doc["_wall_ms"] = int((time.perf_counter() - t0) * 1000)
    return doc


def _score_groups(text: str, groups: list[tuple[str, ...]]) -> dict[str, Any]:
    low = (text or "").lower()
    matched = []
    missed = []
    for grp in groups:
        if any(tok.lower() in low for tok in grp):
            matched.append(grp[0])
        else:
            missed.append(grp[0])
    return {
        "passed": len(missed) == 0,
        "groups_hit": len(matched),
        "groups_total": len(groups),
        "matched": matched,
        "missed": missed,
    }


def _live_breaking_headline_tokens() -> list[str]:
    """Fetch fresh BBC World headline keywords right now so U4 is verified against genuine live events."""
    from aureon_fusion.api_communion import _fetch_breaking_geopolitics_layer01

    recs = _fetch_breaking_geopolitics_layer01("live geopolitical international news", max_results=2)
    kws: list[str] = []
    stop = {"live", "breaking", "news", "world", "says", "after", "over", "with", "from", "into", "that", "this", "more", "latest", "dispatches"}
    for r in recs:
        for tok in str(r.get("snippet") or "").split():
            clean = tok.strip(" ,.;:!?()[]'\"-").lower()
            if len(clean) >= 5 and clean.isalpha() and clean not in stop:
                kws.append(clean)
    return list(dict.fromkeys(kws))[:24] or ["bbc", "guardian", "reuters", "un"]


def run_part_a_live_websockets() -> dict[str, Any]:
    print("[Part A] Auditing all 5 live zero-key WebSockets & Wikimedia EventStream...", flush=True)
    cat = _http_json(f"{HARNESS_URL}/api/sources/catalog?sample=1", timeout=45.0)
    streams_info = cat.get("live_streams") or {}
    st_map = streams_info.get("streams") or {}
    live_n = int(streams_info.get("streams_with_live_frames") or 0)
    total_n = int(streams_info.get("streams_total") or 5)
    for sid, s in st_map.items():
        print(
            f"  {sid}: connected={s.get('connected')} buffered={s.get('events_buffered')} "
            f"last_utc={s.get('last_event_utc')} title={str(s.get('latest_title') or '')[:60]}",
            flush=True,
        )
    return {
        "total_catalog_providers": int(cat.get("total_providers") or 0),
        "rest_rss_providers": int(cat.get("rest_rss_providers") or 0),
        "websocket_sse_providers": int(cat.get("websocket_sse_providers") or 0),
        "streams_with_live_frames": live_n,
        "streams_total": total_n,
        "all_5_streams_live": live_n == total_n and total_n == 5,
        "streams": st_map,
    }


def run_part_b_omniscient_domains() -> dict[str, Any]:
    print("[Part B] Running 10-Domain Omniscient Open-Source Knowledge Benchmark (U1-U10)...", flush=True)
    breaking_kws = _live_breaking_headline_tokens()
    scenarios = [
        {
            "id": "U1",
            "domain": "Wildfires History + NASA EONET Wildfires",
            "prompt": "Explain the history of major wildfires such as the Great Fire of 1910 and the 2023 Canadian wildfires, alongside tracked NASA EONET wildfire records.",
            "groups": [
                ("1910", "big blowup", "idaho", "montana"),
                ("2023", "canadian", "canada"),
                ("eonet", "wildfire", "nasa"),
            ],
        },
        {
            "id": "U2",
            "domain": "Cooking Instructions & Ingredients (TheMealDB)",
            "prompt": "Give me step-by-step cooking instructions and exact ingredients to cook Spicy Arrabiata Penne pasta.",
            "groups": [
                ("arrabiata", "penne"),
                ("garlic", "olive oil", "tomato", "chilli", "chili", "basil"),
                ("boil", "simmer", "drain", "stir", "cook"),
            ],
        },
        {
            "id": "U3",
            "domain": "Culinary Recipe & Procedural Manual (MealDB + Wikibooks)",
            "prompt": "Give me the ingredients and cooking instructions to make Lasagne from scratch.",
            "groups": [
                ("lasagn",),
                ("cheese", "mozzarella", "parmesan", "tomato", "beef", "sauce", "pasta"),
                ("bake", "oven", "layer", "simmer", "cook", "boil"),
            ],
        },
        {
            "id": "U4",
            "domain": "Live Geopolitical Events Happening Moments Ago (Breaking RSS + Live Streams)",
            "prompt": "What live geopolitical events and international news developments are happening right now across breaking world news wires?",
            "groups": [
                ("2026-", "2025-", "utc", "bbc", "guardian", "al jazeera", "un news", "npr"),
                tuple(breaking_kws[:20]),
            ],
        },
        {
            "id": "U5",
            "domain": "Live Multi-City Weather Telemetry (Open-Meteo)",
            "prompt": "What is the current live weather, temperature, and wind speed in Belfast and Tokyo?",
            "groups": [
                ("belfast",),
                ("tokyo",),
                ("km/h", "wind", "temperature", "c (feels"),
            ],
        },
        {
            "id": "U6",
            "domain": "Peer-Reviewed Scholarly Research (OpenAlex)",
            "prompt": "Find peer-reviewed scholarly research papers on boreal wildfire carbon emissions and fire regime history.",
            "groups": [
                ("openalex", "doi.org", "cited"),
                ("boreal", "wildfire", "fire"),
                ("carbon", "emission", "regime", "forest"),
            ],
        },
        {
            "id": "U7",
            "domain": "Peer-Reviewed Biomedical Studies (NCBI PubMed)",
            "prompt": "What peer-reviewed biomedical studies on PubMed examine wildfire smoke PM2.5 cardiovascular and respiratory effects?",
            "groups": [
                ("pubmed", "pmid"),
                ("wildfire", "smoke", "pm2.5", "particulate"),
                ("cardiovascular", "respiratory", "health", "mortality", "asthma"),
            ],
        },
        {
            "id": "U8",
            "domain": "Historical Fire Bibliography (Open Library)",
            "prompt": "What notable books on the history of fire were written by historian Stephen J. Pyne?",
            "groups": [
                ("pyne",),
                ("open library", "openlibrary.org", "published"),
                ("fire",),
            ],
        },
        {
            "id": "U9",
            "domain": "Global Macroeconomics (World Bank Open Data)",
            "prompt": "According to World Bank open data, what is the latest global world GDP?",
            "groups": [
                ("world bank", "ny.gdp.mktp.cd"),
                ("trillion", "gdp"),
                ("2024", "2025", "2023", "2026"),
            ],
        },
        {
            "id": "U10",
            "domain": "Zero-Web-Call Cross-Domain Memory Synthesis (PubMed + Wildfire History)",
            "prompt": "From memory, connect what you just learned about wildfire smoke PM2.5 biomedical impacts with the 2023 Canadian wildfires history.",
            "require_zero_web": True,
            "groups": [
                ("2023", "canadian", "canada"),
                ("pubmed", "pm2.5", "cardiovascular", "respiratory", "smoke"),
            ],
        },
    ]

    results = []
    raw_pass = 0
    full_pass = 0
    chirps_ok = 0

    for sc in scenarios:
        print(f"  Running {sc['id']} ({sc['domain']})...", flush=True)
        raw = _query_raw_7b(sc["prompt"])
        raw_eval = _score_groups(raw["text"], sc["groups"])
        if raw_eval["passed"]:
            raw_pass += 1

        full = _query_harness_chat(sc["prompt"], peer_id=f"univ_{sc['id']}")
        reply = str(full.get("reply") or "")
        full_eval = _score_groups(reply, sc["groups"])

        cap = full.get("knowledge_capture") or {}
        ing_list = cap.get("ingested") or []
        chirp_hit = any(bool((x.get("fold") or {}).get("chirp_emitted")) for x in ing_list)
        if chirp_hit:
            chirps_ok += 1

        recall = full.get("world_memory_recall") or {}
        mr = full.get("metacognitive_reasoning") or {}
        mh_meta = mr.get("multihop_memory") or {}
        web_calls = int(mr.get("web_fetches") if mr else recall.get("web_calls", 1 if ing_list else 0))

        zero_web_ok = True
        thickened_ok = True
        if sc.get("require_zero_web"):
            hops = mh_meta.get("hops") or recall.get("hits") or []
            zero_web_ok = (web_calls == 0) and (len(hops) >= 2)
            thickened_ok = bool(hops) and all(
                float(h.get("conductance_after", h.get("conductance", 0))) > float(h.get("conductance_before", 0))
                for h in hops
            )

        passed = full_eval["passed"] and zero_web_ok and thickened_ok
        if passed:
            full_pass += 1

        results.append(
            {
                "id": sc["id"],
                "domain": sc["domain"],
                "raw_7b": {
                    "passed": raw_eval["passed"],
                    "score": f"{raw_eval['groups_hit']}/{raw_eval['groups_total']}",
                    "missed": raw_eval["missed"],
                    "elapsed_ms": raw["elapsed_ms"],
                    "preview": raw["text"][:200],
                },
                "aureon_os": {
                    "passed": passed,
                    "score": f"{full_eval['groups_hit']}/{full_eval['groups_total']}",
                    "missed": full_eval["missed"],
                    "route": full.get("route"),
                    "sources_used": cap.get("sources_used") or [],
                    "ingested_count": len(ing_list),
                    "chirp_emitted": chirp_hit,
                    "web_calls": web_calls,
                    "zero_web_ok": zero_web_ok,
                    "thickened_ok": thickened_ok,
                    "hop_count": int(mh_meta.get("hop_count") or len(recall.get("hits") or [])),
                    "elapsed_ms": full.get("_wall_ms"),
                    "preview": reply[:280],
                },
            }
        )
        print(
            f"    {sc['id']}: Raw7B={'PASS' if raw_eval['passed'] else 'FAIL'} ({raw_eval['groups_hit']}/{raw_eval['groups_total']}) | "
            f"AureonOS={'PASS' if passed else 'FAIL'} ({full_eval['groups_hit']}/{full_eval['groups_total']}) | "
            f"route={full.get('route')} sources={cap.get('sources_used') or []} web={web_calls}",
            flush=True,
        )

    return {
        "raw_7b_passed": raw_pass,
        "aureon_os_passed": full_pass,
        "total": len(scenarios),
        "chirps_emitted_on_new_ingests": chirps_ok,
        "scenarios": results,
    }


def run_part_c_plumber_and_memory() -> dict[str, Any]:
    print("[Part C] Sealing multi-source topological memory via Russian-Doll Aureon Plumber...", flush=True)
    mem = _http_json(f"{HARNESS_URL}/api/knowledge/memory?limit=100", timeout=20.0)
    seal = _http_json(
        f"{HARNESS_URL}/api/knowledge/seal",
        {"coherence_gamma": 0.962, "temporal_counter": int(time.time()), "probe_fail_closed": True},
        timeout=60.0,
    )
    low_g = seal.get("fail_closed_low_gamma_probe") or {}
    return {
        "active_simplices": int((mem.get("stats") or {}).get("active_simplices") or 0),
        "anchors_used": int((mem.get("stats") or {}).get("anchors_used") or 0),
        "plumber_seal_ok": bool(seal.get("ok")),
        "plumber_restored_simplices": int((seal.get("restored_stats") or {}).get("active_simplices") or 0),
        "plumber_low_gamma_quarantined": (low_g.get("ok") is False) and bool(low_g.get("quarantine")),
    }


def main() -> int:
    started = time.perf_counter()
    print("=== AUREON-OS UNIVERSAL OPEN-SOURCE API & WEBSOCKET BENCHMARK ===", flush=True)
    part_a = run_part_a_live_websockets()
    part_b = run_part_b_omniscient_domains()
    part_c = run_part_c_plumber_and_memory()

    report = {
        "schema": "aureon.universal_open_source_ingestion_benchmark.v1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_total_s": round(time.perf_counter() - started, 2),
        "governance": {
            "orders": 0,
            "observation_only": True,
            "external_cloud_llms": 0,
            "zero_api_key_open_sources": True,
            "local_development_only": True,
            "production_release": False,
        },
        "part_a_live_websockets": part_a,
        "part_b_omniscient_domains": part_b,
        "part_c_plumber_enclave": part_c,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved receipt: {REPORT_PATH}", flush=True)
    print(
        f"SUMMARY: Streams={part_a['streams_with_live_frames']}/{part_a['streams_total']} live "
        f"(catalog={part_a['total_catalog_providers']} providers) | "
        f"Domains Raw7B={part_b['raw_7b_passed']}/{part_b['total']} -> AureonOS={part_b['aureon_os_passed']}/{part_b['total']} | "
        f"Plumber={part_c['plumber_seal_ok']} (restored={part_c['plumber_restored_simplices']}/{part_c['active_simplices']}, lowGammaQ={part_c['plumber_low_gamma_quarantined']})",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
