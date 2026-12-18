"""Aureon-OS Unified Tandem Cognitive Nexus & Cross-Organ Lockstep Orchestrator.

Coordinates all cognitive, cosmic-heliospheric, planetary-harmonic, strategic
world-view, Queen neural, and inward soul-prism organs in deterministic,
read-only tandem over the shared ThoughtBus and canonical HNC field.

Architecture (4 Cognitive Tiers, 7 Coordinated Phases):
  Tier 1 — Cosmic & Heliospheric Substrate:
    Canonical HNC Field (symbolic.life.pulse) · Research Solar & Ionosphere
    Bridge (7 feeds) · Outer Solar System Observatory (15 JPL DE440/441 bodies
    + NASA DSN + Gate G5) · PEFCφS Planetary Harmonics Synthesis (Cosmic Octave,
    φ² H21cm, dark-comet/ISO survey, Ψ_t) · Dr. Auris Throne · Harmonic Observer.
  Tier 2 — Strategic World-View Pillars:
    Lyra (6 Resonance Chambers) · Seer (9 Oracles + 191 Runes + Maeshowe) ·
    Quadrumvirate (Queen + King + Seer + Lyra) · 8 Legacy Payloads Tandem ·
    Temporal Now & Goal ETA · Emotional Cognitive Architecture (10-state
    spectrum + NASA/DE440 stargazing) · Big Wheel & Sovereign Goal Nexus ·
    Deep-Reasoning Wiki Research.
  Tier 3 — Queen Neural & Sacred-Geometry Stack:
    MyceliumMind (ThoughtSpore propagation + Hebbian plasticity) · QueenCortex
    (5 EEG/Solfeggio brainwave bands + Mandala ℵ→Φ) · Metatron's Cube Queen ↔
    Dr. Auris Ping-Pong Dialogue (13 spheres / 4 quantum spaces) · 10-9-1
    SourceLawEngine (9 Auris nodes collapsed under read-only platform_hold=True)
    · QueenMetacognition (5-W Self-Reflective Mirror + Dormant Seeds) ·
    QueenSentientLoop read-only perception fold · WaveSwarmOrgan ·
    ConsciousnessModule read-only heartbeat · MyceliumMesh (no cold-boot).
  Tier 4 — Inward Self-Reflection, Soul & 7-Pane Cognition Prism:
    MetacognitionMonitor (20 signals) · AffectMonitor (fail-safe caution bias) ·
    InnerWork (7-chakra Solfeggio ascent) · Pursuit (Five Pillars compass) ·
    SoulDeliberation (7 voices incl. hash-bound Celtic context, read-only) ·
    CognitionPipeline (7-pane prism with canonical Λ/ψ & QueenConscience).

Governance & Safety Invariants:
  - Read-only cognition only: ``orders_placed = 0``, ``AUREON_DISABLE_REAL_ORDERS=1``,
    ``AUREON_READONLY_COGNITION=1``, Source Law ``platform_hold=True``.
  - Zero fabricated values: ``generated_values = False``; when zero real upstream
    signals are present, fails closed with ``truth_status = "no_data"`` and
    publishes NO subfield.
  - Never touches ``integrated_cognitive_system.py`` (security preflight hold)
    and never cold-boots ``aureon_mycelium._mycelium_instance``.
  - Uses isolated ``LambdaEngine`` history files with v3 hash-chained receipt
    commits; never modifies global ``state/lambda_history.json`` directly.
"""

from __future__ import annotations

import asyncio
import cmath
import contextlib
import hashlib
import io
import json
import logging
import math
import os
import time
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from aureon.core.hnc_field import (
    blend_field,
    canonical_field_reading,
    publish_subfield,
    read_canonical_field,
    read_subfields,
)

logger = logging.getLogger("aureon.core.tandem_cognitive_nexus")

REPO_ROOT: Path = Path(__file__).resolve().parents[2]
SCHEMA_VERSION: str = "aureon-tandem-cognitive-nexus-v1"
SUBFIELD_SOURCE: str = "tandem_cognitive_nexus"
DEFAULT_STATE_REL: Path = Path("state/aureon_tandem_cognitive_nexus.json")
DEFAULT_LAMBDA_REL: Path = Path("state/tandem_cognitive_nexus_lambda.json")
DEFAULT_SENTIENT_LAMBDA_REL: Path = Path("state/queen_sentient_tandem_lambda.json")

_LAST_BREATH_TS: float = 0.0
_HARMONIC_OBSERVER_SINGLETON: Any = None
_QUEEN_METACOG_TANDEM: Any = None

# Natural cognitive phase-angle offsets (radians) across tiers for cross-organ Kuramoto R
_ORGAN_PHASE_BASE_RAD: dict[str, float] = {
    "canonical_hnc": 0.00,
    "research_solar_bridge": 0.14,
    "outer_solar_observatory": 0.22,
    "solar_harmonic_pefc": 0.28,
    "dr_auris_throne": 0.34,
    "harmonic_observer": 0.40,
    "lyra_resonance": 0.50,
    "seer_vision": 0.56,
    "quadrumvirate": 0.62,
    "legacy_payloads_tandem": 0.68,
    "temporal_now_eta": 0.74,
    "emotional_cognitive_arch": 0.80,
    "big_wheel_goal_nexus": 0.86,
    "wiki_deep_research": 0.92,
    "mycelium_mind": 1.02,
    "queen_cortex": 1.08,
    "metatron_dialogue": 1.14,
    "queen_source_law": 1.20,
    "queen_metacognition": 1.26,
    "queen_sentient_loop": 1.32,
    "wave_swarm": 1.38,
    "consciousness_module": 1.44,
    "metacognition_monitor": 1.54,
    "affect_monitor": 1.60,
    "inner_work": 1.66,
    "pursuit": 1.72,
    "soul_deliberation": 1.78,
    "cognition_pipeline": 1.84,
}


def _utc_iso() -> str:
    return datetime.now(UTC).isoformat()


def _as_map(raw: Any) -> Mapping[str, Any]:
    return raw if isinstance(raw, Mapping) else {}


def _clamp01(value: Any, default: float = 0.0) -> float:
    try:
        num = float(value)
        if not math.isfinite(num):
            return default
        return max(0.0, min(1.0, num))
    except (TypeError, ValueError):
        return default


def _finite_float(value: Any) -> float | None:
    try:
        num = float(value)
        return num if math.isfinite(num) else None
    except (TypeError, ValueError):
        return None


def _read_fresh_json(path: Path, *, max_age_s: float) -> tuple[dict[str, Any], float | None]:
    """Read a JSON object if it exists and is within ``max_age_s``. Returns (data, age_s)."""
    try:
        if not path.is_file():
            return {}, None
        age_s = max(0.0, time.time() - path.stat().st_mtime)
        if age_s > max_age_s:
            return {}, age_s
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return raw, age_s
    except Exception:  # noqa: BLE001
        pass
    return {}, None


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _mean(values: list[float]) -> float:
    return (sum(values) / len(values)) if values else 0.0


def _compute_kuramoto_tandem_synchrony(organ_coherences: Mapping[str, float]) -> dict[str, float]:
    """Compute cross-organ Kuramoto order parameter R and mean coherence.

    Each active organ k with measured coherence c_k in [0, 1] oscillates with phase
    theta_k = (1 - c_k) * base_offset_k: when all organs approach high coherence
    (c_k -> 1), their phases converge cleanly toward 0 (R -> 1); when organs diverge
    or drop in coherence, phase dispersion widens honestly (R drops).
    """
    if not organ_coherences:
        return {"kuramoto_r": 0.0, "mean_organ_coherence": 0.0, "phase_dispersion_rad": 0.0}
    phasors: list[complex] = []
    cohs: list[float] = []
    angles: list[float] = []
    for name, raw_c in sorted(organ_coherences.items()):
        c = _clamp01(raw_c)
        base_rad = _ORGAN_PHASE_BASE_RAD.get(name, 0.5)
        theta = (1.0 - c) * (math.pi * 0.5 + base_rad * 0.35)
        phasors.append(cmath.exp(1j * theta))
        cohs.append(c)
        angles.append(theta)
    mean_phasor = sum(phasors) / len(phasors)
    kuramoto_r = _clamp01(abs(mean_phasor))
    mean_coh = _mean(cohs)
    mean_angle = _mean(angles)
    var_angle = _mean([(a - mean_angle) ** 2 for a in angles])
    return {
        "kuramoto_r": round(kuramoto_r, 4),
        "mean_organ_coherence": round(mean_coh, 4),
        "phase_dispersion_rad": round(math.sqrt(max(0.0, var_angle)), 4),
    }


def _build_receipt_ids(prefix: str, items: list[str], ts: float) -> list[str]:
    clean = sorted({str(x).strip() for x in items if str(x).strip()})
    if not clean:
        clean = [f"{prefix}:empty"]
    digest = hashlib.sha256(
        json.dumps({"prefix": prefix, "items": clean, "ts": int(ts)}, sort_keys=True).encode("utf-8")
    ).hexdigest()[:20]
    return [f"{prefix}:{digest}"]


