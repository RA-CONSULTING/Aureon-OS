import hashlib

import numpy as np
from .schemas import ConversionResult


class BaseDiffractiveWaveAdapter:
    """Shared spatial angular-spectrum diffraction kernel driven strictly by PhysicalWavePacket."""

    def __init__(self, conversion: ConversionResult, num_layers: int = 4, width_m: float = 0.24):
        if not conversion.valid or conversion.physical_packet is None:
            raise ValueError(f"Cannot initialize wave kernel: {conversion.rejection_reason}")
        self.pkt = conversion.physical_packet
        self.provenance = conversion.provenance
        self.num_layers = num_layers
        self.width_m = width_m
        self.nx = len(self.pkt.roughness_profile_m)
        self.dx = width_m / self.nx
        self.x = np.linspace(-width_m / 2, width_m / 2, self.nx)
        self.emitter_x = np.linspace(-0.08, 0.08, 8)
        self.detector_centers = np.linspace(-0.075, 0.075, 4)

        self.masks = []
        for layer in range(num_layers):
            shift = (layer % 2) * (self.pkt.slit_period_m / 2.0)
            mask = (np.cos(2 * np.pi * (self.x + shift) / self.pkt.slit_period_m) > -0.2).astype(float)
            self.masks.append(mask)

    def _propagator(self, k0: float) -> np.ndarray:
        fx = np.fft.fftfreq(self.nx, d=self.dx)
        kx = 2 * np.pi * fx
        kz_sq = k0**2 - kx**2
        kz = np.where(kz_sq >= 0, np.sqrt(np.maximum(kz_sq, 0)), 1j * np.sqrt(np.maximum(-kz_sq, 0)))
        return np.exp(1j * kz * self.pkt.air_gap_m)

    def _synthesize_emitters(self, phases: np.ndarray, thermal_drift: np.ndarray) -> tuple[np.ndarray, float]:
        field = np.zeros(self.nx, dtype=np.complex128)
        for pos, phi in zip(self.emitter_x, phases + thermal_drift):
            field += np.exp(-((self.x - pos) / 0.008) ** 2) * np.exp(1j * phi)
        input_energy = float(np.sum(np.abs(field) ** 2))
        return field, input_energy

    def _measure_detectors(self, field: np.ndarray, input_energy: float) -> dict[str, object]:
        intensities = np.zeros(len(self.detector_centers))
        for idx, center in enumerate(self.detector_centers):
            zone = np.abs(self.x - center) < 0.012
            intensities[idx] = np.sum(np.abs(field[zone]) ** 2)
        eff = float(np.sum(intensities) / (input_energy + 1e-12))
        return {"intensities": intensities, "transmission_efficiency": eff}

    def _null_scramble(self, transmission: np.ndarray, layer: int, thermal_drift: np.ndarray) -> np.ndarray:
        """Falsification null: spatially shuffled slit plates.

        A circular roll of a periodic grating is merely a translation, which still leaves a
        coherent static channel an adaptive controller can learn. The null therefore reshuffles
        the plate's slit geometry (deterministic permutation, seeded from the thermal-drift
        vector) between measurements so no static geometric invariant survives. Both SPSA
        probes inside one control step share the same drift and hence see the same geometry,
        keeping the measurement-only gradient well defined. Deterministic and bit-exact for a
        given drift trajectory.
        """
        digest = hashlib.blake2b(thermal_drift.tobytes() + bytes([layer]), digest_size=8).digest()
        rng = np.random.default_rng(int.from_bytes(digest, "big"))
        return transmission[rng.permutation(self.nx)]

    def forward(self, phases: np.ndarray, thermal_drift: np.ndarray, shuffle_null: bool = False) -> dict[str, object]:
        raise NotImplementedError


class RFDiffractiveAdapter(BaseDiffractiveWaveAdapter):
    """Electromagnetic microwave diffraction + Kerr/magnetite nonlinear phase coupling."""

    def forward(self, phases: np.ndarray, thermal_drift: np.ndarray, shuffle_null: bool = False) -> dict[str, object]:
        k0 = 2 * np.pi * self.pkt.rf_freq_hz / 3e8
        H_air = self._propagator(k0)
        n_complex = self.pkt.rf_refractive_index_real + 1j * self.pkt.rf_extinction_kappa
        rough = np.array(self.pkt.roughness_profile_m)
        field, input_energy = self._synthesize_emitters(phases, thermal_drift)

        for layer in range(self.num_layers):
            mask = self.masks[layer]
            d_eff = (self.pkt.plate_thickness_m + rough) * mask
            n_eff = np.where(mask > 0.5, n_complex, 1.0 + 0j)
            nl_phase = self.pkt.rf_nonlinear_kerr_gamma * mask * (np.abs(field) ** 2)
            transmission = np.exp(1j * k0 * (n_eff - 1.0) * d_eff + 1j * nl_phase)
            if shuffle_null:
                transmission = self._null_scramble(transmission, layer, thermal_drift)
            field = np.fft.ifft(np.fft.fft(field * transmission) * H_air)

        return self._measure_detectors(field, input_energy)


class AcousticPhononicAdapter(BaseDiffractiveWaveAdapter):
    """Ultrasonic pressure-wave diffraction + acoustic impedance mismatch transmission."""

    def forward(self, phases: np.ndarray, thermal_drift: np.ndarray, shuffle_null: bool = False) -> dict[str, object]:
        v_air = 343.0
        z_air = 413.0
        k_air = 2 * np.pi * self.pkt.acoustic_freq_hz / v_air
        k_solid = (2 * np.pi * self.pkt.acoustic_freq_hz / self.pkt.longitudinal_velocity_m_s) + (
            1j * self.pkt.acoustic_attenuation_np_m
        )
        H_air = self._propagator(k_air)
        rough = np.array(self.pkt.roughness_profile_m)
        z_ratio = self.pkt.acoustic_impedance_rayl / z_air
        t_interface = (4.0 * z_ratio) / ((z_ratio + 1.0) ** 2)
        field, input_energy = self._synthesize_emitters(phases, thermal_drift)

        for layer in range(self.num_layers):
            mask = self.masks[layer]
            d_eff = (self.pkt.plate_thickness_m + rough) * mask
            solid_prop = t_interface * np.exp(1j * (k_solid - k_air) * d_eff)
            transmission = np.where(mask > 0.5, solid_prop, 1.0 + 0j)
            if shuffle_null:
                transmission = self._null_scramble(transmission, layer, thermal_drift)
            field = np.fft.ifft(np.fft.fft(field * transmission) * H_air)

        return self._measure_detectors(field, input_energy)
