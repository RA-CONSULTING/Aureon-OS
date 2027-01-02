#!/usr/bin/env python3
"""DockerBrowserVMController — First-Class Docker Chrome + noVNC W3C WebDriver VM Backend.

Wires Aureon's isolated `selenium/standalone-chrome:latest` Docker browser VMs
(`aureon-docker-chrome-vm` on `127.0.0.1:7900` / `4444` and parallel worker containers
`aureon-docker-chrome-worker-<N>` on `7901+` / `4445+`) directly into `VMControlDispatcher`
and all `vm_*` Computer-Use tools (`vm_create_session(backend="docker_browser")`).

Key architectural guarantees:
  1. **Zero Session Destruction & Tab-Safe Isolation:**
     - On primary container `aureon-docker-chrome-vm`, attaches to the live WebDriver
       session in `state/docker_browser_session.json` and opens a dedicated **worker tab**
       (`POST /session/{sid}/window/new` `{"type": "tab"}`).
     - Records all pre-existing handles as `_protected_handles` so the user's signed-in
       LinkedIn tab is never navigated away from, closed, or logged out.
     - Upon `disconnect()`, closes ONLY its owned worker tab(s) and restores focus back to
       `_primary_handle`.
  2. **100% Real W3C WebDriver & Container Execution:**
     - Real PNG framebuffer screenshots (`GET /session/{sid}/screenshot`) with SHA-256 digests.
     - Real W3C Pointer Move, Click (left/right/middle/double/triple), Drag, Wheel Scroll,
       Keyboard Typing, Special Keys & Chord Hotkeys (`POST /session/{sid}/actions`).
     - Real browser tab/window listing, active window inspection, and focus switching.
     - Real guarded Linux container command execution (`docker exec -u seluser ...`) via
       `vm_execute_shell` / `vm_execute_powershell`.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import base64
import hashlib
import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image

from aureon.autonomous.vm_control.base import VMController
from aureon.integrations.docker_browser_vm import (
    DEFAULT_CONTAINER_NAME,
    DEFAULT_NOVNC_PORT,
    DEFAULT_WEBDRIVER_PORT,
    SESSION_STATE_PATH,
    _wd_req,
    docker_browser_exec_in_container,
    docker_browser_start,
    get_webdriver_session_lock,
)

_W3C_KEY_MAP: Dict[str, str] = {
    "enter": "\uE007",
    "return": "\uE006",
    "tab": "\uE004",
    "backspace": "\uE003",
    "escape": "\uE00C",
    "esc": "\uE00C",
    "space": " ",
    "delete": "\uE017",
    "home": "\uE011",
    "end": "\uE010",
    "pageup": "\uE00E",
    "page_up": "\uE00E",
    "pagedown": "\uE00F",
    "page_down": "\uE00F",
    "arrowleft": "\uE012",
    "left": "\uE012",
    "arrowup": "\uE013",
    "up": "\uE013",
    "arrowright": "\uE014",
    "right": "\uE014",
    "arrowdown": "\uE015",
    "down": "\uE015",
    "shift": "\uE008",
    "ctrl": "\uE009",
    "control": "\uE009",
    "alt": "\uE00A",
    "meta": "\uE03D",
    "cmd": "\uE03D",
    "f1": "\uE031",
    "f2": "\uE032",
    "f3": "\uE033",
    "f4": "\uE034",
    "f5": "\uE035",
    "f6": "\uE036",
    "f7": "\uE037",
    "f8": "\uE038",
    "f9": "\uE039",
    "f10": "\uE03A",
    "f11": "\uE03B",
    "f12": "\uE03C",
}

_DOCKER_CURSOR_HUD_JS = """
const x = arguments[0], y = arguments[1], txt = arguments[2] || '';
let c = document.getElementById('__aureon_docker_vm_cursor');
if (!c && document.documentElement) {
  c = document.createElement('div');
  c.id = '__aureon_docker_vm_cursor';
  c.style.cssText = [
    'position:fixed', 'left:640px', 'top:360px', 'width:22px', 'height:22px',
    'border-radius:50%', 'border:3px solid #38bdf8', 'background:rgba(56,189,248,0.22)',
    'box-shadow:0 0 0 4px rgba(56,189,248,0.16)', 'pointer-events:none', 'z-index:2147483647',
    'transform:translate(-50%,-50%)'
  ].join(';');
  document.documentElement.appendChild(c);
}
if (c) { c.style.left = x + 'px'; c.style.top = y + 'px'; }
let h = document.getElementById('__aureon_docker_vm_hud');
if (!h && document.documentElement) {
  h = document.createElement('div');
  h.id = '__aureon_docker_vm_hud';
  h.style.cssText = [
    'position:fixed', 'right:14px', 'bottom:14px', 'padding:6px 12px',
    'border-radius:999px', 'background:#0f172a', 'color:#f8fafc',
    'font:600 11.5px/1.2 Inter,system-ui,sans-serif', 'letter-spacing:0.01em',
    'box-shadow:0 8px 24px rgba(15,23,42,0.34)', 'pointer-events:none', 'z-index:2147483647',
    'border:1px solid rgba(56,189,248,0.38)'
  ].join(';');
  document.documentElement.appendChild(h);
}
if (h && txt) { h.textContent = 'AUREON DOCKER VM · ' + txt; }
return true;
"""


class DockerBrowserVMController(VMController):
    """First-class VMController driving an isolated Docker Chrome + noVNC container via W3C WebDriver."""

    def __init__(
        self,
        session_id: str | None = None,
        name: str = "aureon-docker-browser-vm",
        host: str = "",
        container_name: str = DEFAULT_CONTAINER_NAME,
        novnc_port: int = DEFAULT_NOVNC_PORT,
        webdriver_port: int = DEFAULT_WEBDRIVER_PORT,
        isolate_worker_tab: bool = True,
        auto_start_container: bool = True,
        inject_cursor_hud: bool = True,
        screen_width: int = 1440,
        screen_height: int = 900,
        **kwargs: Any,
    ):
        self._container_name = str(container_name or DEFAULT_CONTAINER_NAME)
        self._novnc_port = int(novnc_port or DEFAULT_NOVNC_PORT)
        self._webdriver_port = int(webdriver_port or DEFAULT_WEBDRIVER_PORT)
        resolved_host = host or f"127.0.0.1:{self._novnc_port} (wd:{self._webdriver_port})"
        super().__init__(session_id=session_id, name=name, host=resolved_host, dry_run=True)

        self._wd_base = f"http://127.0.0.1:{self._webdriver_port}"
        self._novnc_url = f"http://127.0.0.1:{self._novnc_port}"
        self._isolate_worker_tab = bool(isolate_worker_tab)
        self._auto_start_container = bool(auto_start_container)
        self._inject_hud_enabled = bool(inject_cursor_hud)
        self._screen_w = int(screen_width)
        self._screen_h = int(screen_height)
        self._cursor_x = self._screen_w // 2
        self._cursor_y = self._screen_h // 2

        self._wd_session_id: str = ""
        self._owns_wd_session: bool = False
        self._reused_existing_session: bool = False
        self._primary_handle: str = ""
        self._protected_handles: set[str] = set()
        self._owned_worker_handles: List[str] = []
        self._active_handle: str = ""
        self._connected: bool = False
        self._frame_count: int = 0
        self._lock = get_webdriver_session_lock()

    def _backend_name(self) -> str:
        return "docker_browser"

    # ── Session Attach & Tab-Safe Isolation ───────────────────────────────

    def connect(self) -> bool:
        if self._connected and self._wd_session_id:
            return True
        with self._lock:
            if self._auto_start_container:
                st_res = docker_browser_start(
                    container_name=self._container_name,
                    novnc_port=self._novnc_port,
                    webdriver_port=self._webdriver_port,
                    wait_seconds=35,
                )
                if not st_res.get("ok"):
                    raise RuntimeError(f"Docker Browser VM container failed to start: {st_res.get('error')}")

            is_primary_container = (
                self._container_name == DEFAULT_CONTAINER_NAME and self._webdriver_port == DEFAULT_WEBDRIVER_PORT
            )
            saved_meta: Dict[str, Any] = {}
            attached = False
            if is_primary_container and SESSION_STATE_PATH.is_file():
                try:
                    saved_meta = json.loads(SESSION_STATE_PATH.read_text(encoding="utf-8"))
                    cand_sid = str(saved_meta.get("session_id") or "")
                    if cand_sid:
                        handles_resp = _wd_req(self._wd_base, "GET", f"/session/{cand_sid}/window/handles")
                        handles = list(handles_resp.get("value") or [])
                        if handles:
                            self._wd_session_id = cand_sid
                            self._reused_existing_session = True
                            self._owns_wd_session = False
                            attached = True
                except Exception:
                    attached = False

            if not attached:
                # Check if Selenium Grid already has an active session on this container port
                existing_sid = self._discover_grid_active_session_id()
                if existing_sid:
                    self._wd_session_id = existing_sid
                    self._reused_existing_session = True
                    self._owns_wd_session = False
                else:
                    created = _wd_req(
                        self._wd_base,
                        "POST",
                        "/session",
                        {
                            "capabilities": {
                                "alwaysMatch": {
                                    "browserName": "chrome",
                                    "goog:chromeOptions": {
                                        "args": [
                                            f"--window-size={self._screen_w},{self._screen_h}",
                                            "--disable-dev-shm-usage",
                                            "--no-sandbox",
                                        ]
                                    },
                                }
                            }
                        },
                        timeout=35.0,
                    )
                    val = created.get("value") or {}
                    self._wd_session_id = str(val.get("sessionId") or created.get("sessionId") or "")
                    if not self._wd_session_id:
                        raise RuntimeError(f"Failed to create WebDriver session on {self._wd_base}")
                    self._owns_wd_session = not is_primary_container
                    self._reused_existing_session = False

            handles = list(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/window/handles").get("value") or [])
            self._protected_handles = set(handles)
            saved_prim = str(saved_meta.get("primary_handle") or "")
            if saved_prim and saved_prim in handles:
                self._primary_handle = saved_prim
            else:
                try:
                    cur_h = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/window")["value"])
                except Exception:
                    cur_h = handles[0] if handles else ""
                self._primary_handle = cur_h or (handles[0] if handles else "")

            if is_primary_container and self._wd_session_id:
                meta_out = {
                    **saved_meta,
                    "session_id": self._wd_session_id,
                    "webdriver_url": self._wd_base,
                    "novnc_url": self._novnc_url,
                    "container_name": self._container_name,
                    "primary_handle": self._primary_handle,
                }
                SESSION_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
                SESSION_STATE_PATH.write_text(json.dumps(meta_out, indent=2), encoding="utf-8")

            if self._isolate_worker_tab:
                nw = _wd_req(self._wd_base, "POST", f"/session/{self._wd_session_id}/window/new", {"type": "tab"})["value"]
                wh = str(nw["handle"])
                self._owned_worker_handles.append(wh)
                self._active_handle = wh
                _wd_req(self._wd_base, "POST", f"/session/{self._wd_session_id}/window", {"handle": wh})
                self.load_html(
                    "<!doctype html><html><head><meta charset='utf-8'><title>Aureon Docker VM Worker Tab</title></head>"
                    "<body style='margin:0;background:#080e1c;color:#f8fafc;font-family:Inter,system-ui,sans-serif;"
                    "display:grid;place-items:center;height:100vh'>"
                    "<div style='text-align:center;padding:32px;border:1px solid #243554;border-radius:16px;background:#101a2e'>"
                    "<div style='color:#38bdf8;font-size:12px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase'>"
                    f"{self._container_name} · Isolated Worker Tab</div>"
                    "<h1 style='margin:10px 0 8px;font-size:26px'>Aureon Docker Browser VM Online</h1>"
                    "<p style='margin:0;color:#94a3b8;font-size:14px'>Primary user tabs protected · W3C WebDriver Computer-Use armed</p>"
                    "</div></body></html>",
                    hud_label=f"Worker Ready ({self._container_name})",
                )
            else:
                self._active_handle = self._primary_handle

            # Probe actual viewport dimensions
            vp = self._eval_js("return [window.innerWidth || 1440, window.innerHeight || 900];")
            if isinstance(vp, list) and len(vp) == 2:
                self._screen_w = max(320, int(vp[0]))
                self._screen_h = max(240, int(vp[1]))
            self._connected = True
            return True

    def _discover_grid_active_session_id(self) -> str:
        try:
            st = _wd_req(self._wd_base, "GET", "/status", timeout=5.0)
            nodes = (st.get("value") or {}).get("nodes") or []
            for n in nodes:
                for slot in n.get("slots") or []:
                    sess = slot.get("session") or {}
                    sid = str(sess.get("sessionId") or "")
                    if sid:
                        return sid
        except Exception:
            pass
        return ""

    def _ensure_focus(self) -> None:
        if not self._wd_session_id or not self._active_handle:
            return
        _wd_req(self._wd_base, "POST", f"/session/{self._wd_session_id}/window", {"handle": self._active_handle})

    def _restore_primary_focus(self) -> None:
        if not self._wd_session_id or not self._primary_handle:
            return
        try:
            _wd_req(self._wd_base, "POST", f"/session/{self._wd_session_id}/window", {"handle": self._primary_handle})
        except Exception:
            pass

    def disconnect(self) -> None:
        with self._lock:
            if not self._wd_session_id:
                self._connected = False
                return
            # Close ONLY worker tabs owned by this controller instance, NEVER protected tabs!
            for wh in list(self._owned_worker_handles):
                if wh in self._protected_handles:
                    continue
                try:
                    handles = list(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/window/handles").get("value") or [])
                    if wh in handles and len(handles) > 1:
                        _wd_req(self._wd_base, "POST", f"/session/{self._wd_session_id}/window", {"handle": wh})
                        _wd_req(self._wd_base, "DELETE", f"/session/{self._wd_session_id}/window")
                except Exception:
                    pass
            self._owned_worker_handles.clear()

            # Restore primary handle focus so keepalive & user live view stay on primary tab
            if self._primary_handle:
                self._restore_primary_focus()

            # Delete WebDriver session ONLY if we created it on a secondary ephemeral worker container
            if self._owns_wd_session and not self._reused_existing_session:
                is_primary_container = (
                    self._container_name == DEFAULT_CONTAINER_NAME and self._webdriver_port == DEFAULT_WEBDRIVER_PORT
                )
                if not is_primary_container:
                    try:
                        _wd_req(self._wd_base, "DELETE", f"/session/{self._wd_session_id}")
                    except Exception:
                        pass
            self._connected = False

    def health_check(self) -> bool:
        if not self._wd_session_id:
            return False
        try:
            with self._lock:
                handles = list(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/window/handles").get("value") or [])
                return len(handles) > 0
        except Exception:
            return False

    # ── High-Level Browser Navigation, DOM & Accessibility Helpers ────────

    def _eval_js(self, script: str, args: List[Any] | None = None) -> Any:
        res = _wd_req(
            self._wd_base,
            "POST",
            f"/session/{self._wd_session_id}/execute/sync",
            {"script": script, "args": list(args or [])},
        )
        return res.get("value")

    def evaluate_js(self, script: str, args: List[Any] | None = None) -> Any:
        with self._lock:
            self._ensure_focus()
            return self._eval_js(script, args)

    def _inject_cursor_hud(self, status_text: str = "") -> None:
        if not self._inject_hud_enabled or not self._wd_session_id:
            return
        try:
            self._eval_js(_DOCKER_CURSOR_HUD_JS, [self._cursor_x, self._cursor_y, status_text])
        except Exception:
            pass

    def load_html(self, html_doc: str, *, hud_label: str = "", wait_s: float = 0.25) -> Dict[str, Any]:
        """Render an inline HTML document directly inside the isolated Docker Chrome worker tab."""
        with self._lock:
            self._ensure_focus()
            _wd_req(self._wd_base, "POST", f"/session/{self._wd_session_id}/url", {"url": "about:blank"})
            title = self._eval_js(
                "document.open(); document.write(arguments[0]); document.close(); "
                "window.__aureon_console_errors = []; "
                "window.addEventListener('error', e => window.__aureon_console_errors.push(String(e.message || e))); "
                "return document.title || 'inline_html';",
                [str(html_doc)],
            )
            if wait_s > 0:
                time.sleep(min(5.0, float(wait_s)))
            vp = self._eval_js("return [window.innerWidth || 1440, window.innerHeight || 900];")
            if isinstance(vp, list) and len(vp) == 2:
                self._screen_w, self._screen_h = max(320, int(vp[0])), max(240, int(vp[1]))
            if hud_label:
                self._inject_cursor_hud(hud_label)
            return {"ok": True, "title": str(title or ""), "container": self._container_name, "handle": self._active_handle}

    def navigate(
        self,
        url: str,
        *,
        hud_label: str = "",
        wait_s: float = 0.8,
        check_firewall: bool = False,
        allowed_domains: List[str] | None = None,
    ) -> Dict[str, Any]:
        """Navigate the Docker Chrome VM worker tab to an HTTPS/HTTP URL or host `file://` HTML target."""
        target = str(url or "").strip()
        if not target:
            return {"ok": False, "error": "empty_url"}

        # Seamlessly bridge host file:/// HTML fixtures into the Linux Docker container browser
        if target.lower().startswith("file:///"):
            parsed = urllib.parse.urlparse(target)
            local_p = Path(urllib.request.url2pathname(parsed.path))
            if local_p.is_file():
                html_txt = local_p.read_text(encoding="utf-8", errors="replace")
                res = self.load_html(html_txt, hud_label=hud_label, wait_s=wait_s)
                return {**res, "url": target, "bridged_host_file": str(local_p)}

        if check_firewall:
            from aureon.autonomous.vm_control.sovereign_vm_autonomy_suite import SovereignZeroTrustFirewall

            fw = SovereignZeroTrustFirewall.check_egress_url(target, allowed_domains=allowed_domains)
            if not fw.get("allowed"):
                return {"ok": False, "blocked": True, "firewall": fw, "error": f"Blocked by Zero-Trust Firewall: {fw.get('reason')}"}

        with self._lock:
            self._ensure_focus()
            _wd_req(self._wd_base, "POST", f"/session/{self._wd_session_id}/url", {"url": target}, timeout=35.0)
            if wait_s > 0:
                time.sleep(min(8.0, float(wait_s)))
            cur_url = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/url")["value"])
            title = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/title")["value"])
            vp = self._eval_js("return [window.innerWidth || 1440, window.innerHeight || 900];")
            if isinstance(vp, list) and len(vp) == 2:
                self._screen_w, self._screen_h = max(320, int(vp[0])), max(240, int(vp[1]))
            if hud_label:
                self._inject_cursor_hud(hud_label)
            return {
                "ok": True,
                "url": cur_url,
                "title": title,
                "container": self._container_name,
                "novnc_url": self._novnc_url,
                "handle": self._active_handle,
            }

    def extract_accessibility_tree(self, selector: str = "header, nav, main, section, form, input, select, textarea, button, a, h1, h2, table") -> List[Dict[str, Any]]:
        """Extract structured DOM Accessibility Tree & viewport bounding boxes from Docker Chrome."""
        with self._lock:
            self._ensure_focus()
            nodes = self._eval_js(
                "const sel = arguments[0];"
                "const els = [...document.querySelectorAll(sel)].slice(0, 120);"
                "return els.map(el => {"
                "  const r = el.getBoundingClientRect();"
                "  return {"
                "    tag: el.tagName.toLowerCase(),"
                "    id: el.id || '',"
                "    role: el.getAttribute('role') || el.tagName.toLowerCase(),"
                "    label: (el.getAttribute('aria-label') || el.innerText || el.value || '').trim().slice(0, 72),"
                "    href: el.getAttribute('href') || '',"
                "    bbox: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]"
                "  };"
                "});",
                [selector],
            )
            return list(nodes or [])

    # ── Clamp Coordinates Safely Inside Viewport ──────────────────────────

    def _clamp_xy(self, x: int, y: int) -> tuple[int, int]:
        cx = max(1, min(max(2, self._screen_w - 2), int(x)))
        cy = max(1, min(max(2, self._screen_h - 2), int(y)))
        return cx, cy

    # ── Concrete 19 VMController Actions ──────────────────────────────────

    def _do_screenshot(self, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            self._frame_count += 1
            b64 = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/screenshot", timeout=25.0)["value"])
            raw = base64.b64decode(b64)
            im = Image.open(io.BytesIO(raw))
            w, h = im.size
            self._screen_w, self._screen_h = int(w), int(h)
            save_path = kwargs.get("save_path")
            if save_path:
                sp = Path(str(save_path))
                sp.parent.mkdir(parents=True, exist_ok=True)
                sp.write_bytes(raw)
            cur_url = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/url")["value"])
            title = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/title")["value"])
            return {
                "image_b64": b64,
                "format": "png",
                "width": w,
                "height": h,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "url": cur_url,
                "title": title,
                "container_name": self._container_name,
                "novnc_url": self._novnc_url,
                "window_handle": self._active_handle,
                "frame": self._frame_count,
            }

    def _do_mouse_move(self, x: int, y: int, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            cx, cy = self._clamp_xy(x, y)
            self._cursor_x, self._cursor_y = cx, cy
            if kwargs.get("inject_hud", True):
                self._inject_cursor_hud(str(kwargs.get("hud_label") or f"Move ({cx}, {cy})"))
            _wd_req(
                self._wd_base,
                "POST",
                f"/session/{self._wd_session_id}/actions",
                {
                    "actions": [
                        {
                            "type": "pointer",
                            "id": "mouse1",
                            "parameters": {"pointerType": "mouse"},
                            "actions": [{"type": "pointerMove", "duration": 60, "x": cx, "y": cy, "origin": "viewport"}],
                        }
                    ]
                },
            )
            return {"x": cx, "y": cy, "container": self._container_name}

    def _dispatch_pointer_clicks(
        self,
        x: int | None,
        y: int | None,
        *,
        button: int = 0,
        clicks: int = 1,
        label: str = "left",
        hud_label: str = "",
        inject_hud: bool = True,
    ) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            if x is not None and y is not None:
                self._cursor_x, self._cursor_y = self._clamp_xy(x, y)
            cx, cy = self._clamp_xy(self._cursor_x, self._cursor_y)
            if inject_hud:
                self._inject_cursor_hud(hud_label or f"Click {label} ({cx}, {cy})")
            seq: List[Dict[str, Any]] = [{"type": "pointerMove", "duration": 40, "x": cx, "y": cy, "origin": "viewport"}]
            for idx in range(max(1, int(clicks))):
                if idx > 0:
                    seq.append({"type": "pause", "duration": 35})
                seq.append({"type": "pointerDown", "button": int(button)})
                seq.append({"type": "pause", "duration": 25})
                seq.append({"type": "pointerUp", "button": int(button)})
            _wd_req(
                self._wd_base,
                "POST",
                f"/session/{self._wd_session_id}/actions",
                {
                    "actions": [
                        {
                            "type": "pointer",
                            "id": "mouse1",
                            "parameters": {"pointerType": "mouse"},
                            "actions": seq,
                        }
                    ]
                },
            )
            return {"clicked": label, "x": cx, "y": cy, "clicks": clicks, "container": self._container_name}

    def _do_left_click(self, x: int | None = None, y: int | None = None, **kwargs: Any) -> Dict[str, Any]:
        return self._dispatch_pointer_clicks(
            x, y, button=0, clicks=1, label="left", hud_label=str(kwargs.get("hud_label") or ""), inject_hud=bool(kwargs.get("inject_hud", True))
        )

    def _do_right_click(self, x: int | None = None, y: int | None = None, **kwargs: Any) -> Dict[str, Any]:
        return self._dispatch_pointer_clicks(x, y, button=2, clicks=1, label="right", inject_hud=bool(kwargs.get("inject_hud", True)))

    def _do_middle_click(self, x: int | None = None, y: int | None = None, **kwargs: Any) -> Dict[str, Any]:
        return self._dispatch_pointer_clicks(x, y, button=1, clicks=1, label="middle", inject_hud=bool(kwargs.get("inject_hud", True)))

    def _do_double_click(self, x: int | None = None, y: int | None = None, **kwargs: Any) -> Dict[str, Any]:
        return self._dispatch_pointer_clicks(x, y, button=0, clicks=2, label="double", inject_hud=bool(kwargs.get("inject_hud", True)))

    def _do_triple_click(self, x: int | None = None, y: int | None = None, **kwargs: Any) -> Dict[str, Any]:
        return self._dispatch_pointer_clicks(x, y, button=0, clicks=3, label="triple", inject_hud=bool(kwargs.get("inject_hud", True)))

    def _do_left_click_drag(self, start_x: int, start_y: int, end_x: int, end_y: int, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            sx, sy = self._clamp_xy(start_x, start_y)
            ex, ey = self._clamp_xy(end_x, end_y)
            _wd_req(
                self._wd_base,
                "POST",
                f"/session/{self._wd_session_id}/actions",
                {
                    "actions": [
                        {
                            "type": "pointer",
                            "id": "mouse1",
                            "parameters": {"pointerType": "mouse"},
                            "actions": [
                                {"type": "pointerMove", "duration": 40, "x": sx, "y": sy, "origin": "viewport"},
                                {"type": "pointerDown", "button": 0},
                                {"type": "pause", "duration": 40},
                                {"type": "pointerMove", "duration": 180, "x": ex, "y": ey, "origin": "viewport"},
                                {"type": "pointerUp", "button": 0},
                            ],
                        }
                    ]
                },
            )
            self._cursor_x, self._cursor_y = ex, ey
            return {"dragged_from": [sx, sy], "dragged_to": [ex, ey], "container": self._container_name}

    def _do_scroll(self, x: int, y: int, direction: str = "down", amount: int = 3, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            cx, cy = self._clamp_xy(x, y)
            self._cursor_x, self._cursor_y = cx, cy
            dy = int(amount) * 140 * (1 if direction == "down" else -1 if direction == "up" else 0)
            dx = int(amount) * 140 * (1 if direction == "right" else -1 if direction == "left" else 0)
            try:
                _wd_req(
                    self._wd_base,
                    "POST",
                    f"/session/{self._wd_session_id}/actions",
                    {
                        "actions": [
                            {
                                "type": "wheel",
                                "id": "wheel1",
                                "actions": [{"type": "scroll", "x": cx, "y": cy, "deltaX": dx, "deltaY": dy, "duration": 80}],
                            }
                        ]
                    },
                )
            except Exception:
                self._eval_js("window.scrollBy(arguments[0], arguments[1]);", [dx, dy])
            return {"scrolled": direction, "dx": dx, "dy": dy, "x": cx, "y": cy}

    def _do_type_text(self, text: str, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            s = str(text or "")
            key_actions: List[Dict[str, Any]] = []
            for ch in s:
                mapped = _W3C_KEY_MAP.get("enter") if ch == "\n" else ch
                key_actions.append({"type": "keyDown", "value": mapped})
                key_actions.append({"type": "keyUp", "value": mapped})
            if key_actions:
                _wd_req(
                    self._wd_base,
                    "POST",
                    f"/session/{self._wd_session_id}/actions",
                    {"actions": [{"type": "key", "id": "kbd1", "actions": key_actions}]},
                )
            return {"typed": s, "chars": len(s), "container": self._container_name}

    def _do_press_key(self, key: str, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            k_raw = str(key or "").strip()
            code = _W3C_KEY_MAP.get(k_raw.lower(), k_raw[:1] if k_raw else " ")
            _wd_req(
                self._wd_base,
                "POST",
                f"/session/{self._wd_session_id}/actions",
                {
                    "actions": [
                        {
                            "type": "key",
                            "id": "kbd1",
                            "actions": [
                                {"type": "keyDown", "value": code},
                                {"type": "keyUp", "value": code},
                            ],
                        }
                    ]
                },
            )
            return {"pressed": k_raw, "container": self._container_name}

    def _do_hotkey(self, keys: List[str], **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            resolved = [_W3C_KEY_MAP.get(str(k).strip().lower(), str(k).strip()[:1]) for k in (keys or []) if str(k).strip()]
            seq: List[Dict[str, Any]] = []
            for c in resolved:
                seq.append({"type": "keyDown", "value": c})
            for c in reversed(resolved):
                seq.append({"type": "keyUp", "value": c})
            if seq:
                _wd_req(
                    self._wd_base,
                    "POST",
                    f"/session/{self._wd_session_id}/actions",
                    {"actions": [{"type": "key", "id": "kbd1", "actions": seq}]},
                )
            return {"hotkey": "+".join(str(k) for k in (keys or [])), "container": self._container_name}

    def _do_get_cursor_position(self, **kwargs: Any) -> Dict[str, Any]:
        return {"x": self._cursor_x, "y": self._cursor_y, "container": self._container_name}

    def _do_get_screen_size(self, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            vp = self._eval_js("return [window.innerWidth || 1440, window.innerHeight || 900];")
            if isinstance(vp, list) and len(vp) == 2:
                self._screen_w, self._screen_h = int(vp[0]), int(vp[1])
            return {"width": self._screen_w, "height": self._screen_h, "container": self._container_name, "novnc_url": self._novnc_url}

    def _do_list_windows(self, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            handles = list(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/window/handles").get("value") or [])
            windows: List[Dict[str, Any]] = []
            for h in handles:
                _wd_req(self._wd_base, "POST", f"/session/{self._wd_session_id}/window", {"handle": h})
                t = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/title").get("value") or "")
                u = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/url").get("value") or "")
                windows.append(
                    {
                        "handle": h,
                        "title": t,
                        "url": u,
                        "active": h == self._active_handle,
                        "protected_primary": h in self._protected_handles,
                    }
                )
            self._ensure_focus()
            return {"windows": windows, "count": len(windows), "container": self._container_name}

    def _do_get_active_window(self, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            self._ensure_focus()
            t = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/title").get("value") or "")
            u = str(_wd_req(self._wd_base, "GET", f"/session/{self._wd_session_id}/url").get("value") or "")
            return {
                "handle": self._active_handle,
                "title": t,
                "url": u,
                "protected_primary": self._active_handle in self._protected_handles,
                "container": self._container_name,
            }

    def _do_focus_window(self, title: str, **kwargs: Any) -> Dict[str, Any]:
        allow_protected = bool(kwargs.get("allow_protected", False))
        needle = str(title or "").strip().lower()
        with self._lock:
            listing = self._do_list_windows()
            for w in listing["windows"]:
                if w["protected_primary"] and not allow_protected:
                    continue
                if needle in w["title"].lower() or needle in w["url"].lower() or needle == w["handle"].lower():
                    self._active_handle = str(w["handle"])
                    self._ensure_focus()
                    return {"focused": w["title"], "handle": self._active_handle, "url": w["url"]}
            self._ensure_focus()
            return {"focused": None, "requested": title, "note": "Protected primary tabs excluded unless allow_protected=True"}

    def _do_execute_shell(self, command: str, timeout: int = 30, **kwargs: Any) -> Dict[str, Any]:
        return docker_browser_exec_in_container(
            command,
            container_name=self._container_name,
            timeout=timeout,
        )

    def _do_execute_powershell(self, command: str, timeout: int = 30, **kwargs: Any) -> Dict[str, Any]:
        # Inside Linux `selenium/standalone-chrome`, route via bash with explicit runtime metadata
        res = docker_browser_exec_in_container(
            command,
            container_name=self._container_name,
            timeout=timeout,
        )
        return {**res, "shell_adapter": "linux_container_bash"}


__all__ = ["DockerBrowserVMController"]
