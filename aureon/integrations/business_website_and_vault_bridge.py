#!/usr/bin/env python3
"""Aureon Sovereign OS-Encrypted Vault & Home.pl Corporate Website Bridge.

(`aureon/integrations/business_website_and_vault_bridge.py`)

Unifies two critical pieces of R&A Consulting and Brokerage Services Ltd (`NI696693` ·
Aureon Zorza Technologies) business operations with strict Zero-Trust security:

1. **OS-Encrypted Credential Vault (`SovereignCredentialVault`):**
   - Stores business service credentials (such as Home.pl FTPS deployment accounts or
     custom-domain IMAP/SMTP mailbox logins) exclusively inside **Windows Credential
     Manager** (`win32cred`, OS-encrypted per Windows user via DPAPI) under the target
     namespace `AureonOS/Business/<service>`.
   - **Never** writes credentials to `.env`, JSON files, git repositories, receipts, or logs.
   - **Never** returns plaintext secrets from status/inspection methods — only masked
     readiness metadata (`configured`, `host`, `port`, `mode`, `remote_root`, `user_set`).

2. **Corporate Website & Home.pl Release Bridge (`SovereignCorporateWebsiteBridge`):**
   - Wires Aureon's real corporate website source tree (`website/` for
     `https://aureonzorzatechnologies.pl/`) and canonical Home.pl scripts
     (`scripts/website/audit_site.py`, `build_package.py`, `ftp_deploy.py`, `readback.py`)
     directly into Aureon-OS's 7-layer autonomous toolbox and CLI.
   - Audits local `website/` (`correctness | SEO | a11y | perf`), measures live vs. local
     drift against `https://aureonzorzatechnologies.pl/`, builds deterministic commit-bound
     SHA-256 Home.pl release packages, previews FTPS upload plans (`--dry-run`), and injects
     OS-vault FTPS credentials strictly in-memory for authorized Home.pl deployments.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
WEBSITE_ROOT = REPO_ROOT / "website"
DEFAULT_RELEASE_OUT = REPO_ROOT / "state" / "website_releases"
VAULT_PREFIX = "AureonOS/Business/"

HOMEPL_REQUIRED_KEYS = (
    "HOMEPL_FTPS_HOST",
    "HOMEPL_FTPS_USER",
    "HOMEPL_FTPS_PASSWORD",
    "HOMEPL_FTPS_REMOTE_ROOT",
    "HOMEPL_FTPS_PORT",
    "HOMEPL_FTPS_MODE",
)

MAILBOX_REQUIRED_KEYS = (
    "BUSINESS_IMAP_HOST",
    "BUSINESS_SMTP_HOST",
    "BUSINESS_MAIL_USER",
    "BUSINESS_MAIL_PASSWORD",
)

SUMUP_REQUIRED_KEYS = (
    "SUMUP_API_KEY",
)

LINKEDIN_REQUIRED_KEYS = (
    "LINKEDIN_ACCESS_TOKEN",
)

YOUTUBE_REQUIRED_KEYS = (
    "YOUTUBE_CLIENT_ID",
    "YOUTUBE_CLIENT_SECRET",
    "YOUTUBE_REFRESH_TOKEN",
)

# Verified live against Gary Leckey's signed-in home.pl CloudBlue Commerce panel (Account 1762358).
# Strictly non-secret infrastructure metadata — zero passwords or tokens!
HOMEPL_INFRASTRUCTURE_CATALOG: Dict[str, Any] = {
    "provider": "home.pl (CloudBlue Commerce)",
    "account_id": "1762358",
    "panel_url": "https://cp.home.pl/ccp/v/pa/ccp-dashboard/dashboard",
    "services": {
        "serwer2636460": {
            "plan": "Hosting Biznes Apache",
            "subscription_id": "8440269",
            "host": "serwer2636460.hosting-home.pl",
            "ip": "46.242.242.120",
            "ftps_port_implicit": 990,
            "ftp_port_explicit": 21,
            "imap_ssl_port": 993,
            "smtp_ssl_port": 465,
            "smtp_starttls_port": 587,
            "ssh_enabled": True,
            "php_version": "8.3",
            "storage_gb_total": 100,
            "mysql8_quota": 50,
            "postgresql_quota": 5,
            "mysql8_admin_url": "https://serwer2636460.hosting-home.pl/sql?server=mysql8",
            "postgresql_admin_url": "https://serwer2636460.hosting-home.pl/psql",
            "expires": "2027-07-09",
        },
        "poczta2679589": {
            "plan": "Poczta Standard 5",
            "subscription_id": "8440088",
            "host": "poczta2679589.home.pl",
            "imap_ssl_port": 993,
            "smtp_ssl_port": 465,
            "storage_gb_total": 10,
            "mailbox_quota": 5,
        },
    },
    "domains": [
        {"domain": "aureonzorzatechnologies.pl", "service": "serwer2636460", "document_root": "/", "dns_records": 11, "spf_dkim": True, "expires": "2027-07-07"},
        {"domain": "srcengineering.co.uk", "service": "serwer2636460", "document_root": "/srcengineering.co.uk", "expires": "2027-10-11"},
        {"domain": "aureonzorzatechnologies.com", "service": "poczta2679589", "document_root": None, "expires": "2027-07-07"},
        {"domain": "aureonzorzalux.pl", "service": None, "document_root": None, "expires": "2027-07-07"},
    ],
    "known_mailboxes": [
        {"address": "aureon@aureonzorzatechnologies.pl", "service": "serwer2636460", "host": "serwer2636460.hosting-home.pl", "vault_id": "business_imap_smtp", "role": "Dedicated Aureon OS Email + FTP Agent Account"},
        {"address": "admin@aureonzorzatechnologies.pl", "service": "serwer2636460", "host": "serwer2636460.hosting-home.pl", "vault_id": "mailbox_admin_pl", "role": "Corporate Admin + FTP"},
        {"address": "enquiries@srcengineering.co.uk", "service": "serwer2636460", "host": "serwer2636460.hosting-home.pl", "vault_id": "mailbox_enquiries_src", "role": "SRC Engineering Enquiries"},
        {"address": "gary@aureonzorzatechnologies.com", "service": "poczta2679589", "host": "poczta2679589.home.pl", "vault_id": "mailbox_gary_com", "role": "Founder Executive Mail (.com)"},
    ],
    "ssl_certificates": [
        {"subscription_id": "8440090", "domains": ["aureonzorzatechnologies.pl", "www.aureonzorzatechnologies.pl"], "cert_expires": "2027-01-23", "sub_expires": "2027-07-08", "auto_install": True},
        {"subscription_id": "8440091", "domains": ["aureonzorzatechnologies.com", "www.aureonzorzatechnologies.com"], "cert_expires": "2027-01-23", "sub_expires": "2027-07-08", "auto_install": True},
        {"subscription_id": "8567149", "domains": ["srcengineering.co.uk", "www.srcengineering.co.uk"], "cert_expires": "2027-04-29", "sub_expires": "2027-10-11", "auto_install": True},
    ],
}

_SENSITIVE_KEY_RE = re.compile(r"(?:pass|secret|token|key)", re.I)


def _mask_value(key: str, val: str) -> str:
    if not val:
        return ""
    if _SENSITIVE_KEY_RE.search(key):
        return "[STORED_IN_OS_VAULT]"
    if "@" in val:
        local, _, dom = val.partition("@")
        return f"{local[:2]}***@{dom}" if len(local) > 2 else f"***@{dom}"
    return val


class SovereignCredentialVault:
    """Zero-Trust Windows Credential Manager (DPAPI) vault for business service logins."""

    @staticmethod
    def _win32cred() -> Any | None:
        try:
            import win32cred  # type: ignore[import-untyped]

            return win32cred
        except Exception:
            return None

    @classmethod
    def backend_available(cls) -> bool:
        return cls._win32cred() is not None

    @staticmethod
    def _target(service: str) -> str:
        clean = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(service or "").strip().lower()).strip("_")
        if not clean:
            raise ValueError("service name must be non-empty")
        return f"{VAULT_PREFIX}{clean}"

    @classmethod
    def store_service_bundle(
        cls,
        service: str,
        *,
        username: str,
        fields: Mapping[str, str],
        comment: str = "Aureon-OS Encrypted Business Connector Credential",
    ) -> Dict[str, Any]:
        """Store a JSON credential bundle inside Windows Credential Manager (never plaintext disk)."""
        wc = cls._win32cred()
        if wc is None:
            return {"ok": False, "error": "Windows Credential Manager (win32cred) unavailable on this host."}
        target = cls._target(service)
        payload = {
            "service": service,
            "updated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "fields": {str(k): str(v) for k, v in fields.items() if str(v).strip()},
        }
        cred = {
            "Type": wc.CRED_TYPE_GENERIC,
            "TargetName": target,
            "UserName": str(username or "aureon-business"),
            "CredentialBlob": json.dumps(payload, ensure_ascii=False),
            "Persist": wc.CRED_PERSIST_LOCAL_MACHINE,
            "Comment": comment[:200],
        }
        wc.CredWrite(cred, 0)
        return {
            "ok": True,
            "service": service,
            "target": target,
            "stored_in": "Windows Credential Manager (DPAPI)",
            "keys_stored": sorted(payload["fields"].keys()),
            "secrets_logged": False,
        }

    @classmethod
    def _read_raw_bundle(cls, service: str) -> Dict[str, Any] | None:
        """Internal runtime-only secret loader. Never return directly to callers or logs."""
        wc = cls._win32cred()
        if wc is None:
            return None
        target = cls._target(service)
        try:
            raw = wc.CredRead(target, wc.CRED_TYPE_GENERIC, 0)
        except Exception:
            return None
        blob = raw.get("CredentialBlob")
        if isinstance(blob, bytes):
            for enc in ("utf-16-le", "utf-8"):
                try:
                    txt = blob.decode(enc)
                    data = json.loads(txt)
                    if isinstance(data, dict):
                        return data
                except Exception:
                    continue
        elif isinstance(blob, str):
            try:
                data = json.loads(blob)
                if isinstance(data, dict):
                    return data
            except Exception:
                return None
        return None

    @classmethod
    def delete_service_bundle(cls, service: str) -> Dict[str, Any]:
        wc = cls._win32cred()
        if wc is None:
            return {"ok": False, "error": "win32cred unavailable"}
        target = cls._target(service)
        try:
            wc.CredDelete(target, wc.CRED_TYPE_GENERIC, 0)
            return {"ok": True, "deleted": True, "service": service, "target": target}
        except Exception as exc:
            return {"ok": False, "deleted": False, "service": service, "error": str(exc)[:160]}

    @classmethod
    def service_status(
        cls,
        service: str,
        *,
        required_keys: Sequence[str] = (),
        env: Mapping[str, str] | None = None,
    ) -> Dict[str, Any]:
        """Return strictly credential-free readiness status from OS vault + process env."""
        env_map = os.environ if env is None else env
        bundle = cls._read_raw_bundle(service) or {}
        v_fields = dict(bundle.get("fields") or {})
        resolved_source: Dict[str, str] = {}
        masked_preview: Dict[str, str] = {}
        missing: List[str] = []

        check_keys = list(required_keys) if required_keys else sorted(v_fields.keys())
        for k in check_keys:
            if str(env_map.get(k) or "").strip():
                resolved_source[k] = "process_env"
                masked_preview[k] = _mask_value(k, str(env_map[k]).strip())
            elif str(v_fields.get(k) or "").strip():
                resolved_source[k] = "windows_credential_manager"
                masked_preview[k] = _mask_value(k, str(v_fields[k]).strip())
            else:
                missing.append(k)

        return {
            "ok": True,
            "service": service,
            "vault_backend": "Windows Credential Manager (win32cred DPAPI)" if cls.backend_available() else "unavailable",
            "configured": bool(check_keys) and not missing,
            "missing_keys": missing,
            "sources": resolved_source,
            "preview_masked": masked_preview,
            "updated_utc": str(bundle.get("updated_utc") or ""),
            "secrets_exposed": False,
        }

    @classmethod
    def load_runtime_env_for_service(
        cls,
        service: str,
        *,
        allowed_keys: Sequence[str],
        base_env: Mapping[str, str] | None = None,
    ) -> Dict[str, str]:
        """Build an in-memory subprocess env overlaying OS-vault keys (process env takes precedence)."""
        merged = dict(os.environ if base_env is None else base_env)
        bundle = cls._read_raw_bundle(service) or {}
        v_fields = dict(bundle.get("fields") or {})
        for k in allowed_keys:
            if not str(merged.get(k) or "").strip() and str(v_fields.get(k) or "").strip():
                merged[k] = str(v_fields[k]).strip()
        return merged

    @classmethod
    def all_business_vault_statuses(cls) -> Dict[str, Any]:
        """Credential-free overview of all Aureon OS-vault business connectors."""
        services: Dict[str, Any] = {
            "homepl_ftps": cls.service_status("homepl_ftps", required_keys=HOMEPL_REQUIRED_KEYS),
            "business_imap_smtp": cls.service_status("business_imap_smtp", required_keys=MAILBOX_REQUIRED_KEYS),
            "mailbox_admin_pl": cls.service_status("mailbox_admin_pl", required_keys=MAILBOX_REQUIRED_KEYS),
            "mailbox_enquiries_src": cls.service_status("mailbox_enquiries_src", required_keys=MAILBOX_REQUIRED_KEYS),
            "mailbox_gary_com": cls.service_status("mailbox_gary_com", required_keys=MAILBOX_REQUIRED_KEYS),
            "sumup_bank_api": cls.service_status("sumup_bank_api", required_keys=SUMUP_REQUIRED_KEYS),
            "linkedin_api": cls.service_status("linkedin_api", required_keys=LINKEDIN_REQUIRED_KEYS),
            "youtube_api": cls.service_status("youtube_api", required_keys=YOUTUBE_REQUIRED_KEYS),
        }
        return {
            "ok": True,
            "vault_backend_available": cls.backend_available(),
            "vault_namespace": VAULT_PREFIX,
            "configured_count": sum(1 for v in services.values() if v.get("configured")),
            "services": services,
            "homepl_infrastructure": HOMEPL_INFRASTRUCTURE_CATALOG,
            "secrets_exposed": False,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Corporate Website (`website/`) & Home.pl Release Pipeline Bridge
# ─────────────────────────────────────────────────────────────────────────────

class SovereignCorporateWebsiteBridge:
    """Connects Aureon-OS directly to its local `website/` tree and Home.pl FTPS release tools."""

    CRITICAL_ROUTES: tuple[tuple[str, str], ...] = (
        ("index.html", "https://aureonzorzatechnologies.pl/"),
        ("about/index.html", "https://aureonzorzatechnologies.pl/about/"),
        ("research/index.html", "https://aureonzorzatechnologies.pl/research/"),
        ("publications/index.html", "https://aureonzorzatechnologies.pl/publications/"),
        ("contact/index.html", "https://aureonzorzatechnologies.pl/contact/"),
    )

    @staticmethod
    def audit_corporate_website(*, website_root: Path | None = None) -> Dict[str, Any]:
        """Run Aureon's canonical static-site audit (`scripts.website.audit_site`) on `website/`."""
        t0 = time.perf_counter()
        root = Path(website_root) if website_root is not None else WEBSITE_ROOT
        if not root.is_dir():
            return {"ok": False, "error": f"website root missing: {root}", "errors": 1, "warnings": 0}
        from scripts.website.audit_site import audit

        findings = audit(root)
        errors = [f for f in findings if str(getattr(f, "severity", "")).upper() == "ERROR"]
        warnings = [f for f in findings if str(getattr(f, "severity", "")).upper() == "WARNING"]
        html_files = sorted(str(p.relative_to(root)).replace("\\", "/") for p in root.rglob("*.html"))
        total_bytes = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
        return {
            "ok": len(errors) == 0,
            "website_root": str(root),
            "base_url": "https://aureonzorzatechnologies.pl/",
            "html_pages_count": len(html_files),
            "total_bytes": total_bytes,
            "errors_count": len(errors),
            "warnings_count": len(warnings),
            "errors": [str(e) for e in errors[:20]],
            "warnings": [str(w) for w in warnings[:20]],
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }

    @classmethod
    def check_live_vs_local_website_drift(
        cls,
        *,
        allow_network: bool = True,
        website_root: Path | None = None,
        timeout: float = 8.0,
    ) -> Dict[str, Any]:
        """Compare live `https://aureonzorzatechnologies.pl/` pages against local `website/`."""
        t0 = time.perf_counter()
        root = Path(website_root) if website_root is not None else WEBSITE_ROOT
        routes: List[Dict[str, Any]] = []
        drifted = 0
        online = 0

        for rel, url in cls.CRITICAL_ROUTES:
            local_p = root / rel
            local_bytes = local_p.read_bytes() if local_p.is_file() else b""
            local_sha = hashlib.sha256(local_bytes).hexdigest()[:16] if local_bytes else ""
            m_lt = re.search(r"<title[^>]*>(.*?)</title>", local_bytes.decode("utf-8", errors="replace"), re.I | re.S)
            local_title = re.sub(r"\s+", " ", m_lt.group(1)).strip()[:100] if m_lt else ""

            live_status = 0
            live_sha = ""
            live_bytes_len = 0
            live_title = ""
            err = ""
            if allow_network:
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "AureonOS-WebsiteBridge/1.0"})
                    with urllib.request.urlopen(req, timeout=timeout) as resp:
                        live_status = int(getattr(resp, "status", 200) or 200)
                        raw = resp.read()
                        live_bytes_len = len(raw)
                        live_sha = hashlib.sha256(raw).hexdigest()[:16]
                        m_rt = re.search(r"<title[^>]*>(.*?)</title>", raw.decode("utf-8", errors="replace"), re.I | re.S)
                        live_title = re.sub(r"\s+", " ", m_rt.group(1)).strip()[:100] if m_rt else ""
                        if 200 <= live_status < 400:
                            online += 1
                except Exception as exc:
                    err = f"{type(exc).__name__}: {str(exc)[:80]}"
            else:
                err = "offline_mode"

            in_sync = bool(local_sha and live_sha and local_sha == live_sha)
            if allow_network and live_sha and not in_sync:
                drifted += 1
            routes.append(
                {
                    "route": rel,
                    "url": url,
                    "local_exists": local_p.is_file(),
                    "local_bytes": len(local_bytes),
                    "local_sha256_16": local_sha,
                    "local_title": local_title,
                    "live_http_status": live_status,
                    "live_bytes": live_bytes_len,
                    "live_sha256_16": live_sha,
                    "live_title": live_title,
                    "in_sync": in_sync,
                    "error": err,
                }
            )

        return {
            "ok": (online >= 1) if allow_network else True,
            "routes_checked": len(routes),
            "routes_online": online,
            "routes_drifted": drifted,
            "deployment_needed": drifted > 0,
            "routes": routes,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }

    @staticmethod
    def test_homepl_ftps_connection(*, timeout: float = 15.0) -> Dict[str, Any]:
        """Read-only live FTPS connection test (PWD + root listing only; zero remote writes, zero secret logs)."""
        import socket
        import ssl
        from ftplib import FTP_TLS

        readiness = SovereignCorporateWebsiteBridge.homepl_ftps_readiness()
        if not readiness["ready_for_live_ftps"]:
            return {
                "ok": False,
                "configured": False,
                "missing_keys": readiness["missing_keys"],
                "error": "Home.pl FTPS credentials not configured in Windows Credential Manager or process env.",
                "secrets_exposed": False,
            }
        env = SovereignCredentialVault.load_runtime_env_for_service("homepl_ftps", allowed_keys=HOMEPL_REQUIRED_KEYS)
        host = env["HOMEPL_FTPS_HOST"].strip()
        user = env["HOMEPL_FTPS_USER"].strip()
        passwd = env["HOMEPL_FTPS_PASSWORD"].strip()
        remote_root = env["HOMEPL_FTPS_REMOTE_ROOT"].strip()
        port = int(env["HOMEPL_FTPS_PORT"].strip())
        mode = env["HOMEPL_FTPS_MODE"].strip().lower()

        ctx = ssl.create_default_context()
        entries: List[str] = []
        pwd = ""
        try:
            if mode == "implicit":
                class _ImplicitFTPS(FTP_TLS):
                    def connect(self, host: str = "", port: int = 0, timeout: float = -999, source_address: Any = None) -> str:
                        if host:
                            self.host = host
                        if port > 0:
                            self.port = port
                        if timeout != -999:
                            self.timeout = timeout
                        raw = socket.create_connection((self.host, self.port), self.timeout, source_address)
                        self.sock = self.context.wrap_socket(raw, server_hostname=self.host)
                        self.af = self.sock.family
                        self.file = self.sock.makefile("r", encoding=self.encoding)
                        self.welcome = self.getresp()
                        return self.welcome

                ftps: FTP_TLS = _ImplicitFTPS(context=ctx)
            else:
                ftps = FTP_TLS(context=ctx)
            ftps.connect(host, port, timeout=timeout)
            ftps.login(user, passwd)
            ftps.prot_p()
            ftps.cwd(remote_root)
            pwd = ftps.pwd()
            entries = ftps.nlst()[:25]
            ftps.quit()
            return {
                "ok": True,
                "configured": True,
                "host": host,
                "port": port,
                "mode": mode,
                "remote_pwd": pwd,
                "root_entries_sample": entries,
                "remote_write_performed": False,
                "secrets_exposed": False,
            }
        except Exception as exc:
            return {
                "ok": False,
                "configured": True,
                "host": host,
                "port": port,
                "mode": mode,
                "error": f"{type(exc).__name__}: {str(exc)[:180]}",
                "remote_write_performed": False,
                "secrets_exposed": False,
            }

    @staticmethod
    def homepl_ftps_readiness() -> Dict[str, Any]:
        """Inspect Home.pl FTPS deployment readiness from OS Vault + env (never guesses or leaks secrets)."""
        st = SovereignCredentialVault.service_status("homepl_ftps", required_keys=HOMEPL_REQUIRED_KEYS)
        return {
            "ok": True,
            "host_hint_from_dns_and_support": "serwer2636460.hosting-home.pl (46.242.242.120 · port 990 implicit FTPS · doc root `/` for aureonzorzatechnologies.pl, `/srcengineering.co.uk` for srcengineering.co.uk)",
            "publish_pipeline": "scripts.website.audit_site -> build_package -> backup-homepl-ftps.ps1 -> ftp_deploy -> readback",
            "ready_for_live_ftps": bool(st["configured"]),
            "missing_keys": st["missing_keys"],
            "vault_status": st,
            "homepl_infrastructure": HOMEPL_INFRASTRUCTURE_CATALOG,
            "secrets_exposed": False,
        }

    @staticmethod
    def stage_and_build_homepl_release(*, out_dir: Path | str | None = None) -> Dict[str, Any]:
        """Audit `website/`, build a commit-bound Home.pl ZIP + SHA-256 manifest, and run FTPS `--dry-run`."""
        t0 = time.perf_counter()
        target = Path(out_dir) if out_dir is not None else DEFAULT_RELEASE_OUT
        target.mkdir(parents=True, exist_ok=True)

        p_head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        head = (p_head.stdout or "").strip()
        if not re.fullmatch(r"[0-9a-f]{40}", head):
            return {"ok": False, "error": "Unable to resolve 40-char git HEAD commit."}

        p_build = subprocess.run(
            [
                sys.executable,
                "-m",
                "scripts.website.build_package",
                "--root",
                str(WEBSITE_ROOT),
                "--out",
                str(target),
                "--source-commit",
                head,
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        if p_build.returncode != 0:
            return {
                "ok": False,
                "stage": "build_package",
                "source_commit": head,
                "error": (p_build.stderr or p_build.stdout or "build_package failed")[:500],
            }

        pkg_dir = target / "website_package"
        hashes_path = pkg_dir / "HOMEPL_FILE_HASHES.json"
        zip_candidate = target / "aureon-zorza-website.zip"
        zips = [zip_candidate] if zip_candidate.is_file() else sorted(target.glob("aureon-zorza-website*.zip"), key=lambda x: x.stat().st_mtime, reverse=True)
        file_count = 0
        if hashes_path.is_file():
            try:
                hm = json.loads(hashes_path.read_text(encoding="utf-8"))
                file_count = int(hm.get("record_count") or len(hm.get("records") or hm.get("files") or []))
            except Exception:
                file_count = 0

        readiness = SovereignCorporateWebsiteBridge.homepl_ftps_readiness()
        ftp_dry_ok = False
        ftp_dry_summary = "Awaiting Home.pl FTPS credentials in Windows Credential Manager or process env."
        if readiness["ready_for_live_ftps"]:
            rt_env = SovereignCredentialVault.load_runtime_env_for_service("homepl_ftps", allowed_keys=HOMEPL_REQUIRED_KEYS)
            p_dry = subprocess.run(
                [sys.executable, "-m", "scripts.website.ftp_deploy", "--package", str(pkg_dir), "--dry-run"],
                cwd=str(REPO_ROOT),
                env=rt_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            ftp_dry_ok = p_dry.returncode == 0
            ftp_dry_summary = (p_dry.stdout or p_dry.stderr or "").strip()[:500]

        return {
            "ok": p_build.returncode == 0 and hashes_path.is_file() and bool(zips) and file_count > 0,
            "source_commit": head,
            "package_dir": str(pkg_dir),
            "hashes_manifest": str(hashes_path),
            "zip_path": str(zips[0]) if zips else "",
            "zip_size_kb": round(zips[0].stat().st_size / 1024.0, 1) if zips else 0.0,
            "manifest_files_count": file_count,
            "ftp_dry_run_ok": ftp_dry_ok,
            "ftp_dry_run_summary": ftp_dry_summary,
            "ftps_readiness": readiness,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "remote_write_performed": False,
        }

    @staticmethod
    def deploy_homepl_release_with_vault(
        package_dir: Path | str,
        *,
        backup_receipt_path: Path | str | None = None,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Run canonical `scripts.website.ftp_deploy` using OS-vault credentials strictly in memory."""
        readiness = SovereignCorporateWebsiteBridge.homepl_ftps_readiness()
        if not readiness["ready_for_live_ftps"]:
            return {
                "ok": False,
                "blocked": True,
                "reason": "homepl_ftps_credentials_not_configured",
                "missing_keys": readiness["missing_keys"],
                "remote_write_performed": False,
            }
        pkg = Path(package_dir)
        if not (pkg / "HOMEPL_FILE_HASHES.json").is_file():
            return {"ok": False, "error": f"Invalid website package dir: {pkg}", "remote_write_performed": False}
        cmd = [sys.executable, "-m", "scripts.website.ftp_deploy", "--package", str(pkg)]
        if dry_run:
            cmd.append("--dry-run")
        else:
            if not backup_receipt_path or not Path(backup_receipt_path).is_file():
                return {
                    "ok": False,
                    "blocked": True,
                    "reason": "verified_backup_receipt_required_before_live_ftps_upload",
                    "remote_write_performed": False,
                }
            cmd.extend(["--backup-receipt", str(Path(backup_receipt_path))])
        rt_env = SovereignCredentialVault.load_runtime_env_for_service("homepl_ftps", allowed_keys=HOMEPL_REQUIRED_KEYS)
        p = subprocess.run(
            cmd,
            cwd=str(REPO_ROOT),
            env=rt_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            check=False,
        )
        return {
            "ok": p.returncode == 0,
            "dry_run": bool(dry_run),
            "remote_write_performed": (not dry_run) and p.returncode == 0,
            "stdout": (p.stdout or "").strip()[:1200],
            "stderr": (p.stderr or "").strip()[:600],
            "secrets_logged": False,
        }


__all__ = [
    "DEFAULT_RELEASE_OUT",
    "HOMEPL_INFRASTRUCTURE_CATALOG",
    "HOMEPL_REQUIRED_KEYS",
    "MAILBOX_REQUIRED_KEYS",
    "SovereignCorporateWebsiteBridge",
    "SovereignCredentialVault",
    "VAULT_PREFIX",
    "WEBSITE_ROOT",
]
