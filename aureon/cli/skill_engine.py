#!/usr/bin/env python3
"""Flagship Sovereign Skill Engine — Composable L1-L4 Skills, Dynamic 7B Forge & Workflow DAGs.

Bridges `aureon.code_architect` (`SkillLibrary`, `SkillValidator`, `SkillExecutor`, `PRIMITIVE_NAMES`)
with the Unified 32K `FlagshipAureonLLM` so skills are:
  1. Real, executable, AST-validated Python callables running inside `SAFE_BUILTINS`
  2. Composable across `L1 COMPOUND -> L2 TASK -> L3 WORKFLOW -> L4 ROLE` via `call_skill(...)`
  3. Dynamically forged from natural-language goals using local Flagship Aureon-7B + AST self-repair
  4. Folded into 64-bit Gödel-Prime Simplicial Mycelia & crystallized into On-The-Fly SFT replay
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import ast
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from aureon.code_architect.executor import SkillExecutor
from aureon.code_architect.primitives import SOVEREIGN_OPERATIONAL_PRIMITIVE_NAMES, VM_ACTION_NAMES
from aureon.code_architect.skill import Skill, SkillLevel, SkillProposal, SkillStatus
from aureon.code_architect.skill_library import SkillLibrary, get_skill_library
from aureon.code_architect.validator import SkillValidator

REPO_ROOT = Path(__file__).resolve().parents[2]

_VM_PRIMITIVE_TOKENS = tuple(f"vm_{a}" for a in VM_ACTION_NAMES)

# ─────────────────────────────────────────────────────────────────────────────
# 12 Core Sovereign Operational Skills (L1 COMPOUND -> L4 ROLE)
# ─────────────────────────────────────────────────────────────────────────────

CORE_OPERATIONAL_SKILLS: List[Dict[str, Any]] = [
    {
        "name": "skill_hnc_wavepacket_audit",
        "description": "L1 compound audit of lossless 5-bit Ogham32 causal FST + uint64 SWAR packing and 36-channel Fresnel OCDM SNR.",
        "level": SkillLevel.COMPOUND,
        "category": "hnc_kernel",
        "dependencies": [],
        "tags": ["flagship_operational", "hnc_v2", "ogham32", "ocdm"],
        "code": (
            "def skill_hnc_wavepacket_audit(**kwargs):\n"
            "    sample = str(kwargs.get('text', 'Aureon Flagship 32K Ogham32 + Fresnel OCDM sovereign wavepacket verification'))\n"
            "    snr_db = float(kwargs.get('snr_db', 0.0))\n"
            "    og = ogham32_encode(sample)\n"
            "    oc = ocdm_probe(snr_db=snr_db, seed=42)\n"
            "    passed = bool(og.get('ok')) and bool(oc.get('ok'))\n"
            "    return {\n"
            "        'ok': passed,\n"
            "        'ogham32': og,\n"
            "        'ocdm_36ch': oc,\n"
            "        'compression_ratio': og.get('compression_ratio', 0.0),\n"
            "        'matched_filter_snr_db': oc.get('matched_filter_output_snr_db', 0.0),\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_gpnc_rns_verifier",
        "description": "L1 compound verification of 1.750-bit Vogel-Prime GPNC compression, 0-error 8-prime RNS-CRT matmul, and Baker spectral gap.",
        "level": SkillLevel.COMPOUND,
        "category": "hnc_kernel",
        "dependencies": [],
        "tags": ["flagship_operational", "hnc_v2", "gpnc", "rns_crt"],
        "code": (
            "def skill_gpnc_rns_verifier(**kwargs):\n"
            "    dim = int(kwargs.get('dim', 64))\n"
            "    seed = int(kwargs.get('seed', 42))\n"
            "    gp = gpnc_probe(dim=dim, seed=seed)\n"
            "    cos_ok = float(gp.get('cosine_similarity', 0.0)) >= 0.75\n"
            "    rns_ok = int(gp.get('rns_p8_max_abs_error', 1)) == 0\n"
            "    baker_ok = float(gp.get('baker_min_spectral_gap', 0.0)) > 0.01\n"
            "    return {\n"
            "        'ok': bool(gp.get('ok')) and cos_ok and rns_ok and baker_ok,\n"
            "        'probe': gp,\n"
            "        'invariants': {\n"
            "            'bits_per_param_1p75': float(gp.get('bits_per_param', 0.0)) == 1.75,\n"
            "            'cosine_ge_0p75': cos_ok,\n"
            "            'rns_zero_error': rns_ok,\n"
            "            'baker_gap_positive': baker_ok,\n"
            "        },\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_physics_invariant_guard",
        "description": "L2 first-principles SymPy/SciPy physics solver and conservation-law / Second-Law thermodynamic invariant guard.",
        "level": SkillLevel.TASK,
        "category": "scientific_verification",
        "dependencies": [],
        "tags": ["flagship_operational", "physics", "conservation_laws"],
        "code": (
            "def skill_physics_invariant_guard(**kwargs):\n"
            "    problem = str(kwargs.get('problem', kwargs.get('query', 'Compute the Lorentz factor for a proton at v = 0.99c.')))\n"
            "    sol = physics_solve(problem)\n"
            "    violated = bool(sol.get('conservation_violation')) or bool(sol.get('violates_second_law'))\n"
            "    return {\n"
            "        'ok': bool(sol.get('ok')),\n"
            "        'problem': problem,\n"
            "        'domain': sol.get('domain', 'unknown'),\n"
            "        'verified': bool(sol.get('verified')),\n"
            "        'physical_law_violation_detected': violated,\n"
            "        'metrics': sol.get('metrics', {}),\n"
            "        'summary': sol.get('summary', ''),\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_world_mycelia_scout",
        "description": "L2 open-world Layer 01 provenance scout + 64-bit Godel-Prime Simplicial Mycelia multi-hop topological lookup (orders=0).",
        "level": SkillLevel.TASK,
        "category": "world_intelligence",
        "dependencies": [],
        "tags": ["flagship_operational", "on_the_fly", "mycelia"],
        "code": (
            "def skill_world_mycelia_scout(**kwargs):\n"
            "    query = str(kwargs.get('query', 'harmonic oscillator coherence'))\n"
            "    depth = int(kwargs.get('depth', 1))\n"
            "    max_records = int(kwargs.get('max_records', 3))\n"
            "    allow_net = bool(kwargs.get('allow_network', False))\n"
            "    wp = world_pull(query=query, depth=depth, max_records=max_records, allow_network=allow_net)\n"
            "    mq = mycelia_query(query=query, max_hops=3)\n"
            "    return {\n"
            "        'ok': bool(wp.get('ok')) and bool(mq.get('ok')),\n"
            "        'query': query,\n"
            "        'world_layer01': wp,\n"
            "        'mycelia_recall': mq,\n"
            "        'orders': 0,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_repo_ast_inspector",
        "description": "L2 Stage-0 secret-guarded AST inspector profiling classes, functions, line density, and docstrings across repository modules.",
        "level": SkillLevel.TASK,
        "category": "code_intelligence",
        "dependencies": [],
        "tags": ["flagship_operational", "ast", "repo"],
        "code": (
            "def skill_repo_ast_inspector(**kwargs):\n"
            "    raw_paths = kwargs.get('paths', None)\n"
            "    single_path = str(kwargs.get('path', 'aureon/cli/flagship_cli.py'))\n"
            "    targets = list(raw_paths) if isinstance(raw_paths, (list, tuple)) and len(raw_paths) > 0 else [single_path]\n"
            "    modules = []\n"
            "    total_lines = 0\n"
            "    total_symbols = 0\n"
            "    for p in targets[:12]:\n"
            "        rep = repo_outline(str(p))\n"
            "        modules.append(rep)\n"
            "        if rep.get('ok'):\n"
            "            total_lines = total_lines + int(rep.get('lines', 0))\n"
            "            total_symbols = total_symbols + int(rep.get('class_count', 0)) + int(rep.get('function_count', 0))\n"
            "    lines_per_symbol = round(float(total_lines) / float(max(total_symbols, 1)), 2)\n"
            "    return {\n"
            "        'ok': any(m.get('ok') for m in modules),\n"
            "        'inspected_count': len(modules),\n"
            "        'total_lines': total_lines,\n"
            "        'total_symbols': total_symbols,\n"
            "        'lines_per_symbol': lines_per_symbol,\n"
            "        'modules': modules,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_organism_coherence_gate",
        "description": "L2 organism coherence gate evaluating live HNC Lambda/Gamma/Psi, Auris 9-node quorum, Pillar alignment, and Connectome coverage.",
        "level": SkillLevel.TASK,
        "category": "organism_governance",
        "dependencies": [],
        "tags": ["flagship_operational", "organism", "coherence"],
        "code": (
            "def skill_organism_coherence_gate(**kwargs):\n"
            "    snap = organism_snapshot()\n"
            "    pil = consult_pillars()\n"
            "    gamma = float(snap.get('coherence_gamma', 0.0))\n"
            "    nodes = max(int(snap.get('connectome_nodes', 1)), 1)\n"
            "    woven = int(snap.get('connectome_woven', 0))\n"
            "    weave_pct = round(100.0 * float(woven) / float(nodes), 2)\n"
            "    lighthouse_ratio = round(gamma / 0.945, 4)\n"
            "    return {\n"
            "        'ok': bool(snap.get('ok', True)),\n"
            "        'organism': snap,\n"
            "        'pillars': pil,\n"
            "        'connectome_weave_pct': weave_pct,\n"
            "        'lighthouse_proximity': lighthouse_ratio,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_log_latency_profiler",
        "description": "L2 statistical latency & complexity profiler computing p50, p95, p99, mean, std_dev, SLA breach rate, and z-score outliers.",
        "level": SkillLevel.TASK,
        "category": "systems_analytics",
        "dependencies": [],
        "tags": ["flagship_operational", "analytics", "profiler"],
        "code": (
            "def skill_log_latency_profiler(**kwargs):\n"
            "    raw = kwargs.get('samples_ms', [18.4, 21.2, 19.7, 24.5, 22.1, 31.8, 145.0, 20.3, 23.0, 25.4])\n"
            "    sla_ms = float(kwargs.get('sla_ms', 100.0))\n"
            "    if isinstance(raw, str):\n"
            "        vals = [float(x.strip()) for x in raw.split(',') if x.strip()]\n"
            "    else:\n"
            "        vals = [float(x) for x in raw]\n"
            "    if not vals:\n"
            "        vals = [0.0]\n"
            "    ordered = sorted(vals)\n"
            "    n = len(ordered)\n"
            "    mean_v = sum(ordered) / float(n)\n"
            "    var_v = sum((x - mean_v) * (x - mean_v) for x in ordered) / float(n)\n"
            "    std_v = math.sqrt(var_v)\n"
            "    p50 = ordered[min(int(0.50 * (n - 1)), n - 1)]\n"
            "    p95 = ordered[min(int(round(0.95 * (n - 1))), n - 1)]\n"
            "    p99 = ordered[min(int(round(0.99 * (n - 1))), n - 1)]\n"
            "    breaches = [x for x in ordered if x > sla_ms]\n"
            "    outliers = [round(x, 3) for x in ordered if std_v > 0.0 and abs(x - mean_v) / std_v >= 2.0]\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'count': n,\n"
            "        'mean_ms': round(mean_v, 3),\n"
            "        'std_ms': round(std_v, 3),\n"
            "        'p50_ms': round(p50, 3),\n"
            "        'p95_ms': round(p95, 3),\n"
            "        'p99_ms': round(p99, 3),\n"
            "        'max_ms': round(ordered[-1], 3),\n"
            "        'sla_ms': sla_ms,\n"
            "        'sla_breach_count': len(breaches),\n"
            "        'outliers_2sigma': outliers,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_sliding_window_rate_audit",
        "description": "L2 deterministic sliding-window rate-limiter simulator auditing burst traffic timestamps, throttle ratios, and peak concurrency.",
        "level": SkillLevel.TASK,
        "category": "systems_analytics",
        "dependencies": [],
        "tags": ["flagship_operational", "analytics", "rate_limiter"],
        "code": (
            "def skill_sliding_window_rate_audit(**kwargs):\n"
            "    ts = list(kwargs.get('timestamps', [0.0, 0.15, 0.30, 0.45, 0.60, 1.20, 1.35, 2.50]))\n"
            "    window_s = max(float(kwargs.get('window_s', 1.0)), 0.001)\n"
            "    limit = max(int(kwargs.get('max_requests', 3)), 1)\n"
            "    active = []\n"
            "    decisions = []\n"
            "    accepted = 0\n"
            "    throttled = 0\n"
            "    peak_in_window = 0\n"
            "    for t_raw in sorted(float(x) for x in ts):\n"
            "        cutoff = t_raw - window_s\n"
            "        active = [a for a in active if a > cutoff]\n"
            "        if len(active) < limit:\n"
            "            active.append(t_raw)\n"
            "            accepted = accepted + 1\n"
            "            decisions.append({'t': round(t_raw, 4), 'allowed': True, 'in_flight': len(active)})\n"
            "        else:\n"
            "            throttled = throttled + 1\n"
            "            decisions.append({'t': round(t_raw, 4), 'allowed': False, 'in_flight': len(active)})\n"
            "        if len(active) > peak_in_window:\n"
            "            peak_in_window = len(active)\n"
            "    total = max(accepted + throttled, 1)\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'window_s': window_s,\n"
            "        'max_requests': limit,\n"
            "        'accepted': accepted,\n"
            "        'throttled': throttled,\n"
            "        'acceptance_rate': round(float(accepted) / float(total), 4),\n"
            "        'peak_in_window': peak_in_window,\n"
            "        'decisions': decisions,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_hnc_full_kernel_certification",
        "description": "L3 multi-skill DAG workflow chaining Ogham32+OCDM wavepacket audit, 1.750-bit GPNC+RNS verifier, and 3-gear organism coherence gate.",
        "level": SkillLevel.WORKFLOW,
        "category": "hnc_workflows",
        "dependencies": [
            "skill_hnc_wavepacket_audit",
            "skill_gpnc_rns_verifier",
            "skill_organism_coherence_gate",
        ],
        "tags": ["flagship_operational", "workflow", "hnc_v2", "certification"],
        "code": (
            "def skill_hnc_full_kernel_certification(**kwargs):\n"
            "    s1 = call_skill('skill_hnc_wavepacket_audit', text=kwargs.get('text', 'HNC v2 Sovereign Kernel Certification'))\n"
            "    s2 = call_skill('skill_gpnc_rns_verifier', dim=int(kwargs.get('dim', 64)), seed=int(kwargs.get('seed', 42)))\n"
            "    s3 = call_skill('skill_organism_coherence_gate')\n"
            "    r1 = s1.get('return_value') or {}\n"
            "    r2 = s2.get('return_value') or {}\n"
            "    r3 = s3.get('return_value') or {}\n"
            "    all_ok = bool(s1.get('ok')) and bool(r1.get('ok')) and bool(s2.get('ok')) and bool(r2.get('ok')) and bool(s3.get('ok'))\n"
            "    remember('skill_hnc_full_kernel_certification', 'last_verdict', 'PASS' if all_ok else 'HOLD')\n"
            "    return {\n"
            "        'ok': all_ok,\n"
            "        'workflow': 'skill_hnc_full_kernel_certification',\n"
            "        'stages_passed': int(bool(r1.get('ok'))) + int(bool(r2.get('ok'))) + int(bool(r3.get('ok'))),\n"
            "        'stages_total': 3,\n"
            "        'wavepacket_stage': r1,\n"
            "        'gpnc_rns_stage': r2,\n"
            "        'organism_stage': r3,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_autonomous_research_brief",
        "description": "L3 multi-skill research workflow chaining Mycelia world scout, Ogham32 wavepacket folding, and organism coherence tagging.",
        "level": SkillLevel.WORKFLOW,
        "category": "research_workflows",
        "dependencies": [
            "skill_world_mycelia_scout",
            "skill_hnc_wavepacket_audit",
            "skill_organism_coherence_gate",
        ],
        "tags": ["flagship_operational", "workflow", "research"],
        "code": (
            "def skill_autonomous_research_brief(**kwargs):\n"
            "    topic = str(kwargs.get('query', kwargs.get('topic', 'GPNC sub-2-bit quantization and Ogham32 wavepackets')))\n"
            "    allow_net = bool(kwargs.get('allow_network', False))\n"
            "    scout = call_skill('skill_world_mycelia_scout', query=topic, allow_network=allow_net, max_records=3)\n"
            "    scout_val = scout.get('return_value') or {}\n"
            "    wave = call_skill('skill_hnc_wavepacket_audit', text=topic)\n"
            "    org = call_skill('skill_organism_coherence_gate')\n"
            "    remember('skill_autonomous_research_brief', 'last_topic', topic[:120])\n"
            "    return {\n"
            "        'ok': bool(scout.get('ok')) and bool(wave.get('ok')) and bool(org.get('ok')),\n"
            "        'topic': topic,\n"
            "        'scout': scout_val,\n"
            "        'wavepacket_fold': wave.get('return_value') or {},\n"
            "        'organism_gate': org.get('return_value') or {},\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_code_architecture_review",
        "description": "L3 code architecture workflow chaining multi-file AST inspection with statistical symbol-density profiling.",
        "level": SkillLevel.WORKFLOW,
        "category": "code_workflows",
        "dependencies": [
            "skill_repo_ast_inspector",
            "skill_log_latency_profiler",
        ],
        "tags": ["flagship_operational", "workflow", "code_review"],
        "code": (
            "def skill_code_architecture_review(**kwargs):\n"
            "    paths = kwargs.get('paths', ['aureon/cli/flagship_cli.py', 'aureon/intelligence/flagship_aureon_llm.py'])\n"
            "    ast_step = call_skill('skill_repo_ast_inspector', paths=paths)\n"
            "    ast_val = ast_step.get('return_value') or {}\n"
            "    mods = ast_val.get('modules') or []\n"
            "    line_samples = [float(m.get('lines', 0)) for m in mods if m.get('ok')]\n"
            "    if not line_samples:\n"
            "        line_samples = [0.0]\n"
            "    prof_step = call_skill('skill_log_latency_profiler', samples_ms=line_samples, sla_ms=2500.0)\n"
            "    return {\n"
            "        'ok': bool(ast_step.get('ok')) and bool(ast_val.get('ok')),\n"
            "        'ast_summary': ast_val,\n"
            "        'file_size_distribution': prof_step.get('return_value') or {},\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_sovereign_chief_architect",
        "description": "L4 executive role skill orchestrating full HNC kernel certification, repository architecture review, and physics conservation verification.",
        "level": SkillLevel.ROLE,
        "category": "executive_roles",
        "dependencies": [
            "skill_hnc_full_kernel_certification",
            "skill_code_architecture_review",
            "skill_physics_invariant_guard",
        ],
        "tags": ["flagship_operational", "role", "chief_architect"],
        "code": (
            "def skill_sovereign_chief_architect(**kwargs):\n"
            "    cert = call_skill('skill_hnc_full_kernel_certification', dim=int(kwargs.get('dim', 64)))\n"
            "    arch = call_skill('skill_code_architecture_review', paths=kwargs.get('paths', ['aureon/cli/flagship_cli.py']))\n"
            "    phys = call_skill('skill_physics_invariant_guard', problem=kwargs.get('problem', 'Compute the Lorentz factor for a proton at v = 0.99c.'))\n"
            "    c_val = cert.get('return_value') or {}\n"
            "    a_val = arch.get('return_value') or {}\n"
            "    p_val = phys.get('return_value') or {}\n"
            "    ready = bool(c_val.get('ok')) and bool(a_val.get('ok')) and bool(p_val.get('ok'))\n"
            "    remember('skill_sovereign_chief_architect', 'executive_status', 'CERTIFIED' if ready else 'REVIEW')\n"
            "    return {\n"
            "        'ok': ready,\n"
            "        'role': 'Sovereign Chief Architect (L4)',\n"
            "        'kernel_certification': c_val,\n"
            "        'architecture_review': a_val,\n"
            "        'physics_guard': p_val,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_oss_github_scout",
        "description": "L2 open-source GitHub scout discovering permissive MIT/Apache-2.0 tools, MCP servers, and agent skills.",
        "level": SkillLevel.TASK,
        "category": "oss_ecosystem",
        "dependencies": [],
        "tags": ["flagship_operational", "oss", "github"],
        "code": (
            "def skill_oss_github_scout(**kwargs):\n"
            "    query = str(kwargs.get('query', 'agent skills mcp'))\n"
            "    lang = str(kwargs.get('language', 'python'))\n"
            "    limit = int(kwargs.get('limit', 5))\n"
            "    allow_net = bool(kwargs.get('allow_network', False))\n"
            "    res = github_search(query=query, language=lang, limit=limit, allow_network=allow_net)\n"
            "    repos = res.get('repos') or []\n"
            "    return {\n"
            "        'ok': bool(res.get('ok')),\n"
            "        'query': query,\n"
            "        'source': res.get('source', 'unknown'),\n"
            "        'count': len(repos),\n"
            "        'repos': repos,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_oss_huggingface_scout",
        "description": "L2 Hugging Face Hub scout discovering open models, tool-calling datasets, and Gradio MCP Spaces.",
        "level": SkillLevel.TASK,
        "category": "oss_ecosystem",
        "dependencies": [],
        "tags": ["flagship_operational", "oss", "huggingface"],
        "code": (
            "def skill_oss_huggingface_scout(**kwargs):\n"
            "    query = str(kwargs.get('query', 'function calling'))\n"
            "    kind = str(kwargs.get('kind', 'datasets'))\n"
            "    limit = int(kwargs.get('limit', 5))\n"
            "    allow_net = bool(kwargs.get('allow_network', False))\n"
            "    res = hf_search(query=query, kind=kind, limit=limit, allow_network=allow_net)\n"
            "    items = res.get('items') or []\n"
            "    return {\n"
            "        'ok': bool(res.get('ok')),\n"
            "        'query': query,\n"
            "        'kind': kind,\n"
            "        'source': res.get('source', 'unknown'),\n"
            "        'count': len(items),\n"
            "        'items': items,\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_python_ruff_quality_gate",
        "description": "L2 static Python code quality gate combining Stage-0 guarded AST outline inspection with MIT `ruff` linting.",
        "level": SkillLevel.TASK,
        "category": "code_intelligence",
        "dependencies": [],
        "tags": ["flagship_operational", "code_quality", "ruff"],
        "code": (
            "def skill_python_ruff_quality_gate(**kwargs):\n"
            "    target = str(kwargs.get('path', 'aureon/cli/oss_hub.py'))\n"
            "    ast_rep = repo_outline(target)\n"
            "    lint_rep = ruff_lint(target)\n"
            "    return {\n"
            "        'ok': bool(ast_rep.get('ok')) and bool(lint_rep.get('ok')),\n"
            "        'path': target,\n"
            "        'lines': ast_rep.get('lines', 0),\n"
            "        'symbols': int(ast_rep.get('class_count', 0)) + int(ast_rep.get('function_count', 0)),\n"
            "        'ruff_clean': bool(lint_rep.get('clean')),\n"
            "        'ruff_issue_count': int(lint_rep.get('issue_count', 0)),\n"
            "        'ruff_findings': lint_rep.get('findings', [])[:10],\n"
            "    }\n"
        ),
    },
    {
        "name": "skill_oss_ecosystem_research_workflow",
        "description": "L3 multi-skill OSS research workflow chaining GitHub scout, Hugging Face scout, SKILL.md index, and Ogham32 folding.",
        "level": SkillLevel.WORKFLOW,
        "category": "oss_workflows",
        "dependencies": [
            "skill_oss_github_scout",
            "skill_oss_huggingface_scout",
            "skill_hnc_wavepacket_audit",
        ],
        "tags": ["flagship_operational", "workflow", "oss", "github", "huggingface"],
        "code": (
            "def skill_oss_ecosystem_research_workflow(**kwargs):\n"
            "    query = str(kwargs.get('query', 'agent skills tool calling'))\n"
            "    allow_net = bool(kwargs.get('allow_network', False))\n"
            "    gh = call_skill('skill_oss_github_scout', query=query, allow_network=allow_net, limit=4)\n"
            "    hf = call_skill('skill_oss_huggingface_scout', query=query, kind=kwargs.get('kind', 'datasets'), allow_network=allow_net, limit=4)\n"
            "    mds = skill_md_read('')\n"
            "    wv = call_skill('skill_hnc_wavepacket_audit', text=query)\n"
            "    gh_v = gh.get('return_value') or {}\n"
            "    hf_v = hf.get('return_value') or {}\n"
            "    all_ok = bool(gh_v.get('ok')) and bool(hf_v.get('ok')) and bool(mds.get('ok')) and bool(wv.get('ok'))\n"
            "    remember('skill_oss_ecosystem_research_workflow', 'last_query', query[:100])\n"
            "    return {\n"
            "        'ok': all_ok,\n"
            "        'query': query,\n"
            "        'github_hits': gh_v.get('count', 0),\n"
            "        'hf_hits': hf_v.get('count', 0),\n"
            "        'installed_skill_mds': mds.get('count', 0),\n"
            "        'github': gh_v,\n"
            "        'huggingface': hf_v,\n"
            "        'skill_md_catalog': mds.get('skills', []),\n"
            "        'wavepacket': wv.get('return_value') or {},\n"
            "    }\n"
        ),
    },
]


def _slugify_skill_name(raw: str, prefix: str = "skill_") -> str:
    cleaned = re.sub(r"[^a-z0-9_]+", "_", str(raw or "").strip().lower()).strip("_")
    if not cleaned:
        cleaned = "operational_probe"
    if not cleaned.startswith("skill_"):
        cleaned = f"{prefix}{cleaned}"
    # Trim cleanly on underscore boundaries to <= 44 chars
    if len(cleaned) > 44:
        cleaned = cleaned[:44].rstrip("_")
    if not cleaned[0].isalpha():
        cleaned = f"skill_{cleaned}"
    return cleaned


def is_vm_gui_skill(skill: Skill) -> bool:
    """Return True if a skill invokes VM mouse/keyboard/window/shell primitives requiring an armed VM session."""
    code = skill.code or ""
    if any(tok in code for tok in _VM_PRIMITIVE_TOKENS):
        return True
    tags = set(skill.tags or [])
    if "live_execution_disabled" in tags or "requires_explicit_approval" in tags:
        return True
    return False


def _sanitize_llm_skill_code(raw_text: str, skill_name: str) -> str:
    """Extract Python skill function from LLM output, strip imports/annotations for SAFE_BUILTINS, and align entry name."""
    txt = str(raw_text or "").strip()
    fence = re.search(r"`{2,3}(?:python)?\s*\n(.*?)`{2,3}", txt, re.S | re.I)
    if fence:
        txt = fence.group(1).strip()

    # Keep from first `def ` onward and stop before any closing fence or trailing prose
    lines = txt.splitlines()
    filtered: List[str] = []
    started_def = False
    for ln in lines:
        stripped = ln.strip()
        if stripped.startswith("``"):
            if started_def:
                break
            continue
        if stripped.startswith("import ") or stripped.startswith("from "):
            continue
        if not started_def:
            if stripped.startswith("def "):
                started_def = True
            else:
                continue
        elif ln and not ln[0].isspace() and not stripped.startswith(("def ", "#", "@")):
            # Trailing unindented prose after function body
            break
        filtered.append(ln)

    candidate = "\n".join(filtered).strip()
    if not candidate:
        return ""

    try:
        tree = ast.parse(candidate)
    except SyntaxError:
        return ""

    # Strip remaining nested imports & type annotations so SAFE_BUILTINS never hits missing typing symbols
    class _Cleaner(ast.NodeTransformer):
        def visit_Import(self, node: ast.Import) -> Any:
            return None

        def visit_ImportFrom(self, node: ast.ImportFrom) -> Any:
            return None

        def visit_FunctionDef(self, node: ast.FunctionDef) -> Any:
            node.returns = None
            for a in list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs):
                a.annotation = None
            if node.args.vararg:
                node.args.vararg.annotation = None
            if node.args.kwarg:
                node.args.kwarg.annotation = None
            self.generic_visit(node)
            return node

        def visit_AnnAssign(self, node: ast.AnnAssign) -> Any:
            if node.value is None:
                return None
            return ast.Assign(targets=[node.target], value=node.value)

    tree = _Cleaner().visit(tree)
    ast.fix_missing_locations(tree)
    fn_nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if not fn_nodes:
        return ""

    # Choose the primary function (matching skill_name if present, else the last top-level function)
    target_fn = next((fn for fn in fn_nodes if fn.name == skill_name), fn_nodes[-1])
    clean_src = ast.unparse(tree).strip()

    # Case 1: Function already accepts **kwargs (and no required positional-only args without defaults)
    n_pos = len(target_fn.args.args)
    n_def = len(target_fn.args.defaults)
    has_required_pos = (n_pos - n_def) > 0
    if target_fn.args.kwarg is not None and not has_required_pos:
        if target_fn.name != skill_name:
            clean_src = re.sub(
                rf"^(\s*def\s+){re.escape(target_fn.name)}(\s*\()",
                rf"\1{skill_name}\2",
                clean_src,
                count=1,
                flags=re.M,
            )
        return clean_src.rstrip() + "\n"

    # Case 2: Algorithmic function with explicit positional parameters -> generate a kwargs-safe entry wrapper
    helper_name = target_fn.name if target_fn.name != skill_name else f"_impl_{skill_name}"
    if target_fn.name == skill_name:
        target_fn.name = helper_name
        clean_src = ast.unparse(tree).strip()

    arg_names = [a.arg for a in target_fn.args.args]
    defaults_map: Dict[str, str] = {}
    pad = n_pos - n_def
    for idx, aname in enumerate(arg_names):
        if idx >= pad:
            defaults_map[aname] = ast.unparse(target_fn.args.defaults[idx - pad])
        else:
            low_a = aname.lower()
            if any(k in low_a for k in ("nums", "arr", "items", "values", "samples", "list", "seq")):
                defaults_map[aname] = "[1, 3, 5, 7, 9]"
            elif any(k in low_a for k in ("text", "query", "s", "word", "pattern", "path")):
                defaults_map[aname] = "'aureon'"
            elif any(k in low_a for k in ("k", "target", "n", "limit", "cap", "dim")):
                defaults_map[aname] = "3"
            else:
                defaults_map[aname] = "1.0"

    call_args = ", ".join(f"kwargs.get({a!r}, {defaults_map[a]})" for a in arg_names)
    wrapper_lines = [
        clean_src,
        "",
        f"def {skill_name}(**kwargs):",
        f"    out = {helper_name}({call_args})",
        "    if isinstance(out, dict):",
        "        res = dict(out)",
        "        if 'ok' not in res:",
        "            res['ok'] = True",
        "        return res",
        f"    return {{'ok': True, 'skill': {skill_name!r}, 'result': out}}",
    ]
    return "\n".join(wrapper_lines).rstrip() + "\n"


def _build_goal_adaptive_fallback_code(goal: str, skill_name: str, dependencies: Sequence[str] = ()) -> str:
    """Synthesize a clean, AST-safe operational skill composing Aureon primitives when no live 7B server is attached."""
    low = goal.lower()
    if dependencies:
        lines = [f"def {skill_name}(**kwargs):", "    step_outputs = {}", "    all_ok = True"]
        for dep in dependencies:
            lines.append(f"    res = call_skill({dep!r}, **kwargs)")
            lines.append(f"    step_outputs[{dep!r}] = res.get('return_value') if isinstance(res, dict) else res")
            lines.append("    if not (isinstance(res, dict) and res.get('ok')):")
            lines.append("        all_ok = False")
        lines.append(f"    return {{'ok': all_ok, 'skill': {skill_name!r}, 'steps': step_outputs}}")
        return "\n".join(lines) + "\n"

    if any(k in low for k in ("fib", "golden", "retracement", "phi", "harmonic zone")):
        return (
            f"def {skill_name}(**kwargs):\n"
            "    high = float(kwargs.get('high', 100.0))\n"
            "    low_p = float(kwargs.get('low', 50.0))\n"
            "    span = high - low_p\n"
            "    phi = (1.0 + math.sqrt(5.0)) / 2.0\n"
            "    ratios = [0.236, 0.382, 0.5, 0.618, 0.786]\n"
            "    levels = {str(r): round(high - span * r, 4) for r in ratios}\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'high': high,\n"
            "        'low': low_p,\n"
            "        'phi': round(phi, 6),\n"
            "        'retracement_levels': levels,\n"
            "        'golden_pocket_mid': round(high - span * (1.0 / phi), 4),\n"
            "    }\n"
        )
    if any(k in low for k in ("sharpe", "drawdown", "returns", "portfolio", "pnl", "volatility")):
        return (
            f"def {skill_name}(**kwargs):\n"
            "    rets = [float(x) for x in kwargs.get('returns', [0.012, -0.004, 0.019, 0.008, -0.003, 0.015])]\n"
            "    rf = float(kwargs.get('risk_free_rate', 0.0))\n"
            "    n = max(len(rets), 1)\n"
            "    mean_r = sum(rets) / float(n)\n"
            "    var_r = sum((x - mean_r) * (x - mean_r) for x in rets) / float(n)\n"
            "    std_r = math.sqrt(var_r)\n"
            "    sharpe = round(((mean_r - rf) / std_r) * math.sqrt(252.0), 4) if std_r > 0.0 else 0.0\n"
            "    eq = 1.0\n"
            "    peak = 1.0\n"
            "    max_dd = 0.0\n"
            "    for r in rets:\n"
            "        eq = eq * (1.0 + r)\n"
            "        if eq > peak:\n"
            "            peak = eq\n"
            "        dd = (peak - eq) / peak if peak > 0.0 else 0.0\n"
            "        if dd > max_dd:\n"
            "            max_dd = dd\n"
            "    return {\n"
            "        'ok': True,\n"
            "        'periods': n,\n"
            "        'mean_return': round(mean_r, 6),\n"
            "        'volatility': round(std_r, 6),\n"
            "        'annualized_sharpe': sharpe,\n"
            "        'max_drawdown_pct': round(max_dd * 100.0, 4),\n"
            "    }\n"
        )
    if any(k in low for k in ("physics", "lorentz", "relativ", "quantum", "carnot", "schwarzschild", "black hole")):
        return (
            f"def {skill_name}(**kwargs):\n"
            f"    q = str(kwargs.get('problem', kwargs.get('query', {goal!r})))\n"
            "    sol = physics_solve(q)\n"
            "    return {'ok': bool(sol.get('ok')), 'goal': q, 'physics': sol}\n"
        )
    if any(k in low for k in ("ast", "repo", "outline", "module", "file", "class", "function")):
        return (
            f"def {skill_name}(**kwargs):\n"
            "    target = str(kwargs.get('path', 'aureon/cli/flagship_cli.py'))\n"
            "    out = repo_outline(target)\n"
            "    og = ogham32_encode(target)\n"
            "    return {'ok': bool(out.get('ok')), 'outline': out, 'ogham_tag': og}\n"
        )
    if any(k in low for k in ("ogham", "gpnc", "ocdm", "rns", "baker", "wavepacket")):
        return (
            f"def {skill_name}(**kwargs):\n"
            f"    og = ogham32_encode(str(kwargs.get('text', {goal!r})))\n"
            "    gp = gpnc_probe(dim=int(kwargs.get('dim', 64)), seed=42)\n"
            "    oc = ocdm_probe(snr_db=float(kwargs.get('snr_db', 0.0)), seed=42)\n"
            "    return {'ok': bool(og.get('ok')) and bool(gp.get('ok')) and bool(oc.get('ok')), 'ogham32': og, 'gpnc': gp, 'ocdm': oc}\n"
        )
    if any(k in low for k in ("world", "mycelia", "news", "scout", "research")):
        return (
            f"def {skill_name}(**kwargs):\n"
            f"    q = str(kwargs.get('query', {goal!r}))\n"
            "    mq = mycelia_query(query=q, max_hops=3)\n"
            "    snap = organism_snapshot()\n"
            "    return {'ok': bool(mq.get('ok')), 'query': q, 'mycelia': mq, 'organism': snap}\n"
        )
    return (
        f"def {skill_name}(**kwargs):\n"
        "    snap = organism_snapshot()\n"
        f"    og = ogham32_encode(str(kwargs.get('text', {goal!r})))\n"
        "    gamma = float(snap.get('coherence_gamma', 0.0))\n"
        "    lam = float(snap.get('lambda_t', 0.0))\n"
        "    return {\n"
        "        'ok': True,\n"
        f"        'goal': {goal[:140]!r},\n"
        "        'lambda_t': lam,\n"
        "        'coherence_gamma': gamma,\n"
        "        'harmonic_index': round(lam * max(gamma, 0.0001), 4),\n"
        "        'ogham32_ratio': og.get('compression_ratio', 1.0),\n"
        "        'connectome_woven': snap.get('connectome_woven', 0),\n"
        "    }\n"
    )


class FlagshipSkillEngine:
    """Unified operational skill registry, validator, DAG executor, and Flagship-7B dynamic skill forge."""

    def __init__(
        self,
        library: Optional[SkillLibrary] = None,
        thought_bus: Any = None,
        auto_seed: bool = True,
    ) -> None:
        self.library = library if library is not None else get_skill_library()
        self.validator = SkillValidator()
        if thought_bus is None:
            try:
                from aureon.core.aureon_thought_bus import get_thought_bus

                thought_bus = get_thought_bus()
            except Exception:
                thought_bus = None
        self.thought_bus = thought_bus
        self.executor = SkillExecutor(
            library=self.library,
            validator=self.validator,
            thought_bus=self.thought_bus,
            require_static_check=True,
        )
        if auto_seed:
            self.ensure_core_skills_seeded()

    # ─────────────────────────────────────────────────────────────────────
    # Seeding & Inspection
    # ─────────────────────────────────────────────────────────────────────

    def ensure_core_skills_seeded(self) -> Dict[str, Any]:
        """Ensure all 12 core composable L1-L4 operational skills exist and pass SkillValidator."""
        added: List[str] = []
        updated: List[str] = []
        for spec in CORE_OPERATIONAL_SKILLS:
            name = spec["name"]
            existing = self.library.get(name)
            if existing is not None and existing.code.strip() == spec["code"].strip():
                continue
            proposal = SkillProposal(
                name=name,
                description=spec["description"],
                level=spec["level"],
                category=spec["category"],
                code=spec["code"],
                entry_function=name,
                params_schema={"type": "object", "additionalProperties": True},
                dependencies=list(spec["dependencies"]),
                reasoning=f"Core Flagship operational skill ({spec['level'].name})",
                created_by="flagship_skill_engine",
                target="local",
            )
            vres = self.validator.validate(proposal)
            if not vres.static_safe:
                continue
            skill = Skill(
                name=name,
                description=spec["description"],
                level=spec["level"],
                category=spec["category"],
                code=spec["code"],
                entry_function=name,
                params_schema={"type": "object", "additionalProperties": True},
                dependencies=list(spec["dependencies"]),
                status=SkillStatus.APPROVED if vres.approved else SkillStatus.VALIDATED,
                target="local",
                queen_verdict=vres.queen_verdict,
                queen_confidence=vres.queen_confidence,
                pillar_alignment_score=vres.pillar_alignment_score,
                pillar_lighthouse=vres.pillar_lighthouse,
                harmonic_signature=vres.harmonic_signature,
                created_by="flagship_skill_engine",
                tags=list(spec["tags"]),
                execution_count=existing.execution_count if existing else 0,
                success_count=existing.success_count if existing else 0,
                failure_count=existing.failure_count if existing else 0,
                mean_duration_s=existing.mean_duration_s if existing else 0.0,
            )
            self.library.add(skill, persist=False)
            self.executor.invalidate_cache(name)
            if existing is None:
                added.append(name)
            else:
                updated.append(name)

        if added or updated:
            self.library.save()
        return {"seeded_new": added, "updated": updated, "total_skills": len(self.library)}

    def list_skills(
        self,
        *,
        filter_kw: str = "",
        level: Optional[str] = None,
        operational_only: bool = False,
    ) -> Dict[str, Any]:
        kw = (filter_kw or "").strip().lower()
        lvl_norm = (level or "").strip().upper()
        items = sorted(self.library.all(), key=lambda s: (-int(s.level), s.name))
        rows: List[Dict[str, Any]] = []
        for sk in items:
            vm_flag = is_vm_gui_skill(sk)
            if operational_only and vm_flag:
                continue
            if lvl_norm and sk.level.name != lvl_norm and f"L{int(sk.level)}" != lvl_norm:
                continue
            haystack = f"{sk.name} {sk.description} {sk.category} {' '.join(sk.tags or [])}".lower()
            if kw and kw not in haystack:
                continue
            rows.append(
                {
                    "name": sk.name,
                    "level": f"L{int(sk.level)}:{sk.level.name}",
                    "level_int": int(sk.level),
                    "category": sk.category,
                    "status": sk.status.value,
                    "dependencies": list(sk.dependencies or []),
                    "vm_gui_bound": vm_flag,
                    "executions": sk.execution_count,
                    "success_rate": round(sk.success_rate, 4),
                    "mean_ms": round(sk.mean_duration_s * 1000.0, 2),
                    "lighthouse": bool(sk.pillar_lighthouse),
                    "description": sk.description,
                }
            )
        stats = self.library.get_stats()
        return {
            "ok": True,
            "count": len(rows),
            "total_in_library": stats["total_skills"],
            "by_level": stats["by_level"],
            "has_cycles": stats["has_cycles"],
            "operational_primitives": list(SOVEREIGN_OPERATIONAL_PRIMITIVE_NAMES),
            "skills": rows,
        }

    def inspect_skill(self, name: str) -> Dict[str, Any]:
        sk = self.library.get(name)
        if sk is None:
            # Fuzzy fallback if user omitted `skill_` prefix
            if not name.startswith("skill_"):
                sk = self.library.get(f"skill_{name}")
        if sk is None:
            return {"ok": False, "error": f"Skill '{name}' not found in SkillLibrary."}
        dep_chain = [d.name for d in self.library.resolve_dependencies(sk.name)]
        safe_ok, safe_errs = self.validator.static_check(sk.code)
        return {
            "ok": True,
            "skill": sk.to_dict(),
            "level_label": f"L{int(sk.level)}:{sk.level.name}",
            "vm_gui_bound": is_vm_gui_skill(sk),
            "static_safe": safe_ok,
            "static_errors": safe_errs,
            "resolved_dependency_order": dep_chain,
            "code_sha256": hashlib.sha256(sk.code.encode("utf-8")).hexdigest()[:16],
        }

    # ─────────────────────────────────────────────────────────────────────
    # Execution & Batch Verification
    # ─────────────────────────────────────────────────────────────────────

    def execute_skill(
        self,
        name: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        persist_stats: bool = True,
    ) -> Dict[str, Any]:
        sk = self.library.get(name)
        if sk is None and not name.startswith("skill_"):
            sk = self.library.get(f"skill_{name}")
        if sk is None:
            return {"ok": False, "skill_name": name, "error": f"Skill '{name}' not found."}

        dep_order = [d.name for d in self.library.resolve_dependencies(sk.name)]
        res = self.executor.execute_with_dependencies(sk.name, params=dict(params or {}))
        if persist_stats:
            self.library.save()
        updated = self.library.get(sk.name) or sk
        return {
            "ok": bool(res.ok),
            "skill_name": sk.name,
            "level": f"L{int(sk.level)}:{sk.level.name}",
            "category": sk.category,
            "dependency_chain": dep_order,
            "duration_ms": round(res.duration_s * 1000.0, 2),
            "execution_count": updated.execution_count,
            "success_rate": round(updated.success_rate, 4),
            "return_value": res.return_value,
            "error": res.error,
        }

    def test_all_skills(self, *, filter_kw: str = "") -> Dict[str, Any]:
        """AST-validate every skill in the library and sandbox-execute all non-VM operational skills."""
        t0 = time.perf_counter()
        kw = (filter_kw or "").strip().lower()
        items = sorted(self.library.all(), key=lambda s: (int(s.level), s.name))
        results: List[Dict[str, Any]] = []
        executed_pass = 0
        executed_total = 0
        static_pass = 0

        for sk in items:
            if kw and kw not in sk.name.lower() and kw not in sk.description.lower():
                continue
            s_ok, s_err = self.validator.static_check(sk.code)
            if s_ok:
                static_pass += 1
            if is_vm_gui_skill(sk):
                results.append(
                    {
                        "name": sk.name,
                        "level": f"L{int(sk.level)}:{sk.level.name}",
                        "mode": "ast_static_only_vm_bound",
                        "static_safe": s_ok,
                        "executed": False,
                        "ok": s_ok,
                        "error": "; ".join(s_err) if s_err else None,
                    }
                )
                continue

            executed_total += 1
            exec_res = self.executor.execute_with_dependencies(sk.name, params={})
            ret_ok = True
            if isinstance(exec_res.return_value, dict) and "ok" in exec_res.return_value:
                ret_ok = bool(exec_res.return_value.get("ok"))
            full_ok = bool(s_ok and exec_res.ok and ret_ok)
            if full_ok:
                executed_pass += 1
            results.append(
                {
                    "name": sk.name,
                    "level": f"L{int(sk.level)}:{sk.level.name}",
                    "mode": "sandbox_executed",
                    "static_safe": s_ok,
                    "executed": True,
                    "ok": full_ok,
                    "duration_ms": round(exec_res.duration_s * 1000.0, 2),
                    "error": exec_res.error if not exec_res.ok else (None if ret_ok else "returned_ok_false"),
                }
            )

        self.library.save()
        all_ok = all(r["ok"] for r in results)
        return {
            "ok": all_ok,
            "total_checked": len(results),
            "static_safe_passed": static_pass,
            "operational_executed": executed_total,
            "operational_passed": executed_pass,
            "has_cycles": self.library.has_cycles(),
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "results": results,
        }

    # ─────────────────────────────────────────────────────────────────────
    # Dynamic Flagship-7B Skill Forging & Multi-Skill Workflow Composition
    # ─────────────────────────────────────────────────────────────────────

    def forge_skill(
        self,
        goal: str,
        *,
        name: str = "",
        category: str = "forged_operational",
        dependencies: Sequence[str] = (),
        sample_params: Optional[Dict[str, Any]] = None,
        engine: Any = None,
    ) -> Dict[str, Any]:
        """Dynamically synthesize, AST-validate, dry-run verify, and persist a new Python skill."""
        t0 = time.perf_counter()
        clean_goal = str(goal or "").strip() or "Compute HNC harmonic coherence index"
        deps = [d for d in dependencies if self.library.contains(d)]
        skill_name = _slugify_skill_name(name) if name.strip() else _slugify_skill_name(clean_goal[:42])
        lvl = SkillLevel.WORKFLOW if len(deps) >= 2 else (SkillLevel.COMPOUND if len(deps) == 1 else SkillLevel.TASK)

        synthesized_via = "deterministic_primitive_composer"
        code = ""
        attempts: List[Dict[str, Any]] = []

        # Attempt Flagship Aureon-7B code generation first when a live backend is reachable
        llm = engine
        if llm is None:
            try:
                from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM

                cand_llm = FlagshipAureonLLM()
                cand_llm.resolve_active_backend()
                llm = cand_llm
            except Exception:
                llm = None

        if llm is not None:
            try:
                from aureon.intelligence.flagship_aureon_llm import FLAGSHIP_CODE_SYSTEM_PROMPT
            except Exception:
                FLAGSHIP_CODE_SYSTEM_PROMPT = "You are Aureon Flagship Python Coding Engine. Output clean Python code."
            sys_prompt = (
                f"{FLAGSHIP_CODE_SYSTEM_PROMPT}\n"
                f"Write a single self-contained Python function `def {skill_name}(**kwargs):` returning a dict with `'ok': True`.\n"
                "Do not write import statements (`math`, `json`, `random`, `ogham32_encode`, `gpnc_probe`, `ocdm_probe`, "
                "`physics_solve`, `world_pull`, `mycelia_query`, `repo_outline`, `organism_snapshot`, `call_skill` are already globals). "
                "Always provide default values in `kwargs.get('key', default)`."
            )
            dep_hint = f"\nInvoke these sub-skills via `call_skill`: {deps}" if deps else ""
            user_msg = (
                f"Write `def {skill_name}(**kwargs):` in Python for:\n{clean_goal}{dep_hint}\n"
                "Return a Python code block only."
            )
            feedback_err = ""
            for attempt_idx in range(1, 3):
                try:
                    prompt_body = user_msg if not feedback_err else f"{user_msg}\nFix error: {feedback_err}"
                    raw_out, backend_used = llm._call_raw_model(
                        [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user", "content": prompt_body},
                        ],
                        max_tokens=640,
                        temperature=0.1,
                    )
                    cand_code = _sanitize_llm_skill_code(raw_out, skill_name)
                    if not cand_code:
                        feedback_err = "Output did not contain a valid `def` function."
                        attempts.append({"attempt": attempt_idx, "ok": False, "error": feedback_err})
                        continue
                    s_ok, s_errs = self.validator.static_check(cand_code)
                    if not s_ok:
                        feedback_err = "; ".join(s_errs[:3])
                        attempts.append({"attempt": attempt_idx, "ok": False, "error": feedback_err})
                        continue
                    temp_skill = Skill(
                        name=skill_name,
                        description=clean_goal[:180],
                        level=lvl,
                        category=category,
                        code=cand_code,
                        entry_function=skill_name,
                        dependencies=deps,
                        status=SkillStatus.VALIDATED,
                    )
                    self.executor.invalidate_cache(skill_name)
                    dry = self.executor.execute(temp_skill, params=dict(sample_params or {}))
                    if not dry.ok or not isinstance(dry.return_value, dict):
                        feedback_err = dry.error or "Function must return a Python dict."
                        attempts.append({"attempt": attempt_idx, "ok": False, "error": feedback_err})
                        continue
                    code = cand_code
                    synthesized_via = f"flagship_7b:{backend_used}"
                    attempts.append({"attempt": attempt_idx, "ok": True, "backend": backend_used})
                    break
                except Exception as exc:
                    feedback_err = str(exc)
                    attempts.append({"attempt": attempt_idx, "ok": False, "error": feedback_err})

        # Tier-2 Synthesis: 5-Tier Unified Coding Organism (`run_unified_coding_engine` + isolated Test Pilot)
        if not code and not deps and (llm is None or getattr(llm, "inprocess_generate_fn", None) is None):
            try:
                from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

                uce = run_unified_coding_engine(f"Write a pure Python function (no classes) to: {clean_goal}")
                if uce.get("ok") and uce.get("verified_code"):
                    cand_uce = _sanitize_llm_skill_code(str(uce["verified_code"]), skill_name)
                    if cand_uce:
                        s_ok, s_errs = self.validator.static_check(cand_uce)
                        if s_ok:
                            temp_u = Skill(
                                name=skill_name,
                                description=clean_goal[:180],
                                level=lvl,
                                category=category,
                                code=cand_uce,
                                entry_function=skill_name,
                                status=SkillStatus.VALIDATED,
                            )
                            self.executor.invalidate_cache(skill_name)
                            dry_u = self.executor.execute(temp_u, params=dict(sample_params or {}))
                            if dry_u.ok and isinstance(dry_u.return_value, dict):
                                code = cand_uce
                                synthesized_via = f"unified_coding_organism:tier{uce.get('tier', 1)}"
                                attempts.append({"attempt": "unified_coding_engine", "ok": True})
            except Exception as exc:
                attempts.append({"attempt": "unified_coding_engine", "ok": False, "error": str(exc)})

        if not code:
            code = _build_goal_adaptive_fallback_code(clean_goal, skill_name, dependencies=deps)

        proposal = SkillProposal(
            name=skill_name,
            description=clean_goal[:200],
            level=lvl,
            category=category,
            code=code,
            entry_function=skill_name,
            params_schema={"type": "object", "additionalProperties": True},
            dependencies=deps,
            reasoning=f"Forged via {synthesized_via} for goal: {clean_goal[:140]}",
            created_by="flagship_skill_forge",
            target="local",
        )
        vres = self.validator.validate(proposal)
        if not vres.static_safe:
            return {
                "ok": False,
                "skill_name": skill_name,
                "synthesized_via": synthesized_via,
                "validation": vres.to_dict(),
                "attempts": attempts,
            }

        skill = Skill(
            name=skill_name,
            description=clean_goal[:200],
            level=lvl,
            category=category,
            code=code,
            entry_function=skill_name,
            params_schema={"type": "object", "additionalProperties": True},
            dependencies=deps,
            status=SkillStatus.APPROVED if vres.approved else SkillStatus.VALIDATED,
            target="local",
            queen_verdict=vres.queen_verdict,
            queen_confidence=vres.queen_confidence,
            pillar_alignment_score=vres.pillar_alignment_score,
            pillar_lighthouse=vres.pillar_lighthouse,
            harmonic_signature=vres.harmonic_signature,
            created_by="flagship_skill_forge",
            tags=["flagship_operational", "forged", category],
        )
        self.library.add(skill, persist=True)
        self.executor.invalidate_cache(skill_name)
        exec_out = self.execute_skill(skill_name, params=dict(sample_params or {}), persist_stats=True)

        # Fold newly forged skill into 64-bit Gödel-Prime Mycelia & Continual On-The-Fly Replay
        self._register_forged_skill_telemetry(skill, exec_out, synthesized_via)

        return {
            "ok": bool(exec_out.get("ok")),
            "skill_name": skill_name,
            "level": f"L{int(lvl)}:{lvl.name}",
            "category": category,
            "dependencies": deps,
            "synthesized_via": synthesized_via,
            "code": code,
            "code_sha256": hashlib.sha256(code.encode("utf-8")).hexdigest()[:16],
            "validation": vres.to_dict(),
            "dry_run": exec_out,
            "attempts": attempts,
            "library_total_skills": len(self.library),
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }

    def compose_workflow_skill(
        self,
        workflow_name: str,
        step_skills: Sequence[str],
        *,
        description: str = "",
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Compose, validate, persist, and execute a new L3 WORKFLOW skill chaining `step_skills` via `call_skill`."""
        resolved_steps: List[str] = []
        missing: List[str] = []
        for raw_s in step_skills:
            s_clean = str(raw_s).strip()
            if not s_clean:
                continue
            if self.library.contains(s_clean):
                resolved_steps.append(s_clean)
            elif self.library.contains(f"skill_{s_clean}"):
                resolved_steps.append(f"skill_{s_clean}")
            else:
                missing.append(s_clean)

        if missing:
            return {"ok": False, "error": f"Unknown dependency skill(s): {missing}"}
        if len(resolved_steps) < 2:
            return {"ok": False, "error": "Provide at least 2 existing skills to compose an L3 workflow."}

        wf_name = _slugify_skill_name(workflow_name, prefix="skill_wf_")
        desc = description.strip() or f"Composed L3 workflow chaining {', '.join(resolved_steps)}"

        lines = [
            f"def {wf_name}(**kwargs):",
            "    trace = []",
            "    outputs = {}",
            "    passed = 0",
        ]
        for idx, st_name in enumerate(resolved_steps, 1):
            lines.extend(
                [
                    f"    r_{idx} = call_skill({st_name!r}, **kwargs)",
                    f"    v_{idx} = r_{idx}.get('return_value') if isinstance(r_{idx}, dict) else r_{idx}",
                    f"    ok_{idx} = bool(isinstance(r_{idx}, dict) and r_{idx}.get('ok'))",
                    f"    if isinstance(v_{idx}, dict) and 'ok' in v_{idx}:",
                    f"        ok_{idx} = ok_{idx} and bool(v_{idx}.get('ok'))",
                    f"    if ok_{idx}:",
                    "        passed = passed + 1",
                    f"    outputs[{st_name!r}] = v_{idx}",
                    f"    trace.append({{'step': {idx}, 'skill': {st_name!r}, 'ok': ok_{idx}, 'duration_s': r_{idx}.get('duration_s', 0.0) if isinstance(r_{idx}, dict) else 0.0}})",
                ]
            )
        lines.extend(
            [
                f"    all_ok = (passed == {len(resolved_steps)})",
                f"    remember({wf_name!r}, 'last_run', 'PASS' if all_ok else 'PARTIAL')",
                "    return {",
                "        'ok': all_ok,",
                f"        'workflow': {wf_name!r},",
                "        'steps_passed': passed,",
                f"        'steps_total': {len(resolved_steps)},",
                "        'trace': trace,",
                "        'outputs': outputs,",
                "    }",
            ]
        )
        wf_code = "\n".join(lines) + "\n"

        proposal = SkillProposal(
            name=wf_name,
            description=desc,
            level=SkillLevel.WORKFLOW,
            category="composed_workflows",
            code=wf_code,
            entry_function=wf_name,
            params_schema={"type": "object", "additionalProperties": True},
            dependencies=resolved_steps,
            reasoning=desc,
            created_by="flagship_workflow_composer",
            target="local",
        )
        vres = self.validator.validate(proposal)
        if not vres.static_safe:
            return {"ok": False, "workflow_name": wf_name, "validation": vres.to_dict()}

        wf_skill = Skill(
            name=wf_name,
            description=desc,
            level=SkillLevel.WORKFLOW,
            category="composed_workflows",
            code=wf_code,
            entry_function=wf_name,
            params_schema={"type": "object", "additionalProperties": True},
            dependencies=resolved_steps,
            status=SkillStatus.APPROVED if vres.approved else SkillStatus.VALIDATED,
            target="local",
            queen_verdict=vres.queen_verdict,
            queen_confidence=vres.queen_confidence,
            pillar_alignment_score=vres.pillar_alignment_score,
            pillar_lighthouse=vres.pillar_lighthouse,
            harmonic_signature=vres.harmonic_signature,
            created_by="flagship_workflow_composer",
            tags=["flagship_operational", "workflow", "composed"],
        )
        self.library.add(wf_skill, persist=True)
        self.executor.invalidate_cache(wf_name)
        if self.library.has_cycles():
            self.library.remove(wf_name, persist=True)
            return {"ok": False, "error": "Workflow composition rejected due to dependency cycle."}

        run_res = self.execute_skill(wf_name, params=dict(params or {}), persist_stats=True)
        return {
            "ok": bool(run_res.get("ok")),
            "workflow_name": wf_name,
            "level": "L3:WORKFLOW",
            "steps": resolved_steps,
            "code": wf_code,
            "validation": vres.to_dict(),
            "execution": run_res,
        }

    def match_and_run_skill_for_query(self, query: str) -> Optional[Dict[str, Any]]:
        """Detect explicit skill invocation requests in natural-language prompts and execute them."""
        q = str(query or "").strip()
        if not q or len(q) > 600:
            return None

        # 1. Explicit `skill_<identifier>` mention alongside action verbs
        m_explicit = re.search(r"\b(skill_[a-z0-9_]{3,50})\b", q, re.I)
        if m_explicit:
            cand = m_explicit.group(1).lower()
            if self.library.contains(cand) and re.search(
                r"\b(run|execute|invoke|call|test|use|trigger|certify|audit)\b", q, re.I
            ):
                params: Dict[str, Any] = {}
                m_json = re.search(r"(\{[^{}]+\})", q)
                if m_json:
                    try:
                        parsed = json.loads(m_json.group(1))
                        if isinstance(parsed, dict):
                            params = parsed
                    except Exception:
                        pass
                return self.execute_skill(cand, params=params)

        # 2. Explicit natural-language "run skill <name>"
        m_named = re.search(r"\b(?:run|execute|invoke)\s+skill\s+([a-z0-9_]{3,50})\b", q, re.I)
        if m_named:
            raw_n = m_named.group(1).lower()
            if self.library.contains(raw_n) or self.library.contains(f"skill_{raw_n}"):
                return self.execute_skill(raw_n)

        return None

    def _register_forged_skill_telemetry(
        self,
        skill: Skill,
        exec_out: Dict[str, Any],
        synthesized_via: str,
    ) -> None:
        # 1. Fold into 64-bit Gödel-Prime Mycelia
        try:
            from aureon.intelligence.live_knowledge_streamer import LiveWorldRecord, get_live_topological_world_memory

            lwm = get_live_topological_world_memory()
            rec = LiveWorldRecord(
                source="aureon_skill_forge",
                domain="software_engineering",
                title=f"Forged Skill {skill.name} ({skill.level.name})",
                summary=f"{skill.description} | dependencies={skill.dependencies} | via={synthesized_via}",
                url=f"aureon://skills/{skill.name}",
                observed_at_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            )
            lwm.ingest_records([rec])
        except Exception:
            pass

        # 2. Crystallize into Flagship On-The-Fly SFT replay
        try:
            from aureon.intelligence.flagship_aureon_llm import crystallize_flagship_on_the_fly_turn

            reply_doc = (
                f"Forged and sandbox-verified `{skill.name}` (`L{int(skill.level)}:{skill.level.name}`).\n\n"
                f"```python\n{skill.code.rstrip()}\n```\n\n"
                f"Measured dry-run output: `{json.dumps(exec_out.get('return_value'), default=str)[:400]}`"
            )
            crystallize_flagship_on_the_fly_turn(
                f"Forge and verify an Aureon operational skill to: {skill.description}",
                reply_doc,
                route="flagship_skill_forge",
                on_the_fly_receipt={"triggered": True, "sources_used": ["code_architect_skill_forge"]},
            )
        except Exception:
            pass


_SKILL_ENGINE_SINGLETON: Optional[FlagshipSkillEngine] = None


def get_flagship_skill_engine(library: Optional[SkillLibrary] = None) -> FlagshipSkillEngine:
    global _SKILL_ENGINE_SINGLETON
    if library is not None:
        return FlagshipSkillEngine(library=library)
    if _SKILL_ENGINE_SINGLETON is None:
        _SKILL_ENGINE_SINGLETON = FlagshipSkillEngine()
    return _SKILL_ENGINE_SINGLETON


__all__ = [
    "CORE_OPERATIONAL_SKILLS",
    "FlagshipSkillEngine",
    "get_flagship_skill_engine",
    "is_vm_gui_skill",
]
