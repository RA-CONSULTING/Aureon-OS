from dataclasses import dataclass, field
from typing import Any, Literal

ProvenanceKind = Literal["live", "derived", "cached", "missing", "test-fixture"]
VALID_PROVENANCE: frozenset[str] = frozenset({"live", "derived", "cached", "missing", "test-fixture"})


@dataclass(frozen=True)
class ProvenanceRecord:
    source_kind: ProvenanceKind
    sample_id: str
    raw_format: str
    digest_sha256: str
    seed: int


@dataclass(frozen=True)
class HarmonicSubstratePacket:
    """Normalized harmonic representation for HarmonicRealityField / evaluate_brain."""
    mode_frequencies_hz: list[float]
    mode_weights: list[float]
    dipole_coupling_matrix: list[list[float]]
    damping_ratio: float
    saturating_nonlinearity_gain: float
    memory_delay_steps: int


@dataclass(frozen=True)
class PhysicalWavePacket:
    """Physical boundary and medium parameters for RF and acoustic diffraction kernels."""
    rf_freq_hz: float
    rf_refractive_index_real: float
    rf_extinction_kappa: float
    rf_nonlinear_kerr_gamma: float
    acoustic_freq_hz: float
    density_kg_m3: float
    longitudinal_velocity_m_s: float
    acoustic_impedance_rayl: float
    acoustic_attenuation_np_m: float
    plate_thickness_m: float
    air_gap_m: float
    slit_period_m: float
    roughness_profile_m: list[float]


@dataclass(frozen=True)
class ConversionResult:
    valid: bool
    rejection_reason: str | None
    provenance: ProvenanceRecord
    harmonic_packet: HarmonicSubstratePacket | None = None
    physical_packet: PhysicalWavePacket | None = None
    accepted_fields: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GateMetrics:
    arm_name: str
    mean_routing_snr_db: float
    fringe_lock_std: float
    transmission_efficiency: float
    xor_accuracy: float


@dataclass(frozen=True)
class GateAuditReport:
    modality: str
    provenance: ProvenanceRecord
    hnc_telemetry: dict[str, Any]
    gate_a_closed_loop: GateMetrics
    gate_a_open_loop: GateMetrics
    gate_b_quartz_closed: GateMetrics
    null_shuffled_geometry: GateMetrics
    gate_a_passed: bool
    gate_b_passed: bool
    null_control_passed: bool