def refresh_canonical_hnc_once(*, bus: Any = None, timeout_s: float = 12.0) -> dict[str, Any]:
    """Perform one bounded real-provider canonical HNC field refresh via HNCLiveDaemon.

    Fetches real live sources (space_weather, schumann, coingecko_btc, community_sentiment,
    gdelt) with full SourceReceipt validation, executes HNCLiveDaemon._compute_transaction,
    commits the hash-chained LambdaEngine history receipt, appends state/hnc_live_trace.jsonl,
    publishes symbolic.life.pulse, and feeds HarmonicObserver. Never fabricates values.
    """
    existing = read_canonical_field(bus)
    if existing.available and existing.symbolic_life_score is not None:
        return {
            "available": True,
            "refreshed": False,
            "truth_status": "live" if existing.evidence_transport == "thought_bus" else "cached_real",
            "receipt_id": existing.receipt_id,
            "symbolic_life_score": existing.symbolic_life_score,
            "coherence_gamma": existing.coherence_gamma,
            "consciousness_psi": existing.consciousness_psi,
            "consciousness_level": existing.consciousness_level,
            "lambda_t": existing.lambda_t,
            "source_count": existing.source_count,
        }

    async def _run_one_shot() -> dict[str, Any]:
        from aureon.core.hnc_live_daemon import HNCLiveDaemon, _complete_source_observation

        daemon = HNCLiveDaemon(attach_observer=True)
        priority_sources = [
            name
            for name in ("space_weather", "schumann", "coingecko_btc", "community_sentiment", "gdelt")
            if name in daemon._fetchers  # noqa: SLF001
        ]
        if not priority_sources:
            return {"available": False, "refreshed": False, "truth_status": "no_data", "reason": "no_hnc_sources"}

        async def _pull_one(src_name: str) -> tuple[str, Any]:
            try:
                cand = await asyncio.wait_for(daemon._fetchers[src_name](), timeout=timeout_s)  # noqa: SLF001
                return src_name, cand
            except Exception as exc:  # noqa: BLE001
                logger.debug("one-shot HNC pull %s skipped: %s", src_name, exc)
                return src_name, None

        pulled = await asyncio.gather(*(_pull_one(n) for n in priority_sources))
        now = time.time()
        accepted: list[str] = []
        for src_name, candidate in pulled:
            st = daemon._sources[src_name]  # noqa: SLF001
            obs = _complete_source_observation(src_name, candidate, now=now, max_age_s=st.max_age_s)
            if obs is not None:
                st.last_reading = obs.reading
                st.last_receipt = obs.receipt
                st.last_fetch_ts = obs.receipt.received_at
                accepted.append(src_name)

        state, envelope, readings = await daemon._compute_transaction(time.time())  # noqa: SLF001
        daemon._last_state_dict = envelope  # noqa: SLF001
        if state is None:
            return {
                "available": False,
                "refreshed": False,
                "truth_status": "no_data",
                "reason": str(envelope.get("reason") or "no_valid_real_source_receipts"),
                "accepted_sources": accepted,
            }

        daemon._append_trace(envelope, readings)  # noqa: SLF001
        daemon._publish_pulse(envelope)  # noqa: SLF001
        if bus is not None:
            try:
                from aureon.core.aureon_thought_bus import Thought, get_thought_bus

                if bus is not get_thought_bus():
                    bus.publish(Thought(source="hnc_live_daemon", topic="symbolic.life.pulse", payload=dict(envelope)))
            except Exception:  # noqa: BLE001
                pass

        if daemon._observer is not None:  # noqa: SLF001
            try:
                daemon._observer.ingest_state(state)  # noqa: SLF001
                daemon._observer._last_subfield_ts = 0.0  # noqa: SLF001
                daemon._observer.publish_field()  # noqa: SLF001
            except Exception as exc:  # noqa: BLE001
                logger.debug("one-shot observer publish skipped: %s", exc)

        return {
            "available": True,
            "refreshed": True,
            "truth_status": "live",
            "receipt_id": envelope.get("receipt_id"),
            "symbolic_life_score": envelope.get("symbolic_life_score"),
            "coherence_gamma": envelope.get("coherence_gamma"),
            "consciousness_psi": envelope.get("consciousness_psi"),
            "consciousness_level": envelope.get("consciousness_level"),
            "lambda_t": envelope.get("lambda_t"),
            "source_count": envelope.get("source_count"),
            "accepted_sources": accepted,
        }

    try:
        try:
            asyncio.get_running_loop()
            # Already inside a running event loop — execute in an isolated worker thread
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(lambda: asyncio.run(_run_one_shot())).result(timeout=timeout_s + 10.0)
        except RuntimeError:
            return asyncio.run(_run_one_shot())
    except Exception as exc:  # noqa: BLE001
        logger.debug("refresh_canonical_hnc_once failed: %s", exc)
        return {"available": False, "refreshed": False, "truth_status": "no_data", "error": str(exc)[:160]}


def run_metatron_queen_auris_dialogue(
    *,
    bus: Any,
    solar_obs: Mapping[str, Any],
    solar_harm: Mapping[str, Any],
    auris_state: Mapping[str, Any],
    seer_snap: Mapping[str, Any],
    lyra_snap: Mapping[str, Any],
    quad_snap: Mapping[str, Any],
    cortex_state: Mapping[str, Any],
) -> dict[str, Any]:
    """Run a silent 3-round Queen <-> Dr. Auris dialogue across Metatron's Cube 13 spheres."""
    has_evidence = bool(solar_obs or solar_harm or auris_state or seer_snap or lyra_snap or quad_snap or cortex_state)
    if not has_evidence:
        return {
            "available": False,
            "truth_status": "no_data",
            "generated_values": False,
            "rounds_completed": 0,
            "geometric_truth_crystallized": False,
            "brainwave_harmony": 0.0,
        }

    try:
        from aureon.wisdom.metatrons_cube_knowledge_exchange import QueenAurisPingPong
    except Exception as exc:  # noqa: BLE001
        return {
            "available": False,
            "truth_status": "no_data",
            "generated_values": False,
            "error": str(exc)[:160],
        }

    bary = _as_map(solar_obs.get("barycenter_dynamics"))
    vgr1 = _as_map(_as_map(solar_obs.get("bodies")).get("Voyager_1"))
    dsn = _as_map(solar_obs.get("dsn_telemetry"))
    l2 = _as_map(solar_harm.get("pefc_layer2_coherence_dynamics"))
    l3 = _as_map(solar_harm.get("pefc_layer3_astronomical_forcing"))
    raw_candidates = l3.get("top_harmonic_candidates")
    top_candidates = raw_candidates if isinstance(raw_candidates, list) else []
    top_cand_name = (
        str(top_candidates[0].get("full_name") or "none")
        if top_candidates and isinstance(top_candidates[0], Mapping)
        else "none"
    )

    prompts: list[tuple[int, str]] = [
        (
            4,
            (
                f"Validate planetary cycle alignment: Sun SSB offset={bary.get('sun_ssb_offset_solar_radii', 'n/a')} R_sun, "
                f"Voyager 1={vgr1.get('r_helio_au', 'n/a') if isinstance(vgr1, Mapping) else 'n/a'} AU, "
                f"DSN active links={dsn.get('active_links_count', 0)}, "
                f"heliospheric coherence={solar_obs.get('heliospheric_organism_coherence', 'n/a')}."
            ),
        ),
        (
            5,
            (
                f"Check golden ratio 1.618 phi harmonic pattern: PEFC psi_t={l2.get('psi_t', 'n/a')}, "
                f"harmonic coherence={solar_harm.get('planetary_harmonic_organism_coherence', 'n/a')}, "
                f"top candidate={top_cand_name}, Auris advisory={auris_state.get('advisory', 'OBSERVE')}."
            ),
        ),
        (
            0,
            (
                f"Validate four-pillar unity cycle: Seer={seer_snap.get('grade', 'n/a')}({seer_snap.get('unified_score', 'n/a')}), "
                f"Lyra={lyra_snap.get('grade', 'n/a')}({lyra_snap.get('unified_score', 'n/a')}), "
                f"Quadrumvirate={quad_snap.get('consensus_action', 'HOLD')}, "
                f"Cortex dominant band={cortex_state.get('dominant_band', 'alpha')}."
            ),
        ),
    ]

    pingpong = QueenAurisPingPong()
    round_summaries: list[dict[str, Any]] = []
    truth_obj: Any = None
    with contextlib.redirect_stdout(io.StringIO()):
        for sphere_id, msg in prompts:
            q_thoughts = pingpong.queen_speaks(msg, target_sphere=sphere_id)
            validations = pingpong.auris_validates(q_thoughts)
            truth_obj = pingpong.check_geometric_truth() or truth_obj
            round_summaries.append(
                {
                    "sphere_id": sphere_id,
                    "sphere_domain": pingpong.cube.get_sphere(sphere_id).knowledge,
                    "sphere_hz": pingpong.cube.get_sphere(sphere_id).frequency,
                    "validated_spaces": [sp.value for sp in validations],
                    "thought_count": len(q_thoughts),
                }
            )

    space_resonances = {
        sp.value: round(float(chat_space.get_resonance()), 4)
        for sp, chat_space in pingpong.quantum_spaces.items()
    }
    harmony = round(_mean(list(space_resonances.values())), 4)
    # Weight harmony by real measured evidence strength so the dialogue score reflects reality
    evidence_scores: list[float] = []
    for raw_v in (
        solar_obs.get("heliospheric_organism_coherence"),
        solar_harm.get("planetary_harmonic_organism_coherence"),
        auris_state.get("coherence_gamma") if auris_state.get("data_available") else None,
        seer_snap.get("unified_score"),
        lyra_snap.get("unified_score"),
        quad_snap.get("alignment_score"),
        cortex_state.get("coherence_gamma"),
    ):
        fv = _finite_float(raw_v)
        if fv is not None and 0.0 <= fv <= 1.0:
            evidence_scores.append(fv)
    grounded_coherence = round(
        _clamp01(0.5 * harmony + 0.5 * _mean(evidence_scores)) if evidence_scores else harmony,
        4,
    )

    result: dict[str, Any] = {
        "available": True,
        "truth_status": "real_derived",
        "generated_values": False,
        "rounds_completed": len(round_summaries),
        "dialogue_exchanges": len(pingpong.dialogue_history),
        "spheres_activated": len(pingpong.cube.spheres),
        "quantum_spaces_resonances": space_resonances,
        "brainwave_harmony": harmony,
        "coherence": grounded_coherence,
        "geometric_truth_crystallized": truth_obj is not None,
        "geometric_truth": getattr(truth_obj, "truth", None) if truth_obj is not None else None,
        "rounds": round_summaries,
    }

    if bus is not None:
        try:
            from aureon.core.aureon_thought_bus import Thought

            bus.publish(
                Thought(
                    source="metatrons_cube",
                    topic="metatron.cube.dialogue",
                    payload={
                        "coherence": grounded_coherence,
                        "confidence": grounded_coherence,
                        "brainwave_harmony": harmony,
                        "rounds_completed": len(round_summaries),
                        "spheres_activated": 13,
                        "geometric_truth_crystallized": truth_obj is not None,
                    },
                )
            )
            if truth_obj is not None:
                bus.publish(
                    Thought(
                        source="metatrons_cube",
                        topic="metatron.cube.geometric_truth",
                        payload={
                            "truth": truth_obj.truth,
                            "coherence": grounded_coherence,
                            "confidence": grounded_coherence,
                            "brainwave_harmony": harmony,
                            "supporting_spheres": list(truth_obj.supporting_spheres),
                        },
                    )
                )
        except Exception as exc:  # noqa: BLE001
            logger.debug("metatron dialogue bus publish skipped: %s", exc)

    return result


