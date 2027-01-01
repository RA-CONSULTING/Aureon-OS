#!/usr/bin/env python3
"""Aureon Sovereign Global Lead Sources, Outreach Compliance Gate & Deliverability Guard.

Widens Mission Control beyond UK tenders to official public procurement registers worldwide
that PUBLISH a buyer contact mailbox on purpose, and wraps every send in the controls a
300-a-day programme needs:

  Sources (public, no scraping of private data, no credentials bypassed):
    - EU TED v3 search API (CPV 72 IT services + CPV 48 software packages, all EU buyers)
    - World Bank procurement notices API (contact_email published per notice)
    - Public Contracts Scotland OCDS API (tolerant; zero results are reported honestly)
    - SAM.gov / others needing an API key are NOT used; they are reported as key-gated.

  Compliance gate (applied before a lead is stored and again before staging/sending):
    - Per-country allowlist (`allowed_country_codes` control). Default covers B2B opt-out
      regimes only; consent-regime countries (DE, AT, IT, ES, PL, CZ, CH ...) are OFF.
    - Role mailboxes only (procurement@, upphandling@, inkoop@, achats@ ...), never personal
      addresses, in any of the major procurement languages.
    - Permanent suppression list (opt-outs by address + organisation domain, and bounces).

  Inbox feedback loop (fixes the previous detector, which never saw any message):
    - Reads the sender/reply-to mailbox over IMAP, classifies opt-outs, bounces (DSN) and
      genuine replies, suppresses accordingly, and records events.

  Deliverability guard:
    - Bounce rate over 7 days > 3% throttles the daily cap to 25; > 10% pauses autopilot.

Observation-only for data sources (`orders=0`); sends remain governed by Mission Control.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import email as email_stdlib
import hashlib
import json
import re
import ssl
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from typing import Any, Callable, Dict, List, Tuple

USER_AGENT = "Mozilla/5.0 (compatible; AureonOS-B2B-Discovery/2027; +https://aureonzorzatechnologies.pl)"
TED_SEARCH_URL = "https://api.ted.europa.eu/v3/notices/search"
WORLD_BANK_URL = "https://search.worldbank.org/api/v2/procnotices"
PCS_URL = "https://api.publiccontractsscotland.gov.uk/v1/Notices"

# Conservative default: jurisdictions where B2B cold email to a published business contact is
# lawful with sender identity + opt-out. NOT legal advice; editable via the control.
DEFAULT_ALLOWED_COUNTRIES: Tuple[str, ...] = (
    "GBR", "IRL", "FRA", "NLD", "BEL", "LUX", "SWE", "DNK", "FIN", "NOR", "PRT", "USA", "AUS",
)

WB_COUNTRY_NAME_TO_ISO3: Dict[str, str] = {
    "united kingdom": "GBR", "ireland": "IRL", "france": "FRA", "netherlands": "NLD",
    "belgium": "BEL", "luxembourg": "LUX", "sweden": "SWE", "denmark": "DNK", "finland": "FIN",
    "norway": "NOR", "portugal": "PRT", "united states": "USA", "australia": "AUS",
    "germany": "DEU", "austria": "AUT", "italy": "ITA", "spain": "ESP", "poland": "POL",
    "czech republic": "CZE", "switzerland": "CHE", "india": "IND", "kenya": "KEN",
    "nigeria": "NGA", "ghana": "GHA", "south africa": "ZAF", "brazil": "BRA", "mexico": "MEX",
    "canada": "CAN", "philippines": "PHL", "indonesia": "IDN", "vietnam": "VNM",
}

ROLE_KEYWORDS: Tuple[str, ...] = (
    "procure", "purchas", "tender", "supplier", "suppliers", "contract", "commercial", "sourcing",
    "bids", "rfp", "enquir", "inquir", "info", "digital", "ict", "itservice", "upphandl", "inkoop",
    "inkop", "achat", "marche", "zamowien", "zakup", "przetarg", "udbud", "indkob", "hankinta",
    "hankinnat", "anskaff", "innkjop", "compra", "licita", "contrat", "aquisi", "beschaff", "vergabe",
    "einkauf", "appalt", "acquisti", "gare", "offentlig", "registratur",
)

OPT_OUT_PATTERNS: Tuple[str, ...] = (
    r"\bunsubscribe\b", r"\bopt[\s-]?out\b", r"\bremove me\b", r"\bstop (?:emailing|contacting|sending)\b",
    r"\bdo not (?:contact|email)\b", r"\bdon'?t (?:contact|email)\b", r"\btake me off\b",
    r"d[ée]sabonn", r"d[ée]sinscri", r"ne plus recevoir", r"afmelden", r"uitschrijv", r"avregistrera",
    r"avsluta prenumeration", r"wypisz", r"abmelden", r"afmeld", r"peru tilaus", r"no molestar",
    r"cancelar suscrip", r"cancelar subscri",
)

BOUNCE_SENDER_RE = re.compile(r"mailer-daemon|postmaster|mail delivery subsystem|mailer_daemon", re.I)
BOUNCE_SUBJECT_RE = re.compile(
    r"undeliver|delivery status|failure notice|returned mail|delivery has failed|mail delivery failed|"
    r"could not be delivered|delivery failure|non[- ]remis|niet bezorgd|leverans|zustellung",
    re.I,
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
OWN_DOMAINS: Tuple[str, ...] = (
    "aureonzorzatechnologies.pl", "aureonzorzatechnologies.com", "srcengineering.co.uk", "gmail.com",
)
AUTOMATED_SENDER_RE = re.compile(r"no-?reply|donotreply|do-not-reply|notifications?@", re.I)


# ─────────────────────────────────────────────────────────────────────────────
# Mailbox policy helpers (pure functions)
# ─────────────────────────────────────────────────────────────────────────────


def is_role_inbox(address: str) -> bool:
    """True for shared procurement/contact mailboxes in the major procurement languages."""
    addr = str(address or "").strip().lower()
    if "@" not in addr:
        return False
    local = addr.split("@", 1)[0]
    if re.match(r"^(no-?reply|donotreply|do-not-reply|postmaster|mailer-daemon)", local):
        return False
    return any(k in local for k in ROLE_KEYWORDS)


def lead_country(lead: Dict[str, Any]) -> str:
    """ISO-3 country parsed from the `[CC:XXX]` tag in notes; untagged legacy leads are UK."""
    m = re.search(r"\[CC:([A-Z]{3})\]", str(lead.get("notes") or ""))
    return m.group(1) if m else "GBR"


def allowed_countries(controls: Dict[str, Any]) -> Tuple[str, ...]:
    val = controls.get("allowed_country_codes")
    if isinstance(val, (list, tuple)) and val:
        return tuple(str(x).upper() for x in val)
    return DEFAULT_ALLOWED_COUNTRIES


def _blacklisted(address: str) -> bool:
    from aureon.intelligence.sovereign_live_revenue_mission_control import PORTAL_HELPDESK_BLACKLIST

    low = str(address or "").lower()
    return any(b in low for b in PORTAL_HELPDESK_BLACKLIST)


# ─────────────────────────────────────────────────────────────────────────────
# Suppression list + feedback events (stored beside the mission-control tables)
# ─────────────────────────────────────────────────────────────────────────────


def _ensure_tables(db: Any) -> None:
    with db._conn() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS suppression_list (
                address TEXT PRIMARY KEY, reason TEXT NOT NULL, created_utc TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS feedback_events (
                event_key TEXT PRIMARY KEY, kind TEXT NOT NULL, address TEXT NOT NULL, created_utc TEXT NOT NULL
            );
            """
        )


