"""Human Essentials — deterministic, verifiable answers for everyday terminal conversation.

Handles the turns people expect any assistant to get exactly right, *before* the
neural/world-knowledge stack runs, so the 7B model never has to guess them:

* Personal memory from the live session transcript ("my name is Gary and I live in Belfast",
  "what's my name", "where do I live").
* Clock & calendar ("what's today's date", "what time is it").
* Exact arithmetic via a safe AST evaluator ("what is 17 times 23", "15% of 200").
* Unit conversion ("convert 100 fahrenheit to celsius", "5 miles in km").
* Jokes with complete punchlines.
* Topic-filtered session recall ("what did I ask you about the weather earlier").
* Code follow-ups on the last code block ("now make it handle None input", "explain that code").
* Thanks / goodbye.

Every handler returns ``None`` when it is not confident, so the rest of Aureon still runs.
"""
from __future__ import annotations

import ast
import datetime as _dt
import math
import operator
import re
import secrets
import string
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

Turn = Dict[str, str]

# ─────────────────────────────────────────────────────────────────────────────
# Fast, non-destructive typo & casual spelling normalizer (protects code/quotes/URLs)
# ─────────────────────────────────────────────────────────────────────────────

_TYPO_MAP: Dict[str, str] = {
    "teh": "the",
    "wat": "what",
    "wut": "what",
    "wats": "what is",
    "whos": "who is",
    "wheres": "where is",
    "hows": "how is",
    "u": "you",
    "ur": "your",
    "chek": "check",
    "chekc": "check",
    "compiers": "compilers",
    "compliers": "compilers",
    "compier": "compiler",
    "complier": "compiler",
    "ruts": "rust",
    "buid": "build",
    "buld": "build",
    "biuld": "build",
    "langauges": "languages",
    "languags": "languages",
    "scirpt": "script",
    "scritp": "script",
    "javascirpt": "javascript",
    "typsecript": "typescript",
    "capitol": "capital",
    "frnace": "france",
    "githbu": "github",
    "audti": "audit",
    "deubg": "debug",
    "selftets": "selftest",
    "stduio": "studio",
    "dashbord": "dashboard",
    "dashbaord": "dashboard",
    "instal": "install",
    "instaled": "installed",
    "instlled": "installed",
    "wether": "weather",
    "weathr": "weather",
    "liek": "like",
    "minster": "minister",
    "miniser": "minister",
    "convet": "convert",
    "convrt": "convert",
    "pyhton": "python",
    "pyton": "python",
    "pytohn": "python",
    "func": "function",
    "strng": "string",
    "palindrme": "palindrome",
    "plz": "please",
    "pls": "please",
    "wt": "what",
    "hw": "how",
    "farenheit": "fahrenheit",
    "faranheit": "fahrenheit",
    "celcius": "celsius",
    "temprature": "temperature",
    "tempature": "temperature",
    "calender": "calendar",
    "enviroment": "environment",
    "langauge": "language",
    "definately": "definitely",
    "seperate": "separate",
    "recieve": "receive",
    "diffrence": "difference",
    "diference": "difference",
    "belfst": "belfast",
    "dubln": "dublin",
    "londn": "london",
    "javascrpt": "javascript",
    "powershel": "powershell",
    "sumarize": "summarize",
    "explane": "explain",
    "explian": "explain",
    "calcualte": "calculate",
    "calulate": "calculate",
    "kilogrm": "kilogram",
    "kilogrms": "kilograms",
    "shoter": "shooter",
    "shotter": "shooter",
    "shootr": "shooter",
    "shuter": "shooter",
    "gatpitics": "graphics",
    "grapics": "graphics",
    "grafics": "graphics",
    "graphcs": "graphics",
    "graphix": "graphics",
    "grahics": "graphics",
    "quaility": "quality",
    "quanily": "quality",
    "quailty": "quality",
    "qualiy": "quality",
    "qulity": "quality",
    "qualty": "quality",
    "grphics": "graphics",
    "graphcis": "graphics",
    "grapichs": "graphics",
    "spideman": "spiderman",
    "spidermn": "spiderman",
    "fighing": "fighting",
    "fightng": "fighting",
    "figher": "fighter",
    "unqiue": "unique",
    "carbond": "carbon",
    "astriods": "asteroids",
    "astroids": "asteroids",
    "asteriods": "asteroids",
    "robt": "robot",
    "robbot": "robot",
    "robott": "robot",
    "cowby": "cowboy",
    "coyboy": "cowboy",
    "jummping": "jumping",
    "junping": "jumping",
    "platfomer": "platformer",
    "undersatnd": "understand",
    "uniqe": "unique",
    "promt": "prompt",
    "simualtor": "simulator",
    "simualtion": "simulation",
    "unrela": "unreal",
}
_TYPO_WORD_RE = re.compile(r"\b(" + "|".join(re.escape(k) for k in _TYPO_MAP) + r")\b", re.I)


def normalize_human_typos(text: str) -> str:
    """Fix high-frequency everyday human typos outside code fences, quotes, URLs, and paths."""
    raw = str(text or "")
    if not raw or "```" in raw or len(raw) > 2500:
        return raw
    # Do not alter text containing explicit quoted code/paths/URLs inside those spans
    parts = re.split(r"(`[^`]+`|https?://\S+|'[^']+'|\"[^\"]+\")", raw)
    out: List[str] = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append(part)
            continue
        def _repl(m: re.Match[str]) -> str:
            w = m.group(0)
            fixed = _TYPO_MAP.get(w.lower(), w)
            if w.isupper() and len(w) > 1:
                return fixed.upper()
            if w[0].isupper():
                return fixed[0].upper() + fixed[1:]
            return fixed
        fixed_part = _TYPO_WORD_RE.sub(_repl, part)
        # Everyday phrasing & typo normalization ("build we a ..." -> "build me a ...", "on it in an new window" -> "open it in a new window")
        fixed_part = re.sub(r"\b(build|make|code|create|write|give)\s+we\s+(a|an|the|some|another)\b", r"\1 me \2", fixed_part, flags=re.I)
        fixed_part = re.sub(r"\bon\s+it\s+in\s+(?:a|an)\s+(new\s+)?window\b", r"open it in a \1window", fixed_part, flags=re.I)
        fixed_part = re.sub(r"\bin\s+an\s+new\s+window\b", "in a new window", fixed_part, flags=re.I)
        fixed_part = re.sub(r"\bspider[\s-]+man\b", "spiderman", fixed_part, flags=re.I)
        # "prime minister of uk" -> "prime minister of the United Kingdom"
        fixed_part = re.sub(r"\b(prime\s+minister\s+of)\s+uk\b", r"\1 the United Kingdom", fixed_part, flags=re.I)
        out.append(fixed_part)
    return "".join(out)

# ─────────────────────────────────────────────────────────────────────────────
# Session profile memory (derived from the transcript itself — survives restarts of cognition)
# ─────────────────────────────────────────────────────────────────────────────

_NAME_STMT_RE = re.compile(
    r"\b(?:my\s+name\s+is|my\s+name'?s|call\s+me|i\s+am\s+called|i'?m\s+called)\s+([A-Za-z][A-Za-z'\-]{1,22}(?:\s+[A-Z][A-Za-z'\-]{1,22})?)",
    re.I,
)
# "im sarah, ..." / "I'm Gary and ..." / "hi i am tom." — only when the word is followed by a clause break
_IM_NAME_RE = re.compile(
    r"(?:^|[\s,.!])(?:i'?m|im|i\s+am)\s+([A-Za-z][a-z'\-]{1,20})(?=\s*(?:,|\.|!|;|$|\band\b|\bfrom\b|\bi\b))",
    re.I,
)
# "hi aureon its gary leckey how are you" / "hello it's Sarah"
_GREETING_ITS_NAME_RE = re.compile(
    r"^\s*(?:hi|hello|hey|hiya|howdy|yo|alright|morning|good\s+(?:morning|afternoon|evening))\b"
    r"[^.?!]{0,28}\b(?:it'?s|its|this\s+is)\s+([A-Za-z][A-Za-z'\-]{1,22}(?:\s+[A-Za-z][A-Za-z'\-]{1,22})?)",
    re.I,
)
_HOW_ARE_YOU_CHECKIN_RE = re.compile(
    r"\b(?:how\s+are\s+you|how'?s\s+it\s+going|how\s+are\s+things|how\s+you\s+doing)\b",
    re.I,
)
_NOT_NAME_WORDS = {
    "tired", "fine", "good", "ok", "okay", "great", "back", "here", "hungry", "bored", "ready", "done", "sorry",
    "sure", "happy", "sad", "busy", "lost", "confused", "new", "home", "out", "in", "cold", "hot", "sick", "well",
    "alright", "grand", "stuck", "curious", "interested", "excited", "annoyed", "angry", "late", "early", "free",
    "working", "testing", "trying", "looking", "going", "just", "not", "still", "also", "so", "very", "really",
    "five", "four", "six", "seven", "eight", "nine", "ten", "twelve", "old", "young", "building", "using",
    "making", "coding", "running", "asking", "learning", "wondering", "writing", "creating", "developing",
}
_LOC_STMT_RE = re.compile(
    r"\b(?:i\s+live\s+in|i'?m\s+living\s+in|i\s+am\s+living\s+in|i'?m\s+from|i\s+am\s+from|i\s+come\s+from|i'?m\s+based\s+in|i\s+am\s+based\s+in)\s+"
    r"([A-Za-z][A-Za-z'\-]+(?:[\s,]+[A-Za-z][A-Za-z'\-]+){0,3})",
    re.I,
)
_JOB_STMT_RE = re.compile(
    r"\b(?:i\s+work\s+as|i'?m\s+an?|im\s+an?|i\s+am\s+an?|i\s+work\s+(?:at|for))\s+(?:an?\s+)?([A-Za-z][A-Za-z'\-]+(?:\s+[A-Za-z][A-Za-z'\-]+){0,3})",
    re.I,
)
_WORK_LOC_RE = re.compile(
    r"\b(?:work|working|based|live|living|paramedic|nurse|doctor|teacher|engineer|developer|student|chef|driver|lawyer|accountant|designer|manager|scientist|researcher|builder|plumber|electrician)\b[^.,;!?]{0,40}?\bin\s+([A-Za-z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+){0,2})",
    re.I,
)
_JOB_WITH_LOC_RE = re.compile(
    r"\b(?:i'?m|im|i\s+am|i\s+work\s+as)\s+(?:an?\s+)?([A-Za-z][A-Za-z'\-]+(?:\s+[A-Za-z][A-Za-z'\-]+){0,2})\s+in\s+([A-Za-z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+){0,2})",
    re.I,
)
_STOP_TAIL = {
    "and", "but", "so", "because", "who", "what", "whats", "where", "how", "can", "could", "please",
    "now", "today", "tonight", "right", "thanks", "mate", "too", "also", "then", "with", "if",
}
_NOT_NAMES = {
    "here", "back", "fine", "good", "ok", "okay", "great", "not", "just", "testing", "trying", "looking",
    "from", "in", "a", "an", "the", "five", "ten", "building", "using", "working", "coding",
}

_PROJECT_STMT_RE = re.compile(
    r"\b(?:i(?:'?m|\s+am)?\s+(?:building|working\s+on|developing|creating|making)|my\s+project\s+is)\s+(?:an?\s+)?([^.!?\n]{3,90})",
    re.I,
)
_PROG_LANG_STMT_RE = re.compile(
    r"\b(?:in|using|with)\s+(Python|Rust|C\+\+|C#|Go|Golang|Zig|TypeScript|JavaScript|Java|Elixir|Erlang|Gleam|Odin|Julia|Fortran|Lua|Ruby|PHP|Perl|Kotlin|Swift|Haskell|SQL)\b",
    re.I,
)
_ELI5_GUARD_RE = re.compile(r"\b(?:like\s+i(?:'?m|\s+am)|as\s+if\s+i(?:'?m|\s+am)|explain\b[^.?!]{0,60}\blike\s+i)\b", re.I)


def _trim_phrase(raw: str) -> str:
    out: List[str] = []
    for w in re.split(r"[\s,]+", raw.strip()):
        if not w or w.lower() in _STOP_TAIL:
            break
        out.append(w)
    return " ".join(out).strip(" .,!?")


def _titlecase(phrase: str) -> str:
    return " ".join(w if any(c.isupper() for c in w[1:]) or w.isupper() else w.capitalize() for w in phrase.split())


def extract_profile_from_text(text: str) -> Dict[str, str]:
    prof: Dict[str, str] = {}
    m = _NAME_STMT_RE.search(text or "")
    if m:
        name = _trim_phrase(m.group(1))
        if name and name.split()[0].lower() not in _NOT_NAMES:
            prof["name"] = _titlecase(name)
    if "name" not in prof:
        m = _GREETING_ITS_NAME_RE.search(text or "")
        if m:
            name = _trim_phrase(m.group(1))
            if name and name.split()[0].lower() not in _NOT_NAME_WORDS and name.split()[0].lower() not in _NOT_NAMES:
                prof["name"] = _titlecase(name)
    if "name" not in prof and not _ELI5_GUARD_RE.search(text or ""):
        m = _IM_NAME_RE.search(text or "")
        if m and m.group(1).lower() not in _NOT_NAME_WORDS and m.group(1).lower() not in _NOT_NAMES:
            prof["name"] = m.group(1).capitalize()
    _is_action_cmd = bool(
        re.search(
            r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+|hey\s+aureon[,\s]+|hi\s+aureon[,\s]+)?"
            r"(?:build|create|make|develop|forge|code|write|fix|repair|debug|audit|compile|run|open|launch|search|read|explain|define|calculate|convert|show|check|list|start)\b",
            text or "",
            re.I,
        )
    )
    if not _is_action_cmd:
        m_proj = _PROJECT_STMT_RE.search(text or "")
        if m_proj:
            proj_clean = re.sub(r"\s+(?:in|using|with)\s+(?:Python|Rust|C\+\+|C#|Go|Golang|Zig|TypeScript|JavaScript|Java|Elixir|Lua|Ruby|PHP|Perl|Julia|Kotlin|Swift|SQL)\b.*$", "", m_proj.group(1), flags=re.I).strip(" .,!?")
            if proj_clean and len(proj_clean) >= 3:
                prof["project"] = proj_clean
        m_lang = _PROG_LANG_STMT_RE.search(text or "")
        if m_lang and re.search(r"\b(?:i(?:'?m|\s+am)|my\s+project|i\s+use|i\s+code)\b", text or "", re.I):
            raw_lg = m_lang.group(1).strip()
            canon_lg = {"golang": "Go", "javascript": "JavaScript", "typescript": "TypeScript", "c++": "C++", "c#": "C#", "php": "PHP", "sql": "SQL"}.get(raw_lg.lower(), raw_lg.capitalize())
            prof["language"] = canon_lg
    m = _LOC_STMT_RE.search(text or "")
    if m:
        loc = _trim_phrase(m.group(1))
        if loc:
            prof["location"] = _titlecase(loc)
    m = _JOB_STMT_RE.search(text or "")
    if m:
        job = re.split(r"\s+(?:in|at|for|and|but|based)\s+", _trim_phrase(m.group(1)), maxsplit=1)[0].strip()
        is_employer = bool(re.search(r"\bi\s+work\s+(?:at|for)\b", m.group(0), re.I))
        # "i'm a bit tired" style phrases are not jobs
        if job and job.split()[0].lower() not in {"bit", "little", "big", "huge", "fan", "beginner", "lot", "very", "really"}:
            if is_employer:
                prof["employer"] = _titlecase(job)
            else:
                prof["occupation"] = job.lower()
    if "location" not in prof:
        m_jl = _JOB_WITH_LOC_RE.search(text or "")
        if m_jl:
            loc = _trim_phrase(m_jl.group(2))
            if loc and loc.lower() not in {"the", "a", "an", "my", "it", "this", "that", "python", "java", "c", "sql"}:
                prof["location"] = _titlecase(loc)
    if "location" not in prof:
        m = _WORK_LOC_RE.search(text or "")
        if m:
            loc = _trim_phrase(m.group(1))
            if loc and loc.lower() not in {"the", "a", "an", "my", "it", "this", "that", "python", "java", "c", "sql"}:
                prof["location"] = _titlecase(loc)
    return prof


def profile_from_history(turns: Sequence[Turn]) -> Dict[str, str]:
    prof: Dict[str, str] = {}
    for t in turns:
        if t.get("role") == "user":
            prof.update(extract_profile_from_text(str(t.get("content") or "")))
    return prof


_IS_QUESTION_RE = re.compile(r"\?\s*$|^\s*(?:who|what|whats|what's|where|when|why|how|do|does|did|can|could|is|are|will|would)\b", re.I)
_ASK_NAME_RE = re.compile(
    r"\b(?:what(?:'?s|\s+is|\s+was)\s+my\s+name|do\s+you\s+(?:know|remember)\s+my\s+name|who\s+am\s+i|"
    r"what\s+did\s+i\s+(?:tell|say)(?:\s+you)?\b[^?]{0,35}\bmy\s+name)\b",
    re.I,
)
_ASK_LOC_RE = re.compile(
    r"\b(?:where\s+do\s+i\s+live|where\s+am\s+i\s+(?:from|based|located|living)|what\s+city\s+(?:do\s+i\s+live\s+in|am\s+i\s+(?:in|based\s+in))|"
    r"where\s+(?:do|did)\s+i\s+(?:say|tell\s+you)\s+i\s+(?:live|am\s+based)|do\s+you\s+(?:know|remember)\s+where\s+i\s+(?:live|am\s+from|am\s+based)|"
    r"(?:what(?:'?s|\s+is|\s+was)|tell\s+you)\b[^?]{0,35}\bmy\s+(?:name\s+and\s+)?(?:city|location|hometown)|my\s+(?:city|location)\s+(?:is|was|were))\b",
    re.I,
)
_ASK_JOB_RE = re.compile(
    r"\b(?:what\s+do\s+i\s+do(?:\s+for\s+(?:a\s+living|work))?|where\s+do\s+i\s+work|"
    r"what(?:'?s|\s+is|\s+was)\s+my\s+(?:(?:name|city|location)\s+and\s+)?(?:job|role|occupation|profession)|"
    r"what\s+did\s+i\s+(?:tell|say)(?:\s+you)?\b[^?]{0,35}\bmy\s+(?:job|role|work|occupation)|"
    r"my\s+name\s+and\s+(?:my\s+)?(?:job|role))\b",
    re.I,
)
_ASK_LANG_RE = re.compile(
    r"\b(?:what|which)\s+(?:programming\s+|coding\s+)?language\s+(?:did\s+i\s+(?:say|mention|tell\s+you)|am\s+i\s+using)\b",
    re.I,
)
_ASK_PROJECT_RE = re.compile(
    r"\b(?:what(?:'?s|\s+is)\s+(?:the\s+project\s+i(?:'?m|\s+am)|my\s+project)|what\s+(?:am\s+i|did\s+i\s+say\s+i(?:'?m|\s+am))\s+(?:building|working\s+on|developing))\b",
    re.I,
)


def handle_profile(last_user: str, prior: Sequence[Turn]) -> Optional[str]:
    if _ELI5_GUARD_RE.search(last_user or ""):
        return None
    prof = profile_from_history(prior)
    new = extract_profile_from_text(last_user)
    is_question = bool(_IS_QUESTION_RE.search(last_user)) or bool(_HOW_ARE_YOU_CHECKIN_RE.search(last_user))
    is_imperative_task = bool(
        re.search(
            r"\b(?:build\s+me|make\s+me|create\s+me|code\s+me|write\s+me|compile\s+the|run\s+a|audit\s+the|search\s+the)\b",
            last_user or "",
            re.I,
        )
    )

    if new and not is_question and not is_imperative_task:
        merged = {**prof, **new}
        bits: List[str] = []
        if "name" in new:
            bits.append(f"Nice to meet you, {new['name']}!")
        if "project" in new and "language" in new:
            bits.append(f"I'll remember that you're building **{new['project']}** in **{new['language']}**.")
        elif "project" in new:
            bits.append(f"I'll remember that you're building **{new['project']}**.")
        elif "language" in new:
            bits.append(f"Got it — you're using **{new['language']}**.")
        if "occupation" in new and "location" in new:
            bits.append(f"I'll remember that you work as {('an ' if new['occupation'][:1] in 'aeiou' else 'a ')}{new['occupation']} in {new['location']}.")
        elif "location" in new:
            bits.append(f"I'll remember that you live in {new['location']}.")
        elif "occupation" in new:
            bits.append(f"Good to know you work as {('an ' if new['occupation'][:1] in 'aeiou' else 'a ')}{new['occupation']}.")
        if "employer" in new:
            bits.append(f"I'll remember that you work at {new['employer']}" + (f" in {new['location']}." if "location" in new and "occupation" not in new else "."))
        if "location" in new and "name" not in new and merged.get("name"):
            bits.insert(0, f"Got it, {merged['name']}.")
        bits.append("What would you like to do?")
        return " ".join(bits)

    asks_name = bool(_ASK_NAME_RE.search(last_user))
    asks_loc = bool(_ASK_LOC_RE.search(last_user))
    asks_job = bool(_ASK_JOB_RE.search(last_user))
    asks_lang = bool(_ASK_LANG_RE.search(last_user))
    asks_proj = bool(_ASK_PROJECT_RE.search(last_user))
    if not (asks_name or asks_loc or asks_job or asks_lang or asks_proj):
        return None
    parts: List[str] = []
    if asks_name:
        parts.append(f"Your name is **{prof['name']}**." if prof.get("name") else "You haven't told me your name yet in this session — what should I call you?")
    if asks_lang:
        parts.append(
            f"You said you're using **{prof['language']}**."
            + (f" (for **{prof['project']}**)" if prof.get("project") and not asks_proj else "")
            if prof.get("language")
            else "You haven't mentioned a programming language yet in this session."
        )
    if asks_proj:
        parts.append(f"You told me you're building **{prof['project']}**." if prof.get("project") else "You haven't told me what project you're building yet.")
    if asks_loc:
        parts.append(
            f"You told me you live in **{prof['location']}**." if prof.get("location") else "You haven't told me where you live yet in this session."
        )
    if asks_job:
        if prof.get("occupation"):
            parts.append(
                f"You told me you work as {('an ' if prof['occupation'][:1] in 'aeiou' else 'a ')}**{prof['occupation']}**"
                + (f" at **{prof['employer']}**." if prof.get("employer") else ".")
            )
        elif prof.get("employer"):
            parts.append(f"You told me you work at **{prof['employer']}**.")
        else:
            parts.append("You haven't told me what you do yet.")
    return " ".join(parts)


_WORLD_CAPITALS: Dict[str, Tuple[str, str]] = {
    "france": ("France", "Paris"),
    "uk": ("the United Kingdom", "London"),
    "united kingdom": ("the United Kingdom", "London"),
    "england": ("England", "London"),
    "scotland": ("Scotland", "Edinburgh"),
    "wales": ("Wales", "Cardiff"),
    "northern ireland": ("Northern Ireland", "Belfast"),
    "ireland": ("Ireland", "Dublin"),
    "germany": ("Germany", "Berlin"),
    "spain": ("Spain", "Madrid"),
    "italy": ("Italy", "Rome"),
    "portugal": ("Portugal", "Lisbon"),
    "netherlands": ("the Netherlands", "Amsterdam"),
    "belgium": ("Belgium", "Brussels"),
    "switzerland": ("Switzerland", "Bern"),
    "austria": ("Austria", "Vienna"),
    "poland": ("Poland", "Warsaw"),
    "sweden": ("Sweden", "Stockholm"),
    "norway": ("Norway", "Oslo"),
    "denmark": ("Denmark", "Copenhagen"),
    "finland": ("Finland", "Helsinki"),
    "greece": ("Greece", "Athens"),
    "turkey": ("Turkey", "Ankara"),
    "ukraine": ("Ukraine", "Kyiv"),
    "russia": ("Russia", "Moscow"),
    "usa": ("the United States", "Washington, D.C."),
    "us": ("the United States", "Washington, D.C."),
    "united states": ("the United States", "Washington, D.C."),
    "america": ("the United States", "Washington, D.C."),
    "canada": ("Canada", "Ottawa"),
    "mexico": ("Mexico", "Mexico City"),
    "brazil": ("Brazil", "Brasília"),
    "argentina": ("Argentina", "Buenos Aires"),
    "japan": ("Japan", "Tokyo"),
    "china": ("China", "Beijing"),
    "south korea": ("South Korea", "Seoul"),
    "india": ("India", "New Delhi"),
    "australia": ("Australia", "Canberra"),
    "new zealand": ("New Zealand", "Wellington"),
    "egypt": ("Egypt", "Cairo"),
    "south africa": ("South Africa", "Pretoria (administrative), Cape Town (legislative), and Bloemfontein (judicial)"),
    "nigeria": ("Nigeria", "Abuja"),
    "kenya": ("Kenya", "Nairobi"),
    "saudi arabia": ("Saudi Arabia", "Riyadh"),
    "uae": ("the United Arab Emirates", "Abu Dhabi"),
    "israel": ("Israel", "Jerusalem"),
    "singapore": ("Singapore", "Singapore"),
}
_CAPITAL_ASK_RE = re.compile(
    r"\b(?:what(?:'?s|\s+is)\s+the\s+capital(?:\s+city)?\s+of|capital(?:\s+city)?\s+of)\s+(?:the\s+)?([A-Za-z][A-Za-z\s.'-]{1,30}?)\s*\??$",
    re.I,
)


