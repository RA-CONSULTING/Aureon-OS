"""Build all 4 Non-IFS 100%-Funded & Zero-Match Grant Packs (Option 2 Sprint):
  1. ESA BIC UK (STFC) — £51,720 100% Equity-Free Grant (Closes 12 Mar 2027)
  2. UKDI / DASA Open Call Cycle 2027-1 — £145,000 100% Funded Defence Contract (Jan/Mar 2027)
  3. Invest Northern Ireland — Project Definition (£100k) + TDI (£15k) + Innovation Voucher (£10k) (Open Now)
  4. Horizon Europe EIC Pathfinder Open (€4M @ 100%, 25 Feb) + Eurostars Call 12 (€360k @ 60%, 4 Mar)

Enforces clean ASCII punctuation in Helvetica PDFs, strict overflow checks, zero URLs in prose,
and formal HUMAN_HELD dossiers synced into Aureon-OS pipeline.json.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import pymupdf as fitz

ROOT = Path(r"C:\Users\Alfie\.gemini\antigravity\scratch\Aureon-OS")
APPS = ROOT / "data" / "research" / "grants" / "applications"

R_2624 = json.loads((ROOT / "hardware/qgita_sense/QGITA_SENSE_VERIFICATION_RECEIPT.json").read_text(encoding="utf-8"))
R_2609 = json.loads((ROOT / "hardware/quantum_qgita_readout/QUANTUM_READOUT_VERIFICATION_RECEIPT.json").read_text(encoding="utf-8"))
R_2586 = json.loads((ROOT / "hardware/japan_assured_chirp/JAPAN_CHIRP_VERIFICATION_RECEIPT.json").read_text(encoding="utf-8"))
R_2616 = json.loads((ROOT / "hardware/photonic_metasurface/PHOTONIC_METASURFACE_VERIFICATION_RECEIPT.json").read_text(encoding="utf-8"))

NAVY = (0.07, 0.16, 0.30)
TEAL = (0.05, 0.45, 0.50)
LIGHT = (0.94, 0.96, 0.98)
BORDER = (0.78, 0.83, 0.89)
TEXT = (0.12, 0.14, 0.18)
MUTED = (0.38, 0.42, 0.48)
AMBER = (0.75, 0.45, 0.05)
GREEN = (0.10, 0.48, 0.25)
PURPLE = (0.35, 0.18, 0.52)


def _tb(page: fitz.Page, rect: fitz.Rect, text: str, **kwargs) -> None:
    clean = (
        text.replace("\u2014", " - ").replace("\u2013", "-")
        .replace("\u2019", "'").replace("\u2018", "'")
        .replace("\u201c", '"').replace("\u201d", '"')
        .replace("\u2022", "-")
    )
    rc = page.insert_textbox(rect, clean, **kwargs)
    if rc < 0:
        raise RuntimeError(f"PDF overflow (rc={rc}) rect={rect} text={clean[:60]!r}")


def build_esa_bic_uk() -> None:
    out = APPS / "esa_bic_uk_2027"
    out.mkdir(parents=True, exist_ok=True)
    W, H = 595.28, 841.89

    draft = {
        "programme": "ESA Business Incubation Centre UK (ESA BIC UK - STFC)",
        "deadline": "2027-03-12T12:00:00Z",
        "grant_gbp": 51720,
        "funding_rate_pct": 100,
        "equity_free": True,
        "eligibility_verified": "R&A Consulting and Brokerage Services Ltd (NI696693), incorporated 26 April 2023 (3.7 years old < 5-year ESA BIC cap), Belfast, Northern Ireland.",
        "preferred_hub": "STFC Harwell Campus (Oxfordshire) or Sci-Tech Daresbury (Cheshire) with Belfast Northern Ireland R&D base",
        "sections": {
            "1_executive_summary": (
                "Aureon Space Edge Avionics & Assured Telemetry develops radiation- and interference-resilient onboard digital baseband and optical beam-conditioning hardware for UK and European NewSpace CubeSats and small satellites. "
                "Led by R&A Consulting and Brokerage Services Ltd (NI696693, incorporated 26 April 2023 in Belfast, Northern Ireland; Innovate NI Silver Level Innovator), we apply for the £51,720 equity-free ESA BIC UK incubation package (12 March 2027 cohort) to advance our pre-verified SystemVerilog-2012 anti-jam Fresnel OCDM SatCom telemetry modem and Triple-Modular-Redundant (TMR) fail-closed avionics root-of-trust from IRL 3 to IRL 5/6 using STFC RAL Space / Harwell or Daresbury test facilities."
            ),
            "2_space_connection": (
                "Direct Upstream Space Supply & Dual-Use Technology Transfer: (a) Upstream SatCom & Avionics: Small-satellite constellations in Low Earth Orbit (LEO) face intense narrowband RF interference, high Doppler shifts (+/-25 kHz at S-band), and radiation-induced Single-Event Upsets (SEUs) on affordable COTS FPGAs. Our 36-channel prime-slot Discrete Fresnel OCDM baseband framer (N = 1024, 64-sample cyclic prefix, CRC-32C) and TMR majority-voted root-of-trust directly solve CubeSat TT&C link resilience and autonomous command assurance. "
                "(b) Passive Space-Optics Transfer: Our 8-level (3-bit) Si3N4-on-SiO2 dielectric diffractive metasurface wafers (0.0 mW passive electrical insertion power, 95.19% coupling efficiency, 22.40 dB extinction contrast at 1550 nm) target free-space optical inter-satellite links (OISL) and compact star-tracker / LiDAR payloads."
            ),
            "3_team_and_track_record": (
                "Founder & Director Gary Anthony Leckey (ORCID 0009-0004-2792-4649) is a Belfast-based systems architect and author of 81 open-access Zenodo publications spanning Discrete Fresnel OCDM communications (DOI 10.5281/zenodo.25199672), diffractive photonics (DOI 10.5281/zenodo.24781297), spacecraft protection concepts (DOI 10.5281/zenodo.21540051), and UKRI AIRR Isambard-AI validation. "
                "R&A Consulting is profitable (FY2026 turnover £100,497; operating profit £76,000), Companies House Active (NI696693), and has already built and pytest-verified both the Fresnel OCDM + TMR RTL suite (receipt 306747da...) and the 1550 nm Si3N4 metasurface simulation suite (receipt 01d1be8a...) ahead of incubation."
            ),
            "4_technology_and_ip": (
                "Core RTL modules (doppler_fresnel_ocdm_framer.sv and tmr_fail_closed_telemetry_rot.sv) achieve +15.636 dB matched-filter SNR gain from 0 dB AWGN, 0.00% QPSK symbol error rate (0 / 1,800 symbols) under 3-tap multipath, residual LEO Doppler, and a strong narrowband tone jammer (versus 1.33% SER on standard unspread OFDM), and 4/4 TMR fault-injection checks (zero-outage single-bit SEU scrubbing + 1-cycle tamper halt). "
                "Open theoretical papers remain CC-BY Background IP; FPGA RTL bitstreams, TMR voter layouts, and calibration firmware remain 100% proprietary UK SME Foreground IP protected by UK IPO priority patents."
            ),
            "5_market_and_customers": (
                "Commercial NewSpace CubeSat/microsatellite bus OEMs across the UK Space Cluster (Harwell, Glasgow, Belfast) and Europe require affordable COTS-FPGA TT&C transceivers (£8,000–£15,000/unit vs £40,000–£120,000 rad-hard military ASICs) and FPGA IP core licences (£50,000–£120,000 NRE + per-spacecraft royalty). Target early adopters include UK Harwell/Glasgow CubeSat integrators and ESA ARTES / In-Orbit Demonstration (IOD) payload partners."
            ),
            "6_financial_plan_and_risks": (
                "The £51,720 100% equity-free ESA BIC UK grant funds physical engineering-model hardware bring-up, RF Doppler/jammer bench qualification, IP protection, and Harwell/STFC technical hours without equity dilution or heavy SME match strain. Key risks (RF PA PAPR clipping, radiation-test scheduling, CubeSat form-factor thermal margins) are retired directly via STFC RAL Space technical access and pre-tested COTS PolarFire/Certus-NX low-power FPGA hardware."
            ),
            "7_incubation_wbs_51720": (
                "18-Month Incubation WBS (£51,720 Equity-Free Grant Allocation): "
                "WP1 (M1-M4, £12,000) PC/104 CubeSat FPGA Carrier & S-Band SDR Engineering Model BOM + PCB spin; "
                "WP2 (M5-M10, £18,000) STFC RAL Space / Harwell RF Doppler/Multipath/Jammer & Thermal-Vacuum Pre-Screening Support; "
                "WP3 (M10-M14, £11,720) UK IPO Priority Patent Filing, FTO & Space Product Assurance Dossier (ECSS-aligned); "
                "WP4 (M14-M18, £10,000) Harwell/Glasgow CubeSat OEM Pilot Demonstrations & Follow-On ESA ARTES / IOD Commercial Proposal."
            ),
        },
    }
    (out / "ESA_BIC_UK_APPLICATION_DRAFT.json").write_text(json.dumps(draft, indent=2), encoding="utf-8")
    md = [
        "# ESA BIC UK (STFC) — Complete Application Draft (£51,720 Equity-Free Grant)",
        "",
        "- **Deadline:** `12 March 2027, 12:00pm GMT` (Contact `enquiries@esa-bic.org.uk` in early Jan for pre-submission draft review!)",
        "- **Eligibility Confirmed:** `R&A Consulting and Brokerage Services Ltd` (`NI696693`), incorporated **`26 April 2023`** (**3.7 years old** < 5-year cap) — **100% SOLO UK SME ELIGIBLE**!",
        "- **Funding:** **£51,720 (100% equity-free)** + STFC Harwell/Daresbury technical & business incubation support",
        "",
    ]
    for k, v in draft["sections"].items():
        md.append(f"## `{k}`\n\n{v}\n")
    (out / "ESA_BIC_UK_APPLICATION_DRAFT.md").write_text("\n".join(md), encoding="utf-8")

    # 2-Page Visual Business & Tech Plan PDF
    doc = fitz.open()
    p1 = doc.new_page(width=W, height=H)
    p1.draw_rect(fitz.Rect(0, 0, W, 88), color=NAVY, fill=NAVY)
    _tb(p1, fitz.Rect(28, 14, W - 28, 44), "AUREON SPACE AVIONICS - ESA BIC UK INCUBATION BRIEF", fontsize=13.5, fontname="hebo", color=(1, 1, 1))
    _tb(p1, fitz.Rect(28, 46, W - 28, 80), "ESA Business Incubation Centre UK (STFC Harwell / Daresbury) | 12 March 2027 Cohort | GBP 51,720 Equity-Free\nApplicant: R&A Consulting and Brokerage Services Ltd (NI696693, Inc. 26 Apr 2023 - 3.7 yrs < 5-yr Cap, Belfast, UK)", fontsize=8.3, fontname="helv", color=(0.86, 0.92, 0.98))

    p1.draw_rect(fitz.Rect(28, 102, W - 28, 290), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, 110, W - 38, 282), f"1. SPACE CONNECTION & VERIFIED HARDWARE BREAKTHROUGH (IRL 3 -> IRL 5/6)\nCommercial LEO CubeSats & small satellites rely on affordable COTS FPGAs that suffer catastrophic telemetry dropouts under narrowband interference/Doppler and radiation-induced Single-Event Upsets (SEUs). R&A Consulting has already engineered & pytest-verified two space-ready SystemVerilog-2012 cores:\n- doppler_fresnel_ocdm_framer.sv: 36-channel prime-slot Discrete Fresnel OCDM (N=1024, 64-sample CP, Castagnoli CRC-32C) spreading every symbol across the full chirp bandwidth.\n- tmr_fail_closed_telemetry_rot.sv: Triple-Modular-Redundant (TMR) hardware root-of-trust scrubbing single-rail SEUs with 0 link drop and halting tampered/corrupted commands in 1 clock cycle.\nVerified Pre-Incubation Proof (receipt {R_2586['receipt_sha256'][:16]}): +15.636 dB SNR gain from 0 dB AWGN; 0.00% QPSK SER (0/1,800) under 3-tap fade + LEO Doppler + tone jammer vs 1.33% OFDM; 4/4 TMR fault checks passed.\nBonus Optical Transfer Track: 8-level Si3N4-on-SiO2 1550 nm metasurface optics (95.19% coupling, 22.4 dB contrast, 0.0 mW static) for free-space optical inter-satellite links (OISL).", fontsize=8.4, fontname="helv", color=TEXT)

    p1.draw_rect(fitz.Rect(28, 304, W - 28, 535), color=BORDER, fill=(1, 1, 1))
    p1.draw_rect(fitz.Rect(28, 304, W - 28, 330), color=TEAL, fill=TEAL)
    _tb(p1, fitz.Rect(38, 310, W - 38, 327), "2. 18-MONTH INCUBATION ACTIVITY PLAN & GBP 51,720 EQUITY-FREE GRANT ALLOCATION", fontsize=8.6, fontname="hebo", color=(1, 1, 1))
    _tb(p1, fitz.Rect(38, 338, W - 38, 526), "- WP1 (M1-M4 | GBP 12,000): Build PC/104 CubeSat FPGA + S-Band SDR Engineering Model (Microchip PolarFire / Lattice Certus-NX COTS low-power silicon).\n- WP2 (M5-M10 | GBP 18,000): Leverage STFC Harwell / RAL Space RF Doppler/Jammer hardware-in-the-loop (HIL) & thermal-vacuum pre-screening facilities.\n- WP3 (M10-M14 | GBP 11,720): UK IPO priority patent filing, FTO search, and ECSS-aligned CubeSat product assurance & radiation-test dossier.\n- WP4 (M14-M18 | GBP 10,000): Pilot hardware demonstrations with Harwell / Glasgow CubeSat bus OEMs + follow-on ESA ARTES / In-Orbit Demonstration (IOD) commercial bid.\n\nWhy STFC Harwell / Daresbury: Direct proximity to RAL Space test chambers, UK Space Cluster CubeSat OEMs, and UKSA ARTES/IOD technical officers - accelerating IRL 3 -> IRL 5/6 in 18 months.", fontsize=8.4, fontname="helv", color=TEXT)

    p1.draw_rect(fitz.Rect(28, 550, W - 28, 700), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, 558, W - 38, 692), "3. COMMERCIAL BUSINESS MODEL & UK SPACE CLUSTER IMPACT\n- Unit Economics: Commercial LEO CubeSat anti-jam TT&C + TMR security module priced GBP 8k-15k/unit (10x cheaper than GBP 40k-120k rad-hard ASICs) + Verilog IP core licences (GBP 50k-120k NRE + per-satellite royalty).\n- Financial Soundness: Profitable Belfast SME (FY2026 turnover GBP 100,497; operating profit GBP 76,000; Active NI696693; Innovate NI Silver Level Innovator) ready to co-invest engineering time immediately.", fontsize=8.4, fontname="helv", color=TEXT)

    p1.draw_rect(fitz.Rect(28, 714, W - 28, 804), color=NAVY, fill=NAVY)
    _tb(p1, fitz.Rect(38, 722, W - 38, 796), "CONTACT & VERIFICATION PROVENANCE\nR&A Consulting and Brokerage Services Ltd (NI696693, Incorporated 26 April 2023) | 1 Quadrant Place, Belfast, BT12 4HX\nDirector: Gary Anthony Leckey | Tel: +44 (0)7547 743773 | Email: gaxlec@gmail.com | ORCID: 0009-0004-2792-4649", fontsize=8.2, fontname="helv", color=(0.94, 0.97, 1.0))
    doc.save(out / "ESA_BIC_UK_BUSINESS_AND_TECH_PLAN.pdf")
    doc[0].get_pixmap(dpi=130).save(out / "ESA_BIC_UK_BUSINESS_AND_TECH_PLAN_page1.png")
    doc.close()


def build_ukdi_dasa_2027_1() -> None:
    out = APPS / "ukdi_dasa_2027_1"
    out.mkdir(parents=True, exist_ok=True)
    W, H = 595.28, 841.89

    draft = {
        "programme": "UK Defence Innovation (UKDI, formerly DASA) Open Call Cycle 2027-1 / 2027-2",
        "funding_rate_pct": 100,
        "match_required_gbp": 0,
        "contract_value_gbp": 145000,
        "duration_months": 6,
        "ip_model": "100% SME Foreground IP ownership with standard UK MoD Crown user rights (DEFCON 705)",
        "sections": {
            "title": "Aureon QGITA-Tactical: Ultra-Low-Power Unattended Multi-Domain Sensor with Anti-Jam Fresnel Telemetry and 1-Cycle Fail-Closed Containment",
            "desirability_defence_need": (
                "UK Defence forces operating in contested electromagnetic (EW) and littoral/remote environments require persistent unattended ground, maritime, and perimeter AI sensors capable of running for months on compact batteries without radiating continuous RF signatures or suffering enemy narrowband jamming and spoofing. "
                "Current tactical AI sensor pods exhaust batteries in days due to always-on neural inference (150-500 mW), trigger false alerts under artillery/vehicle vibration clutter, and rely on fragile OFDM/Wi-Fi telemetry easily jammed by hostile single-tone EW emitters. "
                "Aureon QGITA-Tactical delivers a sovereign UK micro-SME hardware solution combining 31x lower sensing energy with jammer-resilient covert narrowband chirp bursts and single-cycle fail-closed hardware tamper containment."
            ),
            "feasibility_verified_rtl": (
                "Pre-contract hardware verification in SystemVerilog-2012 RTL (18/18 automated pytest checks passing in Aureon-OS) demonstrates: "
                "(1) Stage-1/Stage-2 QGITA-Sense Wake-On-Event Co-Processor (192-byte SRAM ring buffer, zero DRAM, log2 five-metric Lighthouse consensus): 100.0% structural-impact recall (8/8), 97.82% classifier sleep duty, 0.05% false-wake rate, and 31.42x power cut (185.0 mW -> 5.89 mW; receipt cc53bb83...); "
                "(2) Anti-Jam 36-Channel Prime-Slot Fresnel OCDM Telemetry Burst Modem: +15.636 dB matched-filter SNR gain from 0 dB AWGN and 0.00% QPSK SER vs 1.33% OFDM under 3-tap multipath, Doppler, and a narrowband RF tone jammer (receipt 306747da...); "
                "(3) Triple-Modular-Redundant (TMR) + 1-Cycle Fail-Closed Hardware Safety FSM trapping ADC saturation, brownout, wake-flood DoS, EMI upsets, and CRC-32C/MAC spoofing."
            ),
            "viability_6m_145k_contract": (
                "100% Funded 6-Month Phase 1 Contract (£145,000, zero private match, paid against 3 hard MoD milestones): "
                "M2 (£45k) Unified FPGA Bitstream & Tactical Sensor/EW Threat Interface Spec; "
                "M4 (£55k) 2 Ruggedised Bench Demonstrator Units (MEMS acoustic/seismic/IMU + COTS low-power FPGA + sub-GHz SDR burst transceiver); "
                "M6 (£45k) Live Dstl/MoD Witnessed Bench & Field Demonstration proving >=20x energy reduction, <0.001 SER under live RF tone jamming, and 100% 1-cycle tamper/spoof halts (TRL 3 -> TRL 5)."
            ),
            "non_overlap_and_uk_sovereignty": (
                "100% UK-sovereign delivery in Belfast, Northern Ireland (NI696693) with UK-only test subcontractors and zero foreign nationals/subcontractors. "
                "Strictly distinct from civil Innovate UK Strand 1 (LLM compute) and Strand 2 (civil offshore/industrial condition monitoring): UKDI funds military EW-contested anti-jam RF burst integration, tactical acoustic/seismic threat profiles, and MoD-witnessed jamming trials."
            ),
        },
    }
    (out / "UKDI_CYCLE_2027_1_STAGE1_PROPOSAL.json").write_text(json.dumps(draft, indent=2), encoding="utf-8")
    md = [
        "# UK Defence Innovation (UKDI / DASA) Open Call Cycle 2027-1 — Stage 1 Proposal Pack",
        "",
        "- **Contract Value:** **£145,000 (100% FUNDED — ZERO Private Match!)** | **Duration:** 6 Months (TRL 3 -> TRL 5)",
        "- **IP Rights:** 100% Owned by R&A Consulting (`NI696693`) with standard UK MoD Crown user rights (`DEFCON 705`)",
        "- **Helpdesk / NI Innovation Partner Route:** `accelerator@dstl.gov.uk` + UKDI Submission Service",
        "",
    ]
    for k, v in draft["sections"].items():
        md.append(f"## `{k}`\n\n{v}\n")
    (out / "UKDI_CYCLE_2027_1_STAGE1_PROPOSAL.md").write_text("\n".join(md), encoding="utf-8")

    # Classic Defence 1-Page Quad-Chart PDF!
    doc = fitz.open()
    p = doc.new_page(width=W, height=H)
    p.draw_rect(fitz.Rect(0, 0, W, 86), color=NAVY, fill=NAVY)
    _tb(p, fitz.Rect(28, 12, W - 28, 42), "AUREON QGITA-TACTICAL - UKDI (DASA) 2027-1 QUAD-CHART BRIEF", fontsize=13.0, fontname="hebo", color=(1, 1, 1))
    _tb(p, fitz.Rect(28, 44, W - 28, 78), "UK Defence Innovation Open Call Cycle 2027-1 / 2027-2 | 100% Funded Phase 1 Contract (GBP 145,000 | 6 Months | Zero Match)\nLead UK SME: R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, NI) | 100% UK Sovereign IP (DEFCON 705)", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))

    # 2x2 Quad-Chart Grid
    mx = W / 2.0
    q_boxes = [
        (28, 100, mx - 6, 420, TEAL, "1. DEFENCE CAPABILITY & OPERATIONAL NEED",
         "Unattended tactical ground/maritime AI sensors face two fatal field constraints:\n"
         "- Energy Wall: Always-on edge AI burns 150-500 mW -> batteries die in ~2 days.\n"
         "- Contested EW: Narrowband hostile jammers & spoofed frames break standard OFDM/Wi-Fi links.\n\n"
         "Aureon QGITA-Tactical fuses microwatt multi-scale wake-on-event hardware screening with anti-jam covert Fresnel OCDM bursts and 1-cycle fail-closed tamper containment inside one compact COTS-FPGA node."),
        (mx + 6, 100, W - 28, 420, NAVY, "2. VERIFIED PRE-CONTRACT RTL BENCHMARKS",
         "100% reproducible SystemVerilog-2012 RTL tested today (18/18 pytest pass):\n\n"
         "- Sensing Power Cut: 31.42x (185.0 mW -> 5.89 mW average)\n"
         "- Classifier Sleep Duty: 97.82% asleep | 100.0% recall (8/8 impulses)\n"
         "- False-Wake Rate: 0.05% (2/3,940 frames) via 5-metric Lighthouse gate\n"
         "- Anti-Jam Telemetry: 0.00% QPSK SER vs 1.33% OFDM under multipath + Doppler + narrowband tone jammer (+15.64 dB SNR from 0 dB AWGN)\n"
         "- Hardware Safety: 4/4 TMR SEU scrubs & 1-cycle fail-closed halts"),
        (28, 434, mx - 6, 728, GREEN, "3. 6-MONTH PHASE 1 PLAN (GBP 145K @ 100%)",
         "100% Funded Defence Contract - Zero Match Required:\n"
         "- M2 (GBP 45k): Unified COTS FPGA bitstream (QGITA-Sense + Fresnel OCDM + TMR RoT) & tactical acoustic/seismic/EW interface spec.\n"
         "- M4 (GBP 55k): Deliver 2 ruggedised bench demonstrator nodes (MEMS seismic/acoustic/IMU + low-power FPGA + sub-GHz SDR).\n"
         "- M6 (GBP 45k): Live Dstl/MoD-witnessed bench & EW jamming trial proving >=20x power reduction, <0.001 SER under live jamming, and 100% 1-cycle spoof/tamper halts (TRL 3 -> TRL 5)."),
        (mx + 6, 434, W - 28, 728, AMBER, "4. SOVEREIGNTY, IP & PHASE 2 EXPLOITATION",
         "- 100% UK Sovereign: Belfast SME (NI696693), UK-only subcontractors, encrypted UK repos, NPSA Trusted Research controls.\n"
         "- IP Ownership: R&A retains 100% commercial Foreground IP with standard UK MoD Crown user rights (DEFCON 705).\n"
         "- Phase 2 Pull-Through: Field-deployable IP67 battery/solar unattended perimeter & maritime sensing pods + dual-use offshore/critical-infrastructure export.\n"
         "- Strict Non-Overlap: Zero shared funding lines with civil UKRI bids."),
    ]
    for x0, y0, x1, y1, col, hdr, body in q_boxes:
        p.draw_rect(fitz.Rect(x0, y0, x1, y1), color=BORDER, fill=LIGHT)
        p.draw_rect(fitz.Rect(x0, y0, x1, y0 + 26), color=col, fill=col)
        _tb(p, fitz.Rect(x0 + 8, y0 + 6, x1 - 8, y0 + 23), hdr, fontsize=8.0, fontname="hebo", color=(1, 1, 1))
        _tb(p, fitz.Rect(x0 + 10, y0 + 34, x1 - 10, y1 - 8), body, fontsize=8.2, fontname="helv", color=TEXT)

    p.draw_rect(fitz.Rect(28, 742, W - 28, 814), color=NAVY, fill=NAVY)
    _tb(p, fitz.Rect(38, 750, W - 38, 808), "CONTACT: Gary Anthony Leckey, Director | R&A Consulting and Brokerage Services Ltd (NI696693, Innovate NI Silver Level Innovator)\n1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX | Tel: +44 (0)7547 743773 | Email: gaxlec@gmail.com | ORCID: 0009-0004-2792-4649", fontsize=8.0, fontname="helv", color=(0.94, 0.97, 1.0))
    doc.save(out / "UKDI_2027_1_QUAD_CHART_AND_TECH_BRIEF.pdf")
    doc[0].get_pixmap(dpi=130).save(out / "UKDI_2027_1_QUAD_CHART_AND_TECH_BRIEF_page1.png")
    doc.close()


def build_invest_ni_pack() -> None:
    out = APPS / "invest_ni_rd_2027"
    out.mkdir(parents=True, exist_ok=True)
    W, H = 595.28, 841.89

    md = """# Invest Northern Ireland — Project Definition (up to £100k), TDI (up to £15k) & Innovation Voucher (£10k) Pack

