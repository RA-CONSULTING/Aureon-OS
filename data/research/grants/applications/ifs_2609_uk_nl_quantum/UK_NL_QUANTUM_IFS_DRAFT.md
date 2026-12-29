# Competition 2609 (UK-NL Quantum Technology 2026) — Complete IFS Application Draft

- **Closes:** `9 February 2027, 11:00am GMT` (No interview; ~33% historical success rate)
- **UK Budget:** `GBP 380,000` eligible costs -> `GBP 266,000` UKRI Grant (70%) + `GBP 114,000` SME match | UK Subcontractors: `GBP 68,000` (`17.89%` < 20% cap)
- **Verification SHA-256:** `ed53b5aadb3fcbc150c8c008595698ec035a905c88bf1ba89be3d08b26d079c0`

| Section | Words | Limit | Status |
|---|---:|---:|---|
| `application_title` | 11 | 25 | **PASS** |
| `project_summary` | 295 | 400 | **PASS** |
| `public_description` | 212 | 400 | **PASS** |
| `scope` | 263 | 400 | **PASS** |
| `q1_applicant_location` | 88 | 400 | **PASS** |
| `q2_animal_testing` | 1 | 5 | **PASS** |
| `q3_permits_and_licences` | 2 | 10 | **PASS** |
| `q4_international_collaboration` | 133 | 400 | **PASS** |
| `q5_export_licence` | 1 | 5 | **PASS** |
| `q6_trusted_research_and_innovation` | 206 | 400 | **PASS** |
| `q7_need_or_challenge` | 253 | 400 | **PASS** |
| `q8_approach_and_innovation` | 285 | 400 | **PASS** |
| `q9_team_and_resources` | 227 | 400 | **PASS** |
| `q10_market_awareness` | 215 | 400 | **PASS** |
| `q11_outcomes_and_route_to_market` | 251 | 400 | **PASS** |
| `q12_wider_impacts` | 205 | 400 | **PASS** |
| `q13_project_management` | 261 | 400 | **PASS** |
| `q14_risks` | 253 | 400 | **PASS** |
| `q15_added_value` | 205 | 400 | **PASS** |
| `q16_costs_and_value_for_money` | 274 | 400 | **PASS** |

## `application_title`

Aureon-NL QGITA-Readout: Deterministic Real-Time Qubit Trajectory Discrimination and Pulse-Safety Control Electronics

## `project_summary`

Aureon-NL QGITA-Readout is a 24-month UK-Netherlands bilateral industrial research project developing deterministic, ultra-low-latency FPGA qubit readout discrimination and cryogenic pulse-safety control electronics for second-generation superconducting and spin quantum processors. Led in the United Kingdom by R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland) alongside an independent Netherlands quantum hardware business partner (applying in parallel to RVO; partner confirmation finalised prior to submission), the consortium targets two core competition themes: manufacturing and assembly of enabling quantum control electronics and hybrid quantum-classical workflows.

State-of-the-art superconducting and semiconductor spin qubits suffer from mid-readout T1 energy relaxation jumps during 500 to 1,200 ns dispersive measurement pulses, causing standard boxcar matched-filter integrators to misclassify excited states and degrade Bell entanglement visibility and fault-tolerant syndrome decoding. Aureon-NL QGITA-Readout introduces a three-layer proprietary UK FPGA architecture integrated directly onto Dutch open-architecture quantum control electronics and cryogenic testbeds: (1) a 500 MSPS Q1.15 streaming IQ matched-filter demodulator exposing partial trajectory integrals every 32 ns; (2) a real-time Fibonacci-spaced trajectory curvature discriminator (adapted from our published QGITA structural-event framework, DOI 10.5281/zenodo.17531133) that detects mid-measurement T1 relaxation inflections in hardware without neural-network latency; and (3) a deterministic single-cycle fail-closed cryogenic pulse-safety and conditional-reset finite-state machine halting RF overdrive or thermal faults in 2 ns inside a bounded 240 ns mid-circuit feed-forward loop.

