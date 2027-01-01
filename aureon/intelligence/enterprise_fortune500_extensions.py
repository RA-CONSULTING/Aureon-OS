#!/usr/bin/env python3
"""Fortune-500 Corporate Enterprise Extensions (Apps 13-16) for Aureon Enterprise Business OS.

Extends the 12-App Pro Business OS into a complete 16-Application Fortune-500 Corporate
Operating System running 100% locally at £0/month with zero cloud lock-in:

  App 13 · Corporate Governance, RBAC & Tamper-Evident SHA-256 Hash-Chained Audit Ledger
  App 14 · Boardroom Finance, P&L Statement, Multi-Currency Treasury (GBP / EUR / USD) & Runway
  App 15 · People Ops, Quarterly Corporate OKRs & Departmental Performance Hub
  App 16 · Borg Intelligence Vault & Complete Human Setup Walkthrough Studio (Native <details> Accordions)

Follows Modern Web Guidance (accessible native `<details>` accordions with no headings inside
`<summary>`, responsive `<div tabindex="0" role="region">` tables, native `<dialog closedby="any">`,
`light-dark()` theming, `prefers-reduced-motion`, and zero-XSS DOM/SVG construction).

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

from typing import Any, Dict


def render_fortune500_db_extension_py() -> str:
    """SQLite Fortune-500 tables: SHA-256 hash-chained audit ledger, compliance controls, treasury & OKRs."""
    return '''

class EnterpriseFortune500Extensions:
    """Fortune-500 Corporate Suite: RBAC + SHA-256 Hash-Chained Audit Ledger, Boardroom P&L/Treasury, OKRs & Borg Vault."""

    FX_RATES = {"GBP": 1.0, "EUR": 1.18, "USD": 1.27}
    FX_SYMBOLS = {"GBP": "£", "EUR": "€", "USD": "$"}

    RBAC_ROLES = [
        {
            "id": "CEO",
            "title": "CEO / Founder",
            "clearance": "Board & Root Sovereign",
            "modules": "All 16 Apps · Sign-Off · Audit Seal · Treasury · Grants",
            "permissions": ["read_all", "write_all", "approve_contracts", "seal_audit", "manage_treasury"],
        },
        {
            "id": "CFO",
            "title": "CFO / Finance Director",
            "clearance": "Executive Financial Control",
            "modules": "Boardroom P&L · Multi-Currency Treasury · UK VAT Ledger · Grants",
            "permissions": ["read_all", "write_finance", "manage_treasury", "export_ledgers"],
        },
        {
            "id": "CTO",
            "title": "CTO / Principal Architect",
            "clearance": "Engineering & Borg Collective",
            "modules": "R&D Projects · System Schematic · REST API · Borg Vault · Workflows",
            "permissions": ["read_all", "write_engineering", "run_workflows", "inspect_borg"],
        },
        {
            "id": "LEGAL",
            "title": "General Counsel / Compliance",
            "clearance": "Regulatory & IP Ring-Fence",
            "modules": "SHA-256 Audit Ledger · Contracts & NDAs · ISO-27001 / UK GDPR / NSI Act",
            "permissions": ["read_all", "approve_contracts", "seal_audit", "verify_chain"],
        },
        {
            "id": "SALES",
            "title": "VP Sales & Brokerage",
            "clearance": "Commercial Revenue Operations",
            "modules": "CRM 360° · Drag-and-Drop Kanban · 6M Forecast · Market Scorecard",
            "permissions": ["read_commercial", "write_crm", "write_pipeline"],
        },
    ]

    SEED_CONTROLS = [
        ("COMP-01", "Companies House NI Statutory Filings", "Corporate Law", "Verified", 100, "Gary", "Annual accounts & confirmation statement tracked for company registration"),
        ("GDPR-02", "UK GDPR & Data Sovereignty (100% Local SQLite)", "Data Privacy", "Verified", 100, "Gary", "Zero third-party cloud PII leakage; bank/UTR/raw VAT auto-redacted"),
        ("ISO-03", "ISO/IEC 27001 Annex A Cryptographic Evidence", "Information Security", "Verified", 96, "Gary", "SHA-256 hash-chained audit ledger + Stage-0 AST zero-eval gate"),
        ("IPRF-04", "Background MIT vs Foreground IP Ring-Fence", "IP Governance", "Verified", 100, "Gary", "Strict ring-fencing between Aureon-OS open MIT core and commercial hardware IP"),
        ("NSI-05", "UKRI TR&I & National Security (NSI Act) Gate", "Regulatory", "Review Due", 88, "Lukasz", "Dual-use & export control screening active for all Innovate UK bids"),
        ("BC-06", "Business Continuity & Offline WAL Recovery", "Resilience", "Verified", 98, "Lukasz", "SQLite WAL persistence + 1-click JSON/CSV corporate disaster backups"),
    ]

    SEED_AUDIT_EVENTS = [
        ("Gary Anthony Leckey", "CEO", "Corporate Filing", "FY2026 Accounts Recorded", "Synced filed turnover and operating profit telemetry into Boardroom Treasury"),
        ("Gary Anthony Leckey", "CEO", "IP Governance", "IP Ring-Fence Sealed", "Verified separation between Aureon-OS MIT Background IP and Foreground R&D IP"),
        ("Aureon Evidence Engine", "LEGAL", "Security Audit", "Stage-0 AST Gate Passed", "Zero forbidden exec/eval/shell injections across full 16-app corporate stack"),
        ("Lukasz Zuchowsky", "CTO", "Borg Collective", "Market Intelligence Assimilated", "Live competitor websites & GitHub OSS benchmarks folded into 64-bit Mycelia"),
        ("Finance Controller", "CFO", "Tax & VAT", "UK VAT Ledger Reconciled", "Auto-computed 20% UK standard VAT and 0% cross-border ROI export schedules"),
    ]

    SEED_TREASURY = [
        ("Revenue", "Commercial Retainers & Pilots", "FY2026 Core Consulting, Brokerage & AI Automation Revenue", 100497.0, "GBP", "Booked", "FY2026", "Gary"),
        ("OpEx", "Operating Costs & Delivery", "FY2026 Infrastructure, Insurance, Advisory & Direct Delivery Costs", -41200.0, "GBP", "Booked", "FY2026", "Finance"),
        ("Reserve", "Retained Corporate Treasury", "Opening FY2027 Sovereign Cash Reserve & Working Capital Buffer", 59297.0, "GBP", "Cleared", "Q1 2027", "Gary"),
        ("R&D CapEx", "Local GPU & FPGA Hardware Lab", "On-Prem RTX 5060 Local Compute + Edge-GPNC FPGA Eval Kit Allocation", -8400.0, "GBP", "Planned", "Q1 2027", "Gary"),
        ("Revenue", "Q1 2027 Commercial Billings", "Evidence OS Pilot + SRC Engineering Automation + GPNC Benchmark", 34800.0, "GBP", "Forecast", "Q1 2027", "Gary"),
        ("Grant", "Non-Dilutive R&D Pipeline (Weighted)", "Innovate UK / UKRI Strand 1 & SME Champions Weighted Cash Allocation", 145000.0, "GBP", "Weighted", "Q2 2027", "Lukasz"),
    ]

    SEED_OKRS = [
        ("Launch Aureon Evidence OS v1.0 Enterprise GA", "Sign 5 regulated UK/ROI design partners with 100% SHA-256 audit acceptance", "Aureon Evidence OS", "Gary Anthony Leckey", "Q1 2027", 82, "On Track"),
        ("Win UKRI / Innovate UK Non-Dilutive R&D Grants", "Submit Strand 1 Edge-GPNC & Challenge 3 bids with >90% readiness score", "Grants & Funding", "Gary Anthony Leckey", "Q1 2027", 90, "On Track"),
        ("Scale Cross-Border NI -> ROI -> GB Revenue", "Close £250k annual recurring commercial automation & advisory pipeline", "SRC Engineering", "Lukasz Zuchowsky", "Q1 2027", 68, "On Track"),
        ("Lead Sub-2-Bit Local Sovereign AI Benchmarks", "Maintain 1.75-bit GPNC CUDA kernel + 28/28 local compilers at 100/100 OS audit", "Aureon-OS & R&D", "Gary Anthony Leckey", "Q1 2027", 96, "On Track"),
        ("Zero-Defect Fortune-500 Governance & Compliance", "100% hash-chained audit verification, ISO-27001 readiness & UK GDPR sovereignty", "Governance & Legal", "Lukasz Zuchowsky", "Q1 2027", 94, "On Track"),
    ]

    def __init__(self, db: AppDatabase) -> None:
        self.db = db
        self._init_f500_tables()

    @staticmethod
    def _hash_block(prev_hash: str, actor: str, role: str, category: str, action: str, detail: str, created_at: str) -> str:
        payload = f"{prev_hash}|{actor}|{role}|{category}|{action}|{detail}|{created_at}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _init_f500_tables(self) -> None:
        with self.db._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS governance_audit_chain (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'CEO',
                    category TEXT NOT NULL DEFAULT 'Governance',
                    action TEXT NOT NULL,
                    detail TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS compliance_controls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    control_code TEXT NOT NULL,
                    title TEXT NOT NULL,
                    framework TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Verified',
                    score_pct INTEGER NOT NULL DEFAULT 95,
                    owner TEXT NOT NULL DEFAULT 'Gary',
                    notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS treasury_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_type TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    amount_gbp REAL NOT NULL DEFAULT 0,
                    currency TEXT NOT NULL DEFAULT 'GBP',
                    status TEXT NOT NULL DEFAULT 'Booked',
                    period TEXT NOT NULL DEFAULT 'Q1 2027',
                    owner TEXT NOT NULL DEFAULT 'Gary',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS corporate_okrs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    objective TEXT NOT NULL,
                    key_result TEXT NOT NULL,
                    department TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    quarter TEXT NOT NULL DEFAULT 'Q1 2027',
                    progress_pct INTEGER NOT NULL DEFAULT 50,
                    status TEXT NOT NULL DEFAULT 'On Track',
                    updated_at TEXT NOT NULL
                );
                """
            )
            now = _utc_now()
            if int(conn.execute("SELECT COUNT(*) AS c FROM compliance_controls").fetchone()["c"]) == 0:
                conn.executemany(
                    "INSERT INTO compliance_controls (control_code, title, framework, status, score_pct, owner, notes, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, d, int(e), f, g, now) for a, b, c, d, e, f, g in self.SEED_CONTROLS],
                )
            if int(conn.execute("SELECT COUNT(*) AS c FROM governance_audit_chain").fetchone()["c"]) == 0:
                prev = "0" * 64
                for actor, role, cat, act, det in self.SEED_AUDIT_EVENTS:
                    eh = self._hash_block(prev, actor, role, cat, act, det, now)
                    conn.execute(
                        "INSERT INTO governance_audit_chain (prev_hash, entry_hash, actor, role, category, action, detail, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (prev, eh, actor, role, cat, act, det, now),
                    )
                    prev = eh
            if int(conn.execute("SELECT COUNT(*) AS c FROM treasury_ledger").fetchone()["c"]) == 0:
                conn.executemany(
                    "INSERT INTO treasury_ledger (entry_type, category, description, amount_gbp, currency, status, period, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, float(d), e, f, g, h, now) for a, b, c, d, e, f, g, h in self.SEED_TREASURY],
                )
            if int(conn.execute("SELECT COUNT(*) AS c FROM corporate_okrs").fetchone()["c"]) == 0:
                conn.executemany(
                    "INSERT INTO corporate_okrs (objective, key_result, department, owner, quarter, progress_pct, status, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [(a, b, c, d, e, int(f), g, now) for a, b, c, d, e, f, g in self.SEED_OKRS],
                )

    def append_audit_block(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        action = str(payload.get("action") or "").strip()
        if not action:
            raise ValueError("Field 'action' is required")
        actor = str(payload.get("actor") or SPEC["director"]).strip()
        role = str(payload.get("role") or "CEO").strip().upper()
        category = str(payload.get("category") or "Board Resolution").strip()
        detail = str(payload.get("detail") or "Sealed into immutable SHA-256 governance ledger").strip()
        now = _utc_now()
        with self.db._connect() as conn:
            last = conn.execute("SELECT entry_hash FROM governance_audit_chain ORDER BY id DESC LIMIT 1").fetchone()
            prev = str(last["entry_hash"]) if last else ("0" * 64)
            eh = self._hash_block(prev, actor, role, category, action, detail, now)
            cur = conn.execute(
                "INSERT INTO governance_audit_chain (prev_hash, entry_hash, actor, role, category, action, detail, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (prev, eh, actor, role, category, action, detail, now),
            )
            bid = int(cur.lastrowid)
            self.db._log(conn, f"Audit Seal [{role}]", f"{action} ({eh[:12]}...)", actor, now)
            return dict(conn.execute("SELECT * FROM governance_audit_chain WHERE id = ?", (bid,)).fetchone())

    def verify_audit_chain(self) -> Dict[str, Any]:
        with self.db._connect() as conn:
            rows = [dict(r) for r in conn.execute("SELECT * FROM governance_audit_chain ORDER BY id ASC").fetchall()]
        expected_prev = "0" * 64
        tampered = 0
        for row in rows:
            calc = self._hash_block(
                row["prev_hash"],
                row["actor"],
                row["role"],
                row["category"],
                row["action"],
                row["detail"],
                row["created_at"],
            )
            if row["prev_hash"] != expected_prev or row["entry_hash"] != calc:
                tampered += 1
            expected_prev = row["entry_hash"]
        return {
            "ok": tampered == 0 and len(rows) > 0,
            "verified_blocks": len(rows) - tampered,
            "total_blocks": len(rows),
            "tampered_blocks": tampered,
            "head_hash": rows[-1]["entry_hash"] if rows else ("0" * 64),
        }

    def governance_snapshot(self) -> Dict[str, Any]:
        with self.db._connect() as conn:
            controls = [dict(r) for r in conn.execute("SELECT * FROM compliance_controls ORDER BY id ASC").fetchall()]
            blocks = [dict(r) for r in conn.execute("SELECT * FROM governance_audit_chain ORDER BY id DESC LIMIT 40").fetchall()]
        avg_score = round(sum(int(c["score_pct"]) for c in controls) / max(1, len(controls)), 1)
        return {
            "roles": list(self.RBAC_ROLES),
            "controls": controls,
            "avg_compliance_score": avg_score,
            "audit_chain": blocks,
            "chain_integrity": self.verify_audit_chain(),
        }

    def cycle_control(self, control_id: int) -> Dict[str, Any] | None:
        order = ("Review Due", "In Audit", "Verified")
        now = _utc_now()
        with self.db._connect() as conn:
            ex = conn.execute("SELECT * FROM compliance_controls WHERE id = ?", (int(control_id),)).fetchone()
            if not ex:
                return None
            cur_st = str(ex["status"])
            nxt = order[(order.index(cur_st) + 1) % len(order)] if cur_st in order else "Verified"
            nxt_score = 100 if nxt == "Verified" else (92 if nxt == "In Audit" else 85)
            conn.execute(
                "UPDATE compliance_controls SET status = ?, score_pct = ?, updated_at = ? WHERE id = ?",
                (nxt, nxt_score, now, int(control_id)),
            )
            row = dict(conn.execute("SELECT * FROM compliance_controls WHERE id = ?", (int(control_id),)).fetchone())
        self.append_audit_block({
            "actor": str(row["owner"]),
            "role": "LEGAL",
            "category": row["framework"],
            "action": f"Control {row['control_code']} -> {nxt}",
            "detail": f"{row['title']} updated to {nxt} ({nxt_score}%)",
        })
        return row

    def create_treasury_entry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        desc = str(payload.get("description") or "").strip()
        if not desc:
            raise ValueError("Field 'description' is required")
        etype = str(payload.get("entry_type") or "Revenue").strip()
        cat = str(payload.get("category") or "Corporate Operations").strip()
        amt = float(payload.get("amount_gbp") or 0.0)
        if etype in ("OpEx", "R&D CapEx") and amt > 0:
            amt = -amt
        ccy = str(payload.get("currency") or "GBP").strip().upper()
        if ccy not in self.FX_RATES:
            ccy = "GBP"
        status = str(payload.get("status") or "Booked").strip()
        period = str(payload.get("period") or "Q1 2027").strip()
        owner = str(payload.get("owner") or SPEC["director"]).strip()
        now = _utc_now()
        with self.db._connect() as conn:
            cur = conn.execute(
                "INSERT INTO treasury_ledger (entry_type, category, description, amount_gbp, currency, status, period, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (etype, cat, desc, amt, ccy, status, period, owner, now),
            )
            eid = int(cur.lastrowid)
            row = dict(conn.execute("SELECT * FROM treasury_ledger WHERE id = ?", (eid,)).fetchone())
        self.append_audit_block({
            "actor": owner,
            "role": "CFO",
            "category": "Treasury",
            "action": f"Treasury {etype}: {desc[:48]}",
            "detail": f"Amount GBP {amt:,.2f} ({period}, {status})",
        })
        return row

    def boardroom_pnl_snapshot(self, currency: str = "GBP") -> Dict[str, Any]:
        ccy = (currency or "GBP").strip().upper()
        if ccy not in self.FX_RATES:
            ccy = "GBP"
        rate = self.FX_RATES[ccy]
        sym = self.FX_SYMBOLS[ccy]

        with self.db._connect() as conn:
            entries = [dict(r) for r in conn.execute("SELECT * FROM treasury_ledger ORDER BY id DESC").fetchall()]

        invoices = self.db.list_invoices()
        paid_inv_net = sum(float(i["net_amount"]) for i in invoices if i["status"] == "Paid")
        sent_inv_net = sum(float(i["net_amount"]) for i in invoices if i["status"] == "Sent")
        vat_collected = sum(float(i["vat_amount"]) for i in invoices if i["status"] in ("Paid", "Sent"))

        rev_gbp = sum(float(e["amount_gbp"]) for e in entries if e["entry_type"] == "Revenue") + paid_inv_net
        opex_gbp = abs(sum(float(e["amount_gbp"]) for e in entries if e["entry_type"] in ("OpEx", "R&D CapEx")))
        reserves_gbp = sum(float(e["amount_gbp"]) for e in entries if e["entry_type"] == "Reserve") + paid_inv_net
        grants_w_gbp = sum(float(e["amount_gbp"]) for e in entries if e["entry_type"] == "Grant")
        net_profit_gbp = rev_gbp - opex_gbp
        margin_pct = round((net_profit_gbp / max(1.0, rev_gbp)) * 100.0, 1)
        monthly_burn_gbp = max(1800.0, round(opex_gbp / 12.0, 2))
        runway_months = round((reserves_gbp + sent_inv_net) / monthly_burn_gbp, 1)

        quarters = [
            {"quarter": "Q2 2026", "revenue": round(24500.0 * rate, 2), "profit": round(14200.0 * rate, 2)},
            {"quarter": "Q3 2026", "revenue": round(28900.0 * rate, 2), "profit": round(17400.0 * rate, 2)},
            {"quarter": "Q4 2026", "revenue": round(47097.0 * rate, 2), "profit": round(27697.0 * rate, 2)},
            {"quarter": "Q1 2027", "revenue": round((34800.0 + paid_inv_net * 0.45) * rate, 2), "profit": round((22400.0 + paid_inv_net * 0.30) * rate, 2)},
            {"quarter": "Q2 2027", "revenue": round((62000.0 + grants_w_gbp * 0.25) * rate, 2), "profit": round((41500.0 + grants_w_gbp * 0.15) * rate, 2)},
            {"quarter": "Q3 2027", "revenue": round((98000.0 + grants_w_gbp * 0.35) * rate, 2), "profit": round((68200.0 + grants_w_gbp * 0.22) * rate, 2)},
        ]

        converted_entries = [
            {**e, "display_amount": round(float(e["amount_gbp"]) * rate, 2), "display_currency": ccy, "display_symbol": sym}
            for e in entries
        ]

        return {
            "currency": ccy,
            "symbol": sym,
            "fx_rate_from_gbp": rate,
            "fx_rates": dict(self.FX_RATES),
            "summary": {
                "gross_revenue": round(rev_gbp * rate, 2),
                "operating_expenses": round(opex_gbp * rate, 2),
                "net_operating_profit": round(net_profit_gbp * rate, 2),
                "net_margin_pct": margin_pct,
                "cash_reserves": round(reserves_gbp * rate, 2),
                "accounts_receivable": round(sent_inv_net * rate, 2),
                "vat_reserve": round(vat_collected * rate, 2),
                "weighted_grant_inflow": round(grants_w_gbp * rate, 2),
                "monthly_burn": round(monthly_burn_gbp * rate, 2),
                "runway_months": runway_months,
            },
            "quarterly_pnl": quarters,
            "entries": converted_entries,
        }

    def list_okrs(self) -> Dict[str, Any]:
        with self.db._connect() as conn:
            okrs = [dict(r) for r in conn.execute("SELECT * FROM corporate_okrs ORDER BY id ASC").fetchall()]
        dept_map: Dict[str, List[int]] = {}
        for o in okrs:
            dept_map.setdefault(str(o["department"]), []).append(int(o["progress_pct"]))
        depts = [
            {"department": k, "okr_count": len(v), "avg_progress": round(sum(v) / max(1, len(v)), 1)}
            for k, v in dept_map.items()
        ]
        overall = round(sum(int(o["progress_pct"]) for o in okrs) / max(1, len(okrs)), 1)
        return {"okrs": okrs, "departments": depts, "overall_attainment_pct": overall}

    def create_okr(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        obj = str(payload.get("objective") or "").strip()
        if not obj:
            raise ValueError("Field 'objective' is required")
        kr = str(payload.get("key_result") or "Deliver verified quarterly milestone").strip()
        dept = str(payload.get("department") or "Executive").strip()
        owner = str(payload.get("owner") or SPEC["director"]).strip()
        qtr = str(payload.get("quarter") or "Q2 2027").strip()
        pct = max(0, min(100, int(payload.get("progress_pct") or 20)))
        st = "Achieved" if pct >= 100 else ("On Track" if pct >= 60 else "In Progress")
        now = _utc_now()
        with self.db._connect() as conn:
            cur = conn.execute(
                "INSERT INTO corporate_okrs (objective, key_result, department, owner, quarter, progress_pct, status, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (obj, kr, dept, owner, qtr, pct, st, now),
            )
            oid = int(cur.lastrowid)
            self.db._log(conn, "OKR Created", f"[{dept}] {obj} ({qtr})", owner, now)
            return dict(conn.execute("SELECT * FROM corporate_okrs WHERE id = ?", (oid,)).fetchone())

    def bump_okr(self, okr_id: int, delta: int = 10) -> Dict[str, Any] | None:
        now = _utc_now()
        with self.db._connect() as conn:
            ex = conn.execute("SELECT * FROM corporate_okrs WHERE id = ?", (int(okr_id),)).fetchone()
            if not ex:
                return None
            nxt = min(100, max(0, int(ex["progress_pct"]) + int(delta)))
            st = "Achieved" if nxt >= 100 else ("On Track" if nxt >= 60 else "In Progress")
            conn.execute(
                "UPDATE corporate_okrs SET progress_pct = ?, status = ?, updated_at = ? WHERE id = ?",
                (nxt, st, now, int(okr_id)),
            )
            self.db._log(conn, "OKR Check-In", f"{ex['objective']} -> {nxt}% ({st})", str(ex["owner"]), now)
            return dict(conn.execute("SELECT * FROM corporate_okrs WHERE id = ?", (int(okr_id),)).fetchone())
'''


def render_fortune500_server_routes_get_py() -> str:
    """GET endpoints for Fortune-500 Governance, Treasury P&L, OKRs & Borg Vault."""
    return '''            if path == "/api/governance":
                from database import EnterpriseFortune500Extensions

                f5 = EnterpriseFortune500Extensions(db)
                self._send_json(HTTPStatus.OK, {"ok": True, **f5.governance_snapshot()})
                return
            if path == "/api/governance/verify-chain":
                from database import EnterpriseFortune500Extensions

                f5 = EnterpriseFortune500Extensions(db)
                self._send_json(HTTPStatus.OK, {"ok": True, **f5.verify_audit_chain()})
                return
            if path == "/api/treasury":
                from database import EnterpriseFortune500Extensions

                ccy = (qs.get("currency") or ["GBP"])[0]
                f5 = EnterpriseFortune500Extensions(db)
                self._send_json(HTTPStatus.OK, {"ok": True, **f5.boardroom_pnl_snapshot(ccy)})
                return
            if path == "/api/okrs":
                from database import EnterpriseFortune500Extensions

                f5 = EnterpriseFortune500Extensions(db)
                self._send_json(HTTPStatus.OK, {"ok": True, **f5.list_okrs()})
                return
            if path == "/api/borg-vault":
                refs: list[dict[str, Any]] = []
                # Check Aureon-OS global Borg Market Reference Vault if present, else local market_research.json
                for cand in (
                    APP_ROOT.parent.parent / "borg_market_references.jsonl",
                    APP_ROOT / "borg_references_snapshot.jsonl",
                ):
                    if cand.is_file():
                        for ln in cand.read_text(encoding="utf-8", errors="replace").splitlines():
                            ln = ln.strip()
                            if not ln:
                                continue
                            try:
                                refs.append(json.loads(ln))
                            except Exception:
                                continue
                        break
                if not refs and (APP_ROOT / "market_research.json").is_file():
                    mr = json.loads((APP_ROOT / "market_research.json").read_text(encoding="utf-8"))
                    refs.append({
                        "reference_id": (mr.get("borg_assimilation") or {}).get("reference_id", "local_market_ref"),
                        "domain": mr.get("domain", "saas_app"),
                        "prompt": mr.get("prompt", ""),
                        "scan_mode": mr.get("scan_mode", "baseline"),
                        "competitor_names": [c.get("name") for c in (mr.get("competitors") or [])],
                        "signals": mr.get("aggregate_market_signals") or [],
                        "beat_features": [b.get("feature") for b in (mr.get("beat_the_competition_plan") or [])],
                        "github_oss_repos": mr.get("github_oss_leaders") or [],
                    })
                domains_covered = sorted({str(r.get("domain") or "saas_app") for r in refs})
                self._send_json(HTTPStatus.OK, {
                    "ok": True,
                    "total_references": len(refs),
                    "domains_covered": domains_covered,
                    "references": list(reversed(refs))[:24],
                })
                return
'''


def render_fortune500_server_routes_post_py() -> str:
    """POST endpoints for Governance Audit Seal, Treasury Entries & Quarterly OKRs."""
    return '''                if path == "/api/governance/audit":
                    from database import EnterpriseFortune500Extensions

                    f5 = EnterpriseFortune500Extensions(db)
                    self._send_json(HTTPStatus.CREATED, {"ok": True, "block": f5.append_audit_block(body), "chain_integrity": f5.verify_audit_chain()})
                    return
                if path == "/api/treasury":
                    from database import EnterpriseFortune500Extensions

                    f5 = EnterpriseFortune500Extensions(db)
                    self._send_json(HTTPStatus.CREATED, {"ok": True, "entry": f5.create_treasury_entry(body)})
                    return
                if path == "/api/okrs":
                    from database import EnterpriseFortune500Extensions

                    f5 = EnterpriseFortune500Extensions(db)
                    self._send_json(HTTPStatus.CREATED, {"ok": True, "okr": f5.create_okr(body)})
                    return
'''


def render_fortune500_server_routes_patch_py() -> str:
    """PATCH endpoints for Compliance Controls & OKR Progress Check-Ins."""
    return '''                if path.startswith("/api/governance/controls/"):
                    from database import EnterpriseFortune500Extensions

                    cid = int(path.rsplit("/", 1)[-1])
                    f5 = EnterpriseFortune500Extensions(db)
                    updated = f5.cycle_control(cid)
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {"ok": bool(updated), "control": updated})
                    return
                if path.startswith("/api/okrs/"):
                    from database import EnterpriseFortune500Extensions

                    oid = int(path.rsplit("/", 1)[-1])
                    f5 = EnterpriseFortune500Extensions(db)
                    updated = f5.bump_okr(oid, int(body.get("delta") or 10))
                    self._send_json(HTTPStatus.OK if updated else HTTPStatus.NOT_FOUND, {"ok": bool(updated), "okr": updated})
                    return
'''


def render_fortune500_sidebar_nav_html() -> str:
    """Sidebar buttons for Fortune-500 Corporate Apps 13-16."""
    return '''        <button type="button" class="nav-item" data-view="governance">
          <span class="nav-label">13. Governance &amp; Audit</span><span class="nav-badge" id="nb-gov">SHA</span>
        </button>
        <button type="button" class="nav-item" data-view="treasury">
          <span class="nav-label">14. Boardroom P&amp;L</span><span class="nav-badge" id="nb-treas">FX</span>
        </button>
        <button type="button" class="nav-item" data-view="okrs">
          <span class="nav-label">15. People &amp; OKRs</span><span class="nav-badge" id="nb-okrs">0%</span>
        </button>
        <button type="button" class="nav-item" data-view="walkthrough">
          <span class="nav-label">16. Borg &amp; Setup Guide</span><span class="nav-badge" id="nb-borg">BORG</span>
        </button>'''


def render_fortune500_views_html(spec: Dict[str, Any]) -> str:
    """Views for Fortune-500 Apps 13-16 following Modern Web Guidance (accessible <details> & sticky tables)."""
    trading = spec["trading_name"]
    legal = spec["legal_name"]
    reg = spec["company_number"]
    return f'''
        <!-- VIEW 13: CORPORATE GOVERNANCE, RBAC & TAMPER-EVIDENT SHA-256 AUDIT LEDGER -->
        <section class="app-view" id="view-governance" data-view-panel="governance" hidden>
          <div class="hero-card f500-hero">
            <div>
              <div class="hero-kicker">FORTUNE-500 CORPORATE GOVERNANCE · RBAC &amp; CRYPTOGRAPHIC AUDIT CHAIN</div>
              <h2>{legal} ({reg}) — Governance &amp; Compliance Control Plane</h2>
              <p class="hero-sub">Active Executive Role: <strong id="gov-active-role-label">CEO / Founder</strong> · Tamper-Evident SHA-256 Chained Audit Ledger</p>
            </div>
            <div class="hero-actions">
              <button type="button" class="btn secondary small" id="btn-verify-chain">Verify SHA-256 Chain</button>
              <button type="button" class="btn primary small" data-open-dialog="audit-block-dialog">+ Seal Board Event</button>
            </div>
          </div>
          <div id="chain-status-banner" class="chain-banner">Verifying cryptographic audit chain...</div>
          <div class="split-grid">
            <div class="panel">
              <div class="panel-head"><div><h2>Compliance Frameworks (ISO-27001 · UK GDPR · NI696693 · NSI Act)</h2><span class="hint">Click status to cycle &amp; cryptographically log</span></div></div>
              <div tabindex="0" role="region" aria-label="Compliance Controls Matrix" class="table-wrapper">
                <table>
                  <thead><tr><th>Code</th><th>Control</th><th>Framework</th><th>Score</th><th>Status</th><th>Action</th></tr></thead>
                  <tbody id="gov-controls-tbody"></tbody>
                </table>
              </div>
            </div>
            <div class="panel">
              <div class="panel-head"><div><h2>Executive RBAC Permission Matrix</h2><span class="hint">Switch role live to inspect clearance</span></div></div>
              <div id="gov-roles-grid" class="rbac-grid"></div>
            </div>
          </div>
          <div class="panel">
            <div class="panel-head"><div><h2>Immutable SHA-256 Hash-Chained Audit Ledger</h2><span class="hint">Every block hashes prev_hash + actor + role + action + timestamp</span></div></div>
            <div tabindex="0" role="region" aria-label="SHA-256 Hash-Chained Audit Ledger" class="table-wrapper">
              <table>
                <thead><tr><th>Block</th><th>Role</th><th>Actor</th><th>Category</th><th>Action</th><th>Detail</th><th>SHA-256 Hash</th></tr></thead>
                <tbody id="gov-audit-tbody"></tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- VIEW 14: BOARDROOM FINANCE, P&L STATEMENT & MULTI-CURRENCY TREASURY -->
        <section class="app-view" id="view-treasury" data-view-panel="treasury" hidden>
          <div class="panel">
            <div class="panel-head">
              <div>
                <h2>Boardroom P&amp;L, Cash-Flow &amp; Multi-Currency Treasury</h2>
                <span class="hint">Auto-reconciled from UK VAT Invoices, R&amp;D Grants &amp; Corporate Ledger · Live FX Conversion</span>
              </div>
              <div class="f500-btn-row">
                <div class="theme-group" role="group" aria-label="Treasury display currency">
                  <button type="button" class="btn secondary small active-fx" data-fx-ccy="GBP">GBP £</button>
                  <button type="button" class="btn secondary small" data-fx-ccy="EUR">EUR €</button>
                  <button type="button" class="btn secondary small" data-fx-ccy="USD">USD $</button>
                </div>
                <button type="button" class="btn secondary small" id="btn-print-boardroom">Print Boardroom Pack</button>
                <button type="button" class="btn primary small" data-open-dialog="treasury-dialog">+ Record Entry</button>
              </div>
            </div>
            <div id="treasury-kpi-grid" class="kpi-grid"></div>
            <div class="panel-subchart">
              <h3>6-Quarter Boardroom Revenue vs. Net Operating Profit</h3>
              <div id="chart-treasury-pnl" class="chart-host"></div>
            </div>
            <div tabindex="0" role="region" aria-label="Corporate Treasury Ledger" class="table-wrapper">
              <table>
                <thead><tr><th>Type</th><th>Period</th><th>Category</th><th>Description</th><th>Amount</th><th>Status</th><th>Owner</th></tr></thead>
                <tbody id="treasury-tbody"></tbody>
              </table>
            </div>
          </div>
        </section>

        <!-- VIEW 15: PEOPLE OPS, CORPORATE OKRs & DEPARTMENTAL PERFORMANCE -->
        <section class="app-view" id="view-okrs" data-view-panel="okrs" hidden>
          <div class="panel">
            <div class="panel-head">
              <div>
                <h2>People Operations, Quarterly OKRs &amp; Departmental Performance</h2>
                <span class="hint">Aligned across Executive, Aureon Evidence OS, SRC Engineering, R&amp;D &amp; Governance</span>
              </div>
              <button type="button" class="btn primary small" data-open-dialog="okr-dialog">+ New Quarterly OKR</button>
            </div>
            <div id="okr-dept-grid" class="kpi-grid"></div>
            <div id="okr-cards-grid" class="okr-grid"></div>
          </div>
        </section>

        <!-- VIEW 16: BORG COLLECTIVE REFERENCE VAULT & COMPLETE HUMAN SETUP WALKTHROUGH -->
        <section class="app-view" id="view-walkthrough" data-view-panel="walkthrough" hidden>
          <div class="hero-card f500-hero">
            <div>
              <div class="hero-kicker">AUREON-OS SOVEREIGN STUDIO · ZERO-CODING HUMAN GUIDE + BORG VAULT</div>
              <h2>How Any Human Builds a Fortune-500 Corporate OS with Aureon-OS</h2>
              <p class="hero-sub">Complete step-by-step setup, plain-English Guided Interview, Live Competitor Scan, Borg Assimilation &amp; Local Compiler Verification for {trading}</p>
            </div>
            <div class="hero-actions">
              <button type="button" class="btn secondary small" id="btn-toggle-walkthrough" aria-expanded="false">Expand all steps</button>
            </div>
          </div>

          <section class="panel walkthrough-accordion" id="walkthrough-accordion" aria-labelledby="wt-steps-heading">
            <h2 id="wt-steps-heading">Complete 6-Step Human Setup &amp; Build Walkthrough</h2>
            <details open>
              <summary>Step 1 — Install &amp; Launch Aureon-OS Locally (Zero Cloud Keys Required)</summary>
              <div class="wt-body">
                <p>Clone Aureon-OS and open the 32K Sovereign Studio terminal in PowerShell or any shell:</p>
                <pre class="schematic-pre">git clone https://github.com/RA-CONSULTING/Aureon-OS.git
cd Aureon-OS
.\\aureon.cmd</pre>
                <p>Aureon-OS boots locally on your own GPU (NVIDIA RTX / CPU fallback) with 118+ governed tools, 28 local compilers, and zero external cloud LLM fees.</p>
              </div>
            </details>
            <details>
              <summary>Step 2 — Ask in Plain English (No Coding Jargon Required)</summary>
              <div class="wt-body">
                <p>Type a simple sentence into the Aureon CLI (or run <code>/design</code>):</p>
                <pre class="schematic-pre">build me a fortune 500 corporate business system and full CRM SaaS for my company</pre>
                <p>Aureon's <strong>Guided Build Interviewer</strong> automatically starts a friendly Q&amp;A, asking for your company name, trading name, registration number, currency, and the business workflows you care about — or you can attach a JSON/Drive company profile file.</p>
              </div>
            </details>
            <details>
              <summary>Step 3 — Live Competitor Website Scan &amp; Borg Collective Assimilation</summary>
              <div class="wt-body">
                <p>Before writing a single line of code, Aureon-OS runs its <strong>7-Domain Market &amp; Competitor Scanner</strong> live against real market leaders (Salesforce, HubSpot, Pipedrive, Attio, Zoho, Xero, Linear, Notion + GitHub OSS leaders) AND feeds every insight into the <strong>Borg Collective Reference Vault</strong> (folded into 5-bit Ogham32 + 36-channel OCDM ChirpBus + 64-bit Gödel-Prime Mycelia) so future builds get smarter automatically.</p>
              </div>
            </details>
            <details>
              <summary>Step 4 — Review Your 7-Layer Master Schematic &amp; Say "Build It"</summary>
              <div class="wt-body">
                <p>Aureon presents your complete 7-Layer architecture blueprint plus the live Beat-the-Competition plan. You can tweak anything in plain English (for example: <em>"Add SHA-256 board governance, multi-currency P&amp;L, and OKRs"</em>). When ready, simply reply:</p>
                <pre class="schematic-pre">build it</pre>
              </div>
            </details>
            <details>
              <summary>Step 5 — Parallel Swarm Build, Native Binary Compilation &amp; 24/24 Back-Tests</summary>
              <div class="wt-body">
                <p>Aureon's parallel Swarm Builder Drones synthesize all 16 integrated applications, compile real native <strong>Rust, C++, Go &amp; TypeScript</strong> modules using your machine's local compilers, enforce Stage-0 AST security (zero <code>eval</code>/<code>exec</code>), and execute a <strong>24-point Live HTTP + SQLite Server-Restart Persistence Back-Test</strong> automatically.</p>
              </div>
            </details>
            <details>
              <summary>Step 6 — Launch &amp; Operate All 16 Fortune-500 Corporate Apps Live</summary>
              <div class="wt-body">
                <p>Launch your sovereign corporate platform anytime with one command (or reply <code>open it in a new window</code>):</p>
                <pre class="schematic-pre">python state/apps/&lt;your_workspace_slug&gt;/launch_app.py</pre>
                <p>Press <strong>Ctrl+K</strong> anywhere to jump across all 16 apps, drag deals across Kanban stages, print branded UK VAT invoices, verify the SHA-256 audit chain, switch GBP/EUR/USD in Boardroom P&amp;L, and export full JSON/CSV disaster backups.</p>
              </div>
            </details>
          </section>

          <div class="panel">
            <div class="panel-head">
              <div>
                <h2>Live Borg Collective Reference Vault (Multi-Domain Competitive Memory)</h2>
                <span class="hint" id="borg-vault-meta">Loading assimilated Borg market references...</span>
              </div>
              <button type="button" class="btn secondary small" id="btn-refresh-borg">Refresh Borg Vault</button>
            </div>
            <div id="borg-vault-grid" class="beat-grid"></div>
          </div>
        </section>'''


def render_fortune500_dialogs_html(spec: Dict[str, Any]) -> str:
    """Native <dialog closedby="any"> modals for Fortune-500 Apps 13-15."""
    director = spec["director"]
    return f'''
  <dialog id="audit-block-dialog" closedby="any" aria-labelledby="audit-block-title">
    <h2 id="audit-block-title" class="dialog-title">Seal Immutable SHA-256 Governance / Board Event</h2>
    <form id="audit-block-form" class="modal-form">
      <label>Action / Resolution Title <input name="action" required autofocus placeholder="e.g. Approved Q2 Sovereign AI Hardware CapEx"></label>
      <label>Category <select name="category"><option>Board Resolution</option><option>IP Governance</option><option>Regulatory Compliance</option><option>Financial Sign-Off</option><option>Security Audit</option></select></label>
      <label>Executive Role <select name="role" id="audit-role-select"><option>CEO</option><option>CFO</option><option>CTO</option><option>LEGAL</option><option>SALES</option></select></label>
      <label>Actor <input name="actor" value="{director}"></label>
      <label>Verification Detail <input name="detail" required placeholder="e.g. Unanimous director approval recorded with SHA-256 hash link"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Seal into Hash Chain</button>
      </div>
    </form>
  </dialog>

  <dialog id="treasury-dialog" closedby="any" aria-labelledby="treasury-dialog-title">
    <h2 id="treasury-dialog-title" class="dialog-title">Record Corporate Treasury / P&amp;L Entry</h2>
    <form id="treasury-form" class="modal-form">
      <label>Entry Type <select name="entry_type"><option>Revenue</option><option>Grant</option><option>Reserve</option><option>OpEx</option><option>R&amp;D CapEx</option></select></label>
      <label>Category <input name="category" required placeholder="e.g. Enterprise Licensing / Cloud Avoidance"></label>
      <label>Description <input name="description" required autofocus placeholder="e.g. Q2 Annual Evidence OS Platform Subscription"></label>
      <label>Amount (GBP £ base) <input name="amount_gbp" type="number" step="50" value="25000" required></label>
      <label>Period <input name="period" value="Q2 2027"></label>
      <label>Status <select name="status"><option>Booked</option><option>Cleared</option><option>Forecast</option><option>Weighted</option></select></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Record Entry</button>
      </div>
    </form>
  </dialog>

  <dialog id="okr-dialog" closedby="any" aria-labelledby="okr-dialog-title">
    <h2 id="okr-dialog-title" class="dialog-title">Add Quarterly Corporate OKR</h2>
    <form id="okr-form" class="modal-form">
      <label>Objective <input name="objective" required autofocus placeholder="e.g. Expand Fortune-500 Enterprise Deployments"></label>
      <label>Measurable Key Result <input name="key_result" required placeholder="e.g. Onboard 10 sovereign local corporate deployments with 0 security findings"></label>
      <label>Department <select name="department"><option>Aureon Evidence OS</option><option>SRC Engineering</option><option>Aureon-OS &amp; R&amp;D</option><option>Grants &amp; Funding</option><option>Governance &amp; Legal</option></select></label>
      <label>Owner <input name="owner" value="{director}"></label>
      <label>Quarter <input name="quarter" value="Q2 2027"></label>
      <label>Initial Progress (%) <input name="progress_pct" type="number" min="0" max="100" value="25"></label>
      <div class="dialog-actions">
        <button type="button" class="btn secondary" data-close-dialog>Cancel</button>
        <button type="submit" class="btn primary">Create OKR</button>
      </div>
    </form>
  </dialog>'''


def render_fortune500_css_addons() -> str:
    """CSS for Fortune-500 Governance, Multi-Currency Treasury, OKRs & Modern Web Guidance <details> accordions."""
    return '''
/* ── FORTUNE-500 CORPORATE OS EXTENSIONS (APPS 13-16) ───────────────────── */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 0.75rem;
  margin-bottom: 1rem;
}
.kpi-grid .kpi-value {
  font-size: 1.38rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  display: block;
  margin: 0.2rem 0;
}
.role-switcher-wrap {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 0.25rem 0.55rem;
  font-size: 0.78rem;
  color: var(--muted);
}
.role-switcher-wrap select {
  background: transparent;
  color: var(--text);
  border: none;
  font-weight: 700;
  font-size: 0.8rem;
  cursor: pointer;
}
.f500-hero { border-left: 4px solid var(--purple); }
.f500-btn-row { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }
.chain-banner {
  padding: 0.7rem 1rem;
  border-radius: 10px;
  font-family: Consolas, monospace;
  font-size: 0.82rem;
  font-weight: 700;
  background: rgba(16, 185, 129, 0.14);
  border: 1px solid rgba(16, 185, 129, 0.4);
  color: var(--success);
  margin-bottom: 1rem;
}
.chain-banner.warn {
  background: rgba(244, 63, 94, 0.14);
  border-color: rgba(244, 63, 94, 0.45);
  color: var(--danger);
}
.rbac-grid { display: grid; gap: 0.65rem; }
.rbac-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.75rem 0.9rem;
  cursor: pointer;
  transition: border-color 0.15s ease;
}
.rbac-card.active-role { border-color: var(--primary); box-shadow: 0 0 0 1px var(--primary); }
.rbac-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.25rem; }
.rbac-modules { font-size: 0.8rem; color: var(--muted); }
.active-fx { border-color: var(--primary) !important; color: var(--primary) !important; font-weight: 700; }
.panel-subchart { margin: 1rem 0 1.2rem; }
.panel-subchart h3 { margin: 0 0 0.5rem; font-size: 0.95rem; color: var(--muted); }
.okr-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 0.9rem; margin-top: 1rem; }
.okr-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 0.95rem 1.05rem;
  display: grid;
  gap: 0.45rem;
}
.okr-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.5rem; }
.okr-bar-track {
  height: 10px;
  border-radius: 999px;
  background: var(--border);
  overflow: hidden;
}
.okr-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--primary), var(--success));
  transition: width 0.25s ease;
}
.okr-foot { display: flex; justify-content: space-between; align-items: center; font-size: 0.8rem; color: var(--muted); }

