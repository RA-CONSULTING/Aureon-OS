"""Unique Theme x Genre GPU Game Studio & Live-Transcript Uniqueness Regression Tests.

Replays Gary's exact multi-turn transcript verbatim to guarantee:
1. "hi aureon build me a robot shoter game that i can play on my desktop with unreal engine 5 quaility graphics"
   -> builds UNIQUE `robot_shooter_hd` GPU desktop game (NOT `SpaceShooterGame`), passes 6/6 live HTTP + SQLite
   restart back-test and `node --check`, and honestly explains UE5 vs immediate RTX GPU runtime.
2. "run it in a new window"
   -> launches `state/apps/robot_shooter_hd/` (NOT `rocket_asteroids_game.py`).
3. "make a cowboy jumping game will full gatpitics and open it up in new window"
   -> NEVER hijacked by `handle_code_followup` to re-open the earlier game! Builds BRAND-NEW UNIQUE
   `cowboy_platformer_hd` Wild West jumping platformer, passes 6/6 back-test, AND launches THAT new game live!
4. Non-GPU Python prompts like "make a cowboy jumping game" produce `CowboyPlatformerGame` (not `SpaceShooterGame`).
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.gpu_game_studio import build_and_verify_gpu_game
from aureon.intelligence.hnc_feedback_loop import parse_5wh_intent
from aureon.intelligence.unified_coding_engine import run_unified_coding_engine


def test_5wh_typo_normalization_unique_theme_and_compound_create_launch() -> None:
    p1 = parse_5wh_intent(
        "hi aureon build me a robot shoter game that i can play on my desktop with unreal engine 5 quaility graphics"
    )
    assert p1.what_intent_kind == "build_playable_game"
    assert p1.what_theme == "robot"
    assert p1.what_game_genre == "shooter"
    assert p1.wants_high_graphics is True

    p2 = parse_5wh_intent("make a cowboy jumping game will full gatpitics and open it up in new window")
    assert p2.what_intent_kind == "build_playable_game"
    assert p2.what_theme == "cowboy"
    assert p2.what_game_genre == "platformer"
    assert p2.wants_high_graphics is True
    assert p2.wants_immediate_launch is True


def test_gpu_game_studio_builds_and_backtests_unique_robot_and_cowboy_games(tmp_path: Path) -> None:
    r_robot = build_and_verify_gpu_game(
        "build me a robot shoter game with unreal engine 5 quaility graphics",
        output_root=tmp_path,
    )
    assert r_robot["ok"] is True
    assert r_robot["slug"] == "robot_shooter_hd"
    assert r_robot["theme"] == "robot"
    assert r_robot["genre"] == "shooter"
    assert r_robot["backtest_receipt"]["security_audit_ok"] is True
    assert r_robot["backtest_receipt"]["js_syntax_ok"] is True
    assert r_robot["backtest_receipt"]["backtest_ok"] is True
    assert r_robot["backtest_receipt"]["backtest_passed"] == 6
    assert "Unreal Engine 5" in r_robot["reply"]

    r_cowboy = build_and_verify_gpu_game(
        "make a cowboy jumping game will full gatpitics",
        output_root=tmp_path,
    )
    assert r_cowboy["ok"] is True
    assert r_cowboy["slug"] == "cowboy_platformer_hd"
    assert r_cowboy["theme"] == "cowboy"
    assert r_cowboy["genre"] == "platformer"
    assert r_cowboy["backtest_receipt"]["backtest_passed"] == 6
    game_js = (tmp_path / "cowboy_platformer_hd" / "frontend" / "game.js").read_text(encoding="utf-8")
    assert "SALOON" in game_js
    assert "doJump" in game_js


def test_standard_python_themed_cowboy_jumping_and_robot_shooter() -> None:
    r_cj = run_unified_coding_engine("make a cowboy jumping game", skip_llm_draft=True, allow_otf_network=False)
    assert r_cj["ok"] is True
    assert "class CowboyPlatformerGame" in str(r_cj.get("verified_code") or "")
    assert "class SpaceShooterGame" not in str(r_cj.get("verified_code") or "")

    r_rs = run_unified_coding_engine("build me a robot shoter game", skip_llm_draft=True, allow_otf_network=False)
    assert r_rs["ok"] is True
    assert "class RobotShooterGame" in str(r_rs.get("verified_code") or "")
    assert "class SpaceShooterGame" not in str(r_rs.get("verified_code") or "")


def test_live_transcript_uniqueness_never_reopens_old_game(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    robot_dir = Path("state/apps/robot_shooter_hd")
    cowboy_dir = Path("state/apps/cowboy_platformer_hd")
    reg = Path("state/creation_registry.jsonl")
    reg_bak = reg.read_text(encoding="utf-8") if reg.is_file() else None
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    try:
        hist: list[dict[str, str]] = []

        # Turn 1: Robot shooter with Unreal Engine 5 quality graphics
        hist.append({
            "role": "user",
            "content": "hi aureon build me a robot shoter game that i can play on my desktop with unreal engine 5 quaility graphics",
        })
        r1 = llm.complete(hist, peer_id="test_unique_live")
        assert r1["ok"] is True
        assert r1["mode"] == "unified_5wh_gpu_game_studio"
        assert "robot_shooter_hd" in r1["reply"].replace("\\", "/")
        assert "SpaceShooterGame" not in r1["reply"]
        assert "Rocket Ship vs. Asteroids" not in r1["reply"]
        assert (r1.get("hnc_feedback") or {}).get("aligned") is True
        hist.append({"role": "assistant", "content": r1["reply"]})

        # Turn 2: Follow-up launch opens the ROBOT game (not asteroids!)
        hist.append({"role": "user", "content": "run it in a new window"})
        r2 = llm.complete(hist, peer_id="test_unique_live")
        assert r2["ok"] is True
        assert "robot_shooter_hd" in r2["reply"].replace("\\", "/")
        assert "rocket_asteroids_game" not in r2["reply"]
        hist.append({"role": "assistant", "content": r2["reply"]})

        # Turn 3: Brand-new unique Cowboy Jumping Game with full graphics + immediate launch!
        # MUST NOT re-open robot_shooter_hd or rocket_asteroids_game!
        hist.append({
            "role": "user",
            "content": "make a cowboy jumping game will full gatpitics and open it up in new window",
        })
        r3 = llm.complete(hist, peer_id="test_unique_live")
        assert r3["ok"] is True
        assert r3["mode"] == "unified_5wh_gpu_game_studio"
        assert r3["gpu_game_receipt"]["slug"] == "cowboy_platformer_hd"
        assert "state/apps/cowboy_platformer_hd" in r3["reply"].replace("\\", "/")
        assert "state/apps/robot_shooter_hd" not in r3["reply"].replace("\\", "/")
        assert "rocket_asteroids_game" not in r3["reply"]
        assert "Live Window Status" in r3["reply"]
        assert r3["gpu_game_receipt"]["novelty_audit"]["is_carbon_copy"] is False
        assert (r3.get("hnc_feedback") or {}).get("aligned") is True
        assert (cowboy_dir / "frontend" / "game.js").is_file()
    finally:
        shutil.rmtree(robot_dir, ignore_errors=True)
        shutil.rmtree(cowboy_dir, ignore_errors=True)
        if reg_bak is not None:
            reg.write_text(reg_bak, encoding="utf-8")
        elif reg.is_file():
            reg.unlink()
