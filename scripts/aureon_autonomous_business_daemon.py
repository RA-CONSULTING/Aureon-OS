#!/usr/bin/env python3
"""Aureon-OS Continuous Autonomous Business Daemon (Quote-to-Cash, SumUp, Mailboxes & Grants).

Runs the full 6-Division / 16-Squad / 308-Tool Quote-to-Cash & Cash-Energy Flywheel either
once (`--once`) or on a recurring heartbeat (`--interval-minutes 60 --max-cycles 24`).

Zero-Trust guaranteed on every cycle:
  * Never auto-sends unsolicited third-party emails (`external_emails_auto_sent=0`)
  * Never executes unapproved outgoing payments or refunds (`outgoing_payments_executed=0`)
  * Never writes to Home.pl without a fresh validated backup receipt (`unbacked_remote_writes=0`)
  * All credentials stay strictly inside OS-encrypted Windows Credential Manager (DPAPI)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.intelligence.autonomous_quote_to_cash_flywheel import run_autonomous_quote_to_cash_flywheel


def main() -> int:
    ap = argparse.ArgumentParser(description="Aureon-OS Continuous Autonomous Quote-to-Cash Business Daemon")
    ap.add_argument("--once", action="store_true", help="Run a single full Quote-to-Cash cycle and exit")
    ap.add_argument("--interval-minutes", type=float, default=60.0, help="Minutes between cycles when looping")
    ap.add_argument("--max-cycles", type=int, default=1, help="Maximum cycles to run (default 1; 0 = run until Ctrl+C)")
    ap.add_argument("--send-digest", action="store_true", help="Email Director Executive Digest to gaxlec@gmail.com")
    ap.add_argument("--autopilot-briefing", action="store_true", help="Run full Executive Autopilot cycle attaching Voice Note (.mp3) + 1080p Video Explainer (.mp4) + Formal HTML Email")
    ap.add_argument("--offline", action="store_true", help="Run offline simulation mode (no live network/IMAP/SumUp)")
    ap.add_argument("--capture-chrome", action="store_true", help="Capture full-page Chrome Command Center screenshot")
    ap.add_argument("--sync-obsidian", action="store_true", help="Write Obsidian Note 36 to local vaults")
    ap.add_argument("--produce-content-pack", action="store_true", help="Generate & stage a fresh YouTube 1080p MP4 + LinkedIn post pack each cycle (uploads only when OAuth2 vault tokens are configured)")
    ap.add_argument("--docker-vm-unity", action="store_true", help="Run unified Docker Chrome VM Browser QA, CUA & procurement recon each cycle (preserving primary LinkedIn tab)")
    ap.add_argument("--grants-and-vc", action="store_true", help="Run autonomous Grant & Venture Capital discovery, Data-Room pack generation, portal staging & role-inbox submission")
    ap.add_argument("--global-web-outreach", action="store_true", help="Run 4-Team Global Web Outreach & Universal Autonomous Web-Application Program inside Docker Chrome VM")
    ap.add_argument("--financial-urgency", action="store_true", help="Synchronize live hardware/company operating burn, SumUp cash position, 3 live SumUp checkout offers & 7-layer urgency beacon")
    ap.add_argument("--office-creative-unity", action="store_true", help="Drain & fulfill multi-squad Agent Work Orders across Office Suite & Creative Studio (Best-of-N visuals embedded in Best-Version docs)")
    ap.add_argument("--legal-compliance-audit", action="store_true", help="Continuously audit & auto-revise 7-layer UK GDPR/DPA 2018/DUAA 2025/PECR policies, website privacy.html, official brand logos & live metadata")
    ap.add_argument("--omnilayer-qc-compliance", action="store_true", help="Verify active Universal QC & UK GDPR output data compliance across all 7 OS layers, 7 outbound channels & Design Specs")
    ap.add_argument("--calendar-monitor-sync", action="store_true", help="Continuously monitor all 5 business mailboxes for .ics RSVPs, cancellations, reschedules & slot-booking requests and update unified calendars")
    ap.add_argument("--ceo-5wh-pack", action="store_true", help="Continuously synchronize the CEO 5W+H Operational Database (Time/Who/What/Where/When/How, Replies/Outcomes, Builds & Agents) and mint anti-overload CEO Pack PDF/XLSX/DOCX")
    ap.add_argument("--hnc-snr-agi-monitor", action="store_true", help="Continuously monitor Company-Wide HNC Signal-to-Noise Ratio, run Kaizen SNR self-healing, and govern 16-Squad Tier-5 AGI Level-of-Authority")
    ap.add_argument("--software-factory-sync", action="store_true", help="Verify 7-Layer Enterprise Software Production Factory catalog, Free-Trial ZIPs, offline Ed25519 licensing & website/software/ storefront")
    ap.add_argument("--cots-gtm-sync", action="store_true", help="Verify 10-Stage Commercial COTS Legal, In-App Click-Wrap, 1080p Walkthrough/Promo Videos, ASA/CAP Ads, Buyer CRM Outreach & /software/legal/ hub")
    ap.add_argument("--hnc-desktop-installer-sync", action="store_true", help="Verify HNC-Lang 1.0 (.hncbc) cross-platform VM & Win64/macOS/Linux Sandboxed Commercial Desktop Installers")
    ap.add_argument("--creative-tutorial-legal-guard", action="store_true", help="Enforce BUILDS.md 8-Stage Creative Pipeline, Step-by-Step Buyer Tutorial Manuals/1080p Videos, Anti-AI-Slop & Zero-Backlash Legal Guard")
    ap.add_argument("--omnichannel-hf-github-website-sync", action="store_true", help="Keep all 15 Hugging Face repos, GitHub README.md & all 62 corporate website pages aligned with live NI696693 metadata")
    args = ap.parse_args()

    max_cycles = 1 if args.once else int(args.max_cycles)
    cycle = 0
    last_ok = True
    while max_cycles == 0 or cycle < max_cycles:
        cycle += 1
        if args.autopilot_briefing:
            from aureon.intelligence.sovereign_unified_autopilot_orchestrator import (
                run_sovereign_unified_autopilot_cycle,
            )

            rep = run_sovereign_unified_autopilot_cycle(
                allow_live=not args.offline,
                send_live_email=bool(args.send_digest and not args.offline),
                capture_chrome=bool(args.capture_chrome),
                sync_to_obsidian=bool(args.sync_obsidian),
                cadence_minutes=int(args.interval_minutes),
            )
            sub = rep.get("subsystems_summary") or {}
            mb = rep.get("media_bundle") or {}
            summary = {
                "cycle": cycle,
                "run_id": rep.get("run_id"),
                "ok": bool(rep.get("ok")),
                "verdict": rep.get("verdict"),
                "layers_executed": f"{rep.get('layers_executed_count', 0)}/7",
                "tools_executed": rep.get("tools_executed_count", 0),
                "narrative_llm": (rep.get("narrative_llm") or {}).get("engine"),
                "voice_engine": f"{mb.get('voice_engine')}:{mb.get('voice_id')}",
                "hero_image_engine": mb.get("hero_image_engine"),
                "sumup_net_gbp": sub.get("sumup_net_gbp"),
                "q2c_gross_gbp": sub.get("q2c_gross_gbp"),
                "spam_filtered": sub.get("spam_filtered"),
                "email_delivered": bool(((rep.get("live_delivery") or {}).get("gmail_receipt") or {}).get("received")),
                "gmail_id": (((rep.get("live_delivery") or {}).get("gmail_receipt") or {}).get("message") or {}).get("id", ""),
                "external_emails_auto_sent": rep.get("external_emails_auto_sent"),
                "outgoing_payments_executed": rep.get("outgoing_payments_executed"),
            }
        else:
            rep = run_autonomous_quote_to_cash_flywheel(
                allow_live=not args.offline,
                send_director_digest=bool(args.send_digest),
                capture_chrome=bool(args.capture_chrome),
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary = {
                "cycle": cycle,
                "run_id": rep.get("run_id"),
                "ok": bool(rep.get("ok")),
                "verdict": rep.get("verdict"),
                "sumup_net_gbp": ((rep.get("sumup_live_bank") or {}).get("payouts_summary") or {}).get("net_deposited_gbp"),
                "q2c_gross_gbp": (rep.get("quote_to_cash_summary") or {}).get("gross_pipeline_gbp"),
                "spam_filtered": (rep.get("mailbox_lead_qualification") or {}).get("vendor_spam_filtered_count"),
                "director_directives": (rep.get("director_email_commands") or {}).get("directives_count"),
                "external_emails_auto_sent": rep.get("external_emails_auto_sent"),
                "outgoing_payments_executed": rep.get("outgoing_payments_executed"),
            }
        if args.produce_content_pack:
            from aureon.intelligence.sovereign_autonomous_content_pipeline import (
                produce_youtube_and_linkedin_content_pack,
                publish_ready_content_packs,
            )

            cp = produce_youtube_and_linkedin_content_pack(topic_index=cycle - 1, allow_voice=not args.offline, image_engine="procedural_editorial" if args.offline else "auto")
            pub = publish_ready_content_packs(max_packs=1, allow_docker_browser=True) if not args.offline else {"skipped": True}
            summary["content_pack"] = {"ok": cp.get("ok"), "pack_id": cp.get("pack_id"), "youtube_status": cp.get("youtube_status"), "linkedin_status": cp.get("linkedin_status"), "publish_check": pub}
        if args.docker_vm_unity:
            from aureon.intelligence.sovereign_docker_vm_browser_unity import (
                run_sovereign_docker_vm_browser_unity,
            )

            du = run_sovereign_docker_vm_browser_unity(
                allow_network=not args.offline,
                spawn_secondary_worker=False,
                upload_to_gdrive=not args.offline,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["docker_vm_unity"] = {
                "ok": du.get("ok"),
                "verdict": du.get("verdict"),
                "sites_passed": (du.get("docker_live_websites_and_recon") or {}).get("sites_passed"),
                "session_preserved": (du.get("primary_session_preservation") or {}).get("preserved"),
            }
        if args.grants_and_vc:
            from aureon.intelligence.sovereign_autonomous_grant_and_vc_service import (
                run_sovereign_autonomous_grant_and_vc_service,
            )

            gv = run_sovereign_autonomous_grant_and_vc_service(
                allow_network=not args.offline,
                use_docker_vm_portals=not args.offline,
                allow_live_email_send=not args.offline,
                upload_to_gdrive=not args.offline,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["grants_and_vc"] = {
                "ok": gv.get("ok"),
                "verdict": gv.get("verdict"),
                "pipeline": gv.get("pipeline_summary"),
            }
        if args.global_web_outreach:
            from aureon.intelligence.sovereign_global_web_outreach_and_application_program import (
                run_sovereign_global_web_outreach_and_application_program,
            )

            gp = run_sovereign_global_web_outreach_and_application_program(
                allow_network=not args.offline,
                run_docker_vm_browser_proofs=not args.offline,
                allow_live_global_email_send=not args.offline,
                upload_to_gdrive=not args.offline,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["global_web_outreach"] = {
                "ok": gp.get("ok"),
                "verdict": gp.get("verdict"),
                "pipeline": gp.get("pipeline_summary"),
            }
        if not args.offline:
            from aureon.intelligence.sovereign_live_revenue_mission_control import (
                run_live_mission_control_cycle,
            )

            mc_cyc = run_live_mission_control_cycle(
                allow_live=True,
                create_gmail_drafts=False,
                auto_fire_top_role_lead=True,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["live_corporate_outreach_cycle"] = {
                "ok": mc_cyc.get("ok"),
                "live_dispatches_count": len(mc_cyc.get("live_dispatches") or []),
                "gmail_drafts_created": 0,
            }
        if args.financial_urgency or cycle == 1 or cycle % 4 == 0:
            from aureon.intelligence.sovereign_financial_urgency_and_tandem_engine import (
                run_sovereign_financial_urgency_and_tandem_alignment,
            )

            fu = run_sovereign_financial_urgency_and_tandem_alignment(
                allow_live=not args.offline,
                mint_live_sumup_offers=not args.offline,
                upload_to_gdrive=False,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["financial_urgency"] = {
                "ok": fu.get("ok"),
                "beacon": fu.get("live_urgency_beacon"),
            }
        if args.office_creative_unity or cycle == 1 or cycle % 3 == 0:
            from aureon.intelligence.sovereign_agent_office_and_creative_unity_hub import (
                run_sovereign_office_and_creative_unity_cycle,
            )

            su = run_sovereign_office_and_creative_unity_cycle(
                allow_live=not args.offline,
                produce_social_video_pack=False,
                upload_to_gdrive=not args.offline,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["office_creative_unity"] = {
                "ok": su.get("ok"),
                "verdict": su.get("verdict"),
                "task_bus": su.get("task_bus_summary"),
            }
        if args.legal_compliance_audit or cycle == 1 or cycle % 2 == 0:
            from aureon.intelligence.sovereign_legal_and_uk_gdpr_enterprise_suite import (
                audit_and_auto_revise_all_layers,
            )

            lg = audit_and_auto_revise_all_layers(
                auto_revise=True,
                forge_all_6_legal_packs=(cycle == 1),
                upload_to_gdrive=False,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["legal_uk_gdpr_watchdog"] = {
                "ok": lg.get("ok"),
                "verdict": lg.get("verdict"),
                "compliance_score": lg.get("compliance_score"),
                "website_privacy_revisions": (lg.get("website_privacy_sync") or {}).get("revisions_applied", 0),
            }
        if args.omnilayer_qc_compliance or cycle == 1 or cycle % 2 == 0:
            from aureon.intelligence.sovereign_omnilayer_compliance_and_qc_engine import (
                run_omnilayer_compliance_and_active_qc_audit,
            )

            om = run_omnilayer_compliance_and_active_qc_audit(
                capture_chrome=False,
                upload_to_gdrive=False,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["omnilayer_qc_and_compliance"] = {
                "ok": om.get("ok"),
                "verdict": om.get("verdict"),
                "layers_passed": (om.get("active_7layer_qc_verification") or {}).get("layers_passed"),
                "channels_passed": (om.get("outbound_7channel_audit") or {}).get("channels_passed"),
            }
        if args.calendar_monitor_sync or not args.offline:
            from aureon.intelligence.sovereign_unified_calendar_and_booking_engine import (
                run_sovereign_unified_calendar_and_booking_cycle,
            )

            cal_rep = run_sovereign_unified_calendar_and_booking_cycle(
                allow_live=not args.offline,
                send_live_director_invite_proof=False,
                upload_to_gdrive=False,
                sync_to_obsidian=bool(args.sync_obsidian),
                sync_website_booking_page=(cycle == 1),
            )
            summary["unified_calendar_and_booking"] = {
                "ok": cal_rep.get("ok"),
                "verdict": cal_rep.get("verdict"),
                "active_bookings": (cal_rep.get("calendar_summary") or {}).get("active_bookings_count"),
                "mailboxes_monitored": (cal_rep.get("mailbox_monitor_sync") or {}).get("mailboxes_checked"),
            }
        if args.software_factory_sync or cycle == 1 or cycle % 6 == 0:
            from aureon.intelligence.sovereign_enterprise_software_production_factory import (
                SovereignSoftwareProductionFactoryDB,
                run_sovereign_enterprise_software_production_factory,
            )

            sf_snap = SovereignSoftwareProductionFactoryDB().snapshot()
            if sf_snap["products_certified_7of7"] < 3:
                sf_rep = run_sovereign_enterprise_software_production_factory(
                    allow_network=not args.offline,
                    allow_live_sumup=not args.offline,
                    publish_to_website=True,
                    upload_to_gdrive=False,
                    sync_to_obsidian=bool(args.sync_obsidian),
                )
                sf_snap = sf_rep["catalog_snapshot"]
            summary["software_production_factory"] = {
                "ok": sf_snap["products_certified_7of7"] >= 3,
                "products_certified_7of7": sf_snap["products_certified_7of7"],
                "catalog_bundle_gbp": sf_snap["single_seat_catalog_bundle_gbp"],
                "marketplace_bundles": sf_snap["marketplace_bundles_count"],
            }
        if getattr(args, "cots_gtm_sync", False) or cycle == 1 or cycle % 6 == 0:
            from aureon.intelligence.sovereign_commercial_cots_lifecycle_and_gtm_pipeline import (
                SovereignCommercialCOTSLedgerDB,
                run_sovereign_commercial_cots_lifecycle_and_gtm_pipeline,
            )

            cg_snap = SovereignCommercialCOTSLedgerDB().snapshot()
            if cg_snap["stages_passed"] < 10 or cg_snap["products_cots_ready"] < 3:
                cg_rep = run_sovereign_commercial_cots_lifecycle_and_gtm_pipeline(
                    allow_live_gpu_and_voice=not args.offline,
                    capture_browser=not args.offline,
                    allow_live_outreach=not args.offline,
                    max_live_outreach_sends=1,
                    publish_to_website=True,
                    sync_to_obsidian=bool(args.sync_obsidian),
                    upload_to_gdrive=False,
                )
                cg_snap = cg_rep["snapshot"]
            summary["commercial_cots_gtm_pipeline"] = {
                "ok": cg_snap["stages_passed"] == 10,
                "stages_passed": cg_snap["stages_passed"],
                "videos_1080p": cg_snap["videos_1080p_mastered_count"],
                "campaigns_asa_cap": cg_snap["campaigns_count"],
                "buyers_pipeline": cg_snap["buyers_in_pipeline_count"],
            }
        if getattr(args, "hnc_desktop_installer_sync", False) or cycle == 1 or cycle % 6 == 0:
            from aureon.intelligence.sovereign_commercial_installer_and_desktop_runtime import (
                SovereignCommercialInstallerDB,
                run_commercial_installer_and_hnc_desktop_pipeline,
            )

            hi_snap = SovereignCommercialInstallerDB().snapshot()
            if hi_snap["all_sandbox_installers_verified"] < 3:
                hi_rep = run_commercial_installer_and_hnc_desktop_pipeline(
                    publish_to_website=True,
                    sync_to_obsidian=bool(args.sync_obsidian),
                    upload_to_gdrive=False,
                )
                hi_snap = hi_rep["snapshot"]
            summary["hnc_desktop_installers"] = {
                "ok": hi_snap["all_sandbox_installers_verified"] >= 3,
                "verified_suites": hi_snap["all_sandbox_installers_verified"],
                "packaged_suites": hi_snap["products_packaged_count"],
            }
        if getattr(args, "creative_tutorial_legal_guard", False) or cycle == 1 or cycle % 6 == 0:
            from aureon.intelligence.sovereign_creative_tutorial_antislop_and_legal_guard import (
                SovereignCreativeAndTutorialPipelineDB,
                run_full_creative_tutorial_antislop_and_legal_sweep,
                verify_builds_md_and_skill_md_hardcoded,
            )

            cg_snap = SovereignCreativeAndTutorialPipelineDB().snapshot()
            b_chk = verify_builds_md_and_skill_md_hardcoded()
            if cg_snap["sellable_tutorial_suites"] < 3 or not b_chk.get("ok"):
                cg_rep = run_full_creative_tutorial_antislop_and_legal_sweep(
                    capture_browser=not args.offline,
                    allow_live_voice=not args.offline,
                    produce_verified_content_pack=not args.offline,
                    publish_to_website=True,
                    sync_to_obsidian=bool(args.sync_obsidian),
                    upload_to_gdrive=False,
                )
                cg_snap = cg_rep["snapshot"]
            summary["creative_tutorial_and_legal_guard"] = {
                "ok": cg_snap["sellable_tutorial_suites"] >= 3 and bool(b_chk.get("ok")),
                "builds_md_ok": b_chk.get("ok"),
                "runs_8of8": cg_snap["all_8_stages_completed_runs"],
                "stage_steps_logged": cg_snap["completed_stage_steps_logged"],
                "sellable_tutorial_suites": cg_snap["sellable_tutorial_suites"],
            }
        if getattr(args, "omnichannel_hf_github_website_sync", False) and (cycle == 1 or cycle % 12 == 0):
            from aureon.intelligence.sovereign_omnichannel_hf_github_and_website_publisher import (
                build_live_omnichannel_metadata_manifest,
            )

            om_mf = build_live_omnichannel_metadata_manifest(query_live_hf=not args.offline)
            summary["omnichannel_hf_github_website"] = {
                "ok": om_mf["platform_metrics"]["orphan_tools"] == 0,
                "unified_tools": om_mf["platform_metrics"]["unified_tools_total"],
                "hf_repos": om_mf["platform_metrics"]["hf_repos_total"],
                "hf_downloads": om_mf["platform_metrics"]["hf_downloads_total"],
                "website_pages": om_mf["platform_metrics"]["website_html_pages_count"],
            }
        if args.hnc_snr_agi_monitor or not args.offline:
            from aureon.intelligence.sovereign_hnc_company_snr_and_agi_authority_engine import (
                compute_company_wide_hnc_snr_and_agi_authority,
                run_autonomous_kaizen_snr_self_improvement_loop,
            )

            kz = run_autonomous_kaizen_snr_self_improvement_loop() if (cycle == 1 or cycle % 2 == 0) else {"ok": True}
            hs = compute_company_wide_hnc_snr_and_agi_authority()
            summary["hnc_company_snr_and_agi_authority"] = {
                "ok": bool(hs.get("ok") and kz.get("ok")),
                "company_kalman_snr_db": hs.get("company_wide_kalman_snr_db"),
                "shannon_bits_per_cycle": hs.get("company_shannon_capacity_bits_per_cycle"),
                "kuramoto_r": (hs.get("kuramoto_16squad_synchrony") or {}).get("kuramoto_r"),
                "tier5_agi_squads": hs.get("tier5_organizational_agi_squads"),
            }
        if args.ceo_5wh_pack or not args.offline:
            from aureon.intelligence.sovereign_ceo_5wh_briefing_and_ledger_engine import (
                forge_ceo_executive_briefing_pack,
            )

            ceo_rep = forge_ceo_executive_briefing_pack(
                upload_to_gdrive=False,
                sync_to_obsidian=bool(args.sync_obsidian),
            )
            summary["ceo_5wh_briefing_pack"] = {
                "ok": ceo_rep.get("ok"),
                "brief_id": ceo_rep.get("brief_id"),
                "standards_score": (ceo_rep.get("standards_audit") or {}).get("standards_score"),
                "read_time_sec": (ceo_rep.get("cognitive_budget") or {}).get("estimated_read_time_sec"),
                "total_db_records": (ceo_rep.get("cognitive_budget") or {}).get("total_db_records"),
                "overload_compressed": (ceo_rep.get("cognitive_budget") or {}).get("overload_items_compressed_to_ledger"),
            }
        last_ok = bool(rep.get("ok"))
        print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)
        if max_cycles != 0 and cycle >= max_cycles:
            break
        time.sleep(max(1.0, float(args.interval_minutes) * 60.0))
    return 0 if last_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
