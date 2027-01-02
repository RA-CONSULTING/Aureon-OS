#!/usr/bin/env python3
"""Autonomous Multi-Step Tool-Use & Skill-Use Orchestrator (`aureon do`).

Implements a grounded multi-step ReAct / Plan-Execute-Observe-Synthesize loop over
`UnifiedToolbox` (all 7 Aureon-OS tool & skill layers) + Open-Standard `SKILL.md`
progressive-disclosure packages:

  1. Retrieve relevant tools, L1-L4 operational skills, and matching `SKILL.md` guides.
  2. Decompose compound goals into concrete ordered tool/skill invocations (or parse
     structured JSON tool calls emitted by Flagship Aureon-7B).
  3. Execute each step safely through `UnifiedToolbox.execute(..., allow_mutations=...)`
     with Stage-0 fail-closed secret & mutation guards.
  4. Ground final synthesis in real observed JSON receipts (ZERO fabricated outputs)
     and crystallize multi-step tool-use trajectories into `flagship_on_the_fly_replay.jsonl`.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import re
import time
from typing import Any, Dict, List, Sequence, Tuple

from aureon.cli.oss_hub import discover_local_skill_mds
from aureon.cli.unified_toolbox import UnifiedToolbox, get_unified_toolbox

_REPO_FILE_RE = re.compile(r"\b((?:aureon|scripts|tests|skills|mcp|docs|training)/[A-Za-z0-9_./-]+\.[A-Za-z0-9]+)\b")
_GH_REPO_RE = re.compile(r"\b([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)\b")
_EXPLICIT_SKILL_RE = re.compile(r"\b(skill_[a-z0-9_]{3,50})\b", re.I)


def _extract_quoted_or_tail(clause: str, keywords: Sequence[str], default: str) -> str:
    m_q = re.search(r"['\"]([^'\"]{2,120})['\"]", clause)
    if m_q:
        return m_q.group(1).strip()
    low = clause.lower()
    for kw in keywords:
        idx = low.find(kw)
        if idx != -1:
            tail = clause[idx + len(kw) :].strip(" :,-.")
            tail = re.sub(r"^(?:for|about|on|of|to|the|a|an)\s+", "", tail, flags=re.I).strip()
            if tail:
                return tail[:100]
    return default


def _split_goal_clauses(goal: str) -> List[str]:
    """Split a compound operator request into ordered action clauses without breaking equations or quotes."""
    raw = str(goal or "").strip()
    if not raw:
        return []
    verbs = r"(?:fix|repair|patch|debug|edit|run|check|lint|outline|search|find|inspect|certify|solve|pull|query|list|test|verify|audit|diff|review|forge|show|read|explore|define|lookup|explain)"
    parts = re.split(
        rf"\s*(?:;|,\s*(?:and\s+)?then\s+|\bthen\b|,\s+and\s+|,\s+(?={verbs}\b)|\band\s+(?={verbs}\b))\s*",
        raw,
        flags=re.I,
    )
    return [p.strip(" ,.") for p in parts if p and len(p.strip(" ,.")) >= 3]


class AutonomousToolUseOrchestrator:
    """Multi-step tool-use & skill-use orchestrator over `UnifiedToolbox` + `FlagshipAureonLLM`."""

    def __init__(self, toolbox: UnifiedToolbox | None = None) -> None:
        self.toolbox = toolbox if toolbox is not None else get_unified_toolbox(refresh_skills=True)

    def match_skill_mds(self, goal: str, *, limit: int = 3) -> List[Dict[str, Any]]:
        """Progressive disclosure: match repo `SKILL.md` guides relevant to the current goal."""
        toks = [t for t in re.findall(r"[a-z0-9_-]+", goal.lower()) if len(t) >= 3]
        scored: List[Tuple[int, Dict[str, Any]]] = []
        for sk in discover_local_skill_mds():
            hay = f"{sk['name']} {sk['description']}".lower()
            score = sum(2 if t in sk["name"].lower() else 1 for t in toks if t in hay)
            if score > 0:
                scored.append((score, sk))
        scored.sort(key=lambda p: (-p[0], p[1]["name"]))
        return [sk for _, sk in scored[:limit]]

    def plan_steps(
        self,
        goal: str,
        *,
        max_steps: int = 6,
        allow_network: bool = True,
        engine: Any = None,
    ) -> List[Dict[str, Any]]:
        """Decompose a natural-language task into an ordered sequence of validated tool & skill calls."""
        clauses = _split_goal_clauses(goal)
        steps: List[Dict[str, Any]] = []
        seen_sigs: set[str] = set()
        # Track the most recently referenced file path across clauses so follow-up clauses ("and lint it") resolve!
        last_file_path: str | None = None
        m_global_file = _REPO_FILE_RE.search(goal)
        if m_global_file:
            last_file_path = m_global_file.group(1)

        def _add(tool: str, args: Dict[str, Any], rationale: str) -> None:
            if len(steps) >= max_steps:
                return
            sig = f"{tool}:{json.dumps(args, sort_keys=True)}"
            if sig in seen_sigs:
                return
            if self.toolbox.inspect(tool).get("ok"):
                seen_sigs.add(sig)
                steps.append({"step": len(steps) + 1, "tool": tool, "arguments": args, "rationale": rationale})

        for cl in clauses:
            if len(steps) >= max_steps:
                break
            low = cl.lower()
            m_file = _REPO_FILE_RE.search(cl)
            if m_file:
                last_file_path = m_file.group(1)
            active_file = m_file.group(1) if m_file else last_file_path

            # 1. Explicit `skill_<name>` invocation
            m_sk = _EXPLICIT_SKILL_RE.search(cl)
            if m_sk:
                sk_name = m_sk.group(1).lower()
                sk_args: Dict[str, Any] = {}
                if active_file:
                    sk_args["path"] = active_file
                _add(f"skill:{sk_name}", sk_args, f"Execute explicitly requested skill `{sk_name}`")
                continue

            # 1b. Autonomous Python self-repair (`fix <repo_file.py>`, `repair <repo_file.py>`)
            if (
                active_file
                and active_file.endswith(".py")
                and not active_file.startswith("tests/")
                and "git " not in low
                and re.search(r"\b(?:fix|repair|debug|self[- ]?repair|patch)\b", low)
            ):
                _add(
                    "self_repair_python_file",
                    {"path": active_file, "instructions": cl, "apply": True},
                    f"Diagnose, Test-Pilot verify, & self-repair `{active_file}`",
                )
                continue

            # 1c. Codebase-wide runtime bug audit (`audit codebase for bugs`, `repo audit`)
            if any(
                k in low
                for k in (
                    "audit codebase",
                    "codebase audit",
                    "codebase bug audit",
                    "scan codebase",
                    "repo audit",
                    "bug audit",
                    "audit the codebase",
                    "scan the codebase",
                )
            ):
                m_sc = re.search(r"\b(?:in|under|on)\s+(aureon(?:/[A-Za-z0-9_./-]+)?|scripts(?:/[A-Za-z0-9_./-]+)?|tests(?:/[A-Za-z0-9_./-]+)?)\b", low)
                sc_arg = m_sc.group(1) if m_sc else ""
                _add(
                    "repo_codebase_bug_audit",
                    {"scope": sc_arg},
                    f"Run full AST + runtime bug audit across `{sc_arg or 'aureon,scripts,tests'}`",
                )
                continue

            # 1d. Full 8-pillar production self-test (`run production selftest`, `selftest`)
            if any(
                k in low
                for k in (
                    "selftest",
                    "self-test",
                    "self test",
                    "production readiness",
                    "test system and cli",
                    "certify system",
                )
            ):
                is_quick = ("quick" in low or "--quick" in low) and ("full" not in low)
                _add(
                    "system_production_selftest",
                    {"quick": is_quick},
                    f"Run Aureon 8-pillar production readiness & anti-scramble self-test (`quick={is_quick}`)",
                )
                continue

            # 2. Ruff lint / quality gate
            if any(k in low for k in ("ruff", "lint", "code quality")):
                target = active_file or "aureon/cli/flagship_cli.py"
                _add("ruff_check_file", {"path": target}, f"Run MIT ruff static quality lint on `{target}`")
                continue

            # 3. Targeted pytest run (with optional `-k <expr>` filter)
            if "pytest" in low or re.search(r"\btest\s+tests/", low):
                m_test_p = re.search(r"\b(tests/[A-Za-z0-9_./-]+\.py)\b", cl)
                t_file = (
                    m_test_p.group(1)
                    if m_test_p
                    else (active_file if (active_file and active_file.startswith("tests/")) else "tests/test_flagship_cli.py")
                )
                pt_args: Dict[str, Any] = {"test_path": t_file}
                m_k = re.search(r"(?:^|\s)-k\s+(?:['\"]([^'\"]+)['\"]|([A-Za-z0-9_.\-\[\]]+))", cl)
                if m_k:
                    pt_args["k"] = (m_k.group(1) or m_k.group(2) or "").strip()
                rat = f"Execute targeted pytest suite `{t_file}`" + (f" (`-k {pt_args['k']}`)" if pt_args.get("k") else "")
                _add("pytest_run_targeted", pt_args, rat)
                continue

            # 4. AST outline / read file lines / inspect / summarize file
            if any(k in low for k in ("summarize", "summarise", "explain", "describe", "inspect", "review", "analyze", "analyse")) and active_file:
                _add("repo_ast_outline", {"path": active_file}, f"Extract AST class/function outline of `{active_file}`")
                _add("read_file_lines", {"path": active_file, "start_line": 1, "end_line": 80}, f"Read opening lines of `{active_file}`")
                continue
            if any(k in low for k in ("outline", "ast", "symbols", "classes and functions")) and active_file:
                _add("repo_ast_outline", {"path": active_file}, f"Extract AST class/function outline of `{active_file}`")
                continue
            if any(k in low for k in ("read ", "show lines", "view file", "open file", "cat ")) and active_file:
                m_rng = re.search(r"\blines?\s+(\d+)\s*(?:to|-|\.\.)\s*(\d+)\b", low)
                s_ln = int(m_rng.group(1)) if m_rng else 1
                e_ln = int(m_rng.group(2)) if m_rng else 80
                _add(
                    "read_file_lines",
                    {"path": active_file, "start_line": s_ln, "end_line": e_ln},
                    f"Read lines {s_ln}..{e_ln} of `{active_file}`",
                )
                continue

            # 5. Git status / diff
            if "git diff" in low or re.search(r"\bdiff\b", low):
                _add("repo_git_diff", {"target": active_file or ""}, "Inspect secret-filtered working-tree git diff")
                continue
            if "git status" in low or "working tree" in low:
                _add("repo_git_status", {}, "Inspect repository git branch and working-tree status")
                continue

            # 6. Repo regex search / directory tree
            if any(k in low for k in ("search repo", "grep", "find references", "search codebase")):
                pat = _extract_quoted_or_tail(cl, ("search repo", "grep", "find references", "search codebase"), "Flagship")
                _add("repo_regex_search", {"pattern": pat, "scope": "aureon"}, f"Search Aureon codebase for `{pat}`")
                continue
            if "repo tree" in low or "directory tree" in low:
                _add("repo_tree", {"path": active_file or "aureon/cli", "max_depth": 2}, "Inspect repository directory tree")
                continue

            # 7. GitHub open-source discovery & inspection
            if "github" in low:
                m_repo = _GH_REPO_RE.search(cl)
                if ("inspect" in low or "readme" in low) and m_repo and not m_repo.group(1).startswith(("aureon/", "tests/", "scripts/")):
                    _add("github_inspect_repo", {"repo": m_repo.group(1)}, f"Inspect GitHub repo `{m_repo.group(1)}`")
                else:
                    q = _extract_quoted_or_tail(cl, ("github", "repos", "search"), "agent skills mcp python")
                    if allow_network:
                        _add("github_search_repos", {"query": q, "limit": 5}, f"Search public GitHub OSS repos for `{q}`")
                    else:
                        _add("oss_ecosystem_catalog", {"filter": "github"}, f"Consult curated MIT/Apache-2.0 GitHub catalog for `{q}`")
                continue

            # 8. Hugging Face Models / Datasets / Spaces discovery
            if "hugging face" in low or "huggingface" in low or re.search(r"\bhf\b", low):
                q = _extract_quoted_or_tail(cl, ("datasets", "models", "spaces", "hugging face", "huggingface", "hf"), "function calling")
                if not allow_network:
                    _add("oss_ecosystem_catalog", {"filter": "huggingface"}, f"Consult curated Hugging Face catalog for `{q}`")
                elif "space" in low:
                    _add("hf_search_spaces", {"query": q, "limit": 5}, f"Search Hugging Face Spaces for `{q}`")
                elif "model" in low or "gguf" in low:
                    _add("hf_search_models", {"query": q, "limit": 5}, f"Search Hugging Face models for `{q}`")
                else:
                    _add("hf_search_datasets", {"query": q, "limit": 5}, f"Search Hugging Face datasets for `{q}`")
                continue

            # 9. Open-standard SKILL.md discovery / catalog
            if "skill.md" in low or "skill md" in low or "installed skills" in low or "oss catalog" in low:
                if "catalog" in low or "oss" in low:
                    _add("oss_ecosystem_catalog", {}, "List curated MIT/Apache-2.0 GitHub & Hugging Face resources")
                else:
                    _add("skill_md_list", {}, "Discover all installed agentskills.io SKILL.md packages")
                continue

            # 10. HNC kernel certification / wavepacket / GPNC
            if any(k in low for k in ("certify", "hnc kernel", "kernel certification")):
                _add("skill:skill_hnc_full_kernel_certification", {"dim": 64}, "Run L3 3-stage HNC v2 kernel certification DAG")
                continue
            if any(k in low for k in ("gpnc", "rns", "baker")):
                _add("skill:skill_gpnc_rns_verifier", {"dim": 64}, "Run L1 GPNC 1.750-bit + 0-error RNS-CRT verifier")
                continue
            if any(k in low for k in ("ogham", "ocdm", "wavepacket")):
                _add("skill:skill_hnc_wavepacket_audit", {}, "Run L1 Ogham32 SWAR + 36-ch Fresnel OCDM audit")
                continue

            # 11. First-principles physics solver
            if any(k in low for k in ("lorentz", "proton", "schwarzschild", "black hole", "carnot", "schrodinger", "physics", "relativity")):
                _add("physics_solve", {"problem": cl}, f"Solve & verify physics problem: `{cl[:70]}`")
                continue

            # 11b. Live armed stack / services / ports / venues & Self-Governance
            if any(
                k in low
                for k in (
                    "live stack",
                    "stack status",
                    "armed services",
                    "armed venues",
                    "armed exchanges",
                    "listening ports",
                    "services status",
                    "services online",
                )
            ):
                _add("live_stack_status", {}, "Inspect all live Aureon-OS loopback ports, HNC live field, and armed exchange venues")
                continue
            if any(k in low for k in ("self-governance", "self governance", "conscience", "heart charter", "governance status")):
                _add(
                    "self_governance_status",
                    {},
                    "Inspect live HNC + 9-Node Auris + QueenConscience + Heart Charter self-governance",
                )
                continue
            if "touch module" in low or "touch_module" in low:
                m_mod = re.search(r"\b(aureon(?:\.[A-Za-z0-9_]+)+)\b", cl)
                mod_target = m_mod.group(1) if m_mod else "aureon.cli.self_governance"
                _add("touch_module", {"module_name": mod_target}, f"Weave/touch Connectome module `{mod_target}`")
                continue

            # 12. Organism / Connectome / Obsidian / Mycelia / World
            if any(k in low for k in ("organism", "coherence", "auris", "connectome")):
                _add("hnc_organism_snapshot", {}, "Capture live 3-gear HNC field, Auris council, and Connectome status")
                continue
            if "obsidian" in low or "vault" in low:
                q = _extract_quoted_or_tail(cl, ("obsidian", "vault", "search"), "Connectome")
                _add("obsidian_search", {"query": q, "limit": 6}, f"Search Obsidian Connectome vault for `{q}`")
                continue
            if "mycelia" in low or "memory" in low:
                q = _extract_quoted_or_tail(cl, ("mycelia", "memory", "query"), "")
                _add("mycelia_query", {"query": q}, f"Query 64-bit Godel-Prime Mycelia memory (`{q or 'stats'}`)")
                continue
            if any(k in low for k in ("weather", "forecast", "temperature", "raining", "snowing")) and "space weather" not in low:
                _add(
                    "world_pull_thread",
                    {"query": cl, "depth": 1, "max_records": 2, "allow_network": allow_network},
                    f"Fetch live Open-Meteo weather for `{cl[:60]}`",
                )
                continue
            if any(k in low for k in ("world", "wildfire", "earthquake", "news", "solar", "space weather")):
                _add(
                    "world_pull_thread",
                    {"query": cl, "depth": 1, "max_records": 3, "allow_network": allow_network},
                    f"Pull Layer 01 open-world evidence for `{cl[:60]}`",
                )
                continue
            if re.match(r"^(?:define|etymology\s+of|synonyms?\s+for|antonyms?\s+for|who\s+(?:is|was)|what\s+is|tell\s+me\s+about|look\s+up|wikipedia)\b", low):
                _add(
                    "world_pull_thread",
                    {"query": cl, "depth": 1, "max_records": 2, "allow_network": allow_network},
                    f"Pull Layer 01 dictionary/encyclopedia evidence for `{cl[:60]}`",
                )
                continue

            # 13. Coding organism synthesis (functions, algorithms, games, apps, scripts)
            _is_code_goal = False
            try:
                from aureon.intelligence.unified_coding_engine import is_unified_coding_prompt as _is_ucp

                _is_code_goal = bool(_is_ucp(cl))
            except Exception:
                _is_code_goal = False
            if (
                _is_code_goal
                or any(k in low for k in ("write a python", "implement ", "code a ", "build a function"))
                or bool(
                    re.search(
                        r"\b(?:build|make|create|write|code|develop|program)\b[^.?!]{0,55}"
                        r"\b(?:game|shooter|shotter|arcade|snake|tic[- ]?tac[- ]?toe|app|program|script|function|class|calculator|simulator)\b",
                        low,
                    )
                )
            ):
                _add("coding_organism_solve", {"prompt": cl}, f"Synthesize & Test-Pilot verify Python code for `{cl[:60]}`")
                continue

            # 14. Explicit Borg–Replicator on-the-fly skill assimilation or unseen algorithmic capability
            if any(
                k in low
                for k in (
                    "assimilate",
                    "replicate a skill",
                    "clone a skill",
                    "learn a new skill",
                    "levenshtein",
                    "edit distance",
                    "kalman",
                    "run-length",
                    "rle encode",
                    "dijkstra",
                    "shortest path",
                    "semver",
                    "semantic version",
                    "bollinger",
                    "rsi",
                    "cosine similarity",
                    "json diff",
                    "topological sort",
                    "pearson",
                    "linear regression",
                )
            ):
                _add(
                    "borg_assimilate_skill",
                    {"goal": cl, "allow_network": allow_network},
                    f"Borg–Replicator on-the-fly skill assimilation & execution for `{cl[:65]}`",
                )
                continue

            # 14a. Universal 62-Package CLI Organ Bridge & 16-Squad CLI Unification / Benchmark
            if any(k in low for k in ("unify cli", "total cli", "retest everything", "probe all 62", "62 organs", "62 packages")):
                _add(
                    "cli_organs_probe_all_62",
                    {"run_import_check": True},
                    "Probe all 62+ Aureon-OS packages (100% .py AST + live imports) through the CLI Organ Bridge",
                )
                continue

            if any(k in low for k in ("cli benchmark", "agent benchmark", "16-squad benchmark", "benchmark cli")):
                _add(
                    "cli_unify_run_16squad_benchmark",
                    {},
                    "Run 8-Axis Quantitative CLI & 16-Squad Autonomous Agent Benchmark",
                )
                continue

            # 14b. Whole-Repo Capability Atlas & Unified 12-Organ Game Studio
            if any(k in low for k in ("repo atlas", "capability atlas", "map everything", "whole repo", "system capability map")):
                _add(
                    "repo_atlas_scan_whole_system",
                    {"write_markdown": True},
                    "AST-scan and map 100% of Aureon-OS packages, tools, CLI commands, skills & compilers",
                )
                continue

            if any(k in low for k in ("4-tier game", "frontier game", "benchmark game", "gameplay video proof", "competitive game")):
                _add(
                    "game_studio_frontier_run_4tier_showcase_and_market_benchmark",
                    {"per_tier_duration_sec": 6.0},
                    "Build all 4 Competitive 3D WebGL 2.0 PBR Game Tiers, capture 1080p gameplay video proof & benchmark vs 8 market competitors",
                )
                continue

            if any(k in low for k in ("game design document", "gdd for", "generate gdd")):
                _add(
                    "game_studio_generate_gdd",
                    {"prompt": cl},
                    f"Generate genre-benchmarked Game Design Document for `{cl[:60]}`",
                )
                continue

            if any(k in low for k in ("12-organ game", "unified game", "design and build a game", "create a commercial game")):
                _add(
                    "game_studio_build_unified_game",
                    {"prompt": cl, "launch_window": False},
                    f"Run 12-Organ Unified Game Design & Creation Studio for `{cl[:60]}`",
                )
                continue

            # 15. OSS ecosystem research workflow
            if any(k in low for k in ("open source", "oss", "ecosystem", "community tools")):
                _add(
                    "skill:skill_oss_ecosystem_research_workflow",
                    {"query": cl, "allow_network": allow_network},
                    "Run L3 OSS Ecosystem Research Workflow (GitHub + HF + SKILL.md + Ogham32)",
                )
                continue

        # Fallback: If no existing tool strongly matches (score < 8.0), trigger Borg–Replicator on-the-fly assimilation!
        if not steps:
            candidates = self.toolbox.search_tools(goal, top_k=5, read_only_only=True)
            top_score = float(candidates[0].get("relevance_score", 0.0)) if candidates else 0.0
            if top_score < 8.0:
                _add(
                    "borg_assimilate_skill",
                    {"goal": goal, "allow_network": allow_network},
                    f"Capability gap detected (max_tool_score={top_score:.1f}) — triggering Borg–Replicator assimilation",
                )
            elif engine is not None and candidates:
                try:
                    tool_menu = "\n".join(f"- {c['name']}: {c['description'][:120]}" for c in candidates)
                    raw_plan, _ = engine._call_raw_model(
                        [
                            {
                                "role": "system",
                                "content": (
                                    "You are Aureon Tool Planner. Pick ONE tool from the menu and reply ONLY with "
                                    'JSON: {"tool": "<name>", "arguments": {...}}.'
                                ),
                            },
                            {"role": "user", "content": f"Goal: {goal}\n\nAvailable tools:\n{tool_menu}"},
                        ],
                        max_tokens=160,
                        temperature=0.0,
                    )
                    m_obj = re.search(r"\{.*\}", raw_plan, re.S)
                    if m_obj:
                        parsed = json.loads(m_obj.group(0))
                        t_n = str(parsed.get("tool") or "").strip()
                        t_a = parsed.get("arguments") if isinstance(parsed.get("arguments"), dict) else {}
                        if t_n:
                            _add(t_n, t_a, "Planned by Flagship Aureon-7B tool selector")
                except Exception:
                    pass
            if not steps and candidates:
                top = candidates[0]
                inferred_args: Dict[str, Any] = {}
                for req in top.get("required_args") or []:
                    if req in ("query", "problem", "prompt", "pattern"):
                        inferred_args[req] = goal
                    elif req == "path":
                        inferred_args[req] = last_file_path or "aureon/cli/flagship_cli.py"
                _add(top["name"], inferred_args, f"Selected highest-relevance tool (`score={top.get('relevance_score')}`)")

        return steps[:max_steps]

    def run(
        self,
        goal: str,
        *,
        max_steps: int = 6,
        allow_mutations: bool | None = None,
        allow_network: bool = True,
        dry_run: bool = False,
        synthesize_with_llm: bool = True,
        engine: Any = None,
    ) -> Dict[str, Any]:
        """Plan, execute, observe, and synthesize a grounded multi-step tool & skill workflow."""
        t0 = time.perf_counter()
        self.toolbox.refresh_skills()

        # Intrinsic Self-Governance preflight (HNC + 9-Node Auris + QueenConscience + Heart Charter)
        from aureon.cli.self_governance import get_self_governance_engine

        gov = get_self_governance_engine().evaluate(
            goal,
            tool_name="aureon_do",
            effect="orchestrated_workflow",
        )
        if not gov.get("may_act"):
            power_stmt = ((gov.get("heart_charter") or {}).get("power") or {}).get("statement", "")
            veto_md = (
                f"### Sovereign Self-Governance Veto (`{gov.get('verdict')}`)\n"
                f"**Goal:** {goal}\n\n"
                f"- **Reason:** {gov.get('reason')}\n"
                f"- **Category:** `{gov.get('category', 'self_governance')}`\n"
                f"- **Heart Charter Ledger:** {power_stmt}"
            )
            return {
                "ok": False,
                "blocked": True,
                "goal": goal,
                "governance": gov,
                "steps_passed": 0,
                "steps_total": 0,
                "matched_skill_mds": [],
                "steps_executed": [],
                "summary_markdown": veto_md,
                "llm_takeaway": "",
                "replay_receipt": {"crystallized": False},
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
                "orders": 0,
            }

        matched_skill_mds = self.match_skill_mds(goal, limit=3)
        plan = self.plan_steps(goal, max_steps=max_steps, allow_network=allow_network, engine=engine)

        if dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "goal": goal,
                "governance": gov,
                "matched_skill_mds": matched_skill_mds,
                "plan": plan,
                "steps_executed": [],
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            }

        executed: List[Dict[str, Any]] = []
        for item in plan:
            t_name = item["tool"]
            t_args = dict(item.get("arguments") or {})
            rec = self.toolbox.execute(
                t_name,
                t_args,
                allow_mutations=allow_mutations,
                goal_context=goal,
            )
            executed.append(
                {
                    "step": item["step"],
                    "tool": rec["tool"],
                    "layer": rec.get("layer", "unknown"),
                    "effect": rec.get("effect", "read_only"),
                    "rationale": item.get("rationale", ""),
                    "arguments": t_args,
                    "ok": bool(rec.get("ok")),
                    "duration_ms": rec.get("duration_ms", 0.0),
                    "error": rec.get("error"),
                    "result": rec.get("result"),
                }
            )

        passed_n = sum(1 for s in executed if s["ok"])
        total_n = len(executed)
        all_ok = total_n > 0 and passed_n == total_n

        # Build concise deterministic grounded synthesis from real observed receipts
        summary_lines = [
            f"### Autonomous Multi-Step Execution Report ({passed_n}/{total_n} steps verified)",
            f"**Goal:** {goal}",
            "",
        ]
        if matched_skill_mds:
            summary_lines.append(
                "**Matched `SKILL.md` Guides:** " + ", ".join(f"`{s['name']}` (`{s['path']}`)" for s in matched_skill_mds)
            )
            summary_lines.append("")

        for st in executed:
            badge = "PASS" if st["ok"] else f"FAIL ({st['error']})"
            compact = _summarize_observation(st["tool"], st["result"])
            summary_lines.append(
                f"{st['step']}. **`{st['tool']}`** (`{st['layer']}` · `{st['duration_ms']}ms` · **{badge}**): {compact}"
            )

        llm_synthesis = ""
        if synthesize_with_llm and engine is not None and executed:
            try:
                obs_text = "\n".join(summary_lines[:20])
                raw_syn, _ = engine._call_raw_model(
                    [
                        {
                            "role": "system",
                            "content": (
                                "You are Aureon Flagship. Write a concise 2-4 sentence executive takeaway summarizing ONLY "
                                "the verified tool observations below. Never invent numbers or claims not present."
                            ),
                        },
                        {"role": "user", "content": obs_text},
                    ],
                    max_tokens=220,
                    temperature=0.1,
                )
                clean_syn = str(raw_syn or "").split("```", 1)[0].strip()
                clean_syn = " ".join(ln.strip() for ln in clean_syn.splitlines() if ln.strip() and not ln.strip().endswith(":"))
                if len(clean_syn.split()) >= 8 and "you are aureon" not in clean_syn.lower():
                    llm_synthesis = clean_syn[:420]
            except Exception:
                pass

        if llm_synthesis:
            summary_lines.extend(["", "**Aureon Flagship Takeaway:**", llm_synthesis])

        final_markdown = "\n".join(summary_lines)

        # Crystallize successful multi-step tool trajectories into Flagship replay for continual LoRA learning
        replay_rec: Dict[str, Any] = {"crystallized": False}
        if all_ok and total_n >= 2:
            try:
                from aureon.intelligence.flagship_aureon_llm import crystallize_flagship_on_the_fly_turn

                replay_rec = crystallize_flagship_on_the_fly_turn(
                    goal,
                    final_markdown,
                    route="autonomous_multi_step_tool_use",
                    on_the_fly_receipt={
                        "triggered": True,
                        "tools_executed": [s["tool"] for s in executed],
                        "sources_used": list({s["layer"] for s in executed}),
                    },
                )
            except Exception:
                pass

        return {
            "ok": all_ok,
            "goal": goal,
            "governance": gov,
            "steps_passed": passed_n,
            "steps_total": total_n,
            "matched_skill_mds": matched_skill_mds,
            "steps_executed": executed,
            "summary_markdown": final_markdown,
            "llm_takeaway": llm_synthesis,
            "replay_receipt": replay_rec,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "orders": 0,
        }


def _summarize_observation(tool_name: str, result: Any) -> str:
    if result is None:
        return "no output"
    if not isinstance(result, dict):
        return str(result)[:200]
    if tool_name == "self_governance_status":
        hnc = result.get("hnc_field") or {}
        aur = result.get("auris_9_node_council") or {}
        qc = result.get("queen_conscience") or {}
        return (
            f"mode={result.get('governance_mode')}, unlocked={result.get('constructive_capacity_unlocked')}, "
            f"aperture={hnc.get('aperture')}, flow={hnc.get('evolution_flow')}, "
            f"Auris={aur.get('consensus')} ({aur.get('agreeing')}/{aur.get('total')}), trust={qc.get('trust_score')}"
        )
    if tool_name == "touch_module":
        return f"module=`{result.get('module') or result.get('module_name', '')}` · status={result.get('status') or result.get('ok')}"
    if tool_name == "read_file_lines":
        return (
            f"`{result.get('path')}` (lines {result.get('start_line')}..{result.get('end_line')} "
            f"of {result.get('total_lines')}):\n```text\n{str(result.get('content') or '')[:900]}\n```"
        )
    if tool_name == "edit_repo_file":
        return f"`{result.get('path')}` — replacements={result.get('replacements')}\n```diff\n{str(result.get('diff') or '')[:600]}\n```"
    if tool_name == "run_workspace_command":
        return f"`{result.get('command')}` -> rc={result.get('returncode')} ({result.get('elapsed_ms')}ms): `{str(result.get('stdout') or '').strip()[:260]}`"
    if tool_name == "live_stack_status":
        eps = result.get("endpoints") or {}
        up_ports = [p for p, d in eps.items() if isinstance(d, dict) and d.get("listening")]
        hnc_f = result.get("hnc_live_field") or {}
        return (
            f"posture=`{result.get('trading_posture')}`, listening_ports={up_ports}, "
            f"HNC_live={hnc_f.get('available')} (Lambda={hnc_f.get('lambda_t')}, Gamma={hnc_f.get('coherence_gamma')}, SLS={hnc_f.get('symbolic_life_score')})"
        )
    if tool_name == "repo_codebase_bug_audit":
        return (
            f"scope=`{result.get('scope')}` — scanned {result.get('files_scanned', 0):,} files, "
            f"clean={result.get('clean')}, total_issues={result.get('total_issues', 0)} "
            f"(syntax_errors={len(result.get('syntax_errors') or [])}, "
            f"syntax_warnings={len(result.get('syntax_warnings') or [])}, "
            f"runtime_bugs={result.get('runtime_bug_count', 0)}, by_rule={result.get('by_rule')})"
        )
    if tool_name == "system_production_selftest":
        failed_p = [str(p.get("id")) for p in (result.get("pillars") or []) if not p.get("ok")]
        fail_str = f", failed={failed_p}" if failed_p else ""
        return (
            f"mode=`{result.get('mode')}` — ok={result.get('ok')}, "
            f"pillars={result.get('passed_pillars', 0)}/{result.get('total_pillars', 0)}, "
            f"checks={result.get('passed_checks', 0)}/{result.get('total_checks', 0)} "
            f"({result.get('elapsed_ms', 0)}ms{fail_str})"
        )
    if tool_name == "ruff_check_file":
        return f"`{result.get('path')}` — clean={result.get('clean')}, issues={result.get('issue_count', 0)} ({result.get('linter')})"
    if tool_name == "self_repair_python_file":
        tp = result.get("test_pilot") or {}
        rf = result.get("ruff") or {}
        muts = (result.get("repair_meta") or {}).get("mutations_applied") or []
        head = (
            f"`{result.get('path')}` — ok={result.get('ok')}, applied={result.get('applied')}, "
            f"engine=`{result.get('winning_source') or 'none'}`, "
            f"Test Pilot={tp.get('tests_passed', 0)}/{tp.get('tests_total', 0)}, "
            f"mutations={muts}, ruff_clean={rf.get('clean')}"
        )
        diff_s = str(result.get("unified_diff") or "").strip()
        return f"{head}\n```diff\n{diff_s[:600]}\n```" if diff_s else head
    if tool_name == "pytest_run_targeted":
        out_lines = [ln.strip() for ln in str(result.get("stdout") or "").splitlines() if ln.strip()]
        tail_summary = out_lines[-1] if out_lines else (str(result.get("error") or "no output"))
        k_tag = f" (`-k {result.get('k')}`)" if result.get("k") else ""
        return (
            f"`{result.get('test_path')}`{k_tag} — {'PASS' if result.get('ok') else 'FAIL'} "
            f"(rc={result.get('returncode')}, {result.get('elapsed_ms')}ms): `{tail_summary[:180]}`"
        )
    if tool_name == "repo_git_status":
        return (
            f"branch=`{result.get('branch')}`, head=`{str(result.get('head') or '')[:72]}`, "
            f"changed={result.get('changed_count', 0)} file(s)"
        )
    if tool_name == "repo_regex_search":
        return f"pattern=`{result.get('pattern')}` in `{result.get('scope')}` — {result.get('count', 0)} hit(s)"
    if tool_name == "repo_ast_outline":
        return (
            f"`{result.get('path')}` — {result.get('lines', 0)} lines, "
            f"{len(result.get('classes') or [])} class(es), {len(result.get('functions') or [])} function(s)"
        )
    if tool_name == "github_search_repos":
        top = [f"`{r.get('full_name')}` ({r.get('stars', 0):,}★, {r.get('license')})" for r in (result.get("repos") or [])[:3]]
        return f"{result.get('count', 0)} repo(s) via {result.get('source')}: {', '.join(top) or 'none'}"
    if tool_name in ("hf_search_models", "hf_search_datasets", "hf_search_spaces"):
        top = [f"`{it.get('id')}`" for it in (result.get("items") or [])[:3]]
        return f"{result.get('count', 0)} HF {result.get('kind')} hit(s): {', '.join(top) or 'none'}"
    if tool_name == "coding_organism_solve":
        tp = result.get("test_pilot") or {}
        sec = result.get("security_audit") or {}
        code_src = str(result.get("verified_code") or "").strip()
        head = (
            f"`{result.get('primary_symbol') or result.get('problem_family')}` "
            f"(Test Pilot: {tp.get('tests_passed', 0)}/{tp.get('tests_total', 0)} passed · "
            f"Security AST: {'PASS' if sec.get('ok') else 'HOLD'}) — {result.get('summary') or ''}"
        ).strip()
        if code_src:
            return f"{head}\n```python\n{code_src}\n```"
        return head
    if tool_name == "world_pull_thread":
        recs = result.get("records") or []
        if recs:
            bits = [f"**{r.get('title')}**: {str(r.get('snippet') or '')[:320]}" for r in recs[:3]]
            return " | ".join(bits)
        return str(result.get("domain") or "no records returned")
    if tool_name == "physics_solve":
        return str(result.get("summary") or "")[:220]
    if tool_name == "hnc_organism_snapshot":
        return (
            f"step={result.get('step')}, Lambda={result.get('lambda_t')}, Gamma={result.get('coherence_gamma')}, "
            f"Auris={result.get('auris_consensus')}, Connectome={result.get('connectome_woven')}/{result.get('connectome_nodes')}"
        )
    if tool_name == "borg_assimilate_skill":
        act = result.get("action", "unknown")
        sk_n = result.get("skill_name", "")
        rv = (result.get("execution") or {}).get("return_value")
        srcs = (result.get("acquisition") or {}).get("sources_consulted", [])
        return f"action={act} · skill=`{sk_n}` · sources={srcs} · answer={json.dumps(rv, default=str)[:200]}"
    if tool_name.startswith("skill:"):
        rv = result.get("return_value")
        return f"chain={' -> '.join(result.get('dependency_chain') or [])} · output={json.dumps(rv, default=str)[:200]}"
    return json.dumps(result, default=str)[:220]


__all__ = ["AutonomousToolUseOrchestrator"]
