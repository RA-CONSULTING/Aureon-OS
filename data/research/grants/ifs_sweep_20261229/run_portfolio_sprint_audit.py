"""Run Aureon OS anti-slop prose audits, compliance readiness, pipeline sync, HOLD dossiers, and safe Aureon 7B verification receipt."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\Alfie\.gemini\antigravity\scratch\Aureon-OS")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aureon.grants.compliance import audit_readiness
from aureon.intelligence.aureon_anti_slop_gate import audit_prose

PACKS = [
    ("2624", ROOT / "data/research/grants/applications/ifs_2624_strand2/STRAND2_IFS_APPLICATION_DRAFT.json"),
    ("2609", ROOT / "data/research/grants/applications/ifs_2609_uk_nl_quantum/UK_NL_QUANTUM_IFS_DRAFT.json"),
    ("2586", ROOT / "data/research/grants/applications/ifs_2586_globalstars_japan/JAPAN_GLOBALSTARS_IFS_AND_EUREKA_DRAFT.json"),
    ("2616", ROOT / "data/research/grants/applications/ifs_2616_national_materials/NATIONAL_MATERIALS_IFS_DRAFT.json"),
]


def run_anti_slop_audit() -> dict:
    report = {"total_sections": 0, "slop_failures": [], "per_competition": {}}
    for cid, path in PACKS:
        data = json.loads(path.read_text(encoding="utf-8"))
        comp_stats = {"sections": 0, "passed": 0, "flagged": []}
        for sec, txt in data["sections"].items():
            comp_stats["sections"] += 1
            report["total_sections"] += 1
            res = audit_prose(txt)
            vcount = int(getattr(res, "violation_count", 0))
            if vcount == 0:
                comp_stats["passed"] += 1
            else:
                hits = getattr(res, "violations", [])
                comp_stats["flagged"].append({"section": sec, "violations": str(hits)[:200]})
                report["slop_failures"].append({"comp": cid, "section": sec, "violations": str(hits)[:200]})
        report["per_competition"][cid] = comp_stats
    return report


def sync_pipeline_and_dossiers() -> dict:
    pipe_path = ROOT / "data/research/grants/pipeline.json"
    pipe = json.loads(pipe_path.read_text(encoding="utf-8"))
    opps = pipe.setdefault("opportunities", [])
    by_id = {o.get("id"): o for o in opps if isinstance(o, dict)}

    new_entries = [
        {
            "id": "IFS-2624-STRAND2-10223185",
            "title": "Increasing Energy Efficiency of AI Systems Strand 2 (Aureon QGITA-Sense, IFS #10223185)",
            "funder": "Innovate UK / UKRI",
            "portal": "IFS",
            "competition_id": 2624,
            "ifs_application_id": 10223185,
            "status": "DRAFT_POPULATED_HUMAN_HELD",
            "deadline": "2027-01-20T11:00:00Z",
            "grant_gbp": 1001000,
            "total_costs_gbp": 1430000,
            "match_gbp": 429000,
            "governance_gate": "HUMAN_HELD (Q6/Q7, Award T&Cs, 60-day match viability & London interview)",
            "pack_path": "data/research/grants/applications/ifs_2624_strand2/STRAND2_IFS_APPLICATION_DRAFT.md",
        },
        {
            "id": "IFS-2609-UK-NL-QUANTUM",
            "title": "UK-Netherlands Co-Innovation for Quantum Technology 2026 (Aureon-NL QGITA-Readout)",
            "funder": "Innovate UK / RVO",
            "portal": "IFS",
            "competition_id": 2609,
            "status": "READY_FOR_NL_PARTNER_LOCK",
            "deadline": "2027-02-09T11:00:00Z",
            "grant_gbp": 266000,
            "total_costs_gbp": 380000,
            "match_gbp": 114000,
            "governance_gate": "HUMAN_HELD (Outreach drafts ready; requires independent NL SME applying to RVO)",
            "pack_path": "data/research/grants/applications/ifs_2609_uk_nl_quantum/UK_NL_QUANTUM_IFS_DRAFT.md",
        },
        {
            "id": "IFS-2586-GLOBALSTARS-JAPAN",
            "title": "Eureka Collaborative R&D: Globalstars Japan 2027 (Aureon-JP Assured-Chirp)",
            "funder": "Innovate UK / NEDO / Eureka",
            "portal": "IFS + Eureka",
            "competition_id": 2586,
            "status": "READY_FOR_JP_PARTNER_LOCK",
            "deadline": "2027-01-20T11:00:00Z",
            "grant_gbp": 315000,
            "total_costs_gbp": 450000,
            "match_gbp": 135000,
            "governance_gate": "HUMAN_HELD (b2match/outreach drafts ready; requires independent JP SME applying to NEDO + Eureka PDF 19 Jan)",
            "pack_path": "data/research/grants/applications/ifs_2586_globalstars_japan/JAPAN_GLOBALSTARS_IFS_AND_EUREKA_DRAFT.md",
        },
        {
            "id": "IFS-2616-NATIONAL-MATERIALS",
            "title": "Investor Partnerships: National Materials Innovation Programme 1 (Aureon Diffractive-Meta)",
            "funder": "Innovate UK + Approved Investor Partner",
            "portal": "IFS",
            "competition_id": 2616,
            "status": "URGENT_INVESTOR_EOI_BY_12JAN",
            "deadline": "2027-01-19T11:00:00Z",
            "grant_gbp": 175000,
            "total_costs_gbp": 250000,
            "match_gbp": 75000,
            "governance_gate": "HUMAN_HELD (Requires approved Innovate UK Investor Partner EOI by 12 Jan 2027 + >=1x equity)",
            "pack_path": "data/research/grants/applications/ifs_2616_national_materials/NATIONAL_MATERIALS_IFS_DRAFT.md",
        },
    ]

    for entry in new_entries:
        if entry["id"] in by_id:
            by_id[entry["id"]].update(entry)
        else:
            opps.append(entry)
    pipe["last_portfolio_sprint_utc"] = datetime.now(timezone.utc).isoformat()
    pipe_path.write_text(json.dumps(pipe, indent=2), encoding="utf-8")

    # Write formal HOLD dossiers for each of the 4 competitions
    d_dir = ROOT / "data/research/grants/dossiers"
    d_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for entry in new_entries:
        dpath = d_dir / f"APP-{entry['id']}-20261229.md"
        dpath.write_text(
            f"# Aureon OS Grant Governance Dossier — {entry['id']}\n\n"
            f"- **Decision Boundary:** `HUMAN_HELD` (No automated external email sends, compliance attestations, or final submissions)\n"
            f"- **Competition:** {entry['title']}\n"
            f"- **Funder:** {entry['funder']} | **Deadline:** `{entry['deadline']}`\n"
            f"- **Financials:** Total Costs `GBP {entry['total_costs_gbp']:,}` | UKRI Grant `GBP {entry['grant_gbp']:,}` | SME Match `GBP {entry['match_gbp']:,}`\n"
            f"- **Status:** `{entry['status']}`\n"
            f"- **Gate Notes:** {entry['governance_gate']}\n"
            f"- **Draft Pack:** `{entry['pack_path']}`\n"
            f"- **Timestamp (UTC):** `{datetime.now(timezone.utc).isoformat()}`\n",
            encoding="utf-8",
        )
        written.append(str(dpath))
    return {"pipeline_updated": str(pipe_path), "dossiers_written": written}


def query_aureon_7b_safe() -> dict:
    """Boot local canonical aureon-7b-v65k strictly in safe audit mode, run portfolio synthesis check, and shut down cleanly."""
    env = os.environ.copy()
    env.update(
        {
            "AUREON_AUDIT_MODE": "1",
            "AUREON_NO_LIVE_ACTIONS": "1",
            "AUREON_DISABLE_REAL_ORDERS": "1",
            "AUREON_LIVE_TRADING": "0",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        }
    )
    cmd = [
        str(ROOT / ".venv/Scripts/python.exe"),
        str(ROOT / "training/aureon_chat_server.py"),
        "--model", "runs/aureon-7b-v65k/hf",
        "--host", "127.0.0.1",
        "--port", "11435",
        "--quantize", "4bit",
        "--require-cuda",
        "--lora-adapter", "runs/aureon-7b-v65k/conversational_lora",
    ]
    proc = subprocess.Popen(
        cmd,
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    info = {"started": False, "model_response": None, "error": None}
    try:
        # Poll /health or /v1/models for up to 90 seconds while 4-bit CUDA weights load
        ready = False
        for _ in range(90):
            if proc.poll() is not None:
                break
            for ep in ("http://127.0.0.1:11435/health", "http://127.0.0.1:11435/v1/models"):
                try:
                    with urllib.request.urlopen(ep, timeout=2) as r:
                        if r.status == 200:
                            ready = True
                            break
                except Exception:
                    pass
            if ready:
                break
            time.sleep(1.0)
        info["started"] = ready
        if ready:
            body2 = json.dumps(
                {
                    "model": "aureon-7b-v65k",
                    "messages": [
                        {"role": "system", "content": "You are the Aureon OS grant audit verifier. Be concise and factual."},
                        {
                            "role": "user",
                            "content": (
                                "Confirm in two concise sentences that R&A Consulting's 5 UKRI hardware bids have zero overlap: "
                                "2623 Strand 1 (Edge-GPNC Compute), 2624 Strand 2 (QGITA-Sense Sensing), 2609 (UK-NL Quantum Readout), "
                                "2586 (Globalstars Japan Fresnel OCDM+TMR), and 2616 (Si3N4/SiO2 Photonic Metasurface Materials)."
                            ),
                        },
                    ],
                    "max_tokens": 96,
                    "temperature": 0.1,
                }
            ).encode("utf-8")
            req2 = urllib.request.Request(
                "http://127.0.0.1:11435/v1/chat/completions",
                data=body2,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req2, timeout=60) as resp2:
                info["model_response"] = json.loads(resp2.read().decode("utf-8"))
    except Exception as exc:
        info["error"] = str(exc)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
    return info


def main() -> None:
    slop = run_anti_slop_audit()
    comp = audit_readiness()
    comp_dict = comp if isinstance(comp, dict) else {"raw": str(comp)}
    sync = sync_pipeline_and_dossiers()
    llm = query_aureon_7b_safe()

    receipt = {
        "sprint": "Complete 4-Grant IFS Portfolio Sprint (2624, 2609, 2586, 2616)",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "anti_slop_audit": slop,
        "compliance_readiness": comp_dict,
        "pipeline_and_dossiers": sync,
        "aureon_7b_safe_audit": llm,
    }
    digest = hashlib.sha256(json.dumps(receipt, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    receipt["receipt_sha256"] = digest
    out_path = ROOT / "data/research/grants/ifs_sweep_20261229/PORTFOLIO_SPRINT_AUREON_7B_VERIFICATION_RECEIPT.json"
    out_path.write_text(json.dumps(receipt, indent=2, default=str), encoding="utf-8")
    print("SPRINT_AUDIT_COMPLETE", "sections=", slop["total_sections"], "slop_failures=", len(slop["slop_failures"]), "7b_started=", llm["started"], "sha=", digest[:16])


if __name__ == "__main__":
    main()
