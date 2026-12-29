# IFS Competition 2623 (Strand 1) — Complete Verified Application Draft (App #10223183)

- **Competition:** Increasing Energy Efficiency of AI Systems Strand 1 (`2623`)
- **IFS Draft Application Number:** `10223183` (`https://apply-for-innovation-funding.service.gov.uk/application/10223183`)
- **Lead Entity:** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast, Northern Ireland)
- **Application Title:** Aureon Edge-GPNC: Ultra-Low-Power FPGA Inference Module with Fresnel Chirp Interconnect and Fail-Closed Telemetry
- **Theme:** Theme 1: Compute (`edge inference` / `energy efficient embedded AI`)
- **Project Dates:** `1 June 2027` to `29 February 2028` (`9 months`)
- **Deadline:** `20 January 2027, 11:00am GMT`
- **Automated Validation:** `all_passed = True` (strict word limits, 0 URLs, 0 excluded terms, 0 anti-slop violations)

## Radio / Checkbox Selections

| Field | Selected Value |
|---|---|
| `research_category` | **Feasibility studies** |
| `previously_submitted` | **No** |
| `Q1` | **Compute** |
| `Q3` | **No** |
| `Q4` | **Not applicable** |
| `Q6` | **No** |
| `Q9` | **Yes** |

## Word-Count & Claim-Discipline Verification Summary

| Section | Words | Limit | URLs | Excluded Terms | Anti-Slop | Status |
|---|---:|---:|---:|---:|---:|---|
| Project summary | 334 | 400 | 0 | 0 | 0 | PASS |
| Public description | 300 | 400 | 0 | 0 | 0 | PASS |
| Scope | 342 | 400 | 0 | 0 | 0 | PASS |
| Q2 | 69 | 100 | 0 | 0 | 0 | PASS |
| Q5 | 182 | 400 | 0 | 0 | 0 | PASS |
| Q7 | 317 | 400 | 0 | 0 | 0 | PASS |
| Q8 | 85 | 400 | 0 | 0 | 0 | PASS |
| Q10 | 2 | 400 | 0 | 0 | 0 | PASS |
| Q11 | 304 | 400 | 0 | 0 | 0 | PASS |
| Q12 | 328 | 400 | 0 | 0 | 0 | PASS |
| Q13 | 381 | 400 | 0 | 0 | 0 | PASS |
| Q14 | 372 | 400 | 0 | 0 | 0 | PASS |
| Q15 | 372 | 400 | 0 | 0 | 0 | PASS |
| Q16 | 322 | 400 | 0 | 0 | 0 | PASS |
| Q17 | 331 | 400 | 0 | 0 | 0 | PASS |
| Q18 | 312 | 400 | 0 | 0 | 0 | PASS |
| Q19 | 303 | 400 | 0 | 0 | 0 | PASS |
| Q20 | 319 | 400 | 0 | 0 | 0 | PASS |
| Q21 | 352 | 400 | 0 | 0 | 0 | PASS |

---
## Project summary (334/400 words)

Aureon Edge-GPNC is a nine-month Phase 1 hardware feasibility study led by UK SME R&A Consulting and Brokerage Services Ltd (NI696693, Belfast) under Theme 1: Compute (edge inference and energy-efficient embedded AI). Modern edge AI inference is throttled by off-chip DRAM memory transfers, high-power Wi-Fi or cellular uplinks, and the lack of verifiable hardware-level execution bounds in safety-critical environments. This project translates our completed algorithmic pre-validation into a single physical Field-Programmable Gate Array (FPGA) Edge Inference Module uniting three tightly coupled hardware layers.

First, our core intellectual property is a custom Register-Transfer Level (RTL) Geometric Prime Number Compression (GPNC) weight-decompression and carry-free Residue Number System (RNS) integer compute engine. Using block Walsh-Hadamard incoherence rotation and a Vogel-Prime spiral codebook at 1.750 physical bits per parameter (28 bits per 16 weights: eight 3-bit Vogel-Prime pairs, 2-bit block gain, and 2-bit alignment header), GPNC reduces a 7-billion-parameter model weight footprint by 9.14x versus BF16 (from 13.03 GiB to 1.33–1.43 GiB, verified with 0.8948 mean cosine similarity and zero integer error across 8-prime and 12-prime RNS matrix multiplies). Keeping compressed weights inside on-chip SRAM/BRAM eliminates energy-intensive off-chip DRAM fetches.

Second, a hardware-accelerated 36-channel prime-slot Discrete Fresnel Orthogonal Chirp Division Multiplexing (OCDM) Chirp Bus over Bluetooth Low Energy (BLE 5.x) compresses inter-node inference state checkpoints to exact 1,024-byte frames (288x smaller than 2.95 MB BF16 broadcasts, verified at +14.91 dB matched-filter SNR gain from 0 dB input noise). Distributed edge nodes synchronise states at milliwatt power rather than multi-watt Wi-Fi or cloud backhaul.

Third, a deterministic fail-closed finite-state machine (FSM) synthesised directly in FPGA logic enforces power, thermal, and operational bounds while emitting cryptographic SHA-256 hardware telemetry receipts for high-assurance deployment.

Prior UKRI AI Research Resource (Isambard-AI) compute work served strictly as completed software pre-validation of our 6.995B reference model; Strand 1 funds net-new RTL design, FPGA synthesis, calibrated bench power measurement, multi-node BLE validation, and CommonAI Scaling Inference Lab (SIL) workload benchmarking to unlock Phase 2 custom System-on-Module and ASIC prototyping and UK commercial deployment by 2030.

