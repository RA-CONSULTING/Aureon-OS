# Competition 2624 (Strand 2) — IFS #10223185 Application Draft

- **Title:** Aureon QGITA-Sense: Deterministic Event-Driven Structural-Anomaly Edge AI Sensor Module
- **IFS Application ID:** `#10223185` (`https://apply-for-innovation-funding.service.gov.uk/application/10223185`)
- **Theme:** `Sensing` (strictly distinct from submitted Strand 1 `#10223183` Theme 1 Compute)
- **Duration:** `24 months` (`1 June 2027` to `31 May 2029`) | **Research Category:** `Industrial research`
- **Finances:** `GBP 1,430,000` eligible costs -> `GBP 1,001,000` UKRI grant (70%) + `GBP 429,000` SME private match (30%) | UK Subcontractors: `GBP 395,000` (`27.62%` < 30%)
- **RTL Verification SHA-256:** `cc53bb83747fcee665e89b2f03fdddae4948373dc3552638ce34f1563445d62a`

## Word-Count & Compliance Validation

| Section | Words | Limit | Status |
|---|---:|---:|---|
| `application_title` | 9 | 25 | **PASS** |
| `project_summary` | 295 | 400 | **PASS** |
| `public_description` | 248 | 400 | **PASS** |
| `scope` | 327 | 400 | **PASS** |
| `q1_theme` | 1 | 10 | **PASS** |
| `q2_applicant_location` | 77 | 100 | **PASS** |
| `q3_animal_testing` | 1 | 5 | **PASS** |
| `q4_permits_and_licences` | 2 | 10 | **PASS** |
| `q5_international_collaboration` | 150 | 400 | **PASS** |
| `q6_export_licence` | 1 | 5 | **PASS** |
| `q7_trusted_research_and_innovation` | 245 | 400 | **PASS** |
| `q8_innovation_nature` | 197 | 400 | **PASS** |
| `q9_intellectual_property` | 1 | 5 | **PASS** |
| `q10_commercial_impact` | 23 | 400 | **PASS** |
| `q11_intellectual_property_detail` | 279 | 400 | **PASS** |
| `q12_problem` | 291 | 400 | **PASS** |
| `q13_idea` | 303 | 400 | **PASS** |
| `q14_benefits` | 307 | 400 | **PASS** |
| `q15_milestones` | 334 | 400 | **PASS** |
| `q16_delivery` | 287 | 400 | **PASS** |
| `q17_skills` | 277 | 400 | **PASS** |
| `q18_customers_detail` | 278 | 400 | **PASS** |
| `q19_differentiate` | 241 | 400 | **PASS** |
| `q20_route_to_market` | 272 | 400 | **PASS** |
| `q21_risk_detail` | 309 | 400 | **PASS** |

## `application_title`

Aureon QGITA-Sense: Deterministic Event-Driven Structural-Anomaly Edge AI Sensor Module

## `project_summary`

Aureon QGITA-Sense is a 24-month Theme 3 Sensing industrial research and physical hardware prototype programme led by R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland). Always-on industrial, energy, and autonomous edge sensors stream continuous high-rate vibration, acoustic, and inertial measurements into neural inference processors that spend over 95 per cent of their energy evaluating stationary, event-free background data. Conventional threshold triggers reduce average power but suffer from high false-wake rates in noisy industrial environments, defeating battery and energy-harvesting budgets.

We solve this sensing energy bottleneck by translating our published two-stage Quantum-Gravity-Inspired Temporal Anomaly and Lighthouse Consensus detection theory (DOI 10.5281/zenodo.17531133 and DOI 10.5281/zenodo.21526408) into a physical, clock-gated mixed-signal and FPGA edge sensor hardware module advancing from TRL 3 to TRL 6. Aureon QGITA-Sense integrates three proprietary hardware layers: (1) a fixed-point Stage-1 Fibonacci-Time-Lattice Curvature Engine running on a 192-byte on-chip SRAM ring buffer with zero off-chip DRAM transfers and zero runtime dividers; (2) a Stage-2 five-metric log-domain Lighthouse Consensus Wake-On-Event Gate combining linear, nonlinear, golden-scaled cross-scale coherence, curvature contrast, and sharpness via integer LUT addition; and (3) a deterministic single-cycle Fail-Closed Sensor Integrity and Wake Governor FSM that halts immediately on ADC rail saturation, supply droop, classifier watchdog expiry, or wake-flood faults.

Completed bit-exact SystemVerilog-2012 RTL co-simulation (SHA-256 verification receipt cc53bb83747fcee6) demonstrates 100.0 per cent structural-event recall, a 97.82 per cent downstream classifier sleep duty cycle (2.18 per cent active duty), a 31.42x system power reduction (185.0 mW continuous baseline reduced to 5.89 mW average), and 0.000585 fixed-point parity against floating-point reference maths. Over four hard stage gates, we will engineer custom multi-sensor PCBs, synthesise and close timing on low-power FPGA/SoC silicon, execute independent Scaling Inference Lab (SIL) joules-per-event benchmarking, and deliver 20 field-tested sensor modules ready for UK commercial deployment before 2030.

