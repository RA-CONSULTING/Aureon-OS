#!/usr/bin/env python3
"""Build execution-verified in-house Coding SFT dataset for Aureon-7B's `coding_lora` Knowledge Hat.

Outputs BOM-free UTF-8 JSONL at `training/sft/aureon_coding_sft.jsonl`.
Every unique Python solution is AST-parsed AND verified against live assertions in an isolated
namespace before any row is emitted. Enforces a strict anti-leakage gate verifying ZERO
occurrences of the 8 held-out unseen On-The-Fly expansion benchmarks (`OTF1`-`OTF8`).
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIR = REPO_ROOT / "training"
for _p in (str(REPO_ROOT), str(TRAINING_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from aureon_lora import ASSISTANT_SYSTEM, CODE_ASSISTANT_SYSTEM

OUT_PATH = TRAINING_DIR / "sft" / "aureon_coding_sft.jsonl"
RECEIPT_PATH = REPO_ROOT / "state" / "coding_sft_build_receipt.json"

# Strictly held-out unseen On-The-Fly benchmark tokens (MUST appear 0 times in training JSONL!)
HELD_OUT_FORBIDDEN_TOKENS: tuple[str, ...] = (
    "fenwick",
    "binary indexed tree",
    "consistenthashring",
    "consistent_hash",
    "huffman",
    "astar_grid_path",
    "a_star",
    "merkletree",
    "merkle",
    "bloomfilter",
    "bloom_filter",
    "circularringbuffer",
    "verifiedmerkleconsistentrouter",
)


def _verify_solution(code: str, test_src: str, label: str) -> None:
    ast.parse(code)
    ns: dict[str, Any] = {"__name__": f"__verify_{label}__"}
    exec(compile(code, f"<sft:{label}>", "exec"), ns, ns)  # noqa: S102
    if test_src.strip():
        exec(compile(test_src, f"<sft_test:{label}>", "exec"), ns, ns)  # noqa: S102


def _make_row(rid: str, category: str, system: str, user: str, response: str) -> dict[str, Any]:
    return {
        "id": rid,
        "category": category,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "response": response.strip(),
    }


def build_coding_dataset() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    # Each entry: (slug, category, [user_prompts...], code, explanation, verify_asserts)
    curriculum: list[tuple[str, str, list[str], str, str, str]] = [
        # ── TIER 1: CORE FOUNDATIONS ──
        (
            "palindrome",
            "tier1_foundations",
            [
                "Write a Python function `def is_palindrome(s: str) -> bool` that checks whether a string is a palindrome ignoring case, punctuation, and whitespace.",
                "Implement a Python function `is_palindrome(s: str) -> bool` that ignores non-alphanumeric characters and case.",
                "Write clean O(n) Python code to test if a string is an alphanumeric palindrome.",
                "Create a two-pointer Python function `is_palindrome(s: str) -> bool` for case-insensitive palindrome checks.",
            ],
            '''def is_palindrome(s: str) -> bool:
    left, right = 0, len(s) - 1
    while left < right:
        while left < right and not s[left].isalnum():
            left += 1
        while left < right and not s[right].isalnum():
            right -= 1
        if s[left].lower() != s[right].lower():
            return False
        left += 1
        right -= 1
    return True''',
            "Checks palindromic symmetry over alphanumeric characters in O(n) time and O(1) space.",
            'assert is_palindrome("A man, a plan, a canal: Panama!") is True\nassert is_palindrome("race a car") is False\nassert is_palindrome("") is True',
        ),
        (
            "primes_and_factors",
            "tier1_foundations",
            [
                "Write two Python functions: `def primes_up_to(n: int) -> list[int]` using the Sieve of Eratosthenes, and `def prime_factors(n: int) -> list[tuple[int, int]]` returning sorted (prime, exponent) pairs.",
                "Implement `primes_up_to(n: int) -> list[int]` via Sieve of Eratosthenes and `prime_factors(n: int) -> list[tuple[int, int]]` in Python.",
                "Write Python functions for the Sieve of Eratosthenes (`primes_up_to`) and sorted prime factorization (`prime_factors`).",
                "Code `primes_up_to(n)` and `prime_factors(n)` in Python with proper handling for n < 2.",
            ],
            '''def primes_up_to(n: int) -> list[int]:
    if n < 2:
        return []
    is_p = bytearray(b"\\x01") * (n + 1)
    is_p[0] = is_p[1] = 0
    for p in range(2, int(n ** 0.5) + 1):
        if is_p[p]:
            is_p[p * p : n + 1 : p] = bytearray(((n - p * p) // p) + 1)
    return [i for i in range(2, n + 1) if is_p[i]]


def prime_factors(n: int) -> list[tuple[int, int]]:
    if n < 2:
        return []
    out: list[tuple[int, int]] = []
    rem = n
    d = 2
    while d * d <= rem:
        exp = 0
        while rem % d == 0:
            rem //= d
            exp += 1
        if exp:
            out.append((d, exp))
        d = 3 if d == 2 else d + 2
    if rem > 1:
        out.append((rem, 1))
    return out''',
            "Computes primes via the Sieve of Eratosthenes in O(n log log n) and trial-division prime factors in O(sqrt(n)).",
            "assert primes_up_to(10) == [2, 3, 5, 7]\nassert prime_factors(360) == [(2, 3), (3, 2), (5, 1)]\nassert prime_factors(1) == []",
        ),
        (
            "merge_intervals",
            "tier1_foundations",
            [
                "Write a Python function `def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]` that sorts and merges all overlapping or touching closed intervals.",
                "Implement `merge_intervals(intervals)` in Python to coalesce overlapping and adjacent intervals.",
                "Write O(n log n) Python code to sort and merge overlapping closed integer intervals.",
                "Create `def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]` handling empty lists and negative bounds.",
            ],
            '''def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not intervals:
        return []
    ordered = sorted((a, b) for a, b in intervals)
    merged: list[tuple[int, int]] = [ordered[0]]
    for start, end in ordered[1:]:
        p_start, p_end = merged[-1]
        if start <= p_end:
            merged[-1] = (p_start, max(p_end, end))
        else:
            merged.append((start, end))
    return merged''',
            "Sorts intervals by start coordinate and merges overlapping or touching ranges in a single O(n) sweep.",
            "assert merge_intervals([(1, 3), (8, 10), (2, 6), (15, 18)]) == [(1, 6), (8, 10), (15, 18)]\nassert merge_intervals([(1, 4), (4, 5)]) == [(1, 5)]",
        ),
        (
            "fibonacci",
            "tier1_foundations",
            [
                "write me a python function that calculates fibonacci",
                "Write a Python function `def fibonacci(n: int) -> int` iteratively in O(n) time and O(1) space.",
                "Implement an iterative `fibonacci(n: int) -> int` function in Python raising ValueError for negative n.",
            ],
            '''def fibonacci(n: int) -> int:
    if n < 0:
        raise ValueError("n must be non-negative")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a''',
            "Computes the nth Fibonacci number iteratively in O(n) time and O(1) space.",
            "assert fibonacci(0) == 0 and fibonacci(7) == 13 and fibonacci(10) == 55",
        ),
        (
            "two_sum",
            "tier1_foundations",
            [
                "Write a Python function `def two_sum(nums: list[int], target: int) -> list[int]` in O(n) time.",
                "Solve two sum in Python using a single hash-map pass.",
            ],
            '''def two_sum(nums: list[int], target: int) -> list[int]:
    seen: dict[int, int] = {}
    for idx, val in enumerate(nums):
        comp = target - val
        if comp in seen:
            return [seen[comp], idx]
        seen[val] = idx
    return []''',
            "Finds two indices summing to target in O(n) time using complement hashing.",
            "assert two_sum([2, 7, 11, 15], 9) == [0, 1]",
        ),
        (
            "valid_parentheses",
            "tier1_foundations",
            [
                "Write a Python function `def is_valid_parentheses(s: str) -> bool` to validate balanced brackets.",
                "Implement balanced bracket checking for (), [], {} in Python.",
            ],
            '''def is_valid_parentheses(s: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack''',
            "Validates nested delimiters in O(n) time with a stack.",
            'assert is_valid_parentheses("({[]})") is True and is_valid_parentheses("([)]") is False',
        ),
        (
            "group_anagrams",
            "tier1_foundations",
            [
                "Write a Python function `def group_anagrams(words: list[str]) -> list[list[str]]`.",
                "Group anagram strings together in Python using canonical character keys.",
            ],
            '''from collections import defaultdict


def group_anagrams(words: list[str]) -> list[list[str]]:
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for w in words:
        groups[tuple(sorted(w))].append(w)
    return list(groups.values())''',
            "Groups words sharing sorted character signatures into anagram buckets.",
            'assert len(group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])) == 3',
        ),
        (
            "longest_unique_substring",
            "tier1_foundations",
            [
                "Write a Python function `def longest_unique_substring(s: str) -> int` using a sliding window.",
                "Find the length of the longest substring without repeating characters in Python.",
            ],
            '''def longest_unique_substring(s: str) -> int:
    last_pos: dict[str, int] = {}
    left = 0
    best = 0
    for right, ch in enumerate(s):
        if ch in last_pos and last_pos[ch] >= left:
            left = last_pos[ch] + 1
        last_pos[ch] = right
        best = max(best, right - left + 1)
    return best''',
            "Uses an O(n) sliding window tracking each character's last seen index.",
            'assert longest_unique_substring("abcabcbb") == 3 and longest_unique_substring("pwwkew") == 3',
        ),
        (
            "binary_search",
            "tier1_foundations",
            [
                "Write a Python function `def binary_search(nums: list[int], target: int) -> int`.",
                "Implement O(log n) binary search on a sorted list in Python returning index or -1.",
            ],
            '''def binary_search(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1''',
            "Performs inclusive-bounds binary search in O(log n) time.",
            "assert binary_search([1, 3, 5, 7, 9], 7) == 3 and binary_search([], 4) == -1",
        ),
        (
            "merge_sort",
            "tier1_foundations",
            [
                "Write a stable Python `def merge_sort(items: list[int]) -> list[int]`.",
                "Implement divide-and-conquer merge sort in Python.",
            ],
            '''def merge_sort(items: list[int]) -> list[int]:
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid])
    right = merge_sort(items[mid:])
    out: list[int] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out''',
            "Stable O(n log n) divide-and-conquer merge sort.",
            "assert merge_sort([5, 1, 4, 2, 8, 2]) == [1, 2, 2, 4, 5, 8]",
        ),
        # ── TIER 2: INTERMEDIATE DSA & DYNAMIC PROGRAMMING ──
        (
            "lru_cache",
            "tier2_dsa_dp",
            [
                "Implement a Python class `LRUCache(capacity: int)` with O(1) `get(key: int) -> int` (returning -1 if missing) and `put(key: int, value: int) -> None` that evicts the least-recently-used key when capacity is exceeded.",
                "Write an O(1) `LRUCache` class in Python supporting `get(key)` and `put(key, value)`.",
                "Build a Python `LRUCache(capacity: int)` using `OrderedDict` with O(1) eviction.",
                "Code `class LRUCache` in Python with `get` returning -1 on miss and `put` evicting the oldest entry.",
            ],
            '''from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity: int) -> None:
        self.capacity = max(0, int(capacity))
        self._store: OrderedDict[int, int] = OrderedDict()

    def get(self, key: int) -> int:
        if key not in self._store:
            return -1
        self._store.move_to_end(key)
        return self._store[key]

    def put(self, key: int, value: int) -> None:
        if self.capacity <= 0:
            return
        if key in self._store:
            self._store[key] = value
            self._store.move_to_end(key)
            return
        if len(self._store) >= self.capacity:
            self._store.popitem(last=False)
        self._store[key] = value''',
            "Implements O(1) get and put with LRU eviction via OrderedDict.",
            "c = LRUCache(2); c.put(1, 1); c.put(2, 2); assert c.get(1) == 1; c.put(3, 3); assert c.get(2) == -1",
        ),
        (
            "edit_distance",
            "tier2_dsa_dp",
            [
                "Write a Python function `def edit_distance(word1: str, word2: str) -> int` using dynamic programming to compute the minimum insertions, deletions, and substitutions to transform word1 into word2.",
                "Implement Levenshtein `edit_distance(word1: str, word2: str) -> int` in Python with DP.",
                "Write space-optimized dynamic programming Python code for Levenshtein edit distance.",
                "Code `def edit_distance(word1: str, word2: str) -> int` in Python.",
            ],
            '''def edit_distance(word1: str, word2: str) -> int:
    if len(word1) < len(word2):
        word1, word2 = word2, word1
    n = len(word2)
    prev = list(range(n + 1))
    for i, c1 in enumerate(word1, start=1):
        curr = [i] + [0] * n
        for j, c2 in enumerate(word2, start=1):
            if c1 == c2:
                curr[j] = prev[j - 1]
            else:
                curr[j] = 1 + min(prev[j], curr[j - 1], prev[j - 1])
        prev = curr
    return prev[n]''',
            "Computes Levenshtein edit distance in O(m*n) time and O(min(m, n)) space.",
            'assert edit_distance("horse", "ros") == 3 and edit_distance("intention", "execution") == 5',
        ),
        (
            "word_trie",
            "tier2_dsa_dp",
            [
                "Implement a Python class `WordTrie` with `insert(word: str) -> None`, `search(word: str) -> bool` supporting '.' single-character wildcards, and `starts_with(prefix: str) -> bool`.",
                "Write a Python prefix tree `WordTrie` supporting wildcard '.' search and `starts_with`.",
                "Create `class WordTrie` in Python with `insert`, wildcard `search`, and `starts_with`.",
                "Code a Trie in Python (`WordTrie`) that handles '.' single-character wildcard matching.",
            ],
            '''class WordTrie:
    def __init__(self) -> None:
        self._root: dict[str, dict] = {}
        self._end = "$"

    def insert(self, word: str) -> None:
        node = self._root
        for ch in word:
            node = node.setdefault(ch, {})
        node[self._end] = True  # type: ignore[assignment]

    def search(self, word: str) -> bool:
        def _dfs(node: dict, idx: int) -> bool:
            if idx == len(word):
                return self._end in node
            ch = word[idx]
            if ch == ".":
                return any(k != self._end and isinstance(v, dict) and _dfs(v, idx + 1) for k, v in node.items())
            nxt = node.get(ch)
            return isinstance(nxt, dict) and _dfs(nxt, idx + 1)

        return _dfs(self._root, 0)

    def starts_with(self, prefix: str) -> bool:
        node = self._root
        for ch in prefix:
            nxt = node.get(ch)
            if not isinstance(nxt, dict):
                return False
            node = nxt
        return True''',
            "Prefix tree supporting O(L) insertion/prefix lookup and DFS single-character wildcard search.",
            't = WordTrie(); t.insert("bad"); assert t.search(".ad") is True and t.starts_with("ba") is True and t.search("ba") is False',
        ),
        (
            "knapsack_01",
            "tier2_dsa_dp",
            [
                "Write a Python function `def knapsack_01(weights: list[int], values: list[int], capacity: int) -> int`.",
                "Implement 0/1 Knapsack dynamic programming in O(capacity) space in Python.",
            ],
            '''def knapsack_01(weights: list[int], values: list[int], capacity: int) -> int:
    if capacity <= 0 or not weights:
        return 0
    dp = [0] * (capacity + 1)
    for w, v in zip(weights, values):
        if w <= capacity:
            for c in range(capacity, w - 1, -1):
                if dp[c - w] + v > dp[c]:
                    dp[c] = dp[c - w] + v
    return dp[capacity]''',
            "Solves 0/1 Knapsack using a reverse-swept 1D dynamic programming array.",
            "assert knapsack_01([1, 3, 4, 5], [1, 4, 5, 7], 7) == 9",
        ),
        (
            "lis",
            "tier2_dsa_dp",
            [
                "Write an O(n log n) Python function `def longest_increasing_subsequence(nums: list[int]) -> int`.",
                "Implement patience sorting LIS in Python using `bisect_left`.",
            ],
            '''from bisect import bisect_left


def longest_increasing_subsequence(nums: list[int]) -> int:
    tails: list[int] = []
    for x in nums:
        pos = bisect_left(tails, x)
        if pos == len(tails):
            tails.append(x)
        else:
            tails[pos] = x
    return len(tails)''',
            "Computes strictly increasing subsequence length in O(n log n) time via bisect_left.",
            "assert longest_increasing_subsequence([10, 9, 2, 5, 3, 7, 101, 18]) == 4",
        ),
        (
            "disjoint_set",
            "tier2_dsa_dp",
            [
                "Implement a Python `DisjointSet` (Union-Find) class with path compression and union by rank.",
                "Write a Union-Find class `DisjointSet(n)` in Python with `find`, `union`, and `connected`.",
            ],
            '''class DisjointSet:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True

    def connected(self, a: int, b: int) -> bool:
        return self.find(a) == self.find(b)''',
            "Disjoint Set Union achieving near-O(1) amortized connectivity queries.",
            "ds = DisjointSet(4); ds.union(0, 1); ds.union(1, 2); assert ds.connected(0, 2) and not ds.connected(0, 3)",
        ),
        # ── TIER 3: SYSTEMS, CONCURRENCY & GRAPHS ──
        (
            "dijkstra_path",
            "tier3_systems_graphs",
            [
                "Write a Python function `def dijkstra_shortest_path(n: int, edges: list[tuple[int, int, int]], src: int, dst: int) -> tuple[int, list[int]]` using heapq on a directed weighted graph (0..n-1), returning (min_cost, path) or (-1, []) if dst is unreachable.",
                "Implement `dijkstra_shortest_path(n, edges, src, dst)` in Python returning `(min_cost, path)` using `heapq`.",
                "Write Dijkstra's shortest path algorithm with path reconstruction in Python (`dijkstra_shortest_path`).",
                "Code `def dijkstra_shortest_path(n, edges, src, dst) -> tuple[int, list[int]]` returning `(-1, [])` when unreachable.",
            ],
            '''import heapq


def dijkstra_shortest_path(
    n: int,
    edges: list[tuple[int, int, int]],
    src: int,
    dst: int,
) -> tuple[int, list[int]]:
    if n <= 0 or not (0 <= src < n) or not (0 <= dst < n):
        return (-1, [])
    if src == dst:
        return (0, [src])
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
    dist = [float("inf")] * n
    parent = [-1] * n
    dist[src] = 0
    heap: list[tuple[int, int]] = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        if u == dst:
            break
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(heap, (nd, v))
    if dist[dst] == float("inf"):
        return (-1, [])
    path: list[int] = []
    cur = dst
    while cur != -1:
        path.append(cur)
        cur = parent[cur]
    path.reverse()
    return (int(dist[dst]), path)''',
            "Computes minimum weighted distance and reconstructs the optimal vertex path in O((V + E) log V).",
            "assert dijkstra_shortest_path(4, [(0, 1, 10), (0, 2, 2), (2, 3, 2), (3, 1, 3)], 0, 1) == (7, [0, 2, 3, 1])\nassert dijkstra_shortest_path(3, [(0, 1, 5)], 0, 2) == (-1, [])",
        ),
        (
            "topological_sort",
            "tier3_systems_graphs",
            [
                "Write a Python function `def resolve_build_order(nodes: list[str], dependencies: list[tuple[str, str]]) -> list[str]` where (u, v) means u must be built before v, raising ValueError('cycle detected') if the dependency graph contains a cycle.",
                "Implement Kahn's topological sort `resolve_build_order(nodes, dependencies)` in Python with cycle detection.",
                "Write a Python dependency resolver `resolve_build_order` that raises `ValueError('cycle detected')` on cycles.",
                "Code topological sorting with self-loop and cycle detection in `def resolve_build_order(nodes, dependencies)`.",
            ],
            '''from collections import deque


def resolve_build_order(nodes: list[str], dependencies: list[tuple[str, str]]) -> list[str]:
    unique = list(dict.fromkeys(nodes))
    seen = set(unique)
    for u, v in dependencies:
        for item in (u, v):
            if item not in seen:
                unique.append(item)
                seen.add(item)
    adj: dict[str, list[str]] = {n: [] for n in unique}
    indeg: dict[str, int] = {n: 0 for n in unique}
    for u, v in dependencies:
        if u == v:
            raise ValueError("cycle detected")
        adj[u].append(v)
        indeg[v] += 1
    q = deque(n for n in unique if indeg[n] == 0)
    order: list[str] = []
    while q:
        cur = q.popleft()
        order.append(cur)
        for nxt in adj[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    if len(order) != len(unique):
        raise ValueError("cycle detected")
    return order''',
            "Resolves DAG build dependencies in O(V + E) via Kahn's algorithm and raises ValueError on cycles.",
            'assert resolve_build_order(["a", "b", "c"], [("a", "b"), ("b", "c")]) == ["a", "b", "c"]',
        ),
        (
            "token_bucket",
            "tier3_systems_graphs",
            [
                "Implement a thread-safe Python class `TokenBucketLimiter(capacity: float, refill_rate: float, clock=time.monotonic)` with `allow(tokens: float = 1.0) -> bool` using a lock so concurrent threads never over-consume tokens.",
                "Write a thread-safe `TokenBucketLimiter` rate limiter class in Python with injectable clock.",
                "Create `class TokenBucketLimiter` in Python guarded by `threading.Lock` with `allow(tokens=1.0)`.",
                "Code a concurrent token-bucket rate limiter `TokenBucketLimiter(capacity, refill_rate, clock=time.monotonic)`.",
            ],
            '''import threading
import time
from typing import Callable


class TokenBucketLimiter:
    def __init__(
        self,
        capacity: float,
        refill_rate: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self._clock = clock
        self._tokens = float(capacity)
        self._last = float(clock())
        self._lock = threading.Lock()

    def allow(self, tokens: float = 1.0) -> bool:
        need = float(tokens)
        with self._lock:
            now = float(self._clock())
            elapsed = max(0.0, now - self._last)
            self._last = now
            self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_rate)
            if self._tokens + 1e-12 >= need:
                self._tokens = max(0.0, self._tokens - need)
                return True
            return False''',
            "Lock-guarded O(1) token-bucket rate limiter with monotonic refill clamping.",
            "t = [10.0]; lim = TokenBucketLimiter(2.0, 2.0, clock=lambda: t[0]); assert lim.allow() and lim.allow() and not lim.allow(); t[0] += 0.5; assert lim.allow()",
        ),
        (
            "retry_decorator",
            "tier3_systems_graphs",
            [
                "Write a Python `@retry` decorator with exponential backoff.",
                "Implement a Python retry decorator supporting `attempts` and `base_delay`.",
            ],
            '''import functools
import time


def retry(attempts: int = 3, base_delay: float = 0.05):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for idx in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except Exception:
                    if idx + 1 == attempts:
                        raise
                    time.sleep(base_delay * (2 ** idx))
        return wrapper
    return decorator''',
            "Retries failing calls with exponential backoff and preserves wrapped function metadata.",
            "calls = [0]\n@retry(attempts=3, base_delay=0.0)\ndef f():\n    calls[0] += 1\n    if calls[0] < 2: raise RuntimeError('x')\n    return 42\nassert f() == 42",
        ),
        # ── TIER 4: MULTI-BUG SELF-REPAIR ──
        (
            "repair_binary_search",
            "tier4_self_repair",
            [
                "Fix the bugs in this Python binary search function without changing the assertions:\n```python\ndef binary_search(nums: list[int], target: int) -> int:\n    lo, hi = 0, len(nums)\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if nums[mid] == target:\n            return mid\n        elif nums[mid] < target:\n            lo = mid\n        else:\n            hi = mid - 1\n    return -1\n```",
                "Repair the off-by-one upper bound (`hi = len(nums)`) and infinite-loop step (`lo = mid`) in `binary_search`.",
            ],
            '''def binary_search(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        elif nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1''',
            "Repaired `hi = len(nums) - 1` to eliminate IndexError and `lo = mid + 1` to guarantee loop termination.",
            "assert binary_search([1, 3, 5, 7, 9], 9) == 4 and binary_search([1, 3, 5, 7, 9], 10) == -1 and binary_search([], 4) == -1",
        ),
        (
            "repair_kadane",
            "tier4_self_repair",
            [
                "Fix the bugs in this Python max_subarray_sum function so it handles mixed arrays, all-negative arrays, and raises ValueError on empty input:\n```python\ndef max_subarray_sum(nums: list[int]) -> int:\n    best = 0\n    curr = 0\n    for x in nums:\n        curr = curr + x\n        if curr > best:\n            best = curr\n    return best\n```",
                "Repair `max_subarray_sum(nums)` so all-negative inputs return the largest negative element and empty input raises ValueError.",
            ],
            '''def max_subarray_sum(nums: list[int]) -> int:
    if not nums:
        raise ValueError("empty input")
    best = float("-inf")
    curr = 0
    for x in nums:
        curr = max(x, curr + x)
        if curr > best:
            best = curr
    return int(best)''',
            "Added empty-input ValueError guard, initialized `best = float('-inf')`, and reset `curr = max(x, curr + x)`.",
            "assert max_subarray_sum([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6 and max_subarray_sum([-5, -2, -9]) == -2",
        ),
        (
            "repair_mutable_default",
            "tier4_self_repair",
            [
                "Fix the mutable default list bug in `def append_tag(tag: str, tags: list[str] = []) -> list[str]:`.",
                "Repair a Python function that shares a mutable default list across invocations.",
            ],
            '''def append_tag(tag: str, tags: list[str] | None = None) -> list[str]:
    if tags is None:
        tags = []
    tags.append(tag)
    return tags''',
            "Replaced mutable default `[]` with `None` and allocated a fresh list inside the call.",
            'assert append_tag("a") == ["a"] and append_tag("b") == ["b"]',
        ),
        # ── TIER 5: ADVANCED FRONTIER & [CODE_SPEC_EVIDENCE] GROUNDED SYNTHESIS ──
        (
            "safe_ast_compiler",
            "tier5_frontier",
            [
                "Write a safe Python expression evaluator `def compile_and_eval(expr: str, env: dict[str, float] | None = None) -> float | bool` using Python's ast module (never calling eval or exec) supporting +, -, *, /, //, %, ** (rejecting exponents > 64), unary +/-, parentheses, comparisons (<, <=, >, >=, ==, !=), boolean and/or/not, variables from env, and whitelisted math calls (sqrt, abs, min, max, round), raising ValueError on unknown identifiers or unsafe AST nodes.",
                "Implement a zero-eval safe AST expression evaluator `compile_and_eval(expr, env=None)` in Python.",
                "Build a strict allowlist AST math and boolean expression compiler `compile_and_eval` in Python.",
            ],
            '''import ast
import math
import operator
from typing import Any

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg, ast.Not: operator.not_}
_CMP = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
_FN = {"sqrt": math.sqrt, "abs": abs, "min": min, "max": max, "round": round}


def compile_and_eval(expr: str, env: dict[str, float] | None = None) -> float | bool:
    if not isinstance(expr, str) or not expr.strip():
        raise ValueError("empty expression")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"syntax error: {exc}") from exc
    bindings = dict(env or {})

    def _ev(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float, bool)):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in bindings:
                return bindings[node.id]
            raise ValueError(f"unknown identifier: {node.id}")
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UN:
            return _UN[type(node.op)](_ev(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
            l, r = _ev(node.left), _ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(float(r)) > 64.0:
                raise ValueError("exponent exceeds 64")
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and float(r) == 0.0:
                raise ValueError("division by zero")
            return _BIN[type(node.op)](l, r)
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                return all(bool(_ev(v)) for v in node.values)
            if isinstance(node.op, ast.Or):
                return any(bool(_ev(v)) for v in node.values)
        if isinstance(node, ast.Compare):
            cur = _ev(node.left)
            for op, comp in zip(node.ops, node.comparators):
                if type(op) not in _CMP:
                    raise ValueError("disallowed comparison")
                nxt = _ev(comp)
                if not _CMP[type(op)](cur, nxt):
                    return False
                cur = nxt
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords and node.func.id in _FN:
            return _FN[node.func.id](*(_ev(a) for a in node.args))
        raise ValueError(f"disallowed AST node: {type(node).__name__}")

    return _ev(tree)''',
            "Strict-allowlist AST evaluator with zero eval/exec, exponent bounds, and sandbox-escape rejection.",
            'assert compile_and_eval("2 + 3 * 4**2") == 50 and compile_and_eval("(x**2 + y**2)**0.5", {"x": 3, "y": 4}) == 5.0',
        ),
        (
            "transactional_kv",
            "tier5_frontier",
            [
                "Implement a Python class `TransactionalKVStore` supporting `get(key: str) -> Any` (None if absent), `set(key: str, val: Any) -> None`, `delete(key: str) -> bool`, `count_value(val: Any) -> int`, `begin() -> None`, `rollback() -> bool` (False if no open transaction), and `commit() -> bool` (commits all nested transactions, False if none open).",
                "Write a nested transactional in-memory KV store `TransactionalKVStore` in Python with `begin`, `rollback`, `commit`, and `count_value`.",
                "Code `class TransactionalKVStore` with undo-log nested transactions and O(1) value counting.",
            ],
            '''from typing import Any


class TransactionalKVStore:
    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._counts: dict[tuple[type, Any], int] = {}
        self._tx: list[dict[str, tuple[bool, Any]]] = []

    def _inc(self, val: Any, delta: int) -> None:
        k = (type(val), val)
        nxt = self._counts.get(k, 0) + delta
        if nxt <= 0:
            self._counts.pop(k, None)
        else:
            self._counts[k] = nxt

    def _log(self, key: str) -> None:
        if self._tx and key not in self._tx[-1]:
            self._tx[-1][key] = (key in self._data, self._data.get(key))

    def get(self, key: str) -> Any:
        return self._data.get(key)

    def set(self, key: str, val: Any) -> None:
        self._log(key)
        if key in self._data:
            self._inc(self._data[key], -1)
        self._data[key] = val
        self._inc(val, 1)

    def delete(self, key: str) -> bool:
        if key not in self._data:
            return False
        self._log(key)
        old = self._data.pop(key)
        self._inc(old, -1)
        return True

    def count_value(self, val: Any) -> int:
        return self._counts.get((type(val), val), 0)

    def begin(self) -> None:
        self._tx.append({})

    def rollback(self) -> bool:
        if not self._tx:
            return False
        for key, (existed, old_val) in self._tx.pop().items():
            if key in self._data:
                self._inc(self._data[key], -1)
            if existed:
                self._data[key] = old_val
                self._inc(old_val, 1)
            else:
                self._data.pop(key, None)
        return True

    def commit(self) -> bool:
        if not self._tx:
            return False
        self._tx.clear()
        return True''',
            "Supports arbitrary nested transactions via per-frame undo logs and maintains O(1) value counts.",
            'db = TransactionalKVStore(); db.set("a", 1); db.begin(); db.set("a", 2); assert db.rollback() and db.get("a") == 1',
        ),
        (
            "rns_crt_matmul",
            "tier5_frontier",
            [
                "Write a Python function `def rns_crt_matmul(a: list[list[int]], b: list[list[int]], moduli: tuple[int, ...] = (251, 241, 239, 233)) -> list[list[int]]` that multiplies two signed integer matrices purely via residue arithmetic modulo each pairwise-coprime prime in moduli and reconstructs exact signed integers in [-M//2, M//2) via the Chinese Remainder Theorem.",
                "Implement carry-free RNS + Chinese Remainder Theorem exact signed matrix multiplication `rns_crt_matmul` in Python.",
                "Code `def rns_crt_matmul(a, b, moduli=(251, 241, 239, 233))` verifying pairwise coprimality and reconstructing exact signed sums via CRT.",
            ],
            '''import math


def rns_crt_matmul(
    a: list[list[int]],
    b: list[list[int]],
    moduli: tuple[int, ...] = (251, 241, 239, 233),
) -> list[list[int]]:
    if not a or not b or len(a[0]) != len(b):
        raise ValueError("incompatible matrix dimensions")
    for i in range(len(moduli)):
        for j in range(i + 1, len(moduli)):
            if math.gcd(moduli[i], moduli[j]) != 1:
                raise ValueError("moduli must be pairwise coprime")
    ra, ca, cb = len(a), len(a[0]), len(b[0])
    big_m = 1
    for m in moduli:
        big_m *= m
    half_m = big_m // 2
    weights = [(big_m // m, pow(big_m // m, -1, m)) for m in moduli]
    channels = []
    for m in moduli:
        cm = [[0] * cb for _ in range(ra)]
        for i in range(ra):
            for k in range(ca):
                aik = a[i][k] % m
                for j in range(cb):
                    cm[i][j] = (cm[i][j] + aik * (b[k][j] % m)) % m
        channels.append(cm)
    out = [[0] * cb for _ in range(ra)]
    for i in range(ra):
        for j in range(cb):
            acc = 0
            for idx, (mi, inv) in enumerate(weights):
                acc = (acc + channels[idx][i][j] * mi * inv) % big_m
            out[i][j] = acc - big_m if acc >= half_m else acc
    return out''',
            "Performs carry-free residue-channel matrix products and exact centered signed CRT reconstruction.",
            "assert rns_crt_matmul([[1, -2], [3, 4]], [[5, 6], [-7, 8]]) == [[19, -10], [-13, 50]]",
        ),
        (
            "cached_rate_limited_store",
            "tier5_code_spec_evidence",
            [
                "From your verified code memory, compose a `CachedRateLimitedStore(capacity: int, max_requests: float, refill_rate: float, clock=time.monotonic)` combining O(1) LRU caching with token-bucket rate limiting so `query(key: int, loader)` returns `(True, cached_val)` on cache hit without spending a token, or calls `loader(key)` on miss when allowed by the token bucket, or `(False, None)` when rate-limited.",
                "Implement `CachedRateLimitedStore(capacity, max_requests, refill_rate, clock=time.monotonic)` combining LRU caching and token-bucket rate limiting.\n\n[CODE_SPEC_EVIDENCE] Reuse OrderedDict LRU eviction (`move_to_end`, `popitem(last=False)`) and threading.Lock token-bucket refill (`min(max_requests, tokens + elapsed * refill_rate)`).",
            ],
            '''from collections import OrderedDict
import threading
import time
from typing import Any, Callable


class CachedRateLimitedStore:
    def __init__(
        self,
        capacity: int,
        max_requests: float,
        refill_rate: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.capacity = int(capacity)
        self.max_requests = float(max_requests)
        self.refill_rate = float(refill_rate)
        self._clock = clock
        self._cache: OrderedDict[int, Any] = OrderedDict()
        self._tokens = float(max_requests)
        self._last = float(clock())
        self._lock = threading.Lock()

    def query(self, key: int, loader: Callable[[int], Any]) -> tuple[bool, Any]:
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return (True, self._cache[key])
            now = float(self._clock())
            elapsed = max(0.0, now - self._last)
            self._last = now
            self._tokens = min(self.max_requests, self._tokens + elapsed * self.refill_rate)
            if self._tokens + 1e-12 < 1.0:
                return (False, None)
            self._tokens = max(0.0, self._tokens - 1.0)
        val = loader(key)
        with self._lock:
            if key in self._cache:
                self._cache[key] = val
                self._cache.move_to_end(key)
            else:
                if len(self._cache) >= self.capacity:
                    self._cache.popitem(last=False)
                self._cache[key] = val
        return (True, val)''',
            "Composes an O(1) LRU cache with a lock-protected token-bucket rate limiter.",
            "t = [0.0]; st = CachedRateLimitedStore(2, 1.0, 1.0, clock=lambda: t[0]); assert st.query(1, lambda k: k*2) == (True, 2) and st.query(1, lambda k: 99) == (True, 2) and st.query(2, lambda k: 4) == (False, None)",
        ),
        (
            "spec_grounded_sliding_max",
            "tier5_code_spec_evidence",
            [
                "Write `def sliding_window_max(nums: list[int], k: int) -> list[int]` in O(n) time.\n\n[CODE_SPEC_EVIDENCE] Stdlib: collections.deque. Invariant: maintain a monotonic decreasing deque of indices; pop front when idx <= i - k; pop back while nums[dq[-1]] <= nums[i].",
                "Implement O(n) `sliding_window_max(nums, k)` using a monotonic deque.",
            ],
            '''from collections import deque


def sliding_window_max(nums: list[int], k: int) -> list[int]:
    if k <= 0 or not nums:
        return []
    dq: deque[int] = deque()
    out: list[int] = []
    for i, val in enumerate(nums):
        while dq and dq[0] <= i - k:
            dq.popleft()
        while dq and nums[dq[-1]] <= val:
            dq.pop()
        dq.append(i)
        if i >= k - 1:
            out.append(nums[dq[0]])
    return out''',
            "Computes sliding-window maxima in O(n) time using a monotonic index deque.",
            "assert sliding_window_max([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]",
        ),
        (
            "spec_grounded_min_stack",
            "tier5_code_spec_evidence",
            [
                "Implement `MinStack` supporting O(1) `push`, `pop`, `top`, and `get_min`.\n\n[CODE_SPEC_EVIDENCE] Store parallel value and running-minimum stacks so every operation executes in O(1).",
                "Write a Python class `MinStack` with O(1) `push`, `pop`, `top`, and `get_min`.",
            ],
            '''class MinStack:
    def __init__(self) -> None:
        self._vals: list[int] = []
        self._mins: list[int] = []

    def push(self, val: int) -> None:
        self._vals.append(val)
        cur_min = val if not self._mins else min(val, self._mins[-1])
        self._mins.append(cur_min)

    def pop(self) -> int:
        self._mins.pop()
        return self._vals.pop()

    def top(self) -> int:
        return self._vals[-1]

    def get_min(self) -> int:
        return self._mins[-1]''',
            "Maintains synchronized value and running-minimum stacks for O(1) queries.",
            "ms = MinStack(); ms.push(3); ms.push(1); ms.push(2); assert ms.get_min() == 1; ms.pop(); assert ms.top() == 1",
        ),
        (
            "spec_grounded_coin_change",
            "tier5_code_spec_evidence",
            [
                "Write `def min_coins(coins: list[int], amount: int) -> int` returning fewest coins to make `amount` or -1.\n\n[CODE_SPEC_EVIDENCE] Bottom-up DP: dp[0]=0, dp[a]=min(dp[a], 1+dp[a-c]) for c in coins if a>=c.",
                "Implement bottom-up coin change `min_coins(coins, amount)` in Python.",
            ],
            '''def min_coins(coins: list[int], amount: int) -> int:
    if amount < 0:
        return -1
    inf = amount + 1
    dp = [inf] * (amount + 1)
    dp[0] = 0
    for c in coins:
        if c > 0:
            for a in range(c, amount + 1):
                if dp[a - c] + 1 < dp[a]:
                    dp[a] = dp[a - c] + 1
    return -1 if dp[amount] == inf else dp[amount]''',
            "Finds minimum coin count in O(len(coins) * amount) via bottom-up dynamic programming.",
            "assert min_coins([1, 2, 5], 11) == 3 and min_coins([2], 3) == -1",
        ),
    ]

    rows: list[dict[str, Any]] = []
    verified_templates = 0
    row_idx = 0

    for slug, cat, prompts, code_src, expl, verify_src in curriculum:
        _verify_solution(code_src, verify_src, slug)
        verified_templates += 1
        body = f"```python\n{code_src.strip()}\n```\n{expl}"
        for p in prompts:
            row_idx += 1
            rows.append(_make_row(f"code_{slug}_{row_idx:03d}", cat, CODE_ASSISTANT_SYSTEM, p, body))
            row_idx += 1
            rows.append(_make_row(f"code_{slug}_{row_idx:03d}", cat, ASSISTANT_SYSTEM, p, body))
            # Add concise coding-only variation (fenced Python directly) so greedy generation is sharp
            row_idx += 1
            rows.append(
                _make_row(
                    f"code_{slug}_{row_idx:03d}",
                    cat,
                    CODE_ASSISTANT_SYSTEM,
                    f"{p}\nReturn working Python code in a fenced python block.",
                    body,
                )
            )

    # Anti-leakage verification across every row before writing
    serialized_all = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
    low_blob = serialized_all.lower()
    leaked = [tok for tok in HELD_OUT_FORBIDDEN_TOKENS if tok in low_blob]
    if leaked:
        raise RuntimeError(f"Held-out unseen OTF tokens leaked into coding SFT corpus: {leaked}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(serialized_all + "\n", encoding="utf-8")

    receipt = {
        "schema": "aureon.coding_sft_build_receipt.v1",
        "out_path": str(OUT_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
        "verified_templates": verified_templates,
        "total_rows": len(rows),
        "held_out_tokens_checked": list(HELD_OUT_FORBIDDEN_TOKENS),
        "held_out_leakage_count": 0,
    }
    RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return rows, receipt


def main() -> int:
    _rows, receipt = build_coding_dataset()
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
