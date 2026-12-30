#!/usr/bin/env python3
"""Backwards-compatible re-export shim for `aureon.core.gpnc_cuda_kernel`."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from aureon.core.gpnc_cuda_kernel import (  # noqa: E402, F401
    CUDA_KERNEL_SRC,
    GPNCFusedM1Plan,
    GPNCv1FusedM1Plan,
    _BUNDLES,
    _GPNCKernelBundle,
    _PROBE_FAILED,
    _WORK_CACHE,
    _get_work,
    _load_nvrtc_and_driver,
    get_gpnc_cuda_bundle,
    gpnc_v1_dequant_bf16_fused,
    gpnc_v1_linear_fused,
    gpnc_v2_dequant_bf16_fused,
    gpnc_v2_linear_fused,
    is_fused_cuda_available,
)
