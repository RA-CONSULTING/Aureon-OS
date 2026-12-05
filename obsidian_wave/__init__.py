"""Compatibility shim: canonical implementation lives at `aureon.wave`.

Keeps the original import surface (`obsidian_wave.*` acceptance commands and
any downstream `from obsidian_wave...` imports) working bit-identically while
`python -m obsidian_wave.test_obsidian_wave` and `python -m obsidian_wave.gate_runner`
delegate to the canonical modules.
"""

from aureon.wave import (
    ConversionResult,
    GateAuditReport,
    GateMetrics,
    HarmonicSubstratePacket,
    PhysicalWavePacket,
    ProvenanceKind,
    ProvenanceRecord,
    AcousticPhononicAdapter,
    MeasurementOnlySPSAController,
    RFDiffractiveAdapter,
    convert_obsidian_substrate,
    run_full_gate_audit,
)
from aureon.wave import controller, converter, gate_runner, schemas, wave_kernels  # noqa: F401

__all__ = [
    "ProvenanceKind",
    "ProvenanceRecord",
    "HarmonicSubstratePacket",
    "PhysicalWavePacket",
    "ConversionResult",
    "GateMetrics",
    "GateAuditReport",
    "convert_obsidian_substrate",
    "RFDiffractiveAdapter",
    "AcousticPhononicAdapter",
    "MeasurementOnlySPSAController",
    "run_full_gate_audit",
]