---
## Public description (300/400 words)

Edge artificial intelligence is increasingly needed in industrial monitoring, autonomous inspection, smart energy infrastructure, and remote operations where cloud connectivity is costly, unavailable, or power-prohibitive. Yet running modern neural networks at the edge remains constrained by three hardware bottlenecks: moving gigabytes of model weights between external memory and processors consumes far more energy than arithmetic itself; wireless state sharing over Wi-Fi or cellular drains batteries; and embedded systems lack deterministic hardware safeguards that prove an AI device stayed within safe operating limits.

Led by Belfast-based UK SME R&A Consulting and Brokerage Services Ltd, Project Aureon Edge-GPNC is a nine-month Phase 1 feasibility study under the UK AI Hardware Challenge (Theme 1: Compute). The project will design, synthesise, and bench-test an ultra-low-power hardware-accelerated edge inference prototype on a commercial Field-Programmable Gate Array (FPGA). The prototype integrates three original hardware subsystems into one compact module: a 1.75-bit-per-parameter hardware weight-decompression and exact integer compute engine designed to keep neural network weights inside fast on-chip memory; a narrowband chirp-encoded Bluetooth Low Energy interconnect enabling edge devices to exchange compact 1,024-byte inference states at milliwatt power levels; and an on-chip fail-closed hardware safety controller that verifies operating bounds and logs cryptographic integrity receipts.

During Phase 1, the team will translate already-validated mathematical algorithms into synthesised FPGA hardware, verify energy-per-token and memory-footprint reductions using calibrated power instrumentation, test multi-node low-power wireless coordination, and prepare an independent benchmark package aligned with the UK Scaling Inference Lab. No commercially sensitive register-level schematics or proprietary weights are disclosed in this public summary.

Successful Phase 1 feasibility will establish the validated hardware architecture and evidence base for Phase 2 custom System-on-Module and Application-Specific Integrated Circuit (ASIC) development, creating high-value semiconductor design capability in Northern Ireland and positioning UK-owned ultra-low-power edge AI hardware for international export and industrial deployment by 2030.

---
## Scope (342/400 words)

Aureon Edge-GPNC aligns directly with Increasing Energy Efficiency of AI Systems Strand 1 under Theme 1: Compute (focusing specifically on edge inference and energy-efficient embedded AI) and delivers a physical hardware architecture ready for Phase 2 prototyping and commercial deployment by 2030.

Novel AI hardware system: We will design and validate a single physical FPGA-based Ultra-Low-Power Edge Inference Module combining three novel hardware blocks: (1) a custom RTL 1.75-bit Geometric Prime Number Compression (GPNC) weight-decompression and carry-free Residue Number System (RNS) integer compute engine that cuts model weight storage 9.14x versus BF16 so inference runs from on-chip SRAM/BRAM rather than off-chip DRAM; (2) a hardware-accelerated 36-channel Discrete Fresnel OCDM Chirp Bus over BLE 5.x exchanging 1,024-byte compressed state frames at milliwatt power; and (3) a deterministic fail-closed on-chip FSM safety gate outputting hardware SHA-256 telemetry receipts.

Market need and challenge: Edge AI deployment is stalled by the memory wall (DRAM fetches consume orders of magnitude more energy than integer MACs), multi-watt wireless backhaul, and lack of auditable hardware safety guarantees in power-constrained industrial and autonomous settings.

Target customers and end users: UK and global industrial OEMs, remote energy and infrastructure operators, autonomous inspection/robotics builders, and defence-adjacent embedded system integrators requiring sub-5 W to 15 W high-assurance local inference.

Advancing UK AI hardware and downstream deployment: Phase 1 builds UK-owned foreground RTL IP in Northern Ireland, engages UK FPGA engineering expertise, and targets independent benchmarking on CommonAI Scaling Inference Lab (SIL) edge inference workloads. Passing Phase 1 stage gates unlocks Phase 2 custom System-on-Module and ASIC MPW tape-out via the UK Semiconductor Centre and Semiconductor Catapult, enabling IP licensing and module manufacturing by 2030.

UKRI AI funding overlap clearance: This bid has zero overlap with other UKRI AI calls. Prior UKRI AIRR Isambard-AI compute work funded completed software pre-validation only (aureon-7b-v65k pretraining and HNC_5000 algorithmic checks). Separate pending software submissions (IFS 10220146 Frontier AI runtime software governor; IFS 10220159 software counterfactual learning) address host-level software agents only. Strand 1 exclusively funds net-new physical FPGA RTL synthesis, RF/BLE hardware integration, and silicon power benchmarking.

---
## Q2 (69/100 words)

Lead applicant (sole SME applicant): R&A Consulting and Brokerage Services Ltd (Company No. NI696693), 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX, United Kingdom.

UK technical subcontracting (capped below 30% of total eligible project costs): Specialist UK-registered FPGA and embedded RF engineering subcontractor(s) selected via competitive UK procurement under Innovate UK procurement rules (all work carried out within the United Kingdom). No non-funded international partners and no overseas subcontractors.

---
## Q5 (182/400 words)

This proposed Phase 1 feasibility project does not involve any international collaboration, international project co-leads, overseas project partners, visiting overseas researchers, or overseas subcontractors.

