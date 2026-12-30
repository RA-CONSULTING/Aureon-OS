#!/usr/bin/env python3
"""Render clean 2-panel Wave 3 Zero-Template Official HumanEval (164 tasks) chart."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BENCH_DIR = Path(__file__).resolve().parent


def main() -> None:
    data = json.loads((BENCH_DIR / "wave3_humaneval_zero_template_receipt.json").read_text(encoding="utf-8"))
    tr = data["tracks"]

    keys = [
        "1a_qwen_coder_7b_nf4",
        "1a_qwen_coder_7b_gpnc_v2_1p75b",
        "1b_aureon7b_nf4_coding_lora",
    ]
    labels = [
        "Qwen2.5-Coder-7B\n4-bit NF4\n(3.14 GiB lin)",
        "Qwen2.5-Coder-7B\n1.750b GPNC v2-LDLQ\n(1.33 GiB lin, 0 FT)",
        "aureon-7b-v65k\n+ coding_lora (NF4)\n(from-scratch 35B tok)",
    ]

    naked_pct = [tr[k]["naked_pass_at_1_pct"] for k in keys]
    os_pct = [tr[k]["aureon_os_pass_at_1_pct"] for k in keys]
    naked_cnt = [tr[k]["naked_pass_at_1_count"] for k in keys]
    os_cnt = [tr[k]["aureon_os_pass_at_1_count"] for k in keys]
    uplifts = [tr[k]["aureon_os_net_uplift_pts"] for k in keys]

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.1), dpi=160)
    fig.patch.set_facecolor("#ffffff")

    # Panel (a): Official HumanEval Pass@1 (Naked vs Aureon-OS Closed-Loop)
    ax = axes[0]
    x = np.arange(len(keys))
    w = 0.34
    gap = 0.04
    b1 = ax.bar(x - (w / 2 + gap / 2), naked_pct, width=w, color="#7f8c8d", edgecolor="black", linewidth=0.7, label="Naked single-pass")
    b2 = ax.bar(x + (w / 2 + gap / 2), os_pct, width=w, color="#8e44ad", edgecolor="black", linewidth=0.7, label="Aureon-OS closed-loop (0 templates)")

    for bar, pct, cnt in zip(b1, naked_pct, naked_cnt):
        ax.text(bar.get_x() + bar.get_width() / 2, pct + 1.4, f"{pct:.1f}%\n({cnt}/164)", ha="center", va="bottom", fontsize=7.9)
    for bar, pct, cnt, up in zip(b2, os_pct, os_cnt, uplifts):
        tag = f"+{up:.2f} pts" if up > 0 else "+0.00 pts"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            pct + 1.4,
            f"{pct:.1f}%\n({cnt}/164)\n{tag}",
            ha="center",
            va="bottom",
            fontsize=7.9,
            fontweight="bold",
            color="#5b2c6f",
        )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylim(0, 99)
    ax.set_ylabel("Official HumanEval Pass@1 (%)", fontsize=9.5, fontweight="bold")
    ax.set_title("(a) Zero-Template Official HumanEval (164 Tasks)\nIsolated python -I Sandbox + AST Beam + Traceback Retry", fontsize=10.0, fontweight="bold")
    ax.legend(fontsize=8.3, loc="upper right")
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    # Panel (b): Peak VRAM on 8 GB RTX 5060 + Syntax Validity Uplift
    ax = axes[1]
    v_load = [tr[k]["vram_loaded_gib"] for k in keys]
    v_peak = [tr[k]["vram_peak_gib"] for k in keys]
    syn_nak = [tr[k]["naked_syntax_valid_pct"] for k in keys]
    syn_os = [tr[k]["aureon_os_syntax_valid_pct"] for k in keys]

    bv1 = ax.bar(x - w / 2, v_load, width=w, color="#2ecc71", edgecolor="black", linewidth=0.7, label="Loaded VRAM (GiB)")
    bv2 = ax.bar(x + w / 2, v_peak, width=w, color="#2980b9", edgecolor="black", linewidth=0.7, label="Peak Eval VRAM (GiB)")
    ax.axhline(7.93, color="#c0392b", linestyle="--", linewidth=1.4, label="RTX 5060 8 GB Limit (7.93 GiB)")

    for i, (bl, bp) in enumerate(zip(bv1, bv2)):
        ax.text(bl.get_x() + bl.get_width() / 2, v_load[i] + 0.14, f"{v_load[i]:.2f}G", ha="center", va="bottom", fontsize=8.2)
        ax.text(bp.get_x() + bp.get_width() / 2, v_peak[i] + 0.14, f"{v_peak[i]:.2f}G", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
        ax.text(
            x[i],
            0.45,
            f"Syntax OK:\n{syn_nak[i]:.1f}% -> {syn_os[i]:.1f}%",
            ha="center",
            va="bottom",
            fontsize=7.8,
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#ffffff", edgecolor="#bdc3c7", alpha=0.92),
        )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylim(0, 8.8)
    ax.set_ylabel("GPU Memory on RTX 5060 (GiB)", fontsize=9.5, fontweight="bold")
    ax.set_title("(b) 8 GB Consumer-GPU Memory Footprint & Syntax Repair\n(1.750b GPNC saves 1.62 GiB peak VRAM vs 4-bit NF4)", fontsize=10.0, fontweight="bold")
    ax.legend(fontsize=8.0, loc="upper right")
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    plt.tight_layout(pad=1.5)
    out_png = BENCH_DIR / "humaneval_zero_template_chart.png"
    fig.savefig(out_png, dpi=160)
    plt.close(fig)
    print(f"Saved Wave 3 HumanEval chart -> {out_png}")


if __name__ == "__main__":
    main()
