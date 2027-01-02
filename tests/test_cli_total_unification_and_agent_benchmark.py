#!/usr/bin/env python3
"""End-to-end tests for Aureon Total CLI Unification (62 Packages, 51 CLI Subcommands), Retest & 16-Squad Benchmark."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from aureon.intelligence.sovereign_cli_total_unification_and_agent_benchmark import (
    inspect_cli_organ,
    invoke_cli_organ_symbol,
    list_all_cli_organs,
    probe_all_62_cli_organs,
    run_16squad_cli_and_agent_benchmark,
    run_closed_loop_audit_self_repair_and_retest,
    validate_all_cli_subcommands_live,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_all_62_organs_mapped_inspected_probed_and_callable() -> None:
    org = list_all_cli_organs()
    assert org["ok"] is True
    assert org["organs_total"] >= 62
    assert org["unowned_organs"] == 0

    insp = inspect_cli_organ("harmonic")
    assert insp["ok"] is True
    assert insp["modules_inspected"] >= 1

    probe = probe_all_62_cli_organs(run_import_check=True)
    assert probe["ok"] is True
    assert probe["packages_passed"] == probe["packages_probed"]
    assert probe["packages_probed"] >= 62

    call_res = invoke_cli_organ_symbol(
        "aureon.intelligence.sovereign_physics_compute:dispatch_physics_compute",
        kwargs={"problem": "Compute Lorentz factor at v = 0.8c"},
    )
    assert call_res["ok"] is True
    assert call_res["mode"] == "executed_live"

    blocked = invoke_cli_organ_symbol("aureon.cli.repo_ops:_private_helper")
    assert blocked["ok"] is False
    assert blocked.get("blocked") is True


def test_cli_subcommand_matrix_and_16squad_benchmark() -> None:
    mat = validate_all_cli_subcommands_live(run_subprocess_probes=False)
    assert mat["ok"] is True
    assert mat["subcommands_total"] >= 51
    assert mat["subcommands_parser_verified"] == mat["subcommands_total"]

    bm = run_16squad_cli_and_agent_benchmark()
    assert bm["ok"] is True
    assert bm["axes_passed"] == bm["axes_total"]


def test_closed_loop_audit_self_repair_retest_and_cli_entrypoints() -> None:
    retest = run_closed_loop_audit_self_repair_and_retest(
        audit_scope="aureon/cli",
        organ_filter="cli",
        run_subprocess_cli_probes=False,
        run_16_squad_missions=False,
    )
    assert retest["ok"] is True
    assert retest["autonomous_self_repair"]["sandbox_defect_heal_retest_proof"]["ok"] is True

    p_org = subprocess.run(
        [sys.executable, "-m", "aureon.cli", "organs", "list", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert p_org.returncode == 0, p_org.stderr
    assert '"organs_total":' in p_org.stdout

    p_bm = subprocess.run(
        [sys.executable, "-m", "aureon.cli", "cli-bench", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert p_bm.returncode == 0, p_bm.stderr
    assert '"axes_passed":' in p_bm.stdout