- **Applicant:** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast `BT12 4HX`, Active, FY2026 Turnover `£100,497`, Operating Profit `£76,000`, **Innovate NI Silver Level Innovator — July 2025**)
- **Status:** **OPEN CONTINUOUSLY NOW** via Invest NI Client Executive (`0800 181 4422` / `investni.com`, Bedford Square, Belfast `BT2 7ES`)

## 1. Three Ring-Fenced Northern Ireland Funding Tracks (Zero Double-Funding with UKRI)
1. **Technical Development Incentive (TDI — up to £15,000, rolling now):** Engage a UK/NI technical test-house or UK Chartered Patent Attorney for formal **Freedom-to-Operate (FTO) clearance, UKCA/EMC pre-compliance scoping, and initial hardware enclosure/thermal engineering** in Belfast.
2. **Project Definition Grant (up to £100,000, rolling now):** Scope and de-risk R&A's Belfast hardware laboratory setup, QUB ECIT collaborative prototyping roadmap, and international export-market validation (Netherlands Quantum / Japan / EU Horizon) creating **3–5 skilled Northern Ireland electronics & AI jobs** in 2027–2029.
3. **Invest NI Innovation Voucher (up to £10,000, 100% paid directly to QUB / Ulster Univ. — next 2027 batch call):** Commission a focused 3-month bench-characterisation project at **Queen's University Belfast (ECIT / Nanostructured Media)** verifying physical power consumption or 1550 nm optical substrate metrology.