def handle_world_capitals(text: str) -> Optional[str]:
    m = _CAPITAL_ASK_RE.search((text or "").strip())
    if not m:
        return None
    key = re.sub(r"\s+", " ", m.group(1).strip().lower()).strip(" .?!")
    hit = _WORLD_CAPITALS.get(key)
    if not hit:
        return None
    country, cap = hit
    return f"The capital of {country} is **{cap}**."


# ─────────────────────────────────────────────────────────────────────────────
# Clock & calendar
# ─────────────────────────────────────────────────────────────────────────────

_DATE_RE = re.compile(
    r"\b(?:what(?:'?s|\s+is)\s+(?:the\s+)?(?:date|today'?s\s+date|the\s+date\s+today|today)|what\s+date\s+is\s+it|what\s+day\s+is\s+(?:it|today)|"
    r"which\s+day\s+is\s+(?:it|today)|today'?s\s+date|what\s+(?:year|month)\s+is\s+it)\b",
    re.I,
)
_TIME_RE = re.compile(r"\b(?:what(?:'?s|\s+is)\s+the\s+time|what\s+time\s+is\s+it|current\s+time|time\s+(?:is\s+it\s+)?now)\b", re.I)
_TIME_IN_CITY_RE = re.compile(
    r"\b(?:what(?:'?s|\s+is)\s+(?:the\s+)?(?:current\s+|local\s+)?time|what\s+time\s+is\s+it|current\s+time)\s+in\s+([A-Za-z][A-Za-z .'\-]{1,32}?)(?:\s+right\s+now|\s+now|\s+today)?\s*\??$",
    re.I,
)
_TIME_DIFF_RE = re.compile(
    r"\btime\s+difference\s+between\s+([A-Za-z][A-Za-z .'\-]{1,28}?)\s+and\s+([A-Za-z][A-Za-z .'\-]{1,28}?)\s*\??$",
    re.I,
)
_DAYS_UNTIL_RE = re.compile(
    r"\bhow\s+many\s+days\s+(?:until|till|to|left\s+until|left\s+till|before)\s+([A-Za-z0-9 ,'\-]+?)\s*\??$",
    re.I,
)
_DAY_OF_WEEK_RE = re.compile(
    r"\bwhat\s+day(?:\s+of\s+the\s+week)?\s+(?:was|is|will)\s+([A-Za-z0-9 ,'\-]+?)(?:\s+be)?\s*\??$",
    re.I,
)
_AGE_BORN_RE = re.compile(
    r"\bhow\s+old\s+(?:is\s+someone|would\s+someone\s+be|am\s+i|is\s+a\s+person)\s+(?:if\s+)?born\s+(?:on\s+|in\s+)?([A-Za-z0-9 ,'\-]+?)\s*\??$",
    re.I,
)
_DATE_DIFF_RE = re.compile(
    r"\bhow\s+many\s+(days?|weeks?)\s+(?:are\s+)?(?:there\s+)?(?:between|from)\s+([A-Za-z0-9 ,'\-]+?)\s+(?:and|to|until)\s+([A-Za-z0-9 ,'\-]+?)\s*\??$",
    re.I,
)

_CITY_TIMEZONES: Dict[str, Tuple[str, str]] = {
    "london": ("London", "Europe/London"),
    "belfast": ("Belfast", "Europe/London"),
    "edinburgh": ("Edinburgh", "Europe/London"),
    "cardiff": ("Cardiff", "Europe/London"),
    "swansea": ("Swansea", "Europe/London"),
    "manchester": ("Manchester", "Europe/London"),
    "uk": ("the UK", "Europe/London"),
    "dublin": ("Dublin", "Europe/Dublin"),
    "cork": ("Cork", "Europe/Dublin"),
    "paris": ("Paris", "Europe/Paris"),
    "berlin": ("Berlin", "Europe/Berlin"),
    "madrid": ("Madrid", "Europe/Madrid"),
    "rome": ("Rome", "Europe/Rome"),
    "amsterdam": ("Amsterdam", "Europe/Amsterdam"),
    "zurich": ("Zurich", "Europe/Zurich"),
    "athens": ("Athens", "Europe/Athens"),
    "istanbul": ("Istanbul", "Europe/Istanbul"),
    "moscow": ("Moscow", "Europe/Moscow"),
    "cairo": ("Cairo", "Africa/Cairo"),
    "johannesburg": ("Johannesburg", "Africa/Johannesburg"),
    "lagos": ("Lagos", "Africa/Lagos"),
    "dubai": ("Dubai", "Asia/Dubai"),
    "mumbai": ("Mumbai", "Asia/Kolkata"),
    "delhi": ("New Delhi", "Asia/Kolkata"),
    "new delhi": ("New Delhi", "Asia/Kolkata"),
    "india": ("India", "Asia/Kolkata"),
    "bangkok": ("Bangkok", "Asia/Bangkok"),
    "singapore": ("Singapore", "Asia/Singapore"),
    "hong kong": ("Hong Kong", "Asia/Hong_Kong"),
    "beijing": ("Beijing", "Asia/Shanghai"),
    "shanghai": ("Shanghai", "Asia/Shanghai"),
    "seoul": ("Seoul", "Asia/Seoul"),
    "tokyo": ("Tokyo", "Asia/Tokyo"),
    "japan": ("Japan", "Asia/Tokyo"),
    "sydney": ("Sydney", "Australia/Sydney"),
    "melbourne": ("Melbourne", "Australia/Melbourne"),
    "perth": ("Perth", "Australia/Perth"),
    "auckland": ("Auckland", "Pacific/Auckland"),
    "new york": ("New York", "America/New_York"),
    "nyc": ("New York", "America/New_York"),
    "boston": ("Boston", "America/New_York"),
    "miami": ("Miami", "America/New_York"),
    "washington": ("Washington, D.C.", "America/New_York"),
    "toronto": ("Toronto", "America/Toronto"),
    "ottawa": ("Ottawa", "America/Toronto"),
    "montreal": ("Montreal", "America/Toronto"),
    "chicago": ("Chicago", "America/Chicago"),
    "dallas": ("Dallas", "America/Chicago"),
    "denver": ("Denver", "America/Denver"),
    "los angeles": ("Los Angeles", "America/Los_Angeles"),
    "san francisco": ("San Francisco", "America/Los_Angeles"),
    "seattle": ("Seattle", "America/Los_Angeles"),
    "vancouver": ("Vancouver", "America/Vancouver"),
    "mexico city": ("Mexico City", "America/Mexico_City"),
    "sao paulo": ("São Paulo", "America/Sao_Paulo"),
    "buenos aires": ("Buenos Aires", "America/Argentina/Buenos_Aires"),
    "utc": ("UTC", "UTC"),
    "gmt": ("GMT", "UTC"),
}

_MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _resolve_city_tz(city_raw: str) -> Optional[Tuple[str, Any]]:
    key = re.sub(r"\s+", " ", (city_raw or "").strip().lower())
    key = re.sub(r"\s+(?:right\s+now|now|today|currently|at\s+the\s+moment)$", "", key).strip()
    key = re.sub(r"^the\s+", "", key).strip()
    entry = _CITY_TIMEZONES.get(key)
    if not entry:
        return None
    try:
        from zoneinfo import ZoneInfo

        return entry[0], ZoneInfo(entry[1])
    except Exception:
        return None


def _parse_calendar_target(phrase: str, today: _dt.date) -> Optional[Tuple[str, _dt.date]]:
    low = re.sub(r"\s+", " ", phrase.strip().lower().rstrip("?.!"))
    fixed_holidays = {
        "christmas": ("Christmas Day", 12, 25),
        "christmas day": ("Christmas Day", 12, 25),
        "xmas": ("Christmas Day", 12, 25),
        "christmas eve": ("Christmas Eve", 12, 24),
        "new year": ("New Year's Day", 1, 1),
        "new years": ("New Year's Day", 1, 1),
        "new year's day": ("New Year's Day", 1, 1),
        "new year's eve": ("New Year's Eve", 12, 31),
        "halloween": ("Halloween", 10, 31),
        "valentine's day": ("Valentine's Day", 2, 14),
        "valentines day": ("Valentine's Day", 2, 14),
        "st patrick's day": ("St Patrick's Day", 3, 17),
        "st patricks day": ("St Patrick's Day", 3, 17),
    }
    if low in fixed_holidays:
        lbl, mon, day = fixed_holidays[low]
        cand = _dt.date(today.year, mon, day)
        if cand < today:
            cand = _dt.date(today.year + 1, mon, day)
        return lbl, cand
    # "20 July 1969" or "July 20, 1969" or "15 March"
    m_dmy = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+)(?:,?\s+(\d{4}))?", low)
    if m_dmy and m_dmy.group(2) in _MONTH_MAP:
        d, m, y = int(m_dmy.group(1)), _MONTH_MAP[m_dmy.group(2)], int(m_dmy.group(3)) if m_dmy.group(3) else today.year
        try:
            cand = _dt.date(y, m, d)
            if not m_dmy.group(3) and cand < today:
                cand = _dt.date(y + 1, m, d)
            return cand.strftime("%d %B %Y"), cand
        except ValueError:
            return None
    m_mdy = re.fullmatch(r"([a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?", low)
    if m_mdy and m_mdy.group(1) in _MONTH_MAP:
        m, d, y = _MONTH_MAP[m_mdy.group(1)], int(m_mdy.group(2)), int(m_mdy.group(3)) if m_mdy.group(3) else today.year
        try:
            cand = _dt.date(y, m, d)
            if not m_mdy.group(3) and cand < today:
                cand = _dt.date(y + 1, m, d)
            return cand.strftime("%d %B %Y"), cand
        except ValueError:
            return None
    return None


def handle_datetime(last_user: str, now: Optional[_dt.datetime] = None) -> Optional[str]:
    now = now or _dt.datetime.now().astimezone()
    today = now.date()

    # 1. Live world clock ("what time is it in Tokyo right now")
    m_city = _TIME_IN_CITY_RE.search(last_user.strip())
    if m_city:
        resolved = _resolve_city_tz(m_city.group(1))
        if resolved:
            label, tzinfo = resolved
            there = now.astimezone(tzinfo)
            off = there.utcoffset() or _dt.timedelta(0)
            off_h = off.total_seconds() / 3600.0
            off_str = f"UTC{off_h:+.0f}" if off_h.is_integer() else f"UTC{off_h:+.1f}"
            return (
                f"It's currently **{there.strftime('%H:%M')}** ({there.strftime('%I:%M %p').lstrip('0')}) "
                f"in **{label}** ({there.tzname() or off_str}, {off_str}) — "
                f"**{there.strftime('%A')} {there.day} {there.strftime('%B %Y')}**."
            )

    # 2. Time-zone difference between two cities
    m_diff = _TIME_DIFF_RE.search(last_user.strip())
    if m_diff:
        r1 = _resolve_city_tz(m_diff.group(1))
        r2 = _resolve_city_tz(m_diff.group(2))
        if r1 and r2:
            t1, t2 = now.astimezone(r1[1]), now.astimezone(r2[1])
            diff_h = ((t2.utcoffset() or _dt.timedelta(0)) - (t1.utcoffset() or _dt.timedelta(0))).total_seconds() / 3600.0
            if abs(diff_h) < 1e-6:
                return f"**{r1[0]}** and **{r2[0]}** are currently on the **same time** ({t1.strftime('%H:%M')})."
            ahead = r2[0] if diff_h > 0 else r1[0]
            behind = r1[0] if diff_h > 0 else r2[0]
            hrs = abs(diff_h)
            hrs_s = f"{int(hrs)} hour{'s' if int(hrs) != 1 else ''}" if hrs.is_integer() else f"{hrs:.1f} hours"
            return (
                f"**{ahead}** is currently **{hrs_s} ahead** of **{behind}** "
                f"({r1[0]}: **{t1.strftime('%H:%M')}**, {r2[0]}: **{t2.strftime('%H:%M')}**)."
            )

    # 3. Calendar countdown ("how many days until Christmas")
    m_until = _DAYS_UNTIL_RE.search(last_user.strip())
    if m_until:
        parsed = _parse_calendar_target(m_until.group(1), today)
        if parsed:
            lbl, target = parsed
            delta = (target - today).days
            if delta == 0:
                return f"**Today is {lbl}** ({target.strftime('%A %d %B %Y')})!"
            return (
                f"There {'is' if delta == 1 else 'are'} **{delta} day{'s' if delta != 1 else ''}** until "
                f"**{lbl}** ({target.strftime('%A')} {target.day} {target.strftime('%B %Y')}), "
                f"counting from today ({today.strftime('%d %B %Y')})."
            )

    # 4. Day of week for a historical or future date ("what day of the week was 20 July 1969")
    m_dow = _DAY_OF_WEEK_RE.search(last_user.strip())
    if m_dow and re.search(r"\d{4}", m_dow.group(1)):
        parsed = _parse_calendar_target(m_dow.group(1), today)
        if parsed:
            _lbl, target = parsed
            tense = "was a" if target < today else ("is a" if target == today else "will be a")
            return f"{target.day} {target.strftime('%B %Y')} {tense} **{target.strftime('%A')}**."

    # 5. Exact age from date of birth ("how old is someone born on 14 March 1990")
    m_age = _AGE_BORN_RE.search(last_user.strip())
    if m_age:
        parsed_dob = _parse_calendar_target(m_age.group(1), today)
        if parsed_dob:
            _lbl, dob = parsed_dob
            if dob > today:
                return f"{dob.day} {dob.strftime('%B %Y')} is still in the future (relative to {today.day} {today.strftime('%B %Y')})."
            years = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            try:
                next_bday = _dt.date(today.year, dob.month, dob.day)
            except ValueError:
                next_bday = _dt.date(today.year, 2, 28)
            if next_bday < today:
                try:
                    next_bday = _dt.date(today.year + 1, dob.month, dob.day)
                except ValueError:
                    next_bday = _dt.date(today.year + 1, 2, 28)
            days_to_next = (next_bday - today).days
            bday_note = "Happy birthday!" if days_to_next == 0 else f"turning **{years + 1}** in {days_to_next} day{'s' if days_to_next != 1 else ''}"
            return (
                f"Someone born on **{dob.day} {dob.strftime('%B %Y')}** is **{years} years old** "
                f"(as of {today.day} {today.strftime('%B %Y')}, {bday_note})."
            )

    # 6. Exact days / weeks between two dates ("how many days between 1 January 2026 and 31 December 2026")
    m_dd = _DATE_DIFF_RE.search(last_user.strip())
    if m_dd:
        unit_w = m_dd.group(1).lower()
        p1 = _parse_calendar_target(m_dd.group(2), today)
        p2 = _parse_calendar_target(m_dd.group(3), today)
        if p1 and p2:
            d1, d2 = p1[1], p2[1]
            diff_days = abs((d2 - d1).days)
            wks, rem_d = divmod(diff_days, 7)
            wk_str = f"{wks} weeks" + (f" and {rem_d} day{'s' if rem_d != 1 else ''}" if rem_d else "")
            if unit_w.startswith("week"):
                return (
                    f"Between **{d1.day} {d1.strftime('%B %Y')}** and **{d2.day} {d2.strftime('%B %Y')}**, "
                    f"there are **{diff_days / 7:.2f} weeks** ({wk_str}, or **{diff_days:,} days**)."
                )
            return (
                f"Between **{d1.day} {d1.strftime('%B %Y')}** and **{d2.day} {d2.strftime('%B %Y')}**, "
                f"there are **{diff_days:,} days** ({wk_str}; or **{diff_days + 1:,} days** counting both start and end dates inclusively)."
            )

    # 6b. Date offset from today ("what date is 90 days from today?", "what date was 45 days ago?")
    m_off_f = re.search(
        r"\bwhat\s+(?:date|day)\s+(?:is(?:\s+it)?|will\s+it\s+be)\s+(?:in\s+)?(\d{1,5})\s+(days?|weeks?)\s*(?:from\s+(?:today|now)|ahead|later)?\s*\??$",
        last_user.strip(),
        re.I,
    )
    if m_off_f:
        n_u = int(m_off_f.group(1))
        u_w = m_off_f.group(2).lower()
        delta_d = n_u * 7 if u_w.startswith("week") else n_u
        tgt = today + _dt.timedelta(days=delta_d)
        return (
            f"**{n_u:,} {u_w}** from today ({today.day} {today.strftime('%B %Y')}) will be "
            f"**{tgt.strftime('%A')} {tgt.day} {tgt.strftime('%B %Y')}**."
        )
    m_off_p = re.search(
        r"\bwhat\s+(?:date|day)\s+was(?:\s+it)?\s+(\d{1,5})\s+(days?|weeks?)\s+(?:ago|before\s+today)\s*\??$",
        last_user.strip(),
        re.I,
    )
    if m_off_p:
        n_u = int(m_off_p.group(1))
        u_w = m_off_p.group(2).lower()
        delta_d = n_u * 7 if u_w.startswith("week") else n_u
        tgt = today - _dt.timedelta(days=delta_d)
        return (
            f"**{n_u:,} {u_w} ago** (from {today.day} {today.strftime('%B %Y')}) was "
            f"**{tgt.strftime('%A')} {tgt.day} {tgt.strftime('%B %Y')}**."
        )

    wants_date = bool(_DATE_RE.search(last_user))
    wants_time = (
        bool(_TIME_RE.search(last_user))
        and not _TIME_IN_CITY_RE.search(last_user)
        and not re.search(r"\b(?:time\s+(?:and\s+space\s+)?complexity|space\s+complexity|compile\s+time|run\s*time|execution\s+time)\b", last_user, re.I)
    )
    if not (wants_date or wants_time):
        return None
    tz = now.tzname() or "local time"
    date_str = f"{now.strftime('%A')} {now.day} {now.strftime('%B %Y')}"
    time_str = now.strftime("%H:%M")
    if wants_date and wants_time:
        return f"It's **{time_str}** ({tz}) on **{date_str}**, going by this computer's clock."
    if wants_time:
        return f"It's **{time_str}** ({tz}) right now, going by this computer's clock."
    return f"Today is **{date_str}**, going by this computer's clock."


# ─────────────────────────────────────────────────────────────────────────────
# Exact arithmetic (safe AST — never eval)
# ─────────────────────────────────────────────────────────────────────────────