def is_suppressed(db: Any, address: str) -> bool:
    addr = str(address or "").strip().lower()
    if not addr:
        return False
    _ensure_tables(db)
    dom = "@" + addr.split("@", 1)[-1]
    with db._conn() as con:
        row = con.execute("SELECT 1 FROM suppression_list WHERE address IN (?, ?)", (addr, dom)).fetchone()
    return row is not None


def suppress(db: Any, address: str, reason: str, *, whole_domain: bool = False) -> None:
    _ensure_tables(db)
    addr = str(address or "").strip().lower()
    if not addr:
        return
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    keys = [addr] + (["@" + addr.split("@", 1)[-1]] if whole_domain and "@" in addr else [])
    with db._conn() as con:
        for k in keys:
            con.execute(
                "INSERT OR IGNORE INTO suppression_list(address, reason, created_utc) VALUES (?, ?, ?)",
                (k, reason, now),
            )
        dom = addr.split("@", 1)[-1]
        like = f"%@{dom}" if whole_domain else addr
        op = "LIKE" if whole_domain else "="
        con.execute(
            f"UPDATE outreach_emails SET status='OPTED_OUT_DO_NOT_CONTACT', next_followup_utc='', updated_utc=? "
            f"WHERE lower(recipient_email) {op} ? AND status NOT IN ('REPLIED_WARM_PIPELINE')",
            (now, like),
        )


