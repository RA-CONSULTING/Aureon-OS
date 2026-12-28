#!/usr/bin/env python3
"""
World- and phonetically-grounded interpretation layer for human voice/text commands.

Replaces raw substring heuristics and hardcoded Solfeggio Hz placeholders with:
  * Real CMUdict stressed vocal-tract F1 formant mean (Hz) for ``resonance_band_hz``.
  * Whole-token pronoun checks (fixes the substring bug where words like
    ``bitcoin``, ``audit``, ``profit``, ``limit``, or ``write`` falsely matched
    ``"it"`` and triggered ``contextual_reference``).
  * 15-variety global dialect decoding via ``RegionalDialectEngine``.
  * Pragmatic speech-act, polarity, and WordNet world-domain extraction via
    ``world_word_semantics``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List

# Legacy compatibility exports ONLY — never used to fabricate resonance_band_hz.
LOVE_FREQUENCY = 528.0
QUEEN_FREQUENCY = 963.0
EARTH_FREQUENCY = 7.83

_DEICTIC_PRONOUNS = frozenset({"that", "it", "there", "this", "those", "these"})
_POLITE_MARKERS = frozenset({"help", "please", "kindly", "abeg"})
_URGENT_PHRASES = (
    "stop now",
    "stop immediately",
    "emergency",
    "urgent",
    "immediately",
    "abeg stop",
    "halt",
    "mayday",
)
_META_PHRASES = ("what do you understand", "what did you hear", "explain", "think")
_EXPLORE_TOKENS = frozenset({"search", "find", "inspect", "open", "read", "check", "audit"})
_DESKTOP_TOKENS = frozenset({"click", "press", "move", "type", "enter"})


@dataclass
class HarmonicInterpretation:
    transcript: str
    tone: str
    intent_energy: str
    coherence: float
    urgency: float
    resonance_band_hz: float
    tags: List[str]
    dialect: str = "standard_plain"
    speech_act: str = "FACTUAL_ASSERTION"
    polarity: str = "AFFIRMATIVE"
    world_domains: List[str] = field(default_factory=list)
    decoded_text: str = ""

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def _measure_real_f1_hz(text: str) -> float:
    """Measure real CMUdict stressed vocal-tract F1 formant mean (Hz)."""
    if not text:
        return 520.0
    try:
        from aureon.harmonic.real_linguistic_harmonics import (
            compute_vocal_tract_formant_harmonics,
            transcribe_text_prosody,
        )
        sylls, bare_phones, _cov = transcribe_text_prosody(text)
        form = compute_vocal_tract_formant_harmonics(sylls, bare_phones)
        f1 = float(form.get("mean_f1_hz", 0.0) or 0.0)
        return round(f1, 2) if f1 > 0.0 else 520.0
    except Exception:  # noqa: BLE001
        return 520.0


class HarmonicHumanInterpreter:
    """Interpret spoken or typed commands across 15 global varieties with real F1 acoustics."""

    def interpret(self, transcript: str) -> HarmonicInterpretation:
        text = (transcript or "").strip()
        lower = text.lower()

        dialect = "standard_plain"
        decoded = text
        speech_act = "FACTUAL_ASSERTION"
        polarity = "AFFIRMATIVE"
        world_domains: List[str] = []
        act_urgency = 0.20
        token_lowers: set[str] = set()
        dialect_info: Dict[str, object] | None = None

        try:
            from aureon.intelligence.regional_dialect_engine import RegionalDialectEngine
            d_res = RegionalDialectEngine().analyze_and_decode(text)
            dialect_info = d_res
            dialect = str(d_res.get("primary_variety") or "standard_plain")
            decoded = str(d_res.get("decoded_canonical_english") or text)
        except Exception:  # noqa: BLE001
            pass

        dec_lower = decoded.lower()

        try:
            from aureon.intelligence.lexical_semantics_and_pos import tag_and_lemmatize
            toks = tag_and_lemmatize(decoded)
            token_lowers = {t["lower"] for t in toks}
        except Exception:  # noqa: BLE001
            token_lowers = {w.strip(".,!?;:\"'()") for w in dec_lower.split() if w.strip()}

        try:
            from aureon.intelligence.world_word_semantics import (
                classify_speech_act,
                extract_semantic_frames,
                ground_words_in_world_ontology,
            )
            frames = extract_semantic_frames(text, dialect_info=dialect_info)
            if frames:
                polarity = str(frames[0].get("polarity") or "AFFIRMATIVE")
            act = classify_speech_act(text, frames=frames, dialect_info=dialect_info)
            speech_act = str(act.get("primary_act") or "FACTUAL_ASSERTION")
            act_urgency = float(act.get("urgency", 0.20) or 0.20)
            ont = ground_words_in_world_ontology(decoded)
            world_domains = list(ont.get("world_domains") or [])
        except Exception:  # noqa: BLE001
            pass

        tags: List[str] = []
        coherence = 0.72
        urgency = max(0.25, act_urgency)
        band = _measure_real_f1_hz(decoded or text)
        tone = "steady"
        intent_energy = "directive"

        if (token_lowers & _POLITE_MARKERS) or "can you" in dec_lower or "could you" in dec_lower:
            tone = "collaborative"
            tags.append("polite")
            coherence += 0.05

        is_urgent = (
            any(p in dec_lower or p in lower for p in _URGENT_PHRASES)
            or ("stop" in token_lowers and ("now" in token_lowers or speech_act == "IMPERATIVE_COMMAND"))
            or (speech_act == "WARNING_RISK" and act_urgency >= 0.85)
        )
        if is_urgent:
            tone = "urgent"
            intent_energy = "protective"
            urgency = max(urgency, 0.90 if ("emergency" in dec_lower or "urgent" in dec_lower or "stop now" in dec_lower) else 0.85)
            tags.append("safety")

        if any(phrase in dec_lower for phrase in _META_PHRASES):
            if tone != "urgent":
                tone = "reflective"
                intent_energy = "meta"
            tags.append("meta")

        if token_lowers & _EXPLORE_TOKENS:
            tags.append("exploration")
            coherence += 0.04

        if token_lowers & _DESKTOP_TOKENS:
            tags.append("desktop")
            if intent_energy != "protective":
                intent_energy = "actuation"

        # Whole-token pronoun check — NEVER substring-match 'it' inside 'bitcoin'/'audit'/'profit'!
        if token_lowers & _DEICTIC_PRONOUNS:
            tags.append("contextual_reference")
            coherence -= 0.12

        if dialect != "standard_plain":
            tags.append(f"dialect:{dialect}")

        if len(text.split()) <= 2:
            coherence -= 0.10
            tags.append("short_utterance")

        coherence = max(0.0, min(1.0, coherence))
        if coherence >= 0.82:
            tags.append("clear_resonance")
        elif coherence <= 0.55:
            tags.append("clarification_needed")

        return HarmonicInterpretation(
            transcript=text,
            tone=tone,
            intent_energy=intent_energy,
            coherence=round(coherence, 4),
            urgency=round(min(1.0, urgency), 2),
            resonance_band_hz=band,
            tags=tags,
            dialect=dialect,
            speech_act=speech_act,
            polarity=polarity,
            world_domains=world_domains,
            decoded_text=decoded,
        )