Pre-project bit-exact RTL co-simulation over 4,000 dispersive shots (SHA-256 receipt ed53b5aadb3fcbc1) demonstrates single-shot readout fidelity rising from 98.35 per cent (boxcar baseline) to 99.325 per cent (59.09 per cent assignment-error reduction) and two-qubit Bell/CHSH visibility rising from S = 2.6237 to S = 2.7306 (exceeding the classical bound of 2.0). UK eligible costs total GBP 380,000 (GBP 266,000 UKRI grant at 70 per cent; 17.89 per cent UK subcontracting under the 20 per cent cap) paired with balanced Dutch partner effort.

## `public_description`

Second-generation quantum computers and quantum sensors exploit fragile quantum superposition and entanglement to solve chemistry, materials, cryptography, and metrology problems intractable for classical machines. However, reading out the state of a quantum bit accurately and fast enough to trigger real-time error-correction pulses remains one of the hardest hardware bottlenecks in scaling from tens to hundreds of physical qubits. During a typical one-microsecond readout pulse, an excited qubit can decay to its ground state mid-measurement, fooling standard electronic integrators and injecting errors directly into quantum error-correction cycles.

Aureon-NL QGITA-Readout unites Belfast-based R&A Consulting and Brokerage Services Ltd with an independent Netherlands quantum hardware partner to engineer, fabricate, and cryogenically validate a deterministic real-time qubit trajectory discriminator and pulse-safety FPGA controller. By analysing multi-scale geometric curvature along partial IQ readout trajectories every 32 nanoseconds directly inside room-temperature control electronics, the module identifies mid-readout relaxation jumps on the fly and triggers conditional qubit reset pulses within 240 nanoseconds while protecting delicate millikelvin cryostats against microwave overdrive faults.

Over 24 months, the bilateral UK-Netherlands team will co-design, benchmark, and verify the hardware on real second-generation cryogenic quantum hardware in the Netherlands, creating open-architecture UK control IP, strengthening UK-Netherlands quantum supply chains, and opening a direct commercial route into European and global quantum computing and sensing laboratories.

## `scope`

Aureon-NL QGITA-Readout sits squarely within the scope of UK-Netherlands Co-Innovation for Quantum Technology 2026, addressing second-generation quantum technologies that directly exploit quantum superposition and entanglement across two official themes: (1) Enabling quantum hardware control electronics and (2) Hybrid quantum-classical mid-circuit feed-forward workflows.

Second-Generation Quantum Focus: The project directly improves dispersive single-shot projective readout fidelity, mid-circuit conditional qubit reset, and two-qubit Bell/CHSH entanglement verification (S well above 2.0) on superconducting transmon or semiconductor spin quantum processors. It is not classical computing or post-quantum software cryptography: the deliverable is deterministic low-latency physical FPGA readout and pulse-safety hardware operating directly inside the closed quantum measurement-and-feedback loop.

Bilateral UK-Netherlands Synergy: The United Kingdom lead (R&A Consulting and Brokerage Services Ltd, Belfast) contributes proprietary real-time trajectory-discrimination RTL, deterministic fail-closed cryogenic safety logic, and automated hardware verification tooling (UK costs GBP 380,000, requesting GBP 266,000 UKRI grant at 70 per cent). Our independent Netherlands for-profit quantum hardware partner (applying in parallel to RVO; illustrative NL effort EUR 350,000, keeping UK/NL country cost share balanced near 56/44 per cent, well below the 70 per cent single-country cap) contributes open-architecture quantum control cluster integration, cryogenic RF front-end interfaces, and millikelvin QPU/sensor bench validation.

Strict Non-Overlap Declaration: This bilateral quantum control electronics project is 100 per cent distinct from all other UKRI bids by R&A. Our Strand 1 AI bid addresses 1.75-bit classical LLM weight compression over BLE; our Strand 2 AI bid addresses industrial vibration/IMU sensing; our Frontier AI and Controllable AI bids address software governance and causal learning. Zero RTL modules, zero testbeds, zero work packages, and zero costs overlap.

## `q1_applicant_location`

UK Lead SME: R&A Consulting and Brokerage Services Ltd (NI696693), 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX, United Kingdom. UK Subcontractor (17.89 per cent of UK costs, strictly under 20 per cent cap): UK RF/FPGA hardware integration house located in the United Kingdom (Northern Ireland / Great Britain). Netherlands Partner: Independent Netherlands for-profit quantum hardware SME (Delft / Eindhoven / Twente quantum ecosystem, registered in the Netherlands and applying concurrently to RVO; final legal name and KvK number entered upon consortium signature prior to 9 February 2027).