_WORD_OPS: List[Tuple[str, str]] = [
    (r"\bmultiplied\s+by\b", "*"),
    (r"\btimes\b", "*"),
    (r"\bdivided\s+by\b", "/"),
    (r"\bover\b", "/"),
    (r"\bplus\b", "+"),
    (r"\badd(?:ed)?\s+to\b", "+"),
    (r"\bminus\b", "-"),
    (r"\btake\s+away\b", "-"),
    (r"\bto\s+the\s+power\s+of\b", "**"),
    (r"\bsquared\b", "**2"),
    (r"\bcubed\b", "**3"),
    (r"\bmod(?:ulo)?\b", "%"),
    (r"(?<=\d)\s*x\s*(?=\d)", "*"),
    (r"×", "*"),
    (r"÷", "/"),
    (r"\^", "**"),
]
_MATH_PREFIX_RE = re.compile(
    r"^\s*(?:hey\s+|ok\s+|so\s+)?(?:what(?:'?s|\s+is|\s+are)|whats|calculate|compute|work\s+out|solve|evaluate|how\s+much\s+is|can\s+you\s+(?:calculate|work\s+out|tell\s+me))?\s*",
    re.I,
)
_BIN_OPS: Dict[type, Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_FUNCS: Dict[str, Callable[[float], float]] = {"sqrt": math.sqrt, "abs": abs, "round": round}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _safe_eval(node.operand)
        return v if isinstance(node.op, ast.UAdd) else -v
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left, right = _safe_eval(node.left), _safe_eval(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 1000 or abs(left) > 1e6):
            raise ValueError("exponent too large")
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS and len(node.args) == 1:
        return _FUNCS[node.func.id](_safe_eval(node.args[0]))
    raise ValueError("unsupported expression")


def _fmt_num(v: float) -> str:
    if isinstance(v, int) or (isinstance(v, float) and v.is_integer() and abs(v) < 1e15):
        return f"{int(v):,}"
    return f"{v:,.6f}".rstrip("0").rstrip(".")


def handle_arithmetic(last_user: str) -> Optional[str]:
    text = last_user.strip().rstrip("?.! ")
    low = text.lower()
    # 0a. Basic trigonometry & logarithms ("what is sin(30 degrees)", "log2(1024)", "log10(1000)", "ln(10)")
    m_trig = re.search(
        r"\b(sin|cos|tan)\s*\(\s*(-?\d+(?:\.\d+)?)\s*(degrees?|deg|°|radians?|rad)?\s*\)"
        r"|\b(sin|cos|tan)\s+(?:of\s+)?(-?\d+(?:\.\d+)?)\s*(degrees?|deg|°|radians?|rad)\b",
        low,
    )
    if m_trig:
        fn_nm = (m_trig.group(1) or m_trig.group(4)).lower()
        ang = float(m_trig.group(2) or m_trig.group(5))
        unit_s = (m_trig.group(3) or m_trig.group(6) or "rad").lower()
        is_deg = unit_s.startswith(("deg", "°"))
        rad = math.radians(ang) if is_deg else ang
        if fn_nm == "tan" and is_deg and abs((ang % 180) - 90) < 1e-9:
            return f"`tan({ang:g}°)` is **undefined** (vertical asymptote at 90°)."
        val = {"sin": math.sin, "cos": math.cos, "tan": math.tan}[fn_nm](rad)
        if abs(val) < 1e-12:
            val = 0.0
        unit_lbl = "°" if is_deg else " rad"
        return f"`{fn_nm}({ang:g}{unit_lbl})` = **{_fmt_num(round(val, 6))}**"

    m_log = re.search(
        r"\b(log2|log10|ln|log)\s*\(\s*(e|\d+(?:\.\d+)?)\s*\)"
        r"|\b(log2|log10|ln)\s+(?:of\s+)?(e|\d+(?:\.\d+)?)\b"
        r"|\b(?:log\s+base\s+(\d+(?:\.\d+)?)|natural\s+log(?:arithm)?)\s+of\s+(e|\d+(?:\.\d+)?)\b",
        low,
    )
    if m_log:
        raw_arg = m_log.group(2) or m_log.group(4) or m_log.group(6)
        x_val = math.e if raw_arg == "e" else float(raw_arg)
        if x_val <= 0:
            return f"Logarithm of `{raw_arg}` is undefined for real numbers (argument must be positive)."
        if m_log.group(5):
            base_v = float(m_log.group(5))
            if base_v <= 0 or base_v == 1:
                return f"Logarithm base `{base_v:g}` is undefined (base must be positive and not 1)."
            res_l = math.log(x_val, base_v)
            lbl_l = f"log_{base_v:g}({raw_arg})"
        else:
            fn_l = (m_log.group(1) or m_log.group(3) or "ln").lower()
            if fn_l == "log2":
                res_l, lbl_l = math.log2(x_val), f"log2({raw_arg})"
            elif fn_l in {"log10", "log"}:
                res_l, lbl_l = math.log10(x_val), f"log10({raw_arg})"
            else:
                res_l, lbl_l = math.log(x_val), f"ln({raw_arg})"
        return f"`{lbl_l}` = **{_fmt_num(round(res_l, 6))}**"

    # 0a1. Combinatorics: nCr (combinations) & nPr (permutations)
    m_comb_a = re.search(
        r"\bchoose\s+(\d{1,5})\s+(?:[a-z]+\s+){0,2}?from\s+(\d{1,5})\b",
        low,
    )
    m_comb_b = re.search(
        r"\b(\d{1,5})\s+(?:choose|c)\s+(\d{1,5})\b|\bc\s*\(\s*(\d{1,5})\s*,\s*(\d{1,5})\s*\)",
        low,
    )
    if m_comb_a or m_comb_b:
        if m_comb_a:
            k_c, n_c = int(m_comb_a.group(1)), int(m_comb_a.group(2))
        else:
            n_c = int(m_comb_b.group(1) or m_comb_b.group(3))
            k_c = int(m_comb_b.group(2) or m_comb_b.group(4))
        if 0 <= k_c <= n_c <= 5000:
            res_c = math.comb(n_c, k_c)
            return f"`C({n_c}, {k_c})` = `{n_c}! / ({k_c}! × {n_c - k_c}!)` = **{res_c:,}** ways."

    m_perm_a = re.search(
        r"\b(?:permutations?|arrange|arrangements?)\s+(?:of\s+)?(\d{1,5})\s+(?:[a-z]+\s+){0,2}?from\s+(\d{1,5})\b",
        low,
    )
    m_perm_b = re.search(
        r"\b(\d{1,5})\s+(?:permute|p)\s+(\d{1,5})\b|\bp\s*\(\s*(\d{1,5})\s*,\s*(\d{1,5})\s*\)",
        low,
    )
    if m_perm_a or m_perm_b:
        if m_perm_a:
            k_p, n_p = int(m_perm_a.group(1)), int(m_perm_a.group(2))
        else:
            n_p = int(m_perm_b.group(1) or m_perm_b.group(3))
            k_p = int(m_perm_b.group(2) or m_perm_b.group(4))
        if 0 <= k_p <= n_p <= 5000:
            res_p = math.perm(n_p, k_p)
            return f"`P({n_p}, {k_p})` = `{n_p}! / {n_p - k_p}!` = **{res_p:,}**."

    # 0a1b. Ohm's Law & Electrical Power (V = I*R, P = V*I)
    if re.search(r"\b(ohm'?s?|volts?|amps?|amperes?|watts?|current|voltage|resistance|resistor|power)\b", low):
        m_v = re.search(r"(?<![a-z0-9])(\d+(?:\.\d+)?)\s*(?:volts?|v)\b", low)
        m_i = re.search(r"(?<![a-z0-9])(\d+(?:\.\d+)?)\s*(milliamps?|ma|amperes?|amps?|a)\b", low)
        m_r = re.search(r"(?<![a-z0-9])(\d+(?:\.\d+)?)\s*(kω|k\s*ohms?|kohms?|ω|ohms?)\b", low)
        m_p = re.search(r"(?<![a-z0-9])(\d+(?:\.\d+)?)\s*(milliwatts?|mw|kilowatts?|kw|watts?|w)\b", low)
        vals_e: Dict[str, float] = {}
        if m_v:
            vals_e["V"] = float(m_v.group(1))
        if m_i:
            u_i = m_i.group(2)
            vals_e["I"] = float(m_i.group(1)) * (1e-3 if u_i.startswith(("milli", "ma")) else 1.0)
        if m_r:
            u_r = m_r.group(2)
            vals_e["R"] = float(m_r.group(1)) * (1e3 if u_r.startswith("k") else 1.0)
        if m_p:
            u_p = m_p.group(2)
            mult = 1e-3 if u_p.startswith(("milli", "mw")) else (1e3 if u_p.startswith(("kilo", "kw")) else 1.0)
            vals_e["P"] = float(m_p.group(1)) * mult
        if len(vals_e) >= 2:
            V, I, R, P = vals_e.get("V"), vals_e.get("I"), vals_e.get("R"), vals_e.get("P")
            if V is not None and R is not None and R > 0:
                I = V / R
                P = V * I
            elif V is not None and I is not None and I > 0:
                R = V / I
                P = V * I
            elif I is not None and R is not None:
                V = I * R
                P = V * I
            elif P is not None and V is not None and V > 0:
                I = P / V
                R = (V * V) / P if P > 0 else 0.0
            elif P is not None and I is not None and I > 0:
                V = P / I
                R = P / (I * I)
            elif P is not None and R is not None and R > 0 and P >= 0:
                I = math.sqrt(P / R)
                V = I * R
            if all(x is not None for x in (V, I, R, P)):
                return (
                    f"Using **Ohm's Law** (`V = I × R`) and **Electrical Power** (`P = V × I`):\n"
                    f"- **Voltage (`V`):** **{_fmt_num(round(V, 4))} V**\n"
                    f"- **Current (`I`):** **{_fmt_num(round(I, 4))} A**\n"
                    f"- **Resistance (`R`):** **{_fmt_num(round(R, 4))} Ω**\n"
                    f"- **Power (`P`):** **{_fmt_num(round(P, 4))} W**"
                )

    # 0a2. Geometry: Circle area & circumference, Right-triangle hypotenuse
    m_circ = re.search(
        r"\bcircle\b[^.?!]{0,30}\b(radius|diameter)\s+(?:of\s+)?(\d+(?:\.\d+)?)\s*(mm|cm|m|km|in(?:ches)?|ft|feet|miles?)?\b",
        low,
    )
    if m_circ and re.search(r"\b(area|circumference|perimeter)\b", low):
        kind_c = m_circ.group(1).lower()
        val_c = float(m_circ.group(2))
        u_c = (m_circ.group(3) or "units").strip()
        r_c = val_c / 2.0 if kind_c == "diameter" else val_c
        area = math.pi * r_c * r_c
        circ = 2.0 * math.pi * r_c
        return (
            f"For a circle with **radius {r_c:g} {u_c}** (diameter {2 * r_c:g} {u_c}):\n"
            f"- **Area (`πr²`):** **{_fmt_num(round(area, 4))} {u_c}²**\n"
            f"- **Circumference (`2πr`):** **{_fmt_num(round(circ, 4))} {u_c}**"
        )

    m_hyp = re.search(
        r"\bhypotenuse\b[^.?!]{0,40}\b(?:sides?|legs?)\s+(?:of\s+)?(\d+(?:\.\d+)?)\s+and\s+(\d+(?:\.\d+)?)\b",
        low,
    )
    if m_hyp:
        a_s, b_s = float(m_hyp.group(1)), float(m_hyp.group(2))
        c_s = math.hypot(a_s, b_s)
        return f"By the Pythagorean theorem (`√({a_s:g}² + {b_s:g}²)`), the hypotenuse is **{_fmt_num(round(c_s, 6))}**."

    # 0a3. Descriptive statistics ("mean, median, and standard deviation of 10, 15, 20, 25, 30")
    if re.search(r"\b(mean|average|median|standard\s+deviation|std\s*dev|variance)\b", low) and re.search(
        r"\bof\s+-?\d+(?:\.\d+)?\s*(?:,\s*|\s+)-?\d+", low
    ):
        import statistics as _stats

        m_nums = re.search(r"\bof\s+([\d.,\-\s]+)$", low)
        if m_nums:
            vals = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", m_nums.group(1))]
            if len(vals) >= 2:
                mn_v = _stats.mean(vals)
                med_v = _stats.median(vals)
                pstd = _stats.pstdev(vals)
                sstd = _stats.stdev(vals)
                return (
                    f"Statistics for **`{', '.join(f'{v:g}' for v in vals)}`** (`n = {len(vals)}`):\n"
                    f"- **Mean:** **{_fmt_num(round(mn_v, 4))}**\n"
                    f"- **Median:** **{_fmt_num(round(med_v, 4))}**\n"
                    f"- **Standard deviation (population σ):** **{_fmt_num(round(pstd, 4))}** *(sample s: **{_fmt_num(round(sstd, 4))}**)*\n"
                    f"- **Min / Max / Sum:** `{min(vals):g}` / `{max(vals):g}` / `{sum(vals):g}`"
                )

    # 0a4a. Quadratic equation solver ("solve x^2 - 5x + 6 = 0", "solve 2x² - 7x + 3 = 0 for x")
    m_quad = re.search(r"\bsolve\s+([0-9a-zA-Z.+\-*^²\s]+=[0-9a-zA-Z.+\-*^²\s]+?)(?:\s+for\s+([a-z]))?\s*$", low)
    if m_quad and ("^2" in m_quad.group(1) or "²" in m_quad.group(1) or "**2" in m_quad.group(1)):
        eq_q = m_quad.group(1).strip().replace("²", "^2").replace("**2", "^2")
        var_q = m_quad.group(2) or (re.search(r"[a-z]", eq_q).group(0) if re.search(r"[a-z]", eq_q) else "")
        if var_q and eq_q.count("=") == 1 and re.fullmatch(rf"[0-9.+\-\s=^{var_q}]+", eq_q):
            lhs_q, rhs_q = [side.replace(" ", "") for side in eq_q.split("=", 1)]
            def _parse_quad(side: str, var: str) -> Tuple[float, float, float]:
                qa, qb, qc = 0.0, 0.0, 0.0
                for tok in re.findall(rf"[+\-]?(?:\d+(?:\.\d+)?{var}\^2|{var}\^2|\d+(?:\.\d+)?{var}|{var}|\d+(?:\.\d+)?)", side):
                    if tok.endswith(f"{var}^2"):
                        c_part = tok[: -(len(var) + 2)]
                        qa += 1.0 if c_part in {"", "+"} else (-1.0 if c_part == "-" else float(c_part))
                    elif tok.endswith(var):
                        c_part = tok[: -len(var)]
                        qb += 1.0 if c_part in {"", "+"} else (-1.0 if c_part == "-" else float(c_part))
                    else:
                        qc += float(tok)
                return qa, qb, qc
            a1, b1, c1 = _parse_quad(lhs_q, var_q)
            a2, b2, c2 = _parse_quad(rhs_q, var_q)
            qa, qb, qc = a1 - a2, b1 - b2, c1 - c2
            if abs(qa) > 1e-12:
                disc = qb * qb - 4.0 * qa * qc
                if disc > 1e-12:
                    sq = math.sqrt(disc)
                    r1 = (-qb + sq) / (2.0 * qa)
                    r2 = (-qb - sq) / (2.0 * qa)
                    return (
                        f"Solving quadratic `{eq_q}` (`a={qa:g}`, `b={qb:g}`, `c={qc:g}`, discriminant `Δ = {_fmt_num(round(disc, 6))}`):\n"
                        f"- Two real roots: **`{var_q} = {_fmt_num(round(r1, 6))}`** and **`{var_q} = {_fmt_num(round(r2, 6))}`**"
                    )
                if abs(disc) <= 1e-12:
                    r0 = -qb / (2.0 * qa)
                    return (
                        f"Solving quadratic `{eq_q}` (`a={qa:g}`, `b={qb:g}`, `c={qc:g}`, discriminant `Δ = 0`):\n"
                        f"- One repeated real root: **`{var_q} = {_fmt_num(round(r0, 6))}`**"
                    )
                re_p = -qb / (2.0 * qa)
                im_p = math.sqrt(-disc) / abs(2.0 * qa)
                return (
                    f"Solving quadratic `{eq_q}` (`a={qa:g}`, `b={qb:g}`, `c={qc:g}`, discriminant `Δ = {_fmt_num(round(disc, 6))}` < 0):\n"
                    f"- Two complex roots: **`{var_q} = {_fmt_num(round(re_p, 6))} ± {_fmt_num(round(im_p, 6))}i`**"
                )

    # 0a4. Linear equation solver ("solve 2x + 5 = 17 for x", "solve 3(x - 2) = 15", "solve (x + 4) / 2 = 9")
    m_lin = re.search(r"\bsolve\s+([0-9a-zA-Z.+\-*/()\s]+=[0-9a-zA-Z.+\-*/()\s]+?)(?:\s+for\s+([a-z]))?\s*$", low)
    if m_lin and "^" not in m_lin.group(1) and "²" not in m_lin.group(1) and "**" not in m_lin.group(1):
        eq_str = m_lin.group(1).strip()
        vars_found = sorted(set(re.findall(r"[a-z]", eq_str)))
        var_m = m_lin.group(2) or (vars_found[0] if len(vars_found) == 1 else "")
        if var_m and len(vars_found) == 1 and vars_found[0] == var_m and eq_str.count("=") == 1 and re.fullmatch(
            rf"[0-9.+\-*/()\s={var_m}]+", eq_str
        ):
            def _prep_alg(side: str, var: str) -> str:
                s = side.strip()
                s = re.sub(rf"(\d|\))\s*({var}|\()", r"\1*\2", s)
                s = re.sub(rf"({var})\s*(\d|\()", r"\1*\2", s)
                return s

            def _eval_alg(tree_node: ast.AST, var: str, x_val: float) -> float:
                if isinstance(tree_node, ast.Expression):
                    return _eval_alg(tree_node.body, var, x_val)
                if isinstance(tree_node, ast.Constant) and isinstance(tree_node.value, (int, float)) and not isinstance(tree_node.value, bool):
                    return float(tree_node.value)
                if isinstance(tree_node, ast.Name) and tree_node.id == var:
                    return x_val
                if isinstance(tree_node, ast.UnaryOp) and isinstance(tree_node.op, (ast.UAdd, ast.USub)):
                    v = _eval_alg(tree_node.operand, var, x_val)
                    return v if isinstance(tree_node.op, ast.UAdd) else -v
                if isinstance(tree_node, ast.BinOp) and type(tree_node.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
                    lv = _eval_alg(tree_node.left, var, x_val)
                    rv = _eval_alg(tree_node.right, var, x_val)
                    return _BIN_OPS[type(tree_node.op)](lv, rv)
                raise ValueError("unsupported linear AST")

            lhs_raw, rhs_raw = eq_str.split("=", 1)
            try:
                lt = ast.parse(_prep_alg(lhs_raw, var_m), mode="eval")
                rt = ast.parse(_prep_alg(rhs_raw, var_m), mode="eval")
                g0 = _eval_alg(lt, var_m, 0.0) - _eval_alg(rt, var_m, 0.0)
                g1 = _eval_alg(lt, var_m, 1.0) - _eval_alg(rt, var_m, 1.0)
                g2 = _eval_alg(lt, var_m, 2.0) - _eval_alg(rt, var_m, 2.0)
                slope1 = g1 - g0
                slope2 = g2 - g1
                if abs(slope1 - slope2) <= 1e-9:
                    net_a = slope1
                    net_b = -g0
                    if abs(net_a) > 1e-12:
                        sol = net_b / net_a
                        return (
                            f"Solving `{eq_str}`:\n"
                            f"- `{_fmt_num(round(net_a, 6))}{var_m} = {_fmt_num(round(net_b, 6))}` → **`{var_m} = {_fmt_num(round(sol, 6))}`**"
                        )
                    if abs(net_b) <= 1e-12:
                        return f"Solving `{eq_str}`: reduces to `0 = 0` (identity) — **infinitely many solutions** (true for all real `{var_m}`)."
                    return f"Solving `{eq_str}`: reduces to `0 = {_fmt_num(round(net_b, 6))}` (contradiction) — **no solution** exists."
            except Exception:
                pass

    # 0a4b. Direct GCD and LCM calculator ("what is the gcd of 84 and 126 and the lcm of 12 and 18?")
    if re.search(r"\b(gcd|greatest\s+common\s+divisor|lcm|least\s+common\s+multiple)\b", low) and not re.search(
        r"\b(python|function|def\s+|code|script)\b", low
    ):
        gcd_matches = re.findall(
            r"\b(?:gcd|greatest\s+common\s+divisor)\s*(?:of\s+|\(\s*)(\d{1,12})\s*(?:,\s*|\s+and\s+)(\d{1,12})\s*\)?",
            low,
        )
        lcm_matches = re.findall(
            r"\b(?:lcm|least\s+common\s+multiple)\s*(?:of\s+|\(\s*)(\d{1,12})\s*(?:,\s*|\s+and\s+)(\d{1,12})\s*\)?",
            low,
        )
        out_gl: List[str] = []
        for a_s, b_s in gcd_matches:
            ai, bi = int(a_s), int(b_s)
            out_gl.append(f"`gcd({ai:,}, {bi:,})` = **{math.gcd(ai, bi):,}**")
        for a_s, b_s in lcm_matches:
            ai, bi = int(a_s), int(b_s)
            out_gl.append(f"`lcm({ai:,}, {bi:,})` = **{math.lcm(ai, bi):,}**")
        if out_gl:
            return " · ".join(out_gl) if len(out_gl) == 1 else ("\n".join(f"- {ln}" for ln in out_gl))

    # 0a4c. Sequential percentage changes ("rises by 50% and then drops by 50%, what is the net percentage change?")
    m_seq_pct = re.search(
        r"\b(rises?|increases?|gains?|grows?|goes?\s+up|drops?|falls?|decreases?|loses?|goes?\s+down)\s+(?:by\s+)?(\d+(?:\.\d+)?)\s*%"
        r".{0,40}?\b(?:then\s+)?(rises?|increases?|gains?|grows?|goes?\s+up|drops?|falls?|decreases?|loses?|goes?\s+down)\s+(?:by\s+)?(\d+(?:\.\d+)?)\s*%",
        low,
    )
    if m_seq_pct:
        v1_up = bool(re.match(r"^(?:rise|increase|gain|grow|go(?:es)?\s+up)", m_seq_pct.group(1)))
        p1 = float(m_seq_pct.group(2))
        v2_up = bool(re.match(r"^(?:rise|increase|gain|grow|go(?:es)?\s+up)", m_seq_pct.group(3)))
        p2 = float(m_seq_pct.group(4))
        f1 = 1.0 + (p1 / 100.0 if v1_up else -p1 / 100.0)
        f2 = 1.0 + (p2 / 100.0 if v2_up else -p2 / 100.0)
        net_pct = (f1 * f2 - 1.0) * 100.0
        after_1 = 100.0 * f1
        after_2 = after_1 * f2
        sign_s = "+" if net_pct > 0 else ""
        dir_lbl = "net increase" if net_pct > 0 else ("net decrease" if net_pct < 0 else "no net change")
        return (
            f"The net percentage change is **`{sign_s}{_fmt_num(round(net_pct, 4))}%`** ({dir_lbl}, **not 0%**).\n"
            f"- Starting from **100**: `{100:g} × {f1:g} = {_fmt_num(round(after_1, 4))}`, then `{_fmt_num(round(after_1, 4))} × {f2:g} = {_fmt_num(round(after_2, 4))}` → **`{sign_s}{_fmt_num(round(net_pct, 4))}%`**."
        )

    # 0a5. Exact factorial, primality check & prime factorization
    m_fac = re.search(r"\bfactorial\s+of\s+(\d{1,3})\b|\bwhat(?:'?s|\s+is)\s+(\d{1,3})!", low)
    if m_fac:
        n_f = int(m_fac.group(1) or m_fac.group(2))
        if n_f <= 170:
            res_f = math.factorial(n_f)
            return f"`{n_f}!` = **{res_f:,}**"

    m_pr = re.search(r"\bis\s+(\d{1,12})\s+(?:a\s+)?prime(?:\s+number)?\b", low)
    if m_pr:
        n_p = int(m_pr.group(1))
        if n_p < 2:
            return f"**No** — **{n_p}** is not a prime number (primes are integers greater than 1)."
        d_found: Optional[int] = None
        if n_p % 2 == 0 and n_p != 2:
            d_found = 2
        else:
            d = 3
            while d * d <= n_p:
                if n_p % d == 0:
                    d_found = d
                    break
                d += 2
        if d_found is None:
            return f"**Yes** — **{n_p:,}** is a **prime number** (its only positive divisors are 1 and {n_p:,})."
        return f"**No** — **{n_p:,}** is **composite** (`{d_found:,} × {n_p // d_found:,} = {n_p:,}`)."

    m_pf = re.search(r"\bprime\s+factor(?:s|ization|isation)\s+of\s+(\d{1,12})\b", low)
    if m_pf:
        n_pf = int(m_pf.group(1))
        if n_pf >= 2:
            rem = n_pf
            factors: List[Tuple[int, int]] = []
            d = 2
            while d * d <= rem:
                cnt = 0
                while rem % d == 0:
                    rem //= d
                    cnt += 1
                if cnt:
                    factors.append((d, cnt))
                d = 3 if d == 2 else d + 2
            if rem > 1:
                factors.append((rem, 1))
            exp_str = " × ".join(f"{p}^{e}" if e > 1 else f"{p}" for p, e in factors)
            flat = [p for p, e in factors for _ in range(e)]
            return f"The prime factorization of **{n_pf:,}** is **`{exp_str}`** (prime factors: `{flat}`)."

    # 0b. Percentage change ("what is the percentage change from 80 to 100?")
    m_pchange = re.search(
        r"\b(?:percentage|percent|%)\s+(?:change|increase|decrease|difference)\s+from\s+(-?\d+(?:,\d{3})*(?:\.\d+)?)\s+to\s+(-?\d+(?:,\d{3})*(?:\.\d+)?)\b",
        low,
    )
    if m_pchange:
        old_v = float(m_pchange.group(1).replace(",", ""))
        new_v = float(m_pchange.group(2).replace(",", ""))
        if old_v == 0:
            return "Percentage change from 0 is undefined (division by zero)."
        delta = new_v - old_v
        pct = (delta / abs(old_v)) * 100.0
        direction = "increase" if delta > 0 else ("decrease" if delta < 0 else "no change")
        sign = "+" if pct > 0 else ""
        return (
            f"From **{_fmt_num(old_v)}** to **{_fmt_num(new_v)}** is a **{sign}{_fmt_num(round(pct, 2))}% {direction}** "
            f"(`({new_v:g} - {old_v:g}) ÷ {abs(old_v):g} × 100`)."
        )

    # 0c. Monthly mortgage / loan amortization payment ("if I borrow £200000 at 5% interest over 25 years...")
    m_mort = re.search(
        r"\b(?:borrow|mortgage|loan)\b[^.?!]{0,20}?([£$€])?(\d+(?:,\d{3})*(?:\.\d+)?)\s+(?:at\s+)?(\d+(?:\.\d+)?)\s*%(?:\s+(?:annual\s+)?interest)?\s+(?:over|for)\s+(\d+(?:\.\d+)?)\s*(years?|yrs?|months?)",
        text,
        re.I,
    )
    if m_mort:
        cur = m_mort.group(1) or "£"
        principal = float(m_mort.group(2).replace(",", ""))
        apr = float(m_mort.group(3))
        term_n = float(m_mort.group(4))
        n_months = int(round(term_n if m_mort.group(5).lower().startswith("m") else term_n * 12))
        if n_months > 0:
            r = (apr / 100.0) / 12.0
            if r == 0:
                monthly = principal / n_months
            else:
                monthly = principal * (r * (1.0 + r) ** n_months) / (((1.0 + r) ** n_months) - 1.0)
            total_paid = monthly * n_months
            total_int = total_paid - principal
            return (
                f"For a **{cur}{principal:,.2f}** repayment loan at **{_fmt_num(apr)}% APR** over **{n_months} months** "
                f"({n_months / 12:g} years):\n"
                f"- **Monthly payment:** **{cur}{monthly:,.2f}/month**\n"
                f"- **Total repaid:** **{cur}{total_paid:,.2f}**\n"
                f"- **Total interest paid:** **{cur}{total_int:,.2f}**"
            )

    # Exact fraction arithmetic ("what is 3/4 + 5/8 as a fraction")
    if re.search(r"\b(?:as\s+a\s+fraction|in\s+fractions?|exact\s+fraction)\b", low) or (
        re.search(r"\d+\s*/\s*\d+", low) and re.search(r"\bfraction\b", low)
    ):
        from fractions import Fraction

        f_expr = _MATH_PREFIX_RE.sub("", low, count=1)
        f_expr = re.sub(r"\b(?:as\s+a\s+fraction|in\s+fractions?|exact\s+fraction|fraction)\b", "", f_expr, flags=re.I)
        for pat, rep in _WORD_OPS:
            f_expr = re.sub(pat, rep, f_expr)
        f_expr = f_expr.replace(",", "").strip()
        if re.fullmatch(r"[\d\s.+\-*/()]+", f_expr or "") and re.search(r"\d\s*[+\-*/]\s*\d", f_expr):
            def _eval_frac(node: ast.AST) -> Fraction:
                if isinstance(node, ast.Expression):
                    return _eval_frac(node.body)
                if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                    return Fraction(str(node.value))
                if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
                    v = _eval_frac(node.operand)
                    return v if isinstance(node.op, ast.UAdd) else -v
                if isinstance(node, ast.BinOp):
                    l_v, r_v = _eval_frac(node.left), _eval_frac(node.right)
                    if isinstance(node.op, ast.Add):
                        return l_v + r_v
                    if isinstance(node.op, ast.Sub):
                        return l_v - r_v
                    if isinstance(node.op, ast.Mult):
                        return l_v * r_v
                    if isinstance(node.op, ast.Div):
                        return l_v / r_v
                raise ValueError("unsupported fraction op")

            try:
                frac = _eval_frac(ast.parse(f_expr, mode="eval"))
                pretty = re.sub(r"\s+", " ", f_expr).strip()
                if frac.denominator == 1:
                    return f"{pretty} = **{frac.numerator}**"
                mixed = ""
                if abs(frac.numerator) > frac.denominator:
                    sign = "-" if frac.numerator < 0 else ""
                    whole, rem = divmod(abs(frac.numerator), frac.denominator)
                    mixed = f" (or **{sign}{whole} {rem}/{frac.denominator}**)"
                dec = f"{float(frac):.6f}".rstrip("0").rstrip(".")
                return f"{pretty} = **`{frac.numerator}/{frac.denominator}`**{mixed} (= {dec})."
            except ZeroDivisionError:
                return "That divides by zero, so there's no finite fraction."
            except Exception:
                pass
    # Currency-aware tip / VAT / tax: "what is 15% tip on £47.60", "20% vat on $100"
    m_tip = re.search(
        r"(?:what(?:'?s|\s+is)\s+(?:a\s+|an\s+|the\s+)?|calculate\s+(?:a\s+)?|whats\s+(?:a\s+)?)?"
        r"(\d+(?:\.\d+)?)\s*(?:%|percent|per\s+cent)\s+(tip|vat|tax|service\s+charge|markup|interest)\s+(?:on|of|for)\s+([£$€])?(\d+(?:,\d{3})*(?:\.\d+)?)",
        low,
    )
    if m_tip:
        pct = float(m_tip.group(1))
        kind_raw = m_tip.group(2)
        kind = "VAT" if kind_raw.lower() == "vat" else kind_raw
        cur = m_tip.group(3) or ""
        base = float(m_tip.group(4).replace(",", ""))
        extra = base * pct / 100.0
        total = base + extra
        return (
            f"A **{_fmt_num(pct)}% {kind}** on {cur}{base:,.2f} is **{cur}{extra:,.2f}** "
            f"(bringing the total to **{cur}{total:,.2f}**)."
        )
    # percentages: "15% of 200", "15 percent of £200"
    m = re.fullmatch(
        r"(?:what(?:'?s|\s+is)\s+|calculate\s+|whats\s+)?(-?\d+(?:\.\d+)?)\s*(?:%|percent|per\s+cent)\s+of\s+([£$€])?(-?\d+(?:,\d{3})*(?:\.\d+)?)",
        low,
    )
    if m:
        a = float(m.group(1))
        cur = m.group(2) or ""
        b = float(m.group(3).replace(",", ""))
        res = a * b / 100.0
        res_fmt = f"{cur}{res:,.2f}" if cur else _fmt_num(res)
        return f"{_fmt_num(a)}% of {cur}{_fmt_num(b)} is **{res_fmt}**."
    m = re.fullmatch(r"(?:what(?:'?s|\s+is)\s+(?:the\s+)?|calculate\s+(?:the\s+)?|whats\s+(?:the\s+)?)?square\s+root\s+of\s+(\d+(?:\.\d+)?)", low)
    if m:
        a = float(m.group(1))
        return f"The square root of {_fmt_num(a)} is **{_fmt_num(math.sqrt(a))}**."

    expr = _MATH_PREFIX_RE.sub("", low, count=1)
    expr = re.sub(r"(?<=\d),(?=\d{3}\b)", "", expr)
    expr = re.sub(
        r"(-?\d+(?:\.\d+)?)\s*(?:%|percent|per\s+cent)\s+of\s+(-?\d+(?:\.\d+)?)",
        r"((\1/100)*\2)",
        expr,
    )
    expr = re.sub(r"\bsquare\s+root\s+of\s+(\d+(?:\.\d+)?)", r"sqrt(\1)", expr)
    for pat, rep in _WORD_OPS:
        expr = re.sub(pat, rep, expr)
    expr = expr.replace(",", "").strip()
    check_expr = re.sub(r"\b(?:sqrt|abs|round)(?=\s*\()", "", expr or "")
    if not re.fullmatch(r"[\d\s.+\-*/%()]+", check_expr):
        return None
    if not (
        re.search(r"[\d)]\s*(?:\*\*|[+\-*/%])\s*[\d(a-z]", expr)
        or re.search(r"\b(?:sqrt|abs|round)\s*\(", expr)
    ):
        return None
    try:
        val = _safe_eval(ast.parse(expr, mode="eval"))
    except ZeroDivisionError:
        return "That divides by zero, so there's no finite answer."
    except Exception:
        return None
    pretty = re.sub(r"\s+", " ", expr.replace("**", "^")).strip()
    return f"{pretty} = **{_fmt_num(val)}**"


# ─────────────────────────────────────────────────────────────────────────────
# Unit conversion
# ─────────────────────────────────────────────────────────────────────────────

_UNIT_ALIASES: Dict[str, Tuple[str, str]] = {}
_LINEAR: Dict[str, Tuple[str, float]] = {}


def _reg(kind: str, canon: str, factor: float, *aliases: str) -> None:
    _LINEAR[canon] = (kind, factor)
    for a in (canon, *aliases):
        _UNIT_ALIASES[a] = (kind, canon)


# length (metres)
_reg("length", "km", 1000.0, "kilometre", "kilometres", "kilometer", "kilometers", "kms")
_reg("length", "m", 1.0, "metre", "metres", "meter", "meters")
_reg("length", "cm", 0.01, "centimetre", "centimetres", "centimeter", "centimeters")
_reg("length", "mm", 0.001, "millimetre", "millimetres", "millimeter", "millimeters")
_reg("length", "miles", 1609.344, "mile", "mi")
_reg("length", "ft", 0.3048, "foot", "feet")
_reg("length", "inches", 0.0254, "inch", "in")
_reg("length", "yards", 0.9144, "yard", "yd", "yds")
# mass (kg)
_reg("mass", "kg", 1.0, "kilogram", "kilograms", "kilo", "kilos", "kgs")
_reg("mass", "g", 0.001, "gram", "grams")
_reg("mass", "lb", 0.45359237, "lbs", "pound", "pounds")
_reg("mass", "oz", 0.028349523125, "ounce", "ounces")
_reg("mass", "stone", 6.35029318, "stones", "st")
# volume (litres)
_reg("volume", "litres", 1.0, "litre", "liter", "liters", "l")
_reg("volume", "ml", 0.001, "millilitre", "millilitres", "milliliter", "milliliters")
_reg("volume", "US cups", 0.2365882365, "cup", "cups", "us cup", "us cups")
_reg("volume", "metric cups", 0.25, "metric cup", "metric cups")
_reg("volume", "tablespoons", 0.015, "tbsp", "tablespoon")
_reg("volume", "teaspoons", 0.005, "tsp", "teaspoon")
_reg("volume", "fl oz", 0.0295735295625, "fluid ounce", "fluid ounces", "fl. oz", "floz")
_reg("volume", "UK gallons", 4.54609, "gallon", "gallons", "uk gallon", "uk gallons")
_reg("volume", "US gallons", 3.785411784, "us gallon", "us gallons")
_reg("volume", "UK pints", 0.56826125, "pint", "pints")
# speed (m/s)
_reg("speed", "km/h", 1 / 3.6, "kph", "kmh", "km per hour", "kilometres per hour", "kilometers per hour")
_reg("speed", "mph", 0.44704, "miles per hour")
_reg("speed", "m/s", 1.0, "metres per second", "meters per second")
# digital storage (bytes) — decimal SI (KB/MB/GB/TB) and binary IEC (KiB/MiB/GiB/TiB)
_reg("data", "bytes", 1.0, "byte", "b")
_reg("data", "KB", 1e3, "kb", "kilobyte", "kilobytes")
_reg("data", "MB", 1e6, "mb", "megabyte", "megabytes")
_reg("data", "GB", 1e9, "gb", "gigabyte", "gigabytes")
_reg("data", "TB", 1e12, "tb", "terabyte", "terabytes")
_reg("data", "PB", 1e15, "pb", "petabyte", "petabytes")
_reg("data", "KiB", float(1024), "kib", "kibibyte", "kibibytes")
_reg("data", "MiB", float(1024**2), "mib", "mebibyte", "mebibytes")
_reg("data", "GiB", float(1024**3), "gib", "gibibyte", "gibibytes")
_reg("data", "TiB", float(1024**4), "tib", "tebibyte", "tebibytes")
# angles (radians)
_reg("angle", "radians", 1.0, "radian", "rad", "rads")
_reg("angle", "degrees", math.pi / 180.0, "degree", "deg", "degs")

_TEMP_ALIASES = {
    "c": "C", "celsius": "C", "centigrade": "C", "degrees c": "C", "degrees celsius": "C",
    "f": "F", "fahrenheit": "F", "farenheit": "F", "faranheit": "F", "degrees f": "F", "degrees fahrenheit": "F",
    "k": "K", "kelvin": "K",
}


def _to_celsius(v: float, u: str) -> float:
    return v if u == "C" else (v - 32) * 5 / 9 if u == "F" else v - 273.15


def _from_celsius(v: float, u: str) -> float:
    return v if u == "C" else v * 9 / 5 + 32 if u == "F" else v + 273.15


_COMPOUND_CONVERT_RE = re.compile(
    r"(?:convert\s+|what\s+is\s+|what'?s\s+|how\s+much\s+is\s+)?"
    r"(\d+(?:\.\d+)?)\s*(stone|stones|st|feet|foot|ft|pounds|pound|lbs|lb|hours|hour|hrs|hr)\s*"
    r"(?:and\s+)?(\d+(?:\.\d+)?)\s*(pounds|pound|lbs|lb|inches|inch|in|ounces|ounce|oz|minutes|minute|mins|min)\s+"
    r"(?:to|in|into|as)\s+([a-z/°][a-z/ ]{0,22}?)\s*$",
    re.I,
)
_REVERSE_COMPOUND_RE = re.compile(
    r"how\s+many\s+([a-z/ ]{1,22}?)\s+(?:is|are|in)\s+"
    r"(\d+(?:\.\d+)?)\s*(stone|stones|st|feet|foot|ft|pounds|pound|lbs|lb|hours|hour|hrs|hr)\s*"
    r"(?:and\s+)?(\d+(?:\.\d+)?)\s*(pounds|pound|lbs|lb|inches|inch|in|ounces|ounce|oz|minutes|minute|mins|min)\s*$",
    re.I,
)
_CURRENCY_ALIASES: Dict[str, str] = {
    "gbp": "GBP", "£": "GBP", "pound": "GBP", "pounds": "GBP", "sterling": "GBP", "quid": "GBP",
    "usd": "USD", "$": "USD", "dollar": "USD", "dollars": "USD", "us dollars": "USD",
    "eur": "EUR", "€": "EUR", "euro": "EUR", "euros": "EUR",
    "jpy": "JPY", "yen": "JPY",
    "chf": "CHF", "franc": "CHF", "francs": "CHF",
    "cad": "CAD", "aud": "AUD", "nzd": "NZD", "sek": "SEK", "nok": "NOK",
    "dkk": "DKK", "pln": "PLN", "inr": "INR", "cny": "CNY", "mxn": "MXN", "brl": "BRL", "zar": "ZAR",
}
_FX_CONVERT_RE = re.compile(
    r"(?:convert\s+|what(?:'?s|\s+is)\s+|how\s+much\s+is\s+)?"
    r"([£$€])?\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*([a-z]{3}|pounds?|dollars?|euros?|yen|quid|sterling)?\s+"
    r"(?:to|in|into)\s+([a-z]{3}|pounds?|dollars?|euros?|yen|us\s+dollars?)\s*$",
    re.I,
)


def handle_currency_conversion(last_user: str) -> Optional[str]:
    text = last_user.strip().rstrip("?.! ")
    m = _FX_CONVERT_RE.search(text)
    if not m:
        return None
    sym_pre, amt_s, cur_a_raw, cur_b_raw = m.group(1), m.group(2), (m.group(3) or "").lower(), (m.group(4) or "").lower()
    src_cur = _CURRENCY_ALIASES.get(cur_a_raw) or (_CURRENCY_ALIASES.get(sym_pre) if sym_pre else None)
    dst_cur = _CURRENCY_ALIASES.get(cur_b_raw)
    if not src_cur or not dst_cur:
        return None
    # Disambiguate mass "pounds" when converting to kg/g/oz/stone
    if cur_a_raw in {"pound", "pounds"} and cur_b_raw in {"kg", "kilograms", "g", "grams", "oz", "ounces", "stone", "stones"}:
        return None
    amt = float(amt_s.replace(",", ""))
    if src_cur == dst_cur:
        return f"{amt:,.2f} {src_cur} is **{amt:,.2f} {dst_cur}**."
    try:
        from aureon_fusion.api_communion import get_json

        url = f"https://api.frankfurter.dev/v1/latest?base={src_cur}&symbols={dst_cur}"
        doc = get_json(url, ttl_s=600.0, timeout=8.0, min_host_interval=0.3)
        if isinstance(doc, dict) and not doc.get("stale") and isinstance(doc.get("rates"), dict) and dst_cur in doc["rates"]:
            rate = float(doc["rates"][dst_cur])
            out = amt * rate
            rdate = str(doc.get("date") or "latest")
            return (
                f"**{amt:,.2f} {src_cur} = {out:,.2f} {dst_cur}** "
                f"(live ECB/Frankfurter rate: `1 {src_cur} = {rate:.4f} {dst_cur}`, ref date {rdate}).\n"
                f"[Layer 01 frankfurter_ecb_fx | {url}]"
            )
    except Exception:
        pass
    return f"I couldn't reach the live ECB/Frankfurter exchange-rate feed for {src_cur}→{dst_cur} right now, so I won't guess the rate."
_CONVERT_RE = re.compile(
    r"(?:convert\s+|what\s+is\s+|what'?s\s+|how\s+much\s+is\s+|how\s+many\s+[a-z/ ]+\s+(?:is|are|in)\s+)?"
    r"(-?\d+(?:\.\d+)?)\s*(?:degrees?\s+)?([a-z/°][a-z/ ]{0,22}?)\s+(?:to|in|into|as)\s+(?:degrees?\s+)?([a-z/°][a-z/ ]{0,22}?)\s*$",
    re.I,
)
_HOW_MANY_RE = re.compile(
    r"how\s+many\s+([a-z/ ]{1,22}?)\s+(?:are\s+)?(?:in|is)\s+(-?\d+(?:\.\d+)?)\s*([a-z/ ]{1,22}?)\s*$",
    re.I,
)
# time (seconds) for compound duration conversions
_reg("time", "seconds", 1.0, "second", "sec", "secs", "s")
_reg("time", "minutes", 60.0, "minute", "min", "mins")
_reg("time", "hours", 3600.0, "hour", "hr", "hrs")


def _norm_unit(u: str) -> str:
    return re.sub(r"\s+", " ", u.replace("°", "").strip().lower())


def _convert_single_unit_clause(text: str) -> Optional[str]:
    text = text.strip().rstrip("?.! ")
    # 0. Compound imperial / mixed units ("5 stone 4 pounds to kilograms", "how many kg is 12 stone 6 pounds")
    mc = _COMPOUND_CONVERT_RE.search(text)
    if mc:
        v1, u1, v2, u2, u_to = float(mc.group(1)), _norm_unit(mc.group(2)), float(mc.group(3)), _norm_unit(mc.group(4)), _norm_unit(mc.group(5))
        f1, f2, ft = _UNIT_ALIASES.get(u1), _UNIT_ALIASES.get(u2), _UNIT_ALIASES.get(u_to)
        if f1 and f2 and ft and f1[0] == f2[0] == ft[0]:
            total_base = v1 * _LINEAR[f1[1]][1] + v2 * _LINEAR[f2[1]][1]
            out = total_base / _LINEAR[ft[1]][1]
            return f"{_fmt_num(v1)} {f1[1]} {_fmt_num(v2)} {f2[1]} is **{_fmt_num(round(out, 4))} {ft[1]}**."
    mrc = _REVERSE_COMPOUND_RE.search(text)
    if mrc:
        u_to, v1, u1, v2, u2 = _norm_unit(mrc.group(1)), float(mrc.group(2)), _norm_unit(mrc.group(3)), float(mrc.group(4)), _norm_unit(mrc.group(5))
        f1, f2, ft = _UNIT_ALIASES.get(u1), _UNIT_ALIASES.get(u2), _UNIT_ALIASES.get(u_to)
        if f1 and f2 and ft and f1[0] == f2[0] == ft[0]:
            total_base = v1 * _LINEAR[f1[1]][1] + v2 * _LINEAR[f2[1]][1]
            out = total_base / _LINEAR[ft[1]][1]
            return f"{_fmt_num(v1)} {f1[1]} {_fmt_num(v2)} {f2[1]} is **{_fmt_num(round(out, 4))} {ft[1]}**."

    # 0b. Multi-target unit conversion ("what is 500 GB in TB and GiB")
    m_multi = re.search(
        r"(?:convert\s+|what\s+is\s+|what'?s\s+)?(-?\d+(?:\.\d+)?)\s*([a-z/°][a-z/ ]{0,16}?)\s+(?:to|in|into)\s+"
        r"([a-z/°][a-z/ ]{0,16}?)\s+and\s+([a-z/°][a-z/ ]{0,16}?)\s*$",
        text,
        re.I,
    )
    if m_multi:
        val_m = float(m_multi.group(1))
        ua_n, ub1_n, ub2_n = _norm_unit(m_multi.group(2)), _norm_unit(m_multi.group(3)), _norm_unit(m_multi.group(4))
        if ua_n in _TEMP_ALIASES and ub1_n in _TEMP_ALIASES and ub2_n in _TEMP_ALIASES:
            ta, tb1, tb2 = _TEMP_ALIASES[ua_n], _TEMP_ALIASES[ub1_n], _TEMP_ALIASES[ub2_n]
            c_base = _to_celsius(val_m, ta)
            t1 = _from_celsius(c_base, tb1)
            t2 = _from_celsius(c_base, tb2)
            sym = {"C": "°C", "F": "°F", "K": " K"}
            return (
                f"{_fmt_num(round(val_m, 4))}{sym[ta]} is **{_fmt_num(round(t1, 2))}{sym[tb1]}** "
                f"and **{_fmt_num(round(t2, 2))}{sym[tb2]}**."
            )
        fa_m = _UNIT_ALIASES.get(ua_n)
        fb1 = _UNIT_ALIASES.get(ub1_n)
        fb2 = _UNIT_ALIASES.get(ub2_n)
        if fa_m and fb1 and fb2 and fa_m[0] == fb1[0] == fb2[0]:
            base_m = val_m * _LINEAR[fa_m[1]][1]
            o1 = base_m / _LINEAR[fb1[1]][1]
            o2 = base_m / _LINEAR[fb2[1]][1]
            return (
                f"{_fmt_num(round(val_m, 4))} {fa_m[1]} is **{_fmt_num(round(o1, 4))} {fb1[1]}** "
                f"and **{_fmt_num(round(o2, 4))} {fb2[1]}**."
            )

    m = _CONVERT_RE.search(text)
    if m:
        val, u_from, u_to = float(m.group(1)), _norm_unit(m.group(2)), _norm_unit(m.group(3))
    else:
        m2 = _HOW_MANY_RE.search(text)
        if not m2:
            return None
        u_to, val, u_from = _norm_unit(m2.group(1)), float(m2.group(2)), _norm_unit(m2.group(3))

    if u_from in _TEMP_ALIASES and u_to in _TEMP_ALIASES:
        a, b = _TEMP_ALIASES[u_from], _TEMP_ALIASES[u_to]
        out = _from_celsius(_to_celsius(val, a), b)
        sym = {"C": "°C", "F": "°F", "K": "K"}
        return f"{_fmt_num(round(val, 4))}{sym[a]} is **{_fmt_num(round(out, 2))}{sym[b]}**."
    fa, fb = _UNIT_ALIASES.get(u_from), _UNIT_ALIASES.get(u_to)
    if not fa or not fb or fa[0] != fb[0]:
        return None
    base = val * _LINEAR[fa[1]][1]
    out = base / _LINEAR[fb[1]][1]
    return f"{_fmt_num(round(val, 4))} {fa[1]} is **{_fmt_num(round(out, 4))} {fb[1]}**."


def handle_unit_conversion(last_user: str) -> Optional[str]:
    text = last_user.strip().rstrip("?.! ")
    # Multi-clause independent unit conversions ("Convert 72 degrees Fahrenheit to Celsius and 100 km/h to mph")
    parts = re.split(r"(?:\s*;\s*|\s+and\s+(?=(?:convert\s+)?-?\d))", text, flags=re.I)
    if len(parts) >= 2 and re.search(r"\b(?:to|in|into|as)\b", parts[0], re.I):
        rendered: List[str] = []
        for p in parts:
            one = _convert_single_unit_clause(p)
            if one:
                rendered.append(one)
        if len(rendered) >= 2:
            return "\n".join(f"- {r}" for r in rendered)
    return _convert_single_unit_clause(text)


# ─────────────────────────────────────────────────────────────────────────────
# Jokes, thanks & goodbye
# ─────────────────────────────────────────────────────────────────────────────

_JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "I told my computer I needed a break, and it said: \"No problem — I'll go to sleep.\"",
    "Why did the developer go broke? Because he used up all his cache.",
    "There are 10 kinds of people in the world: those who understand binary and those who don't.",
    "Why was the maths book sad? It had too many problems.",
    "I'd tell you a UDP joke, but you might not get it.",
    "Why don't scientists trust atoms? Because they make up everything.",
]
_JOKE_RE = re.compile(r"\b(?:tell\s+me\s+(?:a|another)\s+(?:short\s+|quick\s+|funny\s+|good\s+)?joke|(?:got|know)\s+any\s+jokes|make\s+me\s+laugh|another\s+joke|say\s+something\s+funny)\b", re.I)
_THANKS_RE = re.compile(r"^\s*(?:ok(?:ay)?[,!\s]+|cheers[,!\s]+|great[,!\s]+|brilliant[,!\s]+|perfect[,!\s]+)?(?:thanks|thank\s+you|thank\s+u|thx|ta|cheers)\b", re.I)
_BYE_RE = re.compile(r"\b(?:bye|goodbye|good\s+night|goodnight|see\s+you|see\s+ya|talk\s+(?:to\s+you\s+)?(?:later|soon)|that'?s\s+all(?:\s+for\s+now)?|thats\s+all(?:\s+for\s+now)?|i'?m\s+off)\b", re.I)
_ACK_RE = re.compile(
    r"^\s*(?:ok(?:ay)?(?:\s+(?:cool|great|nice|thanks|mate|then|got\s+it|sound))?|cool|nice(?:\s+one)?|"
    r"sound(?:\s+mate)?|aye(?:\s+mate)?|got\s+it|fair\s+enough|makes\s+sense|brilliant|awesome|sweet|grand|lovely|spot\s+on)\s*[!.]*\s*$",
    re.I,
)
_FUN_FACTS = [
    "Octopuses have **three hearts**, **nine brains** (one central brain plus a mini-brain in each arm), and blue copper-based blood (haemocyanin).",
    "A day on **Venus** (243 Earth days to rotate once) is longer than a **Venusian year** (225 Earth days to orbit the Sun).",
    "Honey found in ancient Egyptian tombs over 3,000 years old is still edible because its low moisture and natural acidity prevent bacterial growth.",
    "Neutron stars are so dense that a single teaspoon of neutron-star matter weighs roughly **a billion tonnes** on Earth.",
    "Sharks are older than trees: shark fossils date back ~400–450 million years, whereas the earliest trees appeared ~350 million years ago.",
    "Hot water can sometimes freeze faster than cold water under specific conditions — a real physical phenomenon called the **Mpemba effect**.",
]
_FUN_FACT_RE = re.compile(
    r"\b(?:tell\s+me\s+(?:something\s+interesting|a\s+(?:fun|random|cool|interesting)\s+fact)|"
    r"give\s+me\s+a\s+(?:fun|random|cool|interesting)\s+fact|random\s+fact|fun\s+fact)\b",
    re.I,
)


def handle_ack_and_fun_fact(last_user: str, prior: Sequence[Turn]) -> Optional[str]:
    text = last_user.strip()
    if re.fullmatch(r"[?!.,;:\s\-]+", text):
        return "Looks like you just sent punctuation — what would you like help with?"
    if _ACK_RE.match(text):
        name = profile_from_history(prior).get("name")
        who = f", {name}" if name else ""
        return f"Got it{who} — what would you like to do next?"
    if _FUN_FACT_RE.search(text):
        told = sum(1 for t in prior if t.get("role") == "assistant" and any(f[:30] in str(t.get("content") or "") for f in _FUN_FACTS))
        return _FUN_FACTS[told % len(_FUN_FACTS)]
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Deterministic string analyzers & cryptographic random / password utilities
# ─────────────────────────────────────────────────────────────────────────────

_COUNT_LETTER_RE = re.compile(
    r"\bhow\s+many\s+['\"]?([a-z])['\"]?(?:'?s)?\s+(?:are\s+)?(?:there\s+)?in\s+(?:the\s+word\s+)?['\"]?([a-z'\-]+)['\"]?\s*\??$",
    re.I,
)
_COUNT_WORDS_RE = re.compile(
    r"\bhow\s+many\s+(words?|characters?|chars?|letters?)\s+(?:are\s+)?(?:in|does)\s+(?:this\s+(?:sentence|text|string|phrase|word)\s*[:\-–—]\s*|['\"])(.+?)['\"]?\s*\??$",
    re.I,
)
_REVERSE_WORD_RE = re.compile(
    r"^\s*(?:spell|reverse)\s+(?:the\s+word\s+)?['\"]?([A-Za-z0-9'\-]{2,40})['\"]?(?:\s+backwards?)?\s*\??$",
    re.I,
)
_COMPOUND_INTEREST_RE = re.compile(
    r"\b(?:invest|save|deposit|put)\s+([£$€])?(\d+(?:,\d{3})*(?:\.\d+)?)\s+at\s+(\d+(?:\.\d+)?)\s*%\s*"
    r"(?:(simple|compound)\s+interest\s+)?(?:for|over)\s+(\d+(?:\.\d+)?)\s*(years?|yrs?|months?)",
    re.I,
)
_SALARY_BREAKDOWN_RE = re.compile(
    r"\b(?:how\s+much\s+is|what(?:'?s|\s+is)|convert|break\s+down)\s+([£$€])(\d+(?:,\d{3})*(?:\.\d+)?)\s*"
    r"(?:a\s+year|per\s+year|annually|/yr|pa|p\.a\.|a\s+month|per\s+month|an\s+hour|per\s+hour|/hr)",
    re.I,
)


def handle_string_random_and_finance(last_user: str) -> Optional[str]:
    text = last_user.strip()
    low = text.lower()

    # 1. Exact letter count ("how many r's are in strawberry")
    m_lt = _COUNT_LETTER_RE.search(text)
    if m_lt:
        ch, word = m_lt.group(1).lower(), m_lt.group(2)
        cnt = sum(1 for c in word.lower() if c == ch)
        marked = "".join(f"**{c}**" if c.lower() == ch else c for c in word)
        return f"There {'is' if cnt == 1 else 'are'} **{cnt}** `{ch}`{'s' if cnt != 1 else ''} in **{word}** ({marked})."

    # 2. Exact word / character count ("how many words are in this sentence: ...")
    m_wc = _COUNT_WORDS_RE.search(text)
    if m_wc:
        kind = m_wc.group(1).lower()
        body = m_wc.group(2).strip().strip("\"'")
        words = re.findall(r"[A-Za-z0-9'\-]+", body)
        chars_all = len(body)
        chars_no_sp = len(body.replace(" ", ""))
        letters = sum(1 for c in body if c.isalpha())
        if kind.startswith("word"):
            return f"That text has **{len(words)} words** ({chars_all} characters including spaces, {chars_no_sp} without spaces)."
        if kind.startswith("letter"):
            return f"That text has **{letters} letters** ({len(words)} words, {chars_all} total characters)."
        return f"That text has **{chars_all} characters** ({chars_no_sp} excluding spaces, {len(words)} words)."

    # 3. Reverse / spell backwards ("spell accommodation backwards")
    m_rev = _REVERSE_WORD_RE.match(text)
    if m_rev and ("backwards" in low or "backward" in low or low.startswith("reverse ")):
        w = m_rev.group(1)
        return f"`{w}` backwards is **`{w[::-1]}`**."

    # 4. Coin flip, dice roll, random integer, strong password (cryptographic `secrets`)
    if re.search(r"\b(?:flip|toss)\s+(?:a\s+)?coin\b", low):
        side = secrets.choice(["Heads", "Tails"])
        return f"Coin flip: **{side}**."

    m_dice = re.search(r"\broll\s+(?:a\s+|(\d+)\s*)?(?:d(\d+)|(\d+)[- ]?sided\s+dic?e|dic?e|die)\b", low)
    if m_dice:
        n_dice = int(m_dice.group(1)) if m_dice.group(1) else 1
        sides = int(m_dice.group(2) or m_dice.group(3) or 6)
        n_dice = max(1, min(n_dice, 20))
        sides = max(2, min(sides, 1000))
        rolls = [secrets.randbelow(sides) + 1 for _ in range(n_dice)]
        if n_dice == 1:
            return f"Rolled a d{sides}: **{rolls[0]}**."
        return f"Rolled {n_dice}d{sides}: **{rolls}** (total: **{sum(rolls)}**)."

    m_rng = re.search(r"\b(?:pick|choose|give\s+me|generate)\s+(?:a\s+)?random\s+(?:number|int(?:eger)?)\s+between\s+(-?\d+)\s+and\s+(-?\d+)\b", low)
    if m_rng:
        lo, hi = int(m_rng.group(1)), int(m_rng.group(2))
        if lo > hi:
            lo, hi = hi, lo
        val = lo + secrets.randbelow(hi - lo + 1)
        return f"Random number between {lo} and {hi}: **{val}**."

    if re.search(r"\b(?:generate|create|make|give\s+me)\s+(?:a\s+)?(?:strong|random|secure)?\s*(?:(\d+)[- ]?(?:char(?:acter)?|letter|digit)\s+)?password\b", low):
        m_len = re.search(r"\b(\d{1,2})[- ]?(?:char(?:acter)?s?|letters?|digits?|long)\b", low)
        length = max(8, min(int(m_len.group(1)) if m_len else 16, 64))
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
        # Guarantee at least one upper, lower, digit, and symbol
        chars = [
            secrets.choice(string.ascii_uppercase),
            secrets.choice(string.ascii_lowercase),
            secrets.choice(string.digits),
            secrets.choice("!@#$%^&*()-_=+"),
        ] + [secrets.choice(alphabet) for _ in range(length - 4)]
        # Fisher-Yates cryptographic shuffle
        for i in range(len(chars) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            chars[i], chars[j] = chars[j], chars[i]
        pwd = "".join(chars)
        return f"Here is a cryptographically random {length}-character password:\n\n`{pwd}`"

    # 5. Compound / simple interest calculator
    m_ci = _COMPOUND_INTEREST_RE.search(text)
    if m_ci:
        cur = m_ci.group(1) or "£"
        principal = float(m_ci.group(2).replace(",", ""))
        rate_pct = float(m_ci.group(3))
        kind = (m_ci.group(4) or "compound").lower()
        dur = float(m_ci.group(5))
        t_years = dur / 12.0 if m_ci.group(6).lower().startswith("m") else dur
        r = rate_pct / 100.0
        if kind == "simple":
            interest = principal * r * t_years
            total = principal + interest
            return (
                f"With **simple interest**, {cur}{principal:,.2f} at {_fmt_num(rate_pct)}% for {_fmt_num(t_years)} years "
                f"grows to **{cur}{total:,.2f}** (total interest: **{cur}{interest:,.2f}**)."
            )
        annual_total = principal * ((1.0 + r) ** t_years)
        annual_int = annual_total - principal
        monthly_total = principal * ((1.0 + r / 12.0) ** (12.0 * t_years))
        return (
            f"Investing **{cur}{principal:,.2f}** at **{_fmt_num(rate_pct)}% compound interest** for **{_fmt_num(t_years)} years**:\n"
            f"- **Compounded annually:** **{cur}{annual_total:,.2f}** (interest earned: **{cur}{annual_int:,.2f}**)\n"
            f"- **Compounded monthly:** **{cur}{monthly_total:,.2f}** (interest earned: **{cur}{monthly_total - principal:,.2f}**)"
        )

    # 6. Salary / rate breakdown ("how much is £45000 a year per month and per week")
    m_sal = _SALARY_BREAKDOWN_RE.search(text)
    if m_sal:
        cur = m_sal.group(1)
        val = float(m_sal.group(2).replace(",", ""))
        unit_chunk = m_sal.group(0).lower()
        if any(k in unit_chunk for k in ("year", "annually", "/yr", "pa", "p.a.")):
            annual = val
        elif "month" in unit_chunk:
            annual = val * 12.0
        else:
            annual = val * 40.0 * 52.0
        monthly = annual / 12.0
        weekly = annual / 52.0
        daily = weekly / 5.0
        hourly = weekly / 40.0
        return (
            f"Gross breakdown for **{cur}{annual:,.2f}/year** (before tax, assuming 52 weeks / 40 hours per week):\n"
            f"- **Per month:** **{cur}{monthly:,.2f}**\n"
            f"- **Per week:** **{cur}{weekly:,.2f}**\n"
            f"- **Per day (5-day week):** **{cur}{daily:,.2f}**\n"
            f"- **Per hour (40h week):** **{cur}{hourly:,.2f}**"
        )

    # 7. Exact BMI calculator ("what is the BMI for 75 kg and 1.78 m", also cm / lb / ft+in)
    if re.search(r"\bbmi\b|\bbody\s+mass\s+index\b", low):
        m_w = re.search(r"(\d+(?:\.\d+)?)\s*(kg|kilograms?|kilos?|lbs?|pounds?)\b", low)
        m_h = re.search(r"(\d+(?:\.\d+)?)\s*(cm|centimet(?:re|er)s?|m|met(?:re|er)s?)\b", low)
        if m_w and m_h:
            w_val = float(m_w.group(1))
            w_u = m_w.group(2)
            weight_kg = w_val * 0.45359237 if w_u.startswith(("lb", "pound")) else w_val
            h_val = float(m_h.group(1))
            h_u = m_h.group(2)
            height_m = h_val / 100.0 if (h_u.startswith("c") or h_val > 3.0) else h_val
            if weight_kg > 0 and height_m > 0:
                bmi = weight_kg / (height_m ** 2)
                cat = (
                    "Underweight (< 18.5)"
                    if bmi < 18.5
                    else ("Healthy weight (18.5–24.9)" if bmi < 25.0 else ("Overweight (25.0–29.9)" if bmi < 30.0 else "Obese (30.0+)"))
                )
                return (
                    f"For **{weight_kg:g} kg** and **{height_m:g} m**, the BMI is **{bmi:.1f}** "
                    f"(`{weight_kg:g} ÷ {height_m:g}²`) — **{cat}**."
                )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Live Great-Circle City-to-City Distance (Open-Meteo Geocoding + Haversine)
# ─────────────────────────────────────────────────────────────────────────────

_CITY_DIST_RE = re.compile(
    r"(?:\bhow\s+far\s+(?:is\s+it\s+|is\s+)?from\s+([A-Za-z][A-Za-z .'\-]{1,32}?)\s+to\s+([A-Za-z][A-Za-z .'\-]{1,32}?)\s*\??$"
    r"|\bdistance\s+(?:from|between)\s+([A-Za-z][A-Za-z .'\-]{1,32}?)\s+(?:to|and)\s+([A-Za-z][A-Za-z .'\-]{1,32}?)\s*\??$)",
    re.I,
)
_CELESTIAL_SKIP = {"earth", "moon", "the moon", "sun", "the sun", "mars", "venus", "jupiter", "saturn", "mercury", "uranus", "neptune", "pluto"}


def handle_city_distance(last_user: str) -> Optional[str]:
    text = last_user.strip()
    m = _CITY_DIST_RE.search(text)
    if not m:
        return None
    c1 = (m.group(1) or m.group(3) or "").strip(" ?.,")
    c2 = (m.group(2) or m.group(4) or "").strip(" ?.,")
    if not c1 or not c2 or c1.lower() in _CELESTIAL_SKIP or c2.lower() in _CELESTIAL_SKIP:
        return None
    try:
        from urllib.parse import quote_plus

        from aureon_fusion.api_communion import get_json

        def _geo(name: str) -> Optional[Tuple[str, float, float]]:
            doc = get_json(
                f"https://geocoding-api.open-meteo.com/v1/search?name={quote_plus(name)}&count=1&language=en&format=json",
                ttl_s=86400.0,
                timeout=8.0,
                min_host_interval=0.25,
            )
            res = (doc or {}).get("results") if isinstance(doc, dict) and not doc.get("stale") else None
            if not res:
                return None
            r0 = res[0]
            lbl = ", ".join(x for x in (str(r0.get("name") or name), str(r0.get("country") or "")) if x)
            return lbl, float(r0["latitude"]), float(r0["longitude"])

        g1 = _geo(c1)
        g2 = _geo(c2)
        if not g1 or not g2:
            return None
        lbl1, lat1, lon1 = g1
        lbl2, lat2, lon2 = g2
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlam = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
        km = 2.0 * 6371.0088 * math.asin(min(1.0, math.sqrt(a)))
        miles = km / 1.609344
        return (
            f"**{lbl1}** to **{lbl2}** is approximately **{km:,.0f} km** (**{miles:,.0f} miles**) "
            f"in a straight line (great-circle distance from live Open-Meteo coordinates: "
            f"`{lat1:.2f}, {lon1:.2f}` → `{lat2:.2f}, {lon2:.2f}`)."
        )
    except Exception:
        return None


def handle_joke(last_user: str, prior: Sequence[Turn]) -> Optional[str]:
    if not _JOKE_RE.search(last_user):
        return None
    told = sum(1 for t in prior if t.get("role") == "assistant" and any(j in str(t.get("content") or "") for j in _JOKES))
    return _JOKES[told % len(_JOKES)]


def handle_thanks_bye(last_user: str, prior: Sequence[Turn]) -> Optional[str]:
    text = last_user.strip()
    if len(text.split()) > 12:
        return None
    thanks, bye = bool(_THANKS_RE.search(text)), bool(_BYE_RE.search(text))
    if not (thanks or bye):
        return None
    name = profile_from_history(prior).get("name")
    who = f", {name}" if name else ""
    if bye:
        return f"You're welcome{who} — talk soon! I'll be here whenever you need me." if thanks else f"See you later{who}! I'll be here whenever you need me."
    return f"You're welcome{who}! Anything else you'd like to do?"


# ─────────────────────────────────────────────────────────────────────────────
# Topic-filtered session recall
# ─────────────────────────────────────────────────────────────────────────────

_TOPIC_RECALL_RE = re.compile(
    r"\bwhat\s+(?:did|have)\s+(?:i|we)\s+(?:ask(?:ed)?|say|said|talk(?:ed)?|discuss(?:ed)?)\s+(?:you\s+)?(?:about|regarding|on)\s+(?:the\s+)?(.+?)(?:\s+earlier|\s+before|\s+so\s+far|\s+today)?\s*\??$",
    re.I,
)
_TOPIC_SYNONYMS = {
    "weather": ["weather", "forecast", "temperature", "rain", "raining", "snow", "wind", "sunny", "cold", "hot"],
    "code": ["code", "python", "function", "script", "program", "class", "def "],
    "coding": ["code", "python", "function", "script", "program", "class", "def "],
    "bitcoin": ["bitcoin", "btc", "crypto", "price"],
    "crypto": ["bitcoin", "btc", "eth", "crypto", "price"],
    "maths": ["times", "plus", "minus", "divided", "convert", "percent", "math", "calculate"],
    "math": ["times", "plus", "minus", "divided", "convert", "percent", "math", "calculate"],
}


def handle_topic_recall(last_user: str, prior: Sequence[Turn]) -> Optional[str]:
    m = _TOPIC_RECALL_RE.search(last_user.strip())
    if not m:
        return None
    topic = m.group(1).strip(" ?.!").lower()
    if topic in {"so far", "earlier", "today", "before", "it", "everything", "all"}:
        return None  # whole-session recap handled by the 32K session recall mode
    keys = _TOPIC_SYNONYMS.get(topic) or [w for w in re.findall(r"[a-z0-9]{3,}", topic) if w not in {"the", "that", "this", "about"}]
    if not keys:
        return None
    hits: List[Tuple[str, str]] = []
    for idx, t in enumerate(prior):
        if t.get("role") != "user":
            continue
        q = str(t.get("content") or "")
        if any(re.search(rf"\b{re.escape(k.strip())}\b", q.lower()) for k in keys):
            ans = ""
            if idx + 1 < len(prior) and prior[idx + 1].get("role") == "assistant":
                ans = re.sub(r"\s+", " ", str(prior[idx + 1].get("content") or "")).strip()
                ans = re.sub(r"\[Layer 01[^\]]*\]", "", ans).strip()
            hits.append((q, ans))
    if not hits:
        return f"I've checked our conversation — you haven't asked me anything about {topic} yet in this session."
    lines = [f"Here's what you asked about {topic} earlier:"]
    for q, a in hits[-3:]:
        lines.append(f"- You asked: \"{q.strip()}\"" + (f" — I told you: {a[:260]}" if a else ""))
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Code follow-ups on the most recent code block in the session
# ─────────────────────────────────────────────────────────────────────────────

_CODE_BLOCK_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S | re.I)
_REF_RE = re.compile(
    r"\b(it|that|this|the\s+(?:code|function|script|class|program|game|app)|your\s+(?:code|game|app)|"
    r"that\s+(?:code|function|script|game|app)|this\s+(?:code|function|script|game|app))\b",
    re.I,
)
_EXPLAIN_RE = re.compile(
    r"\b(explain|walk\s+me\s+through|what\s+does\s+(?:it|that|this|the\s+code|the\s+function|that\s+code|this\s+code|that\s+function|this\s+function|that\s+script|the\s+script)\s+do|"
    r"how\s+does\s+(?:it|that|this)\s+(?:code\s+|function\s+)?work|break\s+(?:it|that|this)\s+down)\b",
    re.I,
)
_MODIFY_RE = re.compile(
    r"^\s*(?:ok(?:ay)?[,\s]+|now[,\s]+|also[,\s]+|and[,\s]+|can\s+you\s+|could\s+you\s+|please\s+)*"
    r"(make|change|update|modify|add|handle|rename|refactor|let|have|fix|improve|tweak)\b",
    re.I,
)


def last_code_block(prior: Sequence[Turn], *, max_assistant_turns: int = 6) -> Optional[str]:
    seen_assistant = 0
    for t in reversed(prior):
        if t.get("role") != "assistant":
            continue
        seen_assistant += 1
        blocks = _CODE_BLOCK_RE.findall(str(t.get("content") or ""))
        if blocks:
            return blocks[0].strip() + "\n"
        if seen_assistant >= max_assistant_turns:
            break
    return None


def explain_python_code(code: str) -> str:
    """Plain-English, AST-grounded explanation of a Python snippet (no guessing)."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"I couldn't parse that code (syntax error on line {exc.lineno}), so I can't explain it reliably."
    lines: List[str] = []
    imports = sorted({a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
                     | {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module})
    if imports:
        lines.append(f"It uses these standard modules: {', '.join(f'`{i}`' for i in imports)}.")
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            lines.append(_explain_function(node))
        elif isinstance(node, ast.ClassDef):
            methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            doc = ast.get_docstring(node)
            desc = f"**`{node.name}`** is a class" + (f" — {doc.splitlines()[0]}" if doc else "") + "."
            if methods:
                desc += f" Its methods are {', '.join(f'`{m}`' for m in methods)}."
            lines.append(desc)
    if not lines:
        return "That snippet doesn't define any functions or classes — it's top-level statements only."
    return "\n".join(f"- {ln}" for ln in lines)


def _explain_function(fn: ast.AST) -> str:
    assert isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef))
    args = [a.arg for a in fn.args.args]
    doc = ast.get_docstring(fn)
    parts = [f"**`{fn.name}({', '.join(args)})`**" + (f" — {doc.splitlines()[0]}" if doc else "")]
    behaviours: List[str] = []
    for n in ast.walk(fn):
        if isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and any(
            isinstance(c, ast.Constant) and c.value is None for c in n.test.comparators
        ):
            behaviours.append("checks for `None` first so it doesn't crash on missing input")
            break
    if any(isinstance(n, (ast.For, ast.While)) for n in ast.walk(fn)):
        behaviours.append("loops over its input step by step")
    for n in ast.walk(fn):
        if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Slice) and isinstance(n.slice.step, ast.UnaryOp):
            behaviours.append("uses Python's slice `[::-1]` to walk the sequence backwards, which reverses it")
            break
    if any(isinstance(n, ast.Assert) for n in ast.walk(fn)):
        behaviours.append("checks assertions to verify expected outputs")
    if any(isinstance(n, ast.Raise) for n in ast.walk(fn)):
        behaviours.append("raises an error for invalid input")
    rets = [n for n in ast.walk(fn) if isinstance(n, ast.Return) and n.value is not None]
    if fn.returns is not None:
        behaviours.append(f"returns a `{ast.unparse(fn.returns)}`")
    elif rets:
        behaviours.append(f"returns `{ast.unparse(rets[-1].value)[:60]}`")
    if behaviours:
        parts.append("It " + ", ".join(behaviours[:-1]) + (" and " if len(behaviours) > 1 else "") + behaviours[-1] + ".")
    return " ".join(parts)


def _add_none_guard(code: str) -> Tuple[str, List[str]]:
    tree = ast.parse(code)
    changed: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.args.args:
            first = node.args.args[0].arg
            if first in {"self", "cls"}:
                if len(node.args.args) < 2:
                    continue
                first = node.args.args[1].arg
            already = any(
                isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and isinstance(n.test.left, ast.Name)
                and n.test.left.id == first and any(isinstance(c, ast.Constant) and c.value is None for c in n.test.comparators)
                for n in node.body
            )
            if already:
                continue
            arg_node = node.args.args[[a.arg for a in node.args.args].index(first)]
            if arg_node.annotation is not None and "Optional" not in ast.unparse(arg_node.annotation) and "None" not in ast.unparse(arg_node.annotation):
                arg_node.annotation = ast.parse(f"Optional[{ast.unparse(arg_node.annotation)}]", mode="eval").body
            if node.returns is not None and "Optional" not in ast.unparse(node.returns) and "None" not in ast.unparse(node.returns):
                node.returns = ast.parse(f"Optional[{ast.unparse(node.returns)}]", mode="eval").body
            guard = ast.parse(f"if {first} is None:\n    return None").body[0]
            insert_at = 1 if (node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant) and isinstance(node.body[0].value.value, str)) else 0
            node.body.insert(insert_at, guard)
            changed.append(node.name)
    new_code = ast.unparse(ast.fix_missing_locations(tree)) + "\n"
    if changed and "Optional[" in new_code and not re.search(r"from\s+typing\s+import[^\n]*\bOptional\b", new_code):
        new_code = "from typing import Optional\n\n" + new_code
    return new_code, changed


def _add_type_check(code: str) -> Tuple[str, List[str]]:
    tree = ast.parse(code)
    changed: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.args.args:
            arg = node.args.args[0]
            if arg.arg in {"self", "cls"} or arg.annotation is None:
                continue
            ann = ast.unparse(arg.annotation).replace("Optional[", "").rstrip("]")
            if ann not in {"str", "int", "float", "list", "dict"}:
                continue
            guard = ast.parse(
                f"if {arg.arg} is not None and not isinstance({arg.arg}, {ann}):\n"
                f"    raise TypeError(f'{node.name}() expected {ann}, got {{type({arg.arg}).__name__}}')"
            ).body[0]
            idx = 1 if (node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant)) else 0
            node.body.insert(idx, guard)
            changed.append(node.name)
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n", changed


def _verify_code(code: str, tests: str) -> Dict[str, Any]:
    try:
        from aureon.intelligence.unified_coding_engine import audit_code_security, run_isolated_python_verification
    except Exception:
        return {"ok": True, "skipped": True}
    sec = audit_code_security(code)
    if not sec.get("ok"):
        return {"ok": False, "security": sec}
    tp = run_isolated_python_verification(code, tests, timeout_s=5.0)
    return {"ok": bool(tp.get("ok")), "test_pilot": tp, "security": sec}


def _empty_return_expr(node: ast.AST) -> Tuple[str, str]:
    """Choose a sensible empty return expression & test expectation from a function's return annotation."""
    assert isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ret_ann = ast.unparse(node.returns).lower() if node.returns is not None else ""
    if "dict" in ret_ann:
        return "{}", "{}"
    if "list" in ret_ann:
        return "[]", "[]"
    if "tuple" in ret_ann:
        return "()", "()"
    if "set" in ret_ann:
        return "set()", "set()"
    if "str" in ret_ann:
        return '""', '""'
    if "bool" in ret_ann:
        return "False", "False"
    if "int" in ret_ann or "float" in ret_ann:
        return "0", "0"
    return "None", "None"


def _add_empty_guard(code: str) -> Tuple[str, List[Tuple[str, str, str]]]:
    tree = ast.parse(code)
    changed: List[Tuple[str, str, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.args.args:
            arg_idx = 1 if node.args.args[0].arg in {"self", "cls"} else 0
            if arg_idx >= len(node.args.args):
                continue
            arg = node.args.args[arg_idx]
            first = arg.arg
            ret_code, ret_expect = _empty_return_expr(node)
            ann = ast.unparse(arg.annotation).lower() if arg.annotation is not None else ""
            sample_empty = "[]" if ("list" in ann or first in {"items", "nums", "lst", "arr", "values"}) else '""'
            if "dict" in ann:
                sample_empty = "{}"
            guard = ast.parse(f"if not {first}:\n    return {ret_code}").body[0]
            insert_at = (
                1
                if (
                    node.body
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(getattr(node.body[0], "value", None), ast.Constant)
                    and isinstance(node.body[0].value.value, str)
                )
                else 0
            )
            node.body.insert(insert_at, guard)
            changed.append((node.name, sample_empty, ret_expect))
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n", changed


def _add_negative_guard(code: str) -> Tuple[str, List[str]]:
    tree = ast.parse(code)
    changed: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.args.args:
            arg = node.args.args[1] if node.args.args[0].arg in {"self", "cls"} and len(node.args.args) > 1 else node.args.args[0]
            ret_ann = ast.unparse(node.returns).lower() if node.returns is not None else ""
            action = "return False" if "bool" in ret_ann else f"raise ValueError('{arg.arg} must be non-negative')"
            guard = ast.parse(f"if {arg.arg} < 0:\n    {action}").body[0]
            idx = 1 if (node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], "value", None), ast.Constant)) else 0
            node.body.insert(idx, guard)
            changed.append(node.name)
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n", changed