All technical design, RTL engineering, FPGA synthesis, benchtop power instrumentation, multi-node BLE hardware testing, and Scaling Inference Lab validation preparation will be conducted entirely within the United Kingdom by lead SME R&A Consulting and Brokerage Services Ltd (Belfast, Northern Ireland, Company No. NI696693) alongside a competitively procured UK-registered FPGA and embedded RF design subcontractor (£42,000, representing 26.67% of total eligible project costs—strictly complying with the 30% subcontracting cap and the prohibition on overseas subcontractors).

Commercial off-the-shelf FPGA evaluation boards, Bluetooth Low Energy 5.x radio development kits, and calibrated laboratory power analysers will be procured through standard UK electronics distributors solely as standard hardware components, not as collaborative or subcontracted R&D partners. No proprietary RTL source code, bitstreams, or foreground IP will be shared outside the United Kingdom during Phase 1. Should downstream Phase 2 ASIC foundry shuttles require international fabrication services post-2028, those activities will follow UK Semiconductor Centre guidance and separate export-control review at that future stage.

---
## Q7 (317/400 words)

Yes. R&A Consulting and Brokerage Services Ltd confirms that this project relates to UKRI Trusted Research and Innovation (TR&I) Principles and we have assessed all four mandatory compliance dimensions below.

1. Relevance to the 17 areas of the UK National Security and Investment (NSI) Act 2021: This Phase 1 hardware project is directly relevant to three of the 17 sensitive economy sectors: (a) Artificial Intelligence (ultra-low-power neural inference acceleration); (b) Computing Hardware (custom FPGA RTL architecture, weight decompression pipelines, and future ASIC roadmap); and (c) Cryptographic Authentication (deterministic on-chip SHA-256 hardware telemetry receipts for execution integrity). Indirect downstream relevance may also arise in Communications (narrowband Fresnel OCDM physical-layer encoding over BLE) and Military and Dual-Use applications.

2. Dual-use applications (military and non-military): The primary target markets are civilian industrial automation, off-grid energy monitoring, and low-power embedded robotics. However, because low-power offline edge inference with cryptographic telemetry and jam-resistant chirp communications is inherently dual-use, the resulting hardware IP could potentially be applicable to defence-adjacent autonomous edge sensing and assured communications.

3. Export control licence requirement and status: No export control licence is required during Phase 1 (Question 6: No) because all R&D, RTL development, FPGA testing, and data handling will occur exclusively within the United Kingdom with UK personnel only, with zero overseas transfers or overseas collaborators.

4. UK Strategic Export Control List items: No controlled military or dual-use items or substances will be exported in Phase 1. Before any future Phase 2 international MPW foundry tape-out or export of hardened RTL/ASIC products, we will screen designs against UK Dual-Use List Category 3 (Electronics), Category 4 (Computers), and Category 5 Part 2 (Information Security — standard SHA-256 hashing is integrity authentication rather than confidentiality encryption, which will be formally confirmed with the Export Control Joint Unit). All repositories enforce strict UK-only access controls and NCSC Secure Innovation hygiene, and we will supply any further TR&I documentation UKRI requests.

---
## Q8 (85/400 words)

new product, technology or service

Aureon Edge-GPNC creates a new physical AI hardware technology and product class: an FPGA-synthesised Ultra-Low-Power Edge Inference Module integrating a novel 1.75-bit Geometric Prime Number Compression (GPNC) RTL weight-decompression and carry-free RNS integer compute core, a 36-channel Discrete Fresnel OCDM over BLE 5.x physical state interconnect, and a deterministic fail-closed hardware FSM safety gate with SHA-256 telemetry receipts. Phase 1 establishes the validated FPGA demonstrator and RTL IP core; Phase 2 matures this into a commercial System-on-Module and ASIC roadmap.

---
## Q10 (2/400 words)

Not applicable

---
## Q11 (304/400 words)

R&A Consulting and Brokerage Services Ltd (NI696693) operates a formal, ring-fenced Intellectual Property (IP) strategy aligned with UK Intellectual Property Office guidance, cleanly separating open Background IP from proprietary commercial Foreground IP.

Background IP (open and prior-art timestamped): Our open-source Aureon OS software framework (MIT licence) and our public algorithmic preprints indexed under author ORCID 0009-0004-2792-4649 (CC-BY Zenodo records including DOI 10.5281/zenodo.25732746 and DOI 10.5281/zenodo.25199672 covering GPNC 1.75-bit compression mathematics and Fresnel OCDM theory) plus our canonical reference model weights (aureon-7b-v65k) constitute clearly documented Background IP. Publishing the underlying mathematical primitives establishes defensive prior art and prevents third-party blocking patents on core concepts.

Foreground IP (proprietary hardware assets owned by R&A Consulting and Brokerage Services Ltd): All hardware assets created under Strand 1 will be developed in private, access-controlled clean-room repositories and ring-fenced as proprietary Foreground IP owned by our UK SME. Specifically, this covers: (1) the custom SystemVerilog/RTL architecture for pipelined Walsh-Hadamard incoherence rotation, Vogel-Prime LUT decompression, and carry-free RNS integer MAC datapaths; (2) the hardware-accelerated 36-channel Fresnel OCDM framing engine and BLE 5.x physical transceiver interface; (3) the synthesised fail-closed FSM hardware safety gate and SHA-256 telemetry receipt generator; and (4) FPGA netlists, verification testbenches, and calibration scripts.

