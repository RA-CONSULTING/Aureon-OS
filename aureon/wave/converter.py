import hashlib
import json
from typing import Any
import numpy as np

from .schemas import (
    VALID_PROVENANCE,
    ConversionResult,
    HarmonicSubstratePacket,
    PhysicalWavePacket,
    ProvenanceRecord,
)

REQUIRED_FIELDS: tuple[str, ...] = (
    "sio2_wt_pct",
    "fe3o4_vol_frac",
    "epsilon_r",
    "tan_delta",
    "density_kg_m3",
    "velocity_m_s",
    "plate_thickness_m",
    "roughness_std_m",
)


def _detect_and_normalize(raw_input: dict[str, Any] | str) -> tuple[str, dict[str, Any]]:
    """Detects JSON string, 10-column CSV row, or native dict and maps to canonical keys."""
    if isinstance(raw_input, str):
        stripped = raw_input.strip()
        if stripped.startswith("{"):
            parsed = json.loads(stripped)
            if not isinstance(parsed, dict):
                raise ValueError("json_root_must_be_object")
            return "json_string", parsed
        parts = [p.strip() for p in stripped.split(",")]
        if len(parts) != 10:
            raise ValueError(f"csv_column_count_mismatch:expected_10_got_{len(parts)}")
        return "csv_row", {
            "sample_id": parts[0],
            "source_kind": parts[1],
            "sio2_wt_pct": float(parts[2]),
            "fe3o4_vol_frac": float(parts[3]),
            "epsilon_r": float(parts[4]),
            "tan_delta": float(parts[5]),
            "density_kg_m3": float(parts[6]),
            "velocity_m_s": float(parts[7]),
            "plate_thickness_m": float(parts[8]),
            "roughness_std_m": float(parts[9]),
        }
    if isinstance(raw_input, dict):
        return "native_dict", dict(raw_input)
    raise TypeError(f"unsupported_input_type:{type(raw_input).__name__}")


