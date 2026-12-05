"""
The Wave-Swarm Organ — the calibrated HNC wave-computer swarm, sensed by the organism.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This connects the wave-computer swarm to every thought process that reads the field.
On the organism daemon's breath (every AUREON_WAVE_SWARM_EVERY breaths, default 4,
i.e. about once a minute), BEFORE the whole-body blend:

1. **Sentinel probes.** The calibrated-recipe companies (default Grover N = 6 at
   24 nodes and BV N = 8 at 12 nodes) are built from the shipped pool. Each
   slice's Γ is warmed with known-answer probes, then query rounds run through
   the QueenGate. Seeds are breath-indexed, so every check sees new rounds and
   every check is reproducible.
2. **Local field.** The organ's OWN LambdaEngine (isolated history
   ``state/wave_swarm_lambda.json``) steps on four measured readings, plus the
   canonical field (Pattern A):
   - wave_gamma_min: the weakest slice's probe accuracy;
   - wave_gamma_mean;
   - wave_helios_confidence: 0.5·(1 + tanh(z/4)), where z is the sentinel's
     margin over Helios in standard errors (z = 2 → 0.73);
   - wave_recipe_integrity: 1 when the pool hash and recipe constants match
     the calibrated patch, else 0.
   The state is published as sub-field ``hnc_wave_swarm``, so it enters
   blend_field and with it every LambdaEngine producer, the MetacognitionMonitor's
   self-agreement, and the Queen's metacognition.
3. **Trace.** One ``hnc_wave_swarm_calibration`` row per check, for
   cross-process readers. MetacognitionMonitor reads it as signal ``wave_swarm``;
   queen_metacognition reads it as ``meta_wave_swarm``.
4. **Concern.** A slice below WAVE_GAMMA_CRIT, a sentinel significantly below
   Helios (z < −2), or a pool/recipe that differs from the calibrated patch
   publishes ``hnc.wave_swarm.recalibrate`` with the reasons named. Nothing is
   silent.

Honesty: every row carries ``substrate = "simulated"``, because the nodes are
simulated HNC-DWC nodes (a replayed calibrated pool). ``truth_status`` is
``real_derived``: the values are measured from the swarm's own probe and query
shots, never asserted. A failed check is ``no_data`` with a blocker, never a
fabricated reading. ``status()`` only reads; ``breathe()`` is the only writer.

The Helios comparison uses a rolling window of the last AUREON_WAVE_SWARM_WINDOW
query rounds per sentinel (default 2000). Each check adds AUREON_WAVE_SWARM_ROUNDS
new rounds (default 200), so the margin sharpens across checks without slowing the
breath. Sentinels: AUREON_WAVE_SWARM_SENTINELS (default "grover:6,bv:8").
Opt-out: AUREON_WAVE_SWARM_BREATH=0.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import hashlib
import logging
import math
import os
import time
from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger("aureon.swarm.wave_metacognition")

__all__ = ["CALIBRATED_POOL_SHA256", "CALIBRATED_RECIPE", "RECIPE_VERSION", "TRACE_NAME",
           "SUBFIELD_SOURCE", "WaveSwarmReading", "WaveSwarmOrgan", "get_wave_swarm_organ",
           "read_latest_calibration", "recipe_fingerprint"]

_REPO_ROOT = Path(__file__).resolve().parents[2]
#: sha256 of aureon/swarm/data/hnc_dwc_pool_v3.json as calibrated (Dec 2026 campaign)
CALIBRATED_POOL_SHA256 = "77b4c37fe093986f5f2bca1f2aabc12f3ea291773b37cf59b4b6f8ffdeb414e8"
RECIPE_VERSION = "hnc-dwc-v3/casimir-cotrain+attenuators/2026-12"
#: the calibrated patch's recipe constants — any drift is named, never absorbed
CALIBRATED_RECIPE: dict[str, Any] = {
    "HNC_DELTA": 0.15, "HNC_MOMENTUM": 0.82, "HNC_GAIN": 1.5, "HNC_STEP": 0.72, "HNC_CYCLES": 6000,
    "CASIMIR_BETA": 0.01, "CASIMIR_NU": 0.1, "CASIMIR_TEMP": 0.02, "CASIMIR_GROUP": 8,
    "ATT_CYCLES": 600, "NONE_WEIGHT": 0.5, "WAVE_GAMMA_CRIT": 0.5,
    "GROVER_RECIPE": {3: ("slice4", 7), 4: ("slice4", 7), 5: ("slice8", 7),
                      6: ("slice8", 3), 7: ("slice8", 3), 8: ("slice8", 3)},
}
TRACE_NAME = "hnc_wave_swarm_calibration"
SUBFIELD_SOURCE = "hnc_wave_swarm"
#: a calibration row older than this is stale for readers (no_data, named)
STALE_AFTER_S = 3600.0


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def recipe_fingerprint() -> dict[str, Any]:
    """Compare the running module's recipe + pool against the calibrated patch."""
    import aureon.swarm.wave_computer as W
    from aureon.swarm.wave_backends import POOL_PATH

    drift = []
    for k, v in CALIBRATED_RECIPE.items():
        cur = getattr(W, k, None)
        if cur != v:
            drift.append(f"{k}: running {cur!r} ≠ calibrated {v!r}")
    try:
        sha = hashlib.sha256(Path(POOL_PATH).read_bytes()).hexdigest()
    except OSError:
        sha = None
    if sha != CALIBRATED_POOL_SHA256:
        drift.append(f"pool sha256 {sha} ≠ calibrated {CALIBRATED_POOL_SHA256[:12]}…")
    return {"version": RECIPE_VERSION, "pool_sha256": sha, "intact": not drift, "drift": drift}


