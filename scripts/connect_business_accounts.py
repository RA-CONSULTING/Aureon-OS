#!/usr/bin/env python3
r"""Aureon-OS Interactive Masked Business Account Connector (Windows DPAPI Vault).

Pre-configured with the verified live home.pl infrastructure (Account 1762358):
  * Web/FTPS/Mail/DB Server (`serwer2636460`): serwer2636460.hosting-home.pl
      - FTPS implicit SSL port 990 (doc root `/` for aureonzorzatechnologies.pl, `/srcengineering.co.uk` for srcengineering.co.uk)
      - IMAP SSL 993 / SMTP SSL 465 / SSH enabled / MySQL 8.0 / PostgreSQL
  * Dedicated Mail Server (`poczta2679589`): poczta2679589.home.pl (gary@aureonzorzatechnologies.com)

Usage (run locally in PowerShell — passwords are masked and stored ONLY in Windows DPAPI Vault):
  .\.venv\Scripts\python.exe scripts\connect_business_accounts.py --status
  .\.venv\Scripts\python.exe scripts\connect_business_accounts.py --aureon-unified
  .\.venv\Scripts\python.exe scripts\connect_business_accounts.py --homepl-ftps
  .\.venv\Scripts\python.exe scripts\connect_business_accounts.py --mailbox --preset admin|enquiries|gary|aureon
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
    monitor_all_business_mailboxes,
    probe_custom_domain_mailbox_status,
    test_custom_domain_mailbox_connection,
)
from aureon.integrations.business_website_and_vault_bridge import (
    SovereignCorporateWebsiteBridge,
    SovereignCredentialVault,
)

MAILBOX_PRESETS = {
    "aureon": ("business_imap_smtp", "serwer2636460.hosting-home.pl", "aureon@aureonzorzatechnologies.pl"),
    "admin": ("mailbox_admin_pl", "serwer2636460.hosting-home.pl", "admin@aureonzorzatechnologies.pl"),
    "enquiries": ("mailbox_enquiries_src", "serwer2636460.hosting-home.pl", "enquiries@srcengineering.co.uk"),
    "gary": ("mailbox_gary_com", "poczta2679589.home.pl", "gary@aureonzorzatechnologies.com"),
}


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
        "all_vaults": SovereignCredentialVault.all_business_vault_statuses(),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def cmd_aureon_unified(*, custom: bool = False) -> int:
    """One-step masked hookup for a unified home.pl E-mail + FTP account (e.g. aureon@aureonzorzatechnologies.pl)."""
    print("\n=== Aureon-OS Unified Home.pl E-mail + FTPS Setup (Windows DPAPI Vault) ===")
    print("Saves BOTH FTPS website publishing AND IMAP/SMTP email logins into OS-encrypted Windows Vault.\n")
    if custom:
        host = _prompt("Home.pl Server Hostname", "serwer2636460.hosting-home.pl")
        user = _prompt("E-mail + FTP Account Address", "aureon@aureonzorzatechnologies.pl")
        remote_root = _prompt("Exact Website Document Root (verified `/` for aureonzorzatechnologies.pl)", "/")
    else:
        host = "serwer2636460.hosting-home.pl"
        user = "aureon@aureonzorzatechnologies.pl"
        remote_root = "/"
        print(f"  Server Host  : {host}")
        print(f"  Account      : {user}")
        print(f"  Website Root : {remote_root} (FTPS implicit 990 · IMAP 143 STARTTLS · SMTP 587 STARTTLS)\n")
    password = getpass.getpass("Enter the exact password you used on poczta.home.pl (hidden): ").strip()
    confirm = getpass.getpass("Confirm password (hidden): ").strip()
    if password != confirm:
        print("Aborted: passwords did not match. Please run again.")
        return 1
    if not all((host, user, remote_root, password)):
        print("Aborted: all fields are required.")
        return 1

    r_ftp = SovereignCredentialVault.store_service_bundle(
        "homepl_ftps",
        username=user,
        fields={
            "HOMEPL_FTPS_HOST": host,
            "HOMEPL_FTPS_USER": user,
            "HOMEPL_FTPS_PASSWORD": password,
            "HOMEPL_FTPS_REMOTE_ROOT": remote_root,
            "HOMEPL_FTPS_PORT": "990",
            "HOMEPL_FTPS_MODE": "implicit",
        },
        comment="Aureon-OS Home.pl FTPS Website Operator",
    )
    r_mail = SovereignCredentialVault.store_service_bundle(
        "business_imap_smtp",
        username=user,
        fields={
            "BUSINESS_IMAP_HOST": host,
            "BUSINESS_IMAP_PORT": "143",
            "BUSINESS_SMTP_HOST": host,
            "BUSINESS_SMTP_PORT": "587",
            "BUSINESS_MAIL_USER": user,
            "BUSINESS_MAIL_PASSWORD": password,
        },
        comment="Aureon-OS Custom-Domain Business Email IMAP/SMTP",
    )
    print("\nStored in Windows DPAPI Vault:", json.dumps({"ftps": r_ftp["ok"], "mail": r_mail["ok"]}, indent=2))
    print("\n1. Verifying live FTPS (port 990 implicit, read-only PWD/NLST)...")
    p_ftp = SovereignCorporateWebsiteBridge.test_homepl_ftps_connection()
    print(json.dumps(p_ftp, indent=2))
    print("\n2. Verifying live IMAP (143 STARTTLS) + SMTP (587 STARTTLS)...")
    p_mail = test_custom_domain_mailbox_connection(service="business_imap_smtp")
    print(json.dumps(p_mail, indent=2))
    return 0 if (p_ftp.get("ok") and p_mail.get("ok")) else 1


def cmd_homepl_ftps() -> int:
    print("\n=== Aureon-OS Home.pl FTPS Encrypted Setup (Windows DPAPI Vault) ===")
    host = _prompt("FTPS Hostname", "serwer2636460.hosting-home.pl")
    port = _prompt("FTPS Port (990 implicit or 21 explicit)", "990")
    mode = _prompt("FTPS Mode (implicit or explicit)", "implicit").lower()
    remote_root = _prompt("Exact Served Remote Root (`/` for aureonzorzatechnologies.pl, `/srcengineering.co.uk` for SRC)", "/")
    user = _prompt("FTPS Username", "aureon@aureonzorzatechnologies.pl")
    password = getpass.getpass("FTPS Password (masked): ").strip()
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


def cmd_mailbox(preset: str, *, quick: bool = False) -> int:
    vault_id, def_host, def_user = MAILBOX_PRESETS.get(preset, MAILBOX_PRESETS["aureon"])
    print(f"\n=== Aureon-OS Business Mailbox Setup [{preset} -> {vault_id}] (Windows DPAPI Vault) ===")
    if quick:
        imap_host, imap_port, smtp_host, smtp_port, user = def_host, "143", def_host, "587", def_user
        print(f"  Mailbox : {user}")
        print(f"  Server  : {imap_host} (IMAP 143 STARTTLS · SMTP 587 STARTTLS)")
        password = getpass.getpass(f"  Password for {user} (hidden — press Enter to skip): ").strip()
        if not password:
            print(f"  Skipped {user}.")
            return 0
        confirm = getpass.getpass(f"  Confirm password for {user} (hidden): ").strip()
        if password != confirm:
            print(f"  Skipped {user}: passwords did not match.")
            return 1
    else:
        imap_host = _prompt("IMAP Hostname", def_host)
        imap_port = _prompt("IMAP Port (143 STARTTLS recommended)", "143")
        smtp_host = _prompt("SMTP Hostname", imap_host)
        smtp_port = _prompt("SMTP Port (587 STARTTLS recommended)", "587")
        user = _prompt("Business Mailbox Email", def_user)
        password = getpass.getpass("Mailbox Password (hidden): ").strip()
        confirm = getpass.getpass("Confirm Password (hidden): ").strip()
        if password != confirm:
            print("Aborted: passwords did not match.")
            return 1
    if not all((imap_host, smtp_host, user, password)):
        print("Aborted: IMAP host, SMTP host, mailbox address, and password are required.")
        return 1
    res = SovereignCredentialVault.store_service_bundle(
        vault_id,
        username=user,
        fields={
            "BUSINESS_IMAP_HOST": imap_host,
            "BUSINESS_IMAP_PORT": imap_port,
            "BUSINESS_SMTP_HOST": smtp_host,
            "BUSINESS_SMTP_PORT": smtp_port,
            "BUSINESS_MAIL_USER": user,
            "BUSINESS_MAIL_PASSWORD": password,
        },
        comment=f"Aureon-OS Business Mailbox ({user})",
    )
    print("  Vault stored:", res["ok"], "| Testing live IMAP 143 + SMTP 587 STARTTLS...")
    probe = test_custom_domain_mailbox_connection(service=vault_id)
    print(json.dumps(probe, indent=2))
    return 0 if probe.get("ok") else 1


def cmd_all_mailboxes() -> int:
    """One-step masked setup for all remaining Home.pl company mailboxes."""
    print("\n=== Aureon-OS All Company Mailboxes Setup (Windows DPAPI Vault) ===")
    print("Already live: gaxlec@gmail.com (OAuth2) & aureon@aureonzorzatechnologies.pl (FTPS + IMAP/SMTP).")
    print("Now linking: admin@aureonzorzatechnologies.pl, enquiries@srcengineering.co.uk, gary@aureonzorzatechnologies.com")
    print("(Passwords are hidden; press Enter on any mailbox if you want to skip it for now.)")
    rc = 0
    for preset in ("admin", "enquiries", "gary"):
        if cmd_mailbox(preset, quick=True) != 0:
            rc = 1
    print("\n=== Unified Live 5-Mailbox Sweep ===")
    sweep = monitor_all_business_mailboxes(max_per_box=5, include_gmail=True)
    print(json.dumps({k: sweep.get(k) for k in ("ok", "connected_mailboxes", "total_mailboxes_tracked", "high_priority_total", "mailboxes")}, indent=2))
    return rc


def cmd_sumup() -> int:
    """Masked setup / rotation for SumUp Business Banking & Payments API Key in Windows DPAPI Vault."""
    from aureon.integrations.sumup_bank_payments_engine import sumup_vault_readiness, sync_sumup_live_account

    print("\n=== Aureon-OS SumUp Business Banking API Setup / Key Rotation (Windows DPAPI Vault) ===")
    print("Stores your SumUp API secret key exclusively inside OS-encrypted Windows Credential Manager.\n")
    secret_val = getpass.getpass("Enter SumUp Secret Key (sup_sk_..., hidden as you type): ").strip()
    confirm_val = getpass.getpass("Confirm SumUp Secret Key (hidden): ").strip()
    if not secret_val or secret_val != confirm_val:
        print("Aborted: key empty or did not match.")
        return 1
    res = SovereignCredentialVault.store_service_bundle(
        "sumup_bank_api",
        username="aureon-sumup-merchant",
        fields={"SUMUP_API_KEY": secret_val, "SUMUP_API_BASE": "https://api.sumup.com"},
        comment="Aureon-OS Encrypted SumUp Business Banking & Payments API Key",
    )
    print("\nVault store result:", json.dumps(res, indent=2))
    print("\nVerifying live read-only SumUp merchant profile & settlement bank...")
    sync = sync_sumup_live_account(allow_live=True, payout_days=30, tx_limit=10)
    mp = sync.get("merchant_profile") or {}
    if sync.get("ok") and mp.get("merchant_code"):
        SovereignCredentialVault.store_service_bundle(
            "sumup_bank_api",
            username=str(mp["merchant_code"]),
            fields={
                "SUMUP_API_KEY": secret_val,
                "SUMUP_API_BASE": "https://api.sumup.com",
                "SUMUP_MERCHANT_CODE": str(mp.get("merchant_code") or ""),
                "SUMUP_CURRENCY": str(mp.get("currency") or "GBP"),
                "SUMUP_COUNTRY": str(mp.get("country") or "GB"),
                "SUMUP_COMPANY_NAME": str(mp.get("company_name") or ""),
            },
            comment="Aureon-OS Encrypted SumUp Business Banking & Payments API Key",
        )
    print(
        json.dumps(
            {
                "ok": sync.get("ok"),
                "vault": sumup_vault_readiness(),
                "merchant_profile": mp,
                "bank_accounts_masked": sync.get("bank_accounts_masked"),
                "secrets_exposed": False,
            },
            indent=2,
        )
    )
    return 0 if sync.get("ok") else 1


def cmd_linkedin() -> int:
    """Masked setup / rotation for LinkedIn Official REST API v2 OAuth2 credentials in Windows DPAPI Vault."""
    from aureon.intelligence.sovereign_social_media_engine import (
        VERIFIED_LINKEDIN_PERSONAL_URL,
        linkedin_vault_readiness,
        sync_social_profiles_and_monitor,
    )

    print("\n=== Aureon-OS LinkedIn Official REST API v2 Setup (Windows DPAPI Vault) ===")
    print("Stores your LinkedIn OAuth2 bearer token & Member/Company URNs exclusively in OS-encrypted Windows Vault.\n")
    profile_url = _prompt("Personal LinkedIn Profile URL", VERIFIED_LINKEDIN_PERSONAL_URL)
    company_url = _prompt("Company LinkedIn Page URL", "https://www.linkedin.com/company/aureon-zorza-technologies/")
    person_urn = _prompt("LinkedIn Person URN (optional, e.g. urn:li:person:... — auto-detected from /v2/userinfo if blank)", "")
    org_urn = _prompt("LinkedIn Company Org URN (optional, e.g. urn:li:organization:...)", "")
    li_tok = getpass.getpass("Enter LinkedIn OAuth2 Access Token (hidden): ").strip()
    if not li_tok:
        print("Aborted: OAuth2 access token is required.")
        return 1
    fields = {
        "LINKEDIN_ACCESS_TOKEN": li_tok,
        "LINKEDIN_PROFILE_URL": profile_url,
        "LINKEDIN_COMPANY_URL": company_url,
    }
    if person_urn:
        fields["LINKEDIN_PERSON_URN"] = person_urn
    if org_urn:
        fields["LINKEDIN_ORG_URN"] = org_urn
    res = SovereignCredentialVault.store_service_bundle(
        "linkedin_api",
        username="gary-leckey-4136a3278",
        fields=fields,
        comment="Aureon-OS Encrypted LinkedIn Official REST API v2 OAuth2 Credentials",
    )
    print("\nVault store result:", json.dumps(res, indent=2))
    print("\nVerifying live LinkedIn /v2/userinfo & Hugging Face sync...")
    sync = sync_social_profiles_and_monitor(allow_live=True)
    print(json.dumps({"vault": linkedin_vault_readiness(), "linkedin": sync.get("linkedin"), "secrets_exposed": False}, indent=2))
    return 0 if (sync.get("linkedin") or {}).get("oauth_live") else 1


def cmd_youtube() -> int:
    """Masked setup / rotation for YouTube Data API v3 OAuth2 credentials in Windows DPAPI Vault."""
    from aureon.intelligence.sovereign_autonomous_content_pipeline import youtube_vault_readiness

    print("\n=== Aureon-OS YouTube Data API v3 OAuth2 Setup (Windows DPAPI Vault) ===")
    print("Stores your Google OAuth2 Desktop client & refresh token exclusively in OS-encrypted Windows Vault.\n")
    client_id = _prompt("Google OAuth2 Client ID", "")
    channel_id = _prompt("YouTube Channel ID (optional)", "")
    client_secret = getpass.getpass("Enter Google OAuth2 Client Secret (hidden): ").strip()
    refresh_token = getpass.getpass("Enter YouTube OAuth2 Refresh Token (hidden): ").strip()
    if not all((client_id, client_secret, refresh_token)):
        print("Aborted: Client ID, Client Secret, and Refresh Token are required.")
        return 1
    fields = {
        "YOUTUBE_CLIENT_ID": client_id,
        "YOUTUBE_CLIENT_SECRET": client_secret,
        "YOUTUBE_REFRESH_TOKEN": refresh_token,
    }
    if channel_id:
        fields["YOUTUBE_CHANNEL_ID"] = channel_id
    res = SovereignCredentialVault.store_service_bundle(
        "youtube_api",
        username=channel_id or "aureon-youtube-channel",
        fields=fields,
        comment="Aureon-OS Encrypted YouTube Data API v3 OAuth2 Credentials",
    )
    print("\nVault store result:", json.dumps(res, indent=2))
    print("Status:", json.dumps(youtube_vault_readiness(), indent=2))
    return 0 if res.get("ok") else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Aureon-OS Encrypted Business Accounts Onboarding & Status")
    ap.add_argument("--status", action="store_true", help="Show live status of all business accounts & vaults")
    ap.add_argument("--aureon-unified", action="store_true", help="One-step masked setup for unified Home.pl E-mail + FTPS account")
    ap.add_argument("--all-mailboxes", action="store_true", help="One-step masked setup for admin@, enquiries@, and gary@ mailboxes")
    ap.add_argument("--homepl-ftps", action="store_true", help="Configure Home.pl FTPS in Windows DPAPI Vault")
    ap.add_argument("--mailbox", action="store_true", help="Configure custom-domain IMAP/SMTP mailbox in Windows DPAPI Vault")
    ap.add_argument("--sumup", action="store_true", help="Configure or rotate SumUp Business Banking API key in Windows DPAPI Vault")
    ap.add_argument("--linkedin", action="store_true", help="Configure LinkedIn Official REST API v2 OAuth2 token in Windows DPAPI Vault")
    ap.add_argument("--youtube", action="store_true", help="Configure YouTube Data API v3 OAuth2 credentials in Windows DPAPI Vault")
    ap.add_argument("--preset", choices=["aureon", "admin", "enquiries", "gary"], default="aureon", help="Mailbox preset")
    args = ap.parse_args()
    if args.youtube:
        return cmd_youtube()
    if args.linkedin:
        return cmd_linkedin()
    if args.sumup:
        return cmd_sumup()
    if args.aureon_unified:
        return cmd_aureon_unified()
    if args.all_mailboxes:
        return cmd_all_mailboxes()
    if args.homepl_ftps:
        return cmd_homepl_ftps()
    if args.mailbox:
        return cmd_mailbox(args.preset)
    return cmd_status()


if __name__ == "__main__":
    raise SystemExit(main())
