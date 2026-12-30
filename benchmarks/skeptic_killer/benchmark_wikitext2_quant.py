#!/usr/bin/env python3
"""Head-to-Head WikiText-2 Perplexity, VRAM, Throughput & Generation Benchmark on Consumer GPU.

Compares four exact configurations on the same Hugging Face model (default: Qwen/Qwen2.5-1.5B)
using the standard GPTQ / QuIP# evaluation protocol (WikiText-2 test split, seqlen=2048):
  1. BF16 reference
  2. 4-bit NF4 (bitsandbytes double-quant, Tim Dettmers baseline)
  3. GPNC v1 (1.750 b/param exact, naive 2D round-to-nearest — baseline before upgrade)
  4. GPNC v2-LDLQ (1.750 b/param exact, 13-byte quads — 4D lattice + double-Hadamard +
     sequential layer-by-layer Hessian-Cholesky LDLQ error feedback calibrated on WikiText-2 train)

Zero data leakage: LDLQ Hessians are accumulated strictly from WikiText-2 TRAIN tokens;
perplexity is evaluated strictly on held-out WikiText-2 TEST tokens.
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.core.gpnc_prime_compression import GPNCPrimeSpiralLinear, gpnc_compress_tensor_torch
from benchmarks.skeptic_killer.gpnc_v2_ldlq import (
    GPNCv2QuadLinear,
    apply_block_hadamard_last,
    build_4d_quaternion_codebook,
    choose_hadamard_blk,
    quantize_linear_gpnc_v2_ldlq,
    seeded_signs,
)

LINEAR_NAMES = ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")
SAMPLE_PROMPT = "The primary memory bottleneck when running large language models on 8 GB consumer GPUs is"


def load_wikitext2_tokens(tokenizer: Any, n_calib: int = 128, calib_len: int = 512) -> Tuple[torch.Tensor, torch.Tensor]:
    """Return (calib_ids [n_calib, calib_len] from TRAIN, test_ids [1, N_test] from TEST)."""
    ds_tr = load_dataset("Salesforce/wikitext", "wikitext-2-raw-v1", split="train")
    ds_te = load_dataset("Salesforce/wikitext", "wikitext-2-raw-v1", split="test")

    # Deterministic calibration slice strictly from TRAIN split
    train_text = "\n\n".join(x for x in ds_tr["text"] if len(x.strip()) > 40)
    tr_ids = tokenizer(train_text, return_tensors="pt", add_special_tokens=False).input_ids[0]
    step = max(calib_len, (tr_ids.numel() - calib_len) // max(n_calib, 1))
    chunks = [tr_ids[i * step : i * step + calib_len] for i in range(n_calib) if i * step + calib_len <= tr_ids.numel()]
    calib = torch.stack(chunks[:n_calib], dim=0)

    # Full standard WikiText-2 TEST split
    test_text = "\n\n".join(ds_te["text"])
    test_ids = tokenizer(test_text, return_tensors="pt", add_special_tokens=False).input_ids
    return calib, test_ids


@torch.no_grad()
def eval_wikitext2_ppl(model: nn.Module, test_ids: torch.Tensor, seqlen: int = 2048, device: str = "cuda") -> Dict[str, Any]:
    """Exact non-overlapping seqlen-2048 WikiText-2 perplexity (standard GPTQ/QuIP# protocol).

    Runs backbone once per 2048-token window and chunks lm_head + FP32 cross-entropy in 256-token
    slices to eliminate the 623 MiB BF16 + 1.24 GiB FP32 logits spike on 152k-vocab 7B models.
    """
    model.eval()
    n_samples = test_ids.numel() // seqlen
    total_nll = 0.0
    total_tok = 0
    t0 = time.perf_counter()
    for i in range(n_samples):
        batch = test_ids[:, i * seqlen : (i + 1) * seqlen].to(device)
        base_out = model.model(batch, use_cache=False)
        hidden = base_out.last_hidden_state[:, :-1, :]  # (1, 2047, d_model) — only ~15 MiB!
        labels = batch[:, 1:]
        for st in range(0, hidden.shape[1], 256):
            lg_c = model.lm_head(hidden[:, st : st + 256, :]).float()
            lb_c = labels[:, st : st + 256]
            loss_c = F.cross_entropy(lg_c.reshape(-1, lg_c.size(-1)), lb_c.reshape(-1), reduction="sum")
            total_nll += float(loss_c.item())
            total_tok += int(lb_c.numel())
            del lg_c, lb_c, loss_c
        del base_out, hidden, labels, batch
        if (i + 1) % 15 == 0 or i == 0 or i == n_samples - 1:
            print(f"  [eval] window {i + 1}/{n_samples} ({time.perf_counter() - t0:.1f}s)", flush=True)
    mean_nll = total_nll / float(max(total_tok, 1))
    ppl = math.exp(min(mean_nll, 20.0))
    return {
        "wikitext2_ppl": round(ppl, 4),
        "mean_nll": round(mean_nll, 5),
        "eval_windows_2048": n_samples,
        "eval_seconds": round(time.perf_counter() - t0, 2),
    }


@torch.no_grad()
def bench_generation(model: nn.Module, tokenizer: Any, device: str = "cuda", max_new_tokens: int = 64) -> Dict[str, Any]:
    """Measure real greedy decode tok/s (after 1 warmup call) and capture verbatim output sample."""
    model.eval()
    torch.cuda.empty_cache()
    enc = tokenizer(SAMPLE_PROMPT, return_tensors="pt").to(device)
    _ = model.generate(**enc, max_new_tokens=2, do_sample=False, use_cache=True, pad_token_id=tokenizer.eos_token_id)
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    out = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, use_cache=True, pad_token_id=tokenizer.eos_token_id)
    torch.cuda.synchronize()
    dt = time.perf_counter() - t0
    new_ids = out[0, enc.input_ids.shape[1] :].tolist()
    text = tokenizer.decode(new_ids, skip_special_tokens=True)
    return {
        "generated_tokens": len(new_ids),
        "decode_seconds": round(dt, 3),
        "tokens_per_sec": round(len(new_ids) / max(dt, 1e-6), 2),
        "prompt": SAMPLE_PROMPT,
        "completion": text.strip(),
    }


def _linear_footprint_bytes(model: nn.Module) -> Tuple[int, int]:
    """Return (linear_bytes, bf16_equiv_linear_bytes)."""
    lin_b = 0
    bf16_b = 0
    for name, mod in model.named_modules():
        leaf = name.rsplit(".", 1)[-1]
        if leaf not in LINEAR_NAMES:
            continue
        if isinstance(mod, (GPNCPrimeSpiralLinear, GPNCv2QuadLinear)):
            lin_b += mod.physical_bytes()
            bf16_b += mod.out_features * mod.in_features * 2
        elif isinstance(mod, nn.Linear):
            if hasattr(mod.weight, "quant_state"):
                # bitsandbytes 4-bit NF4 physical storage + quant_state metadata
                lin_b += int(mod.weight.numel() * mod.weight.element_size())
                qs = mod.weight.quant_state
                if getattr(qs, "absmax", None) is not None:
                    lin_b += int(qs.absmax.numel() * qs.absmax.element_size())
                if getattr(qs, "state2", None) is not None and getattr(qs.state2, "absmax", None) is not None:
                    lin_b += int(qs.state2.absmax.numel() * qs.state2.absmax.element_size())
                bf16_b += mod.out_features * mod.in_features * 2
            else:
                lin_b += int(mod.weight.numel() * mod.weight.element_size())
                bf16_b += mod.out_features * mod.in_features * 2
    return lin_b, bf16_b


def _compute_rotated_hessian(x_samples: torch.Tensor, layer_id: int, device: str = "cuda") -> torch.Tensor:
    """Compute H_rot = (X_rot^T X_rot) / N in float32 on GPU in chunks to stay well inside 8 GB VRAM."""
    in_d = int(x_samples.shape[-1])
    blk_in = choose_hadamard_blk(in_d, 128)
    pad_in = (128 - (in_d % 128)) % 128
    if (in_d + pad_in) % blk_in != 0:
        lcm_in = math.lcm(128, blk_in)
        pad_in = (lcm_in - (in_d % lcm_in)) % lcm_in
    in_pad = in_d + pad_in
    s_in = seeded_signs(in_pad, layer_id * 1009 + 17, torch.device(device), torch.float32)

    H = torch.zeros((in_pad, in_pad), dtype=torch.float32, device=device)
    flat = x_samples.reshape(-1, in_d)
    n_tok = int(flat.shape[0])
    for st in range(0, n_tok, 2048):
        chunk = flat[st : st + 2048].to(device=device, dtype=torch.float32)
        if pad_in:
            chunk = F.pad(chunk, (0, pad_in))
        c_rot = apply_block_hadamard_last(chunk, s_in, blk_in)
        H.addmm_(c_rot.T, c_rot)
    H.div_(float(max(n_tok, 1)))
    return H


@torch.no_grad()
def quantize_model_gpnc_v1_rtn(model: nn.Module, device: str = "cuda") -> float:
    """Stream-convert all backbone linear layers to original v1 naive 2D 1.750-bit GPNC (RTN)."""
    t0 = time.perf_counter()
    layer_seq = 0
    for block in model.model.layers:
        for parent, attr in (
            (block.self_attn, "q_proj"),
            (block.self_attn, "k_proj"),
            (block.self_attn, "v_proj"),
            (block.self_attn, "o_proj"),
            (block.mlp, "gate_proj"),
            (block.mlp, "up_proj"),
            (block.mlp, "down_proj"),
        ):
            lin = getattr(parent, attr)
            packed = gpnc_compress_tensor_torch(
                lin.weight.detach(), layer_id=layer_seq, compute_device=device, storage_device="cpu"
            )
            bias = lin.bias.detach().to(device="cpu", dtype=torch.bfloat16) if lin.bias is not None else None
            setattr(parent, attr, GPNCPrimeSpiralLinear(packed, bias=bias))
            layer_seq += 1
        torch.cuda.empty_cache()
    for block in model.model.layers:
        block.to(device)
    return round(time.perf_counter() - t0, 2)


@torch.no_grad()
def quantize_model_gpnc_v2_ldlq(
    model: nn.Module,
    calib_ids: torch.Tensor,
    *,
    use_hessian: bool = True,
    double_hadamard: bool = True,
    damp_ratio: float = 0.01,
    device: str = "cuda",
) -> float:
    """Sequential layer-by-layer GPNC v2-LDLQ (1.750 b/param exact, 13-byte quads) calibration & quantization.

    Streams one transformer block at a time onto GPU so even 7B checkpoints stay inside 8 GB VRAM.
    """
    t0 = time.perf_counter()
    dev = torch.device(device)
    cb = build_4d_quaternion_codebook(dev)
    dtype = torch.bfloat16

    # Put embeddings on GPU to extract initial hidden states for calibration chunks
    model.model.embed_tokens.to(dev)
    model.model.rotary_emb.to(dev)
    n_calib, seq_c = calib_ids.shape
    pos_ids = torch.arange(seq_c, device=dev).unsqueeze(0)

    # Keep calibration activations in CPU pinned/bf16 RAM to save VRAM (e.g. 128*512*1536*2B = 201 MB)
    hiddens_cpu: List[torch.Tensor] = []
    for i in range(0, n_calib, 8):
        inp = calib_ids[i : i + 8].to(dev)
        h = model.model.embed_tokens(inp).to(dtype)
        hiddens_cpu.append(h.cpu())
    model.model.embed_tokens.cpu()
    torch.cuda.empty_cache()

    layer_seq = 0
    num_layers = len(model.model.layers)

    for l_idx, block in enumerate(model.model.layers):
        block.to(dev)
        block.eval()

        # Pass 1: capture input activations for (q/k/v), o_proj, and (gate/up) in sequential groups
        def capture_inputs_for_modules(target_mods: Dict[str, nn.Module]) -> Dict[str, torch.Tensor]:
            bufs: Dict[str, List[torch.Tensor]] = {k: [] for k in target_mods}
            hooks = []
            for k, m in target_mods.items():
                def _make_hook(key: str):
                    def _hook(_mod, args, _out):
                        bufs[key].append(args[0].detach().cpu())
                    return _hook
                hooks.append(m.register_forward_hook(_make_hook(k)))
            for h_b in hiddens_cpu:
                hb = h_b.to(dev)
                pe = model.model.rotary_emb(hb, pos_ids.expand(hb.shape[0], -1))
                _ = block(hb, position_embeddings=pe, use_cache=False)
            for hk in hooks:
                hk.remove()
            return {k: torch.cat(v, dim=0) for k, v in bufs.items()}

        def capture_online_hessian(target_mod: nn.Module, layer_id: int) -> torch.Tensor:
            """Accumulate rotated Hessian H_rot online on GPU with zero giant CPU activation buffer."""
            in_d = int(target_mod.in_features)
            blk_in = choose_hadamard_blk(in_d, 128)
            pad_in = (128 - (in_d % 128)) % 128
            if (in_d + pad_in) % blk_in != 0:
                lcm_in = math.lcm(128, blk_in)
                pad_in = (lcm_in - (in_d % lcm_in)) % lcm_in
            in_pad = in_d + pad_in
            s_in = seeded_signs(in_pad, layer_id * 1009 + 17, dev, torch.float32)
            H = torch.zeros((in_pad, in_pad), dtype=torch.float32, device=dev)
            n_tok = [0]

            def _hook(_mod, args, _out):
                flat = args[0].detach().reshape(-1, in_d)
                for st in range(0, flat.shape[0], 1024):
                    ch = flat[st : st + 1024].to(device=dev, dtype=torch.float32)
                    if pad_in:
                        ch = F.pad(ch, (0, pad_in))
                    cr = apply_block_hadamard_last(ch, s_in, blk_in)
                    H.addmm_(cr.T, cr)
                    n_tok[0] += int(ch.shape[0])

            hk = target_mod.register_forward_hook(_hook)
            for h_b in hiddens_cpu:
                hb = h_b.to(dev)
                pe = model.model.rotary_emb(hb, pos_ids.expand(hb.shape[0], -1))
                _ = block(hb, position_embeddings=pe, use_cache=False)
            hk.remove()
            H.div_(float(max(n_tok[0], 1)))
            return H

        if use_hessian:
            # Stage 1: q_proj, k_proj, v_proj (all share input_layernorm output)
            cap1 = capture_inputs_for_modules({"q_proj": block.self_attn.q_proj})
            x_qkv = cap1["q_proj"]
            for attr in ("q_proj", "k_proj", "v_proj"):
                lin = getattr(block.self_attn, attr)
                H_rot = _compute_rotated_hessian(x_qkv, layer_seq, device=device)
                packed = quantize_linear_gpnc_v2_ldlq(
                    lin.weight.detach(),
                    H_rot,
                    layer_id=layer_seq,
                    codebook_4x64=cb,
                    double_hadamard=double_hadamard,
                    damp_ratio=damp_ratio,
                    compute_device=device,
                    storage_device=device,
                    compute_dtype=dtype,
                )
                setattr(block.self_attn, attr, GPNCv2QuadLinear(packed, bias=lin.bias, compute_dtype=dtype))
                del H_rot
                layer_seq += 1
            del x_qkv, cap1
            torch.cuda.empty_cache()

            # Stage 2: o_proj (online Hessian AFTER q/k/v quantized so o_proj compensates attention drift!)
            H_o = capture_online_hessian(block.self_attn.o_proj, layer_seq)
            lin_o = block.self_attn.o_proj
            packed_o = quantize_linear_gpnc_v2_ldlq(
                lin_o.weight.detach(),
                H_o,
                layer_id=layer_seq,
                codebook_4x64=cb,
                double_hadamard=double_hadamard,
                damp_ratio=damp_ratio,
                compute_device=device,
                storage_device=device,
                compute_dtype=dtype,
            )
            block.self_attn.o_proj = GPNCv2QuadLinear(packed_o, bias=lin_o.bias, compute_dtype=dtype)
            del H_o
            layer_seq += 1
            torch.cuda.empty_cache()

            # Stage 3: gate_proj, up_proj (share post_attention_layernorm output)
            cap3 = capture_inputs_for_modules({"gate_proj": block.mlp.gate_proj})
            x_mlp = cap3["gate_proj"]
            for attr in ("gate_proj", "up_proj"):
                lin = getattr(block.mlp, attr)
                H_rot = _compute_rotated_hessian(x_mlp, layer_seq, device=device)
                packed = quantize_linear_gpnc_v2_ldlq(
                    lin.weight.detach(),
                    H_rot,
                    layer_id=layer_seq,
                    codebook_4x64=cb,
                    double_hadamard=double_hadamard,
                    damp_ratio=damp_ratio,
                    compute_device=device,
                    storage_device=device,
                    compute_dtype=dtype,
                )
                setattr(block.mlp, attr, GPNCv2QuadLinear(packed, bias=lin.bias, compute_dtype=dtype))
                del H_rot
                layer_seq += 1
            del x_mlp, cap3
            torch.cuda.empty_cache()

            # Stage 4: down_proj (online Hessian AFTER gate/up quantized — zero 2.5 GB CPU spike on 7B!)
            H_d = capture_online_hessian(block.mlp.down_proj, layer_seq)
            lin_d = block.mlp.down_proj
            # Pass H_d in a single-element list so we can drop caller reference before Cholesky peak if needed,
            # or free immediately right after quantize returns (H_d mutated in-place, zero clone!)
            packed_d = quantize_linear_gpnc_v2_ldlq(
                lin_d.weight.detach(),
                H_d,
                layer_id=layer_seq,
                codebook_4x64=cb,
                double_hadamard=double_hadamard,
                damp_ratio=damp_ratio,
                compute_device=device,
                storage_device=device,
                compute_dtype=dtype,
            )
            del H_d
            block.mlp.down_proj = GPNCv2QuadLinear(packed_d, bias=lin_d.bias, compute_dtype=dtype)
            layer_seq += 1
            torch.cuda.empty_cache()

            # Propagate quantized block outputs forward as calibration inputs to block l+1, then offload block to CPU!
            next_hiddens: List[torch.Tensor] = []
            for h_b in hiddens_cpu:
                hb = h_b.to(dev)
                pe = model.model.rotary_emb(hb, pos_ids.expand(hb.shape[0], -1))
                out = block(hb, position_embeddings=pe, use_cache=False)
                h_next = out[0] if isinstance(out, tuple) else out
                next_hiddens.append(h_next.detach().cpu())
            hiddens_cpu = next_hiddens
            block.cpu()
        else:
            for parent, attr in (
                (block.self_attn, "q_proj"),
                (block.self_attn, "k_proj"),
                (block.self_attn, "v_proj"),
                (block.self_attn, "o_proj"),
                (block.mlp, "gate_proj"),
                (block.mlp, "up_proj"),
                (block.mlp, "down_proj"),
            ):
                lin = getattr(parent, attr)
                packed = quantize_linear_gpnc_v2_ldlq(
                    lin.weight.detach(),
                    None,
                    layer_id=layer_seq,
                    codebook_4x64=cb,
                    double_hadamard=double_hadamard,
                    compute_device=device,
                    storage_device="cpu",
                    compute_dtype=dtype,
                )
                setattr(parent, attr, GPNCv2QuadLinear(packed, bias=lin.bias, compute_dtype=dtype))
                layer_seq += 1
            block.cpu()

        if (l_idx + 1) % 4 == 0 or l_idx == 0 or l_idx == num_layers - 1:
            print(f"  [gpnc_v2_ldlq] quantized layer {l_idx + 1}/{num_layers} ({time.perf_counter() - t0:.1f}s)", flush=True)
        torch.cuda.empty_cache()

    # Move all compact 1.750-bit quantized blocks + embeddings/head onto GPU for evaluation
    for block in model.model.layers:
        block.to(dev)
    model.model.embed_tokens.to(dev)
    model.model.norm.to(dev)
    model.lm_head.to(dev)
    return round(time.perf_counter() - t0, 2)


def run_single_method(model_id: str, method: str, n_calib: int = 128) -> Dict[str, Any]:
    device = "cuda"
    print(f"[bench] Model={model_id} | Method={method} | GPU={torch.cuda.get_device_name(0)}", flush=True)
    tok = AutoTokenizer.from_pretrained(model_id)
    calib_ids, test_ids = load_wikitext2_tokens(tok, n_calib=n_calib, calib_len=512)

    slug = model_id.replace("/", "_").replace(".", "p").lower()
    out_p = Path(__file__).with_name(f"wave2_wikitext2_{slug}_receipt.json")
    if out_p.is_file():
        results = json.loads(out_p.read_text(encoding="utf-8"))
    else:
        results = {
            "schema": "skeptic_killer.wikitext2_quant_bench.v1",
            "model_id": model_id,
            "gpu_device": torch.cuda.get_device_name(0),
            "gpu_vram_gib": round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2),
            "calib_tokens_train_only": int(calib_ids.numel()),
            "eval_dataset": "Salesforce/wikitext (wikitext-2-raw-v1 test, seqlen=2048)",
            "methods": {},
        }

    def _record_eval(name: str, model: nn.Module, quant_sec: float, bits_per_param: float) -> None:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        vram_loaded = round(torch.cuda.memory_allocated() / (1024**3), 4)
        lin_b, bf16_b = _linear_footprint_bytes(model)
        gen_res = bench_generation(model, tok, device=device, max_new_tokens=64)
        ppl_res = eval_wikitext2_ppl(model, test_ids, seqlen=2048, device=device)
        vram_peak = round(torch.cuda.max_memory_allocated() / (1024**3), 4)
        entry = {
            "bits_per_linear_param": bits_per_param,
            "linear_weights_gib": round(lin_b / (1024**3), 4),
            "bf16_linear_equiv_gib": round(bf16_b / (1024**3), 4),
            "linear_compression_vs_bf16_x": round(bf16_b / max(lin_b, 1), 3),
            "vram_loaded_gib": vram_loaded,
            "vram_peak_gib": vram_peak,
            "quant_or_load_seconds": quant_sec,
            **ppl_res,
            **gen_res,
        }
        results["methods"][name] = entry
        out_p.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(
            f"[RESULT] {name:18s} | PPL={entry['wikitext2_ppl']:9.4f} | "
            f"Lin={entry['linear_weights_gib']:.3f} GiB ({entry['linear_compression_vs_bf16_x']:.2f}x) | "
            f"VRAM={vram_loaded:.3f}/{vram_peak:.3f} GiB | {entry['tokens_per_sec']:.2f} tok/s",
            flush=True,
        )
        print(f"         sample: {entry['completion'][:160]!r}", flush=True)

    if method == "bf16":
        t0 = time.perf_counter()
        m = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16, attn_implementation="sdpa").to(device)
        _record_eval("bf16", m, round(time.perf_counter() - t0, 2), 16.0)
    elif method == "nf4_4bit_bnb":
        t0 = time.perf_counter()
        bnb_cfg = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        m = AutoModelForCausalLM.from_pretrained(
            model_id, quantization_config=bnb_cfg, device_map={"": 0}, attn_implementation="sdpa"
        )
        _record_eval("nf4_4bit_bnb", m, round(time.perf_counter() - t0, 2), 4.0)
    elif method == "gpnc_v1_1p75b_rtn":
        m = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16, attn_implementation="sdpa")
        q_sec = quantize_model_gpnc_v1_rtn(m, device=device)
        m.model.embed_tokens.to(device)
        m.model.norm.to(device)
        m.lm_head.to(device)
        m.model.rotary_emb.to(device)
        for blk in m.model.layers:
            blk.to(device)
        _record_eval("gpnc_v1_1p75b_rtn", m, q_sec, 1.75)
    elif method == "gpnc_v2_1p75b_ldlq":
        m = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16, attn_implementation="sdpa")
        q_sec = quantize_model_gpnc_v2_ldlq(
            m, calib_ids, use_hessian=True, double_hadamard=True, damp_ratio=0.01, device=device
        )
        _record_eval("gpnc_v2_1p75b_ldlq", m, q_sec, 1.75)
    else:
        raise ValueError(f"Unknown method: {method}")
    return results


def main() -> None:
    import subprocess

    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--n-calib", type=int, default=128)
    ap.add_argument("--method", default="all", choices=["all", "bf16", "nf4_4bit_bnb", "gpnc_v1_1p75b_rtn", "gpnc_v2_1p75b_ldlq"])
    ap.add_argument("--skip-bf16", action="store_true")
    args = ap.parse_args()

    if args.method == "all":
        order = ["bf16", "nf4_4bit_bnb", "gpnc_v1_1p75b_rtn", "gpnc_v2_1p75b_ldlq"]
        if args.skip_bf16:
            order = [m for m in order if m != "bf16"]
        for m in order:
            cmd = [sys.executable, str(Path(__file__).resolve()), "--model", args.model, "--n-calib", str(args.n_calib), "--method", m]
            subprocess.run(cmd, check=True)
    else:
        run_single_method(args.model, args.method, n_calib=args.n_calib)


if __name__ == "__main__":
    main()
