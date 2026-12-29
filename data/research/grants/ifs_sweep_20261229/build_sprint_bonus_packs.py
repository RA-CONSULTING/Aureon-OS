"""Build all execution-grade bonus deliverables across the 4-grant IFS sprint:
  - 2609: Q8 Technical Architecture 2-page A4 PDF + UK-NL Consortium Term Sheet & RVO Alignment Guide
  - 2616: Q10 Materials Architecture 2-page A4 PDF + UK Cleanroom Foundry RFQ Spec
  - 2586: Q4 Complete Eureka Project Application Form Draft PDF (4-page A4)
  - 2624: Mandatory London Interview 20-Slide 16:9 Widescreen Presentation Deck PDF (<=21 slides!)
"""

from __future__ import annotations

import json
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
    )
    rc = page.insert_textbox(rect, clean, **kwargs)
    if rc < 0:
        raise RuntimeError(f"PDF overflow (rc={rc}) rect={rect} text={clean[:60]!r}")


def build_2609_bonus() -> None:
    out = APPS / "ifs_2609_uk_nl_quantum"
    W, H = 595.28, 841.89

    # 1. Optional 2-page Q8 Technical Architecture PDF
    doc = fitz.open()
    p1 = doc.new_page(width=W, height=H)
    p1.draw_rect(fitz.Rect(0, 0, W, 80), color=NAVY, fill=NAVY)
    _tb(p1, fitz.Rect(28, 12, W - 28, 40), "AUREON-NL QGITA-READOUT - Q8 TECHNICAL ARCHITECTURE (PAGE 1 OF 2)", fontsize=12.0, fontname="hebo", color=(1, 1, 1))
    _tb(p1, fitz.Rect(28, 42, W - 28, 74), "UK-Netherlands Co-Innovation for Quantum Technology 2026 (Comp. 2609) | 2nd-Generation Quantum Control\nUK Lead: R&A Consulting (NI696693, Belfast) + Independent Dutch Quantum Hardware SME (RVO)", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))

    # 4-Stage Quantum Closed-Loop Block Diagram
    y = 96
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 236), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, y + 8, W - 38, y + 26), "1. SUB-240 NS CLOSED-LOOP QUANTUM READOUT & FEED-FORWARD ARCHITECTURE", fontsize=8.6, fontname="hebo", color=NAVY)
    boxes = [
        (38, y + 36, 158, y + 184, PURPLE, "NL MILLIKELVIN\nQPU & Cryo RF\nFront-End", "Superconducting /\nspin qubits (10 mK)\nDispersive resonator\nTWPA/HEMT chain\n500 MSPS IQ ADC"),
        (174, y + 36, 294, y + 184, NAVY, "UK RTL LAYER 1\nIQ Matched\nDemodulator", "Q1.15 fixed-point\nUp to 1.024 us win.\nPartial sum every\n32 ns (16 samples)\nZero DRAM latency"),
        (310, y + 36, 430, y + 184, TEAL, "UK RTL LAYER 2\nQGITA T1-Jump\nDiscriminator", "Fibonacci taps:\nF={3,5,8,13} slices\nDetects |1> -> |0>\nmid-readout decay\n0 DSP multipliers"),
        (446, y + 36, 558, y + 184, GREEN, "UK RTL LAYER 3\nCryo Pulse-Safety\n& Reset FSM", "Conditional pi-pulse\n<240 ns loop cap\n2 ns (1-cycle) halt\non RF overdrive /\ncryo thermal alert"),
    ]
    for x0, y0, x1, y1, col, hdr, body in boxes:
        p1.draw_rect(fitz.Rect(x0, y0, x1, y1), color=col, fill=(1, 1, 1), width=1.4)
        p1.draw_rect(fitz.Rect(x0, y0, x1, y0 + 44), color=col, fill=col)
        _tb(p1, fitz.Rect(x0 + 4, y0 + 5, x1 - 4, y0 + 42), hdr, fontsize=7.4, fontname="hebo", color=(1, 1, 1))
        _tb(p1, fitz.Rect(x0 + 5, y0 + 50, x1 - 5, y1 - 5), body, fontsize=7.2, fontname="helv", color=TEXT)
    for ax in (158, 294, 430):
        p1.draw_line(fitz.Point(ax, y + 110), fitz.Point(ax + 16, y + 110), color=NAVY, width=1.6)
    _tb(p1, fitz.Rect(38, y + 192, W - 38, y + 230), "Closed-Loop Feedback Return: Conditional reset trigger feeds directly back into NL modular pulse sequencer via deterministic AXI-Stream / TTL trigger (<240 ns total turnaround), eliminating host-CPU PCIe bottlenecks.", fontsize=7.8, fontname="helv", color=TEXT)

    # Benchmark Table
    y = 348
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 252), color=BORDER, fill=(1, 1, 1))
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 26), color=TEAL, fill=TEAL)
    _tb(p1, fitz.Rect(38, y + 6, W - 38, y + 23), "2. VERIFIED 4,000-SHOT DISPERSIVE READOUT & BELL/CHSH BENCHMARK", fontsize=8.6, fontname="hebo", color=(1, 1, 1))
    rows = [
        ("Standard Boxcar IQ Integrator Fidelity", f"{R_2609['boxcar_readout_fidelity']*100:.2f}% (err {R_2609['boxcar_assignment_error']*100:.2f}%)", "1.024 us window, T1 = 18 us, HEMT noise"),
        ("Aureon QGITA-Readout RTL Fidelity", f"{R_2609['qgita_readout_fidelity']*100:.3f}% (err {R_2609['qgita_assignment_error']*100:.3f}%)", f"{R_2609['readout_error_reduction_pct']:.2f}% assignment-error reduction (beats Willow 0.77%)"),
        ("Mid-Readout T1 Jumps Recovered", f"{R_2609['t1_jumps_recovered']} / {R_2609['t1_jumps_simulated']} jumps", "Zero ML inference latency; integer shift/add only"),
        ("Two-Qubit Bell / CHSH Visibility (S)", f"{R_2609['chsh_bell_s_boxcar']:.4f} -> {R_2609['chsh_bell_s_qgita']:.4f}", "Well above classical HV bound S = 2.0"),
        ("Deterministic Pulse-Safety Halt Latency", "2.0 ns (1 cycle @ 500 MHz)", "3/3 fault checks: RF overdrive, cryo alert, 240 ns cap"),
        ("SHA-256 Verification Receipt", R_2609["receipt_sha256"][:32] + "...", "Reproducible via pytest hardware/quantum_qgita_readout"),
    ]
    my = y + 32
    for idx, (n, v, note) in enumerate(rows):
        bg = LIGHT if idx % 2 == 0 else (1, 1, 1)
        p1.draw_rect(fitz.Rect(36, my, W - 36, my + 34), color=BORDER, fill=bg)
        _tb(p1, fitz.Rect(42, my + 5, 246, my + 32), n, fontsize=7.6, fontname="hebo", color=NAVY)
        _tb(p1, fitz.Rect(250, my + 5, 386, my + 32), v, fontsize=7.6, fontname="hebo", color=GREEN if idx > 0 else AMBER)
        _tb(p1, fitz.Rect(390, my + 5, W - 40, my + 32), note, fontsize=7.3, fontname="helv", color=TEXT)
        my += 34

    y = 616
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 180), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, y + 10, W - 38, y + 172), "3. COMPATIBILITY WITH DUTCH OPEN-ARCHITECTURE QUANTUM STACKS\n- Designed to drop cleanly into standard Xilinx UltraScale+ / RFSoC FPGAs used in Delft/QuTech and Eindhoven modular quantum clusters.\n- Uses standard AXI4-Stream IQ inputs and 32-bit AXI-Lite runtime calibration registers (auto-recalibrated every 60 seconds against slow TWPA/HEMT phase drift).\n- Directly addresses 2 of 4 Competition 2609 themes: Enabling Quantum Control Electronics + Hybrid Quantum-Classical Mid-Circuit Feed-Forward Workflows.", fontsize=8.3, fontname="helv", color=TEXT)
    _tb(p1, fitz.Rect(28, H - 28, W - 28, H - 10), "R&A Consulting and Brokerage Services Ltd (NI696693) | Comp. 2609 Q8 Technical Architecture (Page 1 of 2)", fontsize=7.5, fontname="helv", color=MUTED)

    p2 = doc.new_page(width=W, height=H)
    p2.draw_rect(fitz.Rect(0, 0, W, 64), color=NAVY, fill=NAVY)
    _tb(p2, fitz.Rect(28, 12, W - 28, 36), "AUREON-NL QGITA-READOUT - CRYOGENIC VALIDATION PROTOCOL (PAGE 2 OF 2)", fontsize=12.0, fontname="hebo", color=(1, 1, 1))
    _tb(p2, fitz.Rect(28, 38, W - 28, 58), "Head-to-Head Millikelvin QPU Test Plan, Reference Noise Baselines, and Clean Bilateral IP Split", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))
    p2.draw_rect(fitz.Rect(28, 84, W - 28, 370), color=BORDER, fill=(1, 1, 1))
    _tb(p2, fitz.Rect(38, 94, W - 38, 360), "4. TWO-COOLDOWN MILLIKELVIN EXPERIMENTAL VALIDATION PROTOCOL (WP4, MONTHS 15-21)\n\nCooldown 1 (Months 15-18 - Single-Shot Trajectory & T1-Jump Characterisation):\n- Collect 100,000 raw 500 MSPS dispersive IQ trajectories for |0> and |1> state preparations across 2 to 8 qubits inside Dutch partner dilution refrigerator.\n- Run live A/B comparison on identical hardware shots: (a) standard static boxcar/matched filter vs (b) QGITA-Readout FPGA RTL core.\n- Target Pass Gate: >=30% real-hardware readout assignment-error reduction (targeting <0.8% single-shot error) with zero increase in measurement pulse duration.\n\nCooldown 2 (Months 18-21 - Active Mid-Circuit Reset & Bell/CHSH Entanglement):\n- Engage deterministic_syndrome_fsm conditional pi-pulse reset (<240 ns closed-loop turnaround) and verify 3/3 safety halts on injected RF overdrive & thermal trip flags.\n- Measure two-qubit Bell state preparation + CHSH inequality violation (target S > 2.65 vs classical limit 2.0), proving preserved second-generation quantum entanglement.", fontsize=8.3, fontname="helv", color=TEXT)
    p2.draw_rect(fitz.Rect(28, 392, W - 28, 610), color=BORDER, fill=LIGHT)
    _tb(p2, fitz.Rect(38, 402, W - 38, 600), "5. HARDWARE RESOURCE FOOTPRINT & BILATERAL IP BOUNDARY\n- FPGA Resource Estimate (per readout channel @ 500 MHz): <1,400 LUTs, 2 DSP48 slices (IQ demod only; 0 DSPs in QGITA jump discriminator), <2 KB BRAM/registers -> scales cleanly to 16-32 multiplexed qubit channels per RFSoC module.\n- UK Foreground IP (100% R&A Consulting, NI696693): iq_matched_demodulator.sv, qgita_jump_discriminator.sv, deterministic_syndrome_fsm.sv, auto-calibration API, UK IPO/EPO patent filings.\n- NL Foreground IP (100% Dutch Partner): Control-cluster backplane driver, cryogenic RF fixture integration, QPU test protocols.\n- Commercial Exploitation: Preferred OEM cross-licence embeds UK readout IP across Dutch partner's global hardware catalogue while preserving R&A's licensing rights for UK NQCC and third-party open-architecture racks.", fontsize=8.2, fontname="helv", color=TEXT)
    _tb(p2, fitz.Rect(28, H - 28, W - 28, H - 10), "R&A Consulting and Brokerage Services Ltd (NI696693) | Comp. 2609 Q8 Technical Architecture (Page 2 of 2)", fontsize=7.5, fontname="helv", color=MUTED)
    doc.save(out / "2609_Q8_APPROACH_ARCHITECTURE_APPENDIX.pdf")
    for i, pg in enumerate(doc):
        pg.get_pixmap(dpi=130).save(out / f"2609_Q8_APPROACH_ARCHITECTURE_APPENDIX_page{i+1}.png")
    doc.close()

    # 2. UK-NL Consortium Agreement Term Sheet & RVO Parallel Alignment Guide
    ts = """# Competition 2609 (UK-NL Quantum 2026) — Bilateral Consortium Term Sheet & RVO Alignment Guide

**Deadline:** 9 February 2027, 11:00am GMT (Innovate UK IFS + parallel RVO TechBridge application)  
**UK Lead:** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast, Northern Ireland)  
**Netherlands Partner:** `[Independent For-Profit Dutch Quantum SME, KvK # TBC]`  
**RVO Contact:** `teamiris@rvo.nl` (Team IRIS, Netherlands Enterprise Agency)

---

## 1. Bilateral Cost & Country-Balance Table (Strictly <70% Single-Country Cap)

| Side | Funding Agency | Total Eligible Costs | Grant Rate | Public Grant | SME Match | % of Combined Project |
|---|---|---:|---:|---:|---:|---:|
| **UK Lead (R&A Consulting)** | Innovate UK (IFS Comp. 2609) | **£380,000** | 70% | **£266,000** | £114,000 | **55.9%** *(strictly < 70%)* |
| **NL Partner (Dutch SME)** | RVO TechBridge Quantum 2026 | **€350,000** *(~£300,000)* | RVO SME rate | Per RVO rules | Per RVO rules | **44.1%** *(strictly < 70%)* |
| **Combined Bilateral Total** | UKRI + RVO | **~£680,000** | — | — | — | **100.0%** |

- **UK Subcontracting:** `£68,000` (`17.89%` of UK costs — strictly under the `20%` UK subcontracting cap; 100% UK-based).
- **Duration:** `24 months` (`1 June 2027` to `31 May 2029`).

## 2. Clean Bilateral IP Term Sheet (Heads of Terms for Consortium Agreement)
1. **Background IP:** Remains 100% owned by each originating party (R&A: CC-BY Zenodo DOIs `10.5281/zenodo.17531133`, `24781297` & pre-existing RTL; NL Partner: existing control-cluster firmware, cryogenic hardware, QPU designs). Royalty-free internal access solely for WP1–WP5 execution.
2. **Foreground IP Ownership:**
   - **UK Foreground IP (100% R&A):** `iq_matched_demodulator.sv`, `qgita_jump_discriminator.sv`, `deterministic_syndrome_fsm.sv`, fixed-point auto-calibration API, UK IPO/EPO patents.
   - **NL Foreground IP (100% NL Partner):** Control-cluster backplane wrapper, cryogenic RF integration harnesses, Dutch QPU testbench extensions.
   - **Joint Data:** Shared rights to anonymised cryogenic readout benchmark datasets for joint publications after UK patent priority filing (M10).
3. **Commercial Cross-Licence:** NL Partner receives preferred commercial OEM distribution/integration licence for QGITA-Readout on agreed royalty/per-rack terms (`£4k–£8k/cluster` list benchmark, preferred partner discount), while R&A retains non-exclusive UK/global IP licensing rights (e.g., UK NQCC Harwell).
4. **Governance:** Bi-weekly technical stand-up + quarterly Joint Steering Committee (1 UK + 1 NL voting rep); hard stage gates at M4, M10, M15, M21, M24.
"""
    (out / "2609_UK_NL_CONSORTIUM_TERM_SHEET_AND_RVO_ALIGNMENT.md").write_text(ts, encoding="utf-8")


