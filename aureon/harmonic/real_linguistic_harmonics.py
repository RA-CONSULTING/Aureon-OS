"""Real Acoustic-Phonetic, Prosodic & Cortical Speech Harmonic Substrate.

Replaces arbitrary orthography-to-Hz hashes (e.g. letter-ordinal sums modulo
2000) with laboratory-verifiable speech acoustics, phonology, prosodic rhythm,
and multi-scale fractal timing grounded in peer-reviewed speech science:

  1. Phonological & Lexical-Stress Transcription:
     - Carnegie Mellon University Pronouncing Dictionary (``cmudict``, 126,052
       ARPAbet entries with primary ``1``, secondary ``2``, and unstressed ``0``
       syllable nuclei), paired with batched ``espeak-ng --ipa`` grapheme-to-phoneme
       fallback for out-of-vocabulary proper nouns and Hiberno-English names.
     - Homophones (``rite`` / ``right`` / ``write``) map to identical phoneme
       and acoustic representations, as physical acoustics requires.

  2. Vocal-Tract Formant Physics (F1, F2, F3 in Physical Hz & Auditory Bark):
     - Empirical adult human vocal-tract resonance frequencies from Hillenbrand,
       Getty, Clark & Wheeler (1995, J. Acoust. Soc. Am. 97(5):3099-3111) and
       Peterson & Barney (1952, JASA 24:175-184), with unstressed schwa modeled
       on the neutral quarter-wave vocal tube (500 / 1500 / 2500 Hz; Fant 1960).
     - Critical-band auditory Bark conversion via Traunmüller (1990, JASA 88:97)
       and vowel-space dispersion in Bark (Bradlow, Torretta & Pisoni 1996).

  3. Metrical Stress Rhythm & Prosodic Timing (ms, Hz, nPVI, Shannon Bits):
     - Syllable duration estimation (ms) from vowel tenseness/diphthongization,
       lexical stress, onset/coda cluster weight, and pre-boundary lengthening
       (Crystal & House 1988, JASA 83:1553; Wightman et al. 1992, JASA 91:1707).
     - Normalized Pairwise Variability Index (``nPVI``, Grabe & Low 2002,
       Laboratory Phonology 7:515-546), inter-stress foot frequency (Hz),
       syllabic articulation rate (Hz), and metrical stress-foot entropy (bits).

  4. Physical Synthesized Speech Waveform & Cortical Envelope Modulation PSD:
     - Direct ``22,050 Hz`` 16-bit PCM acoustic waveform synthesis via
       ``espeak-ng --stdout`` followed by analytic Hilbert amplitude envelope
       extraction (``scipy.signal.hilbert``) and Welch Power Spectral Density
       (``scipy.signal.welch``) across the three neurobiological cortical speech
       tracking bands (Ding et al. 2016, Nature Neuroscience 19:158-164;
       Varnet et al. 2017, Science Advances 3:e1700075):
         * Phrasal delta band (0.4 - 1.3 Hz)
         * Metrical stress-foot delta-theta band (1.3 - 3.5 Hz)
         * Syllabic theta band (3.5 - 8.0 Hz)

  5. Multi-Scale 1/f Fractal Breath-Group Memory (DFA-1 + 200 Surrogates):
     - First-order Detrended Fluctuation Analysis (Peng et al. 1994; Drożdż
       et al. 2016, Information Sciences 331:32-44) over real spoken sentence
       acoustic durations (ms), tested against 200 random-permutation surrogates.
"""

from __future__ import annotations

import importlib.util
import io
import math
import re
import statistics
import subprocess
import sysconfig
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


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

import cmudict
import numpy as np
from scipy import linalg, signal

_WORD_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z']*|[.,;:!?\u2014-]")
_ALPHA_WORD_RE = re.compile(r"^[A-Za-z][A-Za-z']*$")
_SENT_RE = re.compile(r"[^.!?\n]+[.!?]")
_CLAUSE_PUNCT = frozenset({",", ";", ":", "\u2014", "-"})
_FINAL_PUNCT = frozenset({".", "!", "?"})

# Load 126k-word CMU Pronouncing Dictionary once at module import
_CMU_RAW: dict[str, list[list[str]]] = cmudict.dict()
_OOV_CACHE: dict[str, list[str]] = {}

# Empirical adult human vocal-tract formants (F1, F2, F3 in true physical Hz)
# Mean adult resonances synthesized from Hillenbrand et al. (1995, JASA 97:3099,
# Table V) & Peterson & Barney (1952, JASA 24:175); unstressed schwa AH0 from
# Fant (1960) 17.5 cm uniform vocal-tract quarter-wave resonances.
VOWEL_FORMANTS_HZ: dict[str, tuple[float, float, float]] = {
    "IY": (342.0, 2322.0, 3000.0),  # /i/  beam, steel, reed
    "IH": (427.0, 2034.0, 2684.0),  # /ɪ/  ink, brick, hill
    "EY": (476.0, 2089.0, 2691.0),  # /eɪ/ crane, slate, wave
    "EH": (580.0, 1799.0, 2605.0),  # /ɛ/  ledger, cell, thread
    "AE": (669.0, 1727.0, 2504.0),  # /æ/  ash, hand, bann
    "AA": (768.0, 1333.0, 2522.0),  # /ɑ/  dark, heart, star
    "AO": (652.0, 997.0, 2538.0),   # /ɔ/  wall, shore, cord
    "OW": (497.0, 910.0, 2459.0),   # /oʊ/ stone, load, boat
    "UH": (469.0, 1122.0, 2434.0),  # /ʊ/  book, foot, wood
    "UW": (378.0, 997.0, 2343.0),   # /u/  roof, truth, loom
    "AH": (623.0, 1200.0, 2550.0),  # /ʌ/  mud, blood, sun (stressed)
    "AH0": (500.0, 1500.0, 2500.0), # /ə/  neutral schwa tube (unstressed)
    "ER": (474.0, 1379.0, 1710.0),  # /ɝ/  burn, earth, work (rhotic F3 drop)
    "AY": (660.0, 1720.0, 2580.0),  # /aɪ/ wire, tide, light (trajectory mid)
    "AW": (680.0, 1180.0, 2510.0),  # /aʊ/ down, ground, count (trajectory mid)
    "OY": (535.0, 1510.0, 2540.0),  # /ɔɪ/ boyne, voice, oil (trajectory mid)
}

TENSE_OR_DIPHTHONG_VOWELS = frozenset({
    "IY", "EY", "AA", "AO", "OW", "UW", "ER", "AY", "AW", "OY",
})
ARPABET_VOWELS = frozenset({
    "IY", "IH", "EY", "EH", "AE", "AA", "AO", "OW", "UH", "UW",
    "AH", "ER", "AY", "AW", "OY",
})

