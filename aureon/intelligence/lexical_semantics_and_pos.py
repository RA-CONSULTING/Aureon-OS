"""POS Tagging, WordNet Word-Sense Disambiguation & Noun/Verb Craft Engine.

Provides Aureon-OS with genuine syntactic part-of-speech analysis, morphological
lemmatization, POS-gated regional polysemy resolution, Princeton WordNet
Adapted Lesk word-sense disambiguation, and quantitative noun/verb craft
diagnostics:

  1. ``tag_and_lemmatize(text)`` — Contraction-preserving tokenizer + Penn
     Treebank POS tagger (``averaged_perceptron_tagger_eng``) + WordNet
     lemmatization.
  2. ``disambiguate_word_senses(text)`` — Two-layer WSD:
       * Layer A: POS- and context-gated cultural polyseme rules covering
         ``sound``, ``gas``, ``bare``, ``dead``, ``lift``, ``cap``/``capping``,
         and ``bank``.
       * Layer B: POS-constrained Adapted Lesk scoring against Princeton
         WordNet synset definitions, examples, and hypernym definitions.
  3. ``analyze_noun_verb_craft(text)`` — Measures strong lexical verb precision
     (vs. light support verbs), adjective-to-verb ratio, stacked ``JJ JJ NN``
     clutter, Latinate nominalization bloat, WordNet taxonomic noun/verb depth
     (``min_depth()``), and ungrammatical slash-gloss artifact leaks.
"""

from __future__ import annotations

import re
import statistics
from typing import Any

import nltk
from nltk.corpus import wordnet as wn
from nltk.stem import WordNetLemmatizer

_LEMMATIZER = WordNetLemmatizer()

# Preserve contractions (ain't, he's, don't, we've, c'mere) and hyphenated compounds
_TOKEN_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?(?:-[A-Za-z]+)?|[.,;:!?\u2014]")

# Light support verbs (Jespersen 1965 / Huddleston & Pullum) — weak syntactic props
LIGHT_VERBS: frozenset[str] = frozenset({
    "be", "have", "do", "get", "make", "put", "take", "go", "come",
    "give", "keep", "seem", "let",
})

_NOMINALIZATION_RE = re.compile(
    r"^[a-z]{4,}(?:tion|sion|ment|ity|ance|ence|ism|ization)$",
    re.IGNORECASE,
)

# Concrete physical nouns where 'bare' retains literal Standard English meaning (uncovered)
_CONCRETE_BARE_NOUNS: frozenset[str] = frozenset({
    "stone", "stones", "hand", "hands", "wood", "floor", "wall", "walls",
    "skin", "knuckle", "knuckles", "wire", "foot", "feet", "rock", "board",
    "steel", "iron", "brick", "branch", "branches", "earth", "bone", "bones",
    "metal", "chest", "neck", "shoulder", "shoulders", "timber", "table",
})

_ANIMATE_SOUND_NOUNS: frozenset[str] = frozenset({
    "mate", "lad", "lass", "man", "woman", "bloke", "geezer", "guy", "girl",
    "folk", "folks", "people", "crew", "skin", "fella", "fellow", "friend",
    "one", "ones", "bunch", "crowd", "team", "boss",
})

_RIVER_BANK_CONTEXT: frozenset[str] = frozenset({
    "river", "water", "shore", "mud", "grass", "canal", "stream", "lough",
    "tide", "slope", "reed", "reeds", "flood", "boat", "oar", "oars", "bridge",
    "sand", "shingle", "silt", "sea", "wave", "waves", "wet", "steep", "moss",
    "stone", "stones",
})

_FINANCE_BANK_CONTEXT: frozenset[str] = frozenset({
    "money", "cash", "pound", "pounds", "dollar", "dollars", "balance",
    "account", "accounts", "cheque", "check", "trade", "trades", "loan",
    "debt", "deposit", "vault", "wire", "transfer", "ledger", "credit",
    "interest", "mortgage", "profit", "loss", "fund", "funds", "capital",
})

