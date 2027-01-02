#!/usr/bin/env python3
"""Unit & integration tests for Aureon's 4-Team Global Web Outreach & Universal Application Program."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.connectors.grant_and_vc_live_connectors import (
    CompanyMetadataAndEvidenceConnector,
)
from aureon.intelligence.autonomous_cli_dispatcher import (
    _GLOBAL_WEB_OUTREACH_PROGRAM_RE,
)
from aureon.intelligence.sovereign_agent_ecosystem import (
    audit_full_arsenal_coverage,
)
from aureon.intelligence.sovereign_global_web_outreach_and_application_program import (
    AGENT_TEAMS_SPEC,
    GlobalWebOutreachDB,
    UniversalWebFormSemanticMapper,
    _build_fill_plan_for_schema,
    discover_global_multi_team_opportunities,
)


def test_four_global_agent_teams_and_sqlite_dedup(tmp_path: Path) -> None:
    assert len(AGENT_TEAMS_SPEC) == 4
    team_ids = {t["team_id"] for t in AGENT_TEAMS_SPEC}
    assert team_ids == {
        "TEAM-EMEA-UK-NI",
        "TEAM-EUROPE-COMMONS",
        "TEAM-AMERICAS-GLOBAL-VC",
        "TEAM-MULTILATERAL-WORLDWIDE",
    }

    db = GlobalWebOutreachDB(tmp_path / "test_global.db")
    dossier = CompanyMetadataAndEvidenceConnector().build_company_dossier(allow_live_probes=False).records[0]
    opps = discover_global_multi_team_opportunities(db=db, dossier=dossier, allow_network=False)
    assert len(opps) >= 7
    s = db.summary()
    assert s["total_global_opportunities"] >= 7
    assert s["total_global_value_gbp"] >= 800_000.0

    assert not db.already_emailed("test-team@example.org")
    db.record_dispatch(
        {
            "dispatch_id": "D-1",
            "opp_id": "GLOBAL-NLNET-NGI-ZERO-COMMONS",
            "agent_team": "TEAM-EUROPE-COMMONS",
            "country_iso3": "NLD",
            "recipient_email": "test-team@example.org",
            "subject": "Test Global Outreach",
            "status": "SENT_LIVE_GLOBAL_SMTP",
            "message_id": "<msg1@aureonzorzatechnologies.pl>",
            "bcc_director": True,
            "dispatched_utc": "2027-01-02T00:00:00Z",
            "receipt_sha256": "abc123",
        }
    )
    assert db.already_emailed("TEST-TEAM@example.org")


def test_universal_semantic_web_form_mapper_and_zero_bypass_gates() -> None:
    dossier = CompanyMetadataAndEvidenceConnector().build_company_dossier(allow_live_probes=False).records[0]
    ans = UniversalWebFormSemanticMapper.build_answer_bank(dossier, target_title="NLnet Commons", target_amount=50000)
    assert "NI696693" in ans["organization_name"]
    assert "MIT License" in ans["abstract_summary"]

    # Verify intent classification across key controls including NLnet real fields & human token gate
    assert (
        UniversalWebFormSemanticMapper.classify_control_intent(
            {"tag": "input", "type": "text", "name": "project", "label": "Project name"}
        )
        == "project_title"
    )
    assert (
        UniversalWebFormSemanticMapper.classify_control_intent(
            {"tag": "input", "type": "url", "name": "website2", "label": "Repository URL"}
        )
        == "repo_website"
    )
    assert (
        UniversalWebFormSemanticMapper.classify_control_intent(
            {"tag": "select", "name": "used_ai", "label": "Did you use AI tools?"}
        )
        == "honest_ai_disclosure_select"
    )
    assert (
        UniversalWebFormSemanticMapper.classify_control_intent(
            {"tag": "input", "type": "file", "name": "attachment1", "label": "Upload PDF"}
        )
        == "file_upload_attachment"
    )
    assert (
        UniversalWebFormSemanticMapper.classify_control_intent(
            {"tag": "input", "type": "text", "name": "token", "label": "Submission confirmation token"}
        )
        == "human_gate_or_optional_crypto"
    )

    # Verify select option picker chooses United Kingdom and honest AI disclosure
    country_val = UniversalWebFormSemanticMapper.choose_select_option(
        "country_select",
        [{"value": "", "text": "-- Select --"}, {"value": "NLD", "text": "Netherlands"}, {"value": "GBR", "text": "United Kingdom"}],
    )
    assert country_val == "GBR"
    ai_val = UniversalWebFormSemanticMapper.choose_select_option(
        "honest_ai_disclosure_select",
        [{"value": "", "text": "-- Choose --"}, {"value": "no", "text": "No"}, {"value": "yes_human", "text": "Yes, with human review"}],
    )
    assert ai_val == "yes_human"

    # Verify fill-plan halts cleanly on CAPTCHA and flags human token gates without touching them
    schema = {
        "has_captcha": False,
        "controls": [
            {"dom_index": 0, "tag": "input", "type": "text", "name": "organization", "label": "Organization"},
            {"dom_index": 1, "tag": "input", "type": "file", "name": "attachment1", "label": "Attach PDF"},
            {"dom_index": 2, "tag": "input", "type": "text", "name": "token", "label": "Confirmation Token"},
        ],
    }
    plan, files, gates = _build_fill_plan_for_schema(schema, ans)
    assert len(plan) == 1 and plan[0]["dom_index"] == 0
    assert len(files) == 1 and files[0]["name"] == "attachment1"
    assert "HUMAN_TOKEN_GATE:token" in gates


def test_unified_toolbox_and_cli_routing_zero_orphans() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["total_tools_in_arsenal"] >= 351

    res = tb.execute("global_outreach_classify_form_control", {"tag": "textarea", "name": "abstract", "label": "Abstract"})
    assert res["ok"] and res["result"]["intent"] == "abstract_summary"

    assert _GLOBAL_WEB_OUTREACH_PROGRAM_RE.search(
        "Now Aureon os must now create and verify its global outreach proming showing that the gets can go in the web as items and apply for what ever it requires"
    )
    assert _GLOBAL_WEB_OUTREACH_PROGRAM_RE.search("run the global web outreach program")
