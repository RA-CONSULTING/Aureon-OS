"""Bridge: obsidian-wave substrate packets -> Aureon HarmonicRealityField.

Wires what the harmonic field actually consumes and carries the rest as
explicitly-HOLD telemetry, per the house CLAIM_STATE discipline:

CONSUMED (measured by tests):
    mode_frequencies_hz -> field frequencies (constructor; the house
        sample_rate_below_nyquist() correction lifts the sample rate above
        2x the highest packet mode).
    mode_weights        -> field.substrate.modes[i].weight, renormalized to
        the substrate convention (sum to 1) without touching the deterministic
        phase lattice.

HOLD (carried, not woven in, until the field exposes a consuming hook):
    damping_ratio, saturating_nonlinearity_gain, memory_delay_steps,
    dipole_coupling_matrix. Callers may still pass alpha/beta/tau/g explicitly
    via overrides; nothing is silently mapped.

Telemetry publishes through the never-raise thought bus under the
``obsidian_wave.*`` topic namespace.
"""

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

import hashlib
from typing import Any

from aureon.harmonic.aureon_harmonic_reality import HarmonicRealityField

from .schemas import HarmonicSubstratePacket

_FIELD_OVERRIDE_KEYS: tuple[str, ...] = (
    "alpha",
    "beta",
    "tau",
    "g",
    "delta_t",
    "sample_rate",
    "enable_multiverse",
)

_HOLD_KEYS: tuple[str, ...] = (
    "damping_ratio",
    "saturating_nonlinearity_gain",
    "memory_delay_steps",
    "dipole_coupling_matrix",
)


def _publish(payload: dict[str, Any], topic: str) -> Any:
    """Never-raise thought-bus publish."""
    try:
        from aureon.core.aureon_thought_bus import think

        return think(payload, topic=topic, source="obsidian_wave")
    except Exception:
        return None


def _renormalized_weights(packet: HarmonicSubstratePacket) -> list[float]:
    total = sum(float(w) for w in packet.mode_weights)
    if total <= 0.0:
        raise ValueError("packet_mode_weights_must_sum_positive")
    return [float(w) / total for w in packet.mode_weights]


def build_harmonic_reality_field(
    packet: HarmonicSubstratePacket,
    **field_overrides: Any,
) -> HarmonicRealityField:
    """
    Construct a HarmonicRealityField whose substrate modes carry the packet's
    phi-scaled resonance frequencies and renormalized weights.

    Unknown override keys raise; nothing is silently dropped.
    """
    unknown = [key for key in field_overrides if key not in _FIELD_OVERRIDE_KEYS]
    if unknown:
        raise TypeError(f"unsupported_field_overrides:{sorted(unknown)}")

    field = HarmonicRealityField(
        frequencies=list(packet.mode_frequencies_hz),
        **field_overrides,
    )
    substrate_modes = field.substrate.modes
    normalized = _renormalized_weights(packet)
    if len(substrate_modes) != len(normalized):
        raise RuntimeError(
            f"substrate_mode_count_mismatch:field={len(substrate_modes)}_packet={len(normalized)}"
        )
    for mode, weight in zip(substrate_modes, normalized):
        mode.weight = float(weight)
    return field


def bridge_state(packet: HarmonicSubstratePacket) -> dict[str, Any]:
    """
    Wiring report for a packet: what was consumed, what is held, and a stable
    digest of the bridged harmonic payload (sha256 over the packet geometry).
    """
    consumed = {
        "mode_frequencies_hz": list(packet.mode_frequencies_hz),
        "mode_weights_normalized": _renormalized_weights(packet),
        "mode_count": len(packet.mode_frequencies_hz),
    }
    held = {key: getattr(packet, key) for key in _HOLD_KEYS}
    digest_input = repr(
        (
            tuple(packet.mode_frequencies_hz),
            tuple(packet.mode_weights),
            packet.damping_ratio,
            packet.saturating_nonlinearity_gain,
            packet.memory_delay_steps,
            tuple(tuple(row) for row in packet.dipole_coupling_matrix),
        )
    ).encode("utf-8")
    return {
        "consumed": consumed,
        "held": held,
        "packet_sha256": hashlib.sha256(digest_input).hexdigest(),
        "claims": {
            "mode_wiring": "measured",
            "weight_renormalization": "measured",
            "damping_ratio": "hold",
            "saturating_nonlinearity_gain": "hold",
            "memory_delay_steps": "hold",
            "dipole_coupling_matrix": "hold",
        },
    }


def emit_bridge_telemetry(packet: HarmonicSubstratePacket) -> Any:
    """
    Publish bridge wiring state to the thought bus (topic ``obsidian_wave.bridge``).
    Returns the Thought envelope, or None when the bus is unavailable.
    """
    return _publish(bridge_state(packet), topic="obsidian_wave.bridge")
