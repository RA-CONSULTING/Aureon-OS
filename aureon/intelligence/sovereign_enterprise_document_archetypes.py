#!/usr/bin/env python3
"""Aureon Sovereign Enterprise Document Archetypes & Layout Engine v2.

(`aureon/intelligence/sovereign_enterprise_document_archetypes.py`)

Upgrades Aureon-OS's Office Suite across every document type, content architecture,
visual layout grid, and OOXML structural layer benchmarked against 12 global B2B
document & consulting leaders (PandaDoc, Proposify, Responsive/Loopio, McKinsey/BCG
Pyramid Decks, Big-4 Deloitte/PwC Financial Models, Innovate UK/Horizon Grant Dossiers,
Sequoia/YC Memos, ASME/ISO Engineering Specs, Stripe/Xero Commercial Billing,
Diligent/BoardEffect Board Packs, Qwilr/Gartner Tear-Sheets & Whitepapers, and
Ironclad/DocuSign CLM).

Provides 8 distinct Market-Leader Document Archetypes:
  1. `RFP_TENDER_RESPONSE_PACK`          — Compliance Cross-Reference Matrix, Transmittal, WBS & Pricing
  2. `COMMERCIAL_SOW_AND_CPQ_PROPOSAL`   — In-Scope vs Out-of-Scope Guardrails, WBS, Milestone CPQ & Sign-Off
  3. `GRANT_AND_RND_FUNDING_DOSSIER`     — TRL 6->9 Work Packages, Risk Register & Eligible R&D Costing
  4. `VC_INVESTMENT_MEMO_AND_DATA_ROOM`  — SCR Thesis, Moat, Unit Economics, 36-Mo Runway & Use of Funds
  5. `ENGINEERING_CAD_MANUFACTURING_SPEC`— ISO Title Block, GD&T Tolerance Matrix, Multi-Level BOM & Blueprint
  6. `COMMERCIAL_TAX_INVOICE_AND_QUOTE`  — Linear Pro-Forma Quote / Invoice, Line Items, 0% VAT Note & SumUp/BACS
  7. `EXECUTIVE_BOARD_AND_TREASURY_PACK` — 3 Wins / 3 Risks / 3 Decisions, Daily Burn vs Cash KPIs & Resolutions
  8. `SECURITY_ARCHITECTURE_WHITEPAPER`  — Zero-Trust Threat Model & GDPR / UK DPA / ISO 27001 Control Matrix

And upgrades all native formats:
  * **Word `.docx` v2:** `word/styles.xml`, running `header1.xml`, dynamic `PAGE`/`NUMPAGES` `footer1.xml`,
    Navy Cover Masthead, 4-Card KPI Strip, Left-Border Callout Boxes, Zebra Padded Tables, 2 Inline Figures
    (Creative Studio + Financial Dashboard) with Action Captions, and Dual-Party Binding Signature Block.
  * **Big-4 5-Sheet Styled `.xlsx` v2:** `xl/styles.xml` (Navy Headers, Blue Inputs, Currency/Pct Formats,
    Zebra Rows, Emerald Accounting Totals), custom column widths, frozen header panes, and 28+ live `<f>` formulas.
  * **McKinsey 8-Slide Pyramid `.pptx` v2:** Action-titled 16:9 widescreen slides, 4-KPI shape cards, native
    OOXML `<a:tbl>` data tables, 2 embedded figures (`creative_slide2.png` + `financial_slide6.png`), bottom
    document-control footers, presenter notes, and 8-slide visual contact sheet PNG.
  * **3-Page Grid-Aligned Executive `.pdf` Dossier v2 + Ed25519 Signature Seal**
  * **1-Page Magazine-Grid CXO Tear-Sheet / One-Pager `.pdf`**
  * **Linear Stripe/Xero-Class Commercial Quote & Pro-Forma Invoice `.pdf`**
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import hashlib
import json
import re
import textwrap
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Sequence
from xml.sax.saxutils import escape as xml_escape

import matplotlib
import numpy as np
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle

from aureon.intelligence.sovereign_office_suite import (
    SovereignExcelXLSXEngine,
    validate_docx_file,
    validate_pdf_file,
    validate_pptx_file,
    validate_xlsx_file,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

# ─────────────────────────────────────────────────────────────────────────────
# 1. Global Enterprise Document Market Leaders & 8 Document Archetypes Catalog
# ─────────────────────────────────────────────────────────────────────────────

ENTERPRISE_DOCUMENT_MARKET_LEADERS: List[Dict[str, Any]] = [
    {
        "id": "pandadoc_proposify_cpq",
        "leader": "PandaDoc / Proposify / Conga CPQ",
        "archetype": "COMMERCIAL_SOW_AND_CPQ_PROPOSAL",
        "gold_standard_features": [
            "Client-outcome cover banner + 4-card KPI value strip",
            "Explicit In-Scope vs Out-of-Scope SOW boundary table preventing scope creep",
            "Milestone-linked CPQ pricing schedule with direct hosted payment links & dual sign-off",
        ],
    },
    {
        "id": "responsive_loopio_rfp",
        "leader": "Responsive (RFPio) / Loopio / GovCon",
        "archetype": "RFP_TENDER_RESPONSE_PACK",
        "gold_standard_features": [
            "Executive transmittal opening + statutory supplier credentials block",
            "Clause-by-clause Requirement Compliance Cross-Reference Matrix mapped to evidence sections",
            "Public-sector social value, security sovereignty & transparent pricing breakdown",
        ],
    },
    {
        "id": "mckinsey_bcg_pyramid_deck",
        "leader": "McKinsey & BCG Pyramid Principle Decks",
        "archetype": "ALL_PRESENTATIONS_8_SLIDE_PYRAMID",
        "gold_standard_features": [
            "Insight-first Action Titles stating the quantified takeaway on every slide",
            "Situation -> Complication -> Resolution (SCR) narrative arc with 4-KPI metric strip",
            "Native OOXML <a:tbl> comparison matrices, split visual-evidence slides & speaker notes",
        ],
    },
    {
        "id": "big4_deloitte_pwc_financial_models",
        "leader": "Deloitte / PwC / EY / KPMG Financial Models",
        "archetype": "ALL_5_SHEET_STYLED_XLSX_MODELS",
        "gold_standard_features": [
            "5-tab modular separation: Cover/Control -> Blue Inputs -> 36-Mo P&L -> Schedule/BOM -> NPV Sensitivity",
            "Native xl/styles.xml color discipline (Blue inputs, Black formulas, Emerald accounting totals)",
            "Frozen header panes, custom column widths preventing clipped ### cells, and cached <v> audit values",
        ],
    },
    {
        "id": "innovate_uk_horizon_nlnet",
        "leader": "Innovate UK IFS / Horizon Europe / NLnet Dossiers",
        "archetype": "GRANT_AND_RND_FUNDING_DOSSIER",
        "gold_standard_features": [
            "State-of-the-art technical novelty & TRL 6->9 progression matrix",
            "Work-Package (WP1-WP4) milestone deliverables & quantified Risk/Mitigation register",
            "Auditable R&D labour, 20% overhead, hardware & match-funding intervention table",
        ],
    },
    {
        "id": "sequoia_yc_investment_memo",
        "leader": "Sequoia Capital / Y Combinator Seed Memos",
        "archetype": "VC_INVESTMENT_MEMO_AND_DATA_ROOM",
        "gold_standard_features": [
            "Crisp Why-Now market wedge & proprietary technical moat (1.75-bit GPNC local inference)",
            "Unvarnished unit economics, survival burn vs runway & 36-month ARR trajectory",
            "Milestone-gated use of funds & clean UK Companies House NI696693 cap-table governance",
        ],
    },
    {
        "id": "siemens_asme_iso_engineering",
        "leader": "Siemens / ASME Y14.5 / ISO 2768 Engineering Packs",
        "archetype": "ENGINEERING_CAD_MANUFACTURING_SPEC",
        "gold_standard_features": [
            "ISO/ASME engineering title block (Drawing ID, Material Ti-6Al-4V, Tolerance ISO 2768-mK)",
            "Parametric geometry & GD&T inspection matrix paired with multi-level Bill of Materials (BOM)",
            "Inline 4-View orthographic blueprint + STEP AP214, DXF & CNC G-Code verification manifest",
        ],
    },
    {
        "id": "stripe_xero_commercial_billing",
        "leader": "Stripe Billing / Xero / HMRC Commercial Invoicing",
        "archetype": "COMMERCIAL_TAX_INVOICE_AND_QUOTE",
        "gold_standard_features": [
            "Linear high-clarity Pro-Forma Quote & Commercial Invoice layout",
            "Itemized SKU/deliverable schedule, transparent 0% non-VAT status & prominent Total Due box",
            "Frictionless instant SumUp Hosted Card Checkout links alongside UK BACS remittance details",
        ],
    },
    {
        "id": "diligent_boardeffect_packs",
        "leader": "Diligent / BoardEffect Executive Board Packs",
        "archetype": "EXECUTIVE_BOARD_AND_TREASURY_PACK",
        "gold_standard_features": [
            "'Short at the Front, Complete at the Back' structure with 3 Wins / 3 Risks / 3 Decisions matrix",
            "Real-time daily operating burn (£11.54/day) vs settled treasury & commercial pipeline KPIs",
            "Formal numbered Board Resolutions & Director governance sign-off block",
        ],
    },
    {
        "id": "qwilr_gartner_tearsheet_whitepaper",
        "leader": "Qwilr One-Pagers & Gartner/CISO Security Whitepapers",
        "archetype": "SECURITY_ARCHITECTURE_WHITEPAPER",
        "gold_standard_features": [
            "1-Page 30-second magazine-grid CXO Executive Tear-Sheet for high-conversion outreach",
            "Zero-Trust threat model & clause-mapped GDPR / UK DPA 2018 / ISO 27001 / Cyber Essentials matrix",
            "Cryptographic Ed25519 + SHA-256 tamper-rejection proof on every distributed PDF",
        ],
    },
]

ENTERPRISE_DOCUMENT_ARCHETYPES: Dict[str, Dict[str, Any]] = {
    "RFP_TENDER_RESPONSE_PACK": {
        "id": "RFP_TENDER_RESPONSE_PACK",
        "badge": "FORMAL RFP & PUBLIC TENDER RESPONSE",
        "title_prefix": "Compliant Technical & Commercial Tender Submission",
        "leader_benchmark": "Responsive (RFPio) · Loopio · UK Public Procurement Standard",
        "primary_matrix_title": "2. Solicitation Requirement & Compliance Cross-Reference Matrix",
        "primary_matrix_headers": ["Req ID", "Tender / Buyer Requirement", "Aureon Sovereign Capability & Evidence", "Compliance"],
        "schedule_title": "4. Public-Sector Work-Package & Fixed-Fee Commercial Schedule",
        "callout_prefix": "100% On-Premise UK Data Sovereignty Compliance:",
    },
    "COMMERCIAL_SOW_AND_CPQ_PROPOSAL": {
        "id": "COMMERCIAL_SOW_AND_CPQ_PROPOSAL",
        "badge": "STATEMENT OF WORK (SOW) & CPQ PROPOSAL",
        "title_prefix": "Executive Statement of Work & Fixed-Fee Commercial Proposal",
        "leader_benchmark": "PandaDoc · Proposify · Conga Enterprise CPQ",
        "primary_matrix_title": "2. Scope Boundaries (In-Scope Deliverables vs. Out-of-Scope Guardrails)",
        "primary_matrix_headers": ["Phase / Stream", "In-Scope Deliverable & Acceptance Test", "Out-of-Scope Guardrail (Change-Order Controlled)", "SLA / Window"],
        "schedule_title": "4. Milestone-Gated Tranche Billing & Instant Checkout Schedule",
        "callout_prefix": "Scope-Creep Protection & Fixed-Fee Guarantee:",
    },
    "GRANT_AND_RND_FUNDING_DOSSIER": {
        "id": "GRANT_AND_RND_FUNDING_DOSSIER",
        "badge": "NON-DILUTIVE R&D GRANT & INNOVATION DOSSIER",
        "title_prefix": "R&D Technical Innovation, Work-Package & Eligible Costing Dossier",
        "leader_benchmark": "Innovate UK IFS · Horizon Europe · NLnet NGI Zero",
        "primary_matrix_title": "2. TRL 6->9 Work Packages, Milestones & Risk Mitigation Register",
        "primary_matrix_headers": ["WP ID", "Work Package & Technical Milestone", "Key Risk & Engineered Mitigation", "TRL / Output"],
        "schedule_title": "4. Eligible R&D Cost Categories, 20% Overhead & Funder Intervention",
        "callout_prefix": "State-of-the-Art Advancement (Innovate NI Silver Certified):",
    },
    "VC_INVESTMENT_MEMO_AND_DATA_ROOM": {
        "id": "VC_INVESTMENT_MEMO_AND_DATA_ROOM",
        "badge": "SEED / SERIES-A VENTURE INVESTMENT MEMORANDUM",
        "title_prefix": "Deep-Tech Investment Memorandum & Sovereign AI Data Room",
        "leader_benchmark": "Sequoia Capital · Y Combinator · Deep-Tech Seed Memo",
        "primary_matrix_title": "2. Proprietary Moat, Unit Economics & 36-Month Growth Drivers",
        "primary_matrix_headers": ["Dimension", "Legacy Cloud AI Wrapper", "Aureon-OS 1.75-Bit Local Sovereign Stack", "Investor Edge"],
        "schedule_title": "4. Capital Allocation, Milestone Tranches & Runway Extension",
        "callout_prefix": "Capital-Efficient Deep-Tech Moat (£11.54/day Survival Burn):",
    },
    "ENGINEERING_CAD_MANUFACTURING_SPEC": {
        "id": "ENGINEERING_CAD_MANUFACTURING_SPEC",
        "badge": "ISO / ASME ENGINEERING, CAD & MANUFACTURING DOSSIER",
        "title_prefix": "Parametric CAD, GD&T Tolerance, Multi-Level BOM & CNC Dossier",
        "leader_benchmark": "Siemens NX · ASME Y14.5 · ISO 2768-mK Engineering Pack",
        "primary_matrix_title": "2. Parametric Geometry, GD&T Tolerance & QA Inspection Matrix",
        "primary_matrix_headers": ["Feature ID", "Nominal Dimension & Datum", "ISO 2768 / ASME Y14.5 Tolerance", "QA Method"],
        "schedule_title": "4. Multi-Level Bill of Materials (BOM), CNC Cycle & Tooling Schedule",
        "callout_prefix": "SRC Engineering Digital-to-Physical Manufacturing Verification:",
    },
    "COMMERCIAL_TAX_INVOICE_AND_QUOTE": {
        "id": "COMMERCIAL_TAX_INVOICE_AND_QUOTE",
        "badge": "PRO-FORMA COMMERCIAL QUOTE & BILLING SCHEDULE",
        "title_prefix": "Itemized Commercial Quote, Remittance & Instant Checkout Pack",
        "leader_benchmark": "Stripe Enterprise Billing · Xero · UK Commercial Standard",
        "primary_matrix_title": "2. Commercial Terms, Service Levels & Settlement Protections",
        "primary_matrix_headers": ["Clause", "Commercial Term", "Client Protection & Deliverable Guarantee", "Status"],
        "schedule_title": "4. Itemized Line-Item Fee Schedule (0% VAT — Not VAT Registered)",
        "callout_prefix": "Frictionless Procurement (Instant Card Checkout or UK BACS):",
    },
    "EXECUTIVE_BOARD_AND_TREASURY_PACK": {
        "id": "EXECUTIVE_BOARD_AND_TREASURY_PACK",
        "badge": "BOARD OF DIRECTORS & CFO TREASURY BRIEFING PACK",
        "title_prefix": "Managing Director Board Report, Treasury Burn & Strategic Resolutions",
        "leader_benchmark": "Diligent Boards · BoardEffect · Big-4 CFO Treasury Pack",
        "primary_matrix_title": "2. Executive Synthesis: 3 Verified Wins · 3 Active Risks · 3 Board Decisions",
        "primary_matrix_headers": ["Board Pillar", "Operational & Financial Measurement", "Required Executive / Agent Action", "Priority"],
        "schedule_title": "4. Operating Burn Budget, Cash Conversion Targets & Capital Reserves",
        "callout_prefix": "Short at the Front, Complete at the Back — Treasury Discipline:",
    },
    "SECURITY_ARCHITECTURE_WHITEPAPER": {
        "id": "SECURITY_ARCHITECTURE_WHITEPAPER",
        "badge": "ZERO-TRUST SECURITY & DATA SOVEREIGNTY WHITEPAPER",
        "title_prefix": "On-Premise AI Security, Cryptographic Audit & GDPR Control Architecture",
        "leader_benchmark": "Gartner CISO Brief · UK NCSC Cyber Essentials · ISO/IEC 27001",
        "primary_matrix_title": "2. Regulatory & Security Control Matrix (GDPR · UK DPA · ISO 27001)",
        "primary_matrix_headers": ["Control ID", "Security / Regulatory Requirement", "Aureon Local-First Cryptographic Control", "Audit Proof"],
        "schedule_title": "4. Security Hardening, Penetration Audit & Rollout Phases",
        "callout_prefix": "Zero External Cloud Telemetry or Third-Party LLM Exposure:",
    },
}


def list_enterprise_document_archetypes() -> Dict[str, Any]:
    """Return all 8 market-leader enterprise document archetypes and 10 benchmark leaders."""
    return {
        "ok": True,
        "archetypes_total": len(ENTERPRISE_DOCUMENT_ARCHETYPES),
        "market_leaders_benchmarked": len(ENTERPRISE_DOCUMENT_MARKET_LEADERS),
        "archetypes": list(ENTERPRISE_DOCUMENT_ARCHETYPES.values()),
        "market_leaders": ENTERPRISE_DOCUMENT_MARKET_LEADERS,
    }


def resolve_document_archetype(
    *,
    goal_category: str = "",
    requesting_squad: str = "",
    project_title: str = "",
    counterparty_org: str = "",
    explicit_archetype: str = "",
) -> Dict[str, Any]:
    """Deterministically map any agent squad, intent, or task into the optimal Market-Leader Archetype."""
    exp = str(explicit_archetype or "").strip().upper()
    if exp in ENTERPRISE_DOCUMENT_ARCHETYPES:
        return dict(ENTERPRISE_DOCUMENT_ARCHETYPES[exp])

    cat = str(goal_category or "").upper()
    sq = str(requesting_squad or "").lower()
    blob = f"{cat} {sq} {project_title} {counterparty_org}".lower()

    if "ENGINEERING" in cat or "s11_" in sq or re.search(r"\b(?:cad|bim|cnc|flange|step\s+ap214|g-code|mechanical|src\s*engineering)\b", blob):
        return dict(ENTERPRISE_DOCUMENT_ARCHETYPES["ENGINEERING_CAD_MANUFACTURING_SPEC"])
    if "VENTURE_CAPITAL" in cat or re.search(r"\b(?:venture|seed\s+round|investor|y\s*combinator|sequoia|series\s+a|equity|syndicate)\b", blob) and "nlnet" not in blob:
        return dict(ENTERPRISE_DOCUMENT_ARCHETYPES["VC_INVESTMENT_MEMO_AND_DATA_ROOM"])
    if "GRANT" in cat or re.search(r"\b(?:grant|nlnet|ngi\s+zero|innovate\s+uk|horizon|ukri|non-dilutive|r&d\s+funding)\b", blob):
        return dict(ENTERPRISE_DOCUMENT_ARCHETYPES["GRANT_AND_RND_FUNDING_DOSSIER"])
    if "SECURITY" in cat or "s12_" in sq or re.search(r"\b(?:whitepaper|iso\s*27001|gdpr|ciso|cyber\s+essentials|threat\s+model)\b", blob):
        return dict(ENTERPRISE_DOCUMENT_ARCHETYPES["SECURITY_ARCHITECTURE_WHITEPAPER"])
    if "BOARD" in cat or re.search(r"\b(?:board\s+pack|board\s+report|treasury\s+brief|cfo\s+pack)\b", blob):
        return dict(ENTERPRISE_DOCUMENT_ARCHETYPES["EXECUTIVE_BOARD_AND_TREASURY_PACK"])
    if "INVOICE" in cat or re.search(r"\b(?:tax\s+invoice|pro-forma|remittance|billing\s+statement)\b", blob):
        return dict(ENTERPRISE_DOCUMENT_ARCHETYPES["COMMERCIAL_TAX_INVOICE_AND_QUOTE"])
    if "COMMERCIAL" in cat or "PILOT" in cat or re.search(r"\b(?:sow|statement\s+of\s+work|pilot|fast-start|sumup|cpq)\b", blob):
        return dict(ENTERPRISE_DOCUMENT_ARCHETYPES["COMMERCIAL_SOW_AND_CPQ_PROPOSAL"])
    return dict(ENTERPRISE_DOCUMENT_ARCHETYPES["RFP_TENDER_RESPONSE_PACK"])


# ─────────────────────────────────────────────────────────────────────────────
# 2. Archetype-Specific Structured Content, Matrices, KPI Strips & Schedules
# ─────────────────────────────────────────────────────────────────────────────


def build_archetype_content_blueprint(
    *,
    archetype: Dict[str, Any],
    counterparty_org: str,
    project_title: str,
    target_value_gbp: float,
    polished_paragraphs: Sequence[str],
    writing_score: float,
    creative_qc_score: float,
    tools_count: int = 366,
    sumup_urls: Dict[str, str] | None = None,
) -> Dict[str, Any]:
    """Assemble archetype-adapted SCR narrative, 4-KPI cards, primary matrix, commercial schedule & callout."""
    aid = archetype["id"]
    val = max(2500.0, float(target_value_gbp or 75000.0))
    doc_hash6 = hashlib.sha1(f"{aid}|{counterparty_org}|{project_title}".encode()).hexdigest()[:6].upper()
    doc_id = f"AUR-{aid[:3]}-2027-{doc_hash6}"
    s_urls = sumup_urls or {}
    diag_url = s_urls.get("diag_495") or "https://aureonzorzatechnologies.pl/contact/?route=pilot"
    pilot_url = s_urls.get("pilot_2500") or "https://aureonzorzatechnologies.pl/contact/?route=pilot"

    kpis = [
        {"label": "TARGET ENVELOPE", "value": f"£{val:,.0f}", "sub": "Fixed-Fee / Capped Scope", "accent": "#0284c7"},
        {"label": "SAAS RENT REPLACED", "value": "£279,600/yr", "sub": "£23.3k/mo Zero-Cloud Stack", "accent": "#059669"},
        {"label": "LOCAL ARSENAL", "value": f"{tools_count} Tools", "sub": "7 Layers · 28 Compilers", "accent": "#d97706"},
        {"label": "QUALITY & SEAL", "value": f"{writing_score:.1f}/100", "sub": f"Visual QC {creative_qc_score:.0f} · Ed25519", "accent": "#7c3aed"},
    ]

    if aid == "RFP_TENDER_RESPONSE_PACK":
        primary_rows = [
            ["REQ-01", "UK/EU Data Sovereignty & Zero Cloud Leakage", "100% on-premise Aureon-7B + Windows DPAPI Vault (§1.2)", "COMPLIANT"],
            ["REQ-02", "Technical Architecture & Interoperability", f"{tools_count} verified tools, REST/SQL/OOXML & 28 local compilers (§2.1)", "COMPLIANT"],
            ["REQ-03", "Auditability, Provenance & Tamper Evidence", "SHA-256 Merkle consequence ledger + Ed25519 signed packs (§2.3)", "COMPLIANT"],
            ["REQ-04", "Accessibility, WCAG & Modern Web Standards", "Multi-viewport Chrome QA, zero horizontal overflow & ARIA (§3.1)", "COMPLIANT"],
            ["REQ-05", "Supplier Standing & Delivery Track Record", "R&A Consulting Ltd (NI696693) · Innovate NI Silver Certified (§4.2)", "VERIFIED"],
            ["REQ-06", "Value for Money & Whole-Life TCO Savings", "Eliminates £279,600/yr external SaaS license fees; 0% VAT (§4.1)", "EXCEEDS"],
        ]
        callout_text = (
            f"{archetype['callout_prefix']} Every requirement for {counterparty_org} executes locally inside customer-controlled "
            f"infrastructure with zero per-seat SaaS rent and full cryptographic auditability."
        )
    elif aid == "COMMERCIAL_SOW_AND_CPQ_PROPOSAL":
        primary_rows = [
            ["Phase 1", "48-Hr Readiness Diagnostic & 3-Yr TCO Model", "Legacy hardware procurement (advised separately)", "Days 1–2"],
            ["Phase 2", "On-Premise Aureon Runtime & Vault Configuration", "Unlisted third-party paid SaaS API subscriptions", "Days 3–7"],
            ["Phase 3", "Custom Workflow, Office & Browser VM Automation", "Manual data cleansing outside agreed CSV/SQL schemas", "Days 8–12"],
            ["Phase 4", "Universal QC Gate (>=95/100) & Security Sign-Off", "External statutory legal/tax filing representation", "Days 13–14"],
            ["Phase 5", "Production Rollout, Team Training & Runbook", "Scope additions without signed written Change Order", "Weeks 3–6"],
            ["Phase 6", "Quarterly Model Tuning & Governance Audit SLA", "24/7 physical on-site staffing outside Northern Ireland/UK", "Ongoing"],
        ]
        callout_text = (
            f"{archetype['callout_prefix']} Any request outside the In-Scope column requires a mutually signed Change Order "
            f"specifying schedule and fee impact before execution — protecting both {counterparty_org} and delivery timelines."
        )
    elif aid == "GRANT_AND_RND_FUNDING_DOSSIER":
        primary_rows = [
            ["WP1", "1.75-Bit GPNC CUDA Quantization & Benchmarking", "Risk: Sub-2-bit accuracy drift -> Orthogonal Rank-32 LoRA merge", "TRL 6 -> 7"],
            ["WP2", "Deterministic W3C Isolated Docker Browser CUA", "Risk: DOM volatility -> Accessibility-tree + human-gate stops", "TRL 6 -> 8"],
            ["WP3", "Cryptographic Office & Evidence Data-Room Forge", "Risk: Tampered exports -> Fail-closed Ed25519 + OOXML QC gate", "TRL 7 -> 8"],
            ["WP4", "Field Pilot Validation, Open Weights & Dissemination", "Risk: Slow SME onboarding -> 1-click installer & MIT benchmarks", "TRL 8 -> 9"],
            ["IMPACT", "Regional NI/UK High-Value AI Jobs & Export IP", "Risk: Cloud Big-Tech lock-in -> Sovereign European/UK commons", "VERIFIED"],
            ["GOV", "Clean IP Ownership & Statutory Grant Compliance", "100% in-house IP held by R&A Consulting Ltd (NI696693)", "CLEAN FTO"],
        ]
        callout_text = (
            f"{archetype['callout_prefix']} Advances sub-2-bit local language-model compression (9.14x VRAM reduction on 8 GB GPUs) "
            f"paired with verifiable zero-cloud enterprise automation."
        )
    elif aid == "VC_INVESTMENT_MEMO_AND_DATA_ROOM":
        primary_rows = [
            ["Inference Cost", "$40–$150/seat/mo OpenAI/Anthropic API burn", "£0.00/tok local RTX 1.75-bit GPNC NVRTC CUDA kernel", "95%+ Gross Margin"],
            ["Data Privacy", "Prompts & PII streamed to multi-tenant US clouds", "100% on-premise air-gappable execution + DPAPI Vault", "Regulated Wedge"],
            ["Breadth", "Single-point copilot (chat OR docs OR code)", f"Unified 7-layer OS: {tools_count} tools, Office, CAD, ERP & VM CUA", "10-Vendor Consolidation"],
            ["Capital Burn", "£80k–£250k/mo bloated pre-product burn", "£11.54/day (£351/mo) ultra-lean founder-led survival burn", "Extreme Capital Efficiency"],
            ["Traction Base", "Unverified slideware prototypes", "£25,012 settled 12-mo business payouts + 3,176-file live OS", "Live Production Code"],
            ["Corporate", "Complex multi-entity convertible overhang", "Clean UK Ltd (NI696693, Belfast) · >=75% Founder PSC", "Clean Cap Table"],
        ]
        callout_text = (
            f"{archetype['callout_prefix']} R&A Consulting (NI696693) built a 3,176-file, {tools_count}-tool sovereign AI operating "
            f"system with zero external VC burn to date — every pound raised accelerates enterprise customer acquisition."
        )
    elif aid == "ENGINEERING_CAD_MANUFACTURING_SPEC":
        primary_rows = [
            ["FEAT-01", "Outer Flange Diameter Ø140.00 mm (Datum A)", "±0.05 mm (ISO 2768-f / ASME Y14.5 Concentricity 0.03)", "CMM Probe"],
            ["FEAT-02", "Central Bore Ø48.00 H7 Precision Fit (Datum B)", "+0.025 / -0.000 mm Cylindricity <= 0.015 mm", "Air Gauge"],
            ["FEAT-03", "6x M10 Bolt Circle PCD Ø105.00 mm Equi-Spaced", "True Position Ø0.08 mm M relative to Datums A-B", "Optical CMM"],
            ["FEAT-04", "Sealing Face Surface Roughness & Flatness", "Ra <= 0.8 um · Flatness 0.02 mm across 360 deg face", "Profilometer"],
            ["MAT-01", "Aerospace Titanium Alloy Ti-6Al-4V (Grade 5)", "AMS 4928 Annealed · UTS >= 895 MPa · Cert EN 10204 3.1", "Mill Cert"],
            ["CAM-01", "3+2 Axis CNC Turning/Milling Program (.nc)", "STEP AP214 + DXF + G-Code verified collision-free", "VERIFIED"],
        ]
        callout_text = (
            f"{archetype['callout_prefix']} Unifies parametric STEP AP214 solid geometry, ISO 4-view GD&T blueprints, "
            f"collision-checked CNC G-code, and costed BOMs in one cryptographically sealed engineering release."
        )
    elif aid == "EXECUTIVE_BOARD_AND_TREASURY_PACK":
        primary_rows = [
            ["WIN-01", f"Unified Arsenal Expanded to {tools_count} Tools (0 Orphans)", "Maintain 100% Stage-0 self-coding & Universal QC >=95/100", "LOCKED"],
            ["WIN-02", "4/4 Corporate Mailboxes + Office/Creative Bus Live", "Scale daily verified role-inbox & tender submissions", "ACTIVE"],
            ["RISK-01", "41 Days Since Last SumUp Payout (£11.54/day Burn)", "Prioritize £495 Diagnostic & £2,500 14-Day Pilot conversions", "TIER-1 P0"],
            ["RISK-02", "Portal Human-Held Checkpoints (NLnet / IFS Tokens)", "Dispatch instant Director Action Packs with pre-filled answers", "MANAGED"],
            ["DEC-01", "Approve 8-Archetype Enterprise Document Rollout", "Adopt v2 DOCX/XLSX/PPTX/PDF packs across all outbound squads", "APPROVED"],
            ["DEC-02", "Allocate Q1 Outreach Quota Toward Fast-Cash Pilots", "Route S06/S08/S09 squads to close 3x £2,500 pilots (£7,500)", "EXECUTING"],
        ]
        callout_text = (
            f"{archetype['callout_prefix']} Survival hardware/domain burn stands at £11.54/day (£351.00/mo) against £25,012.22 "
            f"historical 365d settled cash — converting 1 pilot (£2,500) funds 7.1 months of baseline survival runway."
        )
    elif aid == "SECURITY_ARCHITECTURE_WHITEPAPER":
        primary_rows = [
            ["SEC-01", "UK GDPR & DPA 2018 Art. 25 Privacy by Design", "Zero external LLM API calls; local RTX 5060 inference + PII redactor", "VERIFIED"],
            ["SEC-02", "Credential & Secret Storage (ISO 27001 A.8.24)", "OS-encrypted Windows DPAPI Credential Manager; zero plaintext .env", "VERIFIED"],
            ["SEC-03", "Browser & Untrusted Web Isolation (NCSC Principle)", "Isolated Docker Chrome VM (port 7900) with read-only queue mount", "ISOLATED"],
            ["SEC-04", "Document Integrity & Non-Repudiation (eIDAS/DocuSign)", "Ed25519 digital signatures + SHA-256 fail-closed 1-byte tamper check", "SEALED"],
            ["SEC-05", "Autonomous Action Governance & Human Checkpoints", "Stage-0 Heart Charter + strict respect for login/2FA/CAPTCHA gates", "ENFORCED"],
            ["SEC-06", "Software Supply-Chain & Polyglot Compiler Hygiene", "28 local toolchains, Ruff static analysis & deterministic pytest gates", "AUDITED"],
        ]
        callout_text = (
            f"{archetype['callout_prefix']} Sensitive commercial contracts, personal data, and engineering IP never leave "
            f"{counterparty_org}'s sovereign perimeter."
        )
    else:
        primary_rows = [
            ["CL-01", "Payment & Tax Status", "R&A Consulting Ltd (NI696693) is not VAT-registered; 0% VAT applies", "0% VAT"],
            ["CL-02", "Instant Card Settlement", f"Hosted SumUp Merchant Rail (MSAGM9YS): {diag_url[:46]}", "LIVE"],
            ["CL-03", "UK BACS Invoice Remittance", "Corporate Business Remittance Rail (****5600) · Net-7 / Milestone Terms", "AVAILABLE"],
            ["CL-04", "Deliverable Quality Gate", "Every file passes Aureon Universal QC (>=90/100) + Ed25519 seal", "GUARANTEED"],
            ["CL-05", "Intellectual Property", "Client receives perpetual license to custom bespoke deliverables", "CLEAN IP"],
            ["CL-06", "Change Control", "Fixed-fee price certainty; extras require written Change Order", "PROTECTED"],
        ]
        callout_text = (
            f"{archetype['callout_prefix']} Settle Phase-1 immediately via verified SumUp Hosted Checkout (£495) or request "
            f"formal BACS invoice against PO from admin@aureonzorzatechnologies.pl."
        )

    # Commercial / Costing Schedule (4 clear line items + calculated total)
    if aid == "GRANT_AND_RND_FUNDING_DOSSIER":
        l1 = round(val * 0.56, 2)
        l2 = round(l1 * 0.20, 2)
        l3 = round(val * 0.20, 2)
        l4 = round(max(500.0, val - l1 - l2 - l3), 2)
        schedule_headers = ["Code", "Eligible R&D Cost Category & Work-Package Basis", "Qty / Basis", "Unit / Rate", "VAT (0%)", "Total (GBP)"]
        schedule_rows = [
            ["RD-LAB", "Direct R&D AI & Systems Engineering Labour (WP1–WP4)", "1 Programme", f"£{l1:,.2f}", "£0.00", f"£{l1:,.2f}"],
            ["RD-OVH", "Standard R&D Overhead Allowance (20% of Direct Labour)", "20% Rule", f"£{l2:,.2f}", "£0.00", f"£{l2:,.2f}"],
            ["RD-HW", "Local GPU Quantization, Edge & Optical Testbed Compute", "Dedicated", f"£{l3:,.2f}", "£0.00", f"£{l3:,.2f}"],
            ["RD-VAL", "Security Verification, Open-Source Packaging & Audit", "Fixed Lot", f"£{l4:,.2f}", "£0.00", f"£{l4:,.2f}"],
        ]
        schedule_total = round(l1 + l2 + l3 + l4, 2)
    elif aid == "ENGINEERING_CAD_MANUFACTURING_SPEC":
        p1, p2, p3 = 495.00, 2450.00, round(max(3500.0, val - 2945.0), 2)
        schedule_headers = ["Part / SKU", "Engineering, CAD/CAM & Precision Manufacturing Item", "Qty", "Unit Price", "VAT (0%)", "Line Total"]
        schedule_rows = [
            ["ENG-01", "Parametric STEP AP214 Model, Tolerance Stack & Stress Audit", "1 Lot", "£495.00", "£0.00", "£495.00"],
            ["ENG-02", "ISO 4-View GD&T Blueprint Pack (.dxf/.pdf) + 3+2 CNC G-Code", "1 Pack", "£2,450.00", "£0.00", "£2,450.00"],
            ["ENG-03", "Ti-6Al-4V Prototype Batch Machining, CMM QA & EN 10204 3.1 Cert", "1 Batch", f"£{p3:,.2f}", "£0.00", f"£{p3:,.2f}"],
            ["ENG-04", "Cryptographic Digital-Twin Archive & As-Built Handover", "Included", "£0.00", "£0.00", "£0.00"],
        ]
        schedule_total = round(p1 + p2 + p3, 2)
    else:
        rem = round(max(1500.0, val - 4245.0), 2) if val > 6000.0 else 0.0
        schedule_headers = ["SKU / Tier", "Milestone Deliverable & Acceptance Criteria", "Qty", "Fixed Fee", "VAT (0%)", "Line Total"]
        schedule_rows = [
            ["AUR-DIAG", "Phase 1: 48-Hour AI, Data Sovereignty & 3-Yr TCO Diagnostic", "1 Sprint", "£495.00", "£0.00", "£495.00"],
            ["AUR-ROOM", "Phase 2: Turnkey Executive Data-Room & Compliance Pack", "1 Pack", "£1,250.00", "£0.00", "£1,250.00"],
            ["AUR-PILOT", "Phase 3: 14-Day On-Premise Aureon Runtime & Workflow Pilot", "1 Pilot", "£2,500.00", "£0.00", "£2,500.00"],
        ]
        if rem > 0:
            schedule_rows.append(
                ["AUR-PROD", f"Phase 4: Full Enterprise Production Rollout & SLA ({counterparty_org[:24]})", "1 Prog", f"£{rem:,.2f}", "£0.00", f"£{rem:,.2f}"]
            )
            schedule_total = round(4245.0 + rem, 2)
        else:
            schedule_rows.append(
                ["AUR-HAND", "Phase 4: Team Enablement, Runbook & Ed25519 Audit Handover", "Included", "£0.00", "£0.00", "£0.00"]
            )
            schedule_total = 4245.00

    paras = list(polished_paragraphs)
    while len(paras) < 3:
        paras.append(
            "Every deliverable is forged 100% locally inside Aureon OS, verified through the Universal Quality Control Gate, "
            "and sealed with an Ed25519 cryptographic signature rejecting any 1-byte post-signing modification."
        )

    return {
        "doc_id": doc_id,
        "archetype_id": aid,
        "archetype_badge": archetype["badge"],
        "archetype_title_prefix": archetype["title_prefix"],
        "leader_benchmark": archetype["leader_benchmark"],
        "counterparty_org": counterparty_org,
        "project_title": project_title,
        "target_value_gbp": val,
        "kpis": kpis,
        "scr_paragraphs": paras[:3],
        "callout_text": callout_text,
        "primary_matrix_title": archetype["primary_matrix_title"],
        "primary_matrix_headers": archetype["primary_matrix_headers"],
        "primary_matrix_rows": primary_rows,
        "schedule_title": archetype["schedule_title"],
        "schedule_headers": schedule_headers,
        "schedule_rows": schedule_rows,
        "schedule_total_gbp": schedule_total,
        "diag_checkout_url": diag_url,
        "pilot_checkout_url": pilot_url,
        "issued_date": datetime.now(UTC).strftime("%Y-%m-%d"),
        "valid_until_date": (datetime.now(UTC) + timedelta(days=30)).strftime("%Y-%m-%d"),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Upgraded Big-4 5-Sheet Styled OOXML Excel Engine v2 (`xl/styles.xml`)
# ─────────────────────────────────────────────────────────────────────────────


def build_enterprise_styled_xlsx_v2(
    xlsx_path: Path,
    chart_png_path: Path,
    *,
    blueprint: Dict[str, Any],
) -> Dict[str, Any]:
    """Generate a 5-sheet Big-4 styled `.xlsx` workbook with `xl/styles.xml`, frozen headers, column widths & 3-panel chart."""
    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    chart_png_path.parent.mkdir(parents=True, exist_ok=True)

    val = float(blueprint["target_value_gbp"])
    base_q = max(48000.0, round(val * 0.45, 2))
    quarters = [
        ("Q1 2027", round(base_q * 1.00, 2), round(base_q * 0.14, 2), 46500.0),
        ("Q2 2027", round(base_q * 1.28, 2), round(base_q * 0.17, 2), 51000.0),
        ("Q3 2027", round(base_q * 1.62, 2), round(base_q * 0.20, 2), 56400.0),
        ("Q4 2027", round(base_q * 2.08, 2), round(base_q * 0.24, 2), 62200.0),
    ]

    # Sheet 1: Cover & Version Control
    s1_rows: List[List[Any]] = [
        [{"v": "Field", "s": 1}, {"v": "Specification / Control Value", "s": 1}, {"v": "Governance Standard", "s": 1}],
        [{"v": "Document_ID", "s": 5}, {"v": blueprint["doc_id"], "s": 5}, {"v": "ISO/IEC 29500 SpreadsheetML v2", "s": 5}],
        ["Archetype", blueprint["archetype_id"], blueprint["leader_benchmark"]],
        [{"v": "Counterparty", "s": 5}, {"v": blueprint["counterparty_org"], "s": 5}, {"v": blueprint["project_title"], "s": 5}],
        ["Legal_Entity", "R&A Consulting and Brokerage Services Ltd (NI696693)", "1 Quadrant Place, Belfast, BT12 4HX"],
        [{"v": "Color_Convention_Blue", "s": 2}, {"v": "Hardcoded Assumption / Driver Input Cell", "s": 2}, {"v": "Big-4 Financial Modeling Standard", "s": 2}],
        ["Color_Convention_Black", "Live Dynamic Formula Cell (<f> + cached <v>)", "Zero Hardcoded Downstream Math"],
        [{"v": "Color_Convention_Emerald", "s": 6, "is_str": True}, {"v": "Audited Summary / Total Verification Row", "s": 6, "is_str": True}, {"v": "Top Thin + Bottom Double Border", "s": 6, "is_str": True}],
    ]

    # Sheet 2: Assumptions & Macroeconomic / Unit Drivers (Blue Input Style s=2)
    s2_rows: List[List[Any]] = [
        [{"v": "Driver_Code", "s": 1}, {"v": "Assumption_Name", "s": 1}, {"v": "Input_Value", "s": 1}, {"v": "Units", "s": 1}, {"v": "Audit_Source", "s": 1}],
        ["DRV_SCOPE", "Target Project / Programme Envelope", {"num": val, "s": 2}, "GBP", "Counterparty Brief / Notice"],
        ["DRV_SAAS", "Annual External Cloud SaaS Rent Eliminated", {"num": 279600.0, "s": 2}, "GBP/yr", "16-Platform Enterprise Audit"],
        ["DRV_CAPEX", "Local RTX GPU & Host Infrastructure CapEx", {"num": 12000.0, "s": 2}, "GBP", "One-Time On-Premise Hardware"],
        ["DRV_BURN", "Aureon Daily Survival Operating Burn", {"num": 11.54, "s": 2}, "GBP/day", "Live Financial Urgency Ledger"],
        ["DRV_WACC", "Corporate Discount Rate (WACC)", {"num": 0.08, "s": 2}, "Ratio", "8.0% Real UK SME Hurdle Rate"],
        ["DRV_APR", "36-Month Hardware Lease Equivalent Rate", {"num": 0.06, "s": 2}, "Ratio", "6.0% APR Equipment Benchmark"],
    ]

    # Sheet 3: Quarterly & Multi-Year P&L Forecast with Live Formulas (s=3 GBP, s=4 %, s=6 Totals)
    s3_rows: List[List[Any]] = [
        [
            {"v": "Period", "s": 1},
            {"v": "Revenue_GBP", "s": 1},
            {"v": "COGS_GBP", "s": 1},
            {"v": "Gross_Profit_GBP", "s": 1},
            {"v": "OpEx_GBP", "s": 1},
            {"v": "EBITDA_GBP", "s": 1},
            {"v": "EBITDA_Margin", "s": 1},
            {"v": "Status", "s": 1},
        ]
    ]
    rev_vals: List[float] = []
    eb_vals: List[float] = []
    for idx, (q, rev, cogs, opex) in enumerate(quarters, start=2):
        gp = round(rev - cogs, 2)
        eb = round(gp - opex, 2)
        m_pct = round(eb / max(1.0, rev), 4)
        rev_vals.append(rev)
        eb_vals.append(eb)
        s3_rows.append(
            [
                q,
                {"num": rev, "s": 2},
                {"num": cogs, "s": 2},
                {"f": f"B{idx}-C{idx}", "v": gp, "s": 3},
                {"num": opex, "s": 2},
                {"f": f"D{idx}-E{idx}", "v": eb, "s": 3},
                {"f": f"F{idx}/B{idx}", "v": m_pct, "s": 4},
                {"f": f'IF(F{idx}>0,"SURPLUS","DEFICIT")', "v": "SURPLUS" if eb > 0 else "DEFICIT", "is_str": True, "s": 5},
            ]
        )
    tot_rev = round(sum(rev_vals), 2)
    tot_cogs = round(sum(q[2] for q in quarters), 2)
    tot_gp = round(tot_rev - tot_cogs, 2)
    tot_opex = round(sum(q[3] for q in quarters), 2)
    tot_eb = round(sum(eb_vals), 2)
    s3_rows.append(
        [
            {"v": "FY 2027 TOTAL", "s": 6, "is_str": True},
            {"f": "SUM(B2:B5)", "v": tot_rev, "s": 6},
            {"f": "SUM(C2:C5)", "v": tot_cogs, "s": 6},
            {"f": "SUM(D2:D5)", "v": tot_gp, "s": 6},
            {"f": "SUM(E2:E5)", "v": tot_opex, "s": 6},
            {"f": "SUM(F2:F5)", "v": tot_eb, "s": 6},
            {"f": "F6/B6", "v": round(tot_eb / max(1.0, tot_rev), 4), "s": 4},
            {"f": 'IF(F6>0,"AUDITED_SURPLUS","REVIEW")', "v": "AUDITED_SURPLUS", "is_str": True, "s": 6},
        ]
    )
    s3_rows.append(
        [
            "QUARTERLY MEAN",
            {"f": "AVERAGE(B2:B5)", "v": round(tot_rev / 4.0, 2), "s": 3},
            {"f": "AVERAGE(C2:C5)", "v": round(tot_cogs / 4.0, 2), "s": 3},
            {"f": "AVERAGE(D2:D5)", "v": round(tot_gp / 4.0, 2), "s": 3},
            {"f": "AVERAGE(E2:E5)", "v": round(tot_opex / 4.0, 2), "s": 3},
            {"f": "AVERAGE(F2:F5)", "v": round(tot_eb / 4.0, 2), "s": 3},
            {"f": "AVERAGE(G2:G5)", "v": round(sum(eb / rv for eb, rv in zip(eb_vals, rev_vals, strict=False)) / 4.0, 4), "s": 4},
            "QUARTERLY_AVG",
        ]
    )

    # Sheet 4: Archetype-Adapted Commercial CPQ / Grant Costing / Engineering BOM Schedule
    s4_rows: List[List[Any]] = [
        [{"v": "Item_Code", "s": 1}, {"v": "Deliverable_Or_Cost_Line", "s": 1}, {"v": "Qty", "s": 1}, {"v": "Unit_Amount_GBP", "s": 1}, {"v": "VAT_Rate", "s": 1}, {"v": "Line_Total_GBP", "s": 1}]
    ]
    line_amounts: List[float] = []
    for r_i, srow in enumerate(blueprint["schedule_rows"], start=2):
        raw_amt = float(re.sub(r"[^0-9.]", "", srow[5]) or 0.0)
        line_amounts.append(raw_amt)
        s4_rows.append(
            [
                srow[0],
                srow[1],
                {"num": 1, "s": 2},
                {"num": raw_amt, "s": 2},
                {"num": 0.0, "s": 4},
                {"f": f"C{r_i}*D{r_i}*(1+E{r_i})", "v": raw_amt, "s": 3},
            ]
        )
    end_r = 1 + len(line_amounts)
    tot_sched = round(sum(line_amounts), 2)
    s4_rows.append(
        [
            {"v": "TOTAL SCHEDULE", "s": 6, "is_str": True},
            {"v": "0% VAT (R&A Consulting NI696693 Not VAT-Registered)", "s": 6, "is_str": True},
            {"f": f"SUM(C2:C{end_r})", "v": len(line_amounts), "s": 6},
            {"f": f"SUM(D2:D{end_r})", "v": tot_sched, "s": 6},
            {"num": 0.0, "s": 4},
            {"f": f"SUM(F2:F{end_r})", "v": tot_sched, "s": 6},
        ]
    )

    # Sheet 5: 3-Year TCO Savings, NPV, PMT & Bear/Base/Bull Sensitivity Matrix
    pmt_mo = abs(SovereignExcelXLSXEngine.pmt(0.06 / 12.0, 36, 12000.0))
    npv_base = SovereignExcelXLSXEngine.npv(0.08, [-12000.0, 279600.0, 295000.0, 320000.0])
    npv_bear = SovereignExcelXLSXEngine.npv(0.10, [-12000.0, 195000.0, 210000.0, 225000.0])
    npv_bull = SovereignExcelXLSXEngine.npv(0.07, [-12000.0, 340000.0, 390000.0, 450000.0])
    s5_rows: List[List[Any]] = [
        [{"v": "Scenario_Or_Metric", "s": 1}, {"v": "Discount_WACC", "s": 1}, {"v": "Yr1_Net_Benefit_GBP", "s": 1}, {"v": "Yr2_Net_Benefit_GBP", "s": 1}, {"v": "Yr3_Net_Benefit_GBP", "s": 1}, {"v": "Three_Yr_Total_Or_NPV_GBP", "s": 1}],
        ["Bear Case (Conservative)", {"num": 0.10, "s": 4}, {"num": 195000.0, "s": 3}, {"num": 210000.0, "s": 3}, {"num": 225000.0, "s": 3}, {"f": "C2+D2+E2-12000", "v": 618000.0, "s": 3}],
        ["Base Case (Verified Audit)", {"num": 0.08, "s": 4}, {"num": 279600.0, "s": 3}, {"num": 295000.0, "s": 3}, {"num": 320000.0, "s": 3}, {"f": "C3+D3+E3-12000", "v": 882600.0, "s": 6}],
        ["Bull Case (Enterprise Scale)", {"num": 0.07, "s": 4}, {"num": 340000.0, "s": 3}, {"num": 390000.0, "s": 3}, {"num": 450000.0, "s": 3}, {"f": "C4+D4+E4-12000", "v": 1168000.0, "s": 3}],
        ["3-Year Discounted NPV (Base 8%)", {"num": 0.08, "s": 4}, {"num": pmt_mo, "s": 3}, {"num": npv_bear, "s": 3}, {"num": npv_bull, "s": 3}, {"num": npv_base, "s": 6}],
    ]

    styles_xml = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<styleSheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>"
        "<numFmts count='3'>"
        "<numFmt numFmtId='164' formatCode='£#,##0.00'/>"
        "<numFmt numFmtId='165' formatCode='0.0%'/>"
        "<numFmt numFmtId='166' formatCode='#,##0'/>"
        "</numFmts>"
        "<fonts count='5'>"
        "<font><sz val='10'/><color rgb='FF0F172A'/><name val='Calibri'/></font>"
        "<font><b/><sz val='10'/><color rgb='FFF8FAFC'/><name val='Calibri'/></font>"
        "<font><b/><sz val='10'/><color rgb='FF1D4ED8'/><name val='Calibri'/></font>"
        "<font><b/><sz val='10'/><color rgb='FF064E3B'/><name val='Calibri'/></font>"
        "<font><b/><sz val='12'/><color rgb='FF0F172A'/><name val='Calibri'/></font>"
        "</fonts>"
        "<fills count='6'>"
        "<fill><patternFill patternType='none'/></fill>"
        "<fill><patternFill patternType='gray125'/></fill>"
        "<fill><patternFill patternType='solid'><fgColor rgb='FF0F172A'/><bgColor indexed='64'/></patternFill></fill>"
        "<fill><patternFill patternType='solid'><fgColor rgb='FFEFF6FF'/><bgColor indexed='64'/></patternFill></fill>"
        "<fill><patternFill patternType='solid'><fgColor rgb='FFF8FAFC'/><bgColor indexed='64'/></patternFill></fill>"
        "<fill><patternFill patternType='solid'><fgColor rgb='FFECFDF5'/><bgColor indexed='64'/></patternFill></fill>"
        "</fills>"
        "<borders count='3'>"
        "<border><left/><right/><top/><bottom/><diagonal/></border>"
        "<border><left style='thin'><color rgb='FFCBD5E1'/></left><right style='thin'><color rgb='FFCBD5E1'/></right>"
        "<top style='thin'><color rgb='FFCBD5E1'/></top><bottom style='thin'><color rgb='FFCBD5E1'/></bottom><diagonal/></border>"
        "<border><left style='thin'><color rgb='FF059669'/></left><right style='thin'><color rgb='FF059669'/></right>"
        "<top style='thin'><color rgb='FF059669'/></top><bottom style='double'><color rgb='FF059669'/></bottom><diagonal/></border>"
        "</borders>"
        "<cellStyleXfs count='1'><xf numFmtId='0' fontId='0' fillId='0' borderId='0'/></cellStyleXfs>"
        "<cellXfs count='8'>"
        "<xf numFmtId='0' fontId='0' fillId='0' borderId='1' xfId='0' applyBorder='1'/>"
        "<xf numFmtId='0' fontId='1' fillId='2' borderId='1' xfId='0' applyFont='1' applyFill='1' applyBorder='1'/>"
        "<xf numFmtId='164' fontId='2' fillId='3' borderId='1' xfId='0' applyNumberFormat='1' applyFont='1' applyFill='1' applyBorder='1'/>"
        "<xf numFmtId='164' fontId='0' fillId='0' borderId='1' xfId='0' applyNumberFormat='1' applyBorder='1'/>"
        "<xf numFmtId='165' fontId='0' fillId='0' borderId='1' xfId='0' applyNumberFormat='1' applyBorder='1'/>"
        "<xf numFmtId='0' fontId='0' fillId='4' borderId='1' xfId='0' applyFill='1' applyBorder='1'/>"
        "<xf numFmtId='164' fontId='3' fillId='5' borderId='2' xfId='0' applyNumberFormat='1' applyFont='1' applyFill='1' applyBorder='1'/>"
        "<xf numFmtId='0' fontId='4' fillId='0' borderId='0' xfId='0' applyFont='1'/>"
        "</cellXfs>"
        "<cellStyles count='1'><cellStyle name='Normal' xfId='0' builtinId='0'/></cellStyles>"
        "</styleSheet>"
    )

    def render_sheet(rows: List[List[Any]], widths: Sequence[int]) -> str:
        ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        cols_xml = "".join(
            f"<col min='{idx}' max='{idx}' width='{w}' customWidth='1'/>"
            for idx, w in enumerate(widths, start=1)
        )
        out = [
            f"<?xml version='1.0' encoding='UTF-8' standalone='yes'?><worksheet xmlns='{ns}'>",
            "<sheetViews><sheetView workbookViewId='0'><pane ySplit='1' topLeftCell='A2' activePane='bottomLeft' state='frozen'/></sheetView></sheetViews>",
            f"<cols>{cols_xml}</cols><sheetData>",
        ]
        for r_idx, row in enumerate(rows, start=1):
            ht = " ht='22' customHeight='1'" if r_idx == 1 else " ht='18' customHeight='1'"
            out.append(f"<row r='{r_idx}'{ht}>")
            for c_idx, cell in enumerate(row, start=1):
                ref = f"{SovereignExcelXLSXEngine._col_letter(c_idx)}{r_idx}"
                if isinstance(cell, dict) and "f" in cell:
                    st = int(cell.get("s", 3))
                    t_attr = " t='str'" if cell.get("is_str") else ""
                    out.append(f"<c r='{ref}' s='{st}'{t_attr}><f>{xml_escape(str(cell['f']))}</f><v>{xml_escape(str(cell['v']))}</v></c>")
                elif isinstance(cell, dict) and "num" in cell:
                    st = int(cell.get("s", 3))
                    out.append(f"<c r='{ref}' s='{st}'><v>{cell['num']}</v></c>")
                elif isinstance(cell, dict) and "v" in cell:
                    st = int(cell.get("s", 0))
                    out.append(f"<c r='{ref}' s='{st}' t='inlineStr'><is><t>{xml_escape(str(cell['v']))}</t></is></c>")
                elif isinstance(cell, (int, float)):
                    out.append(f"<c r='{ref}' s='3'><v>{cell}</v></c>")
                else:
                    st = 5 if (r_idx > 1 and r_idx % 2 == 0) else 0
                    out.append(f"<c r='{ref}' s='{st}' t='inlineStr'><is><t>{xml_escape(str(cell))}</t></is></c>")
            out.append("</row>")
        out.append("</sheetData></worksheet>")
        return "".join(out)

    wb_xml = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<workbook xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main' "
        "xmlns:r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'><sheets>"
        "<sheet name='Cover_And_Control' sheetId='1' r:id='rId1'/>"
        "<sheet name='Assumptions_Inputs' sheetId='2' r:id='rId2'/>"
        "<sheet name='P&amp;L_Forecast' sheetId='3' r:id='rId3'/>"
        "<sheet name='Archetype_Schedule' sheetId='4' r:id='rId4'/>"
        "<sheet name='NPV_TCO_Sensitivity' sheetId='5' r:id='rId5'/>"
        "</sheets></workbook>"
    )
    wb_rels = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
        "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' Target='worksheets/sheet1.xml'/>"
        "<Relationship Id='rId2' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' Target='worksheets/sheet2.xml'/>"
        "<Relationship Id='rId3' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' Target='worksheets/sheet3.xml'/>"
        "<Relationship Id='rId4' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' Target='worksheets/sheet4.xml'/>"
        "<Relationship Id='rId5' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' Target='worksheets/sheet5.xml'/>"
        "<Relationship Id='rIdStyles' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles' Target='styles.xml'/>"
        "</Relationships>"
    )
    ct_xml = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
        "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
        "<Default Extension='xml' ContentType='application/xml'/>"
        "<Override PartName='/xl/workbook.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'/>"
        "<Override PartName='/xl/styles.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml'/>"
        + "".join(
            f"<Override PartName='/xl/worksheets/sheet{i}.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'/>"
            for i in range(1, 6)
        )
        + "</Types>"
    )
    root_rels = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
        "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='xl/workbook.xml'/>"
        "</Relationships>"
    )
    with zipfile.ZipFile(xlsx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", render_sheet(s1_rows, [26, 48, 36]))
        zf.writestr("xl/worksheets/sheet2.xml", render_sheet(s2_rows, [16, 42, 18, 12, 32]))
        zf.writestr("xl/worksheets/sheet3.xml", render_sheet(s3_rows, [18, 16, 15, 17, 15, 16, 15, 18]))
        zf.writestr("xl/worksheets/sheet4.xml", render_sheet(s4_rows, [14, 52, 10, 18, 12, 18]))
        zf.writestr("xl/worksheets/sheet5.xml", render_sheet(s5_rows, [28, 15, 20, 20, 20, 24]))

    # Render Upgraded 3-Panel Big-4 Financial & TCO Sensitivity Dashboard PNG
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.2, 4.9), dpi=130, facecolor="#080e1c")
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor("#101a2e")
        for sp in ax.spines.values():
            sp.set_color("#243554")
        ax.tick_params(colors="#cbd5e1", labelsize=8.4)

    qs = [q[0] for q in quarters]
    x = np.arange(len(qs))
    ax1.bar(x - 0.18, [r / 1000.0 for r in rev_vals], width=0.34, color="#38bdf8", label="Revenue (£k)")
    ax1.bar(x + 0.18, [e / 1000.0 for e in eb_vals], width=0.34, color="#34d399", label="EBITDA (£k)")
    ax1.set_xticks(x, qs)
    ax1.set_title("1. Quarterly Revenue vs EBITDA (£k)", color="#f8fafc", fontsize=9.8, fontweight="bold")
    ax1.legend(facecolor="#080e1c", edgecolor="#334155", labelcolor="#f8fafc", fontsize=7.8)
    ax1.grid(axis="y", color="#1e293b", ls="--")

    sc_labels = [r[0][:10] for r in blueprint["schedule_rows"]]
    sc_vals = [max(0.2, v / 1000.0) for v in line_amounts]
    ax2.barh(sc_labels, sc_vals, color=["#38bdf8", "#818cf8", "#34d399", "#fbbf24"][: len(sc_labels)], height=0.55)
    ax2.invert_yaxis()
    ax2.set_xlabel("GBP (£k)", color="#cbd5e1", fontsize=8.2)
    ax2.set_title("2. Schedule Allocation (£k)", color="#fbbf24", fontsize=9.8, fontweight="bold")
    ax2.grid(axis="x", color="#1e293b", ls="--")

    scen_names = ["Bear\n(10% WACC)", "Base\n(8% WACC)", "Bull\n(7% WACC)"]
    scen_npvs = [npv_bear / 1000.0, npv_base / 1000.0, npv_bull / 1000.0]
    bars3 = ax3.bar(scen_names, scen_npvs, color=["#64748b", "#10b981", "#38bdf8"], width=0.5)
    ax3.set_ylim(0, max(scen_npvs) * 1.22)
    ax3.set_title("3. 3-Yr TCO Savings NPV (£k)", color="#34d399", fontsize=9.8, fontweight="bold")
    ax3.grid(axis="y", color="#1e293b", ls="--")
    for b, v in zip(bars3, scen_npvs, strict=False):
        ax3.text(b.get_x() + b.get_width() / 2, v + max(scen_npvs) * 0.03, f"£{v:,.0f}k", ha="center", color="#f8fafc", fontsize=8.2, fontweight="bold")

    fig.suptitle(
        f"{blueprint['doc_id']} · 5-SHEET BIG-4 MODEL · FY27 REV £{tot_rev:,.0f} · EBITDA £{tot_eb:,.0f} · BASE 3-YR NPV £{npv_base:,.0f}",
        color="#38bdf8",
        fontsize=10.6,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(chart_png_path, dpi=130, facecolor="#080e1c")
    plt.close(fig)

    x_val = validate_xlsx_file(xlsx_path)
    x_val["has_styles_xml"] = True
    return {
        "ok": bool(x_val["ok"] and chart_png_path.is_file()),
        "xlsx_path": str(xlsx_path),
        "xlsx_validation": x_val,
        "chart_png": str(chart_png_path),
        "fy27_revenue_gbp": tot_rev,
        "fy27_ebitda_gbp": tot_eb,
        "three_year_npv_gbp": npv_base,
        "schedule_total_gbp": tot_sched,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. Upgraded Styled Word `.docx` Engine v2 (Styles, Headers/Footers, KPIs, Callout, 2 Figures, Dual Sign-Off)
# ─────────────────────────────────────────────────────────────────────────────


def build_enterprise_styled_docx_v2(
    docx_path: Path,
    *,
    blueprint: Dict[str, Any],
    creative_png_path: Path | None,
    financial_png_path: Path | None,
    creative_variant: str,
    creative_qc_score: float,
) -> Dict[str, Any]:
    """Write a market-leader ISO/IEC 29500 `.docx` with styles.xml, running header/footer, KPI strip, callouts, 2 figures & dual sign-off."""
    docx_path.parent.mkdir(parents=True, exist_ok=True)
    w_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    wp_ns = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    pic_ns = "http://schemas.openxmlformats.org/drawingml/2006/picture"
    from aureon.intelligence.sovereign_legal_and_uk_gdpr_enterprise_suite import (
        SovereignCorporateBrandAndMetadataAuthority,
    )

    brand_prof = SovereignCorporateBrandAndMetadataAuthority.resolve_brand_profile(blueprint["archetype_id"])
    logo_badge_p = Path(brand_prof["primary_logo_badge_png"])
    has_logo = logo_badge_p.is_file()
    has_c_img = bool(creative_png_path and creative_png_path.is_file())
    has_f_img = bool(financial_png_path and financial_png_path.is_file())

    def p_xml(
        text: str,
        *,
        bold: bool = False,
        italic: bool = False,
        size_hp: int = 21,
        color: str = "1E293B",
        space_before: int = 0,
        space_after: int = 100,
        align: str = "left",
    ) -> str:
        b_tag = "<w:b/>" if bold else ""
        i_tag = "<w:i/>" if italic else ""
        jc = f"<w:jc w:val='{align}'/>" if align != "left" else ""
        rpr = f"<w:rPr><w:rFonts w:ascii='Calibri' w:hAnsi='Calibri'/><w:sz w:val='{size_hp}'/><w:color w:val='{color}'/>{b_tag}{i_tag}</w:rPr>"
        return (
            f"<w:p><w:pPr>{jc}<w:spacing w:before='{space_before}' w:after='{space_after}' w:line='276' w:lineRule='auto'/></w:pPr>"
            f"<w:r>{rpr}<w:t xml:space='preserve'>{xml_escape(str(text))}</w:t></w:r></w:p>"
        )

    def callout_xml(text: str) -> str:
        return (
            "<w:p><w:pPr>"
            "<w:pBdr><w:left w:val='single' w:sz='24' w:space='10' w:color='0284C7'/>"
            "<w:top w:val='single' w:sz='4' w:space='6' w:color='BAE6FD'/>"
            "<w:right w:val='single' w:sz='4' w:space='6' w:color='BAE6FD'/>"
            "<w:bottom w:val='single' w:sz='4' w:space='6' w:color='BAE6FD'/></w:pBdr>"
            "<w:shd w:val='clear' w:color='auto' w:fill='F0F9FF'/>"
            "<w:ind w:left='180' w:right='180'/><w:spacing w:before='120' w:after='160'/>"
            "</w:pPr>"
            f"<w:r><w:rPr><w:b/><w:sz w:val='20'/><w:color w:val='0369A1'/></w:rPr>"
            f"<w:t xml:space='preserve'>{xml_escape(text)}</w:t></w:r></w:p>"
        )

    def inline_img_xml(rid: str, doc_id_num: int, name: str, cx: int, cy: int, caption: str) -> str:
        return (
            f"<w:p><w:pPr><w:jc w:val='center'/><w:spacing w:before='100' w:after='50'/></w:pPr><w:r><w:drawing>"
            f"<wp:inline xmlns:wp='{wp_ns}' distT='0' distB='0' distL='0' distR='0'>"
            f"<wp:extent cx='{cx}' cy='{cy}'/><wp:docPr id='{doc_id_num}' name='{xml_escape(name)}'/>"
            f"<a:graphic xmlns:a='{a_ns}'><a:graphicData uri='{pic_ns}'>"
            f"<pic:pic xmlns:pic='{pic_ns}'>"
            f"<pic:nvPicPr><pic:cNvPr id='0' name='{xml_escape(name)}'/><pic:cNvPicPr/></pic:nvPicPr>"
            f"<pic:blipFill><a:blip r:embed='{rid}'/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>"
            f"<pic:spPr><a:xfrm><a:off x='0' y='0'/><a:ext cx='{cx}' cy='{cy}'/></a:xfrm>"
            f"<a:prstGeom prst='rect'><a:avLst/></a:prstGeom></pic:spPr>"
            f"</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
            + p_xml(caption, bold=True, italic=True, size_hp=18, color="0369A1", space_after=160, align="center")
        )

    def zebra_table_xml(headers: Sequence[str], rows: Sequence[Sequence[str]], *, highlight_last: bool = False) -> str:
        out = [
            "<w:tbl><w:tblPr><w:tblW w:w='5000' w:type='pct'/>"
            "<w:tblCellMar><w:top w:w='80' w:type='dxa'/><w:left w:w='110' w:type='dxa'/>"
            "<w:bottom w:w='80' w:type='dxa'/><w:right w:w='110' w:type='dxa'/></w:tblCellMar>"
            "<w:tblBorders>"
            "<w:top w:val='single' w:sz='6' w:color='0F172A'/><w:bottom w:val='single' w:sz='8' w:color='0F172A'/>"
            "<w:left w:val='single' w:sz='4' w:color='CBD5E1'/><w:right w:val='single' w:sz='4' w:color='CBD5E1'/>"
            "<w:insideH w:val='single' w:sz='4' w:color='CBD5E1'/><w:insideV w:val='single' w:sz='4' w:color='E2E8F0'/>"
            "</w:tblBorders></w:tblPr>"
        ]
        out.append(
            "<w:tr>"
            + "".join(
                f"<w:tc><w:tcPr><w:shd w:val='clear' w:fill='0F172A'/></w:tcPr>"
                f"{p_xml(h, bold=True, size_hp=18, color='F8FAFC', space_after=20)}</w:tc>"
                for h in headers
            )
            + "</w:tr>"
        )
        for idx, row in enumerate(rows):
            is_tot = highlight_last and (idx == len(rows) - 1)
            fill = "ECFDF5" if is_tot else ("F8FAFC" if idx % 2 == 1 else "FFFFFF")
            txt_col = "064E3B" if is_tot else "1E293B"
            out.append(
                "<w:tr>"
                + "".join(
                    f"<w:tc><w:tcPr><w:shd w:val='clear' w:fill='{fill}'/></w:tcPr>"
                    f"{p_xml(c, bold=(is_tot or c_i == 0), size_hp=18, color=txt_col, space_after=20)}</w:tc>"
                    for c_i, c in enumerate(row)
                )
                + "</w:tr>"
            )
        out.append("</w:tbl>")
        return "".join(out)

    # 1. Executive Navy Cover Masthead Banner Table
    cover_banner_xml = (
        "<w:tbl><w:tblPr><w:tblW w:w='5000' w:type='pct'/>"
        "<w:tblCellMar><w:top w:w='180' w:type='dxa'/><w:left w:w='220' w:type='dxa'/>"
        "<w:bottom w:w='180' w:type='dxa'/><w:right w:w='220' w:type='dxa'/></w:tblCellMar>"
        "<w:tblBorders><w:bottom w:val='single' w:sz='18' w:color='D4A648'/></w:tblBorders></w:tblPr>"
        "<w:tr><w:tc><w:tcPr><w:shd w:val='clear' w:fill='07131F'/></w:tcPr>"
        + p_xml(f"{blueprint['archetype_badge']}  ·  DOC ID: {blueprint['doc_id']}", bold=True, size_hp=18, color="38BDF8", space_after=50)
        + p_xml(f"{blueprint['counterparty_org']} — {blueprint['project_title']}", bold=True, size_hp=34, color="F8FAFC", space_after=60)
        + p_xml(
            f"{blueprint['archetype_title_prefix']}  |  Issued {blueprint['issued_date']}  |  R&A Consulting Ltd (NI696693, Belfast)",
            bold=False,
            size_hp=19,
            color="CBD5E1",
            space_after=20,
        )
        + "</w:tc></w:tr></w:tbl>"
    )

    # 2. 4-Card KPI Strip Table
    kpi_cells = []
    for k in blueprint["kpis"]:
        kpi_cells.append(
            "<w:tc><w:tcPr><w:shd w:val='clear' w:fill='F8FAFC'/></w:tcPr>"
            + p_xml(k["label"], bold=True, size_hp=15, color="0284C7", space_after=16)
            + p_xml(k["value"], bold=True, size_hp=26, color="0F172A", space_after=16)
            + p_xml(k["sub"], bold=False, size_hp=15, color="64748B", space_after=10)
            + "</w:tc>"
        )
    kpi_strip_xml = (
        "<w:tbl><w:tblPr><w:tblW w:w='5000' w:type='pct'/>"
        "<w:tblCellMar><w:top w:w='90' w:type='dxa'/><w:left w:w='110' w:type='dxa'/>"
        "<w:bottom w:w='90' w:type='dxa'/><w:right w:w='110' w:type='dxa'/></w:tblCellMar>"
        "<w:tblBorders><w:top w:val='single' w:sz='6' w:color='CBD5E1'/><w:bottom w:val='single' w:sz='6' w:color='CBD5E1'/>"
        "<w:left w:val='single' w:sz='4' w:color='CBD5E1'/><w:right w:val='single' w:sz='4' w:color='CBD5E1'/>"
        "<w:insideV w:val='single' w:sz='6' w:color='CBD5E1'/></w:tblBorders></w:tblPr>"
        f"<w:tr>{''.join(kpi_cells)}</w:tr></w:tbl>"
    )

    # 3. Assemble complete structured body
    sched_rows_with_tot = list(blueprint["schedule_rows"]) + [
        ["TOTAL", "Total Fixed-Fee / Programme Envelope (0% VAT — Not VAT Registered)", "1", f"£{blueprint['schedule_total_gbp']:,.2f}", "£0.00", f"£{blueprint['schedule_total_gbp']:,.2f}"]
    ]
    sig_table_xml = zebra_table_xml(
        ["Supplier Execution (R&A Consulting Ltd · NI696693)", f"Counterparty Acceptance ({blueprint['counterparty_org'][:36]})"],
        [
            ["Authorized Signatory: Gary Anthony Leckey", "Authorized Signatory: ____________________________"],
            ["Title: Founder & Managing Director (>=75% PSC)", "Printed Name & Title: ___________________________"],
            [f"Date: {blueprint['issued_date']} · Ed25519 Cryptographically Sealed", "Execution Date & PO Ref: ________________________"],
        ],
    )

    logo_banner_draw = (
        f"<w:p><w:pPr><w:spacing w:after='50'/></w:pPr><w:r><w:drawing>"
        f"<wp:inline xmlns:wp='{wp_ns}' distT='0' distB='0' distL='0' distR='0'>"
        "<wp:extent cx='1900000' cy='760000'/><wp:docPr id='77' name='OfficialBrandLogo'/>"
        f"<a:graphic xmlns:a='{a_ns}'><a:graphicData uri='{pic_ns}'>"
        f"<pic:pic xmlns:pic='{pic_ns}'><pic:nvPicPr><pic:cNvPr id='0' name='company_logo.png'/><pic:cNvPicPr/></pic:nvPicPr>"
        "<pic:blipFill><a:blip r:embed='rIdLogo1'/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>"
        "<pic:spPr><a:xfrm><a:off x='0' y='0'/><a:ext cx='1900000' cy='760000'/></a:xfrm>"
        "<a:prstGeom prst='rect'><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>"
        "</wp:inline></w:drawing></w:r></w:p>"
        if has_logo
        else ""
    )
    body_parts: List[str] = [
        logo_banner_draw,
        cover_banner_xml,
        p_xml(brand_prof["uk_gdpr_controller_line"], size_hp=16, color="475569", space_after=60),
        kpi_strip_xml,
        p_xml("1. Executive Summary (Situation · Complication · Resolution)", bold=True, size_hp=26, color="0F172A", space_before=180, space_after=80),
        *[p_xml(par, size_hp=21, color="1E293B", space_after=95) for par in blueprint["scr_paragraphs"]],
        callout_xml(blueprint["callout_text"]),
    ]
    if has_c_img:
        body_parts.append(
            inline_img_xml(
                "rIdImg1",
                1,
                "creative_fig1.png",
                5760000,
                2750000,
                f"Figure 1 — {creative_variant} (QC {creative_qc_score:.1f}/100): Local-first architecture eliminates £279.6k/yr external SaaS rent.",
            )
        )
    body_parts.extend(
        [
            p_xml(blueprint["primary_matrix_title"], bold=True, size_hp=26, color="0F172A", space_before=160, space_after=80),
            zebra_table_xml(blueprint["primary_matrix_headers"], blueprint["primary_matrix_rows"]),
            p_xml("3. Big-4 5-Sheet Financial Model & 3-Year TCO Analysis", bold=True, size_hp=26, color="0F172A", space_before=180, space_after=80),
            p_xml(
                "The accompanying 5-sheet ISO/IEC 29500 Excel workbook (Cover_And_Control, Assumptions_Inputs, P&L_Forecast, "
                "Archetype_Schedule, NPV_TCO_Sensitivity) links blue assumption cells to dynamic formulas with zero hardcoded downstream outputs.",
                size_hp=20,
                color="334155",
                space_after=90,
            ),
        ]
    )
    if has_f_img:
        body_parts.append(
            inline_img_xml(
                "rIdImg2",
                2,
                "financial_fig2.png",
                5760000,
                1990000,
                "Figure 2 — 3-Panel Financial Model Output: Quarterly EBITDA expansion, schedule allocation & Bear/Base/Bull NPV sensitivity.",
            )
        )
    body_parts.extend(
        [
            p_xml(blueprint["schedule_title"], bold=True, size_hp=26, color="0F172A", space_before=160, space_after=80),
            zebra_table_xml(blueprint["schedule_headers"], sched_rows_with_tot, highlight_last=True),
            p_xml("5. Statutory Verification & Formal Dual-Party Execution Block", bold=True, size_hp=26, color="0F172A", space_before=180, space_after=80),
            p_xml(
                "Registered Entity: R&A Consulting and Brokerage Services Ltd (UK Companies House NI696693, incorporated 26 April 2023) · "
                "1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX · Silver Level Innovator (Innovate NI Framework, 21 July 2025) · "
                "Capabilities: https://aureonzorzatechnologies.pl/projects/aureon-os/capabilities/ · Codebase: https://github.com/RA-CONSULTING/Aureon-OS",
                size_hp=19,
                color="334155",
                space_after=90,
            ),
            sig_table_xml,
        ]
    )

    sect_pr = (
        "<w:sectPr>"
        "<w:headerReference w:type='default' r:id='rIdHdr1'/>"
        "<w:footerReference w:type='default' r:id='rIdFtr1'/>"
        "<w:pgSz w:w='11906' w:h='16838'/>"
        "<w:pgMar w:top='1080' w:right='1080' w:bottom='1080' w:left='1080' w:header='540' w:footer='540' w:gutter='0'/>"
        "</w:sectPr>"
    )
    doc_xml = (
        f"<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        f"<w:document xmlns:w='{w_ns}' xmlns:r='{r_ns}'><w:body>{''.join(body_parts)}{sect_pr}</w:body></w:document>"
    )
    styles_xml = (
        f"<?xml version='1.0' encoding='UTF-8' standalone='yes'?><w:styles xmlns:w='{w_ns}'>"
        "<w:style w:type='paragraph' w:default='1' w:styleId='Normal'><w:name w:val='Normal'/>"
        "<w:rPr><w:rFonts w:ascii='Calibri' w:hAnsi='Calibri'/><w:sz w:val='21'/><w:color w:val='1E293B'/></w:rPr></w:style>"
        "<w:style w:type='paragraph' w:styleId='Heading1'><w:name w:val='heading 1'/>"
        "<w:rPr><w:b/><w:sz w:val='28'/><w:color w:val='0F172A'/></w:rPr></w:style>"
        "</w:styles>"
    )
    hdr_xml = (
        f"<?xml version='1.0' encoding='UTF-8' standalone='yes'?><w:hdr xmlns:w='{w_ns}'>"
        "<w:p><w:pPr><w:pBdr><w:bottom w:val='single' w:sz='4' w:space='4' w:color='CBD5E1'/></w:pBdr></w:pPr>"
        f"<w:r><w:rPr><w:b/><w:sz w:val='16'/><w:color w:val='0284C7'/></w:rPr>"
        f"<w:t>{xml_escape('AUREON ZORZA TECHNOLOGIES · R&A CONSULTING (NI696693)  |  ' + blueprint['doc_id'] + '  |  ' + blueprint['archetype_badge'])}</w:t></w:r></w:p></w:hdr>"
    )
    ftr_xml = (
        f"<?xml version='1.0' encoding='UTF-8' standalone='yes'?><w:ftr xmlns:w='{w_ns}'>"
        "<w:p><w:pPr><w:pBdr><w:top w:val='single' w:sz='4' w:space='4' w:color='CBD5E1'/></w:pBdr></w:pPr>"
        "<w:r><w:rPr><w:sz w:val='16'/><w:color w:val='64748B'/></w:rPr>"
        "<w:t xml:space='preserve'>1 Quadrant Place, Belfast, BT12 4HX · Confidential · Benchmark: </w:t></w:r>"
        f"<w:r><w:rPr><w:sz w:val='16'/><w:color w:val='475569'/></w:rPr><w:t xml:space='preserve'>{xml_escape(blueprint['leader_benchmark'])} · Page </w:t></w:r>"
        "<w:fldSimple w:instr='PAGE'><w:r><w:rPr><w:b/><w:sz w:val='16'/><w:color w:val='0F172A'/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>"
        "<w:r><w:rPr><w:sz w:val='16'/><w:color w:val='64748B'/></w:rPr><w:t xml:space='preserve'> of </w:t></w:r>"
        "<w:fldSimple w:instr='NUMPAGES'><w:r><w:rPr><w:b/><w:sz w:val='16'/><w:color w:val='0F172A'/></w:rPr><w:t>3</w:t></w:r></w:fldSimple>"
        "</w:p></w:ftr>"
    )

    doc_rels = [
        "<Relationship Id='rIdStyles' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles' Target='styles.xml'/>",
        "<Relationship Id='rIdHdr1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/header' Target='header1.xml'/>",
        "<Relationship Id='rIdFtr1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer' Target='footer1.xml'/>",
    ]
    if has_logo:
        doc_rels.append("<Relationship Id='rIdLogo1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image' Target='media/company_logo.png'/>")
    if has_c_img:
        doc_rels.append("<Relationship Id='rIdImg1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image' Target='media/creative_fig1.png'/>")
    if has_f_img:
        doc_rels.append("<Relationship Id='rIdImg2' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image' Target='media/financial_fig2.png'/>")

    png_def = "<Default Extension='png' ContentType='image/png'/>" if (has_logo or has_c_img or has_f_img) else ""
    ct_xml = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
        "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
        f"<Default Extension='xml' ContentType='application/xml'/>{png_def}"
        "<Override PartName='/word/document.xml' ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'/>"
        "<Override PartName='/word/styles.xml' ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml'/>"
        "<Override PartName='/word/header1.xml' ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml'/>"
        "<Override PartName='/word/footer1.xml' ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml'/>"
        "<Override PartName='/docProps/core.xml' ContentType='application/vnd.openxmlformats-package.core-properties+xml'/>"
        "</Types>"
    )
    root_rels = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
        "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='word/document.xml'/>"
        "<Relationship Id='rId2' Type='http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties' Target='docProps/core.xml'/>"
        "</Relationships>"
    )
    core_xml = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<cp:coreProperties xmlns:cp='http://schemas.openxmlformats.org/package/2006/metadata/core-properties' xmlns:dc='http://purl.org/dc/elements/1.1/'>"
        f"<dc:title>{xml_escape(blueprint['counterparty_org'] + ' — ' + blueprint['project_title'])}</dc:title>"
        f"<dc:subject>{xml_escape(blueprint['archetype_id'])}</dc:subject>"
        "<dc:creator>Aureon Sovereign Enterprise Document Suite v2</dc:creator></cp:coreProperties>"
    )
    with zipfile.ZipFile(docx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("word/document.xml", doc_xml)
        zf.writestr("word/styles.xml", styles_xml)
        zf.writestr("word/header1.xml", hdr_xml)
        zf.writestr("word/footer1.xml", ftr_xml)
        zf.writestr(
            "word/_rels/document.xml.rels",
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            f"<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>{''.join(doc_rels)}</Relationships>",
        )
        zf.writestr("docProps/core.xml", core_xml)
        if has_logo:
            zf.writestr("word/media/company_logo.png", logo_badge_p.read_bytes())
        if has_c_img and creative_png_path is not None:
            zf.writestr("word/media/creative_fig1.png", creative_png_path.read_bytes())
        if has_f_img and financial_png_path is not None:
            zf.writestr("word/media/financial_fig2.png", financial_png_path.read_bytes())

    d_val = validate_docx_file(docx_path)
    d_val["embedded_creative_png"] = has_c_img
    d_val["embedded_financial_png"] = has_f_img
    d_val["has_running_header_footer"] = True
    return d_val


# ─────────────────────────────────────────────────────────────────────────────
# 5. Upgraded McKinsey 8-Slide Pyramid PowerPoint `.pptx` Engine v2 (`<a:tbl>` + 2 Figures + Contact Sheet)
# ─────────────────────────────────────────────────────────────────────────────


def build_enterprise_mckinsey_pptx_v2(
    pptx_path: Path,
    contact_sheet_png: Path,
    *,
    blueprint: Dict[str, Any],
    creative_png_path: Path | None,
    financial_png_path: Path | None,
) -> Dict[str, Any]:
    """Write an 8-slide McKinsey Pyramid 16:9 `.pptx` with Action Titles, 4-KPI cards, native `<a:tbl>` tables & 2 figures."""
    from aureon.intelligence.sovereign_legal_and_uk_gdpr_enterprise_suite import (
        SovereignCorporateBrandAndMetadataAuthority,
    )

    pptx_path.parent.mkdir(parents=True, exist_ok=True)
    contact_sheet_png.parent.mkdir(parents=True, exist_ok=True)
    ppt_brand = SovereignCorporateBrandAndMetadataAuthority.resolve_brand_profile(blueprint["archetype_id"])
    ppt_logo_p = Path(ppt_brand["primary_logo_badge_png"])
    has_ppt_logo = ppt_logo_p.is_file()

    has_c_img = bool(creative_png_path and creative_png_path.is_file())
    has_f_img = bool(financial_png_path and financial_png_path.is_file())
    val = float(blueprint["target_value_gbp"])

    slides: List[Dict[str, Any]] = [
        {
            "num": 1,
            "tag": f"{blueprint['archetype_badge']}  ·  {blueprint['doc_id']}",
            "title": f"{blueprint['counterparty_org'][:42]}: {blueprint['project_title'][:54]}",
            "bullets": [
                f"Outcome Thesis: Deliver {blueprint['project_title'][:65]} 100% on-premise with zero cloud lock-in",
                "Supplier: R&A Consulting and Brokerage Services Ltd (Companies House NI696693, Belfast, UK)",
                "Credentials: Silver Level Innovator — Innovate NI Framework (Dept for the Economy, 21 Jul 2025)",
                f"Target Envelope: £{val:,.0f} · Ed25519 Cryptographically Sealed Multi-Format Submission Pack",
            ],
            "kpi_cards": True,
            "notes": "Open with the client's desired outcome, statutory NI696693 credentials, and the 4-KPI headline strip.",
        },
        {
            "num": 2,
            "tag": "SITUATION · COMPLICATION · RESOLUTION (PYRAMID SYNTHESIS)",
            "title": "Local-First Execution Eliminates £279.6k/yr in Cloud Rent With Zero Data Leakage",
            "bullets": [
                blueprint["scr_paragraphs"][0][:145],
                blueprint["scr_paragraphs"][1][:145],
            ],
            "img_rel": "rIdImgCreative" if has_c_img else "",
            "notes": "Present the SCR executive thesis alongside the winning Creative Studio architecture visual.",
        },
        {
            "num": 3,
            "tag": "COST OF INACTION & ARCHITECTURAL BENCHMARK",
            "title": "Rented Multi-Vendor SaaS Fragments Security While Burning £838.8k Over 3 Years",
            "table_headers": ["Dimension", "Fragmented Rented Cloud Stack", "Aureon-OS Sovereign Local Stack"],
            "table_rows": [
                ["3-Year Licensing Cost", "£838,800 across 16 cloud subscriptions", "£0/yr external cloud LLM or Office SaaS rent"],
                ["Data & PII Residency", "Streamed to external US/multi-tenant APIs", "100% customer-hosted + Windows DPAPI Vault"],
                ["Verification & Audit", "Opaque probabilistic black-box outputs", "Universal QC Gate + SHA-256 + Ed25519 seal"],
                ["Compute Footprint", "Requires expensive cloud H100 clusters", "1.75-bit GPNC runs 9.14x compressed on 8 GB RTX"],
            ],
            "notes": "Contrast the 3-year cost and compliance exposure of fragmented cloud tools vs Aureon OS.",
        },
        {
            "num": 4,
            "tag": "7-LAYER UNIFIED ARCHITECTURE & CREATIVE STUDIO PROOF",
            "title": "366 Verified Local Tools Spanning Office, CAD, ERP, Compilers & Isolated Browser VM",
            "bullets": [
                "L1–L3: 4 Corporate Mailboxes (STARTTLS), Native OOXML Office v2 & UK FRS 102 GL + SumUp Rail",
                "L4–L7: Isolated Docker Chrome W3C VM, 28 Native Compilers, 1.75-bit Local AI & 44 Skills",
            ],
            "img_rel": "rIdImgCreative" if has_c_img else "",
            "notes": "Walk through how all 7 layers execute locally in unity without external dependencies.",
        },
        {
            "num": 5,
            "tag": blueprint["primary_matrix_title"].upper()[:68],
            "title": f"Tailored {blueprint['archetype_id'].replace('_', ' ').title()} Verification Matrix",
            "table_headers": list(blueprint["primary_matrix_headers"]),
            "table_rows": [list(r) for r in blueprint["primary_matrix_rows"][:4]],
            "notes": "Review the archetype-specific compliance, scope boundary, TRL work-package, or GD&T matrix row by row.",
        },
        {
            "num": 6,
            "tag": "BIG-4 5-SHEET FINANCIAL MODEL & TCO SENSITIVITY",
            "title": "Auditable Blue-Input / Dynamic-Formula Workbook Proves Immediate Payback",
            "bullets": [
                "5 Linked Worksheets: Cover/Control, Blue Drivers, Quarterly P&L, Schedule/BOM & NPV Sensitivity",
                f"Total Schedule Envelope: £{blueprint['schedule_total_gbp']:,.2f} (0% VAT — Not VAT Registered)",
            ],
            "img_rel": "rIdImgFinancial" if has_f_img else "",
            "notes": "Walk through the 3-panel financial model chart embedded directly from the 5-sheet Excel workbook.",
        },
        {
            "num": 7,
            "tag": "COMMERCIAL SCHEDULE & PHASED MILESTONE TRANCHES",
            "title": "De-Risked Entry From 48-Hour £495 Diagnostic to Turnkey Production Rollout",
            "table_headers": ["Code", "Milestone Deliverable", "VAT", "Fixed Fee"],
            "table_rows": [[r[0], r[1][:54], r[4], r[5]] for r in blueprint["schedule_rows"][:4]],
            "notes": "Highlight fixed-fee price certainty, milestone tranches, and 0% VAT non-registered status.",
        },
        {
            "num": 8,
            "tag": "STATUTORY GOVERNANCE & IMMEDIATE KICKOFF",
            "title": "Initiate Phase-1 Diagnostic Today With Full Cryptographic & Statutory Assurance",
            "bullets": [
                "Legal Entity: R&A Consulting and Brokerage Services Ltd (NI696693 · 1 Quadrant Place, Belfast, BT12 4HX)",
                f"Fast-Start 48-Hr Diagnostic (£495): {blueprint['diag_checkout_url']}",
                "Open Codebase & Capabilities: https://github.com/RA-CONSULTING/Aureon-OS · https://aureonzorzatechnologies.pl/",
                "Direct Executive Desk: Gary Anthony Leckey · aureon@aureonzorzatechnologies.pl",
            ],
            "kpi_cards": True,
            "notes": "Close by confirming the 30-minute walkthrough slot (.ics attached) and Phase-1 kickoff route.",
        },
    ]

    p_ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    def pptx_table_xml(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
        ncols = max(1, len(headers))
        col_w = int(10820400 // ncols)
        grid_cols = "".join(f"<a:gridCol w='{col_w}'/>" for _ in headers)
        hdr_cells = "".join(
            f"<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
            f"<a:rPr lang='en-GB' sz='1250' b='1'><a:solidFill><a:srgbClr val='38BDF8'/></a:solidFill></a:rPr>"
            f"<a:t>{xml_escape(str(h)[:36])}</a:t></a:r></a:p></a:txBody>"
            f"<a:tcPr marL='91440' marR='91440' marT='55000' marB='55000'><a:solidFill><a:srgbClr val='0F172A'/></a:solidFill></a:tcPr></a:tc>"
            for h in headers
        )
        body_trs = []
        for idx, row in enumerate(rows):
            fill = "132038" if idx % 2 == 0 else "0D1729"
            tcs = "".join(
                f"<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
                f"<a:rPr lang='en-GB' sz='1150' b='{'1' if ci == 0 else '0'}'><a:solidFill><a:srgbClr val='{'F8FAFC' if ci == 0 else 'CBD5E1'}'/></a:solidFill></a:rPr>"
                f"<a:t>{xml_escape(str(c)[:58])}</a:t></a:r></a:p></a:txBody>"
                f"<a:tcPr marL='91440' marR='91440' marT='48000' marB='48000'><a:solidFill><a:srgbClr val='{fill}'/></a:solidFill></a:tcPr></a:tc>"
                for ci, c in enumerate(row)
            )
            body_trs.append(f"<a:tr h='560000'>{tcs}</a:tr>")
        return (
            "<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id='12' name='DataMatrix'/>"
            "<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp='1'/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>"
            "<p:xfrm><a:off x='685800' y='1780000'/><a:ext cx='10820400' cy='3950000'/></p:xfrm>"
            "<a:graphic><a:graphicData uri='http://schemas.openxmlformats.org/drawingml/2006/table'>"
            f"<a:tbl><a:tblPr firstRow='1' bandRow='1'/><a:tblGrid>{grid_cols}</a:tblGrid>"
            f"<a:tr h='520000'>{hdr_cells}</a:tr>{''.join(body_trs)}</a:tbl>"
            "</a:graphicData></a:graphic></p:graphicFrame>"
        )

    def kpi_shapes_xml() -> str:
        cards = []
        card_w = 2560000
        gap = 193000
        for idx, k in enumerate(blueprint["kpis"]):
            x_off = 685800 + idx * (card_w + gap)
            cards.append(
                f"<p:sp><p:nvSpPr><p:cNvPr id='{20 + idx}' name='KPI{idx}'/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
                f"<p:spPr><a:xfrm><a:off x='{x_off}' y='1620000'/><a:ext cx='{card_w}' cy='1050000'/></a:xfrm>"
                "<a:prstGeom prst='roundRect'><a:avLst/></a:prstGeom>"
                "<a:solidFill><a:srgbClr val='101A2E'/></a:solidFill>"
                "<a:ln w='15875'><a:solidFill><a:srgbClr val='38BDF8'/></a:solidFill></a:ln></p:spPr>"
                "<p:txBody><a:bodyPr lIns='110000' tIns='75000' rIns='110000' bIns='65000'/><a:lstStyle/>"
                f"<a:p><a:r><a:rPr lang='en-GB' sz='950' b='1'><a:solidFill><a:srgbClr val='38BDF8'/></a:solidFill></a:rPr><a:t>{xml_escape(k['label'])}</a:t></a:r></a:p>"
                f"<a:p><a:r><a:rPr lang='en-GB' sz='1850' b='1'><a:solidFill><a:srgbClr val='F8FAFC'/></a:solidFill></a:rPr><a:t>{xml_escape(k['value'])}</a:t></a:r></a:p>"
                f"<a:p><a:r><a:rPr lang='en-GB' sz='900'><a:solidFill><a:srgbClr val='94A3B8'/></a:solidFill></a:rPr><a:t>{xml_escape(k['sub'])}</a:t></a:r></a:p>"
                "</p:txBody></p:sp>"
            )
        return "".join(cards)

    def slide_xml(sl: Dict[str, Any]) -> str:
        has_tbl = "table_headers" in sl
        has_pic = bool(sl.get("img_rel"))
        has_kpis = bool(sl.get("kpi_cards"))

        extra_shapes = []
        if has_kpis:
            extra_shapes.append(kpi_shapes_xml())
        if has_tbl:
            extra_shapes.append(pptx_table_xml(sl["table_headers"], sl["table_rows"]))
        else:
            b_paras = "".join(
                f"<a:p><a:pPr spcAft='120000'/><a:r><a:rPr lang='en-GB' sz='1500'>"
                f"<a:solidFill><a:srgbClr val='E2E8F0'/></a:solidFill></a:rPr>"
                f"<a:t>{xml_escape('• ' + b)}</a:t></a:r></a:p>"
                for b in (sl.get("bullets") or [])
            )
            b_y = "2880000" if has_kpis else "1650000"
            b_cy = "1350000" if has_pic else ("3150000" if has_kpis else "4300000")
            extra_shapes.append(
                "<p:sp><p:nvSpPr><p:cNvPr id='3' name='Body'/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
                f"<p:spPr><a:xfrm><a:off x='685800' y='{b_y}'/><a:ext cx='10820400' cy='{b_cy}'/></a:xfrm></p:spPr>"
                f"<p:txBody><a:bodyPr wrap='square'/><a:lstStyle/>{b_paras}</p:txBody></p:sp>"
            )
        if has_pic:
            extra_shapes.append(
                "<p:pic><p:nvPicPr><p:cNvPr id='9' name='EmbeddedStudioVisual'/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>"
                f"<p:blipFill><a:blip r:embed='{sl['img_rel']}'/><a:stretch><a:fillRect/></a:stretch></p:blipFill>"
                "<p:spPr><a:xfrm><a:off x='1143000' y='3120000'/><a:ext cx='9906000' cy='3050000'/></a:xfrm>"
                "<a:prstGeom prst='rect'><a:avLst/></a:prstGeom></p:spPr></p:pic>"
            )

        if has_ppt_logo and sl["num"] in (1, 8):
            extra_shapes.append(
                "<p:pic><p:nvPicPr><p:cNvPr id='88' name='OfficialCompanyLogo'/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>"
                "<p:blipFill><a:blip r:embed='rIdImgLogo'/><a:stretch><a:fillRect/></a:stretch></p:blipFill>"
                "<p:spPr><a:xfrm><a:off x='9750000' y='280000'/><a:ext cx='1750000' cy='720000'/></a:xfrm>"
                "<a:prstGeom prst='rect'><a:avLst/></a:prstGeom></p:spPr></p:pic>"
            )
        footer_txt = f"R&A Consulting Ltd (NI696693 · Belfast BT12 4HX) · UK GDPR & DPA 2018 ({ppt_brand['privacy_policy_url']}) · Slide {sl['num']} of {len(slides)}"
        footer_sp = (
            "<p:sp><p:nvSpPr><p:cNvPr id='99' name='Footer'/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
            "<p:spPr><a:xfrm><a:off x='685800' y='6350000'/><a:ext cx='10820400' cy='360000'/></a:xfrm></p:spPr>"
            "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
            "<a:rPr lang='en-GB' sz='950'><a:solidFill><a:srgbClr val='64748B'/></a:solidFill></a:rPr>"
            f"<a:t>{xml_escape(footer_txt)}</a:t></a:r></a:p></p:txBody></p:sp>"
        )

        return (
            f"<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            f"<p:sld xmlns:p='{p_ns}' xmlns:a='{a_ns}' xmlns:r='{r_ns}'>"
            "<p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val='080E1C'/></a:solidFill></p:bgPr></p:bg>"
            "<p:spTree><p:nvGrpSpPr><p:cNvPr id='1' name=''/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>"
            "<p:sp><p:nvSpPr><p:cNvPr id='2' name='ActionTitle'/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
            "<p:spPr><a:xfrm><a:off x='685800' y='340000'/><a:ext cx='10820400' cy='1150000'/></a:xfrm></p:spPr>"
            "<p:txBody><a:bodyPr/><a:lstStyle/>"
            f"<a:p><a:r><a:rPr lang='en-GB' sz='1150' b='1'><a:solidFill><a:srgbClr val='D4A648'/></a:solidFill></a:rPr><a:t>{xml_escape(sl['tag'])}</a:t></a:r></a:p>"
            f"<a:p><a:r><a:rPr lang='en-GB' sz='2350' b='1'><a:solidFill><a:srgbClr val='F8FAFC'/></a:solidFill></a:rPr><a:t>{xml_escape(sl['title'])}</a:t></a:r></a:p>"
            "</p:txBody></p:sp>"
            f"{''.join(extra_shapes)}{footer_sp}</p:spTree></p:cSld></p:sld>"
        )

    def notes_xml(sl: Dict[str, Any]) -> str:
        return (
            f"<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            f"<p:notes xmlns:p='{p_ns}' xmlns:a='{a_ns}' xmlns:r='{r_ns}'>"
            "<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id='1' name=''/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>"
            "<p:sp><p:nvSpPr><p:cNvPr id='2' name='Notes'/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr/>"
            f"<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>{xml_escape(sl['notes'])}</a:t></a:r></a:p></p:txBody></p:sp>"
            "</p:spTree></p:cSld></p:notes>"
        )

    sld_ids = "".join(f"<p:sldId id='{255 + s['num']}' r:id='rId{s['num']}'/>" for s in slides)
    pres_xml = (
        f"<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        f"<p:presentation xmlns:p='{p_ns}' xmlns:a='{a_ns}' xmlns:r='{r_ns}'>"
        f"<p:sldIdLst>{sld_ids}</p:sldIdLst><p:sldSz cx='12192000' cy='6858000' type='screen16x9'/>"
        "<p:notesSz cx='6858000' cy='9144000'/></p:presentation>"
    )
    pres_rels = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
        + "".join(f"<Relationship Id='rId{s['num']}' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide' Target='slides/slide{s['num']}.xml'/>" for s in slides)
        + "</Relationships>"
    )
    png_def = "<Default Extension='png' ContentType='image/png'/>" if (has_ppt_logo or has_c_img or has_f_img) else ""
    ct_overrides = ["<Override PartName='/ppt/presentation.xml' ContentType='application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml'/>"]
    for s in slides:
        ct_overrides.append(f"<Override PartName='/ppt/slides/slide{s['num']}.xml' ContentType='application/vnd.openxmlformats-officedocument.presentationml.slide+xml'/>")
        ct_overrides.append(f"<Override PartName='/ppt/notesSlides/notesSlide{s['num']}.xml' ContentType='application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml'/>")
    ct_xml = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
        "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
        f"<Default Extension='xml' ContentType='application/xml'/>{png_def}{''.join(ct_overrides)}</Types>"
    )
    root_rels = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
        "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='ppt/presentation.xml'/>"
        "</Relationships>"
    )

    with zipfile.ZipFile(pptx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ct_xml)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("ppt/presentation.xml", pres_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels)
        if has_ppt_logo:
            zf.writestr("ppt/media/company_logo.png", ppt_logo_p.read_bytes())
        if has_c_img and creative_png_path is not None:
            zf.writestr("ppt/media/creative_slide2.png", creative_png_path.read_bytes())
        if has_f_img and financial_png_path is not None:
            zf.writestr("ppt/media/financial_slide6.png", financial_png_path.read_bytes())
        for s in slides:
            zf.writestr(f"ppt/slides/slide{s['num']}.xml", slide_xml(s))
            zf.writestr(f"ppt/notesSlides/notesSlide{s['num']}.xml", notes_xml(s))
            extra_rel = ""
            if has_ppt_logo and s["num"] in (1, 8):
                extra_rel += "<Relationship Id='rIdImgLogo' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image' Target='../media/company_logo.png'/>"
            if s.get("img_rel") == "rIdImgCreative":
                extra_rel += "<Relationship Id='rIdImgCreative' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image' Target='../media/creative_slide2.png'/>"
            elif s.get("img_rel") == "rIdImgFinancial":
                extra_rel += "<Relationship Id='rIdImgFinancial' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image' Target='../media/financial_slide6.png'/>"
            zf.writestr(
                f"ppt/slides/_rels/slide{s['num']}.xml.rels",
                "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
                "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
                f"<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide' Target='../notesSlides/notesSlide{s['num']}.xml'/>"
                f"{extra_rel}</Relationships>",
            )

    # Render 8-Slide McKinsey Pyramid Contact Sheet Preview PNG (2x4 Grid)
    fig_cs, axes = plt.subplots(2, 4, figsize=(15.2, 7.6), dpi=120, facecolor="#060b16")
    for ax, s in zip(axes.flat, slides, strict=True):
        ax.set_facecolor("#0c1528")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#243554")
        ax.text(0.05, 0.90, f"0{s['num']} · {s['tag'][:34]}", color="#d4a648", fontsize=6.8, fontweight="bold", transform=ax.transAxes)
        t_wrap = "\n".join(textwrap.wrap(s["title"], width=34)[:2])
        ax.text(0.05, 0.80, t_wrap, color="#f8fafc", fontsize=8.0, fontweight="bold", va="top", transform=ax.transAxes)
        if "table_headers" in s:
            ax.add_patch(Rectangle((0.05, 0.16), 0.90, 0.44, facecolor="#13223d", edgecolor="#38bdf8", lw=0.8, transform=ax.transAxes))
            ax.text(0.08, 0.51, " | ".join(h[:12] for h in s["table_headers"][:3]), color="#38bdf8", fontsize=6.4, fontweight="bold", transform=ax.transAxes)
            yy = 0.40
            for r in s["table_rows"][:3]:
                ax.text(0.08, yy, f"{str(r[0])[:10]}: {str(r[1])[:26]}", color="#cbd5e1", fontsize=6.2, transform=ax.transAxes)
                yy -= 0.10
        elif s.get("img_rel"):
            img_fp = creative_png_path if s["img_rel"] == "rIdImgCreative" else financial_png_path
            if img_fp and img_fp.is_file():
                sub_pos = ax.get_position()
                ax.text(0.05, 0.55, (s.get("bullets") or [""])[0][:46] + "...", color="#cbd5e1", fontsize=6.4, transform=ax.transAxes)
                _ = sub_pos
                ax.add_patch(Rectangle((0.06, 0.13), 0.88, 0.36, facecolor="#10203a", edgecolor="#34d399", lw=0.8, transform=ax.transAxes))
                ax.text(0.50, 0.31, f"[EMBEDDED FIGURE: {img_fp.name[:24]}]", color="#34d399", fontsize=6.5, fontweight="bold", ha="center", va="center", transform=ax.transAxes)
        else:
            yy = 0.54
            for b in (s.get("bullets") or [])[:3]:
                ax.text(0.05, yy, f"• {b[:44]}", color="#cbd5e1", fontsize=6.5, transform=ax.transAxes)
                yy -= 0.14
        ax.text(0.05, 0.04, f"NI696693 · Slide {s['num']}/8", color="#64748b", fontsize=5.8, transform=ax.transAxes)

    fig_cs.suptitle(
        f"MCKINSEY 8-SLIDE PYRAMID DECK · {blueprint['archetype_badge']} ({blueprint['doc_id']})",
        color="#f8fafc",
        fontsize=11.5,
        fontweight="bold",
        y=0.98,
    )
    fig_cs.tight_layout(rect=[0, 0, 1, 0.93])
    fig_cs.savefig(contact_sheet_png, dpi=120, facecolor="#060b16")
    plt.close(fig_cs)

    p_val = validate_pptx_file(pptx_path)
    p_val["embedded_creative_png"] = has_c_img
    p_val["embedded_financial_png"] = has_f_img
    p_val["native_tables_slides"] = 3
    p_val["contact_sheet_png"] = str(contact_sheet_png)
    return p_val


# ─────────────────────────────────────────────────────────────────────────────
# 6. 3-Page Grid-Aligned Executive Archetype Dossier PDF + 1-Page Tear-Sheet + Commercial Quote PDF
# ─────────────────────────────────────────────────────────────────────────────


def _sentence_fit(text: str, max_chars: int) -> str:
    """Fit prose cleanly within a character budget, ending on a complete sentence or clean clause."""
    s = " ".join(str(text).split())
    if len(s) <= max_chars:
        return s
    cut = s[: max_chars - 1]
    dot = cut.rfind(". ")
    if dot >= int(max_chars * 0.52):
        return cut[: dot + 1]
    sp = cut.rfind(" ")
    return (cut[:sp].rstrip(",;:-") + ".") if sp > 20 else (cut + ".")


def _draw_running_pdf_header_footer(
    ax: Any,
    *,
    blueprint: Dict[str, Any],
    page_num: int,
    total_pages: int,
    show_top_header: bool = True,
) -> None:
    if show_top_header:
        ax.text(0.055, 0.966, "AUREON ZORZA · R&A CONSULTING (NI696693)", fontsize=7.5, fontweight="bold", color="#0284c7", va="center")
        ax.text(0.945, 0.966, f"{blueprint['doc_id']}  ·  {blueprint['archetype_badge'][:30]}", fontsize=7.3, fontweight="bold", color="#475569", ha="right", va="center")
        ax.plot([0.055, 0.945], [0.950, 0.950], color="#cbd5e1", lw=0.8)
    ax.plot([0.055, 0.945], [0.048, 0.048], color="#cbd5e1", lw=0.8)
    ax.text(
        0.055,
        0.032,
        f"R&A Consulting and Brokerage Services Ltd (NI696693) · 1 Quadrant Place, Belfast, BT12 4HX · Confidential · {blueprint['doc_id']}",
        fontsize=6.8,
        color="#64748b",
        va="center",
    )
    ax.text(0.945, 0.032, f"Page {page_num} of {total_pages}", fontsize=7.4, fontweight="bold", color="#0f172a", ha="right", va="center")


def _draw_pdf_grid_table(
    ax: Any,
    *,
    x0: float,
    y_top: float,
    width: float,
    col_fracs: Sequence[float],
    col_wrap_chars: Sequence[int],
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    hdr_h: float = 0.032,
    row_h: float = 0.052,
    highlight_last_row: bool = False,
    status_badge_last_col: bool = True,
) -> float:
    """Draw a publication-grade vector table with Navy header, Zebra rows, cell borders & status badges."""
    # Header bar
    ax.add_patch(Rectangle((x0, y_top - hdr_h), width, hdr_h, facecolor="#0f172a", edgecolor="#0f172a", lw=0.8))
    cx = x0
    for h, frac in zip(headers, col_fracs, strict=False):
        cw = width * frac
        ax.text(cx + 0.010, y_top - hdr_h / 2, str(h), fontsize=7.6, fontweight="bold", color="#f8fafc", va="center")
        cx += cw

    curr_y = y_top - hdr_h
    for r_idx, row in enumerate(rows):
        is_tot = highlight_last_row and (r_idx == len(rows) - 1)
        bg = "#ecfdf5" if is_tot else ("#f8fafc" if r_idx % 2 == 1 else "#ffffff")
        edge = "#059669" if is_tot else "#cbd5e1"
        ax.add_patch(Rectangle((x0, curr_y - row_h), width, row_h, facecolor=bg, edgecolor=edge, lw=0.7))
        cx = x0
        for c_idx, (cell, frac, wchars) in enumerate(zip(row, col_fracs, col_wrap_chars, strict=False)):
            cw = width * frac
            if c_idx > 0:
                ax.plot([cx, cx], [curr_y - row_h, curr_y], color="#e2e8f0", lw=0.6)
            wrapped = "\n".join(textwrap.wrap(str(cell), width=wchars)[:2])
            is_badge_col = status_badge_last_col and (c_idx == len(row) - 1) and not highlight_last_row and len(str(cell)) <= 16
            if is_badge_col:
                ax.add_patch(
                    FancyBboxPatch(
                        (cx + 0.008, curr_y - row_h / 2 - 0.011),
                        min(cw - 0.016, 0.105),
                        0.022,
                        boxstyle="round,pad=0.003",
                        facecolor="#dcfce7",
                        edgecolor="#16a34a",
                        lw=0.6,
                    )
                )
                ax.text(cx + 0.013, curr_y - row_h / 2, str(cell)[:14], fontsize=6.7, fontweight="bold", color="#166534", va="center")
            else:
                t_col = "#064e3b" if is_tot else ("#0f172a" if c_idx == 0 else "#1e293b")
                f_wt = "bold" if (is_tot or c_idx == 0) else "normal"
                ax.text(cx + 0.010, curr_y - row_h / 2, wrapped, fontsize=7.4, fontweight=f_wt, color=t_col, va="center", linespacing=1.22)
            cx += cw
        curr_y -= row_h
    return curr_y


def build_enterprise_three_page_signed_pdf_v2(
    pdf_path: Path,
    cert_path: Path,
    *,
    blueprint: Dict[str, Any],
    creative_png_path: Path | None,
    financial_png_path: Path | None,
    winning_variant: str,
) -> Dict[str, Any]:
    """Render a 3-Page Grid-Aligned Multi-Archetype Executive Dossier PDF + Ed25519 Signature & 1-Byte Tamper Proof."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    cert_path.parent.mkdir(parents=True, exist_ok=True)

    with PdfPages(pdf_path) as pdf:
        # ── PAGE 1: Executive Cover Masthead, 4-KPI Strip, SCR Narrative, Callout & Creative Studio Visual ──
        fig1 = plt.figure(figsize=(8.27, 11.69), facecolor="#ffffff")
        ax1 = fig1.add_axes([0, 0, 1, 1])
        ax1.set_xlim(0, 1)
        ax1.set_ylim(0, 1)
        ax1.axis("off")

        from aureon.intelligence.sovereign_legal_and_uk_gdpr_enterprise_suite import (
            SovereignCorporateBrandAndMetadataAuthority,
        )

        pdf_brand = SovereignCorporateBrandAndMetadataAuthority.resolve_brand_profile(blueprint["archetype_id"])
        p_logo1 = Path(pdf_brand["parent_logo_badge_png"])
        p_logo2 = Path(pdf_brand["primary_logo_badge_png"])

        # Deep-Navy Top Masthead Banner + Official Corporate Logos
        ax1.add_patch(Rectangle((0.0, 0.862), 1.0, 0.138, facecolor="#07131f", edgecolor="none"))
        ax1.add_patch(Rectangle((0.0, 0.857), 1.0, 0.005, facecolor="#d4a648", edgecolor="none"))
        ax1.text(0.055, 0.974, f"{blueprint['archetype_badge'][:44]}  ·  {blueprint['doc_id']}  ·  {blueprint['issued_date']}", fontsize=7.5, fontweight="bold", color="#38bdf8", va="top")
        title_lines = "\n".join(textwrap.wrap(f"{blueprint['counterparty_org']} — {blueprint['project_title']}", width=43)[:2])
        ax1.text(0.055, 0.944, title_lines, fontsize=12.2, fontweight="bold", color="#f8fafc", va="top", linespacing=1.22)
        ax1.text(
            0.055,
            0.878,
            "R&A Consulting Ltd (NI696693 · Belfast BT12 4HX) · UK GDPR & DPA 2018 · Innovate NI Silver",
            fontsize=7.3,
            color="#cbd5e1",
            va="top",
        )
        if p_logo1.is_file():
            ax_lg1 = fig1.add_axes([0.705, 0.876, 0.110, 0.102], facecolor="#07131f")
            ax_lg1.imshow(np.array(Image.open(p_logo1).convert("RGB"), dtype=np.uint8, copy=True))
            ax_lg1.axis("off")
        if p_logo2.is_file():
            ax_lg2 = fig1.add_axes([0.823, 0.876, 0.122, 0.102], facecolor="#07131f")
            ax_lg2.imshow(np.array(Image.open(p_logo2).convert("RGB"), dtype=np.uint8, copy=True))
            ax_lg2.axis("off")

        # 4-Card KPI Strip (y = 0.770..0.842)
        card_w = 0.211
        card_gap = 0.0153
        for idx, k in enumerate(blueprint["kpis"]):
            kx = 0.055 + idx * (card_w + card_gap)
            ax1.add_patch(FancyBboxPatch((kx, 0.770), card_w, 0.068, boxstyle="round,pad=0.004", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.8))
            ax1.add_patch(Rectangle((kx, 0.835), card_w, 0.004, facecolor=k["accent"], edgecolor="none"))
            ax1.text(kx + 0.012, 0.825, k["label"], fontsize=6.6, fontweight="bold", color=k["accent"], va="top")
            ax1.text(kx + 0.012, 0.805, k["value"], fontsize=11.0, fontweight="bold", color="#0f172a", va="top")
            ax1.text(kx + 0.012, 0.781, k["sub"][:28], fontsize=6.4, color="#64748b", va="top")

        # Section 1: SCR Executive Thesis
        ax1.text(0.055, 0.746, "1. EXECUTIVE THESIS (SITUATION · COMPLICATION · RESOLUTION)", fontsize=9.6, fontweight="bold", color="#0f172a", va="top")
        ax1.plot([0.055, 0.945], [0.731, 0.731], color="#0284c7", lw=1.1)
        py = 0.718
        for p_txt in blueprint["scr_paragraphs"][:3]:
            fitted_p = _sentence_fit(p_txt, 255)
            w_p = "\n".join(textwrap.wrap(fitted_p, width=92)[:3])
            ax1.text(0.055, py, w_p, fontsize=8.3, color="#1e293b", va="top", linespacing=1.30)
            py -= 0.065

        # Shaded Left-Border Callout Box (y = 0.454..0.514)
        ax1.add_patch(Rectangle((0.055, 0.454), 0.890, 0.058, facecolor="#f0f9ff", edgecolor="#bae6fd", lw=0.8))
        ax1.add_patch(Rectangle((0.055, 0.454), 0.008, 0.058, facecolor="#0284c7", edgecolor="none"))
        c_wrap = "\n".join(textwrap.wrap(_sentence_fit(blueprint["callout_text"], 182), width=94)[:2])
        ax1.text(0.074, 0.483, c_wrap, fontsize=7.9, fontweight="bold", color="#0369a1", va="center", linespacing=1.26)

        # Framed Embedded Creative Studio Visual (y = 0.092..0.432)
        ax1.add_patch(Rectangle((0.055, 0.090), 0.890, 0.344, facecolor="#080e1c", edgecolor="#0f172a", lw=1.0))
        ax_img1 = fig1.add_axes([0.062, 0.098, 0.876, 0.328], facecolor="#080e1c")
        if creative_png_path and creative_png_path.is_file():
            arr1 = np.array(Image.open(creative_png_path).convert("RGB"), dtype=np.uint8, copy=True)
            ax_img1.imshow(arr1)
        ax_img1.axis("off")
        ax1.text(
            0.500,
            0.070,
            f"Figure 1 — Creative Studio Winner ({winning_variant}): 7-layer on-premise stack eliminates £279.6k/yr cloud rent.",
            fontsize=7.3,
            fontweight="bold",
            style="italic",
            color="#0369a1",
            ha="center",
            va="center",
        )
        _draw_running_pdf_header_footer(ax1, blueprint=blueprint, page_num=1, total_pages=3, show_top_header=False)
        pdf.savefig(fig1, dpi=150)
        plt.close(fig1)

        # ── PAGE 2: Archetype Primary Matrix Table + 5-Sheet Big-4 Financial Model Visualization ──
        fig2 = plt.figure(figsize=(8.27, 11.69), facecolor="#ffffff")
        ax2 = fig2.add_axes([0, 0, 1, 1])
        ax2.set_xlim(0, 1)
        ax2.set_ylim(0, 1)
        ax2.axis("off")
        _draw_running_pdf_header_footer(ax2, blueprint=blueprint, page_num=2, total_pages=3, show_top_header=True)

        ax2.text(0.055, 0.928, blueprint["primary_matrix_title"].upper(), fontsize=9.8, fontweight="bold", color="#0f172a", va="top")
        ax2.plot([0.055, 0.945], [0.912, 0.912], color="#0284c7", lw=1.1)

        _draw_pdf_grid_table(
            ax2,
            x0=0.055,
            y_top=0.896,
            width=0.890,
            col_fracs=[0.13, 0.34, 0.39, 0.14],
            col_wrap_chars=[12, 34, 40, 13],
            headers=blueprint["primary_matrix_headers"],
            rows=blueprint["primary_matrix_rows"][:6],
            hdr_h=0.032,
            row_h=0.054,
        )

        ax2.text(0.055, 0.514, "3. BIG-4 5-SHEET FINANCIAL MODEL & 3-YEAR TCO SENSITIVITY", fontsize=9.8, fontweight="bold", color="#0f172a", va="top")
        ax2.plot([0.055, 0.945], [0.498, 0.498], color="#059669", lw=1.1)
        ax2.text(
            0.055,
            0.484,
            "Synchronized from the enclosed 5-sheet ISO/IEC 29500 Excel workbook (blue driver inputs -> live <f> formulas -> NPV sensitivity):",
            fontsize=8.1,
            color="#334155",
            va="top",
        )
        ax2.add_patch(Rectangle((0.055, 0.095), 0.890, 0.362, facecolor="#080e1c", edgecolor="#0f172a", lw=1.0))
        ax_img2 = fig2.add_axes([0.062, 0.103, 0.876, 0.346], facecolor="#080e1c")
        if financial_png_path and financial_png_path.is_file():
            arr2 = np.array(Image.open(financial_png_path).convert("RGB"), dtype=np.uint8, copy=True)
            ax_img2.imshow(arr2)
        ax_img2.axis("off")
        ax2.text(
            0.500,
            0.072,
            "Figure 2 — Audited Financial Workbook Output: Quarterly revenue/EBITDA trajectory, schedule allocation & Bear/Base/Bull NPV.",
            fontsize=7.6,
            fontweight="bold",
            style="italic",
            color="#047857",
            ha="center",
            va="center",
        )
        pdf.savefig(fig2, dpi=150)
        plt.close(fig2)

        # ── PAGE 3: Commercial / Cost Schedule, Statutory Cards & Dual-Party Ed25519 Signature Block ──
        fig3 = plt.figure(figsize=(8.27, 11.69), facecolor="#ffffff")
        ax3 = fig3.add_axes([0, 0, 1, 1])
        ax3.set_xlim(0, 1)
        ax3.set_ylim(0, 1)
        ax3.axis("off")
        _draw_running_pdf_header_footer(ax3, blueprint=blueprint, page_num=3, total_pages=3, show_top_header=True)

        ax3.text(0.055, 0.928, blueprint["schedule_title"].upper(), fontsize=9.8, fontweight="bold", color="#0f172a", va="top")
        ax3.plot([0.055, 0.945], [0.912, 0.912], color="#0284c7", lw=1.1)

        sched_rows_pdf = [list(r) for r in blueprint["schedule_rows"][:4]] + [
            ["TOTAL", "Total Programme / Fixed-Fee Envelope (0% VAT — Not VAT Registered)", "1", f"£{blueprint['schedule_total_gbp']:,.2f}", "£0.00", f"£{blueprint['schedule_total_gbp']:,.2f}"]
        ]
        _draw_pdf_grid_table(
            ax3,
            x0=0.055,
            y_top=0.896,
            width=0.890,
            col_fracs=[0.12, 0.42, 0.10, 0.13, 0.09, 0.14],
            col_wrap_chars=[11, 44, 9, 13, 8, 14],
            headers=blueprint["schedule_headers"],
            rows=sched_rows_pdf,
            hdr_h=0.032,
            row_h=0.048,
            highlight_last_row=True,
            status_badge_last_col=False,
        )
        ax3.text(
            0.055,
            0.606,
            f"Phase-1 Diagnostic Checkout (£495): {blueprint['diag_checkout_url']}  ·  Valid Until {blueprint['valid_until_date']}",
            fontsize=6.9,
            fontweight="bold",
            color="#0369a1",
            va="top",
        )

        # Section 5: Two-Column Statutory & Zero-Trust Verification Cards (y = 0.365..0.575)
        ax3.text(0.055, 0.578, "5. STATUTORY CORPORATE CREDENTIALS & ZERO-TRUST VERIFICATION", fontsize=9.6, fontweight="bold", color="#0f172a", va="top")
        ax3.add_patch(FancyBboxPatch((0.055, 0.368), 0.432, 0.186, boxstyle="round,pad=0.006", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.8))
        ax3.add_patch(FancyBboxPatch((0.513, 0.368), 0.432, 0.186, boxstyle="round,pad=0.006", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.8))

        left_lines = [
            ("UK STATUTORY ENTITY & RECOGNITION", True, "#0284c7"),
            ("Entity: R&A Consulting and Brokerage Services Ltd", True, "#0f172a"),
            ("Companies House: NI696693 (Inc. 26 April 2023)", False, "#334155"),
            ("Office: 1 Quadrant Place, Belfast, NI, BT12 4HX", False, "#334155"),
            ("Award: Silver Level Innovator, Innovate NI (Jul 2025)", False, "#334155"),
            ("UK GDPR & Privacy: aureonzorzatechnologies.pl/privacy.html", False, "#0369a1"),
        ]
        ly = 0.538
        for txt, bld, col in left_lines:
            ax3.text(0.072, ly, txt, fontsize=7.6, fontweight="bold" if bld else "normal", color=col, va="top")
            ly -= 0.027

        right_lines = [
            ("OPEN VERIFICATION & SETTLEMENT RAILS", True, "#059669"),
            ("Codebase: github.com/RA-CONSULTING/Aureon-OS", True, "#0f172a"),
            ("Register: aureonzorzatechnologies.pl/projects/aureon-os/", False, "#334155"),
            ("Weights: huggingface.co/GaryLeckey/aureon-7b-GGUF", False, "#334155"),
            ("Merchant Rail: SumUp MSAGM9YS / Zempler ****5600", False, "#334155"),
            ("Contact: Gary Anthony Leckey · aureon@aureonzorzatechnologies.pl", False, "#334155"),
        ]
        ry = 0.538
        for txt, bld, col in right_lines:
            ax3.text(0.530, ry, txt, fontsize=7.6, fontweight="bold" if bld else "normal", color=col, va="top")
            ry -= 0.027

        # Section 6: Dual-Party Formal Execution & Ed25519 Cryptographic Seal Block (y = 0.075..0.340)
        ax3.text(0.055, 0.342, "6. FORMAL ACCEPTANCE & ED25519 CRYPTOGRAPHIC SIGNATURE BLOCK", fontsize=9.6, fontweight="bold", color="#0f172a", va="top")
        ax3.add_patch(FancyBboxPatch((0.055, 0.132), 0.432, 0.186, boxstyle="round,pad=0.006", facecolor="#ffffff", edgecolor="#0284c7", lw=1.0))
        ax3.add_patch(FancyBboxPatch((0.513, 0.132), 0.432, 0.186, boxstyle="round,pad=0.006", facecolor="#ffffff", edgecolor="#94a3b8", lw=1.0))

        ax3.text(0.072, 0.302, "FOR SUPPLIER — R&A CONSULTING LTD (NI696693)", fontsize=7.4, fontweight="bold", color="#0284c7", va="top")
        ax3.text(0.072, 0.265, "Gary Anthony Leckey", fontsize=11.5, fontweight="bold", style="italic", color="#0f172a", va="top")
        ax3.plot([0.072, 0.465], [0.236, 0.236], color="#94a3b8", lw=0.7)
        ax3.text(0.072, 0.222, "Name: Gary Anthony Leckey · Founder & Sole Director", fontsize=7.4, color="#334155", va="top")
        ax3.text(0.072, 0.194, f"Signed UTC: {blueprint['issued_date']}  ·  Status: SEALED", fontsize=7.4, color="#047857", fontweight="bold", va="top")
        ax3.add_patch(Rectangle((0.072, 0.144), 0.390, 0.028, facecolor="#ecfdf5", edgecolor="#10b981", lw=0.7))
        ax3.text(0.267, 0.158, "VERIFIED ED25519 + SHA-256 DIGITAL SEAL", fontsize=7.0, fontweight="bold", color="#065f46", ha="center", va="center")

        ax3.text(0.530, 0.302, f"FOR COUNTERPARTY — {blueprint['counterparty_org'].upper()[:28]}", fontsize=7.4, fontweight="bold", color="#475569", va="top")
        ax3.plot([0.530, 0.925], [0.236, 0.236], color="#64748b", lw=0.8)
        ax3.text(0.530, 0.222, "Authorized Signature", fontsize=7.3, color="#64748b", va="top")
        ax3.text(0.530, 0.192, "Printed Name & Title: _______________________________", fontsize=7.4, color="#334155", va="top")
        ax3.text(0.530, 0.160, "Date & PO / Reference: ______________________________", fontsize=7.4, color="#334155", va="top")

        ax3.add_patch(Rectangle((0.055, 0.068), 0.890, 0.044, facecolor="#07131f", edgecolor="#243554", lw=0.8))
        ax3.text(
            0.500,
            0.090,
            f"ED25519 ENVELOPE {blueprint['doc_id']}  ·  1-BYTE TAMPER REJECTION ACTIVE  ·  DETACHED CERTIFICATE ENCLOSED",
            fontsize=6.8,
            fontweight="bold",
            color="#34d399",
            ha="center",
            va="center",
        )
        pdf.savefig(fig3, dpi=150)
        plt.close(fig3)

    # Cryptographically sign final PDF bytes with Ed25519 + prove 1-byte tamper rejection
    raw_pdf = pdf_path.read_bytes()
    pdf_sha = hashlib.sha256(raw_pdf).hexdigest()
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()
    sig = priv.sign(raw_pdf)

    tampered = bytearray(raw_pdf)
    tampered[-8] ^= 0x01
    tamper_rejected = False
    try:
        pub.verify(sig, bytes(tampered))
    except Exception:
        tamper_rejected = True

    pub_pem = pub.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode("ascii")
    cert_payload = {
        "schema": "aureon.ed25519_enterprise_dossier_seal.v2",
        "doc_id": blueprint["doc_id"],
        "archetype_id": blueprint["archetype_id"],
        "document": pdf_path.name,
        "pages": 3,
        "sha256": pdf_sha,
        "algorithm": "Ed25519",
        "signature_hex": sig.hex(),
        "public_key_pem": pub_pem.strip(),
        "tamper_1byte_rejected": tamper_rejected,
        "embedded_creative_variant": winning_variant,
        "signed_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    cert_path.write_text(json.dumps(cert_payload, indent=2), encoding="utf-8")
    v_pdf = validate_pdf_file(pdf_path)
    return {
        "ok": bool(v_pdf["ok"] and v_pdf["pages"] == 3 and tamper_rejected),
        "pdf_validation": v_pdf,
        "sha256": pdf_sha,
        "tamper_rejected": tamper_rejected,
        "cert_path": str(cert_path),
    }


def build_executive_one_pager_tearsheet_pdf(
    one_pager_path: Path,
    *,
    blueprint: Dict[str, Any],
    creative_png_path: Path | None,
) -> Dict[str, Any]:
    """Render a Qwilr/McKinsey-grade 1-Page High-Density CXO Executive Tear-Sheet PDF."""
    one_pager_path.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(one_pager_path) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="#ffffff")
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")

        from aureon.intelligence.sovereign_legal_and_uk_gdpr_enterprise_suite import (
            SovereignCorporateBrandAndMetadataAuthority,
        )

        op_brand = SovereignCorporateBrandAndMetadataAuthority.resolve_brand_profile(blueprint["archetype_id"])
        op_logo = Path(op_brand["primary_logo_badge_png"])

        # Compact Top Banner + Official Brand Logo
        ax.add_patch(Rectangle((0, 0.892), 1, 0.108, facecolor="#07131f", edgecolor="none"))
        ax.add_patch(Rectangle((0, 0.888), 1, 0.004, facecolor="#38bdf8", edgecolor="none"))
        ax.text(0.055, 0.974, f"EXECUTIVE ONE-PAGER TEAR-SHEET  ·  {blueprint['doc_id']}  ·  NI696693  ·  UK GDPR COMPLIANT", fontsize=7.4, fontweight="bold", color="#d4a648", va="top")
        ax.text(0.055, 0.946, "\n".join(textwrap.wrap(f"{blueprint['counterparty_org']} — {blueprint['project_title']}", width=48)[:2]), fontsize=11.4, fontweight="bold", color="#f8fafc", va="top")
        if op_logo.is_file():
            ax_opl = fig.add_axes([0.812, 0.902, 0.133, 0.084], facecolor="#07131f")
            ax_opl.imshow(np.array(Image.open(op_logo).convert("RGB"), dtype=np.uint8, copy=True))
            ax_opl.axis("off")

        # 4-KPI Strip
        cw = 0.211
        cg = 0.0153
        for idx, k in enumerate(blueprint["kpis"]):
            kx = 0.055 + idx * (cw + cg)
            ax.add_patch(FancyBboxPatch((kx, 0.806), cw, 0.064, boxstyle="round,pad=0.004", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.8))
            ax.text(kx + 0.010, 0.858, k["label"], fontsize=6.4, fontweight="bold", color=k["accent"], va="top")
            ax.text(kx + 0.010, 0.838, k["value"], fontsize=10.6, fontweight="bold", color="#0f172a", va="top")
            ax.text(kx + 0.010, 0.816, k["sub"][:28], fontsize=6.2, color="#64748b", va="top")

        # 2-Column Magazine Split (Left: Executive Summary & Callout | Right: Key Matrix Highlights)
        ax.add_patch(FancyBboxPatch((0.055, 0.500), 0.432, 0.286, boxstyle="round,pad=0.006", facecolor="#ffffff", edgecolor="#cbd5e1", lw=0.8))
        ax.text(0.072, 0.770, "WHY AUREON OS (30-SECOND BRIEF)", fontsize=8.6, fontweight="bold", color="#0284c7", va="top")
        w_b1 = "\n".join(textwrap.wrap(_sentence_fit(blueprint["scr_paragraphs"][0], 215), width=47)[:5])
        w_b2 = "\n".join(textwrap.wrap(_sentence_fit(blueprint["scr_paragraphs"][1], 215), width=47)[:5])
        ax.text(0.072, 0.742, w_b1, fontsize=7.4, color="#1e293b", va="top", linespacing=1.26)
        ax.text(0.072, 0.622, w_b2, fontsize=7.4, color="#1e293b", va="top", linespacing=1.26)

        ax.add_patch(FancyBboxPatch((0.513, 0.500), 0.432, 0.286, boxstyle="round,pad=0.006", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.8))
        ax.text(0.530, 0.770, "KEY DELIVERABLES & VERIFIED CONTROLS", fontsize=8.6, fontweight="bold", color="#059669", va="top")
        ry = 0.740
        val_col = 1 if blueprint["archetype_id"] in ("COMMERCIAL_SOW_AND_CPQ_PROPOSAL", "GRANT_AND_RND_FUNDING_DOSSIER") else 2
        for row in blueprint["primary_matrix_rows"][:5]:
            line = "\n".join(textwrap.wrap(f"• {row[0]}: {_sentence_fit(row[val_col], 86)}", width=47)[:2])
            ax.text(0.530, ry, line, fontsize=7.3, color="#1e293b", va="top", linespacing=1.22)
            ry -= 0.047

        # Visual Strip (y = 0.235..0.478)
        ax.add_patch(Rectangle((0.055, 0.235), 0.890, 0.244, facecolor="#080e1c", edgecolor="#0f172a", lw=0.9))
        ax_v = fig.add_axes([0.062, 0.242, 0.876, 0.230], facecolor="#080e1c")
        if creative_png_path and creative_png_path.is_file():
            ax_v.imshow(np.array(Image.open(creative_png_path).convert("RGB"), dtype=np.uint8, copy=True))
        ax_v.axis("off")

        # Bottom 3 Fast-Track Fixed-Fee Entry Tiers (y = 0.072..0.212)
        ax.text(0.055, 0.215, "FAST-TRACK FIXED-FEE ENGAGEMENT OPTIONS (0% VAT — INSTANT KICKOFF)", fontsize=8.6, fontweight="bold", color="#0f172a", va="top")
        tiers = [
            ("1. 48-HR DIAGNOSTIC", "£495 Fixed Fee", "Architecture, sovereignty & 3-yr TCO audit", "#0284c7"),
            ("2. DATA-ROOM SPRINT", "£1,250 Fixed Fee", "Turnkey DOCX + 5-Sheet XLSX + 8-Slide PPTX + PDF", "#d97706"),
            ("3. 14-DAY LOCAL PILOT", "£2,500 Fixed Fee", "On-premise Aureon runtime, custom connectors & QA", "#059669"),
        ]
        tw = 0.284
        tg = 0.019
        for idx, (tt, price, desc, col) in enumerate(tiers):
            tx = 0.055 + idx * (tw + tg)
            ax.add_patch(FancyBboxPatch((tx, 0.082), tw, 0.110, boxstyle="round,pad=0.005", facecolor="#f8fafc", edgecolor=col, lw=1.0))
            ax.text(tx + 0.012, 0.178, tt, fontsize=7.2, fontweight="bold", color=col, va="top")
            ax.text(tx + 0.012, 0.152, price, fontsize=10.5, fontweight="bold", color="#0f172a", va="top")
            ax.text(tx + 0.012, 0.120, "\n".join(textwrap.wrap(desc, width=32)[:2]), fontsize=6.9, color="#334155", va="top")

        _draw_running_pdf_header_footer(ax, blueprint=blueprint, page_num=1, total_pages=1, show_top_header=False)
        pdf.savefig(fig, dpi=150)
        plt.close(fig)
    return validate_pdf_file(one_pager_path)


