"""End-to-End Verification Suite for the Aureon Edge-GPNC 3-Layer FPGA Hardware System."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pytest

HW_ROOT = Path(__file__).resolve().parents[1]
RTL_DIR = HW_ROOT / "rtl"
SIM_DIR = HW_ROOT / "sim"
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

from edge_gpnc_system import (
    GAIN_LUT_Q2_14,
    VOGEL_IM_Q3_12,
    VOGEL_RE_Q3_12,
    FailClosedSafetyFSMSim,
    RNSP8MacTileSim,
    crc16_ccitt_false,
    estimate_energy_per_token,
    pack_gpnc_26bit_word,
    reassemble_ble_dle_to_ocdm_frame,
    rtl_gpnc_vogel_decode,
    run_full_system_verification,
    segment_ocdm_frame_to_ble_dle,
)
from aureon.core.chirp_bus_ocdm import CHECKPOINT_FRAME_BYTES, OCDMFresnelModem
from aureon.core.gpnc_prime_compression import P8, P12, first_n_primes, rns_matmul_int


RTL_FILES = [
    "gpnc_vogel_decoder.sv",
    "rns_p8_mac_tile.sv",
    "ocdm_fresnel_framer.sv",
    "fail_closed_safety_fsm.sv",
    "aureon_edge_gpnc_top.sv",
]


def test_all_five_rtl_modules_exist_and_have_balanced_structure() -> None:
    for fname in RTL_FILES:
        path = RTL_DIR / fname
        assert path.is_file(), f"Missing RTL file: {fname}"
        src = path.read_text(encoding="utf-8")
        stem = path.stem
        assert f"module {stem}" in src, f"{fname} missing `module {stem}`"
        assert "endmodule" in src, f"{fname} missing `endmodule`"
        assert len(re.findall(r"\bbegin\b", src)) == len(re.findall(r"\bend\b", src)), (
            f"Unbalanced begin/end in {fname}"
        )
        # Ensure pure synthesizable RTL (no non-synthesizable $display/#delay simulation hacks)
        assert "$display" not in src
        assert "initial begin" not in src


def test_rtl_vogel_and_gain_constants_match_python_golden_model() -> None:
    src = (RTL_DIR / "gpnc_vogel_decoder.sv").read_text(encoding="utf-8")
    for val in GAIN_LUT_Q2_14:
        assert f"16'sd{val}" in src, f"Gain constant {val} missing from gpnc_vogel_decoder.sv"
    for val in VOGEL_RE_Q3_12:
        token = f"-16'sd{abs(val)}" if val < 0 else f"16'sd{val}"
        assert token in src, f"VOGEL_RE constant {token} mismatch vs aureon.core.gpnc_prime_compression"
    for val in VOGEL_IM_Q3_12:
        token = f"-16'sd{abs(val)}" if val < 0 else f"16'sd{val}"
        assert token in src, f"VOGEL_IM constant {token} mismatch vs aureon.core.gpnc_prime_compression"


def test_rtl_prime_slot_rom_matches_first_36_primes() -> None:
    src = (RTL_DIR / "ocdm_fresnel_framer.sv").read_text(encoding="utf-8")
    primes_36 = first_n_primes(36)
    for p in primes_36:
        assert f"10'd{p}" in src, f"Prime slot {p} missing from ocdm_fresnel_framer.sv"


def test_gpnc_26bit_vogel_decoder_and_fwht_self_consistency() -> None:
    word = pack_gpnc_26bit_word([7, 6, 5, 4, 3, 2, 1, 0], gain_idx=3)
    out_raw = rtl_gpnc_vogel_decode(word, sign_mask_16b=0, fwht_en=False)
    out_rot = rtl_gpnc_vogel_decode(word, sign_mask_16b=0, fwht_en=True)
    out_neg = rtl_gpnc_vogel_decode(word, sign_mask_16b=0xFFFF, fwht_en=True)
    assert len(out_raw) == 16 and len(out_rot) == 16
    assert out_neg == [-x for x in out_rot]
    # Parseval energy preservation of normalized FWHT (within fixed-point rounding)
    e_raw = sum(x * x for x in out_raw)
    e_rot = sum(x * x for x in out_rot)
    assert abs(e_raw - e_rot) / max(e_raw, 1) < 0.01


def test_rns_p8_mac_tile_zero_error_across_10000_ops() -> None:
    rng = np.random.default_rng(10223183)
    tile = RNSP8MacTileSim(P8)
    for _ in range(100):
        acts = rng.integers(-32, 33, size=100, dtype=np.int64)
        wgts = rng.integers(-32, 33, size=100, dtype=np.int64)
        tile.clear()
        for a, w in zip(acts.tolist(), wgts.tolist()):
            tile.step_mac(a, w)
        assert tile.crt_reconstruct_signed() == int(np.dot(acts, wgts))

    a = rng.integers(-15, 16, size=(24, 24), dtype=np.int64)
    b = rng.integers(-15, 16, size=(24, 24), dtype=np.int64)
    assert int(np.max(np.abs(rns_matmul_int(a, b, P8) - (a @ b)))) == 0
    assert int(np.max(np.abs(rns_matmul_int(a, b, P12) - (a @ b)))) == 0


def test_ocdm_fresnel_1024b_to_5_ble_dle_pdus_and_snr() -> None:
    modem = OCDMFresnelModem(frame_size=1024, n_channels=36)
    snr = modem.self_test_snr(snr_db=0.0, seed=42)
    assert snr["noiseless_max_err"] < 1e-12
    assert snr["matched_filter_output_snr_db"] >= 14.0
    assert snr["compression_vs_2949120b"] == 288.0

    rng = np.random.default_rng(7)
    eigen = rng.standard_normal((36, 14)).astype(np.float16)
    frame = modem.pack_checkpoint_frame(eigen, layer_idx=3, gamma=0.95, holonomy=0.0)
    assert len(frame) == CHECKPOINT_FRAME_BYTES == 1024

    pdus, crc = segment_ocdm_frame_to_ble_dle(frame)
    assert len(pdus) == 5
    assert [len(p.payload) for p in pdus] == [251, 251, 251, 251, 20]
    recovered, ok = reassemble_ble_dle_to_ocdm_frame(pdus, crc)
    assert ok and recovered == frame
    assert np.array_equal(modem.unpack_checkpoint_frame(recovered)["eigenmodes"], eigen)

    # Corrupted single bit in PDU 2 must fail CRC cleanly
    bad_payload = bytearray(pdus[2].payload)
    bad_payload[10] ^= 0x01
    corrupted_pdu = type(pdus[2])(pdus[2].seq_idx, pdus[2].total_pdus, bytes(bad_payload), pdus[2].crc16)
    _, bad_ok = reassemble_ble_dle_to_ocdm_frame([pdus[0], pdus[1], corrupted_pdu, pdus[3], pdus[4]], crc)
    assert not bad_ok


def test_fail_closed_safety_fsm_100pct_fault_detection_and_sha256_chain() -> None:
    fsm = FailClosedSafetyFSMSim(max_temp_mc=8500, min_vcore_mv=720, max_cycles=5, clk_mhz=150.0)
    assert fsm.step(arm_req=True)["fsm_state"] == fsm.ST_ARMED
    assert fsm.step(arm_req=True, run_req=True)["fsm_state"] == fsm.ST_ACTIVE

    # Normal token commit emits chained SHA-256 receipt
    ok_step = fsm.step(arm_req=True, run_req=True, token_done_pulse=True)
    assert ok_step["actuation_enable"] is True
    assert ok_step["receipt"] is not None and len(ok_step["receipt"]["sha256"]) == 64

    # Watchdog timeout fault (run 5 cycles without token_done_pulse)
    for _ in range(5):
        fsm.step(arm_req=True, run_req=True)
    wd = fsm.step(arm_req=True, run_req=True)
    assert wd["fsm_state"] == fsm.ST_HALT_FAULT
    assert wd["actuation_enable"] is False
    assert wd["fault_code"] & 0b0100

    # Cannot leave HALT_FAULT while run_req is asserted (strict fail-closed)
    still_halted = fsm.step(clear_fault_auth=True, run_req=True)
    assert still_halted["fsm_state"] == fsm.ST_HALT_FAULT
    assert still_halted["actuation_enable"] is False

    # Explicit clear with run_req=False returns to IDLE
    cleared = fsm.step(clear_fault_auth=True, run_req=False)
    assert cleared["fsm_state"] == fsm.ST_IDLE


def test_energy_model_and_sealed_system_receipt() -> None:
    energy = estimate_energy_per_token(7.0)
    assert energy["weight_footprint_gib"]["compression_vs_bf16"] >= 9.14
    assert energy["energy_per_token_mj"]["fpga_gain_vs_bf16_x"] >= 40.0
    assert energy["inter_node_sync_energy"]["link_energy_reduction_x"] >= 1000.0

    receipt = run_full_system_verification()
    assert receipt["layer1_gpnc_and_rns"]["rns_p8_dot_abs_err"] == 0
    assert receipt["layer1_gpnc_and_rns"]["rns_p8_32x32_matmul_max_err"] == 0
    assert receipt["layer1_gpnc_and_rns"]["rns_p12_32x32_matmul_max_err"] == 0
    assert receipt["layer2_ocdm_ble_interconnect"]["ble_ocdm_end_to_end_exact"] is True
    assert receipt["layer3_fail_closed_safety_fsm"]["fault_injection_detection_pct"] == 100.0
    assert receipt["layer3_fail_closed_safety_fsm"]["sha256_receipt_chain_valid"] is True
    assert len(receipt["system_receipt_sha256"]) == 64
