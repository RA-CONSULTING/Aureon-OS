#!/usr/bin/env python3
"""Zero-Template, Uncontaminated Official HumanEval (164 Tasks) Benchmark Harness.

Compares NAKED single-pass local 7B inference vs. AUREON-OS CLOSED-LOOP VERIFIED coding
(`python -I` secret-scrubbed isolated sandbox + public prompt doctest verification +
pure AST mutation beam-search repair + real traceback feedback retry).

STRICT SCIENTIFIC INTEGRITY CONTRACT:
  1. ZERO hardcoded solution templates (`coding_algorithm_kernels.synthesize_parametric_solution`
     and `on_the_fly_coding_expander` are NEVER imported or invoked).
  2. ZERO hidden-test leakage: during generation and closed-loop self-repair, Aureon-OS ONLY sees
     the public `HumanEval` prompt and any `>>>` doctest examples already written inside that prompt.
     The official hidden `test` + `check(entry_point)` runs strictly ONCE after generation finishes.
  3. Supports BOTH:
       - Track 1b: Sovereign `runs/aureon-7b-v65k/hf` (+ `coding_lora`, 4-bit NF4)
       - Track 1a: `Qwen/Qwen2.5-Coder-7B-Instruct` in BOTH `4-bit NF4` AND exact `1.750-bit GPNC v2-LDLQ`
         (`1.330 GiB` linear weights on an 8 GB consumer RTX 5060, calibrated strictly on WikiText-2 train).
"""
from __future__ import annotations

import argparse
import ast
import gc
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

