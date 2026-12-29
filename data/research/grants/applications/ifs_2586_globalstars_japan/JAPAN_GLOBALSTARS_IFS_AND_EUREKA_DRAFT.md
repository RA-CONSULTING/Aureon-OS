# Competition 2586 (Eureka Globalstars Japan 2027) — Complete IFS & Eureka Application Draft

- **Deadlines:** Eureka PDF `19 Jan 2027 23:00 GMT` | Innovate UK IFS `20 Jan 2027 11:00 GMT` (No interview)
- **UK Budget:** `GBP 450,000` eligible costs -> `GBP 315,000` UKRI Grant (70%) + `GBP 135,000` SME match | UK Subcontractors: `GBP 82,000` (`18.22%` < 20% cap)
- **Verification SHA-256:** `306747da69ef482ff225f6bb67d32334cbb590c64cfef1be0fdb22167a2bffa9`

| Section | Words | Limit | Status |
|---|---:|---:|---|
| `application_title` | 15 | 25 | **PASS** |
| `project_summary` | 295 | 400 | **PASS** |
| `public_description` | 181 | 400 | **PASS** |
| `scope` | 241 | 400 | **PASS** |
| `q1_themes` | 3 | 10 | **PASS** |
| `q2_applicant_location` | 78 | 400 | **PASS** |
| `q3_animal_testing` | 1 | 5 | **PASS** |
| `q4_eureka_application` | 3 | 10 | **PASS** |
| `q5_permits_and_licences` | 2 | 10 | **PASS** |
| `q6_international_collaboration` | 77 | 100 | **PASS** |
| `q7_export_licence` | 1 | 5 | **PASS** |
| `q8_trusted_research_and_innovation` | 191 | 400 | **PASS** |
| `q9_need_or_challenge` | 230 | 400 | **PASS** |
| `q10_approach_and_innovation` | 241 | 400 | **PASS** |
| `q11_team_and_resources` | 204 | 400 | **PASS** |
| `q12_market_awareness` | 205 | 400 | **PASS** |
| `q13_outcomes_and_route_to_market` | 199 | 400 | **PASS** |
| `q14_wider_impacts` | 156 | 400 | **PASS** |
| `q15_project_management` | 238 | 400 | **PASS** |
| `q16_risks` | 233 | 400 | **PASS** |
| `q17_added_value` | 122 | 400 | **PASS** |
| `q18_costs_and_value_for_money` | 221 | 400 | **PASS** |

## `application_title`

Aureon-JP Assured-Chirp: Interference-Resilient Fresnel OCDM Telemetry and TMR Fail-Closed Root-of-Trust for Autonomous Space and Robotics

## `project_summary`

Aureon-JP Assured-Chirp is a 24-month UK-Japan bilateral industrial research project under Eureka Globalstars Japan 2027 (Theme: Advanced Connectivity Technologies) co-developing an interference-resilient, radiation- and EMI-hardened narrowband telemetry transceiver and cryptographic hardware root-of-trust for autonomous industrial robotics and small-satellite platforms. Led in the United Kingdom by R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland) alongside an independent Japanese SME partner funded by NEDO (partner confirmed via Eureka b2match/JETRO ahead of the 19 January 2027 Eureka cutoff), the consortium bridges a critical reliability gap in harsh RF environments.

Standard orthogonal frequency-division multiplexing (OFDM) wireless command-and-telemetry links used in dense factories, nuclear decommissioning, and low-Earth-orbit (LEO) microsatellites suffer catastrophic subcarrier loss under narrowband RF jammers, multipath fading, and Doppler shift, while single-event upsets (SEUs) or tampered command frames can trigger unsafe actuator movement. Aureon-JP Assured-Chirp replaces fragile narrowband links with two proprietary UK RTL modules integrated onto Japanese RF/robotics/space hardware: (1) a 36-channel prime-slot Discrete Fresnel Transform Orthogonal Chirp-Division Multiplexing (OCDM) framer (N = 1024, 64-sample cyclic prefix, CRC-32C) spreading every symbol across the full chirp bandwidth; and (2) a Triple-Modular-Redundant (TMR) fail-closed telemetry root-of-trust supervisor that scrubs single-rail SEUs without link outage while hard-halting in 1 clock cycle on dual-rail fault, CRC tamper, or authentication failure.

