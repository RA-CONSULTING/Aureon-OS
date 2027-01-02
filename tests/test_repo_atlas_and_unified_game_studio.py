#!/usr/bin/env python3
"""End-to-end tests for Aureon's Whole-Repo Capability Atlas & Unified 12-Organ CLI Game Studio."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_repo_atlas_and_unified_game_studio import (
    design_and_build_unified_game,
    generate_game_design_document,
    plan_unified_cli_pipeline,
    scan_and_build_whole_repo_capability_atlas,
    search_repo_capabilities,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_whole_repo_capability_atlas_maps_100pct_packages_and_zero_orphans(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["total_tools_in_arsenal"] >= 431

    atlas = scan_and_build_whole_repo_capability_atlas(write_markdown=False, out_dir=tmp_path, toolbox=tb)
    assert atlas["ok"] is True
    assert atlas["counts"]["aureon_subpackages"] >= 62
    assert atlas["counts"]["unmapped_subpackages"] == 0
    assert atlas["counts"]["canonical_domains"] == 12
    assert atlas["counts"]["unified_pipelines"] == 10

    hits = search_repo_capabilities("game physics hnc", top_k=10, out_dir=tmp_path)
    assert hits["ok"] is True
    assert hits["returned"] >= 3

    plan = plan_unified_cli_pipeline("Design and build a deep sea submarine sonar game", out_dir=tmp_path)
    assert plan["ok"] is True
    assert plan["recommended_pipeline"]["pipeline_id"] == "P01_unified_12organ_game_studio"


def test_unified_12organ_game_design_and_build_pipeline(tmp_path: Path) -> None:
    gdd = generate_game_design_document("Deep-sea submarine sonar exploration game with oxygen gauge and Kraken boss")
    assert gdd["ok"] is True
    assert gdd["genre"] == "submarine_exploration"
    assert gdd["anti_slop_and_legal_guard"]["backlash_risk"] == "ZERO_CLEAR"

    res = design_and_build_unified_game(
        "Deep-sea submarine sonar exploration game with oxygen gauge and Kraken boss",
        output_root=tmp_path / "games_out",
        use_gpu_art=False,
        allow_live_voice=False,
        capture_chrome=False,
        launch_window=False,
        sync_to_obsidian=False,
    )
    assert res["ok"] is True
    gdir = Path(res["project_dir"])
    assert (gdir / "GDD.md").is_file()
    assert (gdir / "frontend" / "js" / "unified_gpu_a11y_bridge.js").is_file()
    assert res["native_kernels"]["cpp20_physics"]["ok"] is True
    assert res["native_kernels"]["rust_director"]["ok"] is True
    assert res["hnc_lang_anticheat_vm"]["ok"] is True
    assert res["hnc_lang_anticheat_vm"]["bit_exact_parity"] is True
    assert Path(res["studio_media_3d_cad_audio"]["cover_art_png"]).is_file()
    assert Path(res["studio_media_3d_cad_audio"]["hero_prop_glb"]).is_file()
    assert Path(res["studio_media_3d_cad_audio"]["level_blueprint_dxf"]).is_file()
    assert Path(res["player_manual_and_launchers"]["manual_pdf"]).is_file()
    assert Path(res["player_manual_and_launchers"]["launchers"]["windows_cmd"]).is_file()


def test_cli_atlas_and_game_gdd_subcommands() -> None:
    p_atlas = subprocess.run(
        [sys.executable, "-m", "aureon.cli", "atlas", "search", "game_studio", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert p_atlas.returncode == 0, p_atlas.stderr
    assert '"ok": true' in p_atlas.stdout.lower()

    p_gdd = subprocess.run(
        [sys.executable, "-m", "aureon.cli", "game", "gdd", "Cyberpunk stealth hacking facility game", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert p_gdd.returncode == 0, p_gdd.stderr
    assert '"genre": "stealth_hacking"' in p_gdd.stdout
