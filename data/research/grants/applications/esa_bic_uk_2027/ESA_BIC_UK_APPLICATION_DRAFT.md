# ESA BIC UK (STFC) — Complete Application Draft (£51,720 Equity-Free Grant)

- **Deadline:** `12 March 2027, 12:00pm GMT` (Contact `enquiries@esa-bic.org.uk` in early Jan for pre-submission draft review!)
- **Eligibility Confirmed:** `R&A Consulting and Brokerage Services Ltd` (`NI696693`), incorporated **`26 April 2023`** (**3.7 years old** < 5-year cap) — **100% SOLO UK SME ELIGIBLE**!
- **Funding:** **£51,720 (100% equity-free)** + STFC Harwell/Daresbury technical & business incubation support

## `1_executive_summary`

Aureon Space Edge Avionics & Assured Telemetry develops radiation- and interference-resilient onboard digital baseband and optical beam-conditioning hardware for UK and European NewSpace CubeSats and small satellites. Led by R&A Consulting and Brokerage Services Ltd (NI696693, incorporated 26 April 2023 in Belfast, Northern Ireland; Innovate NI Silver Level Innovator), we apply for the £51,720 equity-free ESA BIC UK incubation package (12 March 2027 cohort) to advance our pre-verified SystemVerilog-2012 anti-jam Fresnel OCDM SatCom telemetry modem and Triple-Modular-Redundant (TMR) fail-closed avionics root-of-trust from IRL 3 to IRL 5/6 using STFC RAL Space / Harwell or Daresbury test facilities.

## `2_space_connection`

Direct Upstream Space Supply & Dual-Use Technology Transfer: (a) Upstream SatCom & Avionics: Small-satellite constellations in Low Earth Orbit (LEO) face intense narrowband RF interference, high Doppler shifts (+/-25 kHz at S-band), and radiation-induced Single-Event Upsets (SEUs) on affordable COTS FPGAs. Our 36-channel prime-slot Discrete Fresnel OCDM baseband framer (N = 1024, 64-sample cyclic prefix, CRC-32C) and TMR majority-voted root-of-trust directly solve CubeSat TT&C link resilience and autonomous command assurance. (b) Passive Space-Optics Transfer: Our 8-level (3-bit) Si3N4-on-SiO2 dielectric diffractive metasurface wafers (0.0 mW passive electrical insertion power, 95.19% coupling efficiency, 22.40 dB extinction contrast at 1550 nm) target free-space optical inter-satellite links (OISL) and compact star-tracker / LiDAR payloads.

## `3_team_and_track_record`

Founder & Director Gary Anthony Leckey (ORCID 0009-0004-2792-4649) is a Belfast-based systems architect and author of 81 open-access Zenodo publications spanning Discrete Fresnel OCDM communications (DOI 10.5281/zenodo.25199672), diffractive photonics (DOI 10.5281/zenodo.24781297), spacecraft protection concepts (DOI 10.5281/zenodo.21540051), and UKRI AIRR Isambard-AI validation. R&A Consulting is profitable (FY2026 turnover £100,497; operating profit £76,000), Companies House Active (NI696693), and has already built and pytest-verified both the Fresnel OCDM + TMR RTL suite (receipt 306747da...) and the 1550 nm Si3N4 metasurface simulation suite (receipt 01d1be8a...) ahead of incubation.

## `4_technology_and_ip`

Core RTL modules (doppler_fresnel_ocdm_framer.sv and tmr_fail_closed_telemetry_rot.sv) achieve +15.636 dB matched-filter SNR gain from 0 dB AWGN, 0.00% QPSK symbol error rate (0 / 1,800 symbols) under 3-tap multipath, residual LEO Doppler, and a strong narrowband tone jammer (versus 1.33% SER on standard unspread OFDM), and 4/4 TMR fault-injection checks (zero-outage single-bit SEU scrubbing + 1-cycle tamper halt). Open theoretical papers remain CC-BY Background IP; FPGA RTL bitstreams, TMR voter layouts, and calibration firmware remain 100% proprietary UK SME Foreground IP protected by UK IPO priority patents.

## `5_market_and_customers`

Commercial NewSpace CubeSat/microsatellite bus OEMs across the UK Space Cluster (Harwell, Glasgow, Belfast) and Europe require affordable COTS-FPGA TT&C transceivers (£8,000–£15,000/unit vs £40,000–£120,000 rad-hard military ASICs) and FPGA IP core licences (£50,000–£120,000 NRE + per-spacecraft royalty). Target early adopters include UK Harwell/Glasgow CubeSat integrators and ESA ARTES / In-Orbit Demonstration (IOD) payload partners.

## `6_financial_plan_and_risks`

The £51,720 100% equity-free ESA BIC UK grant funds physical engineering-model hardware bring-up, RF Doppler/jammer bench qualification, IP protection, and Harwell/STFC technical hours without equity dilution or heavy SME match strain. Key risks (RF PA PAPR clipping, radiation-test scheduling, CubeSat form-factor thermal margins) are retired directly via STFC RAL Space technical access and pre-tested COTS PolarFire/Certus-NX low-power FPGA hardware.

## `7_incubation_wbs_51720`

18-Month Incubation WBS (£51,720 Equity-Free Grant Allocation): WP1 (M1-M4, £12,000) PC/104 CubeSat FPGA Carrier & S-Band SDR Engineering Model BOM + PCB spin; WP2 (M5-M10, £18,000) STFC RAL Space / Harwell RF Doppler/Multipath/Jammer & Thermal-Vacuum Pre-Screening Support; WP3 (M10-M14, £11,720) UK IPO Priority Patent Filing, FTO & Space Product Assurance Dossier (ECSS-aligned); WP4 (M14-M18, £10,000) Harwell/Glasgow CubeSat OEM Pilot Demonstrations & Follow-On ESA ARTES / IOD Commercial Proposal.