## `q2_animal_testing`

No

## `q3_permits_and_licences`

Not applicable

## `q4_international_collaboration`

This is a mandatory bilateral UK-Netherlands collaborative industrial research project jointly supported by Innovate UK (United Kingdom) and RVO (Netherlands Enterprise Agency). R&A Consulting and Brokerage Services Ltd (Belfast, Northern Ireland) leads the UK work packages (RTL design, fixed-point trajectory discriminator verification, fail-closed pulse-safety FSM, and UK hardware bench testing), representing approximately 56 per cent of combined bilateral costs (strictly below the 70 per cent single-country limit). Our independent, unlinked Netherlands for-profit quantum SME partner leads the Dutch work packages funded via RVO (control-cluster backplane integration, cryogenic coaxial RF loopback, and real multi-qubit dispersive readout validation on Dutch cryogenic quantum hardware), representing approximately 44 per cent of combined bilateral costs. All UK subcontracting (GBP 68,000 = 17.89 per cent of UK costs) is procured strictly within the United Kingdom with zero overseas subcontracting.

## `q5_export_licence`

No

## `q6_trusted_research_and_innovation`

This project relates to UKRI Trusted Research and Innovation (TR&I) Principles because enabling quantum control electronics sits within the Quantum Technologies sensitive sector of the 17 areas of the UK National Security and Investment (NSI) Act 2021, and quantum computing hardware can carry long-term dual-use relevance across civil scientific simulation and strategic communications or sensing. The collaboration is strictly bilateral between the United Kingdom and the Netherlands (a NATO, Five-Eyes-adjacent allied European partner under RVO/UKRI joint oversight), with zero third-country partners or overseas subcontractors.

Export Control Assessment: Under UK Strategic Export Control guidance (specifically Military and Dual-Use Category 3/4 thresholds for quantum computers), current UK/Wassenaar quantum export controls apply to complete quantum computers exceeding 34 physical qubits with error rates below stringent CNOT thresholds. Our project develops room-temperature classical FPGA readout-discrimination and pulse-safety firmware/hardware tested on small-scale academic/SME 2-to-16-qubit Dutch testbeds; accordingly, zero controlled quantum computers or UK Strategic Export Control List items are manufactured or exported, and no export control licence is required during project execution. Prior to any post-2029 commercial shipment of high-channel-count readout controllers, R&A and our Dutch partner will complete formal ECJU SPIRE and Dutch CDIU export-control screening. All bilateral RTL repositories enforce signed provenance, role-based access, and NPSA Trusted Research governance.

## `q7_need_or_challenge`

Second-generation superconducting and semiconductor spin quantum processors face an acute measurement-and-feedback bottleneck on the path from noisy intermediate-scale devices to fault-tolerant logical qubits. Quantum error correction (such as surface and colour codes) requires repeated mid-circuit stabiliser measurements with single-shot assignment errors well below 1 per cent and conditional feed-forward reset latencies under 300 nanoseconds.

In real millikelvin quantum hardware, however, readout pulses lasting 500 to 1,200 nanoseconds compete directly against finite qubit energy-relaxation times (T1 of 15 to 80 microseconds). Standard room-temperature FPGA readout electronics integrate complex I/Q resonator waveforms using linear boxcar or static matched filters. Whenever an excited qubit (state 1) decays to its ground state (state 0) halfway through the measurement window, linear integration averages the two states together and misassigns the shot as ground state 0. Even on flagship systems such as Google Willow (0.77 per cent readout error) and IBM Heron r3 (0.39 per cent), readout errors remain comparable to or larger than two-qubit gate errors, directly degrading Bell/CHSH entanglement fidelity and forcing higher physical qubit overhead.

Attempting to solve mid-readout decay using host-CPU machine learning or deep neural networks adds microseconds of PCIe round-trip latency—exceeding qubit coherence windows and breaking real-time mid-circuit reset. Simultaneously, commercial readout clusters lack deterministic hardware pulse-safety supervision capable of halting microwave overdrive or thermal quench anomalies in a single FPGA clock cycle. European and UK quantum hardware integrators urgently need lightweight, deterministic, sub-250-nanosecond FPGA trajectory discriminators that recover T1 jump errors on chip and integrate cleanly into open-architecture Dutch-UK quantum control stacks.

