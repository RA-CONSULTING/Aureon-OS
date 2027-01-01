"""Tests for Aureon's Sovereign Grammar, Spelling, Clarity & Human-Voice Writing Suite."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.integrations.business_email_operator import polish_business_email_draft_copy
from aureon.intelligence.autonomous_cli_dispatcher import _WRITING_GRAMMAR_CLARITY_RE
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage
from aureon.intelligence.sovereign_writing_grammar_clarity_suite import (
    WRITING_24_CAPABILITIES,
    WRITING_CLARITY_COMPETITORS,
    analyze_readability_and_craft,
    audit_and_polish_writing,
    audit_grant_and_tender_pack,
    audit_human_authenticity_and_ai_risk,
    audit_writing_suite_parity,
    run_sovereign_writing_grammar_clarity_suite,
)


def test_competitors_spelling_grammar_dialect_clarity_and_human_voice():
    assert len(WRITING_CLARITY_COMPETITORS) == 12
    assert len(WRITING_24_CAPABILITIES) == 24

    parity = audit_writing_suite_parity()
    assert parity["ok"] is True
    assert parity["after_parity_pct"] == 100.0
    assert parity["parity_gain_pct"] > 50.0
    assert parity["annual_writing_saas_replaced_gbp"] == 114000

    # Raw AI-cliché + typo + US-spelling + grammar-flawed B2B email
    raw = (
        "I hope this email finds you well. In today's fast-paced digital landscape, "
        "we want to delve into how our cutting-edge robust solution can seamlessly optimize "
        "your organization in order to recieve teh the benifits. We was happy to help your "
        "Belfast team cut £48,000/yr in 14 days for R&A Consulting (NI696693)."
    )
    res = audit_and_polish_writing(raw, mode="email", dialect="en-GB")
    assert res["ok"] is True
    assert res["score_gain"] > 15.0
    assert res["before"]["ai_screening_risk"] == "HIGH"
    assert res["after"]["ai_screening_risk"] == "LOW"
    polished = res["polished_text"]
    assert "optimise" in polished and "organisation" in polished
    assert "receive" in polished and "benefits" in polished
    assert "were happy" in polished
    assert "teh the" not in polished.lower()
    assert "delve" not in polished.lower()
    assert "fast-paced digital landscape" not in polished.lower()

    # Readability & authenticity standalone engines
    craft = analyze_readability_and_craft(polished)
    assert craft["word_count"] >= 20
    assert craft["flesch_reading_ease"] > 20.0
    auth = audit_human_authenticity_and_ai_risk(polished)
    assert auth["ai_screening_risk"] == "LOW"
    assert auth["ai_tell_count"] == 0

    # Unified email pre-draft polish hook
    em = polish_business_email_draft_copy(
        subject="teh new bussiness proposel",
        body=raw,
        dialect="en-GB",
    )
    assert em["ok"] is True
    assert "business" in em["polished_subject"].lower()
    assert "proposal" in em["polished_subject"].lower()
    assert em["ai_screening_risk"] == "LOW"

    # Grant & Tender assessor pack QA (en-GB, 6/6 mandatory criteria, word limit)
    grant_raw = (
        "In today's fast-paced digital landscape, UK factories face a £64,000/yr cloud waste problem. "
        "Our Belfast team at R&A Consulting (NI696693) will build a private local AI platform in order to "
        "optimize operations with UK GDPR governance and audit risk controls. Our 6-month delivery schedule "
        "hits 3 milestones across 5 pilot clients, cutting costs by 38%."
    )
    ga = audit_grant_and_tender_pack(grant_raw, doc_type="grant", dialect="en-GB", word_limit=400)
    assert ga["ok"] is True
    assert ga["within_word_limit"] is True
    assert ga["criteria_met"] == 6
    assert ga["ai_screening_risk"] == "LOW"
    assert "optimise" in ga["editorial_result"]["polished_text"]


def test_toolbox_288_zero_orphans_borg_and_cli_8x(tmp_path: Path):
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 288
    assert len(summary["by_layer"]) == 7

    for tname, layer in (
        ("office_polish_and_audit_writing", "office"),
        ("writing_suite_scan_competitors_and_parity", "intelligence_and_oss"),
        ("writing_suite_audit_grant_and_tender_pack", "intelligence_and_oss"),
        ("run_sovereign_writing_grammar_clarity_suite", "intelligence_and_oss"),
    ):
        info = tb.inspect(tname)
        assert info["ok"], f"Missing tool {tname}"
        assert info["layer"] == layer

    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["schema_verified_pct"] == 100.0
    assert _classify_tool_to_squad("office_polish_and_audit_writing", "office", []) == "S05_email_office"
    assert _classify_tool_to_squad("run_sovereign_writing_grammar_clarity_suite", "intelligence_and_oss", []) == "S09_brand_design_marketing"

    vp = tmp_path / "borg_wrt.jsonl"
    ares = BorgReplicatorEngine.assimilate_writing_clarity_suite(
        {
            "run_id": "wrt_test_01",
            "competitors_verified": 12,
            "after_parity_pct": 100.0,
            "annual_replaced_gbp": 114000,
            "mean_before_score": 68.0,
            "mean_after_score": 94.5,
            "low_ai_risk_modes": 5,
            "grant_readiness_score": 96.0,
            "tender_readiness_score": 96.5,
            "qc_mean_score": 100.0,
        },
        vault_path=vp,
    )
    assert ares["ok"] and ares["assimilated"]
    rec = BorgReplicatorEngine.recall_writing_clarity_suites(limit=3, vault_path=vp)
    assert rec["total_in_vault"] == 1

    assert _WRITING_GRAMMAR_CLARITY_RE.search("create and unify its grammar spelling and clarity suite software")
    assert not should_start_build_interview("create and unify its grammar spelling and clarity suite software")


def test_writing_suite_offline_end_to_end(tmp_path: Path):
    with patch.object(
        BorgReplicatorEngine,
        "writing_clarity_vault_path",
        staticmethod(lambda vp=None: vp or (tmp_path / "borg_wrt_offline.jsonl")),
    ):
        rep = run_sovereign_writing_grammar_clarity_suite(
            allow_network=False,
            send_director_briefing=False,
            capture_chrome=False,
            sync_to_obsidian=False,
            out_dir=tmp_path / "wrt_out",
        )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_WRITING_GRAMMAR_CLARITY_SUITE_VERIFIED"
    assert len(rep["mode_benchmarks"]) == 5
    assert rep["mean_after_score"] > rep["mean_before_score"]
    assert rep["low_ai_risk_modes"] == 5
    assert rep["grant_assessor_audit"]["ok"] is True
    assert rep["tender_assessor_audit"]["ok"] is True
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
