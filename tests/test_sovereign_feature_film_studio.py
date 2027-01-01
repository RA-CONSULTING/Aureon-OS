"""Regression tests for Aureon Sovereign Feature Film Production & Non-Linear Editing (NLE) Studio."""
from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.sovereign_feature_film_studio import (
    create_feature_film_project,
    edit_feature_film_timeline,
    film_studio_capabilities,
    produce_and_render_feature_film,
)


def test_film_studio_project_render_and_nle_directors_cut(tmp_path: Path) -> None:
    caps = film_studio_capabilities()
    assert caps["ok"] is True
    assert caps["ffmpeg_ready"] is True
    assert caps["zero_cloud_apis"] is True

    # 1. Create 3-Act Feature Project + Fountain Screenplay
    proj_r = create_feature_film_project(title="BELFAST HORIZON", out_dir=tmp_path / "belfast_horizon")
    assert proj_r["ok"] is True
    pjson = proj_r["project_json"]
    fountain = Path(proj_r["project"]["screenplay_fountain"])
    assert fountain.is_file() and "BELFAST HORIZON" in fountain.read_text(encoding="utf-8")

    # Trim shots briefly for fast offline CI test render (procedural plates, 12fps)
    proj_edit_fast = edit_feature_film_timeline(
        pjson,
        [{"op": "trim_shot", "shot_id": s["shot_id"], "duration_sec": 2.0} for s in proj_r["project"]["shots"]],
        rerender=False,
    )
    assert proj_edit_fast["ok"] is True

    # 2. Produce & Master Assembly Cut MP4 + CMX 3600 EDL + SubRip SRT + Contact Sheet
    v1 = produce_and_render_feature_film(
        pjson,
        image_engine="procedural",
        synthesize_voices=False,
        fps=12,
        output_tag="v1_test",
    )
    assert v1["ok"] is True
    assert Path(v1["mp4_path"]).is_file() and v1["mp4_bytes"] > 50_000
    assert Path(v1["edl_path"]).is_file() and "TITLE: BELFAST HORIZON" in Path(v1["edl_path"]).read_text(encoding="utf-8")
    assert Path(v1["srt_path"]).is_file() and "-->" in Path(v1["srt_path"]).read_text(encoding="utf-8")
    assert Path(v1["contact_sheet_png"]).is_file()

    # 3. Apply Real Non-Linear Edits (Color LUT + Reorder + Transition + Audio Mix) & Re-Render v2!
    v2 = edit_feature_film_timeline(
        pjson,
        [
            {"op": "apply_color_grade", "shot_id": "S01_OPENING_HARBOUR", "color_grade": "golden_hour"},
            {"op": "set_transition", "shot_id": "S03_ENGINEER_DOUBT", "transition": "cross_dissolve"},
            {"op": "reorder_shots", "order": ["S01_OPENING_HARBOUR", "S03_ENGINEER_DOUBT", "S02_LAB_DISCOVERY"]},
            {"op": "set_audio_mix", "score_gain": 0.50},
        ],
        rerender=True,
        image_engine="procedural",
        synthesize_voices=False,
        fps=12,
    )
    assert v2["ok"] is True and len(v2["applied_edits"]) == 4
    assert Path(v2["directors_cut_render"]["mp4_path"]).is_file()


def test_film_studio_toolbox_and_borg_wiring(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in (
        "film_studio_capabilities",
        "create_feature_film_project",
        "produce_and_render_feature_film",
        "edit_feature_film_timeline",
        "export_feature_film_edl_and_srt",
        "run_full_feature_film_studio_production_live",
    ):
        assert name in tb._entries

    b_res = BorgReplicatorEngine.assimilate_film_production(
        {"project_id": "film_unit_1", "title": "BELFAST HORIZON", "revision": 2, "duration_sec": 45.0, "mp4_bytes": 1_500_000, "cast_voices": ["bf_emma", "bm_daniel"]},
        vault_path=tmp_path / "film_vault.jsonl",
    )
    assert b_res["ok"] is True and b_res["mycelia_folded"] is True
    assert BorgReplicatorEngine.recall_film_productions(vault_path=tmp_path / "film_vault.jsonl")["total_in_vault"] == 1