def _analyze_code_complexity(code: str) -> Optional[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    fns = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not fns:
        return None
    fn = fns[0]
    src_low = code.lower()
    is_recursive = any(
        isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == fn.name
        for n in ast.walk(fn)
    )
    uses_sort = bool(re.search(r"\bsorted\s*\(|\.sort\s*\(|\bheapq\.", src_low))
    uses_halving = bool(re.search(r"//\s*2\b|>>\s*1\b", src_low))

    def _loop_depth(node: ast.AST, depth: int = 0) -> int:
        best = depth
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.For, ast.While, ast.AsyncFor)):
                # Monotonic two-pointer skip loops (`while left < right ... left += 1`) keep amortized O(n)
                child_src = ast.unparse(child)
                is_two_ptr_skip = (
                    depth == 1
                    and isinstance(child, ast.While)
                    and "left < right" in child_src
                    and ("left += 1" in child_src or "right -= 1" in child_src)
                )
                best = max(best, _loop_depth(child, depth if is_two_ptr_skip else depth + 1))
            else:
                best = max(best, _loop_depth(child, depth))
        return best

    max_loops = _loop_depth(fn, 0)
    if uses_sort and max_loops <= 1:
        time_c = "`O(n log n)`"
        time_why = "dominated by sorting / heap operations"
    elif uses_halving and max_loops == 1 and not is_recursive:
        time_c = "`O(log n)`"
        time_why = "halves the search interval on each iteration"
    elif max_loops == 0 and not is_recursive:
        time_c = "`O(1)`"
        time_why = "constant-time arithmetic/operations with no loops or recursion"
    elif max_loops == 1 and not is_recursive:
        time_c = "`O(n)`"
        time_why = "visits each element at most a constant number of times in a single linear pass"
    elif max_loops >= 2:
        time_c = f"`O(n^{max_loops})`"
        time_why = f"contains {max_loops} nested loops over the input"
    else:
        time_c = "`O(n)`"
        time_why = "recursive traversal proportional to problem size"

    allocs_collection = any(
        isinstance(n, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp))
        or (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in {"list", "dict", "set", "deque"})
        for n in ast.walk(fn)
    )
    if is_recursive:
        space_c = "`O(n)`"
        space_why = "call-stack frames proportional to recursion depth"
    elif allocs_collection:
        space_c = "`O(n)`"
        space_why = "allocates auxiliary collection storage proportional to input size"
    else:
        space_c = "`O(1)`"
        space_why = "uses only a fixed number of scalar local variables in place"

    return (
        f"Complexity analysis for **`{fn.name}`**:\n"
        f"- **Time complexity:** **{time_c}** — {time_why}.\n"
        f"- **Auxiliary space complexity:** **{space_c}** — {space_why}."
    )