# Closed-class monosyllabic English function words that cliticize (destress to 0
# with vowel reduction in connected speech; Selkirk 1996; Roach 2009, Ch. 12).
WEAK_FORM_FUNCTION_WORDS = frozenset({
    "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "from", "with",
    "as", "into", "unto", "than", "that", "and", "but", "or", "nor", "if", "so",
    "is", "am", "are", "was", "were", "be", "been", "have", "has", "had", "do",
    "does", "did", "can", "could", "will", "would", "shall", "should", "may",
    "might", "must", "he", "him", "his", "she", "her", "it", "its", "we", "us",
    "our", "they", "them", "their", "you", "your", "me", "my", "who", "whom",
})


def hz_to_bark(freq_hz: float) -> float:
    """Convert physical acoustic frequency (Hz) to auditory critical-band rate (Bark).

    Reference: Traunmüller (1990), J. Acoust. Soc. Am. 88(1): 97-100.
    """
    if freq_hz <= 0.0:
        return 0.0
    z = (26.81 * freq_hz) / (1960.0 + freq_hz) - 0.53
    if z < 2.0:
        z += 0.15 * (2.0 - z)
    elif z > 20.1:
        z += 0.22 * (z - 20.1)
    return z


_SCHWA_BARK: tuple[float, float] = (hz_to_bark(500.0), hz_to_bark(1500.0))

# Map IPA characters emitted by espeak-ng into ARPAbet phonemes + stress
_IPA_CONSONANT_MAP: dict[str, str] = {
    "p": "P", "b": "B", "t": "T", "d": "D", "k": "K", "ɡ": "G", "g": "G",
    "f": "F", "v": "V", "θ": "TH", "ð": "DH", "s": "S", "z": "Z",
    "ʃ": "SH", "ʒ": "ZH", "h": "HH", "m": "M", "n": "N", "ŋ": "NG",
    "l": "L", "ɹ": "R", "r": "R", "ɾ": "R", "w": "W", "j": "Y",
}


