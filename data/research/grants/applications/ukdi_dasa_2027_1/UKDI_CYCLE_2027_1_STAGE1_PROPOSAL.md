# UK Defence Innovation (UKDI / DASA) Open Call Cycle 2027-1 — Stage 1 Proposal Pack

- **Contract Value:** **£145,000 (100% FUNDED — ZERO Private Match!)** | **Duration:** 6 Months (TRL 3 -> TRL 5)
- **IP Rights:** 100% Owned by R&A Consulting (`NI696693`) with standard UK MoD Crown user rights (`DEFCON 705`)
- **Helpdesk / NI Innovation Partner Route:** `accelerator@dstl.gov.uk` + UKDI Submission Service

## `title`

Aureon QGITA-Tactical: Ultra-Low-Power Unattended Multi-Domain Sensor with Anti-Jam Fresnel Telemetry and 1-Cycle Fail-Closed Containment

## `desirability_defence_need`

UK Defence forces operating in contested electromagnetic (EW) and littoral/remote environments require persistent unattended ground, maritime, and perimeter AI sensors capable of running for months on compact batteries without radiating continuous RF signatures or suffering enemy narrowband jamming and spoofing. Current tactical AI sensor pods exhaust batteries in days due to always-on neural inference (150-500 mW), trigger false alerts under artillery/vehicle vibration clutter, and rely on fragile OFDM/Wi-Fi telemetry easily jammed by hostile single-tone EW emitters. Aureon QGITA-Tactical delivers a sovereign UK micro-SME hardware solution combining 31x lower sensing energy with jammer-resilient covert narrowband chirp bursts and single-cycle fail-closed hardware tamper containment.

## `feasibility_verified_rtl`

Pre-contract hardware verification in SystemVerilog-2012 RTL (18/18 automated pytest checks passing in Aureon-OS) demonstrates: (1) Stage-1/Stage-2 QGITA-Sense Wake-On-Event Co-Processor (192-byte SRAM ring buffer, zero DRAM, log2 five-metric Lighthouse consensus): 100.0% structural-impact recall (8/8), 97.82% classifier sleep duty, 0.05% false-wake rate, and 31.42x power cut (185.0 mW -> 5.89 mW; receipt cc53bb83...); (2) Anti-Jam 36-Channel Prime-Slot Fresnel OCDM Telemetry Burst Modem: +15.636 dB matched-filter SNR gain from 0 dB AWGN and 0.00% QPSK SER vs 1.33% OFDM under 3-tap multipath, Doppler, and a narrowband RF tone jammer (receipt 306747da...); (3) Triple-Modular-Redundant (TMR) + 1-Cycle Fail-Closed Hardware Safety FSM trapping ADC saturation, brownout, wake-flood DoS, EMI upsets, and CRC-32C/MAC spoofing.

## `viability_6m_145k_contract`

100% Funded 6-Month Phase 1 Contract (£145,000, zero private match, paid against 3 hard MoD milestones): M2 (£45k) Unified FPGA Bitstream & Tactical Sensor/EW Threat Interface Spec; M4 (£55k) 2 Ruggedised Bench Demonstrator Units (MEMS acoustic/seismic/IMU + COTS low-power FPGA + sub-GHz SDR burst transceiver); M6 (£45k) Live Dstl/MoD Witnessed Bench & Field Demonstration proving >=20x energy reduction, <0.001 SER under live RF tone jamming, and 100% 1-cycle tamper/spoof halts (TRL 3 -> TRL 5).

## `non_overlap_and_uk_sovereignty`

100% UK-sovereign delivery in Belfast, Northern Ireland (NI696693) with UK-only test subcontractors and zero foreign nationals/subcontractors. Strictly distinct from civil Innovate UK Strand 1 (LLM compute) and Strand 2 (civil offshore/industrial condition monitoring): UKDI funds military EW-contested anti-jam RF burst integration, tactical acoustic/seismic threat profiles, and MoD-witnessed jamming trials.