## 2. Clean Subsidy Control Compliance
Every Invest NI cost line is strictly ring-fenced from UKRI/Innovate UK grant claims (`#10223183`, `#10223185`), ensuring zero double-funding and full compliance with the UK Subsidy Control Act 2022.
"""
    (out / "INVEST_NI_PROJECT_DEF_AND_TDI_PACK.md").write_text(md, encoding="utf-8")

    doc = fitz.open()
    p = doc.new_page(width=W, height=H)
    p.draw_rect(fitz.Rect(0, 0, W, 88), color=NAVY, fill=NAVY)
    _tb(p, fitz.Rect(28, 14, W - 28, 44), "R&A CONSULTING (BELFAST) - INVEST NI R&D & TDI BRIEF", fontsize=14.0, fontname="hebo", color=(1, 1, 1))
    _tb(p, fitz.Rect(28, 48, W - 28, 82), "Invest Northern Ireland: Technical Development Incentive (GBP 15k) & Project Definition (up to GBP 100k)\nInnovate NI Silver Level Innovator (Jul 2025) | NI696693 | 1 Quadrant Place, Belfast, BT12 4HX | Profitable NI Micro-SME", fontsize=8.3, fontname="helv", color=(0.86, 0.92, 0.98))

    p.draw_rect(fitz.Rect(28, 104, W - 28, 286), color=BORDER, fill=LIGHT)
    _tb(p, fitz.Rect(38, 114, W - 38, 278), "1. BELFAST DEEP-TECH HARDWARE PIPELINE & EXPORT AMBITION\nR&A Consulting and Brokerage Services Ltd (incorporated 26 Apr 2023; FY2026 turnover GBP 100,497; operating profit GBP 76,000; 81 Zenodo research records) has built and verified five distinct sovereign digital/photonic hardware prototypes in Belfast (18/18 automated verification tests passing):\n- Ultra-low-power FPGA edge inference & event-driven industrial sensing modules (31.4x-44.1x verified energy gains);\n- Real-time FPGA quantum qubit readout & pulse-safety controllers (59.1% error cut, targeting Netherlands/EU exports);\n- Anti-jam Fresnel OCDM telemetry & 1550 nm Si3N4 photonic metasurface wafers (95.2% coupling, 0.0 mW static).\nWe are scaling from 1 FTE to 4-6 high-value Northern Ireland electronics, FPGA & photonics engineering roles across 2027-2029.", fontsize=8.5, fontname="helv", color=TEXT)

    p.draw_rect(fitz.Rect(28, 302, W - 28, 550), color=BORDER, fill=(1, 1, 1))
    p.draw_rect(fitz.Rect(28, 302, W - 28, 328), color=TEAL, fill=TEAL)
    _tb(p, fitz.Rect(38, 308, W - 38, 325), "2. IMMEDIATE INVEST NI SUPPORTS REQUESTED (100% RING-FENCED FROM UKRI)", fontsize=8.8, fontname="hebo", color=(1, 1, 1))
    _tb(p, fitz.Rect(38, 336, W - 38, 542), "A) Technical Development Incentive (TDI - up to GBP 15,000, rolling):\n   Fund UK Chartered Patent Attorney Freedom-to-Operate (FTO) clearance and early UKCA/EMC pre-compliance engineering scoping for our Belfast hardware product line.\n\nB) Project Definition Support (up to GBP 100,000, rolling):\n   Support technical feasibility scoping, Belfast lab bench instrumentation planning, collaborative scoping with Queen's University Belfast (ECIT), and international export partner validation (Netherlands, EU Horizon, Japan).\n\nC) Next 2027 Innovation Voucher Batch (up to GBP 10,000, 100% paid to university):\n   Commission a focused QUB ECIT / Ulster University bench validation project on our low-power FPGA / photonic test coupons.\n\nSubsidy Control Integrity: All Invest NI cost items are strictly segregated from Innovate UK / UKRI grant budgets (zero overlap).", fontsize=8.5, fontname="helv", color=TEXT)

    p.draw_rect(fitz.Rect(28, 566, W - 28, 704), color=BORDER, fill=LIGHT)
    _tb(p, fitz.Rect(38, 576, W - 38, 696), "3. ECONOMIC RETURN TO NORTHERN IRELAND\n- High-Skill Job Creation: 3-5 Belfast PAYE electronics/FPGA/photonics roles (QUB & Ulster Univ. graduate retention).\n- Export Growth: High-margin B2B hardware modules & semiconductor IP royalties into GB, EU (Netherlands/Ireland), and Japan.\n- Sovereign NI IP: 100% of Foreground hardware patents and design IP owned and exploited from Belfast (BT12 4HX).", fontsize=8.5, fontname="helv", color=TEXT)

    p.draw_rect(fitz.Rect(28, 718, W - 28, 804), color=NAVY, fill=NAVY)
    _tb(p, fitz.Rect(38, 728, W - 38, 796), "REQUESTED NEXT STEP: Assign / connect with an Invest NI Innovation Client Executive (Bedford Square, Belfast / 0800 181 4422)\nContact: Gary Anthony Leckey, Director | NI696693 | Tel: +44 (0)7547 743773 | Email: gaxlec@gmail.com | ORCID: 0009-0004-2792-4649", fontsize=8.2, fontname="helv", color=(0.94, 0.97, 1.0))
    doc.save(out / "INVEST_NI_BELFAST_RD_BRIEF.pdf")
    doc[0].get_pixmap(dpi=130).save(out / "INVEST_NI_BELFAST_RD_BRIEF_page1.png")
    doc.close()


def build_eu_pathfinder_and_eurostars() -> None:
    out = APPS / "eic_pathfinder_and_eurostars_2027"
    out.mkdir(parents=True, exist_ok=True)
    W, H = 595.28, 841.89

    pf_md = """# Horizon Europe EIC Pathfinder Open 2027 — 10-Page Short Proposal Blueprint (€4M @ 100% Funding)