/* Modern Web Guidance accessible native <details> accordion */
.walkthrough-accordion details {
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface-2);
  margin-bottom: 0.6rem;
  overflow: hidden;
}
.walkthrough-accordion summary {
  list-style: none;
  display: flex;
  align-items: center;
  gap: 0.6ch;
  padding: 0.8rem 1rem;
  font-weight: 700;
  cursor: pointer;
}
.walkthrough-accordion summary::-webkit-details-marker { display: none; }
.walkthrough-accordion summary::before {
  content: "▸";
  display: inline-block;
  color: var(--primary);
  transform: rotate(0deg);
}
.walkthrough-accordion details[open] > summary::before { transform: rotate(90deg); }
.walkthrough-accordion details::details-content {
  interpolate-size: allow-keywords;
  overflow: clip;
  contain: layout;
}
.walkthrough-accordion details:not([open])::details-content { block-size: 0; }
@media (prefers-reduced-motion: no-preference) {
  .walkthrough-accordion summary::before { transition: transform 0.2s ease; }
  .walkthrough-accordion details::details-content {
    transition: block-size 0.25s ease, content-visibility 0.25s ease allow-discrete;
  }
}
.wt-body { padding: 0 1rem 0.95rem 1.85rem; color: var(--text); font-size: 0.9rem; }
.wt-body p { margin: 0.35rem 0 0.6rem; color: var(--muted); }
'''


def render_fortune500_js_addons() -> str:
    """Client-side JS controllers for Fortune-500 Apps 13-16 + Executive Role Switcher + 16-App Ctrl+K."""
    return r'''
