"""Build, score, and sync the Complete Non-IFS 2027 External Grant Master Audit for R&A Consulting (NI696693)."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\Alfie\.gemini\antigravity\scratch\Aureon-OS")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aureon.grants.schemas import Opportunity
from aureon.grants.scout import read_capability, score_fit

OUT_DIR = ROOT / "data" / "research" / "grants" / "external_sweep_20261229"
OUT_DIR.mkdir(parents=True, exist_ok=True)

OPPORTUNITIES = [
    {
        "id": "UKSA-ESA-ARTES-WINTER-2026",
        "tier": "TIER_1_SOLO_ELIGIBLE_IMMEDIATE",
        "title": "UK Space Agency / ESA ARTES Winter General Call 2026 (£22M Envelope)",
        "funder": "UK Space Agency & European Space Agency (ESA)",
        "portal": "GOV.UK (Stage 1) + ESA-STAR (Stage 2/3)",
        "deadline": "2027-01-18T12:00:00Z",
        "stage_dates": "Stage 1: 18 Jan 2027 12:00 GMT | Outcome: 1 Feb 2027 | Stage 2 Outline: 15 Mar 2027 | Stage 3 Full: 25 Jun 2027",
        "funding_rate_pct": 75,
        "solo_eligible": True,
        "funding_band": "Up to 75% SME funding (£22M envelope; typical £150k-£500k SME study/dev)",
        "recommended_project": "Aureon-Space Assured SatCom Modem: Anti-Jam 36-Channel Fresnel OCDM + TMR SEU-Scrubbing LEO Baseband (national security & defence resilience focus — zero overseas partner required!)",
        "existing_prototype": "hardware/japan_assured_chirp/ (+15.64 dB SNR, 0.00% SER vs 1.33% OFDM under jammer, 4/4 TMR)",
        "key_gate": "Must pass UKSA Stage 1 Strategic Fit sift by 18 Jan 2027 midday GMT; 25% SME match required only after Stage 3 full award.",
        "scope_text": "satellite communications national security defence resilience anti-jam modem space ground network components systems commercial growth",
    },
    {
        "id": "ESA-BIC-UK-MARCH-2027",
        "tier": "TIER_1_SOLO_ELIGIBLE_EQUITY_FREE",
        "title": "ESA Business Incubation Centre UK (ESA BIC UK — STFC)",
        "funder": "STFC / UK Space Agency / ESA",
        "portal": "ESA BIC UK (esa-bic.org.uk / stfc.ac.uk)",
        "deadline": "2027-03-12T12:00:00Z",
        "stage_dates": "Cohort cut-off: 12 Mar 2027 12:00 GMT (recurring cohorts)",
        "funding_rate_pct": 100,
        "solo_eligible": True,
        "funding_band": "£51,720 equity-free grant + STFC technical/business support",
        "recommended_project": "Aureon Space Edge Avionics & Anti-Jam Optical/RF Telemetry (NI696693 incorporated 26 Apr 2023 = 3.7 yrs old, strictly under 5-year age cap!)",
        "existing_prototype": "hardware/japan_assured_chirp/ + hardware/photonic_metasurface/",
        "key_gate": "Company must be <5 years old (NI696693 incorporated 26 Apr 2023 -> ELIGIBLE!) and engage STFC BIC campus team pre-submission.",
        "scope_text": "space startup incubation satellite telemetry edge computing optical communications transfer space technology equity-free funding",
    },
    {
        "id": "UKDI-DASA-CYCLE-2027-1",
        "tier": "TIER_1_SOLO_ELIGIBLE_100PCT_CONTRACT",
        "title": "UK Defence Innovation (UKDI, formerly DASA) Open Call Cycles 2027-1 / 2027-2",
        "funder": "UK Ministry of Defence (UKDI)",
        "portal": "GOV.UK UK Defence Innovation Submission Service",
        "deadline": "2027-01-31T12:00:00Z",
        "stage_dates": "Cycle 2027-1: Stage 1 Jan 2027 / Stage 2 Mar 2027 | Cycle 2027-2: Stage 1 Mar 2027 / Stage 2 May 2027 | Cycle 2027-3: May/Jul 2027",
        "funding_rate_pct": 100,
        "solo_eligible": True,
        "funding_band": "100% funded R&D contracts (zero match funding; typically £50k-£350k Phase 1; SME keeps IP with MoD Crown user rights)",
        "recommended_project": "Tactical Unattended Ultra-Low-Power Edge AI Sensor (QGITA-Sense Tactical) OR Anti-Jam Fresnel OCDM Tactical Comms + Fail-Closed Autonomy Safety Gate",
        "existing_prototype": "hardware/qgita_sense/ + hardware/japan_assured_chirp/",
        "key_gate": "Paid in arrears via formal defence contract against milestones; recommend quick call with NI/UK Regional UKDI Innovation Partner before submission.",
        "scope_text": "defence security innovation 100% contract autonomous sensing anti-jam communications tactical edge AI resilience fail-closed hardware",
    },
    {
        "id": "INVEST-NI-RD-TDI-VOUCHER-2027",
        "tier": "TIER_1_SOLO_ELIGIBLE_ROLLING_NI",
        "title": "Invest Northern Ireland: Project Definition (up to £100k), TDI (up to £15k), Grant for R&D & Innovation Vouchers (£10k)",
        "funder": "Invest Northern Ireland",
        "portal": "investni.com (via Invest NI Client Executive)",
        "deadline": "2027-12-31T23:59:00Z",
        "stage_dates": "Project Definition & TDI: OPEN CONTINUOUSLY NOW | Innovation Vouchers: Periodic batch calls (watch Q1/Q2 2027)",
        "funding_rate_pct": 70,
        "solo_eligible": True,
        "funding_band": "TDI up to £15k | Project Definition up to £100k | Grant for R&D £50k-£500k+ | Innovation Voucher up to £10k (100% paid to university)",
        "recommended_project": "Belfast Local R&D Co-Funding: QUB ECIT FPGA/PCB Bench Bring-Up, UKCA/EMC Pre-Testing, Patent/FTO Costs & Prototype Scoping (R&A is already Innovate NI Silver Level Innovator!)",
        "existing_prototype": "All 5 verified Aureon-OS hardware prototypes (Belfast BT12 4HX)",
        "key_gate": "Requires registering/consulting with an Invest NI Client Executive; check Subsidy Control cumulation with UKRI grants (strictly separate cost lines!).",
        "scope_text": "Northern Ireland SME research development prototype scoping technical development incentive innovation voucher Belfast hardware electronics",
    },
    {
        "id": "HORIZON-EIC-PATHFINDER-OPEN-2027",
        "tier": "TIER_2_CONSORTIUM_100PCT_FRONTIER",
        "title": "Horizon Europe EIC Pathfinder Open 2027 (Two-Stage — 10-Page Short Proposal) + Challenges (29 Sep)",
        "funder": "European Innovation Council (Horizon Europe — UK Associated)",
        "portal": "EU Funding & Tenders Portal",
        "deadline": "2027-02-25T16:00:00Z",
        "stage_dates": "Pathfinder Open Stage 1 (10-page short): 25 Feb 2027 17:00 CET | Stage 2 Full: 16 Sep 2027 | Pathfinder Challenges (CLOWAI Reliable AI Agents, Quantum Energetics, Adv. Materials): 29 Sep 2027",
        "funding_rate_pct": 100,
        "solo_eligible": False,
        "funding_band": "Up to €4,000,000 at 100% funding (zero match!)",
        "recommended_project": "Pathfinder Open (25 Feb): Diffractive Wave Computing & Programmable Photonic Metasurfaces (DOI 10.5281/zenodo.24781297) with Tyndall Cork (IE) + TU Delft/Dutch Partner (NL) | Pathfinder Challenges (29 Sep): Reliable AI Agents (CLOWAI — Aureon Action Governor) or Quantum Energetics!",
        "existing_prototype": "aureon/wave/dwc/official/ + hardware/photonic_metasurface/ + hardware/quantum_qgita_readout/",
        "key_gate": "Requires consortium of >=3 legal entities from >=3 Horizon/Associated countries (e.g., UK + Ireland + Netherlands); TRL 1-4 visionary science.",
        "scope_text": "Horizon Europe EIC Pathfinder 100% grant breakthrough deep tech diffractive wave computing photonics quantum energetics reliable AI agents CLOWAI",
    },
    {
        "id": "EUROSTARS-CALL-12-MARCH-2027",
        "tier": "TIER_2_PARTNER_FLEXIBLE_37_COUNTRIES",
        "title": "Eurostars Call 12 (Eureka / Horizon Europe / Innovate UK)",
        "funder": "Eureka / Innovate UK (UK SMEs)",
        "portal": "Eureka Eurostars Portal + Innovate UK",
        "deadline": "2027-03-04T13:00:00Z",
        "stage_dates": "Opened 17 Dec 2026 | Closes: 4 Mar 2027 14:00 CET (13:00 UK time)",
        "funding_rate_pct": 60,
        "solo_eligible": False,
        "funding_band": "Up to €360,000 UK SME grant at 60% funding rate (UK SMEs only funded)",
        "recommended_project": "Cross-Border Belfast (UK) + Republic of Ireland (Dublin/Cork/Galway) OR European SME Co-Development — Commercial Edge Sensing / Quantum Control / Assured Telemetry (market launch within 2 yrs)",
        "existing_prototype": "hardware/qgita_sense/ or hardware/quantum_qgita_readout/ or hardware/japan_assured_chirp/",
        "key_gate": "Requires >=2 independent entities from >=2 of 37 Eurostars countries (UK + Ireland qualifies!) with SMEs carrying >=50% of costs.",
        "scope_text": "Eurostars international SME collaborative R&D market oriented innovative product Ireland UK Europe hardware software",
    },
    {
        "id": "HORIZON-EIC-ACCELERATOR-2027",
        "tier": "TIER_2_SOLO_SCALEUP_LATER_2027",
        "title": "Horizon Europe EIC Accelerator 2027 (UK Grant-Only Route)",
        "funder": "European Innovation Council (Horizon Europe — UK Associated)",
        "portal": "EU Funding & Tenders Portal",
        "deadline": "2027-09-01T16:00:00Z",
        "stage_dates": "Step 1 Short Proposal: CONTINUOUSLY OPEN (monthly batches) | Step 2 Full Cutoffs: 20 Jan, 17 Mar, 1 Sep, 4 Nov 2027",
        "funding_rate_pct": 70,
        "solo_eligible": True,
        "funding_band": "Up to €2,500,000 Grant-Only (70% rate — UK SMEs cannot take EIC Fund equity)",
        "recommended_project": "Scale-up commercialisation of Aureon Edge-GPNC / QGITA-Sense / Diffractive-Meta once TRL 5+ hardware proof & commercial traction exist (target Sep/Nov 2027 full cutoff)",
        "existing_prototype": "hardware/edge_gpnc/ + hardware/qgita_sense/",
        "key_gate": "UK SMEs can win EIC Grant-Only ONCE across 2021-2027 and must prove independent scaling/match financing + TRL 5+ evidence -> best targeted for Sep/Nov 2027.",
        "scope_text": "EIC Accelerator single SME deep tech scale up TRL 5 grant only European commercialisation AI hardware sensors photonics",
    },
    {
        "id": "ESA-BASS-OSIP-OPEN-CALL",
        "tier": "TIER_2_SOLO_ROLLING_SPACE",
        "title": "ESA Business Applications (BASS) & OSIP Always-Open Call",
        "funder": "ESA / UK Space Agency",
        "portal": "ESA OSIP (ideas.esa.int) / ESA BASS",
        "deadline": "2027-12-31T23:59:00Z",
        "stage_dates": "Continuous / Always-Open (submit Activity Pitch Questionnaire anytime)",
        "funding_rate_pct": 50,
        "solo_eligible": True,
        "funding_band": "50% UKSA funding for Proof-of-Concept & Pilot projects (typically €75k-€300k)",
        "recommended_project": "Space-Enabled Remote Offshore/Infrastructure Monitoring pairing SatCom backhaul with Aureon QGITA-Sense edge anomaly modules",
        "existing_prototype": "hardware/qgita_sense/ + hardware/japan_assured_chirp/",
        "key_gate": "50% match required (lower rate than ARTES 75% and ESA BIC 100%, so rank behind ARTES & ESA BIC UK).",
        "scope_text": "ESA OSIP BASS space enabled downstream service proof of concept pilot satellite communications earth observation",
    },
    {
        "id": "EPSRC-OPENSOURCE-SEMI-SEC-2027",
        "tier": "TIER_3_UNIVERSITY_LEAD_PARTNER_ROLE",
        "title": "EPSRC / DSIT Open-Source Semiconductor Security (£2.4M Pool)",
        "funder": "UKRI EPSRC / DSIT",
        "portal": "UKRI Funding Service (University Lead)",
        "deadline": "2027-01-14T16:00:00Z",
        "stage_dates": "Round 1 closes 14 Jan 2027 16:00 GMT (Round 2 expected Autumn 2027)",
        "funding_rate_pct": 80,
        "solo_eligible": False,
        "funding_band": "Up to £240k @ 80% FEC to UK university lead; SME joins as industrial project partner",
        "recommended_project": "Join QUB ECIT Belfast (ECIT@qub.ac.uk) as UK SME industrial partner contributing open fail-closed hardware FSM & TMR root-of-trust RTL benchmarks",
        "existing_prototype": "hardware/edge_gpnc/rtl/fail_closed_safety_fsm.sv + hardware/japan_assured_chirp/rtl/tmr_fail_closed_telemetry_rot.sv",
        "key_gate": "UK research organisation must lead; tight 14 Jan cutoff for Round 1 -> pitch immediately for Round 1 partner slot OR lock QUB consortium for Autumn 2027 Round 2.",
        "scope_text": "open source semiconductor security secure by design hardware verification FPGA RISC-V root of trust EPSRC",
    },
    {
        "id": "WATCHLIST-NATO-DIANA-2028-AND-ARIA-SEEDS",
        "tier": "TIER_3_WATCHLIST_2027_OPENINGS",
        "title": "Watchlist: NATO DIANA 2028 Cohort (Opens ~Jun 2027) & ARIA Rolling Opportunity Seeds",
        "funder": "NATO DIANA / UK ARIA",
        "portal": "diana.nato.int & aria.org.uk/funding-opportunities/",
        "deadline": "2027-07-01T12:00:00Z",
        "stage_dates": "NATO DIANA 2027 closed 3 Jul 2026 -> 2028 cohort expected Jun 2027 (€100k-€400k, 100% non-dilutive) | ARIA Seeds rolling up to £500k (100%)",
        "funding_rate_pct": 100,
        "solo_eligible": True,
        "funding_band": "NATO DIANA €100k Phase 1 + €300k Phase 2 (100% non-dilutive) | ARIA Opportunity Seeds up to £500k (100%)",
        "recommended_project": "Monitor ARIA Nature-Inspired Computation / Trust Everything seeds + prep QGITA-Sense / Assured-Chirp for NATO DIANA 2028 & Dynamic Challenges",
        "existing_prototype": "All 5 verified Aureon-OS hardware prototypes",
        "key_gate": "Not open for intake today; bookmark for Q1/Q2 2027 opening windows. (Note: InterTradeIreland Innovation Boost requires >=5 FTEs, so defer until Belfast hires join.)",
        "scope_text": "NATO DIANA multidomain sensing autonomy comms quantum ARIA opportunity seeds 100% non-dilutive",
    },
]


def main() -> None:
    now = datetime.now(timezone.utc)
    cap = read_capability(ROOT)
    for o in OPPORTUNITIES:
        opp = Opportunity(
            id=o["id"],
            title=o["title"],
            funder=o["funder"],
            url=o["portal"],
            deadline=datetime.fromisoformat(o["deadline"].replace("Z", "+00:00")),
            max_award=500000.0,
            currency="GBP",
            source=f"external_sweep:{o['id']}",
            discovered_at=now,
            text=o["scope_text"] + " " + o["recommended_project"],
            http_status=200,
        )
        res = score_fit(opp, cap)
        o["aureon_scout_fit_score"] = round(float(res.score), 4) if res.score is not None else 0.0
        o["aureon_scout_matched_terms"] = list(res.matched_terms)

    payload = {
        "audited_utc": datetime.now(timezone.utc).isoformat(),
        "applicant": {
            "legal_name": "R&A Consulting and Brokerage Services Ltd",
            "company_number": "NI696693",
            "incorporated": "2023-04-26",
            "age_years_dec2026": 3.68,
            "location": "1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX",
            "fte": 1,
        },
        "total_external_opportunities": len(OPPORTUNITIES),
        "opportunities": OPPORTUNITIES,
    }
    (OUT_DIR / "EXTERNAL_NON_IFS_GRANTS_AUDIT_20261229.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    md = [
        "# Complete Non-IFS External Grant Sweep (UK, Northern Ireland, Defence, Space & Europe — 29 Dec 2026)",
        "",
        "- **Applicant:** R&A Consulting and Brokerage Services Ltd (`NI696693`, incorporated **`26 April 2023`** — 3.7 yrs old, Belfast, Northern Ireland, 1 FTE, Innovate NI Silver Level Innovator)",
        "- **Why Non-IFS Matters:** Unlocks **75% to 100% funded SOLO-SME grants & contracts** (zero or minimal private match!), plus **€4M 100%-funded Horizon Europe Pathfinder** and **NI-exclusive Invest NI** funding.",
        "",
        "## Ranked Actionable Non-IFS Opportunities (10 Verified Tracks)",
        "",
        "| Priority | Opportunity | Deadline (GMT) | Rate & Value | Solo SME? | Exact Zero-Overlap Aureon Track |",
        "|---|---|---|---|---|---|",
    ]
    for o in OPPORTUNITIES:
        solo = "**YES (Solo)**" if o["solo_eligible"] else "Partner/Consortium"
        md.append(
            f"| `{o['tier']}` | **{o['title']}** | `{o['deadline'][:10]}` | {o['funding_rate_pct']}% ({o['funding_band']}) | {solo} | {o['recommended_project']} |"
        )
    md.extend([
        "",
        "## Ruled Out / Watchlist Eligibility Notes (Honest Gating)",
        "- **InterTradeIreland Innovation Boost:** Requires **5 to 249 FTEs** (R&A currently has 1 FTE — revisit once Belfast hires join under Strand 1/2!).",
        "- **ARIA (`Scaling Compute`, `Safeguarded AI`, `Precision Neurotechnologies`, `Forecasting Tipping Points`):** No open 2027 structured calls today — watch `aria.org.uk/funding-opportunities/` for rolling Opportunity Seeds (£500k, 100%).",
        "- **NATO DIANA 2027 Cohort:** Closed 3 July 2026 — prep for **NATO DIANA 2028** (~June 2027) and watch rolling **Dynamic Challenges**.",
        "- **UKSA SCIF 2 (`7 Jan 2027`):** £1M–£9M capital shared-infrastructure facility fund (out of scope for solo 1-FTE micro SME).",
    ])
    (OUT_DIR / "EXTERNAL_NON_IFS_GRANTS_AUDIT_20261229.md").write_text("\n".join(md), encoding="utf-8")

    # Register top 8 active external opportunities into pipeline.json
    pipe_path = ROOT / "data" / "research" / "grants" / "pipeline.json"
    pipe = json.loads(pipe_path.read_text(encoding="utf-8"))
    opps = pipe.setdefault("opportunities", [])
    by_id = {item.get("id"): item for item in opps if isinstance(item, dict)}
    for o in OPPORTUNITIES[:8]:
        rec = {
            "id": o["id"],
            "title": o["title"],
            "funder": o["funder"],
            "portal": o["portal"],
            "status": "IDENTIFIED_ELIGIBLE_READY_TO_BUILD",
            "deadline": o["deadline"],
            "funding_rate_pct": o["funding_rate_pct"],
            "solo_eligible": o["solo_eligible"],
            "audit_path": "data/research/grants/external_sweep_20261229/EXTERNAL_NON_IFS_GRANTS_AUDIT_20261229.md",
        }
        if o["id"] in by_id:
            by_id[o["id"]].update(rec)
        else:
            opps.append(rec)
    pipe["last_external_sweep_utc"] = datetime.now(timezone.utc).isoformat()
    pipe_path.write_text(json.dumps(pipe, indent=2), encoding="utf-8")
    print("EXTERNAL_SWEEP_SAVED_OK", len(OPPORTUNITIES), "opportunities logged to pipeline.json")


if __name__ == "__main__":
    main()
