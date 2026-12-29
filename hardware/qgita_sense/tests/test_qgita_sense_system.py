"""Pytest verification suite for Aureon QGITA-Sense (Competition 2624 - Strand 2)."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hardware.qgita_sense.sim.qgita_sense_system import (
    rtl_eval_fib_lattice,
    rtl_lighthouse_geometric_mean,
    run_qgita_sense_verification,
)


def test_rtl_files_exist_and_nonempty():
    rtl_dir = ROOT / "hardware" / "qgita_sense" / "rtl"
    expected = [
        "qgita_fib_lattice_filter.sv",
        "lighthouse_consensus_gate.sv",
        "sense_event_governor_fsm.sv",
        "aureon_qgita_sense_top.sv",
    ]
    for name in expected:
        p = rtl_dir / name
        assert p.exists(), f"Missing RTL module {name}"
        text = p.read_text(encoding="utf-8")
        assert "module " in text and "endmodule" in text


def test_flat_signal_triggers_zero_ftcp_hits():
    flat = [4096] * 64
    res = rtl_eval_fib_lattice(flat, bend_thresh_q4_12=1024)
    assert res["ftcp_hit"] is False
    assert res["max_g_eff_q8_8"] == 0


def test_impulse_triggers_ftcp_hit():
    buf = [0] * 64
    buf[64 - 1 - 13] = 12288  # +3.0 impulse exactly on F_7=13 tap
    res = rtl_eval_fib_lattice(buf, bend_thresh_q4_12=2048)
    assert res["ftcp_hit"] is True
    assert res["max_g_eff_q8_8"] > 0


def test_lighthouse_log_domain_matches_reference():
    l_rtl = rtl_lighthouse_geometric_mean(0.82, 0.76, 0.68, 2.4, 0.71)
    assert 0.55 <= l_rtl <= 0.85


def test_full_qgita_sense_verification_benchmark():
    res = run_qgita_sense_verification(seed=20261229)
    assert res["event_recall"] == 1.0
    assert res["sleep_duty_pct"] >= 90.0
    assert res["energy_reduction_x"] >= 10.0
    assert res["rtl_vs_float_lighthouse_max_err"] < 0.01
    assert res["fault_injection_checks_passed"] == 4
    assert len(res["receipt_sha256"]) == 64