// ═══════════════════════════════════════════════════════════════════════════
// FORTUNE-500 CORPORATE OS EXTENSIONS (APPS 13-16 + EXECUTIVE RBAC SWITCHER)
// ═══════════════════════════════════════════════════════════════════════════
let _activeExecRole = "CEO";
let _activeTreasuryCcy = "GBP";

// Inject Executive Role Switcher right inside Topbar actions
(function injectExecutiveRoleSwitcher() {
  const actBar = $(".topbar-actions");
  if (!actBar || $("#exec-role-select")) return;
  const wrap = el("label", "role-switcher-wrap");
  wrap.append(document.createTextNode("Role:"));
  const sel = document.createElement("select");
  sel.id = "exec-role-select";
  sel.setAttribute("aria-label", "Active Executive Role");
  for (const [val, lbl] of [
    ["CEO", "CEO / Founder"],
    ["CFO", "CFO / Finance"],
    ["CTO", "CTO / Architect"],
    ["LEGAL", "General Counsel"],
    ["SALES", "VP Sales"],
  ]) {
    const opt = document.createElement("option");
    opt.value = val;
    opt.textContent = lbl;
    sel.append(opt);
  }
  sel.addEventListener("change", () => {
    _activeExecRole = sel.value;
    const lblEl = $("#gov-active-role-label");
    if (lblEl) lblEl.textContent = sel.options[sel.selectedIndex].textContent;
    const modSel = $("#audit-role-select");
    if (modSel) modSel.value = _activeExecRole;
    showToast(`Switched executive perspective -> ${sel.options[sel.selectedIndex].textContent}`);
    loadGovernance();
  });
  wrap.append(sel);
  actBar.prepend(wrap);
})();

