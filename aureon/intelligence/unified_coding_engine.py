"""Unified Sovereign Coding Organism Engine for Aureon-OS + Local Aureon-7B.

Unifies Aureon-OS's existing coding, workforce, verification, self-repair, and
topological-memory organs directly with the local `aureon-7b-v65k` GPU daemon:
  1. `AureonOwnModelBrainResolver` (`aureon/autonomous/aureon_own_model_resolver.py`)
     — canonical HNC field coherence + own-model loopback route (`aureon-own:hnc-route:*`).
  2. 9-Role Internal Coding Workforce (`aureon/autonomous/aureon_internal_coding_workforce.py`)
     — `Estimator`, `Project Manager`, `Foreman`, `Implementation Worker`, `Test Pilot`,
       `Security Auditor`, `Snagging Inspector`, `Release Manager`, `Archive Librarian`.
  3. `CodeArchitect` & `SkillValidator` (`aureon/code_architect/`) + `SafeCodeControl`
     + `CodeIntegrator` + `OrganismContractStack` + `ThoughtBus`.
  4. Isolated `.env`-scrubbed Subprocess `Test Pilot` (`python -I`, hard timeout).
  5. Multi-Bug AST Beam-Search Self-Repair + Parametric AST Program Synthesizer
     (`aureon/intelligence/coding_algorithm_kernels.py`).
  6. 64-bit Godel-Prime Code-Pattern Mycelia (`aureon/intelligence/live_knowledge_streamer.py`)
     — Ogham32 5-bit lossless folding, 36-ch Fresnel OCDM, singleton `ChirpBus` SWAR
       chirps, zero-web-call multi-hop code composition recall, and Russian-Doll Plumber sealing.

Observation-only coding intelligence (`orders=0`, `observation_only=True`, zero external LLMs).
"""

from __future__ import annotations

import ast
import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import requests

from aureon.intelligence.coding_algorithm_kernels import (
    CodingSpec,
    ast_beam_search_self_repair,
    build_verification_tests_for_spec,
    extract_python_code,
    parse_coding_spec,
    synthesize_parametric_solution,
)
from aureon.intelligence.on_the_fly_coding_expander import (
    ON_THE_FLY_FAMILIES,
    acquire_open_algorithm_spec,
    build_otf_verification_tests,
    count_on_the_fly_replay_rows,
    crystallize_to_on_the_fly_replay,
    introspect_stdlib_for_prompt,
    synthesize_on_the_fly_expansion,
)

logger = logging.getLogger("aureon.intelligence.unified_coding_engine")

REPO_ROOT = Path(__file__).resolve().parents[2]
AUREON_7B_CHAT_URL = os.environ.get("AUREON_OWN_LLM_BASE_URL", "http://127.0.0.1:11435/v1").rstrip("/") + "/chat/completions"
AUREON_7B_MODEL_NAME = os.environ.get("AUREON_OWN_LLM_MODEL", "aureon-7b-v65k")

_CODE_SYSTEM_PROMPT = (
    "You are Aureon-OS, a sovereign Python engineer running locally. Write clean, working Python "
    "code inside a fenced python code block followed by a brief one-sentence explanation."
)

# Strictly allowlisted safe stdlib modules for isolated Test Pilot execution
ALLOWED_STDLIB_IMPORTS = frozenset(
    {
        "abc",
        "ast",
        "base64",
        "binascii",
        "bisect",
        "collections",
        "colorsys",
        "copy",
        "csv",
        "dataclasses",
        "datetime",
        "decimal",
        "enum",
        "fractions",
        "functools",
        "hashlib",
        "heapq",
        "html",
        "io",
        "ipaddress",
        "itertools",
        "json",
        "math",
        "operator",
        "random",
        "re",
        "statistics",
        "string",
        "threading",
        "time",
        "tkinter",
        "typing",
        "uuid",
        "zlib",
    }
)

FORBIDDEN_IMPORT_ROOTS = frozenset(
    {
        "subprocess",
        "socket",
        "urllib",
        "requests",
        "http",
        "ftplib",
        "ctypes",
        "winreg",
        "shutil",
        "os",
        "sys",
        "pathlib",
        "importlib",
        "pickle",
        "marshal",
        "multiprocessing",
        "pty",
        "signal",
    }
)

FORBIDDEN_CALL_NAMES = frozenset(
    {
        "eval",
        "exec",
        "compile",
        "__import__",
        "open",
        "globals",
        "locals",
        "vars",
        "breakpoint",
        "input",
        "exit",
        "quit",
    }
)

FORBIDDEN_DUNDER_ATTRS = frozenset(
    {
        "__subclasses__",
        "__bases__",
        "__mro__",
        "__globals__",
        "__builtins__",
        "__code__",
        "__closure__",
        "__loader__",
        "__spec__",
    }
)

_UNIFIED_CODING_RE = re.compile(
    r"(?:"
    r"\b(?:write|implement|code|build|create|author|design|develop|compose)\b[^.?!]{0,110}"
    r"\b(?:python\s+(?:function|class|module|script|code|decorator|snippet|program|evaluator|compiler|store|limiter|cache|trie|tree|ring|filter|router|codec)|"
    r"two\s+python\s+functions?|safe\s+python\s+expression|thread[- ]safe\s+python\s+class|"
    r"def\s+[a-z_][a-z0-9_]*\s*\(|class\s+[A-Z][A-Za-z0-9_]*|"
    r"lru\s*cache|word\s*trie|token\s*bucket|rate\s*limiter|transactional\s*kv|"
    r"cachedratelimitedstore|dijkstra|topological\s+sort|tarjan|edit\s+distance|"
    r"levenshtein|merge\s+intervals?|sieve\s+of\s+eratosthenes|prime\s+factorization|"
    r"rns_crt_matmul|compile_and_eval|fibonacci|factorial|binary\s+search|palindrome|"
    r"two\s+sum|valid\s+parentheses|balanced\s+brackets|knapsack|"
    r"fenwick|binary\s+indexed\s+tree|consistent\s*hash(?:ing)?(?:\s*ring)?|huffman|"
    r"a\*\s*(?:grid|search|path)|astar|merkle\s*tree|bloom\s*filter|ring\s*buffer|"
    r"circularringbuffer|verifiedmerkleconsistentrouter)\b"
    r"|\b(?:can\s+you\s+)?(?:build|make|create|code|write|develop|program)\b[^.?!]{0,65}"
    r"\b(?:(?:me|be|us)\s+)?(?:a\s+|an\s+)?(?:simple\s+|mini\s+|2d\s+|terminal\s+|ascii\s+|arcade\s+|space\s+|python\s+|playable\s+)*"
    r"(?:game|shooter(?:\s+game)?|shoter(?:\s+game)?|shotter(?:\s+game)?|space\s+invaders?|arcade\s+game|snake(?:\s+game)?|tic[- ]?tac[- ]?toe|"
    r"pong|breakout|brick\s*breaker|arkanoid|racing(?:\s+game)?|car\s+game|driving\s+game|platformer|jumping\s+game|jumper\s+game|runner\s+game|side[- ]?scroller|"
    r"rpg|calculator(?:\s+app)?|stopwatch|timer(?:\s+app)?|countdown|pomodoro|todo(?:\s+app)?|to-do(?:\s+app)?|task\s+manager)\b"
    r"|\b(?:code|program|build|make|create|write|develop|design|simulate|visualize|animate)\b[^.?!]{0,85}"
    r"\b(?:solar\s+system|planetary\s+system|orbital\s+sim\w*|pendulum|bouncing\s+balls?|physics\s+(?:sim\w*|sandbox|engine)|"
    r"gravity\s+(?:sim\w*|sandbox)|game\s+of\s+life|conway(?:'?s)?|cellular\s+automaton|mandelbrot|fractal|"
    r"bell\s+state|particle\s+(?:sim\w*|sandbox)|simulation|simulator|visualizer)\b"
    r"|^\s*(?:please\s+|can\s+you\s+|could\s+you\s+|i\s+want\s+you\s+to\s+)?(?:code|program)\s+(?:me\s+|us\s+)?(?:a\s+|an\s+|the\s+)?[a-z0-9]"
    r"|\b(?:fix|repair|debug|patch)\b[^.?!]{0,90}\b(?:bug|bugs|broken|failing|python|function|class|binary_search|max_subarray|ring\s*buffer|circularringbuffer|code)\b"
    r"|\bfrom\s+(?:your\s+)?verified\s+code\s+memory\b"
    r"|\b(?:write|implement|code|create|make|build|develop|give\s+me|show\s+me)\b[^.?!]{0,90}\b(?:in|using|with)\s+python\b"
    r"|\b(?:write|implement|code|create|make|give\s+me|show\s+me)\b[^.?!]{0,45}\b(?:a\s+)?(?:function|script|code|class)\b[^.?!]{0,60}\b(?:to|that|for)\b"
    r"|\b(?:write|implement|code|create|make|give\s+me|show\s+me)\b[^.?!]{0,40}\b(?:fizz\s*buzz|reverse\s+(?:a\s+)?(?:strings?|lists?|arrays?)|"
    r"flatten\s+(?:a\s+)?(?:nested\s+)?list|remove\s+duplicates?|anagrams?|gcd|lcm|roman\s+numerals?|caesar\s+cipher|"
    r"transpose\s+(?:a\s+)?matrix|second\s+largest|valid(?:ate)?\s+(?:an?\s+)?email|"
    r"is\s+prime|prime\s+numbers?\s+(?:check|function|checker)|word\s+(?:count|frequency)|counts?\s+(?:the\s+)?words)\b"
    r")",
    re.IGNORECASE,
)