_STOP_LESK: frozenset[str] = frozenset({
    "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "from", "with",
    "as", "is", "are", "was", "were", "be", "been", "being", "it", "its", "that",
    "this", "these", "those", "and", "or", "but", "not", "no", "if", "so", "he",
    "she", "they", "we", "you", "i", "me", "my", "his", "her", "our", "their",
    "very", "just", "has", "have", "had", "do", "does", "did", "can", "will",
    "would", "could", "should", "one", "two", "more", "most", "some", "any",
    "all", "such", "than", "then", "also", "when", "where", "who", "which",
})

_SLASH_GLOSS_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\s/\s"),
    re.compile(r"\b(?:is/are|I/he|he/she)\b"),
    re.compile(r"\(speaker or crew\)", re.IGNORECASE),
    re.compile(r"\bnot nobody\b", re.IGNORECASE),
    re.compile(r"\bno let\b", re.IGNORECASE),
    re.compile(r"\bthey [a-z]+ly [a-z]+ing\b", re.IGNORECASE),
    re.compile(r"\(emphatically true:", re.IGNORECASE),
)


def _penn_to_coarse(penn: str) -> str:
    if penn.startswith("NN"):
        return "NOUN"
    if penn.startswith("VB"):
        return "VERB"
    if penn.startswith("JJ"):
        return "ADJ"
    if penn.startswith("RB"):
        return "ADV"
    return "OTHER"


def _coarse_to_wn_pos(coarse: str) -> str | None:
    if coarse == "NOUN":
        return wn.NOUN
    if coarse == "VERB":
        return wn.VERB
    if coarse == "ADJ":
        return wn.ADJ
    if coarse == "ADV":
        return wn.ADV
    return None


def _safe_lemma(word: str, coarse: str) -> str:
    low = word.lower()
    if low in ("'s", "s"):
        return "be"
    if low in ("'re", "are", "is", "am", "was", "were", "been", "being"):
        return "be"
    if low in ("'ve", "has", "had", "having"):
        return "have"
    if low in ("'d",):
        return "would"
    wn_pos = _coarse_to_wn_pos(coarse)
    if wn_pos is None:
        return low
    try:
        return _LEMMATIZER.lemmatize(low, pos=wn_pos)
    except Exception:  # noqa: BLE001
        return low


def tag_and_lemmatize(text: str) -> list[dict[str, Any]]:
    """Tokenize (preserving contractions), Penn-Treebank POS-tag, and WordNet-lemmatize."""
    raw = (text or "").strip()
    if not raw:
        return []
    tokens = _TOKEN_RE.findall(raw)
    word_tokens = [t for t in tokens if any(ch.isalpha() for ch in t)]
    if not word_tokens:
        return []

    tagged = nltk.pos_tag(word_tokens, tagset=None)
    result: list[dict[str, Any]] = []
    for idx, (tok, penn) in enumerate(tagged):
        coarse = _penn_to_coarse(penn)
        # Treat contraction aux verbs explicitly so copula counts stay honest
        low = tok.lower()
        if low in ("ain't", "is", "are", "was", "were", "am", "be", "been"):
            coarse = "VERB"
        lemma = _safe_lemma(tok, coarse)
        result.append({
            "index": idx,
            "word": tok,
            "lower": low,
            "lemma": lemma,
            "penn_pos": penn,
            "coarse_pos": coarse,
        })
    return result


def _lesk_gloss_tokens(synset: Any) -> set[str]:
    pieces = [synset.definition(), " ".join(synset.examples())]
    try:
        for hyp in synset.hypernyms()[:2]:
            pieces.append(hyp.definition())
    except Exception:  # noqa: BLE001
        pass
    blob = " ".join(pieces).lower()
    raw_words = re.findall(r"[a-z]+", blob)
    return {
        _LEMMATIZER.lemmatize(w)
        for w in raw_words
        if len(w) >= 3 and w not in _STOP_LESK
    }


