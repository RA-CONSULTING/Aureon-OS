# Strand 1 Outreach & UKRI Helpdesk Email Drafts (DRAFT ONLY — NOT SENT)

> **Human-Approval Rule (Aureon OS):** Per `autopilot_status.json` and `aureon.grants.dossier`, **no external email has been sent**. Review, customize, and send manually after verifying partner targets.

---

## Email 1 — Innovate UK Customer Support (`support@iuk.ukri.org`)
**Send Window:** Monday **4 January 2027 at 09:00 GMT** (immediately when Innovate UK reopens after the festive closure)  
**Subject:** Competition 2623 (AI Hardware Strand 1) — App #10223183 — Match-Funding, Windsor Framework & UKRI AI Overlap Verification

Dear Innovate UK Customer Support,

We have opened a draft application (**Application #10223183**) for **Increasing Energy Efficiency of AI Systems Strand 1 (Competition 2623)** under **R&A Consulting and Brokerage Services Ltd** (Company No. **NI696693**, registered in Belfast, Northern Ireland; micro/small SME).

Before locking our final consortium budget and submitting ahead of the 20 January 2027 deadline, could you please confirm three eligibility points?

1. **UKRI AI Funding Overlap Clearance:**
   - Our Strand 1 bid exclusively funds net-new **physical FPGA RTL hardware synthesis, BLE 5.x Fresnel OCDM RF interconnect hardware, and benchtop power-rail characterisation** under Theme 1: Compute.
   - We cite prior UKRI AIRR Isambard-AI compute work strictly as completed software/algorithmic pre-validation (`aureon-7b-v65k` / `HNC_5000`), not work funded by this grant.
   - We also currently have two pending software-only submissions awaiting assessment on IFS: **#10220146** (*Frontier AI: SME Champions, Phase 1* — host software runtime Action Governor for tool-using agents) and **#10220159** (*Efficient, Structured and Controllable AI Systems* — software counterfactual action-effect learning).
   - Please confirm that citing completed AIRR software pre-validation and holding separate software-only pending submissions will not trigger an overlap exclusion for this physical FPGA hardware project.

2. **Micro/Small SME Match-Funding & UK Academic Partner Split:**
   - Under Category 1 (Feasibility studies), please confirm our SME grant rate is **up to 70%** of eligible costs, and if we include a UK academic partner (funded at **80% of FEC** up to **30% of total eligible project costs**), the combined total grant request must fall between **£100,000 and £500,000**.

3. **Article 10 of the Windsor Framework (Northern Ireland SME):**
   - As a Belfast-registered SME developing a Phase 1 FPGA feasibility study (TRL 3→5, no commercial goods placed on the market during Phase 1, though targeting a Phase 2 hardware module/ASIC by 2030), should we complete the Subsidy basis under **UK Subsidy Control Act 2022 (SC10780)** or **EU State Aid (GBER)**?

Thank you in advance for your guidance.

Kind regards,  
**Gary Anthony Leckey**  
Director, R&A Consulting and Brokerage Services Ltd (NI696693)  
1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX  
Tel: 07547 743773 | Email: gaxlec@gmail.com

---

## Email 2 — UK Semiconductor Centre Partner Brokering (`support@uksc.org.uk`)
**Send Window:** Immediately (29 Dec 2026 – 4 Jan 2027) — UKSC explicitly offered partner introductions on Slide 18 of the official Applicant Briefing!  
**Subject:** Partner Introduction Request — UKRI AI Hardware Strand 1 (Competition 2623, App #10223183) — FPGA Edge Inference SME (Belfast)

Dear UK Semiconductor Centre Team,

Following the Innovate UK *Increasing Energy Efficiency of AI Systems* briefing, we are leading a Phase 1 Strand 1 feasibility bid (**Application #10223183**, Theme 1: Compute — edge inference / energy-efficient embedded AI, deadline **20 January 2027**).

We have completed algorithmic pre-validation of our **1.75-bit Geometric Prime Number Compression (GPNC)** weight-compression and carry-free RNS integer compute core (9.14x weight reduction vs BF16 on our 6.995B reference model) plus a **36-channel Discrete Fresnel OCDM over BLE 5.x** low-power interconnect (1,024-byte frames, +14.91 dB SNR gain) and a fail-closed hardware SHA-256 safety gate.

We are seeking a **UK university FPGA/embedded electronics group** (as a consortium partner at 80% FEC, up to 30% of project costs) **or a UK FPGA hardware design house** (as a UK subcontractor capped below 30%) to lead SystemVerilog RTL synthesis, FPGA bring-up, and calibrated power-rail metrology across a 9-month Phase 1 study (Jun 2027 – Feb 2028, £150k–£300k total eligible costs).

I have attached our 1-page technical brief (`STRAND1_1PAGE_HARDWARE_PARTNER_BRIEF.pdf`). Could UKSC introduce us to 2–3 suitable UK FPGA/edge-AI academic labs (including Northern Ireland / QUB ECIT if available) or UK FPGA design houses for a quick scoping call before 6 January 2027?

Best regards,  
**Gary Anthony Leckey**  
Director, R&A Consulting and Brokerage Services Ltd (NI696693), Belfast  
Tel: 07547 743773 | Email: gaxlec@gmail.com

---

## Email 3 — UK University FPGA / Embedded Electronics Group Pitch (e.g., QUB ECIT/CSIT Belfast, Bristol, Southampton, Edinburgh, Imperial)
**Attachment:** `STRAND1_1PAGE_HARDWARE_PARTNER_BRIEF.pdf`  
**Subject:** UKRI AI Hardware Strand 1 (£100k–£500k Phase 1 -> £3M Phase 2) — UK University FPGA Co-Design Partner Opportunity (20 Jan 2027)

Dear Professor / Dr [Name],

I am writing from Belfast-based UK SME **R&A Consulting and Brokerage Services Ltd (NI696693)** regarding a focused 9-month Phase 1 hardware feasibility bid for **Innovate UK's Increasing Energy Efficiency of AI Systems Strand 1 (Competition 2623, Theme 1: Compute)**, closing **20 January 2027** (unlocking up to **£3M** in Phase 2 prototyping).

We have already completed algorithmic pre-validation on UKRI AIRR Isambard-AI for a **1.75-bit-per-parameter weight-compression and carry-free RNS integer compute architecture (GPNC)**—achieving 9.14x weight reduction vs BF16 on a 6.995B model with zero RNS integer error—paired with a **36-channel Discrete Fresnel OCDM over BLE 5.x** milliwatt state interconnect (1,024-byte frames, +14.91 dB SNR gain) and an on-chip fail-closed SHA-256 safety FSM.

We are looking for a UK university FPGA / embedded hardware group to join as our **research partner (funded at 80% of FEC, up to 30% of total project costs — ~£48k–£90k university claim)** to co-deliver SystemVerilog RTL synthesis, FPGA timing closure, calibrated power-rail `mJ/token` metrology, and CommonAI Scaling Inference Lab (SIL) benchmark validation between June 2027 and February 2028.

Our IFS draft (`#10223183`) and 2-page Risk Register are already prepared. I have attached our 1-page brief—would you or a colleague in your FPGA/VLSI group have 20 minutes between 30 December and 6 January to discuss scope and TRAC costing?

Kind regards,  
**Gary Anthony Leckey**  
Director, R&A Consulting and Brokerage Services Ltd (NI696693), Belfast  
Tel: 07547 743773 | Email: gaxlec@gmail.com | ORCID: 0009-0004-2792-4649

---

## Email 4 — UK FPGA Design House Subcontractor Pitch (Capped <= 30% of Project Costs)
**Attachment:** `STRAND1_1PAGE_HARDWARE_PARTNER_BRIEF.pdf`  
**Subject:** RFQ / UK Subcontractor Scoping — 9-Month FPGA RTL & BLE 5.x Bring-Up (Innovate UK AI Hardware Strand 1, Jun 2027 – Feb 2028)

Hello [Design House Name / Engineering Director],

We are submitting a 9-month Phase 1 feasibility application (**Application #10223183**, closing **20 January 2027**) to **Innovate UK's Increasing Energy Efficiency of AI Systems Strand 1 (Theme 1: Compute)** and are seeking an experienced **UK-based FPGA hardware design house** as our UK technical subcontractor (funded up to 30% of total eligible project costs, indicative subcontractor budget **£42,000–£75,000** for Phase 1, with priority continuation into a £3M Phase 2 SoM/ASIC programme).

The technical brief (attached) covers translating verified Python/PyTorch kernels into timing-closed SystemVerilog RTL on an AMD Xilinx UltraScale+/Kria FPGA:
1. 1.75-bit GPNC Walsh-Hadamard + Vogel-Prime LUT weight decoder & carry-free RNS MAC pipeline;
2. 36-channel N=1024 Discrete Fresnel OCDM framing core interfaced to BLE 5.x RF modules;
3. Deterministic fail-closed FSM safety gate + hardware SHA-256 telemetry output;
4. Calibrated DC power-rail `mJ/token` bench characterisation.

Could you confirm UK-only delivery capability and provide an indicative work-package quote and short engineering team profile before **8 January 2027**? Happy to jump on a 20-minute call immediately.

Best regards,  
**Gary Anthony Leckey**  
Director, R&A Consulting and Brokerage Services Ltd (NI696693), Belfast  
Tel: 07547 743773 | Email: gaxlec@gmail.com
