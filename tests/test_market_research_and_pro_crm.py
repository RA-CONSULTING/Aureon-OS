#!/usr/bin/env python3
"""Permanent regression tests for Aureon Live Market & Competitor Research + 12-App Pro CRM SaaS."""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["AUREON_DISABLE_WINDOW_SPAWN"] = "1"


def test_market_competitor_scanner_html_and_markdown() -> None:
    from aureon.intelligence.market_competitor_scanner import (
        extract_html_market_signals,
        format_market_research_markdown,
        scan_market_and_competitors,
    )

    sample_html = (
        "<html><head><title>Acme CRM | Sales Automation &amp; VAT Invoicing</title>"
        '<meta name="description" content="Drag and drop Kanban pipeline with forecasting and REST API">'
        "</head><body><h1>Visual Pipeline &amp; Workflow Automation</h1><p>Command palette and analytics.</p></body></html>"
    )
    sig = extract_html_market_signals(sample_html)
    assert "Acme CRM" in sig["title"]
    assert "pipeline" in sig["feature_signals"]
    assert "kanban" in sig["feature_signals"]
    assert "workflow" in sig["feature_signals"]

    rep = scan_market_and_competitors("build me a full crm saas and business software suite", domain="saas_app", allow_network=False)
    assert rep["competitors_total"] >= 6
    assert len(rep["beat_the_competition_plan"]) >= 6
    assert rep["economics"]["estimated_annual_savings_gbp"] >= 10_000
    md = format_market_research_markdown(rep)
    assert "Live Market & Competitor Research Dossier" in md
    assert "HubSpot CRM Suite" in md
    assert "Ctrl+K" in md


def test_guided_interview_includes_market_research_and_builds_12app_pro_suite(tmp_path: Path) -> None:
    from aureon.intelligence.fullstack_builder import materialize_and_backtest_fullstack_app
    from aureon.intelligence.interactive_build_interviewer import (
        clear_interview,
        try_interactive_build_interview,
    )

    peer = "pytest_pro_12app"
    clear_interview(peer)
    try:
        r1 = try_interactive_build_interview("build me a full crm saas for my company", peer_id=peer, prior_turns=[])
        assert r1 and r1["mode"] == "interactive_build_interview_q1"

        r2 = try_interactive_build_interview(
            "It is for Ulster Quantum Advisory Ltd (NI777001, Belfast, GBP £). 2D all of the above, 3C enterprise.",
            peer_id=peer,
            prior_turns=[{"role": "user", "content": "build me a full crm saas"}],
            allow_network=False,
        )
        assert r2 and r2["mode"] == "interactive_build_interview_schematic"
        assert "Live Market & Competitor Research Dossier" in r2["reply"]
        assert "HubSpot CRM Suite" in r2["reply"]
        mkt = r2["extra"]["interview_schematic"]["market_research"]
        assert mkt["competitors_total"] >= 6
    finally:
        clear_interview(peer)

    res = materialize_and_backtest_fullstack_app(
        "Build a full CRM SaaS and business software solution for Ulster Quantum Advisory Ltd (Belfast, GBP £) with Python, Rust, SQLite.",
        allow_network=False,
        output_root=tmp_path,
        build_context={"enterprise_suite": True, "market_research": mkt},
    )
    assert res["ok"] is True, f"Build failed: {res.get('backtest_receipt')}"
    bt = res["backtest_receipt"]
    assert bt["backtest_passed"] == 24 and bt["backtest_total"] == 24
    pdir = Path(res["project_dir"])
    assert (pdir / "market_research.json").is_file()
    assert (pdir / "docs" / "FORTUNE500_SETUP_AND_WALKTHROUGH.md").is_file()
    saved_mkt = json.loads((pdir / "market_research.json").read_text(encoding="utf-8"))
    assert saved_mkt["competitors_total"] >= 6