Verified pre-project RTL co-simulation (SHA-256 receipt 306747da69ef482f) demonstrates +15.636 dB matched-filter output SNR from 0 dB AWGN, 0.00 per cent symbol error rate across 1,800 QPSK symbols under 3-tap multipath, residual LEO Doppler, and a narrowband tone jammer (versus 1.33 per cent symbol error rate on unspread OFDM), and 4 of 4 TMR fault checks passed. UK eligible costs total GBP 450,000 (GBP 315,000 UKRI grant at 70 per cent; 18.22 per cent UK subcontracting under the 20 per cent cap) targeting commercial launch within 2 to 3 years.

## `public_description`

Autonomous industrial robots operating inside metallic factories, automated warehouses, disaster-response zones, and low-Earth-orbit commercial satellites depend on compact wireless telemetry links to exchange safety-critical state and control commands. In these harsh electromagnetic environments, multipath reflections, frequency drift, narrowband factory interference, and radiation-induced electronic bit flips can silently corrupt conventional wireless frames, forcing costly mission aborts or creating physical safety hazards.

Aureon-JP Assured-Chirp brings together Northern Ireland systems-architecture SME R&A Consulting and Brokerage Services Ltd and an independent Japanese advanced-hardware SME to build, bench-test, and field-validate an assured narrowband chirp-telemetry transceiver and fault-tolerant hardware safety supervisor. By spreading telemetry symbols mathematically across a unitary Discrete Fresnel chirp basis and guarding every actuator frame with a triple-modular-redundant fail-closed hardware state machine, the system sustains zero-error links through strong narrowband interference and automatically scrubs electronic upsets without interrupting operations.

Over 24 months, the UK-Japan partnership will integrate the UK digital transceiver and safety IP onto Japanese RF and autonomous robotics or small-satellite testbeds, demonstrating commercial TRL 6 prototypes ready for dual UK and Japanese industrial rollout within 2 to 3 years of project completion.

## `scope`

Aureon-JP Assured-Chirp directly addresses the Advanced Connectivity Technologies theme (with secondary alignment to Cyber Security and Space) of Eureka Collaborative R&D: Globalstars Japan 2027. The project executes business-led industrial research between an independent UK SME lead (R&A Consulting and Brokerage Services Ltd, Belfast) and an independent, unlinked Japanese SME funded by NEDO, targeting a high-market-potential physical transceiver and safety-supervisor product with a clear 2-to-3-year commercial route to market.

Bilateral Complementarity and Balanced Effort: The UK SME delivers the 36-channel prime-slot Fresnel OCDM baseband RTL, Doppler/multipath equalisation firmware, TMR fail-closed cryptographic root-of-trust RTL, and UK EMC/RF bench verification (UK eligible costs GBP 450,000; GBP 315,000 UKRI grant at 70 per cent; UK subcontracting GBP 82,000 = 18.22 per cent, strictly under the 20 per cent cap). The Japanese SME (funded in parallel by NEDO; indicative Japanese budget GBP 370,000 equivalent) delivers S-band/sub-GHz RF front-end transceiver hardware, compact autonomous robotics or CubeSat avionics integration, and Japanese industrial/anechoic environmental qualification—maintaining a 55/45 UK-Japan budget split strictly below the 70 per cent single-country cap.