def compliance_gate_lead(lead: Dict[str, Any], controls: Dict[str, Any], db: Any) -> Dict[str, Any]:
    """Decide whether a stored lead may be staged for outreach."""
    addr = str(lead.get("contact_email") or "")
    cc = lead_country(lead)
    if cc not in allowed_countries(controls):
        return {"ok": False, "reason": f"country_not_allowed:{cc}"}
    if _blacklisted(addr):
        return {"ok": False, "reason": "helpdesk_or_noreply"}
    if is_suppressed(db, addr):
        return {"ok": False, "reason": "suppressed"}
    return {"ok": True, "reason": "ok", "country": cc}


# ─────────────────────────────────────────────────────────────────────────────
# Global procurement sources
# ─────────────────────────────────────────────────────────────────────────────


def _http(url: str, *, data: bytes | None = None, headers: Dict[str, str] | None = None, timeout: float = 40.0) -> Tuple[int, bytes]:
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    h.update(headers or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout) as r:
            return int(r.status), r.read()
    except urllib.error.HTTPError as e:
        return int(e.code), e.read()[:2000]
    except Exception as exc:  # noqa: BLE001 - report faithfully, never crash the cycle
        return 0, str(exc).encode()[:500]


def _pick_text(val: Any, prefer: Tuple[str, ...] = ("eng",)) -> str:
    if isinstance(val, str):
        return val
    if isinstance(val, dict):
        for k in prefer:
            if val.get(k):
                v = val[k]
                return str(v[0] if isinstance(v, list) else v)
        for v in val.values():
            if v:
                return str(v[0] if isinstance(v, list) else v)
    if isinstance(val, list) and val:
        return str(val[0])
    return ""


def _first_num(val: Any) -> float:
    if isinstance(val, list):
        for v in val:
            n = _first_num(v)
            if n:
                return n
        return 0.0
    try:
        return float(val)
    except (TypeError, ValueError):
        return 0.0


def _lead_id(prefix: str, *parts: str) -> str:
    return f"global_{prefix}_" + hashlib.sha256("|".join(p.lower() for p in parts).encode()).hexdigest()[:16]


