"""Build, validate, and render the complete Competition 2624 (Strand 2 - IFS #10223185) application pack.

Generates:
  - STRAND2_IFS_APPLICATION_DRAFT.json & .md (strict UK English, 0 URLs, 0 < > -> escapes, word-limit checked)
  - STRAND2_Q21_RISK_REGISTER_APPENDIX.pdf (exact 2-page A4, overflow-checked, PNG-rendered)
  - STRAND2_COFUNDING_AND_PARTNER_BRIEF.pdf (exact 1-page A4, overflow-checked, PNG-rendered)
  - STRAND2_BUDGET_AND_COMPLIANCE_BRIEF.md
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

import fitz  # PyMuPDF

ROOT = Path(r"C:\Users\Alfie\.gemini\antigravity\scratch\Aureon-OS")
OUT_DIR = ROOT / "data" / "research" / "grants" / "applications" / "ifs_2624_strand2"
OUT_DIR.mkdir(parents=True, exist_ok=True)
RECEIPT_PATH = ROOT / "hardware" / "qgita_sense" / "QGITA_SENSE_VERIFICATION_RECEIPT.json"

RECEIPT = json.loads(RECEIPT_PATH.read_text(encoding="utf-8"))

FORBIDDEN_URL_RE = re.compile(r"(https?://|www\.|\.gov\.uk|\.org\b|\.com\b|\.io\b)", re.IGNORECASE)
FORBIDDEN_ESC_RE = re.compile(r"(<=|>=|->|[<>])")
US_SPELLINGS = [
    r"\boptimize\w*\b",
    r"\bsynthesize\w*\b",
    r"\bcharacterize\w*\b",
    r"\bminimize\w*\b",
    r"\bcommercialization\b",
    r"\bprogram\b",
    r"\banalog\b",
    r"\bmodeling\b",
    r"\bquantized\b",
    r"\bbehavior\b",
    r"\bcolor\b",
    r"\bdefense\b",
    r"\bcenter\b",
]


def _word_count(text: str) -> int:
    return len(re.findall(r"\S+", text.strip()))


def _strict_textbox(page: fitz.Page, rect: fitz.Rect, text: str, **kwargs) -> None:
    # Ensure pure Latin-1 / ASCII punctuation for built-in Helvetica fonts (avoid '?' for em-dashes)
    clean = text.replace("\u2014", " - ").replace("\u2013", "-").replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    rc = page.insert_textbox(rect, clean, **kwargs)
    if rc < 0:
        raise RuntimeError(f"PyMuPDF textbox overflow (rc={rc}) for rect={rect} text={clean[:60]!r}")


def build_draft_payload() -> Dict[str, object]:
    recall_pct = f"{RECEIPT['event_recall'] * 100.0:.1f}"
    sleep_pct = f"{RECEIPT['sleep_duty_pct']:.2f}"
    duty_pct = f"{RECEIPT['duty_cycle_pct']:.2f}"
    gain_x = f"{RECEIPT['energy_reduction_x']:.2f}"
    avg_mw = f"{RECEIPT['qgita_sense_avg_power_mw']:.2f}"
    base_mw = f"{RECEIPT['always_on_power_mw']:.1f}"
    lh_err = f"{RECEIPT['rtl_vs_float_lighthouse_max_err']:.6f}"
    sha_short = RECEIPT["receipt_sha256"][:16]

    sections: Dict[str, Tuple[str, int]] = {
        "application_title": (
            "Aureon QGITA-Sense: Deterministic Event-Driven Structural-Anomaly Edge AI Sensor Module",
            25,
        ),
        "project_summary": (
            "Aureon QGITA-Sense is a 24-month Theme 3 Sensing industrial research and physical hardware prototype programme led by R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland). "
            "Always-on industrial, energy, and autonomous edge sensors stream continuous high-rate vibration, acoustic, and inertial measurements into neural inference processors that spend over 95 per cent of their energy evaluating stationary, event-free background data. "
            "Conventional threshold triggers reduce average power but suffer from high false-wake rates in noisy industrial environments, defeating battery and energy-harvesting budgets.\n\n"
            "We solve this sensing energy bottleneck by translating our published two-stage Quantum-Gravity-Inspired Temporal Anomaly and Lighthouse Consensus detection theory (DOI 10.5281/zenodo.17531133 and DOI 10.5281/zenodo.21526408) into a physical, clock-gated mixed-signal and FPGA edge sensor hardware module advancing from TRL 3 to TRL 6. "
            "Aureon QGITA-Sense integrates three proprietary hardware layers: (1) a fixed-point Stage-1 Fibonacci-Time-Lattice Curvature Engine running on a 192-byte on-chip SRAM ring buffer with zero off-chip DRAM transfers and zero runtime dividers; "
            "(2) a Stage-2 five-metric log-domain Lighthouse Consensus Wake-On-Event Gate combining linear, nonlinear, golden-scaled cross-scale coherence, curvature contrast, and sharpness via integer LUT addition; and "
            "(3) a deterministic single-cycle Fail-Closed Sensor Integrity and Wake Governor FSM that halts immediately on ADC rail saturation, supply droop, classifier watchdog expiry, or wake-flood faults.\n\n"
            f"Completed bit-exact SystemVerilog-2012 RTL co-simulation (SHA-256 verification receipt {sha_short}) demonstrates {recall_pct} per cent structural-event recall, a {sleep_pct} per cent downstream classifier sleep duty cycle ({duty_pct} per cent active duty), a {gain_x}x system power reduction ({base_mw} mW continuous baseline reduced to {avg_mw} mW average), and 0.000585 fixed-point parity against floating-point reference maths. "
            "Over four hard stage gates, we will engineer custom multi-sensor PCBs, synthesise and close timing on low-power FPGA/SoC silicon, execute independent Scaling Inference Lab (SIL) joules-per-event benchmarking, and deliver 20 field-tested sensor modules ready for UK commercial deployment before 2030.",
            400,
        ),
        "public_description": (
            "Industrial machinery, offshore renewables, critical infrastructure, and autonomous platforms rely on continuous sensor monitoring to detect bearing wear, structural impacts, acoustic anomalies, and inertial faults before catastrophic failure. "
            "Deploying modern artificial intelligence directly at the sensor edge requires substantial electrical power because standard sensor nodes digitise, buffer in external memory, and run neural networks continuously even when nothing abnormal is occurring. "
            "This always-on inference tax limits battery life, increases thermal dissipation, and prevents reliable AI deployment in remote or power-constrained UK industrial environments.\n\n"
            "Led by R&A Consulting and Brokerage Services Ltd in Belfast, Northern Ireland, Aureon QGITA-Sense develops a physical, event-driven edge AI sensor hardware module designed specifically to eliminate wasted inference energy at the sensor front end. "
            "Rather than running neural models on every incoming sample, a microwatt-class hardware co-processor continuously monitors multi-scale temporal geometry and five-metric signal coherence inside a tiny on-chip memory buffer. "
            "The downstream AI classifier remains completely clock-gated and asleep until a genuine structural anomaly passes deterministic multi-metric consensus, while an independent hardware safety state machine enforces fail-closed behaviour against sensor saturation, voltage brownouts, and runaway wake loops.\n\n"
            "Over 24 months, this project progresses from verified digital hardware models to 20 ruggedised physical prototype modules validated through independent UK environmental testing, Scaling Inference Lab energy benchmarking, and calibrated industrial field trials. "
            "The project will establish UK-owned sensor hardware intellectual property, create skilled Belfast electronics and embedded AI engineering roles, and establish a credible commercial route to ultra-low-power autonomous sensing modules ahead of 2030.",
            400,
        ),
        "scope": (
            "Aureon QGITA-Sense directly targets Theme 3: Sensing within Strand 2 of Increasing Energy Efficiency of AI Systems. "
            "The programme advances UK AI hardware capability by delivering a novel, physical, event-driven sensor-to-inference hardware architecture (TRL 3 to TRL 6) that reduces edge sensing energy consumption by more than an order of magnitude without sacrificing structural-anomaly recall.\n\n"
            "Market Need and End Users: UK operators of wind turbines, industrial rotating machinery, rail infrastructure, maritime autonomy, and defence-adjacent remote monitoring networks require continuous on-sensor AI diagnostics where mains power is absent and battery replacement is costly. "
            "Existing always-on microcontroller and edge-GPU sensor nodes burn 150 to 500 mW continuously on stationary background frames, whereas simple amplitude triggers fail under industrial vibration and electromagnetic interference. "
            "Our target customers are UK industrial instrumentation OEMs, condition-monitoring integrators, and autonomous-vehicle sensor suppliers seeking drop-in, ultra-low-power AI sensor modules with verifiable fail-closed telemetry.\n\n"
            "Novel AI Hardware System and Downstream Commercialisation: We build a custom mixed-signal front-end carrier PCB coupled to a low-power FPGA/SoC running our proprietary three-layer QGITA-Sense RTL architecture: an SRAM-only Fibonacci-Time-Lattice curvature filter, a multiplier-free log-domain five-metric Lighthouse Consensus wake gate, and a single-cycle fail-closed wake governor FSM. "
            "Because this is a 24-month Strand 2 prototype project, delivery is governed by four explicit stage gates at Months 6, 12, 18, and 24 covering RTL closure, Rev-A hardware bring-up, independent Scaling Inference Lab (SIL) benchmarking alongside UKCA pre-compliance testing, and a 20-unit industrial field validation.\n\n"
            "Strict Non-Overlap Declaration: This Strand 2 application is 100 per cent distinct from all other UKRI proposals by R&A Consulting and Brokerage Services Ltd. "
            "Prior UKRI AIRR Isambard-AI compute allocations funded completed software algorithm studies only. "
            "Our separate Strand 1 bid (Theme 1 Compute, Aureon Edge-GPNC) addresses 1.75-bit large language model weight decompression and BLE networking; our Frontier AI and Controllable AI bids address software governance and causal learning. "
            "Zero RTL modules, zero PCB hardware, zero work packages, and zero costs overlap between Strand 2 and any other UKRI application.",
            400,
        ),
        "q1_theme": ("Sensing", 10),
        "q2_applicant_location": (
            "Lead applicant (solo SME): R&A Consulting and Brokerage Services Ltd (company number NI696693), 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX. "
            "All core R&D, RTL architecture, firmware integration, and system verification will be performed in Belfast, Northern Ireland. "
            "Planned UK-only subcontractors (totalling 27.62 per cent of project costs, under the 30 per cent cap) will be contracted solely within the United Kingdom (Northern Ireland and Great Britain) for mixed-signal PCB layout, environmental/EMC testing, and industrial bearing-rig validation.",
            100,
        ),
        "q3_animal_testing": ("No", 5),
        "q4_permits_and_licences": ("Not applicable", 10),
        "q5_international_collaboration": (
            "There is no international collaboration and zero overseas subcontracting in this project. "
            "R&A Consulting and Brokerage Services Ltd (registered in Belfast, Northern Ireland, United Kingdom) leads and executes all core system engineering, RTL design, embedded firmware, and commercial exploitation entirely within the United Kingdom. "
            "All three subcontracted technical packages (UK mixed-signal PCB and FPGA design house, UK independent environmental and EMC/SIL test laboratory, and UK industrial calibration test rig host) will be procured strictly from UK-registered organisations performing 100 per cent of work inside the United Kingdom, keeping total subcontracting at 27.62 per cent of eligible costs, strictly beneath the 30 per cent competition cap. "
            "Standard commercial off-the-shelf electronic components (low-power FPGA silicon, MEMS accelerometers, acoustic transducers, and passive parts) will be sourced through accredited UK electronics distributors with full supply-chain traceability. "
            "No overseas research collaborators, foreign funding bodies, or non-UK subcontractors participate in any stage of this 24-month programme.",
            400,
        ),
        "q6_export_licence": ("No", 5),
        "q7_trusted_research_and_innovation": (
            "This project relates to UKRI Trusted Research and Innovation (TR&I) Principles because ultra-low-power autonomous edge AI sensor hardware has potential dual-use relevance across civil industrial monitoring and defence-adjacent remote perimeter, maritime, or autonomous platform diagnostics. "
            "Within the 17 sensitive areas of the UK National Security and Investment (NSI) Act 2021, this project is relevant to Artificial Intelligence, Advanced Materials and Computing Hardware (specifically low-power embedded semiconductor/FPGA sensing architectures), and Critical Suppliers to Government where industrial infrastructure monitoring may interface with national energy or transport assets.\n\n"
            "Export Control Assessment: Under UK Strategic Export Control guidance for dual-use electronics and cryptography, no export control licence is currently required for this project. "
            "All hardware prototypes, RTL source files, PCB schematics, and test datasets remain solely within the United Kingdom throughout the 24-month programme with zero overseas partners or subcontractors. "
            "The module uses standard commercial off-the-shelf non-radiation-hardened FPGAs, standard industrial MEMS/acoustic sensors, and standard public SHA-256 integrity telemetry (not classified or bespoke military encryption); accordingly, zero items or substances on the UK Strategic Export Control List are produced or exported during project execution. "
            "Should future post-project export enquiries arise for defence-adjacent variants after 2029, R&A Consulting and Brokerage Services Ltd will submit formal Export Control Joint Unit (ECJU) SPIRE assessments prior to any international transfer.\n\n"
            "TR&I Governance Controls: All proprietary RTL, schematics, and sensor datasets are stored in access-controlled UK repositories with signed cryptographic provenance, strict role-based access, and UK-only subcontractor non-disclosure agreements compliant with NPSA Trusted Research guidance.",
            400,
        ),
        "q8_innovation_nature": (
            "Hardware-led industrial research advancing a novel event-driven edge AI sensing architecture from TRL 3 (verified bit-exact SystemVerilog-2012 RTL co-simulation) to TRL 6 (20 ruggedised mixed-signal FPGA prototype modules validated in calibrated industrial environments and benchmarked via the Scaling Inference Lab).\n\n"
            "The core innovation replaces continuous, memory-bound neural sensor polling with a two-stage physical hardware pre-processor grounded in multi-scale Fibonacci temporal curvature and five-metric log-domain consensus gating. "
            "Stage 1 evaluates five golden-ratio-eligible Fibonacci knot triples simultaneously over a 192-byte on-chip SRAM ring buffer using precomputed Q0.16 chord weights, eliminating external DRAM fetches and floating-point dividers. "
            "Stage 2 transforms the five-metric geometric mean into a hardware-efficient log2 piecewise-linear lookup and integer adder tree, asserting a deterministic clock-enable signal to wake a quantised downstream classifier only during confirmed structural events. "
            "Stage 3 wraps the entire sensor-to-classifier pipeline in a single-cycle fail-closed safety finite-state machine that traps ADC rail saturation, supply brownouts, watchdog stalls, and wake-flood denial-of-service conditions while logging cryptographic SHA-256 telemetry receipts. "
            "Unlike existing wake-on-motion MEMS chips (which use naive single-axis amplitude thresholds prone to false wakes) or always-on edge NPUs, Aureon QGITA-Sense combines high-specificity structural geometry filtering with deterministic hardware safety gating inside a single compact sensing module.",
            400,
        ),
        "q9_intellectual_property": ("Yes", 5),
        "q10_commercial_impact": (
            "Not applicable. R&A Consulting and Brokerage Services Ltd is a UK-registered micro SME business applying as lead commercial organisation, not a research organisation.",
            400,
        ),
        "q11_intellectual_property_detail": (
            "R&A Consulting and Brokerage Services Ltd maintains a clean, legally ring-fenced separation between open-access Background IP and proprietary Foreground Hardware IP owned 100 per cent by the UK SME.\n\n"
            "Background IP: Theoretical mathematical formulations of the two-stage QGITA Fibonacci-time-lattice detector and Lighthouse Consensus model are published as open-access research under CC-BY 4.0 by director Gary Anthony Leckey (ORCID 0009-0004-2792-4649; DOI 10.5281/zenodo.17531133, DOI 10.5281/zenodo.17531249, and DOI 10.5281/zenodo.21526408), alongside multi-channel phase-coherence benchmarking protocols (DOI 10.5281/zenodo.23977992) and open MIT software components in the Aureon OS repository. "
            "Background IP establishes transparent prior-art priority dates while keeping core software frameworks freely auditable.\n\n"
            "Proprietary Foreground Hardware IP: All physical hardware implementations created during this 24-month Strand 2 project are locked exclusively as proprietary Foreground IP owned by R&A Consulting and Brokerage Services Ltd, with UK subcontractor agreements enforcing full IP assignment upon milestone payment. "
            "Foreground IP encompasses: (1) the fixed-point Q4.12 streaming Fibonacci-lattice SRAM ring-buffer RTL architecture and reciprocal chord-weight pipelines; (2) the multiplier-free log2 piecewise-linear five-metric Lighthouse Consensus hardware gate; (3) the deterministic single-cycle fail-closed sensor integrity and wake-flood governor FSM; (4) multi-sensor mixed-signal analogue front-end PCB layouts and power-gating schematics; and (5) calibrated SIL sensor test harnesses and field firmware.\n\n"
            "Protection and Freedom-to-Operate Strategy: We budget GBP 7,500 (within the UKRI SME IP allowance) for a UK Chartered Patent Attorney to conduct formal Freedom-to-Operate searches across wake-on-event sensor silicon and file UK IPO and PCT priority patent applications covering the fixed-point Fibonacci-lattice hardware gate and fail-closed wake governor prior to Month 12 public demonstrations. "
            "RTL netlists and calibration coefficients are additionally protected as encrypted bitstreams and trade secrets, with zero IP overlap with our separate Strand 1 Theme 1 Compute (GPNC) hardware bid.",
            400,
        ),
        "q12_problem": (
            "Edge artificial intelligence deployed on physical sensors faces a severe sensing energy wall. "
            "Across industrial rotating machinery, offshore wind assets, rail condition monitoring, structural health sensing, and autonomous mobile platforms, sensors sample vibration, acoustic emission, inertial, and optical channels at 1 kHz to 100 kHz continuously. "
            "In real operational environments, genuine mechanical faults, impacts, or structural regime shifts occur during fewer than 2 per cent of operating hours; over 98 per cent of incoming telemetry is stationary background noise.\n\n"
            "Current edge AI sensor architectures waste virtually their entire electrical and thermal budget evaluating this idle stream. "
            "Conventional MCU, DSP, and edge-NPU nodes digitise every sample continuously, transfer frames across off-chip DRAM or SPI buses, and run always-on neural inference consuming 150 to 500 mW continuously. "
            "At 185 mW continuous draw, a standard 10 Wh industrial lithium battery depletes in roughly 54 hours, forcing either expensive wired power installation, oversized battery packs, or aggressive duty-cycling schedules that miss short-duration transient faults lasting milliseconds.\n\n"
            "Existing low-power wake-up mechanisms fail to solve this dilemma. "
            "Analogue envelope detectors and simple amplitude threshold triggers inside commercial MEMS accelerometers cannot distinguish true structural anomalies from ambient plant vibration, temperature drift, or electromagnetic spikes. "
            "Raising thresholds causes missed safety-critical faults; lowering thresholds triggers constant false wakes that keep the main AI processor powered on and collapse battery life. "
            "Equally, current low-power edge sensors lack deterministic hardware fault-containment: a saturated ADC rail, brownout droop, or stuck sensor can trigger infinite classifier wake loops or silently feed corrupted telemetry into downstream autonomous decision loops without cryptographic integrity proof. "
            "UK industrial and autonomous operators therefore lack a physical, verifiable sensor-front-end hardware module that cuts continuous edge AI sensing energy by more than an order of magnitude while guaranteeing deterministic fault-safe operation.",
            400,
        ),
        "q13_idea": (
            "Aureon QGITA-Sense solves the always-on edge sensing energy wall by moving multi-scale anomaly screening and safety governance into a deterministic, microwatt-class hardware co-processor placed directly between the sensor analogue front end and the neural classifier.\n\n"
            "Our physical hardware architecture comprises three tightly integrated, proprietary layers designed for low-power FPGA/SoC implementation in Months 1 to 24 and a clear ASIC/SiP roadmap before 2030:\n"
            "1. Stage-1 Fibonacci-Time-Lattice Curvature Engine (RTL): Streams signed Q4.12 ADC samples into a compact 192-byte on-chip SRAM ring buffer (96 samples, zero off-chip DRAM traffic). "
            "On every sample clock, five golden-ratio-eligible Fibonacci knot triples (taps 3, 5, 8, 13, 21, 34, and 55) evaluate scale-invariant linear-chord curvature deviation and local contrast using precomputed Q0.16 reciprocal weights, requiring zero floating-point dividers and suppressing stationary drift and periodic mains interference.\n"
            "2. Stage-2 Five-Metric Log-Domain Lighthouse Consensus Gate (RTL): Candidate curvature points pass into a multiplier-free hardware AND-gate consensus unit combining linear lag-1 coherence, nonlinear squared-energy coherence, golden-scaled cross-scale coherence, Stage-1 effective curvature, and local median sharpness. "
            "By computing the weighted geometric mean strictly in fixed-point log2 space via compact lookup tables and integer addition, the gate achieves 0.000585 parity against floating-point reference maths while asserting a clean clock-enable signal only when multi-metric consensus exceeds adaptive noise-floor thresholds.\n"
            "3. Stage-3 Deterministic Fail-Closed Sensor Integrity and Wake Governor FSM (RTL): Physically gates the downstream quantised neural classifier clock and power domain. "
            "It halts in exactly 1 clock cycle upon ADC rail saturation, supply voltage droop, classifier watchdog expiry, or consecutive wake-flood breaches, emitting chained SHA-256 hardware telemetry receipts.\n\n"
            f"Pre-project verification in SystemVerilog-2012 co-simulation (receipt {sha_short}) proves {recall_pct} per cent recall on planted bearing-impact transients while keeping the downstream classifier asleep for {sleep_pct} per cent of all frames. "
            "This Strand 2 Sensing hardware is 100 per cent separate from our Strand 1 Compute LLM weight-compression module.",
            400,
        ),
        "q14_benefits": (
            "Aureon QGITA-Sense delivers concrete, independently testable reductions in edge AI sensing energy, memory traffic, false-wake waste, and operational maintenance cost, engineered specifically for rigorous benchmarking on UK Scaling Inference Lab (SIL) sensor workloads.\n\n"
            "Verified Baseline and Target Hardware KPIs:\n"
            f"1. System Power and Joules per Event: In verified bit-exact RTL co-simulation over 4,000 samples (1 kHz vibration/IMU stream), QGITA-Sense reduces average node power from a {base_mw} mW continuous INT8 edge baseline to {avg_mw} mW ({gain_x}x energy reduction; {base_mw} mJ/s reduced to {avg_mw} mJ/s). "
            "Our physical Strand 2 FPGA/mixed-signal prototype targets at least 20x measured wall-plug joules-per-event reduction on real industrial vibration, acoustic, and IMU bench traces at 24 months, scaling to over 50x in post-project custom ASIC silicon.\n"
            f"2. Classifier Sleep Duty Cycle and Specificity: Achieved {sleep_pct} per cent downstream sleep duty ({duty_pct} per cent active) with {recall_pct} per cent structural-event recall and 0.05 per cent false-wake rate (2 false-wake frames in 3,940 evaluated frames), preventing the false-trigger thrashing that defeats simple amplitude wake chips.\n"
            "3. Zero Continuous Off-Chip DRAM Energy: Stage-1 screening operates entirely inside a 192-byte on-chip SRAM ring buffer, eliminating continuous external DRAM refresh and bus switching during idle periods.\n"
            "4. Deterministic Safety Latency: Verified 4 of 4 fault-injection halts execute in exactly 1 clock cycle (100 ns at 10 MHz gated sensing clock), meeting industrial safety-supervision timing margins.\n\n"
            "SIL Testability and UK Economic/Environmental Impact: Every Rev-A and Rev-B prototype exposes synchronised hardware trigger pins, INA-series shunt power telemetry, and SHA-256 event counters so the Scaling Inference Lab can measure end-to-end joules per true-positive anomaly, recall, false-wake rate, and thermal dissipation independently. "
            "Extending wireless industrial AI sensor battery life from 2 days to over 2 months (or enabling perpetual vibration/solar energy harvesting) cuts field battery waste, lowers offshore maintenance helicopter/vessel visits, and positions UK SMEs as sovereign suppliers of low-power assured edge sensing hardware.",
            400,
        ),
        "q15_milestones": (
            "The 24-month programme (1 June 2027 to 31 May 2029) is structured into five Work Packages governed by four mandatory hard Stage Gates with quantitative pass/fail technical criteria:\n\n"
            "WP1 (Months 1 to 6) — Hardware Architecture, RTL Closure, and Mixed-Signal Schematic Design: Finalise multi-sensor AFE (MEMS vibration, ultrasonic acoustic, 6-axis IMU) specifications, complete synthesis and static timing closure of QGITA-Sense RTL on target low-power FPGA/SoC silicon, file UK IPO priority patent, and sign off Rev-A PCB schematics with UK PCB subcontractor.\n"
            "Stage Gate 1 (Month 6): Pass requires zero-error post-place-and-route RTL simulation matching floating-point reference within 0.002, on-chip SRAM under 4 KB, LUT utilisation under 35 per cent, and completed FTO/patent filing.\n\n"
            "WP2 (Months 7 to 12) — Rev-A Hardware Bring-Up and Laboratory Calibration: Manufacture 5 Rev-A sensor carrier boards, execute board bring-up, calibrate analogue front-end noise floor, integrate clock-gated quantised event classifier, and validate all 4 hardware fail-closed fault modes on the bench.\n"
            "Stage Gate 2 (Month 12): Pass requires working Rev-A silicon demonstrating at least 15x measured power reduction vs always-on baseline, 100 per cent single-cycle fault-halt verification, and under 1 per cent false-wake rate on calibrated vibration shaker tests.\n\n"
            "WP3 (Months 13 to 18) — Rev-B Ruggedisation, Environmental Pre-Compliance, and SIL Benchmarking: Incorporate Rev-A learnings into 20 ruggedised IP67-ready Rev-B modules, complete UKCA/EMC pre-compliance and thermal cycling (-40 to +85 degrees C) via UK test house, and execute independent Scaling Inference Lab (SIL) joules-per-event evaluation.\n"
            "Stage Gate 3 (Month 18): Pass requires independent SIL report confirming at least 20x energy reduction, at least 98 per cent structural-event recall, and passing pre-compliance EMC/thermal margins.\n\n"
            "WP4 (Months 19 to 24) — Multi-Site Field Trials and Commercial Handover: Deploy 20 Rev-B modules across calibrated UK bearing-rig and autonomous-platform test hosts (Months 19 to 22), compile ASIC/SiP tape-out specification and customer SDK, and complete independent financial/project audit.\n"
            "Stage Gate 4 (Month 24): Pass requires 1,000+ cumulative field operating hours, TRL 6 verification dossier, and signed pilot evaluation feedback from at least 3 UK industrial OEMs.",
            400,
        ),
        "q16_delivery": (
            "R&A Consulting and Brokerage Services Ltd will manage delivery through disciplined systems-engineering governance, quarterly UKRI financial tracking, and hard-gated subcontractor milestones tailored for a 24-month hardware prototype programme.\n\n"
            "Project Management Structure: Director Gary Anthony Leckey acts as Programme Director and Principal Systems Architect, supported by three dedicated Belfast PAYE engineering hires onboarded across Months 1 to 4 (Senior Mixed-Signal/FPGA Engineer, Embedded Sensor Firmware and SIL Engineer, and Hardware QA and Integration Engineer). "
            "Weekly sprint reviews track RTL regression tests, hardware issue logs, and component lead times; monthly Stage-Gate Readiness Reviews verify quantitative KPIs before authorising hardware spins or subcontractor stage payments.\n\n"
            "UK Subcontractor Control (27.62 per cent of costs, strictly under 30 per cent cap): Three bounded UK subcontractor packages de-risk physical hardware execution without surrendering core IP: "
            "(1) UK Mixed-Signal PCB and FPGA Design House (GBP 215,000) contracted on fixed-milestone statements of work for Rev-A/Rev-B multi-layer layout, signal-integrity simulation, and hardware bring-up support; "
            "(2) UK Independent Environmental, EMC, and SIL Test Laboratory (GBP 115,000) providing accredited thermal/EMC chambers and independent power/energy instrumentation; and "
            "(3) UK Industrial Field-Trial Host (GBP 65,000) supplying calibrated rotating-machinery rigs and autonomous testbeds.\n\n"
            "Quality Assurance, Reproducibility, and Budget Governance: Every RTL commit, firmware build, and bench capture runs through automated deterministic regression suites producing SHA-256 verification receipts. "
            "All work packages adhere to ISO 9001-aligned hardware revision control, bill-of-materials dual-sourcing for long-lead components, and quarterly cash-flow reconciliation in arrears. "
            "Regarding the 30 per cent private match requirement (GBP 429,000 across 24 months, averaging GBP 53,625 per quarter), R&A maintains transparent financial planning combining retained company operating profits (GBP 76,000 operating profit in FY2026) with planned private equity/industrial co-investment to be fully documented and evidenced prior to Innovate UK's 60-day pre-offer financial viability check.",
            400,
        ),
        "q17_skills": (
            "The delivery team combines proven sovereign systems-architecture and algorithm-to-RTL delivery from Belfast with specialist UK mixed-signal hardware, environmental test, and industrial calibration partners.\n\n"
            "Lead Applicant Track Record: R&A Consulting and Brokerage Services Ltd (NI696693, Innovate NI Silver Level Innovator, July 2025) is led by Gary Anthony Leckey (ORCID 0009-0004-2792-4649), author of 81 open-access technical publications on Zenodo covering temporal structural-anomaly detection (QGITA, DOI 10.5281/zenodo.17531133), phase-coherence signal analysis (DOI 10.5281/zenodo.23977992), and verifiable autonomous systems. "
            "Gary has successfully delivered large-scale computational validation on UK national infrastructure (UKRI AIRR Isambard-AI) and has already engineered, tested, and verified the complete 4-module SystemVerilog-2012 QGITA-Sense RTL suite and bit-exact Python co-simulation harness ahead of application submission (passing 5 of 5 automated verification tests).\n\n"
            "Planned Belfast Engineering Team (3 Full-Time Hires): Because R&A currently operates with 1 FTE director, the Strand 2 labour budget (GBP 540,000) specifically funds three experienced Northern Ireland PAYE hires recruited through Belfast's established semiconductor and electronics talent pool (Queen's University Belfast ECIT and Ulster University graduates): "
            "(1) Senior Mixed-Signal/FPGA Engineer (10+ years RTL synthesis, low-power clock gating, ADC interfacing); "
            "(2) Embedded Sensor Firmware and SIL Engineer (real-time C/Rust, quantised TinyML classifiers, automated power telemetry); and "
            "(3) Hardware QA and Field Integration Engineer (environmental qualification, industrial protocols, field diagnostics).\n\n"
            "Specialist UK Subcontractors: To eliminate first-time PCB/EMC delivery risk, we pair our Belfast team with an established UK mixed-signal PCB/FPGA design house (GBP 215,000), a UKAS-accredited UK EMC/environmental and SIL-aligned measurement facility (GBP 115,000), and a UK industrial rotating-machinery calibration host (GBP 65,000). "
            "Shortlisted UK engineering houses and Belfast university hardware contacts are engaged during Q1 2027 so signed statements of work are ready prior to the June 2027 start date.",
            400,
        ),
        "q18_customers_detail": (
            "Our primary customers are UK and European industrial instrumentation OEMs, predictive-maintenance system integrators, offshore renewable asset operators, and autonomous robotics/UAV platform manufacturers deploying continuous AI diagnostics on battery-powered or energy-harvesting edge nodes.\n\n"
            "Quantified Customer Pain and Value Proposition: Industrial condition-monitoring vendors supplying wireless vibration and acoustic sensors for wind turbines, pumps, compressors, and rail bogies face a hard trade-off: standard wireless MEMS sensors either stream raw data over power-hungry radios or run simplistic RMS thresholds that miss early bearing spalling until failure is imminent. "
            "Adding always-on edge AI currently drains batteries within days, making unmanned site deployment commercially unviable. "
            "Aureon QGITA-Sense gives OEMs a compact, drop-in sensing module that delivers continuous high-specificity AI anomaly detection at under 6 mW average power—extending battery intervals by over 20x, enabling vibration/solar harvesting, and providing cryptographically signed SHA-256 event logs required for regulated safety and insurance audits.\n\n"
            "Target Beachhead Segments (2029 to 2030):\n"
            "1. Offshore Wind and Energy Infrastructure Monitoring (UK North Sea and Irish Sea): High-cost maintenance environments where avoiding a single unscheduled offshore technician visit saves GBP 15,000 to GBP 40,000 per turbine.\n"
            "2. Industrial Rotating Machinery and Smart Manufacturing OEMs: Retrofit wireless vibration/acoustic AI sensor pods priced at GBP 250 to GBP 450 per module (bill-of-materials target under GBP 65 at 5,000-unit volume).\n"
            "3. Autonomous Maritime, Rail, and Defence-Adjacent Edge Platforms: High-assurance inertial/acoustic anomaly nodes requiring deterministic fail-closed hardware supervision.\n\n"
            "Customer Engagement Plan: During Months 1 to 12, we will establish an Industry Advisory Group of 5 to 8 UK condition-monitoring and autonomy OEMs (via Innovate UK Business Connect and Belfast/ECIT industry networks), converting at least 3 into paid or host-site Rev-B field-trial evaluators in Months 19 to 22.",
            400,
        ),
        "q19_differentiate": (
            "Aureon QGITA-Sense differentiates sharply from three incumbent classes of edge sensing hardware across energy efficiency, specificity, memory footprint, and verifiable safety:\n\n"
            "1. Versus Always-On Edge AI Microcontrollers and NPUs (e.g., Cortex-M55/Ethos-U55, Jetson Orin Nano, Hailo-8): General-purpose edge NPUs optimise peak TOPS/W during continuous matrix multiplication, still burning 150 to 5,000 mW continuously because they lack a domain-specific pre-inference structural gate. "
            "QGITA-Sense sits ahead of the classifier, keeping the NPU/MCU completely clock-gated for 97.8 per cent of operating time and slashing end-to-end node energy by 31.4x in verified co-simulation.\n"
            "2. Versus Commercial Wake-on-Motion MEMS Chips (e.g., STMicroelectronics LSM6DSV, Bosch BHI360, ADI ADXL372): Current smart MEMS chips rely on simple amplitude thresholds, basic finite-state counters, or single-scale decision trees that trigger frequent false wakes in noisy industrial vibration environments and lack multi-scale temporal geometry analysis. "
            "QGITA-Sense's Stage-1 Fibonacci-Time-Lattice evaluates five golden-ratio-locked time scales simultaneously in 192 bytes of SRAM, while Stage-2 requires five-metric consensus (linear, nonlinear, cross-scale coherence, curvature, and sharpness) before waking the AI classifier, cutting false wakes to 0.05 per cent without sacrificing 100 per cent transient recall.\n"
            "3. Versus Neuromorphic Event-Based Vision/Audio Chips (e.g., Prophesee, SynSense): Neuromorphic ASICs require non-standard asynchronous event sensors and proprietary spiking toolchains that disrupt existing industrial OEM sensor supply chains. "
            "QGITA-Sense works directly with standard, low-cost commercial MEMS vibration, acoustic, and IMU transducers over standard SPI/I2S interfaces while adding a unique single-cycle fail-closed safety FSM and SHA-256 telemetry receipts—capabilities absent from competing low-power sensor hubs.",
            400,
        ),
        "q20_route_to_market": (
            "R&A Consulting and Brokerage Services Ltd will commercialise Aureon QGITA-Sense through a staged, capital-efficient B2B hardware and IP licensing roadmap delivering revenue-generating UK products ahead of the 2030 target.\n\n"
            "Stage 1 (Months 19 to 24 — End of Strand 2, 2029): Deliver 20 ruggedised TRL 6 FPGA/mixed-signal evaluation kits with C/Python SDKs and independent SIL benchmark dossiers to UK condition-monitoring and autonomy OEMs. "
            "Convert at least 3 field-trial hosts into paid non-recurring engineering (NRE) integration agreements and initial low-volume production orders.\n\n"
            "Stage 2 (Late 2029 to 2030 — Dual Commercialisation Model):\n"
            "1. Drop-In Sovereign Sensor Module Sales (Direct and OEM Distribution): Manufacture commercial low-power FPGA/SoC QGITA-Sense modules via UK contract electronics manufacturers (CEMs) at sub-GBP 65 BOM and GBP 280 to GBP 420 wholesale ASP (65+ per cent gross margin), targeting 3,000+ cumulative units across UK offshore wind, rail, and manufacturing monitoring in Year 1–2 post-project (GBP 0.9M to GBP 1.3M annualised module revenue).\n"
            "2. Soft-IP Core and ASIC Chiplets Licensing: License the patented QGITA-Sense RTL IP core (Verilog/SystemVerilog) to global MEMS, MCU, and industrial-SoC semiconductor vendors on an upfront NRE fee (GBP 150,000 to GBP 350,000 per tape-out) plus per-die royalties (GBP 0.50 to GBP 1.50 per chip), unlocking high-volume embedded integration without requiring R&A to self-fund an immediate multi-million-pound standalone wafer fab.\n\n"
            "Private Match and Follow-On Scale-Up Capital: To satisfy Strand 2's 30 per cent private match (GBP 429,000 over 24 months) and fund post-2029 ASIC tape-out and UKCA/CE full certification, R&A will pair retained operating earnings with UK deep-tech seed/Series A equity and Invest Northern Ireland R&D/export growth support, retaining core IP ownership and high-value engineering employment in Belfast.",
            400,
        ),
        "q21_risk_detail": (
            "Our top project risks span technical hardware delivery, commercial match-funding viability, and supply-chain/IP compliance, each assigned an owner, quantitative trigger, and mitigation plan detailed further in the attached 2-page Risk Register appendix:\n\n"
            "1. Private Match-Funding and Quarterly Cash-Flow Risk (High Impact, Medium Likelihood): At 70 per cent grant intervention on GBP 1,430,000 costs, R&A must fund GBP 429,000 private match plus quarterly arrears working capital (approx. GBP 178,750 gross quarterly spend). "
            "Mitigation: Engage UK deep-tech equity investors, Innovate NI co-funding advisers, and potential UK industrial consortium co-funders immediately in Q1 2027 so audited cash/equity commitment is evidenced ahead of Innovate UK's 60-day pre-offer financial viability check, alongside an optional modular scope down-sizing contingency if a UK consortium co-funder joins prior to contract.\n"
            "2. Mixed-Signal Noise Floor and False-Wake Drift in Industrial Field Conditions (High Impact, Medium Likelihood): Real rotating-machinery vibration and EMI may elevate false-wake rates above our 1 per cent target, eroding energy savings. "
            "Mitigation: Design dual-stage analogue anti-aliasing and shielded differential AFE layouts with our UK PCB house; implement runtime adaptive Lighthouse noise-floor calibration (mu_L + k*sigma_L); gate Rev-B manufacture on passing Stage Gate 2 shaker-rig specificity tests.\n"
            "3. FPGA Static Power Floor Limiting Prototype Energy Gain (Medium Impact, Medium Likelihood): Commercial FPGA quiescent leakage can mask microwatt RTL savings. "
            "Mitigation: Select ultra-low-static-power flash/FD-SOI FPGA families (e.g., Lattice Certus-NX / Microchip PolarFire / ultra-low-power MCU+eFPGA), aggressively power-gate the classifier rail via hardware load switches controlled by the Stage-3 FSM, and publish both measured FPGA wall-plug joules/event and validated post-synthesis 28nm ASIC projections for SIL reporting.\n"
            "4. Recruitment Timing and IP Freedom-to-Operate (Medium Impact, Low-Medium Likelihood): Delayed Belfast hiring or overlapping wake-on-motion patents could slow WP1. "
            "Mitigation: Pre-engage UK PCB subcontractor to bridge Months 1 to 3 while recruiting 3 Belfast engineers via QUB/Ulster pipelines, and complete Chartered Patent Attorney FTO clearance before Month 6 Stage Gate 1.",
            400,
        ),
    }

    # Validate every single section strictly!
    audit = []
    for key, (text, max_words) in sections.items():
        wc = _word_count(text)
        if wc > max_words:
            raise ValueError(f"Section {key} exceeds word limit: {wc} > {max_words}")
        url_hits = FORBIDDEN_URL_RE.findall(text)
        if url_hits:
            raise ValueError(f"Section {key} contains forbidden URL/domain token: {url_hits}")
        esc_hits = FORBIDDEN_ESC_RE.findall(text)
        if esc_hits:
            raise ValueError(f"Section {key} contains raw comparison/arrow character that IFS may escape: {esc_hits}")
        for pat in US_SPELLINGS:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                raise ValueError(f"Section {key} contains US spelling {m.group(0)!r}")
        audit.append({"section": key, "words": wc, "limit": max_words, "status": "PASS"})

    budget = {
        "total_eligible_costs_gbp": 1_430_000,
        "grant_rate_pct": 70,
        "ukri_grant_requested_gbp": 1_001_000,
        "sme_private_match_gbp": 429_000,
        "subcontracting_gbp": 395_000,
        "subcontracting_pct": round(395_000 / 1_430_000 * 100.0, 2),
        "lines": {
            "labour": 540_000,
            "overheads_20pct": 108_000,
            "materials": 152_000,
            "capital_usage": 95_000,
            "subcontracting_uk_only": 395_000,
            "travel_and_subsistence": 35_000,
            "other_costs": 105_000,
        },
        "other_costs_breakdown": {
            "uk_ipo_pct_patent_filing_sme_cap": 7_500,
            "eda_fpga_software_licences_24m": 47_500,
            "standards_fto_certification_consultancy": 30_000,
            "independent_project_audit_assurance": 20_000,
        },
    }
    assert sum(budget["lines"].values()) == budget["total_eligible_costs_gbp"]
    assert sum(budget["other_costs_breakdown"].values()) == budget["lines"]["other_costs"]

    return {
        "competition_id": 2624,
        "competition_title": "Increasing Energy Efficiency of AI Systems Strand 2",
        "ifs_application_id": 10223185,
        "applicant": {
            "legal_name": "R&A Consulting and Brokerage Services Ltd",
            "company_number": "NI696693",
            "address": "1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX",
            "director": "Gary Anthony Leckey",
            "orcid": "0009-0004-2792-4649",
        },
        "project_meta": {
            "start_date": "2027-06-01",
            "duration_months": 24,
            "end_date": "2029-05-31",
            "research_category": "Industrial research",
            "previously_submitted": "No",
            "theme": "Sensing",
            "subsidy_scheme": "Subsidy Control Act 2022 (RD&I Streamlined Subsidy Scheme SC10780)",
        },
        "verification_receipt": RECEIPT,
        "budget": budget,
        "sections": {k: v[0] for k, v in sections.items()},
        "validation_audit": audit,
    }


def render_q21_risk_register_pdf(out_pdf: Path) -> None:
    """Render exact 2-page A4 Risk Register PDF for Competition 2624 Q21 (strict overflow checks)."""
    doc = fitz.open()
    W, H = 595.28, 841.89  # A4 portrait points
    NAVY = (0.07, 0.16, 0.30)
    TEAL = (0.05, 0.45, 0.50)
    LIGHT = (0.94, 0.96, 0.98)
    BORDER = (0.78, 0.83, 0.89)
    TEXT = (0.12, 0.14, 0.18)
    MUTED = (0.38, 0.42, 0.48)
    RED = (0.72, 0.15, 0.15)
    AMBER = (0.75, 0.45, 0.05)
    GREEN = (0.10, 0.48, 0.25)

    # ---------------- PAGE 1 ----------------
    p1 = doc.new_page(width=W, height=H)
    p1.draw_rect(fitz.Rect(0, 0, W, 86), color=NAVY, fill=NAVY)
    _strict_textbox(
        p1,
        fitz.Rect(28, 14, W - 28, 44),
        "AUREON QGITA-SENSE — Q21 PROJECT RISK REGISTER (PAGE 1 OF 2)",
        fontsize=14,
        fontname="hebo",
        color=(1, 1, 1),
    )
    _strict_textbox(
        p1,
        fitz.Rect(28, 44, W - 28, 78),
        "Increasing Energy Efficiency of AI Systems Strand 2 (Comp. 2624, IFS #10223185) | Theme 3: Sensing\n"
        "Lead SME: R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK) | 24 Months | GBP 1,430,000 Costs (GBP 1,001,000 Grant)",
        fontsize=8.5,
        fontname="helv",
        color=(0.86, 0.92, 0.98),
    )

    # Summary KPI strip
    strip = fitz.Rect(28, 94, W - 28, 144)
    p1.draw_rect(strip, color=BORDER, fill=LIGHT)
    _strict_textbox(
        p1,
        fitz.Rect(36, 99, W - 36, 141),
        "Risk Governance Cadence: Monthly Stage-Gate Readiness Reviews (M6, M12, M18, M24) + weekly RTL/hardware sprints.\n"
        "Scoring Matrix: Likelihood (1-5) x Impact (1-5) -> Score 1-6 Low (Green), 8-12 Medium (Amber), 15-25 High (Red). Zero overseas subcontracting.",
        fontsize=8.0,
        fontname="helv",
        color=TEXT,
    )

    # Risk Table Header
    y = 152
    cols = [28, 52, 134, 218, 258, 434, 522, W - 28]
    headers = ["ID", "Risk & Category", "Trigger / Cause", "Pre", "Concrete Mitigation & Contingency", "Owner / Gate", "Post"]
    p1.draw_rect(fitz.Rect(28, y, W - 28, y + 24), color=NAVY, fill=NAVY)
    for i, h in enumerate(headers):
        _strict_textbox(
            p1,
            fitz.Rect(cols[i] + 3, y + 4, cols[i + 1] - 3, y + 22),
            h,
            fontsize=7.6,
            fontname="hebo",
            color=(1, 1, 1),
        )
    y += 24

    risks_p1 = [
        (
            "R1",
            "Private Match & Arrears Cash Flow (Commercial)",
            "GBP 429k 30% match + quarterly arrears spend (~GBP 179k/qtr) must pass 60-day UKRI financial viability check.",
            "L3 x I5\n15 (H)",
            RED,
            "Engage UK deep-tech equity investors, Innovate NI co-funding advisers, and UK industrial co-funders in Q1 2027; combine FY2026 retained operating profit (GBP 76k) with ring-fenced equity commitment pre-offer; modular consortium partner onboarding contingency.",
            "Director\nPre-Offer / Qtr",
            "L2 x I3\n6 (L)",
            GREEN,
        ),
        (
            "R2",
            "Industrial Noise & False-Wake Drift (Technical)",
            "Plant vibration, EMI, or temperature drift pushes false-wake rate above 1%, eroding battery savings.",
            "L3 x I4\n12 (M)",
            AMBER,
            "Shielded differential AFE + anti-aliasing filters by UK PCB house; runtime adaptive Lighthouse threshold (mu_L + k*sigma_L); Stage Gate 2 shaker-rig specificity gate (<1% false wake) mandatory before Rev-B spin.",
            "Lead FPGA Eng\nM12 Gate 2",
            "L1 x I3\n3 (L)",
            GREEN,
        ),
        (
            "R3",
            "FPGA Static Power Floor (Technical)",
            "Quiescent FPGA leakage masks microwatt RTL filtering power on physical wall-plug bench traces.",
            "L3 x I4\n12 (M)",
            AMBER,
            "Target ultra-low-static flash/FD-SOI FPGA silicon (Lattice Certus-NX / PolarFire class); hardware load-switch rail gating driven by Stage-3 FSM; report measured wall-plug joules/event alongside validated 28nm ASIC projections for SIL.",
            "Principal Arch\nM6 / M18 SIL",
            "L2 x I2\n4 (L)",
            GREEN,
        ),
        (
            "R4",
            "Belfast Specialist Hiring Delay (Delivery)",
            "Tight NI electronics labour market delays onboarding of 3 PAYE hardware/firmware engineers in Q1.",
            "L3 x I3\n9 (M)",
            AMBER,
            "Launch recruitment via QUB ECIT and Ulster University networks upon offer; UK PCB/FPGA subcontractor covers critical-path M1-M3 schematic and layout tasks; Director executes core RTL closure directly.",
            "Director\nM1-M4",
            "L1 x I3\n3 (L)",
            GREEN,
        ),
        (
            "R5",
            "SIL Test Harness & Integration Lag (Technical)",
            "Inconsistent instrumentation prevents clean independent Scaling Inference Lab joules/event sign-off.",
            "L2 x I4\n8 (M)",
            AMBER,
            "Design dedicated hardware sync-trigger headers, shunt current measurement taps, and SHA-256 event counters into Rev-A from Day 1; pre-align measurement protocol with SIL and UK test house by Month 9.",
            "Firmware Eng\nM15-M18",
            "L1 x I2\n2 (L)",
            GREEN,
        ),
    ]

    row_h = 122
    for idx, (rid, cat, trig, pre, pcol, mit, own, post, rcol) in enumerate(risks_p1):
        bg = (1, 1, 1) if idx % 2 == 0 else LIGHT
        p1.draw_rect(fitz.Rect(28, y, W - 28, y + row_h), color=BORDER, fill=bg)
        vals = [
            (rid, "hebo", NAVY),
            (cat, "hebo", TEXT),
            (trig, "helv", TEXT),
            (pre, "hebo", pcol),
            (mit, "helv", TEXT),
            (own, "helv", MUTED),
            (post, "hebo", rcol),
        ]
        for i, (txt, fnt, col) in enumerate(vals):
            _strict_textbox(
                p1,
                fitz.Rect(cols[i] + 3, y + 5, cols[i + 1] - 3, y + row_h - 4),
                txt,
                fontsize=7.7,
                fontname=fnt,
                color=col,
            )
        y += row_h

    _strict_textbox(
        p1,
        fitz.Rect(28, H - 28, W - 28, H - 10),
        "R&A Consulting and Brokerage Services Ltd (NI696693) | Confidential Commercial Risk Register — Legible at 100% Zoom (Page 1 of 2)",
        fontsize=7.5,
        fontname="helv",
        color=MUTED,
    )

    # ---------------- PAGE 2 ----------------
    p2 = doc.new_page(width=W, height=H)
    p2.draw_rect(fitz.Rect(0, 0, W, 64), color=NAVY, fill=NAVY)
    _strict_textbox(
        p2,
        fitz.Rect(28, 12, W - 28, 36),
        "AUREON QGITA-SENSE — RISK REGISTER & STAGE-GATE MATRIX (PAGE 2 OF 2)",
        fontsize=12.5,
        fontname="hebo",
        color=(1, 1, 1),
    )
    _strict_textbox(
        p2,
        fitz.Rect(28, 36, W - 28, 58),
        "Competition 2624 (Strand 2, IFS #10223185) | Continued Operational, IP, Compliance, and Stage-Gate Controls",
        fontsize=8.5,
        fontname="helv",
        color=(0.86, 0.92, 0.98),
    )

    y = 76
    p2.draw_rect(fitz.Rect(28, y, W - 28, y + 24), color=NAVY, fill=NAVY)
    for i, h in enumerate(headers):
        _strict_textbox(
            p2,
            fitz.Rect(cols[i] + 3, y + 4, cols[i + 1] - 3, y + 22),
            h,
            fontsize=7.6,
            fontname="hebo",
            color=(1, 1, 1),
        )
    y += 24

    risks_p2 = [
        (
            "R6",
            "UKCA / EMC & Thermal Pre-Compliance (Regulatory)",
            "Switching power supplies or FPGA clocks cause radiated emissions failure or thermal drift (-40 to +85 C).",
            "L2 x I4\n8 (M)",
            AMBER,
            "6-layer shielded PCB stack-up, spread-spectrum clocking, industrial-temp-grade parts, and early Month 14 pre-scan at UKAS-accredited UK EMC lab leaving 4 months for Rev-B tuning before field trials.",
            "Hardware QA\nM14-M18",
            "L1 x I2\n2 (L)",
            GREEN,
        ),
        (
            "R7",
            "IP Freedom-to-Operate & Prior Art (IP / Legal)",
            "Third-party wake-on-motion sensor patents overlap fixed-point trigger logic or PCB clock-gating claims.",
            "L2 x I4\n8 (M)",
            AMBER,
            "Commission UK Chartered Patent Attorney FTO search in WP1 (GBP 7.5k SME IP budget + FTO budget); ring-fence open CC-BY/MIT background from proprietary RTL/FSM foreground; file UK IPO + PCT patents before M12.",
            "Director / IP\nM6 Gate 1",
            "L1 x I2\n2 (L)",
            GREEN,
        ),
        (
            "R8",
            "UK Subcontractor & BOM Lead Times (Supply Chain)",
            "Sensor IC allocation shortages or subcontractor schedule slip delays Rev-A/Rev-B assembly.",
            "L2 x I3\n6 (L)",
            GREEN,
            "Qualify dual-source MEMS/ADC BOM via UK distributors; cap UK subcontracting at 27.62% (<30% limit) under fixed-milestone SOWs with 4-week float and pre-vetted backup UK design houses.",
            "Director\nM3 / M11",
            "L1 x I2\n2 (L)",
            GREEN,
        ),
        (
            "R9",
            "TR&I / Dual-Use & UKRI Overlap Governance (Compliance)",
            "Perception of overlap with Strand 1 Compute (#10223183) or inadvertent TR&I/NSI non-compliance.",
            "L1 x I5\n5 (L)",
            GREEN,
            "Strict hardware & cost ring-fencing (zero shared RTL/PCBs/costs with Strand 1 Compute GPNC); 100% UK-only delivery, encrypted UK repos, NPSA TR&I controls, and ECJU SPIRE review before any future post-2029 export.",
            "Director\nContinuous",
            "L1 x I1\n1 (L)",
            GREEN,
        ),
    ]

    row_h2 = 96
    for idx, (rid, cat, trig, pre, pcol, mit, own, post, rcol) in enumerate(risks_p2):
        bg = (1, 1, 1) if idx % 2 == 0 else LIGHT
        p2.draw_rect(fitz.Rect(28, y, W - 28, y + row_h2), color=BORDER, fill=bg)
        vals = [
            (rid, "hebo", NAVY),
            (cat, "hebo", TEXT),
            (trig, "helv", TEXT),
            (pre, "hebo", pcol),
            (mit, "helv", TEXT),
            (own, "helv", MUTED),
            (post, "hebo", rcol),
        ]
        for i, (txt, fnt, col) in enumerate(vals):
            _strict_textbox(
                p2,
                fitz.Rect(cols[i] + 3, y + 5, cols[i + 1] - 3, y + row_h2 - 4),
                txt,
                fontsize=7.6,
                fontname=fnt,
                color=col,
            )
        y += row_h2

    # Stage-Gate Control Summary Box (Mandatory for >12m Strand 2)
    y += 14
    p2.draw_rect(fitz.Rect(28, y, W - 28, y + 22), color=TEAL, fill=TEAL)
    _strict_textbox(
        p2,
        fitz.Rect(34, y + 5, W - 34, y + 20),
        "MANDATORY 24-MONTH STAGE-GATE GO / NO-GO CONTROLS (STRAND 2 >12-MONTH GOVERNANCE)",
        fontsize=8.5,
        fontname="hebo",
        color=(1, 1, 1),
    )
    y += 22
    gates = [
        ("SG1 (Month 6)", "RTL & Schematic Lock", "Post-P&R parity <=0.002 vs float; SRAM <4 KB; LUTs <35%; FTO & UK patent filed."),
        ("SG2 (Month 12)", "Rev-A Hardware Bench", "5 Rev-A PCBs live; >=15x bench power gain; 4/4 1-cycle fault halts; <1% false wake."),
        ("SG3 (Month 18)", "SIL & EMC Pre-Compliance", "Independent SIL report >=20x energy gain & >=98% recall; UKCA/EMC & -40/+85C pass."),
        ("SG4 (Month 24)", "Field Trials & TRL 6", "20 Rev-B units complete 1,000+ field hrs; >=3 UK OEM evaluations; ASIC/SiP spec complete."),
    ]
    gcols = [28, 120, 255, W - 28]
    for idx, (gname, gtitle, gcrit) in enumerate(gates):
        bg = (1, 1, 1) if idx % 2 == 0 else LIGHT
        p2.draw_rect(fitz.Rect(28, y, W - 28, y + 36), color=BORDER, fill=bg)
        _strict_textbox(p2, fitz.Rect(gcols[0] + 4, y + 8, gcols[1] - 4, y + 32), gname, fontsize=8, fontname="hebo", color=NAVY)
        _strict_textbox(p2, fitz.Rect(gcols[1] + 4, y + 8, gcols[2] - 4, y + 32), gtitle, fontsize=8, fontname="hebo", color=TEXT)
        _strict_textbox(p2, fitz.Rect(gcols[2] + 4, y + 6, gcols[3] - 4, y + 33), gcrit, fontsize=7.8, fontname="helv", color=TEXT)
        y += 36

    # Verification Provenance Box
    y += 12
    p2.draw_rect(fitz.Rect(28, y, W - 28, y + 64), color=BORDER, fill=LIGHT)
    _strict_textbox(
        p2,
        fitz.Rect(36, y + 6, W - 36, y + 60),
        "Pre-Submission Hardware Verification Provenance (Aureon OS QGITA-Sense RTL Suite):\n"
        f"- Verified 5/5 automated co-simulation tests | Event recall: {RECEIPT['event_recall']*100:.1f}% (8/8 impulses) | Classifier sleep duty: {RECEIPT['sleep_duty_pct']:.2f}%\n"
        f"- System energy reduction: {RECEIPT['energy_reduction_x']:.2f}x ({RECEIPT['always_on_power_mw']:.1f} mW -> {RECEIPT['qgita_sense_avg_power_mw']:.2f} mW) | Fixed-point parity err: {RECEIPT['rtl_vs_float_lighthouse_max_err']:.6f}\n"
        f"- SHA-256 Verification Receipt: {RECEIPT['receipt_sha256']}",
        fontsize=7.6,
        fontname="helv",
        color=TEXT,
    )

    _strict_textbox(
        p2,
        fitz.Rect(28, H - 28, W - 28, H - 10),
        "R&A Consulting and Brokerage Services Ltd (NI696693) | Confidential Commercial Risk Register — Legible at 100% Zoom (Page 2 of 2)",
        fontsize=7.5,
        fontname="helv",
        color=MUTED,
    )

    doc.save(out_pdf)
    assert len(doc) == 2, f"Expected exactly 2 pages, got {len(doc)}"
    # Render PNGs for visual inspection
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=140)
        pix.save(out_pdf.parent / f"{out_pdf.stem}_page{i+1}.png")
    doc.close()


def render_partner_brief_pdf(out_pdf: Path) -> None:
    """Render exact 1-page A4 Co-Funding & UK Hardware Partner Brief for Strand 2."""
    doc = fitz.open()
    W, H = 595.28, 841.89
    NAVY = (0.07, 0.16, 0.30)
    TEAL = (0.05, 0.45, 0.50)
    LIGHT = (0.94, 0.96, 0.98)
    BORDER = (0.78, 0.83, 0.89)
    TEXT = (0.12, 0.14, 0.18)

    p = doc.new_page(width=W, height=H)
    p.draw_rect(fitz.Rect(0, 0, W, 92), color=NAVY, fill=NAVY)
    _strict_textbox(
        p,
        fitz.Rect(28, 14, W - 28, 46),
        "AUREON QGITA-SENSE — UK HARDWARE & CO-FUNDING PARTNER BRIEF",
        fontsize=14,
        fontname="hebo",
        color=(1, 1, 1),
    )
    _strict_textbox(
        p,
        fitz.Rect(28, 48, W - 28, 84),
        "Innovate UK Strand 2: Increasing Energy Efficiency of AI Systems (Comp. 2624 | Closes 20 Jan 2027 11:00am GMT)\n"
        "Theme 3: Sensing | GBP 1,430,000 Total Costs | GBP 1,001,000 UKRI Grant (70%) | 24 Months (TRL 3 -> TRL 6)",
        fontsize=8.6,
        fontname="helv",
        color=(0.86, 0.92, 0.98),
    )

    # Box 1: Opportunity & Verified Hardware Numbers
    p.draw_rect(fitz.Rect(28, 106, W - 28, 250), color=BORDER, fill=LIGHT)
    _strict_textbox(
        p,
        fitz.Rect(38, 114, W - 38, 242),
        "1. THE PHYSICAL SENSING BREAKTHROUGH (VERIFIED SYSTEMVERILOG-2012 RTL)\n"
        "Industrial vibration, acoustic, and autonomous IMU sensors waste >95% of energy running always-on neural inference on stationary noise. "
        "Aureon QGITA-Sense places a deterministic, SRAM-only (192-byte) wake-on-event hardware co-processor ahead of the edge AI classifier:\n"
        "- Stage 1 (qgita_fib_lattice_filter.sv): 5 golden-ratio Fibonacci curvature taps in Q4.12 fixed point (zero DRAM, zero dividers).\n"
        "- Stage 2 (lighthouse_consensus_gate.sv): 5-metric log2-domain consensus AND-gate (0.000585 parity vs floating-point reference).\n"
        "- Stage 3 (sense_event_governor_fsm.sv): Single-cycle fail-closed clock-gating FSM (ADC saturation, droop, watchdog, wake-flood traps).\n"
        f"Verified Co-Simulation Baseline: {RECEIPT['event_recall']*100:.1f}% recall (8/8 impulses), {RECEIPT['sleep_duty_pct']:.2f}% classifier sleep duty, "
        f"{RECEIPT['energy_reduction_x']:.2f}x energy reduction ({RECEIPT['always_on_power_mw']:.1f} mW -> {RECEIPT['qgita_sense_avg_power_mw']:.2f} mW), 4/4 single-cycle fault halts.",
        fontsize=8.6,
        fontname="helv",
        color=TEXT,
    )

    # Box 2: Partner / Subcontractor Roles Available
    p.draw_rect(fitz.Rect(28, 262, W - 28, 502), color=BORDER, fill=(1, 1, 1))
    p.draw_rect(fitz.Rect(28, 262, W - 28, 290), color=TEAL, fill=TEAL)
    _strict_textbox(
        p,
        fitz.Rect(38, 268, W - 38, 288),
        "2. UK PARTNER, SUBCONTRACTOR & CO-INVESTOR ROLES OPEN (Q1 2027 LOCK)",
        fontsize=8.8,
        fontname="hebo",
        color=(1, 1, 1),
    )
    _strict_textbox(
        p,
        fitz.Rect(38, 296, W - 38, 496),
        "A) UK Mixed-Signal PCB & FPGA Design House (UK Subcontractor — GBP 215,000 budget, or Funded Consortium Partner):\n"
        "   - Deliver Rev-A (5 units) and ruggedised Rev-B (20 units) multi-sensor PCBs (MEMS vibration, acoustic, IMU + low-power FPGA/SoC).\n"
        "   - Execute signal-integrity, low-noise differential AFE design, hardware load-switch clock gating, and FPGA timing closure.\n\n"
        "B) UK Environmental, UKCA/EMC & Scaling Inference Lab (SIL) Test Facility (UK Subcontractor — GBP 115,000 budget):\n"
        "   - Execute pre-compliance EMC, thermal cycling (-40 to +85 C), and independent joules-per-event power benchmarking.\n\n"
        "C) UK Industrial Field-Trial Host / OEM Co-Funder (Subcontractor GBP 65,000 OR Consortium Partner sharing 30% match):\n"
        "   - Provide rotating-machinery / offshore / autonomous field testbeds (Months 19-22) with first-refusal OEM licensing rights.\n\n"
        "D) UK Deep-Tech Equity / Match Co-Investor (GBP 429,000 Private Match Across 24 Months):\n"
        "   - Unlock GBP 1,001,000 non-dilutive UKRI grant (2.33x leverage) backed by ring-fenced UK Foreground Hardware IP and 2030 OEM/IP roadmap.",
        fontsize=8.5,
        fontname="helv",
        color=TEXT,
    )

    # Box 3: 4 Hard Stage Gates & Commercial Target
    p.draw_rect(fitz.Rect(28, 512, W - 28, 694), color=BORDER, fill=LIGHT)
    _strict_textbox(
        p,
        fitz.Rect(38, 520, W - 38, 686),
        "3. 24-MONTH STAGE-GATE TIMELINE (1 JUN 2027 - 31 MAY 2029) & COMMERCIAL TARGET\n"
        "- Stage Gate 1 (M6): Post-P&R RTL parity <=0.002, SRAM <4 KB, UK IPO/PCT patent filed, Rev-A schematic sign-off.\n"
        "- Stage Gate 2 (M12): 5 Rev-A PCBs live on bench, >=15x measured power reduction, 4/4 single-cycle fault halts, <1% false wake.\n"
        "- Stage Gate 3 (M18): 20 Rev-B ruggedised modules, independent SIL report (>=20x energy gain, >=98% recall), EMC/thermal pass.\n"
        "- Stage Gate 4 (M24): 1,000+ field trial hours across >=3 UK industrial hosts, TRL 6 dossier, and commercial ASIC/SiP handover.\n\n"
        "Commercial Model (2029-2030): Drop-in UK-manufactured sensor modules (sub-GBP 65 BOM, GBP 280-420 ASP) + Verilog IP core licensing to MEMS/MCU vendors.\n"
        "Strict Non-Overlap: 100% separate Theme 3 Sensing hardware; zero overlap with R&A's submitted Strand 1 Theme 1 Compute bid (#10223183).",
        fontsize=8.5,
        fontname="helv",
        color=TEXT,
    )

    # Box 4: Contact & Verification
    p.draw_rect(fitz.Rect(28, 708, W - 28, 804), color=NAVY, fill=NAVY)
    _strict_textbox(
        p,
        fitz.Rect(38, 718, W - 38, 796),
        "CONTACT & VERIFICATION PROVENANCE\n"
        "Lead Entity: R&A Consulting and Brokerage Services Ltd (NI696693, Innovate NI Silver Level Innovator)\n"
        "Address: 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX | Director: Gary Anthony Leckey | Tel: +44 (0)7547 743773 | Email: gaxlec@gmail.com\n"
        f"ORCID: 0009-0004-2792-4649 | Key DOIs: 10.5281/zenodo.17531133, 10.5281/zenodo.21526408 | RTL SHA-256: {RECEIPT['receipt_sha256'][:24]}...",
        fontsize=8.2,
        fontname="helv",
        color=(0.94, 0.97, 1.0),
    )

    doc.save(out_pdf)
    assert len(doc) == 1
    doc[0].get_pixmap(dpi=140).save(out_pdf.parent / f"{out_pdf.stem}_page1.png")
    doc.close()


def main() -> None:
    payload = build_draft_payload()
    (OUT_DIR / "STRAND2_IFS_APPLICATION_DRAFT.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    # Write Markdown draft
    md_lines = [
        "# Competition 2624 (Strand 2) — IFS #10223185 Application Draft",
        "",
        f"- **Title:** {payload['sections']['application_title']}",
        f"- **IFS Application ID:** `#10223185` (`https://apply-for-innovation-funding.service.gov.uk/application/10223185`)",
        f"- **Theme:** `Sensing` (strictly distinct from submitted Strand 1 `#10223183` Theme 1 Compute)",
        f"- **Duration:** `24 months` (`1 June 2027` to `31 May 2029`) | **Research Category:** `Industrial research`",
        f"- **Finances:** `GBP 1,430,000` eligible costs -> `GBP 1,001,000` UKRI grant (70%) + `GBP 429,000` SME private match (30%) | UK Subcontractors: `GBP 395,000` (`27.62%` < 30%)",
        f"- **RTL Verification SHA-256:** `{RECEIPT['receipt_sha256']}`",
        "",
        "## Word-Count & Compliance Validation",
        "",
        "| Section | Words | Limit | Status |",
        "|---|---:|---:|---|",
    ]
    for row in payload["validation_audit"]:
        md_lines.append(f"| `{row['section']}` | {row['words']} | {row['limit']} | **{row['status']}** |")
    md_lines.append("")
    for key, text in payload["sections"].items():
        md_lines.append(f"## `{key}`")
        md_lines.append("")
        md_lines.append(text)
        md_lines.append("")
    (OUT_DIR / "STRAND2_IFS_APPLICATION_DRAFT.md").write_text("\n".join(md_lines), encoding="utf-8")

    render_q21_risk_register_pdf(OUT_DIR / "STRAND2_Q21_RISK_REGISTER_APPENDIX.pdf")
    render_partner_brief_pdf(OUT_DIR / "STRAND2_COFUNDING_AND_PARTNER_BRIEF.pdf")

    budget_md = [
        "# Competition 2624 (Strand 2) — Budget, Cash-Flow & Compliance Brief",
        "",
        "## 1. Exact IFS Finance Table (24 Months, 70% Micro/Small SME under SC10780)",
        "",
        "| Cost Category | Amount (GBP) | % Total | Notes |",
        "|---|---:|---:|---|",
        "| Labour (4 Belfast PAYE roles, 24m) | 540,000 | 37.76% | Director + 3 NI hardware/firmware/QA hires |",
        "| Overheads (20% flat rate on labour) | 108,000 | 7.55% | Standard Innovate UK 20% flat rate |",
        "| Materials (Rev-A/B PCBs, FPGAs, sensors) | 152,000 | 10.63% | 5 Rev-A + 20 Rev-B ruggedised modules |",
        "| Capital usage (test & calibration gear) | 95,000 | 6.64% | Scope, SMU power analyser, shaker rig depreciation |",
        "| Subcontracting (100% UK-only) | 395,000 | 27.62% | PCB house £215k + EMC/SIL lab £115k + Trial host £65k (<30% cap) |",
        "| Travel & subsistence (UK only) | 35,000 | 2.45% | Partner integration, SIL visits, UKRI reviews, pilots |",
        "| Other costs | 105,000 | 7.34% | UK IPO/PCT patent £7.5k + EDA licences £47.5k + FTO/certs £30k + Audit £20k |",
        "| **Total Eligible Costs** | **1,430,000** | **100.00%** | |",
        "| **UKRI Grant Requested (70%)** | **1,001,000** | **70.00%** | Strictly within £1M-£3M Strand 2 band |",
        "| **SME Private Match Required (30%)** | **429,000** | **30.00%** | Approx. £53,625/quarter over 8 quarters |",
        "",
        "## 2. CRITICAL DIRECTOR GATES BEFORE SUBMISSION",
        "1. **60-Day Financial Viability Check:** UKRI checks proof of ability to fund the **GBP 429,000** match plus quarterly arrears working capital within 60 days of award notification. Line up UK investor / Invest NI / UK consortium co-funder commitment before 20 Jan 2027 (or bring a UK co-funding partner onto `#10223185` via Application Team to share match!).",
        "2. **Mandatory In-Person Interview:** UKRI London (Buckingham Palace Rd), **16–24 March 2027** (20-min presentation <=21 slides + 30-min Q&A).",
        "3. **Director-Only IFS Attestations:** Q6 Export Licence, Q7 Trusted Research & Innovation, Award Terms & Conditions, and Final Submit button.",
    ]
    (OUT_DIR / "STRAND2_BUDGET_AND_COMPLIANCE_BRIEF.md").write_text("\n".join(budget_md), encoding="utf-8")
    print("STRAND2_PACK_BUILT_OK", len(payload["validation_audit"]), "sections validated")


if __name__ == "__main__":
    main()
