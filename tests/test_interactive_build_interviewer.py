"""End-to-End Multi-Turn Test Suite for Aureon's Interactive Build Interviewer.

Verifies that a non-technical human starting from a simple prompt ("make me an app for my gym",
"build me a game", "I need a website for my bakery") gets guided back-and-forth questions,
sees a complete 7-Layer System Schematic, can refine features, and on confirmation triggers
Aureon's Swarm Forge + real local native binary compilation — while detailed prompts still
build immediately with zero friction.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.interactive_build_interviewer import (
    clear_interview,
    should_start_build_interview,
)


def _safe_cleanup_app_dir(raw_path: str) -> None:
    if not raw_path:
        return
    apps_base = Path("state/apps").resolve()
    p = Path(raw_path)
    resolved = p.resolve() if p.is_absolute() else (Path.cwd() / p).resolve()
    if resolved != apps_base and str(resolved).startswith(str(apps_base)) and resolved.is_dir():
        shutil.rmtree(resolved, ignore_errors=True)


def test_simple_vs_detailed_prompt_classification() -> None:
    # Simple / underspecified prompts -> trigger Guided Build Interview!
    for simple in (
        "build me a game",
        "make me an app",
        "make me an app for my gym",
        "I need a website for my bakery",
        "help me build a business system",
        "build me a software system",
    ):
        assert should_start_build_interview(simple) is True, f"Expected interview for: {simple}"

    # Detailed power-user / existing regression prompts -> build directly with ZERO interruption!
    for detailed in (
        "build me a full CRM system as an app on my computer with Python, Rust, and Vite dashboard",
        "i want you to make me a cowboy shooter game that i can play",
        "build me a startup website for Aureon Quantum Labs",
        "build me a fast KB telemetry service using Rust, C++ and Go and compile the native binaries",
        "build me a 10MB polyglot castle siege tower defense game using Rust, C++, CUDA",
        "build me a game just build it",
        "what is 446 * 19 + 123?",
        "run a full system wide coding audit across aureon os",
    ):
        assert should_start_build_interview(detailed) is False, f"Should NOT hijack detailed/non-build prompt: {detailed}"


def test_gym_app_guided_interview_tweak_and_compiled_build(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    peer = "test_iv_gym"
    clear_interview(peer)
    created_dir = ""
    try:
        # Turn 1: Simple non-technical prompt
        hist: list[dict[str, str]] = [{"role": "user", "content": "make me an app for my gym"}]
        r1 = llm.complete(hist, peer_id=peer)
        assert r1["ok"] is True
        assert r1["mode"] == "interactive_build_interview_q1"
        assert "gym" in r1["reply"].lower()
        assert "1." in r1["reply"] and "2." in r1["reply"]

        # Turn 2: Rich plain-English answer -> produces full 7-Layer System Schematic!
        hist.append({"role": "assistant", "content": r1["reply"]})
        hist.append({"role": "user", "content": "Called Belfast Iron Gym — member directory, class bookings, and invoices. 2D, dark neon, 3A lightweight"})
        r2 = llm.complete(hist, peer_id=peer)
        assert r2["ok"] is True
        assert r2["mode"] == "interactive_build_interview_schematic"
        assert "Master Build Schematic" in r2["reply"]
        assert "7-Layer Architecture Blueprint" in r2["reply"]
        assert "Belfast Iron Gym" in r2["reply"]

        # Turn 3: User tweaks the schematic before building
        hist.append({"role": "assistant", "content": r2["reply"]})
        hist.append({"role": "user", "content": "also add a Kanban board and CSV export"})
        r3 = llm.complete(hist, peer_id=peer)
        assert r3["ok"] is True
        assert r3["mode"] == "interactive_build_interview_schematic"
        assert "Updated your schematic" in r3["reply"]
        assert "Kanban" in r3["reply"]

        # Turn 4: User confirms -> Aureon synthesizes full system & compiles real native binaries!
        hist.append({"role": "assistant", "content": r3["reply"]})
        hist.append({"role": "user", "content": "yes, build it"})
        r4 = llm.complete(hist, peer_id=peer)
        created_dir = str(((r4.get("build_receipt") or {}).get("project_dir")) or "")
        assert r4["ok"] is True
        assert r4["mode"] == "interactive_build_interview_completed"
        assert created_dir
        bins = r4.get("native_binaries") or []
        if shutil.which("cargo") and shutil.which("g++") and shutil.which("go"):
            assert len(bins) >= 3 and all(b.get("ok") for b in bins)
    finally:
        clear_interview(peer)
        _safe_cleanup_app_dir(created_dir)


def test_game_2round_followup_and_cancel_and_pivot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)

    # 1. Game interview with a short answer -> triggers focused Round-2 follow-up -> Schematic -> Compiled Build
    peer_g = "test_iv_game"
    clear_interview(peer_g)
    created_game = ""
    try:
        h = [{"role": "user", "content": "build me a game"}]
        g1 = llm.complete(h, peer_id=peer_g)
        assert g1["mode"] == "interactive_build_interview_q1"

        h.extend([{"role": "assistant", "content": g1["reply"]}, {"role": "user", "content": "1D"}])
        g2 = llm.complete(h, peer_id=peer_g)
        assert g2["mode"] == "interactive_build_interview_q2"
        assert "Follow-Up" in g2["reply"]

        h.extend([{"role": "assistant", "content": g2["reply"]}, {"role": "user", "content": "boss fights, nitro boost, quick arcade"}])
        g3 = llm.complete(h, peer_id=peer_g)
        assert g3["mode"] == "interactive_build_interview_schematic"
        assert "nitro" in g3["reply"].lower() and "boss" in g3["reply"].lower()

        h.extend([{"role": "assistant", "content": g3["reply"]}, {"role": "user", "content": "looks awesome, build it"}])
        g4 = llm.complete(h, peer_id=peer_g)
        created_game = str(((g4.get("build_receipt") or {}).get("project_dir")) or "")
        assert g4["ok"] is True
        assert g4["mode"] == "interactive_build_interview_completed"
        assert created_game
    finally:
        clear_interview(peer_g)
        _safe_cleanup_app_dir(created_game)

    # 2. Clean cancel & unrelated math pivot
    peer_c = "test_iv_cancel"
    clear_interview(peer_c)
    try:
        hc = [{"role": "user", "content": "I need a website for my bakery"}]
        c1 = llm.complete(hc, peer_id=peer_c)
        assert c1["mode"] == "interactive_build_interview_q1"
        hc.extend([{"role": "assistant", "content": c1["reply"]}, {"role": "user", "content": "cancel"}])
        c2 = llm.complete(hc, peer_id=peer_c)
        assert c2["mode"] == "interactive_build_interview_cancelled"

        # Start again and pivot straight to math -> should answer math cleanly without staying trapped
        hp = [{"role": "user", "content": "build me a game"}]
        p1 = llm.complete(hp, peer_id=peer_c)
        assert p1["mode"] == "interactive_build_interview_q1"
        hp.extend([{"role": "assistant", "content": p1["reply"]}, {"role": "user", "content": "what is 446 * 19 + 123?"}])
        p2 = llm.complete(hp, peer_id=peer_c)
        assert p2["ok"] is True and "8597" in p2["reply"].replace(",", "")
    finally:
        clear_interview(peer_c)
