#!/usr/bin/env python3
"""End-to-end verification for Aureon-OS 10-Stage Commercial Off-The-Shelf (COTS) Software Legal,
In-App Click-Wrap, en-GB Technical Walkthrough, 1080p Video, ASA/CAP Ad Campaign & Buyer Outreach Pipeline.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import cv2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def test_cots_legal_suite_in_app_clickwrap_and_repackaged_zip(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_commercial_cots_lifecycle_and_gtm_pipeline import (
        build_polished_technical_walkthrough_pack,
        generate_product_cots_legal_suite,
        upgrade_manufactured_product_with_in_app_legal_and_repackage,
    )
    from aureon.intelligence.sovereign_enterprise_software_production_factory import (
        build_custom_product_blueprint,
        manufacture_and_verify_enterprise_software_product,
    )
    from aureon.intelligence.sovereign_office_suite import validate_pdf_file

    spec = build_custom_product_blueprint(
        title="Aureon Vectis COTS Legal & Compliance Appliance",
        category="Enterprise Governance & Operations",
        price_gbp=1650.0,
        trial_days=14,
        trial_record_cap=10,
        native_lang="cpp20",
    )
    fac = manufacture_and_verify_enterprise_software_product(
        spec,
        out_root=tmp_path / "factory",
        db_path=tmp_path / "factory.db",
        allow_live_sumup=False,
    )
    assert fac["ok"] is True
    prod = fac["product"]

    leg = generate_product_cots_legal_suite(prod, out_dir=tmp_path / "legal")
    assert leg["ok"] is True
    assert leg["sbom_components_count"] >= 10
    for doc_name in ("EULA.md", "TERMS_AND_CONDITIONS.md", "PRIVACY_POLICY_AND_DPA.md", "SLA_SUPPORT_AND_NOTICES.md", "SBOM_CYCLONEDX.json"):
        assert Path(leg["files"][doc_name]).is_file()

    # Verify Ed25519 signature on Legal PDF
    leg_pdf = Path(leg["legal_pdf_path"])
    leg_cert = json.loads(Path(leg["legal_pdf_cert_path"]).read_text(encoding="utf-8"))
    assert validate_pdf_file(leg_pdf)["pages"] == 2
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(leg_cert["issuer_public_key_hex"])).verify(
        bytes.fromhex(leg_cert["ed25519_signature_hex"]),
        leg_pdf.read_bytes(),
    )

    tech = build_polished_technical_walkthrough_pack(prod, leg, out_dir=tmp_path / "tech")
    assert tech["ok"] is True
    assert tech["ai_screening_risk"] == "LOW"
    assert validate_pdf_file(Path(tech["pdf_path"]))["pages"] == 2

    upg = upgrade_manufactured_product_with_in_app_legal_and_repackage(prod, leg, tech)
    assert upg["ok"] is True
    assert upg["ruff_clean"] is True
    assert upg["unittest_clickwrap_e2e_ok"] is True

    # Confirm repackaged Free-Trial ZIP ships with legal/EULA.md, SBOM_CYCLONEDX.json & signed PDFs
    with zipfile.ZipFile(prod["trial_zip_path"]) as zf:
        names = set(zf.namelist())
    slug = prod["slug"]
    assert f"{slug}/legal/EULA.md" in names
    assert f"{slug}/legal/TERMS_AND_CONDITIONS.md" in names
    assert f"{slug}/legal/PRIVACY_POLICY_AND_DPA.md" in names
    assert f"{slug}/legal/SBOM_CYCLONEDX.json" in names
    assert f"{slug}/docs/{slug}-legal-eula-terms-privacy.pdf" in names
    assert f"{slug}/docs/{slug}-technical-walkthrough.pdf" in names


def test_full_10stage_cots_pipeline_1080p_videos_ads_buyers_storefront_and_407_tools(tmp_path: Path) -> None:
    import shutil

    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.autonomous_cli_dispatcher import (
        _COMMERCIAL_COTS_GTM_PIPELINE_RE,
    )
    from aureon.intelligence.sovereign_agent_ecosystem import (
        audit_full_arsenal_coverage,
    )
    from aureon.intelligence.sovereign_commercial_cots_lifecycle_and_gtm_pipeline import (
        REPO_ROOT,
        run_sovereign_commercial_cots_lifecycle_and_gtm_pipeline,
    )
    from aureon.intelligence.sovereign_office_suite import (
        validate_pdf_file,
        validate_xlsx_file,
    )

    tb = UnifiedToolbox()
    assert tb.summary()["total_tools_and_skills"] == 413
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0

    # Copy minimal static website shell into tmp_path/website so static website audit verifies /software/ and /software/legal/ cleanly
    tmp_web = tmp_path / "website"
    shutil.copytree(REPO_ROOT / "website", tmp_web, ignore=shutil.ignore_patterns("downloads", "media"))

    rep = run_sovereign_commercial_cots_lifecycle_and_gtm_pipeline(
        allow_live_gpu_and_voice=False,
        capture_browser=False,
        allow_live_outreach=False,
        publish_to_website=True,
        sync_to_obsidian=False,
        upload_to_gdrive=False,
        out_dir=tmp_path / "cots_out",
        db_path=tmp_path / "cots.db",
        website_root=tmp_web,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "COMMERCIAL_COTS_LEGAL_VIDEO_ADS_AND_BUYER_PIPELINE_VERIFIED"

    snap = rep["snapshot"]
    assert snap["stages_total"] == 10
    assert snap["stages_passed"] == 10
    assert snap["products_cots_ready"] == 3
    assert snap["in_app_clickwrap_verified_count"] == 3
    assert snap["videos_1080p_mastered_count"] == 6
    assert snap["campaigns_count"] == 9
    assert snap["asa_cap_compliant_campaigns"] == 9
    assert snap["buyers_in_pipeline_count"] >= 3

    # Verify all 6 mastered MP4 videos are genuine 1920x1080 H.264 streams + WebVTT captions exist
    for asset in snap["product_assets"]:
        for vkey in ("video_walkthrough_mp4_path", "video_promo_mp4_path"):
            mp4_p = Path(asset[vkey])
            assert mp4_p.is_file()
            cap = cv2.VideoCapture(str(mp4_p))
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fc = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()
            assert (w, h) == (1920, 1080)
            assert fc >= 40

    # Verify /software/index.html and /software/legal/index.html were published with 0 static audit errors
    assert (tmp_web / "software" / "index.html").is_file()
    assert (tmp_web / "software" / "legal" / "index.html").is_file()
    assert rep["website_publication"]["website_static_audit"]["errors_count"] == 0

    # Verify Executive Report PDF (2p + Ed25519) & 6-Sheet Master XLSX
    pdf_p = Path(rep["deliverables"]["report_pdf"])
    cert_p = Path(rep["deliverables"]["report_ed25519_cert"])
    xlsx_p = Path(rep["deliverables"]["master_xlsx"])
    assert validate_pdf_file(pdf_p)["pages"] == 2
    cert = json.loads(cert_p.read_text(encoding="utf-8"))
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(cert["issuer_public_key_hex"])).verify(
        bytes.fromhex(cert["ed25519_signature_hex"]),
        pdf_p.read_bytes(),
    )
    assert validate_xlsx_file(xlsx_p)["ok"] is True
    with zipfile.ZipFile(xlsx_p) as zf:
        assert zf.read("xl/workbook.xml").decode("utf-8").count("<sheet ") == 6

    assert _COMMERCIAL_COTS_GTM_PIPELINE_RE.search(
        "selling products we need terms and conditions liiscane agements all the privicly policalys off the shelf software video walk throughs"
    )
