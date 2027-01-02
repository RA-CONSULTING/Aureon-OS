#!/usr/bin/env python3
"""Pytest verification for Aureon-OS Sovereign VM Usage & Autonomous Computing Suite."""

from __future__ import annotations

from pathlib import Path

from aureon.autonomous.vm_control.sovereign_vm_autonomy_suite import (
    SovereignAutonomousBrowserOperator,
    SovereignAutonomousSWEVMLoop,
    SovereignEphemeralSandboxEngine,
    SovereignHypervisorAndFleetManager,
    SovereignRPAWorkflowOrchestrator,
    SovereignSessionRecorderAndGovernance,
    SovereignSnapshotRollbackEngine,
    SovereignVisualCUAAgent,
    SovereignZeroTrustFirewall,
    run_sovereign_vm_autonomy_suite,
)
from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.vm_autonomous_market_intelligence import (
    VM_AUTONOMY_MARKET_LEADERS,
    audit_aureon_vs_vm_autonomy_leaders,
    scan_vm_autonomy_market_leaders_live,
)


def test_vm_market_leaders_and_100_pct_parity() -> None:
    assert len(VM_AUTONOMY_MARKET_LEADERS) == 10
    recon = scan_vm_autonomy_market_leaders_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["leaders_total"] == 10
    assert recon["annual_vm_autonomy_rent_replaced_gbp"] == 38400
    parity = audit_aureon_vs_vm_autonomy_leaders()
    assert parity["ok"] is True
    assert parity["total_capabilities"] == 20
    assert parity["after_parity_count"] == 20
    assert parity["after_parity_pct"] == 100.0
    assert parity["gaps_closed_count"] == 17


def test_ephemeral_sandbox_and_fail_closed_jail() -> None:
    res = SovereignEphemeralSandboxEngine.run_ephemeral_and_jail_verification()
    assert res["ok"] is True
    assert res["python_result"]["sum_sq"] == 194
    assert res["python_result"]["secret_leaked"] is False
    assert res["teardown_verified"] is True
    assert res["escape_vectors_blocked"] == 4


def test_zero_trust_timeout_quota_and_ssrf_firewall() -> None:
    fw = SovereignZeroTrustFirewall.run_firewall_and_quota_verification()
    assert fw["ok"] is True
    assert fw["timeout_enforced"] is True
    assert fw["output_quota_enforced"] is True
    assert fw["capped_output_bytes"] <= 2048
    assert fw["egress_policy_passed"] is True
    assert SovereignZeroTrustFirewall.check_egress_url("http://169.254.169.254/latest/meta-data/")["allowed"] is False
    assert SovereignZeroTrustFirewall.check_egress_url("https://github.com/RA-CONSULTING/Aureon-OS")["allowed"] is True


def test_snapshot_diff_and_bit_exact_rollback() -> None:
    snap = SovereignSnapshotRollbackEngine.run_snapshot_rollback_demo()
    assert snap["ok"] is True
    assert len(snap["drift_detected"]["added"]) == 1
    assert len(snap["drift_detected"]["modified"]) == 1
    assert len(snap["drift_detected"]["deleted"]) == 1
    assert snap["rollback"]["bit_exact_match"] is True


def test_hypervisor_probe_and_parallel_fleet_fanout() -> None:
    hyp = SovereignHypervisorAndFleetManager.probe_host_hypervisors()
    assert hyp["ok"] is True
    assert hyp["available_count"] >= 3
    assert len(hyp["golden_image_templates"]) >= 5
    assert any(t["id"] == "docker_chrome_novnc" for t in hyp["golden_image_templates"])

    fleet = SovereignHypervisorAndFleetManager.run_parallel_fleet_fanout(max_workers=4)
    assert fleet["ok"] is True
    assert fleet["workers_total"] == 4
    assert fleet["workers_passed"] == 4
    assert len(fleet["fleet_receipt_sha256"]) == 64


def test_visual_cua_grounding_and_diff_verify(tmp_path: Path) -> None:
    cua = SovereignVisualCUAAgent.run_visual_cua_ground_and_verify(out_dir=tmp_path)
    assert cua["ok"] is True
    assert cua["visual_diff_changed_pixels"] > 5000
    assert "DEPLOY_CLUSTER_OK" in cua["verified_ui_banner"]
    assert "CERTIFY_GATE_OK" in cua["verified_ui_banner"]
    assert Path(cua["proof_png"]).is_file()