// Extend Ctrl+K Global Command Palette to jump directly to Apps 13-16 & Fortune-500 Actions!
if (typeof buildCommandCatalog === "function") {
  const _origBuildCmds = buildCommandCatalog;
  buildCommandCatalog = function patchedFortune500Commands() {
    const base = _origBuildCmds();
    base.splice(
      12,
      0,
      { label: "Go to 13. Corporate Governance, RBAC & SHA-256 Audit Ledger", tag: "F500", run: () => { switchView("governance"); loadGovernance(); } },
      { label: "Go to 14. Boardroom P&L, Cash-Flow & Multi-Currency Treasury", tag: "FX", run: () => { switchView("treasury"); loadTreasury(); } },
      { label: "Go to 15. People Operations, Quarterly OKRs & Org Performance", tag: "OKR", run: () => { switchView("okrs"); loadOkrs(); } },
      { label: "Go to 16. Borg Reference Vault & Human Setup Walkthrough Guide", tag: "BORG", run: () => { switchView("walkthrough"); loadBorgVault(); } },
      { label: "Action: + Seal Immutable SHA-256 Board Event", tag: "Audit", run: () => $("#audit-block-dialog").showModal() },
      { label: "Action: + Record Multi-Currency Treasury Entry", tag: "Finance", run: () => $("#treasury-dialog").showModal() },
      { label: "Action: + Create Quarterly Corporate OKR", tag: "OKR", run: () => $("#okr-dialog").showModal() },
    );
    return base;
  };
}