## `public_description`

Industrial machinery, offshore renewables, critical infrastructure, and autonomous platforms rely on continuous sensor monitoring to detect bearing wear, structural impacts, acoustic anomalies, and inertial faults before catastrophic failure. Deploying modern artificial intelligence directly at the sensor edge requires substantial electrical power because standard sensor nodes digitise, buffer in external memory, and run neural networks continuously even when nothing abnormal is occurring. This always-on inference tax limits battery life, increases thermal dissipation, and prevents reliable AI deployment in remote or power-constrained UK industrial environments.

Led by R&A Consulting and Brokerage Services Ltd in Belfast, Northern Ireland, Aureon QGITA-Sense develops a physical, event-driven edge AI sensor hardware module designed specifically to eliminate wasted inference energy at the sensor front end. Rather than running neural models on every incoming sample, a microwatt-class hardware co-processor continuously monitors multi-scale temporal geometry and five-metric signal coherence inside a tiny on-chip memory buffer. The downstream AI classifier remains completely clock-gated and asleep until a genuine structural anomaly passes deterministic multi-metric consensus, while an independent hardware safety state machine enforces fail-closed behaviour against sensor saturation, voltage brownouts, and runaway wake loops.

Over 24 months, this project progresses from verified digital hardware models to 20 ruggedised physical prototype modules validated through independent UK environmental testing, Scaling Inference Lab energy benchmarking, and calibrated industrial field trials. The project will establish UK-owned sensor hardware intellectual property, create skilled Belfast electronics and embedded AI engineering roles, and establish a credible commercial route to ultra-low-power autonomous sensing modules ahead of 2030.

## `scope`

Aureon QGITA-Sense directly targets Theme 3: Sensing within Strand 2 of Increasing Energy Efficiency of AI Systems. The programme advances UK AI hardware capability by delivering a novel, physical, event-driven sensor-to-inference hardware architecture (TRL 3 to TRL 6) that reduces edge sensing energy consumption by more than an order of magnitude without sacrificing structural-anomaly recall.

Market Need and End Users: UK operators of wind turbines, industrial rotating machinery, rail infrastructure, maritime autonomy, and defence-adjacent remote monitoring networks require continuous on-sensor AI diagnostics where mains power is absent and battery replacement is costly. Existing always-on microcontroller and edge-GPU sensor nodes burn 150 to 500 mW continuously on stationary background frames, whereas simple amplitude triggers fail under industrial vibration and electromagnetic interference. Our target customers are UK industrial instrumentation OEMs, condition-monitoring integrators, and autonomous-vehicle sensor suppliers seeking drop-in, ultra-low-power AI sensor modules with verifiable fail-closed telemetry.

Novel AI Hardware System and Downstream Commercialisation: We build a custom mixed-signal front-end carrier PCB coupled to a low-power FPGA/SoC running our proprietary three-layer QGITA-Sense RTL architecture: an SRAM-only Fibonacci-Time-Lattice curvature filter, a multiplier-free log-domain five-metric Lighthouse Consensus wake gate, and a single-cycle fail-closed wake governor FSM. Because this is a 24-month Strand 2 prototype project, delivery is governed by four explicit stage gates at Months 6, 12, 18, and 24 covering RTL closure, Rev-A hardware bring-up, independent Scaling Inference Lab (SIL) benchmarking alongside UKCA pre-compliance testing, and a 20-unit industrial field validation.

Strict Non-Overlap Declaration: This Strand 2 application is 100 per cent distinct from all other UKRI proposals by R&A Consulting and Brokerage Services Ltd. Prior UKRI AIRR Isambard-AI compute allocations funded completed software algorithm studies only. Our separate Strand 1 bid (Theme 1 Compute, Aureon Edge-GPNC) addresses 1.75-bit large language model weight decompression and BLE networking; our Frontier AI and Controllable AI bids address software governance and causal learning. Zero RTL modules, zero PCB hardware, zero work packages, and zero costs overlap between Strand 2 and any other UKRI application.

## `q1_theme`

Sensing

## `q2_applicant_location`

Lead applicant (solo SME): R&A Consulting and Brokerage Services Ltd (company number NI696693), 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX. All core R&D, RTL architecture, firmware integration, and system verification will be performed in Belfast, Northern Ireland. Planned UK-only subcontractors (totalling 27.62 per cent of project costs, under the 30 per cent cap) will be contracted solely within the United Kingdom (Northern Ireland and Great Britain) for mixed-signal PCB layout, environmental/EMC testing, and industrial bearing-rig validation.

