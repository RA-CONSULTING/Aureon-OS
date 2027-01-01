"""Tests for Aureon's Full Autonomous Agent Ecosystem (12 Competitors + 16 Squads + 100% Arsenal)."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _AGENT_ECOSYSTEM_ARSENAL_RE
from aureon.intelligence.sovereign_agent_ecosystem import (
    AGENT_ECOSYSTEM_24_CAPABILITIES,
    AGENT_SQUADS_SPEC,
    GLOBAL_AGENT_COMPETITORS,
    audit_aureon_vs_agent_ecosystem_leaders,
    audit_full_arsenal_coverage,
    run_sovereign_agent_ecosystem_benchmark,
)


def test_12_competitors_24_capabilities_and_16_squads():
    assert len(GLOBAL_AGENT_COMPETITORS) == 12
    assert len(AGENT_ECOSYSTEM_24_CAPABILITIES) == 24
    assert len(AGENT_SQUADS_SPEC) == 16
    parity = audit_aureon_vs_agent_ecosystem_leaders()
    assert parity["ok"] is True
    assert parity["after_parity_pct"] == 100.0
    assert parity["parity_gain_pct"] > 0.0
    assert parity["annual_saas_agent_rent_replaced_gbp"] >= 150000


def test_100pct_arsenal_coverage_zero_orphans_and_toolbox_registration(tmp_path: Path):
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 275
    assert len(summary["by_layer"]) == 7

    for tname, layer in (
        ("vm_run_16_squad_full_arsenal_missions", "vm_control"),
        ("agent_ecosystem_scan_competitors_live", "intelligence_and_oss"),
        ("agent_ecosystem_audit_parity", "intelligence_and_oss"),
        ("agent_ecosystem_full_arsenal_coverage", "intelligence_and_oss"),
        ("agent_ecosystem_list_16_squads", "intelligence_and_oss"),
        ("run_sovereign_agent_ecosystem_benchmark", "intelligence_and_oss"),
    ):
        info = tb.inspect(tname)
        assert info["ok"], f"Missing tool {tname}"
        assert info["layer"] == layer

    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["schema_verified_pct"] == 100.0
    assert cov["layers_covered"] == 7
    assert cov["squads_active"] == 16

    vp = tmp_path / "borg_eco.jsonl"
    ares = BorgReplicatorEngine.assimilate_agent_ecosystem(
        {
            "run_id": "eco_test_01",
            "competitors_live_verified": 12,
            "after_parity_pct": 100.0,
            "annual_rent_replaced_gbp": 200000,
            "total_tools_covered": cov["total_tools_in_arsenal"],
            "squads_passed": 16,
            "mission_calls_passed": 48,
            "qc_mean_score": 100.0,
        },
        vault_path=vp,
    )
    assert ares["ok"] and ares["assimilated"]
    rec = BorgReplicatorEngine.recall_agent_ecosystems(limit=3, vault_path=vp)
    assert rec["total_in_vault"] == 1

    assert _AGENT_ECOSYSTEM_ARSENAL_RE.search("build its entire autonomous agent ecosystem and test all tools in arsenal")
    assert _AGENT_ECOSYSTEM_ARSENAL_RE.search("research what other companies are using agents for")


def test_full_16_squad_ecosystem_offline_end_to_end(tmp_path: Path):
    with patch.object(
        BorgReplicatorEngine,
        "agent_ecosystem_vault_path",
        staticmethod(lambda vp=None: vp or (tmp_path / "borg_eco_offline.jsonl")),
    ):
        rep = run_sovereign_agent_ecosystem_benchmark(
            allow_live_accounts=False,
            allow_network=False,
            capture_chrome=False,
            sync_to_obsidian=False,
            out_dir=tmp_path / "eco_out",
        )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_AGENT_ECOSYSTEM_100PCT_ARSENAL_VERIFIED"
    ms = rep["squad_missions"]
    assert ms["squads_passed"] == 16
    assert ms["mission_calls_passed"] == 48
    assert ms["layers_exercised_count"] == 7
    assert ms["arsenal_coverage"]["unassigned_tools_count"] == 0
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