// App 13: Corporate Governance, RBAC & SHA-256 Hash-Chained Audit Ledger
async function loadGovernance() {
  const ctBody = $("#gov-controls-tbody");
  const auBody = $("#gov-audit-tbody");
  if (!ctBody || !auBody) return;
  const res = await fetchJson("/api/governance");
  const ci = res.chain_integrity || {};
  const banner = $("#chain-status-banner");
  if (banner) {
    banner.className = ci.ok ? "chain-banner" : "chain-banner warn";
    banner.textContent = ci.ok
      ? `SHA-256 HASH CHAIN VERIFIED · ${ci.verified_blocks}/${ci.total_blocks} blocks cryptographically intact · Tampered: 0 · Head: ${String(ci.head_hash || "").slice(0, 20)}...`
      : `ALERT: Hash chain integrity check detected ${ci.tampered_blocks || 1} mismatch(es)`;
  }
  const nb = $("#nb-gov");
  if (nb) nb.textContent = `${ci.total_blocks || 0}`;

  const rGrid = $("#gov-roles-grid");
  if (rGrid) {
    rGrid.replaceChildren();
    for (const r of (res.roles || [])) {
      const card = el("div", `rbac-card${r.id === _activeExecRole ? " active-role" : ""}`);
      const top = el("div", "rbac-top");
      top.append(el("strong", "", `${r.title}`), el("span", "pill info", r.clearance));
      card.append(top, el("div", "rbac-modules", r.modules));
      card.addEventListener("click", () => {
        _activeExecRole = r.id;
        const s = $("#exec-role-select");
        if (s) s.value = r.id;
        const lbl = $("#gov-active-role-label");
        if (lbl) lbl.textContent = r.title;
        loadGovernance();
      });
      rGrid.append(card);
    }
  }

  ctBody.replaceChildren();
  for (const c of (res.controls || [])) {
    const tr = document.createElement("tr");
    const tdSt = document.createElement("td");
    tdSt.append(el("span", c.status === "Verified" ? "pill" : "pill warn", c.status));
    const tdAct = document.createElement("td");
    const btn = el("button", "btn secondary small", "Cycle Status");
    btn.type = "button";
    btn.addEventListener("click", async () => {
      await fetchJson(`/api/governance/controls/${c.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: "{}" });
      showToast(`Updated compliance control ${c.control_code} & sealed to SHA-256 chain`);
      loadGovernance();
    });
    tdAct.append(btn);
    tr.append(
      el("td", "mono", c.control_code),
      el("td", "", c.title),
      el("td", "", c.framework),
      el("td", "mono", `${c.score_pct}%`),
      tdSt,
      tdAct,
    );
    ctBody.append(tr);
  }

  auBody.replaceChildren();
  for (const b of (res.audit_chain || [])) {
    const tr = document.createElement("tr");
    const tdRole = document.createElement("td");
    tdRole.append(el("span", "pill info", b.role));
    tr.append(
      el("td", "mono", `#${b.id}`),
      tdRole,
      el("td", "", b.actor),
      el("td", "", b.category),
      el("td", "", b.action),
      el("td", "", b.detail),
      el("td", "mono", `${String(b.entry_hash || "").slice(0, 16)}...`),
    );
    auBody.append(tr);
  }
}

const btnVerifyChain = $("#btn-verify-chain");
if (btnVerifyChain) {
  btnVerifyChain.addEventListener("click", async () => {
    const v = await fetchJson("/api/governance/verify-chain");
    showToast(v.ok ? `Chain Verified: ${v.verified_blocks}/${v.total_blocks} SHA-256 blocks intact` : "Hash mismatch detected!");
    loadGovernance();
  });
}

wireForm("audit-block-form", "audit-block-dialog", "/api/governance/audit");
const abForm = $("#audit-block-form");
if (abForm) {
  abForm.addEventListener("submit", () => {
    setTimeout(() => { loadGovernance(); showToast("Board governance block sealed with SHA-256"); }, 250);
  });
}

// App 14: Boardroom Finance, P&L & Multi-Currency Treasury
function renderTreasuryPnlSvg(hostId, series, sym) {
  const host = document.getElementById(hostId);
  if (!host) return;
  host.replaceChildren();
  const rows = series || [];
  if (!rows.length) return;
  const NS = "http://www.w3.org/2000/svg";
  const W = 680, H = 195, padL = 56, padR = 20, padT = 18, padB = 34;
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "6-Quarter Boardroom Revenue vs Net Profit");
  svg.style.width = "100%";
  svg.style.maxHeight = "205px";
  const maxVal = Math.max(1, ...rows.map((r) => Number(r.revenue || 0)));
  const groupW = (W - padL - padR) / rows.length;
  rows.forEach((r, idx) => {
    const x0 = padL + idx * groupW + 10;
    const bw = Math.max(16, (groupW - 28) / 2);
    const revH = Math.max(6, ((Number(r.revenue || 0) / maxVal) * (H - padT - padB)));
    const profH = Math.max(4, ((Number(r.profit || 0) / maxVal) * (H - padT - padB)));
    const rRect = document.createElementNS(NS, "rect");
    rRect.setAttribute("x", x0.toFixed(1));
    rRect.setAttribute("y", (H - padB - revH).toFixed(1));
    rRect.setAttribute("width", bw.toFixed(1));
    rRect.setAttribute("height", revH.toFixed(1));
    rRect.setAttribute("rx", "4");
    rRect.setAttribute("fill", "#38bdf8");
    const pRect = document.createElementNS(NS, "rect");
    pRect.setAttribute("x", (x0 + bw + 4).toFixed(1));
    pRect.setAttribute("y", (H - padB - profH).toFixed(1));
    pRect.setAttribute("width", bw.toFixed(1));
    pRect.setAttribute("height", profH.toFixed(1));
    pRect.setAttribute("rx", "4");
    pRect.setAttribute("fill", "#34d399");
    const lbl = document.createElementNS(NS, "text");
    lbl.setAttribute("x", (x0 + bw).toFixed(1));
    lbl.setAttribute("y", String(H - 12));
    lbl.setAttribute("text-anchor", "middle");
    lbl.setAttribute("fill", "currentColor");
    lbl.setAttribute("font-size", "11");
    lbl.textContent = r.quarter;
    const valLbl = document.createElementNS(NS, "text");
    valLbl.setAttribute("x", (x0 + bw).toFixed(1));
    valLbl.setAttribute("y", Math.max(12, H - padB - revH - 4).toFixed(1));
    valLbl.setAttribute("text-anchor", "middle");
    valLbl.setAttribute("fill", "#94a3b8");
    valLbl.setAttribute("font-size", "10");
    valLbl.textContent = `${sym}${Math.round(Number(r.revenue || 0) / 1000)}k`;
    svg.append(rRect, pRect, lbl, valLbl);
  });
  host.append(svg);
}

async function loadTreasury(ccy) {
  if (ccy) _activeTreasuryCcy = ccy;
  const tbody = $("#treasury-tbody");
  if (!tbody) return;
  const res = await fetchJson(`/api/treasury?currency=${encodeURIComponent(_activeTreasuryCcy)}`);
  const s = res.summary || {};
  const sym = res.symbol || "£";
  const fmtC = (v) => `${v < 0 ? "-" : ""}${sym}${Math.abs(Number(v || 0)).toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
  const nb = $("#nb-treas");
  if (nb) nb.textContent = res.currency || "GBP";

  for (const b of $$("[data-fx-ccy]")) {
    b.classList.toggle("active-fx", b.dataset.fxCcy === _activeTreasuryCcy);
  }

  const kGrid = $("#treasury-kpi-grid");
  if (kGrid) {
    kGrid.replaceChildren();
    const cards = [
      ["Gross Revenue", fmtC(s.gross_revenue), `${res.currency} · FX ${res.fx_rate_from_gbp}x`],
      ["Net Operating Profit", fmtC(s.net_operating_profit), `${s.net_margin_pct || 0}% Operating Margin`],
      ["Cash Reserves", fmtC(s.cash_reserves), `A/R: ${fmtC(s.accounts_receivable)}`],
      ["Weighted Grant Inflow", fmtC(s.weighted_grant_inflow), `VAT Reserve: ${fmtC(s.vat_reserve)}`],
      ["Corporate Runway", `${s.runway_months || 0} mos`, `Burn: ${fmtC(s.monthly_burn)}/mo`],
    ];
    for (const [k, v, sub] of cards) {
      const c = el("div", "kpi-card");
      c.append(el("span", "kpi-label", k), el("span", "kpi-value", v), el("span", "kpi-sub", sub));
      kGrid.append(c);
    }
  }
  renderTreasuryPnlSvg("chart-treasury-pnl", res.quarterly_pnl || [], sym);

  tbody.replaceChildren();
  for (const e of (res.entries || [])) {
    const tr = document.createElement("tr");
    const tdType = document.createElement("td");
    tdType.append(el("span", e.amount_gbp >= 0 ? "pill" : "pill warn", e.entry_type));
    tr.append(
      tdType,
      el("td", "mono", e.period),
      el("td", "", e.category),
      el("td", "", e.description),
      el("td", "mono", fmtC(e.display_amount)),
      el("td", "", e.status),
      el("td", "", e.owner),
    );
    tbody.append(tr);
  }
}

for (const b of $$("[data-fx-ccy]")) {
  b.addEventListener("click", () => loadTreasury(b.dataset.fxCcy));
}
const btnPrintBoard = $("#btn-print-boardroom");
if (btnPrintBoard) btnPrintBoard.addEventListener("click", () => window.print());

wireForm("treasury-form", "treasury-dialog", "/api/treasury");
const trForm = $("#treasury-form");
if (trForm) {
  trForm.addEventListener("submit", () => {
    setTimeout(() => { loadTreasury(); loadGovernance(); showToast("Treasury ledger entry recorded & sealed"); }, 250);
  });
}

// App 15: People Ops, Quarterly Corporate OKRs & Departmental Hub
async function loadOkrs() {
  const grid = $("#okr-cards-grid");
  if (!grid) return;
  const res = await fetchJson("/api/okrs");
  const nb = $("#nb-okrs");
  if (nb) nb.textContent = `${Math.round(res.overall_attainment_pct || 0)}%`;

  const dGrid = $("#okr-dept-grid");
  if (dGrid) {
    dGrid.replaceChildren();
    for (const d of (res.departments || [])) {
      const c = el("div", "kpi-card");
      c.append(el("span", "kpi-label", d.department), el("span", "kpi-value", `${d.avg_progress}%`), el("span", "kpi-sub", `${d.okr_count} active OKR(s)`));
      dGrid.append(c);
    }
  }

  grid.replaceChildren();
  for (const o of (res.okrs || [])) {
    const card = el("article", "okr-card");
    const head = el("div", "okr-head");
    head.append(el("strong", "", o.objective), el("span", o.status === "Achieved" ? "pill" : "pill info", `${o.progress_pct}% · ${o.status}`));
    const kr = el("div", "rbac-modules", `KR: ${o.key_result}`);
    const track = el("div", "okr-bar-track");
    const fill = el("div", "okr-bar-fill");
    fill.style.width = `${Math.min(100, Math.max(0, Number(o.progress_pct || 0)))}%`;
    track.append(fill);
    const foot = el("div", "okr-foot");
    const info = el("span", "", `${o.department} · ${o.owner} · ${o.quarter}`);
    const btn = el("button", "btn primary small", "+10% Check-In");
    btn.type = "button";
    btn.addEventListener("click", async () => {
      await fetchJson(`/api/okrs/${o.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ delta: 10 }) });
      showToast(`Checked in OKR: ${o.objective.slice(0, 36)}`);
      loadOkrs();
    });
    foot.append(info, btn);
    card.append(head, kr, track, foot);
    grid.append(card);
  }
}

