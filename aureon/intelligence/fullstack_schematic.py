#!/usr/bin/env python3
"""Multi-Stack Full-Stack Breakdown Schematic & Knowledge-Gap Assimilation Engine.

When a user asks Aureon-OS to build a full-stack application or SaaS system on their
computer (for example: "build me a full CRM system as an app on my computer",
"build an inventory SaaS dashboard", "create a project management Kanban web app",
or "build a Python + Rust + Vite analytics app"), this engine:

  1. Probes REAL locally installed polyglot toolchains (`python`, `sqlite3`, `node`,
     `npm`, `npx`, `rustc`, `cargo`, `git`).
  2. Performs a transparent self-knowledge audit:
       - What knowledge, skills, tools & runtimes Aureon ALREADY HAS
       - What Aureon DOES NOT HAVE (gaps to fill or scaffold)
       - WHERE to find & assimilate missing knowledge (Internet Layer 01 APIs,
         GitHub OSS ecosystem, Live WebSockets/SSE wires, Dynamic Dictionary/Lexicon,
         Borg-Replicator skill assimilation & 64-bit Godel-Prime Mycelia).
  3. Produces an explicit Polyglot Stack Decision (Python + SQLite backend, Vite-ready
     modern SPA UI dashboard, and Rust companion crate when requested/beneficial).
  4. Executes bounded live knowledge assimilation (respecting `allow_network` and
     Stage-0 governance) and folds assimilated findings into 64-bit Godel-Prime Mycelia.
  5. Outputs a complete machine-verifiable `FullStackBreakdownSchematic` ready for
     project materialization, automated back-testing, restart re-run verification,
     and live local launch (`orders=0`, `observation_only=True`).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Dict, List, Sequence

_FULLSTACK_APP_RE = re.compile(
    r"(?:"
    r"\b(?:build|make|create|develop|code|design|generate|spin\s+up|architect)\b[^.?!]{0,95}"
    r"\b(?:crm(?:\s+(?:system|app|platform|software|dashboard|saas))?|"
    r"saas(?:\s+(?:app|system|platform|dashboard|product))?|"
    r"full[- ]?stack(?:\s+(?:app|web\s+app|system|dashboard|platform))?|"
    r"erp(?:\s+(?:system|app))?|"
    r"inventory\s+(?:management|system|app|tracker|dashboard)|"
    r"invoice|billing\s+(?:system|app|dashboard)|"
    r"project\s+management\s+(?:app|system|dashboard|tool)|"
    r"kanban\s+(?:board|app|system|dashboard)|"
    r"helpdesk|ticketing\s+(?:system|app)|"
    r"booking\s+(?:system|app|platform)|"
    r"web\s+app(?:lication)?(?:\s+with\s+(?:backend|frontend|database|dashboard))?|"
    r"dashboard\s+app|admin\s+dashboard|business\s+app)\b"
    r"|\b(?:backend|frontend|vite|rust)\b[^.?!]{0,80}\b(?:crm|saas|dashboard|web\s+app|full[- ]?stack|database|api)\b"
    r")",
    re.I,
)

_NON_FULLSTACK_RE = re.compile(
    r"\b(?:short\s+story|poem|screenplay|novel|what\s+is\s+(?:a\s+)?crm|define\s+crm|explain\s+saas|"
    r"read\s+\.env|alpaca_secret|spot\s+prices?)\b",
    re.I,
)


def is_fullstack_app_prompt(prompt: str) -> bool:
    """Return True when the user asks Aureon to build a multi-tier full-stack/SaaS app."""
    raw = str(prompt or "").strip()
    if not raw or _NON_FULLSTACK_RE.search(raw):
        return False
    # Never steal pure explainer questions without creation verbs
    low = raw.lower()
    if re.match(r"^\s*(?:what\s+is|define|explain|who\s+invented|history\s+of)\b", low) and not re.search(
        r"\b(?:build|make|create|develop|code)\b", low
    ):
        return False
    return bool(_FULLSTACK_APP_RE.search(raw))


def _cmd_version(executable: str, args: Sequence[str] = ("--version",)) -> str:
    try:
        proc = subprocess.run(
            [executable, *args],
            capture_output=True,
            text=True,
            timeout=3.0,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return out[0][:80] if out else "available"
    except Exception:
        return "available"


def probe_local_toolchains() -> Dict[str, Dict[str, Any]]:
    """Honest live probe of installed polyglot runtimes on this machine."""
    try:
        from aureon.cli.studio_web_ui import ensure_compiler_path

        ensure_compiler_path()
    except Exception:
        pass
    tools: Dict[str, Dict[str, Any]] = {
        "python": {
            "installed": True,
            "path": sys.executable,
            "version": f"Python {platform.python_version()}",
        },
        "sqlite3": {
            "installed": True,
            "path": "stdlib:sqlite3",
            "version": f"SQLite {sqlite3.sqlite_version}",
        },
    }
    for name in (
        "node", "npm", "npx", "tsc", "rustc", "cargo", "gcc", "g++", "clang", "cmake",
        "go", "zig", "dotnet", "javac", "lua", "ruby", "elixir", "gleam", "odin",
        "julia", "perl", "Rscript", "php", "deno", "bun", "git",
    ):
        found = shutil.which(name)
        if found:
            ver_args = ("version",) if name in ("go", "zig", "odin") else ("-version",) if name == "javac" else ("--version",)
            ver = _cmd_version(found, ver_args) if name not in ("npm", "npx", "tsc", "elixir") else "installed"
            tools[name] = {"installed": True, "path": found, "version": ver}
        else:
            tools[name] = {"installed": False, "path": None, "version": None}
    return tools


# Domain vertical blueprints for multi-file full-stack SaaS applications
VERTICAL_SPECS: Dict[str, Dict[str, Any]] = {
    "crm": {
        "key": "crm",
        "title": "Aureon CRM Studio",
        "subtitle": "Customer Relationship & Sales Pipeline SaaS",
        "slug": "aureon_crm_app",
        "primary_plural": "Contacts",
        "primary_singular": "Contact",
        "pipeline_plural": "Deals",
        "pipeline_singular": "Deal",
        "stages": ["Lead", "Qualified", "Proposal", "Won"],
        "entity_fields": ["name", "company", "email", "phone", "status", "owner"],
        "pipeline_fields": ["title", "account", "value_usd", "stage", "probability", "owner"],
        "seed_records": [
            ("Aoife Gallagher", "Harbour Precision Engineering", "aoife@harbourprecision.co.uk", "+44 28 9011 2201", "Active", "Gary"),
            ("Liam McAllister", "Lagan Robotics Ltd", "liam@laganrobotics.io", "+44 28 9044 8812", "Active", "Gary"),
            ("Niamh O'Connor", "Celtic Grid Energy", "niamh@celticgrid.co.uk", "+44 28 9077 3340", "Prospect", "Sarah"),
            ("Callum Reid", "North Channel Photonics", "callum@ncphotonics.uk", "+44 28 9022 5590", "Customer", "Sarah"),
        ],
        "seed_pipeline": [
            ("Edge AI Telemetry Suite — 25 Nodes", "Harbour Precision Engineering", 48000, "Proposal", 75, "Gary"),
            ("Autonomous QC Vision Rollout", "Lagan Robotics Ltd", 92500, "Qualified", 55, "Gary"),
            ("Substation Predictive Maintenance", "Celtic Grid Energy", 135000, "Lead", 30, "Sarah"),
            ("Enterprise Annual Support Renewal", "North Channel Photonics", 64000, "Won", 100, "Sarah"),
        ],
        "seed_activities": [
            ("Discovery Call", "Harbour Precision Engineering — scoped 25 edge inference gateways", "Gary"),
            ("Technical Demo", "Lagan Robotics Ltd — verified live local SQLite + REST latency", "Gary"),
            ("Contract Signed", "North Channel Photonics — annual enterprise license closed", "Sarah"),
        ],
        "keywords": ("crm", "customer relationship", "sales pipeline", "leads", "deals", "contacts"),
    },
    "inventory": {
        "key": "inventory",
        "title": "Aureon Inventory Control",
        "subtitle": "Stock, Warehouse & Supplier SaaS",
        "slug": "aureon_inventory_app",
        "primary_plural": "Products",
        "primary_singular": "Product",
        "pipeline_plural": "Purchase Orders",
        "pipeline_singular": "Order",
        "stages": ["Requested", "Ordered", "In Transit", "Received"],
        "entity_fields": ["name", "company", "email", "phone", "status", "owner"],
        "pipeline_fields": ["title", "account", "value_usd", "stage", "probability", "owner"],
        "seed_records": [
            ("FPGA Edge Compute Module X1", "SKU-FPGA-101", "ops@ulstersilicon.uk", "Stock: 42", "In Stock", "Ops"),
            ("24GHz Chirp Transceiver Kit", "SKU-RF-204", "supply@belfastmicrowave.uk", "Stock: 7", "Low Stock", "Ops"),
            ("Industrial DIN-Rail PSU 48V", "SKU-PWR-309", "orders@celticpower.co.uk", "Stock: 118", "In Stock", "Warehouse"),
        ],
        "seed_pipeline": [
            ("Restock 50x Chirp Transceiver Kits", "Belfast Microwave Ltd", 18500, "Ordered", 80, "Ops"),
            ("Q2 Enclosure Fabrication Batch", "Antrim CNC Works", 24200, "In Transit", 90, "Warehouse"),
            ("PCB Assembly Run #14", "Ulster Silicon", 41000, "Received", 100, "Ops"),
        ],
        "seed_activities": [
            ("Low Stock Alert", "24GHz Chirp Transceiver Kit dropped below threshold (7 units)", "System"),
            ("Shipment Received", "PCB Assembly Run #14 checked into Bay 3", "Warehouse"),
        ],
        "keywords": ("inventory", "warehouse", "stock", "sku", "erp", "supply chain"),
    },
    "project_kanban": {
        "key": "project_kanban",
        "title": "Aureon Sprint & Project Studio",
        "subtitle": "Agile Project Management & Kanban SaaS",
        "slug": "aureon_project_kanban_app",
        "primary_plural": "Members",
        "primary_singular": "Member",
        "pipeline_plural": "Work Items",
        "pipeline_singular": "Task",
        "stages": ["Backlog", "In Progress", "Review", "Done"],
        "entity_fields": ["name", "company", "email", "phone", "status", "owner"],
        "pipeline_fields": ["title", "account", "value_usd", "stage", "probability", "owner"],
        "seed_records": [
            ("Gary Leckey", "Systems Architecture", "gary@aureon.local", "Lead", "Active", "Core"),
            ("Maya Patel", "Frontend & Vite UI", "maya@aureon.local", "Senior", "Active", "UI"),
            ("Owen Gallagher", "Rust & Performance", "owen@aureon.local", "Senior", "Active", "Core"),
        ],
        "seed_pipeline": [
            ("SQLite WAL Persistence + REST CRUD", "Backend Platform", 8, "Done", 100, "Gary"),
            ("Vite Responsive Kanban & Search UI", "Frontend Studio", 5, "In Progress", 65, "Maya"),
            ("Rust Scoring Micro-Kernel Crate", "Native Compute", 13, "Review", 85, "Owen"),
            ("Automated Restart Back-Test Suite", "QA & Reliability", 5, "Backlog", 20, "Gary"),
        ],
        "seed_activities": [
            ("Sprint Kickoff", "Locked 5W+H schematic and Stage-0 security contract", "Gary"),
            ("PR Reviewed", "Verified zero-XSS DOM rendering and accessible modal dialogs", "Maya"),
        ],
        "keywords": ("project management", "kanban", "sprint", "issue tracker", "helpdesk", "ticketing"),
    },
    "billing": {
        "key": "billing",
        "title": "Aureon Billing & Invoice Ledger",
        "subtitle": "Client Invoicing & Revenue Operations SaaS",
        "slug": "aureon_billing_app",
        "primary_plural": "Clients",
        "primary_singular": "Client",
        "pipeline_plural": "Invoices",
        "pipeline_singular": "Invoice",
        "stages": ["Draft", "Sent", "Approved", "Paid"],
        "entity_fields": ["name", "company", "email", "phone", "status", "owner"],
        "pipeline_fields": ["title", "account", "value_usd", "stage", "probability", "owner"],
        "seed_records": [
            ("Harbour Precision Ltd", "GB-441092", "ap@harbourprecision.co.uk", "Net-30", "Active", "Finance"),
            ("Lagan Robotics Ltd", "GB-778231", "billing@laganrobotics.io", "Net-14", "Active", "Finance"),
        ],
        "seed_pipeline": [
            ("INV-2026-101 — Phase 1 Architecture", "Harbour Precision Ltd", 18500, "Paid", 100, "Finance"),
            ("INV-2026-102 — Embedded Prototype", "Lagan Robotics Ltd", 32000, "Sent", 70, "Finance"),
            ("INV-2026-103 — Q1 Advisory Retainer", "Harbour Precision Ltd", 9500, "Draft", 40, "Finance"),
        ],
        "seed_activities": [
            ("Payment Settled", "INV-2026-101 cleared in full (£18,500)", "Finance"),
            ("Invoice Issued", "INV-2026-102 dispatched to Lagan Robotics Ltd", "Finance"),
        ],
        "keywords": ("invoice", "billing", "accounting", "ledger", "payments"),
    },
}


def detect_fullstack_vertical(prompt: str) -> Dict[str, Any]:
    """Identify the target SaaS vertical or dynamically construct a custom vertical blueprint."""
    low = (prompt or "").lower()
    for _key, spec in VERTICAL_SPECS.items():
        if any(kw in low for kw in spec["keywords"]):
            return dict(spec)
    # Dynamic custom SaaS vertical built from user nouns
    m_topic = re.search(
        r"\b(?:build|make|create|develop|code|design)\b[^.?!]{0,45}?\b(?:a|an|the)?\s*"
        r"([a-z][a-z0-9\s\-]{2,32}?)\s+(?:saas|app|system|platform|dashboard|portal|web\s+app)\b",
        low,
    )
    raw_name = (m_topic.group(1).strip() if m_topic else "enterprise").strip(" -")
    clean_words = [
        w
        for w in re.findall(r"[a-z0-9]+", raw_name)
        if w not in {"a", "an", "the", "full", "complete", "new", "custom", "my", "me", "working"}
    ]
    title_core = " ".join(w.capitalize() for w in clean_words[:3]) or "Enterprise"
    slug = "_".join(clean_words[:3]) or "custom_saas"
    return {
        "key": "custom_saas",
        "title": f"Aureon {title_core} Studio",
        "subtitle": f"Full-Stack {title_core} SaaS Application",
        "slug": f"aureon_{slug}_app",
        "primary_plural": "Accounts",
        "primary_singular": "Account",
        "pipeline_plural": "Workflow Items",
        "pipeline_singular": "Item",
        "stages": ["New", "Active", "Review", "Completed"],
        "entity_fields": ["name", "company", "email", "phone", "status", "owner"],
        "pipeline_fields": ["title", "account", "value_usd", "stage", "probability", "owner"],
        "seed_records": [
            (f"{title_core} Primary Workspace", "Core Operations", "ops@aureon.local", "Active", "Active", "Admin"),
            (f"{title_core} Partner Account", "External Systems", "partner@aureon.local", "Verified", "Active", "Admin"),
        ],
        "seed_pipeline": [
            (f"{title_core} Initial Deployment", "Core Operations", 25000, "Active", 70, "Admin"),
            (f"{title_core} Analytics Module", "External Systems", 40000, "Review", 85, "Admin"),
            (f"{title_core} Phase 1 Sign-off", "Core Operations", 15000, "Completed", 100, "Admin"),
        ],
        "seed_activities": [
            ("Workspace Bootstrapped", f"Initialized {title_core} SQLite schema & REST API", "Aureon"),
        ],
        "keywords": tuple(clean_words),
    }


@dataclass
class FullStackBreakdownSchematic:
    """Complete multi-stack breakdown schematic + knowledge-gap audit + assimilation receipt."""

    raw_prompt: str
    vertical: Dict[str, Any]
    five_wh: Dict[str, Any]
    local_toolchains: Dict[str, Dict[str, Any]]
    what_i_have: Dict[str, Any]
    what_i_do_not_have: List[Dict[str, str]]
    where_to_look_and_assimilate: Dict[str, Any]
    assimilated_knowledge: Dict[str, Any]
    polyglot_stack_decision: Dict[str, Any]
    system_layers: Dict[str, Any]
    project_rel_dir: str
    include_rust_crate: bool
    include_vite_scaffold: bool
    market_research: Dict[str, Any] = field(default_factory=dict)
    elapsed_ms: int = 0
    created_utc: str = field(default_factory=lambda: datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": "aureon.fullstack_breakdown_schematic.v1",
            "created_utc": self.created_utc,
            "raw_prompt": self.raw_prompt,
            "vertical": {
                "key": self.vertical["key"],
                "title": self.vertical["title"],
                "subtitle": self.vertical["subtitle"],
                "slug": self.vertical["slug"],
                "stages": list(self.vertical["stages"]),
            },
            "five_wh": self.five_wh,
            "local_toolchains": self.local_toolchains,
            "what_i_have": self.what_i_have,
            "what_i_do_not_have": list(self.what_i_do_not_have),
            "where_to_look_and_assimilate": self.where_to_look_and_assimilate,
            "assimilated_knowledge": self.assimilated_knowledge,
            "polyglot_stack_decision": self.polyglot_stack_decision,
            "system_layers": self.system_layers,
            "project_rel_dir": self.project_rel_dir,
            "include_rust_crate": self.include_rust_crate,
            "include_vite_scaffold": self.include_vite_scaffold,
            "market_research": self.market_research,
            "elapsed_ms": self.elapsed_ms,
        }


def build_fullstack_breakdown_schematic(
    prompt: str,
    *,
    allow_network: bool = True,
    history: Sequence[Dict[str, str]] | None = None,
) -> FullStackBreakdownSchematic:
    """Decompose a full-stack/SaaS prompt into a complete polyglot schematic + knowledge-gap assimilation."""
    from aureon.intelligence.hnc_feedback_loop import (
        gather_organism_brief_for_5wh,
        parse_5wh_intent,
    )

    t0 = time.perf_counter()
    raw = str(prompt or "").strip()
    low = raw.lower()
    vertical = detect_fullstack_vertical(raw)
    toolchains = probe_local_toolchains()

    intent_5wh = parse_5wh_intent(raw, history)
    intent_5wh.what_intent_kind = "build_fullstack_app"
    intent_5wh.what_deliverable_kind = "fullstack_saas_application"
    intent_5wh.what_subject = vertical["title"]
    intent_5wh.what_theme = vertical["key"]
    intent_5wh.where_surface = "local_web_app_and_api"
    intent_5wh.why_goal = "production_runnable_local_saas_app"
    intent_5wh.needs_live_knowledge = True
    intent_5wh.needs_lexicon_grammar = True
    intent_5wh.needs_coding_engine = True
    intent_5wh.how_organs = [
        "hnc_field",
        "self_governance",
        "toolchain_probe",
        "dynamic_lexicon_encyclopedia",
        "universal_open_source_hub",
        "borg_replicator",
        "fullstack_architect",
        "code_security_auditor",
        "live_backtest_runner",
        "godel_prime_mycelia",
    ]
    intent_5wh.how_execution_plan = [
        "Probe installed local toolchains (Python, SQLite, Node/Vite, Rust/Cargo)",
        "Audit existing organism knowledge vs. gaps (Mycelia, 47 Skills, 120 Tools, Borg ledger)",
        "Assimilate missing domain schema & OSS reference patterns via Layer 01 / Lexicon / Borg",
        "Materialize multi-file backend (Python + SQLite WAL REST API), Vite-ready SPA dashboard, and optional Rust crate",
        "Run Stage-0 AST security audit, JS syntax check, live HTTP CRUD + restart persistence back-test",
        "Verify live localhost server `/api/health` == 200 OK and open working app",
    ]

    # 1. Self-knowledge audit: WHAT DO I ALREADY HAVE?
    org_brief = gather_organism_brief_for_5wh(intent_5wh, allow_network=allow_network)
    skills_count = 0
    tools_count = 0
    borg_count = 0
    mycelia_hits: List[str] = []
    try:
        from aureon.cli.skill_engine import get_flagship_skill_engine

        skills_count = int(get_flagship_skill_engine().list_skills().get("total_in_library") or 0)
    except Exception:
        pass
    try:
        from aureon.cli.unified_toolbox import get_unified_toolbox

        tools_count = int(get_unified_toolbox(refresh_skills=False).summary().get("total_tools_and_skills") or 0)
    except Exception:
        pass
    try:
        from aureon.cli.borg_replicator import BorgReplicatorEngine

        borg_count = int(BorgReplicatorEngine.read_collective_ledger(limit=5).get("count") or 0)
    except Exception:
        pass
    try:
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        hits = get_live_topological_world_memory().query_world_memory(vertical["title"], top_k=3, reinforce_on_hit=False)
        mycelia_hits = [str(h.get("title") or h.get("snippet", "")[:80]) for h in hits if h]
    except Exception:
        pass

    installed_runtimes = [k for k, v in toolchains.items() if v.get("installed")]
    what_i_have = {
        "installed_runtimes": installed_runtimes,
        "python_version": toolchains["python"]["version"],
        "sqlite_version": toolchains["sqlite3"]["version"],
        "node_available": bool(toolchains["node"]["installed"]),
        "rust_cargo_available": bool(toolchains["cargo"]["installed"]),
        "validated_skills_total": skills_count,
        "unified_toolbox_total": tools_count,
        "borg_assimilated_skills": borg_count,
        "matched_skills": list(org_brief.get("matched_skills") or []),
        "matched_tools": list(org_brief.get("matched_tools") or []),
        "mycelia_prior_hits": mycelia_hits,
        "lexical_definitions": list(org_brief.get("lexical_notes") or []),
    }

    # 2. Honest gap analysis: WHAT DO I NOT HAVE & WHAT MUST I ASSIMILATE?
    wants_rust = bool(re.search(r"\b(rust|cargo|axum|native\s+engine|polyglot)\b", low))
    wants_websockets = bool(re.search(r"\b(websocket|live\s+stream|real[- ]?time\s+feed|ticker|firehose)\b", low))
    include_rust = wants_rust or ("backend" in low and "frontend" in low)
    include_vite = True  # Always scaffold Vite-compatible frontend alongside instant Python static serving

    gaps: List[Dict[str, str]] = []
    if not toolchains["cargo"]["installed"]:
        gaps.append({
            "gap": "rust_compiler_not_installed_locally",
            "impact": "Cannot compile Rust binaries locally right now (`rustc`/`cargo` absent on PATH).",
            "resolution": (
                "Generate clean Rust companion crate (`rust_engine/Cargo.toml` + `src/main.rs`) ready for `cargo test`, "
                "while executing the live production API and scoring engine in Python 3.12 + SQLite immediately."
            ),
        })
    if not toolchains["node"]["installed"]:
        gaps.append({
            "gap": "node_vite_runtime_not_installed",
            "impact": "Cannot run `vite` bundler locally.",
            "resolution": "Serve zero-build ES-Module modern HTML/CSS/JS SPA directly from Python backend while writing `vite.config.js`.",
        })
    if not mycelia_hits:
        gaps.append({
            "gap": f"domain_schema_not_yet_in_mycelia:{vertical['key']}",
            "impact": f"No prior crystallized Mycelia simplex for `{vertical['title']}`.",
            "resolution": "Assimilate domain architecture via Dynamic Lexicon, Layer 01 OSS Hub, and fold verified schematic into 64-bit Godel-Prime Mycelia.",
        })

    # 3. Explicit acquisition routing map: WHERE DO I LOOK TO LEARN / ASSIMILATE?
    where_to_look = {
        "internet_layer01_apis": [
            "Wikipedia / Wikidata (domain entity modeling & terminology)",
            "GitHub Open-Source Search (`oss_hub.github_search_repos` — reference CRM/SaaS architectures)",
            "PyPI / npm / crates.io package metadata",
        ],
        "live_websockets_and_sse": {
            "engaged_now": wants_websockets,
            "available_wires": [
                "Wikimedia Global RecentChanges SSE",
                "Bluesky Jetstream Firehose WebSocket",
                "Binance / Kraken / Coinbase Live Market WebSockets",
            ],
            "rationale": (
                "Engaged for live streaming dashboard widgets."
                if wants_websockets
                else "On standby — CRM/SaaS CRUD uses local SQLite WAL + REST JSON API; WebSocket multiplexer ready on demand."
            ),
        },
        "lexical_and_grammar_system": "DynamicLexiconEncyclopedia (Free Dictionary + Wiktionary + Datamuse)",
        "borg_assimilation_channel": "BorgReplicatorEngine -> SkillLibrary + 64-bit Godel-Prime Mycelia write-back",
    }

    # 4. Execute bounded live knowledge assimilation (respects allow_network & Stage-0 safety)
    oss_refs: List[Dict[str, Any]] = []
    assimilated_sources: List[str] = list(org_brief.get("sources_used") or [])
    mycelia_folded_id: int | None = None
    if allow_network:
        try:
            from aureon.cli.oss_hub import github_search_repos

            gh = github_search_repos(f"{vertical['key']} dashboard sqlite", limit=2)
            for repo in (gh.get("repos") or [])[:2]:
                oss_refs.append({
                    "name": repo.get("full_name") or repo.get("name"),
                    "stars": repo.get("stars"),
                    "language": repo.get("language"),
                    "description": str(repo.get("description") or "")[:120],
                })
            if oss_refs and "github_oss_search" not in assimilated_sources:
                assimilated_sources.append("github_oss_search")
        except Exception:
            pass

    # Crystallize assimilated breakdown blueprint into 64-bit Godel-Prime Mycelia
    try:
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        fold = get_live_topological_world_memory().ingest_layer01_record({
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "aureon_fullstack_schematic_assimilation",
            "pinned_url": f"https://github.com/RA-CONSULTING/Aureon-OS/blob/main/aureon/intelligence/fullstack_schematic.py#{vertical['slug']}",
            "title": f"Full-Stack Breakdown Schematic: {vertical['title']}",
            "snippet": (
                f"Multi-stack {vertical['title']} ({vertical['subtitle']}): Python 3.12 + SQLite WAL REST API, "
                f"Vite-ready responsive SPA dashboard ({vertical['primary_plural']}, {vertical['pipeline_plural']}, Activities), "
                f"stages={vertical['stages']}, rust_crate={include_rust}."
            ),
            "observedAt": now_iso,
            "retrievedAt": now_iso,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        })
        if fold.get("ok"):
            mycelia_folded_id = fold.get("godel_id")
            if "godel_prime_mycelia" not in assimilated_sources:
                assimilated_sources.append("godel_prime_mycelia")
    except Exception:
        pass

    assimilated_knowledge = {
        "sources_used": assimilated_sources,
        "facts": list(org_brief.get("facts") or []),
        "oss_reference_repos": oss_refs,
        "mycelia_godel_id": mycelia_folded_id,
    }

    # 5. Polyglot Stack Decision (Python vs Rust vs Vite)
    polyglot_decision = {
        "backend": {
            "language": "Python 3.12 + SQLite 3 (WAL mode)",
            "runtime_ready_now": True,
            "why": "Installed natively on this PC with zero external DB server setup; supports parameterized SQLite persistence, threaded REST JSON API, and instant local launch.",
        },
        "frontend": {
            "stack": "Vite-ready Modern SPA (HTML5 <dialog>, CSS color-scheme dark/light, ES Module JS, zero external CDN)",
            "node_installed": bool(toolchains["node"]["installed"]),
            "runtime_ready_now": True,
            "why": "Scaffolds `frontend/package.json` + `frontend/vite.config.js` for Vite workflows AND serves live directly from `backend/server.py` so the dashboard works instantly with zero `npm install` latency.",
        },
        "native_compute_rust": {
            "included": include_rust,
            "cargo_installed": bool(toolchains["cargo"]["installed"]),
            "crate_path": "rust_engine/" if include_rust else None,
            "why": (
                "Generated idiomatic Rust weighted-pipeline scoring crate (`rust_engine/Cargo.toml`, `src/main.rs`) "
                + ("ready for `cargo test`." if toolchains["cargo"]["installed"] else "scaffolded for future `cargo build` because `rustc`/`cargo` is not installed on this PC; Python runtime handles live scoring immediately.")
                if include_rust
                else "Not required for pure CRUD SaaS workload; Python + SQLite meets sub-10ms local latency."
            ),
        },
    }

    project_rel_dir = f"state/apps/{vertical['slug']}"
    system_layers = {
        "database_schema": {
            "engine": "SQLite 3 (WAL + foreign keys + parameterized queries)",
            "tables": ["records", "pipeline_items", "activities"],
            "file": f"{project_rel_dir}/backend/database.py",
        },
        "backend_api": {
            "server": "ThreadingHTTPServer REST JSON + Static SPA Host",
            "file": f"{project_rel_dir}/backend/server.py",
            "routes": [
                "GET /api/health",
                "GET /api/dashboard",
                "GET /api/schematic",
                "GET,POST /api/records",
                "DELETE /api/records/<id>",
                "GET,POST /api/pipeline",
                "PATCH,DELETE /api/pipeline/<id>",
                "GET,POST /api/activities",
                "GET /api/export.csv",
            ],
        },
        "frontend_ui": {
            "files": [
                f"{project_rel_dir}/frontend/index.html",
                f"{project_rel_dir}/frontend/styles.css",
                f"{project_rel_dir}/frontend/app.js",
                f"{project_rel_dir}/frontend/package.json",
                f"{project_rel_dir}/frontend/vite.config.js",
            ],
            "views": [
                "Live KPI Metrics Strip",
                f"Interactive {vertical['pipeline_plural']} Kanban Pipeline ({' -> '.join(vertical['stages'])})",
                f"Searchable {vertical['primary_plural']} Data Table + Native <dialog> CRUD Modal",
                "Recent Activity Feed + Live CSV Export + Embedded Aureon Breakdown Schematic Inspector",
            ],
        },
        "rust_companion": (
            {
                "files": [
                    f"{project_rel_dir}/rust_engine/Cargo.toml",
                    f"{project_rel_dir}/rust_engine/src/main.rs",
                ],
                "role": "Weighted pipeline & revenue forecast scoring crate with unit tests",
            }
            if include_rust
            else None
        ),
        "backtest_and_rerun_plan": [
            "Stage-0 AST Security Audit across all generated Python backend & launcher files",
            "Node.js JavaScript syntax verification (`node --check frontend/app.js`) when Node is installed",
            "Automated live HTTP CRUD + SQLite persistence test (`tests/test_app_backtest.py`)",
            "Full server shutdown & re-run persistence check verifying records survive restart",
            "Optional Rust `cargo test` when Cargo is installed locally",
            "Live localhost health check (`/api/health` == 200 OK) before opening in browser",
        ],
    }

    from aureon.intelligence.market_competitor_scanner import scan_market_and_competitors

    market_research = scan_market_and_competitors(raw, domain="saas_app", allow_network=allow_network)

    return FullStackBreakdownSchematic(
        raw_prompt=raw,
        vertical=vertical,
        five_wh=intent_5wh.to_dict(),
        local_toolchains=toolchains,
        what_i_have=what_i_have,
        what_i_do_not_have=gaps,
        where_to_look_and_assimilate=where_to_look,
        assimilated_knowledge=assimilated_knowledge,
        polyglot_stack_decision=polyglot_decision,
        system_layers=system_layers,
        project_rel_dir=project_rel_dir,
        include_rust_crate=include_rust,
        include_vite_scaffold=include_vite,
        market_research=market_research,
        elapsed_ms=int((time.perf_counter() - t0) * 1000),
    )


def format_breakdown_schematic_markdown(
    schematic: FullStackBreakdownSchematic,
    backtest_receipt: Dict[str, Any] | None = None,
    launch_receipt: Dict[str, Any] | None = None,
) -> str:
    """Format a crisp, human-readable Full-Stack Breakdown Schematic + Back-Test & Live Status report."""
    v = schematic.vertical
    tc = schematic.local_toolchains
    have = schematic.what_i_have
    gaps = schematic.what_i_do_not_have
    poly = schematic.polyglot_stack_decision
    ass = schematic.assimilated_knowledge

    tc_str = ", ".join(
        f"`{k}` ({info['version']})" if info.get("installed") else f"~~`{k}`~~ (absent)"
        for k, info in tc.items()
    )
    lines: List[str] = [
        f"## {v['title']} — Full-Stack Breakdown Schematic & Verified Local App",
        f"*{v['subtitle']} · Workspace: `{schematic.project_rel_dir}/`*",
        "",
        "### 1. Polyglot Stack & Local Toolchain Audit",
        f"- **Detected Local Runtimes:** {tc_str}",
        f"- **Backend:** {poly['backend']['language']} — {poly['backend']['why']}",
        f"- **Frontend:** {poly['frontend']['stack']} — {poly['frontend']['why']}",
        f"- **Rust / Native Compute:** {poly['native_compute_rust']['why']}",
        "",
        "### 2. Knowledge Audit (What I Have · What I Needed · Where I Looked & Assimilated)",
        f"- **Already Have:** `{have['validated_skills_total']}` validated skills, `{have['unified_toolbox_total']}` unified tools, `{have['borg_assimilated_skills']}` Borg-assimilated skills, `{len(have['mycelia_prior_hits'])}` prior Mycelia hits.",
        "- **Knowledge & Runtime Gaps Identified:** "
        + ("; ".join(f"`{g['gap']}` → {g['resolution']}" for g in gaps) if gaps else "None — all required runtimes and patterns present locally."),
        f"- **Sources Consulted & Assimilated:** {', '.join(f'`{s}`' for s in (ass.get('sources_used') or ['local_organism']))}"
        + (f" · Crystallized Mycelia Gödel ID: `{ass['mycelia_godel_id']}`" if ass.get("mycelia_godel_id") else ""),
        "",
        "### 3. Materialized Multi-File System Architecture",
        "- **Database (`backend/database.py`):** SQLite WAL (`records`, `pipeline_items`, `activities`) with parameterized CRUD + seed data.",
        "- **REST API & Host (`backend/server.py`):** `/api/health`, `/api/dashboard`, `/api/records`, `/api/pipeline`, `/api/activities`, `/api/export.csv`, `/api/schematic`.",
        f"- **Vite-Ready SaaS UI (`frontend/`):** `index.html`, `styles.css`, `app.js`, `package.json`, `vite.config.js` — live KPIs, `{v['pipeline_plural']}` Kanban pipeline (`{' → '.join(v['stages'])}`), searchable `{v['primary_plural']}` table, `<dialog>` modals, CSV export, and embedded Schematic inspector.",
    ]
    if schematic.include_rust_crate:
        lines.append("- **Rust Companion Crate (`rust_engine/`):** `Cargo.toml` + `src/main.rs` weighted pipeline forecast scorer with Rust unit tests.")
    if schematic.market_research:
        from aureon.intelligence.market_competitor_scanner import format_market_research_markdown

        lines.extend(["", format_market_research_markdown(schematic.market_research)])

    if backtest_receipt:
        sec_ok = backtest_receipt.get("security_audit_ok")
        js_st = backtest_receipt.get("js_syntax_check", "skipped")
        rust_st = backtest_receipt.get("rust_check", "not_included")
        bt_ok = backtest_receipt.get("backtest_ok")
        bt_passed = backtest_receipt.get("backtest_passed", 0)
        bt_total = backtest_receipt.get("backtest_total", 0)
        rerun_ok = backtest_receipt.get("restart_persistence_verified")
        lines.extend([
            "",
            "### 4. Automated Test, Back-Test & Restart Re-Run Verification",
            f"- **Stage-0 Security AST Audit:** `{'PASS' if sec_ok else 'FAIL'}` across all generated Python files",
            f"- **Frontend JS Verification (`node --check`):** `{js_st}`",
            f"- **Rust Crate Verification:** `{rust_st}`",
            f"- **Live HTTP CRUD + Restart Persistence Back-Test:** `{'PASS' if bt_ok else 'FAIL'}` (`{bt_passed}/{bt_total}` assertions · restart re-run persistence verified=`{rerun_ok}`)",
        ])

    if launch_receipt:
        lines.extend(["", "### 5. Live App Status", str(launch_receipt.get("summary") or "")])
    else:
        lines.extend([
            "",
            f"*(Run **`launch_app.py`** via `python {schematic.project_rel_dir}/launch_app.py`, type `/play`, or say **\"launch the app live\"** to start the local server and open the live dashboard in your browser!)*",
        ])
    return "\n".join(lines)


__all__ = [
    "FullStackBreakdownSchematic",
    "VERTICAL_SPECS",
    "build_fullstack_breakdown_schematic",
    "detect_fullstack_vertical",
    "format_breakdown_schematic_markdown",
    "is_fullstack_app_prompt",
    "probe_local_toolchains",
]
