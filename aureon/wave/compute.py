"""Wave compute engine: phase-encoded inputs -> diffraction medium -> detector readout.

This is the measured core of the Aureon wave-computing bridge. Discrete inputs are
encoded as emitter phase patterns, computed by physical forward propagation through
the diffractive plate stack (never analytical backpropagation), and read back from
receiver-plane detector intensities only.

Every performance figure is produced against falsification baselines on the same
kernel with an IDENTICAL drift sequence per arm:
  * shuffled-geometry null (``shuffle_null=True``) - re-shuffled slit plates,
  * seeded random-phase baseline - untrained phases, real geometry,
  * chance level (1 / number of detector channels).

Measured finding recorded at build time: the 4-pattern XOR ridge readout saturates
at 1.0 for every geometry (trained, null, random) because four readouts over-fit in
the ridge solve; it is therefore retained only as a diagnostic, never as a compute
claim. The discriminative compute task is free-running routing: hold the trained
(or baseline) phases, advance the drift sequence, and measure how often the signed
channel (argmax) is the assigned target under interference and thermal drift.
"""

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

from typing import Any, Sequence

import numpy as np

from .controller import MeasurementOnlySPSAController
from .wave_kernels import BaseDiffractiveWaveAdapter

DEFAULT_PATTERNS: tuple[tuple[int, int], ...] = ((0, 0), (0, 1), (1, 0), (1, 1))
XOR_LABELS: tuple[int, ...] = (0, 1, 1, 0)
CHANCE_LEVEL = 0.25  # uniform among the 4 detector channels


