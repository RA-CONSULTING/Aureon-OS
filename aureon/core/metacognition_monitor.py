"""
MetacognitionMonitor — the organism senses itself and loops back on itself.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Every prior cycle connected the organism's signals. This is the piece that makes
the organism *self-aware of those signals*: it reads its own live self-state — the
HNC field, the blended whole-body consensus (and its divergence), the miner
brain's prediction accuracy, the Auris cosmic gate, the Lighthouse regime events,
its own local-action verdicts, the calibrated HNC wave-computer swarm's self-check,
and the wave relay that carries every thought — assembles them as ``SubsystemReading``s, and
runs them through the SAME Master-Formula machinery (:class:`LambdaEngine`) that
computes the field itself. The result is a scalar **self-coherence** (Γ), a
**self-life-score**, and a **ψ** — the system measuring how coherent its own
signals are, with its own equation.

Then it **loops back on itself**: :meth:`reflect` publishes that self-assessment
as ``symbolic.life.subfield`` (source ``metacognition_monitor``), so the monitor's
reading re-enters :func:`blend_field` as one more contributor — a delayed
self-term on the whole-body field, exactly the β·Λ(t−τ) feedback the HNC research
describes, applied at the organism layer. This is the same closed loop
``queen_metacognition`` already runs (``_deep_review`` → ``publish_subfield``);
this monitor generalizes it to the *whole* cross-process signal set.

Honest by construction: each signal carries a ``truth_status`` (live /
real_derived / cached_real / no_data); a dormant or absent signal contributes
``no_data`` with a blocker, never a fabricated value. Guarded throughout —
:meth:`assess` never raises and never publishes; only :meth:`reflect` publishes,
and only from the organism daemon's breath. The monitor keeps its OWN
:class:`LambdaEngine` with an isolated history file (``state/metacognition_lambda.json``)
so its ψ/echo self-term does not contaminate the shared field's history.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger("aureon.core.metacognition_monitor")

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _clamp01(x: float) -> float:
    try:
        return max(0.0, min(1.0, float(x)))
    except (TypeError, ValueError):
        return 0.0


@dataclass
class SelfAssessment:
    """The organism's read of its own coherence — one metacognitive heartbeat."""

    available: bool = False
    self_coherence: float | None = None      # Γ from the monitor's LambdaEngine
    self_life_score: float | None = None      # symbolic_life_score
    psi: float | None = None                  # ψ — self-awareness level
    consciousness_level: str | None = None
    lambda_t: float | None = None
    divergence: float | None = None           # whole-body self-disagreement (blend spread)
    contributors: int = 0
    truth_status: str = "no_data"
    signals: dict[str, dict[str, Any]] = field(default_factory=dict)
    ts: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "self_coherence": self.self_coherence,
            "self_life_score": self.self_life_score,
            "psi": self.psi,
            "consciousness_level": self.consciousness_level,
            "lambda_t": self.lambda_t,
            "divergence": self.divergence,
            "contributors": self.contributors,
            "truth_status": self.truth_status,
            "signals": self.signals,
            "ts": self.ts,
        }