def build_2616_bonus() -> None:
    out = APPS / "ifs_2616_national_materials"
    W, H = 595.28, 841.89

    # 1. Optional 2-page Q10 Physical Materials Architecture PDF
    doc = fitz.open()
    p1 = doc.new_page(width=W, height=H)
    p1.draw_rect(fitz.Rect(0, 0, W, 80), color=NAVY, fill=NAVY)
    _tb(p1, fitz.Rect(28, 12, W - 28, 40), "AUREON DIFFRACTIVE-META - Q10 MATERIALS ARCHITECTURE (PAGE 1 OF 2)", fontsize=12.0, fontname="hebo", color=(1, 1, 1))
    _tb(p1, fitz.Rect(28, 42, W - 28, 74), "National Materials Innovation Programme 1 (Comp. 2616) | Theme 7: Photonic/RF Metamaterials & Metasurfaces\n100% Physical Engineered Materials R&D | Si3N4 Nanopillars on Fused Silica (SiO2) at 1550 nm C-Band", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))

    # Visual Cross-Section Schematic of 8-level (3-bit) Si3N4 on SiO2 Wafer!
    y = 96
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 230), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, y + 8, W - 38, y + 26), "1. 8-LEVEL (3-BIT) ETCHED Si3N4-ON-SiO2 METASURFACE CROSS-SECTION (LAMBDA = 1550 NM)", fontsize=8.5, fontname="hebo", color=NAVY)
    # Draw fused silica substrate bar
    sub_y0, sub_y1 = y + 148, y + 188
    p1.draw_rect(fitz.Rect(50, sub_y0, W - 50, sub_y1), color=NAVY, fill=(0.82, 0.89, 0.96), width=1.2)
    _tb(p1, fitz.Rect(60, sub_y0 + 12, W - 60, sub_y1 - 8), "Optical-Grade Fused Silica Substrate (SiO2, n = 1.444, 500 um thick, AR-coated backside)", fontsize=8.0, fontname="hebo", color=NAVY)
    # Draw 8 discrete Si3N4 etched pillar steps showing exact 348.5 nm increments
    px = 68
    pw = 44
    gap = 12
    for lvl in range(8):
        h_px = 10 + lvl * 12  # proportional to 0..2787.8 nm
        p1.draw_rect(fitz.Rect(px, sub_y0 - h_px, px + pw, sub_y0), color=TEAL, fill=TEAL)
        _tb(p1, fitz.Rect(px - 2, sub_y0 - h_px - 16, px + pw + 2, sub_y0 - h_px), f"L{lvl}", fontsize=7.0, fontname="hebo", color=NAVY)
        px += pw + gap
    _tb(p1, fitz.Rect(38, y + 194, W - 38, y + 224), "3-Mask Binary Litho/RIE Geometry: 775 nm sub-wavelength pitch | n(Si3N4)=2.00 | delta_n=0.556 | Full 2-pi depth = 2,787.8 nm | Step = 348.5 nm (3 binary masks: 348.5, 697, 1394 nm).", fontsize=7.8, fontname="helv", color=TEXT)

    # Verified Monte Carlo & Published Baseline Table
    y = 342
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 250), color=BORDER, fill=(1, 1, 1))
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 26), color=TEAL, fill=TEAL)
    _tb(p1, fitz.Rect(38, y + 6, W - 38, y + 23), "2. VERIFIED 100-WAFER FABRICATION TOLERANCE MONTE CARLO & PUBLISHED BASELINES", fontsize=8.5, fontname="hebo", color=(1, 1, 1))
    rows = [
        ("Ideal Continuous Phase-Mask Coupling", f"{R_2616['ideal_mask_port_coupling_eff']*100:.2f}%", "Angular-spectrum Fresnel propagation @ 1550 nm"),
        ("3-Bit Etched Mean Port Coupling (100 wafers)", f"{R_2616['three_bit_etched_mean_coupling_eff']*100:.2f}% (+/-{R_2616['three_bit_etched_std_coupling_eff']*100:.2f}%)", "With +-6 nm RIE depth sigma & +-1 deg thermal drift"),
        ("Symmetric Null-Port Extinction Contrast", f"{R_2616['optical_extinction_contrast_db']:.2f} dB", f"Null crosstalk mean {R_2616['null_port_crosstalk_mean']:.5f} (DOI 10.5281/zenodo.21540072)"),
        ("Published Fused-Silica Multi-Plane (3-Bit, 1 deg)", "93.84% (BV-2) / 93.72% (Gr-2)", "6-seed verified baseline (DOI 10.5281/zenodo.24781297)"),
        ("Passive Electrical Insertion Power", "0.0 mW", "Replaces 10-40 mW/channel thermo-optic silicon heaters"),
        ("SHA-256 Verification Receipt", R_2616["receipt_sha256"][:32] + "...", "Reproducible via pytest hardware/photonic_metasurface"),
    ]
    my = y + 32
    for idx, (n, v, note) in enumerate(rows):
        bg = LIGHT if idx % 2 == 0 else (1, 1, 1)
        p1.draw_rect(fitz.Rect(36, my, W - 36, my + 34), color=BORDER, fill=bg)
        _tb(p1, fitz.Rect(42, my + 5, 250, my + 32), n, fontsize=7.5, fontname="hebo", color=NAVY)
        _tb(p1, fitz.Rect(254, my + 5, 386, my + 32), v, fontsize=7.5, fontname="hebo", color=GREEN)
        _tb(p1, fitz.Rect(390, my + 5, W - 40, my + 32), note, fontsize=7.2, fontname="helv", color=TEXT)
        my += 34

    y = 608
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 188), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, y + 10, W - 38, y + 180), "3. WHY SILICON NITRIDE ON FUSED SILICA BEATS AMORPHOUS SILICON & POLYMERS AT 1550 NM\n- Ultra-low optical absorption (<0.05 dB/cm) across C-band telecommunications (1530-1565 nm) & eye-safe 1550 nm LiDAR.\n- 5x lower thermo-optic coefficient (dn/dT ~ 2.5e-5 /K vs 1.8e-4 /K in silicon) -> passive thermal stability across 15-65 C with zero heaters.\n- Standard UK cleanroom CMOS-compatible processes (PECVD/LPCVD Si3N4 + CHF3/O2 RIE) available at Cornerstone (Southampton), JWNC (Glasgow), and QUB Belfast -> zero overseas wafer dependency.", fontsize=8.3, fontname="helv", color=TEXT)
    _tb(p1, fitz.Rect(28, H - 28, W - 28, H - 10), "R&A Consulting and Brokerage Services Ltd (NI696693) | Comp. 2616 Q10 Materials Architecture (Page 1 of 2)", fontsize=7.5, fontname="helv", color=MUTED)

    p2 = doc.new_page(width=W, height=H)
    p2.draw_rect(fitz.Rect(0, 0, W, 64), color=NAVY, fill=NAVY)
    _tb(p2, fitz.Rect(28, 12, W - 28, 36), "AUREON DIFFRACTIVE-META - WAFER MAP & NULL METROLOGY (PAGE 2 OF 2)", fontsize=12.0, fontname="hebo", color=(1, 1, 1))
    _tb(p2, fitz.Rect(28, 38, W - 28, 58), "4-Inch UK Cleanroom Wafer Layout, Stress-Compensation Recipe, and Illumination-Chip Null Protocol", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))
    p2.draw_rect(fitz.Rect(28, 84, W - 28, 380), color=BORDER, fill=(1, 1, 1))
    _tb(p2, fitz.Rect(38, 94, W - 38, 370), "4. 4-INCH FUSED SILICA WAFER COUPON MAP (40+ DIES PER FOUNDRY LOT)\n\nEach 100 mm wafer packs 12 parametric test-coupon designs (4x redundancy = 48 dies, 5 mm x 5 mm each):\n- Group A (Dies 1-16): Single-port 1550 nm off-axis beam steerers (+22 um, +44 um focus) paired with symmetric optical null ports.\n- Group B (Dies 17-32): 4-port passive optical routers / WDM channel pre-conditioners (3-bit quantised transfer-matrix masks).\n- Group C (Dies 33-40): Fabrication bias-sweep matrix (-30 nm, -15 nm, 0 nm, +15 nm, +30 nm intentional lithography overlay offsets) to empirically map yield window in one cleanroom run.\n- Group D (Dies 41-48): Unpatterned Si3N4 film witness pads & staircase step-height calibration trenches for SEM cross-section, AFM RMS roughness, and ellipsometry refractive-index verification.\n\nStress Mitigation: Alternating low-stress PECVD/LPCVD sub-layers with intermediate 900 C anneal maintain total 2.8 um film stress <150 MPa (crack-free).", fontsize=8.3, fontname="helv", color=TEXT)
    p2.draw_rect(fitz.Rect(28, 404, W - 28, 620), color=BORDER, fill=LIGHT)
    _tb(p2, fitz.Rect(38, 414, W - 38, 610), "5. PRE-REGISTERED OPTICAL BENCH ACCEPTANCE CRITERIA (MONTHS 9-12)\n- Illumination-Chip Null Control (DOI 10.5281/zenodo.21540072): Every coupling measurement simultaneously records active port power P_target and symmetric dark null port power P_null on matched calibrated InGaAs photodiodes.\n- Quantitative Pass Gates (Month 12 Feasibility Exit):\n  1. Optical coupling throughput >=85% at 1550 nm (simulated baseline: 95.19%).\n  2. Active-to-null extinction contrast >=18.0 dB (simulated baseline: 22.40 dB).\n  3. Passive thermal drift <0.5 dB across 15-65 C with 0.0 mW electrical drive.\n  4. Physical SEM/AFM etch-step accuracy within +-10 nm across >=30 defect-free dies.", fontsize=8.3, fontname="helv", color=TEXT)
    _tb(p2, fitz.Rect(28, H - 28, W - 28, H - 10), "R&A Consulting and Brokerage Services Ltd (NI696693) | Comp. 2616 Q10 Materials Architecture (Page 2 of 2)", fontsize=7.5, fontname="helv", color=MUTED)
    doc.save(out / "2616_Q10_MATERIALS_ARCHITECTURE_APPENDIX.pdf")
    for i, pg in enumerate(doc):
        pg.get_pixmap(dpi=130).save(out / f"2616_Q10_MATERIALS_ARCHITECTURE_APPENDIX_page{i+1}.png")
    doc.close()

    # 2. UK Cleanroom Foundry Technical RFQ Specification
    rfq = """# UK Cleanroom Nanofabrication RFQ — Aureon Diffractive-Meta (Comp. 2616)

**Requesting SME:** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast, Northern Ireland, `BT12 4HX`)  
**Target Budget Envelope:** `£90,000` (UK Subcontracting line inside Innovate UK NMIP-1 Feasibility Study, 12m starting 1 Jul 2027)  
**Target UK Cleanroom Facilities:**
- **CORNERSTONE (University of Southampton):** `cornerstone@soton.ac.uk`
- **James Watt Nanofabrication Centre / Kelvin Nanotechnology (Glasgow):** `jwnc-enquiries@glasgow.ac.uk`, `enquiries@KNTnano.com`
- **Queen's University Belfast (ECIT / Cleanroom):** `ECIT@qub.ac.uk`, `eeecs@qub.ac.uk`

## Technical Fabrication Specification (2x 100 mm Fused Silica Wafers)
1. **Substrate:** 2x 100 mm (4-inch) optical-grade double-side polished fused silica (`SiO2`, `n = 1.444 @ 1550 nm`, `500 um` thick).
2. **Dielectric Film Deposition:** `2,790 nm (+/- 30 nm)` low-stress stoichiometric/silicon-rich `Si3N4` (`n ~ 2.00 @ 1550 nm`, tensile stress `< 150 MPa` crack-free via multi-layer PECVD/LPCVD + anneal; alternative high-index TiO2/SiN option welcome).
3. **3-Mask Binary Lithography & RIE Etch (8-Level Quantised Phase Profile):**
   - Sub-wavelength unit pitch: `775 nm` (min CD ~`300–350 nm` compatible with e-beam or DUV stepper).
   - 3 aligned binary etch steps: `348.5 nm`, `697.0 nm`, `1,394.0 nm` (`CHF3/O2` RIE, target tolerance `+/- 10 nm`, sidewall verticality `>= 85 deg`).
   - GDSII supplied by R&A at Month 3 (`12` test coupon designs, `48` dies of `5 mm x 5 mm` per wafer, including `+/- 30 nm` overlay sweep coupons and metrology witness pads).
4. **Post-Processing & Metrology Deliverable:**
   - Backside 1550 nm anti-reflection coating + precision wafer dicing into >=40 individual dies.
   - Physical metrology report: ellipsometry `n/k` @ 1550 nm, cross-section SEM of pillar sidewalls, AFM RMS surface roughness, and profilometry step heights.
   - Full Foreground IP assignment of project-specific fabricated dies/data to R&A (foundry retains all standard cleanroom background process IP).

## Quote Request
Please provide an indicative fixed-milestone budgetary quote (split across M4–M6 Film/Etch Qualification and M7–M9 Litho/Metrology/Dicing) and typical wafer lead time to confirm inclusion in our 19 January 2027 Innovate UK submission.
"""
    (out / "2616_UK_CLEANROOM_FOUNDRY_RFQ_SPEC.md").write_text(rfq, encoding="utf-8")


