"""
Wave-Computer Backends — where an HNC-DWC node's light actually comes from.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

One interface, three sources, each named for what it is:

* ``RecordedNodeBackend`` — a calibrated node REPLAYED from its measured
  output distribution P[instance][window] (the shipped ``hnc_dwc_pool_v3``
  pool: 64 slice8 + 64 slice4 + 24 bv2 nodes). It answers queries; it cannot
  be retrained — asking it to is refused with the reason named.
* ``HNCDWCSimBackend`` — the full HNC-DWC v2 physics simulation (16 emitters
  at 5 GHz, 5 obsidian plates, 5 × 64-pixel HNC-programmable phase planes,
  detector noise). Trainable. Needs the simulation code on disk; when it is
  absent the backend reports itself DARK and refuses — it never fakes light.
* ``ToyLinearBackend`` — a small random linear optical map for fast tests of
  the swarm mechanics. It is not a model of any hardware and says so.

Interface (all backends):
    kind, n_windows, n_instances, answers        — task geometry
    detect(instance, rng) -> int                 — one detection event (one shot)
    distribution(instance) -> list[float]        — current P[instance] (rows sum to 1)
Trainable backends add:
    n_params; read(theta, rng, att=None) -> ndarray (windows × instances, noisy powers)
    load(theta, att) — install trained phases + attenuator gains

HONESTY BOUNDARY: every backend here is simulated or replayed simulation.
Connecting a physical wave computer is a separate, credentialed step.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np

__all__ = ["KINDS", "POOL_PATH", "RecordedNodeBackend", "HNCDWCSimBackend",
           "ToyLinearBackend", "load_pool"]

#: task geometry per node kind: (items per node, has a "none" window)
KINDS: dict[str, dict[str, Any]] = {
    "slice8": {"items": 8, "none": True, "labels": [f"item_{i}" for i in range(8)] + ["none"]},
    "slice4": {"items": 4, "none": True, "labels": [f"item_{i}" for i in range(4)] + ["none"]},
    "bv2": {"items": 4, "none": False, "labels": ["00", "01", "10", "11"]},
}
#: the shipped calibrated pool (simulated nodes, Dec 2026 campaign)
POOL_PATH = Path(__file__).with_name("data") / "hnc_dwc_pool_v3.json"


class _Geometry:
    def _init_geometry(self, kind: str) -> None:
        if kind not in KINDS:
            raise ValueError(f"unknown node kind '{kind}' — known: {sorted(KINDS)}")
        self.kind = kind
        self.labels = list(KINDS[kind]["labels"])
        self.n_windows = len(self.labels)
        self.n_instances = self.n_windows
        self.answers = list(range(self.n_windows))


class RecordedNodeBackend(_Geometry):
    """A calibrated node replayed from its measured output distribution."""

    trainable = False

    def __init__(self, node_id: str, kind: str, P: list[list[float]],
                 energy_on_answer: list[float] | None = None,
                 gains: list[float] | None = None, theta: list[float] | None = None,
                 stack_seed: int | None = None, recipe: str | None = None):
        self._init_geometry(kind)
        P_arr = np.clip(np.asarray(P, float), 0.0, None)
        if P_arr.shape != (self.n_instances, self.n_windows):
            raise ValueError(f"node '{node_id}': P must be {self.n_instances}×{self.n_windows}, "
                             f"got {P_arr.shape}")
        self.P = P_arr / P_arr.sum(1, keepdims=True)
        self._cdf = np.cumsum(self.P, 1)
        self.node_id = str(node_id)
        self.energy_on_answer = energy_on_answer
        self.gains, self.theta = gains, theta
        self.stack_seed, self.recipe = stack_seed, recipe

    def detect(self, instance: int, rng: np.random.Generator) -> int:
        return int(min(np.searchsorted(self._cdf[instance], rng.random()), self.n_windows - 1))

    def distribution(self, instance: int) -> list[float]:
        return self.P[instance].tolist()

    def read(self, *_: Any, **__: Any) -> None:
        raise NotImplementedError(f"node '{self.node_id}' is a recorded replay — retraining needs a "
                                  f"physics backend (HNCDWCSimBackend) or hardware")


def load_pool(path: str | os.PathLike | None = None) -> dict[str, list[RecordedNodeBackend]]:
    """Load the calibrated pool, grouped by kind, in stable node-id order."""
    raw = json.loads(Path(path or POOL_PATH).read_text())
    out: dict[str, list[RecordedNodeBackend]] = {}
    for n in sorted(raw["nodes"], key=lambda n: n["node_id"]):
        out.setdefault(n["kind"], []).append(RecordedNodeBackend(
            n["node_id"], n["kind"], n["P"], n.get("energy_on_answer"), n.get("gains"),
            n.get("theta"), n.get("stack_seed"), n.get("recipe")))
    return out


class _Trainable(_Geometry):
    trainable = True
    sigma_det = 0.0

    def load(self, theta: np.ndarray, att: np.ndarray | None = None) -> None:
        self.theta = np.asarray(theta, float)
        self.att = None if att is None else np.asarray(att, float)

    def _powers(self, theta: np.ndarray) -> np.ndarray:            # windows × instances, noiseless
        raise NotImplementedError

    def read(self, theta: np.ndarray, rng: np.random.Generator,
             att: np.ndarray | None = None) -> np.ndarray:
        """One noisy detector read of every instance; attenuators act BEFORE detector noise."""
        I = self._powers(theta)
        if att is not None:
            I = I * np.asarray(att)[:, None]
        return np.maximum(I + rng.normal(0.0, self.sigma_det, I.shape), 0.0)

    def _require_loaded(self) -> None:
        if getattr(self, "theta", None) is None:
            raise RuntimeError("node not trained/loaded — call load(theta, att) first")

    def distribution(self, instance: int, rng: np.random.Generator | None = None,
                     reps: int = 40) -> list[float]:
        self._require_loaded()
        rng = rng or np.random.default_rng(0)
        acc = np.zeros(self.n_windows)
        for _ in range(reps):
            col = self.read(self.theta, rng, self.att)[:, instance]
            acc += col / (col.sum() + 1e-15)
        return (acc / reps).tolist()

    def detect(self, instance: int, rng: np.random.Generator) -> int:
        """One shot: a noisy read, then one detection event drawn from the window powers."""
        self._require_loaded()
        col = self.read(self.theta, rng, self.att)[:, instance]
        tot = col.sum()
        if tot <= 0:
            return int(rng.integers(self.n_windows))
        return int(min(np.searchsorted(np.cumsum(col / tot), rng.random()), self.n_windows - 1))


class HNCDWCSimBackend(_Trainable):
    """The HNC-DWC v2 physics simulation as a trainable node. DARK when the code is absent."""

    def __init__(self, stack_seed: int, kind: str, sim_root: str | os.PathLike | None = None):
        self._init_geometry(kind)
        self.stack_seed = int(stack_seed)
        self.node_id = f"hnc-dwc-sim-{kind}-{stack_seed}"
        root = Path(sim_root or os.environ.get("AUREON_HNC_DWC_SIM", ""))
        dirs = [root / d for d in ("hnc-obsidian-sim", "hnc-quantum-benchmark", "hnc-dwc-v2")]
        if not str(root) or not all(d.is_dir() for d in dirs):
            self.dark = True
            raise RuntimeError("HNC-DWC simulation DARK — set AUREON_HNC_DWC_SIM (or sim_root) to the "
                               "folder holding hnc-obsidian-sim/, hnc-quantum-benchmark/, hnc-dwc-v2/")
        for d in dirs:
            if str(d) not in sys.path:
                sys.path.insert(0, str(d))
        cwd = os.getcwd()
        try:
            os.chdir(root.parent)                     # the sim resolves its own relative paths
            import hnc_dwc_v2 as V                    # noqa: E402
            import hnc_quantum_benchmark as QB        # noqa: E402
        finally:
            os.chdir(cwd)
        self.dark = False
        self._V = V
        d = V.DWC.__new__(V.DWC)
        d.ops, d.Pin = V.build_ops(self.stack_seed, "obsidian")
        d.npar = 16 + V.N_PLANES * V.NPIX
        if kind == "bv2":
            ph, _ = QB.instances("BV", 2)
            g = np.repeat(np.arange(4), 4)
        else:
            s = KINDS[kind]["items"]
            ph = np.zeros((s + 1, s))
            for m in range(s):
                ph[m, m] = np.pi
            g = np.repeat(np.arange(s), 16 // s)
        d.M = self.n_windows
        d.D = QB.det_masks(d.M)[:, ::V.STRIDE].astype(float)
        d.ph_or, d.ans, d.O = ph, np.arange(d.M), np.exp(1j * ph[:, g])
        self._d = d
        self.n_params = d.npar
        self.n_emitters = 16
        self.sigma_det = float(V.S.SIG_DET)
        self.theta, self.att = None, None

    def _powers(self, theta: np.ndarray) -> np.ndarray:
        return self._d.metric(self._d.forward(np.asarray(theta, float)))

    def emitter_only_start(self, rng: np.random.Generator) -> np.ndarray:
        """The v2 start: 700 HNC cycles on the 16 emitter phases only (planes flat)."""
        return self._V.hnc_train_emit_only(self._d, self.stack_seed, rng)


class ToyLinearBackend(_Trainable):
    """Small random linear optical map — for testing swarm mechanics only, not hardware."""

    def __init__(self, seed: int, kind: str = "slice4", n_modes: int = 24, sigma_det: float = 0.002):
        self._init_geometry(kind)
        self.node_id = f"toy-{kind}-{seed}"
        r = np.random.default_rng(seed)
        self.n_emitters = 16
        self.n_params = self.n_emitters + n_modes
        self._A = (r.normal(size=(n_modes, self.n_emitters)) + 1j * r.normal(size=(n_modes, self.n_emitters))) / 4
        self._B = (r.normal(size=(n_modes, n_modes)) + 1j * r.normal(size=(n_modes, n_modes))) / np.sqrt(n_modes)
        self._D = np.zeros((self.n_windows, n_modes))
        for w, idx in enumerate(np.array_split(np.arange(n_modes), self.n_windows)):
            self._D[w, idx] = 1.0
        s = KINDS[kind]["items"]
        if KINDS[kind]["none"]:
            ph = np.zeros((s + 1, s))
            for m in range(s):
                ph[m, m] = np.pi
        else:
            ph = np.array([[np.pi * (bin(a & x).count("1") % 2) for x in range(4)] for a in range(4)])
        g = np.repeat(np.arange(s), self.n_emitters // s)
        self._O = np.exp(1j * ph[:, g])
        self.sigma_det = float(sigma_det)
        self.theta, self.att = None, None

    def _powers(self, theta: np.ndarray) -> np.ndarray:
        th = np.asarray(theta, float)
        E = self._A @ (self._O * np.exp(1j * th[:self.n_emitters])).T
        E = self._B @ (np.exp(1j * th[self.n_emitters:])[:, None] * E)
        return self._D @ np.abs(E) ** 2 / (self.n_emitters * 4)

    def emitter_only_start(self, rng: np.random.Generator) -> np.ndarray:
        return np.zeros(self.n_params)