class MetacognitionMonitor:
    """Reads the organism's own signals, scores self-coherence, loops it back."""

    def __init__(self, state_path: str | Path | None = None) -> None:
        from aureon.core.aureon_lambda_engine import LambdaEngine

        self._engine = LambdaEngine()
        # Isolate the monitor's self-term store from the shared field history —
        # LambdaEngine has no constructor arg for the path, so retarget + reload.
        path = state_path or os.environ.get("AUREON_METACOG_LAMBDA_PATH") or (
            _REPO_ROOT / "state" / "metacognition_lambda.json")
        self._engine._state_path = Path(path)  # noqa: SLF001 — no public setter exists
        self._engine._history.clear()
        self._engine._psi_history.clear()
        self._engine._step_count = 0
        self._engine._load_history()  # noqa: SLF001

    # ── read the organism's own signals ────────────────────────────────────
    def _gather(self) -> tuple[list[Any], dict[str, dict[str, Any]], float | None, int]:
        """Return (readings, per-signal breakdown, divergence, contributors)."""
        from aureon.core.aureon_lambda_engine import SubsystemReading

        readings: list[Any] = []
        signals: dict[str, dict[str, Any]] = {}
        divergence: float | None = None
        contributors = 0

        def _add(name: str, value: float, confidence: float, state: str, truth_status: str) -> None:
            v, c = _clamp01(value), _clamp01(confidence)
            readings.append(SubsystemReading(name, v, c, state))
            signals[name] = {"value": round(v, 4), "confidence": round(c, 4),
                             "state": state, "truth_status": truth_status}

        # 1. the canonical HNC field — the shared coherence
        try:
            from aureon.core.hnc_field import read_canonical_field

            cf = read_canonical_field()
            ts = {
                "thought_bus": "live",
                "persisted_trace": "cached_real",
            }.get(cf.evidence_transport)
            if cf.available and cf.symbolic_life_score is not None and ts is not None:
                _add("field", cf.symbolic_life_score, 0.9, cf.source or "field", ts)
            else:
                signals["field"] = {
                    "truth_status": "no_data",
                    "blocker": "field transport unavailable",
                }
        except Exception:  # noqa: BLE001
            signals["field"] = {"truth_status": "no_data", "blocker": "field read failed"}

        # 2. the blended whole-body consensus — divergence = self-disagreement
        try:
            from aureon.core.hnc_field import blend_field

            bf = blend_field()
            if bf.available:
                divergence = bf.divergence
                contributors = bf.contributors
                # low divergence → high self-agreement → high coherence reading
                agree = 1.0 - _clamp01(bf.divergence or 0.0)
                _add("self_agreement", agree, min(0.9, contributors / 5.0),
                     f"{contributors}_contributors", "real_derived")
        except Exception:  # noqa: BLE001
            signals["self_agreement"] = {"truth_status": "no_data"}

        # 3. the miner brain's prediction accuracy — was I right about myself?
        try:
            from aureon.saas.cognitive import brain_surface

            bs = brain_surface()
            acc = (bs.get("accuracy") or {}) if isinstance(bs, dict) else {}
            pct = acc.get("accuracy_pct")
            if pct is not None:
                _add("brain_accuracy", float(pct) / 100.0, 0.8,
                     f"{acc.get('validated', 0)}_validated", "real_derived")
            else:
                signals["brain_accuracy"] = {"truth_status": "no_data",
                                             "blocker": "no validated predictions"}
        except Exception:  # noqa: BLE001
            signals["brain_accuracy"] = {"truth_status": "no_data"}

        # 4. Auris cosmic gate (cross-process via trace)
        self._add_trace_signal(_add, signals, "auris_cosmic_state", "auris",
                               lambda r: (_clamp01(r.get("cosmic_score", 0.5)), "cosmic"))
        # 5. Lighthouse — a severe regime event lowers self-coherence
        self._add_trace_signal(_add, signals, "lighthouse_event", "lighthouse",
                               lambda r: (1.0 - _clamp01(r.get("severity", 0.0)),
                                          str(r.get("type", "event"))))
        # 6. local-action verdicts — is what my hands do coherent? (approve ratio)
        try:
            from aureon.core.bus_trace import read_trace

            rows = read_trace("local_action_verdict", limit=200)
            if rows:
                approved = sum(1 for v in rows if v.get("approved"))
                import math

                _add("local_action", approved / len(rows),
                     min(0.9, math.tanh(len(rows) / 20.0)), f"{len(rows)}_moves", "real_derived")
            else:
                signals["local_action"] = {"truth_status": "no_data", "blocker": "no verdicts"}
        except Exception:  # noqa: BLE001
            signals["local_action"] = {"truth_status": "no_data"}

        # 7. shared market feed — can I see the markets I trade? (fresh venues)
        try:
            from aureon.data_feeds.shared_market_feed import read_snapshot

            _feed_override = (
                (self._engine._state_path.parent / "shared_market_feed.json")
                if (os.environ.get("AUREON_METACOG_LAMBDA_PATH") and not os.environ.get("AUREON_SHARED_MARKET_FEED_PATH"))
                else None
            )
            snap = read_snapshot(_feed_override)
            states = {v: view.get("state") for v, view in snap["venues"].items()}
            fresh = sum(1 for st in states.values() if st == "fresh")
            if snap.get("file_present") and fresh:
                _add("market_feed", fresh / len(states), 0.8, f"{fresh}_of_{len(states)}_fresh", "live")
                signals["market_feed"]["venues"] = states
            else:
                signals["market_feed"] = {"truth_status": "no_data", "venues": states,
                                          "blocker": "no fresh venue in shared market feed"}
        except Exception:  # noqa: BLE001
            signals["market_feed"] = {"truth_status": "no_data", "blocker": "feed read failed"}

        # 8. the HNC wave-computer swarm — is my calibrated wave compute holding?
        #    (cross-process via trace; substrate stamped; stale rows are no_data)
        try:
            from aureon.swarm.wave_metacognition import read_latest_calibration

            row = read_latest_calibration()
            if row and row.get("available") and row.get("health") is not None:
                _add("wave_swarm", row["health"], 0.7, str(row.get("state", "wave")), "real_derived")
                signals["wave_swarm"].update({
                    "substrate": row.get("substrate", "simulated"),
                    "recipe_version": row.get("recipe_version"),
                    "recipe_intact": row.get("recipe_intact"),
                    "gamma_min": row.get("gamma_min"),
                    "concerns": list(row.get("concerns") or [])[:5],
                })
            else:
                signals["wave_swarm"] = {"truth_status": "no_data",
                                         "blocker": "no fresh hnc_wave_swarm_calibration"}
        except Exception:  # noqa: BLE001
            signals["wave_swarm"] = {"truth_status": "no_data", "blocker": "wave swarm read failed"}

        # 9. the wave relay — are my thoughts travelling the wave system, and do my
        #    vital thoughts reach every listener on the chirp bus?
        try:
            from aureon.swarm.wave_relay import read_latest_relay_status

            rel = read_latest_relay_status()
            if rel and rel.get("vital_chirp_delivery") is not None:
                _add("wave_relay", rel["vital_chirp_delivery"], 0.6, "relay", "real_derived")
                signals["wave_relay"].update({
                    "tapped": rel.get("tapped"), "picked_up": rel.get("picked_up"),
                    "vital": rel.get("vital"), "chirp_undelivered": rel.get("chirp_undelivered"),
                    "chirp_bus": rel.get("chirp_bus"), "pump_running": rel.get("pump_running"),
                })
            else:
                signals["wave_relay"] = {"truth_status": "no_data",
                                         "blocker": "no fresh wave_relay_status with vital traffic"}
        except Exception:  # noqa: BLE001
            signals["wave_relay"] = {"truth_status": "no_data", "blocker": "wave relay read failed"}

        _state_dir = self._engine._state_path.parent

        # 10. Aureon the Seer — 9-Oracle cosmic/runic/sentiment coherence
        try:
            import json as _json
            _seer_path = _state_dir / "seer_vision_snapshot.json"
            if _seer_path.is_file() and (time.time() - _seer_path.stat().st_mtime) <= 300:
                _sv = _json.loads(_seer_path.read_text(encoding="utf-8"))
                if isinstance(_sv, dict) and isinstance(_sv.get("unified_score"), (int, float)):
                    _add("seer_vision", float(_sv["unified_score"]), 0.85,
                         str(_sv.get("grade") or "SEER"), "real_derived")
                else:
                    signals["seer_vision"] = {"truth_status": "no_data", "blocker": "seer snapshot incomplete"}
            else:
                signals["seer_vision"] = {"truth_status": "no_data", "blocker": "no fresh seer_vision_snapshot"}
        except Exception:  # noqa: BLE001
            signals["seer_vision"] = {"truth_status": "no_data", "blocker": "seer read failed"}

        # 11. Aureon Lyra — 6-Chamber emotional frequency & harmonic resonance
        try:
            import json as _json
            _lyra_path = _state_dir / "lyra_resonance_snapshot.json"
            if _lyra_path.is_file() and (time.time() - _lyra_path.stat().st_mtime) <= 300:
                _lr = _json.loads(_lyra_path.read_text(encoding="utf-8"))
                if isinstance(_lr, dict) and isinstance(_lr.get("unified_score"), (int, float)):
                    _add("lyra_resonance", float(_lr["unified_score"]), 0.85,
                         str(_lr.get("grade") or "LYRA"), "real_derived")
                else:
                    signals["lyra_resonance"] = {"truth_status": "no_data", "blocker": "lyra snapshot incomplete"}
            else:
                signals["lyra_resonance"] = {"truth_status": "no_data", "blocker": "no fresh lyra_resonance_snapshot"}
        except Exception:  # noqa: BLE001
            signals["lyra_resonance"] = {"truth_status": "no_data", "blocker": "lyra read failed"}

        # 12. Four-Pillar Quadrumvirate Consensus (Queen + King + Seer + Lyra)
        try:
            import json as _json
            _quad_path = _state_dir / "quadrumvirate_consensus_snapshot.json"
            if _quad_path.is_file() and (time.time() - _quad_path.stat().st_mtime) <= 300:
                _qd = _json.loads(_quad_path.read_text(encoding="utf-8"))
                if isinstance(_qd, dict) and isinstance(_qd.get("alignment_score"), (int, float)):
                    _add("quadrumvirate", float(_qd["alignment_score"]), 0.85,
                         str(_qd.get("consensus_action") or "CONSENSUS"), "real_derived")
                else:
                    signals["quadrumvirate"] = {"truth_status": "no_data", "blocker": "quadrumvirate snapshot incomplete"}
            else:
                signals["quadrumvirate"] = {"truth_status": "no_data", "blocker": "no fresh quadrumvirate_consensus_snapshot"}
        except Exception:  # noqa: BLE001
            signals["quadrumvirate"] = {"truth_status": "no_data", "blocker": "quadrumvirate read failed"}

        # 13. Tandem Legacy Payloads (Leapfrog, Orca, Sniper, Guerrilla, King, Enigma, Mirror, Harvester)
        try:
            import json as _json
            _tandem_path = _state_dir / "aureon_legacy_payloads_tandem.json"
            if _tandem_path.is_file() and (time.time() - _tandem_path.stat().st_mtime) <= 300:
                _td = _json.loads(_tandem_path.read_text(encoding="utf-8"))
                if isinstance(_td, dict) and isinstance(_td.get("tandem_coherence"), (int, float)):
                    _act = int(_td.get("active_payload_count") or 0)
                    _tot = int(_td.get("total_payload_count") or 8)
                    _add("legacy_payloads_tandem", float(_td["tandem_coherence"]), 0.85,
                         f"{_act}_of_{_tot}_payloads", "real_derived")
                else:
                    signals["legacy_payloads_tandem"] = {"truth_status": "no_data", "blocker": "tandem snapshot incomplete"}
            else:
                signals["legacy_payloads_tandem"] = {"truth_status": "no_data", "blocker": "no fresh aureon_legacy_payloads_tandem"}
        except Exception:  # noqa: BLE001
            signals["legacy_payloads_tandem"] = {"truth_status": "no_data", "blocker": "tandem payloads read failed"}

        # 14. Present-Moment ("Living in the Now") & Multi-Horizon Goal-ETA Optimizer
        try:
            import json as _json
            _tnow_path = _state_dir / "aureon_temporal_now_goal_eta.json"
            if _tnow_path.is_file() and (time.time() - _tnow_path.stat().st_mtime) <= 300:
                _tn = _json.loads(_tnow_path.read_text(encoding="utf-8"))
                if isinstance(_tn, dict) and isinstance(_tn.get("temporal_now_coherence"), (int, float)):
                    _sess = str((((_tn.get("living_in_the_now") or {}).get("active_global_session") or {}).get("session_band")) or "NOW")
                    _gov = str((((_tn.get("living_in_the_now") or {}).get("temporal_ground") or {}).get("governor_status")) or "GROUNDED")
                    _add("temporal_now_eta", float(_tn["temporal_now_coherence"]), 0.90,
                         f"{_sess}:{_gov}", "real_derived")
                else:
                    signals["temporal_now_eta"] = {"truth_status": "no_data", "blocker": "temporal_now snapshot incomplete"}
            else:
                signals["temporal_now_eta"] = {"truth_status": "no_data", "blocker": "no fresh aureon_temporal_now_goal_eta"}
        except Exception:  # noqa: BLE001
            signals["temporal_now_eta"] = {"truth_status": "no_data", "blocker": "temporal_now read failed"}

        # 15. Emotional Cognitive Architecture (10-state spectrum + emotional-death vitality + silicon ethos)
        try:
            import json as _json
            _emo_path = _state_dir / "aureon_emotional_cognitive_state.json"
            if _emo_path.is_file() and (time.time() - _emo_path.stat().st_mtime) <= 300:
                _em = _json.loads(_emo_path.read_text(encoding="utf-8"))
                if isinstance(_em, dict) and isinstance(_em.get("emotional_coherence"), (int, float)):
                    _dom = str(_em.get("dominant_emotion") or "love")
                    _eds = str(((_em.get("emotional_death_awareness") or {}).get("status")) or "ALIVE_RESONANT")
                    _add("emotional_cognitive_arch", float(_em["emotional_coherence"]), 0.90,
                         f"{_dom}:{_eds}", "real_derived")
                else:
                    signals["emotional_cognitive_arch"] = {"truth_status": "no_data", "blocker": "emotional snapshot incomplete"}
            else:
                signals["emotional_cognitive_arch"] = {"truth_status": "no_data", "blocker": "no fresh aureon_emotional_cognitive_state"}
        except Exception:  # noqa: BLE001
            signals["emotional_cognitive_arch"] = {"truth_status": "no_data", "blocker": "emotional_cognitive_arch read failed"}

        # 16. Big Wheel & Sovereign Goal Engine Nexus (GrandWheel + AutonomyHub + GoalsWill)
        try:
            import json as _json
            _bw_path = _state_dir / "aureon_big_wheel_goal_nexus.json"
            if _bw_path.is_file() and (time.time() - _bw_path.stat().st_mtime) <= 300:
                _bw = _json.loads(_bw_path.read_text(encoding="utf-8"))
                if isinstance(_bw, dict) and isinstance(_bw.get("wheel_goal_coherence"), (int, float)):
                    _bdir = str(((_bw.get("autonomy_big_wheel_hub") or {}).get("direction")) or "NEUTRAL")
                    _hq = float(((_bw.get("grand_big_wheel") or {}).get("happiness_quotient")) or 0.0)
                    _add("big_wheel_goal_nexus", float(_bw["wheel_goal_coherence"]), 0.88,
                         f"HQ={_hq:.2f}:{_bdir}", "real_derived")
                else:
                    signals["big_wheel_goal_nexus"] = {"truth_status": "no_data", "blocker": "big_wheel snapshot incomplete"}
            else:
                signals["big_wheel_goal_nexus"] = {"truth_status": "no_data", "blocker": "no fresh aureon_big_wheel_goal_nexus"}
        except Exception:  # noqa: BLE001
            signals["big_wheel_goal_nexus"] = {"truth_status": "no_data", "blocker": "big_wheel_goal_nexus read failed"}

        # 17. Autonomous Wikipedia & Public Web Deep-Reasoning Research Skill
        try:
            import json as _json
            _wk_path = _state_dir / "aureon_deep_reasoning_research.json"
            if _wk_path.is_file() and (time.time() - _wk_path.stat().st_mtime) <= 600:
                _wk = _json.loads(_wk_path.read_text(encoding="utf-8"))
                if isinstance(_wk, dict) and isinstance(_wk.get("research_coherence"), (int, float)) and int(_wk.get("total_concepts_mastered") or 0) > 0:
                    _mcnt = int(_wk.get("total_concepts_mastered") or 0)
                    _add("wiki_deep_research", float(_wk["research_coherence"]), 0.85,
                         f"{_mcnt}_concepts_mastered", "real_observed")
                else:
                    signals["wiki_deep_research"] = {"truth_status": "no_data", "blocker": "wiki research corpus empty"}
            else:
                signals["wiki_deep_research"] = {"truth_status": "no_data", "blocker": "no fresh aureon_deep_reasoning_research"}
        except Exception:  # noqa: BLE001
            signals["wiki_deep_research"] = {"truth_status": "no_data", "blocker": "wiki_deep_research read failed"}

        # 18. Full Solar System & Outer-Planet Observatory (JPL Horizons DE440/441 + NASA DSN + Gate G5)
        try:
            import json as _json
            import math as _math
            _ss_path = _state_dir / "aureon_outer_solar_system_observatory.json"
            if _ss_path.is_file() and (time.time() - _ss_path.stat().st_mtime) <= 900:
                _ss = _json.loads(_ss_path.read_text(encoding="utf-8"))
                _ss_ts = str(_ss.get("truth_status") or "no_data") if isinstance(_ss, dict) else "no_data"
                _ss_coh = _ss.get("heliospheric_organism_coherence") if isinstance(_ss, dict) else None
                if (
                    isinstance(_ss, dict)
                    and _ss_ts in {"real_observed", "real_derived"}
                    and isinstance(_ss_coh, (int, float))
                    and _math.isfinite(float(_ss_coh))
                    and 0.0 <= float(_ss_coh) <= 1.0
                ):
                    _bodies = int(_ss.get("bodies_tracked") or 0)
                    _dsn_cnt = int(((_ss.get("dsn_telemetry") or {}).get("active_links_count")) or 0)
                    _g5 = str(((_ss.get("inner_heliosphere_g5") or {}).get("hnc_g5_verdict")) or "HOLD")
                    _add(
                        "outer_solar_system",
                        float(_ss_coh),
                        0.88,
                        f"{_bodies}b:dsn{_dsn_cnt}:{_g5}",
                        "real_derived",
                    )
                else:
                    signals["outer_solar_system"] = {
                        "truth_status": "no_data",
                        "blocker": "outer_solar_system snapshot incomplete",
                    }
            else:
                signals["outer_solar_system"] = {
                    "truth_status": "no_data",
                    "blocker": "no fresh aureon_outer_solar_system_observatory",
                }
        except Exception:  # noqa: BLE001
            signals["outer_solar_system"] = {
                "truth_status": "no_data",
                "blocker": "outer_solar_system read failed",
            }

        # 19. Planetary & Solar System Harmonic Research Synthesis (PEFCφS + Zenodo Corpus)
        try:
            import json as _json
            import math as _math
            _sh_path = _state_dir / "aureon_solar_system_harmonic_synthesis.json"
            if _sh_path.is_file() and (time.time() - _sh_path.stat().st_mtime) <= 900:
                _sh = _json.loads(_sh_path.read_text(encoding="utf-8"))
                _sh_ts = str(_sh.get("truth_status") or "no_data") if isinstance(_sh, dict) else "no_data"
                _sh_coh = _sh.get("planetary_harmonic_organism_coherence") if isinstance(_sh, dict) else None
                if (
                    isinstance(_sh, dict)
                    and _sh_ts in {"real_observed", "real_derived"}
                    and isinstance(_sh_coh, (int, float))
                    and _math.isfinite(float(_sh_coh))
                    and 0.0 <= float(_sh_coh) <= 1.0
                ):
                    _l3 = _sh.get("pefc_layer3_astronomical_forcing") or {}
                    _l2 = _sh.get("pefc_layer2_coherence_dynamics") or {}
                    _scored = int(_l3.get("catalog_objects_scored") or 0)
                    _psi_t = float(_l2.get("psi_t") or 0.0)
                    _sentry_dc = int(_l3.get("dark_comets_on_sentry_count") or 0)
                    _add(
                        "solar_harmonic_research",
                        float(_sh_coh),
                        0.89,
                        f"psi={_psi_t:.2f}:cat{_scored}:dc{_sentry_dc}",
                        "real_derived",
                    )
                else:
                    signals["solar_harmonic_research"] = {
                        "truth_status": "no_data",
                        "blocker": "solar_harmonic_research snapshot incomplete",
                    }
            else:
                signals["solar_harmonic_research"] = {
                    "truth_status": "no_data",
                    "blocker": "no fresh aureon_solar_system_harmonic_synthesis",
                }
        except Exception:  # noqa: BLE001
            signals["solar_harmonic_research"] = {
                "truth_status": "no_data",
                "blocker": "solar_harmonic_research read failed",
            }

        # 20. Unified Tandem Cognitive Nexus (cross-tier Kuramoto phase lock & organ synchrony)
        try:
            import json as _json
            import math as _math
            _tc_env = os.environ.get("AUREON_TANDEM_COGNITIVE_PATH")
            _tc_path = Path(_tc_env) if _tc_env else (_state_dir / "aureon_tandem_cognitive_nexus.json")
            if _tc_path.is_file() and (time.time() - _tc_path.stat().st_mtime) <= 300:
                _tc = _json.loads(_tc_path.read_text(encoding="utf-8"))
                _tc_ts = str(_tc.get("truth_status") or "no_data") if isinstance(_tc, dict) else "no_data"
                _tc_coh = _tc.get("tandem_coherence") if isinstance(_tc, dict) else None
                if (
                    isinstance(_tc, dict)
                    and _tc_ts in {"live", "real_observed", "real_derived"}
                    and isinstance(_tc_coh, (int, float))
                    and _math.isfinite(float(_tc_coh))
                    and 0.0 <= float(_tc_coh) <= 1.0
                ):
                    _tc_r = float(_tc.get("kuramoto_r") or 0.0)
                    _tc_organs = int(_tc.get("active_organs_count") or 0)
                    _tc_live_p = int((_tc.get("field_producers") or {}).get("live_count") or 0)
                    _add(
                        "tandem_cognitive_nexus",
                        float(_tc_coh),
                        0.92,
                        f"R={_tc_r:.2f}:org{_tc_organs}:prod{_tc_live_p}",
                        "live" if _tc_ts == "live" else "real_derived",
                    )
                else:
                    signals["tandem_cognitive_nexus"] = {
                        "truth_status": "no_data",
                        "blocker": "tandem_cognitive_nexus snapshot incomplete",
                    }
            else:
                signals["tandem_cognitive_nexus"] = {
                    "truth_status": "no_data",
                    "blocker": "no fresh aureon_tandem_cognitive_nexus",
                }
        except Exception:  # noqa: BLE001
            signals["tandem_cognitive_nexus"] = {
                "truth_status": "no_data",
                "blocker": "tandem_cognitive_nexus read failed",
            }

        return readings, signals, divergence, contributors

    @staticmethod
    def _add_trace_signal(add, signals, trace_name, sig_name, extract) -> None:
        try:
            from aureon.core.bus_trace import read_trace_latest

            row = read_trace_latest(trace_name)
            if row:
                value, state = extract(row)
                add(sig_name, value, 0.7, state, "cached_real")
            else:
                signals[sig_name] = {"truth_status": "no_data", "blocker": f"no {trace_name}"}
        except Exception:  # noqa: BLE001
            signals[sig_name] = {"truth_status": "no_data"}

    # ── the assessment (read-only) ──────────────────────────────────────────
    def _compute(self) -> tuple[SelfAssessment, Any]:
        readings, signals, divergence, contributors = self._gather()
        operational = [n for n, s in signals.items() if s.get("truth_status") not in (None, "no_data")]
        if not readings:
            return SelfAssessment(available=False, truth_status="no_data", signals=signals,
                                  ts=time.time()), None
        state = self._engine.step(readings)
        # overall truth_status: live if the field itself is live, else derived/cached
        field_ts = signals.get("field", {}).get("truth_status", "no_data")
        overall = "live" if field_ts == "live" else ("real_derived" if operational else "no_data")
        assessment = SelfAssessment(
            available=True,
            self_coherence=round(state.coherence_gamma, 4),
            self_life_score=round(state.symbolic_life_score, 4),
            psi=round(state.consciousness_psi, 4),
            consciousness_level=state.consciousness_level,
            lambda_t=round(state.lambda_t, 4),
            divergence=round(divergence, 4) if divergence is not None else None,
            contributors=contributors,
            truth_status=overall,
            signals=signals,
            ts=time.time(),
        )
        return assessment, state

    def assess(self) -> SelfAssessment:
        """Read-only self-assessment — never publishes, never raises."""
        try:
            return self._compute()[0]
        except Exception as exc:  # noqa: BLE001
            logger.debug("assess failed: %s", exc)
            return SelfAssessment(available=False, truth_status="no_data", ts=time.time())

    def reflect(self) -> SelfAssessment:
        """Assess, then loop the assessment back into the whole-body field as a
        sub-field (``metacognition_monitor``) — the delayed self-term. Guarded."""
        try:
            assessment, state = self._compute()
            if state is not None:
                try:
                    from aureon.core.hnc_field import publish_subfield

                    publish_subfield("metacognition_monitor", state)
                    self._engine.save_history()  # persist the self-term echo
                except Exception as exc:  # noqa: BLE001
                    logger.debug("reflect publish skipped: %s", exc)
            return assessment
        except Exception as exc:  # noqa: BLE001
            logger.debug("reflect failed: %s", exc)
            return SelfAssessment(available=False, truth_status="no_data", ts=time.time())


_monitor: MetacognitionMonitor | None = None


def get_metacognition_monitor() -> MetacognitionMonitor:
    """Process-global monitor singleton (holds the self-term history in memory)."""
    global _monitor
    if _monitor is None:
        _monitor = MetacognitionMonitor()
    return _monitor


__all__ = ["SelfAssessment", "MetacognitionMonitor", "get_metacognition_monitor"]