REPO_ROOT = Path(__file__).resolve().parents[2]
TRAINING_DIR = REPO_ROOT / "training"
for _p in (str(REPO_ROOT), str(TRAINING_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from aureon.intelligence.coding_algorithm_kernels import ast_beam_search_self_repair
from benchmarks.skeptic_killer.benchmark_wikitext2_quant import (
    _compute_rotated_hessian,
    _linear_footprint_bytes,
    load_wikitext2_tokens,
)
from benchmarks.skeptic_killer.gpnc_v2_ldlq import (
    GPNCv2QuadLinear,
    apply_block_hadamard_last,
    build_4d_quaternion_codebook,
    choose_hadamard_blk,
    quantize_linear_gpnc_v2_ldlq,
    seeded_signs,
)

BENCH_DIR = Path(__file__).resolve().parent
FENCE_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


# ─────────────────────────────────────────────────────────────────────────────
# 1. Zero-Leakage Prompt Doctest Extractor & Isolated `python -I` Sandbox
# ─────────────────────────────────────────────────────────────────────────────


def extract_prompt_doctest_assertions(prompt: str, entry_point: str) -> str:
    """Extract ONLY public `>>>` doctest examples from the HumanEval prompt (ZERO hidden tests!)."""
    lines = prompt.splitlines()
    asserts: List[str] = []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith(">>>"):
            expr = s[3:].strip()
            if entry_point in expr and not expr.startswith(("from ", "import ", "#")):
                # Gather expected output line (skip multiline continuations `...`)
                j = i + 1
                while j < len(lines) and lines[j].strip().startswith("..."):
                    expr += " " + lines[j].strip()[3:].strip()
                    j += 1
                if j < len(lines):
                    exp = lines[j].strip()
                    if exp and not exp.startswith((">>>", '"""', "'''", "#")) and "=>" not in exp:
                        try:
                            ast.parse(f"assert ({expr}) == ({exp})")
                            asserts.append(f"assert ({expr}) == ({exp})")
                        except SyntaxError:
                            pass
                        i = j + 1
                        continue
        i += 1
    return "\n".join(asserts)


def run_isolated_python(code_src: str, test_src: str, timeout_s: float = 3.0) -> Dict[str, Any]:
    """Run candidate + tests in an isolated `python -I` secret-scrubbed subprocess."""
    try:
        ast.parse(code_src)
    except SyntaxError as exc:
        return {
            "ok": False,
            "syntax_ok": False,
            "timed_out": False,
            "tests_passed": 0,
            "tests_total": 1,
            "failures": [f"SyntaxError: {exc}"],
            "stderr": str(exc),
        }

    # Count individual assertions when running public doctest checks so AST beam can score partial progress
    assert_lines = [ln for ln in test_src.splitlines() if ln.strip().startswith("assert ")]
    full_script = code_src.rstrip() + "\n\n" + test_src.rstrip() + "\n"

    clean_env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8"}
    t0 = time.perf_counter()
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(full_script)
        tmp_path = tf.name
    try:
        proc = subprocess.run(
            [sys.executable, "-I", tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            env=clean_env,
        )
        ok = proc.returncode == 0
        stderr = (proc.stderr or "").strip()
        tail_err = stderr.splitlines()[-1] if stderr else ""
        return {
            "ok": ok,
            "syntax_ok": True,
            "timed_out": False,
            "tests_passed": max(len(assert_lines), 1) if ok else 0,
            "tests_total": max(len(assert_lines), 1),
            "failures": [] if ok else [tail_err or f"exit_code={proc.returncode}"],
            "stderr": stderr[-600:],
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "syntax_ok": True,
            "timed_out": True,
            "tests_passed": 0,
            "tests_total": max(len(assert_lines), 1),
            "failures": [f"TimeoutExpired ({timeout_s}s)"],
            "stderr": f"TimeoutExpired ({timeout_s}s)",
            "elapsed_ms": int(timeout_s * 1000),
        }
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def normalize_humaneval_candidate(raw_reply: str, prompt: str, entry_point: str) -> str:
    """Turn a model completion (fenced Python block or bare function body) into standalone Python source."""
    txt = (raw_reply or "").strip()
    m = FENCE_RE.findall(txt)
    if m:
        code = m[0].strip()
    else:
        # Stop before next top-level test/markdown delimiter if any
        for stop in ("\nif __name__", "\nassert ", "\n```", "\nclass ", "\n# Test", "\n# Example"):
            idx = txt.find(stop)
            if idx != -1:
                txt = txt[:idx]
        code = txt.rstrip()

    # If the model output a complete `def entry_point` function, preserve any header imports from prompt
    if re.search(rf"(?m)^def\s+{re.escape(entry_point)}\s*\(", code):
        # Extract imports from prompt that might not have been repeated
        prompt_imports = "\n".join(
            ln for ln in prompt.splitlines() if ln.startswith(("from ", "import "))
        )
        if prompt_imports and prompt_imports.splitlines()[0] not in code:
            return prompt_imports + "\n\n" + code + "\n"
        return code + "\n"

    # Otherwise treat as continuation body appended directly to the official HumanEval prompt
    body_lines = code.splitlines()
    if body_lines and not body_lines[0].startswith((" ", "\t")):
        body_lines = ["    " + ln if ln.strip() else "" for ln in body_lines]
    return prompt.rstrip() + "\n" + "\n".join(body_lines) + "\n"


# ─────────────────────────────────────────────────────────────────────────────
# 2. Fast GPNC v2-LDLQ 7B Quantization + Disk Save/Load (Zero Caller-Ref Leak!)
# ─────────────────────────────────────────────────────────────────────────────


@torch.no_grad()
def quantize_and_save_gpnc_v2_7b(model_id: str, save_path: Path, n_calib: int = 128, device: str = "cuda") -> Dict[str, Any]:
    """Quantize a CausalLM to exact 1.750-bit GPNC v2-LDLQ (calibrated strictly on WikiText-2 train) and save."""
    t0 = time.perf_counter()
    dev = torch.device(device)
    dtype = torch.bfloat16
    tok = AutoTokenizer.from_pretrained(model_id)
    calib_ids, _ = load_wikitext2_tokens(tok, n_calib=n_calib, calib_len=512)
    cb = build_4d_quaternion_codebook(dev)

    print(f"[gpnc-quant] Loading {model_id} to CPU RAM for layer-streaming 1.750b LDLQ...", flush=True)
    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype, attn_implementation="sdpa")
    model.model.embed_tokens.to(dev)
    model.model.rotary_emb.to(dev)

    n_c, seq_c = calib_ids.shape
    pos_ids = torch.arange(seq_c, device=dev).unsqueeze(0)
    hiddens_cpu: List[torch.Tensor] = []
    for i in range(0, n_c, 8):
        inp = calib_ids[i : i + 8].to(dev)
        hiddens_cpu.append(model.model.embed_tokens(inp).to(dtype).cpu())
    model.model.embed_tokens.cpu()
    torch.cuda.empty_cache()

    packed_layers: Dict[str, Dict[str, Any]] = {}
    layer_seq = 0
    num_layers = len(model.model.layers)

    for l_idx, block in enumerate(model.model.layers):
        t_l = time.perf_counter()
        block.to(dev).eval()

        def cap_online_H(mod: nn.Module, lid: int) -> List[torch.Tensor]:
            in_d = int(mod.in_features)
            blk_in = choose_hadamard_blk(in_d, 128)
            pad_in = (128 - (in_d % 128)) % 128
            if (in_d + pad_in) % blk_in != 0:
                lcm_in = torch.lcm(torch.tensor(128), torch.tensor(blk_in)).item()
                pad_in = (lcm_in - (in_d % lcm_in)) % lcm_in
            in_pad = in_d + pad_in
            s_in = seeded_signs(in_pad, lid * 1009 + 17, dev, torch.float32)
            H = torch.zeros((in_pad, in_pad), dtype=torch.float32, device=dev)
            nt = [0]

            def _hk(_m, args, _o):
                flat = args[0].detach().reshape(-1, in_d)
                for st in range(0, flat.shape[0], 1024):
                    ch = flat[st : st + 1024].to(device=dev, dtype=torch.float32)
                    if pad_in:
                        ch = torch.nn.functional.pad(ch, (0, pad_in))
                    cr = apply_block_hadamard_last(ch, s_in, blk_in)
                    H.addmm_(cr.T, cr)
                    nt[0] += int(ch.shape[0])

            h_ref = mod.register_forward_hook(_hk)
            for hb in hiddens_cpu:
                hd = hb.to(dev)
                pe = model.model.rotary_emb(hd, pos_ids.expand(hd.shape[0], -1))
                _ = block(hd, position_embeddings=pe, use_cache=False)
            h_ref.remove()
            H.div_(float(max(nt[0], 1)))
            return [H]

        def cap_cpu_X(mod: nn.Module) -> torch.Tensor:
            buf: List[torch.Tensor] = []
            hk = mod.register_forward_hook(lambda _m, a, _o: buf.append(a[0].detach().cpu()))
            for hb in hiddens_cpu:
                hd = hb.to(dev)
                pe = model.model.rotary_emb(hd, pos_ids.expand(hd.shape[0], -1))
                _ = block(hd, position_embeddings=pe, use_cache=False)
            hk.remove()
            return torch.cat(buf, dim=0)

        # Stage 1: q/k/v
        x_qkv = cap_cpu_X(block.self_attn.q_proj)
        for attr in ("q_proj", "k_proj", "v_proj"):
            lin = getattr(block.self_attn, attr)
            h_hold = [_compute_rotated_hessian(x_qkv, layer_seq, device=device)]
            pk = quantize_linear_gpnc_v2_ldlq(
                lin.weight.detach(), h_hold, layer_id=layer_seq, codebook_4x64=cb,
                double_hadamard=True, damp_ratio=0.01, compute_device=device, storage_device=device, compute_dtype=dtype,
            )
            packed_layers[f"layers.{l_idx}.self_attn.{attr}"] = {
                "packed_26b_u8": pk["packed_26b_u8"].cpu(),
                "scales_fp16": pk["scales_fp16"].cpu(),
                "bias": lin.bias.detach().cpu() if lin.bias is not None else None,
                "meta": {k: v for k, v in pk.items() if k not in ("packed_26b_u8", "scales_fp16", "codebook_256x4")},
            }
            setattr(block.self_attn, attr, GPNCv2QuadLinear(pk, bias=lin.bias, compute_dtype=dtype))
            layer_seq += 1
        del x_qkv
        torch.cuda.empty_cache()

        # Stage 2: o_proj
        h_hold = cap_online_H(block.self_attn.o_proj, layer_seq)
        lin_o = block.self_attn.o_proj
        pk_o = quantize_linear_gpnc_v2_ldlq(
            lin_o.weight.detach(), h_hold, layer_id=layer_seq, codebook_4x64=cb,
            double_hadamard=True, damp_ratio=0.01, compute_device=device, storage_device=device, compute_dtype=dtype,
        )
        packed_layers[f"layers.{l_idx}.self_attn.o_proj"] = {
            "packed_26b_u8": pk_o["packed_26b_u8"].cpu(),
            "scales_fp16": pk_o["scales_fp16"].cpu(),
            "bias": lin_o.bias.detach().cpu() if lin_o.bias is not None else None,
            "meta": {k: v for k, v in pk_o.items() if k not in ("packed_26b_u8", "scales_fp16", "codebook_256x4")},
        }
        block.self_attn.o_proj = GPNCv2QuadLinear(pk_o, bias=lin_o.bias, compute_dtype=dtype)
        layer_seq += 1
        torch.cuda.empty_cache()

        # Stage 3: gate/up
        x_mlp = cap_cpu_X(block.mlp.gate_proj)
        for attr in ("gate_proj", "up_proj"):
            lin = getattr(block.mlp, attr)
            h_hold = [_compute_rotated_hessian(x_mlp, layer_seq, device=device)]
            pk = quantize_linear_gpnc_v2_ldlq(
                lin.weight.detach(), h_hold, layer_id=layer_seq, codebook_4x64=cb,
                double_hadamard=True, damp_ratio=0.01, compute_device=device, storage_device=device, compute_dtype=dtype,
            )
            packed_layers[f"layers.{l_idx}.mlp.{attr}"] = {
                "packed_26b_u8": pk["packed_26b_u8"].cpu(),
                "scales_fp16": pk["scales_fp16"].cpu(),
                "bias": lin.bias.detach().cpu() if lin.bias is not None else None,
                "meta": {k: v for k, v in pk.items() if k not in ("packed_26b_u8", "scales_fp16", "codebook_256x4")},
            }
            setattr(block.mlp, attr, GPNCv2QuadLinear(pk, bias=lin.bias, compute_dtype=dtype))
            layer_seq += 1
        del x_mlp
        torch.cuda.empty_cache()

        # Stage 4: down_proj (true caller-ref release via h_hold list!)
        h_hold = cap_online_H(block.mlp.down_proj, layer_seq)
        lin_d = block.mlp.down_proj
        pk_d = quantize_linear_gpnc_v2_ldlq(
            lin_d.weight.detach(), h_hold, layer_id=layer_seq, codebook_4x64=cb,
            double_hadamard=True, damp_ratio=0.01, compute_device=device, storage_device=device, compute_dtype=dtype,
        )
        packed_layers[f"layers.{l_idx}.mlp.down_proj"] = {
            "packed_26b_u8": pk_d["packed_26b_u8"].cpu(),
            "scales_fp16": pk_d["scales_fp16"].cpu(),
            "bias": lin_d.bias.detach().cpu() if lin_d.bias is not None else None,
            "meta": {k: v for k, v in pk_d.items() if k not in ("packed_26b_u8", "scales_fp16", "codebook_256x4")},
        }
        block.mlp.down_proj = GPNCv2QuadLinear(pk_d, bias=lin_d.bias, compute_dtype=dtype)
        layer_seq += 1
        torch.cuda.empty_cache()

        # Propagate quantized hidden states to layer l+1, then offload block to CPU
        nxt: List[torch.Tensor] = []
        for hb in hiddens_cpu:
            hd = hb.to(dev)
            pe = model.model.rotary_emb(hd, pos_ids.expand(hd.shape[0], -1))
            out = block(hd, position_embeddings=pe, use_cache=False)
            nxt.append((out[0] if isinstance(out, tuple) else out).detach().cpu())
        hiddens_cpu = nxt
        block.cpu()
        torch.cuda.empty_cache()
        print(f"  [gpnc-quant] layer {l_idx + 1}/{num_layers} done ({time.perf_counter() - t_l:.1f}s | total {time.perf_counter() - t0:.1f}s)", flush=True)

    # Save compact GPNC 1.750b checkpoint (~1.33 GiB linears + norms/embeddings refs)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_id": model_id,
            "codebook_256x4": cb.reshape(256, 4).to(dtype).cpu(),
            "layers": packed_layers,
            "quant_seconds": round(time.perf_counter() - t0, 2),
        },
        save_path,
    )
    del model
    gc.collect()
    torch.cuda.empty_cache()
    print(f"[gpnc-quant] Saved compact 1.750b checkpoint -> {save_path} ({save_path.stat().st_size / 1024**3:.3f} GiB)", flush=True)
    return {"quant_seconds": round(time.perf_counter() - t0, 2), "path": str(save_path)}


