#!/usr/bin/env python3
"""End-to-End Verification Suite for Aureon-OS `BUILDS.md`, 8-Stage Mapped Creative Pipeline,
Step-by-Step Buyer Install & Use-Case Tutorials, Anti-AI-Slop Scrubber & Zero-Backlash Legal Guard.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def test_builds_md_and_skill_md_hardcoded_and_orchestrator_discovered() -> None:
    from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.sovereign_creative_tutorial_antislop_and_legal_guard import (
        verify_builds_md_and_skill_md_hardcoded,
    )

    chk = verify_builds_md_and_skill_md_hardcoded()
    assert chk["ok"] is True
    assert chk["builds_md_bytes"] > 7500
    assert chk["mandatory_sections_verified"] is True
    assert chk["skill_md_discovered_by_toolbox"] is True
    assert chk["total_skill_mds_discovered"] >= 9

    orch = AutonomousToolUseOrchestrator(toolbox=UnifiedToolbox())
    matched = orch.match_skill_mds(
        "aureon commercial build tutorial standard step-by-step install guide anti-slop legal safety",
        limit=4,
    )
    assert any(m["name"] == "aureon-commercial-build-and-tutorial-standard" for m in matched)


def test_anti_ai_slop_scrubber_and_uk_commercial_zero_backlash_legal_verifier() -> None:
    from aureon.intelligence.sovereign_creative_tutorial_antislop_and_legal_guard import (
        audit_and_sanitize_anti_slop_and_commercial_legal_safety,
    )

    toxic_slop_copy = (
        "In today's fast-paced digital landscape, let's delve into our revolutionary game-changing "
        "paradigm shift! This 100% unhackable zero-risk guaranteed profit tool destroys inferior "
        "competitors. Act now, spots running out!"
    )

    # 1. With auto_remediate=False, un-remediated slop & illegal ASA/DMCC claims MUST be blocked!
    raw_audit = audit_and_sanitize_anti_slop_and_commercial_legal_safety(
        toxic_slop_copy,
        asset_kind="commercial_walkthrough",
        auto_remediate=False,
        require_statutory_attribution=True,
    )
    assert raw_audit["ok"] is False
    assert raw_audit["sellable_certified"] is False
    assert raw_audit["backlash_risk"] == "BLOCKED_REQUIRES_REMEDIATION"
    assert raw_audit["slop_phrases_caught_and_removed"] >= 3
    assert len(raw_audit["legal_or_backlash_triggers_caught"]) >= 2

    # 2. With auto_remediate=True, every cliché & unsubstantiated claim is remediated to ZERO_CLEAR!
    clean_audit = audit_and_sanitize_anti_slop_and_commercial_legal_safety(
        toxic_slop_copy,
        asset_kind="commercial_walkthrough",
        auto_remediate=True,
        require_statutory_attribution=True,
    )
    assert clean_audit["ok"] is True
    assert clean_audit["sellable_certified"] is True
    assert clean_audit["backlash_risk"] == "ZERO_CLEAR"
    assert clean_audit["remaining_slop_count"] == 0
    assert clean_audit["remaining_legal_blocks"] == 0
    assert clean_audit["anti_slop_score"] >= 92.0
    assert clean_audit["legal_saleability_score"] == 100.0
    assert "NI696693" in clean_audit["polished_text"]
    assert "unhackable" not in clean_audit["polished_text"].lower()
    assert "delve" not in clean_audit["polished_text"].lower()


def test_8stage_mapped_creative_pipeline_and_autonomous_content_pack(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_autonomous_content_pipeline import (
        produce_youtube_and_linkedin_content_pack,
    )
    from aureon.intelligence.sovereign_creative_tutorial_antislop_and_legal_guard import (
        SovereignCreativeAndTutorialPipelineDB,
        execute_8stage_mapped_creative_pipeline,
    )

    db = SovereignCreativeAndTutorialPipelineDB(db_path=tmp_path / "guard_ledger.db")
    rcpt = execute_8stage_mapped_creative_pipeline(
        asset_id="unit_test_promo_01",
        asset_kind="video_and_tutorial_campaign",
        title="Aureon Sentinel Step-by-Step Self-Hosted UK GDPR Walkthrough",
        copy_or_script_text=(
            "Install Aureon Sentinel on Windows, macOS, or Linux in six guided steps, configure local "
            "SQLite WAL storage, enforce dual-control approvals, and export offline Ed25519-verified registers."
        ),
        market_icp_hook="UK Data Protection Officers & Compliance Directors replacing £24k/yr cloud GRC tools",
        has_step_by_step_tutorial=True,
        db=db,
    )
    assert rcpt["ok"] is True
    assert rcpt["stages_completed"] == 8
    assert rcpt["stages_total"] == 8
    assert len(rcpt["stage_steps"]) == 8
    assert all(s["completed"] == 1 for s in rcpt["stage_steps"])

    snap = db.snapshot()
    assert snap["all_8_stages_completed_runs"] == 1
    assert snap["completed_stage_steps_logged"] == 8

    # Also verify autonomous YouTube + LinkedIn pack runs through all 8 mapped systems!
    pack = produce_youtube_and_linkedin_content_pack(
        topic_index=0,
        image_engine="procedural_editorial",
        allow_voice=False,
        duration_sec=4.0,
        upload_to_gdrive=False,
        out_dir=tmp_path / "yt_pack",
    )
    assert pack["ok"] is True
    assert pack["creative_8stage_guard"]["ok"] is True
    assert pack["creative_8stage_guard"]["stages_completed"] == 8
    assert pack["creative_8stage_guard"]["backlash_risk"] == "ZERO_CLEAR"
    assert pack["creative_8stage_guard"]["sellable_certified"] is True


def test_step_by_step_buyer_tutorial_suite_in_app_tab7_4page_pdf_and_swarm_injection(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_commercial_cots_lifecycle_and_gtm_pipeline import (
        build_polished_technical_walkthrough_pack,
        generate_product_cots_legal_suite,
        upgrade_manufactured_product_with_in_app_legal_and_repackage,
    )
    from aureon.intelligence.sovereign_commercial_installer_and_desktop_runtime import (
        SovereignCommercialInstallerDB,
        upgrade_product_to_hnc_sandboxed_commercial_application,
    )
    from aureon.intelligence.sovereign_creative_tutorial_antislop_and_legal_guard import (
        SovereignCreativeAndTutorialPipelineDB,
        generate_live_step_by_step_buyer_tutorial_suite_and_1080p_video,
    )
    from aureon.intelligence.sovereign_enterprise_software_production_factory import (
        FLAGSHIP_ENTERPRISE_SOFTWARE_CATALOG,
        manufacture_and_verify_enterprise_software_product,
    )
    from aureon.intelligence.sovereign_office_suite import validate_pdf_file
    from aureon.intelligence.swarm_system_builder import finalize_workspace_swarm_and_scale

    # 1. Verify SwarmSystemBuilder auto-injects INSTALL_AND_USER_TUTORIAL_GUIDE.md into built workspaces
    demo_app = tmp_path / "demo_swarm_app"
    (demo_app / "frontend").mkdir(parents=True)
    (demo_app / "backend").mkdir(parents=True)
    (demo_app / "frontend" / "index.html").write_text("<!doctype html><html><body><h1>Demo</h1></body></html>", encoding="utf-8")
    (demo_app / "backend" / "server.py").write_text("def run() -> bool:\n    return True\n", encoding="utf-8")
    _, swarm_rep, _ = finalize_workspace_swarm_and_scale(
        demo_app,
        system_kind="saas",
        title="Demo Enterprise Workspace",
        prompt="Build an offline project tracker",
        enable_polyglot_and_assets=False,
    )
    assert (demo_app / "INSTALL_AND_USER_TUTORIAL_GUIDE.md").is_file()
    assert any(d["drone_id"] == "drone_builds_md_tutorial_and_antislop_gate" and d["status"] == "PASS" for d in swarm_rep["drones"])

    # 2. Manufacture a full software suite in isolated tmp_path, upgrade with Legal Tab 4 + HNC Tabs 5-6,
    #    and run full live step-by-step buyer tutorial + 4-page signed PDF + Tab 7 + 8-scene 1080p video!
    spec = dict(FLAGSHIP_ENTERPRISE_SOFTWARE_CATALOG[0])
    built = manufacture_and_verify_enterprise_software_product(
        spec,
        out_root=tmp_path / "fac",
        db_path=tmp_path / "fac.db",
        allow_live_sumup=False,
    )
    assert built["ok"] is True
    prod = built["product"]
    ws_dir = Path(prod["workspace_dir"])
    assert (ws_dir / "INSTALL_AND_USER_TUTORIAL_GUIDE.md").is_file()

    leg = generate_product_cots_legal_suite(prod, out_dir=tmp_path / "leg")
    tech = build_polished_technical_walkthrough_pack(prod, leg, out_dir=tmp_path / "tech")
    assert upgrade_manufactured_product_with_in_app_legal_and_repackage(prod, leg, tech)["ok"] is True

    inst_db = SovereignCommercialInstallerDB(db_path=tmp_path / "inst.db")
    upg = upgrade_product_to_hnc_sandboxed_commercial_application(
        prod,
        db=inst_db,
        verify_live_sandbox_install_dir=tmp_path / "sbx",
    )
    assert upg["ok"] is True

    tut_db = SovereignCreativeAndTutorialPipelineDB(db_path=tmp_path / "tut.db")
    tres = generate_live_step_by_step_buyer_tutorial_suite_and_1080p_video(
        prod,
        capture_browser=False,
        allow_live_voice=False,
        repackage_zips=True,
        db=tut_db,
    )
    assert tres["ok"] is True
    assert tres["install_steps_count"] == 6
    assert tres["controls_explained_count"] == 9
    assert tres["use_cases_count"] == 4
    assert tres["live_ui_screenshots_count"] == 6

    md_p = Path(tres["manual_md_path"])
    pdf_p = Path(tres["manual_pdf_path"])
    cert_p = Path(tres["manual_pdf_cert_path"])
    mp4_p = Path(tres["tutorial_video_1080p_path"])
    assert md_p.is_file() and "What Everything Does" in md_p.read_text(encoding="utf-8")
    assert mp4_p.is_file() and mp4_p.stat().st_size > 25_000

    pv = validate_pdf_file(pdf_p)
    assert pv["ok"] is True and pv["pages"] == 4
    cert = json.loads(cert_p.read_text(encoding="utf-8"))
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(cert["issuer_public_key_hex"])).verify(
        bytes.fromhex(cert["ed25519_signature_hex"]),
        pdf_p.read_bytes(),
    )

    # Boot upgraded server on ephemeral port and verify GET /api/v1/tutorials + Tab 7 HTML!
    import importlib.util
    import threading

    idx_html = (ws_dir / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "7. Tutorials &amp; Feature Guide" in idx_html
    assert 'aria-labelledby="tab-tutorials"' in idx_html
    assert 'class="accordion"' in idx_html

    for _m in ("licensing", "licensing.trial_and_enterprise_license", "hnc_runtime", "hnc_runtime.hnc_vm_runtime", "backend", "backend.sandbox_governance", "backend.core_engine", "backend.server"):
        __import__("sys").modules.pop(_m, None)
    srv_spec = importlib.util.spec_from_file_location("backend.server", str(ws_dir / "backend" / "server.py"))
    assert srv_spec and srv_spec.loader
    sys_path_orig = list(__import__("sys").path)
    __import__("sys").path.insert(0, str(ws_dir))
    try:
        mod = importlib.util.module_from_spec(srv_spec)
        srv_spec.loader.exec_module(mod)
        httpd = mod.EnterpriseProductHTTPServer(("127.0.0.1", 0), db_path=tmp_path / "live_tut_check.db")
        port = httpd.server_address[1]
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/tutorials", timeout=10) as r:
                t_api = json.loads(r.read().decode("utf-8"))
            assert t_api["ok"] is True
            assert len(t_api["install_steps"]) == 6
            assert len(t_api["controls_dictionary"]) == 9
            assert len(t_api["use_cases"]) == 4
        finally:
            httpd.shutdown()
            httpd.server_close()
    finally:
        __import__("sys").path[:] = sys_path_orig


def test_419_unified_tools_zero_orphans_and_dispatcher_routing() -> None:
    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.autonomous_cli_dispatcher import (
        _CREATIVE_TUTORIAL_ANTISLOP_LEGAL_RE,
    )
    from aureon.intelligence.sovereign_agent_ecosystem import (
        audit_full_arsenal_coverage,
    )

    tb = UnifiedToolbox()
    sm = tb.summary()
    assert sm["total_tools_and_skills"] == 425
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0

    # Verify active post-output BUILDS.md Anti-Slop & Legal Guard stamp on creative/marketing tool execution
    sizzle_res = tb.execute(
        "audit_human_sizzle_vs_sausage",
        {"spoken_text": "Install Aureon Sentinel on your workstation in six steps and keep every record local."},
    )
    assert sizzle_res["ok"] is True
    assert sizzle_res["builds_md_antislop_and_legal_guard"]["builds_md_enforced"] is True
    assert sizzle_res["builds_md_antislop_and_legal_guard"]["backlash_risk"] == "ZERO_CLEAR"

    assert _CREATIVE_TUTORIAL_ANTISLOP_LEGAL_RE.search(
        "walk throughs install guides and any material has step by term full instructions full user use cases"
    )
    assert _CREATIVE_TUTORIAL_ANTISLOP_LEGAL_RE.search(
        "ensure that we are not producing ai slop and it can be sold and will not cause any backlash or legal issues"
    )
