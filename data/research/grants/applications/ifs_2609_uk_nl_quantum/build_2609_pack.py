"""Build, validate, and render Competition 2609 (UK-NL Quantum Technology 2026) full pack.

Generates:
  - UK_NL_QUANTUM_IFS_DRAFT.json & .md (strict UK English, 0 URLs, 0 < > -> escapes, exact word limits)
  - 2609_Q13_GANTT_PROJECT_PLAN_APPENDIX.pdf (MANDATORY 2-page A4 Gantt & WP Plan + PNGs)
  - 2609_Q14_RISK_REGISTER_APPENDIX.pdf (MANDATORY 2-page A4 Risk Register + PNGs)
  - 2609_NL_QUANTUM_PARTNER_BRIEF.pdf (1-page A4 technical pitch for Dutch quantum SMEs + PNG)
  - 2609_NL_PARTNER_OUTREACH_DRAFTS.md (draft-only outreach emails for Delft/Eindhoven/Twente SMEs)
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, Tuple

import pymupdf as fitz

ROOT = Path(r"C:\Users\Alfie\.gemini\antigravity\scratch\Aureon-OS")
OUT_DIR = ROOT / "data" / "research" / "grants" / "applications" / "ifs_2609_uk_nl_quantum"
OUT_DIR.mkdir(parents=True, exist_ok=True)
RECEIPT = json.loads(
    (ROOT / "hardware" / "quantum_qgita_readout" / "QUANTUM_READOUT_VERIFICATION_RECEIPT.json").read_text(encoding="utf-8")
)

FORBIDDEN_URL_RE = re.compile(r"(https?://|www\.|\.gov\.uk|\.org\b|\.com\b|\.nl\b|\.io\b)", re.IGNORECASE)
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
RED = (0.72, 0.15, 0.15)
AMBER = (0.75, 0.45, 0.05)
GREEN = (0.10, 0.48, 0.25)


def _wc(s: str) -> int:
    return len(re.findall(r"\S+", s.strip()))


def _tb(page: fitz.Page, rect: fitz.Rect, text: str, **kwargs) -> None:
    clean = (
        text.replace("\u2014", " - ").replace("\u2013", "-")
        .replace("\u2019", "'").replace("\u2018", "'")
        .replace("\u201c", '"').replace("\u201d", '"')
    )
    rc = page.insert_textbox(rect, clean, **kwargs)
    if rc < 0:
        raise RuntimeError(f"PDF overflow (rc={rc}) rect={rect} text={clean[:60]!r}")


def build_draft() -> Dict[str, object]:
    box_fid = f"{RECEIPT['boxcar_readout_fidelity']*100:.2f}"
    qg_fid = f"{RECEIPT['qgita_readout_fidelity']*100:.3f}"
    err_red = f"{RECEIPT['readout_error_reduction_pct']:.2f}"
    chsh_b = f"{RECEIPT['chsh_bell_s_boxcar']:.4f}"
    chsh_q = f"{RECEIPT['chsh_bell_s_qgita']:.4f}"
    sha16 = RECEIPT["receipt_sha256"][:16]

    sections: Dict[str, Tuple[str, int]] = {
        "application_title": (
            "Aureon-NL QGITA-Readout: Deterministic Real-Time Qubit Trajectory Discrimination and Pulse-Safety Control Electronics",
            25,
        ),
        "project_summary": (
            "Aureon-NL QGITA-Readout is a 24-month UK-Netherlands bilateral industrial research project developing deterministic, ultra-low-latency FPGA qubit readout discrimination and cryogenic pulse-safety control electronics for second-generation superconducting and spin quantum processors. "
            "Led in the United Kingdom by R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland) alongside an independent Netherlands quantum hardware business partner (applying in parallel to RVO; partner confirmation finalised prior to submission), the consortium targets two core competition themes: manufacturing and assembly of enabling quantum control electronics and hybrid quantum-classical workflows.\n\n"
            "State-of-the-art superconducting and semiconductor spin qubits suffer from mid-readout T1 energy relaxation jumps during 500 to 1,200 ns dispersive measurement pulses, causing standard boxcar matched-filter integrators to misclassify excited states and degrade Bell entanglement visibility and fault-tolerant syndrome decoding. "
            "Aureon-NL QGITA-Readout introduces a three-layer proprietary UK FPGA architecture integrated directly onto Dutch open-architecture quantum control electronics and cryogenic testbeds: (1) a 500 MSPS Q1.15 streaming IQ matched-filter demodulator exposing partial trajectory integrals every 32 ns; "
            "(2) a real-time Fibonacci-spaced trajectory curvature discriminator (adapted from our published QGITA structural-event framework, DOI 10.5281/zenodo.17531133) that detects mid-measurement T1 relaxation inflections in hardware without neural-network latency; and "
            "(3) a deterministic single-cycle fail-closed cryogenic pulse-safety and conditional-reset finite-state machine halting RF overdrive or thermal faults in 2 ns inside a bounded 240 ns mid-circuit feed-forward loop.\n\n"
            f"Pre-project bit-exact RTL co-simulation over 4,000 dispersive shots (SHA-256 receipt {sha16}) demonstrates single-shot readout fidelity rising from {box_fid} per cent (boxcar baseline) to {qg_fid} per cent ({err_red} per cent assignment-error reduction) and two-qubit Bell/CHSH visibility rising from S = {chsh_b} to S = {chsh_q} (exceeding the classical bound of 2.0). "
            "UK eligible costs total GBP 380,000 (GBP 266,000 UKRI grant at 70 per cent; 17.89 per cent UK subcontracting under the 20 per cent cap) paired with balanced Dutch partner effort.",
            400,
        ),
        "public_description": (
            "Second-generation quantum computers and quantum sensors exploit fragile quantum superposition and entanglement to solve chemistry, materials, cryptography, and metrology problems intractable for classical machines. "
            "However, reading out the state of a quantum bit accurately and fast enough to trigger real-time error-correction pulses remains one of the hardest hardware bottlenecks in scaling from tens to hundreds of physical qubits. "
            "During a typical one-microsecond readout pulse, an excited qubit can decay to its ground state mid-measurement, fooling standard electronic integrators and injecting errors directly into quantum error-correction cycles.\n\n"
            "Aureon-NL QGITA-Readout unites Belfast-based R&A Consulting and Brokerage Services Ltd with an independent Netherlands quantum hardware partner to engineer, fabricate, and cryogenically validate a deterministic real-time qubit trajectory discriminator and pulse-safety FPGA controller. "
            "By analysing multi-scale geometric curvature along partial IQ readout trajectories every 32 nanoseconds directly inside room-temperature control electronics, the module identifies mid-readout relaxation jumps on the fly and triggers conditional qubit reset pulses within 240 nanoseconds while protecting delicate millikelvin cryostats against microwave overdrive faults.\n\n"
            "Over 24 months, the bilateral UK-Netherlands team will co-design, benchmark, and verify the hardware on real second-generation cryogenic quantum hardware in the Netherlands, creating open-architecture UK control IP, strengthening UK-Netherlands quantum supply chains, and opening a direct commercial route into European and global quantum computing and sensing laboratories.",
            400,
        ),
        "scope": (
            "Aureon-NL QGITA-Readout sits squarely within the scope of UK-Netherlands Co-Innovation for Quantum Technology 2026, addressing second-generation quantum technologies that directly exploit quantum superposition and entanglement across two official themes: (1) Enabling quantum hardware control electronics and (2) Hybrid quantum-classical mid-circuit feed-forward workflows.\n\n"
            "Second-Generation Quantum Focus: The project directly improves dispersive single-shot projective readout fidelity, mid-circuit conditional qubit reset, and two-qubit Bell/CHSH entanglement verification (S well above 2.0) on superconducting transmon or semiconductor spin quantum processors. "
            "It is not classical computing or post-quantum software cryptography: the deliverable is deterministic low-latency physical FPGA readout and pulse-safety hardware operating directly inside the closed quantum measurement-and-feedback loop.\n\n"
            "Bilateral UK-Netherlands Synergy: The United Kingdom lead (R&A Consulting and Brokerage Services Ltd, Belfast) contributes proprietary real-time trajectory-discrimination RTL, deterministic fail-closed cryogenic safety logic, and automated hardware verification tooling (UK costs GBP 380,000, requesting GBP 266,000 UKRI grant at 70 per cent). "
            "Our independent Netherlands for-profit quantum hardware partner (applying in parallel to RVO; illustrative NL effort EUR 350,000, keeping UK/NL country cost share balanced near 56/44 per cent, well below the 70 per cent single-country cap) contributes open-architecture quantum control cluster integration, cryogenic RF front-end interfaces, and millikelvin QPU/sensor bench validation.\n\n"
            "Strict Non-Overlap Declaration: This bilateral quantum control electronics project is 100 per cent distinct from all other UKRI bids by R&A. "
            "Our Strand 1 AI bid addresses 1.75-bit classical LLM weight compression over BLE; our Strand 2 AI bid addresses industrial vibration/IMU sensing; our Frontier AI and Controllable AI bids address software governance and causal learning. "
            "Zero RTL modules, zero testbeds, zero work packages, and zero costs overlap.",
            400,
        ),
        "q1_applicant_location": (
            "UK Lead SME: R&A Consulting and Brokerage Services Ltd (NI696693), 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX, United Kingdom. "
            "UK Subcontractor (17.89 per cent of UK costs, strictly under 20 per cent cap): UK RF/FPGA hardware integration house located in the United Kingdom (Northern Ireland / Great Britain). "
            "Netherlands Partner: Independent Netherlands for-profit quantum hardware SME (Delft / Eindhoven / Twente quantum ecosystem, registered in the Netherlands and applying concurrently to RVO; final legal name and KvK number entered upon consortium signature prior to 9 February 2027).",
            400,
        ),
        "q2_animal_testing": ("No", 5),
        "q3_permits_and_licences": ("Not applicable", 10),
        "q4_international_collaboration": (
            "This is a mandatory bilateral UK-Netherlands collaborative industrial research project jointly supported by Innovate UK (United Kingdom) and RVO (Netherlands Enterprise Agency). "
            "R&A Consulting and Brokerage Services Ltd (Belfast, Northern Ireland) leads the UK work packages (RTL design, fixed-point trajectory discriminator verification, fail-closed pulse-safety FSM, and UK hardware bench testing), representing approximately 56 per cent of combined bilateral costs (strictly below the 70 per cent single-country limit). "
            "Our independent, unlinked Netherlands for-profit quantum SME partner leads the Dutch work packages funded via RVO (control-cluster backplane integration, cryogenic coaxial RF loopback, and real multi-qubit dispersive readout validation on Dutch cryogenic quantum hardware), representing approximately 44 per cent of combined bilateral costs. "
            "All UK subcontracting (GBP 68,000 = 17.89 per cent of UK costs) is procured strictly within the United Kingdom with zero overseas subcontracting.",
            400,
        ),
        "q5_export_licence": ("No", 5),
        "q6_trusted_research_and_innovation": (
            "This project relates to UKRI Trusted Research and Innovation (TR&I) Principles because enabling quantum control electronics sits within the Quantum Technologies sensitive sector of the 17 areas of the UK National Security and Investment (NSI) Act 2021, and quantum computing hardware can carry long-term dual-use relevance across civil scientific simulation and strategic communications or sensing. "
            "The collaboration is strictly bilateral between the United Kingdom and the Netherlands (a NATO, Five-Eyes-adjacent allied European partner under RVO/UKRI joint oversight), with zero third-country partners or overseas subcontractors.\n\n"
            "Export Control Assessment: Under UK Strategic Export Control guidance (specifically Military and Dual-Use Category 3/4 thresholds for quantum computers), current UK/Wassenaar quantum export controls apply to complete quantum computers exceeding 34 physical qubits with error rates below stringent CNOT thresholds. "
            "Our project develops room-temperature classical FPGA readout-discrimination and pulse-safety firmware/hardware tested on small-scale academic/SME 2-to-16-qubit Dutch testbeds; accordingly, zero controlled quantum computers or UK Strategic Export Control List items are manufactured or exported, and no export control licence is required during project execution. "
            "Prior to any post-2029 commercial shipment of high-channel-count readout controllers, R&A and our Dutch partner will complete formal ECJU SPIRE and Dutch CDIU export-control screening. "
            "All bilateral RTL repositories enforce signed provenance, role-based access, and NPSA Trusted Research governance.",
            400,
        ),
        "q7_need_or_challenge": (
            "Second-generation superconducting and semiconductor spin quantum processors face an acute measurement-and-feedback bottleneck on the path from noisy intermediate-scale devices to fault-tolerant logical qubits. "
            "Quantum error correction (such as surface and colour codes) requires repeated mid-circuit stabiliser measurements with single-shot assignment errors well below 1 per cent and conditional feed-forward reset latencies under 300 nanoseconds.\n\n"
            "In real millikelvin quantum hardware, however, readout pulses lasting 500 to 1,200 nanoseconds compete directly against finite qubit energy-relaxation times (T1 of 15 to 80 microseconds). "
            "Standard room-temperature FPGA readout electronics integrate complex I/Q resonator waveforms using linear boxcar or static matched filters. "
            "Whenever an excited qubit (state 1) decays to its ground state (state 0) halfway through the measurement window, linear integration averages the two states together and misassigns the shot as ground state 0. "
            "Even on flagship systems such as Google Willow (0.77 per cent readout error) and IBM Heron r3 (0.39 per cent), readout errors remain comparable to or larger than two-qubit gate errors, directly degrading Bell/CHSH entanglement fidelity and forcing higher physical qubit overhead.\n\n"
            "Attempting to solve mid-readout decay using host-CPU machine learning or deep neural networks adds microseconds of PCIe round-trip latency—exceeding qubit coherence windows and breaking real-time mid-circuit reset. "
            "Simultaneously, commercial readout clusters lack deterministic hardware pulse-safety supervision capable of halting microwave overdrive or thermal quench anomalies in a single FPGA clock cycle. "
            "European and UK quantum hardware integrators urgently need lightweight, deterministic, sub-250-nanosecond FPGA trajectory discriminators that recover T1 jump errors on chip and integrate cleanly into open-architecture Dutch-UK quantum control stacks.",
            400,
        ),
        "q8_approach_and_innovation": (
            "Aureon-NL QGITA-Readout solves the mid-readout T1 decay and feedback-latency bottleneck through a novel three-layer deterministic FPGA architecture co-integrated with Dutch open-architecture quantum control electronics.\n\n"
            "Technical Innovation (Three Proprietary UK RTL Layers):\n"
            "1. Streaming Q1.15 IQ Matched-Filter Demodulator (iq_matched_demodulator.sv): Processes 500 MSPS dispersive resonator ADC streams in fixed point, emitting running partial trajectory projections every 16 samples (32 ns) with zero external DRAM accesses.\n"
            "2. Real-Time Fibonacci-Spaced Trajectory Jump Discriminator (qgita_jump_discriminator.sv): Adapts our published QGITA multi-scale temporal curvature framework (DOI 10.5281/zenodo.17531133) directly to quantum measurement trajectories. "
            "Instead of waiting solely for the final boxcar integral or invoking slow neural inference, the module evaluates discrete trajectory slope inflections across Fibonacci-spaced slice ratios (slices 3, 5, 8, and 13) in parallel integer logic. "
            "When an initially excited state-1 trajectory exhibits a sharp negative curvature kink matching a T1 relaxation jump, the discriminator authenticates and preserves the true initial excited state within 2 clock cycles of window completion.\n"
            "3. Deterministic Single-Cycle Cryogenic Pulse-Safety and Reset FSM (deterministic_syndrome_fsm.sv): Issues conditional pi-pulse reset triggers inside a guaranteed 240 ns closed-loop envelope while hard-halting microwave/optical drive in exactly 1 clock cycle (2 ns at 500 MHz) upon RF overdrive, cryostat thermal alert, or feedback deadline breach.\n\n"
            f"Verified Pre-Project Baseline (receipt {sha16}): Over 4,000 simulated dispersive shots (1.024 us window, T1 = 18 us, HEMT noise), QGITA-Readout lifts single-shot fidelity from {box_fid} per cent (boxcar) to {qg_fid} per cent—slashing assignment error by {err_red} per cent (from 1.65 per cent to 0.675 per cent) and boosting two-qubit Bell/CHSH visibility from S = {chsh_b} to S = {chsh_q}. "
            "In Months 1 to 24, our Dutch partner integrates the IP onto physical quantum control clusters and validates multi-qubit entanglement readout inside a live millikelvin dilution refrigerator.",
            400,
        ),
        "q9_team_and_resources": (
            "The bilateral consortium pairs Belfast-based real-time signal-architecture and deterministic RTL engineering with world-leading Netherlands quantum hardware and cryogenic testbed infrastructure.\n\n"
            "UK Lead Team (R&A Consulting and Brokerage Services Ltd, Belfast): Director Gary Anthony Leckey (ORCID 0009-0004-2792-4649, Innovate NI Silver Level Innovator) leads UK systems architecture and algorithm-to-RTL translation, building on 81 Zenodo technical publications including QGITA structural-event detection (DOI 10.5281/zenodo.17531133) and published noisy quantum-processor benchmarks (DOI 10.5281/zenodo.24781297, benchmarking against Quantinuum Helios, Google Willow, and IBM Heron r3). "
            "Ahead of submission, Gary engineered and verified the complete 4-module SystemVerilog-2012 Aureon-NL QGITA-Readout RTL suite and 4,000-shot dispersive simulation testbench.\n\n"
            "UK Project Hires and Subcontractor: The UK budget (GBP 380,000) funds Gary (0.5 FTE, 24m) plus one dedicated Senior UK FPGA/DSP Engineer (1.0 FTE, 22m, recruited from Belfast's QUB ECIT / UK quantum electronics pool) and one bounded UK RF/FPGA Hardware Integration Subcontractor (GBP 68,000 = 17.89 per cent of UK costs, strictly under the 20 per cent cap) responsible for high-speed JESD204B/ADC carrier bring-up and automated timing sign-off.\n\n"
            "Netherlands Partner Resources (RVO Parallel Application): Our independent Netherlands for-profit quantum hardware SME partner (Delft/QuTech or Eindhoven/Twente open-architecture quantum ecosystem) provides room-temperature modular quantum control hardware, cryogenic dilution-refrigerator access, calibrated superconducting or spin QPU test chips, and Dutch quantum experimental physicists. "
            "Combined resources avoid duplicating costly cryostats in Belfast while granting Dutch control-electronics hardware a differentiated UK real-time discrimination IP module.",
            400,
        ),
        "q10_market_awareness": (
            "The global quantum computing and sensing hardware control-electronics market is expanding rapidly as national quantum centres, cloud QPU operators, and defence/pharma R&D labs scale from 10-qubit prototypes to 100-to-1,000-qubit logical-qubit demonstrators between 2027 and 2032. "
            "Room-temperature microwave/optical control and readout stacks typically represent 15 to 25 per cent of total quantum computer capital expenditure—an addressable global control-electronics sub-market exceeding GBP 350 million annually by 2030.\n\n"
            "Market Dynamics and Competitor Landscape: Leading control-electronics vendors—including Qblox (Netherlands), Zurich Instruments (Switzerland), Quantum Machines (Israel), and Keysight (USA)—compete fiercely on channel density, phase noise, and real-time feed-forward latency. "
            "While Quantum Machines and Zurich Instruments offer programmable FPGA pulse sequencers and basic weighted-integration discriminators, handling mid-readout T1 decay and multi-scale non-Gaussian amplifier glitches typically requires custom user-coded ML pipelines that consume large FPGA DSP arrays or break sub-250 ns timing determinism.\n\n"
            "Target Customer Segments: (1) Open-architecture quantum control-cluster OEMs in the Netherlands, UK, and EU seeking drop-in high-fidelity readout IP cores to differentiate their hardware racks; (2) National quantum testbeds (UK National Quantum Computing Centre at Harwell, Quantum Delta NL, European EuroHPC quantum hubs); and (3) Commercial superconducting, spin, and NV-centre quantum sensor developers requiring real-time deterministic readout verification. "
            "Both UK and Dutch ecosystems have formally prioritised open-architecture modular supply chains, creating immediate commercial pull for interoperable UK-NL readout IP.",
            400,
        ),
        "q11_outcomes_and_route_to_market": (
            "By Month 24 (May 2029), Aureon-NL QGITA-Readout will deliver a cryogenically validated, open-architecture FPGA readout-discrimination and pulse-safety IP core plus reference hardware card achieving verified sub-1 per cent single-shot assignment error, sub-240 ns closed-loop conditional reset latency, and documented Bell/CHSH visibility uplift on physical Dutch quantum hardware.\n\n"
            "Joint Exploitation and Commercialisation Model (2029 to 2032):\n"
            "1. OEM Firmware / Soft-IP Core Licensing (UK Lead Revenue): R&A Consulting and Brokerage Services Ltd owns 100 per cent of the UK Foreground RTL IP (iq_matched_demodulator, qgita_jump_discriminator, deterministic_syndrome_fsm) and licenses encrypted FPGA IP bitstreams/cores to our Dutch hardware partner (on agreed preferred consortium terms) and third-party European/UK quantum control vendors via annual per-rack seat licences (GBP 4,000 to GBP 8,000 per control cluster) plus NRE integration fees (GBP 45,000 to GBP 90,000).\n"
            "2. Joint Hardware Bundle Sales (Dutch Partner Channel): Our Dutch partner integrates QGITA-Readout as a premium high-fidelity readout option across its international quantum control and diagnostic hardware catalogue, accelerating immediate access to over 100 global quantum laboratories without R&A having to build a standalone global hardware sales force.\n"
            "3. UK National Testbed Adoption: Deploy reference evaluation modules at UK NQCC (Harwell) and Northern Ireland / UK university quantum labs during Months 18 to 24 as sovereign reference customers.\n\n"
            "IP Protection: Background theory remains open CC-BY (ORCID 0009-0004-2792-4649); UK Foreground RTL is protected via UK IPO/EPO patent filings (GBP 7,500 SME IP budget), encrypted bitstreams, and a formal Bilateral Consortium Collaboration Agreement defining clean UK/NL foreground IP ownership and cross-licensing prior to project kick-off.",
            400,
        ),
        "q12_wider_impacts": (
            "Aureon-NL QGITA-Readout delivers measurable economic, technological, regional, and sustainability benefits across both the United Kingdom and the Netherlands:\n\n"
            "1. UK-Netherlands Sovereign Quantum Supply Chain: By pairing Northern Ireland real-time digital-hardware IP with Netherlands open-architecture quantum control and cryogenic engineering, the project strengthens European technological sovereignty in enabling quantum electronics and reduces dependence on vertically integrated non-European proprietary control stacks.\n"
            "2. Northern Ireland Deep-Tech Growth: Anchors high-value quantum electronics R&D and skilled FPGA/DSP engineering employment in Belfast (BT12 4HX), expanding Northern Ireland's contribution to the UK National Quantum Strategy alongside Queen's University Belfast quantum optics and ECIT electronics graduates.\n"
            "3. Energy and Cryogenic Efficiency Impact: Higher single-shot readout fidelity directly reduces the number of measurement repetitions (shots) and physical ancilla qubits required to achieve a target logical error rate. "
            "Cutting readout assignment error by over 50 per cent lowers total dilution-refrigerator runtime (typically 10 to 15 kW continuous electrical load per cryostat) and room-temperature rack power consumption per quantum computation, reducing carbon footprint across European quantum data centres.\n"
            "4. Open Scientific Standards: Anonymised readout-trajectory benchmark datasets and deterministic latency verification methodologies will be published jointly with UK NQCC and Quantum Delta NL communities after patent priority filing, raising verification rigour across the wider quantum metrology sector.",
            400,
        ),
        "q13_project_management": (
            "The 24-month bilateral programme (1 June 2027 to 31 May 2029) is structured into five tightly synchronised UK-Netherlands Work Packages detailed in the mandatory 2-page Gantt Chart and Project Plan appendix:\n\n"
            "WP1 (Months 1 to 4) — Bilateral Interface Specification and Consortium Agreement: Lock cryogenic IQ ADC interface specs, AXI-Stream/backplane timing budgets, and bilateral IP Collaboration Agreement. Milestone M4: Signed Interface Control Document (ICD).\n"
            "WP2 (Months 4 to 10) — UK RTL Closure, Fixed-Point Verification, and UK IPO Patent Filing: Synthesise and close 500 MHz timing on target FPGA silicon, verify sub-240 ns closed-loop simulation against synthetic and recorded Dutch cryogenic IQ traces, and file UK priority patent. Milestone M10: Zero-error post-P&R RTL sign-off.\n"
            "WP3 (Months 9 to 15) — Room-Temperature Hardware Loopback and Control-Cluster Integration: UK subcontractor delivers high-speed ADC/FPGA integration card; bilateral engineering sprint integrates QGITA-Readout onto the Dutch partner's modular control cluster. Milestone M15: Verified 2 ns pulse-safety halt and sub-240 ns electrical loopback.\n"
            "WP4 (Months 15 to 21) — Live Millikelvin Cryogenic QPU Benchmarking (Netherlands): Run head-to-head single-shot fidelity, active conditional reset, and two-qubit Bell/CHSH visibility trials inside the Dutch dilution-refrigerator testbed. Milestone M21: Verified assignment-error reduction of at least 30 per cent over boxcar baseline on real qubits.\n"
            "WP5 (Months 20 to 24) — Commercial SDK Packaging, NQCC Demonstration, and Bilateral Exploitation Handover: Deliver customer-ready encrypted FPGA IP core, calibration API, joint benchmark white paper, and UK/NL licensing schedule. Milestone M24: Commercial TRL 6 release.\n\n"
            "Governance: Bi-weekly UK-NL engineering stand-ups, quarterly Joint Steering Committee milestone reviews, shared Git/CI deterministic verification receipts, and transparent UK/RVO cost tracking.",
            400,
        ),
        "q14_risks": (
            "Our bilateral technical, commercial, and consortium risks are proactively managed through quantitative stage gates detailed in the attached mandatory 2-page Risk Register appendix:\n\n"
            "1. Cryogenic Qubit Drift and Amplifier Noise Mismatch (High Impact, Medium Likelihood): Real HEMT/TWPA readout trajectories differ from clean Gaussian simulations due to resonator ring-up transients and slow IQ-plane phase drift. "
            "Mitigation: Capture real anonymised Dutch IQ traces in WP1 (Month 3) to calibrate fixed-point Fibonacci slope thresholds before RTL freeze; incorporate runtime auto-calibration registers updated every 60 seconds.\n"
            "2. 500 MHz FPGA Timing Closure and Sub-240 ns Latency Budget (High Impact, Medium Likelihood): Adding trajectory-curvature logic could breach closed-loop timing margins on multi-channel readout boards. "
            "Mitigation: Keep discriminator strictly multiplier-free using integer shift/add taps over 32-slice registers; pre-verify timing with UK FPGA subcontractor in WP2 before hardware spin.\n"
            "3. Dilution-Refrigerator Cooldown Scheduling Delays (Medium Impact, Medium Likelihood): Cryostat maintenance or QPU chip yield issues in the Netherlands could delay WP4 testing. "
            "Mitigation: Build a realistic room-temperature RF arbitrary-waveform cryogenic emulator in WP3 (Month 12) so full hardware verification completes independently while scheduling dual cooldown windows in Months 15 and 18.\n"
            "4. Bilateral Funding Synchronisation and SME Match Liquidity (Medium Impact, Low-Medium Likelihood): Parallel Innovate UK and RVO contracting timelines or R&A's GBP 114,000 match (30 per cent over 24m = GBP 14,250/qtr) require disciplined cash management. "
            "Mitigation: Align start date to June 2027 with 90-day buffer, fund R&A's modest GBP 14,250/quarter match comfortably from retained operating profits (FY2026 operating profit GBP 76,000), and lock bilateral Consortium Agreement before kick-off.",
            400,
        ),
        "q15_added_value": (
            "Public UKRI and RVO co-investment is essential and delivers clear additionality that neither R&A Consulting and Brokerage Services Ltd nor its Dutch quantum hardware partner could achieve alone or through private equity alone.\n\n"
            "Why Bilateral Public Co-Funding Is Required: As a specialist Belfast micro SME, R&A possesses deep algorithmic and real-time FPGA hardware IP (already verified in simulation), but lacks direct access to multi-million-pound millikelvin dilution refrigerators, superconducting/spin QPU fabrication lines, and commercial room-temperature quantum control clusters. "
            "Conversely, Netherlands quantum control and QPU SMEs focus engineering bandwidth on core RF synthesis, cryo-packaging, and scaling qubit counts rather than building bespoke multi-scale temporal curvature discriminators and deterministic fail-closed pulse-safety state machines. "
            "Without coordinated UKRI/RVO grant intervention, cross-border integration risk and 24-month cryogenic validation horizons would force both SMEs to defer this high-risk industrial research in favour of incremental short-term product updates.\n\n"
            "Value Created for the UK: A GBP 266,000 UKRI investment unlocks approximately EUR 350,000 of matched Dutch R&D and millikelvin testbed access that would cost over GBP 1.5 million to replicate independently in the UK, creates high-skill Northern Ireland quantum-electronics employment, retains 100 per cent UK ownership of patented readout-discrimination Foreground IP, and embeds UK software/RTL IP directly inside internationally exported European quantum control hardware.",
            400,
        ),
        "q16_costs_and_value_for_money": (
            "Total UK eligible project costs are GBP 380,000 across 24 months, requesting GBP 266,000 in Innovate UK grant funding (70 per cent micro-SME Industrial Research rate) with GBP 114,000 private SME match funded comfortably from R&A's retained operating profits (GBP 76,000 operating profit in FY2026, averaging only GBP 14,250 match per quarter).\n\n"
            "UK Cost Breakdown (100 per cent aligned to WP1 to WP5):\n"
            "- Labour (GBP 210,000): Programme Director / Principal Architect (0.5 FTE x 24m = GBP 80,000) + Senior UK FPGA/DSP Engineer (1.0 FTE x 22m = GBP 130,000), benchmarked to Belfast/UK electronics market rates.\n"
            "- Overheads (GBP 42,000): Standard Innovate UK 20 per cent flat rate on labour.\n"
            "- Materials (GBP 24,000): High-speed RFSoC/FPGA development kits, ADC loopback mezzanine cards, low-noise coaxial RF fixtures, and calibration attenuators.\n"
            "- Capital usage (GBP 14,000): Usage depreciation of local FPGA synthesis server and RF signal analyser.\n"
            "- UK Subcontracting (GBP 68,000 = 17.89 per cent of UK costs, strictly under the 20 per cent competition cap): Fixed-milestone UK RF/FPGA integration house for high-speed JESD204B/ADC interface bring-up and timing sign-off (zero overseas subcontracting).\n"
            "- Travel and subsistence (GBP 12,000): Bilateral UK-Netherlands technical integration visits (Delft/Eindhoven), WP4 cryogenic test runs, and UK NQCC (Harwell) demonstrations.\n"
            "- Other costs (GBP 10,000): UK IPO/EPO priority patent filing (GBP 7,500 within SME IP cap) + commercial FPGA synthesis licence (GBP 2,500).\n\n"
            "Value for Money: Every GBP 1 of UKRI grant leverages Dutch cryogenic R&D infrastructure worth over GBP 1.5M, delivers verified sub-1 per cent readout IP with global OEM licensing leverage, and adheres strictly to the 20 per cent UK subcontracting cap and sub-70 per cent national cost-share rule.",
            400,
        ),
    }

    audit = []
    for key, (text, max_w) in sections.items():
        wc = _wc(text)
        if wc > max_w:
            raise ValueError(f"2609 {key} word overflow: {wc} > {max_w}")
        if FORBIDDEN_URL_RE.findall(text):
            raise ValueError(f"2609 {key} URL hit: {FORBIDDEN_URL_RE.findall(text)}")
        if FORBIDDEN_ESC_RE.findall(text):
            raise ValueError(f"2609 {key} raw escape hit: {FORBIDDEN_ESC_RE.findall(text)}")
        for pat in US_SPELLINGS:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                raise ValueError(f"2609 {key} US spelling: {m.group(0)!r}")
        audit.append({"section": key, "words": wc, "limit": max_w, "status": "PASS"})

    budget = {
        "uk_total_eligible_costs_gbp": 380_000,
        "uk_grant_rate_pct": 70,
        "ukri_grant_requested_gbp": 266_000,
        "uk_sme_match_gbp": 114_000,
        "uk_subcontracting_gbp": 68_000,
        "uk_subcontracting_pct": round(68_000 / 380_000 * 100.0, 2),
        "lines": {
            "labour": 210_000, "overheads_20pct": 42_000, "materials": 24_000,
            "capital_usage": 14_000, "subcontracting_uk_only": 68_000,
            "travel_and_subsistence": 12_000, "other_costs": 10_000,
        },
        "illustrative_nl_rvo_partner_eur": 350_000,
    }
    assert sum(budget["lines"].values()) == budget["uk_total_eligible_costs_gbp"]
    return {
        "competition_id": 2609,
        "competition_title": "UK-Netherlands Co-Innovation for Quantum Technology 2026",
        "deadline": "2027-02-09T11:00:00Z",
        "verification_receipt": RECEIPT,
        "budget": budget,
        "sections": {k: v[0] for k, v in sections.items()},
        "validation_audit": audit,
    }


def render_gantt_pdf(out_pdf: Path) -> None:
    """Render mandatory 2-page A4 Gantt Chart & Bilateral Project Plan for 2609 Q13."""
    doc = fitz.open()
    W, H = 595.28, 841.89

    # Page 1: Visual 24-Month Gantt Chart
    p1 = doc.new_page(width=W, height=H)
    p1.draw_rect(fitz.Rect(0, 0, W, 82), color=NAVY, fill=NAVY)
    _tb(p1, fitz.Rect(28, 14, W - 28, 42), "AUREON-NL QGITA-READOUT - Q13 PROJECT PLAN & GANTT (PAGE 1 OF 2)", fontsize=12.5, fontname="hebo", color=(1, 1, 1))
    _tb(p1, fitz.Rect(28, 44, W - 28, 76), "UK-Netherlands Co-Innovation for Quantum Technology 2026 (Comp. 2609) | 24 Months: 1 Jun 2027 - 31 May 2029\nUK Lead: R&A Consulting & Brokerage Services Ltd (GBP 380k / GBP 266k UKRI Grant) | NL Partner: Independent Dutch Quantum SME (RVO)", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))

    # Gantt grid (Months 1..24 across x=220..565)
    gx0, gx1 = 220.0, W - 28.0
    mw = (gx1 - gx0) / 24.0
    y = 98.0
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 24), color=NAVY, fill=NAVY)
    _tb(p1, fitz.Rect(34, y + 6, 215, y + 20), "Work Package / Deliverable (Lead)", fontsize=8, fontname="hebo", color=(1, 1, 1))
    for m in range(1, 25, 2):
        _tb(p1, fitz.Rect(gx0 + (m - 1) * mw, y + 6, gx0 + (m + 1) * mw, y + 20), f"M{m}", fontsize=7, fontname="hebo", color=(1, 1, 1))
    y += 24

    bars = [
        ("WP1: Bilateral ICD & Consortium Agmt", "UK+NL", 1, 4, NAVY),
        ("  T1.1 IQ Trace Capture & Noise Profile", "NL", 1, 3, TEAL),
        ("  T1.2 Fixed-Point & Latency ICD Lock", "UK+NL", 2, 4, NAVY),
        ("WP2: UK RTL Closure & Patent Filing", "UK", 4, 10, NAVY),
        ("  T2.1 500 MHz IQ Demod + QGITA RTL", "UK", 4, 8, (0.14, 0.32, 0.56)),
        ("  T2.2 1-Cycle Cryo Safety FSM & CI", "UK", 6, 9, (0.14, 0.32, 0.56)),
        ("  T2.3 UK IPO / EPO Priority Patent", "UK", 8, 10, GREEN),
        ("WP3: Hardware Loopback & Cluster Int.", "UK+NL", 9, 15, TEAL),
        ("  T3.1 UK Sub JESD204B/ADC Card", "UK Sub", 9, 13, AMBER),
        ("  T3.2 Room-Temp Cryo Emulator Bench", "UK+NL", 11, 14, TEAL),
        ("  T3.3 Dutch Control Cluster Integration", "NL+UK", 12, 15, TEAL),
        ("WP4: Millikelvin QPU Validation (NL)", "NL+UK", 15, 21, (0.35, 0.18, 0.52)),
        ("  T4.1 Cooldown 1: Single-Shot Fidelity", "NL+UK", 15, 18, (0.48, 0.28, 0.65)),
        ("  T4.2 Cooldown 2: Active Reset & CHSH", "NL+UK", 18, 21, (0.48, 0.28, 0.65)),
        ("WP5: SDK, NQCC Demo & Exploitation", "UK+NL", 20, 24, GREEN),
        ("  T5.1 Encrypted IP Core & Calib API", "UK", 20, 23, GREEN),
        ("  T5.2 UK NQCC Demo & Licensing Close", "UK+NL", 22, 24, GREEN),
    ]
    rh = 30.0
    for idx, (label, lead, s_m, e_m, col) in enumerate(bars):
        bg = (1, 1, 1) if idx % 2 == 0 else LIGHT
        p1.draw_rect(fitz.Rect(28, y, W - 28, y + rh), color=BORDER, fill=bg)
        is_wp = label.startswith("WP")
        _tb(p1, fitz.Rect(33, y + 7, 178, y + rh - 4), label, fontsize=7.5 if is_wp else 7.2, fontname="hebo" if is_wp else "helv", color=NAVY if is_wp else TEXT)
        _tb(p1, fitz.Rect(180, y + 7, 218, y + rh - 4), lead, fontsize=7.0, fontname="hebo", color=MUTED)
        # Vertical grid lines every 3 months
        for q in range(0, 25, 3):
            xline = gx0 + q * mw
            p1.draw_line(fitz.Point(xline, y), fitz.Point(xline, y + rh), color=BORDER, width=0.5)
        bx0 = gx0 + (s_m - 1) * mw + 1
        bx1 = gx0 + e_m * mw - 1
        p1.draw_rect(fitz.Rect(bx0, y + 8, bx1, y + rh - 8), color=col, fill=col)
        y += rh

    # Milestone strip at bottom of Page 1
    y += 12
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 128), color=BORDER, fill=LIGHT)
    _tb(
        p1,
        fitz.Rect(36, y + 8, W - 36, y + 122),
        "KEY BILATERAL MILESTONES & QUANTITATIVE STAGE GATES\n"
        "- M4 (Sep 2027): Signed Bilateral Interface Control Document (ICD) + real NL cryogenic IQ dataset captured.\n"
        "- M10 (Mar 2028): Post-P&R 500 MHz RTL sign-off (<0.7% simulated assignment error, 240 ns feedback envelope) + UK IPO patent filed.\n"
        "- M15 (Aug 2028): Verified 2 ns fail-closed pulse-safety halt & sub-240 ns electrical loopback on Dutch control cluster.\n"
        "- M21 (Feb 2029): Live millikelvin QPU validation proving >=30% readout error reduction vs boxcar & improved Bell/CHSH S visibility.\n"
        "- M24 (May 2029): Encrypted commercial FPGA IP core, SDK, NQCC Harwell demo, and signed UK-NL OEM licensing schedule (TRL 6).",
        fontsize=8.0,
        fontname="helv",
        color=TEXT,
    )
    _tb(p1, fitz.Rect(28, H - 28, W - 28, H - 10), "R&A Consulting and Brokerage Services Ltd (NI696693) | Comp. 2609 Q13 Project Plan (Page 1 of 2)", fontsize=7.5, fontname="helv", color=MUTED)

    # Page 2: WP Matrix, Bilateral Cost Split & Governance
    p2 = doc.new_page(width=W, height=H)
    p2.draw_rect(fitz.Rect(0, 0, W, 64), color=NAVY, fill=NAVY)
    _tb(p2, fitz.Rect(28, 14, W - 28, 38), "AUREON-NL QGITA-READOUT - WP DELIVERABLES & GOVERNANCE (PAGE 2 OF 2)", fontsize=12.0, fontname="hebo", color=(1, 1, 1))
    _tb(p2, fitz.Rect(28, 38, W - 28, 58), "Bilateral Resource Allocation, Country Balance (<70% Cap), and Verification Governance", fontsize=8.4, fontname="helv", color=(0.86, 0.92, 0.98))

    y = 78
    cols = [28, 66, 184, 336, 466, W - 28]
    hdrs = ["WP", "Work Package & Timing", "UK Lead Deliverables (R&A)", "NL Partner Deliverables", "Success KPI"]
    p2.draw_rect(fitz.Rect(28, y, W - 28, y + 26), color=NAVY, fill=NAVY)
    for i, h in enumerate(hdrs):
        _tb(p2, fitz.Rect(cols[i] + 4, y + 5, cols[i + 1] - 4, y + 24), h, fontsize=7.6, fontname="hebo", color=(1, 1, 1))
    y += 26
    rows = [
        ("WP1", "Interface & ICD\n(M1 - M4)", "Fixed-point spec, latency budget, bilateral IP Collaboration Agmt.", "Control-cluster bus spec & real cryogenic IQ calibration traces.", "Signed ICD & real trace corpus"),
        ("WP2", "UK RTL & Patent\n(M4 - M10)", "500 MHz IQ demod, Fibonacci jump disc., 1-cycle safety FSM, UK patent.", "Cluster FPGA wrapper & host calibration driver interfaces.", "Post-P&R 500 MHz + >=40% sim err cut"),
        ("WP3", "Loopback & Int.\n(M9 - M15)", "UK Sub ADC/JESD204B card + room-temp RF cryo emulator tests.", "Hardware integration onto Dutch control cluster & timing tests.", "Sub-240 ns loop & 2 ns fault halt"),
        ("WP4", "Cryo QPU Trials\n(M15 - M21)", "Live threshold auto-tuning, telemetry receipts & data analysis.", "Two dilution-fridge cooldowns on real 2nd-gen qubits (fid + CHSH).", ">=30% live error cut & S > 2.65"),
        ("WP5", "Commercialisation\n(M20 - M24)", "Encrypted IP bitstream, Python/C SDK, NQCC Harwell showcase.", "Joint product datasheet, NL pilot customer integration & sales pack.", "TRL 6 IP core & >=2 OEM pilots"),
    ]
    for idx, r in enumerate(rows):
        bg = (1, 1, 1) if idx % 2 == 0 else LIGHT
        p2.draw_rect(fitz.Rect(28, y, W - 28, y + 86), color=BORDER, fill=bg)
        for i, val in enumerate(r):
            _tb(p2, fitz.Rect(cols[i] + 4, y + 6, cols[i + 1] - 4, y + 82), val, fontsize=7.7, fontname="hebo" if i == 0 else "helv", color=NAVY if i == 0 else TEXT)
        y += 86

    y += 16
    p2.draw_rect(fitz.Rect(28, y, W - 28, y + 145), color=BORDER, fill=LIGHT)
    _tb(
        p2,
        fitz.Rect(38, y + 10, W - 38, y + 138),
        "BILATERAL BUDGET & ELIGIBILITY COMPLIANCE SUMMARY (COMPETITION 2609 RULES)\n"
        "- UK Eligible Costs (R&A Consulting, Belfast): GBP 380,000 -> UKRI Grant (70%): GBP 266,000 | UK SME Match (30%): GBP 114,000 (GBP 14,250/qtr).\n"
        "- UK Subcontracting: GBP 68,000 = 17.89% of UK costs (strictly beneath 20% UK subcontracting cap; 100% UK-based).\n"
        "- Illustrative Netherlands Partner Costs (RVO parallel application): EUR 350,000 (~GBP 300,000) -> Combined UK+NL project ~GBP 680,000.\n"
        "- Country Balance Check: UK ~55.9% / NL ~44.1% (strictly beneath 70% single-country maximum; balanced bilateral value).\n"
        "- Governance Cadence: Bi-weekly UK-NL technical sprints, quarterly Joint Steering Committee reviews, SHA-256 CI verification receipts.",
        fontsize=8.2,
        fontname="helv",
        color=TEXT,
    )

    y += 160
    p2.draw_rect(fitz.Rect(28, y, W - 28, y + 76), color=NAVY, fill=NAVY)
    _tb(
        p2,
        fitz.Rect(38, y + 10, W - 38, y + 68),
        "PRE-SUBMISSION VERIFICATION RECEIPT (AUREON-NL QGITA-READOUT RTL SUITE)\n"
        f"4,000 dispersive shots (1.024 us, T1=18 us): Fidelity {RECEIPT['boxcar_readout_fidelity']*100:.2f}% -> {RECEIPT['qgita_readout_fidelity']*100:.3f}% ({RECEIPT['readout_error_reduction_pct']:.2f}% error cut)\n"
        f"Two-qubit Bell/CHSH S: {RECEIPT['chsh_bell_s_boxcar']:.4f} -> {RECEIPT['chsh_bell_s_qgita']:.4f} (classical bound 2.0) | SHA-256: {RECEIPT['receipt_sha256']}",
        fontsize=7.8,
        fontname="helv",
        color=(0.94, 0.97, 1.0),
    )
    _tb(p2, fitz.Rect(28, H - 28, W - 28, H - 10), "R&A Consulting and Brokerage Services Ltd (NI696693) | Comp. 2609 Q13 Project Plan (Page 2 of 2)", fontsize=7.5, fontname="helv", color=MUTED)

    doc.save(out_pdf)
    assert len(doc) == 2
    for i, pg in enumerate(doc):
        pg.get_pixmap(dpi=135).save(out_pdf.parent / f"{out_pdf.stem}_page{i+1}.png")
    doc.close()


def render_risk_pdf(out_pdf: Path) -> None:
    """Render mandatory 2-page A4 Risk Register for 2609 Q14."""
    doc = fitz.open()
    W, H = 595.28, 841.89
    cols = [28, 52, 134, 218, 258, 434, 522, W - 28]
    hdrs = ["ID", "Risk & Category", "Trigger / Cause", "Pre", "Concrete Mitigation & Contingency", "Owner / Gate", "Post"]

    def draw_page(page_num: int, items):
        p = doc.new_page(width=W, height=H)
        p.draw_rect(fitz.Rect(0, 0, W, 74), color=NAVY, fill=NAVY)
        _tb(p, fitz.Rect(28, 12, W - 28, 38), f"AUREON-NL QGITA-READOUT - Q14 RISK REGISTER (PAGE {page_num} OF 2)", fontsize=12.5, fontname="hebo", color=(1, 1, 1))
        _tb(p, fitz.Rect(28, 40, W - 28, 68), "UK-Netherlands Co-Innovation for Quantum Technology 2026 (Comp. 2609) | Lead: R&A Consulting (NI696693) + NL Partner (RVO)", fontsize=8.2, fontname="helv", color=(0.86, 0.92, 0.98))
        y = 88
        p.draw_rect(fitz.Rect(28, y, W - 28, y + 24), color=NAVY, fill=NAVY)
        for i, h in enumerate(hdrs):
            _tb(p, fitz.Rect(cols[i] + 3, y + 5, cols[i + 1] - 3, y + 21), h, fontsize=7.6, fontname="hebo", color=(1, 1, 1))
        y += 24
        rh = 132
        for idx, (rid, cat, trig, pre, pcol, mit, own, post, rcol) in enumerate(items):
            bg = (1, 1, 1) if idx % 2 == 0 else LIGHT
            p.draw_rect(fitz.Rect(28, y, W - 28, y + rh), color=BORDER, fill=bg)
            vals = [(rid, "hebo", NAVY), (cat, "hebo", TEXT), (trig, "helv", TEXT), (pre, "hebo", pcol), (mit, "helv", TEXT), (own, "helv", MUTED), (post, "hebo", rcol)]
            for i, (txt, fnt, col) in enumerate(vals):
                _tb(p, fitz.Rect(cols[i] + 3, y + 5, cols[i + 1] - 3, y + rh - 4), txt, fontsize=7.7, fontname=fnt, color=col)
            y += rh
        _tb(p, fitz.Rect(28, H - 28, W - 28, H - 10), f"R&A Consulting and Brokerage Services Ltd (NI696693) | Comp. 2609 Q14 Risk Register (Page {page_num} of 2)", fontsize=7.5, fontname="helv", color=MUTED)

    p1_items = [
        ("Q1", "Cryogenic IQ Drift & Non-Gaussian Noise (Technical)", "Real TWPA/HEMT amplifiers introduce ring-up distortion & slow phase drift.", "L3 x I4\n12 (M)", AMBER, "Capture real Dutch cryogenic IQ calibration traces in Month 3; embed runtime auto-calibration threshold registers updated every 60 s; verify against recorded traces before RTL freeze.", "UK + NL\nM4 / M10", "L1 x I3\n3 (L)", GREEN),
        ("Q2", "500 MHz FPGA Timing & 240 ns Loop (Technical)", "Trajectory curvature logic breaches closed-loop feed-forward timing on cluster FPGA.", "L3 x I4\n12 (M)", AMBER, "Multiplier-free shift/add Fibonacci slice logic across 32-entry register file; early static timing closure in WP2 with UK FPGA subcontractor before WP3 board spin.", "UK FPGA Eng\nM10 Gate", "L1 x I2\n2 (L)", GREEN),
        ("Q3", "Dilution Fridge Scheduling Slip (Operational)", "Cryostat cooldown queues or QPU chip yield issues delay WP4 validation.", "L3 x I3\n9 (M)", AMBER, "Build room-temperature RF arbitrary-waveform cryogenic emulator in WP3 (M12) to sign off full hardware timing independently; book dual cooldown slots at M15 and M18.", "NL Partner\nM12 / M15", "L2 x I2\n4 (L)", GREEN),
        ("Q4", "Dutch Partner RVO Contracting Sync (Consortium)", "Asymmetric Innovate UK / RVO approval timing delays bilateral kick-off.", "L2 x I4\n8 (M)", AMBER, "Align start date to 1 June 2027 with 90-day mobilisation buffer; sign bilateral IP & Collaboration Agreement during Q1 2027 contracting window.", "Joint SC\nPre-Start", "L1 x I2\n2 (L)", GREEN),
        ("Q5", "UK Subcontractor & Hiring Lag (Delivery)", "Delay hiring UK Senior FPGA Engineer or onboarding UK RF subcontractor.", "L2 x I3\n6 (L)", GREEN, "Pre-engage Belfast QUB ECIT / UK FPGA talent pipeline early; Director delivers WP1/WP2 baseline RTL directly; UK subcontracting capped cleanly at 17.89% (<20%).", "UK Director\nM1-M4", "L1 x I2\n2 (L)", GREEN),
    ]
    p2_items = [
        ("Q6", "Bilateral IP & Cross-Licensing Friction (Legal/IP)", "Dispute over foreground RTL ownership vs Dutch cluster firmware.", "L2 x I4\n8 (M)", AMBER, "Strict clean-room boundary: UK SME owns QGITA-Readout RTL & safety FSM; NL partner owns cluster backplane & QPU; preferred commercial cross-licence fixed in Consortium Agreement.", "UK + NL\nM1-M3", "L1 x I1\n1 (L)", GREEN),
        ("Q7", "Export Control / NSI Dual-Use Misalignment (Compliance)", "High-qubit export thresholds or TR&I concerns block cross-border firmware transfer.", "L1 x I5\n5 (L)", GREEN, "Scope strictly room-temperature classical readout IP tested on 2-to-16-qubit NL testbeds (below 34-qubit Wassenaar threshold); allied UK-NL partners only; NPSA TR&I access controls.", "UK Director\nContinuous", "L1 x I1\n1 (L)", GREEN),
        ("Q8", "UK SME Match-Funding & Cash Flow (Financial)", "Quarterly UKRI claims in arrears strain micro-SME working capital.", "L2 x I3\n6 (L)", GREEN, "Modest GBP 114,000 total match over 24m (GBP 14,250/qtr) comfortably covered by R&A's FY2026 operating profit (GBP 76,000) and retained cash reserves.", "UK Director\nQuarterly", "L1 x I2\n2 (L)", GREEN),
        ("Q9", "Competitor Readout IP Lock-In (Commercial)", "Proprietary non-EU control vendors resist third-party FPGA readout IP.", "L2 x I3\n6 (L)", GREEN, "Anchor on open-architecture Dutch/UK ecosystem (Quantum Delta NL + UK NQCC), standard AXI-Stream interfaces, and direct commercial bundle via NL hardware partner.", "UK + NL\nM18-M24", "L1 x I2\n2 (L)", GREEN),
    ]
    draw_page(1, p1_items)
    draw_page(2, p2_items)
    doc.save(out_pdf)
    assert len(doc) == 2
    for i, pg in enumerate(doc):
        pg.get_pixmap(dpi=135).save(out_pdf.parent / f"{out_pdf.stem}_page{i+1}.png")
    doc.close()


def render_nl_partner_brief_pdf(out_pdf: Path) -> None:
    """Render 1-page A4 Partner Pitch Brief for Netherlands Quantum SMEs (Comp. 2609)."""
    doc = fitz.open()
    W, H = 595.28, 841.89
    p = doc.new_page(width=W, height=H)
    p.draw_rect(fitz.Rect(0, 0, W, 94), color=NAVY, fill=NAVY)
    _tb(p, fitz.Rect(28, 14, W - 28, 46), "AUREON-NL QGITA-READOUT - DUTCH QUANTUM PARTNER BRIEF", fontsize=14, fontname="hebo", color=(1, 1, 1))
    _tb(p, fitz.Rect(28, 48, W - 28, 86), "Innovate UK & RVO: UK-Netherlands Co-Innovation for Quantum Technology 2026 (Comp. 2609)\nDeadline: 9 February 2027 (11:00 GMT) | No Interview | ~33% Historical Success Rate | 24 Months (Jun 2027 - May 2029)", fontsize=8.5, fontname="helv", color=(0.86, 0.92, 0.98))

    p.draw_rect(fitz.Rect(28, 108, W - 28, 282), color=BORDER, fill=LIGHT)
    _tb(
        p,
        fitz.Rect(38, 116, W - 38, 274),
        "1. VERIFIED UK HARDWARE IP READY FOR DUTCH OPEN-ARCHITECTURE QUANTUM STACKS\n"
        "Mid-readout T1 decay (|1> -> |0>) during 0.5-1.2 us dispersive pulses degrades single-shot readout fidelity and Bell/CHSH entanglement visibility, while host-CPU ML classifiers break sub-250 ns mid-circuit reset budgets. "
        "R&A Consulting (Belfast, UK) has engineered a 4-module SystemVerilog-2012 FPGA readout & pulse-safety core ready for cluster integration:\n"
        "- iq_matched_demodulator.sv: 500 MSPS Q1.15 streaming IQ demodulator exposing partial trajectory integrals every 32 ns.\n"
        "- qgita_jump_discriminator.sv: Multiplier-free Fibonacci-spaced trajectory curvature detector authenticating mid-readout T1 relaxation jumps on chip.\n"
        "- deterministic_syndrome_fsm.sv: 1-cycle (2 ns) fail-closed RF overdrive / cryo thermal halt + bounded 240 ns conditional pi-pulse reset trigger.\n"
        f"Pre-Submission Verification (4,000 dispersive shots, T1=18 us, receipt {RECEIPT['receipt_sha256'][:16]}): "
        f"Readout fidelity {RECEIPT['boxcar_readout_fidelity']*100:.2f}% -> {RECEIPT['qgita_readout_fidelity']*100:.3f}% ({RECEIPT['readout_error_reduction_pct']:.2f}% assignment error cut); "
        f"Bell/CHSH S boosted from {RECEIPT['chsh_bell_s_boxcar']:.4f} -> {RECEIPT['chsh_bell_s_qgita']:.4f}; 3/3 deterministic 2 ns safety halts.",
        fontsize=8.5,
        fontname="helv",
        color=TEXT,
    )

    p.draw_rect(fitz.Rect(28, 296, W - 28, 520), color=BORDER, fill=(1, 1, 1))
    p.draw_rect(fitz.Rect(28, 296, W - 28, 322), color=TEAL, fill=TEAL)
    _tb(p, fitz.Rect(38, 302, W - 38, 319), "2. WHAT WE SEEK FROM AN INDEPENDENT NETHERLANDS QUANTUM SME (RVO PARALLEL BID)", fontsize=8.8, fontname="hebo", color=(1, 1, 1))
    _tb(
        p,
        fitz.Rect(38, 330, W - 38, 512),
        "Ideal Dutch Partners: Quantum control electronics, QPU diagnostics/calibration, superconducting/spin QPU, cryogenic I/O, or photonic readout SMEs across Delft (QuTech / House of Quantum), Eindhoven, Leiden, or Twente.\n\n"
        "Clean Bilateral Division of Labour & Funding:\n"
        "- UK Side (R&A Consulting, Innovate UK IFS): GBP 380,000 eligible costs -> GBP 266,000 UKRI grant (70%). Owns QGITA-Readout RTL, fixed-point verification, fail-closed safety FSM, UK FPGA loopback card, and UK NQCC Harwell showcase.\n"
        "- NL Side (Dutch SME, RVO TechBridge Parallel Track): ~EUR 350,000 indicative effort (keeping UK/NL balance ~56%/44%, strictly under 70% single-country limit). Integrates RTL into modular control cluster / diagnostics workflow and executes 2 millikelvin QPU validation cooldowns.\n\n"
        "Why Partner With Us: Ready-to-go complete IFS draft + Gantt + Risk Register + verified RTL today; zero dilution to your core hardware IP; preferred commercial licensing of high-fidelity readout IP as a differentiating option across your customer racks.",
        fontsize=8.5,
        fontname="helv",
        color=TEXT,
    )

    p.draw_rect(fitz.Rect(28, 534, W - 28, 696), color=BORDER, fill=LIGHT)
    _tb(
        p,
        fitz.Rect(38, 542, W - 38, 688),
        "3. FAST-TRACK BILATERAL TIMELINE TO 9 FEBRUARY 2027 SUBMISSION\n"
        "- 2 - 12 Jan 2027: 30-min technical scoping call + NDA + share live SystemVerilog RTL & 4,000-shot benchmark notebook.\n"
        "- 13 - 24 Jan 2027: Lock bilateral Work Packages, RVO/IFS aligned budgets, and Letter of Intent / Consortium outline.\n"
        "- 25 Jan - 5 Feb 2027: Finalise synchronised IFS (UK) + RVO (NL) texts, mandatory Q13 Gantt & Q14 Risk PDFs, and partner finances.\n"
        "- 9 Feb 2027 (11:00 GMT): Coordinated UK-NL submission (no interview stage; notifications expected Spring 2027; start 1 Jun 2027).",
        fontsize=8.5,
        fontname="helv",
        color=TEXT,
    )

    p.draw_rect(fitz.Rect(28, 710, W - 28, 804), color=NAVY, fill=NAVY)
    _tb(
        p,
        fitz.Rect(38, 718, W - 38, 796),
        "CONTACT & PROVENANCE\n"
        "UK Lead SME: R&A Consulting and Brokerage Services Ltd (NI696693, Innovate NI Silver Level Innovator)\n"
        "Address: 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX | Director: Gary Anthony Leckey | Tel: +44 (0)7547 743773 | Email: gaxlec@gmail.com\n"
        f"ORCID: 0009-0004-2792-4649 | Key DOIs: 10.5281/zenodo.17531133, 10.5281/zenodo.24781297 | RTL SHA-256: {RECEIPT['receipt_sha256'][:24]}...",
        fontsize=8.1,
        fontname="helv",
        color=(0.94, 0.97, 1.0),
    )
    doc.save(out_pdf)
    assert len(doc) == 1
    doc[0].get_pixmap(dpi=135).save(out_pdf.parent / f"{out_pdf.stem}_page1.png")
    doc.close()


def write_outreach_drafts() -> None:
    md = """# Competition 2609 (UK-NL Quantum, Closes 9 Feb 2027) — Draft-Only Dutch Partner Outreach Pack

