#!/usr/bin/env python3
"""Render clean 2-panel Wave 4 Fused 1.750-Bit CUDA Kernel vs NF4 & Eager Benchmark Chart."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BENCH_DIR = Path(__file__).resolve().parent


def main() -> None:
    d = json.loads((BENCH_DIR / "wave4_fused_cuda_kernel_receipt.json").read_text(encoding="utf-8"))
    e2e = d["full_7b_end_to_end"]
    micro = d["layer_microbenchmark"]

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2), dpi=160)
    fig.patch.set_facecolor("#ffffff")

    # Panel (a): Full-7B Real-Time Token Generation Speed (tok/s) on 8 GB RTX 5060
    ax = axes[0]
    cats = ["B=1 Decode\n(HF generate, 128 tok)", "B=4 Batched\n(Total tok/s, 256 tok)"]
    x = np.arange(len(cats))
    w = 0.25

    eager_vals = [e2e["gpnc_v2_eager_pytorch_b1"]["tokens_per_sec_per_seq"], 0.0]
    nf4_vals = [e2e["nf4_4bit_bnb_b1"]["tokens_per_sec_per_seq"], e2e["nf4_4bit_bnb_b4"]["tokens_per_sec_total"]]
    fused_vals = [e2e["gpnc_v2_fused_cuda_b1"]["tokens_per_sec_per_seq"], e2e["gpnc_v2_fused_cuda_b4"]["tokens_per_sec_total"]]

    b_e = ax.bar(x[0] - w, [eager_vals[0]], width=w, color="#95a5a6", edgecolor="black", linewidth=0.7, label="1.750b GPNC Eager PyTorch")
    b_n = ax.bar(x, nf4_vals, width=w, color="#2ecc71", edgecolor="black", linewidth=0.7, label="4-bit NF4 (bitsandbytes CUDA, 5.22 GiB)")
    b_f = ax.bar(x + w, fused_vals, width=w, color="#8e44ad", edgecolor="black", linewidth=0.7, label="1.750b GPNC Fused CUDA (OURS, 3.56 GiB)")

    ax.text(b_e[0].get_x() + w / 2, eager_vals[0] + 1.8, f"{eager_vals[0]:.2f}\ntok/s", ha="center", va="bottom", fontsize=8.0, color="#555555")
    for i, bar in enumerate(b_n):
        ax.text(bar.get_x() + w / 2, nf4_vals[i] + 1.8, f"{nf4_vals[i]:.1f}\ntok/s", ha="center", va="bottom", fontsize=8.2)
    tags = ["+31% vs NF4\n(17x vs eager)", "+44% vs NF4\n(1.67G less VRAM)"]
    for i, bar in enumerate(b_f):
        ax.text(
            bar.get_x() + w / 2,
            fused_vals[i] + 1.8,
            f"{fused_vals[i]:.1f} tok/s\n{tags[i]}",
            ha="center",
            va="bottom",
            fontsize=8.2,
            fontweight="bold",
            color="#5b2c6f",
        )

    ax.set_xticks(x)
    ax.set_xticklabels(cats, fontsize=9.0, fontweight="bold")
    ax.set_ylim(0, 115)
    ax.set_ylabel("Throughput (tokens / second, higher = better)", fontsize=9.5, fontweight="bold")
    ax.set_title("(a) Live Qwen2.5-Coder-7B Decode Speed on 8 GB RTX 5060\n(Zero-Dependency NVRTC Fused Kernel vs bitsandbytes 4-bit NF4)", fontsize=9.8, fontweight="bold")
    ax.legend(fontsize=7.9, loc="upper left")
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    # Panel (b): 7B Projection Latency (M=1, log scale) & Effective Weight Bandwidth
    ax = axes[1]
    layers = micro["layers"]
    lnames = ["k/v_proj\n(512x3584)\n0.38 MiB", "q/o_proj\n(3584x3584)\n2.68 MiB", "gate/up\n(18944x3584)\n14.16 MiB", "down_proj\n(3584x18944)\n14.16 MiB"]
    e_us = [r["batches"]["1"]["eager_us"] for r in layers]
    f_us = [r["batches"]["1"]["fused_us"] for r in layers]
    sp_x = [r["batches"]["1"]["speedup_x"] for r in layers]
    bw = [r["batches"]["1"]["effective_weight_bw_gbs"] for r in layers]

    lx = np.arange(len(layers))
    lw = 0.34
    be2 = ax.bar(lx - lw / 2, e_us, width=lw, color="#95a5a6", edgecolor="black", linewidth=0.7, label="Eager PyTorch unpack (us)")
    bf2 = ax.bar(lx + lw / 2, f_us, width=lw, color="#2980b9", edgecolor="black", linewidth=0.7, label="Fused 1.750b CUDA + FWHT (us)")
    ax.set_yscale("log")
    ax.set_ylim(10, 22000)

    for i in range(len(layers)):
        ax.text(be2[i].get_x() + lw / 2, e_us[i] * 1.15, f"{e_us[i]:,.0f} us", ha="center", va="bottom", fontsize=7.6, color="#444444")
        ax.text(
            bf2[i].get_x() + lw / 2,
            f_us[i] * 1.18,
            f"{f_us[i]:.1f} us\n({sp_x[i]:.0f}x)\n{bw[i]:.0f} GB/s",
            ha="center",
            va="bottom",
            fontsize=7.6,
            fontweight="bold",
            color="#1b4f72",
        )

    ax.text(
        0.5,
        0.95,
        f"196-layer 7B linear sum (M=1): {micro['est_196_layer_7b_m1_eager_ms']:.1f} ms -> {micro['est_196_layer_7b_m1_fused_ms']:.2f} ms ({micro['est_196_layer_7b_m1_speedup_x']:.1f}x faster!)\n"
        f"146x2048 WikiText-2 exact parity: fused PPL 13.8558 vs eager 13.8588 (delta -0.0030)",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=7.7,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#f4f6f7", edgecolor="#bdc3c7"),
    )

    ax.set_xticks(lx)
    ax.set_xticklabels(lnames, fontsize=8.2)
    ax.set_ylabel("Per-Projection Latency (us, log scale, lower = better)", fontsize=9.3, fontweight="bold")
    ax.set_title("(b) 7B Projection Latency & Effective GDDR7 Bandwidth (M=1)\n(Includes Both Input & Output 128-Point Block-FWHT Transforms)", fontsize=9.8, fontweight="bold")
    ax.legend(fontsize=7.8, loc="lower right")
    ax.grid(True, which="both", axis="y", linestyle="--", alpha=0.35)

    plt.tight_layout(pad=1.5)
    out_png = BENCH_DIR / "fused_cuda_kernel_chart.png"
    fig.savefig(out_png, dpi=160)
    plt.close(fig)
    print(f"Saved Wave 4 chart -> {out_png}")


if __name__ == "__main__":
    main()
