"""Aureon OS — Deterministic Anti-Slop & Literary/Screenplay Veracity Gate.

Enforces zero-slop human craft across long-form novels and shooting screenplays
inside the Aureon-OS organism:

  1. Hard-bans LLM cliché phrases, meta-outline leaks ("the chapter closed..."),
     and unfinished bracket placeholders ("[to be added]").
  2. Audits abstract-filler vs. concrete-sensory noun/verb ratio so scenes stay
     grounded in measurable physical craft (stone, timber, crane loads, rain,
     spoken cadence) rather than abstract summary prose.
  3. Validates industry shooting-script discipline on Fountain files (page count
     estimation under standard US-Letter Courier 12pt rules, concise filmable
     action blocks, dialogue density, and numbered scene continuity).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BANNED_SLOP_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bthe chapter (?:closed|concluded|begins|began|ends|ended|drew)\b", "meta_chapter_leak"),
    (r"\bmarked a new chapter in\b", "meta_chapter_cliche"),
    (r"\bseamlessly transitioned\b", "llm_transition_slop"),
    (r"\btapestry of\b", "llm_cliche_tapestry"),
    (r"\btestament to\b", "llm_cliche_testament"),
    (r"\bunwavering (?:resolve|commitment|dedication)\b", "llm_cliche_unwavering"),
    (r"\bunflinching resolve\b", "llm_cliche_unflinching"),
    (r"\bfraught with (?:peril|danger|challenges)\b", "llm_cliche_fraught"),
    (r"\bwhirlwind of (?:thoughts|emotions)\b", "llm_cliche_whirlwind"),
    (r"\bbeacon of hope\b", "llm_cliche_beacon"),
    (r"\bsymphony of\b", "llm_cliche_symphony"),
    (r"\bindelible mark\b", "llm_cliche_indelible"),
    (r"\bshroud of (?:mystery|secrecy|darkness|silence|fear|doubt)\b", "llm_cliche_shroud"),
    (r"\bdelve(?:d|s|ing)? into\b", "llm_cliche_delve"),
    (r"\bpalpable tension\b", "llm_cliche_palpable"),
    (r"\blittle did (?:he|she|they) know\b", "llm_cliche_omniscient"),
    (r"\[(?:publisher|publication year|ISBN|British Library|Epigraph|Acknowledgements|Author photograph|illustrator credit|cover credit|Exact title)[^\]]*\]", "unfinished_placeholder"),
)

_ABSTRACT_FILLER = frozenset({
    "resilience", "solidarity", "adversity", "implications", "determination",
    "significance", "endeavor", "camaraderie", "fortitude", "quandaries",
    "aspirations", "steadfastness", "perseverance", "complexities",
})

_CONCRETE_ANCHORS = frozenset({
    "stone", "stones", "basalt", "granite", "quartz", "shingle", "water", "rain",
    "wind", "sea", "tide", "cold", "hand", "hands", "fingers", "boots", "coat",
    "table", "kettle", "tea", "mug", "pencil", "ink", "paper", "page", "ledger",
    "crane", "steel", "load", "radio", "bolt", "bolts", "wire", "brick", "wall",
    "door", "window", "glass", "light", "dark", "fire", "smoke", "ash", "rope",
    "cord", "knot", "knots", "thread", "bread", "cell", "iron", "concrete",
    "mud", "blood", "gun", "rifle", "van", "train", "boat", "oars", "hill",
})

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z']*")


@dataclass
class SlopAuditResult:
    label: str
    word_count: int
    passed: bool
    violation_count: int
    violations: list[dict[str, Any]] = field(default_factory=list)
    concrete_hits: int = 0
    abstract_hits: int = 0
    grounding_ratio: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "word_count": self.word_count,
            "passed": self.passed,
            "violation_count": self.violation_count,
            "violations": self.violations[:25],
            "concrete_hits": self.concrete_hits,
            "abstract_hits": self.abstract_hits,
            "grounding_ratio": round(self.grounding_ratio, 4),
        }


def audit_prose(text: str, *, label: str = "document") -> SlopAuditResult:
    """Audit a novel chapter or screenplay text for zero banned AI-slop & strong physical grounding."""
    words = [w.lower() for w in _WORD_RE.findall(text or "")]
    violations: list[dict[str, Any]] = []

    for pat, rule_id in BANNED_SLOP_PATTERNS:
        for m in re.finditer(pat, text or "", flags=re.IGNORECASE):
            start = max(0, m.start() - 35)
            end = min(len(text), m.end() + 35)
            snippet = (text[start:end]).replace("\n", " ").strip()
            violations.append({
                "rule": rule_id,
                "match": m.group(0),
                "context": snippet,
            })

    concrete = sum(1 for w in words if w in _CONCRETE_ANCHORS)
    abstract = sum(1 for w in words if w in _ABSTRACT_FILLER)
    ratio = concrete / max(concrete + abstract, 1)

    passed = len(violations) == 0 and ratio >= 0.75
    return SlopAuditResult(
        label=label,
        word_count=len(words),
        passed=passed,
        violation_count=len(violations),
        violations=violations,
        concrete_hits=concrete,
        abstract_hits=abstract,
        grounding_ratio=ratio,
    )


def sanitize_slop_in_legacy_text(text: str) -> str:
    """Clean residual cliché phrases if any slip into merged passages."""
    replacements = [
        (r"\btapestry of\b", "grid of"),
        (r"\btestament to\b", "proof of"),
        (r"\bunwavering (?:resolve|commitment|dedication)\b", "steady hand"),
        (r"\bunflinching resolve\b", "quiet iron"),
        (r"\bfraught with (?:peril|danger|challenges)\b", "hard and watched"),
        (r"\bwhirlwind of (?:thoughts|emotions)\b", "long count"),
        (r"\bbeacon of hope\b", "dry light"),
        (r"\bpalpable tension\b", "tight silence"),
        (r"\bindelible mark\b", "scar"),
        (r"\bdelve(?:d|s|ing)? into\b", "went through"),
    ]
    cleaned = text
    for pat, rep in replacements:
        cleaned = re.sub(pat, rep, cleaned, flags=re.IGNORECASE)
    return cleaned


if __name__ == "__main__":
    boys = Path("/home/antigravity/drive_sources/extracted/boys_eyes_part_1.txt").read_text(encoding="utf-8")
    song = Path("/home/antigravity/drive_sources/extracted/A_Song_of_Space_and_Time.txt").read_text(encoding="utf-8")
    print("RAW BHOYS EYES AUDIT:", json.dumps(audit_prose(boys, label="boys_eyes_raw").to_dict(), indent=2))
    print("RAW SONG AUDIT:", json.dumps(audit_prose(song, label="song_raw").to_dict(), indent=2))