def test_autonomous_browser_operator_dom_and_zero_errors(tmp_path: Path) -> None:
    br = SovereignAutonomousBrowserOperator.run_autonomous_browser_workflow(out_dir=tmp_path)
    assert br["ok"] is True
    assert br["accessibility_nodes_extracted"] >= 6
    assert br["fleet_rows_before"] == 1
    assert br["fleet_rows_after"] == 2
    assert not br["console_errors"]
    assert not br["page_errors"]
    assert Path(br["proof_png"]).is_file()


def test_rpa_dag_retry_recovery_clipboard_and_dlq() -> None:
    rpa = SovereignRPAWorkflowOrchestrator.run_enterprise_rpa_demo()
    assert rpa["ok"] is True
    assert rpa["auto_retry_recovery_proven"] is True
    assert rpa["retries_executed"] >= 1
    assert rpa["dlq_records"] == 1
    assert rpa["reconciled_total_gbp"] == 56000.0


def test_autonomous_swe_pytest_self_heal_loop() -> None:
    swe = SovereignAutonomousSWEVMLoop.run_swe_self_heal_demo()
    assert swe["ok"] is True
    assert swe["pytest_before_returncode"] != 0
    assert swe["pytest_after_returncode"] == 0
    assert "invoice_calc.py" in swe["modified_files"]
    assert "-    discounted = subtotal + discount_amt" in swe["unified_diff"]
    assert "+    discounted = subtotal - discount_amt" in swe["unified_diff"]


def test_session_ledger_1byte_tamper_and_subms_killswitch(tmp_path: Path) -> None:
    lpath = tmp_path / "ledger.jsonl"
    rec = SovereignSessionRecorderAndGovernance(lpath)
    rec.record_action(actor="vm_test", action="step_1", status="OK", payload={"x": 1})
    rec.record_action(actor="vm_test", action="step_2", status="OK", payload={"x": 2})
    rec.record_action(actor="vm_test", action="step_3", status="OK", payload={"x": 3})
    rec.save()

    gov = SovereignSessionRecorderAndGovernance.prove_tamper_detection_and_killswitch(lpath)
    assert gov["ok"] is True
    assert gov["entries_verified"] == 3
    assert gov["tamper_1byte_detected"] is True
    assert gov["tampered_seq_caught"] == 2
    assert gov["kill_switch_verified"] is True


def test_borg_vm_autonomy_vault_and_toolbox_41_vm_tools(tmp_path: Path) -> None:
    vp = tmp_path / "vm_vault.jsonl"
    a = BorgReplicatorEngine.assimilate_vm_autonomy_suite(
        {"parity_pct": 100.0, "fleet_workers_passed": 4, "swe_self_healed": True, "qc_mean_score": 98.5},
        vault_path=vp,
    )
    assert a["ok"] is True
    rc = BorgReplicatorEngine.recall_vm_autonomy_suites(limit=5, vault_path=vp)
    assert rc["total_in_vault"] == 1

    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=False)
    vm_tools = [e["name"] for e in tb.list_entries(layer="vm_control", include_vm=True)]
    assert len(vm_tools) >= 41
    for req in (
        "vm_scan_autonomy_leaders_live",
        "vm_audit_autonomy_parity",
        "vm_ephemeral_sandbox_exec",
        "vm_firewall_policy_check",
        "vm_snapshot_and_rollback_demo",
        "vm_fleet_parallel_fanout",
        "vm_visual_cua_ground_and_act",
        "vm_autonomous_browser_operate",
        "vm_rpa_workflow_orchestrate",
        "vm_autonomous_swe_self_heal",
        "vm_session_ledger_verify_and_killswitch",
        "vm_run_sovereign_autonomy_suite",
    ):
        assert req in vm_tools


def test_end_to_end_vm_autonomy_suite_offline(tmp_path: Path) -> None:
    rep = run_sovereign_vm_autonomy_suite(
        allow_network=False,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_VM_AUTONOMY_SUITE_WORLD_CLASS_LIVE"
    assert rep["parity"]["after_parity_pct"] == 100.0
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["studio_ui"]["html_path"]).is_file()