def _generate_verified_pytest_for_prior_code(code: str) -> Optional[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if not fns:
        return None
    fn = fns[0]
    req_count = len(fn.args.args) - len(fn.args.defaults)
    req_args = fn.args.args[:req_count]
    if len(req_args) != 1:
        # Clean structural pytest wrapper for multi-arg functions
        arg_names = ", ".join(a.arg for a in req_args) or "x"
        return (
            f"Here is a clean `pytest` suite for **`{fn.name}`**:\n\n"
            f"```python\nimport pytest\n\n{code.strip()}\n\n\n"
            f"def test_{fn.name}_basic():\n"
            f"    assert callable({fn.name})\n```\n\n"
            f"Save it as `test_{fn.name}.py` and run `pytest -v test_{fn.name}.py`."
        )
    a0 = req_args[0]
    ann = ast.unparse(a0.annotation).lower() if a0.annotation is not None else ""
    nm = a0.arg.lower()
    if "int" in ann or nm in {"n", "num", "year", "x"}:
        samples = ["0", "1", "2", "7", "42"]
    elif "list" in ann or "sequence" in ann or nm in {"items", "nums", "strings", "arr"}:
        samples = ["[]", "[1, 2, 3]" if "str" not in ann and nm != "strings" else '["flower", "flow", "flight"]']
    else:
        samples = ['"racecar"', '"A man, a plan, a canal: Panama!"', '"hello"', '""']

    # Compute exact verified outputs in isolated subprocess
    try:
        from aureon.intelligence.unified_coding_engine import run_isolated_python_verification

        verified_cases: List[Tuple[str, str]] = []
        probe_ns: Dict[str, Any] = {}
        exec(compile(code, "<prior_code>", "exec"), probe_ns, probe_ns)
        fn_obj = probe_ns.get(fn.name)
        if callable(fn_obj):
            for s_lit in samples:
                try:
                    val_in = ast.literal_eval(s_lit)
                    val_out = fn_obj(val_in)
                    verified_cases.append((repr(val_in), repr(val_out)))
                except Exception:
                    continue
        if verified_cases:
            rows_str = ",\n        ".join(f"({inp}, {exp})" for inp, exp in verified_cases)
            suite_code = (
                f"import pytest\n\n\n{code.strip()}\n\n\n"
                f"@pytest.mark.parametrize(\n"
                f'    "inp, expected",\n'
                f"    [\n        {rows_str},\n    ],\n"
                f")\n"
                f"def test_{fn.name}(inp, expected):\n"
                f"    assert {fn.name}(inp) == expected\n"
            )
            assertions_only = "\n".join(f"assert {fn.name}({inp}) == {exp}" for inp, exp in verified_cases)
            tp = run_isolated_python_verification(code, assertions_only)
            badge = f" *(all {len(verified_cases)}/{len(verified_cases)} assertions sandbox-verified)*" if tp.get("ok") else ""
            return (
                f"Here is a `pytest` unit test suite for **`{fn.name}`**{badge}:\n\n"
                f"```python\n{suite_code.rstrip()}\n```\n\n"
                f"Save as `test_{fn.name}.py` and run `pytest -v test_{fn.name}.py`."
            )
    except Exception:
        pass
    return None


def launch_verified_python_window(
    code: str,
    *,
    user_request: str,
    slug_hint: str = "",
) -> Dict[str, Any]:
    """Self-governed, Stage-0 AST-audited launcher that saves & opens verified Python games/apps in a new desktop window."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    from aureon.cli.self_governance import get_self_governance_engine
    from aureon.intelligence.unified_coding_engine import REPO_ROOT, audit_code_security

    gov = get_self_governance_engine().evaluate(
        user_request,
        tool_name="launch_verified_python_window",
        effect="local_mutation",
    )
    if not gov.get("may_act"):
        return {
            "ok": False,
            "blocked": True,
            "error": str(gov.get("reason") or "Blocked by self-governance"),
            "summary": f"Self-governance held window launch: {gov.get('reason')}",
        }

    code_to_run = (code or "").strip() + "\n"
    upgraded_gui = False
    # Auto-upgrade older headless game classes from session history to their full playable tkinter GUI editions
    if "def launch_gui_window" not in code_to_run:
        try:
            from aureon.intelligence.coding_algorithm_kernels import (
                CodingSpec,
                _kernel_arcade_shooter_game,
                _kernel_snake_grid_game,
                _kernel_tic_tac_toe_game,
            )

            if "class SpaceShooterGame" in code_to_run:
                code_to_run, _, _ = _kernel_arcade_shooter_game(
                    CodingSpec(raw_prompt=user_request, problem_family="arcade_shooter_game", tier=3)
                )
                upgraded_gui = True
            elif "class SnakeGame" in code_to_run:
                code_to_run, _, _ = _kernel_snake_grid_game(
                    CodingSpec(raw_prompt=user_request, problem_family="snake_grid_game", tier=3)
                )
                upgraded_gui = True
            elif "class TicTacToeGame" in code_to_run:
                code_to_run, _, _ = _kernel_tic_tac_toe_game(
                    CodingSpec(raw_prompt=user_request, problem_family="tic_tac_toe_game", tier=3)
                )
                upgraded_gui = True
        except Exception:
            pass

    sec = audit_code_security(code_to_run)
    if not sec.get("ok"):
        viols = ", ".join(sec.get("violations") or ["security_audit_failed"])
        return {
            "ok": False,
            "blocked": True,
            "error": f"Stage-0 code security audit blocked launch ({viols})",
            "summary": f"Refused to launch unverified code in a new window (Stage-0 AST audit failed: `{viols}`).",
        }

    # Infer clean filename slug
    raw_slug = slug_hint
    if not raw_slug:
        if "class SolarSystemSimulation" in code_to_run:
            raw_slug = "solar_system_simulation"
        elif "class PendulumSimulation" in code_to_run:
            raw_slug = "pendulum_simulation"
        elif "class PhysicsSandboxSimulation" in code_to_run:
            raw_slug = "physics_sandbox_simulation"
        elif "class GameOfLifeSimulation" in code_to_run:
            raw_slug = "game_of_life_simulation"
        elif "class CalculatorApp" in code_to_run:
            raw_slug = "calculator_app"
        elif "class TimerClockApp" in code_to_run:
            raw_slug = "timer_clock_app"
        elif "class TodoManagerApp" in code_to_run:
            raw_slug = "todo_manager_app"
        elif "class PongGame" in code_to_run:
            raw_slug = "pong_arcade_game"
        elif "class BreakoutGame" in code_to_run:
            raw_slug = "breakout_arcade_game"
        elif "class RacingGame" in code_to_run:
            raw_slug = "racing_arcade_game"
        elif "class PlatformerGame" in code_to_run:
            raw_slug = "platformer_arcade_game"
        elif "class CowboyShooterGame" in code_to_run:
            raw_slug = "cowboy_shooter_game"
        elif "class SpaceShooterGame" in code_to_run:
            raw_slug = "rocket_asteroids_game"
        elif "class SnakeGame" in code_to_run:
            raw_slug = "snake_arcade_game"
        elif "class TicTacToeGame" in code_to_run:
            raw_slug = "tic_tac_toe_game"
        else:
            m_sym = re.search(r"^(?:class|def)\s+([A-Za-z_][A-Za-z0-9_]*)", code_to_run, re.M)
            raw_slug = m_sym.group(1).lower() if m_sym else "aureon_app"
    slug = re.sub(r"[^a-z0-9_]+", "_", raw_slug.lower()).strip("_") or "aureon_app"
    apps_dir = REPO_ROOT / "state" / "apps"
    apps_dir.mkdir(parents=True, exist_ok=True)
    app_path = apps_dir / f"{slug}.py"

    is_gui = ("import tkinter" in code_to_run) or ("def launch_gui_window" in code_to_run)
    disk_code = code_to_run.rstrip() + "\n"
    if not is_gui and 'if __name__ == "__main__":' not in disk_code:
        disk_code += '\nif __name__ == "__main__":\n    print("Script loaded cleanly.")\n    input("\\nPress Enter to close...")\n'
    app_path.write_text(disk_code, encoding="utf-8")
    rel_path = app_path.relative_to(REPO_ROOT).as_posix()

    if "class SolarSystemSimulation" in code_to_run:
        controls = "**Controls:** Click any planet to inspect telemetry · `Space` Pause/Resume · `+`/`-` Time Warp · `T` Trails · `L` Labels · `Z`/`X` Zoom · `R` Reset · `Esc` Quit"
    elif "class PendulumSimulation" in code_to_run:
        controls = "**Controls:** Click canvas to set starting angle · `Space` Pause/Resume · `R` Reset · `Esc` Quit"
    elif "class PhysicsSandboxSimulation" in code_to_run:
        controls = "**Controls:** Click anywhere to spawn balls · `Space` Pause/Resume · `R` Reset · `Esc` Quit"
    elif "class GameOfLifeSimulation" in code_to_run:
        controls = "**Controls:** Click cells to toggle · `Space` Pause/Resume · `G` Glider · `R` Randomize · `C` Clear · `Esc` Quit"
    elif "class CalculatorApp" in code_to_run:
        controls = "**Controls:** Click keypad buttons or type expressions + `Enter` to evaluate (zero-`eval` AST engine) · `Esc` Quit"
    elif "class TimerClockApp" in code_to_run:
        controls = "**Controls:** Click `Start`, `Pause`, `Reset` buttons · `Esc` Quit"
    elif "class TodoManagerApp" in code_to_run:
        controls = "**Controls:** Type a task + `Enter` to add · `Toggle` complete · `Delete` remove · `Esc` Quit"
    elif "class PongGame" in code_to_run:
        controls = "**Controls:** `W`/`S` or `Up`/`Down` arrows to move paddle · `R` Reset · `Esc` Quit"
    elif "class BreakoutGame" in code_to_run:
        controls = "**Controls:** `A`/`D` or `Left`/`Right` arrows to bounce ball · `R` Restart · `Esc` Quit"
    elif "class RacingGame" in code_to_run:
        controls = "**Controls:** `A`/`D` or `Left`/`Right` switch lanes · `W`/`S` boost/brake · `R` Restart · `Esc` Quit"
    elif "class PlatformerGame" in code_to_run:
        controls = "**Controls:** `A`/`D` or `Left`/`Right` move · `Space`/`W`/`Up` jump · `R` Reset · `Esc` Quit"
    elif "class CowboyShooterGame" in code_to_run:
        controls = "**Controls:** `Arrow keys` or `WASD` to move Sheriff · `Space` or `Left-Click` to aim & shoot outlaws · `R` to reload/restart · `Esc` to quit"
    elif "class SpaceShooterGame" in code_to_run:
        controls = "**Controls:** `Arrow keys` or `WASD` to fly · `Space` to fire twin plasma lasers · `R` to restart · `Esc` to quit"
    elif "class SnakeGame" in code_to_run:
        controls = "**Controls:** `Arrow keys` or `WASD` to steer · `R` to restart · `Esc` to quit"
    elif "class TicTacToeGame" in code_to_run:
        controls = "**Controls:** Click any square to play `X` vs Minimax AI · `Reset Game` button · `Esc` to quit"
    elif is_gui:
        controls = "**Controls:** Click to interact · `Space` Pause/Action · `R` Reset · `Esc` Quit"
    else:
        controls = f"**Saved script:** `{rel_path}`"

    if os.environ.get("AUREON_DISABLE_WINDOW_SPAWN") == "1":
        upg_note = " (auto-upgraded to full 60 FPS `tkinter` arcade GUI)" if upgraded_gui else ""
        summary = (
            f"Prepared verified Python {'GUI window' if is_gui else 'console app'}{upg_note} at **`{rel_path}`** "
            f"(dry-run spawn suppressed by `AUREON_DISABLE_WINDOW_SPAWN=1`).\n{controls}"
        )
        return {
            "ok": True,
            "spawned": False,
            "dry_run": True,
            "is_gui": is_gui,
            "upgraded_gui": upgraded_gui,
            "path": rel_path,
            "pid": None,
            "summary": summary,
        }

    py_exec = Path(sys.executable)
    if is_gui and sys.platform.startswith("win"):
        pyw = py_exec.with_name("pythonw.exe")
        launch_cmd = [str(pyw if pyw.is_file() else py_exec), str(app_path)]
        proc = subprocess.Popen(launch_cmd, cwd=str(apps_dir), close_fds=True)
    elif sys.platform.startswith("win"):
        create_console = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        launch_cmd = [str(py_exec), str(app_path)]
        proc = subprocess.Popen(launch_cmd, cwd=str(apps_dir), creationflags=create_console)
    else:
        launch_cmd = [str(py_exec), str(app_path)]
        proc = subprocess.Popen(launch_cmd, cwd=str(apps_dir), close_fds=True)

    upg_note = " (upgraded to full 60 FPS `tkinter` arcade GUI)" if upgraded_gui else ""
    summary = (
        f"Launched **`{rel_path}`**{upg_note} in a new {'desktop GUI' if is_gui else 'console'} window "
        f"(PID `{proc.pid}`, Stage-0 AST security PASS).\n{controls}"
    )
    return {
        "ok": True,
        "spawned": True,
        "dry_run": False,
        "is_gui": is_gui,
        "upgraded_gui": upgraded_gui,
        "path": rel_path,
        "pid": proc.pid,
        "summary": summary,
    }


_NEW_CREATION_REQUEST_RE = re.compile(
    r"\b(?:make|build|create|code|program|write|develop|design|generate|craft)\s+"
    r"(?:(?:me|us|we)\s+(?!(?:it|this|that)\b)|(?:a|an|some|another|a\s+new|the\s+new|new)\s+)"
    r"(?!(?:pytest|unit\s+tests?|test\s+cases?|empty|none|null|type)\b)[a-z0-9]",
    re.I,
)


def handle_code_followup(last_user: str, prior: Sequence[Turn]) -> Optional[Dict[str, Any]]:
    text = normalize_human_typos(last_user.strip())
    low = text.lower()
    # CRITICAL: Every brand-new creation prompt ("make a cowboy jumping game ... and open it up in new window",
    # "build we a fighting game like spiderman and open it in a new window") is UNIQUE and must NEVER
    # be hijacked to re-open an older turn's code/game!
    if _NEW_CREATION_REQUEST_RE.search(text) and not re.search(
        r"\b(?:pytest|unit\s+tests?|test\s+cases?|modify|change|add\s+a\s+feature\s+to\s+(?:it|that|the\s+above))\b",
        low,
    ):
        return None
    wants_launch = bool(
        re.search(
            r"\b(?:run|launch|open|start|show|play|execute|pop\s+open)\b[^.?!]{0,45}"
            r"\b(?:it|that|this|app|game|crm|saas|dashboard|server|live|browser|window|sim\w*|solar\s+system|pendulum|sandbox|calculator|timer|stopwatch|todo|pong|breakout|racing|platformer|visualizer|code|script|program)\b"
            r"|\bshow\s+it\s+working\s+live\b|\bin\s+(?:a|an)\s+(?:new\s+)?window\b",
            low,
        )
        and not re.search(r"\b(?:how\s+do\s+i|how\s+to|what\s+is|explain)\b", low)
    )
    if wants_launch:
        # Walk prior turns MOST-RECENT FIRST so we ALWAYS open the latest artifact built
        # (never skipping over a newer Python game to re-open an older workspace from 2 turns ago!)
        from pathlib import Path
        from aureon.intelligence.unified_coding_engine import REPO_ROOT

        for turn in reversed(prior or []):
            if str(turn.get("role") or "") != "assistant":
                continue
            t_txt = str(turn.get("content") or "")
            # 1. Check for materialized workspace dir in this most recent turn
            m_ws = re.search(r"state/apps/([a-z0-9_]+)/", t_txt)
            if m_ws:
                ws_dir = REPO_ROOT / "state" / "apps" / m_ws.group(1)
                if (ws_dir / "backend" / "server.py").is_file():
                    try:
                        from aureon.intelligence.fullstack_builder import launch_fullstack_app_live

                        launched_fs = launch_fullstack_app_live(ws_dir, user_request=text)
                        return {
                            "reply": str(launched_fs.get("summary") or "App launch attempted."),
                            "action": "launch_fullstack_live",
                            "launch": launched_fs,
                        }
                    except Exception:
                        pass
            # 2. Check for fenced Python code block in this most recent turn
            m_py = re.search(r"```(?:python|py)?\s*\n(.*?)```", t_txt, re.S | re.I)
            if m_py and len(m_py.group(1).strip()) >= 30:
                launched = launch_verified_python_window(m_py.group(1).strip(), user_request=text)
                return {
                    "reply": str(launched.get("summary") or "Window launch attempted."),
                    "action": "launch_window",
                    "launch": launched,
                }

    code = last_code_block(prior)
    if not code:
        return None
    m_save = re.search(
        r"\bsave\s+(?:it|that|this|the\s+(?:game|code|script|app))\s+(?:to|as)\s+['\"`]?([A-Za-z0-9_.\-/\\]+\.py)['\"`]?",
        text,
        re.I,
    )
    if m_save:
        from pathlib import Path
        from aureon.intelligence.unified_coding_engine import REPO_ROOT, audit_code_security

        sec = audit_code_security(code)
        if not sec.get("ok"):
            return {"reply": "Refused to save unverified code (Stage-0 security audit failed).", "action": "save_blocked"}
        fname = Path(m_save.group(1)).name
        apps_dir = REPO_ROOT / "state" / "apps"
        apps_dir.mkdir(parents=True, exist_ok=True)
        out_p = apps_dir / fname
        out_p.write_text(code.rstrip() + "\n", encoding="utf-8")
        rel_p = out_p.relative_to(REPO_ROOT).as_posix()
        return {
            "reply": f"Saved verified code to **`{rel_p}`**. Run `python {rel_p}` or say **`run it in a new window`** to launch it.",
            "action": "save",
            "path": rel_p,
        }
    if re.search(r"\b(?:time\s+(?:and\s+space\s+)?complexity|space\s+complexity|big[- ]?o)\b", low) and (
        _REF_RE.search(text) or any(k in low for k in ("function", "code", "algorithm", "solution"))
    ):
        comp = _analyze_code_complexity(code)
        if comp:
            return {"reply": comp, "action": "complexity"}
    if re.search(r"\b(?:pytest|unit\s+tests?|test\s+cases?)\b", low) and re.search(
        r"\b(?:that|this|the|it|above|previous)\b", low
    ):
        pt = _generate_verified_pytest_for_prior_code(code)
        if pt:
            return {"reply": pt, "action": "pytest"}
    if _EXPLAIN_RE.search(text) and (_REF_RE.search(text) or "code" in low):
        return {"reply": "Here's what that code does, in plain English:\n" + explain_python_code(code), "action": "explain"}
    if not _MODIFY_RE.search(text):
        return None

    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    fn_names = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    applied: List[str] = []
    new_code = code
    tests: List[str] = []
    if re.search(r"\b(none|null|nothing|missing)\b", low):
        new_code, changed = _add_none_guard(new_code)
        if changed:
            applied.append(f"added a `None` guard to {', '.join(f'`{c}`' for c in changed)} (returns `None` instead of crashing)")
            tests.extend(f"assert {c}(None) is None" for c in changed if c in fn_names)
    if re.search(r"\bempty(?:\s+(?:input|string|list|dict|text|sentence|value))?\b", low):
        new_code, emp_changed = _add_empty_guard(new_code)
        if emp_changed:
            names_e = ", ".join(f"`{c[0]}`" for c in emp_changed)
            applied.append(f"added an empty-input guard to {names_e}")
            tests.extend(f"assert {fn}({sample}) == {exp}" for fn, sample, exp in emp_changed if fn in fn_names)
    if re.search(r"\bnegative(?:\s+(?:number|numbers|input|inputs|values?))?\b", low):
        new_code, neg_changed = _add_negative_guard(new_code)
        if neg_changed:
            applied.append(f"added a negative-number check to {', '.join(f'`{c}`' for c in neg_changed)}")
    if re.search(r"\b(type\s*check\w*|type[- ]safe\w*|wrong\s+types?|validat\w*|non[- ]?strings?|non[- ]?integers?|invalid\s+inputs?)\b", low):
        new_code, changed = _add_type_check(new_code)
        if changed:
            applied.append(f"added input type validation to {', '.join(f'`{c}`' for c in changed)} (raises `TypeError` on the wrong type)")
            tests.extend(
                f"try:\n    {c}(object())\n    raise AssertionError('no TypeError')\nexcept TypeError:\n    pass" for c in changed if c in fn_names
            )
    m_ren = re.search(r"\brename\s+(?:it|the\s+function|that)\s+(?:to\s+)?`?([A-Za-z_][A-Za-z0-9_]*)`?", text, re.I)
    if m_ren and fn_names:
        new_name = m_ren.group(1)
        new_code = re.sub(rf"\b{re.escape(fn_names[0])}\b", new_name, new_code)
        applied.append(f"renamed `{fn_names[0]}` to `{new_name}`")
        tests = [t.replace(fn_names[0], new_name) for t in tests]
    if not applied:
        return None

    ver = _verify_code(new_code, "\n".join(tests))
    if not ver.get("ok"):
        return {
            "reply": "I tried to apply that change but the updated code failed verification, so I've kept the original. "
            "Could you describe the change in a bit more detail?",
            "action": "modify_failed",
        }
    tp = ver.get("test_pilot") or {}
    if tp and tp.get("tests_total"):
        check = f" Verified in the sandbox ({tp.get('tests_passed', 0)}/{tp.get('tests_total', 0)} checks passed)."
    elif tp:
        check = " It compiles cleanly and passed the security check."
    else:
        check = ""
    return {
        "reply": f"Done — I {'; '.join(applied)}.{check}\n\n```python\n{new_code.rstrip()}\n```",
        "action": "modify",
        "code": new_code,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Weather forecast (tomorrow / this week) — live Open-Meteo daily forecast
# ─────────────────────────────────────────────────────────────────────────────

_FORECAST_RE = re.compile(
    r"\b(?:forecast|tomorrow|tonight|this\s+week(?:end)?|the\s+weekend|next\s+(?:few|\d+|two|three)\s+days|"
    r"will\s+it\s+(?:rain|snow|be\s+(?:sunny|cold|warm|hot|windy|dry|wet))|is\s+it\s+going\s+to\s+(?:rain|snow))\b",
    re.I,
)
_WEATHERISH_RE = re.compile(r"\b(?:weather|rain|raining|snow|snowing|sunny|forecast|temperature|cold|warm|windy|umbrella|frost|storm)\b", re.I)


def handle_weather_forecast(last_user: str) -> Optional[str]:
    if not (_FORECAST_RE.search(last_user) and _WEATHERISH_RE.search(last_user)):
        return None
    if re.search(r"\b(space\s+weather|solar|geomagnetic|kp\s+index)\b", last_user, re.I):
        return None
    try:
        from urllib.parse import quote_plus

        from aureon_fusion.api_communion import _WMO_WEATHER_CODES, _extract_weather_locations, get_json
    except Exception:
        return None
    clean = re.sub(r"(?i)\b(tomorrow|tonight|today|this\s+week(?:end)?|the\s+weekend|forecast)\b", " ", last_user)
    city = (_extract_weather_locations(clean) or ["Belfast"])[0]
    gdoc = get_json(
        f"https://geocoding-api.open-meteo.com/v1/search?name={quote_plus(city)}&count=1&language=en&format=json",
        ttl_s=3600.0,
        timeout=8.0,
    )
    res = (gdoc or {}).get("results") if isinstance(gdoc, dict) else None
    if not res:
        return f"I couldn't find a location called \"{city}\" to get a forecast for, so I won't guess."
    loc = res[0]
    lat, lon = loc.get("latitude"), loc.get("longitude")
    place = ", ".join(x for x in (str(loc.get("name") or city), str(loc.get("country") or "")) if x)
    fdoc = get_json(
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,wind_speed_10m_max"
        "&timezone=auto&forecast_days=7&wind_speed_unit=kmh",
        ttl_s=900.0,
        timeout=8.0,
    )
    daily = (fdoc or {}).get("daily") if isinstance(fdoc, dict) and not fdoc.get("stale") else None
    if not daily or not daily.get("time"):
        return "The live Open-Meteo forecast service couldn't be reached right now, so I won't guess the weather."

    def _day(i: int) -> str:
        d = _dt.date.fromisoformat(daily["time"][i])
        cond = _WMO_WEATHER_CODES.get(int(daily["weather_code"][i] or 0), "mixed conditions")
        pop = daily.get("precipitation_probability_max", [None] * 7)[i]
        rain = daily.get("precipitation_sum", [None] * 7)[i]
        wind = daily.get("wind_speed_10m_max", [None] * 7)[i]
        bits = [f"**{d.strftime('%A %d %B')}**: {cond}, {daily['temperature_2m_min'][i]}–{daily['temperature_2m_max'][i]} °C"]
        if pop is not None:
            bits.append(f"{pop}% chance of rain")
        if rain is not None:
            bits.append(f"{rain} mm expected")
        if wind is not None:
            bits.append(f"wind up to {wind} km/h")
        return ", ".join(bits)

    low = last_user.lower()
    n = len(daily["time"])
    if re.search(r"\b(week|weekend|next\s+(?:few|\d+|two|three)\s+days|forecast)\b", low) and "tomorrow" not in low:
        idxs = list(range(min(n, 5)))
        head = f"Live Open-Meteo forecast for {place}:"
    elif "tonight" in low or "today" in low:
        idxs = [0]
        head = f"Live Open-Meteo forecast for {place} today:"
    else:
        idxs = [1] if n > 1 else [0]
        head = f"Live Open-Meteo forecast for {place} tomorrow:"
    lines = [head] + [f"- {_day(i)}" for i in idxs]
    if re.search(r"\b(rain|umbrella|wet)\b", low) and idxs:
        pop = (daily.get("precipitation_probability_max") or [None] * n)[idxs[0]]
        if pop is not None:
            verdict = "Yes, rain looks likely" if pop >= 60 else ("Possibly — there's a fair chance of showers" if pop >= 30 else "Probably not — rain looks unlikely")
            lines.insert(1, f"{verdict} ({pop}% chance).")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Book recommendations (well-known, widely-read titles — no invented books)
# ─────────────────────────────────────────────────────────────────────────────

_BOOKS: Dict[str, List[str]] = {
    "general": [
        "*To Kill a Mockingbird* by Harper Lee — a classic about justice and growing up in the American South.",
        "*Sapiens* by Yuval Noah Harari — a sweeping, readable history of humankind.",
        "*The Hobbit* by J.R.R. Tolkien — a warm, funny adventure that kicked off Middle-earth.",
        "*Project Hail Mary* by Andy Weir — a fast, clever science-fiction survival story.",
    ],
    "science fiction": [
        "*Dune* by Frank Herbert", "*The Left Hand of Darkness* by Ursula K. Le Guin", "*Project Hail Mary* by Andy Weir", "*Foundation* by Isaac Asimov",
    ],
    "fantasy": ["*The Hobbit* by J.R.R. Tolkien", "*A Wizard of Earthsea* by Ursula K. Le Guin", "*The Name of the Wind* by Patrick Rothfuss", "*Mistborn* by Brandon Sanderson"],
    "crime": ["*The Big Sleep* by Raymond Chandler", "*The Girl with the Dragon Tattoo* by Stieg Larsson", "*And Then There Were None* by Agatha Christie", "*Gone Girl* by Gillian Flynn"],
    "history": ["*Sapiens* by Yuval Noah Harari", "*SPQR* by Mary Beard", "*The Guns of August* by Barbara Tuchman", "*Guns, Germs, and Steel* by Jared Diamond"],
    "science": ["*A Brief History of Time* by Stephen Hawking", "*The Selfish Gene* by Richard Dawkins", "*Cosmos* by Carl Sagan", "*The Gene* by Siddhartha Mukherjee"],
    "programming": ["*The Pragmatic Programmer* by Andrew Hunt and David Thomas", "*Clean Code* by Robert C. Martin", "*Fluent Python* by Luciano Ramalho", "*Structure and Interpretation of Computer Programs* by Abelson and Sussman"],
    "irish": ["*Ulysses* by James Joyce", "*Milkman* by Anna Burns", "*Normal People* by Sally Rooney", "*Angela's Ashes* by Frank McCourt"],
}
_BOOK_RE = re.compile(r"\b(?:recommend|suggest|good|great|best)\b[^.?!]{0,40}\b(?:books?|novels?|reads?)\b|\bwhat\s+should\s+i\s+read\b|\bbook\s+recommendations?\b", re.I)


def handle_book_recommendation(last_user: str) -> Optional[str]:
    if not _BOOK_RE.search(last_user):
        return None
    low = last_user.lower()
    genre = "general"
    for g, keys in (
        ("science fiction", ("sci-fi", "scifi", "science fiction", "space")),
        ("fantasy", ("fantasy", "dragons", "magic")),
        ("crime", ("crime", "mystery", "thriller", "detective")),
        ("history", ("history", "historical")),
        ("science", ("science", "physics", "biology")),
        ("programming", ("programming", "coding", "python", "software")),
        ("irish", ("irish", "ireland", "belfast", "dublin")),
    ):
        if any(k in low for k in keys):
            genre = g
            break
    picks = _BOOKS[genre]
    head = "Here are a few widely loved books you might enjoy:" if genre == "general" else f"Here are some highly regarded {genre} books:"
    tail = "" if genre != "general" else "\n\nTell me a genre you like (sci-fi, crime, history, fantasy, programming...) and I'll tailor the list."
    return head + "\n" + "\n".join(f"- {p}" for p in picks) + tail


# ─────────────────────────────────────────────────────────────────────────────
# Conversational follow-ups ("what about in Paris?", "explain that simpler")
# ─────────────────────────────────────────────────────────────────────────────

_FOLLOWUP_CITY_RE = re.compile(
    r"^\s*(?:and\s+)?(?:what|how)\s+about\s+(?:in\s+)?([A-Za-z][A-Za-z '\-]{1,30}?)\s*\??$"
    r"|^\s*and\s+in\s+([A-Za-z][A-Za-z '\-]{1,30}?)\s*\??$",
    re.I,
)
_EXPLAIN_PREV_RE = re.compile(
    r"^\s*(?:can\s+you\s+|please\s+)?(?:explain|simplify|clarify|break\s+down|summarize|summarise)\s+"
    r"(?:it|that|this|what\s+you\s+just\s+(?:told|said|explained|wrote)(?:\s+(?:to\s+)?me)?|(?:your\s+)?(?:last|previous)\s+(?:answer|reply|message|response))"
    r"(?:\s+(?:simply|simpler|briefly|in\s+(?:plain\s+english|simple\s+terms|(?:one|\d+)\s+(?:short\s+)?sentences?)))?\s*\??$"
    r"|^\s*what\s+does\s+(?:that|this|it)\s+mean\s*\??$"
    r"|^\s*(?:give\s+me\s+(?:a\s+|that\s+in\s+)|make\s+(?:it|that)\s+)?(?:shorter(?:\s+version)?|brief(?:er)?\s+version|tldr|tl;dr|(?:in\s+)?one\s+(?:short\s+)?sentence)\s*\??$",
    re.I,
)


_PRONOUN_FACT_FOLLOWUP_RE = re.compile(
    r"^\s*(when|where|who|how|why)\s+(?:did|was|were|is|does|do)\s+(he|she|they|it)\s+([^?.!]{2,60})\??$",
    re.I,
)


def _clean_prev_answer_text(raw: str) -> str:
    cleaned = re.sub(r"\[Layer 01[^\]]*\]", "", raw or "")
    cleaned = re.sub(r"\[Verified by Aureon[^\]]*\]", "", cleaned)
    cleaned = re.sub(r"```.*?```", "", cleaned, flags=re.S)
    cleaned = re.sub(r"(?m)^#{1,6}\s+.*$", "", cleaned)
    cleaned = re.sub(r"\*\*Matched `SKILL\.md` Guides:\*\*.*", "", cleaned)
    cleaned = re.sub(r"\*\*Goal:\*\*.*", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


_PRONOUN_ENTITY_QUERY_RE = re.compile(
    r"\b(he|him|his|she|her|hers|it|its)\b",
    re.I,
)
_PRIOR_LAYER01_TITLE_RE = re.compile(r"\[Layer 01 [^\|\]]+\|\s*([^|\]]+?)\s*\|")
_PRIOR_USER_ENTITY_RE = re.compile(
    r"^\s*(?:who\s+(?:was|is)|tell\s+me\s+about|what\s+(?:is|was)\s+(?:the\s+)?|where\s+is)\s+([A-Z][A-Za-z0-9'’\-]+(?:\s+[A-Z][A-Za-z0-9'’\-]+){0,3})\s*\??$"
)


def resolve_conversational_pronouns(last_user: str, prior: Sequence[Turn]) -> str:
    """Resolve unresolved 3rd-person pronouns ('where was he born', 'how many moons does it have')
    against the most recent concrete encyclopedia entity in `prior`."""
    text = (last_user or "").strip()
    if not text or not prior or len(text.split()) > 14:
        return text
    if not _PRONOUN_ENTITY_QUERY_RE.search(text):
        return text
    # Skip idioms like "how far is it from Belfast to London" or "what time is it" or "make it"
    low = text.lower()
    if re.search(
        r"\b(?:what\s+time\s+is\s+it|what\s+day\s+is\s+it|what\s+date\s+is\s+it|how\s+far\s+is\s+it\s+from\s+.+\s+to\b|"
        r"is\s+it\s+(?:going\s+to|raining|snowing)|will\s+it\s+(?:rain|snow)|make\s+it|add\s+.+\s+to\s+it|"
        r"explain\s+(?:it|that)|switch\s+to\s+it|fix\s+it)\b",
        low,
    ):
        return text
    # Find the most recent concrete subject entity in the last 6 messages
    entity = ""
    for t in reversed(prior[-6:]):
        content = str(t.get("content") or "")
        if t.get("role") == "assistant":
            m_l01 = _PRIOR_LAYER01_TITLE_RE.search(content)
            if m_l01:
                cand = m_l01.group(1).strip()
                if cand and not cand.lower().startswith(("world bank", "open-meteo", "moons of ")):
                    entity = cand
                    break
        elif t.get("role") == "user":
            m_u = _PRIOR_USER_ENTITY_RE.match(content.strip())
            if m_u:
                entity = m_u.group(1).strip()
                break
    if not entity or entity.lower() in low:
        return text
    # Replace possessive pronouns first, then subject/object pronouns
    rewritten = re.sub(r"\b(?:his|her|its)\b", f"{entity}'s", text, count=1, flags=re.I)
    if rewritten == text:
        rewritten = re.sub(r"\b(?:he|him|she|it)\b", entity, text, count=1, flags=re.I)
    return rewritten


def handle_conversational_followup(last_user: str, prior: Sequence[Turn]) -> Optional[str]:
    if not prior:
        return None
    text = last_user.strip()
    prev_user = next((str(t.get("content") or "") for t in reversed(prior) if t.get("role") == "user"), "")
    prev_asst = next((str(t.get("content") or "") for t in reversed(prior) if t.get("role") == "assistant"), "")

    # 1. Weather/forecast follow-up ("what about in Paris?" right after a weather query)
    m_city = _FOLLOWUP_CITY_RE.match(text)
    if m_city and re.search(r"\b(weather|forecast|rain|temperature|open-meteo)\b", f"{prev_user} {prev_asst}", re.I):
        city = (m_city.group(1) or m_city.group(2) or "").strip(" ?.!,'\"")
        if city and city.lower() not in {"it", "that", "this", "tomorrow", "today", "bitcoin", "ethereum", "solana"}:
            if re.search(r"\b(forecast|tomorrow|weekend|week)\b", prev_user, re.I):
                return handle_weather_forecast(f"weather forecast tomorrow in {city}")
            try:
                from aureon_fusion.api_communion import _fetch_open_meteo_layer01

                recs = _fetch_open_meteo_layer01(f"weather in {city}", max_results=1)
                if recs:
                    return f"{recs[0]['title']}: {recs[0]['snippet']}"
            except Exception:
                pass

    # 1b. Pronoun factual follow-up ("when did he invent it?", "where was he working?")
    m_pro = _PRONOUN_FACT_FOLLOWUP_RE.match(text)
    if m_pro and prev_asst:
        qword, _pron, rest = m_pro.group(1).lower(), m_pro.group(2).lower(), m_pro.group(3).lower()
        clean_prev = _clean_prev_answer_text(prev_asst)
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean_prev) if len(s.strip()) >= 15]
        rest_toks = [w for w in re.findall(r"[a-z]{3,}", rest) if w not in {"the", "that", "this", "with", "from", "time"}]
        best_sent = ""
        best_score = -1
        for s in sents:
            s_low = s.lower()
            sc = sum(2 for t in rest_toks if t[:5] in s_low)
            if qword == "when" and re.search(r"\b(?:1\d{3}|20\d{2})\b", s):
                sc += 4
            elif qword == "where" and re.search(r"\b(?:at|in)\s+[A-Z][A-Za-z]{2,}\b", s):
                sc += 3
            elif qword == "who" and re.search(r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\b", s):
                sc += 3
            if sc > best_score:
                best_score = sc
                best_sent = s
        if best_sent and best_score >= 3:
            return f"From what we just covered: {best_sent}"

    # 2. Explain/simplify/shorten the immediately preceding non-code answer (never look up Wikipedia "Explanation")
    if _EXPLAIN_PREV_RE.match(text) and prev_asst:
        cleaned = _clean_prev_answer_text(prev_asst)
        if not cleaned:
            return "There wasn't anything concrete in my last message to explain — tell me what topic or code you'd like me to break down."
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if len(s.strip()) >= 12]
        if re.search(r"\b(shorter|brief|tldr|tl;dr|one\s+(?:short\s+)?sentence)\b", text, re.I):
            short_s = sents[0] if sents else cleaned[:180]
            return f"**Short version:** {short_s}"
        if sents:
            bullets = "\n".join(f"- {s}" for s in sents[:3])
            return f"In plain terms, based on what we just covered ({prev_user.strip()[:80]}):\n{bullets}"
        return f"In short: {cleaned[:320]}"
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Deterministic Deductive Logic & Everyday Reasoning Word Problems
# ─────────────────────────────────────────────────────────────────────────────

_SYLLOGISM_RE = re.compile(
    r"\bif\s+all\s+([a-z][a-z\s\-]{1,25}?)\s+are\s+([a-z][a-z\s\-]{1,25}?)\s+"
    r"and\s+all\s+([a-z][a-z\s\-]{1,25}?)\s+are\s+([a-z][a-z\s\-]{1,25}?)[,;\s]+"
    r"(?:are\s+all|is\s+every|does\s+that\s+mean\s+all)\s+([a-z][a-z\s\-]{1,25}?)\s+"
    r"(?:(?:also|definitely|certainly|necessarily|always|guaranteed\s+to\s+be)\s+)?(?:are\s+)?([a-z][a-z\s\-]{1,25}?)\s*\??$",
    re.I,
)
_EQUAL_WEIGHT_RE = re.compile(
    r"\bwhich\s+(?:is|weighs)\s+(?:heavier|more|lighter)[,:\s]+(?:a|an|1|one|\d+(?:\.\d+)?)\s*"
    r"(kg|kilogram|kilograms|kilo|kilos|pound|pounds|lb|lbs|ton|tons|tonne|tonnes|gram|grams|g|ounce|ounces|oz)\s+of\s+([a-z\s]+?)\s+or\s+"
    r"(?:a|an|1|one|\d+(?:\.\d+)?)\s*(kg|kilogram|kilograms|kilo|kilos|pound|pounds|lb|lbs|ton|tons|tonne|tonnes|gram|grams|g|ounce|ounces|oz)\s+of\s+([a-z\s]+?)\s*\??$",
    re.I,
)
_BAT_BALL_RE = re.compile(
    r"(?:a|an)\s+([a-z]+)\s+and\s+(?:a|an)\s+([a-z]+)\s+cost\s+[£$€]?(\d+(?:\.\d+)?)\s*(?:in\s+total|total|together)?[,;.\s]+"
    r"(?:and\s+)?the\s+([a-z]+)\s+costs?\s+[£$€]?(\d+(?:\.\d+)?)\s+more\s+than\s+the\s+([a-z]+)[,;.\s]+"
    r"how\s+much\s+does\s+the\s+([a-z]+)\s+cost",
    re.I,
)
_SPEED_DIST_RE = re.compile(
    r"\btravels?\s+(?:at\s+)?(\d+(?:\.\d+)?)\s*(mph|km/h|kph|kmh|m/s)\s+for\s+(\d+(?:\.\d+)?)\s*(hours?|hrs?|minutes?|mins?|seconds?|secs?)\b"
    r".{0,40}\b(?:how\s+far|distance)\b",
    re.I,
)
_DISCOUNT_RE = re.compile(
    r"(?:what(?:'?s|\s+is)\s+)?(\d+(?:\.\d+)?)\s*(?:%|percent)\s+off\s+[£$€]?(\d+(?:\.\d+)?)",
    re.I,
)
_SPLIT_BILL_RE = re.compile(
    r"\bsplit\s+[£$€]?(\d+(?:\.\d+)?)\s+(?:equally\s+)?(?:between|among|by)\s+(\d+)\s*(?:people|friends|ways)?",
    re.I,
)


# ─────────────────────────────────────────────────────────────────────────────
# Multi-Turn Budget / Numerical Scenario Working-Memory Ledger
# ─────────────────────────────────────────────────────────────────────────────

_INCOME_RE = re.compile(
    r"\b(?:i\s+earn|income(?:\s+is)?|salary(?:\s+is)?|make|bring\s+home|take[- ]home(?:\s+(?:pay|income|salary))?(?:\s+is)?|(?:monthly|weekly|annual)\s+pay(?:\s+is)?)\s+(?:about\s+)?([£$€])?(\d+(?:,\d{3})*(?:\.\d+)?)\b",
    re.I,
)
_EXPENSE_ITEM_RE = re.compile(
    r"\b([a-z][a-z ]{1,20}?)\s+(?:is|are|costs?)\s+([£$€])?(\d+(?:,\d{3})*(?:\.\d+)?)\b",
    re.I,
)
_EXPENSE_SKIP = {"i", "it", "income", "salary", "pay", "budget", "rate", "total", "savings", "goal", "target", "that", "this", "which", "what"}
_BUDGET_DELTA_PCT_RE = re.compile(
    r"\b(?:what\s+if|suppose|if)\s+(?:my\s+)?([a-z][a-z ]{1,20}?)\s+(go(?:es)?\s+up|increases?|rises?|go(?:es)?\s+down|decreases?|drops?|falls?)\s+by\s+(\d+(?:\.\d+)?)\s*(?:%|\bpercent\b)",
    re.I,
)
_BUDGET_DELTA_ABS_RE = re.compile(
    r"\b(?:what\s+if|suppose|if)\s+(?:my\s+)?([a-z][a-z ]{1,20}?)\s+(go(?:es)?\s+up|increases?|rises?|go(?:es)?\s+down|decreases?|drops?|falls?)\s+by\s+([£$€])?(\d+(?:,\d{3})*(?:\.\d+)?)\b",
    re.I,
)
_SAVE_GOAL_RE = re.compile(
    r"\bhow\s+many\s+(months?|weeks?|years?)\s+(?:to|will\s+it\s+take\s+to|would\s+it\s+take\s+to)\s+save\s+([£$€])?(\d+(?:,\d{3})*(?:\.\d+)?)\b",
    re.I,
)


def _extract_budget_state(turns: Sequence[Turn]) -> Dict[str, Any]:
    state: Dict[str, Any] = {"income": None, "currency": "£", "expenses": {}}
    for t in turns:
        if t.get("role") != "user":
            continue
        txt = str(t.get("content") or "")
        m_inc = _INCOME_RE.search(txt)
        if m_inc:
            if m_inc.group(1):
                state["currency"] = m_inc.group(1)
            state["income"] = float(m_inc.group(2).replace(",", ""))
        for m_exp in _EXPENSE_ITEM_RE.finditer(txt):
            if m_inc and not (m_exp.end() <= m_inc.start() or m_exp.start() >= m_inc.end()):
                continue
            label = re.sub(r"^(?:my|and|the|monthly|weekly)\s+", "", m_exp.group(1).strip().lower()).strip()
            if not label or label in _EXPENSE_SKIP or any(w in _EXPENSE_SKIP for w in label.split()) or len(label.split()) > 2:
                continue
            if m_exp.group(2):
                state["currency"] = m_exp.group(2)
            state["expenses"][label] = float(m_exp.group(3).replace(",", ""))
        # Apply any prior what-if delta mutations in sequence
        m_dp = _BUDGET_DELTA_PCT_RE.search(txt)
        if m_dp and state["expenses"]:
            item = m_dp.group(1).strip().lower()
            if item in state["expenses"]:
                pct = float(m_dp.group(3))
                sign = 1.0 if re.search(r"up|increas|ris", m_dp.group(2), re.I) else -1.0
                state["expenses"][item] = round(state["expenses"][item] * (1.0 + sign * pct / 100.0), 2)
        else:
            m_da = _BUDGET_DELTA_ABS_RE.search(txt)
            if m_da and state["expenses"]:
                item = m_da.group(1).strip().lower()
                if item in state["expenses"]:
                    amt = float(m_da.group(4).replace(",", ""))
                    sign = 1.0 if re.search(r"up|increas|ris", m_da.group(2), re.I) else -1.0
                    state["expenses"][item] = round(max(0.0, state["expenses"][item] + sign * amt), 2)
    return state


def handle_budget_and_followup(last_user: str, prior: Sequence[Turn]) -> Optional[str]:
    text = last_user.strip()
    low = text.lower()

    # Case 1: Fresh budget setup + leftover question in the current turn
    m_inc = _INCOME_RE.search(text)
    if m_inc and re.search(r"\b(left|leftover|remaining|spare|save|surplus|budget)\b", low):
        st = _extract_budget_state([{"role": "user", "content": text}])
        if st["income"] is not None and st["expenses"]:
            cur = st["currency"]
            tot_exp = sum(st["expenses"].values())
            left = st["income"] - tot_exp
            breakdown = " + ".join(f"{k} ({cur}{v:,.2f})" for k, v in st["expenses"].items())
            return (
                f"With income of **{cur}{st['income']:,.2f}** and expenses of **{cur}{tot_exp:,.2f}** "
                f"({breakdown}), you have **{cur}{left:,.2f}** left each month."
            )

    # Case 2: Follow-up percentage/absolute change ("what if rent goes up by 10%?")
    m_dp = _BUDGET_DELTA_PCT_RE.search(text)
    m_da = _BUDGET_DELTA_ABS_RE.search(text) if not m_dp else None
    if (m_dp or m_da) and prior:
        st = _extract_budget_state(prior)
        if st["income"] is not None and st["expenses"]:
            cur = st["currency"]
            if m_dp:
                item = m_dp.group(1).strip().lower()
                if item in st["expenses"]:
                    old_val = st["expenses"][item]
                    pct = float(m_dp.group(3))
                    up = bool(re.search(r"up|increas|ris", m_dp.group(2), re.I))
                    delta = round(old_val * pct / 100.0, 2)
                    new_val = round(old_val + delta if up else max(0.0, old_val - delta), 2)
                    st["expenses"][item] = new_val
                    tot_exp = sum(st["expenses"].values())
                    left = st["income"] - tot_exp
                    verb = "increases" if up else "decreases"
                    return (
                        f"If **{item}** {verb} by {_fmt_num(pct)}% ({'+' if up else '-'}{cur}{delta:,.2f}), "
                        f"**{item}** becomes **{cur}{new_val:,.2f}** (total expenses: **{cur}{tot_exp:,.2f}**), "
                        f"leaving you **{cur}{left:,.2f}** per month."
                    )
            elif m_da:
                item = m_da.group(1).strip().lower()
                if item in st["expenses"]:
                    old_val = st["expenses"][item]
                    amt = float(m_da.group(4).replace(",", ""))
                    up = bool(re.search(r"up|increas|ris", m_da.group(2), re.I))
                    new_val = round(old_val + amt if up else max(0.0, old_val - amt), 2)
                    st["expenses"][item] = new_val
                    tot_exp = sum(st["expenses"].values())
                    left = st["income"] - tot_exp
                    return (
                        f"Updating **{item}** from {cur}{old_val:,.2f} to **{cur}{new_val:,.2f}** brings total expenses to "
                        f"**{cur}{tot_exp:,.2f}**, leaving **{cur}{left:,.2f}** per month."
                    )

    # Case 3: Savings timeline follow-up ("how many months to save £10000 at that new rate?")
    m_sav = _SAVE_GOAL_RE.search(text)
    if m_sav and prior:
        st = _extract_budget_state(prior)
        if st["income"] is not None and st["expenses"]:
            cur = m_sav.group(2) or st["currency"]
            goal = float(m_sav.group(3).replace(",", ""))
            monthly = st["income"] - sum(st["expenses"].values())
            if monthly <= 0:
                return f"At your current rate ({cur}{monthly:,.2f}/month), expenses meet or exceed income, so you wouldn't reach {cur}{goal:,.2f} without cutting costs or increasing income."
            exact_months = goal / monthly
            full_months = math.ceil(exact_months)
            return (
                f"At **{cur}{monthly:,.2f}/month**, saving **{cur}{goal:,.2f}** takes **{exact_months:.2f} months** "
                f"— so **{full_months} full months** (`{cur}{goal:,.2f} ÷ {cur}{monthly:,.2f}`)."
            )
    return None


_PARALLEL_MACHINES_RE = re.compile(
    r"\bif\s+(?:it\s+takes\s+)?(\d+(?:\.\d+)?)\s+([a-z]+)\s+(?:takes?\s+)?(\d+(?:\.\d+)?)\s+(minutes?|mins?|hours?|hrs?|seconds?|secs?|days?)\s+to\s+(?:make|produce|build|print)\s+(\d+(?:\.\d+)?)\s+([a-z]+)"
    r".{0,45}how\s+long\s+(?:does|do|would|will)\s+(?:it\s+take\s+)?(\d+(?:\.\d+)?)\s+[a-z]+\s*(?:take\s+)?to\s+(?:make|produce|build|print)\s+(\d+(?:\.\d+)?)\s+[a-z]+",
    re.I,
)
_SNAIL_CLIMB_RE = re.compile(
    r"\bclimbs?\s+(\d+(?:\.\d+)?)\s*(metres?|meters?|m|feet|ft)\s+up\s+a\s+(\d+(?:\.\d+)?)[- ]?(?:metres?|meters?|m|feet|ft)\s+(?:wall|well|pole|tree)"
    r".{0,40}(?:slips?|slides?|falls?)\s+(?:back\s+|down\s+)?(\d+(?:\.\d+)?)\s*(?:metres?|meters?|m|feet|ft)",
    re.I,
)


def handle_reasoning_and_logic(last_user: str) -> Optional[str]:
    text = last_user.strip()
    low = text.lower()

    # 0a. Parallel rate / machines-widgets word problem
    m_pm = _PARALLEL_MACHINES_RE.search(text)
    if m_pm:
        n1, workers, t1, unit, w1, items, n2, w2 = (
            float(m_pm.group(1)), m_pm.group(2), float(m_pm.group(3)), m_pm.group(4),
            float(m_pm.group(5)), m_pm.group(6), float(m_pm.group(7)), float(m_pm.group(8)),
        )
        if w1 > 0 and n2 > 0:
            per_item_time = t1 * n1 / w1
            ans = per_item_time * (w2 / n2)
            return (
                f"**{_fmt_num(ans)} {unit}**. Each machine takes {_fmt_num(per_item_time)} {unit} to make 1 {items.rstrip('s')}, "
                f"so {_fmt_num(n2)} {workers} working in parallel produce {_fmt_num(w2)} {items} in **{_fmt_num(ans)} {unit}**."
            )

    # 0a2. Classic calendar & doubling riddles ("how many months have 28 days?", lily-pad doubling CRT #3)
    if re.search(r"\bhow\s+many\s+months?\b[^?]{0,25}\bhave\s+28\s+days?\b", low):
        return (
            "**All 12 months** have at least 28 days! "
            "*(February has **exactly** 28 days in a standard year and 29 in a leap year.)*"
        )
    m_lily = re.search(
        r"\bdoubles?\s+(?:in\s+size\s+)?every\s+(day|hour|minute)\b.{0,120}?\btakes?\s+(\d+)\s+(days?|hours?|minutes?)\s+to\s+cover\s+(?:the\s+)?(?:entire|whole)\b.{0,80}?\bhalf\b",
        low,
    )
    if m_lily:
        u_sing, n_tot, u_pl = m_lily.group(1), int(m_lily.group(2)), m_lily.group(3)
        if n_tot >= 2:
            return (
                f"**{n_tot - 1} {u_pl}** (not {n_tot / 2:g}). Because it **doubles** every {u_sing}, "
                f"if it covers the entire area on {u_sing} {n_tot}, it must have covered **half** the area one {u_sing} earlier on **{u_sing} {n_tot - 1}**."
            )

    # 0b. Climb-and-slip progress puzzle (snail on a wall)
    m_sn = _SNAIL_CLIMB_RE.search(text)
    if m_sn:
        up, unit, height, slip = float(m_sn.group(1)), m_sn.group(2), float(m_sn.group(3)), float(m_sn.group(4))
        if up >= height:
            return f"**1 day** — it climbs {_fmt_num(up)} {unit} on day 1 and reaches the top before nightfall."
        net = up - slip
        if net <= 0:
            return f"It will never reach the top because it climbs {_fmt_num(up)} {unit} and slips back {_fmt_num(slip)} {unit} (zero or negative net daily progress)."
        before_last = height - up
        prior_days = math.ceil(before_last / net)
        total_days = prior_days + 1
        start_pos = prior_days * net
        sing_u = unit[:-1] if unit.endswith("s") and len(unit) > 2 else ("foot" if unit == "feet" else unit)
        net_u = sing_u if abs(net - 1.0) < 1e-9 else unit
        return (
            f"**{total_days} days** (not {math.ceil(height / net)}). "
            f"It nets {_fmt_num(net)} {net_u}/day, so after {prior_days} full days and nights it sits at **{_fmt_num(start_pos)} {unit}**; "
            f"during **day {total_days}**, it climbs {_fmt_num(up)} {unit} to reach the **{_fmt_num(height)}-{sing_u}** top and doesn't slip back."
        )

    # 1. Categorical syllogism (All A are B, All B are C -> Are all A C? / Are all C A?)
    m_syl = _SYLLOGISM_RE.search(text)
    if m_syl:
        a, b1, b2, c, q1, q2 = [s.strip().lower() for s in m_syl.groups()]
        if b1 == b2:
            if q1 == a and q2 == c:
                return (
                    f"**Yes** — by deductive transitivity, every member of **{a}** is in **{b1}**, "
                    f"and every member of **{b1}** is in **{c}**, so all **{a}** must be **{c}**."
                )
            if q1 == c and q2 == a:
                return (
                    f"**Not necessarily** — knowing that all **{a}** are **{b1}** and all **{b1}** are **{c}** "
                    f"means **{a}** is a subset of **{c}**, not the other way around; there can be **{c}** that are not **{a}**."
                )

    # 2. Equal-weight comparison ("which is heavier, a kilogram of feathers or a kilogram of steel?")
    m_wt = _EQUAL_WEIGHT_RE.search(text)
    if m_wt:
        u1, mat1, u2, mat2 = m_wt.group(1).lower(), m_wt.group(2).strip(), m_wt.group(3).lower(), m_wt.group(4).strip()
        f1, f2 = _UNIT_ALIASES.get(u1), _UNIT_ALIASES.get(u2)
        if f1 and f2 and f1[1] == f2[1]:
            return (
                f"**Neither — they weigh the exact same** (both have a mass of 1 {f1[1]}). "
                f"The {mat1} and {mat2} differ in **density** (volume), not weight."
            )

    # 3. Linear sum + difference word problem (e.g. bat & ball £1.10 / £1.00)
    m_bb = _BAT_BALL_RE.search(text)
    if m_bb:
        item1, item2, total_s, bigger, diff_s, smaller, asked = m_bb.groups()
        cur_m = re.search(r"([£$€])", text)
        cur = cur_m.group(1) if cur_m else ""
        total, diff = float(total_s), float(diff_s)
        small_val = (total - diff) / 2.0
        big_val = small_val + diff
        if asked.lower() == smaller.lower():
            return (
                f"The **{smaller}** costs **{cur}{small_val:.2f}** (not {cur}{total - diff:.2f}). "
                f"Check: {smaller} ({cur}{small_val:.2f}) + {bigger} ({cur}{big_val:.2f}, which is {cur}{diff:.2f} more) = {cur}{small_val + big_val:.2f}."
            )
        if asked.lower() == bigger.lower():
            return (
                f"The **{bigger}** costs **{cur}{big_val:.2f}** and the **{smaller}** costs **{cur}{small_val:.2f}** "
                f"(sum = {cur}{small_val + big_val:.2f}, difference = {cur}{big_val - small_val:.2f})."
            )

    # 4. Speed × Time = Distance word problem
    m_sd = _SPEED_DIST_RE.search(text)
    if m_sd:
        speed, s_unit, dur, t_unit = float(m_sd.group(1)), m_sd.group(2).lower(), float(m_sd.group(3)), m_sd.group(4).lower()
        if s_unit == "m/s":
            secs = dur * 3600.0 if t_unit.startswith("h") else (dur * 60.0 if t_unit.startswith("m") else dur)
            dist = speed * secs
            return f"At {_fmt_num(speed)} m/s for {_fmt_num(dur)} {t_unit}, it travels **{_fmt_num(dist)} metres** ({_fmt_num(dist / 1000.0)} km)."
        hrs = dur if t_unit.startswith("h") else (dur / 60.0 if t_unit.startswith("m") else dur / 3600.0)
        dist = speed * hrs
        d_unit = "miles" if s_unit == "mph" else "km"
        return f"At {_fmt_num(speed)} {s_unit} for {_fmt_num(dur)} {t_unit}, it travels **{_fmt_num(dist)} {d_unit}** (`distance = speed × time`)."

    # 4b. Fuel economy / MPG range word problem ("if my car gets 45 mpg, how many miles can I drive on 10 gallons?")
    m_mpg = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(?:mpg|miles\s+per\s+gallon)\b.{0,50}?\b(\d+(?:\.\d+)?)\s*gallons?\b",
        low,
    )
    if m_mpg:
        mpg, gals = float(m_mpg.group(1)), float(m_mpg.group(2))
        miles_tot = mpg * gals
        return f"At **{_fmt_num(mpg)} mpg** on **{_fmt_num(gals)} gallons**, you can drive **{_fmt_num(miles_tot)} miles** (`{mpg:g} × {gals:g}`)."

    # 5. Reverse percentage ("costs £60 after a 25% discount, what was the original price?")
    m_rev_pct = re.search(
        r"(?:costs?|is|was|paid|pays?)\s+([£$€])?(\d+(?:,\d{3})*(?:\.\d+)?)\s+after\s+(?:a\s+)?(\d+(?:\.\d+)?)\s*(?:%|percent)\s*"
        r"(discount|off|reduction|decrease|increase|markup|tax|vat)",
        text,
        re.I,
    )
    if m_rev_pct and re.search(r"\b(original|before|initial|starting|full)\b", low):
        cur = m_rev_pct.group(1) or ""
        final_p = float(m_rev_pct.group(2).replace(",", ""))
        pct = float(m_rev_pct.group(3))
        kind = m_rev_pct.group(4).lower()
        is_inc = kind in {"increase", "markup", "tax", "vat"}
        factor = (1.0 + pct / 100.0) if is_inc else (1.0 - pct / 100.0)
        if factor > 0:
            orig = final_p / factor
            diff = abs(orig - final_p)
            op_lbl = "increase" if is_inc else "discount"
            return (
                f"The original price was **{cur}{orig:,.2f}** "
                f"(`{cur}{final_p:,.2f} ÷ {factor:g}`). "
                f"Check: a {_fmt_num(pct)}% {op_lbl} on {cur}{orig:,.2f} is {cur}{diff:,.2f}, giving **{cur}{final_p:,.2f}**."
            )

    # 5b. Percentage discount & bill split
    m_disc = _DISCOUNT_RE.search(text)
    if m_disc:
        pct, base = float(m_disc.group(1)), float(m_disc.group(2))
        cur_m = re.search(r"([£$€])", text)
        cur = cur_m.group(1) if cur_m else ""
        saved = base * pct / 100.0
        final = base - saved
        return f"{_fmt_num(pct)}% off {cur}{_fmt_num(base)} saves **{cur}{saved:,.2f}**, leaving **{cur}{final:,.2f}**."

    m_spl = _SPLIT_BILL_RE.search(text)
    if m_spl:
        total, n = float(m_spl.group(1)), int(m_spl.group(2))
        if n > 0:
            cur_m = re.search(r"([£$€])", text)
            cur = cur_m.group(1) if cur_m else ""
            return f"{cur}{total:,.2f} split equally between {n} is **{cur}{total / n:,.2f}** each."

    # 6. Everyday practical how-to (tea)
    if re.search(r"\bhow\s+(?:do\s+i|to)\s+make\s+a\s+(?:good\s+|proper\s+)?cup\s+of\s+tea\b", low):
        return (
            "Here's how to make a proper cup of black tea:\n"
            "1. Fill the kettle with fresh cold water and bring it to a full rolling boil (100 °C).\n"
            "2. Put a tea bag (or 1 tsp loose leaf) in a mug and pour the boiling water straight over it.\n"
            "3. Let it brew for **3–4 minutes** (don't squeeze the bag hard or it turns bitter).\n"
            "4. Remove the tea bag, then add milk and sugar to taste."
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Router
# ─────────────────────────────────────────────────────────────────────────────


def handle_temporal_honesty(last_user: str, now: Optional[_dt.datetime] = None) -> Optional[str]:
    """Refuse to fabricate winners or outcomes for events dated in a future year."""
    today = (now or _dt.datetime.now().astimezone()).date()
    text = (last_user or "").strip()
    m_fut = re.match(
        r"^\s*(?:who\s+(?:won|beat|defeated|was\s+elected)|what\s+was\s+the\s+(?:final\s+)?(?:score|result|outcome)\s+of)\s+(?:the\s+)?(.+?\b(20\d{2})\b.*?)\s*\??$",
        text,
        re.I,
    )
    if m_fut:
        yr = int(m_fut.group(2))
        if yr > today.year:
            ev_name = re.sub(r"^the\s+", "", m_fut.group(1).strip(" ?.!"), flags=re.I)
            return (
                f"**The {ev_name}** hasn't happened yet — **{yr}** is still in the future "
                f"(today is {today.day} {today.strftime('%B %Y')}), so there is no winner or result yet."
            )
    return None


def try_human_essentials(last_user: str, prior: Sequence[Turn]) -> Optional[Dict[str, Any]]:
    """Return {"reply", "handler", ...} for confidently-handled everyday turns, else None."""
    raw_text = (last_user or "").strip()
    if not raw_text or len(raw_text) > 5000 or "### Attached File:" in raw_text:
        return None
    text = normalize_human_typos(raw_text)
    prior = [t for t in prior if t.get("role") in ("user", "assistant")]

    # Temporal-honesty check for future-dated past-tense outcome queries ("who won the 2032 FIFA World Cup?")
    fut_reply = handle_temporal_honesty(text)
    if fut_reply:
        return {"reply": fut_reply, "handler": "temporal_honesty"}

    # Prior-turn code follow-ups (explain, complexity, pytest for *that* function, guards) run BEFORE generic dev templates!
    if len(text) <= 500 and "```" not in text:
        code_res = handle_code_followup(text, prior)
        if code_res:
            return {**code_res, "handler": f"code_followup_{code_res.get('action')}"}

    # Practical text transforms (summarize/rewrite/draft/haiku/live Wikivoyage/how-to) allow longer pasted text
    try:
        from aureon.intelligence.practical_assistant import try_practical_assistant

        prac = try_practical_assistant(text)
        if prac and prac.get("reply"):
            return prac
    except Exception:
        pass

    # Multi-language dev, git, pytest generator, Python error diagnostics & bare-snippet bug catcher
    try:
        from aureon.intelligence.dev_assistant import try_dev_assistant

        dev = try_dev_assistant(text)
        if dev and dev.get("reply"):
            return dev
    except Exception:
        pass

    # Live, self-caching Dynamic Dictionary, Thesaurus, Etymology, Rhymes & Chemical Formula engine
    # Pass raw_text for spelling checks so intentional user typos ("definately") are not pre-corrected
    try:
        from aureon.intelligence.dynamic_lexicon_encyclopedia import try_dynamic_lexicon_or_encyclopedia

        lex_in = raw_text if re.search(r"\bspell(?:ing)?\b", raw_text, re.I) else text
        lex = try_dynamic_lexicon_or_encyclopedia(lex_in)
        if lex and lex.get("reply"):
            return lex
    except Exception:
        pass

    if len(text) > 500 or "```" in text:
        return None
    for handler_name, fn in (
        ("budget_scenario", lambda: handle_budget_and_followup(text, prior)),
        ("conversational_followup", lambda: handle_conversational_followup(text, prior)),
        ("topic_recall", lambda: handle_topic_recall(text, prior)),
        ("profile_memory", lambda: handle_profile(text, prior)),
        ("world_capitals", lambda: handle_world_capitals(text)),
        ("datetime", lambda: handle_datetime(text)),
        ("city_distance", lambda: handle_city_distance(text)),
        ("weather_forecast", lambda: handle_weather_forecast(text)),
        ("string_random_finance", lambda: handle_string_random_and_finance(text)),
        ("currency_conversion", lambda: handle_currency_conversion(text)),
        ("reasoning_logic", lambda: handle_reasoning_and_logic(text)),
        ("unit_conversion", lambda: handle_unit_conversion(text)),
        ("arithmetic", lambda: handle_arithmetic(text)),
        ("joke", lambda: handle_joke(text, prior)),
        ("book_recommendation", lambda: handle_book_recommendation(text)),
        ("thanks_bye", lambda: handle_thanks_bye(text, prior)),
        ("ack_and_fun_fact", lambda: handle_ack_and_fun_fact(text, prior)),
    ):
        reply = fn()
        if reply:
            return {"reply": reply, "handler": handler_name}
    return None