def _best_wordnet_synset(
    lemma: str,
    word: str,
    coarse: str,
    context_lemmas: set[str],
    *,
    preferred_name: str | None = None,
) -> tuple[str, str, int]:
    """Select the highest-scoring WordNet synset matching exact POS via Adapted Lesk."""
    if preferred_name:
        try:
            syn = wn.synset(preferred_name)
            return syn.name(), syn.definition(), int(syn.min_depth())
        except Exception:  # noqa: BLE001
            pass

    wn_pos = _coarse_to_wn_pos(coarse)
    if wn_pos is None:
        return "", "", 0

    candidates = wn.synsets(lemma, pos=wn_pos)
    if not candidates and word.lower() != lemma:
        candidates = wn.synsets(word.lower(), pos=wn_pos)
    if not candidates:
        return "", "", 0

    best_syn = candidates[0]
    best_score = -1.0
    for rank, syn in enumerate(candidates[:12]):
        gloss_set = _lesk_gloss_tokens(syn)
        overlap = len(context_lemmas & gloss_set)
        # Small frequency prior (WordNet orders senses by SemCor corpus frequency)
        score = float(overlap) + (0.15 / (rank + 1))
        if score > best_score:
            best_score = score
            best_syn = syn

    try:
        depth = int(best_syn.min_depth())
    except Exception:  # noqa: BLE001
        depth = 0
    return best_syn.name(), best_syn.definition(), depth