## `q3_animal_testing`

No

## `q4_permits_and_licences`

Not applicable

## `q5_international_collaboration`

There is no international collaboration and zero overseas subcontracting in this project. R&A Consulting and Brokerage Services Ltd (registered in Belfast, Northern Ireland, United Kingdom) leads and executes all core system engineering, RTL design, embedded firmware, and commercial exploitation entirely within the United Kingdom. All three subcontracted technical packages (UK mixed-signal PCB and FPGA design house, UK independent environmental and EMC/SIL test laboratory, and UK industrial calibration test rig host) will be procured strictly from UK-registered organisations performing 100 per cent of work inside the United Kingdom, keeping total subcontracting at 27.62 per cent of eligible costs, strictly beneath the 30 per cent competition cap. Standard commercial off-the-shelf electronic components (low-power FPGA silicon, MEMS accelerometers, acoustic transducers, and passive parts) will be sourced through accredited UK electronics distributors with full supply-chain traceability. No overseas research collaborators, foreign funding bodies, or non-UK subcontractors participate in any stage of this 24-month programme.

## `q6_export_licence`

No

## `q7_trusted_research_and_innovation`

This project relates to UKRI Trusted Research and Innovation (TR&I) Principles because ultra-low-power autonomous edge AI sensor hardware has potential dual-use relevance across civil industrial monitoring and defence-adjacent remote perimeter, maritime, or autonomous platform diagnostics. Within the 17 sensitive areas of the UK National Security and Investment (NSI) Act 2021, this project is relevant to Artificial Intelligence, Advanced Materials and Computing Hardware (specifically low-power embedded semiconductor/FPGA sensing architectures), and Critical Suppliers to Government where industrial infrastructure monitoring may interface with national energy or transport assets.

Export Control Assessment: Under UK Strategic Export Control guidance for dual-use electronics and cryptography, no export control licence is currently required for this project. All hardware prototypes, RTL source files, PCB schematics, and test datasets remain solely within the United Kingdom throughout the 24-month programme with zero overseas partners or subcontractors. The module uses standard commercial off-the-shelf non-radiation-hardened FPGAs, standard industrial MEMS/acoustic sensors, and standard public SHA-256 integrity telemetry (not classified or bespoke military encryption); accordingly, zero items or substances on the UK Strategic Export Control List are produced or exported during project execution. Should future post-project export enquiries arise for defence-adjacent variants after 2029, R&A Consulting and Brokerage Services Ltd will submit formal Export Control Joint Unit (ECJU) SPIRE assessments prior to any international transfer.

TR&I Governance Controls: All proprietary RTL, schematics, and sensor datasets are stored in access-controlled UK repositories with signed cryptographic provenance, strict role-based access, and UK-only subcontractor non-disclosure agreements compliant with NPSA Trusted Research guidance.

## `q8_innovation_nature`

Hardware-led industrial research advancing a novel event-driven edge AI sensing architecture from TRL 3 (verified bit-exact SystemVerilog-2012 RTL co-simulation) to TRL 6 (20 ruggedised mixed-signal FPGA prototype modules validated in calibrated industrial environments and benchmarked via the Scaling Inference Lab).

The core innovation replaces continuous, memory-bound neural sensor polling with a two-stage physical hardware pre-processor grounded in multi-scale Fibonacci temporal curvature and five-metric log-domain consensus gating. Stage 1 evaluates five golden-ratio-eligible Fibonacci knot triples simultaneously over a 192-byte on-chip SRAM ring buffer using precomputed Q0.16 chord weights, eliminating external DRAM fetches and floating-point dividers. Stage 2 transforms the five-metric geometric mean into a hardware-efficient log2 piecewise-linear lookup and integer adder tree, asserting a deterministic clock-enable signal to wake a quantised downstream classifier only during confirmed structural events. Stage 3 wraps the entire sensor-to-classifier pipeline in a single-cycle fail-closed safety finite-state machine that traps ADC rail saturation, supply brownouts, watchdog stalls, and wake-flood denial-of-service conditions while logging cryptographic SHA-256 telemetry receipts. Unlike existing wake-on-motion MEMS chips (which use naive single-axis amplitude thresholds prone to false wakes) or always-on edge NPUs, Aureon QGITA-Sense combines high-specificity structural geometry filtering with deterministic hardware safety gating inside a single compact sensing module.

## `q9_intellectual_property`

Yes

## `q10_commercial_impact`

Not applicable. R&A Consulting and Brokerage Services Ltd is a UK-registered micro SME business applying as lead commercial organisation, not a research organisation.

## `q11_intellectual_property_detail`

R&A Consulting and Brokerage Services Ltd maintains a clean, legally ring-fenced separation between open-access Background IP and proprietary Foreground Hardware IP owned 100 per cent by the UK SME.