wireForm("okr-form", "okr-dialog", "/api/okrs");
const okrForm = $("#okr-form");
if (okrForm) {
  okrForm.addEventListener("submit", () => {
    setTimeout(() => { loadOkrs(); showToast("Quarterly OKR added"); }, 250);
  });
}

// App 16: Borg Collective Reference Vault & Human Walkthrough Accordion Controls
async function loadBorgVault() {
  const grid = $("#borg-vault-grid");
  if (!grid) return;
  const res = await fetchJson("/api/borg-vault");
  const meta = $("#borg-vault-meta");
  if (meta) {
    meta.textContent = `${res.total_references || 0} permanent reference(s) assimilated across ${(res.domains_covered || []).length} domain(s): ${(res.domains_covered || []).join(", ") || "saas_app"}`;
  }
  const nb = $("#nb-borg");
  if (nb) nb.textContent = `${res.total_references || 0}`;
  grid.replaceChildren();
  for (const r of (res.references || []).slice(0, 9)) {
    const card = el("article", "beat-card");
    const comps = (r.competitor_names || []).slice(0, 4).join(", ") || "Market Leaders";
    const sigs = (r.signals || []).slice(0, 6).join(", ") || "Architecture Signals";
    card.append(
      el("strong", "", `[${r.domain || "saas_app"}] ${r.reference_id || "borg_ref"}`),
      el("span", "beats-tag", `Competitors: ${comps}`),
      el("p", "", `Signals: ${sigs}`),
    );
    grid.append(card);
  }
}