def disambiguate_word_senses(text: str) -> list[dict[str, Any]]:
    """Disambiguate nouns, verbs, adjectives, and regional cultural polysemes by POS & context."""
    tagged = tag_and_lemmatize(text)
    if not tagged:
        return []

    n = len(tagged)
    context_lemmas = {
        t["lemma"]
        for t in tagged
        if t["coarse_pos"] in ("NOUN", "VERB", "ADJ", "ADV")
        and len(t["lemma"]) >= 3
        and t["lemma"] not in _STOP_LESK
    }
    raw_lower_set = {t["lower"] for t in tagged}

    senses: list[dict[str, Any]] = []
    for i, tok in enumerate(tagged):
        low = tok["lower"]
        lemma = tok["lemma"]
        penn = tok["penn_pos"]
        coarse = tok["coarse_pos"]
        prev_tok = tagged[i - 1] if i > 0 else None
        prev2_tok = tagged[i - 2] if i > 1 else None
        next_tok = tagged[i + 1] if i + 1 < n else None
        prev_l = prev_tok["lower"] if prev_tok else ""
        prev2_l = prev2_tok["lower"] if prev2_tok else ""
        next_l = next_tok["lower"] if next_tok else ""
        next_c = next_tok["coarse_pos"] if next_tok else ""

        # Check Layer A: POS- & context-gated regional cultural polysemes
        resolved_override: dict[str, Any] | None = None

        if low == "sound":
            pred_cue = (
                prev_l in ("dead", "pure", "proper", "real", "really", "very", "so", "is", "are", "was", "were", "he's", "she's", "they're", "you're")
                or (prev2_l in ("he's", "she's", "he", "she", "they", "you") and prev_l in ("is", "are", "was", "dead", "pure", "proper", "real"))
            )
            anim_mod = next_l in _ANIMATE_SOUND_NOUNS
            if (prev_l in ("the", "a", "an", "that", "this") and next_l in ("of", "from", "made", "rang", "echoed")) or (
                penn == "NN" and not pred_cue and not anim_mod
            ):
                syn_id, defn, depth = _best_wordnet_synset("sound", low, "NOUN", context_lemmas, preferred_name="sound.n.01")
                resolved_override = {
                    "coarse_pos": "NOUN",
                    "synset_id": syn_id,
                    "domain": "wordnet_standard",
                    "definition": defn,
                    "wordnet_depth": depth,
                }
            elif pred_cue or anim_mod or coarse == "ADJ":
                resolved_override = {
                    "coarse_pos": "ADJ",
                    "synset_id": "sound.irish_north.adj",
                    "domain": "hiberno_english_regional",
                    "definition": "trustworthy, decent, reliable, fair",
                    "wordnet_depth": 4,
                }

        elif low == "gas":
            fun_cue = (
                prev_l in ("pure", "dead", "so", "absolute", "totally", "really", "was", "is", "it's", "that's", "thats")
                or (prev2_l in ("that", "it", "he", "she") and prev_l in ("is", "was", "'s", "pure", "dead"))
            )
            if fun_cue and not (next_l in ("tank", "pipe", "line", "valve", "stove", "leak", "mask", "cylinder", "pump")):
                resolved_override = {
                    "coarse_pos": "ADJ",
                    "synset_id": "gas.dublin.adj",
                    "domain": "dublin_irish_regional",
                    "definition": "hilarious, very funny",
                    "wordnet_depth": 4,
                }
            else:
                syn_id, defn, depth = _best_wordnet_synset("gas", low, "NOUN", context_lemmas, preferred_name="gas.n.02")
                resolved_override = {
                    "coarse_pos": "NOUN",
                    "synset_id": syn_id,
                    "domain": "wordnet_standard",
                    "definition": defn,
                    "wordnet_depth": depth,
                }

        elif low == "bare":
            if next_l in _CONCRETE_BARE_NOUNS:
                syn_id, defn, depth = _best_wordnet_synset("bare", low, "ADJ", context_lemmas, preferred_name="bare.a.01")
                resolved_override = {
                    "coarse_pos": "ADJ",
                    "synset_id": syn_id,
                    "domain": "wordnet_standard",
                    "definition": defn,
                    "wordnet_depth": depth,
                }
            elif next_c == "ADJ" or next_l in ("cold", "vexed", "mad", "peak", "peng", "loud", "tired", "long", "heavy", "bad"):
                resolved_override = {
                    "coarse_pos": "ADV",
                    "synset_id": "bare.mle.adv",
                    "domain": "london_mle_regional",
                    "definition": "very, extremely",
                    "wordnet_depth": 3,
                }
            elif next_c == "NOUN" or next_l in ("pressure", "money", "people", "noise", "heat", "drama", "talk", "work"):
                resolved_override = {
                    "coarse_pos": "ADJ",
                    "synset_id": "bare.mle.quant",
                    "domain": "london_mle_regional",
                    "definition": "a lot of, many, intense",
                    "wordnet_depth": 3,
                }

        elif low == "dead":
            if next_l == "on":
                resolved_override = {
                    "coarse_pos": "ADV",
                    "synset_id": "dead_on.ulster.adv",
                    "domain": "ulster_regional",
                    "definition": "agreed, okay, fair, exact",
                    "wordnet_depth": 3,
                }
            elif next_c == "ADJ" or next_l in ("chuffed", "sound", "brilliant", "right", "plain", "funny", "good", "quiet", "wrong", "honest", "sure"):
                resolved_override = {
                    "coarse_pos": "ADV",
                    "synset_id": "dead.regional.adv",
                    "domain": "uk_irish_regional",
                    "definition": "really, completely, very",
                    "wordnet_depth": 3,
                }
            else:
                syn_id, defn, depth = _best_wordnet_synset("dead", low, "ADJ", context_lemmas, preferred_name="dead.a.01")
                resolved_override = {
                    "coarse_pos": "ADJ",
                    "synset_id": syn_id,
                    "domain": "wordnet_standard",
                    "definition": defn,
                    "wordnet_depth": depth,
                }

        elif low in ("lift", "lifting", "lifted"):
            if prev_l == "after" and low == "lifting":
                resolved_override = {
                    "coarse_pos": "VERB",
                    "synset_id": "lift.ulster.verb_take",
                    "domain": "ulster_street_regional",
                    "definition": "take, pick up, or steal",
                    "wordnet_depth": 5,
                }
            elif "peelers" in raw_lower_set and low == "lifted":
                resolved_override = {
                    "coarse_pos": "VERB",
                    "synset_id": "lift.ulster.verb_arrest",
                    "domain": "ulster_street_regional",
                    "definition": "arrest or detain",
                    "wordnet_depth": 5,
                }
            elif prev_l in ("the", "a", "an", "sixty-ton", "clean", "honest", "first", "last") and low == "lift":
                syn_id, defn, depth = _best_wordnet_synset("lift", low, "NOUN", context_lemmas)
                resolved_override = {
                    "coarse_pos": "NOUN",
                    "synset_id": syn_id or "lift.n.02",
                    "domain": "wordnet_standard",
                    "definition": defn or "the act of raising a load",
                    "wordnet_depth": depth or 5,
                }
            else:
                syn_id, defn, depth = _best_wordnet_synset("lift", low, "VERB", context_lemmas, preferred_name="lift.v.01")
                resolved_override = {
                    "coarse_pos": "VERB",
                    "synset_id": syn_id,
                    "domain": "wordnet_standard",
                    "definition": defn,
                    "wordnet_depth": depth,
                }

        elif low in ("cap", "capping"):
            if low == "cap" and prev_l in ("no", "zero", "dead"):
                resolved_override = {
                    "coarse_pos": "NOUN",
                    "synset_id": "cap.aave.pragmatic",
                    "domain": "aave_us_street_regional",
                    "definition": "lie, bluff, or exaggeration (no cap = honestly)",
                    "wordnet_depth": 4,
                }
            elif low == "capping" and (coarse == "VERB" or prev_l in ("stop", "quit", "is", "are", "was", "were", "be", "just", "always")):
                resolved_override = {
                    "coarse_pos": "VERB",
                    "synset_id": "cap.aave.verb",
                    "domain": "aave_us_street_regional",
                    "definition": "lying, bluffing, or exaggerating",
                    "wordnet_depth": 4,
                }
            elif low == "cap":
                syn_id, defn, depth = _best_wordnet_synset("cap", low, "NOUN", context_lemmas, preferred_name="cap.n.01")
                resolved_override = {
                    "coarse_pos": "NOUN",
                    "synset_id": syn_id,
                    "domain": "wordnet_standard",
                    "definition": defn,
                    "wordnet_depth": depth,
                }

        elif low == "bank":
            if next_l == "on":
                resolved_override = {
                    "coarse_pos": "VERB",
                    "synset_id": "bank_on.v.01",
                    "domain": "wordnet_standard",
                    "definition": "rely or depend on with confidence",
                    "wordnet_depth": 5,
                }
            else:
                local_win = {
                    tagged[j]["lower"]
                    for j in range(max(0, i - 6), min(n, i + 7))
                    if j != i
                }
                river_hits = len(local_win & _RIVER_BANK_CONTEXT)
                fin_hits = len(local_win & _FINANCE_BANK_CONTEXT)
                if river_hits > fin_hits:
                    syn_id, defn, depth = _best_wordnet_synset("bank", low, "NOUN", context_lemmas, preferred_name="bank.n.01")
                    resolved_override = {
                        "coarse_pos": "NOUN",
                        "synset_id": syn_id,
                        "domain": "wordnet_standard",
                        "definition": defn,
                        "wordnet_depth": depth,
                    }
                elif fin_hits > river_hits or next_l in ("balance", "account", "vault", "statement", "loan", "cheque"):
                    syn_id, defn, depth = _best_wordnet_synset(
                        "bank", low, "NOUN", context_lemmas, preferred_name="depository_financial_institution.n.01"
                    )
                    resolved_override = {
                        "coarse_pos": "NOUN",
                        "synset_id": syn_id,
                        "domain": "wordnet_standard",
                        "definition": defn,
                        "wordnet_depth": depth,
                    }

        if resolved_override is not None:
            senses.append({
                "word": tok["word"],
                "lemma": lemma,
                "penn_pos": penn,
                **resolved_override,
            })
            continue

        # Layer B: POS-constrained Adapted Lesk WordNet WSD for open-class content words
        if coarse in ("NOUN", "VERB", "ADJ", "ADV") and len(low) >= 2:
            syn_id, defn, depth = _best_wordnet_synset(lemma, low, coarse, context_lemmas)
            if syn_id:
                senses.append({
                    "word": tok["word"],
                    "lemma": lemma,
                    "penn_pos": penn,
                    "coarse_pos": coarse,
                    "synset_id": syn_id,
                    "domain": "wordnet_standard",
                    "definition": defn,
                    "wordnet_depth": depth,
                })
                continue

        # Retain closed-class tokens cleanly without fabricated synsets
        senses.append({
            "word": tok["word"],
            "lemma": lemma,
            "penn_pos": penn,
            "coarse_pos": coarse,
            "synset_id": "",
            "domain": "closed_class",
            "definition": "",
            "wordnet_depth": 0,
        })

    return senses