def convert_obsidian_substrate(
    raw_input: dict[str, Any] | str,
    *,
    nx: int = 256,
    rf_freq_hz: float = 10e9,
    acoustic_freq_hz: float = 1e6,
    air_gap_m: float = 0.025,
    slit_period_m: float = 0.045,
    seed: int = 42,
) -> ConversionResult:
    """
    Validates raw obsidian/dielectric measurements and emits paired harmonic + physical packets.
    Emits no downstream packets when validation fails.
    """
    raw_bytes = json.dumps(raw_input, sort_keys=True, default=str).encode("utf-8")
    digest = hashlib.sha256(raw_bytes).hexdigest()

    try:
        fmt, data = _detect_and_normalize(raw_input)
    except Exception as exc:
        prov = ProvenanceRecord("missing", "unknown", "unparsed", digest, seed)
        return ConversionResult(valid=False, rejection_reason=f"ingest_error:{exc}", provenance=prov)

    sample_id = str(data.get("sample_id", "unnamed_sample"))
    source_kind = str(data.get("source_kind", "missing"))
    prov = ProvenanceRecord(
        source_kind=source_kind if source_kind in VALID_PROVENANCE else "missing",  # type: ignore[arg-type]
        sample_id=sample_id,
        raw_format=fmt,
        digest_sha256=digest,
        seed=seed,
    )

    if source_kind not in VALID_PROVENANCE or source_kind == "missing":
        return ConversionResult(False, "invalid_or_missing_provenance", prov)

    for key in REQUIRED_FIELDS:
        if key not in data or data[key] is None:
            return ConversionResult(False, f"missing_required_field:{key}", prov)

    try:
        sio2 = float(data["sio2_wt_pct"])
        fe3o4 = float(data["fe3o4_vol_frac"])
        eps_r = float(data["epsilon_r"])
        tan_d = float(data["tan_delta"])
        rho = float(data["density_kg_m3"])
        vel = float(data["velocity_m_s"])
        thick = float(data["plate_thickness_m"])
        rough_std = float(data["roughness_std_m"])
    except (TypeError, ValueError):
        return ConversionResult(False, "non_numeric_measurement_value", prov)

    if not (50.0 <= sio2 <= 100.0):
        return ConversionResult(False, "unphysical_sio2_wt_pct", prov)
    if not (0.0 <= fe3o4 <= 0.25):
        return ConversionResult(False, "unphysical_fe3o4_vol_frac", prov)
    if eps_r <= 1.0:
        return ConversionResult(False, "unphysical_permittivity_le_1", prov)
    if tan_d < 0.0:
        return ConversionResult(False, "negative_loss_tangent", prov)
    if rho <= 0.0 or vel <= 0.0:
        return ConversionResult(False, "non_positive_acoustic_medium", prov)
    if thick <= 0.0 or rough_std < 0.0 or rough_std >= thick * 0.5:
        return ConversionResult(False, "invalid_plate_geometry_or_roughness", prov)

    rng = np.random.default_rng(seed)

    # Lane 1: Harmonic substrate packet (phi-scaled resonance + magnetite coupling)
    phi = (1.0 + np.sqrt(5.0)) / 2.0
    f0 = vel / (2.0 * thick)
    modes = [round(float(f0 * (phi**k)), 4) for k in range(4)]
    weights = [round(float(np.exp(-0.35 * k) * max(0.0, 1.0 - tan_d)), 6) for k in range(4)]

    coupling_strength = float(np.clip(fe3o4 * 4.5, 0.0, 0.95))
    coupling = np.eye(4)
    for i in range(4):
        for j in range(4):
            if i != j:
                coupling[i, j] = round(coupling_strength / (abs(i - j) + 1.0), 6)

    damping = float(np.clip(0.5 * tan_d + 0.05 * (rough_std / thick), 1e-6, 0.99))
    nl_gain = float(np.tanh(fe3o4 * 12.0))
    delay_steps = max(1, int(round((thick / vel) * acoustic_freq_hz * 10)))

    harmonic_pkt = HarmonicSubstratePacket(
        mode_frequencies_hz=modes,
        mode_weights=weights,
        dipole_coupling_matrix=coupling.tolist(),
        damping_ratio=round(damping, 6),
        saturating_nonlinearity_gain=round(nl_gain, 6),
        memory_delay_steps=delay_steps,
    )

    # Lane 2: Physical wave packet (RF + acoustic + deterministic surface roughness)
    n_real = float(np.sqrt(eps_r))
    kappa = float(0.5 * n_real * tan_d)
    kerr_gamma = float(fe3o4 * 8.5)
    z_rayl = float(rho * vel)
    alpha_acoustic = float((np.pi * acoustic_freq_hz / vel) * (tan_d + 0.2 * (rough_std / thick)))
    roughness_profile = rng.normal(0.0, rough_std, size=nx).tolist()

    physical_pkt = PhysicalWavePacket(
        rf_freq_hz=rf_freq_hz,
        rf_refractive_index_real=round(n_real, 6),
        rf_extinction_kappa=round(kappa, 6),
        rf_nonlinear_kerr_gamma=round(kerr_gamma, 6),
        acoustic_freq_hz=acoustic_freq_hz,
        density_kg_m3=rho,
        longitudinal_velocity_m_s=vel,
        acoustic_impedance_rayl=round(z_rayl, 2),
        acoustic_attenuation_np_m=round(alpha_acoustic, 6),
        plate_thickness_m=thick,
        air_gap_m=air_gap_m,
        slit_period_m=slit_period_m,
        roughness_profile_m=roughness_profile,
    )

    return ConversionResult(
        valid=True,
        rejection_reason=None,
        provenance=prov,
        harmonic_packet=harmonic_pkt,
        physical_packet=physical_pkt,
        accepted_fields=data,
    )
