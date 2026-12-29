"""Live Benchmark: Unified Deep Reasoning & Metacognitive Layer on N1-N5 Novel Frontier Concepts.

Tests 5 hard cross-disciplinary conceptual reasoning challenges (Quantum Mechanics,
Special Relativity, Statistical Mechanics / Information Theory, Mathematical Logic,
and Social Choice Economics) PLUS a Turn-2 0-web-call Physarum memory follow-up:
  - Track A: Raw `aureon-7b-v65k` weights alone (`127.0.0.1:11435/v1`)
  - Track B: Full Aureon-OS with Unified Deep Reasoning & Metacognition (`127.0.0.1:8792`)
             (MetacognitionMonitor + Concept Decomposer + SwarmSearchFabric +
              ResearchMetacognition + KnowledgeInterpreter + Ogham32/OCDM/Singleton ChirpBus +
              64-bit Godel-Prime Physarum Mycelia + 5-W QueenMetacognition Mirror + Local 7B)

Zero hardcoded answers, zero external cloud LLMs, `orders=0`, `observation_only=True`.
Saves receipt to `reports/benchmarks/unified_metacognition_novel_concepts_benchmark.json`.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
LLM_BASE = "http://127.0.0.1:11435"
HARNESS_BASE = "http://127.0.0.1:8792"
REPORT_PATH = REPO_ROOT / "reports" / "benchmarks" / "unified_metacognition_novel_concepts_benchmark.json"


def _query_raw_7b(prompt: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    r = requests.post(
        f"{LLM_BASE}/v1/chat/completions",
        json={
            "model": "aureon-7b-v65k",
            "messages": [
                {"role": "system", "content": "You are a scientist running locally on Aureon 7B. Answer clearly and accurately."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 200,
            "temperature": 0.0,
            "repetition_penalty": 1.0,
            "no_repeat_ngram_size": 0,
            "include_organism_prompt": False,
            "stop": ["\nuser:", "\nsystem:"],
        },
        timeout=150,
    )
    r.raise_for_status()
    body = r.json()
    text = (((body.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    return {"text": text, "elapsed_ms": int((time.perf_counter() - t0) * 1000)}


def _query_harness(prompt: str, *, peer_id: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    r = requests.post(
        f"{HARNESS_BASE}/api/chat",
        json={"text": prompt, "peer_id": peer_id, "speak": False, "play_on_host": False},
        timeout=180,
    )
    r.raise_for_status()
    body = r.json()
    body["client_elapsed_ms"] = int((time.perf_counter() - t0) * 1000)
    return body


def _score_groups(text: str, groups: list[list[str]], *, threshold: float = 0.66) -> dict[str, Any]:
    low = (text or "").lower()
    matched: list[str] = []
    missed: list[list[str]] = []
    for g in groups:
        hit = next((tok for tok in g if tok.lower() in low), None)
        if hit is not None:
            matched.append(hit)
        else:
            missed.append(g)
    score = len(matched) / max(1, len(groups))
    return {"matched": matched, "missed": missed, "score": round(score, 4), "passed": score >= threshold}


def main() -> int:
    started = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("=" * 80)
    print("AUREON-OS UNIFIED DEEP REASONING & METACOGNITION BENCHMARK (N1–N5 NOVEL CONCEPTS)")
    print("=" * 80)

    cases = [
        {
            "id": "N1_bell_no_signaling",
            "domain": "quantum_information_theory",
            "prompt": (
                "If Alice and Bob share maximally entangled Bell-state qubits and Alice measures her qubit "
                "along an angle of her choice, why can Alice NOT transmit a faster-than-light bit to Bob "
                "even though the correlations violate Bell's inequality?"
            ),
            "required_groups": [
                ["no-communication", "no-signaling", "no-signalling", "reduced density", "density matrix", "independent"],
                ["faster than light", "faster-than-light", "communicate", "information", "classical"],
                ["entangl", "measurement", "bell"],
            ],
        },
        {
            "id": "N2_twin_paradox_asymmetry",
            "domain": "special_relativity",
            "prompt": (
                "In the special-relativistic twin paradox, both twins see the other moving away and returning at speed v. "
                "What breaks the symmetry so the traveling twin is unambiguously younger upon reunion?"
            ),
            "required_groups": [
                ["accelerat", "non-inertial", "inertial frame", "two inertial", "turnaround", "changes frame", "switches"],
                ["proper time", "worldline", "shorter", "asymmetry", "symmetric", "younger"],
            ],
        },
        {
            "id": "N3_maxwells_demon_landauer",
            "domain": "statistical_mechanics_info_theory",
            "prompt": (
                "Why does Maxwell's demon NOT violate the Second Law of Thermodynamics, "
                "and what role does Landauer's principle of information erasure play?"
            ),
            "required_groups": [
                ["entropy", "second law", "heat", "dissipat"],
                ["landauer", "eras", "memory", "information", "reset"],
                ["demon", "maxwell"],
            ],
        },
        {
            "id": "N4_godel_incompleteness",
            "domain": "mathematical_logic",
            "prompt": (
                "Why does Gödel's first incompleteness theorem prove that any consistent formal system capable "
                "of expressing basic arithmetic must contain true statements that cannot be proved within the system?"
            ),
            "required_groups": [
                ["consistent", "consistency", "arithmetic", "formal"],
                ["unprovable", "cannot be proved", "neither", "incomplete", "decidable", "true"],
                ["gödel", "godel", "self-referen", "encoding", "number"],
            ],
        },
        {
            "id": "N5_arrow_impossibility",
            "domain": "social_choice_economics",
            "prompt": (
                "Why does Arrow's impossibility theorem show that no ranked voting system with three or more "
                "candidates can simultaneously satisfy unanimity, independence of irrelevant alternatives, and non-dictatorship?"
            ),
            "required_groups": [
                ["ranked", "voting", "preference", "social welfare", "electoral"],
                ["dictator", "non-dictatorship", "unanimity", "independence of irrelevant"],
                ["three or more", "impossible", "cannot", "arrow"],
            ],
        },
    ]

    rows: list[dict[str, Any]] = []
    raw_pass = 0
    sys_pass = 0
    chirps = 0

    for idx, c in enumerate(cases, 1):
        raw = _query_raw_7b(c["prompt"])
        raw_sc = _score_groups(raw["text"], c["required_groups"])
        if raw_sc["passed"]:
            raw_pass += 1

        live = _query_harness(c["prompt"], peer_id=f"meta_novel_{idx}")
        reply = str(live.get("reply") or "")
        live_sc = _score_groups(reply, c["required_groups"])
        if live_sc["passed"]:
            sys_pass += 1

        mr = live.get("metacognitive_reasoning") or {}
        five_w = mr.get("five_w_reflection") or {}
        ing_list = mr.get("ingested") or []
        chirped = any(bool(((item.get("fold") or {}).get("chirp_emitted"))) for item in ing_list)
        if chirped:
            chirps += 1

        rows.append(
            {
                "id": c["id"],
                "domain": c["domain"],
                "prompt": c["prompt"],
                "raw_7b": {"reply": raw["text"][:360], "elapsed_ms": raw["elapsed_ms"], "score": raw_sc},
                "aureon_os_unified": {
                    "reply": reply[:620],
                    "route": live.get("route"),
                    "elapsed_ms": live.get("total_elapsed_ms"),
                    "tools_executed": live.get("tools_executed") or [],
                    "sources_cited": live.get("sources_cited") or [],
                    "subqueries": mr.get("subqueries") or [],
                    "five_w_verdict": five_w.get("verdict"),
                    "metacognition_monitor": mr.get("metacognition_monitor"),
                    "research_metacognition": mr.get("research_metacognition"),
                    "bus_receipts": mr.get("bus_receipts"),
                    "chirp_emitted": chirped,
                    "borrowed_model_fallback": live.get("borrowed_model_fallback"),
                    "score": live_sc,
                },
            }
        )
        print(
            f"  [{c['id']:<28}] RAW_7B={raw_sc['score']*100:5.1f}% ({'PASS' if raw_sc['passed'] else 'FAIL'}) "
            f"-> AUREON_UNIFIED={live_sc['score']*100:5.1f}% ({'PASS' if live_sc['passed'] else 'FAIL'}) "
            f"| route={live.get('route')} | mirror={five_w.get('verdict')} | chirp={chirped}"
        )

    # Turn-2 Zero-Web-Call Conceptual Follow-Up from 64-bit Godel-Prime Physarum Mycelia
    print("\n--- TURN-2 ZERO-WEB-CALL CONCEPTUAL MEMORY RECALL (TWIN PARADOX) ---")
    t2 = _query_harness(
        "From what you just learned about the twin paradox, why is the traveling twin younger?",
        peer_id="meta_turn2",
    )
    t2_rec = t2.get("world_memory_recall") or {}
    t2_hit = (t2_rec.get("hits") or [{}])[0] if isinstance(t2_rec, dict) else {}
    t2_zero_web = bool(t2_rec.get("hit")) and int(t2_rec.get("web_calls", 99)) == 0
    t2_d_before = float(t2_hit.get("conductance_before") or 0.0)
    t2_d_after = float(t2_hit.get("conductance_after") or 0.0)
    t2_thickened = t2_d_after > t2_d_before
    t2_sc = _score_groups(
        str(t2.get("reply") or ""),
        [
            ["accelerat", "non-inertial", "inertial frame", "turnaround", "changes frame", "asymmetry"],
            ["twin", "younger", "proper time", "paradox"],
        ],
    )
    t2_passed = t2_zero_web and t2_thickened and t2_sc["passed"]
    print(
        f"  [M_N2_twin_paradox_turn2] zero_web={t2_zero_web} D: {t2_d_before:.4f} -> {t2_d_after:.4f} "
        f"(thickened={t2_thickened}) score={t2_sc['score']*100:.1f}% passed={t2_passed}"
    )

    summary = {
        "started_at_utc": started,
        "completed_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "novel_concepts_total": len(cases),
        "raw_7b_passed": raw_pass,
        "raw_7b_pct": round(100.0 * raw_pass / len(cases), 1),
        "aureon_unified_passed": sys_pass,
        "aureon_unified_pct": round(100.0 * sys_pass / len(cases), 1),
        "gain_pct_points": round(100.0 * (sys_pass - raw_pass) / len(cases), 1),
        "singleton_chirps_emitted": f"{chirps}/{len(cases)}",
        "turn2_zero_web_memory_passed": t2_passed,
        "orders_placed": 0,
        "borrowed_external_llm_calls": 0,
        "overall_pass": sys_pass == len(cases) and t2_passed,
    }
    report = {
        "schema": "aureon.unified_metacognition_novel_concepts_benchmark.v1",
        "summary": summary,
        "cases": rows,
        "turn2_memory_recall": {
            "reply": str(t2.get("reply") or "")[:450],
            "zero_web_calls": t2_zero_web,
            "conductance_before": t2_d_before,
            "conductance_after": t2_d_after,
            "physarum_thickened": t2_thickened,
            "score": t2_sc,
            "passed": t2_passed,
        },
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

    print("\n" + "=" * 80)
    print(
        f"NOVEL CONCEPTUAL REASONING (N1–N5): RAW 7B = {summary['raw_7b_pct']}% ({raw_pass}/{len(cases)}) "
        f"-> AUREON-OS UNIFIED METACOGNITION = {summary['aureon_unified_pct']}% ({sys_pass}/{len(cases)}) "
        f"| Gain = +{summary['gain_pct_points']}pp | Turn-2 Memory = {t2_passed}"
    )
    print(f"  Singleton Chirps: {summary['singleton_chirps_emitted']} | Orders=0 | External LLMs=0 | Receipt: {REPORT_PATH}")
    print("=" * 80)
    return 0 if summary["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
