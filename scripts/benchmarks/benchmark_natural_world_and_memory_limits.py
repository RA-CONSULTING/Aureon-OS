"""5-Stage Live Natural-World & On-The-Fly Memory/Reasoning Limits Benchmark.

Evaluates Aureon-OS + local aureon-7b-v65k (100% in-house, zero external cloud LLMs,
observation-only orders=0) across:
  Stage 1 (NW1-NW8): Raw 7B (:11435) vs. Full Aureon-OS (:8792) across 8 unseen
                     natural-world domains (ecology, quantum biology, deep-sea
                     chemosynthesis, marine symbiosis, trophic cascades, C3/C4/CAM
                     photosynthesis, GBIF taxonomy, live NASA EONET v3).
  Stage 2 (Scale):   40 real Layer 01 distractor simplices streamed via /api/knowledge/stream
                     to bury NW1-NW8 40+ turns deep (50+ active simplices).
  Stage 3 (MH1-MH3): Zero-web-call (web_calls=0) 2-hop and 3-hop cross-ecosystem
                     synthesis over buried memories with Physarum conductance thickening.
  Stage 4 (Persist): Atomic disk snapshot verification, 50+-simplex Russian-Doll
                     Aureon Plumber seal/unwrap + fail-closed low-Gamma quarantine,
                     and controlled Physarum selective forgetting vs. reinforced survival.
  Stage 5 (Limits):  Empirical scaling limits (10 -> 1,000 simplices latency & size,
                     uint64 vs. big-int LCM hop transition, 3,512-anchor chart cap,
                     unreinforced pruning horizon, and live 7B multi-hop saturation
                     at 2, 3, 4, and 6 hops).
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

RAW_7B_URL = "http://127.0.0.1:11435/v1/chat/completions"
HARNESS_URL = "http://127.0.0.1:8792"
SNAPSHOT_PATH = REPO_ROOT / "state" / "live_topological_world_memory.json"
REPORT_PATH = REPO_ROOT / "reports" / "benchmarks" / "natural_world_and_memory_limits_benchmark.json"


def _http_json(url: str, payload: dict[str, Any] | None = None, timeout: float = 120.0) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _query_raw_7b(prompt: str, *, system: str | None = None, max_tokens: int = 180) -> dict[str, Any]:
    t0 = time.perf_counter()
    msgs = []
    if system:
        msgs.append({"role": "system", "content": system})
    msgs.append({"role": "user", "content": prompt})
    body = {
        "model": "aureon-7b-v65k",
        "messages": msgs,
        "temperature": 0.0,
        "max_tokens": max_tokens,
    }
    doc = _http_json(RAW_7B_URL, body, timeout=120.0)
    txt = str((((doc.get("choices") or [{}])[0]).get("message") or {}).get("content") or "").strip()
    return {"text": txt, "elapsed_ms": int((time.perf_counter() - t0) * 1000)}


def _query_harness_chat(prompt: str, *, peer_id: str = "natural_world_bench") -> dict[str, Any]:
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


def _live_eonet_keywords() -> list[str]:
    try:
        doc = _http_json("https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=6", timeout=20.0)
        kws: list[str] = []
        for ev in (doc.get("events") or [])[:6]:
            title = str(ev.get("title") or "").strip()
            if title:
                kws.append(title.lower())
                for tok in title.split():
                    clean = tok.strip(" ,.-()[]").lower()
                    if len(clean) >= 4 and clean not in {"wildfire", "event", "north", "south", "east", "west", "fire"}:
                        kws.append(clean)
        return list(dict.fromkeys(kws)) or ["eonet"]
    except Exception:
        return ["eonet"]


DISTRACTOR_TOPICS: list[str] = [
    "Tardigrade",
    "Bioluminescence",
    "Animal echolocation",
    "Monarch butterfly migration",
    "Plate tectonics",
    "Thermohaline circulation",
    "Nitrogen cycle",
    "Carbon cycle",
    "Photosystem II",
    "ATP synthase",
    "Lambda phage",
    "CRISPR",
    "Extremophile",
    "Permafrost",
    "Mangrove forest",
    "Kelp forest",
    "Peat",
    "Lichen",
    "Pollination",
    "Metamorphosis",
    "Hibernation",
    "Symbiogenesis",
    "Mitochondrion",
    "Chloroplast",
    "Telomere",
    "Epigenetics",
    "Circadian rhythm",
    "Axolotl",
    "Octopus",
    "Waggle dance",
    "Leafcutter ant",
    "Termite",
    "Beaver",
    "Whale fall",
    "Sargasso Sea",
    "Mariana Trench",
    "Amazon rainforest",
    "Boreal forest of Canada",
    "Savanna",
    "Estuary",
    "Coral reef",
    "Nitrogen fixation",
    "Biogeochemical cycle",
]


def run_stage1_natural_world() -> dict[str, Any]:
    eonet_kws = _live_eonet_keywords()
    scenarios = [
        {
            "id": "NW1",
            "domain": "Forest Mycorrhizal Network (Wood Wide Web)",
            "prompt": "Explain how mycorrhizal fungal networks (the Wood Wide Web) exchange carbon, phosphorus, and nitrogen between forest trees.",
            "groups": [
                ("mycorrhiz", "fungi", "fungal", "hyphae"),
                ("carbon", "sugar", "photosynth"),
                ("phosphorus", "nitrogen", "nutrient", "mineral"),
            ],
        },
        {
            "id": "NW2",
            "domain": "Physarum polycephalum + Live GBIF Taxonomy",
            "prompt": "How does the slime mold Physarum polycephalum solve shortest-path mazes via tubular conductance adaptation, and what is its GBIF taxonomic classification?",
            "groups": [
                ("physarum", "polycephalum"),
                ("protozoa", "mycetozoa", "3214606", "gbif"),
                ("plasmodium", "slime mold", "maze", "network", "tube", "tubular"),
            ],
        },
        {
            "id": "NW3",
            "domain": "Avian Quantum Cryptochrome Magnetoreception",
            "prompt": "How does the radical-pair mechanism in retinal cryptochrome proteins allow migratory birds to sense Earth's magnetic field (magnetoreception)?",
            "groups": [
                ("cryptochrome",),
                ("radical", "spin", "entangl", "quantum"),
                ("magnetic", "magnetoreception", "compass", "inclination"),
            ],
        },
        {
            "id": "NW4",
            "domain": "Hydrothermal Vent Hydrogen Sulfide Chemosynthesis",
            "prompt": "How do deep-sea hydrothermal vent ecosystems sustain giant tube worms via hydrogen sulfide chemosynthesis without sunlight?",
            "groups": [
                ("hydrothermal", "vent"),
                ("chemosynth",),
                ("sulfide", "sulphide", "bacteria", "symbiont", "symbio"),
            ],
        },
        {
            "id": "NW5",
            "domain": "Coral-Zooxanthellae Symbiosis & Bleaching",
            "prompt": "Why does ocean warming cause coral bleaching, and what role do symbiotic zooxanthellae dinoflagellates play?",
            "groups": [
                ("zooxanthell", "dinoflagell", "algae", "symbiodin"),
                ("bleach", "expel", "loss"),
                ("coral", "warm", "temperature", "thermal", "stress"),
            ],
        },
        {
            "id": "NW6",
            "domain": "Keystone Predators & Trophic Cascades",
            "prompt": "What is a trophic cascade in ecology, and how can removing a keystone predator reshape an entire ecosystem?",
            "groups": [
                ("trophic", "cascade"),
                ("keystone", "predator"),
                ("herbivore", "prey", "ecosystem", "food web", "vegetation", "population"),
            ],
        },
        {
            "id": "NW7",
            "domain": "C3 vs C4 vs CAM RuBisCO & Arid Photosynthesis",
            "prompt": "Why do C4 and CAM plants outperform C3 plants in hot arid climates regarding RuBisCO photorespiration and carbon fixation?",
            "groups": [
                ("c4", "cam", "crassulacean"),
                ("rubisco", "photorespir", "oxygen", "carbon"),
                ("stomata", "water", "arid", "night", "spatial", "bundle", "malate", "mesophyll"),
            ],
        },
        {
            "id": "NW8",
            "domain": "Live NASA EONET v3 Active Earth Natural Events",
            "prompt": "What active natural events are currently being tracked right now by NASA EONET?",
            "groups": [
                ("eonet", "nasa"),
                tuple(eonet_kws[:12]),
            ],
        },
    ]

    results = []
    raw_pass = 0
    full_pass = 0
    chirps_ok = 0

    for sc in scenarios:
        print(f"[Stage 1] Running {sc['id']} ({sc['domain']})...", flush=True)
        raw = _query_raw_7b(sc["prompt"])
        raw_eval = _score_groups(raw["text"], sc["groups"])
        if raw_eval["passed"]:
            raw_pass += 1

        full = _query_harness_chat(sc["prompt"], peer_id=f"nw_{sc['id']}")
        reply = str(full.get("reply") or "")
        full_eval = _score_groups(reply, sc["groups"])
        if full_eval["passed"]:
            full_pass += 1

        cap = full.get("knowledge_capture") or {}
        ing_list = cap.get("ingested") or []
        chirp_hit = any(bool((x.get("fold") or {}).get("chirp_emitted")) for x in ing_list)
        if chirp_hit:
            chirps_ok += 1

        results.append(
            {
                "id": sc["id"],
                "domain": sc["domain"],
                "prompt": sc["prompt"],
                "raw_7b": {
                    "passed": raw_eval["passed"],
                    "score": f"{raw_eval['groups_hit']}/{raw_eval['groups_total']}",
                    "missed": raw_eval["missed"],
                    "elapsed_ms": raw["elapsed_ms"],
                    "preview": raw["text"][:220],
                },
                "aureon_os": {
                    "passed": full_eval["passed"],
                    "score": f"{full_eval['groups_hit']}/{full_eval['groups_total']}",
                    "missed": full_eval["missed"],
                    "route": full.get("route"),
                    "elapsed_ms": full.get("_wall_ms"),
                    "ingested_count": len(ing_list),
                    "chirp_emitted": chirp_hit,
                    "godel_ids": [x.get("godel_id") for x in ing_list],
                    "conductances": [x.get("conductance") for x in ing_list],
                    "five_w_verdict": ((full.get("metacognitive_reasoning") or {}).get("five_w_reflection") or {}).get("verdict"),
                    "preview": reply[:260],
                },
            }
        )
        print(
            f"  {sc['id']}: Raw7B={'PASS' if raw_eval['passed'] else 'FAIL'} ({raw_eval['groups_hit']}/{raw_eval['groups_total']}) | "
            f"AureonOS={'PASS' if full_eval['passed'] else 'FAIL'} ({full_eval['groups_hit']}/{full_eval['groups_total']}) | "
            f"route={full.get('route')} chirp={chirp_hit}",
            flush=True,
        )

    return {
        "raw_7b_passed": raw_pass,
        "aureon_os_passed": full_pass,
        "total": len(scenarios),
        "chirps_emitted": chirps_ok,
        "scenarios": results,
    }


def run_stage2_distractor_stress() -> dict[str, Any]:
    print(f"[Stage 2] Streaming {len(DISTRACTOR_TOPICS)} real Layer 01 distractor simplices...", flush=True)
    before_mem = _http_json(f"{HARNESS_URL}/api/knowledge/memory?limit=200")
    before_simplices = {int(s["godel_id"]): float(s["conductance"]) for s in before_mem.get("simplices") or []}

    t0 = time.perf_counter()
    ingested_distractors = 0
    failed_topics = []
    for idx, topic in enumerate(DISTRACTOR_TOPICS, 1):
        try:
            res = _http_json(
                f"{HARNESS_URL}/api/knowledge/stream",
                {"query": topic, "sources": ["wikipedia"], "max_results": 1},
                timeout=30.0,
            )
            if res.get("ok") and int(res.get("ingested_count") or 0) > 0:
                ingested_distractors += int(res["ingested_count"])
            else:
                failed_topics.append(topic)
        except Exception:
            failed_topics.append(topic)
        if idx % 10 == 0:
            print(f"  Streamed {idx}/{len(DISTRACTOR_TOPICS)} distractors (ingested={ingested_distractors})...", flush=True)

    elapsed_s = round(time.perf_counter() - t0, 2)
    after_mem = _http_json(f"{HARNESS_URL}/api/knowledge/memory?limit=200")
    after_map = {int(s["godel_id"]): float(s["conductance"]) for s in after_mem.get("simplices") or []}
    survived_nw = sum(1 for gid in before_simplices if gid in after_map)
    decay_ratios = [
        round(after_map[gid] / max(before_simplices[gid], 1e-9), 4)
        for gid in before_simplices
        if gid in after_map
    ]
    print(
        f"  Stage 2 complete: active_simplices={after_mem['stats']['active_simplices']}, "
        f"anchors={after_mem['stats']['anchors_used']}/{after_mem['stats']['anchor_capacity']}, "
        f"NW_survived={survived_nw}/{len(before_simplices)}, elapsed={elapsed_s}s",
        flush=True,
    )
    return {
        "distractors_requested": len(DISTRACTOR_TOPICS),
        "distractors_ingested": ingested_distractors,
        "failed_topics": failed_topics,
        "elapsed_s": elapsed_s,
        "simplices_before": len(before_simplices),
        "simplices_after": int(after_mem["stats"]["active_simplices"]),
        "anchors_used": int(after_mem["stats"]["anchors_used"]),
        "anchor_capacity": int(after_mem["stats"]["anchor_capacity"]),
        "nw_simplices_survived": survived_nw,
        "nw_simplices_total": len(before_simplices),
        "mean_conductance_retention_ratio": round(sum(decay_ratios) / max(len(decay_ratios), 1), 4),
    }


def run_stage3_multihop_buried_memory() -> dict[str, Any]:
    print("[Stage 3] Testing Zero-Web-Call Multi-Hop Synthesis over 40+-turn buried memories...", flush=True)
    mh_cases = [
        {
            "id": "MH1",
            "hops_required": 2,
            "prompt": "From memory, compare the mutualistic symbiosis in mycorrhizal fungal networks with coral zooxanthellae bleaching.",
            "groups": [
                ("mycorrhiz", "fungi", "fungal", "hyphae"),
                ("coral", "zooxanthell", "bleach", "dinoflagell"),
            ],
        },
        {
            "id": "MH2",
            "hops_required": 2,
            "prompt": "Compare how C4 and CAM plants fix carbon using RuBisCO versus how deep-sea hydrothermal vent bacteria drive chemosynthesis using hydrogen sulfide, using what you learned earlier.",
            "groups": [
                ("c4", "cam", "crassulacean", "rubisco", "photorespir"),
                ("hydrothermal", "chemosynth", "sulfide", "vent"),
            ],
        },
        {
            "id": "MH3",
            "hops_required": 3,
            "prompt": "Synthesize from memory the mechanisms across all three natural systems we studied: Physarum polycephalum tubular maze networks, mycorrhizal forest networks, and avian cryptochrome magnetoreception.",
            "groups": [
                ("physarum", "polycephalum", "slime mold", "plasmodium"),
                ("mycorrhiz", "fungi", "fungal", "hyphae"),
                ("cryptochrome", "magnetoreception", "magnetic", "radical"),
            ],
        },
    ]

    rows = []
    passed = 0
    zero_web_count = 0
    thickened_count = 0

    for c in mh_cases:
        resp = _query_harness_chat(c["prompt"], peer_id=f"mh_{c['id']}")
        reply = str(resp.get("reply") or "")
        ev = _score_groups(reply, c["groups"])
        recall = resp.get("world_memory_recall") or {}
        mr = resp.get("metacognitive_reasoning") or {}
        mh_meta = mr.get("multihop_memory") or {}
        web_calls = int(mr.get("web_fetches") if mr else recall.get("web_calls", 99))
        hops = mh_meta.get("hops") or recall.get("hits") or []
        hop_count = len(hops)
        all_thickened = bool(hops) and all(
            float(h.get("conductance_after", h.get("conductance", 0))) > float(h.get("conductance_before", 0))
            for h in hops
        )
        ok = ev["passed"] and web_calls == 0 and hop_count >= c["hops_required"] and all_thickened
        if ok:
            passed += 1
        if web_calls == 0:
            zero_web_count += 1
        if all_thickened:
            thickened_count += 1

        rows.append(
            {
                "id": c["id"],
                "passed": ok,
                "content_score": f"{ev['groups_hit']}/{ev['groups_total']}",
                "missed": ev["missed"],
                "web_calls": web_calls,
                "hop_count": hop_count,
                "hops_required": c["hops_required"],
                "all_hops_thickened": all_thickened,
                "joint_lcm_int_bits": mh_meta.get("joint_lcm_int_bits"),
                "fits_uint64_register": mh_meta.get("fits_uint64_register"),
                "route": resp.get("route"),
                "five_w_verdict": (mr.get("five_w_reflection") or {}).get("verdict"),
                "elapsed_ms": resp.get("_wall_ms"),
                "hop_details": [
                    {
                        "title": h.get("title"),
                        "godel_id": h.get("godel_id"),
                        "D_before": h.get("conductance_before"),
                        "D_after": h.get("conductance_after", h.get("conductance")),
                        "covered_anchors": h.get("covered_anchors"),
                    }
                    for h in hops
                ],
                "preview": reply[:320],
            }
        )
        print(
            f"  {c['id']}: {'PASS' if ok else 'FAIL'} | hops={hop_count}/{c['hops_required']} | "
            f"web_calls={web_calls} | thickened={all_thickened} | lcm_bits={mh_meta.get('joint_lcm_int_bits')} "
            f"(u64={mh_meta.get('fits_uint64_register')})",
            flush=True,
        )

    return {
        "passed": passed,
        "total": len(mh_cases),
        "zero_web_call_passed": zero_web_count,
        "all_hops_thickened_passed": thickened_count,
        "cases": rows,
    }


def run_stage4_persistence_plumber_and_forgetting() -> dict[str, Any]:
    print("[Stage 4] Auditing disk persistence, 50+-simplex Russian-Doll Plumber seal, and selective forgetting...", flush=True)
    from aureon.intelligence.live_knowledge_streamer import LiveTopologicalWorldMemory

    # 4A. Disk snapshot verification
    disk_exists = SNAPSHOT_PATH.exists()
    disk_bytes = SNAPSHOT_PATH.stat().st_size if disk_exists else 0
    reloaded_simplices = 0
    if disk_exists:
        probe_mem = LiveTopologicalWorldMemory(persist_path=SNAPSHOT_PATH)
        reloaded_simplices = int(probe_mem.stats()["active_simplices"])

    # 4B. 50+-simplex Russian-Doll Aureon Plumber seal + shuffled enclave unwrap + low-Gamma quarantine
    seal_res = _http_json(
        f"{HARNESS_URL}/api/knowledge/seal",
        {"coherence_gamma": 0.962, "temporal_counter": int(time.time()), "probe_fail_closed": True},
        timeout=60.0,
    )
    seal_ok = bool(seal_res.get("ok"))
    restored_n = int((seal_res.get("restored_stats") or {}).get("active_simplices") or 0)
    low_g_probe = seal_res.get("fail_closed_low_gamma_probe") or {}
    low_g_quarantined = (low_g_probe.get("ok") is False) and bool(low_g_probe.get("quarantine"))

    # 4C. Controlled selective Physarum forgetting vs. reinforced survival
    pre_mem = _http_json(f"{HARNESS_URL}/api/knowledge/memory?limit=200")
    pre_list = pre_mem.get("simplices") or []
    # Reinforce core natural-world simplices twice before applying a controlled decay wave
    # so reinforced memories (D > 1.0) survive cleanly while unreinforced distractors (D ~ 0.45) prune below 0.05.
    for _ in range(2):
        _http_json(
            f"{HARNESS_URL}/api/knowledge/multihop",
            {
                "query": "mycorrhizal fungal coral zooxanthellae hydrothermal chemosynthesis physarum cryptochrome magnetoreception rubisco",
                "max_hops": 8,
                "reinforce": True,
                "flux": 1.45,
                "dt": 0.40,
            },
            timeout=30.0,
        )
    decay_res = _http_json(
        f"{HARNESS_URL}/api/knowledge/decay",
        {"steps": 12, "dt": 1.0, "decay": 0.20},
        timeout=30.0,
    )
    post_mem = _http_json(f"{HARNESS_URL}/api/knowledge/memory?limit=200")
    survivor_titles = [str(s.get("title") or "") for s in post_mem.get("simplices") or []]
    core_keywords = ("mycorrhiz", "coral", "zooxanthell", "hydrothermal", "chemosynth", "physarum", "cryptochrome", "magnetoreception", "c4", "crassulacean")
    core_survivors = [t for t in survivor_titles if any(k in t.lower() for k in core_keywords)]

    print(
        f"  Stage 4 complete: disk={disk_bytes}B ({reloaded_simplices} simplices) | "
        f"plumber_seal={seal_ok} restored={restored_n} low_gamma_quarantined={low_g_quarantined} | "
        f"decay pruned={decay_res.get('pruned')} remaining={decay_res.get('remaining')} core_survivors={len(core_survivors)}",
        flush=True,
    )
    return {
        "disk_snapshot_exists": disk_exists,
        "disk_snapshot_bytes": disk_bytes,
        "disk_reloaded_simplices": reloaded_simplices,
        "plumber_seal_ok": seal_ok,
        "plumber_restored_simplices": restored_n,
        "plumber_low_gamma_quarantined": low_g_quarantined,
        "simplices_before_decay": len(pre_list),
        "decay_pruned": int(decay_res.get("pruned") or 0),
        "simplices_after_decay": int(decay_res.get("remaining") or 0),
        "core_reinforced_survivors_count": len(core_survivors),
        "core_reinforced_survivors": core_survivors[:10],
    }


def run_stage5_empirical_limits() -> dict[str, Any]:
    print("[Stage 5] Profiling empirical scaling, bit-width, pruning horizon, and 7B multi-hop saturation...", flush=True)
    from aureon.core.gpnc_prime_compression import GodelPrimeSimplicialIndex
    from aureon.intelligence.live_knowledge_streamer import LiveTopologicalWorldMemory

    # 5A. Substrate scaling (10 -> 1,000 simplices in an isolated ephemeral memory instance)
    scale_points = [10, 50, 100, 250, 500, 1000]
    scaling_rows = []
    iso_mem = LiveTopologicalWorldMemory(persist_path=None)
    ingested_so_far = 0
    for target_n in scale_points:
        while ingested_so_far < target_n:
            i = ingested_so_far
            rec = {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "scale_profile_layer01",
                "pinned_url": f"https://en.wikipedia.org/wiki/Biome_{i}",
                "title": f"Biomerealm{i} Ecosystem{i}",
                "snippet": f"Biomerealm{i} taxon{i} nutrientcycle{i} organism{i} ecological pathway.",
                "observedAt": "2026-12-29T15:00:00Z",
                "retrievedAt": "2026-12-29T15:00:01Z",
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
            # Direct fast anchor + simplex registration without emitting 1,000 ChirpBus frames
            with iso_mem._lock:
                ents = [f"biomerealm{i}", f"ecosystem{i}", f"taxon{i}", f"nutrientcycle{i}"]
                aids = [iso_mem._assign_anchor(e) for e in ents]
                gid = iso_mem.index.encode_simplex(aids)
                iso_mem.index.conductance[gid] = 0.72
                iso_mem.records_by_godel[gid] = {
                    **rec,
                    "godel_id": int(gid),
                    "entities": ents,
                    "anchor_ids": aids,
                    "conductance": 0.72,
                }
                iso_mem.entities_by_godel[gid] = tuple(ents)
                iso_mem.ingested_count += 1
            ingested_so_far += 1

        # Time single-hop and 3-hop queries averaged over 10 calls
        q1 = f"biomerealm{target_n // 2} taxon{target_n // 2}"
        t1 = time.perf_counter()
        for _ in range(10):
            iso_mem.query_world_memory(q1, top_k=3, reinforce_on_hit=False)
        single_ms = round(((time.perf_counter() - t1) / 10.0) * 1000.0, 3)

        q3 = f"biomerealm0 biomerealm{target_n // 2} biomerealm{target_n - 1}"
        t3 = time.perf_counter()
        mh_res = {}
        for _ in range(10):
            mh_res = iso_mem.query_multihop_world_memory(q3, max_hops=4, reinforce_on_hit=False)
        multihop_ms = round(((time.perf_counter() - t3) / 10.0) * 1000.0, 3)
        snap_kb = round(len(iso_mem.export_snapshot_bytes()) / 1024.0, 1)

        scaling_rows.append(
            {
                "simplices": target_n,
                "anchors_used": len(iso_mem.entity_to_anchor),
                "single_hop_ms": single_ms,
                "three_hop_ms": multihop_ms,
                "three_hop_found": int(mh_res.get("hop_count") or 0),
                "snapshot_kb": snap_kb,
            }
        )

    # 5B. Exact uint64 vs. big-int LCM transition across 1, 2, 3, 4, 6, 8 disjoint simplices
    lcm_transition = []
    for k_hops in (1, 2, 3, 4, 6, 8):
        q_k = " ".join(f"biomerealm{idx * 10}" for idx in range(k_hops))
        mh_k = iso_mem.query_multihop_world_memory(q_k, max_hops=k_hops, reinforce_on_hit=False)
        lcm_transition.append(
            {
                "hops": k_hops,
                "found": int(mh_k.get("hop_count") or 0),
                "joint_lcm_bits": int(mh_k.get("joint_lcm_int_bits") or 0),
                "fits_uint64_register": bool(mh_k.get("fits_uint64_register")),
                "query_ms": mh_k.get("elapsed_ms"),
            }
        )

    # 5C. Exact empirical unreinforced pruning horizon (decay=0.05, dt=0.25, prune_threshold=0.05)
    horizon_idx = GodelPrimeSimplicialIndex(n_anchors=64)
    g0 = horizon_idx.encode_simplex([0, 1, 2, 3])
    d_val = float(horizon_idx.physarum_step({g0: 1.5}, dt=0.25, gamma=1.80, decay=0.05)[g0])
    d_init = round(d_val, 6)
    steps_to_prune = 0
    while d_val >= 0.05 and steps_to_prune < 2000:
        d_val = float(horizon_idx.physarum_step({g0: 0.0}, dt=0.25, gamma=1.80, decay=0.05)[g0])
        steps_to_prune += 1

    # 5D. Live Local Aureon 7B Multi-Hop Saturation Probe (2, 3, 4, 6 hops — in-distribution ASSISTANT_SYSTEM!)
    from aureon.operator.sovereign_autonomous_cognition import query_aureon_7b

    hop_facts = [
        ("Mycorrhizal", "mycorrhiz", "Mycorrhizal fungi trade soil phosphorus and nitrogen to forest trees for photosynthetic carbon."),
        ("Physarum", "physarum", "Physarum polycephalum solves shortest-path mazes by thickening high-flux tubular plasmodium channels."),
        ("Cryptochrome", "cryptochrome", "Migratory birds sense geomagnetic inclination via quantum radical-pair spin states in retinal cryptochrome."),
        ("Hydrothermal", "sulfide", "Deep-sea hydrothermal vent Riftia tube worms rely on symbiotic bacteria oxidizing hydrogen sulfide via chemosynthesis."),
        ("Coral", "zooxanthell", "Ocean warming triggers coral bleaching by expelling photosynthetic zooxanthellae dinoflagellates."),
        ("C4/CAM", "rubisco", "C4 and CAM plants minimize RuBisCO photorespiration in hot arid climates by separating carbon fixation spatially or temporally."),
    ]
    llm_saturation = []
    for k in (2, 3, 4, 6):
        subset = hop_facts[:k]
        ev = " | ".join(f"{name}: {fact}" for name, _, fact in subset)
        names = ", ".join(name for name, _, _ in subset)
        prompt = f"Explain the biological mechanism of each of these {k} natural systems: {names}."
        out = query_aureon_7b(
            prompt,
            evidence_summary=ev,
            history=[],
            voice="natural",
            dialect="standard_plain",
            max_tokens=220,
            temperature=0.0,
        )
        txt = str(out.get("text") or "").strip()
        low_out = txt.lower()
        hit_names = [name for name, kw, _ in subset if kw in low_out or name.lower() in low_out]
        llm_saturation.append(
            {
                "hops": k,
                "evidence_chars": len(ev),
                "raw_7b_hops_preserved": len(hit_names),
                "raw_7b_recall_ratio": round(len(hit_names) / k, 3),
                "preserved_names": hit_names,
                "elapsed_ms": int(out.get("elapsed_ms") or 0),
                "preview": txt[:240],
            }
        )
        print(
            f"  7B saturation {k}-hop ({len(ev)} chars): preserved={len(hit_names)}/{k} ({out.get('elapsed_ms')}ms)",
            flush=True,
        )

    return {
        "anchor_chart_ceiling": GodelPrimeSimplicialIndex.MAX_CHART_ANCHORS,
        "max_chart_prime": int(GodelPrimeSimplicialIndex(n_anchors=GodelPrimeSimplicialIndex.MAX_CHART_ANCHORS).primes[-1]),
        "unreinforced_pruning_horizon": {
            "initial_conductance": d_init,
            "prune_threshold": 0.05,
            "decay_rate": 0.05,
            "dt": 0.25,
            "ingests_until_pruned": steps_to_prune,
        },
        "substrate_scaling": scaling_rows,
        "lcm_register_transition": lcm_transition,
        "live_7b_multihop_saturation": llm_saturation,
    }


def main() -> int:
    started = time.perf_counter()
    print("=== AUREON-OS 5-STAGE NATURAL-WORLD & MEMORY LIMITS BENCHMARK ===", flush=True)
    s1 = run_stage1_natural_world()
    s2 = run_stage2_distractor_stress()
    s3 = run_stage3_multihop_buried_memory()
    s4 = run_stage4_persistence_plumber_and_forgetting()
    s5 = run_stage5_empirical_limits()

    report = {
        "schema": "aureon.natural_world_and_memory_limits_benchmark.v1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_total_s": round(time.perf_counter() - started, 2),
        "governance": {
            "orders": 0,
            "observation_only": True,
            "external_cloud_llms": 0,
            "local_development_only": True,
            "production_release": False,
        },
        "stage1_natural_world": s1,
        "stage2_distractor_scale": s2,
        "stage3_multihop_buried_memory": s3,
        "stage4_persistence_plumber_forgetting": s4,
        "stage5_empirical_limits": s5,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved receipt: {REPORT_PATH}", flush=True)
    print(
        f"SUMMARY: Stage1 Raw7B={s1['raw_7b_passed']}/{s1['total']} -> AureonOS={s1['aureon_os_passed']}/{s1['total']} | "
        f"Stage2 Simplices={s2['simplices_after']} (NW survived {s2['nw_simplices_survived']}/{s2['nw_simplices_total']}) | "
        f"Stage3 MultiHop={s3['passed']}/{s3['total']} (0-web={s3['zero_web_call_passed']}/{s3['total']}) | "
        f"Stage4 Plumber={s4['plumber_seal_ok']} (restored={s4['plumber_restored_simplices']}, lowGammaQ={s4['plumber_low_gamma_quarantined']}, pruned={s4['decay_pruned']})",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