Background IP: Theoretical mathematical formulations of the two-stage QGITA Fibonacci-time-lattice detector and Lighthouse Consensus model are published as open-access research under CC-BY 4.0 by director Gary Anthony Leckey (ORCID 0009-0004-2792-4649; DOI 10.5281/zenodo.17531133, DOI 10.5281/zenodo.17531249, and DOI 10.5281/zenodo.21526408), alongside multi-channel phase-coherence benchmarking protocols (DOI 10.5281/zenodo.23977992) and open MIT software components in the Aureon OS repository. Background IP establishes transparent prior-art priority dates while keeping core software frameworks freely auditable.

Proprietary Foreground Hardware IP: All physical hardware implementations created during this 24-month Strand 2 project are locked exclusively as proprietary Foreground IP owned by R&A Consulting and Brokerage Services Ltd, with UK subcontractor agreements enforcing full IP assignment upon milestone payment. Foreground IP encompasses: (1) the fixed-point Q4.12 streaming Fibonacci-lattice SRAM ring-buffer RTL architecture and reciprocal chord-weight pipelines; (2) the multiplier-free log2 piecewise-linear five-metric Lighthouse Consensus hardware gate; (3) the deterministic single-cycle fail-closed sensor integrity and wake-flood governor FSM; (4) multi-sensor mixed-signal analogue front-end PCB layouts and power-gating schematics; and (5) calibrated SIL sensor test harnesses and field firmware.

Protection and Freedom-to-Operate Strategy: We budget GBP 7,500 (within the UKRI SME IP allowance) for a UK Chartered Patent Attorney to conduct formal Freedom-to-Operate searches across wake-on-event sensor silicon and file UK IPO and PCT priority patent applications covering the fixed-point Fibonacci-lattice hardware gate and fail-closed wake governor prior to Month 12 public demonstrations. RTL netlists and calibration coefficients are additionally protected as encrypted bitstreams and trade secrets, with zero IP overlap with our separate Strand 1 Theme 1 Compute (GPNC) hardware bid.

## `q12_problem`

Edge artificial intelligence deployed on physical sensors faces a severe sensing energy wall. Across industrial rotating machinery, offshore wind assets, rail condition monitoring, structural health sensing, and autonomous mobile platforms, sensors sample vibration, acoustic emission, inertial, and optical channels at 1 kHz to 100 kHz continuously. In real operational environments, genuine mechanical faults, impacts, or structural regime shifts occur during fewer than 2 per cent of operating hours; over 98 per cent of incoming telemetry is stationary background noise.

Current edge AI sensor architectures waste virtually their entire electrical and thermal budget evaluating this idle stream. Conventional MCU, DSP, and edge-NPU nodes digitise every sample continuously, transfer frames across off-chip DRAM or SPI buses, and run always-on neural inference consuming 150 to 500 mW continuously. At 185 mW continuous draw, a standard 10 Wh industrial lithium battery depletes in roughly 54 hours, forcing either expensive wired power installation, oversized battery packs, or aggressive duty-cycling schedules that miss short-duration transient faults lasting milliseconds.

Existing low-power wake-up mechanisms fail to solve this dilemma. Analogue envelope detectors and simple amplitude threshold triggers inside commercial MEMS accelerometers cannot distinguish true structural anomalies from ambient plant vibration, temperature drift, or electromagnetic spikes. Raising thresholds causes missed safety-critical faults; lowering thresholds triggers constant false wakes that keep the main AI processor powered on and collapse battery life. Equally, current low-power edge sensors lack deterministic hardware fault-containment: a saturated ADC rail, brownout droop, or stuck sensor can trigger infinite classifier wake loops or silently feed corrupted telemetry into downstream autonomous decision loops without cryptographic integrity proof. UK industrial and autonomous operators therefore lack a physical, verifiable sensor-front-end hardware module that cuts continuous edge AI sensing energy by more than an order of magnitude while guaranteeing deterministic fault-safe operation.

## `q13_idea`

Aureon QGITA-Sense solves the always-on edge sensing energy wall by moving multi-scale anomaly screening and safety governance into a deterministic, microwatt-class hardware co-processor placed directly between the sensor analogue front end and the neural classifier.

