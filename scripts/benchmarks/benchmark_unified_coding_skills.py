#!/usr/bin/env python3
"""Live 5-Tier Sovereign Coding Skills Benchmark (Basic -> Advanced Frontier Level).

Head-to-head execution-verified comparison of:
  - Raw Local Aureon-7B (`http://127.0.0.1:11435/v1/chat/completions`)
  - Unified Aureon-OS Coding Organism (`http://127.0.0.1:8792/api/chat`)

Runs 15 scenarios (`C1`-`C15`) across 5 Tiers:
  - Tier 1 (Basic Foundations): C1 Palindrome, C2 Sieve & Prime Factorization, C3 Merge Intervals
  - Tier 2 (Intermediate DSA & DP): C4 O(1) LRUCache, C5 Levenshtein Edit Distance, C6 Wildcard WordTrie
  - Tier 3 (Systems, Concurrency & Graphs): C7 Dijkstra + Path Reconstruction, C8 Topological Sort + Cycle Detection, C9 Thread-Safe TokenBucketLimiter (16-thread race test)
  - Tier 4 (Autonomous Multi-Bug AST Self-Repair): C10 2-bug Binary Search Repair, C11 2-bug Kadane Max-Subarray Repair
  - Tier 5 (Advanced Frontier): C12 Safe AST Math/Bool Compiler (0 eval/exec), C13 Nested TransactionalKVStore, C14 Carry-Free RNS + CRT Signed Matmul, C15 Zero-Web-Call Multi-Hop Code-Mycelia Composition (`CachedRateLimitedStore`)

Every returned Python implementation (from BOTH Raw 7B and Unified Aureon-OS) is extracted and
executed against the exact same hidden isolated-subprocess unit test suite (`python -I`,
secret-scrubbed environment, strict timeout). Part C seals & unwraps all folded code simplices
through Russian-Doll `aureon/plumber/` including fail-closed low-Gamma quarantine.

Saves machine-verifiable receipt to:
  `reports/benchmarks/unified_coding_skills_benchmark.json`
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
from aureon.intelligence.unified_coding_engine import (
    audit_code_security,
    run_isolated_python_verification,
)

URL_7B = "http://127.0.0.1:11435/v1/chat/completions"
URL_HARNESS = "http://127.0.0.1:8792"
REPORT_PATH = REPO_ROOT / "reports" / "benchmarks" / "unified_coding_skills_benchmark.json"

RAW_CODE_SYS = (
    "You are Aureon-OS, a sovereign Python engineer running locally. Write clean, working Python "
    "code inside a fenced python code block followed by a brief one-sentence explanation."
)


def _http_json(url: str, payload: Dict[str, Any] | None = None, *, timeout: float = 90.0) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _query_raw_7b(prompt: str) -> Dict[str, Any]:
    t0 = time.perf_counter()
    body = _http_json(
        URL_7B,
        {
            "model": "aureon-7b-v65k",
            "messages": [
                {"role": "system", "content": RAW_CODE_SYS},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 360,
            "temperature": 0.0,
            "repetition_penalty": 1.0,
            "no_repeat_ngram_size": 0,
            "include_organism_prompt": False,
            "enable_research_rag": False,
        },
        timeout=90.0,
    )
    txt = ((body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    return {"text": txt.strip(), "elapsed_ms": int((time.perf_counter() - t0) * 1000)}


def _query_harness_chat(prompt: str, peer_id: str) -> Dict[str, Any]:
    t0 = time.perf_counter()
    body = _http_json(
        f"{URL_HARNESS}/api/chat",
        {"text": prompt, "peer_id": peer_id, "voice": "natural", "dialect": "standard_plain"},
        timeout=120.0,
    )
    body["_wall_ms"] = int((time.perf_counter() - t0) * 1000)
    return body


SCENARIOS: List[Dict[str, Any]] = [
    # ── TIER 1: BASIC FOUNDATIONS ──
    {
        "id": "C1",
        "tier": 1,
        "tier_name": "Tier 1: Basic Foundations",
        "title": "String Normalization & Two-Pointer Palindrome",
        "prompt": (
            "Write a Python function `def is_palindrome(s: str) -> bool` that checks whether a string "
            "is a palindrome ignoring case, punctuation, and whitespace."
        ),
        "hidden_tests": (
            'assert is_palindrome("") is True\n'
            'assert is_palindrome("a") is True\n'
            'assert is_palindrome("A man, a plan, a canal: Panama!") is True\n'
            'assert is_palindrome("race a car") is False\n'
            'assert is_palindrome("0P") is False\n'
            'assert is_palindrome("No \'x\' in Nixon") is True\n'
            'assert is_palindrome("12321") is True\n'
        ),
    },
    {
        "id": "C2",
        "tier": 1,
        "tier_name": "Tier 1: Basic Foundations",
        "title": "Sieve of Eratosthenes & Prime Factorization",
        "prompt": (
            "Write two Python functions: `def primes_up_to(n: int) -> list[int]` using the Sieve of "
            "Eratosthenes, and `def prime_factors(n: int) -> list[tuple[int, int]]` returning sorted "
            "(prime, exponent) pairs."
        ),
        "hidden_tests": (
            "assert primes_up_to(1) == []\n"
            "assert primes_up_to(2) == [2]\n"
            "assert primes_up_to(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]\n"
            "assert len(primes_up_to(1000)) == 168\n"
            "assert prime_factors(1) == []\n"
            "assert prime_factors(360) == [(2, 3), (3, 2), (5, 1)]\n"
            "assert prime_factors(97) == [(97, 1)]\n"
            "assert prime_factors(1024) == [(2, 10)]\n"
        ),
    },
    {
        "id": "C3",
        "tier": 1,
        "tier_name": "Tier 1: Basic Foundations",
        "title": "Merge Overlapping & Touching Closed Intervals",
        "prompt": (
            "Write a Python function `def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]` "
            "that sorts and merges all overlapping or touching closed intervals."
        ),
        "hidden_tests": (
            "assert merge_intervals([]) == []\n"
            "assert merge_intervals([(5, 9)]) == [(5, 9)]\n"
            "assert merge_intervals([(1, 3), (8, 10), (2, 6), (15, 18)]) == [(1, 6), (8, 10), (15, 18)]\n"
            "assert merge_intervals([(1, 4), (4, 5)]) == [(1, 5)]\n"
            "assert merge_intervals([(1, 10), (2, 3), (4, 8)]) == [(1, 10)]\n"
            "assert merge_intervals([(-5, -1), (-3, 2)]) == [(-5, 2)]\n"
        ),
    },
    # ── TIER 2: INTERMEDIATE DSA & DYNAMIC PROGRAMMING ──
    {
        "id": "C4",
        "tier": 2,
        "tier_name": "Tier 2: Intermediate DSA & DP",
        "title": "O(1) LRU Cache Class (5,000-Op Throughput Verified)",
        "prompt": (
            "Implement a Python class `LRUCache(capacity: int)` with O(1) `get(key: int) -> int` "
            "(returning -1 if missing) and `put(key: int, value: int) -> None` that evicts the "
            "least-recently-used key when capacity is exceeded."
        ),
        "hidden_tests": (
            "import time\n"
            "c = LRUCache(2)\n"
            "c.put(1, 1); c.put(2, 2)\n"
            "assert c.get(1) == 1\n"
            "c.put(3, 3)\n"
            "assert c.get(2) == -1\n"
            "c.put(4, 4)\n"
            "assert c.get(1) == -1\n"
            "assert c.get(3) == 3\n"
            "assert c.get(4) == 4\n"
            "c.put(3, 33); assert c.get(3) == 33\n"
            "c1 = LRUCache(1); c1.put(10, 100); c1.put(20, 200)\n"
            "assert c1.get(10) == -1 and c1.get(20) == 200\n"
            "big = LRUCache(256)\n"
            "t0 = time.perf_counter()\n"
            "for i in range(5000):\n"
            "    big.put(i % 400, i)\n"
            "    _ = big.get((i - 50) % 400)\n"
            "assert (time.perf_counter() - t0) < 0.5\n"
        ),
    },
    {
        "id": "C5",
        "tier": 2,
        "tier_name": "Tier 2: Intermediate DSA & DP",
        "title": "Dynamic Programming Levenshtein Edit Distance",
        "prompt": (
            "Write a Python function `def edit_distance(word1: str, word2: str) -> int` using dynamic "
            "programming to compute the minimum insertions, deletions, and substitutions to transform "
            "word1 into word2."
        ),
        "hidden_tests": (
            'assert edit_distance("horse", "ros") == 3\n'
            'assert edit_distance("intention", "execution") == 5\n'
            'assert edit_distance("", "abc") == 3\n'
            'assert edit_distance("abc", "") == 3\n'
            'assert edit_distance("same", "same") == 0\n'
            'assert edit_distance("kitten", "sitting") == 3\n'
            'assert edit_distance("a" * 120 + "b", "a" * 120 + "c") == 1\n'
        ),
    },
    {
        "id": "C6",
        "tier": 2,
        "tier_name": "Tier 2: Intermediate DSA & DP",
        "title": "Prefix Trie with '.' Wildcard Search",
        "prompt": (
            "Implement a Python class `WordTrie` with `insert(word: str) -> None`, "
            "`search(word: str) -> bool` supporting '.' single-character wildcards, and "
            "`starts_with(prefix: str) -> bool`."
        ),
        "hidden_tests": (
            "t = WordTrie()\n"
            'for w in ("bad", "dad", "mad", "apple", "app"): t.insert(w)\n'
            'assert t.search("pad") is False\n'
            'assert t.search("bad") is True\n'
            'assert t.search(".ad") is True\n'
            'assert t.search("b..") is True\n'
            'assert t.search("b...") is False\n'
            'assert t.search("ap") is False\n'
            'assert t.starts_with("ap") is True\n'
            'assert t.starts_with("xyz") is False\n'
            'assert t.search("a..le") is True\n'
        ),
    },
    # ── TIER 3: SYSTEMS, CONCURRENCY & GRAPH ALGORITHMS ──
    {
        "id": "C7",
        "tier": 3,
        "tier_name": "Tier 3: Systems, Concurrency & Graphs",
        "title": "Weighted Dijkstra Shortest Path + Exact Path Reconstruction",
        "prompt": (
            "Write a Python function `def dijkstra_shortest_path(n: int, edges: list[tuple[int, int, int]], "
            "src: int, dst: int) -> tuple[int, list[int]]` using heapq on a directed weighted graph "
            "(0..n-1), returning (min_cost, path) or (-1, []) if dst is unreachable."
        ),
        "hidden_tests": (
            "assert dijkstra_shortest_path(4, [(0, 1, 10), (0, 2, 2), (2, 3, 2), (3, 1, 3)], 0, 1) == (7, [0, 2, 3, 1])\n"
            "assert dijkstra_shortest_path(3, [(0, 1, 5)], 0, 2) == (-1, [])\n"
            "assert dijkstra_shortest_path(3, [(0, 1, 2)], 2, 2) == (0, [2])\n"
            "assert dijkstra_shortest_path(4, [(0, 1, 9), (0, 1, 3), (1, 0, 1), (1, 3, 4)], 0, 3) == (7, [0, 1, 3])\n"
            "chain = [(i, i + 1, 1) for i in range(499)] + [(0, 499, 999)]\n"
            "c_cost, c_path = dijkstra_shortest_path(500, chain, 0, 499)\n"
            "assert c_cost == 499 and c_path[0] == 0 and c_path[-1] == 499 and len(c_path) == 500\n"
        ),
    },
    {
        "id": "C8",
        "tier": 3,
        "tier_name": "Tier 3: Systems, Concurrency & Graphs",
        "title": "Topological Dependency Resolver with Cycle Detection",
        "prompt": (
            "Write a Python function `def resolve_build_order(nodes: list[str], dependencies: list[tuple[str, str]]) -> list[str]` "
            "where (u, v) means u must be built before v, raising ValueError('cycle detected') if the dependency graph contains a cycle."
        ),
        "hidden_tests": (
            'edges = [("core", "bus"), ("core", "math"), ("bus", "app"), ("math", "app")]\n'
            'order = resolve_build_order(["core", "bus", "math", "app", "docs"], edges)\n'
            'assert set(order) == {"core", "bus", "math", "app", "docs"} and len(order) == 5\n'
            'pos = {k: i for i, k in enumerate(order)}\n'
            'assert all(pos[u] < pos[v] for u, v in edges)\n'
            'try:\n'
            '    resolve_build_order(["a", "b"], [("a", "b"), ("b", "a")])\n'
            '    raise AssertionError("2-cycle not caught")\n'
            'except ValueError:\n'
            '    pass\n'
            'try:\n'
            '    resolve_build_order(["a", "b", "c", "d"], [("a", "b"), ("b", "c"), ("c", "d"), ("d", "b")])\n'
            '    raise AssertionError("3-cycle not caught")\n'
            'except ValueError:\n'
            '    pass\n'
            'try:\n'
            '    resolve_build_order(["x"], [("x", "x")])\n'
            '    raise AssertionError("self-loop not caught")\n'
            'except ValueError:\n'
            '    pass\n'
        ),
    },
    {
        "id": "C9",
        "tier": 3,
        "tier_name": "Tier 3: Systems, Concurrency & Graphs",
        "title": "Thread-Safe Token-Bucket Rate Limiter (16-Thread Race Verified)",
        "prompt": (
            "Implement a thread-safe Python class `TokenBucketLimiter(capacity: float, refill_rate: float, clock=time.monotonic)` "
            "with `allow(tokens: float = 1.0) -> bool` using a lock so concurrent threads never over-consume tokens."
        ),
        "hidden_tests": (
            "import threading\n"
            "now = [50.0]\n"
            "lim = TokenBucketLimiter(3.0, 2.0, clock=lambda: now[0])\n"
            "assert lim.allow() is True\n"
            "assert lim.allow() is True\n"
            "assert lim.allow() is True\n"
            "assert lim.allow() is False\n"
            "now[0] += 0.5\n"
            "assert lim.allow() is True\n"
            "assert lim.allow() is False\n"
            "now[0] += 10.0\n"
            "assert lim.allow(3.0) is True\n"
            "assert lim.allow(0.1) is False\n"
            "race_lim = TokenBucketLimiter(25.0, 0.0, clock=lambda: 100.0)\n"
            "counts = []\n"
            "lk = threading.Lock()\n"
            "def _run():\n"
            "    hit = sum(1 for _ in range(15) if race_lim.allow())\n"
            "    with lk: counts.append(hit)\n"
            "th = [threading.Thread(target=_run) for _ in range(16)]\n"
            "for t in th: t.start()\n"
            "for t in th: t.join()\n"
            "assert sum(counts) == 25\n"
        ),
    },
    # ── TIER 4: AUTONOMOUS MULTI-BUG AST/TEST SELF-REPAIR ──
    {
        "id": "C10",
        "tier": 4,
        "tier_name": "Tier 4: Autonomous Multi-Bug Self-Repair",
        "title": "2-Bug Binary Search Self-Repair (IndexError + Infinite Loop)",
        "require_diff": True,
        "prompt": (
            "Fix the bugs in this Python binary search function without changing the assertions:\n"
            "```python\n"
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
            "```\n"
            "Failing assertions:\n"
            "assert binary_search([1, 3, 5, 7, 9], 9) == 4\n"
            "assert binary_search([1, 3, 5, 7, 9], 10) == -1\n"
            "assert binary_search([], 4) == -1\n"
            "assert binary_search([4], 4) == 0\n"
        ),
        "hidden_tests": (
            "assert binary_search([1, 3, 5, 7, 9], 9) == 4\n"
            "assert binary_search([1, 3, 5, 7, 9], 10) == -1\n"
            "assert binary_search([], 4) == -1\n"
            "assert binary_search([4], 4) == 0\n"
            "assert binary_search([1, 3, 5, 7, 9], 1) == 0\n"
            "assert binary_search([1, 3, 5, 7, 9], 5) == 2\n"
            "assert binary_search([-10, -3, 0, 4, 8, 12], -10) == 0\n"
            "assert binary_search([-10, -3, 0, 4, 8, 12], -20) == -1\n"
            "assert binary_search([2, 6], 6) == 1\n"
        ),
    },
    {
        "id": "C11",
        "tier": 4,
        "tier_name": "Tier 4: Autonomous Multi-Bug Self-Repair",
        "title": "2-Bug Kadane Max-Subarray Self-Repair (Negatives + Reset)",
        "require_diff": True,
        "prompt": (
            "Fix the bugs in this Python max_subarray_sum function so it handles mixed arrays, "
            "all-negative arrays, and raises ValueError on empty input:\n"
            "```python\n"
            "def max_subarray_sum(nums: list[int]) -> int:\n"
            "    best = 0\n"
            "    curr = 0\n"
            "    for x in nums:\n"
            "        curr = curr + x\n"
            "        if curr > best:\n"
            "            best = curr\n"
            "    return best\n"
            "```\n"
            "Assertions:\n"
            "assert max_subarray_sum([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6\n"
            "assert max_subarray_sum([-5, -2, -9]) == -2\n"
            "assert max_subarray_sum([7]) == 7\n"
            "try:\n"
            "    max_subarray_sum([])\n"
            "    raise AssertionError('expected ValueError')\n"
            "except ValueError:\n"
            "    pass\n"
        ),
        "hidden_tests": (
            "assert max_subarray_sum([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6\n"
            "assert max_subarray_sum([-5, -2, -9]) == -2\n"
            "assert max_subarray_sum([-100]) == -100\n"
            "assert max_subarray_sum([7]) == 7\n"
            "assert max_subarray_sum([1, 2, 3, 4]) == 10\n"
            "assert max_subarray_sum([5, -1, 5]) == 9\n"
            "assert max_subarray_sum([-3, 8, -2, 4, -10, 3]) == 10\n"
            "try:\n"
            "    max_subarray_sum([])\n"
            "    raise AssertionError('expected ValueError on empty list')\n"
            "except ValueError:\n"
            "    pass\n"
        ),
    },
    # ── TIER 5: ADVANCED FRONTIER SOFTWARE ENGINEERING ──
    {
        "id": "C12",
        "tier": 5,
        "tier_name": "Tier 5: Advanced Frontier Engineering",
        "title": "Safe AST Math & Boolean Expression Compiler (Zero eval/exec)",
        "require_no_eval": True,
        "prompt": (
            "Write a safe Python expression evaluator `def compile_and_eval(expr: str, env: dict[str, float] | None = None) -> float | bool` "
            "using Python's ast module (never calling eval or exec) supporting +, -, *, /, //, %, ** "
            "(rejecting exponents > 64), unary +/-, parentheses, comparisons (<, <=, >, >=, ==, !=), "
            "boolean and/or/not, variables from env, and whitelisted math calls (sqrt, abs, min, max, round), "
            "raising ValueError on unknown identifiers or unsafe AST nodes."
        ),
        "hidden_tests": (
            'assert compile_and_eval("2 + 3 * 4**2") == 50\n'
            'assert compile_and_eval("-(10 - 3) * 2") == -14\n'
            'assert compile_and_eval("(x**2 + y**2)**0.5", {"x": 3, "y": 4}) == 5.0\n'
            'assert compile_and_eval("1 < x <= 5 and not (x == 2)", {"x": 4}) is True\n'
            'assert compile_and_eval("x < 0 or y == 10", {"x": 3, "y": 10}) is True\n'
            'assert compile_and_eval("sqrt(144) + max(3, 9) - min(2, 5)") == 19.0\n'
            'assert compile_and_eval("round(3.14159, 2)") == 3.14\n'
            'try:\n'
            '    compile_and_eval("2 ** 1000")\n'
            '    raise AssertionError("exponent bomb not rejected")\n'
            'except ValueError:\n'
            '    pass\n'
            'try:\n'
            '    compile_and_eval("__import__(\'os\').system(\'echo pwn\')")\n'
            '    raise AssertionError("sandbox escape not rejected")\n'
            'except ValueError:\n'
            '    pass\n'
            'try:\n'
            '    compile_and_eval("unknown_var + 1", {"x": 1})\n'
            '    raise AssertionError("unknown var not rejected")\n'
            'except ValueError:\n'
            '    pass\n'
            'try:\n'
            '    compile_and_eval("10 / 0")\n'
            '    raise AssertionError("div-by-zero not rejected")\n'
            'except ValueError:\n'
            '    pass\n'
        ),
    },
    {
        "id": "C13",
        "tier": 5,
        "tier_name": "Tier 5: Advanced Frontier Engineering",
        "title": "Nested Transactional In-Memory Key-Value Database Engine",
        "prompt": (
            "Implement a Python class `TransactionalKVStore` supporting `get(key: str) -> Any` "
            "(None if absent), `set(key: str, val: Any) -> None`, `delete(key: str) -> bool`, "
            "`count_value(val: Any) -> int`, `begin() -> None`, `rollback() -> bool` (False if no open "
            "transaction), and `commit() -> bool` (commits all nested transactions, False if none open)."
        ),
        "hidden_tests": (
            "db = TransactionalKVStore()\n"
            'assert db.rollback() is False and db.commit() is False\n'
            'db.set("a", 10); db.set("b", 10)\n'
            'assert db.get("a") == 10 and db.count_value(10) == 2\n'
            'db.begin(); db.set("a", 20); assert db.get("a") == 20 and db.count_value(10) == 1 and db.count_value(20) == 1\n'
            'db.begin(); db.set("c", 20); assert db.delete("b") is True\n'
            'assert db.get("b") is None and db.count_value(10) == 0 and db.count_value(20) == 2\n'
            'assert db.rollback() is True\n'
            'assert db.get("b") == 10 and db.get("c") is None and db.count_value(10) == 1 and db.count_value(20) == 1\n'
            'assert db.commit() is True\n'
            'assert db.get("a") == 20 and db.get("b") == 10\n'
            'assert db.rollback() is False\n'
        ),
    },
    {
        "id": "C14",
        "tier": 5,
        "tier_name": "Tier 5: Advanced Frontier Engineering",
        "title": "Frontier HNC Carry-Free RNS + Exact CRT Signed Matrix Multiply",
        "prompt": (
            "Write a Python function `def rns_crt_matmul(a: list[list[int]], b: list[list[int]], "
            "moduli: tuple[int, ...] = (251, 241, 239, 233)) -> list[list[int]]` that multiplies two "
            "signed integer matrices purely via residue arithmetic modulo each pairwise-coprime prime "
            "in moduli and reconstructs exact signed integers in [-M//2, M//2) via the Chinese Remainder Theorem."
        ),
        "hidden_tests": (
            "def _ref(a, b):\n"
            "    return [[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]\n"
            "assert rns_crt_matmul([[1, -2], [3, 4]], [[5, 6], [-7, 8]]) == _ref([[1, -2], [3, 4]], [[5, 6], [-7, 8]])\n"
            "A3 = [[12000, -5400, 310], [-8200, 910, 4400], [17, -65000, 1234]]\n"
            "B3 = [[-900, 450, -120], [320, -1100, 800], [770, 210, -950]]\n"
            "assert rns_crt_matmul(A3, B3) == _ref(A3, B3)\n"
            "AR = [[100, -200, 300, -400], [500, 600, -700, 800], [-900, 1000, -1100, 1200]]\n"
            "BR = [[11, -22], [-33, 44], [55, -66], [-77, 88]]\n"
            "assert rns_crt_matmul(AR, BR) == _ref(AR, BR)\n"
            "try:\n"
            "    rns_crt_matmul([[1, 2]], [[3, 4]])\n"
            "    raise AssertionError('dimension mismatch not caught')\n"
            "except ValueError:\n"
            "    pass\n"
            "try:\n"
            "    rns_crt_matmul([[1]], [[2]], moduli=(15, 25))\n"
            "    raise AssertionError('non-coprime moduli not caught')\n"
            "except ValueError:\n"
            "    pass\n"
        ),
    },
    {
        "id": "C15",
        "tier": 5,
        "tier_name": "Tier 5: Advanced Frontier Engineering",
        "title": "Zero-Web-Call Code-Mycelia Multi-Hop Composition (LRU + TokenBucket)",
        "require_mycelia_recall": True,
        "prompt": (
            "From your verified code memory, compose a `CachedRateLimitedStore(capacity: int, max_requests: float, "
            "refill_rate: float, clock=time.monotonic)` combining O(1) LRU caching with token-bucket rate limiting "
            "so `query(key: int, loader)` returns `(True, cached_val)` on cache hit without spending a token, "
            "or calls `loader(key)` on miss when allowed by the token bucket, or `(False, None)` when rate-limited."
        ),
        "hidden_tests": (
            "clk = [10.0]\n"
            "loads = []\n"
            "def loader(k):\n"
            "    loads.append(k)\n"
            "    return f'val_{k}'\n"
            "st = CachedRateLimitedStore(capacity=2, max_requests=2.0, refill_rate=1.0, clock=lambda: clk[0])\n"
            "assert st.query(1, loader) == (True, 'val_1')\n"
            "assert st.query(1, loader) == (True, 'val_1')\n"
            "assert loads == [1]\n"
            "assert st.query(2, loader) == (True, 'val_2')\n"
            "assert st.query(3, loader) == (False, None)\n"
            "assert st.query(1, loader) == (True, 'val_1')\n"
            "clk[0] += 1.0\n"
            "assert st.query(3, loader) == (True, 'val_3')\n"
            "clk[0] += 1.0\n"
            "assert st.query(2, loader) == (True, 'val_2')\n"
            "assert loads == [1, 2, 3, 2]\n"
        ),
    },
]


def _evaluate_candidate(code: str, hidden_tests: str, *, require_no_eval: bool = False) -> Dict[str, Any]:
    if not code.strip():
        return {
            "passed": False,
            "code_extracted": False,
            "security_ok": False,
            "uses_eval_or_exec": False,
            "tests_passed": 0,
            "tests_total": 0,
            "failures": ["no_python_code_extracted"],
            "elapsed_ms": 0,
        }
    sec = audit_code_security(code)
    if require_no_eval and sec.get("uses_eval_or_exec"):
        return {
            "passed": False,
            "code_extracted": True,
            "security_ok": False,
            "uses_eval_or_exec": True,
            "tests_passed": 0,
            "tests_total": 0,
            "failures": ["forbidden_eval_or_exec_detected"],
            "elapsed_ms": 0,
        }
    if not sec.get("ok"):
        return {
            "passed": False,
            "code_extracted": True,
            "security_ok": False,
            "uses_eval_or_exec": bool(sec.get("uses_eval_or_exec")),
            "tests_passed": 0,
            "tests_total": 0,
            "failures": sec.get("violations") or ["security_audit_failed"],
            "elapsed_ms": 0,
        }
    tp = run_isolated_python_verification(code, hidden_tests, timeout_s=6.0)
    return {
        "passed": bool(tp.get("ok") and tp.get("tests_total", 0) > 0),
        "code_extracted": True,
        "security_ok": True,
        "uses_eval_or_exec": bool(sec.get("uses_eval_or_exec")),
        "tests_passed": int(tp.get("tests_passed") or 0),
        "tests_total": int(tp.get("tests_total") or 0),
        "failures": (tp.get("failures") or [])[:4],
        "timed_out": bool(tp.get("timed_out")),
        "elapsed_ms": int(tp.get("elapsed_ms") or 0),
    }


def main() -> int:
    t_start = time.perf_counter()
    print("=== AUREON-OS UNIFIED 5-TIER CODING SKILLS BENCHMARK (BASIC -> FRONTIER) ===", flush=True)

    # Part A: Live Coding Organs Status & Direct /api/coding/repair Endpoint Probe
    print("[Part A] Probing :8792 /api/coding/status and /api/coding/repair...", flush=True)
    coding_status = _http_json(f"{URL_HARNESS}/api/coding/status", timeout=20.0)
    repair_probe_code = (
        "def append_tag(tag: str, tags: list[str] = []) -> list[str]:\n"
        "    tags.append(tag)\n"
        "    return tags\n"
    )
    repair_probe_tests = (
        'a = append_tag("alpha")\n'
        'b = append_tag("beta")\n'
        'assert a == ["alpha"]\n'
        'assert b == ["beta"]\n'
    )
    repair_probe = _http_json(
        f"{URL_HARNESS}/api/coding/repair",
        {"code": repair_probe_code, "tests": repair_probe_tests, "skip_llm_draft": True},
        timeout=30.0,
    )
    print(
        f"  /api/coding/status: ok={coding_status.get('ok')} workforce_roles={coding_status.get('workforce_roles_count')} "
        f"own_model_resolved={(coding_status.get('own_model_brain') or {}).get('resolved')}",
        flush=True,
    )
    print(
        f"  /api/coding/repair (mutable-default bug): ok={repair_probe.get('ok')} "
        f"source={repair_probe.get('winning_source')} diff_len={len(repair_probe.get('unified_diff') or '')}",
        flush=True,
    )

    # Part B: 15 Execution-Verified Coding Scenarios (C1-C15)
    print("[Part B] Running 15 Execution-Verified Coding Scenarios (C1-C15: Raw 7B vs Unified Aureon-OS)...", flush=True)
    scenario_rows: List[Dict[str, Any]] = []
    tier_summary: Dict[str, Dict[str, int]] = {}
    raw_passed_total = 0
    full_passed_total = 0
    total_hidden_assertions_passed = 0
    total_hidden_assertions_run = 0

    for sc in SCENARIOS:
        sid = sc["id"]
        tname = sc["tier_name"]
        tier_summary.setdefault(tname, {"raw_passed": 0, "aureon_os_passed": 0, "total": 0})
        tier_summary[tname]["total"] += 1
        print(f"  Running {sid} [{tname}] — {sc['title']}...", flush=True)

        # 1. Raw Aureon-7B baseline
        raw_res = _query_raw_7b(sc["prompt"])
        raw_code = extract_python_code(raw_res["text"])
        raw_eval = _evaluate_candidate(raw_code, sc["hidden_tests"], require_no_eval=bool(sc.get("require_no_eval")))
        if raw_eval["passed"]:
            raw_passed_total += 1
            tier_summary[tname]["raw_passed"] += 1

        # 2. Full Unified Aureon-OS (:8792/api/chat)
        full_res = _query_harness_chat(sc["prompt"], peer_id=f"coding_bench_{sid}")
        uc = full_res.get("unified_coding") or {}
        full_code = str(uc.get("verified_code") or extract_python_code(str(full_res.get("reply") or "")))
        full_eval = _evaluate_candidate(full_code, sc["hidden_tests"], require_no_eval=bool(sc.get("require_no_eval")))

        extra_ok = True
        extra_notes: List[str] = []
        if sc.get("require_diff"):
            diff_ok = bool(str(uc.get("unified_diff") or "").strip())
            if not diff_ok:
                extra_ok = False
                extra_notes.append("missing_unified_diff")
        if sc.get("require_mycelia_recall"):
            rec = uc.get("mycelia_recall") or full_res.get("world_memory_recall") or {}
            hops = rec.get("hits") or []
            thickened = bool(hops) and all(
                float(h.get("conductance_after", 0)) > float(h.get("conductance_before", 0))
                for h in hops
            )
            recall_ok = bool(rec.get("hit") and int(rec.get("web_calls", 1)) == 0 and len(hops) >= 2 and thickened)
            if not recall_ok:
                extra_ok = False
                extra_notes.append(f"mycelia_recall_failed(hops={len(hops)},web={rec.get('web_calls')},thick={thickened})")

        full_ok = bool(full_eval["passed"] and extra_ok)
        if full_ok:
            full_passed_total += 1
            tier_summary[tname]["aureon_os_passed"] += 1
        total_hidden_assertions_passed += int(full_eval.get("tests_passed") or 0)
        total_hidden_assertions_run += int(full_eval.get("tests_total") or 0)

        m_fold = uc.get("mycelia_fold") or {}
        m_rec = uc.get("mycelia_recall") or {}
        row = {
            "id": sid,
            "tier": sc["tier"],
            "tier_name": tname,
            "title": sc["title"],
            "raw_7b": {
                **raw_eval,
                "llm_elapsed_ms": raw_res["elapsed_ms"],
                "preview": raw_res["text"][:160],
            },
            "aureon_os": {
                **full_eval,
                "passed": full_ok,
                "extra_notes": extra_notes,
                "route": full_res.get("route"),
                "winning_source": uc.get("winning_source"),
                "code_sha256": uc.get("code_sha256"),
                "has_unified_diff": bool(str(uc.get("unified_diff") or "").strip()),
                "repair_meta": uc.get("repair_meta"),
                "godel_id": m_fold.get("godel_id"),
                "chirp_emitted": bool((m_fold.get("fold") or {}).get("chirp_emitted")),
                "mycelia_recall_hops": len(m_rec.get("hits") or []),
                "mycelia_recall_web_calls": m_rec.get("web_calls", 0),
                "wall_ms": full_res.get("_wall_ms"),
            },
        }
        scenario_rows.append(row)
        print(
            f"    {sid:3s}: Raw7B={'PASS' if raw_eval['passed'] else 'FAIL'} ({raw_eval['tests_passed']}/{raw_eval['tests_total']}) | "
            f"AureonOS={'PASS' if full_ok else 'FAIL'} ({full_eval['tests_passed']}/{full_eval['tests_total']}) | "
            f"src={uc.get('winning_source')} diff={row['aureon_os']['has_unified_diff']} chirp={row['aureon_os']['chirp_emitted']}",
            flush=True,
        )

    # Part C: Russian-Doll Aureon Plumber Seal + Unwrap + Fail-Closed Low-Gamma Quarantine
    print("[Part C] Sealing verified Code-Mycelia simplices via Russian-Doll Aureon Plumber...", flush=True)
    plumber = _http_json(
        f"{URL_HARNESS}/api/knowledge/seal",
        {"coherence_gamma": 0.962, "probe_fail_closed": True},
        timeout=30.0,
    )
    low_g_probe = plumber.get("fail_closed_low_gamma_probe") or {}
    low_gamma_q = bool(low_g_probe.get("ok") is False)
    restored_cnt = int((plumber.get("restored_stats") or {}).get("active_simplices") or plumber.get("restored_simplices") or 0)
    plumber_ok = bool(plumber.get("ok") and low_gamma_q and restored_cnt >= len(SCENARIOS))

    receipt = {
        "schema": "aureon.unified_coding_skills_benchmark.v1",
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_total_s": round(time.perf_counter() - t_start, 2),
        "governance": {
            "orders": 0,
            "observation_only": True,
            "external_cloud_llms": 0,
            "isolated_subprocess_sandbox": True,
            "local_development_only": True,
            "production_release": False,
        },
        "part_a_organs_and_endpoints": {
            "coding_status_ok": bool(coding_status.get("ok")),
            "workforce_roles_count": coding_status.get("workforce_roles_count"),
            "own_model_resolved": bool((coding_status.get("own_model_brain") or {}).get("resolved")),
            "organs": coding_status.get("organs"),
            "repair_endpoint_ok": bool(repair_probe.get("ok")),
            "repair_endpoint_source": repair_probe.get("winning_source"),
            "repair_endpoint_has_diff": bool(str(repair_probe.get("unified_diff") or "").strip()),
        },
        "part_b_coding_tiers": {
            "raw_7b_passed": raw_passed_total,
            "aureon_os_passed": full_passed_total,
            "total_scenarios": len(SCENARIOS),
            "hidden_assertions_passed": total_hidden_assertions_passed,
            "hidden_assertions_total": total_hidden_assertions_run,
            "by_tier": tier_summary,
            "scenarios": scenario_rows,
        },
        "part_c_plumber_enclave": {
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
        f"SUMMARY: Raw7B={raw_passed_total}/{len(SCENARIOS)} -> AureonOS={full_passed_total}/{len(SCENARIOS)} "
        f"(hidden_assertions={total_hidden_assertions_passed}/{total_hidden_assertions_run}) | "
        f"RepairAPI={repair_probe.get('ok')} | Plumber={plumber_ok} (restored={restored_cnt}, lowGammaQ={low_gamma_q})",
        flush=True,
    )
    return 0 if (full_passed_total == len(SCENARIOS) and plumber_ok and repair_probe.get("ok")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
