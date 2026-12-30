#!/usr/bin/env python3
"""Backwards-compatible re-export shim for `aureon.core.gpnc_v2_ldlq`."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from aureon.core.gpnc_v2_ldlq import (  # noqa: E402, F401
    GPNCv2QuadLinear,
    _CACHED_4D_CODEBOOK,
    _next_pow2,
    apply_block_hadamard_last,
    apply_inv_block_hadamard_last,
    build_4d_quaternion_codebook,
    choose_hadamard_blk,
    fwht_last_dim,
    load_hf_causal_lm_gpnc_v2,
    pack_26bit_quads,
    quantize_linear_gpnc_v2_ldlq,
    seeded_signs,
    unpack_26bit_quads,
)
