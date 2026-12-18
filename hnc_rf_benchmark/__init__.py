"""HNC-DWC C/X-Band Archival RF Falsification Benchmark (Gates G0 and G2-G6).

Fail-closed provenance enforcement, UTC/TAI/TDB/GPS/GUPPI time synchronization,
open-source archival ingestion across five ecosystems, and sequential multi-gate
RF falsification adhering to Aureon-OS Evidence Before Inference rules.
"""

from .gates import (
    C0,
    CLOCK_CATALOG_MHZ,
    KB,
    gate_g0_provenance_and_comb,
    gate_g2_spatial_localization,
    gate_g3_kinematic_drift_and_vlbi,
    gate_g4_aerospace_mask,
    gate_g5_space_weather_and_roti,
    gate_g6_iq_coherence_bicoherence_stokes,
)
from .provenance import (
    GateResult,
    GateVerdict,
    ProvenanceEnvelope,
    TimeSyncEngine,
    TruthStatus,
    simulation_fallback_allowed,
    verify_file_md5,
)

__all__ = [
    "C0",
    "CLOCK_CATALOG_MHZ",
    "KB",
    "GateResult",
    "GateVerdict",
    "ProvenanceEnvelope",
    "TimeSyncEngine",
    "TruthStatus",
    "gate_g0_provenance_and_comb",
    "gate_g2_spatial_localization",
    "gate_g3_kinematic_drift_and_vlbi",
    "gate_g4_aerospace_mask",
    "gate_g5_space_weather_and_roti",
    "gate_g6_iq_coherence_bicoherence_stokes",
    "simulation_fallback_allowed",
    "verify_file_md5",
]
