#!/usr/bin/env python3
"""Render clean zero-jargon Pareto & Wave 1/2 Benchmark Chart from real JSON receipts."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BENCH_DIR = Path(__file__).resolve().parent


def main() -> None:
    q_files = sorted(BENCH_DIR.glob("wave2_wikitext2_*_receipt.json"))
    if not q_files:
        raise FileNotFoundError("No wave2_wikitext2_*_receipt.json found")
    q_data = json.loads(q_files[0].read_text(encoding="utf-8"))
    w1_patch = json.loads((BENCH_DIR / "wave1_5bit_bytepatch_receipt.json").read_text(encoding="utf-8"))
    w1_eth = json.loads((BENCH_DIR / "wave1_fresnel_eth_sync_receipt.json").read_text(encoding="utf-8"))

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    fig.patch.set_facecolor("#ffffff")

    # Panel A: Memory vs WikiText-2 Perplexity Pareto (Wave 2)
    ax = axes[0]
    methods = q_data["methods"]
    label_map = {
        "bf16": ("BF16 (16b)", "#1f77b4", "o"),
        "nf4_4bit_bnb": ("NF4 (4b bnb)", "#2ca02c", "s"),
        "gpnc_v1_1p75b_rtn": ("GPNC v1 RTN (1.75b)", "#d62728", "X"),
        "gpnc_v2_1p75b_ldlq": ("GPNC v2-LDLQ (1.75b)", "#9467bd", "*"),
    }
    xs, ys, names, cols, mks = [], [], [], [], []
    for k, (lbl, col, mk) in label_map.items():
        if k not in methods:
            continue
        m = methods[k]
        xs.append(m["linear_weights_gib"])
        ys.append(m["wikitext2_ppl"])
        names.append(lbl)
        cols.append(col)
        mks.append(mk)

    for x, y, lbl, col, mk in zip(xs, ys, names, cols, mks):
        sz = 220 if mk == "*" else 105
        ax.scatter([x], [y], color=col, marker=mk, s=sz, zorder=5, edgecolors="black", linewidths=0.7)
        if x > 2.0:
            xytext, ha = (-10, 12), "right"
        elif y > 100:
            xytext, ha = (10, -14), "left"
        elif mk == "*":
            xytext, ha = (10, 8), "left"
        else:
            xytext, ha = (10, 6), "left"
        ax.annotate(
            f"{lbl}\n{x:.2f} GiB | PPL {y:,.2f}",
            (x, y),
            textcoords="offset points",
            xytext=xytext,
            ha=ha,
            fontsize=8.0,
            fontweight="bold" if mk == "*" else "normal",
        )
    if "gpnc_v1_1p75b_rtn" in methods and "gpnc_v2_1p75b_ldlq" in methods:
        xv = methods["gpnc_v1_1p75b_rtn"]["linear_weights_gib"]
        y1 = methods["gpnc_v1_1p75b_rtn"]["wikitext2_ppl"]
        y2 = methods["gpnc_v2_1p75b_ldlq"]["wikitext2_ppl"]
        ax.annotate(
            "",
            xy=(xv, y2 * 1.9),
            xytext=(xv, y1 * 0.45),
            arrowprops=dict(arrowstyle="->", color="#9467bd", lw=2.0, linestyle="--"),
        )
        ax.text(
            xv + 0.08,
            np.sqrt(y1 * y2),
            f"{y1 / y2:,.0f}x PPL drop\n(same 1.750b / 13B quads)",
            fontsize=8.0,
            color="#6c3483",
            fontweight="bold",
            va="center",
        )
    ax.set_xlim(0.08, 2.68)
    ax.set_ylim(5.0, 6e5)
    ax.set_yscale("log")
    ax.set_xlabel("Linear Weight Memory (GiB)", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("WikiText-2 Test PPL (log, lower = better)", fontsize=9.5, fontweight="bold")
    ax.set_title(f"(a) {q_data['model_id']} Quantization Pareto\n(RTX 5060, exact seqlen=2048)", fontsize=10, fontweight="bold")
    ax.grid(True, which="both", linestyle="--", alpha=0.35)

    # Panel B: 5-Bit Reversible Byte-Patch 4-Arm Ablation (Wave 1)
    ax = axes[1]
    arm_keys = ["B0", "B1", "B2", "T1"]
    arm_lbls = ["B0\nUTF-8 BLT", "B1\nPermuted 5b", "B2\nGaussian 5b", "T1\nFull 5b+Torus"]
    bpbs = [w1_patch["arms"][k]["mean_bpb"] for k in arm_keys]
    bar_cols = ["#7f8c8d", "#e67e22", "#3498db", "#16a085"]
    bars = ax.bar(arm_lbls, bpbs, color=bar_cols, edgecolor="black", linewidth=0.7, width=0.58)
    for bar, k, val in zip(bars, arm_keys, bpbs):
        sec = w1_patch["arms"][k]["sec"]
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.06, f"{val:.3f}\n({sec:.1f}s)", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, max(bpbs) * 1.18)
    ax.set_ylabel("Held-Out Mean BPB (lower = better)", fontsize=9.5, fontweight="bold")
    ax.set_title("(b) 195-Line 5-Bit Byte-Patch Ablation\n(0/10k bijection err, 100% cue recall)", fontsize=10, fontweight="bold")
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    # Panel C: 36-Subcarrier Discrete Fresnel AWGN Matched-Filter SNR (Wave 1)
    ax = axes[2]
    sw = w1_eth["awgn_snr_sweep"]
    snr_in = [r["input_snr_db"] for r in sw]
    snr_out = [r["measured_output_snr_db"] for r in sw]
    snr_th = [x + w1_eth["analytical_processing_gain_db"] for x in snr_in]
    ax.plot(snr_in, snr_th, "--", color="#555555", label=f"Theory (+{w1_eth['analytical_processing_gain_db']:.2f} dB)", linewidth=1.6)
    ax.plot(snr_in, snr_out, "o-", color="#8e44ad", label="Measured 36-prime DFnT", linewidth=2.0, markersize=6)
    ax.plot(snr_in, snr_in, ":", color="#aaaaaa", label="Unprocessed channel (0 dB gain)", linewidth=1.2)
    ax.set_xlabel("Channel Input SNR (dB)", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("Demodulated Subcarrier SNR (dB)", fontsize=9.5, fontweight="bold")
    ax.set_title(f"(c) 1,024-Byte Fresnel Sync ({w1_eth['compression_ratio_vs_2p95mb_bf16']:.0f}x Cut)\n({w1_eth['loopback_tcp_bench']['frames_per_sec']:,.0f} fps TCP, 0 err)", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7.8, loc="upper left")
    ax.grid(True, linestyle="--", alpha=0.35)

    plt.tight_layout()
    out_png = BENCH_DIR / "skeptic_killer_benchmarks.png"
    fig.savefig(out_png, dpi=160)
    plt.close(fig)
    print(f"Saved chart -> {out_png}")


if __name__ == "__main__":
    main()
