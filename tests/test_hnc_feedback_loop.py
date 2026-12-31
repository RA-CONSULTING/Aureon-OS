"""Closed-loop HNC 5W+H cognitive feedback spine tests.

Verifies:
1. 5W+H intent parsing distinguishes personal greeting + self-intro from third-person biography queries,
   and extracts arbitrary game themes (cowboy, pirate, dinosaur, space, etc.).
2. Output alignment auditor flags WHO mismatches (cold bio dump, self-name echo),
   WHAT theme mismatches (SpaceShooterGame stamped on cowboy prompt), and WHERE action hijacks.
3. Unified Coding Engine produces authentic, Test-Pilot-verified 60 FPS desktop + headless themed games
   (`CowboyShooterGame`, `PirateShooterGame`, `DinosaurShooterGame`, `SpaceShooterGame`).
4. FlagshipAureonLLM end-to-end closed loop handles:
   - "hi aureon its gary leckey how are you today" -> warm personal greeting + remembers name
   - "who is gary leckey" -> full ORCID/NI696693 biography preserved
   - "i want you to make me a cowboy shooter game that i can play" -> "can you run the game in a new window"
"""

from __future__ import annotations

from pathlib import Path

import pytest

from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.hnc_feedback_loop import (
    audit_output_against_5wh,
    parse_5wh_intent,
)
from aureon.intelligence.unified_coding_engine import run_unified_coding_engine


def test_parse_5wh_intent_distinguishes_personal_greeting_vs_biography() -> None:
    greet = parse_5wh_intent("hi aureon its gary leckey how are you today")
    assert greet.what_intent_kind == "personal_greeting_checkin"
    assert greet.who_speaker.lower().startswith("gary")
    assert greet.who_is_self_intro is True
    assert greet.who_is_personal_greeting is True
    assert greet.who_asks_how_are_you is True
    assert greet.who_is_third_person_bio_query is False

    bio = parse_5wh_intent("who is gary leckey")
    assert bio.what_intent_kind == "biography_query"
    assert bio.who_is_third_person_bio_query is True
    assert bio.who_is_personal_greeting is False


def test_parse_5wh_intent_extracts_builtin_and_custom_game_themes() -> None:
    cowboy = parse_5wh_intent("i want you to make me a cowboy shooter game that i can play")
    assert cowboy.what_intent_kind == "build_playable_game"
    assert cowboy.what_theme == "cowboy"
    assert cowboy.theme_spec.get("class_name") == "CowboyShooterGame"
    assert cowboy.where_surface == "gui_window"

    pirate = parse_5wh_intent("make me a pirate cannon shooter game")
    assert pirate.what_intent_kind == "build_playable_game"
    assert pirate.what_theme == "pirate"
    assert pirate.theme_spec.get("class_name") == "PirateShooterGame"

    dino = parse_5wh_intent("make me a dinosaur shooter game")
    assert dino.what_intent_kind == "build_playable_game"
    assert dino.what_theme == "dinosaur"
    assert dino.theme_spec.get("class_name") == "DinosaurShooterGame"

    space = parse_5wh_intent("can you build me a playable rocket ship game were you have to blow up astriods")
    assert space.what_intent_kind == "build_playable_game"
    assert space.what_theme == "space"


