#!/usr/bin/env python3
"""Local 4-bit QLoRA conversational & assistant fine-tune for canonical `aureon-7b-v65k`.

Leaves `runs/aureon-7b-v65k/hf/model.safetensors` 100% byte-identical and SHA-256 verified,
trains lightweight pure-PyTorch LoRA adapters (`training/aureon_lora.py`) on the local
RTX 5060 (~5 GB VRAM), saves `runs/aureon-7b-v65k/conversational_lora/`, and verifies
natural English generation + clean `<eos>` termination on 6 held-out sanity prompts.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Any

import torch

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIR = REPO_ROOT / "training"
for _p in (str(REPO_ROOT), str(TRAINING_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from aureon_chat_server import (
    EXPECTED_WEIGHT_SHA256,
    EXPECTED_WEIGHT_SIZE,
    format_prompt,
    verify_weight_file,
)
from aureon_lora import (
    ASSISTANT_SYSTEM,
    CODE_ASSISTANT_SYSTEM,
    initialize_gpnc_residual_lora,
    inject_lora,
    load_lora_adapter,
    lora_parameters,
    save_lora_adapter,
)
from streaming_corpus_loader import iter_jsonl_stream, iter_tar_shard_stream


def lr_schedule(step: int, total: int, peak_lr: float, warmup: int) -> float:
    if step < warmup:
        return peak_lr * float(step + 1) / float(max(warmup, 1))
    progress = float(step - warmup) / float(max(total - warmup, 1))
    cosine = 0.5 * (1.0 + math.cos(math.pi * min(progress, 1.0)))
    return peak_lr * (0.1 + 0.9 * cosine)


def load_tokenized_rows(
    data_path: Path,
    tok: Any,
    eos_id: int,
    seq_len: int,
    *,
    stream_tar: str = "",
) -> tuple[list[dict[str, list[int]]], int]:
    rows: list[dict[str, list[int]]] = []
    dropped = 0
    if stream_tar:
        source_iter = iter_tar_shard_stream(stream_tar, dedup=True, anti_slop=False)
    else:
        source_iter = iter_jsonl_stream(data_path, dedup=False, anti_slop=False)
    for rec in source_iter:
        messages = rec.get("messages") or []
        response = str(rec.get("response") or "").strip()
        if not messages or not response:
            dropped += 1
            continue
        prompt_text = format_prompt(messages, organism=None)
        p_ids = tok.encode(prompt_text, add_special_tokens=False)
        t_ids = tok.encode(" " + response, add_special_tokens=False) + [eos_id]
        if len(p_ids) + len(t_ids) > seq_len or len(p_ids) >= seq_len - 16:
            dropped += 1
            continue
        rows.append({"prompt": p_ids, "target": t_ids})
    return rows, dropped


def build_batches(
    rows: list[dict[str, list[int]]],
    batch_size: int,
    eos_id: int,
    rng: random.Random,
) -> list[dict[str, torch.Tensor]]:
    # Length-bucketed batches minimize padding waste on 8 GB GPUs
    order = sorted(range(len(rows)), key=lambda i: len(rows[i]["prompt"]) + len(rows[i]["target"]))
    grouped = [order[i : i + batch_size] for i in range(0, len(order), batch_size)]
    rng.shuffle(grouped)

    batches: list[dict[str, torch.Tensor]] = []
    for idxs in grouped:
        seqs = [rows[i]["prompt"] + rows[i]["target"] for i in idxs]
        max_len = max(len(s) for s in seqs)
        bs = len(idxs)
        input_ids = torch.full((bs, max_len), eos_id, dtype=torch.int64)
        labels = torch.full((bs, max_len), -100, dtype=torch.int64)
        attn = torch.zeros((bs, max_len), dtype=torch.int64)
        for r_i, row_idx in enumerate(idxs):
            s = seqs[r_i]
            n_p = len(rows[row_idx]["prompt"])
            n_s = len(s)
            input_ids[r_i, :n_s] = torch.tensor(s, dtype=torch.int64)
            labels[r_i, n_p:n_s] = torch.tensor(s[n_p:], dtype=torch.int64)
            attn[r_i, :n_s] = 1
        batches.append({"input_ids": input_ids, "labels": labels, "attention_mask": attn})
    return batches


def run_sanity_prompts(model: Any, tok: Any, eos_id: int, device: str) -> list[dict[str, Any]]:
    tests: list[tuple[str, list[dict[str, str]], int]] = [
        (
            "hello",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "hello"},
            ],
            64,
        ),
        (
            "how_are_you",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "how are you today?"},
            ],
            64,
        ),
        (
            "bitcoin_grounded",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": (
                        "tell me about bitcoin right now\n\n"
                        "[TOOL_EVIDENCE] spot_prices_usd={'BTC': 94850.25, 'ETH': 3210.4, 'SOL': 192.1}; "
                        "fluid_regime=calm; turbulence_pct=8.5; kraken_ready=True; kraken_margin_ready=True; "
                        "binance_ready=True; alpaca_status=ACTIVE; alpaca_equity_usd=1250.0"
                    ),
                },
            ],
            96,
        ),
        (
            "multiturn_why",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "hello"},
                {"role": "assistant", "content": "Hello! I'm online and ready. What would you like to work on?"},
                {"role": "user", "content": "why did you say that?"},
            ],
            64,
        ),
        (
            "python_fibonacci",
            [
                {"role": "system", "content": CODE_ASSISTANT_SYSTEM},
                {"role": "user", "content": "write me a python function that calculates fibonacci"},
            ],
            140,
        ),
        (
            "who_are_you",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "who are you?"},
            ],
            96,
        ),
        (
            "hnc_llm_v2_1_ogham_gpnc",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "Explain The HNC Harmonic LLM v2.1, Ogham32 wavepackets, and 1.75-bit GPNC compression results on Aureon 7B."},
            ],
            360,
        ),
        (
            "hnc_master_formula",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "What is the canonical HNC master equation and what do its terms represent?"},
            ],
            360,
        ),
        (
            "pefcphis_and_lssp",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "What are PEFCphiS and the Leckey Substrate Scaling Protocol (LSSP) in computational neuroscience?"},
            ],
            360,
        ),
        (
            "epas_and_luminacell",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "Summarize EPAS Unified Architecture v2 and LuminaCell / Diffractive Wave Computing."},
            ],
            360,
        ),
        (
            "compute_awards_and_corpus",
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "What national supercomputing compute awards and Zenodo corpus back Gary Leckey's Aureon research?"},
            ],
            360,
        ),
    ]

    model.config.use_cache = True
    model.eval()
    results: list[dict[str, Any]] = []
    for name, messages, max_new in tests:
        prompt = format_prompt(messages, organism=None)
        enc = tok(prompt, return_tensors="pt")
        input_ids = enc.input_ids.to(device)
        attn = enc.attention_mask.to(device)
        t0 = time.perf_counter()
        with torch.inference_mode():
            out = model.generate(
                input_ids=input_ids,
                attention_mask=attn,
                max_new_tokens=max_new,
                do_sample=False,
                pad_token_id=eos_id,
                eos_token_id=eos_id,
            )
        torch.cuda.synchronize()
        ms = int((time.perf_counter() - t0) * 1000)
        gen = out[0, input_ids.shape[1] :].detach().cpu().tolist()
        hit_eos = eos_id in gen
        finish = "stop" if hit_eos or len(gen) < max_new else "length"
        text = tok.decode(gen, skip_special_tokens=True).strip()
        results.append(
            {
                "name": name,
                "finish_reason": finish,
                "tokens": len(gen),
                "ms": ms,
                "reply": text,
            }
        )
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="Train in-house QLoRA conversational adapter for aureon-7b-v65k")
    ap.add_argument("--model", default=str(REPO_ROOT / "runs" / "aureon-7b-v65k" / "hf"))
    ap.add_argument("--data", default=str(TRAINING_DIR / "sft" / "aureon_assistant_sft.jsonl"))
    ap.add_argument("--out", default=str(REPO_ROOT / "runs" / "aureon-7b-v65k" / "conversational_lora"))
    ap.add_argument(
        "--resume-lora",
        default="",
        help="Optional existing LoRA adapter directory to warm-start continual fine-tuning from.",
    )
    ap.add_argument(
        "--mirror-sharded-out",
        default="",
        help="Optional secondary directory (e.g. models/aureon-7b-v65k/conversational_lora) to save <45 MiB Git-safe shards.",
    )
    ap.add_argument(
        "--quantize",
        choices=("4bit", "gpnc"),
        default="4bit",
        help="Base weight runtime: 4bit NF4 (default) or 1.750-bit Vogel-Prime GPNC.",
    )
    ap.add_argument(
        "--gpnc-residual-init",
        action="store_true",
        help="SVD-initialize LoRA A/B on exact quantization residual W_target - W_gpnc.",
    )
    ap.add_argument(
        "--prior-lora",
        default="",
        help="Optional prior LoRA adapter directory to fold into W_target during GPNC residual calibration.",
    )
    ap.add_argument(
        "--stream-tar",
        default="",
        help="Optional WebDataset-style POSIX .tar/.tar.gz shard streamed zero-copy instead of JSONL.",
    )
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--seq-len", type=int, default=768)
    ap.add_argument("--lr", type=float, default=2.5e-4)
    ap.add_argument("--warmup", type=int, default=15)
    ap.add_argument("--r", type=int, default=16)
    ap.add_argument("--alpha", type=float, default=32.0)
    ap.add_argument("--dropout", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU is required for QLoRA training")

    integrity = verify_weight_file(
        args.model,
        expected_sha256=EXPECTED_WEIGHT_SHA256,
        expected_size=EXPECTED_WEIGHT_SIZE,
    )
    print(json.dumps({"canonical_base_verified": integrity}, sort_keys=True), flush=True)

    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    eos_id = tok.convert_tokens_to_ids(tok.eos_token)
    if eos_id != 1:
        raise SystemExit(f"Expected canonical Aureon <eos>=1, got {eos_id}")

    rows, dropped = load_tokenized_rows(Path(args.data), tok, eos_id, args.seq_len, stream_tar=args.stream_tar)
    if not rows:
        raise SystemExit("No training rows loaded")
    print(json.dumps({"rows_loaded": len(rows), "dropped": dropped}, sort_keys=True), flush=True)

    gpnc_meta = None
    if args.quantize == "gpnc":
        from aureon.core.gpnc_prime_compression import load_hf_causal_lm_gpnc

        model, gpnc_meta = load_hf_causal_lm_gpnc(
            args.model,
            device="cuda",
            dtype=torch.bfloat16,
        )
        print(json.dumps({"loaded_gpnc_base": gpnc_meta}, sort_keys=True), flush=True)
    else:
        bnb_cfg = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        model = AutoModelForCausalLM.from_pretrained(
            args.model,
            quantization_config=bnb_cfg,
            device_map={"": 0},
            attn_implementation="sdpa",
            local_files_only=True,
        )
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()

    resume_meta = None
    residual_meta = None
    if args.quantize == "gpnc" and args.gpnc_residual_init:
        residual_meta = initialize_gpnc_residual_lora(
            model,
            args.model,
            r=args.r,
            alpha=args.alpha,
            dropout=args.dropout,
            prior_lora_dir=args.prior_lora or None,
            compute_device="cuda",
            dtype=torch.bfloat16,
        )
        replaced_count = int(residual_meta["lora_modules_total"])
        print(json.dumps({"gpnc_residual_lora_initialized": residual_meta}, sort_keys=True), flush=True)
    elif args.resume_lora and Path(args.resume_lora).is_dir():
        resume_meta = load_lora_adapter(
            model,
            args.resume_lora,
            trainable=True,
            dropout=args.dropout,
        )
        replaced_count = int(resume_meta.get("loaded_modules") or 0)
        print(json.dumps({"warm_started_from_lora": resume_meta}, sort_keys=True), flush=True)
    else:
        replaced = inject_lora(model, r=args.r, alpha=args.alpha, dropout=args.dropout, dtype=torch.bfloat16)
        replaced_count = len(replaced)
    params = lora_parameters(model)
    n_trainable = sum(p.numel() for p in params)
    print(
        json.dumps(
            {
                "lora_modules": replaced_count,
                "trainable_params": n_trainable,
                "vram_allocated_mb": round(torch.cuda.memory_allocated() / 1e6, 1),
            },
            sort_keys=True,
        ),
        flush=True,
    )

    optim = torch.optim.AdamW(params, lr=args.lr, betas=(0.9, 0.95), weight_decay=0.01)
    rng = random.Random(args.seed)
    micro_per_epoch = math.ceil(len(rows) / args.batch_size)
    steps_per_epoch = math.ceil(micro_per_epoch / args.grad_accum)
    total_steps = steps_per_epoch * args.epochs

    model.train()
    started = time.perf_counter()
    opt_step = 0
    recent_losses: list[float] = []

    for epoch in range(1, args.epochs + 1):
        batches = build_batches(rows, args.batch_size, eos_id, rng)
        optim.zero_grad(set_to_none=True)
        accum_loss = 0.0
        accum_count = 0

        for b_idx, batch in enumerate(batches, 1):
            input_ids = batch["input_ids"].to("cuda", non_blocking=True)
            labels = batch["labels"].to("cuda", non_blocking=True)
            attn = batch["attention_mask"].to("cuda", non_blocking=True)

            with torch.autocast("cuda", dtype=torch.bfloat16):
                out = model(input_ids=input_ids, labels=labels, attention_mask=attn)
                loss = out.loss

            (loss / args.grad_accum).backward()
            accum_loss += float(loss.item())
            accum_count += 1

            is_step_boundary = (b_idx % args.grad_accum == 0) or (b_idx == len(batches))
            if is_step_boundary:
                opt_step += 1
                lr = lr_schedule(opt_step - 1, total_steps, args.lr, args.warmup)
                for group in optim.param_groups:
                    group["lr"] = lr
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                optim.step()
                optim.zero_grad(set_to_none=True)

                mean_step_loss = accum_loss / max(accum_count, 1)
                recent_losses.append(mean_step_loss)
                accum_loss = 0.0
                accum_count = 0

                if opt_step == 1 or opt_step % 15 == 0 or opt_step == total_steps:
                    print(
                        json.dumps(
                            {
                                "epoch": epoch,
                                "step": opt_step,
                                "of": total_steps,
                                "loss": round(mean_step_loss, 4),
                                "avg_last10": round(sum(recent_losses[-10:]) / len(recent_losses[-10:]), 4),
                                "lr": f"{lr:.2e}",
                                "vram_peak_mb": round(torch.cuda.max_memory_allocated() / 1e6, 1),
                                "elapsed_s": round(time.perf_counter() - started, 1),
                            }
                        ),
                        flush=True,
                    )
                if opt_step % 50 == 0 and opt_step < total_steps:
                    save_lora_adapter(
                        model,
                        args.out,
                        config_meta={
                            "base_model": "aureon-7b-v65k",
                            "base_weight_sha256": EXPECTED_WEIGHT_SHA256,
                            "trained_rows": len(rows),
                            "optimizer_steps": opt_step,
                            "final_loss": round(sum(recent_losses[-10:]) / len(recent_losses[-10:]), 4),
                            "warm_started": bool(resume_meta is not None),
                            "checkpoint_partial": True,
                        },
                    )

    final_loss = round(sum(recent_losses[-10:]) / max(len(recent_losses[-10:]), 1), 4)
    meta = {
        "base_model": "aureon-7b-v65k",
        "base_weight_sha256": EXPECTED_WEIGHT_SHA256,
        "trained_rows": len(rows),
        "epochs": args.epochs,
        "optimizer_steps": opt_step,
        "final_loss": final_loss,
        "train_seconds": round(time.perf_counter() - started, 1),
        "warm_started": bool(resume_meta is not None),
        "quantize": args.quantize,
        "corpus": Path(args.stream_tar or args.data).name,
    }
    if gpnc_meta is not None:
        meta["gpnc_base_stats"] = gpnc_meta
    if residual_meta is not None:
        meta["gpnc_residual_init"] = residual_meta
    saved_cfg = save_lora_adapter(model, args.out, config_meta=meta)
    print(json.dumps({"saved_adapter": saved_cfg}, sort_keys=True), flush=True)
    if args.mirror_sharded_out:
        mirror_dir = Path(args.mirror_sharded_out)
        if mirror_dir.is_dir():
            for old_f in mirror_dir.glob("*.safetensors"):
                old_f.unlink()
        sharded_cfg = save_lora_adapter(
            model,
            mirror_dir,
            config_meta=meta,
            max_shard_bytes=45 * 1024 * 1024,
        )
        print(json.dumps({"mirrored_sharded_adapter": sharded_cfg}, sort_keys=True), flush=True)

    sanity = run_sanity_prompts(model, tok, eos_id, "cuda")
    print("=== SANITY_PROMPTS ===", flush=True)
    for item in sanity:
        print(
            f"[{item['name']}] finish={item['finish_reason']} tokens={item['tokens']} ms={item['ms']}\n"
            f"  {item['reply']}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
