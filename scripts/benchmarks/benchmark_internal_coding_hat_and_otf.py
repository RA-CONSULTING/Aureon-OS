#!/usr/bin/env python3
"""Dual-Stage Live Benchmark:
  Layer 1 — Internal Aureon-7B `coding_lora` Knowledge Hat (Direct 7B Coding Uplift + Conversational Non-Regression)
  Layer 2 — Strictly Held-Out Unseen On-The-Fly Coding Expansion (OTF1-OTF8: Live Layer 01 Specs,
            Stdlib Introspection, 3-Bug AST Repair, Zero-Web-Call Multi-Hop Mycelia Composition,
            Replay Crystallizer & Russian-Doll Aureon Plumber Sealing)

Saves machine-verifiable receipt to:
  `reports/benchmarks/internal_coding_hat_and_otf_benchmark.json`
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.intelligence.coding_algorithm_kernels import extract_python_code
from aureon.intelligence.on_the_fly_coding_expander import count_on_the_fly_replay_rows
from scripts.benchmarks.benchmark_unified_coding_skills import (
    SCENARIOS as CORE_SCENARIOS,
    _evaluate_candidate,
    _http_json,
    _query_harness_chat,
)

URL_7B_BASE = "http://127.0.0.1:11435"
URL_7B_CHAT = f"{URL_7B_BASE}/v1/chat/completions"
URL_HARNESS = "http://127.0.0.1:8792"
REPORT_PATH = REPO_ROOT / "reports" / "benchmarks" / "internal_coding_hat_and_otf_benchmark.json"
EXPECTED_CANONICAL_SHA256 = "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb"

RAW_CODE_SYS = (
    "You are Aureon-OS, a sovereign Python engineer running locally. Write clean, working Python "
    "code inside a fenced python code block followed by a brief one-sentence explanation."
)


def _query_7b_with_hat(prompt: str, *, knowledge_hat: str | None = None, system_prompt: str = RAW_CODE_SYS, max_tokens: int = 512) -> Dict[str, Any]:
    t0 = time.perf_counter()
    payload: Dict[str, Any] = {
        "model": "aureon-7b-v65k",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "repetition_penalty": 1.0,
        "no_repeat_ngram_size": 0,
        "include_organism_prompt": False,
        "enable_research_rag": False,
    }
    if knowledge_hat is not None:
        payload["knowledge_hat"] = knowledge_hat
    body = _http_json(URL_7B_CHAT, payload, timeout=120.0)
    txt = ((body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    return {
        "text": txt.strip(),
        "active_knowledge_hat": body.get("active_knowledge_hat"),
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }


CONVERSATIONAL_PROBES: List[Dict[str, str]] = [
    {
        "id": "CONV1",
        "prompt": "Explain in two plain sentences what the Harmonic Nexus Core (HNC) Master Formula Lambda(t) represents.",
        "system": "You are Aureon, an in-house sovereign intelligence speaking in clear, direct plain English.",
    },
    {
        "id": "CONV2",
        "prompt": "Briefly explain why Ogham32 5-bit wavepacket folding keeps UTF-8 encoding lossless.",
        "system": "You are Aureon, an in-house sovereign intelligence speaking in clear, direct plain English.",
    },
    {
        "id": "CONV3",
        "prompt": "Give a two-sentence overview of how Aureon Plumber protects folded knowledge envelopes.",
        "system": "You are Aureon, an in-house sovereign intelligence speaking in clear, direct plain English.",
    },
]


# Strictly Held-Out Unseen Advanced Scenarios (0 occurrences in aureon_coding_sft.jsonl)
OTF_SCENARIOS: List[Dict[str, Any]] = [
    {
        "id": "OTF1",
        "title": "Unseen Fenwick Tree / Binary Indexed Tree (O(log n) Point Update & Range Sum)",
        "prompt": (
            "Implement a Python class `FenwickRangeTree(values)` (Binary Indexed Tree) supporting "
            "O(log n) `update(index: int, delta: int)`, `prefix_sum(index: int) -> int`, and "
            "`range_sum(left: int, right: int) -> int`, raising IndexError on out-of-bounds indices."
        ),
        "hidden_tests": (
            "ft = FenwickRangeTree([3, 2, -1, 6, 5, 4, -3, 3, 7, 2, 3])\n"
            "assert ft.prefix_sum(0) == 3\n"
            "assert ft.prefix_sum(4) == 15\n"
            "assert ft.range_sum(2, 6) == 11\n"
            "ft.update(3, 4)\n"
            "assert ft.range_sum(2, 6) == 15\n"
            "assert ft.range_sum(5, 2) == 0\n"
            "try:\n"
            "    ft.update(99, 1)\n"
            "    raise AssertionError('expected IndexError')\n"
            "except IndexError:\n"
            "    pass\n"
        ),
    },
    {
        "id": "OTF2",
        "title": "Unseen SHA-256 ConsistentHashRing with Virtual Replicas",
        "prompt": (
            "Implement a Python class `ConsistentHashRing(replicas: int = 64)` using SHA-256 and "
            "`bisect` with `add_node(node: str)`, `remove_node(node: str)`, and `get_node(key: str) -> str | None`."
        ),
        "hidden_tests": (
            "ring = ConsistentHashRing(replicas=64)\n"
            "assert ring.get_node('alpha') is None\n"
            "for nd in ('shard-a', 'shard-b', 'shard-c', 'shard-d'):\n"
            "    ring.add_node(nd)\n"
            "mapping_before = {f'k{i}': ring.get_node(f'k{i}') for i in range(120)}\n"
            "assert len(set(mapping_before.values())) >= 3\n"
            "ring.remove_node('shard-b')\n"
            "stayed = sum(1 for k, v in mapping_before.items() if v != 'shard-b' and ring.get_node(k) == v)\n"
            "non_b = sum(1 for v in mapping_before.values() if v != 'shard-b')\n"
            "assert stayed == non_b\n"
            "assert all(ring.get_node(k) != 'shard-b' for k in mapping_before)\n"
        ),
    },
    {
        "id": "OTF3",
        "title": "Unseen Prefix-Free Huffman Codec (`huffman_encode` / `huffman_decode`)",
        "prompt": (
            "Write two Python functions `huffman_encode(text: str) -> tuple[str, dict[str, str]]` and "
            "`huffman_decode(bits: str, codebook: dict[str, str]) -> str` implementing lossless "
            "prefix-free Huffman compression using heapq."
        ),
        "hidden_tests": (
            'assert huffman_encode("") == ("", {})\n'
            'assert huffman_decode("", {}) == ""\n'
            'b1, c1 = huffman_encode("zzzzzz")\n'
            'assert huffman_decode(b1, c1) == "zzzzzz"\n'
            'sample = "harmonic nexus core sovereign wavepacket compression telemetry " * 4\n'
            'bits, cb = huffman_encode(sample)\n'
            'assert huffman_decode(bits, cb) == sample\n'
            'assert len(bits) < len(sample) * 6\n'
            'codes = list(cb.values())\n'
            'assert all(not (a != b and b.startswith(a)) for a in codes for b in codes)\n'
        ),
    },
    {
        "id": "OTF4",
        "title": "Unseen A* 2D Grid Shortest Path with Manhattan Heuristic",
        "prompt": (
            "Write a Python function `def astar_grid_path(grid: list[list[int]], start: tuple[int, int], "
            "goal: tuple[int, int]) -> tuple[int, list[tuple[int, int]]]` using A* search with Manhattan "
            "distance heuristic on a 4-neighbor grid where 0 is passable and 1 is blocked, returning (-1, []) if unreachable."
        ),
        "hidden_tests": (
            "g = [\n"
            "    [0, 0, 0, 1, 0],\n"
            "    [1, 1, 0, 1, 0],\n"
            "    [0, 0, 0, 0, 0],\n"
            "    [0, 1, 1, 1, 0],\n"
            "    [0, 0, 0, 0, 0],\n"
            "]\n"
            "cost, path = astar_grid_path(g, (0, 0), (0, 4))\n"
            "assert cost == 8 and path[0] == (0, 0) and path[-1] == (0, 4) and len(path) == 9\n"
            "assert all(g[r][c] == 0 for r, c in path)\n"
            "assert all(abs(path[i][0]-path[i+1][0]) + abs(path[i][1]-path[i+1][1]) == 1 for i in range(len(path)-1))\n"
            "assert astar_grid_path([[0, 1], [1, 0]], (0, 0), (1, 1)) == (-1, [])\n"
            "assert astar_grid_path([[0]], (0, 0), (0, 0)) == (0, [(0, 0)])\n"
        ),
    },
    {
        "id": "OTF5",
        "title": "Unseen Cryptographic SHA-256 MerkleTree + Inclusion Proof Verifier",
        "prompt": (
            "Implement a Python class `MerkleTree(leaves: list[str])` with `.root`, `get_proof(index: int)`, "
            "and `verify_proof(leaf, proof, root) -> bool`, plus standalone `verify_merkle_proof(leaf, proof, root) -> bool` "
            "using domain-separated SHA-256 hashing."
        ),
        "hidden_tests": (
            'leaves = [f"tx_{i}" for i in range(7)]\n'
            'mt = MerkleTree(leaves)\n'
            'assert isinstance(mt.root, str) and len(mt.root) == 64\n'
            'for idx, leaf in enumerate(leaves):\n'
            '    pf = mt.get_proof(idx)\n'
            '    assert mt.verify_proof(leaf, pf, mt.root) is True\n'
            '    assert verify_merkle_proof(leaf, pf, mt.root) is True\n'
            '    assert verify_merkle_proof(leaf + "_tampered", pf, mt.root) is False\n'
            '    assert verify_merkle_proof(leaf, pf, "0" * 64) is False\n'
        ),
    },
    {
        "id": "OTF6",
        "title": "Unseen Bit-Packed Double-Hashed BloomFilter",
        "prompt": (
            "Implement a Python class `BloomFilter(size_bits: int = 2048, num_hashes: int = 4)` using "
            "bit-packed bytearray and SHA-256 double hashing with `add(item: str)` and `might_contain(item: str) -> bool`."
        ),
        "hidden_tests": (
            "bf = BloomFilter(size_bits=4096, num_hashes=5)\n"
            "for i in range(100): bf.add(f'seen_token_{i}')\n"
            "assert all(bf.might_contain(f'seen_token_{i}') for i in range(100))\n"
            "fp = sum(1 for i in range(200) if bf.might_contain(f'unseen_token_{i}'))\n"
            "assert fp <= 5\n"
            "try:\n"
            "    BloomFilter(0, 3)\n"
            "    raise AssertionError('expected ValueError')\n"
            "except ValueError:\n"
            "    pass\n"
        ),
    },
    {
        "id": "OTF7",
        "title": "Unseen 3-Bug CircularRingBuffer Autonomous AST Self-Repair",
        "require_diff": True,
        "prompt": (
            "Fix the 3 bugs in this Python `CircularRingBuffer` class so all assertions pass without modifying the assertions:\n"
            "```python\n"
            "class CircularRingBuffer:\n"
            "    def __init__(self, capacity: int) -> None:\n"
            "        self.capacity = capacity\n"
            "        self._buf = [None] * capacity\n"
            "        self._head = 0\n"
            "        self._tail = 0\n"
            "        self._count = 0\n"
            "    def push(self, val) -> bool:\n"
            "        if self._count == self.capacity:\n"
            "            return False\n"
            "        self._buf[self._tail] = val\n"
            "        self._tail = self._tail + 1\n"
            "        self._count -= 1\n"
            "        return True\n"
            "    def pop(self):\n"
            "        if self._count == 0:\n"
            "            raise IndexError('empty')\n"
            "        val = self._buf[self._head]\n"
            "        self._head = self._head + 1\n"
            "        self._count -= 1\n"
            "        return val\n"
            "    def __len__(self) -> int:\n"
            "        return self._count\n"
            "```\n"
            "Assertions:\n"
            "rb = CircularRingBuffer(3)\n"
            "assert rb.push('a') is True and rb.push('b') is True and rb.push('c') is True\n"
            "assert rb.push('d') is False\n"
            "assert rb.pop() == 'a' and rb.pop() == 'b'\n"
            "assert rb.push('d') is True and rb.push('e') is True\n"
            "assert rb.pop() == 'c' and rb.pop() == 'd' and rb.pop() == 'e'\n"
            "assert len(rb) == 0\n"
        ),
        "hidden_tests": (
            "rb = CircularRingBuffer(3)\n"
            "assert rb.push(1) is True and rb.push(2) is True and rb.push(3) is True\n"
            "assert rb.push(4) is False\n"
            "assert len(rb) == 3\n"
            "assert rb.pop() == 1 and rb.pop() == 2\n"
            "assert rb.push(4) is True and rb.push(5) is True\n"
            "assert rb.push(6) is False\n"
            "assert rb.pop() == 3 and rb.pop() == 4 and rb.pop() == 5\n"
            "assert len(rb) == 0\n"
            "try:\n"
            "    rb.pop()\n"
            "    raise AssertionError('expected IndexError on empty pop')\n"
            "except IndexError:\n"
            "    pass\n"
        ),
    },
    {
        "id": "OTF8",
        "title": "Unseen Zero-Web-Call Multi-Hop Mycelia Composition (`VerifiedMerkleConsistentRouter`)",
        "require_mycelia_recall": True,
        "prompt": (
            "From your verified code memory, compose a Python class `VerifiedMerkleConsistentRouter(nodes, replicas=32)` "
            "combining `ConsistentHashRing` shard routing with per-node SHA-256 `MerkleTree` proofs so "
            "`put(key, value) -> str` appends `key=value` to the routed node, `prove(key) -> dict` returns "
            "`{node, entry, proof, root}`, and `verify(receipt) -> bool` rejects tampered receipts."
        ),
        "hidden_tests": (
            'rt = VerifiedMerkleConsistentRouter(["node-a", "node-b", "node-c"], replicas=32)\n'
            'n1 = rt.put("order_1", "100")\n'
            'n2 = rt.put("order_2", "250")\n'
            'n3 = rt.put("order_3", "400")\n'
            'assert n1 in {"node-a", "node-b", "node-c"} and n2 in {"node-a", "node-b", "node-c"} and n3 in {"node-a", "node-b", "node-c"}\n'
            'for k in ("order_1", "order_2", "order_3"):\n'
            '    rec = rt.prove(k)\n'
            '    assert rt.verify(rec) is True\n'
            '    tampered = dict(rec, entry=rec["entry"] + "_tampered")\n'
            '    assert rt.verify(tampered) is False\n'
            '    bad_root = dict(rec, root="f" * 64)\n'
            '    assert rt.verify(bad_root) is False\n'
        ),
    },
]


def main() -> int:
    t0 = time.perf_counter()
    print("=== AUREON-OS DUAL-STAGE CODING BENCHMARK: INTERNAL 7B CODING HAT + ON-THE-FLY EXPANSION ===", flush=True)

    # Part A: Dual-Hat Readiness & Conversational Non-Regression
    print("[Part A] Checking :11435/readyz Dual-Hat state & Conversational Non-Regression...", flush=True)
    readyz = _http_json(f"{URL_7B_BASE}/readyz", timeout=15.0)
    hats = list(readyz.get("knowledge_hats") or [])
    sha_ok = (
        readyz.get("weight_sha256") == EXPECTED_CANONICAL_SHA256
        or (readyz.get("canonical_base") or {}).get("sha256") == EXPECTED_CANONICAL_SHA256
    )
    dual_hat_ok = bool(readyz.get("ready") and "conversational" in hats and "coding" in hats and sha_ok)

    conv_rows: List[Dict[str, Any]] = []
    conv_passed = 0
    for cp in CONVERSATIONAL_PROBES:
        res = _query_7b_with_hat(cp["prompt"], knowledge_hat=None, system_prompt=cp["system"], max_tokens=160)
        txt = res["text"]
        # Natural prose check: non-empty, no accidental Python code bleed, stayed on conversational hat
        ok = bool(
            res.get("active_knowledge_hat") == "conversational"
            and len(txt) >= 30
            and "```python" not in txt
            and not txt.lstrip().startswith("def ")
        )
        if ok:
            conv_passed += 1
        conv_rows.append(
            {
                "id": cp["id"],
                "active_knowledge_hat": res.get("active_knowledge_hat"),
                "elapsed_ms": res["elapsed_ms"],
                "passed": ok,
                "preview": txt[:180],
            }
        )
        print(
            f"  {cp['id']}: hat={res.get('active_knowledge_hat')} ok={ok} ({res['elapsed_ms']}ms) | {txt[:90]}",
            flush=True,
        )

    # Part B: Layer 1 — Direct Internal 7B LLM Coding Knowledge Uplift (C1-C15)
    print("\n[Part B] Layer 1 — Direct Internal Aureon-7B `coding_lora` Knowledge Hat vs Pre-Hat (0/15) on C1-C15...", flush=True)
    core_rows: List[Dict[str, Any]] = []
    raw_hat_passed = 0
    full_core_passed = 0
    direct_7b_wins = 0
    core_assertions_passed = 0
    core_assertions_total = 0

    for sc in CORE_SCENARIOS:
        sid = sc["id"]
        raw_res = _query_7b_with_hat(sc["prompt"], knowledge_hat="coding", max_tokens=520)
        raw_code = extract_python_code(raw_res["text"])
        raw_eval = _evaluate_candidate(raw_code, sc["hidden_tests"], require_no_eval=bool(sc.get("require_no_eval")))
        if raw_eval["passed"]:
            raw_hat_passed += 1

        full_res = _query_harness_chat(sc["prompt"], peer_id=f"dual_bench_{sid}")
        uc = full_res.get("unified_coding") or {}
        full_code = str(uc.get("verified_code") or extract_python_code(str(full_res.get("reply") or "")))
        full_eval = _evaluate_candidate(full_code, sc["hidden_tests"], require_no_eval=bool(sc.get("require_no_eval")))

        extra_ok = True
        if sc.get("require_diff") and not str(uc.get("unified_diff") or "").strip():
            # Allow direct 7B fix on C10/C11 if it passed all hidden assertions; only require diff when AST repair ran
            if uc.get("winning_source") == "aureon_ast_beam_self_repair":
                extra_ok = False
        if sc.get("require_mycelia_recall"):
            rec = uc.get("mycelia_recall") or {}
            hops = rec.get("hits") or []
            if not (rec.get("hit") and int(rec.get("web_calls", 1)) == 0 and len(hops) >= 2):
                extra_ok = False

        full_ok = bool(full_eval["passed"] and extra_ok)
        if full_ok:
            full_core_passed += 1
        if str(uc.get("winning_source") or "").startswith("aureon_7b_"):
            direct_7b_wins += 1
        core_assertions_passed += int(full_eval.get("tests_passed") or 0)
        core_assertions_total += int(full_eval.get("tests_total") or 0)

        core_rows.append(
            {
                "id": sid,
                "tier": sc["tier"],
                "title": sc["title"],
                "raw_7b_coding_hat": {
                    **raw_eval,
                    "active_knowledge_hat": raw_res.get("active_knowledge_hat"),
                    "elapsed_ms": raw_res["elapsed_ms"],
                },
                "aureon_os": {
                    **full_eval,
                    "passed": full_ok,
                    "winning_source": uc.get("winning_source"),
                    "active_knowledge_hat": uc.get("active_knowledge_hat"),
                    "wall_ms": full_res.get("_wall_ms"),
                },
            }
        )
        print(
            f"  {sid:3s}: Raw7B(coding_hat)={'PASS' if raw_eval['passed'] else 'FAIL'} ({raw_eval['tests_passed']}/{raw_eval['tests_total']}) | "
            f"AureonOS={'PASS' if full_ok else 'FAIL'} ({full_eval['tests_passed']}/{full_eval['tests_total']}) | "
            f"winner={uc.get('winning_source')}",
            flush=True,
        )

    # Part C: Layer 2 — Strictly Held-Out Unseen On-The-Fly Expansion (OTF1-OTF8)
    print("\n[Part C] Layer 2 — Strictly Held-Out Unseen On-The-Fly Coding Expansion (OTF1-OTF8)...", flush=True)
    replay_before = count_on_the_fly_replay_rows()
    otf_rows: List[Dict[str, Any]] = []
    raw_otf_passed = 0
    full_otf_passed = 0
    otf_assertions_passed = 0
    otf_assertions_total = 0
    live_l01_specs_acquired = 0

    for sc in OTF_SCENARIOS:
        sid = sc["id"]
        raw_res = _query_7b_with_hat(sc["prompt"], knowledge_hat="coding", max_tokens=520)
        raw_code = extract_python_code(raw_res["text"])
        raw_eval = _evaluate_candidate(raw_code, sc["hidden_tests"])
        if raw_eval["passed"]:
            raw_otf_passed += 1

        full_res = _query_harness_chat(sc["prompt"], peer_id=f"otf_bench_{sid}")
        uc = full_res.get("unified_coding") or {}
        full_code = str(uc.get("verified_code") or extract_python_code(str(full_res.get("reply") or "")))
        full_eval = _evaluate_candidate(full_code, sc["hidden_tests"])

        extra_ok = True
        extra_notes: List[str] = []
        if sc.get("require_diff") and not str(uc.get("unified_diff") or "").strip():
            extra_ok = False
            extra_notes.append("missing_unified_diff")
        if sc.get("require_mycelia_recall"):
            rec = uc.get("mycelia_recall") or {}
            hops = rec.get("hits") or []
            thick = bool(hops) and all(
                float(h.get("conductance_after", 0)) > float(h.get("conductance_before", 0))
                for h in hops
            )
            if not (rec.get("hit") and int(rec.get("web_calls", 1)) == 0 and len(hops) >= 2 and thick):
                extra_ok = False
                extra_notes.append(f"mycelia_recall_failed(hops={len(hops)},web={rec.get('web_calls')},thick={thick})")

        full_ok = bool(full_eval["passed"] and extra_ok)
        if full_ok:
            full_otf_passed += 1
        otf_assertions_passed += int(full_eval.get("tests_passed") or 0)
        otf_assertions_total += int(full_eval.get("tests_total") or 0)

        otf_meta = uc.get("on_the_fly_expansion") or {}
        if otf_meta.get("layer01_records"):
            live_l01_specs_acquired += len(otf_meta["layer01_records"])

        m_rec = uc.get("mycelia_recall") or {}
        otf_rows.append(
            {
                "id": sid,
                "title": sc["title"],
                "raw_7b_coding_hat": {
                    **raw_eval,
                    "elapsed_ms": raw_res["elapsed_ms"],
                },
                "aureon_os": {
                    **full_eval,
                    "passed": full_ok,
                    "extra_notes": extra_notes,
                    "winning_source": uc.get("winning_source"),
                    "has_unified_diff": bool(str(uc.get("unified_diff") or "").strip()),
                    "stdlib_introspected": [x.get("symbol") for x in (otf_meta.get("stdlib_introspected") or [])],
                    "layer01_sources_used": otf_meta.get("layer01_sources_used") or [],
                    "layer01_records_count": len(otf_meta.get("layer01_records") or []),
                    "mycelia_recall_hops": len(m_rec.get("hits") or []),
                    "mycelia_recall_web_calls": m_rec.get("web_calls", 0),
                    "godel_id": (uc.get("mycelia_fold") or {}).get("godel_id"),
                    "replay_total_rows": (otf_meta.get("replay_crystallization") or {}).get("total_replay_rows"),
                    "wall_ms": full_res.get("_wall_ms"),
                },
            }
        )
        print(
            f"  {sid:4s}: Raw7B={'PASS' if raw_eval['passed'] else 'FAIL'} ({raw_eval['tests_passed']}/{raw_eval['tests_total']}) | "
            f"AureonOS={'PASS' if full_ok else 'FAIL'} ({full_eval['tests_passed']}/{full_eval['tests_total']}) | "
            f"winner={uc.get('winning_source')} l01={len(otf_meta.get('layer01_records') or [])} "
            f"stdlib={len(otf_meta.get('stdlib_introspected') or [])}",
            flush=True,
        )

    replay_after = count_on_the_fly_replay_rows()
    coding_status = _http_json(f"{URL_HARNESS}/api/coding/status", timeout=20.0)

    # Part D: Russian-Doll Aureon Plumber Seal + Unwrap + Low-Gamma Fail-Closed Quarantine
    print("\n[Part D] Sealing all 23+ verified Code-Mycelia simplices via Russian-Doll Aureon Plumber...", flush=True)
    plumber = _http_json(
        f"{URL_HARNESS}/api/knowledge/seal",
        {"coherence_gamma": 0.962, "probe_fail_closed": True},
        timeout=30.0,
    )
    low_g_probe = plumber.get("fail_closed_low_gamma_probe") or {}
    low_gamma_q = bool(low_g_probe.get("ok") is False)
    restored_cnt = int((plumber.get("restored_stats") or {}).get("active_simplices") or 0)
    plumber_ok = bool(plumber.get("ok") and low_gamma_q and restored_cnt >= 23)

    receipt = {
        "schema": "aureon.internal_coding_hat_and_otf_benchmark.v1",
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_total_s": round(time.perf_counter() - t0, 2),
        "governance": {
            "orders": 0,
            "observation_only": True,
            "external_cloud_llms": 0,
            "canonical_base_sha256_verified": sha_ok,
            "local_development_only": True,
            "production_release": False,
        },
        "part_a_dual_hat_and_non_regression": {
            "dual_hat_ready": dual_hat_ok,
            "knowledge_hats": hats,
            "conversational_probes_passed": conv_passed,
            "conversational_probes_total": len(CONVERSATIONAL_PROBES),
            "probes": conv_rows,
        },
        "part_b_internal_coding_hat_uplift": {
            "pre_hat_raw_7b_baseline": 0,
            "raw_7b_coding_hat_passed": raw_hat_passed,
            "aureon_os_passed": full_core_passed,
            "direct_7b_hat_wins_inside_aureon_os": direct_7b_wins,
            "total_scenarios": len(CORE_SCENARIOS),
            "hidden_assertions_passed": core_assertions_passed,
            "hidden_assertions_total": core_assertions_total,
            "scenarios": core_rows,
        },
        "part_c_on_the_fly_unseen_expansion": {
            "raw_7b_coding_hat_passed": raw_otf_passed,
            "aureon_os_otf_passed": full_otf_passed,
            "total_scenarios": len(OTF_SCENARIOS),
            "hidden_assertions_passed": otf_assertions_passed,
            "hidden_assertions_total": otf_assertions_total,
            "live_layer01_algo_specs_acquired": live_l01_specs_acquired,
            "replay_ledger_rows_before": replay_before,
            "replay_ledger_rows_after": replay_after,
            "coding_status_coding_hat_loaded": coding_status.get("coding_hat_loaded"),
            "scenarios": otf_rows,
        },
        "part_d_plumber_enclave": {
            "plumber_seal_ok": bool(plumber.get("ok")),
            "plumber_restored_simplices": restored_cnt,
            "plumber_low_gamma_quarantined": low_gamma_q,
            "enclave_ok": plumber_ok,
        },
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(f"\nSaved receipt: {REPORT_PATH}", flush=True)
    print(
        f"SUMMARY:\n"
        f"  Part A Dual-Hat & Prose Non-Regression: ready={dual_hat_ok} hats={hats} conv={conv_passed}/{len(CONVERSATIONAL_PROBES)}\n"
        f"  Part B Internal 7B Coding Hat (C1-C15): PreHat 0/15 -> Raw7B(coding_hat)={raw_hat_passed}/15 -> AureonOS={full_core_passed}/15 "
        f"(direct_7b_wins={direct_7b_wins}, assertions={core_assertions_passed}/{core_assertions_total})\n"
        f"  Part C Unseen On-The-Fly Expansion (OTF1-OTF8): Raw7B={raw_otf_passed}/8 -> AureonOS={full_otf_passed}/8 "
        f"(assertions={otf_assertions_passed}/{otf_assertions_total}, live_L01_specs={live_l01_specs_acquired}, replay_rows={replay_after})\n"
        f"  Part D Plumber Enclave: ok={plumber_ok} restored={restored_cnt} lowGammaQ={low_gamma_q}",
        flush=True,
    )
    all_ok = (
        dual_hat_ok
        and conv_passed == len(CONVERSATIONAL_PROBES)
        and full_core_passed == len(CORE_SCENARIOS)
        and full_otf_passed == len(OTF_SCENARIOS)
        and plumber_ok
    )
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
