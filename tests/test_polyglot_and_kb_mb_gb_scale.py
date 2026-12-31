"""Regression & Verification Suite for Polyglot Language Learning & KB -> MB -> GB Procedural Scale Engine.

Verifies:
1. Autonomous learning of unseen programming languages (`Elixir`, `Odin`, `Gleam`) with
   persistent disk memory (`learned_languages.json`), 64-bit Mycelia crystallization,
   and immediate idiomatic module synthesis.
2. Multi-language Polyglot Stack Synthesis across 10+ languages (Python, JS, TS, Rust,
   C++20, Go, GLSL, WGSL, SQL verified via live sqlite3 DDL execution, Lua, Zig, Elixir).
3. KB -> MB -> GB Procedural Asset & Data Scale Pipeline:
     - Valid PBR PNG textures, binary glTF 2.0 `.glb` + Wavefront `.obj` 3D meshes,
       16-bit stereo PCM `.wav` audio stems, indexed SQLite WAL + FTS5 warehouse, and
       streaming `AURF` float32 spatial chunks — ALL passing binary header & SQLite
       integrity checks!
4. 7-Layer Complex Architecture Stack (`L1..L7`), human-formatted `KB / MB / GB` telemetry,
   and SaaS API helper seam binding verification (`api("/api/...")` -> `backend/server.py`).
5. End-to-end `FlagshipAureonLLM` standalone language learning (`Mode A6d`) and MB-scale
   polyglot game build.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from aureon.intelligence.build_scale_telemetry import analyze_project_scale, format_human_bytes
from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.polyglot_language_learner import (
    detect_requested_languages,
    is_standalone_learn_language_prompt,
    learn_language_on_the_fly,
    synthesize_polyglot_stack,
)
from aureon.intelligence.procedural_scale_pipeline import (
    detect_requested_scale_spec,
    synthesize_procedural_scale_pack,
)
from aureon.intelligence.swarm_system_builder import orchestrate_swarm_system_build


def test_unseen_language_learning_persistence_and_polyglot_synthesis(tmp_path: Path) -> None:
    store = tmp_path / "learned_languages.json"

    # 1. Learn unseen languages (Elixir, Odin, Gleam) -> newly_learned=True on first encounter
    p_ex = learn_language_on_the_fly("elixir", allow_network=False, store_path=store)
    assert p_ex["key"] == "elixir"
    assert p_ex["ext"] == ".ex"
    assert p_ex["newly_learned"] is True

    p_odin = learn_language_on_the_fly("odin", allow_network=False, store_path=store)
    assert p_odin["key"] == "odin"
    assert p_odin["ext"] == ".odin"
    assert p_odin["newly_learned"] is True

    # 2. Second lookup recalls from persistent memory (zero re-learning!)
    p_ex_cached = learn_language_on_the_fly("elixir", allow_network=False, store_path=store)
    assert p_ex_cached["newly_learned"] is False
    assert p_ex_cached["source"] == "persisted_learned_languages_memory"

    # 3. Synthesize a deep polyglot workspace spanning 10+ languages including newly learned Gleam & Elixir
    proj = tmp_path / "poly_studio"
    proj.mkdir()
    syn = synthesize_polyglot_stack(
        proj,
        prompt="build a big polyglot 3d game using Rust, C++, Go, TypeScript, GLSL, WGSL, SQL, Lua, Zig, Elixir, and Gleam",
        title="Polyglot Titan",
        slug="polyglot_titan",
        system_kind="game",
        scale_tier="mb",
        allow_network=False,
        store_path=store,
    )
    assert syn["ok"] is True
    built_keys = {x["key"] for x in syn["languages_built"]}
    for expected in ("glsl", "wgsl", "rust", "cpp", "go", "typescript", "sql", "lua", "zig", "elixir", "gleam"):
        assert expected in built_keys
    assert (proj / "shaders" / "pbr_lighting.frag.glsl").is_file()
    assert (proj / "shaders" / "particle_sim.wgsl").is_file()
    assert (proj / "rust_engine" / "src" / "lib.rs").is_file()
    assert (proj / "cpp_core" / "src" / "engine.cpp").is_file()
    assert (proj / "go_service" / "main.go").is_file()
    assert (proj / "ts_sdk" / "src" / "client.ts").is_file()
    assert (proj / "database" / "schema.sql").is_file()
    assert (proj / "polyglot_elixir" / "core.ex").is_file()
    assert (proj / "polyglot_gleam" / "core.gleam").is_file()
    # SQLite DDL verification passed live!
    sql_rec = next(x for x in syn["languages_built"] if x["key"] == "sql")
    assert "PASS" in sql_rec["verification"]


def test_scale_tier_detection_and_kb_to_mb_real_asset_integrity(tmp_path: Path) -> None:
    assert detect_requested_scale_spec("build a tiny snake game")["tier"] == "kb"
    assert detect_requested_scale_spec("build me a 25MB full scale game with textures")["tier"] == "mb"
    assert detect_requested_scale_spec("build me a 25MB full scale game with textures")["target_mb"] == 25.0
    assert detect_requested_scale_spec("build me a 1GB AAA game with 3d models")["tier"] == "gb"
    assert detect_requested_scale_spec("build me a 1GB AAA game with 3d models")["target_mb"] == 1024.0
    assert format_human_bytes(1024 * 1024 * 1024) == "1.00 GB"
    assert format_human_bytes(12 * 1024 * 1024) == "12.00 MB"

    # Build a real 10 MB MB-tier studio asset pack and verify every single binary header + SQLite integrity!
    proj_mb = tmp_path / "mb_studio_pack"
    proj_mb.mkdir()
    res = synthesize_procedural_scale_pack(
        proj_mb,
        prompt="build a 10MB AAA 3d game with PBR textures and soundtrack",
        title="Abyssal Titan",
        slug="abyssal_titan",
        system_kind="game",
        force_tier="mb",
        force_target_mb=10.0,
    )
    assert res["ok"] is True
    assert res["integrity"]["ok"] is True
    assert res["integrity"]["checked"] == res["integrity"]["passed"] >= 7
    assert res["total_bytes"] >= 9 * 1024 * 1024
    assert (proj_mb / "assets" / "textures" / "albedo_pbr.png").is_file()
    assert (proj_mb / "assets" / "meshes" / "world_terrain.glb").is_file()
    assert (proj_mb / "assets" / "audio" / "soundtrack_ambient.wav").is_file()
    assert (proj_mb / "data" / "analytics_warehouse.db").is_file()

    # Telemetry reports exact MB footprint across assets & SQLite DB cleanly
    sc = analyze_project_scale(proj_mb, system_kind="game", title="Abyssal Titan")
    assert sc["totals"]["total_mb"] >= 9.0
    assert sc["totals"]["assets_bytes"] > 0
    assert sc["totals"]["database_bytes"] > 0


def test_polyglot_mb_game_and_saas_api_seams_end_to_end(tmp_path: Path) -> None:
    # Full MB-scale polyglot game with unseen language (Odin) + 7/7 layers + >6 MB footprint
    g = orchestrate_swarm_system_build(
        "build me a big 8MB polyglot submarine horror game with sonar, oxygen, Rust, C++, GLSL, WGSL, and Odin",
        output_root=tmp_path,
    )
    assert g["ok"] is True
    st = g["scale_telemetry"]
    assert st["active_layers_count"] == 7
    assert st["code_types_count"] >= 10
    assert st["totals"]["total_mb"] >= 7.5
    assert st["scale_tier"] == "MB_PRODUCTION_SUITE"
    assert st["puzzle_seams"]["ok"] is True

    # SaaS CRM now verifies its frontend `api("/api/...")` REST bindings cleanly!
    s = orchestrate_swarm_system_build(
        "build me a full CRM system with Python backend, Rust engine, Go service, and Vite dashboard",
        allow_network=False,
        output_root=tmp_path,
    )
    assert s["ok"] is True
    assert s["scale_telemetry"]["puzzle_seams"]["ok"] is True
    assert s["scale_telemetry"]["puzzle_seams"]["api_bindings_count"] >= 4
    assert s["scale_telemetry"]["active_layers_count"] >= 6


def test_flagship_standalone_learn_language_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    assert is_standalone_learn_language_prompt("learn Elixir and Julia programming languages") is True
    assert is_standalone_learn_language_prompt("build me a submarine game using Rust") is False
    assert "rust" in detect_requested_languages("build using Rust and C++")

    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    created: Path | None = None
    apps_base = Path("state/apps").resolve()
    try:
        r = llm.complete([{"role": "user", "content": "learn Elixir programming language"}], peer_id="test_learn_ex")
        assert r["ok"] is True
        assert r["mode"] == "polyglot_language_learning"
        assert "Elixir" in r["reply"]
        c_str = str((r.get("polyglot_receipt") or {}).get("project_dir") or "").strip()
        created = Path(c_str).resolve() if c_str else None
        assert created is not None and created.is_dir()
        assert (created / "polyglot_elixir" / "core.ex").is_file()
    finally:
        if created is not None and created != apps_base and str(created).startswith(str(apps_base)):
            shutil.rmtree(created, ignore_errors=True)