## `q8_approach_and_innovation`

Aureon-NL QGITA-Readout solves the mid-readout T1 decay and feedback-latency bottleneck through a novel three-layer deterministic FPGA architecture co-integrated with Dutch open-architecture quantum control electronics.

Technical Innovation (Three Proprietary UK RTL Layers):
1. Streaming Q1.15 IQ Matched-Filter Demodulator (iq_matched_demodulator.sv): Processes 500 MSPS dispersive resonator ADC streams in fixed point, emitting running partial trajectory projections every 16 samples (32 ns) with zero external DRAM accesses.
2. Real-Time Fibonacci-Spaced Trajectory Jump Discriminator (qgita_jump_discriminator.sv): Adapts our published QGITA multi-scale temporal curvature framework (DOI 10.5281/zenodo.17531133) directly to quantum measurement trajectories. Instead of waiting solely for the final boxcar integral or invoking slow neural inference, the module evaluates discrete trajectory slope inflections across Fibonacci-spaced slice ratios (slices 3, 5, 8, and 13) in parallel integer logic. When an initially excited state-1 trajectory exhibits a sharp negative curvature kink matching a T1 relaxation jump, the discriminator authenticates and preserves the true initial excited state within 2 clock cycles of window completion.
3. Deterministic Single-Cycle Cryogenic Pulse-Safety and Reset FSM (deterministic_syndrome_fsm.sv): Issues conditional pi-pulse reset triggers inside a guaranteed 240 ns closed-loop envelope while hard-halting microwave/optical drive in exactly 1 clock cycle (2 ns at 500 MHz) upon RF overdrive, cryostat thermal alert, or feedback deadline breach.

Verified Pre-Project Baseline (receipt ed53b5aadb3fcbc1): Over 4,000 simulated dispersive shots (1.024 us window, T1 = 18 us, HEMT noise), QGITA-Readout lifts single-shot fidelity from 98.35 per cent (boxcar) to 99.325 per cent—slashing assignment error by 59.09 per cent (from 1.65 per cent to 0.675 per cent) and boosting two-qubit Bell/CHSH visibility from S = 2.6237 to S = 2.7306. In Months 1 to 24, our Dutch partner integrates the IP onto physical quantum control clusters and validates multi-qubit entanglement readout inside a live millikelvin dilution refrigerator.

## `q9_team_and_resources`

The bilateral consortium pairs Belfast-based real-time signal-architecture and deterministic RTL engineering with world-leading Netherlands quantum hardware and cryogenic testbed infrastructure.

UK Lead Team (R&A Consulting and Brokerage Services Ltd, Belfast): Director Gary Anthony Leckey (ORCID 0009-0004-2792-4649, Innovate NI Silver Level Innovator) leads UK systems architecture and algorithm-to-RTL translation, building on 81 Zenodo technical publications including QGITA structural-event detection (DOI 10.5281/zenodo.17531133) and published noisy quantum-processor benchmarks (DOI 10.5281/zenodo.24781297, benchmarking against Quantinuum Helios, Google Willow, and IBM Heron r3). Ahead of submission, Gary engineered and verified the complete 4-module SystemVerilog-2012 Aureon-NL QGITA-Readout RTL suite and 4,000-shot dispersive simulation testbench.

