#!/usr/bin/env python3
"""Aureon-OS Isolated Docker Chrome + noVNC Browser VM Manager.

Launches an isolated `selenium/standalone-chrome:latest` Docker container bound
strictly to localhost (`127.0.0.1:7900` for the live noVNC browser desktop and
`127.0.0.1:4444` for WebDriver), with `state/autonomous_content_queue` mounted
read-only at `/home/seluser/aureon_content` so staged 1080p MP4 videos,
thumbnails, SRT captions, and LinkedIn post packs are ready for upload.

Security posture:
  - Bound strictly to loopback (`127.0.0.1`) — never exposed to the LAN/internet.
  - User signs in directly inside the live Chrome window (zero passwords stored,
    zero 2FA/CAPTCHA bypasses).
  - Content directory mounted read-only (`:ro`).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import shutil
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONTAINER_NAME = "aureon-docker-chrome-vm"
DEFAULT_IMAGE = "selenium/standalone-chrome:latest"
DEFAULT_NOVNC_PORT = 7900
DEFAULT_WEBDRIVER_PORT = 4444
DEFAULT_CONTENT_DIR = REPO_ROOT / "state" / "autonomous_content_queue"
CONTAINER_CONTENT_PATH = "/home/seluser/aureon_content"


def _docker_exe() -> str:
    return shutil.which("docker") or "docker"


def _run_docker(args: List[str], *, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_docker_exe(), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def build_docker_run_args(
    *,
    container_name: str = DEFAULT_CONTAINER_NAME,
    image: str = DEFAULT_IMAGE,
    novnc_port: int = DEFAULT_NOVNC_PORT,
    webdriver_port: int = DEFAULT_WEBDRIVER_PORT,
    content_dir: Path | str | None = None,
) -> List[str]:
    """Build deterministic loopback-only `docker run` arguments."""
    host_dir = Path(content_dir) if content_dir else DEFAULT_CONTENT_DIR
    return [
        "run",
        "-d",
        "--name",
        container_name,
        "--shm-size=2g",
        "-p",
        f"127.0.0.1:{int(novnc_port)}:7900",
        "-p",
        f"127.0.0.1:{int(webdriver_port)}:4444",
        "-e",
        "SE_VNC_NO_PASSWORD=1",
        "-e",
        "SE_SCREEN_WIDTH=1440",
        "-e",
        "SE_SCREEN_HEIGHT=900",
        "-v",
        f"{host_dir.resolve()}:{CONTAINER_CONTENT_PATH}:ro",
        image,
    ]


def _probe_http(url: str, *, timeout: float = 3.0) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return int(getattr(resp, "status", 0))
    except Exception:
        return 0


def docker_browser_status(
    *,
    container_name: str = DEFAULT_CONTAINER_NAME,
    novnc_port: int = DEFAULT_NOVNC_PORT,
    webdriver_port: int = DEFAULT_WEBDRIVER_PORT,
) -> Dict[str, Any]:
    """Inspect Docker Engine, container state, and live noVNC/WebDriver HTTP readiness."""
    if not shutil.which("docker"):
        return {"ok": False, "docker_available": False, "running": False, "error": "docker CLI not found"}
    ins = _run_docker(["inspect", "-f", "{{.State.Status}}", container_name], timeout=15)
    exists = ins.returncode == 0
    state = ins.stdout.strip() if exists else "absent"
    running = state == "running"
    novnc_http = _probe_http(f"http://127.0.0.1:{int(novnc_port)}/") if running else 0
    wd_http = _probe_http(f"http://127.0.0.1:{int(webdriver_port)}/status") if running else 0
    return {
        "ok": True,
        "docker_available": True,
        "container_name": container_name,
        "state": state,
        "running": running,
        "novnc_url": f"http://127.0.0.1:{int(novnc_port)}",
        "novnc_http_status": novnc_http,
        "webdriver_url": f"http://127.0.0.1:{int(webdriver_port)}",
        "webdriver_http_status": wd_http,
        "content_mount": f"{DEFAULT_CONTENT_DIR} -> {CONTAINER_CONTENT_PATH} (ro)",
    }


def docker_browser_start(
    *,
    container_name: str = DEFAULT_CONTAINER_NAME,
    image: str = DEFAULT_IMAGE,
    novnc_port: int = DEFAULT_NOVNC_PORT,
    webdriver_port: int = DEFAULT_WEBDRIVER_PORT,
    content_dir: Path | str | None = None,
    wait_seconds: int = 30,
) -> Dict[str, Any]:
    """Start (or reuse) the isolated Docker Chrome + noVNC browser VM and wait for port 7900."""
    if not shutil.which("docker"):
        return {"ok": False, "error": "docker CLI not found"}
    host_dir = Path(content_dir) if content_dir else DEFAULT_CONTENT_DIR
    host_dir.mkdir(parents=True, exist_ok=True)

    cur = docker_browser_status(container_name=container_name, novnc_port=novnc_port, webdriver_port=webdriver_port)
    if cur.get("running") and cur.get("novnc_http_status") == 200:
        return {**cur, "action": "already_running"}

    if cur.get("state") in ("exited", "created", "paused"):
        st = _run_docker(["start", container_name], timeout=60)
        if st.returncode != 0:
            return {"ok": False, "error": f"docker start failed: {st.stderr.strip()[:300]}"}
        action = "restarted"
    else:
        run_args = build_docker_run_args(
            container_name=container_name,
            image=image,
            novnc_port=novnc_port,
            webdriver_port=webdriver_port,
            content_dir=host_dir,
        )
        run = _run_docker(run_args, timeout=360)
        if run.returncode != 0:
            return {"ok": False, "error": f"docker run failed: {run.stderr.strip()[:400]}"}
        action = "created_and_started"

    deadline = time.time() + max(5, int(wait_seconds))
    final = cur
    while time.time() < deadline:
        final = docker_browser_status(container_name=container_name, novnc_port=novnc_port, webdriver_port=webdriver_port)
        if final.get("novnc_http_status") == 200:
            break
        time.sleep(1.5)
    return {
        **final,
        "ok": bool(final.get("running") and final.get("novnc_http_status") == 200),
        "action": action,
        "open_url": f"http://localhost:{int(novnc_port)}",
    }


def docker_browser_stop(
    *,
    container_name: str = DEFAULT_CONTAINER_NAME,
    remove: bool = False,
) -> Dict[str, Any]:
    """Stop (and optionally remove) the isolated Docker Chrome + noVNC container."""
    if not shutil.which("docker"):
        return {"ok": False, "error": "docker CLI not found"}
    st = _run_docker(["stop", container_name], timeout=60)
    if remove:
        _run_docker(["rm", "-f", container_name], timeout=30)
    return {
        "ok": st.returncode == 0 or "No such container" in st.stderr,
        "container_name": container_name,
        "removed": bool(remove),
        "stdout": st.stdout.strip(),
        "stderr": st.stderr.strip()[:200],
    }


__all__ = [
    "CONTAINER_CONTENT_PATH",
    "DEFAULT_CONTAINER_NAME",
    "DEFAULT_CONTENT_DIR",
    "DEFAULT_IMAGE",
    "DEFAULT_NOVNC_PORT",
    "DEFAULT_WEBDRIVER_PORT",
    "build_docker_run_args",
    "docker_browser_start",
    "docker_browser_status",
    "docker_browser_stop",
]
