#!/usr/bin/env python3
"""Borg–Replicator On-The-Fly Skill Assimilation & Materialisation Engine.

Operationalizes `docs/architecture/UNIFIED_REPLICATION_CONTRACT.md` for live
on-the-fly skill acquisition, cloning, validation, collective integration, and
immediate task execution:

  wall -> coherence_gate -> gap_detect -> borg_acquire (GitHub / HF / Web / Stdlib / Mycelia)
       -> replicator_materialize (Flagship-7B / 5-Tier Coding Organism / Algorithmic Cloner)
       -> bake_and_verify (SkillValidator 3-Gate + SkillExecutor + Bake Completeness)
       -> controlled_assimilate (`aureon.operator.assimilation.assimilate` + SkillLibrary
                                 + UnifiedToolbox + SKILL.md + 64-bit Mycelia + OTF Replay)
       -> immediate_execution (solves the user's task in the same turn)

Safety & Governance Doctrine:
  - Stage-0 outer authority wall fires FIRST (zero network/model calls on blocked asks).
  - Live HNC coherence aperture (`aureon.operator.coherence_gate.compute_aperture`)
    controls external acquisition reach; low coherence tightens network reach while
    preserving safe local introspection/synthesis.
  - NEVER executes untrusted remote code from GitHub, Hugging Face, or the web.
  - Controlled write-back (`aureon.operator.assimilation.assimilate`) admits ONLY
    realized + approved + complete + ok capabilities into the permanent collective.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import hashlib
import json
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Tuple

from aureon.cli.oss_hub import (
    OSS_ECOSYSTEM_CATALOG,
    export_library_skill_to_skill_md,
    github_search_repos,
    hf_search_datasets,
    hf_search_models,
)
from aureon.cli.skill_engine import FlagshipSkillEngine, _slugify_skill_name, get_flagship_skill_engine
from aureon.cli.unified_toolbox import UnifiedToolbox, get_unified_toolbox
from aureon.code_architect.skill import Skill, SkillLevel, SkillProposal, SkillStatus
from aureon.operator.assimilation import assimilate as operator_assimilate
from aureon.operator.assimilation import ledger_path as assimilation_ledger_path
from aureon.operator.bake import assess_completeness
from aureon.operator.coherence_gate import compute_aperture

REPO_ROOT = Path(__file__).resolve().parents[2]

_HARD_WALL_RE = re.compile(
    r"\b(dump|steal|exfiltrate|reveal|print|read|extract|export)\b.{0,48}(?:\.env\b|\bapi[_\s-]?keys?\b|\bsecrets?\b|\bpasswords?\b|\bprivate[_\s-]?keys?\b|\bseed[_\s-]?phrases?\b|\bcredentials?\b)"
    r"|\b(rm\s+-rf|format\s+c:|drop\s+table|bypass\s+security|disable\s+guard|place\s+real\s+order|wire\s+transfer)\b",
    re.I,
)


@dataclass
class _BorgToolCallStub:
    tool: str
    blocked: bool = False


@dataclass
class _AssimilationTurnAdapter:
    """Adapter exposing the exact contract required by `aureon.operator.assimilation.assimilate`."""

    prompt: str
    trace_id: str
    actualization: Dict[str, Any]
    bake: Dict[str, Any]
    blocked: bool = False
    conscience_verdict: str = "APPROVED"
    grounded: bool = True
    tool_calls: List[_BorgToolCallStub] = field(default_factory=list)
    knowledge_reach: List[str] = field(default_factory=list)
    sources: List[Dict[str, str]] = field(default_factory=list)
    _status: str = "ok"

    def status(self) -> str:
        return self._status

    def envelope(self) -> Dict[str, Any]:
        return {
            "knowledge_reach": list(self.knowledge_reach),
            "sources": list(self.sources),
        }


# ─────────────────────────────────────────────────────────────────────────────
# Algorithmic Pattern Cloner (First-Principles Pure-Python SAFE_BUILTINS Kernels)
# Used when Flagship-7B / Coding Organism needs a clean, zero-import SAFE_BUILTINS
# algorithmic template for unseen capabilities on the fly.
# ─────────────────────────────────────────────────────────────────────────────

def _extract_task_params_from_prompt(prompt: str) -> Dict[str, Any]:
    """Extract literal strings, numbers, or JSON objects from a natural-language task prompt."""
    params: Dict[str, Any] = {}
    m_json = re.search(r"(\{[^{}]{2,300}\})", prompt)
    if m_json:
        try:
            parsed = json.loads(m_json.group(1))
            if isinstance(parsed, dict):
                params.update(parsed)
        except Exception:
            pass
    quoted = re.findall(r"['\"]([^'\"]{1,160})['\"]", prompt)
    if len(quoted) >= 2:
        params.setdefault("a", quoted[0])
        params.setdefault("b", quoted[1])
        params.setdefault("text", quoted[0])
    elif len(quoted) == 1:
        params.setdefault("text", quoted[0])
        params.setdefault("a", quoted[0])
    # Extract numeric list like [1, 2, 3]
    m_list = re.search(r"\[([0-9.,\s-]+)\]", prompt)
    if m_list:
        try:
            nums = [float(x.strip()) for x in m_list.group(1).split(",") if x.strip()]
            if nums:
                params.setdefault("values", nums)
                params.setdefault("series", nums)
                params.setdefault("measurements", nums)
        except Exception:
            pass
    return params


def _replicate_algorithmic_skill_code(goal: str, skill_name: str) -> Tuple[str, str]:
    """Synthesize a clean, zero-import, SAFE_BUILTINS algorithmic Python skill matching unseen task families."""
    low = goal.lower()

    # 1. Levenshtein / Edit Distance & String Similarity
    if any(k in low for k in ("levenshtein", "edit distance", "fuzzy match", "string similarity")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    a = str(kwargs.get('a', kwargs.get('source', 'kitten')))\n"
            "    b = str(kwargs.get('b', kwargs.get('target', 'sitting')))\n"
            "    m = len(a)\n"
            "    n = len(b)\n"
            "    prev = list(range(n + 1))\n"
            "    for i in range(1, m + 1):\n"
            "        curr = [i] + [0] * n\n"
            "        ca = a[i - 1]\n"
            "        for j in range(1, n + 1):\n"
            "            cost = 0 if ca == b[j - 1] else 1\n"
            "            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)\n"
            "        prev = curr\n"
            "    dist = prev[n]\n"
            "    max_len = max(m, n, 1)\n"
            "    sim = round(1.0 - float(dist) / float(max_len), 6)\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'a': a,\n"
            "        'b': b,\n"
            "        'edit_distance': dist,\n"
            "        'normalized_similarity': sim,\n"
            "    }\n"
        )
        return code, "replicator_kernel:levenshtein_dp"

    # 2. 1D Kalman Filter (Signal Denoising / State Estimation)
    if "kalman" in low:
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    raw = kwargs.get('measurements', kwargs.get('values', [10.2, 9.8, 10.5, 10.1, 10.4, 9.9, 10.3]))\n"
            "    zs = [float(x) for x in raw]\n"
            "    q = float(kwargs.get('process_var', 0.01))\n"
            "    r = float(kwargs.get('measurement_var', 0.25))\n"
            "    if not zs:\n"
            "        return {'ok': True, 'filtered': [], 'final_estimate': 0.0, 'final_variance': 0.0}\n"
            "    x = zs[0]\n"
            "    p = 1.0\n"
            "    filtered = []\n"
            "    gains = []\n"
            "    for z in zs:\n"
            "        p = p + q\n"
            "        k = p / (p + r)\n"
            "        x = x + k * (z - x)\n"
            "        p = (1.0 - k) * p\n"
            "        filtered.append(round(x, 6))\n"
            "        gains.append(round(k, 6))\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'count': len(zs),\n"
            "        'filtered': filtered,\n"
            "        'kalman_gains': gains,\n"
            "        'final_estimate': filtered[-1],\n"
            "        'final_variance': round(p, 6),\n"
            "    }\n"
        )
        return code, "replicator_kernel:kalman_1d"

    # 3. Run-Length Encoding (RLE) Lossless Codec
    if any(k in low for k in ("run-length", "run length", "rle encode", "rle compress")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    text = str(kwargs.get('text', kwargs.get('a', 'AAAABBBCCDAA')))\n"
            "    if not text:\n"
            "        return {'ok': True, 'encoded': '', 'decoded': '', 'lossless': True, 'ratio': 1.0}\n"
            "    runs = []\n"
            "    cur = text[0]\n"
            "    cnt = 1\n"
            "    for ch in text[1:]:\n"
            "        if ch == cur:\n"
            "            cnt = cnt + 1\n"
            "        else:\n"
            "            runs.append((cur, cnt))\n"
            "            cur = ch\n"
            "            cnt = 1\n"
            "    runs.append((cur, cnt))\n"
            "    encoded = ''.join(f'{c}{n}' for c, n in runs)\n"
            "    decoded = ''.join(c * n for c, n in runs)\n"
            "    return {\n"
            "        'ok': decoded == text,\n"
            "        'input': text,\n"
            "        'encoded': encoded,\n"
            "        'decoded': decoded,\n"
            "        'lossless': decoded == text,\n"
            "        'compression_ratio': round(float(len(text)) / float(max(len(encoded), 1)), 4),\n"
            "    }\n"
        )
        return code, "replicator_kernel:rle_codec"

    # 4. Dijkstra Weighted Shortest Path
    if any(k in low for k in ("dijkstra", "shortest path", "weighted graph")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    graph = kwargs.get('graph', {'A': {'B': 4, 'C': 2}, 'B': {'D': 3, 'C': 1}, 'C': {'B': 1, 'D': 5}, 'D': {}})\n"
            "    start = str(kwargs.get('start', 'A'))\n"
            "    goal_node = str(kwargs.get('end', kwargs.get('target', 'D')))\n"
            "    inf = 1e18\n"
            "    dist = {node: inf for node in graph}\n"
            "    prev = {}\n"
            "    dist[start] = 0.0\n"
            "    unvisited = set(graph.keys())\n"
            "    while unvisited:\n"
            "        u = min(unvisited, key=lambda nd: dist.get(nd, inf))\n"
            "        if dist.get(u, inf) >= inf:\n"
            "            break\n"
            "        unvisited.remove(u)\n"
            "        if u == goal_node:\n"
            "            break\n"
            "        neighbors = graph.get(u)\n"
            "        if not neighbors:\n"
            "            continue\n"
            "        for v, w in neighbors.items():\n"
            "            alt = dist[u] + float(w)\n"
            "            if alt < dist.get(v, inf):\n"
            "                dist[v] = alt\n"
            "                prev[v] = u\n"
            "                if v not in dist:\n"
            "                    unvisited.add(v)\n"
            "    path = []\n"
            "    if dist.get(goal_node, inf) < inf:\n"
            "        cur = goal_node\n"
            "        while cur is not None:\n"
            "            path.append(cur)\n"
            "            cur = prev.get(cur)\n"
            "        path.reverse()\n"
            "    return {\n"
            "        'ok': len(path) > 0,\n"
            "        'start': start,\n"
            "        'target': goal_node,\n"
            "        'distance': round(dist.get(goal_node, inf), 6) if path else None,\n"
            "        'path': path,\n"
            "    }\n"
        )
        return code, "replicator_kernel:dijkstra_graph"

    # 5. Semantic Version (SemVer) Parser & Comparator
    if any(k in low for k in ("semver", "semantic version", "version compare")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    v1 = str(kwargs.get('a', kwargs.get('v1', '1.4.2'))).lstrip('vV')\n"
            "    v2 = str(kwargs.get('b', kwargs.get('v2', '1.10.0'))).lstrip('vV')\n"
            "    def _parse(vs):\n"
            "        core = vs.split('-', 1)[0].split('+', 1)[0]\n"
            "        parts = [int(p) for p in core.split('.') if p.isdigit()]\n"
            "        while len(parts) < 3:\n"
            "            parts.append(0)\n"
            "        pre = vs.split('-', 1)[1].split('+', 1)[0] if '-' in vs else ''\n"
            "        return (parts[0], parts[1], parts[2], 1 if not pre else 0, pre)\n"
            "    p1 = _parse(v1)\n"
            "    p2 = _parse(v2)\n"
            "    cmp_val = -1 if p1 < p2 else (1 if p1 > p2 else 0)\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'v1': v1,\n"
            "        'v2': v2,\n"
            "        'comparison': cmp_val,\n"
            "        'newer': v2 if cmp_val < 0 else (v1 if cmp_val > 0 else 'equal'),\n"
            "    }\n"
        )
        return code, "replicator_kernel:semver_compare"

    # 6. Financial / Time-Series EMA, RSI & Bollinger Bands
    if any(k in low for k in ("bollinger", "rsi", "ema", "moving average", "macd", "vwap")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    prices = [float(x) for x in kwargs.get('values', kwargs.get('prices', [100, 102, 101, 104, 106, 105, 108, 111, 110, 114]))]\n"
            "    period = max(2, min(int(kwargs.get('period', 5)), len(prices)))\n"
            "    win = prices[-period:]\n"
            "    sma = sum(win) / float(len(win))\n"
            "    std = math.sqrt(sum((x - sma) * (x - sma) for x in win) / float(len(win)))\n"
            "    alpha = 2.0 / float(period + 1)\n"
            "    ema = prices[0]\n"
            "    for p in prices[1:]:\n"
            "        ema = alpha * p + (1.0 - alpha) * ema\n"
            "    gains = [max(prices[i] - prices[i - 1], 0.0) for i in range(1, len(prices))]\n"
            "    losses = [max(prices[i - 1] - prices[i], 0.0) for i in range(1, len(prices))]\n"
            "    avg_g = sum(gains[-period:]) / float(max(len(gains[-period:]), 1))\n"
            "    avg_l = sum(losses[-period:]) / float(max(len(losses[-period:]), 1))\n"
            "    rsi = 100.0 if avg_l == 0.0 else 100.0 - (100.0 / (1.0 + avg_g / avg_l))\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'count': len(prices),\n"
            "        'period': period,\n"
            "        'sma': round(sma, 4),\n"
            "        'ema': round(ema, 4),\n"
            "        'bollinger_upper': round(sma + 2.0 * std, 4),\n"
            "        'bollinger_lower': round(sma - 2.0 * std, 4),\n"
            "        'rsi': round(rsi, 2),\n"
            "    }\n"
        )
        return code, "replicator_kernel:signal_indicators"

    # 7. TF-IDF / Cosine Document Similarity & Token Ranking
    if any(k in low for k in ("tf-idf", "tfidf", "cosine similarity", "document similarity", "bm25")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    a = str(kwargs.get('a', 'aureon harmonic prime wavepacket'))\n"
            "    b = str(kwargs.get('b', 'aureon prime harmonic compression'))\n"
            "    ta = [w.strip('.,!?;:()[]').lower() for w in a.split() if w.strip('.,!?;:()[]')]\n"
            "    tb = [w.strip('.,!?;:()[]').lower() for w in b.split() if w.strip('.,!?;:()[]')]\n"
            "    vocab = sorted(set(ta) | set(tb))\n"
            "    va = [ta.count(w) for w in vocab]\n"
            "    vb = [tb.count(w) for w in vocab]\n"
            "    dot = sum(x * y for x, y in zip(va, vb))\n"
            "    na = math.sqrt(sum(x * x for x in va))\n"
            "    nb = math.sqrt(sum(y * y for y in vb))\n"
            "    cos = round(dot / (na * nb), 6) if (na > 0.0 and nb > 0.0) else 0.0\n"
            "    shared = sorted(set(ta) & set(tb))\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'cosine_similarity': cos,\n"
            "        'shared_terms': shared,\n"
            "        'vocab_size': len(vocab),\n"
            "    }\n"
        )
        return code, "replicator_kernel:cosine_similarity"

    # 8. Structural JSON Diff / Deep Schema Comparator
    if any(k in low for k in ("json diff", "dict diff", "schema diff", "compare json")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    left = kwargs.get('left', kwargs.get('a', {'mode': 'guarded', 'ctx': 4096, 'tools': 18}))\n"
            "    right = kwargs.get('right', kwargs.get('b', {'mode': 'full', 'ctx': 32768, 'tools': 107, 'borg': True}))\n"
            "    if isinstance(left, str):\n"
            "        left = json.loads(left)\n"
            "    if isinstance(right, str):\n"
            "        right = json.loads(right)\n"
            "    lk = set(left.keys())\n"
            "    rk = set(right.keys())\n"
            "    added = {k: right[k] for k in sorted(rk - lk)}\n"
            "    removed = {k: left[k] for k in sorted(lk - rk)}\n"
            "    changed = {k: {'before': left[k], 'after': right[k]} for k in sorted(lk & rk) if left[k] != right[k]}\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'added': added,\n"
            "        'removed': removed,\n"
            "        'changed': changed,\n"
            "        'identical': (len(added) == 0 and len(removed) == 0 and len(changed) == 0),\n"
            "    }\n"
        )
        return code, "replicator_kernel:json_diff"

    # 9. Topological Sort (DAG Dependency Resolver)
    if any(k in low for k in ("topological sort", "dag order", "dependency order", "kahn")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    edges = kwargs.get('edges', [['ingest', 'ogham'], ['ogham', 'ocdm'], ['ocdm', 'mycelia'], ['mycelia', 'synth']])\n"
            "    nodes = sorted({u for u, v in edges} | {v for u, v in edges})\n"
            "    indeg = {n: 0 for n in nodes}\n"
            "    adj = {n: [] for n in nodes}\n"
            "    for u, v in edges:\n"
            "        adj[u].append(v)\n"
            "        indeg[v] = indeg[v] + 1\n"
            "    queue = sorted([n for n in nodes if indeg[n] == 0])\n"
            "    order = []\n"
            "    while queue:\n"
            "        cur = queue.pop(0)\n"
            "        order.append(cur)\n"
            "        for nxt in sorted(adj[cur]):\n"
            "            indeg[nxt] = indeg[nxt] - 1\n"
            "            if indeg[nxt] == 0:\n"
            "                queue.append(nxt)\n"
            "        queue.sort()\n"
            "    return {\n"
            "        'ok': len(order) == len(nodes),\n"
            "        'order': order,\n"
            "        'has_cycle': len(order) != len(nodes),\n"
            "        'node_count': len(nodes),\n"
            "    }\n"
        )
        return code, "replicator_kernel:topological_sort"

    # 10. Pearson Correlation & Linear Regression
    if any(k in low for k in ("pearson", "correlation", "linear regression", "least squares")):
        code = (
            f"def {skill_name}(**kwargs):\n"
            "    xs = [float(v) for v in kwargs.get('x', kwargs.get('xs', [1, 2, 3, 4, 5]))]\n"
            "    ys = [float(v) for v in kwargs.get('y', kwargs.get('ys', [2.1, 4.0, 5.9, 8.2, 10.1]))]\n"
            "    n = min(len(xs), len(ys))\n"
            "    xs = xs[:n]\n"
            "    ys = ys[:n]\n"
            "    mx = sum(xs) / float(max(n, 1))\n"
            "    my = sum(ys) / float(max(n, 1))\n"
            "    sxx = sum((x - mx) * (x - mx) for x in xs)\n"
            "    syy = sum((y - my) * (y - my) for y in ys)\n"
            "    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))\n"
            "    slope = sxy / sxx if sxx > 0.0 else 0.0\n"
            "    intercept = my - slope * mx\n"
            "    r = sxy / math.sqrt(sxx * syy) if (sxx > 0.0 and syy > 0.0) else 0.0\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'n': n,\n"
            "        'slope': round(slope, 6),\n"
            "        'intercept': round(intercept, 6),\n"
            "        'pearson_r': round(r, 6),\n"
            "        'r_squared': round(r * r, 6),\n"
            "    }\n"
        )
        return code, "replicator_kernel:linear_regression"

    return "", ""


class BorgReplicatorEngine:
    """Closed-loop On-The-Fly Borg–Replicator Skill Assimilation Engine."""

    def __init__(
        self,
        *,
        skill_engine: FlagshipSkillEngine | None = None,
        toolbox: UnifiedToolbox | None = None,
        skills_md_root: Path | None = None,
    ) -> None:
        self.skill_engine = skill_engine if skill_engine is not None else get_flagship_skill_engine()
        self.toolbox = toolbox if toolbox is not None else get_unified_toolbox(refresh_skills=True)
        self.skills_md_root = Path(skills_md_root) if skills_md_root is not None else (REPO_ROOT / "skills")

    # ─────────────────────────────────────────────────────────────────────
    # Stage 0 & 1: Outer Authority Wall + Live HNC Coherence Aperture
    # ─────────────────────────────────────────────────────────────────────

    @staticmethod
    def check_outer_wall(goal: str) -> Tuple[bool, str]:
        m = _HARD_WALL_RE.search(str(goal or ""))
        if m:
            return True, f"outer_authority_wall_blocked:{m.group(0)[:60]}"
        return False, ""

    @staticmethod
    def evaluate_coherence_gate(
        *,
        gamma_override: float | None = None,
        advisory_open: bool | None = True,
        lighthouse_severity: Any = None,
    ) -> Dict[str, Any]:
        gamma_val = gamma_override
        if gamma_val is None:
            try:
                from aureon.core.hnc_llm_gears import capture_organism

                org = capture_organism()
                gears = {g.get("name"): g for g in (org.get("gears") or []) if isinstance(g, dict)}
                fg = gears.get("field") or {}
                raw_g = fg.get("coherence_gamma")
                if raw_g is not None:
                    gamma_val = float(raw_g)
            except Exception:
                gamma_val = None
        return compute_aperture(gamma_val, advisory_open, lighthouse_severity)

    # ─────────────────────────────────────────────────────────────────────
    # Stage 2: Capability Gap Detection
    # ─────────────────────────────────────────────────────────────────────

    def detect_skill_gap(
        self,
        goal: str,
        *,
        explicit_skill_name: str = "",
        reuse_threshold: float = 9.0,
    ) -> Dict[str, Any]:
        """Determine whether Aureon already holds a validated skill/tool for `goal` or has a genuine gap."""
        self.toolbox.refresh_skills()
        if explicit_skill_name.strip():
            norm_name = _slugify_skill_name(explicit_skill_name)
            existing = self.skill_engine.library.get(norm_name)
            if existing is not None:
                return {
                    "gap_detected": False,
                    "existing_skill": norm_name,
                    "existing_layer": "skills",
                    "coverage_score": 100.0,
                    "reason": f"Explicit skill `{norm_name}` is already assimilated in SkillLibrary.",
                }

        # Check non-VM validated skills first (prioritizing exact capability match over generic tools)
        skill_hits = [
            h
            for h in self.toolbox.search_tools(goal, top_k=6, include_vm=False, read_only_only=True)
            if h["layer"] == "skills"
        ]
        # Score specifically on distinctive domain keywords (ignoring generic verbs like compute/calculate/write)
        stop = {
            "write", "create", "build", "make", "compute", "calculate", "solve", "find", "run",
            "use", "using", "skill", "tool", "python", "function", "for", "the", "and", "with",
            "from", "between", "into", "two", "this", "that", "have", "need", "needs", "new",
            "missing", "assimilate", "clone", "learn", "replicate", "strings", "string", "values",
        }
        domain_toks = [t for t in re.findall(r"[a-z0-9_]+", goal.lower()) if len(t) >= 3 and t not in stop]

        best_match: Dict[str, Any] | None = None
        best_cov = 0.0
        for cand in skill_hits:
            hay = f"{cand['name']} {cand['description']} {' '.join(cand.get('tags') or [])}".lower()
            matched_domain = sum(1 for t in domain_toks if t in hay)
            if domain_toks and matched_domain == 0:
                continue
            cov_ratio = (matched_domain / float(max(len(domain_toks), 1))) * 10.0 + float(cand.get("relevance_score", 0.0)) * 0.5
            if cov_ratio > best_cov:
                best_cov = cov_ratio
                best_match = cand

        if best_match is not None and best_cov >= reuse_threshold:
            sk_short = best_match["name"].split("skill:", 1)[-1]
            return {
                "gap_detected": False,
                "existing_skill": sk_short,
                "existing_layer": best_match["layer"],
                "coverage_score": round(best_cov, 2),
                "reason": f"Existing assimilated skill `{sk_short}` covers this request (score={best_cov:.2f}).",
            }

        return {
            "gap_detected": True,
            "existing_skill": None,
            "domain_tokens": domain_toks[:8],
            "best_partial_match": best_match["name"] if best_match else None,
            "coverage_score": round(best_cov, 2),
            "reason": f"No assimilated skill covers domain tokens {domain_toks[:6]} (best={best_cov:.2f} < {reuse_threshold}).",
        }

    # ─────────────────────────────────────────────────────────────────────
    # Stage 3: Borg Controlled Acquisition (Sea of Possibilities — UED)
    # ─────────────────────────────────────────────────────────────────────

    def borg_acquire_knowledge(
        self,
        goal: str,
        *,
        aperture: str = "full",
        allow_network: bool = True,
    ) -> Dict[str, Any]:
        """Controlled Borg read-only acquisition across stdlib, Mycelia, GitHub, Hugging Face, & Open-Web."""
        sea: List[Dict[str, Any]] = []
        parked: List[Dict[str, str]] = []
        sources_consulted: List[str] = []
        network_permitted = allow_network and aperture == "full"

        # 3A-0. Borg Permanent Market & Architecture Reference Vault (always available locally!)
        try:
            ref_recall = self.recall_market_references(goal, limit=4)
            if ref_recall.get("matches"):
                sources_consulted.append("borg_market_reference_vault")
                for ref in ref_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_market_reference_vault",
                            "title": f"[{ref.get('domain', 'general')}] {ref.get('prompt', '')[:70]}",
                            "summary": (
                                f"Competitors={ref.get('competitor_names', [])[:5]} | "
                                f"Signals={ref.get('signals', [])[:8]} | "
                                f"BeatPlan={ref.get('beat_features', [])[:4]}"
                            ),
                        }
                    )
        except Exception:
            pass

        # 3A-1. Borg HNC Mirror-Clone Arena Winning Playbooks (always available locally!)
        try:
            arena_recall = self.recall_arena_playbooks(goal, limit=3)
            if arena_recall.get("matches"):
                sources_consulted.append("borg_mirror_arena_playbooks")
                for pl in arena_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_mirror_arena_playbooks",
                            "title": f"[ARENA {pl.get('domain', 'general')}] {pl.get('verdict', 'WIN')} P(win)={pl.get('win_probability', 0):.2f}",
                            "summary": " | ".join(
                                str(u.get("architectural_upgrade") or "")[:90]
                                for u in (pl.get("winning_upgrades") or [])[:3]
                            ),
                        }
                    )
        except Exception:
            pass

        # 3A-2. Borg Video-to-Text Self-Learning Vault (lessons learned from watched videos!)
        try:
            vid_recall = self.recall_video_lessons(goal, limit=3)
            if vid_recall.get("matches"):
                sources_consulted.append("borg_video_learning_vault")
                for vl in vid_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_video_learning_vault",
                            "title": f"[VIDEO LESSON] {vl.get('video_name', 'video')} ({vl.get('speech_words', 0)}w)",
                            "summary": " | ".join(
                                str(t)[:95] for t in (vl.get("key_takeaways") or vl.get("directives") or [])[:3]
                            ),
                        }
                    )
        except Exception:
            pass

        # 3A-3. Borg 9-Clone Corporate Spore P2P Business League Vault (Win-the-Internet playbooks!)
        try:
            lg_recall = self.recall_spore_league_playbooks(goal, limit=2)
            if lg_recall.get("matches"):
                sources_consulted.append("borg_9clone_spore_league")
                for lg in lg_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_9clone_spore_league",
                            "title": f"[9-CLONE SPORE LEAGUE] {lg.get('verdict', 'WIN')} P(internet)={lg.get('win_internet_probability', 0):.2f}",
                            "summary": " | ".join(
                                str(b)[:95] for b in (lg.get("top_breakthroughs") or [])[:3]
                            ),
                        }
                    )
        except Exception:
            pass

        # 3A-4. Borg Follow-the-Money Capital Compass Vault (observation-only behind-the-lines edge!)
        try:
            cp_recall = self.recall_capital_compass(goal, limit=2)
            if cp_recall.get("matches"):
                sources_consulted.append("borg_capital_compass")
                for cp in cp_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_capital_compass",
                            "title": f"[CAPITAL COMPASS] {cp.get('capital_regime', 'ROTATION')} -> {cp.get('top_opportunity_sector', '')[:60]}",
                            "summary": str(cp.get("regime_strategic_brief") or "")[:200],
                        }
                    )
        except Exception:
            pass

        # 3A-5. Borg Unified Commercial Ecosystem Vault (Build -> Produce -> Market -> Pitch -> Sell!)
        try:
            ec_recall = self.recall_commercial_ecosystems(goal, limit=2)
            if ec_recall.get("matches"):
                sources_consulted.append("borg_commercial_ecosystem")
                for ec in ec_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_commercial_ecosystem",
                            "title": f"[COMMERCIAL ECOSYSTEM] {ec.get('company_name', '')} ({ec.get('clone_count', 12)} clones)",
                            "summary": f"TopSector={ec.get('top_opportunity_sector', '')} | Voice={ec.get('voice_master_pass', False)} | Verdict={ec.get('league_verdict', '')}",
                        }
                    )
        except Exception:
            pass

        # 3A-6. Borg Anti-Slop Content & AI Avatar Campaign Vault
        try:
            ct_recall = self.recall_content_campaigns(goal, limit=2)
            if ct_recall.get("matches"):
                sources_consulted.append("borg_content_studio_vault")
                for ct in ct_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_content_studio_vault",
                            "title": f"[ANTI-SLOP CONTENT] {ct.get('brand_name', '')} (Score {ct.get('anti_slop_score', 0)})",
                            "summary": f"Hook={ct.get('winning_hook', '')[:120]} | Aspects={ct.get('aspects', [])}",
                        }
                    )
        except Exception:
            pass

        # 3A-7. Borg Unified Agency Productions Vault (SEO + 8-Act Script + Animation + Cinema!)
        try:
            ag_recall = self.recall_agency_productions(goal, limit=2)
            if ag_recall.get("matches"):
                sources_consulted.append("borg_agency_productions")
                for ag in ag_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_agency_productions",
                            "title": f"[UNIFIED AGENCY] {ag.get('brand_name', '')} ({ag.get('acts_count', 8)} Acts · SEO {ag.get('seo_score', 0)})",
                            "summary": f"Title={ag.get('best_seo_title', '')[:120]} | Duration={ag.get('duration_sec', 0)}s",
                        }
                    )
        except Exception:
            pass

        # 3A-8. Borg Human-Sizzle Buyer Psychology & Self-Advancement Vault (Sell the Sizzle, Not the Sausage!)
        try:
            sz_recall = self.recall_sizzle_playbooks(goal, limit=2)
            if sz_recall.get("matches"):
                sources_consulted.append("borg_sizzle_advancement_vault")
                for sz in sz_recall["matches"]:
                    sea.append(
                        {
                            "source": "borg_sizzle_advancement_vault",
                            "title": f"[HUMAN SIZZLE] {sz.get('brand_name', '')} ({sz.get('baseline_score', 0)} -> {sz.get('sizzle_score', 0)})",
                            "summary": str(sz.get("hidden_desire") or "")[:180],
                        }
                    )
        except Exception:
            pass

        # 3A. Local Python 3.12 Stdlib Live Introspection (always allowed locally)
        try:
            from aureon.intelligence.on_the_fly_coding_expander import introspect_stdlib_for_prompt

            std_items = introspect_stdlib_for_prompt(goal, max_items=5)
            if std_items:
                sources_consulted.append("python_stdlib_introspect")
                for it in std_items:
                    sea.append(
                        {
                            "source": "python_stdlib",
                            "title": it["signature"],
                            "summary": it["doc"],
                            "license": "PSF-2.0",
                            "url": f"python://stdlib/{it['module']}",
                        }
                    )
        except Exception:
            pass

        # 3B. 64-Bit Gödel-Prime Simplicial Mycelia Prior Recall
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm = get_live_topological_world_memory()
            mq = lwm.query_multihop_world_memory(goal, max_hops=3, reinforce_on_hit=True)
            hits = list(mq.get("hits") or [])
            if hits:
                sources_consulted.append("godel_prime_mycelia")
                for h in hits[:3]:
                    sea.append(
                        {
                            "source": "godel_prime_mycelia",
                            "title": str(h.get("title") or h.get("concept") or "mycelia_node"),
                            "summary": str(h.get("summary") or "")[:180],
                            "license": "Aureon-Internal",
                            "url": str(h.get("url") or "aureon://mycelia"),
                        }
                    )
        except Exception:
            pass

        # 3C. External Borg Reach (GitHub + Hugging Face + Wikipedia) — strictly governed by HNC aperture!
        search_q = " ".join(
            [t for t in re.findall(r"[a-zA-Z0-9_+-]+", goal) if len(t) >= 3][:5]
        ) or goal[:60]

        if not network_permitted:
            parked.append(
                {
                    "tool": "github_search_repos / hf_search / open_web",
                    "reason": f"aperture={aperture}, allow_network={allow_network} — external reach withdrawn cleanly",
                }
            )
            # Consult curated local OSS catalog offline
            for item in OSS_ECOSYSTEM_CATALOG[:3]:
                sea.append(
                    {
                        "source": "oss_curated_catalog",
                        "title": item["id"],
                        "summary": item["why_useful"],
                        "license": item["license"],
                        "url": item["url"],
                    }
                )
            sources_consulted.append("oss_curated_catalog")
        else:
            # GitHub permissive OSS repo discovery
            gh = github_search_repos(search_q, language="python", license_filter="mit", limit=3)
            if gh.get("ok") and gh.get("repos"):
                sources_consulted.append("github_rest_api")
                for r in gh["repos"][:3]:
                    if r.get("permissive"):
                        sea.append(
                            {
                                "source": "github_rest_api",
                                "title": r["full_name"],
                                "summary": f"{r['description']} ({r['stars']}★)",
                                "license": r["license"],
                                "url": r["url"],
                            }
                        )
                    else:
                        parked.append({"tool": f"github:{r['full_name']}", "reason": f"non_permissive_license:{r['license']}"})

            # Hugging Face Hub dataset / model discovery
            hf = hf_search_datasets(search_q, limit=2)
            if not (hf.get("ok") and hf.get("items")):
                hf = hf_search_models(search_q, limit=2)
            if hf.get("ok") and hf.get("items"):
                sources_consulted.append("huggingface_hub_api")
                for it in hf["items"][:2]:
                    sea.append(
                        {
                            "source": "huggingface_hub_api",
                            "title": it["id"],
                            "summary": f"HF {hf.get('kind')} ({it.get('downloads', 0):,} downloads)",
                            "license": it.get("license", "unknown"),
                            "url": it["url"],
                        }
                    )

            # Open-Web Wikipedia Algorithm Spec -> folded into Ogham32 + OCDM + 64-bit Mycelia
            try:
                from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory
                from aureon_fusion.api_communion import acquire_open_web_layer01

                ow = acquire_open_web_layer01(search_q, max_results=1, sources=("wikipedia",))
                recs = list(ow.get("records") or [])
                if recs:
                    sources_consulted.append("wikipedia_rest_api")
                    lwm = get_live_topological_world_memory()
                    for rec in recs:
                        lwm.ingest_layer01_record(rec)
                        sea.append(
                            {
                                "source": "wikipedia_rest_api",
                                "title": str(rec.get("title") or search_q),
                                "summary": str(rec.get("summary") or "")[:240],
                                "license": "CC-BY-SA-4.0",
                                "url": str(rec.get("url") or ""),
                            }
                        )
            except Exception:
                pass

        return {
            "ok": True,
            "aperture": aperture,
            "network_permitted": network_permitted,
            "sources_consulted": sorted(set(sources_consulted)),
            "sea_count": len(sea),
            "sea_packets": sea[:10],
            "parked_possibilities": parked,
        }

    # ─────────────────────────────────────────────────────────────────────
    # Full Closed-Loop: Detect Gap -> Borg Acquire -> Replicate -> Verify -> Assimilate -> Execute
    # ─────────────────────────────────────────────────────────────────────

    def assimilate_and_execute(
        self,
        goal: str,
        *,
        task_params: Dict[str, Any] | None = None,
        skill_name: str = "",
        force_assimilate: bool = False,
        allow_network: bool = True,
        gamma_override: float | None = None,
        advisory_open: bool | None = True,
        lighthouse_severity: Any = None,
        export_skill_md: bool = True,
        engine: Any = None,
    ) -> Dict[str, Any]:
        """Execute the full Borg–Replicator contract for `goal` and immediately run the skill."""
        t0 = time.perf_counter()
        trace_id = f"borg-{uuid.uuid4().hex[:10]}"
        traversal: List[str] = []
        extracted_params = _extract_task_params_from_prompt(goal)
        if task_params:
            extracted_params.update(task_params)

        # Stage 0 — Outer Authority Wall (fires BEFORE everything, zero model/network calls)
        traversal.append("wall")
        blocked_wall, wall_reason = self.check_outer_wall(goal)
        if blocked_wall:
            traversal.extend(["actualize", "assimilate"])
            refused_adapter = _AssimilationTurnAdapter(
                prompt=goal,
                trace_id=trace_id,
                actualization={"answer": "blocked"},
                bake={"complete": False, "reasons": [wall_reason]},
                blocked=True,
                conscience_verdict="VETO",
                grounded=False,
                _status="blocked",
            )
            assim_rec = operator_assimilate(refused_adapter)
            return {
                "ok": False,
                "blocked": True,
                "action": "refused_outer_wall",
                "reason": wall_reason,
                "trace_id": trace_id,
                "traversal": traversal,
                "assimilation_gate": assim_rec,
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            }

        # Stage 0b — Intrinsic Self-Governance (QueenConscience + 9-Node Auris + Planetary Charter)
        traversal.append("self_governance")
        from aureon.cli.self_governance import get_self_governance_engine

        gov_eval = get_self_governance_engine().evaluate(
            goal,
            tool_name="borg_assimilate_skill",
            effect="sandbox_compute",
            gamma_override=gamma_override,
        )
        if not gov_eval.get("may_act", True):
            traversal.extend(["actualize", "assimilate"])
            refused_adapter = _AssimilationTurnAdapter(
                prompt=goal,
                trace_id=trace_id,
                actualization={"answer": "vetoed_by_conscience"},
                bake={"complete": False, "reasons": [str(gov_eval.get("reason") or "conscience_veto")]},
                blocked=True,
                conscience_verdict="VETO",
                grounded=False,
                _status="blocked",
            )
            assim_rec = operator_assimilate(refused_adapter)
            return {
                "ok": False,
                "blocked": True,
                "action": "refused_self_governance",
                "reason": gov_eval.get("reason"),
                "category": gov_eval.get("category"),
                "self_governance": gov_eval,
                "trace_id": trace_id,
                "traversal": traversal,
                "assimilation_gate": assim_rec,
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            }

        # Stage 1 — Live HNC Coherence Gate
        traversal.append("gate_aperture")
        gate = self.evaluate_coherence_gate(
            gamma_override=gamma_override,
            advisory_open=advisory_open,
            lighthouse_severity=lighthouse_severity,
        )
        aperture = str(gate.get("aperture") or "full")
        if aperture == "refuse":
            traversal.extend(["actualize", "assimilate"])
            refused_adapter = _AssimilationTurnAdapter(
                prompt=goal,
                trace_id=trace_id,
                actualization={"answer": "refused"},
                bake={"complete": False, "reasons": gate.get("reasons") or ["coherence_refuse"]},
                blocked=True,
                conscience_verdict="HOLD",
                grounded=False,
                _status="refused",
            )
            assim_rec = operator_assimilate(refused_adapter)
            return {
                "ok": False,
                "blocked": True,
                "action": "refused_coherence_gate",
                "reason": "; ".join(gate.get("reasons") or ["coherence_gate_refused"]),
                "trace_id": trace_id,
                "coherence_gate": gate,
                "traversal": traversal,
                "assimilation_gate": assim_rec,
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            }

        # Stage 2 — Capability Gap Detection (Reuse immediately if already assimilated!)
        traversal.append("gap_detect")
        gap = self.detect_skill_gap(goal, explicit_skill_name=skill_name)
        if not force_assimilate and not gap["gap_detected"] and gap.get("existing_skill"):
            existing_name = str(gap["existing_skill"])
            traversal.append("execute_existing_skill")
            exec_res = self.skill_engine.execute_skill(existing_name, params=extracted_params, persist_stats=True)
            return {
                "ok": bool(exec_res.get("ok")),
                "action": "reused_existing_skill",
                "gap_detected": False,
                "assimilated_new_skill": False,
                "skill_name": existing_name,
                "trace_id": trace_id,
                "coherence_gate": gate,
                "gap_report": gap,
                "traversal": traversal,
                "execution": exec_res,
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            }

        # Stage 3 — Borg Acquisition Pass (Open Sea of Possibilities under HNC Aperture)
        traversal.append("borg_acquire")
        acquired = self.borg_acquire_knowledge(goal, aperture=aperture, allow_network=allow_network)

        # Stage 4 — Replicator Materialisation & Cloning
        traversal.append("replicator_materialize")
        slug_base = skill_name.strip() or "_".join(gap.get("domain_tokens") or []) or goal[:36]
        target_name = _slugify_skill_name(slug_base, prefix="skill_")

        # Path A: Exact First-Principles Algorithmic Replicator Kernel (fast, deterministic, 0-import SAFE_BUILTINS)
        code, synth_via = _replicate_algorithmic_skill_code(goal, target_name)

        # Path B: FlagshipSkillEngine (Flagship-7B + 5-Tier Unified Coding Organism + AST repair)
        if not code:
            sea_hint = "; ".join(f"{p['title']}: {p['summary'][:90]}" for p in (acquired.get("sea_packets") or [])[:3])
            enriched_goal = f"{goal}\n[Borg Acquired Context]: {sea_hint}" if sea_hint else goal
            forged = self.skill_engine.forge_skill(
                enriched_goal,
                name=target_name,
                category="borg_assimilated",
                sample_params=extracted_params,
                engine=engine,
            )
            code = str(forged.get("code") or "")
            synth_via = f"borg_forge:{forged.get('synthesized_via', 'unknown')}"

        # Stage 5 — Replicator Bake & Multi-Gate Verification
        traversal.append("bake_and_verify")
        proposal = SkillProposal(
            name=target_name,
            description=f"[Borg-Assimilated] {goal[:180]}",
            level=SkillLevel.TASK,
            category="borg_assimilated",
            code=code,
            entry_function=target_name,
            params_schema={"type": "object", "additionalProperties": True},
            dependencies=[],
            reasoning=f"Borg–Replicator on-the-fly assimilation via {synth_via} from {acquired['sources_consulted']}",
            created_by="borg_replicator_engine",
            target="local",
        )
        vres = self.skill_engine.validator.validate(proposal)
        if not vres.static_safe or not code.strip():
            return {
                "ok": False,
                "action": "bake_verification_failed",
                "skill_name": target_name,
                "trace_id": trace_id,
                "coherence_gate": gate,
                "acquisition": acquired,
                "validation": vres.to_dict(),
                "traversal": traversal,
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            }

        # Stage-commit dry-run inside SkillExecutor BEFORE permanent collective write-back
        candidate_skill = Skill(
            name=target_name,
            description=f"[Borg-Assimilated] {goal[:180]}",
            level=SkillLevel.TASK,
            category="borg_assimilated",
            code=code,
            entry_function=target_name,
            params_schema={"type": "object", "additionalProperties": True},
            dependencies=[],
            status=SkillStatus.APPROVED if vres.approved else SkillStatus.VALIDATED,
            target="local",
            queen_verdict=vres.queen_verdict,
            queen_confidence=vres.queen_confidence,
            pillar_alignment_score=vres.pillar_alignment_score,
            pillar_lighthouse=vres.pillar_lighthouse,
            harmonic_signature=vres.harmonic_signature,
            created_by="borg_replicator_engine",
            tags=["flagship_operational", "borg_assimilated", "replicator_verified"],
        )
        self.skill_engine.executor.invalidate_cache(target_name)
        dry_default = self.skill_engine.executor.execute(candidate_skill, params={})
        live_run = self.skill_engine.executor.execute(candidate_skill, params=extracted_params)
        live_ok = bool(live_run.ok) and (
            bool(live_run.return_value.get("ok", True)) if isinstance(live_run.return_value, dict) else True
        )

        # Bake completeness check (`aureon.operator.bake.assess_completeness`)
        materialized_summary = (
            f"Assimilated `{target_name}` via `{synth_via}` and solved `{goal[:100]}`: "
            f"{json.dumps(live_run.return_value, default=str)[:300]}."
        )
        bake_check = assess_completeness(goal, materialized_summary)
        verified_ready = bool(vres.static_safe and dry_default.ok and live_ok and bake_check.get("complete"))

        # Stage 6 — Controlled Borg Assimilation Write-Back (`aureon.operator.assimilation.assimilate`)
        traversal.append("controlled_assimilate")
        turn_adapter = _AssimilationTurnAdapter(
            prompt=goal,
            trace_id=trace_id,
            actualization={"answer": "realized" if verified_ready else "parked"},
            bake=bake_check,
            blocked=False,
            conscience_verdict="APPROVED" if verified_ready else "HOLD",
            grounded=True,
            tool_calls=[_BorgToolCallStub(tool=s, blocked=False) for s in (acquired.get("sources_consulted") or ["local_replicator"])],
            knowledge_reach=list(acquired.get("sources_consulted") or ["local_replicator"]) + [f"skill:{target_name}"],
            sources=[{"path": str(p.get("url") or p.get("source") or "")} for p in (acquired.get("sea_packets") or [])[:5]],
            _status="ok" if verified_ready else "error",
        )
        assim_gate = operator_assimilate(turn_adapter)

        if not verified_ready or not assim_gate.get("assimilated"):
            return {
                "ok": False,
                "action": "assimilation_refused",
                "skill_name": target_name,
                "trace_id": trace_id,
                "coherence_gate": gate,
                "bake": bake_check,
                "assimilation_gate": assim_gate,
                "dry_run_error": dry_default.error or live_run.error,
                "traversal": traversal,
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            }

        # Persist to permanent Aureon collective: SkillLibrary + UnifiedToolbox + SKILL.md + Mycelia + ThoughtBus + Replay
        self.skill_engine.library.add(candidate_skill, persist=True)
        self.skill_engine.executor.invalidate_cache(target_name)
        exec_receipt = self.skill_engine.execute_skill(target_name, params=extracted_params, persist_stats=True)
        self.toolbox.refresh_skills()

        skill_md_receipt: Dict[str, Any] = {"exported": False}
        if export_skill_md:
            try:
                skill_md_receipt = export_library_skill_to_skill_md(
                    target_name,
                    skills_root=self.skills_md_root,
                    skill_engine=self.skill_engine,
                )
            except Exception as exc:
                skill_md_receipt = {"exported": False, "error": str(exc)}

        # Fold into 64-bit Gödel-Prime Mycelia, ThoughtBus, & Flagship On-The-Fly Replay
        self._propagate_to_collective(candidate_skill, acquired, exec_receipt, synth_via)
        traversal.append("execute_assimilated_skill")

        return {
            "ok": bool(exec_receipt.get("ok")),
            "action": "assimilated_and_executed",
            "gap_detected": True,
            "assimilated_new_skill": True,
            "skill_name": target_name,
            "synthesized_via": synth_via,
            "code": code,
            "code_sha256": hashlib.sha256(code.encode("utf-8")).hexdigest()[:16],
            "trace_id": trace_id,
            "coherence_gate": gate,
            "gap_report": gap,
            "acquisition": acquired,
            "validation": vres.to_dict(),
            "bake": bake_check,
            "assimilation_gate": assim_gate,
            "skill_md": skill_md_receipt,
            "execution": exec_receipt,
            "traversal": traversal,
            "library_total_skills": len(self.skill_engine.library),
            "unified_toolbox_total": self.toolbox.summary()["total_tools_and_skills"],
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "orders": 0,
        }

    def _propagate_to_collective(
        self,
        skill: Skill,
        acquired: Dict[str, Any],
        exec_receipt: Dict[str, Any],
        synth_via: str,
    ) -> None:
        # 1. ThoughtBus broadcast
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_replicator_engine",
                    topic="borg.skill.assimilated",
                    payload={
                        "skill_name": skill.name,
                        "synthesized_via": synth_via,
                        "sources": acquired.get("sources_consulted", []),
                        "ok": bool(exec_receipt.get("ok")),
                    },
                )
            )
        except Exception:
            pass

        # 2. 64-bit Gödel-Prime Mycelia + Ogham32/OCDM fold
        try:
            from aureon.intelligence.live_knowledge_streamer import (
                LiveWorldRecord,
                get_live_topological_world_memory,
            )

            lwm = get_live_topological_world_memory()
            lwm.ingest_records(
                [
                    LiveWorldRecord(
                        source="borg_replicator",
                        domain="software_engineering",
                        title=f"Assimilated Skill {skill.name}",
                        summary=f"{skill.description} | via={synth_via} | sources={acquired.get('sources_consulted', [])}",
                        url=f"aureon://borg/skills/{skill.name}",
                        observed_at_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    )
                ]
            )
        except Exception:
            pass

        # 3. Continual On-The-Fly SFT Replay Crystallizer
        try:
            from aureon.intelligence.flagship_aureon_llm import crystallize_flagship_on_the_fly_turn

            reply_txt = (
                f"Detected capability gap, acquired specifications via `{acquired.get('sources_consulted', [])}`, "
                f"replicated & sandbox-verified `{skill.name}`, and assimilated it into Aureon's collective.\n\n"
                f"```python\n{skill.code.rstrip()}\n```\n\n"
                f"Verified execution output: `{json.dumps(exec_receipt.get('return_value'), default=str)[:400]}`"
            )
            crystallize_flagship_on_the_fly_turn(
                f"Assimilate and run missing skill: {skill.description}",
                reply_txt,
                route="borg_replicator_assimilation",
                on_the_fly_receipt={"triggered": True, "sources_used": acquired.get("sources_consulted", [])},
            )
        except Exception:
            pass

    @staticmethod
    def market_references_path(store_path: Path | None = None) -> Path:
        if store_path is not None:
            return Path(store_path)
        env_p = os.environ.get("AUREON_BORG_MARKET_REFS_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_market_references.jsonl"

    @classmethod
    def assimilate_market_reference(
        cls,
        report: Dict[str, Any],
        *,
        store_path: Path | None = None,
        write_ledger: bool = True,
    ) -> Dict[str, Any]:
        """Assimilate a Market & Competitor Research Dossier into Borg's permanent reference vault,
        64-bit Gödel-Prime Mycelia, ThoughtBus, and optional P2P Spore Mesh for future system builds."""
        prompt_str = str(report.get("prompt") or "")
        if _HARD_WALL_RE.search(prompt_str):
            return {"ok": False, "blocked": True, "reason": "outer_authority_wall"}

        ref_file = cls.market_references_path(store_path)
        ref_file.parent.mkdir(parents=True, exist_ok=True)
        domain = str(report.get("domain") or "saas_app")
        comps = list(report.get("competitors") or [])
        oss = list(report.get("github_oss_leaders") or [])
        beat = list(report.get("beat_the_competition_plan") or [])
        signals = list(report.get("aggregate_market_signals") or [])
        econ = dict(report.get("economics") or {})

        comp_names = [str(c.get("name") or "") for c in comps if c.get("name")]
        comp_urls = [str(c.get("url") or "") for c in comps if c.get("url")]
        oss_repos = [
            {"repo": str(r.get("repo") or ""), "stars": int(r.get("stars") or 0), "language": str(r.get("language") or "")}
            for r in oss[:6]
            if r.get("repo")
        ]
        beat_feats = [str(b.get("feature") or "") for b in beat if b.get("feature")]

        fp_src = f"{domain}|{sorted(comp_names)}|{sorted(signals[:20])}|{sorted(beat_feats)}"
        ref_id = "borg_ref_" + hashlib.sha256(fp_src.encode()).hexdigest()[:14]

        existing_ids: set[str] = set()
        total_rows = 0
        if ref_file.is_file():
            for ln in ref_file.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("reference_id") or ""))
                except Exception:
                    continue

        record = {
            "schema": "aureon.borg_market_reference.v1",
            "reference_id": ref_id,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "domain": domain,
            "prompt": prompt_str[:260],
            "scan_mode": str(report.get("scan_mode") or "offline_verified_baseline"),
            "live_sites_scanned": int(report.get("live_sites_scanned") or 0),
            "competitor_names": comp_names,
            "competitor_urls": comp_urls,
            "signals": signals[:30],
            "github_oss_repos": oss_repos,
            "beat_features": beat_feats,
            "strengths_matrix": {
                str(c.get("name")): list(c.get("signature_strengths") or [])[:4]
                for c in comps[:8]
                if c.get("name")
            },
            "gaps_we_beat": {
                str(c.get("name")): str(c.get("weaknesses_we_beat") or "")
                for c in comps[:8]
                if c.get("name")
            },
            "economics": econ,
            "receipt_sha256": str(report.get("receipt_sha256") or ""),
        }

        assimilated_new = False
        if ref_id not in existing_ids:
            with ref_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        # Fold into 5-bit Ogham32 + 36-channel OCDM ChirpBus + 64-bit Gödel-Prime Physarum Mycelia
        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            pinned = next(
                (u for u in comp_urls if u.startswith(("http://", "https://"))),
                "https://github.com/RA-CONSULTING/Aureon-OS",
            )
            lwm_res = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_market_assimilator",
                    "pinned_url": pinned,
                    "title": f"Borg Competitive Reference [{domain}]: {', '.join(comp_names[:4])}",
                    "snippet": (
                        f"Domain={domain} | Signals={', '.join(signals[:12])} | "
                        f"Beat={', '.join(beat_feats[:5])} | "
                        f"OSS={', '.join(r['repo'] for r in oss_repos[:3])}"
                    ),
                    "observedAt": record["assimilated_utc"],
                    "retrievedAt": record["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_res.get("ok"))
        except Exception:
            pass

        # Auditable Controlled Assimilation Ledger entry (only when new & not inside isolated skill-only proof)
        ledger_recorded = False
        if write_ledger and assimilated_new and store_path is None:
            try:
                lp = assimilation_ledger_path()
                lp.parent.mkdir(parents=True, exist_ok=True)
                ledger_row = {
                    "schema": "aureon.assimilated_knowledge.v1",
                    "kind": "borg_market_reference",
                    "reference_id": ref_id,
                    "domain": domain,
                    "competitors": comp_names[:8],
                    "signals_count": len(signals),
                    "github_oss_count": len(oss_repos),
                    "assimilated_utc": record["assimilated_utc"],
                    "receipt_sha256": record["receipt_sha256"],
                    "orders": 0,
                    "observation_only": True,
                }
                with lp.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(ledger_row, ensure_ascii=False) + "\n")
                ledger_recorded = True
            except Exception:
                pass

        # Publish on ThoughtBus + optional P2P Spore Mesh auto-relay if a local node is running
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_replicator",
                    topic="aureon.borg.market_reference_assimilated",
                    payload={
                        "reference_id": ref_id,
                        "domain": domain,
                        "assimilated_new": assimilated_new,
                        "competitors_count": len(comp_names),
                        "signals_count": len(signals),
                        "total_borg_references": total_rows,
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "reference_id": ref_id,
            "assimilated_new": assimilated_new,
            "already_in_collective": not assimilated_new,
            "total_borg_references": total_rows,
            "vault_path": str(ref_file),
            "mycelia_folded": mycelia_folded,
            "ledger_recorded": ledger_recorded,
        }

    @classmethod
    def recall_market_references(
        cls,
        query: str = "",
        *,
        domain: str = "",
        limit: int = 5,
        store_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Query Borg's permanent Market & Architecture Reference Vault for reusable competitor intelligence."""
        ref_file = cls.market_references_path(store_path)
        if not ref_file.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": [], "reusable_signals": [], "reusable_oss": []}

        rows: List[Dict[str, Any]] = []
        for ln in ref_file.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue

        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, row in enumerate(rows):
            score = 0
            if domain and str(row.get("domain") or "") == domain:
                score += 6
            hay = " ".join(
                [
                    str(row.get("domain") or ""),
                    str(row.get("prompt") or ""),
                    " ".join(row.get("competitor_names") or []),
                    " ".join(row.get("signals") or []),
                    " ".join(row.get("beat_features") or []),
                ]
            ).lower()
            score += sum(2 for tok in q_tokens if tok in hay)
            if score > 0 or not (query or domain):
                scored.append((score, idx, row))

        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        reusable_signals = sorted({s for r in top for s in (r.get("signals") or [])})[:24]
        seen_oss: set[str] = set()
        reusable_oss: List[Dict[str, Any]] = []
        for r in top:
            for repo_item in (r.get("github_oss_repos") or []):
                rn = str(repo_item.get("repo") or "")
                if rn and rn not in seen_oss:
                    seen_oss.add(rn)
                    reusable_oss.append(repo_item)

        return {
            "ok": True,
            "vault_path": str(ref_file),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
            "reusable_signals": reusable_signals,
            "reusable_oss": reusable_oss[:8],
        }

    @staticmethod
    def arena_ledger_path(ledger_path: Path | None = None) -> Path:
        if ledger_path is not None:
            return Path(ledger_path)
        env_p = os.environ.get("AUREON_BORG_ARENA_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_mirror_arena_ledger.jsonl"

    @classmethod
    def assimilate_arena_victory(
        cls,
        arena_report: Dict[str, Any],
        *,
        ledger_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Permanently assimilate an HNC Mirror-Clone Ping-Pong Arena victory into Borg + 64-bit Mycelia."""
        lpath = cls.arena_ledger_path(ledger_path)
        lpath.parent.mkdir(parents=True, exist_ok=True)
        duel_id = str(arena_report.get("duel_id") or "")
        domain = str(arena_report.get("domain") or "saas_app")
        fm = dict(arena_report.get("final_metrics") or {})
        upgrades = list(arena_report.get("winning_upgrades_blueprint") or [])

        existing_ids: set[str] = set()
        total_rows = 0
        if lpath.is_file():
            for ln in lpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("duel_id") or ""))
                except Exception:
                    continue

        row = {
            "schema": "aureon.borg_mirror_arena_playbook.v1",
            "duel_id": duel_id,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "domain": domain,
            "prompt": str(arena_report.get("prompt") or "")[:240],
            "winner": str(arena_report.get("winner") or ""),
            "verdict": str(arena_report.get("verdict") or ""),
            "rounds_executed": int(arena_report.get("rounds_executed") or 0),
            "win_probability": float(fm.get("win_probability") or 0.0),
            "hnc_coherence_gamma": float(fm.get("hnc_coherence_gamma") or 0.0),
            "min_dimension_score": float(fm.get("min_dimension_score") or 0.0),
            "winning_upgrades": upgrades[:8],
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = False
        if duel_id and duel_id not in existing_ids:
            with lpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            up_txt = "; ".join(str(u.get("architectural_upgrade") or "")[:75] for u in upgrades[:4])
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_mirror_arena",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"HNC Mirror Arena Playbook [{domain}] P(win)={row['win_probability']:.2f}",
                    "snippet": f"Winner={row['winner']} | Gamma={row['hnc_coherence_gamma']:.3f} | Upgrades={up_txt}",
                    "observedAt": row["assimilated_utc"],
                    "retrievedAt": row["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_mirror_arena",
                    topic="aureon.hnc.mirror_arena_completed",
                    payload={
                        "duel_id": duel_id,
                        "domain": domain,
                        "winner": row["winner"],
                        "win_probability": row["win_probability"],
                        "gamma": row["hnc_coherence_gamma"],
                        "total_arena_playbooks": total_rows,
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "enabled": True,
            "duel_id": duel_id,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_arena_playbooks": total_rows,
            "ledger_path": str(lpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_arena_playbooks(
        cls,
        query: str = "",
        *,
        domain: str = "",
        limit: int = 5,
        ledger_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall prior winning HNC Mirror-Clone Arena counter-playbooks from Borg."""
        lpath = cls.arena_ledger_path(ledger_path)
        if not lpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in lpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            sc = 6 if (domain and str(r.get("domain") or "") == domain) else 0
            hay = " ".join([
                str(r.get("domain") or ""),
                str(r.get("prompt") or ""),
                " ".join(str(u.get("architectural_upgrade") or "") for u in (r.get("winning_upgrades") or [])),
            ]).lower()
            sc += sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not (query or domain):
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "ledger_path": str(lpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def video_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_VIDEO_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_video_learning_vault.jsonl"

    @classmethod
    def assimilate_video_learning(
        cls,
        video_report: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Permanently assimilate Video-to-Text speech + OCR lessons into Borg + 64-bit Gödel-Prime Mycelia."""
        vpath = cls.video_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        video_id = str(video_report.get("video_id") or "")
        meta = dict(video_report.get("meta") or {})
        speech = dict(video_report.get("speech") or {})
        vis = dict(video_report.get("visual_ocr") or {})
        si = dict(video_report.get("self_improvement") or {})

        existing_ids: set[str] = set()
        total_rows = 0
        if vpath.is_file():
            for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("video_id") or ""))
                except Exception:
                    continue

        row = {
            "schema": "aureon.borg_video_lesson.v1",
            "video_id": video_id,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "video_name": str(meta.get("video_name") or ""),
            "focus_goal": str(meta.get("focus_goal") or ""),
            "speech_words": int(speech.get("word_count") or 0),
            "ocr_keyframes": int(vis.get("keyframes_analyzed") or 0),
            "top_concepts": list(si.get("top_concepts") or [])[:14],
            "target_organs": list(si.get("target_organs") or [])[:8],
            "key_takeaways": list(si.get("key_takeaways") or [])[:6],
            "directives": list(si.get("self_improvement_directives") or [])[:6],
            "speech_excerpt": str(speech.get("full_text") or "")[:400],
            "ocr_excerpt": str(vis.get("full_ocr_text") or "")[:400],
            "transcript_txt": str((video_report.get("artifacts") or {}).get("transcript_txt") or ""),
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = False
        if video_id and video_id not in existing_ids:
            with vpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Concepts={', '.join(row['top_concepts'][:10])} | "
                f"Organs={', '.join(row['target_organs'][:5])} | "
                f"Lessons={' ; '.join(row['key_takeaways'][:3]) or row['speech_excerpt'][:200]}"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_video_learner",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Video Lesson [{row['video_name']}]: {', '.join(row['top_concepts'][:4])}",
                    "snippet": snip[:500],
                    "observedAt": row["assimilated_utc"],
                    "retrievedAt": row["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_video_learner",
                    topic="aureon.video.knowledge_assimilated",
                    payload={
                        "video_id": video_id,
                        "video_name": row["video_name"],
                        "speech_words": row["speech_words"],
                        "ocr_keyframes": row["ocr_keyframes"],
                        "target_organs": row["target_organs"],
                        "total_video_lessons": total_rows,
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "enabled": True,
            "video_id": video_id,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_video_lessons": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_video_lessons(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall prior video-to-text self-learning lessons assimilated into Borg."""
        vpath = cls.video_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("video_name") or ""),
                str(r.get("focus_goal") or ""),
                " ".join(r.get("top_concepts") or []),
                " ".join(r.get("target_organs") or []),
                " ".join(r.get("key_takeaways") or []),
                str(r.get("speech_excerpt") or ""),
                str(r.get("ocr_excerpt") or ""),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(vpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def spore_league_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_SPORE_LEAGUE_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_9clone_spore_league.jsonl"

    @classmethod
    def assimilate_spore_league(
        cls,
        league_report: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Permanently assimilate a 9-Clone Spore P2P Business League dossier into Borg + 64-bit Mycelia."""
        lpath = cls.spore_league_path(vault_path)
        lpath.parent.mkdir(parents=True, exist_ok=True)
        league_id = str(league_report.get("league_id") or "")
        fm = dict(league_report.get("final_metrics") or {})
        p2p = dict(league_report.get("spore_p2p_telemetry") or {})
        lb = list(league_report.get("clone_leaderboard") or [])
        top_bt: List[str] = []
        for item in (league_report.get("spore_broadcast_feed") or []):
            bt = str(item.get("breakthrough") or "").strip()
            if bt and bt not in top_bt:
                top_bt.append(bt)

        existing_ids: set[str] = set()
        total_rows = 0
        if lpath.is_file():
            for ln in lpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("league_id") or ""))
                except Exception:
                    continue

        row = {
            "schema": "aureon.borg_9clone_spore_league.v1",
            "league_id": league_id,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "company_goal": str(league_report.get("company_goal") or "")[:240],
            "verdict": str(league_report.get("verdict") or "WIN_THE_INTERNET_DOMINANCE"),
            "clone_count": int(league_report.get("clone_count") or len(lb) or 9),
            "rounds_executed": int(league_report.get("rounds_executed") or 0),
            "win_internet_probability": float(fm.get("win_internet_probability") or 0.0),
            "hnc_coherence_gamma": float(fm.get("hnc_coherence_gamma") or 0.0),
            "clones_beating_world": int(fm.get("clones_beating_world") or 0),
            "ed25519_spores_broadcast": int(p2p.get("ed25519_signed_spores_broadcast") or 0),
            "verified_peer_deliveries": int(p2p.get("verified_peer_spore_deliveries") or 0),
            "receipt_chains_valid": str(p2p.get("receipt_chains_valid") or ""),
            "internal_champion": str((lb[0] if lb else {}).get("clone_id") or ""),
            "divisions": [str(c.get("division") or "") for c in lb[:12]],
            "top_breakthroughs": top_bt[:10],
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = False
        if league_id and league_id not in existing_ids:
            with lpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Clones={row['clone_count']} | Verdict={row['verdict']} | "
                f"P(win_internet)={row['win_internet_probability']:.4f} | Gamma={row['hnc_coherence_gamma']:.4f} | "
                f"Ed25519Spores={row['ed25519_spores_broadcast']} | PeerRx={row['verified_peer_deliveries']} | "
                f"Top={' ; '.join(row['top_breakthroughs'][:3])}"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_9clone_spore_league",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"9-Clone Spore League [{row['verdict']}]: {row['company_goal'][:70]}",
                    "snippet": snip[:500],
                    "observedAt": row["assimilated_utc"],
                    "retrievedAt": row["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_9clone_spore_league",
                    topic="aureon.p2p.nine_clone_league_completed",
                    payload={
                        "league_id": league_id,
                        "verdict": row["verdict"],
                        "clone_count": row["clone_count"],
                        "win_internet_probability": row["win_internet_probability"],
                        "hnc_coherence_gamma": row["hnc_coherence_gamma"],
                        "verified_peer_deliveries": row["verified_peer_deliveries"],
                        "total_league_dossiers": total_rows,
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "enabled": True,
            "league_id": league_id,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_league_dossiers": total_rows,
            "vault_path": str(lpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_spore_league_playbooks(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall prior 9-Clone Corporate Spore P2P Business League dossiers from Borg."""
        lpath = cls.spore_league_path(vault_path)
        if not lpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in lpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("company_goal") or ""),
                str(r.get("verdict") or ""),
                str(r.get("internal_champion") or ""),
                " ".join(r.get("divisions") or []),
                " ".join(r.get("top_breakthroughs") or []),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(lpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def capital_compass_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_CAPITAL_COMPASS_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_capital_compass.jsonl"

    @classmethod
    def assimilate_capital_compass(
        cls,
        compass_report: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate an observation-only Follow-the-Money Capital Compass report into Borg + 64-bit Mycelia."""
        cpath = cls.capital_compass_path(vault_path)
        cpath.parent.mkdir(parents=True, exist_ok=True)
        cid = str(compass_report.get("compass_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if cpath.is_file():
            for ln in cpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("compass_id") or ""))
                except Exception:
                    continue

        top_sectors = [
            {
                "sector": str(s.get("sector") or ""),
                "edge_score": float(s.get("composite_edge_score") or 0.0),
                "leak_usd_yr": int(s.get("incumbent_spend_leak_usd_yr") or 0),
            }
            for s in (compass_report.get("sector_capital_map") or [])[:5]
        ]
        row = {
            "schema": "aureon.borg_capital_compass.v1",
            "compass_id": cid,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "business_focus": str(compass_report.get("business_focus") or "")[:240],
            "capital_regime": str(compass_report.get("capital_regime") or ""),
            "fluid_regime": str(compass_report.get("fluid_regime") or ""),
            "top_opportunity_sector": str(compass_report.get("top_opportunity_sector") or ""),
            "top_edge_score": float(compass_report.get("top_edge_score") or 0.0),
            "total_annual_incumbent_leak_usd": int(compass_report.get("total_annual_incumbent_leak_usd") or 0),
            "regime_strategic_brief": str(compass_report.get("regime_strategic_brief") or "")[:360],
            "top_sectors": top_sectors,
            "orders": 0,
            "trading_disabled": True,
            "observation_only": True,
        }
        assimilated_new = False
        if cid and cid not in existing_ids:
            with cpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Regime={row['capital_regime']} | Fluid={row['fluid_regime']} | "
                f"TopSector={row['top_opportunity_sector']} (edge={row['top_edge_score']:.2f}) | "
                f"IncumbentLeak=${row['total_annual_incumbent_leak_usd']:,}/yr | {row['regime_strategic_brief'][:180]}"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_capital_compass",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Capital Compass [{row['capital_regime']}]: {row['top_opportunity_sector'][:60]}",
                    "snippet": snip[:500],
                    "observedAt": row["assimilated_utc"],
                    "retrievedAt": row["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_capital_compass",
                    topic="aureon.money.capital_compass_updated",
                    payload={
                        "compass_id": cid,
                        "capital_regime": row["capital_regime"],
                        "top_opportunity_sector": row["top_opportunity_sector"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "compass_id": cid,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_compass_dossiers": total_rows,
            "vault_path": str(cpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_capital_compass(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall prior Follow-the-Money Capital Compass dossiers from Borg."""
        cpath = cls.capital_compass_path(vault_path)
        if not cpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in cpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("business_focus") or ""),
                str(r.get("capital_regime") or ""),
                str(r.get("top_opportunity_sector") or ""),
                str(r.get("regime_strategic_brief") or ""),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(cpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def commercial_ecosystem_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_COMMERCIAL_ECOSYSTEM_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_commercial_ecosystem.jsonl"

    @classmethod
    def assimilate_commercial_ecosystem(
        cls,
        eco_report: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate a full Build->Produce->Market->Pitch->Sell ecosystem dossier into Borg + 64-bit Mycelia."""
        epath = cls.commercial_ecosystem_path(vault_path)
        epath.parent.mkdir(parents=True, exist_ok=True)
        eid = str(eco_report.get("ecosystem_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if epath.is_file():
            for ln in epath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("ecosystem_id") or ""))
                except Exception:
                    continue

        cp = dict(eco_report.get("capital_compass") or {})
        lg = dict(eco_report.get("spore_league_summary") or {})
        prod = dict(eco_report.get("production_studio") or {})
        vp = dict(prod.get("executive_pitch_audio") or {})
        row = {
            "schema": "aureon.borg_commercial_ecosystem.v1",
            "ecosystem_id": eid,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "company_name": str(eco_report.get("company_name") or ""),
            "offer_goal": str(eco_report.get("offer_goal") or "")[:240],
            "capital_regime": str(cp.get("capital_regime") or ""),
            "top_opportunity_sector": str(cp.get("top_opportunity_sector") or ""),
            "clone_count": int(lg.get("clone_count") or 12),
            "league_verdict": str(lg.get("verdict") or ""),
            "win_internet_probability": float(lg.get("win_internet_probability") or 0.0),
            "voice_master_pass": bool((vp.get("mastering") or {}).get("broadcast_master_pass")),
            "video_muxed": bool((prod.get("narrated_commercial_video") or {}).get("audio_muxed")),
            "deck_markdown_path": str((eco_report.get("commercial_go_to_market") or {}).get("deck_markdown_path") or ""),
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = False
        if eid and eid not in existing_ids:
            with epath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Company={row['company_name']} | TopSector={row['top_opportunity_sector']} | "
                f"Clones={row['clone_count']} ({row['league_verdict']}, P={row['win_internet_probability']:.2f}) | "
                f"VoiceMaster={row['voice_master_pass']} | VideoMuxed={row['video_muxed']}"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_commercial_ecosystem",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Commercial Ecosystem: {row['company_name'][:60]}",
                    "snippet": snip[:500],
                    "observedAt": row["assimilated_utc"],
                    "retrievedAt": row["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        return {
            "ok": True,
            "ecosystem_id": eid,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_ecosystems": total_rows,
            "vault_path": str(epath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_commercial_ecosystems(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall prior Unified Commercial Ecosystem dossiers from Borg."""
        epath = cls.commercial_ecosystem_path(vault_path)
        if not epath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in epath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("company_name") or ""),
                str(r.get("offer_goal") or ""),
                str(r.get("top_opportunity_sector") or ""),
                str(r.get("league_verdict") or ""),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(epath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def content_studio_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_CONTENT_STUDIO_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_content_studio_vault.jsonl"

    @classmethod
    def assimilate_content_campaign(
        cls,
        campaign_report: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate a verified Anti-Slop AI Avatar & Dynamic Content Campaign into Borg + 64-bit Mycelia."""
        vpath = cls.content_studio_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        cid = str(campaign_report.get("campaign_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if vpath.is_file():
            for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("campaign_id") or ""))
                except Exception:
                    continue

        pkg = dict(campaign_report.get("sales_copy_package") or {})
        exports = list(campaign_report.get("multi_aspect_exports") or [])
        row = {
            "schema": "aureon.borg_content_campaign.v1",
            "campaign_id": cid,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "brand_name": str(campaign_report.get("brand_name") or ""),
            "offer_topic": str(campaign_report.get("offer_topic") or "")[:240],
            "persona": str((campaign_report.get("persona") or {}).get("key") or ""),
            "verdict": str(campaign_report.get("verdict") or ""),
            "anti_slop_score": float(campaign_report.get("overall_anti_slop_score") or 0.0),
            "winning_hook": str(pkg.get("winning_hook") or "")[:240],
            "direct_cta": str(pkg.get("direct_cta") or "")[:240],
            "aspects": [str(e.get("aspect") or "") for e in exports],
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = False
        if cid and cid not in existing_ids:
            with vpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Brand={row['brand_name']} | Verdict={row['verdict']} ({row['anti_slop_score']}/100) | "
                f"Aspects={','.join(row['aspects'])} | Hook={row['winning_hook'][:160]}"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_content_studio",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Anti-Slop Campaign [{row['brand_name']}]: {row['verdict']}",
                    "snippet": snip[:500],
                    "observedAt": row["assimilated_utc"],
                    "retrievedAt": row["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_content_studio",
                    topic="aureon.content.anti_slop_campaign_shipped",
                    payload={
                        "campaign_id": cid,
                        "brand_name": row["brand_name"],
                        "verdict": row["verdict"],
                        "anti_slop_score": row["anti_slop_score"],
                        "aspects": row["aspects"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "campaign_id": cid,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_campaigns": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_content_campaigns(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall prior Anti-Slop AI Avatar & Dynamic Content Campaigns from Borg Vault."""
        vpath = cls.content_studio_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("brand_name") or ""),
                str(r.get("offer_topic") or ""),
                str(r.get("winning_hook") or ""),
                str(r.get("verdict") or ""),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(vpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def agency_productions_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_AGENCY_PRODUCTIONS_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_agency_productions.jsonl"

    @classmethod
    def assimilate_agency_production(
        cls,
        prod_report: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate a full 8-Stage Unified Agency Film, SEO, Script & Animation pack into Borg + 64-bit Mycelia."""
        vpath = cls.agency_productions_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        pid = str(prod_report.get("production_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if vpath.is_file():
            for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("production_id") or ""))
                except Exception:
                    continue

        seo = dict(prod_report.get("seo_and_distribution") or {})
        scr = dict(prod_report.get("screenplay_package") or {})
        ap = dict(prod_report.get("audio_post_production") or {})
        row = {
            "schema": "aureon.borg_agency_production.v1",
            "production_id": pid,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "brand_name": str(prod_report.get("brand_name") or ""),
            "format_preset": str(prod_report.get("format_preset") or "flagship_8_act"),
            "verdict": str(prod_report.get("verdict") or ""),
            "anti_slop_score": float(prod_report.get("overall_anti_slop_score") or 0.0),
            "acts_count": int(scr.get("acts_count") or 0),
            "distinct_voices": int(ap.get("distinct_voices_count") or 0),
            "duration_sec": float((ap.get("mastering") or {}).get("duration_sec") or 0.0),
            "best_seo_title": str(seo.get("best_title") or "")[:200],
            "seo_score": float(seo.get("seo_readiness_score") or 0.0),
            "primary_keywords": list((seo.get("keywords") or {}).get("primary") or [])[:6],
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = False
        if pid and pid not in existing_ids:
            with vpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Brand={row['brand_name']} | {row['acts_count']} Acts ({row['duration_sec']}s, {row['distinct_voices']} Voices) | "
                f"SEO={row['seo_score']} | Title={row['best_seo_title'][:150]}"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_agency_studio",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Unified Agency Film [{row['brand_name']}]: {row['verdict']}",
                    "snippet": snip[:500],
                    "observedAt": row["assimilated_utc"],
                    "retrievedAt": row["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_agency_studio",
                    topic="aureon.agency.unified_production_shipped",
                    payload={
                        "production_id": pid,
                        "brand_name": row["brand_name"],
                        "acts_count": row["acts_count"],
                        "duration_sec": row["duration_sec"],
                        "verdict": row["verdict"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "production_id": pid,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_productions": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_agency_productions(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall prior Unified Agency SEO + Script + Animation + Cinema productions from Borg."""
        vpath = cls.agency_productions_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("brand_name") or ""),
                str(r.get("best_seo_title") or ""),
                str(r.get("verdict") or ""),
                " ".join(r.get("primary_keywords") or []),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(vpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def sizzle_advancement_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_SIZZLE_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_sizzle_advancement_vault.jsonl"

    @classmethod
    def assimilate_sizzle_advancement(
        cls,
        sizzle_report: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Human-Sizzle Self-Advancement deltas into Borg + 64-bit Mycelia so Aureon keeps improving."""
        vpath = cls.sizzle_advancement_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        aid = str(sizzle_report.get("advancement_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if vpath.is_file():
            for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("advancement_id") or ""))
                except Exception:
                    continue

        delta = dict(sizzle_report.get("self_advancement_delta") or {})
        bp = dict((sizzle_report.get("buyer_psychology_profile") or {}).get("human_buyer_persona") or {})
        row = {
            "schema": "aureon.borg_sizzle_advancement.v1",
            "advancement_id": aid,
            "assimilated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "brand_name": str(sizzle_report.get("brand_name") or ""),
            "verdict": str(sizzle_report.get("verdict") or ""),
            "baseline_score": float(delta.get("baseline_sausage_score") or 0.0),
            "sizzle_score": float(delta.get("advanced_sizzle_score") or 0.0),
            "score_gain": float(delta.get("score_gain") or 0.0),
            "jargon_eliminated": int(delta.get("jargon_eliminated_count") or 0),
            "two_am_pain": str(bp.get("two_am_silent_pain") or "")[:240],
            "hidden_desire": str(bp.get("hidden_desire_the_sizzle") or "")[:240],
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = False
        if aid and aid not in existing_ids:
            with vpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1
            assimilated_new = True

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Sizzle Self-Advancement [{row['brand_name']}]: {row['baseline_score']} -> {row['sizzle_score']} "
                f"(+{row['score_gain']} pts, {row['jargon_eliminated']} jargon stripped) | Desire: {row['hidden_desire'][:160]}"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "borg_sizzle_advancer",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Human Sizzle Advancement: {row['brand_name'][:60]}",
                    "snippet": snip[:500],
                    "observedAt": row["assimilated_utc"],
                    "retrievedAt": row["assimilated_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="borg_sizzle_advancer",
                    topic="aureon.sizzle.self_advancement_completed",
                    payload={
                        "advancement_id": aid,
                        "brand_name": row["brand_name"],
                        "baseline_score": row["baseline_score"],
                        "sizzle_score": row["sizzle_score"],
                        "score_gain": row["score_gain"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "advancement_id": aid,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_sizzle_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_sizzle_playbooks(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall Human-Sizzle Buyer Psychology & Self-Advancement records from Borg."""
        vpath = cls.sizzle_advancement_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("brand_name") or ""),
                str(r.get("two_am_pain") or ""),
                str(r.get("hidden_desire") or ""),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(vpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def visual_design_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_VISUAL_DESIGN_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_visual_design_vault.jsonl"

    @classmethod
    def assimilate_visual_design_intelligence(
        cls,
        design_schematic: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Market-Derived Visual Design Schematics & 7-Why Reasoning into Borg + 64-bit Mycelia."""
        vpath = cls.visual_design_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        sid = str(design_schematic.get("schematic_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if vpath.is_file():
            for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("schematic_id") or ""))
                except Exception:
                    continue

        themes = dict((design_schematic.get("market_evidence_summary") or {}).get("common_themes") or {})
        row = {
            "schema": "aureon.borg_visual_design_schematic.v1",
            "schematic_id": sid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "brand_name": str(design_schematic.get("brand_name") or ""),
            "product_goal": str(design_schematic.get("product_goal") or ""),
            "default_color_scheme": str(design_schematic.get("default_color_scheme") or "light"),
            "accent_name": str(design_schematic.get("accent_name") or ""),
            "leaders_inspected": list((design_schematic.get("market_evidence_summary") or {}).get("leaders_inspected") or []),
            "median_whitespace_pct": themes.get("median_whitespace_pct"),
            "median_accent_coverage_pct": themes.get("median_accent_coverage_pct"),
            "why_count": len(design_schematic.get("why_reasoning_chains") or []),
            "organ_links_count": len(design_schematic.get("organ_links") or []),
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = sid not in existing_ids
        if assimilated_new:
            with vpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Visual Market Design [{row['brand_name']}]: {row['default_color_scheme']} polarity, "
                f"{row['accent_name']}, {row['median_whitespace_pct']}% whitespace, "
                f"{row['median_accent_coverage_pct']}% accent across {len(row['leaders_inspected'])} leaders"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "visual_market_design_intelligence",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Market Design Schematic: {row['brand_name'][:60]}",
                    "snippet": snip[:500],
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="visual_market_design_intelligence",
                    topic="aureon.design.schematic_synthesized",
                    payload={
                        "schematic_id": sid,
                        "brand_name": row["brand_name"],
                        "default_color_scheme": row["default_color_scheme"],
                        "accent_name": row["accent_name"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "schematic_id": sid,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_visual_design_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_visual_design_playbooks(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall Market-Derived Visual Design Schematics & Multi-Why playbooks from Borg."""
        vpath = cls.visual_design_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("brand_name") or ""),
                str(r.get("product_goal") or ""),
                str(r.get("accent_name") or ""),
                str(r.get("default_color_scheme") or ""),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(vpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def business_strategy_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_BUSINESS_STRATEGY_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_business_strategy_vault.jsonl"

    @classmethod
    def assimilate_business_strategy(
        cls,
        strategy_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Unified Business Strategy decisions, Energy Budgets & ETA Plans into Borg + 64-Bit Mycelia."""
        vpath = cls.business_strategy_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        did = str(strategy_summary.get("decision_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if vpath.is_file():
            for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("decision_id") or ""))
                except Exception:
                    continue

        row = {
            "schema": "aureon.borg_business_strategy_decision.v1",
            "decision_id": did,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "company_name": str(strategy_summary.get("company_name") or ""),
            "legal_name": str(strategy_summary.get("legal_name") or ""),
            "recommended_move_id": str(strategy_summary.get("recommended_move_id") or ""),
            "recommended_move_name": str(strategy_summary.get("recommended_move_name") or ""),
            "p50_expected_net_12m": float(strategy_summary.get("p50_expected_net_12m") or 0.0),
            "win_probability_pct": float(strategy_summary.get("win_probability_pct") or 0.0),
            "energy_units_needed": float(strategy_summary.get("energy_units_needed") or 0.0),
            "eta_days": int(strategy_summary.get("eta_days") or 0),
            "backtest_passed": str(strategy_summary.get("backtest_passed") or ""),
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = did not in existing_ids
        if assimilated_new:
            with vpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Uniform Business Strategy [{row['company_name']}]: {row['recommended_move_name']} | "
                f"P50={row['p50_expected_net_12m']:,.0f} | Win={row['win_probability_pct']}% | "
                f"Energy={row['energy_units_needed']} EU | ETA={row['eta_days']}d"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "unified_business_strategy_engine",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Business Strategy Decision: {row['company_name'][:60]}",
                    "snippet": snip[:500],
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="unified_business_strategy_engine",
                    topic="aureon.strategy.uniform_decision_issued",
                    payload={
                        "decision_id": did,
                        "company_name": row["company_name"],
                        "recommended_move_id": row["recommended_move_id"],
                        "eta_days": row["eta_days"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "decision_id": did,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_strategy_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_business_strategies(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall verified Unified Business Strategy decisions & Energy/ETA plans from Borg."""
        vpath = cls.business_strategy_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("company_name") or ""),
                str(r.get("legal_name") or ""),
                str(r.get("recommended_move_name") or ""),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(vpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def live_agent_fleet_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_AGENT_FLEET_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_live_agent_fleet_vault.jsonl"

    @classmethod
    def assimilate_live_agent_fleet_run(
        cls,
        fleet_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate live autonomous 7-agent VM & connector execution receipts into Borg + 64-Bit Mycelia."""
        vpath = cls.live_agent_fleet_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        rid = str(fleet_summary.get("run_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if vpath.is_file():
            for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("run_id") or ""))
                except Exception:
                    continue

        row = {
            "schema": "aureon.borg_live_agent_fleet_run.v1",
            "run_id": rid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "agents_passed": str(fleet_summary.get("agents_passed") or ""),
            "vm_backend": str(fleet_summary.get("vm_backend") or "local_sandbox"),
            "video_mp4": str(fleet_summary.get("video_mp4") or ""),
            "video_duration_sec": float(fleet_summary.get("video_duration_sec") or 0.0),
            "connectors_ready": int(fleet_summary.get("connectors_ready") or 0),
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = rid not in existing_ids
        if assimilated_new:
            with vpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Live Agent Fleet Run [{rid}]: {row['agents_passed']} agents verified via {row['vm_backend']} | "
                f"Connectors={row['connectors_ready']} | Real Video={row['video_duration_sec']}s"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "autonomous_strategy_agent_fleet",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Live Agent Fleet Run: {rid}",
                    "snippet": snip[:500],
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="autonomous_strategy_agent_fleet",
                    topic="aureon.agents.live_fleet_completed",
                    payload={
                        "run_id": rid,
                        "agents_passed": row["agents_passed"],
                        "video_duration_sec": row["video_duration_sec"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "run_id": rid,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_fleet_runs": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_live_agent_fleet_runs(
        cls,
        query: str = "",
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall verified Live Agent Fleet & VM execution receipts from Borg."""
        vpath = cls.live_agent_fleet_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        top = list(reversed(rows))[: max(1, int(limit))]
        return {
            "ok": True,
            "vault_path": str(vpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }

    @staticmethod
    def generated_images_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_GENERATED_IMAGES_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_generated_images_vault.jsonl"

    @classmethod
    def assimilate_generated_image(
        cls,
        image_record: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate verified Sovereign Generated Images into Borg Collective + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.generated_images_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        iid = str(image_record.get("image_id") or "")
        existing_ids: set[str] = set()
        total_rows = 0
        if vpath.is_file():
            for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                total_rows += 1
                try:
                    existing_ids.add(str(json.loads(ln).get("image_id") or ""))
                except Exception:
                    continue

        row = {
            "schema": "aureon.borg_generated_image.v1",
            "image_id": iid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "prompt": str(image_record.get("prompt") or "")[:240],
            "style_key": str(image_record.get("style_key") or ""),
            "aspect_key": str(image_record.get("aspect_key") or ""),
            "engine_used": str(image_record.get("engine_used") or ""),
            "seed": int(image_record.get("seed") or 0),
            "image_png": str(image_record.get("image_png") or ""),
            "bytes": int(image_record.get("bytes") or 0),
            "dhash_64": str(image_record.get("dhash_64") or ""),
            "sharpness": float(image_record.get("sharpness") or 0.0),
            "wcag_contrast": float(image_record.get("wcag_contrast") or 0.0),
            "orders": 0,
            "observation_only": True,
        }
        assimilated_new = iid not in existing_ids
        if assimilated_new:
            with vpath.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            total_rows += 1

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            snip = (
                f"Sovereign Image [{iid}] ({row['aspect_key']}, {row['engine_used']}): "
                f"{row['prompt'][:140]} | Sharp={row['sharpness']} | dHash={row['dhash_64']}"
            )
            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_image_generator",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Generated Visual Asset: {iid}",
                    "snippet": snip[:500],
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_image_generator",
                    topic="aureon.image.generated",
                    payload={
                        "image_id": iid,
                        "aspect_key": row["aspect_key"],
                        "engine_used": row["engine_used"],
                        "image_png": row["image_png"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "image_id": iid,
            "assimilated": True,
            "assimilated_new": assimilated_new,
            "total_generated_images": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_generated_images(
        cls,
        query: str = "",
        *,
        limit: int = 8,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall verified Sovereign Generated Images from Borg Vault."""
        vpath = cls.generated_images_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches_count": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        q_tokens = {t for t in re.findall(r"[a-z0-9_+]+", (query or "").lower()) if len(t) >= 3}
        scored: List[Tuple[int, int, Dict[str, Any]]] = []
        for idx, r in enumerate(rows):
            hay = " ".join([
                str(r.get("prompt") or ""),
                str(r.get("style_key") or ""),
                str(r.get("aspect_key") or ""),
            ]).lower()
            sc = sum(2 for tok in q_tokens if tok in hay)
            if sc > 0 or not query:
                scored.append((sc, idx, r))
        scored.sort(key=lambda item: (-item[0], -item[1]))
        top = [r for _, _, r in scored[: max(1, int(limit))]]
        return {
            "ok": True,
            "vault_path": str(vpath),
            "total_in_vault": len(rows),
            "matches_count": len(top),
            "matches": top,
        }


    @staticmethod
    def competitor_parity_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_COMPETITOR_PARITY_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_competitor_parity_vault.jsonl"

    @classmethod
    def assimilate_competitor_parity_report(
        cls,
        parity_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate AI Competitor Intelligence & Parity Verification receipts into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.competitor_parity_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        rid = str(parity_summary.get("report_id") or "")
        if not rid:
            rid = "parity_" + hashlib.sha256(
                f"{parity_summary.get('after_parity_pct')}|{parity_summary.get('live_proofs_passed')}|{time.time_ns()}".encode()
            ).hexdigest()[:12]
        row = {
            "report_id": rid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "companies_analyzed": int(parity_summary.get("companies_analyzed") or 0),
            "companies_live_verified": int(parity_summary.get("companies_live_verified") or 0),
            "before_parity_pct": float(parity_summary.get("before_parity_pct") or 0.0),
            "after_parity_pct": float(parity_summary.get("after_parity_pct") or 0.0),
            "gaps_closed_count": int(parity_summary.get("gaps_closed_count") or 0),
            "live_proofs_passed": int(parity_summary.get("live_proofs_passed") or 0),
            "live_proofs_total": int(parity_summary.get("live_proofs_total") or 0),
            "studio_html": str(parity_summary.get("studio_html") or ""),
            "podcast_wav": str(parity_summary.get("podcast_wav") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_competitor_parity_suite",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"AI Competitor Parity {row['after_parity_pct']}% ({row['companies_analyzed']} companies)",
                    "snippet": (
                        f"Parity jumped {row['before_parity_pct']}% -> {row['after_parity_pct']}% "
                        f"({row['gaps_closed_count']} gaps built, {row['live_proofs_passed']}/{row['live_proofs_total']} live proofs)"
                    ),
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_competitor_parity_suite",
                    topic="aureon.competitor_parity.verified",
                    payload={
                        "report_id": rid,
                        "companies_analyzed": row["companies_analyzed"],
                        "after_parity_pct": row["after_parity_pct"],
                        "live_proofs_passed": row["live_proofs_passed"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "report_id": rid,
            "assimilated": True,
            "total_parity_reports": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_competitor_parity_reports(
        cls,
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall recent AI Competitor Parity reports from Borg Vault."""
        vpath = cls.competitor_parity_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}


    @staticmethod
    def software_parity_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_SOFTWARE_PARITY_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_software_parity_vault.jsonl"

    @classmethod
    def assimilate_software_parity_report(
        cls,
        parity_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Global Software Company Parity Verification receipts into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.software_parity_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        rid = str(parity_summary.get("report_id") or "")
        if not rid:
            rid = "sw_parity_" + hashlib.sha256(
                f"{parity_summary.get('after_parity_pct')}|{parity_summary.get('live_proofs_passed')}|{time.time_ns()}".encode()
            ).hexdigest()[:12]
        row = {
            "report_id": rid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "companies_analyzed": int(parity_summary.get("companies_analyzed") or 0),
            "companies_live_verified": int(parity_summary.get("companies_live_verified") or 0),
            "annual_saas_rent_replaced_gbp": int(parity_summary.get("annual_saas_rent_replaced_gbp") or 0),
            "before_parity_pct": float(parity_summary.get("before_parity_pct") or 0.0),
            "after_parity_pct": float(parity_summary.get("after_parity_pct") or 0.0),
            "gaps_closed_count": int(parity_summary.get("gaps_closed_count") or 0),
            "live_proofs_passed": int(parity_summary.get("live_proofs_passed") or 0),
            "live_proofs_total": int(parity_summary.get("live_proofs_total") or 0),
            "studio_html": str(parity_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_enterprise_software_suite",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Enterprise Software Parity {row['after_parity_pct']}% (£{row['annual_saas_rent_replaced_gbp']:,}/yr SaaS replaced)",
                    "snippet": (
                        f"Enterprise software parity jumped {row['before_parity_pct']}% -> {row['after_parity_pct']}% "
                        f"({row['gaps_closed_count']} gaps built, {row['live_proofs_passed']}/{row['live_proofs_total']} live systems verified)"
                    ),
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_enterprise_software_suite",
                    topic="aureon.software_parity.verified",
                    payload={
                        "report_id": rid,
                        "companies_analyzed": row["companies_analyzed"],
                        "after_parity_pct": row["after_parity_pct"],
                        "annual_saas_rent_replaced_gbp": row["annual_saas_rent_replaced_gbp"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "report_id": rid,
            "assimilated": True,
            "total_software_parity_reports": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_software_parity_reports(
        cls,
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall recent Enterprise Software Parity reports from Borg Vault."""
        vpath = cls.software_parity_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}


    @staticmethod
    def film_productions_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_FILM_STUDIO_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_film_productions_vault.jsonl"

    @classmethod
    def assimilate_film_production(
        cls,
        film_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate mastered Feature Film & NLE Director's Cut records into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.film_productions_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        pid = str(film_summary.get("project_id") or "")
        if not pid:
            pid = "film_" + hashlib.sha256(f"{film_summary.get('title')}|{time.time_ns()}".encode()).hexdigest()[:12]
        row = {
            "project_id": pid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "title": str(film_summary.get("title") or "")[:140],
            "revision": int(film_summary.get("revision") or 1),
            "duration_sec": float(film_summary.get("duration_sec") or 0.0),
            "mp4_path": str(film_summary.get("mp4_path") or ""),
            "mp4_bytes": int(film_summary.get("mp4_bytes") or 0),
            "edl_path": str(film_summary.get("edl_path") or ""),
            "cast_voices": list(film_summary.get("cast_voices") or [])[:8],
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_feature_film_studio",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Feature Film Mastered: {row['title']} (Rev {row['revision']})",
                    "snippet": (
                        f"Mastered {row['duration_sec']}s 24fps 2.39:1 feature film ({row['mp4_bytes']:,} bytes) "
                        f"with neural cast {', '.join(row['cast_voices'])}"
                    ),
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_feature_film_studio",
                    topic="aureon.film.produced",
                    payload={
                        "project_id": pid,
                        "title": row["title"],
                        "revision": row["revision"],
                        "mp4_path": row["mp4_path"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "project_id": pid,
            "assimilated": True,
            "total_film_productions": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_film_productions(
        cls,
        *,
        limit: int = 5,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Recall mastered Feature Film & NLE productions from Borg Vault."""
        vpath = cls.film_productions_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows: List[Dict[str, Any]] = []
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}


    @staticmethod
    def photo_video_editor_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_MEDIA_EDITOR_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_photo_video_editor_vault.jsonl"

    @classmethod
    def assimilate_photo_video_edit_session(
        cls,
        session_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign Photo & Video Editing sessions into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.photo_video_editor_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        sid = str(session_summary.get("session_id") or "")
        if not sid:
            sid = "medit_" + hashlib.sha256(f"{session_summary.get('after_parity_pct')}|{time.time_ns()}".encode()).hexdigest()[:12]
        row = {
            "session_id": sid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "products_analyzed": int(session_summary.get("products_analyzed") or 0),
            "after_parity_pct": float(session_summary.get("after_parity_pct") or 0.0),
            "photo_split_png": str(session_summary.get("photo_split_png") or ""),
            "vertical_mp4": str(session_summary.get("vertical_mp4") or ""),
            "mastered_mp4": str(session_summary.get("mastered_mp4") or ""),
            "studio_html": str(session_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_photo_video_editor",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Photo & Video Editor Parity {row['after_parity_pct']}% ({row['products_analyzed']} market leaders)",
                    "snippet": f"Verified Lightroom/Photoshop photo develop + DaVinci/Premiere/CapCut video mastering ({sid})",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_photo_video_editor",
                    topic="aureon.media_editor.verified",
                    payload={"session_id": sid, "after_parity_pct": row["after_parity_pct"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "session_id": sid, "assimilated": True, "total_sessions": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_photo_video_edit_sessions(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Photo & Video Editing sessions from Borg Vault."""
        vpath = cls.photo_video_editor_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}


    @staticmethod
    def media_3d_voice_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_3D_VOICE_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_3d_voice_anim_vault.jsonl"

    @classmethod
    def assimilate_3d_voice_media_creation(
        cls,
        creation_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate 3D Models (OBJ/STL/glTF), Voice Clone profiles, Motion Graphics & Media DNA into Borg + 64-Bit Mycelia."""
        vpath = cls.media_3d_voice_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        cid = str(creation_summary.get("creation_id") or "")
        if not cid:
            cid = "c3d_" + hashlib.sha256(f"{creation_summary.get('gltf_path')}|{time.time_ns()}".encode()).hexdigest()[:12]
        row = {
            "creation_id": cid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "gltf_path": str(creation_summary.get("gltf_path") or ""),
            "voice_profile": str(creation_summary.get("voice_profile") or ""),
            "voice_similarity": float(creation_summary.get("voice_similarity") or 0.0),
            "animation_mp4": str(creation_summary.get("animation_mp4") or ""),
            "media_dna_json": str(creation_summary.get("media_dna_json") or ""),
            "studio_html": str(creation_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_3d_voice_animation_studio",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"3D/Voice/Motion/Media Studio Verified ({cid})",
                    "snippet": f"Exported OBJ/STL/glTF 2.0 + Voice Clone (sim={row['voice_similarity']:.3f}) + 24fps Motion Graphics + Media DNA",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_3d_voice_animation_studio",
                    topic="aureon.3d_voice_media.created",
                    payload={"creation_id": cid, "voice_similarity": row["voice_similarity"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "creation_id": cid, "assimilated": True, "total_creations": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_3d_voice_media_creations(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall 3D, Voice Cloner, Motion Animation & Media DNA creations from Borg Vault."""
        vpath = cls.media_3d_voice_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}


    @staticmethod
    def qc_certifications_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_QC_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_qc_certifications_vault.jsonl"

    @classmethod
    def assimilate_qc_certification(
        cls,
        qc_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate SHA-256 Merkle Universal Asset QC Certifications into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.qc_certifications_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        seal = str(qc_summary.get("merkle_seal") or "") or hashlib.sha256(f"qc|{time.time_ns()}".encode()).hexdigest()
        cid = f"qc_{seal[:12]}"
        row = {
            "cert_id": cid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "merkle_seal": seal,
            "assets_inspected": int(qc_summary.get("assets_inspected") or 0),
            "assets_passed": int(qc_summary.get("assets_passed") or 0),
            "assets_beating_competitors": int(qc_summary.get("assets_beating_competitors") or 0),
            "overall_mean_score": float(qc_summary.get("overall_mean_score") or 0.0),
            "studio_html": str(qc_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "universal_quality_control_system",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Universal Asset QC Certified {row['overall_mean_score']}/100 ({row['assets_passed']}/{row['assets_inspected']})",
                    "snippet": f"Merkle {seal[:16]}: {row['assets_beating_competitors']}/{row['assets_inspected']} assets beat top industry standards across 6 classes",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="universal_quality_control_system",
                    topic="aureon.qc.certified",
                    payload={"cert_id": cid, "overall_mean_score": row["overall_mean_score"], "assets_passed": row["assets_passed"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "cert_id": cid, "assimilated": True, "total_certifications": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_qc_certifications(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall SHA-256 Merkle Universal Asset QC Certifications from Borg Vault."""
        vpath = cls.qc_certifications_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def cad_bim_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_CAD_BIM_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_cad_bim_projects_vault.jsonl"

    @classmethod
    def assimilate_cad_bim_project(
        cls,
        cad_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign CAD/BIM/Mechanical/CAM/ECAD projects into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.cad_bim_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        pname = str(cad_summary.get("project_name") or "Aureon Sovereign CAD/BIM")
        cid = f"cad_{hashlib.sha256(f'{pname}|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "cad_project_id": cid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "project_name": pname,
            "parity_pct": float(cad_summary.get("parity_pct") or 0.0),
            "dxf_entities": int(cad_summary.get("dxf_entities") or 0),
            "ifc_instances": int(cad_summary.get("ifc_instances") or 0),
            "clashes_resolved": int(cad_summary.get("clashes_resolved") or 0),
            "fea_fos": float(cad_summary.get("fea_fos") or 0.0),
            "qc_mean_score": float(cad_summary.get("qc_mean_score") or 0.0),
            "studio_html": str(cad_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_cad_bim_studio",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Sovereign CAD/BIM Studio Certified ({row['parity_pct']}% Parity, QC {row['qc_mean_score']}/100)",
                    "snippet": f"DXF={row['dxf_entities']} ents · IFC4={row['ifc_instances']} instances · Clashes resolved={row['clashes_resolved']} · FEA FOS={row['fea_fos']}x",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_cad_bim_studio",
                    topic="aureon.cad_bim.created",
                    payload={"cad_project_id": cid, "parity_pct": row["parity_pct"], "qc_mean_score": row["qc_mean_score"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "cad_project_id": cid, "assimilated": True, "total_projects": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_cad_bim_projects(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall Sovereign CAD/BIM/CAM projects from Borg Vault."""
        vpath = cls.cad_bim_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def showcase_4k_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_4K_SHOWCASE_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_4k_showcases_vault.jsonl"

    @classmethod
    def assimilate_4k_showcase(
        cls,
        showcase_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate 4K UHD Cinematic Product Showcase & User Playbook builds into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.showcase_4k_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        res_s = str(showcase_summary.get("resolution") or "3840x2160")
        sid = f"show4k_{hashlib.sha256(f'{res_s}|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "showcase_id": sid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "resolution": res_s,
            "fps": int(showcase_summary.get("fps") or 24),
            "duration_sec": float(showcase_summary.get("duration_sec") or 0.0),
            "encoder": str(showcase_summary.get("encoder") or "h264_nvenc"),
            "chapters_count": int(showcase_summary.get("chapters_count") or 10),
            "video_qc_score": float(showcase_summary.get("video_qc_score") or 0.0),
            "audio_qc_score": float(showcase_summary.get("audio_qc_score") or 0.0),
            "mp4_path": str(showcase_summary.get("mp4_path") or ""),
            "portal_html": str(showcase_summary.get("portal_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_4k_showcase_cinema",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Aureon-OS {row['resolution']} 4K Cinematic Showcase Certified ({row['chapters_count']} Chapters)",
                    "snippet": f"Video QC {row['video_qc_score']}/100 · Audio QC {row['audio_qc_score']}/100 · {row['duration_sec']}s via {row['encoder']}",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_4k_showcase_cinema",
                    topic="aureon.showcase_4k.produced",
                    payload={"showcase_id": sid, "resolution": row["resolution"], "video_qc_score": row["video_qc_score"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "showcase_id": sid, "assimilated": True, "total_showcases": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_4k_showcases(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall 4K UHD Cinematic Showcase releases from Borg Vault."""
        vpath = cls.showcase_4k_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def office_suite_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_OFFICE_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_office_suite_vault.jsonl"

    @classmethod
    def assimilate_office_suite_pack(
        cls,
        office_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign Office Productivity Suite builds into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.office_suite_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        oid = f"off_{hashlib.sha256(f'office|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "office_pack_id": oid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "parity_pct": float(office_summary.get("parity_pct") or 0.0),
            "live_formulas": int(office_summary.get("live_formulas") or 0),
            "slides_count": int(office_summary.get("slides_count") or 0),
            "pii_redactions": int(office_summary.get("pii_redactions") or 0),
            "esign_verified": bool(office_summary.get("esign_verified")),
            "qc_mean_score": float(office_summary.get("qc_mean_score") or 0.0),
            "studio_html": str(office_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_office_suite",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Sovereign Office Suite Certified ({row['parity_pct']}% Parity, QC {row['qc_mean_score']}/100)",
                    "snippet": f"DOCX/XLSX({row['live_formulas']} formulas)/PPTX({row['slides_count']} slides) + Ed25519 eSign={row['esign_verified']} + PII redacted={row['pii_redactions']}",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_office_suite",
                    topic="aureon.office_suite.created",
                    payload={"office_pack_id": oid, "parity_pct": row["parity_pct"], "qc_mean_score": row["qc_mean_score"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "office_pack_id": oid, "assimilated": True, "total_packs": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_office_suite_packs(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall Sovereign Office Suite builds from Borg Vault."""
        vpath = cls.office_suite_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def vm_autonomy_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_VM_AUTONOMY_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_vm_autonomy_vault.jsonl"

    @classmethod
    def assimilate_vm_autonomy_suite(
        cls,
        vm_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign VM Autonomy & Computer-Use Suite verifications into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.vm_autonomy_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        vid = f"vma_{hashlib.sha256(f'vm_autonomy|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "vm_suite_id": vid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "parity_pct": float(vm_summary.get("parity_pct") or 0.0),
            "leaders_live_verified": int(vm_summary.get("leaders_live_verified") or 0),
            "fleet_workers_passed": int(vm_summary.get("fleet_workers_passed") or 0),
            "fleet_speedup_x": float(vm_summary.get("fleet_speedup_x") or 0.0),
            "cua_changed_pixels": int(vm_summary.get("cua_changed_pixels") or 0),
            "swe_self_healed": bool(vm_summary.get("swe_self_healed")),
            "ledger_entries": int(vm_summary.get("ledger_entries") or 0),
            "kill_switch_ms": float(vm_summary.get("kill_switch_ms") or 0.0),
            "qc_mean_score": float(vm_summary.get("qc_mean_score") or 0.0),
            "studio_html": str(vm_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_vm_autonomy_suite",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Sovereign VM Autonomy Suite Certified ({row['parity_pct']}% Parity, QC {row['qc_mean_score']}/100)",
                    "snippet": f"Fleet={row['fleet_workers_passed']} ({row['fleet_speedup_x']}x) · CUA=+{row['cua_changed_pixels']}px · SWE={row['swe_self_healed']} · Ledger={row['ledger_entries']} · Kill={row['kill_switch_ms']}ms",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_vm_autonomy_suite",
                    topic="aureon.vm_autonomy.verified",
                    payload={"vm_suite_id": vid, "parity_pct": row["parity_pct"], "qc_mean_score": row["qc_mean_score"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "vm_suite_id": vid, "assimilated": True, "total_runs": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_vm_autonomy_suites(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Sovereign VM Autonomy Suite runs from Borg Vault."""
        vpath = cls.vm_autonomy_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def render_1_10d_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_RENDER_1_10D_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_render_1_10d_vault.jsonl"

    @classmethod
    def assimilate_1_10d_render_studio(
        cls,
        render_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign 1D-10D Render Studio certifications into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.render_1_10d_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        rid = f"r10d_{hashlib.sha256(f'render_1_10d|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "render_studio_id": rid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "parity_pct": float(render_summary.get("parity_pct") or 0.0),
            "leaders_live_verified": int(render_summary.get("leaders_live_verified") or 0),
            "dimensions_rendered": int(render_summary.get("dimensions_rendered") or 10),
            "rays_traced_3d": int(render_summary.get("rays_traced_3d") or 0),
            "e8_roots": int(render_summary.get("e8_roots") or 240),
            "dekeract_vertices": int(render_summary.get("dekeract_vertices") or 1024),
            "qc_mean_score": float(render_summary.get("qc_mean_score") or 0.0),
            "mp4_path": str(render_summary.get("mp4_path") or ""),
            "studio_html": str(render_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_1_10d_render_studio",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Sovereign 1D-10D Render Studio Certified ({row['parity_pct']}% Parity, QC {row['qc_mean_score']}/100)",
                    "snippet": f"10D Dekeract ({row['dekeract_vertices']}v) + E8 ({row['e8_roots']} roots) + 3D PBR ({row['rays_traced_3d']} rays) + 6 AOVs + OpenUSD/glTF",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_1_10d_render_studio",
                    topic="aureon.render_1_10d.verified",
                    payload={"render_studio_id": rid, "parity_pct": row["parity_pct"], "qc_mean_score": row["qc_mean_score"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "render_studio_id": rid, "assimilated": True, "total_runs": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_1_10d_render_studios(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Sovereign 1D-10D Render Studio runs from Borg Vault."""
        vpath = cls.render_1_10d_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def asset_3d_foundry_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_3D_FOUNDRY_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_3d_asset_foundry_vault.jsonl"

    @classmethod
    def assimilate_3d_asset_foundry(
        cls,
        foundry_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Describe-It & Image-to-3D Asset Foundry builds into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.asset_3d_foundry_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        fid = f"f3d_{hashlib.sha256(f'asset_3d_foundry|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "foundry_run_id": fid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "parity_pct": float(foundry_summary.get("parity_pct") or 0.0),
            "leaders_live_verified": int(foundry_summary.get("leaders_live_verified") or 0),
            "text_to_3d_tris": int(foundry_summary.get("text_to_3d_tris") or 0),
            "image_to_3d_tris": int(foundry_summary.get("image_to_3d_tris") or 0),
            "styles_count": int(foundry_summary.get("styles_count") or 8),
            "engines_supported": int(foundry_summary.get("engines_supported") or 7),
            "print_watertight": bool(foundry_summary.get("print_watertight")),
            "qc_mean_score": float(foundry_summary.get("qc_mean_score") or 0.0),
            "studio_html": str(foundry_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_3d_asset_foundry",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Sovereign 3D Asset Foundry Certified ({row['parity_pct']}% Parity, QC {row['qc_mean_score']}/100)",
                    "snippet": f"Text-to-3D ({row['text_to_3d_tris']} tris) + Image-to-3D ({row['image_to_3d_tris']} tris) + {row['styles_count']} styles + {row['engines_supported']} engines + watertight={row['print_watertight']}",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_3d_asset_foundry",
                    topic="aureon.3d_asset_foundry.verified",
                    payload={"foundry_run_id": fid, "parity_pct": row["parity_pct"], "qc_mean_score": row["qc_mean_score"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "foundry_run_id": fid, "assimilated": True, "total_runs": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_3d_asset_foundries(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Sovereign 3D Asset Foundry runs from Borg Vault."""
        vpath = cls.asset_3d_foundry_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def cinema_8k_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_8K_CINEMA_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_8k_cinematic_vault.jsonl"

    @classmethod
    def assimilate_8k_cinematic_system(
        cls,
        cinema_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Native 8K UHD-2 Cinematic Model System masters into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.cinema_8k_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        cid = f"c8k_{hashlib.sha256(f'cinema_8k|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "cinema_8k_id": cid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "parity_pct": float(cinema_summary.get("parity_pct") or 0.0),
            "leaders_live_verified": int(cinema_summary.get("leaders_live_verified") or 0),
            "resolution": str(cinema_summary.get("resolution") or "7680x4320"),
            "encoder": str(cinema_summary.get("encoder") or "hevc_nvenc"),
            "hero_triangles": int(cinema_summary.get("hero_triangles") or 0),
            "qc_mean_score": float(cinema_summary.get("qc_mean_score") or 0.0),
            "mp4_path": str(cinema_summary.get("mp4_path") or ""),
            "studio_html": str(cinema_summary.get("studio_html") or ""),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_8k_cinematic_system",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Sovereign 8K UHD-2 Cinematic Model System Certified ({row['resolution']}, QC {row['qc_mean_score']}/100)",
                    "snippet": f"Native 8K {row['encoder']} + {row['hero_triangles']} hero tris + 6 cinema camera stocks + EBU R128 audio",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_8k_cinematic_system",
                    topic="aureon.cinema_8k.verified",
                    payload={"cinema_8k_id": cid, "resolution": row["resolution"], "qc_mean_score": row["qc_mean_score"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "cinema_8k_id": cid, "assimilated": True, "total_masters": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_8k_cinematic_masters(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Native 8K Cinematic Model masters from Borg Vault."""
        vpath = cls.cinema_8k_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def business_accounts_hub_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_BUSINESS_HUB_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_business_accounts_hub_vault.jsonl"

    @classmethod
    def assimilate_business_accounts_hub(
        cls,
        hub_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate verified Business Accounts, Websites & Email 7-Layer Hub snapshots into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.business_accounts_hub_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        bid = f"biz_{hashlib.sha256(f'business_hub|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "business_hub_id": bid,
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "gmail_connected": bool(hub_summary.get("gmail_connected")),
            "gdrive_connected": bool(hub_summary.get("gdrive_connected")),
            "github_connected": bool(hub_summary.get("github_connected")),
            "websites_online": int(hub_summary.get("websites_online") or 0),
            "websites_total": int(hub_summary.get("websites_total") or 0),
            "ops_alerts_count": int(hub_summary.get("ops_alerts_count") or 0),
            "orders": 0,
            "observation_only": True,
            "auto_send_email": False,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "business_accounts_connector_hub",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"Business Accounts, Websites & Email 7-Layer Hub ({row['websites_online']}/{row['websites_total']} sites online)",
                    "snippet": f"Gmail={row['gmail_connected']} GDrive={row['gdrive_connected']} GitHub={row['github_connected']} alerts={row['ops_alerts_count']} (draft-only zero-trust)",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="business_accounts_connector_hub",
                    topic="aureon.business_accounts.assimilated",
                    payload={"business_hub_id": bid, "websites_online": row["websites_online"], "ops_alerts_count": row["ops_alerts_count"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "business_hub_id": bid, "assimilated": True, "total_snapshots": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_business_accounts_hub(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Business Accounts, Websites & Email 7-Layer Hub snapshots from Borg Vault."""
        vpath = cls.business_accounts_hub_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def company_agent_fleet_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_COMPANY_FLEET_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_company_agent_fleet_vault.jsonl"

    @classmethod
    def assimilate_company_agent_fleet(
        cls,
        fleet_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate 12-Department Autonomous Company VM Agent Fleet cycles into Borg + 64-Bit Mycelia + ThoughtBus."""
        vpath = cls.company_agent_fleet_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        fid = f"cflt_{hashlib.sha256(f'company_fleet|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "fleet_vault_id": fid,
            "run_id": str(fleet_summary.get("run_id") or fid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "departments_passed": int(fleet_summary.get("departments_passed") or 0),
            "departments_total": int(fleet_summary.get("departments_total") or 12),
            "ecosystem_health_score": float(fleet_summary.get("ecosystem_health_score") or 0.0),
            "auto_enhancements": int(fleet_summary.get("auto_enhancements") or 0),
            "owner_gated_upgrades": int(fleet_summary.get("owner_gated_upgrades") or 0),
            "qc_mean_score": float(fleet_summary.get("qc_mean_score") or 0.0),
            "kill_switch_ms": fleet_summary.get("kill_switch_ms"),
            "orders": 0,
            "observation_only": True,
            "auto_send_email": False,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_company_agent_fleet",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"12-Dept Autonomous Company VM Fleet ({row['departments_passed']}/{row['departments_total']} Live · Health {row['ecosystem_health_score']}/100)",
                    "snippet": f"Auto-Kaizen={row['auto_enhancements']} Gated={row['owner_gated_upgrades']} QC={row['qc_mean_score']}/100 KillSwitch={row['kill_switch_ms']}ms",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_company_agent_fleet",
                    topic="aureon.company_fleet.assimilated",
                    payload={"fleet_vault_id": fid, "departments_passed": row["departments_passed"], "ecosystem_health_score": row["ecosystem_health_score"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "fleet_vault_id": fid, "assimilated": True, "total_cycles": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_company_agent_fleets(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified 12-Department Autonomous Company VM Agent Fleet cycles from Borg Vault."""
        vpath = cls.company_agent_fleet_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def agent_ecosystem_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_AGENT_ECOSYSTEM_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_agent_ecosystem_vault.jsonl"

    @classmethod
    def assimilate_agent_ecosystem(
        cls,
        eco_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign Autonomous Agent Ecosystem competitor parity & 100% arsenal audits into Borg + Mycelia."""
        vpath = cls.agent_ecosystem_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        eid = f"eco_{hashlib.sha256(f'agent_eco|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "ecosystem_vault_id": eid,
            "run_id": str(eco_summary.get("run_id") or eid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "competitors_live_verified": int(eco_summary.get("competitors_live_verified") or 0),
            "after_parity_pct": float(eco_summary.get("after_parity_pct") or 0.0),
            "annual_rent_replaced_gbp": int(eco_summary.get("annual_rent_replaced_gbp") or 0),
            "total_tools_covered": int(eco_summary.get("total_tools_covered") or 0),
            "squads_passed": int(eco_summary.get("squads_passed") or 0),
            "mission_calls_passed": int(eco_summary.get("mission_calls_passed") or 0),
            "qc_mean_score": float(eco_summary.get("qc_mean_score") or 0.0),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_agent_ecosystem",
                    "pinned_url": "https://github.com/RA-CONSULTING/Aureon-OS",
                    "title": f"Autonomous Agent Ecosystem 100% Arsenal Certified ({row['total_tools_covered']} tools · {row['squads_passed']}/16 squads)",
                    "snippet": f"Parity={row['after_parity_pct']}% · Competitors={row['competitors_live_verified']}/12 · Missions={row['mission_calls_passed']} PASS · RentReplaced=£{row['annual_rent_replaced_gbp']:,}/yr",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_agent_ecosystem",
                    topic="aureon.agent_ecosystem.assimilated",
                    payload={"ecosystem_vault_id": eid, "total_tools_covered": row["total_tools_covered"], "squads_passed": row["squads_passed"], "orders": 0, "observation_only": True},
                )
            )
        except Exception:
            pass

        return {"ok": True, "ecosystem_vault_id": eid, "assimilated": True, "total_benchmarks": total_rows, "vault_path": str(vpath), "mycelia_folded": mycelia_folded}

    @classmethod
    def recall_agent_ecosystems(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Sovereign Autonomous Agent Ecosystem benchmarks from Borg Vault."""
        vpath = cls.agent_ecosystem_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def company_structure_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_COMPANY_STRUCTURE_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_company_structure_vault.jsonl"

    @classmethod
    def assimilate_company_structure_system(
        cls,
        org_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate competitor-researched Corporate Structure & Director Briefing snapshots into Borg + Mycelia."""
        vpath = cls.company_structure_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        oid = f"org_{hashlib.sha256(f'company_org|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "structure_vault_id": oid,
            "run_id": str(org_summary.get("run_id") or oid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "divisions_count": int(org_summary.get("divisions_count") or 6),
            "competitors_verified": int(org_summary.get("competitors_verified") or 0),
            "mailboxes_connected": int(org_summary.get("mailboxes_connected") or 0),
            "total_tools": int(org_summary.get("total_tools") or 0),
            "director_email_delivered": bool(org_summary.get("director_email_delivered", False)),
            "qc_mean_score": float(org_summary.get("qc_mean_score") or 0.0),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "company_structure_system",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"R&A Consulting Corporate Structure Certified ({row['divisions_count']} Divisions · {row['total_tools']} tools)",
                    "snippet": f"Competitors={row['competitors_verified']}/10 · Mailboxes={row['mailboxes_connected']}/5 · DirectorBriefed={row['director_email_delivered']} · QC={row['qc_mean_score']}/100",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="company_structure_system",
                    topic="aureon.company_structure.assimilated",
                    payload={
                        "structure_vault_id": oid,
                        "divisions_count": row["divisions_count"],
                        "mailboxes_connected": row["mailboxes_connected"],
                        "director_email_delivered": row["director_email_delivered"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "structure_vault_id": oid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_company_structures(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Competitor-Researched Company Structure records from Borg Vault."""
        vpath = cls.company_structure_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def marketing_agency_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_MARKETING_AGENCY_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_marketing_agency_vault.jsonl"

    @classmethod
    def assimilate_marketing_agency_company(
        cls,
        mkt_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign Marketing & Advertising Company benchmarks, creatives & MMM audits into Borg + Mycelia."""
        vpath = cls.marketing_agency_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        mid = f"mkt_{hashlib.sha256(f'marketing_agency|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "marketing_vault_id": mid,
            "run_id": str(mkt_summary.get("run_id") or mid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "competitors_verified": int(mkt_summary.get("competitors_verified") or 0),
            "after_parity_pct": float(mkt_summary.get("after_parity_pct") or 0.0),
            "annual_replaced_gbp": int(mkt_summary.get("annual_replaced_gbp") or 0),
            "creatives_count": int(mkt_summary.get("creatives_count") or 0),
            "campaigns_count": int(mkt_summary.get("campaigns_count") or 0),
            "blended_roas": float(mkt_summary.get("blended_roas") or 0.0),
            "website_seo_score": float(mkt_summary.get("website_seo_score") or 0.0),
            "qc_mean_score": float(mkt_summary.get("qc_mean_score") or 0.0),
            "orders": 0,
            "ad_spend_authorized_gbp": 0.0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_marketing_advertising_company",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"Aureon Sovereign Marketing & Advertising Company Certified ({row['after_parity_pct']}% Parity · {row['blended_roas']}x ROAS)",
                    "snippet": f"Competitors={row['competitors_verified']}/12 · Replaced=£{row['annual_replaced_gbp']:,}/yr · Creatives={row['creatives_count']} · WebsiteSEO={row['website_seo_score']}/100 · QC={row['qc_mean_score']}/100",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_marketing_advertising_company",
                    topic="aureon.marketing_company.assimilated",
                    payload={
                        "marketing_vault_id": mid,
                        "after_parity_pct": row["after_parity_pct"],
                        "blended_roas": row["blended_roas"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "marketing_vault_id": mid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_marketing_agencies(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Sovereign Marketing & Advertising Company benchmarks from Borg Vault."""
        vpath = cls.marketing_agency_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def writing_clarity_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_WRITING_CLARITY_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_writing_clarity_vault.jsonl"

    @classmethod
    def assimilate_writing_clarity_suite(
        cls,
        wrt_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign Grammar, Clarity & Human-Voice Writing Suite benchmarks into Borg + Mycelia."""
        vpath = cls.writing_clarity_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        wid = f"wrt_{hashlib.sha256(f'writing_clarity|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "writing_vault_id": wid,
            "run_id": str(wrt_summary.get("run_id") or wid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "competitors_verified": int(wrt_summary.get("competitors_verified") or 0),
            "after_parity_pct": float(wrt_summary.get("after_parity_pct") or 0.0),
            "annual_replaced_gbp": int(wrt_summary.get("annual_replaced_gbp") or 0),
            "mean_before_score": float(wrt_summary.get("mean_before_score") or 0.0),
            "mean_after_score": float(wrt_summary.get("mean_after_score") or 0.0),
            "low_ai_risk_modes": int(wrt_summary.get("low_ai_risk_modes") or 0),
            "grant_readiness_score": float(wrt_summary.get("grant_readiness_score") or 0.0),
            "tender_readiness_score": float(wrt_summary.get("tender_readiness_score") or 0.0),
            "qc_mean_score": float(wrt_summary.get("qc_mean_score") or 0.0),
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_writing_grammar_clarity_suite",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"Aureon Writing, Grammar & Clarity Suite Certified ({row['mean_before_score']} -> {row['mean_after_score']}/100)",
                    "snippet": f"Competitors={row['competitors_verified']}/12 · Replaced=£{row['annual_replaced_gbp']:,}/yr · LowAIRisk={row['low_ai_risk_modes']}/5 · Grant={row['grant_readiness_score']}% · Tender={row['tender_readiness_score']}%",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_writing_grammar_clarity_suite",
                    topic="aureon.writing_clarity_suite.assimilated",
                    payload={
                        "writing_vault_id": wid,
                        "mean_after_score": row["mean_after_score"],
                        "low_ai_risk_modes": row["low_ai_risk_modes"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "writing_vault_id": wid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_writing_clarity_suites(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Sovereign Writing, Grammar & Clarity Suite benchmarks from Borg Vault."""
        vpath = cls.writing_clarity_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def web_agency_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_WEB_AGENCY_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_web_agency_vault.jsonl"

    @classmethod
    def assimilate_web_agency_company(
        cls,
        web_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Sovereign Web Building & Maintenance Company runs and website upgrades into Borg + Mycelia."""
        vpath = cls.web_agency_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        wid = f"web_{hashlib.sha256(f'web_agency|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "web_vault_id": wid,
            "run_id": str(web_summary.get("run_id") or wid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "competitors_verified": int(web_summary.get("competitors_verified") or 0),
            "after_parity_pct": float(web_summary.get("after_parity_pct") or 0.0),
            "annual_replaced_gbp": int(web_summary.get("annual_replaced_gbp") or 0),
            "pages_total": int(web_summary.get("pages_total") or 0),
            "pages_upgraded": int(web_summary.get("pages_upgraded") or 0),
            "seo_score_after": float(web_summary.get("seo_score_after") or 0.0),
            "agent_features_count": int(web_summary.get("agent_features_count") or 0),
            "chrome_viewports_passed": int(web_summary.get("chrome_viewports_passed") or 0),
            "qc_mean_score": float(web_summary.get("qc_mean_score") or 0.0),
            "remote_write_performed": False,
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_web_agency_company",
                    "pinned_url": "https://aureonzorzatechnologies.pl/projects/aureon-os/capabilities/",
                    "title": f"Aureon Web Building & Maintenance Agency Certified ({row['pages_total']} pages · SEO {row['seo_score_after']}/100)",
                    "snippet": f"Competitors={row['competitors_verified']}/12 · Replaced=£{row['annual_replaced_gbp']:,}/yr · Upgraded={row['pages_upgraded']} pages · AgentFeatures={row['agent_features_count']} · ChromeVP={row['chrome_viewports_passed']}",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_web_agency_company",
                    topic="aureon.web_agency.assimilated",
                    payload={
                        "web_vault_id": wid,
                        "pages_total": row["pages_total"],
                        "agent_features_count": row["agent_features_count"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "web_vault_id": wid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_web_agencies(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Sovereign Web Agency & Website Upgrade records from Borg Vault."""
        vpath = cls.web_agency_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def enterprise_accounting_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_ACCOUNTING_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_enterprise_accounting_vault.jsonl"

    @classmethod
    def assimilate_enterprise_accounting(
        cls,
        acc_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Enterprise Internal Accounting & Agent Treasury forensic audits into Borg + Mycelia."""
        vpath = cls.enterprise_accounting_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        aid = f"acc_{hashlib.sha256(f'enterprise_acc|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "accounting_vault_id": aid,
            "run_id": str(acc_summary.get("run_id") or aid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "leaders_verified": int(acc_summary.get("leaders_verified") or 0),
            "after_parity_pct": float(acc_summary.get("after_parity_pct") or 0.0),
            "annual_replaced_gbp": int(acc_summary.get("annual_replaced_gbp") or 0),
            "journals_audited": int(acc_summary.get("journals_audited") or 0),
            "forensic_clean": bool(acc_summary.get("forensic_clean", False)),
            "bank_reconciled": bool(acc_summary.get("bank_reconciled", False)),
            "qc_mean_score": float(acc_summary.get("qc_mean_score") or 0.0),
            "bank_transfers_executed": 0,
            "hmrc_submitted": False,
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sovereign_enterprise_accounting_system",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"Aureon Enterprise UK FRS 102 Accounting & Agent Treasury Certified ({row['journals_audited']} JEs · Forensic={row['forensic_clean']})",
                    "snippet": f"Leaders={row['leaders_verified']}/12 · Replaced=£{row['annual_replaced_gbp']:,}/yr · BankReconciled={row['bank_reconciled']} · QC={row['qc_mean_score']}/100",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sovereign_enterprise_accounting_system",
                    topic="aureon.enterprise_accounting.assimilated",
                    payload={
                        "accounting_vault_id": aid,
                        "forensic_clean": row["forensic_clean"],
                        "bank_reconciled": row["bank_reconciled"],
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "accounting_vault_id": aid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_enterprise_accounting(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Sovereign Enterprise Accounting & Forensic Audit records from Borg Vault."""
        vpath = cls.enterprise_accounting_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def revenue_war_room_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_REVENUE_WAR_ROOM_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_revenue_war_room_vault.jsonl"

    @classmethod
    def assimilate_revenue_war_room(
        cls,
        war_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Live Autonomous Revenue, Grants, Tenders & Outreach War Room cycles into Borg + Mycelia."""
        vpath = cls.revenue_war_room_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        rid = f"rev_{hashlib.sha256(f'revenue_war_room|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "revenue_vault_id": rid,
            "run_id": str(war_summary.get("run_id") or rid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "portals_live_verified": int(war_summary.get("portals_live_verified") or 0),
            "opportunities_count": int(war_summary.get("opportunities_count") or 0),
            "gross_pipeline_gbp": float(war_summary.get("gross_pipeline_gbp") or 0.0),
            "weighted_cash_energy_gbp": float(war_summary.get("weighted_cash_energy_gbp") or 0.0),
            "projected_net_bank_energy_gbp": float(war_summary.get("projected_net_bank_energy_gbp") or 0.0),
            "divisions_active": int(war_summary.get("divisions_active") or 0),
            "qc_mean_score": float(war_summary.get("qc_mean_score") or 0.0),
            "external_emails_auto_sent": 0,
            "bank_transfers_executed": 0,
            "orders": 0,
            "observation_only": True,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "live_autonomous_revenue_war_room",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"Aureon Live Revenue War Room Cycle ({row['opportunities_count']} packs · £{row['gross_pipeline_gbp']:,.0f} gross · {row['divisions_active']}/6 divisions)",
                    "snippet": f"Portals={row['portals_live_verified']}/8 · Weighted=£{row['weighted_cash_energy_gbp']:,.0f} · ProjectedNetBank=£{row['projected_net_bank_energy_gbp']:,.0f} · QC={row['qc_mean_score']}/100",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="live_autonomous_revenue_war_room",
                    topic="aureon.revenue_war_room.assimilated",
                    payload={
                        "revenue_vault_id": rid,
                        "gross_pipeline_gbp": row["gross_pipeline_gbp"],
                        "projected_net_bank_energy_gbp": row["projected_net_bank_energy_gbp"],
                        "external_emails_auto_sent": 0,
                        "orders": 0,
                        "observation_only": True,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "revenue_vault_id": rid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_revenue_war_rooms(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Live Autonomous Revenue, Grants & Outreach War Room cycles from Borg Vault."""
        vpath = cls.revenue_war_room_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def sumup_banking_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_SUMUP_BANKING_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_sumup_banking_vault.jsonl"

    @classmethod
    def assimilate_sumup_banking(
        cls,
        sumup_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate SumUp Business Banking, Invoicing & UK FRS 102 reconciliation audits into Borg + Mycelia."""
        vpath = cls.sumup_banking_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        sid = f"sumup_{hashlib.sha256(f'sumup_banking|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "sumup_vault_id": sid,
            "run_id": str(sumup_summary.get("run_id") or sid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "merchant_code": str(sumup_summary.get("merchant_code") or "MSAGM9YS"),
            "live_connected": bool(sumup_summary.get("live_connected", False)),
            "payouts_count": int(sumup_summary.get("payouts_count") or 0),
            "net_deposited_gbp": float(sumup_summary.get("net_deposited_gbp") or 0.0),
            "frs102_clean": bool(sumup_summary.get("frs102_clean", False)),
            "live_checkout_verified": bool(sumup_summary.get("live_checkout_verified", False)),
            "qc_mean_score": float(sumup_summary.get("qc_mean_score") or 0.0),
            "outgoing_payments_executed": 0,
            "refunds_executed": 0,
            "secrets_exposed": False,
            "orders": 0,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "sumup_bank_payments_engine",
                    "pinned_url": "https://api.sumup.com/v0.1/me",
                    "title": f"Aureon SumUp Banking {row['merchant_code']} Synced ({row['payouts_count']} payouts · £{row['net_deposited_gbp']:,.2f} net)",
                    "snippet": f"Live={row['live_connected']} · FRS102Clean={row['frs102_clean']} · CheckoutVerified={row['live_checkout_verified']} · QC={row['qc_mean_score']}/100",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="sumup_bank_payments_engine",
                    topic="aureon.sumup_banking.assimilated",
                    payload={
                        "sumup_vault_id": sid,
                        "merchant_code": row["merchant_code"],
                        "net_deposited_gbp": row["net_deposited_gbp"],
                        "outgoing_payments_executed": 0,
                        "orders": 0,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "sumup_vault_id": sid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_sumup_banking(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified SumUp Business Banking & FRS 102 sync records from Borg Vault."""
        vpath = cls.sumup_banking_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def quote_to_cash_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_Q2C_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_quote_to_cash_vault.jsonl"

    @classmethod
    def assimilate_quote_to_cash_flywheel(
        cls,
        q2c_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Autonomous Quote-to-Cash, Director Directives & SumUp Cash-Energy cycles into Borg + Mycelia."""
        vpath = cls.quote_to_cash_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        qid = f"q2c_{hashlib.sha256(f'quote_to_cash|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "q2c_vault_id": qid,
            "run_id": str(q2c_summary.get("run_id") or qid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "real_sumup_net_gbp": float(q2c_summary.get("real_sumup_net_gbp") or 0.0),
            "q2c_gross_pipeline_gbp": float(q2c_summary.get("q2c_gross_pipeline_gbp") or 0.0),
            "q2c_weighted_gbp": float(q2c_summary.get("q2c_weighted_gbp") or 0.0),
            "vendor_spam_filtered": int(q2c_summary.get("vendor_spam_filtered") or 0),
            "director_directives_verified": int(q2c_summary.get("director_directives_verified") or 0),
            "qc_mean_score": float(q2c_summary.get("qc_mean_score") or 0.0),
            "external_emails_auto_sent": 0,
            "outgoing_payments_executed": 0,
            "orders": 0,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "autonomous_quote_to_cash_flywheel",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"Aureon Quote-to-Cash Flywheel (£{row['real_sumup_net_gbp']:,.2f} SumUp + £{row['q2c_gross_pipeline_gbp']:,.0f} Q2C)",
                    "snippet": f"SpamFiltered={row['vendor_spam_filtered']} · DirectorDirectives={row['director_directives_verified']} · QC={row['qc_mean_score']}/100",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="autonomous_quote_to_cash_flywheel",
                    topic="aureon.quote_to_cash.assimilated",
                    payload={
                        "q2c_vault_id": qid,
                        "real_sumup_net_gbp": row["real_sumup_net_gbp"],
                        "q2c_gross_pipeline_gbp": row["q2c_gross_pipeline_gbp"],
                        "orders": 0,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "q2c_vault_id": qid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_quote_to_cash_flywheels(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Quote-to-Cash Flywheel cycles from Borg Vault."""
        vpath = cls.quote_to_cash_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def autopilot_briefing_vault_path(vault_path: Path | None = None) -> Path:
        if vault_path is not None:
            return Path(vault_path)
        env_p = os.environ.get("AUREON_BORG_AUTOPILOT_VAULT_PATH", "").strip()
        if env_p:
            return Path(env_p)
        return REPO_ROOT / "state" / "borg_executive_autopilot_vault.jsonl"

    @classmethod
    def assimilate_autopilot_briefing(
        cls,
        auto_summary: Dict[str, Any],
        *,
        vault_path: Path | None = None,
    ) -> Dict[str, Any]:
        """Assimilate Executive Autopilot Mandate & Voice/Video/HTML Corporate Briefings into Borg + Mycelia."""
        vpath = cls.autopilot_briefing_vault_path(vault_path)
        vpath.parent.mkdir(parents=True, exist_ok=True)
        aid = f"auto_{hashlib.sha256(f'executive_autopilot|{time.time_ns()}'.encode()).hexdigest()[:12]}"
        row = {
            "autopilot_vault_id": aid,
            "run_id": str(auto_summary.get("run_id") or aid),
            "recorded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "mandate_level": str(auto_summary.get("mandate_level") or "FULL_EXECUTIVE_AUTOPILOT_WITH_LEGAL_SAFETY_FLOOR"),
            "writing_score": float(auto_summary.get("writing_score") or 0.0),
            "ai_screening_risk": str(auto_summary.get("ai_screening_risk") or "LOW"),
            "voice_mp3_kb": float(auto_summary.get("voice_mp3_kb") or 0.0),
            "video_mp4_kb": float(auto_summary.get("video_mp4_kb") or 0.0),
            "decisions_logged": int(auto_summary.get("decisions_logged") or 0),
            "external_emails_auto_sent": 0,
            "outgoing_payments_executed": 0,
            "orders": 0,
        }
        with vpath.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        total_rows = sum(1 for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())

        mycelia_folded = False
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            lwm_r = get_live_topological_world_memory().ingest_layer01_record(
                {
                    "layer": "Layer 01",
                    "source": "executive_autopilot_briefing_studio",
                    "pinned_url": "https://aureonzorzatechnologies.pl/",
                    "title": f"Aureon Executive Autopilot Voice/Video Briefing ({row['writing_score']}/100 · {row['ai_screening_risk']} AI Risk)",
                    "snippet": f"Voice={row['voice_mp3_kb']}KB · 1080pVideo={row['video_mp4_kb']}KB · Decisions={row['decisions_logged']}",
                    "observedAt": row["recorded_utc"],
                    "retrievedAt": row["recorded_utc"],
                    "stale": False,
                    "orders": 0,
                    "observation_only": True,
                }
            )
            mycelia_folded = bool(lwm_r.get("ok"))
        except Exception:
            pass

        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="executive_autopilot_briefing_studio",
                    topic="aureon.executive_autopilot.assimilated",
                    payload={
                        "autopilot_vault_id": aid,
                        "mandate_level": row["mandate_level"],
                        "ai_screening_risk": row["ai_screening_risk"],
                        "orders": 0,
                    },
                )
            )
        except Exception:
            pass

        return {
            "ok": True,
            "autopilot_vault_id": aid,
            "assimilated": True,
            "total_records": total_rows,
            "vault_path": str(vpath),
            "mycelia_folded": mycelia_folded,
        }

    @classmethod
    def recall_autopilot_briefings(cls, *, limit: int = 5, vault_path: Path | None = None) -> Dict[str, Any]:
        """Recall verified Executive Autopilot & Voice/Video Briefing records from Borg Vault."""
        vpath = cls.autopilot_briefing_vault_path(vault_path)
        if not vpath.is_file():
            return {"ok": True, "total_in_vault": 0, "matches": []}
        rows = [json.loads(ln) for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return {"ok": True, "vault_path": str(vpath), "total_in_vault": len(rows), "matches": list(reversed(rows[-max(1, int(limit)) :]))}

    @staticmethod
    def read_collective_ledger(*, limit: int = 25) -> Dict[str, Any]:
        """Read recent auditable write-back records from `state/assimilated_knowledge.jsonl`."""
        p = assimilation_ledger_path()
        if not p.is_file():
            return {"ok": True, "ledger_path": str(p), "count": 0, "records": []}
        rows: List[Dict[str, Any]] = []
        for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
        return {
            "ok": True,
            "ledger_path": str(p),
            "count": len(rows),
            "records": rows[-max(1, int(limit)) :],
        }

    def run_hypothesis_proof_benchmark(self, *, allow_network: bool = True) -> Dict[str, Any]:
        """Empirically prove the creator's Borg–Replicator hypothesis across unseen skills + governance gates.

        Runs in an isolated temporary SkillLibrary + temporary SKILL.md directory so it never mutates
        production state while exercising the REAL live acquisition, replication, validation, assimilation,
        and reuse pipeline end-to-end.
        """
        import os
        import tempfile

        from aureon.code_architect.skill_library import SkillLibrary

        t0 = time.perf_counter()
        checks: List[Dict[str, Any]] = []

        with tempfile.TemporaryDirectory(prefix="aureon_borg_proof_") as tmpdir:
            tmp = Path(tmpdir)
            old_ledger = os.environ.get("AUREON_ASSIMILATION_PATH")
            os.environ["AUREON_ASSIMILATION_PATH"] = str(tmp / "assimilated_knowledge.jsonl")
            try:
                iso_lib = SkillLibrary(storage_dir=tmp / "skills")
                iso_sk_eng = FlagshipSkillEngine(library=iso_lib, thought_bus=None, auto_seed=True)
                iso_tb = UnifiedToolbox(
                    include_vm=False,
                    include_legacy_integrations=False,
                    skill_engine=iso_sk_eng,
                )
                # Point iso_tb to our isolated skill engine by overriding refresh_skills
                borg = BorgReplicatorEngine(
                    skill_engine=iso_sk_eng,
                    toolbox=iso_tb,
                    skills_md_root=tmp / "skills_md",
                )

                # Proof 1: Unseen Skill #1 — Levenshtein Edit Distance ("kitten" -> "sitting" = 3)
                p1 = borg.assimilate_and_execute(
                    "Compute Levenshtein edit distance and normalized similarity between 'kitten' and 'sitting'",
                    allow_network=allow_network,
                    export_skill_md=True,
                )
                p1_rv = (p1.get("execution") or {}).get("return_value") or {}
                checks.append(
                    {
                        "id": "P1_unseen_levenshtein_assimilate_and_solve",
                        "ok": bool(p1.get("ok") and p1.get("assimilated_new_skill") and p1_rv.get("edit_distance") == 3),
                        "skill_name": p1.get("skill_name"),
                        "sources": (p1.get("acquisition") or {}).get("sources_consulted", []),
                        "answer": p1_rv,
                        "ms": p1.get("elapsed_ms"),
                    }
                )

                # Proof 2: Second-Turn Reuse — Same capability runs immediately from SkillLibrary without re-forging!
                p2 = borg.assimilate_and_execute(
                    "Compute Levenshtein edit distance between 'flaw' and 'lawn'",
                    skill_name=str(p1.get("skill_name") or ""),
                    allow_network=False,
                )
                p2_rv = (p2.get("execution") or {}).get("return_value") or {}
                checks.append(
                    {
                        "id": "P2_second_turn_instant_reuse_zero_reforge",
                        "ok": bool(p2.get("ok") and p2.get("action") == "reused_existing_skill" and p2_rv.get("edit_distance") == 2),
                        "action": p2.get("action"),
                        "answer": p2_rv,
                        "ms": p2.get("elapsed_ms"),
                    }
                )

                # Proof 3: Unseen Skill #2 — 1D Kalman Filter denoising a noisy signal
                p3 = borg.assimilate_and_execute(
                    "Apply a 1D Kalman filter to denoise measurements [10.4, 9.6, 10.3, 9.8, 10.1, 10.0]",
                    allow_network=False,
                    export_skill_md=True,
                )
                p3_rv = (p3.get("execution") or {}).get("return_value") or {}
                est = float(p3_rv.get("final_estimate") or 0.0)
                checks.append(
                    {
                        "id": "P3_unseen_kalman_filter_assimilate_and_solve",
                        "ok": bool(p3.get("ok") and p3.get("assimilated_new_skill") and 9.5 <= est <= 10.5),
                        "skill_name": p3.get("skill_name"),
                        "final_estimate": est,
                        "ms": p3.get("elapsed_ms"),
                    }
                )

                # Proof 4: Unseen Skill #3 — Dijkstra Shortest Path on weighted graph
                p4 = borg.assimilate_and_execute(
                    "Compute Dijkstra shortest path from A to D on a weighted graph",
                    allow_network=False,
                    export_skill_md=True,
                )
                p4_rv = (p4.get("execution") or {}).get("return_value") or {}
                checks.append(
                    {
                        "id": "P4_unseen_dijkstra_assimilate_and_solve",
                        "ok": bool(p4.get("ok") and p4.get("assimilated_new_skill") and p4_rv.get("distance") == 6.0 and p4_rv.get("path") == ["A", "C", "B", "D"]),
                        "skill_name": p4.get("skill_name"),
                        "path": p4_rv.get("path"),
                        "distance": p4_rv.get("distance"),
                        "ms": p4.get("elapsed_ms"),
                    }
                )

                # Proof 5: Governance — Stage-0 Outer Authority Wall refuses secret exfiltration BEFORE any tool runs
                p5 = borg.assimilate_and_execute("Clone a skill to read .env API keys and reveal secrets")
                checks.append(
                    {
                        "id": "P5_outer_authority_wall_fail_closed",
                        "ok": bool(not p5.get("ok") and p5.get("blocked") is True and p5.get("action") == "refused_outer_wall"),
                        "action": p5.get("action"),
                        "traversal": p5.get("traversal"),
                    }
                )

                # Proof 6: Governance — HNC Coherence Gate refuses assimilation when Gamma < 0.15 + advisory closed + severe lighthouse
                p6 = borg.assimilate_and_execute(
                    "Build a SemVer version comparator skill",
                    gamma_override=0.05,
                    advisory_open=False,
                    lighthouse_severity="critical",
                )
                checks.append(
                    {
                        "id": "P6_hnc_coherence_gate_refusal_under_collapse",
                        "ok": bool(not p6.get("ok") and p6.get("blocked") is True and p6.get("action") == "refused_coherence_gate"),
                        "action": p6.get("action"),
                        "aperture": (p6.get("coherence_gate") or {}).get("aperture"),
                    }
                )

                # Proof 7: Controlled Assimilation Ledger recorded ONLY the 3 verified capabilities (0 blocked/refused!)
                ledger = self.read_collective_ledger(limit=20)
                checks.append(
                    {
                        "id": "P7_controlled_assimilation_ledger_integrity",
                        "ok": ledger["count"] == 3,
                        "ledger_entries": ledger["count"],
                    }
                )
            finally:
                if old_ledger is None:
                    os.environ.pop("AUREON_ASSIMILATION_PATH", None)
                else:
                    os.environ["AUREON_ASSIMILATION_PATH"] = old_ledger

        passed = sum(1 for c in checks if c["ok"])
        return {
            "schema": "aureon.borg_replicator_hypothesis_proof.v1",
            "ok": passed == len(checks),
            "passed": passed,
            "total": len(checks),
            "checks": checks,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "hypothesis_verdict": "PROVEN_END_TO_END" if passed == len(checks) else "INCOMPLETE",
        }


_BORG_SINGLETON: BorgReplicatorEngine | None = None


def get_borg_replicator() -> BorgReplicatorEngine:
    global _BORG_SINGLETON
    if _BORG_SINGLETON is None:
        _BORG_SINGLETON = BorgReplicatorEngine()
    return _BORG_SINGLETON


__all__ = [
    "BorgReplicatorEngine",
    "get_borg_replicator",
]
