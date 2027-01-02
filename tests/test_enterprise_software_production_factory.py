#!/usr/bin/env python3
"""End-to-end verification for Aureon-OS 7-Layer Enterprise Software Production Factory & Multi-Marketplace Publisher."""

from __future__ import annotations

import importlib.util
import json
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def test_dpapi_ed25519_license_signing_and_tamper_rejection(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_enterprise_software_production_factory import (
        get_factory_issuer_public_metadata,
        issue_enterprise_license_key,
        verify_enterprise_license_key_offline,
    )

    meta = get_factory_issuer_public_metadata()
    assert meta["ok"] is True
    assert meta["secrets_exposed"] is False
    assert len(meta["public_key_hex"]) == 64

    lic = issue_enterprise_license_key(
        slug="aureon-sentinel-uk-gdpr-ai-compliance-hub",
        licensee_org="Belfast Enterprise Holdings Ltd",
        seats=150,
        valid_days=365,
        db_path=tmp_path / "lic_test.db",
    )
    assert lic["ok"] is True
    assert lic["secrets_exposed"] is False
    tok = lic["license_token"]
    assert tok.startswith("AUREON-ENT-v1.")

    ok_ver = verify_enterprise_license_key_offline(
        tok,
        expected_slug="aureon-sentinel-uk-gdpr-ai-compliance-hub",
    )
    assert ok_ver["valid"] is True
    assert ok_ver["claims"]["licensee_org"] == "Belfast Enterprise Holdings Ltd"

    wrong_slug = verify_enterprise_license_key_offline(
        tok,
        expected_slug="aureon-nexus-q2c-finops-treasury-desk",
    )
    assert wrong_slug["valid"] is False
    assert wrong_slug["reason"] == "product_slug_mismatch"

    flip = "X" if tok[-2] != "X" else "Y"
    tampered = tok[:-2] + flip + tok[-1]
    bad_ver = verify_enterprise_license_key_offline(tampered)
    assert bad_ver["valid"] is False


def test_manufacture_custom_fullstack_product_7stage_trial_cap_and_ed25519_http_unlock(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_enterprise_software_production_factory import (
        build_custom_product_blueprint,
        issue_enterprise_license_key,
        manufacture_and_verify_enterprise_software_product,
    )

    spec = build_custom_product_blueprint(
        title="Aureon Kronos Enterprise SLA & Risk Desk",
        category="Enterprise Risk & Governance",
        price_gbp=1850.0,
        trial_days=14,
        trial_record_cap=4,
        native_lang="cpp20",
    )
    db_file = tmp_path / "factory_custom.db"
    res = manufacture_and_verify_enterprise_software_product(
        spec,
        out_root=tmp_path,
        db_path=db_file,
        allow_live_sumup=False,
    )
    assert res["ok"] is True
    assert res["product"]["all_7_stages_passed"] == 1
    assert res["product"]["stages_passed"] == 7
    assert Path(res["releases"]["trial_zip_path"]).is_file()
    assert Path(res["releases"]["enterprise_zip_path"]).is_file()
    assert Path(res["marketplaces"]["walkthrough_path"]).is_file()

    # Boot the manufactured standalone HTTP server and prove 4-record Trial Cap -> HTTP 402 -> Live Ed25519 Unlock -> HTTP 201!
    ws_dir = Path(res["product"]["workspace_dir"])
    sys.path.insert(0, str(ws_dir))
    saved = {k: sys.modules.get(k) for k in ("licensing", "licensing.trial_and_enterprise_license", "backend", "backend.core_engine", "backend.server")}
    for k in list(saved.keys()):
        sys.modules.pop(k, None)
    try:
        srv_spec = importlib.util.spec_from_file_location("backend.server", ws_dir / "backend" / "server.py")
        assert srv_spec is not None and srv_spec.loader is not None
        srv_mod = importlib.util.module_from_spec(srv_spec)
        srv_spec.loader.exec_module(srv_mod)

        srv = srv_mod.EnterpriseProductHTTPServer(("127.0.0.1", 0), db_path=tmp_path / "runtime_cap_test.db")
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        base = f"http://127.0.0.1:{port}"
        try:
            # 2 seed records exist; adding 2 more reaches trial_record_cap=4
            for i in range(2):
                req = urllib.request.Request(
                    base + "/api/v1/records",
                    data=json.dumps(
                        {
                            "title": f"Trial Evaluation Entry {i + 1}",
                            "department": "Risk Ops",
                            "classification": "TRIAL_EVAL",
                            "metric_value": 94.0 + i,
                            "owner_email": "evaluator@client.co.uk",
                        }
                    ).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as r:
                    assert r.status == 201

            # 5th record MUST hit HTTP 402 Payment/Upgrade Required in FREE_TRIAL_14D!
            cap_req = urllib.request.Request(
                base + "/api/v1/records",
                data=json.dumps(
                    {
                        "title": "Record Beyond Trial Cap",
                        "department": "Risk Ops",
                        "classification": "OVER_CAP",
                        "metric_value": 99.0,
                        "owner_email": "evaluator@client.co.uk",
                    }
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(cap_req, timeout=5)
            assert exc_info.value.code == 402

            # Issue & activate offline Ed25519 Enterprise License -> 5th record immediately succeeds (HTTP 201)!
            lic = issue_enterprise_license_key(slug=spec["slug"], licensee_org="Unlocked Enterprise Client Ltd", db_path=db_file)
            act_req = urllib.request.Request(
                base + "/api/v1/license/activate",
                data=json.dumps({"license_token": lic["license_token"]}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(act_req, timeout=5) as r_act:
                act_data = json.loads(r_act.read().decode("utf-8"))
            assert act_data["ok"] is True
            assert act_data["mode"] == "ENTERPRISE_FULL"

            with urllib.request.urlopen(cap_req, timeout=5) as r_after:
                assert r_after.status == 201
        finally:
            srv.shutdown()
            srv.server_close()
    finally:
        if str(ws_dir) in sys.path:
            sys.path.remove(str(ws_dir))
        for k, old_m in saved.items():
            if old_m is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = old_m


def test_full_3_suite_pipeline_rust_and_cpp20_ed25519_pdfs_xlsx_and_402_tools(tmp_path: Path) -> None:
    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.autonomous_cli_dispatcher import _SOFTWARE_PRODUCTION_FACTORY_RE
    from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
    from aureon.intelligence.sovereign_enterprise_software_production_factory import (
        run_sovereign_enterprise_software_production_factory,
    )
    from aureon.intelligence.sovereign_live_revenue_mission_control import (
        get_unified_live_dashboard_state,
    )
    from aureon.intelligence.sovereign_office_suite import (
        validate_pdf_file,
        validate_xlsx_file,
    )

    tb = UnifiedToolbox()
    sm = tb.summary()
    assert sm["total_tools_and_skills"] == 419
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0

    rep = run_sovereign_enterprise_software_production_factory(
        allow_network=False,
        allow_live_sumup=False,
        publish_to_website=False,
        upload_to_gdrive=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
        db_path=tmp_path / "full_factory.db",
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "ENTERPRISE_SOFTWARE_FACTORY_7LAYER_AND_MARKETPLACES_VERIFIED"
    snap = rep["catalog_snapshot"]
    assert snap["products_count"] == 3
    assert snap["products_certified_7of7"] == 3
    assert snap["marketplace_bundles_count"] == 21
    assert len(snap["verification_stages"]) == 21

    dl = rep["deliverables"]
    pdf_p = Path(dl["factory_report_pdf"])
    cert_p = Path(dl["factory_report_ed25519_json"])
    xlsx_p = Path(dl["factory_catalog_xlsx"])

    pv = validate_pdf_file(pdf_p)
    assert pv["ok"] is True and pv["pages"] == 2
    cert = json.loads(cert_p.read_text(encoding="utf-8"))
    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cert["issuer_public_key_hex"]))
    pub.verify(bytes.fromhex(cert["ed25519_signature_hex"]), pdf_p.read_bytes())

    xv = validate_xlsx_file(xlsx_p)
    assert xv["ok"] is True
    with zipfile.ZipFile(xlsx_p) as zf:
        assert zf.read("xl/workbook.xml").decode("utf-8").count("<sheet ") == 5

    mc = get_unified_live_dashboard_state()
    assert mc["kpis"]["unified_tools_total"] == 419
    assert "software_factory" in mc

    assert _SOFTWARE_PRODUCTION_FACTORY_RE.search(
        "build its agents a software production factory to publish industry standards software solution in outsourced market places"
    )
