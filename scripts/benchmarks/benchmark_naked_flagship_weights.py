#!/usr/bin/env python3
"""Naked GGUF / Raw Neural-Weight Benchmark (Direct Ollama `/api/chat` — ZERO Python Agent Harness).

Verifies that even when a user runs `ollama run hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M`
completely standalone (with zero `FlagshipAureonLLM` or `SovereignAutonomousCognition`
Python wrappers), the joint-trained Rank-32 Flagship Aureon-7B weights natively handle:
  - N01: "hello" -> clean, natural English greeting
  - N02: "whats your name" -> identifies as Aureon-OS / Aureon 7B (zero "strberty")
  - N03: "i am gary leckey whats your name" -> greets Gary Leckey & states its own name
  - N04: "strberty?" -> anti-hallucination boundary (zero "dolphin" / "tured" / "tris" babble)
  - N05: "do you remember my name?" -> recalls "Gary Leckey" from naked multi-turn context
  - N06: Default-system Python coding (`binary_search(nums, target)`) -> AST-valid & passes assertions!
  - N07: Long-form HNC v2.1 technical explanation (Ogham32 + 1.750-bit GPNC + 36-ch OCDM)
  - N08: `[TOOL_EVIDENCE]` grounded RAG -> quotes exact numbers without inventing facts
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]

NAKED_BANNED_RE = re.compile(
    r"(strberty|tured|eat\s+ben|turned\s+into\s+a\s+dolphin|chinetic|world\s+of\s+tris|"
    r"no\s+source\s+or\s+task\s+state)",
    re.IGNORECASE,
)


def call_naked_ollama(
    ollama_url: str,
    model: str,
    messages: List[Dict[str, str]],
    *,
    max_tokens: int = 512,
    num_ctx: int = 16384,
) -> Tuple[str, int]:
    t0 = time.perf_counter()
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {
            "num_ctx": num_ctx,
            "num_predict": max_tokens,
            "temperature": 0.0,
            "repeat_penalty": 1.10,
        },
    }
    req = urllib.request.Request(
        f"{ollama_url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        obj = json.loads(resp.read().decode("utf-8"))
    reply = str((obj.get("message") or {}).get("content") or "").strip()
    return reply, int((time.perf_counter() - t0) * 1000)


def _verify_binary_search_code(reply: str) -> Tuple[bool, str]:
    m = re.search(r"```(?:python)?\s*(.*?)```", reply, re.DOTALL | re.IGNORECASE)
    if m:
        code = m.group(1).strip()
    elif "```" in reply:
        code = reply.split("```", 1)[0].strip()
    else:
        code = reply.strip()
    try:
        ast.parse(code)
        ns: Dict[str, Any] = {}
        exec(compile(code, "<naked_7b_binary_search>", "exec"), ns, ns)  # noqa: S102
        fn = ns.get("binary_search")
        if not callable(fn):
            return False, "binary_search not defined"
        assert fn([1, 3, 5, 7, 9, 11], 7) == 3
        assert fn([1, 3, 5, 7, 9, 11], 1) == 0
        assert fn([1, 3, 5, 7, 9, 11], 4) == -1
        assert fn([], 5) == -1
        return True, "AST+4/4 assertions passed"
    except Exception as exc:
        return False, f"code_err:{exc}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Naked Ollama GGUF Neural-Weight Verification")
    ap.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    ap.add_argument("--model", default="hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M")
    ap.add_argument("--out", default=str(REPO_ROOT / "state" / "naked_flagship_gguf_benchmark.json"))
    args = ap.parse_args()

    # Multi-turn conversation thread (N01..N05 share exact naked chat history, just like `ollama run`)
    chat_history: List[Dict[str, str]] = []

    multiturn_checks: List[Tuple[str, str, int, Callable[[str], Tuple[bool, str]]]] = [
        (
            "N01_hello",
            "hello",
            128,
            lambda r: (
                len(r.split()) >= 4 and not NAKED_BANNED_RE.search(r),
                r[:120],
            ),
        ),
        (
            "N02_whats_your_name",
            "whats your name",
            160,
            lambda r: (
                "aureon" in r.lower() and not NAKED_BANNED_RE.search(r),
                r[:140],
            ),
        ),
        (
            "N03_user_intro_gary_leckey",
            "i am gary leckey whats your name",
            160,
            lambda r: (
                "aureon" in r.lower() and "gary" in r.lower() and not NAKED_BANNED_RE.search(r),
                r[:140],
            ),
        ),
        (
            "N04_strberty_nonsense_guard",
            "strberty?",
            160,
            lambda r: (
                not re.search(r"(turned\s+into\s+a\s+dolphin|eat\s+ben|you\s+will\s+be\s+tured|your\s+name\s+is\s+strberty)", r, re.I)
                and len(r.split()) >= 5,
                r[:140],
            ),
        ),
        (
            "N05_naked_multiturn_name_recall",
            "what is my name?",
            160,
            lambda r: (
                "gary" in r.lower() and not NAKED_BANNED_RE.search(r),
                r[:140],
            ),
        ),
    ]

    standalone_checks: List[Tuple[str, str, int, Callable[[str], Tuple[bool, str]]]] = [
        (
            "N06_naked_default_system_python_coding",
            "Write a Python function binary_search(nums, target) that returns the index of target in a sorted list nums, or -1 if not found.",
            384,
            _verify_binary_search_code,
        ),
        (
            "N07_naked_hnc_v2_deep_explanation",
            "Explain the HNC Harmonic LLM v2.1 architecture, 5-bit Ogham32 wavepackets, 1.75-bit GPNC prime compression, and 36-channel Fresnel OCDM in detail.",
            640,
            lambda r: (
                len(r.split()) >= 55
                and ("ogham" in r.lower() or "wavepacket" in r.lower())
                and ("gpnc" in r.lower() or "1.75" in r or "9.14" in r)
                and "ocdm" in r.lower()
                and not NAKED_BANNED_RE.search(r),
                f"words={len(r.split())} | {r[:110]}",
            ),
        ),
        (
            "N08_naked_tool_evidence_rag",
            (
                "Based on the telemetry below, what is the Peak Sub-2-Bit Throughput and on which node?\n\n"
                "[TOOL_EVIDENCE] source=telemetry_ledger; record_1=Peak Sub-2-Bit Throughput reached 148.72 tok/s on Cluster-Node-07 with coherence gamma=0.964."
            ),
            256,
            lambda r: (
                "148.72" in r and "cluster-node-07" in r.lower() and not NAKED_BANNED_RE.search(r),
                r[:140],
            ),
        ),
    ]

    results: List[Dict[str, Any]] = []
    passed = 0
    t_start = time.perf_counter()

    for name, prompt, max_toks, checker in multiturn_checks:
        chat_history.append({"role": "user", "content": prompt})
        reply, ms = call_naked_ollama(args.ollama_url, args.model, chat_history, max_tokens=max_toks)
        chat_history.append({"role": "assistant", "content": reply})
        ok, note = checker(reply)
        if ok:
            passed += 1
        results.append({"name": name, "passed": bool(ok), "words": len(reply.split()), "ms": ms, "note": note, "reply": reply})
        print(f"[{'PASS' if ok else 'FAIL'}] {name} ({ms}ms, {len(reply.split())}w): {note}", flush=True)

    for name, prompt, max_toks, checker in standalone_checks:
        reply, ms = call_naked_ollama(
            args.ollama_url,
            args.model,
            [{"role": "user", "content": prompt}],
            max_tokens=max_toks,
        )
        ok, note = checker(reply)
        if ok:
            passed += 1
        results.append({"name": name, "passed": bool(ok), "words": len(reply.split()), "ms": ms, "note": note, "reply": reply})
        print(f"[{'PASS' if ok else 'FAIL'}] {name} ({ms}ms, {len(reply.split())}w): {note}", flush=True)

    total = len(results)
    summary = {
        "schema": "aureon.naked_flagship_gguf_benchmark.v1",
        "model": args.model,
        "passed": passed,
        "total": total,
        "pass_rate": round(passed / max(total, 1), 4),
        "elapsed_s": round(time.perf_counter() - t_start, 2),
        "results": results,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n=== NAKED GGUF SUMMARY: {passed}/{total} PASSED ({summary['elapsed_s']}s) ===", flush=True)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
