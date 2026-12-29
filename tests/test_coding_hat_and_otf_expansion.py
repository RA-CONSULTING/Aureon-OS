"""Unit tests for Layer 1 (Multi-Hat Modular LoRA Switching + Verified Coding SFT Corpus)
and Layer 2 (On-The-Fly Coding Expander: Stdlib Introspection, 8 Held-Out Unseen OTF Domains,
3-Bug CircularRingBuffer AST Self-Repair, Zero-Web-Call Mycelia Composition & Replay Crystallizer).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import torch

import scripts.validation.validate_real_data_contract as vrdc
from aureon.intelligence.coding_algorithm_kernels import (
    ast_beam_search_self_repair,
    parse_coding_spec,
)
from aureon.intelligence.on_the_fly_coding_expander import (
    ON_THE_FLY_FAMILIES,
    build_otf_verification_tests,
    crystallize_to_on_the_fly_replay,
    introspect_stdlib_for_prompt,
    synthesize_on_the_fly_expansion,
)
from aureon.intelligence.unified_coding_engine import (
    audit_code_security,
    coding_system_status,
    is_unified_coding_prompt,
    run_isolated_python_verification,
    run_unified_coding_engine,
)
from training.aureon_lora import LoRALinear, get_active_lora_hat, use_lora_hat
from training.build_coding_sft import HELD_OUT_FORBIDDEN_TOKENS

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_multi_hat_lora_linear_switching() -> None:
    torch.manual_seed(42)
    base = torch.nn.Linear(16, 8, bias=False)
    lora = LoRALinear(base, r=4, alpha=8.0, dropout=0.0, dtype=torch.float32)

    # Set distinct non-zero weights on the default ("conversational") hat
    with torch.no_grad():
        lora.lora_A.fill_(0.25)
        lora.lora_B.fill_(0.50)

    # Register a distinct "coding" knowledge hat on the exact same frozen base layer
    coding_a = torch.full((4, 16), -0.35, dtype=torch.float32)
    coding_b = torch.full((8, 4), 0.40, dtype=torch.float32)
    lora.register_hat("coding", coding_a, coding_b, r=4, alpha=8.0)

    x = torch.randn(2, 16)
    out_base_expected = base(x)

    assert get_active_lora_hat() == "default"
    out_default = lora(x)
    with use_lora_hat("conversational"):
        assert get_active_lora_hat() == "conversational"
        out_conv = lora(x)
    with use_lora_hat("coding"):
        assert get_active_lora_hat() == "coding"
        out_coding = lora(x)
    with use_lora_hat("base_only"):
        assert get_active_lora_hat() == "base_only"
        out_base = lora(x)

    # Context reverts cleanly after context-manager exit
    assert get_active_lora_hat() == "default"

    assert torch.allclose(out_default, out_conv, atol=1e-5)
    assert torch.allclose(out_base, out_base_expected, atol=1e-5)
    assert not torch.allclose(out_coding, out_conv, atol=1e-3)
    assert not torch.allclose(out_coding, out_base, atol=1e-3)


def test_coding_sft_corpus_verified_and_zero_held_out_leakage() -> None:
    sft_path = REPO_ROOT / "training" / "sft" / "aureon_coding_sft.jsonl"
    receipt_path = REPO_ROOT / "state" / "coding_sft_build_receipt.json"
    assert sft_path.is_file(), "aureon_coding_sft.jsonl missing"
    assert receipt_path.is_file(), "coding_sft_build_receipt.json missing"

    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert int(receipt.get("total_rows") or 0) >= 240
    assert int(receipt.get("held_out_leakage_count") or 0) == 0

    rows = [json.loads(ln) for ln in sft_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(rows) >= 240
    for row in rows:
        assert isinstance(row.get("messages"), list) and len(row["messages"]) >= 2
        resp = str(row.get("response") or "")
        assert "```python" in resp
        combined = (json.dumps(row["messages"]) + "\n" + resp).lower()
        for tok in HELD_OUT_FORBIDDEN_TOKENS:
            assert tok.lower() not in combined, f"Held-out leakage detected: {tok} in row {row.get('id')}"


def test_stdlib_introspector_live_signatures() -> None:
    items = introspect_stdlib_for_prompt(
        "Build a ConsistentHashRing using bisect and sha256 plus heapq priority queues and threading Lock"
    )
    syms = {it["symbol"] for it in items}
    assert "bisect.bisect_right" in syms
    assert "hashlib.sha256" in syms
    assert "heapq.heappush" in syms
    assert all(it["signature"] for it in items)


def test_all_8_unseen_otf_domains_and_replay_crystallization(tmp_path: Path) -> None:
    assert vrdc.validate_registry(REPO_ROOT) == []
    assert len(ON_THE_FLY_FAMILIES) == 7

    # 1. OTF1..OTF6 direct unseen on-the-fly synthesis + isolated subprocess verification
    otf_prompts = [
        (
            "OTF1",
            "Implement a Python class `FenwickRangeTree(values)` supporting O(log n) `update(index, delta)`, `prefix_sum(index)`, and `range_sum(left, right)`.",
            "fenwick_range_tree",
        ),
        (
            "OTF2",
            "Implement a Python class `ConsistentHashRing(replicas=64)` using SHA-256 and bisect with `add_node`, `remove_node`, and `get_node`.",
            "consistent_hash_ring",
        ),
        (
            "OTF3",
            "Write two Python functions `huffman_encode(text: str)` and `huffman_decode(bits: str, codebook: dict[str, str]) -> str`.",
            "huffman_codec",
        ),
        (
            "OTF4",
            "Write a Python function `def astar_grid_path(grid, start, goal)` using A* search with Manhattan heuristic.",
            "astar_grid_path",
        ),
        (
            "OTF5",
            "Implement a Python class `MerkleTree(leaves)` and `verify_merkle_proof(leaf, proof, root)` using SHA-256.",
            "merkle_tree_proof",
        ),
        (
            "OTF6",
            "Implement a Python class `BloomFilter(size_bits=2048, num_hashes=4)` with `add(item)` and `might_contain(item)`.",
            "bloom_filter",
        ),
    ]

    for tag, prompt, expected_family in otf_prompts:
        assert is_unified_coding_prompt(prompt) is True, f"{tag} not detected as coding prompt"
        spec = parse_coding_spec(prompt)
        assert spec.problem_family == expected_family, f"{tag}: got {spec.problem_family}"
        synth = synthesize_on_the_fly_expansion(spec)
        assert synth is not None and synth["ok"] is True
        sec = audit_code_security(synth["code"])
        assert sec["ok"] is True
        tests = build_otf_verification_tests(spec, primary_symbol=synth["primary_symbol"])
        tp = run_isolated_python_verification(synth["code"], tests, timeout_s=5.0)
        assert tp["ok"] is True and tp["tests_total"] >= 2, f"{tag} failed: {tp}"

    # 2. OTF7: 3-bug CircularRingBuffer autonomous AST beam-search self-repair
    buggy_ring = (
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
    )
    ring_tests = (
        "rb = CircularRingBuffer(3)\n"
        "assert rb.push('a') is True and rb.push('b') is True and rb.push('c') is True\n"
        "assert rb.push('d') is False\n"
        "assert len(rb) == 3\n"
        "assert rb.pop() == 'a' and rb.pop() == 'b'\n"
        "assert rb.push('d') is True and rb.push('e') is True\n"
        "assert rb.pop() == 'c' and rb.pop() == 'd' and rb.pop() == 'e'\n"
        "assert len(rb) == 0\n"
    )
    rep = ast_beam_search_self_repair(
        buggy_ring, ring_tests, run_isolated_python_verification, max_depth=4, beam_width=10
    )
    assert rep["ok"] is True, f"OTF7 3-bug ring buffer repair failed: {rep}"
    assert rep["unified_diff"].strip() != ""
    assert rep["after_report"]["tests_passed"] == 7

    # Also verify full natural-language prompt extraction with stateful setup line (`rb = CircularRingBuffer(3)`)
    otf7_prompt = (
        "Fix the 3 bugs in this Python `CircularRingBuffer` class so all assertions pass:\n"
        f"```python\n{buggy_ring}```\n"
        f"Assertions:\n{ring_tests}"
    )
    r_otf7 = run_unified_coding_engine(otf7_prompt, skip_llm_draft=True, allow_otf_network=False)
    assert r_otf7["ok"] is True, f"OTF7 full engine repair failed: {r_otf7}"
    assert r_otf7["winning_source"] == "aureon_ast_beam_self_repair"
    assert r_otf7["unified_diff"].strip() != ""

    # 3. OTF8: Populate ConsistentHashRing + MerkleTree into Code Mycelia, then compose VerifiedMerkleConsistentRouter (0 web calls!)
    r_chr = run_unified_coding_engine(otf_prompts[1][1], skip_llm_draft=True, allow_otf_network=False)
    r_mk = run_unified_coding_engine(otf_prompts[4][1], skip_llm_draft=True, allow_otf_network=False)
    assert r_chr["ok"] is True and r_chr["mycelia_fold"]["ok"] is True
    assert r_mk["ok"] is True and r_mk["mycelia_fold"]["ok"] is True

    r_router = run_unified_coding_engine(
        "From your verified code memory, compose a Python class `VerifiedMerkleConsistentRouter(nodes, replicas=32)` "
        "combining ConsistentHashRing shard routing with per-node SHA-256 MerkleTree proofs.",
        skip_llm_draft=True,
        allow_otf_network=False,
    )
    assert r_router["ok"] is True
    rec = r_router["mycelia_recall"]
    assert rec["hit"] is True and rec["web_calls"] == 0 and rec["hop_count"] >= 2
    assert all(float(h.get("conductance_after", 0)) > float(h.get("conductance_before", 0)) for h in rec["hits"])

    # 4. Continual On-The-Fly Replay Crystallizer (deduped SFT wire format)
    tmp_replay = tmp_path / "otf_replay.jsonl"
    c1 = crystallize_to_on_the_fly_replay(
        prompt=otf_prompts[0][1],
        code="class FenwickRangeTree:\n    pass\n",
        summary="Fenwick test",
        problem_family="fenwick_range_tree",
        code_sha256="abcdef1234567890",
        godel_id=777,
        tests_passed=4,
        tests_total=4,
        replay_path=tmp_replay,
    )
    assert c1["ok"] is True and c1["added"] is True and c1["total_replay_rows"] == 1
    c2 = crystallize_to_on_the_fly_replay(
        prompt=otf_prompts[0][1],
        code="class FenwickRangeTree:\n    pass\n",
        summary="Fenwick test",
        problem_family="fenwick_range_tree",
        code_sha256="abcdef1234567890",
        godel_id=777,
        tests_passed=4,
        tests_total=4,
        replay_path=tmp_replay,
    )
    assert c2["ok"] is True and c2["added"] is False and c2["total_replay_rows"] == 1

    st = coding_system_status()
    assert st["ok"] is True
    assert st["organs"]["on_the_fly_expander"] is True
    assert st["on_the_fly_families_count"] == 7
    assert st["orders"] == 0
