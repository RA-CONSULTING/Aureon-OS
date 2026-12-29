"""Pytest verification suite for Aureon-JP Assured-Chirp (Comp. 2586 - Globalstars Japan)."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hardware.japan_assured_chirp.sim.japan_assured_chirp_system import run_japan_assured_chirp_verification


def test_japan_rtl_modules_present():
    rtl_dir = ROOT / "hardware" / "japan_assured_chirp" / "rtl"
    for name in ["doppler_fresnel_ocdm_framer.sv", "tmr_fail_closed_telemetry_rot.sv"]:
        p = rtl_dir / name
        assert p.exists()
        txt = p.read_text(encoding="utf-8")
        assert "module " in txt and "endmodule" in txt


def test_japan_multipath_doppler_and_tmr_verification():
    res = run_japan_assured_chirp_verification(seed=20261229)
    assert res["awgn_0db_matched_filter_output_snr_db"] >= 14.0
    assert res["noiseless_orthogonality_err"] < 1e-12
    assert res["ocdm_multipath_doppler_ser"] < 0.01
    assert res["tmr_fault_checks_passed"] == 4
    assert len(res["receipt_sha256"]) == 64
