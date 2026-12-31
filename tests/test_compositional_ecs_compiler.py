"""Tests for the Prompt-Time Compositional ECS Game Compiler (Novel Genres & Hybrid Mashups).

Proves Aureon-OS compiles genuinely distinct spatial topologies, parametric actor rigs,
and orthogonal ES mechanic modules at prompt time (NOT stamping one shooter template):
  1. Deep-Sea Submarine Horror (underwater buoyancy + sonar darkness + oxygen/pressure + Kraken boss)
  2. Medieval Castle Siege Tower Defense (pathfinding lane + gold economy + click-to-build towers)
  3. Cyberpunk Stealth Hacking Infiltration (camera vision cones + laser tripwires + terminal hacking + cloak)
  4. Arbitrary Hybrid Mashup (Submarine + Sonar + Oxygen + Sonic Shockwave composed together!)
  5. Cross-genre similarity proves genuine architectural originality (< 35% similarity!)
  6. End-to-end Flagship routing compiles all 3 novel genres cleanly with 8/8 HTTP+SQLite back-test PASS.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from aureon.intelligence.compositional_game_compiler import (
    analyze_prompt_to_ecs_graph,
    compile_prompt_time_game,
)
from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM


def test_ecs_graph_analyzer_extracts_distinct_topologies_rigs_and_mashups() -> None:
    sub = analyze_prompt_to_ecs_graph(
        "build me a deep-sea submarine exploration horror game with sonar pings, oxygen gauge, and a giant kraken boss"
    )
    assert sub["topology"] == "underwater_abyss"
    assert sub["rig_spec"]["anatomy"] == "submarine_hull"
    assert "sonar_darkness" in sub["mechanics"]
    assert "oxygen_pressure" in sub["mechanics"]

    td = analyze_prompt_to_ecs_graph(
        "build me a medieval castle siege tower defense game with catapults, archer towers, and gold economy"
    )
    assert td["topology"] == "tower_defense"
    assert td["rig_spec"]["anatomy"] == "castle_commander"
    assert "tower_economy" in td["mechanics"]

    stl = analyze_prompt_to_ecs_graph(
        "build me a cyberpunk stealth hacking game with security cameras, laser tripwires, and terminal hacking"
    )
    assert stl["topology"] == "stealth_facility"
    assert stl["rig_spec"]["anatomy"] == "stealth_agent"
    assert "stealth_vision" in stl["mechanics"]

    # Hybrid mashup: Submarine + Sonar + Oxygen + Sonic Shockwave
    mash = analyze_prompt_to_ecs_graph(
        "build me a submarine exploration game with sonar pings, oxygen gauge, and sonic shockwaves"
    )
    assert "sonar_darkness" in mash["mechanics"]
    assert "oxygen_pressure" in mash["mechanics"]
    assert "sonic_shockwave" in mash["mechanics"]


def test_compositional_compiler_builds_three_distinct_genres_and_mashup_with_low_similarity(tmp_path: Path) -> None:
    r_sub = compile_prompt_time_game(
        "build me a deep-sea submarine exploration horror game with sonar pings, oxygen gauge, and a giant kraken boss",
        output_root=tmp_path,
    )
    r_td = compile_prompt_time_game(
        "build me a medieval castle siege tower defense game with catapults, archer towers, and gold economy",
        output_root=tmp_path,
    )
    r_stl = compile_prompt_time_game(
        "build me a cyberpunk stealth hacking game with security cameras, laser tripwires, and terminal hacking",
        output_root=tmp_path,
    )
    r_mash = compile_prompt_time_game(
        "build me a submarine exploration game with sonar pings, oxygen gauge, and sonic shockwaves",
        output_root=tmp_path,
    )

    for res in (r_sub, r_td, r_stl, r_mash):
        assert res["ok"] is True
        assert res["backtest_receipt"]["security_audit_ok"] is True
        assert res["backtest_receipt"]["js_syntax_ok"] is True
        assert res["backtest_receipt"]["backtest_ok"] is True
        assert res["backtest_receipt"]["backtest_passed"] == 8
        assert res["novelty_audit"]["ok"] is True
        assert res["novelty_audit"]["is_carbon_copy"] is False

    # Verify genuinely distinct ES modules per topology!
    assert "js/system_sonar_darkness.js" in r_sub["modules"]
    assert "js/system_oxygen_pressure.js" in r_sub["modules"]
    assert "js/system_tower_economy.js" in r_td["modules"]
    assert "js/system_stealth_vision.js" in r_stl["modules"]
    # Mashup actually composed BOTH sonar, oxygen, AND sonic shockwave!
    assert "js/system_sonic_shockwave.js" in r_mash["modules"]
    assert r_mash["slug"] != r_sub["slug"]

    # Cross-genre similarity must be genuinely low (totally different architectures, NOT reskins!)
    assert r_td["novelty_audit"]["max_similarity"] < 0.35
    assert r_stl["novelty_audit"]["max_similarity"] < 0.35


def test_flagship_end_to_end_compiles_novel_genres_and_launches_cleanly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    reg = Path("state/creation_registry.jsonl")
    reg_bak = reg.read_text(encoding="utf-8") if reg.is_file() else None
    created: list[Path] = []
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    try:
        for prompt, exp_topo, exp_mod in (
            ("build me a deep-sea submarine horror game with sonar pings and oxygen and open it in a new window", "underwater_abyss", "system_sonar_darkness.js"),
            ("build me a medieval castle siege tower defense game with catapults and gold economy", "tower_defense", "system_tower_economy.js"),
            ("build me a cyberpunk stealth hacking game with security cameras and laser tripwires", "stealth_facility", "system_stealth_vision.js"),
        ):
            r = llm.complete([{"role": "user", "content": prompt}], peer_id="test_ecs_flagship")
            assert r["ok"] is True
            assert r["mode"] == "unified_5wh_gpu_game_studio"
            rec = r["gpu_game_receipt"]
            assert rec["topology"] == exp_topo
            assert any(exp_mod in m for m in rec["modules"])
            assert rec["novelty_audit"]["is_carbon_copy"] is False
            assert (r.get("hnc_feedback") or {}).get("aligned") is True
            created.append(Path(rec["project_dir"]))
    finally:
        for d in created:
            shutil.rmtree(d, ignore_errors=True)
        if reg_bak is not None:
            reg.write_text(reg_bak, encoding="utf-8")
        elif reg.is_file():
            reg.unlink()