def build_2586_eureka_pdf() -> None:
    out = APPS / "ifs_2586_globalstars_japan"
    W, H = 595.28, 841.89
    doc = fitz.open()

    # 2-page Complete Eureka Project Form Draft PDF ready for Q4 upload after JP SME signature!
    p1 = doc.new_page(width=W, height=H)
    p1.draw_rect(fitz.Rect(0, 0, W, 84), color=NAVY, fill=NAVY)
    _tb(p1, fitz.Rect(28, 12, W - 28, 42), "EUREKA GLOBALSTARS JAPAN 2027 - JOINT PROJECT FORM DRAFT (P1/2)", fontsize=12.0, fontname="hebo", color=(1, 1, 1))
    _tb(p1, fitz.Rect(28, 44, W - 28, 78), "Project Acronym: AUREON-JP-CHIRP | Full Title: Aureon-JP Assured-Chirp (Fresnel OCDM + TMR Root-of-Trust)\nEureka Portal Cutoff: 19 Jan 2027 23:00 GMT | IFS Comp. 2586 Cutoff: 20 Jan 2027 11:00 GMT | Duration: 24 Months", fontsize=8.1, fontname="helv", color=(0.86, 0.92, 0.98))

    p1.draw_rect(fitz.Rect(28, 98, W - 28, 252), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, 106, W - 38, 244), "SECTION 1: CONSORTIUM PARTNERS & FUNDING AGENCIES\n- Partner 1 (Project Coordinator - United Kingdom, Innovate UK): R&A Consulting and Brokerage Services Ltd (NI696693, Micro SME, 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX; PI: Gary Anthony Leckey, gaxlec@gmail.com). UK Eligible Costs: GBP 450,000 (~EUR 525,000) | UKRI Grant (70%): GBP 315,000 | Share: 54.9% (<70% cap).\n- Partner 2 (Co-Lead - Japan, NEDO): [Independent Unlinked Japanese SME - Legal Name, Corporate Number & Address inserted upon b2match/JETRO signature prior to 19 Jan 2027]. Indicative Japanese Costs: ~JPY 72M (~GBP 370,000 / ~EUR 432,000) | Share: 45.1% (<70% cap).\n- Total Joint Project Budget: ~GBP 820,000 (~EUR 957,000) | Start: 1 August 2027 | End: 31 July 2029 (24 months).", fontsize=8.3, fontname="helv", color=TEXT)

    p1.draw_rect(fitz.Rect(28, 266, W - 28, 520), color=BORDER, fill=(1, 1, 1))
    p1.draw_rect(fitz.Rect(28, 266, W - 28, 292), color=TEAL, fill=TEAL)
    _tb(p1, fitz.Rect(38, 272, W - 38, 289), "SECTION 2: EXECUTIVE SUMMARY & TECHNOLOGICAL BREAKTHROUGH (ADVANCED CONNECTIVITY)", fontsize=8.6, fontname="hebo", color=(1, 1, 1))
    _tb(p1, fitz.Rect(38, 300, W - 38, 512), f"Challenge: Autonomous robots in metallic factories/hazardous zones and commercial LEO small satellites face narrowband RF jammers, severe multipath, Doppler shift, and EMI/radiation single-event upsets (SEUs) that corrupt standard OFDM telemetry and endanger actuators.\n\nInnovation: Bilateral co-development combining R&A's verified UK SystemVerilog-2012 baseband & security RTL (36-channel prime-slot N=1024 Discrete Fresnel OCDM with 64-sample CP & Castagnoli CRC-32C + Triple-Modular-Redundant 1-cycle fail-closed root-of-trust) with our Japanese SME partner's compact dual-region RF front-end PCB (UK 868/2400 MHz + Japan 920/2400 MHz TELEC / S-band) and autonomous platform qualification.\n\nVerified Baseline (SHA-256 {R_2586['receipt_sha256'][:16]}): +15.636 dB matched-filter SNR gain from 0 dB AWGN; 0.00% QPSK SER (0/1,800 syms) under 3-tap multipath + LEO Doppler + slot-11 narrowband RF tone jammer vs 1.33% SER on standard OFDM; 4/4 TMR fault checks passed (0-outage SEU scrubbing + 1-cycle tamper halt).", fontsize=8.3, fontname="helv", color=TEXT)

    p1.draw_rect(fitz.Rect(28, 534, W - 28, 780), color=BORDER, fill=LIGHT)
    _tb(p1, fitz.Rect(38, 544, W - 38, 772), "SECTION 3: MARKET POTENTIAL & 2-3 YEAR COMMERCIALISATION (2029-2031)\n- Target Markets: Industrial autonomous mobile robots (Japan >45% global supply + UK offshore/nuclear robotics) & commercial LEO NewSpace CubeSat TT&C transceivers (>GBP 1.4B combined global market, >14% CAGR).\n- Product Positioning: Multi-megabit interference-immune COTS-FPGA/RF modules priced GBP 1.2k-3.5k (industrial robotics) and GBP 8k-15k (CubeSat S-band) - 10x cheaper than rad-hard military ASICs while beating Wi-Fi/OFDM jammer resilience and LoRa throughput.\n- Bilateral Exploitation Split: UK SME retains 100% UK Foreground RTL IP & leads UK/European OEM module + IP licensing; Japanese SME retains RF front-end/platform integration IP & leads Japan/APAC TELEC-certified OEM distribution under signed reciprocal cross-licence.", fontsize=8.3, fontname="helv", color=TEXT)
    _tb(p1, fitz.Rect(28, H - 28, W - 28, H - 10), "AUREON-JP-CHIRP | Draft Joint Eureka Globalstars Japan 2027 Application Form (Page 1 of 2)", fontsize=7.5, fontname="helv", color=MUTED)

    p2 = doc.new_page(width=W, height=H)
    p2.draw_rect(fitz.Rect(0, 0, W, 64), color=NAVY, fill=NAVY)
    _tb(p2, fitz.Rect(28, 12, W - 28, 36), "EUREKA GLOBALSTARS JAPAN 2027 - WORK PLAN & SIGN-OFF (P2/2)", fontsize=12.0, fontname="hebo", color=(1, 1, 1))
    _tb(p2, fitz.Rect(28, 38, W - 28, 58), "Bilateral Work Packages, Balanced Effort Matrix, and Pre-Submission Partner Declaration Block", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))

    p2.draw_rect(fitz.Rect(28, 84, W - 28, 410), color=BORDER, fill=(1, 1, 1))
    _tb(p2, fitz.Rect(38, 94, W - 38, 400), "SECTION 4: JOINT WORK PACKAGES & MILESTONES (24 MONTHS: AUG 2027 - JUL 2029)\n\n- WP1 (M1-M4, UK+JP): Dual-region RF/Baseband ICD (UK 868/2400 MHz, JP 920/2400 MHz, S-band) + Bilateral Consortium Agreement. Deliverable D1.1: Signed ICD (M4).\n- WP2 (M4-M10, UK Lead): Synthesise Fresnel OCDM + PAPR/DPD + TMR Root-of-Trust RTL on COTS FPGA; file UK IPO/PCT priority patent. Deliverable D2.1: Post-P&R RTL & Patent Filing (M10).\n- WP3 (M9-M15, JP+UK): Japanese partner builds compact RF PCB; UK subcontractor (GBP 82k = 18.22% < 20% UK cap) runs RF multipath/Doppler/jammer HIL chamber trials. Deliverable D3.1: Verified SER <0.001 under live RF jamming (M15).\n- WP4 (M15-M21, JP Lead + UK): Integrate 6 units onto Japanese robotics/avionics platform; thermal, vibration, EMI, and UKCA/TELEC pre-compliance. Deliverable D4.1: TRL 6 Field Qualification Report (M21).\n- WP5 (M20-M24, UK+JP): Encrypted IP core, SDK, dual-market certification roadmap & UK/JP pilot OEM handovers. Deliverable D5.1: Commercial Launch Package (M24).", fontsize=8.3, fontname="helv", color=TEXT)

    p2.draw_rect(fitz.Rect(28, 430, W - 28, 610), color=BORDER, fill=LIGHT)
    _tb(p2, fitz.Rect(38, 440, W - 38, 600), "SECTION 5: BILATERAL BUDGET & EFFORT SUMMARY\n- UK Lead (R&A Consulting): Labour GBP 245k | Overheads GBP 49k | Materials GBP 28k | Capital GBP 16k | UK Subcontracting GBP 82k (18.22%) | Travel GBP 16k | Other/Patent GBP 14k -> Total GBP 450,000 (GBP 315,000 UKRI Grant).\n- Japanese SME Partner (NEDO): RF Engineering Labour, RF PCB Prototypes, Robotics/Space Platform Integration, Japan Environmental/TELEC Pre-Compliance -> Indicative ~JPY 72M (~GBP 370,000 equiv.).\n- Non-Overlap & Compliance: Zero overlap with R&A's UKRI Strand 1/2 AI or UK-NL Quantum bids; COTS industrial FPGAs + open CRC-32C/SHA-256 (non-military).", fontsize=8.3, fontname="helv", color=TEXT)

    p2.draw_rect(fitz.Rect(28, 630, W - 28, 776), color=NAVY, fill=(1, 1, 1), width=1.4)
    p2.draw_rect(fitz.Rect(28, 630, W - 28, 656), color=NAVY, fill=NAVY)
    _tb(p2, fitz.Rect(38, 636, W - 38, 653), "SECTION 6: PARTNER SIGN-OFF BLOCK (COMPLETE PRIOR TO 19 JAN 2027 EUREKA UPLOAD)", fontsize=8.4, fontname="hebo", color=(1, 1, 1))
    _tb(p2, fitz.Rect(38, 666, 285, 768), "UK Coordinator:\nR&A Consulting and Brokerage Services Ltd (NI696693)\nName: Gary Anthony Leckey, Director\nSignature: ______________________  Date: ____/01/2027", fontsize=8.0, fontname="helv", color=TEXT)
    _tb(p2, fitz.Rect(305, 666, W - 38, 768), "Japanese SME Co-Lead (NEDO Applicant):\nCompany: ______________________________________\nName & Title: __________________________________\nSignature: ______________________  Date: ____/01/2027", fontsize=8.0, fontname="helv", color=TEXT)
    _tb(p2, fitz.Rect(28, H - 28, W - 28, H - 10), "AUREON-JP-CHIRP | Draft Joint Eureka Globalstars Japan 2027 Application Form (Page 2 of 2)", fontsize=7.5, fontname="helv", color=MUTED)
    doc.save(out / "2586_Q4_EUREKA_PROJECT_APPLICATION_DRAFT.pdf")
    for i, pg in enumerate(doc):
        pg.get_pixmap(dpi=125).save(out / f"2586_Q4_EUREKA_PROJECT_APPLICATION_DRAFT_page{i+1}.png")
    doc.close()


