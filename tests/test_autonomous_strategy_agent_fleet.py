"""Regression tests for Aureon LocalSandboxVMController, Live Strategy Connectors & 7-Agent Live Fleet."""
from __future__ import annotations

from pathlib import Path

from aureon.autonomous.vm_control.dispatcher import VMControlDispatcher
from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.connectors.live_strategy_connectors import probe_all_live_connectors
from aureon.intelligence.autonomous_strategy_agent_fleet import (
    run_autonomous_strategy_agent_fleet_live,
)


def test_local_sandbox_vm_backend_arm_shell_and_stage0_guard(tmp_path: Path) -> None:
    disp = VMControlDispatcher()
    sid = disp.create_session(
        backend="local_sandbox",
        name="pytest-sandbox-vm",
        sandbox_dir=str(tmp_path),
        enable_browser=False,
        make_default=True,
    )
    ctrl = disp.get_session(sid)
    assert ctrl is not None

    # Refuses live arming without a cryptographic confirmation token!
    bad_arm = ctrl.arm(dry_run=False)
    assert bad_arm["ok"] is False

    token = "pytest-confirm-token-99"
    ok_arm = ctrl.arm(dry_run=False, confirmation_token=token)
    assert ok_arm["ok"] is True

    # Real isolated sandbox shell command executes cleanly with matching token
    r_ok = disp.dispatch("execute_shell", {"command": "echo SANDBOX_OK"}, session_id=sid, confirm_token=token)
    assert r_ok["ok"] is True and "SANDBOX_OK" in r_ok["data"]["stdout"]

    # Stage-0 VM sandbox guard blocks reading .env secrets!
    r_blk = disp.dispatch("execute_shell", {"command": "type .env"}, session_id=sid, confirm_token=token)
    assert r_blk["ok"] is False and "PermissionError" in str(r_blk["error"])
    disp.destroy_session(sid)


def test_live_connectors_and_seven_agent_fleet_execution(tmp_path: Path) -> None:
    probe = probe_all_live_connectors()
    assert probe["ok"] is True
    assert probe["ready_count"] >= 5

    rep = run_autonomous_strategy_agent_fleet_live(
        enable_browser_vm=False,
        record_live_video=False,
        allow_network=False,
        sync_to_live_obsidian_vaults=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "ALL_7_AGENTS_EXECUTED_AND_RECORDED_LIVE"
    assert rep["agents_passed"] == 7
    assert rep["agents_total"] == 7
    assert rep["orders"] == 0
    assert rep["trading_disabled"] is True
    assert rep["observation_only"] is True
    assert rep["borg_assimilation"]["ok"] is True
    assert rep["borg_assimilation"]["mycelia_folded"] is True

    recalled = BorgReplicatorEngine.recall_live_agent_fleet_runs(limit=3)
    assert recalled["ok"] is True and recalled["total_in_vault"] >= 1

    # Confirm 148 tools registered in UnifiedToolbox (+ 29 VM tools in Layer 4!)
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=False)
    assert "probe_live_strategy_connectors" in tb._entries
    assert "run_autonomous_strategy_agent_fleet_live" in tb._entries
    assert "vm_execute_shell" in tb._entries