Our physical hardware architecture comprises three tightly integrated, proprietary layers designed for low-power FPGA/SoC implementation in Months 1 to 24 and a clear ASIC/SiP roadmap before 2030:
1. Stage-1 Fibonacci-Time-Lattice Curvature Engine (RTL): Streams signed Q4.12 ADC samples into a compact 192-byte on-chip SRAM ring buffer (96 samples, zero off-chip DRAM traffic). On every sample clock, five golden-ratio-eligible Fibonacci knot triples (taps 3, 5, 8, 13, 21, 34, and 55) evaluate scale-invariant linear-chord curvature deviation and local contrast using precomputed Q0.16 reciprocal weights, requiring zero floating-point dividers and suppressing stationary drift and periodic mains interference.
2. Stage-2 Five-Metric Log-Domain Lighthouse Consensus Gate (RTL): Candidate curvature points pass into a multiplier-free hardware AND-gate consensus unit combining linear lag-1 coherence, nonlinear squared-energy coherence, golden-scaled cross-scale coherence, Stage-1 effective curvature, and local median sharpness. By computing the weighted geometric mean strictly in fixed-point log2 space via compact lookup tables and integer addition, the gate achieves 0.000585 parity against floating-point reference maths while asserting a clean clock-enable signal only when multi-metric consensus exceeds adaptive noise-floor thresholds.
3. Stage-3 Deterministic Fail-Closed Sensor Integrity and Wake Governor FSM (RTL): Physically gates the downstream quantised neural classifier clock and power domain. It halts in exactly 1 clock cycle upon ADC rail saturation, supply voltage droop, classifier watchdog expiry, or consecutive wake-flood breaches, emitting chained SHA-256 hardware telemetry receipts.

Pre-project verification in SystemVerilog-2012 co-simulation (receipt cc53bb83747fcee6) proves 100.0 per cent recall on planted bearing-impact transients while keeping the downstream classifier asleep for 97.82 per cent of all frames. This Strand 2 Sensing hardware is 100 per cent separate from our Strand 1 Compute LLM weight-compression module.

## `q14_benefits`

Aureon QGITA-Sense delivers concrete, independently testable reductions in edge AI sensing energy, memory traffic, false-wake waste, and operational maintenance cost, engineered specifically for rigorous benchmarking on UK Scaling Inference Lab (SIL) sensor workloads.

Verified Baseline and Target Hardware KPIs:
1. System Power and Joules per Event: In verified bit-exact RTL co-simulation over 4,000 samples (1 kHz vibration/IMU stream), QGITA-Sense reduces average node power from a 185.0 mW continuous INT8 edge baseline to 5.89 mW (31.42x energy reduction; 185.0 mJ/s reduced to 5.89 mJ/s). Our physical Strand 2 FPGA/mixed-signal prototype targets at least 20x measured wall-plug joules-per-event reduction on real industrial vibration, acoustic, and IMU bench traces at 24 months, scaling to over 50x in post-project custom ASIC silicon.
2. Classifier Sleep Duty Cycle and Specificity: Achieved 97.82 per cent downstream sleep duty (2.18 per cent active) with 100.0 per cent structural-event recall and 0.05 per cent false-wake rate (2 false-wake frames in 3,940 evaluated frames), preventing the false-trigger thrashing that defeats simple amplitude wake chips.
3. Zero Continuous Off-Chip DRAM Energy: Stage-1 screening operates entirely inside a 192-byte on-chip SRAM ring buffer, eliminating continuous external DRAM refresh and bus switching during idle periods.
4. Deterministic Safety Latency: Verified 4 of 4 fault-injection halts execute in exactly 1 clock cycle (100 ns at 10 MHz gated sensing clock), meeting industrial safety-supervision timing margins.

SIL Testability and UK Economic/Environmental Impact: Every Rev-A and Rev-B prototype exposes synchronised hardware trigger pins, INA-series shunt power telemetry, and SHA-256 event counters so the Scaling Inference Lab can measure end-to-end joules per true-positive anomaly, recall, false-wake rate, and thermal dissipation independently. Extending wireless industrial AI sensor battery life from 2 days to over 2 months (or enabling perpetual vibration/solar energy harvesting) cuts field battery waste, lowers offshore maintenance helicopter/vessel visits, and positions UK SMEs as sovereign suppliers of low-power assured edge sensing hardware.

## `q15_milestones`

The 24-month programme (1 June 2027 to 31 May 2029) is structured into five Work Packages governed by four mandatory hard Stage Gates with quantitative pass/fail technical criteria:

WP1 (Months 1 to 6) — Hardware Architecture, RTL Closure, and Mixed-Signal Schematic Design: Finalise multi-sensor AFE (MEMS vibration, ultrasonic acoustic, 6-axis IMU) specifications, complete synthesis and static timing closure of QGITA-Sense RTL on target low-power FPGA/SoC silicon, file UK IPO priority patent, and sign off Rev-A PCB schematics with UK PCB subcontractor.
Stage Gate 1 (Month 6): Pass requires zero-error post-place-and-route RTL simulation matching floating-point reference within 0.002, on-chip SRAM under 4 KB, LUT utilisation under 35 per cent, and completed FTO/patent filing.