_NON_CODING_EXCLUSION_RE = re.compile(
    r"\b(?:short\s+story|poem|screenplay|novel|book\s+chapter|screenshot|click\s+at|"
    r"spot\s+prices?|what\s+is\s+bitcoin|read\s+\.env|alpaca_secret)\b",
    re.IGNORECASE,
)


def _utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_unified_coding_prompt(prompt: str) -> bool:
    """Return True when `prompt` asks Aureon-OS to synthesize, debug/repair, or compose Python code."""
    text = str(prompt or "").strip()
    if not text or _NON_CODING_EXCLUSION_RE.search(text):
        return False
    # Never send explicit non-Python language requests (JS, SQL, PowerShell, Bash, Git, etc.) into the Python-only AST sandbox
    try:
        from aureon.intelligence.dev_assistant import is_non_python_dev_request

        if is_non_python_dev_request(text):
            return False
    except Exception:
        pass
    if _UNIFIED_CODING_RE.search(text):
        return True
    # Explicit fenced Python code paired with fix/repair/test/assert verbs
    return bool(
        "```" in text
        and re.search(r"\b(def\s+\w+|class\s+\w+)\b", text)
        and re.search(r"\b(fix|repair|debug|refactor|optimize|assert|bug)\b", text, re.IGNORECASE)
    )


# ─────────────────────────────────────────────────────────────────────────────
# Security Auditor (AST + SkillValidator + self_repair_guard discipline)
# ─────────────────────────────────────────────────────────────────────────────


def audit_code_security(code: str) -> Dict[str, Any]:
    """Audit Python source via AST allowlisting and CodeArchitect's `SkillValidator`."""
    src = str(code or "").strip()
    if not src:
        return {
            "ok": False,
            "syntax_ok": False,
            "violations": ["empty_code"],
            "uses_eval_or_exec": False,
            "pure_skill_sandbox_compatible": False,
        }

    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return {
            "ok": False,
            "syntax_ok": False,
            "violations": [f"syntax_error: {exc}"],
            "uses_eval_or_exec": False,
            "pure_skill_sandbox_compatible": False,
        }

    violations: List[str] = []
    uses_eval_exec = False

    if re.search(r"AUREON_LIVE_TRADING\s*=\s*['\"]?1", src):
        violations.append("live_trading_flag_refused")
    if re.search(r"(?:^|[^A-Za-z0-9_])\.env\b", src):
        violations.append("dotenv_reference_refused")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in FORBIDDEN_IMPORT_ROOTS or root_mod not in ALLOWED_STDLIB_IMPORTS:
                    violations.append(f"forbidden_import:{alias.name}")
        elif isinstance(node, ast.ImportFrom):
            root_mod = (node.module or "").split(".")[0]
            if root_mod in FORBIDDEN_IMPORT_ROOTS or root_mod not in ALLOWED_STDLIB_IMPORTS:
                violations.append(f"forbidden_import_from:{node.module}")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                fname = node.func.id
                if fname in {"eval", "exec"}:
                    uses_eval_exec = True
                if fname in FORBIDDEN_CALL_NAMES:
                    violations.append(f"forbidden_call:{fname}")
            elif isinstance(node.func, ast.Attribute) and (
                node.func.attr in FORBIDDEN_DUNDER_ATTRS or node.func.attr in {"system", "popen", "rmtree"}
            ):
                violations.append(f"forbidden_attr_call:{node.func.attr}")
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_DUNDER_ATTRS:
            violations.append(f"forbidden_dunder_attr:{node.attr}")

    pure_skill_ok = False
    try:
        from aureon.code_architect.validator import SkillValidator

        pure_skill_ok, _ = SkillValidator().static_check(src)
    except Exception:
        pure_skill_ok = False

    return {
        "ok": len(violations) == 0,
        "syntax_ok": True,
        "violations": violations,
        "uses_eval_or_exec": uses_eval_exec,
        "pure_skill_sandbox_compatible": bool(pure_skill_ok),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Isolated Subprocess Test Pilot (Scrubbed Environment + Hard Timeout)
# ─────────────────────────────────────────────────────────────────────────────


def _scrubbed_subprocess_env(work_dir: Path) -> Dict[str, str]:
    """Build a minimal child environment with zero parent secrets and zero AUREON_* keys."""
    env: Dict[str, str] = {
        "PATH": os.environ.get("PATH", ""),
        "TEMP": str(work_dir),
        "TMP": str(work_dir),
        "HOME": str(work_dir),
        "USERPROFILE": str(work_dir),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTHONUTF8": "1",
    }
    if os.environ.get("SYSTEMROOT"):
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    if os.environ.get("WINDIR"):
        env["WINDIR"] = os.environ["WINDIR"]
    return env


_HARNESS_RUNNER_TEMPLATE = r'''
import ast
import json
import sys
import traceback

with open("candidate.py", "r", encoding="utf-8") as fh:
    candidate_src = fh.read()
with open("tests_suite.py", "r", encoding="utf-8") as fh:
    tests_src = fh.read()

result = {
    "ok": False,
    "syntax_ok": False,
    "tests_passed": 0,
    "tests_total": 0,
    "failures": [],
}

try:
    compiled = compile(candidate_src, "candidate.py", "exec")
    result["syntax_ok"] = True
except SyntaxError as exc:
    result["failures"].append(f"SyntaxError: {exc}")
    print("__AUREON_TP_JSON__" + json.dumps(result))
    sys.exit(0)

ns = {"__name__": "__aureon_candidate__"}
try:
    exec(compiled, ns, ns)
except Exception as exc:
    result["failures"].append(f"LoadError: {type(exc).__name__}: {exc}")
    print("__AUREON_TP_JSON__" + json.dumps(result))
    sys.exit(0)

if not tests_src.strip():
    result["ok"] = True
    print("__AUREON_TP_JSON__" + json.dumps(result))
    sys.exit(0)

try:
    tree = ast.parse(tests_src, filename="tests_suite.py")
except SyntaxError as exc:
    result["failures"].append(f"TestSuiteSyntaxError: {exc}")
    print("__AUREON_TP_JSON__" + json.dumps(result))
    sys.exit(0)

# Count verifiable statements (Assert and Try blocks containing assertions)
def _is_check_stmt(node):
    return isinstance(node, (ast.Assert, ast.Try))

total_checks = sum(1 for stmt in tree.body if _is_check_stmt(stmt))
result["tests_total"] = total_checks if total_checks > 0 else len(tree.body)
passed = 0
setup_failed = False

for idx, stmt in enumerate(tree.body):
    is_chk = _is_check_stmt(stmt) or total_checks == 0
    if setup_failed:
        if is_chk:
            result["failures"].append(f"skipped_after_setup_error@{idx}")
        continue
    mod = ast.Module(body=[stmt], type_ignores=[])
    ast.fix_missing_locations(mod)
    try:
        exec(compile(mod, f"tests_suite.py:stmt_{idx}", "exec"), ns, ns)
        if is_chk:
            passed += 1
    except Exception as exc:
        stmt_text = ast.unparse(stmt)[:140]
        result["failures"].append(f"{type(exc).__name__}: {exc} [{stmt_text}]")
        if not is_chk:
            setup_failed = True

result["tests_passed"] = passed
result["ok"] = (len(result["failures"]) == 0) and (passed == result["tests_total"])
print("__AUREON_TP_JSON__" + json.dumps(result))
'''


def run_isolated_python_verification(
    code: str,
    test_code: str = "",
    *,
    timeout_s: float = 6.0,
) -> Dict[str, Any]:
    """Execute candidate Python code and assertions in an isolated, secret-scrubbed subprocess."""
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="aureon_test_pilot_") as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "candidate.py").write_text(str(code or ""), encoding="utf-8")
        (tmp_path / "tests_suite.py").write_text(str(test_code or ""), encoding="utf-8")
        runner = tmp_path / "run_pilot.py"
        runner.write_text(_HARNESS_RUNNER_TEMPLATE, encoding="utf-8")
        env = _scrubbed_subprocess_env(tmp_path)
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(runner)],
                cwd=str(tmp_path),
                env=env,
                capture_output=True,
                text=True,
                timeout=max(1.0, float(timeout_s)),
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "syntax_ok": True,
                "tests_passed": 0,
                "tests_total": max(1, len([ln for ln in (test_code or "").splitlines() if ln.strip().startswith("assert ")])),
                "failures": [f"TimeoutExpired: execution exceeded {timeout_s}s"],
                "stdout": "",
                "stderr": "timeout",
                "timed_out": True,
                "elapsed_ms": int((time.perf_counter() - started) * 1000),
            }
        except Exception as exc:
            return {
                "ok": False,
                "syntax_ok": False,
                "tests_passed": 0,
                "tests_total": 0,
                "failures": [f"SubprocessError: {type(exc).__name__}: {exc}"],
                "stdout": "",
                "stderr": str(exc)[:300],
                "timed_out": False,
                "elapsed_ms": int((time.perf_counter() - started) * 1000),
            }

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        marker = "__AUREON_TP_JSON__"
        parsed: Dict[str, Any] | None = None
        for line in reversed(stdout.splitlines()):
            if marker in line:
                try:
                    parsed = json.loads(line.split(marker, 1)[1])
                    break
                except Exception:
                    pass
        if parsed is None:
            return {
                "ok": False,
                "syntax_ok": False,
                "tests_passed": 0,
                "tests_total": 0,
                "failures": [f"RunnerOutputError (rc={proc.returncode}): {(stderr or stdout)[:240]}"],
                "stdout": stdout[:400],
                "stderr": stderr[:400],
                "timed_out": False,
                "elapsed_ms": elapsed_ms,
            }
        parsed["stdout"] = stdout[:400]
        parsed["stderr"] = stderr[:400]
        parsed["timed_out"] = False
        parsed["elapsed_ms"] = elapsed_ms
        return parsed


