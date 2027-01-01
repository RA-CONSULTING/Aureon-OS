#!/usr/bin/env python3
"""Aureon Business Email Operator — send, receive, read, draft, verify and monitor business email.

Uses the connected OAuth2 Gmail account (`gaxlec@gmail.com`, verified Send-As
`garethleckey@msn.com`) through the sanctioned `gmail` CLI, plus Windows Credential
Manager readiness for any custom-domain IMAP/SMTP mailbox (e.g. `home.pl`).
No passwords are ever stored in code, git, `.env`, or logs.

Governance:
  * Sending requires ``approved=True`` (an explicit human instruction). Without it Aureon
    creates a review draft instead so a person approves before anything leaves the building.
  * Inbox monitoring, searching, reading, and priority triage are strictly read-only.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

PRIMARY_EMAIL = "gaxlec@gmail.com"
VERIFIED_ALIASES = ("gaxlec@gmail.com", "garethleckey@msn.com")

_TOKEN_REDACT_RE = re.compile(
    r"(?:gh[opsu]_[A-Za-z0-9_]{16,}|Bearer\s+[A-Za-z0-9._-]{16,}|ya29\.[A-Za-z0-9._-]{16,}|sk-[A-Za-z0-9_-]{16,})",
    re.I,
)

TRIAGE_RULES: List[tuple[str, str, tuple[str, ...]]] = [
    ("ops_alert", "HIGH", ("deployment failed", "build failed", "failed for", "error", "outage", "security alert", "security report", "certificate", "expir", "undeliverable", "returns http 403")),
    ("lead_or_client", "HIGH", ("collaboration", "partnership", "proposal", "quote", "enquiry", "inquiry", "pilot", "invoice request", "contract", "meeting", "investor", "grant")),
    ("finance", "MEDIUM", ("invoice", "payment", "receipt", "clearpay", "bank", "hmrc", "vat", "statement", "refund")),
    ("account_admin", "MEDIUM", ("password", "verify", "confirm your", "sign-in", "login", "reset", "search console")),
    ("newsletter_or_promo", "LOW", ("newsletter", "is live", "bargains", "deals", "substack", "digest", "daily", "weekly", "join our", "writing plan", "webinar")),
]
OPS_SENDERS = ("vercel", "github", "cloudflare", "home.pl", "google cloud", "sentry", "search console")


def _redact(text: str) -> str:
    return _TOKEN_REDACT_RE.sub("[REDACTED_TOKEN]", str(text or ""))


def _gmail_bin() -> str:
    return shutil.which("gmail") or shutil.which("gmail.cmd") or ""


def _run(args: List[str], timeout: int = 30) -> tuple[bool, str, str]:
    exe = _gmail_bin()
    if not exe:
        return False, "", "gmail CLI not available"
    try:
        p = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode == 0, _redact(p.stdout or ""), _redact(p.stderr or "")
    except Exception as exc:  # pragma: no cover - environment dependent
        return False, "", f"{type(exc).__name__}: {exc}"


def _win_safe(text: str) -> str:
    """cmd.exe-safe inline argument (Windows .cmd shim rules)."""
    return str(text).replace('"', "'").replace("%", "%%")


def parse_message_table(raw: str) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    for ln in raw.splitlines():
        s = ln.strip()
        if not s or s.startswith(("ID ", "---")):
            continue
        cols = re.split(r"\s{2,}", s)
        if len(cols) >= 3 and re.match(r"^[0-9a-f]{12,}$", cols[0], re.I):
            rows.append({"id": cols[0], "from": cols[1], "subject": cols[2], "date": cols[3] if len(cols) > 3 else ""})
    return rows


def triage_message(msg: Dict[str, str]) -> Dict[str, str]:
    subj = msg.get("subject", "").lower()
    sender = msg.get("from", "").lower()
    if any(s in sender for s in OPS_SENDERS) and any(k in subj for k in ("fail", "error", "alert", "expir", "403", "down", "prevent")):
        return {**msg, "category": "ops_alert", "priority": "HIGH"}
    for cat, prio, keys in TRIAGE_RULES:
        if any(k in subj for k in keys):
            return {**msg, "category": cat, "priority": prio}
    if subj.startswith(("re:", "odp:", "fw:", "fwd:")):
        return {**msg, "category": "conversation_reply", "priority": "MEDIUM"}
    return {**msg, "category": "general", "priority": "LOW"}


def monitor_business_inbox(*, query: str = "is:unread in:inbox", max_messages: int = 20) -> Dict[str, Any]:
    """Read-only inbox monitor: fetch, triage and prioritise business email."""
    t0 = time.perf_counter()
    ok, out, err = _run(["readonly", "search", _win_safe(query), "--max", str(max(1, min(50, int(max_messages))))])
    if not ok:
        return {"ok": False, "error": err[:200], "messages": []}
    msgs = [triage_message(m) for m in parse_message_table(out)]
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    msgs.sort(key=lambda m: order.get(m["priority"], 3))
    by_cat: Dict[str, int] = {}
    for m in msgs:
        by_cat[m["category"]] = by_cat.get(m["category"], 0) + 1
    return {
        "ok": True,
        "account": PRIMARY_EMAIL,
        "verified_aliases": list(VERIFIED_ALIASES),
        "query": query,
        "total": len(msgs),
        "high_priority": [m for m in msgs if m["priority"] == "HIGH"],
        "medium_priority": [m for m in msgs if m["priority"] == "MEDIUM"],
        "low_priority": [m for m in msgs if m["priority"] == "LOW"],
        "by_category": by_cat,
        "messages": msgs,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "read_only": True,
    }


def read_business_email(message_id: str, *, max_chars: int = 4000) -> Dict[str, Any]:
    """Read the full headers and plain-text body of one business email by Gmail message ID (read-only)."""
    mid = re.sub(r"[^A-Za-z0-9:_-]+", "", str(message_id or "").strip())
    if not mid:
        return {"ok": False, "error": "message_id is required"}
    ok, out, err = _run(["readonly", "get", mid], timeout=25)
    if not ok:
        return {"ok": False, "message_id": mid, "error": (err or out)[:240]}
    headers: Dict[str, str] = {}
    body_lines: List[str] = []
    in_body = False
    for ln in out.splitlines():
        if not in_body and ln.strip() == "---":
            in_body = True
            continue
        if not in_body and ":" in ln:
            k, _, v = ln.partition(":")
            headers[k.strip().lower()] = v.strip()
        else:
            body_lines.append(ln)
    body = "\n".join(body_lines).strip()
    return {
        "ok": True,
        "message_id": mid,
        "from": headers.get("from", ""),
        "to": headers.get("to", ""),
        "subject": headers.get("subject", ""),
        "date": headers.get("date", ""),
        "body": body[: max(200, int(max_chars))],
        "truncated": len(body) > max(200, int(max_chars)),
        "read_only": True,
    }


def list_business_drafts(*, max_drafts: int = 10) -> Dict[str, Any]:
    """List current business email drafts waiting for human review (read-only)."""
    ok, out, err = _run(["readonly", "drafts", "--max", str(max(1, min(30, int(max_drafts))))], timeout=20)
    if not ok:
        return {"ok": False, "error": (err or out)[:200], "drafts": []}
    drafts: List[Dict[str, str]] = []
    for ln in out.splitlines():
        s = ln.strip()
        if not s or s.startswith(("ID ", "DRAFT", "---", "No ")):
            continue
        cols = re.split(r"\s{2,}", s)
        if cols:
            drafts.append({"id": cols[0], "summary": " | ".join(cols[1:])[:140]})
    return {"ok": True, "account": PRIMARY_EMAIL, "count": len(drafts), "drafts": drafts, "read_only": True}


def create_business_email_draft(*, to: str, subject: str, body: str) -> Dict[str, Any]:
    """Create a review draft in Business Gmail without sending (always safe)."""
    return send_business_email(to=to, subject=subject, body=body, approved=False)


def send_business_email(*, to: str, subject: str, body: str, approved: bool = False) -> Dict[str, Any]:
    """Send as the business (approved=True) or create a review draft (approved=False)."""
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", str(to or "")):
        return {"ok": False, "error": f"invalid recipient: {to!r}"}
    with tempfile.TemporaryDirectory(prefix="aureon_mail_") as td:
        bf = Path(td) / "body.txt"
        bf.write_text(str(body or ""), encoding="utf-8")
        verb = "send" if approved else "create-draft"
        ok, out, err = _run(["mutate", verb, "--to", to, "--subject", _win_safe(subject), "--body-file", str(bf)], timeout=45)
    m = re.search(r"ID=([0-9a-zA-Z_-]+)", out) or re.search(r"\b([0-9a-f]{12,})\b", out)
    return {
        "ok": ok,
        "action": "sent" if (ok and approved) else ("draft_created" if ok else "failed"),
        "to": to,
        "subject": subject,
        "message_id": m.group(1) if m else "",
        "error": None if ok else (err or out)[:240],
        "approved_by_human": bool(approved),
    }


def verify_email_received(subject: str, *, timeout_sec: float = 30.0) -> Dict[str, Any]:
    """Poll the inbox until a message with this subject arrives."""
    t0 = time.time()
    words = re.sub(r"[^A-Za-z0-9 ]+", " ", subject).strip()
    while time.time() - t0 < timeout_sec:
        ok, out, _ = _run(["readonly", "search", f"subject:({words}) in:inbox newer_than:1d", "--max", "3"])
        rows = parse_message_table(out) if ok else []
        if rows:
            return {"ok": True, "received": True, "message": rows[0], "seconds": round(time.time() - t0, 1)}
        time.sleep(3)
    return {"ok": False, "received": False, "seconds": round(time.time() - t0, 1)}


def probe_custom_domain_mailbox_status() -> Dict[str, Any]:
    """Check both live OAuth2 Gmail and optional OS-vault custom-domain IMAP/SMTP readiness."""
    from aureon.integrations.business_website_and_vault_bridge import (
        MAILBOX_REQUIRED_KEYS,
        SovereignCredentialVault,
    )

    vault_st = SovereignCredentialVault.service_status("business_imap_smtp", required_keys=MAILBOX_REQUIRED_KEYS)
    return {
        "ok": True,
        "primary_oauth2_gmail": PRIMARY_EMAIL,
        "verified_aliases": list(VERIFIED_ALIASES),
        "gmail_cli_available": bool(_gmail_bin()),
        "custom_domain_imap_smtp": vault_st,
    }


def triage_and_summarize_inbox(
    *,
    query: str = "in:inbox",
    max_messages: int = 18,
    read_top_urgent: bool = True,
) -> Dict[str, Any]:
    """Full business inbox triage + excerpt of top urgent item for human executive briefing."""
    mon = monitor_business_inbox(query=query, max_messages=max_messages)
    if not mon.get("ok"):
        return mon
    top_preview: Dict[str, Any] | None = None
    high = list(mon.get("high_priority") or [])
    if read_top_urgent and high:
        top_preview = read_business_email(high[0]["id"], max_chars=900)
    return {
        **mon,
        "top_urgent_preview": top_preview,
        "drafts_summary": list_business_drafts(max_drafts=5),
    }


def run_business_email_roundtrip_selftest(*, to: str = PRIMARY_EMAIL) -> Dict[str, Any]:
    """Aureon proves send -> receive -> monitor end to end on the business mailbox."""
    stamp = time.strftime("%H%M%S")
    subject = f"Aureon-OS self-test {stamp}"
    body = (
        "This email was sent by Aureon-OS itself through its Business Email Operator.\n"
        "Aureon will now confirm it arrived and triage the inbox.\n\nNo action needed."
    )
    sent = send_business_email(to=to, subject=subject, body=body, approved=True)
    recv = verify_email_received(subject) if sent["ok"] else {"ok": False, "received": False}
    mon = monitor_business_inbox(max_messages=15)
    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        get_thought_bus().publish(
            Thought(
                source="business_email_operator",
                topic="aureon.business_email.roundtrip",
                payload={"sent": sent["ok"], "received": recv.get("received"), "high_priority": len(mon.get("high_priority") or [])},
            )
        )
    except Exception:
        pass
    return {
        "ok": bool(sent["ok"] and recv.get("received") and mon.get("ok")),
        "send": sent,
        "receive": recv,
        "monitor": {k: mon.get(k) for k in ("total", "by_category", "high_priority")},
    }


__all__ = [
    "PRIMARY_EMAIL",
    "VERIFIED_ALIASES",
    "create_business_email_draft",
    "list_business_drafts",
    "monitor_business_inbox",
    "parse_message_table",
    "probe_custom_domain_mailbox_status",
    "read_business_email",
    "run_business_email_roundtrip_selftest",
    "send_business_email",
    "triage_and_summarize_inbox",
    "triage_message",
    "verify_email_received",
]