Protection mechanisms and progress: Background software and public DOIs are already cryptographically timestamped. In Months 1-2 of Phase 1, we will commission a UK chartered patent attorney to run a targeted Freedom-to-Operate (FTO) search across hardware weight-decompression, RNS neural accelerators, and chirp-BLE hardware transceivers (IPC classes G06N 3/063, G06F 7/72, H04L 27/26). We will file UK patent applications on novel hardware microarchitecture circuits before any external disclosure or Phase 2 ASIC tape-out, while retaining low-level RTL timing circuits and calibration coefficients as trade secrets backed by NDAs and formal UK subcontractor IP-assignment agreements transferring all Foreground IP to R&A Consulting and Brokerage Services Ltd.

---
## Q12 (328/400 words)

Edge AI deployment across UK industry, infrastructure, and autonomous systems faces a structural energy efficiency barrier driven by three compounding hardware bottlenecks: the off-chip memory wall, wireless data-movement energy costs, and the absence of hardware-enforced operational assurance.

First, inference energy is dominated by data movement rather than arithmetic. Foundational semiconductor energy analysis by Horowitz (ISSCC 2014) demonstrates that fetching a 32-bit word from off-chip DRAM consumes roughly 640 pJ, compared with 0.1-0.9 pJ for an 8-bit integer multiply-accumulate and 5 pJ for local SRAM access—a 100x to 1,000x energy penalty. Running a standard 7-billion-parameter model in BF16 (14 GB) requires streaming gigabytes of weights across external memory buses for every generated token. Consequently, commercial edge GPUs and neural accelerators operate at 15-60 W envelopes, making multi-billion-parameter local inference infeasible on battery-powered, thermally constrained, or off-grid edge nodes.

Second, edge nodes forced to offload inference or synchronise state across Wi-Fi, 5G, or cloud links incur severe radio power and latency penalties. Active Wi-Fi or cellular transmission typically draws 300-2,000 mW continuously—an order of magnitude above milliwatt-class Bluetooth Low Energy (5-25 mW)—while creating single points of failure in RF-contested, subterranean, maritime, or remote industrial environments.

Third, high-assurance sectors (energy grids, manufacturing robotics, transport, defence-adjacent sensing) cannot deploy compressed edge AI if numerical degradation, thermal throttling, or silent hardware faults compromise deterministic behaviour. Current edge accelerators provide no native, tamper-evident hardware safety boundary or cryptographic execution telemetry.

Scale and consequences: The International Energy Agency (Electricity 2025/2026) projects global AI electricity demand more than doubling by 2030, while the UK AI Hardware Plan highlights USD 2.8 trillion in global AI chip expenditure through 2028 as compute shifts rapidly toward edge and inference workloads. If these memory-wall and interconnect energy limits remain unaddressed, UK industry will stay dependent on imported power-hungry GPUs and centralised cloud data centres—constraining national grid capacity, raising operating costs, locking UK SMEs out of emerging edge AI hardware supply chains, and preventing safe autonomous AI deployment in energy-constrained environments.

---
## Q13 (381/400 words)

Aureon Edge-GPNC directly resolves the Question 12 memory wall, wireless power tax, and edge assurance gap by integrating three tightly coupled hardware layers inside a single FPGA-based Ultra-Low-Power Edge Inference Module under Theme 1: Compute.

Layer 1 — Custom RTL GPNC Weight-Decompression and Carry-Free RNS Compute Engine: Rather than streaming 16-bit or 8-bit weights from off-chip DRAM, we implement Geometric Prime Number Compression (GPNC) directly in FPGA Register-Transfer Level (RTL) logic. Weights undergo offline deterministic block Walsh-Hadamard incoherence rotation (O(d log d), self-inverse up to signs) and are quantised onto a 32-point golden-angle Vogel-Prime spiral codebook packed at 28 bits per 16 weights (eight 3-bit Vogel-Prime pairs, 2-bit block gain, and 2-bit alignment header = 1.750 physical bits per parameter). In our completed software pre-validation on our 6.995-billion-parameter canonical reference model (aureon-7b-v65k, trained on UKRI AIRR Isambard-AI), GPNC compressed linear weights 9.14x versus BF16 (13.03 GiB down to 1.33–1.43 GiB, fitting in 2.32 GiB total consumer VRAM with 0.8948 mean cosine similarity; local 5.65M prototype validation loss improved by -0.0776 nats). In hardware, a pipelined LUT/BRAM decoder decompresses 1.75-bit blocks on the fly and feeds carry-free Residue Number System (RNS) integer MAC arrays (8-prime moduli P8={2..19} and 12-prime P12={2..37}, verified at exact zero maximum integer error) paired with 1.25-bit/element hybrid PolarQuant-QJL KV-cache compression (12.8x vs BF16). Eliminating off-chip DRAM traffic and long carry-propagation chains cuts inference energy per token by targeting an order-of-magnitude reduction in memory energy.

Layer 2 — Hardware Fresnel OCDM Chirp Bus over BLE 5.x: To remove multi-watt Wi-Fi backhaul, an FPGA DSP block implements a unitary 3-stage FFT Discrete Fresnel Transform modulating 36 prime-indexed subcarriers (N=1024) into exact 1,024-byte checkpoint frames (288x smaller than 2.95 MB BF16 broadcasts). Pre-validation verified 5.55e-16 noiseless error and +14.91 dB matched-filter SNR gain from 0 dB AWGN, enabling resilient milliwatt-class multi-node state sync over BLE 5.x.

