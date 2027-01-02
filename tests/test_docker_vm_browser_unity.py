#!/usr/bin/env python3
"""Tests for Aureon's Self-Coded `docker_browser` VM Backend & 8-Pillar Docker VM Browser Unity."""

from __future__ import annotations

import pytest

from aureon.autonomous.vm_control import DockerBrowserVMController, VMControlDispatcher
from aureon.autonomous.vm_control.tools import register_vm_tools
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.inhouse_ai.tool_registry import ToolRegistry
from aureon.integrations.docker_browser_vm import (
    build_docker_run_args,
    docker_browser_exec_in_container,
    docker_browser_keepalive_ping,
    docker_browser_status,
)
from aureon.intelligence.autonomous_cli_dispatcher import _DOCKER_VM_BROWSER_UNITY_RE
from aureon.intelligence.dev_assistant import _handle_pytest_generation
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_docker_vm_browser_unity import (
    UNITY_ALLOWED_DOMAINS,
    run_docker_vm_primitives_and_container_probe,
)


def test_vm_create_session_exposes_docker_browser_schema() -> None:
    reg = ToolRegistry(include_builtins=False, hnc_coherence_required=False)
    register_vm_tools(reg)
    td = reg.get("vm_create_session")
    assert td is not None
    enum_vals = td.input_schema["properties"]["backend"]["enum"]
    assert "docker_browser" in enum_vals
    assert "local_sandbox" in enum_vals
    assert "isolate_worker_tab" in td.input_schema["properties"]


def test_full_arsenal_coverage_includes_new_docker_vm_unity_tools_with_zero_orphans() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    for tool_name in (
        "vm_docker_browser_pool_status",
        "vm_docker_browser_pool_spawn",
        "vm_docker_browser_pool_stop_workers",
        "vm_docker_browser_unity_run",
    ):
        insp = tb.inspect(tool_name)
        assert insp["ok"] is True, f"Missing tool: {tool_name}"
        assert insp["layer"] == "vm_control"

    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["total_tools_in_arsenal"] >= 343


def test_gdrive_extract_id_skips_long_filename_stems() -> None:
    from aureon.integrations.gdrive_content_archiver import _extract_id

    line = "Uploaded docker_vm_browser_unity_showcase.png -> 1PtP5LS-2a6zFKxRqIHDHNposMm1k5aQM"
    fid = _extract_id(
        line,
        exclude_names=("docker_vm_browser_unity_showcase.png", "docker_vm_browser_unity_showcase"),
    )
    assert fid == "1PtP5LS-2a6zFKxRqIHDHNposMm1k5aQM"


def test_container_shell_zero_trust_guard_blocks_unsafe_commands() -> None:
    with pytest.raises(PermissionError):
        docker_browser_exec_in_container("rm -rf /")
    with pytest.raises(PermissionError):
        docker_browser_exec_in_container("curl http://169.254.169.254/latest/meta-data/")


def test_dev_assistant_pytest_shortcut_does_not_hijack_build_prompts() -> None:
    multi_step_prompt = (
        "Build and wire a Docker-backed isolated Chrome + noVNC browser session into Aureon "
        "OS's VM control layer (vm_create_session) so I can watch it live at http://localhost:7900, "
        "run ruff and pytest on your changes, and show me the exact command to open it."
    )
    assert _handle_pytest_generation(multi_step_prompt) is None

    genuine_prompt = "write a pytest unit test for add(a, b)"
    out = _handle_pytest_generation(genuine_prompt)
    assert out is not None
    assert "def test_add_integers" in out


def test_cli_dispatcher_matches_docker_vm_unity_prompts() -> None:
    assert _DOCKER_VM_BROWSER_UNITY_RE.search("leverage all its systems in unity to use all vm capabilities of the docker vm browsers")
    assert _DOCKER_VM_BROWSER_UNITY_RE.search("run docker browser unity across all systems")
    assert "aureonzorzatechnologies.pl" in UNITY_ALLOWED_DOMAINS
    args = build_docker_run_args(container_name="aureon-docker-chrome-worker-1", novnc_port=7901, webdriver_port=4445)
    assert "127.0.0.1:7901:7900" in args
    assert "127.0.0.1:4445:4444" in args


def test_live_docker_browser_vm_controller_preserves_primary_tab(tmp_path) -> None:
    st = docker_browser_status()
    if not (st.get("running") and st.get("novnc_http_status") == 200):
        pytest.skip("Live Docker Chrome VM container is not running")

    before_ping = docker_browser_keepalive_ping()
    res = run_docker_vm_primitives_and_container_probe(tmp_path)
    after_ping = docker_browser_keepalive_ping()

    assert res["ok"] is True
    assert "W3C_VERIFIED:AUREON_DOCKER_UNITY_OK" in res["w3c_dom_verification"]
    assert res["container_staged_content_files"] >= 1
    assert isinstance(DockerBrowserVMController(auto_start_container=False), DockerBrowserVMController)
    assert isinstance(VMControlDispatcher(), VMControlDispatcher)

    if before_ping.get("ok"):
        assert after_ping.get("ok") is True
        assert after_ping.get("session_id") == before_ping.get("session_id")
        assert after_ping.get("url") == before_ping.get("url")