def test_audit_output_against_5wh_catches_who_theme_and_action_mismatches() -> None:
    # 1. Cold ORCID bio dumped on a personal greeting
    greet_intent = parse_5wh_intent("hi aureon its gary leckey how are you today")
    bad_bio = (
        "Gary Anthony Leckey (ORCID 0009-0004-2792-4649) is the creator of Aureon-OS, "
        "Founder & Research Director of R&A Consulting and Brokerage Services Ltd (NI696693)."
    )
    bad_greet_audit = audit_output_against_5wh(greet_intent, bad_bio, mode="sovereign_identity")
    assert bad_greet_audit["who_ok"] is False
    assert bad_greet_audit["aligned"] is False

    good_greet = "Good to hear from you, Gary! I'm doing great today — all local systems are online and ready."
    good_greet_audit = audit_output_against_5wh(greet_intent, good_greet, mode="sovereign_greeting")
    assert good_greet_audit["who_ok"] is True
    assert good_greet_audit["aligned"] is True

    # 2. SpaceShooterGame stamped on a Cowboy shooter request
    cowboy_intent = parse_5wh_intent("i want you to make me a cowboy shooter game that i can play")
    wrong_space_code = "class SpaceShooterGame:\n    '''Rocket Ship vs. Asteroids'''\n    pass\n"
    bad_theme_audit = audit_output_against_5wh(cowboy_intent, wrong_space_code, mode="unified_coding")
    assert bad_theme_audit["what_theme_ok"] is False
    assert bad_theme_audit["aligned"] is False

    # 3. Wikipedia hijack on launch-in-new-window request
    launch_intent = parse_5wh_intent("can you run the game in a new window")
    bad_wiki = "Microsoft Windows is a group of operating system families [Layer 01 wikipedia_rest_api]."
    bad_launch_audit = audit_output_against_5wh(launch_intent, bad_wiki, mode="sovereign_wikipedia")
    assert bad_launch_audit["action_ok"] is False
    assert bad_launch_audit["aligned"] is False


@pytest.mark.parametrize(
    ("prompt", "expected_class", "expected_keyword"),
    [
        ("i want you to make me a cowboy shooter game that i can play", "CowboyShooterGame", "SALOON"),
        ("make me a pirate cannon shooter game", "PirateShooterGame", "Pirate"),
        ("make me a dinosaur shooter game", "DinosaurShooterGame", "Dinosaur"),
        ("can you build me a playable rocket ship game were you have to blow up astriods", "SpaceShooterGame", "Asteroids"),
    ],
)
def test_unified_coding_engine_synthesizes_and_verifies_themed_playable_games(
    prompt: str, expected_class: str, expected_keyword: str
) -> None:
    res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
    assert res["ok"] is True
    assert (res.get("security_audit") or {}).get("ok") is True
    assert (res.get("test_pilot") or {}).get("ok") is True
    assert int((res.get("test_pilot") or {}).get("tests_passed") or 0) >= 5
    code = str(res.get("verified_code") or "")
    assert f"class {expected_class}" in code
    assert "def launch_gui_window" in code
    assert expected_keyword.lower() in code.lower()
    fb = res.get("hnc_feedback") or {}
    assert fb.get("aligned") is True
    assert float(fb.get("alignment_score") or 0.0) >= 0.99


def test_flagship_closed_loop_personal_greeting_bio_and_cowboy_window(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)

    # 1. Personal greeting + self-intro + how are you -> warm personal reply, NO ORCID bio dump
    hist: list[dict[str, str]] = [
        {"role": "user", "content": "hi aureon its gary leckey how are you today"},
    ]
    r_greet = llm.complete(hist, peer_id="test_hnc_greet")
    rep_g = str(r_greet.get("reply") or "")
    assert r_greet["ok"] is True
    assert "gary" in rep_g.lower()
    assert "0009-0004-2792-4649" not in rep_g
    assert "ni696693" not in rep_g.lower()
    assert (r_greet.get("hnc_feedback") or {}).get("aligned") is True

    # 1b. Follow-up session memory recall remembers Gary Leckey
    hist.append({"role": "assistant", "content": rep_g})
    hist.append({"role": "user", "content": "what is my name?"})
    r_name = llm.complete(hist, peer_id="test_hnc_greet")
    assert "gary" in str(r_name.get("reply") or "").lower()

    # 2. Explicit third-person biography query STILL returns full ORCID / NI696693 creator bio
    r_bio = llm.complete([{"role": "user", "content": "who is gary leckey"}], peer_id="test_hnc_bio")
    rep_b = str(r_bio.get("reply") or "")
    assert "gary anthony leckey" in rep_b.lower()
    assert "ni696693" in rep_b.lower()
    assert "0009-0004-2792-4649" in rep_b

    # 3. Cowboy shooter game -> authentic CowboyShooterGame + launch in new window
    cowboy_script = Path("state/apps/cowboy_shooter_game.py")
    try:
        g_hist: list[dict[str, str]] = [
            {"role": "user", "content": "i want you to make me a cowboy shooter game that i can play"},
        ]
        r_game = llm.complete(g_hist, peer_id="test_hnc_cowboy")
        rep_game = str(r_game.get("reply") or "")
        assert r_game["ok"] is True
        assert "class CowboyShooterGame" in rep_game
        assert "class SpaceShooterGame" not in rep_game
        assert "def launch_gui_window" in rep_game
        assert (r_game.get("hnc_feedback") or {}).get("aligned") is True

        g_hist.append({"role": "assistant", "content": rep_game})
        g_hist.append({"role": "user", "content": "can you run the game in a new window"})
        r_launch = llm.complete(g_hist, peer_id="test_hnc_cowboy")
        rep_l = str(r_launch.get("reply") or "")
        assert r_launch["ok"] is True
        assert "microsoft windows" not in rep_l.lower()
        assert "cowboy_shooter_game.py" in rep_l.replace("\\", "/")
        assert cowboy_script.is_file()
        saved_src = cowboy_script.read_text(encoding="utf-8")
        assert "class CowboyShooterGame" in saved_src
        assert "def launch_gui_window" in saved_src
        assert (r_launch.get("hnc_feedback") or {}).get("aligned") is True
    finally:
        cowboy_script.unlink(missing_ok=True)