Layer 3 — Deterministic Fail-Closed Hardware Safety Gate: An on-chip finite-state machine continuously monitors voltage, thermal, latency, and frame-CRC thresholds, halting actuation fail-closed in one clock cycle (6.67 ns at 150 MHz) while emitting chained hardware SHA-256 telemetry receipts. We have already authored and verified our baseline 5-module SystemVerilog-2012 RTL and bit-exact fixed-point co-simulation suite (8/8 tests passing, 100% fault-injection coverage); Strand 1 funds full FPGA synthesis, place-and-route, physical BLE bring-up, and calibrated power metrology.

---
## Q14 (372/400 words)

Aureon Edge-GPNC delivers quantified energy efficiency, hardware capability, economic, regional, and environmental benefits directly supporting the UK AI Hardware Plan, Economic Growth Mission, and Clean Energy Superpower Mission.

Measurable AI Hardware KPIs and Targets: Phase 1 will benchmark our synthesised FPGA module against BF16 and INT8 edge baselines using calibrated DC power instrumentation on standard and CommonAI Scaling Inference Lab (SIL) edge inference workloads. Target measurable indicators are: (1) Weight memory footprint reduction of 9.14x versus BF16 (1.75 bits/param) and 4.57x versus INT8, reducing off-chip DRAM traffic by over 85%; (2) Inference energy efficiency improvement of at least 5x reduction in millijoules per token (mJ/token) at equivalent accuracy (under 2% perplexity delta after residual calibration) within a 10 W or lower FPGA feasibility envelope (path to sub-3 W in Phase 2 ASIC); (3) Inter-node link energy reduction of at least 10x versus Wi-Fi (25 mW or lower active BLE 5.x with 1,024-byte Fresnel OCDM frames maintaining at least 12 dB effective SNR gain under 0 dB RF noise); and (4) Deterministic fail-closed gate latency under 500 microseconds with 100% SHA-256 hardware receipt verification.

Beneficiaries and Benefit Pathways: Edge device OEMs, industrial robotics integrators, and remote infrastructure operators gain offline multi-billion-parameter AI without cloud egress fees or grid bottlenecks. UK FPGA design houses, test labs, and downstream electronics manufacturers benefit through domestic supply-chain participation and royalty-bearing UK-owned RTL IP cores, unlocking UK export revenue into the global edge AI hardware market by 2030.

Regional, Economic, Social, and Environmental Impact: Delivered from Belfast, the project strengthens Northern Ireland's semiconductor and deep-tech R&D cluster, creating high-skilled RTL, verification, and embedded AI engineering roles. Environmental benefits stem from cutting edge inference electricity consumption and cloud data-centre backhaul; at 100,000 deployed industrial edge modules saving 15 W continuous load, operational electricity savings exceed 13 GWh/year (~2,700 tonnes CO2e/year at UK grid intensity).

Potential Negative Impacts and Mitigations: Three negative impacts are actively mitigated: (1) Jevons rebound (cheaper inference increasing aggregate hardware volume) — addressed by targeting replacement of high-wattage cloud/GPU workloads; (2) Electronic waste — mitigated by designing long-lifecycle modular SoMs with field-updatable weights; and (3) 2.4 GHz ISM-band congestion or dual-use misuse — mitigated via narrowband low-duty-cycle BLE compliance, UK TR&I/NSI governance, and hardware fail-closed telemetry.

---
## Q15 (372/400 words)

Strand 1 funding (£110,250 UKRI grant at 70% within £157,500 total eligible project costs over nine months, 1 June 2027 to 29 February 2028) enables lead SME R&A Consulting and Brokerage Services Ltd, supported by a UK FPGA design subcontractor (£42,000; 26.67% of costs), to execute six physical stage-gate milestones taking Aureon Edge-GPNC from verified algorithms and baseline RTL (TRL 3) to a bench-characterised FPGA demonstrator ready for Phase 2 (£3M prototyping) down-selection (TRL 5).

M1 (Month 2 — Architecture Freeze, Golden Model & FTO): Complete UK patent-attorney FTO search, lock FPGA target platform (AMD Xilinx Zynq UltraScale+ or Kria MPSoC class) and BLE 5.x transceiver interface, and sign off a bit-exact fixed-point SystemVerilog/Python golden reference model matching verified 1.75-bit GPNC (0.8948 cosine similarity) and zero-error P8/P12 RNS arithmetic.

M2 (Month 4 — GPNC RTL Decoder & RNS Compute Synthesis): Complete SystemVerilog RTL for the pipelined Walsh-Hadamard inverse transform, Vogel-Prime LUT weight decoder, and carry-free RNS MAC array. Success indicator: place-and-route timing closure at 150 MHz or higher with up to 70% LUT/DSP/BRAM utilisation, zero functional mismatch across 10,000 randomised test vectors, and at least 85% measured reduction in external DRAM read bytes.

M3 (Month 5 — Hardware Fresnel OCDM + BLE 5.x Physical Interconnect): Synthesise the 36-channel N=1024 Discrete Fresnel OCDM framing core and integrate with two BLE 5.x RF development modules. Success indicator: reliable 1,024-byte checkpoint transfer between two live edge nodes at 25 mW or lower radio power with at least 12 dB SNR gain under injected noise.