def _ipa_word_to_arpabet(ipa_word: str) -> list[str]:
    """Convert an espeak-ng IPA word string (with ˈ/ˌ stress marks) to ARPAbet tokens."""
    s = ipa_word.strip()
    if not s:
        return []
    phones: list[str] = []
    pending_stress = "0"
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "ˈ":
            pending_stress = "1"
            i += 1
            continue
        if ch == "ˌ":
            pending_stress = "2"
            i += 1
            continue
        if ch in ("ː", ".", " ", "\u200d", "_"):
            i += 1
            continue

        two = s[i : i + 2]
        three = s[i : i + 3]
        # Affricates
        if two in ("tʃ", "t͡"):
            phones.append("CH")
            i += 2
            continue
        if two in ("dʒ", "d͡"):
            phones.append("JH")
            i += 2
            continue
        # Diphthongs and long IPA vowel sequences
        if three in ("aɪə", "aʊə"):
            v = "AY" if three.startswith("aɪ") else "AW"
            phones.append(f"{v}{pending_stress}")
            phones.append("ER0")
            pending_stress = "0"
            i += 3
            continue
        if two in ("eɪ", "eː"):
            phones.append(f"EY{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two == "aɪ":
            phones.append(f"AY{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two == "ɔɪ":
            phones.append(f"OY{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two == "aʊ":
            phones.append(f"AW{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two in ("əʊ", "oʊ", "oː"):
            phones.append(f"OW{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two == "iː":
            phones.append(f"IY{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two == "uː":
            phones.append(f"UW{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two == "ɑː":
            phones.append(f"AA{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two == "ɔː":
            phones.append(f"AO{pending_stress}")
            pending_stress = "0"
            i += 2
            continue
        if two in ("ɜː", "ɚː"):
            phones.append(f"ER{pending_stress}")
            pending_stress = "0"
            i += 2
            continue

        # Single-character IPA vowels
        if ch in ("i", "ɪ", "ᵻ"):
            v = "IY" if ch == "i" and pending_stress != "0" else "IH"
            phones.append(f"{v}{pending_stress}")
            pending_stress = "0"
            i += 1
            continue
        if ch in ("e", "ɛ"):
            phones.append(f"EH{pending_stress}")
            pending_stress = "0"
            i += 1
            continue
        if ch in ("æ", "a"):
            phones.append(f"AE{pending_stress}")
            pending_stress = "0"
            i += 1
            continue
        if ch in ("ɑ", "ɒ"):
            v = "AA" if ch == "ɑ" else "AO"
            phones.append(f"{v}{pending_stress}")
            pending_stress = "0"
            i += 1
            continue
        if ch == "ɔ":
            phones.append(f"AO{pending_stress}")
            pending_stress = "0"
            i += 1
            continue
        if ch == "ʊ":
            phones.append(f"UH{pending_stress}")
            pending_stress = "0"
            i += 1
            continue
        if ch == "u":
            phones.append(f"UW{pending_stress}")
            pending_stress = "0"
            i += 1
            continue
        if ch in ("ʌ", "ə"):
            st = "0" if ch == "ə" and pending_stress == "0" else (pending_stress if pending_stress != "0" else "0")
            phones.append(f"AH{st}")
            pending_stress = "0"
            i += 1
            continue
        if ch in ("ɜ", "ɚ"):
            phones.append(f"ER{pending_stress}")
            pending_stress = "0"
            i += 1
            continue

        if ch in _IPA_CONSONANT_MAP:
            phones.append(_IPA_CONSONANT_MAP[ch])
        i += 1

    # Ensure single-syllable content words without explicit IPA stress mark carry stress
    vowel_idxs = [idx for idx, p in enumerate(phones) if p[:-1] in ARPABET_VOWELS]
    if len(vowel_idxs) == 1 and phones[vowel_idxs[0]].endswith("0") and phones[vowel_idxs[0]][:-1] != "AH":
        v_idx = vowel_idxs[0]
        phones[v_idx] = phones[v_idx][:-1] + "1"
    return phones


def _fallback_orthographic_g2p(word: str) -> list[str]:
    """Deterministic fallback only if espeak-ng binary is unavailable."""
    w = word.lower()
    groups = re.findall(r"[aeiouy]+|[^aeiouy']+", w)
    out: list[str] = []
    first_v = True
    for g in groups:
        if g[0] in "aeiouy":
            st = "1" if first_v else "0"
            first_v = False
            if "ee" in g or "ea" in g:
                out.append(f"IY{st}")
            elif "oo" in g:
                out.append(f"UW{st}")
            elif "ou" in g or "ow" in g:
                out.append(f"AW{st}")
            elif "ai" in g or "ay" in g:
                out.append(f"EY{st}")
            elif "o" in g:
                out.append(f"OW{st}")
            elif "a" in g:
                out.append(f"AE{st}")
            elif "i" in g or "y" in g:
                out.append(f"IH{st}")
            elif "u" in g:
                out.append(f"AH{st}")
            else:
                out.append(f"EH{st}")
        else:
            for ch in g:
                if ch in _IPA_CONSONANT_MAP:
                    out.append(_IPA_CONSONANT_MAP[ch])
    return out or ["AH0"]


def _prime_oov_words_with_espeak(words: set[str]) -> None:
    """Batch-transcribe any OOV words not in CMUdict via espeak-ng --ipa."""
    missing = sorted(w for w in words if w not in _CMU_RAW and w not in _OOV_CACHE and len(w) <= 32)
    if not missing:
        return
    # Process in chunks of 400 unique OOV words separated by newlines so 1 line = 1 word
    for start in range(0, len(missing), 400):
        batch = missing[start : start + 400]
        try:
            proc = subprocess.run(
                ["espeak-ng", "-q", "--ipa", "-v", "en-gb"],
                input="\n".join(batch) + "\n",
                text=True,
                capture_output=True,
                timeout=8,
                check=False,
            )
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            if len(lines) == len(batch):
                for w, ipa_ln in zip(batch, lines):
                    parsed = _ipa_word_to_arpabet(ipa_ln)
                    _OOV_CACHE[w] = parsed if parsed else _fallback_orthographic_g2p(w)
                continue
        except Exception:  # noqa: BLE001
            pass
        for w in batch:
            _OOV_CACHE[w] = _fallback_orthographic_g2p(w)


def word_to_phonemes(word: str, *, connected_speech: bool = True) -> list[str]:
    """Return canonical ARPAbet phoneme + lexical stress list for an English word.

    When ``connected_speech=True`` (default), closed-class monosyllabic function
    words (``the, to, of, in, and, that, ...``) cliticize to unstressed weak forms
    (stress ``0``) per Selkirk (1996) and Roach (2009, Ch. 12).
    """
    w = word.lower().strip("'")
    if not w:
        return []
    if w in _CMU_RAW:
        base = list(_CMU_RAW[w][0])
    elif w.endswith("'s") and w[:-2] in _CMU_RAW:
        base = list(_CMU_RAW[w[:-2]][0]) + ["Z"]
    else:
        if w not in _OOV_CACHE:
            _prime_oov_words_with_espeak({w})
        base = list(_OOV_CACHE.get(w, []))

    if connected_speech and w in WEAK_FORM_FUNCTION_WORDS:
        reduced: list[str] = []
        for p in base:
            if p[-1:].isdigit() and p[:-1] in ARPABET_VOWELS:
                v_core = "IH" if p[:-1] in ("IH", "IY") else "AH"
                reduced.append(f"{v_core}0")
            else:
                reduced.append(p)
        return reduced
    return base


@dataclass
class SyllableUnit:
    vowel: str          # Base ARPAbet vowel e.g. 'OW', 'IY', 'AH'
    stress: int         # 0 = unstressed, 1 = primary, 2 = secondary
    onset_count: int    # Number of preceding consonants in syllable
    coda_count: int     # Number of trailing consonants in syllable
    duration_ms: float  # Physical spoken syllable duration in milliseconds
    f1_hz: float        # 1st vocal-tract formant frequency (Hz)
    f2_hz: float        # 2nd vocal-tract formant frequency (Hz)
    f3_hz: float        # 3rd vocal-tract formant frequency (Hz)
    z1_bark: float      # F1 in auditory Bark
    z2_bark: float      # F2 in auditory Bark
    clause_break: bool  # Followed by comma/clause boundary
    sent_break: bool    # Followed by sentence boundary


def _syllabify_word_phonemes(
    phones: list[str],
    *,
    clause_break: bool = False,
    sent_break: bool = False,
) -> list[SyllableUnit]:
    """Segment a word's ARPAbet phoneme list into physical acoustic SyllableUnits."""
    vowel_positions = [i for i, p in enumerate(phones) if p[:-1] in ARPABET_VOWELS]
    if not vowel_positions:
        return []

    units: list[SyllableUnit] = []
    n_v = len(vowel_positions)
    for idx, v_pos in enumerate(vowel_positions):
        ph = phones[v_pos]
        v_base = ph[:-1]
        stress = int(ph[-1]) if ph[-1].isdigit() else 0

        if idx == 0:
            onset_c = v_pos
        else:
            inter = v_pos - vowel_positions[idx - 1] - 1
            onset_c = (inter + 1) // 2

        if idx == n_v - 1:
            coda_c = len(phones) - 1 - v_pos
        else:
            inter_next = vowel_positions[idx + 1] - v_pos - 1
            coda_c = inter_next // 2

        # Formant lookup (Hillenbrand 1995 / Fant 1960 schwa)
        fkey = "AH0" if (v_base == "AH" and stress == 0) else v_base
        f1, f2, f3 = VOWEL_FORMANTS_HZ.get(fkey, (500.0, 1500.0, 2500.0))
        z1 = hz_to_bark(f1)
        z2 = hz_to_bark(f2)

        # Empirical syllable duration in ms (Crystal & House 1988; Wightman et al. 1992)
        if stress == 0:
            base_ms = 105.0 if v_base in ("AH", "IH", "ER") else 135.0
        elif stress == 2:
            base_ms = 195.0 if v_base in TENSE_OR_DIPHTHONG_VOWELS else 170.0
        else:
            base_ms = 248.0 if v_base in TENSE_OR_DIPHTHONG_VOWELS else 208.0

        dur_ms = base_ms + 20.0 * max(0, onset_c - 1) + 26.0 * coda_c
        is_last = idx == n_v - 1
        if is_last and sent_break:
            dur_ms += 90.0
        elif is_last and clause_break:
            dur_ms += 60.0

        units.append(
            SyllableUnit(
                vowel=v_base,
                stress=stress,
                onset_count=onset_c,
                coda_count=coda_c,
                duration_ms=dur_ms,
                f1_hz=f1,
                f2_hz=f2,
                f3_hz=f3,
                z1_bark=z1,
                z2_bark=z2,
                clause_break=is_last and clause_break,
                sent_break=is_last and sent_break,
            )
        )
    return units


def transcribe_text_prosody(text: str) -> tuple[list[SyllableUnit], list[str], float]:
    """Transcribe raw text into physical SyllableUnits, bare phoneme stream, and CMUdict coverage."""
    tokens = _WORD_TOKEN_RE.findall(text or "")
    alpha_words = [t.lower().strip("'") for t in tokens if _ALPHA_WORD_RE.match(t)]
    unique_alpha = set(w for w in alpha_words if w)
    _prime_oov_words_with_espeak(unique_alpha)

    in_cmu = sum(1 for w in alpha_words if w in _CMU_RAW or (w.endswith("'s") and w[:-2] in _CMU_RAW))
    cmu_coverage = in_cmu / max(len(alpha_words), 1)

    syllables: list[SyllableUnit] = []
    bare_phonemes: list[str] = []

    n_tok = len(tokens)
    for i, tok in enumerate(tokens):
        if not _ALPHA_WORD_RE.match(tok):
            continue
        next_tok = tokens[i + 1] if i + 1 < n_tok else ""
        c_break = next_tok in _CLAUSE_PUNCT
        s_break = next_tok in _FINAL_PUNCT
        phones = word_to_phonemes(tok)
        if not phones:
            continue
        for p in phones:
            bare_phonemes.append(p[:-1] if p[-1].isdigit() else p)
        syllables.extend(_syllabify_word_phonemes(phones, clause_break=c_break, sent_break=s_break))

    return syllables, bare_phonemes, round(cmu_coverage, 4)


def compute_prosodic_npvi_and_rhythm(syllables: list[SyllableUnit]) -> dict[str, float]:
    """Compute Grabe & Low (2002) nPVI, inter-stress foot rate (Hz), and stress-foot entropy (bits)."""
    if len(syllables) < 6:
        return {
            "npvi": 0.0,
            "syllable_rate_hz": 0.0,
            "stress_foot_rate_hz": 0.0,
            "mean_inter_stress_ms": 0.0,
            "stress_foot_entropy_bits": 0.0,
            "stressed_syllable_ratio": 0.0,
        }

    # 1. Intra-clause nPVI (do not compare across silent sentence/clause pause boundaries)
    pvi_terms: list[float] = []
    for k in range(len(syllables) - 1):
        s_a = syllables[k]
        s_b = syllables[k + 1]
        if s_a.clause_break or s_a.sent_break:
            continue
        denom = 0.5 * (s_a.duration_ms + s_b.duration_ms)
        if denom > 1e-6:
            pvi_terms.append(abs(s_a.duration_ms - s_b.duration_ms) / denom)
    npvi = 100.0 * (sum(pvi_terms) / max(len(pvi_terms), 1))

    # 2. Spoken articulation rate (syllables / second of active phonation in Hz)
    total_phonation_sec = sum(s.duration_ms for s in syllables) / 1000.0
    syll_rate_hz = len(syllables) / max(total_phonation_sec, 1e-6)

    # 3. Inter-Stress Interval (ISI in ms) between primary/secondary stressed nuclei -> Foot frequency (Hz)
    isis_ms: list[float] = []
    acc_ms = 0.0
    seen_stress = False
    for s in syllables:
        if s.stress in (1, 2):
            if seen_stress and 120.0 <= acc_ms <= 1600.0:
                isis_ms.append(acc_ms)
            acc_ms = s.duration_ms
            seen_stress = True
        else:
            if seen_stress:
                acc_ms += s.duration_ms
        if s.sent_break:
            seen_stress = False
            acc_ms = 0.0

    mean_isi_ms = statistics.mean(isis_ms) if isis_ms else 500.0
    foot_rate_hz = 1000.0 / max(mean_isi_ms, 1.0)

    # 4. Metrical 4-syllable foot pattern Shannon entropy (bits)
    binary_stress = ["1" if s.stress > 0 else "0" for s in syllables]
    tetragrams = ["".join(binary_stress[i : i + 4]) for i in range(0, len(binary_stress) - 3, 2)]
    counts = Counter(tetragrams)
    n_tet = max(sum(counts.values()), 1)
    foot_entropy = -sum((c / n_tet) * math.log2(c / n_tet) for c in counts.values() if c > 0)

    stressed_ratio = sum(1 for s in syllables if s.stress > 0) / len(syllables)
    return {
        "npvi": round(npvi, 2),
        "syllable_rate_hz": round(syll_rate_hz, 3),
        "stress_foot_rate_hz": round(foot_rate_hz, 3),
        "mean_inter_stress_ms": round(mean_isi_ms, 1),
        "stress_foot_entropy_bits": round(foot_entropy, 4),
        "stressed_syllable_ratio": round(stressed_ratio, 4),
    }


def compute_vocal_tract_formant_harmonics(
    syllables: list[SyllableUnit],
    bare_phonemes: list[str],
) -> dict[str, float]:
    """Compute physical vocal-tract formant resonances (Hz), Bark dispersion, assonance, and phonotactic entropy."""
    stressed = [s for s in syllables if s.stress > 0]
    pool = stressed if len(stressed) >= 8 else syllables
    if not pool:
        return {
            "mean_f1_hz": 0.0,
            "mean_f2_hz": 0.0,
            "mean_f3_hz": 0.0,
            "f2_f1_timbre_ratio": 0.0,
            "vowel_space_dispersion_bark": 0.0,
            "local_assonance_rate": 0.0,
            "phoneme_transition_entropy_bits": 0.0,
        }

    mean_f1 = statistics.mean(s.f1_hz for s in pool)
    mean_f2 = statistics.mean(s.f2_hz for s in pool)
    mean_f3 = statistics.mean(s.f3_hz for s in pool)

    # Vowel-space dispersion in auditory Bark relative to neutral vocal-tract schwa (Bradlow et al. 1996)
    z1_c, z2_c = _SCHWA_BARK
    dispersions = [math.hypot(s.z1_bark - z1_c, s.z2_bark - z2_c) for s in pool]
    mean_disp_bark = statistics.mean(dispersions)

    # Local stressed-vowel assonance within clauses (adjacent or near-adjacent stressed vowels within 0.85 Bark)
    assonance_hits = 0
    assonance_pairs = 0
    clause_stressed: list[SyllableUnit] = []
    for s in syllables:
        if s.stress > 0:
            clause_stressed.append(s)
        if s.clause_break or s.sent_break:
            for i in range(len(clause_stressed) - 1):
                a = clause_stressed[i]
                b = clause_stressed[i + 1]
                assonance_pairs += 1
                if a.vowel == b.vowel or math.hypot(a.z1_bark - b.z1_bark, a.z2_bark - b.z2_bark) <= 0.85:
                    assonance_hits += 1
            clause_stressed = []

    assonance_rate = assonance_hits / max(assonance_pairs, 1)

    # Conditional phoneme bigram transition entropy H(P_t | P_{t-1}) in Shannon bits/phoneme
    if len(bare_phonemes) >= 10:
        uni = Counter(bare_phonemes[:-1])
        bi = Counter(zip(bare_phonemes[:-1], bare_phonemes[1:]))
        n_bi = sum(bi.values())
        cond_ent = -sum(
            (cnt / n_bi) * math.log2(cnt / uni[p1])
            for (p1, _p2), cnt in bi.items()
            if cnt > 0 and uni[p1] > 0
        )
    else:
        cond_ent = 0.0

    return {
        "mean_f1_hz": round(mean_f1, 1),
        "mean_f2_hz": round(mean_f2, 1),
        "mean_f3_hz": round(mean_f3, 1),
        "f2_f1_timbre_ratio": round(mean_f2 / max(mean_f1, 1.0), 3),
        "vowel_space_dispersion_bark": round(mean_disp_bark, 4),
        "local_assonance_rate": round(assonance_rate, 4),
        "phoneme_transition_entropy_bits": round(cond_ent, 4),
    }


def synthesize_and_measure_speech_modulation_psd(
    text: str,
    *,
    max_chars: int = 4200,
    voice: str = "en-gb",
    words_per_minute: int = 160,
) -> dict[str, Any]:
    """Synthesize real 22,050 Hz PCM speech audio via espeak-ng and measure cortical envelope PSD (Hz).

    Implements the acoustic amplitude-envelope modulation spectrum protocol of
    Ding et al. (2016, Nature Neuroscience 19:158-164) and Varnet et al. (2017,
    Science Advances 3:e1700075):
      1. Render representative opening + golden-section + finale speech excerpts
         to physical 16-bit 22,050 Hz PCM audio.
      2. Band-limit to core vocal energy (100 - 4,000 Hz), extract analytic
         Hilbert amplitude envelope |H{x(t)}|, low-pass filter (< 25 Hz), and
         decimate to 100 Hz envelope sampling rate.
      3. Estimate Welch Power Spectral Density across:
           - Phrasal delta band (0.4 - 1.3 Hz)
           - Stress-foot delta-theta band (1.3 - 3.5 Hz)
           - Syllabic theta band (3.5 - 8.0 Hz)
    """
    clean = re.sub(r"(?m)^#\d+#.*$", "", text or "")
    clean = re.sub(r"[*_`#>\[\]]+", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    if len(clean) > max_chars:
        third = max_chars // 3
        mid = int(len(clean) * 0.618)
        excerpt = (
            clean[:third]
            + " "
            + clean[max(0, mid - third // 2) : min(len(clean), mid + third // 2)]
            + " "
            + clean[-third:]
        )
    else:
        excerpt = clean

    if len(excerpt) < 40:
        return {"synthesized": False}

    wav_bytes = subprocess.check_output(
        ["espeak-ng", "--stdout", "-v", voice, "-s", str(words_per_minute)],
        input=excerpt.encode("utf-8"),
        timeout=20,
    )
    with _stdlib_wave().open(io.BytesIO(wav_bytes), "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        pcm = np.frombuffer(wf.readframes(nframes), dtype=np.int16).astype(np.float64) / 32768.0

    duration_sec = len(pcm) / max(sr, 1)
    if duration_sec < 2.0:
        return {"synthesized": False, "audio_duration_sec": round(duration_sec, 2)}

    # 1. Vocal-band Butterworth filter (100 - 4000 Hz)
    sos_bp = signal.butter(4, [100.0, 4000.0], btype="bandpass", fs=sr, output="sos")
    voiced_band = signal.sosfiltfilt(sos_bp, pcm)

    # 2. Analytic Hilbert amplitude envelope decimated cleanly to 100 Hz
    # Process in 4-second overlap-free blocks or full array (40s * 22050 = 882k samples -> fast in SciPy FFT)
    env_full = np.abs(signal.hilbert(voiced_band))
    sos_lp = signal.butter(4, 24.0, btype="lowpass", fs=sr, output="sos")
    env_lp = signal.sosfiltfilt(sos_lp, env_full)

    target_env_fs = 100.0
    step = max(1, int(round(sr / target_env_fs)))
    env = env_lp[::step]
    env_fs = sr / step
    env = env - np.mean(env)
    env_std = float(np.std(env))
    if env_std > 1e-9:
        env = env / env_std

    nperseg = min(len(env), int(8.0 * env_fs))  # 8-second Welch window -> 0.125 Hz resolution
    freqs, psd = signal.welch(env, fs=env_fs, nperseg=nperseg, noverlap=nperseg // 2)

    def _band_stats(f_lo: float, f_hi: float) -> tuple[float, float]:
        mask = (freqs >= f_lo) & (freqs < f_hi)
        if not np.any(mask):
            return 0.0, 0.5 * (f_lo + f_hi)
        sub_f = freqs[mask]
        sub_p = psd[mask]
        pwr = float(np.trapezoid(sub_p, sub_f))
        pk_hz = float(sub_f[int(np.argmax(sub_p))])
        return pwr, pk_hz

    total_mod_mask = (freqs >= 0.3) & (freqs <= 12.0)
    total_mod_pwr = max(float(np.trapezoid(psd[total_mod_mask], freqs[total_mod_mask])), 1e-9)

    phrase_pwr, phrase_peak_hz = _band_stats(0.4, 1.3)
    foot_pwr, foot_peak_hz = _band_stats(1.3, 3.5)
    syll_pwr, syll_peak_hz = _band_stats(3.5, 8.0)

    # Acoustic spectral centroid (Hz) of the synthesized waveform
    f_aud, p_aud = signal.welch(pcm, fs=sr, nperseg=2048)
    aud_mask = (f_aud >= 80.0) & (f_aud <= 5000.0)
    spec_centroid_hz = float(
        np.sum(f_aud[aud_mask] * p_aud[aud_mask]) / max(float(np.sum(p_aud[aud_mask])), 1e-12)
    )

    # 3. Direct Waveform LPC Vocal-Tract Poles (F1, F2, F3 Hz) + Boersma F0 & HNR (dB)
    lpc_f0 = extract_waveform_lpc_formants_and_f0(pcm, sr)

    return {
        "synthesized": True,
        "voice": voice,
        "sample_rate_hz": sr,
        "audio_duration_sec": round(duration_sec, 2),
        "acoustic_spectral_centroid_hz": round(spec_centroid_hz, 1),
        "phrasal_delta_peak_hz": round(phrase_peak_hz, 3),
        "phrasal_delta_power_share": round(phrase_pwr / total_mod_pwr, 4),
        "foot_delta_theta_peak_hz": round(foot_peak_hz, 3),
        "foot_delta_theta_power_share": round(foot_pwr / total_mod_pwr, 4),
        "syllabic_theta_peak_hz": round(syll_peak_hz, 3),
        "syllabic_theta_power_share": round(syll_pwr / total_mod_pwr, 4),
        "hierarchical_phrase_to_syllable_ratio": round((phrase_pwr + foot_pwr) / max(syll_pwr, 1e-9), 4),
        "waveform_lpc_and_glottal_f0": lpc_f0,
    }


def extract_waveform_lpc_formants_and_f0(
    pcm: np.ndarray,
    sr: int,
    *,
    max_voiced_frames: int = 260,
) -> dict[str, float]:
    """Directly measure vocal-tract LPC formant poles (F1..F3 Hz), pitch F0 (Hz), and HNR (dB) from PCM audio.

    Implements:
      - Markel & Gray (1976) / Praat 12th-order all-pole Linear Predictive Coding
        on pre-emphasized (1 - 0.97 z^-1) 11,025 Hz voiced vowel-nucleus frames,
        solving Yule-Walker Toeplitz equations and extracting upper-half-plane roots.
      - Boersma (1993, IFA Proc. 17:97-110) window-normalized autocorrelation for
        unbiased fundamental pitch F0(t) (Hz), semitone intonation dynamic range,
        and Harmonic-to-Noise Ratio (HNR in dB).
    """
    if pcm.size < sr:
        return {}

    # Anti-alias low-pass at 5,000 Hz & decimate 22,050 -> 11,025 Hz (5.5 kHz Nyquist -> p=12 LPC order)
    sos_aa = signal.butter(4, min(5000.0, 0.45 * sr), btype="lowpass", fs=sr, output="sos")
    dec = max(1, int(round(sr / 11025.0)))
    x11 = signal.sosfiltfilt(sos_aa, pcm)[::dec]
    fs_lpc = sr / dec

    frame_len = int(0.025 * fs_lpc)  # 25 ms frame
    hop_len = int(0.015 * fs_lpc)    # 15 ms hop
    if frame_len < 64 or x11.size < frame_len * 4:
        return {}

    # Candidate frames -> filter to voiced vowel nuclei (high RMS energy, low zero-crossing rate)
    n_frames = (x11.size - frame_len) // hop_len
    step_f = max(1, n_frames // (max_voiced_frames * 3))
    idxs = list(range(0, n_frames, step_f))
    rms_list: list[float] = []
    zcr_list: list[float] = []
    raw_frames: list[np.ndarray] = []
    for fi in idxs:
        fr = x11[fi * hop_len : fi * hop_len + frame_len]
        rms = float(np.sqrt(np.mean(fr * fr)))
        zcr = float(np.mean(np.abs(np.diff(np.signbit(fr)))))
        rms_list.append(rms)
        zcr_list.append(zcr)
        raw_frames.append(fr)

    if not rms_list:
        return {}
    rms_thresh = float(np.percentile(rms_list, 55))
    win = np.hamming(frame_len)
    # Window autocorrelation for Boersma (1993) unbiased normalization
    r_win_full = np.correlate(win, win, mode="full")[frame_len - 1 :]
    r_win_full = np.maximum(r_win_full / max(float(r_win_full[0]), 1e-12), 1e-6)

    lag_min = max(2, int(fs_lpc / 320.0))  # 320 Hz ceiling
    lag_max = min(frame_len - 4, int(fs_lpc / 75.0))  # 75 Hz floor
    lpc_order = 12

    f1_tracks: list[float] = []
    f2_tracks: list[float] = []
    f3_tracks: list[float] = []
    bark_pts: list[tuple[float, float]] = []
    f0_tracks: list[float] = []
    hnr_tracks: list[float] = []

    for fr, rms, zcr in zip(raw_frames, rms_list, zcr_list):
        if rms < rms_thresh or rms < 1e-4 or zcr > 0.22:
            continue
        if len(f1_tracks) >= max_voiced_frames:
            break

        # A. Boersma (1993) pitch F0 & HNR on un-preemphasized windowed frame
        xw = (fr - np.mean(fr)) * win
        rx = np.correlate(xw, xw, mode="full")[frame_len - 1 :]
        if rx[0] <= 1e-12 or lag_max <= lag_min:
            continue
        rx_norm = (rx / rx[0]) / r_win_full
        seg = rx_norm[lag_min : lag_max + 1]
        best_rel = int(np.argmax(seg))
        r_peak = float(np.clip(seg[best_rel], 0.01, 0.999))
        if r_peak >= 0.45:
            tau = lag_min + best_rel
            f0_tracks.append(fs_lpc / tau)
            hnr_tracks.append(10.0 * math.log10(r_peak / max(1.0 - r_peak, 1e-4)))

        # B. 12th-order LPC vocal-tract poles on pre-emphasized frame
        pre = np.append(fr[0], fr[1:] - 0.97 * fr[:-1]) * win
        r_lpc = np.correlate(pre, pre, mode="full")[frame_len - 1 : frame_len + lpc_order]
        if r_lpc.size < lpc_order + 1 or r_lpc[0] <= 1e-12:
            continue
        try:
            a_coeff = linalg.solve_toeplitz((r_lpc[:lpc_order], r_lpc[:lpc_order]), -r_lpc[1 : lpc_order + 1])
            poly = np.concatenate(([1.0], a_coeff))
            roots = np.roots(poly)
            pos_roots = roots[np.imag(roots) > 0.001]
            angs = np.arctan2(np.imag(pos_roots), np.real(pos_roots))
            freqs_pole = angs * (fs_lpc / (2.0 * math.pi))
            bws_pole = -(fs_lpc / math.pi) * np.log(np.maximum(np.abs(pos_roots), 1e-6))

            cand = sorted(
                float(fp)
                for fp, bw in zip(freqs_pole, bws_pole)
                if 180.0 <= fp <= 4200.0 and 0.0 < bw <= 520.0
            )
            if len(cand) >= 3:
                f1_tracks.append(cand[0])
                f2_tracks.append(cand[1])
                f3_tracks.append(cand[2])
                bark_pts.append((hz_to_bark(cand[0]), hz_to_bark(cand[1])))
        except Exception:  # noqa: BLE001
            continue

    if len(f1_tracks) < 6:
        return {"voiced_frames_measured": len(f1_tracks)}

    z1_mu = statistics.mean(p[0] for p in bark_pts)
    z2_mu = statistics.mean(p[1] for p in bark_pts)
    lpc_bark_disp = statistics.mean(math.hypot(p[0] - z1_mu, p[1] - z2_mu) for p in bark_pts)
    f2_dyn_std = statistics.pstdev(f2_tracks) if len(f2_tracks) > 1 else 0.0

    f0_mean = statistics.mean(f0_tracks) if f0_tracks else 0.0
    f0_semitones = [12.0 * math.log2(f / 100.0) for f in f0_tracks if f > 20.0]
    f0_st_std = statistics.pstdev(f0_semitones) if len(f0_semitones) > 2 else 0.0
    hnr_mean = statistics.mean(hnr_tracks) if hnr_tracks else 0.0

    return {
        "voiced_frames_measured": len(f1_tracks),
        "lpc_f1_mean_hz": round(statistics.mean(f1_tracks), 1),
        "lpc_f2_mean_hz": round(statistics.mean(f2_tracks), 1),
        "lpc_f3_mean_hz": round(statistics.mean(f3_tracks), 1),
        "lpc_f2_coarticulation_std_hz": round(f2_dyn_std, 1),
        "lpc_dynamic_bark_dispersion": round(lpc_bark_disp, 4),
        "glottal_f0_mean_hz": round(f0_mean, 2),
        "glottal_f0_intonation_semitones_std": round(f0_st_std, 3),
        "harmonic_to_noise_ratio_db": round(hnr_mean, 2),
    }


def evaluate_cross_dialect_voice_invariance(
    text: str,
    *,
    voices: tuple[str, ...] = ("en-gb-scotland", "en-gb-x-gbclan", "en-gb-x-rp", "en-us"),
    max_chars: int = 2800,
) -> dict[str, Any]:
    """Verify cortical speech modulation hierarchy across 4 regional English dialects/voices."""
    per_voice: dict[str, Any] = {}
    ps_ratios: list[float] = []
    for v in voices:
        res = synthesize_and_measure_speech_modulation_psd(text, max_chars=max_chars, voice=v)
        if res.get("synthesized"):
            ps = float(res["hierarchical_phrase_to_syllable_ratio"])
            ps_ratios.append(ps)
            per_voice[v] = {
                "phrase_to_syllable_ratio": ps,
                "phrasal_delta_share": res["phrasal_delta_power_share"],
                "syllabic_theta_peak_hz": res["syllabic_theta_peak_hz"],
                "lpc_f1_hz": res["waveform_lpc_and_glottal_f0"].get("lpc_f1_mean_hz"),
                "lpc_f2_hz": res["waveform_lpc_and_glottal_f0"].get("lpc_f2_mean_hz"),
                "hnr_db": res["waveform_lpc_and_glottal_f0"].get("harmonic_to_noise_ratio_db"),
            }
    mu = statistics.mean(ps_ratios) if ps_ratios else 0.0
    sd = statistics.pstdev(ps_ratios) if len(ps_ratios) > 1 else 0.0
    return {
        "voices_tested": list(per_voice.keys()),
        "mean_phrase_to_syllable_ratio": round(mu, 4),
        "cross_dialect_std": round(sd, 4),
        "cross_dialect_cv": round(sd / max(mu, 1e-6), 4),
        "all_voices_pass_0_65_floor": all(r >= 0.65 for r in ps_ratios) and bool(ps_ratios),
        "per_voice": per_voice,
    }


def sentence_spoken_durations_ms(sentences: list[str]) -> list[float]:
    """Compute real spoken acoustic duration (ms) for each sentence from its phonological syllables."""
    if not sentences:
        return []
    # Prime OOV dictionary once across all sentences
    all_words = {
        m.group(0).lower().strip("'")
        for s in sentences
        for m in re.finditer(r"[A-Za-z][A-Za-z']*", s)
    }
    _prime_oov_words_with_espeak(all_words)

    durations: list[float] = []
    for s in sentences:
        toks = _WORD_TOKEN_RE.findall(s)
        total_ms = 0.0
        n_t = len(toks)
        for i, tok in enumerate(toks):
            if not _ALPHA_WORD_RE.match(tok):
                if tok in _CLAUSE_PUNCT:
                    total_ms += 180.0  # Physical intra-sentence breath/pause (Goldman-Eisler 1968)
                continue
            nxt = toks[i + 1] if i + 1 < n_t else ""
            phones = word_to_phonemes(tok)
            if not phones:
                continue
            units = _syllabify_word_phonemes(
                phones,
                clause_break=nxt in _CLAUSE_PUNCT,
                sent_break=nxt in _FINAL_PUNCT or i == n_t - 1,
            )
            total_ms += sum(u.duration_ms for u in units)
        if 80.0 <= total_ms <= 45000.0:
            durations.append(round(total_ms, 1))
    return durations


def dfa_hurst_on_spoken_durations(
    durations_ms: list[float],
    *,
    n_surrogates: int = 200,
    seed: int = 20261227,
    min_hurst: float = 0.55,
) -> dict[str, Any]:
    """Run Peng-1994 / Drożdż-2016 DFA-1 Hurst analysis on spoken sentence durations (ms)."""
    arr = np.asarray(durations_ms, dtype=float)
    if arr.size < 64 or float(np.std(arr)) < 1e-9:
        return {
            "hurst_H": 0.5,
            "pink_noise_beta": 0.0,
            "null_mean_H": 0.5,
            "null_std_H": 0.0,
            "z_score": 0.0,
            "p_value": 1.0,
            "passes_fractal_null": False,
        }

    def _dfa1(x: np.ndarray) -> float:
        n = x.size
        y = np.cumsum(x - np.mean(x))
        scales = np.unique(np.geomspace(8, max(16, n // 4), num=14).astype(int))
        scales = scales[scales >= 6]
        flucts: list[float] = []
        vscales: list[float] = []
        for s in scales:
            n_seg = n // int(s)
            if n_seg < 2:
                continue
            segs = np.vstack([
                y[: n_seg * s].reshape(n_seg, s),
                y[n - n_seg * s :].reshape(n_seg, s),
            ])
            t = np.arange(s, dtype=float)
            tm = t.mean()
            tv = np.sum((t - tm) ** 2)
            sm = segs.mean(axis=1, keepdims=True)
            slopes = ((segs - sm) @ (t - tm)) / max(tv, 1e-12)
            trends = sm + slopes[:, None] * (t[None, :] - tm)
            rms = float(np.sqrt(np.mean((segs - trends) ** 2)))
            if rms > 1e-12:
                vscales.append(float(s))
                flucts.append(rms)
        if len(vscales) < 4:
            return 0.5
        slope, _ = np.polyfit(np.log(vscales), np.log(flucts), 1)
        return float(np.clip(slope, 0.05, 1.45))

    h_emp = _dfa1(arr)
    rng = np.random.default_rng(seed)
    null_hs = np.array([_dfa1(rng.permutation(arr)) for _ in range(n_surrogates)], dtype=float)
    mu = float(np.mean(null_hs))
    sd = max(float(np.std(null_hs)), 1e-6)
    z = (h_emp - mu) / sd
    p_val = float((1 + np.sum(null_hs >= h_emp)) / (n_surrogates + 1))
    return {
        "hurst_H": round(h_emp, 4),
        "pink_noise_beta": round(2.0 * h_emp - 1.0, 4),
        "null_mean_H": round(mu, 4),
        "null_std_H": round(sd, 4),
        "z_score": round(z, 2),
        "p_value": round(p_val, 4),
        "passes_fractal_null": bool(h_emp >= min_hurst and p_val <= 0.05),
    }


def evaluate_real_linguistic_substrate(
    text: str,
    *,
    synthesize_audio: bool = True,
    n_dfa_surrogates: int = 200,
) -> dict[str, Any]:
    """Full laboratory-grade acoustic, prosodic, and fractal speech evaluation of a text."""
    raw = text or ""
    n = len(raw)
    # Representative 66k-char 3-slice window for dense phonetic/prosodic transcription
    if n > 66000:
        mid = int(n * 0.618)
        phon_sample = (
            raw[:22000]
            + "\n"
            + raw[max(0, mid - 11000) : min(n, mid + 11000)]
            + "\n"
            + raw[-22000:]
        )
    else:
        phon_sample = raw

    syllables, bare_phonemes, cmu_cov = transcribe_text_prosody(phon_sample)
    prosody = compute_prosodic_npvi_and_rhythm(syllables)
    formants = compute_vocal_tract_formant_harmonics(syllables, bare_phonemes)

    sents_all = _SENT_RE.findall(raw)
    if len(sents_all) > 4500:
        m_s = len(sents_all) // 2
        sents_eval = sents_all[:1500] + sents_all[m_s - 750 : m_s + 750] + sents_all[-1500:]
    else:
        sents_eval = sents_all

    durations_ms = sentence_spoken_durations_ms(sents_eval)
    dur_cv = (
        round(statistics.pstdev(durations_ms) / max(statistics.mean(durations_ms), 1e-6), 4)
        if len(durations_ms) > 4
        else 0.0
    )
    dfa_spoken = dfa_hurst_on_spoken_durations(durations_ms, n_surrogates=n_dfa_surrogates)
    audio_psd = synthesize_and_measure_speech_modulation_psd(raw) if synthesize_audio else {"synthesized": False}

    return {
        "substrate_kind": "REAL_ACOUSTIC_PHONETIC_AND_CORTICAL_PROSODY",
        "fabricated_letter_sum_hz": False,
        "cmudict_direct_coverage": cmu_cov,
        "syllables_analyzed": len(syllables),
        "phonemes_analyzed": len(bare_phonemes),
        "vocal_tract_formants": formants,
        "metrical_prosody": prosody,
        "spoken_sentence_duration_cv": dur_cv,
        "spoken_duration_dfa_fractal": dfa_spoken,
        "synthesized_pcm_speech_modulation": audio_psd,
    }


def measure_wav_acoustic_physics(
    wav_path: Path | str,
    *,
    engine_label: str = "",
) -> dict[str, Any]:
    """Measure real vocal-tract LPC formants, Boersma F0/HNR, and cortical PSD on any WAV file.

    Uses ``soundfile`` (with ``_stdlib_wave()`` fallback, never bare ``import wave``).
    For clips shorter than 4 s, ``pcm`` is tiled ONLY for the Welch modulation PSD
    window; ``extract_waveform_lpc_formants_and_f0`` and ``audio_duration_sec``
    are always measured on the exact original unrepeated waveform.
    """
    p = Path(wav_path)
    if not p.is_file():
        return {"measured": False, "wav_path": str(p), "error": "file_not_found"}

    try:
        import soundfile as sf

        data, sr = sf.read(str(p), dtype="float64", always_2d=False)
        pcm = np.asarray(data, dtype=np.float64)
        if pcm.ndim > 1:
            pcm = pcm.mean(axis=1)
        sr_int = int(sr)
    except Exception:
        with _stdlib_wave().open(str(p), "rb") as wf:
            sr_int = int(wf.getframerate())
            ch = int(wf.getnchannels())
            nframes = int(wf.getnframes())
            raw = np.frombuffer(wf.readframes(nframes), dtype=np.int16).astype(np.float64) / 32768.0
            pcm = raw.reshape(-1, ch).mean(axis=1) if ch > 1 else raw

    if pcm.size == 0 or sr_int <= 0:
        return {"measured": False, "wav_path": str(p), "error": "empty_waveform"}

    duration_sec = float(pcm.size) / float(sr_int)
    rms_energy = float(np.sqrt(np.mean(pcm * pcm)))

    # 1. Exact unrepeated waveform LPC formants (F1/F2/F3 Hz) + Boersma F0 & HNR (dB)
    lpc_f0 = extract_waveform_lpc_formants_and_f0(pcm, sr_int)

    # 2. Acoustic spectral centroid (Hz) on original waveform
    nper_aud = min(2048, pcm.size)
    f_aud, p_aud = signal.welch(pcm, fs=sr_int, nperseg=nper_aud)
    aud_mask = (f_aud >= 80.0) & (f_aud <= min(5000.0, 0.48 * sr_int))
    spec_centroid_hz = float(
        np.sum(f_aud[aud_mask] * p_aud[aud_mask]) / max(float(np.sum(p_aud[aud_mask])), 1e-12)
    )

    # 3. Cortical envelope modulation PSD (tile short clips ONLY for Welch frequency resolution)
    min_psd_samples = int(4.0 * sr_int)
    pcm_psd = pcm if pcm.size >= min_psd_samples else np.tile(pcm, int(math.ceil(min_psd_samples / pcm.size)))
    sos_bp = signal.butter(4, [100.0, min(4000.0, 0.45 * sr_int)], btype="bandpass", fs=sr_int, output="sos")
    voiced_band = signal.sosfiltfilt(sos_bp, pcm_psd)
    env_full = np.abs(signal.hilbert(voiced_band))
    sos_lp = signal.butter(4, 24.0, btype="lowpass", fs=sr_int, output="sos")
    env_lp = signal.sosfiltfilt(sos_lp, env_full)

    target_env_fs = 100.0
    step = max(1, int(round(sr_int / target_env_fs)))
    env = env_lp[::step]
    env_fs = sr_int / step
    env = env - np.mean(env)
    env_std = float(np.std(env))
    if env_std > 1e-9:
        env = env / env_std

    nperseg = min(len(env), int(8.0 * env_fs))
    freqs, psd = signal.welch(env, fs=env_fs, nperseg=nperseg, noverlap=nperseg // 2)

    def _band_stats(f_lo: float, f_hi: float) -> tuple[float, float]:
        mask = (freqs >= f_lo) & (freqs < f_hi)
        if not np.any(mask):
            return 0.0, 0.5 * (f_lo + f_hi)
        sub_f = freqs[mask]
        sub_p = psd[mask]
        pwr = float(np.trapezoid(sub_p, sub_f))
        pk_hz = float(sub_f[int(np.argmax(sub_p))])
        return pwr, pk_hz

    total_mod_mask = (freqs >= 0.3) & (freqs <= 12.0)
    total_mod_pwr = max(float(np.trapezoid(psd[total_mod_mask], freqs[total_mod_mask])), 1e-9)
    phrase_pwr, phrase_peak_hz = _band_stats(0.4, 1.3)
    foot_pwr, foot_peak_hz = _band_stats(1.3, 3.5)
    syll_pwr, syll_peak_hz = _band_stats(3.5, 8.0)

    return {
        "measured": True,
        "wav_path": str(p),
        "engine": engine_label,
        "sample_rate_hz": sr_int,
        "audio_duration_sec": round(duration_sec, 3),
        "rms_energy": round(rms_energy, 5),
        "acoustic_spectral_centroid_hz": round(spec_centroid_hz, 1),
        "phrasal_delta_peak_hz": round(phrase_peak_hz, 3),
        "phrasal_delta_power_share": round(phrase_pwr / total_mod_pwr, 4),
        "foot_delta_theta_peak_hz": round(foot_peak_hz, 3),
        "foot_delta_theta_power_share": round(foot_pwr / total_mod_pwr, 4),
        "syllabic_theta_peak_hz": round(syll_peak_hz, 3),
        "syllabic_theta_power_share": round(syll_pwr / total_mod_pwr, 4),
        "hierarchical_phrase_to_syllable_ratio": round((phrase_pwr + foot_pwr) / max(syll_pwr, 1e-9), 4),
        "waveform_lpc_and_glottal_f0": lpc_f0,
    }

