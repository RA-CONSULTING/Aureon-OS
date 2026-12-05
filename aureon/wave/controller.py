import numpy as np
from .wave_kernels import BaseDiffractiveWaveAdapter

# Hardware phase shifters cannot slew arbitrarily far in one control cycle; bounding the
# per-step SPSA phase advance keeps the closed loop stable instead of churning around the
# optimum when SNR-gradient magnitudes (in dB) translate to radian-scale jumps.
_MAX_PHASE_STEP_RAD = 0.25


class MeasurementOnlySPSAController:
    """
    Hardware-compatible measurement-only phase controller.
    Reads only receiver detector intensities; never inspects internal medium fields.
    Two-point SPSA with a bounded per-step phase actuator (see _MAX_PHASE_STEP_RAD).
    """

    def __init__(self, num_emitters: int = 8, lr: float = 0.25, delta: float = 0.12, seed: int = 7):
        self.rng = np.random.default_rng(seed)
        self.phases = np.zeros(num_emitters)
        self.lr = lr
        self.delta = delta

    @staticmethod
    def routing_snr_db(intensities: np.ndarray, target_ch: int) -> float:
        target = float(intensities[target_ch])
        crosstalk = float((np.sum(intensities) - target) / max(1, len(intensities) - 1)) + 1e-9
        return float(10.0 * np.log10((target + 1e-9) / crosstalk))

    def step(
        self,
        adapter: BaseDiffractiveWaveAdapter,
        target_ch: int,
        drift: np.ndarray,
        closed_loop: bool = True,
        shuffle_null: bool = False,
    ) -> dict[str, float]:
        if not closed_loop:
            res = adapter.forward(self.phases, drift, shuffle_null=shuffle_null)
            intensities: np.ndarray = res["intensities"]  # type: ignore[assignment]
            return {
                "snr_db": self.routing_snr_db(intensities, target_ch),
                "target_i": float(intensities[target_ch]),
                "eff": float(res["transmission_efficiency"]),  # type: ignore[arg-type]
            }

        pert = self.rng.choice([-1.0, 1.0], size=len(self.phases))
        r_plus = adapter.forward(self.phases + self.delta * pert, drift, shuffle_null=shuffle_null)
        r_minus = adapter.forward(self.phases - self.delta * pert, drift, shuffle_null=shuffle_null)

        snr_plus = self.routing_snr_db(r_plus["intensities"], target_ch)  # type: ignore[arg-type]
        snr_minus = self.routing_snr_db(r_minus["intensities"], target_ch)  # type: ignore[arg-type]
        grad = (snr_plus - snr_minus) / (2.0 * self.delta)

        update = np.clip(self.lr * grad * pert, -_MAX_PHASE_STEP_RAD, _MAX_PHASE_STEP_RAD)
        self.phases = (self.phases + update + np.pi) % (2.0 * np.pi) - np.pi
        res = adapter.forward(self.phases, drift, shuffle_null=shuffle_null)
        intensities = res["intensities"]  # type: ignore[assignment]
        return {
            "snr_db": self.routing_snr_db(intensities, target_ch),
            "target_i": float(intensities[target_ch]),
            "eff": float(res["transmission_efficiency"]),  # type: ignore[arg-type]
        }

    def evaluate_xor_separability(
        self,
        adapter: BaseDiffractiveWaveAdapter,
        drift: np.ndarray,
        shuffle_null: bool = False,
    ) -> float:
        """
        Tests 2-bit phase-encoded XOR separability across the 4 logical inputs:
        (0,0)->0, (0,1)->1, (1,0)->1, (1,1)->0 using a ridge linear readout on detector outputs.
        """
        bit_patterns = [(0, 0), (0, 1), (1, 0), (1, 1)]
        labels = np.array([0.0, 1.0, 1.0, 0.0])
        features = []

        for b0, b1 in bit_patterns:
            encoding = np.zeros_like(self.phases)
            encoding[:4] = b0 * np.pi
            encoding[4:] = b1 * np.pi
            res = adapter.forward(self.phases + encoding, drift, shuffle_null=shuffle_null)
            det: np.ndarray = res["intensities"]  # type: ignore[assignment]
            norm_det = det / (np.sum(det) + 1e-12)
            features.append(np.append(norm_det, 1.0))

        X = np.array(features)
        # Closed-form ridge regression readout (lambda = 1e-4)
        w = np.linalg.solve(X.T @ X + 1e-4 * np.eye(X.shape[1]), X.T @ labels)
        preds = (X @ w) >= 0.5
        accuracy = float(np.mean(preds == (labels >= 0.5)))
        return round(accuracy, 4)
