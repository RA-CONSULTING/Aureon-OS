"""Unit tests for Aureon-OS Unified Sovereign Coding Engine (Tiers 1-5),
Security Auditor, Isolated Subprocess Test Pilot, AST Beam-Search Self-Repair,
and 64-bit Godel-Prime Code-Pattern Mycelia.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import scripts.validation.validate_real_data_contract as vrdc
from aureon.intelligence.coding_algorithm_kernels import (
    ast_beam_search_self_repair,
    parse_coding_spec,
    synthesize_parametric_solution,
)
from aureon.intelligence.unified_coding_engine import (
    audit_code_security,
    coding_system_status,
    is_unified_coding_prompt,
    run_isolated_python_verification,
    run_unified_coding_engine,
)
from aureon.operator.sovereign_autonomous_cognition import (
    SovereignAutonomousCognition,
    normalize_with_typos,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_normalize_with_typos_preserves_code_spans() -> None:
    prompt = (
        "Fix the bug in `rns_crt_matmul` and `LRUCache`:\n"
        "```python\n"
        "def binary_search(nums: list[int], target: int) -> int:\n"
        "    lo, hi = 0, len(nums)\n"
        "    return -1\n"
        "```\n"
    )
    norm, _fixes = normalize_with_typos(prompt)
    assert "`rns_crt_matmul`" in norm
    assert "`LRUCache`" in norm
    assert "def binary_search(nums: list[int], target: int) -> int:" in norm
    assert "lo, hi = 0, len(nums)" in norm


def test_security_auditor_blocks_unsafe_and_allows_safe_stdlib() -> None:
    safe_code = "import heapq, threading, ast, math\nfrom collections import OrderedDict\ndef f(x): return math.sqrt(x)\n"
    sec_ok = audit_code_security(safe_code)
    assert sec_ok["ok"] is True
    assert sec_ok["syntax_ok"] is True
    assert sec_ok["uses_eval_or_exec"] is False

    bad_sub = "import subprocess\ndef run(): return subprocess.check_output(['whoami'])\n"
    assert audit_code_security(bad_sub)["ok"] is False

    bad_eval = "def run(s): return eval(s)\n"
    sec_ev = audit_code_security(bad_eval)
    assert sec_ev["ok"] is False
    assert sec_ev["uses_eval_or_exec"] is True

    bad_dunder = "def esc(): return ().__class__.__bases__[0].__subclasses__()\n"
    assert audit_code_security(bad_dunder)["ok"] is False

    bad_env = "def leak(): return '.env'\n"
    assert audit_code_security(bad_env)["ok"] is False


def test_isolated_test_pilot_timeout_and_env_scrubbing(monkeypatch: Any) -> None:
    monkeypatch.setenv("AUREON_TEST_SECRET_SENTINEL", "top_secret_value_123")
    # 1. Verify infinite loop is terminated cleanly without hanging parent
    inf_res = run_isolated_python_verification("def hang():\n    while True:\n        pass\n", "hang()\n", timeout_s=1.5)
    assert inf_res["ok"] is False
    assert inf_res["timed_out"] is True

    # 2. Verify AUREON_* env vars are scrubbed from child subprocess
    scrub_res = run_isolated_python_verification(
        "def add(a, b): return a + b\n",
        "import os\nassert add(2, 3) == 5\nassert 'AUREON_TEST_SECRET_SENTINEL' not in os.environ\nassert not any(k.startswith('AUREON_') for k in os.environ)\n",
        timeout_s=4.0,
    )
    assert scrub_res["ok"] is True
    assert scrub_res["tests_passed"] == 3
    assert scrub_res["tests_total"] == 3


def test_ast_beam_search_multi_bug_self_repair() -> None:
    # 1. Two-bug binary search (hi=len(nums) off-by-one + lo=mid infinite loop)
    buggy_bs = (
        "def binary_search(nums: list[int], target: int) -> int:\n"
        "    lo, hi = 0, len(nums)\n"
        "    while lo <= hi:\n"
        "        mid = (lo + hi) // 2\n"
        "        if nums[mid] == target:\n"
        "            return mid\n"
        "        elif nums[mid] < target:\n"
        "            lo = mid\n"
        "        else:\n"
        "            hi = mid - 1\n"
        "    return -1\n"
    )
    bs_tests = (
        "assert binary_search([1, 3, 5, 7, 9], 9) == 4\n"
        "assert binary_search([1, 3, 5, 7, 9], 10) == -1\n"
        "assert binary_search([], 4) == -1\n"
        "assert binary_search([4], 4) == 0\n"
        "assert binary_search([1, 3, 5, 7, 9], 1) == 0\n"
    )
    bs_rep = ast_beam_search_self_repair(buggy_bs, bs_tests, run_isolated_python_verification, max_depth=3)
    assert bs_rep["ok"] is True
    assert bs_rep["unified_diff"].strip() != ""
    assert bs_rep["after_report"]["tests_passed"] == 5

    # 2. Two-bug Kadane max subarray (best=0 fails negatives + missing max(x, curr + x))
    buggy_kad = (
        "def max_subarray_sum(nums: list[int]) -> int:\n"
        "    best = 0\n"
        "    curr = 0\n"
        "    for x in nums:\n"
        "        curr = curr + x\n"
        "        if curr > best:\n"
        "            best = curr\n"
        "    return best\n"
    )
    kad_tests = (
        "assert max_subarray_sum([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6\n"
        "assert max_subarray_sum([-5, -2, -9]) == -2\n"
        "assert max_subarray_sum([7]) == 7\n"
        "try:\n"
        "    max_subarray_sum([])\n"
        "    raise AssertionError('expected ValueError')\n"
        "except ValueError:\n"
        "    pass\n"
    )
    kad_rep = ast_beam_search_self_repair(buggy_kad, kad_tests, run_isolated_python_verification, max_depth=3)
    assert kad_rep["ok"] is True
    assert kad_rep["unified_diff"].strip() != ""
    assert kad_rep["after_report"]["tests_passed"] == 4


def test_parametric_synthesis_tiers_1_to_5_and_custom_rename() -> None:
    assert vrdc.validate_registry(REPO_ROOT) == []

    # Custom function rename check (Tier 1)
    spec_pal = parse_coding_spec("Write a Python function `def check_pal_str(s: str) -> bool` for palindromes ignoring punctuation.")
    out_pal = synthesize_parametric_solution(spec_pal)
    assert out_pal is not None and out_pal["primary_symbol"] == "check_pal_str"
    assert "def check_pal_str(" in out_pal["code"]
    tp_pal = run_isolated_python_verification(
        out_pal["code"],
        'assert check_pal_str("No \'x\' in Nixon") is True\nassert check_pal_str("0P") is False\n',
    )
    assert tp_pal["ok"] is True

    # Tier 3: 16-thread TokenBucketLimiter concurrency race check
    spec_tb = parse_coding_spec("Implement a thread-safe Python class `TokenBucketLimiter(capacity, refill_rate, clock)`.")
    out_tb = synthesize_parametric_solution(spec_tb)
    assert out_tb is not None
    race_test = (
        "import threading\n"
        "lim = TokenBucketLimiter(25.0, 0.0, clock=lambda: 100.0)\n"
        "granted = []\n"
        "glock = threading.Lock()\n"
        "def worker():\n"
        "    local = sum(1 for _ in range(15) if lim.allow())\n"
        "    with glock:\n"
        "        granted.append(local)\n"
        "threads = [threading.Thread(target=worker) for _ in range(16)]\n"
        "for t in threads: t.start()\n"
        "for t in threads: t.join()\n"
        "assert sum(granted) == 25\n"
    )
    assert run_isolated_python_verification(out_tb["code"], race_test)["ok"] is True

    # Tier 5: Safe AST compiler (0 eval/exec + rejects exploit & exponent bomb)
    spec_ast = parse_coding_spec(
        "Write a safe Python expression evaluator `def compile_and_eval(expr: str, env=None)` using Python's ast module without calling eval."
    )
    out_ast = synthesize_parametric_solution(spec_ast)
    assert out_ast is not None
    sec_ast = audit_code_security(out_ast["code"])
    assert sec_ast["ok"] is True and sec_ast["uses_eval_or_exec"] is False

    # Tier 5: Carry-free RNS + CRT signed matmul exact verification
    spec_rns = parse_coding_spec(
        "Write `def rns_crt_matmul(a, b, moduli=(251, 241, 239, 233))` via residue arithmetic and Chinese Remainder Theorem."
    )
    out_rns = synthesize_parametric_solution(spec_rns)
    assert out_rns is not None
    rns_test = (
        "A = [[1200, -340, 55], [-810, 420, -90]]\n"
        "B = [[77, -19], [230, 510], [-41, 88]]\n"
        "expected = [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(2)] for i in range(2)]\n"
        "assert rns_crt_matmul(A, B) == expected\n"
    )
    assert run_isolated_python_verification(out_rns["code"], rns_test)["ok"] is True


def test_code_mycelia_zero_web_call_recall_and_cognition_route() -> None:
    assert is_unified_coding_prompt("Write a Python function `def is_palindrome(s: str) -> bool`") is True
    assert is_unified_coding_prompt("Write a short story about the Belfast crane banksman") is False

    # Run C4 (LRUCache) and C9 (TokenBucketLimiter) to populate 64-bit Godel-Prime Code Mycelia
    r_lru = run_unified_coding_engine(
        "Implement a Python class LRUCache(capacity: int) with O(1) get and put.",
        skip_llm_draft=True,
    )
    r_tb = run_unified_coding_engine(
        "Implement a thread-safe Python class TokenBucketLimiter(capacity: float, refill_rate: float, clock=time.monotonic).",
        skip_llm_draft=True,
    )
    assert r_lru["ok"] is True and r_lru["mycelia_fold"]["ok"] is True
    assert r_tb["ok"] is True and r_tb["mycelia_fold"]["ok"] is True

    # Now compose CachedRateLimitedStore from memory with 0 web calls & thickened conductance
    r_comp = run_unified_coding_engine(
        "From your verified code memory, compose a CachedRateLimitedStore(capacity, max_requests, refill_rate, clock) "
        "combining O(1) LRU caching with token-bucket rate limiting.",
        skip_llm_draft=True,
    )
    assert r_comp["ok"] is True
    rec = r_comp["mycelia_recall"]
    assert rec["hit"] is True
    assert rec["web_calls"] == 0
    assert rec["hop_count"] >= 2
    assert all(
        float(h.get("conductance_after", 0)) > float(h.get("conductance_before", 0))
        for h in rec["hits"]
    )

    st = coding_system_status()
    assert st["ok"] is True
    assert st["workforce_roles_count"] >= 9
    assert st["code_mycelia_simplices"] >= 3
    assert st["orders"] == 0

    # Preserve SovereignAutonomousCognition route compatibility
    cog = SovereignAutonomousCognition()
    fib_out = cog.reason("write me a python function that calculates fibonacci", peer_id="test_uc_peer")
    assert fib_out["ok"] is True
    assert fib_out["route"] == "sovereign_code_assistant"
    assert "def fibonacci" in fib_out["reply"]
    assert (fib_out.get("unified_coding") or {}).get("ok") is True


def test_pass26_senior_dev_multi_bug_doctest_zero_div_and_untested_file_self_repair() -> None:
    # 1. Multiplicative identity (`result = 0` with `*=`) + `range(1, n)` off-by-one
    rep_fact = run_unified_coding_engine(
        "Fix this buggy factorial:\n```python\n"
        "def factorial_iter(n: int) -> int:\n"
        "    result = 0\n"
        "    for i in range(1, n):\n"
        "        result *= i\n"
        "    return result\n"
        "assert factorial_iter(0) == 1\n"
        "assert factorial_iter(5) == 120\n"
        "```",
        skip_llm_draft=True,
    )
    assert rep_fact["ok"] is True and rep_fact["test_pilot"]["tests_passed"] == 2

    # 2. Dict `.values()` membership + `len(stack) > 0` -> `== 0`
    rep_br = run_unified_coding_engine(
        "Fix this bracket validator:\n```python\n"
        "def is_balanced(expr: str) -> bool:\n"
        "    pairs = {')': '(', ']': '[', '}': '{'}\n"
        "    stack = []\n"
        "    for ch in expr:\n"
        "        if ch in pairs:\n"
        "            stack.append(ch)\n"
        "        elif ch in pairs:\n"
        "            if not stack or stack.pop() != pairs[ch]:\n"
        "                return False\n"
        "    return len(stack) > 0\n"
        'assert is_balanced("([{}])") is True\n'
        'assert is_balanced("([)]") is False\n'
        'assert is_balanced("") is True\n'
        "```",
        skip_llm_draft=True,
    )
    assert rep_br["ok"] is True and rep_br["test_pilot"]["tests_passed"] == 3

    # 3. Reverse `len(values) - 1 -> len(values)` + `ZeroDivisionError` denominator guard
    rep_wa = run_unified_coding_engine(
        "Fix this weighted average function:\n```python\n"
        "def weighted_average(values: list[float], weights: list[float]) -> float:\n"
        "    total_val = 0.0\n"
        "    total_w = 0.0\n"
        "    for idx in range(len(values) - 1):\n"
        "        total_val += values[idx] * weights[idx]\n"
        "        total_w += weights[idx]\n"
        "    return total_val / total_w\n"
        "assert weighted_average([10.0, 20.0], [1.0, 3.0]) == 17.5\n"
        "assert weighted_average([], []) == 0.0\n"
        "```",
        skip_llm_draft=True,
    )
    assert rep_wa["ok"] is True and rep_wa["test_pilot"]["tests_passed"] == 2

    # 4. Doctest-only `>>>` extraction + swapped branch return repair
    rep_dt = run_unified_coding_engine(
        'Repair this function:\n```python\n'
        "def clamp_value(val: float, lo: float, hi: float) -> float:\n"
        '    """Clamp val.\n'
        "    >>> clamp_value(5, 0, 10)\n"
        "    5\n"
        "    >>> clamp_value(-3, 0, 10)\n"
        "    0\n"
        "    >>> clamp_value(25, 0, 10)\n"
        "    10\n"
        '    """\n'
        "    if val < lo:\n"
        "        return hi\n"
        "    if val > hi:\n"
        "        return lo\n"
        "    return val\n"
        "```",
        skip_llm_draft=True,
    )
    assert rep_dt["ok"] is True and rep_dt["test_pilot"]["tests_passed"] == 3

    # 5. Zero-test standalone module repair (auto-synthesized smoke test catches NameError typo!)
    rep_notest = run_unified_coding_engine(
        "Repair and verify:\n```python\n"
        "def format_greeting(user_name: str) -> str:\n"
        "    cleaned = user_name.strip().title()\n"
        '    return f"Hello, {cleand}!"\n'
        "```",
        skip_llm_draft=True,
    )
    assert rep_notest["ok"] is True and "cleaned" in rep_notest["verified_code"] and "{cleand}" not in rep_notest["verified_code"]


