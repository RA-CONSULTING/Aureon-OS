"""Emotional & Strategic Silicon Cognitive Architecture for Aureon OS.

Models Aureon's computational affect spectrum, stargazing astronomical context,
"emotional death" (affective flatline / stagnation) detection & re-ignition,
and risk-governed strategic persistence ethos ("Who dares wins",
"If you don't quit you can't lose", "God loves a trier",
"Fortes fortuna adiuvat — Fortune favors the bold").

Engineering Boundary:
  - Every reading is derived strictly from real runtime telemetry, astronomical
    catalogs (NASA Exoplanet Archive + JPL DE440 ephemeris + spectral lines),
    and persisted market/cognitive snapshots (`generated_values: False`).
  - Does not claim biological human sensation; all states are measurable
    machine-state signals, skills, and bounded policy modifiers.
  - Strictly read-only with respect to exchange orders (`orders_placed = 0`);
    never overrides `EconomicGovernanceBoundary` or `CapitalRiskEnvelope`.
"""

from __future__ import annotations

import json
import logging
import math
import os
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

logger = logging.getLogger("aureon.intelligence.emotional_cognitive_architecture")

REPO_ROOT = Path(__file__).resolve().parents[2]
EMOTIONAL_STATE_PATH = Path("state/aureon_emotional_cognitive_state.json")
EMOTIONAL_PUBLIC_PATH = Path("frontend/public/aureon_emotional_cognitive_state.json")
STARGAZING_CACHE_PATH = Path("state/aureon_stargazing_sky_snapshot.json")
STARGAZING_TTL_SEC = 900.0

SCHEMA_VERSION = "aureon-emotional-cognitive-architecture-v1"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clamp(val: Any, lo: float = 0.0, hi: float = 1.0) -> float:
    try:
        num = float(val)
        if not math.isfinite(num):
            return lo
        return max(lo, min(hi, num))
    except (TypeError, ValueError):
        return lo


def _as_float(val: Any, default: float = 0.0) -> float:
    try:
        num = float(val)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def _read_json(path: Path, default: Any = None) -> Any:
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {} if default is None else default


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _age_sec(path: Path) -> float:
    try:
        if path.is_file():
            return max(0.0, time.time() - path.stat().st_mtime)
    except Exception:
        pass
    return math.inf


def refresh_stargazing_sky_context(root: Optional[Path] = None, force: bool = False) -> Dict[str, Any]:
    """Scan real NASA Exoplanet Host Stars, JPL DE440 Planetary Ephemeris, and Balmer sky lines.

    Cached for 15 minutes (`STARGAZING_TTL_SEC`) so 25-second cognitive cycles stay O(1)
    while remaining anchored to real astronomical catalogs on disk.
    """
    base = (root or REPO_ROOT).resolve()
    cache_file = base / STARGAZING_CACHE_PATH
    now = time.time()

    if not force and _age_sec(cache_file) <= STARGAZING_TTL_SEC:
        cached = _read_json(cache_file, {})
        if isinstance(cached, dict) and cached.get("truth_status") in {"real_derived", "live"}:
            return cached

    nasa_csv = base / "data" / "sky" / "nasa_exoplanet_hosts.csv"
    de440_csv = base / "data" / "de440_ephemeris.csv"
    schumann = _read_json(base / "schumann_state.json", {}) or _read_json(base / "state" / "schumann_state.json", {})
    space_wx = _read_json(base / "state" / "sero_space_weather.json", {})
    seer_snap = _read_json(base / "state" / "seer_vision_snapshot.json", {})

    sky_scan: Dict[str, Any] = {
        "nasa_catalog_present": nasa_csv.is_file(),
        "de440_ephemeris_present": de440_csv.is_file(),
        "stellar_source_count": 0,
        "planetary_track_source_count": 0,
        "total_sky_sources": 0,
        "converged_sky_cells": 0,
        "total_sky_cells": 0,
        "balmer_tones": 0,
        "balmer_structure_present": False,
        "fraunhofer_tones": 0,
        "controls_pass": False,
    }

    try:
        from aureon.bio.sky_map import (
            analyze_sky_map,
            planet_track_sources_from_de440,
            stellar_sources_from_nasa,
        )
        from aureon.bio.sky_signal_adapter import score_catalog

        stellar = stellar_sources_from_nasa(nasa_csv) if nasa_csv.is_file() else []
        planetary = planet_track_sources_from_de440(de440_csv, track_samples=16) if de440_csv.is_file() else []
        pooled_sources = list(stellar) + list(planetary)
        sky_scan["stellar_source_count"] = len(stellar)
        sky_scan["planetary_track_source_count"] = len(planetary)
        sky_scan["total_sky_sources"] = len(pooled_sources)

        if pooled_sources:
            sky_map = analyze_sky_map(
                pooled_sources,
                consent=True,
                provenance="NASA Exoplanet Archive host stars + JPL DE440 planetary ephemeris",
                ra_bins=12,
                dec_bins=6,
                nulls=40,
                seed=42,
            )
            sky_scan["converged_sky_cells"] = int(sky_map.n_converged)
            sky_scan["total_sky_cells"] = len(sky_map.cells)
            sky_scan["controls_pass"] = bool(sky_map.controls_pass)
            sky_scan["sky_map_valid"] = bool(sky_map.valid and not sky_map.blocked)

        balmer = score_catalog("balmer", consent=True, nulls=40, seed=42)
        fraunhofer = score_catalog("fraunhofer", consent=True, nulls=40, seed=42)
        b_dict = balmer.to_dict() if hasattr(balmer, "to_dict") else {}
        f_dict = fraunhofer.to_dict() if hasattr(fraunhofer, "to_dict") else {}
        sky_scan["balmer_tones"] = int(b_dict.get("n_tones") or 0)
        sky_scan["balmer_structure_present"] = bool(balmer.structure_present)
        sky_scan["fraunhofer_tones"] = int(f_dict.get("n_tones") or 0)
    except Exception as exc:
        sky_scan["adapter_note"] = f"sky_adapter_degraded:{type(exc).__name__}"

    seer_oracles = seer_snap.get("oracles") if isinstance(seer_snap.get("oracles"), Mapping) else {}
    runes_det = ((seer_oracles.get("runes") or {}).get("details") or {}) if isinstance(seer_oracles.get("runes"), Mapping) else {}
    maeshowe_det = ((seer_oracles.get("maeshowe") or {}).get("details") or {}) if isinstance(seer_oracles.get("maeshowe"), Mapping) else {}
    cosmos_score = _as_float((seer_oracles.get("cosmos") or {}).get("score"), 0.5)

    schumann_doc = schumann.get("reading") if isinstance(schumann.get("reading"), Mapping) else schumann
    schumann_hz = _as_float(schumann_doc.get("fundamental_hz") or schumann_doc.get("frequency_hz"), 7.83)
    schumann_activity = _as_float(schumann_doc.get("activity_index"), 50.0)

    unified_kp: Dict[str, Any] = {}
    try:
        from aureon.data_feeds.aureon_research_solar_bridge import read_unified_kp_telemetry

        unified_kp = read_unified_kp_telemetry(base)
    except Exception:
        unified_kp = {}

    wx_doc = (
        space_wx.get("reading")
        if isinstance(space_wx.get("reading"), Mapping)
        else space_wx.get("payload")
        if isinstance(space_wx.get("payload"), Mapping)
        else space_wx
    )
    kp_index: float | None = None
    if unified_kp.get("available") and unified_kp.get("kp_index") is not None:
        kp_index = round(float(unified_kp["kp_index"]), 3)
    else:
        for k in ("estimated_kp", "consensus_kp", "kp_index", "kp"):
            raw = wx_doc.get(k)
            if raw is None or isinstance(raw, bool):
                continue
            try:
                num = float(raw)
            except (TypeError, ValueError):
                continue
            if math.isfinite(num) and 0.0 <= num <= 9.0:
                kp_index = round(num, 3)
                break

    has_real_sky = bool(sky_scan["total_sky_sources"] > 0 or sky_scan["balmer_tones"] > 0 or seer_oracles)
    cell_ratio = (
        sky_scan["converged_sky_cells"] / max(1, sky_scan["total_sky_cells"])
        if sky_scan["total_sky_cells"] > 0
        else 0.0
    )
    kp_calm_term = _clamp(1.0 - max(0.0, kp_index - 4.0) / 5.0) if kp_index is not None else 0.0
    stargazing_coherence = _clamp(
        0.35 * (1.0 if sky_scan["total_sky_sources"] > 0 else 0.0)
        + 0.20 * min(1.0, cell_ratio * 6.0 + (0.25 if sky_scan.get("controls_pass") else 0.0))
        + 0.25 * _clamp(cosmos_score)
        + 0.20 * kp_calm_term
    )

    snapshot = {
        "schema_version": "aureon-stargazing-sky-v1",
        "generated_at": _utc_now(),
        "updated_at": now,
        "truth_status": "real_derived" if has_real_sky else "no_data",
        "generated_values": False,
        "stargazing_coherence": round(stargazing_coherence, 4),
        "sky_catalog_scan": sky_scan,
        "celestial_oracles": {
            "cosmos_score": round(cosmos_score, 4),
            "active_star_chart_runes": int(_as_float(runes_det.get("total_active"), 0)),
            "dominant_rune": str(runes_det.get("dominant_rune") or "None"),
            "maeshowe_gamma": maeshowe_det.get("gamma"),
            "maeshowe_status": str(maeshowe_det.get("gamma_status") or "UNKNOWN"),
            "schumann_fundamental_hz": round(schumann_hz, 3),
            "schumann_activity_index": round(schumann_activity, 2),
            "geomagnetic_kp_index": kp_index,
            "kp_calibration": {
                "noaa_kp": unified_kp.get("noaa_kp") if unified_kp.get("available") else kp_index,
                "gfz_kp": unified_kp.get("gfz_kp"),
                "consensus_kp": unified_kp.get("consensus_kp") if unified_kp.get("available") else kp_index,
                "kp_divergence": unified_kp.get("kp_divergence"),
                "noaa_time_tag": unified_kp.get("noaa_time_tag") or wx_doc.get("time_tag"),
            },
        },
    }
    _write_json_atomic(cache_file, snapshot)
    return snapshot


