"""Aureon Two-Way Conversation System — Stateful Multi-Turn Dialogue & Voice Engine.

Unifies the repository's existing conversation, memory, perception, grounding,
and speech modules into one bidirectional, stateful, multi-turn system:

  * **Per-peer durable dialogue state:** Built directly on
    ``aureon.queen.conversation_memory.ConversationMemory`` plus structured
    ``PeerConversationState`` (active voice, active dialect, salient entities,
    standing claims, contradiction log, and pending clarifications).
  * **15-dialect + WSD + world-ontology perception:** Every turn flows through
    ``AureonNaturalLanguageMatrix.perceive`` and ``RegionalDialectEngine``.
  * **Cross-turn coreference & anaphora resolution:** Resolves follow-up
    pronouns and deictics (``he``, ``him``, ``his``, ``she``, ``her``, ``it``,
    ``its``, ``that``, ``this``, ``there``, ``they``, ``them``) against prior
    turns, recording exact resolution receipts.
  * **Active two-way clarification:** When a turn depends on an unresolved
    referent or contradicts an earlier statement in the same thread, Aureon
    asks a focused follow-up question, stores ``PendingClarification``, and
    resumes seamlessly on the next turn.
  * **Cross-turn contradiction + live WorldState verification:** Checks new
    claims against earlier claims in the thread via
    ``detect_proposition_contradiction`` (``POLARITY_FLIP``, ``ROLE_REVERSAL``,
    ``ANTONYM_CONFLICT``) AND against ``WorldState`` via
    ``verify_claims_against_world_state`` without ever fabricating offline
    sensors.
  * **Mid-conversation voice & dialect switching:** Supports switching across
    all 6 verified voices and all 15 global dialects mid-thread, plus
    re-rendering the previous reply in a new voice/dialect.
  * **Grounded multi-source reasoning:** Combines ``MeaningResolver`` (math,
    skills, research, recall), safe follow-up arithmetic (``"add 12 to that"``),
    ``LanguageCortex``, and ``HarmonicHumanInterpreter``.
  * **Real speech synthesis & bidirectional transports:** ``espeak-ng``
    22,050 Hz WAV synthesis using the authentic dialect voice, interactive
    REPL, JSONL inbox/outbox, ``ThoughtBus`` pub/sub
    (``conversation.human.utterance`` -> ``conversation.aureon.reply``), and a
    zero-dependency loopback-only HTTP server.

Honesty contract: ``borrowed_model_fallback`` is always ``False``. Zero
fabricated Hz, zero AI slop (``audit_prose``), zero slash-gloss artifacts.
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import io
import json
import operator
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import threading
import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse


def _stdlib_wave():
    import wave as _w
    if hasattr(_w, "open"):
        return _w
    stdlib_path = Path(sysconfig.get_paths()["stdlib"]) / "wave.py"
    spec = importlib.util.spec_from_file_location("_aureon_stdlib_wave", stdlib_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

_THIS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _THIS_DIR.parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from aureon.core.aureon_thought_bus import Thought, get_thought_bus
from aureon.harmonic.real_linguistic_harmonics import (
    compute_prosodic_npvi_and_rhythm,
    compute_vocal_tract_formant_harmonics,
    synthesize_and_measure_speech_modulation_psd,
)
from aureon.intelligence.aureon_anti_slop_gate import audit_prose
from aureon.intelligence.aureon_natural_language_matrix import (
    _DIALECT_VOICE_FRAMES,
    VOICE_PROTOTYPES,
    AureonNaturalLanguageMatrix,
    extract_physical_text_profile,
)
from aureon.intelligence.lexical_semantics_and_pos import count_slash_gloss_artifacts
from aureon.intelligence.regional_dialect_engine import DIALECT_PROFILES
from aureon.intelligence.world_word_semantics import (
    detect_proposition_contradiction,
    verify_claims_against_world_state,
)
from aureon.queen.conversation_memory import ConversationMemory, get_conversation_memory
from aureon.queen.meaning_resolver import (
    MeaningResolver,
    detect_voice_override,
    get_meaning_resolver,
)

try:
    from aureon.autonomous.aureon_harmonic_human_interpreter import (
        AureonHarmonicHumanInterpreter,
    )
except Exception:  # pragma: no cover - optional fallback
    AureonHarmonicHumanInterpreter = None  # type: ignore[assignment,misc]

try:
    from aureon.core.aureon_language_cortex import LanguageCortex
except Exception:  # pragma: no cover - optional fallback
    LanguageCortex = None  # type: ignore[assignment,misc]

try:
    from aureon.queen.world_sense import WorldState, get_world_sense
except Exception:  # pragma: no cover - optional fallback
    WorldState = None  # type: ignore[assignment,misc]
    get_world_sense = None  # type: ignore[assignment]


SCHEMA_VERSION = "aureon.two_way_conversation.v1"
DEFAULT_SESSION_STATE_PATH = _REPO_ROOT / "state" / "two_way_conversation_sessions.json"
DEFAULT_AUDIO_DIR = _REPO_ROOT / "state" / "conversation_audio"
TOPIC_HUMAN_UTTERANCE = "conversation.human.utterance"
TOPIC_AUREON_REPLY = "conversation.aureon.reply"

_MAX_RECENT_CLAIMS = 10
_MAX_CONTRADICTION_LOG = 25
_MAX_ACTIVE_ENTITIES = 12
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

# ---------------------------------------------------------------------------
# Voice & Dialect Override Detection
# ---------------------------------------------------------------------------

_VOICE_ALIASES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bstreet[\s_-]?poet\b", re.I), "street_poet"),
    (re.compile(r"\bworld[\s_-]?correspondent\b|\bglobal[\s_-]?witness\b", re.I), "world_correspondent"),
    (re.compile(r"\bwhitehall[\s_-]?institutional\b|\bwhitehall\b", re.I), "whitehall_institutional"),
    (re.compile(r"\bgangster\b|\bstreet[\s_-]?noir\b", re.I), "gangster"),
    (re.compile(r"\bpoet\b|\blyrical\b", re.I), "poet"),
    (re.compile(r"\bbanksman\b|\bcrane[\s_-]?yard\b", re.I), "banksman"),
]

_DIALECT_ALIASES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(?:ulster[\s_-]?belfast|belfast|ulster)\b", re.I), "ulster_belfast"),
    (re.compile(r"\b(?:dublin[\s_-]?irish|dublin|hiberno)\b", re.I), "dublin_irish"),
    (re.compile(r"\b(?:scottish[\s_-]?ulster[\s_-]?scots|ulster[\s_-]?scots|scottish|scots|glasgow)\b", re.I), "scottish_ulster_scots"),
    (re.compile(r"\b(?:london[\s_-]?mle[\s_-]?cockney|london|cockney|mle)\b", re.I), "london_mle_cockney"),
    (re.compile(r"\b(?:northern[\s_-]?england|northern|yorkshire|scouse|geordie)\b", re.I), "northern_england"),
    (re.compile(r"\b(?:aave[\s_-]?us[\s_-]?street|aave|us\s+street)\b", re.I), "aave_us_street"),
    (re.compile(r"\b(?:jamaican[\s_-]?patois|jamaican|patois)\b", re.I), "jamaican_patois"),
    (re.compile(r"\b(?:aus[\s_-]?nz|australian|aussie|kiwi)\b", re.I), "aus_nz"),
    (re.compile(r"\b(?:nigerian[\s_-]?pidgin|nigerian|pidgin|lagos)\b", re.I), "nigerian_pidgin"),
    (re.compile(r"\b(?:indian[\s_-]?english|indian)\b", re.I), "indian_english"),
    (re.compile(r"\b(?:south[\s_-]?african(?:[\s_-]?english)?|mzansi|joburg)\b", re.I), "south_african_english"),
    (re.compile(r"\b(?:singlish[\s_-]?sea|singlish|singapore)\b", re.I), "singlish_sea"),
    (re.compile(r"\b(?:gaelic[\s_-]?celtic[\s_-]?codeswitch|gaelic|celtic|gaeilge)\b", re.I), "gaelic_celtic_codeswitch"),
    (re.compile(r"\b(?:global[\s_-]?multilingual(?:[\s_-]?idioms)?|multilingual)\b", re.I), "global_multilingual_idioms"),
    (re.compile(r"\b(?:whitehall[\s_-]?corporate)\b", re.I), "whitehall_corporate"),
    (re.compile(r"\b(?:standard[\s_-]?plain|plain\s+english|standard\s+english)\b", re.I), "standard_plain"),
]

_SWITCH_VERB_RE = re.compile(
    r"\b(?:switch(?:\s+to)?|speak(?:\s+in|\s+as|\s+like)?|talk(?:\s+in|\s+as|\s+like)?|"
    r"answer(?:\s+in|\s+as)?|use|keep\s+it|put\s+(?:it|that)\s+in|change\s+(?:voice|dialect)(?:\s+to)?|"
    r"say\s+that\s+again|repeat\s+that)\b",
    re.I,
)
_REPEAT_RE = re.compile(
    r"\b(?:say\s+that\s+again|repeat\s+that|restate\s+that|put\s+that\s+in|tell\s+me\s+that\s+again)\b",
    re.I,
)
_RECALL_RE = re.compile(
    r"\b(?:what\s+did\s+i\s+(?:just\s+)?say|what\s+did\s+we\s+(?:talk|speak)\s+about|"
    r"remind\s+me|what\s+was\s+(?:the|that)\s+(?:number|answer|result|figure|claim)|"
    r"earlier\s+in\s+this\s+chat|from\s+earlier|recall\s+our\s+conversation)\b",
    re.I,
)
_WORLD_CLAIM_RE = re.compile(
    r"\b(?:markets?|wall\s+street|nyse|fear|greed|euphori\w*|panic|vix|volatility|"
    r"solar\s+storm|geomagnetic|kp\s*(?:is|above|over|>)|schumann|geo[\s_-]?risk|"
    r"risk[\s_-]?(?:on|off)|live\s+board|sensors?|world\s+state)\b",
    re.I,
)
_MATH_EXPR_RE = re.compile(
    r"(-?\d+(?:\.\d+)?)\s*(plus|minus|times|divided\s+by|over|[+\-*/xX×÷])\s*(-?\d+(?:\.\d+)?)",
    re.I,
)
_FOLLOWUP_MATH_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("add", re.compile(r"\b(?:add|plus)\s+(-?\d+(?:\.\d+)?)(?:\s+to\s+(?:that|it))?\b", re.I)),
    ("sub", re.compile(r"\b(?:subtract|minus|take)\s+(-?\d+(?:\.\d+)?)(?:\s+from\s+(?:that|it))?\b", re.I)),
    ("mul", re.compile(r"\b(?:multiply(?:\s+(?:that|it))?\s+by|times)\s+(-?\d+(?:\.\d+)?)\b", re.I)),
    ("div", re.compile(r"\b(?:divide(?:\s+(?:that|it))?\s+by|over)\s+(-?\d+(?:\.\d+)?)\b", re.I)),
    ("double", re.compile(r"\bdouble\s+(?:that|it)\b", re.I)),
    ("halve", re.compile(r"\b(?:halve|half)\s+(?:that|it)\b", re.I)),
]
_PRONOUN_TOKEN_RE = re.compile(r"\b(he|him|his|she|her|hers|it|its|that|this|there|they|them|their)\b", re.I)
_EXPLETIVE_IT_RE = re.compile(
    r"\bit(?:'s|\s+is|\s+was|\s+gets?|\s+feels?)\s+"
    r"(?:baltic|cold|warm|hot|freezing|raining|rainy|snowing|dark|late|early|fine|grand|sound|"
    r"clear|sorted|true|false|possible|hard|easy|quiet|loud|fair|calm|okay|ok|alright|good|bad|"
    r"better|worse|raining|dry|wet|windy|foggy|sunny|late|time)\b",
    re.I,
)
_COMMON_NON_ENTITY_NOUNS = frozenset({
    "yes", "no", "aye", "nah", "yeah", "way", "time", "day", "night", "today", "tomorrow",
    "yesterday", "thing", "stuff", "something", "anything", "nothing", "everything",
    "someone", "anyone", "nobody", "everybody", "lot", "bit", "kind", "sort", "way",
    "place", "point", "word", "words", "fact", "facts", "claim", "statement", "record",
    "question", "answer", "result", "number", "figure", "voice", "dialect", "tone",
    "english", "plain", "standard", "first", "second", "one", "ones", "two", "chat",
    "conversation", "turn", "turns", "switch", "check", "live", "board", "tape",
    "meaning", "sense", "truth", "please", "thanks", "thank", "morning", "evening",
})
_PERSON_LEXICAL_HINTS = frozenset({
    "foreman", "banksman", "inspector", "clerk", "captain", "broker", "boss", "oga",
    "pilot", "engineer", "driver", "guard", "worker", "crew", "manager", "director",
    "auditor", "witness", "officer", "skipper", "chef", "judge", "lawyer", "doctor",
    "agent", "trader", "analyst", "minister", "senator", "mayor", "chief", "mate",
    "son", "daughter", "brother", "sister", "father", "mother", "man", "woman", "boy", "girl",
    "liam", "michael", "john", "mary", "sarah", "david", "gary", "sean", "anna", "paul",
    "peter", "james", "emma", "kate", "mark", "tom", "ben", "alex",
})
_PLACE_LOWER_SET = frozenset({
    "belfast", "antrim", "ulster", "dublin", "newgrange", "london", "whitehall",
    "scotland", "europe", "lagos", "nigeria", "mumbai", "delhi", "india", "tokyo",
    "japan", "singapore", "johannesburg", "africa", "nairobi", "kenya", "paris",
    "france", "berlin", "germany", "madrid", "spain", "new york", "glasgow",
    "yorkshire", "liverpool", "manchester", "newcastle", "sydney", "auckland",
    "kingston", "jamaica", "cairo", "dubai", "rome", "oslo", "cork", "galway",
    "derry", "armagh", "quay", "dock", "yard", "harbor", "harbour", "port",
})
_STOP_WORDS = frozenset({
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "at", "by", "for",
    "with", "from", "into", "about", "did", "does", "do", "is", "are", "was", "were", "be",
    "been", "being", "have", "has", "had", "will", "would", "can", "could", "should", "may",
    "might", "must", "not", "no", "yes", "what", "who", "where", "when", "why", "how",
    "which", "my", "your", "our", "me", "you", "we", "us", "i",
})

_SAFE_BINOPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_SAFE_UNARYOPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_eval_arithmetic(expr: str) -> Optional[float]:
    """Evaluate a simple numeric arithmetic expression safely via AST."""
    cleaned = expr.strip()
    if not cleaned or len(cleaned) > 80:
        return None
    if not re.fullmatch(r"[0-9+\-*/().\s]+", cleaned):
        return None
    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError:
        return None

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BINOPS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Div) and abs(right) < 1e-12:
                raise ZeroDivisionError("division by zero")
            return _SAFE_BINOPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_UNARYOPS:
            return _SAFE_UNARYOPS[type(node.op)](_eval(node.operand))
        raise ValueError("unsupported AST node")

    try:
        val = _eval(tree)
    except (ValueError, ZeroDivisionError):
        return None
    return val


def _format_number(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.4f}".rstrip("0").rstrip(".")


def _clean_text_for_tts(text: str) -> str:
    out = re.sub(r"[*_`#>\[\]]+", " ", text or "")
    out = re.sub(r"\s+", " ", out).strip()
    return out


def _sanitize_reply(text: str) -> str:
    """Keep replies clean: collapse whitespace, strip accidental slash-gloss leaks."""
    out = re.sub(r"\s+", " ", (text or "")).strip()
    # Replace accidental word/word gloss patterns with " or " when needed
    out = re.sub(r"\b([A-Za-z]{3,})/([A-Za-z]{3,})\b", r"\1 or \2", out)
    return out


# ---------------------------------------------------------------------------
# Override detection helpers
# ---------------------------------------------------------------------------


def detect_nlm_voice_override(text: str) -> Optional[str]:
    """Detect explicit voice switches across both NLM v3 and MeaningResolver."""
    if not text:
        return None
    low = text.strip().lower()
    if re.search(r"\bkeep\s+it\s+plain\b", low) and not _has_dialect_switch_only(low):
        return "banksman"
    # Direct switch verbs or explicit "as <voice>" / "in <voice> voice"
    has_trigger = bool(
        _SWITCH_VERB_RE.search(low)
        or re.search(r"\bas\s+(?:a\s+|the\s+)?[a-z_ -]+\b", low)
        or re.search(r"\b(?:voice|tone|register)\b", low)
        or low.startswith("/voice ")
    )
    if has_trigger:
        for pat, vid in _VOICE_ALIASES:
            if pat.search(low):
                return vid
    mv = detect_voice_override(text)
    if mv and mv in VOICE_PROTOTYPES:
        return mv
    return None


def _has_dialect_switch_only(low: str) -> bool:
    return bool(re.search(r"\bplain\s+english\b|\bstandard\s+english\b", low))


def detect_dialect_override(text: str) -> Optional[str]:
    """Detect explicit dialect/variety switches across all 15 varieties + standard_plain."""
    if not text:
        return None
    low = text.strip().lower()
    has_trigger = bool(
        _SWITCH_VERB_RE.search(low)
        or re.search(r"\bin\s+(?:the\s+)?[a-z_ -]+(?:\s+dialect|\s+slang|\s+accent|\s+tongue|\s+voice)\b", low)
        or low.startswith("/dialect ")
    )
    if not has_trigger:
        return None
    for pat, did in _DIALECT_ALIASES:
        if pat.search(low):
            return did
    return None


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class PendingClarification:
    """A focused follow-up question Aureon is awaiting an answer to."""

    kind: str  # "ambiguous_referent" | "contradiction_resolution" | "missing_target"
    question: str
    original_utterance: str
    options: list[str] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    created_turn: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PendingClarification:
        return cls(
            kind=str(data.get("kind") or "ambiguous_referent"),
            question=str(data.get("question") or ""),
            original_utterance=str(data.get("original_utterance") or ""),
            options=[str(x) for x in (data.get("options") or [])],
            context=dict(data.get("context") or {}),
            created_turn=int(data.get("created_turn") or 0),
        )


@dataclass
class PeerConversationState:
    """Persistent multi-turn dialogue state for a single peer."""

    peer_id: str
    voice: str = "street_poet"
    dialect: str = "standard_plain"
    dialect_locked: bool = False
    turn_count: int = 0
    active_topic: str = ""
    active_entities: list[str] = field(default_factory=list)
    active_person_entity: str = ""
    active_object_entity: str = ""
    active_place_entity: str = ""
    recent_claims: list[dict[str, Any]] = field(default_factory=list)
    last_reply_meta: dict[str, Any] = field(default_factory=dict)
    pending_clarification: Optional[PendingClarification] = None
    contradiction_log: list[dict[str, Any]] = field(default_factory=list)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "peer_id": self.peer_id,
            "voice": self.voice,
            "dialect": self.dialect,
            "dialect_locked": self.dialect_locked,
            "turn_count": self.turn_count,
            "active_topic": self.active_topic,
            "active_entities": list(self.active_entities),
            "active_person_entity": self.active_person_entity,
            "active_object_entity": self.active_object_entity,
            "active_place_entity": self.active_place_entity,
            "recent_claims": list(self.recent_claims),
            "last_reply_meta": dict(self.last_reply_meta),
            "pending_clarification": (
                self.pending_clarification.to_dict()
                if self.pending_clarification is not None
                else None
            ),
            "contradiction_log": list(self.contradiction_log),
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PeerConversationState:
        pending_raw = data.get("pending_clarification")
        pending = (
            PendingClarification.from_dict(pending_raw)
            if isinstance(pending_raw, Mapping)
            else None
        )
        return cls(
            peer_id=str(data.get("peer_id") or "default"),
            voice=str(data.get("voice") or "street_poet"),
            dialect=str(data.get("dialect") or "standard_plain"),
            dialect_locked=bool(data.get("dialect_locked", False)),
            turn_count=int(data.get("turn_count") or 0),
            active_topic=str(data.get("active_topic") or ""),
            active_entities=[str(x) for x in (data.get("active_entities") or [])],
            active_person_entity=str(data.get("active_person_entity") or ""),
            active_object_entity=str(data.get("active_object_entity") or ""),
            active_place_entity=str(data.get("active_place_entity") or ""),
            recent_claims=[dict(c) for c in (data.get("recent_claims") or []) if isinstance(c, Mapping)],
            last_reply_meta=dict(data.get("last_reply_meta") or {}),
            pending_clarification=pending,
            contradiction_log=[dict(c) for c in (data.get("contradiction_log") or []) if isinstance(c, Mapping)],
            updated_at=float(data.get("updated_at") or time.time()),
        )


@dataclass
class ConversationTurnResult:
    """Complete structured output of one two-way conversation turn."""

    schema: str
    turn_id: str
    peer_id: str
    turn_index: int
    source: str
    heard: str
    resolved_utterance: str
    reply: str
    follow_up_question: Optional[str]
    awaiting_clarification: bool
    voice: str
    dialect: str
    espeak_voice: str
    route: str
    coreference_resolutions: list[dict[str, Any]] = field(default_factory=list)
    cross_turn_contradictions: list[dict[str, Any]] = field(default_factory=list)
    world_alignment: Optional[dict[str, Any]] = None
    perception: dict[str, Any] = field(default_factory=dict)
    knowing_sources: list[str] = field(default_factory=list)
    verification: dict[str, Any] = field(default_factory=dict)
    audio: dict[str, Any] = field(default_factory=dict)
    borrowed_model_fallback: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Real espeak-ng 22,050 Hz WAV synthesis
# ---------------------------------------------------------------------------


def espeak_voice_for_dialect(dialect: str) -> str:
    """Return the authentic espeak-ng voice identifier for a dialect key."""
    if dialect in DIALECT_PROFILES:
        return DIALECT_PROFILES[dialect].espeak_voice
    return "en-gb"


def synthesize_reply_wav(
    text: str,
    *,
    voice: str = "street_poet",
    dialect: str = "standard_plain",
    tts_engine: str = "auto",
    out_dir: Path | None = None,
    filename_stem: str | None = None,
    words_per_minute: int = 160,
    measure_psd: bool = False,
) -> dict[str, Any]:
    """Synthesize a real PCM WAV reply via Kokoro-82M / Piper VITS / espeak-ng."""
    clean = _clean_text_for_tts(text)
    espeak_voice = espeak_voice_for_dialect(dialect)
    if not clean:
        return {"synthesized": False, "espeak_voice": espeak_voice, "error": "empty_text"}

    mode = (tts_engine or "auto").strip().lower()
    if mode != "espeak-ng":
        try:
            from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

            eng = get_neural_audio_engine()
            if (
                (mode == "kokoro" and eng.kokoro_ready())
                or (mode == "piper" and eng.piper_ready())
                or (mode == "auto" and (eng.kokoro_ready() or eng.piper_ready()))
            ):
                neural_res = eng.synthesize(
                    clean,
                    voice=voice,
                    dialect=dialect,
                    engine=mode,
                    out_dir=out_dir,
                    filename_stem=filename_stem,
                )
                if neural_res.get("synthesized"):
                    neural_res.setdefault("espeak_voice", espeak_voice)
                    return neural_res
        except Exception:
            pass

    if shutil.which("espeak-ng") is None:
        return {"synthesized": False, "espeak_voice": espeak_voice, "error": "espeak_ng_unavailable"}

    import tempfile

    try:
        tmp_path: Optional[Path] = None
        if out_dir is not None:
            out_dir = Path(out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            stem = re.sub(r"[^A-Za-z0-9._-]+", "_", filename_stem or f"turn_{int(time.time() * 1000)}")
            out_path = out_dir / f"{stem}.wav"
            wav_path_str: Optional[str] = str(out_path)
            target_path = out_path
        else:
            fd, tmp_name = tempfile.mkstemp(prefix="aureon_tw_", suffix=".wav")
            os.close(fd)
            tmp_path = Path(tmp_name)
            wav_path_str = None
            target_path = tmp_path

        try:
            subprocess.check_call(
                ["espeak-ng", "-v", espeak_voice, "-s", str(words_per_minute), "-w", str(target_path), clean],
                timeout=15,
            )
            wav_bytes = target_path.read_bytes()
            with _stdlib_wave().open(str(target_path), "rb") as wf:
                sample_rate = int(wf.getframerate())
                channels = int(wf.getnchannels())
                sample_width = int(wf.getsampwidth())
                nframes = int(wf.getnframes())
        finally:
            if tmp_path is not None:
                try:
                    tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass

        duration_sec = round(nframes / max(sample_rate, 1), 3)

        phys = extract_physical_text_profile(clean)
        payload: dict[str, Any] = {
            "synthesized": True,
            "engine": "espeak-ng",
            "espeak_voice": espeak_voice,
            "sample_rate_hz": sample_rate,
            "channels": channels,
            "sample_width_bytes": sample_width,
            "nframes": nframes,
            "duration_sec": duration_sec,
            "pcm_bytes_len": len(wav_bytes),
            "wav_path": wav_path_str,
            "mean_f1_hz": round(float(phys.get("mean_f1_hz", 0.0)), 2),
            "vowel_dispersion_bark": round(float(phys.get("vowel_dispersion_bark", 0.0)), 4),
            "npvi": round(float(phys.get("npvi", 0.0)), 2),
        }
        if measure_psd and len(clean) >= 40:
            audio_src = clean if len(clean) >= 240 else (clean + " ") * 3
            payload["modulation_psd"] = synthesize_and_measure_speech_modulation_psd(
                audio_src, voice=espeak_voice, max_chars=1600
            )
        return payload
    except Exception as exc:  # noqa: BLE001
        return {
            "synthesized": False,
            "espeak_voice": espeak_voice,
            "error": str(exc),
        }


# ---------------------------------------------------------------------------
# Voice + Dialect Rendering Helpers
# ---------------------------------------------------------------------------


def _frame_for(dialect: str) -> dict[str, str]:
    key = dialect if dialect in _DIALECT_VOICE_FRAMES else "standard_plain"
    if key == "whitehall_corporate":
        # Avoid echoing euphemism templates by default in ordinary replies
        return _DIALECT_VOICE_FRAMES["standard_plain"]
    return _DIALECT_VOICE_FRAMES[key]


def _style_line(
    kind: str,
    *,
    voice: str,
    dialect: str,
    details: dict[str, Any],
) -> tuple[str, Optional[str]]:
    """Compose a zero-slop, zero-artifact reply + optional follow-up question."""
    df = _frame_for(dialect)
    greet = df["greet"]
    ok_word = df["ok"]
    tag = df["tag"]
    v = voice if voice in VOICE_PROTOTYPES else "street_poet"

    if kind == "ambiguous_referent":
        q = str(details["question"])
        tokens = ", ".join(details.get("tokens") or ["that"])
        if v == "poet":
            reply = f"{greet} those pronouns drift without a face ({tokens}). {q}"
        elif v == "gangster":
            reply = f"{greet} name the target first—no ghosts on the sheet ({tokens}). {q}"
        elif v == "banksman":
            reply = f"{greet} open referent ({tokens}). {q}"
        elif v == "world_correspondent":
            reply = f"{greet} before I log a claim, name the exact referent behind {tokens}. {q}"
        else:
            reply = f"{greet} anchor the name before I lift ({tokens}). {q}"
        return _sanitize_reply(reply), q

    if kind == "contradiction_callout":
        relation = str(details["relation"])
        prior_text = str(details["prior_text"])
        prior_turn = int(details["prior_turn"])
        current_text = str(details["current_text"])
        q = (
            f"Which statement stands on the record: turn {prior_turn} "
            f"(\"{prior_text}\") or your latest turn (\"{current_text}\")?"
        )
        if v == "poet":
            reply = (
                f"{greet} two strokes cut against each other ({relation}). "
                f"Turn {prior_turn} etched \"{prior_text}\", yet this breath says \"{current_text}\". {q}"
            )
        elif v == "gangster":
            reply = (
                f"{greet} hold the gate—{relation} on the tape. "
                f"Turn {prior_turn} put \"{prior_text}\" in ink; now you say \"{current_text}\". {q}"
            )
        elif v == "banksman":
            reply = (
                f"{greet} conflict flagged ({relation}): turn {prior_turn} recorded \"{prior_text}\"; "
                f"this turn states \"{current_text}\". {q}"
            )
        else:
            reply = (
                f"{greet} hold on—I caught a {relation} against turn {prior_turn}. "
                f"Earlier you said \"{prior_text}\", and now you say \"{current_text}\". {q}"
            )
        return _sanitize_reply(reply), q

    if kind == "contradiction_resolved":
        kept = str(details["kept_text"])
        q = "Do you want me to check that claim against live feeds or add another note?"
        if v == "gangster":
            reply = f"{greet} {ok_word}, locked in ink: \"{kept}\". The rival line is struck out. {q}"
        elif v == "poet":
            reply = f"{greet} {ok_word}, the stone keeps one line: \"{kept}\". {q}"
        else:
            reply = f"{greet} {ok_word}, standing claim updated on the record: \"{kept}\". {q}"
        return _sanitize_reply(reply), q

    if kind == "clarification_resolved":
        summary = str(details["summary"])
        ans_bit = str(details.get("answer_note") or "")
        q = "What do you want to check or ask next about this?"
        body = f"{summary}. {ans_bit}" if ans_bit else f"{summary}."
        if v == "gangster":
            reply = f"{greet} {ok_word}, locked: {body} {q}"
        elif v == "poet":
            reply = f"{greet} names hold firm now: {body} {q}"
        else:
            reply = f"{greet} {ok_word}, grounded on the sheet: {body} {q}"
        return _sanitize_reply(reply), q

    if kind == "mode_switch":
        q = "Give me your next line or claim and I will answer in this register."
        if v == "poet":
            reply = f"{greet} voice tuned to The Poet in {dialect.replace('_', ' ')}. Words stay concrete and weighed in ink. {q}"
        elif v == "gangster":
            reply = f"{greet} switched to street noir in {dialect.replace('_', ' ')}. Straight counts, hard edge, zero spin. {q}"
        elif v == "banksman":
            reply = f"{greet} plain three-column truth in {dialect.replace('_', ' ')}. Fact in ink, guess in pencil. {q}"
        elif v == "world_correspondent":
            reply = f"{greet} world correspondent active in {dialect.replace('_', ' ')}. Claims verified against live feeds where present. {q}"
        elif v == "whitehall_institutional":
            reply = f"{greet} formal Whitehall register active for analysis. {q}"
        else:
            reply = f"{greet} {ok_word}, switched to {v.replace('_', ' ')} in {dialect.replace('_', ' ')}, {tag}. {q}"
        return _sanitize_reply(reply), q

    if kind == "math":
        expr = str(details["expr"])
        res = str(details["result"])
        q = "Want to build on that number or check another calculation?"
        if v == "poet":
            reply = f"{greet} {expr} lands cleanly at {res}, carved in ink without drift. {q}"
        elif v == "gangster":
            reply = f"{greet} exact count: {expr} equals {res}. Zero fudge on the sheet. {q}"
        elif v == "banksman":
            reply = f"{greet} measured sum: {expr} = {res}. {q}"
        else:
            reply = f"{greet} {ok_word}, {expr} equals {res}, held clean on the ledger. {q}"
        return _sanitize_reply(reply), q

    if kind == "recall":
        lines = details.get("lines") or []
        last_math = details.get("last_math")
        bits = []
        if lines:
            bits.append("Earlier turns: " + " | ".join(lines[:4]))
        if last_math:
            bits.append(f"Latest figure: {last_math}")
        body = ". ".join(bits) if bits else "This thread has no earlier human lines yet"
        q = "Which turn or figure would you like to revisit?"
        if v == "gangster":
            reply = f"{greet} straight off the tape—{body}. {q}"
        elif v == "poet":
            reply = f"{greet} memory keeps the ledger open: {body}. {q}"
        else:
            reply = f"{greet} here is what we logged: {body}. {q}"
        return _sanitize_reply(reply), q

    if kind == "coreference_answer":
        resolved = str(details["resolved"])
        refs = str(details["refs"])
        is_q = bool(details.get("is_question", False))
        if is_q:
            q = "Can you share the signed receipt or confirm who verified it?"
            if v == "gangster":
                reply = (
                    f"{greet} reading your line as \"{resolved}\" ({refs}). "
                    f"No signed witness sits in our log yet, so I mark it unverified in pencil. {q}"
                )
            elif v == "poet":
                reply = (
                    f"{greet} I hear \"{resolved}\" ({refs}). "
                    f"Ink holds no proof of that mark yet, so doubt keeps the margin open. {q}"
                )
            else:
                reply = (
                    f"{greet} I resolved that to \"{resolved}\" ({refs}). "
                    f"No signed confirmation is on the ledger yet. {q}"
                )
        else:
            q = "Should I keep that in ink as a standing claim or check it against live records?"
            if v == "gangster":
                reply = f"{greet} {ok_word}, logged \"{resolved}\" ({refs}). {q}"
            elif v == "poet":
                reply = f"{greet} noted on the sheet: \"{resolved}\" ({refs}). {q}"
            else:
                reply = f"{greet} {ok_word}, I logged \"{resolved}\" ({refs}). {q}"
        return _sanitize_reply(reply), q

    # Default grounded conversational response
    summary = str(details.get("summary") or "")
    if summary and summary[0].isupper() and not summary.startswith(("I ", "I'", "BTC", "World")):
        summary = summary[0].lower() + summary[1:]
    q = str(details.get("follow_up") or "What angle do you want to test next?")
    if v == "poet":
        reply = f"{greet} {summary} {q}"
    elif v == "gangster":
        reply = f"{greet} {ok_word}, {summary} {q}"
    else:
        reply = f"{greet} {summary} {q}"
    return _sanitize_reply(reply), q


# ---------------------------------------------------------------------------
# Core System
# ---------------------------------------------------------------------------


class AureonTwoWayConversationSystem:
    """Unified, stateful, bidirectional conversation system for Aureon-OS."""

    def __init__(
        self,
        *,
        conversation_memory: ConversationMemory | None = None,
        meaning_resolver: MeaningResolver | None = None,
        matrix: AureonNaturalLanguageMatrix | None = None,
        language_cortex: Any = None,
        human_interpreter: Any = None,
        world_sense: Any = None,
        allow_live_world_sense: bool = False,
        command_handler: Optional[Callable[[str, str], dict[str, Any]]] = None,
        thought_bus: Any = None,
        session_state_path: Path | None = DEFAULT_SESSION_STATE_PATH,
        audio_output_dir: Path | None = None,
        default_voice: str = "street_poet",
        default_dialect: str = "standard_plain",
        default_tts_engine: str = "auto",
        use_meaning_resolver: bool = True,
    ) -> None:
        self._lock = threading.RLock()
        self.default_voice = default_voice if default_voice in VOICE_PROTOTYPES else "street_poet"
        self.default_dialect = default_dialect if default_dialect in _DIALECT_VOICE_FRAMES else "standard_plain"
        self.default_tts_engine = (default_tts_engine or "auto").strip().lower()
        self.allow_live_world_sense = bool(allow_live_world_sense)
        self.use_meaning_resolver = bool(use_meaning_resolver)
        self.audio_output_dir = Path(audio_output_dir) if audio_output_dir is not None else None
        self.session_state_path = Path(session_state_path) if session_state_path is not None else None

        if conversation_memory is not None:
            self.memory = conversation_memory
        elif self.session_state_path is not None:
            mem_path = str(self.session_state_path.parent / "conversation_memory.json")
            self.memory = ConversationMemory(persist_path=mem_path, autoload=True)
        else:
            self.memory = ConversationMemory(persist_path=None, autoload=False)

        self.meaning_resolver = meaning_resolver
        self.matrix = matrix or AureonNaturalLanguageMatrix()
        self.language_cortex = language_cortex
        self.human_interpreter = human_interpreter
        if self.human_interpreter is None and AureonHarmonicHumanInterpreter is not None:
            try:
                self.human_interpreter = AureonHarmonicHumanInterpreter()
            except Exception:  # pragma: no cover
                self.human_interpreter = None
        self.world_sense = world_sense
        self.command_handler = command_handler
        self.thought_bus = thought_bus or get_thought_bus()
        self._bus_attached = False
        self._sessions: dict[str, PeerConversationState] = {}
        self._load_sessions()

    # ── Session persistence ──────────────────────────────────────────────────

    def _get_session(self, peer_id: str) -> PeerConversationState:
        pid = (peer_id or "").strip() or "default"
        sess = self._sessions.get(pid)
        if sess is None:
            sess = PeerConversationState(
                peer_id=pid,
                voice=self.default_voice,
                dialect=self.default_dialect,
            )
            self._sessions[pid] = sess
        return sess

    def _load_sessions(self) -> None:
        if self.session_state_path is None or not self.session_state_path.exists():
            return
        try:
            raw = json.loads(self.session_state_path.read_text(encoding="utf-8"))
            if isinstance(raw, Mapping):
                for pid, item in raw.items():
                    if isinstance(item, Mapping):
                        self._sessions[str(pid)] = PeerConversationState.from_dict(item)
        except Exception:
            pass

    def _save_sessions(self) -> None:
        if self.session_state_path is None:
            return
        try:
            self.session_state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {pid: sess.to_dict() for pid, sess in self._sessions.items()}
            self.session_state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def session_summary(self, peer_id: str = "default") -> dict[str, Any]:
        with self._lock:
            sess = self._get_session(peer_id)
            turns = self.memory.recent(sess.peer_id, n=20)
            return {
                "schema": SCHEMA_VERSION,
                "session": sess.to_dict(),
                "memory_turn_count": len(turns),
                "recent_facts": self.memory.recent_facts(sess.peer_id, n=12),
                "borrowed_model_fallback": False,
            }

    def reset_session(self, peer_id: str = "default") -> dict[str, Any]:
        with self._lock:
            pid = (peer_id or "").strip() or "default"
            self._sessions.pop(pid, None)
            self.memory.clear(pid)
            self._save_sessions()
            return {"ok": True, "peer_id": pid, "reset": True}

    # ── Entity extraction & coreference ──────────────────────────────────────

    def _extract_entities(self, utterance: str, perception: Mapping[str, Any]) -> dict[str, Any]:
        """Extract person, object, and place anchors from WSD + ontology."""
        wsd = perception.get("word_sense_disambiguation") or {}
        ont = perception.get("world_ontology") or {}
        places = [
            str(p.get("canonical") or "")
            for p in (ont.get("places") or [])
            if isinstance(p, Mapping) and p.get("canonical")
        ]
        # Catch lower-case curated place anchors even if ontology skipped them
        low_words = re.findall(r"[a-z]+", utterance.lower())
        for w in low_words:
            if w in _PLACE_LOWER_SET and w.title() not in places and w not in {"quay", "dock", "yard", "port", "harbor", "harbour"}:
                places.append(w.title())

        persons: list[str] = []
        objects: list[str] = []
        if isinstance(wsd, list):
            tokens = wsd
        elif isinstance(wsd, Mapping):
            tokens = list(wsd.get("tokens") or [])
        else:
            tokens = []

        # Build word -> domain map from ontology concepts
        domain_by_lemma: dict[str, str] = {}
        hyper_by_lemma: dict[str, list[str]] = {}
        for concept in (ont.get("concepts") or []):
            if isinstance(concept, Mapping):
                lem = str(concept.get("lemma") or concept.get("word") or "").lower()
                if lem:
                    domain_by_lemma[lem] = str(concept.get("world_domain") or "")
                    hyper_by_lemma[lem] = [str(h).lower() for h in (concept.get("hypernyms") or [])]

        # Extract noun spans for concrete multi-word objects like "girder ledger"
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if not isinstance(tok, Mapping):
                i += 1
                continue
            word = str(tok.get("word") or tok.get("token") or "")
            low = word.lower()
            lemma = str(tok.get("lemma") or low).lower()
            pos = str(tok.get("penn_pos") or tok.get("pos") or tok.get("coarse_pos") or "")
            if (
                pos in ("NN", "NNS", "NNP", "NNPS", "NOUN")
                and low not in _COMMON_NON_ENTITY_NOUNS
                and low not in _STOP_WORDS
                and len(low) >= 2
                and re.fullmatch(r"[a-z][a-z'-]*", low)
            ):
                if low in _PLACE_LOWER_SET:
                    if low.title() not in places:
                        places.append(low.title())
                    i += 1
                    continue
                dom = domain_by_lemma.get(lemma, "")
                hypers = hyper_by_lemma.get(lemma, [])
                is_person = (
                    low in _PERSON_LEXICAL_HINTS
                    or lemma in _PERSON_LEXICAL_HINTS
                    or dom == "PERSON_SOCIAL_CULTURE"
                    or any("person" in h or "worker" in h or "leader" in h for h in hypers)
                )
                if is_person:
                    persons.append(word if pos in ("NNP", "NNPS") else low)
                else:
                    # Compound noun capture (e.g. "girder ledger")
                    phrase = low
                    j = i + 1
                    while j < len(tokens):
                        nxt = tokens[j]
                        if not isinstance(nxt, Mapping):
                            break
                        nw = str(nxt.get("word") or nxt.get("token") or "").lower()
                        npos = str(nxt.get("penn_pos") or nxt.get("pos") or nxt.get("coarse_pos") or "")
                        if (
                            npos in ("NN", "NNS", "NOUN")
                            and nw not in _COMMON_NON_ENTITY_NOUNS
                            and nw not in _STOP_WORDS
                            and nw not in _PLACE_LOWER_SET
                            and nw not in _PERSON_LEXICAL_HINTS
                            and re.fullmatch(r"[a-z][a-z'-]*", nw)
                        ):
                            phrase = f"{phrase} {nw}"
                            j += 1
                        else:
                            break
                    if phrase not in objects:
                        objects.append(phrase)
                    i = j
                    continue
            i += 1

        # Fallback regex for simple "the <adj/noun> <noun>" if WSD token format varied
        if not persons and not objects:
            for m in re.finditer(r"\b(?:the|a|an|my|our)\s+([a-z]{3,}(?:\s+[a-z]{3,})?)\b", utterance.lower()):
                cand = m.group(1).strip()
                parts = [p for p in cand.split() if p not in _COMMON_NON_ENTITY_NOUNS and p not in _STOP_WORDS]
                if not parts:
                    continue
                if any(p in _PERSON_LEXICAL_HINTS for p in parts):
                    persons.append(next(p for p in parts if p in _PERSON_LEXICAL_HINTS))
                elif all(p not in _PLACE_LOWER_SET for p in parts):
                    objects.append(" ".join(parts))

        return {"persons": persons, "objects": objects, "places": places}

    def _update_entities(self, sess: PeerConversationState, extracted: dict[str, Any]) -> None:
        persons = extracted.get("persons") or []
        objects = extracted.get("objects") or []
        places = extracted.get("places") or []
        if persons:
            sess.active_person_entity = str(persons[-1])
        if objects:
            sess.active_object_entity = str(objects[-1])
        if places:
            sess.active_place_entity = str(places[-1])
        for item in list(persons) + list(objects) + list(places):
            if item and item not in sess.active_entities:
                sess.active_entities.append(item)
        sess.active_entities = sess.active_entities[-_MAX_ACTIVE_ENTITIES:]
        if sess.active_object_entity:
            sess.active_topic = sess.active_object_entity
        elif sess.active_place_entity:
            sess.active_topic = sess.active_place_entity

    def _resolve_coreference(
        self,
        utterance: str,
        sess: PeerConversationState,
    ) -> tuple[str, list[dict[str, Any]], list[str]]:
        """Resolve pronouns/deictics against session entities; flag unresolved ones."""
        text = utterance
        # Skip expletive weather / dummy "it" phrases
        is_expletive_it = bool(_EXPLETIVE_IT_RE.search(text))
        resolutions: list[dict[str, Any]] = []
        unresolved: list[str] = []

        # Don't treat "say that again" / "what did I say" / "add 12 to that" as missing referent
        is_meta_or_math = bool(
            _REPEAT_RE.search(text)
            or _RECALL_RE.search(text)
            or any(p.search(text) for _, p in _FOLLOWUP_MATH_PATTERNS)
            or _SWITCH_VERB_RE.search(text)
        )
        if is_meta_or_math:
            return text, resolutions, unresolved

        matches = list(_PRONOUN_TOKEN_RE.finditer(text))
        if not matches:
            return text, resolutions, unresolved

        # Apply replacements from right to left so indices stay valid
        chars = text
        for m in reversed(matches):
            tok = m.group(1)
            low = tok.lower()
            # Ignore demonstratives acting as determiners ("that ledger", "this claim")
            after = text[m.end():].lstrip()
            if low in ("that", "this") and re.match(r"^[A-Za-z]{2,}\b", after):
                nxt_word = re.match(r"^([A-Za-z]+)", after).group(1).lower()  # type: ignore[union-attr]
                if nxt_word not in _STOP_WORDS and nxt_word not in {"did", "was", "is", "are", "were", "in", "on", "at", "there", "here"}:
                    continue

            if low in ("it", "its") and is_expletive_it:
                continue

            replacement = ""
            if low in ("he", "him", "she", "her"):
                replacement = sess.active_person_entity
            elif low in ("his", "hers"):
                replacement = f"{sess.active_person_entity}'s" if sess.active_person_entity else ""
            elif low == "it":
                replacement = f"the {sess.active_object_entity}" if sess.active_object_entity else ""
            elif low == "its":
                replacement = f"the {sess.active_object_entity}'s" if sess.active_object_entity else ""
            elif low in ("that", "this"):
                if sess.active_object_entity:
                    replacement = f"the {sess.active_object_entity}"
                elif sess.recent_claims:
                    replacement = f"\"{sess.recent_claims[-1]['decoded_text']}\""
            elif low == "there":
                replacement = f"in {sess.active_place_entity}" if sess.active_place_entity else ""
            elif low in ("they", "them"):
                replacement = sess.active_person_entity or (
                    f"the {sess.active_object_entity}" if sess.active_object_entity else ""
                )
            elif low == "their":
                base = sess.active_person_entity or sess.active_object_entity
                replacement = f"{base}'s" if base else ""

            if replacement:
                # Preserve capitalization at sentence start
                if tok[0].isupper() and replacement[0].islower():
                    rep_surface = replacement[0].upper() + replacement[1:]
                else:
                    rep_surface = replacement
                chars = chars[:m.start()] + rep_surface + chars[m.end():]
                resolutions.append({
                    "token": low,
                    "resolved_to": replacement,
                    "source_turn": max(1, sess.turn_count),
                })
            else:
                # Avoid flagging plain trailing question tags like "so it is"
                if low == "it" and re.search(r"\bso it (?:is|was|did|does)\b", text, re.I):
                    continue
                if low not in unresolved:
                    unresolved.append(low)

        resolutions.reverse()
        return chars, resolutions, unresolved

    # ── Pending clarification handling ───────────────────────────────────────

    def _resolve_pending_clarification(
        self,
        utterance: str,
        sess: PeerConversationState,
        perception: Mapping[str, Any],
    ) -> Optional[dict[str, Any]]:
        pending = sess.pending_clarification
        if pending is None:
            return None

        extracted = self._extract_entities(utterance, perception)
        self._update_entities(sess, extracted)

        if pending.kind == "ambiguous_referent":
            # Only resolve if the user actually supplied at least one entity
            if not (extracted["persons"] or extracted["objects"] or extracted["places"]):
                return None
            orig = pending.original_utterance
            resolved_orig, refs, _still_missing = self._resolve_coreference(orig, sess)
            sess.pending_clarification = None
            bits = []
            if sess.active_person_entity:
                bits.append(f"person={sess.active_person_entity}")
            if sess.active_object_entity:
                bits.append(f"object={sess.active_object_entity}")
            if sess.active_place_entity:
                bits.append(f"place={sess.active_place_entity}")
            summary = f"linked {', '.join(bits)}"
            ans_note = (
                f"Returning to \"{orig}\", I now read it as \"{resolved_orig}\" "
                f"and hold no signed confirmation yet."
            )
            return {
                "route": "clarification_resolved",
                "resolved_utterance": resolved_orig,
                "coreference_resolutions": refs,
                "style_kind": "clarification_resolved",
                "details": {"summary": summary, "answer_note": ans_note},
            }

        if pending.kind == "contradiction_resolution":
            low = utterance.lower()
            prior_text = str(pending.context.get("prior_text") or "")
            current_text = str(pending.context.get("current_text") or "")
            if re.search(r"\b(first|earlier|previous|former|1st|turn\s+\d+)\b", low):
                kept = prior_text
            elif re.search(r"\b(second|latest|new|newer|current|latter|2nd|last)\b", low):
                kept = current_text
            else:
                # Treat the user's restatement directly as the canonical standing claim
                kept = utterance.strip()
            sess.recent_claims = [
                c for c in sess.recent_claims
                if c.get("decoded_text") not in (prior_text, current_text)
            ]
            sess.recent_claims.append({
                "turn": sess.turn_count,
                "raw_text": kept,
                "decoded_text": kept,
                "standing": True,
            })
            sess.recent_claims = sess.recent_claims[-_MAX_RECENT_CLAIMS:]
            sess.pending_clarification = None
            return {
                "route": "contradiction_resolved",
                "resolved_utterance": utterance,
                "coreference_resolutions": [],
                "style_kind": "contradiction_resolved",
                "details": {"kept_text": kept},
            }

        sess.pending_clarification = None
        return None

    # ── Math helpers ─────────────────────────────────────────────────────────

    def _try_math(self, utterance: str, prior_facts: Mapping[str, Any]) -> Optional[dict[str, Any]]:
        low = utterance.strip().lower()
        # 1. Follow-up arithmetic referencing previous math result ("add 12 to that")
        prev_val_raw = prior_facts.get("last_math_result")
        if prev_val_raw is not None:
            try:
                prev_num = float(str(prev_val_raw))
            except ValueError:
                prev_num = None
            if prev_num is not None:
                for op_name, pat in _FOLLOWUP_MATH_PATTERNS:
                    m = pat.search(low)
                    if not m:
                        continue
                    prev_s = _format_number(prev_num)
                    if op_name == "double":
                        expr = f"{prev_s} * 2"
                    elif op_name == "halve":
                        expr = f"{prev_s} / 2"
                    else:
                        operand = m.group(1)
                        sym = {"add": "+", "sub": "-", "mul": "*", "div": "/"}[op_name]
                        expr = f"{prev_s} {sym} {operand}"
                    res = _safe_eval_arithmetic(expr)
                    if res is not None:
                        return {"expr": expr, "result": _format_number(res), "follow_up": True}

        # 2. Direct inline arithmetic ("What is 17 * 24?")
        m = _MATH_EXPR_RE.search(utterance)
        if m:
            a, op_tok, b = m.group(1), m.group(2).lower().strip(), m.group(3)
            op_map = {
                "+": "+", "plus": "+",
                "-": "-", "minus": "-",
                "*": "*", "x": "*", "×": "*", "times": "*",
                "/": "/", "÷": "/", "over": "/", "divided by": "/",
            }
            sym = op_map.get(re.sub(r"\s+", " ", op_tok))
            if sym:
                expr = f"{a} {sym} {b}"
                res = _safe_eval_arithmetic(expr)
                if res is not None:
                    return {"expr": expr, "result": _format_number(res), "follow_up": False}
        return None

    # ── World state helper ───────────────────────────────────────────────────

    def _resolve_world_state(self, world_state: Any) -> Any:
        if world_state is not None:
            return world_state
        if self.allow_live_world_sense:
            ws_provider = self.world_sense
            if ws_provider is None and get_world_sense is not None:
                try:
                    ws_provider = get_world_sense()
                except Exception:
                    ws_provider = None
            if ws_provider is not None:
                try:
                    return ws_provider.snapshot()
                except Exception:
                    return None
        return None

    # ── Main bidirectional turn entry point ──────────────────────────────────

    def converse(
        self,
        utterance: str,
        *,
        peer_id: str = "default",
        source: str = "text",
        world_state: Any = None,
        system_state: Mapping[str, Any] | None = None,
        voice: str | None = None,
        dialect: str | None = None,
        synthesize_audio: bool = False,
        tts_engine: str | None = None,
    ) -> ConversationTurnResult:
        """Process one bidirectional conversation turn and update peer state."""
        with self._lock:
            raw = (utterance or "").strip()
            sess = self._get_session(peer_id)
            sess.turn_count += 1
            sess.updated_at = time.time()
            turn_id = f"turn_{uuid.uuid4().hex[:10]}"

            # Explicit per-call overrides (optional)
            if voice and voice in VOICE_PROTOTYPES:
                sess.voice = voice
            if dialect and dialect in _DIALECT_VOICE_FRAMES:
                sess.dialect = dialect
                sess.dialect_locked = True

            # Record human turn into shared ConversationMemory
            self.memory.record(
                sess.peer_id,
                "human",
                raw,
                meta={"source": source, "turn_index": sess.turn_count, "turn_id": turn_id},
            )

            # Perceive across 15 dialects + WSD + ontology + speech act
            eff_world = self._resolve_world_state(world_state)
            perception = self.matrix.perceive(raw, world_state=eff_world)
            d_info = perception["dialect_analysis"]
            decoded = str(d_info.get("decoded_canonical_english") or raw)

            # Auto-adopt detected regional dialect unless explicitly locked
            detected_var = str(d_info.get("primary_variety") or "standard_plain")
            if (
                not sess.dialect_locked
                and detected_var in _DIALECT_VOICE_FRAMES
                and detected_var != "whitehall_corporate"
                and d_info.get("is_dialect_rich")
            ):
                sess.dialect = detected_var

            # Detect mid-conversation voice/dialect switches & repeat requests
            new_voice = detect_nlm_voice_override(raw)
            new_dialect = detect_dialect_override(raw)
            is_repeat = bool(_REPEAT_RE.search(raw))
            switched = False
            if new_voice and new_voice in VOICE_PROTOTYPES:
                sess.voice = new_voice
                switched = True
            if new_dialect and new_dialect in _DIALECT_VOICE_FRAMES:
                sess.dialect = new_dialect
                sess.dialect_locked = True
                switched = True

            knowing_sources: list[str] = ["natural_language_matrix", "conversation_memory"]
            prior_facts = self.memory.recent_facts(sess.peer_id, n=12)
            facts_to_save: dict[str, Any] = {}
            coref_refs: list[dict[str, Any]] = []
            cross_contradictions: list[dict[str, Any]] = []
            world_alignment: Optional[dict[str, Any]] = None
            resolved_utterance = raw
            route = "dialogue"
            reply = ""
            follow_up: Optional[str] = None
            awaiting_clarification = False

            # 1. Repeat / re-render previous reply in new voice/dialect
            if is_repeat and sess.last_reply_meta.get("text"):
                df = _frame_for(sess.dialect)
                prev_text = str(sess.last_reply_meta["text"])
                # Re-frame concisely in the requested voice/dialect without losing facts
                core_body = re.sub(
                    r"^(?:Bout ye,|Story horse,|Hullo, ken this:|Wagwan bruv,|Ey up our kid,|"
                    r"Real talk,|Wah gwaan bredrin,|Mate,|For the record,|How far oga,|"
                    r"Listen yaar,|Howzit bru,|Listen up,|Dia duit a chara,|Sin filtro,|Listen,)\s*",
                    "",
                    prev_text,
                ).strip()
                if sess.voice == "poet":
                    reply = _sanitize_reply(f"{df['greet']} hear it again, carved clean: {core_body}")
                elif sess.voice == "gangster":
                    reply = _sanitize_reply(f"{df['greet']} same truth, sharper cut: {core_body}")
                elif sess.voice == "banksman":
                    reply = _sanitize_reply(f"{df['greet']} plain repeat for the sheet: {core_body}")
                else:
                    reply = _sanitize_reply(f"{df['greet']} {core_body}")
                follow_up = "Does that phrasing fit, or do you want another register?"
                route = "repeat_rerender"
                knowing_sources.append("last_reply_rerender")

            # 2. Pure voice/dialect switch (no additional substantive claim/question)
            elif switched and not _WORLD_CLAIM_RE.search(raw) and not _MATH_EXPR_RE.search(raw):
                reply, follow_up = _style_line(
                    "mode_switch",
                    voice=sess.voice,
                    dialect=sess.dialect,
                    details={},
                )
                route = "mode_switch"

            # 3. Check pending clarification resolution from previous turn
            elif sess.pending_clarification is not None and (
                resolved_pending := self._resolve_pending_clarification(raw, sess, perception)
            ) is not None:
                route = resolved_pending["route"]
                resolved_utterance = resolved_pending["resolved_utterance"]
                coref_refs = resolved_pending["coreference_resolutions"]
                reply, follow_up = _style_line(
                    resolved_pending["style_kind"],
                    voice=sess.voice,
                    dialect=sess.dialect,
                    details=resolved_pending["details"],
                )
                knowing_sources.append("clarification_resolver")

            # 4. Math & follow-up arithmetic
            elif (math_hit := self._try_math(raw, prior_facts)) is not None:
                route = "followup_math" if math_hit["follow_up"] else "math"
                facts_to_save["last_math_expr"] = math_hit["expr"]
                facts_to_save["last_math_result"] = math_hit["result"]
                reply, follow_up = _style_line(
                    "math",
                    voice=sess.voice,
                    dialect=sess.dialect,
                    details=math_hit,
                )
                knowing_sources.append("safe_math")

            # 5. Conversation memory recall ("what did I say earlier?")
            elif _RECALL_RE.search(raw):
                route = "memory_recall"
                turns = self.memory.recent(sess.peer_id, n=12)
                human_lines = [
                    f"T{t.meta.get('turn_index', '?')}: \"{t.text}\""
                    for t in turns
                    if t.role == "human" and t.text != raw
                ]
                last_math = (
                    f"{prior_facts['last_math_expr']} = {prior_facts['last_math_result']}"
                    if prior_facts.get("last_math_result") is not None
                    else None
                )
                reply, follow_up = _style_line(
                    "recall",
                    voice=sess.voice,
                    dialect=sess.dialect,
                    details={"lines": human_lines[-4:], "last_math": last_math},
                )
                knowing_sources.append("conversation_memory_recall")

            # 6. Explicit live WorldState verification for world/market/sensor claims
            elif _WORLD_CLAIM_RE.search(decoded) and (
                eff_world is not None or self.allow_live_world_sense or "live board" in raw.lower() or "sensor" in raw.lower()
            ):
                route = "world_state_check"
                w_resp = self.matrix.compose_world_grounded_response(
                    raw,
                    world_state=eff_world,
                    system_state=system_state,
                    voice=sess.voice,
                    dialect=sess.dialect,
                )
                world_alignment = w_resp.get("world_alignment")
                reply = _sanitize_reply(str(w_resp.get("response") or ""))
                if world_alignment and world_alignment.get("contradictions"):
                    follow_up = "Do you want to inspect the underlying feed or keep the live reading on the ledger?"
                    route = "world_state_contradiction"
                elif world_alignment and world_alignment.get("status") == "UNVERIFIED_OFFLINE":
                    follow_up = "Connect a live sensor feed or supply a verified reading to resolve this."
                    route = "world_state_offline"
                else:
                    follow_up = "Want me to compare this against another place or earlier claim?"
                knowing_sources.append("world_state_verifier")
                extracted = self._extract_entities(raw, perception)
                self._update_entities(sess, extracted)

            # 7. Coreference, cold-start ambiguity ask, contradiction check & grounded dialogue
            else:
                # Resolve pronouns against EXISTING session entities first
                resolved_text, coref_refs, unresolved = self._resolve_coreference(raw, sess)
                resolved_utterance = resolved_text

                # Extract any newly named entities in this turn
                extracted = self._extract_entities(raw, perception)

                # If utterance relies on unresolved pronouns and introduces no replacement entity
                if unresolved and not (extracted["persons"] or extracted["objects"] or extracted["places"]):
                    options = []
                    if any(t in ("he", "him", "his", "she", "her", "hers", "they", "them", "their") for t in unresolved):
                        options.append("name the person")
                    if any(t in ("it", "its", "that", "this") for t in unresolved):
                        options.append("name the object or claim")
                    if "there" in unresolved:
                        options.append("name the place")
                    q = "Who or what are you referring to?"
                    if "name the person" in options and "name the object or claim" in options:
                        q = "Who is the person and which object or document do you mean?"
                    elif "name the person" in options:
                        q = "Which person are you referring to?"
                    elif "name the place" in options:
                        q = "Which place do you mean?"
                    elif "name the object or claim" in options:
                        q = "Which object, file, or claim do you mean?"

                    sess.pending_clarification = PendingClarification(
                        kind="ambiguous_referent",
                        question=q,
                        original_utterance=raw,
                        options=options,
                        context={"unresolved_tokens": unresolved},
                        created_turn=sess.turn_count,
                    )
                    awaiting_clarification = True
                    route = "clarification_request"
                    reply, follow_up = _style_line(
                        "ambiguous_referent",
                        voice=sess.voice,
                        dialect=sess.dialect,
                        details={"tokens": unresolved, "question": q},
                    )
                else:
                    # Update entities after resolving pronouns
                    self._update_entities(sess, extracted)

                    # Check cross-turn contradictions on declarative statements
                    speech_act = str((perception.get("speech_act") or {}).get("primary_act") or "")
                    is_question = raw.endswith("?") or speech_act in ("QUESTION", "REQUEST", "DIRECTIVE")
                    if not is_question and not coref_refs and sess.recent_claims:
                        for prior in reversed(sess.recent_claims):
                            rel_info = detect_proposition_contradiction(
                                str(prior["decoded_text"]),
                                decoded,
                            )
                            rel = str(rel_info.get("relation") or "UNRELATED")
                            if rel in ("POLARITY_FLIP", "ROLE_REVERSAL", "ANTONYM_CONFLICT"):
                                entry = {
                                    "relation": rel,
                                    "confidence": float(rel_info.get("confidence") or 0.0),
                                    "explanation": str(rel_info.get("explanation") or ""),
                                    "prior_turn": int(prior["turn"]),
                                    "prior_text": str(prior["decoded_text"]),
                                    "current_turn": sess.turn_count,
                                    "current_text": decoded,
                                }
                                cross_contradictions.append(entry)
                                sess.contradiction_log.append(entry)
                                sess.contradiction_log = sess.contradiction_log[-_MAX_CONTRADICTION_LOG:]
                                break

                    if cross_contradictions:
                        top_c = cross_contradictions[0]
                        sess.pending_clarification = PendingClarification(
                            kind="contradiction_resolution",
                            question=(
                                f"Which statement stands: turn {top_c['prior_turn']} "
                                f"or turn {sess.turn_count}?"
                            ),
                            original_utterance=raw,
                            options=["keep the first statement", "keep the latest statement"],
                            context=top_c,
                            created_turn=sess.turn_count,
                        )
                        awaiting_clarification = True
                        route = "contradiction_detected"
                        knowing_sources.append("cross_turn_contradiction_checker")
                        reply, follow_up = _style_line(
                            "contradiction_callout",
                            voice=sess.voice,
                            dialect=sess.dialect,
                            details=top_c,
                        )
                    elif coref_refs:
                        ref_desc = ", ".join(f"{r['token']}->{r['resolved_to']}" for r in coref_refs)
                        route = "coreference_dialogue"
                        knowing_sources.append("coreference_resolver")
                        reply, follow_up = _style_line(
                            "coreference_answer",
                            voice=sess.voice,
                            dialect=sess.dialect,
                            details={
                                "resolved": resolved_utterance,
                                "refs": ref_desc,
                                "is_question": is_question,
                            },
                        )
                        if not is_question:
                            sess.recent_claims.append({
                                "turn": sess.turn_count,
                                "raw_text": raw,
                                "decoded_text": resolved_utterance,
                                "standing": True,
                            })
                            sess.recent_claims = sess.recent_claims[-_MAX_RECENT_CLAIMS:]
                    else:
                        # Optional MeaningResolver consultation for research/skills/vault when enabled
                        mr_note = ""
                        if self.use_meaning_resolver and self.meaning_resolver is not None:
                            try:
                                kb = self.meaning_resolver.resolve(
                                    raw,
                                    peer_id=sess.peer_id,
                                    conversation_memory=self.memory,
                                )
                                knowing_sources.extend(kb.sources_consulted)
                                if kb.direct_reply:
                                    mr_note = kb.direct_reply
                                elif kb.skills:
                                    mr_note = f"Matching skills: {', '.join(kb.skills[:3])}."
                                elif kb.research:
                                    title = kb.research[0].get("title") or kb.research[0].get("path") or "research note"
                                    mr_note = f"Found reference in {title}."
                            except Exception:
                                mr_note = ""

                        # Optional LanguageCortex / command fallback check
                        if mr_note:
                            summary = mr_note
                            route = "meaning_resolver"
                        elif d_info.get("is_dialect_rich") and decoded.lower() != raw.lower():
                            summary = f"I read your {sess.dialect.replace('_', ' ')} line cleanly as \"{decoded}\"."
                            route = "dialect_dialogue"
                        elif not is_question:
                            summary = f"Logged your statement on the record: \"{decoded}\"."
                            route = "statement_logged"
                            sess.recent_claims.append({
                                "turn": sess.turn_count,
                                "raw_text": raw,
                                "decoded_text": decoded,
                                "standing": True,
                            })
                            sess.recent_claims = sess.recent_claims[-_MAX_RECENT_CLAIMS:]
                        else:
                            # If optional command handler is wired and explicitly asked, let it note status
                            summary = f"I hear your question: \"{decoded}\"."
                            if sess.active_entities:
                                summary += f" Active context tracks {', '.join(sess.active_entities[-3:])}."
                            route = "grounded_question"

                        reply, follow_up = _style_line(
                            "default",
                            voice=sess.voice,
                            dialect=sess.dialect,
                            details={
                                "summary": summary,
                                "follow_up": (
                                    "Should I check that against live records or refine it further?"
                                    if not is_question
                                    else "Give me the exact figure, source, or file if you want a hard check."
                                ),
                            },
                        )

            # Guarantee zero slop & zero slash-gloss artifacts
            reply = _sanitize_reply(reply)
            slop_check = audit_prose(reply)
            if slop_check.violation_count > 0 or count_slash_gloss_artifacts(reply) > 0:
                df = _frame_for(sess.dialect)
                reply = _sanitize_reply(f"{df['greet']} noted on the ledger. What detail should we verify next?")

            verification = self.matrix.verify_utterance_against_target(
                reply,
                voice=sess.voice,
                dialect=sess.dialect,
                synthesize_audio=False,
            )

            audio_info: dict[str, Any] = {"synthesized": False, "espeak_voice": espeak_voice_for_dialect(sess.dialect)}
            if synthesize_audio:
                audio_info = synthesize_reply_wav(
                    reply,
                    voice=sess.voice,
                    dialect=sess.dialect,
                    tts_engine=tts_engine or self.default_tts_engine,
                    out_dir=self.audio_output_dir,
                    filename_stem=f"{sess.peer_id}_t{sess.turn_count:02d}_{sess.dialect}",
                )

            # Persist Aureon turn into ConversationMemory + session state
            self.memory.record(
                sess.peer_id,
                f"aureon:{sess.voice}",
                reply,
                meta={
                    "turn_id": turn_id,
                    "turn_index": sess.turn_count,
                    "route": route,
                    "dialect": sess.dialect,
                    "voice": sess.voice,
                    "awaiting_clarification": awaiting_clarification,
                },
                facts=facts_to_save,
            )
            sess.last_reply_meta = {
                "turn_id": turn_id,
                "turn_index": sess.turn_count,
                "text": reply,
                "voice": sess.voice,
                "dialect": sess.dialect,
                "route": route,
            }
            self._save_sessions()

            result = ConversationTurnResult(
                schema=SCHEMA_VERSION,
                turn_id=turn_id,
                peer_id=sess.peer_id,
                turn_index=sess.turn_count,
                source=source,
                heard=raw,
                resolved_utterance=resolved_utterance,
                reply=reply,
                follow_up_question=follow_up,
                awaiting_clarification=awaiting_clarification,
                voice=sess.voice,
                dialect=sess.dialect,
                espeak_voice=espeak_voice_for_dialect(sess.dialect),
                route=route,
                coreference_resolutions=coref_refs,
                cross_turn_contradictions=cross_contradictions,
                world_alignment=world_alignment,
                perception={
                    "primary_variety": d_info.get("primary_variety"),
                    "decoded_canonical_english": decoded,
                    "is_dialect_rich": bool(d_info.get("is_dialect_rich")),
                    "speech_act": (perception.get("speech_act") or {}).get("primary_act"),
                    "detected_register": perception.get("detected_register"),
                },
                knowing_sources=sorted(set(knowing_sources)),
                verification={
                    "voice": verification.get("voice"),
                    "dialect": verification.get("dialect"),
                    "status": verification.get("status"),
                    "slop_violations": int(verification["physical_acoustics"]["slop_violations"]),
                    "slash_gloss_artifacts": int(verification["physical_acoustics"]["slash_gloss_artifacts"]),
                    "monosyllabic_ratio": verification["physical_acoustics"]["monosyllabic_ratio"],
                    "plosive_attack_density": verification["physical_acoustics"]["plosive_attack_density"],
                    "vowel_dispersion_bark": verification["physical_acoustics"]["vowel_dispersion_bark"],
                    "npvi": verification["physical_acoustics"]["npvi"],
                },
                audio=audio_info,
                borrowed_model_fallback=False,
            )

            # Publish outbound turn event on ThoughtBus
            if self.thought_bus is not None:
                try:
                    self.thought_bus.publish(
                        Thought(
                            source="aureon_two_way_conversation",
                            topic=TOPIC_AUREON_REPLY,
                            payload={
                                "turn_id": result.turn_id,
                                "peer_id": result.peer_id,
                                "turn_index": result.turn_index,
                                "route": result.route,
                                "voice": result.voice,
                                "dialect": result.dialect,
                                "reply": result.reply,
                                "awaiting_clarification": result.awaiting_clarification,
                                "contradictions": len(result.cross_turn_contradictions),
                                "coreferences": len(result.coreference_resolutions),
                            },
                        )
                    )
                except Exception:
                    pass

            return result

    def converse_audio(
        self,
        audio_path: Path | str,
        *,
        peer_id: str = "default",
        voice: str | None = None,
        dialect: str | None = None,
        tts_engine: str | None = None,
        out_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Full voice-to-voice turn: Audio -> Silero VAD -> Faster-Whisper STT -> Aureon -> Neural TTS WAV."""
        from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

        return get_neural_audio_engine().round_trip_audio_turn(
            audio_path,
            self,
            peer_id=peer_id,
            voice=voice,
            dialect=dialect,
            tts_engine=tts_engine or self.default_tts_engine,
            out_dir=out_dir or self.audio_output_dir,
        )

    # ── Bidirectional transports ─────────────────────────────────────────────

    def attach_thought_bus(self) -> bool:
        """Subscribe to inbound human utterances on ThoughtBus and auto-reply."""
        if self._bus_attached or self.thought_bus is None:
            return False

        def _on_human_thought(thought: Any) -> None:
            payload = getattr(thought, "payload", None) or {}
            text = str(payload.get("text") or "").strip()
            if not text:
                return
            peer_id = str(payload.get("peer_id") or "thought_bus")
            self.converse(
                text,
                peer_id=peer_id,
                source="thought_bus",
                voice=payload.get("voice"),
                dialect=payload.get("dialect"),
                world_state=payload.get("world_state"),
                synthesize_audio=bool(payload.get("synthesize_audio", False)),
            )

        self.thought_bus.subscribe(TOPIC_HUMAN_UTTERANCE, _on_human_thought)
        self._bus_attached = True
        return True

    def process_jsonl_inbox(
        self,
        inbox_path: Path,
        outbox_path: Path,
        *,
        cursor_path: Path | None = None,
    ) -> dict[str, Any]:
        """Process new JSONL lines from inbox_path and append turn replies to outbox_path."""
        inbox_path = Path(inbox_path)
        outbox_path = Path(outbox_path)
        outbox_path.parent.mkdir(parents=True, exist_ok=True)
        if not inbox_path.exists():
            return {"processed": 0, "replies": []}

        start_line = 0
        if cursor_path is not None and Path(cursor_path).exists():
            try:
                start_line = int(Path(cursor_path).read_text(encoding="utf-8").strip() or "0")
            except ValueError:
                start_line = 0

        lines = inbox_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        replies: list[dict[str, Any]] = []
        last_line = start_line
        with outbox_path.open("a", encoding="utf-8") as out:
            for idx, line in enumerate(lines, start=1):
                if idx <= start_line:
                    continue
                last_line = idx
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    item = json.loads(stripped)
                    if not isinstance(item, Mapping):
                        item = {"text": stripped}
                except json.JSONDecodeError:
                    item = {"text": stripped}
                text = str(item.get("text") or "").strip()
                if not text:
                    continue
                turn = self.converse(
                    text,
                    peer_id=str(item.get("peer_id") or "jsonl_inbox"),
                    source=str(item.get("source") or "jsonl_inbox"),
                    voice=item.get("voice"),
                    dialect=item.get("dialect"),
                    world_state=item.get("world_state"),
                    synthesize_audio=bool(item.get("synthesize_audio", False)),
                )
                d = turn.to_dict()
                out.write(json.dumps(d) + "\n")
                replies.append(d)

        if cursor_path is not None:
            cp = Path(cursor_path)
            cp.parent.mkdir(parents=True, exist_ok=True)
            cp.write_text(str(last_line), encoding="utf-8")
        return {"processed": len(replies), "last_line": last_line, "replies": replies}

    # ── Verified 8-turn multi-turn proof demo ────────────────────────────────

    def run_demo(
        self,
        *,
        synthesize_audio: bool = True,
        audio_dir: Path | None = None,
        audit_out: Path | None = None,
    ) -> dict[str, Any]:
        """Execute an 8-turn two-way conversation proof covering all capabilities."""
        demo_peer = "demo_two_way_v1"
        old_audio_dir = self.audio_output_dir
        if audio_dir is not None:
            self.audio_output_dir = Path(audio_dir)
        elif synthesize_audio and self.audio_output_dir is None:
            self.audio_output_dir = DEFAULT_AUDIO_DIR / "demo"

        self.reset_session(demo_peer)

        synthetic_world = {
            "fear_greed": 18,
            "fear_greed_label": "extreme fear",
            "vix": 31.4,
            "kp_index": 6.5,
            "market_regime": "risk_off",
            "market_hours_open": False,
            "sources_ok": ["financial", "space_weather"],
        }

        script: list[tuple[str, dict[str, Any]]] = [
            ("Did he sign it?", {}),
            ("The foreman and the girder ledger in Belfast.", {}),
            ("Did he stamp it there?", {}),
            ("The foreman signed the girder ledger.", {}),
            ("The foreman did not sign the girder ledger.", {}),
            ("Keep the latest statement.", {}),
            ("Switch to gangster in London.", {}),
            ("Check the live board: markets are calm and greedy.", {"world_state": synthetic_world}),
            ("What is 17 * 24?", {}),
            ("Add 12 to that.", {}),
            ("Say that again as poet.", {}),
            ("What did I say earlier?", {}),
        ]

        turns: list[dict[str, Any]] = []
        try:
            for msg, kw in script:
                res = self.converse(
                    msg,
                    peer_id=demo_peer,
                    source="demo",
                    synthesize_audio=synthesize_audio,
                    **kw,
                )
                turns.append(res.to_dict())
        finally:
            self.audio_output_dir = old_audio_dir

        summary = {
            "schema": SCHEMA_VERSION,
            "turn_count": len(turns),
            "peer_id": demo_peer,
            "total_slop_violations": sum(int(t["verification"]["slop_violations"]) for t in turns),
            "total_slash_gloss_artifacts": sum(int(t["verification"]["slash_gloss_artifacts"]) for t in turns),
            "wav_synthesized_count": sum(1 for t in turns if t["audio"].get("synthesized")),
            "clarification_asks": sum(1 for t in turns if t["awaiting_clarification"]),
            "coreference_hits": sum(len(t["coreference_resolutions"]) for t in turns),
            "cross_turn_contradictions_caught": sum(len(t["cross_turn_contradictions"]) for t in turns),
            "world_contradictions_caught": sum(
                1 for t in turns if (t.get("world_alignment") or {}).get("contradictions")
            ),
            "routes": [t["route"] for t in turns],
            "turns": turns,
            "borrowed_model_fallback": False,
            "aureon_7b_loopback_note": (
                "Offline CPU mode: GaryLeckey/aureon-7b CUDA weights at 127.0.0.1:11435/v1 "
                "are not mounted on this VM; zero third-party model fallback used."
            ),
        }

        if audit_out is not None:
            out_path = Path(audit_out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary

    # ── Interactive CLI REPL ─────────────────────────────────────────────────

    def run_repl(
        self,
        *,
        peer_id: str = "repl_user",
        voice: str | None = None,
        dialect: str | None = None,
        synthesize_audio: bool = False,
    ) -> int:
        sess = self._get_session(peer_id)
        if voice and voice in VOICE_PROTOTYPES:
            sess.voice = voice
        if dialect and dialect in _DIALECT_VOICE_FRAMES:
            sess.dialect = dialect
            sess.dialect_locked = True
        print(
            f"Aureon Two-Way Conversation REPL (peer={peer_id}, voice={sess.voice}, "
            f"dialect={sess.dialect}). Commands: /voice <id>, /dialect <id>, /state, /history, /reset, /quit"
        )
        while True:
            try:
                line = input("you> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting.")
                return 0
            if not line:
                continue
            if line in ("/quit", "/exit"):
                return 0
            if line == "/state":
                print(json.dumps(self.session_summary(peer_id), indent=2))
                continue
            if line == "/history":
                for t in self.memory.recent(peer_id, n=20):
                    print(f"[{t.role}] {t.text}")
                continue
            if line == "/reset":
                self.reset_session(peer_id)
                print("Session reset.")
                continue
            if line.startswith("/voice "):
                cand = line.split(" ", 1)[1].strip()
                if cand in VOICE_PROTOTYPES:
                    sess.voice = cand
                    self._save_sessions()
                    print(f"Voice set to: {cand}")
                else:
                    print(f"Unknown voice. Options: {', '.join(VOICE_PROTOTYPES)}")
                continue
            if line.startswith("/dialect "):
                cand = line.split(" ", 1)[1].strip()
                if cand in _DIALECT_VOICE_FRAMES:
                    sess.dialect = cand
                    sess.dialect_locked = True
                    self._save_sessions()
                    print(f"Dialect set to: {cand}")
                else:
                    print(f"Unknown dialect. Options: {', '.join(_DIALECT_VOICE_FRAMES)}")
                continue

            turn = self.converse(line, peer_id=peer_id, source="repl", synthesize_audio=synthesize_audio)
            print(f"aureon[{turn.voice}|{turn.dialect}|{turn.route}]> {turn.reply}")
            if turn.audio.get("wav_path"):
                print(f"  audio: {turn.audio['wav_path']} ({turn.audio['duration_sec']}s @ {turn.audio['sample_rate_hz']}Hz)")


# ---------------------------------------------------------------------------
# Zero-Dependency Loopback HTTP Server
# ---------------------------------------------------------------------------


def create_conversation_http_server(
    system: AureonTwoWayConversationSystem,
    host: str = "127.0.0.1",
    port: int = 0,
) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP/JSON server for two-way conversation turns."""
    if host not in _LOOPBACK_HOSTS:
        raise ValueError(f"Refusing non-loopback bind host: {host!r}")

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, payload: Mapping[str, Any]) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0 or length > 65536:
                return {}
            body = self.rfile.read(length)
            data = json.loads(body.decode("utf-8"))
            return dict(data) if isinstance(data, Mapping) else {}

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/api/conversation/health":
                self._send_json(200, {
                    "ok": True,
                    "schema": SCHEMA_VERSION,
                    "espeak_ng_available": shutil.which("espeak-ng") is not None,
                    "borrowed_model_fallback": False,
                })
                return
            if parsed.path == "/api/conversation/session":
                qs = parse_qs(parsed.query)
                peer_id = (qs.get("peer_id") or ["default"])[0]
                self._send_json(200, system.session_summary(peer_id))
                return
            self._send_json(404, {"ok": False, "error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            try:
                body = self._read_json()
            except json.JSONDecodeError:
                self._send_json(400, {"ok": False, "error": "invalid_json"})
                return

            if parsed.path == "/api/conversation/turn":
                text = str(body.get("text") or "").strip()
                if not text:
                    self._send_json(400, {"ok": False, "error": "empty_text"})
                    return
                turn = system.converse(
                    text,
                    peer_id=str(body.get("peer_id") or "http_client"),
                    source="http_loopback",
                    voice=body.get("voice"),
                    dialect=body.get("dialect"),
                    world_state=body.get("world_state"),
                    system_state=body.get("system_state"),
                    synthesize_audio=bool(body.get("synthesize_audio", False)),
                    tts_engine=body.get("tts_engine"),
                )
                self._send_json(200, turn.to_dict())
                return

            if parsed.path == "/api/conversation/reset":
                peer_id = str(body.get("peer_id") or "http_client")
                self._send_json(200, system.reset_session(peer_id))
                return

            self._send_json(404, {"ok": False, "error": "not_found"})

    return ThreadingHTTPServer((host, port), _Handler)


# ---------------------------------------------------------------------------
# Singleton & CLI
# ---------------------------------------------------------------------------

_SYSTEM_SINGLETON: Optional[AureonTwoWayConversationSystem] = None
_SINGLETON_LOCK = threading.Lock()


def get_two_way_conversation_system(**kwargs: Any) -> AureonTwoWayConversationSystem:
    """Return a shared singleton unless custom constructor kwargs are supplied."""
    global _SYSTEM_SINGLETON
    if kwargs:
        return AureonTwoWayConversationSystem(**kwargs)
    with _SINGLETON_LOCK:
        if _SYSTEM_SINGLETON is None:
            _SYSTEM_SINGLETON = AureonTwoWayConversationSystem()
        return _SYSTEM_SINGLETON


def main() -> int:
    parser = argparse.ArgumentParser(description="Aureon Two-Way Conversation System")
    parser.add_argument("--repl", action="store_true", help="Start interactive multi-turn REPL")
    parser.add_argument("--say", type=str, default="", help="Process one conversation turn")
    parser.add_argument("--audio-in", type=str, default="", help="Voice-to-voice turn from input audio file")
    parser.add_argument("--peer", type=str, default="cli_user", help="Peer/session ID")
    parser.add_argument("--voice", type=str, default="", help="Voice prototype override")
    parser.add_argument("--dialect", type=str, default="", help="Dialect variety override")
    parser.add_argument("--tts-engine", type=str, default="auto", choices=["auto", "kokoro", "piper", "espeak-ng"], help="TTS synthesis backend")
    parser.add_argument("--synthesize-audio", action="store_true", help="Synthesize WAV reply output")
    parser.add_argument("--demo", action="store_true", help="Run the multi-turn proof demo")
    parser.add_argument("--audit-out", type=str, default="", help="Write demo JSON receipt to this path")
    parser.add_argument("--serve", action="store_true", help="Serve loopback HTTP API")
    parser.add_argument("--port", type=int, default=8765, help="Loopback HTTP port")
    args = parser.parse_args()

    sys_obj = AureonTwoWayConversationSystem(default_tts_engine=args.tts_engine)

    if args.audio_in:
        from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

        out = get_neural_audio_engine().round_trip_audio_turn(
            Path(args.audio_in),
            sys_obj,
            peer_id=args.peer,
            voice=args.voice or None,
            dialect=args.dialect or None,
            tts_engine=args.tts_engine,
        )
        print(json.dumps(out, indent=2))
        return 0

    if args.demo:
        audit_path = Path(args.audit_out) if args.audit_out else None
        out = sys_obj.run_demo(
            synthesize_audio=True,
            audit_out=audit_path,
        )
        print(json.dumps({
            "schema": out["schema"],
            "turn_count": out["turn_count"],
            "total_slop_violations": out["total_slop_violations"],
            "total_slash_gloss_artifacts": out["total_slash_gloss_artifacts"],
            "wav_synthesized_count": out["wav_synthesized_count"],
            "clarification_asks": out["clarification_asks"],
            "coreference_hits": out["coreference_hits"],
            "cross_turn_contradictions_caught": out["cross_turn_contradictions_caught"],
            "world_contradictions_caught": out["world_contradictions_caught"],
            "routes": out["routes"],
            "audit_out": str(audit_path) if audit_path else None,
        }, indent=2))
        return 0

    if args.serve:
        srv = create_conversation_http_server(sys_obj, host="127.0.0.1", port=args.port)
        print(f"Aureon Two-Way Conversation API listening on http://127.0.0.1:{srv.server_address[1]}")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            srv.server_close()
        return 0

    if args.say:
        res = sys_obj.converse(
            args.say,
            peer_id=args.peer,
            source="cli",
            voice=args.voice or None,
            dialect=args.dialect or None,
            synthesize_audio=args.synthesize_audio,
            tts_engine=args.tts_engine,
        )
        print(json.dumps(res.to_dict(), indent=2))
        return 0

    if args.repl:
        return sys_obj.run_repl(
            peer_id=args.peer,
            voice=args.voice or None,
            dialect=args.dialect or None,
            synthesize_audio=args.synthesize_audio,
        )

    print(json.dumps(sys_obj.session_summary(args.peer), indent=2))
    return 0


__all__ = [
    "SCHEMA_VERSION",
    "TOPIC_HUMAN_UTTERANCE",
    "TOPIC_AUREON_REPLY",
    "PendingClarification",
    "PeerConversationState",
    "ConversationTurnResult",
    "AureonTwoWayConversationSystem",
    "create_conversation_http_server",
    "detect_dialect_override",
    "detect_nlm_voice_override",
    "espeak_voice_for_dialect",
    "get_two_way_conversation_system",
    "synthesize_reply_wav",
]

if __name__ == "__main__":
    raise SystemExit(main())