const btnRefreshBorg = $("#btn-refresh-borg");
if (btnRefreshBorg) btnRefreshBorg.addEventListener("click", () => { loadBorgVault(); showToast("Refreshed Borg Collective Vault"); });

const btnToggleWt = $("#btn-toggle-walkthrough");
if (btnToggleWt) {
  btnToggleWt.addEventListener("click", () => {
    const items = Array.from(document.querySelectorAll("#walkthrough-accordion > details"));
    const expand = btnToggleWt.getAttribute("aria-expanded") !== "true";
    for (const d of items) d.open = expand;
    btnToggleWt.setAttribute("aria-expanded", String(expand));
    btnToggleWt.textContent = expand ? "Collapse all steps" : "Expand all steps";
  });
}

// Wire sidebar clicks for Apps 13-16 & hydrate on startup
for (const nav of $$(".nav-item")) {
  if (nav.dataset.view === "governance") nav.addEventListener("click", () => loadGovernance());
  if (nav.dataset.view === "treasury") nav.addEventListener("click", () => loadTreasury());
  if (nav.dataset.view === "okrs") nav.addEventListener("click", () => loadOkrs());
  if (nav.dataset.view === "walkthrough") nav.addEventListener("click", () => loadBorgVault());
}

loadGovernance();
loadTreasury();
loadOkrs();
loadBorgVault();
'''


def render_fortune500_walkthrough_markdown(spec: Dict[str, Any]) -> str:
    """Generate a complete standalone Human Setup & Build Walkthrough manual inside every Corporate OS workspace."""
    legal = spec["legal_name"]
    trading = spec["trading_name"]
    reg = spec["company_number"]
    loc = spec["location"]
    director = spec["director"]
    return f"""# {trading} — Fortune-500 Corporate Business OS Setup & Walkthrough Guide

**Company:** {legal} (`{reg}`) · Trading as **{trading}** · {loc}
**Director / Architect:** {director}
**Engine:** Built 100% locally by **Aureon-OS** (Zero Cloud LLM Rent · 16 Integrated Corporate Applications · Compiled Native Rust/C++/Go/TS Modules · SQLite WAL Persistence · SHA-256 Governance Chain)

---

## How Any Human Can Build This Entire Fortune-500 System Themselves via Aureon-OS

You do **not** need to be a software engineer. Aureon-OS guides you conversationally in plain English from start to finish:

### Step 1 — Install & Start Aureon-OS Locally
```powershell
git clone https://github.com/RA-CONSULTING/Aureon-OS.git
cd Aureon-OS
.\\aureon.cmd
```
- Aureon-OS boots locally with its 7-layer `UnifiedToolbox`, 28 local compilers (`rustc`, `cargo`, `g++`, `clang`, `go`, `zig`, `tsc`, `node`, `python`), 64-bit Gödel-Prime Mycelia, and Borg Collective Reference Vault.
- Optional visual browser cockpit: run `.\\aureon.cmd studio`.

### Step 2 — Tell Aureon What You Want in Plain English
Type directly at the `aureon ❯` prompt (or start explicitly with `/design`):
```text
build me a fortune 500 corporate business system and full CRM SaaS for my company
```
Aureon's **Guided Build Interviewer** asks 3 plain-English questions:
1. Your company name, registration number, location, currency, and core workflows (or attach your JSON company metadata file).
2. Must-have capabilities (`2D` = all of the above: CRM, Kanban, Grants, VAT Invoicing, Governance, Treasury, OKRs, Workflows, API Console).
3. Power level (`3C` = Enterprise Multi-Language Platform with native compiled binaries).

### Step 3 — Live Market & Competitor Website Scan + Borg Collective Assimilation
Before generating code, Aureon-OS automatically:
1. Scans live competitor websites (Salesforce, HubSpot, Pipedrive, Attio, Zoho CRM, Xero UK, Linear, Notion) and top GitHub OSS benchmarks.
2. Assimilates every feature signal, pricing gap, and Beat-the-Competition architecture into the **Borg Collective Reference Vault** (`state/borg_market_references.jsonl`) and folds it into **5-bit Ogham32 + 36-channel OCDM ChirpBus + 64-bit Gödel-Prime Mycelia** so every future build benefits permanently.
3. Presents your complete **7-Layer Master Build Schematic** alongside the live Market Dossier so you can tweak anything before compiling.

### Step 4 — Say `"build it"` and Watch Aureon's Swarm Compile & Back-Test Everything
Reply `build it`. Aureon-OS automatically:
- Materializes all **16 integrated corporate web applications** backed by a local WAL SQLite database (`data/app.sqlite3`).
- Synthesizes and compiles native **Rust, C++, Go, and TypeScript** performance modules locally.
- Runs **Stage-0 AST Security Auditing** (zero `eval`/`exec`/unsafe shell calls), **`node --check`** JS verification, and a **24-Point Live HTTP + Server-Restart Persistence Back-Test**.

### Step 5 — Launch & Operate Your 16-App Fortune-500 Corporate OS
```powershell
python launch_app.py
```
(Or simply reply `open it in a new window` inside `aureon.cmd`.)

### Complete Directory of All 16 Built-In Corporate Applications
1. **Executive Command Center** — Company hero, 6 live KPIs, Pipeline Funnel, Division Donut & 6-Month Revenue Forecast SVG charts, live activity feed.
2. **CRM Accounts & Contacts** — Segment filters, full CRUD, CSV export, and **360° Slide-Over Account Intelligence Drawer**.
3. **Sales & Brokerage Pipeline** — True **HTML5 Drag-and-Drop 5-Stage Kanban** with live weighted probability forecasting.
4. **Grants & Funding War Room** — UKRI / Innovate UK / EU non-dilutive bid tracker, compute awards & readiness meters.
5. **UK VAT Invoicing & Ledger** — Auto-VAT calculation (20% UK / 0% export) + **Xero-grade Branded Printable Executive Invoice Preview**.
6. **R&D Projects & Milestones** — Delivery portfolio with interactive progress meters & budgets.
7. **Contracts, NDAs & Evidence OS Vault** — Cryptographic SHA-256 document sealing & human approval gates.
8. **Client Support & Ops Ticketing Desk** — Priority-coded SLA queue (`Open -> In Progress -> Resolved`).
9. **Team & Operations Hub** — Corporate roster & interactive action task board.
10. **System Schematic & Live REST API Console** — 7-layer polyglot receipt, interactive endpoint runner, `light-dark()` theme toggle & full JSON backup.
11. **Automated Workflow Rules Engine** — Live `IF/THEN` SQLite automation rules (deal won -> draft VAT invoice, critical ticket -> executive task, grant submitted -> seal SHA-256 evidence).
12. **Live Market & Competitor Benchmark Scorecard** — Live competitor audit & `£17,400/yr` SaaS displacement metrics.
13. **Corporate Governance, RBAC & SHA-256 Audit Ledger** — Executive role switcher (`CEO / CFO / CTO / Legal / VP Sales`), ISO-27001 / UK GDPR / NI696693 / NSI Act controls, and live tamper-evident hash-chain verification.
14. **Boardroom Finance, P&L & Multi-Currency Treasury** — Live `GBP £ / EUR € / USD $` switching, 6-quarter Revenue vs. Profit SVG chart, cash runway & printable boardroom pack.
15. **People Operations, Quarterly OKRs & Org Performance** — Departmental attainment KPIs & live `+10%` OKR check-in workflow.
16. **Borg Intelligence Vault & Interactive Setup Walkthrough** — Live multi-domain Borg reference vault + interactive expandable setup instructions right inside the app.

*Press **`Ctrl+K`** anywhere inside the app to jump instantly to any of the 16 corporate applications or search every record in SQLite.*
"""


__all__ = [
    "render_fortune500_css_addons",
    "render_fortune500_db_extension_py",
    "render_fortune500_dialogs_html",
    "render_fortune500_js_addons",
    "render_fortune500_server_routes_get_py",
    "render_fortune500_server_routes_patch_py",
    "render_fortune500_server_routes_post_py",
    "render_fortune500_sidebar_nav_html",
    "render_fortune500_views_html",
    "render_fortune500_walkthrough_markdown",
]