def count_slash_gloss_artifacts(text: str) -> int:
    """Count ungrammatical slash-gloss / dictionary-leak artifacts in decoded text."""
    raw = text or ""
    total = 0
    for pat in _SLASH_GLOSS_PATTERNS:
        total += len(pat.findall(raw))
    return total


def analyze_noun_verb_craft(text: str) -> dict[str, Any]:
    """Measure real noun/verb muscularity, adjective clutter, nominalization bloat, and WordNet depth."""
    tagged = tag_and_lemmatize(text)
    if not tagged:
        return {
            "noun_count": 0,
            "verb_count": 0,
            "adj_count": 0,
            "adv_count": 0,
            "strong_lexical_verbs": 0,
            "light_support_verbs": 0,
            "lexical_verb_precision": 0.0,
            "adj_to_verb_ratio": 0.0,
            "stacked_adj_noun_runs": 0,
            "nominalization_ratio": 0.0,
            "mean_wordnet_noun_depth": 0.0,
            "mean_wordnet_verb_depth": 0.0,
            "slash_gloss_artifacts": 0,
        }

    senses = disambiguate_word_senses(text)
    noun_tokens = [t for t in tagged if t["coarse_pos"] == "NOUN"]
    verb_tokens = [t for t in tagged if t["coarse_pos"] == "VERB"]
    adj_tokens = [t for t in tagged if t["coarse_pos"] == "ADJ"]
    adv_tokens = [t for t in tagged if t["coarse_pos"] == "ADV"]

    # Exclude modal/non-lexical auxiliaries tagged MD/TO from lexical verb precision denominator if needed;
    # keep all VB* tokens classified as strong lexical vs. light support verbs.
    strong_verbs = sum(1 for t in verb_tokens if t["lemma"] not in LIGHT_VERBS)
    light_verbs = len(verb_tokens) - strong_verbs
    verb_precision = strong_verbs / max(len(verb_tokens), 1)
    adj_to_verb = len(adj_tokens) / max(len(verb_tokens), 1)

    # Stacked JJ + JJ + NN clutter within a single clause (never stitch across newlines/em-dashes)
    stacked_runs = 0
    for seg in re.split(r"[\n.!?;:\u2014]+", text or ""):
        seg_tagged = tag_and_lemmatize(seg)
        for i in range(len(seg_tagged) - 2):
            if (
                seg_tagged[i]["coarse_pos"] == "ADJ"
                and seg_tagged[i + 1]["coarse_pos"] == "ADJ"
                and seg_tagged[i + 2]["coarse_pos"] == "NOUN"
            ):
                stacked_runs += 1

    # Latinate nominalization ratio among nouns
    nom_hits = sum(1 for t in noun_tokens if _NOMINALIZATION_RE.match(t["lower"]))
    nom_ratio = nom_hits / max(len(noun_tokens), 1)

    # Taxonomic specificity from Princeton WordNet min_depth()
    noun_depths = [
        s["wordnet_depth"]
        for s in senses
        if s["coarse_pos"] == "NOUN" and s["domain"] == "wordnet_standard" and s["wordnet_depth"] > 0
    ]
    verb_depths = [
        s["wordnet_depth"]
        for s in senses
        if s["coarse_pos"] == "VERB" and s["domain"] == "wordnet_standard" and s["wordnet_depth"] > 0
    ]
    mean_n_depth = statistics.mean(noun_depths) if noun_depths else 0.0
    mean_v_depth = statistics.mean(verb_depths) if verb_depths else 0.0

    return {
        "noun_count": len(noun_tokens),
        "verb_count": len(verb_tokens),
        "adj_count": len(adj_tokens),
        "adv_count": len(adv_tokens),
        "strong_lexical_verbs": strong_verbs,
        "light_support_verbs": light_verbs,
        "lexical_verb_precision": round(verb_precision, 4),
        "adj_to_verb_ratio": round(adj_to_verb, 4),
        "stacked_adj_noun_runs": stacked_runs,
        "nominalization_ratio": round(nom_ratio, 4),
        "mean_wordnet_noun_depth": round(mean_n_depth, 3),
        "mean_wordnet_verb_depth": round(mean_v_depth, 3),
        "slash_gloss_artifacts": count_slash_gloss_artifacts(text),
    }


__all__ = [
    "LIGHT_VERBS",
    "analyze_noun_verb_craft",
    "count_slash_gloss_artifacts",
    "disambiguate_word_senses",
    "tag_and_lemmatize",
]
