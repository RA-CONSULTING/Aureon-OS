"""Tests for Aureon's Business Accounts, Company Websites & Business Email 7-Layer Hub."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.integrations.business_accounts_connector_hub import (
    COMPANY_PROFILE,
    COMPANY_WEB_PROPERTIES,
    EXTERNAL_PORTALS_REQUIRING_USER_SIGNIN,
    SovereignBusinessAccountConnector,
    SovereignCompanyWebsiteMonitor,
    _redact,
    run_business_accounts_full_7layer_integration,
)
from aureon.integrations.office.solo_operator import run_logistics_office_solo_cycle
from aureon.intelligence.autonomous_cli_dispatcher import _BUSINESS_ACCOUNTS_HUB_RE


def test_company_profile_10_web_properties_and_honest_external_portals():
    assert COMPANY_PROFILE["company_number"] == "NI696693"
    assert COMPANY_PROFILE["primary_email"] == "gaxlec@gmail.com"
    assert "garethleckey@msn.com" in COMPANY_PROFILE["verified_sendas_emails"]
    assert COMPANY_PROFILE["github_org"] == "RA-CONSULTING"
    assert len(COMPANY_WEB_PROPERTIES) == 10
    urls = {p["url"] for p in COMPANY_WEB_PROPERTIES}
    assert "https://aureonzorzatechnologies.pl/" in urls
    assert "https://github.com/RA-CONSULTING/Aureon-OS" in urls
    assert "https://aureon-fusion-operator-25xhneniva-ew.a.run.app/" in urls
    assert len(EXTERNAL_PORTALS_REQUIRING_USER_SIGNIN) == 3
    for portal in EXTERNAL_PORTALS_REQUIRING_USER_SIGNIN:
        assert "AUTH" in portal["status"]


def test_zero_trust_secret_redaction_strips_tokens():
    sample = "Authorization: Bearer abc12345678901234567890 gho_SecretTokenValue123456789 ya29.GoogleOAuthSecret123456789012345"
    clean = _redact(sample)
    assert "abc12345678901234567890" not in clean
    assert "gho_SecretTokenValue123456789" not in clean
    assert "ya29.GoogleOAuthSecret123456789012345" not in clean
    assert "[REDACTED_TOKEN]" in clean


def test_mocked_oauth2_gmail_gdrive_github_probes():
    gmail_sendas = "gaxlec@gmail.com  (default)  verified\ngarethleckey@msn.com  accepted"
    gmail_labels = (
        "ID  NAME  TYPE\nINBOX  INBOX  system\nLabel_1  Business/Aureon-Ops  user\nLabel_2  Outreach/Warm-Pipeline  user\n"
        "Label_3  Clients  user\nLabel_4  Invoices  user\nLabel_5  SRC Engineering  user"
    )
    gmail_inbox = (
        "ID  FROM  SUBJECT  DATE\n"
        "19d0a1b2c3d4e5f6  notifications@vercel.com  Production deployment failed for aureon-trading  2026-12-30\n"
        "19d0a1b2c3d4e5f7  partner@example.com  Aureon Enterprise Proposal  2026-12-30"
    )
    gmail_drafts = "r1234567890  Draft reply to investor"

    def fake_gmail_cli(cmd, *, timeout=12):
        sub = " ".join(cmd)
        if "sendas" in sub:
            return True, gmail_sendas, ""
        if "labels" in sub:
            return True, gmail_labels, ""
        if "in:inbox" in sub:
            return True, gmail_inbox, ""
        if "is:unread" in sub:
            return True, gmail_inbox, ""
        if "drafts" in sub:
            return True, gmail_drafts, ""
        return False, "", "unknown"

    with (
        patch("aureon.integrations.business_accounts_connector_hub.shutil.which", return_value="gmail"),
        patch("aureon.integrations.business_accounts_connector_hub._run_cli", side_effect=fake_gmail_cli),
    ):
        g = SovereignBusinessAccountConnector.probe_gmail_business_account(allow_live=True, max_messages=5)
    assert g["ok"] and g["connected"]
    assert g["status"] == "AUTHENTICATED_OAUTH2_LIVE"
    assert g["auto_send_blocked_by_governance"] is True
    assert len(g["sendas_emails"]) == 2
    assert len(g["business_labels"]) >= 5
    assert g["inbox_sampled"] == 2
    assert any("Vercel" in a["summary"] for a in g["ops_alerts"])

    def fake_gdrive_cli(cmd, *, timeout=12):
        if "quota" in cmd:
            return True, "Used: 163.8 GB\nLimit: 20480.0 GB", ""
        return True, "ID  NAME\n1abc  Aureon\n2def  Audit", ""

    with (
        patch("aureon.integrations.business_accounts_connector_hub.shutil.which", return_value="gdrive"),
        patch("aureon.integrations.business_accounts_connector_hub._run_cli", side_effect=fake_gdrive_cli),
    ):
        gd = SovereignBusinessAccountConnector.probe_gdrive_business_account(allow_live=True)
    assert gd["ok"] and gd["connected"]
    assert gd["quota_used"] == "163.8 GB"
    assert gd["root_items_sampled"] == 2

    def fake_gh_cli(cmd, *, timeout=14):
        if "status" in cmd:
            return True, "Logged in to github.com account Gary-leckey (oauth_token)", ""
        if "RA-CONSULTING" in cmd:
            return True, json.dumps([{"name": "Aureon-OS", "url": "https://github.com/RA-CONSULTING/Aureon-OS", "homepageUrl": "https://aureonzorzatechnologies.pl/", "isPrivate": False}]), ""
        return True, json.dumps([{"name": "aureon-research", "url": "https://github.com/Gary-leckey/aureon-research", "homepageUrl": "", "isPrivate": False}]), ""

    with (
        patch("aureon.integrations.business_accounts_connector_hub._find_gh_cli", return_value="gh"),
        patch("aureon.integrations.business_accounts_connector_hub._run_cli", side_effect=fake_gh_cli),
    ):
        gh = SovereignBusinessAccountConnector.probe_github_business_account(allow_live=True)
    assert gh["ok"] and gh["connected"]
    assert gh["github_user"] == "Gary-leckey"
    assert gh["total_repos_linked"] == 2
    assert "https://aureonzorzatechnologies.pl/" in gh["public_homepages"]


def test_office_solo_operator_gmail_business_bridge(tmp_path: Path):
    sample_doc = tmp_path / "company_snapshot.md"
    sample_doc.write_text("# R&A Consulting\n", encoding="utf-8")

    # 1. Backward-compatible default (read_gmail_business=False)
    r_skip = run_logistics_office_solo_cycle(
        output_dir=tmp_path / "out1",
        proof_dir=tmp_path / "proof1",
        watched_paths=[str(sample_doc)],
        read_outlook=False,
        allow_live_actions=False,
        persist=True,
    )
    assert r_skip["ok"]
    assert r_skip["gmail_intake"]["status"] == "skipped"
    assert r_skip["queue_size"] == 1

    # 2. Wired Business Gmail intake queues real triage tasks without live sends
    fake_probe = {
        "ok": True,
        "connected": True,
        "primary_email": "gaxlec@gmail.com",
        "sendas_emails": [{"email": "gaxlec@gmail.com"}],
        "business_labels": ["Business/Aureon-Ops", "Clients"],
        "recent_messages": [
            {"id": "19d0a1b2c3d4e5f6", "from": "notifications@vercel.com", "subject": "Deployment failed", "date": "2026-12-30"},
        ],
        "ops_alerts": [{"severity": "HIGH", "summary": "Vercel build failed"}],
    }
    with patch(
        "aureon.integrations.business_accounts_connector_hub.SovereignBusinessAccountConnector.probe_gmail_business_account",
        return_value=fake_probe,
    ):
        r_live = run_logistics_office_solo_cycle(
            output_dir=tmp_path / "out2",
            proof_dir=tmp_path / "proof2",
            watched_paths=[str(sample_doc)],
            read_outlook=False,
            read_gmail_business=True,
            allow_live_actions=False,
            persist=True,
        )
    assert r_live["ok"]
    assert r_live["gmail_intake"]["status"] == "read"
    assert r_live["queue_size"] == 2
    assert any(q["task"] == "business_email_triage" for q in r_live["queue"])
    assert r_live["live_actions"]["allowed_now"] is False


def test_borg_vault_toolbox_7layer_registration_and_cli_regex(tmp_path: Path):
    vpath = tmp_path / "borg_biz_hub.jsonl"
    a_res = BorgReplicatorEngine.assimilate_business_accounts_hub(
        {
            "gmail_connected": True,
            "gdrive_connected": True,
            "github_connected": True,
            "websites_online": 9,
            "websites_total": 10,
            "ops_alerts_count": 3,
        },
        vault_path=vpath,
    )
    assert a_res["ok"] and a_res["assimilated"]
    rec = BorgReplicatorEngine.recall_business_accounts_hub(limit=3, vault_path=vpath)
    assert rec["total_in_vault"] == 1
    assert rec["matches"][0]["websites_online"] == 9
    assert rec["matches"][0]["auto_send_email"] is False

    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 255
    assert len(summary["by_layer"]) == 7

    expected_by_layer = {
        "business_ops_health_snapshot": "operator",
        "office_probe_business_gmail_inbox": "office",
        "office_probe_business_gdrive_cloud": "office",
        "vm_audit_company_website_chrome": "vm_control",
        "business_probe_github_org_repos": "intelligence_and_oss",
        "business_monitor_all_company_websites": "intelligence_and_oss",
        "run_business_accounts_full_7layer_integration": "intelligence_and_oss",
    }
    for tname, expected_layer in expected_by_layer.items():
        info = tb.inspect(tname)
        assert info["ok"], f"Missing tool {tname}"
        assert info["layer"] == expected_layer

    assert _BUSINESS_ACCOUNTS_HUB_RE.search(
        "log into the business accounts and link up the companys websites and business emails"
    )
    assert _BUSINESS_ACCOUNTS_HUB_RE.search("audit company websites and check business email inbox")


def test_full_7layer_business_hub_offline_end_to_end(tmp_path: Path):
    web_off = SovereignCompanyWebsiteMonitor.monitor_all_company_websites(allow_network=False)
    assert web_off["ok"] and web_off["total_properties"] == 10

    with patch.object(
        BorgReplicatorEngine,
        "business_accounts_hub_vault_path",
        staticmethod(lambda vp=None: vp or (tmp_path / "borg_biz_offline.jsonl")),
    ):
        rep = run_business_accounts_full_7layer_integration(
            allow_live_accounts=False,
            allow_network=False,
            capture_chrome=False,
            sync_to_obsidian=False,
            out_dir=tmp_path / "hub_out",
        )
    assert rep["ok"] is True
    assert rep["verdict"] == "BUSINESS_ACCOUNTS_WEBSITES_EMAIL_7LAYER_LIVE"
    assert len(rep["layers_7_integration_matrix"]) == 7
    assert all(row["ok"] for row in rep["layers_7_integration_matrix"])
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()
    assert rep["orders"] == 0
    assert rep["observation_only"] is True
    assert rep["auto_send_email"] is False
    assert rep["secrets_logged"] is False
