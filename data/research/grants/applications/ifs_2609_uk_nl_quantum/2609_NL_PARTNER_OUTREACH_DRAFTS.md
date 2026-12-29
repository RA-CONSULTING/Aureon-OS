# Competition 2609 (UK-NL Quantum, Closes 9 Feb 2027) — Draft-Only Dutch Partner Outreach Pack

> **Governance Gate (`HUMAN_HELD`):** Do NOT auto-send. Review and send manually from `gaxlec@gmail.com` with `2609_NL_QUANTUM_PARTNER_BRIEF.pdf` attached.

## Priority Target Dutch Quantum SMEs (Delft / QuTech / Eindhoven / Twente — All Independent For-Profit NL Businesses Eligible for RVO)

1. **Qblox (Delft, QuTech spin-out)** — Modular quantum control clusters (`Q1 Pulse Processors`). Highest 1:1 fit for integrating `iq_matched_demodulator.sv` + `qgita_jump_discriminator.sv` + `deterministic_syndrome_fsm.sv` as a low-latency readout IP option.
2. **Orange Quantum Systems (Delft)** — Automated quantum chip diagnostics, calibration, and readout testing frameworks. High fit for integrating real-time trajectory jump diagnostics into QPU characterization suites.
3. **QuantWare (Delft)** — Open-architecture superconducting QPUs (`VIO` 3D-integrated chips). Strong fit as cryogenic QPU testbed provider alongside open-architecture control clusters.
4. **QuiX Quantum (Enschede / Twente)** — Silicon-nitride photonic quantum processors (room-temperature). Strong fit for fast optical detector trajectory discrimination & deterministic feed-forward.
5. **QphoX (Delft, House of Quantum)** — Microwave-to-optical quantum modems. Strong fit for low-latency entanglement-link readout discrimination.
6. **Delft Circuits (Delft)** — High-density cryogenic I/O (`Cri/oFlex`). Strong fit if paired with a QPU/control collaborator to validate end-to-end cryogenic readout fidelity.
7. **Official Matchmaking Channels:** Innovate UK Business Connect Quantum team & RVO TechBridge UK-NL Quantum 2026 brokerage (`https://english.rvo.nl/subsidies-financing/techbridge/uk-call-2026-quantum-technologies`).

---

## Draft Email 1 — Direct Technical Pitch to Qblox / Orange Quantum Systems / QuantWare (Delft)

**Subject:** UK-NL Quantum Grant (9 Feb 2027, £266k UKRI + RVO): Verified Real-Time T1-Jump Qubit Readout FPGA Core — Bilateral Partner Inquiry

Dear [Name / Partnerships & R&D Team at Qblox / Orange Quantum Systems / QuantWare],

I am Gary Anthony Leckey, Director of R&A Consulting and Brokerage Services Ltd (Belfast, UK; Innovate NI Silver Level Innovator; ORCID 0009-0004-2792-4649). We are preparing a UK-led bilateral bid under the **Innovate UK / RVO UK-Netherlands Co-Innovation for Quantum Technology 2026** call (closing **9 February 2027**, no interview stage, ~33% historical success rate) and are looking for an independent Netherlands quantum hardware SME to partner in parallel via RVO.

We have already engineered and bit-exact verified a 4-module SystemVerilog-2012 FPGA readout-discrimination and pulse-safety IP core (**Aureon-NL QGITA-Readout**) engineered specifically to plug into open-architecture quantum control electronics:
- **Streaming 500 MSPS Q1.15 IQ Matched Demodulator** exposing partial integrals every 32 ns;
- **Multiplier-free Fibonacci-Spaced Trajectory Jump Discriminator** detecting mid-readout |1> -> |0> T1 relaxation jumps on chip without ML latency;
- **Single-cycle (2 ns) Fail-Closed Cryogenic Pulse-Safety & Reset FSM** within a bounded 240 ns closed-loop envelope.

In 4,000-shot dispersive simulation (1.024 us window, T1 = 18 us), the RTL lifts single-shot fidelity from **98.35% (boxcar)** to **99.325%** (**59.09% assignment-error reduction**) and lifts two-qubit Bell/CHSH visibility from **S = 2.6237 to S = 2.7306**.

Our complete UK IFS draft (£380k UK costs / £266k UKRI grant at 70%), 2-page Gantt plan, and 2-page Risk Register are already prepared. We would love a 20-minute technical call in early January to explore integrating this readout core onto your hardware/testbed under balanced UKRI + RVO funding, with preferred commercial cross-licensing for your product line.

I have attached our 1-page technical brief (`2609_NL_QUANTUM_PARTNER_BRIEF.pdf`). Would you have 20 minutes during the week of 5 January 2027?

Best regards,  
Gary Anthony Leckey  
Director, R&A Consulting and Brokerage Services Ltd (NI696693)  
1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX  
Tel: +44 (0)7547 743773 | Email: gaxlec@gmail.com | ORCID: 0009-0004-2792-4649

---

## Draft Email 2 — Innovate UK Business Connect & RVO Quantum Brokerage Fast-Match Request

**Subject:** Seeking Independent Netherlands Quantum Hardware SME Partner — UK-NL Quantum Co-Innovation 2026 (Comp. 2609, 9 Feb Deadline)

Dear Innovate UK Business Connect Quantum Team / RVO TechBridge Desk,

R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, Northern Ireland) is preparing a UK-led bilateral application to **UK-Netherlands Co-Innovation for Quantum Technology 2026 (Competition 2609)** requesting £266,000 UKRI grant (70% of £380,000 UK costs) for **Aureon-NL QGITA-Readout** — deterministic real-time FPGA qubit trajectory discrimination and pulse-safety control electronics (verified RTL ready; 59% assignment-error reduction in 4,000-shot dispersive simulation).

Could you please circulate our attached 1-page partner brief (`2609_NL_QUANTUM_PARTNER_BRIEF.pdf`) to eligible Netherlands for-profit quantum SMEs (control electronics, QPU diagnostics, superconducting/spin/photonic testbeds) seeking a UK hardware-IP partner ahead of the 9 February 2027 deadline?

Many thanks and kind regards,  
Gary Anthony Leckey  
R&A Consulting and Brokerage Services Ltd (NI696693) | gaxlec@gmail.com | +44 (0)7547 743773
