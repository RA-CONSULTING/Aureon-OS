"""End-to-end verification of Aureon's Omni-Layer UK GDPR Compliance, Design Specs & Active 7-Layer Universal QC."""

from __future__ import annotations

import json
from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import try_autonomous_cli_dispatch
from aureon.intelligence.executive_autopilot_briefing_studio import compose_formal_corporate_email
from aureon.intelligence.interactive_build_interviewer import BuildInterviewSession
from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
from aureon.intelligence.sovereign_autonomous_content_pipeline import (
    produce_youtube_and_linkedin_content_pack,
)
from aureon.intelligence.sovereign_omnilayer_compliance_and_qc_engine import (
    SovereignOmnilayerComplianceAndQCDB,
    audit_design_specification_compliance,
    compile_compliant_design_specification,
    exercise_and_verify_active_qc_across_all_7_layers,
    inject_workspace_compliance_and_qc_pack,
    run_omnilayer_compliance_and_active_qc_audit,
    scan_and_sanitize_outbound_data_payload,
)
from aureon.intelligence.universal_quality_control_system import inspect_any_asset_qc


def test_outbound_payload_uk_gdpr_art32_secret_and_pii_redaction() -> None:
    fake_sumup = "sup_" + "sk_" + "A1B2C3D4E5F6G7H8J9K0L1M2"
    fake_ni = "QQ 12 34 56 C"
    # Luhn-valid synthetic test Visa number (4111 1111 1111 1111)
    fake_pan = "4111" + " 1111" + " 1111" + " 1111"
    dirty = {
        "public_summary": "Normal compliant B2B summary for NI696693.",
        "accidental_token": f"Bearer {fake_sumup}",
        "accidental_ni": f"Employee NI: {fake_ni}",
        "accidental_card": f"Card {fake_pan}",
    }
    clean, findings, sec_ok, pii_ok = scan_and_sanitize_outbound_data_payload(dirty)
    assert sec_ok is False
    assert pii_ok is False
    assert len(findings) >= 3
    assert fake_sumup not in json.dumps(clean)
    assert "[REDACTED_UK_GDPR_ART32_SECRET]" in clean["accidental_token"]
    assert "[REDACTED_UK_GDPR_NI_NUMBER]" in clean["accidental_ni"]
    assert "****-****-****-1111" in clean["accidental_card"]