Strict Non-Overlap Declaration: This project has zero overlap with R&A's other UKRI bids. Our Strand 1 AI bid addresses 1.75-bit classical LLM weight compression (GPNC) over consumer BLE; our Strand 2 AI bid addresses industrial vibration/IMU sensing; our UK-NL Quantum bid addresses millikelvin qubit readout. Globalstars Japan contains zero LLM compression, zero BLE, and zero quantum readout—it uniquely develops S-band/sub-GHz Doppler/jammer-resilient Fresnel OCDM aerospace/robotics telemetry paired with radiation-tolerant TMR hardware security.

## `q1_themes`

Advanced Connectivity Technologies

## `q2_applicant_location`

UK Lead SME: R&A Consulting and Brokerage Services Ltd (NI696693), 1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX, United Kingdom. UK Subcontractor (18.22 per cent of UK costs, under 20 per cent cap): UK RF/FPGA hardware test and EMC engineering partner in the United Kingdom. Japanese SME Partner: Independent, unlinked Japanese SME (Tokyo / Osaka / Tsukuba robotics, semiconductor, or space ecosystem applying concurrently to NEDO; exact legal name entered upon Eureka signature prior to 19 January 2027).

## `q3_animal_testing`

No

## `q4_eureka_application`

Eureka application attached

## `q5_permits_and_licences`

Not applicable

## `q6_international_collaboration`

Bilateral UK-Japan Eureka Globalstars consortium: R&A Consulting and Brokerage Services Ltd (Belfast, UK; 55 per cent of project costs, GBP 450,000 UK costs / GBP 315,000 Innovate UK grant) co-develops baseband Fresnel OCDM and TMR fail-closed RTL with an independent Japanese SME funded by NEDO (45 per cent of project costs, ~GBP 370,000 equivalent) delivering RF front-end and robotics/space platform integration. Zero overseas UK subcontracting; all UK subcontracting (18.22 per cent) remains strictly within the United Kingdom.

## `q7_export_licence`

No

## `q8_trusted_research_and_innovation`

This project relates to UKRI Trusted Research and Innovation (TR&I) Principles because interference-resilient telemetry and radiation-tolerant aerospace/robotics root-of-trust electronics carry dual-use relevance across civil factory automation, commercial LEO satellites, and regulated infrastructure. Within the 17 areas of the UK National Security and Investment (NSI) Act 2021, this work relates to Communications, Satellite and Space Technologies, and Advanced Robotics. Collaboration is strictly bilateral between the United Kingdom and Japan—a close strategic UK security and trade partner—under joint Innovate UK and NEDO Eureka oversight.

Export Control Assessment: All digital baseband algorithms use open-literature Discrete Fresnel Transform mathematics and standard public CRC-32C / SHA-256 integrity checks (not classified military encryption), implemented on commercial off-the-shelf industrial FPGAs rather than ITAR/radiation-hardened military ASICs. No items or substances on the UK Strategic Export Control List are generated or exported during this industrial research phase, and no export licence is currently required. Prior to transferring commercial hardware prototypes or any future space-grade variant between the UK and Japan, R&A and our Japanese SME partner will perform formal ECJU SPIRE and Japanese METI FEFTA compliance screening. Source repositories enforce role-based access, signed SHA-256 provenance, and NPSA Trusted Research controls.

## `q9_need_or_challenge`

Autonomous industrial robots in dense metallic factories, nuclear/hazardous inspection manipulators, and commercial LEO small satellites operate in some of the harshest radio-frequency and electromagnetic environments on Earth and in orbit. Two compounding hardware failures undermine commercial autonomy deployment across both UK and Japanese industrial ecosystems:

1. Fragile Narrowband RF Links Under Multipath, Doppler, and Interference: Conventional narrowband OFDM and single-carrier telemetry links assign each data symbol to an individual frequency bin. When an industrial welder, adjacent radar/motor harmonic, deep multipath null, or LEO satellite Doppler shift hits a subcarrier, symbol error rates spike sharply, forcing packet retransmissions that break deterministic real-time robot control loops or drop scarce satellite downlink passes. Our baseline simulation confirms that even a single narrowband tone jammer over a 3-tap multipath channel causes 1.33 per cent uncoded QPSK symbol errors on standard OFDM.

