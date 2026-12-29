# Strand 1 Budget Scenarios, Eligibility Math & Aureon OS Compliance Pre-Flight

**Application:** IFS `#10223183` — *Increasing Energy Efficiency of AI Systems Strand 1* (Competition `2623`)  
**Lead SME:** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast — Micro/Small SME)  
**Verified Portal Rules (29 Dec 2026):**
- **SME Grant Rate (Category 1: Feasibility study):** **70%** of eligible project costs (**30% private match**)
- **Total Grant Funding Request Band:** **£100,000 to £500,000** (combined across all funded partners)
- **Research Organisation (University) Cap:** Up to **30% of total eligible project costs**, funded at **80% of FEC** (TRAC PDF required; PhD students ineligible)
- **UK Subcontractor Cap:** Up to **30% of total project costs** (**UK-only**; overseas subcontractors banned)
- **Interview Format:** **ONLINE** (16–24 March 2027 — NOT in-person London like Strand 2!)
- **Project Window:** Start by **1 June 2027** | End by **29 February 2028** (`6–9 months`)

---

## 1. Phase 1 Match-Funding Budget Scenarios (Make-or-Break Cashflow Check)

> **Important Innovate UK Payment Rule (Briefing Slide 78):** Grants are paid **quarterly in arrears** into an approved UK business bank account, and organisations funded at <100% must show **evidence of funding availability** to cover their 30% private match during Project Setup (within 60 days of award notification).

| Scenario | Total Eligible Costs | SME Costs (70% Grant) | University Claim (80% FEC, <=30% Share) | UK Subcontractor (Inside SME Costs, <=30% Total) | **Total UKRI Grant** | **SME 30% Match Share** |
|---|---:|---:|---:|---:|---:|---:|
| **A. Lean Solo SME + UK FPGA Subcontractor** *(Minimum £100k grant)* | **£143,000** | £143,000 | £0 | £42,000 (29.4%) | **£100,100** | **£42,900** |
| **B. Lean SME + UK University Partner** *(Lowest SME cash outlay!)* | **£143,000** | £100,100 (70%) | £42,900 (30% share -> £42,900 claimed at 80% FEC) | £0 | **£112,970** *(£70,070 SME + £42,900 Uni)* | **£30,030** |
| **C. Balanced SME + UK University Partner** *(Recommended £160k–£200k)* | **£200,000** | £140,000 (70%) | £60,000 (30% share -> £60,000 claimed at 80% FEC) | £0 | **£158,000** *(£98,000 SME + £60,000 Uni)* | **£42,000** |
| **D. Mid-Scale Solo SME + UK FPGA Design House** | **£200,000** | £200,000 | £0 | £58,000 (29.0%) | **£140,000** | **£60,000** |

*Note on Academic TRAC entry (Briefing Slide 66):* Universities enter **only the 80% claimed** into IFS; the remaining 20% university FEC contribution is NOT entered in total eligible project costs. Thus in Scenario B, £100,100 SME costs (70% grant = £70,070, 30% SME match = £30,030) + £42,900 university 80%-FEC claim (30.0% of £143,000 total eligible costs) delivers **£112,970 total grant** (comfortably clearing the £100,000 minimum!) while keeping R&A Consulting's 30% private match down to **£30,030**!

---

## 2. Aureon OS Compliance Pre-Flight & Risk Blockers (MUST CLEAR BEFORE SUBMISSION)

1. **[P0 BLOCKER — Aureon OS `compliance.py`]: Companies House Confirmation Statement (`NI696693`)**
   - `pipeline.json` still carries `CONFIRMATION_STATEMENT_OVERDUE_ON_COMPANIES_HOUSE`.
   - **Action for Gary:** Check Companies House public register for **NI696693** immediately; ensure confirmation statement and annual accounts are up to date (Innovate UK runs mandatory Companies House & financial viability checks during Project Setup!). Once verified clear, update `pipeline.json` so Aureon OS clears `statutory_filings_current`.
2. **[P0 BLOCKER — Aureon OS `compliance.py`]: Registered Office Reconciliation**
   - `autopilot_status.json` lists `1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX`, whereas `COMPANY.md` lists abbreviated `Belfast, Northern Ireland, United Kingdom`.
   - **Action:** Confirm exact full street address on Companies House matches `1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX` (entered in IFS Q2) and optionally update `COMPANY.md` so Aureon OS compliance passes cleanly.
3. **[CRITICAL ELIGIBILITY — UKRI AI Overlap Check]: Live Pending IFS Applications**
   - Your IFS Dashboard currently shows **two live submitted applications awaiting assessment**:
     - **`#10220146`** — *Aureon Action Governor* (**`Frontier AI: SME Champions, Phase 1`**)
     - **`#10220159`** — *Counterfactual Action-Effect Learning* (**`Efficient, Structured and Controllable AI Systems`**)
   - Strand 1 Eligibility explicitly warns: *"Innovate UK will conduct a separate assessment to check for overlap with projects funded through **Frontier AI** or other UKRI AI funding calls."*
   - **Already handled in our Strand 1 Scope answer:** Explicitly separated Strand 1 (net-new physical FPGA RTL + BLE/Fresnel hardware + power metrology) from software-only runtime agent governors (`#10220146`), software counterfactual learning (`#10220159`), and completed AIRR Isambard software pre-validation. Confirm in writing with `support@iuk.ukri.org` on **4 Jan 2027**.
4. **[CRITICAL — Northern Ireland Windsor Framework (Article 10)]: Subsidy Basis Section**
   - Left **open/unsubmitted** in IFS `#10223183` for Gary to complete after checking with `support@iuk.ukri.org` (Slide 73: Article 10 applies EU State Aid / GBER if the grant affects trade in physical goods between NI and the EU, including GBER "undertaking in difficulty" check).
5. **[PROJECT SETUP READINESS]: Employer PAYE Reference & Approved UK Bank Account**
   - Confirm final HMRC employer PAYE reference (application `BRPY00000169269` was logged in `autopilot_status.json`) and confirm R&A Consulting's business bank account is on the Innovate UK approved list (Briefing Slide 79: e.g. Ulster Bank, Danske Bank, Bank of Ireland UK, AIB, Barclays, Monzo, Starling, Revolut, Tide, Mettle, etc.).
6. **[HUMAN-HELD FINAL SUBMISSION GATE]:**
   - Per Aureon OS `HUMAN_HELD` switchboard & `autopilot_status.json`, **Finances**, **Project Impact**, **Subsidy basis**, **Award terms and conditions**, and **Review and submit** remain **strictly unsubmitted** until Gary locks the partner/budget and explicitly clicks Submit before **20 January 2027, 11:00am GMT**.
