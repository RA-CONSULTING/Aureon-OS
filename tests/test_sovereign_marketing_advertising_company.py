"""Tests for Aureon's Sovereign Marketing & Advertising Company (12 Competitors, 5 Creatives, CRO/MMM, Shapley, SEO)."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from PIL import Image

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _MARKETING_ADVERTISING_COMPANY_RE
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage
from aureon.intelligence.sovereign_marketing_advertising_company import (
    MARKETING_24_CAPABILITIES,
    MARKETING_ADTECH_COMPETITORS,
    audit_ad_policy_compliance,
    audit_marketing_agency_parity,
    audit_own_website_seo_and_cro,
    build_30_day_marketing_calendar,
    build_multi_channel_campaign_blueprint,
    generate_ad_creative_suite,
    run_ab_cro_and_media_mix_optimizer,
    run_multi_touch_attribution_engine,
    run_sovereign_marketing_advertising_company,
)


def test_competitors_parity_compliance_science_and_seo(tmp_path: Path):
    assert len(MARKETING_ADTECH_COMPETITORS) == 12
    assert len(MARKETING_24_CAPABILITIES) == 24

    parity = audit_marketing_agency_parity()
    assert parity["ok"] is True
    assert parity["after_parity_pct"] == 100.0
    assert parity["parity_gain_pct"] > 50.0
    assert parity["annual_martech_and_agency_replaced_gbp"] == 148200

    # 5 programmatic ad creatives rendered at exact platform dimensions
    creatives = generate_ad_creative_suite(out_dir=tmp_path)
    assert creatives["ok"] is True
    assert creatives["creatives_count"] == 5
    for c in creatives["creatives"]:
        with Image.open(c["file"]) as im:
            assert im.size == (c["width"], c["height"])

    # 6 campaigns + strict Google RSA char limits + ASA/CAP/Sizzle compliance pass
    camp = build_multi_channel_campaign_blueprint()
    assert camp["ok"] is True
    assert camp["campaigns_count"] == 6
    assert camp["rsa_char_limits_valid"] is True
    assert camp["ad_policy_compliance"]["ok"] is True
    assert camp["ad_spend_authorized_gbp"] == 0.0
    assert camp["auto_publish"] is False

    # Verify ASA/CAP compliance gate catches banned claims & robotic jargon fail-closed
    bad_audit = audit_ad_policy_compliance(
        [
            {"label": "bad1", "text": "Guaranteed profit and 100% risk-free returns today!"},
            {"label": "bad2", "text": "Our sqlite ed25519 telemetry pipeline is great."},
        ]
    )
    assert bad_audit["ok"] is False
    assert bad_audit["violations_count"] >= 3

    # Statistical Z-Test CRO + Hill-Curve MMM + Shapley Attribution conservation
    mmm = run_ab_cro_and_media_mix_optimizer(monthly_budget_gbp=10000.0)
    assert mmm["ok"] is True
    assert mmm["ad_spend_authorized_gbp"] == 0.0
    assert all(t["significant_95pct"] for t in mmm["ab_cro_experiments"])
    assert mmm["blended_projected_roas"] >= 3.0

    attr = run_multi_touch_attribution_engine()
    assert attr["ok"] is True
    assert attr["shapley_conservation_verified"] is True
    assert abs(attr["shapley_sum_gbp"] - attr["total_attributed_revenue_gbp"]) < 0.1

    # Live technical SEO crawl of corporate website/
    seo = audit_own_website_seo_and_cro()
    assert seo["ok"] is True
    assert seo["pages_crawled"] >= 50

    cal = build_30_day_marketing_calendar()
    assert cal["ok"] is True
    assert cal["days"] == 30
    assert cal["auto_publish"] is False


def test_toolbox_284_squad_s09_zero_orphans_borg_and_cli(tmp_path: Path):
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 284
    assert len(summary["by_layer"]) == 7

    for tname in (
        "marketing_agency_scan_competitors_and_parity",
        "marketing_agency_generate_ad_creatives_and_campaigns",
        "marketing_agency_run_cro_mmm_and_attribution",
        "run_sovereign_marketing_advertising_company",
    ):
        info = tb.inspect(tname)
        assert info["ok"], f"Missing tool {tname}"
        assert info["layer"] == "intelligence_and_oss"

    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["schema_verified_pct"] == 100.0
    assert _classify_tool_to_squad("run_sovereign_marketing_advertising_company", "intelligence_and_oss", []) == "S09_brand_design_marketing"
    assert _classify_tool_to_squad("marketing_agency_scan_competitors_and_parity", "intelligence_and_oss", []) == "S09_brand_design_marketing"
    assert int((cov["tools_by_squad"].get("S09_brand_design_marketing") or {}).get("count") or 0) >= 4

    vp = tmp_path / "borg_mkt.jsonl"
    ares = BorgReplicatorEngine.assimilate_marketing_agency_company(
        {
            "run_id": "mkt_test_01",
            "competitors_verified": 12,
            "after_parity_pct": 100.0,
            "annual_replaced_gbp": 148200,
            "creatives_count": 5,
            "campaigns_count": 6,
            "blended_roas": 7.5,
            "website_seo_score": 82.0,
            "qc_mean_score": 98.0,
        },
        vault_path=vp,
    )
    assert ares["ok"] and ares["assimilated"]
    rec = BorgReplicatorEngine.recall_marketing_agencies(limit=3, vault_path=vp)
    assert rec["total_in_vault"] == 1

    assert _MARKETING_ADVERTISING_COMPANY_RE.search("build its full marketing and advertising company for its business")
    assert not should_start_build_interview("build its full marketing and advertising company for its business")


def test_marketing_advertising_company_offline_end_to_end(tmp_path: Path):
    with patch.object(
        BorgReplicatorEngine,
        "marketing_agency_vault_path",
        staticmethod(lambda vp=None: vp or (tmp_path / "borg_mkt_offline.jsonl")),
    ):
        rep = run_sovereign_marketing_advertising_company(
            allow_network=False,
            monthly_budget_gbp=10000.0,
            send_director_briefing=False,
            capture_chrome=False,
            sync_to_obsidian=False,
            out_dir=tmp_path / "mkt_out",
        )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_MARKETING_AND_ADVERTISING_COMPANY_VERIFIED"
    assert rep["ad_creatives"]["creatives_count"] == 5
    assert rep["multi_channel_campaigns"]["campaigns_count"] == 6
    assert rep["universal_qc_gate"]["ok"] is True
    assert rep["universal_qc_gate"]["total"] == 7
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()
    assert rep["orders"] == 0
    assert rep["ad_spend_authorized_gbp"] == 0.0
    assert rep["auto_publish"] is False
    assert rep["observation_only"] is True
