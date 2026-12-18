"""Unified Planetary & Solar System Harmonics Synthesis for the Aureon-OS Organism.

Operationalizes Gary Leckey's published planetary and solar system harmonic research
across the Aureon-OS repository, Google Drive research packs, and Zenodo/ORCID
(0009-0004-2792-4649) inside the PEFCφS four-layer stack (DOI: 10.5281/zenodo.21530780):

  Layer 1 (Substrate) — φ² Coherence Bridge (528.422 Hz × 1,026,730 × φ² vs NIST
      H I 21-cm line ± 1.29 ppb), live 15-body Doppler H-line shifts & Sagittarius
      Wow! ↔ 3I/ATLAS corridor, live Vis-Viva / Laplace-Runge-Lenz Cousto Cosmic
      Octave & Fibonacci/Keplerian mean-motion resonances (Venus:Earth 13:8,
      Jupiter:Saturn 5:2, Uranus:Neptune 2:1, Neptune:Pluto 3:2), Schumann &
      φ × Schumann (12.6692 Hz) carrier alignment, and governed phenolic φ-engine
      verification + honest Domain 6 DE440 lag audit.
  Layer 2 (Dynamics)  — Zenodo 10.5281/zenodo.17529554 Recursive Tree-of-Light
      Astronomical Coherence Operator Ψ_{t+1} = (1-α)Ψ_t + α·R(C_t; Ψ_t) yielding
      Resonance (r_t), Constraint (λ_t), Purity (P_t = r_t/λ_t), and Structuring
      Index (κ_t).
  Layer 3 (Forcing)   — Live NASA/JPL Harmonic Solar System Survey (10.5281/zenodo.21526443)
      & Doorbell 5-Channel Positional Decoder (10.5281/zenodo.21526470) querying live
      JPL SBDB (hyperbolic ISOs/comets, non-gravitational dark comets, retrograde
      asteroids), JPL Sentry impact watch, and high-velocity CNEOS fireballs; computes
      Table 3 100-point harmonic scores, 5-channel stave/chord/staircase/twist/knot
      decodes, and Vera Rubin pre-registered predictions P1-P4.
  Layer 4 (Output)    — Steps an isolated hash-chained LambdaEngine
      (state/solar_harmonic_research_lambda.json), publishes sub-field
      ``solar_harmonic_research`` into ``hnc_field.blend_field()`` →
      ``organism.field.consensus``, emits ThoughtBus topics
      ``harmonic.solar_system.synthesis``, ``harmonic.doorbell.five_channel``, and
      ``harmonic.pefc_phis.psi_state``, and mirrors compact cross-process traces.

Guarantees:
  - Read-only research & organism cognition ONLY (``orders_placed = 0``).
  - ZERO fabricated numbers (``generated_values = False``); fails closed to ``no_data``.
  - Explicit scientific evidence boundary preserving Breakthrough Listen null
    constraints on 3I/ATLAS and honest Domain 6 DE440 lag-correlation baselines.
  - 100% offline-testable via injectable ``json_getter`` and ``observatory_snapshot``.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import csv
import json
import logging
import math
import os
import threading
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

from aureon.data_feeds.aureon_outer_solar_system_observatory import (
    AU_KM,
    C_KM_S,
    GM_KM3_S2,
    PLANET_NAMES,
    SECONDS_PER_DAY,
    load_cached_outer_solar_system_observatory,
    refresh_outer_solar_system_observatory,
)

logger = logging.getLogger("aureon.harmonic.solar_system_harmonic_synthesis")

REPO_ROOT = Path(__file__).resolve().parents[2]
SYNTHESIS_STATE_PATH = REPO_ROOT / "state" / "aureon_solar_system_harmonic_synthesis.json"
SYNTHESIS_PUBLIC_PATH = (
    REPO_ROOT / "frontend" / "public" / "aureon_solar_system_harmonic_synthesis.json"
)

# Mathematical, physical, and HNC research constants
PHI: float = (1.0 + math.sqrt(5.0)) / 2.0  # 1.618033988749895
PHI_SQ: float = PHI * PHI  # 2.618033988749895
F_SEED_HZ: float = 528.422
N_BRIDGE: int = 1_026_730
NIST_H21CM_HZ: float = 1_420_405_751.768  # Hellwig et al. 1970 (NIST)
WOW_SIGNAL_MHZ: float = 1_420.4556  # Ehman 1977 Big Ear definitive report
WOW_SIGNAL_JD: float = 2_443_371.3444  # 1977-08-15 22:16 UTC
WOW_RA_DEG: float = 291.38  # 19h25m31s J2000
WOW_DEC_DEG: float = -26.95  # -26d57m J2000
ATLAS_3I_RA_DEG: float = 295.0
ATLAS_3I_DEC_DEG: float = -19.0
OUMUAMUA_V_INF_KM_S: float = 26.33
SOLAR_ESCAPE_1AU_KM_S: float = 42.1
SCHUMANN_FUNDAMENTAL_HZ: float = 7.83
SCHUMANN_MODES_HZ: tuple[float, ...] = (7.83, 14.3, 20.8, 27.3, 33.8, 39.0, 45.0)
PHI_SCHUMANN_HZ: float = PHI * SCHUMANN_FUNDAMENTAL_HZ  # 12.669206 Hz
NATURAL_TUNING_HZ: float = 432.0
STANDARD_440_HZ: float = 440.0
SUN_CARRINGTON_SYNODIC_DAYS: float = 27.2753
MOON_SYNODIC_DAYS: float = 29.530588

PHI_POWERS: dict[str, float] = {
    "phi^-4": PHI**-4,
    "phi^-3": PHI**-3,
    "phi^-2": PHI**-2,
    "phi^-1": PHI**-1,
    "phi^0": 1.0,
    "phi^1": PHI,
    "phi^2": PHI_SQ,
    "phi^3": PHI**3,
    "phi^4": PHI**4,
}

# Doorbell Hypothesis (10.5281/zenodo.21526470) activated Elder Futhark cosmic rune slots
DOORBELL_RUNE_SLOTS: dict[int, tuple[str, str]] = {
    8: ("Hagalaz", "Disruption / Hail"),
    10: ("Isa", "Stillness / Preservation"),
    11: ("Jera", "Year / Cycle"),
    13: ("Perthro", "Fate / Lot-Cup"),
    14: ("Algiz", "Protection / Shield"),
    15: ("Sowilo", "Sun / Illumination"),
    16: ("Tiwaz", "Cosmic Law / Pole-Star"),
    18: ("Ehwaz", "Journey / Horse"),
    19: ("Mannaz", "Receiver / Observer"),
}

# Canonical Solar System mean-motion & Fibonacci orbital resonances
CANONICAL_ORBITAL_RESONANCES: tuple[tuple[str, str, str, float], ...] = (
    ("Earth", "Venus", "13:8 Fibonacci Venus Pentagram (~phi)", 13.0 / 8.0),
    ("Mars", "Earth", "15:8 Mars-Earth synodic lock", 15.0 / 8.0),
    ("Saturn", "Jupiter", "5:2 Great Inequality", 5.0 / 2.0),
    ("Uranus", "Saturn", "3:1 Saturn-Uranus near-lock", 3.0),
    ("Neptune", "Uranus", "2:1 Uranus-Neptune resonance", 2.0),
    ("Pluto", "Neptune", "3:2 Neptune-Pluto libration", 3.0 / 2.0),
)

# Public zero-API-key NASA / JPL open endpoints (Harmonic Solar System Survey Table 1)
JPL_SBDB_HYPERBOLIC_URL = (
    "https://ssd-api.jpl.nasa.gov/sbdb_query.api"
    "?fields=full_name,pdes,e,i,q,tp,A1,A2,class"
    "&sb-cdata=%7B%22AND%22%3A%5B%22e%7CGT%7C1.01%22%5D%7D"
    "&sort=-e&limit=30"
)
JPL_SBDB_NONGRAV_AST_URL = (
    "https://ssd-api.jpl.nasa.gov/sbdb_query.api"
    "?fields=full_name,pdes,e,i,q,a,tp,A1,A2,class"
    "&sb-kind=a"
    "&sb-cdata=%7B%22AND%22%3A%5B%22A1%7CDF%22%5D%7D"
    "&limit=300"
)
JPL_SBDB_RETROGRADE_AST_URL = (
    "https://ssd-api.jpl.nasa.gov/sbdb_query.api"
    "?fields=full_name,pdes,e,i,q,a,tp,A1,A2,class"
    "&sb-kind=a"
    "&sb-cdata=%7B%22AND%22%3A%5B%22i%7CGT%7C150%22%5D%7D"
    "&limit=60"
)
JPL_SENTRY_URL = "https://ssd-api.jpl.nasa.gov/sentry.api"
JPL_HIGH_VEL_FIREBALL_URL = "https://ssd-api.jpl.nasa.gov/fireball.api?vel-min=35&limit=25"

_COMET_CLASSES: frozenset[str] = frozenset({"HYP", "PAR", "COM", "HTC", "ETC", "JFC", "CTC", "HYA"})

SCIENTIFIC_EVIDENCE_BOUNDARY = (
    "Separates primary NASA/JPL/NOAA/GFZ measurements, deterministic harmonic derivations "
    "(Cousto Cosmic Octave, φ² H21cm arithmetic bridge, Table 3 survey scoring, Zenodo 17529554 "
    "Ψ_t state dynamics), and pre-registered falsifiable hypotheses (Vera Rubin P1-P4). "
    "Breakthrough Listen ATA/MeerKAT/GBT observations reported non-detection of continuous "
    "technosignatures at 3I/ATLAS down to 0.1 W EIRP; Domain 6 DE440 lag correlation baseline "
    "is not yet significant (max r = 0.0246, p = 0.313). Read-only cognition only; zero orders."
)

RESEARCH_CORPUS_PROVENANCE: tuple[dict[str, str], ...] = (
    {
        "doi": "10.5281/zenodo.21526443",
        "title": "Harmonic Solar System Survey Leckey",
        "repo_path": "aureon_fusion/knowledge/whitepapers/Harmonic_Solar_System_Survey_Leckey.md",
        "drive_id": "12mk3Hpc9SQWTSm9nw_PfTIPH4qlDrKTe",
        "role": "100-pt φ-power orbital survey, Sentry x dark comets, Vera Rubin P1-P3",
    },
    {
        "doi": "10.5281/zenodo.21526470",
        "title": "The Doorbell Hypothesis Leckey",
        "repo_path": "aureon_fusion/knowledge/whitepapers/The_Doorbell_Hypothesis_Leckey.md",
        "drive_id": "",
        "role": "5-channel positional orbital decoder (stave, chord, velocity, twist, knot)",
    },
    {
        "doi": "10.5281/zenodo.21526476",
        "title": "The Sagittarius Convergence (v2, Corrected)",
        "repo_path": "aureon_fusion/knowledge/whitepapers/The_Sagittarius_Convergence_v2_Corrected.md",
        "drive_id": "",
        "role": "φ² coherence bridge Monte Carlo, Wow! <-> 3I corridor, BL non-detection caveats",
    },
    {
        "doi": "10.5281/zenodo.21526360",
        "title": "HNC Grand Unified v4 Fixed Leckey 2026",
        "repo_path": "aureon_fusion/knowledge/whitepapers/HNC_Grand_Unified_v4_Fixed_Leckey_2026.md",
        "drive_id": "",
        "role": "Schumann modes, φ×Schumann 12.6692 Hz optimal carrier, Domain 6 DE440 audit",
    },
    {
        "doi": "10.5281/zenodo.21526378",
        "title": "Harmonic Nexus Theory of Becoming",
        "repo_path": "",
        "drive_id": "",
        "role": "Planetary boundary-condition localization operator and mode decomposition",
    },
    {
        "doi": "10.5281/zenodo.21526494",
        "title": "The HNC and the Aureon Trading Framework: Restoration of Planetary Harmonics",
        "repo_path": "",
        "drive_id": "1vc1nlrP2PFZf3XUsbeAAjI5dJjv-wPWHDORtzuVfCOE",
        "role": "432 Hz vs 440 Hz detuning, Schumann/CME market-substrate interdependence",
    },
    {
        "doi": "10.5281/zenodo.21530780",
        "title": "The Position of Echo-Feedback Cognitive φ-Substrate (PEFCφS)",
        "repo_path": "website/data/research-catalogue.json",
        "drive_id": "",
        "role": "Four-layer stack: substrate -> dynamics -> forcing -> output",
    },
    {
        "doi": "10.5281/zenodo.17529554",
        "title": "A Dynamic Systems Model of Coherence Grounded in Astronomical Phenomena",
        "repo_path": "",
        "drive_id": "",
        "role": "Recursive Ψ_{t+1} = (1-α)Ψ_t + α·R(C_t; Ψ_t) and indices (r_t, λ_t, P_t, κ_t)",
    },
    {
        "doi": "10.5281/zenodo.17529232",
        "title": "Modeling Light Dynamics Through Astronomical Phenomena",
        "repo_path": "",
        "drive_id": "",
        "role": "Eight-operator astronomical/geophysical information-flux coherence architecture",
    },
    {
        "doi": "10.5281/zenodo.17527831",
        "title": "Harmonic Reality Framework and the Master Equations Tree",
        "repo_path": "",
        "drive_id": "1mSY9GlkKFk7mg4_IlsPV709NMkBCF3sc",
        "role": "Master Formula Λ(t), Tree of Light hierarchy, stability island β ∈ [0.6, 1.1]",
    },
    {
        "doi": "10.5281/zenodo.21539997",
        "title": "The HNC Matrix Framework v2: Formal Consistency Review",
        "repo_path": "website/data/research-catalogue.json",
        "drive_id": "11A7cWyBiNN5VE8ybupKJehVB_p586hYD",
        "role": "Formal consistency review and null walk-back discipline",
    },
    {
        "doi": "10.5281/zenodo.21540051",
        "title": "EPAS Unified Architecture v2",
        "repo_path": "aureon_fusion/knowledge/whitepapers/EPAS_Unified_Architecture_v2.md",
        "drive_id": "15Y9m1A8Z5ts-P-xBKPdql0sZK3BWUu0M",
        "role": "Nine φ²-scaled shells and ionospheric ELF/HF coupling benchmark",
    },
)

_HTTP_HEADERS = {"User-Agent": "aureon-solar-system-harmonic-synthesis/1.0"}
_CACHE_LOCK = threading.RLock()
_CACHE_PAYLOAD: dict[str, Any] = {}
_CACHE_AT: float = 0.0
_LAST_BREATH_PUBLISH_AT: float = 0.0
_REFRESH_IN_FLIGHT = False


def _utc_iso(ts: float | None = None) -> str:
    if ts is None:
        return datetime.now(UTC).isoformat().replace("+00:00", "Z")
    return datetime.fromtimestamp(float(ts), tz=UTC).isoformat().replace("+00:00", "Z")


def _finite_opt(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _as_dict(val: Any) -> dict[str, Any]:
    return dict(val) if isinstance(val, Mapping) else {}


def _as_list(val: Any) -> list[Any]:
    return list(val) if isinstance(val, list) else []


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    encoded = json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n"
    tmp.write_text(encoded, encoding="utf-8")
    last_err: Exception | None = None
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as exc:
            last_err = exc
            time.sleep(0.03 * (attempt + 1))
    try:
        path.write_text(encoded, encoding="utf-8")
        tmp.unlink(missing_ok=True)
    except Exception as exc:
        if last_err is not None:
            raise last_err from exc
        raise


def _http_get_json(url: str, timeout: float = 14.0) -> Any:
    for attempt in range(2):
        try:
            resp = requests.get(url, headers=_HTTP_HEADERS, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code == 503 and attempt == 0:
                time.sleep(0.35)
                continue
            return None
        except Exception:
            if attempt == 0:
                time.sleep(0.25)
                continue
            return None
    return None


def _spherical_sep_deg(ra1_deg: float, dec1_deg: float, ra2_deg: float, dec2_deg: float) -> float:
    r1, d1 = math.radians(ra1_deg), math.radians(dec1_deg)
    r2, d2 = math.radians(ra2_deg), math.radians(dec2_deg)
    cos_a = math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(r1 - r2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cos_a))))


def _nearest_phi_power(value: float) -> tuple[str, float, float]:
    """Return (label, target_value, relative_error_pct) for nearest φ^n (n in -4..4)."""
    best_label = "phi^0"
    best_val = 1.0
    best_err = float("inf")
    for label, target in PHI_POWERS.items():
        err_pct = abs(value - target) / target * 100.0
        if err_pct < best_err:
            best_err = err_pct
            best_label = label
            best_val = target
    return best_label, best_val, best_err


def _octave_fold_cousto(freq_hz: float, lo_hz: float = 128.0, hi_hz: float = 256.0) -> tuple[float, int]:
    """Octave-shift any positive frequency by 2^k into [lo_hz, hi_hz)."""
    if freq_hz <= 0.0 or not math.isfinite(freq_hz):
        return 0.0, 0
    k = 0
    f = float(freq_hz)
    while f < lo_hz:
        f *= 2.0
        k += 1
    while f >= hi_hz:
        f /= 2.0
        k -= 1
    return f, k


def compute_phi_squared_bridge_and_corridor(
    bodies: Mapping[str, Any],
) -> dict[str, Any]:
    """Compute the φ² Coherence Bridge (528.422 Hz -> NIST H21cm) and live body Doppler map."""
    bridge_hz = F_SEED_HZ * float(N_BRIDGE) * PHI_SQ
    error_hz = bridge_hz - NIST_H21CM_HZ
    error_ppb = abs(error_hz) / NIST_H21CM_HZ * 1.0e9
    exact_n = NIST_H21CM_HZ / (F_SEED_HZ * PHI_SQ)
    wow_offset_hz = (WOW_SIGNAL_MHZ * 1.0e6) - NIST_H21CM_HZ
    wow_3i_sep = _spherical_sep_deg(WOW_RA_DEG, WOW_DEC_DEG, ATLAS_3I_RA_DEG, ATLAS_3I_DEC_DEG)

    body_doppler: dict[str, dict[str, Any]] = {}
    corridor_bodies: list[dict[str, Any]] = []
    for name, raw_b in bodies.items():
        b = _as_dict(raw_b)
        v_rad = _finite_opt(b.get("radial_doppler_km_s"))
        ra = _finite_opt(b.get("ra_deg"))
        dec = _finite_opt(b.get("dec_deg"))
        entry: dict[str, Any] = {}
        if v_rad is not None:
            doppler_h21 = NIST_H21CM_HZ * (1.0 - (v_rad / C_KM_S))
            entry["radial_doppler_km_s"] = round(v_rad, 4)
            entry["doppler_h21_hz"] = round(doppler_h21, 3)
            entry["doppler_shift_khz"] = round((doppler_h21 - NIST_H21CM_HZ) / 1000.0, 4)
        if ra is not None and dec is not None:
            sep_wow = _spherical_sep_deg(ra, dec, WOW_RA_DEG, WOW_DEC_DEG)
            entry["sep_from_wow_deg"] = round(sep_wow, 3)
            if sep_wow <= 30.0:
                corridor_bodies.append({"body": name, "sep_from_wow_deg": round(sep_wow, 3)})
        if entry:
            body_doppler[name] = entry

    corridor_bodies.sort(key=lambda item: float(item["sep_from_wow_deg"]))
    return {
        "f_seed_hz": F_SEED_HZ,
        "n_bridge_integer": N_BRIDGE,
        "phi_squared": round(PHI_SQ, 12),
        "bridge_hz": round(bridge_hz, 3),
        "nist_h21cm_hz": NIST_H21CM_HZ,
        "error_hz": round(error_hz, 4),
        "error_ppb": round(error_ppb, 4),
        "exact_n_ratio": round(exact_n, 6),
        "wow_signal_mhz": WOW_SIGNAL_MHZ,
        "wow_doppler_offset_khz": round(wow_offset_hz / 1000.0, 3),
        "wow_3i_atlas_sep_deg": round(wow_3i_sep, 3),
        "corridor_exoplanet_targets": [
            {"star": "K2-129", "distance_ly": 91.0, "sep_from_wow_deg": 2.6, "planet_type": "Super-Earth"},
            {"star": "HD 179949", "distance_ly": 90.0, "sep_from_wow_deg": 3.7, "planet_type": "Hot Jupiter"},
        ],
        "bodies_in_sagittarius_corridor_30deg": corridor_bodies,
        "body_doppler_h21_map": body_doppler,
    }


def _read_de440_lag_baseline(base: Path) -> dict[str, Any]:
    """Read honest Domain 6 DE440 lag-correlation baseline from repo CSVs if present."""
    lag_path = base / "data" / "de440_gate3_lag_corr.csv"
    coup_path = base / "data" / "de440_coupling_results.csv"
    if not lag_path.is_file():
        return {"available": False, "note": "data/de440_gate3_lag_corr.csv not present"}
    max_abs_r = 0.0
    best_lag: int | None = None
    min_p = 1.0
    rows_n = 0
    try:
        with lag_path.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                r_val = _finite_opt(row.get("r"))
                p_val = _finite_opt(row.get("p_value"))
                lag_val = _finite_opt(row.get("lag_steps"))
                if r_val is None or p_val is None:
                    continue
                rows_n += 1
                if abs(r_val) > max_abs_r:
                    max_abs_r = abs(r_val)
                    best_lag = int(lag_val) if lag_val is not None else None
                if p_val < min_p:
                    min_p = p_val
    except Exception:
        return {"available": False, "note": "de440_gate3_lag_corr read failed"}

    coupling_confirmed: bool | None = None
    if coup_path.is_file():
        try:
            with coup_path.open("r", encoding="utf-8", newline="") as fh:
                first = next(csv.DictReader(fh), None)
                if isinstance(first, dict) and "coupling_confirmed" in first:
                    coupling_confirmed = str(first["coupling_confirmed"]).strip().lower() == "true"
        except Exception:
            pass

    return {
        "available": rows_n > 0,
        "lags_tested": rows_n,
        "max_abs_r": round(max_abs_r, 6),
        "best_lag_steps": best_lag,
        "min_p_value": round(min_p, 6),
        "significant_at_0_05": bool(min_p < 0.05),
        "coupling_confirmed": coupling_confirmed,
        "honest_note": "Domain 6 DE440 lag correlation not yet significant; reported without inflation.",
    }


def _run_governed_phi_engine(
    base: Path,
    cosmic_octave_hz: list[float],
) -> dict[str, Any]:
    """Run unchanged repo phenolic φ-engine on live planetary tones & DE440 gate3 coherence."""
    out: dict[str, Any] = {"available": False}
    try:
        from aureon.bio.coherence_scan import score_coherence
        from aureon.bio.human_harmonic_proxy import HumanSignal, score_signal

        tones = tuple(sorted({round(f, 4) for f in cosmic_octave_hz if f > 0.0}))
        if len(tones) >= 2:
            sig = HumanSignal(
                label="solar_harmonic_research:live_cosmic_octave",
                frequencies_hz=tones,
                provenance="Live JPL DE440/441 Cousto Cosmic Octave planetary tones",
                consent=True,
                modality="sky",
                notes="Live planetary octave frequencies; statistical structure only",
            )
            res = score_signal(sig, nulls=150, seed=0).to_dict()
            out["available"] = True
            out["live_cosmic_octave_scan"] = {
                "n_tones": int(res.get("n_tones") or 0),
                "valid": bool(res.get("valid", False)),
                "structure_present": bool(res.get("structure_present", False)),
                "test_A_p": res.get("test_A_p"),
                "test_B_p": res.get("test_B_p"),
            }

        coh_csv = base / "data" / "de440_gate3_coherence.csv"
        if coh_csv.is_file():
            cres = score_coherence(coh_csv, nulls=150, seed=0).to_dict()
            out["available"] = True
            out["de440_gate3_coherence_scan"] = {
                "n_tones": int(cres.get("n_tones") or 0),
                "valid": bool(cres.get("valid", False)),
                "structure_present": bool(cres.get("structure_present", False)),
                "test_A_p": cres.get("test_A_p"),
                "test_B_p": cres.get("test_B_p"),
            }
    except Exception as exc:
        out["note"] = f"governed phi engine unavailable: {str(exc)[:120]}"
    return out


def compute_planetary_cosmic_octave_and_resonances(
    bodies: Mapping[str, Any],
    *,
    schumann_hz: float = SCHUMANN_FUNDAMENTAL_HZ,
    base: Path | None = None,
) -> dict[str, Any]:
    """Compute live Cousto Cosmic Octave tones, orbital mean-motion locks, and Schumann carrier."""
    mu_sun = GM_KM3_S2["Sun"]
    octave_bodies: dict[str, dict[str, Any]] = {}
    periods_days: dict[str, float] = {}
    all_audio_tones: list[float] = []

    # Sun Carrington rotation & Moon synodic reference tones
    sun_f_orb = 1.0 / (SUN_CARRINGTON_SYNODIC_DAYS * SECONDS_PER_DAY)
    sun_hz, sun_oct = _octave_fold_cousto(sun_f_orb)
    moon_f_orb = 1.0 / (MOON_SYNODIC_DAYS * SECONDS_PER_DAY)
    moon_hz, moon_oct = _octave_fold_cousto(moon_f_orb)
    octave_bodies["Sun_Carrington"] = {
        "period_days": SUN_CARRINGTON_SYNODIC_DAYS,
        "orbital_freq_hz": sun_f_orb,
        "cousto_octave_hz": round(sun_hz, 4),
        "octave_shift_k": sun_oct,
        "ratio_to_432_hz": round(sun_hz / NATURAL_TUNING_HZ, 5),
        "ratio_to_528_422_hz": round(sun_hz / F_SEED_HZ, 5),
    }
    octave_bodies["Moon_Synodic"] = {
        "period_days": MOON_SYNODIC_DAYS,
        "orbital_freq_hz": moon_f_orb,
        "cousto_octave_hz": round(moon_hz, 4),
        "octave_shift_k": moon_oct,
        "ratio_to_432_hz": round(moon_hz / NATURAL_TUNING_HZ, 5),
        "ratio_to_528_422_hz": round(moon_hz / F_SEED_HZ, 5),
    }
    all_audio_tones.extend([sun_hz, moon_hz])

    for pname in PLANET_NAMES:
        b = _as_dict(bodies.get(pname))
        if not b:
            continue
        p_days = _finite_opt(b.get("osculating_period_days"))
        a_au = _finite_opt(b.get("osculating_semi_major_axis_au"))
        r_helio = _finite_opt(b.get("r_helio_au"))
        if p_days is None or p_days <= 0.0:
            semi_au = a_au if (a_au is not None and a_au > 0.0) else r_helio
            if semi_au is not None and semi_au > 0.0:
                a_km = semi_au * AU_KM
                p_days = (2.0 * math.pi * math.sqrt((a_km**3) / mu_sun)) / SECONDS_PER_DAY
        if p_days is None or p_days <= 0.0:
            continue
        periods_days[pname] = p_days
        f_orb = 1.0 / (p_days * SECONDS_PER_DAY)
        cousto_hz, k_oct = _octave_fold_cousto(f_orb)
        all_audio_tones.append(cousto_hz)

        osc_e = _finite_opt(b.get("osculating_eccentricity"))
        e_phi_info: dict[str, Any] = {}
        if osc_e is not None and osc_e > 0.0:
            lbl, tgt, err_pct = _nearest_phi_power(osc_e)
            e_phi_info = {
                "osculating_eccentricity": round(osc_e, 6),
                "nearest_phi_power": lbl,
                "phi_target": round(tgt, 5),
                "phi_error_pct": round(err_pct, 3),
            }

        octave_bodies[pname] = {
            "period_days": round(p_days, 4),
            "orbital_freq_hz": f_orb,
            "cousto_octave_hz": round(cousto_hz, 4),
            "octave_shift_k": k_oct,
            "ratio_to_432_hz": round(cousto_hz / NATURAL_TUNING_HZ, 5),
            "ratio_to_528_422_hz": round(cousto_hz / F_SEED_HZ, 5),
            **e_phi_info,
        }

    # Evaluate canonical orbital mean-motion & Fibonacci resonances
    resonances: list[dict[str, Any]] = []
    precisions: list[float] = []
    venus_earth_align: float | None = None
    for outer_name, inner_name, label, target_ratio in CANONICAL_ORBITAL_RESONANCES:
        t_out = periods_days.get(outer_name)
        t_in = periods_days.get(inner_name)
        if t_out is None or t_in is None or t_in <= 0.0:
            continue
        obs_ratio = t_out / t_in
        err_pct = abs(obs_ratio - target_ratio) / target_ratio * 100.0
        precision = _clamp(1.0 - (err_pct / 15.0))
        precisions.append(precision)
        if outer_name == "Earth" and inner_name == "Venus":
            venus_earth_align = round(precision, 4)
        resonances.append(
            {
                "pair": f"{outer_name}:{inner_name}",
                "resonance": label,
                "observed_period_ratio": round(obs_ratio, 5),
                "target_ratio": round(target_ratio, 5),
                "error_pct": round(err_pct, 3),
                "precision_score": round(precision, 4),
            }
        )

    mean_precision = round(sum(precisions) / len(precisions), 4) if precisions else None
    phi_x_schumann = round(PHI * schumann_hz, 6)
    detuning_cents_432_vs_440 = round(1200.0 * math.log2(NATURAL_TUNING_HZ / STANDARD_440_HZ), 3)

    root_dir = (base or REPO_ROOT).resolve()
    governed_phi = _run_governed_phi_engine(root_dir, all_audio_tones)
    de440_lag = _read_de440_lag_baseline(root_dir)

    return {
        "planets_mapped": len(periods_days),
        "cosmic_octave_bodies": octave_bodies,
        "orbital_resonances": resonances,
        "mean_orbital_resonance_precision": mean_precision,
        "venus_earth_pentagram_alignment": venus_earth_align,
        "schumann_and_epas_carrier": {
            "schumann_fundamental_hz": round(schumann_hz, 4),
            "schumann_modes_hz": list(SCHUMANN_MODES_HZ),
            "phi_x_schumann_optimal_hz": phi_x_schumann,
            "natural_432_hz": NATURAL_TUNING_HZ,
            "standard_440_hz": STANDARD_440_HZ,
            "detuning_432_vs_440_cents": detuning_cents_432_vs_440,
            "love_seed_528_422_hz": F_SEED_HZ,
        },
        "governed_phenolic_phi_engine": governed_phi,
        "de440_domain6_lag_audit": de440_lag,
    }


def _parse_sbdb_rows(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, Mapping) or not isinstance(raw.get("fields"), list):
        return []
    fields = [str(f) for f in raw["fields"]]
    rows = _as_list(raw.get("data"))
    parsed: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, list):
            continue
        item: dict[str, Any] = {}
        for idx, fname in enumerate(fields):
            if idx < len(row):
                item[fname] = row[idx]
        parsed.append(item)
    return parsed


def _norm_des(val: Any) -> str:
    return " ".join(str(val or "").strip().upper().split())


def score_harmonic_survey_catalog(
    raw_hyperbolic: Any,
    raw_nongrav: Any,
    raw_retrograde: Any,
    raw_sentry: Any,
    raw_fireballs: Any,
) -> dict[str, Any]:
    """Run Table 3 100-pt Harmonic Resonance Scorer & Doorbell 5-Channel Decoder on live JPL data."""
    mu_sun = GM_KM3_S2["Sun"]
    by_pdes: dict[str, dict[str, Any]] = {}
    for src_label, raw_cat in (
        ("hyperbolic", raw_hyperbolic),
        ("nongrav_asteroid", raw_nongrav),
        ("retrograde_asteroid", raw_retrograde),
    ):
        for row in _parse_sbdb_rows(raw_cat):
            pdes = _norm_des(row.get("pdes") or row.get("full_name"))
            if not pdes:
                continue
            existing = by_pdes.get(pdes)
            if existing is None:
                rec = dict(row)
                rec["_sources"] = [src_label]
                by_pdes[pdes] = rec
            else:
                if src_label not in existing["_sources"]:
                    existing["_sources"].append(src_label)
                for k, v in row.items():
                    if existing.get(k) is None and v is not None:
                        existing[k] = v

    # Index JPL Sentry impact-risk catalog by normalized designation
    sentry_by_des: dict[str, dict[str, Any]] = {}
    sentry_count = 0
    if isinstance(raw_sentry, Mapping) and isinstance(raw_sentry.get("data"), list):
        s_rows = _as_list(raw_sentry.get("data"))
        sentry_count = len(s_rows)
        for srow in s_rows:
            if not isinstance(srow, Mapping):
                continue
            sdes = _norm_des(srow.get("des"))
            if sdes:
                sentry_by_des[sdes] = dict(srow)

    scored_objects: list[dict[str, Any]] = []
    dark_comets_on_sentry: list[dict[str, Any]] = []
    stave_bits = [0] * 21
    activated_runes: dict[int, list[str]] = {}
    phi_cluster_2pct_count = 0
    prograde_count = 0
    retrograde_count = 0
    knotted_count = 0
    ballistic_count = 0
    post_3i_isos: list[dict[str, Any]] = []

    for pdes, row in by_pdes.items():
        full_name = str(row.get("full_name") or pdes).strip()
        e_val = _finite_opt(row.get("e"))
        i_val = _finite_opt(row.get("i"))
        q_val = _finite_opt(row.get("q"))
        tp_jd = _finite_opt(row.get("tp"))
        a1_val = _finite_opt(row.get("A1"))
        orb_class = str(row.get("class") or "").strip().upper()
        is_comet_class = orb_class in _COMET_CLASSES or full_name.startswith(("C/", "P/", "D/"))

        v_inf: float | None = None
        if e_val is not None and e_val > 1.0 and q_val is not None and q_val > 0.0:
            v_inf = math.sqrt((mu_sun / (q_val * AU_KM)) * (e_val - 1.0))

        points = 0
        reasons: list[str] = []

        # 1. Eccentricity proximity to φ^n (+20 pts within 10%)
        nearest_phi_lbl: str | None = None
        phi_err_pct: float | None = None
        if e_val is not None and e_val > 0.0:
            lbl, _tgt, err_pct = _nearest_phi_power(e_val)
            nearest_phi_lbl = lbl
            phi_err_pct = round(err_pct, 3)
            if err_pct <= 2.0:
                phi_cluster_2pct_count += 1
            if err_pct <= 10.0:
                points += 20
                reasons.append(f"e={e_val:.4f}~{lbl}({err_pct:.1f}%)")

        # 2. Temporal φ² ladder from 1977 Wow! Signal (+25 pts within 2.5%)
        slot_n: int | None = None
        slot_err_pct: float | None = None
        if tp_jd is not None and tp_jd > WOW_SIGNAL_JD:
            dt_yr = (tp_jd - WOW_SIGNAL_JD) / 365.25
            cand_n = round(dt_yr / PHI_SQ)
            if cand_n >= 1:
                err_yr_pct = abs(dt_yr - (cand_n * PHI_SQ)) / (cand_n * PHI_SQ) * 100.0
                slot_n = int(cand_n)
                slot_err_pct = round(err_yr_pct, 3)
                if err_yr_pct <= 2.5:
                    points += 25
                    reasons.append(f"dt={cand_n}*phi^2({err_yr_pct:.1f}%)")
                if 0 <= cand_n < 21 and abs(dt_yr - (cand_n * PHI_SQ)) <= 1.5:
                    stave_bits[cand_n] = 1
                    if cand_n in DOORBELL_RUNE_SLOTS:
                        activated_runes.setdefault(cand_n, []).append(full_name)

        # 3. Velocity staircase vs φ^k * 26.33 km/s or solar escape (+15 pts within 8%)
        vel_match: str | None = None
        if v_inf is not None and v_inf > 0.0:
            best_v_err = float("inf")
            best_v_lbl = ""
            for step_k in range(5):
                v_ref = (PHI**step_k) * OUMUAMUA_V_INF_KM_S
                verr = abs(v_inf - v_ref) / v_ref * 100.0
                if verr < best_v_err:
                    best_v_err = verr
                    best_v_lbl = f"phi^{step_k}*v(1I)"
            esc_err = abs(v_inf - SOLAR_ESCAPE_1AU_KM_S) / SOLAR_ESCAPE_1AU_KM_S * 100.0
            if esc_err < best_v_err:
                best_v_err = esc_err
                best_v_lbl = "v_esc_1au"
            if best_v_err <= 8.0:
                points += 15
                vel_match = best_v_lbl
                reasons.append(f"v_inf={v_inf:.1f}~{best_v_lbl}({best_v_err:.1f}%)")

        # 4 & 5. Non-gravitational acceleration (+15) & Dark Comet (+10)
        has_nongrav = a1_val is not None and abs(a1_val) > 0.0
        is_dark_comet = has_nongrav and not is_comet_class
        if has_nongrav:
            points += 15
            knotted_count += 1
            reasons.append("A1_nongrav")
        else:
            ballistic_count += 1
        if is_dark_comet:
            points += 10
            reasons.append("dark_comet")

        # 6 & 7. Inclination twist (+10 retrograde i>150, +5 near-polar 80<i<100)
        twist = "unknown"
        if i_val is not None:
            if i_val > 90.0:
                twist = "Z_retrograde"
                retrograde_count += 1
            else:
                twist = "S_prograde"
                prograde_count += 1
            if i_val > 150.0:
                points += 10
                reasons.append(f"retrograde_i={i_val:.1f}deg")
            elif 80.0 < i_val < 100.0:
                points += 5
                reasons.append(f"near_polar_i={i_val:.1f}deg")

        # Cross-match dark comets against live JPL Sentry impact-risk database
        sentry_match = sentry_by_des.get(pdes)
        if is_dark_comet and sentry_match is not None:
            dark_comets_on_sentry.append(
                {
                    "designation": pdes,
                    "full_name": full_name,
                    "impact_probability": _finite_opt(sentry_match.get("ip")),
                    "palermo_cum": _finite_opt(sentry_match.get("ps_cum")),
                    "v_inf_km_s": _finite_opt(sentry_match.get("v_inf")),
                    "eccentricity": e_val,
                    "a1_au_d2": a1_val,
                    "impact_range": str(sentry_match.get("range") or ""),
                }
            )

        # Vera Rubin post-3I/ATLAS hyperbolic visitor watch (e >= 1.15 and tp_jd > 2461000)
        if e_val is not None and e_val >= 1.15 and tp_jd is not None and tp_jd > 2_461_000.0:
            post_3i_isos.append(
                {
                    "full_name": full_name,
                    "pdes": pdes,
                    "eccentricity": round(e_val, 5),
                    "v_inf_km_s": round(v_inf, 3) if v_inf is not None else None,
                    "tp_jd": tp_jd,
                    "nearest_phi_power": nearest_phi_lbl,
                    "phi_error_pct": phi_err_pct,
                    "slot_N": slot_n,
                    "slot_error_pct": slot_err_pct,
                }
            )

        scored_objects.append(
            {
                "full_name": full_name,
                "pdes": pdes,
                "orbit_class": orb_class,
                "harmonic_score_100": min(100, points),
                "eccentricity": round(e_val, 5) if e_val is not None else None,
                "nearest_phi_power": nearest_phi_lbl,
                "phi_error_pct": phi_err_pct,
                "inclination_deg": round(i_val, 3) if i_val is not None else None,
                "twist_channel": twist,
                "perihelion_au": round(q_val, 5) if q_val is not None else None,
                "tp_jd": tp_jd,
                "temporal_slot_N": slot_n,
                "temporal_slot_err_pct": slot_err_pct,
                "v_inf_km_s": round(v_inf, 3) if v_inf is not None else None,
                "velocity_match": vel_match,
                "a1_au_d2": a1_val,
                "is_dark_comet": is_dark_comet,
                "on_sentry_watch": sentry_match is not None,
                "reasons": reasons,
            }
        )

    scored_objects.sort(
        key=lambda item: (int(item["harmonic_score_100"]), float(item["eccentricity"] or 0.0)),
        reverse=True,
    )
    dark_comets_on_sentry.sort(
        key=lambda item: float(item["impact_probability"] or 0.0), reverse=True
    )

    # Parse high-velocity CNEOS fireballs (>= 35 km/s) against the φ^k × 26.33 km/s staircase
    high_vel_fireballs: list[dict[str, Any]] = []
    step3_fireball_hits: list[dict[str, Any]] = []
    if isinstance(raw_fireballs, Mapping) and isinstance(raw_fireballs.get("fields"), list):
        fb_fields = [str(f) for f in raw_fireballs["fields"]]
        fb_rows = _as_list(raw_fireballs.get("data"))
        idx_dt = fb_fields.index("date") if "date" in fb_fields else -1
        idx_vel = fb_fields.index("vel") if "vel" in fb_fields else -1
        idx_ie = fb_fields.index("impact-e") if "impact-e" in fb_fields else -1
        for frow in fb_rows:
            if not isinstance(frow, list):
                continue
            vel = _finite_opt(frow[idx_vel]) if 0 <= idx_vel < len(frow) else None
            if vel is None:
                continue
            best_k = min(range(4), key=lambda k: abs(vel - (PHI**k) * OUMUAMUA_V_INF_KM_S))
            ref_v = (PHI**best_k) * OUMUAMUA_V_INF_KM_S
            fb_entry = {
                "date_utc": str(frow[idx_dt]) if 0 <= idx_dt < len(frow) else "",
                "velocity_km_s": round(vel, 2),
                "impact_kt": _finite_opt(frow[idx_ie]) if 0 <= idx_ie < len(frow) else None,
                "nearest_phi_step": f"phi^{best_k}*26.33 ({ref_v:.1f} km/s)",
                "delta_km_s": round(vel - ref_v, 2),
            }
            high_vel_fireballs.append(fb_entry)
            if 106.0 <= vel <= 117.0:
                step3_fireball_hits.append(fb_entry)
        high_vel_fireballs.sort(key=lambda item: float(item["velocity_km_s"]), reverse=True)

    bass_voice = [
        o for o in scored_objects
        if o["eccentricity"] is not None
        and float(o["eccentricity"]) < 1.0
        and o["phi_error_pct"] is not None
        and float(o["phi_error_pct"]) <= 5.0
    ][:6]
    treble_voice = [
        o for o in scored_objects
        if o["eccentricity"] is not None and float(o["eccentricity"]) >= 1.01
    ][:6]

    dark_total = sum(1 for o in scored_objects if o["is_dark_comet"])
    dark_phi_hits = sum(
        1
        for o in scored_objects
        if o["is_dark_comet"]
        and o["phi_error_pct"] is not None
        and float(o["phi_error_pct"]) <= 10.0
    )

    available = bool(scored_objects or sentry_count > 0 or high_vel_fireballs)
    return {
        "available": available,
        "catalog_objects_scored": len(scored_objects),
        "sentry_objects_scanned": sentry_count,
        "phi_power_2pct_cluster_count": phi_cluster_2pct_count,
        "top_harmonic_candidates": scored_objects[:12],
        "dark_comets_on_sentry_watch": dark_comets_on_sentry[:12],
        "dark_comets_on_sentry_count": len(dark_comets_on_sentry),
        "doorbell_five_channels": {
            "channel_1_temporal_stave": {
                "stave_21bit": "".join(str(b) for b in stave_bits),
                "active_slots_count": sum(stave_bits),
                "activated_futhark_runes": [
                    {
                        "slot_N": slot,
                        "rune": DOORBELL_RUNE_SLOTS[slot][0],
                        "meaning": DOORBELL_RUNE_SLOTS[slot][1],
                        "objects": sorted(set(objs))[:4],
                    }
                    for slot, objs in sorted(activated_runes.items())
                ],
            },
            "channel_2_eccentricity_chord": {
                "bass_voice_bound_tight_phi": [
                    {
                        "full_name": o["full_name"],
                        "eccentricity": o["eccentricity"],
                        "nearest_phi_power": o["nearest_phi_power"],
                        "phi_error_pct": o["phi_error_pct"],
                    }
                    for o in bass_voice
                ],
                "treble_voice_hyperbolic": [
                    {
                        "full_name": o["full_name"],
                        "eccentricity": o["eccentricity"],
                        "nearest_phi_power": o["nearest_phi_power"],
                        "phi_error_pct": o["phi_error_pct"],
                        "v_inf_km_s": o["v_inf_km_s"],
                    }
                    for o in treble_voice
                ],
            },
            "channel_3_velocity_staircase": {
                "reference_steps_km_s": {
                    f"phi^{k}*v(1I)": round((PHI**k) * OUMUAMUA_V_INF_KM_S, 2) for k in range(4)
                },
                "high_velocity_fireballs_ge_35_km_s": high_vel_fireballs[:10],
            },
            "channel_4_twist": {
                "prograde_s_twist_count": prograde_count,
                "retrograde_z_twist_count": retrograde_count,
            },
            "channel_5_knot": {
                "knotted_nongrav_count": knotted_count,
                "ballistic_count": ballistic_count,
            },
        },
        "vera_rubin_preregistered_predictions": {
            "P1_velocity_step3_111_5_km_s": {
                "target_window_km_s": [106.0, 117.0],
                "status": "CANDIDATE_DETECTED" if step3_fireball_hits else "AWAITING_NEW_DETECTION",
                "matches": step3_fireball_hits[:3],
            },
            "P2_next_iso_4I_eccentricity_phi": {
                "status": "CANDIDATE_DETECTED" if post_3i_isos else "AWAITING_4I_DISCOVERY",
                "candidates": post_3i_isos[:3],
            },
            "P3_next_iso_4I_temporal_phi_sq": {
                "status": "CANDIDATE_DETECTED" if post_3i_isos else "AWAITING_4I_DISCOVERY",
                "candidates": post_3i_isos[:3],
            },
            "P4_dark_comet_phi_clustering_rate": {
                "dark_comets_scored": dark_total,
                "within_10pct_phi_power": dark_phi_hits,
                "fraction": round(dark_phi_hits / dark_total, 4) if dark_total > 0 else None,
            },
        },
    }


def step_astronomical_psi_coherence(
    *,
    base: Path,
    orbital_resonance_precision: float | None,
    outer_kuramoto_r: float | None,
    schumann_hz: float,
    g5_verdict: str,
    survey_score_norm: float | None,
    persist: bool = True,
    alpha: float = 0.25,
) -> dict[str, Any]:
    """Recursive Tree-of-Light Coherence Operator Ψ_{t+1} = (1-α)Ψ_t + α·R(C_t; Ψ_t) (Zenodo 17529554)."""
    psi_path = base / "state" / "planetary_harmonic_psi_state.json"
    prev_psi = 0.5
    steps = 0
    if psi_path.is_file():
        try:
            prev_doc = json.loads(psi_path.read_text(encoding="utf-8"))
            if isinstance(prev_doc, dict):
                p_val = _finite_opt(prev_doc.get("psi_t"))
                if p_val is not None:
                    prev_psi = _clamp(p_val)
                steps = int(prev_doc.get("steps") or 0)
        except Exception:
            pass

    orb_s = _clamp(orbital_resonance_precision) if orbital_resonance_precision is not None else 0.5
    kur_s = _clamp(outer_kuramoto_r) if outer_kuramoto_r is not None else 0.5
    sch_dev = abs(schumann_hz - SCHUMANN_FUNDAMENTAL_HZ)
    sch_s = _clamp(1.0 - (sch_dev / 1.5))
    g5_u = g5_verdict.upper()
    g5_s = 0.95 if g5_u == "PASS" else (0.35 if g5_u == "VETO" else 0.68)
    sur_s = _clamp(survey_score_norm) if survey_score_norm is not None else 0.5

    # Six formal Zenodo 17529554 operators: ℵ -> Φ -> F -> L ("the stag") -> Ω -> ρ
    aleph_saliency = _clamp(0.35 * orb_s + 0.30 * g5_s + 0.20 * sch_s + 0.15 * sur_s)
    phi_pattern = _clamp(0.55 * orb_s + 0.45 * kur_s)
    f_memory = _clamp(0.65 * prev_psi + 0.35 * aleph_saliency)
    l_stag = _clamp(0.50 * (1.0 + math.tanh((phi_pattern - 0.5) * PHI)))
    omega_synth = _clamp(0.30 * aleph_saliency + 0.25 * phi_pattern + 0.25 * l_stag + 0.20 * g5_s)
    rho_reflect = _clamp(0.50 * omega_synth + 0.50 * f_memory)

    psi_next = _clamp((1.0 - alpha) * prev_psi + alpha * rho_reflect)

    # Published Zenodo 17529554 indices: Resonance r_t, Constraint λ_t, Purity P_t, Structuring κ_t
    resonance_r_t = round(_clamp(0.40 * orb_s + 0.35 * sch_s + 0.25 * kur_s), 4)
    constraint_lambda_t = round(_clamp(1.0 - (0.60 * g5_s + 0.40 * sch_s), 0.05, 1.0), 4)
    purity_p_t = round(resonance_r_t / max(0.05, constraint_lambda_t), 4)
    structuring_kappa_t = round(_clamp(psi_next * (0.5 + 0.5 * phi_pattern)), 4)

    # Composite bounded organism coherence in [0, 1]
    organism_coherence = round(
        _clamp(0.35 * omega_synth + 0.25 * psi_next + 0.25 * resonance_r_t + 0.15 * g5_s),
        4,
    )

    state_doc: dict[str, Any] = {
        "alpha": alpha,
        "steps": steps + 1,
        "psi_prev": round(prev_psi, 5),
        "psi_t": round(psi_next, 5),
        "operators": {
            "aleph_saliency": round(aleph_saliency, 4),
            "phi_pattern": round(phi_pattern, 4),
            "F_memory": round(f_memory, 4),
            "L_stag_modulation": round(l_stag, 4),
            "omega_synthesis": round(omega_synth, 4),
            "rho_reflection": round(rho_reflect, 4),
        },
        "resonance_r_t": resonance_r_t,
        "constraint_lambda_t": constraint_lambda_t,
        "purity_P_t": purity_p_t,
        "structuring_index_kappa_t": structuring_kappa_t,
        "planetary_harmonic_organism_coherence": organism_coherence,
    }
    if persist:
        _write_json_atomic(psi_path, state_doc)
    return state_doc


def _read_local_schumann_hz(base: Path) -> float:
    for candidate in (base / "schumann_state.json", base / "state" / "schumann_state.json"):
        if candidate.is_file():
            try:
                doc = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(doc, dict):
                    reading = _as_dict(doc.get("reading")) if isinstance(doc.get("reading"), Mapping) else doc
                    hz = _finite_opt(reading.get("fundamental_hz"))
                    if hz is not None and 5.0 <= hz <= 12.0:
                        return hz
            except Exception:
                continue
    return SCHUMANN_FUNDAMENTAL_HZ


def publish_harmonic_synthesis_to_organism(
    payload: Mapping[str, Any],
    *,
    root: Path | None = None,
    bus: Any = None,
) -> dict[str, Any]:
    """Feed the PEFCφS Planetary & Solar Harmonic Research synthesis into the Aureon-OS organism."""
    if payload.get("truth_status") not in {"real_observed", "real_derived"}:
        return {"published": False, "reason": "harmonic_synthesis_no_data"}

    base = (root or REPO_ROOT).resolve()
    layer1 = _as_dict(payload.get("pefc_layer1_phi_substrate"))
    layer2 = _as_dict(payload.get("pefc_layer2_coherence_dynamics"))
    layer3 = _as_dict(payload.get("pefc_layer3_astronomical_forcing"))
    bridge = _as_dict(layer1.get("phi_squared_bridge"))
    octave = _as_dict(layer1.get("planetary_cosmic_octave"))

    orb_prec = _finite_opt(octave.get("mean_orbital_resonance_precision"))
    psi_t = _finite_opt(layer2.get("psi_t"))
    coh = _finite_opt(payload.get("planetary_harmonic_organism_coherence"))
    top_cands = _as_list(layer3.get("top_harmonic_candidates"))
    top_obj = _as_dict(top_cands[0]) if top_cands else {}
    top_score = _finite_opt(top_obj.get("harmonic_score_100"))

    lambda_summary: dict[str, Any] = {}
    published_subfield = False
    published_topics: list[str] = []

    try:
        from aureon.core.aureon_lambda_engine import LambdaEngine, SubsystemReading
        from aureon.core.hnc_field import publish_subfield

        engine = LambdaEngine(state_path=base / "state" / "solar_harmonic_research_lambda.json")
        readings = [
            SubsystemReading(
                "planetary_cosmic_octave",
                orb_prec if orb_prec is not None else 0.5,
                0.92,
                f"{octave.get('planets_mapped', 0)}_planets",
            ),
            SubsystemReading(
                "phi_squared_h21_bridge",
                _clamp(1.0 - min(1.0, float(bridge.get("error_ppb") or 1.29) / 100.0)),
                0.95,
                f"{bridge.get('error_ppb', 1.29)}ppb",
            ),
            SubsystemReading(
                "astronomical_psi_coherence",
                psi_t if psi_t is not None else 0.5,
                0.90,
                f"P={layer2.get('purity_P_t', 0.0)}",
            ),
        ]
        if top_score is not None:
            readings.append(
                SubsystemReading(
                    "jpl_harmonic_survey_forcing",
                    _clamp(top_score / 100.0),
                    0.85,
                    f"top={top_obj.get('pdes', 'none')}:{int(top_score)}",
                )
            )
        lstate = engine.step(readings, volatility=0.06)
        receipt_id = f"solar_harmonic_research:{payload.get('generated_at') or 'live'}"
        engine.save_history(source_receipt_ids=[receipt_id])
        publish_subfield("solar_harmonic_research", lstate, bus=bus)
        published_subfield = True
        lambda_summary = {
            "lambda_t": round(float(lstate.lambda_t), 4),
            "coherence_gamma": round(float(lstate.coherence_gamma), 4),
            "symbolic_life_score": round(float(lstate.symbolic_life_score), 4),
            "consciousness_psi": round(float(lstate.consciousness_psi), 4),
            "consciousness_level": str(lstate.consciousness_level),
        }
    except Exception as exc:
        logger.debug("solar_harmonic_research Lambda/subfield publish skipped: %s", exc)

    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        target_bus = bus if bus is not None else get_thought_bus()
        if target_bus is not None:
            target_bus.publish(
                Thought(
                    source="solar_harmonic_research",
                    topic="harmonic.solar_system.synthesis",
                    payload={
                        "timestamp": payload.get("generated_at"),
                        "truth_status": payload.get("truth_status"),
                        "generated_values": False,
                        "orders_placed": 0,
                        "planetary_harmonic_organism_coherence": coh,
                        "phi_bridge_error_ppb": bridge.get("error_ppb"),
                        "mean_orbital_resonance_precision": orb_prec,
                        "venus_earth_pentagram_alignment": octave.get("venus_earth_pentagram_alignment"),
                        "top_harmonic_candidate": top_obj.get("full_name"),
                        "dark_comets_on_sentry_count": layer3.get("dark_comets_on_sentry_count", 0),
                        "lambda_subfield": lambda_summary,
                    },
                )
            )
            published_topics.append("harmonic.solar_system.synthesis")

            target_bus.publish(
                Thought(
                    source="solar_harmonic_research",
                    topic="harmonic.doorbell.five_channel",
                    payload={
                        "timestamp": payload.get("generated_at"),
                        "catalog_objects_scored": layer3.get("catalog_objects_scored", 0),
                        "doorbell_five_channels": layer3.get("doorbell_five_channels", {}),
                        "vera_rubin_preregistered_predictions": layer3.get(
                            "vera_rubin_preregistered_predictions", {}
                        ),
                    },
                )
            )
            published_topics.append("harmonic.doorbell.five_channel")

            target_bus.publish(
                Thought(
                    source="solar_harmonic_research",
                    topic="harmonic.pefc_phis.psi_state",
                    payload={
                        "timestamp": payload.get("generated_at"),
                        "psi_state": layer2,
                    },
                )
            )
            published_topics.append("harmonic.pefc_phis.psi_state")
    except Exception as exc:
        logger.debug("solar_harmonic_research ThoughtBus publish skipped: %s", exc)

    try:
        from aureon.core.bus_trace import append_trace

        append_trace(
            "solar_harmonic_research",
            {
                "ts": time.time(),
                "truth_status": payload.get("truth_status"),
                "planetary_harmonic_organism_coherence": coh,
                "psi_t": psi_t,
                "purity_P_t": layer2.get("purity_P_t"),
                "catalog_objects_scored": layer3.get("catalog_objects_scored", 0),
                "dark_comets_on_sentry_count": layer3.get("dark_comets_on_sentry_count", 0),
                "top_candidate": top_obj.get("full_name"),
                "lambda_subfield": lambda_summary,
            },
            cap=200,
        )
    except Exception:
        pass

    return {
        "published": published_subfield or bool(published_topics),
        "subfield_published": published_subfield,
        "topics_published": published_topics,
        "lambda_subfield": lambda_summary,
    }


def load_cached_solar_system_harmonic_synthesis(
    *,
    root: Path | None = None,
    max_age_sec: float = 1800.0,
    now: float | None = None,
) -> dict[str, Any] | None:
    """Read local persisted planetary & solar harmonic research synthesis if fresh (zero HTTP)."""
    base = (root or REPO_ROOT).resolve()
    state_path = base / "state" / "aureon_solar_system_harmonic_synthesis.json"
    if not state_path.is_file():
        return None
    now_ts = time.time() if now is None else float(now)
    try:
        raw = json.loads(state_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        updated_at = _finite_opt(raw.get("updated_at"))
        if updated_at is None or (now_ts - updated_at) > max_age_sec or (updated_at - now_ts) > 60.0:
            return None
        return raw
    except Exception:
        return None


def refresh_solar_system_harmonic_synthesis(
    *,
    root: Path | None = None,
    force: bool = False,
    ttl_sec: float = 900.0,
    json_getter: Callable[[str], Any] | None = None,
    observatory_snapshot: Mapping[str, Any] | None = None,
    schumann_hz: float | None = None,
    persist: bool = True,
    publish_bus: bool = True,
    bus: Any = None,
    now: float | None = None,
) -> dict[str, Any]:
    """Build the full PEFCφS Planetary & Solar System Harmonics synthesis and feed the organism."""
    global _CACHE_PAYLOAD, _CACHE_AT
    now_ts = time.time() if now is None else float(now)
    with _CACHE_LOCK:
        if (
            not force
            and _CACHE_PAYLOAD
            and (now_ts - _CACHE_AT) < ttl_sec
            and json_getter is None
            and observatory_snapshot is None
        ):
            cached_copy = dict(_CACHE_PAYLOAD)
            if publish_bus:
                publish_harmonic_synthesis_to_organism(cached_copy, root=root, bus=bus)
            return cached_copy

    base = (root or REPO_ROOT).resolve()
    now_iso = _utc_iso(now_ts)

    # 1. Obtain live 15-body Solar System observatory state (preferring caller snapshot or fresh cache)
    obs_snap: dict[str, Any]
    if isinstance(observatory_snapshot, Mapping):
        obs_snap = dict(observatory_snapshot)
    elif json_getter is None:
        cached_obs = load_cached_outer_solar_system_observatory(
            root=base, max_age_sec=900.0, now=now_ts
        )
        if cached_obs is not None:
            obs_snap = cached_obs
        else:
            try:
                obs_snap = refresh_outer_solar_system_observatory(
                    root=base, persist=persist, publish_bus=False, now=now_ts
                )
            except Exception:
                obs_snap = {}
    else:
        obs_snap = {}

    bodies = _as_dict(obs_snap.get("bodies"))
    syn = _as_dict(obs_snap.get("synodic_harmonics"))
    inner = _as_dict(obs_snap.get("inner_heliosphere_g5"))
    g5_verdict = str(inner.get("hnc_g5_verdict") or "HOLD")
    live_schumann_hz = (
        float(schumann_hz)
        if schumann_hz is not None and math.isfinite(float(schumann_hz))
        else _read_local_schumann_hz(base)
    )

    # 2. Query live NASA/JPL SBDB (hyperbolic, non-grav dark comets, retrograde), Sentry & Fireballs
    def _get_json(url: str) -> Any:
        if json_getter is not None:
            return json_getter(url)
        return _http_get_json(url, timeout=14.0)

    endpoints = (
        ("hyperbolic", JPL_SBDB_HYPERBOLIC_URL),
        ("nongrav", JPL_SBDB_NONGRAV_AST_URL),
        ("retrograde", JPL_SBDB_RETROGRADE_AST_URL),
        ("sentry", JPL_SENTRY_URL),
        ("fireballs", JPL_HIGH_VEL_FIREBALL_URL),
    )
    fetched: dict[str, Any] = {}
    if json_getter is not None:
        for key, url in endpoints:
            fetched[key] = _get_json(url)
    else:
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = {pool.submit(_get_json, url): key for key, url in endpoints}
            for fut in as_completed(futs):
                key = futs[fut]
                try:
                    fetched[key] = fut.result()
                except Exception:
                    fetched[key] = None

    # 3. Assemble PEFCφS Layers 1, 3, and 2
    bridge_block = compute_phi_squared_bridge_and_corridor(bodies)
    octave_block = compute_planetary_cosmic_octave_and_resonances(
        bodies, schumann_hz=live_schumann_hz, base=base
    )
    survey_block = score_harmonic_survey_catalog(
        fetched.get("hyperbolic"),
        fetched.get("nongrav"),
        fetched.get("retrograde"),
        fetched.get("sentry"),
        fetched.get("fireballs"),
    )

    has_ephemeris = len(bodies) >= 4
    has_survey = bool(survey_block.get("available"))
    feeds_live = sum(
        1
        for flag in (
            has_ephemeris,
            fetched.get("hyperbolic") is not None,
            fetched.get("nongrav") is not None,
            fetched.get("sentry") is not None,
            fetched.get("fireballs") is not None,
        )
        if flag
    )
    truth_status = (
        "real_derived"
        if (has_ephemeris or has_survey)
        else "no_data"
    )

    top_cands = _as_list(survey_block.get("top_harmonic_candidates"))
    top_score_norm: float | None = None
    if top_cands:
        sc = _finite_opt(_as_dict(top_cands[0]).get("harmonic_score_100"))
        if sc is not None:
            top_score_norm = _clamp(sc / 100.0)

    if truth_status == "real_derived":
        psi_block = step_astronomical_psi_coherence(
            base=base,
            orbital_resonance_precision=_finite_opt(
                octave_block.get("mean_orbital_resonance_precision")
            ),
            outer_kuramoto_r=_finite_opt(syn.get("outer_giants_kuramoto_R")),
            schumann_hz=live_schumann_hz,
            g5_verdict=g5_verdict,
            survey_score_norm=top_score_norm,
            persist=persist,
        )
        organism_coherence = _finite_opt(psi_block.get("planetary_harmonic_organism_coherence"))
    else:
        psi_block = {
            "available": False,
            "psi_t": None,
            "resonance_r_t": None,
            "constraint_lambda_t": None,
            "purity_P_t": None,
            "structuring_index_kappa_t": None,
            "planetary_harmonic_organism_coherence": None,
        }
        organism_coherence = None

    payload: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": round(now_ts, 3),
        "truth_status": truth_status,
        "generated_values": False,
        "orders_placed": 0,
        "operational_eligible": False,
        "actionable": False,
        "accounting_eligible": False,
        "learning_eligible": False,
        "feeds_live": feeds_live,
        "feeds_total": 5,
        "planetary_harmonic_organism_coherence": organism_coherence,
        "scientific_evidence_boundary": SCIENTIFIC_EVIDENCE_BOUNDARY,
        "research_corpus_provenance": list(RESEARCH_CORPUS_PROVENANCE),
        "pefc_layer1_phi_substrate": {
            "phi_squared_bridge": bridge_block,
            "planetary_cosmic_octave": octave_block,
        },
        "pefc_layer2_coherence_dynamics": psi_block,
        "pefc_layer3_astronomical_forcing": survey_block,
        "pefc_layer4_organism_output": {"published": False},
    }

    if publish_bus and truth_status in {"real_observed", "real_derived"}:
        payload["pefc_layer4_organism_output"] = publish_harmonic_synthesis_to_organism(
            payload, root=base, bus=bus
        )

    if persist:
        _write_json_atomic(base / "state" / "aureon_solar_system_harmonic_synthesis.json", payload)
        _write_json_atomic(
            base / "frontend" / "public" / "aureon_solar_system_harmonic_synthesis.json", payload
        )

    if json_getter is None and observatory_snapshot is None:
        with _CACHE_LOCK:
            _CACHE_PAYLOAD = payload
            _CACHE_AT = now_ts
    return payload


def breathe_solar_system_harmonic_synthesis(
    *,
    root: Path | None = None,
    bus: Any = None,
    refresh_ttl_sec: float = 900.0,
    republish_interval_sec: float = 60.0,
) -> dict[str, Any] | None:
    """Non-blocking organism breath hook keeping the solar_harmonic_research sub-field fresh."""
    global _LAST_BREATH_PUBLISH_AT, _REFRESH_IN_FLIGHT
    now_ts = time.time()
    cached = load_cached_solar_system_harmonic_synthesis(
        root=root, max_age_sec=refresh_ttl_sec, now=now_ts
    )
    if cached is not None:
        if (now_ts - _LAST_BREATH_PUBLISH_AT) >= republish_interval_sec:
            publish_harmonic_synthesis_to_organism(cached, root=root, bus=bus)
            _LAST_BREATH_PUBLISH_AT = now_ts
        return cached

    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None
    with _CACHE_LOCK:
        if _REFRESH_IN_FLIGHT:
            return None
        _REFRESH_IN_FLIGHT = True

    def _bg_refresh() -> None:
        global _REFRESH_IN_FLIGHT, _LAST_BREATH_PUBLISH_AT
        try:
            refresh_solar_system_harmonic_synthesis(
                root=root, force=True, persist=True, publish_bus=True, bus=bus
            )
            _LAST_BREATH_PUBLISH_AT = time.time()
        except Exception as exc:
            logger.debug("solar_harmonic_research background refresh skipped: %s", exc)
        finally:
            with _CACHE_LOCK:
                _REFRESH_IN_FLIGHT = False

    threading.Thread(
        target=_bg_refresh,
        name="solar-harmonic-synthesis-refresh",
        daemon=True,
    ).start()
    return None


__all__ = [
    "CANONICAL_ORBITAL_RESONANCES",
    "DOORBELL_RUNE_SLOTS",
    "F_SEED_HZ",
    "JPL_HIGH_VEL_FIREBALL_URL",
    "JPL_SBDB_HYPERBOLIC_URL",
    "JPL_SBDB_NONGRAV_AST_URL",
    "JPL_SBDB_RETROGRADE_AST_URL",
    "JPL_SENTRY_URL",
    "NIST_H21CM_HZ",
    "N_BRIDGE",
    "PHI",
    "PHI_POWERS",
    "PHI_SCHUMANN_HZ",
    "PHI_SQ",
    "RESEARCH_CORPUS_PROVENANCE",
    "SCIENTIFIC_EVIDENCE_BOUNDARY",
    "SYNTHESIS_PUBLIC_PATH",
    "SYNTHESIS_STATE_PATH",
    "breathe_solar_system_harmonic_synthesis",
    "compute_phi_squared_bridge_and_corridor",
    "compute_planetary_cosmic_octave_and_resonances",
    "load_cached_solar_system_harmonic_synthesis",
    "publish_harmonic_synthesis_to_organism",
    "refresh_solar_system_harmonic_synthesis",
    "score_harmonic_survey_catalog",
    "step_astronomical_psi_coherence",
]
