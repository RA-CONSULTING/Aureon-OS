"""HNC-DWC computing system: vendored official package integrity + fast correctness tests.

The slow acceptance run (quantum benchmark ~5 min + v2 ~19 min) lives in
aureon.evaluation.dwc_proof; these tests only check the published package and
the fast mathematical contracts.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

OFFICIAL = Path(__file__).resolve().parents[1] / "aureon" / "wave" / "dwc" / "official"

_MODULES: dict[str, object] = {}


def _load(stage_dir: str, module_name: str):
    if module_name in _MODULES:
        return _MODULES[module_name]
    stage_path = OFFICIAL / "stages" / stage_dir
    assert stage_path.is_dir(), f"missing vendored stage: {stage_path}"
    previous = os.getcwd()
    os.chdir(OFFICIAL)  # official scripts resolve stage paths relative to their package root
    try:
        sys.path.insert(0, str(stage_path))
        spec = importlib.util.spec_from_file_location(module_name, stage_path / f"{module_name}.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        _MODULES[module_name] = module
        return module
    finally:
        os.chdir(previous)


def test_vendored_official_package_complete():
    assert OFFICIAL.is_dir()
    expected = {
        "hnc-obsidian-sim": "hnc_obsidian_sim.py",
        "hnc-fwm-injection": "hnc_fwm_injection_sim.py",
        "hnc-quantum-benchmark": "hnc_quantum_benchmark.py",
        "hnc-qim-calibration": "hnc_qim_calibration.py",
        "hnc-surge-window": "hnc_surge_window.py",
        "hnc-dwc-v2": "hnc_dwc_v2.py",
    }
    for folder, script in expected.items():
        assert (OFFICIAL / "stages" / folder / script).is_file(), folder
        assert (OFFICIAL / "stages" / folder / "results.json").is_file(), folder
    import json

    readme = (OFFICIAL / "README.md").read_text(encoding="utf-8")
    assert "doi" in readme.lower() or "zenodo" in readme.lower() or "HNC Diffractive" in readme
    json.loads((OFFICIAL / "stages" / "hnc-dwc-v2" / "results.json").read_text(encoding="utf-8"))


def test_published_table4_matches_paper():
    import json

    v2 = json.loads((OFFICIAL / "stages" / "hnc-dwc-v2" / "results.json").read_text(encoding="utf-8"))["dwc"]
    expectations = {
        ("obsidian", "BV", 2, "hnc_planes"): 0.994,
        ("obsidian", "Grover1", 2, "hnc_planes"): 0.993,
        ("obsidian", "BV", 3, "hnc_planes"): 0.904,
        ("obsidian", "Grover1", 3, "hnc_planes"): 0.891,
        ("obsidian", "BV", 4, "hnc_planes"): 0.547,
        ("obsidian", "Grover1", 4, "hnc_planes"): 0.239,
    }
    for (material, task, n, kind), expected in expectations.items():
        cell = v2[f"{material}|{task}|{n}|{kind}"]
        assert abs(cell["success"] - expected) <= 0.003, (material, task, n, cell["success"], expected)
    eta = v2["obsidian|Grover1|3|hnc_planes"]["energy_on_answer"]
    assert 0.004 <= eta <= 0.009  # paper: 0.65% of emitted power


def test_ideal_quantum_contracts():
    qb = _load("hnc-quantum-benchmark", "hnc_quantum_benchmark")
    for n in (2, 3, 4):
        assert abs(qb.qc_bv(n, None) - 1.0) <= 1e-9
    for n, expected in ((2, 1.0), (3, 0.78125), (4, 0.47265625)):
        assert abs(qb.qc_grover(n, None, 1) - expected) <= 1e-6
    assert qb.grover_opt_iters(2) == 1
    assert qb.grover_opt_iters(3) == 2
    assert abs(qb.wave_ideal_bv(3) - 1.0) <= 1e-9
    assert abs(qb.wave_ideal_grover1(3) - 0.78125) <= 1e-6


def test_chsh_bounds():
    qb = _load("hnc-quantum-benchmark", "hnc_quantum_benchmark")
    classical = qb.classical_wave_chsh()
    ideal = qb.qc_chsh(None)
    assert classical <= 2.0 + 1e-9, classical           # classical bound
    assert abs(classical - 1.41421) <= 0.01, classical  # paper: S = 1.41
    assert abs(ideal - 2.828427) <= 0.02, ideal         # Tsirelson / ideal QC
    import json

    chsh = json.loads((OFFICIAL / "stages" / "hnc-quantum-benchmark" / "results.json").read_text(encoding="utf-8"))["chsh"]
    for device in ("Quantinuum Helios (98 ions)", "Google Willow (105 SC)", "IBM Heron r3 (156 SC)"):
        assert float(chsh[device]) > 2.4


def test_hnc_stack_smoke_deterministic():
    qb = _load("hnc-quantum-benchmark", "hnc_quantum_benchmark")
    first = qb.run_stack(42, "obsidian", "BV", 2, cycles=40)
    second = qb.run_stack(42, "obsidian", "BV", 2, cycles=40)
    assert 0.0 <= first <= 1.0
    assert abs(first - second) <= 1e-12, (first, second)


def test_runner_runtime_copy_and_results_paths():
    from aureon.wave.dwc import RUNTIME_DIR, load_results, prepare_runtime_copy, stage_results_path

    root = prepare_runtime_copy()
    assert root == RUNTIME_DIR and root.is_dir()
    assert (root / "stages" / "hnc-quantum-benchmark" / "results.json").is_file()
    published = load_results("quantum", published=True)
    assert "quantum" in published
    assert stage_results_path("v2", published=True).is_file()