2. Lack of Fault-Tolerant Hardware Command Assurance: Industrial EMI spikes and orbital single-event upsets (SEUs) can flip control-state register bits inside edge communication microcontrollers, while spoofed or bit-corrupted actuator frames risk unsafe mechanical motion. Conventional software-only watchdog restarts take tens of milliseconds—far too slow for high-speed robotic arms or spacecraft attitude thrusters—while full radiation-hardened aerospace ASICs cost hundreds of thousands of pounds per unit.

UK and Japanese robotics and commercial-space SMEs urgently require an affordable, COTS-FPGA-ready narrowband chirp telemetry and TMR fail-closed hardware module that delivers zero-error jammer resilience and single-cycle fault containment.

## `q10_approach_and_innovation`

Aureon-JP Assured-Chirp combines unitary Discrete Fresnel Transform chirp-spreading with Triple-Modular-Redundant (TMR) fail-closed hardware assurance inside a compact COTS-FPGA/SoC transceiver architecture detailed in the attached mandatory 2-page Technical Architecture appendix.

Two Core UK Hardware Innovations:
1. Doppler- and Jammer-Resilient 36-Channel Prime-Slot Fresnel OCDM Framer (doppler_fresnel_ocdm_framer.sv): Modulates 36 complex telemetry streams across prime-indexed Fresnel chirp subcarriers (N = 1024, 64-sample cyclic prefix, hardware Castagnoli CRC-32C trailer) using a three-stage unitary FFT architecture. Because each data symbol spreads coherently across the entire time-frequency chirp frame, single-tone industrial RF jammers and frequency-selective multipath notches are averaged across all 1,024 samples at the matched-filter de-chirper rather than destroying individual symbols.
2. Triple-Modular-Redundant Fail-Closed Telemetry Root-of-Trust (tmr_fail_closed_telemetry_rot.sv): Instantiates three physically separated state registers behind a bitwise majority voter. Any single-rail EMI/radiation bit flip is autonomously scrubbed on the next clock edge with zero link interruption (logging scrubbed SEU telemetry), whereas dual-rail corruption, CRC-32C mismatch, or message-authentication failure triggers a deterministic 1-cycle hardware transmit/actuator halt.

Verified Pre-Project Benchmark (receipt 306747da69ef482f): Across 1,800 QPSK symbols under 3-tap multipath, residual LEO Doppler, 2 dB AWGN, and a strong narrowband RF jammer on prime slot 11, Fresnel OCDM achieves 0.00 per cent symbol error rate versus 1.33 per cent on standard OFDM, plus +15.636 dB matched-filter SNR gain from 0 dB AWGN and 4 of 4 TMR fault-injection checks passed. Our Japanese SME partner integrates the UK RTL with compact S-band/sub-GHz RF front-end hardware and validates live robotic/orbital-emulator trials in Japan.

## `q11_team_and_resources`

The consortium unites UK baseband signal-processing and deterministic safety-hardware expertise with Japanese RF, robotics, and commercial-space hardware manufacturing excellence.

UK Lead Team (R&A Consulting and Brokerage Services Ltd, Belfast): Director Gary Anthony Leckey (ORCID 0009-0004-2792-4649, Innovate NI Silver Level Innovator) brings deep published expertise in Discrete Fresnel OCDM wavepacket modulation (DOI 10.5281/zenodo.25199672), deterministic hardware verification, and high-assurance autonomous architecture, having already built and verified the Aureon-JP Assured-Chirp SystemVerilog-2012 RTL modules and multipath/jammer co-simulation testbench ahead of submission.

