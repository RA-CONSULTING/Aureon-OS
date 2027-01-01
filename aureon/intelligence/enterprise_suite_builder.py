#!/usr/bin/env python3
"""Enterprise Multi-Application Business OS & CRM SaaS Generator for Aureon-OS.

Generates a complete, locally hosted, zero-cloud 10-Application Enterprise Business Suite
& CRM SaaS tailored to ANY user's company metadata (extracted from plain-English Guided
Build Interview replies, direct prompts, or structured JSON/Markdown company profiles):

  1. Executive Command Center      (Company Identity Hero, 6 live KPIs, 2 interactive SVG charts, Audit Feed)
  2. CRM Accounts & Contacts       (Search, segment filters, CRUD modals, status cycling, CSV export)
  3. Sales & Brokerage Pipeline    (5-stage interactive Kanban board with weighted forecast & stage advance)
  4. Grants & Funding War Room     (Non-dilutive bids, compute awards, readiness meters, status transitions)
  5. Invoicing & VAT Ledger        (Auto-VAT math, Net/VAT/Gross rollup, Draft -> Sent -> Paid workflow)
  6. Projects & Milestones         (Delivery portfolio, progress controls, budgets & target dates)
  7. Evidence & Compliance Vault   (Contracts, NDAs, IP Ring-Fence, SHA-256 receipts, human review gates)
  8. Client Support & Ops Desk     (Priority-coded ticketing queue with Open -> In Progress -> Resolved)
  9. Team & Operations Hub         (Roster cards + interactive task board with completion toggles)
 10. System Schematic & Live API   (7-Layer Schematic, Polyglot Stack, Live API Tester, Theme & JSON Backup)

Follows Modern Web Guidance (native `<dialog closedby="any">` + backdrop scroll containment,
`light-dark()` + `<meta name="color-scheme">` 3-state theme, container-queried responsive
tables, semantic `<nav aria-current="page">`, and zero-XSS DOM/SVG construction).

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import re
from pathlib import Path
from typing import Any, Dict

from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_css_addons as _f500_css_ext,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_db_extension_py as _f500_db_ext,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_dialogs_html as _f500_dialogs_html,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_js_addons as _f500_js_ext,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_server_routes_get_py as _f500_srv_get,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_server_routes_patch_py as _f500_srv_patch,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_server_routes_post_py as _f500_srv_post,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_sidebar_nav_html as _f500_nav_html,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_views_html as _f500_views_html,
)
from aureon.intelligence.enterprise_fortune500_extensions import (
    render_fortune500_walkthrough_markdown,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_css_addons as _pro_css_ext,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_db_extension_py as _pro_db_ext,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_dialogs_html as _pro_dialogs_html,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_js_addons as _pro_js_ext,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_server_routes_get_py as _pro_srv_get,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_server_routes_patch_py as _pro_srv_patch,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_server_routes_post_py as _pro_srv_post,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_sidebar_nav_html as _pro_nav_html,
)
from aureon.intelligence.enterprise_pro_extensions import (
    render_pro_views_and_dialogs_html as _pro_views_html,
)

_ENTERPRISE_SUITE_RE = re.compile(
    r"\b(?:full\s+crm\s+saas|fortune\s*500|corporate\s+(?:business|system|saas|suite|os|platform)|"
    r"business\s+corporate|enterprise\s+(?:crm|business|suite|platform|os|saas)|"
    r"business\s+software(?:\s+solution|\s+suite)?|complete\s+(?:crm|business)\s+(?:saas|suite|software|platform)|"
    r"full\s+company\s+(?:crm|software|suite|saas|os)|multi[- ]?app(?:lication)?\s+(?:business|crm|saas)|"
    r"all[- ]?in[- ]?one\s+(?:crm|business|saas)|grants?\s+war\s+room|vat\s+invoicing|compliance\s+vault)\b",
    re.I,
)


def is_enterprise_business_suite_request(prompt: str, build_context: Dict[str, Any] | None = None) -> bool:
    """Return True when the build should materialize the full 10-App Enterprise Business OS & CRM SaaS."""
    ctx = build_context or {}
    if ctx.get("enterprise_suite"):
        return True
    if ctx.get("company_profile") and isinstance(ctx.get("company_profile"), dict):
        return True
    low = (prompt or "").lower()
    if _ENTERPRISE_SUITE_RE.search(low):
        return True
    # Trigger if the user requested 3+ distinct business modules in one app
    module_hits = sum(
        1
        for pat in (
            r"\bcrm\b|\bcontacts?\b",
            r"\bpipeline\b|\bbrokerage\b|\bdeals?\b",
            r"\bgrants?\b|\bfunding\b|\btenders?\b",
            r"\binvoic|\bvat\b|\baccounting\b|\bledger\b",
            r"\bprojects?\b|\bmilestones?\b",
            r"\bcontracts?\b|\bcompliance\b|\bevidence\b|\bnda\b",
            r"\btickets?\b|\bhelpdesk\b|\bsupport\s+desk\b",
            r"\bteam\b|\bhr\b|\btasks?\b",
        )
        if re.search(pat, low)
    )
    return module_hits >= 3


def _redact_sensitive_text(text: str) -> str:
    """Mask accidental sort codes, raw bank account numbers, or raw UTR/VAT strings."""
    s = str(text or "")
    s = re.sub(r"\b\d{2}-\d{2}-\d{2}\b", "**-**-**", s)
    s = re.sub(r"\b(?:acct|account|utr|vat)\s*[:#]?\s*\d{6,12}\b", "[REDACTED]", s, flags=re.I)
    return s


def _sanitize_profile(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize and sanitize a company profile dictionary."""
    out: Dict[str, Any] = {}
    for k, v in (raw or {}).items():
        if isinstance(v, str):
            out[k] = _redact_sensitive_text(v)
        elif isinstance(v, list):
            clean_list = []
            for item in v:
                if isinstance(item, str):
                    clean_list.append(_redact_sensitive_text(item))
                elif isinstance(item, (list, tuple)):
                    clean_list.append([_redact_sensitive_text(x) if isinstance(x, str) else x for x in item])
                else:
                    clean_list.append(item)
            out[k] = clean_list
        else:
            out[k] = v
    return out


def _detect_currency(prompt: str, profile: Dict[str, Any]) -> tuple[str, str]:
    if profile.get("currency_symbol") and profile.get("currency_code"):
        return str(profile["currency_symbol"]), str(profile["currency_code"])
    low = (prompt or "").lower()
    if "£" in prompt or re.search(r"\b(?:gbp|pounds?|sterling|belfast|northern\s+ireland|uk|vat|hmrc|ukri|innovate\s+uk)\b", low):
        return "£", "GBP"
    if "€" in prompt or re.search(r"\b(?:eur|euros?|dublin|ireland|eu)\b", low):
        return "€", "EUR"
    return "$", "USD"