> **Governance Gate (`HUMAN_HELD`):** Do NOT auto-send. Review and send manually from `gaxlec@gmail.com` with `2609_NL_QUANTUM_PARTNER_BRIEF.pdf` attached.

## Priority Target Dutch Quantum SMEs (Delft / QuTech / Eindhoven / Twente — All Independent For-Profit NL Businesses Eligible for RVO)

1. **Qblox (Delft, QuTech spin-out)** — Modular quantum control clusters (`Q1 Pulse Processors`). Highest 1:1 fit for integrating `iq_matched_demodulator.sv` + `qgita_jump_discriminator.sv` + `deterministic_syndrome_fsm.sv` as a low-latency readout IP option.
2. **Orange Quantum Systems (Delft)** — Automated quantum chip diagnostics, calibration, and readout testing frameworks. High fit for integrating real-time trajectory jump diagnostics into QPU characterization suites.
3. **QuantWare (Delft)** — Open-architecture superconducting QPUs (`VIO` 3D-integrated chips). Strong fit as cryogenic QPU testbed provider alongside open-architecture control clusters.
4. **QuiX Quantum (Enschede / Twente)** — Silicon-nitride photonic quantum processors (room-temperature). Strong fit for fast optical detector trajectory discrimination & deterministic feed-forward.
5. **QphoX (Delft, House of Quantum)** — Microwave-to-optical quantum modems. Strong fit for low-latency entanglement-link readout discrimination.
6. **Delft Circuits (Delft)** — High-density cryogenic I/O (`Cri/oFlex`). Strong fit if paired with a QPU/control collaborator to validate end-to-end cryogenic readout fidelity.
7. **Official Matchmaking Channels:** Innovate UK Business Connect Quantum team & RVO TechBridge UK-NL Quantum 2026 brokerage (`https://english.rvo.nl/subsidies-financing/techbridge/uk-call-2026-quantum-technologies`).