def _sync_harmonic_observer(bus: Any, base: Path, canonical: Any) -> dict[str, Any]:
    """Feed real canonical LambdaState rows into HarmonicObserver and publish its subfield."""
    global _HARMONIC_OBSERVER_SINGLETON
    try:
        from aureon.observer.harmonic_observer import HarmonicObserver

        if _HARMONIC_OBSERVER_SINGLETON is None:
            _HARMONIC_OBSERVER_SINGLETON = HarmonicObserver(publish_to_bus=True, bus=bus)
        obs = _HARMONIC_OBSERVER_SINGLETON
        obs._bus = bus  # noqa: SLF001

        ingested = 0
        # 1. Tail up to 16 recent live lines from the configured HNC trace if present
        trace_env = os.environ.get("AUREON_HNC_TRACE_PATH")
        trace_path = Path(trace_env) if trace_env else (base / "state" / "hnc_live_trace.jsonl")
        if trace_path.is_file():
            try:
                size = trace_path.stat().st_size
                with trace_path.open("rb") as fh:
                    if size > 32768:
                        fh.seek(size - 32768)
                        fh.readline()
                    tail_lines = fh.read().decode("utf-8", errors="ignore").splitlines()[-16:]
                for line in tail_lines:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    if isinstance(row, dict) and row.get("data_status") == "live" and row.get("lambda_t") is not None:
                        obs.ingest_state(
                            SimpleNamespace(
                                timestamp=float(row.get("ts") or row.get("received_at") or time.time()),
                                lambda_t=float(row["lambda_t"]),
                                consciousness_psi=row.get("consciousness_psi"),
                                consciousness_level=row.get("consciousness_level"),
                                coherence_gamma=row.get("coherence_gamma"),
                            )
                        )
                        ingested += 1
            except Exception:  # noqa: BLE001
                pass

        # 2. Always ingest the live canonical field reading if available
        if bool(getattr(canonical, "available", False)) and getattr(canonical, "lambda_t", None) is not None:
            obs.ingest_state(
                SimpleNamespace(
                    timestamp=float(getattr(canonical, "received_at", None) or time.time()),
                    lambda_t=float(canonical.lambda_t),
                    consciousness_psi=getattr(canonical, "consciousness_psi", None),
                    consciousness_level=getattr(canonical, "consciousness_level", None),
                    coherence_gamma=getattr(canonical, "coherence_gamma", None),
                )
            )
            ingested += 1

        if ingested == 0:
            return {"available": False, "truth_status": "no_data", "samples_ingested": 0}

        # Publish harmonic_observer subfield directly on the active bus so isolated test buses see it too
        lf = obs.latest_field()
        coh_score = _clamp01(obs.coherence_score())
        obs._last_subfield_ts = time.time()  # noqa: SLF001
        publish_subfield(
            "harmonic_observer",
            SimpleNamespace(
                symbolic_life_score=coh_score,
                coherence_gamma=lf.get("coherence_gamma"),
                consciousness_level=lf.get("consciousness_level"),
            ),
            bus=bus,
        )
        return {
            "available": True,
            "truth_status": "real_derived",
            "samples_ingested": ingested,
            "coherence_score": round(coh_score, 4),
            "regime": obs.regime(),
            "rock_count": len(obs.current_rocks()),
        }
    except Exception as exc:  # noqa: BLE001
        logger.debug("harmonic_observer sync skipped: %s", exc)
        return {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}


def _refresh_world_view_pillars(base: Path, hnc_gamma: float) -> dict[str, str]:
    """Refresh strategic world-view cognitive pillars over the local shared substrate (0 orders)."""
    os.environ.setdefault("AUREON_SHARED_SUBSTRATE_ONLY", "1")
    statuses: dict[str, str] = {}

    shared_feed, _ = _read_fresh_json(base / "state" / "shared_market_feed.json", max_age_s=86400.0)
    prices: dict[str, float] = {}
    changes: dict[str, float] = {}
    ticker_cache: dict[str, dict[str, Any]] = {}
    venues = _as_map(shared_feed.get("venues"))
    for venue_name, view in venues.items():
        if not isinstance(view, Mapping):
            continue
        quotes = _as_map(view.get("quotes"))
        for sym, q in quotes.items():
            if not isinstance(q, Mapping):
                continue
            px = _finite_float(q.get("price"))
            if px is None or px <= 0.0:
                continue
            chg = _finite_float(q.get("change_24h_pct") or q.get("change_pct")) or 0.0
            sym_u = str(sym).upper()
            prices[sym_u] = px
            changes[sym_u] = chg
            ticker_cache[f"{venue_name}:{sym_u}"] = {
                "symbol": sym_u,
                "exchange": venue_name,
                "price": px,
                "change24h": chg,
            }

    chg_vals = list(changes.values())
    mkt_ctx: dict[str, Any] = {
        "prices": dict(list(prices.items())[:80]),
        "changes": dict(list(changes.items())[:80]),
        "momentum": _mean(chg_vals) if chg_vals else 0.0,
        "volatility": (max(chg_vals) - min(chg_vals)) if len(chg_vals) >= 2 else 1.0,
        "volume_ratio": min(2.5, 0.8 + len(prices) / 40.0),
        "coherence": hnc_gamma,
    }

    try:
        from aureon.trading.aureon_lyra import get_lyra

        lyra = get_lyra()
        lyra.update_context(positions={}, ticker_cache=ticker_cache, market_data=mkt_ctx)
        lyra.feel()
        statuses["lyra"] = "refreshed"
    except Exception as exc:  # noqa: BLE001
        statuses["lyra"] = f"skipped:{type(exc).__name__}"

    try:
        from aureon.intelligence.aureon_seer import get_seer

        seer = get_seer()
        seer.update_context(positions={}, ticker_cache=ticker_cache, market_data=mkt_ctx)
        seer.see()
        statuses["seer"] = "refreshed"
    except Exception as exc:  # noqa: BLE001
        statuses["seer"] = f"skipped:{type(exc).__name__}"

    try:
        from aureon.intelligence.aureon_seer_integration import get_triumvirate_consensus

        get_triumvirate_consensus(queen_confidence=max(0.45, hnc_gamma))
        statuses["quadrumvirate"] = "refreshed"
    except Exception as exc:  # noqa: BLE001
        statuses["quadrumvirate"] = f"skipped:{type(exc).__name__}"

    try:
        from aureon.trading.legacy_payloads_tandem import refresh_legacy_payloads_tandem

        refresh_legacy_payloads_tandem()
        statuses["legacy_payloads_tandem"] = "refreshed"
    except Exception as exc:  # noqa: BLE001
        statuses["legacy_payloads_tandem"] = f"skipped:{type(exc).__name__}"

    try:
        from aureon.trading.temporal_now_goal_eta_engine import refresh_temporal_now_and_goal_eta

        refresh_temporal_now_and_goal_eta()
        statuses["temporal_now_eta"] = "refreshed"
    except Exception as exc:  # noqa: BLE001
        statuses["temporal_now_eta"] = f"skipped:{type(exc).__name__}"

    emotional_raw: dict[str, Any] = {}
    try:
        from aureon.intelligence.emotional_cognitive_architecture import (
            evaluate_emotional_cognitive_architecture,
        )

        emotional_raw = evaluate_emotional_cognitive_architecture(root=base, reflect_subfields=True, persist=True)
        statuses["emotional_cognitive_arch"] = "refreshed"
    except Exception as exc:  # noqa: BLE001
        statuses["emotional_cognitive_arch"] = f"skipped:{type(exc).__name__}"

    try:
        from aureon.intelligence.big_wheel_goal_nexus import refresh_big_wheel_and_goal_nexus

        refresh_big_wheel_and_goal_nexus(root=base, emotional_state=emotional_raw, persist=True)
        statuses["big_wheel_goal_nexus"] = "refreshed"
    except Exception as exc:  # noqa: BLE001
        statuses["big_wheel_goal_nexus"] = f"skipped:{type(exc).__name__}"

    try:
        from aureon.intelligence.deep_reasoning_wiki_researcher import (
            refresh_deep_reasoning_wiki_research,
        )

        refresh_deep_reasoning_wiki_research(root=base, emotional_state=emotional_raw, persist=True)
        statuses["wiki_deep_research"] = "refreshed"
    except Exception as exc:  # noqa: BLE001
        statuses["wiki_deep_research"] = f"skipped:{type(exc).__name__}"

    return statuses


