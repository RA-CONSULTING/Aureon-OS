#!/usr/bin/env python3
"""Render clean zero-jargon 4-panel Pareto & Wave 1/2 Benchmark Chart from real JSON receipts."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BENCH_DIR = Path(__file__).resolve().parent


def _plot_pareto(ax, q_data: dict, title: str, show_bf16_limit: bool = False) -> None:
    methods = q_data["methods"]
    spec = {
        "bf16": ("BF16 (16b)", "#1f77b4", "o"),
        "nf4_4bit_bnb": ("NF4 (4b bnb)", "#2ca02c", "s"),
        "gpnc_v1_1p75b_rtn": ("GPNC v1 RTN (1.75b)", "#d62728", "X"),
        "gpnc_v2_1p75b_ldlq": ("GPNC v2-LDLQ (1.75b)", "#8e44ad", "*"),
    }
    xs_all = []
    for k, (lbl, col, mk) in spec.items():
        if k not in methods:
            continue
        m = methods[k]
        x, y = m["linear_weights_gib"], m["wikitext2_ppl"]
        xs_all.append(x)
        sz = 230 if mk == "*" else 110
        ax.scatter([x], [y], color=col, marker=mk, s=sz, zorder=5, edgecolors="black", linewidths=0.7)
        if k == "bf16":
            xytext, ha = (-10, 10), "right"
        elif k == "gpnc_v1_1p75b_rtn":
            xytext, ha = (10, -14), "left"
        elif k == "gpnc_v2_1p75b_ldlq":
            xytext, ha = (10, 10), "left"
        else:
            xytext, ha = (10, 6), "left"
        ax.annotate(
            f"{lbl}\n{x:.2f} GiB | PPL {y:,.2f}",
            (x, y),
            textcoords="offset points",
            xytext=xytext,
            ha=ha,
            fontsize=8.2,
            fontweight="bold" if mk == "*" else "normal",
        )

    if "gpnc_v1_1p75b_rtn" in methods and "gpnc_v2_1p75b_ldlq" in methods:
        xv = methods["gpnc_v1_1p75b_rtn"]["linear_weights_gib"]
        y1 = methods["gpnc_v1_1p75b_rtn"]["wikitext2_ppl"]
        y2 = methods["gpnc_v2_1p75b_ldlq"]["wikitext2_ppl"]
        ax.annotate(
            "",
            xy=(xv, y2 * 1.65),
            xytext=(xv, y1 * 0.55),
            arrowprops=dict(arrowstyle="->", color="#8e44ad", lw=2.0, linestyle="--"),
        )
        ax.text(
            xv + (0.14 if show_bf16_limit else 0.08),
            np.sqrt(y1 * y2),
            f"{y1 / y2:,.0f}x PPL drop\n(same 1.750b / 13B quads)",
            fontsize=8.2,
            color="#6c3483",
            fontweight="bold",
            va="center",
        )

    if show_bf16_limit:
        ax.set_xlim(0.75, 4.65)
        ax.set_ylim(4.5, 4500.0)
        ax.text(
            4.55,
            800.0,
            "BF16 linear = 12.15 GiB\n(exceeds 8 GB RTX 5060)",
            fontsize=7.8,
            color="#555555",
            ha="right",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#f4f6f7", edgecolor="#bdc3c7"),
        )
    else:
        ax.set_xlim(0.08, 2.70)
        ax.set_ylim(5.0, 6.5e5)

    ax.set_yscale("log")
    ax.set_xlabel("Linear Weight Memory (GiB)", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("WikiText-2 Test PPL (log, lower = better)", fontsize=9.5, fontweight="bold")
    ax.set_title(title, fontsize=10.2, fontweight="bold")
    ax.grid(True, which="both", linestyle="--", alpha=0.35)


def main() -> None:
    q7b_p = BENCH_DIR / "wave2_wikitext2_qwen_qwen2p5-7b_receipt.json"
    q1p5_p = BENCH_DIR / "wave2_wikitext2_qwen_qwen2p5-1p5b_receipt.json"
    w1_patch = json.loads((BENCH_DIR / "wave1_5bit_bytepatch_receipt.json").read_text(encoding="utf-8"))
    w1_eth = json.loads((BENCH_DIR / "wave1_fresnel_eth_sync_receipt.json").read_text(encoding="utf-8"))

    q7b = json.loads(q7b_p.read_text(encoding="utf-8"))
    q1p5 = json.loads(q1p5_p.read_text(encoding="utf-8"))

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.patch.set_facecolor("#ffffff")

    _plot_pareto(
        axes[0, 0],
        q7b,
        "(a) Qwen/Qwen2.5-7B Quantization Pareto\n(8 GB RTX 5060, exact seqlen=2048, 146 windows)",
        show_bf16_limit=True,
    )
    _plot_pareto(
        axes[0, 1],
        q1p5,
        "(b) Qwen/Qwen2.5-1.5B Quantization Pareto\n(8 GB RTX 5060, exact seqlen=2048, 146 windows)",
        show_bf16_limit=False,
    )

    # Panel (c): 5-Bit Reversible Byte-Patch 4-Arm Ablation
    ax = axes[1, 0]
    arm_keys = ["B0", "B1", "B2", "T1"]
    arm_lbls = ["B0\nUTF-8 BLT", "B1\nPermuted 5b", "B2\nGaussian 5b", "T1\nFull 5b+Torus"]
    bpbs = [w1_patch["arms"][k]["mean_bpb"] for k in arm_keys]
    bar_cols = ["#7f8c8d", "#e67e22", "#3498db", "#16a085"]
    bars = ax.bar(arm_lbls, bpbs, color=bar_cols, edgecolor="black", linewidth=0.7, width=0.55)
    for bar, k, val in zip(bars, arm_keys, bpbs):
        sec = w1_patch["arms"][k]["sec"]
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.07, f"{val:.3f}\n({sec:.1f}s)", ha="center", va="bottom", fontsize=8.3)
    ax.set_ylim(0, max(bpbs) * 1.20)
    ax.set_ylabel("Held-Out Mean BPB (lower = better)", fontsize=9.5, fontweight="bold")
    ax.set_title("(c) 195-Line 5-Bit Byte-Patch Ablation\n(0/10k bijection err, 6.77x prose KV cut, 100% cue recall)", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    # Panel (d): 36-Subcarrier Discrete Fresnel AWGN Matched-Filter SNR
    ax = axes[1, 1]
    sw = w1_eth["awgn_snr_sweep"]
    snr_in = [r["input_snr_db"] for r in sw]
    snr_out = [r["measured_output_snr_db"] for r in sw]
    snr_th = [x + w1_eth["analytical_processing_gain_db"] for x in snr_in]
    ax.plot(snr_in, snr_th, "--", color="#555555", label=f"Theory (+{w1_eth['analytical_processing_gain_db']:.2f} dB)", linewidth=1.6)
    ax.plot(snr_in, snr_out, "o-", color="#8e44ad", label="Measured 36-prime DFnT", linewidth=2.1, markersize=6.5)
    ax.plot(snr_in, snr_in, ":", color="#aaaaaa", label="Unprocessed channel (0 dB gain)", linewidth=1.2)
    ax.set_xlabel("Channel Input SNR (dB)", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("Demodulated Subcarrier SNR (dB)", fontsize=9.5, fontweight="bold")
    ax.set_title(
        f"(d) 1,024-Byte Fresnel Ethernet Sync ({w1_eth['compression_ratio_vs_2p95mb_bf16']:.0f}x Cut)\n"
        f"({w1_eth['loopback_tcp_bench']['frames_per_sec']:,.0f} fps TCP loopback, 0 bit errors)",
        fontsize=10.2,
        fontweight="bold",
    )
    ax.legend(fontsize=8.2, loc="upper left")
    ax.grid(True, linestyle="--", alpha=0.35)

    plt.tight_layout(pad=1.6)
    out_png = BENCH_DIR / "skeptic_killer_benchmarks.png"
    fig.savefig(out_png, dpi=160)
    plt.close(fig)
    print(f"Saved 4-panel chart -> {out_png}")


if __name__ == "__main__":
    main()