---

## Draft Email 1 — Direct Technical Pitch to Qblox / Orange Quantum Systems / QuantWare (Delft)

**Subject:** UK-NL Quantum Grant (9 Feb 2027, £266k UKRI + RVO): Verified Real-Time T1-Jump Qubit Readout FPGA Core — Bilateral Partner Inquiry

Dear [Name / Partnerships & R&D Team at Qblox / Orange Quantum Systems / QuantWare],

I am Gary Anthony Leckey, Director of R&A Consulting and Brokerage Services Ltd (Belfast, UK; Innovate NI Silver Level Innovator; ORCID 0009-0004-2792-4649). We are preparing a UK-led bilateral bid under the **Innovate UK / RVO UK-Netherlands Co-Innovation for Quantum Technology 2026** call (closing **9 February 2027**, no interview stage, ~33% historical success rate) and are looking for an independent Netherlands quantum hardware SME to partner in parallel via RVO.

We have already engineered and bit-exact verified a 4-module SystemVerilog-2012 FPGA readout-discrimination and pulse-safety IP core (**Aureon-NL QGITA-Readout**) engineered specifically to plug into open-architecture quantum control electronics:
- **Streaming 500 MSPS Q1.15 IQ Matched Demodulator** exposing partial integrals every 32 ns;
- **Multiplier-free Fibonacci-Spaced Trajectory Jump Discriminator** detecting mid-readout |1> -> |0> T1 relaxation jumps on chip without ML latency;
- **Single-cycle (2 ns) Fail-Closed Cryogenic Pulse-Safety & Reset FSM** within a bounded 240 ns closed-loop envelope.