WP2 (Months 7 to 12) — Rev-A Hardware Bring-Up and Laboratory Calibration: Manufacture 5 Rev-A sensor carrier boards, execute board bring-up, calibrate analogue front-end noise floor, integrate clock-gated quantised event classifier, and validate all 4 hardware fail-closed fault modes on the bench.
Stage Gate 2 (Month 12): Pass requires working Rev-A silicon demonstrating at least 15x measured power reduction vs always-on baseline, 100 per cent single-cycle fault-halt verification, and under 1 per cent false-wake rate on calibrated vibration shaker tests.

WP3 (Months 13 to 18) — Rev-B Ruggedisation, Environmental Pre-Compliance, and SIL Benchmarking: Incorporate Rev-A learnings into 20 ruggedised IP67-ready Rev-B modules, complete UKCA/EMC pre-compliance and thermal cycling (-40 to +85 degrees C) via UK test house, and execute independent Scaling Inference Lab (SIL) joules-per-event evaluation.
Stage Gate 3 (Month 18): Pass requires independent SIL report confirming at least 20x energy reduction, at least 98 per cent structural-event recall, and passing pre-compliance EMC/thermal margins.

WP4 (Months 19 to 24) — Multi-Site Field Trials and Commercial Handover: Deploy 20 Rev-B modules across calibrated UK bearing-rig and autonomous-platform test hosts (Months 19 to 22), compile ASIC/SiP tape-out specification and customer SDK, and complete independent financial/project audit.
Stage Gate 4 (Month 24): Pass requires 1,000+ cumulative field operating hours, TRL 6 verification dossier, and signed pilot evaluation feedback from at least 3 UK industrial OEMs.

## `q16_delivery`

R&A Consulting and Brokerage Services Ltd will manage delivery through disciplined systems-engineering governance, quarterly UKRI financial tracking, and hard-gated subcontractor milestones tailored for a 24-month hardware prototype programme.

Project Management Structure: Director Gary Anthony Leckey acts as Programme Director and Principal Systems Architect, supported by three dedicated Belfast PAYE engineering hires onboarded across Months 1 to 4 (Senior Mixed-Signal/FPGA Engineer, Embedded Sensor Firmware and SIL Engineer, and Hardware QA and Integration Engineer). Weekly sprint reviews track RTL regression tests, hardware issue logs, and component lead times; monthly Stage-Gate Readiness Reviews verify quantitative KPIs before authorising hardware spins or subcontractor stage payments.

UK Subcontractor Control (27.62 per cent of costs, strictly under 30 per cent cap): Three bounded UK subcontractor packages de-risk physical hardware execution without surrendering core IP: (1) UK Mixed-Signal PCB and FPGA Design House (GBP 215,000) contracted on fixed-milestone statements of work for Rev-A/Rev-B multi-layer layout, signal-integrity simulation, and hardware bring-up support; (2) UK Independent Environmental, EMC, and SIL Test Laboratory (GBP 115,000) providing accredited thermal/EMC chambers and independent power/energy instrumentation; and (3) UK Industrial Field-Trial Host (GBP 65,000) supplying calibrated rotating-machinery rigs and autonomous testbeds.

Quality Assurance, Reproducibility, and Budget Governance: Every RTL commit, firmware build, and bench capture runs through automated deterministic regression suites producing SHA-256 verification receipts. All work packages adhere to ISO 9001-aligned hardware revision control, bill-of-materials dual-sourcing for long-lead components, and quarterly cash-flow reconciliation in arrears. Regarding the 30 per cent private match requirement (GBP 429,000 across 24 months, averaging GBP 53,625 per quarter), R&A maintains transparent financial planning combining retained company operating profits (GBP 76,000 operating profit in FY2026) with planned private equity/industrial co-investment to be fully documented and evidenced prior to Innovate UK's 60-day pre-offer financial viability check.

## `q17_skills`

The delivery team combines proven sovereign systems-architecture and algorithm-to-RTL delivery from Belfast with specialist UK mixed-signal hardware, environmental test, and industrial calibration partners.

Lead Applicant Track Record: R&A Consulting and Brokerage Services Ltd (NI696693, Innovate NI Silver Level Innovator, July 2025) is led by Gary Anthony Leckey (ORCID 0009-0004-2792-4649), author of 81 open-access technical publications on Zenodo covering temporal structural-anomaly detection (QGITA, DOI 10.5281/zenodo.17531133), phase-coherence signal analysis (DOI 10.5281/zenodo.23977992), and verifiable autonomous systems. Gary has successfully delivered large-scale computational validation on UK national infrastructure (UKRI AIRR Isambard-AI) and has already engineered, tested, and verified the complete 4-module SystemVerilog-2012 QGITA-Sense RTL suite and bit-exact Python co-simulation harness ahead of application submission (passing 5 of 5 automated verification tests).

