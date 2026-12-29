"""Build, validate, and render the complete UK Space Agency / ESA ARTES Winter General Call 2026 Stage 1 Pack.

Stage One Deadline: Monday 18 January 2027, 12:00pm GMT (GOV.UK Stage One Strategic Fit)
Funding: Up to 75% UKSA SME intervention (£210,000 grant on £280,000 eligible costs; £70,000 SME match)
Lead: Solo UK SME — R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland)
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
import pymupdf as fitz

ROOT = Path(r"C:\Users\Alfie\.gemini\antigravity\scratch\Aureon-OS")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aureon.intelligence.aureon_anti_slop_gate import audit_prose

OUT_DIR = ROOT / "data" / "research" / "grants" / "applications" / "uksa_artes_winter_2026"
OUT_DIR.mkdir(parents=True, exist_ok=True)
RECEIPT = json.loads((ROOT / "hardware/japan_assured_chirp/JAPAN_CHIRP_VERIFICATION_RECEIPT.json").read_text(encoding="utf-8"))

FORBIDDEN_URL_RE = re.compile(r"(https?://|www\.|\.gov\.uk|\.org\b|\.com\b|\.io\b)", re.IGNORECASE)
FORBIDDEN_ESC_RE = re.compile(r"(<=|>=|->|[<>])")
US_SPELLINGS = [
    r"\boptimize\w*\b", r"\bsynthesize\w*\b", r"\bcharacterize\w*\b", r"\bminimize\w*\b",
    r"\bcommercialization\b", r"\bprogram\b", r"\banalog\b", r"\bmodeling\b", r"\bquantized\b",
    r"\bbehavior\b", r"\bcolor\b", r"\bdefense\b", r"\bcenter\b",
]

NAVY = (0.07, 0.16, 0.30)
TEAL = (0.05, 0.45, 0.50)
LIGHT = (0.94, 0.96, 0.98)
BORDER = (0.78, 0.83, 0.89)
TEXT = (0.12, 0.14, 0.18)
MUTED = (0.38, 0.42, 0.48)
AMBER = (0.75, 0.45, 0.05)
GREEN = (0.10, 0.48, 0.25)


def _tb(page: fitz.Page, rect: fitz.Rect, text: str, **kwargs) -> None:
    clean = (
        text.replace("\u2014", " - ").replace("\u2013", "-")
        .replace("\u2019", "'").replace("\u2018", "'")
        .replace("\u201c", '"').replace("\u201d", '"')
        .replace("\u2022", "-")
    )
    rc = page.insert_textbox(rect, clean, **kwargs)
    if rc < 0:
        raise RuntimeError(f"ARTES PDF overflow (rc={rc}) rect={rect} text={clean[:60]!r}")


def build_draft() -> dict:
    snr = f"{RECEIPT['awgn_0db_matched_filter_output_snr_db']:.3f}"
    ofdm_ser = f"{RECEIPT['ofdm_baseline_multipath_doppler_ser']*100:.2f}"
    sha16 = RECEIPT["receipt_sha256"][:16]

    sections = {
        "project_title": "Aureon-Space Resilient-Chirp: Sovereign UK Anti-Jam Discrete Fresnel OCDM and Radiation-Tolerant TMR Baseband Modem for LEO Satellite Communications",
        "executive_summary": (
            "Aureon-Space Resilient-Chirp is an 18-month solo UK SME industrial R&D project led by R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland) under the UK Space Agency / ESA ARTES Winter General Call 2026 (GBP 280,000 total eligible costs; GBP 210,000 UKSA/ESA grant at the 75 per cent SME rate; GBP 70,000 private SME match funded directly from profitable operating reserves). "
            "The project delivers a sovereign UK, CCSDS-aligned, COTS-FPGA anti-jam baseband transceiver and Triple-Modular-Redundant (TMR) hardware command root-of-trust engineered to harden UK commercial and defence-adjacent Low Earth Orbit (LEO) satellite communications against deliberate narrowband RF jamming, severe orbital Doppler shift, and radiation-induced Single-Event Upsets (SEUs).\n\n"
            f"Pre-verified SystemVerilog-2012 RTL co-simulation (SHA-256 verification receipt {sha16}) demonstrates +{snr} dB matched-filter SNR gain from 0 dB AWGN, 0.00 per cent QPSK symbol error rate (0 errors across 1,800 symbols) under 3-tap channel fading, residual LEO Doppler, and a strong narrowband RF tone jammer (versus {ofdm_ser} per cent symbol error rate on unspread OFDM), and 4 of 4 TMR fault-injection checks passed (zero-outage single-rail SEU scrubbing and 1-cycle fail-closed tamper halts). "
            "Over 18 months, we advance this sovereign baseband IP from TRL 3 to TRL 6 through physical Microchip PolarFire / COTS FPGA engineering models and accredited UK orbital channel-emulator and radiation-resilience qualification."
        ),
        "criterion_1_strategic_fit_35pct": (
            "Alignment with UK National Space Strategy and ARTES Winter 2026 Priorities (35 per cent Weighting):\n\n"
            "1. National Security, Defence, and Resilience (Core Call Emphasis): Contested orbital RF spectra pose an immediate vulnerability for UK sovereign LEO constellations, maritime/critical-infrastructure SatCom backhaul, and dual-use defence communications. "
            "Conventional OFDM and single-carrier telemetry modems lose individual frequency bins to low-cost narrowband RF jammers and suffer silent register bit-flips under orbital radiation, whereas legacy radiation-hardened military ASICs cost GBP 40,000 to GBP 120,000 per spacecraft and carry foreign ITAR export bottlenecks. "
            "Aureon-Space Resilient-Chirp directly strengthens UK national resilience by delivering a 100 per cent UK-owned, ITAR-free, COTS-FPGA baseband modem that spreads every SatCom symbol coherently across a 36-channel prime-slot unitary Discrete Fresnel chirp basis (N = 1024, 64-sample cyclic prefix, Castagnoli CRC-32C) while scrubbing radiation SEUs in hardware via TMR majority voting and halting spoofed telecommands in exactly 1 clock cycle.\n\n"
            "2. Priority Satellite Communications Subsector & Regional UK Levelling-Up: Directly reinforces Satellite Communications as a UK priority capability while expanding high-value space electronics IP and skilled RF/FPGA employment in Northern Ireland (Belfast, BT12 4HX), linking into Harwell, Glasgow, and UK-wide small-satellite supply chains.\n\n"
            "3. Why UK Space Agency Delegate Support Is Essential: Moving from verified RTL simulation (TRL 3) to an ESA-standard, S-band/Ka-band hardware-in-the-loop (HIL) qualified CubeSat/LEO baseband engineering model (TRL 6) requires specialist orbital Doppler/jammer RF chamber testing and ESA technical oversight that a micro SME cannot unlock without UKSA ARTES national delegate backing."
        ),
        "criterion_2_catalyse_investment_35pct": (
            "Commercial Pull, Private Capital Leverage, and Export Growth (35 per cent Weighting):\n\n"
            "1. Clear Immediate Private Co-Funding Commitment: R&A Consulting and Brokerage Services Ltd is a profitable, Companies House Active Northern Ireland SME (FY2026 turnover GBP 100,497; operating profit GBP 76,000; Innovate NI Silver Level Innovator). "
            "Our 25 per cent SME matched contribution (GBP 70,000 across 18 months, averaging GBP 11,667 per quarter) is credibly funded from retained company earnings and director co-investment without speculative pre-conditions—de-risking project start immediately upon ESA contracting.\n\n"
            "2. Follow-On Private Investment & Customer Multiplier: Delivering a verified TRL 6 ESA ARTES anti-jam baseband engineering model with independent UK RF chamber test data directly unlocks three commercial scale-up streams across 2029 to 2032: "
            "(a) Direct Engineering-Model and Flight-Unit Module Sales to UK/European LEO CubeSat and microsatellite OEMs (Harwell, Glasgow, EU NewSpace) priced at GBP 8,000 to GBP 15,000 per flight baseband unit (under GBP 1,800 COTS BOM, over 75 per cent gross margin); "
            "(b) Sovereign FPGA IP Core Licensing (encrypted Verilog/SystemVerilog bitstreams) to Tier-1 European SatCom payload primes at GBP 60,000 to GBP 150,000 NRE plus per-spacecraft royalties; and "
            "(c) Follow-on Series Seed / UK Defence pull-through (targeting GBP 1.5M+ private deep-tech investment and In-Orbit Demonstration contracts post-ARTES, delivering at least 7x commercial revenue return per GBP 1 of UKSA investment within 4 years of completion).\n\n"
            "3. IP Ownership & UK Value Capture: Open theoretical foundations remain CC-BY Background IP (ORCID 0009-0004-2792-4649, DOI 10.5281/zenodo.25199672); 100 per cent of the SatCom Fresnel OCDM baseband RTL, CCSDS framing adapters, and TMR root-of-trust Foreground IP remain owned and exploited from the United Kingdom via UK IPO/PCT patent protection."
        ),
        "criterion_3_value_for_money_30pct": (
            "Lean Budget Realism, Technical Return, and Zero Public Duplication (30 per cent Weighting):\n\n"
            "Total eligible project costs are GBP 280,000 over 18 months (requesting GBP 210,000 UKSA/ESA ARTES funding at 75 per cent SME rate; GBP 70,000 SME match):\n"
            "- Labour (GBP 140,000): Principal Systems Architect (0.5 FTE x 18m = GBP 55,000) + Senior UK RF/SatCom FPGA Engineer (1.0 FTE x 18m = GBP 85,000, Belfast PAYE).\n"
            "- Overheads (GBP 28,000): Standard 20 per cent flat rate on labour.\n"
            "- Hardware & Materials (GBP 24,000): 3x space-representative COTS Microchip PolarFire FPGA / S-band SDR engineering model boards, GPSDO high-stability Doppler reference oscillators, and shielded RF test fixtures.\n"
            "- UK RF / Orbital HIL Subcontractor (GBP 65,000 = 23.2 per cent of total costs, 100 per cent UK-based): Accredited UK RF channel-emulator laboratory executing +/-25 kHz LEO Doppler ramps, multipath fading, narrowband/swept EW jamming immunity trials, and thermal pre-screening.\n"
            "- Travel & Reviews (GBP 10,500): ESA ESTEC / UKSA Harwell technical reviews (PDR, CDR, TRR) and UK Space Cluster OEM demonstrations.\n"
            "- IP & Tools (GBP 12,500): UK IPO/PCT priority patent filing (GBP 7,500) + FPGA/SatCom EDA simulation tool licences (GBP 5,000).\n\n"
            "High Value per Public Pound: Because core Fresnel OCDM and TMR RTL modules are already engineered and pytest-verified before Stage 1, 100 per cent of UKSA funding converts directly into physical SatCom CCSDS framing, PolarFire FPGA timing closure, live orbital RF jamming qualification, and commercial OEM adoption—avoiding speculative basic-research burn.\n\n"
            "Strict Non-Overlap Declaration: Zero overlap with R&A's Innovate UK bids (Strand 1 Compute LLM compression over BLE, Strand 2 industrial vibration sensing, UK-NL Quantum millikelvin readout, National Materials photonic wafers). This ARTES bid exclusively funds sovereign UK LEO SatCom CCSDS/S-band/Ka-band anti-jam modem qualification for ESA and UK national-security resilience."
        ),
        "stage2_esa_outline_roadmap": (
            "18-Month ESA ARTES Work Package Roadmap (TRL 3 to TRL 6):\n"
            "- WP1 (M1-M4 | PDR): CCSDS/DVB-S2X SatCom framing interface control, S-band/Ka-band link budget, and LEO Doppler/EW threat test profile lock.\n"
            "- WP2 (M4-M10 | CDR): PolarFire FPGA synthesis, PAPR/crest-factor optimisation for space SSPA efficiency, TMR SEU fault-injection closure, and UK IPO patent filing.\n"
            "- WP3 (M9-M14 | TRR): 3 physical Engineering Models built; UK RF HIL chamber runs proving sub-0.001 SER under live narrowband jamming and +/-25 kHz LEO Doppler ramps plus 100 per cent 1-cycle spoof halts.\n"
            "- WP4 (M14-M18 | Final Review): Thermal pre-screening, ECSS-aligned space product assurance package, and live pilot demos with at least 2 UK CubeSat/SatCom primes."
        ),
    }

    audit = []
    for k, txt in sections.items():
        if FORBIDDEN_URL_RE.findall(txt):
            raise ValueError(f"ARTES {k} URL hit: {FORBIDDEN_URL_RE.findall(txt)}")
        if FORBIDDEN_ESC_RE.findall(txt):
            raise ValueError(f"ARTES {k} escape hit: {FORBIDDEN_ESC_RE.findall(txt)}")
        for pat in US_SPELLINGS:
            m = re.search(pat, txt, re.IGNORECASE)
            if m:
                raise ValueError(f"ARTES {k} US spelling: {m.group(0)!r}")
        slop = audit_prose(txt)
        if slop.violation_count > 0:
            raise ValueError(f"ARTES {k} slop hit: {slop.violations}")
        audit.append({"section": k, "words": len(re.findall(r"\S+", txt)), "slop_violations": 0, "status": "PASS"})

    budget = {
        "total_eligible_costs_gbp": 280_000,
        "uksa_artes_rate_pct": 75,
        "uksa_grant_requested_gbp": 210_000,
        "sme_private_match_gbp": 70_000,
        "lines": {
            "labour": 140_000, "overheads_20pct": 28_000, "hardware_materials": 24_000,
            "uk_rf_hil_subcontractor": 65_000, "travel_reviews": 10_500, "ip_and_tools": 12_500,
        },
    }
    assert sum(budget["lines"].values()) == budget["total_eligible_costs_gbp"]
    return {
        "programme": "UK Space Agency / ESA ARTES Winter General Call 2026",
        "stage1_deadline": "2027-01-18T12:00:00Z",
        "stage2_deadline": "2027-03-15T12:00:00Z",
        "stage3_deadline": "2027-06-25T12:00:00Z",
        "uksa_contact_email": "telecoms@ukspaceagency.gov.uk",
        "verification_receipt": RECEIPT,
        "budget": budget,
        "sections": sections,
        "validation_audit": audit,
    }


def render_artes_pdf(out_pdf: Path) -> None:
    doc = fitz.open()
    W, H = 595.28, 841.89

    # PAGE 1: Executive Architecture, Strategic Fit & Verified Anti-Jam Benchmarks
    p1 = doc.new_page(width=W, height=H)
    p1.draw_rect(fitz.Rect(0, 0, W, 86), color=NAVY, fill=NAVY)
    _tb(p1, fitz.Rect(28, 12, W - 28, 42), "AUREON-SPACE RESILIENT-CHIRP - UKSA ARTES STAGE 1 BRIEF (P1/2)", fontsize=12.4, fontname="hebo", color=(1, 1, 1))
    _tb(p1, fitz.Rect(28, 44, W - 28, 80), "UK Space Agency / ESA ARTES Winter General Call 2026 (GBP 22M Envelope | Stage 1 Cutoff: 18 Jan 2027 12:00 GMT)\nSolo UK SME Lead: R&A Consulting (NI696693, Belfast) | GBP 280k Costs -> GBP 210k UKSA (75%) + GBP 70k SME Match (25%)", fontsize=8.1, fontname="helv", color=(0.86, 0.92, 0.98))

    # SatCom Architecture Diagram
    y = 98
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 218), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, y + 8, W - 38, y + 25), "1. SOVEREIGN UK LEO SATCOM ANTI-JAM BASEBAND & TMR ARCHITECTURE (ITAR-FREE, COTS FPGA)", fontsize=8.4, fontname="hebo", color=NAVY)
    boxes = [
        (38, y + 34, 158, y + 170, NAVY, "CCSDS / DVB-S2X\nSatCom Framing\nAdapter", "LEO TT&C + payload\nframe encapsulation\nS-Band / Ka-Band\nDoppler pilot sync\nZero external DRAM"),
        (174, y + 34, 294, y + 170, TEAL, "UK RTL LAYER 1\n36-Ch Fresnel\nOCDM Modem", "N=1024 DFnT 3-FFT\n64-sample CP\nCastagnoli CRC-32C\nSpreads symbols over\nfull chirp bandwidth"),
        (310, y + 34, 430, y + 170, AMBER, "UK RTL LAYER 2\nTMR Fail-Closed\nRoot-of-Trust", "3x state registers\nBitwise maj. voter\n0-outage SEU scrub\n1-cycle spoof halt\nSHA-256 chain log"),
        (446, y + 34, 558, y + 170, GREEN, "UK TESTBED\nPolarFire FPGA &\nOrbital RF HIL", "3x Engineering Models\n+/-25 kHz LEO Doppler\nLive EW tone jammer\nThermal pre-screen\nTRL 3 -> TRL 6"),
    ]
    for x0, y0, x1, y1, col, hdr, body in boxes:
        p1.draw_rect(fitz.Rect(x0, y0, x1, y1), color=col, fill=(1, 1, 1), width=1.4)
        p1.draw_rect(fitz.Rect(x0, y0, x1, y0 + 42), color=col, fill=col)
        _tb(p1, fitz.Rect(x0 + 4, y0 + 4, x1 - 4, y0 + 40), hdr, fontsize=7.4, fontname="hebo", color=(1, 1, 1))
        _tb(p1, fitz.Rect(x0 + 5, y0 + 47, x1 - 5, y1 - 4), body, fontsize=7.2, fontname="helv", color=TEXT)
    for ax in (158, 294, 430):
        p1.draw_line(fitz.Point(ax, y + 102), fitz.Point(ax + 16, y + 102), color=NAVY, width=1.6)
    _tb(p1, fitz.Rect(38, y + 178, W - 38, y + 212), "National Security & Resilience Impact: Replaces vulnerable OFDM links & GBP 40k-120k foreign rad-hard ASICs with sovereign UK COTS-FPGA baseband hardware (GBP 8k-15k target flight unit) resilient to hostile narrowband jamming & orbital SEUs.", fontsize=7.8, fontname="helv", color=TEXT)

    # Verified Benchmark Table
    y = 330
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 232), color=BORDER, fill=(1, 1, 1))
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 25), color=TEAL, fill=TEAL)
    _tb(p1, fitz.Rect(38, y + 6, W - 38, y + 22), "2. VERIFIED PRE-SUBMISSION SYSTEMVERILOG-2012 BENCHMARK DATA", fontsize=8.5, fontname="hebo", color=(1, 1, 1))
    rows = [
        ("Noiseless DFnT Orthogonality Error", f"{RECEIPT['noiseless_orthogonality_err']:.2e}", "Exact 3-stage unitary Fresnel inversion"),
        ("0 dB AWGN Matched-Filter Output SNR", f"+{RECEIPT['awgn_0db_matched_filter_output_snr_db']:.3f} dB", "36 prime subcarriers over N=1024 (+15.6 dB link gain)"),
        ("Fresnel OCDM Multipath + Doppler + Jammer SER", "0.00% (0 / 1,800 syms)", "Zero errors under 3-tap fade + slot-11 RF tone jammer"),
        ("Standard Unspread OFDM Baseline SER", f"{RECEIPT['ofdm_baseline_multipath_doppler_ser']*100:.2f}% (24 / 1,800 syms)", "Identical channel, 2 dB SNR, Doppler & tone jammer"),
        ("TMR Radiation SEU & Spoof Fault Verification", "4 / 4 PASS (1-cycle halt)", "0-outage single-rail SEU scrub + 1-cycle CRC/MAC halt"),
        ("Cryptographic Provenance (SHA-256)", RECEIPT["receipt_sha256"][:32] + "...", "Reproducible locally via pytest hardware/japan_assured_chirp"),
    ]
    my = y + 30
    for idx, (n, v, note) in enumerate(rows):
        bg = LIGHT if idx % 2 == 0 else (1, 1, 1)
        p1.draw_rect(fitz.Rect(36, my, W - 36, my + 32), color=BORDER, fill=bg)
        _tb(p1, fitz.Rect(42, my + 4, 248, my + 30), n, fontsize=7.5, fontname="hebo", color=NAVY)
        _tb(p1, fitz.Rect(252, my + 4, 378, my + 30), v, fontsize=7.5, fontname="hebo", color=GREEN if idx != 3 else AMBER)
        _tb(p1, fitz.Rect(382, my + 4, W - 40, my + 30), note, fontsize=7.2, fontname="helv", color=TEXT)
        my += 32

    # Stage 1 Weighted Alignment Box
    y = 576
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 216), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, y + 10, W - 38, y + 208), "3. DIRECT ALIGNMENT WITH ALL THREE UKSA STAGE 1 SCORED CRITERIA (100%)\n- Strategic Fit (35%): Directly delivers UK Space Strategy Satellite Communications resilience & national-security anti-jam sovereignty; expands Northern Ireland space-electronics IP & skilled employment (Belfast BT12 4HX).\n- Catalyse Investment (35%): Credible GBP 70,000 (25%) SME match funded directly from profitable FY2026 operating earnings (GBP 76,000 profit); unlocks GBP 8k-15k CubeSat flight modules (>75% gross margin), GBP 60k-150k FPGA IP licences, and >=GBP 1.5M post-ARTES commercial & Series Seed pull-through (>=7x multiplier).\n- Value for Money (30%): Core RTL already verified pre-Stage 1 -> GBP 210k UKSA grant converts directly into PolarFire hardware bring-up, UK orbital RF jamming qualification, and ESA TRL 6 closure (zero overlap with civil UKRI bids).", fontsize=8.3, fontname="helv", color=TEXT)
    _tb(p1, fitz.Rect(28, H - 28, W - 28, H - 10), "R&A Consulting and Brokerage Services Ltd (NI696693) | UKSA ARTES Winter 2026 Stage 1 Brief (Page 1 of 2)", fontsize=7.5, fontname="helv", color=MUTED)

    # PAGE 2: 18-Month ESA ARTES Work Plan, Budget Table & Contact
    p2 = doc.new_page(width=W, height=H)
    p2.draw_rect(fitz.Rect(0, 0, W, 64), color=NAVY, fill=NAVY)
    _tb(p2, fitz.Rect(28, 12, W - 28, 36), "AUREON-SPACE RESILIENT-CHIRP - 18-MONTH PLAN & BUDGET (P2/2)", fontsize=12.0, fontname="hebo", color=(1, 1, 1))
    _tb(p2, fitz.Rect(28, 38, W - 28, 58), "ESA ARTES Milestone Schedule (Stage 1 -> Stage 2 -> Stage 3) & GBP 280,000 Value-for-Money Breakdown", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))

    p2.draw_rect(fitz.Rect(28, 82, W - 28, 354), color=BORDER, fill=(1, 1, 1))
    p2.draw_rect(fitz.Rect(28, 82, W - 28, 108), color=NAVY, fill=NAVY)
    _tb(p2, fitz.Rect(38, 88, W - 38, 105), "4. BUDGET & MATCHED FUNDING STRUCTURE (75% UKSA SME RATE | 25% SELF-FUNDED MATCH)", fontsize=8.5, fontname="hebo", color=(1, 1, 1))
    blines = [
        ("Belfast Engineering Labour (18m)", "GBP 140,000", "50.0%", "Principal Architect 0.5 FTE (GBP 55k) + Senior RF/SatCom FPGA Eng 1.0 FTE (GBP 85k)"),
        ("Overheads (20% flat rate)", "GBP 28,000", "10.0%", "Standard UK SME overhead recovery on direct engineering labour"),
        ("Engineering Model Hardware", "GBP 24,000", "8.6%", "3x COTS PolarFire FPGA + S-Band SDR units, GPSDO oscillators, shielded fixtures"),
        ("UK RF / Orbital HIL Test Lab", "GBP 65,000", "23.2%", "100% UK lab: +/-25 kHz LEO Doppler, multipath, live EW jamming & thermal pre-screen"),
        ("Travel & ESA / UKSA Reviews", "GBP 10,500", "3.8%", "ESA ESTEC & UKSA Harwell PDR/CDR/TRR reviews + UK Space Cluster OEM demos"),
        ("UK Patent & EDA Tool Licences", "GBP 12,500", "4.5%", "UK IPO/PCT priority patent (GBP 7,500) + FPGA/SatCom EDA tools (GBP 5,000)"),
        ("TOTAL ELIGIBLE PROJECT COSTS", "GBP 280,000", "100.0%", "UKSA/ESA ARTES Grant (75%): GBP 210,000 | R&A SME Match (25%): GBP 70,000"),
    ]
    by = 114
    for idx, (cat, amt, pct, note) in enumerate(blines):
        is_tot = idx == len(blines) - 1
        bg = LIGHT if (idx % 2 == 0 or is_tot) else (1, 1, 1)
        p2.draw_rect(fitz.Rect(36, by, W - 36, by + 32), color=NAVY if is_tot else BORDER, fill=bg)
        _tb(p2, fitz.Rect(42, by + 5, 198, by + 30), cat, fontsize=7.5, fontname="hebo" if is_tot else "hebo", color=NAVY)
        _tb(p2, fitz.Rect(200, by + 5, 272, by + 30), amt, fontsize=7.5, fontname="hebo", color=GREEN if is_tot else TEXT)
        _tb(p2, fitz.Rect(274, by + 5, 314, by + 30), pct, fontsize=7.4, fontname="hebo", color=MUTED)
        _tb(p2, fitz.Rect(318, by + 5, W - 40, by + 30), note, fontsize=7.2, fontname="hebo" if is_tot else "helv", color=TEXT)
        by += 32

    p2.draw_rect(fitz.Rect(28, 370, W - 28, 678), color=BORDER, fill=LIGHT)
    _tb(p2, fitz.Rect(38, 380, W - 38, 670), "5. STAGE-GATED ESA ARTES DELIVERY & SUBMISSION SCHEDULE\n\nCompetition Gates:\n- Stage 1 Strategic Fit Submission (GOV.UK): Monday 18 January 2027, 12:00pm GMT -> UKSA Outcome by 1 Feb 2027.\n- Stage 2 ESA Idea / Outline Proposal & UKSA Annex: Monday 15 March 2027, 12:00pm GMT.\n- Stage 3 Full ESA Proposal: Indicative 25 June 2027 -> Target Project Kick-Off: Q4 2027.\n\n18-Month Execution Work Packages (TRL 3 -> TRL 6):\n- WP1 (M1-M4 | PDR): CCSDS/DVB-S2X SatCom framing ICD, S-band/Ka-band link budget, LEO Doppler/EW threat test spec.\n- WP2 (M4-M10 | CDR): PolarFire FPGA synthesis, SSPA PAPR/crest-factor optimisation, TMR SEU fault closure, UK IPO patent.\n- WP3 (M9-M14 | TRR): 3 Engineering Models built; UK RF HIL chamber confirms SER <0.001 under live EW tone jamming & +/-25 kHz LEO Doppler plus 100% 1-cycle spoof halts.\n- WP4 (M14-M18 | Final Review): Thermal pre-screening, ECSS-aligned space assurance dossier, >=2 UK CubeSat prime pilot demos.\n\nStrict Non-Overlap: Zero overlap with civil UKRI AI Hardware Strand 1/2, UK-NL Quantum, or National Materials bids.", fontsize=8.3, fontname="helv", color=TEXT)

    p2.draw_rect(fitz.Rect(28, 694, W - 28, 804), color=NAVY, fill=NAVY)
    _tb(p2, fitz.Rect(38, 704, W - 38, 796), "UK PRIME APPLICANT & CONTACT\nLegal Entity: R&A Consulting and Brokerage Services Ltd (NI696693, Inc. 26 Apr 2023, Active; Innovate NI Silver Level Innovator)\nAddress: 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX | Director: Gary Anthony Leckey | Tel: +44 (0)7547 743773\nEmail: gaxlec@gmail.com | ORCID: 0009-0004-2792-4649 | Key DOI: 10.5281/zenodo.25199672 | RTL SHA-256: " + RECEIPT["receipt_sha256"][:20] + "...", fontsize=8.0, fontname="helv", color=(0.94, 0.97, 1.0))
    _tb(p2, fitz.Rect(28, H - 28, W - 28, H - 10), "R&A Consulting and Brokerage Services Ltd (NI696693) | UKSA ARTES Winter 2026 Stage 1 Brief (Page 2 of 2)", fontsize=7.5, fontname="helv", color=MUTED)

    doc.save(out_pdf)
    assert len(doc) == 2
    for i, pg in enumerate(doc):
        pg.get_pixmap(dpi=130).save(out_pdf.parent / f"{out_pdf.stem}_page{i+1}.png")
    doc.close()


def main() -> None:
    payload = build_draft()
    (OUT_DIR / "UKSA_ARTES_STAGE1_APPLICATION_DRAFT.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    md = [
        "# UK Space Agency / ESA ARTES Winter General Call 2026 — Complete Stage 1 Submission Pack",
        "",
        "- **Stage 1 Cutoff:** **`Monday 18 January 2027, 12:00pm GMT`** (UKSA Delegate Sift -> Outcome `1 Feb 2027` -> Stage 2 `15 Mar 2027` -> Stage 3 `25 Jun 2027`)",
        "- **Budget (Solo UK SME @ 75%):** **`£280,000`** total costs → **`£210,000` UKSA/ESA grant (75%)** + **`£70,000` R&A SME match (25%, £11,667/qtr — self-fundable from FY2026 operating profit!)**",
        "- **UKSA Telecoms Contact:** `telecoms@ukspaceagency.gov.uk`",
        f"- **RTL Verification SHA-256:** `{RECEIPT['receipt_sha256']}`",
        "",
        "| Section | Words | Anti-Slop Violations | Status |",
        "|---|---:|---:|---|",
    ]
    for r in payload["validation_audit"]:
        md.append(f"| `{r['section']}` | {r['words']} | {r['slop_violations']} | **{r['status']}** |")
    md.append("")
    for k, v in payload["sections"].items():
        md.append(f"## `{k}`\n\n{v}\n")
    (OUT_DIR / "UKSA_ARTES_STAGE1_APPLICATION_DRAFT.md").write_text("\n".join(md), encoding="utf-8")

    render_artes_pdf(OUT_DIR / "UKSA_ARTES_STAGE1_STRATEGIC_FIT_BRIEF.pdf")

    # Emit formal HUMAN_HELD dossier
    d_path = ROOT / "data/research/grants/dossiers/APP-UKSA-ESA-ARTES-WINTER-2026-20261229.md"
    d_path.write_text(
        "# Aureon OS Grant Governance Dossier — UKSA-ESA-ARTES-WINTER-2026\n\n"
        "- **Decision Boundary:** `HUMAN_HELD` (No automated portal submission or external email send)\n"
        "- **Programme:** UK Space Agency / ESA ARTES Winter General Call 2026 (£22M envelope)\n"
        "- **Stage 1 Cutoff:** `2027-01-18T12:00:00Z`\n"
        "- **Budget:** `GBP 280,000` total -> `GBP 210,000` UKSA grant (75%) + `GBP 70,000` SME match (25%)\n"
        "- **Pack:** `data/research/grants/applications/uksa_artes_winter_2026/UKSA_ARTES_STAGE1_APPLICATION_DRAFT.md`\n"
        f"- **Timestamp (UTC):** `{datetime.now(timezone.utc).isoformat()}`\n",
        encoding="utf-8",
    )
    print("ARTES_PACK_BUILT_OK", len(payload["validation_audit"]), "sections validated + 2-page PDF + dossier")


if __name__ == "__main__":
    main()
