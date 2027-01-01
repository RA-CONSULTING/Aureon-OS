"""Tests for Aureon's Competitor-Researched Company Structure System & Director Channel."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _COMPANY_STRUCTURE_DIRECTOR_RE
from aureon.intelligence.company_structure_system import (
    COMPETITOR_ORG_BENCHMARKS,
    CORPORATE_DIVISIONS,
    DIRECTOR_COMMS_POLICY,
    RACI_GOVERNANCE_MATRIX,
    run_company_structure_and_director_briefing,
    send_director_executive_briefing,
)
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage


def test_org_structure_raci_and_director_comms_policy():
    assert len(COMPETITOR_ORG_BENCHMARKS) == 10
    assert len(CORPORATE_DIVISIONS) == 6
    assert len(RACI_GOVERNANCE_MATRIX) == 6
    assert DIRECTOR_COMMS_POLICY["director_inbox"] == "gaxlec@gmail.com"
    assert DIRECTOR_COMMS_POLICY["aureon_sender_address"] == "aureon@aureonzorzatechnologies.pl"
    assert DIRECTOR_COMMS_POLICY["authorized_auto_notify_recipients"] == ["gaxlec@gmail.com"]
    assert DIRECTOR_COMMS_POLICY["external_third_party_send_policy"] == "DRAFT_ONLY_REQUIRES_EXPLICIT_DIRECTOR_APPROVAL"
    assert len(DIRECTOR_COMMS_POLICY["monitored_business_mailboxes"]) == 5
    assert len(DIRECTOR_COMMS_POLICY["escalation_slas"]) == 4

    # Verify dry-run Director executive briefing formats cleanly without network/SMTP
    dry = send_director_executive_briefing(
        subject="Test Director Briefing",
        executive_summary="All systems validated.",
        action_items=["Approve website publish"],
        high_priority_inquiries=[{"mailbox": "enquiries@srcengineering.co.uk", "category": "lead_or_client", "subject": "Enquiry", "from": "client@example.com"}],
        system_snapshot={"total_tools": 280, "competitors_verified": 10, "mailboxes_connected": 5},
        verify_receipt=False,
        allow_live_send=False,
    )
    assert dry["ok"] is True
    assert dry["simulated_dry_run"] is True
    assert dry["to"] == "gaxlec@gmail.com"
    assert dry["from"] == "aureon@aureonzorzatechnologies.pl"
    assert dry["body_chars"] > 400


def test_toolbox_280_zero_orphans_borg_and_cli_regex(tmp_path: Path):
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 280
    assert len(summary["by_layer"]) == 7

    for tname, layer in (
        ("office_send_director_briefing", "office"),
        ("company_structure_scan_competitors_live", "intelligence_and_oss"),
        ("company_structure_get_blueprint", "intelligence_and_oss"),
        ("run_company_structure_and_director_briefing", "intelligence_and_oss"),
    ):
        info = tb.inspect(tname)
        assert info["ok"], f"Missing tool {tname}"
        assert info["layer"] == layer

    bp = tb.execute("company_structure_get_blueprint", {})
    assert bp["ok"] is True
    bp_res = bp["result"]
    assert bp_res["divisions_count"] == 6
    assert bp_res["director_comms_policy"]["director_inbox"] == "gaxlec@gmail.com"

    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["schema_verified_pct"] == 100.0

    vp = tmp_path / "borg_org.jsonl"
    ares = BorgReplicatorEngine.assimilate_company_structure_system(
        {
            "run_id": "org_test_01",
            "divisions_count": 6,
            "competitors_verified": 10,
            "mailboxes_connected": 5,
            "total_tools": cov["total_tools_in_arsenal"],
            "director_email_delivered": True,
            "qc_mean_score": 100.0,
        },
        vault_path=vp,
    )
    assert ares["ok"] and ares["assimilated"]
    rec = BorgReplicatorEngine.recall_company_structures(limit=3, vault_path=vp)
    assert rec["total_in_vault"] == 1

    assert _COMPANY_STRUCTURE_DIRECTOR_RE.search("build the company structure system using competitor research")
    assert _COMPANY_STRUCTURE_DIRECTOR_RE.search("send a director briefing to gaxlec@gmail.com")


def test_company_structure_offline_end_to_end(tmp_path: Path):
    with patch.object(
        BorgReplicatorEngine,
        "company_structure_vault_path",
        staticmethod(lambda vp=None: vp or (tmp_path / "borg_org_offline.jsonl")),
    ):
        rep = run_company_structure_and_director_briefing(
            allow_network=False,
            allow_live_accounts=False,
            send_director_email=False,
            capture_chrome=False,
            sync_to_obsidian=False,
            out_dir=tmp_path / "org_out",
        )
    assert rep["ok"] is True
    assert rep["verdict"] == "COMPANY_STRUCTURE_AND_DIRECTOR_CHANNEL_VERIFIED"
    assert len(rep["corporate_divisions"]) == 6
    assert len(rep["raci_governance_matrix"]) == 6
    assert rep["arsenal_coverage"]["unassigned_tools_count"] == 0
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["secrets_exposed"] is False