Planned Belfast Engineering Team (3 Full-Time Hires): Because R&A currently operates with 1 FTE director, the Strand 2 labour budget (GBP 540,000) specifically funds three experienced Northern Ireland PAYE hires recruited through Belfast's established semiconductor and electronics talent pool (Queen's University Belfast ECIT and Ulster University graduates): (1) Senior Mixed-Signal/FPGA Engineer (10+ years RTL synthesis, low-power clock gating, ADC interfacing); (2) Embedded Sensor Firmware and SIL Engineer (real-time C/Rust, quantised TinyML classifiers, automated power telemetry); and (3) Hardware QA and Field Integration Engineer (environmental qualification, industrial protocols, field diagnostics).

Specialist UK Subcontractors: To eliminate first-time PCB/EMC delivery risk, we pair our Belfast team with an established UK mixed-signal PCB/FPGA design house (GBP 215,000), a UKAS-accredited UK EMC/environmental and SIL-aligned measurement facility (GBP 115,000), and a UK industrial rotating-machinery calibration host (GBP 65,000). Shortlisted UK engineering houses and Belfast university hardware contacts are engaged during Q1 2027 so signed statements of work are ready prior to the June 2027 start date.

## `q18_customers_detail`

Our primary customers are UK and European industrial instrumentation OEMs, predictive-maintenance system integrators, offshore renewable asset operators, and autonomous robotics/UAV platform manufacturers deploying continuous AI diagnostics on battery-powered or energy-harvesting edge nodes.

Quantified Customer Pain and Value Proposition: Industrial condition-monitoring vendors supplying wireless vibration and acoustic sensors for wind turbines, pumps, compressors, and rail bogies face a hard trade-off: standard wireless MEMS sensors either stream raw data over power-hungry radios or run simplistic RMS thresholds that miss early bearing spalling until failure is imminent. Adding always-on edge AI currently drains batteries within days, making unmanned site deployment commercially unviable. Aureon QGITA-Sense gives OEMs a compact, drop-in sensing module that delivers continuous high-specificity AI anomaly detection at under 6 mW average power—extending battery intervals by over 20x, enabling vibration/solar harvesting, and providing cryptographically signed SHA-256 event logs required for regulated safety and insurance audits.

Target Beachhead Segments (2029 to 2030):
1. Offshore Wind and Energy Infrastructure Monitoring (UK North Sea and Irish Sea): High-cost maintenance environments where avoiding a single unscheduled offshore technician visit saves GBP 15,000 to GBP 40,000 per turbine.
2. Industrial Rotating Machinery and Smart Manufacturing OEMs: Retrofit wireless vibration/acoustic AI sensor pods priced at GBP 250 to GBP 450 per module (bill-of-materials target under GBP 65 at 5,000-unit volume).
3. Autonomous Maritime, Rail, and Defence-Adjacent Edge Platforms: High-assurance inertial/acoustic anomaly nodes requiring deterministic fail-closed hardware supervision.

Customer Engagement Plan: During Months 1 to 12, we will establish an Industry Advisory Group of 5 to 8 UK condition-monitoring and autonomy OEMs (via Innovate UK Business Connect and Belfast/ECIT industry networks), converting at least 3 into paid or host-site Rev-B field-trial evaluators in Months 19 to 22.

## `q19_differentiate`

Aureon QGITA-Sense differentiates sharply from three incumbent classes of edge sensing hardware across energy efficiency, specificity, memory footprint, and verifiable safety:

1. Versus Always-On Edge AI Microcontrollers and NPUs (e.g., Cortex-M55/Ethos-U55, Jetson Orin Nano, Hailo-8): General-purpose edge NPUs optimise peak TOPS/W during continuous matrix multiplication, still burning 150 to 5,000 mW continuously because they lack a domain-specific pre-inference structural gate. QGITA-Sense sits ahead of the classifier, keeping the NPU/MCU completely clock-gated for 97.8 per cent of operating time and slashing end-to-end node energy by 31.4x in verified co-simulation.
2. Versus Commercial Wake-on-Motion MEMS Chips (e.g., STMicroelectronics LSM6DSV, Bosch BHI360, ADI ADXL372): Current smart MEMS chips rely on simple amplitude thresholds, basic finite-state counters, or single-scale decision trees that trigger frequent false wakes in noisy industrial vibration environments and lack multi-scale temporal geometry analysis. QGITA-Sense's Stage-1 Fibonacci-Time-Lattice evaluates five golden-ratio-locked time scales simultaneously in 192 bytes of SRAM, while Stage-2 requires five-metric consensus (linear, nonlinear, cross-scale coherence, curvature, and sharpness) before waking the AI classifier, cutting false wakes to 0.05 per cent without sacrificing 100 per cent transient recall.
3. Versus Neuromorphic Event-Based Vision/Audio Chips (e.g., Prophesee, SynSense): Neuromorphic ASICs require non-standard asynchronous event sensors and proprietary spiking toolchains that disrupt existing industrial OEM sensor supply chains. QGITA-Sense works directly with standard, low-cost commercial MEMS vibration, acoustic, and IMU transducers over standard SPI/I2S interfaces while adding a unique single-cycle fail-closed safety FSM and SHA-256 telemetry receipts—capabilities absent from competing low-power sensor hubs.

