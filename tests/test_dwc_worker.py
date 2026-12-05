"""HNC-DWC live organ tests: checkpointing, resumability, exact SPSA update, status endpoint."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture()
def worker(monkeypatch):
    monkeypatch.setenv("AUREON_DWC_DAILY_PROOF", "0")
    monkeypatch.setenv("AUREON_DWC_CYCLES_PER_TICK", "2")
    monkeypatch.setenv("AUREON_DWC_INTERVAL_S", "0")
    monkeypatch.setenv("AUREON_DWC_CHECKPOINT_TICKS", "1")
    from aureon.wave.dwc import worker as module

    return module


class _StubEngine:
    """Deterministic stand-in keyed on the first phase so probes differ by sign."""

    def success(self, theta, noise, rng):
        value = 0.3 if float(theta[0]) > 0 else 0.2
        return np.array([value]), np.array([0.01])


def test_one_spsa_update_matches_official_rule(worker):
    trainer = object.__new__(worker.DWCTrainer)
    trainer.theta = np.zeros(336)
    trainer.v = np.zeros(336)
    trainer.emitter_cycles = 0
    trainer.plane_cycles = 0
    trainer.best_success = 0.0
    trainer.emitter_rng = np.random.default_rng(43)
    trainer.perturb_rng = np.random.default_rng(42)
    trainer.measure_rng = np.random.default_rng(1)
    trainer.engine = _StubEngine()
    trainer.n_par = 336

    expected_delta = 0.3 * np.random.default_rng(43).choice([-1.0, 1.0], 16)
    trainer.step_cycle()
    j_plus, j_minus = (0.3, 0.2) if expected_delta[0] > 0 else (0.2, 0.3)
    grad = (j_plus - j_minus) / (abs(j_plus) + abs(j_minus) + 1e-9)
    expected_v = 1.5 * grad * expected_delta
    expected_theta = 0.72 * expected_v
    assert np.allclose(trainer.theta[:16], expected_theta, atol=1e-12)
    assert np.allclose(trainer.theta[16:], 0.0)
    assert trainer.emitter_cycles == 1


def test_worker_ticks_write_status_and_checkpoint(worker, tmp_path):
    trainer = worker.DWCTrainer(cell="obsidian:BV:2", seed=42, state_dir=tmp_path)
    stop = threading.Event()
    worker.run_loop(cycles_per_tick=2, interval_s=0, checkpoint_ticks=1, max_ticks=2, stop_event=stop, trainer=trainer)

    status = json.loads((tmp_path / "dwc_live_status.json").read_text(encoding="utf-8"))
    assert status["ok"] is True
    assert status["cell"] == "obsidian:BV:2"
    assert status["phase"] == "emitter"
    assert status["emitter_cycles"] == 4
    assert 0.0 <= status["success"] <= 1.0
    assert (tmp_path / "dwc_checkpoint.json").is_file()
    assert not (tmp_path / "dwc_daily_proof.log").exists()

    resumed = worker.DWCTrainer(cell="obsidian:BV:2", seed=42, state_dir=tmp_path)
    assert resumed.emitter_cycles == 4


def test_phase_transition_to_planes(worker, tmp_path, monkeypatch):
    monkeypatch.setattr(worker, "EMITTER_WARMUP_CYCLES", 4)
    trainer = worker.DWCTrainer(cell="obsidian:BV:2", seed=7, state_dir=tmp_path)
    stop = threading.Event()
    worker.run_loop(cycles_per_tick=2, interval_s=0, checkpoint_ticks=1, max_ticks=3, stop_event=stop, trainer=trainer)
    status = json.loads((tmp_path / "dwc_live_status.json").read_text(encoding="utf-8"))
    assert status["phase"] == "planes"
    assert status["emitter_cycles"] == 4
    assert status["plane_cycles"] == 2


def test_dashboard_serves_dwc_state(worker, tmp_path, monkeypatch):
    from aureon.wave import dashboard as dashboard_module
    from aureon.wave.dashboard import start_background_server, stop_background_server
    from aureon.wave.live_state import WaveLiveRun

    status_file = tmp_path / "dwc_live_status.json"
    status_file.write_text(json.dumps({"ok": True, "cell": "obsidian:BV:2", "phase": "planes", "success": 0.61}), encoding="utf-8")
    monkeypatch.setattr(dashboard_module, "DWC_STATUS_PATH", status_file)

    run = WaveLiveRun(modality="rf")
    run.start()
    thread, ctx, stop_evt = start_background_server(run, port=0)
    try:
        port = ctx["port"]
        payload = json.loads(
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/dwc/state", timeout=10).read().decode("utf-8")
        )
        assert payload["cell"] == "obsidian:BV:2"
        assert payload["success"] == 0.61
    finally:
        stop_background_server(thread, stop_evt)
        run.stop()


def test_dashboard_dwc_state_503_when_absent(worker, tmp_path, monkeypatch):
    from aureon.wave import dashboard as dashboard_module
    from aureon.wave.dashboard import start_background_server, stop_background_server
    from aureon.wave.live_state import WaveLiveRun

    monkeypatch.setattr(dashboard_module, "DWC_STATUS_PATH", tmp_path / "missing.json")

    run = WaveLiveRun(modality="rf")
    run.start()
    thread, ctx, stop_evt = start_background_server(run, port=0)
    try:
        port = ctx["port"]
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/dwc/state", timeout=10)
            raise AssertionError("expected 503")
        except urllib.error.HTTPError as exc:
            assert exc.code == 503
    finally:
        stop_background_server(thread, stop_evt)
        run.stop()


def test_worker_constants_match_paper():
    from aureon.wave.dwc import worker as module

    assert module.MU == 0.82
    assert module.KAPPA == 1.5
    assert abs(module.ALPHA - 0.72) <= 1e-12
    assert module.EMITTER_DELTA == 0.3
    assert module.PLANE_DELTA == 0.15
    assert module.EMITTER_WARMUP_CYCLES == 700