In 4,000-shot dispersive simulation (1.024 us window, T1 = 18 us), the RTL lifts single-shot fidelity from **98.35% (boxcar)** to **99.325%** (**59.09% assignment-error reduction**) and lifts two-qubit Bell/CHSH visibility from **S = 2.6237 to S = 2.7306**.

Our complete UK IFS draft (£380k UK costs / £266k UKRI grant at 70%), 2-page Gantt plan, and 2-page Risk Register are already prepared. We would love a 20-minute technical call in early January to explore integrating this readout core onto your hardware/testbed under balanced UKRI + RVO funding, with preferred commercial cross-licensing for your product line.

I have attached our 1-page technical brief (`2609_NL_QUANTUM_PARTNER_BRIEF.pdf`). Would you have 20 minutes during the week of 5 January 2027?

Best regards,  
Gary Anthony Leckey  
Director, R&A Consulting and Brokerage Services Ltd (NI696693)  
1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX  
Tel: +44 (0)7547 743773 | Email: gaxlec@gmail.com | ORCID: 0009-0004-2792-4649

---

## Draft Email 2 — Innovate UK Business Connect & RVO Quantum Brokerage Fast-Match Request

**Subject:** Seeking Independent Netherlands Quantum Hardware SME Partner — UK-NL Quantum Co-Innovation 2026 (Comp. 2609, 9 Feb Deadline)

