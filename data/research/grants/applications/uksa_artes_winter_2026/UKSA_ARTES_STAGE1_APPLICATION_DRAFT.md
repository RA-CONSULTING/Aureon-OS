# UK Space Agency / ESA ARTES Winter General Call 2026 — Complete Stage 1 Submission Pack

- **Stage 1 Cutoff:** **`Monday 18 January 2027, 12:00pm GMT`** (UKSA Delegate Sift -> Outcome `1 Feb 2027` -> Stage 2 `15 Mar 2027` -> Stage 3 `25 Jun 2027`)
- **Budget (Solo UK SME @ 75%):** **`£280,000`** total costs → **`£210,000` UKSA/ESA grant (75%)** + **`£70,000` R&A SME match (25%, £11,667/qtr — self-fundable from FY2026 operating profit!)**
- **UKSA Telecoms Contact:** `telecoms@ukspaceagency.gov.uk`
- **RTL Verification SHA-256:** `24e9cc6df70c44a8bfed35a627f03b2ab848dcf7ebc134ab2c79b8e4bb2f92a9`

| Section | Words | Anti-Slop Violations | Status |
|---|---:|---:|---|
| `project_title` | 17 | 0 | **PASS** |
| `executive_summary` | 209 | 0 | **PASS** |
| `criterion_1_strategic_fit_35pct` | 241 | 0 | **PASS** |
| `criterion_2_catalyse_investment_35pct` | 269 | 0 | **PASS** |
| `criterion_3_value_for_money_30pct` | 291 | 0 | **PASS** |
| `stage2_esa_outline_roadmap` | 113 | 0 | **PASS** |

## `project_title`

Aureon-Space Resilient-Chirp: Sovereign UK Anti-Jam Discrete Fresnel OCDM and Radiation-Tolerant TMR Baseband Modem for LEO Satellite Communications

## `executive_summary`

Aureon-Space Resilient-Chirp is an 18-month solo UK SME industrial R&D project led by R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland) under the UK Space Agency / ESA ARTES Winter General Call 2026 (GBP 280,000 total eligible costs; GBP 210,000 UKSA/ESA grant at the 75 per cent SME rate; GBP 70,000 private SME match funded directly from profitable operating reserves). The project delivers a sovereign UK, CCSDS-aligned, COTS-FPGA anti-jam baseband transceiver and Triple-Modular-Redundant (TMR) hardware command root-of-trust engineered to harden UK commercial and defence-adjacent Low Earth Orbit (LEO) satellite communications against deliberate narrowband RF jamming, severe orbital Doppler shift, and radiation-induced Single-Event Upsets (SEUs).

Pre-verified SystemVerilog-2012 RTL co-simulation (SHA-256 verification receipt 24e9cc6df70c44a8) demonstrates +15.636 dB matched-filter SNR gain from 0 dB AWGN, 0.00 per cent QPSK symbol error rate (0 errors across 1,800 symbols) under 3-tap channel fading, residual LEO Doppler, and a strong narrowband RF tone jammer (versus 1.33 per cent symbol error rate on unspread OFDM), and 4 of 4 TMR fault-injection checks passed (zero-outage single-rail SEU scrubbing and 1-cycle fail-closed tamper halts). Over 18 months, we advance this sovereign baseband IP from TRL 3 to TRL 6 through physical Microchip PolarFire / COTS FPGA engineering models and accredited UK orbital channel-emulator and radiation-resilience qualification.

## `criterion_1_strategic_fit_35pct`

Alignment with UK National Space Strategy and ARTES Winter 2026 Priorities (35 per cent Weighting):

1. National Security, Defence, and Resilience (Core Call Emphasis): Contested orbital RF spectra pose an immediate vulnerability for UK sovereign LEO constellations, maritime/critical-infrastructure SatCom backhaul, and dual-use defence communications. Conventional OFDM and single-carrier telemetry modems lose individual frequency bins to low-cost narrowband RF jammers and suffer silent register bit-flips under orbital radiation, whereas legacy radiation-hardened military ASICs cost GBP 40,000 to GBP 120,000 per spacecraft and carry foreign ITAR export bottlenecks. Aureon-Space Resilient-Chirp directly strengthens UK national resilience by delivering a 100 per cent UK-owned, ITAR-free, COTS-FPGA baseband modem that spreads every SatCom symbol coherently across a 36-channel prime-slot unitary Discrete Fresnel chirp basis (N = 1024, 64-sample cyclic prefix, Castagnoli CRC-32C) while scrubbing radiation SEUs in hardware via TMR majority voting and halting spoofed telecommands in exactly 1 clock cycle.

2. Priority Satellite Communications Subsector & Regional UK Levelling-Up: Directly reinforces Satellite Communications as a UK priority capability while expanding high-value space electronics IP and skilled RF/FPGA employment in Northern Ireland (Belfast, BT12 4HX), linking into Harwell, Glasgow, and UK-wide small-satellite supply chains.

3. Why UK Space Agency Delegate Support Is Essential: Moving from verified RTL simulation (TRL 3) to an ESA-standard, S-band/Ka-band hardware-in-the-loop (HIL) qualified CubeSat/LEO baseband engineering model (TRL 6) requires specialist orbital Doppler/jammer RF chamber testing and ESA technical oversight that a micro SME cannot unlock without UKSA ARTES national delegate backing.