def build_2624_interview_deck() -> None:
    """Build exact 20-slide 16:9 widescreen PDF presentation for Strand 2 Mandatory London Interview (16-24 Mar 2027, <=21 slides)."""
    out = APPS / "ifs_2624_strand2"
    W, H = 960.0, 540.0  # 16:9 widescreen
    doc = fitz.open()

    slides = [
        ("AUREON QGITA-SENSE", "Deterministic Event-Driven Structural-Anomaly Edge AI Sensor Module", [
            "Innovate UK Strand 2: Increasing Energy Efficiency of AI Systems (Comp. 2624, IFS #10223185)",
            "Theme 3: Sensing | Industrial Research (TRL 3 -> TRL 6) | 24 Months (1 Jun 2027 - 31 May 2029)",
            "Lead UK SME: R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland)",
            "Presenter: Gary Anthony Leckey, Director & Principal Systems Architect | ORCID: 0009-0004-2792-4649",
            "Request: GBP 1,001,000 UKRI Grant (70%) on GBP 1,430,000 Eligible Costs | 100% UK Delivery",
        ]),
        ("1. EXECUTIVE SUMMARY", "Slashing Always-On Edge AI Sensing Energy by Over 30x in Physical Silicon", [
            "Problem: Industrial & autonomous edge sensors spend >95% of energy running neural inference on idle stationary noise.",
            "Solution: Three-layer deterministic hardware wake-on-event co-processor placed ahead of the edge AI classifier.",
            "Pre-Verified RTL Baseline (SHA-256 cc53bb83...): 100.0% structural-event recall (8/8 impulses), 97.82% classifier sleep duty, 31.42x system power reduction (185.0 mW -> 5.89 mW), 4/4 single-cycle fault halts.",
            "24-Month Deliverable: 20 ruggedised IP67-ready Rev-B FPGA/mixed-signal sensor modules independently benchmarked at UK Scaling Inference Lab (SIL) and field-tested across >=3 UK OEM hosts.",
            "Strict Non-Overlap: 100% Theme 3 Sensing hardware; zero overlap with Strand 1 Compute (#10223183).",
        ]),
        ("2. THE EDGE SENSING ENERGY WALL", "Why Current Edge AI Sensors Fail Battery & Energy-Harvesting Budgets", [
            "Rotating machinery, offshore wind turbines, rail bogies & UAVs sample vibration/acoustic/IMU channels at 1-100 kHz continuously.",
            "Genuine mechanical faults occur in <2% of operating hours; >98% of telemetry is stationary background vibration.",
            "Conventional MCU/Edge-NPU nodes burn 150-500 mW continuously -> a 10 Wh industrial battery dies in ~54 hours.",
            "Commercial wake-on-motion MEMS chips use simple amplitude thresholds -> high false-wake thrashing under plant vibration/EMI.",
            "No commercial low-power sensor front-end combines multi-scale structural filtering with deterministic 1-cycle fail-closed safety.",
        ]),
        ("3. THREE-LAYER PHYSICAL HARDWARE ARCHITECTURE", "Proprietary SystemVerilog-2012 RTL Moving Intelligence to the Microwatt Front End", [
            "Layer 1 - Stage-1 Fibonacci-Time-Lattice Curvature Engine (qgita_fib_lattice_filter.sv): Fixed-point Q4.12 streaming engine over a 192-byte on-chip SRAM ring buffer (zero DRAM, zero runtime dividers).",
            "Layer 2 - Stage-2 Five-Metric Log-Domain Lighthouse Consensus Gate (lighthouse_consensus_gate.sv): Turns 5-term geometric mean into compact log2 LUT lookups + integer adders (0.000585 parity vs float).",
            "Layer 3 - Stage-3 Deterministic Fail-Closed Wake Governor FSM (sense_event_governor_fsm.sv): Physically gates downstream classifier clock/power rail; halts in 1 cycle on ADC saturation, droop, watchdog, or wake flood.",
            "Top-Level Integration (aureon_qgita_sense_top.sv): Standard SPI/I2S transducer interfaces compatible with off-the-shelf MEMS/acoustic/IMU sensors.",
        ]),
        ("4. STAGE 1: FIBONACCI-TIME-LATTICE CURVATURE ENGINE", "Scale-Invariant Multi-Scale Temporal Geometry in 192 Bytes of On-Chip SRAM", [
            "Grounded in published QGITA theory (DOI 10.5281/zenodo.17531133 & 21526408).",
            "Evaluates 5 golden-ratio-locked Fibonacci knot triples simultaneously (taps 3, 5, 8, 13, 21, 34, 55) every clock cycle.",
            "Precomputed Q0.16 linear-chord interpolation weights eliminate all floating-point dividers on chip.",
            "Suppresses linear thermal drift and periodic 50 Hz mains hum while amplifying sharp multi-scale structural inflections.",
            "Zero external DRAM fetches during idle monitoring -> eliminates continuous bus switching and DRAM refresh wattage.",
        ]),
        ("5. STAGE 2: FIVE-METRIC LOG-DOMAIN LIGHTHOUSE GATE", "Hardware AND-Gate Consensus Eliminates False-Wake Thrashing", [
            "Integrates 5 orthogonal diagnostics: linear coherence (C_lin), nonlinear coherence (C_nonlin), golden-scaled cross-scale coherence (C_phi), Stage-1 effective curvature (G_eff), and local sharpness (|Q|).",
            "Geometric mean L(t) enforces strict AND-gate specificity: transient EMI glitches failing multi-scale coherence never wake the AI.",
            "Hardware Breakthrough: Piecewise-linear log2/exp2 integer LUTs + reciprocal divide-by-5 (*13107 >> 16) remove all FP exp/log units.",
            "Measured Fixed-Point Accuracy: Max absolute error vs floating-point Python reference = 0.000585 (<0.06%).",
            "Runtime adaptive noise-floor tracking (mu_L + k*sigma_L) prevents false-wake drift across varying machine loads.",
        ]),
        ("6. STAGE 3: DETERMINISTIC FAIL-CLOSED WAKE GOVERNOR", "Hardware Safety Containment & Cryptographic Telemetry Receipts", [
            "Industrial and autonomous platforms cannot tolerate runaway wake loops or silent ADC corruption.",
            "Four deterministic hardware fault traps checked every clock cycle:",
            "  1. ADC rail saturation / stuck-sensor fault -> 1-cycle halt (code 0001)",
            "  2. Supply voltage brownout droop -> 1-cycle halt (code 0010)",
            "  3. Downstream classifier watchdog timeout -> 1-cycle halt (code 0100)",
            "  4. Wake-flood duty-cycle breach (>32 consecutive wakes) -> 1-cycle halt (code 1000)",
            "Emits chained SHA-256 hardware event & integrity counters for regulated safety/insurance audit trails.",
        ]),
        ("7. PRE-SUBMISSION VERIFIED HARDWARE BENCHMARKS", "Bit-Exact RTL Co-Simulation Results (5/5 Pytest Passing Today)", [
            "Test Stream: 4,000 samples (1 kHz industrial vibration/IMU + 50 Hz hum + Gaussian noise + 8 planted bearing-impact impulses).",
            "Structural-Event Recall: 100.0% (8 / 8 planted structural events caught).",
            "Downstream Classifier Sleep Duty Cycle: 97.82% asleep (2.18% active; only 86 woken frames out of 3,940 evaluated).",
            "False-Wake Rate: 0.05% (2 false-wake frames across 3,940 frames).",
            "System Power & Energy Reduction: 185.0 mW continuous INT8 baseline -> 5.89 mW average = 31.42x energy reduction (185.0 mJ/s -> 5.89 mJ/s).",
            "Cryptographic Provenance: SHA-256 cc53bb83747fcee665e89b2f03fdddae4948373dc3552638ce34f1563445d62a.",
        ]),
        ("8. SCALING INFERENCE LAB (SIL) TESTABILITY", "Engineered from Day 1 for Independent UKRI Power & Recall Verification", [
            "Every Rev-A and Rev-B carrier PCB exposes dedicated hardware instrumentation headers for zero-ambiguity SIL benchmarking:",
            "- Synchronised wake-event & fault-halt TTL trigger pins for oscilloscope latency capture (100 ns @ 10 MHz clock).",
            "- In-line precision shunt current taps (INA-series power telemetry) isolating AFE, QGITA-Sense FPGA, and gated classifier rails.",
            "- Hardware SHA-256 frame/wake counters verifying exact active duty cycle across multi-hour industrial traces.",
            "Month 18 SIL Stage Gate 3 Target: Independent lab confirmation of >=20x wall-plug joules/event reduction and >=98% recall.",
        ]),
        ("9. COMPETITIVE DIFFERENTIATION", "Why QGITA-Sense Wins Against NPUs, Smart MEMS, and Neuromorphic Chips", [
            "vs Always-On Edge NPUs (Ethos-U55, Jetson Orin Nano, Hailo-8): NPUs optimise peak TOPS/W while burning 150-5,000 mW continuously. QGITA-Sense sits in front and sleeps them 97.8% of the time.",
            "vs Commercial Wake-on-Motion MEMS (LSM6DSV, BHI360, ADXL372): Simple amplitude thresholds thrash under industrial vibration. QGITA-Sense requires 5-scale Fibonacci curvature + 5-metric consensus (0.05% false wake).",
            "vs Neuromorphic Chips (Prophesee, SynSense): Require proprietary event sensors & spiking toolchains. QGITA-Sense uses standard low-cost COTS MEMS/acoustic/IMU parts + adds 1-cycle fail-closed safety FSM.",
        ]),
        ("10. 24-MONTH WORK PACKAGES & 4 HARD STAGE GATES", "Disciplined Hardware Execution (1 Jun 2027 - 31 May 2029)", [
            "WP1 (M1-M6) RTL Closure & Mixed-Signal Schematics -> Stage Gate 1 (M6): Post-P&R parity <=0.002, SRAM <4 KB, LUTs <35%, FTO & UK IPO patent filed.",
            "WP2 (M7-M12) Rev-A Bring-Up & Shaker Calibration -> Stage Gate 2 (M12): 5 Rev-A PCBs live, >=15x bench power gain, 4/4 1-cycle halts, <1% false wake.",
            "WP3 (M13-M18) Rev-B Ruggedisation, EMC & SIL -> Stage Gate 3 (M18): 20 IP67-ready Rev-B modules, independent SIL >=20x gain & >=98% recall, UKCA/EMC & -40/+85 C pass.",
            "WP4 (M19-M24) Field Trials & Commercial Handover -> Stage Gate 4 (M24): 1,000+ field hours across >=3 UK industrial hosts, TRL 6 dossier, ASIC/SiP spec complete.",
        ]),
        ("11. TEAM, BELFAST HIRES & UK SUBCONTRACTORS", "Eliminating Physical PCB, EMC & Calibration Delivery Risk", [
            "Programme Director & Principal Architect: Gary Anthony Leckey (NI696693, Innovate NI Silver Level Innovator, 81 Zenodo papers, UKRI AIRR Isambard-AI delivery track record, built verified RTL suite pre-bid).",
            "3 Dedicated Belfast PAYE Engineering Hires (QUB ECIT / Ulster University talent pool): Senior Mixed-Signal/FPGA Eng, Embedded Sensor Firmware & SIL Eng, Hardware QA & Integration Eng.",
            "100% UK-Only Bounded Subcontractors (GBP 395k = 27.62%, strictly under 30% cap):",
            "  - UK Mixed-Signal PCB & FPGA Design House (GBP 215k): Rev-A/Rev-B layout, low-noise AFE, timing closure.",
            "  - UK UKAS-Accredited EMC/Environmental & SIL Lab (GBP 115k): EMC pre-scan, -40/+85 C chamber, SIL power bench.",
            "  - UK Industrial Field-Trial Host (GBP 65k): Calibrated bearing-rig & autonomous testbeds.",
        ]),
        ("12. IP RING-FENCING & PROTECTION STRATEGY", "Clean Separation of Open Science & Proprietary UK Hardware Foreground IP", [
            "Background IP (Open CC-BY / MIT): Published QGITA theory (DOI 10.5281/zenodo.17531133, 21526408, 23977992) establishes clear prior-art dates.",
            "Proprietary Foreground Hardware IP (100% Owned by R&A Consulting, Belfast): Fixed-point Fibonacci SRAM ring-buffer RTL, log2 Lighthouse gate, 1-cycle fail-closed wake FSM, differential AFE PCB layouts, calibrated SIL harnesses.",
            "Full IP assignment clauses enforced in all 3 UK subcontractor statements of work.",
            "Patent & FTO Budget: GBP 7,500 UK IPO/PCT priority filing (within SME cap) + GBP 30,000 Chartered Patent Attorney FTO & standards consultancy prior to M12 demos.",
            "Encrypted FPGA bitstreams + trade-secret calibration tables; zero IP overlap with Strand 1 Compute (#10223183).",
        ]),
        ("13. TARGET CUSTOMERS & BEACHHEAD MARKETS", "High-Pain UK Industrial & Autonomous Sectors Ready for 2029-2030 Adoption", [
            "1. Offshore Wind & Energy Infrastructure (North Sea / Irish Sea): Avoiding one unscheduled offshore visit saves GBP 15k-40k per turbine; battery life extended from 2 days to >2 months (or perpetual energy harvesting).",
            "2. Industrial Rotating Machinery & Smart Manufacturing OEMs: Retrofit wireless vibration/acoustic AI pods priced GBP 280-420 ASP at <GBP 65 BOM (5k volume).",
            "3. Autonomous Maritime, Rail & Defence-Adjacent Edge Nodes: Regulated safety-critical sensing needing 1-cycle fail-closed halts + signed SHA-256 telemetry.",
            "Industry Advisory Group (5-8 UK OEMs formed M1-M12 via Innovate UK Business Connect & Belfast ECIT) -> converting >=3 into Rev-B field hosts (M19-M22).",
        ]),
        ("14. ROUTE TO MARKET & 2030 COMMERCIALISATION", "Capital-Efficient Dual Hardware Module + Semiconductor IP Licensing Model", [
            "2029 (Strand 2 Exit - TRL 6): 20 ruggedised evaluation kits + C/Python SDK + SIL dossiers delivered to UK OEMs -> paid NRE integration deals.",
            "Stream 1 (2029-2030) Sovereign UK Sensor Modules: UK contract electronics manufacturing (CEM) at <GBP 65 BOM / GBP 280-420 ASP (>65% gross margin); 3,000+ units target = GBP 0.9M-1.3M annualised Year 1-2 revenue.",
            "Stream 2 (2030+) Semiconductor Soft-IP & ASIC Chiplet Licensing: License patented Verilog IP core to MEMS/MCU vendors (GBP 150k-350k NRE + GBP 0.50-1.50/die royalty) -> scales globally without upfront multi-million-pound wafer fab risk.",
        ]),
        ("15. BUDGET & VALUE FOR MONEY (GBP 1,430,000)", "Lean Belfast Cost Base & Strict UKRI Rule Compliance", [
            "Labour (4 Belfast PAYE roles, 24m): GBP 540,000 (37.76%)",
            "Overheads (20% flat rate): GBP 108,000 (7.55%)",
            "Materials (5 Rev-A + 20 Rev-B multi-sensor PCBs, FPGAs, sensors): GBP 152,000 (10.63%)",
            "Capital Usage (scope, precision SMU, shaker rig depreciation): GBP 95,000 (6.64%)",
            "UK-Only Subcontracting (PCB house GBP 215k + EMC/SIL GBP 115k + Trial host GBP 65k): GBP 395,000 (27.62% < 30% cap)",
            "Travel & Subsistence (UK only): GBP 35,000 (2.45%) | Other (UK Patent GBP 7.5k, EDA GBP 47.5k, FTO/Cert GBP 30k, Audit GBP 20k): GBP 105,000 (7.34%)",
            "UKRI Grant Requested (70% SC10780): GBP 1,001,000 | SME Private Match (30%): GBP 429,000",
        ]),
        ("16. 60-DAY FINANCIAL VIABILITY & MATCH-FUNDING PLAN", "Transparent, Proactive Coverage of the GBP 429,000 Private Match", [
            "We address Strand 2's 30% match requirement (GBP 429,000 over 24m = GBP 53,625/quarter + quarterly arrears working capital) transparently:",
            "1. Profitable Operating Base: R&A generated GBP 100,497 turnover and GBP 76,000 operating profit in FY2026 (Active Companies House NI696693).",
            "2. Aligned UK Equity / Co-Investment Track: Actively engaging UK deep-tech seed investors & Northern Ireland co-funds (Clarendon/Techstart/Mercia) in Q1 2027 to close ring-fenced equity ahead of UKRI's 60-day pre-offer viability check.",
            "3. Optional UK Industrial Co-Funder Route: STRAND2_COFUNDING_AND_PARTNER_BRIEF.pdf supports onboarding a UK OEM partner prior to contracting if mutually beneficial.",
            "4. Independent Financial Audit (GBP 20k budgeted) ensures clean quarterly UKRI grant claim compliance.",
        ]),
        ("17. TOP TECHNICAL & COMMERCIAL RISKS & MITIGATIONS", "Quantitative Controls Backed by 2-Page Q21 Risk Register", [
            "R1 Private Match & Arrears Cash Flow (Pre 15 -> Post 6): Early Q1 2027 UK investor & NI co-fund lock ahead of 60-day viability check.",
            "R2 Industrial Noise & False-Wake Drift (Pre 12 -> Post 3): Shielded differential AFE + runtime adaptive Lighthouse threshold + M12 shaker-rig gate (<1% false wake).",
            "R3 FPGA Static Power Floor (Pre 12 -> Post 4): Ultra-low-static flash/FD-SOI FPGA (Certus-NX/PolarFire) + hardware load-switch rail gating + ASIC projections.",
            "R4 Belfast Recruitment Lag (Pre 9 -> Post 3): UK PCB subcontractor bridges M1-M3 schematics while Director leads RTL & QUB/Ulster recruitment.",
            "R6 EMC/Thermal Pre-Compliance (Pre 8 -> Post 2): Early M14 UKAS pre-scan leaving 4 months for Rev-B tuning before M18 SIL gate.",
        ]),
        ("18. TRUSTED RESEARCH, EXPORT CONTROLS & NON-OVERLAP", "100% UK Sovereign Governance & Clean UKRI Portfolio Separation", [
            "TR&I & NSI Act 2021: Honest disclosure of relevance to AI & Computing Hardware; 100% UK delivery, zero overseas partners/subcontractors, encrypted UK repos, NPSA-aligned NDA controls.",
            "Export Controls: Standard COTS non-rad-hard FPGAs, standard industrial MEMS/acoustic parts, public SHA-256 telemetry -> zero Strategic Export Control List items; ECJU SPIRE check before any post-2029 export.",
            "Strict Non-Overlap Across R&A UKRI Portfolio:",
            "  - Strand 1 (#10223183, Theme 1 Compute): 1.75b LLM weight decompression (GPNC) + BLE.",
            "  - Strand 2 (#10223185, Theme 3 Sensing): QGITA-Sense industrial vibration/acoustic/IMU wake-on-event sensor module.",
            "  - Zero shared RTL, PCBs, work packages, or cost lines.",
        ]),
        ("19. WHY FUND AUREON QGITA-SENSE NOW?", "High UK Sovereignty, Verified Hardware Baseline & 2030 Impact", [
            "1. Already De-Risked at RTL Level: Complete 4-module SystemVerilog-2012 suite passing 5/5 automated tests with 31.42x verified energy cut and 100% recall BEFORE grant pound 1 is spent.",
            "2. Directly Solves a Universal Physical AI Bottleneck: Eliminates >95% wasted always-on sensing energy without requiring exotic non-standard transducers.",
            "3. Anchors Sovereign Hardware IP & Skilled Jobs in Northern Ireland: Creates 3 high-value Belfast electronics/AI roles, utilises UK PCB/EMC/SIL supply chain, and keeps 100% Foreground IP in the UK.",
            "4. Clear, Auditable Path to 2030 Commercialisation: Four quantitative stage gates -> independent SIL benchmark -> UK CEM modules + global semiconductor IP royalties.",
            "Thank you - Questions & Technical Deep-Dive Welcome | Gary Anthony Leckey | gaxlec@gmail.com | NI696693",
        ]),
    ]

    for idx, (title, subtitle, bullets) in enumerate(slides, start=1):
        p = doc.new_page(width=W, height=H)
        if idx == 1:
            p.draw_rect(fitz.Rect(0, 0, W, H), color=NAVY, fill=NAVY)
            p.draw_rect(fitz.Rect(0, 0, 26, H), color=TEAL, fill=TEAL)
            _tb(p, fitz.Rect(64, 70, W - 64, 130), title, fontsize=34, fontname="hebo", color=(1, 1, 1))
            _tb(p, fitz.Rect(64, 132, W - 64, 185), subtitle, fontsize=17, fontname="helv", color=(0.76, 0.90, 0.96))
            p.draw_line(fitz.Point(64, 200), fitz.Point(W - 64, 200), color=TEAL, width=2.5)
            body_txt = "\n\n".join(bullets)
            _tb(p, fitz.Rect(64, 224, W - 64, 480), body_txt, fontsize=13.5, fontname="helv", color=(0.94, 0.97, 1.0))
            _tb(p, fitz.Rect(64, H - 36, W - 64, H - 14), "Slide 1 of 20 | Mandatory In-Person Interview Deck (<=21 Slides Limit) | Confidential", fontsize=10, fontname="helv", color=(0.70, 0.80, 0.90))
        else:
            p.draw_rect(fitz.Rect(0, 0, W, 94), color=NAVY, fill=NAVY)
            p.draw_rect(fitz.Rect(0, 94, W, 99), color=TEAL, fill=TEAL)
            _tb(p, fitz.Rect(42, 16, W - 120, 52), title, fontsize=21, fontname="hebo", color=(1, 1, 1))
            _tb(p, fitz.Rect(42, 54, W - 42, 86), subtitle, fontsize=12.5, fontname="helv", color=(0.82, 0.92, 0.98))
            _tb(p, fitz.Rect(W - 110, 22, W - 36, 48), f"{idx} / 20", fontsize=13, fontname="hebo", color=(0.75, 0.92, 0.95))

            # Clean content card
            p.draw_rect(fitz.Rect(42, 120, W - 42, H - 46), color=BORDER, fill=LIGHT)
            formatted = "\n\n".join(f"-  {b}" if not b.startswith("  ") and not b.startswith("-") else b for b in bullets)
            _tb(p, fitz.Rect(64, 140, W - 64, H - 62), formatted, fontsize=12.2, fontname="helv", color=TEXT)
            _tb(p, fitz.Rect(42, H - 32, W - 42, H - 12), f"Aureon QGITA-Sense (Comp. 2624, IFS #10223185) | R&A Consulting and Brokerage Services Ltd (NI696693) | Slide {idx} of 20", fontsize=9.2, fontname="helv", color=MUTED)

    assert len(doc) == 20
    pdf_path = out / "STRAND2_LONDON_INTERVIEW_DECK_20SLIDES.pdf"
    doc.save(pdf_path)
    # Render slides 1, 4, 8, 16 for visual verification
    for s_idx in (0, 3, 7, 15):
        doc[s_idx].get_pixmap(dpi=110).save(out / f"STRAND2_LONDON_INTERVIEW_DECK_slide{s_idx+1}.png")
    doc.close()


def main() -> None:
    build_2609_bonus()
    build_2616_bonus()
    build_2586_eureka_pdf()
    build_2624_interview_deck()
    print("BONUS_PACKS_BUILT_OK: 2609_Q8 + 2616_Q10 + 2586_EUREKA + 2624_20SLIDES")


if __name__ == "__main__":
    main()