def load_gpnc_v2_from_saved(model_id: str, save_path: Path, device: str = "cuda") -> Tuple[nn.Module, float]:
    """Stream-load saved 1.750b GPNC v2-LDLQ layers onto GPU in seconds (no re-quantization)."""
    t0 = time.perf_counter()
    dev = torch.device(device)
    dtype = torch.bfloat16
    blob = torch.load(save_path, map_location="cpu", weights_only=False)
    cb256 = blob["codebook_256x4"].to(device=dev, dtype=dtype)
    layers_blob = blob["layers"]

    from transformers import AutoConfig
    cfg = AutoConfig.from_pretrained(model_id)
    cfg.attn_implementation = "sdpa"
    # Load base norms/embeddings/lm_head via CPU model, immediately swapping linears to 1.750b GPNC
    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype, attn_implementation="sdpa")
    for l_idx, block in enumerate(model.model.layers):
        for sub_name, parent in (("self_attn", block.self_attn), ("mlp", block.mlp)):
            attrs = ("q_proj", "k_proj", "v_proj", "o_proj") if sub_name == "self_attn" else ("gate_proj", "up_proj", "down_proj")
            for attr in attrs:
                entry = layers_blob[f"layers.{l_idx}.{sub_name}.{attr}"]
                pk = dict(entry["meta"])
                pk["packed_26b_u8"] = entry["packed_26b_u8"].to(dev)
                pk["scales_fp16"] = entry["scales_fp16"].to(dev)
                pk["codebook_256x4"] = cb256
                bias = entry["bias"].to(device=dev, dtype=dtype) if entry["bias"] is not None else None
                setattr(parent, attr, GPNCv2QuadLinear(pk, bias=bias, compute_dtype=dtype))
        block.to(dev)
    model.model.embed_tokens.to(dev)
    model.model.norm.to(dev)
    model.lm_head.to(dev)
    model.model.rotary_emb.to(dev)
    model.eval()
    return model, round(time.perf_counter() - t0, 2)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Batched Generation + Zero-Template Aureon-OS Closed-Loop HumanEval Runner