## `criterion_2_catalyse_investment_35pct`

Commercial Pull, Private Capital Leverage, and Export Growth (35 per cent Weighting):

1. Clear Immediate Private Co-Funding Commitment: R&A Consulting and Brokerage Services Ltd is a profitable, Companies House Active Northern Ireland SME (FY2026 turnover GBP 100,497; operating profit GBP 76,000; Innovate NI Silver Level Innovator). Our 25 per cent SME matched contribution (GBP 70,000 across 18 months, averaging GBP 11,667 per quarter) is credibly funded from retained company earnings and director co-investment without speculative pre-conditions—de-risking project start immediately upon ESA contracting.

2. Follow-On Private Investment & Customer Multiplier: Delivering a verified TRL 6 ESA ARTES anti-jam baseband engineering model with independent UK RF chamber test data directly unlocks three commercial scale-up streams across 2029 to 2032: (a) Direct Engineering-Model and Flight-Unit Module Sales to UK/European LEO CubeSat and microsatellite OEMs (Harwell, Glasgow, EU NewSpace) priced at GBP 8,000 to GBP 15,000 per flight baseband unit (under GBP 1,800 COTS BOM, over 75 per cent gross margin); (b) Sovereign FPGA IP Core Licensing (encrypted Verilog/SystemVerilog bitstreams) to Tier-1 European SatCom payload primes at GBP 60,000 to GBP 150,000 NRE plus per-spacecraft royalties; and (c) Follow-on Series Seed / UK Defence pull-through (targeting GBP 1.5M+ private deep-tech investment and In-Orbit Demonstration contracts post-ARTES, delivering at least 7x commercial revenue return per GBP 1 of UKSA investment within 4 years of completion).

3. IP Ownership & UK Value Capture: Open theoretical foundations remain CC-BY Background IP (ORCID 0009-0004-2792-4649, DOI 10.5281/zenodo.25199672); 100 per cent of the SatCom Fresnel OCDM baseband RTL, CCSDS framing adapters, and TMR root-of-trust Foreground IP remain owned and exploited from the United Kingdom via UK IPO/PCT patent protection.

## `criterion_3_value_for_money_30pct`

Lean Budget Realism, Technical Return, and Zero Public Duplication (30 per cent Weighting):

Total eligible project costs are GBP 280,000 over 18 months (requesting GBP 210,000 UKSA/ESA ARTES funding at 75 per cent SME rate; GBP 70,000 SME match):
- Labour (GBP 140,000): Principal Systems Architect (0.5 FTE x 18m = GBP 55,000) + Senior UK RF/SatCom FPGA Engineer (1.0 FTE x 18m = GBP 85,000, Belfast PAYE).
- Overheads (GBP 28,000): Standard 20 per cent flat rate on labour.
- Hardware & Materials (GBP 24,000): 3x space-representative COTS Microchip PolarFire FPGA / S-band SDR engineering model boards, GPSDO high-stability Doppler reference oscillators, and shielded RF test fixtures.
- UK RF / Orbital HIL Subcontractor (GBP 65,000 = 23.2 per cent of total costs, 100 per cent UK-based): Accredited UK RF channel-emulator laboratory executing +/-25 kHz LEO Doppler ramps, multipath fading, narrowband/swept EW jamming immunity trials, and thermal pre-screening.
- Travel & Reviews (GBP 10,500): ESA ESTEC / UKSA Harwell technical reviews (PDR, CDR, TRR) and UK Space Cluster OEM demonstrations.
- IP & Tools (GBP 12,500): UK IPO/PCT priority patent filing (GBP 7,500) + FPGA/SatCom EDA simulation tool licences (GBP 5,000).

High Value per Public Pound: Because core Fresnel OCDM and TMR RTL modules are already engineered and pytest-verified before Stage 1, 100 per cent of UKSA funding converts directly into physical SatCom CCSDS framing, PolarFire FPGA timing closure, live orbital RF jamming qualification, and commercial OEM adoption—avoiding speculative basic-research burn.

Strict Non-Overlap Declaration: Zero overlap with R&A's Innovate UK bids (Strand 1 Compute LLM compression over BLE, Strand 2 industrial vibration sensing, UK-NL Quantum millikelvin readout, National Materials photonic wafers). This ARTES bid exclusively funds sovereign UK LEO SatCom CCSDS/S-band/Ka-band anti-jam modem qualification for ESA and UK national-security resilience.

## `stage2_esa_outline_roadmap`

18-Month ESA ARTES Work Package Roadmap (TRL 3 to TRL 6):
- WP1 (M1-M4 | PDR): CCSDS/DVB-S2X SatCom framing interface control, S-band/Ka-band link budget, and LEO Doppler/EW threat test profile lock.
- WP2 (M4-M10 | CDR): PolarFire FPGA synthesis, PAPR/crest-factor optimisation for space SSPA efficiency, TMR SEU fault-injection closure, and UK IPO patent filing.
- WP3 (M9-M14 | TRR): 3 physical Engineering Models built; UK RF HIL chamber runs proving sub-0.001 SER under live narrowband jamming and +/-25 kHz LEO Doppler ramps plus 100 per cent 1-cycle spoof halts.
- WP4 (M14-M18 | Final Review): Thermal pre-screening, ECSS-aligned space product assurance package, and live pilot demos with at least 2 UK CubeSat/SatCom primes.