M4 (Month 6 — Deterministic Fail-Closed FSM & SHA-256 Telemetry Gate): Synthesise and integrate the on-chip safety FSM monitoring power/thermal/policy envelopes and hardware SHA-256 receipt output. Success indicator: 100% fault-injection detection (over-temp, voltage droop, corrupted frame) with fail-closed halt latency under 500 microseconds.

M5 (Month 8 — Full Integrated Power Bench & Multi-Node Validation): Run calibrated DC rail power characterisation across representative edge inference benchmarks. Success indicator: at least 5x lower mJ/token versus BF16 DRAM-bound baseline within a 10 W total board envelope and under 2% perplexity delta.

M6 (Month 9 — Independent SIL Benchmark Package & Phase 2 Gate Dossier): Deliver reproducible CommonAI Scaling Inference Lab (SIL) workload benchmark report, Phase 2 SoM/ASIC architecture specification, costed BOM, and down-selection pack.

---
## Q16 (322/400 words)

Successful delivery of M1–M6 across the nine-month feasibility window relies on disciplined semiconductor verification methodology, empirical power metrology, structured subcontractor governance, and early testbed engagement.

1. Bit-Exact Co-Simulation Before Hardware Bring-Up: Every RTL block (gpnc_vogel_decoder, rns_p8_mac_tile, ocdm_fresnel_framer, fail_closed_safety_fsm, and aureon_edge_gpnc_top) is verified against our existing bit-exact fixed-point golden reference and deterministic Python/PyTorch implementations using automated regression suites (8/8 baseline tests already passing: zero RNS error across 10,000 MAC operations, exact 5-PDU BLE 5.x DLE 1,024-byte round-trip, and 100% fault-injection halt coverage). Physical FPGA synthesis starts only after Verilator/Cocotb bit-exact equivalence passes CI gates.

2. Rigorous Calibrated Power & Energy Metrology: To prove energy-efficiency claims objectively to UKRI assessors and CommonAI SIL reviewers, we will instrument FPGA core, BRAM, external DRAM, and BLE transceiver power rails independently using calibrated shunt/current-sense hardware (INA228/Keysight-class bench power analyser) synchronised to hardware token-generation and packet timestamps. Multi-node BLE tests will apply our established randomised sham-controlled bench protocol (baseline vs. active vs. sham arms) to eliminate measurement bias and thermal drift.

3. Structured Governance & Stage-Gate Control: The project is decomposed into four interlocked work packages: WP1 Architecture, FTO & Golden Model (M1–M2); WP2 GPNC RTL & RNS Core (M2–M5); WP3 Fresnel/BLE Interconnect & Safety FSM (M3–M6); WP4 Integrated Power Benchmarking, SIL Workload Validation & Phase 2 Dossier (M6–M9). Fortnightly technical design reviews track LUT/BRAM budgets, timing slack, and power burn against explicit go/no-go gate criteria at M2, M4, and M6. Every milestone produces a version-controlled, SHA-256-hashed verification receipt.

4. Facilities, Dependencies & Ecosystem Integration: Critical dependencies—FPGA development boards (£12,000 budgeted in Materials), Vivado synthesis licences, RF test fixtures, and experienced RTL verification engineers—are secured at kick-off via our budgeted new-hire FPGA Verification Engineer (87 days) and UK-registered FPGA design subcontractor (£42,000; 26.67% of costs), supported by UK Semiconductor Centre introductions. From Month 3, we will engage CommonAI's Scaling Inference Lab (SIL) team and the Semiconductor Catapult to align benchmark workloads and Phase 2 SoM/ASIC integration requirements early.

---
## Q17 (331/400 words)

The Aureon Edge-GPNC delivery team combines proven deep-systems AI architecture and supercomputer-scale model execution from lead SME R&A Consulting and Brokerage Services Ltd with dedicated UK FPGA/RTL and embedded RF hardware engineering capacity.

Lead SME Capabilities and Track Record: R&A Consulting and Brokerage Services Ltd (NI696693, Belfast), awarded Silver Level Innovator recognition under the Innovate NI Innovation Framework by the Northern Ireland Department for the Economy (July 2025), is led by Founder and Principal Systems Architect Gary Anthony Leckey (116 project days budgeted). Mr Leckey brings verified end-to-end delivery of complex AI compute and assurance systems, including: (1) designing, training from random initialisation, and evaluating a canonical 6.995-billion-parameter language model (aureon-7b-v65k, 35.18B pretrain tokens + 62.66M supervised tokens) on the UKRI AI Research Resource Isambard-AI GH200 supercomputer; (2) engineering and verifying the 1.75-bit GPNC compression library (9.14x vs BF16, 0-error P8/P12 RNS matmul), 36-channel Discrete Fresnel OCDM modem (+14.91 dB SNR gain), baseline 5-module SystemVerilog RTL, and deterministic fail-closed governance engine within the Aureon OS codebase; and (3) authoring 81 timestamped open-access technical records linked to ORCID 0009-0004-2792-4649.

Eliminating Physical-Delivery Risk via Specialist UK Hardware Engineering: We recognise candidly that taking our baseline 5-module SystemVerilog RTL through full Vivado place-and-route timing closure, physical BLE 5.x RF bring-up, and calibrated power-rail metrology requires dedicated semiconductor hardware engineers. To close this gap decisively, our £157,500 budget funds both a dedicated UK new-hire FPGA Verification and Embedded Systems Engineer (87 days in Labour) and a competitively procured UK-registered FPGA and embedded RF design subcontractor (£42,000; 26.67% of total costs, strictly under the 30% UK-only cap, with introductions brokered via the UK Semiconductor Centre). This provides senior SystemVerilog/RTL synthesis, UVM/Verilator verification, BLE 5.x RF integration, and lab access to AMD Xilinx UltraScale+/Kria FPGA kits, oscilloscopes, spectrum analysers, and calibrated power rigs.

