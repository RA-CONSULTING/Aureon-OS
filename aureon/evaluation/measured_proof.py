"""Write the measured-proof bundle. Numbers come from these functions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from aureon.evaluation.auris_node_eval import render_auris_markdown
from aureon.evaluation.brain_proof import evaluate_brain, render_brain_markdown
from aureon.evaluation.organism_proof import evaluate_organism, render_organism_markdown
from aureon.evaluation.qgita_snr_benchmark import render_qgita_markdown


def _dump(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def dataset_solution_smoke(root: Path, limit: int = 5) -> dict[str, Any]:
    """Execute the dataset's own HumanEval solutions. Not a model score."""

    from aureon.autonomous.self_coder_benchmark import (
        BenchmarkChildRefused,
        _dataset_label,
        _humaneval_path,
        _load_jsonl,
        _run_python,
        humaneval_reference_program,
        humaneval_tests,
    )

    path = _humaneval_path(root)
    if path is None:
        return {
            "verdict": "HOLD",
            "counts_as_model_score": False,
            "reason": "HumanEval jsonl is not in this checkout",
            "passed": None,
            "total": 0,
            "results": [],
        }
    rows = _load_jsonl(path)[:limit]
    results: list[dict[str, Any]] = []
    passed = 0
    for row in rows:
        try:
            ok = _run_python(humaneval_reference_program(row), humaneval_tests(row))
        except BenchmarkChildRefused as exc:
            return {
                "verdict": "HOLD",
                "counts_as_model_score": False,
                "reason": str(exc),
                "passed": passed,
                "total": len(rows),
                "results": results,
            }
        results.append({"task_id": row.get("task_id"), "dataset_solution_passed": bool(ok)})
        if ok:
            passed += 1
    return {
        "verdict": "measured",
        "counts_as_model_score": False,
        "reason": "the dataset's own solutions ran in the harness; this is not a model score",
        "dataset": _dataset_label(root, path),
        "limit": limit,
        "passed": passed,
        "total": len(rows),
        "results": results,
    }


def self_coder_report(root: Path) -> dict[str, Any]:
    from aureon.autonomous.self_coder_benchmark import run_harness

    report = run_harness(root)
    report["dataset_solution_smoke"] = dataset_solution_smoke(root, limit=5)
    report["live_trading"] = False
    return report


def render_self_coder_markdown(report: dict[str, Any]) -> str:
    comparison = report.get("flagship_comparison") or {}
    humaneval = report.get("humaneval") or {}
    smoke = report.get("dataset_solution_smoke") or {}
    lines = [
        "# Self-coding benchmark",
        "",
        "The system under test is the internal Auris, QGITA, and self-coder path. "
        "An outside model is off unless `AUREON_SELF_CODER_ALLOW_EXTERNAL=1`, and that opt-in is not Aureon's brain.",
        f"Outside provider called: `{report.get('external_provider', {}).get('called')}`.",
        f"Flagship comparison: **{comparison.get('status', 'HOLD')}**. {comparison.get('reason', '')}",
        f"This run HumanEval score: `{comparison.get('this_run_humaneval_pct')}`.",
        (
            f"HumanEval status `{humaneval.get('status')}`; "
            f"passed `{humaneval.get('passed')}` of `{humaneval.get('rows')}`; "
            f"attempted `{humaneval.get('attempted')}`; not attempted `{humaneval.get('not_attempted')}`. "
            f"{humaneval.get('reason', '')}"
        ),
        str((humaneval.get("per_row_auris_qgita") or {}).get("note") or ""),
        f"This run SWE-bench: `{comparison.get('this_run_swe_bench_pct')}`.",
        f"This run LiveCodeBench: `{comparison.get('this_run_livecodebench_pct')}`.",
        "Published Kimi figures in `published_reference` are not this run. "
        "An unattempted HumanEval has no percent beside them.",
        f"HumanEval rows on disk: `{humaneval.get('rows')}`. Status `{humaneval.get('status')}`.",
        (
            "Dataset-solution smoke "
            f"({smoke.get('passed')}/{smoke.get('total')}): **{smoke.get('verdict')}**. "
            f"{smoke.get('reason', '')}"
        ),
        "",
    ]
    return "\n".join(lines)