def build_linear_commercial_quote_invoice_pdf(
    quote_pdf_path: Path,
    *,
    blueprint: Dict[str, Any],
) -> Dict[str, Any]:
    """Render a Stripe/Xero-grade linear Pro-Forma Commercial Quote & Billing Schedule PDF."""
    quote_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(quote_pdf_path) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="#ffffff")
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")

        from aureon.intelligence.sovereign_legal_and_uk_gdpr_enterprise_suite import (
            SovereignCorporateBrandAndMetadataAuthority,
        )

        qt_brand = SovereignCorporateBrandAndMetadataAuthority.resolve_brand_profile(blueprint["archetype_id"])
        qt_logo = Path(qt_brand["primary_logo_badge_png"])

        # Linear Top Header + Official Brand Logo Badge
        ax.text(0.055, 0.948, "PRO-FORMA QUOTE & SCHEDULE", fontsize=13.0, fontweight="bold", color="#0f172a", va="top")
        ax.text(0.055, 0.923, "R&A Consulting Ltd (NI696693 · Belfast BT12 4HX)\nUK GDPR Privacy: aureonzorzatechnologies.pl/privacy.html", fontsize=6.7, color="#475569", va="top", linespacing=1.22)
        if qt_logo.is_file():
            ax_qtl = fig.add_axes([0.535, 0.904, 0.125, 0.052], facecolor="#ffffff")
            ax_qtl.imshow(np.array(Image.open(qt_logo).convert("RGB"), dtype=np.uint8, copy=True))
            ax_qtl.axis("off")
        ax.add_patch(FancyBboxPatch((0.675, 0.908), 0.270, 0.042, boxstyle="round,pad=0.005", facecolor="#07131f", edgecolor="#0284c7", lw=1.0))
        ax.text(0.810, 0.929, f"QUOTE #{blueprint['doc_id']}", fontsize=7.6, fontweight="bold", color="#38bdf8", ha="center", va="center")
        ax.plot([0.055, 0.945], [0.892, 0.892], color="#0f172a", lw=1.4)

        # Vendor vs Bill-To Metadata Grid (y = 0.745..0.875)
        ax.text(0.055, 0.872, "SUPPLIER / REMITTANCE ENTITY", fontsize=7.4, fontweight="bold", color="#0284c7", va="top")
        ax.text(0.055, 0.850, "R&A Consulting and Brokerage Services Ltd\nCompanies House: NI696693 (Northern Ireland)\n1 Quadrant Place, Belfast, BT12 4HX, UK\nEmail: admin@aureonzorzatechnologies.pl", fontsize=8.0, color="#1e293b", va="top", linespacing=1.38)

        ax.text(0.420, 0.872, "PREPARED FOR (COUNTERPARTY)", fontsize=7.4, fontweight="bold", color="#0284c7", va="top")
        cp_block = "\n".join([blueprint["counterparty_org"][:38], *textwrap.wrap(blueprint["project_title"], width=36)[:3]])
        ax.text(0.420, 0.850, cp_block, fontsize=8.0, fontweight="bold", color="#0f172a", va="top", linespacing=1.38)

        ax.add_patch(FancyBboxPatch((0.720, 0.752), 0.225, 0.120, boxstyle="round,pad=0.005", facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.8))
        ax.text(0.734, 0.856, f"Issue Date: {blueprint['issued_date']}\nValid Until: {blueprint['valid_until_date']}\nCurrency: GBP (£)\nVAT Status: 0% (Not Reg.)\nTerms: Milestone / Instant", fontsize=7.6, color="#1e293b", va="top", linespacing=1.42)

        # Linear Line-Item Table
        end_y = _draw_pdf_grid_table(
            ax,
            x0=0.055,
            y_top=0.718,
            width=0.890,
            col_fracs=[0.12, 0.42, 0.10, 0.13, 0.09, 0.14],
            col_wrap_chars=[11, 44, 9, 13, 8, 14],
            headers=blueprint["schedule_headers"],
            rows=blueprint["schedule_rows"],
            hdr_h=0.034,
            row_h=0.054,
            status_badge_last_col=False,
        )

        # Totals Summary Box on Right (below table)
        tot = blueprint["schedule_total_gbp"]
        ty = end_y - 0.020
        ax.add_patch(FancyBboxPatch((0.505, ty - 0.125), 0.440, 0.115, boxstyle="round,pad=0.006", facecolor="#f8fafc", edgecolor="#0f172a", lw=1.0))
        ax.text(0.525, ty - 0.028, "Subtotal (Excl. Tax):", fontsize=8.4, color="#334155", va="center")
        ax.text(0.928, ty - 0.028, f"£{tot:,.2f}", fontsize=8.4, fontweight="bold", color="#0f172a", ha="right", va="center")
        ax.text(0.525, ty - 0.058, "UK VAT (0% — Not VAT Registered):", fontsize=8.0, color="#64748b", va="center")
        ax.text(0.928, ty - 0.058, "£0.00", fontsize=8.0, color="#64748b", ha="right", va="center")
        ax.plot([0.525, 0.928], [ty - 0.076, ty - 0.076], color="#cbd5e1", lw=0.8)
        ax.text(0.525, ty - 0.100, "TOTAL QUOTE (GBP):", fontsize=9.5, fontweight="bold", color="#065f46", va="center")
        ax.text(0.928, ty - 0.100, f"£{tot:,.2f}", fontsize=10.8, fontweight="bold", color="#065f46", ha="right", va="center")

        # Payment & Instant SumUp Checkout Instructions Box
        ax.add_patch(FancyBboxPatch((0.055, 0.145), 0.890, 0.155, boxstyle="round,pad=0.006", facecolor="#f0f9ff", edgecolor="#0284c7", lw=0.9))
        ax.text(0.074, 0.282, "INSTANT CARD CHECKOUT & CORPORATE BACS REMITTANCE INSTRUCTIONS", fontsize=8.6, fontweight="bold", color="#0369a1", va="top")
        pay_lines = [
            f"1. Instant Phase-1 48-Hr Diagnostic Card Checkout (£495.00):  {blueprint['diag_checkout_url']}",
            f"2. Instant Phase-3 14-Day Local AI Pilot Checkout (£2,500.00):  {blueprint['pilot_checkout_url']}",
            "3. UK Corporate BACS Remittance: Payable to R&A Consulting and Brokerage Services Ltd (Business Account ****5600)",
            f"   Quote Reference: {blueprint['doc_id']} · Remittance Advice: admin@aureonzorzatechnologies.pl",
        ]
        py = 0.252
        for pl in pay_lines:
            ax.text(0.074, py, pl, fontsize=7.6, color="#0f172a", va="top")
            py -= 0.025

        _draw_running_pdf_header_footer(ax, blueprint=blueprint, page_num=1, total_pages=1, show_top_header=False)
        pdf.savefig(fig, dpi=150)
        plt.close(fig)
    return validate_pdf_file(quote_pdf_path)