def test_universal_5wh_decomposition_grounding_and_deflection_guards() -> None:
    from aureon.intelligence.hnc_feedback_loop import gather_organism_brief_for_5wh

    # 1. Open-ended interactive simulation ("code me a solar system")
    solar = parse_5wh_intent("code me a solar system")
    assert solar.what_intent_kind == "build_interactive_simulation"
    assert solar.what_theme == "solar_system"
    assert solar.where_surface == "gui_window"
    assert solar.needs_live_knowledge is True
    assert solar.needs_coding_engine is True
    brief = gather_organism_brief_for_5wh(solar, allow_network=False)
    assert any("kepler" in f.lower() for f in brief.get("facts") or [])

    # Ready-deflection on a creation request MUST fail closed-loop audit
    bad_deflect = audit_output_against_5wh(
        solar,
        "Your local Aureon 7B and all harness tools are online. What can I help you with?",
        mode="sovereign_conversation",
    )
    assert bad_deflect["action_ok"] is False
    assert bad_deflect["what_theme_ok"] is False
    assert bad_deflect["aligned"] is False

    # 2. Creative story decomposition + telemetry-leak guard
    story = parse_5wh_intent("write me a story about a lighthouse keeper in Belfast during a storm")
    assert story.what_intent_kind == "creative_writing"
    assert "lighthouse" in story.who_protagonist.lower()
    assert "belfast" in story.where_setting.lower()
    assert "storm" in story.when_atmosphere.lower()

    bad_story = audit_output_against_5wh(
        story,
        "Beside the lamp, Aureon's console kept quiet time: coherence Gamma anchored at 0.82 and Lambda steady at 0.50.",
        mode="sovereign_story_author",
    )
    assert bad_story["what_theme_ok"] is False
    assert bad_story["aligned"] is False

    # 3. Hybrid explain + code decomposition
    hyb = parse_5wh_intent("explain quantum entanglement and give me python code to simulate a bell state")
    assert hyb.what_intent_kind == "hybrid_explain_and_code"
    assert hyb.needs_coding_engine is True
    assert hyb.needs_live_knowledge is True


@pytest.mark.parametrize(
    ("prompt", "expected_class", "expect_gui"),
    [
        ("code me a solar system", "SolarSystemSimulation", True),
        ("code me a pendulum physics simulation", "PendulumSimulation", True),
        ("make me a bouncing ball physics sandbox", "PhysicsSandboxSimulation", True),
        ("code me conway's game of life", "GameOfLifeSimulation", True),
        ("code me a calculator app I can use", "CalculatorApp", True),
        ("code me a volcano simulator", "VolcanoSimulation", True),
        ("build me a pong game", "PongGame", True),
        ("build me a breakout brick breaker game", "BreakoutGame", True),
        ("build me a racing game", "RacingGame", True),
        ("build me a platformer game", "PlatformerGame", True),
        ("build me a stopwatch timer app", "TimerClockApp", True),
        ("build me a todo task manager app", "TodoManagerApp", True),
    ],
)
def test_unified_coding_engine_universal_simulations_and_apps(
    prompt: str, expected_class: str, expect_gui: bool
) -> None:
    res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
    assert res["ok"] is True
    assert (res.get("security_audit") or {}).get("ok") is True
    assert (res.get("test_pilot") or {}).get("ok") is True
    code = str(res.get("verified_code") or "")
    assert f"class {expected_class}" in code
    if expect_gui:
        assert "def launch_gui_window" in code
    fb = res.get("hnc_feedback") or {}
    assert fb.get("aligned") is True
    assert float(fb.get("alignment_score") or 0.0) >= 0.99
    schem = fb.get("system_schematic") or {}
    assert schem.get("schema") == "aureon.dreambox_system_schematic.v1"
    assert schem.get("expanded_specification")
    assert len(schem.get("verification_contract") or []) >= 3