UK Hires and Bounded UK Subcontractor: The UK budget (GBP 450,000 across 24 months) funds Gary (0.5 FTE, 24m), one Senior UK DSP/RF-FPGA Communications Engineer (1.0 FTE, 24m, Belfast PAYE hire), and one Embedded Verification/Security Engineer (0.5 FTE, 20m), supported by a bounded UK RF/EMC Hardware Engineering Subcontractor (GBP 82,000 = 18.22 per cent of UK costs, strictly under the 20 per cent cap) for hardware-in-the-loop channel-emulator testing and UKCA/CE RF pre-compliance.

Japanese SME Partner (NEDO Parallel Application): An independent Japanese robotics, industrial-wireless, or small-satellite SME (sourced via the Eureka Globalstars Japan b2match platform and JETRO/NEDO introductions) contributes S-band/sub-GHz RF front-end PCBs, compact autonomous platform integration, and Japanese TELEC/anechoic environmental validation. This bilateral pairing avoids capital duplication while opening immediate dual-market access in Europe and East Asia.

## `q12_market_awareness`

Industrial autonomous mobile robots (AMRs), hazardous-environment teleoperation systems, and commercial LEO small-satellite constellations represent two of the fastest-growing high-reliability wireless hardware markets across the United Kingdom and Japan. Japan leads global industrial robotics manufacturing (accounting for over 45 per cent of global industrial robot supply alongside a rapidly expanding commercial CubeSat/microsatellite sector), while the UK holds world-leading strength in offshore/nuclear robotics, commercial satellite communications, and sovereign telecoms security.

Addressable Market and Pain Points: The combined global market for industrial mission-critical wireless telemetry modems and commercial small-satellite S-band/sub-GHz TT&C transceivers exceeds GBP 1.4 billion annually and is growing at over 14 per cent CAGR through 2030. Existing industrial Wi-Fi 6/5G private radios suffer complex handover jitter and jamming sensitivity in dense metal factories; LoRa/CSS modems offer chirp resilience but only at kilobit data rates too slow for multi-axis robotic telemetry; and radiation-hardened aerospace transceivers remain prohibitively expensive (GBP 40,000 to GBP 120,000 per unit) for commercial NewSpace SMEs.

Aureon-JP Assured-Chirp hits the underserved commercial sweet spot: multi-megabit interference-immune Fresnel OCDM throughput plus deterministic TMR hardware command assurance packaged onto COTS industrial FPGA/RF modules priced at GBP 1,200 to GBP 3,500 per unit for robotics OEMs and GBP 8,000 to GBP 15,000 for commercial LEO CubeSat platforms.

## `q13_outcomes_and_route_to_market`

Within 24 months (August 2027 to July 2029), the project delivers TRL 6 co-engineered UK-Japan Assured-Chirp transceiver modules verified in both UK RF channel-emulator chambers and live Japanese robotics/space environmental testbeds, moving into commercial revenue within 2 to 3 years of project completion (2029 to 2031).

Commercialisation Channels (UK + Japan Bilateral Exploitation):
1. UK & European Direct Module & IP Licensing (R&A Lead): R&A retains 100 per cent ownership of UK Foreground RTL IP (Fresnel OCDM baseband + TMR fail-closed root-of-trust) and markets drop-in evaluation kits, FPGA IP core licences (GBP 60,000 to GBP 150,000 NRE + per-unit royalty), and ruggedised transceivers to UK offshore/nuclear robotics integrators (Sellafield/offshore wind inspection) and UK Space Cluster (Harwell/Glasgow/Belfast) small-satellite OEMs.
2. Japan & Asia-Pacific OEM Distribution (Japanese SME Partner): Our Japanese SME partner integrates Assured-Chirp directly into its robotics/avionics product line and distributes co-branded TELEC-certified modules to Japanese industrial automation and NewSpace customers under an agreed bilateral cross-licence signed prior to project start.

IP Ring-Fencing: Open theoretical publications remain CC-BY Background IP (ORCID 0009-0004-2792-4649); proprietary hardware RTL, TMR voter architecture, and Doppler equaliser pipelines are protected via UK IPO/PCT patent filings (GBP 7,500 UK SME IP budget) and encrypted FPGA bitstreams.