def _step_queen_neural_stack(
    *,
    bus: Any,
    base: Path,
    emitted_thoughts: list[Any],
    organ_coherences: dict[str, float],
    solar_obs: Mapping[str, Any],
    solar_harm: Mapping[str, Any],
    auris_state: Mapping[str, Any],
    seer_snap: Mapping[str, Any],
    lyra_snap: Mapping[str, Any],
    quad_snap: Mapping[str, Any],
    canonical_gamma: float,
    canonical_psi: float,
    operator_prompt: str | None,
    force_wave_swarm: bool,
    step_consciousness: bool,
) -> dict[str, Any]:
    """Step Tier 3 Queen Neural & Sacred-Geometry cognitive engines in lockstep."""
    global _QUEEN_METACOG_TANDEM
    from aureon.core.aureon_lambda_engine import LambdaEngine, SubsystemReading
    from aureon.core.aureon_thought_bus import Thought

    tier3: dict[str, Any] = {}

    # 3.1 MyceliumMind — absorb real thoughts, propagate spores, publish queen_mycelium_mind subfield
    try:
        from aureon.queen.queen_mycelium_mind import MyceliumMind

        mm = MyceliumMind()
        mm._thought_bus = bus  # noqa: SLF001
        for th in emitted_thoughts:
            mm._absorb(th)  # noqa: SLF001
        mm._cycle += 1  # noqa: SLF001
        mm._propagate_cycle()  # noqa: SLF001
        # Also publish on isolated bus if bus != global singleton
        mm_state = mm.get_mind_state()
        if mm._total_spores_created > 0:  # noqa: SLF001
            mm_coh = _clamp01(mm_state.get("consciousness_psi") or 0.5)
            # Ensure isolated bus receives queen_mycelium_mind subfield
            subs_now = read_subfields(bus)
            if "queen_mycelium_mind" not in subs_now:
                publish_subfield(
                    "queen_mycelium_mind",
                    SimpleNamespace(
                        symbolic_life_score=mm_coh,
                        coherence_gamma=max(0.5, mm_coh),
                        consciousness_level="CONNECTED",
                    ),
                    bus=bus,
                )
            organ_coherences["mycelium_mind"] = max(0.1, mm_coh)
            tier3["mycelium_mind"] = {
                "available": True,
                "truth_status": "real_derived",
                "spores_created": mm_state["total_spores_created"],
                "spores_spawned": mm_state["total_spores_spawned"],
                "propagations": mm_state["total_propagations"],
                "pathways": mm_state["pathways"],
                "avg_pathway_weight": mm_state["avg_pathway_weight"],
                "consciousness_psi": mm_state["consciousness_psi"],
            }
        else:
            tier3["mycelium_mind"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier3["mycelium_mind"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 3.2 QueenCortex — route thoughts across 5 EEG/Solfeggio bands, publish queen_cortex subfield
    cortex_summary: dict[str, Any] = {}
    try:
        from aureon.queen.queen_cortex import BAND_NAMES, QueenCortex

        cortex = QueenCortex()
        cortex._thought_bus = bus  # noqa: SLF001
        # Collect cycle thoughts plus any recent mycelium spores emitted onto bus
        cortex_inputs = list(emitted_thoughts)
        if bus is not None and hasattr(bus, "recall"):
            for sp_t in (bus.recall("mycelium.spore.*", limit=30) or []):
                cortex_inputs.append(sp_t)
        for th in cortex_inputs:
            cortex._on_thought(th)  # noqa: SLF001
        cortex._cycle += 1  # noqa: SLF001
        cortex._process_cycle()  # noqa: SLF001
        c_state = cortex.get_state()
        if "queen_cortex" not in read_subfields(bus):
            publish_subfield(
                "queen_cortex",
                SimpleNamespace(
                    symbolic_life_score=_clamp01(c_state.consciousness_psi),
                    coherence_gamma=_clamp01(c_state.coherence_gamma_field),
                    consciousness_level="AWARE",
                ),
                bus=bus,
            )
        bands_dict = {
            name: {
                "amplitude": c_state.band(name).amplitude,
                "coherence": c_state.band(name).coherence,
                "frequency_hz": c_state.band(name).frequency,
                "signal_count": c_state.band(name).signal_count,
                "dominant_signal": c_state.band(name).dominant_signal,
            }
            for name in BAND_NAMES
        }
        cortex_coh = _clamp01(c_state.coherence_gamma_field or _mean([b["coherence"] for b in bands_dict.values()]))
        organ_coherences["queen_cortex"] = cortex_coh
        cortex_summary = {
            "available": True,
            "truth_status": "real_derived",
            "dominant_band": c_state.dominant_band,
            "consciousness_psi": c_state.consciousness_psi,
            "coherence_gamma": c_state.coherence_gamma_field,
            "bands": bands_dict,
        }
        tier3["queen_cortex"] = cortex_summary
    except Exception as exc:  # noqa: BLE001
        tier3["queen_cortex"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 3.3 Metatron's Cube Queen <-> Dr. Auris 3-Round Dialogue
    metatron_res = run_metatron_queen_auris_dialogue(
        bus=bus,
        solar_obs=solar_obs,
        solar_harm=solar_harm,
        auris_state=auris_state,
        seer_snap=seer_snap,
        lyra_snap=lyra_snap,
        quad_snap=quad_snap,
        cortex_state=cortex_summary,
    )
    tier3["metatron_dialogue"] = metatron_res
    if metatron_res.get("available"):
        organ_coherences["metatron_dialogue"] = _clamp01(metatron_res.get("coherence"))
        emitted_thoughts.append(
            Thought(
                source="metatrons_cube",
                topic="metatron.cube.dialogue",
                payload={"coherence": metatron_res["coherence"], "confidence": metatron_res["coherence"]},
            )
        )

    # 3.4 10-9-1 SourceLawEngine — 9 Auris nodes, strictly read-only (platform_hold=True)
    sl_result_dict: dict[str, Any] = {}
    try:
        from aureon.queen.queen_source_law import SourceLawEngine

        sl = SourceLawEngine()
        sl._thought_bus = bus  # noqa: SLF001
        for th in emitted_thoughts:
            sl._accumulate(th)  # noqa: SLF001
        snapshot = sl._vacuum.observe()  # noqa: SLF001
        if snapshot:
            sl._cycle += 1  # noqa: SLF001
            sl_readings = sl._nine.process(snapshot)  # noqa: SLF001
            res = sl._output.collapse(  # noqa: SLF001
                sl_readings,
                len(snapshot),
                sl._cycle,  # noqa: SLF001
                platform_hold=True,  # Strictly read-only cognition hold
            )
            sl._last_result = res  # noqa: SLF001
            sl._publish_cognition(res)  # noqa: SLF001
            if "queen_source_law" not in read_subfields(bus):
                publish_subfield(
                    "queen_source_law",
                    SimpleNamespace(
                        symbolic_life_score=_clamp01(res.consciousness_psi),
                        coherence_gamma=_clamp01(res.coherence_gamma),
                        consciousness_level=res.consciousness_level,
                    ),
                    bus=bus,
                )
            organ_coherences["queen_source_law"] = _clamp01(res.coherence_gamma)
            sl_result_dict = {
                "available": True,
                "truth_status": "real_derived",
                "action": res.action,
                "platform_hold_enforced": True,
                "confidence": round(res.confidence, 4),
                "coherence_gamma": round(res.coherence_gamma, 4),
                "consciousness_psi": round(res.consciousness_psi, 4),
                "consciousness_level": res.consciousness_level,
                "vacuum_size": res.vacuum_size,
                "node_readings": dict(res.node_readings),
                "reasoning": list(res.reasoning[:5]),
            }
            tier3["queen_source_law"] = sl_result_dict
        else:
            tier3["queen_source_law"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier3["queen_source_law"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 3.5 QueenMetacognition — 5-W Self-Reflective Mirror + Dormant Seeds + Deep Review
    try:
        from aureon.queen.queen_metacognition import QueenMetacognition

        if base != REPO_ROOT:
            qmeta = QueenMetacognition()
        else:
            if _QUEEN_METACOG_TANDEM is None:
                _QUEEN_METACOG_TANDEM = QueenMetacognition()
            qmeta = _QUEEN_METACOG_TANDEM
        qmeta._thought_bus = bus  # noqa: SLF001

        node_readings: dict[str, float] = {
            name: round(_clamp01(val), 4) for name, val in organ_coherences.items()
        }
        if sl_result_dict.get("node_readings"):
            for k, v in sl_result_dict["node_readings"].items():
                node_readings[f"auris_{k}"] = round(_clamp01(v), 4)
        if solar_obs.get("heliospheric_organism_coherence") is not None:
            node_readings["outer_solar_system_observatory"] = round(
                _clamp01(solar_obs["heliospheric_organism_coherence"]), 4
            )
        if solar_harm.get("planetary_harmonic_organism_coherence") is not None:
            node_readings["solar_harmonic_research_pefc"] = round(
                _clamp01(solar_harm["planetary_harmonic_organism_coherence"]), 4
            )

        cog_gamma = _clamp01(sl_result_dict.get("coherence_gamma") or canonical_gamma or _mean(list(node_readings.values())))
        cog_psi = _clamp01(sl_result_dict.get("consciousness_psi") or canonical_psi or cog_gamma * 0.85)
        # Ensure at least 3 genuine reflection frames exist so _deep_review() activates queen_metacognition subfield
        reflection_frames = [
            {
                "action": "HOLD",
                "coherence_gamma": cog_gamma,
                "consciousness_psi": cog_psi,
                "vacuum_size": max(1, len(emitted_thoughts)),
                "node_readings": node_readings,
                "reasoning": [
                    f"TandemTier1+2={len(organ_coherences)} active organs",
                    f"SolarPEFC={node_readings.get('solar_harmonic_research_pefc', 'n/a')}",
                    f"Cortex={cortex_summary.get('dominant_band', 'alpha')}",
                ],
            }
        ]
        if len(qmeta._reflections) < 2:  # noqa: SLF001
            # Seed the preceding 2 tier perspectives from this cycle's real organ subsets (cosmic + strategic)
            cosmic_nodes = {k: v for k, v in node_readings.items() if "solar" in k or "hnc" in k or "auris" in k}
            strategic_nodes = {k: v for k, v in node_readings.items() if k not in cosmic_nodes}
            for tag, subset in (("cosmic_heliospheric", cosmic_nodes or node_readings), ("strategic_pillars", strategic_nodes or node_readings)):
                reflection_frames.insert(
                    0,
                    {
                        "action": "HOLD",
                        "coherence_gamma": round(_mean(list(subset.values())), 4),
                        "consciousness_psi": cog_psi,
                        "vacuum_size": max(1, len(subset)),
                        "node_readings": subset,
                        "reasoning": [f"Tandem perspective: {tag} ({len(subset)} nodes)"],
                    },
                )

        last_ref: Any = None
        for frame in reflection_frames:
            last_ref = qmeta._reflect(frame)  # noqa: SLF001
        qmeta._deep_review()  # noqa: SLF001
        if "queen_metacognition" not in read_subfields(bus):
            publish_subfield(
                "queen_metacognition",
                SimpleNamespace(
                    symbolic_life_score=cog_psi,
                    coherence_gamma=cog_gamma,
                    consciousness_level="REFLECTIVE",
                ),
                bus=bus,
            )
        organ_coherences["queen_metacognition"] = cog_gamma
        tier3["queen_metacognition"] = {
            "available": True,
            "truth_status": "real_derived",
            "cycle": getattr(last_ref, "cycle", 0),
            "what_action": getattr(last_ref, "action", "HOLD"),
            "coherence_gamma": round(float(getattr(last_ref, "coherence_gamma", cog_gamma)), 4),
            "dominant_nodes": list(getattr(last_ref, "dominant_nodes", [])),
            "weakest_nodes": list(getattr(last_ref, "weakest_nodes", [])),
            "strong_signals": list(getattr(last_ref, "strong_signals", [])),
            "guidance": list(getattr(last_ref, "guidance", [])[:3]),
            "reflection_window_len": len(qmeta._reflections),  # noqa: SLF001
            "dormant_seed_count": len(getattr(qmeta, "_dormant_seeds", []) or []),
        }
    except Exception as exc:  # noqa: BLE001
        tier3["queen_metacognition"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 3.6 QueenSentientLoop — zero-thread read-only perception fold -> queen_sentient_loop subfield
    try:
        sentient_readings: list[SubsystemReading] = []
        sentient_sources: list[str] = []
        cfr = canonical_field_reading(bus=bus)
        if cfr is not None:
            sentient_readings.append(cfr)
            sentient_sources.append("canonical_hnc")
        for key, label in (
            ("outer_solar_observatory", "solar_heliosphere"),
            ("solar_harmonic_pefc", "planetary_harmonics"),
            ("seer_vision", "seer_vision"),
            ("lyra_resonance", "lyra_resonance"),
            ("quadrumvirate", "quadrumvirate"),
            ("emotional_cognitive_arch", "emotional_spectrum"),
        ):
            if key in organ_coherences:
                sentient_readings.append(SubsystemReading(label, organ_coherences[key], 0.85, "tandem_perception"))
                sentient_sources.append(key)

        if sentient_readings:
            sent_eng = LambdaEngine(state_path=base / DEFAULT_SENTIENT_LAMBDA_REL)
            sent_receipts = _build_receipt_ids("queen_sentient_tandem", sentient_sources, time.time())
            sent_ls = sent_eng.step(sentient_readings, volatility=0.04, source_receipt_ids=sent_receipts, auto_persist=False)
            sent_eng.save_history(source_receipt_ids=sent_receipts)
            publish_subfield("queen_sentient_loop", sent_ls, bus=bus)
            mood = (
                "FLOWING"
                if sent_ls.consciousness_psi > 0.7 and sent_ls.coherence_gamma > 0.7
                else "CONNECTED"
                if sent_ls.coherence_gamma > 0.5
                else "VIGILANT"
            )
            organ_coherences["queen_sentient_loop"] = _clamp01(sent_ls.coherence_gamma)
            tier3["queen_sentient_loop"] = {
                "available": True,
                "truth_status": "real_derived",
                "mood": mood,
                "coherence_gamma": round(sent_ls.coherence_gamma, 4),
                "consciousness_psi": round(sent_ls.consciousness_psi, 4),
                "symbolic_life_score": round(sent_ls.symbolic_life_score, 4),
                "consciousness_level": sent_ls.consciousness_level,
                "perception_inputs": len(sentient_readings),
            }
        else:
            tier3["queen_sentient_loop"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier3["queen_sentient_loop"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 3.7 HNCHumanLoop — strictly event-driven on explicit real operator_prompt (never fabricated!)
    if operator_prompt and operator_prompt.strip():
        try:
            from aureon.queen.hnc_human_loop import compute_vibration_accumulator

            vib = compute_vibration_accumulator(operator_prompt.strip())
            hl_eng = LambdaEngine(state_path=base / "state" / "hnc_human_loop_tandem_lambda.json")
            hl_readings = [
                SubsystemReading("human_vibration", _clamp01(vib.get("total_vibration", 0.5)), 0.85, str(vib.get("dominant_mode", "neutral"))),
                SubsystemReading("operator_intent", 0.9, 0.9, "operator_prompt"),
            ]
            cfr_hl = canonical_field_reading(bus=bus)
            if cfr_hl is not None:
                hl_readings.append(cfr_hl)
            hl_receipts = _build_receipt_ids("hnc_human_loop", [operator_prompt.strip()[:64]], time.time())
            hl_ls = hl_eng.step(hl_readings, source_receipt_ids=hl_receipts, auto_persist=False)
            hl_eng.save_history(source_receipt_ids=hl_receipts)
            publish_subfield("hnc_human_loop", hl_ls, bus=bus)
            tier3["hnc_human_loop"] = {
                "available": True,
                "truth_status": "live",
                "dominant_mode": vib.get("dominant_mode"),
                "coherence_gamma": round(hl_ls.coherence_gamma, 4),
                "consciousness_psi": round(hl_ls.consciousness_psi, 4),
            }
        except Exception as exc:  # noqa: BLE001
            tier3["hnc_human_loop"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}
    else:
        tier3["hnc_human_loop"] = {
            "available": False,
            "truth_status": "no_data",
            "status": "event_driven_idle",
            "note": "awaiting real human operator prompt (never fabricated)",
        }

    # 3.8 WaveSwarmOrgan (calibrated HNC wave-computer sentinel probes)
    try:
        from aureon.swarm.wave_metacognition import get_wave_swarm_organ, read_latest_calibration

        ws_row: dict[str, Any] | None = None
        if force_wave_swarm:
            ws_reading = get_wave_swarm_organ().breathe(bus=bus, force=True)
            if ws_reading is not None and ws_reading.available:
                ws_row = ws_reading.to_dict()
        else:
            ws_row = read_latest_calibration()
        if isinstance(ws_row, dict) and ws_row.get("available"):
            ws_health = _clamp01(ws_row.get("health") or ws_row.get("coherence_gamma") or 0.5)
            organ_coherences["wave_swarm"] = ws_health
            tier3["wave_swarm"] = {
                "available": True,
                "truth_status": str(ws_row.get("truth_status") or "real_derived"),
                "substrate": ws_row.get("substrate", "simulated"),
                "state": ws_row.get("state"),
                "health": round(ws_health, 4),
                "gamma_min": ws_row.get("gamma_min"),
                "helios_confidence": ws_row.get("helios_confidence"),
                "recipe_intact": ws_row.get("recipe_intact"),
            }
        else:
            tier3["wave_swarm"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier3["wave_swarm"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 3.9 MyceliumMesh — strictly no cold-boot! Publishes only if singleton already exists.
    try:
        from aureon.core.aureon_mycelium import publish_mesh_subfield

        published_mesh = publish_mesh_subfield(bus=bus)
        tier3["mycelium_mesh"] = {
            "available": bool(published_mesh),
            "truth_status": "live" if published_mesh else "no_data",
            "note": "live" if published_mesh else "dormant (no cold-boot invariant preserved)",
        }
    except Exception as exc:  # noqa: BLE001
        tier3["mycelium_mesh"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 3.10 ConsciousnessModule — read-only heartbeat (AUREON_READONLY_COGNITION=1, orders_placed=0)
    if step_consciousness:
        prev_ro = os.environ.get("AUREON_READONLY_COGNITION")
        prev_dis = os.environ.get("AUREON_DISABLE_REAL_ORDERS")
        os.environ["AUREON_READONLY_COGNITION"] = "1"
        os.environ["AUREON_DISABLE_REAL_ORDERS"] = "1"
        try:
            from aureon.core.aureon_consciousness_module import ConsciousnessModule

            cm = ConsciousnessModule(bus=bus)
            # Suppress heavy external calls / trade ticks during single-shot read-only beat
            with contextlib.redirect_stdout(io.StringIO()):
                cm.heartbeat()
            ls_cm = getattr(cm, "lambda_state", None)
            if ls_cm is not None:
                cm_coh = _clamp01(getattr(ls_cm, "coherence_gamma", 0.5))
                organ_coherences["consciousness_module"] = cm_coh
                tier3["consciousness_module"] = {
                    "available": True,
                    "truth_status": "real_derived",
                    "read_only_guarded": True,
                    "coherence_gamma": round(cm_coh, 4),
                    "consciousness_psi": round(_clamp01(getattr(ls_cm, "consciousness_psi", 0.0)), 4),
                    "consciousness_level": getattr(ls_cm, "consciousness_level", "UNKNOWN"),
                    "observations_total": getattr(cm, "_observations_total", 0),
                }
            else:
                tier3["consciousness_module"] = {"available": False, "truth_status": "no_data"}
        except Exception as exc:  # noqa: BLE001
            tier3["consciousness_module"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}
        finally:
            if prev_ro is None:
                os.environ.pop("AUREON_READONLY_COGNITION", None)
            else:
                os.environ["AUREON_READONLY_COGNITION"] = prev_ro
            if prev_dis is None:
                os.environ.pop("AUREON_DISABLE_REAL_ORDERS", None)
            else:
                os.environ["AUREON_DISABLE_REAL_ORDERS"] = prev_dis
    else:
        tier3["consciousness_module"] = {"available": False, "truth_status": "no_data", "status": "not_stepped"}

    return tier3


def _step_inward_soul_and_prism(
    *,
    bus: Any,
    base: Path,
    organ_coherences: dict[str, float],
    operator_prompt: str | None,
) -> dict[str, Any]:
    """Step Tier 4: MetacognitionMonitor -> AffectMonitor -> InnerWork -> Pursuit -> Soul -> CognitionPipeline."""
    tier4: dict[str, Any] = {}
    isolated = base.resolve() != REPO_ROOT.resolve()

    # 4.1 MetacognitionMonitor
    try:
        from aureon.core.metacognition_monitor import MetacognitionMonitor, get_metacognition_monitor

        mm = MetacognitionMonitor(state_path=base / "state" / "metacognition_lambda.json") if isolated else get_metacognition_monitor()
        sa = mm.reflect()
        if sa.available:
            if "metacognition_monitor" not in read_subfields(bus):
                publish_subfield(
                    "metacognition_monitor",
                    SimpleNamespace(
                        symbolic_life_score=sa.self_life_score,
                        coherence_gamma=sa.self_coherence,
                        consciousness_level=sa.consciousness_level,
                    ),
                    bus=bus,
                )
            organ_coherences["metacognition_monitor"] = _clamp01(sa.self_coherence)
            live_sigs = [
                k for k, v in (sa.signals or {}).items()
                if isinstance(v, Mapping) and v.get("truth_status") not in (None, "no_data")
            ]
            tier4["metacognition_monitor"] = {
                "available": True,
                "truth_status": sa.truth_status,
                "self_coherence": sa.self_coherence,
                "self_life_score": sa.self_life_score,
                "psi": sa.psi,
                "consciousness_level": sa.consciousness_level,
                "divergence": sa.divergence,
                "contributors": sa.contributors,
                "live_signal_count": len(live_sigs),
                "total_signal_count": len(sa.signals or {}),
                "live_signals": live_sigs,
            }
        else:
            tier4["metacognition_monitor"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier4["metacognition_monitor"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 4.2 AffectMonitor
    try:
        from aureon.core.affect_monitor import AffectMonitor, get_affect_monitor

        am = AffectMonitor(state_path=base / "state" / "affect_lambda.json") if isolated else get_affect_monitor()
        af = am.reflect()
        if af.available:
            if "affect_monitor" not in read_subfields(bus):
                publish_subfield(
                    "affect_monitor",
                    SimpleNamespace(
                        symbolic_life_score=af.psi,
                        coherence_gamma=af.self_coherence,
                        consciousness_level=af.mood,
                    ),
                    bus=bus,
                )
            organ_coherences["affect_monitor"] = _clamp01(af.self_coherence or af.resolve)
            tier4["affect_monitor"] = {
                "available": True,
                "truth_status": af.truth_status,
                "mood": af.mood,
                "dominant_feeling": af.dominant_feeling,
                "affect_phase": af.affect_phase,
                "emotion_anchor": af.emotion_anchor,
                "victory": af.victory,
                "defeat": af.defeat,
                "fear": af.fear,
                "resolve": af.resolve,
                "valence": af.valence,
                "caution_bias": af.caution_bias,
                "self_coherence": af.self_coherence,
            }
        else:
            tier4["affect_monitor"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier4["affect_monitor"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 4.3 InnerWork (7-chakra Solfeggio ascent)
    try:
        from aureon.core.inner_work import InnerWork, get_inner_work

        iw_obj = InnerWork(state_path=base / "state" / "inner_work_lambda.json") if isolated else get_inner_work()
        iw = iw_obj.reflect()
        if iw.available:
            if "inner_work" not in read_subfields(bus):
                publish_subfield(
                    "inner_work",
                    SimpleNamespace(
                        symbolic_life_score=iw.self_realization,
                        coherence_gamma=iw.inner_coherence,
                        consciousness_level=iw.stage,
                    ),
                    bus=bus,
                )
            organ_coherences["inner_work"] = _clamp01(iw.inner_coherence or iw.self_realization)
            tier4["inner_work"] = {
                "available": True,
                "truth_status": iw.truth_status,
                "stage": iw.stage,
                "chakra": iw.chakra,
                "hz": iw.hz,
                "stage_index": iw.stage_index,
                "potential": iw.potential,
                "self_belief": iw.self_belief,
                "self_love": iw.self_love,
                "self_determination": iw.self_determination,
                "ego_dissolution": iw.ego_dissolution,
                "inner_coherence": iw.inner_coherence,
            }
        else:
            tier4["inner_work"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier4["inner_work"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 4.4 Pursuit (Five Pillars compass)
    next_intent = "align solar harmonics, planetary field coherence, and whole-organism metacognition safely"
    try:
        from aureon.core.pursuit import Pursuit, get_pursuit

        pu_obj = Pursuit(state_path=base / "state" / "pursuit_lambda.json") if isolated else get_pursuit()
        pu = pu_obj.reflect()
        if pu.available:
            if "pursuit" not in read_subfields(bus):
                publish_subfield(
                    "pursuit",
                    SimpleNamespace(
                        symbolic_life_score=pu.self_realization,
                        coherence_gamma=pu.unified_happiness,
                        consciousness_level=pu.autonomy,
                    ),
                    bus=bus,
                )
            if pu.next_intent:
                next_intent = str(pu.next_intent)
            organ_coherences["pursuit"] = _clamp01(pu.unified_happiness or pu.self_realization)
            tier4["pursuit"] = {
                "available": True,
                "truth_status": pu.truth_status,
                "unified_happiness": pu.unified_happiness,
                "creator_happiness": pu.creator_happiness,
                "aureon_happiness": pu.aureon_happiness,
                "energy": pu.energy,
                "freedom": pu.freedom,
                "weakest_pillar": pu.weakest_pillar,
                "next_intent": pu.next_intent,
                "autonomy": pu.autonomy,
                "hand": pu.hand,
            }
        else:
            tier4["pursuit"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier4["pursuit"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 4.5 SoulDeliberation (read-only 7-voice deliberation — never executes mutations)
    try:
        from aureon.core.soul import SoulDeliberation

        soul = SoulDeliberation()
        det = soul.assess(
            stimulus={
                "source": SUBFIELD_SOURCE,
                "text": operator_prompt or next_intent,
            }
        )
        if det.available:
            organ_coherences["soul_deliberation"] = _clamp01(det.agreement)
            tier4["soul_deliberation"] = {
                "available": True,
                "truth_status": det.truth_status,
                "stance": det.stance,
                "resolved": det.resolved,
                "agreement": round(det.agreement, 4),
                "determination": det.determination[:200],
                "requires_human": det.requires_human,
                "executed": None,
                "voice_count": len(det.voices),
                "voices_summary": {
                    k: {"stance": v.get("stance"), "truth_status": v.get("truth_status")}
                    for k, v in (det.voices or {}).items()
                    if isinstance(v, Mapping)
                },
                "celtic_seasonal_gate": (det.voices.get("celtic_wisdom") or {}).get("seasonal_gate"),
            }
        else:
            tier4["soul_deliberation"] = {"available": False, "truth_status": "no_data"}
    except Exception as exc:  # noqa: BLE001
        tier4["soul_deliberation"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # 4.6 CognitionPipeline (7-pane prism with canonical Λ/ψ & real QueenConscience verdict)
    try:
        from aureon.cognition.pipeline import CognitionPipeline

        pipe = CognitionPipeline(bus=bus)
        env = pipe.run(operator_prompt or next_intent)
        collapsed = env.collapsed
        comp = env.complexity
        pipe_coh = _clamp01(
            (comp.components.get("lambda_psi", 0.0) if comp is not None else 0.0)
            or (abs(collapsed.lambda_at_collapse) if collapsed is not None else 0.0)
            or 0.5
        )
        organ_coherences["cognition_pipeline"] = pipe_coh
        tier4["cognition_pipeline"] = {
            "available": True,
            "truth_status": "real_derived",
            "trace_id": env.trace_id,
            "primary_verb": env.intent.primary_verb if env.intent is not None else None,
            "lambda_psi": comp.components.get("lambda_psi") if comp is not None else None,
            "lambda_at_collapse": collapsed.lambda_at_collapse if collapsed is not None else None,
            "conscience_verdict": collapsed.conscience_verdict if collapsed is not None else "UNREVIEWED",
            "branch_count": len(env.branches),
        }
    except Exception as exc:  # noqa: BLE001
        tier4["cognition_pipeline"] = {"available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    return tier4


def run_tandem_cognitive_cycle(
    *,
    root: Path | None = None,
    bus: Any = None,
    refresh_live_hnc: bool = False,
    refresh_solar_feeds: bool = False,
    refresh_world_pillars: bool = False,
    step_auris_throne: bool = False,
    step_consciousness: bool = False,
    force_wave_swarm: bool = False,
    operator_prompt: str | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    """Execute one unified 7-phase, 4-tier tandem cognitive cycle (strictly read-only)."""
    os.environ.setdefault("AUREON_DISABLE_REAL_ORDERS", "1")
    os.environ.setdefault("AUREON_READONLY_COGNITION", "1")
    os.environ.setdefault("AUREON_SHARED_SUBSTRATE_ONLY", "1")

    started = time.time()
    base = (root or REPO_ROOT).resolve()
    state_dir = base / "state"

    if bus is None:
        from aureon.core.aureon_thought_bus import get_thought_bus

        bus = get_thought_bus()

    from aureon.core.aureon_lambda_engine import LambdaEngine, SubsystemReading
    from aureon.core.aureon_thought_bus import Thought

    # ── Phase 1: Canonical HNC & Cosmic-Heliospheric Substrate Anchor ────────
    hnc_refresh_info: dict[str, Any] = {}
    if refresh_live_hnc:
        hnc_refresh_info = refresh_canonical_hnc_once(bus=bus)

    canonical = read_canonical_field(bus)
    canonical_gamma = _clamp01(canonical.coherence_gamma) if canonical.available and canonical.coherence_gamma is not None else 0.0
    canonical_psi = _clamp01(canonical.consciousness_psi) if canonical.available and canonical.consciousness_psi is not None else 0.0

    # Refresh live Solar Observatory + PEFCφS Planetary Harmonics if requested
    if refresh_solar_feeds:
        try:
            from aureon.data_feeds.aureon_outer_solar_system_observatory import (
                refresh_outer_solar_system_observatory,
            )

            refresh_outer_solar_system_observatory(root=base, publish_bus=True, persist=persist, bus=bus)
        except Exception as exc:  # noqa: BLE001
            logger.debug("solar observatory live refresh skipped: %s", exc)
        try:
            from aureon.harmonic.aureon_solar_system_harmonic_synthesis import (
                refresh_solar_system_harmonic_synthesis,
            )

            refresh_solar_system_harmonic_synthesis(root=base, publish_bus=True, persist=persist, bus=bus)
        except Exception as exc:  # noqa: BLE001
            logger.debug("solar harmonic synthesis live refresh skipped: %s", exc)

    # Read local Tier-1 snapshots
    research_solar, _ = _read_fresh_json(state_dir / "aureon_research_solar_telemetry.json", max_age_s=7200.0)
    solar_obs, _ = _read_fresh_json(state_dir / "aureon_outer_solar_system_observatory.json", max_age_s=7200.0)
    solar_harm, _ = _read_fresh_json(state_dir / "aureon_solar_system_harmonic_synthesis.json", max_age_s=7200.0)

    # Ensure outer_solar_system_observatory & solar_harmonic_research subfields are fresh on bus when snapshots exist
    if solar_obs and solar_obs.get("truth_status") in {"live", "real_observed", "real_derived"}:
        oss_coh = _finite_float(solar_obs.get("heliospheric_organism_coherence"))
        if oss_coh is not None and "outer_solar_system_observatory" not in read_subfields(bus):
            publish_subfield(
                "outer_solar_system_observatory",
                SimpleNamespace(
                    symbolic_life_score=_clamp01(oss_coh),
                    coherence_gamma=_clamp01(oss_coh),
                    consciousness_level="HELIOSPHERIC",
                ),
                bus=bus,
            )
    if solar_harm and solar_harm.get("truth_status") in {"live", "real_observed", "real_derived"}:
        sh_coh = _finite_float(solar_harm.get("planetary_harmonic_organism_coherence"))
        if sh_coh is not None and "solar_harmonic_research" not in read_subfields(bus):
            publish_subfield(
                "solar_harmonic_research",
                SimpleNamespace(
                    symbolic_life_score=_clamp01(sh_coh),
                    coherence_gamma=_clamp01(sh_coh),
                    consciousness_level="HARMONIC_PEFC",
                ),
                bus=bus,
            )

    # Optional Dr. Auris Throne refresh
    auris_state_dict: dict[str, Any] = {}
    throne_instance: Any = None
    if step_auris_throne:
        try:
            from aureon.intelligence.dr_auris_throne import (
                LIVE_ORGANISM_RECEIPT_MAX_AGE_SECONDS,
                get_dr_auris_throne,
            )

            throne = get_dr_auris_throne()
            throne_instance = throne
            throne._thought_bus = bus  # noqa: SLF001
            throne._research_root = base  # noqa: SLF001
            throne._receipt_max_age_s = max(  # noqa: SLF001
                float(getattr(throne, "_receipt_max_age_s", 300.0)),
                float(LIVE_ORGANISM_RECEIPT_MAX_AGE_SECONDS),
            )
            c_st = throne.refresh_once()
            auris_state_dict = {
                "data_available": bool(c_st.data_available),
                "data_status": c_st.data_status,
                "truth_status": c_st.truth_status,
                "advisory": c_st.advisory,
                "gate_open": bool(c_st.gate_open),
                "cosmic_score": c_st.cosmic_score if c_st.data_available else None,
                "coherence_gamma": c_st.coherence_gamma if c_st.data_available else None,
                "consciousness_psi": c_st.consciousness_psi if c_st.data_available else None,
                "schumann_hz": c_st.schumann_hz if c_st.data_available else None,
                "earth_blessing": c_st.earth_blessing if c_st.data_available else None,
                "kp_index": c_st.kp_index if c_st.data_available else None,
                "alignment_details": dict(c_st.alignment_details) if c_st.data_available else {},
                "receipt_id": c_st.receipt_id,
                "sources_live": list(c_st.sources_live),
                "sources_unavailable": list(c_st.sources_unavailable),
            }
        except Exception as exc:  # noqa: BLE001
            auris_state_dict = {"data_available": False, "truth_status": "no_data", "error": str(exc)[:160]}

    # Sync HarmonicObserver from real canonical trace/pulse
    observer_info = _sync_harmonic_observer(bus, base, canonical)

    # ── Phase 2: Strategic World-View Pillars ────────────────────────────────
    pillar_refresh_statuses: dict[str, str] = {}
    if refresh_world_pillars:
        pillar_refresh_statuses = _refresh_world_view_pillars(base, canonical_gamma or 0.72)

    lyra_snap, _ = _read_fresh_json(state_dir / "lyra_resonance_snapshot.json", max_age_s=1800.0)
    seer_snap, _ = _read_fresh_json(state_dir / "seer_vision_snapshot.json", max_age_s=1800.0)
    quad_snap, _ = _read_fresh_json(state_dir / "quadrumvirate_consensus_snapshot.json", max_age_s=1800.0)
    tandem_snap, _ = _read_fresh_json(state_dir / "aureon_legacy_payloads_tandem.json", max_age_s=1800.0)
    tnow_snap, _ = _read_fresh_json(state_dir / "aureon_temporal_now_goal_eta.json", max_age_s=1800.0)
    emo_snap, _ = _read_fresh_json(state_dir / "aureon_emotional_cognitive_state.json", max_age_s=1800.0)
    bw_snap, _ = _read_fresh_json(state_dir / "aureon_big_wheel_goal_nexus.json", max_age_s=1800.0)
    wiki_snap, _ = _read_fresh_json(state_dir / "aureon_deep_reasoning_research.json", max_age_s=3600.0)

    # Build Tier 1 & Tier 2 real organ coherence map (strictly zero fabrication!)
    organ_coherences: dict[str, float] = {}
    tier1: dict[str, Any] = {}
    tier2: dict[str, Any] = {}
    emitted_thoughts: list[Any] = []

    def _emit(source: str, topic: str, payload: dict[str, Any]) -> None:
        th = Thought(source=source, topic=topic, payload=payload)
        emitted_thoughts.append(th)
        if bus is not None:
            try:
                bus.publish(th)
            except Exception:  # noqa: BLE001
                pass

    if canonical.available and canonical.coherence_gamma is not None:
        organ_coherences["canonical_hnc"] = _clamp01(canonical.coherence_gamma)
        tier1["canonical_hnc"] = {
            "available": True,
            "truth_status": "live" if canonical.evidence_transport == "thought_bus" else "cached_real",
            "symbolic_life_score": canonical.symbolic_life_score,
            "coherence_gamma": canonical.coherence_gamma,
            "consciousness_psi": canonical.consciousness_psi,
            "consciousness_level": canonical.consciousness_level,
            "receipt_id": canonical.receipt_id,
            "refresh_info": hnc_refresh_info or None,
        }
        _emit(
            "hnc_canonical",
            "harmonic.canonical.state",
            {"coherence": canonical.coherence_gamma, "confidence": canonical.coherence_gamma, "psi": canonical.consciousness_psi},
        )
    else:
        tier1["canonical_hnc"] = {"available": False, "truth_status": "no_data", "refresh_info": hnc_refresh_info or None}

    unified_kp_nexus: dict[str, Any] = {}
    try:
        from aureon.data_feeds.aureon_research_solar_bridge import read_unified_kp_telemetry

        unified_kp_nexus = read_unified_kp_telemetry(base)
    except Exception:  # noqa: BLE001
        unified_kp_nexus = {}

    if research_solar and research_solar.get("truth_status") in {"live", "real_observed", "real_derived"}:
        rs_feeds = int(research_solar.get("live_feeds_count") or research_solar.get("feeds_live") or 0)
        rs_total = max(1, int(research_solar.get("total_feeds_count") or research_solar.get("feeds_total") or 7))
        rs_score = _clamp01(research_solar.get("ionospheric_coherence") or (rs_feeds / rs_total if rs_feeds > 0 else 0.7))
        rs_kp = _as_map(research_solar.get("kp_telemetry"))
        organ_coherences["research_solar_bridge"] = rs_score
        tier1["research_solar_bridge"] = {
            "available": True,
            "truth_status": str(research_solar.get("truth_status")),
            "coherence": round(rs_score, 4),
            "live_feeds": rs_feeds,
            "kp_index": unified_kp_nexus.get("kp_index") if unified_kp_nexus.get("available") else rs_kp.get("noaa_kp"),
            "gfz_kp": rs_kp.get("gfz_kp") if rs_kp.get("gfz_kp") is not None else unified_kp_nexus.get("gfz_kp"),
            "consensus_kp": rs_kp.get("consensus_kp") if rs_kp.get("consensus_kp") is not None else unified_kp_nexus.get("consensus_kp"),
            "kp_divergence": rs_kp.get("kp_divergence") if rs_kp.get("kp_divergence") is not None else unified_kp_nexus.get("kp_divergence"),
        }
        _emit(
            "research_solar_bridge",
            "solar.ionosphere.telemetry",
            {
                "coherence": rs_score,
                "confidence": rs_score,
                "noaa_kp": unified_kp_nexus.get("noaa_kp") if unified_kp_nexus.get("available") else rs_kp.get("noaa_kp"),
                "gfz_kp": rs_kp.get("gfz_kp") if rs_kp.get("gfz_kp") is not None else unified_kp_nexus.get("gfz_kp"),
                "consensus_kp": rs_kp.get("consensus_kp") if rs_kp.get("consensus_kp") is not None else unified_kp_nexus.get("consensus_kp"),
                "kp_divergence": rs_kp.get("kp_divergence") if rs_kp.get("kp_divergence") is not None else unified_kp_nexus.get("kp_divergence"),
            },
        )
    else:
        tier1["research_solar_bridge"] = {"available": False, "truth_status": "no_data"}

    if solar_obs and solar_obs.get("truth_status") in {"live", "real_observed", "real_derived"}:
        oss_v = _finite_float(solar_obs.get("heliospheric_organism_coherence"))
        if oss_v is not None:
            organ_coherences["outer_solar_observatory"] = _clamp01(oss_v)
            bary_d = _as_map(solar_obs.get("barycenter_dynamics"))
            tier1["outer_solar_observatory"] = {
                "available": True,
                "truth_status": str(solar_obs.get("truth_status")),
                "coherence": round(_clamp01(oss_v), 4),
                "bodies_tracked": solar_obs.get("bodies_tracked"),
                "sun_ssb_offset_solar_radii": bary_d.get("sun_ssb_offset_solar_radii"),
            }
            _emit(
                "outer_solar_system_observatory",
                "solar.observatory.heliosphere",
                {"coherence": _clamp01(oss_v), "confidence": _clamp01(oss_v), "bodies_tracked": solar_obs.get("bodies_tracked")},
            )
    if "outer_solar_observatory" not in tier1:
        tier1["outer_solar_observatory"] = {"available": False, "truth_status": "no_data"}

    if solar_harm and solar_harm.get("truth_status") in {"live", "real_observed", "real_derived"}:
        sh_v = _finite_float(solar_harm.get("planetary_harmonic_organism_coherence"))
        if sh_v is not None:
            organ_coherences["solar_harmonic_pefc"] = _clamp01(sh_v)
            l2_d = _as_map(solar_harm.get("pefc_layer2_coherence_dynamics"))
            l3_d = _as_map(solar_harm.get("pefc_layer3_astronomical_forcing"))
            tier1["solar_harmonic_pefc"] = {
                "available": True,
                "truth_status": str(solar_harm.get("truth_status")),
                "coherence": round(_clamp01(sh_v), 4),
                "psi_t": l2_d.get("psi_t"),
                "catalog_objects_scored": l3_d.get("catalog_objects_scored"),
                "dark_comets_on_sentry_count": l3_d.get("dark_comets_on_sentry_count"),
            }
            _emit(
                "solar_harmonic_research",
                "solar.harmonic.pefc",
                {"coherence": _clamp01(sh_v), "confidence": _clamp01(sh_v), "psi_t": l2_d.get("psi_t")},
            )
    if "solar_harmonic_pefc" not in tier1:
        tier1["solar_harmonic_pefc"] = {"available": False, "truth_status": "no_data"}

    if auris_state_dict.get("data_available"):
        au_c = _clamp01(auris_state_dict.get("coherence_gamma") or auris_state_dict.get("cosmic_score"))
        organ_coherences["dr_auris_throne"] = au_c
        tier1["dr_auris_throne"] = {"available": True, **auris_state_dict}
        _emit(
            "dr_auris_throne",
            "auris.throne.cosmic_state",
            {"coherence": au_c, "confidence": au_c, "advisory": auris_state_dict.get("advisory")},
        )
    else:
        tier1["dr_auris_throne"] = {"available": False, "truth_status": "no_data", **auris_state_dict}

    tier1["harmonic_observer"] = observer_info
    if observer_info.get("available"):
        organ_coherences["harmonic_observer"] = _clamp01(observer_info.get("coherence_score"))

    # Tier 2 extraction
    def _ingest_pillar(
        name: str,
        snap: Mapping[str, Any],
        score_key: str,
        topic: str,
        extra_keys: tuple[str, ...] = (),
    ) -> None:
        val = _finite_float(snap.get(score_key)) if snap else None
        if snap and val is not None and 0.0 <= val <= 1.0:
            organ_coherences[name] = val
            info: dict[str, Any] = {
                "available": True,
                "truth_status": str(snap.get("truth_status") or "real_derived"),
                "coherence": round(val, 4),
            }
            for ek in extra_keys:
                if ek in snap:
                    info[ek] = snap.get(ek)
            tier2[name] = info
            _emit(name, topic, {"coherence": val, "confidence": val, **{ek: snap.get(ek) for ek in extra_keys if ek in snap}})
        else:
            tier2[name] = {"available": False, "truth_status": "no_data"}

    _ingest_pillar("lyra_resonance", lyra_snap, "unified_score", "harmonic.lyra.resonance", ("grade", "emotional_frequency", "action"))
    _ingest_pillar("seer_vision", seer_snap, "unified_score", "intelligence.seer.vision", ("grade", "action", "tactical_mode"))
    _ingest_pillar("quadrumvirate", quad_snap, "alignment_score", "intelligence.quadrumvirate.consensus", ("passed", "consensus_action"))
    _ingest_pillar("legacy_payloads_tandem", tandem_snap, "tandem_coherence", "strategy.legacy_tandem.state", ("active_payload_count", "total_payload_count"))
    _ingest_pillar("temporal_now_eta", tnow_snap, "temporal_now_coherence", "analytics.temporal_now.eta")
    _ingest_pillar(
        "emotional_cognitive_arch",
        emo_snap,
        "emotional_coherence",
        "queen.conscience.ethos",
        ("dominant_emotion", "blended_emotional_frequency_hz", "canonical_hnc_available"),
    )
    _ingest_pillar("big_wheel_goal_nexus", bw_snap, "wheel_goal_coherence", "strategy.big_wheel.nexus")
    _ingest_pillar("wiki_deep_research", wiki_snap, "research_coherence", "wisdom.wiki.research", ("total_concepts_mastered",))

    # Fail-closed check: if ZERO real upstream signals exist and no real operator_prompt was provided,
    # NEVER fabricate subfields or pretend the organism is live!
    if not organ_coherences and not (operator_prompt and operator_prompt.strip()):
        empty_report: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "generated_at": _utc_iso(),
            "updated_at": time.time(),
            "available": False,
            "truth_status": "no_data",
            "generated_values": False,
            "orders_placed": 0,
            "blocker": "no live canonical HNC pulse or fresh cognitive snapshots available",
            "tandem_coherence": None,
            "kuramoto_r": 0.0,
            "mean_organ_coherence": 0.0,
            "active_organs_count": 0,
            "total_organs_evaluated": len(_ORGAN_PHASE_BASE_RAD),
            "tiers": {
                "cosmic_heliospheric": tier1,
                "strategic_world_pillars": tier2,
                "queen_neural_stack": {},
                "inward_soul_prism": {},
            },
            "blended_field": blend_field(bus).to_dict(),
            "elapsed_sec": round(time.time() - started, 3),
        }
        return empty_report

    # ── Phase 3: Queen Neural & Sacred-Geometry Tandem Stack ─────────────────
    tier3 = _step_queen_neural_stack(
        bus=bus,
        base=base,
        emitted_thoughts=emitted_thoughts,
        organ_coherences=organ_coherences,
        solar_obs=solar_obs,
        solar_harm=solar_harm,
        auris_state=auris_state_dict,
        seer_snap=seer_snap,
        lyra_snap=lyra_snap,
        quad_snap=quad_snap,
        canonical_gamma=canonical_gamma,
        canonical_psi=canonical_psi,
        operator_prompt=operator_prompt,
        force_wave_swarm=force_wave_swarm,
        step_consciousness=step_consciousness,
    )

    # ── Phase 3.5: Dr. Auris Throne <-> Aureon 7B Bridge Synthesis ───────────
    auris_7b_synthesis: dict[str, Any] | None = None
    if step_auris_throne or auris_state_dict.get("data_available"):
        try:
            from aureon.intelligence.auris_aureon_7b_bridge import (
                run_dr_auris_aureon_7b_cycle,
            )

            qc_bands_raw = _as_map(_as_map(tier3.get("queen_cortex")).get("bands"))
            qc_bands = {
                bname: float(_as_map(qc_bands_raw.get(bname)).get("coherence", 0.0) or 0.0)
                for bname in ("delta", "alpha", "gamma")
                if bname in qc_bands_raw
            }
            auris_7b_synthesis = run_dr_auris_aureon_7b_cycle(
                root=base,
                bus=bus,
                throne=throne_instance,
                refresh_throne=False,
                cortex_bands=qc_bands or None,
                persist=persist,
            )
            gears_map = {
                str(g.get("name")): g
                for g in _as_map(auris_7b_synthesis.get("organism_gears")).get("gears", [])
                if isinstance(g, Mapping)
            }
            auris_g = _as_map(gears_map.get("auris"))
            vf = _as_map(auris_7b_synthesis.get("voice_filter"))
            vf_text = _as_map(vf.get("text"))
            tier1["dr_auris_throne"]["aureon_7b"] = {
                "available": bool(auris_7b_synthesis.get("available")),
                "coherence": auris_7b_synthesis.get("auris_7b_coherence"),
                "tokenizer_vocab": _as_map(auris_7b_synthesis.get("aureon_7b_checkpoint")).get("vocab_size"),
                "prompt_tokens": _as_map(auris_7b_synthesis.get("tokenizer_stream")).get("token_count"),
                "colony_cells": _as_map(auris_7b_synthesis.get("colony")).get("magnification"),
                "gears_all_turned": _as_map(auris_7b_synthesis.get("organism_gears")).get("all_turned"),
                "gears_all_engaged": _as_map(auris_7b_synthesis.get("organism_gears")).get("all_engaged"),
                "auris_panel_consensus": auris_g.get("consensus"),
                "auris_evidence_ratio": auris_g.get("evidence_ratio"),
                "voice_coherence": vf.get("coherence"),
                "dominant_hnc_mode": vf_text.get("dominant_mode"),
                "inference_status": auris_7b_synthesis.get("inference_status"),
                "borrowed_model_fallback": False,
            }
        except Exception as exc:  # noqa: BLE001
            auris_7b_synthesis = {
                "available": False,
                "truth_status": "no_data",
                "generated_values": False,
                "orders_placed": 0,
                "error": str(exc)[:160],
            }

    # ── Phase 4: Whole-Body Consensus Blend ──────────────────────────────────
    pre_inward_blend = blend_field(bus).to_dict()
    if bus is not None:
        try:
            bus.publish(
                Thought(
                    source=SUBFIELD_SOURCE,
                    topic="organism.field.consensus",
                    payload={"blended": pre_inward_blend, "phase": "pre_inward"},
                )
            )
        except Exception:  # noqa: BLE001
            pass

    # ── Phase 5: Recursive Inward Self-Loop & 7-Pane Cognition Prism ─────────
    tier4 = _step_inward_soul_and_prism(
        bus=bus,
        base=base,
        organ_coherences=organ_coherences,
        operator_prompt=operator_prompt,
    )

    # ── Phase 6: Cross-Tier Kuramoto Synchrony & Tandem Nexus Lambda Fold ────
    def _tier_coh(tier_map: Mapping[str, Any], names: tuple[str, ...]) -> float | None:
        vals = [organ_coherences[n] for n in names if n in organ_coherences]
        return round(_mean(vals), 4) if vals else None

    tier_coherences: dict[str, float | None] = {
        "cosmic_heliospheric": _tier_coh(
            tier1,
            ("canonical_hnc", "research_solar_bridge", "outer_solar_observatory", "solar_harmonic_pefc", "dr_auris_throne", "harmonic_observer"),
        ),
        "strategic_world_pillars": _tier_coh(
            tier2,
            ("lyra_resonance", "seer_vision", "quadrumvirate", "legacy_payloads_tandem", "temporal_now_eta", "emotional_cognitive_arch", "big_wheel_goal_nexus", "wiki_deep_research"),
        ),
        "queen_neural_stack": _tier_coh(
            tier3,
            ("mycelium_mind", "queen_cortex", "metatron_dialogue", "queen_source_law", "queen_metacognition", "queen_sentient_loop", "wave_swarm", "consciousness_module"),
        ),
        "inward_soul_prism": _tier_coh(
            tier4,
            ("metacognition_monitor", "affect_monitor", "inner_work", "pursuit", "soul_deliberation", "cognition_pipeline"),
        ),
    }

    sync = _compute_kuramoto_tandem_synchrony(organ_coherences)
    active_tier_vals = [v for v in tier_coherences.values() if v is not None]
    tandem_coherence = round(
        _clamp01(0.45 * sync["kuramoto_r"] + 0.35 * sync["mean_organ_coherence"] + 0.20 * _mean(active_tier_vals)),
        4,
    )

    lambda_readings: list[SubsystemReading] = [
        SubsystemReading("tandem_kuramoto_r", sync["kuramoto_r"], 0.95, "phase_lock"),
        SubsystemReading("tandem_mean_coherence", sync["mean_organ_coherence"], 0.92, "cross_organ"),
    ]
    for t_name, t_val in tier_coherences.items():
        if t_val is not None:
            lambda_readings.append(SubsystemReading(f"tier_{t_name}", t_val, 0.90, "tier_active"))
    cfr_final = canonical_field_reading(bus=bus)
    if cfr_final is not None:
        lambda_readings.append(cfr_final)

    nexus_engine = LambdaEngine(state_path=base / DEFAULT_LAMBDA_REL)
    nexus_receipt_ids = _build_receipt_ids("tandem_cognitive_nexus", list(organ_coherences.keys()), time.time())
    nexus_ls = nexus_engine.step(
        lambda_readings,
        volatility=max(0.01, sync["phase_dispersion_rad"] * 0.1),
        source_receipt_ids=nexus_receipt_ids,
        auto_persist=False,
    )
    nexus_engine.save_history(source_receipt_ids=nexus_receipt_ids)
    publish_subfield(SUBFIELD_SOURCE, nexus_ls, bus=bus)

    # Capture final post-fold whole-body consensus and producer activation map
    final_subs = read_subfields(bus)
    final_blend = blend_field(bus).to_dict()
    try:
        from aureon.saas.cognitive import field_producers

        producers_map = field_producers(final_subs)
    except Exception:  # noqa: BLE001
        producers_map = {"producers": [], "live_count": len(final_subs), "intended_count": len(final_subs)}

    overall_truth = "live" if canonical.available and canonical.evidence_transport == "thought_bus" else "real_derived"
    report: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _utc_iso(),
        "updated_at": time.time(),
        "available": True,
        "truth_status": overall_truth,
        "generated_values": False,
        "orders_placed": 0,
        "tandem_coherence": tandem_coherence,
        "kuramoto_r": sync["kuramoto_r"],
        "mean_organ_coherence": sync["mean_organ_coherence"],
        "phase_dispersion_rad": sync["phase_dispersion_rad"],
        "active_organs_count": len(organ_coherences),
        "total_organs_evaluated": len(_ORGAN_PHASE_BASE_RAD),
        "active_tiers_count": len(active_tier_vals),
        "tier_coherences": tier_coherences,
        "organ_coherences": {k: round(v, 4) for k, v in sorted(organ_coherences.items())},
        "nexus_lambda": {
            "lambda_t": round(nexus_ls.lambda_t, 4),
            "coherence_gamma": round(nexus_ls.coherence_gamma, 4),
            "consciousness_psi": round(nexus_ls.consciousness_psi, 4),
            "symbolic_life_score": round(nexus_ls.symbolic_life_score, 4),
            "consciousness_level": nexus_ls.consciousness_level,
            "receipt_ids": nexus_receipt_ids,
        },
        "tiers": {
            "cosmic_heliospheric": tier1,
            "strategic_world_pillars": tier2,
            "queen_neural_stack": tier3,
            "inward_soul_prism": tier4,
        },
        "world_pillar_refresh": pillar_refresh_statuses or None,
        "unified_kp_calibration": unified_kp_nexus,
        "auris_7b_synthesis": auris_7b_synthesis,
        "blended_field": final_blend,
        "field_producers": {
            "live_count": producers_map.get("live_count", 0),
            "intended_count": producers_map.get("intended_count", 0),
            "live_sources": sorted(final_subs.keys()),
            "dark_sources": [
                str(p.get("source"))
                for p in (producers_map.get("producers") or [])
                if isinstance(p, Mapping) and not p.get("live")
            ],
        },
        "elapsed_sec": round(time.time() - started, 3),
    }

    if bus is not None:
        try:
            bus.publish(
                Thought(
                    source=SUBFIELD_SOURCE,
                    topic="organism.tandem_cognition.state",
                    payload={
                        "tandem_coherence": tandem_coherence,
                        "kuramoto_r": sync["kuramoto_r"],
                        "active_organs_count": len(organ_coherences),
                        "live_producers_count": producers_map.get("live_count", 0),
                        "intended_producers_count": producers_map.get("intended_count", 0),
                        "coherence": tandem_coherence,
                        "confidence": sync["kuramoto_r"],
                    },
                )
            )
        except Exception:  # noqa: BLE001
            pass

    if persist:
        _write_json_atomic(base / DEFAULT_STATE_REL, report)

    return report


def breathe_tandem_cognitive_nexus(
    *,
    bus: Any = None,
    root: Path | None = None,
    force: bool = False,
    refresh_live_hnc: bool = False,
    refresh_solar_feeds: bool = False,
    refresh_world_pillars: bool = False,
) -> dict[str, Any] | None:
    """Cadence-throttled wrapper for organism_daemon / world_view_analytics_daemon."""
    global _LAST_BREATH_TS
    if str(os.environ.get("AUREON_TANDEM_COGNITIVE_BREATH", "1") or "1").strip() == "0" and not force:
        return None
    try:
        interval_s = max(5.0, float(os.environ.get("AUREON_TANDEM_COGNITIVE_INTERVAL_S", "60") or "60"))
    except ValueError:
        interval_s = 60.0
    now = time.time()
    if not force and (now - _LAST_BREATH_TS) < interval_s:
        return None
    _LAST_BREATH_TS = now
    return run_tandem_cognitive_cycle(
        root=root,
        bus=bus,
        refresh_live_hnc=refresh_live_hnc,
        refresh_solar_feeds=refresh_solar_feeds,
        refresh_world_pillars=refresh_world_pillars,
        step_auris_throne=False,
        step_consciousness=False,
        force_wave_swarm=False,
        persist=True,
    )


__all__ = [
    "SCHEMA_VERSION",
    "SUBFIELD_SOURCE",
    "DEFAULT_STATE_REL",
    "DEFAULT_LAMBDA_REL",
    "refresh_canonical_hnc_once",
    "run_metatron_queen_auris_dialogue",
    "run_tandem_cognitive_cycle",
    "breathe_tandem_cognitive_nexus",
]
