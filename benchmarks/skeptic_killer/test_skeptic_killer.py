#!/usr/bin/env python3
"""Unit tests verifying all standalone Wave 1 & Wave 2 skeptic-killer mathematical invariants."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import torch

BENCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = BENCH_DIR.parents[1]
for p in (str(REPO_ROOT), str(BENCH_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from benchmarks.skeptic_killer.gpnc_v2_ldlq import (
    GPNCv2QuadLinear,
    apply_block_hadamard_last,
    build_4d_quaternion_codebook,
    choose_hadamard_blk,
    pack_26bit_quads,
    quantize_linear_gpnc_v2_ldlq,
    seeded_signs,
    unpack_26bit_quads,
)
from benchmarks.skeptic_killer.reproduce_5bit_bytepatch import FiveBitByteCodec
from benchmarks.skeptic_killer.reproduce_fresnel_eth_sync import DiscreteFresnelModem


def test_five_bit_codec_lossless_bijection() -> None:
    codec = FiveBitByteCodec()
    rng = np.random.default_rng(12345)
    for i in range(500):
        raw = rng.bytes(int(rng.integers(0, 80))) if i % 2 == 0 else b"test = $42.50 + \\phi \xff\x00\xff"
        packed, _ = codec.encode(raw)
        assert codec.decode(packed) == raw


def test_fresnel_modem_unitary_and_frame_size() -> None:
    modem = DiscreteFresnelModem(1024, 36)
    rng = np.random.default_rng(7)
    syms = np.exp(1j * rng.uniform(-math.pi, math.pi, size=36))
    rec = modem.demodulate(modem.modulate(syms))
    assert float(np.max(np.abs(rec - syms))) < 1e-13
    frame = modem.pack_frame(np.zeros((36, 14), dtype=np.float16), 1, 1.0, 0.99)
    assert len(frame) == 1024
    assert modem.unpack_frame(frame).shape == (36, 14)


def test_gpnc_v2_quad_packing_and_double_hadamard_identity_cpu() -> None:
    codes = torch.randint(0, 1 << 26, (37,), dtype=torch.int32)
    packed, n_blk = pack_26bit_quads(codes)
    assert packed.shape == (10, 13)
    assert packed.dtype == torch.uint8
    assert torch.equal(unpack_26bit_quads(packed, n_blk), codes)

    torch.manual_seed(0)
    W = torch.randn(128, 256) * 0.05
    X = torch.randn(32, 256)
    cb = build_4d_quaternion_codebook("cpu")
    blk_in = choose_hadamard_blk(256, 128)
    s_in = seeded_signs(256, 17, torch.device("cpu"), torch.float32)
    X_rot = apply_block_hadamard_last(X, s_in, blk_in)
    H_rot = (X_rot.T @ X_rot) / X_rot.shape[0]

    p = quantize_linear_gpnc_v2_ldlq(
        W, H_rot, layer_id=0, codebook_4x64=cb, compute_device="cpu", storage_device="cpu", compute_dtype=torch.float32
    )
    assert p["compression_ratio_vs_bf16"] == 9.1429
    mod = GPNCv2QuadLinear(p, compute_dtype=torch.float32)
    y_fast = mod(X)
    y_ref = X @ mod.dequantize_weight(torch.float32).T
    assert float((y_fast - y_ref).abs().max().item()) < 1e-4
