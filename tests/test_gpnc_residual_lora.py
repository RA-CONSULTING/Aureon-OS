"""Unit tests for Phase 3 GPNC-Residual LoRA SVD calibration and zero-copy streaming corpus loader."""

from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import torch
import torch.nn as nn
from safetensors.torch import save_file as safetensors_save_file

from aureon.core.gpnc_prime_compression import GPNCPrimeSpiralLinear
from aureon.intelligence.live_knowledge_streamer import LiveTopologicalWorldMemory
from training.aureon_lora import (
    LoRALinear,
    initialize_gpnc_residual_lora,
    load_lora_adapter,
    save_lora_adapter,
)
from training.streaming_corpus_loader import (
    iter_jsonl_stream,
    iter_tar_shard_stream,
    iter_world_memory_digests,
)


class _TinyModel(nn.Module):
    def __init__(self, d: int = 128) -> None:
        super().__init__()
        self.q_proj = nn.Linear(d, d, bias=False)
        self.v_proj = nn.Linear(d, d, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.q_proj(x) + self.v_proj(x)


def test_gpnc_residual_lora_improves_cosine_and_roundtrips(tmp_path: Path) -> None:
    torch.manual_seed(7)
    d = 128
    base_dense = _TinyModel(d=d).eval()

    # Save synthetic "canonical" BF16 base weights for this isolated unit test
    base_dir = tmp_path / "base"
    base_dir.mkdir()
    safetensors_save_file(
        {
            "q_proj.weight": base_dense.q_proj.weight.detach().to(torch.bfloat16).contiguous(),
            "v_proj.weight": base_dense.v_proj.weight.detach().to(torch.bfloat16).contiguous(),
        },
        str(base_dir / "model.safetensors"),
    )

    # Convert to 1.750-bit GPNCPrimeSpiralLinear
    gpnc_model = _TinyModel(d=d)
    gpnc_model.q_proj = GPNCPrimeSpiralLinear.from_linear(base_dense.q_proj, layer_id=0, storage_device="cpu")
    gpnc_model.v_proj = GPNCPrimeSpiralLinear.from_linear(base_dense.v_proj, layer_id=1, storage_device="cpu")

    # Initialize GPNC-Residual LoRA on exact quantization residual W_bf16 - W_gpnc
    stats = initialize_gpnc_residual_lora(
        gpnc_model,
        base_dir,
        r=16,
        alpha=32.0,
        target_modules=("q_proj", "v_proj"),
        compute_device="cpu",
        dtype=torch.bfloat16,
    )
    assert stats["layers_calibrated"] == 2
    assert stats["mean_cosine_after"] > stats["mean_cosine_before"]
    assert stats["mean_rel_error_after"] < stats["mean_rel_error_before"]

    # Confirm forward pass stays differentiable back to inputs & trains only LoRA A/B
    x = torch.randn(2, 4, d, dtype=torch.bfloat16, requires_grad=True)
    out = gpnc_model(x).float().sum()
    out.backward()
    assert x.grad is not None
    assert isinstance(gpnc_model.q_proj, LoRALinear)
    assert gpnc_model.q_proj.lora_A.grad is not None
    assert gpnc_model.q_proj.lora_B.grad is not None

    # Save & reload sharded adapter onto fresh GPNC model
    hat_dir = tmp_path / "hat"
    save_lora_adapter(gpnc_model, hat_dir, config_meta={"hat": "gpnc_test"}, max_shard_bytes=8192)
    fresh_gpnc = _TinyModel(d=d)
    fresh_gpnc.q_proj = GPNCPrimeSpiralLinear.from_linear(base_dense.q_proj, layer_id=0, storage_device="cpu")
    fresh_gpnc.v_proj = GPNCPrimeSpiralLinear.from_linear(base_dense.v_proj, layer_id=1, storage_device="cpu")
    load_meta = load_lora_adapter(fresh_gpnc, hat_dir, trainable=False)
    assert load_meta["loaded_modules"] == 2

    with torch.no_grad():
        y1 = gpnc_model.eval()(x.detach())
        y2 = fresh_gpnc.eval()(x.detach())
    assert torch.allclose(y1, y2, atol=1e-2, rtol=1e-2)


def test_zero_copy_streaming_loader_tar_jsonl_and_world_memory(tmp_path: Path) -> None:
    # 1. Build a small POSIX tar shard in tmp_path with duplicate + sloppy row
    tar_path = tmp_path / "shard.tar"
    rec_good = json.dumps({"title": "Solar Wind", "text": "Measured solar wind speed reached 415 km/s from NOAA real-time feeds."}).encode("utf-8")
    rec_dup = rec_good
    rec_slop = json.dumps({"title": "Slop", "text": "Let's dive into this rich tapestry of paradigm shifts right now."}).encode("utf-8")
    with tarfile.open(str(tar_path), "w") as tf:
        for name, data in (("001.json", rec_good), ("002.json", rec_dup), ("003.json", rec_slop)):
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))

    rows = list(iter_tar_shard_stream(tar_path, dedup=True, anti_slop=True))
    assert len(rows) == 1
    assert "415 km/s" in rows[0]["response"]

    # 2. JSONL stream
    jl = tmp_path / "rows.jsonl"
    jl.write_text(rec_good.decode("utf-8") + "\n" + rec_dup.decode("utf-8") + "\n", encoding="utf-8")
    jl_rows = list(iter_jsonl_stream(jl, dedup=True, anti_slop=True))
    assert len(jl_rows) == 1

    # 3. LiveTopologicalWorldMemory stream
    mem = LiveTopologicalWorldMemory()
    mem.ingest_layer01_record(
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "open_web",
            "pinned_url": "https://example.org/wind",
            "title": "Solar Wind Speed",
            "snippet": "NOAA reports 415 km/s solar wind velocity under quiet geomagnetic conditions.",
            "observedAt": "2026-12-29T12:00:00Z",
            "retrievedAt": "2026-12-29T12:00:01Z",
            "stale": False,
            "orders": 0,
            "observation_only": True,
        },
        publish_bus=False,
    )
    mem_rows = list(iter_world_memory_digests(mem, dedup=True, anti_slop=True))
    assert len(mem_rows) == 1
    assert "https://example.org/wind" in mem_rows[0]["response"]