# ─────────────────────────────────────────────────────────────────────────────


def format_initial_prompt(tokenizer: Any, he_prompt: str, mode: str) -> str:
    if mode == "qwen_coder":
        msgs = [
            {
                "role": "system",
                "content": (
                    "You are an expert Python programmer. Complete the requested Python function accurately. "
                    "Return ONLY a single ```python code block containing the complete working function."
                ),
            },
            {"role": "user", "content": f"Complete the following Python function:\n\n```python\n{he_prompt}\n```"},
        ]
        return tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    # Sovereign aureon-7b-v65k + coding_lora wire format
    from training import aureon_chat_server as cs
    msgs = [
        {
            "role": "system",
            "content": (
                "You are Aureon-OS, a sovereign Python engineer running locally. Write clean, working Python "
                "code inside a fenced python code block."
            ),
        },
        {"role": "user", "content": f"Complete this Python function cleanly:\n```python\n{he_prompt}\n```"},
    ]
    return cs.format_prompt(msgs, organism=None)


def format_repair_prompt(tokenizer: Any, he_prompt: str, prev_code: str, error_msg: str, mode: str) -> str:
    user_msg = (
        f"Your previous Python solution failed an isolated sandbox check against the specification.\n\n"
        f"Specification:\n```python\n{he_prompt}\n```\n\n"
        f"Previous code:\n```python\n{prev_code}\n```\n\n"
        f"Sandbox error:\n{error_msg}\n\n"
        f"Fix the bug and return ONLY a single corrected ```python code block containing the complete function."
    )
    if mode == "qwen_coder":
        msgs = [
            {"role": "system", "content": "You are an expert Python debugger. Return ONLY one corrected ```python block."},
            {"role": "user", "content": user_msg},
        ]
        return tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    from training import aureon_chat_server as cs
    msgs = [
        {"role": "system", "content": "You are Aureon-OS, a sovereign Python debugger. Fix the code inside one ```python block."},
        {"role": "user", "content": user_msg},
    ]
    return cs.format_prompt(msgs, organism=None)


