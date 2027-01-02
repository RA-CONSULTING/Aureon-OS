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

import email as email_stdlib
import imaplib
import mimetypes
import re
import shutil
import smtplib
import ssl
import subprocess
import tempfile
import time
from email.header import decode_header
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence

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


def polish_business_email_draft_copy(*, subject: str, body: str, dialect: str = "en-GB") -> Dict[str, Any]:
    """Run Aureon's unified Grammar, Spelling, Clarity & Human-Voice Suite on an outbound email draft."""
    from aureon.intelligence.sovereign_writing_grammar_clarity_suite import audit_and_polish_writing

    subj_res = audit_and_polish_writing(subject, mode="prompt", dialect=dialect)
    body_res = audit_and_polish_writing(body, mode="email", dialect=dialect)
    return {
        "ok": bool(body_res["ok"]),
        "dialect": dialect,
        "polished_subject": subj_res["polished_text"],
        "polished_body": body_res["polished_text"],
        "overall_writing_score": body_res["after"]["overall_writing_score"],
        "ai_screening_risk": body_res["after"]["ai_screening_risk"],
        "changes_applied_count": subj_res["changes_applied_count"] + body_res["changes_applied_count"],
        "body_audit": body_res,
    }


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
    words = re.sub(r"[^A-Za-z0-9_ ]+", " ", subject).strip()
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


