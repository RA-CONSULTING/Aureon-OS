#!/usr/bin/env python3
"""Tests for Aureon-OS Docker Chrome + noVNC Browser VM Manager."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.integrations.docker_browser_vm import (
    CONTAINER_CONTENT_PATH,
    build_docker_run_args,
)


def test_build_docker_run_args_loopback_and_readonly_mount(tmp_path: Path) -> None:
    args = build_docker_run_args(content_dir=tmp_path)
    joined = " ".join(args)
    assert "127.0.0.1:7900:7900" in joined
    assert "127.0.0.1:4444:4444" in joined
    assert "--shm-size=2g" in joined
    assert f":{CONTAINER_CONTENT_PATH}:ro" in joined
    assert "selenium/standalone-chrome:latest" in args


def test_unified_toolbox_registers_docker_browser_vm_tools() -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    keys = set(tb._entries.keys())
    assert {
        "vm_docker_browser_start",
        "vm_docker_browser_status",
        "vm_docker_browser_stop",
    }.issubset(keys)