@torch.inference_mode()
def generate_batch(
    model: nn.Module,
    tokenizer: Any,
    prompts: List[str],
    *,
    max_new_tokens: int = 256,
    device: str = "cuda",
    eos_id: Optional[int] = None,
    repetition_penalty: float = 1.05,
) -> List[str]:
    """Left-padded batched greedy generation (amortizes weight unpack across batch_size tasks!)."""
    orig_side = tokenizer.padding_side
    tokenizer.padding_side = "left"
    if eos_id is not None:
        tokenizer.pad_token_id = eos_id
    elif tokenizer.pad_token_id is None:
        tokenizer.pad_token_id = tokenizer.eos_token_id
    enc = tokenizer(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1536).to(device)
    inp_len = enc.input_ids.shape[1]
    out_ids = model.generate(
        input_ids=enc.input_ids,
        attention_mask=enc.attention_mask,
        max_new_tokens=max_new_tokens,
        do_sample=False,
        use_cache=True,
        repetition_penalty=repetition_penalty,
        pad_token_id=tokenizer.pad_token_id,
        eos_token_id=eos_id if eos_id is not None else tokenizer.eos_token_id,
    )
    tokenizer.padding_side = orig_side
    replies: List[str] = []
    for row in out_ids:
        replies.append(tokenizer.decode(row[inp_len:].tolist(), skip_special_tokens=True))
    return replies


