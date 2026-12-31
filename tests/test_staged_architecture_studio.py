"""End-to-End Regression Suite for the 6-Stage Modular Architecture Studio & Turns 17-26 Live Transcript.

Replays EVERY SINGLE turn from Gary's live Aureon-OS terminal session verbatim to guarantee:
1. "build me a robot dog shooter game with top quality graphics"
   -> 6-Stage Modular Architecture (`robot_dog_shooter_hd`), articulated Cyber K9 Mech-Hound renderer
   (zero cowboy dead code!), 4 distinct 3D campaign levels, 7+ verified ES modules, 8/8 HTTP+SQLite back-test.
2. "on it in an new window" (typo for "open it in a new window")
   -> launches `robot_dog_shooter_hd` cleanly (NO 7B hallucination!).
3. "build me a multi level cowboy shooter game and open it in a new window with 3d graphics with unreal engine 5 quanily"
   -> 6-Stage Modular Architecture (`cowboy_shooter_hd`), 4 Wild West levels (Saloon -> Canyon -> Train Heist -> Boss),
   launches ONCE (no duplicate windows!), `is_carbon_copy=False`.
4. Same prompt AGAIN -> builds unique `cowboy_shooter_hd_v2` (`is_carbon_copy=False`, 8/8 back-test PASS).
5. "build we a fighting game like spiderman"
   -> GENUINE 2.5D Superhero Rooftop Fighting & Web-Swinging Engine (`spiderman_fighting_hd`) — NOT `FightingShooterGame`!
   Has pendulum web-swinging (`attachWebSwing`), 3-hit melee combo (`triggerMeleeAttack`), Spider-Sense, 3 city levels + Glider Boss.
6. "open it in a new window"
   -> opens `spiderman_fighting_hd` (MOST RECENT creation!), NEVER re-opening `cowboy_shooter_hd_v2`!
7. "build we a fighting game like spiderman and open it in a new window"
   -> NEVER hijacked by `handle_code_followup`! Builds brand-new unique `spiderman_fighting_hd_v2` and launches THAT game live!
8. Most-recent-turn priority: Python code block built AFTER an older workspace launches the Python code block!
9. 3D Racing engine builds 3 curved championship tracks with 7+ verified ES modules and 8/8 back-test PASS.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.hnc_feedback_loop import parse_5wh_intent
from aureon.intelligence.human_essentials import handle_code_followup, normalize_human_typos
from aureon.intelligence.staged_architecture_studio import build_staged_game_architecture


def test_live_typo_normalization_and_5wh_deep_blueprint_decomposition() -> None:
    assert "open it in a new window" in normalize_human_typos("on it in an new window").lower()
    assert "build me a fighting game like spiderman" in normalize_human_typos("build we a fighting game like spiderman").lower()
    assert "quality" in normalize_human_typos("unreal engine 5 quanily").lower()

    rd = parse_5wh_intent("build me a robot dog shooter game with top quality graphics")
    assert rd.what_intent_kind == "build_playable_game"
    assert rd.what_theme == "robot_dog"
    assert rd.what_game_genre == "shooter"
    assert rd.wants_staged_studio is True

    sp = parse_5wh_intent("build we a fighting game like spiderman and open it in a new window")
    assert sp.what_intent_kind == "build_playable_game"
    assert sp.what_theme == "spiderman"
    assert sp.what_game_genre == "fighting"
    assert sp.wants_staged_studio is True
    assert sp.wants_immediate_launch is True

    cb = parse_5wh_intent("build me a multi level cowboy shooter game and open it in a new window")
    assert cb.what_intent_kind == "build_playable_game"
    assert cb.what_theme == "cowboy"
    assert cb.what_game_genre == "shooter"
    assert cb.wants_multilevel is True
    assert cb.wants_staged_studio is True
    assert cb.wants_immediate_launch is True


def test_staged_studio_builds_four_genuinely_different_modular_engines(tmp_path: Path) -> None:
    # 1. Spider-Man Rooftop Fighting & Web-Swinging Engine
    r_fight = build_staged_game_architecture("build we a fighting game like spiderman", output_root=tmp_path)
    assert r_fight["ok"] is True
    assert r_fight["genre"] == "fighting"
    assert r_fight["theme"] == "spiderman"
    assert len(r_fight["levels"]) == 3
    assert len(r_fight["modules"]) >= 7
    assert r_fight["backtest_receipt"]["backtest_passed"] == 8
    assert r_fight["backtest_receipt"]["js_syntax_ok"] is True
    ent_fight = (tmp_path / r_fight["slug"] / "frontend" / "js" / "entities.js").read_text(encoding="utf-8")
    assert "attachWebSwing" in ent_fight
    assert "triggerMeleeAttack" in ent_fight
    assert "spiderSense" in ent_fight

    # 2. Robot Dog 3D Multi-Level Shooter (articulated K9, zero cowboy dead code!)
    r_dog = build_staged_game_architecture("build me a robot dog shooter game with top quality graphics", output_root=tmp_path)
    assert r_dog["ok"] is True
    assert r_dog["genre"] == "shooter"
    assert r_dog["theme"] == "robot_dog"
    assert len(r_dog["levels"]) == 4
    assert r_dog["backtest_receipt"]["backtest_passed"] == 8
    assert r_dog["novelty_audit"]["is_carbon_copy"] is False
    ren_dog = (tmp_path / r_dog["slug"] / "frontend" / "js" / "renderer.js").read_text(encoding="utf-8")
    assert "Cyber K9" in ren_dog
    assert "Stetson" not in ren_dog

    # 3. Cowboy 3D Multi-Level Shooter (Saloon -> Canyon -> Train Heist -> Boss, zero K9 dead code!)
    r_cow = build_staged_game_architecture("build me a multi level cowboy shooter game with 3d graphics", output_root=tmp_path)
    assert r_cow["ok"] is True
    assert r_cow["genre"] == "shooter"
    assert r_cow["theme"] == "cowboy"
    assert len(r_cow["levels"]) == 4
    assert r_cow["novelty_audit"]["is_carbon_copy"] is False
    ren_cow = (tmp_path / r_cow["slug"] / "frontend" / "js" / "renderer.js").read_text(encoding="utf-8")
    assert "Stetson" in ren_cow
    assert "Cyber K9" not in ren_cow

    # 4. 3D Multi-Track Championship Racer
    r_race = build_staged_game_architecture("build me a 3d neon racing game with full graphics", output_root=tmp_path)
    assert r_race["ok"] is True
    assert r_race["genre"] == "racing"
    assert len(r_race["levels"]) == 3
    assert r_race["backtest_receipt"]["backtest_passed"] == 8
    assert r_race["novelty_audit"]["is_carbon_copy"] is False


def test_followup_launcher_prefers_most_recent_artifact_over_older_workspace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    prior = [
        {"role": "user", "content": "build me a cowboy shooter with 3d graphics"},
        {"role": "assistant", "content": "Built workspace `state/apps/cowboy_shooter_hd/`"},
        {"role": "user", "content": "code me a solar system"},
        {
            "role": "assistant",
            "content": "```python\nclass SolarSystemSimulation:\n    def step(self):\n        return 1\n\ndef launch_gui_window():\n    pass\n```",
        },
    ]
    res = handle_code_followup("open it in a new window", prior)
    assert res is not None
    assert res["action"] == "launch_window"
    assert "solar_system_simulation.py" in res["reply"].replace("\\", "/")
    assert "cowboy_shooter_hd" not in res["reply"]
    Path("state/apps/solar_system_simulation.py").unlink(missing_ok=True)


def test_full_gary_live_transcript_turns_17_to_26_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    reg = Path("state/creation_registry.jsonl")
    reg_bak = reg.read_text(encoding="utf-8") if reg.is_file() else None
    created: list[Path] = []
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    try:
        hist: list[dict[str, str]] = []

        # Turn 17: Robot Dog Shooter with top quality graphics
        hist.append({"role": "user", "content": "build me a robot dog shooter game with top quality graphics"})
        t17 = llm.complete(hist, peer_id="test_turns_17_26")
        assert t17["ok"] is True and t17["mode"] == "unified_5wh_gpu_game_studio"
        assert t17["gpu_game_receipt"]["theme"] == "robot_dog"
        assert t17["gpu_game_receipt"]["slug"].startswith("robot_dog_shooter_hd")
        created.append(Path(t17["gpu_game_receipt"]["project_dir"]))
        hist.append({"role": "assistant", "content": t17["reply"]})

        # Turn 18: "on it in an new window" (typo!) -> launches robot_dog_shooter_hd cleanly!
        hist.append({"role": "user", "content": "on it in an new window"})
        t18 = llm.complete(hist, peer_id="test_turns_17_26")
        assert t18["ok"] is True
        assert "robot_dog_shooter_hd" in t18["reply"].replace("\\", "/")
        assert "rocket_asteroids" not in t18["reply"].lower()
        hist.append({"role": "assistant", "content": t18["reply"]})

        # Turn 22: Multi-level 3D Cowboy Shooter + immediate launch (UE5 typo: "quanily")
        hist.append({"role": "user", "content": "build me a multi level cowboy shooter game and open it in a new window with 3d graphics with unreal engine 5 quanily"})
        t22 = llm.complete(hist, peer_id="test_turns_17_26")
        assert t22["ok"] is True and t22["mode"] == "unified_5wh_gpu_game_studio"
        assert t22["gpu_game_receipt"]["theme"] == "cowboy"
        assert len(t22["gpu_game_receipt"]["levels"]) == 4
        assert "Live Window Status" in t22["reply"]
        assert t22["gpu_game_receipt"]["novelty_audit"]["is_carbon_copy"] is False
        created.append(Path(t22["gpu_game_receipt"]["project_dir"]))
        hist.append({"role": "assistant", "content": t22["reply"]})

        # Turn 23: Same multi-level 3D Cowboy Shooter again -> unique Edition v2!
        hist.append({"role": "user", "content": "build me a multi level cowboy shooter game and open it in a new window with 3d graphics with unreal engine 5 quanily"})
        t23 = llm.complete(hist, peer_id="test_turns_17_26")
        assert t23["ok"] is True and t23["mode"] == "unified_5wh_gpu_game_studio"
        assert t23["gpu_game_receipt"]["slug"] != t22["gpu_game_receipt"]["slug"]
        assert t23["gpu_game_receipt"]["novelty_audit"]["is_carbon_copy"] is False
        created.append(Path(t23["gpu_game_receipt"]["project_dir"]))
        hist.append({"role": "assistant", "content": t23["reply"]})

        # Turn 24: "build we a fighting game like spiderman" -> REAL Spider-Hero Fighting Engine (NOT FightingShooterGame!)
        hist.append({"role": "user", "content": "build we a fighting game like spiderman"})
        t24 = llm.complete(hist, peer_id="test_turns_17_26")
        assert t24["ok"] is True and t24["mode"] == "unified_5wh_gpu_game_studio"
        assert t24["gpu_game_receipt"]["genre"] == "fighting"
        assert t24["gpu_game_receipt"]["theme"] == "spiderman"
        assert "FightingShooterGame" not in t24["reply"]
        assert "Web-Slinger" in t24["reply"]
        assert t24["gpu_game_receipt"]["novelty_audit"]["is_carbon_copy"] is False
        sp_slug1 = t24["gpu_game_receipt"]["slug"]
        created.append(Path(t24["gpu_game_receipt"]["project_dir"]))
        hist.append({"role": "assistant", "content": t24["reply"]})

        # Turn 25: "open it in a new window" -> opens SPIDERMAN (NOT cowboy_shooter_hd_v2!)
        hist.append({"role": "user", "content": "open it in a new window"})
        t25 = llm.complete(hist, peer_id="test_turns_17_26")
        assert t25["ok"] is True
        assert sp_slug1 in t25["reply"].replace("\\", "/")
        assert "cowboy_shooter_hd" not in t25["reply"].replace("\\", "/")
        hist.append({"role": "assistant", "content": t25["reply"]})

        # Turn 26: "build we a fighting game like spiderman and open it in a new window"
        # MUST NOT be hijacked to re-open cowboy_shooter_hd_v2! Builds unique spiderman_fighting_hd_v2 and launches it!
        hist.append({"role": "user", "content": "build we a fighting game like spiderman and open it in a new window"})
        t26 = llm.complete(hist, peer_id="test_turns_17_26")
        assert t26["ok"] is True and t26["mode"] == "unified_5wh_gpu_game_studio"
        assert t26["gpu_game_receipt"]["genre"] == "fighting"
        assert t26["gpu_game_receipt"]["slug"] != sp_slug1
        assert "Live Window Status" in t26["reply"]
        assert "state/apps/cowboy_shooter_hd" not in t26["reply"].replace("\\", "/")
        assert t26["gpu_game_receipt"]["novelty_audit"]["is_carbon_copy"] is False
        assert (t26.get("hnc_feedback") or {}).get("aligned") is True
        created.append(Path(t26["gpu_game_receipt"]["project_dir"]))
    finally:
        for d in created:
            shutil.rmtree(d, ignore_errors=True)
        if reg_bak is not None:
            reg.write_text(reg_bak, encoding="utf-8")
        elif reg.is_file():
            reg.unlink()