class WaveComputeEngine:
    """
    Trains an emitter phase vector with the measurement-only SPSA controller so a
    chosen routing channel carries the readout, then answers discrete inputs via
    phase pattern encoding on top of the trained base phases.
    """

    def __init__(
        self,
        adapter_cls: type[BaseDiffractiveWaveAdapter],
        conversion: Any,
        *,
        num_emitters: int = 8,
        lr: float = 0.25,
        delta: float = 0.12,
        seed: int = 7,
        drift_seed: int = 101,
        drift_scale: float = 0.04,
        target_ch: int = 2,
    ):
        self.adapter = adapter_cls(conversion)
        self.controller = MeasurementOnlySPSAController(
            num_emitters=num_emitters, lr=lr, delta=delta, seed=seed
        )
        self.num_emitters = num_emitters
        self.drift = np.zeros(num_emitters)
        self._drift_rng = np.random.default_rng(drift_seed)
        self._drift_scale = drift_scale
        self._baseline_rng = np.random.default_rng(seed + 1)
        self.target_ch = target_ch
        self._trained_steps = 0

    # ------------------------------------------------------------------ drift
    def _advance_drift(self) -> np.ndarray:
        self.drift = self.drift + self._drift_rng.normal(0.0, self._drift_scale, size=self.num_emitters)
        return self.drift

    def _drift_guard(self) -> tuple[np.ndarray, Any]:
        """Snapshot drift + its RNG state so a benchmark arm sees a fixed sequence."""
        return self.drift.copy(), self._drift_rng.bit_generator.state

    def _drift_restore(self, guard: tuple[np.ndarray, Any]) -> None:
        self.drift = guard[0].copy()
        self._drift_rng.bit_generator.state = guard[1]

    # ------------------------------------------------------------- properties
    @property
    def base_phases(self) -> np.ndarray:
        return self.controller.phases

    # ------------------------------------------------------------------ train
    def train_routing(self, steps: int = 120) -> dict[str, float]:
        """Closed-loop SPSA steering toward target_ch; detector readings only."""
        snrs: list[float] = []
        for _ in range(steps):
            drift = self._advance_drift()
            out = self.controller.step(self.adapter, target_ch=self.target_ch, drift=drift, closed_loop=True)
            snrs.append(float(out["snr_db"]))
        self._trained_steps += steps
        steady = np.array(snrs[-max(1, min(50, steps)):])
        return {
            "steady_routing_snr_db": round(float(np.mean(steady)), 2),
            "trained_steps": self._trained_steps,
        }

    # ---------------------------------------------------------------- compute
    def encoding(self, bits: Sequence[int]) -> np.ndarray:
        """Contiguous emitter blocks carry one bit each, encoded as 0 or pi."""
        n_bits = len(bits)
        if n_bits <= 0 or self.num_emitters % n_bits != 0:
            raise ValueError(f"bits_not_encodable:{n_bits}_emitters_{self.num_emitters}")
        block = self.num_emitters // n_bits
        encoding = np.zeros(self.num_emitters)
        for i, bit in enumerate(bits):
            encoding[i * block : (i + 1) * block] = float(bit) * np.pi
        return encoding

    def run_pattern(self, bits: Sequence[int], *, shuffle_null: bool = False, phases: np.ndarray | None = None) -> dict[str, Any]:
        """Forward one encoded pattern; returns normalized detector readout + argmax."""
        base = self.base_phases if phases is None else phases
        res = self.adapter.forward(base + self.encoding(bits), self.drift, shuffle_null=shuffle_null)
        intensities: np.ndarray = res["intensities"]  # type: ignore[assignment]
        normalized = intensities / (float(np.sum(intensities)) + 1e-12)
        return {
            "bits": tuple(bits),
            "normalized_detectors": normalized,
            "argmax": int(np.argmax(intensities)),
        }

    def response_matrix(self, *, shuffle_null: bool = False, phases: np.ndarray | None = None) -> np.ndarray:
        """Rows = patterns, cols = detector channels (normalized readouts)."""
        rows = [self.run_pattern(p, shuffle_null=shuffle_null, phases=phases)["normalized_detectors"] for p in DEFAULT_PATTERNS]
        return np.array(rows)

    def signature_channels(self, *, shuffle_null: bool = False, phases: np.ndarray | None = None) -> int:
        """Distinct detector channels the distinct inputs route to (argmax map). Diagnostic."""
        argmaxes = [self.run_pattern(p, shuffle_null=shuffle_null, phases=phases)["argmax"] for p in DEFAULT_PATTERNS]
        return len(set(argmaxes))

    def logic_table_accuracy(self, *, shuffle_null: bool = False, phases: np.ndarray | None = None) -> float:
        """XOR truth-table separability via ridge readout. Diagnostic (saturates at 1.0
        for all geometries on the 4-pattern fixture; see module docstring)."""
        bit_patterns = [list(p) for p in DEFAULT_PATTERNS]
        labels = np.array([float(x) for x in XOR_LABELS])
        features = []
        for bits in bit_patterns:
            res = self.adapter.forward((self.base_phases if phases is None else phases) + self.encoding(bits), self.drift, shuffle_null=shuffle_null)
            det: np.ndarray = res["intensities"]  # type: ignore[assignment]
            norm_det = det / (np.sum(det) + 1e-12)
            features.append(np.append(norm_det, 1.0))
        X = np.array(features)
        w = np.linalg.solve(X.T @ X + 1e-4 * np.eye(X.shape[1]), X.T @ labels)
        preds = (X @ w) >= 0.5
        return round(float(np.mean(preds == (labels >= 0.5))), 4)

    def random_phases(self) -> np.ndarray:
        """Seeded untrained phase vector: the random-phase falsification baseline."""
        rng = np.random.default_rng(1975)
        return rng.uniform(-np.pi, np.pi, size=self.num_emitters)

    # ---------------------------------------------------------------- holdout
    def routing_holdout(self, *, steps: int = 40, shuffle_null: bool = False, phases: np.ndarray | None = None) -> dict[str, float]:
        """
        Free-running routing accuracy: hold phases fixed (no control updates), advance
        the same fresh drift sequence, and measure how often the readout channel that
        dominates detector intensities (argmax) is the assigned target channel, plus
        the mean power fraction the target channel carries. Detector readings only.
        """
        guard = self._drift_guard()
        hits = 0
        power = 0.0
        try:
            for _ in range(steps):
                drift = self._advance_drift()
                base = self.base_phases if phases is None else phases
                res = self.adapter.forward(base, drift, shuffle_null=shuffle_null)
                ints: np.ndarray = res["intensities"]  # type: ignore[assignment]
                hits += int(int(np.argmax(ints)) == self.target_ch)
                power += float(ints[self.target_ch]) / (float(np.sum(ints)) + 1e-12)
        finally:
            self._drift_restore(guard)
        return {
            "routing_accuracy": round(hits / steps, 4),
            "target_power_fraction": round(power / steps, 4),
            "steps": steps,
        }

    # -------------------------------------------------------------- benchmark
    def benchmark(self, *, train_steps: int = 120, holdout_steps: int = 40) -> dict[str, Any]:
        """
        Full falsifiable compute measurement. Each arm sees an IDENTICAL drift
        sequence (snapshot/restore around every arm) on the identical kernel:

          trained_real            - SPSA-trained phases, true slit geometry
          trained_shuffled_null   - same trained phases, re-shuffled slit plates
          random_phase            - seeded untrained phases, true geometry
          random_phase_null       - untrained phases, re-shuffled plates

        The discriminative compute figure is free-running routing accuracy; the XOR
        ridge readout is recorded as a saturating diagnostic only.
        """
        train_report = self.train_routing(steps=train_steps)
        trained_phases = self.base_phases.copy()
        random_phases = self.random_phases()

        arms: dict[str, dict[str, Any]] = {}
        for arm_name, shuffle_null, phases in (
            ("trained_real", False, trained_phases),
            ("trained_shuffled_null", True, trained_phases),
            ("random_phase", False, random_phases),
            ("random_phase_null", True, random_phases),
        ):
            guard = self._drift_guard()
            try:
                holdout = self.routing_holdout(steps=holdout_steps, shuffle_null=shuffle_null, phases=phases)
                diagnostics = {
                    "logic_table_accuracy": self.logic_table_accuracy(shuffle_null=shuffle_null, phases=phases),
                    "signature_channels": self.signature_channels(shuffle_null=shuffle_null, phases=phases),
                    "response_matrix": self.response_matrix(shuffle_null=shuffle_null, phases=phases).round(6).tolist(),
                }
                arms[arm_name] = {**holdout, **diagnostics}
            finally:
                self._drift_restore(guard)

        real, null, rand = arms["trained_real"], arms["trained_shuffled_null"], arms["random_phase"]
        return {
            "training": train_report,
            "arms": arms,
            "advantage_vs_chance": round(real["routing_accuracy"] - CHANCE_LEVEL, 4),
            "advantage_vs_shuffled_null": round(real["routing_accuracy"] - null["routing_accuracy"], 4),
            "advantage_vs_random_phase": round(real["routing_accuracy"] - rand["routing_accuracy"], 4),
            "patterns": [list(p) for p in DEFAULT_PATTERNS],
            "labels_xor": list(XOR_LABELS),
            "chance_level": CHANCE_LEVEL,
            "diagnostic_note": "logic_table_accuracy saturates at 1.0 for all geometries on this fixture; routing_accuracy is the discriminative compute figure",
        }


def run_compute_benchmark(adapter_cls: type[BaseDiffractiveWaveAdapter], conversion: Any, *, train_steps: int = 120, holdout_steps: int = 40, seed: int = 7) -> dict[str, Any]:
    """One-shot benchmark convenience: fresh engine per conversion, measured only."""
    engine = WaveComputeEngine(adapter_cls, conversion, seed=seed)
    return engine.benchmark(train_steps=train_steps, holdout_steps=holdout_steps)
