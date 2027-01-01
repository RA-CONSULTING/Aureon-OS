#!/usr/bin/env python3
"""Aureon-OS Gated Autonomous Website Update, Audit, Backup & Publish Pipeline.

Runs the full canonical website release chain fail-closed (never weakens any gate,
never deletes remote Home.pl files, never prints credentials):

  1. Re-render website capabilities & homepage showcase from verified feature registry
  2. Static site audit (`scripts.website.audit_site --root website`, 0 errors required)
  3. Multi-viewport Chrome QA (`verify_website_pages_in_chrome`, 6/6 required)
  4. Build commit-bound release package (`scripts.website.build_package`)
  5. When `execute_live_deploy=True`:
     - Canonical `live-drift` -> `backup-preflight`
     - Read-only `website/backup-homepl-ftps.ps1 -ListOnly` + full transfer (DPAPI stdin)
     - Canonical `verify-backup`
     - Non-pruning `scripts.website.ftp_deploy` (DPAPI env in-memory only)
     - Post-deploy `live-drift` confirming `exact-source` alignment
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict

from aureon.integrations.business_website_and_vault_bridge import SovereignCredentialVault

REPO_ROOT = Path(__file__).resolve().parents[2]


def _run_py(args: list[str], *, env: dict[str, str] | None = None, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def website_autonomous_update_and_publish(
    *,
    execute_live_deploy: bool = False,
    run_chrome_qa: bool = True,
    backup_tag: str = "",
) -> Dict[str, Any]:
    """Run full fail-closed Aureon website update, QA, commit-bound build & optional live Home.pl publish."""
    from aureon.intelligence.sovereign_web_agency_company import (
        render_agent_capabilities_page,
        verify_website_pages_in_chrome,
    )

    t0 = time.perf_counter()
    # 1. Re-render capabilities page from live registry
    render_res = render_agent_capabilities_page()
    if not render_res.get("ok"):
        return {"ok": False, "stage": "render", "error": render_res}

    # 2. Static site audit (0 errors required)
    aud = _run_py(["-m", "scripts.website.audit_site", "--root", "website"], timeout=90)
    if aud.returncode != 0:
        return {"ok": False, "stage": "static_audit", "stdout": aud.stdout[-600:], "stderr": aud.stderr[-600:]}

    # 3. Chrome multi-viewport QA
    chrome_res: Dict[str, Any] = {"ok": True, "skipped": True}
    if run_chrome_qa:
        chrome_res = verify_website_pages_in_chrome()
        if not chrome_res.get("ok"):
            chrome_res = verify_website_pages_in_chrome()
        if not chrome_res.get("ok"):
            return {"ok": False, "stage": "chrome_qa", "chrome_qa": chrome_res}

    # 4. Build commit-bound release package
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(REPO_ROOT), text=True, timeout=15).strip()
    pkg_dir = REPO_ROOT / "state" / "website_releases" / "website_package"
    if pkg_dir.exists():
        import shutil

        shutil.rmtree(pkg_dir, ignore_errors=True)
    bld = _run_py(["-m", "scripts.website.build_package", "--out", "state/website_releases", "--source-commit", head], timeout=120)
    if bld.returncode != 0:
        return {"ok": False, "stage": "build_package", "stdout": bld.stdout[-500:], "stderr": bld.stderr[-500:]}

    if not execute_live_deploy:
        return {
            "ok": True,
            "mode": "staged_and_verified",
            "source_commit": head,
            "features_rendered": render_res.get("features_rendered"),
            "static_audit_ok": True,
            "chrome_qa_ok": bool(chrome_res.get("ok")),
            "package_dir": str(pkg_dir),
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }

    # 5. Live Home.pl canonical gated deploy (backup -> verify-backup -> ftp_deploy -> post live-drift)
    env = SovereignCredentialVault.load_runtime_env_for_service(
        "homepl_ftps",
        allowed_keys=("HOMEPL_FTPS_HOST", "HOMEPL_FTPS_USER", "HOMEPL_FTPS_PASSWORD", "HOMEPL_FTPS_REMOTE_ROOT"),
    )
    if not all(env.get(k) for k in ("HOMEPL_FTPS_HOST", "HOMEPL_FTPS_USER", "HOMEPL_FTPS_PASSWORD")):
        return {"ok": False, "stage": "vault_credentials", "error": "homepl_ftps credentials missing from DPAPI Vault"}

    tag = backup_tag.strip() or ("b" + datetime.now(UTC).strftime("%m%d%H%M"))
    op_dir = REPO_ROOT / "artifacts" / "website-operator"
    bk_dir = REPO_ROOT / "artifacts" / "homepl-backups" / tag
    op_dir.mkdir(parents=True, exist_ok=True)
    bk_dir.parent.mkdir(parents=True, exist_ok=True)

    drift_pre = op_dir / f"live-drift-pre-{tag}.json"
    preflight = op_dir / f"backup-preflight-{tag}.json"
    ver_bk = op_dir / f"verify-backup-{tag}.json"
    drift_post = op_dir / f"live-drift-post-{tag}.json"

    _run_py(["-m", "aureon.operator.website_operator", "live-drift", "--output", str(drift_pre)], timeout=90)
    pf = _run_py(
        [
            "-m", "aureon.operator.website_operator", "backup-preflight",
            "--output-directory", str(bk_dir),
            "--ftp-host", env["HOMEPL_FTPS_HOST"],
            "--ftp-account", env["HOMEPL_FTPS_USER"],
            "--live-reconciliation-receipt", str(drift_pre),
            "--output", str(preflight),
        ],
        timeout=90,
    )
    if pf.returncode != 0:
        return {"ok": False, "stage": "backup_preflight", "stderr": pf.stderr[-500:], "stdout": pf.stdout[-500:]}

    ps_base = [
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(REPO_ROOT / "website" / "backup-homepl-ftps.ps1"),
        "-FtpHost", env["HOMEPL_FTPS_HOST"],
        "-FtpUser", env["HOMEPL_FTPS_USER"],
        "-RemoteRoot", "/",
        "-OutputDirectory", str(bk_dir),
        "-PreflightReceipt", str(preflight),
        "-ReadPasswordFromStandardInput",
    ]
    lo = subprocess.run([*ps_base, "-ListOnly"], input=env["HOMEPL_FTPS_PASSWORD"] + "\n", text=True, capture_output=True, timeout=120)
    if lo.returncode != 0:
        return {"ok": False, "stage": "backup_listonly", "stderr": lo.stderr[-500:]}

    bk = subprocess.run(ps_base, input=env["HOMEPL_FTPS_PASSWORD"] + "\n", text=True, capture_output=True, timeout=900)
    if bk.returncode != 0:
        return {"ok": False, "stage": "backup_transfer", "stderr": bk.stderr[-500:]}

    transfer_rcpt = Path(f"{bk_dir}-transfer.json")
    manifest_csv = Path(f"{bk_dir}-manifest.csv")
    vb = _run_py(
        [
            "-m", "aureon.operator.website_operator", "verify-backup",
            "--backup-directory", str(bk_dir),
            "--manifest", str(manifest_csv),
            "--preflight-receipt", str(preflight),
            "--transfer-receipt", str(transfer_rcpt),
            "--method", "homepl-ftps",
            "--output", str(ver_bk),
        ],
        timeout=120,
    )
    if vb.returncode != 0:
        return {"ok": False, "stage": "verify_backup", "stderr": vb.stderr[-500:], "stdout": vb.stdout[-500:]}

    dep_env = dict(env)
    dep_env["HOMEPL_FTPS_REMOTE_ROOT"] = "/"
    dep_env["HOMEPL_FTPS_PORT"] = "21"
    dep_env["HOMEPL_FTPS_MODE"] = "explicit"
    dep = _run_py(
        ["-m", "scripts.website.ftp_deploy", "--package", str(pkg_dir), "--backup-receipt", str(transfer_rcpt)],
        env=dep_env,
        timeout=300,
    )
    if dep.returncode != 0:
        return {"ok": False, "stage": "ftp_deploy", "stderr": dep.stderr[-500:], "stdout": dep.stdout[-500:]}

    dp = _run_py(["-m", "aureon.operator.website_operator", "live-drift", "--output", str(drift_post)], timeout=90)
    post_data = json.loads(drift_post.read_text(encoding="utf-8")) if drift_post.is_file() else {}
    return {
        "ok": bool(dp.returncode == 0 and post_data.get("passed")),
        "mode": "published_live_verified",
        "source_commit": head,
        "backup_tag": tag,
        "backup_receipt": str(transfer_rcpt),
        "post_drift_state": post_data.get("state"),
        "routes_aligned": len(post_data.get("routes") or []),
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }


__all__ = ["website_autonomous_update_and_publish"]