Commercialisation & IP Governance: Budgeted UK patent-attorney support (£7,500 SME filing cap) and Innovate UK Business Growth advisory complete the team across algorithms, silicon RTL, RF metrology, IP protection, and Phase 2 commercial scale-up.

---
## Q18 (312/400 words)

Aureon Edge-GPNC targets power-constrained, high-assurance edge AI customers whose operational environments preclude cloud-tethered or high-wattage GPU hardware. We focus on three primary customer segments with acute, quantifiable technical needs.

1. Industrial Automation, Energy & Critical Infrastructure OEMs (Initial Beachhead): UK and European manufacturers of remote asset monitors, smart-grid substations, offshore wind/subsea inspection units, and factory predictive-maintenance controllers. Key characteristics: tight thermal and power envelopes (2-15 W fanless enclosures), intermittent or zero cellular/Wi-Fi backhaul, long 5-10 year hardware lifecycles, and strict regulatory audit trails. Their primary pain point is running rich diagnostic or multimodal AI models locally without blowing power budgets or incurring recurring cloud bandwidth costs.

2. Autonomous Robotics & Unmanned Edge System Integrators: Builders of agricultural, logistics, maritime, and hazardous-environment inspection robots operating on constrained battery packs. Key needs: high local inference intelligence per watt to extend mission endurance, low-power peer-to-peer node coordination in RF-noisy industrial sites without multi-watt Wi-Fi meshes, and deterministic fail-closed hardware safety boundaries to satisfy machinery safety standards.

3. Embedded AI Silicon Vendors & Defence-Adjacent Systems Primes (IP Licensing Customers): Semiconductor SoC designers and UK Tier-1 defence/aerospace integrators seeking sovereign, UK-owned ultra-low-bit inference IP cores and auditable edge hardware modules for denied or contested environments. Key requirements: proven RTL area/power metrics (mJ/token, LUT/gate count), clean UK IP provenance free of foreign export encumbrances, and independent third-party benchmark validation.

Customer Insight & Validation Alignment: These customer requirements directly mirror UK AI Hardware Plan priorities—shifting inference from centralised power-hungry data centres to heterogeneous, energy-efficient edge hardware—and align with CommonAI Scaling Inference Lab (SIL) edge and embodied workload testing. During Phase 1, we will run structured technical discovery with 12-15 UK OEMs and Tier-1 integrators brokered via the UK Semiconductor Centre, Semiconductor Catapult, and Invest NI networks, converting validated FPGA bench telemetry (mJ/token, BLE power, SHA-256 safety receipts) into Phase 2 pilot Letters of Intent and customer-driven ASIC/SoM specification lock.

---
## Q19 (303/400 words)

Aureon Edge-GPNC differentiates through a defensible three-layer hardware co-design that solves memory-wall energy, wireless state-exchange power, and hardware safety assurance simultaneously—capabilities incumbents address only in fragmented pieces.

1. Commercial Edge GPUs and NPUs (NVIDIA Jetson Orin Nano/NX, Qualcomm AI Hub, Hailo-8/10): Competitors offer mature CUDA/ONNX software ecosystems and high peak TOPS. However, they are built around 8-bit or 4-bit weights streamed from external LPDDR DRAM, remaining memory-bandwidth bound at 7-25 W for multi-billion-parameter models, requiring separate Wi-Fi/5G modules, and providing no native cryptographic fail-closed execution telemetry. By compressing weights to 1.75 bits/param (9.14x vs BF16) with on-the-fly RTL decoding and carry-free RNS integer MACs, Edge-GPNC eliminates over 85% of off-chip DRAM fetches.

2. Software-Only Ultra-Low-Bit Quantisation (BitNet b1.58, AQLM, AWQ/GPTQ): Academic and open-source quantisation schemes prove sub-2-bit representations work mathematically, but suffer heavy bit-unpacking overhead and stalled SIMD pipelines on general-purpose CPUs/GPUs without dedicated silicon decoders. Edge-GPNC implements the Walsh-Hadamard and Vogel-Prime codebook decompression natively in FPGA RTL alongside exact 0-error RNS integer arithmetic.

3. Neuromorphic & Analog Compute-in-Memory Accelerators (BrainChip Akida, Mythic): These achieve low power on small vision/audio tasks, but suffer from analog noise drift, calibration sensitivity, non-standard spiking training toolchains, and poor fit for modern transformer/LLM inference. Edge-GPNC uses 100% digital, deterministic CMOS-compatible FPGA/ASIC logic directly supporting standard transformer layers (already verified on our 6.995B Qwen2-architecture model).

4. Conventional Edge Wireless (Wi-Fi 6 / 5G vs. Fresnel OCDM over BLE 5.x): Rather than multi-watt wireless backhaul, our 36-channel Discrete Fresnel OCDM physical layer packs state checkpoints into 1,024-byte frames (288x smaller than 2.95 MB BF16 broadcasts) with +14.91 dB verified SNR gain over milliwatt BLE 5.x.

Sustainable Competitive Moat: Combining UK-owned proprietary RTL IP (GPNC decoder + Fresnel/BLE core + SHA-256 fail-closed FSM), defensive open prior art, and SIL benchmark provenance creates high switching barriers and sovereign UK export value.

