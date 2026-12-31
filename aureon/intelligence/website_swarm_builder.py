#!/usr/bin/env python3
"""Multi-Layer Swarm Interactive Website Builder for Aureon-OS.

Uses `SwarmAssemblyOrchestrator` (6 Specialist Builder Drones across 3 staged parallel waves)
to build complete, multi-file, live-hosted, SQLite-backed interactive websites under
`state/apps/<slug>/`:

  - Wave 1 (Parallel):
      * `drone_schema_architect` (L1): `backend/database.py` (4 SQLite WAL tables), `blueprint.json`
      * `drone_core_router`      (L3): `frontend/js/site_config.js`, `frontend/js/router.js`
  - Wave 2 (Parallel):
      * `drone_backend_api`      (L2): `backend/server.py` (REST API + ES-module host), `launch_website.py`
      * `drone_systems_mechanics`(L4): `frontend/js/components.js`, `frontend/js/forms_api.js`, `frontend/js/theme_motion.js`
      * `drone_ui_design`        (L5): `frontend/index.html`, `frontend/styles.css`, `frontend/js/main.js`
  - Wave 3 (Integration & QA):
      * `drone_qa_integrator`    (L6): `tests/test_website_backtest.py` (8/8 live HTTP + SQLite
        restart persistence test), Puzzle Seam Integrity check, Stage-0 AST security audit,
        `node --check` on ALL 6 ES modules, Anti-Clone novelty gate, and `scale_manifest.json`.

Follows Modern Web Guidance:
  - Semantic HTML5 landmarks (`<header>`, `<nav>`, `<main>`, `<search>`, `<section>`, `<footer>`)
  - Native `<dialog closedby="any" aria-labelledby="...">` with Safari backdrop-click fallback
    and `dialog:modal` + `dialog::backdrop` scroll containment (`overscroll-behavior: contain`)
  - System-first `color-scheme: light dark` with `<meta name="color-scheme">`, inline FOUC
    prevention, `light-dark()` tokens, and accessible 2-state scheme toggle
  - Accessible forms (`<label for>`, `:user-invalid`, `autocomplete`, `aria-live="polite"`, zero `innerHTML`)

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import ast
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence

from aureon.intelligence.creation_novelty_guard import (
    plan_unique_creation,
    record_creation,
    verify_not_carbon_copy,
)
from aureon.intelligence.swarm_system_builder import (
    SwarmAssemblyOrchestrator,
    SwarmDroneTask,
    finalize_workspace_swarm_and_scale,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

_WEBSITE_PROMPT_RE = re.compile(
    r"\b(?:build|make|create|develop|code|design|generate|launch|spin\s+up|architect)\b[^.?!]{0,95}"
    r"\b(?:website|web\s+site|landing\s+page|homepage|home\s+page|company\s+site|business\s+site|"
    r"portfolio\s+(?:site|website|page)|e-?commerce\s+(?:site|website|store|storefront)|"
    r"online\s+store|storefront|agency\s+(?:site|website)|restaurant\s+(?:site|website)|"
    r"marketing\s+(?:site|website)|blog\s+(?:site|website)|multi[- ]?page\s+(?:site|website))\b",
    re.I,
)

_NON_WEBSITE_RE = re.compile(
    r"\b(?:what\s+is\s+a\s+website|define\s+website|explain\s+html|read\s+\.env|alpaca_secret|"
    r"short\s+story|poem|shooter\s+game|fighting\s+game|racing\s+game)\b",
    re.I,
)


def is_website_prompt(prompt: str) -> bool:
    """Return True when the user asks Aureon to build a website, landing page, storefront, or portfolio."""
    raw = str(prompt or "").strip()
    if not raw or _NON_WEBSITE_RE.search(raw):
        return False
    low = raw.lower()
    if re.match(r"^\s*(?:what\s+is|define|explain|who\s+invented|history\s+of)\b", low) and not re.search(
        r"\b(?:build|make|create|develop|code|design)\b", low
    ):
        return False
    return bool(_WEBSITE_PROMPT_RE.search(raw))


_SITE_ARCHETYPES: Dict[str, Dict[str, Any]] = {
    "ecommerce": {
        "key": "ecommerce",
        "label": "Interactive Storefront & Catalog Website",
        "nav_label": "Catalog",
        "cta_primary": "Explore Catalog",
        "cta_secondary": "Request Custom Order",
        "estimator_title": "Live Bundle & Volume Quote Estimator",
        "estimator_unit": "Units",
        "estimator_base": 65,
        "categories": ["All", "Flagship", "Limited", "Accessories"],
        "catalog": [
            ("Apex Carbon Jacket", "Flagship", 189, "Weatherproof technical shell engineered for Belfast rain and wind.", "In Stock"),
            ("Vector Knit Runner", "Flagship", 145, "Lightweight woven sole with responsive kinetic cushioning.", "In Stock"),
            ("Solstice Studio Hoodie", "Limited", 112, "Heavyweight 460gsm organic cotton fleece in slate indigo.", "Limited Run"),
            ("Field Modular Pack 28L", "Accessories", 128, "Ripstop commuter pack with padded 16-inch workstation bay.", "In Stock"),
            ("North Coast Merino Beanie", "Accessories", 38, "Fine-gauge Irish-spun wool cap for cold coastal mornings.", "In Stock"),
            ("Aurora Shell Parka", "Limited", 240, "Three-layer breathable membrane with sealed storm seams.", "Pre-Order"),
        ],
        "faqs": [
            ("How fast is dispatch across the UK and Ireland?", "Orders placed before 15:00 GMT ship the same business day with tracked next-day courier delivery."),
            ("Do items include a warranty?", "Every flagship garment and pack includes a 24-month seam, zip, and hardware repair guarantee."),
            ("Can I place wholesale or studio bulk orders?", "Use the Live Bundle Estimator below or submit the inquiry form to receive a tailored wholesale invoice."),
        ],
        "keywords": ("ecommerce", "e-commerce", "store", "storefront", "shop", "streetwear", "clothing", "merch", "retail", "product store"),
    },
    "portfolio": {
        "key": "portfolio",
        "label": "Creative Studio & Portfolio Website",
        "nav_label": "Work",
        "cta_primary": "View Case Studies",
        "cta_secondary": "Book Discovery Call",
        "estimator_title": "Interactive Project Scope & Retainer Estimator",
        "estimator_unit": "Sprint Weeks",
        "estimator_base": 950,
        "categories": ["All", "Brand", "Interactive", "Editorial"],
        "catalog": [
            ("Harbour Lights Visual Identity", "Brand", 4800, "Complete typographic system, signage, and digital guidelines for a waterfront arts venue.", "Published"),
            ("Belfast Architecture Monograph", "Editorial", 3600, "Large-format photographic study capturing industrial heritage at golden hour.", "Award Winner"),
            ("Kinetic Audio Visualizer Web Experience", "Interactive", 6400, "60fps real-time browser installation synchronizing spatial acoustics with canvas geometry.", "Live"),
            ("Northern Maritime Exhibition Portal", "Interactive", 5200, "Accessible museum archive with keyboard-navigable timelines and high-res zoom plates.", "Live"),
            ("Celtic Roasters Packaging Suite", "Brand", 2900, "Tactile print packaging and microsite for small-batch coffee roasters.", "Published"),
            ("Studio Documentary Reel & Microsite", "Editorial", 4100, "Cinematic short film landing page with chaptered stills and director notes.", "Featured"),
        ],
        "faqs": [
            ("How do you structure creative commissions?", "Every commission begins with a scoped discovery sprint, followed by weekly interactive milestones and full source handoff."),
            ("Do you collaborate remotely worldwide?", "Yes — we work out of Belfast with studios, founders, and cultural institutions across Europe and North America."),
            ("Can we book a fixed-scope package?", "Select your sprint duration in the estimator and submit the project inquiry form to lock dates."),
        ],
        "keywords": ("portfolio", "photographer", "photography", "agency", "creative studio", "designer", "freelance", "architect", "artist"),
    },
    "hospitality": {
        "key": "hospitality",
        "label": "Hospitality, Menu & Booking Website",
        "nav_label": "Menu & Suites",
        "cta_primary": "Explore Menu",
        "cta_secondary": "Reserve a Table",
        "estimator_title": "Private Dining & Group Booking Estimator",
        "estimator_unit": "Guests",
        "estimator_base": 58,
        "categories": ["All", "Signature", "Coastal", "Cellar"],
        "catalog": [
            ("Strangford Lough Scallops", "Coastal", 24, "Hand-dived scallops seared with smoked dulse butter and charred leek.", "Evening Menu"),
            ("Dry-Aged Antrim Ribeye", "Signature", 38, "35-day grass-fed ribeye finished over birch embers with bone-marrow jus.", "Chef Special"),
            ("Wild Mushroom & Truffle Agnolotti", "Signature", 22, "Handmade pasta folded with roasted Mourne chestnut mushrooms and aged parmesan.", "Vegetarian"),
            ("Atlantic Halibut & Samphire", "Coastal", 31, "Line-caught halibut with crushed heritage potatoes and lemon-caper emulsion.", "Evening Menu"),
            ("Sourdough & Cultured Sea-Salt Butter", "Signature", 8, "48-hour fermented house boule baked fresh before service.", "House Bake"),
            ("Sommelier Five-Glass Pairing Flight", "Cellar", 54, "Curated European biodynamic wines matched to the seasonal tasting menu.", "Cellar"),
        ],
        "faqs": [
            ("How do I book for groups larger than 6?", "Use our Private Dining Estimator and submit your preferred date via the booking form for immediate confirmation."),
            ("Can you accommodate vegan, gluten-free, or allergen menus?", "Yes — note dietary requirements in the reservation form and our kitchen prepares dedicated tasting courses."),
            ("Where are you located and is parking available?", "Central Cathedral Quarter with evening parking two minutes away and step-free ground-floor access."),
        ],
        "keywords": ("restaurant", "cafe", "coffee", "hotel", "bistro", "bakery", "dining", "booking", "clinic", "spa", "gym"),
    },
    "startup_saas": {
        "key": "startup_saas",
        "label": "Technology, AI & Startup Product Website",
        "nav_label": "Solutions",
        "cta_primary": "Explore Architecture",
        "cta_secondary": "Request Live Demo",
        "estimator_title": "Interactive Deployment & Seat Pricing Calculator",
        "estimator_unit": "Active Nodes / Seats",
        "estimator_base": 49,
        "categories": ["All", "Compute", "Platform", "Security"],
        "catalog": [
            ("Edge Inference Runtime", "Compute", 299, "Sub-2-bit quantized local AI inference engineered for commodity GPUs and embedded FPGAs.", "GA"),
            ("Sovereign Swarm Orchestrator", "Platform", 499, "Multi-agent staged build pipeline assembling verified full-stack systems with live telemetry.", "GA"),
            ("Fail-Closed Governance Gate", "Security", 399, "Deterministic pre-execution AST auditing and tamper-evident SHA-256 verification receipts.", "Enterprise"),
            ("Low-Bandwidth Telemetry Mesh", "Compute", 249, "High-density multiplexed state synchronization over standard gigabit Ethernet.", "Beta"),
            ("Zero-Cloud Local Knowledge Hub", "Platform", 199, "Offline-capable semantic memory and lexical retrieval with instant local indexing.", "GA"),
            ("Continuous Back-Test Harness", "Security", 349, "Automated live HTTP, SQLite WAL persistence, and restart recovery regression runner.", "GA"),
        ],
        "faqs": [
            ("Does the platform require external cloud APIs?", "No — every core module runs 100% locally on your own hardware with deterministic audit logs."),
            ("How quickly can engineering teams onboard?", "Start with a single workstation deployment in under 10 minutes, then scale to multi-node clusters."),
            ("Are custom enterprise security reviews supported?", "Submit your deployment requirements in the contact form to schedule a technical architecture review."),
        ],
        "keywords": ("startup", "ai", "tech", "software", "saas website", "company", "business", "landing", "product", "aureon", "consulting"),
    },
}

_EDITION_THEMES: List[Dict[str, str]] = [
    {"id": "v1_editorial_slate", "accent_light": "#1d4ed8", "accent_dark": "#60a5fa", "hero_style": "Split Architectural Grid", "badge": "Edition v1 · Editorial Slate"},
    {"id": "v2_emerald_kinetic", "accent_light": "#047857", "accent_dark": "#34d399", "hero_style": "Asymmetric Spotlight Deck", "badge": "Edition v2 · Emerald Kinetic"},
    {"id": "v3_amber_monolith", "accent_light": "#b45309", "accent_dark": "#fbbf24", "hero_style": "High-Contrast Monolith Studio", "badge": "Edition v3 · Amber Monolith"},
    {"id": "v4_crimson_atelier", "accent_light": "#be123c", "accent_dark": "#fb7185", "hero_style": "Gallery Showcase Columns", "badge": "Edition v4 · Crimson Atelier"},
]


def detect_website_archetype(prompt: str) -> Dict[str, Any]:
    """Extract website archetype, brand title, and clean slug from any user prompt."""
    raw = str(prompt or "").strip()
    low = raw.lower()
    chosen = dict(_SITE_ARCHETYPES["startup_saas"])
    for key in ("ecommerce", "portfolio", "hospitality", "startup_saas"):
        spec = _SITE_ARCHETYPES[key]
        if any(kw in low for kw in spec["keywords"]):
            chosen = dict(spec)
            break

    # Extract custom brand/topic name ("website for <brand>", "<topic> website")
    brand = ""
    m_for = re.search(
        r"\b(?:website|web\s+site|landing\s+page|storefront|store|portfolio)\s+(?:for|about|of)\s+(?:(?:a|an|my|our|the)\s+)?([A-Za-z0-9][A-Za-z0-9\s&'-]{2,42})",
        raw,
        re.I,
    )
    if m_for:
        brand = re.split(r"\b(?:with|that|and\s+open|and\s+launch|using)\b", m_for.group(1), maxsplit=1, flags=re.I)[0].strip(" .?!,-")
    if not brand:
        m_pre = re.search(r"\b(?:a|an|my|our)\s+([A-Za-z0-9][A-Za-z0-9\s'-]{2,32}?)\s+(?:website|web\s+site|landing\s+page|storefront|portfolio)\b", raw, re.I)
        if m_pre:
            cand = m_pre.group(1).strip(" -")
            stop = {"new", "modern", "full", "complete", "big", "custom", "interactive", "multi", "page", "multi-page", "responsive", "good"}
            kept = [w for w in cand.split() if w.lower() not in stop]
            brand = " ".join(kept[:4])

    title_core = " ".join(w.capitalize() if w.islower() else w for w in brand.split()[:4]) if brand else ""
    if not title_core:
        defaults = {
            "ecommerce": "Northline Atelier Store",
            "portfolio": "Lagan Creative Studio",
            "hospitality": "Cathedral Quarter Kitchen",
            "startup_saas": "Aureon Sovereign Systems",
        }
        title_core = defaults[chosen["key"]]

    slug_words = re.findall(r"[a-z0-9]+", title_core.lower())[:3]
    base_slug = "_".join(slug_words) + "_website" if slug_words else f"{chosen['key']}_website"
    chosen["title"] = title_core
    chosen["base_slug"] = base_slug
    return chosen


def _render_site_database_py(spec: Dict[str, Any]) -> str:
    title = spec["title"]
    catalog_repr = repr(list(spec["catalog"]))
    return f'''"""SQLite WAL Persistence Layer for {title} Website (Catalog, Inquiries, Subscribers, Page Views)."""

from __future__ import annotations

import contextlib
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any, Dict, Iterator, List

SEED_CATALOG = {catalog_repr}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


class WebsiteDatabase:
    """Parameterized SQLite WAL store backing interactive website catalog, leads & analytics."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS catalog_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    price REAL NOT NULL DEFAULT 0,
                    summary TEXT NOT NULL,
                    badge TEXT NOT NULL DEFAULT 'Featured',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS inquiries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    topic TEXT NOT NULL DEFAULT 'General',
                    message TEXT NOT NULL,
                    estimated_total REAL NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS subscribers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS page_views (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    route TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            cur = conn.execute("SELECT COUNT(*) AS cnt FROM catalog_items")
            if int(cur.fetchone()["cnt"]) == 0:
                now = _utc_now()
                conn.executemany(
                    "INSERT INTO catalog_items (name, category, price, summary, badge, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    [(a, b, float(c), d, e, now) for a, b, c, d, e in SEED_CATALOG],
                )

    def list_catalog(self, category: str = "", query: str = "") -> List[Dict[str, Any]]:
        cat = (category or "").strip()
        q = (query or "").strip().lower()
        sql = "SELECT * FROM catalog_items WHERE 1=1"
        params: List[Any] = []
        if cat and cat.lower() != "all":
            sql += " AND lower(category) = lower(?)"
            params.append(cat)
        if q:
            like = f"%{{q}}%"
            sql += " AND (lower(name) LIKE ? OR lower(summary) LIKE ? OR lower(category) LIKE ?)"
            params.extend([like, like, like])
        sql += " ORDER BY id ASC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def create_inquiry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        name = str(payload.get("full_name") or "").strip()[:100]
        email = str(payload.get("email") or "").strip()[:120]
        topic = str(payload.get("topic") or "General").strip()[:80]
        message = str(payload.get("message") or "").strip()[:1200]
        est = max(0.0, float(payload.get("estimated_total") or 0.0))
        if not name or "@" not in email or not message:
            raise ValueError("full_name, valid email, and message are required")
        now = _utc_now()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO inquiries (full_name, email, topic, message, estimated_total, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (name, email, topic, message, est, now),
            )
            row = conn.execute("SELECT * FROM inquiries WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)

    def list_inquiries(self, limit: int = 25) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM inquiries ORDER BY id DESC LIMIT ?", (max(1, int(limit)),)).fetchall()
        return [dict(r) for r in rows]

    def add_subscriber(self, email: str) -> Dict[str, Any]:
        clean = str(email or "").strip().lower()[:120]
        if "@" not in clean or "." not in clean.split("@")[-1]:
            raise ValueError("Valid email address is required")
        now = _utc_now()
        with self._connect() as conn:
            conn.execute("INSERT OR IGNORE INTO subscribers (email, created_at) VALUES (?, ?)", (clean, now))
            row = conn.execute("SELECT * FROM subscribers WHERE email = ?", (clean,)).fetchone()
        return dict(row)

    def record_pageview(self, route: str) -> Dict[str, Any]:
        clean = (str(route or "/").strip() or "/")[:64]
        now = _utc_now()
        with self._connect() as conn:
            conn.execute("INSERT INTO page_views (route, created_at) VALUES (?, ?)", (clean, now))
            cnt = int(conn.execute("SELECT COUNT(*) AS c FROM page_views").fetchone()["c"])
        return {{"route": clean, "total_views": cnt}}

    def metrics_summary(self) -> Dict[str, Any]:
        with self._connect() as conn:
            items = int(conn.execute("SELECT COUNT(*) AS c FROM catalog_items").fetchone()["c"])
            inqs = int(conn.execute("SELECT COUNT(*) AS c FROM inquiries").fetchone()["c"])
            subs = int(conn.execute("SELECT COUNT(*) AS c FROM subscribers").fetchone()["c"])
            views = int(conn.execute("SELECT COUNT(*) AS c FROM page_views").fetchone()["c"])
        return {{"catalog_items": items, "inquiries": inqs, "subscribers": subs, "page_views": views}}
'''


def _render_site_server_py(spec: Dict[str, Any], slug: str) -> str:
    title = spec["title"]
    return f'''"""Threaded REST API & ES-Module Static Website Host for {title}."""

from __future__ import annotations

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from backend.database import WebsiteDatabase

FRONTEND_DIR = APP_ROOT / "frontend"
BLUEPRINT_PATH = APP_ROOT / "blueprint.json"
SCALE_PATH = APP_ROOT / "scale_manifest.json"
MARKET_RESEARCH_PATH = APP_ROOT / "market_research.json"

_MIME = {{
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}}


def create_server(host: str, port: int, db_path: str | Path) -> ThreadingHTTPServer:
    db = WebsiteDatabase(db_path)

    class WebsiteHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, payload: Any) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> Dict[str, Any]:
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(n, 131072)) if n > 0 else b"{{}}"
            return json.loads(body.decode("utf-8") or "{{}}")

        def _serve_file(self, rel: str) -> None:
            clean = rel.lstrip("/") or "index.html"
            target = (FRONTEND_DIR / clean).resolve()
            if not str(target).startswith(str(FRONTEND_DIR.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", _MIME.get(target.suffix.lower(), "application/octet-stream"))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)
            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {{"ok": True, "slug": {slug!r}, "title": {title!r}}})
                return
            if path == "/api/site":
                bp = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8")) if BLUEPRINT_PATH.is_file() else {{}}
                self._send_json(HTTPStatus.OK, {{"ok": True, "blueprint": bp, "metrics": db.metrics_summary()}})
                return
            if path == "/api/catalog":
                cat = (qs.get("category") or [""])[0]
                q = (qs.get("q") or [""])[0]
                self._send_json(HTTPStatus.OK, {{"ok": True, "items": db.list_catalog(cat, q)}})
                return
            if path == "/api/inquiries":
                self._send_json(HTTPStatus.OK, {{"ok": True, "inquiries": db.list_inquiries()}})
                return
            if path == "/api/scale":
                sc = json.loads(SCALE_PATH.read_text(encoding="utf-8")) if SCALE_PATH.is_file() else {{}}
                self._send_json(HTTPStatus.OK, {{"ok": True, "scale": sc}})
                return
            if path == "/api/market-research":
                mr = json.loads(MARKET_RESEARCH_PATH.read_text(encoding="utf-8")) if MARKET_RESEARCH_PATH.is_file() else {{}}
                self._send_json(HTTPStatus.OK, {{"ok": True, "market_research": mr}})
                return
            self._serve_file("index.html" if path in ("", "/") else path)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                body = self._read_json()
            except Exception:
                self._send_json(HTTPStatus.BAD_REQUEST, {{"ok": False, "error": "invalid_json"}})
                return
            if path == "/api/inquiries":
                try:
                    row = db.create_inquiry(body)
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "inquiry": row}})
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {{"ok": False, "error": str(exc)}})
                return
            if path == "/api/subscribe":
                try:
                    row = db.add_subscriber(str(body.get("email") or ""))
                    self._send_json(HTTPStatus.CREATED, {{"ok": True, "subscriber": row}})
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {{"ok": False, "error": str(exc)}})
                return
            if path == "/api/pageview":
                rec = db.record_pageview(str(body.get("route") or "/"))
                self._send_json(HTTPStatus.OK, {{"ok": True, **rec}})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {{"ok": False, "error": "unknown_route"}})

    return ThreadingHTTPServer((host, port), WebsiteHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run {title} local website server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--db", default=str(APP_ROOT / "data" / "website.db"))
    args = parser.parse_args()
    srv = create_server(args.host, args.port, args.db)
    print(f"Serving {title} at http://{{args.host}}:{{args.port}}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
'''


def _render_site_config_js(spec: Dict[str, Any], theme: Dict[str, str], edition: int, tag: str) -> str:
    cfg = {
        "title": spec["title"],
        "subtitle": spec["label"],
        "archetype": spec["key"],
        "edition": edition,
        "editionBadge": theme["badge"],
        "heroStyle": theme["hero_style"],
        "navLabel": spec["nav_label"],
        "ctaPrimary": spec["cta_primary"],
        "ctaSecondary": spec["cta_secondary"],
        "estimatorTitle": spec["estimator_title"],
        "estimatorUnit": spec["estimator_unit"],
        "estimatorBase": spec["estimator_base"],
        "categories": list(spec["categories"]),
        "faqs": [{"q": q, "a": a} for q, a in spec["faqs"]],
        "tag": tag,
    }
    return f"""// Swarm L3 Core Site Configuration ({tag})
export const SITE_CONFIG = {json.dumps(cfg, indent=2)};

export const ROUTE_DEFINITIONS = [
  {{ id: "overview", label: "Overview", heading: "Architecture & Story" }},
  {{ id: "catalog", label: SITE_CONFIG.navLabel, heading: SITE_CONFIG.navLabel + " Showcase" }},
  {{ id: "estimator", label: "Estimator", heading: SITE_CONFIG.estimatorTitle }},
  {{ id: "contact", label: "Contact", heading: "Start a Conversation" }},
  {{ id: "scale", label: "Build Scale", heading: "Aureon Swarm Build-Scale Telemetry" }},
];
"""


def _render_router_js(tag: str) -> str:
    return f"""// Swarm L3 Multi-View Section Router & Live Pageview Telemetry ({tag})
import {{ ROUTE_DEFINITIONS }} from "./site_config.js";

let activeRoute = "overview";
const listeners = new Set();

export function getActiveRoute() {{
  return activeRoute;
}}

export function onRouteChange(cb) {{
  listeners.add(cb);
  return () => listeners.delete(cb);
}}

export function navigateTo(routeId, updateHash = true) {{
  const valid = ROUTE_DEFINITIONS.some((r) => r.id === routeId) ? routeId : "overview";
  activeRoute = valid;
  if (updateHash && window.location.hash !== `#${{valid}}`) {{
    history.replaceState(null, "", `#${{valid}}`);
  }}
  document.querySelectorAll("[data-route-link]").forEach((btn) => {{
    const isCurrent = btn.getAttribute("data-route-link") === valid;
    btn.setAttribute("aria-current", isCurrent ? "page" : "false");
    btn.classList.toggle("is-active", isCurrent);
  }});
  const sec = document.getElementById(`section-${{valid}}`);
  if (sec && updateHash) {{
    sec.scrollIntoView({{ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" }});
  }}
  fetch("/api/pageview", {{
    method: "POST",
    headers: {{ "Content-Type": "application/json" }},
    body: JSON.stringify({{ route: `/${{valid}}` }}),
  }}).catch(() => null);
  for (const fn of listeners) fn(valid);
}}

export function initRouter() {{
  document.querySelectorAll("[data-route-link]").forEach((el) => {{
    el.addEventListener("click", (e) => {{
      const target = el.getAttribute("data-route-link");
      if (!target) return;
      e.preventDefault();
      navigateTo(target, true);
    }});
  }});
  window.addEventListener("hashchange", () => {{
    const h = window.location.hash.replace(/^#/, "");
    if (h) navigateTo(h, false);
  }});
  const initial = window.location.hash.replace(/^#/, "") || "overview";
  navigateTo(initial, false);
}}
"""


def _render_theme_motion_js(tag: str) -> str:
    return f"""// Swarm L4 System-First Color Scheme Toggle & Reduced-Motion Reveal ({tag})
const STORAGE_KEY = "color-scheme";

function getSystemScheme() {{
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}}

function readStoredScheme() {{
  try {{
    return localStorage.getItem(STORAGE_KEY);
  }} catch {{
    return null;
  }}
}}

function applySchemeMeta(stored) {{
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {{
    meta.content = stored === "dark" || stored === "light" ? stored : "light dark";
  }}
  const effective = stored === "dark" || stored === "light" ? stored : getSystemScheme();
  const btn = document.getElementById("btn-theme-toggle");
  if (btn) {{
    const nextLabel = effective === "dark" ? "Switch to light mode" : "Switch to dark mode";
    btn.setAttribute("aria-label", nextLabel);
    btn.textContent = effective === "dark" ? "Light Mode" : "Dark Mode";
  }}
}}

export function initThemeAndMotion() {{
  applySchemeMeta(readStoredScheme());
  const btn = document.getElementById("btn-theme-toggle");
  if (btn) {{
    btn.addEventListener("click", () => {{
      const stored = readStoredScheme();
      const rendered = stored === "dark" || stored === "light" ? stored : getSystemScheme();
      const target = rendered === "dark" ? "light" : "dark";
      const sys = getSystemScheme();
      try {{
        if (target === sys) {{
          localStorage.removeItem(STORAGE_KEY);
        }} else {{
          localStorage.setItem(STORAGE_KEY, target);
        }}
      }} catch {{
        // Storage blocked: still update meta immediately
      }}
      applySchemeMeta(target === sys ? null : target);
    }});
  }}
  window.addEventListener("storage", (e) => {{
    if (e.key === STORAGE_KEY) applySchemeMeta(e.newValue);
  }});

  // Progressive scroll-reveal honoring prefers-reduced-motion
  const revealNodes = document.querySelectorAll("[data-reveal]");
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) {{
    revealNodes.forEach((n) => n.classList.add("is-visible"));
    return;
  }}
  const observer = new IntersectionObserver(
    (entries) => {{
      for (const entry of entries) {{
        if (entry.isIntersecting) {{
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }}
      }}
    }},
    {{ threshold: 0.12 }}
  );
  revealNodes.forEach((n) => observer.observe(n));
}}
"""


def _render_components_js(tag: str) -> str:
    return f"""// Swarm L4 Zero-XSS Interactive Catalog, Estimator, FAQ & Light-Dismiss Dialog ({tag})
import {{ SITE_CONFIG }} from "./site_config.js";

let currentCategory = "All";
let currentQuery = "";
let currentEstimate = SITE_CONFIG.estimatorBase * 4;

export function getCurrentEstimate() {{
  return currentEstimate;
}}

function el(tagName, cls, text) {{
  const node = document.createElement(tagName);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}}

export function installDialogLightDismissFallback(dialog) {{
  if (!dialog || "closedBy" in HTMLDialogElement.prototype) return;
  dialog.addEventListener("click", (event) => {{
    if (event.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    const inside = r.top <= event.clientY && event.clientY <= r.top + r.height && r.left <= event.clientX && event.clientX <= r.left + r.width;
    if (!inside) dialog.close();
  }});
}}

export function openItemModal(item) {{
  const dlg = document.getElementById("item-detail-dialog");
  if (!dlg) return;
  document.getElementById("modal-item-title").textContent = item.name;
  document.getElementById("modal-item-badge").textContent = `${{item.category}} · ${{item.badge}}`;
  document.getElementById("modal-item-price").textContent = `£${{Number(item.price || 0).toLocaleString()}}`;
  document.getElementById("modal-item-summary").textContent = item.summary;
  const selectBtn = document.getElementById("modal-inquire-btn");
  if (selectBtn) {{
    selectBtn.dataset.topic = item.name;
  }}
  dlg.showModal();
}}

export async function loadAndRenderCatalog() {{
  const grid = document.getElementById("catalog-grid");
  const statusEl = document.getElementById("catalog-status");
  if (!grid) return;
  const params = new URLSearchParams();
  if (currentCategory && currentCategory !== "All") params.set("category", currentCategory);
  if (currentQuery) params.set("q", currentQuery);
  const res = await fetch(`/api/catalog?${{params.toString()}}`);
  const data = await res.json();
  const items = Array.isArray(data.items) ? data.items : [];
  grid.replaceChildren();
  if (statusEl) {{
    statusEl.textContent = `Showing ${{items.length}} item${{items.length === 1 ? "" : "s"}} in ${{currentCategory}}`;
  }}
  if (items.length === 0) {{
    grid.appendChild(el("p", "empty-state", "No matching items found. Try another filter or search term."));
    return;
  }}
  for (const item of items) {{
    const card = el("article", "catalog-card");
    const top = el("div", "card-top");
    top.appendChild(el("span", "pill", item.category));
    top.appendChild(el("span", "badge-status", item.badge));
    card.appendChild(top);
    card.appendChild(el("h3", "card-title", item.name));
    card.appendChild(el("p", "card-summary", item.summary));
    const foot = el("div", "card-footer");
    foot.appendChild(el("strong", "card-price", `£${{Number(item.price || 0).toLocaleString()}}`));
    const btn = el("button", "btn-secondary", "Quick View");
    btn.type = "button";
    btn.addEventListener("click", () => openItemModal(item));
    foot.appendChild(btn);
    card.appendChild(foot);
    grid.appendChild(card);
  }}
}}

export function initCatalogControls() {{
  const tabs = document.getElementById("category-tabs");
  if (tabs) {{
    tabs.replaceChildren();
    for (const cat of SITE_CONFIG.categories) {{
      const btn = el("button", cat === "All" ? "filter-chip is-selected" : "filter-chip", cat);
      btn.type = "button";
      btn.setAttribute("aria-pressed", cat === "All" ? "true" : "false");
      btn.addEventListener("click", () => {{
        currentCategory = cat;
        tabs.querySelectorAll("button").forEach((b) => {{
          const active = b.textContent === cat;
          b.classList.toggle("is-selected", active);
          b.setAttribute("aria-pressed", active ? "true" : "false");
        }});
        loadAndRenderCatalog();
      }});
      tabs.appendChild(btn);
    }}
  }}
  const searchForm = document.getElementById("catalog-search-form");
  const searchInput = document.getElementById("catalog-search-input");
  if (searchForm && searchInput) {{
    searchForm.addEventListener("submit", (e) => {{
      e.preventDefault();
      currentQuery = searchInput.value.trim();
      loadAndRenderCatalog();
    }});
    searchInput.addEventListener("input", () => {{
      currentQuery = searchInput.value.trim();
      loadAndRenderCatalog();
    }});
  }}
}}

export function initEstimator() {{
  const qtyInput = document.getElementById("est-qty");
  const tierSelect = document.getElementById("est-tier");
  const rushCheck = document.getElementById("est-rush");
  const outTotal = document.getElementById("est-total-value");
  const outBreakdown = document.getElementById("est-breakdown");
  if (!qtyInput || !tierSelect || !outTotal) return;

  const recalc = () => {{
    const qty = Math.max(1, Math.min(200, Number(qtyInput.value || 1)));
    const mult = Number(tierSelect.value || 1);
    const rush = rushCheck && rushCheck.checked ? 1.2 : 1.0;
    const volDiscount = qty >= 10 ? 0.9 : 1.0;
    currentEstimate = Math.round(qty * SITE_CONFIG.estimatorBase * mult * rush * volDiscount);
    outTotal.textContent = `£${{currentEstimate.toLocaleString()}}`;
    if (outBreakdown) {{
      outBreakdown.textContent = `${{qty}} ${{SITE_CONFIG.estimatorUnit}} × £${{SITE_CONFIG.estimatorBase}} base${{volDiscount < 1 ? " (10% volume discount applied)" : ""}}${{rush > 1 ? " + Priority SLA" : ""}}`;
    }}
  }};
  qtyInput.addEventListener("input", recalc);
  tierSelect.addEventListener("change", recalc);
  if (rushCheck) rushCheck.addEventListener("change", recalc);
  recalc();
}}

export function renderFaqs() {{
  const box = document.getElementById("faq-list");
  if (!box) return;
  box.replaceChildren();
  for (const item of SITE_CONFIG.faqs) {{
    const det = el("details", "faq-item");
    det.appendChild(el("summary", "faq-question", item.q));
    det.appendChild(el("p", "faq-answer", item.a));
    box.appendChild(det);
  }}
}}

export async function renderBuildScaleTelemetry() {{
  const mount = document.getElementById("scale-telemetry-mount");
  if (!mount) return;
  try {{
    const res = await fetch("/api/scale");
    const payload = await res.json();
    const st = payload.scale && payload.scale.scale_telemetry;
    if (!st) return;
    mount.replaceChildren();
    const totals = st.totals || {{}};
    const kpiRow = el("div", "scale-kpis");
    const pairs = [
      ["Scale Tier", st.scale_tier_label || "Multi-Layer"],
      ["Files Built", String(totals.files_count || 0)],
      ["Total Lines", String(totals.total_lines || 0)],
      ["Code Types", String(st.code_types_count || 0)],
      ["Layers Active", `${{st.active_layers_count || 0}}/${{st.total_layers_count || 6}}`],
      ["Bundle Size", `${{Number(totals.total_kb || 0).toFixed(1)}} KB`],
    ];
    for (const [label, val] of pairs) {{
      const k = el("div", "scale-kpi");
      k.appendChild(el("span", "scale-kpi-label", label));
      k.appendChild(el("strong", "scale-kpi-value", val));
      kpiRow.appendChild(k);
    }}
    mount.appendChild(kpiRow);
    const list = el("ul", "layer-stack-list");
    for (const ly of st.layer_stack || []) {{
      if (!ly.files_count) continue;
      const li = el("li", "layer-stack-row");
      li.appendChild(el("strong", "", `${{ly.layer_id}} · ${{ly.name}}`));
      li.appendChild(el("span", "", `${{ly.files_count}} files · ${{ly.total_lines}} lines (${{ly.pct_lines}}%)`));
      list.appendChild(li);
    }}
    mount.appendChild(list);
  }} catch {{
    // Non-fatal if scale manifest not yet written
  }}
}}
"""


def _render_forms_api_js(tag: str) -> str:
    return f"""// Swarm L4 Validated Contact & Newsletter Forms Backed by SQLite REST API ({tag})
import {{ getCurrentEstimate }} from "./components.js";

function renderInquiriesList(inquiries) {{
  const box = document.getElementById("recent-inquiries-list");
  if (!box) return;
  box.replaceChildren();
  if (!inquiries.length) {{
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = "No inquiries submitted yet — submit the form to test live SQLite persistence.";
    box.appendChild(p);
    return;
  }}
  for (const row of inquiries.slice(0, 6)) {{
    const item = document.createElement("div");
    item.className = "inquiry-row";
    const head = document.createElement("strong");
    head.textContent = `${{row.full_name}} · ${{row.topic}}`;
    const meta = document.createElement("span");
    meta.className = "muted";
    meta.textContent = `${{row.created_at}} · Est. £${{Number(row.estimated_total || 0).toLocaleString()}}`;
    const msg = document.createElement("p");
    msg.textContent = row.message;
    item.append(head, meta, msg);
    box.appendChild(item);
  }}
}}

export async function refreshInquiriesAndMetrics() {{
  try {{
    const [rSite, rInq] = await Promise.all([fetch("/api/site"), fetch("/api/inquiries")]);
    const siteData = await rSite.json();
    const inqData = await rInq.json();
    if (siteData.metrics) {{
      const m = siteData.metrics;
      const elViews = document.getElementById("metric-views");
      const elInq = document.getElementById("metric-inquiries");
      const elSubs = document.getElementById("metric-subscribers");
      if (elViews) elViews.textContent = String(m.page_views || 0);
      if (elInq) elInq.textContent = String(m.inquiries || 0);
      if (elSubs) elSubs.textContent = String(m.subscribers || 0);
    }}
    if (Array.isArray(inqData.inquiries)) {{
      renderInquiriesList(inqData.inquiries);
    }}
  }} catch {{
    // Ignore transient offline errors
  }}
}}

export function initForms() {{
  const inquiryForm = document.getElementById("inquiry-form");
  const inquiryStatus = document.getElementById("inquiry-status");
  if (inquiryForm) {{
    inquiryForm.addEventListener("submit", async (e) => {{
      e.preventDefault();
      if (!inquiryForm.checkValidity()) {{
        const firstInvalid = inquiryForm.querySelector(":invalid");
        if (firstInvalid) firstInvalid.focus();
        return;
      }}
      const btn = inquiryForm.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;
      const fd = new FormData(inquiryForm);
      const payload = {{
        full_name: String(fd.get("full_name") || "").trim(),
        email: String(fd.get("email") || "").trim(),
        topic: String(fd.get("topic") || "General").trim(),
        message: String(fd.get("message") || "").trim(),
        estimated_total: getCurrentEstimate(),
      }};
      try {{
        const res = await fetch("/api/inquiries", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify(payload),
        }});
        const data = await res.json();
        if (res.ok && data.ok) {{
          inquiryForm.reset();
          if (inquiryStatus) inquiryStatus.textContent = "Inquiry saved to SQLite database. We will reply shortly.";
          await refreshInquiriesAndMetrics();
        }} else if (inquiryStatus) {{
          inquiryStatus.textContent = `Could not submit: ${{data.error || "check fields"}}`;
        }}
      }} finally {{
        if (btn) btn.disabled = false;
      }}
    }});
  }}

  const subForm = document.getElementById("subscribe-form");
  const subStatus = document.getElementById("subscribe-status");
  if (subForm) {{
    subForm.addEventListener("submit", async (e) => {{
      e.preventDefault();
      if (!subForm.checkValidity()) {{
        const bad = subForm.querySelector(":invalid");
        if (bad) bad.focus();
        return;
      }}
      const fd = new FormData(subForm);
      const res = await fetch("/api/subscribe", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ email: String(fd.get("sub_email") || "").trim() }}),
      }});
      const data = await res.json();
      if (res.ok && data.ok) {{
        subForm.reset();
        if (subStatus) subStatus.textContent = "Subscribed — saved to local SQLite subscribers table.";
        await refreshInquiriesAndMetrics();
      }} else if (subStatus) {{
        subStatus.textContent = `Error: ${{data.error || "invalid email"}}`;
      }}
    }});
  }}
}}
"""


def _render_archetype_module_js(spec: Dict[str, Any], edition: int, tag: str) -> str:
    """Emit a bespoke domain-specific interactive L4 ES module unique to this website archetype."""
    arch = str(spec.get("key") or "startup_saas")
    title = spec["title"]
    if arch == "ecommerce":
        return f"""// Bespoke Ecommerce Shopping Bag, Promo Code & Subtotal Engine ({tag})
export const ARCHETYPE_MODULE_NAME = "ecommerce_cart_{tag}";
const BAG_STORAGE_KEY = "aureon_bag_{tag}";

function readBag() {{
  try {{
    const raw = localStorage.getItem(BAG_STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  }} catch {{
    return [];
  }}
}}

function saveBag(entries) {{
  try {{
    localStorage.setItem(BAG_STORAGE_KEY, JSON.stringify(entries));
  }} catch {{
    // Ignore blocked storage
  }}
}}

export function computeBagSummary(entries, promoCode = "") {{
  const subtotal = entries.reduce((acc, item) => acc + Number(item.price || 0) * Number(item.qty || 1), 0);
  const promoApplied = promoCode.trim().toUpperCase() === "AUREON10";
  const discount = promoApplied ? Math.round(subtotal * 0.1) : 0;
  const shipping = subtotal >= 150 || subtotal === 0 ? 0 : 9;
  return {{ subtotal, discount, shipping, total: subtotal - discount + shipping, promoApplied }};
}}

export function mountArchetypeInteractive(rootEl) {{
  if (!rootEl) return;
  let bag = readBag();
  let promo = "";
  const box = document.createElement("div");
  box.className = "archetype-panel ecommerce-bag-panel";
  const heading = document.createElement("h3");
  heading.textContent = "{title} · Interactive Shopping Bag & Promo Engine";
  const quickRow = document.createElement("div");
  quickRow.className = "filter-row";
  const sampleSkus = [
    {{ sku: "SKU-JKT-{edition}", name: "Apex Carbon Jacket", price: 189 }},
    {{ sku: "SKU-RUN-{edition}", name: "Vector Knit Runner", price: 145 }},
    {{ sku: "SKU-PCK-{edition}", name: "Field Modular Pack 28L", price: 128 }},
  ];
  const listEl = document.createElement("ul");
  listEl.className = "layer-stack-list";
  const summaryEl = document.createElement("p");
  summaryEl.className = "status-msg";

  const redraw = () => {{
    listEl.replaceChildren();
    if (!bag.length) {{
      const li = document.createElement("li");
      li.className = "muted";
      li.textContent = "Your bag is empty — click any quick-add garment above to test live bag subtotals.";
      listEl.appendChild(li);
    }} else {{
      for (const row of bag) {{
        const li = document.createElement("li");
        li.className = "layer-stack-row";
        const span = document.createElement("span");
        span.textContent = `${{row.name}} × ${{row.qty}} — £${{(row.price * row.qty).toLocaleString()}}`;
        const rm = document.createElement("button");
        rm.type = "button";
        rm.className = "btn-ghost";
        rm.textContent = "Remove";
        rm.addEventListener("click", () => {{
          bag = bag.filter((x) => x.sku !== row.sku);
          saveBag(bag);
          redraw();
        }});
        li.append(span, rm);
        listEl.appendChild(li);
      }}
    }}
    const calc = computeBagSummary(bag, promo);
    summaryEl.textContent = `Subtotal £${{calc.subtotal}} · Discount -£${{calc.discount}} · Shipping £${{calc.shipping}} → Total £${{calc.total}}`;
  }};

  for (const sku of sampleSkus) {{
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "filter-chip";
    btn.textContent = `+ ${{sku.name}} (£${{sku.price}})`;
    btn.addEventListener("click", () => {{
      const hit = bag.find((x) => x.sku === sku.sku);
      if (hit) hit.qty += 1;
      else bag.push({{ ...sku, qty: 1 }});
      saveBag(bag);
      redraw();
    }});
    quickRow.appendChild(btn);
  }}

  const promoWrap = document.createElement("div");
  promoWrap.className = "search-bar";
  const promoInput = document.createElement("input");
  promoInput.type = "text";
  promoInput.placeholder = "Promo code (try AUREON10)";
  promoInput.setAttribute("aria-label", "Storefront promo code");
  const promoBtn = document.createElement("button");
  promoBtn.type = "button";
  promoBtn.className = "btn-secondary";
  promoBtn.textContent = "Apply Promo";
  promoBtn.addEventListener("click", () => {{
    promo = promoInput.value;
    redraw();
  }});
  promoWrap.append(promoInput, promoBtn);
  box.append(heading, quickRow, listEl, promoWrap, summaryEl);
  rootEl.appendChild(box);
  redraw();
}}
"""
    if arch == "portfolio":
        return f"""// Bespoke Creative Portfolio Case-Study Storyboard & Year Filter ({tag})
export const ARCHETYPE_MODULE_NAME = "portfolio_storyboard_{tag}";

const CASE_STUDIES = [
  {{ id: "cs1_{edition}", year: 2026, client: "Harbour Arts Trust", discipline: "Brand", metric: "+64% exhibition attendance", notes: "Unified modular grid typography, bilingual wayfinding, and accessible digital catalogue." }},
  {{ id: "cs2_{edition}", year: 2025, client: "Belfast Architectural Press", discipline: "Editorial", metric: "14,000 print & web editions", notes: "High-contrast monograph plates digitized with responsive zoom and keyboard chapter navigation." }},
  {{ id: "cs3_{edition}", year: 2026, client: "Ulster Sound Collective", discipline: "Interactive", metric: "60fps Web Audio showcase", notes: "Real-time reactive soundscape stage built with zero third-party runtime dependencies." }},
  {{ id: "cs4_{edition}", year: 2024, client: "North Channel Roasters", discipline: "Brand", metric: "3.1x online subscription lift", notes: "Tactile packaging hierarchy translated into a light/dark storefront landing experience." }},
];

export function mountArchetypeInteractive(rootEl) {{
  if (!rootEl) return;
  let selectedYear = "All";
  const box = document.createElement("div");
  box.className = "archetype-panel portfolio-storyboard-panel";
  const heading = document.createElement("h3");
  heading.textContent = "{title} · Interactive Case-Study Storyboard";
  const yearBar = document.createElement("div");
  yearBar.className = "filter-row";
  const grid = document.createElement("div");
  grid.className = "catalog-grid";

  const drawCards = () => {{
    grid.replaceChildren();
    const filtered = selectedYear === "All" ? CASE_STUDIES : CASE_STUDIES.filter((c) => String(c.year) === selectedYear);
    for (const cs of filtered) {{
      const card = document.createElement("article");
      card.className = "catalog-card";
      const meta = document.createElement("p");
      meta.className = "eyebrow";
      meta.textContent = `${{cs.year}} · ${{cs.discipline}}`;
      const h4 = document.createElement("h4");
      h4.textContent = cs.client;
      const metric = document.createElement("strong");
      metric.textContent = cs.metric;
      const desc = document.createElement("p");
      desc.className = "muted";
      desc.textContent = cs.notes;
      card.append(meta, h4, metric, desc);
      grid.appendChild(card);
    }}
  }};

  for (const yr of ["All", "2026", "2025", "2024"]) {{
    const b = document.createElement("button");
    b.type = "button";
    b.className = yr === "All" ? "filter-chip is-selected" : "filter-chip";
    b.textContent = yr === "All" ? "All Years" : yr;
    b.addEventListener("click", () => {{
      selectedYear = yr;
      yearBar.querySelectorAll("button").forEach((x) => x.classList.toggle("is-selected", x === b));
      drawCards();
    }});
    yearBar.appendChild(b);
  }}

  box.append(heading, yearBar, grid);
  rootEl.appendChild(box);
  drawCards();
}}
"""
    if arch == "hospitality":
        return f"""// Bespoke Hospitality Table Time-Slot Picker & Seating Zone Planner ({tag})
export const ARCHETYPE_MODULE_NAME = "hospitality_reservations_{tag}";

const EVENING_SLOTS = [
  {{ slot: "17:30", zone: "Main Dining Room", seatsLeft: 8 }},
  {{ slot: "18:45", zone: "Chef's Counter", seatsLeft: 4 }},
  {{ slot: "19:30", zone: "Heated Courtyard", seatsLeft: 6 }},
  {{ slot: "20:15", zone: "Main Dining Room", seatsLeft: 10 }},
  {{ slot: "21:00", zone: "Cellar Vault", seatsLeft: 6 }},
];

export function mountArchetypeInteractive(rootEl) {{
  if (!rootEl) return;
  let pickedSlot = EVENING_SLOTS[0];
  const box = document.createElement("div");
  box.className = "archetype-panel hospitality-booking-panel";
  const heading = document.createElement("h3");
  heading.textContent = "{title} · Evening Seating & Time-Slot Selector";
  const slotRow = document.createElement("div");
  slotRow.className = "filter-row";
  const status = document.createElement("p");
  status.className = "status-msg";

  const refreshSlotNote = () => {{
    status.textContent = `Selected ${{pickedSlot.slot}} · ${{pickedSlot.zone}} (${{pickedSlot.seatsLeft}} seats open) — click Submit Inquiry below to confirm.`;
    const topicInput = document.getElementById("inq-topic");
    if (topicInput) {{
      topicInput.value = `Table Booking ${{pickedSlot.slot}} (${{pickedSlot.zone}})`;
    }}
  }};

  for (const s of EVENING_SLOTS) {{
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = s === pickedSlot ? "filter-chip is-selected" : "filter-chip";
    btn.textContent = `${{s.slot}} · ${{s.zone}}`;
    btn.addEventListener("click", () => {{
      pickedSlot = s;
      slotRow.querySelectorAll("button").forEach((b) => b.classList.toggle("is-selected", b === btn));
      refreshSlotNote();
    }});
    slotRow.appendChild(btn);
  }}

  box.append(heading, slotRow, status);
  rootEl.appendChild(box);
  refreshSlotNote();
}}
"""
    return f"""// Bespoke Tech & AI Architecture Deployment Topology Explorer ({tag})
export const ARCHETYPE_MODULE_NAME = "startup_topology_explorer_{tag}";

const TOPOLOGIES = [
  {{ key: "workstation_{edition}", label: "Single RTX Workstation", vram: "2.32 GiB", latency: "14 ms/tok", cost: "£0 cloud rent", summary: "100% local quantized inference with SQLite WAL state and deterministic AST pre-execution auditing." }},
  {{ key: "lan_mesh_{edition}", label: "Gigabit LAN Multi-Node Swarm", vram: "4× 8 GiB", latency: "59,046 frames/s", cost: "Commodity Ethernet", summary: "36-channel multiplexed synchronization across workstation nodes without InfiniBand lock-in." }},
  {{ key: "edge_fpga_{edition}", label: "Embedded Edge FPGA Module", vram: "1.33 GiB weights", latency: "Sub-15W envelope", cost: "Zero cloud link", summary: "Fail-closed hardware finite-state telemetry receipts for off-grid industrial and sovereign edge AI." }},
];

export function mountArchetypeInteractive(rootEl) {{
  if (!rootEl) return;
  let current = TOPOLOGIES[0];
  const box = document.createElement("div");
  box.className = "archetype-panel startup-topology-panel";
  const heading = document.createElement("h3");
  heading.textContent = "{title} · Interactive Deployment Topology Explorer";
  const tabs = document.createElement("div");
  tabs.className = "filter-row";
  const detail = document.createElement("div");
  detail.className = "scale-kpis";
  const note = document.createElement("p");
  note.className = "muted";

  const drawTopo = () => {{
    detail.replaceChildren();
    for (const [k, v] of [["Memory Footprint", current.vram], ["Throughput / Power", current.latency], ["Infrastructure", current.cost]]) {{
      const cell = document.createElement("div");
      cell.className = "scale-kpi";
      const sp = document.createElement("span");
      sp.className = "scale-kpi-label";
      sp.textContent = k;
      const st = document.createElement("strong");
      st.textContent = v;
      cell.append(sp, st);
      detail.appendChild(cell);
    }}
    note.textContent = current.summary;
  }};

  for (const t of TOPOLOGIES) {{
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = t === current ? "filter-chip is-selected" : "filter-chip";
    btn.textContent = t.label;
    btn.addEventListener("click", () => {{
      current = t;
      tabs.querySelectorAll("button").forEach((b) => b.classList.toggle("is-selected", b === btn));
      drawTopo();
    }});
    tabs.appendChild(btn);
  }}

  box.append(heading, tabs, detail, note);
  rootEl.appendChild(box);
  drawTopo();
}}
"""


def _render_edition_features_js(spec: Dict[str, Any], theme: Dict[str, str], edition: int, tag: str) -> str:
    """Emit genuinely differentiated interactive L4 feature module per website edition (zero carbon copies)."""
    mode = (edition - 1) % 4
    if mode == 0:
        return f"""// Edition v{edition} Interactive Live SLA & Telemetry Ribbon ({tag})
export const EDITION_MODULE_ID = "{tag}_sla_ribbon";
export function mountEditionWidget(rootEl) {{
  if (!rootEl) return;
  const wrap = document.createElement("div");
  wrap.className = "edition-widget edition-v1";
  const h = document.createElement("h3");
  h.textContent = "Live Architecture Status · {theme['badge']}";
  const p = document.createElement("p");
  p.className = "muted";
  p.textContent = "Zero-cloud local SQLite WAL persistence active · Semantic HTML5 landmarks verified · Light/Dark system theme active.";
  wrap.append(h, p);
  rootEl.appendChild(wrap);
}}
"""
    if mode == 1:
        return f"""// Edition v{edition} Interactive Feature Comparison Matrix ({tag})
export const EDITION_MODULE_ID = "{tag}_comparison_matrix";
const TIER_MATRIX = [
  {{ tier: "Starter Local", sla: "99.5%", support: "Async Docs", nodes: "1-5", price: "£199/mo" }},
  {{ tier: "Growth Swarm", sla: "99.9%", support: "Priority UK Team", nodes: "6-25", price: "£499/mo" }},
  {{ tier: "Sovereign Enterprise", sla: "99.99%", support: "Dedicated Architect", nodes: "Unlimited", price: "Custom" }},
];
export function mountEditionWidget(rootEl) {{
  if (!rootEl) return;
  const wrap = document.createElement("div");
  wrap.className = "edition-widget edition-v2";
  const h = document.createElement("h3");
  h.textContent = "Interactive Edition Comparison · {theme['badge']}";
  const tbl = document.createElement("table");
  tbl.className = "edition-table";
  const thead = document.createElement("thead");
  const hr = document.createElement("tr");
  for (const col of ["Plan", "SLA", "Support", "Capacity", "Rate"]) {{
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = col;
    hr.appendChild(th);
  }}
  thead.appendChild(hr);
  const tbody = document.createElement("tbody");
  for (const row of TIER_MATRIX) {{
    const tr = document.createElement("tr");
    for (const val of [row.tier, row.sla, row.support, row.nodes, row.price]) {{
      const td = document.createElement("td");
      td.textContent = val;
      tr.appendChild(td);
    }}
    tbody.appendChild(tr);
  }}
  tbl.append(thead, tbody);
  wrap.append(h, tbl);
  rootEl.appendChild(wrap);
}}
"""
    if mode == 2:
        return f"""// Edition v{edition} Interactive ROI & Efficiency Simulator ({tag})
export const EDITION_MODULE_ID = "{tag}_roi_simulator";
export function mountEditionWidget(rootEl) {{
  if (!rootEl) return;
  const wrap = document.createElement("div");
  wrap.className = "edition-widget edition-v3";
  const h = document.createElement("h3");
  h.textContent = "Interactive Annual Savings Simulator · {theme['badge']}";
  const label = document.createElement("label");
  label.textContent = "Team Size (engineers/operators): ";
  const slider = document.createElement("input");
  slider.type = "range";
  slider.min = "2";
  slider.max = "50";
  slider.value = "10";
  const readout = document.createElement("strong");
  const update = () => {{
    const n = Number(slider.value || 10);
    const saved = n * 4200;
    readout.textContent = ` ${{n}} seats → est. £${{saved.toLocaleString()}}/yr saved vs cloud API lock-in`;
  }};
  slider.addEventListener("input", update);
  update();
  wrap.append(h, label, slider, readout);
  rootEl.appendChild(wrap);
}}
"""
    return f"""// Edition v{edition} Interactive Delivery Roadmap Timeline ({tag})
export const EDITION_MODULE_ID = "{tag}_roadmap_timeline";
const MILESTONES = [
  "Phase 1: Discovery Blueprint & SQLite Schema Lock",
  "Phase 2: Multi-Layer Swarm Module Assembly",
  "Phase 3: Live HTTP + Restart Persistence Back-Testing",
  "Phase 4: Production Rollout & Scale Telemetry Sign-Off",
];
export function mountEditionWidget(rootEl) {{
  if (!rootEl) return;
  const wrap = document.createElement("div");
  wrap.className = "edition-widget edition-v4";
  const h = document.createElement("h3");
  h.textContent = "Staged Delivery Milestones · {theme['badge']}";
  const ol = document.createElement("ol");
  for (const step of MILESTONES) {{
    const li = document.createElement("li");
    li.textContent = step;
    ol.appendChild(li);
  }}
  wrap.append(h, ol);
  rootEl.appendChild(wrap);
}}
"""


def _render_main_js(tag: str) -> str:
    return f"""// Swarm L5 Website Bootstrap Entry ({tag})
import {{ mountArchetypeInteractive }} from "./archetype_module.js";
import {{
  initCatalogControls,
  initEstimator,
  installDialogLightDismissFallback,
  loadAndRenderCatalog,
  renderBuildScaleTelemetry,
  renderFaqs,
}} from "./components.js";
import {{ mountEditionWidget }} from "./edition_features.js";
import {{ initForms, refreshInquiriesAndMetrics }} from "./forms_api.js";
import {{ initRouter, navigateTo }} from "./router.js";
import {{ initThemeAndMotion }} from "./theme_motion.js";

function bootstrapWebsite() {{
  initThemeAndMotion();
  initRouter();
  initCatalogControls();
  initEstimator();
  renderFaqs();
  initForms();
  mountArchetypeInteractive(document.getElementById("archetype-interactive-mount"));
  mountEditionWidget(document.getElementById("edition-feature-mount"));

  const dlg = document.getElementById("item-detail-dialog");
  installDialogLightDismissFallback(dlg);
  const closeBtn = document.getElementById("modal-close-btn");
  if (closeBtn && dlg) closeBtn.addEventListener("click", () => dlg.close());
  const modalInqBtn = document.getElementById("modal-inquire-btn");
  if (modalInqBtn && dlg) {{
    modalInqBtn.addEventListener("click", () => {{
      const topicEl = document.getElementById("inq-topic");
      if (topicEl && modalInqBtn.dataset.topic) {{
        topicEl.value = modalInqBtn.dataset.topic;
      }}
      dlg.close();
      navigateTo("contact", true);
      const nameEl = document.getElementById("inq-name");
      if (nameEl) nameEl.focus();
    }});
  }}

  loadAndRenderCatalog();
  refreshInquiriesAndMetrics();
  renderBuildScaleTelemetry();
}}

if (document.readyState === "loading") {{
  document.addEventListener("DOMContentLoaded", bootstrapWebsite);
}} else {{
  bootstrapWebsite();
}}
"""


def _render_site_html(spec: Dict[str, Any], theme: Dict[str, str], edition: int) -> str:
    title = spec["title"]
    subtitle = spec["label"]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <script>
    try {{
      document.querySelector('meta[name="color-scheme"]').content = localStorage.getItem("color-scheme") ?? "light dark";
    }} catch (e) {{}}
  </script>
  <title>{title} — {subtitle}</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a href="#overview" class="brand" data-route-link="overview">
        <span class="brand-mark" aria-hidden="true">◆</span>
        <span>{title}</span>
      </a>
      <nav aria-label="Primary navigation" class="main-nav">
        <a href="#overview" data-route-link="overview">Overview</a>
        <a href="#catalog" data-route-link="catalog">{spec["nav_label"]}</a>
        <a href="#estimator" data-route-link="estimator">Estimator</a>
        <a href="#contact" data-route-link="contact">Contact</a>
        <a href="#scale" data-route-link="scale">Build Scale</a>
      </nav>
      <button id="btn-theme-toggle" type="button" class="btn-ghost" aria-label="Toggle color scheme">Theme</button>
    </div>
  </header>

  <main>
    <section id="section-overview" class="hero container" data-reveal>
      <div class="hero-copy">
        <p class="eyebrow">{theme["badge"]} · {theme["hero_style"]}</p>
        <h1>{title}</h1>
        <p class="lead">{subtitle} — assembled by Aureon-OS Swarm Builders with live SQLite persistence, responsive light/dark theming, and zero-dependency ES modules.</p>
        <div class="hero-actions">
          <a href="#catalog" class="btn-primary" data-route-link="catalog">{spec["cta_primary"]}</a>
          <a href="#contact" class="btn-secondary" data-route-link="contact">{spec["cta_secondary"]}</a>
        </div>
      </div>
      <div class="hero-metrics" aria-label="Live site metrics">
        <div class="metric-card"><span>Live Views</span><strong id="metric-views">0</strong></div>
        <div class="metric-card"><span>Inquiries Saved</span><strong id="metric-inquiries">0</strong></div>
        <div class="metric-card"><span>Subscribers</span><strong id="metric-subscribers">0</strong></div>
        <div class="metric-card"><span>Edition</span><strong>v{edition}</strong></div>
      </div>
    </section>

    <section id="section-catalog" class="section container" data-reveal>
      <div class="section-head">
        <h2>{spec["nav_label"]}</h2>
        <search>
          <form id="catalog-search-form" class="search-bar" method="GET" action="#catalog">
            <label for="catalog-search-input" class="visually-hidden">Search {spec["nav_label"]}</label>
            <input id="catalog-search-input" name="q" type="search" placeholder="Search {spec["nav_label"].lower()}..." autocorrect="off" autocapitalize="none" spellcheck="false" enterkeyhint="search">
            <button type="submit" class="btn-secondary">Filter</button>
          </form>
        </search>
      </div>
      <div id="category-tabs" class="filter-row" role="group" aria-label="Category filters"></div>
      <p id="catalog-status" class="muted" role="status" aria-live="polite"></p>
      <div id="catalog-grid" class="catalog-grid"></div>
    </section>

    <section id="section-estimator" class="section container" data-reveal>
      <h2>{spec["estimator_title"]}</h2>
      <div class="estimator-grid">
        <div class="panel">
          <div class="field">
            <label for="est-qty">{spec["estimator_unit"]}</label>
            <input id="est-qty" name="qty" type="number" min="1" max="200" value="4">
          </div>
          <div class="field">
            <label for="est-tier">Service Tier</label>
            <select id="est-tier" name="tier">
              <option value="1">Standard Edition (1.0x)</option>
              <option value="1.35">Pro Edition (1.35x)</option>
              <option value="1.8">Enterprise / Bespoke (1.8x)</option>
            </select>
          </div>
          <div class="checkbox-row">
            <input id="est-rush" name="rush" type="checkbox">
            <label for="est-rush">Include Priority SLA &amp; Dedicated Support (+20%)</label>
          </div>
        </div>
        <div class="panel estimate-summary">
          <span class="eyebrow">Estimated Total</span>
          <strong id="est-total-value" class="estimate-number">£0</strong>
          <p id="est-breakdown" class="muted"></p>
          <a href="#contact" class="btn-primary" data-route-link="contact">Attach Estimate to Inquiry</a>
        </div>
      </div>
    </section>

    <section class="section container" data-reveal>
      <h2>Frequently Asked Questions</h2>
      <div id="faq-list" class="faq-list"></div>
    </section>

    <section id="section-contact" class="section container" data-reveal>
      <div class="contact-grid">
        <form id="inquiry-form" class="panel" method="POST" action="/api/inquiries" aria-labelledby="inquiry-heading">
          <h2 id="inquiry-heading">Send an Inquiry</h2>
          <div class="field">
            <label for="inq-name">Full name <span aria-hidden="true">*</span></label>
            <input id="inq-name" name="full_name" type="text" autocomplete="name" required maxlength="100">
          </div>
          <div class="field">
            <label for="inq-email">Email address <span aria-hidden="true">*</span></label>
            <input id="inq-email" name="email" type="email" autocomplete="email" autocorrect="off" autocapitalize="none" spellcheck="false" required maxlength="120">
          </div>
          <div class="field">
            <label for="inq-topic">Topic or selected item</label>
            <input id="inq-topic" name="topic" type="text" maxlength="80" value="General Inquiry">
          </div>
          <div class="field">
            <label for="inq-message">Project or booking details <span aria-hidden="true">*</span></label>
            <textarea id="inq-message" name="message" rows="4" required maxlength="1200"></textarea>
          </div>
          <button type="submit" class="btn-primary">Submit Inquiry</button>
          <p id="inquiry-status" class="status-msg" role="status" aria-live="polite"></p>
        </form>

        <div class="panel">
          <h3>Recent Inquiries (Live SQLite Feed)</h3>
          <div id="recent-inquiries-list" class="inquiries-feed"></div>
          <hr class="divider">
          <form id="subscribe-form" method="POST" action="/api/subscribe" aria-labelledby="sub-heading">
            <h3 id="sub-heading">Newsletter Updates</h3>
            <div class="field">
              <label for="sub-email">Email address <span aria-hidden="true">*</span></label>
              <input id="sub-email" name="sub_email" type="email" autocomplete="email" autocorrect="off" autocapitalize="none" spellcheck="false" required>
            </div>
            <button type="submit" class="btn-secondary">Subscribe</button>
            <p id="subscribe-status" class="status-msg" role="status" aria-live="polite"></p>
          </form>
        </div>
      </div>
    </section>

    <section id="section-scale" class="section container" data-reveal>
      <div id="archetype-interactive-mount" class="panel" style="margin-bottom: 1.25rem;"></div>
      <div id="edition-feature-mount" class="panel" style="margin-bottom: 1.25rem;"></div>
      <h2>Aureon Swarm Build-Scale &amp; Layer-Stack Telemetry</h2>
      <p class="muted">Live structural accounting read directly from this website's materialized files via <code>/api/scale</code>.</p>
      <div id="scale-telemetry-mount" class="panel"></div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <p>© {datetime.now(UTC).year} {title} · Built locally by Aureon-OS Multi-Layer Swarm Builder.</p>
    </div>
  </footer>

  <dialog id="item-detail-dialog" closedby="any" aria-labelledby="modal-item-title">
    <div class="modal-body">
      <p id="modal-item-badge" class="eyebrow"></p>
      <h2 id="modal-item-title">Item Details</h2>
      <p id="modal-item-price" class="modal-price"></p>
      <p id="modal-item-summary"></p>
      <div class="modal-actions">
        <button id="modal-inquire-btn" type="button" class="btn-primary">Inquire About This</button>
        <button id="modal-close-btn" type="button" class="btn-secondary">Close</button>
      </div>
    </div>
  </dialog>

  <script type="module" src="js/main.js"></script>
</body>
</html>
"""


def _render_site_css(theme: Dict[str, str]) -> str:
    acc_l = theme["accent_light"]
    acc_d = theme["accent_dark"]
    return f"""/* Modern Web Guidance Responsive Design System ({theme["id"]}) */
:root {{
  color-scheme: light dark;
  --bg: light-dark(#f8fafc, #0b1120);
  --surface: light-dark(#ffffff, #111827);
  --surface-alt: light-dark(#f1f5f9, #1e293b);
  --text: light-dark(#0f172a, #f8fafc);
  --muted: light-dark(#475569, #94a3b8);
  --border: light-dark(#cbd5e1, #334155);
  --accent: light-dark({acc_l}, {acc_d});
  --accent-contrast: light-dark(#ffffff, #0b1120);
  --radius: 14px;
}}

:root:has(> head > meta[name="color-scheme"][content="dark"]) {{
  color-scheme: dark;
}}

:root:has(> head > meta[name="color-scheme"][content="light"]) {{
  color-scheme: light;
}}

*, *::before, *::after {{
  box-sizing: border-box;
}}

body {{
  margin: 0;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  line-height: 1.6;
  background: var(--bg);
  color: var(--text);
}}

.container {{
  width: min(1140px, 92vw);
  margin-inline: auto;
}}

.visually-hidden {{
  position: absolute;
  clip-path: inset(50%);
  overflow: hidden;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  border: 0;
  white-space: nowrap;
}}

.site-header {{
  position: sticky;
  top: 0;
  z-index: 20;
  background: color-mix(in srgb, var(--surface) 92%, transparent);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}}

.header-inner {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding-block: 0.9rem;
  flex-wrap: wrap;
}}

.brand {{
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 800;
  text-decoration: none;
  color: var(--text);
}}

.brand-mark {{
  color: var(--accent);
}}

.main-nav {{
  display: flex;
  gap: 0.9rem;
  flex-wrap: wrap;
}}

.main-nav a {{
  color: var(--muted);
  text-decoration: none;
  font-weight: 600;
  padding: 0.35rem 0.6rem;
  border-radius: 8px;
}}

.main-nav a.is-active,
.main-nav a:hover {{
  color: var(--accent);
  background: var(--surface-alt);
}}

.hero {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
  gap: 2rem;
  align-items: center;
  padding-block: 3.5rem 2.5rem;
}}

.eyebrow {{
  font-size: 0.82rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--accent);
  margin: 0 0 0.5rem;
}}

h1 {{
  font-size: clamp(2rem, 4vw, 3.2rem);
  line-height: 1.12;
  margin: 0 0 0.9rem;
}}

.lead {{
  color: var(--muted);
  font-size: 1.08rem;
  margin: 0 0 1.5rem;
}}

.hero-actions {{
  display: flex;
  gap: 0.8rem;
  flex-wrap: wrap;
}}

.hero-metrics {{
  display: grid;
  grid-template-columns: repeat(2, minmax(120px, 1fr));
  gap: 1rem;
}}

.metric-card, .panel, .catalog-card {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem;
}}

.metric-card span {{
  display: block;
  font-size: 0.82rem;
  color: var(--muted);
}}

.metric-card strong {{
  font-size: 1.75rem;
  color: var(--accent);
}}

.section {{
  padding-block: 2.4rem;
}}

.section-head {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}}

.search-bar {{
  display: flex;
  gap: 0.5rem;
}}

.filter-row {{
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}}

.filter-chip {{
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  padding: 0.45rem 0.9rem;
  border-radius: 999px;
  font-weight: 600;
  cursor: pointer;
}}

.filter-chip.is-selected {{
  background: var(--accent);
  color: var(--accent-contrast);
  border-color: var(--accent);
}}

.catalog-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(265px, 1fr));
  gap: 1.15rem;
}}

.card-top, .card-footer {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
}}

.pill {{
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--accent);
  background: var(--surface-alt);
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
}}

.badge-status {{
  font-size: 0.78rem;
  color: var(--muted);
}}

.card-title {{
  margin: 0.75rem 0 0.4rem;
}}

.card-summary {{
  color: var(--muted);
  margin: 0 0 1rem;
  font-size: 0.94rem;
}}

.card-price {{
  font-size: 1.15rem;
}}

.estimator-grid, .contact-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 1.25rem;
}}

.estimate-summary {{
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0.65rem;
}}

.estimate-number {{
  font-size: 2.5rem;
  color: var(--accent);
}}

.field {{
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  margin-block-end: 1rem;
}}

.checkbox-row {{
  display: flex;
  align-items: center;
  gap: 0.55rem;
}}

input, select, textarea {{
  font: inherit;
  font-size: max(1rem, 1em);
  padding: 0.65rem 0.8rem;
  min-height: 48px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface-alt);
  color: var(--text);
}}

input:user-invalid, textarea:user-invalid {{
  border-color: #dc2626;
}}

input:focus-visible, select:focus-visible, textarea:focus-visible, button:focus-visible, a:focus-visible {{
  outline: 3px solid var(--accent);
  outline-offset: 2px;
}}

.btn-primary, .btn-secondary, .btn-ghost {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font: inherit;
  font-weight: 700;
  min-height: 44px;
  padding: 0.55rem 1.1rem;
  border-radius: 10px;
  text-decoration: none;
  cursor: pointer;
  border: 1px solid transparent;
}}

.btn-primary {{
  background: var(--accent);
  color: var(--accent-contrast);
}}

.btn-secondary {{
  background: var(--surface-alt);
  color: var(--text);
  border-color: var(--border);
}}

.btn-ghost {{
  background: transparent;
  color: var(--text);
  border-color: var(--border);
}}

.faq-list {{
  display: grid;
  gap: 0.75rem;
}}

.faq-item {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 0.9rem 1.1rem;
}}

.faq-question {{
  font-weight: 700;
  cursor: pointer;
}}

.faq-answer {{
  color: var(--muted);
  margin: 0.6rem 0 0;
}}

.inquiries-feed {{
  display: grid;
  gap: 0.75rem;
  margin-bottom: 1rem;
}}

.inquiry-row {{
  padding: 0.75rem;
  border-radius: 10px;
  background: var(--surface-alt);
}}

.inquiry-row p {{
  margin: 0.35rem 0 0;
}}

.divider {{
  border: 0;
  border-top: 1px solid var(--border);
  margin-block: 1.25rem;
}}

.scale-kpis {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 0.75rem;
  margin-bottom: 1rem;
}}

.scale-kpi {{
  background: var(--surface-alt);
  padding: 0.75rem;
  border-radius: 10px;
}}

.scale-kpi-label {{
  display: block;
  font-size: 0.78rem;
  color: var(--muted);
}}

.layer-stack-list {{
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.45rem;
}}

.layer-stack-row {{
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.5rem 0.75rem;
  border-radius: 8px;
  background: var(--surface-alt);
  flex-wrap: wrap;
}}

.muted {{
  color: var(--muted);
}}

.status-msg {{
  margin-top: 0.65rem;
  font-weight: 600;
  color: var(--accent);
}}

.site-footer {{
  border-top: 1px solid var(--border);
  padding-block: 1.8rem;
  margin-top: 2rem;
  color: var(--muted);
}}

dialog:modal {{
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--text);
  max-width: min(520px, 92vw);
  padding: 1.5rem;
  overscroll-behavior: contain;
}}

dialog::backdrop {{
  background: rgba(2, 6, 23, 0.6);
  backdrop-filter: blur(4px);
  overflow: hidden;
  overscroll-behavior: contain;
}}

.modal-price {{
  font-size: 1.6rem;
  font-weight: 800;
  color: var(--accent);
  margin: 0.25rem 0 0.75rem;
}}

.modal-actions {{
  display: flex;
  gap: 0.75rem;
  margin-top: 1.25rem;
}}

[data-reveal] {{
  opacity: 0;
  transform: translateY(14px);
  transition: opacity 0.35s ease, transform 0.35s ease;
}}

[data-reveal].is-visible {{
  opacity: 1;
  transform: none;
}}

@media (prefers-reduced-motion: reduce) {{
  [data-reveal] {{
    opacity: 1;
    transform: none;
    transition: none;
  }}
}}
"""


def _render_site_launcher_py(title: str) -> str:
    return f'''"""One-command localhost launcher for {title} Website."""

from __future__ import annotations

from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

APP_ROOT = Path(__file__).resolve().parent


def main() -> None:
    port = 8780
    for cand in (8780, 8781, 8782, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", cand))
                port = int(s.getsockname()[1])
                break
            except OSError:
                continue
    proc = subprocess.Popen(
        [sys.executable, str(APP_ROOT / "backend" / "server.py"), "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(APP_ROOT),
    )
    url = f"http://127.0.0.1:{{port}}/"
    for _ in range(30):
        try:
            with urllib.request.urlopen(f"{{url}}api/health", timeout=1.0) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.1)
    print(f"{title} live at {{url}} (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()


if __name__ == "__main__":
    main()
'''


def _render_site_backtest_py(slug: str) -> str:
    return f'''"""Automated Live HTTP + SQLite WAL Restart Persistence Back-Test for {slug}."""

from __future__ import annotations

import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

APP_ROOT = Path(__file__).resolve().parents[1]


def _pick_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _req(url: str, method: str = "GET", body: dict | None = None) -> tuple[int, str]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {{"Content-Type": "application/json"}} if data is not None else {{}}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=4.0) as resp:
        return int(resp.status), resp.read().decode("utf-8", errors="ignore")


def _start_srv(port: int, db_path: Path) -> subprocess.Popen:
    proc = subprocess.Popen(
        [sys.executable, str(APP_ROOT / "backend" / "server.py"), "--host", "127.0.0.1", "--port", str(port), "--db", str(db_path)],
        cwd=str(APP_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(40):
        try:
            code, _ = _req(f"http://127.0.0.1:{{port}}/api/health")
            if code == 200:
                return proc
        except Exception:
            time.sleep(0.08)
    raise RuntimeError("website server failed to start")


def main() -> None:
    passed = 0
    total = 8
    restart_ok = False
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "backtest_site.db"
        port1 = _pick_port()
        p1 = _start_srv(port1, db_path)
        try:
            c1, b1 = _req(f"http://127.0.0.1:{{port1}}/api/health")
            if c1 == 200 and json.loads(b1).get("ok"):
                passed += 1
            c2, b2 = _req(f"http://127.0.0.1:{{port1}}/")
            if c2 == 200 and "<dialog" in b2 and 'closedby="any"' in b2:
                passed += 1
            c3, b3 = _req(f"http://127.0.0.1:{{port1}}/js/main.js")
            if c3 == 200 and "bootstrapWebsite" in b3:
                passed += 1
            c4, b4 = _req(f"http://127.0.0.1:{{port1}}/api/catalog")
            if c4 == 200 and len(json.loads(b4).get("items") or []) >= 4:
                passed += 1
            c5, b5 = _req(
                f"http://127.0.0.1:{{port1}}/api/inquiries",
                method="POST",
                body={{"full_name": "Gary Leckey", "email": "gary@aureon.local", "topic": "Swarm Test", "message": "Live persistence verification.", "estimated_total": 1200}},
            )
            if c5 == 201 and json.loads(b5).get("ok"):
                passed += 1
            c6, b6 = _req(
                f"http://127.0.0.1:{{port1}}/api/subscribe",
                method="POST",
                body={{"email": "updates@aureon.local"}},
            )
            if c6 == 201 and json.loads(b6).get("ok"):
                passed += 1
            c7, b7 = _req(
                f"http://127.0.0.1:{{port1}}/api/pageview",
                method="POST",
                body={{"route": "/catalog"}},
            )
            if c7 == 200 and int(json.loads(b7).get("total_views") or 0) >= 1:
                passed += 1
        finally:
            p1.terminate()
            p1.wait(timeout=5)

        # Full server restart persistence check!
        port2 = _pick_port()
        p2 = _start_srv(port2, db_path)
        try:
            c8, b8 = _req(f"http://127.0.0.1:{{port2}}/api/inquiries")
            rows = json.loads(b8).get("inquiries") or []
            if c8 == 200 and any(r.get("email") == "gary@aureon.local" for r in rows):
                passed += 1
                restart_ok = True
        finally:
            p2.terminate()
            p2.wait(timeout=5)

    print(json.dumps({{"ok": passed == total, "passed": passed, "total": total, "restart_persistence_verified": restart_ok}}))
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
'''


def _audit_py_files(paths: Sequence[Path]) -> Dict[str, Any]:
    violations: List[str] = []
    for p in paths:
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            violations.append(f"{p.name}:SyntaxError:{exc}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                violations.append(f"{p.name}:forbidden_call:{node.func.id}")
    return {"ok": len(violations) == 0, "violations": violations}


def _check_js_all(paths: Sequence[Path]) -> Dict[str, Any]:
    node = shutil.which("node")
    if not node:
        return {"ok": True, "checked": 0, "total": len(paths), "status": "skipped_node_absent"}
    passed = 0
    for p in paths:
        proc = subprocess.run([node, "--check", str(p)], capture_output=True, text=True, timeout=6.0, check=False)
        if proc.returncode != 0:
            return {"ok": False, "checked": passed, "total": len(paths), "status": f"FAIL ({p.name}): {(proc.stderr or proc.stdout).strip()[:160]}"}
        passed += 1
    return {"ok": True, "checked": passed, "total": len(paths), "status": f"PASS ({passed}/{len(paths)})"}


def build_swarm_website(
    prompt: str,
    *,
    prior_turns: List[Dict[str, str]] | None = None,
    output_root: Path | None = None,
    allow_network: bool = False,
) -> Dict[str, Any]:
    """Assemble a complete multi-layer interactive website via parallel-staged Swarm Builder Drones + Market/Borg Intelligence."""
    from aureon.intelligence.market_competitor_scanner import (
        format_market_research_markdown,
        scan_market_and_competitors,
    )

    t0 = time.perf_counter()
    spec = detect_website_archetype(prompt)
    mkt_rep = scan_market_and_competitors(
        prompt,
        domain="website",
        allow_network=allow_network,
        assimilate_to_borg=True,
    )
    apps_root = Path(output_root) if output_root is not None else (REPO_ROOT / "state" / "apps")
    apps_root.mkdir(parents=True, exist_ok=True)

    plan = plan_unique_creation(
        kind="website",
        base_slug=spec["base_slug"],
        theme=spec["key"],
        genre="website",
        primary_symbol=spec["base_slug"],
        prior_turns=prior_turns,
        apps_root=apps_root,
    )
    slug = str(plan["unique_slug"])
    edition = int(plan["edition"])
    priors = list(plan.get("priors") or [])
    theme = _EDITION_THEMES[(edition - 1) % len(_EDITION_THEMES)]
    tag = f"{slug}_ed{edition}_{theme['id']}"
    base_dir = apps_root / slug
    for sub in ("backend", "frontend/js", "tests", "data"):
        (base_dir / sub).mkdir(parents=True, exist_ok=True)
    rel_dir = (
        str(base_dir.relative_to(REPO_ROOT)).replace("\\", "/")
        if str(base_dir.resolve()).startswith(str(REPO_ROOT.resolve()))
        else str(base_dir).replace("\\", "/")
    )

    orchestrator = SwarmAssemblyOrchestrator(
        system_kind="website",
        title=spec["title"],
        project_dir=base_dir,
        max_workers=4,
    )

    def _drone_schema() -> Dict[str, Any]:
        (base_dir / "backend" / "__init__.py").write_text('"""Website backend package."""\n', encoding="utf-8")
        (base_dir / "backend" / "database.py").write_text(_render_site_database_py(spec), encoding="utf-8")
        bp = {
            "schema": "aureon.swarm_website_blueprint.v1",
            "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "raw_prompt": prompt,
            "slug": slug,
            "edition": edition,
            "theme_variant": theme["id"],
            "archetype": spec["key"],
            "title": spec["title"],
            "project_dir": rel_dir,
            "market_domain": mkt_rep.get("domain"),
            "borg_assimilation": mkt_rep.get("borg_assimilation"),
        }
        (base_dir / "blueprint.json").write_text(json.dumps(bp, indent=2), encoding="utf-8")
        (base_dir / "schematic.json").write_text(json.dumps(bp, indent=2), encoding="utf-8")
        (base_dir / "market_research.json").write_text(json.dumps(mkt_rep, indent=2), encoding="utf-8")
        return {"ok": True, "files": ["backend/__init__.py", "backend/database.py", "blueprint.json", "schematic.json", "market_research.json"]}

    def _drone_core_router() -> Dict[str, Any]:
        (base_dir / "frontend" / "js" / "site_config.js").write_text(_render_site_config_js(spec, theme, edition, tag), encoding="utf-8")
        (base_dir / "frontend" / "js" / "router.js").write_text(_render_router_js(tag), encoding="utf-8")
        return {"ok": True, "files": ["frontend/js/site_config.js", "frontend/js/router.js"]}

    def _drone_backend_api() -> Dict[str, Any]:
        (base_dir / "backend" / "server.py").write_text(_render_site_server_py(spec, slug), encoding="utf-8")
        (base_dir / "launch_website.py").write_text(_render_site_launcher_py(spec["title"]), encoding="utf-8")
        return {"ok": True, "files": ["backend/server.py", "launch_website.py"]}

    def _drone_systems() -> Dict[str, Any]:
        (base_dir / "frontend" / "js" / "components.js").write_text(_render_components_js(tag), encoding="utf-8")
        (base_dir / "frontend" / "js" / "forms_api.js").write_text(_render_forms_api_js(tag), encoding="utf-8")
        (base_dir / "frontend" / "js" / "theme_motion.js").write_text(_render_theme_motion_js(tag), encoding="utf-8")
        (base_dir / "frontend" / "js" / "archetype_module.js").write_text(_render_archetype_module_js(spec, edition, tag), encoding="utf-8")
        (base_dir / "frontend" / "js" / "edition_features.js").write_text(_render_edition_features_js(spec, theme, edition, tag), encoding="utf-8")
        return {
            "ok": True,
            "files": [
                "frontend/js/components.js",
                "frontend/js/forms_api.js",
                "frontend/js/theme_motion.js",
                "frontend/js/archetype_module.js",
                "frontend/js/edition_features.js",
            ],
        }

    def _drone_ui() -> Dict[str, Any]:
        (base_dir / "frontend" / "index.html").write_text(_render_site_html(spec, theme, edition), encoding="utf-8")
        (base_dir / "frontend" / "styles.css").write_text(_render_site_css(theme), encoding="utf-8")
        (base_dir / "frontend" / "js" / "main.js").write_text(_render_main_js(tag), encoding="utf-8")
        return {"ok": True, "files": ["frontend/index.html", "frontend/styles.css", "frontend/js/main.js"]}

    def _drone_qa() -> Dict[str, Any]:
        bt_py = base_dir / "tests" / "test_website_backtest.py"
        bt_py.write_text(_render_site_backtest_py(slug), encoding="utf-8")
        sec = _audit_py_files([base_dir / "backend" / "database.py", base_dir / "backend" / "server.py", base_dir / "launch_website.py", bt_py])
        js_files = sorted((base_dir / "frontend" / "js").glob("*.js"))
        js_chk = _check_js_all(js_files)
        bt_ok = False
        bt_passed = 0
        bt_total = 8
        restart_ok = False
        bt_err = ""
        if sec["ok"] and js_chk["ok"]:
            proc = subprocess.run([sys.executable, str(bt_py)], cwd=str(base_dir), capture_output=True, text=True, timeout=25.0, check=False)
            if proc.returncode == 0 and proc.stdout.strip():
                doc = json.loads(proc.stdout.strip().splitlines()[-1])
                bt_ok = bool(doc.get("ok"))
                bt_passed = int(doc.get("passed") or 0)
                bt_total = int(doc.get("total") or 8)
                restart_ok = bool(doc.get("restart_persistence_verified"))
            else:
                bt_err = (proc.stderr or proc.stdout or "backtest_failed")[:240]
        return {
            "ok": bool(sec["ok"] and js_chk["ok"] and bt_ok),
            "files": ["tests/test_website_backtest.py"],
            "security_audit_ok": sec["ok"],
            "security_violations": sec["violations"],
            "js_syntax_ok": js_chk["ok"],
            "js_syntax_status": js_chk["status"],
            "backtest_ok": bt_ok,
            "backtest_passed": bt_passed,
            "backtest_total": bt_total,
            "restart_persistence_verified": restart_ok,
            "error": bt_err,
        }

    swarm_exec = orchestrator.execute_waves([
        SwarmDroneTask("drone_schema_architect", "L1", "SQLite WAL 4-table schema & site blueprint", 1, _drone_schema),
        SwarmDroneTask("drone_core_router", "L3", "Domain site config & multi-view SPA router", 1, _drone_core_router),
        SwarmDroneTask("drone_backend_api", "L2", "Threaded REST API server & localhost launcher", 2, _drone_backend_api),
        SwarmDroneTask("drone_systems_mechanics", "L4", "Catalog filter, quote estimator, forms API & theme toggle", 2, _drone_systems),
        SwarmDroneTask("drone_ui_design", "L5", "Semantic HTML5, responsive light/dark CSS3 & entry module", 2, _drone_ui),
        SwarmDroneTask("drone_qa_integrator", "L6", "Stage-0 AST, 6-module node check & 8/8 HTTP restart back-test", 3, _drone_qa),
    ])

    qa_out = (swarm_exec.get("outputs") or {}).get("drone_qa_integrator") or {}
    # Fingerprint the domain-specific core + archetype + edition JS modules for anti-clone verification
    combined_src = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in [
            base_dir / "frontend" / "js" / "site_config.js",
            base_dir / "frontend" / "js" / "archetype_module.js",
            base_dir / "frontend" / "js" / "edition_features.js",
            base_dir / "frontend" / "index.html",
        ]
        if p.is_file()
    )
    novelty = verify_not_carbon_copy(
        combined_src,
        priors,
        lang="javascript",
        edition=edition,
        variant_id=theme["id"],
        unique_slug=slug,
        mutations_applied=[f"edition_v{edition}", theme["id"], f"archetype_{spec['key']}"],
    )

    scale_report, swarm_report, scale_md = finalize_workspace_swarm_and_scale(
        base_dir,
        system_kind="website",
        title=spec["title"],
        prompt=prompt,
        slug=slug,
        allow_network=allow_network,
        drones_override=swarm_exec["drones"],
        execution_mode="staged_parallel_waves",
        elapsed_ms=int((time.perf_counter() - t0) * 1000),
    )

    seams_ok = bool((scale_report.get("puzzle_seams") or {}).get("ok", True))
    ok_all = bool(qa_out.get("ok") and seams_ok and not novelty.is_carbon_copy)
    if qa_out.get("ok"):
        record_creation(
            kind="website",
            slug=slug,
            title=spec["title"],
            code=combined_src,
            prompt=prompt,
            theme=spec["key"],
            genre="website",
            primary_symbol=slug,
            edition=edition,
            variant_id=theme["id"],
            artifact_path=rel_dir,
            lang="javascript",
            apps_root=apps_root,
        )

    launch_rec: Dict[str, Any] | None = None
    if ok_all and re.search(r"\b(?:open|launch|run|show)\s+(?:it\s+)?(?:in\s+(?:a\s+)?(?:new\s+)?window|live|now)\b", prompt or "", re.I):
        from aureon.intelligence.fullstack_builder import launch_fullstack_app_live

        launch_rec = launch_fullstack_app_live(base_dir, user_request=prompt)

    sim_pct = round(novelty.max_similarity * 100.0, 1)
    nov_line = (
        f"`PASS (UNIQUE · Ed. {edition} · {theme['id']})` — searched `{novelty.prior_creations_searched}` prior creation(s)"
        + (f", closest prior `{novelty.closest_prior_slug}` at `{sim_pct}%` similarity (< 85% gate)" if novelty.closest_prior_slug else ", first original website architecture")
    )
    lines = [
        f"## {spec['title']} — Swarm-Built Multi-Layer Interactive Website Verified",
        f"*{spec['label']} · Theme: `{theme['badge']}` · Workspace: `{rel_dir}/`*",
        "",
        scale_md,
        "",
        format_market_research_markdown(mkt_rep),
        "",
        "### Verification & Persistence Receipt",
        f"- **Novelty & Anti-Clone Audit:** {nov_line}",
        f"- **Stage-0 Security AST Audit:** `{'PASS' if qa_out.get('security_audit_ok') else 'FAIL'}` · **ES Modules (`node --check`):** `{qa_out.get('js_syntax_status', 'PASS')}`",
        f"- **Live HTTP + SQLite Restart Back-Test:** `{'PASS' if qa_out.get('backtest_ok') else 'FAIL'}` (`{qa_out.get('backtest_passed', 0)}/{qa_out.get('backtest_total', 8)}` · restart persistence=`{qa_out.get('restart_persistence_verified')}`)",
    ]
    if launch_rec:
        lines.extend(["", f"**Live Website Status:** {launch_rec.get('summary')}"])
    else:
        lines.extend(["", f"*(Reply **`open it in a new window`** or run `python {rel_dir}/launch_website.py` to launch `{spec['title']}` live in your browser!)*"])

    return {
        "ok": ok_all,
        "slug": slug,
        "edition": edition,
        "variant_id": theme["id"],
        "archetype": spec["key"],
        "title": spec["title"],
        "project_dir": rel_dir,
        "scale_telemetry": scale_report,
        "swarm_assembly": swarm_report,
        "market_research": mkt_rep,
        "borg_assimilation": mkt_rep.get("borg_assimilation"),
        "novelty_audit": novelty.to_dict(),
        "backtest_receipt": qa_out,
        "launch_receipt": launch_rec,
        "reply": "\n".join(lines),
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "orders": 0,
        "observation_only": True,
    }


__all__ = [
    "build_swarm_website",
    "detect_website_archetype",
    "is_website_prompt",
]
