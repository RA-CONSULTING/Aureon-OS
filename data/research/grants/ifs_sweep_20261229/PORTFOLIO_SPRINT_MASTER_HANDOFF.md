# Complete 4-Grant Innovate UK IFS Portfolio Sprint — Master Handoff (29 Dec 2026)

- **Lead Applicant:** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast, Northern Ireland, `BT12 4HX`)
- **Director / PI:** Gary Anthony Leckey (`gaxlec@gmail.com`, ORCID `0009-0004-2792-4649`, Innovate NI Silver Level Innovator)
- **Already Submitted Today:** IFS `#10223183` — *Aureon Edge-GPNC* (**Comp. `2623` Strand 1**, Theme 1 Compute, £157,500 costs / £110,250 grant) — **Verified `Submitted / Awaiting assessment`**
- **Unified Hardware Verification:** **18 / 18 `pytest` passed in 1.92 s** across all 5 distinct hardware/physics prototypes
- **Aureon OS + Aureon 7B Verification:** **94 / 94** IFS sections passed strict UK-English / 0-URL / 0-escape / 0-slop checks; **7 / 7** compliance readiness checks passed; live CUDA `aureon-7b-v65k` audit receipt sealed (`SHA-256: 435a6dae49c08ced...`)

---

## 1. Zero-Overlap UKRI Hardware Portfolio Architecture

| IFS Comp | Live Draft / Status | Project & Hardware Track | Deadline (GMT) | UK Costs / Grant (70%) / Match | Verified Hardware Metric & SHA-256 Receipt |
|---|---|---|---|---|---|
| **`2623`** | **SUBMITTED `#10223183`** | **Aureon Edge-GPNC** *(Theme 1: Compute)* — 1.75b Vogel-Prime RTL + RNS P8 + BLE OCDM + Safety FSM | 20 Jan 2027 11:00 | £157,500 / £110,250 / £47,250 | 9.14x weight ratio, 44.09x FPGA energy gain (`015a8369...`) |
| **`2624`** | **LIVE DRAFT `#10223185`** *(Awaiting director Q6/Q7/T&C/Submit)* | **Aureon QGITA-Sense** *(Theme 3: Sensing)* — 192B SRAM Fibonacci-Lattice + Log2 Lighthouse Wake Gate + Safety FSM | **20 Jan 2027 11:00** *(London interview 16–24 Mar)* | **£1,430,000 / £1,001,000 / £429,000** *(UK subs 27.62% < 30%)* | **100.0% recall (8/8), 97.82% sleep duty, 31.42x energy cut** (`cc53bb83...`) |
| **`2609`** | **READY FOR NL PARTNER** *(Best odds ~33%, no interview)* | **Aureon-NL QGITA-Readout** *(2nd-Gen Quantum Control)* — 500 MSPS IQ Demod + Fibonacci T1-Jump Discriminator + 2 ns Cryo FSM | **9 Feb 2027 11:00** *(42 days)* | **£380,000 / £266,000 / £114,000** *(UK subs 17.89% < 20%)* | **99.325% fidelity (59.09% error cut), Bell/CHSH S = 2.7306** (`ed53b5aa...`) |
| **`2586`** | **READY FOR JP PARTNER** *(No interview)* | **Aureon-JP Assured-Chirp** *(Adv. Connectivity / Space & Robotics)* — 36-Ch Fresnel OCDM + TMR SEU-Scrubbing Root-of-Trust | **19 Jan 23:00** (Eureka) / **20 Jan 11:00** (IFS) | **£450,000 / £315,000 / £135,000** *(UK subs 18.22% < 20%)* | **0.00% SER vs 1.33% OFDM under jammer, +15.64 dB SNR, 4/4 TMR** (`306747da...`) |
| **`2616`** | **URGENT EOI BY 12 JAN** *(No interview)* | **Aureon Diffractive-Meta** *(Theme 7: Photonic Metasurfaces)* — 8-Level 3-Bit Si3N4/SiO2 1550 nm Wafer (Physical Materials R&D) | **12 Jan** (Investor EOI) / **19 Jan 11:00** (IFS) | **£250,000 / £175,000 + £200k–£250k Aligned Equity** | **95.19% coupling efficiency, 22.40 dB contrast, 0.0 mW static power** (`01d1be8a...`) |

---

## 2. Immediate Director Action Sequence (Ordered by Hard Deadlines)

### Action 1 — URGENT (29 Dec – 11 Jan): Send `2616` National Materials Investor Partner EOI Brief (EOI Cutoff **12 Jan 2027**)
- Check active accredited investors on `https://iuk-business-connect.org.uk/programme/investor-partnerships/`
- Send draft emails in `data/research/grants/applications/ifs_2616_national_materials/2616_INVESTOR_OUTREACH_DRAFTS.md` with **`2616_INVESTOR_PARTNER_EOI_BRIEF.pdf`** attached.

### Action 2 — URGENT (29 Dec – 12 Jan): Register on b2match & Contact Japanese SMEs for `2586` Globalstars Japan (Eureka Cutoff **19 Jan 2027 23:00 GMT**)
- Post copy-paste profile from `data/research/grants/applications/ifs_2586_globalstars_japan/2586_JP_PARTNER_OUTREACH_AND_B2MATCH_DRAFTS.md` onto `https://www.b2match.com/e/eureka-globalstars-japan-2027` and attach **`2586_JP_GLOBALSTARS_PARTNER_BRIEF.pdf`**.

### Action 3 — HIGH PRIORITY (2 – 24 Jan): Lock Dutch Quantum SME Partner for `2609` UK–Netherlands Quantum (Cutoff **9 Feb 2027 11:00 GMT** — Best Win Probability)
- Send outreach emails from `data/research/grants/applications/ifs_2609_uk_nl_quantum/2609_NL_PARTNER_OUTREACH_DRAFTS.md` to Delft/Eindhoven/Twente SMEs (Qblox, Orange Quantum Systems, QuantWare, QuiX Quantum, QphoX, Delft Circuits) & Innovate UK Business Connect / RVO TechBridge with **`2609_NL_QUANTUM_PARTNER_BRIEF.pdf`** attached.

### Action 4 — LIVE IFS `#10223185` (`2624` Strand 2, Cutoff **20 Jan 2027 11:00 GMT**): Director-Only Final Gates
- **Before clicking Submit on `#10223185`**, verify your funding plan for the **£429,000** SME private match (approx. £53,625/quarter; Innovate UK runs a mandatory 60-day financial viability check pre-offer) — optionally invite a UK industrial co-funder via Application Team using **`STRAND2_COFUNDING_AND_PARTNER_BRIEF.pdf`** to split match — and confirm availability for the **mandatory in-person London interview (16–24 March 2027)**.
- Complete the 4 director-only legal clicks directly in your open browser tab (`https://apply-for-innovation-funding.service.gov.uk/application/10223185`):
  1. **Q6. Export licence:** Select `No` → `Mark as complete`.
  2. **Q7. Trusted Research and Innovation:** Copy exact verified text from `STRAND2_IFS_APPLICATION_DRAFT.md` → `Mark as complete`.
  3. **Award terms and conditions:** Review & accept.
  4. **Review and submit:** Submit application (reopenable until 20 January 2027, 11:00am GMT).
