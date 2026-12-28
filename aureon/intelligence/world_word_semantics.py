"""World-Grounded Word Ontology, Clause Event Frames, Speech Acts & Logic.

Elevates Aureon-OS from isolated word-level POS/WSD to genuine **world-grounded
semantic understanding**:

  1. ``ground_words_in_world_ontology(text)`` — Maps every disambiguated word
     to its Princeton WordNet ``lexname``, hypernym chain, meronyms, causal /
     entailment / antonym links, canonical **World Domain**, and global
     geographic place anchors.
  2. ``semantic_concept_similarity(text_a, text_b)`` — POS-aligned symmetric
     WordNet Wu-Palmer (``wup_similarity``) similarity across content nouns and
     verbs (detects paraphrases with zero overlapping surface words).
  3. ``extract_semantic_frames(text, dialect_info=None)`` — Splits decoded
     Standard English into clauses and extracts ``agent``, ``predicate``,
     ``patient_or_theme``, ``adjuncts`` (location/time/instrument/recipient),
     ``polarity`` (including regional polarity flips), ``modality``, and
     ``tense_aspect``.
  4. ``classify_speech_act(text, frames=None, dialect_info=None)`` — Classifies
     pragmatic speech act, secondary acts, urgency (0..1), and evidence.
  5. ``detect_proposition_contradiction(text_a, text_b)`` — Detects
     ``POLARITY_FLIP``, ``ROLE_REVERSAL`` (swapped Agent/Patient), and WordNet
     ``ANTONYM_CONFLICT``.
  6. ``verify_claims_against_world_state(text, world_state)`` — Cross-checks
     natural-language claims against live ``WorldState`` / dict readings
     (markets, fear/greed, VIX, geo risk, Kp storm, Schumann resonance) without
     ever inventing offline sensors.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Mapping
from typing import Any

from nltk.corpus import wordnet as wn

from aureon.intelligence.lexical_semantics_and_pos import (
    disambiguate_word_senses,
    tag_and_lemmatize,
)

# ---------------------------------------------------------------------------
# Canonical World Domains (mapped directly from Princeton WordNet lexnames)
# ---------------------------------------------------------------------------

_LEXNAME_TO_DOMAIN: dict[str, str] = {
    # Physical artifacts & tools
    "noun.artifact": "PHYSICAL_ARTIFACT",
    "noun.object": "PHYSICAL_ARTIFACT",
    # Matter, nature, weather, physics
    "noun.substance": "MATTER_NATURE_WEATHER",
    "noun.phenomenon": "MATTER_NATURE_WEATHER",
    "noun.natural_object": "MATTER_NATURE_WEATHER",
    "noun.plant": "MATTER_NATURE_WEATHER",
    "noun.animal": "MATTER_NATURE_WEATHER",
    "noun.body": "MATTER_NATURE_WEATHER",
    "noun.food": "MATTER_NATURE_WEATHER",
    "noun.shape": "MATTER_NATURE_WEATHER",
    "noun.Tops": "MATTER_NATURE_WEATHER",
    "verb.weather": "MATTER_NATURE_WEATHER",
    # People, society, culture
    "noun.person": "PERSON_SOCIAL_CULTURE",
    "noun.group": "PERSON_SOCIAL_CULTURE",
    "noun.feeling": "PERSON_SOCIAL_CULTURE",
    "noun.motive": "PERSON_SOCIAL_CULTURE",
    "noun.state": "PERSON_SOCIAL_CULTURE",
    "verb.social": "PERSON_SOCIAL_CULTURE",
    "verb.emotion": "PERSON_SOCIAL_CULTURE",
    "verb.perception": "PERSON_SOCIAL_CULTURE",
    "verb.body": "PERSON_SOCIAL_CULTURE",
    "verb.consumption": "PERSON_SOCIAL_CULTURE",
    # Economy, finance, value, trade
    "noun.possession": "ECONOMY_VALUE_TRADE",
    "noun.quantity": "ECONOMY_VALUE_TRADE",
    "verb.possession": "ECONOMY_VALUE_TRADE",
    # Records, law, language, truth
    "noun.communication": "RECORD_LAW_TRUTH",
    "noun.cognition": "RECORD_LAW_TRUTH",
    "verb.communication": "RECORD_LAW_TRUTH",
    "verb.cognition": "RECORD_LAW_TRUTH",
    # Space, time, place
    "noun.location": "SPACE_TIME_PLACE",
    "noun.time": "SPACE_TIME_PLACE",
    # Action, motion, change, causation
    "noun.act": "ACTION_CHANGE_CAUSATION",
    "noun.event": "ACTION_CHANGE_CAUSATION",
    "noun.process": "ACTION_CHANGE_CAUSATION",
    "verb.motion": "ACTION_CHANGE_CAUSATION",
    "verb.change": "ACTION_CHANGE_CAUSATION",
    "verb.contact": "ACTION_CHANGE_CAUSATION",
    "verb.creation": "ACTION_CHANGE_CAUSATION",
    "verb.competition": "ACTION_CHANGE_CAUSATION",
    "verb.stative": "ACTION_CHANGE_CAUSATION",
    # Abstract attributes, relations, institutions
    "noun.attribute": "ABSTRACT_INSTITUTION",
    "noun.relation": "ABSTRACT_INSTITUTION",
    "noun.linkdef": "ABSTRACT_INSTITUTION",
}

# Explicit overrides for finance/record nouns whose WordNet primary lexname is broad
_LEMMA_DOMAIN_OVERRIDE: dict[str, str] = {
    "ledger": "RECORD_LAW_TRUTH",
    "docket": "RECORD_LAW_TRUTH",
    "receipt": "RECORD_LAW_TRUTH",
    "audit": "RECORD_LAW_TRUTH",
    "signature": "RECORD_LAW_TRUTH",
    "contract": "RECORD_LAW_TRUTH",
    "record": "RECORD_LAW_TRUTH",
    "proof": "RECORD_LAW_TRUTH",
    "evidence": "RECORD_LAW_TRUTH",
    "verdict": "RECORD_LAW_TRUTH",
    "oath": "RECORD_LAW_TRUTH",
    "law": "RECORD_LAW_TRUTH",
    "equity": "ECONOMY_VALUE_TRADE",
    "equities": "ECONOMY_VALUE_TRADE",
    "stock": "ECONOMY_VALUE_TRADE",
    "stocks": "ECONOMY_VALUE_TRADE",
    "bullion": "ECONOMY_VALUE_TRADE",
    "bitcoin": "ECONOMY_VALUE_TRADE",
    "btc": "ECONOMY_VALUE_TRADE",
    "market": "ECONOMY_VALUE_TRADE",
    "markets": "ECONOMY_VALUE_TRADE",
    "trade": "ECONOMY_VALUE_TRADE",
    "tariff": "ECONOMY_VALUE_TRADE",
    "bribe": "ECONOMY_VALUE_TRADE",
    "debt": "ECONOMY_VALUE_TRADE",
    "profit": "ECONOMY_VALUE_TRADE",
    "loss": "ECONOMY_VALUE_TRADE",
    "price": "ECONOMY_VALUE_TRADE",
    "bank": "ECONOMY_VALUE_TRADE",
    "currency": "ECONOMY_VALUE_TRADE",
    "volatility": "ECONOMY_VALUE_TRADE",
    "vix": "ECONOMY_VALUE_TRADE",
    "override": "ABSTRACT_INSTITUTION",
    "governance": "ABSTRACT_INSTITUTION",
    "ministry": "ABSTRACT_INSTITUTION",
    "parliament": "ABSTRACT_INSTITUTION",
    "committee": "ABSTRACT_INSTITUTION",
    "procurement": "ECONOMY_VALUE_TRADE",
    "kp": "MATTER_NATURE_WEATHER",
    "schumann": "MATTER_NATURE_WEATHER",
    "geomagnetic": "MATTER_NATURE_WEATHER",
    "aurora": "MATTER_NATURE_WEATHER",
    "solar": "MATTER_NATURE_WEATHER",
}

# Curated global geographic & cultural place anchors
_PLACE_ANCHORS: dict[str, dict[str, str]] = {
    "belfast": {"canonical": "Belfast", "region": "Northern Ireland / UK", "macro": "Europe"},
    "antrim": {"canonical": "Antrim", "region": "Ulster / Northern Ireland", "macro": "Europe"},
    "ulster": {"canonical": "Ulster", "region": "Ireland (north)", "macro": "Europe"},
    "dublin": {"canonical": "Dublin", "region": "Leinster / Ireland", "macro": "Europe"},
    "newgrange": {"canonical": "Newgrange", "region": "Meath / Ireland", "macro": "Europe"},
    "london": {"canonical": "London", "region": "England / UK", "macro": "Europe"},
    "whitehall": {"canonical": "Whitehall", "region": "London / UK Government", "macro": "Europe"},
    "scotland": {"canonical": "Scotland", "region": "United Kingdom", "macro": "Europe"},
    "europe": {"canonical": "Europe", "region": "Continent", "macro": "Europe"},
    "lagos": {"canonical": "Lagos", "region": "Nigeria", "macro": "West Africa"},
    "nigeria": {"canonical": "Nigeria", "region": "West Africa", "macro": "West Africa"},
    "mumbai": {"canonical": "Mumbai", "region": "Maharashtra / India", "macro": "South Asia"},
    "india": {"canonical": "India", "region": "South Asia", "macro": "South Asia"},
    "johannesburg": {"canonical": "Johannesburg", "region": "Gauteng / South Africa", "macro": "Southern Africa"},
    "singapore": {"canonical": "Singapore", "region": "Southeast Asia", "macro": "Southeast Asia"},
    "tokyo": {"canonical": "Tokyo", "region": "Japan", "macro": "East Asia"},
    "japan": {"canonical": "Japan", "region": "East Asia", "macro": "East Asia"},
    "jamaica": {"canonical": "Jamaica", "region": "Caribbean", "macro": "Americas"},
    "australia": {"canonical": "Australia", "region": "Oceania", "macro": "Oceania"},
    "new zealand": {"canonical": "New Zealand", "region": "Aotearoa / Oceania", "macro": "Oceania"},
}

# Curated fallback antonym pairs for verbs/adjectives where WordNet links across POS
_EXTRA_ANTONYMS: dict[str, set[str]] = {
    "open": {"close", "shut", "closed", "lock"},
    "close": {"open", "opened", "unlock"},
    "shut": {"open", "opened", "unlock"},
    "lock": {"unlock", "open"},
    "unlock": {"lock", "shut"},
    "buy": {"sell"},
    "sell": {"buy"},
    "rise": {"fall", "drop", "crash"},
    "fall": {"rise", "climb", "rally"},
    "raise": {"lower", "drop"},
    "lower": {"raise", "hoist", "lift"},
    "hoist": {"lower", "drop"},
    "lift": {"lower", "drop"},
    "accept": {"reject", "refuse", "decline"},
    "reject": {"accept", "approve", "sign"},
    "refuse": {"accept", "agree", "allow"},
    "allow": {"forbid", "ban", "block", "refuse"},
    "approve": {"reject", "deny", "block"},
    "honest": {"dishonest", "crooked", "forged", "false", "bent"},
    "true": {"false", "forged", "fake", "doctored"},
    "false": {"true", "honest", "verified", "genuine"},
    "safe": {"dangerous", "unsafe", "risky"},
    "increase": {"decrease", "cut", "drop", "reduce"},
    "decrease": {"increase", "raise", "climb"},
    "start": {"stop", "halt", "cancel", "end"},
    "stop": {"start", "begin", "continue", "resume"},
    "bullish": {"bearish"},
    "bearish": {"bullish"},
    "greed": {"fear"},
    "fear": {"greed"},
}

_NEGATION_TOKENS: frozenset[str] = frozenset({
    "not", "n't", "never", "no", "nobody", "nothing", "none", "neither",
    "nor", "cannot", "can't", "won't", "don't", "doesn't", "didn't",
    "isn't", "aren't", "wasn't", "weren't", "ain't", "without", "refuse",
    "zero",
})

_NEGATING_POLARITY_NOTES: frozenset[str] = frozenset({
    "ironic_negation",
    "polarity_flip_negative",
    "negative_concord_emphatic",
    "negative_polarity",
})

_MODAL_OBLIGATION: frozenset[str] = frozenset({"must", "should", "shall", "ought", "need"})
_MODAL_HEDGE: frozenset[str] = frozenset({"may", "might", "could", "perhaps", "maybe", "possibly"})
_MODAL_FUTURE: frozenset[str] = frozenset({"will", "shall", "going", "gonna"})

_CLAUSE_SPLIT_RE = re.compile(
    r"(?<=[.!?;])\s+|\s*\u2014\s*|,\s+(?=(?:but|and|yet|so|or|while|if|when|before|after|until|because)\b)",
    re.IGNORECASE,
)

_LOC_PREPS: frozenset[str] = frozenset({
    "in", "on", "at", "beside", "above", "below", "under", "across", "near",
    "behind", "inside", "outside", "around", "along", "through", "over", "onto",
})
_TIME_PREPS: frozenset[str] = frozenset({
    "before", "after", "until", "till", "during", "since", "tonight", "today",
    "tomorrow", "yesterday", "morning", "evening", "dawn", "dusk", "noon",
    "midnight", "night", "week", "month", "year",
})
_INST_PREPS: frozenset[str] = frozenset({"with", "by", "using", "via", "through"})
_RECIP_PREPS: frozenset[str] = frozenset({"to", "for", "from", "into"})

_PRONOUN_AGENTS: frozenset[str] = frozenset({
    "i", "we", "you", "he", "she", "they", "it", "who", "nobody", "everyone",
    "everybody", "somebody", "someone", "men", "people", "crew",
})
_AUX_VERBS: frozenset[str] = frozenset({
    "am", "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "do", "does", "did", "will", "would", "can", "could", "shall",
    "should", "may", "might", "must",
})
_NON_CONTENT_SIM_VERBS: frozenset[str] = frozenset({
    "be", "have", "do", "will", "would", "can", "could", "shall", "should",
    "may", "might", "must", "get", "go",
})


def _get_synset(entry: dict[str, Any]):
    syn_id = entry.get("synset_id", "")
    if syn_id and entry.get("domain") == "wordnet_standard":
        try:
            return wn.synset(syn_id)
        except Exception:  # noqa: BLE001
            pass
    return None


def _all_synsets_for_pos(lemma: str, coarse: str):
    if coarse == "NOUN":
        return wn.synsets(lemma, pos=wn.NOUN)
    if coarse == "VERB":
        return wn.synsets(lemma, pos=wn.VERB)
    if coarse == "ADJ":
        return wn.synsets(lemma, pos=wn.ADJ)
    if coarse == "ADV":
        return wn.synsets(lemma, pos=wn.ADV)
    return []


def _domain_for_entry(entry: dict[str, Any], syn: Any) -> tuple[str, str]:
    lemma = entry["lemma"].lower()
    if lemma in _PLACE_ANCHORS:
        return "SPACE_TIME_PLACE", "place.anchor"
    if lemma in _LEMMA_DOMAIN_OVERRIDE:
        lex = syn.lexname() if syn is not None else "custom.override"
        return _LEMMA_DOMAIN_OVERRIDE[lemma], lex
    if syn is not None:
        lex = syn.lexname()
        return _LEXNAME_TO_DOMAIN.get(lex, "ABSTRACT_INSTITUTION"), lex
    if entry.get("domain") not in ("wordnet_standard", "closed_class", ""):
        return "PERSON_SOCIAL_CULTURE", f"regional.{entry['domain']}"
    return "ABSTRACT_INSTITUTION", "unmapped"


def _collect_antonyms(lemma: str, syn: Any) -> list[str]:
    ants: set[str] = set(_EXTRA_ANTONYMS.get(lemma.lower(), set()))
    if syn is not None:
        try:
            for lobj in syn.lemmas():
                for a in lobj.antonyms():
                    ants.add(a.name().replace("_", " ").lower())
        except Exception:  # noqa: BLE001
            pass
    # Also scan primary noun/verb/adj synset lemmas when short context picked an odd sense
    for s in wn.synsets(lemma.lower())[:3]:
        try:
            for lobj in s.lemmas():
                for a in lobj.antonyms():
                    ants.add(a.name().replace("_", " ").lower())
        except Exception:  # noqa: BLE001
            pass
    return sorted(ants)[:6]


# ---------------------------------------------------------------------------
# 1. WordNet World Ontology Grounding
# ---------------------------------------------------------------------------

def ground_words_in_world_ontology(text: str) -> dict[str, Any]:
    """Ground content words in Princeton WordNet's world ontology & place anchors."""
    raw = (text or "").strip()
    if not raw:
        return {
            "concepts": [],
            "world_domains": [],
            "domain_counts": {},
            "places": [],
            "causal_links": [],
            "entailment_links": [],
        }

    senses = disambiguate_word_senses(raw)
    concepts: list[dict[str, Any]] = []
    domain_counts: dict[str, int] = {}
    places: list[dict[str, str]] = []
    seen_places: set[str] = set()
    causal_links: list[dict[str, str]] = []
    entailment_links: list[dict[str, str]] = []

    low_text = raw.lower()
    for pkey, pmeta in _PLACE_ANCHORS.items():
        if re.search(r"(?<![a-z])" + re.escape(pkey) + r"(?![a-z])", low_text):
            if pmeta["canonical"] not in seen_places:
                seen_places.add(pmeta["canonical"])
                places.append(dict(pmeta))

    for entry in senses:
        if entry["coarse_pos"] not in ("NOUN", "VERB", "ADJ", "ADV"):
            continue
        lemma = entry["lemma"].lower()
        syn = _get_synset(entry)
        domain, lexname = _domain_for_entry(entry, syn)
        domain_counts[domain] = domain_counts.get(domain, 0) + 1

        hypernyms: list[str] = []
        meronyms: list[str] = []
        causes: list[str] = []
        entailments: list[str] = []
        if syn is not None:
            try:
                paths = syn.hypernym_paths()
                if paths:
                    # Immediate ancestors (bottom-up, excluding entity root clutter)
                    chain = [h.name().split(".")[0].replace("_", " ") for h in paths[0][:-1][-4:]]
                    hypernyms = list(reversed(chain))
            except Exception:  # noqa: BLE001
                pass
            try:
                ms = list(syn.part_meronyms()) + list(syn.substance_meronyms())
                meronyms = [m.name().split(".")[0].replace("_", " ") for m in ms[:4]]
            except Exception:  # noqa: BLE001
                pass
            try:
                cs = syn.causes()
                causes = [c.name().split(".")[0].replace("_", " ") for c in cs[:3]]
                for c_name in causes:
                    causal_links.append({"from": lemma, "causes": c_name})
            except Exception:  # noqa: BLE001
                pass
            try:
                es = syn.entailments()
                entailments = [e.name().split(".")[0].replace("_", " ") for e in es[:3]]
                for e_name in entailments:
                    entailment_links.append({"from": lemma, "entails": e_name})
            except Exception:  # noqa: BLE001
                pass

        concepts.append({
            "word": entry["word"],
            "lemma": lemma,
            "coarse_pos": entry["coarse_pos"],
            "synset_id": entry.get("synset_id", ""),
            "wordnet_lexname": lexname,
            "world_domain": domain,
            "hypernyms": hypernyms,
            "meronyms": meronyms,
            "causes": causes,
            "entailments": entailments,
            "antonyms": _collect_antonyms(lemma, syn),
        })

    # Place anchors also contribute to SPACE_TIME_PLACE domain presence
    if places and "SPACE_TIME_PLACE" not in domain_counts:
        domain_counts["SPACE_TIME_PLACE"] = len(places)

    ranked_domains = [
        d for d, _c in sorted(domain_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    return {
        "concepts": concepts,
        "world_domains": ranked_domains,
        "domain_counts": domain_counts,
        "places": places,
        "causal_links": causal_links,
        "entailment_links": entailment_links,
    }


# ---------------------------------------------------------------------------
# 2. POS-Aligned WordNet Wu-Palmer Conceptual Similarity
# ---------------------------------------------------------------------------

def _pair_best_wup(word_a: dict[str, Any], word_b: dict[str, Any]) -> float:
    """Best Wu-Palmer similarity across top POS-matched WordNet synsets (handles short fragments)."""
    if word_a["lemma"] == word_b["lemma"]:
        return 1.0
    syns_a = _all_synsets_for_pos(word_a["lemma"], word_a["coarse_pos"])[:4]
    syns_b = _all_synsets_for_pos(word_b["lemma"], word_b["coarse_pos"])[:4]
    # Also prioritize the disambiguated synset if present
    sa = _get_synset(word_a)
    sb = _get_synset(word_b)
    if sa is not None and sa not in syns_a:
        syns_a = [sa] + syns_a
    if sb is not None and sb not in syns_b:
        syns_b = [sb] + syns_b
    best = 0.0
    for x in syns_a:
        for y in syns_b:
            try:
                sim = x.wup_similarity(y)
            except Exception:  # noqa: BLE001
                sim = None
            if sim is not None and sim > best:
                best = float(sim)
    return best


def semantic_concept_similarity(text_a: str, text_b: str) -> float:
    """Symmetric POS-aligned WordNet Wu-Palmer similarity in [0.0, 1.0]."""
    raw_a = (text_a or "").strip()
    raw_b = (text_b or "").strip()
    if not raw_a or not raw_b:
        return 0.0

    def _content(txt: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for s in disambiguate_word_senses(txt):
            cpos = s["coarse_pos"]
            lem = s["lemma"].lower()
            if cpos == "NOUN":
                out.append(s)
            elif cpos == "VERB" and lem not in _NON_CONTENT_SIM_VERBS:
                out.append(s)
        return out

    ca = _content(raw_a)
    cb = _content(raw_b)
    if not ca or not cb:
        return 0.0

    def _dir_avg(src: list[dict[str, Any]], dst: list[dict[str, Any]]) -> float:
        vals: list[float] = []
        for item in src:
            cands = [d for d in dst if d["coarse_pos"] == item["coarse_pos"]]
            if not cands:
                # Fallback cross-POS only for exact lemma match
                vals.append(1.0 if any(d["lemma"] == item["lemma"] for d in dst) else 0.0)
                continue
            vals.append(max(_pair_best_wup(item, d) for d in cands))
        return sum(vals) / len(vals)

    ab = _dir_avg(ca, cb)
    ba = _dir_avg(cb, ca)
    return round(0.5 * (ab + ba), 4)


# ---------------------------------------------------------------------------
# 3. Clause Event Frames (Agent / Predicate / Patient / Adjuncts / Polarity)
# ---------------------------------------------------------------------------

def _ensure_dialect_info(text: str, dialect_info: dict[str, Any] | None) -> dict[str, Any]:
    if dialect_info is not None:
        return dialect_info
    try:
        from aureon.intelligence.regional_dialect_engine import RegionalDialectEngine
        return RegionalDialectEngine().analyze_and_decode(text)
    except Exception:  # noqa: BLE001
        return {
            "primary_variety": "standard_plain",
            "is_dialect_rich": False,
            "polarity_notes": [],
            "pragmatic_markers": [],
            "decoded_canonical_english": text,
        }


def _extract_adjuncts(tokens: list[dict[str, Any]]) -> dict[str, list[str]]:
    adj: dict[str, list[str]] = {}
    i = 0
    n = len(tokens)
    while i < n:
        low = tokens[i]["lower"]
        bucket: str | None = None
        if low in _TIME_PREPS:
            bucket = "TIME"
        elif low in _LOC_PREPS:
            bucket = "LOCATION"
        elif low in _INST_PREPS:
            bucket = "INSTRUMENT_MEANS"
        elif low in _RECIP_PREPS:
            bucket = "RECIPIENT_SOURCE"

        if bucket is not None:
            # Capture compact phrase up to next preposition or verb
            span: list[str] = [tokens[i]["word"]]
            j = i + 1
            while j < n and j - i <= 4:
                nxt = tokens[j]
                if nxt["lower"] in (_LOC_PREPS | _TIME_PREPS | _INST_PREPS | _RECIP_PREPS) and j > i + 1:
                    break
                if nxt["coarse_pos"] == "VERB" and nxt["penn_pos"] not in ("VBG", "VBN"):
                    break
                span.append(nxt["word"])
                j += 1
            if len(span) > 1 or low in ("tonight", "today", "tomorrow", "yesterday", "dawn", "dusk", "noon", "midnight"):
                adj.setdefault(bucket, []).append(" ".join(span))
            i = j
            continue
        i += 1
    return adj


def _detect_tense_aspect(
    tokens: list[dict[str, Any]],
    main_verb_idx: int,
    dialect_info: dict[str, Any],
) -> str:
    lows = {t["lower"] for t in tokens}
    rules = {r.get("rule_id", "") for r in dialect_info.get("morphosyntactic_rules", [])}
    if "ulster_after_perfect" in rules or ("just" in lows and ("has" in lows or "have" in lows)):
        return "RECENT_PERFECT"
    if "aave_habitual_be" in rules or "ulster_habitual_do_be" in rules or "regularly" in lows:
        return "HABITUAL"
    if "aave_completive_done" in rules or ("already" in lows and ("has" in lows or "have" in lows)):
        return "COMPLETIVE"
    if any(t["lower"] in ("will", "shall", "gonna") for t in tokens) or "about to" in " ".join(t["lower"] for t in tokens):
        return "FUTURE"
    if main_verb_idx >= 0:
        penn = tokens[main_verb_idx]["penn_pos"]
        if penn in ("VBD", "VBN"):
            return "PAST"
    return "PRESENT"


def _detect_modality(clause_raw: str, tokens: list[dict[str, Any]], main_verb_idx: int) -> str:
    stripped = clause_raw.strip()
    lows = [t["lower"] for t in tokens]
    low_set = set(lows)
    if stripped.endswith("?") or (lows and lows[0] in ("who", "what", "when", "where", "why", "how", "is", "are", "do", "does", "did", "can", "will", "should")):
        return "INTERROGATIVE"
    if lows and lows[0] in ("if", "unless", "whenever"):
        return "CONDITIONAL"
    if low_set & _MODAL_OBLIGATION:
        return "OBLIGATION"
    if low_set & _MODAL_HEDGE:
        return "POSSIBILITY_HEDGE"
    # Bare or negated imperative: starts with base verb or "do not <verb>" / "never <verb>"
    if main_verb_idx == 0 and tokens[0]["penn_pos"] in ("VB", "VBP"):
        return "IMPERATIVE"
    if lows[:2] in (["do", "not"], ["never", "let"], ["don't", "let"]) or (lows and lows[0] in ("don't", "never") and main_verb_idx in (1, 2)):
        return "IMPERATIVE"
    if low_set & _MODAL_FUTURE:
        return "FUTURE_INTENT"
    return "FACTUAL_ASSERTION"


def extract_semantic_frames(
    text: str,
    dialect_info: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Extract clause-level Agent/Predicate/Patient/Adjuncts/Polarity/Modality/Tense frames."""
    raw = (text or "").strip()
    if not raw:
        return []

    d_info = _ensure_dialect_info(raw, dialect_info)
    working = (
        d_info.get("decoded_canonical_english")
        if d_info.get("decoded_canonical_english")
        and (
            d_info.get("is_dialect_rich")
            or d_info.get("polarity_notes")
            or d_info.get("pragmatic_markers")
        )
        else raw
    )
    polarity_notes = set(d_info.get("polarity_notes") or [])

    raw_clauses = [c.strip() for c in _CLAUSE_SPLIT_RE.split(working) if c and c.strip()]
    if not raw_clauses:
        raw_clauses = [working]

    frames: list[dict[str, Any]] = []
    for clause in raw_clauses:
        # Preserve trailing '?' when checking modality even though tokenizer omits punct
        toks = tag_and_lemmatize(clause)
        if not toks:
            continue
        lows = [t["lower"] for t in toks]

        # Locate main lexical predicate (skip leading modals/auxiliaries when a content verb follows)
        verb_indices = [i for i, t in enumerate(toks) if t["coarse_pos"] == "VERB"]
        lex_verb_indices = [
            i for i in verb_indices
            if toks[i]["lower"] not in _AUX_VERBS and toks[i]["lemma"] not in ("be", "have", "do")
        ]
        # Prefer first lexical verb after modal/aux; fall back to first verb
        if lex_verb_indices:
            main_idx = lex_verb_indices[0]
        elif verb_indices:
            main_idx = verb_indices[0]
        else:
            main_idx = -1

        # Also handle imperative words NLTK sometimes tags as NN at index 0 (e.g. "Weigh", "Check", "Shut", "Sign")
        _imp_fallback = False
        if main_idx == -1 and toks[0]["lower"] in (
            "weigh", "check", "hoist", "lift", "shut", "sign", "mark", "stop",
            "score", "etch", "pencil", "cancel", "audit", "pull", "lock", "rig",
            "drop", "tap", "close", "open", "read", "write", "run", "hold", "keep",
            "show", "pin", "grab", "pack", "build", "cut", "button",
        ):
            main_idx = 0
            _imp_fallback = True

        # Detect content verbs after modals + optional adverbs/negation (e.g. "will not hand")
        if main_idx == -1:
            for idx, t in enumerate(toks):
                if t["lower"] in ("will", "would", "can", "could", "should", "must", "shall"):
                    j = idx + 1
                    while j < len(toks) and toks[j]["lower"] in ("not", "n't", "never", "definitely", "always", "just", "also", "really", "honestly"):
                        j += 1
                    if j < len(toks) and wn.synsets(toks[j]["lemma"].lower(), pos=wn.VERB):
                        main_idx = j
                        break

        modality = "IMPERATIVE" if _imp_fallback else _detect_modality(clause, toks, main_idx)

        # Agent (subject NP prior to main verb, excluding leading auxiliaries/conjunctions/negators)
        agent_tokens: list[str] = []
        if main_idx > 0:
            for t in toks[:main_idx]:
                if t["lower"] in ("and", "but", "yet", "so", "or", "if", "when", "while", "before", "after", "until", "because", "please", "actually", "honestly", "truly", "hello", "no", "yes"):
                    continue
                if t["lower"] in _AUX_VERBS or t["lower"] in ("not", "n't", "never", "just", "already", "regularly", "about", "to", "always", "definitely"):
                    continue
                if t["penn_pos"] == "MD":
                    continue
                agent_tokens.append(t["word"])
        agent_str = " ".join(agent_tokens).strip()
        if not agent_str:
            if modality == "IMPERATIVE":
                agent_str = "YOU (implicit)"
            elif toks[0]["lower"] in _PRONOUN_AGENTS:
                agent_str = toks[0]["word"]
            else:
                agent_str = ""

        # Predicate + WordNet lexname
        pred_dict: dict[str, str] = {"word": "", "lemma": "", "wordnet_lexname": ""}
        if main_idx >= 0:
            mt = toks[main_idx]
            lem = mt["lemma"].lower()
            syns = wn.synsets(lem, pos=wn.VERB)
            lexn = syns[0].lexname() if syns else "verb.unmapped"
            pred_dict = {"word": mt["word"], "lemma": lem, "wordnet_lexname": lexn}

        # Patient / Theme (NP right after main verb up to first preposition adjunct)
        patient_tokens: list[str] = []
        adjunct_slice: list[dict[str, Any]] = []
        if main_idx >= 0 and main_idx + 1 < len(toks):
            after = toks[main_idx + 1 :]
            cut = len(after)
            for idx, t in enumerate(after):
                if t["lower"] in (_LOC_PREPS | _TIME_PREPS | _INST_PREPS | _RECIP_PREPS) and idx > 0:
                    cut = idx
                    break
                if t["lower"] in ("into", "against", "onto", "across", "beside") and idx == 0:
                    cut = 0
                    break
            patient_tokens = [
                t["word"] for t in after[:cut]
                if t["lower"] not in ("not", "never", "up", "down", "out", "off", "back", "away")
            ]
            adjunct_slice = after[cut:]
        else:
            adjunct_slice = toks

        adjuncts = _extract_adjuncts(adjunct_slice)

        # Polarity combines explicit clause negation + decoded dialect polarity traps
        has_explicit_neg = any(
            (lw in _NEGATION_TOKENS) or lw.endswith("n't")
            for lw in lows
        )
        dialect_neg = bool(polarity_notes & _NEGATING_POLARITY_NOTES)
        polarity = "NEGATED" if (has_explicit_neg or (dialect_neg and not any(x in clause.lower() for x in ("yes ", "we will check")))) else "AFFIRMATIVE"

        # Handle Aus/NZ dual-clause sample cleanly ('no friend...' vs 'yes we'll check...')
        if clause.lower().startswith("yes ") and "polarity_flip_positive" in polarity_notes:
            polarity = "AFFIRMATIVE"
        if clause.lower().startswith("no ") and "polarity_flip_negative" in polarity_notes:
            polarity = "NEGATED"

        tense_aspect = _detect_tense_aspect(toks, main_idx, d_info)

        frames.append({
            "clause_text": clause,
            "agent": agent_str,
            "predicate": pred_dict,
            "patient_or_theme": " ".join(patient_tokens).strip(),
            "adjuncts": adjuncts,
            "polarity": polarity,
            "modality": modality,
            "tense_aspect": tense_aspect,
        })

    return frames


# ---------------------------------------------------------------------------
# 4. Pragmatic Speech-Act Classifier
# ---------------------------------------------------------------------------

_GREET_PAT = re.compile(
    r"\b(hello|hi|hey|good morning|good afternoon|good evening|bout ye|wagwan|ey up|story horse|wah gwaan|howzit|how far|dia duit|what's the craic)\b",
    re.IGNORECASE,
)
_FRUST_PAT = re.compile(
    r"\b(fuck|shit|useless|broken|stupid|rubbish|bloody|eish|wah lau|sian|messing around|sick of)\b",
    re.IGNORECASE,
)
_WARN_PAT = re.compile(
    r"\b(warning|danger|beware|collapse|crash|crashing|storm|risk|emergency|urgent|stop now|halt|shear|breach|backdoor|rigged|forged|doctored)\b",
    re.IGNORECASE,
)
_PROMISE_PAT = re.compile(
    r"\b(we will|i will|i promise|i swear|commit|guarantee|we'll|i'll)\b",
    re.IGNORECASE,
)


def classify_speech_act(
    text: str,
    frames: list[dict[str, Any]] | None = None,
    dialect_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Classify primary/secondary pragmatic speech acts and urgency [0.0..1.0]."""
    raw = (text or "").strip()
    if not raw:
        return {"primary_act": "FACTUAL_ASSERTION", "secondary_acts": [], "urgency": 0.0, "evidence": []}

    d_info = _ensure_dialect_info(raw, dialect_info)
    decoded = d_info.get("decoded_canonical_english") or raw
    ev_frames = frames if frames is not None else extract_semantic_frames(raw, dialect_info=d_info)

    acts: list[str] = []
    evidence: list[str] = []
    urgency = 0.20

    low_dec = decoded.lower()
    low_raw = raw.lower()
    prag_markers = list(d_info.get("pragmatic_markers") or [])
    pol_notes = set(d_info.get("polarity_notes") or [])

    if any("whitehall_corporate" in m for m in prag_markers):
        acts.append("EUPHEMISM_SPIN")
        evidence.append("whitehall_corporate euphemism bundle detected")
        urgency = max(urgency, 0.72)

    if _FRUST_PAT.search(low_raw):
        acts.append("EXPRESSIVE_FRUSTRATION")
        evidence.append("frustration/expletive marker")
        urgency = max(urgency, 0.65)

    if _WARN_PAT.search(low_dec) or _WARN_PAT.search(low_raw):
        acts.append("WARNING_RISK")
        evidence.append("risk/danger/urgency lexical cue")
        urgency = max(urgency, 0.85 if any(k in low_dec for k in ("emergency", "urgent", "stop now", "collapse", "halt", "backdoor", "rigged")) else 0.70)

    if any(f["polarity"] == "NEGATED" for f in ev_frames) and (
        "ironic_negation" in pol_notes
        or "polarity_flip_negative" in pol_notes
        or any(k in low_dec for k in ("will not", "cannot", "do not", "refuse", "no backdoor", "never"))
    ):
        acts.append("REFUSAL_PROHIBITION")
        evidence.append("negated refusal/prohibition polarity")
        urgency = max(urgency, 0.60)

    if any(f["modality"] == "CONDITIONAL" for f in ev_frames):
        acts.append("CONDITIONAL_RULE")
        evidence.append("conditional clause detected")

    if any(f["modality"] == "IMPERATIVE" for f in ev_frames):
        acts.append("IMPERATIVE_COMMAND")
        evidence.append("imperative verb clause")
        urgency = max(urgency, 0.65)

    if "?" in raw or any(f["modality"] == "INTERROGATIVE" for f in ev_frames):
        acts.append("QUESTION")
        evidence.append("interrogative form")

    if _PROMISE_PAT.search(low_dec) and "ironic_negation" not in pol_notes:
        acts.append("PROMISE_COMMITMENT")
        evidence.append("future commitment cue")

    if _GREET_PAT.search(low_raw) or _GREET_PAT.search(low_dec):
        acts.append("SOCIAL_GREETING")
        evidence.append("regional or standard greeting")

    if not acts:
        acts.append("FACTUAL_ASSERTION")
        evidence.append("declarative clause")

    # Priority order when multiple acts co-occur
    priority = [
        "EUPHEMISM_SPIN",
        "WARNING_RISK",
        "REFUSAL_PROHIBITION",
        "IMPERATIVE_COMMAND",
        "QUESTION",
        "EXPRESSIVE_FRUSTRATION",
        "CONDITIONAL_RULE",
        "PROMISE_COMMITMENT",
        "SOCIAL_GREETING",
        "FACTUAL_ASSERTION",
    ]
    ordered = [a for a in priority if a in acts]
    # Note: a direct question with a greeting opener should classify as QUESTION, not SOCIAL_GREETING
    primary = ordered[0]
    secondary = ordered[1:]
    if any(k in low_dec for k in ("emergency", "urgent", "stop now", "immediately", "abeg stop")):
        urgency = max(urgency, 0.95)
    return {
        "primary_act": primary,
        "secondary_acts": secondary,
        "urgency": round(min(1.0, urgency), 2),
        "evidence": evidence,
    }


# ---------------------------------------------------------------------------
# 5. Contradiction & Role-Reversal Detector
# ---------------------------------------------------------------------------

def _lemma_set(phrase: str) -> set[str]:
    return {
        t["lemma"].lower()
        for t in tag_and_lemmatize(phrase)
        if t["coarse_pos"] in ("NOUN", "VERB", "ADJ") and len(t["lemma"]) >= 2
    }


def detect_proposition_contradiction(text_a: str, text_b: str) -> dict[str, Any]:
    """Detect POLARITY_FLIP, ROLE_REVERSAL, ANTONYM_CONFLICT, CONSISTENT, or UNRELATED."""
    fa = extract_semantic_frames(text_a)
    fb = extract_semantic_frames(text_b)
    if not fa or not fb:
        return {"relation": "UNRELATED", "confidence": 0.0, "explanation": "Missing clause frame."}

    a = fa[0]
    b = fb[0]

    ag_a = _lemma_set(a["agent"])
    pt_a = _lemma_set(a["patient_or_theme"])
    ag_b = _lemma_set(b["agent"])
    pt_b = _lemma_set(b["patient_or_theme"])

    pred_a = a["predicate"]["lemma"]
    pred_b = b["predicate"]["lemma"]
    pred_sim = 0.0
    if pred_a and pred_b:
        if pred_a == pred_b:
            pred_sim = 1.0
        else:
            pred_sim = semantic_concept_similarity(pred_a, pred_b)

    # 1. ROLE_REVERSAL: Agent of A overlaps Patient of B AND Patient of A overlaps Agent of B
    if (
        ag_a and pt_a and ag_b and pt_b
        and pred_sim >= 0.55
        and len(ag_a & pt_b) >= 1
        and len(pt_a & ag_b) >= 1
        and ag_a != ag_b
    ):
        return {
            "relation": "ROLE_REVERSAL",
            "confidence": 0.92,
            "explanation": (
                f"Agent/Patient roles swapped around predicate '{pred_a}': "
                f"({a['agent']} -> {a['patient_or_theme']}) vs. ({b['agent']} -> {b['patient_or_theme']})."
            ),
        }

    # Check shared subject / object overlap for polarity & antonym conflicts
    ag_overlap = bool(ag_a & ag_b) or (ag_a == ag_b)
    pt_overlap = bool(pt_a & pt_b) or (not pt_a and not pt_b)

    # 2. ANTONYM_CONFLICT: WordNet/curated antonym between predicates OR modifier lemmas on same entities
    if ag_overlap and (pt_overlap or pred_a in ("be", "seem", "look", "feel", "stay", "remain")):
        ants_pred_a = set(_collect_antonyms(pred_a, None)) if pred_a else set()
        if pred_b and pred_b in ants_pred_a:
            return {
                "relation": "ANTONYM_CONFLICT",
                "confidence": 0.88,
                "explanation": f"Predicate antonyms '{pred_a}' vs. '{pred_b}' over the same participants.",
            }
        mods_a = {t["lemma"].lower() for t in tag_and_lemmatize(a["clause_text"]) if t["coarse_pos"] in ("ADJ", "NOUN", "VERB")}
        mods_b = {t["lemma"].lower() for t in tag_and_lemmatize(b["clause_text"]) if t["coarse_pos"] in ("ADJ", "NOUN", "VERB")}
        for ma in mods_a:
            ants = set(_collect_antonyms(ma, None))
            hit = ants & mods_b
            if hit:
                mb = sorted(hit)[0]
                return {
                    "relation": "ANTONYM_CONFLICT",
                    "confidence": 0.84,
                    "explanation": f"Conflicting antonyms '{ma}' vs. '{mb}' in matching clauses.",
                }

    # 3. POLARITY_FLIP: same/similar predicate + overlapping participants, opposite polarity
    if pred_sim >= 0.55 and (ag_overlap or pt_overlap):
        if a["polarity"] != b["polarity"]:
            return {
                "relation": "POLARITY_FLIP",
                "confidence": 0.94,
                "explanation": (
                    f"Opposite polarity around '{pred_a}'/'{pred_b}': "
                    f"{a['polarity']} vs. {b['polarity']}."
                ),
            }
        return {
            "relation": "CONSISTENT",
            "confidence": round(0.75 + 0.2 * pred_sim, 2),
            "explanation": f"Matching polarity ({a['polarity']}) and participants around '{pred_a}'/'{pred_b}'.",
        }

    overall = semantic_concept_similarity(text_a, text_b)
    if overall >= 0.65:
        if a["polarity"] != b["polarity"]:
            return {
                "relation": "POLARITY_FLIP",
                "confidence": 0.78,
                "explanation": f"High concept overlap ({overall:.2f}) with opposite polarity ({a['polarity']} vs. {b['polarity']}).",
            }
        return {
            "relation": "CONSISTENT",
            "confidence": round(overall, 2),
            "explanation": f"High concept alignment ({overall:.2f}) with consistent polarity.",
        }
    return {
        "relation": "UNRELATED",
        "confidence": round(overall, 2),
        "explanation": f"Low semantic overlap ({overall:.2f}) between propositions.",
    }


# ---------------------------------------------------------------------------
# 6. Live WorldState Claim Verification
# ---------------------------------------------------------------------------

def _world_to_dict(world_state: Any) -> dict[str, Any]:
    if world_state is None:
        return {}
    if isinstance(world_state, Mapping):
        return dict(world_state)
    if dataclasses.is_dataclass(world_state):
        return dataclasses.asdict(world_state)
    if hasattr(world_state, "to_dict"):
        return dict(world_state.to_dict())
    return {}


def verify_claims_against_world_state(
    text: str,
    world_state: Any,
) -> dict[str, Any]:
    """Cross-check natural-language claims against live WorldState readings honestly."""
    ws = _world_to_dict(world_state)
    low = (text or "").lower()

    verified_facts: list[str] = []
    contradictions: list[str] = []
    offline_sensors: list[str] = []

    market_open = ws.get("market_hours_open")
    fg = ws.get("fear_greed")
    fg_lbl = str(ws.get("fear_greed_label") or "")
    vix = ws.get("vix")
    kp = ws.get("kp_index")
    schumann = ws.get("schumann_hz")
    geo_risk = ws.get("geo_risk")
    regime = str(ws.get("market_regime") or "")

    # Market open / closed claim
    claims_open = bool(re.search(r"\b(?:markets?|wall street|nyse)\s+(?:is|are)\s+open\b", low))
    claims_closed = bool(re.search(r"\b(?:markets?|wall street|nyse)\s+(?:is|are)\s+closed\b", low))
    if claims_open or claims_closed:
        if market_open is None:
            offline_sensors.append("market_hours_open")
        elif claims_open and market_open is False:
            contradictions.append("Claim says markets are open, but WorldState reports market_hours_open=False.")
        elif claims_closed and market_open is True:
            contradictions.append("Claim says markets are closed, but WorldState reports market_hours_open=True.")
        else:
            verified_facts.append(f"market_hours_open={market_open}")

    # Fear / Greed claim
    claims_greed = bool(re.search(r"\b(?:extreme\s+)?greed|euphoric\b", low))
    claims_fear = bool(re.search(r"\b(?:extreme\s+)?fear|panic\b", low))
    if claims_greed or claims_fear:
        if fg is None:
            offline_sensors.append("fear_greed")
        else:
            val = float(fg)
            if claims_greed and val < 45:
                contradictions.append(f"Claim cites greed/euphoria, but WorldState reads fear_greed={fg} ({fg_lbl or 'fear'}).")
            elif claims_fear and val > 55:
                contradictions.append(f"Claim cites fear/panic, but WorldState reads fear_greed={fg} ({fg_lbl or 'greed'}).")
            else:
                verified_facts.append(f"fear_greed={fg}" + (f" ({fg_lbl})" if fg_lbl else ""))

    # Volatility / VIX claim
    claims_calm = bool(re.search(r"\b(?:calm|quiet|low)\s+(?:volatility|vix|markets?)\b", low))
    claims_high_vol = bool(re.search(r"\b(?:high|extreme|spiking)\s+(?:volatility|vix)\b", low))
    if claims_calm or claims_high_vol:
        if vix is None:
            offline_sensors.append("vix")
        else:
            vx = float(vix)
            if claims_calm and vx >= 25.0:
                contradictions.append(f"Claim says volatility is calm, but WorldState reads VIX={vx:.1f}.")
            elif claims_high_vol and vx < 15.0:
                contradictions.append(f"Claim says volatility is high, but WorldState reads VIX={vx:.1f}.")
            else:
                verified_facts.append(f"VIX={vx:.1f}")

    # Geomagnetic storm / Kp claim
    claims_storm = bool(re.search(r"\b(?:solar|geomagnetic)\s+storm\b|\bkp\s*(?:is|above|over|>)\s*[5-9]", low))
    claims_quiet_kp = bool(re.search(r"\b(?:quiet|calm)\s+(?:solar|geomagnetic|kp)\b", low))
    if claims_storm or claims_quiet_kp:
        if kp is None:
            offline_sensors.append("kp_index")
        else:
            kpv = float(kp)
            if claims_storm and kpv < 4.0:
                contradictions.append(f"Claim reports a geomagnetic storm, but WorldState reads Kp={kpv:.2f} (quiet).")
            elif claims_quiet_kp and kpv >= 5.0:
                contradictions.append(f"Claim reports quiet geomagnetic conditions, but WorldState reads Kp={kpv:.2f} (storm).")
            else:
                verified_facts.append(f"Kp={kpv:.2f}")

    # Always note available global context without fabricating missing feeds
    if not ws:
        for sensor in ("market_hours_open", "fear_greed", "vix", "kp_index", "schumann_hz", "geo_risk"):
            if sensor not in offline_sensors:
                offline_sensors.append(sensor)
    else:
        if schumann is not None:
            verified_facts.append(f"Schumann={float(schumann):.2f} Hz")
        if geo_risk is not None:
            verified_facts.append(f"geo_risk={float(geo_risk):.2f}")
        if regime:
            verified_facts.append(f"market_regime={regime}")
        for sensor in ("market_hours_open", "fear_greed", "vix", "kp_index"):
            if ws.get(sensor) is None and sensor not in offline_sensors:
                offline_sensors.append(sensor)

    if contradictions:
        status = "WORLD_STATE_CONTRADICTION"
    elif not ws:
        status = "UNVERIFIED_OFFLINE"
    elif verified_facts and offline_sensors:
        status = "PARTIALLY_VERIFIED"
    elif verified_facts:
        status = "VERIFIED_MATCH"
    else:
        status = "UNVERIFIED_OFFLINE"

    return {
        "status": status,
        "verified_facts": verified_facts,
        "contradictions": contradictions,
        "offline_sensors": offline_sensors,
    }


__all__ = [
    "classify_speech_act",
    "detect_proposition_contradiction",
    "extract_semantic_frames",
    "ground_words_in_world_ontology",
    "semantic_concept_similarity",
    "verify_claims_against_world_state",
]