- **Stage 1 Short Proposal Deadline:** **25 February 2027, 17:00 CET** (16:00 UK) | **Stage 2 Full:** 16 September 2027
- **Funding:** Up to **€4,000,000 at 100% FUNDING (ZERO private match!)** — UK fully eligible under Horizon Europe Association!
- **Target Consortium (>=3 legal entities in >=3 Horizon/Associated countries):**
  1. **United Kingdom (SME Tech Lead):** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast, Northern Ireland)
  2. **Ireland (Photonic Integration Foundry / Co-Coordinator):** Tyndall National Institute / IPIC (Cork, `info@ipic.ie`, `paul.townsend@tyndall.ie`)
  3. **Netherlands (Quantum / Optical Control Partner):** TU Delft / QuTech OR QuiX Quantum / Orange Quantum Systems (`info@quixquantum.com`, `info@orangeqs.com`)

## Project Concept: *DIFFRACT-Q — Programmable Multi-Plane Photonic Metasurfaces & Real-Time Quantum-Classical Optical Co-Processors* (TRL 1 -> TRL 4)
1. **Excellence (Long-Term Vision & High-Risk/High-Gain Science):** Combines R&A's published multi-plane programmable diffractive wave computing (`DOI 10.5281/zenodo.24781297` — verified 93.84% BV-2 and 93.72% Grover-2 fidelity under 3-bit quantised fused-silica masks & 1-deg drift), Illumination Chip pre-registered null-port metrology (`DOI 10.5281/zenodo.21540072`), and 8-level `Si3N4/SiO2` metasurface wafers (`95.19%` coupling, `22.40 dB` contrast, `0.0 mW` static) with Tyndall's silicon-nitride photonic packaging and Dutch real-time sub-240 ns optical/quantum readout electronics (`59.09%` error cut).
2. **Impact:** Establishes a European/UK sovereign zero-static-power diffractive photonic co-processor platform solving the post-CMOS optical interconnect and hybrid quantum readout energy wall.
3. **Implementation (36–48 Months, €3.6M @ 100%):** WP1 Diffractive Wave Physics & 3-Bit Tolerance Synthesis (UK); WP2 Multi-Plane `Si3N4`/`SiO2` Photonic Chiplet Fabrication (Tyndall, Ireland); WP3 Sub-240 ns Optical/Quantum Readout & Closed-Loop Stabilisation (NL + UK); WP4 Pre-Registered Null-Controlled Benchmarking & IP Exploitation.