Dear Innovate UK Business Connect Quantum Team / RVO TechBridge Desk,

R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland) is preparing a UK-led bilateral application to **UK-Netherlands Co-Innovation for Quantum Technology 2026 (Competition 2609)** requesting £266,000 UKRI grant (70% of £380,000 UK costs) for **Aureon-NL QGITA-Readout** — deterministic real-time FPGA qubit trajectory discrimination and pulse-safety control electronics (verified RTL ready; 59% assignment-error reduction in 4,000-shot dispersive simulation).

Could you please circulate our attached 1-page partner brief (`2609_NL_QUANTUM_PARTNER_BRIEF.pdf`) to eligible Netherlands for-profit quantum SMEs (control electronics, QPU diagnostics, superconducting/spin/photonic testbeds) seeking a UK hardware-IP partner ahead of the 9 February 2027 deadline?

Many thanks and kind regards,  
Gary Anthony Leckey  
R&A Consulting and Brokerage Services Ltd (NI696693) | gaxlec@gmail.com | +44 (0)7547 743773
"""
    (OUT_DIR / "2609_NL_PARTNER_OUTREACH_DRAFTS.md").write_text(md, encoding="utf-8")


def main() -> None:
    payload = build_draft()
    (OUT_DIR / "UK_NL_QUANTUM_IFS_DRAFT.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    md = [
        "# Competition 2609 (UK-NL Quantum Technology 2026) — Complete IFS Application Draft",
        "",
        f"- **Closes:** `9 February 2027, 11:00am GMT` (No interview; ~33% historical success rate)",
        f"- **UK Budget:** `GBP 380,000` eligible costs -> `GBP 266,000` UKRI Grant (70%) + `GBP 114,000` SME match | UK Subcontractors: `GBP 68,000` (`17.89%` < 20% cap)",
        f"- **Verification SHA-256:** `{RECEIPT['receipt_sha256']}`",
        "",
        "| Section | Words | Limit | Status |",
        "|---|---:|---:|---|",
    ]
    for r in payload["validation_audit"]:
        md.append(f"| `{r['section']}` | {r['words']} | {r['limit']} | **{r['status']}** |")
    md.append("")
    for k, v in payload["sections"].items():
        md.append(f"## `{k}`\n\n{v}\n")
    (OUT_DIR / "UK_NL_QUANTUM_IFS_DRAFT.md").write_text("\n".join(md), encoding="utf-8")

    render_gantt_pdf(OUT_DIR / "2609_Q13_GANTT_PROJECT_PLAN_APPENDIX.pdf")
    render_risk_pdf(OUT_DIR / "2609_Q14_RISK_REGISTER_APPENDIX.pdf")
    render_nl_partner_brief_pdf(OUT_DIR / "2609_NL_QUANTUM_PARTNER_BRIEF.pdf")
    write_outreach_drafts()
    print("2609_PACK_BUILT_OK", len(payload["validation_audit"]), "sections validated")


if __name__ == "__main__":
    main()