def _decode_mime_header(raw: str) -> str:
    parts = decode_header(str(raw or ""))
    out: List[str] = []
    for chunk, enc in parts:
        if isinstance(chunk, bytes):
            out.append(chunk.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(str(chunk))
    return "".join(out).strip()


def _load_custom_mailbox_runtime(service: str = "business_imap_smtp") -> Dict[str, str] | None:
    from aureon.integrations.business_website_and_vault_bridge import (
        MAILBOX_REQUIRED_KEYS,
        SovereignCredentialVault,
    )

    env = SovereignCredentialVault.load_runtime_env_for_service(
        service,
        allowed_keys=(*MAILBOX_REQUIRED_KEYS, "BUSINESS_IMAP_PORT", "BUSINESS_SMTP_PORT"),
    )
    if not all(str(env.get(k) or "").strip() for k in MAILBOX_REQUIRED_KEYS):
        return None
    return {
        "service": service,
        "imap_host": env["BUSINESS_IMAP_HOST"].strip(),
        "imap_port": str(env.get("BUSINESS_IMAP_PORT") or "993").strip(),
        "smtp_host": env["BUSINESS_SMTP_HOST"].strip(),
        "smtp_port": str(env.get("BUSINESS_SMTP_PORT") or "465").strip(),
        "user": env["BUSINESS_MAIL_USER"].strip(),
        "password": env["BUSINESS_MAIL_PASSWORD"].strip(),
    }


def _open_imap(cfg: Dict[str, str], ctx: ssl.SSLContext, timeout: float) -> imaplib.IMAP4:
    """Connect to IMAP with strict TLS (STARTTLS on 143, or SSL on 993 with strict STARTTLS 143 fallback)."""
    port = int(cfg["imap_port"])
    if port == 143:
        conn = imaplib.IMAP4(cfg["imap_host"], 143, timeout=timeout)
        conn.starttls(ssl_context=ctx)
        return conn
    try:
        return imaplib.IMAP4_SSL(cfg["imap_host"], port, ssl_context=ctx, timeout=timeout)
    except ssl.SSLCertVerificationError:
        conn = imaplib.IMAP4(cfg["imap_host"], 143, timeout=timeout)
        conn.starttls(ssl_context=ctx)
        return conn


def _open_smtp(cfg: Dict[str, str], ctx: ssl.SSLContext, timeout: float) -> smtplib.SMTP:
    """Connect to SMTP with strict TLS (STARTTLS on 587, or SSL on 465 with strict STARTTLS 587 fallback)."""
    port = int(cfg["smtp_port"])
    if port == 587:
        conn = smtplib.SMTP(cfg["smtp_host"], 587, timeout=timeout)
        conn.ehlo()
        conn.starttls(context=ctx)
        conn.ehlo()
        return conn
    try:
        return smtplib.SMTP_SSL(cfg["smtp_host"], port, context=ctx, timeout=timeout)
    except ssl.SSLCertVerificationError:
        conn = smtplib.SMTP(cfg["smtp_host"], 587, timeout=timeout)
        conn.ehlo()
        conn.starttls(context=ctx)
        conn.ehlo()
        return conn


def test_custom_domain_mailbox_connection(*, service: str = "business_imap_smtp", timeout: float = 12.0) -> Dict[str, Any]:
    """Read-only live authentication check for custom-domain IMAP & SMTP with strict TLS (from OS vault)."""
    cfg = _load_custom_mailbox_runtime(service)
    if cfg is None:
        return {
            "ok": False,
            "configured": False,
            "error": "Custom-domain mailbox not configured in Windows Credential Manager (AureonOS/Business/business_imap_smtp).",
            "secrets_exposed": False,
        }
    ctx = ssl.create_default_context()
    imap_ok = False
    smtp_ok = False
    inbox_count = 0
    errors: List[str] = []
    try:
        with _open_imap(cfg, ctx, timeout) as imap:
            imap.login(cfg["user"], cfg["password"])
            typ, data = imap.select("INBOX", readonly=True)
            if typ == "OK" and data and data[0]:
                inbox_count = int(data[0].decode("ascii", errors="ignore") or 0)
            imap_ok = True
    except Exception as exc:
        errors.append(f"IMAP: {type(exc).__name__}: {str(exc)[:120]}")

    try:
        with _open_smtp(cfg, ctx, timeout) as smtp:
            smtp.login(cfg["user"], cfg["password"])
            smtp_ok = True
    except Exception as exc:
        errors.append(f"SMTP: {type(exc).__name__}: {str(exc)[:120]}")

    return {
        "ok": imap_ok and smtp_ok,
        "configured": True,
        "imap_host": cfg["imap_host"],
        "smtp_host": cfg["smtp_host"],
        "imap_connected": imap_ok,
        "smtp_connected": smtp_ok,
        "inbox_messages_total": inbox_count,
        "errors": errors,
        "secrets_exposed": False,
    }


def monitor_custom_domain_inbox(*, service: str = "business_imap_smtp", max_messages: int = 15, timeout: float = 15.0) -> Dict[str, Any]:
    """Read-only IMAP monitor & priority triage for a custom-domain business mailbox (strict TLS)."""
    cfg = _load_custom_mailbox_runtime(service)
    if cfg is None:
        return {"ok": False, "configured": False, "error": "Custom-domain mailbox not configured.", "messages": []}
    ctx = ssl.create_default_context()
    rows: List[Dict[str, str]] = []
    try:
        with _open_imap(cfg, ctx, timeout) as imap:
            imap.login(cfg["user"], cfg["password"])
            imap.select("INBOX", readonly=True)
            typ, data = imap.search(None, "ALL")
            ids = (data[0].split() if (typ == "OK" and data and data[0]) else [])[-max(1, min(40, int(max_messages))):]
            for mid in reversed(ids):
                ft, fdata = imap.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
                if ft != "OK" or not fdata or not isinstance(fdata[0], tuple):
                    continue
                msg = email_stdlib.message_from_bytes(fdata[0][1])
                rows.append(
                    triage_message(
                        {
                            "id": mid.decode("ascii", errors="ignore"),
                            "from": _decode_mime_header(msg.get("From", ""))[:80],
                            "subject": _decode_mime_header(msg.get("Subject", ""))[:120],
                            "date": str(msg.get("Date", ""))[:40],
                        }
                    )
                )
    except Exception as exc:
        return {"ok": False, "configured": True, "error": f"{type(exc).__name__}: {str(exc)[:160]}", "messages": []}

    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    rows.sort(key=lambda m: order.get(m["priority"], 3))
    return {
        "ok": True,
        "configured": True,
        "imap_host": cfg["imap_host"],
        "total": len(rows),
        "high_priority": [m for m in rows if m["priority"] == "HIGH"],
        "messages": rows,
        "read_only": True,
    }


def send_custom_domain_email(
    *,
    to: str,
    subject: str,
    body: str,
    html_body: str = "",
    bcc: str = "",
    always_bcc_director: bool = True,
    from_display_name: str = "Aureon Executive Office · R&A Consulting",
    reply_to: str = "",
    inline_images: Mapping[str, Path | str] | None = None,
    attachments: Sequence[Path | str] | None = None,
    calendar_ics: str = "",
    calendar_method: str = "REQUEST",
    extra_headers: Mapping[str, str] | None = None,
    service: str = "business_imap_smtp",
    approved: bool = False,
    timeout: float = 45.0,
) -> Dict[str, Any]:
    """Send multipart HTML/plain-text corporate email with CID icons, RFC metadata & media attachments via TLS SMTP."""
    if not approved:
        return {
            "ok": False,
            "blocked": True,
            "action": "approval_required",
            "error": "approved=True is required before sending outbound custom-domain email.",
        }
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", str(to or "")):
        return {"ok": False, "error": f"invalid recipient: {to!r}"}
    cfg = _load_custom_mailbox_runtime(service)
    if cfg is None:
        return {"ok": False, "configured": False, "error": "Custom-domain mailbox not configured."}

    sender_addr = cfg["user"]
    sender_domain = sender_addr.split("@")[-1] if "@" in sender_addr else "aureonzorzatechnologies.pl"
    msg = EmailMessage()
    msg["From"] = formataddr((str(from_display_name).strip(), sender_addr)) if from_display_name else sender_addr
    msg["To"] = to
    msg["Reply-To"] = str(reply_to or sender_addr)
    msg["Subject"] = str(subject)
    msg["Date"] = formatdate(localtime=False)
    msg_id = make_msgid(domain=sender_domain)
    msg["Message-ID"] = msg_id
    msg["X-Mailer"] = "Aureon-OS Sovereign Executive Mailer/2.0"
    for hk, hv in (extra_headers or {}).items():
        k_clean = re.sub(r"[\r\n:]+", "", str(hk or "")).strip()
        v_clean = re.sub(r"[\r\n]+", " ", str(hv or "")).strip()
        if k_clean and v_clean and k_clean.lower() not in ("from", "to", "subject", "date", "message-id"):
            msg[k_clean] = v_clean

    msg.set_content(str(body or ""), subtype="plain", charset="utf-8")
    inline_count = 0
    if html_body:
        msg.add_alternative(str(html_body), subtype="html", charset="utf-8")
        html_part = msg.get_payload()[-1]
        for cid, img_ref in (inline_images or {}).items():
            p_img = Path(img_ref)
            if not p_img.is_file():
                continue
            ctype, _ = mimetypes.guess_type(p_img.name)
            maintype, subtype = (ctype or "image/png").split("/", 1)
            clean_cid = str(cid).strip().strip("<>")
            html_part.add_related(
                p_img.read_bytes(),
                maintype=maintype,
                subtype=subtype,
                cid=f"<{clean_cid}>",
                filename=p_img.name,
            )
            inline_count += 1

    if calendar_ics and "BEGIN:VCALENDAR" in str(calendar_ics):
        msg.add_alternative(
            str(calendar_ics),
            subtype="calendar",
            charset="utf-8",
            params={"method": str(calendar_method or "REQUEST").upper().strip()},
        )

    attached_files: List[Dict[str, Any]] = []
    for att_ref in attachments or ():
        p_att = Path(att_ref)
        if not p_att.is_file():
            continue
        ctype, _ = mimetypes.guess_type(p_att.name)
        if p_att.suffix.lower() == ".mp3":
            ctype = "audio/mpeg"
        elif p_att.suffix.lower() == ".mp4":
            ctype = "video/mp4"
        maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
        raw = p_att.read_bytes()
        msg.add_attachment(raw, maintype=maintype, subtype=subtype, filename=p_att.name)
        attached_files.append({"filename": p_att.name, "mime": f"{maintype}/{subtype}", "size_kb": round(len(raw) / 1024.0, 1)})

    ctx = ssl.create_default_context()
    bcc_clean = str(bcc or "").strip()
    if not bcc_clean and always_bcc_director and to.lower() != PRIMARY_EMAIL.lower():
        bcc_clean = PRIMARY_EMAIL
    to_addrs = [to]
    if bcc_clean and re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", bcc_clean) and bcc_clean.lower() != to.lower():
        to_addrs.append(bcc_clean)
    try:
        with _open_smtp(cfg, ctx, timeout) as smtp:
            smtp.login(cfg["user"], cfg["password"])
            smtp.send_message(msg, to_addrs=to_addrs)
        return {
            "ok": True,
            "action": "sent",
            "to": to,
            "bcc_delivered": len(to_addrs) > 1,
            "subject": subject,
            "message_id": msg_id,
            "multipart_html": bool(html_body),
            "inline_images_count": inline_count,
            "attachments": attached_files,
            "metadata_headers_count": len(extra_headers or {}) + 3,
            "approved_by_human": True,
            "secrets_exposed": False,
        }
    except Exception as exc:
        return {"ok": False, "action": "failed", "error": f"{type(exc).__name__}: {str(exc)[:160]}", "secrets_exposed": False}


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


def monitor_all_business_mailboxes(*, max_per_box: int = 10, include_gmail: bool = True) -> Dict[str, Any]:
    """Unified read-only triage across Gmail OAuth2 and all configured Home.pl custom-domain mailboxes."""
    t0 = time.perf_counter()
    accounts: Dict[str, Any] = {}
    all_high: List[Dict[str, Any]] = []
    connected_count = 0

    if include_gmail:
        gm = monitor_business_inbox(query="in:inbox", max_messages=max_per_box)
        accounts["gaxlec@gmail.com"] = {
            "ok": bool(gm.get("ok")),
            "type": "oauth2_gmail",
            "total_sampled": int(gm.get("total") or 0),
            "high_count": len(gm.get("high_priority") or []),
            "error": gm.get("error"),
        }
        if gm.get("ok"):
            connected_count += 1
            for m in gm.get("high_priority") or []:
                all_high.append({**m, "mailbox": "gaxlec@gmail.com"})

    for label, svc in (
        ("aureon@aureonzorzatechnologies.pl", "business_imap_smtp"),
        ("admin@aureonzorzatechnologies.pl", "mailbox_admin_pl"),
        ("enquiries@srcengineering.co.uk", "mailbox_enquiries_src"),
        ("gary@aureonzorzatechnologies.com", "mailbox_gary_com"),
    ):
        res = monitor_custom_domain_inbox(service=svc, max_messages=max_per_box)
        accounts[label] = {
            "ok": bool(res.get("ok")),
            "type": "homepl_imap_starttls",
            "vault_service": svc,
            "configured": bool(res.get("configured")),
            "total_sampled": int(res.get("total") or 0),
            "high_count": len(res.get("high_priority") or []),
            "error": res.get("error"),
        }
        if res.get("ok"):
            connected_count += 1
            for m in res.get("high_priority") or []:
                all_high.append({**m, "mailbox": label})

    return {
        "ok": connected_count >= 1,
        "connected_mailboxes": connected_count,
        "total_mailboxes_tracked": len(accounts),
        "high_priority_total": len(all_high),
        "high_priority": all_high[:20],
        "mailboxes": accounts,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "read_only": True,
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
    "monitor_all_business_mailboxes",
    "monitor_business_inbox",
    "monitor_custom_domain_inbox",
    "parse_message_table",
    "probe_custom_domain_mailbox_status",
    "read_business_email",
    "run_business_email_roundtrip_selftest",
    "send_business_email",
    "send_custom_domain_email",
    "test_custom_domain_mailbox_connection",
    "triage_and_summarize_inbox",
    "triage_message",
    "verify_email_received",
]
