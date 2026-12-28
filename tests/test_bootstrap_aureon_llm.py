"""Tests for bundled in-repo Aureon 7B LoRA shards, HNC v2 weights, and LLM bootstrap."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parents[1]


def _load_script(name: str, rel_path: str):
    target = ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, target)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_bundled_models_exist_and_stay_under_github_50mb_per_file():
    bundled_7b = ROOT / "models" / "aureon-7b-v65k"
    bundled_hnc_v2 = ROOT / "models" / "aureon-hnc-v2-ogham32"

    assert (bundled_7b / "hf" / "config.json").is_file()
    assert (bundled_7b / "hf" / "tokenizer.json").is_file()
    assert (bundled_7b / "hf" / "model_manifest.json").is_file()
    assert (bundled_7b / "conversational_lora" / "adapter_config.json").is_file()

    shards = sorted((bundled_7b / "conversational_lora").glob("adapter_model-*-of-*.safetensors"))
    assert len(shards) >= 2

    assert (bundled_hnc_v2 / "model_bf16.safetensors").is_file()
    assert (bundled_hnc_v2 / "model_gpnc_1p75b.pt").is_file()

    for f in list(bundled_7b.rglob("*")) + list(bundled_hnc_v2.rglob("*")):
        if f.is_file():
            assert f.stat().st_size < 48 * 1024 * 1024, f"{f} exceeds 48 MiB: {f.stat().st_size}"


def test_sharded_lora_save_and_load_roundtrip(tmp_path):
    lora_mod = _load_script("aureon_lora_shard_test", "training/aureon_lora.py")

    class _TinyTransformer(nn.Module):
        def __init__(self):
            super().__init__()
            self.q_proj = nn.Linear(32, 32, bias=False)
            self.v_proj = nn.Linear(32, 32, bias=False)

        def forward(self, x):
            return self.v_proj(self.q_proj(x))

    torch.manual_seed(42)
    m1 = _TinyTransformer()
    replaced = lora_mod.inject_lora(m1, r=8, alpha=16.0, dropout=0.0, dtype=torch.bfloat16)
    assert len(replaced) == 2
    with torch.no_grad():
        for mod in m1.modules():
            if isinstance(mod, lora_mod.LoRALinear):
                mod.lora_B.normal_(0, 0.1)

    # Force 2 shards via tiny max_shard_bytes
    cfg = lora_mod.save_lora_adapter(m1, tmp_path / "sharded_lora", max_shard_bytes=1200)
    assert "shards" in cfg and len(cfg["shards"]) == 2

    torch.manual_seed(42)
    m2 = _TinyTransformer()
    loaded_meta = lora_mod.load_lora_adapter(m2, tmp_path / "sharded_lora")
    assert loaded_meta["loaded_modules"] == 2

    x = torch.randn(4, 32)
    assert torch.allclose(m1.eval()(x), m2.eval()(x), atol=1e-5, rtol=1e-5)


def test_bootstrap_aureon_llm_check_only():
    boot = _load_script("bootstrap_aureon_llm_test", "scripts/bootstrap_aureon_llm.py")
    status = boot.inspect_llm_status(verify_sha256=False)
    assert status["external_llm_required"] is False
    assert status["borrowed_model_fallback"] is False
    assert status["aureon_7b_base"]["tokenizer_bundled"] is True
    assert status["conversational_lora"]["bundled_in_repo"] is True
    assert status["conversational_lora"]["ready"] is True
    assert status["hnc_harmonic_llm_v2"]["bundled_in_repo"] is True
    assert status["hnc_harmonic_llm_v2"]["ready"] is True
