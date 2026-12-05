"""Compatibility shim -> canonical implementation: `aureon.wave.gate_runner`."""

from aureon.wave.gate_runner import *  # noqa: F401,F403
from aureon.wave.gate_runner import (  # noqa: F401
    _run_arm,
    evaluate_hnc_telemetry,
    run_full_gate_audit,
)

if __name__ == "__main__":
    import sys

    from dataclasses import asdict
    import json

    selected_modality = sys.argv[1] if len(sys.argv) > 1 else "rf"
    report = run_full_gate_audit(modality=selected_modality)
    print(json.dumps(asdict(report), indent=2))
