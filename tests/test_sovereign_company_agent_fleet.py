"""Tests for Aureon's 12-Department Autonomous Company VM Agent Fleet & Continuous Kaizen Engine."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from aureon.autonomous.sovereign_company_agent_fleet import (
    COMPANY_ORG_CHART,
    ContinuousKaizenEnhancementEngine,
    run_sovereign_company_agent_fleet_cycle,
)
from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _COMPANY_VM_FLEET_RE


def test_12_department_company_org_chart_structure():
    assert len(COMPANY_ORG_CHART) == 12
    ranks = [d["rank"] for d in COMPANY_ORG_CHART]
    assert ranks == list(range(1, 13))
    dept_ids = {d["dept_id"] for d in COMPANY_ORG_CHART}
    for required in (
        "executive_ceo",
        "engineering_cto",
        "website_devops",
        "comms_email_ops",
        "finance_cfo",
        "revenue_cro",
        "marketing_cmo",
        "research_cair",
        "security_ciso",
        "operations_coo",
        "quality_qa",
        "knowledge_kaizen",
    ):
        assert required in dept_ids


def test_kaizen_enhancement_engine_separates_auto_and_owner_gated():
    plan = ContinuousKaizenEnhancementEngine.build_enhancement_plan(
        dept_results=[{"ok": True}] * 12,
        web_monitor={"alerts": [{"site": "Corporate", "url": "https://aureonzorzatechnologies.pl/", "alert": "TLS_EXPIRING_IN_22_DAYS"}]},
        site_drift={"deployment_needed": True, "routes_drifted": 5, "routes_checked": 5},
        ftps_readiness={"ready_for_live_ftps": False},
        inbox_triage={"high_priority": [{"from": "Vercel <notifications@vercel.com>", "subject": "Deployment failed"}]},
        auto_staged_release={"ok": True, "manifest_files_count": 89, "zip_size_kb": 2557.0},
    )
    assert plan["fleet_execution_score"] == 100.0
    assert plan["auto_executed_count"] == 4
    assert plan["owner_gated_upgrades_count"] == 3
    assert plan["ecosystem_health_score"] < 100.0  # honest drag from real unresolved external alerts


def test_borg_vault_toolbox_registration_and_cli_regex(tmp_path: Path):
    vp = tmp_path / "borg_company_fleet.jsonl"
    a_res = BorgReplicatorEngine.assimilate_company_agent_fleet(
        {
            "run_id": "fleet_test_01",
            "departments_passed": 12,
            "departments_total": 12,
            "ecosystem_health_score": 92.5,
            "auto_enhancements": 4,
            "owner_gated_upgrades": 3,
            "qc_mean_score": 99.5,
            "kill_switch_ms": 0.02,
        },
        vault_path=vp,
    )
    assert a_res["ok"] and a_res["assimilated"]
    rec = BorgReplicatorEngine.recall_company_agent_fleets(limit=3, vault_path=vp)
    assert rec["total_in_vault"] == 1
    assert rec["matches"][0]["departments_passed"] == 12

    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 269
    assert len(summary["by_layer"]) == 7
    for tname, layer in (
        ("vm_run_autonomous_company_fleet", "vm_control"),
        ("company_fleet_org_chart", "intelligence_and_oss"),
        ("company_fleet_recall_kaizen_history", "intelligence_and_oss"),
        ("run_company_kaizen_enhancement_cycle", "intelligence_and_oss"),
    ):
        info = tb.inspect(tname)
        assert info["ok"], f"Missing tool {tname}"
        assert info["layer"] == layer

    assert _COMPANY_VM_FLEET_RE.search("build a fleet of full company structures agents with autonomous vm controls")
    assert _COMPANY_VM_FLEET_RE.search("run the 12-department fleet and company kaizen cycle")


def test_full_12dept_company_fleet_offline_end_to_end(tmp_path: Path):
    with patch.object(
        BorgReplicatorEngine,
        "company_agent_fleet_vault_path",
        staticmethod(lambda vp=None: vp or (tmp_path / "borg_fleet_offline.jsonl")),
    ):
        rep = run_sovereign_company_agent_fleet_cycle(
            allow_live_accounts=False,
            allow_network=False,
            run_full_vm_engines=False,
            stage_homepl_release=True,
            capture_chrome=False,
            sync_to_obsidian=False,
            out_dir=tmp_path / "fleet_out",
        )
    assert rep["ok"] is True
    assert rep["verdict"] == "AUTONOMOUS_COMPANY_VM_FLEET_12DEPT_VERIFIED"
    assert rep["departments_passed"] == 12
    assert rep["departments_total"] == 12
    assert rep["ledger_verification"]["ok"] is True
    assert rep["killswitch_proof"]["ok"] is True
    assert rep["killswitch_proof"]["tamper_1byte_detected"] is True
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()
    assert Path(rep["kaizen_history_path"]).is_file()
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["auto_send_email"] is False
    assert rep["secrets_exposed"] is False
