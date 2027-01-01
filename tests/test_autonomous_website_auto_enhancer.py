#!/usr/bin/env python3
"""Tests for Aureon Sovereign Autonomous Website Auto-Enhancer (Market Research + Neural Visuals + 4-Tab Studio)."""

from __future__ import annotations

import shutil
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _WEBSITE_AUTO_ENHANCE_RE
from aureon.intelligence.autonomous_website_auto_enhancer import (
    FLAGSHIP_WEBSITE_FEATURES,
    run_autonomous_website_auto_enhancement,
)
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_316_tools_zero_orphans_and_cli_8ae_routing() -> None:
    tb = UnifiedToolbox()
    names = {t["name"] for t in tb.list_entries(include_vm=True)}
    expected = {"website_auto_enhance_from_market_research", "website_auto_enhancer_status"}
    assert expected.issubset(names)
    assert len(names) >= 316

    cov = audit_full_arsenal_coverage()
    assert cov["ok"] is True
    assert cov["total_tools_in_arsenal"] >= 316
    assert cov["unassigned_tools_count"] == 0
    assert cov["layers_covered"] == 7
    for tname in expected:
        assert _classify_tool_to_squad(tname, "intelligence_and_oss", []) == "S04_websites_devops"

    prompt = "fully enhance and auto enhance the website using all features and market research"
    assert _WEBSITE_AUTO_ENHANCE_RE.search(prompt) is not None
    assert should_start_build_interview(prompt) is False


def test_autonomous_website_auto_enhancement_isolated_copy_passes_audit_site(tmp_path: Path) -> None:
    site_copy = tmp_path / "website"
    shutil.copytree(REPO_ROOT / "website", site_copy)
    out_dir = tmp_path / "enhancer_out"

    assert len(FLAGSHIP_WEBSITE_FEATURES) == 9
    rep = run_autonomous_website_auto_enhancement(
        allow_live=False,
        apply_to_website=True,
        capture_chrome=False,
        sync_to_obsidian=False,
        website_root=site_copy,
        out_dir=out_dir,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "WEBSITE_AUTO_ENHANCED_BY_AUREON_CLEAN"
    assert rep["static_audit"]["ok"] is True
    assert rep["static_audit"]["errors"] == 0
    assert rep["capabilities_page"]["features_rendered"] >= 15
    assert rep["hero_visual_webp"]["ok"] is True
    assert Path(rep["hero_visual_webp"]["webp_path"]).is_file()
    assert rep["unbacked_remote_writes"] == 0

    cap_html = (site_copy / "projects" / "aureon-os" / "capabilities" / "index.html").read_text(encoding="utf-8")
    assert "cap-search-input" in cap_html
    assert "cap-tab-arch" in cap_html
    assert "cap-tab-est" in cap_html
    assert 'data-div="DIV-01"' in cap_html
    assert "Mission Control" in cap_html
    assert "aureon-os-autonomous-platform-2027.webp" in cap_html

    idx_html = (site_copy / "index.html").read_text(encoding="utf-8")
    assert "AUREON_AUTO_ENHANCED_SHOWCASE_START" in idx_html

    # Run a second time to verify idempotent refresh (zero duplicated sections!)
    rep2 = run_autonomous_website_auto_enhancement(
        allow_live=False,
        apply_to_website=True,
        capture_chrome=False,
        sync_to_obsidian=False,
        website_root=site_copy,
        out_dir=out_dir,
    )
    assert rep2["ok"] is True
    assert rep2["homepage_showcase"]["action"] == "refreshed"
    idx_html2 = (site_copy / "index.html").read_text(encoding="utf-8")
    assert idx_html2.count("AUREON_AUTO_ENHANCED_SHOWCASE_START") == 1