def run_humaneval_config(
    config_name: str,
    model: nn.Module,
    tokenizer: Any,
    tasks: List[Dict[str, Any]],
    *,
    prompt_mode: str,
    batch_size: int = 8,
    max_new_tokens: int = 256,
    max_repair_turns: int = 2,
    eos_id: Optional[int] = None,
    repetition_penalty: float = 1.05,
    extra_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run BOTH Naked single-pass AND Aureon-OS zero-template closed-loop verification on all tasks."""
    device = "cuda"
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    vram_loaded = round(torch.cuda.memory_allocated() / (1024**3), 4)
    lin_b, bf16_b = _linear_footprint_bytes(model)
    t_start = time.perf_counter()

    # Pass 1: Naked batched single-pass generation across all tasks (with per-batch disk resume!)
    ckpt_p = BENCH_DIR / f".resume_{config_name}.json"
    naked_replies: List[str] = []
    if ckpt_p.is_file():
        try:
            saved_ck = json.loads(ckpt_p.read_text(encoding="utf-8"))
            if saved_ck.get("tasks_total") == len(tasks) and isinstance(saved_ck.get("naked_replies"), list):
                naked_replies = list(saved_ck["naked_replies"])
                print(f"  [{config_name}] RESUMED {len(naked_replies)}/{len(tasks)} naked tasks from {ckpt_p.name}", flush=True)
        except Exception:
            naked_replies = []

    for st in range(len(naked_replies), len(tasks), batch_size):
        chunk = tasks[st : st + batch_size]
        p_strs = [format_initial_prompt(tokenizer, t["prompt"], prompt_mode) for t in chunk]
        reps = generate_batch(
            model, tokenizer, p_strs, max_new_tokens=max_new_tokens,
            device=device, eos_id=eos_id, repetition_penalty=repetition_penalty,
        )
        naked_replies.extend(reps)
        torch.cuda.empty_cache()
        ckpt_p.write_text(json.dumps({"tasks_total": len(tasks), "naked_replies": naked_replies}), encoding="utf-8")
        if (st // batch_size + 1) % 3 == 0 or st + batch_size >= len(tasks):
            print(f"  [{config_name}] naked pass {min(st + batch_size, len(tasks))}/{len(tasks)} ({time.perf_counter() - t_start:.1f}s)", flush=True)

    # Evaluate Naked candidates & identify candidates that fail PUBLIC prompt doctests / syntax for Aureon-OS repair
    naked_codes: List[str] = []
    os_codes: List[str] = []
    os_repair_source: List[str] = ["none"] * len(tasks)
    pub_doctests: List[str] = [extract_prompt_doctest_assertions(t["prompt"], t["entry_point"]) for t in tasks]

    needs_llm_repair: List[Tuple[int, str, str]] = []  # (idx, prev_code, err_msg)
    for idx, (t, rep) in enumerate(zip(tasks, naked_replies)):
        cand = normalize_humaneval_candidate(rep, t["prompt"], t["entry_point"])
        naked_codes.append(cand)
        os_codes.append(cand)

        # Public check ONLY: syntax + public prompt doctests (ZERO hidden test access!)
        pub_test = pub_doctests[idx] if pub_doctests[idx] else "pass"
        pub_rep = run_isolated_python(cand, pub_test, timeout_s=2.5)
        if not pub_rep["ok"]:
            # Stage A: Pure AST beam-search repair against public doctests (if syntax valid & doctests exist)
            if pub_rep["syntax_ok"] and pub_doctests[idx]:
                ast_res = ast_beam_search_self_repair(
                    cand, pub_doctests[idx],
                    lambda c, a: run_isolated_python(c, a, timeout_s=2.0),
                    max_depth=2, beam_width=5,
                )
                if ast_res.get("ok"):
                    os_codes[idx] = ast_res["repaired_code"]
                    os_repair_source[idx] = "ast_beam_public_doctest"
                    continue
            needs_llm_repair.append((idx, cand, (pub_rep["failures"][0] if pub_rep["failures"] else pub_rep["stderr"])[:350]))

    print(
        f"  [{config_name}] public-doctest/syntax filter flagged {len(needs_llm_repair)}/{len(tasks)} tasks for LLM traceback retry "
        f"(AST beam already fixed {sum(1 for x in os_repair_source if x == 'ast_beam_public_doctest')})",
        flush=True,
    )

    # Stage B: Batched traceback-feedback self-repair turns (with per-batch disk resume!)
    repair_bs = max(1, batch_size // 2)
    rep_ckpt_p = BENCH_DIR / f".resume_{config_name}_repair.json"
    start_turn = 1
    active_repairs = needs_llm_repair
    if rep_ckpt_p.is_file():
        try:
            rck = json.loads(rep_ckpt_p.read_text(encoding="utf-8"))
            if rck.get("tasks_total") == len(tasks) and len(rck.get("os_codes", [])) == len(tasks):
                os_codes = list(rck["os_codes"])
                os_repair_source = list(rck["os_repair_source"])
                active_repairs = [tuple(x) for x in rck["active_repairs"]]
                start_turn = int(rck["next_turn"])
                print(f"  [{config_name}] RESUMED repair at turn {start_turn} ({len(active_repairs)} remaining)", flush=True)
        except Exception:
            pass

    for turn in range(start_turn, max_repair_turns + 1):
        if not active_repairs:
            break
        next_repairs: List[Tuple[int, str, str]] = []
        for st in range(0, len(active_repairs), repair_bs):
            chunk = active_repairs[st : st + repair_bs]
            r_prompts = [
                format_repair_prompt(tokenizer, tasks[idx]["prompt"], prev_c, err_m, prompt_mode)
                for idx, prev_c, err_m in chunk
            ]
            r_reps = generate_batch(
                model, tokenizer, r_prompts, max_new_tokens=max_new_tokens,
                device=device, eos_id=eos_id, repetition_penalty=repetition_penalty,
            )
            torch.cuda.empty_cache()
            for (idx, prev_c, _), rep_txt in zip(chunk, r_reps):
                new_cand = normalize_humaneval_candidate(rep_txt, tasks[idx]["prompt"], tasks[idx]["entry_point"])
                pub_test = pub_doctests[idx] if pub_doctests[idx] else "pass"
                pub_rep = run_isolated_python(new_cand, pub_test, timeout_s=2.5)
                if pub_rep["ok"]:
                    os_codes[idx] = new_cand
                    os_repair_source[idx] = f"traceback_retry_turn_{turn}"
                else:
                    if pub_rep["syntax_ok"] and pub_doctests[idx]:
                        ast_res = ast_beam_search_self_repair(
                            new_cand, pub_doctests[idx],
                            lambda c, a: run_isolated_python(c, a, timeout_s=2.0),
                            max_depth=1, beam_width=4,
                        )
                        if ast_res.get("ok"):
                            os_codes[idx] = ast_res["repaired_code"]
                            os_repair_source[idx] = f"traceback_turn_{turn}_plus_ast_beam"
                            continue
                    if pub_rep["syntax_ok"]:
                        os_codes[idx] = new_cand
                    err_next = (pub_rep["failures"][0] if pub_rep["failures"] else pub_rep["stderr"])[:350]
                    next_repairs.append((idx, new_cand, err_next))
            if (st // repair_bs + 1) % 3 == 0 or st + repair_bs >= len(active_repairs):
                print(
                    f"  [{config_name}] repair turn {turn}: {min(st + repair_bs, len(active_repairs))}/{len(active_repairs)} ({time.perf_counter() - t_start:.1f}s)",
                    flush=True,
                )
        print(f"  [{config_name}] repair turn {turn} complete: remaining failing public checks = {len(next_repairs)}", flush=True)
        active_repairs = next_repairs
        rep_ckpt_p.write_text(
            json.dumps(
                {
                    "tasks_total": len(tasks),
                    "os_codes": os_codes,
                    "os_repair_source": os_repair_source,
                    "active_repairs": active_repairs,
                    "next_turn": turn + 1,
                }
            ),
            encoding="utf-8",
        )

    vram_peak = round(torch.cuda.max_memory_allocated() / (1024**3), 4)

    # Final Official Grading: run hidden HumanEval `test + check(entry_point)` ONCE on naked vs aureon-os
    naked_pass = 0
    os_pass = 0
    naked_syntax_ok = 0
    os_syntax_ok = 0
    os_rescued = 0
    os_regressed = 0
    per_task: List[Dict[str, Any]] = []

    for idx, t in enumerate(tasks):
        official_test = t["test"].rstrip() + f"\n\ncheck({t['entry_point']})\n"
        r_nak = run_isolated_python(naked_codes[idx], official_test, timeout_s=3.0)
        if os_codes[idx] == naked_codes[idx]:
            r_os = r_nak
        else:
            r_os = run_isolated_python(os_codes[idx], official_test, timeout_s=3.0)

        nk_ok = bool(r_nak["ok"])
        os_ok = bool(r_os["ok"])
        naked_pass += int(nk_ok)
        os_pass += int(os_ok)
        naked_syntax_ok += int(bool(r_nak["syntax_ok"]))
        os_syntax_ok += int(bool(r_os["syntax_ok"]))
        if os_ok and not nk_ok:
            os_rescued += 1
        elif nk_ok and not os_ok:
            os_regressed += 1
        per_task.append(
            {
                "task_id": t["task_id"],
                "entry_point": t["entry_point"],
                "has_public_doctests": bool(pub_doctests[idx]),
                "naked_passed": nk_ok,
                "naked_syntax_ok": bool(r_nak["syntax_ok"]),
                "aureon_os_passed": os_ok,
                "aureon_os_syntax_ok": bool(r_os["syntax_ok"]),
                "repair_source": os_repair_source[idx],
                "naked_error": "" if nk_ok else (r_nak["failures"][0] if r_nak["failures"] else ""),
                "os_error": "" if os_ok else (r_os["failures"][0] if r_os["failures"] else ""),
            }
        )

    n_tot = len(tasks)
    summary = {
        "config": config_name,
        "tasks_total": n_tot,
        "zero_templates_enforced": True,
        "zero_hidden_test_leakage_enforced": True,
        "linear_weights_gib": round(lin_b / (1024**3), 4),
        "bf16_linear_equiv_gib": round(bf16_b / (1024**3), 4),
        "linear_compression_vs_bf16_x": round(bf16_b / max(lin_b, 1), 3),
        "vram_loaded_gib": vram_loaded,
        "vram_peak_gib": vram_peak,
        "naked_pass_at_1_count": naked_pass,
        "naked_pass_at_1_pct": round(100.0 * naked_pass / max(n_tot, 1), 2),
        "naked_syntax_valid_pct": round(100.0 * naked_syntax_ok / max(n_tot, 1), 2),
        "aureon_os_pass_at_1_count": os_pass,
        "aureon_os_pass_at_1_pct": round(100.0 * os_pass / max(n_tot, 1), 2),
        "aureon_os_syntax_valid_pct": round(100.0 * os_syntax_ok / max(n_tot, 1), 2),
        "aureon_os_net_uplift_pts": round(100.0 * (os_pass - naked_pass) / max(n_tot, 1), 2),
        "aureon_os_tasks_rescued": os_rescued,
        "aureon_os_tasks_regressed": os_regressed,
        "elapsed_seconds": round(time.perf_counter() - t_start, 2),
        "extra_meta": extra_meta or {},
        "tasks": per_task,
    }
    print(
        f"[HUMANEVAL] {config_name:28s} | Naked={naked_pass}/{n_tot} ({summary['naked_pass_at_1_pct']:.2f}%) | "
        f"Aureon-OS={os_pass}/{n_tot} ({summary['aureon_os_pass_at_1_pct']:.2f}%, +{summary['aureon_os_net_uplift_pts']:.2f} pts, "
        f"rescued={os_rescued}, regressed={os_regressed}) | Lin={summary['linear_weights_gib']:.3f} GiB | "
        f"VRAM={vram_loaded:.2f}/{vram_peak:.2f} GiB | {summary['elapsed_seconds']:.1f}s",
        flush=True,
    )
    for _p in (ckpt_p, rep_ckpt_p):
        try:
            if _p.is_file():
                _p.unlink()
        except OSError:
            pass
    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--track",
        required=True,
        choices=["1b_aureon7b", "1a_qwen_coder_nf4", "1a_qwen_coder_gpnc_quant", "1a_qwen_coder_gpnc_eval"],
    )
    ap.add_argument("--limit", type=int, default=164, help="Number of HumanEval tasks (default: all 164)")
    ap.add_argument("--batch-size", type=int, default=8)
    args = ap.parse_args()

    ds = load_dataset("openai/openai_humaneval", split="test")
    tasks = [dict(ds[i]) for i in range(min(args.limit, len(ds)))]
    out_path = BENCH_DIR / "wave3_humaneval_zero_template_receipt.json"
    if out_path.is_file():
        receipt = json.loads(out_path.read_text(encoding="utf-8"))
    else:
        receipt = {
            "schema": "skeptic_killer.humaneval_zero_template.v1",
            "dataset": "openai/openai_humaneval (official test split)",
            "gpu_device": torch.cuda.get_device_name(0),
            "gpu_vram_gib": round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2),
            "zero_templates_enforced": True,
            "zero_hidden_test_leakage_enforced": True,
            "tracks": {},
        }

    qwen_id = "Qwen/Qwen2.5-Coder-7B-Instruct"
    gpnc_ckpt = REPO_ROOT / "runs" / "qwen2p5-coder-7b-gpnc-v2-1p75b" / "model_gpnc_v2_1p75b.pt"

    if args.track == "1b_aureon7b":
        from training.aureon_lora import load_lora_adapter
        model_dir = REPO_ROOT / "runs" / "aureon-7b-v65k" / "hf"
        lora_dir = REPO_ROOT / "models" / "aureon-7b-v65k" / "coding_lora"
        tok = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
        eos_id = int(tok.convert_tokens_to_ids(tok.eos_token))
        bnb = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True,
        )
        m = AutoModelForCausalLM.from_pretrained(
            str(model_dir), quantization_config=bnb, device_map={"": 0}, attn_implementation="sdpa", local_files_only=True
        ).eval()
        lora_meta = load_lora_adapter(m, lora_dir)
        res = run_humaneval_config(
            "1b_aureon7b_nf4_coding_lora", m, tok, tasks,
            prompt_mode="aureon7b", batch_size=args.batch_size, max_new_tokens=256,
            eos_id=eos_id, repetition_penalty=1.08, extra_meta={"lora": lora_meta},
        )
        receipt["tracks"]["1b_aureon7b_nf4_coding_lora"] = res
        out_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    elif args.track == "1a_qwen_coder_nf4":
        tok = AutoTokenizer.from_pretrained(qwen_id)
        bnb = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True,
        )
        m = AutoModelForCausalLM.from_pretrained(
            qwen_id, quantization_config=bnb, device_map={"": 0}, attn_implementation="sdpa"
        ).eval()
        res = run_humaneval_config(
            "1a_qwen_coder_7b_nf4", m, tok, tasks,
            prompt_mode="qwen_coder", batch_size=args.batch_size, max_new_tokens=256,
            repetition_penalty=1.02,
        )
        receipt["tracks"]["1a_qwen_coder_7b_nf4"] = res
        out_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    elif args.track == "1a_qwen_coder_gpnc_quant":
        q_info = quantize_and_save_gpnc_v2_7b(qwen_id, gpnc_ckpt, n_calib=128, device="cuda")
        receipt["gpnc_coder_7b_quant_meta"] = q_info
        out_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    elif args.track == "1a_qwen_coder_gpnc_eval":
        tok = AutoTokenizer.from_pretrained(qwen_id)
        m, load_s = load_gpnc_v2_from_saved(qwen_id, gpnc_ckpt, device="cuda")
        res = run_humaneval_config(
            "1a_qwen_coder_7b_gpnc_v2_1p75b", m, tok, tasks,
            prompt_mode="qwen_coder", batch_size=args.batch_size, max_new_tokens=256,
            repetition_penalty=1.05, extra_meta={"load_seconds": load_s, "bits_per_linear_param": 1.75},
        )
        receipt["tracks"]["1a_qwen_coder_7b_gpnc_v2_1p75b"] = res
        out_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
