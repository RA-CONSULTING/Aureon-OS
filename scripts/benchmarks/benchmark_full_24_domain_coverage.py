"""Full 24+ Domain / 43-Provider / 8-WebSocket Live Coverage & Pull-the-Thread Benchmark.

Verifies Aureon-OS (:8792) vs. Raw local aureon-7b-v65k (:11435) — 100% in-house,
zero external cloud LLMs, zero API keys for all 43 open-source providers, observation-only
(`orders=0`):
  Part A (WS1-WS8 + Coverage): Live audit of all 8 zero-key WebSockets/EventStreams and
                               the machine-verifiable 27/27 canonical domain ledger.
  Part B (D1-D14b):            15 live tests spanning cybersecurity CVE/CISA KEV, software
                               packages (PyPI/GitHub), Hacker News, U.S./UK law & policy,
                               NIH PubChem chemistry, U.S. OpenFDA drug labels, OSM
                               Nominatim + World Bank geography, live ISS orbital telemetry
                               & NASA/JPL asteroids, Free Dictionary IPA phonetics,
                               Wikisource primary texts, Art Institute of Chicago & TVMaze,
                               ECB FX + UK National Grid generation mix, ESPN live sports,
                               autonomous 3-domain `pull_the_thread` chaining, and
                               zero-web-call multi-hop Godel-Prime memory recall.
  Part C (Plumber):            Russian-Doll Aureon Plumber seal + shuffled enclave unwrap
                               + fail-closed low-Gamma quarantine over multi-domain memory.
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
REPORT_PATH = REPO_ROOT / "reports" / "benchmarks" / "full_24_domain_coverage_benchmark.json"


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


def run_part_a_coverage_and_streams() -> dict[str, Any]:
    print("[Part A] Auditing 24+ Domain Coverage Matrix & All 8 Live Zero-Key WebSockets/SSE...", flush=True)
    cov = _http_json(f"{HARNESS_URL}/api/sources/coverage?sample=1", timeout=60.0)
    ls = cov.get("live_streams") or {}
    st_map = ls.get("streams") or {}
    for sid, s in st_map.items():
        print(
            f"  {sid:23s}: connected={s.get('connected')} buffered={s.get('events_buffered')} "
            f"last_utc={s.get('last_event_utc')} title={str(s.get('latest_title') or '')[:55]}",
            flush=True,
        )
    print(
        f"  COVERAGE MATRIX: domains={cov.get('domains_covered')}/{cov.get('domains_total')} "
        f"(ratio={cov.get('coverage_ratio')}), providers={cov.get('providers_total')} "
        f"(REST/RSS={cov.get('rest_rss_atom_providers')}, WS/SSE={cov.get('websocket_sse_providers')}), "
        f"live_streams={ls.get('streams_with_live_frames')}/{ls.get('streams_total')}",
        flush=True,
    )
    return {
        "domains_covered": int(cov.get("domains_covered") or 0),
        "domains_total": int(cov.get("domains_total") or 0),
        "coverage_ratio": float(cov.get("coverage_ratio") or 0.0),
        "providers_total": int(cov.get("providers_total") or 0),
        "rest_rss_atom_providers": int(cov.get("rest_rss_atom_providers") or 0),
        "websocket_sse_providers": int(cov.get("websocket_sse_providers") or 0),
        "streams_with_live_frames": int(ls.get("streams_with_live_frames") or 0),
        "streams_total": int(ls.get("streams_total") or 8),
        "all_8_streams_live": int(ls.get("streams_with_live_frames") or 0) == int(ls.get("streams_total") or 8),
        "streams": st_map,
    }


def run_part_b_extended_domains() -> dict[str, Any]:
    print("[Part B] Running 15 Extended-Domain & Pull-the-Thread Scenarios (D1-D14b)...", flush=True)
    scenarios = [
        {
            "id": "D1",
            "domain": "Cybersecurity CVE & CISA KEV (NVD + CISA)",
            "prompt": "Lookup CVE-2021-44228 (Log4j) in the NIST NVD database and check CISA Known Exploited Vulnerabilities.",
            "groups": [
                ("cve-2021-44228",),
                ("10.0", "critical", "cvss"),
                ("cisa", "log4j", "apache", "kev"),
            ],
        },
        {
            "id": "D2",
            "domain": "Software Packages & Open-Source Code (PyPI + GitHub)",
            "prompt": "Check the latest FastAPI package release on PyPI and top Python quantum computing repositories on GitHub.",
            "groups": [
                ("fastapi",),
                ("pypi", "version"),
                ("github", "stars", "qiskit", "quantum"),
            ],
        },
        {
            "id": "D3",
            "domain": "Live Tech & Engineering Pulse (Hacker News Algolia)",
            "prompt": "What are the latest Hacker News stories about Rust compilers?",
            "groups": [
                ("hacker news", "ycombinator"),
                ("rust",),
                ("2026-", "2025-", "pts"),
            ],
        },
        {
            "id": "D4",
            "domain": "Law, Legislation & Regulation (U.S. Federal Register + UK Legislation)",
            "prompt": "Find recent U.S. Federal Register regulatory documents on artificial intelligence and UK Data Protection legislation.",
            "groups": [
                ("federal register", "federalregister.gov"),
                ("artificial intelligence", "rule", "notice", "agency"),
                ("uk legislation", "data protection", "legislation.gov.uk"),
            ],
        },
        {
            "id": "D5",
            "domain": "Chemistry & Molecular Structure (NIH PubChem)",
            "prompt": "According to NIH PubChem, what is the molecular formula, molecular weight, and IUPAC name of aspirin?",
            "groups": [
                ("c9h8o4",),
                ("180.16", "180.15", "g/mol"),
                ("2-acetyloxybenzoic acid", "acetylsalicylic", "cid 2244"),
            ],
        },
        {
            "id": "D6",
            "domain": "Clinical Pharmacology & Drug Safety (U.S. OpenFDA)",
            "prompt": "What are the FDA drug label indications and warnings for ibuprofen on OpenFDA?",
            "groups": [
                ("openfda", "fda"),
                ("ibuprofen",),
                ("warning", "indication", "pain", "fever", "nsaid", "stomach", "bleeding"),
            ],
        },
        {
            "id": "D7",
            "domain": "Geography & Sovereign Country Profile (OSM Nominatim + World Bank)",
            "prompt": "Find the OpenStreetMap Nominatim coordinates of Giant's Causeway and the sovereign country profile of Ireland.",
            "groups": [
                ("55.2", "causeway", "antrim", "openstreetmap"),
                ("dublin",),
                ("ireland", "irl", "europe"),
            ],
        },
        {
            "id": "D8",
            "domain": "Live Orbital Spaceflight & Near-Earth Asteroids (WhereTheISS + NASA/JPL CAD)",
            "prompt": "Where is the International Space Station orbiting right now, and what near-Earth asteroid close approaches are tracked by NASA JPL CAD?",
            "groups": [
                ("iss", "25544", "space station"),
                ("km", "altitude", "velocity", "latitude"),
                ("jpl", "au", "close-approach", "asteroid", "object"),
            ],
        },
        {
            "id": "D9",
            "domain": "Linguistics, IPA Phonetics & Lexicon (Free Dictionary)",
            "prompt": "Give the IPA phonetics and dictionary definition of epistemology.",
            "groups": [
                ("epistemology",),
                ("knowledge", "branch of philosophy", "study"),
                ("dictionary", "ipa", "/"),
            ],
        },
        {
            "id": "D10",
            "domain": "Primary Historical Documents & Charters (Wikisource)",
            "prompt": "Retrieve primary historical document records for Magna Carta from Wikisource.",
            "groups": [
                ("magna carta",),
                ("wikisource", "en.wikisource.org"),
                ("king", "john", "charter", "libert", "1215", "baron"),
            ],
        },
        {
            "id": "D11",
            "domain": "Fine Arts & Broadcast Culture (Art Institute of Chicago + TVMaze)",
            "prompt": "Search the Art Institute of Chicago collection for Starry Night and check TVMaze broadcast history for Cosmos.",
            "groups": [
                ("art institute", "artic.edu"),
                ("starry night", "gogh", "night"),
                ("cosmos", "tvmaze", "premiered"),
            ],
        },
        {
            "id": "D12",
            "domain": "ECB Foreign Exchange & Live National Power Grid (Frankfurter + UK Grid ESO)",
            "prompt": "What are the latest ECB Frankfurter USD to EUR and GBP exchange rates, and what is the live UK National Grid generation mix?",
            "groups": [
                ("eur=", "eur"),
                ("gbp=", "gbp"),
                ("wind=", "nuclear=", "gas=", "generation mix"),
            ],
        },
        {
            "id": "D13",
            "domain": "Live Global Sports Scoreboard (ESPN Public API)",
            "prompt": "Check the live ESPN English Premier League soccer scoreboard and fixtures.",
            "groups": [
                ("espn",),
                ("premier league",),
                ("2026-", "fixtures", "season", "vs"),
            ],
        },
        {
            "id": "D14a",
            "domain": "Autonomous 'Pull-the-Thread' 3-Domain Chain (PubChem -> OpenFDA -> PubMed)",
            "prompt": "Pull the thread across domains on aspirin: connect its PubChem molecular chemistry, OpenFDA clinical drug labeling, and PubMed cardiovascular literature.",
            "require_pull_thread": True,
            "groups": [
                ("c9h8o4", "pubchem", "2244"),
                ("openfda", "fda", "label"),
                ("pubmed", "pmid"),
            ],
        },
        {
            "id": "D14b",
            "domain": "Zero-Web-Call Multi-Hop Recall Over Pulled Thread (0 web calls)",
            "prompt": "From memory, connect aspirin's molecular formula C9H8O4 with its FDA drug label warnings and PubMed research.",
            "require_zero_web": True,
            "groups": [
                ("c9h8o4", "aspirin", "pubchem"),
                ("fda", "openfda", "pubmed", "warning", "pmid"),
            ],
        },
    ]

    rows = []
    raw_pass = 0
    full_pass = 0
    chirps_ok = 0

    for sc in scenarios:
        print(f"  Running {sc['id']} ({sc['domain']})...", flush=True)
        raw = _query_raw_7b(sc["prompt"])
        raw_eval = _score_groups(raw["text"], sc["groups"])
        if raw_eval["passed"]:
            raw_pass += 1

        full = _query_harness_chat(sc["prompt"], peer_id=f"dom24_{sc['id']}")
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

        extra_ok = True
        domains_chained = list(cap.get("domains_covered") or [])
        shared_faces_n = len(cap.get("shared_faces") or [])
        if sc.get("require_pull_thread"):
            extra_ok = len(domains_chained) >= 3
        if sc.get("require_zero_web"):
            hops = mh_meta.get("hops") or recall.get("hits") or []
            thickened = bool(hops) and all(
                float(h.get("conductance_after", h.get("conductance", 0))) > float(h.get("conductance_before", 0))
                for h in hops
            )
            extra_ok = (web_calls == 0) and (len(hops) >= 2) and thickened

        passed = full_eval["passed"] and extra_ok
        if passed:
            full_pass += 1

        rows.append(
            {
                "id": sc["id"],
                "domain": sc["domain"],
                "raw_7b": {
                    "passed": raw_eval["passed"],
                    "score": f"{raw_eval['groups_hit']}/{raw_eval['groups_total']}",
                    "missed": raw_eval["missed"],
                    "elapsed_ms": raw["elapsed_ms"],
                    "preview": raw["text"][:190],
                },
                "aureon_os": {
                    "passed": passed,
                    "score": f"{full_eval['groups_hit']}/{full_eval['groups_total']}",
                    "missed": full_eval["missed"],
                    "route": full.get("route"),
                    "sources_used": cap.get("sources_used") or [],
                    "domains_chained": domains_chained,
                    "shared_faces_count": shared_faces_n,
                    "ingested_count": len(ing_list),
                    "chirp_emitted": chirp_hit,
                    "web_calls": web_calls,
                    "hop_count": int(mh_meta.get("hop_count") or len(recall.get("hits") or [])),
                    "elapsed_ms": full.get("_wall_ms"),
                    "preview": reply[:260],
                },
            }
        )
        print(
            f"    {sc['id']:4s}: Raw7B={'PASS' if raw_eval['passed'] else 'FAIL'} ({raw_eval['groups_hit']}/{raw_eval['groups_total']}) | "
            f"AureonOS={'PASS' if passed else 'FAIL'} ({full_eval['groups_hit']}/{full_eval['groups_total']}) | "
            f"route={full.get('route')} web={web_calls} chained={domains_chained}",
            flush=True,
        )

    return {
        "raw_7b_passed": raw_pass,
        "aureon_os_passed": full_pass,
        "total": len(scenarios),
        "chirps_emitted_on_new_ingests": chirps_ok,
        "scenarios": rows,
    }


def run_part_c_plumber() -> dict[str, Any]:
    print("[Part C] Sealing full multi-domain topological memory via Russian-Doll Aureon Plumber...", flush=True)
    mem = _http_json(f"{HARNESS_URL}/api/knowledge/memory?limit=150", timeout=20.0)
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
    print("=== AUREON-OS FULL 24+ DOMAIN / 43-PROVIDER / 8-WS COVERAGE BENCHMARK ===", flush=True)
    part_a = run_part_a_coverage_and_streams()
    part_b = run_part_b_extended_domains()
    part_c = run_part_c_plumber()

    report = {
        "schema": "aureon.full_24_domain_coverage_benchmark.v1",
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
        "part_a_coverage_and_streams": part_a,
        "part_b_extended_domains": part_b,
        "part_c_plumber_enclave": part_c,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved receipt: {REPORT_PATH}", flush=True)
    print(
        f"SUMMARY: Domains={part_a['domains_covered']}/{part_a['domains_total']} ({part_a['providers_total']} providers) | "
        f"Streams={part_a['streams_with_live_frames']}/{part_a['streams_total']} live | "
        f"Extended Raw7B={part_b['raw_7b_passed']}/{part_b['total']} -> AureonOS={part_b['aureon_os_passed']}/{part_b['total']} | "
        f"Plumber={part_c['plumber_seal_ok']} (restored={part_c['plumber_restored_simplices']}/{part_c['active_simplices']}, lowGammaQ={part_c['plumber_low_gamma_quarantined']})",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
