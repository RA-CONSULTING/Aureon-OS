"""Pytest verification suite for Aureon-NL QGITA-Readout (Comp. 2609 - UK-NL Quantum)."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hardware.quantum_qgita_readout.sim.quantum_readout_system import run_quantum_readout_verification


def test_quantum_rtl_modules_present():
    rtl_dir = ROOT / "hardware" / "quantum_qgita_readout" / "rtl"
    for name in [
        "iq_matched_demodulator.sv",
        "qgita_jump_discriminator.sv",
        "deterministic_syndrome_fsm.sv",
        "aureon_nl_quantum_readout_top.sv",
    ]:
        p = rtl_dir / name
        assert p.exists(), f"Missing {name}"
        txt = p.read_text(encoding="utf-8")
        assert "module " in txt and "endmodule" in txt


def test_qgita_readout_improves_fidelity_and_chsh_bell_visibility():
    res = run_quantum_readout_verification(seed=20261229, n_shots=4000)
    assert res["qgita_readout_fidelity"] > res["boxcar_readout_fidelity"]
    assert res["readout_error_reduction_pct"] >= 15.0
    assert res["chsh_bell_s_qgita"] > res["chsh_bell_s_boxcar"] > 2.0
    assert res["safety_fsm_checks_passed"] == 3
    assert len(res["receipt_sha256"]) == 64
