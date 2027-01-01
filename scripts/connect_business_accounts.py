#!/usr/bin/env python3
r"""Aureon-OS Interactive Masked Business Account Connector (Windows Credential Manager DPAPI).

Run locally in PowerShell so passwords are NEVER typed into chat, logs, `.env`, or git:

  # Check status of all business accounts (Gmail OAuth2, Drive, GitHub, Obsidian, Home.pl FTPS, IMAP/SMTP)
  .\.venv\Scripts\python.exe scripts\connect_business_accounts.py --status

  # Save dedicated Home.pl FTPS account into Windows Credential Manager & test live (read-only)
  .\.venv\Scripts\python.exe scripts\connect_business_accounts.py --homepl-ftps

  # Save dedicated custom-domain business mailbox (IMAP/SMTP) into Windows Credential Manager & test live
  .\.venv\Scripts\python.exe scripts\connect_business_accounts.py --mailbox
"""

from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.integrations.business_accounts_connector_hub import SovereignBusinessAccountConnector
from aureon.integrations.business_email_operator import (
    probe_custom_domain_mailbox_status,
    test_custom_domain_mailbox_connection,
)
from aureon.integrations.business_website_and_vault_bridge import (
    SovereignCorporateWebsiteBridge,
    SovereignCredentialVault,
)


def _prompt(label: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    val = input(f"{label}{suffix}: ").strip()
    return val or default


def cmd_status() -> int:
    report = {
        "gmail_oauth2": SovereignBusinessAccountConnector.probe_gmail_business_account(allow_live=True, max_messages=3),
        "gdrive_oauth2": SovereignBusinessAccountConnector.probe_gdrive_business_account(allow_live=True),
        "github_oauth2": SovereignBusinessAccountConnector.probe_github_business_account(allow_live=True),
        "obsidian_vaults": SovereignBusinessAccountConnector.probe_obsidian_business_vaults(),
        "homepl_ftps_vault": SovereignCorporateWebsiteBridge.homepl_ftps_readiness(),
        "custom_domain_mailbox_vault": probe_custom_domain_mailbox_status(),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def cmd_homepl_ftps() -> int:
    print("\n=== Aureon-OS Home.pl FTPS Encrypted Setup (Windows Credential Manager DPAPI) ===")
    print("Note: Passwords are masked and saved ONLY to Windows Credential Manager — never to git or disk files.\n")
    host = _prompt("FTPS Hostname", "serwer2636460.home.pl")
    port = _prompt("FTPS Port (990 implicit or 21 explicit)", "990")
    mode = _prompt("FTPS Mode (implicit or explicit)", "implicit").lower()
    remote_root = _prompt("Exact Served Remote Root (e.g. /public_html or /)", "/public_html")
    user = _prompt("Dedicated FTPS Username")
    password = getpass.getpass("Dedicated FTPS Password (masked): ").strip()
    if not all((host, port, mode in ("implicit", "explicit"), remote_root, user, password)):
        print("Aborted: all 6 FTPS fields are required.")
        return 1
    res = SovereignCredentialVault.store_service_bundle(
        "homepl_ftps",
        username=user,
        fields={
            "HOMEPL_FTPS_HOST": host,
            "HOMEPL_FTPS_USER": user,
            "HOMEPL_FTPS_PASSWORD": password,
            "HOMEPL_FTPS_REMOTE_ROOT": remote_root,
            "HOMEPL_FTPS_PORT": port,
            "HOMEPL_FTPS_MODE": mode,
        },
        comment="Aureon-OS Home.pl FTPS Website Operator",
    )
    print("\nVault store result:", json.dumps(res, indent=2))
    print("\nRunning live read-only FTPS connection verification...")
    probe = SovereignCorporateWebsiteBridge.test_homepl_ftps_connection()
    print(json.dumps(probe, indent=2))
    return 0 if probe.get("ok") else 1


def cmd_mailbox() -> int:
    print("\n=== Aureon-OS Custom-Domain Business Mailbox Setup (Windows Credential Manager DPAPI) ===")
    print("Note: Passwords are masked and saved ONLY to Windows Credential Manager — never to git or disk files.\n")
    imap_host = _prompt("IMAP SSL Hostname", "serwer2636460.home.pl")
    imap_port = _prompt("IMAP SSL Port", "993")
    smtp_host = _prompt("SMTP SSL Hostname", imap_host)
    smtp_port = _prompt("SMTP SSL Port", "465")
    user = _prompt("Business Mailbox Email (e.g. contact@aureonzorzatechnologies.pl)")
    password = getpass.getpass("Mailbox Password (masked): ").strip()
    if not all((imap_host, smtp_host, user, password)):
        print("Aborted: IMAP host, SMTP host, mailbox address, and password are required.")
        return 1
    res = SovereignCredentialVault.store_service_bundle(
        "business_imap_smtp",
        username=user,
        fields={
            "BUSINESS_IMAP_HOST": imap_host,
            "BUSINESS_IMAP_PORT": imap_port,
            "BUSINESS_SMTP_HOST": smtp_host,
            "BUSINESS_SMTP_PORT": smtp_port,
            "BUSINESS_MAIL_USER": user,
            "BUSINESS_MAIL_PASSWORD": password,
        },
        comment="Aureon-OS Custom-Domain Business Email IMAP/SMTP",
    )
    print("\nVault store result:", json.dumps(res, indent=2))
    print("\nRunning live read-only IMAP/SMTP authentication check...")
    probe = test_custom_domain_mailbox_connection()
    print(json.dumps(probe, indent=2))
    return 0 if probe.get("ok") else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Aureon-OS Encrypted Business Accounts Onboarding & Status")
    ap.add_argument("--status", action="store_true", help="Show live status of all business accounts & vaults")
    ap.add_argument("--homepl-ftps", action="store_true", help="Configure Home.pl FTPS in Windows Credential Manager")
    ap.add_argument("--mailbox", action="store_true", help="Configure custom-domain IMAP/SMTP mailbox in Windows Credential Manager")
    args = ap.parse_args()
    if args.homepl_ftps:
        return cmd_homepl_ftps()
    if args.mailbox:
        return cmd_mailbox()
    return cmd_status()


if __name__ == "__main__":
    raise SystemExit(main())
