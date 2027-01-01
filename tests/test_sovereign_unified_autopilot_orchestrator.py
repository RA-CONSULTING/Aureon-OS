#!/usr/bin/env python3
"""Tests for Aureon Sovereign All-Systems 7-Layer Unified Autopilot Orchestrator & Daemon."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage
from aureon.intelligence.sovereign_unified_autopilot_orchestrator import run_sovereign_unified_autopilot_cycle

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_all_7_layers_and_all_studios_execute_via_unified_toolbox(tmp_path: Path) -> None:
    tb = UnifiedToolbox()
    names = {t["name"] for t in tb.list_entries(include_vm=True)}
    expected = {"run_sovereign_unified_autopilot_cycle", "autopilot_unified_daemon_status"}
    assert expected.issubset(names)
    assert len(names) >= 314

    cov = audit_full_arsenal_coverage()
    assert cov["ok"] is True
    assert cov["total_tools_in_arsenal"] >= 314
    assert cov["unassigned_tools_count"] == 0
    assert cov["layers_covered"] == 7
    for tname in expected:
        assert _classify_tool_to_squad(tname, "intelligence_and_oss", []) == "S01_executive_strategy"

    rep = run_sovereign_unified_autopilot_cycle(
        allow_live=False,
        send_live_email=False,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "AUREON_ALL_SYSTEMS_7LAYER_AUTOPILOT_LIVE"
    assert rep["layers_executed_count"] == 7
    assert set(rep["layers_executed"]) == {
        "azyra",
        "intelligence_and_oss",
        "office",
        "operator",
        "repo_and_quality",
        "skills",
        "vm_control",
    }
    assert rep["tools_executed_count"] >= 20
    assert rep["media_bundle"]["ok"] is True
    assert Path(rep["media_bundle"]["voice_mp3_path"]).is_file()
    assert Path(rep["media_bundle"]["video_mp4_path"]).is_file()
    assert rep["media_bundle"]["video_editor_grade_ok"] is True
    assert rep["corporate_email"]["has_ascii_slop"] is False
    assert rep["corporate_email"]["ai_screening_risk"] == "LOW"
    assert rep["external_emails_auto_sent"] == 0
    assert rep["outgoing_payments_executed"] == 0
    assert rep["unbacked_remote_writes"] == 0
    assert rep["orders"] == 0


def test_unified_business_daemon_autopilot_briefing_once_offline() -> None:
    p = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "aureon_autonomous_business_daemon.py"),
            "--once",
            "--autopilot-briefing",
            "--offline",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert p.returncode == 0
    assert "AUREON_ALL_SYSTEMS_7LAYER_AUTOPILOT_LIVE" in p.stdout
    assert '"layers_executed": "7/7"' in p.stdout
