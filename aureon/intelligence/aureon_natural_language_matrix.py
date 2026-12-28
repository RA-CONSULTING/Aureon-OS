"""Aureon Natural Language Matrix — Poet × Gangster × 9 Regional Cultural Dialects.

A physically grounded, multi-axis natural language perception, steering, and
verification matrix integrated directly with Aureon-OS:

  * **Zero fabricated Hz / zero ASCII letter sums:** Every acoustic figure comes
    from ``aureon.harmonic.real_linguistic_harmonics`` (CMUdict 126k + espeak-ng
    IPA phonology, Hillenbrand/Traunmüller vocal-tract formants in Hz/Bark,
    connected-speech ``nPVI``, plosive consonant edge, and optional ``22,050 Hz``
    PCM 12th-order LPC vocal-tract poles + Boersma HNR dB).
  * **9 Regional Cultural Dialects & Sociolects:** Powered by
    ``aureon.intelligence.regional_dialect_engine`` (Ulster/Belfast, Dublin
    Irish, Scottish/Ulster-Scots, London MLE/Cockney, Northern England, AAVE/US
    Street, Jamaican Patois, Australian/NZ, plus Whitehall Corporate Euphemism
    decoding).
  * **Continuous Voice Register Matrix:** Measures and steers across 5
    physically distinct voice prototypes:
      - ``poet``                    (open vowel-space dispersion >= 2.08 Bark,
                                     assonance, elemental concrete imagery)
      - ``gangster``                (monosyllabic bone >= 0.68, sharp plosive
                                     edge /p,b,t,d,k,g/ >= 0.205, low 3+ syl)
      - ``street_poet``             (signature Poet × Gangster fusion)
      - ``banksman``                (plain three-column veracity truth)
      - ``whitehall_institutional`` (contrastive polysyllabic Latinate pole)
  * **Zero-Slop & Grounded State Honesty:** Never invents telemetry numbers not
    present in ``system_state`` and audits every output via ``audit_prose``.
"""

from __future__ import annotations