---
## Q20 (319/400 words)

Aureon Edge-GPNC follows a disciplined, staged hardware commercialisation roadmap from Phase 1 FPGA feasibility (2027-2028) through Phase 2 prototyping (2028-2030) to commercial UK and international deployment by 2030.

Product Development Milestones: Phase 1 (Jun 2027–Feb 2028, TRL 3 to TRL 5) delivers the synthesised FPGA demonstrator, calibrated energy-per-token and BLE link telemetry, initial UK patent filings, and independent CommonAI Scaling Inference Lab (SIL) workload validation. Passing the UKRI Phase 1 down-selection review unlocks Phase 2 (2028–2030, up to £3M over 24 months, TRL 5 to TRL 7): hardening the RTL into two commercial product forms—(a) a production-ready Edge-GPNC FPGA System-on-Module (SoM) for immediate industrial qualification (2028–2029), and (b) a Multi-Project Wafer (MPW) shuttle ASIC tape-out in mature low-power CMOS (22nm FDSOI or 12nm FinFET) targeting sub-3 W embedded deployment (2029–2030), followed by EMC/CE/UKCA and environmental qualification for full commercial launch by 2030.

Supply Chain and Manufacturing Strategy: Phase 1 uses readily available commercial FPGA evaluation kits (AMD Xilinx / Altera) and certified BLE 5.x modules via UK distributors, eliminating custom silicon lead-time risk. For Phase 2 SoM production, we will contract UK electronics manufacturing services (EMS) partners in Northern Ireland and Great Britain for PCB assembly, conformal coating, and automated end-of-line testing. For Phase 2/3 ASIC tape-out and packaging, we will leverage the UK Semiconductor Centre's foundry brokering and the Semiconductor Catapult (Newport/UK) for design-for-test, metrology, packaging, and resilient allied-nation wafer supply.

Sales Channels and Strategic Partnerships: Commercialisation uses a capital-efficient dual revenue model: (1) Early IP Core Licensing (NRE engineering fee plus per-unit silicon royalties) sold directly to UK/allied SoC vendors and edge-AI chipmakers starting 2029, requiring zero manufacturing capex; and (2) Ruggedised Edge-GPNC SoM and PCIe/M.2 card sales via Tier-1 industrial, energy-infrastructure, and autonomous-robotics OEM integrators. Go-to-market pull-through is accelerated by CommonAI SIL benchmark publication, Semiconductor Catapult showcase integration, Innovate UK Business Growth scale-up support, and British Business Bank / private deeptech co-investment following Phase 1 validation.

---
## Q21 (352/400 words)

We actively manage project uncertainties via a 10-item Risk Register (attached as mandatory 2-page A4 PDF appendix) reviewed fortnightly against stage-gate triggers. Our top three prioritised risks and specific mitigations are detailed below.

1. Technical Risk — FPGA Timing Closure, LUT/BRAM Resource Exhaustion & Quantisation Accuracy Drift (High Priority): Implementing pipelined 128-point Walsh-Hadamard inverse transforms, 1.75-bit Vogel-Prime LUT decompression, and carry-free RNS MAC arrays simultaneously in FPGA fabric could miss timing (150 MHz target), exceed on-chip BRAM/DSP capacity, or degrade accuracy on Scaling Inference Lab (SIL) workloads. Mitigation: Enforce bit-exact fixed-point golden-model sign-off before RTL freeze (M1–M2); use time-multiplexed radix-2 butterfly folding and modular AXI-Stream tile scaling to cap LUT/DSP use at or below 70%; apply our pre-built low-rank residual calibration adapter (gpnc_residual_lora) if perplexity delta exceeds 2%; and retain a pre-sized contingency upgrade path to a higher-density UltraScale+ dev board.

2. Technical/Operational Risk — BLE 5.x Throughput, Latency Ceiling & 2.4 GHz RF Contention for Multi-Node Fresnel OCDM Sync (Medium-High Priority): Real-world BLE packet overhead, connection-interval limits, or 2.4 GHz ISM interference could reduce effective inter-node checkpoint sync rates or increase radio duty cycle. Mitigation: Segment our exact 1,024-byte OCDM frame cleanly across five BLE 5.x Data Length Extension PDUs (four 251-byte PDUs plus one 20-byte tail with CRC-16, already verified at 6.3 ms airtime in our hardware framer); exploit our verified +14.91 dB Fresnel matched-filter SNR gain to maintain frame integrity at 0 dB channel SNR; build adaptive PHY switching (2M PHY for throughput vs. LE Coded PHY for noisy links); and validate early (M3–M5) using randomised sham-controlled RF tests.

3. Commercial/Delivery/IP Risk — UK FPGA Subcontractor Onboarding, Freedom-to-Operate (FTO) & Regulatory/TR&I Compliance (High Priority): Delays contracting UK FPGA engineering capacity (£42,000; 26.67% of costs), third-party patent overlap on hardware decompression circuits, or NSI Act/export-control ambiguity could delay delivery or commercialisation. Mitigation: Run parallel UKSC-brokered procurement across three shortlisted ISO-9001 UK FPGA design houses to sign contracts before M1; execute UK patent-attorney FTO search in M1–M2 before RTL freeze; enforce clean-room separation of MIT Background IP from proprietary Foreground RTL; and maintain active TR&I, UKRI overlap, and Companies House governance.