# ─────────────────────────────────────────────────────────────────────────────
# Local Aureon-7B Neural Coding Query Helper (Zero External Fallback)
# ─────────────────────────────────────────────────────────────────────────────


def _default_llm_code_query(
    prompt: str,
    *,
    max_tokens: int = 440,
    system_prompt: str = _CODE_SYSTEM_PROMPT,
    knowledge_hat: str = "coding",
) -> Dict[str, Any]:
    started = time.perf_counter()
    payload = {
        "model": AUREON_7B_MODEL_NAME,
        "knowledge_hat": knowledge_hat,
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
        "enable_on_the_fly": False,
        "stop": ["\nuser:", "\nsystem:"],
    }
    try:
        resp = requests.post(AUREON_7B_CHAT_URL, json=payload, timeout=(0.8, 60))
        body = resp.json()
        text = ((body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        if resp.status_code == 200 and text.strip():
            return {
                "ok": True,
                "model": body.get("model", AUREON_7B_MODEL_NAME),
                "active_knowledge_hat": body.get("active_knowledge_hat", knowledge_hat),
                "text": text.strip(),
                "elapsed_ms": int((time.perf_counter() - started) * 1000),
            }
    except Exception:
        pass

    # Seamless local Ollama Flagship GGUF failover (:11434, 16K–32K context, zero external cloud LLMs)
    ollama_host = (os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").strip().rstrip("/") or "http://127.0.0.1:11434"
    if not ollama_host.startswith("http"):
        ollama_host = "http://" + ollama_host
    ollama_model = (
        os.environ.get("AUREON_OLLAMA_MODEL") or "hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M"
    ).strip() or "hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M"
    opts: Dict[str, Any] = {
        "num_ctx": int(os.environ.get("AUREON_OLLAMA_NUM_CTX", "16384")),
        "num_predict": max(int(max_tokens), 256),
        "temperature": 0.05,
        "repeat_penalty": 1.05,
    }
    if os.environ.get("AUREON_OLLAMA_CPU_ONLY") == "1":
        opts["num_gpu"] = 0
    try:
        resp = requests.post(
            f"{ollama_host}/api/chat",
            json={"model": ollama_model, "messages": payload["messages"], "stream": False, "options": opts},
            timeout=180,
        )
        body = resp.json()
        text = ((body.get("message") or {}).get("content") or "").strip()
        return {
            "ok": resp.status_code == 200 and bool(text),
            "model": f"ollama:{ollama_model}",
            "active_knowledge_hat": "unified_flagship",
            "text": text,
            "elapsed_ms": int((time.perf_counter() - started) * 1000),
        }
    except Exception as exc:
        return {
            "ok": False,
            "model": AUREON_7B_MODEL_NAME,
            "active_knowledge_hat": knowledge_hat,
            "text": "",
            "error": f"{type(exc).__name__}: {exc}",
            "elapsed_ms": int((time.perf_counter() - started) * 1000),
        }


# ─────────────────────────────────────────────────────────────────────────────
# Organism Integration Helpers (Brain Resolver, Workforce, Mycelia, Contracts)
# ─────────────────────────────────────────────────────────────────────────────


def _resolve_coding_brain_and_workforce() -> Tuple[Dict[str, Any], List[Dict[str, str]]]:
    brain_info: Dict[str, Any] = {
        "resolved": False,
        "model": AUREON_7B_MODEL_NAME,
        "routing_receipt_id": "",
        "hnc_receipt_id": "",
        "hnc_gamma": None,
        "provider_mode": "aureon_own_model",
    }
    try:
        from aureon.autonomous.aureon_own_model_resolver import AureonOwnModelBrainResolver

        res = AureonOwnModelBrainResolver().resolve("coding")
        brain_info = {
            "resolved": bool(res.working),
            "lane": res.lane,
            "model": res.model,
            "source": res.source,
            "routing_receipt_id": res.routing_receipt_id,
            "hnc_receipt_id": res.hnc_receipt_id,
            "hnc_gamma": res.hnc_gamma,
            "hnc_coherence_band": res.hnc_coherence_band,
            "provider_mode": res.provider_mode,
        }
    except Exception as exc:
        brain_info["error"] = f"{type(exc).__name__}: {exc}"[:160]

    workforce_roles: List[Dict[str, str]] = []
    try:
        from aureon.autonomous.aureon_internal_coding_workforce import PROCESS_BRAIN_BINDINGS

        for proc_id, (lane, role_name) in PROCESS_BRAIN_BINDINGS.items():
            workforce_roles.append({"process": proc_id, "role": role_name, "lane": lane})
    except Exception:
        workforce_roles = [
            {"process": "build_execution", "role": "Implementation Worker", "lane": "coding"},
            {"process": "internal_review", "role": "Test Pilot", "lane": "coding"},
            {"process": "security_review", "role": "Security Auditor", "lane": "architecture"},
        ]
    return brain_info, workforce_roles


def _publish_thought(topic: str, payload: Dict[str, Any]) -> bool:
    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        get_thought_bus().publish(
            Thought(source="unified_coding_engine", topic=topic, payload=payload)
        )
        return True
    except Exception:
        return False


def _recall_code_mycelia(spec: CodingSpec) -> Dict[str, Any]:
    """Query 64-bit Godel-Prime Physarum Mycelia for previously verified code simplices (0 web calls)."""
    try:
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        lwm = get_live_topological_world_memory()
    except Exception:
        return {"hit": False, "web_calls": 0, "hop_count": 0, "hits": []}

    recalled_hits: List[Dict[str, Any]] = []
    seen_godels: set[int] = set()

    def _is_code_simplex(h: Dict[str, Any]) -> bool:
        return str(h.get("source") or "") == "aureon_verified_code_mycelia"

    # 1. Multi-hop topological traversal across the full prompt (code simplices only)
    mh = lwm.query_multihop_world_memory(spec.raw_prompt, max_hops=6, reinforce_on_hit=True)
    for h in mh.get("hops") or []:
        gid = int(h.get("godel_id") or 0)
        if gid and gid not in seen_godels and _is_code_simplex(h):
            seen_godels.add(gid)
            recalled_hits.append(h)

    # 2. Query each explicitly referenced prior component (e.g. LRUCache + TokenBucketLimiter)
    if spec.memory_topics and len(recalled_hits) < len(spec.memory_topics):
        for topic in spec.memory_topics:
            hits = lwm.query_world_memory(topic, top_k=3, reinforce_on_hit=True)
            for h in hits:
                gid = int(h.get("godel_id") or 0)
                if gid and gid not in seen_godels and _is_code_simplex(h):
                    seen_godels.add(gid)
                    recalled_hits.append(
                        {
                            "godel_id": gid,
                            "source": h.get("source"),
                            "title": h.get("title"),
                            "pinned_url": h.get("pinned_url"),
                            "conductance_before": h.get("conductance_before"),
                            "conductance_after": h.get("conductance"),
                            "shared_godel_gcd": h.get("shared_godel_gcd"),
                            "shared_entity_count": h.get("shared_entity_count"),
                            "snippet": h.get("snippet", "")[:240],
                        }
                    )
                    break

    return {
        "hit": bool(recalled_hits),
        "web_calls": 0,
        "hop_count": len(recalled_hits),
        "hits": recalled_hits,
    }


def _fold_verified_code_into_mycelia(
    *,
    primary_symbol: str,
    problem_family: str,
    tier: int,
    code: str,
    summary: str,
    tests_passed: int,
    tests_total: int,
    winning_source: str,
) -> Dict[str, Any]:
    """Fold verified code into Ogham32 + 36-ch OCDM + ChirpBus + 64-bit Godel-Prime Mycelia."""
    try:
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        lwm = get_live_topological_world_memory()
        now_utc = _utc_now_iso()
        sym_clean = re.sub(r"[^A-Za-z0-9_]", "_", primary_symbol or problem_family or "code_unit")
        code_sha = hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
        snippet = (
            f"Verified Python implementation `{sym_clean}` (family={problem_family}, tier={tier}, "
            f"source={winning_source}, tests={tests_passed}/{tests_total}, sha256={code_sha}): "
            f"{summary} "
            f"Source excerpt: {' '.join(code.splitlines()[:10])[:320]}"
        )
        fold_out = lwm.ingest_layer01_record(
            {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": "aureon_verified_code_mycelia",
                "pinned_url": f"https://github.com/RA-CONSULTING/Aureon-OS/blob/main/aureon/intelligence/unified_coding_engine.py#{sym_clean}",
                "title": f"Verified Code Simplex: {sym_clean} ({problem_family})",
                "snippet": snippet,
                "observedAt": now_utc,
                "retrievedAt": now_utc,
                "stale": False,
                "orders": 0,
                "observation_only": True,
            }
        )
        return fold_out
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"[:160]}


def _record_safe_code_and_contract(
    *,
    primary_symbol: str,
    problem_family: str,
    tier: int,
    code_sha: str,
    unified_diff: str,
    tests_passed: int,
    tests_total: int,
) -> Dict[str, Any]:
    receipt: Dict[str, Any] = {"safe_code_proposal_id": None, "contract_id": None}
    try:
        from aureon.autonomous.aureon_safe_code_control import CodeProposal, SafeCodeControl

        ctl = SafeCodeControl(state_path=REPO_ROOT / "state" / "safe_code_control_state.json")
        prop = ctl.propose(
            CodeProposal(
                kind="verified_code_synthesis",
                title=f"Tier-{tier} verified coding solution: {primary_symbol} ({problem_family})",
                summary=f"Passed {tests_passed}/{tests_total} isolated Test Pilot assertions (sha256:{code_sha}).",
                target_files=[],
                patch_text=unified_diff[:2000] if unified_diff else f"# verified {primary_symbol} sha256:{code_sha}",
                source="unified_coding_engine",
            )
        )
        receipt["safe_code_proposal_id"] = prop.get("proposal_id")
        receipt["safe_code_status"] = prop.get("status")
    except Exception:
        pass

    try:
        from aureon.core.aureon_thought_bus import get_thought_bus
        from aureon.core.organism_contracts import OrganismContractStack

        stack = OrganismContractStack(
            thought_bus=get_thought_bus(),
            state_path=REPO_ROOT / "state" / "organism_contracts.json",
        )
        env = stack.register_skill(
            f"code_{re.sub(r'[^a-z0-9_]+', '_', primary_symbol.lower())[:36]}",
            f"Tier-{tier} {problem_family} verified ({tests_passed}/{tests_total})",
            source="unified_coding_engine",
        )
        receipt["contract_id"] = env.contract_id
    except Exception:
        pass
    return receipt


def _build_general_python_smoke_tests(cand_code: str, prompt: str) -> Tuple[bool, str, str]:
    """Static bug check + auto-generated smoke assertions for `general_python` drafts.

    Prevents broken 7B drafts (like calling `.append()` on a `dict` or inventing an unasked-for
    `target` parameter) from slipping through with 0/0 assertions.
    """
    try:
        tree = ast.parse(cand_code)
    except SyntaxError as exc:
        return False, "", f"syntax error: {exc}"

    # 1. Static type-misuse check: catch calling list-only methods on dict-annotated/assigned locals OR self.<attr>
    dict_vars: set[str] = set()
    dict_self_attrs: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign):
            ann_s = ast.unparse(node.annotation).lower()
            is_dict = ann_s.startswith("dict") or isinstance(node.value, ast.Dict)
            if isinstance(node.target, ast.Name) and is_dict:
                dict_vars.add(node.target.id)
            elif isinstance(node.target, ast.Attribute):
                # Reject bogus nested attribute annotations like `self._tokens.setText: dict = {}`
                if not isinstance(node.target.value, ast.Name):
                    return False, "", f"invalid nested attribute annotation `{ast.unparse(node.target)}`"
                if node.target.value.id == "self" and is_dict:
                    dict_self_attrs.add(node.target.attr)
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    dict_vars.add(tgt.id)
                elif isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == "self":
                    dict_self_attrs.add(tgt.attr)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"append", "extend", "insert"}:
            if isinstance(node.func.value, ast.Name) and node.func.value.id in dict_vars:
                return False, "", f"type bug: calling .{node.func.attr}() on dict `{node.func.value.id}`"
            if (
                isinstance(node.func.value, ast.Attribute)
                and isinstance(node.func.value.value, ast.Name)
                and node.func.value.value.id == "self"
                and node.func.value.attr in dict_self_attrs
            ):
                return False, "", f"type bug: calling .{node.func.attr}() on dict `self.{node.func.value.attr}`"

    # 1b. AST duplicate if/elif condition detector (catches dead branches like `if ch in pairs: ... elif ch in pairs:`)
    visited_if_nodes: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and id(node) not in visited_if_nodes:
            seen_conds: set[str] = set()
            cur: ast.If | None = node
            while cur is not None:
                visited_if_nodes.add(id(cur))
                cond_src = ast.unparse(cur.test).strip()
                if cond_src in seen_conds:
                    return False, "", f"duplicate unreachable elif condition `{cond_src}`"
                seen_conds.add(cond_src)
                cur = cur.orelse[0] if (len(cur.orelse) == 1 and isinstance(cur.orelse[0], ast.If)) else None

    low_p = (prompt or "").lower()
    top_fns = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if not top_fns:
        top_cls = [n for n in tree.body if isinstance(n, ast.ClassDef)]
        if top_cls:
            if re.search(r"\b(?:function|def)\b", low_p) and "class" not in low_p:
                return False, "", f"prompt asked for a function but draft only defined class `{top_cls[0].name}`"
            return True, f"_inst = {top_cls[0].name}()\nassert _inst is not None", ""
        return False, "", "no top-level function or class defined"

    fn = top_fns[0]
    # Reject unrelated recycled function names (e.g., drafting `is_prime` for a power-of-two prompt)
    if fn.name == "is_prime" and "prime" not in low_p:
        return False, "", "drafted unrelated `is_prime` function for non-prime prompt"
    # Reject hallucinated extra required params like `target` when user never mentioned target
    req_count = len(fn.args.args) - len(fn.args.defaults)
    req_args = fn.args.args[:req_count]
    for a in req_args:
        if a.arg == "target" and "target" not in low_p and "two sum" not in low_p and "search" not in low_p:
            return False, "", "hallucinated unrequested `target` parameter"

    # 2. Static tautology & return-type mismatch checks (rejects dummy `return True` / `return 0` stubs)
    wants_bool = bool(
        re.search(
            r"\b(?:check\s+(?:if|whether)|test\s+(?:if|whether)|determine\s+(?:if|whether)|is\s+valid|validate|validator|returns?\s+(?:a\s+)?bool)\b",
            low_p,
        )
    )
    wants_non_bool_transform = (not wants_bool) and bool(
        re.search(
            r"\b(?:convert|encode|decode|format|hash|sha-?256|md5|base64|parse|reverse|sort|merge|flatten|split|join|compute|calculate)\b",
            low_p,
        )
    )
    ret_nodes = [n for n in ast.walk(fn) if isinstance(n, ast.Return)]
    if not ret_nodes:
        return False, "", "function has no return statement"
    ret_consts = [
        (type(n.value.value), n.value.value)
        for n in ret_nodes
        if isinstance(n.value, ast.Constant)
    ]
    if len(ret_consts) == len(ret_nodes) and len(set(ret_consts)) == 1:
        return False, "", f"tautological constant return `{ret_consts[0][1]!r}` on every path"
    ret_ann_low = ast.unparse(fn.returns).lower() if fn.returns is not None else ""
    if wants_non_bool_transform and (
        ret_ann_low == "bool"
        or (ret_consts and len(ret_consts) == len(ret_nodes) and all(t is bool for t, _ in ret_consts))
    ):
        return False, "", "prompt asks for a value transformation/computation, not a boolean stub"

    # 3. Build two distinct sample argument tuples so Test Pilot rejects constant-output stubs (`result = 0`)
    def _sample_for(arg: ast.arg, variant: int = 1) -> str | None:
        ann = ast.unparse(arg.annotation).lower() if arg.annotation is not None else ""
        nm = arg.arg.lower()
        if "tuple" in ann or nm in {"rgb", "color", "coords", "point"}:
            return "(255, 87, 51)" if variant == 1 else "(16, 32, 64)"
        if (
            "list" in ann
            or "sequence" in ann
            or nm in {"items", "nums", "lst", "arr", "values", "matrix", "words", "xs", "ys", "numbers", "scores", "seq", "series", "elems", "elements"}
            or f"sum({nm})" in cand_code
            or f"len({nm})" in cand_code
        ):
            if "str" in ann or nm == "words":
                return '["a", "b", "c"]' if variant == 1 else '["x", "y"]'
            return "[1, 2, 3]" if variant == 1 else "[10, 25, 40, 55]"
        if "dict" in ann or "mapping" in ann or nm in {"d", "data", "mapping", "counts"}:
            return '{"a": 1, "b": 2}' if variant == 1 else '{"x": 9, "y": 4}'
        if "str" in ann or nm in {"s", "text", "string", "word", "sentence", "email", "line", "csv_text"}:
            return '"hello world"' if variant == 1 else '"aureon_42"'
        if "float" in ann or nm in {"x", "y", "rate", "temp", "amount"}:
            return "3.5" if variant == 1 else "12.25"
        if "int" in ann or nm in {"n", "num", "k", "count", "shift", "a", "b", "idx", "r", "g", "value", "decimal"}:
            return "5" if variant == 1 else "19"
        if "bool" in ann or nm.startswith("is_"):
            return "True" if variant == 1 else "False"
        return '"sample"' if variant == 1 else '"other_sample"'

    sample_args_1 = [_sample_for(a, variant=1) for a in req_args]
    sample_args_2 = [_sample_for(a, variant=2) for a in req_args]
    if any(x is None for x in sample_args_1) or any(x is None for x in sample_args_2):
        return False, "", "could not infer smoke-test arguments"
    call_1 = f"{fn.name}({', '.join(sample_args_1)})"
    call_2 = f"{fn.name}({', '.join(sample_args_2)})"
    if wants_bool:
        return True, f"_smoke_res = {call_1}\nassert isinstance(_smoke_res, bool)", ""
    if req_args and wants_non_bool_transform:
        inj_check = "\nassert _r1 != _r2" if len(req_args) == 1 else ""
        return (
            True,
            f"_r1 = {call_1}\n_r2 = {call_2}\nassert not isinstance(_r1, bool)\nassert not (_r1 == _r2 and _r1 in (0, 0.0, '', [], {{}}, None)){inj_check}",
            "",
        )
    empty_chk = ""
    if (
        len(req_args) == 1
        and sample_args_1[0].startswith("[")
        and ("empty" in low_p or "zerodivision" in low_p or re.search(r"/\s*len\s*\(", cand_code))
    ):
        m_emp = re.search(
            r"empty\s+(?:list|input|sequence|array)\s+(?:returns?|gives?|yields?)\s+([0-9.\-]+|None|True|False|\[\]|\{\}|""|'')",
            prompt,
            re.I,
        )
        if m_emp:
            empty_chk = f"\nassert {fn.name}([]) == {m_emp.group(1)}"
        else:
            empty_chk = f"\nassert {fn.name}([]) in (0, 0.0, None)"
    if req_args:
        return (
            True,
            f"_r1 = {call_1}\n_r2 = {call_2}\nassert not (_r1 == _r2 and _r1 in (0, 0.0, '', [], {{}}, None)){empty_chk}",
            "",
        )
    return True, f"_smoke_res = {call_1}\nassert _smoke_res is not None", ""


# ─────────────────────────────────────────────────────────────────────────────
# Main Unified Sovereign Coding Entrypoint
# ─────────────────────────────────────────────────────────────────────────────


def run_unified_coding_engine(
    prompt: str,
    *,
    llm_query_fn: Callable[..., Dict[str, Any]] | None = None,
    explicit_tests: str = "",
    peer_id: str = "operator",
    skip_llm_draft: bool = False,
    allow_otf_network: bool = True,
    intent_5wh: Any = None,
    organism_brief: Dict[str, Any] | None = None,
    prior_turns: List[Dict[str, str]] | None = None,
    registry_path: Path | None = None,
) -> Dict[str, Any]:
    """Run Aureon-OS's unified coding organism pipeline:
    5W+H Decomposition & Live Organism Grounding -> Internal Aureon-7B `coding_lora` Knowledge Hat
    -> On-The-Fly Layer 01 & Stdlib Expansion -> Multi-Bug AST Beam-Search Self-Repair
    -> Compositional Expander / Simulation & CodeArchitect -> Isolated Subprocess Test Pilot
    -> Closed-Loop HNC 5W+H Alignment Monitor -> 64-bit Godel-Prime Code Mycelia + Replay Crystallizer.
    """
    started = time.perf_counter()
    raw_prompt = str(prompt or "").strip()
    if not raw_prompt:
        return {"ok": False, "error": "empty_prompt", "orders": 0, "observation_only": True}

    query_llm = llm_query_fn or _default_llm_code_query

    # Stage 1: HNC Field, 5W+H Dream-Box System Schematic, Live Organism Brief & 9-Role Coding Workforce Routing
    brain_route, workforce_roles = _resolve_coding_brain_and_workforce()
    from aureon.intelligence.hnc_feedback_loop import (
        audit_output_against_5wh,
        emit_hnc_feedback_thought,
        expand_prompt_to_system_schematic,
        gather_organism_brief_for_5wh,
        parse_5wh_intent,
    )

    if intent_5wh is None:
        intent_5wh = parse_5wh_intent(raw_prompt)
    if organism_brief is None and getattr(intent_5wh, "needs_live_knowledge", False):
        try:
            organism_brief = gather_organism_brief_for_5wh(intent_5wh, allow_network=allow_otf_network)
        except Exception:
            organism_brief = None
    schematic = expand_prompt_to_system_schematic(
        raw_prompt,
        allow_network=False,
        intent=intent_5wh,
        knowledge_brief=organism_brief or {},
    )
    spec = parse_coding_spec(raw_prompt)
    if intent_5wh.theme_spec and not spec.theme_spec:
        spec.theme_spec = dict(intent_5wh.theme_spec)
    if organism_brief:
        spec.organism_brief = dict(organism_brief)
    _publish_thought(
        "coding_engine.task.started",
        {
            "peer_id": peer_id,
            "mode": spec.mode,
            "problem_family": spec.problem_family,
            "tier": spec.tier,
            "brain_resolved": brain_route.get("resolved"),
            "orders": 0,
            "observation_only": True,
        },
    )

    # Stage 2: Topological Code-Mycelia Recall (0 web calls)
    mycelia_recall = (
        _recall_code_mycelia(spec)
        if spec.mode == "compose_from_memory"
        else {"hit": False, "web_calls": 0, "hop_count": 0, "hits": []}
    )

    # Stage 3: Build Verification Suite (user assertions + domain/OTF property checks)
    primary_hint = (
        spec.class_names[0]
        if spec.class_names
        else (spec.function_names[0] if spec.function_names else spec.problem_family)
    )
    if spec.problem_family in ON_THE_FLY_FAMILIES:
        auto_tests = build_otf_verification_tests(spec, primary_symbol=primary_hint)
    else:
        auto_tests = build_verification_tests_for_spec(spec, primary_symbol=primary_hint)
    if explicit_tests.strip():
        test_suite = (explicit_tests.strip() + "\n" + auto_tests).strip()
    else:
        test_suite = auto_tests.strip()

    # Auto-synthesize domain or multi-input smoke assertions when repairing a file with zero inline tests/doctests
    if spec.mode == "repair_buggy_code" and spec.embedded_code and not test_suite.strip():
        from aureon.intelligence.coding_algorithm_kernels import _classify_problem_family

        inferred_fam, inferred_tier = _classify_problem_family(raw_prompt, spec.function_names, spec.class_names)
        if inferred_fam != "general_python":
            fam_spec = CodingSpec(
                raw_prompt=raw_prompt,
                mode="synthesize_code",
                problem_family=inferred_fam,
                tier=inferred_tier,
                function_names=list(spec.function_names),
                class_names=list(spec.class_names),
                return_annotation=spec.return_annotation,
            )
            test_suite = (
                build_otf_verification_tests(fam_spec, primary_symbol=primary_hint)
                if inferred_fam in ON_THE_FLY_FAMILIES
                else build_verification_tests_for_spec(fam_spec, primary_symbol=primary_hint)
            ).strip()
        if not test_suite:
            smoke_ok_r, smoke_tests_r, _ = _build_general_python_smoke_tests(spec.embedded_code, raw_prompt)
            if smoke_ok_r and smoke_tests_r.strip():
                test_suite = smoke_tests_r.strip()

    # Stage 4: Dual-Layer Neuro-Symbolic Generation + On-The-Fly Expansion + Test Pilot
    llm_draft_meta: Dict[str, Any] = {"called": False, "ok": False, "elapsed_ms": 0}
    otf_spec: Dict[str, Any] = {
        "ok": False,
        "algo_topic": "",
        "stdlib_introspected": [],
        "layer01_sources_used": [],
        "layer01_records": [],
        "code_spec_evidence": "",
    }
    active_knowledge_hat = "coding"
    winning_source = ""
    verified_code = ""
    unified_diff = ""
    summary_text = ""
    security_audit: Dict[str, Any] = {}
    test_pilot: Dict[str, Any] = {}
    repair_meta: Dict[str, Any] | None = None
    primary_symbol = primary_hint

    # 4a0. Fast surgical AST Beam-Search Self-Repair first when repairing embedded buggy code with assertions
    if spec.mode == "repair_buggy_code" and spec.embedded_code and test_suite.strip():
        repair_res = ast_beam_search_self_repair(
            spec.embedded_code,
            test_suite,
            lambda c, t: run_isolated_python_verification(c, t, timeout_s=0.85),
            max_depth=4,
            beam_width=10,
            max_evaluations=96,
            time_budget_s=18.0,
        )
        repair_meta = {
            "depth_used": repair_res["depth_used"],
            "mutations_applied": repair_res["mutations_applied"],
            "candidates_evaluated": repair_res["candidates_evaluated"],
            "before_passed": (repair_res.get("before_report") or {}).get("tests_passed", 0),
            "before_total": (repair_res.get("before_report") or {}).get("tests_total", 0),
        }
        if repair_res["ok"]:
            sec = audit_code_security(repair_res["repaired_code"])
            if sec["ok"]:
                winning_source = "aureon_ast_beam_self_repair"
                verified_code = repair_res["repaired_code"]
                unified_diff = repair_res["unified_diff"]
                security_audit = sec
                test_pilot = repair_res["after_report"]
                summary_text = (
                    "All verification assertions already pass on the target module."
                    if repair_res.get("already_passing")
                    else (
                        f"Diagnosed and repaired {len(repair_res['mutations_applied'])} defect(s) via "
                        f"AST beam search ({', '.join(repair_res['mutations_applied'])}), lifting tests from "
                        f"{repair_meta['before_passed']}/{repair_meta['before_total']} to "
                        f"{test_pilot['tests_passed']}/{test_pilot['tests_total']} without modifying test assertions."
                    )
                )

    # 4a. Layer 1: Direct local Aureon-7B `coding_lora` Knowledge Hat pass
    last_failure_diag = ""
    if not winning_source and not skip_llm_draft:
        draft_budget = 1024 if (
            spec.problem_family.endswith(("_game", "_simulation", "_app"))
            or "class" in raw_prompt.lower()
            or "game" in raw_prompt.lower()
            or "simulat" in raw_prompt.lower()
        ) else 640
        brief_ctx = str((organism_brief or {}).get("grounding_summary") or "").strip()
        schem_line = schematic.expanded_specification
        llm_prompt = (
            f"{raw_prompt}\n\n{schem_line}"
            + (f"\n[AUREON 5W+H ORGANISM BRIEF]\n{brief_ctx[:480]}" if brief_ctx else "")
        )
        llm_res = query_llm(llm_prompt, max_tokens=draft_budget)
        active_knowledge_hat = str(llm_res.get("active_knowledge_hat") or "coding")
        llm_draft_meta = {
            "called": True,
            "ok": bool(llm_res.get("ok")),
            "model": llm_res.get("model", AUREON_7B_MODEL_NAME),
            "active_knowledge_hat": active_knowledge_hat,
            "elapsed_ms": int(llm_res.get("elapsed_ms") or 0),
        }
        cand_code = extract_python_code(str(llm_res.get("text") or ""))
        if cand_code:
            sec = audit_code_security(cand_code)
            if not sec["ok"]:
                last_failure_diag = f"Security AST violations: {sec.get('violations')}"
            else:
                effective_tests = test_suite
                smoke_ok = True
                if not effective_tests.strip() and spec.problem_family == "general_python":
                    smoke_ok, smoke_tests, _smoke_reason = _build_general_python_smoke_tests(cand_code, raw_prompt)
                    if smoke_ok:
                        effective_tests = smoke_tests
                    else:
                        last_failure_diag = f"Static smoke check rejected draft: {_smoke_reason}"
                if smoke_ok:
                    tp = run_isolated_python_verification(cand_code, effective_tests, timeout_s=5.0)
                    if tp["ok"] and tp["tests_total"] > 0:
                        theme_chk = audit_output_against_5wh(
                            intent_5wh,
                            cand_code,
                            mode="aureon_7b_coding_hat_direct",
                            coding_receipt={"security_audit": sec, "test_pilot": tp},
                        )
                        if theme_chk.get("what_theme_ok", True):
                            winning_source = "aureon_7b_coding_hat_direct"
                            verified_code = cand_code.strip() + "\n"
                            security_audit = sec
                            test_pilot = tp
                            summary_text = (
                                "Generated directly by local aureon-7b-v65k (`coding` Knowledge Hat) "
                                "and verified in Aureon's isolated Test Pilot."
                            )
                        else:
                            last_failure_diag = str(theme_chk.get("repair_directive") or "5W+H theme mismatch")
                    else:
                        last_failure_diag = f"Test Pilot failures: {tp.get('failures')}"

    # 4b. Layer 2: On-The-Fly Stdlib Introspection + Live Layer 01 Algorithm Spec Acquisition
    if spec.problem_family in ON_THE_FLY_FAMILIES or spec.mode == "compose_from_memory":
        use_net = bool(allow_otf_network and spec.mode != "compose_from_memory")
        otf_spec = acquire_open_algorithm_spec(raw_prompt, spec.problem_family, allow_network=use_net)
        if not winning_source and not skip_llm_draft:
            ev_parts: List[str] = []
            if otf_spec.get("code_spec_evidence"):
                ev_parts.append(str(otf_spec["code_spec_evidence"]))
            if mycelia_recall.get("hit"):
                for h in (mycelia_recall.get("hits") or [])[:3]:
                    ev_parts.append(f"Recalled Verified Code Simplex ({h.get('title')}): {str(h.get('snippet') or '')[:220]}")
            if ev_parts:
                spec_prompt = (
                    "[CODE_SPEC_EVIDENCE]\n" + "\n".join(ev_parts) + "\n[/CODE_SPEC_EVIDENCE]\n\n"
                    f"{raw_prompt}\n"
                    "Return a clean, working Python implementation inside a fenced ```python``` block."
                )
                llm_spec_res = query_llm(spec_prompt, max_tokens=460)
                llm_draft_meta["otf_spec_pass_called"] = True
                llm_draft_meta["otf_spec_elapsed_ms"] = int(llm_spec_res.get("elapsed_ms") or 0)
                cand_spec_code = extract_python_code(str(llm_spec_res.get("text") or ""))
                if cand_spec_code:
                    sec = audit_code_security(cand_spec_code)
                    if sec["ok"]:
                        tp = run_isolated_python_verification(cand_spec_code, test_suite, timeout_s=5.0)
                        if tp["ok"] and tp["tests_total"] > 0:
                            winning_source = "aureon_7b_coding_hat_with_otf_spec"
                            verified_code = cand_spec_code.strip() + "\n"
                            security_audit = sec
                            test_pilot = tp
                            summary_text = (
                                "Synthesized by local aureon-7b-v65k (`coding` Knowledge Hat) grounded by "
                                "live Layer 01 algorithm specs & Python stdlib introspection, verified in Test Pilot."
                            )
    elif spec.mode == "repair_buggy_code":
        otf_spec["stdlib_introspected"] = introspect_stdlib_for_prompt(raw_prompt)
        otf_spec["ok"] = bool(otf_spec["stdlib_introspected"])

    # 4c. Multi-Bug AST Beam-Search Self-Repair fallback lane (if not already run in 4a0)
    if not winning_source and repair_meta is None and spec.mode == "repair_buggy_code" and spec.embedded_code:
        repair_tests = test_suite
        repair_res = ast_beam_search_self_repair(
            spec.embedded_code,
            repair_tests,
            lambda c, t: run_isolated_python_verification(c, t, timeout_s=0.85),
            max_depth=4,
            beam_width=10,
            max_evaluations=96,
            time_budget_s=18.0,
        )
        repair_meta = {
            "depth_used": repair_res["depth_used"],
            "mutations_applied": repair_res["mutations_applied"],
            "candidates_evaluated": repair_res["candidates_evaluated"],
            "before_passed": (repair_res.get("before_report") or {}).get("tests_passed", 0),
            "before_total": (repair_res.get("before_report") or {}).get("tests_total", 0),
        }
        if repair_res["ok"]:
            sec = audit_code_security(repair_res["repaired_code"])
            if sec["ok"]:
                winning_source = "aureon_ast_beam_self_repair"
                verified_code = repair_res["repaired_code"]
                unified_diff = repair_res["unified_diff"]
                security_audit = sec
                test_pilot = repair_res["after_report"]
                summary_text = (
                    f"Diagnosed and repaired {len(repair_res['mutations_applied'])} defect(s) via "
                    f"AST beam search ({', '.join(repair_res['mutations_applied'])}), lifting tests from "
                    f"{repair_meta['before_passed']}/{repair_meta['before_total']} to "
                    f"{test_pilot['tests_passed']}/{test_pilot['tests_total']} without modifying test assertions."
                )

    # 4d. On-The-Fly Compositional Expander (unseen domains) -> Parametric AST Synthesizer
    if not winning_source and spec.problem_family in ON_THE_FLY_FAMILIES:
        otf_synth = synthesize_on_the_fly_expansion(spec)
        if otf_synth is not None:
            cand_code = otf_synth["code"]
            primary_symbol = otf_synth["primary_symbol"]
            if not explicit_tests.strip():
                test_suite = build_otf_verification_tests(spec, primary_symbol=primary_symbol)
            sec = audit_code_security(cand_code)
            tp = run_isolated_python_verification(cand_code, test_suite, timeout_s=6.0) if sec["ok"] else {
                "ok": False,
                "syntax_ok": sec["syntax_ok"],
                "tests_passed": 0,
                "tests_total": 0,
                "failures": sec["violations"],
                "elapsed_ms": 0,
            }
            if sec["ok"] and tp["ok"]:
                winning_source = "aureon_otf_compositional_expander"
                verified_code = cand_code
                security_audit = sec
                test_pilot = tp
                summary_text = otf_synth["summary"]

    if not winning_source:
        synth = synthesize_parametric_solution(spec)
        if synth is not None:
            cand_code = synth["code"]
            primary_symbol = synth["primary_symbol"]
            if not explicit_tests.strip():
                test_suite = build_verification_tests_for_spec(spec, primary_symbol=primary_symbol)
            sec = audit_code_security(cand_code)
            tp = run_isolated_python_verification(cand_code, test_suite, timeout_s=6.0) if sec["ok"] else {
                "ok": False,
                "syntax_ok": sec["syntax_ok"],
                "tests_passed": 0,
                "tests_total": 0,
                "failures": sec["violations"],
                "elapsed_ms": 0,
            }
            if sec["ok"] and tp["ok"]:
                winning_source = "aureon_unified_code_architect"
                verified_code = cand_code
                security_audit = sec
                test_pilot = tp
                summary_text = synth["summary"]

    # 4e. Closed-loop traceback-guided retry on local 7B if open-ended general Python task
    if not winning_source and not skip_llm_draft:
        diag_note = f"\nPrevious attempt failed verification with: {last_failure_diag[:320]}\nFix that exact issue.\n" if last_failure_diag else "\n"
        retry_prompt = (
            f"{raw_prompt}{diag_note}\n"
            "Return ONLY a single syntactically valid Python code block (` ```python ... ``` `) "
            "using only Python standard library modules."
        )
        llm_retry = query_llm(retry_prompt, max_tokens=960)
        cand_retry = extract_python_code(str(llm_retry.get("text") or ""))
        if cand_retry:
            sec = audit_code_security(cand_retry)
            eff_tests = test_suite
            smoke_ok = True
            if not eff_tests.strip():
                smoke_ok, eff_tests, _ = _build_general_python_smoke_tests(cand_retry, raw_prompt)
            tp = (
                run_isolated_python_verification(cand_retry, eff_tests, timeout_s=5.0)
                if (sec["ok"] and smoke_ok)
                else {
                    "ok": False,
                    "syntax_ok": sec["syntax_ok"],
                    "tests_passed": 0,
                    "tests_total": 0,
                    "failures": sec["violations"] or ["unverified_stub_rejected"],
                    "elapsed_ms": 0,
                }
            )
            if sec["ok"] and smoke_ok and tp["ok"]:
                winning_source = "aureon_7b_retry"
                verified_code = cand_retry.strip() + "\n"
                security_audit = sec
                test_pilot = tp
                summary_text = "Synthesized by local aureon-7b-v65k after traceback-guided retry."

    # 4f. Open-ended interactive simulation fallback grounded in live OrganismKnowledgeBrief
    if (
        not winning_source
        and spec.problem_family == "general_python"
        and getattr(intent_5wh, "what_intent_kind", "") in ("build_interactive_simulation", "build_interactive_app", "build_code_or_algorithm")
        and (
            getattr(intent_5wh, "needs_gui_window", False)
            or re.match(r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+|i\s+want\s+you\s+to\s+)?(?:code|program)\s+(?:me|us)\b", raw_prompt, re.I)
        )
    ):
        dyn_spec = CodingSpec(
            raw_prompt=raw_prompt,
            mode="synthesize_code",
            problem_family="dynamic_interactive_simulation",
            tier=3,
            class_names=list(spec.class_names),
            organism_brief=dict(organism_brief or {"subject": getattr(intent_5wh, "what_subject", "")}),
        )
        dyn_synth = synthesize_parametric_solution(dyn_spec)
        if dyn_synth is not None:
            cand_dyn = dyn_synth["code"]
            sym_dyn = dyn_synth["primary_symbol"]
            ts_dyn = build_verification_tests_for_spec(dyn_spec, primary_symbol=sym_dyn)
            sec_dyn = audit_code_security(cand_dyn)
            tp_dyn = run_isolated_python_verification(cand_dyn, ts_dyn, timeout_s=6.0) if sec_dyn["ok"] else {"ok": False}
            if sec_dyn.get("ok") and tp_dyn.get("ok"):
                winning_source = "aureon_5wh_dynamic_simulation_architect"
                verified_code = cand_dyn
                primary_symbol = sym_dyn
                security_audit = sec_dyn
                test_pilot = tp_dyn
                summary_text = dyn_synth["summary"]

    ok = bool(verified_code and security_audit.get("ok") and test_pilot.get("ok"))

    # Stage 4g: Anti-Clone Creation Memory Search & Structural Diversification
    # Searches prior creations in session history, `state/apps/`, and `state/creation_registry.jsonl`
    # so repeated creation requests NEVER return a carbon copy of past code!
    novelty_audit: Dict[str, Any] = {}
    if ok and verified_code and spec.mode != "repair_buggy_code":
        try:
            from aureon.intelligence.creation_novelty_guard import (
                diversify_python_code,
                plan_unique_creation,
                record_creation,
                verify_not_carbon_copy,
            )

            base_py_slug = re.sub(r"[^a-z0-9_]+", "_", (primary_symbol or spec.problem_family or "python_app").lower()).strip("_") or "python_app"
            py_plan = plan_unique_creation(
                kind="python_code",
                base_slug=base_py_slug,
                theme=str(getattr(intent_5wh, "what_theme", "") or ""),
                genre=str(spec.problem_family or ""),
                primary_symbol=primary_symbol,
                prior_turns=prior_turns,
                registry_path=registry_path,
            )
            nov = verify_not_carbon_copy(
                verified_code,
                py_plan["priors"],
                lang="python",
                edition=int(py_plan["edition"]),
                variant_id="v1_original",
                unique_slug=str(py_plan["unique_slug"]),
            )
            if nov.is_carbon_copy:
                ed_num = max(2, int(py_plan["edition"]))
                div_tests = test_suite or build_verification_tests_for_spec(spec, primary_symbol=primary_symbol)
                for attempt_idx in (1, 2):
                    div_code, div_muts = diversify_python_code(
                        verified_code,
                        problem_family=spec.problem_family,
                        primary_symbol=primary_symbol,
                        edition=ed_num,
                        variant_seed=int(py_plan["variant_seed"]) + len(py_plan["priors"]) * 997,
                        prompt=raw_prompt,
                        attempt=attempt_idx,
                    )
                    sec_div = audit_code_security(div_code)
                    tp_div = run_isolated_python_verification(div_code, div_tests, timeout_s=6.0) if sec_div["ok"] else {"ok": False}
                    if sec_div.get("ok") and tp_div.get("ok"):
                        verified_code = div_code
                        security_audit = sec_div
                        test_pilot = tp_div
                        nov = verify_not_carbon_copy(
                            verified_code,
                            py_plan["priors"],
                            lang="python",
                            edition=ed_num,
                            variant_id=f"py_edition_v{ed_num}_a{attempt_idx}",
                            unique_slug=str(py_plan["unique_slug"]),
                            mutations_applied=div_muts,
                        )
                        if not nov.is_carbon_copy:
                            break
                summary_text = (
                    f"{summary_text} (Edition v{ed_num} — searched {nov.prior_creations_searched} prior creation(s) "
                    f"and diversified mechanics/palette/seed so it is not a carbon copy; similarity={round(nov.max_similarity * 100, 1)}%.)"
                ).strip()
            novelty_audit = nov.to_dict()
            record_creation(
                kind="python_code",
                slug=str(py_plan["unique_slug"]),
                title=primary_symbol or spec.problem_family,
                code=verified_code,
                prompt=raw_prompt,
                theme=str(getattr(intent_5wh, "what_theme", "") or ""),
                genre=str(spec.problem_family or ""),
                primary_symbol=primary_symbol,
                edition=int(nov.edition),
                variant_id=str(nov.variant_id),
                artifact_path=f"state/apps/{py_plan['unique_slug']}.py",
                lang="python",
                registry_path=registry_path,
            )
        except Exception:
            novelty_audit = {}

    # Closed-loop HNC 5W+H alignment monitor & auto-repair if theme mismatched
    fb_iters = 1
    fb_repairs: List[str] = []
    fb_audit = audit_output_against_5wh(
        intent_5wh,
        verified_code,
        mode=winning_source or "coding_engine",
        coding_receipt={"security_audit": security_audit, "test_pilot": test_pilot},
        novelty_receipt=novelty_audit or None,
    )
    if ok and not fb_audit.get("what_theme_ok", True) and intent_5wh.theme_spec:
        fb_repairs.append(str(fb_audit.get("repair_directive") or "theme_realign"))
        spec.theme_spec = dict(intent_5wh.theme_spec)
        synth_fix = synthesize_parametric_solution(spec)
        if synth_fix is not None:
            cand_fix = synth_fix["code"]
            sym_fix = synth_fix["primary_symbol"]
            ts_fix = build_verification_tests_for_spec(spec, primary_symbol=sym_fix)
            sec_fix = audit_code_security(cand_fix)
            tp_fix = run_isolated_python_verification(cand_fix, ts_fix, timeout_s=6.0) if sec_fix["ok"] else {"ok": False}
            if sec_fix.get("ok") and tp_fix.get("ok"):
                verified_code = cand_fix
                primary_symbol = sym_fix
                security_audit = sec_fix
                test_pilot = tp_fix
                summary_text = synth_fix["summary"]
                winning_source = "aureon_hnc_feedback_resynthesized"
                fb_iters = 2
                fb_audit = audit_output_against_5wh(
                    intent_5wh,
                    verified_code,
                    mode=winning_source,
                    coding_receipt={"security_audit": security_audit, "test_pilot": test_pilot},
                )
    hnc_feedback = emit_hnc_feedback_thought(
        intent_5wh,
        fb_audit,
        iterations=fb_iters,
        repairs_triggered=fb_repairs,
        knowledge_brief=organism_brief,
        schematic=schematic,
    )
    code_sha = hashlib.sha256(verified_code.encode("utf-8")).hexdigest()[:16] if verified_code else ""

    # Stage 5: Organism Persistence, SafeCodeControl, ContractStack, Godel-Prime Mycelia & Replay Crystallization
    governance_receipts: Dict[str, Any] = {}
    mycelia_fold: Dict[str, Any] = {"ok": False}
    replay_receipt: Dict[str, Any] = {"ok": False, "added": False, "total_replay_rows": count_on_the_fly_replay_rows()}
    if ok:
        governance_receipts = _record_safe_code_and_contract(
            primary_symbol=primary_symbol,
            problem_family=spec.problem_family,
            tier=spec.tier,
            code_sha=code_sha,
            unified_diff=unified_diff,
            tests_passed=int(test_pilot.get("tests_passed") or 0),
            tests_total=int(test_pilot.get("tests_total") or 0),
        )
        mycelia_fold = _fold_verified_code_into_mycelia(
            primary_symbol=primary_symbol,
            problem_family=spec.problem_family,
            tier=spec.tier,
            code=verified_code,
            summary=summary_text,
            tests_passed=int(test_pilot.get("tests_passed") or 0),
            tests_total=int(test_pilot.get("tests_total") or 0),
            winning_source=winning_source,
        )
        replay_receipt = crystallize_to_on_the_fly_replay(
            prompt=raw_prompt,
            code=verified_code,
            summary=summary_text,
            problem_family=spec.problem_family,
            code_sha256=code_sha,
            godel_id=mycelia_fold.get("godel_id"),
            tests_passed=int(test_pilot.get("tests_passed") or 0),
            tests_total=int(test_pilot.get("tests_total") or 0),
        )
        _publish_thought(
            "coding_engine.task.verified",
            {
                "peer_id": peer_id,
                "primary_symbol": primary_symbol,
                "problem_family": spec.problem_family,
                "tier": spec.tier,
                "winning_source": winning_source,
                "active_knowledge_hat": active_knowledge_hat,
                "code_sha256": code_sha,
                "tests_passed": test_pilot.get("tests_passed", 0),
                "tests_total": test_pilot.get("tests_total", 0),
                "godel_id": mycelia_fold.get("godel_id"),
                "replay_rows": replay_receipt.get("total_replay_rows"),
                "orders": 0,
                "observation_only": True,
            },
        )

    on_the_fly_expansion = {
        "is_unseen_otf_family": spec.problem_family in ON_THE_FLY_FAMILIES,
        "algo_topic": otf_spec.get("algo_topic", ""),
        "stdlib_introspected": otf_spec.get("stdlib_introspected", []),
        "layer01_sources_used": otf_spec.get("layer01_sources_used", []),
        "layer01_records": otf_spec.get("layer01_records", []),
        "replay_crystallization": replay_receipt,
    }

    # Stage 6: Compose Grounded Reply with Verified Python Code Block & Receipt Footer
    reply_parts: List[str] = []
    if verified_code:
        reply_parts.append(f"```python\n{verified_code.rstrip()}\n```")
    else:
        reply_parts.append(
            "I couldn't verify a working Python solution for that request in the sandbox, so I'm not showing unverified code. "
            "Give me the function signature and an example input/output (e.g. `assert my_fn(...) == ...`) and I'll synthesize and verify it cleanly."
        )
    if unified_diff.strip():
        reply_parts.append(f"```diff\n{unified_diff.rstrip()}\n```")
    if summary_text:
        reply_parts.append(summary_text)
    if spec.problem_family.endswith("_game") and verified_code:
        save_name = f"{spec.problem_family}.py"
        reply_parts.append(
            f"How to play in a window: reply `run the game in a new window` (or type `/play` in chat) to launch the "
            f"interactive desktop arcade window immediately, or run `aureon code \"{raw_prompt}\" -o {save_name}` "
            f"and `python {save_name}`."
        )
    if (
        ok
        and verified_code
        and re.search(
            r"\b(?:and\s+)?(?:run|open|launch|play|start)\s+(?:it|the\s+game|this|that)?\s*in\s+a\s+(?:new\s+)?window\b",
            raw_prompt,
            re.I,
        )
    ):
        try:
            from aureon.intelligence.human_essentials import launch_verified_python_window

            launch_rec = launch_verified_python_window(
                verified_code,
                user_request=raw_prompt,
                slug_hint=primary_symbol or spec.problem_family,
            )
            if launch_rec.get("ok") and launch_rec.get("summary"):
                reply_parts.append(str(launch_rec["summary"]))
        except Exception:
            pass
    if mycelia_recall.get("hit"):
        recalled_titles = [str(h.get("title") or "") for h in (mycelia_recall.get("hits") or [])[:3]]
        reply_parts.append(
            f"Recalled {mycelia_recall['hop_count']} verified code simplex(es) from 64-bit Godel-Prime Mycelia "
            f"(0 web calls): {', '.join(recalled_titles)}."
        )
    if otf_spec.get("layer01_records"):
        l01_urls = [str(r.get("pinned_url") or "") for r in otf_spec["layer01_records"][:2] if r.get("pinned_url")]
        if l01_urls:
            reply_parts.append(f"On-the-fly Layer 01 algorithm spec streamed from: {', '.join(l01_urls)}.")
    gid_str = str(mycelia_fold.get("godel_id") or "n/a")
    route_short = str(brain_route.get("routing_receipt_id") or "local")[:32]
    nov_tag = ""
    if novelty_audit:
        nov_tag = (
            f" | Novelty: {'UNIQUE' if novelty_audit.get('ok') else 'CLONE_GUARD'} "
            f"ed.v{novelty_audit.get('edition', 1)} "
            f"(searched={novelty_audit.get('prior_creations_searched', 0)}, "
            f"max_sim={round(float(novelty_audit.get('max_similarity') or 0.0) * 100.0, 1)}%)"
        )
    reply_parts.append(
        f"[Verified by Aureon Test Pilot: {test_pilot.get('tests_passed', 0)}/{test_pilot.get('tests_total', 0)} "
        f"assertions passed in {test_pilot.get('elapsed_ms', 0)}ms | Security AST: "
        f"{'PASS' if security_audit.get('ok') else 'HOLD'} | Engine: {winning_source or 'none'} | "
        f"Hat: {active_knowledge_hat} | HNC Route: {route_short} | Godel Simplex: g={gid_str} | "
        f"Replay Ledger: {replay_receipt.get('total_replay_rows', 0)} rows{nov_tag}]"
    )

    total_ms = int((time.perf_counter() - started) * 1000)
    return {
        "ok": ok,
        "mode": spec.mode,
        "problem_family": spec.problem_family,
        "tier": spec.tier,
        "primary_symbol": primary_symbol,
        "winning_source": winning_source,
        "active_knowledge_hat": active_knowledge_hat,
        "code_sha256": code_sha,
        "verified_code": verified_code,
        "unified_diff": unified_diff,
        "summary": summary_text,
        "reply": "\n\n".join(reply_parts),
        "security_audit": security_audit,
        "test_pilot": test_pilot,
        "novelty_audit": novelty_audit,
        "repair_meta": repair_meta,
        "llm_draft": llm_draft_meta,
        "on_the_fly_expansion": on_the_fly_expansion,
        "brain_route": brain_route,
        "workforce_roles": workforce_roles,
        "governance_receipts": governance_receipts,
        "mycelia_recall": mycelia_recall,
        "mycelia_fold": mycelia_fold,
        "hnc_feedback": hnc_feedback,
        "elapsed_ms": total_ms,
        "orders": 0,
        "observation_only": True,
        "borrowed_model_fallback": False,
    }


def coding_system_status() -> Dict[str, Any]:
    """Return unified status across all integrated Aureon-OS coding organs, Knowledge Hats, and OTF Expander."""
    brain_route, workforce_roles = _resolve_coding_brain_and_workforce()
    skill_count = 0
    try:
        from aureon.code_architect.skill_library import get_skill_library

        skill_count = len(get_skill_library())
    except Exception:
        pass

    code_simplices = 0
    total_simplices = 0
    try:
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        lwm = get_live_topological_world_memory()
        st = lwm.stats()
        total_simplices = int(st.get("active_simplices") or 0)
        code_simplices = sum(
            1
            for rec in getattr(lwm, "records_by_godel", {}).values()
            if str(rec.get("source") or "") == "aureon_verified_code_mycelia"
        )
    except Exception:
        pass

    safe_code_ok = False
    try:
        from aureon.autonomous.aureon_safe_code_control import SafeCodeControl

        ctl = SafeCodeControl(state_path=REPO_ROOT / "state" / "safe_code_control_state.json")
        safe_code_ok = ctl is not None
    except Exception:
        pass

    code_integrator_ok = False
    try:
        from aureon.core.aureon_code_integrator import get_code_integrator

        code_integrator_ok = get_code_integrator() is not None
    except Exception:
        pass

    knowledge_hats: List[str] = []
    coding_hat_loaded = False
    try:
        readyz_url = os.environ.get("AUREON_OWN_LLM_BASE_URL", "http://127.0.0.1:11435/v1").rstrip("/")
        if readyz_url.endswith("/v1"):
            readyz_url = readyz_url[:-3]
        r = requests.get(f"{readyz_url}/readyz", timeout=1.5)
        if r.status_code == 200:
            rj = r.json()
            knowledge_hats = list(rj.get("knowledge_hats") or [])
            coding_hat_loaded = "coding" in knowledge_hats
    except Exception:
        pass

    replay_rows = count_on_the_fly_replay_rows()

    return {
        "ok": True,
        "schema": "aureon.unified_coding_engine.v1",
        "expansion_version": "v2_internal_hat_and_otf",
        "own_model_brain": brain_route,
        "knowledge_hats": knowledge_hats,
        "coding_hat_loaded": coding_hat_loaded,
        "workforce_roles_count": len(workforce_roles),
        "workforce_roles": workforce_roles,
        "organs": {
            "own_model_resolver": bool(brain_route.get("resolved")),
            "internal_coding_workforce": len(workforce_roles) >= 9,
            "code_architect_skill_library": skill_count > 0,
            "skill_library_count": skill_count,
            "safe_code_control": safe_code_ok,
            "code_integrator": code_integrator_ok,
            "ast_beam_self_repair": True,
            "isolated_subprocess_test_pilot": True,
            "godel_prime_code_mycelia": True,
            "on_the_fly_expander": True,
            "internal_coding_lora_hat": coding_hat_loaded,
        },
        "code_mycelia_simplices": code_simplices,
        "total_mycelia_simplices": total_simplices,
        "on_the_fly_replay_rows": replay_rows,
        "on_the_fly_families_count": len(ON_THE_FLY_FAMILIES),
        "orders": 0,
        "observation_only": True,
        "borrowed_model_fallback": False,
    }


__all__ = [
    "audit_code_security",
    "coding_system_status",
    "is_unified_coding_prompt",
    "run_isolated_python_verification",
    "run_unified_coding_engine",
]
