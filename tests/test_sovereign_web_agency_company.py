"""Tests for Aureon's Sovereign Website Building, Maintenance & Editing Company."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from unittest.mock import patch

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _WEB_AGENCY_COMPANY_RE
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage
from aureon.intelligence.sovereign_web_agency_company import (
    WEB_AGENCY_24_CAPABILITIES,
    WEB_AGENCY_COMPETITORS,
    WEBSITE_ROOT,
    audit_web_agency_parity,
    maintain_and_upgrade_existing_website,
    run_sovereign_web_agency_company,
    scaffold_client_or_microsite_project,
    submit_agent_website_feature_update,
)


def _clone_website_for_test(tmp_path: Path) -> Path:
    dest = tmp_path / "website_copy"
    shutil.copytree(WEBSITE_ROOT, dest)
    return dest


def test_competitors_parity_maintenance_incremental_agent_updates_and_owner_guard(tmp_path: Path):
    assert len(WEB_AGENCY_COMPETITORS) == 12
    assert len(WEB_AGENCY_24_CAPABILITIES) == 24

    parity = audit_web_agency_parity()
    assert parity["ok"] is True
    assert parity["after_parity_pct"] == 100.0
    assert parity["parity_gain_pct"] > 50.0
    assert parity["annual_web_agency_spend_replaced_gbp"] == 141600

    wcopy = _clone_website_for_test(tmp_path)
    lpath = tmp_path / "ledger.jsonl"

    # 1. Existing website maintenance upgrades missing Schema.org JSON-LD safely
    maint = maintain_and_upgrade_existing_website(website_root=wcopy, dry_run=False, ledger_path=lpath)
    assert maint["ok"] is True
    assert maint["static_audit"]["ok"] is True
    assert maint["seo_after"]["coverage"]["schema_jsonld_pct"] == 100.0

    # 2. OWNER_CONTROL.md guard blocks personal mailbox from public website copy
    blocked = submit_agent_website_feature_update(
        feature_id="bad_pii_test",
        title="Contact test",
        summary="Email gaxlec@gmail.com directly.",
        requesting_squad="S04_websites_devops",
        division="DIV-03",
        verification_evidence="test",
        website_root=wcopy,
        ledger_path=lpath,
    )
    assert blocked["ok"] is False and blocked["blocked"] is True

    # 3. Incremental agent-driven feature update + en-GB polish + idempotent update
    u1 = submit_agent_website_feature_update(
        feature_id="test_agent_feature",
        title="Automated SEO and Clarity Pipeline",
        summary="Our Belfast engineering team at R&A Consulting (NI696693) can optimize organization pages in 5 seconds with zero errors.",
        requesting_squad="S04_websites_devops",
        division="DIV-03: Digital Presence",
        verification_evidence="pytest + static audit PASS",
        website_root=wcopy,
        ledger_path=lpath,
    )
    assert u1["ok"] is True
    assert "optimise" in u1["feature"]["summary"]
    assert "organisation" in u1["feature"]["summary"]
    assert (wcopy / "projects" / "aureon-os" / "capabilities" / "index.html").is_file()
    assert "projects/aureon-os/capabilities/" in (wcopy / "sitemap.xml").read_text(encoding="utf-8")

    # Submitting a 2nd new feature increments cleanly on top of the first
    u2 = submit_agent_website_feature_update(
        feature_id="second_agent_feature",
        title="Live Telemetry Verification Module",
        summary="Validates live status across 58 pages in 2 seconds for R&A Consulting (NI696693).",
        requesting_squad="S16_qc_organism_kaizen",
        division="DIV-06: Security & QC",
        verification_evidence="Universal QC 100/100",
        website_root=wcopy,
        ledger_path=lpath,
    )
    assert u2["ok"] is True
    assert u2["total_features_published"] == u1["total_features_published"] + 1
    assert lpath.is_file() and len(lpath.read_text(encoding="utf-8").splitlines()) >= 2
    last_rec = json.loads(lpath.read_text(encoding="utf-8").splitlines()[-1])
    assert len(last_rec["entry_sha256"]) == 64

    # 4. Standalone new microsite scaffolder
    ms = scaffold_client_or_microsite_project(
        site_name="Belfast Demo Portal",
        slug="belfast_demo",
        tagline="Local sovereign workflows built in Belfast for UK operators.",
        out_dir=tmp_path / "built",
    )
    assert ms["ok"] is True
    assert (Path(ms["site_dir"]) / "index.html").is_file()


def test_toolbox_292_squad_s04_zero_orphans_borg_and_cli_8y(tmp_path: Path):
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 292
    assert len(summary["by_layer"]) == 7

    for tname in (
        "web_agency_scan_competitors_and_parity",
        "web_agency_maintain_existing_website",
        "web_agency_submit_agent_feature_update",
        "run_sovereign_web_agency_company",
    ):
        info = tb.inspect(tname)
        assert info["ok"], f"Missing tool {tname}"
        assert info["layer"] == "intelligence_and_oss"
        assert _classify_tool_to_squad(tname, "intelligence_and_oss", []) == "S04_websites_devops"

    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["schema_verified_pct"] == 100.0

    vp = tmp_path / "borg_web.jsonl"
    ares = BorgReplicatorEngine.assimilate_web_agency_company(
        {
            "run_id": "web_test_01",
            "competitors_verified": 12,
            "after_parity_pct": 100.0,
            "annual_replaced_gbp": 141600,
            "pages_total": 58,
            "pages_upgraded": 40,
            "seo_score_after": 89.5,
            "agent_features_count": 5,
            "chrome_viewports_passed": 6,
            "qc_mean_score": 100.0,
        },
        vault_path=vp,
    )
    assert ares["ok"] and ares["assimilated"]
    rec = BorgReplicatorEngine.recall_web_agencies(limit=3, vault_path=vp)
    assert rec["total_in_vault"] == 1

    assert _WEB_AGENCY_COMPANY_RE.search("build its full website building and maintaining company and update its own existing websites")
    assert not should_start_build_interview("build its full website building and maintaining company")


def test_web_agency_company_offline_end_to_end(tmp_path: Path):
    wcopy = _clone_website_for_test(tmp_path)
    with patch.object(
        BorgReplicatorEngine,
        "web_agency_vault_path",
        staticmethod(lambda vp=None: vp or (tmp_path / "borg_web_offline.jsonl")),
    ):
        rep = run_sovereign_web_agency_company(
            allow_network=False,
            apply_to_corporate_website=True,
            stage_homepl_package=False,
            send_director_briefing=False,
            capture_chrome=False,
            sync_to_obsidian=False,
            website_root=wcopy,
            out_dir=tmp_path / "web_out",
        )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_WEB_BUILDING_AND_MAINTENANCE_COMPANY_VERIFIED"
    assert len(rep["agent_incremental_updates"]) == 5
    assert rep["website_maintenance"]["static_audit"]["ok"] is True
    assert rep["website_maintenance"]["seo_after"]["coverage"]["schema_jsonld_pct"] == 100.0
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()
    assert rep["remote_write_performed"] is False
    assert rep["orders"] == 0
