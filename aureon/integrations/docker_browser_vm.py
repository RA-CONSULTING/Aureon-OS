#!/usr/bin/env python3
"""Aureon-OS Isolated Docker Chrome + noVNC Browser VM & Multi-Container Pool Manager.

Launches and coordinates isolated `selenium/standalone-chrome:latest` Docker containers
bound strictly to localhost:
  - Primary container (`aureon-docker-chrome-vm`):
      * `127.0.0.1:7900` -> live noVNC desktop viewer
      * `127.0.0.1:4444` -> W3C WebDriver endpoint (holds user-authenticated session
        such as LinkedIn in `state/docker_browser_session.json`)
  - Secondary parallel worker pool (`aureon-docker-chrome-worker-<N>`):
      * `127.0.0.1:(7900 + N)` -> dedicated worker noVNC desktop viewer
      * `127.0.0.1:(4444 + N)` -> dedicated worker W3C WebDriver endpoint

`state/autonomous_content_queue` is mounted read-only at `/home/seluser/aureon_content`
across every container so staged 1080p MP4 videos, thumbnails, SRT captions, and LinkedIn
post packs are accessible inside the isolated Linux Chrome environment.

Security posture:
  - Bound strictly to loopback (`127.0.0.1`) — never exposed to LAN/WAN.
  - User signs in directly inside the live Chrome window (zero raw social passwords stored,
    zero 2FA/CAPTCHA bypasses).
  - Primary logged-in tab is protected via `primary_handle` tracking and thread-safe locking
    so worker tabs never overwrite or log out user sessions.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONTAINER_NAME = "aureon-docker-chrome-vm"
WORKER_CONTAINER_PREFIX = "aureon-docker-chrome-worker-"
DEFAULT_IMAGE = "selenium/standalone-chrome:latest"
DEFAULT_NOVNC_PORT = 7900
DEFAULT_WEBDRIVER_PORT = 4444
DEFAULT_CONTENT_DIR = REPO_ROOT / "state" / "autonomous_content_queue"
CONTAINER_CONTENT_PATH = "/home/seluser/aureon_content"
SESSION_STATE_PATH = REPO_ROOT / "state" / "docker_browser_session.json"
WORKER_POOL_STATE_PATH = REPO_ROOT / "state" / "docker_browser_worker_pool.json"

_WEBDRIVER_SESSION_LOCK = threading.RLock()

_BLOCKED_CONTAINER_SHELL_RE = re.compile(
    r"(?:rm\s+-rf\s+/|mkfs\b|shutdown\b|reboot\b|:\(\)\s*\{|/etc/shadow|169\.254\.169\.254|"
    r"curl\s+[^\n]*\|\s*(?:ba)?sh)",
    re.I,
)

LINKEDIN_CHANNEL_URLS: Dict[str, str] = {
    "gary_profile": "https://www.linkedin.com/feed/",
    "aureon_zorza": "https://www.linkedin.com/company/146934018/admin/",
    "src_engineering": "https://www.linkedin.com/company/146947943/admin/",
}


def get_webdriver_session_lock() -> threading.RLock:
    """Return the process-wide re-entrant lock serializing tab switching on shared WebDriver sessions."""
    return _WEBDRIVER_SESSION_LOCK


def _docker_exe() -> str:
    return shutil.which("docker") or "docker"


def _run_docker(args: List[str], *, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_docker_exe(), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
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
        "novnc_port": int(novnc_port),
        "webdriver_port": int(webdriver_port),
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
    """Start (or reuse) an isolated Docker Chrome + noVNC browser VM and wait for readiness."""
    if not shutil.which("docker"):
        return {"ok": False, "error": "docker CLI not found"}
    host_dir = Path(content_dir) if content_dir else DEFAULT_CONTENT_DIR
    host_dir.mkdir(parents=True, exist_ok=True)

    cur = docker_browser_status(container_name=container_name, novnc_port=novnc_port, webdriver_port=webdriver_port)
    if cur.get("running") and cur.get("novnc_http_status") == 200 and cur.get("webdriver_http_status") == 200:
        return {**cur, "action": "already_running", "open_url": f"http://localhost:{int(novnc_port)}"}

    if cur.get("state") in ("exited", "created", "paused"):
        st = _run_docker(["start", container_name], timeout=60)
        if st.returncode != 0:
            return {"ok": False, "error": f"docker start failed: {st.stderr.strip()[:300]}"}
        action = "restarted"
    elif not cur.get("running"):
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
    else:
        action = "warming_up"

    deadline = time.time() + max(5, int(wait_seconds))
    final = cur
    while time.time() < deadline:
        final = docker_browser_status(container_name=container_name, novnc_port=novnc_port, webdriver_port=webdriver_port)
        if final.get("novnc_http_status") == 200 and final.get("webdriver_http_status") == 200:
            break
        time.sleep(1.2)
    return {
        **final,
        "ok": bool(final.get("running") and final.get("novnc_http_status") == 200 and final.get("webdriver_http_status") == 200),
        "action": action,
        "open_url": f"http://localhost:{int(novnc_port)}",
    }


def docker_browser_stop(
    *,
    container_name: str = DEFAULT_CONTAINER_NAME,
    remove: bool = False,
) -> Dict[str, Any]:
    """Stop (and optionally remove) an isolated Docker Chrome + noVNC container."""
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


def docker_browser_exec_in_container(
    command: str,
    *,
    container_name: str = DEFAULT_CONTAINER_NAME,
    timeout: int = 25,
    max_output_bytes: int = 4096,
) -> Dict[str, Any]:
    """Execute a guarded shell command inside the isolated Linux Docker VM container (`seluser`)."""
    cmd_text = str(command or "").strip()
    if not cmd_text:
        return {"ok": False, "returncode": -1, "error": "empty_command"}
    if _BLOCKED_CONTAINER_SHELL_RE.search(cmd_text):
        raise PermissionError("Zero-Trust Docker VM Guard blocked unsafe container command.")
    if not shutil.which("docker"):
        return {"ok": False, "returncode": -1, "error": "docker CLI not found"}
    t0 = time.perf_counter()
    proc = subprocess.run(
        [_docker_exe(), "exec", "-u", "seluser", container_name, "bash", "-lc", cmd_text],
        capture_output=True,
        timeout=max(2, min(90, int(timeout))),
        check=False,
    )
    raw_out = proc.stdout or b""
    raw_err = proc.stderr or b""
    out_s = raw_out[:max_output_bytes].decode("utf-8", errors="replace")
    err_s = raw_err[:max_output_bytes].decode("utf-8", errors="replace")
    return {
        "ok": proc.returncode == 0,
        "container_name": container_name,
        "user": "seluser",
        "returncode": int(proc.returncode),
        "stdout": out_s,
        "stderr": err_s,
        "output_truncated": len(raw_out) > max_output_bytes,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }


def docker_browser_spawn_worker_pool(
    *,
    worker_count: int = 1,
    base_novnc_port: int = 7901,
    base_webdriver_port: int = 4445,
    wait_seconds: int = 35,
) -> Dict[str, Any]:
    """Provision N secondary loopback-only Docker Chrome + noVNC worker containers for parallel VM fleets."""
    count = max(1, min(4, int(worker_count)))
    workers: List[Dict[str, Any]] = []
    for idx in range(1, count + 1):
        cname = f"{WORKER_CONTAINER_PREFIX}{idx}"
        nport = int(base_novnc_port) + (idx - 1)
        wport = int(base_webdriver_port) + (idx - 1)
        started = docker_browser_start(
            container_name=cname,
            novnc_port=nport,
            webdriver_port=wport,
            wait_seconds=wait_seconds,
        )
        workers.append(
            {
                "worker_index": idx,
                "container_name": cname,
                "novnc_port": nport,
                "webdriver_port": wport,
                "novnc_url": f"http://127.0.0.1:{nport}",
                "webdriver_url": f"http://127.0.0.1:{wport}",
                "ok": bool(started.get("ok")),
                "action": started.get("action"),
            }
        )
    payload = {
        "ok": all(w["ok"] for w in workers),
        "worker_count": len(workers),
        "workers": workers,
        "primary_container_preserved": DEFAULT_CONTAINER_NAME,
    }
    WORKER_POOL_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    WORKER_POOL_STATE_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def docker_browser_list_pool() -> Dict[str, Any]:
    """Inspect the primary Docker Chrome VM plus any active secondary worker containers."""
    primary = docker_browser_status()
    workers: List[Dict[str, Any]] = []
    if shutil.which("docker"):
        ps = _run_docker(["ps", "-a", "--filter", f"name={WORKER_CONTAINER_PREFIX}", "--format", "{{.Names}}"], timeout=15)
        names = sorted(n.strip() for n in (ps.stdout or "").splitlines() if n.strip().startswith(WORKER_CONTAINER_PREFIX))
        for cname in names:
            m = re.search(r"(\d+)$", cname)
            idx = int(m.group(1)) if m else 1
            nport = 7900 + idx
            wport = 4444 + idx
            workers.append(docker_browser_status(container_name=cname, novnc_port=nport, webdriver_port=wport))
    return {
        "ok": bool(primary.get("ok")),
        "primary": primary,
        "workers_total": len(workers),
        "workers_running": sum(1 for w in workers if w.get("running")),
        "workers": workers,
    }


def docker_browser_stop_workers(*, remove: bool = True) -> Dict[str, Any]:
    """Stop (and optionally remove) ONLY secondary worker containers, never touching primary `aureon-docker-chrome-vm`."""
    pool = docker_browser_list_pool()
    stopped: List[Dict[str, Any]] = []
    for w in pool.get("workers") or []:
        cname = str(w.get("container_name") or "")
        if not cname or cname == DEFAULT_CONTAINER_NAME:
            continue
        stopped.append(docker_browser_stop(container_name=cname, remove=remove))
    return {
        "ok": all(s.get("ok") for s in stopped),
        "stopped_count": len(stopped),
        "stopped": stopped,
        "primary_untouched": True,
    }


def _wd_req(
    base: str,
    method: str,
    path: str,
    body: Dict[str, Any] | None = None,
    *,
    timeout: float = 25.0,
) -> Dict[str, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as he:
        detail = ""
        try:
            detail = he.read().decode("utf-8", errors="replace")[:320]
        except Exception:
            pass
        raise RuntimeError(f"WebDriver HTTP {he.code} on {method} {path}: {detail}") from he


def _recover_or_select_primary_handle(base: str, sid: str, saved_state: Dict[str, Any]) -> str:
    """Ensure a valid window handle is focused, preferring `primary_handle` / LinkedIn tab."""
    handles = list(_wd_req(base, "GET", f"/session/{sid}/window/handles").get("value") or [])
    if not handles:
        return ""
    preferred = str(saved_state.get("primary_handle") or "")
    if preferred and preferred in handles:
        return preferred
    return str(handles[0])


def docker_browser_keepalive_ping() -> Dict[str, Any]:
    """Ping the active Selenium WebDriver session so the 300s idle timeout does not drop a logged-in tab."""
    if not SESSION_STATE_PATH.is_file():
        return {"ok": False, "error": "no_saved_session"}
    with _WEBDRIVER_SESSION_LOCK:
        st = json.loads(SESSION_STATE_PATH.read_text(encoding="utf-8"))
        sid = str(st.get("session_id") or "")
        base = str(st.get("webdriver_url") or f"http://127.0.0.1:{DEFAULT_WEBDRIVER_PORT}")
        try:
            try:
                url = str(_wd_req(base, "GET", f"/session/{sid}/url")["value"])
                title = str(_wd_req(base, "GET", f"/session/{sid}/title")["value"])
            except Exception:
                h = _recover_or_select_primary_handle(base, sid, st)
                if not h:
                    raise
                _wd_req(base, "POST", f"/session/{sid}/window", {"handle": h})
                url = str(_wd_req(base, "GET", f"/session/{sid}/url")["value"])
                title = str(_wd_req(base, "GET", f"/session/{sid}/title")["value"])
            if "linkedin.com" in url and not st.get("primary_handle"):
                cur_h = str(_wd_req(base, "GET", f"/session/{sid}/window")["value"])
                st["primary_handle"] = cur_h
                SESSION_STATE_PATH.write_text(json.dumps(st, indent=2), encoding="utf-8")
            return {"ok": True, "session_id": sid, "url": url, "title": title}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "session_id": sid, "error": f"{type(exc).__name__}: {str(exc)[:140]}"}


def docker_browser_linkedin_publish(post_text: str, *, channel: str = "gary_profile") -> Dict[str, Any]:
    """Publish a first-party update inside the user-signed-in Docker Chrome LinkedIn session (profile or company page)."""
    if not post_text.strip():
        return {"ok": False, "error": "empty_post_text"}
    with _WEBDRIVER_SESSION_LOCK:
        ping = docker_browser_keepalive_ping()
        if not ping.get("ok"):
            return {"ok": False, "status": "NO_ACTIVE_DOCKER_SESSION", "error": ping.get("error")}
        st = json.loads(SESSION_STATE_PATH.read_text(encoding="utf-8"))
        sid = str(st["session_id"])
        base = str(st.get("webdriver_url") or f"http://127.0.0.1:{DEFAULT_WEBDRIVER_PORT}")
        target_url = LINKEDIN_CHANNEL_URLS.get(channel, LINKEDIN_CHANNEL_URLS["gary_profile"])
        try:
            prim_h = _recover_or_select_primary_handle(base, sid, st)
            if prim_h:
                _wd_req(base, "POST", f"/session/{sid}/window", {"handle": prim_h})
            _wd_req(base, "POST", f"/session/{sid}/url", {"url": target_url})
            time.sleep(3.5)
            cur_url = str(_wd_req(base, "GET", f"/session/{sid}/url")["value"])
            if "linkedin.com/login" in cur_url or "linkedin.com/uas" in cur_url:
                return {"ok": False, "status": "NOT_LOGGED_IN_LINKEDIN", "channel": channel, "url": cur_url}
            clicked = _wd_req(
                base,
                "POST",
                f"/session/{sid}/execute/sync",
                {
                    "script": (
                        'const el = document.querySelector(\'[aria-label="Start a post"]\') '
                        '|| Array.from(document.querySelectorAll(\'button,[role="button"]\')).find('
                        "b => /^(start a post|create)$/i.test((b.innerText || '').trim())); "
                        "if (!el) return false; el.click(); return true;"
                    ),
                    "args": [],
                },
            )["value"]
            if not clicked:
                return {"ok": False, "status": "COMPOSER_BUTTON_NOT_FOUND"}
            time.sleep(2.0)
            el = _wd_req(
                base,
                "POST",
                f"/session/{sid}/element",
                {"using": "css selector", "value": "[role='textbox'], [contenteditable='true']"},
            )
            eid = list(el["value"].values())[0]
            _wd_req(base, "POST", f"/session/{sid}/element/{eid}/click", {})
            time.sleep(0.4)
            _wd_req(base, "POST", f"/session/{sid}/element/{eid}/value", {"text": post_text})
            time.sleep(1.5)
            posted = _wd_req(
                base,
                "POST",
                f"/session/{sid}/execute/sync",
                {
                    "script": (
                        "const b = Array.from(document.querySelectorAll('button')).find("
                        "x => (x.innerText||'').trim() === 'Post' && !x.disabled); "
                        "if (!b) return false; b.click(); return true;"
                    ),
                    "args": [],
                },
            )["value"]
            time.sleep(3.0)
            return {
                "ok": bool(posted),
                "status": "PUBLISHED_LIVE_DOCKER_VM" if posted else "POST_BUTTON_NOT_FOUND",
                "session_id": sid,
                "channel": channel,
            }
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
    "SESSION_STATE_PATH",
    "WORKER_CONTAINER_PREFIX",
    "WORKER_POOL_STATE_PATH",
    "_wd_req",
    "build_docker_run_args",
    "docker_browser_exec_in_container",
    "docker_browser_keepalive_ping",
    "docker_browser_linkedin_publish",
    "docker_browser_list_pool",
    "docker_browser_spawn_worker_pool",
    "docker_browser_start",
    "docker_browser_status",
    "docker_browser_stop",
    "docker_browser_stop_workers",
    "get_webdriver_session_lock",
]
