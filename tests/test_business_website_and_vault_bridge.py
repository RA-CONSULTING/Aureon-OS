"""Tests for Aureon's OS-Encrypted Credential Vault & Home.pl Corporate Website Bridge."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from aureon.integrations.business_website_and_vault_bridge import (
    HOMEPL_REQUIRED_KEYS,
    SovereignCorporateWebsiteBridge,
    SovereignCredentialVault,
)


def test_credential_vault_masks_secrets_and_never_leaks_plaintext():
    fake_bundle = {
        "service": "homepl_ftps",
        "updated_utc": "2027-01-01T15:00:00Z",
        "fields": {
            "HOMEPL_FTPS_HOST": "serwer2636460.home.pl",
            "HOMEPL_FTPS_USER": "aureon_ftps_user",
            "HOMEPL_FTPS_PASSWORD": "SuperSecretNeverPrintValue99!",
            "HOMEPL_FTPS_REMOTE_ROOT": "/public_html",
            "HOMEPL_FTPS_PORT": "990",
            "HOMEPL_FTPS_MODE": "implicit",
        },
    }
    with patch.object(SovereignCredentialVault, "_read_raw_bundle", return_value=fake_bundle):
        st = SovereignCredentialVault.service_status("homepl_ftps", required_keys=HOMEPL_REQUIRED_KEYS, env={})
    assert st["ok"] is True
    assert st["configured"] is True
    assert st["missing_keys"] == []
    assert st["secrets_exposed"] is False
    assert "SuperSecretNeverPrintValue99!" not in str(st)
    assert st["preview_masked"]["HOMEPL_FTPS_PASSWORD"] == "[STORED_IN_OS_VAULT]"
    assert st["preview_masked"]["HOMEPL_FTPS_HOST"] == "serwer2636460.home.pl"


def test_credential_vault_runtime_env_overlay_respects_process_env():
    fake_bundle = {"fields": {"HOMEPL_FTPS_HOST": "vault.home.pl", "HOMEPL_FTPS_PORT": "990"}}
    with patch.object(SovereignCredentialVault, "_read_raw_bundle", return_value=fake_bundle):
        merged = SovereignCredentialVault.load_runtime_env_for_service(
            "homepl_ftps",
            allowed_keys=("HOMEPL_FTPS_HOST", "HOMEPL_FTPS_PORT"),
            base_env={"HOMEPL_FTPS_HOST": "override.home.pl"},
        )
    assert merged["HOMEPL_FTPS_HOST"] == "override.home.pl"
    assert merged["HOMEPL_FTPS_PORT"] == "990"


def test_corporate_website_audit_and_offline_drift():
    aud = SovereignCorporateWebsiteBridge.audit_corporate_website()
    assert aud["ok"] is True
    assert aud["errors_count"] == 0
    assert aud["html_pages_count"] >= 15

    dr = SovereignCorporateWebsiteBridge.check_live_vs_local_website_drift(allow_network=False)
    assert dr["ok"] is True
    assert dr["routes_checked"] == 5
    assert all(r["local_exists"] for r in dr["routes"])


def test_corporate_website_homepl_release_package_and_dry_run(tmp_path: Path):
    rel = SovereignCorporateWebsiteBridge.stage_and_build_homepl_release(out_dir=tmp_path / "rel")
    assert rel["ok"] is True
    assert rel["remote_write_performed"] is False
    assert rel["manifest_files_count"] >= 20
    assert Path(rel["hashes_manifest"]).is_file()
    assert Path(rel["zip_path"]).is_file()
    # Deploy gate must fail closed when FTPS credentials are absent
    dep = SovereignCorporateWebsiteBridge.deploy_homepl_release_with_vault(rel["package_dir"], dry_run=False)
    assert dep["ok"] is False
    assert dep["remote_write_performed"] is False
    ftps_chk = SovereignCorporateWebsiteBridge.test_homepl_ftps_connection()
    assert ftps_chk["secrets_exposed"] is False
