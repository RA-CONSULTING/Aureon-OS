"""Runner for the vendored HNC-DWC official simulation package.

The paper's code (Zenodo 10.5281/zenodo.24781297) is vendored unmodified under
``official/``. It expects its stage folders as CWD-relative paths, so every run
executes in a working copy under ``~/.aureon/dwc_runtime`` and never touches the
pristine vendored results.

Stages (official runtime on 8 cores):
    hnc-obsidian-sim        ~6 min   Gate A/B/Null + logic (HNC lock)
    hnc-fwm-injection       ~1 min   four-wave-mixing injection (needs Aureon-OS for QGITA)
    hnc-quantum-benchmark   ~5 min   BV/Grover vs density-matrix noise models + CHSH
    hnc-qim-calibration     ~8 min   QIM coherent feedback calibration
    hnc-surge-window        ~2 min   Surge Window (imports stage 2)
    hnc-dwc-v2              ~19 min  HNC-trained phase planes vs processors (Table 4)
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

OFFICIAL_DIR = Path(__file__).resolve().parent / "official"
RUNTIME_DIR = Path.home() / ".aureon" / "dwc_runtime"

STAGES: dict[str, dict[str, str]] = {
    "obsidian": {
        "folder": "hnc-obsidian-sim",
        "script": "hnc_obsidian_sim.py",
    },
    "fwm": {
        "folder": "hnc-fwm-injection",
        "script": "hnc_fwm_injection_sim.py",
    },
    "quantum": {
        "folder": "hnc-quantum-benchmark",
        "script": "hnc_quantum_benchmark.py",
    },
    "qim": {
        "folder": "hnc-qim-calibration",
        "script": "hnc_qim_calibration.py",
    },
    "surge": {
        "folder": "hnc-surge-window",
        "script": "hnc_surge_window.py",
    },
    "v2": {
        "folder": "hnc-dwc-v2",
        "script": "hnc_dwc_v2.py",
    },
}


def _log_dir() -> Path:
    path = Path.home() / ".aureon" / "dwc_runtime_logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def prepare_runtime_copy() -> Path:
    """Refresh the working copy of the vendored package; return its root."""
    if not OFFICIAL_DIR.is_dir():
        raise RuntimeError(f"official DWC package missing at {OFFICIAL_DIR}")
    if RUNTIME_DIR.exists():
        shutil.rmtree(RUNTIME_DIR)
    shutil.copytree(OFFICIAL_DIR, RUNTIME_DIR)
    return RUNTIME_DIR


def run_stage(stage_key: str, *, timeout_s: float = 2400.0, prepared: bool = False) -> dict[str, object]:
    """Execute one official stage in the working copy. Returns status dict."""
    if stage_key not in STAGES:
        raise ValueError(f"unknown_stage:{stage_key}")
    if not prepared:
        prepare_runtime_copy()
    stage = STAGES[stage_key]
    script = RUNTIME_DIR / "stages" / stage["folder"] / stage["script"]
    if not script.is_file():
        raise RuntimeError(f"stage script missing: {script}")
    log_path = _log_dir() / f"{stage_key}.log"
    env = os.environ.copy()
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        env.setdefault(var, "1")
    with log_path.open("w", encoding="utf-8") as log_file:
        completed = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(RUNTIME_DIR),
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            timeout=timeout_s,
        )
    return {
        "stage": stage_key,
        "returncode": completed.returncode,
        "log": str(log_path),
        "results": str(RUNTIME_DIR / "stages" / stage["folder"] / "results.json"),
    }


def run_quantum_benchmark(*, timeout_s: float = 1800.0, prepared: bool = False) -> dict[str, object]:
    return run_stage("quantum", timeout_s=timeout_s, prepared=prepared)


def run_v2(*, timeout_s: float = 2700.0, prepared: bool = False) -> dict[str, object]:
    """Stage 6 reads stage 3's results, so evaluate_dwc runs quantum first."""
    return run_stage("v2", timeout_s=timeout_s, prepared=prepared)


def load_results(stage_key: str, *, published: bool = False) -> dict:
    import json

    stage = STAGES[stage_key]
    root = OFFICIAL_DIR if published else RUNTIME_DIR
    path = root / "stages" / stage["folder"] / "results.json"
    return json.loads(path.read_text(encoding="utf-8"))


def stage_results_path(stage_key: str, *, published: bool = False) -> Path:
    stage = STAGES[stage_key]
    root = OFFICIAL_DIR if published else RUNTIME_DIR
    return root / "stages" / stage["folder"] / "results.json"


def import_official_modules() -> dict[str, object]:
    """Import the official stage modules in-process (fast paths: quantum tables, CHSH, DWC class).

    The official scripts resolve sibling stages relative to the package root, so
    the import happens with CWD set to the vendored package. Modules are cached
    in sys.modules after the first import.
    """
    import importlib.util

    stage_paths = {
        "S": ("hnc-obsidian-sim", "hnc_obsidian_sim"),
        "QB": ("hnc-quantum-benchmark", "hnc_quantum_benchmark"),
        "V2": ("hnc-dwc-v2", "hnc_dwc_v2"),
    }
    loaded: dict[str, object] = {}
    previous = os.getcwd()
    os.chdir(OFFICIAL_DIR)
    try:
        for key, (folder, module_name) in stage_paths.items():
            if module_name in sys.modules:
                loaded[key] = sys.modules[module_name]
                continue
            stage_path = OFFICIAL_DIR / "stages" / folder
            if str(stage_path) not in sys.path:
                sys.path.insert(0, str(stage_path))
            spec = importlib.util.spec_from_file_location(module_name, stage_path / f"{module_name}.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)
            loaded[key] = module
    finally:
        os.chdir(previous)
    return loaded
