"""Aureon-OS wave facade for the HNC-DWC C/X-Band archival RF falsification pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from numpy.typing import NDArray

from hnc_rf_benchmark.pipeline import HncDwcArchivalBenchmarkPipeline, run_offline_self_test
from hnc_rf_benchmark.provenance import GateVerdict, ProvenanceEnvelope, TruthStatus


def _emit_thought(record: dict[str, Any]) -> None:
    """Optionally publish provenance-verified RF verdicts to Aureon ThoughtBus."""
    try:
        from aureon.core.aureon_thought_bus import think

        think(
            {
                "trace_id": record.get("provenance", {}).get("trace_id"),
                "terminal_gate": record.get("terminal_gate"),
                "terminal_verdict": record.get("terminal_verdict"),
                "terminal_reason": record.get("terminal_reason"),
                "g1_status": record.get("g1_status"),
            },
            topic="wave.rf_falsification.verdict",
            source="aureon.wave.rf_falsification",
        )
    except Exception:
        return None


def evaluate_archival_candidate(
    env: ProvenanceEnvelope,
    spec_coarse_fine: NDArray[Any] | None,
    obs_context: dict[str, Any],
    *,
    audit_jsonl_path: Path = Path("state/rf_benchmark_audit.jsonl"),
    publish_thought: bool = False,
    record_downstream_diagnostics: bool = False,
) -> dict[str, Any]:
    """Run Gates G0 and G2-G6 fail-closed and optionally publish summary receipt to ThoughtBus."""
    pipeline = HncDwcArchivalBenchmarkPipeline(audit_jsonl_path)
    record = pipeline.evaluate(
        env,
        spec_coarse_fine,
        obs_context,
        record_downstream_diagnostics=record_downstream_diagnostics,
    )
    if publish_thought:
        _emit_thought(record)
    return record


__all__ = [
    "GateVerdict",
    "HncDwcArchivalBenchmarkPipeline",
    "ProvenanceEnvelope",
    "TruthStatus",
    "evaluate_archival_candidate",
    "run_offline_self_test",
]