## `q20_route_to_market`

R&A Consulting and Brokerage Services Ltd will commercialise Aureon QGITA-Sense through a staged, capital-efficient B2B hardware and IP licensing roadmap delivering revenue-generating UK products ahead of the 2030 target.

Stage 1 (Months 19 to 24 — End of Strand 2, 2029): Deliver 20 ruggedised TRL 6 FPGA/mixed-signal evaluation kits with C/Python SDKs and independent SIL benchmark dossiers to UK condition-monitoring and autonomy OEMs. Convert at least 3 field-trial hosts into paid non-recurring engineering (NRE) integration agreements and initial low-volume production orders.

Stage 2 (Late 2029 to 2030 — Dual Commercialisation Model):
1. Drop-In Sovereign Sensor Module Sales (Direct and OEM Distribution): Manufacture commercial low-power FPGA/SoC QGITA-Sense modules via UK contract electronics manufacturers (CEMs) at sub-GBP 65 BOM and GBP 280 to GBP 420 wholesale ASP (65+ per cent gross margin), targeting 3,000+ cumulative units across UK offshore wind, rail, and manufacturing monitoring in Year 1–2 post-project (GBP 0.9M to GBP 1.3M annualised module revenue).
2. Soft-IP Core and ASIC Chiplets Licensing: License the patented QGITA-Sense RTL IP core (Verilog/SystemVerilog) to global MEMS, MCU, and industrial-SoC semiconductor vendors on an upfront NRE fee (GBP 150,000 to GBP 350,000 per tape-out) plus per-die royalties (GBP 0.50 to GBP 1.50 per chip), unlocking high-volume embedded integration without requiring R&A to self-fund an immediate multi-million-pound standalone wafer fab.

Private Match and Follow-On Scale-Up Capital: To satisfy Strand 2's 30 per cent private match (GBP 429,000 over 24 months) and fund post-2029 ASIC tape-out and UKCA/CE full certification, R&A will pair retained operating earnings with UK deep-tech seed/Series A equity and Invest Northern Ireland R&D/export growth support, retaining core IP ownership and high-value engineering employment in Belfast.

## `q21_risk_detail`

Our top project risks span technical hardware delivery, commercial match-funding viability, and supply-chain/IP compliance, each assigned an owner, quantitative trigger, and mitigation plan detailed further in the attached 2-page Risk Register appendix:

1. Private Match-Funding and Quarterly Cash-Flow Risk (High Impact, Medium Likelihood): At 70 per cent grant intervention on GBP 1,430,000 costs, R&A must fund GBP 429,000 private match plus quarterly arrears working capital (approx. GBP 178,750 gross quarterly spend). Mitigation: Engage UK deep-tech equity investors, Innovate NI co-funding advisers, and potential UK industrial consortium co-funders immediately in Q1 2027 so audited cash/equity commitment is evidenced ahead of Innovate UK's 60-day pre-offer financial viability check, alongside an optional modular scope down-sizing contingency if a UK consortium co-funder joins prior to contract.
2. Mixed-Signal Noise Floor and False-Wake Drift in Industrial Field Conditions (High Impact, Medium Likelihood): Real rotating-machinery vibration and EMI may elevate false-wake rates above our 1 per cent target, eroding energy savings. Mitigation: Design dual-stage analogue anti-aliasing and shielded differential AFE layouts with our UK PCB house; implement runtime adaptive Lighthouse noise-floor calibration (mu_L + k*sigma_L); gate Rev-B manufacture on passing Stage Gate 2 shaker-rig specificity tests.
3. FPGA Static Power Floor Limiting Prototype Energy Gain (Medium Impact, Medium Likelihood): Commercial FPGA quiescent leakage can mask microwatt RTL savings. Mitigation: Select ultra-low-static-power flash/FD-SOI FPGA families (e.g., Lattice Certus-NX / Microchip PolarFire / ultra-low-power MCU+eFPGA), aggressively power-gate the classifier rail via hardware load switches controlled by the Stage-3 FSM, and publish both measured FPGA wall-plug joules/event and validated post-synthesis 28nm ASIC projections for SIL reporting.
4. Recruitment Timing and IP Freedom-to-Operate (Medium Impact, Low-Medium Likelihood): Delayed Belfast hiring or overlapping wake-on-motion patents could slow WP1. Mitigation: Pre-engage UK PCB subcontractor to bridge Months 1 to 3 while recruiting 3 Belfast engineers via QUB/Ulster pipelines, and complete Chartered Patent Attorney FTO clearance before Month 6 Stage Gate 1.
