#!/usr/bin/env python3
"""Register IFS #10223183 (Competition 2623 Strand 1) in Aureon OS pipeline.json & emit HOLD dossier."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO_ROOT))

from aureon.grants.dossier import build_dossier, write_dossier
from aureon.grants.ledger import read_pipeline
from aureon.grants.schemas import Opportunity
from aureon.grants.scout import read_capability, score_fit

GRANTS_DIR = REPO_ROOT / "data" / "research" / "grants"
PIPELINE_PATH = GRANTS_DIR / "pipeline.json"
PACK_DIR = Path(__file__).resolve().parent

APP_ID = "APP-IFS-AI-HARDWARE-STRAND1-2623-20261229"
NOW = datetime.now(timezone.utc)


def main() -> int:
    data = json.loads(PIPELINE_PATH.read_text(encoding="utf-8"))
    apps = data.setdefault("active_applications", [])

    entry = {
        "id": APP_ID,
        "opportunity_id": "IFS-2623-AI-HARDWARE-STRAND-1",
        "name": (
            "Aureon Edge-GPNC: Ultra-Low-Power FPGA Inference Module with Fresnel Chirp "
            "Interconnect and Fail-Closed Telemetry (Increasing Energy Efficiency of AI Systems Strand 1)"
        ),
        "funder": "UKRI / Innovate UK (R&D Missions Accelerator Programme - AI Hardware Challenge)",
        "portal_application_number": "10223183",
        "url": "https://apply-for-innovation-funding.service.gov.uk/application/10223183",
        "competition_url": "https://apply-for-innovation-funding.service.gov.uk/competition/2623/overview/56eca707-9b29-493a-b192-a2b19bcdf7ce",
        "amount_requested": None,
        "currency": "GBP",
        "grant_range_gbp": [100000, 500000],
        "sme_grant_rate_percent": 70,
        "interview_format": "ONLINE (16-24 March 2027)",
        "status": "DRAFT_SAVED_PORTAL_NOT_SUBMITTED_APPROVAL_REQUIRED",
        "deadline": "2027-01-20T11:00:00+00:00",
        "submitted_at": None,
        "documents": [
            "applications/ifs_2623_strand1/STRAND1_IFS_APPLICATION_DRAFT.md",
            "applications/ifs_2623_strand1/STRAND1_IFS_APPLICATION_DRAFT.json",
            "applications/ifs_2623_strand1/STRAND1_Q21_RISK_REGISTER_APPENDIX.pdf",
            "applications/ifs_2623_strand1/STRAND1_1PAGE_HARDWARE_PARTNER_BRIEF.pdf",
            "applications/ifs_2623_strand1/STRAND1_1PAGE_HARDWARE_PARTNER_BRIEF.md",
            "applications/ifs_2623_strand1/STRAND1_OUTREACH_AND_UKRI_EMAIL_DRAFTS.md",
            "applications/ifs_2623_strand1/STRAND1_BUDGET_AND_COMPLIANCE_BRIEF.md",
            "applications/ifs_2623_strand1/DIRECTOR_FINAL_SUBMISSION_PACK.md",
            "applications/ifs_2623_strand1/aureon_os_and_7b_verification_receipt.json",
            "../../../hardware/edge_gpnc/EDGE_GPNC_SYSTEM_VERIFICATION_RECEIPT.json",
            "../../../hardware/edge_gpnc/rtl/aureon_edge_gpnc_top.sv",
            "../../../hardware/edge_gpnc/rtl/gpnc_vogel_decoder.sv",
            "../../../hardware/edge_gpnc/rtl/rns_p8_mac_tile.sv",
            "../../../hardware/edge_gpnc/rtl/ocdm_fresnel_framer.sv",
            "../../../hardware/edge_gpnc/rtl/fail_closed_safety_fsm.sv",
        ],
        "assigned_to": "Aureon + Gary Anthony Leckey",
        "notes": (
            "IFS draft #10223183 populated and verified for Competition 2623 (Strand 1, Theme 1: Compute). "
            "Built and verified full 5-module SystemVerilog-2012 RTL baseline + bit-exact co-simulation & "
            "fault-injection suite (hardware/edge_gpnc/, 8/8 pytest passing, SHA-256 sealed receipt). "
            "Marked Complete in portal: Application details, Research category, Project summary, Public description, "
            "Scope, Q1-Q5, Q8-Q21 (including mandatory 2-page A4 Risk Register PDF), Your project location (BT12 4HX), "
            "and Your organisation (Micro or small, £100,497 turnover, 1 FTE). "
            "Director-only gates remaining in DIRECTOR_FINAL_SUBMISSION_PACK.md: Q6 (Export licence), "
            "Q7 (Trusted Research & Innovation), Subsidy basis (Windsor Framework Art 10), Application team, "
            "Your project costs & Your funding, Project impact, Award T&Cs, and Review & submit."
        ),
        "created_at": NOW.isoformat(),
        "updated_at": NOW.isoformat(),
    }

    replaced = False
    for i, existing in enumerate(apps):
        if isinstance(existing, dict) and existing.get("id") == APP_ID:
            apps[i] = entry
            replaced = True
            break
    if not replaced:
        apps.append(entry)

    summary = data.setdefault("summary", {})
    summary["active_applications"] = len(apps)
    summary["last_ifs_2623_strand1_draft_at"] = NOW.isoformat()
    summary["last_ifs_2623_strand1_application_number"] = "10223183"
    summary["last_ifs_2623_strand1_status"] = entry["status"]

    PIPELINE_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # Verify via Aureon OS native ledger + scout + dossier organ
    state = read_pipeline(now=NOW, directory=GRANTS_DIR)
    guidance_txt = (
        PACK_DIR / "official_guidance" / "Increasing_Energy_Efficiency_of_AI_Systems_Strand_1_assessor_guidance.txt"
    ).read_text(encoding="utf-8")
    opp = Opportunity(
        id="IFS-2623-AI-HARDWARE-STRAND-1",
        title="Increasing Energy Efficiency of AI Systems Strand 1",
        funder="UKRI / Innovate UK",
        url=entry["competition_url"],
        deadline=datetime(2027, 1, 20, 11, 0, tzinfo=timezone.utc),
        max_award=500000.0,
        currency="GBP",
        source="web_fetch:https://apply-for-innovation-funding.service.gov.uk/competition/2623/overview/56eca707-9b29-493a-b192-a2b19bcdf7ce",
        discovered_at=NOW,
        text=guidance_txt,
        http_status=200,
    )
    cap = read_capability(REPO_ROOT)
    fit = score_fit(opp, cap)
    dossier = build_dossier(APP_ID, root=REPO_ROOT, now=NOW, fit=fit)
    d_path = write_dossier(dossier, root=REPO_ROOT)

    print(
        json.dumps(
            {
                "ok": True,
                "pipeline_available": state.available,
                "pipeline_total_apps": len(state.applications),
                "pipeline_open_count": state.open_count,
                "app_id": APP_ID,
                "lifecycle": dossier.lifecycle if dossier else None,
                "days_remaining": round(dossier.days_remaining, 2) if dossier and dossier.days_remaining is not None else None,
                "approval_state": dossier.approval_state if dossier else None,
                "fit_score": round(fit.score, 4) if fit.score is not None else None,
                "fit_matched_terms": list(fit.matched_terms[:12]),
                "dossier_path": str(d_path),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
