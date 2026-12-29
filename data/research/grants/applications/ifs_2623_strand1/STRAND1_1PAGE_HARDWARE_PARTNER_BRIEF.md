# 1-Page Hardware Partner Brief — Aureon Edge-GPNC (UKRI AI Hardware Strand 1)

**Competition:** Innovate UK / UKRI — *Increasing Energy Efficiency of AI Systems Strand 1* (Competition 2623, Theme 1: Compute — Edge Inference / Energy-Efficient Embedded AI)  
**Lead SME:** R&A Consulting and Brokerage Services Ltd (Company No. NI696693, Belfast, NI — Innovate NI Silver Level Innovator)  
**Principal Architect:** Gary Anthony Leckey (`gaxlec@gmail.com` | ORCID `0009-0004-2792-4649`)  
**Phase 1 Scope & Window:** £100k–£500k grant, 9 months (`1 Jun 2027 – 29 Feb 2028`), unlocking Phase 2 (£3M prototyping) & 2030 commercial roadmap  
**Submission Deadline:** **20 January 2027, 11:00am GMT** (Partner role & TRAC/quote lock target: **8 January 2027**)

---

## 1. The Single Physical Hardware Deliverable
We are building an **Ultra-Low-Power Hardware-Accelerated Edge Inference Module** on a commercial FPGA in Phase 1 (AMD Xilinx Zynq UltraScale+ / Kria class), uniting three tightly coupled hardware layers:

| Layer | Hardware Subsystem | Pre-Validated Algorithmic Baseline (Completed Software Proof) | Phase 1 FPGA Target |
|---|---|---|---|
| **Layer 1: Core Compute IP** | **GPNC 1.75b RTL Weight-Decompression & Carry-Free RNS MAC Engine** | 9.14x weight reduction vs BF16 (`13.03 GiB → 1.33–1.43 GiB` on 6.995B `aureon-7b-v65k` trained on UKRI AIRR Isambard-AI; `0.8948` cosine sim; **0 max error** on P8/P12 RNS matmul; `1.25b/elem` KV cache) | `>=150 MHz` timing closure, `<=70%` LUT/BRAM, `>85%` external DRAM read reduction, `>=5x` lower mJ/token |
| **Layer 2: Low-Power Link** | **36-Ch Prime-Slot Discrete Fresnel OCDM Chirp Bus over BLE 5.x** | Exact `1,024-byte` checkpoint frames (`288x` vs 2.95 MB BF16 broadcast), `5.55e-16` noiseless error, `+14.91 dB` matched-filter SNR gain from `0 dB` AWGN | Two-node live BLE 5.x sync at `<=25 mW` active radio power & `>=12 dB` effective SNR gain |
| **Layer 3: Hardware Safety** | **Deterministic Fail-Closed FSM + SHA-256 Telemetry Gate** | Deterministic fail-closed constraint logic & SHA-256 receipt schema verified in Aureon OS | `<500 us` hardware fault halt latency & `100%` hardware SHA-256 receipt integrity |

*Strict scope boundary:* Pure digital FPGA/BLE hardware engineering for CommonAI **Scaling Inference Lab (SIL)** edge workload benchmarking.

---

## 2. Two Ways to Join (UK Organisations Only)
1. **Option A — UK University / Research Organisation Consortium Partner (Preferred):**
   - Funded at **80% of Full Economic Costs (FEC)** (TRAC-calculated, up to **30% of total eligible project costs**; e.g., £48k–£90k university claim on a £160k–£300k study).
   - Owns WP2/WP3 RTL co-design, FPGA synthesis/timing closure, calibrated power-rail metrology, RF/BLE bench characterisation, and joint SIL benchmark publication (with clear Lambert Toolkit IP agreement).
2. **Option B — UK FPGA / Electronics Design House Subcontractor:**
   - Paid 100% commercial fee as a **UK-only subcontractor** (capped at **<=30% of total project costs**), delivering SystemVerilog RTL, Verilator/UVM verification, FPGA board bring-up, and BLE integration under standard Foreground IP assignment.

---

## 3. Target Phase 1 Stage Gates (Jun 2027 – Feb 2028)
- **M1–M2:** Bit-exact fixed-point golden model freeze, FTO check & dev-kit bring-up.
- **M3–M4:** GPNC 1.75b decoder + carry-free RNS MAC RTL synthesis (`>=150 MHz`, `>85%` DRAM cut).
- **M5–M6:** Multi-node 36-ch Fresnel OCDM over BLE 5.x bench bring-up + fail-closed SHA-256 FSM integration.
- **M7–M9:** Calibrated DC power-rail `mJ/token` profiling, CommonAI SIL edge-workload validation & Phase 2 (£3M SoM/ASIC) gate pack.

**Next Step:** 20-minute scoping call between **29 Dec 2026 and 6 Jan 2027** to confirm WP split, TRAC/subcontractor cost estimate, and team CV paragraphs for Q17 before **8 Jan 2027**.