@dataclass
class WaveSwarmReading:
    """One wave-swarm self-check: measured, provenance-stamped."""

    available: bool = False
    truth_status: str = "no_data"
    substrate: str = "simulated"
    recipe_version: str = RECIPE_VERSION
    recipe_intact: bool | None = None
    sentinels: list[dict[str, Any]] = field(default_factory=list)
    gamma_min: float | None = None
    gamma_mean: float | None = None
    helios_confidence: float | None = None
    health: float | None = None               # mean of the four readings (what metacognition reads)
    symbolic_life_score: float | None = None  # the organ's local field
    coherence_gamma: float | None = None
    consciousness_level: str | None = None
    state: str = "dormant"
    concerns: list[str] = field(default_factory=list)
    blocker: str | None = None
    composition: dict[str, Any] = field(default_factory=dict)   # per kind: rig / device_built / shipped
    build: dict[str, Any] | None = None                         # this device's ground-up build progress
    realdata: dict[str, Any] | None = None                      # live market check (AUREON_WAVE_REALDATA)
    breath: int = 0
    ts: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class WaveSwarmOrgan:
    """Runs the calibrated swarm's self-check and loops it into the organism's field."""

    def __init__(self, state_path: str | Path | None = None) -> None:
        from aureon.core.aureon_lambda_engine import LambdaEngine

        path = state_path or os.environ.get("AUREON_WAVE_SWARM_LAMBDA_PATH") or (
            _REPO_ROOT / "state" / "wave_swarm_lambda.json")
        self._engine = LambdaEngine(state_path=Path(path))
        self._breaths = 0
        self._checks = 0
        self._last: WaveSwarmReading | None = None
        self._pool = None
        self._pool_key: tuple | None = None
        self._comp: dict[str, Any] = {}
        #: rolling per-round outcomes per sentinel — the Helios comparison sharpens
        #: across checks (fresh seeds each check) while each check stays cheap
        self._window: dict[tuple[str, int], deque[bool]] = {}

    # ── configuration ───────────────────────────────────────────────────
    @staticmethod
    def _sentinels() -> list[tuple[str, int]]:
        raw = os.environ.get("AUREON_WAVE_SWARM_SENTINELS", "grover:6,bv:8")
        out = []
        for part in raw.split(","):
            try:
                task, n = part.strip().split(":")
                out.append((task.strip(), int(n)))
            except ValueError:
                continue
        return out or [("grover", 6), ("bv", 8)]

    def _device_pool(self) -> None:
        """This device's pool (rigs + device-built + shipped), reloaded when its state changes."""
        from aureon.swarm.wave_backends import load_pool

        if os.environ.get("AUREON_WAVE_DEVICE_POOL", "1") == "0":
            if self._pool is None:
                self._pool, self._comp = load_pool(), {}
            return
        try:
            from aureon.swarm.wave_bootstrap import load_device_pool, state_dir

            d = state_dir(create=False)
            key = tuple((d / f).stat().st_mtime if (d / f).exists() else 0.0
                        for f in ("nodes_local.json", "rigs.json"))
            if self._pool is None or key != self._pool_key:
                self._pool, self._comp = load_device_pool()
                self._pool_key = key
        except Exception as exc:  # noqa: BLE001
            logger.debug("device pool unavailable, using shipped pool: %s", exc)
            if self._pool is None:
                self._pool, self._comp = load_pool(), {}

    # ── the self-check (pure measurement, no publishing) ─────────────────
    def check(self, rounds: int | None = None) -> WaveSwarmReading:
        """Probe + query every sentinel through the QueenGate. Never raises."""
        from aureon.swarm.wave_computer import (HELIOS_BV, HELIOS_GROVER_BEST, WAVE_GAMMA_CRIT,
                                                build_bv_company, build_grover_company)
        self._checks += 1
        rounds = rounds or _env_int("AUREON_WAVE_SWARM_ROUNDS", 200)
        r = WaveSwarmReading(breath=self._breaths, ts=time.time())
        try:
            fp = recipe_fingerprint()
            r.recipe_intact = fp["intact"]
            r.concerns += [f"recipe drift — {d}" for d in fp["drift"]]
            self._device_pool()
            if self._comp:
                from aureon.swarm.wave_bootstrap import build_status, pool_substrate

                r.composition, r.substrate = self._comp, pool_substrate(self._comp)
                bs = build_status()
                if bs.get("available"):
                    r.build = {k: bs[k] for k in ("progress", "built", "remaining", "eta_hours_remaining",
                                                  "training")}
            gammas, confs = [], []
            for task, N in self._sentinels():
                seed = f"wave-organ|check-{self._checks}"
                co = (build_grover_company(N, self._pool, seed=seed) if task == "grover"
                      else build_bv_company(N, self._pool, seed=seed))
                co.calibrate()
                res = co.run(rounds)
                win = self._window.setdefault(
                    (task, N), deque(maxlen=max(rounds, _env_int("AUREON_WAVE_SWARM_WINDOW", 2000))))
                win.extend(bool(e["correct"]) for e in co.ledger[-rounds:])
                p, n = sum(win) / len(win), len(win)
                ref = (HELIOS_GROVER_BEST if task == "grover" else HELIOS_BV)[N]
                se = max(math.sqrt(p * (1 - p) / n), 0.5 / n)
                z = (p - ref) / se
                g = [c.coherence.gamma() for c in co.clusters]
                gammas += [x for x in g if x is not None]
                confs.append(0.5 * (1.0 + math.tanh(z / 4.0)))
                weak = [c.name for c in co.clusters
                        if c.coherence.gamma() is None or c.coherence.gamma() < WAVE_GAMMA_CRIT]
                if weak:
                    r.concerns.append(f"{task} N={N}: slices below Γ_crit {WAVE_GAMMA_CRIT}: {weak[:6]}"
                                      f" — HNC recalibration needed")
                if z < -2.0:                      # significantly below, not a noisy dip
                    r.concerns.append(f"{task} N={N}: success {p:.3f} significantly below Helios "
                                      f"{ref:.3f} (z={z:.1f}, {n} rounds)")
                r.sentinels.append({"task": task, "N": N, "nodes": co.n_nodes, "rounds_this_check": rounds,
                                    "window_rounds": n, "success": round(p, 4),
                                    "success_this_check": round(res["success"], 4), "helios": ref, "margin_se": round(z, 2),
                                    "gamma_min": round(min(gammas), 4) if gammas else None,
                                    "refused_rounds": res["refused_rounds"]})
            if not gammas:
                r.blocker = "no slice produced a measured Γ"
                return r
            r.gamma_min = round(min(gammas), 4)
            r.gamma_mean = round(sum(gammas) / len(gammas), 4)
            r.helios_confidence = round(min(confs), 4)
            integ = 1.0 if r.recipe_intact else 0.0
            r.health = round((r.gamma_min + r.gamma_mean + r.helios_confidence + integ) / 4.0, 4)
            if os.environ.get("AUREON_WAVE_REALDATA", "1") != "0":
                try:
                    from aureon.swarm.wave_realdata import realdata_check

                    rd = realdata_check(self._pool, rounds=_env_int("AUREON_WAVE_REALDATA_ROUNDS", 20))
                    r.realdata = rd if not rd.get("ok") else {
                        "ok": True, "source": rd["source"], "fetched_at": rd["fetched_at"],
                        "grover": {k: rd["grover"][k] for k in ("truth_symbol", "truth_move_pct", "accuracy",
                                                                "rounds", "refused")},
                        "bv": {k: rd["bv"][k] for k in ("truth_bits", "accuracy", "rounds", "refused")}}
                except Exception as exc:  # noqa: BLE001
                    r.realdata = {"ok": False, "error": str(exc)[:160]}
            r.available, r.truth_status = True, "real_derived"
            r.state = "calibrated" if not r.concerns else "needs_recalibration"
        except Exception as exc:  # noqa: BLE001 — a failed check is no_data, never a crash
            r.blocker = f"wave swarm check failed: {str(exc)[:160]}"
            r.available, r.truth_status, r.state = False, "no_data", "dark"
        return r

    # ── the breath (the only writer) ─────────────────────────────────────
    def breathe(self, bus: Any = None, *, force: bool = False) -> WaveSwarmReading | None:
        """Called from the organism daemon's breath before the field blend. Guarded."""
        self._breaths += 1
        if os.environ.get("AUREON_WAVE_SWARM_BREATH", "1") == "0" and not force:
            return None
        every = max(1, _env_int("AUREON_WAVE_SWARM_EVERY", 4))
        if not force and (self._breaths - 1) % every:
            return self._last
        r = self.check()
        if r.available:
            try:
                from aureon.core.aureon_lambda_engine import SubsystemReading
                from aureon.core.hnc_field import canonical_field_reading, publish_subfield

                readings = [
                    SubsystemReading("wave_gamma_min", r.gamma_min, 0.9, "probe_accuracy"),
                    SubsystemReading("wave_gamma_mean", r.gamma_mean, 0.9, "probe_accuracy"),
                    SubsystemReading("wave_helios_confidence", r.helios_confidence, 0.8, "vs_helios"),
                    SubsystemReading("wave_recipe_integrity", 1.0 if r.recipe_intact else 0.0, 1.0,
                                     "calibrated_patch"),
                ]
                cfr = canonical_field_reading()
                if cfr is not None:
                    readings.append(cfr)
                st = self._engine.step(readings, volatility=0.0)
                r.symbolic_life_score = round(st.symbolic_life_score, 4)
                r.coherence_gamma = round(st.coherence_gamma, 4)
                r.consciousness_level = st.consciousness_level
                publish_subfield(SUBFIELD_SOURCE, st, bus=bus)
                self._engine.save_history()
            except Exception as exc:  # noqa: BLE001
                logger.debug("wave swarm subfield skipped: %s", exc)
        self._publish(r, bus)
        self._last = r
        return r

    def _publish(self, r: WaveSwarmReading, bus: Any) -> None:
        row = r.to_dict()
        try:
            from aureon.core.bus_trace import append_trace

            append_trace(TRACE_NAME, row)
        except Exception as exc:  # noqa: BLE001
            logger.debug("wave swarm trace skipped: %s", exc)
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            b = bus if bus is not None else get_thought_bus()
            if b is not None:
                b.publish(Thought(source=SUBFIELD_SOURCE, topic="hnc.wave_swarm.calibration", payload=row))
                if r.concerns or not r.available:
                    b.publish(Thought(source=SUBFIELD_SOURCE, topic="hnc.wave_swarm.recalibrate",
                                      payload={"concerns": r.concerns, "blocker": r.blocker,
                                               "recipe_version": r.recipe_version, "ts": r.ts}))
        except Exception as exc:  # noqa: BLE001
            logger.debug("wave swarm thought skipped: %s", exc)

    # ── read-only surface ────────────────────────────────────────────────
    def status(self) -> dict[str, Any]:
        """Latest self-check (this process, else the trace). Read-only, never computes."""
        if self._last is not None:
            return self._last.to_dict()
        row = read_latest_calibration()
        return row if row is not None else {"available": False, "truth_status": "no_data",
                                            "blocker": "no wave swarm check yet", "substrate": "simulated"}


def read_latest_calibration(max_age_s: float = STALE_AFTER_S) -> dict[str, Any] | None:
    """Latest fresh calibration row from the cross-process trace, else ``None``."""
    try:
        from aureon.core.bus_trace import read_trace_latest

        row = read_trace_latest(TRACE_NAME)
    except Exception:  # noqa: BLE001
        return None
    if not row or not isinstance(row.get("ts"), (int, float)):
        return None
    if time.time() - float(row["ts"]) > max_age_s:
        return None
    return row


_organ: WaveSwarmOrgan | None = None


def get_wave_swarm_organ() -> WaveSwarmOrgan:
    """Process-global organ singleton (holds the local field's echo in memory)."""
    global _organ
    if _organ is None:
        _organ = WaveSwarmOrgan()
    return _organ
