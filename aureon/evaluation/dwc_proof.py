"""Measured proof for the HNC-DWC computing system (paper: doi:10.5281/zenodo.24781297).

Three measured layers, each labelled with its source:

1. QUANTUM REFERENCE (reproduced here, ~10 s): the official module's density-matrix
   models re-derive the BV/Grover success tables and CHSH values for Quantinuum
   Helios, Google Willow, IBM Heron r3 and the ideal machine. These must match the
   published package exactly and are the numbers every claim is graded against.

2. DWC v2 REDUCED-BUDGET TRAINING (reproduced here, several minutes): the official
   v2 engine (transfer matrices, HNC momentum-SPSA, noisy detector reads) is trained
   on one seed per cell with a smaller cycle budget than the paper's 6000 because
   this machine's BLAS is ~100x slower than the paper's 8-core reference. The
   measured success must rise well above the untrained/emitters-only level.

3. FULL TABLE (vendored published results, integrity-checked): the paper's six-seed
   Table 4 cells ship with the package and are seed-locked code output. The proof
   verifies they match the paper's stated values and grades the pre-registered
   boundaries on them (N=2 vs Willow, N=3 Grover above the 0.78 one-query bound and
   all processors with a 0.65% energy cost, N=4 below processors, classical CHSH<=2,
   material independence). `--full` re-runs the official stages (hours on this box).

All figures are numerical simulations. Writes reports/measured/dwc.json + dwc.md;
status = pass iff every critical check passes.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

from aureon.wave.dwc import (
    import_official_modules,
    load_results,
    prepare_runtime_copy,
    run_quantum_benchmark,
    run_v2,
    stage_results_path,
)

SCHEMA = "aureon.dwc-proof.v1"
REPORT_STEM = "dwc"
PROVENANCE = {
    "doi": "10.5281/zenodo.24781297",
    "title": "Feedback-Trained Diffractive Wave Computing with the Harmonic Nexus Core",
    "kind": "numerical_simulation",
    "package": "hnc_dwc_code_zenodo.zip (vendored under aureon/wave/dwc/official)",
}

# paper Table 4 headline cells (success), for integrity checks
TABLE4 = {
    ("obsidian", "BV", 2): 0.994,
    ("obsidian", "Grover1", 2): 0.993,
    ("obsidian", "BV", 3): 0.904,
    ("obsidian", "Grover1", 3): 0.891,
    ("obsidian", "BV", 4): 0.547,
    ("obsidian", "Grover1", 4): 0.239,
}


def _default_root(root: Path | None) -> Path:
    if root is not None:
        return Path(root)
    return Path(__file__).resolve().parents[2]


def _publish(payload: dict[str, Any]) -> Any:
    try:
        from aureon.core.aureon_thought_bus import think

        return think(payload, topic="obsidian_wave.dwc_proof", source="obsidian_wave")
    except Exception:
        return None


# --------------------------------------------------------------------------- fast layers
def measure_quantum_table(timeout_placeholder: int = 0) -> dict[str, Any]:
    """Re-derive the official quantum table + CHSH with the official code (deterministic)."""
    modules = import_official_modules()
    qb = modules["QB"]
    hardware = qb.HARDWARE
    quantum: dict[str, Any] = {}
    for n in (2, 3, 4):
        k = qb.grover_opt_iters(n)
        row: dict[str, Any] = {
            "random_guess": 1.0 / 2**n,
            "ideal_wave_2^N_modes": {"BV": qb.wave_ideal_bv(n), "Grover1": qb.wave_ideal_grover1(n)},
            "ideal_QC": {"BV": qb.qc_bv(n, None), "Grover1": qb.qc_grover(n, None, 1), "GroverOpt": qb.qc_grover(n, None, k)},
            "grover_opt_iters": k,
        }
        for name, hw in hardware.items():
            row[name] = {"BV": qb.qc_bv(n, hw), "Grover1": qb.qc_grover(n, hw, 1), "GroverOpt": qb.qc_grover(n, hw, k)}
        quantum[str(n)] = row
    chsh = {
        "ideal_QC": qb.qc_chsh(None),
        "classical_wave_random_phase": float(qb.classical_wave_chsh()),
        "classical_bound_any_LHV": 2.0,
        **{name: qb.qc_chsh(hw) for name, hw in hardware.items()},
    }
    return {"quantum": quantum, "chsh": chsh}


def _train_reduced(dwc, seed: int, rng: np.random.Generator, emitter_cycles: int, plane_cycles: int, delta: float = 0.15):
    """Same HNC momentum-SPSA rule as the official script, with a bounded cycle budget."""
    n = dwc.npar
    hr = np.random.default_rng(seed + 1)
    theta = np.zeros(n)
    v_emit = np.zeros(16)
    for _ in range(emitter_cycles):
        dl = np.zeros(n)
        dl[:16] = 0.3 * hr.choice([-1.0, 1.0], 16)
        jp = dwc.success(theta + dl, True, rng)[0].mean()
        jm = dwc.success(theta - dl, True, rng)[0].mean()
        g = (jp - jm) / (abs(jp) + abs(jm) + 1e-9)
        v_emit = 0.82 * v_emit + 1.5 * g * dl[:16]
        theta[:16] += 0.72 * v_emit
    v = np.zeros(n)
    hr = np.random.default_rng(seed)
    for _ in range(plane_cycles):
        dl = delta * hr.choice([-1.0, 1.0], n)
        jp = dwc.success(theta + dl, True, rng)[0].mean()
        jm = dwc.success(theta - dl, True, rng)[0].mean()
        g = (jp - jm) / (abs(jp) + abs(jm) + 1e-9)
        v = 0.82 * v + 1.5 * g * dl
        theta = theta + 0.72 * v
    return theta


def measure_reduced_v2(
    cells: tuple[tuple[str, int], ...] = (("BV", 2), ("Grover1", 2), ("Grover1", 3)),
    *,
    seed: int = 42,
    material: str = "obsidian",
    emitter_cycles: int = 150,
    plane_cycles: int = 900,
) -> dict[str, Any]:
    """Train the official v2 engine on a reduced budget; report untrained -> trained success."""
    modules = import_official_modules()
    v2 = modules["V2"]
    rng = np.random.default_rng(seed + 900)
    results: dict[str, Any] = {}
    for task, n in cells:
        engine = v2.DWC(seed, material, task, n)
        untrained = float(engine.success(np.zeros(engine.npar), True, rng)[0].mean())
        theta = _train_reduced(engine, seed, rng, emitter_cycles, plane_cycles)
        trained_runs = [engine.success(theta, True, rng) for _ in range(5)]
        trained = float(np.mean([r[0].mean() for r in trained_runs]))
        energy = float(np.mean([r[1].mean() for r in trained_runs]))
        results[f"{material}|{task}|{n}"] = {
            "untrained_success": round(untrained, 4),
            "reduced_budget_success": round(trained, 4),
            "energy_on_answer": round(energy, 6),
            "emitter_cycles": emitter_cycles,
            "plane_cycles": plane_cycles,
            "seed": seed,
        }
    return results


# --------------------------------------------------------------------------- proof
def evaluate_dwc(
    root: Path | None = None,
    *,
    run_benchmarks: bool = True,
    full_official: bool = False,
    timeout_quantum_s: float = 1800.0,
    timeout_v2_s: float = 5400.0,
    write: bool = True,
) -> dict[str, Any]:
    """Measure, re-derive, and grade the HNC-DWC computing system."""
    root_path = _default_root(root)
    run_log: dict[str, Any] = {}

    published_quantum = load_results("quantum", published=True)
    published_v2 = load_results("v2", published=True)

    fresh_quantum = measure_quantum_table()
    run_log["quantum_reproduced_in_process"] = True

    reduced_v2: dict[str, Any] = {}
    if run_benchmarks:
        reduced_v2 = measure_reduced_v2()
        run_log["reduced_v2_cells"] = sorted(reduced_v2)

    if full_official:
        prepare_runtime_copy()
        q_run = run_quantum_benchmark(timeout_s=timeout_quantum_s, prepared=True)
        run_log["official_quantum"] = {k: q_run[k] for k in ("returncode", "log")}
        if q_run["returncode"] != 0:
            raise RuntimeError(f"quantum_benchmark_failed:see {q_run['log']}")
        v2_run = run_v2(timeout_s=timeout_v2_s, prepared=True)
        run_log["official_v2"] = {k: v2_run[k] for k in ("returncode", "log")}
        if v2_run["returncode"] != 0:
            raise RuntimeError(f"dwc_v2_failed:see {v2_run['log']}")
        published_quantum = load_results("quantum")
        published_v2 = load_results("v2")

    # ---- reproduction of the deterministic quantum table
    def _cells(results: dict[str, Any]) -> dict[str, float]:
        cells: dict[str, float] = {}
        for n in (2, 3, 4):
            for device, payload in results["quantum"][str(n)].items():
                if isinstance(payload, dict):
                    for task, value in payload.items():
                        cells[f"{n}|{device}|{task}"] = float(value)
        return cells

    fresh_cells = _cells(fresh_quantum)
    published_cells = _cells(published_quantum)
    quantum_diff = max(
        (abs(fresh_cells[key] - published_cells[key]) for key in fresh_cells if key in published_cells),
        default=float("inf"),
    )

    # ---- published Table 4 integrity
    dwc = published_v2["dwc"]
    table4_diff = max(abs(dwc[f"{m}|{t}|{n}|hnc_planes"]["success"] - expected) for (m, t, n), expected in TABLE4.items())

    q = published_v2["quantum"]
    def qcell(n, device, task):
        return float(q[str(n)][device][task])

    n2_bv = float(dwc["obsidian|BV|2|hnc_planes"]["success"])
    n2_grover = float(dwc["obsidian|Grover1|2|hnc_planes"]["success"])
    n3_cell = dwc["obsidian|Grover1|3|hnc_planes"]
    n3_grover = float(n3_cell["success"])
    n3_energy = float(n3_cell["energy_on_answer"])
    n4_bv = float(dwc["obsidian|BV|4|hnc_planes"]["success"])
    n4_grover = float(dwc["obsidian|Grover1|4|hnc_planes"]["success"])
    willow_bv2 = qcell(2, "Google Willow (105 SC)", "BV")
    willow_grover2 = qcell(2, "Google Willow (105 SC)", "Grover1")
    ideal_grover3 = qcell(3, "ideal_QC", "Grover1")
    processors_grover3 = max(
        qcell(3, device, "Grover1")
        for device in ("Quantinuum Helios (98 ions)", "Google Willow (105 SC)", "IBM Heron r3 (156 SC)")
    )
    willow_bv4 = qcell(4, "Google Willow (105 SC)", "BV")
    willow_grover4 = qcell(4, "Google Willow (105 SC)", "Grover1")

    material_diffs = {}
    for task in ("BV", "Grover1"):
        for n in (2, 3):
            material_diffs[f"{task}|{n}"] = round(
                abs(float(dwc[f"obsidian|{task}|{n}|hnc_planes"]["success"]) - float(dwc[f"quartz|{task}|{n}|hnc_planes"]["success"])), 6
            )

    chsh = fresh_quantum["chsh"]
    processors_chsh = [
        float(chsh[device])
        for device in ("Quantinuum Helios (98 ions)", "Google Willow (105 SC)", "IBM Heron r3 (156 SC)")
    ]

    reduced_ok = {
        key: cell["reduced_budget_success"] > 0.55 and cell["reduced_budget_success"] > cell["untrained_success"]
        for key, cell in reduced_v2.items()
    } or {"not_run": False}

    critical_checks = {
        "quantum_table_reproduced_exactly": quantum_diff <= 1e-9,
        "published_table4_matches_paper": table4_diff <= 0.003,
        "reduced_budget_v2_training_improves_over_untrained": all(reduced_ok.values()),
        "n2_bv_meets_willow": n2_bv >= willow_bv2,
        "n2_grover_meets_willow": n2_grover >= willow_grover2,
        "n3_grover_above_ideal_one_query_bound": n3_grover >= ideal_grover3,
        "n3_grover_beats_all_modelled_processors": n3_grover >= processors_grover3,
        "n3_grover_energy_cost_under_2pct": n3_energy <= 0.02,
        "n4_below_processors_bv": n4_bv < willow_bv4,
        "n4_below_processors_grover": n4_grover < willow_grover4,
        "chsh_classical_at_or_below_2": float(chsh["classical_wave_random_phase"]) <= 2.0,
        "chsh_processors_exceed_2_4": min(processors_chsh) > 2.4,
        "material_independence_within_0p01": max(material_diffs.values()) <= 0.01,
    }
    status = "pass" if all(critical_checks.values()) else "hold"

    sources = {
        "quantum_table": "reproduced_in_process (official module functions, deterministic)",
        "chsh": "reproduced_in_process",
        "reduced_v2": "reproduced_in_process (reduced cycle budget on this machine)",
        "table4_claims": "vendored_published (six-seed official package results, integrity-checked)",
    }

    report: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "status": status,
        "provenance": {**PROVENANCE, "sources": sources},
        "runs": run_log,
        "fresh_quantum_paths": {
            "published": str(stage_results_path("quantum", published=True)),
            "runtime": str(stage_results_path("quantum")),
        },
        "reproduction": {
            "quantum_table_max_abs_diff": quantum_diff,
            "table4_max_abs_diff": round(table4_diff, 6),
            "reduced_v2": reduced_v2,
        },
        "headline": {
            "n2_bv": n2_bv,
            "n2_grover": n2_grover,
            "willow_n2_bv": willow_bv2,
            "willow_n2_grover": willow_grover2,
            "n3_grover": n3_grover,
            "n3_grover_energy_fraction": n3_energy,
            "ideal_one_query_n3": ideal_grover3,
            "best_processor_grover_n3": processors_grover3,
            "n4_bv": n4_bv,
            "n4_grover": n4_grover,
            "chsh_classical_wave": float(chsh["classical_wave_random_phase"]),
            "chsh_processors": processors_chsh,
            "material_success_diffs": material_diffs,
        },
        "dwc_cells": dwc,
        "quantum_table": q,
        "critical_checks": critical_checks,
        "claim_boundary": (
            "All figures are numerical simulations. Quantum tables and CHSH are re-derived here "
            "from the official module (deterministic, exact match required). The six-seed Table 4 "
            "numbers are the seed-locked vendored package outputs (integrity-checked against the "
            "paper); this machine (4 cores, ~100x slower BLAS than the paper's reference) only "
            "re-runs a reduced-budget v2 training. Success is normalised to detected power: at N=3 "
            "Grover the paper's 0.89 costs 0.65% of emitted power on the answer detector. No "
            "hardware measurement, no entanglement, no scaling advantage beyond N=3."
        ),
    }

    _publish({"status": status, "critical_checks": critical_checks})

    if write:
        reports_dir = root_path / "reports" / "measured"
        reports_dir.mkdir(parents=True, exist_ok=True)
        (reports_dir / f"{REPORT_STEM}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (reports_dir / f"{REPORT_STEM}.md").write_text(render_dwc_markdown(report), encoding="utf-8")
        report["written"] = {
            "json": str(reports_dir / f"{REPORT_STEM}.json"),
            "md": str(reports_dir / f"{REPORT_STEM}.md"),
        }
    return report


def render_dwc_markdown(report: dict[str, Any]) -> str:
    h = report["headline"]
    lines = [f"# HNC-DWC Computing Proof ({report['schema']})", ""]
    lines.append(f"Generated: `{report['generated_utc']}`")
    lines.append("")
    lines.append(f"**Status: `{report['status']}`** — "
                 f"`{sum(report['critical_checks'].values())}/{len(report['critical_checks'])}` critical checks ok.")
    lines.append("")
    lines.append("## Reproduction")
    lines.append("")
    lines.append(f"- quantum table max |Δ| vs published: `{report['reproduction']['quantum_table_max_abs_diff']:.2e}` (fresh, in-process)")
    lines.append(f"- Table 4 max |Δ| vs paper values: `{report['reproduction']['table4_max_abs_diff']:.4f}` (vendored package)")
    reduced = report["reproduction"]["reduced_v2"]
    if reduced:
        lines.append("")
        lines.append("| Reduced-budget v2 cell | untrained | trained (measured) | energy on answer |")
        lines.append("|---|---|---|---|")
        for key, cell in reduced.items():
            lines.append(f"| {key} | {cell['untrained_success']:.3f} | {cell['reduced_budget_success']:.3f} "
                         f"| {cell['energy_on_answer'] * 100:.2f}% |")
        lines.append("")
        lines.append(f"> Reduced budget: {list(reduced.values())[0]['emitter_cycles']} emitter + "
                     f"{list(reduced.values())[0]['plane_cycles']} plane cycles per cell on this machine "
                     "(paper: 700 + 6000 across six seeds).")
    lines.append("")
    lines.append("## Headline (qubit-equivalents, vendored published results)")
    lines.append("")
    lines.append("| Quantity | Measured | Reference |")
    lines.append("|---|---|---|")
    lines.append(f"| N=2 BV (v2) | {h['n2_bv']:.3f} | Willow {h['willow_n2_bv']:.3f} |")
    lines.append(f"| N=2 Grover1 (v2) | {h['n2_grover']:.3f} | Willow {h['willow_n2_grover']:.3f} |")
    lines.append(f"| N=3 Grover1 (v2) | {h['n3_grover']:.3f} | ideal one-query {h['ideal_one_query_n3']:.2f}; best processor {h['best_processor_grover_n3']:.3f} |")
    lines.append(f"| N=3 Grover1 energy on answer | {h['n3_grover_energy_fraction'] * 100:.2f}% | paper: 0.65% |")
    lines.append(f"| N=4 BV / Grover1 (v2) | {h['n4_bv']:.3f} / {h['n4_grover']:.3f} | below processors |")
    lines.append(f"| CHSH classical wave | {h['chsh_classical_wave']:.3f} | ≤ 2 (classical bound) |")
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
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    write = "--no-write" not in argv
    full = "--full" in argv
    report = evaluate_dwc(run_benchmarks=True, full_official=full, write=write)
    if report.get("written"):
        print(f"wrote {report['written']['json']}")
        print(f"wrote {report['written']['md']}")
    print(f"status: {report['status']}")
    for name, ok in report["critical_checks"].items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
