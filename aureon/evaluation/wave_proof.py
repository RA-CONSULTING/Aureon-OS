"""Measured wave-substrate proof: gate audit + compute benchmark in one report.

House evaluation contract (mirrors brain_proof / qgita_snr): a run is recorded as a
``.json`` + ``.md`` pair with the same stem under ``reports/measured/``, and the
report ``status`` is ``pass`` if and only if every critical check is ok. A figure in
this package is a run, or it is HOLD.

Claim boundary: every figure here is a measurement internal to this kernel stack
(Gate A/B/Null arms and the compute engine's falsification baselines). Nothing in
this report claims standing against external quantum or classical hardware.
"""

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

import json
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aureon.wave.compute import CHANCE_LEVEL, run_compute_benchmark
from aureon.wave.converter import convert_obsidian_substrate
from aureon.wave.gate_runner import evaluate_hnc_telemetry, run_full_gate_audit
from aureon.wave.wave_kernels import AcousticPhononicAdapter, RFDiffractiveAdapter

SCHEMA = "aureon.wave-proof.v1"
REPORT_STEM = "wave"
DEFAULT_MODERNITY_NOTE = __doc__ or ""

OBSIDIAN_FIXTURE: dict[str, Any] = {
    "sample_id": "obs_fixture_01",
    "source_kind": "test-fixture",
    "sio2_wt_pct": 73.5,
    "fe3o4_vol_frac": 0.045,
    "epsilon_r": 6.0,
    "tan_delta": 0.015,
    "density_kg_m3": 2400.0,
    "velocity_m_s": 5800.0,
    "plate_thickness_m": 0.012,
    "roughness_std_m": 0.0008,
}


def _default_root(root: Path | None) -> Path:
    if root is not None:
        return Path(root)
    return Path(__file__).resolve().parents[2]


def _publish(payload: dict[str, Any]) -> Any:
    try:
        from aureon.core.aureon_thought_bus import think

        return think(payload, topic="obsidian_wave.wave_proof", source="obsidian_wave")
    except Exception:
        return None