def test_dreambox_prompt_expander_produces_complete_system_schematic() -> None:
    from aureon.intelligence.hnc_feedback_loop import expand_prompt_to_system_schematic

    schem = expand_prompt_to_system_schematic("code me a solar system", allow_network=False).to_dict()
    assert schem["schema"] == "aureon.dreambox_system_schematic.v1"
    assert "code" in schem["parsed_grammar"]["action_verbs"]
    assert "solar" in schem["parsed_grammar"]["key_nouns"]
    assert schem["architecture_blueprint"]["target_symbol"] == "SolarSystemSimulation"
    assert schem["architecture_blueprint"]["rendering_surface"] == "gui_window"
    assert len(schem["organ_wiring"]["active_organs"]) >= 5
    assert any("kepler" in f.lower() for f in schem["knowledge_plan"]["facts_grounded"])
    assert any("Stage-0 AST" in v for v in schem["verification_contract"])


def test_flagship_end_to_end_solar_system_story_and_hybrid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)

    # 1. "code me a solar system" -> "run it in a new window"
    solar_script = Path("state/apps/solar_system_simulation.py")
    try:
        s_hist: list[dict[str, str]] = [{"role": "user", "content": "code me a solar system"}]
        r_sol = llm.complete(s_hist, peer_id="test_5wh_solar")
        rep_sol = str(r_sol.get("reply") or "")
        assert r_sol["ok"] is True
        assert "class SolarSystemSimulation" in rep_sol
        assert "def launch_gui_window" in rep_sol
        assert "kepler_ratio" in rep_sol
        assert (r_sol.get("hnc_feedback") or {}).get("aligned") is True

        s_hist.append({"role": "assistant", "content": rep_sol})
        s_hist.append({"role": "user", "content": "run it in a new window"})
        r_run = llm.complete(s_hist, peer_id="test_5wh_solar")
        assert r_run["ok"] is True
        assert "solar_system_simulation.py" in str(r_run.get("reply") or "").replace("\\", "/")
        assert solar_script.is_file()
        assert (r_run.get("hnc_feedback") or {}).get("aligned") is True
    finally:
        solar_script.unlink(missing_ok=True)

    # 2. Creative story about a lighthouse keeper in Belfast during a storm (0 unsolicited HNC telemetry!)
    r_story = llm.complete(
        [{"role": "user", "content": "write me a story about a lighthouse keeper in Belfast during a storm"}],
        peer_id="test_5wh_story",
    )
    rep_st = str(r_story.get("reply") or "")
    rep_st_low = rep_st.lower()
    assert r_story["ok"] is True
    assert "belfast" in rep_st_low
    assert "lighthouse" in rep_st_low or "keeper" in rep_st_low
    assert "coherence gamma anchored" not in rep_st_low
    assert "lambda steady at" not in rep_st_low
    assert "thirty-two notched wavepacket" not in rep_st_low
    assert (r_story.get("hnc_feedback") or {}).get("aligned") is True

    # 3. Hybrid explain + code ("explain quantum entanglement and give me python code to simulate a bell state")
    r_hyb = llm.complete(
        [{"role": "user", "content": "explain quantum entanglement and give me python code to simulate a bell state"}],
        peer_id="test_5wh_hyb",
    )
    rep_hyb = str(r_hyb.get("reply") or "")
    assert r_hyb["ok"] is True
    assert "class BellStateSimulation" in rep_hyb
    assert "prepare_bell_phi_plus" in rep_hyb
    assert (r_hyb.get("hnc_feedback") or {}).get("aligned") is True

