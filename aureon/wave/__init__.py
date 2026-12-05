"""Aureon wave substrate: dual-packet obsidian diffraction stack, measurement-only
control, wave compute engine, and live dashboards.

Core modules here import only numpy/stdlib. The dashboards (``dashboard`` needs
aiohttp, ``tui`` needs rich) are optional surfaces and stay import-guarded; reach
them by module path:

    python -m aureon.wave.dashboard      # browser dashboard (127.0.0.1:13337)
    python -m aureon.wave.tui            # terminal dashboard (rich)
    python -m aureon.evaluation.wave_proof  # measured .json/.md proof battery
"""

from .compute import WaveComputeEngine, run_compute_benchmark
from .controller import MeasurementOnlySPSAController
from .converter import convert_obsidian_substrate
from .gate_runner import run_full_gate_audit
from .live_state import WaveLiveRun
from .schemas import (
    ConversionResult,
    GateAuditReport,
    GateMetrics,
    HarmonicSubstratePacket,
    PhysicalWavePacket,
    ProvenanceKind,
    ProvenanceRecord,
)
from .substrate_bridge import bridge_state, build_harmonic_reality_field, emit_bridge_telemetry
from .wave_kernels import AcousticPhononicAdapter, RFDiffractiveAdapter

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
    "build_harmonic_reality_field",
    "bridge_state",
    "emit_bridge_telemetry",
    "WaveComputeEngine",
    "run_compute_benchmark",
    "WaveLiveRun",
]
