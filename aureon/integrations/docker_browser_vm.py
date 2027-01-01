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

import json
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


SESSION_STATE_PATH = REPO_ROOT / "state" / "docker_browser_session.json"
LINKEDIN_CHANNEL_URLS: Dict[str, str] = {
    "gary_profile": "https://www.linkedin.com/feed/",
    "aureon_zorza": "https://www.linkedin.com/company/146934018/admin/",
    "src_engineering": "https://www.linkedin.com/company/146947943/admin/",
}


def _wd_req(base: str, method: str, path: str, body: Dict[str, Any] | None = None, *, timeout: float = 20.0) -> Dict[str, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def docker_browser_keepalive_ping() -> Dict[str, Any]:
    """Ping the active Selenium WebDriver session so the 300s idle timeout does not drop a logged-in tab."""
    if not SESSION_STATE_PATH.is_file():
        return {"ok": False, "error": "no_saved_session"}
    st = json.loads(SESSION_STATE_PATH.read_text(encoding="utf-8"))
    sid = str(st.get("session_id") or "")
    base = str(st.get("webdriver_url") or f"http://127.0.0.1:{DEFAULT_WEBDRIVER_PORT}")
    try:
        url = str(_wd_req(base, "GET", f"/session/{sid}/url")["value"])
        title = str(_wd_req(base, "GET", f"/session/{sid}/title")["value"])
        return {"ok": True, "session_id": sid, "url": url, "title": title}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "session_id": sid, "error": f"{type(exc).__name__}: {str(exc)[:140]}"}


def docker_browser_linkedin_publish(post_text: str, *, channel: str = "gary_profile") -> Dict[str, Any]:
    """Publish a first-party update inside the user-signed-in Docker Chrome LinkedIn session (profile or company page)."""
    if not post_text.strip():
        return {"ok": False, "error": "empty_post_text"}
    ping = docker_browser_keepalive_ping()
    if not ping.get("ok"):
        return {"ok": False, "status": "NO_ACTIVE_DOCKER_SESSION", "error": ping.get("error")}
    st = json.loads(SESSION_STATE_PATH.read_text(encoding="utf-8"))
    sid = str(st["session_id"])
    base = str(st.get("webdriver_url") or f"http://127.0.0.1:{DEFAULT_WEBDRIVER_PORT}")
    target_url = LINKEDIN_CHANNEL_URLS.get(channel, LINKEDIN_CHANNEL_URLS["gary_profile"])
    try:
        _wd_req(base, "POST", f"/session/{sid}/url", {"url": target_url})
        time.sleep(3.5)
        cur_url = str(_wd_req(base, "GET", f"/session/{sid}/url")["value"])
        if "linkedin.com/login" in cur_url or "linkedin.com/uas" in cur_url:
            return {"ok": False, "status": "NOT_LOGGED_IN_LINKEDIN", "channel": channel, "url": cur_url}
        clicked = _wd_req(base, "POST", f"/session/{sid}/execute/sync", {
            "script": "const el = document.querySelector('[aria-label=\"Start a post\"]') || Array.from(document.querySelectorAll('button,[role=\"button\"]')).find(b => /^(start a post|create)$/i.test((b.innerText || '').trim())); if (!el) return false; el.click(); return true;",
            "args": [],
        })["value"]
        if not clicked:
            return {"ok": False, "status": "COMPOSER_BUTTON_NOT_FOUND"}
        time.sleep(2.0)
        el = _wd_req(base, "POST", f"/session/{sid}/element", {"using": "css selector", "value": "[role='textbox'], [contenteditable='true']"})
        eid = list(el["value"].values())[0]
        _wd_req(base, "POST", f"/session/{sid}/element/{eid}/click", {})
        time.sleep(0.4)
        _wd_req(base, "POST", f"/session/{sid}/element/{eid}/value", {"text": post_text})
        time.sleep(1.5)
        posted = _wd_req(base, "POST", f"/session/{sid}/execute/sync", {
            "script": "const b = Array.from(document.querySelectorAll('button')).find(x => (x.innerText||'').trim() === 'Post' && !x.disabled); if (!b) return false; b.click(); return true;",
            "args": [],
        })["value"]
        time.sleep(3.0)
        return {"ok": bool(posted), "status": "PUBLISHED_LIVE_DOCKER_VM" if posted else "POST_BUTTON_NOT_FOUND", "session_id": sid}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": "DOCKER_PUBLISH_ERROR", "error": f"{type(exc).__name__}: {str(exc)[:180]}"}


__all__ = [
    "CONTAINER_CONTENT_PATH",
    "DEFAULT_CONTAINER_NAME",
    "DEFAULT_CONTENT_DIR",
    "DEFAULT_IMAGE",
    "DEFAULT_NOVNC_PORT",
    "DEFAULT_WEBDRIVER_PORT",
    "LINKEDIN_CHANNEL_URLS",
    "build_docker_run_args",
    "docker_browser_start",
    "docker_browser_status",
    "docker_browser_keepalive_ping",
    "docker_browser_linkedin_publish",
    "docker_browser_stop",
]
