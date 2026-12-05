"""Falsifiable wave-compute engine tests.

Thresholds are grounded in measured fixtures (see reports/measured/wave.md):
real-geometry free-running routing accuracy hits 1.0 while the shuffled-geometry
null sits at ~0.18-0.28 and the random-phase baseline at ~0.0-0.18 against a
chance level of 0.25. Margins asserted here stay well below the measured gaps.
"""

import pytest

from aureon.evaluation.wave_proof import evaluate_wave
from aureon.wave.compute import CHANCE_LEVEL, run_compute_benchmark
from aureon.wave.converter import convert_obsidian_substrate
from aureon.wave.wave_kernels import AcousticPhononicAdapter, RFDiffractiveAdapter

OBSIDIAN_FIXTURE = {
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


def test_engine_routing_beats_falsification_arms_rf():
    conversion = convert_obsidian_substrate(OBSIDIAN_FIXTURE)
    bench = run_compute_benchmark(RFDiffractiveAdapter, conversion, train_steps=120, holdout_steps=40)
    real = bench["arms"]["trained_real"]["routing_accuracy"]
    null_acc = bench["arms"]["trained_shuffled_null"]["routing_accuracy"]
    random_acc = bench["arms"]["random_phase"]["routing_accuracy"]
    assert real == 1.0
    assert null_acc <= CHANCE_LEVEL + 0.15  # measured 0.2750 on this fixture
    assert bench["advantage_vs_shuffled_null"] >= 0.4  # measured +0.7250
    assert bench["advantage_vs_random_phase"] >= 0.4  # measured +0.8250


def test_engine_routing_beats_falsification_arms_acoustic():
    conversion = convert_obsidian_substrate(OBSIDIAN_FIXTURE)
    bench = run_compute_benchmark(AcousticPhononicAdapter, conversion, train_steps=120, holdout_steps=40)
    real = bench["arms"]["trained_real"]["routing_accuracy"]
    null_acc = bench["arms"]["trained_shuffled_null"]["routing_accuracy"]
    random_acc = bench["arms"]["random_phase"]["routing_accuracy"]
    assert real == 1.0
    assert null_acc <= 0.4  # measured 0.1750
    assert random_acc <= 0.2  # measured 0.0000
    assert bench["advantage_vs_shuffled_null"] >= 0.4  # measured +0.8250


def test_engine_arms_deterministic_bit_exact():
    conversion = convert_obsidian_substrate(OBSIDIAN_FIXTURE)
    first = run_compute_benchmark(RFDiffractiveAdapter, conversion, train_steps=120, holdout_steps=40)
    second = run_compute_benchmark(RFDiffractiveAdapter, conversion, train_steps=120, holdout_steps=40)
    assert first["arms"] == second["arms"]
    assert first["training"] == second["training"]
    assert first["arms"]["trained_real"]["response_matrix"] == second["arms"]["trained_real"]["response_matrix"]


def test_engine_rejects_unencodable_bit_count():
    from aureon.wave.compute import WaveComputeEngine

    conversion = convert_obsidian_substrate(OBSIDIAN_FIXTURE)
    engine = WaveComputeEngine(RFDiffractiveAdapter, conversion)
    with pytest.raises(ValueError):
        engine.encoding((0, 1, 2, 3, 4))


@pytest.mark.timeout(240)
def test_evaluate_wave_proof_status_pass():
    report = evaluate_wave(write=False)
    assert report["schema"] == "aureon.wave-proof.v1"
    assert report["status"] == "pass"
    assert all(report["critical_checks"].values())