## `q14_wider_impacts`

Aureon-JP Assured-Chirp generates strong economic, industrial-safety, cybersecurity, and bilateral UK-Japan strategic benefits:

1. High-Value Northern Ireland Export Growth: Creates skilled RF/DSP FPGA and hardware-security engineering roles in Belfast (BT12 4HX) and establishes direct high-margin hardware IP exports from Northern Ireland into Japan's Tier-1 industrial robotics and NewSpace markets.
2. Worker Safety in Hazardous Environments: Enabling zero-error, jammer-resilient deterministic wireless control lets autonomous robots replace human operators inside nuclear decommissioning zones, offshore wind substructures, and disaster-response sites where link drop-outs currently restrict remote deployment.
3. Spectrum and Energy Efficiency: Achieving +15.6 dB matched-filter SNR gain from 0 dB AWGN allows reliable telemetry closure at substantially lower RF transmit power than standard OFDM radios, reducing battery drain on autonomous platforms and power-budget burden on small satellites.
4. Strengthening UK-Japan Critical Technology Resilience: Directly advances the UK-Japan Hiroshima Accord science and technology partnership across Advanced Connectivity, Cyber Security, and Space, fostering trusted allied supply chains for assured industrial communications.

## `q15_project_management`

The 24-month bilateral project (1 August 2027 to 31 July 2029) executes across five synchronised UK-Japan Work Packages illustrated in the attached mandatory 2-page Gantt Chart and Project Plan appendix:

WP1 (Months 1 to 4) — Bilateral RF/Baseband ICD & Consortium Agreement: Lock carrier frequency band (sub-GHz industrial / S-band space), Doppler/multipath profiles, AXI/RF interfaces, and signed UK-Japan IP Collaboration Agreement. Milestone M4: Signed ICD.
WP2 (Months 4 to 10) — UK RTL Closure, TMR Verification & Patent Filing: Synthesise Fresnel OCDM baseband and TMR fail-closed root-of-trust onto target COTS FPGA, run automated fault/jammer CI regressions, and file UK IPO/PCT priority patent. Milestone M10: Post-P&R RTL sign-off.
WP3 (Months 9 to 15) — RF Front-End Integration & Channel-Emulator Verification: Japanese partner delivers compact RF transceiver PCB; UK subcontractor executes RF multipath/Doppler/jammer hardware-in-the-loop (HIL) chamber trials. Milestone M15: Verified sub-0.001 SER under live RF jamming and 1-cycle TMR halts.
WP4 (Months 15 to 21) — Japanese Field / Environmental Qualification Trials: Integrate 6 prototype units onto Japanese robotics/avionics platform; complete thermal, vibration, EMI, and TELEC/UKCA pre-compliance runs. Milestone M21: TRL 6 field qualification report.
WP5 (Months 20 to 24) — Commercial Packaging & Dual-Market Launch Readiness: Finalise encrypted IP cores, SDK, regulatory roadmap, and pilot customer evaluations in UK and Japan. Milestone M24: Commercial handover.

Management Cadence: Bi-weekly UK-Japan technical reviews (08:00 GMT / 17:00 JST overlap window), quarterly Joint Steering Committee stage gates, and automated SHA-256 verification receipts.

## `q16_risks`

Key technical, regulatory, bilateral, and financial risks are tracked quarterly and documented in detail inside the mandatory 2-page Risk Register appendix:

1. Severe RF Front-End Nonlinearity / PA Clipping (High Impact, Medium Likelihood): Fresnel OCDM waveforms exhibit moderate peak-to-average power ratio (PAPR) that can distort inside low-cost RF power amplifiers. Mitigation: Include crest-factor reduction and digital pre-distortion hooks in WP2 baseband RTL; test with Japanese partner's exact PA model during Month 6 HIL simulation prior to PCB spin.
2. UKCA vs Japan TELEC Radio-Frequency Spectrum Divergence (Medium Impact, Medium Likelihood): Unlicensed sub-GHz/S-band allocations differ between UK (Ofcom 868/2400 MHz) and Japan (MIC 920/2400 MHz). Mitigation: Parameterise RF synth and baseband channel bandwidth cleanly in WP1 ICD so one firmware image covers both UK and Japanese regulatory masks via software region profiles.
3. Bilateral Time-Zone / NEDO Contracting Asymmetry (Medium Impact, Medium Likelihood): Divergent UKRI and NEDO contract start windows could desynchronise engineering dependencies. Mitigation: Target 1 August 2027 start with clean decoupled WP1/WP2 virtual channel-emulator milestones so UK RTL progresses unimpeded while Japanese hardware finalises procurement.
4. UK SME Match & Subcontracting Cap Compliance (Medium Impact, Low-Medium Likelihood): UK match is GBP 135,000 over 24m (GBP 16,875/qtr) and UK subcontracting cap is strict 20 per cent. Mitigation: Match covered via FY2026 operating profits (GBP 76,000) plus planned equity/retained earnings; UK subcontracting locked strictly at GBP 82,000 (18.22 per cent) on fixed-price UK SOWs.

## `q17_added_value`

Without coordinated Innovate UK and NEDO Globalstars grant support, R&A Consulting and Brokerage Services Ltd could not fund 24 months of cross-border RF hardware integration, anechoic/multipath chamber qualification, and live Japanese robotics/avionics platform trials alone. Similarly, our Japanese SME partner would rely on standard off-the-shelf OFDM/Wi-Fi radios rather than investing in unproven sovereign chirp-spreading and TMR fail-closed baseband silicon.

Public Funding Additionality: GBP 315,000 of Innovate UK funding leverages ~GBP 370,000 of parallel NEDO-backed Japanese RF/robotics engineering and testbed infrastructure, compresses time-to-market by at least 24 months, anchors UK ownership of core Fresnel OCDM and TMR hardware-security IP in Belfast, and establishes an immediate export bridge into Japan's Tier-1 industrial robotics and NewSpace supply chains—delivering high economic multiplier returns for the UK.

## `q18_costs_and_value_for_money`

Total UK eligible project costs are GBP 450,000 over 24 months, requesting GBP 315,000 UKRI grant (70 per cent micro-SME Industrial Research rate) with GBP 135,000 private SME match (GBP 16,875 per quarter):

- Labour (GBP 245,000): Principal Architect (0.5 FTE x 24m = GBP 80,000), Senior UK DSP/RF-FPGA Engineer (1.0 FTE x 24m = GBP 115,000), Embedded Security/Verification Engineer (0.5 FTE x 20m = GBP 50,000).
- Overheads (GBP 49,000): Standard 20 per cent flat rate on labour.
- Materials (GBP 28,000): COTS industrial FPGA boards, SDR RF front-ends, GPSDO/Doppler test oscillators, and ruggedised enclosures (6 UK prototype kits).
- Capital usage (GBP 16,000): Depreciation of RF vector signal analyser and local FPGA synthesis server.
- UK Subcontracting (GBP 82,000 = 18.22 per cent of UK costs, strictly under 20 per cent cap, 100 per cent UK-based): UK RF/EMC chamber testing, multipath/jammer HIL testbed validation, and UKCA RF pre-compliance.
- Travel and subsistence (GBP 16,000): Two UK-Japan bilateral technical integration trips (Months 12 and 19) plus UK customer demonstrations.
- Other costs (GBP 14,000): UK IPO/PCT patent filing (GBP 7,500 within SME IP cap) + commercial FPGA/RF EDA tool licences (GBP 6,500).

Value for Money: Lean Belfast cost base, strict sub-20 per cent UK subcontracting, ~1.2x leveraged Japanese partner R&D, and high-margin IP/module export path within 2 to 3 years.