def write_bundle(root: Path, out: Path) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    brain = evaluate_brain(root)
    auris = brain["auris"]
    qgita = brain["qgita"]
    coder = self_coder_report(root)
    organism = evaluate_organism()
    (out / "brain.json").write_text(_dump(brain), encoding="utf-8")
    (out / "brain.md").write_text(render_brain_markdown(brain), encoding="utf-8")
    (out / "auris_nodes.json").write_text(_dump(auris), encoding="utf-8")
    (out / "auris_nodes.md").write_text(render_auris_markdown(auris), encoding="utf-8")
    (out / "qgita_snr.json").write_text(_dump(qgita), encoding="utf-8")
    (out / "qgita_snr.md").write_text(render_qgita_markdown(qgita), encoding="utf-8")
    (out / "self_coder.json").write_text(_dump(coder), encoding="utf-8")
    (out / "self_coder.md").write_text(render_self_coder_markdown(coder), encoding="utf-8")
    (out / "organism.json").write_text(_dump(organism), encoding="utf-8")
    (out / "organism.md").write_text(render_organism_markdown(organism), encoding="utf-8")

    def _load_optional(name: str) -> dict[str, Any]:
        try:
            return json.loads((out / name).read_text(encoding="utf-8"))
        except Exception:
            return {}

    wave_report = _load_optional("wave.json")
    dwc_report = _load_optional("dwc.json")
    hnc_calibration_report = _load_optional("hnc_calibration.json")
    hnc_power_report = _load_optional("hnc_power.json")

    fault = organism["self_model"]["fault"]
    prediction = organism["self_model"]["prediction"]
    index = {
        "schema": "aureon.measured-proof.v1",
        "live_trading": False,
        "files": [
            "auris_nodes.json",
            "brain.json",
            "dwc.json",
            "hnc_calibration.json",
            "hnc_power.json",
            "market_series.json",
            "organism.json",
            "qgita_snr.json",
            "self_coder.json",
            "wave.json",
        ],
        "auris_coherence": auris["coherence"],
        "auris_joined_to_lambda": brain["together"]["auris_joined_to_lambda"]["verdict"],
        "auris_hold_nodes": auris["hold_nodes"],
        "auris_series_nodes_without_reading": auris.get("market_nodes_without_reading"),
        "auris_filled_outcomes": auris["trade_readiness"].get("filled_outcomes"),
        "auris_trade_outcome_labels": auris["trade_readiness"].get("outcome_labels"),
        "auris_trade_readiness": auris["trade_readiness"]["verdict"],
        "auris_trade_readiness_evidence": auris["trade_readiness"].get("evidence_tag"),
        "hnc_coherence": brain["hnc"]["coherence"],
        "hnc_lambda_last": brain["hnc"]["lambda_last"],
        "hnc_multiverse_extension": brain["hnc"]["multiverse_extension"]["verdict"],
        "hnc_state": brain["hnc"]["state"],
        "market_series_bars": (brain.get("market_series") or {}).get("bar_count"),
        "market_series_evidence_tag": (brain.get("market_series") or {}).get("evidence_tag"),
        "market_series_key_group": (brain.get("market_series") or {}).get("key_group"),
        "market_series_symbol": (brain.get("market_series") or {}).get("symbol"),
        "market_series_verdict": (brain.get("market_series") or {}).get("verdict"),
        "release_boundary": "HOLD",
        "wave_status": wave_report.get("status"),
        "wave_critical_checks_passed": sum(
            1 for value in ((wave_report.get("critical_checks") or {}).values()) if value
        ),
        "wave_critical_checks_total": len(wave_report.get("critical_checks") or {}),
        "dwc_status": dwc_report.get("status"),
        "dwc_critical_checks_passed": sum(
            1 for value in ((dwc_report.get("critical_checks") or {}).values()) if value
        ),
        "dwc_critical_checks_total": len(dwc_report.get("critical_checks") or {}),
        "dwc_n2_bv": ((dwc_report.get("headline") or {}).get("n2_bv")),
        "dwc_n2_grover": ((dwc_report.get("headline") or {}).get("n2_grover")),
        "hnc_calibration_status": hnc_calibration_report.get("status"),
        "hnc_calibration_installed": hnc_calibration_report.get("installed"),
        "hnc_calibration_holdout_r2": (
            ((hnc_calibration_report.get("holdout") or {}).get("fitted_clamped_beta") or {}).get("r_squared")
        ),
        "hnc_power_status": hnc_power_report.get("status"),
        "hnc_power_gates_status": ((hnc_power_report.get("gates") or {}).get("status")),
        "qgita_derived_evidence_tag": qgita["derived_series"].get("evidence_tag"),
        "qgita_derived_detection_rate": qgita["derived_series"]["detection_rate"],
        "qgita_derived_ftcp_count": qgita["derived_series"].get("ftcp_count"),
        "qgita_derived_series": qgita["derived_series"]["rates_verdict"],
        "qgita_derived_verdict": qgita["derived_series"].get("verdict"),
        "market_series_time_end": ((brain.get("market_series") or {}).get("time_range") or {}).get("end"),
        "market_series_time_start": ((brain.get("market_series") or {}).get("time_range") or {}).get("start"),
        "qgita_on_hnc_detection_rate": qgita["on_hnc_series"]["detection_rate"],
        "qgita_on_hnc_ftcp_count": qgita["on_hnc_series"]["ftcp_count"],
        "qgita_on_hnc_verdict": qgita["on_hnc_series"].get("verdict"),
        "qgita_on_market_detection_rate": (qgita.get("on_market_series") or {}).get("detection_rate"),
        "qgita_on_market_evidence_tag": (qgita.get("on_market_series") or {}).get("evidence_tag"),
        "qgita_on_market_ftcp_count": (qgita.get("on_market_series") or {}).get("ftcp_count"),
        "qgita_on_market_rates_verdict": (qgita.get("on_market_series") or {}).get("rates_verdict"),
        "qgita_on_market_verdict": (qgita.get("on_market_series") or {}).get("verdict"),
        "qgita_rates_missing_ingredient": (
            ((qgita.get("on_market_series") or {}).get("rates_receipt") or {}).get("missing_ingredient")
        ),
        "self_coder_comparison": coder["flagship_comparison"]["status"],
        "self_coder_humaneval_pct": coder["flagship_comparison"]["this_run_humaneval_pct"],
        "dataset_solution_smoke": coder["dataset_solution_smoke"]["verdict"],
        "organism_connectivity_verdict": organism["connectivity"]["verdict"],
        "organism_connectivity_score": organism["connectivity"]["score"],
        "organism_isolated": organism["connectivity"]["isolated"],
        "organism_self_prediction_accuracy": prediction["accuracy"],
        "organism_self_prediction_baseline_accuracy": prediction["baseline_accuracy"],
        "organism_fault_detection_rate": fault["detection_rate"],
        "organism_fault_false_alarm_rate": fault["false_alarm_rate"],
        "organism_fault_baseline_detection_rate": fault["baseline_detection_rate"],
        "organism_fault_baseline_false_alarm_rate": fault["baseline_false_alarm_rate"],
        "organism_synthetic_faults": fault.get("synthetic_faults"),
        "organism_fault_origin": fault.get("origin"),
        "organism_fault_rates_are": "synthetic harness injections, not a detection ability",
    }
    (out / "index.json").write_text(_dump(index), encoding="utf-8")
    return index


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the measured-proof bundle and write its raw output")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, default=Path("reports/measured"))
    args = parser.parse_args(argv)
    index = write_bundle(args.root.resolve(), args.out.resolve())
    print(_dump(index), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