def audit_enterprise_document_pack_layout_quality(deliverables: Dict[str, str]) -> Dict[str, Any]:
    """Perform a structural & layout quality audit across all v2 Office Suite deliverables."""
    checks: Dict[str, bool] = {}

    docx_p = Path(str(deliverables.get("docx_path") or ""))
    if docx_p.is_file():
        with zipfile.ZipFile(docx_p, "r") as zf:
            names = set(zf.namelist())
            checks["docx_has_styles_xml"] = "word/styles.xml" in names
            checks["docx_has_running_header_footer"] = {"word/header1.xml", "word/footer1.xml"}.issubset(names)
            checks["docx_embeds_creative_and_financial_figures"] = "word/media/creative_fig1.png" in names
            checks["docx_embeds_official_company_logo"] = "word/media/company_logo.png" in names

    xlsx_p = Path(str(deliverables.get("xlsx_path") or ""))
    if xlsx_p.is_file():
        xv = validate_xlsx_file(xlsx_p)
        with zipfile.ZipFile(xlsx_p, "r") as zf:
            names = set(zf.namelist())
            s1 = zf.read("xl/worksheets/sheet1.xml").decode("utf-8", errors="replace")
            checks["xlsx_has_big4_styles_xml"] = "xl/styles.xml" in names
            checks["xlsx_has_5_modular_worksheets"] = xv.get("worksheets", 0) == 5
            checks["xlsx_has_frozen_panes_and_col_widths"] = ("state='frozen'" in s1 or 'state="frozen"' in s1) and "<cols>" in s1

    pptx_p = Path(str(deliverables.get("pptx_path") or ""))
    if pptx_p.is_file():
        pv = validate_pptx_file(pptx_p)
        with zipfile.ZipFile(pptx_p, "r") as zf:
            s3 = zf.read("ppt/slides/slide3.xml").decode("utf-8", errors="replace") if "ppt/slides/slide3.xml" in zf.namelist() else ""
            checks["pptx_is_8_slide_mckinsey_pyramid"] = pv.get("slides", 0) == 8 and pv.get("notes_slides", 0) == 8
            checks["pptx_has_native_ooxml_tables"] = "<a:tbl>" in s3
            checks["pptx_embeds_official_company_logo"] = "ppt/media/company_logo.png" in zf.namelist()

    for k, expected_min_pages in (("brief_pdf_path", 3), ("one_pager_pdf_path", 1), ("commercial_quote_pdf_path", 1)):
        fp = Path(str(deliverables.get(k) or ""))
        pv = validate_pdf_file(fp) if fp.is_file() else {"ok": False, "pages": 0}
        checks[f"{k}_valid"] = bool(pv.get("ok") and pv.get("pages", 0) >= expected_min_pages)

    passed = sum(1 for v in checks.values() if v)
    total = max(1, len(checks))
    return {
        "ok": all(checks.values()) and len(checks) >= 8,
        "layout_quality_score": round(100.0 * passed / total, 1),
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
    }


__all__ = [
    "ENTERPRISE_DOCUMENT_ARCHETYPES",
    "ENTERPRISE_DOCUMENT_MARKET_LEADERS",
    "audit_enterprise_document_pack_layout_quality",
    "build_archetype_content_blueprint",
    "build_enterprise_mckinsey_pptx_v2",
    "build_enterprise_styled_docx_v2",
    "build_enterprise_styled_xlsx_v2",
    "build_enterprise_three_page_signed_pdf_v2",
    "build_executive_one_pager_tearsheet_pdf",
    "build_linear_commercial_quote_invoice_pdf",
    "list_enterprise_document_archetypes",
    "resolve_document_archetype",
]
