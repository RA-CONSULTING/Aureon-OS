"""Pytest verification suite for Aureon Diffractive-Meta (Comp. 2616 - National Materials)."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hardware.photonic_metasurface.sim.photonic_metasurface_system import run_photonic_metasurface_verification


def test_photonic_metasurface_fabrication_tolerance_and_contrast():
    res = run_photonic_metasurface_verification(seed=20261229)
    assert res["three_bit_etched_mean_coupling_eff"] >= 0.85
    assert res["optical_extinction_contrast_db"] >= 20.0
    assert res["published_quartz_dwc_baselines"]["quartz_bv2_3bit_drift1deg_success"] >= 0.90
    assert res["passive_optical_insertion_power_mw"] == 0.0
    assert len(res["receipt_sha256"]) == 64