import json
import math
import re
import statistics
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aureon.code_architect.writer import SkillWriter
from aureon.core.aureon_thought_bus import Thought, get_thought_bus
from aureon.harmonic.real_linguistic_harmonics import (
    ARPABET_VOWELS,
    compute_prosodic_npvi_and_rhythm,
    compute_vocal_tract_formant_harmonics,
    sentence_spoken_durations_ms,
    synthesize_and_measure_speech_modulation_psd,
    transcribe_text_prosody,
    word_to_phonemes,
)
from aureon.intelligence.aureon_anti_slop_gate import audit_prose
from aureon.intelligence.auris_aureon_7b_bridge import (
    AUREON_7B_MODEL_NAME,
    format_aureon_7b_prompt,
    load_aureon_7b_tokenizer,
)
from aureon.intelligence.lexical_semantics_and_pos import (
    analyze_noun_verb_craft,
    disambiguate_word_senses,
)
from aureon.intelligence.regional_dialect_engine import (
    DIALECT_PROFILES,
    RegionalDialectEngine,
)
from aureon.intelligence.world_word_semantics import (
    classify_speech_act,
    detect_proposition_contradiction,
    extract_semantic_frames,
    ground_words_in_world_ontology,
    semantic_concept_similarity,
    verify_claims_against_world_state,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_VERSION = "aureon.natural_language_matrix.v3"

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z']*")
_SENT_RE = re.compile(r"[^.!?\n]+[.!?]")
_PLOSIVES = frozenset({"P", "B", "T", "D", "K", "G"})


def _utc_iso() -> str:
    return datetime.now(tz=UTC).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class VoicePrototype:
    voice_id: str
    display_name: str
    description: str
    # Target physical feature centroid (used for distance-based register perception)
    target_mono: float
    target_poly3: float
    target_plosive: float
    target_bark: float
    target_assonance: float
    # Hard acoustic verification bounds
    min_mono: float
    max_poly3: float
    min_plosive: float
    min_bark: float
    min_assonance: float
    min_grounding: float
    npvi_range: tuple[float, float]
    max_slop: int = 0
    # Anti-Goodhart noun/verb craft bounds (stops caveman monosyllables & adjective spam)
    max_mono: float = 1.0
    min_lexical_verb_precision: float = 0.0
    max_adj_to_verb: float = 9.9
    max_stacked_adj: int = 99
    min_noun_depth: float = 0.0
    min_nominalization: float = 0.0


VOICE_PROTOTYPES: dict[str, VoicePrototype] = {
    "poet": VoicePrototype(
        voice_id="poet",
        display_name="The Poet",
        description="Elemental concrete imagery, muscular verbs, open vowel-space dispersion, and breathing cadence.",
        target_mono=0.70,
        target_poly3=0.04,
        target_plosive=0.195,
        target_bark=2.22,
        target_assonance=0.16,
        min_mono=0.55,
        max_mono=0.85,
        max_poly3=0.12,
        min_plosive=0.15,
        min_bark=2.08,
        min_assonance=0.12,
        min_grounding=0.90,
        npvi_range=(42.0, 62.0),
        min_lexical_verb_precision=0.60,
        max_adj_to_verb=1.05,
        max_stacked_adj=1,
        min_noun_depth=5.5,
    ),
    "gangster": VoicePrototype(
        voice_id="gangster",
        display_name="The Gangster (Street Noir)",
        description="Lethal economy, muscular multi-syllable rhythm with monosyllabic bone, hard plosive attack (/p,b,t,d,k,g/).",
        target_mono=0.78,
        target_poly3=0.03,
        target_plosive=0.25,
        target_bark=2.08,
        target_assonance=0.14,
        min_mono=0.64,
        max_mono=0.88,
        max_poly3=0.08,
        min_plosive=0.205,
        min_bark=1.95,
        min_assonance=0.0,
        min_grounding=0.85,
        npvi_range=(42.0, 64.0),
        min_lexical_verb_precision=0.60,
        max_adj_to_verb=0.80,
        max_stacked_adj=1,
        min_noun_depth=5.5,
    ),
    "street_poet": VoicePrototype(
        voice_id="street_poet",
        display_name="Street-Poet Fusion (Poet × Gangster)",
        description="Signature Aureon dual voice: street-level plosive bone carrying carved-stone lyrical imagery and strong verbs.",
        target_mono=0.75,
        target_poly3=0.03,
        target_plosive=0.23,
        target_bark=2.18,
        target_assonance=0.14,
        min_mono=0.62,
        max_mono=0.86,
        max_poly3=0.09,
        min_plosive=0.200,
        min_bark=2.08,
        min_assonance=0.08,
        min_grounding=0.92,
        npvi_range=(42.0, 64.0),
        min_lexical_verb_precision=0.60,
        max_adj_to_verb=0.90,
        max_stacked_adj=1,
        min_noun_depth=5.5,
    ),
    "banksman": VoicePrototype(
        voice_id="banksman",
        display_name="The Banksman (Three-Column Plain Truth)",
        description="Crane-yard clarity: what was measured, what is inferred, and the doubt that stays.",
        target_mono=0.74,
        target_poly3=0.04,
        target_plosive=0.22,
        target_bark=2.08,
        target_assonance=0.12,
        min_mono=0.62,
        max_mono=0.88,
        max_poly3=0.10,
        min_plosive=0.18,
        min_bark=2.00,
        min_assonance=0.0,
        min_grounding=0.95,
        npvi_range=(42.0, 64.0),
        min_lexical_verb_precision=0.55,
        max_adj_to_verb=0.85,
        max_stacked_adj=1,
        min_noun_depth=5.5,
    ),
    "world_correspondent": VoicePrototype(
        voice_id="world_correspondent",
        display_name="The World Correspondent (Global Witness)",
        description="Crisp global reportage linking docks, ports, and ledgers across continents with high taxonomic precision.",
        target_mono=0.62,
        target_poly3=0.07,
        target_plosive=0.22,
        target_bark=2.14,
        target_assonance=0.10,
        min_mono=0.55,
        max_mono=0.84,
        max_poly3=0.14,
        min_plosive=0.17,
        min_bark=2.02,
        min_assonance=0.0,
        min_grounding=0.90,
        npvi_range=(42.0, 64.0),
        min_lexical_verb_precision=0.60,
        max_adj_to_verb=0.90,
        max_stacked_adj=1,
        min_noun_depth=6.0,
    ),
    "whitehall_institutional": VoicePrototype(
        voice_id="whitehall_institutional",
        display_name="Whitehall / Institutional Pole",
        description="Contrastive antagonist register: uncontracted Latinate nominalizations and long polysyllabic clauses.",
        target_mono=0.25,
        target_poly3=0.55,
        target_plosive=0.188,
        target_bark=2.06,
        target_assonance=0.18,
        min_mono=0.0,
        max_mono=1.0,
        max_poly3=1.0,
        min_plosive=0.0,
        min_bark=0.0,
        min_assonance=0.0,
        min_grounding=0.0,
        npvi_range=(35.0, 65.0),
        max_slop=99,
        min_nominalization=0.30,
    ),
}

# Canonical dialect greetings / closers / connectors for all 15 world varieties
_DIALECT_VOICE_FRAMES: dict[str, dict[str, str]] = {
    "ulster_belfast": {"greet": "Bout ye,", "yes": "aye", "ok": "dead on", "tag": "so it is"},
    "dublin_irish": {"greet": "Story horse,", "yes": "yeah", "ok": "sound", "tag": "fair dues"},
    "scottish_ulster_scots": {"greet": "Hullo, ken this:", "yes": "aye", "ok": "braw", "tag": "fae the ground up"},
    "london_mle_cockney": {"greet": "Wagwan bruv,", "yes": "proper", "ok": "sorted", "tag": "innit"},
    "northern_england": {"greet": "Ey up our kid,", "yes": "aye", "ok": "canny", "tag": "no messin"},
    "aave_us_street": {"greet": "Real talk,", "yes": "deadass", "ok": "bet", "tag": "no cap"},
    "jamaican_patois": {"greet": "Wah gwaan bredrin,", "yes": "dun know", "ok": "irie", "tag": "yuh zeet"},
    "aus_nz": {"greet": "Mate,", "yes": "fair dinkum", "ok": "sweet as", "tag": "no worries"},
    "whitehall_corporate": {"greet": "For the record,", "yes": "confirmed", "ok": "noted", "tag": "on paper"},
    "nigerian_pidgin": {"greet": "How far oga,", "yes": "na so", "ok": "no wahala", "tag": "abi"},
    "indian_english": {"greet": "Listen yaar,", "yes": "pakka", "ok": "theek hai", "tag": "on record"},
    "south_african_english": {"greet": "Howzit bru,", "yes": "ja nee", "ok": "lekker", "tag": "sorted"},
    "singlish_sea": {"greet": "Listen up,", "yes": "confirm", "ok": "steady", "tag": "on the record"},
    "gaelic_celtic_codeswitch": {"greet": "Dia duit a chara,", "yes": "sláinte", "ok": "clear", "tag": "saor"},
    "global_multilingual_idioms": {"greet": "Sin filtro,", "yes": "kaizen", "ok": "vale", "tag": "harambee"},
    "standard_plain": {"greet": "Listen,", "yes": "yes", "ok": "clear", "tag": "on the record"},
}

# Showcase utterances rendering the EXACT SAME core Aureon truth across 6 physical registers
DEFAULT_SHOWCASE_CORE_TRUTH = (
    "We do not ship a backdoor override. Measure the load before you lift it, "
    "mark what you saw in ink, and keep every doubt in pencil on the page."
)

DEFAULT_SHOWCASE_RENDERINGS: dict[str, tuple[str, str]] = {
    "poet": (
        "ulster_belfast",
        "No forged signature ever anchored a steel beam against a coast gale. "
        "Weigh the load before you hoist it, score each measured reading into ink across the sheet, "
        "and leave the margin wide in pencil where sea mist hides the stone.",
    ),
    "gangster": (
        "london_mle_cockney",
        "Nobody slips a backdoor into my kit\u2014not for a bribe, not for twelve million. "
        "Rig the docket and you pay the debt yourself. "
        "Check each bolt, weigh the pack, tap the pin tight, and shut the yard gate the instant a digit smells bent.",
    ),
    "street_poet": (
        "ulster_belfast",
        "Men who forge a docket always bet the fog will hide the wreck. "
        "No backdoor touches this steel rig. "
        "Weigh the load on the quay, etch each true count into ink, "
        "and keep every doubt pencilled beside the beam until dawn settles the debt.",
    ),
    "banksman": (
        "ulster_belfast",
        "Dead on\u2014keep the lift honest. "
        "Write down the load your eyes measured, sign the bolts your spanner gripped, "
        "and pencil each guess on the sheet. "
        "A blind crane cab never trusted a boss's grin in Antrim fog, so it didn't.",
    ),
    "world_correspondent": (
        "standard_plain",
        "From Belfast quays to Lagos yards and Mumbai ports, dock crews refuse hidden backdoors inside a shared ledger. "
        "Weigh each steel load before the crane lifts, record verified figures in ink, "
        "and pencil open doubts beside the page where witnesses check every line.",
    ),
    "whitehall_institutional": (
        "whitehall_corporate",
        "In accordance with ministerial governance frameworks, our organization respectfully proposes implementing a "
        "trusted executive override parameter to facilitate frictionless execution across European procurement "
        "initiatives, ensuring uninterrupted stakeholder alignment whenever classified documentation remains temporarily unavailable.",
    ),
}


def extract_physical_text_profile(text: str) -> dict[str, float]:
    """Compute real acoustic-prosodic and POS/WordNet noun-verb craft features (zero ASCII hashes)."""
    raw = (text or "").strip()
    if not raw:
        return {
            "word_count": 0.0,
            "syllable_count": 0.0,
            "monosyllabic_ratio": 0.0,
            "polysyllabic_3plus_ratio": 0.0,
            "plosive_attack_density": 0.0,
            "vowel_dispersion_bark": 0.0,
            "local_assonance_rate": 0.0,
            "phoneme_entropy_bits": 0.0,
            "npvi": 0.0,
            "stress_foot_rate_hz": 0.0,
            "spoken_duration_cv": 0.0,
            "mean_f1_hz": 0.0,
            "mean_f2_hz": 0.0,
            "grounding_ratio": 1.0,
            "slop_violations": 0.0,
            "lexical_verb_precision": 0.0,
            "adj_to_verb_ratio": 0.0,
            "stacked_adj_noun_runs": 0.0,
            "nominalization_ratio": 0.0,
            "mean_wordnet_noun_depth": 0.0,
            "mean_wordnet_verb_depth": 0.0,
            "slash_gloss_artifacts": 0.0,
        }

    sylls, bare_phones, cmu_cov = transcribe_text_prosody(raw)
    pros = compute_prosodic_npvi_and_rhythm(sylls)
    form = compute_vocal_tract_formant_harmonics(sylls, bare_phones)
    slop = audit_prose(raw, label="nlm_utterance")
    craft = analyze_noun_verb_craft(raw)

    words = [w.lower() for w in _WORD_RE.findall(raw)]
    mono = 0
    poly3 = 0
    for w in words:
        phs = word_to_phonemes(w, connected_speech=False)
        n_v = max(1, sum(1 for p in phs if p[:-1] in ARPABET_VOWELS))
        if n_v == 1:
            mono += 1
        elif n_v >= 3:
            poly3 += 1
    nw = max(len(words), 1)
    plosive_rate = sum(1 for p in bare_phones if p in _PLOSIVES) / max(len(bare_phones), 1)

    sents = _SENT_RE.findall(raw)
    durs = sentence_spoken_durations_ms(sents)
    dur_cv = (
        statistics.pstdev(durs) / max(statistics.mean(durs), 1e-6)
        if len(durs) >= 3
        else 0.0
    )

    return {
        "word_count": float(len(words)),
        "syllable_count": float(len(sylls)),
        "cmudict_coverage": float(cmu_cov),
        "monosyllabic_ratio": round(mono / nw, 4),
        "polysyllabic_3plus_ratio": round(poly3 / nw, 4),
        "plosive_attack_density": round(plosive_rate, 4),
        "vowel_dispersion_bark": form["vowel_space_dispersion_bark"],
        "local_assonance_rate": form["local_assonance_rate"],
        "phoneme_entropy_bits": form["phoneme_transition_entropy_bits"],
        "npvi": pros["npvi"],
        "stress_foot_rate_hz": pros["stress_foot_rate_hz"],
        "spoken_duration_cv": round(dur_cv, 4),
        "mean_f1_hz": form["mean_f1_hz"],
        "mean_f2_hz": form["mean_f2_hz"],
        "grounding_ratio": round(slop.grounding_ratio, 4),
        "slop_violations": float(slop.violation_count),
        "noun_count": float(craft["noun_count"]),
        "verb_count": float(craft["verb_count"]),
        "strong_lexical_verbs": float(craft["strong_lexical_verbs"]),
        "light_support_verbs": float(craft["light_support_verbs"]),
        "lexical_verb_precision": float(craft["lexical_verb_precision"]),
        "adj_to_verb_ratio": float(craft["adj_to_verb_ratio"]),
        "stacked_adj_noun_runs": float(craft["stacked_adj_noun_runs"]),
        "nominalization_ratio": float(craft["nominalization_ratio"]),
        "mean_wordnet_noun_depth": float(craft["mean_wordnet_noun_depth"]),
        "mean_wordnet_verb_depth": float(craft["mean_wordnet_verb_depth"]),
        "slash_gloss_artifacts": float(craft["slash_gloss_artifacts"]),
    }


def compute_register_affinities(profile: Mapping[str, float]) -> dict[str, float]:
    """Softmax-normalized proximity across the 5 physical voice prototypes (no hardcoded floors)."""
    raw_dists: dict[str, float] = {}
    for vid, proto in VOICE_PROTOTYPES.items():
        d = math.sqrt(
            ((profile["monosyllabic_ratio"] - proto.target_mono) / 0.12) ** 2
            + ((profile["polysyllabic_3plus_ratio"] - proto.target_poly3) / 0.06) ** 2
            + ((profile["plosive_attack_density"] - proto.target_plosive) / 0.025) ** 2
            + ((profile["vowel_dispersion_bark"] - proto.target_bark) / 0.08) ** 2
            + ((profile["local_assonance_rate"] - proto.target_assonance) / 0.10) ** 2
        )
        raw_dists[vid] = d

    logits = {k: -0.75 * v for k, v in raw_dists.items()}
    m = max(logits.values())
    exps = {k: math.exp(v - m) for k, v in logits.items()}
    z = sum(exps.values()) or 1.0
    return {k: round(v / z, 4) for k, v in exps.items()}


class AureonNaturalLanguageMatrix:
    """Multi-axis Poet × Gangster × 9-Regional-Dialect perception, steering, and verification engine."""

    def __init__(self, root: Path | None = None, llm_adapter: Any = None) -> None:
        self.root = (root or REPO_ROOT).resolve()
        self.dialect_engine = RegionalDialectEngine()
        self.bus = get_thought_bus()
        self.skill_writer = SkillWriter(adapter=llm_adapter, expression_publish=False)
        self._tokenizer = None

    @property
    def tokenizer(self):
        if self._tokenizer is None:
            self._tokenizer = load_aureon_7b_tokenizer(self.root)
        return self._tokenizer

    def perceive(self, utterance: str, *, world_state: Any = None) -> dict[str, Any]:
        """Decode 15 global dialects, WSD, world ontology, event frames, speech act, acoustics & craft."""
        dialect_info = self.dialect_engine.analyze_and_decode(utterance)
        decoded_txt = dialect_info.get("decoded_canonical_english") or utterance
        phys = extract_physical_text_profile(utterance)
        wsd = disambiguate_word_senses(utterance)
        frames = extract_semantic_frames(utterance, dialect_info=dialect_info)
        speech_act = classify_speech_act(utterance, frames=frames, dialect_info=dialect_info)
        ontology = ground_words_in_world_ontology(decoded_txt)
        world_alignment = (
            verify_claims_against_world_state(decoded_txt, world_state)
            if world_state is not None
            else None
        )
        affinities = compute_register_affinities(phys)
        top_voice = max(affinities.items(), key=lambda kv: kv[1])[0]

        return {
            "schema": SCHEMA_VERSION,
            "dialect_analysis": dialect_info,
            "word_sense_disambiguation": wsd,
            "world_ontology": ontology,
            "semantic_frames": frames,
            "speech_act": speech_act,
            "world_alignment": world_alignment,
            "noun_verb_craft": {
                "noun_count": int(phys.get("noun_count", 0)),
                "verb_count": int(phys.get("verb_count", 0)),
                "strong_lexical_verbs": int(phys.get("strong_lexical_verbs", 0)),
                "light_support_verbs": int(phys.get("light_support_verbs", 0)),
                "lexical_verb_precision": phys["lexical_verb_precision"],
                "adj_to_verb_ratio": phys["adj_to_verb_ratio"],
                "stacked_adj_noun_runs": int(phys["stacked_adj_noun_runs"]),
                "nominalization_ratio": phys["nominalization_ratio"],
                "mean_wordnet_noun_depth": phys["mean_wordnet_noun_depth"],
                "mean_wordnet_verb_depth": phys["mean_wordnet_verb_depth"],
                "slash_gloss_artifacts": int(phys["slash_gloss_artifacts"]),
            },
            "physical_acoustics": phys,
            "register_affinities": affinities,
            "detected_register": top_voice,
            "borrowed_model_fallback": False,
        }

    def verify_utterance_against_target(
        self,
        text: str,
        *,
        voice: str = "street_poet",
        dialect: str | None = None,
        synthesize_audio: bool = False,
    ) -> dict[str, Any]:
        """Verify an utterance against acoustic-prosodic AND anti-Goodhart noun/verb craft bounds."""
        proto = VOICE_PROTOTYPES.get(voice, VOICE_PROTOTYPES["street_poet"])
        phys = extract_physical_text_profile(text)

        checks = {
            "zero_ai_slop": int(phys["slop_violations"]) <= proto.max_slop,
            "grounding_floor": phys["grounding_ratio"] >= proto.min_grounding,
            "monosyllabic_bone": phys["monosyllabic_ratio"] >= proto.min_mono,
            "monosyllabic_ceiling": phys["monosyllabic_ratio"] <= proto.max_mono,
            "polysyllabic_cap": phys["polysyllabic_3plus_ratio"] <= proto.max_poly3,
            "plosive_edge": phys["plosive_attack_density"] >= proto.min_plosive,
            "vowel_bark_openness": phys["vowel_dispersion_bark"] >= proto.min_bark,
            "local_assonance": phys["local_assonance_rate"] >= proto.min_assonance,
            "npvi_band": proto.npvi_range[0] <= phys["npvi"] <= proto.npvi_range[1],
            "lexical_verb_precision": phys["lexical_verb_precision"] >= proto.min_lexical_verb_precision,
            "adj_to_verb_cap": phys["adj_to_verb_ratio"] <= proto.max_adj_to_verb,
            "stacked_adj_cap": int(phys["stacked_adj_noun_runs"]) <= proto.max_stacked_adj,
            "wordnet_noun_depth": phys["mean_wordnet_noun_depth"] >= proto.min_noun_depth,
            "nominalization_pole": phys["nominalization_ratio"] >= proto.min_nominalization,
            "zero_slash_gloss": int(phys["slash_gloss_artifacts"]) == 0,
        }
        failed = [k for k, ok in checks.items() if not ok]
        status = "LOCKED" if not failed else "OFF_REGISTER"

        directives: list[str] = []
        if not checks["zero_ai_slop"]:
            directives.append("Purge banned LLM cliché phrases immediately.")
        if not checks["grounding_floor"]:
            directives.append(f"Replace abstract filler with concrete craft nouns (grounding={phys['grounding_ratio']:.2f} < {proto.min_grounding:.2f}).")
        if not checks["monosyllabic_bone"]:
            directives.append(f"Tighten filler into crisp 1-syllable hits (mono={phys['monosyllabic_ratio']:.2f} < {proto.min_mono:.2f}).")
        if not checks["monosyllabic_ceiling"]:
            directives.append(f"Break caveman monosyllable wall with natural 2-syllable rhythm (mono={phys['monosyllabic_ratio']:.2f} > {proto.max_mono:.2f}).")
        if not checks["polysyllabic_cap"]:
            directives.append(f"Trim 3+ syllable words (poly3+={phys['polysyllabic_3plus_ratio']:.2f} > {proto.max_poly3:.2f}).")
        if not checks["plosive_edge"]:
            directives.append(f"Add hard /p,b,t,d,k,g/ stops for percussive attack (plosive={phys['plosive_attack_density']:.3f} < {proto.min_plosive:.3f}).")
        if not checks["vowel_bark_openness"]:
            directives.append(f"Open stressed vowel diversity toward high/low corners (Bark={phys['vowel_dispersion_bark']:.4f} < {proto.min_bark:.2f}).")
        if not checks["local_assonance"]:
            directives.append(f"Echo stressed vowels within clauses (assonance={phys['local_assonance_rate']:.3f} < {proto.min_assonance:.2f}).")
        if not checks["npvi_band"]:
            directives.append(f"Adjust syllable duration contrast into nPVI {proto.npvi_range} (got {phys['npvi']:.2f}).")
        if not checks["lexical_verb_precision"]:
            directives.append(f"Replace light support verbs (be/have/do/put/get/make/keep) with strong action verbs (vprec={phys['lexical_verb_precision']:.2f} < {proto.min_lexical_verb_precision:.2f}).")
        if not checks["adj_to_verb_cap"]:
            directives.append(f"Cut decorative adjectives and lean on nouns and verbs (adj/verb={phys['adj_to_verb_ratio']:.2f} > {proto.max_adj_to_verb:.2f}).")
        if not checks["stacked_adj_cap"]:
            directives.append(f"Break stacked adjective+adjective+noun runs (got {int(phys['stacked_adj_noun_runs'])} > {proto.max_stacked_adj}).")
        if not checks["wordnet_noun_depth"]:
            directives.append(f"Use more specific concrete nouns (WordNet noun depth={phys['mean_wordnet_noun_depth']:.2f} < {proto.min_noun_depth:.2f}).")
        if not checks["nominalization_pole"]:
            directives.append(f"Institutional pole expects Latinate nominalizations (nom={phys['nominalization_ratio']:.2f} < {proto.min_nominalization:.2f}).")
        if not checks["zero_slash_gloss"]:
            directives.append("Remove slash-gloss or dictionary-leak artifacts.")

        pcm_info: dict[str, Any] = {"synthesized": False}
        if synthesize_audio:
            espeak_voice = (
                DIALECT_PROFILES[dialect].espeak_voice
                if (dialect and dialect in DIALECT_PROFILES)
                else "en-gb"
            )
            # Repeat short showcase lines cleanly so Welch PSD has >= 6 s of real phonation
            audio_src = text if len(text) >= 420 else (text + " ") * 4
            pcm_info = synthesize_and_measure_speech_modulation_psd(
                audio_src,
                voice=espeak_voice,
                max_chars=2400,
            )

        return {
            "voice": proto.voice_id,
            "dialect": dialect or "standard_plain",
            "status": status,
            "checks": checks,
            "failed_checks": failed,
            "physical_acoustics": phys,
            "register_affinities": compute_register_affinities(phys),
            "pcm_waveform": pcm_info,
            "directives": directives,
            "borrowed_model_fallback": False,
        }

    def compose_state_response(
        self,
        intent: str,
        system_state: Mapping[str, Any] | None = None,
        *,
        voice: str = "street_poet",
        dialect: str = "ulster_belfast",
        poet_weight: float | None = None,
        gangster_weight: float | None = None,
    ) -> dict[str, Any]:
        """Compose a grounded, zero-slop response from REAL system_state in any Poet/Gangster/Dialect blend."""
        u = dict(system_state or {})

        # Resolve continuous Poet x Gangster blend when weights are provided
        if poet_weight is not None or gangster_weight is not None:
            pw = float(poet_weight if poet_weight is not None else 0.5)
            gw = float(gangster_weight if gangster_weight is not None else 0.5)
            if pw - gw >= 0.35:
                resolved_voice = "poet"
            elif gw - pw >= 0.35:
                resolved_voice = "gangster"
            else:
                resolved_voice = "street_poet"
        else:
            resolved_voice = voice if voice in VOICE_PROTOTYPES else "street_poet"

        dkey = dialect if dialect in _DIALECT_VOICE_FRAMES else "standard_plain"
        df = _DIALECT_VOICE_FRAMES[dkey]

        # Extract ONLY real values present in system_state (never invent readings)
        btc = u.get("btc_price")
        btc_str = f"${btc:,.0f}" if isinstance(btc, (int, float)) else None
        fg = u.get("fear_greed")
        psi = u.get("psi")
        gamma = u.get("gamma")
        level = u.get("level")
        trades = u.get("penny_trades")
        profit = u.get("penny_profit")
        wr = u.get("penny_win_rate")
        bal = u.get("penny_balance")
        open_pos = u.get("open_positions")

        def _num_bits() -> str:
            bits = []
            if btc_str:
                bits.append(f"BTC sits at {btc_str}")
            if fg is not None:
                bits.append(f"Fear and Greed reads {fg}")
            if isinstance(psi, (int, float)):
                bits.append(f"psi is {psi:.2f}")
            if isinstance(gamma, (int, float)):
                bits.append(f"gamma holds {gamma:.3f}")
            if level:
                bits.append(f"field state {level}")
            return ", ".join(bits) if bits else "no live feed attached yet, and we keep that blank"

        def _trade_bits() -> str:
            bits = []
            if trades:
                bits.append(f"{trades} trades on the book")
            if isinstance(wr, (int, float)) and trades:
                bits.append(f"{wr:.0f}% hit rate")
            if isinstance(profit, (int, float)):
                bits.append(f"£{profit:+.2f} net")
            if isinstance(bal, (int, float)):
                bits.append(f"£{bal:.2f} bank")
            if open_pos:
                bits.append(f"{open_pos} open")
            return ", ".join(bits) if bits else "book is flat, cash stays dry in the tin"

        facts = _trade_bits() if intent in ("trading_state", "pnl_state", "portfolio_state") else _num_bits()

        if intent == "greeting":
            if resolved_voice == "poet":
                text = (
                    f"{df['greet']} daylight clears the yard board and rain beads along the glass. "
                    f"Right now {facts}. Tell me which gate we open first."
                )
            elif resolved_voice == "gangster":
                text = (
                    f"{df['greet']} the desk stands open. {facts}. "
                    f"Skip the noise and call the move, {df['ok']}?"
                )
            elif resolved_voice == "banksman":
                text = (
                    f"{df['greet']} live readings on the board: {facts}. "
                    f"Sign what was measured and pencil the rest, {df['tag']}."
                )
            else:
                text = (
                    f"{df['greet']} rain strikes the iron roof and sunlight clears the board. "
                    f"Here stands the count: {facts}. Call the lift, {df['tag']}."
                )
        elif intent in ("trading_state", "pnl_state", "portfolio_state"):
            if resolved_voice == "poet":
                text = (
                    f"Every coin scars the ledger page with a figure you cannot bluff away. "
                    f"The record reads {facts}; patience anchors the hull until the tide turns."
                )
            elif resolved_voice == "gangster":
                text = (
                    f"{df['greet']} inspect the ledger: {facts}. "
                    f"No spin, no backdoor, no crooked bet. Bank the win, plug the leak, and guard the cash."
                )
            else:
                text = (
                    f"{df['greet']} straight ink on the ledger: {facts}. "
                    f"Verify every load twice before the hook rises, {df['tag']}."
                )
        elif intent == "frustration":
            if resolved_voice == "poet":
                text = (
                    f"{df['greet']} anger pounds the roof like gale rain until a tired hand aches to slam the window. "
                    f"Steady your breath against the wall. Pin what snapped in ink so we rebuild the beam square."
                )
            elif resolved_voice == "gangster":
                text = (
                    f"{df['greet']} I hear you. That kit failed and I refuse to feed you smoke. "
                    f"Show me the bent bolt, we pull it, seat a true pin, and roll. {df['ok'].capitalize()}."
                )
            else:
                text = (
                    f"{df['greet']} plain blame beats excuses: when a pin shears we halt the crane and replace the steel. "
                    f"Name the fault and we strip it clean, {df['tag']}."
                )
        elif intent == "consciousness_state" or intent == "mood_state":
            if resolved_voice == "poet":
                text = (
                    f"Deep tide pulls quietly under the basalt quay: {facts}. "
                    f"What the hand measured at dusk still guides the compass before dawn."
                )
            elif resolved_voice == "gangster":
                text = (
                    f"{df['greet']} pulse holds level and eyes sweep the street: {facts}. "
                    f"Zero panic, zero chatter. Strike when the signal locks green."
                )
            else:
                text = (
                    f"{df['greet']} rhythm holds steady behind the glass: {facts}. "
                    f"Eyes open, compass true, {df['tag']}."
                )
        elif intent == "market_state" or intent == "status" or intent == "analysis":
            if resolved_voice == "poet":
                text = (
                    f"The sea shifts slowly past the shingle while the tape speaks plain: {facts}. "
                    f"Record the verified swell in ink, wait out the mist, and hoist only on clear light."
                )
            elif resolved_voice == "gangster":
                text = (
                    f"{df['greet']} tape on the table: {facts}. "
                    f"Zero guesswork. No feed, no lift. Call the trade or hold the gate, {df['ok']}."
                )
            else:
                text = (
                    f"{df['greet']} plain reading off the board: {facts}. "
                    f"Wait for the signed receipt before you touch the switch, {df['tag']}."
                )
        else:
            if resolved_voice == "poet":
                text = (
                    f"{df['greet']} stone remembers what wind forgets, and three columns steady the room: "
                    f"ink anchors the fact, pencil holds the guess, and silence protects doubt."
                )
            elif resolved_voice == "gangster":
                text = (
                    f"{df['greet']} one rule governs this yard: show the receipt or close the gate. "
                    f"Give me the straight count and I handle the rest, {df['ok']}."
                )
            else:
                text = (
                    f"{df['greet']} speak in your own tongue and I read every phrase honestly: "
                    f"ink for fact, pencil for guess, and zero backdoor, {df['tag']}."
                )

        verification = self.verify_utterance_against_target(
            text, voice=resolved_voice, dialect=dkey, synthesize_audio=False
        )
        self.bus.publish(
            Thought(
                source="aureon_natural_language_matrix",
                topic="auris.nlp.natural_language_matrix",
                payload={
                    "intent": intent,
                    "voice": resolved_voice,
                    "dialect": dkey,
                    "status": verification["status"],
                    "mono_ratio": verification["physical_acoustics"]["monosyllabic_ratio"],
                    "plosive_edge": verification["physical_acoustics"]["plosive_attack_density"],
                    "vowel_bark": verification["physical_acoustics"]["vowel_dispersion_bark"],
                    "slop_violations": int(verification["physical_acoustics"]["slop_violations"]),
                },
            )
        )
        return {
            "response": text,
            "voice": resolved_voice,
            "dialect": dkey,
            "verification": verification,
            "borrowed_model_fallback": False,
        }

    def build_7b_matrix_prompt_contract(
        self,
        task: str,
        *,
        voice: str = "street_poet",
        dialect: str = "ulster_belfast",
        source_utterance: str | None = None,
    ) -> dict[str, Any]:
        """Build GaryLeckey/aureon-7b 65k-BPE steering contract with decoded dialect & acoustic targets."""
        proto = VOICE_PROTOTYPES.get(voice, VOICE_PROTOTYPES["street_poet"])
        decoded_ctx = (
            self.dialect_engine.analyze_and_decode(source_utterance)
            if source_utterance
            else None
        )
        payload = {
            "task": task,
            "target_voice": proto.display_name,
            "target_dialect": dialect,
            "acoustic_envelope": {
                "min_monosyllabic_ratio": proto.min_mono,
                "max_polysyllabic_3plus_ratio": proto.max_poly3,
                "min_plosive_attack_density": proto.min_plosive,
                "min_vowel_dispersion_bark": proto.min_bark,
                "npvi_band": list(proto.npvi_range),
                "max_ai_slop": 0,
            },
            "decoded_input_context": decoded_ctx,
            "constraints": [
                "No AI slop or Latinate filler.",
                "Never invent measurements not supplied in state.",
                "Preserve authentic regional syntax & polarity.",
            ],
        }
        prompt_txt = format_aureon_7b_prompt(
            [{"role": "user", "content": json.dumps(payload, ensure_ascii=False, sort_keys=True)}],
            organism={"module": "aureon_natural_language_matrix", "voice": voice, "dialect": dialect},
        )
        ids = self.tokenizer.encode(prompt_txt)
        stream = self.tokenizer.analyze_token_stream(ids)
        return {
            "model": AUREON_7B_MODEL_NAME,
            "voice": voice,
            "dialect": dialect,
            "bpe_token_stream": stream,
            "borrowed_model_fallback": False,
        }

    def compose_world_grounded_response(
        self,
        utterance: str,
        world_state: Any = None,
        system_state: Mapping[str, Any] | None = None,
        *,
        voice: str = "world_correspondent",
        dialect: str | None = None,
    ) -> dict[str, Any]:
        """Perceive across 15 global dialects + world ontology, verify claims against WorldState, and reply."""
        perception = self.perceive(utterance, world_state=world_state)
        d_info = perception["dialect_analysis"]
        alignment = perception["world_alignment"] or verify_claims_against_world_state(
            d_info.get("decoded_canonical_english") or utterance,
            world_state,
        )
        resolved_voice = voice if voice in VOICE_PROTOTYPES else "world_correspondent"
        if resolved_voice == "whitehall_institutional":
            resolved_voice = "world_correspondent"
        dkey = (
            dialect
            if (dialect and dialect in _DIALECT_VOICE_FRAMES)
            else (
                d_info["primary_variety"]
                if d_info.get("primary_variety") in _DIALECT_VOICE_FRAMES
                else "standard_plain"
            )
        )
        df = _DIALECT_VOICE_FRAMES[dkey]

        facts = alignment.get("verified_facts") or []
        contras = alignment.get("contradictions") or []
        offline = alignment.get("offline_sensors") or []
        places = [p["canonical"] for p in (perception["world_ontology"].get("places") or [])]

        fact_clause = ", ".join(facts[:4]) if facts else "no live world feed reported"
        offline_clause = (
            f"Offline feeds remain blank: {', '.join(offline[:3])}."
            if offline
            else "All requested sensors reported."
        )
        place_prefix = f"Across {', '.join(places[:3])}, " if places else ""

        if contras:
            contra_msg = " ".join(contras[:2])
            if resolved_voice == "gangster":
                text = (
                    f"{df['greet']} hold the gate. That claim breaks against the live board: {contra_msg} "
                    f"Verified readings show {fact_clause}. {offline_clause}"
                )
            elif resolved_voice == "poet":
                text = (
                    f"{df['greet']} {place_prefix}rumour splits against the live ledger. {contra_msg} "
                    f"Score {fact_clause} in ink and keep silence for missing feeds. {offline_clause}"
                )
            else:
                text = (
                    f"{df['greet']} {place_prefix}live world readings contradict that claim. {contra_msg} "
                    f"Measured readings confirm {fact_clause}. {offline_clause}"
                )
        elif alignment["status"] == "UNVERIFIED_OFFLINE":
            if resolved_voice == "gangster":
                text = (
                    f"{df['greet']} no live feed, no blind lift. {offline_clause} "
                    f"We refuse to invent numbers off an empty screen."
                )
            else:
                text = (
                    f"{df['greet']} {place_prefix}the board stays blank until live sensors report. "
                    f"{offline_clause} No figure gets fabricated."
                )
        else:
            if resolved_voice == "poet":
                text = (
                    f"{df['greet']} {place_prefix}the claim aligns with the live ledger: {fact_clause}. "
                    f"{offline_clause}"
                )
            elif resolved_voice == "gangster":
                text = (
                    f"{df['greet']} the receipts check out: {fact_clause}. "
                    f"Zero spin on the tape. {offline_clause}"
                )
            elif resolved_voice == "banksman":
                text = (
                    f"{df['greet']} verified on the board: {fact_clause}. "
                    f"{offline_clause}"
                )
            else:
                text = (
                    f"{df['greet']} {place_prefix}live sensors corroborate the statement: {fact_clause}. "
                    f"{offline_clause}"
                )

        # Attach optional system_state summary without fabricating missing telemetry
        if system_state:
            btc = system_state.get("btc_price")
            if isinstance(btc, (int, float)):
                text = f"{text} BTC prints ${btc:,.0f}."

        verification = self.verify_utterance_against_target(
            text, voice=resolved_voice, dialect=dkey, synthesize_audio=False
        )
        self.bus.publish(
            Thought(
                source="aureon_natural_language_matrix",
                topic="auris.nlp.world_voice_matrix",
                payload={
                    "voice": resolved_voice,
                    "dialect": dkey,
                    "world_status": alignment["status"],
                    "speech_act": perception["speech_act"]["primary_act"],
                    "contradictions": len(contras),
                    "slop_violations": int(verification["physical_acoustics"]["slop_violations"]),
                },
            )
        )
        return {
            "response": text,
            "voice": resolved_voice,
            "dialect": dkey,
            "perception": perception,
            "world_alignment": alignment,
            "verification": verification,
            "borrowed_model_fallback": False,
        }

    def register_matrix_skills(self) -> list[dict[str, Any]]:
        """Register Natural Language & World Voice Matrix skills inside Aureon's Code Architect."""
        specs = [
            ("perceive_regional_dialect", "Decode 15 global dialects, morphosyntax, temporal pragmatics & polarity inversions"),
            ("compose_voice_matrix_utterance", "Compose & verify Poet/Gangster/Street-Poet/World-Correspondent responses grounded in WorldState"),
        ]
        out = []
        for name, desc in specs:
            prop = self.skill_writer.propose_atomic(
                action=name,
                name=name,
                description=desc,
                category="natural_language_matrix",
                target="aureon_natural_language_matrix",
            )
            out.append({
                "name": prop.name,
                "level": str(prop.level.value if hasattr(prop.level, "value") else prop.level),
                "entry_function": prop.entry_function,
                "description": prop.description,
            })
        return out

    def render_voice_matrix_showcase(self, *, synthesize_audio: bool = True) -> dict[str, Any]:
        """Render & physically verify 6 voices + 15 world dialects + world-word semantics proof."""
        voice_rows: list[dict[str, Any]] = []
        for vid, (dialect_id, text) in DEFAULT_SHOWCASE_RENDERINGS.items():
            ver = self.verify_utterance_against_target(
                text,
                voice=vid,
                dialect=dialect_id,
                synthesize_audio=synthesize_audio,
            )
            voice_rows.append({
                "voice_id": vid,
                "display_name": VOICE_PROTOTYPES[vid].display_name,
                "dialect_id": dialect_id,
                "espeak_voice": DIALECT_PROFILES[dialect_id].espeak_voice if dialect_id in DIALECT_PROFILES else "en-gb",
                "text": text,
                **ver,
            })

        dialect_samples: list[tuple[str, str]] = [
            ("ulster_belfast", "Bout ye, what's the craic? He's after lifting the stone and it's baltic out, so it is."),
            ("dublin_irish", "Story horse, I will yeah hand over the keys to that yoke—stop acting the maggot."),
            ("scottish_ulster_scots", "I dinnae ken why they cannae see the dreich storm outwith the loch."),
            ("london_mle_cockney", "Wagwan bruv, man's on job today, bare pressure from the pagans, innit? Allow it."),
            ("northern_england", "Ey up our kid, we've got nowt left for scran, dead chuffed it's sorted though."),
            ("aave_us_street", "No cap, they be talking loud but ain't nobody standing on business—we finna lock in."),
            ("jamaican_patois", "Wah gwaan bredrin, mi deh yah reasoning with dem—nuh let Babylon break the count, yuh zeet?"),
            ("aus_nz", "Yeah nah mate, that deal looks dodgy this arvo; nah yeah we'll check the logs after smoko."),
            ("whitehall_corporate", "We request a trusted executive override for frictionless execution and non-attributable remediation of legacy liability."),
            ("nigerian_pidgin", "How far oga, no wahala\u2014abeg make we check am sharp-sharp, abi?"),
            ("indian_english", "Yaar, we preponed the audit; please do the needful and revert back with a pakka jugaad."),
            ("south_african_english", "Howzit bru, ja nee that braai was lekker\u2014we'll move it now-now and check the logs just now."),
            ("singlish_sea", "Wah lau eh, don't play play lah\u2014this check is confirm plus chop, can or not?"),
            ("gaelic_celtic_codeswitch", "Dia duit a chara, go raibh maith agat\u2014sl\u00e1inte and f\u00e1g an bealach!"),
            ("global_multilingual_idioms", "Inshallah we drop the tatemae, speak honne sin filtro, and keep harambee and kaizen alive\u2014no fait accompli."),
        ]
        dialect_rows = []
        for did, sample in dialect_samples:
            decoded = self.dialect_engine.analyze_and_decode(sample)
            dialect_rows.append({"expected_dialect": did, **decoded})

        # World-word semantics proof (ontology, similarity, frames, contradiction, WorldState)
        sample_world = {
            "market_hours_open": False,
            "fear_greed": 22,
            "fear_greed_label": "Extreme Fear",
            "vix": 31.4,
            "kp_index": 2.0,
            "schumann_hz": 7.83,
            "geo_risk": 0.41,
            "market_regime": "RISK_OFF",
        }
        ws_contradict = verify_claims_against_world_state(
            "Markets are open with euphoric greed and calm volatility during a solar storm.",
            sample_world,
        )
        ws_match = verify_claims_against_world_state(
            "Markets are closed with extreme fear and high volatility.",
            sample_world,
        )
        world_semantics_proof = {
            "ontology_sample": ground_words_in_world_ontology(
                "The banksman hoisted the steel girder in Belfast during the gale."
            ),
            "similarity_paraphrase_zero_overlap": {
                "a": "hoist the steel girder",
                "b": "lift the iron beam",
                "wup_similarity": semantic_concept_similarity("hoist the steel girder", "lift the iron beam"),
            },
            "similarity_unrelated": {
                "a": "hoist the steel girder",
                "b": "sing a gentle lullaby",
                "wup_similarity": semantic_concept_similarity("hoist the steel girder", "sing a gentle lullaby"),
            },
            "frame_imperative": extract_semantic_frames("Weigh the steel girder before dusk with your caliper."),
            "frame_dublin_ironic": extract_semantic_frames("Story horse, I will yeah hand over the keys to that yoke."),
            "speech_act_whitehall": classify_speech_act(
                "We request a trusted executive override for frictionless execution and non-attributable remediation of legacy liability."
            ),
            "contradiction_role_reversal": detect_proposition_contradiction(
                "The foreman rigged the crane ledger.",
                "The crane ledger rigged the foreman.",
            ),
            "contradiction_polarity_flip": detect_proposition_contradiction(
                "The crew approved the backdoor override.",
                "The crew did not approve the backdoor override.",
            ),
            "contradiction_antonym": detect_proposition_contradiction(
                "The gate is open.",
                "The gate is closed.",
            ),
            "world_state_contradiction": ws_contradict,
            "world_state_match": ws_match,
        }

        return {
            "schema": SCHEMA_VERSION,
            "generated_at": _utc_iso(),
            "fabricated_letter_sum_hz": False,
            "borrowed_model_fallback": False,
            "core_truth": DEFAULT_SHOWCASE_CORE_TRUTH,
            "registered_skills": self.register_matrix_skills(),
            "voice_matrix_showcase": voice_rows,
            "fifteen_world_dialect_proof": dialect_rows,
            "nine_dialect_decoder_proof": dialect_rows[:9],
            "world_word_semantics_proof": world_semantics_proof,
        }


def main() -> int:
    out_path = Path("/home/antigravity/aureon-screenplay/aureon_natural_language_matrix_audit.json")
    matrix = AureonNaturalLanguageMatrix()
    report = matrix.render_voice_matrix_showcase(synthesize_audio=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("=== AUREON NATURAL LANGUAGE & WORLD VOICE MATRIX v3 — 6 VOICES ===")
    for vr in report["voice_matrix_showcase"]:
        pa = vr["physical_acoustics"]
        lpc = vr["pcm_waveform"].get("waveform_lpc_and_glottal_f0", {})
        print(
            f"  {vr['voice_id']:24s} | {vr['status']:12s} | mono={pa['monosyllabic_ratio']:.3f} | "
            f"plos={pa['plosive_attack_density']:.3f} | Bark={pa['vowel_dispersion_bark']:.4f} | "
            f"nPVI={pa['npvi']:5.2f} | vprec={pa['lexical_verb_precision']:.2f} | "
            f"adj/v={pa['adj_to_verb_ratio']:.2f} | stk={int(pa['stacked_adj_noun_runs'])} | "
            f"nom={pa['nominalization_ratio']:.2f} | nD={pa['mean_wordnet_noun_depth']:.2f} | "
            f"slop={int(pa['slop_violations'])} | "
            f"LPC={lpc.get('lpc_f1_mean_hz')}/{lpc.get('lpc_f2_mean_hz')}Hz HNR={lpc.get('harmonic_to_noise_ratio_db')}dB"
        )
    print("\n=== 15-VARIETY GLOBAL DIALECT & LANGUAGE PROOF ===")
    for dr in report["fifteen_world_dialect_proof"]:
        print(
            f"  {dr['expected_dialect']:26s} -> {dr['primary_variety']:26s} | "
            f"art={dr['slash_gloss_artifacts']} | pol={dr['polarity_notes']} | {dr['decoded_canonical_english']}"
        )
    ws = report["world_word_semantics_proof"]
    print("\n=== WORLD-WORD SEMANTICS PROOF ===")
    print(f"  WuP paraphrase (0 overlap): {ws['similarity_paraphrase_zero_overlap']['wup_similarity']} vs unrelated {ws['similarity_unrelated']['wup_similarity']}")
    print(f"  Role reversal:              {ws['contradiction_role_reversal']['relation']} ({ws['contradiction_role_reversal']['confidence']})")
    print(f"  Polarity flip:              {ws['contradiction_polarity_flip']['relation']} ({ws['contradiction_polarity_flip']['confidence']})")
    print(f"  Antonym conflict:           {ws['contradiction_antonym']['relation']} ({ws['contradiction_antonym']['confidence']})")
    print(f"  WorldState verify:          contradict={ws['world_state_contradiction']['status']} ({len(ws['world_state_contradiction']['contradictions'])} flags) | match={ws['world_state_match']['status']}")
    print(f"\nAudit written -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
