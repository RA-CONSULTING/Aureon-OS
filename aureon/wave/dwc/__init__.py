"""HNC Diffractive Wave Computing (HNC-DWC) — the paper's computing system, vendored
and runnable from Aureon OS.

Reference: G. Leckey, "Feedback-Trained Diffractive Wave Computing with the Harmonic
Nexus Core" (2026), doi:10.5281/zenodo.24781297. All results are numerical
simulations. The paper's own boundary is enforced by the evaluation: the machine
matches noisy quantum processors at two qubit-equivalents, exceeds them on
one-query Grover at three only under the detected-power metric (0.65% of emitted
power reaches the answer detector), falls below at four (2^N mode requirement),
has no material dependence, and its CHSH parameter stays at the classical bound.

    from aureon.wave.dwc import run_quantum_benchmark, run_v2
    python -m aureon.evaluation.dwc_proof          # full measured report
"""

from .runner import (
    OFFICIAL_DIR,
    RUNTIME_DIR,
    STAGES,
    import_official_modules,
    load_results,
    prepare_runtime_copy,
    run_quantum_benchmark,
    run_stage,
    run_v2,
    stage_results_path,
)

__all__ = [
    "OFFICIAL_DIR",
    "RUNTIME_DIR",
    "STAGES",
    "import_official_modules",
    "load_results",
    "prepare_runtime_copy",
    "run_quantum_benchmark",
    "run_stage",
    "run_v2",
    "stage_results_path",
]