def test_active_universal_qc_enforced_across_all_7_layers_and_zero_orphans(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["total_tools_in_arsenal"] >= 378
    assert cov["unassigned_tools_count"] == 0
    assert cov["layers_covered"] == 7

    db_p = tmp_path / "omnilayer_test.db"
    probe = exercise_and_verify_active_qc_across_all_7_layers(toolbox=tb, db_path=db_p)
    assert probe["ok"] is True
    assert probe["layers_passed"] == 7
    assert probe["mean_compliance_score"] == 100.0
    assert probe["mean_qc_score"] >= 95.0

    snap = SovereignOmnilayerComplianceAndQCDB(db_path=db_p).summary()
    assert snap["layers_actively_verified"] == 7
    assert snap["total_tool_executions_qc_audited"] >= 7


def test_design_spec_compiler_and_fail_closed_universal_qc(tmp_path: Path) -> None:
    db_p = tmp_path / "spec_test.db"
    manifest = compile_compliant_design_specification(
        title="Aureon Regulated UK Enterprise Procurement Portal",
        domain="saas_app",
        prompt="Enterprise B2B procurement portal with SQLite WAL, Rust scoring & UK GDPR Art. 25 Privacy-by-Design.",
        out_dir=tmp_path / "specs",
        db_path=db_p,
    )
    assert manifest["ok"] is True
    assert manifest["compliance_audit"]["compliance_score"] == 100.0
    assert manifest["qc_inspection"]["ok"] is True
    assert manifest["qc_inspection"]["score"] >= 95.0

    # Non-compliant design spec missing NI696693, UK GDPR, DPA 2018 & 7-Layer QC must fail Universal QC!
    bad_spec = tmp_path / "DESIGN_SPEC_INCOMPLETE.md"
    bad_spec.write_text(
        "---\ntitle: \"Incomplete Spec\"\n---\n\n# App Spec\n\nBuild a basic web form collecting user emails without disclosures or quality gates.\n",
        encoding="utf-8",
    )
    bad_qc = inspect_any_asset_qc(bad_spec, run_chrome=False)
    assert bad_qc["ok"] is False
    assert any("missing_design_spec" in d for d in bad_qc["defects"])
    bad_aud = audit_design_specification_compliance(bad_spec)
    assert bad_aud["ok"] is False
    assert bad_aud["compliance_score"] < 60.0


def test_interactive_schematic_and_workspace_injector_compliance(tmp_path: Path) -> None:
    sess = BuildInterviewSession(
        peer_id="test_omni_spec",
        initial_prompt="make me a SaaS app for my engineering workshop",
        domain="saas_app",
        subject="Belfast Precision Workshop",
    )
    sch = sess.to_schematic_dict()
    contract = sch["uk_regulatory_and_qc_contract"]
    assert contract["company_number"] == "NI696693"
    assert len(contract["universal_qc_7layer_gates"]) == 7
    assert "aureon_zorza" in contract["official_brand_logos"]

    ws = tmp_path / "sample_built_app"
    (ws / "frontend").mkdir(parents=True)
    (ws / "frontend" / "index.html").write_text(
        '<!doctype html><html lang="en-GB"><head><meta name="viewport" content="width=device-width"><title>Workshop Suite</title></head><body><h1>Workshop Suite</h1></body></html>',
        encoding="utf-8",
    )
    pack = inject_workspace_compliance_and_qc_pack(
        ws,
        title="Belfast Precision Workshop Suite",
        system_kind="saas",
        prompt="Engineering workshop SaaS",
        schematic=sch,
        db_path=tmp_path / "ws_qc.db",
    )
    assert pack["ok"] is True
    assert pack["html_footer_stamped"] is True
    assert (ws / "DESIGN_SPEC_UK_COMPLIANCE_AND_QC.md").is_file()
    assert (ws / "assets" / "brand" / "company_logo_official.png").is_file()
    stamped_html = (ws / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "NI696693" in stamped_html
    assert "BT12 4HX" in stamped_html
    assert "privacy.html" in stamped_html


def test_autopilot_email_content_pack_and_full_omnilayer_audit(tmp_path: Path) -> None:
    em = compose_formal_corporate_email(
        subject="Omni-Layer Compliance Test Update",
        executive_summary="All seven layers and design specifications are enforcing UK GDPR and Universal Quality Control.",
        top_decisions=[{"title": "7-Layer QC Active", "outcome": "Verified 7/7 layers.", "status": "EXECUTED_ON_AUTOPILOT"}],
        kpi={"sumup_net_gbp": 6081.76, "sumup_payouts": 633, "q2c_gross_gbp": 395000, "q2c_weighted_gbp": 105250, "portals_live": 8, "spam_filtered": 9},
        run_id="test_omni_email",
        out_dir=tmp_path / "email_out",
    )
    assert "NI696693" in em["html_body"]
    assert "BT12 4HX" in em["html_body"]
    assert "Data Protection Act 2018" in em["html_body"]
    assert "privacy.html" in em["html_body"]

    cp = produce_youtube_and_linkedin_content_pack(
        topic_index=0,
        channel="src_engineering",
        image_engine="procedural",
        allow_voice=False,
        video_width=1280,
        video_height=720,
        duration_sec=2.0,
        upload_to_gdrive=False,
        out_dir=tmp_path / "content_out",
    )
    assert cp["ok"] is True
    li_data = json.loads(Path(cp["linkedin_post_json"]).read_text(encoding="utf-8"))
    yt_data = json.loads(Path(cp["youtube_metadata_json"]).read_text(encoding="utf-8"))
    assert li_data["company_number"] == "NI696693"
    assert li_data["brand_key"] == "src_engineering"
    assert "privacy.html" in yt_data["snippet"]["description"]

    rep = run_omnilayer_compliance_and_active_qc_audit(
        capture_chrome=False,
        upload_to_gdrive=False,
        sync_to_obsidian=False,
        out_dir=tmp_path / "omni_audit",
        db_path=tmp_path / "omni_audit" / "ledger.db",
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "OMNILAYER_7_OF_7_COMPLIANCE_AND_ACTIVE_QC_CERTIFIED"
    assert rep["active_7layer_qc_verification"]["layers_passed"] == 7
    assert rep["outbound_7channel_audit"]["channels_passed"] == 7
    assert Path(rep["showcase_png"]).is_file()

    cli_hit = try_autonomous_cli_dispatch(
        "Ensure this level of compliance is at every level of the system and data being put out and in design specs and that the quality control system is active on every layer",
        None,
        allow_network=False,
    )
    assert cli_hit is not None and cli_hit["ok"] is True
    assert cli_hit["mode"] == "sovereign_omnilayer_compliance_and_active_qc"
