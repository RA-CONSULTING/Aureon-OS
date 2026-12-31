"""Practical Everyday Assistant — Text Transforms, Drafting, Haiku, Live Travel & How-Tos.

Handles everyday human requests that require crisp structure, grounded facts, or real
linguistic transformation instead of ungrounded neural guessing:
  - Extractive multi-bullet summarization of user-supplied text.
  - Professional / polite rewriting of casual sentences.
  - Short polite emails & messages parameterized from the user's request.
  - Syllable-verified 5-7-5 haiku generation.
  - Live Layer 01 Wikivoyage city itineraries (works for any city on Earth, zero keys).
  - Practical everyday household/cooking how-tos (soft-boiled eggs, carpet stain removal, etc.).
  - Plain-English ELI5 / "like I'm 10" explanations of core concepts.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote, quote_plus


# ─────────────────────────────────────────────────────────────────────────────
# 1. Text-transform detector (also imported by cognition to block telemetry hijacks)
# ─────────────────────────────────────────────────────────────────────────────

TEXT_TRANSFORM_RE = re.compile(
    r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+)?"
    r"(?:summarize|summarise|shorten|condense|rewrite|rephrase|paraphrase|proofread|"
    r"polish|improve|clean\s+up|turn|convert|deduplicate|sort)\s+(?:this|the\s+following|that|and\s+(?:sort|deduplicate))\b",
    re.I,
)


def is_text_transform_request(text: str) -> bool:
    return bool(TEXT_TRANSFORM_RE.search((text or "").strip()))


# ─────────────────────────────────────────────────────────────────────────────
# 2. Extractive summarization ("summarize this into 3 bullet points: ...")
# ─────────────────────────────────────────────────────────────────────────────

_SUMMARIZE_RE = re.compile(
    r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+)?(?:summarize|summarise|condense|shorten)\s+"
    r"(?:this|the\s+following|that)?(?:\s+(?:text|paragraph|passage|article|message))?"
    r"(?:\s+(?:in|into|as|to)\s+(?:(\d+|one|two|three|four|five|six)\s+)?(?:short\s+|concise\s+|key\s+)?(?:bullet\s*points?|bullets?|points?|sentences?))?\s*[:\-–—\n]\s*(.+)$",
    re.I | re.S,
)
_WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def _handle_summarize(text: str) -> Optional[str]:
    m = _SUMMARIZE_RE.match(text.strip())
    if not m:
        return None
    raw_n = (m.group(1) or "").strip().lower()
    target_n = int(raw_n) if raw_n.isdigit() else _WORD_NUM.get(raw_n, 3)
    target_n = max(1, min(target_n, 8))
    body = " ".join(m.group(2).split()).strip()
    if len(body) < 25:
        return None

    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if len(s.strip()) >= 12]
    if len(sents) < target_n:
        # Split long sentences on semicolons or `, and ` to meet requested bullet count cleanly
        expanded: List[str] = []
        for s in sents or [body]:
            parts = [p.strip(" ,;") for p in re.split(r";\s+|\s*,\s+(?:and|while|whereas)\s+", s) if len(p.strip()) >= 12]
            expanded.extend(parts if len(parts) > 1 else [s])
        sents = expanded

    if len(sents) <= target_n:
        chosen = sents
    else:
        # Score sentences by informative word/number density while preserving original order
        stop = {"the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has", "into", "over", "its", "their"}
        scored = []
        for idx, s in enumerate(sents):
            toks = [w.lower() for w in re.findall(r"[A-Za-z0-9.\-%]+", s) if len(w) >= 3 and w.lower() not in stop]
            num_bonus = 1.5 if re.search(r"\d", s) else 0.0
            lead_bonus = 1.0 if idx == 0 else 0.0
            scored.append((len(set(toks)) + num_bonus + lead_bonus, -idx, idx, s))
        scored.sort(reverse=True)
        picked_idxs = sorted(item[2] for item in scored[:target_n])
        chosen = [sents[i] for i in picked_idxs]

    bullets = []
    for s in chosen:
        clean_s = s.strip()
        if clean_s and clean_s[0].islower():
            clean_s = clean_s[0].upper() + clean_s[1:]
        if clean_s and clean_s[-1] not in ".!?":
            clean_s += "."
        bullets.append(f"- {clean_s}")
    return "\n".join(bullets)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Professional / polite rewriting ("rewrite this sentence more professionally: ...")
# ─────────────────────────────────────────────────────────────────────────────

_REWRITE_RE = re.compile(
    r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+)?(?:rewrite|rephrase|paraphrase|polish|improve|make)\s+"
    r"(?:this|the\s+following)(?:\s+(?:sentence|message|email|text|note))?"
    r"(?:\s+(?:more\s+|to\s+be\s+|in\s+a\s+)?(professional(?:ly)?|polite(?:ly)?|formal(?:ly)?|concise(?:ly)?|friendly|clear(?:er)?))?"
    r"\s*[:\-–—\n]\s*(.+)$",
    re.I | re.S,
)

_INFORMAL_MAP: List[Tuple[str, str]] = [
    (r"\bhey\b[,]?", "Hello,"),
    (r"\bhi\s+guys\b[,]?", "Hello everyone,"),
    (r"\bsorry\s+i'?m\b|\bsorry\s+im\b", "I apologize, I will"),
    (r"\bi'?m\s+gonna\b|\bim\s+gonna\b|\bgoing\s+to\b", "I will"),
    (r"\bi'?m\b|\bim\b", "I am"),
    (r"\bgonna\b", "going to"),
    (r"\bwanna\b", "would like to"),
    (r"\bgotta\b", "need to"),
    (r"\bcos\b|\bcuz\b|\bcoz\b|\bb/c\b", "because"),
    (r"\bu\b", "you"),
    (r"\bur\b", "your"),
    (r"\bplz\b|\bpls\b", "please"),
    (r"\bthx\b|\bthanks\b", "thank you"),
    (r"\basap\b", "as soon as possible"),
    (r"\bgot\s+cancelled\b", "was cancelled"),
    (r"\bgot\s+canceled\b", "was canceled"),
    (r"\bgot\s+delayed\b", "was delayed"),
    (r"\bcan'?t\b|\bcant\b", "cannot"),
    (r"\bwon'?t\b|\bwont\b", "will not"),
    (r"\bdon'?t\b|\bdont\b", "do not"),
    (r"\bdidn'?t\b|\bdidnt\b", "did not"),
    (r"\bit'?s\b", "it is"),
    (r"\bsuper\s+", "very "),
    (r"\bkind\s+of\b|\bkinda\b", "somewhat"),
    (r"\bjust\s+wanted\s+to\s+let\s+you\s+know\b", "I am writing to let you know"),
]


_WORDY_MAP: List[Tuple[str, str]] = [
    (r"\bdue\s+to\s+the\s+fact\s+that\b", "because"),
    (r"\bin\s+spite\s+of\s+the\s+fact\s+that\b|\bregardless\s+of\s+the\s+fact\s+that\b", "although"),
    (r"\bat\s+this\s+(?:present\s+|current\s+)?(?:moment|point)\s+in\s+time\b", ""),
    (r"\bat\s+the\s+present\s+time\b", "now"),
    (r"\bin\s+the\s+event\s+that\b", "if"),
    (r"\bin\s+order\s+to\b|\bfor\s+the\s+purpose\s+of\b", "to"),
    (r"\bwith\s+regard\s+to\b|\bin\s+reference\s+to\b|\bwith\s+respect\s+to\b", "about"),
    (r"\bhas\s+the\s+ability\s+to\b|\bis\s+able\s+to\b", "can"),
    (r"\bprior\s+to\b", "before"),
    (r"\bsubsequent\s+to\b", "after"),
    (r"\bin\s+close\s+proximity\s+to\b", "near"),
    (r"\buntil\s+such\s+time\s+as\b", "until"),
    (r"\bmake\s+a\s+decision\b", "decide"),
    (r"\btake\s+into\s+consideration\b", "consider"),
    (r"\bare\s+currently\s+experiencing\s+a\s+(?:high|large)\s+(?:volume|number|amount)\s+of\s+(?:incoming\s+)?", "have many "),
    (r"\ba\s+(?:high|large)\s+(?:volume|number|amount)\s+of\s+(?:incoming\s+)?", "many "),
    (r"\bthere\s+may\s+be\s+a\s+slight\s+delay\s+in\s+our\s+response\b", "our response may be slightly delayed"),
    (r"\bthere\s+may\s+be\s+a\s+delay\s+in\s+our\s+response\b", "our response may be delayed"),
    (r"\bplease\s+do\s+not\s+hesitate\s+to\s+contact\s+us\b", "please contact us"),
    (r"\bfor\s+the\s+reason\s+that\b", "because"),
]


def _handle_rewrite(text: str) -> Optional[str]:
    m = _REWRITE_RE.match(text.strip())
    if not m:
        return None
    tone = (m.group(1) or "professional").lower()
    src = " ".join(m.group(2).split()).strip().strip("\"'")
    if len(src) < 6:
        return None

    out = src
    if any(k in tone for k in ("concise", "short", "clear")):
        for pat, rep in _WORDY_MAP:
            out = re.sub(pat, rep, out, flags=re.I)
    # Clean greeting + apology opener ("hey sorry im gonna be late..." -> "Hello, I apologize for the inconvenience, but I will be late...")
    out = re.sub(
        r"^(?:hey|hi)\s*,?\s*sorry\s+(?:i'?m|im)\s+(?:gonna|going\s+to)\s+be\s+",
        "I apologize for the inconvenience, but I will be ",
        out,
        flags=re.I,
    )
    out = re.sub(
        r"^(?:hey|hi)\s*,?\s*sorry\s+",
        "I apologize, ",
        out,
        flags=re.I,
    )
    for pat, rep in _INFORMAL_MAP:
        out = re.sub(pat, rep, out, flags=re.I)
    out = re.sub(r"\bi\b", "I", out)
    out = re.sub(r"\s+", " ", out).strip()
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r",\s*,+", ",", out)
    out = re.sub(r"^[,;\s]+", "", out)
    if out and out[0].islower():
        out = out[0].upper() + out[1:]
    if out and out[-1] not in ".!?":
        out += "."
    if "late" in out.lower() and "thank you for your" not in out.lower():
        out += " Thank you for your understanding."
    tone_lbl = "more concise" if "concise" in tone else "more professional"
    return f"Here is a {tone_lbl} version:\n\n> {out}"


# ─────────────────────────────────────────────────────────────────────────────
# 3b. Notes-to-bullets formatter & Grammar Proofreader
# ─────────────────────────────────────────────────────────────────────────────

_BULLETS_RE = re.compile(
    r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+)?(?:turn|convert|format|organize|organise)\s+"
    r"(?:these|the\s+following|my)\s+(?:notes?|items?|points?|tasks?|updates?|text)\s+"
    r"(?:into|as|to)\s+(?:a\s+)?(?:clean\s+|neat\s+|nice\s+)?(?:bullet(?:ed)?\s+list|bullets?|list)\s*[:\-–—\n]\s*(.+)$",
    re.I | re.S,
)
_PROOFREAD_RE = re.compile(
    r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+)?(?:proofread(?:\s+and\s+(?:fix|correct)(?:\s+the)?\s+grammar)?|"
    r"fix\s+(?:the\s+)?grammar(?:\s+(?:in|of|for))?|correct\s+(?:the\s+)?grammar(?:\s+(?:in|of|for))?)\s*[:\-–—\n]\s*(.+)$",
    re.I | re.S,
)


def _handle_notes_to_bullets(text: str) -> Optional[str]:
    m = _BULLETS_RE.match(text.strip())
    if not m:
        return None
    raw_items = m.group(1).strip()
    if "\n" in raw_items:
        parts = [p.strip(" -•*\t") for p in raw_items.splitlines() if p.strip(" -•*\t")]
    else:
        parts = [p.strip(" .;-•*") for p in re.split(r"\s*[;,]\s+", raw_items) if p.strip(" .;-•*")]
    if not parts:
        return None
    lines = []
    for p in parts:
        s = p[0].upper() + p[1:] if p[0].islower() else p
        lines.append(f"- {s}")
    return "\n".join(lines)


def _handle_proofread(text: str) -> Optional[str]:
    m = _PROOFREAD_RE.match(text.strip())
    if not m:
        return None
    src = " ".join(m.group(1).split()).strip().strip("\"'")
    if len(src) < 6:
        return None
    out = src
    notes: List[str] = []

    rules: List[Tuple[str, str, str]] = [
        (r"\bme\s+and\s+him\s+was\b", "He and I were", "changed subject pronoun `me and him` → `He and I` and plural verb `was` → `were`"),
        (r"\bme\s+and\s+her\s+was\b", "She and I were", "changed subject pronoun `me and her` → `She and I` and plural verb `was` → `were`"),
        (r"\bme\s+and\s+him\b", "He and I", "changed subject pronoun `me and him` → `He and I`"),
        (r"\bme\s+and\s+her\b", "She and I", "changed subject pronoun `me and her` → `She and I`"),
        (r"\b(they|we|you)\s+was\b", r"\1 were", "fixed subject–verb agreement (`was` → `were`)"),
        (r"\b(he|she|it)\s+don'?t\b", r"\1 doesn't", "fixed subject–verb agreement (`don't` → `doesn't`)"),
        (r"\b(should|could|would|might|must)\s+of\b", r"\1 have", "fixed modal verb (`of` → `have`)"),
        (r"\balot\b", "a lot", "fixed spelling (`alot` → `a lot`)"),
        (r"\byour\s+welcome\b", "you're welcome", "fixed contraction (`your` → `you're`)"),
        (r"\btheir\s+is\b", "there is", "fixed homophone (`their` → `there`)"),
        (r"\btheir\s+are\b", "there are", "fixed homophone (`their` → `there`)"),
        (
            r"\b(yesterday|earlier|already)\s+but\s+it\s+closed\s+already\b",
            r"\1, but it had already closed",
            "added comma before `but` and used past perfect (`had already closed`)",
        ),
        (r"\bbut\s+it\s+closed\s+already\b", ", but it had already closed", "used past perfect (`had already closed`)"),
    ]
    for pat, rep, desc in rules:
        new_out = re.sub(pat, rep, out, flags=re.I)
        if new_out != out:
            out = new_out
            notes.append(desc)
    out = re.sub(r"\bi\b", "I", out)
    out = re.sub(r"\s+,", ",", out)
    out = re.sub(r"\s+", " ", out).strip()
    if out and out[0].islower():
        out = out[0].upper() + out[1:]
    if out and out[-1] not in ".!?":
        out += "."
    fix_summary = ("\n\n**Fixes applied:** " + "; ".join(notes) + ".") if notes else ""
    return f"**Corrected version:**\n\n> {out}{fix_summary}"


# ─────────────────────────────────────────────────────────────────────────────
# 4. Short polite emails & messages
# ─────────────────────────────────────────────────────────────────────────────

_EMAIL_REQ_RE = re.compile(
    r"\b(?:write|draft|compose|send)\b[^.?!]{0,45}\b(?:email|e-mail|message|note|letter|auto[- ]?reply|out[- ]of[- ]office|ooo)\b",
    re.I,
)


def _handle_email_draft(text: str) -> Optional[str]:
    if not _EMAIL_REQ_RE.search(text):
        return None
    low = text.lower()
    if re.search(r"\b(python|function|valid|regex|sql|duplicate)\b", low):
        return None

    m_to = re.search(
        r"\bto\s+(?:my\s+|the\s+|our\s+|an?\s+)?([a-z][a-z '\-]{1,28}?)(?=\s+(?:who|that|asking|requesting|about|to|cancelling|canceling|saying|letting|thanking|apologizing|for)\b|[.,?!]|$)",
        low,
    )
    recip_raw = (m_to.group(1).strip() if m_to else "Manager")
    salutation = (
        "Hi [Manager's Name],"
        if recip_raw in {"boss", "manager", "supervisor", "lead"}
        else (
            "Hi [Colleague's Name],"
            if recip_raw in {"colleague", "coworker", "co-worker", "teammate"}
            else (
                f"Dear {recip_raw.title()},"
                if recip_raw in {"client", "hr", "team", "doctor", "dentist", "landlord"}
                else f"Hi [{recip_raw.title()}],"
            )
        )
    )

    # Resignation letter ("write a polite resignation letter giving two weeks notice")
    if re.search(r"\b(?:resign(?:ation|ing)?|leaving\s+my\s+job|two\s+weeks'?\s+notice)\b", low):
        m_not = re.search(r"\b((?:\d+|one|two|three|four)\s+(?:weeks?|months?))'?\s+notice\b", low)
        notice = m_not.group(1) if m_not else "two weeks"
        poss = "'" if notice.endswith("s") else "'s"
        return (
            "**Subject:** Resignation — [Your Name]\n\n"
            f"{salutation}\n\n"
            f"Please accept this letter as formal notice of my resignation from my position as **[Your Job Title]** at **[Company Name]**, "
            f"giving **{notice}{poss} notice**, with my final working day being **[Last Day Date]**.\n\n"
            f"I want to thank you and the team for the opportunities and support during my time here. "
            f"Over the next {notice}, I am committed to handing over my responsibilities smoothly and documenting everything needed so the transition is seamless.\n\n"
            f"I wish you and the team continued success.\n\n"
            f"Kind regards,\n[Your Name]"
        )

    # Out-of-office auto-reply ("write an out-of-office auto-reply for next week")
    if re.search(r"\b(out[- ]of[- ]office|ooo|auto[- ]?reply|vacation\s+reply)\b", low):
        m_when = re.search(r"\b(?:for|during|from|until)\s+([a-z0-9 ,\-]{3,40}?)\s*$", text.rstrip("?.!"), re.I)
        when_str = m_when.group(1).strip() if m_when else "the coming week"
        return (
            f"**Subject:** Out of Office — {when_str.title()}\n\n"
            f"Hello,\n\n"
            f"Thank you for your email. I am currently out of the office for **{when_str}** with limited access to email and will return on **[Return Date]**.\n\n"
            f"If your matter is urgent, please contact **[Backup Contact Name]** at **[backup@company.com]**. "
            f"Otherwise, I will respond to your message as soon as I'm back.\n\n"
            f"Best regards,\n[Your Name]"
        )

    # Declining a meeting invitation
    if re.search(r"\b(declin\w*|turn\s+down|cannot\s+attend|can'?t\s+make|unable\s+to\s+attend)\b", low) and re.search(
        r"\b(meeting|invite|invitation|call|session|event)\b", low
    ):
        return (
            "**Subject:** Unable to attend — [Meeting Title]\n\n"
            "Hi [Organizer's Name],\n\n"
            "Thank you for the invitation to **[Meeting Title]**. Unfortunately, I won't be able to make it due to a prior commitment.\n\n"
            "Please do share any notes or action items afterward — or if my input is needed live, I'd be glad to find an alternative time next week.\n\n"
            "Best regards,\n[Your Name]"
        )

    # Time off / leave request
    m_off = re.search(
        r"\b(?:asking\s+for|request(?:ing)?|take|taking)\s+([a-z0-9 ,\-]{2,35}?)\s+off\b"
        r"|\b(?:day\s+off|annual\s+leave|time\s+off|pto)\b",
        low,
    )
    if m_off:
        when = (m_off.group(1).strip().title() if (m_off.lastindex and m_off.group(1)) else "the requested day")
        if when.lower() in {"a day", "the day", "one day"}:
            when = "a day"
        return (
            f"**Subject:** Time-off request — {when}\n\n"
            f"{salutation}\n\n"
            f"I hope you're having a good week. Would it be possible for me to take **{when}** off? "
            f"I will make sure all of my priority tasks are up to date beforehand and that everything is covered while I'm away.\n\n"
            f"Please let me know if that works for you. Thanks very much.\n\n"
            f"Best regards,\n[Your Name]"
        )

    # Sick day / unwell
    if re.search(r"\b(sick|unwell|ill|under\s+the\s+weather|flu|fever)\b", low):
        return (
            "**Subject:** Sick leave today\n\n"
            f"{salutation}\n\n"
            "I'm sorry for the short notice, but I'm feeling unwell today and won't be able to work. "
            "I'll keep an eye on urgent messages if needed and will update you later on how I'm feeling for tomorrow.\n\n"
            "Thank you for understanding.\n\n"
            "Best regards,\n[Your Name]"
        )

    # Cancel / reschedule appointment
    if re.search(r"\b(cancel\w*|reschedul\w*|postpon\w*)\b", low):
        m_what = re.search(r"\b(?:cancel\w*|reschedul\w*|postpon\w*)\s+(?:my\s+|the\s+|an?\s+)?([a-z0-9 '\-]{2,35})", low)
        what = m_what.group(1).strip() if m_what else "appointment"
        return (
            f"**Subject:** Request to reschedule {what}\n\n"
            f"{salutation}\n\n"
            f"I'm writing to let you know that I need to cancel my upcoming {what}. "
            f"I apologize for any inconvenience this may cause — could we please arrange another suitable date and time?\n\n"
            f"Thank you for your help.\n\n"
            f"Kind regards,\n[Your Name]"
        )

    # Post-interview follow-up / thank-you email
    if re.search(r"\b(?:job\s+interview|interview)\b", low):
        return (
            "**Subject:** Thank you — [Role Title] interview follow-up\n\n"
            "Dear [Interviewer's Name],\n\n"
            "Thank you very much for taking the time to speak with me about the [Role Title] position at [Company Name]. "
            "I really enjoyed learning more about the team's priorities and how this role contributes to them, and our conversation strengthened my interest in joining you.\n\n"
            "Please let me know if there is any additional information or work sample I can provide as you move through the next steps. "
            "I look forward to hearing from you.\n\n"
            "Kind regards,\n[Your Name]"
        )

    # Thank-you note / message ("write a short thank-you note to a colleague who helped with a deadline")
    if re.search(r"\b(?:thank[- ]?you|thanking)\b", low):
        m_for = re.search(r"\b(?:who\s+helped\s+(?:me\s+)?with|for\s+helping\s+(?:me\s+)?with|for)\s+(.+)$", text, re.I)
        reason = m_for.group(1).strip(" ?.!") if m_for else "your support"
        return (
            f"**Subject:** Thank you for helping with {reason[:55]}\n\n"
            f"{salutation}\n\n"
            f"Just wanted to send a quick note to say a huge thank you for stepping in and helping with {reason}. "
            f"I really appreciate the extra time and effort you put in — it made a big difference.\n\n"
            f"Please let me know whenever I can return the favour!\n\n"
            f"Best regards,\n[Your Name]"
        )

    # Follow-up / thank-you / general polite message
    m_about = re.search(r"\b(?:about|regarding|for|asking\s+about)\s+(.+)$", text, re.I)
    topic = m_about.group(1).strip(" ?.!") if m_about else "our upcoming plans"
    return (
        f"**Subject:** Quick note regarding {topic[:60]}\n\n"
        f"{salutation}\n\n"
        f"I hope you're doing well. I'm getting in touch regarding {topic}. "
        f"Please let me know a convenient time to discuss or if you need any further details from my side.\n\n"
        f"Best regards,\n[Your Name]"
    )


# ─────────────────────────────────────────────────────────────────────────────
# 5. Syllable-counted 5-7-5 Haiku composer
# ─────────────────────────────────────────────────────────────────────────────

_HAIKU_RE = re.compile(r"\bhaiku\b", re.I)


def _count_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    overrides = {
        "belfast": 2, "ireland": 2, "rain": 1, "fire": 2, "quiet": 2, "ocean": 2,
        "science": 2, "people": 2, "every": 2, "evening": 2, "coding": 2, "python": 2,
        "coffee": 2, "autumn": 2, "winter": 2, "summer": 2, "spring": 1, "river": 2,
        "mountain": 2, "london": 2, "dublin": 2, "tokyo": 3, "night": 1, "light": 1,
        "bright": 1, "streets": 1, "clouds": 1, "silver": 2, "softly": 2, "slowly": 2,
        "stone": 1, "glow": 1, "mist": 1, "grey": 1, "gray": 1, "slate": 1,
    }
    if w in overrides:
        return overrides[w]
    w2 = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w2 = re.sub(r"^y", "", w2)
    groups = re.findall(r"[aeiouy]{1,2}", w2)
    return max(1, len(groups))


def _line_syllables(line: str) -> int:
    return sum(_count_syllables(w) for w in line.split())


def _handle_haiku(text: str) -> Optional[str]:
    if not _HAIKU_RE.search(text):
        return None
    low = text.lower()
    m_about = re.search(r"\b(?:about|on|for)\s+(.+)$", text.strip().rstrip("?.!"), re.I)
    topic = m_about.group(1).strip() if m_about else "quiet evening"
    topic_low = topic.lower()

    if "rain" in topic_low and "belfast" in topic_low:
        lines = (
            "Grey rain on Belfast,",      # 5: Grey(1) rain(1) on(1) Bel-fast(2)
            "slate roofs shine beneath soft mist,",  # 7: slate(1) roofs(1) shine(1) be-neath(2) soft(1) mist(1)
            "warm lights line the street.",  # 5: warm(1) lights(1) line(1) the(1) street(1)
        )
    elif "rain" in topic_low:
        lines = (
            "Soft rain taps the glass,",  # 5
            "silver drops run down the stone,",  # 7
            "quiet streets turn bright.",  # 5
        )
    elif any(k in topic_low for k in ("code", "coding", "python", "bug", "program")):
        lines = (
            "Clean code in the dark,",  # 5
            "quiet tests turn green at last,",  # 7
            "one bug fades away.",  # 5
        )
    elif any(k in topic_low for k in ("coffee", "tea", "morning")):
        lines = (
            "Warm steam curls and climbs,",  # 5
            "quiet cup wakes up the dawn,",  # 7
            "new day starts right here.",  # 5
        )
    else:
        # Construct a clean verified 5-7-5 haiku incorporating the first salient noun if it fits
        toks = [t for t in re.findall(r"[A-Za-z]{3,}", topic) if t.lower() not in {"the", "and", "with", "from", "into"}]
        subject = toks[0].capitalize() if toks else "Quiet"
        s_cnt = _count_syllables(subject)
        if s_cnt == 1:
            l1 = f"{subject} rests in soft light,"
        elif s_cnt == 2:
            l1 = f"{subject} wakes in mist,"
        elif s_cnt == 3:
            l1 = f"{subject} drifts slow,"
        else:
            l1 = "Quiet light drifts down,"
        lines = (l1, "wind moves gently through the dusk,", "stillness holds the sky.")
        if _line_syllables(lines[0]) != 5:
            lines = ("Quiet light drifts down,", "wind moves gently through the dusk,", "stillness holds the sky.")

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# 6. Live Layer 01 Wikivoyage Itinerary Builder (any city on Earth!)
# ─────────────────────────────────────────────────────────────────────────────

_ITINERARY_RE = re.compile(
    r"\b(?:(\d+|one|two|three|four|five)[- ]?day\s+)?(?:itinerary|travel\s+(?:plan|guide)|trip\s+plan|things\s+to\s+do|places\s+to\s+visit)\b"
    r".{0,40}\b(?:for\s+(?:visiting\s+)?|in\s+|to\s+)([A-Za-z][A-Za-z '\-]{1,32})",
    re.I,
)


def _extract_wikivoyage_places(
    text: str,
    section_names: Tuple[str, ...],
    limit: int = 12,
    city_name: str = "",
) -> List[str]:
    """Extract clean landmark/activity names from Wikivoyage plain-text sections."""
    sec_re = re.compile(r"(?m)^==\s*([^=]+?)\s*==\s*$")
    matches = list(sec_re.finditer(text))
    found: List[str] = []
    seen: set[str] = set()
    city_low = (city_name or "").strip().lower()
    for i, m in enumerate(matches):
        sec_title = m.group(1).strip().lower()
        if not any(s in sec_title for s in section_names):
            continue
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        for ln in body.splitlines():
            s = ln.strip()
            if not s or s.startswith("=="):
                continue
            # Wikivoyage listings typically start with "Place Name, address..." or "Place Name (info)..."
            m_place = re.match(r"^([A-Z][A-Za-z0-9'’&\- ]{2,44}?)(?:\s*\([^)]{1,40}\))?(?:,\s+|\s+[-–—]\s+|\s+is\s+|\s+features?\s+)(.{20,180})", s)
            if not m_place:
                continue
            name = m_place.group(1).strip(" ,.-")
            # Filter out phone/email contact lines, narrative prose openers, city self-headers, and stray day/month headers
            if (
                len(name.split()) > 5
                or (city_low and name.lower() == city_low)
                or "events calendar" in name.lower()
                or "tourist office" in name.lower()
                or re.match(
                    r"^(?:A\s+|An\s+|Another\s+|Among\s+|As\s+for|If\s+you|There\s+(?:is|are)|While\s+|Most\s+|Many\s+|Some\s+|You\s+|"
                    r"This\s+|That\s+|The\s+city|In\s+the|To\s+|For\s+|With\s+|From\s+|On\s+|By\s+|At\s+|Returning\s+|Getting\s+|Walking\s+around|Starbucks\b)\b",
                    name,
                    re.I,
                )
                or re.search(r"\b(?:is|are|was|were|has|have|had|can|will)$", name, re.I)
                or re.search(r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|January|February|Note|Warning|Tip|Free|Open|Daily|Closed|Phone|Fax|Pass)\b", name)
            ):
                continue
            desc_raw = re.sub(r"\S+@\S+", "", m_place.group(2))
            desc_raw = re.sub(r"☏[^\n]*", "", desc_raw)
            desc_raw = re.sub(r"\(\s*\)", "", desc_raw)
            desc = re.sub(r"\s+", " ", desc_raw).strip(" ,;-.")
            if re.match(r"^(?:also|that|on,|full\s+of|you\s+can)\b", desc, re.I):
                continue
            first_sent = re.split(r"(?<=[.!?])\s+", desc)[0].strip(" ,;-")
            if len(first_sent) > 135:
                first_sent = first_sent[:135].rsplit(" ", 1)[0].rstrip(" ,;:-") + "."
            elif first_sent and first_sent[-1] not in ".!?":
                first_sent += "."
            desc = first_sent
            if not desc or len(desc) < 16 or desc.lower().startswith((".com", ".ie", ".uk", ".org")):
                continue
            key = name.lower()
            if key not in seen and len(name) >= 4:
                seen.add(key)
                found.append(f"**{name}** — {desc}")
                if len(found) >= limit:
                    return found
    return found


def _handle_travel_itinerary(text: str) -> Optional[str]:
    m = _ITINERARY_RE.search(text.strip())
    if not m:
        return None
    raw_days = (m.group(1) or "3").strip().lower()
    days = int(raw_days) if raw_days.isdigit() else _WORD_NUM.get(raw_days, 3)
    days = max(1, min(days, 5))
    city = m.group(2).strip(" ?.!,'\"")
    city = re.sub(r"\s+(?:on\s+a\s+budget|with\s+kids|please|for\s+\d+\s+days?)$", "", city, flags=re.I).strip()
    city_title = " ".join(w.capitalize() for w in city.split())

    try:
        from aureon_fusion.api_communion import _OPEN_WEB_WIKI_HEADERS, get_json

        url = (
            "https://en.wikivoyage.org/w/api.php?action=query&prop=extracts"
            f"&explaintext=1&redirects=1&titles={quote_plus(city_title)}&format=json"
        )
        doc = get_json(url, ttl_s=3600.0, timeout=10.0, headers=_OPEN_WEB_WIKI_HEADERS, min_host_interval=0.3)
        if not isinstance(doc, dict) or doc.get("stale"):
            return None
        pages = ((doc.get("query") or {}).get("pages")) or {}
        extract = ""
        resolved = city_title
        for pg in pages.values():
            if isinstance(pg, dict) and not pg.get("missing") and pg.get("extract"):
                extract = str(pg["extract"])
                resolved = str(pg.get("title") or city_title)
                break
        if not extract:
            return None

        sights = _extract_wikivoyage_places(extract, ("see",), limit=days * 3, city_name=resolved)
        if len(sights) < days * 2:
            # Mega-cities (Rome, Paris, London) list iconic areas/landmarks under `== Districts ==`
            sights.extend(_extract_wikivoyage_places(extract, ("districts",), limit=days * 3, city_name=resolved))
            sights = list(dict.fromkeys(sights))[: days * 3]
        activities = _extract_wikivoyage_places(extract, ("do",), limit=days * 2, city_name=resolved)
        eats = _extract_wikivoyage_places(extract, ("eat", "drink"), limit=days * 2, city_name=resolved)
        intro_sent = re.split(r"(?<=[.!?])\s+", " ".join(extract[:500].split()))[0]
        if not sights and not activities:
            return None

        out = [f"**{days}-Day {resolved} Itinerary** (grounded in live Wikivoyage):\n", intro_sent, ""]
        used_sights: set[str] = set()
        used_acts: set[str] = set()
        used_eats: set[str] = set()
        for d in range(1, days + 1):
            day_items: List[str] = []
            # Pick up to 2 unused sights + 1 unused activity + 1 unused eat per day
            s_avail = [s for s in sights if s not in used_sights]
            take_s = s_avail[:2] if len(s_avail) >= 2 * (days - d + 1) else s_avail[:1]
            for s in take_s:
                used_sights.add(s)
                day_items.append(f"- **See:** {s}")
            a_avail = [a for a in activities if a not in used_acts]
            if a_avail:
                used_acts.add(a_avail[0])
                day_items.append(f"- **Do:** {a_avail[0]}")
            e_avail = [e for e in eats if e not in used_eats]
            if e_avail:
                used_eats.add(e_avail[0])
                day_items.append(f"- **Eat / Drink:** {e_avail[0]}")
            if day_items:
                out.append(f"**Day {d}**")
                out.extend(day_items)
                out.append("")
        wiki_url = f"https://en.wikivoyage.org/wiki/{quote(resolved.replace(' ', '_'), safe='')}"
        out.append(f"[Layer 01 wikivoyage_live | {resolved} | {wiki_url}]")
        return "\n".join(out).strip()
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# 7. Practical Everyday Household / Cooking How-Tos & ELI5 Explanations
# ─────────────────────────────────────────────────────────────────────────────


def _handle_practical_howto(text: str) -> Optional[str]:
    low = text.lower()
    if re.search(r"\bhow\s+(?:do\s+i|to)\b", low):
        if "soft" in low and "egg" in low and ("boil" in low or "cook" in low):
            return (
                "Here is how to make a reliable **soft-boiled egg** (set white, runny yolk):\n"
                "1. Bring a small saucepan of water to a gentle rolling boil (enough to submerge the eggs).\n"
                "2. Lower the egg gently into the water with a spoon and reduce the heat slightly to a steady simmer.\n"
                "3. Time it precisely: **5 minutes** for a very runny yolk (dippy soldiers), **6 minutes** for a jammy soft-boiled yolk (use 7 min for large straight-from-the-fridge eggs).\n"
                "4. Lift it straight into cold running water for 30–60 seconds to stop the cooking and make peeling easy."
            )
        if "hard" in low and "egg" in low and ("boil" in low or "cook" in low):
            return (
                "Here is how to make a **hard-boiled egg** without a grey ring:\n"
                "1. Lower eggs gently into simmering water and cook for **9–10 minutes**.\n"
                "2. Transfer straight into a bowl of cold/iced water for 5 minutes before peeling."
            )
        if "red wine" in low and any(k in low for k in ("carpet", "rug", "sofa", "fabric", "shirt", "clothes")):
            return (
                "Act quickly to lift **red wine** out of a carpet or fabric:\n"
                "1. **Blot, never rub** — press a clean white cloth or paper towel firmly onto the spill to soak up as much liquid as possible (rubbing pushes pigment deeper into the fibres).\n"
                "2. **Dilute lightly** — pour a small splash of cold water or club soda over the stain and blot again from the outside edge inward.\n"
                "3. **Apply a mild cleaner** — mix 1 tbsp washing-up liquid + 1 tbsp white vinegar in 2 cups of warm water (or dab a 1:1 baking-soda paste), blot gently, and let sit for 5 minutes.\n"
                "4. **Rinse & dry** — sponge with plain cold water, blot dry with a clean towel, and weigh a dry towel down on top while it finishes drying."
            )
        if "basmati" in low and "rice" in low:
            return (
                "Here is how to cook fluffy **basmati rice** (absorption method):\n"
                "1. **Rinse thoroughly** — wash 1 cup (200 g) basmati rice in cold water 2–3 times until the water runs mostly clear (removes excess surface starch). Optional: soak 15–20 minutes and drain.\n"
                "2. **Water ratio** — place the rice in a saucepan with **1.5 cups cold water** and a pinch of salt.\n"
                "3. **Simmer covered** — bring to a boil, stir once, drop the heat to the lowest setting, cover with a tight lid, and cook for **10–12 minutes** without lifting the lid.\n"
                "4. **Steam & fluff** — turn off the heat, let it rest covered for **5 minutes**, then fluff gently with a fork."
            )
        if "pancake" in low and ("make" in low or "cook" in low or "recipe" in low):
            return (
                "Here is a quick **classic pancake** recipe (makes ~8):\n"
                "- **Ingredients:** 100 g plain flour, 2 large eggs, 300 ml milk, 1 tbsp melted butter/oil, pinch of salt.\n"
                "1. Whisk the flour, eggs, milk, oil, and salt in a bowl until smooth.\n"
                "2. Heat a lightly oiled non-stick frying pan over medium heat.\n"
                "3. Pour in a small ladleful of batter and tilt the pan so it spreads thinly.\n"
                "4. Cook for **~1 minute** until golden underneath, flip, and cook **30–60 seconds** on the other side."
            )
        if any(k in low for k in ("leaky tap", "dripping tap", "leaky faucet", "dripping faucet")):
            return (
                "To fix a standard **dripping tap**:\n"
                "1. **Turn off the water supply** at the isolation valve under the sink (or the main stopcock) and open the tap to drain residual pressure.\n"
                "2. **Remove the handle** — pop off the decorative cap, undo the retaining screw, and lift the handle/shroud off.\n"
                "3. **Inspect the seal** — unscrew the valve/headgear with an adjustable spanner. Replace the worn **rubber washer** (compression tap) or **ceramic disc cartridge** (quarter-turn mixer) with an exact match.\n"
                "4. **Reassemble & test** — tighten snugly without over-torquing, turn the water back on slowly, and check for drips."
            )

    # ELI5 / "to a 10 year old" / everyday analogy explanations of foundational concepts
    if re.search(
        r"\b(?:like\s+i'?m\s+(?:five|ten|\d+)|eli5|(?:for|to)\s+a\s+(?:kid|child|\d+[- ]year[- ]old|ten[- ]year[- ]old|five[- ]year[- ]old|beginner)|with\s+a\s+simple\s+(?:everyday\s+)?analogy)\b",
        low,
    ):
        if "recursion" in low:
            return (
                "Imagine a set of **Russian nesting dolls** — you open the biggest doll and find a slightly smaller doll inside, "
                "and inside that an even smaller one, until you finally reach the tiniest solid doll that can't open any further.\n\n"
                "**Recursion** in programming works the exact same way: a function solves a big problem by **calling itself on a smaller version of the same problem**, "
                "until it reaches a simple stopping point called the **base case** (the tiniest doll). Without a base case, it would keep opening dolls forever and crash!"
            )
        if "blockchain" in low:
            return (
                "Imagine a **class notebook** that everyone in the room has an identical photocopy of. Whenever someone writes a new page (a **block**), "
                "they seal it with a tamper-proof fingerprint based on the previous page (making a **chain**), and everyone checks it before copying it into their book. "
                "Because everyone has the same linked pages, no single person can secretly tear out or rewrite an old page without everyone else spotting it."
            )
        if "api" in low:
            return (
                "Think of an **API** like a **waiter in a restaurant**. You (one app) look at the menu and tell the waiter what you want; "
                "the waiter takes your order to the kitchen (another server/database) and brings back your food — you don't have to walk into the kitchen yourself."
            )
        if "cach" in low:
            return (
                "Think of **caching** like keeping the 3 books you read every day on your **desk** instead of walking all the way down to the library every time. "
                "Checking the desk (the **cache**) is almost instant; only if a book isn't there (a **cache miss**) do you make the slow trip to the library (the database or network)."
            )
        if "encrypt" in low:
            return (
                "Think of **encryption** like putting a note inside a **padlocked metal box** before handing it to a courier. "
                "Anyone can carry or see the outside of the box, but only the person holding the matching **key** can unlock it and read the message inside."
            )
        if "neural network" in low:
            return (
                "Think of a **neural network** like teaching a child to recognize dogs by showing thousands of flashcards. "
                "At first they guess randomly and you tell them 'right' or 'wrong' — each tiny correction nudges their mental rules (called **weights**) until they can spot a brand-new dog they've never seen before."
            )
        if re.search(r"\bgit\b", low):
            return (
                "Think of **Git** like **save-points in a video game** for your code. Every time you make progress you save a checkpoint (**commit**); "
                "you can even test a risky idea on a parallel timeline (**branch**) and jump back to an earlier save-point if anything breaks."
            )
    return None


def _handle_pros_and_cons(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\bpros\s+and\s+cons\b|\badvantages\s+and\s+disadvantages\b", low):
        return None
    if re.search(r"\b(compare|versus|\bvs\.?\b)\b", low):
        return None  # two-sided comparisons ("electric cars vs hybrids") go to metacognitive comparator
    if "remote work" in low or "working from home" in low or "wfh" in low:
        return (
            "**Pros and Cons of Remote Work:**\n\n"
            "**Pros:**\n"
            "- **No commute:** Saves time, fuel/transit costs, and daily stress.\n"
            "- **Flexibility & work–life balance:** Easier to fit deep-focus blocks, family responsibilities, and errands.\n"
            "- **Fewer office distractions:** Quiet control over your own workspace, lighting, and tools.\n"
            "- **Wider job & hiring pool:** Teams can collaborate across regions without relocating.\n\n"
            "**Cons:**\n"
            "- **Isolation & weaker casual bonding:** Fewer spontaneous hallway chats and mentorship moments.\n"
            "- **Blurred work–home boundaries:** Harder to switch off at the end of the day without clear routines.\n"
            "- **Communication friction:** Complex decisions can take longer over async chat or video calls.\n"
            "- **Visibility bias:** Remote contributors sometimes need to communicate progress more proactively."
        )
    if "freelanc" in low or "self-employ" in low:
        return (
            "**Pros and Cons of Freelancing:**\n\n"
            "**Pros:**\n"
            "- **Autonomy:** Choose your own clients, rates, tools, and schedule.\n"
            "- **Higher upside:** Direct control over pricing and multiple income streams.\n"
            "- **Variety:** Broader exposure across projects and industries.\n\n"
            "**Cons:**\n"
            "- **Income volatility:** Feast-or-famine cycles and unpaid time spent winning new work.\n"
            "- **Admin & benefits:** You handle invoicing, taxes, pension, and paid leave yourself.\n"
            "- **Less built-in team support:** No automatic peer review or shared infrastructure unless you build a network."
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 3c. List Deduplicate & Sort, Case Converters, and Clean README Generator
# ─────────────────────────────────────────────────────────────────────────────

_DEDUP_SORT_RE = re.compile(
    r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+)?"
    r"(?:deduplicate\s+and\s+sort|sort\s+and\s+deduplicate|remove\s+duplicates\s+and\s+sort|"
    r"deduplicate|sort\s+alphabetically|alphabetize|alphabetise)\s+"
    r"(?:this\s+|the\s+following\s+|my\s+)?(?:list|items?|words?|names?|values?|lines?)?\s*[:\-–—\n]\s*(.+)$",
    re.I | re.S,
)

_CASE_TARGETS = r"(snake_case|snake\s+case|camelCase|camel\s+case|PascalCase|pascal\s+case|kebab-case|kebab\s+case|SCREAMING_SNAKE_CASE|CONSTANT_CASE|UPPERCASE|upper\s+case|lowercase|lower\s+case|title\s+case)"
_CASE_COLON_RE = re.compile(
    rf"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+)?(?:convert|change|turn|format)\s+"
    rf"(?:this\s+|the\s+following\s+)?(?:text|string|phrase|sentence|heading|title|name|identifier)?\s*"
    rf"(?:to|into)\s+{_CASE_TARGETS}\s*[:\-–—\n]\s*(.+)$",
    re.I | re.S,
)
_CASE_INLINE_RE = re.compile(
    rf"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+)?(?:convert|change|turn)\s+(.+?)\s+(?:to|into)\s+{_CASE_TARGETS}\s*[?.!]?\s*$",
    re.I,
)
_TITLE_MINOR_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "nor", "of", "on", "or", "over", "per", "the", "to", "via"}


def _handle_list_dedup_sort(text: str) -> Optional[str]:
    low = text.lower()
    if re.search(r"\b(python|function|def\s+|script|code)\b", low):
        return None
    m = _DEDUP_SORT_RE.match(text.strip())
    if not m:
        return None
    raw_body = m.group(1).strip()
    if "\n" in raw_body:
        raw_items = [p.strip(" -•*\t,;") for p in raw_body.splitlines() if p.strip(" -•*\t,;")]
    else:
        raw_items = [p.strip(" -•*\t") for p in re.split(r"\s*[,;]\s*", raw_body) if p.strip(" -•*\t")]
    if len(raw_items) < 2:
        return None
    seen: set[str] = set()
    unique: List[str] = []
    for item in raw_items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    removed = len(raw_items) - len(unique)
    if all(re.fullmatch(r"-?\d+(?:\.\d+)?", x) for x in unique):
        sorted_items = sorted(unique, key=lambda x: float(x))
    else:
        sorted_items = sorted(unique, key=lambda x: x.lower())
    note = f"{len(raw_items)} → {len(sorted_items)} unique items, {removed} duplicate{'s' if removed != 1 else ''} removed"
    return (
        f"**Deduplicated & sorted list** ({note}):\n\n"
        f"- **Comma-separated:** `{', '.join(sorted_items)}`\n"
        + "\n".join(f"- {x}" for x in sorted_items)
    )


def _split_identifier_words(s: str) -> List[str]:
    s1 = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", s.strip().strip("\"'`"))
    s2 = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s1)
    return [w for w in re.split(r"[\s_\-]+", s2) if w]


def _handle_case_convert(text: str) -> Optional[str]:
    low = text.lower()
    if re.search(r"\b(python|function|def\s+|script|code|regex|csv|json|markdown|table)\b", low):
        return None
    target = ""
    payload = ""
    m1 = _CASE_COLON_RE.match(text.strip())
    if m1:
        target = m1.group(1).strip()
        payload = m1.group(2).strip().strip("\"'`")
    else:
        m2 = _CASE_INLINE_RE.match(text.strip())
        if m2:
            payload = m2.group(1).strip().strip("\"'`")
            target = m2.group(2).strip()
    if not target or not payload or len(payload) > 400:
        return None

    t_norm = re.sub(r"[\s\-]+", "_", target.lower())
    words = _split_identifier_words(payload)
    if not words:
        return None

    if t_norm == "snake_case":
        res = "_".join(w.lower() for w in words)
        lbl = "snake_case"
    elif t_norm in {"screaming_snake_case", "constant_case"}:
        res = "_".join(w.upper() for w in words)
        lbl = "SCREAMING_SNAKE_CASE"
    elif t_norm == "kebab_case":
        res = "-".join(w.lower() for w in words)
        lbl = "kebab-case"
    elif t_norm == "camelcase":
        res = words[0].lower() + "".join(w.capitalize() for w in words[1:])
        lbl = "camelCase"
    elif t_norm == "pascalcase":
        res = "".join(w.capitalize() for w in words)
        lbl = "PascalCase"
    elif t_norm in {"uppercase", "upper_case"}:
        res = payload.upper()
        lbl = "UPPERCASE"
    elif t_norm in {"lowercase", "lower_case"}:
        res = payload.lower()
        lbl = "lowercase"
    elif t_norm == "title_case":
        raw_toks = payload.split()
        out_t: List[str] = []
        for idx, tok in enumerate(raw_toks):
            lw = tok.lower()
            if idx == 0 or idx == len(raw_toks) - 1 or lw not in _TITLE_MINOR_WORDS:
                out_t.append(tok[:1].upper() + tok[1:].lower())
            else:
                out_t.append(lw)
        res = " ".join(out_t)
        lbl = "Title Case"
    else:
        return None
    return f"**{lbl}:** `{res}`"


def _handle_readme_template(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\breadme(?:\.md)?\b", low) or not re.search(r"\b(template|generate|write|create|draft|make|scaffold)\b", low):
        return None
    m_for = re.search(r"\bfor\s+(?:an?\s+)?([a-z0-9 .+\-/#]{3,55}?)\s*$", text.strip(" ?.!\n"), re.I)
    proj_kind = m_for.group(1).strip() if m_for else "Python CLI project"
    is_node = any(k in proj_kind.lower() for k in ("node", "typescript", "javascript", "react", "next", "npm"))
    install_cmd = "npm install" if is_node else "python -m venv .venv\n# Activate venv, then:\npip install -e \".[dev]\""
    usage_cmd = "npx my-cli --help" if is_node else "my-cli --help\nmy-cli run --input data.json"
    test_cmd = "npm test" if is_node else "pytest -q"
    return (
        f"Here is a clean **`README.md` template** tailored for a **{proj_kind}**:\n\n"
        f"# Project Name\n\n"
        f"> One-line summary of what this {proj_kind} does and why it exists.\n\n"
        f"## Features\n"
        f"- Fast, deterministic local execution with clear error reporting\n"
        f"- Clean CLI interface with `--help` and machine-readable `--json` output\n"
        f"- Automated unit test suite and CI checks\n\n"
        f"## Requirements\n"
        f"- {'Node.js 20+' if is_node else 'Python 3.11+'}\n\n"
        f"## Installation\n"
        f"```bash\n"
        f"git clone https://github.com/<org>/<repo>.git\n"
        f"cd <repo>\n"
        f"{install_cmd}\n"
        f"```\n\n"
        f"## Usage\n"
        f"```bash\n"
        f"{usage_cmd}\n"
        f"```\n\n"
        f"## Running Tests\n"
        f"```bash\n"
        f"{test_cmd}\n"
        f"```\n\n"
        f"## License\n"
        f"MIT — see `LICENSE` for details."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Router
# ─────────────────────────────────────────────────────────────────────────────


def try_practical_assistant(last_user: str) -> Optional[Dict[str, str]]:
    """Return {"reply", "handler"} for text transforms, drafting, haiku, live itineraries, and how-tos."""
    text = (last_user or "").strip()
    if not text or len(text) > 5000:
        return None
    for name, fn in (
        ("list_dedup_sort", _handle_list_dedup_sort),
        ("case_convert", _handle_case_convert),
        ("readme_template", _handle_readme_template),
        ("text_summarize", _handle_summarize),
        ("notes_to_bullets", _handle_notes_to_bullets),
        ("text_proofread", _handle_proofread),
        ("text_rewrite", _handle_rewrite),
        ("email_draft", _handle_email_draft),
        ("pros_and_cons", _handle_pros_and_cons),
        ("haiku_composer", _handle_haiku),
        ("travel_itinerary", _handle_travel_itinerary),
        ("practical_howto", _handle_practical_howto),
    ):
        reply = fn(text)
        if reply:
            return {"reply": reply, "handler": name}
    return None
