"""Aureon OS — Real Acoustic-Phonetic & Cortical Prosody World Literature Benchmark.

Purges legacy letter-ordinal-sum frequency mappings (``word_to_frequency``) and
evaluates the 513-page merged novel and 112-page shooting screenplay directly
against 10 verbatim Project Gutenberg masterpieces, a shuffled-sentence
white-noise surrogate, and a varied 160-sentence synthetic LLM-slop control
using ONLY physically real, laboratory-verifiable linguistic substrates:

  1. Vocal-Tract Formant Acoustics (Hillenbrand et al. 1995, JASA 97:3099;
     Traunmüller 1990 Bark scale): F1, F2, F3 (Hz), auditory Bark vowel-space
     dispersion, intra-clause stressed-vowel assonance, and conditional ARPAbet
     phoneme transition entropy (Shannon bits/phoneme).
  2. Connected-Speech Metrical Prosody (CMUdict 126k + espeak-ng IPA G2P;
     Selkirk 1996 weak-form cliticization; Grabe & Low 2002): Normalized
     Pairwise Variability Index (``nPVI``), syllabic articulation rate (Hz),
     inter-stress foot frequency (Hz), and 4-syllable metrical foot entropy (bits).
  3. Synthesized 22,050 Hz PCM Speech Waveform Cortical Envelope PSD (Ding
     et al. 2016, Nature Neuroscience 19:158; Varnet et al. 2017, Science
     Advances 3:e1700075): Hilbert amplitude-envelope Welch power shares across
     phrasal delta (0.4-1.3 Hz), stress-foot delta-theta (1.3-3.5 Hz), and
     syllabic theta (3.5-8.0 Hz) bands.
  4. Spoken Breath-Group 1/f Fractal Memory (Peng 1994; Drożdż et al. 2016):
     DFA-1 Hurst exponent ``H`` over physical sentence spoken durations (ms)
     tested against 200 random-permutation surrogates.
  5. Subword BPE Information & Physical Grounding: 65,536-vocab ``Aureon-7B``
     BPE Shannon entropy (nats) and ``audit_prose`` concrete grounding ratio.
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path("/home/antigravity/RA-CONSULTING/Aureon-OS")
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.harmonic.real_linguistic_harmonics import (  # noqa: E402
    evaluate_real_linguistic_substrate,
)
from aureon.intelligence.aureon_anti_slop_gate import audit_prose  # noqa: E402
from aureon.intelligence.auris_aureon_7b_bridge import load_aureon_7b_tokenizer  # noqa: E402

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z']*")
_SENT_RE = re.compile(r"[^.!?\n]+[.!?]")


def build_varied_non_repeating_ai_slop(n_sentences: int = 180, seed: int = 42) -> str:
    """Build a varied, combinatorially distinct LLM-slop control (no identical copy-paste sentences)."""
    rng = np.random.default_rng(seed)
    openers = [
        "At the threshold of a rapidly shifting era,",
        "In the intricate tapestry of collective memory and ambition,",
        "Amidst the palpable tension of competing institutional priorities,",
        "As the chapter closed on an uncertain decade of transition,",
        "Standing squarely at the crossroads of destiny and obligation,",
        "Beneath the lingering shroud of secrecy surrounding the initiative,",
        "Guided by an unwavering commitment to shared solidarity,",
        "Throughout a journey fraught with peril and unforeseen complexities,",
    ]
    subjects = [
        "the leadership team",
        "the determined protagonist",
        "every dedicated stakeholder",
        "the emerging coalition",
        "the resilient community",
        "their visionary alliance",
        "the embattled council",
        "each steadfast participant",
    ]
    predicates = [
        "delved into the multifaceted implications of systemic transformation",
        "served as a profound testament to the resilience of the human spirit",
        "navigated a whirlwind of emotions with unflinching resolve and fortitude",
        "illuminated a beacon of hope across the evolving landscape of adversity",
        "left an indelible mark upon the overarching endeavor of reconciliation",
        "embraced the transformative significance of enduring camaraderie and purpose",
        "confronted the daunting quandaries of progress with unwavering dedication",
        "forged a symphony of perseverance amidst the shifting tides of uncertainty",
    ]
    codas = [
        "for generations yet to come.",
        "despite the formidable challenges ahead.",
        "within an ever-changing global paradigm.",
        "while honoring the weight of shared aspirations.",
        "as history itself bore silent witness.",
        "toward a horizon of renewed possibility.",
    ]
    sents: list[str] = []
    for i in range(n_sentences):
        s = (
            f"{openers[(i + int(rng.integers(0, 8))) % len(openers)]} "
            f"{subjects[(i * 3 + int(rng.integers(0, 8))) % len(subjects)]} "
            f"{predicates[(i * 5 + int(rng.integers(0, 8))) % len(predicates)]} "
            f"{codas[(i * 7 + int(rng.integers(0, 6))) % len(codas)]}"
        )
        sents.append(s)
    return " ".join(sents)


def evaluate_work(
    title: str,
    category: str,
    full_text: str,
    tokenizer: Any,
) -> dict[str, Any]:
    """Run 100% real acoustic-phonetic, prosodic, and fractal speech benchmark on a corpus."""
    total_words = len(_WORD_RE.findall(full_text))
    n = len(full_text)
    if n > 66000:
        mid = int(n * 0.618)
        sample = (
            full_text[:22000]
            + "\n"
            + full_text[max(0, mid - 11000) : min(n, mid + 11000)]
            + "\n"
            + full_text[-22000:]
        )
    else:
        sample = full_text

    real_sub = evaluate_real_linguistic_substrate(
        full_text,
        synthesize_audio=True,
        n_dfa_surrogates=200,
    )
    slop = audit_prose(full_text if n < 250000 else sample, label=title)
    bpe_ids = tokenizer.encode(sample[:30000])
    bpe_stream = tokenizer.analyze_token_stream(bpe_ids)

    vf = real_sub["vocal_tract_formants"]
    mp = real_sub["metrical_prosody"]
    dfa = real_sub["spoken_duration_dfa_fractal"]
    pcm = real_sub["synthesized_pcm_speech_modulation"]

    return {
        "title": title,
        "category": category,
        "total_words": total_words,
        "fabricated_letter_sum_hz": False,
        "cmudict_coverage": real_sub["cmudict_direct_coverage"],
        # 1. Vocal-tract formant acoustics (Hz & Bark)
        "mean_f1_hz": vf["mean_f1_hz"],
        "mean_f2_hz": vf["mean_f2_hz"],
        "mean_f3_hz": vf["mean_f3_hz"],
        "vowel_dispersion_bark": vf["vowel_space_dispersion_bark"],
        "local_assonance_rate": vf["local_assonance_rate"],
        "phoneme_entropy_bits": vf["phoneme_transition_entropy_bits"],
        # 2. Connected-speech metrical prosody
        "prosodic_npvi": mp["npvi"],
        "syllable_rate_hz": mp["syllable_rate_hz"],
        "stress_foot_rate_hz": mp["stress_foot_rate_hz"],
        "stress_foot_entropy_bits": mp["stress_foot_entropy_bits"],
        # 3. Synthesized 22,050 Hz PCM speech cortical envelope PSD
        "pcm_phrasal_delta_hz": pcm.get("phrasal_delta_peak_hz", 0.0),
        "pcm_phrasal_delta_share": pcm.get("phrasal_delta_power_share", 0.0),
        "pcm_foot_peak_hz": pcm.get("foot_delta_theta_peak_hz", 0.0),
        "pcm_syllabic_theta_hz": pcm.get("syllabic_theta_peak_hz", 0.0),
        "pcm_phrase_to_syllable_ratio": pcm.get("hierarchical_phrase_to_syllable_ratio", 0.0),
        "pcm_spectral_centroid_hz": pcm.get("acoustic_spectral_centroid_hz", 0.0),
        # 4. Spoken breath-group 1/f fractal memory (ms)
        "spoken_duration_cv": real_sub["spoken_sentence_duration_cv"],
        "spoken_dfa_hurst_H": dfa["hurst_H"],
        "spoken_dfa_z_score": dfa["z_score"],
        "spoken_dfa_p_value": dfa["p_value"],
        "passes_fractal_null": dfa["passes_fractal_null"],
        # 5. Subword BPE entropy & physical grounding
        "aureon_7b_bpe_entropy_nats": round(bpe_stream["empirical_entropy_nats"], 4),
        "physical_grounding_ratio": round(slop.grounding_ratio, 4),
        "slop_violations": slop.violation_count,
    }


def main() -> int:
    tokenizer = load_aureon_7b_tokenizer(REPO_ROOT)
    lit_dir = Path("/home/antigravity/aureon-screenplay/world_literature_corpus")
    out_dir = Path("/home/antigravity/aureon-screenplay")

    novel_full_md = (out_dir / "A_SONG_OF_SPACE_AND_TIME_Merged_Novel.md").read_text(encoding="utf-8")
    novel_body = novel_full_md.split("## Sources and notes")[0]
    script_body = (out_dir / "A_SONG_OF_SPACE_AND_TIME_Full_Shooting_Script.fountain").read_text(encoding="utf-8")

    # Shuffled-sentence white-noise surrogate of our own novel
    rng = np.random.default_rng(20261227)
    novel_sents = _SENT_RE.findall(novel_body)
    shuffled_novel = " ".join(novel_sents[i] for i in rng.permutation(len(novel_sents))[:1800])
    varied_slop = build_varied_non_repeating_ai_slop(n_sentences=180)

    works_to_run: list[tuple[str, str, str]] = [
        ("A Song of Space and Time (513p Novel)", "Aureon Synthesis", novel_body),
        ("A Song of Space and Time (112p Script)", "Aureon Synthesis", script_body),
        ("Homer — The Odyssey", "World Canon (Epic)", (lit_dir / "homer_odyssey.txt").read_text(encoding="utf-8")),
        ("William Shakespeare — Hamlet", "World Canon (Drama)", (lit_dir / "shakespeare_hamlet.txt").read_text(encoding="utf-8")),
        ("Herman Melville — Moby-Dick", "World Canon (Novel)", (lit_dir / "melville_moby_dick.txt").read_text(encoding="utf-8")),
        ("Leo Tolstoy — War and Peace", "World Canon (Novel)", (lit_dir / "tolstoy_war_and_peace.txt").read_text(encoding="utf-8")),
        ("Fyodor Dostoevsky — Crime and Punishment", "World Canon (Novel)", (lit_dir / "dostoevsky_crime_and_punishment.txt").read_text(encoding="utf-8")),
        ("James Joyce — Dubliners", "World Canon (Irish Realism)", (lit_dir / "joyce_dubliners.txt").read_text(encoding="utf-8")),
        ("Joseph Conrad — Heart of Darkness", "World Canon (Novella)", (lit_dir / "conrad_heart_of_darkness.txt").read_text(encoding="utf-8")),
        ("Jane Austen — Pride and Prejudice", "World Canon (Novel)", (lit_dir / "austen_pride_and_prejudice.txt").read_text(encoding="utf-8")),
        ("Marcus Aurelius — Meditations", "World Canon (Philosophy)", (lit_dir / "marcus_aurelius_meditations.txt").read_text(encoding="utf-8")),
        ("J. M. Synge — Playboy of the Western World", "World Canon (Irish Drama)", (lit_dir / "synge_playboy_western_world.txt").read_text(encoding="utf-8")),
        ("Shuffled Novel Surrogate (White-Noise Null)", "Null Control", shuffled_novel),
        ("Varied Non-Repeating AI Slop (Control)", "Negative Control", varied_slop),
    ]

    results = [evaluate_work(title, cat, txt, tokenizer) for title, cat, txt in works_to_run]

    canon = [r for r in results if r["category"].startswith("World Canon")]
    canon_bands: dict[str, dict[str, float]] = {}
    for metric in (
        "vowel_dispersion_bark",
        "phoneme_entropy_bits",
        "prosodic_npvi",
        "stress_foot_rate_hz",
        "stress_foot_entropy_bits",
        "pcm_phrasal_delta_share",
        "pcm_phrase_to_syllable_ratio",
        "spoken_duration_cv",
        "spoken_dfa_hurst_H",
        "aureon_7b_bpe_entropy_nats",
        "physical_grounding_ratio",
    ):
        vals = [float(r[metric]) for r in canon]
        canon_bands[metric] = {
            "canon_min": round(min(vals), 4),
            "canon_mean": round(statistics.mean(vals), 4),
            "canon_max": round(max(vals), 4),
        }

    report = {
        "schema": "aureon.real_acoustic_world_literature_benchmark.v2",
        "substrate_verification": "REAL_CMUDICT_FORMANTS_ESPEAK_PCM_AND_SPOKEN_DFA",
        "fabricated_letter_sum_hz": False,
        "canon_reference_bands": canon_bands,
        "works": results,
    }
    out_path = out_dir / "world_literature_harmonic_benchmark.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"{'WORK':43s} | {'nPVI':5s} | {'BARK':6s} | {'PH-ENT':6s} | {'PCM-d%':6s} | "
        f"{'P/S-R':6s} | {'DUR-CV':6s} | {'DFA-H':6s} | {'Z-NULL':6s} | {'SLOP':4s}"
    )
    print("-" * 124)
    for r in results:
        print(
            f"{r['title'][:43]:43s} | {r['prosodic_npvi']:5.2f} | {r['vowel_dispersion_bark']:6.4f} | "
            f"{r['phoneme_entropy_bits']:6.4f} | {r['pcm_phrasal_delta_share']:6.4f} | "
            f"{r['pcm_phrase_to_syllable_ratio']:6.4f} | {r['spoken_duration_cv']:6.4f} | "
            f"{r['spoken_dfa_hurst_H']:6.4f} | {r['spoken_dfa_z_score']:6.2f} | {r['slop_violations']:4d}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