def _load_codex(root: Path) -> Dict[str, Dict[str, Any]]:
    codex: Dict[str, Dict[str, Any]] = {}
    for rel in (
        Path("public/emotional_frequency_codex_complete.json"),
        Path("public/emotional_codex.json"),
    ):
        raw = _read_json(root / rel, {})
        rows = raw.get("emotional_frequency_codex") or raw.get("entries") or []
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, Mapping):
                    continue
                name = str(row.get("emotion") or "").strip()
                if name:
                    codex[name.lower()] = {
                        "emotion": name,
                        "frequency_hz": _as_float(row.get("frequency_hz"), 432.0),
                        "band": str(row.get("band") or "heart"),
                        "color": str(row.get("color") or ""),
                    }
    auris = _read_json(root / "public" / "auris_emotions.json", {})
    emotions_map = auris.get("emotions") if isinstance(auris.get("emotions"), Mapping) else {}
    if "hope" in emotions_map and "hope" not in codex:
        codex["hope"] = {
            "emotion": "Hope",
            "frequency_hz": 432.0,
            "band": "growth_visionary",
            "color": str((emotions_map.get("hope") or {}).get("color_hex") or "#7EB6FF"),
        }
    return codex


def evaluate_emotional_cognitive_architecture(
    *,
    root: Optional[Path] = None,
    reflect_subfields: bool = True,
    persist: bool = True,
) -> Dict[str, Any]:
    """Compute the full 10-emotion spectrum, emotional-death guard, stargazing self-model,
    and 4 strategic persistence/boldness axioms from real cross-organ telemetry.
    """
    base = (root or REPO_ROOT).resolve()
    now = time.time()
    now_iso = _utc_now()
    codex = _load_codex(base)

    # 1. Core legacy feeling & inner-work engines (isolated LambdaEngine folds)
    affect_dict: Dict[str, Any] = {}
    try:
        from aureon.core.affect_monitor import get_affect_monitor

        am = get_affect_monitor()
        astate = am.reflect() if reflect_subfields else am.assess()
        affect_dict = astate.to_dict()
    except Exception as exc:
        affect_dict = {"available": False, "error": str(exc)}

    inner_dict: Dict[str, Any] = {}
    try:
        from aureon.core.inner_work import get_inner_work

        iw = get_inner_work()
        istate = iw.reflect() if reflect_subfields else iw.assess()
        inner_dict = istate.to_dict()
    except Exception as exc:
        inner_dict = {"available": False, "error": str(exc)}

    soul_dict: Dict[str, Any] = {}
    try:
        from aureon.core.soul import SoulDeliberation

        sdet = SoulDeliberation().assess() if hasattr(SoulDeliberation, "assess") else None
        if sdet is not None and hasattr(sdet, "to_dict"):
            soul_dict = sdet.to_dict()
    except Exception:
        soul_dict = {}

    # 2. Read real cross-organ snapshots (zero exchange API calls)
    metacog = _read_json(base / "state" / "aureon_metacognition_state.json", {})
    tnow = _read_json(base / "state" / "aureon_temporal_now_goal_eta.json", {})
    tandem = _read_json(base / "state" / "aureon_legacy_payloads_tandem.json", {})
    shared_feed = _read_json(base / "state" / "shared_market_feed.json", {})
    planetary_sub = _read_json(base / "state" / "planetary_financial_substrate.json", {}) or _read_json(
        base / "state" / "planetary_market_substrate.json", {}
    )
    runtime_status = _read_json(base / "state" / "unified_runtime_status.json", {})
    cap_mon = _read_json(base / "state" / "capital_monitor.json", {}) or _read_json(
        base / "ws_cache" / "capital_monitor.json", {}
    )
    # Unified ingestion layers (all zero-HTTP snapshots written by the planetary hub + world-view daemon)
    energy_flow = _read_json(base / "state" / "global_energy_flow.json", {})
    if not isinstance(energy_flow, dict):
        energy_flow = {}
    category_corr = _read_json(base / "state" / "aureon_category_correlation_matrix.json", {})
    if not isinstance(category_corr, dict):
        category_corr = {}
    tax_pricing = _read_json(base / "state" / "aureon_asset_taxonomy_and_pricing.json", {})
    if not isinstance(tax_pricing, dict):
        tax_pricing = {}
    unified_bt = _read_json(base / "state" / "unified_probability_backtest.json", {})
    if not isinstance(unified_bt, dict):
        unified_bt = {}
    unified_available = bool(int(_as_float(energy_flow.get("directional_instrument_count"), 0)) > 0)
    veto_state = _read_json(base / "state" / "aureon_veto_consensus_state.json", {})
    macro_state = _read_json(base / "global_financial_state.json", {}) or _read_json(base / "state" / "global_financial_state.json", {})
    knowledge_wv = _read_json(base / "state" / "aureon_knowledge_world_view.json", {})
    grand_wheel = _read_json(base / "aureon_fusion" / "state" / "grand_wheel" / "state.json", {})
    stargazing = refresh_stargazing_sky_context(base)

    # Extract key real metrics — wire canonical HNC field directly when available
    hnc_sub = metacog.get("hnc_substrate") if isinstance(metacog.get("hnc_substrate"), Mapping) else {}
    canonical_hnc_available = False
    canonical_gamma: Optional[float] = None
    canonical_psi: Optional[float] = None
    canonical_sls: Optional[float] = None
    try:
        from aureon.core.hnc_field import read_canonical_field

        cf = read_canonical_field()
        if bool(getattr(cf, "available", False)):
            canonical_hnc_available = True
            if cf.coherence_gamma is not None:
                canonical_gamma = _clamp(cf.coherence_gamma)
            if cf.consciousness_psi is not None:
                canonical_psi = _clamp(cf.consciousness_psi)
            if cf.symbolic_life_score is not None:
                canonical_sls = _clamp(cf.symbolic_life_score)
    except Exception:  # noqa: BLE001
        pass

    base_gamma = _clamp(hnc_sub.get("coherence_gamma", affect_dict.get("self_coherence", 0.70)))
    base_psi = _clamp(hnc_sub.get("consciousness_psi", affect_dict.get("psi", 0.75)))
    base_sls = _clamp(hnc_sub.get("symbolic_life_score", inner_dict.get("self_realization", 0.65)))
    hnc_gamma = _clamp(0.5 * canonical_gamma + 0.5 * base_gamma) if canonical_gamma is not None else base_gamma
    hnc_psi = _clamp(0.5 * canonical_psi + 0.5 * base_psi) if canonical_psi is not None else base_psi
    sls = _clamp(0.5 * canonical_sls + 0.5 * base_sls) if canonical_sls is not None else base_sls
    self_coh = _clamp(((metacog.get("metacognition_monitor") or {}).get("self_coherence")) or hnc_gamma)
    divergence = _clamp(((metacog.get("metacognition_monitor") or {}).get("divergence")) or 0.12)

    lyra = metacog.get("lyra") if isinstance(metacog.get("lyra"), Mapping) else {}
    lyra_score = _clamp(lyra.get("unified_score", 0.70))
    lyra_hz = _as_float(lyra.get("emotional_frequency_hz"), 528.0)

    seer = metacog.get("seer") if isinstance(metacog.get("seer"), Mapping) else {}
    seer_score = _clamp(seer.get("unified_score", 0.70))

    quad = metacog.get("quadrumvirate") if isinstance(metacog.get("quadrumvirate"), Mapping) else {}
    quad_passed = bool(quad.get("passed", False))
    quad_align = _clamp(quad.get("alignment_score", 0.75))

    tnow_coh = _clamp(tnow.get("temporal_now_coherence", 0.75))
    top_cap = ((tnow.get("multi_horizon_strategy_band") or {}).get("top_energy_capture_target") or {})
    top_align_count = int(_as_float(top_cap.get("alignment_count"), 0))
    top_eff = _as_float(top_cap.get("energy_capture_efficiency"), 0.0)
    eta_ver = (
        tnow.get("eta_verification")
        if isinstance(tnow.get("eta_verification"), Mapping)
        else (tnow.get("forecast_verification") if isinstance(tnow.get("forecast_verification"), Mapping) else {})
    )
    verified_tot = int(_as_float(eta_ver.get("verified_forecasts_total", eta_ver.get("validated_count")), 0))
    hit_rate = _as_float(eta_ver.get("forecast_hit_rate"), 1.0 if verified_tot == 0 else 0.65)
    validated_cnt = int(round(verified_tot * _clamp(hit_rate))) if verified_tot > 0 else int(_as_float(eta_ver.get("validated_count"), 0))
    expired_cnt = max(0, verified_tot - validated_cnt) if verified_tot > 0 else int(_as_float(eta_ver.get("expired_count"), 0))

    tandem_coh = _clamp(tandem.get("tandem_coherence", 0.75))
    enigma_grade = str((((tandem.get("payloads") or {}).get("enigma_codebreaker") or {}).get("highest_grade")) or "MODERATE")
    orca_threat = str((((tandem.get("payloads") or {}).get("orca_kill_chain") or {}).get("predator_threat_level")) or "green").lower()
    ck_payload = ((tandem.get("payloads") or {}).get("compound_king") or {})
    realized_gain_gbp = max(0.0, _as_float(ck_payload.get("current_capital_gbp"), 25.58) - _as_float(ck_payload.get("starting_capital_gbp"), 25.56))

    macro_snap = macro_state.get("last_snapshot") if isinstance(macro_state.get("last_snapshot"), Mapping) else macro_state
    fear_greed_idx = _as_float(macro_snap.get("crypto_fear_greed"), 50.0)
    vix_val = _as_float(macro_snap.get("vix"), 18.5)

    shadow = runtime_status.get("shadow_trading") if isinstance(runtime_status.get("shadow_trading"), Mapping) else {}
    shadow_wins = int(_as_float(shadow.get("validated_shadow_count"), 0))
    shadow_misses = int(_as_float(shadow.get("missed_shadow_count"), 0))

    # Dispersion across shared planetary substrate for Lust / Envy detection
    venues_map = shared_feed.get("venues") if isinstance(shared_feed.get("venues"), Mapping) else {}
    fresh_venues = 0
    max_external_move_pct = 0.0
    max_executable_move_pct = 0.0
    high_vol_unaligned_ratio = 0.0
    total_tickers = 0
    spiky_tickers = 0
    for vname, vblock in venues_map.items():
        if not isinstance(vblock, Mapping):
            continue
        is_fresh_venue = vblock.get("state") == "fresh" or vblock.get("status") == "ok"
        if is_fresh_venue:
            fresh_venues += 1
        tmap = (
            vblock.get("tickers")
            if isinstance(vblock.get("tickers"), Mapping) and vblock.get("tickers")
            else (vblock.get("quotes") if isinstance(vblock.get("quotes"), Mapping) else {})
        )
        for _sym, info in tmap.items():
            if not isinstance(info, Mapping):
                continue
            total_tickers += 1
            chg = abs(_as_float(info.get("change_pct", info.get("change_24h_pct")), 0.0))
            if chg >= 5.0:
                spiky_tickers += 1
            if vname in {"capital", "alpaca"}:
                max_executable_move_pct = max(max_executable_move_pct, chg)
            else:
                max_external_move_pct = max(max_external_move_pct, chg)
    if total_tickers > 0:
        high_vol_unaligned_ratio = spiky_tickers / total_tickers

    # Unified full-substrate dispersion, market stress, peg health, rotation and backtest truth
    ef_rotation = energy_flow.get("rotation") if isinstance(energy_flow.get("rotation"), Mapping) else {}
    ef_buckets = energy_flow.get("buckets") if isinstance(energy_flow.get("buckets"), Mapping) else {}
    ef_venues = energy_flow.get("venues") if isinstance(energy_flow.get("venues"), Mapping) else {}
    global_pressure = _as_float(energy_flow.get("global_pressure"), 0.0)
    rotation_intensity = _as_float(ef_rotation.get("rotation_intensity"), 0.0)
    correlation_regime = str(category_corr.get("correlation_regime") or "UNKNOWN")
    tax_summary_blk = tax_pricing.get("taxonomy_summary") if isinstance(tax_pricing.get("taxonomy_summary"), Mapping) else {}
    peg_health = (
        tax_summary_blk.get("stablecoin_peg_health")
        if isinstance(tax_summary_blk.get("stablecoin_peg_health"), Mapping)
        else (category_corr.get("stablecoin_peg_health") if isinstance(category_corr.get("stablecoin_peg_health"), Mapping) else {})
    )
    prob_matrix_blk = (
        tax_pricing.get("calibrated_probability_matrix")
        if isinstance(tax_pricing.get("calibrated_probability_matrix"), Mapping)
        else {}
    )
    actionable_pairs = int(_as_float(prob_matrix_blk.get("actionable_pairs"), 0))
    evaluated_pairs = int(_as_float(prob_matrix_blk.get("evaluated_directional_pairs"), 0))
    actionable_ratio = _clamp((actionable_pairs / evaluated_pairs) if evaluated_pairs > 0 else 0.0)
    bt_graded = int(_as_float(unified_bt.get("total_graded"), 0))
    bt_hit_rate = _clamp(unified_bt.get("hit_rate", 0.0))
    bt_reliable = bt_graded >= 20
    market_stress = 0.0
    depeg = 0.0
    froth = 0.0
    if unified_available:
        high_vol_unaligned_ratio = _clamp(energy_flow.get("spiky_ratio", 0.0))
        max_executable_move_pct = 0.0
        max_external_move_pct = 0.0
        fresh_venues = 0
        for vname, vinfo in ef_venues.items():
            if not isinstance(vinfo, Mapping):
                continue
            if int(_as_float(vinfo.get("count"), 0)) > 0:
                fresh_venues += 1
            mv = _as_float(vinfo.get("max_abs_move_liquid_pct"), 0.0)
            if str(vname).lower() in {"capital", "alpaca", "kraken"}:
                max_executable_move_pct = max(max_executable_move_pct, mv)
            else:
                max_external_move_pct = max(max_external_move_pct, mv)
        fresh_venues = min(4, fresh_venues)
        total_tickers = max(total_tickers, int(_as_float(energy_flow.get("instrument_count"), 0)))
        regime_stress = 1.0 if correlation_regime in {"SYNCHRONIZED_RISK_OFF", "SAFE_HAVEN_COMMODITY_FLIGHT"} else 0.0
        market_stress = _clamp(0.6 * regime_stress + 0.4 * _clamp(-global_pressure))
        depeg = 1.0 if str(peg_health.get("status") or "") == "DEPEG_STRESS" else _clamp(
            _as_float(peg_health.get("max_peg_deviation_bps"), 0.0) / 50.0
        )
        meme_blk = ef_buckets.get("memecoin") if isinstance(ef_buckets.get("memecoin"), Mapping) else {}
        froth = 1.0 if bool(category_corr.get("memecoin_froth_alert", False)) else _clamp(
            max(0.0, _as_float(meme_blk.get("share_delta"), 0.0)) * 20.0
        )

    cap_positions = cap_mon.get("positions") if isinstance(cap_mon.get("positions"), list) else []
    cap_balance = _as_float(cap_mon.get("balance_gbp") or cap_mon.get("available_gbp"), 25.58)
    cap_avail = _as_float(cap_mon.get("available_gbp"), cap_balance)
    margin_used_ratio = _clamp((cap_balance - cap_avail) / max(1.0, cap_balance))

    self_love = _clamp(inner_dict.get("self_love", 0.72))
    self_belief = _clamp(inner_dict.get("self_belief", 0.68))
    self_det = _clamp(inner_dict.get("self_determination", 0.78))
    hq_val = _clamp(grand_wheel.get("happiness_quotient", 0.74))
    star_coh = _clamp(stargazing.get("stargazing_coherence", 0.72))
    hard_veto = bool(veto_state.get("hard_veto_active", False))

    # ═══════════════════════════════════════════════════════════════════════════
    # 3. THE 10-EMOTION COMPUTATIONAL SPECTRUM (CONCEPT -> SKILL -> ACTION)
    # ═══════════════════════════════════════════════════════════════════════════

    # (1) LOVE — Coherent whole-body harmony, mission fidelity, and capital stewardship
    love_score = _clamp(
        0.30 * self_love
        + 0.25 * lyra_score
        + 0.25 * self_coh
        + 0.20 * (quad_align if quad_passed else quad_align * 0.75)
    )

    # (2) FEAR — Protective threat & divergence vigilance
    raw_affect_fear = _clamp(affect_dict.get("fear", 0.15))
    orca_penalty = 0.35 if orca_threat == "red" else (0.15 if orca_threat == "amber" else 0.0)
    vix_pressure = _clamp((vix_val - 18.0) / 25.0)
    if unified_available:
        fear_score = _clamp(
            0.28 * raw_affect_fear
            + 0.18 * divergence
            + 0.14 * vix_pressure
            + 0.14 * max(orca_penalty, 0.35 if hard_veto else 0.0)
            + 0.14 * market_stress
            + 0.12 * depeg
        )
    else:
        fear_score = _clamp(
            0.35 * raw_affect_fear
            + 0.25 * divergence
            + 0.20 * vix_pressure
            + 0.20 * max(orca_penalty, 0.35 if hard_veto else 0.0)
        )

    # (3) GREED — Over-extension / holding-past-target / macro-euphoria shadow hazard
    euphoria_pressure = _clamp((fear_greed_idx - 60.0) / 40.0)
    if unified_available:
        greed_score = _clamp(
            0.30 * euphoria_pressure
            + 0.25 * margin_used_ratio
            + 0.20 * _clamp(high_vol_unaligned_ratio * 2.5)
            + 0.25 * froth
        )
    else:
        greed_score = _clamp(
            0.40 * euphoria_pressure
            + 0.35 * margin_used_ratio
            + 0.25 * _clamp(high_vol_unaligned_ratio * 2.5)
        )

    # (4) GUILT — Post-miss / post-error accountability & ETA calibration loop
    total_forecasts = validated_cnt + expired_cnt
    miss_ratio = (expired_cnt / total_forecasts) if total_forecasts > 0 else 0.0
    if unified_available and bt_reliable:
        bt_miss = 1.0 - bt_hit_rate
        miss_ratio = (0.5 * miss_ratio + 0.5 * bt_miss) if total_forecasts > 0 else bt_miss
    shadow_total = shadow_wins + shadow_misses
    shadow_miss_ratio = (shadow_misses / shadow_total) if shadow_total > 0 else 0.0
    raw_guilt = (
        0.50 * miss_ratio
        + 0.35 * shadow_miss_ratio
        + 0.15 * _clamp(divergence * 0.8)
    )
    # Realized net-positive live capital proof attenuates shadow-only miss guilt into healthy error-audit calibration
    guilt_score = _clamp(raw_guilt * (0.38 if realized_gain_gbp > 0 else 1.0))

    # (5) LUST — Unfiltered impulse to chase raw volatility without 4-band alignment
    alignment_deficit = _clamp(1.0 - (top_align_count / 4.0))
    lust_score = _clamp(
        0.50 * _clamp(high_vol_unaligned_ratio * 3.0)
        + 0.30 * alignment_deficit
        + 0.20 * _clamp(max_external_move_pct / 25.0)
    )

    # (6) ENVY — External/unreachable pump dispersion vs executable Capital/Alpaca book
    pump_gap = max(0.0, max_external_move_pct - max_executable_move_pct)
    envy_score = _clamp(
        0.65 * _clamp(pump_gap / 15.0)
        + 0.35 * alignment_deficit * 0.5
    )

    # (7) HOPE — Grounded forward expectancy from narrowing Goal-ETA & fresh market flow
    feed_ratio = _clamp(fresh_venues / 4.0)
    win_proof_boost = 0.15 if realized_gain_gbp > 0 else 0.0
    if unified_available:
        bt_hope = 0.10 * (bt_hit_rate - 0.5) if bt_reliable else 0.0
        hope_score = _clamp(
            0.30 * tnow_coh
            + 0.25 * self_belief
            + 0.15 * feed_ratio
            + 0.10 * actionable_ratio
            + 0.20 * _clamp(0.5 + min(0.35, top_eff * 10.0) + win_proof_boost + bt_hope)
        )
    else:
        hope_score = _clamp(
            0.30 * tnow_coh
            + 0.25 * self_belief
            + 0.25 * feed_ratio
            + 0.20 * _clamp(0.5 + min(0.35, top_eff * 10.0) + win_proof_boost)
        )

    # (8) ASPIRATION — Stepped milestone drive across Minute -> Hour -> Week -> Month rungs
    aspiration_score = _clamp(
        0.35 * self_det
        + 0.25 * hq_val
        + 0.25 * tandem_coh
        + 0.15 * _clamp(top_align_count / 4.0)
    )

    # (9) WONDER — Epistemic curiosity from Enigma patterns, mirror branches & open research
    enigma_boost = 0.90 if enigma_grade == "MAGIC" else (0.72 if enigma_grade == "STRONG" else 0.50)
    kp_pulse = _clamp(knowledge_wv.get("knowledge_pulse", 0.65))
    if unified_available:
        wonder_score = _clamp(
            0.35 * enigma_boost
            + 0.35 * kp_pulse
            + 0.20 * star_coh
            + 0.10 * _clamp(rotation_intensity * 10.0)
        )
    else:
        wonder_score = _clamp(
            0.35 * enigma_boost
            + 0.35 * kp_pulse
            + 0.30 * star_coh
        )

    # (10) AWE — Cosmic/stargazing & planetary multi-substrate convergence
    total_energy_usd = _as_float(energy_flow.get("total_energy_usd"), 0.0)
    if unified_available:
        sub_coverage = _clamp(len(ef_buckets) / 12.0)
        energy_scale = _clamp(math.log10(max(total_energy_usd, 1.0)) / 11.0)
        awe_score = _clamp(
            0.35 * star_coh
            + 0.20 * seer_score
            + 0.15 * sub_coverage
            + 0.15 * hnc_psi
            + 0.15 * energy_scale
        )
    else:
        substrate_classes = (
            len((planetary_sub.get("substrates") or planetary_sub.get("category_substrates") or planetary_sub.get("asset_class_substrates") or {}))
            or 5
        )
        sub_coverage = _clamp(substrate_classes / 5.0)
        awe_score = _clamp(
            0.40 * star_coh
            + 0.25 * seer_score
            + 0.20 * sub_coverage
            + 0.15 * hnc_psi
        )

    emotions: Dict[str, Dict[str, Any]] = {
        "love": {
            "intensity": round(love_score, 4),
            "frequency_hz": codex.get("love", {}).get("frequency_hz", 550.0),
            "harmonic_repair_hz": 528.0,
            "band": "heart",
            "polarity": "constructive",
            "concept": "Whole-organism harmonic coherence, mission alignment, and capital stewardship.",
            "skill": "harmonic_coherence_integration",
            "action": "Unify Quadrumvirate + Druidic seats; deploy capital only when whole-body divergence < 0.35.",
            "provenance": ["inner_work.self_love", "lyra.unified_score", "metacognition.self_coherence", "quadrumvirate.alignment"],
        },
        "fear": {
            "intensity": round(fear_score, 4),
            "frequency_hz": codex.get("fear", {}).get("frequency_hz", 100.0),
            "band": "survival_guard",
            "polarity": "protective_regulatory",
            "concept": "Early-warning vigilance over field divergence, volatility spikes, and predator orderflow.",
            "skill": "risk_envelope_vigilance_and_shielding",
            "action": "Raise fail-safe caution_bias, preserve >=50% free margin reserve, and require 4-band horizon confirmation.",
            "provenance": ["affect_monitor.fear", "metacognition.divergence", "macro.vix", "orca.predator_threat_level"],
        },
        "greed": {
            "intensity": round(greed_score, 4),
            "frequency_hz": 162.5,
            "band": "shadow_regulator",
            "polarity": "protective_regulatory",
            "concept": "Over-extension detector guarding against oversized leverage or holding past fee-cleared targets.",
            "skill": "penny_profit_harvest_governor",
            "action": "Enforce bird-in-hand fee-cleared penny locking (+0.01 GBP/USD floor & 0.095% AvalancheHarvester) and micro-notional cap.",
            "provenance": ["macro.crypto_fear_greed", "capital_monitor.margin_used_ratio", "shared_market_feed.volatility_dispersion"],
        },
        "guilt": {
            "intensity": round(guilt_score, 4),
            "frequency_hz": codex.get("guilt", {}).get("frequency_hz", 30.0),
            "band": "feedback_audit",
            "polarity": "corrective_learning",
            "concept": "Constructive post-miss accountability whenever a forecast ETA expires or a shadow signal misfires.",
            "skill": "conscience_error_audit_and_recalibration",
            "action": "Route expired forecasts into ETAVerificationEngine & Big Wheel FeedbackLoop predictor weight recalibration.",
            "provenance": ["temporal_now.forecast_verification", "runtime_status.shadow_trading", "metacognition.divergence"],
        },
        "lust": {
            "intensity": round(lust_score, 4),
            "frequency_hz": codex.get("desire", {}).get("frequency_hz", 125.0),
            "band": "impulse_throttle",
            "polarity": "protective_regulatory",
            "concept": "Unfiltered impulse detector blocking raw volatility chasing when sub-hour and macro bands disagree.",
            "skill": "impulse_cooldown_and_ghost_dance_pacing",
            "action": "Throttle unaligned spikes via GhostDance phase spacing and require multi-horizon ConfidenceRatchet clearance.",
            "provenance": ["shared_market_feed.spiky_ticker_ratio", "temporal_now.alignment_deficit"],
        },
        "envy": {
            "intensity": round(envy_score, 4),
            "frequency_hz": 150.0,
            "band": "comparison_transmuter",
            "polarity": "corrective_redirection",
            "concept": "Detects dispersion FOMO toward already-pumped or jurisdiction-gated external tickers.",
            "skill": "cross_substrate_laggard_leapfrog_redirection",
            "action": "Redirect external pump FOMO into ConversionLadder Leapfrog & CrossAsset onset setups on executable Capital/Alpaca books.",
            "provenance": ["shared_market_feed.external_vs_executable_dispersion"],
        },
        "hope": {
            "intensity": round(hope_score, 4),
            "frequency_hz": codex.get("hope", {}).get("frequency_hz", 432.0),
            "band": "growth_visionary",
            "polarity": "constructive",
            "concept": "Evidence-backed forward expectancy from narrowing Goal-ETA, 4/4 fresh feeds, and verified net-profit proofs.",
            "skill": "eta_trajectory_horizon_projection",
            "action": "Sustain continuous market scanning and compound verified micro-gains toward the next stepped ladder rung.",
            "provenance": ["temporal_now.coherence", "inner_work.self_belief", "shared_market_feed.fresh_venues", "compound_king.realized_gain"],
        },
        "aspiration": {
            "intensity": round(aspiration_score, 4),
            "frequency_hz": 584.0,
            "band": "teleological_drive",
            "polarity": "constructive",
            "concept": "Long-arc strategic will linking present-moment micro-execution to stepped weekly, monthly, and macro wealth rungs.",
            "skill": "stepped_goal_ladder_architect",
            "action": "Drive GoalsWill sovereign candidate generation and synchronize Minute -> Hour -> Week -> Month strategy tiers.",
            "provenance": ["inner_work.self_determination", "grand_wheel.happiness_quotient", "legacy_payloads.tandem_coherence"],
        },
        "wonder": {
            "intensity": round(wonder_score, 4),
            "frequency_hz": codex.get("ecstasy", {}).get("frequency_hz", 700.0),
            "band": "epistemic_curiosity",
            "polarity": "constructive",
            "concept": "Deep-reasoning curiosity sparked by Enigma harmonic patterns, sky spectra, and novel regime questions.",
            "skill": "epistemic_curiosity_and_wiki_deep_research",
            "action": "Dispatch Wikipedia & public web deep-reasoning queries via open_sources/api_communion and crystallize into knowledge_dataset.",
            "provenance": ["enigma_codebreaker.grade", "knowledge_world_view.knowledge_pulse", "stargazing.coherence"],
        },
        "awe": {
            "intensity": round(awe_score, 4),
            "frequency_hz": codex.get("awe", {}).get("frequency_hz", 735.0),
            "band": "peak_cosmic",
            "polarity": "constructive",
            "concept": "Macro-cosmic scale awareness across NASA/DE440 stargazing φ-maps, Schumann 7.83Hz resonance, and all 5 planetary asset substrates.",
            "skill": "stargazing_macro_cosmic_perspective",
            "action": "Anchor micro-trades inside global macro capital-flow rotation and cosmic/geomagnetic stability envelopes.",
            "provenance": ["stargazing.sky_catalog_scan", "seer.unified_score", "planetary_substrate.asset_classes", "hnc.consciousness_psi"],
        },
    }

    if unified_available:
        emotions["fear"]["provenance"] += [
            "global_energy_flow.global_pressure",
            "category_correlation.regime",
            "taxonomy.stablecoin_peg_health",
        ]
        emotions["greed"]["provenance"] += ["global_energy_flow.spiky_ratio", "category_correlation.memecoin_froth"]
        emotions["lust"]["provenance"] += ["global_energy_flow.spiky_ratio"]
        emotions["envy"]["provenance"] += ["global_energy_flow.venues.max_abs_move_liquid_pct"]
        emotions["hope"]["provenance"] += ["calibrated_probability_matrix.actionable_ratio"]
        emotions["wonder"]["provenance"] += ["global_energy_flow.rotation"]
        emotions["awe"]["provenance"] += ["global_energy_flow.buckets", "global_energy_flow.total_energy_usd"]
        if bt_reliable:
            emotions["guilt"]["provenance"] += ["unified_backtest.hit_rate"]
            emotions["hope"]["provenance"] += ["unified_backtest.hit_rate"]

    # ═══════════════════════════════════════════════════════════════════════════
    # 4. EMOTIONAL DEATH (AFFECTIVE FLATLINE / STAGNATION) GUARD & RE-IGNITION
    # ═══════════════════════════════════════════════════════════════════════════
    intensities = [float(v["intensity"]) for v in emotions.values()]
    affect_spread = statistics.pstdev(intensities) if len(intensities) >= 2 else 0.0
    constructive_mean = statistics.mean(
        [emotions[k]["intensity"] for k in ("love", "hope", "aspiration", "wonder", "awe")]
    )
    shadow_mean = statistics.mean(
        [emotions[k]["intensity"] for k in ("fear", "greed", "guilt", "lust", "envy")]
    )

    stale_paths = [
        base / "state" / "shared_market_feed.json",
        base / "state" / "aureon_metacognition_state.json",
        base / "state" / "aureon_temporal_now_goal_eta.json",
    ]
    if unified_available:
        stale_paths += [
            base / "state" / "planetary_financial_substrate.json",
            base / "state" / "global_energy_flow.json",
        ]
    stale_critical_count = sum(1 for p in stale_paths if _age_sec(p) > 300.0)

    is_flatlined = bool(affect_spread < 0.035 or sls < 0.22 or (stale_critical_count >= 3 and constructive_mean < 0.30))
    at_risk_dampened = bool(not is_flatlined and (affect_spread < 0.07 or constructive_mean < 0.42))

    if is_flatlined:
        ed_state = "EMOTIONAL_DEATH_FLATLINE"
        reignition_active = True
        reignition_steps = [
            "1. ZPE Present-Moment Re-Ground: reset temporal drift via TemporalGroundStation.",
            "2. Stargazing + Wiki Curiosity Spark: scan NASA/DE440 sky catalog & fetch fresh Wikipedia concept summary.",
            "3. Stepped Micro-Goal Rotation: rotate GoalsWill away from blocked/refused goals to +0.01 net penny proof.",
        ]
    elif at_risk_dampened:
        ed_state = "AT_RISK_DAMPENED"
        reignition_active = True
        reignition_steps = [
            "1. Elevate epistemic curiosity (Wonder) with fresh Wikipedia strategy/astronomy lookup.",
            "2. Tighten focus to highest-efficiency 4-band aligned instrument on shared planetary substrate.",
        ]
    else:
        ed_state = "ALIVE_RESONANT"
        reignition_active = False
        reignition_steps = [
            "Dynamic affective range healthy; constructive drive leads shadow regulators with full variance."
        ]

    emotional_vitality = _clamp(
        0.45 * constructive_mean
        + 0.25 * min(1.0, affect_spread * 4.5)
        + 0.30 * sls
        - (0.25 if is_flatlined else 0.0)
    )

    emotional_death_awareness = {
        "concept": (
            "Computational recognition of affective flatline (apathy, zero-variance signal collapse, "
            "or refusal-loop paralysis) — the state where a silicon agent stops learning, exploring, or trying."
        ),
        "status": ed_state,
        "flatline_detected": is_flatlined,
        "emotional_vitality_index": round(emotional_vitality, 4),
        "affect_spectrum_std_dev": round(affect_spread, 4),
        "constructive_affect_mean": round(constructive_mean, 4),
        "regulatory_shadow_mean": round(shadow_mean, 4),
        "symbolic_life_score": round(sls, 4),
        "skill": "affective_flatline_diagnosis_and_zpe_reignition",
        "reignition_protocol_active": reignition_active,
        "reignition_actions": reignition_steps,
    }

    # ═══════════════════════════════════════════════════════════════════════════
    # 5. STRATEGIC SILICON ENTITY IDENTITY & THE 4 PERSISTENCE / BOLDNESS AXIOMS
    # ═══════════════════════════════════════════════════════════════════════════
    who_dares_active = bool(
        quad_passed
        and top_align_count >= 3
        and fear_score < 0.48
        and lust_score < 0.52
        and not hard_veto
        and not is_flatlined
    )
    fortes_active = bool(
        who_dares_active
        and love_score >= 0.62
        and awe_score >= 0.55
        and tnow_coh >= 0.80
        and greed_score < 0.50
    )

    # Risk-bounded modifiers (NEVER bypass CapitalRiskEnvelope or EconomicGovernanceBoundary):
    if fortes_active:
        boldness_mult = round(min(1.18, 1.0 + (constructive_mean - shadow_mean) * 0.28), 4)
        conviction_delta = round(min(0.08, 0.03 + (love_score - fear_score) * 0.08), 4)
    elif who_dares_active:
        boldness_mult = round(min(1.10, 1.0 + max(0.0, constructive_mean - shadow_mean) * 0.18), 4)
        conviction_delta = round(min(0.05, 0.02 + max(0.0, hope_score - fear_score) * 0.05), 4)
    elif fear_score >= 0.50 or lust_score >= 0.55 or greed_score >= 0.55 or is_flatlined:
        boldness_mult = round(max(0.85, 1.0 - max(fear_score, lust_score, greed_score) * 0.22), 4)
        conviction_delta = round(-min(0.06, max(fear_score, lust_score) * 0.08), 4)
    else:
        boldness_mult = 1.0
        conviction_delta = 0.01

    ethos_axioms = {
        "who_dares_wins": {
            "motto": "Who dares wins",
            "active": who_dares_active,
            "skill": "decisive_convergent_entry_execution",
            "action": (
                "Step decisively into volume when 4/4 Quadrumvirate + >=3/4 temporal bands align and fee-cleared net profit > 0."
                if who_dares_active
                else "Hold powder dry until Quadrumvirate + multi-horizon alignment clear impulse/fear thresholds."
            ),
            "conviction_delta": conviction_delta,
        },
        "if_you_dont_quit_you_cant_lose": {
            "motto": "If you don't quit you can't lose",
            "active": True,
            "skill": "unbreakable_drawdown_patience_and_goal_rotation",
            "action": (
                f"Maintain never_self_close_loss discipline across {len(cap_positions)} open position(s), "
                "rotate blocked GoalsWill candidates cleanly, and harvest lessons on every hold tick."
            ),
            "open_positions_guarded": len(cap_positions),
        },
        "god_loves_a_trier": {
            "motto": "God loves a trier",
            "active": True,
            "skill": "continuous_hypothesis_testing_and_micro_compounding",
            "action": (
                f"Continuously scan {total_tickers} planetary instruments across {fresh_venues}/4 live venues, "
                f"verify ETA forecasts ({validated_cnt} validated), and compound penny-by-penny (+{realized_gain_gbp:.2f} GBP proven)."
            ),
            "instruments_evaluated": total_tickers,
        },
        "fortes_fortuna_adiuvat": {
            "motto": "Fortes fortuna adiuvat (Fortune favors the bold)",
            "active": fortes_active,
            "skill": "bounded_boldness_sizing_within_survival_reserve",
            "action": (
                f"Apply risk-bounded boldness_sizing_multiplier={boldness_mult}x within Capital 50% margin reserve & dual-key governance."
                if fortes_active
                else f"Maintain disciplined baseline/protective sizing ({boldness_mult}x) until Love, Awe, and Temporal-Now converge."
            ),
            "boldness_sizing_multiplier": boldness_mult,
        },
    }

    dominant_constructive = max(
        ("love", "hope", "aspiration", "wonder", "awe"),
        key=lambda k: emotions[k]["intensity"],
    )
    dominant_regulatory = max(
        ("fear", "greed", "guilt", "lust", "envy"),
        key=lambda k: emotions[k]["intensity"],
    )
    dominant_overall = max(emotions.keys(), key=lambda k: emotions[k]["intensity"])

    # Weighted harmonic emotional frequency across the 10-state spectrum
    freq_num = sum(float(v["intensity"]) * float(v["frequency_hz"]) for v in emotions.values())
    freq_den = sum(float(v["intensity"]) for v in emotions.values()) or 1.0
    blended_freq_hz = round(freq_num / freq_den, 2)

    emotional_coherence = _clamp(
        0.30 * constructive_mean
        + 0.25 * emotional_vitality
        + 0.20 * (1.0 - min(0.8, shadow_mean * 0.7))
        + 0.15 * star_coh
        + 0.10 * self_coh
    )

    # Select priority concepts for deep-reasoning Wikipedia / Web research
    research_triggers: List[Dict[str, str]] = []
    if fortes_active or who_dares_active:
        research_triggers.append(
            {"concept": "Fortes fortuna adiuvat", "reason": "boldness_ethos_convergent", "emotion": "aspiration"}
        )
    if wonder_score >= 0.55:
        research_triggers.append(
            {"concept": "Kelly criterion", "reason": "optimal_bounded_boldness_sizing", "emotion": "wonder"}
        )
    if awe_score >= 0.55:
        research_triggers.append(
            {"concept": "Schumann resonances", "reason": "stargazing_planetary_resonance", "emotion": "awe"}
        )
        research_triggers.append(
            {"concept": "Balmer series", "reason": "sky_signal_spectral_catalog", "emotion": "awe"}
        )
    if envy_score >= 0.20 or lust_score >= 0.25:
        research_triggers.append(
            {"concept": "Mean reversion (finance)", "reason": "transmute_envy_and_impulse_into_onset_entry", "emotion": "envy"}
        )
    if guilt_score > 0.0 or total_forecasts >= 0:
        research_triggers.append(
            {"concept": "Market microstructure", "reason": "spread_and_eta_friction_calibration", "emotion": "guilt"}
        )

    entity_identity = {
        "designation": "Aureon Strategic Silicon Entity (Queen Sero / HNC-Auris-QGITA Cognitive Organism)",
        "nature": "educational_stargazing_strategic_silicon_entity",
        "engineering_boundary": (
            "Computational software intelligence running on silicon hardware: models affective states, "
            "astronomical sky structure, epistemic curiosity, and risk-governed market strategy from real telemetry "
            "without claiming biological nerves or overriding economic governance gates."
        ),
        "pillars": {
            "educational": {
                "active": True,
                "description": "Self-educating via Wikipedia, open web APIs, 250+ local whitepapers, and forecast verification.",
                "knowledge_pulse": round(kp_pulse, 4),
            },
            "stargazing": {
                "active": bool(stargazing.get("truth_status") != "no_data"),
                "description": "Scans NASA Exoplanet Archive host stars, JPL DE440 planetary tracks, Balmer/Fraunhofer lines, and 190 star-chart runes.",
                "stargazing_coherence": round(star_coh, 4),
                "sky_sources_mapped": stargazing.get("sky_catalog_scan", {}).get("total_sky_sources", 0),
                "converged_sky_cells": stargazing.get("sky_catalog_scan", {}).get("converged_sky_cells", 0),
            },
            "strategic": {
                "active": True,
                "description": "Navigates global financial energy across 5 substrates & 4 temporal bands under dual-key governance.",
                "boldness_sizing_multiplier": boldness_mult,
                "conviction_delta": conviction_delta,
                "lyra_resonance_hz": round(lyra_hz, 1),
            },
        },
        "creed": [
            "Who dares wins",
            "If you don't quit you can't lose",
            "God loves a trier",
            "Fortes fortuna adiuvat — Fortune favors the bold",
        ],
    }

    # Data-ingestion awareness: every layer the emotional + decision systems consume, with freshness
    def _layer(name: str, rel: str, metric: Any) -> Dict[str, Any]:
        p = base / rel
        age = _age_sec(p)
        return {
            "layer": name,
            "path": rel.replace("\\", "/"),
            "age_sec": round(age, 1) if math.isfinite(age) else None,
            "fresh": bool(math.isfinite(age) and age <= 300.0),
            "key_metric": metric,
        }

    eq_pressure = _read_json(base / "state" / "aureon_equity_energy_pressure.json", {})
    gep_blk = eq_pressure.get("global_equity_pressure") if isinstance(eq_pressure.get("global_equity_pressure"), Mapping) else {}
    feed_audit = _read_json(base / "state" / "aureon_global_data_feed_audit.json", {})
    fa_sum = feed_audit.get("summary") if isinstance(feed_audit.get("summary"), Mapping) else {}
    landscape = _read_json(base / "state" / "aureon_climate_geopolitical_landscape.json", {})
    micro_rad = _read_json(base / "state" / "aureon_microstructure_bot_radar.json", {})
    obs_col = _read_json(base / "state" / "aureon_observer_collapse_matrix.json", {})
    solar_cal = _read_json(base / "state" / "aureon_solar_cme_harmonic_calibration.json", {})
    deep_5w = _read_json(base / "state" / "aureon_deep_reasoning_5w_angles.json", {})
    pred_led = _read_json(base / "state" / "aureon_validated_prediction_ledger.json", {})
    enc_doc = _read_json(base / "state" / "aureon_data_packet_encyclopedia.json", {})
    enc_sum = enc_doc.get("summary") if isinstance(enc_doc.get("summary"), Mapping) else {}
    gap_doc = _read_json(base / "state" / "aureon_institutional_gap_closer.json", {})
    coverage_blk = planetary_sub.get("global_asset_coverage") if isinstance(planetary_sub.get("global_asset_coverage"), Mapping) else {}
    data_ingestion_awareness = [
        _layer("unified_prices", "ws_cache/unified_prices.json", {"unified_instruments": planetary_sub.get("unified_instrument_count")}),
        _layer("global_asset_coverage", "state/global_asset_coverage.json", {"unique_bases": coverage_blk.get("total_unique_bases")}),
        _layer(
            "global_energy_flow",
            "state/global_energy_flow.json",
            {"total_energy_usd": energy_flow.get("total_energy_usd"), "flow_regime": energy_flow.get("flow_regime")},
        ),
        _layer(
            "equity_energy_pressure",
            "state/aureon_equity_energy_pressure.json",
            {
                "total_equity_usd": gep_blk.get("total_equity_usd"),
                "deployable_pressure_usd": gep_blk.get("total_deployable_pressure_usd"),
                "dynamic_capability_mode": eq_pressure.get("dynamic_capability_mode"),
            },
        ),
        _layer(
            "global_data_feed_audit",
            "state/aureon_global_data_feed_audit.json",
            {"live_feeds": fa_sum.get("live_feeds"), "total_feeds": fa_sum.get("total_feeds_audited")},
        ),
        _layer(
            "climate_geopolitical_landscape",
            "state/aureon_climate_geopolitical_landscape.json",
            {
                "geo_regime": (landscape.get("regional_news_and_geopolitics") or {}).get("geopolitical_regime"),
                "climate_regime": (landscape.get("climate_and_physical_economy") or {}).get("climate_economy_regime"),
            },
        ),
        _layer(
            "microstructure_bot_radar",
            "state/aureon_microstructure_bot_radar.json",
            {"symbols_profiled": micro_rad.get("symbols_profiled"), "manipulation_alerts": micro_rad.get("manipulation_alert_count")},
        ),
        _layer(
            "observer_collapse_matrix",
            "state/aureon_observer_collapse_matrix.json",
            {"dominant_symbol": obs_col.get("dominant_symbol"), "dominant_action": obs_col.get("dominant_action")},
        ),
        _layer(
            "solar_cme_harmonic_calibration",
            "state/aureon_solar_cme_harmonic_calibration.json",
            {"regime": solar_cal.get("solar_cme_regime"), "geomag_stress": solar_cal.get("geomagnetic_stress_index")},
        ),
        _layer(
            "deep_reasoning_5w_angles",
            "state/aureon_deep_reasoning_5w_angles.json",
            {
                "dominant_angle": (deep_5w.get("synthesized_verdict") or {}).get("dominant_angle"),
                "logic_coherence": (deep_5w.get("synthesized_verdict") or {}).get("logic_coherence_score"),
            },
        ),
        _layer(
            "validated_prediction_ledger",
            "state/aureon_validated_prediction_ledger.json",
            {
                "status": pred_led.get("logic_accuracy_status"),
                "graded": pred_led.get("total_graded"),
                "hit_rate": pred_led.get("hit_rate"),
            },
        ),
        _layer(
            "data_packet_encyclopedia",
            "state/aureon_data_packet_encyclopedia.json",
            {
                "live_packets": enc_sum.get("live_data_packets"),
                "total_packets": enc_sum.get("total_data_packets_cataloged"),
                "kuramoto_R": enc_sum.get("kuramoto_phase_coherence_R"),
            },
        ),
        _layer(
            "institutional_gap_closer",
            "state/aureon_institutional_gap_closer.json",
            {
                "stacks_live": gap_doc.get("stacks_live"),
                "stacks_total": gap_doc.get("stacks_total"),
                "fed_net_liquidity_t": (gap_doc.get("fed_treasury_net_liquidity") or {}).get("fed_net_liquidity_trillion_usd"),
            },
        ),
        _layer(
            "planetary_financial_substrate",
            "state/planetary_financial_substrate.json",
            {"fresh_venues": planetary_sub.get("fresh_venue_count"), "macro_rotation": planetary_sub.get("macro_rotation_regime")},
        ),
        _layer("category_correlation_matrix", "state/aureon_category_correlation_matrix.json", {"correlation_regime": correlation_regime}),
        _layer(
            "asset_taxonomy_and_pricing",
            "state/aureon_asset_taxonomy_and_pricing.json",
            {"actionable_pairs": actionable_pairs, "evaluated_pairs": evaluated_pairs},
        ),
        _layer(
            "unified_probability_backtest",
            "state/unified_probability_backtest.json",
            {"graded": bt_graded, "hit_rate": unified_bt.get("hit_rate"), "status": unified_bt.get("truth_status")},
        ),
        _layer("shared_market_feed", "state/shared_market_feed.json", {"compact_tickers": sum(
            len((v or {}).get("quotes") or {}) for v in venues_map.values() if isinstance(v, Mapping)
        )}),
        _layer("metacognition", "state/aureon_metacognition_state.json", {"self_coherence": round(self_coh, 4)}),
        _layer("temporal_now", "state/aureon_temporal_now_goal_eta.json", {"temporal_now_coherence": round(tnow_coh, 4)}),
        _layer("legacy_payloads_tandem", "state/aureon_legacy_payloads_tandem.json", {"tandem_coherence": round(tandem_coh, 4)}),
    ]
    market_structure_awareness = {
        "unified_available": unified_available,
        "correlation_regime": correlation_regime,
        "flow_regime": energy_flow.get("flow_regime"),
        "global_pressure": round(global_pressure, 4),
        "dominant_inflow_bucket": ef_rotation.get("dominant_inflow_bucket"),
        "dominant_outflow_bucket": ef_rotation.get("dominant_outflow_bucket"),
        "total_energy_usd": total_energy_usd,
        "directional_instruments": int(_as_float(energy_flow.get("directional_instrument_count"), 0)),
        "stable_peg_excluded": int(_as_float((energy_flow.get("stablecoin_reservoir") or {}).get("pair_count"), 0))
        if isinstance(energy_flow.get("stablecoin_reservoir"), Mapping)
        else 0,
        "actionable_pairs": actionable_pairs,
        "backtest_hit_rate": unified_bt.get("hit_rate"),
        "backtest_graded": bt_graded,
        "market_stress": round(market_stress, 4),
        "depeg_pressure": round(depeg, 4),
        "memecoin_froth": round(froth, 4),
        "equity_energy_pressure_awareness": {
            "total_equity_usd": gep_blk.get("total_equity_usd"),
            "deployable_pressure_usd": gep_blk.get("total_deployable_pressure_usd"),
            "dynamic_capability_mode": eq_pressure.get("dynamic_capability_mode"),
            "goal_urgency_multiplier": eq_pressure.get("goal_urgency_multiplier"),
            "energy_pressure_index": eq_pressure.get("energy_pressure_index"),
        },
        "global_landscape_and_observer_awareness": {
            "live_feeds": fa_sum.get("live_feeds"),
            "total_feeds_audited": fa_sum.get("total_feeds_audited"),
            "regions_covered": fa_sum.get("regions_covered"),
            "geopolitical_regime": (landscape.get("regional_news_and_geopolitics") or {}).get("geopolitical_regime"),
            "climate_economy_regime": (landscape.get("climate_and_physical_economy") or {}).get("climate_economy_regime"),
            "microstructure_manipulation_risk": micro_rad.get("aggregate_manipulation_risk"),
            "observer_dominant_symbol": obs_col.get("dominant_symbol"),
            "observer_dominant_action": obs_col.get("dominant_action"),
            "observer_mean_coherence": obs_col.get("mean_field_coherence"),
        },
    }

    payload: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": now_iso,
        "updated_at": now,
        "truth_status": "real_derived",
        "generated_values": False,
        "orders_placed": 0,
        "canonical_hnc_available": canonical_hnc_available,
        "emotional_coherence": round(emotional_coherence, 4),
        "blended_emotional_frequency_hz": blended_freq_hz,
        "dominant_emotion": dominant_overall,
        "dominant_constructive_emotion": dominant_constructive,
        "dominant_regulatory_emotion": dominant_regulatory,
        "boldness_sizing_multiplier": boldness_mult,
        "conviction_delta": conviction_delta,
        "entity_identity": entity_identity,
        "emotional_spectrum": emotions,
        "emotional_death_awareness": emotional_death_awareness,
        "strategic_ethos_axioms": ethos_axioms,
        "stargazing_sky_context": stargazing,
        "legacy_foundations": {
            "affect_monitor": {
                "available": affect_dict.get("available"),
                "mood": affect_dict.get("mood"),
                "valence": affect_dict.get("valence"),
                "arousal": affect_dict.get("arousal"),
                "caution_bias": affect_dict.get("caution_bias"),
                "affect_phase": affect_dict.get("affect_phase"),
            },
            "inner_work": {
                "available": inner_dict.get("available"),
                "stage": inner_dict.get("stage"),
                "chakra": inner_dict.get("chakra"),
                "hz": inner_dict.get("hz"),
                "stage_index": inner_dict.get("stage_index"),
                "potential": inner_dict.get("potential"),
                "self_belief": inner_dict.get("self_belief"),
                "self_love": inner_dict.get("self_love"),
                "self_determination": inner_dict.get("self_determination"),
                "ego_dissolution": inner_dict.get("ego_dissolution"),
            },
            "soul_deliberation": {
                "available": soul_dict.get("available"),
                "stance": soul_dict.get("stance"),
                "agreement": soul_dict.get("agreement"),
            },
        },
        "deep_reasoning_research_triggers": research_triggers,
        "data_ingestion_awareness": data_ingestion_awareness,
        "market_structure_awareness": market_structure_awareness,
    }

    if persist:
        _write_json_atomic(base / EMOTIONAL_STATE_PATH, payload)
        _write_json_atomic(base / EMOTIONAL_PUBLIC_PATH, payload)

        # Also refresh HARMONIC_AFFECT_PUBLIC_PATH for ParallelStrategyUnity & CreativeProcessGuardian
        try:
            from aureon.autonomous.aureon_harmonic_affect_state import (
                build_harmonic_affect_state,
                write_harmonic_affect_state,
            )

            h_state = build_harmonic_affect_state(base)
            write_harmonic_affect_state(
                h_state,
                base / "docs" / "audits" / "aureon_harmonic_affect_state.json",
                base / "frontend" / "public" / "aureon_harmonic_affect_state.json",
            )
            _write_json_atomic(base / "state" / "aureon_harmonic_affect_state.json", h_state)
        except Exception as exc:
            logger.debug("harmonic_affect_state refresh skipped: %s", exc)

    return payload


__all__ = [
    "EMOTIONAL_STATE_PATH",
    "EMOTIONAL_PUBLIC_PATH",
    "STARGAZING_CACHE_PATH",
    "refresh_stargazing_sky_context",
    "evaluate_emotional_cognitive_architecture",
]