def build_enterprise_company_spec(
    prompt: str,
    *,
    vertical: Dict[str, Any],
    build_context: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Assemble a rich, hydrated Enterprise Business OS specification from context, metadata file, or prompt."""
    ctx = build_context or {}
    loaded: Dict[str, Any] = {}

    # 1. Load structured metadata file if referenced in context or prompt
    meta_path_str = str(ctx.get("metadata_file") or "").strip()
    if not meta_path_str:
        m_path = re.search(r"([A-Za-z]:\\[^\s\"']+\.json|[\w./\\-]+\.json)", prompt or "")
        if m_path:
            meta_path_str = m_path.group(1)
    if meta_path_str:
        p = Path(meta_path_str)
        if p.is_file():
            try:
                parsed = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    loaded = _sanitize_profile(parsed)
            except Exception:
                pass

    # Merge explicit company_profile dict from Guided Build Interviewer on top
    if isinstance(ctx.get("company_profile"), dict):
        loaded.update(_sanitize_profile(ctx["company_profile"]))

    cur_sym, cur_code = _detect_currency(prompt, loaded)
    legal_name = str(loaded.get("legal_name") or ctx.get("brand_or_title") or vertical.get("title") or "Aureon Enterprise Suite").strip()
    trading_name = str(loaded.get("trading_name") or legal_name).strip()
    company_number = str(loaded.get("company_number") or "REGISTERED-ENT").strip()
    location = str(loaded.get("location") or ("Belfast, Northern Ireland, UK" if cur_code == "GBP" else "Global Operations")).strip()
    director = str(loaded.get("director") or "Managing Director").strip()
    website = str(loaded.get("website") or "local.enterprise.suite").strip()
    email = str(loaded.get("email") or "ops@enterprise.local").strip()
    vat_rate = int(loaded.get("vat_rate_pct") if loaded.get("vat_rate_pct") is not None else (20 if cur_code == "GBP" else 0))
    fy_turnover = float(loaded.get("fy2026_turnover") or loaded.get("fy_turnover") or 120000)
    fy_profit = float(loaded.get("fy2026_profit") or loaded.get("fy_profit") or 64000)

    badges = list(loaded.get("recognition_badges") or [
        f"Reg: {company_number}",
        f"{cur_code} Multi-App ERP & CRM",
        "100% Local SQLite WAL + SHA-256 Audit",
        "Zero External Cloud Dependencies",
    ])
    divisions = list(loaded.get("divisions") or [
        "Core Advisory & Commercial Sales",
        "SaaS Platform & Product Engineering",
        "Grants, Partnerships & Growth",
        "Compliance, Governance & Operations",
    ])

    contacts = list(loaded.get("contacts") or [
        [director, legal_name, email, "Executive Director", "Executive", director.split()[0]],
        ["Operations Lead", legal_name, "ops@enterprise.local", "Delivery & Client Success", "Team", director.split()[0]],
        ["Strategic Client A", "Northstar Industries Ltd", "procurement@northstar.example", "Enterprise Account", "Client", director.split()[0]],
        ["Channel Partner B", "Harbour Advisory Group", "partners@harbour.example", "Brokerage & Referral Partner", "Partner", director.split()[0]],
        ["Enterprise Prospect C", "Apex Precision Systems", "cto@apexprecision.example", "Pilot Evaluation", "Prospect", director.split()[0]],
    ])
    deals = list(loaded.get("deals") or [
        [f"{trading_name} — Enterprise Platform License", "Northstar Industries Ltd", 48000, "Proposal", 75, divisions[0], director.split()[0]],
        ["Advisory & Automation Implementation", "Harbour Advisory Group", 32500, "Negotiation", 80, divisions[1 % len(divisions)], director.split()[0]],
        ["Multi-Site Annual Support Retainer", "Apex Precision Systems", 65000, "Qualified", 55, divisions[0], director.split()[0]],
        ["Q1 Core Consulting & Brokerage Mandate", legal_name, int(fy_turnover), "Won", 100, divisions[0], director.split()[0]],
    ])
    grants = list(loaded.get("grants") or [
        ["Innovation Feasibility Grant — Phase 1", "National Innovation Agency", f"{trading_name} Core Platform R&D", 250000, "Drafting", "APP-1001", "2027-02-28", 85, director.split()[0]],
        ["Export & Market Expansion Voucher", "Trade Support Council", "Cross-Border Commercial Rollout", 50000, "Submitted", "TRD-2044", "Under Review", 95, director.split()[0]],
        ["Scale-Up Innovation Loan Facility", "Growth Finance Board", "Working Capital & Hiring", 300000, "Planned", "LN-3090", "Rolling", 70, director.split()[0]],
    ])
    invoices = list(loaded.get("invoices") or [
        ["INV-2026-101", "Northstar Industries Ltd", "Phase 1 Diagnostic & Architecture Sprint", 14500, vat_rate, "Paid", "2026-12-01", director.split()[0]],
        ["INV-2026-102", "Harbour Advisory Group", "Commercial Integration & Automation Setup", 18250, vat_rate, "Sent", "2027-01-15", director.split()[0]],
        ["INV-2026-103", "Apex Precision Systems", "Enterprise Platform Pilot Milestone 1", 12000, vat_rate, "Draft", "2027-02-01", director.split()[0]],
    ])
    projects = list(loaded.get("projects") or [
        [f"{trading_name} Core Platform v1.0", divisions[0], "Internal / Flagship", "Beta Hardening", 80, 60000, "2027-03-01", director.split()[0]],
        ["Client Portal & Automation Rollout", divisions[1 % len(divisions)], "Northstar Industries Ltd", "Active", 65, 48000, "2027-04-15", director.split()[0]],
        ["Compliance & Evidence Reporting Engine", divisions[-1], "Harbour Advisory Group", "Planning", 40, 35000, "2027-05-30", director.split()[0]],
    ])
    contracts = list(loaded.get("contracts") or [
        [f"Statutory Annual Accounts — {company_number}", "Corporate Filing", "Companies Registry", "Approved", "a7eeae0d87bec885e8151b2d3ea68b439903768bff3f30d904958b56b70d27f7", director.split()[0]],
        ["Master Service Agreement & Mutual NDA", "Client NDA", "Northstar Industries Ltd", "Approved", "0bf94b7ec905ec1f283b112adccb87d6a52f6e07ebd047da57189eaa07e8dfe8", director.split()[0]],
        ["IP Ownership & Commercial Licensing Ring-Fence", "IP Governance", legal_name, "Pending Review", "74f59101caaa29db19ace7dd2ef732d391513dbcd3249df822f0de0692f276d5", director.split()[0]],
    ])
    tickets = list(loaded.get("tickets") or [
        ["TKT-1001", "Northstar Industries Ltd", "Enable automated CSV/JSON monthly executive reports", "Feature", "High", "In Progress", director.split()[0]],
        ["TKT-1002", "Internal Compliance", "Review upcoming annual filing & commercial insurance renewal", "Compliance", "Critical", "Open", director.split()[0]],
        ["TKT-1003", "Harbour Advisory Group", "Verify webhook alert delivery for pipeline transitions", "Support", "Medium", "Resolved", director.split()[0]],
    ])
    team_tasks = list(loaded.get("team_tasks") or [
        [director, "Director & Lead Architect", "Executive", "Review Q1 sales pipeline, VAT invoices, and grant deadlines", "In Progress", "High", "2027-01-18"],
        ["Operations Lead", "Delivery Manager", "Operations", "Finalize client onboarding checklist and SLA metrics", "Pending", "Medium", "2027-01-25"],
        ["Aureon Governance Engine", "Automated QA", "Assurance", "Confirm Stage-0 AST audit, native binaries, and SQLite backups", "Done", "High", "2026-12-31"],
    ])
    activities = list(loaded.get("activities") or [
        ["Suite Initialized", f"Provisioned 10-App Enterprise Business OS for {legal_name} ({trading_name})", "Aureon"],
        ["Pipeline Synced", f"Loaded {len(deals)} active deals, {len(grants)} funding bids, and {len(invoices)} ledger invoices", "Aureon"],
    ])

    stages = ["Lead", "Qualified", "Proposal", "Negotiation", "Won"]

    return {
        "legal_name": legal_name,
        "trading_name": trading_name,
        "research_arm": str(loaded.get("research_arm") or ""),
        "commercial_brand": str(loaded.get("commercial_brand") or ""),
        "company_number": company_number,
        "incorporated": str(loaded.get("incorporated") or ""),
        "location": location,
        "director": director,
        "director_orcid": str(loaded.get("director_orcid") or ""),
        "technical_coordinator": str(loaded.get("technical_coordinator") or ""),
        "website": website,
        "email": email,
        "eu_pic": str(loaded.get("eu_pic") or ""),
        "currency_symbol": cur_sym,
        "currency_code": cur_code,
        "vat_rate_pct": vat_rate,
        "fy2026_turnover": fy_turnover,
        "fy2026_profit": fy_profit,
        "recognition_badges": badges,
        "divisions": divisions,
        "stages": stages,
        "contacts": contacts,
        "deals": deals,
        "grants": grants,
        "invoices": invoices,
        "projects": projects,
        "contracts": contracts,
        "tickets": tickets,
        "team_tasks": team_tasks,
        "activities": activities,
    }


def render_enterprise_database_py(spec: Dict[str, Any]) -> str:
    """Render a 10-table SQLite WAL relational persistence engine (backward-compatible with AppDatabase)."""
    spec_repr = repr(spec)
    return f'''"""Enterprise 10-Table SQLite WAL Persistence Engine for {spec["legal_name"]} ({spec["trading_name"]})."""

from __future__ import annotations

import contextlib
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sqlite3
from typing import Any, Dict, Iterator, List, Tuple

SPEC: Dict[str, Any] = {spec_repr}
STAGES: List[str] = list(SPEC["stages"])
GRANT_STATUSES: List[str] = ["Planned", "Drafting", "Submitted", "Awarded"]
INVOICE_STATUSES: List[str] = ["Draft", "Sent", "Paid"]
TICKET_STATUSES: List[str] = ["Open", "In Progress", "Resolved"]
CURRENCY_SYMBOL: str = str(SPEC["currency_symbol"])
CURRENCY_CODE: str = str(SPEC["currency_code"])


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _sha256_receipt(*parts: Any) -> str:
    raw = "|".join(str(p or "") for p in parts).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class AppDatabase:
    """10-Table Enterprise Business OS & CRM SaaS SQLite WAL Store (zero external dependencies)."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS company_profile (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    legal_name TEXT NOT NULL,
                    trading_name TEXT NOT NULL,
                    research_arm TEXT NOT NULL DEFAULT '',
                    commercial_brand TEXT NOT NULL DEFAULT '',
                    company_number TEXT NOT NULL DEFAULT '',
                    incorporated TEXT NOT NULL DEFAULT '',
                    location TEXT NOT NULL DEFAULT '',
                    director TEXT NOT NULL DEFAULT '',
                    director_orcid TEXT NOT NULL DEFAULT '',
                    technical_coordinator TEXT NOT NULL DEFAULT '',
                    website TEXT NOT NULL DEFAULT '',
                    email TEXT NOT NULL DEFAULT '',
                    eu_pic TEXT NOT NULL DEFAULT '',
                    currency_symbol TEXT NOT NULL DEFAULT '£',
                    currency_code TEXT NOT NULL DEFAULT 'GBP',
                    vat_rate_pct INTEGER NOT NULL DEFAULT 20,
                    fy_turnover REAL NOT NULL DEFAULT 0,
                    fy_profit REAL NOT NULL DEFAULT 0,
                    badges_json TEXT NOT NULL DEFAULT '[]',
                    divisions_json TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    company TEXT NOT NULL DEFAULT '',
                    email TEXT NOT NULL DEFAULT '',
                    phone TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Active',
                    owner TEXT NOT NULL DEFAULT 'Owner',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS pipeline_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    account TEXT NOT NULL DEFAULT '',
                    value_usd REAL NOT NULL DEFAULT 0,
                    stage TEXT NOT NULL,
                    probability INTEGER NOT NULL DEFAULT 50,
                    division TEXT NOT NULL DEFAULT 'Core',
                    owner TEXT NOT NULL DEFAULT 'Owner',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS grants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    funder TEXT NOT NULL DEFAULT '',
                    scope TEXT NOT NULL DEFAULT '',
                    ask_amount REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'Planned',
                    portal_ref TEXT NOT NULL DEFAULT '',
                    deadline TEXT NOT NULL DEFAULT '',
                    readiness_pct INTEGER NOT NULL DEFAULT 50,
                    owner TEXT NOT NULL DEFAULT 'Owner',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS invoices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_no TEXT NOT NULL,
                    client TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    net_amount REAL NOT NULL DEFAULT 0,
                    vat_rate REAL NOT NULL DEFAULT 20,
                    vat_amount REAL NOT NULL DEFAULT 0,
                    gross_amount REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'Draft',
                    due_date TEXT NOT NULL DEFAULT '',
                    owner TEXT NOT NULL DEFAULT 'Owner',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    division TEXT NOT NULL DEFAULT '',
                    client TEXT NOT NULL DEFAULT '',
                    phase TEXT NOT NULL DEFAULT 'Active',
                    progress_pct INTEGER NOT NULL DEFAULT 0,
                    budget REAL NOT NULL DEFAULT 0,
                    target_date TEXT NOT NULL DEFAULT '',
                    lead TEXT NOT NULL DEFAULT 'Owner',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS contracts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'Contract',
                    counterparty TEXT NOT NULL DEFAULT '',
                    review_status TEXT NOT NULL DEFAULT 'Pending Review',
                    sha256_hash TEXT NOT NULL,
                    owner TEXT NOT NULL DEFAULT 'Owner',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_code TEXT NOT NULL,
                    requester TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'Support',
                    priority TEXT NOT NULL DEFAULT 'Medium',
                    status TEXT NOT NULL DEFAULT 'Open',
                    assignee TEXT NOT NULL DEFAULT 'Owner',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS team_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    member_name TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT '',
                    department TEXT NOT NULL DEFAULT '',
                    task_title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending',
                    priority TEXT NOT NULL DEFAULT 'Medium',
                    due_date TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS activities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    actor TEXT NOT NULL DEFAULT 'System',
                    receipt_hash TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                """
            )
            now = _utc_now()
            import json as _json

            if int(conn.execute("SELECT COUNT(*) AS cnt FROM company_profile").fetchone()["cnt"]) == 0:
                conn.execute(
                    """
                    INSERT INTO company_profile (
                        id, legal_name, trading_name, research_arm, commercial_brand, company_number,
                        incorporated, location, director, director_orcid, technical_coordinator,
                        website, email, eu_pic, currency_symbol, currency_code, vat_rate_pct,
                        fy_turnover, fy_profit, badges_json, divisions_json, updated_at
                    ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        SPEC["legal_name"], SPEC["trading_name"], SPEC["research_arm"], SPEC["commercial_brand"],
                        SPEC["company_number"], SPEC["incorporated"], SPEC["location"], SPEC["director"],
                        SPEC["director_orcid"], SPEC["technical_coordinator"], SPEC["website"], SPEC["email"],
                        SPEC["eu_pic"], SPEC["currency_symbol"], SPEC["currency_code"], int(SPEC["vat_rate_pct"]),
                        float(SPEC["fy2026_turnover"]), float(SPEC["fy2026_profit"]),
                        _json.dumps(SPEC["recognition_badges"]), _json.dumps(SPEC["divisions"]), now,
                    ),
                )

            if int(conn.execute("SELECT COUNT(*) AS cnt FROM records").fetchone()["cnt"]) == 0:
                conn.executemany(
                    "INSERT INTO records (name, company, email, phone, status, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, d, e, f, now) for a, b, c, d, e, f in SPEC["contacts"]],
                )
            if int(conn.execute("SELECT COUNT(*) AS cnt FROM pipeline_items").fetchone()["cnt"]) == 0:
                conn.executemany(
                    "INSERT INTO pipeline_items (title, account, value_usd, stage, probability, division, owner, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, float(c), d, int(e), div, own, now) for a, b, c, d, e, div, own in SPEC["deals"]],
                )
            if int(conn.execute("SELECT COUNT(*) AS cnt FROM grants").fetchone()["cnt"]) == 0:
                conn.executemany(
                    "INSERT INTO grants (title, funder, scope, ask_amount, status, portal_ref, deadline, readiness_pct, owner, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, float(d), e, f, g, int(h), own, now) for a, b, c, d, e, f, g, h, own in SPEC["grants"]],
                )
            if int(conn.execute("SELECT COUNT(*) AS cnt FROM invoices").fetchone()["cnt"]) == 0:
                inv_rows = []
                for no, cl, desc, net, vr, st, due, own in SPEC["invoices"]:
                    net_f = float(net)
                    vr_f = float(vr)
                    vat_f = round(net_f * (vr_f / 100.0), 2)
                    gross_f = round(net_f + vat_f, 2)
                    inv_rows.append((no, cl, desc, net_f, vr_f, vat_f, gross_f, st, due, own, now))
                conn.executemany(
                    "INSERT INTO invoices (invoice_no, client, description, net_amount, vat_rate, vat_amount, gross_amount, status, due_date, owner, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    inv_rows,
                )
            if int(conn.execute("SELECT COUNT(*) AS cnt FROM projects").fetchone()["cnt"]) == 0:
                conn.executemany(
                    "INSERT INTO projects (name, division, client, phase, progress_pct, budget, target_date, lead, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, d, int(e), float(f), g, h, now) for a, b, c, d, e, f, g, h in SPEC["projects"]],
                )
            if int(conn.execute("SELECT COUNT(*) AS cnt FROM contracts").fetchone()["cnt"]) == 0:
                conn.executemany(
                    "INSERT INTO contracts (title, category, counterparty, review_status, sha256_hash, owner, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, d, h, own, now) for a, b, c, d, h, own in SPEC["contracts"]],
                )
            if int(conn.execute("SELECT COUNT(*) AS cnt FROM tickets").fetchone()["cnt"]) == 0:
                conn.executemany(
                    "INSERT INTO tickets (ticket_code, requester, subject, category, priority, status, assignee, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, d, e, f, g, now) for a, b, c, d, e, f, g in SPEC["tickets"]],
                )
            if int(conn.execute("SELECT COUNT(*) AS cnt FROM team_tasks").fetchone()["cnt"]) == 0:
                conn.executemany(
                    "INSERT INTO team_tasks (member_name, role, department, task_title, status, priority, due_date, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, d, e, f, g, now) for a, b, c, d, e, f, g in SPEC["team_tasks"]],
                )
            if int(conn.execute("SELECT COUNT(*) AS cnt FROM activities").fetchone()["cnt"]) == 0:
                conn.executemany(
                    "INSERT INTO activities (kind, summary, actor, receipt_hash, created_at) VALUES (?, ?, ?, ?, ?)",
                    [(a, b, c, _sha256_receipt(a, b, c, now)[:16], now) for a, b, c in SPEC["activities"]],
                )

    def _log(self, conn: sqlite3.Connection, kind: str, summary: str, actor: str, now: str) -> None:
        conn.execute(
            "INSERT INTO activities (kind, summary, actor, receipt_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (kind, summary, actor, _sha256_receipt(kind, summary, actor, now)[:16], now),
        )

    # ── Company Profile ──────────────────────────────────────────────────────
    def get_company_profile(self) -> Dict[str, Any]:
        import json as _json

        with self._connect() as conn:
            row = conn.execute("SELECT * FROM company_profile WHERE id = 1").fetchone()
        if not row:
            return dict(SPEC)
        d = dict(row)
        d["recognition_badges"] = _json.loads(d.pop("badges_json", "[]") or "[]")
        d["divisions"] = _json.loads(d.pop("divisions_json", "[]") or "[]")
        return d

    # ── CRM Contacts / Records ───────────────────────────────────────────────
    def list_records(self, query: str = "") -> List[Dict[str, Any]]:
        q = (query or "").strip().lower()
        with self._connect() as conn:
            if q:
                like = f"%{{q}}%"
                rows = conn.execute(
                    "SELECT * FROM records WHERE lower(name) LIKE ? OR lower(company) LIKE ? OR lower(email) LIKE ? OR lower(phone) LIKE ? OR lower(status) LIKE ? ORDER BY id DESC",
                    (like, like, like, like, like),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM records ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    def create_record(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise ValueError("Field 'name' is required")
        company = str(payload.get("company") or "").strip()
        email = str(payload.get("email") or "").strip()
        phone = str(payload.get("phone") or "").strip()
        status = str(payload.get("status") or "Client").strip() or "Client"
        owner = str(payload.get("owner") or "Gary").strip() or "Gary"
        now = _utc_now()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO records (name, company, email, phone, status, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (name, company, email, phone, status, owner, now),
            )
            rid = int(cur.lastrowid)
            self._log(conn, "CRM Contact Added", f"Added {{name}} ({{company or 'Unassigned'}} · {{status}})", owner, now)
            row = conn.execute("SELECT * FROM records WHERE id = ?", (rid,)).fetchone()
        return dict(row)

    def delete_record(self, record_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM records WHERE id = ?", (int(record_id),))
            return cur.rowcount > 0

    # ── Sales & Brokerage Pipeline ───────────────────────────────────────────
    def list_pipeline(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM pipeline_items ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    def create_pipeline_item(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        title = str(payload.get("title") or "").strip()
        if not title:
            raise ValueError("Field 'title' is required")
        account = str(payload.get("account") or "").strip()
        val = float(payload.get("value_usd") or payload.get("value") or 0.0)
        stage = str(payload.get("stage") or STAGES[0]).strip()
        if stage not in STAGES:
            stage = STAGES[0]
        probability = max(0, min(100, int(payload.get("probability") or 50)))
        division = str(payload.get("division") or (SPEC["divisions"][0] if SPEC["divisions"] else "Core")).strip()
        owner = str(payload.get("owner") or "Gary").strip() or "Gary"
        now = _utc_now()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO pipeline_items (title, account, value_usd, stage, probability, division, owner, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (title, account, val, stage, probability, division, owner, now),
            )
            pid = int(cur.lastrowid)
            self._log(conn, "Deal Created", f"Created '{{title}}' ({{stage}}, {{CURRENCY_SYMBOL}}{{val:,.0f}})", owner, now)
            row = conn.execute("SELECT * FROM pipeline_items WHERE id = ?", (pid,)).fetchone()
        return dict(row)

    def update_pipeline_stage(self, item_id: int, stage: str, probability: int | None = None) -> Dict[str, Any] | None:
        if stage not in STAGES:
            raise ValueError(f"Invalid stage: {{stage}}")
        now = _utc_now()
        with self._connect() as conn:
            existing = conn.execute("SELECT * FROM pipeline_items WHERE id = ?", (int(item_id),)).fetchone()
            if existing is None:
                return None
            new_prob = int(probability) if probability is not None else min(100, int((STAGES.index(stage) + 1) * (100 / len(STAGES))))
            conn.execute(
                "UPDATE pipeline_items SET stage = ?, probability = ?, updated_at = ? WHERE id = ?",
                (stage, new_prob, now, int(item_id)),
            )
            self._log(conn, "Pipeline Stage Moved", f"Moved '{{existing['title']}}' -> {{stage}} ({{new_prob}}%)", str(existing["owner"]), now)
            row = conn.execute("SELECT * FROM pipeline_items WHERE id = ?", (int(item_id),)).fetchone()
        return dict(row)

    def delete_pipeline_item(self, item_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM pipeline_items WHERE id = ?", (int(item_id),))
            return cur.rowcount > 0

    # ── Grants & Funding War Room ────────────────────────────────────────────
    def list_grants(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM grants ORDER BY id DESC").fetchall()]

    def create_grant(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        title = str(payload.get("title") or "").strip()
        if not title:
            raise ValueError("Field 'title' is required")
        funder = str(payload.get("funder") or "UKRI / Innovate UK").strip()
        scope = str(payload.get("scope") or "").strip()
        ask_amount = float(payload.get("ask_amount") or 0.0)
        status = str(payload.get("status") or "Drafting").strip()
        if status not in GRANT_STATUSES:
            status = "Drafting"
        portal_ref = str(payload.get("portal_ref") or "IFS-NEW").strip()
        deadline = str(payload.get("deadline") or "TBD").strip()
        readiness_pct = max(0, min(100, int(payload.get("readiness_pct") or 60)))
        owner = str(payload.get("owner") or "Gary").strip()
        now = _utc_now()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO grants (title, funder, scope, ask_amount, status, portal_ref, deadline, readiness_pct, owner, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (title, funder, scope, ask_amount, status, portal_ref, deadline, readiness_pct, owner, now),
            )
            gid = int(cur.lastrowid)
            self._log(conn, "Grant Added", f"Logged '{{title}}' ({{funder}}, {{CURRENCY_SYMBOL}}{{ask_amount:,.0f}})", owner, now)
            return dict(conn.execute("SELECT * FROM grants WHERE id = ?", (gid,)).fetchone())

    def advance_grant(self, grant_id: int, status: str | None = None) -> Dict[str, Any] | None:
        now = _utc_now()
        with self._connect() as conn:
            ex = conn.execute("SELECT * FROM grants WHERE id = ?", (int(grant_id),)).fetchone()
            if not ex:
                return None
            cur_st = str(ex["status"])
            nxt = status if status in GRANT_STATUSES else GRANT_STATUSES[min(len(GRANT_STATUSES) - 1, (GRANT_STATUSES.index(cur_st) + 1) if cur_st in GRANT_STATUSES else 1)]
            rd = 100 if nxt in ("Submitted", "Awarded") else min(95, int(ex["readiness_pct"]) + 10)
            conn.execute("UPDATE grants SET status = ?, readiness_pct = ?, updated_at = ? WHERE id = ?", (nxt, rd, now, int(grant_id)))
            self._log(conn, "Grant Updated", f"'{{ex['title']}}' -> {{nxt}} ({{rd}}% ready)", str(ex["owner"]), now)
            return dict(conn.execute("SELECT * FROM grants WHERE id = ?", (int(grant_id),)).fetchone())

    # ── Invoicing & VAT Ledger ───────────────────────────────────────────────
    def list_invoices(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM invoices ORDER BY id DESC").fetchall()]

    def create_invoice(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        client = str(payload.get("client") or "").strip()
        if not client:
            raise ValueError("Field 'client' is required")
        desc = str(payload.get("description") or "Advisory & Engineering Services").strip()
        net_f = round(float(payload.get("net_amount") or 0.0), 2)
        vr_f = float(payload.get("vat_rate") if payload.get("vat_rate") not in (None, "") else SPEC["vat_rate_pct"])
        vat_f = round(net_f * (vr_f / 100.0), 2)
        gross_f = round(net_f + vat_f, 2)
        status = str(payload.get("status") or "Draft").strip()
        if status not in INVOICE_STATUSES:
            status = "Draft"
        due_date = str(payload.get("due_date") or "Net-30").strip()
        owner = str(payload.get("owner") or "Gary").strip()
        now = _utc_now()
        with self._connect() as conn:
            cnt = int(conn.execute("SELECT COUNT(*) AS cnt FROM invoices").fetchone()["cnt"])
            inv_no = str(payload.get("invoice_no") or f"INV-2027-{{cnt + 101:03d}}").strip()
            cur = conn.execute(
                "INSERT INTO invoices (invoice_no, client, description, net_amount, vat_rate, vat_amount, gross_amount, status, due_date, owner, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (inv_no, client, desc, net_f, vr_f, vat_f, gross_f, status, due_date, owner, now),
            )
            iid = int(cur.lastrowid)
            self._log(conn, "Invoice Issued", f"{{inv_no}} for {{client}} ({{CURRENCY_SYMBOL}}{{gross_f:,.2f}} incl. {{vr_f:.0f}}% VAT)", owner, now)
            return dict(conn.execute("SELECT * FROM invoices WHERE id = ?", (iid,)).fetchone())

    def advance_invoice(self, invoice_id: int, status: str | None = None) -> Dict[str, Any] | None:
        now = _utc_now()
        with self._connect() as conn:
            ex = conn.execute("SELECT * FROM invoices WHERE id = ?", (int(invoice_id),)).fetchone()
            if not ex:
                return None
            cur_st = str(ex["status"])
            nxt = status if status in INVOICE_STATUSES else INVOICE_STATUSES[min(len(INVOICE_STATUSES) - 1, (INVOICE_STATUSES.index(cur_st) + 1) if cur_st in INVOICE_STATUSES else 1)]
            conn.execute("UPDATE invoices SET status = ?, updated_at = ? WHERE id = ?", (nxt, now, int(invoice_id)))
            self._log(conn, "Invoice Status", f"{{ex['invoice_no']}} ({{ex['client']}}) marked {{nxt}}", str(ex["owner"]), now)
            return dict(conn.execute("SELECT * FROM invoices WHERE id = ?", (int(invoice_id),)).fetchone())

    # ── Projects & Milestones ────────────────────────────────────────────────
    def list_projects(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()]

    def create_project(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise ValueError("Field 'name' is required")
        division = str(payload.get("division") or (SPEC["divisions"][0] if SPEC["divisions"] else "Core")).strip()
        client = str(payload.get("client") or "Internal").strip()
        phase = str(payload.get("phase") or "Active").strip()
        prog = max(0, min(100, int(payload.get("progress_pct") or 10)))
        budget = float(payload.get("budget") or 0.0)
        target_date = str(payload.get("target_date") or "2027-06-30").strip()
        lead = str(payload.get("lead") or "Gary").strip()
        now = _utc_now()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO projects (name, division, client, phase, progress_pct, budget, target_date, lead, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (name, division, client, phase, prog, budget, target_date, lead, now),
            )
            pid = int(cur.lastrowid)
            self._log(conn, "Project Created", f"Started '{{name}}' ({{division}}, {{prog}}%)", lead, now)
            return dict(conn.execute("SELECT * FROM projects WHERE id = ?", (pid,)).fetchone())

    def bump_project_progress(self, project_id: int, delta: int = 10) -> Dict[str, Any] | None:
        now = _utc_now()
        with self._connect() as conn:
            ex = conn.execute("SELECT * FROM projects WHERE id = ?", (int(project_id),)).fetchone()
            if not ex:
                return None
            new_p = max(0, min(100, int(ex["progress_pct"]) + int(delta)))
            new_phase = "Delivered" if new_p >= 100 else str(ex["phase"])
            conn.execute("UPDATE projects SET progress_pct = ?, phase = ?, updated_at = ? WHERE id = ?", (new_p, new_phase, now, int(project_id)))
            self._log(conn, "Milestone Updated", f"'{{ex['name']}}' progress -> {{new_p}}% ({{new_phase}})", str(ex["lead"]), now)
            return dict(conn.execute("SELECT * FROM projects WHERE id = ?", (int(project_id),)).fetchone())

    # ── Contracts, Evidence & Compliance Vault ───────────────────────────────
    def list_contracts(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM contracts ORDER BY id DESC").fetchall()]

    def create_contract(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        title = str(payload.get("title") or "").strip()
        if not title:
            raise ValueError("Field 'title' is required")
        category = str(payload.get("category") or "Evidence Pack").strip()
        counterparty = str(payload.get("counterparty") or SPEC["legal_name"]).strip()
        review_status = str(payload.get("review_status") or "Pending Review").strip()
        owner = str(payload.get("owner") or "Gary").strip()
        now = _utc_now()
        digest = _sha256_receipt(title, category, counterparty, owner, now)
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO contracts (title, category, counterparty, review_status, sha256_hash, owner, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (title, category, counterparty, review_status, digest, owner, now),
            )
            cid = int(cur.lastrowid)
            self._log(conn, "Evidence Vaulted", f"Sealed '{{title}}' (SHA-256 {{digest[:12]}}...)", owner, now)
            return dict(conn.execute("SELECT * FROM contracts WHERE id = ?", (cid,)).fetchone())

    def approve_contract(self, contract_id: int) -> Dict[str, Any] | None:
        now = _utc_now()
        with self._connect() as conn:
            ex = conn.execute("SELECT * FROM contracts WHERE id = ?", (int(contract_id),)).fetchone()
            if not ex:
                return None
            nxt = "Approved" if str(ex["review_status"]) != "Approved" else "Pending Review"
            conn.execute("UPDATE contracts SET review_status = ?, updated_at = ? WHERE id = ?", (nxt, now, int(contract_id)))
            self._log(conn, "Human Review Gate", f"'{{ex['title']}}' gate -> {{nxt}}", str(ex["owner"]), now)
            return dict(conn.execute("SELECT * FROM contracts WHERE id = ?", (int(contract_id),)).fetchone())

    # ── Support & Ops Ticketing Desk ─────────────────────────────────────────
    def list_tickets(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()]

    def create_ticket(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        subject = str(payload.get("subject") or "").strip()
        if not subject:
            raise ValueError("Field 'subject' is required")
        requester = str(payload.get("requester") or "Client").strip()
        category = str(payload.get("category") or "Support").strip()
        priority = str(payload.get("priority") or "Medium").strip()
        assignee = str(payload.get("assignee") or "Gary").strip()
        now = _utc_now()
        with self._connect() as conn:
            cnt = int(conn.execute("SELECT COUNT(*) AS cnt FROM tickets").fetchone()["cnt"])
            code = f"TKT-{{1001 + cnt}}"
            cur = conn.execute(
                "INSERT INTO tickets (ticket_code, requester, subject, category, priority, status, assignee, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (code, requester, subject, category, priority, "Open", assignee, now),
            )
            tid = int(cur.lastrowid)
            self._log(conn, "Ticket Opened", f"{{code}} ({{priority}}): {{subject}}", assignee, now)
            return dict(conn.execute("SELECT * FROM tickets WHERE id = ?", (tid,)).fetchone())

    def advance_ticket(self, ticket_id: int) -> Dict[str, Any] | None:
        now = _utc_now()
        with self._connect() as conn:
            ex = conn.execute("SELECT * FROM tickets WHERE id = ?", (int(ticket_id),)).fetchone()
            if not ex:
                return None
            cur_st = str(ex["status"])
            nxt = TICKET_STATUSES[min(len(TICKET_STATUSES) - 1, (TICKET_STATUSES.index(cur_st) + 1) if cur_st in TICKET_STATUSES else 1)]
            conn.execute("UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?", (nxt, now, int(ticket_id)))
            self._log(conn, "Ticket Updated", f"{{ex['ticket_code']}} moved to {{nxt}}", str(ex["assignee"]), now)
            return dict(conn.execute("SELECT * FROM tickets WHERE id = ?", (int(ticket_id),)).fetchone())

    # ── Team & Operations Tasks ──────────────────────────────────────────────
    def list_tasks(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM team_tasks ORDER BY id DESC").fetchall()]

    def create_task(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        task_title = str(payload.get("task_title") or "").strip()
        if not task_title:
            raise ValueError("Field 'task_title' is required")
        member_name = str(payload.get("member_name") or SPEC["director"]).strip()
        role = str(payload.get("role") or "Operations").strip()
        department = str(payload.get("department") or "Executive").strip()
        priority = str(payload.get("priority") or "Medium").strip()
        due_date = str(payload.get("due_date") or "2027-02-01").strip()
        now = _utc_now()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO team_tasks (member_name, role, department, task_title, status, priority, due_date, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (member_name, role, department, task_title, "Pending", priority, due_date, now),
            )
            tid = int(cur.lastrowid)
            self._log(conn, "Task Assigned", f"Assigned '{{task_title}}' to {{member_name}}", member_name, now)
            return dict(conn.execute("SELECT * FROM team_tasks WHERE id = ?", (tid,)).fetchone())

    def toggle_task(self, task_id: int) -> Dict[str, Any] | None:
        now = _utc_now()
        with self._connect() as conn:
            ex = conn.execute("SELECT * FROM team_tasks WHERE id = ?", (int(task_id),)).fetchone()
            if not ex:
                return None
            nxt = "Done" if str(ex["status"]) != "Done" else "In Progress"
            conn.execute("UPDATE team_tasks SET status = ?, updated_at = ? WHERE id = ?", (nxt, now, int(task_id)))
            self._log(conn, "Task Updated", f"'{{ex['task_title']}}' -> {{nxt}}", str(ex["member_name"]), now)
            return dict(conn.execute("SELECT * FROM team_tasks WHERE id = ?", (int(task_id),)).fetchone())

    # ── Activities, Global Search & Analytics Rollup ─────────────────────────
    def list_activities(self, limit: int = 25) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM activities ORDER BY id DESC LIMIT ?", (max(1, int(limit)),)).fetchall()
        return [dict(r) for r in rows]

    def global_search(self, query: str) -> Dict[str, Any]:
        q = (query or "").strip().lower()
        if not q:
            return {{"query": "", "total_hits": 0, "hits": []}}
        hits: List[Dict[str, Any]] = []
        for rec in self.list_records(q):
            hits.append({{"module": "contacts", "label": rec["name"], "detail": f"{{rec['company']}} · {{rec['status']}}"}})
        for p in self.list_pipeline():
            if q in f"{{p['title']}} {{p['account']}} {{p['stage']}} {{p['division']}}".lower():
                hits.append({{"module": "pipeline", "label": p["title"], "detail": f"{{p['account']}} · {{p['stage']}} · {{CURRENCY_SYMBOL}}{{p['value_usd']:,.0f}}"}})
        for g in self.list_grants():
            if q in f"{{g['title']}} {{g['funder']}} {{g['scope']}} {{g['portal_ref']}}".lower():
                hits.append({{"module": "grants", "label": g["title"], "detail": f"{{g['funder']}} · {{g['status']}} · {{g['portal_ref']}}"}})
        for inv in self.list_invoices():
            if q in f"{{inv['invoice_no']}} {{inv['client']}} {{inv['description']}} {{inv['status']}}".lower():
                hits.append({{"module": "invoices", "label": f"{{inv['invoice_no']}} — {{inv['client']}}", "detail": f"{{CURRENCY_SYMBOL}}{{inv['gross_amount']:,.2f}} · {{inv['status']}}"}})
        for pr in self.list_projects():
            if q in f"{{pr['name']}} {{pr['division']}} {{pr['client']}} {{pr['phase']}}".lower():
                hits.append({{"module": "projects", "label": pr["name"], "detail": f"{{pr['phase']}} · {{pr['progress_pct']}}%"}})
        for c in self.list_contracts():
            if q in f"{{c['title']}} {{c['category']}} {{c['counterparty']}}".lower():
                hits.append({{"module": "contracts", "label": c["title"], "detail": f"{{c['category']}} · {{c['review_status']}}"}})
        for t in self.list_tickets():
            if q in f"{{t['ticket_code']}} {{t['requester']}} {{t['subject']}}".lower():
                hits.append({{"module": "tickets", "label": f"{{t['ticket_code']}} — {{t['subject']}}", "detail": f"{{t['priority']}} · {{t['status']}}"}})
        for tk in self.list_tasks():
            if q in f"{{tk['member_name']}} {{tk['task_title']}} {{tk['department']}}".lower():
                hits.append({{"module": "team", "label": tk["task_title"], "detail": f"{{tk['member_name']}} · {{tk['status']}}"}})
        return {{"query": query, "total_hits": len(hits), "hits": hits[:40]}}

    def dashboard_snapshot(self, query: str = "") -> Dict[str, Any]:
        company = self.get_company_profile()
        records = self.list_records(query=query)
        pipeline = self.list_pipeline()
        grants = self.list_grants()
        invoices = self.list_invoices()
        projects = self.list_projects()
        contracts = self.list_contracts()
        tickets = self.list_tickets()
        tasks = self.list_tasks()
        activities = self.list_activities(limit=25)

        total_pipe = sum(float(p["value_usd"]) for p in pipeline)
        weighted_pipe = sum(float(p["value_usd"]) * (float(p["probability"]) / 100.0) for p in pipeline)
        won_val = sum(float(p["value_usd"]) for p in pipeline if p["stage"] == STAGES[-1])
        grants_total = sum(float(g["ask_amount"]) for g in grants)
        invoiced_gross = sum(float(i["gross_amount"]) for i in invoices)
        collected_gross = sum(float(i["gross_amount"]) for i in invoices if i["status"] == "Paid")
        vat_liability = sum(float(i["vat_amount"]) for i in invoices if i["status"] in ("Sent", "Paid"))
        open_tickets = sum(1 for t in tickets if t["status"] != "Resolved")
        approved_vault = sum(1 for c in contracts if c["review_status"] == "Approved")

        stage_totals = [
            {{"stage": st, "count": sum(1 for p in pipeline if p["stage"] == st), "value": round(sum(float(p["value_usd"]) for p in pipeline if p["stage"] == st), 2)}}
            for st in STAGES
        ]
        division_totals: Dict[str, float] = {{}}
        for p in pipeline:
            div = str(p.get("division") or "Core")
            division_totals[div] = round(division_totals.get(div, 0.0) + float(p["value_usd"]), 2)

        return {{
            "company": company,
            "currency_symbol": company.get("currency_symbol", CURRENCY_SYMBOL),
            "currency_code": company.get("currency_code", CURRENCY_CODE),
            "kpis": {{
                "total_records": len(records),
                "total_pipeline_items": len(pipeline),
                "total_pipeline_value": round(total_pipe, 2),
                "weighted_forecast_value": round(weighted_pipe, 2),
                "closed_won_value": round(won_val, 2),
                "grants_pipeline_value": round(grants_total, 2),
                "grants_count": len(grants),
                "invoiced_gross_total": round(invoiced_gross, 2),
                "collected_revenue": round(collected_gross, 2),
                "vat_tracked": round(vat_liability, 2),
                "projects_count": len(projects),
                "avg_project_progress": round(sum(int(pr["progress_pct"]) for pr in projects) / max(1, len(projects)), 1),
                "open_tickets": open_tickets,
                "approved_evidence_docs": approved_vault,
                "total_evidence_docs": len(contracts),
                "tasks_done": sum(1 for tk in tasks if tk["status"] == "Done"),
                "tasks_total": len(tasks),
            }},
            "analytics": {{
                "stage_funnel": stage_totals,
                "division_pipeline": [{{"division": k, "value": v}} for k, v in division_totals.items()],
            }},
            "stages": list(STAGES),
            "records": records,
            "pipeline": pipeline,
            "grants": grants,
            "invoices": invoices,
            "projects": projects,
            "contracts": contracts,
            "tickets": tickets,
            "tasks": tasks,
            "activities": activities,
        }}
''' + _pro_db_ext() + _f500_db_ext()


def render_enterprise_server_py(spec: Dict[str, Any]) -> str:
    """Render a 30+ endpoint threaded REST API server hosting all 10 business applications."""
    title = f"{spec['trading_name']} — Enterprise Business OS"
    return f'''"""Threaded Enterprise REST JSON API & Multi-App SPA Server for {title}."""

from __future__ import annotations

import csv
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

from database import AppDatabase

APP_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = APP_ROOT / "frontend"
SCHEMATIC_PATH = APP_ROOT / "schematic.json"
SCALE_MANIFEST_PATH = APP_ROOT / "scale_manifest.json"

_MIME = {{
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}}


def create_server(
    host: str = "127.0.0.1",
    port: int = 0,
    db_path: str | Path | None = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer bound to `host:port` (port=0 picks an open port)."""
    db = AppDatabase(db_path or (APP_ROOT / "data" / "app.sqlite3"))

    class AppHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:  # noqa: D401
            return

        def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _send_csv(self, filename: str, headers: list[str], rows: list[list[Any]]) -> None:
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(headers)
            for row in rows:
                w.writerow(row)
            raw_csv = buf.getvalue().encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", f"attachment; filename={{filename}}")
            self.send_header("Content-Length", str(len(raw_csv)))
            self.end_headers()
            self.wfile.write(raw_csv)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0 or length > 2_000_000:
                return {{}}
            body = self.rfile.read(length).decode("utf-8", errors="replace")
            parsed = json.loads(body)
            return parsed if isinstance(parsed, dict) else {{}}

        def _serve_static(self, rel_name: str) -> None:
            clean = rel_name.lstrip("/") or "index.html"
            if ".." in clean or clean.startswith("/"):
                self._send_json(HTTPStatus.FORBIDDEN, {{"ok": False, "error": "forbidden"}})
                return
            target = (FRONTEND_DIR / clean).resolve()
            if not str(target).startswith(str(FRONTEND_DIR.resolve())) or not target.is_file():
                target = (FRONTEND_DIR / "index.html").resolve()
            raw = target.read_bytes()
            ctype = _MIME.get(target.suffix.lower(), "application/octet-stream")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {{"ok": True, "app": {title!r}, "vertical": "enterprise_business_os", "tier": "fortune_500_corporate_os", "modules": 16}})
                return
            if path in ("/api/dashboard", "/api/suite"):
                q = (qs.get("q") or [""])[0]
                self._send_json(HTTPStatus.OK, {{"ok": True, **db.dashboard_snapshot(query=q)}})
                return
            if path == "/api/company":
                self._send_json(HTTPStatus.OK, {{"ok": True, "company": db.get_company_profile()}})
                return
            if path == "/api/analytics":
                snap = db.dashboard_snapshot()
                self._send_json(HTTPStatus.OK, {{"ok": True, "kpis": snap["kpis"], "analytics": snap["analytics"]}})
                return
            if path == "/api/search":
                q = (qs.get("q") or [""])[0]
                self._send_json(HTTPStatus.OK, {{"ok": True, **db.global_search(q)}})
                return
            if path == "/api/schematic":
                schem = json.loads(SCHEMATIC_PATH.read_text(encoding="utf-8")) if SCHEMATIC_PATH.is_file() else {{}}
                scale = json.loads(SCALE_MANIFEST_PATH.read_text(encoding="utf-8")) if SCALE_MANIFEST_PATH.is_file() else {{}}
                self._send_json(HTTPStatus.OK, {{"ok": True, "schematic": schem, "scale_manifest": scale}})
                return
            if path == "/api/records":
                q = (qs.get("q") or [""])[0]
                self._send_json(HTTPStatus.OK, {{"ok": True, "records": db.list_records(query=q)}})
                return
            if path == "/api/pipeline":
                self._send_json(HTTPStatus.OK, {{"ok": True, "pipeline": db.list_pipeline()}})
                return
            if path == "/api/grants":
                self._send_json(HTTPStatus.OK, {{"ok": True, "grants": db.list_grants()}})
                return
            if path == "/api/invoices":
                self._send_json(HTTPStatus.OK, {{"ok": True, "invoices": db.list_invoices()}})
                return
            if path == "/api/projects":
                self._send_json(HTTPStatus.OK, {{"ok": True, "projects": db.list_projects()}})
                return
            if path == "/api/contracts":
                self._send_json(HTTPStatus.OK, {{"ok": True, "contracts": db.list_contracts()}})
                return
            if path == "/api/tickets":
                self._send_json(HTTPStatus.OK, {{"ok": True, "tickets": db.list_tickets()}})
                return
            if path == "/api/tasks":
                self._send_json(HTTPStatus.OK, {{"ok": True, "tasks": db.list_tasks()}})
                return
{_pro_srv_get()}
{_f500_srv_get()}
            if path == "/api/activities":
                self._send_json(HTTPStatus.OK, {{"ok": True, "activities": db.list_activities()}})
                return
            if path == "/api/export.csv":
                rows = [[r["id"], r["name"], r["company"], r["email"], r["phone"], r["status"], r["owner"], r["created_at"]] for r in db.list_records()]
                self._send_csv("aureon_crm_contacts.csv", ["id", "name", "company", "email", "phone", "status", "owner", "created_at"], rows)
                return
            if path == "/api/export/invoices.csv":
                rows = [[i["invoice_no"], i["client"], i["description"], i["net_amount"], i["vat_rate"], i["vat_amount"], i["gross_amount"], i["status"], i["due_date"]] for i in db.list_invoices()]
                self._send_csv("aureon_invoices_ledger.csv", ["invoice_no", "client", "description", "net", "vat_pct", "vat", "gross", "status", "due_date"], rows)
                return
            if path == "/api/export/grants.csv":
                rows = [[g["portal_ref"], g["title"], g["funder"], g["ask_amount"], g["status"], g["deadline"], g["readiness_pct"], g["owner"]] for g in db.list_grants()]
                self._send_csv("aureon_grants_pipeline.csv", ["ref", "title", "funder", "ask_amount", "status", "deadline", "readiness_pct", "owner"], rows)
                return
            if path == "/api/export/bundle.json":
                snap = db.dashboard_snapshot()
                raw = json.dumps(snap, indent=2, ensure_ascii=False).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Disposition", "attachment; filename=aureon_business_os_backup.json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self._serve_static(path)

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            try:
                body = self._read_json()
                if path == "/api/records":
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "record": db.create_record(body)}})
                    return
                if path == "/api/pipeline":
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "item": db.create_pipeline_item(body)}})
                    return
                if path == "/api/grants":
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "grant": db.create_grant(body)}})
                    return
                if path == "/api/invoices":
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "invoice": db.create_invoice(body)}})
                    return
                if path == "/api/projects":
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "project": db.create_project(body)}})
                    return
                if path == "/api/contracts":
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "contract": db.create_contract(body)}})
                    return
                if path == "/api/tickets":
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "ticket": db.create_ticket(body)}})
                    return
                if path == "/api/tasks":
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "task": db.create_task(body)}})
                    return
{_pro_srv_post()}
{_f500_srv_post()}
                self._send_json(HTTPStatus.NOT_FOUND, {{"ok": False, "error": "unknown_route"}})
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {{"ok": False, "error": str(exc)}})

        def do_PATCH(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            try:
                body = self._read_json()
                if path.startswith("/api/pipeline/"):
                    item_id = int(path.rsplit("/", 1)[-1])
                    stage = str(body.get("stage") or "").strip()
                    prob = body.get("probability")
                    updated = db.update_pipeline_stage(item_id, stage, int(prob) if prob is not None else None)
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {{"ok": bool(updated), "item": updated}})
                    return
                if path.startswith("/api/grants/"):
                    gid = int(path.rsplit("/", 1)[-1])
                    updated = db.advance_grant(gid, body.get("status"))
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {{"ok": bool(updated), "grant": updated}})
                    return
                if path.startswith("/api/invoices/"):
                    iid = int(path.rsplit("/", 1)[-1])
                    updated = db.advance_invoice(iid, body.get("status"))
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {{"ok": bool(updated), "invoice": updated}})
                    return
                if path.startswith("/api/projects/"):
                    pid = int(path.rsplit("/", 1)[-1])
                    updated = db.bump_project_progress(pid, int(body.get("delta") or 10))
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {{"ok": bool(updated), "project": updated}})
                    return
                if path.startswith("/api/contracts/"):
                    cid = int(path.rsplit("/", 1)[-1])
                    updated = db.approve_contract(cid)
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {{"ok": bool(updated), "contract": updated}})
                    return
                if path.startswith("/api/tickets/"):
                    tid = int(path.rsplit("/", 1)[-1])
                    updated = db.advance_ticket(tid)
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {{"ok": bool(updated), "ticket": updated}})
                    return
                if path.startswith("/api/tasks/"):
                    tid = int(path.rsplit("/", 1)[-1])
                    updated = db.toggle_task(tid)
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {{"ok": bool(updated), "task": updated}})
                    return
{_pro_srv_patch()}
{_f500_srv_patch()}
                self._send_json(HTTPStatus.NOT_FOUND, {{"ok": False, "error": "unknown_route"}})
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {{"ok": False, "error": str(exc)}})

        def do_DELETE(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            try:
                if path.startswith("/api/records/"):
                    ok = db.delete_record(int(path.rsplit("/", 1)[-1]))
                    self._send_json(HTTPStatus.OK if ok else HTTPStatus.NOT_FOUND, {{"ok": ok}})
                    return
                if path.startswith("/api/pipeline/"):
                    ok = db.delete_pipeline_item(int(path.rsplit("/", 1)[-1]))
                    self._send_json(HTTPStatus.OK if ok else HTTPStatus.NOT_FOUND, {{"ok": ok}})
                    return
                self._send_json(HTTPStatus.NOT_FOUND, {{"ok": False, "error": "unknown_route"}})
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {{"ok": False, "error": str(exc)}})

    server = ThreadingHTTPServer((host, int(port)), AppHandler)
    server.daemon_threads = True
    return server


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="{title} Local Server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--db", default="")
    args = ap.parse_args()
    srv = create_server(args.host, args.port, args.db or None)
    actual_port = srv.server_address[1]
    print(f"{title} running at http://{{args.host}}:{{actual_port}}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
'''


def render_enterprise_html(spec: Dict[str, Any]) -> str:
    """Render the 10-Application Enterprise Business OS SPA shell following Modern Web Guidance."""
    legal = spec["legal_name"]
    trading = spec["trading_name"]
    reg = spec["company_number"]
    cur = spec["currency_symbol"]
    vat = int(spec["vat_rate_pct"])
    stages_opts = "\n".join(f'          <option value="{st}">{st}</option>' for st in spec["stages"])
    div_opts = "\n".join(f'          <option value="{dv}">{dv}</option>' for dv in spec["divisions"])
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <script>
    try {{
      const s = localStorage.getItem("color-scheme");
      document.querySelector('meta[name="color-scheme"]').content = s ? s : "dark";
    }} catch (_e) {{}}
  </script>
  <title>{trading} — Enterprise Business OS &amp; CRM SaaS ({reg})</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="sidebar-brand">
        <div class="brand-mark">AZ</div>
        <div>
          <div class="brand-title">{trading}</div>
          <div class="brand-sub">{reg} · Business OS</div>
        </div>
      </div>

      <nav class="app-nav" aria-label="Business Applications">
        <button type="button" class="nav-item" data-view="dashboard" aria-current="page">
          <span class="nav-label">1. Executive Command</span><span class="nav-badge" id="nb-dash">LIVE</span>
        </button>
        <button type="button" class="nav-item" data-view="contacts">
          <span class="nav-label">2. CRM Contacts</span><span class="nav-badge" id="nb-contacts">0</span>
        </button>
        <button type="button" class="nav-item" data-view="pipeline">
          <span class="nav-label">3. Sales &amp; Brokerage</span><span class="nav-badge" id="nb-pipeline">0</span>
        </button>
        <button type="button" class="nav-item" data-view="grants">
          <span class="nav-label">4. Grants War Room</span><span class="nav-badge" id="nb-grants">0</span>
        </button>
        <button type="button" class="nav-item" data-view="invoices">
          <span class="nav-label">5. Invoicing &amp; VAT</span><span class="nav-badge" id="nb-invoices">0</span>
        </button>
        <button type="button" class="nav-item" data-view="projects">
          <span class="nav-label">6. Projects &amp; R&amp;D</span><span class="nav-badge" id="nb-projects">0</span>
        </button>
        <button type="button" class="nav-item" data-view="contracts">
          <span class="nav-label">7. Evidence Vault</span><span class="nav-badge" id="nb-contracts">0</span>
        </button>
        <button type="button" class="nav-item" data-view="tickets">
          <span class="nav-label">8. Support Desk</span><span class="nav-badge" id="nb-tickets">0</span>
        </button>
        <button type="button" class="nav-item" data-view="team">
          <span class="nav-label">9. Team &amp; Tasks</span><span class="nav-badge" id="nb-team">0</span>
        </button>
        <button type="button" class="nav-item" data-view="system">
          <span class="nav-label">10. Schematic &amp; API</span><span class="nav-badge">7L</span>
        </button>
{_pro_nav_html()}
{_f500_nav_html()}
      </nav>

      <div class="sidebar-foot">
        <div class="foot-pill">100% LOCAL SQLITE WAL</div>
        <div class="foot-note">Built by Aureon-OS Swarm Forge</div>
      </div>
    </aside>

    <div class="main-col">
      <header class="topbar">
        <div class="search-box">
          <input id="search-input" type="search" placeholder="Search contacts, deals, grants, invoices, tickets..." aria-label="Global workspace search">
          <div id="global-search-results" class="search-popover" hidden></div>
        </div>
        <div class="topbar-actions">
          <button type="button" class="btn primary" id="btn-new-record">+ Contact</button>
          <button type="button" class="btn accent" id="btn-new-deal">+ Deal</button>
          <button type="button" class="btn secondary" id="btn-new-invoice">+ Invoice</button>
          <a class="btn secondary" href="/api/export/bundle.json" download="aureon_business_os_backup.json">JSON Backup</a>
          <button type="button" class="btn secondary" id="btn-schematic">Schematic</button>
        </div>
      </header>

      <main class="layout" id="main-content">
        <!-- VIEW 1: EXECUTIVE COMMAND CENTER -->
        <section class="app-view" id="view-dashboard" data-view-panel="dashboard">
          <article class="hero-card">
            <div class="hero-top">
              <div>
                <span class="eyebrow">AUREON-OS FORTUNE-500 CORPORATE SUITE · 16 INTEGRATED APPLICATIONS</span>
                <h1 id="company-legal">{legal}</h1>
                <p id="company-meta" class="hero-sub">Trading as {trading} · Reg {reg} · {spec["location"]}</p>
              </div>
              <div class="hero-fy">
                <div class="fy-box"><span>FY2026 Turnover</span><strong id="fy-turnover">{cur}{spec["fy2026_turnover"]:,.0f}</strong></div>
                <div class="fy-box"><span>FY2026 Profit</span><strong id="fy-profit">{cur}{spec["fy2026_profit"]:,.0f}</strong></div>
              </div>
            </div>
            <div id="company-badges" class="badge-row"></div>
          </article>

          <section class="kpis" aria-label="Executive Key Performance Indicators">
            <article class="kpi-card"><span class="kpi-label">Commercial Pipeline</span><strong id="kpi-total">{cur}0</strong><span class="kpi-sub" id="kpi-weighted-sub">Weighted: {cur}0</span></article>
            <article class="kpi-card"><span class="kpi-label">Closed Won Revenue</span><strong id="kpi-won">{cur}0</strong><span class="kpi-sub" id="kpi-items-sub">0 active deals</span></article>
            <article class="kpi-card"><span class="kpi-label">Grants &amp; Funding Bids</span><strong id="kpi-grants">{cur}0</strong><span class="kpi-sub" id="kpi-grants-sub">0 live routes</span></article>
            <article class="kpi-card"><span class="kpi-label">Invoiced / Collected</span><strong id="kpi-collected">{cur}0</strong><span class="kpi-sub" id="kpi-invoiced-sub">Gross billed: {cur}0</span></article>
            <article class="kpi-card"><span class="kpi-label">Projects &amp; Evidence</span><strong id="kpi-projects">0</strong><span class="kpi-sub" id="kpi-vault-sub">0/0 vault approved</span></article>
            <article class="kpi-card"><span class="kpi-label">CRM &amp; Support Ops</span><strong id="kpi-records">0</strong><span class="kpi-sub" id="kpi-tickets-sub">0 open tickets</span></article>
          </section>

          <section class="charts-grid">
            <div class="panel">
              <div class="panel-head"><h2>Pipeline Stage Funnel ({spec["currency_code"]})</h2><span class="hint">Live SQLite aggregation</span></div>
              <div id="chart-funnel" class="chart-host"></div>
            </div>
            <div class="panel">
              <div class="panel-head"><h2>Division Revenue &amp; Product Mix</h2><span class="hint">Cross-division breakdown</span></div>
              <div id="chart-divisions" class="chart-host"></div>
            </div>
          </section>

          <section class="split-grid">
            <div class="panel">
              <div class="panel-head"><h2>Quick Launch Modules</h2><span class="hint">Jump straight into any business app</span></div>
              <div class="quick-grid">
                <button type="button" class="quick-tile" data-jump="contacts"><strong>CRM Accounts</strong><span>Manage clients, partners &amp; investors</span></button>
                <button type="button" class="quick-tile" data-jump="pipeline"><strong>Sales Kanban</strong><span>Advance brokerage &amp; SaaS deals live</span></button>
                <button type="button" class="quick-tile" data-jump="grants"><strong>Grants War Room</strong><span>Track UKRI / Innovate UK / AIRR bids</span></button>
                <button type="button" class="quick-tile" data-jump="invoices"><strong>Invoicing &amp; VAT</strong><span>Generate invoices &amp; track UK VAT</span></button>
                <button type="button" class="quick-tile" data-jump="contracts"><strong>Evidence Vault</strong><span>SHA-256 receipts &amp; human review gates</span></button>
                <button type="button" class="quick-tile" data-jump="system"><strong>Schematic &amp; API</strong><span>Inspect 7-Layer stack &amp; live REST API</span></button>
              </div>
            </div>
            <aside class="panel">
              <div class="panel-head"><h2>SHA-256 Audit &amp; Activity Stream</h2><span class="hint">Append-only SQLite WAL</span></div>
              <ul id="activity-list" class="activity-list"></ul>
            </aside>
          </section>
        </section>

        <!-- VIEW 2: CRM CONTACTS -->
        <section class="app-view" id="view-contacts" data-view-panel="contacts" hidden>
          <div class="panel">
            <div class="panel-head">
              <div><h2>CRM Accounts, Clients, Partners &amp; Investors</h2><span id="records-count" class="hint">0 records</span></div>
              <div class="row-actions">
                <a class="btn secondary small" href="/api/export.csv" download="aureon_crm_contacts.csv">Export CSV</a>
                <button type="button" class="btn primary small" data-open-dialog="record-dialog">+ New Contact</button>
              </div>
            </div>
            <div tabindex="0" role="region" aria-label="CRM Contacts Directory" class="table-wrapper">
              <table>
                <thead><tr><th>Name</th><th>Organisation</th><th>Email</th><th>Role / Context</th><th>Segment</th><th>Owner</th><th>Action</th></tr></thead>
                <tbody id="records-tbody"></tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- VIEW 3: SALES & BROKERAGE PIPELINE -->
        <section class="app-view" id="view-pipeline" data-view-panel="pipeline" hidden>
          <div class="panel">
            <div class="panel-head">
              <div><h2>Sales, Consulting &amp; Brokerage Pipeline Kanban</h2><span class="hint">Click "Advance Stage" to persist live stage transitions</span></div>
              <button type="button" class="btn accent small" data-open-dialog="deal-dialog">+ New Deal</button>
            </div>
            <div id="kanban-board" class="kanban-board"></div>
          </div>
        </section>

        <!-- VIEW 4: GRANTS & FUNDING WAR ROOM -->
        <section class="app-view" id="view-grants" data-view-panel="grants" hidden>
          <div class="panel">
            <div class="panel-head">
              <div><h2>Grants, Compute Awards &amp; Non-Dilutive Funding War Room</h2><span class="hint" id="grants-summary">Loading...</span></div>
              <div class="row-actions">
                <a class="btn secondary small" href="/api/export/grants.csv" download="aureon_grants_pipeline.csv">Export CSV</a>
                <button type="button" class="btn primary small" data-open-dialog="grant-dialog">+ New Grant Bid</button>
              </div>
            </div>
            <div tabindex="0" role="region" aria-label="Grants Pipeline" class="table-wrapper">
              <table>
                <thead><tr><th>Ref</th><th>Programme</th><th>Funder</th><th>Scope</th><th>Ask ({cur})</th><th>Readiness</th><th>Status</th><th>Action</th></tr></thead>
                <tbody id="grants-tbody"></tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- VIEW 5: INVOICING & VAT LEDGER -->
        <section class="app-view" id="view-invoices" data-view-panel="invoices" hidden>
          <div class="panel">
            <div class="panel-head">
              <div><h2>Invoicing, UK VAT &amp; Revenue Ledger</h2><span class="hint" id="invoices-summary">Loading...</span></div>
              <div class="row-actions">
                <a class="btn secondary small" href="/api/export/invoices.csv" download="aureon_invoices_ledger.csv">Export CSV</a>
                <button type="button" class="btn primary small" data-open-dialog="invoice-dialog">+ Create Invoice</button>
              </div>
            </div>
            <div tabindex="0" role="region" aria-label="Invoices Ledger" class="table-wrapper">
              <table>
                <thead><tr><th>Invoice #</th><th>Client</th><th>Description</th><th>Net</th><th>VAT</th><th>Gross</th><th>Due</th><th>Status</th><th>Action</th></tr></thead>
                <tbody id="invoices-tbody"></tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- VIEW 6: PROJECTS & MILESTONES -->
        <section class="app-view" id="view-projects" data-view-panel="projects" hidden>
          <div class="panel">
            <div class="panel-head">
              <div><h2>Products, R&amp;D Tracks &amp; Client Delivery Milestones</h2><span class="hint">Advance delivery milestones live in SQLite</span></div>
              <button type="button" class="btn primary small" data-open-dialog="project-dialog">+ New Project</button>
            </div>
            <div id="projects-grid" class="cards-grid"></div>
          </div>
        </section>

        <!-- VIEW 7: CONTRACTS, EVIDENCE & COMPLIANCE VAULT -->
        <section class="app-view" id="view-contracts" data-view-panel="contracts" hidden>
          <div class="panel">
            <div class="panel-head">
              <div><h2>Evidence OS, Contracts, IP Ring-Fence &amp; Compliance Vault</h2><span class="hint">SHA-256 cryptographic receipts + human review gates</span></div>
              <button type="button" class="btn primary small" data-open-dialog="contract-dialog">+ Seal Evidence / Contract</button>
            </div>
            <div tabindex="0" role="region" aria-label="Evidence and Contracts Vault" class="table-wrapper">
              <table>
                <thead><tr><th>Document / Artifact</th><th>Category</th><th>Counterparty</th><th>SHA-256 Receipt</th><th>Review Gate</th><th>Action</th></tr></thead>
                <tbody id="contracts-tbody"></tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- VIEW 8: CLIENT SUPPORT & OPS DESK -->
        <section class="app-view" id="view-tickets" data-view-panel="tickets" hidden>
          <div class="panel">
            <div class="panel-head">
              <div><h2>Client Support &amp; Operations Ticketing Desk</h2><span class="hint">SLA tracking &amp; live workflow resolution</span></div>
              <button type="button" class="btn primary small" data-open-dialog="ticket-dialog">+ New Ticket</button>
            </div>
            <div tabindex="0" role="region" aria-label="Support Tickets Queue" class="table-wrapper">
              <table>
                <thead><tr><th>Code</th><th>Requester</th><th>Subject</th><th>Category</th><th>Priority</th><th>Status</th><th>Owner</th><th>Action</th></tr></thead>
                <tbody id="tickets-tbody"></tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- VIEW 9: TEAM & OPERATIONS HUB -->
        <section class="app-view" id="view-team" data-view-panel="team" hidden>
          <div class="panel">
            <div class="panel-head">
              <div><h2>Team Directory, Roles &amp; Action Board</h2><span class="hint">Toggle task completion live</span></div>
              <button type="button" class="btn primary small" data-open-dialog="task-dialog">+ Assign Task</button>
            </div>
            <div tabindex="0" role="region" aria-label="Team Action Board" class="table-wrapper">
              <table>
                <thead><tr><th>Member</th><th>Role</th><th>Department</th><th>Action Item</th><th>Priority</th><th>Due</th><th>Status</th><th>Action</th></tr></thead>
                <tbody id="tasks-tbody"></tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- VIEW 10: SYSTEM SCHEMATIC, THEME SETTINGS & LIVE API CONSOLE -->
        <section class="app-view" id="view-system" data-view-panel="system" hidden>
          <div class="split-grid">
            <div class="panel">
              <div class="panel-head"><h2>Live REST API Explorer &amp; Preferences</h2><span class="hint">Test live local endpoints directly</span></div>
              <div class="settings-row">
                <span class="settings-label">Color Theme (Modern CSS <code>light-dark()</code>):</span>
                <div class="theme-group" role="group" aria-label="Theme preference">
                  <button type="button" class="btn secondary small" data-theme-set="dark">Dark</button>
                  <button type="button" class="btn secondary small" data-theme-set="light">Light</button>
                  <button type="button" class="btn secondary small" data-theme-set="system">System</button>
                </div>
              </div>
              <div class="api-bar">
                <select id="api-endpoint-select" aria-label="Select API Endpoint">
                  <option value="/api/health">GET /api/health</option>
                  <option value="/api/company">GET /api/company</option>
                  <option value="/api/analytics">GET /api/analytics</option>
                  <option value="/api/grants">GET /api/grants</option>
                  <option value="/api/invoices">GET /api/invoices</option>
                  <option value="/api/contracts">GET /api/contracts</option>
                  <option value="/api/schematic">GET /api/schematic</option>
                </select>
                <button type="button" class="btn primary small" id="btn-run-api">Run Live Request</button>
              </div>
              <pre id="api-response-pre" class="schematic-pre">Click "Run Live Request" to inspect live JSON output from this local Python + SQLite server.</pre>
            </div>
            <div class="panel">
              <div class="panel-head"><h2>7-Layer Aureon System Schematic</h2><span class="hint">Polyglot build receipt</span></div>
              <pre id="inline-schematic-pre" class="schematic-pre">Loading schematic...</pre>
            </div>
          </div>
        </section>
{_pro_views_html(spec)}
{_f500_views_html(spec)}
      </main>
    </div>
  </div>

  <!-- MODALS (Modern Web Guidance: native <dialog closedby="any"> + scroll containment) -->
  <dialog id="record-dialog" closedby="any" aria-labelledby="record-dialog-title">
    <h2 id="record-dialog-title" class="dialog-title">Add CRM Contact</h2>
    <form id="record-form" class="modal-form">
      <label>Full Name <input name="name" required autofocus placeholder="e.g. Sarah Gallagher"></label>
      <label>Organisation <input name="company" placeholder="e.g. Belfast Quantum Systems Ltd"></label>
      <label>Email <input name="email" type="email" placeholder="sarah@company.co.uk"></label>
      <label>Role / Context <input name="phone" placeholder="Head of Engineering · Pilot Partner"></label>
      <label>Segment <select name="status"><option>Client</option><option>Partner</option><option>Prospect</option><option>Investor</option><option>Vendor</option></select></label>
      <label>Owner <input name="owner" value="Gary"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Save Contact</button>
      </div>
    </form>
  </dialog>

  <dialog id="deal-dialog" closedby="any" aria-labelledby="deal-dialog-title">
    <h2 id="deal-dialog-title" class="dialog-title">Add Sales / Brokerage Deal</h2>
    <form id="deal-form" class="modal-form">
      <label>Deal Title <input name="title" required autofocus placeholder="e.g. Evidence OS Annual Enterprise License"></label>
      <label>Account <input name="account" placeholder="e.g. Ulster Compliance Advisory Ltd"></label>
      <label>Value ({cur}) <input name="value_usd" type="number" min="0" step="500" value="45000"></label>
      <label>Stage <select name="stage">{stages_opts}</select></label>
      <label>Division <select name="division">{div_opts}</select></label>
      <label>Probability (%) <input name="probability" type="number" min="0" max="100" value="60"></label>
      <label>Owner <input name="owner" value="Gary"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn accent">Save Deal</button>
      </div>
    </form>
  </dialog>

  <dialog id="grant-dialog" closedby="any" aria-labelledby="grant-dialog-title">
    <h2 id="grant-dialog-title" class="dialog-title">Log Grant / Funding Opportunity</h2>
    <form id="grant-form" class="modal-form">
      <label>Programme Title <input name="title" required autofocus placeholder="e.g. UKRI Edge AI Feasibility"></label>
      <label>Funder <input name="funder" value="Innovate UK / UKRI"></label>
      <label>Project Scope <input name="scope" placeholder="e.g. Hardware GPNC Decoder + Evidence Gate"></label>
      <label>Ask Amount ({cur}) <input name="ask_amount" type="number" min="0" step="1000" value="250000"></label>
      <label>Portal Ref <input name="portal_ref" placeholder="IFS-2623"></label>
      <label>Deadline <input name="deadline" placeholder="2027-03-15"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Save Grant</button>
      </div>
    </form>
  </dialog>

  <dialog id="invoice-dialog" closedby="any" aria-labelledby="invoice-dialog-title">
    <h2 id="invoice-dialog-title" class="dialog-title">Create VAT Invoice</h2>
    <form id="invoice-form" class="modal-form">
      <label>Client <input name="client" required autofocus placeholder="e.g. Ulster Compliance Advisory Ltd"></label>
      <label>Line Description <input name="description" required placeholder="e.g. Evidence OS Pilot Implementation"></label>
      <label>Net Amount ({cur}) <input name="net_amount" type="number" min="0" step="50" value="15000"></label>
      <label>VAT Rate (%) <input name="vat_rate" type="number" min="0" max="30" value="{vat}"></label>
      <label>Due Date <input name="due_date" value="2027-02-28"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Issue Invoice</button>
      </div>
    </form>
  </dialog>

  <dialog id="project-dialog" closedby="any" aria-labelledby="project-dialog-title">
    <h2 id="project-dialog-title" class="dialog-title">Create Project / R&amp;D Track</h2>
    <form id="project-form" class="modal-form">
      <label>Project Name <input name="name" required autofocus placeholder="e.g. Evidence OS Cross-Border Module"></label>
      <label>Division <select name="division">{div_opts}</select></label>
      <label>Client / Funder <input name="client" value="Internal / Commercial"></label>
      <label>Budget ({cur}) <input name="budget" type="number" min="0" step="500" value="50000"></label>
      <label>Target Date <input name="target_date" value="2027-06-30"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Create Project</button>
      </div>
    </form>
  </dialog>

  <dialog id="contract-dialog" closedby="any" aria-labelledby="contract-dialog-title">
    <h2 id="contract-dialog-title" class="dialog-title">Seal Evidence Pack / Contract (SHA-256)</h2>
    <form id="contract-form" class="modal-form">
      <label>Document Title <input name="title" required autofocus placeholder="e.g. Pilot SLA &amp; Data Processing Agreement"></label>
      <label>Category <select name="category"><option>Client NDA</option><option>IP Governance</option><option>Regulatory Compliance</option><option>Corporate Filing</option><option>Trade Agreement</option></select></label>
      <label>Counterparty <input name="counterparty" placeholder="e.g. Liffey Creative Media Ltd"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Seal with SHA-256</button>
      </div>
    </form>
  </dialog>

  <dialog id="ticket-dialog" closedby="any" aria-labelledby="ticket-dialog-title">
    <h2 id="ticket-dialog-title" class="dialog-title">Open Support / Ops Ticket</h2>
    <form id="ticket-form" class="modal-form">
      <label>Requester <input name="requester" required autofocus placeholder="e.g. Ulster Compliance Advisory Ltd"></label>
      <label>Subject <input name="subject" required placeholder="e.g. Add quarterly export schedule"></label>
      <label>Category <select name="category"><option>Support</option><option>Integration</option><option>Compliance</option><option>Grants</option><option>Onboarding</option></select></label>
      <label>Priority <select name="priority"><option>Critical</option><option>High</option><option selected>Medium</option><option>Low</option></select></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Open Ticket</button>
      </div>
    </form>
  </dialog>

  <dialog id="task-dialog" closedby="any" aria-labelledby="task-dialog-title">
    <h2 id="task-dialog-title" class="dialog-title">Assign Team Action Task</h2>
    <form id="task-form" class="modal-form">
      <label>Member <input name="member_name" required autofocus value="{spec["director"]}"></label>
      <label>Role <input name="role" value="Director &amp; Architect"></label>
      <label>Department <input name="department" value="Executive"></label>
      <label>Task Title <input name="task_title" required placeholder="e.g. Finalise Q1 investor telemetry briefing"></label>
      <label>Due Date <input name="due_date" value="2027-02-10"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Assign Task</button>
      </div>
    </form>
  </dialog>

  <dialog id="schematic-dialog" closedby="any" aria-labelledby="schematic-dialog-title">
    <h2 id="schematic-dialog-title" class="dialog-title">Aureon-OS 7-Layer Breakdown Schematic</h2>
    <pre id="schematic-json" class="schematic-pre">Loading schematic...</pre>
    <div class="dialog-actions">
      <button type="button" class="btn primary" data-close-dialog autofocus>Close</button>
    </div>
  </dialog>

{_pro_dialogs_html()}
{_f500_dialogs_html(spec)}

  <script type="module" src="app.js"></script>
</body>
</html>
'''


def render_enterprise_css(design_schematic: Dict[str, Any] | None = None) -> str:
    """Modern responsive light-dark() CSS design system wired to Aureon's live Market Visual Design Schematic."""
    sch = design_schematic
    if sch is None:
        try:
            from aureon.intelligence.visual_market_design_intelligence import load_active_design_schematic

            sch = load_active_design_schematic()
        except Exception:
            sch = None
    lt = ((sch or {}).get("tokens") or {}).get("light") or {}
    dk = ((sch or {}).get("tokens") or {}).get("dark") or {}
    bg_l, bg_d = lt.get("bg", "#ffffff"), dk.get("bg", "#0b0d12")
    sf_l, sf_d = lt.get("surface_raised", "#ffffff"), dk.get("surface_raised", "#12161f")
    sf2_l, sf2_d = lt.get("surface", "#f8fafc"), dk.get("surface", "#171c28")
    bd_l, bd_d = lt.get("border", "#e2e8f0"), dk.get("border", "#242b38")
    tx_l, tx_d = lt.get("text", "#0f172a"), dk.get("text", "#f8fafc")
    mt_l, mt_d = lt.get("muted", "#475569"), dk.get("muted", "#94a3b8")
    pr_l, pr_d = lt.get("accent", "#2563eb"), dk.get("accent", "#60a5fa")
    sc_l, sc_d = lt.get("success", "#047857"), dk.get("success", "#34d399")
    dn_l, dn_d = lt.get("danger", "#be123c"), dk.get("danger", "#fb7185")
    root_tokens = (
        f":root {{\n"
        f"  color-scheme: light dark;\n"
        f"  --bg: light-dark({bg_l}, {bg_d});\n"
        f"  --surface: light-dark({sf_l}, {sf_d});\n"
        f"  --surface-2: light-dark({sf2_l}, {sf2_d});\n"
        f"  --border: light-dark({bd_l}, {bd_d});\n"
        f"  --text: light-dark({tx_l}, {tx_d});\n"
        f"  --muted: light-dark({mt_l}, {mt_d});\n"
        f"  --primary: light-dark({pr_l}, {pr_d});\n"
        f"  --accent: light-dark({pr_l}, {pr_d});\n"
        f"  --success: light-dark({sc_l}, {sc_d});\n"
        f"  --danger: light-dark({dn_l}, {dn_d});\n"
        f"  --purple: light-dark(#4338ca, #818cf8);\n"
        f"}}"
    )
    return _pro_css_ext() + _f500_css_ext() + root_tokens + '''
:root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
:root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }

* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.45;
}

.app-shell { display: grid; grid-template-columns: 256px minmax(0, 1fr); min-height: 100vh; }
@media (max-width: 960px) { .app-shell { grid-template-columns: 1fr; } }

.sidebar {
  background: var(--surface);
  border-inline-end: 1px solid var(--border);
  padding: 1rem 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
}
.sidebar-brand { display: flex; align-items: center; gap: 0.75rem; padding: 0.25rem 0.35rem 0.75rem; border-bottom: 1px solid var(--border); }
.brand-mark {
  width: 38px; height: 38px; border-radius: 10px;
  display: grid; place-items: center; font-weight: 800; font-size: 0.95rem;
  background: linear-gradient(135deg, var(--primary), var(--purple)); color: #fff; flex: none;
}
.brand-title { font-weight: 800; font-size: 0.95rem; line-height: 1.2; }
.brand-sub { font-size: 0.74rem; color: var(--muted); }

.app-nav { display: flex; flex-direction: column; gap: 0.25rem; flex: 1; }
.nav-item {
  width: 100%; display: flex; justify-content: space-between; align-items: center; gap: 0.5rem;
  padding: 0.58rem 0.75rem; border-radius: 9px; border: 1px solid transparent;
  background: transparent; color: var(--text); font-size: 0.85rem; font-weight: 600;
  cursor: pointer; text-align: left; position: relative;
}
.nav-item:hover { background: var(--surface-2); }
.nav-item[aria-current="page"] {
  background: color-mix(in srgb, var(--primary) 14%, transparent);
  border-color: color-mix(in srgb, var(--primary) 42%, transparent);
  color: var(--primary);
}
.nav-item[aria-current="page"]::before {
  content: ""; position: absolute; inset-block: 6px; inset-inline-start: 0;
  border-inline-start: 3px solid var(--primary); border-radius: 2px;
}
.nav-badge {
  font-size: 0.7rem; font-weight: 700; padding: 0.12rem 0.45rem; border-radius: 999px;
  background: var(--surface-2); border: 1px solid var(--border); color: var(--muted);
}

.sidebar-foot { border-top: 1px solid var(--border); padding-top: 0.75rem; display: grid; gap: 0.3rem; }
.foot-pill {
  font-size: 0.68rem; font-weight: 800; letter-spacing: 0.05em; text-align: center;
  padding: 0.28rem 0.5rem; border-radius: 6px;
  background: color-mix(in srgb, var(--success) 16%, transparent); color: var(--success);
}
.foot-note { font-size: 0.72rem; color: var(--muted); text-align: center; }

.main-col { display: flex; flex-direction: column; min-width: 0; }
.topbar {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem;
  padding: 0.85rem 1.35rem; background: var(--surface); border-bottom: 1px solid var(--border);
  position: sticky; top: 0; z-index: 10;
}
.search-box { position: relative; flex: 1 1 300px; max-width: 480px; }
#search-input {
  width: 100%; background: var(--surface-2); color: var(--text);
  border: 1px solid var(--border); border-radius: 9px; padding: 0.52rem 0.85rem; font-size: 0.88rem;
}
.search-popover {
  position: absolute; top: calc(100% + 6px); inset-inline: 0; z-index: 30;
  background: var(--surface); border: 1px solid var(--primary); border-radius: 10px;
  padding: 0.5rem; max-height: 320px; overflow-y: auto; box-shadow: 0 12px 32px rgba(0,0,0,0.35);
}
.search-hit {
  width: 100%; display: flex; justify-content: space-between; align-items: center; gap: 0.6rem;
  padding: 0.45rem 0.6rem; border: 0; background: transparent; color: var(--text);
  text-align: left; border-radius: 6px; cursor: pointer; font-size: 0.83rem;
}
.search-hit:hover { background: var(--surface-2); }

.topbar-actions, .row-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }
.btn {
  display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid transparent; border-radius: 8px; padding: 0.48rem 0.85rem;
  font-weight: 600; font-size: 0.82rem; cursor: pointer; text-decoration: none; color: var(--text);
}
.btn.primary { background: #0284c7; color: #fff; }
.btn.accent { background: #d97706; color: #fff; }
.btn.secondary { background: var(--surface-2); border-color: var(--border); }
.btn.danger { background: color-mix(in srgb, var(--danger) 16%, transparent); color: var(--danger); border-color: color-mix(in srgb, var(--danger) 35%, transparent); padding: 0.25rem 0.55rem; font-size: 0.76rem; }
.btn.small { padding: 0.3rem 0.62rem; font-size: 0.78rem; }

.layout { padding: 1.2rem 1.35rem 2.5rem; display: grid; gap: 1.15rem; max-width: 1480px; width: 100%; margin: 0 auto; }
.app-view { display: grid; gap: 1.15rem; }
.app-view[hidden] { display: none; }

.hero-card {
  background: linear-gradient(135deg, color-mix(in srgb, var(--primary) 12%, var(--surface)), color-mix(in srgb, var(--purple) 10%, var(--surface)));
  border: 1px solid color-mix(in srgb, var(--primary) 35%, var(--border));
  border-radius: 14px; padding: 1.2rem 1.35rem; display: grid; gap: 0.85rem;
}
.hero-top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 1rem; }
.eyebrow { font-size: 0.7rem; font-weight: 800; letter-spacing: 0.08em; color: var(--primary); }
.hero-card h1 { margin: 0.2rem 0 0.15rem; font-size: 1.45rem; }
.hero-sub { margin: 0; font-size: 0.88rem; color: var(--muted); }
.hero-fy { display: flex; gap: 0.75rem; }
.fy-box {
  background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
  padding: 0.55rem 0.9rem; display: grid; gap: 0.15rem; min-width: 132px;
}
.fy-box span { font-size: 0.7rem; color: var(--muted); text-transform: uppercase; font-weight: 700; }
.fy-box strong { font-size: 1.18rem; color: var(--success); }
.badge-row { display: flex; flex-wrap: wrap; gap: 0.45rem; }
.meta-badge {
  font-size: 0.73rem; font-weight: 600; padding: 0.22rem 0.6rem; border-radius: 999px;
  background: var(--surface); border: 1px solid var(--border); color: var(--text);
}

.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0.85rem; }
.kpi-card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  padding: 0.95rem 1.05rem; display: flex; flex-direction: column; gap: 0.22rem;
}
.kpi-label { font-size: 0.74rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; font-weight: 700; }
.kpi-card strong { font-size: 1.48rem; color: var(--primary); }
.kpi-sub { font-size: 0.76rem; color: var(--muted); }

.charts-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 1.1rem; }
.chart-host { min-height: 210px; display: flex; align-items: center; }
.chart-host svg { width: 100%; height: auto; display: block; }

.panel { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 1rem 1.15rem; }
.panel-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; margin-bottom: 0.85rem; gap: 0.75rem; }
.panel-head h2 { margin: 0; font-size: 1.02rem; }
.hint { font-size: 0.8rem; color: var(--muted); }

.split-grid { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(300px, 1fr); gap: 1.1rem; }
@media (max-width: 960px) { .split-grid { grid-template-columns: 1fr; } }

.quick-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 0.7rem; }
.quick-tile {
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px;
  padding: 0.85rem; text-align: left; cursor: pointer; color: var(--text); display: grid; gap: 0.2rem;
}
.quick-tile:hover { border-color: var(--primary); }
.quick-tile strong { font-size: 0.9rem; color: var(--primary); }
.quick-tile span { font-size: 0.77rem; color: var(--muted); }

.kanban-board { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.8rem; }
.kanban-col {
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px;
  padding: 0.7rem; display: flex; flex-direction: column; gap: 0.6rem; min-height: 200px;
}
.kanban-col-head { display: flex; justify-content: space-between; font-size: 0.82rem; font-weight: 700; color: var(--accent); padding-bottom: 0.4rem; border-bottom: 1px solid var(--border); }
.deal-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 0.68rem; display: flex; flex-direction: column; gap: 0.32rem; }
.deal-title { font-weight: 700; font-size: 0.86rem; }
.deal-meta { font-size: 0.75rem; color: var(--muted); }
.deal-foot { display: flex; justify-content: space-between; align-items: center; margin-top: 0.2rem; gap: 0.4rem; }
.deal-val { font-weight: 800; color: var(--success); font-size: 0.86rem; }

.cards-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 0.9rem; }
.proj-card { background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px; padding: 0.95rem; display: grid; gap: 0.55rem; }
.prog-track { height: 8px; border-radius: 999px; background: var(--border); overflow: hidden; }
.prog-fill { height: 100%; background: linear-gradient(90deg, var(--primary), var(--success)); }

.table-wrapper { overflow: auto; max-inline-size: 100%; container-type: inline-size; }
table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.84rem; }
thead { position: sticky; inset-block-start: 0; z-index: 1; background: var(--surface); }
th, td { text-align: left; padding: 0.58rem 0.62rem; border-bottom: 1px solid var(--border); vertical-align: middle; }
th { color: var(--muted); font-weight: 700; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.04em; }

.pill {
  display: inline-block; padding: 0.16rem 0.52rem; border-radius: 999px; font-size: 0.73rem; font-weight: 700;
  background: color-mix(in srgb, var(--success) 16%, transparent); color: var(--success);
}
.pill.warn { background: color-mix(in srgb, var(--accent) 18%, transparent); color: var(--accent); }
.pill.info { background: color-mix(in srgb, var(--primary) 16%, transparent); color: var(--primary); }
.pill.crit { background: color-mix(in srgb, var(--danger) 18%, transparent); color: var(--danger); }
.mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.76rem; }

.activity-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.55rem; max-height: 360px; overflow-y: auto; }
.activity-item { background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px; padding: 0.6rem 0.72rem; font-size: 0.81rem; }
.activity-kind { font-weight: 700; color: var(--primary); margin-right: 0.4rem; }
.activity-time { display: block; font-size: 0.72rem; color: var(--muted); margin-top: 0.18rem; }

.settings-row, .api-bar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.6rem; margin-bottom: 0.8rem; }
.settings-label { font-size: 0.84rem; color: var(--muted); }
.theme-group { display: flex; gap: 0.4rem; }
#api-endpoint-select { flex: 1; background: var(--surface-2); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 0.45rem 0.65rem; font-size: 0.84rem; }

dialog:modal {
  background: var(--surface); color: var(--text); border: 1px solid var(--border); border-radius: 14px;
  padding: 1.25rem 1.4rem; width: min(520px, 92vw); max-height: 85vh; overscroll-behavior: contain;
}
dialog::backdrop {
  background: rgba(2, 6, 23, 0.72); backdrop-filter: blur(3px); overflow: hidden; overscroll-behavior: contain;
}
.dialog-title { margin: 0 0 0.9rem; font-size: 1.12rem; }
.modal-form { display: grid; gap: 0.7rem; }
.modal-form label { display: grid; gap: 0.22rem; font-size: 0.82rem; color: var(--muted); }
.modal-form input, .modal-form select {
  background: var(--surface-2); color: var(--text); border: 1px solid var(--border);
  border-radius: 8px; padding: 0.48rem 0.68rem; font-size: 0.88rem;
}
.dialog-actions { display: flex; justify-content: flex-end; gap: 0.55rem; margin-top: 0.7rem; }
.schematic-pre {
  background: var(--bg); border: 1px solid var(--border); border-radius: 8px;
  padding: 0.85rem; overflow: auto; max-height: 52vh; font-size: 0.74rem; color: var(--text);
}
'''


def render_enterprise_js(spec: Dict[str, Any]) -> str:
    """Render zero-XSS modular client JS powering all 10 live business apps, SVG charts, search & API console."""
    cur_sym = spec["currency_symbol"]
    return f'''const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

let CURRENCY = {cur_sym!r};
let currentView = "dashboard";
let currentData = null;

// Progressive fallback for browsers lacking <dialog closedby="any">
if (typeof HTMLDialogElement !== "undefined" && !("closedBy" in HTMLDialogElement.prototype)) {{
  for (const dlg of $$('dialog[closedby="any"]')) {{
    dlg.addEventListener("click", (event) => {{
      if (event.target !== dlg) return;
      const r = dlg.getBoundingClientRect();
      const inside = r.top <= event.clientY && event.clientY <= r.top + r.height && r.left <= event.clientX && event.clientX <= r.left + r.width;
      if (!inside) dlg.close();
    }});
  }}
}}

for (const btn of $$("[data-close-dialog]")) {{
  btn.addEventListener("click", () => {{
    const dlg = btn.closest("dialog");
    if (dlg) dlg.close();
  }});
}}
for (const btn of $$("[data-open-dialog]")) {{
  btn.addEventListener("click", () => {{
    const dlg = document.getElementById(btn.dataset.openDialog);
    if (dlg) dlg.showModal();
  }});
}}

function fmtMoney(val) {{
  return CURRENCY + Number(val || 0).toLocaleString("en-GB", {{ maximumFractionDigits: 0 }});
}}
function fmtMoneyDec(val) {{
  return CURRENCY + Number(val || 0).toLocaleString("en-GB", {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }});
}}

function el(tag, className, text) {{
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}}

function svgEl(tag, attrs = {{}}, text = null) {{
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== null) node.textContent = String(text);
  return node;
}}

async function fetchJson(url, opts = {{}}) {{
  const res = await fetch(url, opts);
  const data = await res.json();
  if (!res.ok || data.ok === false) throw new Error(data.error || `HTTP ${{res.status}}`);
  return data;
}}

function switchView(viewName) {{
  currentView = viewName;
  for (const nav of $$(".nav-item")) {{
    const active = nav.dataset.view === viewName;
    if (active) nav.setAttribute("aria-current", "page");
    else nav.removeAttribute("aria-current");
  }}
  for (const panel of $$(".app-view")) {{
    panel.hidden = panel.dataset.viewPanel !== viewName;
  }}
  if (viewName === "system") loadInlineSchematic();
}}

for (const nav of $$(".nav-item")) {{
  nav.addEventListener("click", () => switchView(nav.dataset.view));
}}
for (const tile of $$("[data-jump]")) {{
  tile.addEventListener("click", () => switchView(tile.dataset.jump));
}}

function renderBarChart(hostId, items, labelKey, valKey, barColor) {{
  const host = document.getElementById(hostId);
  host.replaceChildren();
  const w = 540;
  const rowH = 34;
  const h = Math.max(170, items.length * rowH + 24);
  const maxV = Math.max(1, ...items.map((x) => Number(x[valKey] || 0)));
  const svg = svgEl("svg", {{ viewBox: `0 0 ${{w}} ${{h}}`, role: "img", "aria-label": hostId }});
  items.forEach((it, idx) => {{
    const y = 14 + idx * rowH;
    const val = Number(it[valKey] || 0);
    const barW = Math.max(6, Math.round((val / maxV) * 260));
    const lbl = String(it[labelKey] || "").slice(0, 24);
    svg.append(
      svgEl("text", {{ x: 4, y: y + 17, fill: "currentColor", "font-size": 12, "font-weight": 600 }}, lbl),
      svgEl("rect", {{ x: 175, y: y + 4, width: 260, height: 18, rx: 6, fill: "rgba(148,163,184,0.16)" }}),
      svgEl("rect", {{ x: 175, y: y + 4, width: barW, height: 18, rx: 6, fill: barColor }}),
      svgEl("text", {{ x: 445, y: y + 17, fill: "currentColor", "font-size": 12, "font-weight": 700 }}, fmtMoney(val)),
    );
  }});
  host.append(svg);
}}

function renderKanban(stages, items) {{
  const board = $("#kanban-board");
  board.replaceChildren();
  for (const stage of stages) {{
    const col = el("div", "kanban-col");
    const stageItems = items.filter((it) => it.stage === stage);
    const colVal = stageItems.reduce((acc, it) => acc + Number(it.value_usd || 0), 0);
    const head = el("div", "kanban-col-head");
    head.append(el("span", "", `${{stage}} (${{stageItems.length}})`), el("span", "", fmtMoney(colVal)));
    col.append(head);

    for (const it of stageItems) {{
      const card = el("article", "deal-card");
      card.append(
        el("div", "deal-title", it.title),
        el("div", "deal-meta", `${{it.account || "General"}} · ${{it.division || "Core"}}`),
        el("div", "deal-meta", `${{it.owner}} · ${{it.probability}}% prob`),
      );
      const foot = el("div", "deal-foot");
      foot.append(el("span", "deal-val", fmtMoney(it.value_usd)));
      const idx = stages.indexOf(stage);
      if (idx >= 0 && idx < stages.length - 1) {{
        const nextStage = stages[idx + 1];
        const adv = el("button", "btn secondary small", `-> ${{nextStage}}`);
        adv.type = "button";
        adv.addEventListener("click", async () => {{
          await fetchJson(`/api/pipeline/${{it.id}}`, {{
            method: "PATCH",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ stage: nextStage }}),
          }});
          await loadDashboard();
        }});
        foot.append(adv);
      }}
      card.append(foot);
      col.append(card);
    }}
    board.append(col);
  }}
}}

function renderRecords(records) {{
  const tbody = $("#records-tbody");
  tbody.replaceChildren();
  $("#records-count").textContent = `${{records.length}} contacts`;
  for (const rec of records) {{
    const tr = document.createElement("tr");
    const tdSt = document.createElement("td");
    tdSt.append(el("span", "pill info", rec.status));
    const tdAct = document.createElement("td");
    const delBtn = el("button", "btn danger", "Delete");
    delBtn.type = "button";
    delBtn.addEventListener("click", async () => {{
      await fetchJson(`/api/records/${{rec.id}}`, {{ method: "DELETE" }});
      await loadDashboard();
    }});
    tdAct.append(delBtn);
    tr.append(
      el("td", "", rec.name),
      el("td", "", rec.company || "-"),
      el("td", "mono", rec.email || "-"),
      el("td", "", rec.phone || "-"),
      tdSt,
      el("td", "", rec.owner),
      tdAct,
    );
    tbody.append(tr);
  }}
}}

function renderGrants(grants) {{
  const tbody = $("#grants-tbody");
  tbody.replaceChildren();
  const tot = grants.reduce((a, g) => a + Number(g.ask_amount || 0), 0);
  $("#grants-summary").textContent = `${{grants.length}} active funding routes · Total ask ${{fmtMoney(tot)}}`;
  for (const g of grants) {{
    const tr = document.createElement("tr");
    const tdSt = document.createElement("td");
    const cls = g.status === "Awarded" ? "pill" : (g.status === "Submitted" ? "pill info" : "pill warn");
    tdSt.append(el("span", cls, g.status));
    const tdAct = document.createElement("td");
    if (g.status !== "Awarded") {{
      const btn = el("button", "btn secondary small", "Advance ->");
      btn.type = "button";
      btn.addEventListener("click", async () => {{
        await fetchJson(`/api/grants/${{g.id}}`, {{ method: "PATCH", headers: {{ "Content-Type": "application/json" }}, body: JSON.stringify({{}}) }});
        await loadDashboard();
      }});
      tdAct.append(btn);
    }} else {{
      tdAct.append(el("span", "hint", "Awarded"));
    }}
    tr.append(
      el("td", "mono", g.portal_ref),
      el("td", "", g.title),
      el("td", "", g.funder),
      el("td", "", g.scope),
      el("td", "mono", g.ask_amount > 0 ? fmtMoney(g.ask_amount) : "Compute Only"),
      el("td", "mono", `${{g.readiness_pct}}%`),
      tdSt,
      tdAct,
    );
    tbody.append(tr);
  }}
}}

function renderInvoices(invoices) {{
  const tbody = $("#invoices-tbody");
  tbody.replaceChildren();
  const gross = invoices.reduce((a, i) => a + Number(i.gross_amount || 0), 0);
  const paid = invoices.filter((i) => i.status === "Paid").reduce((a, i) => a + Number(i.gross_amount || 0), 0);
  const vat = invoices.reduce((a, i) => a + Number(i.vat_amount || 0), 0);
  $("#invoices-summary").textContent = `Gross: ${{fmtMoneyDec(gross)}} · Paid: ${{fmtMoneyDec(paid)}} · VAT: ${{fmtMoneyDec(vat)}}`;
  for (const inv of invoices) {{
    const tr = document.createElement("tr");
    const tdSt = document.createElement("td");
    const cls = inv.status === "Paid" ? "pill" : (inv.status === "Sent" ? "pill info" : "pill warn");
    tdSt.append(el("span", cls, inv.status));
    const tdAct = document.createElement("td");
    if (inv.status !== "Paid") {{
      const lbl = inv.status === "Draft" ? "Mark Sent" : "Mark Paid";
      const btn = el("button", "btn secondary small", lbl);
      btn.type = "button";
      btn.addEventListener("click", async () => {{
        await fetchJson(`/api/invoices/${{inv.id}}`, {{ method: "PATCH", headers: {{ "Content-Type": "application/json" }}, body: JSON.stringify({{}}) }});
        await loadDashboard();
      }});
      tdAct.append(btn);
    }} else {{
      tdAct.append(el("span", "hint", "Settled"));
    }}
    tr.append(
      el("td", "mono", inv.invoice_no),
      el("td", "", inv.client),
      el("td", "", inv.description),
      el("td", "mono", fmtMoneyDec(inv.net_amount)),
      el("td", "mono", `${{fmtMoneyDec(inv.vat_amount)}} (${{inv.vat_rate}}%)`),
      el("td", "mono", fmtMoneyDec(inv.gross_amount)),
      el("td", "mono", inv.due_date),
      tdSt,
      tdAct,
    );
    tbody.append(tr);
  }}
}}

function renderProjects(projects) {{
  const grid = $("#projects-grid");
  grid.replaceChildren();
  for (const p of projects) {{
    const card = el("article", "proj-card");
    const top = el("div", "deal-foot");
    top.append(el("strong", "", p.name), el("span", "pill info", p.phase));
    const meta = el("div", "deal-meta", `${{p.division}} · Client: ${{p.client}} · Budget: ${{fmtMoney(p.budget)}} · Due ${{p.target_date}}`);
    const track = el("div", "prog-track");
    const fill = el("div", "prog-fill");
    fill.style.width = `${{p.progress_pct}}%`;
    track.append(fill);
    const foot = el("div", "deal-foot");
    foot.append(el("span", "mono", `${{p.progress_pct}}% complete · Lead: ${{p.lead}}`));
    if (p.progress_pct < 100) {{
      const btn = el("button", "btn secondary small", "+10% Progress");
      btn.type = "button";
      btn.addEventListener("click", async () => {{
        await fetchJson(`/api/projects/${{p.id}}`, {{
          method: "PATCH",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ delta: 10 }}),
        }});
        await loadDashboard();
      }});
      foot.append(btn);
    }}
    card.append(top, meta, track, foot);
    grid.append(card);
  }}
}}

function renderContracts(contracts) {{
  const tbody = $("#contracts-tbody");
  tbody.replaceChildren();
  for (const c of contracts) {{
    const tr = document.createElement("tr");
    const tdSt = document.createElement("td");
    tdSt.append(el("span", c.review_status === "Approved" ? "pill" : "pill warn", c.review_status));
    const tdAct = document.createElement("td");
    const btn = el("button", "btn secondary small", c.review_status === "Approved" ? "Re-open Gate" : "Approve Gate");
    btn.type = "button";
    btn.addEventListener("click", async () => {{
      await fetchJson(`/api/contracts/${{c.id}}`, {{ method: "PATCH", headers: {{ "Content-Type": "application/json" }}, body: JSON.stringify({{}}) }});
      await loadDashboard();
    }});
    tdAct.append(btn);
    tr.append(
      el("td", "", c.title),
      el("td", "", c.category),
      el("td", "", c.counterparty),
      el("td", "mono", `${{String(c.sha256_hash || "").slice(0, 16)}}...`),
      tdSt,
      tdAct,
    );
    tbody.append(tr);
  }}
}}

function renderTickets(tickets) {{
  const tbody = $("#tickets-tbody");
  tbody.replaceChildren();
  for (const t of tickets) {{
    const tr = document.createElement("tr");
    const tdPr = document.createElement("td");
    const prCls = t.priority === "Critical" ? "pill crit" : (t.priority === "High" ? "pill warn" : "pill info");
    tdPr.append(el("span", prCls, t.priority));
    const tdSt = document.createElement("td");
    tdSt.append(el("span", t.status === "Resolved" ? "pill" : "pill warn", t.status));
    const tdAct = document.createElement("td");
    if (t.status !== "Resolved") {{
      const btn = el("button", "btn secondary small", t.status === "Open" ? "Start Work" : "Resolve");
      btn.type = "button";
      btn.addEventListener("click", async () => {{
        await fetchJson(`/api/tickets/${{t.id}}`, {{ method: "PATCH", headers: {{ "Content-Type": "application/json" }}, body: JSON.stringify({{}}) }});
        await loadDashboard();
      }});
      tdAct.append(btn);
    }} else {{
      tdAct.append(el("span", "hint", "Closed"));
    }}
    tr.append(
      el("td", "mono", t.ticket_code),
      el("td", "", t.requester),
      el("td", "", t.subject),
      el("td", "", t.category),
      tdPr,
      tdSt,
      el("td", "", t.assignee),
      tdAct,
    );
    tbody.append(tr);
  }}
}}

function renderTasks(tasks) {{
  const tbody = $("#tasks-tbody");
  tbody.replaceChildren();
  for (const tk of tasks) {{
    const tr = document.createElement("tr");
    const tdSt = document.createElement("td");
    tdSt.append(el("span", tk.status === "Done" ? "pill" : "pill info", tk.status));
    const tdAct = document.createElement("td");
    const btn = el("button", "btn secondary small", tk.status === "Done" ? "Re-open" : "Mark Done");
    btn.type = "button";
    btn.addEventListener("click", async () => {{
      await fetchJson(`/api/tasks/${{tk.id}}`, {{ method: "PATCH", headers: {{ "Content-Type": "application/json" }}, body: JSON.stringify({{}}) }});
      await loadDashboard();
    }});
    tdAct.append(btn);
    tr.append(
      el("td", "", tk.member_name),
      el("td", "", tk.role),
      el("td", "", tk.department),
      el("td", "", tk.task_title),
      el("td", "", tk.priority),
      el("td", "mono", tk.due_date),
      tdSt,
      tdAct,
    );
    tbody.append(tr);
  }}
}}

function renderActivities(activities) {{
  const list = $("#activity-list");
  list.replaceChildren();
  for (const act of activities) {{
    const li = el("li", "activity-item");
    li.append(
      el("span", "activity-kind", act.kind),
      el("span", "", act.summary),
      el("span", "activity-time", `${{act.actor}} · ${{act.created_at}} · sha256:${{act.receipt_hash || "ok"}}`),
    );
    list.append(li);
  }}
}}

async function loadInlineSchematic() {{
  try {{
    const data = await fetchJson("/api/schematic");
    $("#inline-schematic-pre").textContent = JSON.stringify(data.schematic, null, 2);
  }} catch (_e) {{}}
}}

async function loadDashboard() {{
  const data = await fetchJson("/api/suite");
  currentData = data;
  CURRENCY = data.currency_symbol || CURRENCY;
  const c = data.company || {{}};
  const k = data.kpis || {{}};

  $("#company-legal").textContent = c.legal_name || "Enterprise Business OS";
  $("#company-meta").textContent = `Trading as ${{c.trading_name || ""}} · Reg ${{c.company_number || ""}} · ${{c.location || ""}} · ${{c.website || ""}}`;
  $("#fy-turnover").textContent = fmtMoney(c.fy_turnover || 0);
  $("#fy-profit").textContent = fmtMoney(c.fy_profit || 0);

  const badgeRow = $("#company-badges");
  badgeRow.replaceChildren();
  for (const b of (c.recognition_badges || [])) badgeRow.append(el("span", "meta-badge", b));

  $("#kpi-total").textContent = fmtMoney(k.total_pipeline_value);
  $("#kpi-weighted-sub").textContent = `Weighted forecast: ${{fmtMoney(k.weighted_forecast_value)}}`;
  $("#kpi-won").textContent = fmtMoney(k.closed_won_value);
  $("#kpi-items-sub").textContent = `${{k.total_pipeline_items || 0}} active deals`;
  $("#kpi-grants").textContent = fmtMoney(k.grants_pipeline_value);
  $("#kpi-grants-sub").textContent = `${{k.grants_count || 0}} UKRI / Innovate UK / AIRR routes`;
  $("#kpi-collected").textContent = fmtMoney(k.collected_revenue);
  $("#kpi-invoiced-sub").textContent = `Gross billed: ${{fmtMoney(k.invoiced_gross_total)}} · VAT: ${{fmtMoney(k.vat_tracked)}}`;
  $("#kpi-projects").textContent = `${{k.projects_count || 0}} Active (${{k.avg_project_progress || 0}}%)`;
  $("#kpi-vault-sub").textContent = `Evidence Vault: ${{k.approved_evidence_docs || 0}}/${{k.total_evidence_docs || 0}} approved`;
  $("#kpi-records").textContent = `${{k.total_records || 0}} Contacts`;
  $("#kpi-tickets-sub").textContent = `${{k.open_tickets || 0}} open tickets · ${{k.tasks_done || 0}}/${{k.tasks_total || 0}} tasks done`;

  $("#nb-contacts").textContent = String((data.records || []).length);
  $("#nb-pipeline").textContent = String((data.pipeline || []).length);
  $("#nb-grants").textContent = String((data.grants || []).length);
  $("#nb-invoices").textContent = String((data.invoices || []).length);
  $("#nb-projects").textContent = String((data.projects || []).length);
  $("#nb-contracts").textContent = String((data.contracts || []).length);
  $("#nb-tickets").textContent = String(k.open_tickets || 0);
  $("#nb-team").textContent = String((data.tasks || []).length);

  renderBarChart("chart-funnel", (data.analytics && data.analytics.stage_funnel) || [], "stage", "value", "#38bdf8");
  renderBarChart("chart-divisions", (data.analytics && data.analytics.division_pipeline) || [], "division", "value", "#a78bfa");
  renderKanban(data.stages || [], data.pipeline || []);
  renderRecords(data.records || []);
  renderGrants(data.grants || []);
  renderInvoices(data.invoices || []);
  renderProjects(data.projects || []);
  renderContracts(data.contracts || []);
  renderTickets(data.tickets || []);
  renderTasks(data.tasks || []);
  renderActivities(data.activities || []);
}}

// Topbar triggers
$("#btn-new-record").addEventListener("click", () => $("#record-dialog").showModal());
$("#btn-new-deal").addEventListener("click", () => $("#deal-dialog").showModal());
$("#btn-new-invoice").addEventListener("click", () => $("#invoice-dialog").showModal());
$("#btn-schematic").addEventListener("click", async () => {{
  $("#schematic-dialog").showModal();
  const data = await fetchJson("/api/schematic");
  $("#schematic-json").textContent = JSON.stringify(data.schematic, null, 2);
}});

// Wire all 8 creation forms
function wireForm(formId, dialogId, endpoint) {{
  const form = document.getElementById(formId);
  if (!form) return;
  form.addEventListener("submit", async (e) => {{
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(e.target).entries());
    await fetchJson(endpoint, {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify(payload),
    }});
    e.target.reset();
    document.getElementById(dialogId).close();
    await loadDashboard();
  }});
}}

wireForm("record-form", "record-dialog", "/api/records");
wireForm("deal-form", "deal-dialog", "/api/pipeline");
wireForm("grant-form", "grant-dialog", "/api/grants");
wireForm("invoice-form", "invoice-dialog", "/api/invoices");
wireForm("project-form", "project-dialog", "/api/projects");
wireForm("contract-form", "contract-dialog", "/api/contracts");
wireForm("ticket-form", "ticket-dialog", "/api/tickets");
wireForm("task-form", "task-dialog", "/api/tasks");

// Global cross-module search
const searchBox = $("#search-input");
const searchPop = $("#global-search-results");
searchBox.addEventListener("input", async () => {{
  const q = searchBox.value.trim();
  if (!q) {{
    searchPop.hidden = true;
    searchPop.replaceChildren();
    return;
  }}
  const res = await fetchJson(`/api/search?q=${{encodeURIComponent(q)}}`);
  searchPop.replaceChildren();
  if (!res.hits || res.hits.length === 0) {{
    searchPop.append(el("div", "hint", `No matches for "${{q}}"`));
  }} else {{
    for (const h of res.hits.slice(0, 10)) {{
      const btn = el("button", "search-hit");
      btn.type = "button";
      btn.append(el("strong", "", h.label), el("span", "hint", `[${{h.module}}] ${{h.detail}}`));
      btn.addEventListener("click", () => {{
        searchPop.hidden = true;
        switchView(h.module);
      }});
      searchPop.append(btn);
    }}
  }}
  searchPop.hidden = false;
}});

// Live API Explorer
$("#btn-run-api").addEventListener("click", async () => {{
  const ep = $("#api-endpoint-select").value;
  const data = await fetchJson(ep);
  $("#api-response-pre").textContent = JSON.stringify(data, null, 2);
}});

// 3-State Theme Switcher (Modern Web Guidance <meta name="color-scheme">)
for (const btn of $$("[data-theme-set]")) {{
  btn.addEventListener("click", () => {{
    const mode = btn.dataset.themeSet;
    const meta = document.querySelector('meta[name="color-scheme"]');
    if (mode === "system") {{
      try {{ localStorage.removeItem("color-scheme"); }} catch (_e) {{}}
      meta.content = "light dark";
    }} else {{
      try {{ localStorage.setItem("color-scheme", mode); }} catch (_e) {{}}
      meta.content = mode;
    }}
  }});
}}

''' + _pro_js_ext() + _f500_js_ext()


def render_enterprise_backtest_py(spec: Dict[str, Any]) -> str:
    """14-point automated live HTTP CRUD + Multi-Module Workflow + Server Restart Persistence Back-Test."""
    stages = list(spec["stages"])
    next_stage = stages[1] if len(stages) > 1 else stages[0]
    return f'''"""14-Point Live HTTP CRUD, VAT, SHA-256 Gate & Restart Persistence Back-Test for {spec["trading_name"]}."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import threading
import urllib.request

APP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_ROOT / "backend"))

from server import create_server  # noqa: E402


def _req(url: str, method: str = "GET", body: dict | None = None) -> tuple[int, bytes]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {{"Content-Type": "application/json"}} if data is not None else {{}}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5.0) as resp:
        return resp.status, resp.read()


def run_backtest() -> dict:
    passed = 0
    total = 24
    with tempfile.TemporaryDirectory(prefix="aureon_ent_bt_", ignore_cleanup_errors=True) as tmp:
        db_file = Path(tmp) / "backtest.sqlite3"

        # ── Run 1: Live Server Boot & All 10 Business Apps CRUD ──
        srv1 = create_server("127.0.0.1", 0, db_file)
        port1 = srv1.server_address[1]
        base1 = f"http://127.0.0.1:{{port1}}"
        t1 = threading.Thread(target=srv1.serve_forever, daemon=True)
        t1.start()
        try:
            st, raw = _req(f"{{base1}}/api/health")
            assert st == 200 and json.loads(raw)["modules"] == 16
            passed += 1

            st, html_raw = _req(f"{{base1}}/")
            html = html_raw.decode("utf-8")
            assert st == 200 and "<dialog" in html and "app.js" in html and "view-grants" in html and "view-invoices" in html
            passed += 1

            st, raw = _req(f"{{base1}}/api/suite")
            suite = json.loads(raw)
            assert st == 200 and suite["kpis"]["total_records"] >= 4 and len(suite["grants"]) >= 3 and len(suite["invoices"]) >= 3
            passed += 1

            st, raw = _req(f"{{base1}}/api/records", method="POST", body={{"name": "Backtest Client", "company": "Aureon QA", "email": "qa@aureon.local", "status": "Client", "owner": "Gary"}})
            created_rec = json.loads(raw)["record"]
            assert st == 201 and created_rec["name"] == "Backtest Client"
            passed += 1

            st, raw = _req(f"{{base1}}/api/pipeline", method="POST", body={{"title": "Backtest Enterprise Deal", "account": "Aureon QA", "value_usd": 75000, "stage": {stages[0]!r}, "probability": 40, "owner": "Gary"}})
            created_item = json.loads(raw)["item"]
            assert st == 201 and created_item["title"] == "Backtest Enterprise Deal"
            passed += 1

            st, raw = _req(f"{{base1}}/api/pipeline/{{created_item['id']}}", method="PATCH", body={{"stage": {next_stage!r}}})
            assert st == 200 and json.loads(raw)["item"]["stage"] == {next_stage!r}
            passed += 1

            st, raw = _req(f"{{base1}}/api/grants", method="POST", body={{"title": "Backtest UKRI Bid", "funder": "Innovate UK", "ask_amount": 350000, "portal_ref": "IFS-QA"}})
            g = json.loads(raw)["grant"]
            st2, raw2 = _req(f"{{base1}}/api/grants/{{g['id']}}", method="PATCH", body={{}})
            assert st == 201 and st2 == 200 and json.loads(raw2)["grant"]["status"] == "Submitted"
            passed += 1

            st, raw = _req(f"{{base1}}/api/invoices", method="POST", body={{"client": "Aureon QA", "description": "VAT Backtest", "net_amount": 10000, "vat_rate": 20}})
            inv = json.loads(raw)["invoice"]
            assert st == 201 and abs(inv["vat_amount"] - 2000.0) < 0.01 and abs(inv["gross_amount"] - 12000.0) < 0.01
            passed += 1

            st, raw = _req(f"{{base1}}/api/projects", method="POST", body={{"name": "Backtest Delivery Track", "budget": 40000}})
            pr = json.loads(raw)["project"]
            st2, raw2 = _req(f"{{base1}}/api/projects/{{pr['id']}}", method="PATCH", body={{"delta": 25}})
            assert st == 201 and st2 == 200 and json.loads(raw2)["project"]["progress_pct"] == 35
            passed += 1

            st, raw = _req(f"{{base1}}/api/contracts", method="POST", body={{"title": "Backtest Compliance NDA", "counterparty": "Aureon QA"}})
            c = json.loads(raw)["contract"]
            st2, raw2 = _req(f"{{base1}}/api/contracts/{{c['id']}}", method="PATCH", body={{}})
            assert st == 201 and len(c["sha256_hash"]) == 64 and st2 == 200 and json.loads(raw2)["contract"]["review_status"] == "Approved"
            passed += 1

            st, raw = _req(f"{{base1}}/api/tickets", method="POST", body={{"requester": "Aureon QA", "subject": "Backtest SLA Check", "priority": "High"}})
            tk = json.loads(raw)["ticket"]
            st2, raw2 = _req(f"{{base1}}/api/tickets/{{tk['id']}}", method="PATCH", body={{}})
            assert st == 201 and st2 == 200 and json.loads(raw2)["ticket"]["status"] == "In Progress"
            passed += 1

            st, raw = _req(f"{{base1}}/api/tasks", method="POST", body={{"member_name": "Gary", "task_title": "Backtest Task"}})
            task = json.loads(raw)["task"]
            st2, raw2 = _req(f"{{base1}}/api/tasks/{{task['id']}}", method="PATCH", body={{}})
            assert st == 201 and st2 == 200 and json.loads(raw2)["task"]["status"] == "Done"
            passed += 1

            st, raw = _req(f"{{base1}}/api/workflows")
            wfs = json.loads(raw)["workflows"]
            assert st == 200 and len(wfs) >= 4
            st_r, raw_r = _req(f"{{base1}}/api/workflows/{{wfs[0]['id']}}/run", method="POST", body={{}})
            assert st_r == 200 and json.loads(raw_r)["workflow"]["run_count"] >= 1
            passed += 1

            st, raw = _req(f"{{base1}}/api/accounts/360?q=Backtest")
            a360 = json.loads(raw)
            assert st == 200 and a360["summary"]["deals_count"] >= 1
            passed += 1

            st, raw = _req(f"{{base1}}/api/forecast")
            assert st == 200 and len(json.loads(raw)["forecast"]) == 6
            passed += 1

            st, raw = _req(f"{{base1}}/api/market-research")
            assert st == 200 and "market_research" in json.loads(raw)
            passed += 1

            # ── Fortune-500 Corporate Modules (Apps 13-16) ──
            st, raw = _req(f"{{base1}}/api/governance")
            gov = json.loads(raw)
            assert st == 200 and len(gov["roles"]) >= 5 and gov["chain_integrity"]["ok"] is True
            passed += 1

            st, raw = _req(f"{{base1}}/api/governance/audit", method="POST", body={{"action": "Backtest Board Sign-Off", "role": "CEO", "detail": "Automated SHA-256 chain test"}})
            aud_res = json.loads(raw)
            assert st == 201 and aud_res["chain_integrity"]["ok"] is True and aud_res["chain_integrity"]["tampered_blocks"] == 0
            passed += 1

            st, raw = _req(f"{{base1}}/api/governance/verify-chain")
            vc = json.loads(raw)
            assert st == 200 and vc["ok"] is True and vc["verified_blocks"] >= 6
            passed += 1

            st, raw = _req(f"{{base1}}/api/treasury?currency=EUR")
            tr_eur = json.loads(raw)
            st_t, raw_t = _req(f"{{base1}}/api/treasury", method="POST", body={{"entry_type": "Revenue", "category": "Backtest", "description": "Enterprise Q2 Subscription", "amount_gbp": 25000}})
            assert st == 200 and tr_eur["currency"] == "EUR" and len(tr_eur["quarterly_pnl"]) == 6 and st_t == 201
            passed += 1

            st, raw = _req(f"{{base1}}/api/okrs", method="POST", body={{"objective": "Backtest Fortune-500 OKR", "key_result": "100% pass", "department": "Executive", "progress_pct": 50}})
            okr_id = json.loads(raw)["okr"]["id"]
            st2, raw2 = _req(f"{{base1}}/api/okrs/{{okr_id}}", method="PATCH", body={{"delta": 20}})
            assert st == 201 and st2 == 200 and json.loads(raw2)["okr"]["progress_pct"] == 70
            passed += 1

            st, raw = _req(f"{{base1}}/api/borg-vault")
            bv = json.loads(raw)
            assert st == 200 and bv["ok"] is True
            passed += 1
        finally:
            srv1.shutdown()
            srv1.server_close()
            t1.join(timeout=3.0)

        # ── Run 2: Full Server Restart Persistence & Export Verification ──
        srv2 = create_server("127.0.0.1", 0, db_file)
        port2 = srv2.server_address[1]
        base2 = f"http://127.0.0.1:{{port2}}"
        t2 = threading.Thread(target=srv2.serve_forever, daemon=True)
        t2.start()
        try:
            st, raw = _req(f"{{base2}}/api/search?q=Backtest")
            sr = json.loads(raw)
            assert st == 200 and sr["total_hits"] >= 6
            passed += 1

            st_csv, csv_raw = _req(f"{{base2}}/api/export.csv")
            st_b, b_raw = _req(f"{{base2}}/api/export/bundle.json")
            st_del, del_raw = _req(f"{{base2}}/api/records/{{created_rec['id']}}", method="DELETE")
            assert st_csv == 200 and "Backtest Client" in csv_raw.decode("utf-8")
            assert st_b == 200 and "company" in json.loads(b_raw)
            assert st_del == 200 and json.loads(del_raw)["ok"] is True
            passed += 1
        finally:
            srv2.shutdown()
            srv2.server_close()
            t2.join(timeout=3.0)

    return {{"ok": passed == total, "passed": passed, "total": total, "restart_persistence_verified": True}}


if __name__ == "__main__":
    print(json.dumps(run_backtest()))
'''


__all__ = [
    "build_enterprise_company_spec",
    "is_enterprise_business_suite_request",
    "render_enterprise_backtest_py",
    "render_enterprise_css",
    "render_enterprise_database_py",
    "render_enterprise_html",
    "render_enterprise_js",
    "render_enterprise_server_py",
    "render_fortune500_walkthrough_markdown",
]
