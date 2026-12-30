"""Verification suite for HNC Harmonic LLM v2: Ogham32, GPNC, ChirpBus 36-ch OCDM, and local model."""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIR = REPO_ROOT / "training"
for _p in (str(REPO_ROOT), str(TRAINING_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from aureon.core.aureon_chirp_bus import get_chirp_bus
from aureon.core.chirp_bus_ocdm import (
    CHECKPOINT_FRAME_BYTES,
    OCDMFresnelModem,
    emit_ogham_swar_chirp,
)
from aureon.core.gpnc_prime_compression import (
    GPNCPrimeSpiralLinear,
    GodelPrimeSimplicialIndex,
    HybridPolarQJLKVCache,
    P12,
    P8,
    apply_mod5_phi_rope,
    chi3_four_wave_mixing,
    chi5_six_wave_mixing,
    gpnc_compress_tensor,
    gpnc_compress_tensor_torch,
    gpnc_decompress_tensor,
    pack_26bit_quads_torch,
    rns_matmul_int,
    su2_rotor_sandwich,
    unpack_26bit_quads_torch,
    verify_baker_spectral_gap,
)
from aureon.decoders.ogham_wavepacket import (
    OghamWavepacketCodec,
    estimate_causal_entropies,
    hybrid_wavepacket_boundaries,
)
from hnc_llm_v2_model import (
    HNCv2Config,
    HNCHarmonicLLMv2,
    build_gate_f5_permuted_codec,
)


def test_ogham32_5000_vector_fuzz_bijection_and_prose_bitrate() -> None:
    codec = OghamWavepacketCodec("english_forfeda")
    rng = np.random.default_rng(20261228)

    # Canonical prose compression check
    prose = (
        b"The Harmonic Nexus Core integrates reversible five bit Ogham wavepackets upstream of "
        b"causal dynamic patching to expand effective English context capacity without enlarging "
        b"key value cache memory across sovereign local hardware."
    )
    packed_fst, toks, stats = codec.encode_causal_fst(prose)
    assert codec.decode_causal_fst(packed_fst) == prose
    assert codec.decode_neural_tokens(toks) == prose
    bpb = stats["payload_bits"] / len(prose)
    assert bpb < 5.3, f"Expected English prose <5.3 bpb, got {bpb:.3f}"

    packed_dp, dp_stats = codec.encode_framed_dp(prose)
    assert codec.decode_framed_dp(packed_dp) == prose
    assert dp_stats["payload_bits"] <= stats["payload_bits"] + 8

    # 5,000 deterministic mixed/adversarial fuzz vectors (prose, UTF-8, code, LaTeX, binary, 0xFF)
    special = [
        b"",
        b"\xff",
        b"\xff" * 64,
        b"16 - 3 - 4 = 9; cost = $48.75 + $11.25 = $60.00",
        "Fotha Catha Cnucha — ó í ú é \u169b\u1688\u1690\u168a\u168c\u169c".encode("utf-8"),
        b"def f(x): return (x << 3) | 0x5  # \\alpha + \\beta = 1",
    ]
    for s in special:
        pf, _, _ = codec.encode_causal_fst(s)
        pd, _ = codec.encode_framed_dp(s)
        assert codec.decode_causal_fst(pf) == s
        assert codec.decode_framed_dp(pd) == s

    for i in range(4994):
        length = int(rng.integers(1, 96))
        if i % 4 == 0:
            raw = rng.bytes(length)
        elif i % 4 == 1:
            alphabet = b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ .,=$\\0123456789\n"
            raw = bytes(rng.choice(np.frombuffer(alphabet, dtype=np.uint8), size=length))
        elif i % 4 == 2:
            raw = (b"the quick brown fox " * 6)[:length]
        else:
            raw = bytes(rng.choice([0x00, 0x20, 0x65, 0x74, 0xC3, 0xA1, 0xFE, 0xFF], size=length))
        pf, _, _ = codec.encode_causal_fst(raw)
        assert codec.decode_causal_fst(pf) == raw
        if i < 600:
            pd, _ = codec.encode_framed_dp(raw)
            assert codec.decode_framed_dp(pd) == raw


def test_ogham32_crt_clifford_swar_and_cue_recall() -> None:
    codec = OghamWavepacketCodec("english_forfeda")

    # CRT Z_4 x Z_5 ~= Z_20 bijection with 0% control/forfeda aliasing
    seen = set()
    for s in range(32):
        k = codec.crt_to_z20(s)
        if codec.is_r20(s):
            assert k is not None
            assert codec.z20_to_state(k) == s
            seen.add(k)
        else:
            assert k is None
    assert len(seen) == 20

    # Clifford Torus S^3 unit norm and isometric cyclic steps
    _, q_s3 = codec.build_vogel_clifford_tables()
    norms = np.linalg.norm(q_s3, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-12)
    step_dists = [float(np.linalg.norm(q_s3[8 * 0 + (q + 1)] - q_s3[8 * 0 + (((q + 1) % 5) + 1)])) for q in range(5)]
    assert max(step_dists) - min(step_dists) < 1e-12

    # SWAR 12-symbol uint64 packing round-trip
    syms = [i % 32 for i in range(137)]
    words = codec.pack_swar_uint64(syms)
    assert len(words) == math.ceil(137 / 12)
    assert codec.unpack_swar_uint64(words) == syms

    # 100% inline '=' / '$' cue recall
    sample = b"Calculate 16 - 3 - 4 = 9 and cost = $48.75 + $11.25 = $60.00 cleanly."
    _, toks, _ = codec.encode_causal_fst(sample)
    ents = estimate_causal_entropies(toks)
    bounds = set(hybrid_wavepacket_boundaries(toks, ents))
    cue_ids = {32 + ord("="), 32 + ord("$")}
    triggers = [i + 1 for i, t in enumerate(toks[:-1]) if t in cue_ids]
    assert triggers and all(t in bounds for t in triggers)


def test_gpnc_baker_vogel_rns_godel_polarquant_and_wave_mixing() -> None:
    # Baker prime-log spectral gap
    gap = verify_baker_spectral_gap(6)
    assert gap["nonzero_combinations"] == 728
    assert abs(gap["min_spectral_gap"] - 0.012903) < 1e-5

    # GPNC 1.750 b/param base & 0.850 b/param chiral delta compression + GPNCPrimeSpiralLinear
    torch.manual_seed(0)
    w = torch.randn(64, 128) * 0.02
    p175 = gpnc_compress_tensor(w, layer_id=3, mode="base_1p75b")
    assert p175["bits_per_param"] == 1.75
    assert abs(p175["compression_ratio_vs_bf16"] - (16.0 / 1.75)) < 0.01
    w_rec = gpnc_decompress_tensor(p175)
    cos = float(torch.nn.functional.cosine_similarity(w.reshape(1, -1), w_rec.reshape(1, -1)).item())
    assert cos > 0.70

    p085 = gpnc_compress_tensor(w, layer_id=3, mode="chiral_0p85b")
    assert p085["bits_per_param"] == 0.85
    assert gpnc_decompress_tensor(p085).shape == w.shape

    lin = torch.nn.Linear(128, 64, bias=False)
    glin = GPNCPrimeSpiralLinear.from_linear(lin, layer_id=1)
    y = glin(torch.randn(2, 5, 128))
    assert y.shape == (2, 5, 64)

    # Carry-free 8-prime and 12-prime RNS CRT exact matmul
    rng = np.random.default_rng(123)
    a = rng.integers(-50, 50, size=(8, 12), dtype=np.int64)
    b = rng.integers(-50, 50, size=(12, 6), dtype=np.int64)
    ref = a @ b
    assert int(np.max(np.abs(rns_matmul_int(a, b, P8) - ref))) == 0
    assert int(np.max(np.abs(rns_matmul_int(a, b, P12) - ref))) == 0

    # Charted 64-bit Godel-Prime Simplicial Mycelia
    idx = GodelPrimeSimplicialIndex(n_anchors=64)
    edge = idx.encode_simplex([1, 4])
    tri1 = idx.encode_simplex([1, 4, 9])
    tri2 = idx.encode_simplex([4, 9, 15])
    assert idx.is_face(edge, tri1) is True
    assert idx.shared_face(tri1, tri2) == idx.encode_simplex([4, 9])
    assert idx.simplicial_join(tri1, tri2) == idx.encode_simplex([1, 4, 9, 15])
    conds = idx.physarum_step({tri1: 2.5}, dt=0.1)
    assert conds[tri1] > 0.5

    # Hybrid PolarQuant-QJL KV Cache (1.250 b/el across 80 layers)
    kv = HybridPolarQJLKVCache(n_layers=80, head_dim=128)
    assert abs(kv.effective_bits_per_element() - 1.25) < 1e-9
    keys = rng.standard_normal((24, 128)).astype(np.float32)
    q = rng.standard_normal(128).astype(np.float32)
    c_fib = kv.compress_keys(keys, layer_idx=5)
    c_qjl = kv.compress_keys(keys, layer_idx=7)
    assert c_fib["method"] == "polarquant_2b"
    assert c_qjl["method"] == "qjl_1b"
    assert kv.estimate_attention_scores(q, c_fib).shape == (24,)
    assert kv.estimate_attention_scores(q, c_qjl).shape == (24,)

    # chi^(3) FWM, chi^(5) 6WM, SU(2) rotor norm preservation, mod-5 phi-RoPE equivariance
    phi_sig = rng.uniform(-math.pi, math.pi, size=1000)
    d_eps = rng.uniform(-0.8, 0.8, size=1000)
    d_phys = rng.uniform(-0.8, 0.8, size=1000)
    fwm = chi3_four_wave_mixing(np.exp(1j * (phi_sig + d_eps)), np.exp(-1j * (phi_sig - d_eps)), np.exp(1j * phi_sig))
    assert float(np.max(np.abs(fwm - np.exp(1j * phi_sig)))) < 1e-14

    swm = chi5_six_wave_mixing(
        np.exp(1j * (phi_sig + d_eps)),
        np.exp(-1j * (phi_sig - d_eps)),
        np.exp(1j * (phi_sig + d_phys)),
        np.exp(-1j * (phi_sig - d_phys)),
        np.exp(1j * (3.0 * phi_sig)),
    )
    assert float(np.max(np.abs(swm - np.exp(1j * phi_sig)))) < 1e-14

    r_q = rng.standard_normal((100, 4))
    psi_h = rng.standard_normal((100, 4))
    rot = su2_rotor_sandwich(r_q, psi_h)
    assert float(np.max(np.abs(np.linalg.norm(rot, axis=-1) - np.linalg.norm(psi_h, axis=-1)))) < 1e-13

    qt = torch.randn(1, 4, 10, 16, dtype=torch.float64)
    kt = torch.randn(1, 4, 10, 16, dtype=torch.float64)
    pos0 = torch.arange(10)
    pos1 = pos0 + 37
    q0, k0 = apply_mod5_phi_rope(qt, kt, pos0)
    q1, k1 = apply_mod5_phi_rope(qt, kt, pos1)
    assert float(torch.max(torch.abs((q0 @ k0.transpose(-1, -2)) - (q1 @ k1.transpose(-1, -2)))).item()) < 1e-12


def test_chirp_bus_ocdm_and_singleton_identity() -> None:
    modem = OCDMFresnelModem(frame_size=1024, n_channels=36)
    res = modem.self_test_snr(snr_db=0.0)
    assert res["noiseless_max_err"] < 1e-12
    assert res["matched_filter_output_snr_db"] >= 13.0

    arr = np.random.default_rng(1).standard_normal((36, 14)).astype(np.float16)
    frame = modem.pack_checkpoint_frame(arr, layer_idx=13, gamma=0.955, holonomy=0.01)
    assert len(frame) == CHECKPOINT_FRAME_BYTES == 1024
    unpacked = modem.unpack_checkpoint_frame(frame)
    assert unpacked["layer_idx"] == 13
    assert np.array_equal(unpacked["eigenmodes"], arr)

    import aureon_chirp_bus as root_cb
    from aureon.core import aureon_chirp_bus as core_cb

    assert root_cb is core_cb
    c_info = emit_ogham_swar_chirp("ground consensus veto coherent")
    assert c_info["singleton_bus_id"] == id(get_chirp_bus())
    assert c_info["bits_per_byte"] < 5.5


def test_hnc_v2_model_smoke_and_verification_receipt() -> None:
    cfg = HNCv2Config(vocab_size=288, d_model=144, n_layers=2, n_q_heads=9, n_kv_heads=9, d_ff=256)
    m = HNCHarmonicLLMv2(cfg)
    x = torch.randint(0, 288, (2, 16))
    out = m(x, labels=x)
    assert out["logits"].shape == (2, 16, 288)
    out["loss"].backward()
    info = m.compress_to_gpnc()
    assert info["backbone_compression_ratio"] > 8.5
    out_c = m(x)
    assert out_c["logits"].shape == (2, 16, 288)

    rec_p = REPO_ROOT / "state" / "hnc_v2_gpnc_verification_receipt.json"
    if rec_p.is_file():
        rec = json.loads(rec_p.read_text(encoding="utf-8"))
        assert rec["canonical_7b_gpnc_benchmark"]["read_only_canonical_preserved"] is True
        assert rec["algebraic_checks"]["rns_p8_matmul_max_err"] == 0
        assert rec["algebraic_checks"]["rns_p12_matmul_max_err"] == 0


def test_gpnc_exact_13byte_quad_packing_and_hadamard_transpose_identity() -> None:
    rng = torch.Generator().manual_seed(2026)
    codes = torch.randint(0, 1 << 26, (137,), generator=rng, dtype=torch.int64)
    packed_u8, n_blk = pack_26bit_quads_torch(codes)
    assert packed_u8.dtype == torch.uint8
    assert packed_u8.shape == (math.ceil(137 / 4), 13)
    unpacked = unpack_26bit_quads_torch(packed_u8, n_blk)
    assert torch.equal(unpacked.to(torch.int64), codes)

    # Verify GPNCPrimeSpiralLinear.forward(x) matches F.linear(x, dequantize_weight()) across padded & unpadded dims
    for in_d, out_d in ((128, 64), (100, 48)):
        lin = torch.nn.Linear(in_d, out_d, bias=True)
        glin = GPNCPrimeSpiralLinear.from_linear(lin, layer_id=7)
        x = torch.randn(3, 5, in_d, dtype=torch.float32)
        y_fast = glin(x)
        w_full = glin.dequantize_weight(dtype=torch.float32)
        y_ref = torch.nn.functional.linear(x, w_full, glin.bias)
        assert torch.allclose(y_fast, y_ref, atol=1e-4), f"Mismatch for ({in_d}, {out_d})"


def test_dynamic_wavepackets_causality_and_gate_f5_permuted_null() -> None:
    # Gate F5 Arm B1 permuted 5-bit codec preserves exact bit count while altering states
    c_t1 = OghamWavepacketCodec("english_forfeda")
    c_b1, _ = build_gate_f5_permuted_codec(seed=42)
    sample = b"The Harmonic Nexus Core calculates 16 - 3 - 4 = 9 at cost = $60.00 cleanly."
    p_t1, tok_t1, st_t1 = c_t1.encode_causal_fst(sample)
    p_b1, tok_b1, st_b1 = c_b1.encode_causal_fst(sample)
    assert c_t1.decode_causal_fst(p_t1) == sample
    assert c_b1.decode_causal_fst(p_b1) == sample
    assert st_t1["payload_bits"] == st_b1["payload_bits"]
    assert len(tok_t1) == len(tok_b1)
    assert tok_t1 != tok_b1

    # Dynamic wavepacket CausalWavepacketCrossDecoder must be strictly causal (changing future tokens cannot alter past logits)
    cfg = HNCv2Config(
        vocab_size=288,
        d_model=72,
        n_layers=2,
        n_q_heads=9,
        n_kv_heads=9,
        d_ff=144,
        arm="T1",
        use_dynamic_wavepackets=True,
        fibonacci_echo_taps=4,
    )
    model = HNCHarmonicLLMv2(cfg).eval()
    seq_a = torch.tensor([tok_t1[:32]], dtype=torch.long)
    seq_b = seq_a.clone()
    seq_b[0, 20:] = (seq_b[0, 20:] + 7) % 32  # mutate future tokens from index 20 onward
    with torch.no_grad():
        out_a = model(seq_a, return_kv_cache_stats=True)
        out_b = model(seq_b)
    # Every position strictly before the first mutated patch boundary (e.g. indices 0..10) must be bit-identical
    assert torch.allclose(out_a["logits"][0, :10], out_b["logits"][0, :10], atol=1e-5)
    assert out_a["wavepacket_stats"]["kv_sequence_reduction_ratio"] > 1.5
    assert out_a["kv_cache_stats"]["auris_kv_heads"] == 9


def test_gpnc_v1_prime_spiral_fused_cuda_matches_eager() -> None:
    if not torch.cuda.is_available():
        return
    from aureon.core.gpnc_cuda_kernel import gpnc_v1_dequant_bf16_fused, is_fused_cuda_available

    assert is_fused_cuda_available()
    torch.manual_seed(11)
    for lid, (out_d, in_d, use_bias) in enumerate([(128, 128, True), (512, 3584, True), (512, 3584, False)]):
        lin = torch.nn.Linear(in_d, out_d, bias=use_bias).to(device="cuda", dtype=torch.bfloat16)
        glin = GPNCPrimeSpiralLinear.from_linear(lin, layer_id=lid, compute_device="cuda", storage_device="cuda")
        w_e = glin.dequantize_rotated_weight(dtype=torch.bfloat16)
        w_f = gpnc_v1_dequant_bf16_fused(
            glin.packed_26b,
            glin.scales_fp16,
            glin._cb32,
            glin.out_features,
            glin.in_features + glin.pad_in,
        )
        assert float((w_e.float() - w_f.float()).abs().max().item()) < 2e-2
        for M in (1, 3, 16):
            x = torch.randn(M, in_d, device="cuda", dtype=torch.bfloat16)
            y_fused = glin(x)
            y_eager = glin.forward_eager(x)
            cos = float(
                torch.nn.functional.cosine_similarity(
                    y_fused.float().reshape(-1), y_eager.float().reshape(-1), dim=0
                ).item()
            )
            assert cos > 0.9995, f"GPNC v1 fused CUDA mismatch for {(out_d, in_d, use_bias)} M={M}: cos={cos:.6f}"

