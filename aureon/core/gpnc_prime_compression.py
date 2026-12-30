"""Geometric Prime Number Compression (GPNC) & HNC Harmonic LLM (v2) Algebraic Core.

Implements the deterministic number-theoretic, geometric, and nonlinear-wave operators
specified in *The HNC Harmonic LLM (v2)* (December 2026):
  1. Prime-logarithmic non-colliding carrier basis (`verify_baker_spectral_gap`).
  2. Randomized Walsh-Hadamard incoherence rotation + Vogel-Prime spiral lattice
     quantization (`1.750 bits/param` base codebook, `9.14x` vs BF16; `0.850 bits/param`
     chiral conjugate delta mode) and live `GPNCPrimeSpiralLinear`.
  3. Carry-free 8-prime (`P8`, `M8 = 9,699,690`) and 12-prime (`P12`, `M12 = 7.42e12`)
     Residue Number System (RNS) CRT exact integer matrix multiplication.
  4. Charted 64-bit Godel-Prime Simplicial Mycelia (`GodelPrimeSimplicialIndex`) with
     branchless divisibility/GCD/LCM topology and *Physarum* conductance dynamics.
  5. Hybrid PolarQuant (2.0-bit on 10 Fibonacci layers) + 1-bit QJL prime-chirp KV cache
     (`1.250 bits/element` across 80 layers, `12.8x` vs BF16, 5 attention-sink protection).
  6. Nonlinear optical wave-mixing (`chi3_four_wave_mixing`, `chi5_six_wave_mixing`),
     norm-preserving `SU(2)` quaternion rotors, and modulo-5 `phi`-RoPE.

Pure deterministic math on real input tensors; zero mock or synthetic fallbacks.
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Dict, Iterable, List, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn

try:
    from aureon.core.gpnc_cuda_kernel import (
        GPNCv1FusedM1Plan,
        gpnc_v1_linear_fused,
        is_fused_cuda_available,
    )
except ImportError:
    GPNCv1FusedM1Plan = None  # type: ignore[assignment]
    gpnc_v1_linear_fused = None  # type: ignore[assignment]
    is_fused_cuda_available = lambda: False  # noqa: E731

PHI = (1.0 + math.sqrt(5.0)) / 2.0
GOLDEN_ANGLE = 2.0 * math.pi / (PHI * PHI)

P8: Tuple[int, ...] = (2, 3, 5, 7, 11, 13, 17, 19)
P12: Tuple[int, ...] = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
FIB_CHECKPOINT_LAYERS: frozenset[int] = frozenset({1, 2, 3, 5, 8, 13, 21, 34, 55, 80})


# ─────────────────────────────────────────────────────────────────────────────
# 1. Primes & Prime-Logarithmic Non-Colliding Carrier Basis (Baker's Theorem)
# ─────────────────────────────────────────────────────────────────────────────


def first_n_primes(n: int) -> List[int]:
    """Deterministic sieve returning the first `n` prime numbers."""
    if n <= 0:
        return []
    if n <= 6:
        return [2, 3, 5, 7, 11, 13][:n]
    upper = int(n * (math.log(n) + math.log(math.log(n)))) + 32
    sieve = bytearray(b"\x01") * (upper + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, int(upper**0.5) + 1):
        if sieve[p]:
            sieve[p * p : upper + 1 : p] = b"\x00" * ((upper - p * p) // p + 1)
    primes = [i for i, flag in enumerate(sieve) if flag]
    return primes[:n]


def prime_log_frequencies(m: int, omega_0: float = 1.0) -> np.ndarray:
    """Return non-colliding prime-logarithmic carrier frequencies omega_0 * ln(p_m)."""
    ps = first_n_primes(m)
    return omega_0 * np.log(np.asarray(ps, dtype=np.float64))


def verify_baker_spectral_gap(n_primes: int = 6) -> Dict[str, Any]:
    """Verify minimum non-zero |sum c_m ln(p_m)| over all ternary c_m in {-1, 0, +1}."""
    ps = first_n_primes(n_primes)
    logs = [math.log(p) for p in ps]
    min_gap = float("inf")
    arg_min: Tuple[int, ...] = ()
    count = 0
    for coeffs in itertools.product((-1, 0, 1), repeat=n_primes):
        if not any(coeffs):
            continue
        count += 1
        gap = abs(sum(c * lp for c, lp in zip(coeffs, logs)))
        if gap < min_gap:
            min_gap = gap
            arg_min = coeffs
    return {
        "n_primes": n_primes,
        "primes": ps,
        "nonzero_combinations": count,
        "min_spectral_gap": min_gap,
        "arg_min_coeffs": list(arg_min),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. Walsh-Hadamard Incoherence + Vogel-Prime Spiral 1.75b / 0.85b Compression
# ─────────────────────────────────────────────────────────────────────────────


def _next_pow2(n: int) -> int:
    return 1 if n <= 1 else 1 << (n - 1).bit_length()


def fwht_last_dim(x: torch.Tensor) -> torch.Tensor:
    """Normalized fast Walsh-Hadamard transform along the last dimension (power-of-2)."""
    d = x.shape[-1]
    if d & (d - 1) != 0:
        raise ValueError(f"FWHT requires power-of-2 last dim, got {d}")
    h = x.reshape(-1, d).clone()
    step = 1
    while step < d:
        h = h.view(-1, d // (2 * step), 2, step)
        a = h[:, :, 0, :]
        b = h[:, :, 1, :]
        h = torch.cat((a + b, a - b), dim=2).view(-1, d)
        step *= 2
    return (h / math.sqrt(float(d))).reshape(x.shape)


def _seeded_sign_vector(n: int, seed: int, device: torch.device, dtype: torch.dtype) -> torch.Tensor:
    gen = torch.Generator(device="cpu").manual_seed(int(seed) & 0xFFFFFFFF)
    signs = (torch.randint(0, 2, (n,), generator=gen, dtype=torch.int8) * 2 - 1).to(dtype=dtype)
    return signs.to(device=device)


def _build_vogel_complex_codebook(levels: int = 8) -> np.ndarray:
    """Build analytic complex Vogel-Prime spiral codebook of size `levels` (normalized RMS=1)."""
    ps = first_n_primes(levels)
    p_max = float(ps[-1])
    pts = np.asarray(
        [
            math.sqrt(p / p_max) * np.exp(1j * (GOLDEN_ANGLE * (idx + 1)))
            for idx, p in enumerate(ps)
        ],
        dtype=np.complex64,
    )
    # Center mean and normalize RMS radius per real component to ~1.0 for unit-variance Gaussian blocks
    real_pairs = np.stack([pts.real, pts.imag], axis=1)
    rms = float(np.sqrt(np.mean(real_pairs**2)))
    if rms > 0:
        real_pairs /= rms
    return real_pairs.astype(np.float32)


_VOGEL_CB_8 = _build_vogel_complex_codebook(8)
# 26-bit product index for 8 complex oscillators (16 real weights):
# Encode each of 8 pairs with a 3-bit Vogel-Prime symbol (24 bits) + 2-bit global block gain code (2 bits) = 26 bits!
_VOGEL_GAIN_LEVELS = np.asarray([0.55, 0.85, 1.15, 1.55], dtype=np.float32)
# 12-bit sparse chiral conjugate delta index per 16-weight block (top-2 signed Vogel indices + 2-bit gain)
_CHIRAL_DELTA_GAINS = np.asarray([0.25, 0.50, 0.85, 1.35], dtype=np.float32)


def _incoherence_rotate_2d(w: torch.Tensor, layer_id: int) -> Tuple[torch.Tensor, int, int]:
    """Apply deterministic block-Hadamard incoherence rotation (exact self-inverse up to signs)."""
    out_d, in_d = w.shape
    blk_in = 128 if in_d >= 128 and in_d % 128 == 0 else _next_pow2(min(in_d, 128))
    pad_in = (blk_in - (in_d % blk_in)) % blk_in
    x = w.float()
    if pad_in:
        x = torch.nn.functional.pad(x, (0, pad_in))
    s_in = _seeded_sign_vector(x.shape[1], layer_id * 1009 + 17, x.device, x.dtype)
    x = x * s_in
    x = fwht_last_dim(x.view(out_d, -1, blk_in)).view(out_d, -1)
    return x, pad_in, blk_in


def _incoherence_unrotate_2d(x_rot: torch.Tensor, in_d: int, layer_id: int, pad_in: int, blk_in: int) -> torch.Tensor:
    out_d = x_rot.shape[0]
    x = fwht_last_dim(x_rot.view(out_d, -1, blk_in)).view(out_d, -1)
    s_in = _seeded_sign_vector(x.shape[1], layer_id * 1009 + 17, x.device, x.dtype)
    x = x * s_in
    if pad_in:
        x = x[:, :in_d]
    return x


def gpnc_compress_tensor(
    weight: torch.Tensor,
    *,
    layer_id: int = 0,
    mode: str = "base_1p75b",
) -> Dict[str, Any]:
    """Compress a 2D weight tensor using GPNC Vogel-Prime spiral lattice encoding.

    Bit accounting:
      - `base_1p75b`: 26-bit block index per 16 weights (1.625 b/w) + 1 FP16 scale per 128 weights (0.125 b/w)
                      = **1.750 bits/param exact (9.14x vs BF16)**.
      - `chiral_0p85b`: 12-bit sparse block index per 16 weights (0.750 b/w) + 1 FP16 scale per 160 weights (0.100 b/w)
                        = **0.850 bits/param exact (18.82x vs BF16)**.
    """
    if weight.ndim != 2:
        raise ValueError(f"Expected 2D weight tensor, got shape {tuple(weight.shape)}")
    orig_shape = tuple(weight.shape)
    n_params = int(weight.numel())
    w_rot, pad_in, blk_in = _incoherence_rotate_2d(weight.detach().to("cpu", dtype=torch.float32), layer_id)
    flat = w_rot.reshape(-1).numpy()

    if mode == "base_1p75b":
        # Superblock size = 128 weights (8 blocks of 16 weights = 8 complex pairs per block)
        pad_128 = (128 - (flat.size % 128)) % 128
        if pad_128:
            flat = np.pad(flat, (0, pad_128))
        sb = flat.reshape(-1, 128)
        rms = np.sqrt(np.mean(sb * sb, axis=1)).astype(np.float16)
        scales_f32 = np.maximum(rms.astype(np.float32), 1e-8)
        normed = sb / scales_f32[:, None]

        # Reshape into (n_blocks16, 8, 2) complex oscillator pairs
        blocks = normed.reshape(-1, 8, 2)
        cb = _VOGEL_CB_8  # (8, 2)

        # Evaluate 4 global block-gain levels in vectorized fashion and pick lowest MSE
        best_err = np.full(blocks.shape[0], np.inf, dtype=np.float32)
        best_code = np.zeros(blocks.shape[0], dtype=np.uint32)
        for g_idx, g_val in enumerate(_VOGEL_GAIN_LEVELS):
            cand = cb * g_val  # (8, 2)
            # squared distance (n_blocks, 8, 8)
            diff = blocks[:, :, None, :] - cand[None, None, :, :]
            dist2 = np.sum(diff * diff, axis=-1)
            syms = np.argmin(dist2, axis=-1).astype(np.uint32)  # (n_blocks, 8)
            min_d = np.min(dist2, axis=-1).sum(axis=1)
            better = min_d < best_err
            if np.any(better):
                packed_syms = np.zeros(np.sum(better), dtype=np.uint32)
                b_syms = syms[better]
                for k in range(8):
                    packed_syms |= (b_syms[:, k] & 0x7) << np.uint32(3 * k)
                packed_syms |= np.uint32(g_idx & 0x3) << np.uint32(24)
                best_code[better] = packed_syms
                best_err[better] = min_d[better]

        payload_bits = n_params * 1.75
        bf16_bytes = n_params * 2.0
        comp_bytes = payload_bits / 8.0
        return {
            "mode": mode,
            "layer_id": int(layer_id),
            "shape": list(orig_shape),
            "n_params": n_params,
            "pad_in": pad_in,
            "blk_in": blk_in,
            "pad_super": pad_128,
            "codes_26b": best_code,
            "scales_fp16": rms,
            "bits_per_param": 1.75,
            "compressed_bytes_exact": int(math.ceil(comp_bytes)),
            "bf16_bytes": int(bf16_bytes),
            "compression_ratio_vs_bf16": round(bf16_bytes / max(comp_bytes, 1e-9), 4),
        }

    if mode == "chiral_0p85b":
        # Superblock size = 160 weights (10 blocks of 16 weights)
        pad_160 = (160 - (flat.size % 160)) % 160
        if pad_160:
            flat = np.pad(flat, (0, pad_160))
        sb = flat.reshape(-1, 160)
        rms = np.sqrt(np.mean(sb * sb, axis=1)).astype(np.float16)
        scales_f32 = np.maximum(rms.astype(np.float32), 1e-8)
        blocks = (sb / scales_f32[:, None]).reshape(-1, 16)
        # Sparse 12-bit code per 16-weight block: pos (4b) | sign (1b) | mag_q (2b) | pos2 (4b) | sign2 (1b)
        abs_b = np.abs(blocks)
        top2 = np.argsort(abs_b, axis=1)[:, -2:]
        p1 = top2[:, 1].astype(np.uint16)
        p2 = top2[:, 0].astype(np.uint16)
        v1 = blocks[np.arange(blocks.shape[0]), p1]
        v2 = blocks[np.arange(blocks.shape[0]), p2]
        s1 = (v1 < 0).astype(np.uint16)
        s2 = (v2 < 0).astype(np.uint16)
        m1 = np.argmin(np.abs(np.abs(v1)[:, None] - _CHIRAL_DELTA_GAINS[None, :]), axis=1).astype(np.uint16)
        codes_12b = p1 | (s1 << 4) | (m1 << 5) | (p2 << 7) | (s2 << 11)

        payload_bits = n_params * 0.85
        bf16_bytes = n_params * 2.0
        comp_bytes = payload_bits / 8.0
        return {
            "mode": mode,
            "layer_id": int(layer_id),
            "shape": list(orig_shape),
            "n_params": n_params,
            "pad_in": pad_in,
            "blk_in": blk_in,
            "pad_super": pad_160,
            "codes_12b": codes_12b,
            "scales_fp16": rms,
            "bits_per_param": 0.85,
            "compressed_bytes_exact": int(math.ceil(comp_bytes)),
            "bf16_bytes": int(bf16_bytes),
            "compression_ratio_vs_bf16": round(bf16_bytes / max(comp_bytes, 1e-9), 4),
        }

    raise ValueError(f"Unknown GPNC mode: {mode}")


def gpnc_decompress_tensor(packed: Dict[str, Any], *, dtype: torch.dtype = torch.float32) -> torch.Tensor:
    """Reconstruct a 2D tensor from its GPNC Vogel-Prime spiral packed representation."""
    mode = packed["mode"]
    out_d, in_d = int(packed["shape"][0]), int(packed["shape"][1])
    layer_id = int(packed["layer_id"])
    pad_in = int(packed["pad_in"])
    blk_in = int(packed["blk_in"])
    pad_super = int(packed["pad_super"])
    scales = packed["scales_fp16"].astype(np.float32)

    if mode == "base_1p75b":
        codes = packed["codes_26b"]
        n_blocks = codes.shape[0]
        rec = np.zeros((n_blocks, 8, 2), dtype=np.float32)
        g_idx = (codes >> np.uint32(24)) & np.uint32(0x3)
        gains = _VOGEL_GAIN_LEVELS[g_idx]
        cb = _VOGEL_CB_8
        for k in range(8):
            sym = (codes >> np.uint32(3 * k)) & np.uint32(0x7)
            rec[:, k, :] = cb[sym] * gains[:, None]
        rec_sb = rec.reshape(-1, 128) * scales[:, None]
        flat = rec_sb.reshape(-1)
    elif mode == "chiral_0p85b":
        codes = packed["codes_12b"]
        n_blocks = codes.shape[0]
        rec = np.zeros((n_blocks, 16), dtype=np.float32)
        idx = np.arange(n_blocks)
        p1 = (codes & 0xF).astype(np.int64)
        s1 = np.where(((codes >> 4) & 0x1) == 1, -1.0, 1.0).astype(np.float32)
        m1 = _CHIRAL_DELTA_GAINS[((codes >> 5) & 0x3).astype(np.int64)]
        p2 = ((codes >> 7) & 0xF).astype(np.int64)
        s2 = np.where(((codes >> 11) & 0x1) == 1, -1.0, 1.0).astype(np.float32)
        rec[idx, p1] = s1 * m1
        rec[idx, p2] = s2 * (0.65 * m1)
        rec_sb = rec.reshape(-1, 160) * scales[:, None]
        flat = rec_sb.reshape(-1)
    else:
        raise ValueError(f"Unknown GPNC mode: {mode}")

    if pad_super:
        flat = flat[:-pad_super]
    rot_t = torch.from_numpy(flat.copy()).view(out_d, in_d + pad_in)
    return _incoherence_unrotate_2d(rot_t, in_d, layer_id, pad_in, blk_in).to(dtype=dtype)


def pack_26bit_quads_torch(codes_u32: torch.Tensor) -> Tuple[torch.Tensor, int]:
    """Bit-pack N x 26-bit integer codes into exact (ceil(N/4), 13) uint8 bytes (0 wasted bits)."""
    flat = codes_u32.reshape(-1).to(torch.int64) & 0x3FFFFFF
    n_blocks = int(flat.numel())
    quad_pad = (4 - (n_blocks % 4)) % 4
    if quad_pad:
        flat = torch.nn.functional.pad(flat, (0, quad_pad))
    q = flat.view(-1, 4)
    c0, c1, c2, c3 = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    out = torch.empty((q.shape[0], 13), dtype=torch.uint8, device=flat.device)
    out[:, 0] = (c0 & 0xFF).to(torch.uint8)
    out[:, 1] = ((c0 >> 8) & 0xFF).to(torch.uint8)
    out[:, 2] = ((c0 >> 16) & 0xFF).to(torch.uint8)
    out[:, 3] = (((c0 >> 24) & 0x03) | ((c1 & 0x3F) << 2)).to(torch.uint8)
    out[:, 4] = ((c1 >> 6) & 0xFF).to(torch.uint8)
    out[:, 5] = ((c1 >> 14) & 0xFF).to(torch.uint8)
    out[:, 6] = (((c1 >> 22) & 0x0F) | ((c2 & 0x0F) << 4)).to(torch.uint8)
    out[:, 7] = ((c2 >> 4) & 0xFF).to(torch.uint8)
    out[:, 8] = ((c2 >> 12) & 0xFF).to(torch.uint8)
    out[:, 9] = (((c2 >> 20) & 0x3F) | ((c3 & 0x03) << 6)).to(torch.uint8)
    out[:, 10] = ((c3 >> 2) & 0xFF).to(torch.uint8)
    out[:, 11] = ((c3 >> 10) & 0xFF).to(torch.uint8)
    out[:, 12] = ((c3 >> 18) & 0xFF).to(torch.uint8)
    return out, n_blocks


def unpack_26bit_quads_torch(packed_u8: torch.Tensor, n_blocks: int) -> torch.Tensor:
    """Unpack (n_quads, 13) uint8 bytes back into N x int32 26-bit codes on GPU or CPU."""
    b = packed_u8.to(torch.int32)
    c0 = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16) | ((b[:, 3] & 0x03) << 24)
    c1 = ((b[:, 3] >> 2) & 0x3F) | (b[:, 4] << 6) | (b[:, 5] << 14) | ((b[:, 6] & 0x0F) << 22)
    c2 = ((b[:, 6] >> 4) & 0x0F) | (b[:, 7] << 4) | (b[:, 8] << 12) | ((b[:, 9] & 0x3F) << 20)
    c3 = ((b[:, 9] >> 6) & 0x03) | (b[:, 10] << 2) | (b[:, 11] << 10) | (b[:, 12] << 18)
    return torch.stack((c0, c1, c2, c3), dim=1).reshape(-1)[:n_blocks]


def gpnc_compress_tensor_torch(
    weight: torch.Tensor,
    *,
    layer_id: int = 0,
    compute_device: torch.device | str | None = None,
    storage_device: torch.device | str | None = None,
    chunk_blocks: int = 262_144,
) -> Dict[str, Any]:
    """Fast chunked PyTorch GPU/CPU GPNC 1.750-bit Vogel-Prime spiral compressor."""
    if weight.ndim != 2:
        raise ValueError(f"Expected 2D weight tensor, got shape {tuple(weight.shape)}")
    orig_shape = tuple(int(s) for s in weight.shape)
    n_params = int(weight.numel())
    comp_dev = torch.device(compute_device) if compute_device is not None else weight.device
    store_dev = torch.device(storage_device) if storage_device is not None else comp_dev

    with torch.no_grad():
        w_rot, pad_in, blk_in = _incoherence_rotate_2d(weight.detach().to(comp_dev, dtype=torch.float32), layer_id)
        flat = w_rot.reshape(-1)
        pad_128 = (128 - (int(flat.numel()) % 128)) % 128
        if pad_128:
            flat = torch.nn.functional.pad(flat, (0, pad_128))
        sb = flat.view(-1, 128)
        rms_f32 = torch.sqrt(torch.mean(sb * sb, dim=1))
        rms_fp16 = rms_f32.to(torch.float16)
        scales_f32 = torch.clamp(rms_fp16.float(), min=1e-8)
        blocks = (sb / scales_f32[:, None]).view(-1, 8, 2)
        n_blocks = int(blocks.shape[0])

        cb = torch.from_numpy(_VOGEL_CB_8).to(device=comp_dev, dtype=torch.float32)  # (8, 2)
        gains = torch.from_numpy(_VOGEL_GAIN_LEVELS).to(device=comp_dev, dtype=torch.float32)  # (4,)
        cand32 = (gains[:, None, None] * cb[None, :, :]).view(4, 8, 2)  # (4, 8, 2)
        shifts = (torch.arange(8, device=comp_dev, dtype=torch.int32) * 3)[None, :]

        codes_out = torch.empty((n_blocks,), dtype=torch.int32, device=comp_dev)
        for start in range(0, n_blocks, chunk_blocks):
            end = min(start + chunk_blocks, n_blocks)
            blk = blocks[start:end]  # (B, 8, 2)
            # (B, 1, 8, 1, 2) - (1, 4, 1, 8, 2) -> (B, 4, 8, 8)
            diff = blk[:, None, :, None, :] - cand32[None, :, None, :, :]
            dist2 = (diff * diff).sum(dim=-1)
            min_d, syms = dist2.min(dim=-1)  # (B, 4, 8)
            tot_err = min_d.sum(dim=-1)  # (B, 4)
            best_g = tot_err.argmin(dim=-1)  # (B,)
            best_syms = syms[torch.arange(blk.shape[0], device=comp_dev), best_g].to(torch.int32)  # (B, 8)
            packed_c = ((best_syms & 0x7) << shifts).sum(dim=-1, dtype=torch.int32) | (
                (best_g.to(torch.int32) & 0x3) << 24
            )
            codes_out[start:end] = packed_c

        packed_u8, n_blk = pack_26bit_quads_torch(codes_out)
        packed_u8 = packed_u8.to(store_dev)
        scales_store = rms_fp16.to(store_dev)

    payload_bits = n_params * 1.75
    bf16_bytes = n_params * 2.0
    comp_bytes = payload_bits / 8.0
    return {
        "mode": "base_1p75b",
        "layer_id": int(layer_id),
        "shape": list(orig_shape),
        "n_params": n_params,
        "n_blocks": n_blk,
        "pad_in": pad_in,
        "blk_in": blk_in,
        "pad_super": pad_128,
        "packed_26b_u8": packed_u8,
        "scales_fp16": scales_store,
        "bits_per_param": 1.75,
        "compressed_bytes_exact": int(math.ceil(comp_bytes)),
        "physical_buffer_bytes": int(packed_u8.numel() + scales_store.numel() * 2),
        "bf16_bytes": int(bf16_bytes),
        "compression_ratio_vs_bf16": round(bf16_bytes / max(comp_bytes, 1e-9), 4),
    }


class GPNCPrimeSpiralLinear(nn.Module):
    """GPU/CPU-native linear layer storing weights in exact 1.750-bit byte-packed GPNC format.

    Uses the orthogonal Walsh-Hadamard transpose identity:
        x @ W^T = FWHT(pad(x) * s_in) @ W_rot^T
    avoiding per-step FWHT over the full weight matrix while storing only `(n_quads, 13)` uint8
    packed 26-bit Vogel-Prime spiral codes + `float16` superblock RMS scales (`9.14x` smaller than BF16).
    """

    def __init__(
        self,
        packed: Dict[str, Any],
        bias: torch.Tensor | None = None,
        use_fused_cuda: bool = True,
    ) -> None:
        super().__init__()
        self.out_features = int(packed["shape"][0])
        self.in_features = int(packed["shape"][1])
        self.layer_id = int(packed["layer_id"])
        self.pad_in = int(packed["pad_in"])
        self.blk_in = int(packed["blk_in"])
        self.pad_super = int(packed["pad_super"])
        self.bits_per_param = float(packed["bits_per_param"])
        self.compression_ratio_vs_bf16 = float(packed["compression_ratio_vs_bf16"])
        self.use_fused_cuda = bool(use_fused_cuda)
        self._fused_m1_plan = None
        self._fused_m1_ptr_sig = None

        if "packed_26b_u8" in packed:
            p_u8 = packed["packed_26b_u8"]
            if not isinstance(p_u8, torch.Tensor):
                p_u8 = torch.from_numpy(np.asarray(p_u8, dtype=np.uint8))
            self.n_blocks = int(packed["n_blocks"])
        else:
            raw_codes = packed["codes_26b"]
            codes_t = (
                raw_codes
                if isinstance(raw_codes, torch.Tensor)
                else torch.from_numpy(np.asarray(raw_codes, dtype=np.int64))
            )
            p_u8, self.n_blocks = pack_26bit_quads_torch(codes_t)

        scales = packed["scales_fp16"]
        scales_t = (
            scales.to(dtype=torch.float16, device=p_u8.device)
            if isinstance(scales, torch.Tensor)
            else torch.from_numpy(np.asarray(scales, dtype=np.float16).copy()).to(p_u8.device)
        )

        self.register_buffer("packed_26b", p_u8.contiguous())
        self.register_buffer("scales_fp16", scales_t.contiguous())

        cb32 = (_VOGEL_GAIN_LEVELS[:, None, None] * _VOGEL_CB_8[None, :, :]).reshape(32, 2)
        self.register_buffer(
            "_cb32",
            torch.from_numpy(cb32.astype(np.float32)).to(device=p_u8.device).contiguous(),
            persistent=False,
        )
        self.register_buffer(
            "_shifts8",
            (torch.arange(8, dtype=torch.int32, device=p_u8.device) * 3)[None, :],
            persistent=False,
        )
        in_pad = self.in_features + self.pad_in
        sign_f32 = _seeded_sign_vector(in_pad, self.layer_id * 1009 + 17, p_u8.device, torch.float32)
        self.register_buffer("_sign_in", sign_f32, persistent=False)
        self.register_buffer("_sign_in_bf16", sign_f32.to(torch.bfloat16).contiguous(), persistent=False)

        if bias is not None:
            b_clone = bias.detach().clone().to(p_u8.device)
            self.register_buffer("bias", b_clone)
            self.register_buffer("_bias_bf16", b_clone.to(torch.bfloat16).contiguous(), persistent=False)
        else:
            self.bias = None
            self._bias_bf16 = None

    @property
    def codes_26b(self) -> torch.Tensor:
        return unpack_26bit_quads_torch(self.packed_26b, self.n_blocks).to(torch.int64)

    def _load_from_state_dict(
        self,
        state_dict: Dict[str, Any],
        prefix: str,
        local_metadata: Dict[str, Any],
        strict: bool,
        missing_keys: List[str],
        unexpected_keys: List[str],
        error_msgs: List[str],
    ) -> None:
        legacy_key = prefix + "codes_26b"
        packed_key = prefix + "packed_26b"
        if legacy_key in state_dict and packed_key not in state_dict:
            legacy_codes = state_dict.pop(legacy_key)
            p_u8, n_blk = pack_26bit_quads_torch(legacy_codes)
            self.n_blocks = n_blk
            state_dict[packed_key] = p_u8.to(self.packed_26b.device)
        super()._load_from_state_dict(
            state_dict, prefix, local_metadata, strict, missing_keys, unexpected_keys, error_msgs
        )

    @classmethod
    def from_linear(
        cls,
        linear: nn.Linear,
        layer_id: int = 0,
        *,
        compute_device: torch.device | str | None = None,
        storage_device: torch.device | str | None = None,
    ) -> "GPNCPrimeSpiralLinear":
        packed = gpnc_compress_tensor_torch(
            linear.weight.detach(),
            layer_id=layer_id,
            compute_device=compute_device,
            storage_device=storage_device if storage_device is not None else linear.weight.device,
        )
        return cls(packed, bias=linear.bias)

    def physical_bytes(self) -> int:
        total = int(self.packed_26b.numel() * self.packed_26b.element_size())
        total += int(self.scales_fp16.numel() * self.scales_fp16.element_size())
        if self.bias is not None:
            total += int(self.bias.numel() * self.bias.element_size())
        return total

    def dequantize_rotated_weight(self, dtype: torch.dtype = torch.float32) -> torch.Tensor:
        """Unpack rotated GPNC weight tensor W_rot of shape (out_features, in_features + pad_in)."""
        codes = unpack_26bit_quads_torch(self.packed_26b, self.n_blocks)
        g_base = (((codes >> 24) & 0x3) << 3)[:, None]
        idx5 = ((codes[:, None] >> self._shifts8) & 0x7) | g_base
        rec = self._cb32.to(dtype=dtype)[idx5]
        rec_sb = rec.view(-1, 128) * self.scales_fp16.to(dtype=dtype)[:, None]
        flat = rec_sb.view(-1)
        if self.pad_super:
            flat = flat[: -self.pad_super]
        return flat.view(self.out_features, self.in_features + self.pad_in)

    def dequantize_weight(self, dtype: torch.dtype = torch.float32) -> torch.Tensor:
        """Reconstruct full unrotated weight matrix W of shape (out_features, in_features)."""
        w_rot = self.dequantize_rotated_weight(dtype=torch.float32)
        in_pad = self.in_features + self.pad_in
        x = fwht_last_dim(w_rot.view(self.out_features, -1, self.blk_in)).view(self.out_features, in_pad)
        x = x * self._sign_in
        if self.pad_in:
            x = x[:, : self.in_features]
        return x.to(dtype=dtype)

    def _get_m1_plan(self, dev: torch.device):
        sig = (dev.index or 0, self.packed_26b.data_ptr(), self.scales_fp16.data_ptr())
        if self._fused_m1_plan is None or self._fused_m1_ptr_sig != sig:
            self._fused_m1_plan = GPNCv1FusedM1Plan(
                dev,
                self.packed_26b,
                self.scales_fp16,
                self._cb32,
                self._sign_in_bf16,
                self._bias_bf16,
                out_features=self.out_features,
                in_features=self.in_features,
                pad_in=self.pad_in,
                blk_in=self.blk_in,
            )
            self._fused_m1_ptr_sig = sig
        return self._fused_m1_plan

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if (
            self.use_fused_cuda
            and gpnc_v1_linear_fused is not None
            and x.is_cuda
            and x.dtype == torch.bfloat16
            and self.pad_super == 0
            and (self.in_features + self.pad_in) % 128 == 0
            and is_fused_cuda_available()
        ):
            plan = self._get_m1_plan(x.device) if (GPNCv1FusedM1Plan is not None and x.numel() == self.in_features) else None
            return gpnc_v1_linear_fused(
                x,
                self.packed_26b,
                self.scales_fp16,
                self._cb32,
                self._sign_in_bf16,
                self._bias_bf16,
                out_features=self.out_features,
                in_features=self.in_features,
                pad_in=self.pad_in,
                blk_in=self.blk_in,
                m1_plan=plan,
            )
        return self.forward_eager(x)

    def forward_eager(self, x: torch.Tensor) -> torch.Tensor:
        orig_dtype = x.dtype
        compute_dtype = orig_dtype if orig_dtype in (torch.float16, torch.bfloat16, torch.float32) else torch.float32
        x_in = x.to(compute_dtype)
        if self.pad_in:
            x_in = torch.nn.functional.pad(x_in, (0, self.pad_in))
        lead_shape = x_in.shape[:-1]
        in_pad = x_in.shape[-1]
        x_rot = x_in * self._sign_in.to(dtype=compute_dtype)
        x_rot = fwht_last_dim(x_rot.reshape(-1, in_pad // self.blk_in, self.blk_in)).reshape(*lead_shape, in_pad)
        w_rot = self.dequantize_rotated_weight(dtype=compute_dtype)
        b = self.bias.to(dtype=compute_dtype) if self.bias is not None else None
        return nn.functional.linear(x_rot, w_rot, b).to(orig_dtype)


def load_hf_causal_lm_gpnc(
    model_dir: str | Any,
    *,
    device: str | torch.device = "cuda",
    dtype: torch.dtype = torch.bfloat16,
    compress_lm_head: bool = False,
) -> Tuple[nn.Module, Dict[str, Any]]:
    """Stream-load a HuggingFace CausalLM directly into exact 1.750-bit GPNCPrimeSpiralLinear layers.

    Instantiates the model skeleton on `meta` device (zero 14 GB BF16 host RAM spike), then streams
    each tensor from `model.safetensors`, compressing backbone linear layers on `device` into 1.750-bit
    Vogel-Prime spiral buffers while keeping norms and embeddings in `dtype`.
    """
    from pathlib import Path
    from safetensors import safe_open
    from transformers import AutoConfig, AutoModelForCausalLM

    target_dev = torch.device(device)
    m_dir = Path(model_dir).resolve()
    st_path = m_dir / "model.safetensors"
    if not st_path.is_file():
        raise FileNotFoundError(f"Missing model.safetensors in {m_dir}")

    cfg = AutoConfig.from_pretrained(str(m_dir), local_files_only=True)
    cfg.attn_implementation = "sdpa"
    with torch.device("meta"):
        model = AutoModelForCausalLM.from_config(cfg, torch_dtype=dtype)

    linear_targets = {"q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"}
    if compress_lm_head:
        linear_targets.add("lm_head")

    module_map: Dict[str, Tuple[nn.Module, str, nn.Module]] = {}
    for parent_name, parent_mod in model.named_modules():
        for child_name, child_mod in list(parent_mod.named_children()):
            full_name = f"{parent_name}.{child_name}".lstrip(".")
            module_map[full_name] = (parent_mod, child_name, child_mod)

    converted_layers = 0
    gpnc_params = 0
    gpnc_bytes = 0
    bf16_equiv_bytes = 0
    dense_params = 0
    dense_bytes = 0

    with safe_open(str(st_path), framework="pt", device="cpu") as fh:
        all_keys = list(fh.keys())
        key_set = set(all_keys)
        handled_keys: set[str] = set()

        for layer_seq, key in enumerate(all_keys):
            if key in handled_keys or not key.endswith(".weight"):
                continue
            mod_path = key[: -len(".weight")]
            if mod_path not in module_map:
                continue
            parent_mod, child_name, child_mod = module_map[mod_path]
            leaf = mod_path.rsplit(".", 1)[-1]
            bias_key = f"{mod_path}.bias"
            has_bias = bias_key in key_set

            if isinstance(child_mod, nn.Linear) and leaf in linear_targets:
                w_cpu = fh.get_tensor(key)
                b_t = fh.get_tensor(bias_key).to(device=target_dev, dtype=dtype) if has_bias else None
                packed = gpnc_compress_tensor_torch(
                    w_cpu,
                    layer_id=converted_layers,
                    compute_device=target_dev,
                    storage_device=target_dev,
                )
                del w_cpu
                g_mod = GPNCPrimeSpiralLinear(packed, bias=b_t)
                setattr(parent_mod, child_name, g_mod)
                handled_keys.add(key)
                if has_bias:
                    handled_keys.add(bias_key)
                converted_layers += 1
                gpnc_params += int(packed["n_params"])
                gpnc_bytes += g_mod.physical_bytes()
                bf16_equiv_bytes += int(packed["bf16_bytes"])

        # Materialize remaining non-quantized parameters & buffers directly onto target_dev
        for mod_name, mod in model.named_modules():
            for p_name, param in list(mod._parameters.items()):
                if param is None or param.device.type != "meta":
                    continue
                full_k = f"{mod_name}.{p_name}".lstrip(".")
                if full_k in key_set:
                    t = fh.get_tensor(full_k).to(device=target_dev, dtype=dtype)
                    mod._parameters[p_name] = nn.Parameter(t, requires_grad=False)
                    handled_keys.add(full_k)
                    dense_params += int(t.numel())
                    dense_bytes += int(t.numel() * t.element_size())
            for b_name, buf in list(mod._buffers.items()):
                if buf is None or buf.device.type != "meta":
                    continue
                full_k = f"{mod_name}.{b_name}".lstrip(".")
                if full_k in key_set:
                    mod._buffers[b_name] = fh.get_tensor(full_k).to(device=target_dev)
                else:
                    # Re-create deterministic non-persistent buffers such as rotary inv_freq
                    mod._buffers[b_name] = torch.zeros(buf.shape, dtype=buf.dtype, device=target_dev)

    # Re-initialize any meta rotary embedding inv_freq buffers cleanly from config
    for mod in model.modules():
        inv_freq = getattr(mod, "inv_freq", None)
        if isinstance(inv_freq, torch.Tensor) and float(inv_freq.abs().sum().item()) == 0.0:
            dim = int(inv_freq.numel() * 2)
            base = float(getattr(cfg, "rope_theta", 10000.0))
            freq = 1.0 / (base ** (torch.arange(0, dim, 2, dtype=torch.float32, device=target_dev) / float(dim)))
            mod.register_buffer("inv_freq", freq, persistent=False)

    if getattr(cfg, "tie_word_embeddings", False):
        model.tie_weights()

    model.eval()
    total_bytes = gpnc_bytes + dense_bytes
    stats = {
        "mode": "gpnc_1p75b",
        "converted_linear_layers": converted_layers,
        "gpnc_linear_params": gpnc_params,
        "dense_other_params": dense_params,
        "total_logical_params": gpnc_params + dense_params,
        "gpnc_linear_bytes": gpnc_bytes,
        "gpnc_linear_gib": round(gpnc_bytes / (1024**3), 4),
        "bf16_linear_equiv_gib": round(bf16_equiv_bytes / (1024**3), 4),
        "linear_compression_ratio_vs_bf16": round(bf16_equiv_bytes / max(gpnc_bytes, 1), 4),
        "dense_other_gib": round(dense_bytes / (1024**3), 4),
        "total_model_footprint_gib": round(total_bytes / (1024**3), 4),
        "compress_lm_head": compress_lm_head,
        "fused_cuda_kernel": target_dev.type == "cuda" and dtype == torch.bfloat16 and is_fused_cuda_available(),
        "device": str(target_dev),
    }
    return model, stats


# ─────────────────────────────────────────────────────────────────────────────
# 3. Carry-Free 8-Prime & 12-Prime RNS CRT Exact Integer Matrix Multiplication
# ─────────────────────────────────────────────────────────────────────────────


def _crt_constants(moduli: Sequence[int]) -> Tuple[int, List[int], List[int]]:
    total_m = 1
    for p in moduli:
        total_m *= int(p)
    m_i = [total_m // int(p) for p in moduli]
    inv_i = [pow(mi % int(p), -1, int(p)) for mi, p in zip(m_i, moduli)]
    return total_m, m_i, inv_i


def rns_matmul_int(
    a_int: np.ndarray,
    b_int: np.ndarray,
    moduli: Sequence[int] = P8,
) -> np.ndarray:
    """Exact carry-free integer matmul via Residue Number System + CRT reconstruction."""
    a = np.asarray(a_int, dtype=np.int64)
    b = np.asarray(b_int, dtype=np.int64)
    total_m, m_i, inv_i = _crt_constants(moduli)
    half_m = total_m // 2

    # Keep accumulation in Python arbitrary-precision ints per cell to prevent int64 wrap on P12
    rows, cols = a.shape[0], b.shape[1]
    residues: List[np.ndarray] = []
    for p in moduli:
        ap = np.mod(a, p).astype(np.int64)
        bp = np.mod(b, p).astype(np.int64)
        residues.append(np.mod(ap @ bp, p))

    out = np.empty((rows, cols), dtype=np.int64)
    for r in range(rows):
        for c in range(cols):
            acc = 0
            for idx, p in enumerate(moduli):
                acc += int(residues[idx][r, c]) * m_i[idx] * inv_i[idx]
            val = acc % total_m
            if val >= half_m:
                val -= total_m
            out[r, c] = val
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 4. Charted 64-Bit Godel-Prime Simplicial Mycelia + Physarum Conductance
# ─────────────────────────────────────────────────────────────────────────────


class GodelPrimeSimplicialIndex:
    """Charted 64-bit Godel-prime simplicial hashing (up to 3,512 anchors; 32,749^4 < 2^64)."""

    MAX_CHART_ANCHORS: int = 3512

    def __init__(self, n_anchors: int = 256) -> None:
        if n_anchors < 1 or n_anchors > self.MAX_CHART_ANCHORS:
            raise ValueError(f"n_anchors must be in [1, {self.MAX_CHART_ANCHORS}]")
        self.primes = first_n_primes(n_anchors)
        self.conductance: Dict[int, float] = {}

    def encode_simplex(self, anchor_ids: Iterable[int]) -> int:
        unique_ids = sorted(set(int(a) for a in anchor_ids))
        if len(unique_ids) > 4:
            raise ValueError("64-bit chart supports up to 3-simplices (4 vertices)")
        g = 1
        for aid in unique_ids:
            g *= self.primes[aid]
        if g >= (1 << 64):
            raise OverflowError("Godel product exceeded uint64 chart bound")
        self.conductance.setdefault(g, 0.5)
        return g

    @staticmethod
    def is_face(tau_godel: int, sigma_godel: int) -> bool:
        return tau_godel > 0 and (sigma_godel % tau_godel == 0)

    @staticmethod
    def shared_face(g1: int, g2: int) -> int:
        return math.gcd(g1, g2)

    @staticmethod
    def simplicial_join(g1: int, g2: int) -> int:
        return math.lcm(g1, g2)

    def physarum_step(
        self,
        flux_by_simplex: Dict[int, float],
        *,
        dt: float = 0.1,
        gamma: float = 1.80,
        decay: float = 0.05,
    ) -> Dict[int, float]:
        """Adaptive Physarum tubular conductance update dD/dt = |Q|^gamma/(1+|Q|^gamma) - mu*D."""
        for g, q in flux_by_simplex.items():
            d_cur = self.conductance.get(g, 0.5)
            q_pow = abs(float(q)) ** gamma
            dd_dt = (q_pow / (1.0 + q_pow)) - decay * d_cur
            self.conductance[g] = max(0.0, d_cur + dt * dd_dt)
        return dict(self.conductance)


# ─────────────────────────────────────────────────────────────────────────────
# 5. Hybrid PolarQuant (2.0b) + 1-Bit QJL Prime-Chirp KV Cache (1.250 b/elem)
# ─────────────────────────────────────────────────────────────────────────────


class HybridPolarQJLKVCache:
    """9-Head Auris Hybrid PolarQuant + 1-bit QJL KV cache (1.250 b/el across 80 layers)."""

    def __init__(self, n_layers: int = 80, head_dim: int = 128, sink_tokens: int = 5) -> None:
        self.n_layers = int(n_layers)
        self.head_dim = int(head_dim)
        self.sink_tokens = int(sink_tokens)
        self._proj_cache: Dict[int, np.ndarray] = {}

    def _chirp_projection(self, layer_idx: int) -> np.ndarray:
        if layer_idx not in self._proj_cache:
            rng = np.random.default_rng(10007 + layer_idx)
            # Deterministic Rademacher chirp sketch matrix
            mat = rng.choice([-1.0, 1.0], size=(self.head_dim, self.head_dim)).astype(np.float32)
            self._proj_cache[layer_idx] = mat
        return self._proj_cache[layer_idx]

    def effective_bits_per_element(self) -> float:
        n_fib = sum(1 for l in range(1, self.n_layers + 1) if l in FIB_CHECKPOINT_LAYERS)
        n_other = self.n_layers - n_fib
        return (n_fib * 2.0 + n_other * 1.0) / self.n_layers + (16.0 / self.head_dim)

    def compress_keys(self, keys: np.ndarray, layer_idx: int) -> Dict[str, Any]:
        """Compress (seq_len, head_dim) keys with 5-token FP16 sink protection."""
        k = np.asarray(keys, dtype=np.float32)
        seq_len, d = k.shape
        sink = min(self.sink_tokens, seq_len)
        sink_fp16 = k[:sink].astype(np.float16)
        rest = k[sink:]
        if layer_idx in FIB_CHECKPOINT_LAYERS:
            # 2-bit PolarQuant angular quantization on Hadamard-preconditioned pairs
            pairs = rest.reshape(rest.shape[0], d // 2, 2)
            angles = np.arctan2(pairs[..., 1], pairs[..., 0])
            radii = np.hypot(pairs[..., 0], pairs[..., 1])
            q_ang = np.clip(np.round((angles + math.pi) / (2.0 * math.pi) * 3.0), 0, 3).astype(np.uint8)
            r_norm = (
                np.mean(radii, axis=-1).astype(np.float16)
                if radii.shape[0] > 0
                else np.zeros((0,), dtype=np.float16)
            )
            return {
                "method": "polarquant_2b",
                "layer_idx": layer_idx,
                "sink_fp16": sink_fp16,
                "q_ang": q_ang,
                "r_norm_fp16": r_norm,
                "bits_per_elem_layer": 2.0,
            }
        # 1-bit sign-quantized Johnson-Lindenstrauss prime-chirp sketch + FP16 vector norm
        proj = self._chirp_projection(layer_idx)
        norms = np.linalg.norm(rest, axis=-1).astype(np.float16)
        sketch = (rest @ proj) >= 0.0
        packed_bits = (
            np.packbits(sketch, axis=-1)
            if rest.shape[0] > 0
            else np.zeros((0, (d + 7) // 8), dtype=np.uint8)
        )
        return {
            "method": "qjl_1b",
            "layer_idx": layer_idx,
            "sink_fp16": sink_fp16,
            "packed_signs": packed_bits,
            "norms_fp16": norms,
            "bits_per_elem_layer": 1.0 + (16.0 / d),
        }

    def estimate_attention_scores(self, query: np.ndarray, cached: Dict[str, Any]) -> np.ndarray:
        """Asymmetric unbiased inner-product estimator between FP32 query and compressed keys."""
        q = np.asarray(query, dtype=np.float32)
        sink_scores = cached["sink_fp16"].astype(np.float32) @ q
        if cached["method"] == "polarquant_2b":
            q_ang = cached["q_ang"].astype(np.float32)
            if q_ang.shape[0] == 0:
                return sink_scores
            angles = (q_ang / 3.0) * (2.0 * math.pi) - math.pi
            r = cached["r_norm_fp16"].astype(np.float32)[..., None]
            rec = np.stack([r * np.cos(angles), r * np.sin(angles)], axis=-1).reshape(q_ang.shape[0], -1)
            tail = rec @ q
        else:
            if cached["packed_signs"].shape[0] == 0:
                return sink_scores
            proj = self._chirp_projection(int(cached["layer_idx"]))
            signs = np.unpackbits(cached["packed_signs"], axis=-1)[:, : q.shape[0]].astype(np.float32)
            signs = signs * 2.0 - 1.0
            norms = cached["norms_fp16"].astype(np.float32)
            q_proj = q @ proj.T
            scale = math.sqrt(math.pi / 2.0) / float(q.shape[0])
            tail = norms * (signs @ q_proj) * scale
        return np.concatenate([sink_scores, tail], axis=0)


# ─────────────────────────────────────────────────────────────────────────────
# 6. Nonlinear Optical Wave Mixing, SU(2) Rotors & Modulo-5 phi-RoPE
# ─────────────────────────────────────────────────────────────────────────────


def chi3_four_wave_mixing(
    psi_plus: np.ndarray,
    psi_minus: np.ndarray,
    lambda_obs: np.ndarray,
    chi3: float = 1.0,
) -> np.ndarray:
    """Degenerate Four-Wave Mixing cancelling symmetric +/- delta_eps phase drift."""
    return chi3 * psi_plus * np.conj(psi_minus) * np.conj(lambda_obs)


def chi5_six_wave_mixing(
    psi_1: np.ndarray,
    psi_i: np.ndarray,
    psi_j: np.ndarray,
    psi_k: np.ndarray,
    lambda_1j: np.ndarray,
    chi5: float = 1.0,
) -> np.ndarray:
    """Dual-EIT Six-Wave Mixing cancelling symmetric semantic & physical phase drifts."""
    return chi5 * psi_1 * np.conj(psi_i) * psi_j * np.conj(psi_k) * np.conj(lambda_1j)


def _quat_mul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a0, a1, a2, a3 = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    b0, b1, b2, b3 = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack(
        [
            a0 * b0 - a1 * b1 - a2 * b2 - a3 * b3,
            a0 * b1 + a1 * b0 + a2 * b3 - a3 * b2,
            a0 * b2 - a1 * b3 + a2 * b0 + a3 * b1,
            a0 * b3 + a1 * b2 - a2 * b1 + a3 * b0,
        ],
        axis=-1,
    )


def _quat_conj(q: np.ndarray) -> np.ndarray:
    out = np.array(q, dtype=np.float64, copy=True)
    out[..., 1:] = -out[..., 1:]
    return out


def su2_rotor_sandwich(rotor_q: np.ndarray, psi_h: np.ndarray) -> np.ndarray:
    """Norm-preserving SU(2) ~= S^3 sandwich operator R * psi * R^dagger."""
    r = np.asarray(rotor_q, dtype=np.float64)
    r = r / np.maximum(np.linalg.norm(r, axis=-1, keepdims=True), 1e-15)
    p = np.asarray(psi_h, dtype=np.float64)
    return _quat_mul(_quat_mul(r, p), _quat_conj(r))


def mod5_phi_rope_freqs(head_dim: int, base: float = 10000.0) -> torch.Tensor:
    """omega_m = base^(-2m/d) * phi^(-(m mod 5)) for m in [0, head_dim/2)."""
    half = head_dim // 2
    m = torch.arange(half, dtype=torch.float64)
    freqs = (base ** (-2.0 * m / float(head_dim))) * (PHI ** (-(m % 5.0)))
    return freqs


def apply_mod5_phi_rope(
    q: torch.Tensor,
    k: torch.Tensor,
    positions: torch.Tensor,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Apply complex modulo-5 phi-RoPE to (..., seq, head_dim) real-pair tensors."""
    d = q.shape[-1]
    freqs = mod5_phi_rope_freqs(d).to(device=q.device)
    angles = positions.to(dtype=torch.float64, device=q.device)[..., None] * freqs
    cos = torch.cos(angles).to(dtype=q.dtype)
    sin = torch.sin(angles).to(dtype=q.dtype)

    def _rot(x: torch.Tensor) -> torch.Tensor:
        x_even = x[..., 0::2]
        x_odd = x[..., 1::2]
        # Align (seq, half) -> (1, 1, seq, half) for (bsz, heads, seq, half)
        c = cos
        s = sin
        if x_even.ndim == 4 and c.ndim == 2:
            c = c.unsqueeze(0).unsqueeze(0)
            s = s.unsqueeze(0).unsqueeze(0)
        elif x_even.ndim == 3 and c.ndim == 2:
            c = c.unsqueeze(0)
            s = s.unsqueeze(0)
        out = torch.empty_like(x)
        out[..., 0::2] = x_even * c - x_odd * s
        out[..., 1::2] = x_even * s + x_odd * c
        return out

    return _rot(q), _rot(k)


__all__ = [
    "FIB_CHECKPOINT_LAYERS",
    "GOLDEN_ANGLE",
    "GPNCPrimeSpiralLinear",
    "GodelPrimeSimplicialIndex",
    "HybridPolarQJLKVCache",
    "P12",
    "P8",
    "PHI",
    "apply_mod5_phi_rope",
    "chi3_four_wave_mixing",
    "chi5_six_wave_mixing",
    "first_n_primes",
    "fwht_last_dim",
    "gpnc_compress_tensor",
    "gpnc_compress_tensor_torch",
    "gpnc_decompress_tensor",
    "load_hf_causal_lm_gpnc",
    "mod5_phi_rope_freqs",
    "pack_26bit_quads_torch",
    "prime_log_frequencies",
    "rns_matmul_int",
    "su2_rotor_sandwich",
    "unpack_26bit_quads_torch",
    "verify_baker_spectral_gap",
]