UK Project Hires and Subcontractor: The UK budget (GBP 380,000) funds Gary (0.5 FTE, 24m) plus one dedicated Senior UK FPGA/DSP Engineer (1.0 FTE, 22m, recruited from Belfast's QUB ECIT / UK quantum electronics pool) and one bounded UK RF/FPGA Hardware Integration Subcontractor (GBP 68,000 = 17.89 per cent of UK costs, strictly under the 20 per cent cap) responsible for high-speed JESD204B/ADC carrier bring-up and automated timing sign-off.

Netherlands Partner Resources (RVO Parallel Application): Our independent Netherlands for-profit quantum hardware SME partner (Delft/QuTech or Eindhoven/Twente open-architecture quantum ecosystem) provides room-temperature modular quantum control hardware, cryogenic dilution-refrigerator access, calibrated superconducting or spin QPU test chips, and Dutch quantum experimental physicists. Combined resources avoid duplicating costly cryostats in Belfast while granting Dutch control-electronics hardware a differentiated UK real-time discrimination IP module.

## `q10_market_awareness`

The global quantum computing and sensing hardware control-electronics market is expanding rapidly as national quantum centres, cloud QPU operators, and defence/pharma R&D labs scale from 10-qubit prototypes to 100-to-1,000-qubit logical-qubit demonstrators between 2027 and 2032. Room-temperature microwave/optical control and readout stacks typically represent 15 to 25 per cent of total quantum computer capital expenditure—an addressable global control-electronics sub-market exceeding GBP 350 million annually by 2030.

Market Dynamics and Competitor Landscape: Leading control-electronics vendors—including Qblox (Netherlands), Zurich Instruments (Switzerland), Quantum Machines (Israel), and Keysight (USA)—compete fiercely on channel density, phase noise, and real-time feed-forward latency. While Quantum Machines and Zurich Instruments offer programmable FPGA pulse sequencers and basic weighted-integration discriminators, handling mid-readout T1 decay and multi-scale non-Gaussian amplifier glitches typically requires custom user-coded ML pipelines that consume large FPGA DSP arrays or break sub-250 ns timing determinism.

Target Customer Segments: (1) Open-architecture quantum control-cluster OEMs in the Netherlands, UK, and EU seeking drop-in high-fidelity readout IP cores to differentiate their hardware racks; (2) National quantum testbeds (UK National Quantum Computing Centre at Harwell, Quantum Delta NL, European EuroHPC quantum hubs); and (3) Commercial superconducting, spin, and NV-centre quantum sensor developers requiring real-time deterministic readout verification. Both UK and Dutch ecosystems have formally prioritised open-architecture modular supply chains, creating immediate commercial pull for interoperable UK-NL readout IP.

## `q11_outcomes_and_route_to_market`

By Month 24 (May 2029), Aureon-NL QGITA-Readout will deliver a cryogenically validated, open-architecture FPGA readout-discrimination and pulse-safety IP core plus reference hardware card achieving verified sub-1 per cent single-shot assignment error, sub-240 ns closed-loop conditional reset latency, and documented Bell/CHSH visibility uplift on physical Dutch quantum hardware.

Joint Exploitation and Commercialisation Model (2029 to 2032):
1. OEM Firmware / Soft-IP Core Licensing (UK Lead Revenue): R&A Consulting and Brokerage Services Ltd owns 100 per cent of the UK Foreground RTL IP (iq_matched_demodulator, qgita_jump_discriminator, deterministic_syndrome_fsm) and licenses encrypted FPGA IP bitstreams/cores to our Dutch hardware partner (on agreed preferred consortium terms) and third-party European/UK quantum control vendors via annual per-rack seat licences (GBP 4,000 to GBP 8,000 per control cluster) plus NRE integration fees (GBP 45,000 to GBP 90,000).
2. Joint Hardware Bundle Sales (Dutch Partner Channel): Our Dutch partner integrates QGITA-Readout as a premium high-fidelity readout option across its international quantum control and diagnostic hardware catalogue, accelerating immediate access to over 100 global quantum laboratories without R&A having to build a standalone global hardware sales force.
3. UK National Testbed Adoption: Deploy reference evaluation modules at UK NQCC (Harwell) and Northern Ireland / UK university quantum labs during Months 18 to 24 as sovereign reference customers.

IP Protection: Background theory remains open CC-BY (ORCID 0009-0004-2792-4649); UK Foreground RTL is protected via UK IPO/EPO patent filings (GBP 7,500 SME IP budget), encrypted bitstreams, and a formal Bilateral Consortium Collaboration Agreement defining clean UK/NL foreground IP ownership and cross-licensing prior to project kick-off.

## `q12_wider_impacts`

Aureon-NL QGITA-Readout delivers measurable economic, technological, regional, and sustainability benefits across both the United Kingdom and the Netherlands:

1. UK-Netherlands Sovereign Quantum Supply Chain: By pairing Northern Ireland real-time digital-hardware IP with Netherlands open-architecture quantum control and cryogenic engineering, the project strengthens European technological sovereignty in enabling quantum electronics and reduces dependence on vertically integrated non-European proprietary control stacks.
2. Northern Ireland Deep-Tech Growth: Anchors high-value quantum electronics R&D and skilled FPGA/DSP engineering employment in Belfast (BT12 4HX), expanding Northern Ireland's contribution to the UK National Quantum Strategy alongside Queen's University Belfast quantum optics and ECIT electronics graduates.
3. Energy and Cryogenic Efficiency Impact: Higher single-shot readout fidelity directly reduces the number of measurement repetitions (shots) and physical ancilla qubits required to achieve a target logical error rate. Cutting readout assignment error by over 50 per cent lowers total dilution-refrigerator runtime (typically 10 to 15 kW continuous electrical load per cryostat) and room-temperature rack power consumption per quantum computation, reducing carbon footprint across European quantum data centres.
4. Open Scientific Standards: Anonymised readout-trajectory benchmark datasets and deterministic latency verification methodologies will be published jointly with UK NQCC and Quantum Delta NL communities after patent priority filing, raising verification rigour across the wider quantum metrology sector.

## `q13_project_management`

The 24-month bilateral programme (1 June 2027 to 31 May 2029) is structured into five tightly synchronised UK-Netherlands Work Packages detailed in the mandatory 2-page Gantt Chart and Project Plan appendix:

WP1 (Months 1 to 4) — Bilateral Interface Specification and Consortium Agreement: Lock cryogenic IQ ADC interface specs, AXI-Stream/backplane timing budgets, and bilateral IP Collaboration Agreement. Milestone M4: Signed Interface Control Document (ICD).
WP2 (Months 4 to 10) — UK RTL Closure, Fixed-Point Verification, and UK IPO Patent Filing: Synthesise and close 500 MHz timing on target FPGA silicon, verify sub-240 ns closed-loop simulation against synthetic and recorded Dutch cryogenic IQ traces, and file UK priority patent. Milestone M10: Zero-error post-P&R RTL sign-off.
WP3 (Months 9 to 15) — Room-Temperature Hardware Loopback and Control-Cluster Integration: UK subcontractor delivers high-speed ADC/FPGA integration card; bilateral engineering sprint integrates QGITA-Readout onto the Dutch partner's modular control cluster. Milestone M15: Verified 2 ns pulse-safety halt and sub-240 ns electrical loopback.
WP4 (Months 15 to 21) — Live Millikelvin Cryogenic QPU Benchmarking (Netherlands): Run head-to-head single-shot fidelity, active conditional reset, and two-qubit Bell/CHSH visibility trials inside the Dutch dilution-refrigerator testbed. Milestone M21: Verified assignment-error reduction of at least 30 per cent over boxcar baseline on real qubits.
WP5 (Months 20 to 24) — Commercial SDK Packaging, NQCC Demonstration, and Bilateral Exploitation Handover: Deliver customer-ready encrypted FPGA IP core, calibration API, joint benchmark white paper, and UK/NL licensing schedule. Milestone M24: Commercial TRL 6 release.

Governance: Bi-weekly UK-NL engineering stand-ups, quarterly Joint Steering Committee milestone reviews, shared Git/CI deterministic verification receipts, and transparent UK/RVO cost tracking.

## `q14_risks`

Our bilateral technical, commercial, and consortium risks are proactively managed through quantitative stage gates detailed in the attached mandatory 2-page Risk Register appendix:

1. Cryogenic Qubit Drift and Amplifier Noise Mismatch (High Impact, Medium Likelihood): Real HEMT/TWPA readout trajectories differ from clean Gaussian simulations due to resonator ring-up transients and slow IQ-plane phase drift. Mitigation: Capture real anonymised Dutch IQ traces in WP1 (Month 3) to calibrate fixed-point Fibonacci slope thresholds before RTL freeze; incorporate runtime auto-calibration registers updated every 60 seconds.
2. 500 MHz FPGA Timing Closure and Sub-240 ns Latency Budget (High Impact, Medium Likelihood): Adding trajectory-curvature logic could breach closed-loop timing margins on multi-channel readout boards. Mitigation: Keep discriminator strictly multiplier-free using integer shift/add taps over 32-slice registers; pre-verify timing with UK FPGA subcontractor in WP2 before hardware spin.
3. Dilution-Refrigerator Cooldown Scheduling Delays (Medium Impact, Medium Likelihood): Cryostat maintenance or QPU chip yield issues in the Netherlands could delay WP4 testing. Mitigation: Build a realistic room-temperature RF arbitrary-waveform cryogenic emulator in WP3 (Month 12) so full hardware verification completes independently while scheduling dual cooldown windows in Months 15 and 18.
4. Bilateral Funding Synchronisation and SME Match Liquidity (Medium Impact, Low-Medium Likelihood): Parallel Innovate UK and RVO contracting timelines or R&A's GBP 114,000 match (30 per cent over 24m = GBP 14,250/qtr) require disciplined cash management. Mitigation: Align start date to June 2027 with 90-day buffer, fund R&A's modest GBP 14,250/quarter match comfortably from retained operating profits (FY2026 operating profit GBP 76,000), and lock bilateral Consortium Agreement before kick-off.

## `q15_added_value`

Public UKRI and RVO co-investment is essential and delivers clear additionality that neither R&A Consulting and Brokerage Services Ltd nor its Dutch quantum hardware partner could achieve alone or through private equity alone.

Why Bilateral Public Co-Funding Is Required: As a specialist Belfast micro SME, R&A possesses deep algorithmic and real-time FPGA hardware IP (already verified in simulation), but lacks direct access to multi-million-pound millikelvin dilution refrigerators, superconducting/spin QPU fabrication lines, and commercial room-temperature quantum control clusters. Conversely, Netherlands quantum control and QPU SMEs focus engineering bandwidth on core RF synthesis, cryo-packaging, and scaling qubit counts rather than building bespoke multi-scale temporal curvature discriminators and deterministic fail-closed pulse-safety state machines. Without coordinated UKRI/RVO grant intervention, cross-border integration risk and 24-month cryogenic validation horizons would force both SMEs to defer this high-risk industrial research in favour of incremental short-term product updates.

Value Created for the UK: A GBP 266,000 UKRI investment unlocks approximately EUR 350,000 of matched Dutch R&D and millikelvin testbed access that would cost over GBP 1.5 million to replicate independently in the UK, creates high-skill Northern Ireland quantum-electronics employment, retains 100 per cent UK ownership of patented readout-discrimination Foreground IP, and embeds UK software/RTL IP directly inside internationally exported European quantum control hardware.

## `q16_costs_and_value_for_money`

Total UK eligible project costs are GBP 380,000 across 24 months, requesting GBP 266,000 in Innovate UK grant funding (70 per cent micro-SME Industrial Research rate) with GBP 114,000 private SME match funded comfortably from R&A's retained operating profits (GBP 76,000 operating profit in FY2026, averaging only GBP 14,250 match per quarter).

UK Cost Breakdown (100 per cent aligned to WP1 to WP5):
- Labour (GBP 210,000): Programme Director / Principal Architect (0.5 FTE x 24m = GBP 80,000) + Senior UK FPGA/DSP Engineer (1.0 FTE x 22m = GBP 130,000), benchmarked to Belfast/UK electronics market rates.
- Overheads (GBP 42,000): Standard Innovate UK 20 per cent flat rate on labour.
- Materials (GBP 24,000): High-speed RFSoC/FPGA development kits, ADC loopback mezzanine cards, low-noise coaxial RF fixtures, and calibration attenuators.
- Capital usage (GBP 14,000): Usage depreciation of local FPGA synthesis server and RF signal analyser.
- UK Subcontracting (GBP 68,000 = 17.89 per cent of UK costs, strictly under the 20 per cent competition cap): Fixed-milestone UK RF/FPGA integration house for high-speed JESD204B/ADC interface bring-up and timing sign-off (zero overseas subcontracting).
- Travel and subsistence (GBP 12,000): Bilateral UK-Netherlands technical integration visits (Delft/Eindhoven), WP4 cryogenic test runs, and UK NQCC (Harwell) demonstrations.
- Other costs (GBP 10,000): UK IPO/EPO priority patent filing (GBP 7,500 within SME IP cap) + commercial FPGA synthesis licence (GBP 2,500).

Value for Money: Every GBP 1 of UKRI grant leverages Dutch cryogenic R&D infrastructure worth over GBP 1.5M, delivers verified sub-1 per cent readout IP with global OEM licensing leverage, and adheres strictly to the 20 per cent UK subcontracting cap and sub-70 per cent national cost-share rule.
