"""Regression tests for Aureon Visual Market Design Research, 7-Why Deep Reasoning & Cohesive App + Marketing."""
from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.enterprise_suite_builder import render_enterprise_css
from aureon.intelligence.frontier_brand_cinema_studio import _select_brand_dna
from aureon.intelligence.visual_market_design_intelligence import (
    capture_and_deconstruct_market_leaders,
    formulate_unified_design_schematic,
    run_design_led_app_and_marketing_pipeline,
    synthesize_common_themes_and_deep_whys,
)


def test_visual_market_design_whys_and_cross_organ_links(tmp_path: Path) -> None:
    mk = capture_and_deconstruct_market_leaders(
        goal="Private Business OS and Client Revenue Workspace",
        allow_network=False,
        out_dir=tmp_path,
    )
    assert mk["ok"] is True
    assert mk["leaders_analyzed"] >= 5

    dr = synthesize_common_themes_and_deep_whys(
        "Private Business OS and Client Revenue Workspace",
        mk,
        allow_neural_llm=False,
    )
    assert dr["ok"] is True
    assert dr["common_themes"]["dominant_polarity"] == "light"
    assert dr["common_themes"]["median_whitespace_pct"] >= 45.0
    assert dr["common_themes"]["median_accent_coverage_pct"] <= 10.0
    assert len(dr["why_reasoning_chains"]) == 7

    sch = formulate_unified_design_schematic(
        brand_name="Aureon Test Studio",
        goal="Private Business OS",
        market_research=mk,
        deep_reasoning=dr,
        persist_active=True,
        assimilate_to_borg=True,
    )
    assert sch["tokens"]["wcag_verified"]["aa_compliant"] is True
    assert sch["tokens"]["wcag_verified"]["light_text_contrast"] >= 10.0
    assert sch["borg_assimilation"]["ok"] is True
    assert len(sch["organ_links"]) >= 5

    # Verify cross-organ linkage to Enterprise Builder CSS & Frontier Cinema DNA!
    css = render_enterprise_css(design_schematic=sch)
    assert sch["tokens"]["light"]["accent"] in css
    assert sch["tokens"]["light"]["bg"] in css

    theme_key, dna = _select_brand_dna("Aureon Test Studio", "Business OS", preferred_theme="market_derived")
    assert theme_key == "market_derived"
    assert dna["polarity"] == "light"

    recalled = BorgReplicatorEngine.recall_visual_design_playbooks("Aureon Test Studio", limit=3)
    assert recalled["ok"] is True and recalled["total_in_vault"] >= 1


def test_design_led_app_and_cohesive_marketing_end_to_end(tmp_path: Path) -> None:
    rep = run_design_led_app_and_marketing_pipeline(
        brand_name="Aureon Zorza Technologies",
        goal="Private Business OS & Client Workspace",
        allow_network=False,
        allow_neural_llm=False,
        capture_chrome=False,
        render_video=True,
        fps=8,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True, {k: rep[k] for k in ("built_app", "cohesive_marketing", "research_board")}
    assert rep["verdict"] == "MARKET_DESIGNED_APP_AND_MARKETING_READY"
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["borrowed_model_fallback"] is False

    # Real SQLite + HTTP restart persistence backtest passed 5/5
    assert rep["built_app"]["ok"] is True
    assert rep["built_app"]["backtest"]["passed"] == 5
    assert rep["built_app"]["backtest"]["restart_persistence_verified"] is True

    # Cohesive marketing passed BOTH Human-Sizzle & Anti-Slop gates + generated video
    mkt = rep["cohesive_marketing"]
    assert mkt["ok"] is True
    assert mkt["copy_gates"]["robotic_jargon_hits"] == []
    assert mkt["copy_gates"]["anti_slop_passed"] is True
    assert mkt["copy_gates"]["human_sizzle_score"] >= 90.0
    assert Path(mkt["landing_html"]).is_file()
    assert Path(mkt["hero_visual_png"]).is_file()
    assert Path(mkt["launch_video"]["video_mp4"]).is_file()
    assert Path(rep["research_board"]["board_html"]).is_file()

    # Verify UnifiedToolbox registration (143 unified tools across 7 layers)
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    assert "research_market_visual_design_and_whys" in tb._entries
    assert "run_design_led_app_and_marketing_pipeline" in tb._entries