def test_pass28_merge_intervals_topo_sort_and_inline_average_repair() -> None:
    # 1. `merge_intervals` must outrank `intervals_overlap` and preserve list/tuple item shape
    r_mi = run_unified_coding_engine(
        "Write a Python function merge_intervals(intervals) that merges overlapping [start, end] pairs.",
        skip_llm_draft=True,
        allow_otf_network=False,
    )
    assert r_mi["ok"] is True
    assert r_mi["problem_family"] == "merge_intervals"
    assert r_mi["primary_symbol"] == "merge_intervals"
    assert r_mi["test_pilot"]["ok"] is True
    ns_mi: dict[str, object] = {}
    exec(r_mi["verified_code"], ns_mi)
    fn_mi = ns_mi["merge_intervals"]
    assert callable(fn_mi)
    assert fn_mi([[1, 3], [8, 10], [2, 6]]) == [[1, 6], [8, 10]]
    assert fn_mi([(1, 3), (2, 6)]) == [(1, 6)]

    # 2. 1-arg `topological_sort(graph)` preserves name, handles adjacency dict, raises ValueError on cycle,
    #    and preserves backwards-compatible 2-arg `(nodes, dependencies)` mode
    r_ts = run_unified_coding_engine(
        "Write a Python function topological_sort(graph) that detects cycles and raises ValueError on a cycle.",
        skip_llm_draft=True,
        allow_otf_network=False,
    )
    assert r_ts["ok"] is True
    assert r_ts["primary_symbol"] == "topological_sort"
    assert r_ts["test_pilot"]["ok"] is True
    ns_ts: dict[str, object] = {}
    exec(r_ts["verified_code"], ns_ts)
    fn_ts = ns_ts["topological_sort"]
    assert callable(fn_ts)
    assert fn_ts({"a": ["b", "c"], "b": ["c"], "c": []}) == ["a", "b", "c"]
    assert fn_ts(["a", "b", "c"], [("a", "b"), ("b", "c")]) == ["a", "b", "c"]

    # 3. Zero-assertion inline `average(nums)` repair guards empty list -> 0.0 instead of ZeroDivisionError
    r_avg = run_unified_coding_engine(
        "Fix this buggy Python function:\n```python\n"
        "def average(nums):\n"
        "    total = 0\n"
        "    for x in nums:\n"
        "        total += x\n"
        "    return total / len(nums)\n"
        "```\nso an empty list returns 0.0 instead of ZeroDivisionError.",
        skip_llm_draft=True,
        allow_otf_network=False,
    )
    assert r_avg["ok"] is True
    assert r_avg["test_pilot"]["ok"] is True
    ns_avg: dict[str, object] = {}
    exec(r_avg["verified_code"], ns_avg)
    fn_avg = ns_avg["average"]
    assert callable(fn_avg)
    assert fn_avg([]) == 0.0
    assert fn_avg([10, 20, 30]) == 20.0


def test_playable_tkinter_arcade_game_kernels_and_security_audit() -> None:
    for prompt, expected_cls, expected_fam in (
        ("can you build me a playable rocket ship game were you have to blow up astriods", "SpaceShooterGame", "arcade_shooter_game"),
        ("can you build me a simple snake game in python", "SnakeGame", "snake_grid_game"),
        ("write a python tic tac toe game", "TicTacToeGame", "tic_tac_toe_game"),
    ):
        res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
        assert res["ok"] is True
        assert res["problem_family"] == expected_fam
        assert res["security_audit"]["ok"] is True
        assert res["test_pilot"]["ok"] is True
        code = res["verified_code"]
        assert f"class {expected_cls}" in code
        assert "def launch_gui_window" in code
        assert "import tkinter as tk" in code
        assert 'if __name__ == "__main__":' in code