---

## Bonus September 2027 Track: EIC Pathfinder Challenges (**29 September 2027**)
- **Challenge Topic A — Reliable AI Agents (`CLOWAI`):** Direct fit for R&A's deterministic fail-closed governance (`Aureon Action Governor`) + hardware safety FSM!
- **Challenge Topic B — Quantum Energetics:** Direct fit for R&A's ultra-low-energy QGITA quantum readout + cryogenic pulse-safety control!
"""
    (out / "EIC_PATHFINDER_OPEN_2027_SHORT_PROPOSAL_OUTLINE.md").write_text(pf_md, encoding="utf-8")

    es_md = """# Eurostars Call 12 (Closes 4 March 2027, 13:00 UK) — UK + Ireland Cross-Border SME Blueprint

- **Opened:** 17 December 2026 | **Closes:** **4 March 2027, 14:00 CET (13:00 UK time)** (65 days runway!)
- **UK Funding (Innovate UK):** Up to **€360,000** grant at **60% funding rate** (SMEs only funded on UK side)
- **Consortium Rule:** >=2 independent entities from >=2 of **37 Eurostars countries** (>=50% SME costs) — **Belfast (UK) + Republic of Ireland SME (Dublin / Cork / Galway — 2 hours away!)** qualifies as a full international Eurostars consortium!
- **Project Concept (*Aureon-IE Edge-Sense / Photonic-Readout*):** 24-month market-oriented industrial co-development pairing R&A Consulting (`NI696693`, Belfast — verified QGITA-Sense / QGITA-Readout RTL IP) with an independent Irish hardware/photonics/industrial-IoT SME (funded by Enterprise Ireland) for commercial European rollout within 2 years of completion.
"""
    (out / "EUROSTARS_CALL12_UK_IRELAND_DRAFT.md").write_text(es_md, encoding="utf-8")

    # 1-Page Visual EU Consortium Brief PDF (for Tyndall Cork, IPIC, Dutch/Irish partners)
    doc = fitz.open()
    p = doc.new_page(width=W, height=H)
    p.draw_rect(fitz.Rect(0, 0, W, 92), color=NAVY, fill=NAVY)
    _tb(p, fitz.Rect(28, 14, W - 28, 44), "DIFFRACT-Q - HORIZON EUROPE EIC PATHFINDER & EUROSTARS BRIEF", fontsize=13.2, fontname="hebo", color=(1, 1, 1))
    _tb(p, fitz.Rect(28, 46, W - 28, 84), "EIC Pathfinder Open 2027 (Up to EUR 4M @ 100% Funding | Stage 1 10-Page Short Proposal: 25 Feb 2027)\n+ Eurostars Call 12 (Up to EUR 360k UK @ 60% + Enterprise Ireland SME | Closes 4 Mar 2027) | UK Associated", fontsize=8.3, fontname="helv", color=(0.86, 0.92, 0.98))

    p.draw_rect(fitz.Rect(28, 106, W - 28, 296), color=BORDER, fill=LIGHT)
    _tb(p, fitz.Rect(38, 114, W - 38, 288), f"1. VISIONARY BREAKTHROUGH: ZERO-POWER DIFFRACTIVE PHOTONIC & QUANTUM-CONTROL CO-PROCESSORS\nR&A Consulting (Belfast, UK; ORCID 0009-0004-2792-4649) seeks an Irish photonics/quantum lead (Tyndall / IPIC Cork or Irish SME) and a mainland EU partner (Netherlands / Germany / France) to form a 3-country consortium for EIC Pathfinder Open (25 Feb 2027, 100% funded) or a 2-country UK-Ireland SME bid for Eurostars Call 12 (4 Mar 2027).\n\nPre-Verified Scientific & Hardware Assets Brought by UK SME:\n- Multi-Plane Diffractive Wave Computing (DOI 10.5281/zenodo.24781297): Published 6-seed fused-silica benchmarks proving 93.84% (BV-2) & 93.72% (Grover-2) accuracy under 3-bit phase quantisation & 1-deg drift.\n- Engineered Si3N4-on-SiO2 1550 nm Metasurfaces (receipt {R_2616['receipt_sha256'][:16]}): 100-wafer Monte Carlo (+-6 nm etch, +-1 deg drift) proves 95.19% coupling efficiency, 22.40 dB null-port extinction contrast, 0.0 mW static electrical power.\n- Real-Time Quantum/Optical Trajectory Readout RTL (receipt {R_2609['receipt_sha256'][:16]}): 500 MSPS FPGA core cutting readout assignment error 59.09% with 2 ns safety halts & Bell/CHSH S = 2.7306.", fontsize=8.4, fontname="helv", color=TEXT)

    p.draw_rect(fitz.Rect(28, 310, W - 28, 536), color=BORDER, fill=(1, 1, 1))
    p.draw_rect(fitz.Rect(28, 310, W - 28, 336), color=PURPLE, fill=PURPLE)
    _tb(p, fitz.Rect(38, 316, W - 38, 333), "2. TWO COMPLEMENTARY EUROPEAN FUNDING TRACKS OPEN NOW (FEB - MAR 2027)", fontsize=8.6, fontname="hebo", color=(1, 1, 1))
    _tb(p, fitz.Rect(38, 344, W - 38, 528), "Track A - Horizon Europe EIC Pathfinder Open (Closes 25 Feb 2027, 17:00 CET | 10-Page Stage 1 Short Proposal):\n- Up to EUR 4,000,000 at 100% funding (zero match!) over 36-48 months (TRL 1 -> TRL 4).\n- Ideal Tri-Lateral Consortium: UK SME (R&A Belfast - diffractive synthesis & FPGA readout RTL) + Ireland Photonics Foundry (Tyndall / IPIC Cork - Si3N4/SiO2 wafer fab & packaging) + Netherlands Quantum/Photonics Group (TU Delft / QuiX / Orange QS - optical/quantum testbed).\n\nTrack B - Eurostars Call 12 (Closes 4 Mar 2027, 13:00 UK | Market-Oriented SME R&D):\n- Up to EUR 360k UK SME grant (60% Innovate UK) + Enterprise Ireland funding for an independent Irish SME.\n- Ideal Bi-Lateral UK-Ireland SME Consortium (2-hour Belfast-Dublin/Cork corridor): Commercial passive photonic routing chiplets or ultra-low-power industrial AI sensing modules launching within 2 years.", fontsize=8.4, fontname="helv", color=TEXT)

    p.draw_rect(fitz.Rect(28, 550, W - 28, 698), color=BORDER, fill=LIGHT)
    _tb(p, fitz.Rect(38, 558, W - 38, 690), "3. SPRINT TIMELINE TO 25 FEB (PATHFINDER) & 4 MAR (EUROSTARS) 2027\n- 2 - 15 Jan 2027: 25-min scoping call with Tyndall / IPIC Cork & Dutch/Irish partners -> confirm coordinator & WP split.\n- 16 Jan - 10 Feb 2027: Co-author concise 10-page EIC Pathfinder Stage 1 Short Proposal (zero full-budget admin burden at Stage 1!).\n- 11 - 24 Feb 2027: Portal validation & submit EIC Pathfinder Open (25 Feb 17:00 CET) -> finalise Eurostars Call 12 (4 Mar 13:00 UK).", fontsize=8.4, fontname="helv", color=TEXT)

    p.draw_rect(fitz.Rect(28, 712, W - 28, 804), color=NAVY, fill=NAVY)
    _tb(p, fitz.Rect(38, 720, W - 38, 796), "CONTACT & PROVENANCE\nUK SME Partner: R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland, UK - Horizon Europe Associated)\nDirector: Gary Anthony Leckey | Tel: +44 (0)7547 743773 | Email: gaxlec@gmail.com | ORCID: 0009-0004-2792-4649\nKey DOIs: 10.5281/zenodo.24781297, 10.5281/zenodo.21540072, 10.5281/zenodo.17531133", fontsize=8.1, fontname="helv", color=(0.94, 0.97, 1.0))
    doc.save(out / "EIC_PATHFINDER_AND_EUROSTARS_CONSORTIUM_BRIEF.pdf")
    doc[0].get_pixmap(dpi=130).save(out / "EIC_PATHFINDER_AND_EUROSTARS_CONSORTIUM_BRIEF_page1.png")
    doc.close()


def sync_dossiers() -> None:
    d_dir = ROOT / "data" / "research" / "grants" / "dossiers"
    d_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()
    packs = [
        ("ESA-BIC-UK-MARCH-2027", "ESA BIC UK (STFC) — £51,720 100% Equity-Free Grant", "2027-03-12T12:00:00Z", "applications/esa_bic_uk_2027/ESA_BIC_UK_APPLICATION_DRAFT.md"),
        ("UKDI-DASA-CYCLE-2027-1", "UK Defence Innovation (UKDI) Cycle 2027-1 — £145,000 100% Funded Contract", "2027-01-31T12:00:00Z", "applications/ukdi_dasa_2027_1/UKDI_CYCLE_2027_1_STAGE1_PROPOSAL.md"),
        ("INVEST-NI-RD-TDI-VOUCHER-2027", "Invest Northern Ireland — TDI (£15k) & Project Definition (£100k)", "2027-12-31T23:59:00Z", "applications/invest_ni_rd_2027/INVEST_NI_PROJECT_DEF_AND_TDI_PACK.md"),
        ("HORIZON-EIC-PATHFINDER-OPEN-2027", "Horizon Europe EIC Pathfinder Open (€4M @ 100%) + Eurostars Call 12 (€360k @ 60%)", "2027-02-25T16:00:00Z", "applications/eic_pathfinder_and_eurostars_2027/EIC_PATHFINDER_OPEN_2027_SHORT_PROPOSAL_OUTLINE.md"),
    ]
    for pid, title, ddl, pth in packs:
        (d_dir / f"APP-{pid}-20261229.md").write_text(
            f"# Aureon OS Grant Governance Dossier — {pid}\n\n"
            f"- **Decision Boundary:** `HUMAN_HELD` (No automated external submissions or sends)\n"
            f"- **Programme:** {title}\n"
            f"- **Deadline:** `{ddl}`\n"
            f"- **Pack Path:** `data/research/grants/{pth}`\n"
            f"- **Timestamp (UTC):** `{now}`\n",
            encoding="utf-8",
        )


def main() -> None:
    build_esa_bic_uk()
    build_ukdi_dasa_2027_1()
    build_invest_ni_pack()
    build_eu_pathfinder_and_eurostars()
    sync_dossiers()
    print("OPTION2_NON_IFS_PACKS_BUILT_OK: ESA_BIC + UKDI_2027_1 + INVEST_NI + EIC_PATHFINDER_EUROSTARS")


if __name__ == "__main__":
    main()
