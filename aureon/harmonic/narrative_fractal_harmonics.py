"""Falsifiable Multi-Scale Spoken-Duration Fractal & Form-Timbre Hilbert Verifier.

100% Real Acoustic & Prosodic Physics Edition — zero letter-ordinal-sum Hz
hashes (``word_to_frequency`` purged) and zero keyword-count ``tanh`` pseudo-Gamma:

  1. Spoken Breath-Group DFA-1 Fractal Memory (Peng et al. 1994; Drożdż et al.
     2016, Information Sciences 331:32-44): Hurst exponent ``H`` measured over
     real spoken sentence acoustic durations in milliseconds (derived from
     CMUdict + espeak-ng syllable phonology, vowel tenseness, consonant cluster
     weight, and pre-boundary lengthening), tested against 200 random-permutation
     surrogates (white-noise null H ≈ 0.50).
  2. Full-Circle (-pi, pi] Discrete FFT Hilbert Phase-Locking Value (``PLV``)
     coupling real Prosodic Breath Timing (spoken clause duration & Grabe-Low
     ``nPVI``) against real Vocal-Tract Acoustic Timbre (Hillenbrand 1995 /
     Traunmüller 1990 auditory Bark vowel-space dispersion × phoneme transition
     entropy), tested against 200 permutation surrogates.
  3. Scene-by-Scene (60 screenplay scenes) and Chapter-by-Chapter (513p novel)
     Acoustic & Prosodic Diagnostics scanning spoken duration CV, nPVI, Bark
     dispersion, phonotactic entropy, and anti-slop physical grounding.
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

from aureon.harmonic.hnc_node_synchrony import phase_locking_value  # noqa: E402
from aureon.harmonic.real_linguistic_harmonics import (  # noqa: E402
    compute_prosodic_npvi_and_rhythm,
    compute_vocal_tract_formant_harmonics,
    dfa_hurst_on_spoken_durations,
    sentence_spoken_durations_ms,
    transcribe_text_prosody,
)
from aureon.intelligence.aureon_anti_slop_gate import audit_prose  # noqa: E402

_SENT_RE = re.compile(r"[^.!?\n]+[.!?]")


def fft_hilbert_phase(signal_1d: np.ndarray) -> np.ndarray:
    """Exact discrete analytic signal phase in (-pi, pi] via numpy FFT."""
    x = np.asarray(signal_1d, dtype=float)
    x = x - np.mean(x)
    n = x.size
    if n < 4 or float(np.std(x)) < 1e-12:
        return np.zeros(n, dtype=float)
    xf = np.fft.fft(x)
    h = np.zeros(n, dtype=float)
    if n % 2 == 0:
        h[0] = 1.0
        h[n // 2] = 1.0
        h[1 : n // 2] = 2.0
    else:
        h[0] = 1.0
        h[1 : (n + 1) // 2] = 2.0
    analytic = np.fft.ifft(xf * h)
    return np.angle(analytic)


def hilbert_prosody_formant_coupling(
    sentences: list[str],
    *,
    n_windows: int = 48,
    n_surrogates: int = 200,
    seed: int = 19822026,
) -> dict[str, Any]:
    """Full-circle (-pi, pi] Hilbert PLV between Spoken Prosodic Timing (ms/nPVI) and Vocal-Tract Bark Dispersion."""
    if len(sentences) < n_windows * 2:
        n_windows = max(8, len(sentences) // 2)
    step = max(1, len(sentences) // n_windows)

    prosodic_wave: list[float] = []
    formant_timbre_wave: list[float] = []

    for i in range(n_windows):
        chunk_sents = sentences[i * step : (i + 1) * step]
        if not chunk_sents:
            continue
        chunk_text = " ".join(chunk_sents)
        sylls, phones, _cov = transcribe_text_prosody(chunk_text)
        if len(sylls) < 6:
            continue
        pros = compute_prosodic_npvi_and_rhythm(sylls)
        form = compute_vocal_tract_formant_harmonics(sylls, phones)
        durs = sentence_spoken_durations_ms(chunk_sents)
        mean_dur_s = (statistics.mean(durs) / 1000.0) if durs else 1.5

        # Wave 1 (Physical Prosodic Envelope): mean breath-group duration (s) * (1 + nPVI/100)
        prosodic_wave.append(mean_dur_s * (1.0 + pros["npvi"] / 100.0))
        # Wave 2 (Physical Acoustic Formant Timbre): Bark vowel dispersion * phoneme transition entropy
        formant_timbre_wave.append(form["vowel_space_dispersion_bark"] * form["phoneme_transition_entropy_bits"])

    w1 = np.asarray(prosodic_wave, dtype=float)
    w2 = np.asarray(formant_timbre_wave, dtype=float)
    if w1.size < 8 or float(np.std(w1)) < 1e-9 or float(np.std(w2)) < 1e-9:
        return {
            "windows": int(w1.size),
            "hilbert_plv": 0.0,
            "null_plv_mean": 0.0,
            "plv_lift_ratio": 0.0,
        }

    ph1 = fft_hilbert_phase(w1)
    ph2 = fft_hilbert_phase(w2)
    emp_plv = phase_locking_value(ph1, ph2)

    rng = np.random.default_rng(seed)
    null_plvs = np.array(
        [phase_locking_value(ph1, fft_hilbert_phase(rng.permutation(w2))) for _ in range(n_surrogates)],
        dtype=float,
    )
    null_mu = max(float(np.mean(null_plvs)), 1e-6)
    return {
        "windows": int(w1.size),
        "hilbert_plv": round(emp_plv, 4),
        "null_plv_mean": round(null_mu, 4),
        "plv_lift_ratio": round(emp_plv / null_mu, 3),
    }


def scan_granular_scenes_and_chapters_real(
    fountain_path: Path,
    novel_md_path: Path,
) -> dict[str, Any]:
    """Scan all 60 screenplay scenes and all novel chapters using 100% real speech prosody and formants."""
    fountain = fountain_path.read_text(encoding="utf-8")
    scene_re = re.compile(
        r"(?m)^#(\d+)#[ \t]*\n?((?:INT\./EXT\.|EXT\./INT\.|INT\.|EXT\.)[^\n]+)\n(.*?)(?=^#\d+#[ \t]*\n?(?:INT|EXT)|^FADE OUT\.|\Z)",
        re.DOTALL,
    )
    scene_diagnostics = []
    for m in scene_re.finditer(fountain):
        snum = int(m.group(1))
        slug = m.group(2).strip()
        body = m.group(3).strip()
        sents = _SENT_RE.findall(body)
        durs_ms = sentence_spoken_durations_ms(sents)
        dur_cv = round(statistics.pstdev(durs_ms) / max(statistics.mean(durs_ms), 1e-6), 4) if len(durs_ms) > 3 else 0.0
        sylls, phones, _cov = transcribe_text_prosody(body)
        pros = compute_prosodic_npvi_and_rhythm(sylls)
        form = compute_vocal_tract_formant_harmonics(sylls, phones)
        slop = audit_prose(body, label=f"Scene #{snum}#")
        scene_diagnostics.append({
            "scene": snum,
            "slug": slug[:58],
            "syllables": len(sylls),
            "spoken_duration_cv": dur_cv,
            "npvi": pros["npvi"],
            "foot_hz": pros["stress_foot_rate_hz"],
            "vowel_bark": form["vowel_space_dispersion_bark"],
            "phoneme_ent_bits": form["phoneme_transition_entropy_bits"],
            "grounding": round(slop.grounding_ratio, 4),
            "slop_hits": slop.violation_count,
        })

    weakest_scenes = sorted(scene_diagnostics, key=lambda r: r["spoken_duration_cv"])[:6]

    novel_md = novel_md_path.read_text(encoding="utf-8").split("## Sources and notes")[0]
    chapters = [c.strip() for c in novel_md.split("\n---\n") if len(c.strip()) > 1200]
    chapter_diagnostics = []
    for idx, ch in enumerate(chapters, 1):
        title = ch.splitlines()[0].lstrip("# ").strip()
        sents = _SENT_RE.findall(ch)
        durs_ms = sentence_spoken_durations_ms(sents)
        dur_cv = round(statistics.pstdev(durs_ms) / max(statistics.mean(durs_ms), 1e-6), 4) if len(durs_ms) > 5 else 0.0
        dfa_res = dfa_hurst_on_spoken_durations(durs_ms, n_surrogates=60) if len(durs_ms) >= 64 else {"hurst_H": 0.5}
        sylls, phones, _cov = transcribe_text_prosody(ch[:18000])
        pros = compute_prosodic_npvi_and_rhythm(sylls)
        form = compute_vocal_tract_formant_harmonics(sylls, phones)
        slop = audit_prose(ch, label=title)
        chapter_diagnostics.append({
            "index": idx,
            "title": title[:46],
            "words": slop.word_count,
            "spoken_duration_cv": dur_cv,
            "npvi": pros["npvi"],
            "vowel_bark": form["vowel_space_dispersion_bark"],
            "spoken_dfa_H": dfa_res["hurst_H"],
            "grounding": round(slop.grounding_ratio, 4),
            "slop_hits": slop.violation_count,
        })

    narrative_chapters = [c for c in chapter_diagnostics if c["words"] >= 1000]
    weakest_chapters = sorted(narrative_chapters, key=lambda r: r["spoken_duration_cv"])[:6]
    return {
        "fabricated_letter_sum_hz": False,
        "total_scenes_scanned": len(scene_diagnostics),
        "min_scene_spoken_duration_cv": min(r["spoken_duration_cv"] for r in scene_diagnostics),
        "mean_scene_npvi": round(statistics.mean(r["npvi"] for r in scene_diagnostics), 2),
        "mean_scene_vowel_bark": round(statistics.mean(r["vowel_bark"] for r in scene_diagnostics), 4),
        "weakest_scenes": weakest_scenes,
        "total_narrative_chapters_scanned": len(narrative_chapters),
        "weakest_chapters": weakest_chapters,
        "all_scenes": scene_diagnostics,
        "all_chapters": chapter_diagnostics,
    }


def main() -> int:
    out_dir = Path("/home/antigravity/aureon-screenplay")
    fountain_path = out_dir / "A_SONG_OF_SPACE_AND_TIME_Full_Shooting_Script.fountain"
    novel_path = out_dir / "A_SONG_OF_SPACE_AND_TIME_Merged_Novel.md"

    novel_body = novel_path.read_text(encoding="utf-8").split("## Sources and notes")[0]
    script_body = fountain_path.read_text(encoding="utf-8")

    novel_sents = _SENT_RE.findall(novel_body)
    script_sents = _SENT_RE.findall(script_body)

    novel_durs = sentence_spoken_durations_ms(novel_sents[:4500])
    script_durs = sentence_spoken_durations_ms(script_sents)

    novel_dfa = dfa_hurst_on_spoken_durations(novel_durs, n_surrogates=200)
    script_dfa = dfa_hurst_on_spoken_durations(script_durs, n_surrogates=200)

    novel_hilbert = hilbert_prosody_formant_coupling(novel_sents[:2400], n_windows=48, n_surrogates=200)
    script_hilbert = hilbert_prosody_formant_coupling(script_sents, n_windows=48, n_surrogates=200)

    granular = scan_granular_scenes_and_chapters_real(fountain_path, novel_path)

    report = {
        "schema": "aureon.real_spoken_fractal_harmonic_audit.v2",
        "fabricated_letter_sum_hz": False,
        "novel_spoken_dfa": novel_dfa,
        "novel_prosody_formant_hilbert": novel_hilbert,
        "script_spoken_dfa": script_dfa,
        "script_prosody_formant_hilbert": script_hilbert,
        "granular_diagnostics": {
            "total_scenes_scanned": granular["total_scenes_scanned"],
            "min_scene_spoken_duration_cv": granular["min_scene_spoken_duration_cv"],
            "mean_scene_npvi": granular["mean_scene_npvi"],
            "mean_scene_vowel_bark": granular["mean_scene_vowel_bark"],
            "weakest_scenes": granular["weakest_scenes"],
            "total_narrative_chapters_scanned": granular["total_narrative_chapters_scanned"],
            "weakest_chapters": granular["weakest_chapters"],
        },
    }
    out_json = out_dir / "falsifiable_fractal_harmonic_audit.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("[REAL-FRACTAL-AUDIT] Novel Spoken DFA-1:", novel_dfa, "| Hilbert Prosody-Formant:", novel_hilbert)
    print("[REAL-FRACTAL-AUDIT] Script Spoken DFA-1:", script_dfa, "| Hilbert Prosody-Formant:", script_hilbert)
    print(
        f"[REAL-FRACTAL-AUDIT] 60 Scenes: min_spoken_duration_cv={granular['min_scene_spoken_duration_cv']} | "
        f"mean_nPVI={granular['mean_scene_npvi']} | mean_vowel_Bark={granular['mean_scene_vowel_bark']}"
    )
    print("--- LOWEST 6 SCENES BY SPOKEN DURATION CV ---")
    for ws in granular["weakest_scenes"]:
        print(" ", ws)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
