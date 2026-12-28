"""Regional Cultural Dialect, Morphosyntax & Slang Understanding Engine.

Grounded in variationist sociolinguistics (*eWAVE* / Kortmann & Lunkenheimer,
Filppula 1999, Corrigan 2010, Cheshire et al. 2011, Green 2002, Cassidy &
Le Page 1967), this module enables Aureon-OS to perceive, protect from typo
corruption, disambiguate via POS & WordNet WSD, and decode **9 real regional
cultural English varieties and sociolects** into **clean, grammatical Standard
English** with **zero slash-gloss artifacts**:

  1. ``ulster_belfast``        — Ulster / Belfast & Northern Irish English
  2. ``dublin_irish``          — Dublin / Southern Hiberno-English
  3. ``scottish_ulster_scots`` — Scottish & Ulster-Scots
  4. ``london_mle_cockney``    — Multicultural London English (MLE) & Cockney
  5. ``northern_england``      — Scouse / Manc / Yorkshire / Geordie
  6. ``aave_us_street``        — AAVE & US Street / Hip-Hop Vernacular
  7. ``jamaican_patois``       — Jamaican Patois / Caribbean Creole
  8. ``aus_nz``                — Australian & New Zealand Vernacular
  9. ``whitehall_corporate``   — Whitehall / Corporate Euphemism Decoder

Each variety carries:
  * Authentic ``espeak_voice`` ID for real waveform acoustics verification.
  * Morphosyntactic / pragmatic / euphemism rules preserving true polarity,
    aspect, and grammatical subject-verb agreement.
  * Multi-word idioms and single-word regional/slang lexicon entries (with
    separate clean Standard English replacements vs. explanatory notes).
  * POS- and WordNet-gated resolution of cultural polysemes (``bare``,
    ``sound``, ``gas``, ``dead``, ``lift``, ``cap``/``capping``, ``bank``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from aureon.intelligence.lexical_semantics_and_pos import (
    count_slash_gloss_artifacts,
    disambiguate_word_senses,
    tag_and_lemmatize,
)


@dataclass(frozen=True)
class DialectRule:
    rule_id: str
    pattern: str
    replacement: str
    label: str
    kind: str  # "morphosyntax" | "pragmatic_polarity" | "euphemism"
    polarity_note: str = ""


@dataclass(frozen=True)
class DialectProfile:
    dialect_id: str
    display_name: str
    region: str
    espeak_voice: str
    summary: str
    rules: tuple[DialectRule, ...]
    phrases: tuple[tuple[str, str], ...]   # multi-word (lowercased phrase, explanatory gloss)
    lexicon: tuple[tuple[str, str], ...]   # single-word (lowercased token, explanatory gloss)


# ---------------------------------------------------------------------------
# Morphological inflection helpers (clean grammatical agreement)
# ---------------------------------------------------------------------------

_IRREGULAR_PARTICIPLES: dict[str, str] = {
    "lift": "taken",  # Hiberno-English street sense inside 'after lifting'
    "lifting": "taken",
    "take": "taken",
    "taking": "taken",
    "go": "gone",
    "going": "gone",
    "do": "done",
    "doing": "done",
    "see": "seen",
    "seeing": "seen",
    "come": "come",
    "coming": "come",
    "get": "got",
    "getting": "got",
    "run": "run",
    "running": "run",
    "eat": "eaten",
    "eating": "eaten",
    "drink": "drunk",
    "drinking": "drunk",
    "write": "written",
    "writing": "written",
    "speak": "spoken",
    "speaking": "spoken",
    "break": "broken",
    "breaking": "broken",
    "make": "made",
    "making": "made",
    "leave": "left",
    "leaving": "left",
    "buy": "bought",
    "buying": "bought",
    "bring": "brought",
    "bringing": "brought",
    "tell": "told",
    "telling": "told",
    "told": "told",
    "build": "built",
    "building": "built",
    "built": "built",
    "lose": "lost",
    "losing": "lost",
    "lost": "lost",
    "win": "won",
    "winning": "won",
    "won": "won",
    "find": "found",
    "finding": "found",
    "found": "found",
    "give": "given",
    "giving": "given",
    "given": "given",
    "send": "sent",
    "sending": "sent",
    "sent": "sent",
    "put": "put",
    "putting": "put",
    "hit": "hit",
    "hitting": "hit",
    "cut": "cut",
    "cutting": "cut",
    "read": "read",
    "reading": "read",
    "drive": "driven",
    "driving": "driven",
    "driven": "driven",
    "say": "said",
    "saying": "said",
    "said": "said",
    "pull": "pulled",
    "pulling": "pulled",
    "left": "left",
    "made": "made",
    "broke": "broken",
    "broken": "broken",
    "got": "got",
    "gone": "gone",
    "done": "done",
    "seen": "seen",
    "bought": "bought",
    "brought": "brought",
    "written": "written",
    "spoken": "spoken",
    "taken": "taken",
    "eaten": "eaten",
    "drunk": "drunk",
}

_IRREGULAR_BASE: dict[str, str] = {
    "talking": "talk",
    "walking": "walk",
    "moving": "move",
    "making": "make",
    "taking": "take",
    "giving": "give",
    "having": "have",
    "living": "live",
    "working": "work",
    "checking": "check",
    "calling": "call",
    "running": "run",
    "sitting": "sit",
    "stopping": "stop",
    "telling": "tell",
    "saying": "say",
    "doing": "do",
    "going": "go",
    "coming": "come",
    "looking": "look",
    "watching": "watch",
    "holding": "hold",
    "pulling": "pull",
    "pushing": "push",
    "lifting": "lift",
    "capping": "lie",
    "lying": "lie",
    "playing": "play",
    "staying": "stay",
    "waiting": "wait",
    "testing": "test",
    "reading": "read",
    "writing": "write",
    "driving": "drive",
    "building": "build",
    "buying": "buy",
    "selling": "sell",
    "getting": "get",
    "putting": "put",
    "setting": "set",
    "cutting": "cut",
    "hitting": "hit",
    "winning": "win",
    "losing": "lose",
    "leaving": "leave",
    "breaking": "break",
    "speaking": "speak",
}


def _gerund_to_base(gerund: str) -> str:
    low = gerund.lower()
    if low in _IRREGULAR_BASE:
        return _IRREGULAR_BASE[low]
    if low.endswith("ing") and len(low) > 4:
        stem = low[:-3]
        if len(stem) >= 3 and stem[-1] == stem[-2] and stem[-1] not in "lsz":
            return stem[:-1]
        if stem.endswith(("v", "z", "c", "g")) and not stem.endswith(("ng", "rg")):
            return stem + "e"
        return stem
    return low


def _past_participle(word: str) -> str:
    low = word.lower()
    if low in _IRREGULAR_PARTICIPLES:
        return _IRREGULAR_PARTICIPLES[low]
    base = _gerund_to_base(low) if low.endswith("ing") else low
    if base in _IRREGULAR_PARTICIPLES:
        return _IRREGULAR_PARTICIPLES[base]
    if base.endswith("ed"):
        return base
    if base.endswith("e"):
        return base + "d"
    if base.endswith("y") and len(base) >= 2 and base[-2] not in "aeiou":
        return base[:-1] + "ied"
    return base + "ed"


def _present_verb(gerund: str, subject: str) -> str:
    base = _gerund_to_base(gerund)
    subj = subject.lower()
    if subj in ("he", "she", "it"):
        if base == "be":
            return "is"
        if base == "have":
            return "has"
        if base == "do":
            return "does"
        if base.endswith(("s", "sh", "ch", "x", "z", "o")):
            return base + "es"
        if base.endswith("y") and len(base) >= 2 and base[-2] not in "aeiou":
            return base[:-1] + "ies"
        return base + "s"
    return base


def _copula_for_subject(subject: str) -> str:
    subj = subject.lower()
    if subj == "i":
        return "am"
    if subj in ("he", "she", "it"):
        return "is"
    return "are"


def _have_for_subject(subject: str) -> str:
    return "has" if subject.lower() in ("he", "she", "it") else "have"


def _match_case(template: str, source: str) -> str:
    if not template or not source:
        return template
    if source[0].isupper() and template[0].islower():
        return template[0].upper() + template[1:]
    return template


# ---------------------------------------------------------------------------
# Clean Standard English replacements for phrases & single-word slang
# (Explanatory dictionary glosses stay in DIALECT_PROFILES for inspection.)
# ---------------------------------------------------------------------------

_CLEAN_PHRASE_REPLACEMENTS: dict[str, str] = {
    "what's the craic": "what is the news",
    "whats the craic": "what is the news",
    "bout ye": "hello",
    "dead on": "agreed",
    "wind your neck in": "calm down",
    "wise up": "be sensible",
    "caught rapid": "caught red-handed",
    "keep er lit": "keep going strong",
    "no bother": "no problem",
    "fair play": "well done",
    "away in the head": "out of focus",
    "your man": "that man",
    "your woman": "that woman",
    "story horse": "hello friend",
    "acting the maggot": "messing around",
    "grand stretch": "longer evening daylight",
    "pure gas": "hilarious",
    "fair dues": "well deserved",
    "pure dead brilliant": "outstanding",
    "gie it laldy": "go at it with full force",
    "allow it": "leave it alone",
    "on job": "focused on business",
    "moving mad": "acting recklessly",
    "long ting": "too much trouble",
    "mug off": "disrespect",
    "link up": "meet up",
    "apples and pears": "stairs",
    "old bill": "police",
    "what's good": "how are things",
    "our kid": "my mate",
    "mad fer it": "enthusiastic",
    "no cap": "honestly",
    "zero cap": "completely honest",
    "standing on business": "handling their obligations",
    "locked in": "fully focused",
    "tap in": "check in",
    "real talk": "speaking plainly",
    "on god": "I swear it is true",
    "let him cook": "let him work undisturbed",
    "spun the block": "doubled back",
    "crash out": "lose control",
    "wah gwaan": "hello",
    "yuh zeet": "do you understand",
    "dun know": "agreed",
    "likkle more": "see you later",
    "big up": "respect to",
    "small up": "make room",
    "fair dinkum": "honestly",
    "sweet as": "all good",
    "hard yakka": "tough physical work",
    "flat out": "working at full speed",
    "no worries": "no problem",
    "going forward": "from now on",
    "circle back": "talk later",
    "strategic pivot": "plan change after a setback",
    "classified omission": "withheld proof",
    # 10. Nigerian Pidgin / West African English
    "how far": "how are you",
    "no wahala": "no problem",
    "wetin dey happen": "what is happening",
    "make we": "let us",
    "sharp-sharp": "quickly",
    "sharp sharp": "quickly",
    # 11. Indian English
    "do the needful": "take the necessary action",
    "revert back": "reply",
    "out of station": "out of town",
    "theek hai": "all right",
    "chalta hai": "good enough attitude",
    # 12. South African English
    "ja nee": "yes indeed",
    "now-now": "very soon",
    "just now": "later in a while",
    # 13. Singlish / Southeast Asian English
    "wah lau eh": "oh no",
    "wah lau": "oh no",
    "confirm plus chop": "definitely guaranteed",
    "don't play play": "take this seriously",
    "can or not": "is that possible",
    # 14. Gaelic / Celtic code-switch
    "dia duit": "hello",
    "a chara": "my friend",
    "fág an bealach": "clear the way",
    "fag an bealach": "clear the way",
    "go raibh maith agat": "thank you",
    "cúpla focal": "a few words",
    "cupla focal": "a few words",
    "céad míle fáilte": "warm welcome",
    "cead mile failte": "warm welcome",
    # 15. Global multilingual idioms
    "sin filtro": "without a filter",
    "mano a mano": "head to head",
    "fait accompli": "irreversible done deal",
    "carte blanche": "unrestricted authority",
    "raison d'être": "core purpose",
    "raison d'etre": "core purpose",
    "c'est la vie": "that is life",
    "pole pole": "slowly and steadily",
    "hakuna matata": "no worries",
}

_CLEAN_WORD_REPLACEMENTS: dict[str, str] = {
    "craic": "news",
    "aye": "yes",
    "yous": "you all",
    "yiz": "you all",
    "codding": "joking",
    "melter": "nuisance",
    "slabbering": "trash-talking",
    "baltic": "freezing cold",
    "steamin": "very drunk",
    "peelers": "police",
    "tout": "informer",
    "boggin": "filthy",
    "scundered": "embarrassed",
    "hallion": "troublemaker",
    "eejit": "fool",
    "guddies": "trainers",
    "dander": "walk",
    "founderin": "freezing",
    "geg": "joke",
    "skint": "broke",
    "parful": "extremely",
    "wee": "small",
    "fierce": "intense",
    "yonder": "over there",
    "mucker": "friend",
    "boke": "disgust",
    "oul": "old",
    "scarleh": "embarrassed",
    "bleedin": "very",
    "yoke": "thing",
    "gaff": "house",
    "notions": "pretentiousness",
    "feck": "damn",
    "banger": "old car",
    "gurrier": "rascal",
    "ken": "know",
    "bairn": "child",
    "dreich": "bleak",
    "braw": "fine",
    "outwith": "outside",
    "wheesht": "hush",
    "stramash": "uproar",
    "glaikit": "foolish",
    "numpty": "fool",
    "clarty": "muddy",
    "radge": "reckless",
    "hoose": "house",
    "fae": "from",
    "loch": "lake",
    "kirk": "church",
    "nae": "no",
    "ain": "own",
    "wagwan": "hello",
    "mandem": "crew",
    "ends": "neighbourhood",
    "peng": "excellent",
    "peak": "harsh",
    "bruv": "brother",
    "fam": "friend",
    "ting": "thing",
    "pagans": "rivals",
    "brassic": "broke",
    "vexed": "angry",
    "butcher's": "look",
    "porkies": "lies",
    "scarper": "flee",
    "geezer": "man",
    "sorted": "resolved",
    "owt": "anything",
    "nowt": "nothing",
    "scran": "food",
    "mardy": "sulky",
    "chuffed": "pleased",
    "canny": "good",
    "howay": "come on",
    "bairns": "children",
    "lush": "lovely",
    "belter": "standout",
    "giz": "give me",
    "deadass": "seriously",
    "lowkey": "quietly",
    "highkey": "openly",
    "capping": "lying",
    "bredrin": "brother",
    "sistren": "sister",
    "pickney": "child",
    "nyam": "eat",
    "irie": "at peace",
    "babylon": "oppressive authority",
    "reasoning": "talking honestly",
    "likkle": "small",
    "nuh": "do not",
    "fi": "to",
    "dem": "them",
    "mi": "I",
    "yuh": "you",
    "arvo": "afternoon",
    "servo": "service station",
    "bottle-o": "liquor store",
    "smoko": "a short work break",
    "tradie": "tradesperson",
    "brekkie": "breakfast",
    "sickie": "sick day",
    "heaps": "a lot",
    "stoked": "delighted",
    "dodgy": "shady",
    "ripper": "excellent",
    "reckon": "think",
    "mate": "friend",
    "deliverables": "promised work",
    "optics": "public appearances",
    "encumber": "freeze",
    "requisition": "seize",
    "remediation": "fix",
    # 10. Nigerian Pidgin
    "abeg": "please",
    "abi": "right",
    "oga": "boss",
    "sabi": "know",
    "scatter": "collapse",
    "wahala": "trouble",
    # 11. Indian English
    "prepone": "move earlier",
    "preponed": "moved earlier",
    "yaar": "friend",
    "pakka": "certain",
    "jugaad": "workaround",
    "lakhs": "hundred thousands",
    "crores": "ten millions",
    # 12. South African English
    "howzit": "hello",
    "bru": "friend",
    "lekker": "great",
    "eish": "oh no",
    "boet": "brother",
    "braai": "barbecue",
    # 13. Singlish
    "kiasu": "afraid to miss out",
    "sian": "exhausted",
    "shiok": "wonderful",
    "paiseh": "embarrassed",
    "makan": "food",
    "chope": "reserve",
    # 14. Gaelic / Celtic
    "sláinte": "cheers",
    "slainte": "cheers",
    "tír": "land",
    "tir": "land",
    "saor": "free",
    "slán": "goodbye",
    "slan": "goodbye",
    "alba": "Scotland",
    "failte": "welcome",
    "fáilte": "welcome",
    # 15. Global multilingual idioms
    "honne": "true feelings",
    "tatemae": "public facade",
    "kaizen": "continuous improvement",
    "ikigai": "life purpose",
    "wabi-sabi": "beauty in imperfection",
    "nemawashi": "consensus building",
    "inshallah": "hopefully",
    "yalla": "let us go",
    "habibi": "dear friend",
    "haram": "forbidden",
    "halal": "permissible",
    "tranquilo": "calm",
    "basta": "enough",
    "vale": "okay",
    "harambee": "pulling together",
    "zeitgeist": "spirit of the era",
    "schadenfreude": "pleasure in another's setback",
    "fingerspitzengefühl": "instinctive tact",
    "fingerspitzengefuhl": "instinctive tact",
    "realpolitik": "power politics",
}

# Ambiguous words handled strictly via POS/WSD context rather than blind replacement
_WSD_CONTROLLED_WORDS: frozenset[str] = frozenset({
    "grand", "sound", "gas", "dead", "deadly", "bet", "cap", "slide", "valid",
    "proper", "motion", "yard", "boss", "pet", "mint", "la", "ta", "ye",
    "ain't", "bare", "lift", "lifting", "lifted", "bank", "finna",
})


DIALECT_PROFILES: dict[str, DialectProfile] = {
    "ulster_belfast": DialectProfile(
        dialect_id="ulster_belfast",
        display_name="Ulster / Belfast & Northern Irish English",
        region="Belfast, Antrim & Ulster",
        espeak_voice="en-gb-scotland",
        summary="After-perfect recent past, habitual do-be/bees, 2pl yous/yiz, reinforcing tags, and sharp Belfast wit.",
        rules=(
            DialectRule(
                rule_id="ulster_after_perfect",
                pattern=r"(?:'s|'re|'m|\s+(?:is|are|was|were|am))\s+after\s+([a-z]+ing)\b",
                replacement=r" has just taken",  # dynamically inflected in engine
                label="Hiberno-English after-perfect (recent past aspect)",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="ulster_habitual_do_be",
                pattern=r"\b(do|does)\s+be\s+([a-z]+ing)\b",
                replacement=r"regularly \2",
                label="Ulster habitual do-be aspect",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="ulster_habitual_bees",
                pattern=r"\bbees\b",
                replacement="is usually",
                label="Ulster habitual bees",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="ulster_for_to",
                pattern=r"\bfor to\s+([a-z]+)\b",
                replacement=r"in order to \1",
                label="Ulster infinitive 'for to'",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="ulster_reinforcing_tag",
                pattern=r",\s*so\s+(it is|i am|they are|we are|he is|she is)\b",
                replacement=", truly",
                label="Ulster reinforcing tag ('so it is')",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("what's the craic", "how are you / what is the news"),
            ("whats the craic", "how are you / what is the news"),
            ("bout ye", "hello / how are you"),
            ("dead on", "okay / agreed / sound"),
            ("wind your neck in", "calm down / mind your own business"),
            ("wise up", "stop being foolish / be sensible"),
            ("caught rapid", "caught red-handed"),
            ("keep er lit", "keep going strong"),
            ("no bother", "no problem / you're welcome"),
            ("fair play", "well done / respect"),
            ("away in the head", "crazy / losing focus"),
            ("your man", "that man / the person mentioned"),
            ("your woman", "that woman / the person mentioned"),
        ),
        lexicon=(
            ("craic", "news / fun / conversation"),
            ("grand", "good / fine / acceptable"),
            ("aye", "yes"),
            ("yous", "you all (2nd person plural)"),
            ("yiz", "you all (2nd person plural)"),
            ("codding", "joking / bluffing"),
            ("melter", "annoying person"),
            ("slabbering", "talking rubbish / trash-talking"),
            ("baltic", "freezing cold"),
            ("steamin", "very drunk"),
            ("peelers", "police"),
            ("tout", "informer"),
            ("boggin", "disgusting / filthy"),
            ("scundered", "embarrassed / fed up"),
            ("hallion", "rowdy troublemaker"),
            ("eejit", "idiot / fool"),
            ("guddies", "trainers / sneakers"),
            ("dander", "casual walk"),
            ("founderin", "freezing cold"),
            ("geg", "funny person or joke"),
            ("skint", "out of money"),
            ("parful", "very / extremely"),
            ("wee", "small / little"),
            ("fierce", "very / intense"),
            ("yonder", "over there"),
            ("mucker", "close friend"),
            ("boke", "disgust / vomit"),
            ("oul", "old"),
            ("ye", "you"),
        ),
    ),
    "dublin_irish": DialectProfile(
        dialect_id="dublin_irish",
        display_name="Dublin & Southern Hiberno-English",
        region="Dublin & Leinster, Ireland",
        espeak_voice="en-gb-scotland",
        summary="Ironic negation ('I will yeah'), vivid storytelling idiom, and warm understatement.",
        rules=(
            DialectRule(
                rule_id="dublin_i_will_yeah",
                pattern=r"\bi\s+will\s+yeah\b",
                replacement="I definitely will not",
                label="Irish ironic negation ('I will yeah' = no)",
                kind="pragmatic_polarity",
                polarity_note="ironic_negation",
            ),
            DialectRule(
                rule_id="dublin_c_mere",
                pattern=r"\bc'mere\s+to\s+me\b",
                replacement="listen closely to me",
                label="Dublin discourse opener",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("story horse", "hello friend / what is happening"),
            ("acting the maggot", "messing around / misbehaving"),
            ("grand stretch", "noticeably longer daylight in the evening"),
            ("pure gas", "hilarious"),
            ("fair dues", "well deserved / respect"),
        ),
        lexicon=(
            ("scarleh", "embarrassed"),
            ("bleedin", "emphatic intensifier"),
            ("yoke", "thing / gadget / object"),
            ("gaff", "house / home / flat"),
            ("notions", "pretentiousness / overconfidence"),
            ("deadly", "excellent / brilliant"),
            ("gas", "funny / hilarious"),
            ("sound", "trustworthy / decent"),
            ("feck", "mild expletive"),
            ("banger", "old beat-up car"),
            ("shift", "kiss / hook up"),
            ("gurrier", "street rascal"),
        ),
    ),
    "scottish_ulster_scots": DialectProfile(
        dialect_id="scottish_ulster_scots",
        display_name="Scottish & Ulster-Scots",
        region="Scotland & East Antrim / Down",
        espeak_voice="en-gb-scotland",
        summary="Scots negative modal clitics (-nae), Nordic/Scots lexical stock (ken, dreich, braw, outwith).",
        rules=(
            DialectRule(
                rule_id="scots_cannae",
                pattern=r"\bcannae\b",
                replacement="cannot",
                label="Scots negative modal clitic (-nae)",
                kind="morphosyntax",
                polarity_note="negative_polarity",
            ),
            DialectRule(
                rule_id="scots_dinnae",
                pattern=r"\bdinnae\b",
                replacement="do not",
                label="Scots negative modal clitic (-nae)",
                kind="morphosyntax",
                polarity_note="negative_polarity",
            ),
            DialectRule(
                rule_id="scots_winnae",
                pattern=r"\bwinnae\b",
                replacement="will not",
                label="Scots negative modal clitic (-nae)",
                kind="morphosyntax",
                polarity_note="negative_polarity",
            ),
            DialectRule(
                rule_id="scots_isnae",
                pattern=r"\bisnae\b",
                replacement="is not",
                label="Scots negative modal clitic (-nae)",
                kind="morphosyntax",
                polarity_note="negative_polarity",
            ),
            DialectRule(
                rule_id="scots_didnae",
                pattern=r"\bdidnae\b",
                replacement="did not",
                label="Scots negative modal clitic (-nae)",
                kind="morphosyntax",
                polarity_note="negative_polarity",
            ),
            DialectRule(
                rule_id="scots_wouldnae",
                pattern=r"\bwouldnae\b",
                replacement="would not",
                label="Scots negative modal clitic (-nae)",
                kind="morphosyntax",
                polarity_note="negative_polarity",
            ),
            DialectRule(
                rule_id="scots_shouldnae",
                pattern=r"\bshouldnae\b",
                replacement="should not",
                label="Scots negative modal clitic (-nae)",
                kind="morphosyntax",
                polarity_note="negative_polarity",
            ),
        ),
        phrases=(
            ("pure dead brilliant", "absolutely outstanding"),
            ("gie it laldy", "go at it with full force"),
        ),
        lexicon=(
            ("ken", "know / understand"),
            ("bairn", "child"),
            ("dreich", "bleak / grey / drizzly weather"),
            ("braw", "fine / handsome / good"),
            ("outwith", "outside / beyond"),
            ("wheesht", "be quiet / hush"),
            ("stramash", "uproar / commotion"),
            ("glaikit", "foolish / blank-faced"),
            ("numpty", "daft person"),
            ("clarty", "muddy / messy"),
            ("radge", "wild / reckless"),
            ("hoose", "house"),
            ("fae", "from"),
            ("loch", "lake / sea inlet"),
            ("kirk", "church"),
            ("nae", "no / not"),
            ("ain", "own"),
        ),
    ),
    "london_mle_cockney": DialectProfile(
        dialect_id="london_mle_cockney",
        display_name="Multicultural London English (MLE) & Cockney",
        region="East & South London",
        espeak_voice="en-gb",
        summary="Pronominal man/man's, invariant tag innit, POS-gated bare intensifier/quantifier, MLE cadence & Cockney rhyming slang.",
        rules=(
            DialectRule(
                rule_id="mle_man_pronoun",
                pattern=r"\bman(?:'s|\s+is|\s+was|\s+ain't)\b",
                replacement="I am",
                label="MLE pronominal 'man/man's'",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="mle_bare_intensifier",
                pattern=r"\bbare\s+([a-z]+)\b",
                replacement=r"a lot of \1",  # dynamically POS-gated in engine
                label="MLE 'bare' quantifier/intensifier (POS-gated)",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="mle_innit_tag",
                pattern=r"\binnit\b",
                replacement="right",
                label="MLE invariant question tag 'innit'",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("allow it", "forget it / leave it alone / stop"),
            ("on job", "focused and handling business"),
            ("moving mad", "acting recklessly / unpredictably"),
            ("long ting", "hassle / too much trouble"),
            ("mug off", "disrespect / exploit"),
            ("link up", "meet up"),
            ("apples and pears", "stairs (Cockney rhyming slang)"),
            ("old bill", "police"),
            ("what's good", "hello / how are things"),
        ),
        lexicon=(
            ("wagwan", "hello / what is going on"),
            ("mandem", "crew / close friends"),
            ("ends", "neighbourhood / home turf"),
            ("peng", "excellent / attractive"),
            ("peak", "unfortunate / harsh / bad"),
            ("bruv", "brother / friend"),
            ("fam", "close friend / family"),
            ("ting", "thing / person / situation"),
            ("pagans", "enemies / untrustworthy rivals"),
            ("brassic", "broke / no money"),
            ("vexed", "angry / annoyed"),
            ("butcher's", "look (butcher's hook = look)"),
            ("porkies", "lies (porky pies = lies)"),
            ("scarper", "flee quickly"),
            ("geezer", "man / bloke"),
            ("sorted", "resolved / arranged"),
            ("proper", "real / thorough / genuine"),
        ),
    ),
    "northern_england": DialectProfile(
        dialect_id="northern_england",
        display_name="Northern England (Scouse / Manc / Yorkshire / Geordie)",
        region="Liverpool, Manchester, Yorkshire & Tyneside",
        espeak_voice="en-gb-x-gbclan",
        summary="Direct Northern bone: owt/nowt, ey up, POS-gated dead intensifier, canny/lush/boss, clipped rhythms.",
        rules=(
            DialectRule(
                rule_id="north_ey_up",
                pattern=r"\bey\s+up\b",
                replacement="hello",
                label="Northern England greeting 'ey up'",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="north_dead_intensifier",
                pattern=r"\bdead\s+([a-z]+)\b",
                replacement=r"really \1",  # dynamically POS-gated in engine
                label="Northern/Irish 'dead' adverbial intensifier (POS-gated)",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("our kid", "my sibling / close mate"),
            ("mad fer it", "extremely enthusiastic"),
        ),
        lexicon=(
            ("owt", "anything"),
            ("nowt", "nothing"),
            ("scran", "food"),
            ("mardy", "sulky / moody"),
            ("chuffed", "pleased / proud"),
            ("canny", "good / clever / quite"),
            ("howay", "come on / hurry up"),
            ("bairns", "children"),
            ("lush", "great / lovely"),
            ("belter", "fantastic thing"),
            ("giz", "give me"),
            ("boss", "great / excellent (Scouse)"),
            ("la", "friend / lad (Scouse)"),
            ("ta", "thank you"),
            ("mint", "great / spotless"),
            ("pet", "term of warmth (Geordie)"),
        ),
    ),
    "aave_us_street": DialectProfile(
        dialect_id="aave_us_street",
        display_name="AAVE & US Street / Hip-Hop Vernacular",
        region="Urban United States",
        espeak_voice="en-us",
        summary="Habitual invariant be, completive done, emphatic negative concord, imminent finna, street economy.",
        rules=(
            DialectRule(
                rule_id="aave_habitual_be",
                pattern=r"\b(he|she|they|we|i|you)\s+be\s+([a-z]+ing)\b",
                replacement=r"\1 regularly \2",  # dynamically inflected in engine
                label="AAVE habitual invariant 'be' (Green 2002)",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="aave_completive_done",
                pattern=r"\b(he|she|they|we|i|you)\s+done\s+([a-z]+ed|told|left|made|lost|won|broke|built|got|gone)\b",
                replacement=r"\1 has already \2",  # dynamically inflected in engine
                label="AAVE completive 'done' aspect",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="aave_negative_concord",
                pattern=r"\bain't\s+(nobody|nothing|never|no)(?:\s+([a-z]+ing))?\b",
                replacement=r"\1 is \2",  # dynamically inflected in engine
                label="AAVE emphatic negative concord (stays negative)",
                kind="pragmatic_polarity",
                polarity_note="negative_concord_emphatic",
            ),
            DialectRule(
                rule_id="aave_finna",
                pattern=r"\b(he|she|they|we|i|you)\s+(?:finna|fixing to)\b",
                replacement=r"\1 are about to",  # dynamically inflected in engine
                label="AAVE imminent future 'finna'",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="aave_tryna",
                pattern=r"\btryna\b",
                replacement="trying to",
                label="AAVE modal contraction 'tryna'",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("no cap", "telling the honest truth"),
            ("zero cap", "completely honest"),
            ("standing on business", "handling obligations seriously"),
            ("locked in", "fully focused and committed"),
            ("tap in", "connect / check in"),
            ("real talk", "speaking plainly and honestly"),
            ("on god", "swearing it is true"),
            ("let him cook", "let him work undisturbed"),
            ("spun the block", "returned / doubled back"),
            ("crash out", "lose control and act recklessly"),
        ),
        lexicon=(
            ("deadass", "seriously / honestly"),
            ("bet", "agreed / understood"),
            ("lowkey", "subtly / quietly"),
            ("highkey", "openly / intensely"),
            ("capping", "lying / exaggerating"),
            ("cap", "lie / exaggeration"),
            ("slide", "show up / move in"),
            ("motion", "momentum / active progress"),
            ("valid", "legitimate / respected"),
            ("pressed", "stressed / overly bothered"),
            ("ain't", "is not"),
            ("finna", "about to"),
        ),
    ),
    "jamaican_patois": DialectProfile(
        dialect_id="jamaican_patois",
        display_name="Jamaican Patois / Caribbean Creole",
        region="Jamaica & Caribbean Diaspora",
        espeak_voice="en-029",
        summary="Creole preverbal tense/negation (nuh, fi), invariant pronouns (mi, yuh, dem), grounded communal rhythm.",
        rules=(
            DialectRule(
                rule_id="patois_mi_deh_yah",
                pattern=r"\bmi\s+deh\s+yah\b",
                replacement="I am right here",
                label="Jamaican Patois locative/copula 'deh yah'",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="patois_nuh_verb",
                pattern=r"\bnuh\s+([a-z]+)\b",
                replacement=r"do not \1",
                label="Jamaican Patois preverbal negation 'nuh'",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("wah gwaan", "hello / what is happening"),
            ("yuh zeet", "do you understand"),
            ("dun know", "you already know / agreed"),
            ("likkle more", "see you later"),
            ("big up", "respect / salute"),
            ("small up", "make room / step aside"),
        ),
        lexicon=(
            ("bredrin", "brother / close friend"),
            ("sistren", "sister / close friend"),
            ("pickney", "child"),
            ("nyam", "eat"),
            ("irie", "good / at peace"),
            ("babylon", "oppressive authority / system"),
            ("yard", "home / Jamaica"),
            ("reasoning", "deep honest conversation"),
            ("likkle", "little / small"),
            ("nuh", "no / not / do not"),
            ("fi", "to / for"),
            ("dem", "them / plural marker"),
            ("mi", "I / me / my"),
            ("yuh", "you / your"),
        ),
    ),
    "aus_nz": DialectProfile(
        dialect_id="aus_nz",
        display_name="Australian & New Zealand Vernacular",
        region="Australia & Aotearoa New Zealand",
        espeak_voice="en-gb",
        summary="Pragmatic polarity inversions ('yeah nah' = no; 'nah yeah' = yes) and hypocoristic clippings (-o/-ie).",
        rules=(
            DialectRule(
                rule_id="aus_yeah_nah",
                pattern=r"\byeah[\s,]+nah\b",
                replacement="no",
                label="Aus/NZ polite disagreement polarity flip ('yeah nah' = NO)",
                kind="pragmatic_polarity",
                polarity_note="polarity_flip_negative",
            ),
            DialectRule(
                rule_id="aus_nah_yeah",
                pattern=r"\bnah[\s,]+yeah\b",
                replacement="yes",
                label="Aus/NZ reluctant agreement polarity flip ('nah yeah' = YES)",
                kind="pragmatic_polarity",
                polarity_note="polarity_flip_positive",
            ),
        ),
        phrases=(
            ("fair dinkum", "genuine / honest truth"),
            ("sweet as", "all good / no problem"),
            ("hard yakka", "tough physical work"),
            ("flat out", "working at maximum speed"),
            ("no worries", "no problem / you're welcome"),
        ),
        lexicon=(
            ("arvo", "afternoon"),
            ("servo", "petrol / service station"),
            ("bottle-o", "liquor store"),
            ("smoko", "short work break"),
            ("tradie", "tradesperson"),
            ("brekkie", "breakfast"),
            ("sickie", "sick day off work"),
            ("heaps", "a lot"),
            ("stoked", "delighted / thrilled"),
            ("dodgy", "shady / unreliable"),
            ("ripper", "excellent"),
            ("reckon", "think / estimate"),
            ("mate", "friend"),
        ),
    ),
    "whitehall_corporate": DialectProfile(
        dialect_id="whitehall_corporate",
        display_name="Whitehall & Corporate Euphemism Decoder",
        region="Institutional / Ministerial / Executive",
        espeak_voice="en-gb-x-rp",
        summary="Translates sterile executive and ministerial euphemisms straight back into plain, accountable truth.",
        rules=(
            DialectRule(
                rule_id="corp_exec_bundle",
                pattern=(
                    r"\btrusted\s+executive\s+override\s+for\s+frictionless\s+execution"
                    r"\s+and\s+non-attributable\s+remediation\s+of\s+legacy\s+liability\b"
                ),
                replacement=(
                    "hidden backdoor bypassing verification to act without safety checks "
                    "and carry out covert retaliation over unresolved harm"
                ),
                label="Whitehall euphemism bundle: backdoor + unchecked action + retaliation",
                kind="euphemism",
            ),
            DialectRule(
                rule_id="corp_trusted_override",
                pattern=r"\btrusted\s+executive\s+override\b",
                replacement="hidden backdoor bypassing verification",
                label="Corporate euphemism: hidden backdoor",
                kind="euphemism",
            ),
            DialectRule(
                rule_id="corp_frictionless_exec",
                pattern=r"\bfrictionless\s+execution\b",
                replacement="acting without safety checks",
                label="Corporate euphemism: skipping verification",
                kind="euphemism",
            ),
            DialectRule(
                rule_id="corp_restructuring",
                pattern=r"\b(?:synergistic\s+restructuring|right-sizing)\b",
                replacement="layoffs",
                label="Corporate euphemism: layoffs",
                kind="euphemism",
            ),
            DialectRule(
                rule_id="corp_non_attributable",
                pattern=r"\bnon-attributable\s+remediation\b",
                replacement="covert retaliation",
                label="Whitehall euphemism: covert retaliation",
                kind="euphemism",
            ),
            DialectRule(
                rule_id="corp_suboptimal",
                pattern=r"\bsuboptimal\s+outcome\b",
                replacement="failure",
                label="Corporate euphemism: failure",
                kind="euphemism",
            ),
            DialectRule(
                rule_id="corp_legacy_liability",
                pattern=r"\blegacy\s+liability\b",
                replacement="unresolved harm",
                label="Corporate euphemism: unresolved harm",
                kind="euphemism",
            ),
            DialectRule(
                rule_id="corp_stakeholder_alignment",
                pattern=r"\bstakeholder\s+alignment\b",
                replacement="getting everyone to sign off",
                label="Corporate euphemism: sign-off",
                kind="euphemism",
            ),
        ),
        phrases=(
            ("going forward", "from now on"),
            ("circle back", "delay and talk later"),
            ("strategic pivot", "changing plan after a setback"),
            ("classified omission", "missing proof held back"),
        ),
        lexicon=(
            ("deliverables", "work promised"),
            ("optics", "public appearances"),
            ("encumber", "freeze / tie up"),
            ("requisition", "seize / demand officially"),
            ("remediation", "fix / retaliation"),
        ),
    ),
    "nigerian_pidgin": DialectProfile(
        dialect_id="nigerian_pidgin",
        display_name="Nigerian Pidgin / West African English",
        region="Lagos & West Africa",
        espeak_voice="en-gb",
        summary="Serial verbs (make we), object pronoun 'am', emphatic reduplication (sharp-sharp), pragmatic 'no wahala' and 'abeg'.",
        rules=(
            DialectRule(
                rule_id="pidgin_verb_am",
                pattern=r"\b(check|sign|move|hold|fix|read|lift|drop|lock|open|close|keep|send|bring|take|tell|verify)\s+am\b",
                replacement=r"\1 it",
                label="Nigerian Pidgin object pronoun 'am' (it/him/her)",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="pidgin_make_we",
                pattern=r"\bmake\s+we\b",
                replacement="let us",
                label="Nigerian Pidgin hortative 'make we'",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("how far", "how are you"),
            ("no wahala", "no problem"),
            ("wetin dey happen", "what is happening"),
            ("sharp-sharp", "quickly"),
            ("sharp sharp", "quickly"),
        ),
        lexicon=(
            ("abeg", "please"),
            ("abi", "right"),
            ("oga", "boss"),
            ("sabi", "know"),
            ("wahala", "trouble"),
            ("scatter", "collapse"),
        ),
    ),
    "indian_english": DialectProfile(
        dialect_id="indian_english",
        display_name="Indian English & South Asian Idiom",
        region="Mumbai, Delhi & South Asia",
        espeak_voice="en-gb",
        summary="Innovative lexicalization (prepone, jugaad, lakhs/crores), polite framing (do the needful), pakka/theek hai.",
        rules=(
            DialectRule(
                rule_id="indian_preponed",
                pattern=r"\bpreponed\b",
                replacement="moved forward",
                label="Indian English 'preponed' (moved forward in time)",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="indian_prepone",
                pattern=r"\bprepone\b",
                replacement="move earlier",
                label="Indian English 'prepone' (opposite of postpone)",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="indian_do_needful",
                pattern=r"\bdo\s+the\s+needful\b",
                replacement="take the necessary action",
                label="Indian English formal request 'do the needful'",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("revert back", "reply"),
            ("out of station", "out of town"),
            ("theek hai", "all right"),
            ("chalta hai", "good enough attitude"),
        ),
        lexicon=(
            ("prepone", "move earlier"),
            ("preponed", "moved earlier"),
            ("yaar", "friend"),
            ("pakka", "certain"),
            ("jugaad", "resourceful fix"),
            ("lakhs", "hundred thousands"),
            ("crores", "ten millions"),
        ),
    ),
    "south_african_english": DialectProfile(
        dialect_id="south_african_english",
        display_name="South African English",
        region="Johannesburg, Cape Town & Southern Africa",
        espeak_voice="en-gb",
        summary="Distinctive temporal pragmatics ('now-now' = very soon; 'just now' = later in a while), 'ja nee' agreement, warm Cape/Joburg lexicon.",
        rules=(
            DialectRule(
                rule_id="sa_ja_nee",
                pattern=r"\bja[\s,]+nee\b",
                replacement="yes indeed",
                label="South African pragmatic agreement ('ja nee')",
                kind="pragmatic_polarity",
                polarity_note="pragmatic_agreement",
            ),
            DialectRule(
                rule_id="sa_now_now",
                pattern=r"\bnow-now\b",
                replacement="very soon",
                label="South African temporal 'now-now' (very soon)",
                kind="pragmatic_polarity",
                polarity_note="temporal_now_now",
            ),
            DialectRule(
                rule_id="sa_just_now",
                pattern=r"\bjust\s+now\b",
                replacement="later in a while",
                label="South African temporal 'just now' (deferred future, NOT immediate)",
                kind="pragmatic_polarity",
                polarity_note="temporal_just_now_deferred",
            ),
        ),
        phrases=(
            ("ja nee", "yes indeed"),
            ("now-now", "very soon"),
        ),
        lexicon=(
            ("howzit", "hello"),
            ("bru", "friend"),
            ("lekker", "great"),
            ("eish", "oh no"),
            ("boet", "brother"),
            ("braai", "barbecue"),
        ),
    ),
    "singlish_sea": DialectProfile(
        dialect_id="singlish_sea",
        display_name="Singlish & Southeast Asian English",
        region="Singapore & Maritime Southeast Asia",
        espeak_voice="en-gb",
        summary="Topic-comment efficiency, pragmatic discourse particles (lah, leh, lor), confirm plus chop, kiasu/shiok/makan.",
        rules=(
            DialectRule(
                rule_id="singlish_confirm_chop",
                pattern=r"\bconfirm\s+plus\s+chop\b",
                replacement="definitely guaranteed",
                label="Singlish emphatic certainty 'confirm plus chop'",
                kind="pragmatic_polarity",
                polarity_note="emphatic_certainty",
            ),
            DialectRule(
                rule_id="singlish_particles",
                pattern=r",?\s*\b(?:lah|leh|lor)\b(?=[.!?,;\u2014\s]|$)",
                replacement="",
                label="Singlish clause-final pragmatic particle (lah/leh/lor)",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("wah lau eh", "oh no"),
            ("wah lau", "oh no"),
            ("don't play play", "take this seriously"),
            ("can or not", "is that possible"),
        ),
        lexicon=(
            ("kiasu", "afraid to miss out"),
            ("sian", "exhausted"),
            ("shiok", "wonderful"),
            ("paiseh", "embarrassed"),
            ("makan", "food"),
            ("chope", "reserve"),
        ),
    ),
    "gaelic_celtic_codeswitch": DialectProfile(
        dialect_id="gaelic_celtic_codeswitch",
        display_name="Irish & Scottish Gaelic Code-Switch",
        region="Ireland & Scotland (Gaeltacht / Gàidhealtachd)",
        espeak_voice="ga",
        summary="Authentic Gaelic greetings, blessings, and rallying phrases woven into English speech.",
        rules=(
            DialectRule(
                rule_id="gaelic_dia_duit",
                pattern=r"\bdia\s+duit\b",
                replacement="hello",
                label="Irish Gaelic greeting 'Dia duit'",
                kind="morphosyntax",
            ),
            DialectRule(
                rule_id="gaelic_go_raibh",
                pattern=r"\bgo\s+raibh\s+maith\s+agat\b",
                replacement="thank you",
                label="Irish Gaelic gratitude 'Go raibh maith agat'",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("a chara", "my friend"),
            ("fág an bealach", "clear the way"),
            ("fag an bealach", "clear the way"),
            ("cúpla focal", "a few words"),
            ("cupla focal", "a few words"),
            ("céad míle fáilte", "warm welcome"),
            ("cead mile failte", "warm welcome"),
        ),
        lexicon=(
            ("sláinte", "cheers"),
            ("slainte", "cheers"),
            ("tír", "land"),
            ("tir", "land"),
            ("saor", "free"),
            ("slán", "goodbye"),
            ("slan", "goodbye"),
            ("alba", "Scotland"),
            ("failte", "welcome"),
            ("fáilte", "welcome"),
        ),
    ),
    "global_multilingual_idioms": DialectProfile(
        dialect_id="global_multilingual_idioms",
        display_name="Global Multilingual Loanwords & Idioms",
        region="Japanese, Arabic, Spanish, French, Swahili & German",
        espeak_voice="en-gb",
        summary="Untranslatable global concepts and code-switched idioms (honne/tatemae, inshallah, fatto/fait accompli, harambee, zeitgeist).",
        rules=(
            DialectRule(
                rule_id="global_inshallah",
                pattern=r"\binshallah\b",
                replacement="hopefully",
                label="Arabic conditional-hope marker 'inshallah'",
                kind="pragmatic_polarity",
                polarity_note="conditional_hope",
            ),
            DialectRule(
                rule_id="global_fait_accompli",
                pattern=r"\bfait\s+accompli\b",
                replacement="irreversible done deal",
                label="French idiom 'fait accompli'",
                kind="morphosyntax",
            ),
        ),
        phrases=(
            ("sin filtro", "without a filter"),
            ("mano a mano", "head to head"),
            ("carte blanche", "unrestricted authority"),
            ("raison d'être", "core purpose"),
            ("raison d'etre", "core purpose"),
            ("c'est la vie", "that is life"),
            ("pole pole", "slowly and steadily"),
            ("hakuna matata", "no worries"),
        ),
        lexicon=(
            ("honne", "true feelings"),
            ("tatemae", "public facade"),
            ("kaizen", "continuous improvement"),
            ("ikigai", "life purpose"),
            ("wabi-sabi", "beauty in imperfection"),
            ("nemawashi", "quiet consensus building"),
            ("inshallah", "hopefully"),
            ("yalla", "let us go"),
            ("habibi", "dear friend"),
            ("haram", "forbidden"),
            ("halal", "permissible"),
            ("tranquilo", "calm"),
            ("basta", "enough"),
            ("vale", "okay"),
            ("harambee", "pulling together"),
            ("zeitgeist", "spirit of the era"),
            ("schadenfreude", "pleasure in another's setback"),
            ("fingerspitzengefühl", "instinctive tact"),
            ("fingerspitzengefuhl", "instinctive tact"),
            ("realpolitik", "pragmatic power politics"),
        ),
    ),
}


_PROTECTED_TOKENS_CACHE: frozenset[str] | None = None


def protected_dialect_tokens() -> frozenset[str]:
    """Return every single-word dialect, slang, and regional token so typo-correctors never mangle it."""
    global _PROTECTED_TOKENS_CACHE
    if _PROTECTED_TOKENS_CACHE is not None:
        return _PROTECTED_TOKENS_CACHE
    tokens: set[str] = set()
    for profile in DIALECT_PROFILES.values():
        for word, _gloss in profile.lexicon:
            w = word.lower().strip()
            if w:
                tokens.add(w)
                tokens.add(w.replace("'", ""))
        for phrase, _gloss in profile.phrases:
            for part in phrase.lower().split():
                clean = part.strip(".,!?;:")
                if len(clean) >= 3:
                    tokens.add(clean)
                    tokens.add(clean.replace("'", ""))
    tokens.update({
        "cannae", "dinnae", "winnae", "isnae", "didnae", "wouldnae", "shouldnae",
        "tryna", "finna", "ain't", "innit", "yous", "yiz", "bees", "man's",
    })
    _PROTECTED_TOKENS_CACHE = frozenset(tokens)
    return _PROTECTED_TOKENS_CACHE


def _normalize_spacing_and_caps(text: str) -> str:
    """Fix punctuation spacing and capitalize sentence starts cleanly."""
    out = re.sub(r"\s+", " ", text).strip()
    out = re.sub(r"\s+([,.;:?!])", r"\1", out)
    out = re.sub(r"\s+\u2014\s*", "\u2014", out)
    out = re.sub(r"\u2014\s+", "\u2014", out)
    # Capitalize start of text and letter immediately after [.!?] + space
    if out:
        out = out[0].upper() + out[1:]
    out = re.sub(r"([.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), out)
    # Ensure lone pronoun 'i' stays capitalized
    out = re.sub(r"(?<![A-Za-z'])i(?![A-Za-z'])", "I", out)
    return out


class RegionalDialectEngine:
    """Perceive, preserve, WSD-resolve, and grammatically decode 9 regional cultural varieties."""

    def __init__(self, profiles: dict[str, DialectProfile] | None = None) -> None:
        self.profiles = profiles or DIALECT_PROFILES

    def list_varieties(self) -> list[dict[str, str]]:
        return [
            {
                "dialect_id": p.dialect_id,
                "display_name": p.display_name,
                "region": p.region,
                "espeak_voice": p.espeak_voice,
                "summary": p.summary,
            }
            for p in self.profiles.values()
        ]

    def _apply_grammatical_rule(
        self,
        did: str,
        rule: DialectRule,
        decoded: str,
        sense_by_word: dict[str, dict[str, Any]],
    ) -> tuple[str, re.Match[str] | None]:
        """Apply morphosyntactic/pragmatic rules using POS/WSD gating and inflection."""
        pat = re.compile(rule.pattern, flags=re.IGNORECASE)
        first_match: re.Match[str] | None = None

        if rule.rule_id == "ulster_after_perfect":
            def _repl_after(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                participle = _past_participle(m.group(1))
                return f" has just {participle}"
            return pat.sub(_repl_after, decoded), first_match

        if rule.rule_id == "ulster_habitual_do_be":
            def _repl_dobe(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                subj = "he" if m.group(1).lower() == "does" else "they"
                return f"regularly {_present_verb(m.group(2), subj)}"
            return pat.sub(_repl_dobe, decoded), first_match

        if rule.rule_id == "mle_man_pronoun":
            def _repl_man(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                raw_m = m.group(0).lower()
                if "was" in raw_m:
                    return _match_case("I was", m.group(0))
                if "ain't" in raw_m:
                    return _match_case("I am not", m.group(0))
                return _match_case("I am", m.group(0))
            return pat.sub(_repl_man, decoded), first_match

        if rule.rule_id == "mle_bare_intensifier":
            def _repl_bare(m: re.Match[str]) -> str:
                nonlocal first_match
                nxt = m.group(1)
                bare_sense = sense_by_word.get("bare", {})
                syn = bare_sense.get("synset_id", "")
                # Concrete literal English 'bare stone / bare hands / bare floor' -> UNTOUCHED
                if syn == "bare.a.01" or syn == "bare.s.01" or bare_sense.get("domain") == "wordnet_standard":
                    return m.group(0)
                first_match = first_match or m
                if syn == "bare.mle.adv":
                    return _match_case(f"very {nxt}", m.group(0))
                return _match_case(f"a lot of {nxt}", m.group(0))
            return pat.sub(_repl_bare, decoded), first_match

        if rule.rule_id == "north_dead_intensifier":
            def _repl_dead(m: re.Match[str]) -> str:
                nonlocal first_match
                nxt = m.group(1)
                if nxt.lower() == "on":
                    return m.group(0)
                dead_sense = sense_by_word.get("dead", {})
                syn = dead_sense.get("synset_id", "")
                # Literal 'dead weight / dead man' -> UNTOUCHED
                if syn != "dead.regional.adv":
                    return m.group(0)
                first_match = first_match or m
                return _match_case(f"really {nxt}", m.group(0))
            return pat.sub(_repl_dead, decoded), first_match

        if rule.rule_id == "aave_habitual_be":
            def _repl_hab(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                subj, ger = m.group(1), m.group(2)
                verb = _present_verb(ger, subj)
                return _match_case(f"{subj} regularly {verb}", m.group(0))
            return pat.sub(_repl_hab, decoded), first_match

        if rule.rule_id == "aave_completive_done":
            def _repl_done(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                subj, verb = m.group(1), m.group(2)
                aux = _have_for_subject(subj)
                part = _past_participle(verb)
                return _match_case(f"{subj} {aux} already {part}", m.group(0))
            return pat.sub(_repl_done, decoded), first_match

        if rule.rule_id == "aave_negative_concord":
            def _repl_neg(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                neg_word = m.group(1).lower()
                opt_ger = m.group(2)
                if neg_word == "no":
                    return _match_case(f"is no {opt_ger}" if opt_ger else "is no", m.group(0))
                if opt_ger:
                    return _match_case(f"{neg_word} is {opt_ger}", m.group(0))
                return _match_case(f"{neg_word} is", m.group(0))
            return pat.sub(_repl_neg, decoded), first_match

        if rule.rule_id == "aave_finna":
            def _repl_finna(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                subj = m.group(1)
                cop = _copula_for_subject(subj)
                return _match_case(f"{subj} {cop} about to", m.group(0))
            return pat.sub(_repl_finna, decoded), first_match

        if rule.rule_id == "patois_nuh_verb":
            def _repl_nuh(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                return _match_case(f"do not {m.group(1)}", m.group(0))
            return pat.sub(_repl_nuh, decoded), first_match

        if rule.rule_id == "pidgin_verb_am":
            def _repl_pidgin_am(m: re.Match[str]) -> str:
                nonlocal first_match
                first_match = first_match or m
                return f"{m.group(1)} it"
            return pat.sub(_repl_pidgin_am, decoded), first_match

        m = pat.search(decoded)
        if not m:
            return decoded, None
        return pat.sub(lambda mm: _match_case(rule.replacement, mm.group(0)), decoded), m

    def analyze_and_decode(self, text: str) -> dict[str, Any]:
        """Detect regional/cultural dialects, run POS/WSD, and decode cleanly to Standard English."""
        raw = (text or "").strip()
        if not raw:
            return {
                "original_text": "",
                "detected_varieties": [],
                "primary_variety": "standard_plain",
                "recommended_espeak_voice": "en-gb",
                "is_dialect_rich": False,
                "morphosyntactic_rules": [],
                "pragmatic_markers": [],
                "polarity_notes": [],
                "lexical_hits": [],
                "word_sense_disambiguation": [],
                "slash_gloss_artifacts": 0,
                "decoded_canonical_english": "",
            }

        # Run genuine POS tagging + WordNet / regional polyseme WSD BEFORE substitution
        wsd_list = disambiguate_word_senses(raw)
        sense_by_word: dict[str, dict[str, Any]] = {}
        for entry in wsd_list:
            lw = entry["word"].lower()
            if lw not in sense_by_word or entry["domain"] != "wordnet_standard":
                sense_by_word[lw] = entry

        decoded = raw
        variety_scores: dict[str, float] = {}
        matched_rules: list[dict[str, str]] = []
        pragmatic_markers: list[str] = []
        polarity_notes: list[str] = []
        lexical_hits: list[dict[str, str]] = []

        # 1. Morphosyntactic, pragmatic polarity, and euphemism rules
        for did, profile in self.profiles.items():
            for rule in profile.rules:
                decoded, m = self._apply_grammatical_rule(did, rule, decoded, sense_by_word)
                if m is not None:
                    variety_scores[did] = variety_scores.get(did, 0.0) + 2.5
                    matched_rules.append({
                        "dialect_id": did,
                        "rule_id": rule.rule_id,
                        "kind": rule.kind,
                        "label": rule.label,
                        "matched": m.group(0),
                    })
                    if rule.kind in ("pragmatic_polarity", "euphemism"):
                        pragmatic_markers.append(f"{did}:{rule.rule_id} ({m.group(0)!r})")
                    if rule.polarity_note:
                        polarity_notes.append(rule.polarity_note)

        # 2. Multi-word idioms & regional phrases
        low_for_lex = raw.lower()
        for did, profile in self.profiles.items():
            for phrase, gloss in profile.phrases:
                pat = r"(?<![a-z'])" + re.escape(phrase) + r"(?![a-z'])"
                if re.search(pat, low_for_lex):
                    variety_scores[did] = variety_scores.get(did, 0.0) + 2.0
                    lexical_hits.append({
                        "dialect_id": did,
                        "term": phrase,
                        "gloss": gloss,
                        "match_type": "phrase",
                    })
                    clean_repl = _CLEAN_PHRASE_REPLACEMENTS.get(phrase, gloss.split("/")[0].strip())
                    if re.search(pat, decoded, flags=re.IGNORECASE):
                        decoded = re.sub(
                            pat,
                            lambda mm, r=clean_repl: _match_case(r, mm.group(0)),
                            decoded,
                            flags=re.IGNORECASE,
                        )

        # 3. Single-word lexicon (avoid double-counting tokens inside matched phrases)
        matched_phrase_words = {
            part
            for h in lexical_hits
            if h["match_type"] == "phrase"
            for part in h["term"].lower().split()
        }
        for did, profile in self.profiles.items():
            for term, gloss in profile.lexicon:
                if term in matched_phrase_words and len(term) <= 4:
                    continue
                # Respect WSD: if a polyseme resolved to its literal Standard English
                # WordNet sense (e.g. sound.n.01, gas.n.02, dead.a.01, cap.n.01),
                # do NOT score it as a regional dialect hit.
                if term in ("sound", "gas", "dead", "bare", "cap"):
                    ws = sense_by_word.get(term)
                    if ws and ws.get("domain") == "wordnet_standard":
                        continue
                pat = r"(?<![a-z'])" + re.escape(term) + r"(?![a-z'])"
                if re.search(pat, low_for_lex):
                    weight = 1.0 if len(term) > 3 else 0.75
                    variety_scores[did] = variety_scores.get(did, 0.0) + weight
                    lexical_hits.append({
                        "dialect_id": did,
                        "term": term,
                        "gloss": gloss,
                        "match_type": "word",
                    })
                    # Substitute clean Standard English glosses for unambiguous dialect tokens
                    if term not in _WSD_CONTROLLED_WORDS and term in _CLEAN_WORD_REPLACEMENTS:
                        clean_w = _CLEAN_WORD_REPLACEMENTS[term]
                        keep_case = term != "babylon"
                        if re.search(pat, decoded, flags=re.IGNORECASE):
                            decoded = re.sub(
                                pat,
                                lambda mm, r=clean_w, kc=keep_case: _match_case(r, mm.group(0)) if kc else r,
                                decoded,
                                flags=re.IGNORECASE,
                            )

        # 4. POS/WSD-gated substitutions for cultural polysemes (sound/gas/dead/cap)
        sound_entry = sense_by_word.get("sound")
        if sound_entry and sound_entry.get("synset_id") == "sound.irish_north.adj":
            decoded = re.sub(r"\bsound\b", "trustworthy", decoded, flags=re.IGNORECASE)
        gas_entry = sense_by_word.get("gas")
        if gas_entry and gas_entry.get("synset_id") == "gas.dublin.adj":
            decoded = re.sub(r"\bgas\b", "hilarious", decoded, flags=re.IGNORECASE)
        # Standalone 'finna' if no pronoun preceded it
        decoded = re.sub(r"\bfinna\b", "about to", decoded, flags=re.IGNORECASE)

        decoded = _normalize_spacing_and_caps(decoded)
        slash_artifacts = count_slash_gloss_artifacts(decoded)

        ranked = sorted(variety_scores.items(), key=lambda kv: (-kv[1], kv[0]))
        detected = [
            {
                "dialect_id": did,
                "display_name": self.profiles[did].display_name,
                "score": round(sc, 2),
                "espeak_voice": self.profiles[did].espeak_voice,
            }
            for did, sc in ranked
        ]
        primary = ranked[0][0] if ranked else "standard_plain"
        rec_voice = self.profiles[primary].espeak_voice if primary in self.profiles else "en-gb"

        return {
            "original_text": raw,
            "detected_varieties": detected,
            "primary_variety": primary,
            "recommended_espeak_voice": rec_voice,
            "is_dialect_rich": bool(ranked and ranked[0][1] >= 0.75),
            "morphosyntactic_rules": matched_rules,
            "pragmatic_markers": pragmatic_markers,
            "polarity_notes": list(dict.fromkeys(polarity_notes)),
            "lexical_hits": lexical_hits,
            "pos_tokens": tag_and_lemmatize(raw),
            "word_sense_disambiguation": wsd_list,
            "slash_gloss_artifacts": slash_artifacts,
            "decoded_canonical_english": decoded,
        }


__all__ = [
    "DIALECT_PROFILES",
    "DialectProfile",
    "DialectRule",
    "RegionalDialectEngine",
    "protected_dialect_tokens",
]