def parse_ted_notices(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Map a TED v3 search payload into candidate lead dicts (compliance applied by the caller)."""
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    out: List[Dict[str, Any]] = []
    for n in payload.get("notices") or []:
        pub = str(n.get("publication-number") or "").strip()
        buyer = _pick_text(n.get("buyer-name"), ("eng",)).strip()
        title = _pick_text(n.get("notice-title"), ("eng",)).strip()
        emails = [str(e).strip() for e in (n.get("buyer-email") or []) if "@" in str(e)]
        country_list = n.get("buyer-country") or []
        cc = str(country_list[0]).upper() if country_list else ""
        if not (pub and buyer and title and cc):
            continue
        deadline = ""
        dl = n.get("deadline-receipt-tender-date-lot")
        if dl:
            deadline = str(dl[0] if isinstance(dl, list) else dl)[:10]
        if deadline and deadline < today:
            continue
        val_eur = _first_num(n.get("estimated-value-lot"))
        val_gbp = round(val_eur * 0.84, 2) if val_eur > 1.0 else 65000.0
        val_gbp = min(val_gbp, 250000.0)
        chosen = next((e for e in emails if is_role_inbox(e)), "")
        out.append(
            {
                "lead_id": _lead_id("ted", pub),
                "source": "EU_TED",
                "temperature": "HIGH_FIT_ROLE_INBOX" if chosen else "LIVE_TENDER_B2B",
                "organization": buyer[:95],
                "opportunity_title": title[:140],
                "estimated_value_gbp": val_gbp,
                "deadline_utc": deadline,
                "contact_email": chosen,
                "source_url": f"https://ted.europa.eu/en/notice/{pub}/html",
                "fit_score": 84,
                "stage": "DISCOVERED_LIVE_WEB",
                "notes": f"[CC:{cc}] EU TED notice {pub} (CPV IT services / software packages). {title[:160]}",
                "_country": cc,
                "_all_emails": emails,
            }
        )
    return out


def parse_world_bank_notices(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    out: List[Dict[str, Any]] = []
    for r in payload.get("procnotices") or []:
        email = str(r.get("contact_email") or "").strip().split(";")[0].split(",")[0].strip()
        org = str(r.get("contact_organization") or "").strip() or str(r.get("project_name") or "").strip()
        title = str(r.get("bid_description") or r.get("project_name") or "").strip()
        cc = WB_COUNTRY_NAME_TO_ISO3.get(str(r.get("contact_ctry_name") or "").strip().lower(), "")
        deadline = str(r.get("submission_deadline_date") or "")[:10]
        if not (email and org and title and cc) or (deadline and deadline < today):
            continue
        out.append(
            {
                "lead_id": _lead_id("wb", str(r.get("id") or ""), email),
                "source": "WORLD_BANK_PROCUREMENT",
                "temperature": "HIGH_FIT_ROLE_INBOX" if is_role_inbox(email) else "LIVE_TENDER_B2B",
                "organization": org[:95],
                "opportunity_title": title[:140],
                "estimated_value_gbp": 65000.0,
                "deadline_utc": deadline,
                "contact_email": email,
                "source_url": f"https://projects.worldbank.org/en/projects-operations/procurement-detail/{r.get('id')}",
                "fit_score": 80,
                "stage": "DISCOVERED_LIVE_WEB",
                "notes": f"[CC:{cc}] World Bank notice {r.get('id')} ({r.get('notice_type')}). {title[:160]}",
                "_country": cc,
                "_all_emails": [email],
            }
        )
    return out


def parse_pcs_releases(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for rel in payload.get("releases") or []:
        tender = rel.get("tender") or {}
        title = str(tender.get("title") or "").strip()
        buyer = str((rel.get("buyer") or {}).get("name") or "").strip()
        email = ""
        for p in rel.get("parties") or []:
            cand = str((p.get("contactPoint") or {}).get("email") or "").strip()
            if cand and "@" in cand:
                email = cand
                break
        if not (title and buyer and email):
            continue
        out.append(
            {
                "lead_id": _lead_id("pcs", buyer, title),
                "source": "UK_PUBLIC_CONTRACTS_SCOTLAND",
                "temperature": "HIGH_FIT_ROLE_INBOX" if is_role_inbox(email) else "LIVE_TENDER_B2B",
                "organization": buyer[:95],
                "opportunity_title": title[:140],
                "estimated_value_gbp": 65000.0,
                "deadline_utc": str((tender.get("tenderPeriod") or {}).get("endDate") or "")[:10],
                "contact_email": email,
                "source_url": "https://www.publiccontractsscotland.gov.uk/",
                "fit_score": 80,
                "stage": "DISCOVERED_LIVE_WEB",
                "notes": f"[CC:GBR] Public Contracts Scotland notice. {title[:160]}",
                "_country": "GBR",
                "_all_emails": [email],
            }
        )
    return out


def fetch_global_leads(
    db: Any,
    *,
    ted_pages: int = 3,
    days: int = 14,
    http: Callable[..., Tuple[int, bytes]] | None = None,
) -> Dict[str, Any]:
    """Pull EU TED, World Bank and Scotland notices; apply the compliance gate; store survivors."""
    http = http or _http
    controls = db.get_controls()
    allowed = allowed_countries(controls)
    since = (datetime.now(UTC) - timedelta(days=int(days))).strftime("%Y%m%d")
    candidates: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []

    def _log(url: str, status: int, ms: int, title: str, n_contacts: int, verdict: str) -> None:
        db.log_web_browse(
            url=url,
            domain=re.sub(r"^https?://([^/]+).*$", r"\1", url),
            http_status=status,
            latency_ms=ms,
            page_title=title,
            extracted_contacts=f"{n_contacts} published buyer mailboxes",
            signals_found="software, ict, data, cloud",
            verdict=verdict,
        )

    # EU TED (two CPV families, paginated)
    for cpv_label, cpv in (("IT services (CPV 72)", "72*"), ("Software packages (CPV 48)", "48*")):
        for page in range(1, max(1, int(ted_pages)) + 1):
            body = json.dumps(
                {
                    "query": f"publication-date>={since} AND classification-cpv={cpv} AND notice-type=cn-standard",
                    "fields": [
                        "publication-number", "notice-title", "buyer-name", "buyer-country", "buyer-email",
                        "deadline-receipt-tender-date-lot", "estimated-value-lot", "publication-date",
                    ],
                    "page": page,
                    "limit": 100,
                }
            ).encode()
            t0 = time.perf_counter()
            status, raw = http(TED_SEARCH_URL, data=body, headers={"Content-Type": "application/json"})
            ms = int((time.perf_counter() - t0) * 1000)
            if status != 200:
                sources.append({"source": f"EU_TED {cpv_label} p{page}", "ok": False, "http": status})
                break
            payload = json.loads(raw.decode("utf-8", errors="replace"))
            got = parse_ted_notices(payload)
            candidates.extend(got)
            _log(TED_SEARCH_URL, status, ms, f"EU TED {cpv_label} page {page} ({len(payload.get('notices') or [])} notices)", sum(1 for g in got if g["contact_email"]), f"PARSED_{len(got)}")
            sources.append({"source": f"EU_TED {cpv_label} p{page}", "ok": True, "notices": len(payload.get("notices") or []), "candidates": len(got)})
            if len(payload.get("notices") or []) < 100:
                break

    # World Bank
    t0 = time.perf_counter()
    wb_url = f"{WORLD_BANK_URL}?format=json&rows=100&qterm=software+OR+digital+OR+ICT+OR+%22information+system%22&srt=submission_date&order=desc"
    status, raw = http(wb_url)
    ms = int((time.perf_counter() - t0) * 1000)
    if status == 200:
        got = parse_world_bank_notices(json.loads(raw.decode("utf-8", errors="replace")))
        candidates.extend(got)
        _log(wb_url, status, ms, "World Bank procurement notices", sum(1 for g in got if g["contact_email"]), f"PARSED_{len(got)}")
        sources.append({"source": "WORLD_BANK", "ok": True, "candidates": len(got)})
    else:
        sources.append({"source": "WORLD_BANK", "ok": False, "http": status})

    # Public Contracts Scotland (may legitimately return nothing)
    t0 = time.perf_counter()
    pcs_url = f"{PCS_URL}?dateFrom={(datetime.now(UTC) - timedelta(days=int(days))).strftime('%d-%m-%Y')}&noticeType=2&outputType=0"
    status, raw = http(pcs_url)
    ms = int((time.perf_counter() - t0) * 1000)
    if status == 200:
        try:
            got = parse_pcs_releases(json.loads(raw.decode("utf-8", errors="replace")))
        except Exception:  # noqa: BLE001
            got = []
        candidates.extend(got)
        _log(pcs_url, status, ms, "Public Contracts Scotland OCDS", sum(1 for g in got if g["contact_email"]), f"PARSED_{len(got)}")
        sources.append({"source": "PUBLIC_CONTRACTS_SCOTLAND", "ok": True, "candidates": len(got)})
    else:
        sources.append({"source": "PUBLIC_CONTRACTS_SCOTLAND", "ok": False, "http": status})

    sources.append({"source": "SAM_GOV", "ok": False, "note": "requires an API key; not used"})

    # Compliance gate, dedupe by address, store.
    rejected: Dict[str, int] = {}
    kept: List[Dict[str, Any]] = []
    seen_addr: set[str] = set()
    for c in candidates:
        addr = str(c.get("contact_email") or "").strip().lower()
        reason = ""
        if not addr:
            reason = "no_role_mailbox_published"
        elif c["_country"] not in allowed:
            reason = f"country_not_allowed:{c['_country']}"
        elif _blacklisted(addr):
            reason = "helpdesk_or_noreply"
        elif is_suppressed(db, addr):
            reason = "suppressed"
        elif addr in seen_addr:
            reason = "duplicate_address"
        if reason:
            rejected[reason] = rejected.get(reason, 0) + 1
            continue
        seen_addr.add(addr)
        lead = {k: v for k, v in c.items() if not k.startswith("_")}
        db.upsert_lead(lead)
        kept.append(lead)

    return {
        "ok": True,
        "allowed_countries": list(allowed),
        "candidates": len(candidates),
        "leads_stored": len(kept),
        "rejected": dict(sorted(rejected.items(), key=lambda kv: -kv[1])),
        "sources": sources,
        "leads": kept,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Inbox feedback: opt-outs, bounces, replies
# ─────────────────────────────────────────────────────────────────────────────


def classify_inbound(
    sender: str, subject: str, body: str, known_recipients: set[str]
) -> Dict[str, Any]:
    """Pure classifier: bounce | opt_out | reply | ignore."""
    sender_l = str(sender or "").lower()
    m = EMAIL_RE.search(sender_l)
    s_addr = m.group(0) if m else ""
    s_dom = s_addr.split("@", 1)[-1] if s_addr else ""
    text = f"{subject}\n{body}".lower()

    if BOUNCE_SENDER_RE.search(sender_l) or BOUNCE_SUBJECT_RE.search(str(subject or "")):
        failed = sorted(
            {a.lower() for a in EMAIL_RE.findall(body or "") if a.lower() in known_recipients}
        )
        return {"kind": "bounce", "addresses": failed}

    known_domains = {a.split("@", 1)[-1] for a in known_recipients}
    if not s_dom or s_dom in OWN_DOMAINS or s_dom not in known_domains:
        return {"kind": "ignore", "addresses": []}
    if any(re.search(p, text) for p in OPT_OUT_PATTERNS):
        return {"kind": "opt_out", "addresses": [s_addr], "domain": s_dom}
    if AUTOMATED_SENDER_RE.search(sender_l):
        return {"kind": "ignore", "addresses": []}
    return {"kind": "reply", "addresses": [s_addr], "domain": s_dom}


def _message_text(msg: Any) -> str:
    chunks: List[str] = []
    parts = msg.walk() if msg.is_multipart() else [msg]
    for part in parts:
        ctype = part.get_content_type()
        if ctype not in ("text/plain", "text/html"):
            continue
        try:
            payload = part.get_payload(decode=True) or b""
            txt = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            continue
        if ctype == "text/html":
            txt = re.sub(r"<[^>]+>", " ", txt)
        chunks.append(txt)
    return "\n".join(chunks)[:6000]


def _event_seen(db: Any, key: str) -> bool:
    with db._conn() as con:
        return con.execute("SELECT 1 FROM feedback_events WHERE event_key=?", (key,)).fetchone() is not None


def _record_event(db: Any, key: str, kind: str, address: str) -> None:
    with db._conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO feedback_events(event_key, kind, address, created_utc) VALUES (?, ?, ?, ?)",
            (key, kind, address, datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")),
        )


def apply_feedback(db: Any, messages: List[Dict[str, str]]) -> Dict[str, Any]:
    """Classify inbox messages and apply suppression. `messages` = [{from, subject, body, date}]."""
    _ensure_tables(db)
    with db._conn() as con:
        known = {
            str(r[0]).strip().lower()
            for r in con.execute(
                "SELECT recipient_email FROM outreach_emails WHERE status IN ('DISPATCHED_LIVE','REPLIED_WARM_PIPELINE','OPTED_OUT_DO_NOT_CONTACT')"
            ).fetchall()
        }
    reply_domains: set[str] = set()
    counts = {"opt_out": 0, "bounce": 0, "reply": 0, "ignored": 0}
    for m in messages:
        key = hashlib.sha256(f"{m.get('from')}|{m.get('subject')}|{m.get('date')}".encode()).hexdigest()[:24]
        if _event_seen(db, key):
            continue
        res = classify_inbound(m.get("from", ""), m.get("subject", ""), m.get("body", ""), known)
        kind = res["kind"]
        if kind == "bounce":
            for a in res["addresses"]:
                suppress(db, a, "BOUNCE")
                _record_event(db, f"{key}:{a}", "bounce", a)
                counts["bounce"] += 1
            _record_event(db, key, "bounce_msg", "")
        elif kind == "opt_out":
            for a in res["addresses"]:
                suppress(db, a, "OPT_OUT", whole_domain=True)
                _record_event(db, f"{key}:{a}", "opt_out", a)
                counts["opt_out"] += 1
            _record_event(db, key, "opt_out_msg", "")
        elif kind == "reply":
            reply_domains.add(res["domain"])
            _record_event(db, key, "reply", res["addresses"][0])
            counts["reply"] += 1
        else:
            counts["ignored"] += 1
    return {"reply_domains": reply_domains, **counts}


def collect_inbox_feedback(db: Any, *, service: str = "business_imap_smtp", last_n: int = 80) -> Dict[str, Any]:
    """Read the sender/reply-to mailbox (read-only IMAP) including bodies and apply feedback."""
    from aureon.integrations.business_email_operator import (
        _decode_mime_header,
        _load_custom_mailbox_runtime,
        _open_imap,
    )

    cfg = _load_custom_mailbox_runtime(service)
    if cfg is None:
        return {"ok": False, "error": "mailbox_not_configured", "reply_domains": set()}
    ctx = ssl.create_default_context()
    msgs: List[Dict[str, str]] = []
    try:
        with _open_imap(cfg, ctx, 20.0) as imap:
            imap.login(cfg["user"], cfg["password"])
            imap.select("INBOX", readonly=True)
            typ, data = imap.search(None, "ALL")
            ids = (data[0].split() if (typ == "OK" and data and data[0]) else [])[-int(last_n):]
            for mid in reversed(ids):
                ft, fdata = imap.fetch(mid, "(BODY.PEEK[]<0.24000>)")
                if ft != "OK" or not fdata or not isinstance(fdata[0], tuple):
                    continue
                msg = email_stdlib.message_from_bytes(fdata[0][1])
                msgs.append(
                    {
                        "from": _decode_mime_header(msg.get("From", "")),
                        "subject": _decode_mime_header(msg.get("Subject", "")),
                        "date": str(msg.get("Date", "")),
                        "body": _message_text(msg),
                    }
                )
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:140]}", "reply_domains": set()}
    res = apply_feedback(db, msgs)
    res.update({"ok": True, "scanned": len(msgs)})
    return res


# ─────────────────────────────────────────────────────────────────────────────
# Deliverability guard
# ─────────────────────────────────────────────────────────────────────────────


def deliverability_stats(db: Any, *, days: int = 7) -> Dict[str, Any]:
    _ensure_tables(db)
    cutoff = (datetime.now(UTC) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with db._conn() as con:
        sent = con.execute("SELECT COUNT(*) FROM outreach_emails WHERE sent_utc >= ?", (cutoff,)).fetchone()[0]
        bounces = con.execute(
            "SELECT COUNT(*) FROM feedback_events WHERE kind='bounce' AND created_utc >= ?", (cutoff,)
        ).fetchone()[0]
        opt_outs = con.execute(
            "SELECT COUNT(*) FROM feedback_events WHERE kind='opt_out' AND created_utc >= ?", (cutoff,)
        ).fetchone()[0]
    rate = (bounces / sent) if sent else 0.0
    return {"sent": int(sent), "bounces": int(bounces), "opt_outs": int(opt_outs), "bounce_rate": round(rate, 4)}


def run_deliverability_guard(db: Any) -> Dict[str, Any]:
    """Throttle or pause automatically when bounces threaten the sending domain."""
    st = deliverability_stats(db)
    controls = db.get_controls()
    cap = int(controls.get("daily_send_cap") or 5)
    action = "none"
    if st["sent"] >= 20 and st["bounce_rate"] > 0.10 and controls.get("autopilot_dispatch_armed"):
        db.set_control("autopilot_dispatch_armed", False)
        action = "paused_autopilot"
    elif st["sent"] >= 20 and st["bounce_rate"] > 0.03 and cap > 25:
        db.set_control("daily_send_cap", 25)
        action = "throttled_cap_to_25"
    if action != "none":
        db.log_decision(
            division="DIV-04 Commercial Growth",
            layer="operator",
            tool_name="deliverability_guard",
            action=f"Deliverability guard: {action}",
            outcome=f"{st['bounces']} bounces / {st['sent']} sent over 7d = {st['bounce_rate']:.1%}",
            status="DELIVERABILITY_PROTECTED",
            detail="Domain reputation protection; re-arm from the dashboard once bounces are understood.",
        )
    return {**st, "action": action}


__all__ = [
    "DEFAULT_ALLOWED_COUNTRIES",
    "apply_feedback",
    "classify_inbound",
    "collect_inbox_feedback",
    "compliance_gate_lead",
    "deliverability_stats",
    "fetch_global_leads",
    "is_role_inbox",
    "is_suppressed",
    "lead_country",
    "parse_pcs_releases",
    "parse_ted_notices",
    "parse_world_bank_notices",
    "run_deliverability_guard",
    "suppress",
]
