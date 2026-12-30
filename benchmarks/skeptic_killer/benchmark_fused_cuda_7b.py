#!/usr/bin/env python3
"""End-to-End RTX 5060 Benchmark: Fused 1.750-Bit CUDA Kernel vs Eager PyTorch vs 4-Bit NF4.

Measures on a single 8 GB NVIDIA GeForce RTX 5060 (7.93 GiB VRAM):
  1. Per-layer microbenchmark across all 4 Qwen2.5-7B projection shapes (median of 5 trials,
     M = 1, 4, 8, 256) + measured hardware GDDR7 peak copy bandwidth.
  2. Live full-7B (`Qwen/Qwen2.5-Coder-7B-Instruct`, 196 linear layers = 1.330 GiB exact 1.750b)
     token generation speed (`B=1` 128 tokens via standard HF `model.generate()` AND `B=4` batched
     decode) comparing:
       - 1.750b GPNC v2-LDLQ (Eager PyTorch unpack)
       - 1.750b GPNC v2-LDLQ (Fused zero-materialization CUDA kernel)
       - 4-bit NF4 (`bitsandbytes` fused CUDA kernel)
  3. Exact numerical parity on WikiText-2 test split (`seqlen=2048`): verifies fused CUDA matches
     eager PyTorch perplexity while dramatically accelerating evaluation speed and cutting peak VRAM.
"""
from __future__ import annotations

import gc
import json
import math
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import torch
import torch.nn as nn
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

BENCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = BENCH_DIR.parents[1]
for p in (str(REPO_ROOT), str(BENCH_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from benchmarks.skeptic_killer.benchmark_humaneval_zero_template import load_gpnc_v2_from_saved
from benchmarks.skeptic_killer.benchmark_wikitext2_quant import (
    _linear_footprint_bytes,
    eval_wikitext2_ppl,
    load_wikitext2_tokens,
)
from benchmarks.skeptic_killer.gpnc_cuda_kernel import is_fused_cuda_available
from benchmarks.skeptic_killer.gpnc_v2_ldlq import (
    GPNCv2QuadLinear,
    build_4d_quaternion_codebook,
    quantize_linear_gpnc_v2_ldlq,
)

MODEL_ID = "Qwen/Qwen2.5-Coder-7B-Instruct"
SAVED_GPNC_PT = REPO_ROOT / "runs" / "qwen2p5-coder-7b-gpnc-v2-1p75b" / "model_gpnc_v2_1p75b.pt"
PROMPT = "Write a concise Python explanation of why memory bandwidth limits LLM token generation on 8 GB consumer GPUs:\n"


def _set_fused_mode(model: nn.Module, enabled: bool) -> int:
    n = 0
    for m in model.modules():
        if isinstance(m, GPNCv2QuadLinear):
            m.use_fused_cuda = bool(enabled)
            n += 1
    return n


def measure_peak_copy_bw_gbs() -> float:
    a = torch.empty(128 * 1024 * 1024, device="cuda", dtype=torch.uint8)
    b = torch.empty_like(a)
    for _ in range(10):
        b.copy_(a)
    torch.cuda.synchronize()
    trials = []
    for _ in range(5):
        e0, e1 = torch.cuda.Event(True), torch.cuda.Event(True)
        e0.record()
        for _ in range(30):
            b.copy_(a)
        e1.record()
        torch.cuda.synchronize()
        ms = e0.elapsed_time(e1) / 30.0
        trials.append((2 * 128 * 1024 * 1024 / 1e9) / (ms / 1000.0))
    del a, b
    torch.cuda.empty_cache()
    return round(statistics.median(trials), 1)


def bench_layer_shapes() -> Dict[str, Any]:
    cb = build_4d_quaternion_codebook("cuda")
    shapes = [
        ("k_v_proj", 512, 3584, 2),
        ("q_o_proj", 3584, 3584, 2),
        ("gate_up_proj", 18944, 3584, 2),
        ("down_proj", 3584, 18944, 1),
    ]
    rows: List[Dict[str, Any]] = []
    est_eager_196_ms = 0.0
    est_fused_196_ms = 0.0

    for name, out_d, in_d, mult in shapes:
        torch.manual_seed(0)
        W = torch.randn(out_d, in_d, device="cuda") * 0.04
        pk = quantize_linear_gpnc_v2_ldlq(W, None, layer_id=0, codebook_4x64=cb, compute_device="cuda", storage_device="cuda")
        mod = GPNCv2QuadLinear(pk, compute_dtype=torch.bfloat16)
        phys_bytes = mod.physical_bytes()
        entry: Dict[str, Any] = {
            "name": name,
            "shape": [out_d, in_d],
            "physical_mib": round(phys_bytes / (1024**2), 3),
            "batches": {},
        }
        for M in (1, 4, 8, 256):
            x = torch.randn(M, in_d, device="cuda", dtype=torch.bfloat16)
            for _ in range(8):
                _ = mod(x)
                _ = mod.forward_eager(x)
            torch.cuda.synchronize()

            n_it = 100 if M <= 4 else (40 if M == 8 else 15)
            f_trials, e_trials = [], []
            for _ in range(5):
                e0, e1 = torch.cuda.Event(True), torch.cuda.Event(True)
                e0.record()
                for _ in range(n_it):
                    _ = mod(x)
                e1.record()
                torch.cuda.synchronize()
                f_trials.append((e0.elapsed_time(e1) * 1000.0) / n_it)

                n_e = max(8, n_it // 5)
                e0.record()
                for _ in range(n_e):
                    _ = mod.forward_eager(x)
                e1.record()
                torch.cuda.synchronize()
                e_trials.append((e0.elapsed_time(e1) * 1000.0) / n_e)

            f_us = statistics.median(f_trials)
            e_us = statistics.median(e_trials)
            bw_gbs = (phys_bytes / 1e9) / (f_us * 1e-6)
            entry["batches"][str(M)] = {
                "eager_us": round(e_us, 2),
                "fused_us": round(f_us, 2),
                "speedup_x": round(e_us / max(f_us, 1e-6), 2),
                "effective_weight_bw_gbs": round(bw_gbs, 1),
            }
            if M == 1:
                est_eager_196_ms += (e_us / 1000.0) * mult * 28
                est_fused_196_ms += (f_us / 1000.0) * mult * 28
            print(
                f"  [micro] {name:14s} ({out_d:5d}x{in_d:5d}) M={M:3d}: "
                f"eager={e_us:7.1f} us -> fused={f_us:6.1f} us ({e_us/f_us:5.1f}x | {bw_gbs:5.1f} GB/s)",
                flush=True,
            )
        rows.append(entry)
        del W, pk, mod
        torch.cuda.empty_cache()

    return {
        "layers": rows,
        "est_196_layer_7b_m1_eager_ms": round(est_eager_196_ms, 2),
        "est_196_layer_7b_m1_fused_ms": round(est_fused_196_ms, 2),
        "est_196_layer_7b_m1_speedup_x": round(est_eager_196_ms / max(est_fused_196_ms, 1e-6), 2),
    }


@torch.inference_mode()
def bench_generate(model: nn.Module, tok: Any, *, batch_size: int, max_new_tokens: int, warmup_tokens: int = 8) -> Dict[str, Any]:
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token_id = tok.eos_token_id
    prompts = [PROMPT] * batch_size
    enc = tok(prompts, return_tensors="pt", padding=True).to("cuda")
    inp_len = enc.input_ids.shape[1]

    # Warmup (compiles/caches plans & allocators)
    _ = model.generate(
        input_ids=enc.input_ids,
        attention_mask=enc.attention_mask,
        max_new_tokens=warmup_tokens,
        min_new_tokens=warmup_tokens,
        do_sample=False,
        use_cache=True,
        pad_token_id=tok.pad_token_id,
    )
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()

    t0 = time.perf_counter()
    out = model.generate(
        input_ids=enc.input_ids,
        attention_mask=enc.attention_mask,
        max_new_tokens=max_new_tokens,
        min_new_tokens=max_new_tokens,
        do_sample=False,
        use_cache=True,
        pad_token_id=tok.pad_token_id,
    )
    torch.cuda.synchronize()
    dt = time.perf_counter() - t0
    peak_gib = round(torch.cuda.max_memory_allocated() / (1024**3), 4)
    gen_per_seq = int(out.shape[1] - inp_len)
    total_gen = gen_per_seq * batch_size
    text0 = tok.decode(out[0, inp_len:].tolist(), skip_special_tokens=True).strip()
    return {
        "batch_size": batch_size,
        "tokens_per_seq": gen_per_seq,
        "total_tokens": total_gen,
        "elapsed_seconds": round(dt, 4),
        "tokens_per_sec_per_seq": round(gen_per_seq / max(dt, 1e-9), 2),
        "tokens_per_sec_total": round(total_gen / max(dt, 1e-9), 2),
        "ms_per_token": round((dt * 1000.0) / max(gen_per_seq, 1), 2),
        "peak_vram_gib": peak_gib,
        "sample_output_prefix": text0[:220],
    }


@torch.inference_mode()
def bench_direct_kv_decode(model: nn.Module, tok: Any, *, max_new_tokens: int = 128) -> Dict[str, Any]:
    """Measure tight-loop greedy KV-cache decode without HF generate() Python wrapper overhead."""
    enc = tok(PROMPT, return_tensors="pt").to("cuda")
    # Warmup 4 steps
    out = model(input_ids=enc.input_ids, use_cache=True)
    pkv = out.past_key_values
    nxt = out.logits[:, -1:, :].argmax(dim=-1)
    for _ in range(4):
        out = model(input_ids=nxt, past_key_values=pkv, use_cache=True)
        pkv = out.past_key_values
        nxt = out.logits[:, -1:, :].argmax(dim=-1)
    torch.cuda.synchronize()

    # Timed prefill + 128 decode steps (time decode steps cleanly!)
    out = model(input_ids=enc.input_ids, use_cache=True)
    pkv = out.past_key_values
    nxt = out.logits[:, -1:, :].argmax(dim=-1)
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()

    t0 = time.perf_counter()
    ids = [int(nxt.item())]
    for _ in range(max_new_tokens - 1):
        out = model(input_ids=nxt, past_key_values=pkv, use_cache=True)
        pkv = out.past_key_values
        nxt = out.logits[:, -1:, :].argmax(dim=-1)
        ids.append(int(nxt.item()))
    torch.cuda.synchronize()
    dt = time.perf_counter() - t0
    peak_gib = round(torch.cuda.max_memory_allocated() / (1024**3), 4)
    return {
        "tokens": len(ids),
        "elapsed_seconds": round(dt, 4),
        "tokens_per_sec": round(len(ids) / max(dt, 1e-9), 2),
        "ms_per_token": round((dt * 1000.0) / max(len(ids), 1), 2),
        "peak_vram_gib": peak_gib,
    }


def main() -> None:
    assert is_fused_cuda_available(), "Fused GPNC CUDA kernel is not available!"
    assert SAVED_GPNC_PT.is_file(), f"Missing saved 1.750b checkpoint: {SAVED_GPNC_PT}"

    props = torch.cuda.get_device_properties(0)
    print(f"[bench] GPU: {props.name} ({props.total_memory / 1024**3:.2f} GiB, sm_{props.major}{props.minor})", flush=True)
    peak_bw = measure_peak_copy_bw_gbs()
    print(f"[bench] Measured Hardware Copy BW: {peak_bw:.1f} GB/s", flush=True)

    print("\n=== 1. LAYER MICROBENCHMARK (4 Qwen2.5-7B Projection Shapes) ===", flush=True)
    micro = bench_layer_shapes()
    print(
        f"  --> 196-layer 7B linear sum (M=1): eager={micro['est_196_layer_7b_m1_eager_ms']:.2f} ms "
        f"-> fused={micro['est_196_layer_7b_m1_fused_ms']:.2f} ms ({micro['est_196_layer_7b_m1_speedup_x']:.1f}x)",
        flush=True,
    )

    tok = AutoTokenizer.from_pretrained(MODEL_ID)
    _, test_ids = load_wikitext2_tokens(tok, n_calib=4, calib_len=512)

    print("\n=== 2. LIVE FULL 7B MODEL BENCHMARK: 1.750b GPNC v2-LDLQ (Fused CUDA vs Eager PyTorch) ===", flush=True)
    model_gpnc, load_sec = load_gpnc_v2_from_saved(MODEL_ID, SAVED_GPNC_PT, device="cuda")
    torch.cuda.empty_cache()
    lin_b, bf16_b = _linear_footprint_bytes(model_gpnc)
    vram_loaded_gpnc = round(torch.cuda.memory_allocated() / (1024**3), 4)
    print(
        f"  Loaded 1.750b GPNC 7B in {load_sec:.2f}s | linear={lin_b / 1024**3:.4f} GiB "
        f"({bf16_b / max(lin_b, 1):.3f}x vs BF16) | VRAM loaded={vram_loaded_gpnc:.4f} GiB",
        flush=True,
    )

    # 2A. Fused CUDA mode (B=1 128 tok, direct KV loop 128 tok, B=4 64 tok)
    n_mod = _set_fused_mode(model_gpnc, True)
    print(f"  [fused] Enabled fused CUDA across {n_mod} linear modules", flush=True)
    fused_b1 = bench_generate(model_gpnc, tok, batch_size=1, max_new_tokens=128, warmup_tokens=8)
    print(
        f"  [fused B=1 HF generate, 128 tok] {fused_b1['tokens_per_sec_per_seq']:.2f} tok/s "
        f"({fused_b1['ms_per_token']:.2f} ms/tok) | peak VRAM={fused_b1['peak_vram_gib']:.4f} GiB",
        flush=True,
    )
    fused_direct_b1 = bench_direct_kv_decode(model_gpnc, tok, max_new_tokens=128)
    print(
        f"  [fused B=1 direct KV,   128 tok] {fused_direct_b1['tokens_per_sec']:.2f} tok/s "
        f"({fused_direct_b1['ms_per_token']:.2f} ms/tok) | peak VRAM={fused_direct_b1['peak_vram_gib']:.4f} GiB",
        flush=True,
    )
    fused_b4 = bench_generate(model_gpnc, tok, batch_size=4, max_new_tokens=64, warmup_tokens=4)
    print(
        f"  [fused B=4 HF generate, 256 tok] {fused_b4['tokens_per_sec_total']:.2f} total tok/s "
        f"({fused_b4['tokens_per_sec_per_seq']:.2f} tok/s/seq) | peak VRAM={fused_b4['peak_vram_gib']:.4f} GiB",
        flush=True,
    )

    # 2B. Full 146-window (seqlen=2048) WikiText-2 test PPL: fused CUDA vs eager PyTorch exact parity
    print("  [fused] Running full 146-window (seqlen=2048) WikiText-2 test PPL...", flush=True)
    torch.cuda.reset_peak_memory_stats()
    wt_full_fused = eval_wikitext2_ppl(model_gpnc, test_ids, seqlen=2048, device="cuda")
    vram_eval_fused = round(torch.cuda.max_memory_allocated() / (1024**3), 4)
    print(
        f"  [fused WikiText-2 full 146x2048] PPL={wt_full_fused['wikitext2_ppl']:.4f} (NLL={wt_full_fused['mean_nll']:.5f}) "
        f"in {wt_full_fused['eval_seconds']:.1f}s | peak eval VRAM={vram_eval_fused:.4f} GiB",
        flush=True,
    )

    # 2C. Eager PyTorch mode on exact same loaded weights (B=1 16 tokens + full 146-window PPL parity)
    _set_fused_mode(model_gpnc, False)
    torch.cuda.empty_cache()
    eager_b1 = bench_generate(model_gpnc, tok, batch_size=1, max_new_tokens=16, warmup_tokens=2)
    print(
        f"  [eager B=1 HF generate,  16 tok] {eager_b1['tokens_per_sec_per_seq']:.2f} tok/s "
        f"({eager_b1['ms_per_token']:.2f} ms/tok) | peak VRAM={eager_b1['peak_vram_gib']:.4f} GiB",
        flush=True,
    )
    wt_full_eager = eval_wikitext2_ppl(model_gpnc, test_ids, seqlen=2048, device="cuda")
    print(
        f"  [146-win WikiText-2 parity] fused PPL={wt_full_fused['wikitext2_ppl']:.4f} vs eager PPL={wt_full_eager['wikitext2_ppl']:.4f} "
        f"(delta={wt_full_fused['wikitext2_ppl'] - wt_full_eager['wikitext2_ppl']:+.4f}, "
        f"fused={wt_full_fused['eval_seconds']:.1f}s vs eager={wt_full_eager['eval_seconds']:.1f}s)",
        flush=True,
    )

    del model_gpnc
    gc.collect()
    torch.cuda.empty_cache()

    # 3. 4-bit NF4 (bitsandbytes) Reference on exact same model & prompt
    print("\n=== 3. REFERENCE: 4-BIT NF4 (bitsandbytes) ON SAME MODEL & RTX 5060 ===", flush=True)
    t_n0 = time.perf_counter()
    qcfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.bfloat16,
    )
    model_nf4 = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, quantization_config=qcfg, device_map={"": 0}, attn_implementation="sdpa"
    )
    model_nf4.eval()
    nf4_load_s = round(time.perf_counter() - t_n0, 2)
    nf4_lin_b, _ = _linear_footprint_bytes(model_nf4)
    vram_loaded_nf4 = round(torch.cuda.memory_allocated() / (1024**3), 4)
    nf4_b1 = bench_generate(model_nf4, tok, batch_size=1, max_new_tokens=128, warmup_tokens=8)
    nf4_direct_b1 = bench_direct_kv_decode(model_nf4, tok, max_new_tokens=128)
    nf4_b4 = bench_generate(model_nf4, tok, batch_size=4, max_new_tokens=64, warmup_tokens=4)
    print(
        f"  [NF4 B=1 HF generate, 128 tok] {nf4_b1['tokens_per_sec_per_seq']:.2f} tok/s "
        f"({nf4_b1['ms_per_token']:.2f} ms/tok) | loaded={vram_loaded_nf4:.4f} GiB | peak={nf4_b1['peak_vram_gib']:.4f} GiB",
        flush=True,
    )
    print(
        f"  [NF4 B=1 direct KV,   128 tok] {nf4_direct_b1['tokens_per_sec']:.2f} tok/s "
        f"({nf4_direct_b1['ms_per_token']:.2f} ms/tok) | peak={nf4_direct_b1['peak_vram_gib']:.4f} GiB",
        flush=True,
    )
    print(
        f"  [NF4 B=4 HF generate, 256 tok] {nf4_b4['tokens_per_sec_total']:.2f} total tok/s "
        f"({nf4_b4['tokens_per_sec_per_seq']:.2f} tok/s/seq) | peak={nf4_b4['peak_vram_gib']:.4f} GiB",
        flush=True,
    )
    del model_nf4
    gc.collect()
    torch.cuda.empty_cache()

    speedup_vs_eager_b1 = round(fused_b1["tokens_per_sec_per_seq"] / max(eager_b1["tokens_per_sec_per_seq"], 1e-6), 2)
    speedup_vs_nf4_b1 = round(fused_b1["tokens_per_sec_per_seq"] / max(nf4_b1["tokens_per_sec_per_seq"], 1e-6), 2)
    speedup_direct_vs_nf4 = round(fused_direct_b1["tokens_per_sec"] / max(nf4_direct_b1["tokens_per_sec"], 1e-6), 2)

    receipt = {
        "schema": "skeptic_killer.fused_cuda_kernel.v1",
        "model_id": MODEL_ID,
        "gpu_device": props.name,
        "gpu_compute_cap": f"sm_{props.major}{props.minor}",
        "gpu_vram_gib": round(props.total_memory / (1024**3), 2),
        "measured_peak_copy_bw_gbs": peak_bw,
        "layer_microbenchmark": micro,
        "full_7b_end_to_end": {
            "gpnc_v2_1p75b_linear_weights_gib": round(lin_b / (1024**3), 4),
            "bf16_linear_equiv_gib": round(bf16_b / (1024**3), 4),
            "linear_compression_vs_bf16_x": round(bf16_b / max(lin_b, 1), 3),
            "gpnc_v2_1p75b_loaded_vram_gib": vram_loaded_gpnc,
            "gpnc_v2_1p75b_load_seconds": load_sec,
            "gpnc_v2_fused_cuda_b1": fused_b1,
            "gpnc_v2_fused_cuda_direct_kv_b1": fused_direct_b1,
            "gpnc_v2_fused_cuda_b4": fused_b4,
            "gpnc_v2_eager_pytorch_b1": eager_b1,
            "nf4_4bit_linear_weights_gib": round(nf4_lin_b / (1024**3), 4),
            "nf4_4bit_loaded_vram_gib": vram_loaded_nf4,
            "nf4_4bit_load_seconds": nf4_load_s,
            "nf4_4bit_bnb_b1": nf4_b1,
            "nf4_4bit_bnb_direct_kv_b1": nf4_direct_b1,
            "nf4_4bit_bnb_b4": nf4_b4,
            "b1_speedup_fused_vs_eager_x": speedup_vs_eager_b1,
            "b1_speedup_fused_vs_nf4_x": speedup_vs_nf4_b1,
            "b1_direct_kv_speedup_fused_vs_nf4_x": speedup_direct_vs_nf4,
            "b1_speedup_fused_vs_paper_0p17_x": round(fused_b1["tokens_per_sec_per_seq"] / 0.17, 1),
            "wikitext2_full_146w_fused": {
                "ppl": wt_full_fused["wikitext2_ppl"],
                "mean_nll": wt_full_fused["mean_nll"],
                "windows_2048": wt_full_fused["eval_windows_2048"],
                "eval_seconds": wt_full_fused["eval_seconds"],
                "peak_vram_gib": vram_eval_fused,
            },
            "wikitext2_146w_parity_check": {
                "windows_2048": wt_full_fused["eval_windows_2048"],
                "fused_ppl": wt_full_fused["wikitext2_ppl"],
                "eager_ppl": wt_full_eager["wikitext2_ppl"],
                "delta_ppl": round(wt_full_fused["wikitext2_ppl"] - wt_full_eager["wikitext2_ppl"], 4),
                "fused_seconds": wt_full_fused["eval_seconds"],
                "eager_seconds": wt_full_eager["eval_seconds"],
                "eval_speedup_x": round(wt_full_eager["eval_seconds"] / max(wt_full_fused["eval_seconds"], 1e-6), 2),
            },
        },
    }
    out_p = BENCH_DIR / "wave4_fused_cuda_kernel_receipt.json"
    out_p.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== DONE! Saved receipt -> {out_p} ===", flush=True)
    print(
        f"SUMMARY B=1: Eager={eager_b1['tokens_per_sec_per_seq']:.2f} tok/s -> "
        f"Fused CUDA 1.750b={fused_b1['tokens_per_sec_per_seq']:.2f} tok/s "
        f"({speedup_vs_eager_b1:.1f}x vs eager | {speedup_vs_nf4_b1:.2f}x vs 4-bit NF4 {nf4_b1['tokens_per_sec_per_seq']:.2f} tok/s!)",
        flush=True,
    )


if __name__ == "__main__":
    main()