def evaluate_wave(
    root: Path | None = None,
    *,
    steps: int = 120,
    train_steps: int = 120,
    holdout_steps: int = 40,
    write: bool = True,
) -> dict[str, Any]:
    """
    Run the full measured battery:

      1. Gate audits for both wave lanes (RF + acoustic) - Gate A/B/Null arms.
      2. WaveComputeEngine benchmarks with shuffled-geometry nulls and seeded
         random-phase baselines under an identical drift sequence per arm.
      3. Bit-exact determinism check (repeat of the RF compute benchmark).

    Returns the report dict and, when ``write`` is True, records
    ``reports/measured/wave.json`` + ``wave.md`` at the chosen root.
    """
    root_path = _default_root(root)

    conversion = convert_obsidian_substrate(OBSIDIAN_FIXTURE)
    if conversion.harmonic_packet is None or not conversion.valid:
        raise RuntimeError("wave_proof_fixture_invalid")

    rf_audit = run_full_gate_audit(modality="rf", steps=steps)
    acoustic_audit = run_full_gate_audit(modality="acoustic", steps=steps)

    compute = {
        "rf": run_compute_benchmark(RFDiffractiveAdapter, conversion, train_steps=train_steps, holdout_steps=holdout_steps),
        "acoustic": run_compute_benchmark(AcousticPhononicAdapter, conversion, train_steps=train_steps, holdout_steps=holdout_steps),
    }
    rf_repeat = run_compute_benchmark(RFDiffractiveAdapter, conversion, train_steps=train_steps, holdout_steps=holdout_steps)
    deterministic = (
        rf_repeat["arms"] == compute["rf"]["arms"]
        and rf_repeat["training"] == compute["rf"]["training"]
    )

    hnc_telemetry = evaluate_hnc_telemetry(conversion.harmonic_packet)

    def _acc(bench: dict[str, Any], arm: str) -> float:
        return float(bench["arms"][arm]["routing_accuracy"])

    critical_checks: dict[str, bool] = {
        "rf_gate_a": bool(rf_audit.gate_a_passed),
        "rf_gate_b": bool(rf_audit.gate_b_passed),
        "rf_null_control": bool(rf_audit.null_control_passed),
        "acoustic_gate_a": bool(acoustic_audit.gate_a_passed),
        "acoustic_null_control": bool(acoustic_audit.null_control_passed),
        "rf_routing_accuracy_beats_chance": _acc(compute["rf"], "trained_real") >= CHANCE_LEVEL + 0.25,
        "rf_routing_beats_shuffled_null": compute["rf"]["advantage_vs_shuffled_null"] >= 0.25,
        "rf_routing_beats_random_phase": compute["rf"]["advantage_vs_random_phase"] >= 0.25,
        "acoustic_routing_accuracy_beats_chance": _acc(compute["acoustic"], "trained_real") >= CHANCE_LEVEL + 0.25,
        "acoustic_routing_beats_shuffled_null": compute["acoustic"]["advantage_vs_shuffled_null"] >= 0.25,
        "acoustic_routing_beats_random_phase": compute["acoustic"]["advantage_vs_random_phase"] >= 0.25,
        "deterministic_arms_repeat_identically": bool(deterministic),
    }
    status = "pass" if all(critical_checks.values()) else "hold"

    report: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "status": status,
        "steps": {"gate_audit": steps, "train": train_steps, "holdout": holdout_steps},
        "modality_gates": {"rf": asdict(rf_audit), "acoustic": asdict(acoustic_audit)},
        "compute_benchmarks": compute,
        "critical_checks": critical_checks,
        "hnc_telemetry": hnc_telemetry,
        "claim_boundary": (
            "All figures are measurements internal to this diffraction kernel stack "
            "(Gate A/B/Null arms, shuffled-geometry nulls, seeded random-phase baselines, "
            "chance level 0.25). This report does not claim standing against external "
            "quantum or classical hardware."
        ),
        "diagnostic_note": (
            "logic_table_accuracy (XOR ridge readout) saturates at 1.0 for every geometry "
            "on this fixture and is carried as a diagnostic only; routing_accuracy under "
            "free-running drift is the discriminative compute figure."
        ),
    }

    _publish({"status": status, "critical_checks": critical_checks})

    if write:
        reports_dir = root_path / "reports" / "measured"
        reports_dir.mkdir(parents=True, exist_ok=True)
        (reports_dir / f"{REPORT_STEM}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (reports_dir / f"{REPORT_STEM}.md").write_text(render_wave_markdown(report), encoding="utf-8")
        report["written"] = {
            "json": str(reports_dir / f"{REPORT_STEM}.json"),
            "md": str(reports_dir / f"{REPORT_STEM}.md"),
        }
    return report


def render_wave_markdown(report: dict[str, Any]) -> str:
    """Markdown twin of the JSON proof, in the same stem style as the other proofs."""
    lines: list[str] = []
    lines.append(f"# Wave Substrate Proof ({report['schema']})")
    lines.append("")
    lines.append(f"Generated: `{report['generated_utc']}`")
    lines.append("")
    lines.append(f"**Status: `{report['status']}`** — `{sum(report['critical_checks'].values())}/{len(report['critical_checks'])}` critical checks ok.")
    lines.append("")

    lines.append("## Gate audits")
    lines.append("")
    lines.append("| Modality | Gate A (closed − open) | Gate B (quartz eff − obs eff) | Null margin (closed − null) | Passed |")
    lines.append("|---|---|---|---|---|")
    for modality, audit in report["modality_gates"].items():
        cl = audit["gate_a_closed_loop"]
        ol = audit["gate_a_open_loop"]
        qtz = audit["gate_b_quartz_closed"]
        null = audit["null_shuffled_geometry"]
        lines.append(
            f"| {modality} | {cl['mean_routing_snr_db'] - ol['mean_routing_snr_db']:+.2f} dB "
            f"(CL {cl['mean_routing_snr_db']:.2f} / OL {ol['mean_routing_snr_db']:.2f}) "
            f"| {qtz['transmission_efficiency'] - cl['transmission_efficiency']:+.4f} "
            f"| {cl['mean_routing_snr_db'] - null['mean_routing_snr_db']:+.2f} dB "
            f"| A={audit['gate_a_passed']}, B={audit['gate_b_passed']}, N={audit['null_control_passed']} |"
        )
    lines.append("")

    lines.append("## Wave compute engine (free-running routing holdout)")
    lines.append("")
    lines.append("| Modality | trained_real | shuffled_null | random_phase | vs chance | vs null | vs random |")
    lines.append("|---|---|---|---|---|---|---|")
    for modality, bench in report["compute_benchmarks"].items():
        arms = bench["arms"]
        lines.append(
            f"| {modality} "
            f"| {arms['trained_real']['routing_accuracy']:.4f} "
            f"| {arms['trained_shuffled_null']['routing_accuracy']:.4f} "
            f"| {arms['random_phase']['routing_accuracy']:.4f} "
            f"| {bench['advantage_vs_chance']:+.4f} "
            f"| {bench['advantage_vs_shuffled_null']:+.4f} "
            f"| {bench['advantage_vs_random_phase']:+.4f} |"
        )
    lines.append("")

    lines.append("## Critical checks")
    lines.append("")
    for name, ok in report["critical_checks"].items():
        lines.append(f"- [{'x' if ok else ' '}] {name}")
    lines.append("")

    lines.append("## Claim boundary")
    lines.append("")
    lines.append(report["claim_boundary"])
    lines.append("")
    lines.append(f"> Diagnostic: {report['diagnostic_note']}")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    write = "--no-write" not in argv
    report = evaluate_wave(write=write)
    if write:
        print(f"wrote {report['written']['json']}")
        print(f"wrote {report['written']['md']}")
    print(f"status: {report['status']}")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
