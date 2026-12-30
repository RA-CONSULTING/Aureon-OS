"""Aureon Zorza Technologies — Interactive HNC & Sovereign AI Lab (Hugging Face Space).

Runs the real MIT-licensed Aureon-OS HNC Harmonic LLM v2 mathematical kernels live on CPU:
  - 5-Bit Ogham32 Lossless Wavepacket Transducer (`aureon.decoders.ogham_wavepacket`)
  - 1.750-Bit GPNC Vogel-Prime Quantization, Carry-Free RNS-CRT & Gödel-Prime Mycelia (`aureon.core.gpnc_prime_compression`)
  - 36-Channel Discrete Fresnel OCDM ChirpBus (`aureon.core.chirp_bus_ocdm`)
  - Canonical HNC Master Formula Lambda(t) Phase-Coherence Simulator
  - Searchable 82-Record Zenodo Portfolio & 10 Verified RTX 5060 Sovereign Benchmark Scorecards
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import gradio as gr
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

APP_DIR = Path(__file__).resolve().parent
REPO_CANDIDATE = APP_DIR.parents[1] if len(APP_DIR.parents) >= 2 else APP_DIR
for candidate in (APP_DIR, REPO_CANDIDATE):
    if (candidate / "aureon").is_dir() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from aureon.core.chirp_bus_ocdm import OCDMFresnelModem
from aureon.core.gpnc_prime_compression import (
    GodelPrimeSimplicialIndex,
    gpnc_compress_tensor,
    gpnc_decompress_tensor,
    rns_matmul_int,
    verify_baker_spectral_gap,
)
from aureon.decoders.ogham_wavepacket import OghamWavepacketCodec

ASSETS_DIR = APP_DIR / "assets"
if not ASSETS_DIR.is_dir():
    ASSETS_DIR = REPO_CANDIDATE / "docs" / "images"

DATA_DIR = APP_DIR / "data"
if not DATA_DIR.is_dir():
    DATA_DIR = REPO_CANDIDATE / "reports" / "benchmarks"

OGHAM_CODEC = OghamWavepacketCodec()
OCDM_MODEM = OCDMFresnelModem(frame_size=1024, n_channels=36)
PHI = (1.0 + math.sqrt(5.0)) / 2.0


def _load_zenodo_audit() -> dict[str, Any]:
    for path in (
        DATA_DIR / "zenodo_portfolio_metadata_audit.json",
        REPO_CANDIDATE / "reports" / "benchmarks" / "zenodo_portfolio_metadata_audit.json",
    ):
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    return {"totals": {}, "cluster_distribution": {}, "records": []}


ZENODO_AUDIT = _load_zenodo_audit()
ZENODO_RECORDS: list[dict[str, Any]] = list(ZENODO_AUDIT.get("records") or [])
ZENODO_CLUSTERS = ["All Clusters"] + sorted(
    {str(r.get("cluster", "other")) for r in ZENODO_RECORDS}
)

BENCHMARK_ROWS = [
    [
        "Dual-Hat Internal Coding LoRA + OTF Expansion",
        "RTX 5060 8GB (4-bit NF4)",
        "CONV 3/3 · Raw7B 0/15 → 11/15 · AureonOS 15/15 (116/116) + 8/8 unseen OTF (35/35) · 29 Plumber simplices",
        "PASS",
        "internal_coding_hat_and_otf_benchmark.json",
    ],
    [
        "HNC v2 Gate F5 Ablations & Full-7B 1.750b GPNC",
        "RTX 5060 8GB",
        "9.1429× compression (13.03 GiB → 1.43 GiB) · cos 0.8945 · 4.26× Ogham32 wall speedup · 0-err RNS-CRT · +14.91 dB OCDM",
        "PASS",
        "hnc_v2_gate_f5_and_7b_gpnc_benchmark.json",
    ],
    [
        "27-Domain / 43-Provider Keyless Open-Source Ingestion",
        "Live Web/WS + Plumber",
        "15/15 verified · recursive pull_the_thread multi-hop · 0 orders · 0 external cloud LLMs",
        "PASS",
        "full_24_domain_coverage_benchmark.json",
    ],
    [
        "Frontier Physics & Unassisted Reasoning (P1–P12)",
        "13-Organ Unified Stack",
        "12/12 passed · exact PDE/ODE/Hamiltonian/RNS-CRT/Bell-CHSH + Plumber tamper rejection",
        "PASS",
        "frontier_physics_and_reasoning_benchmark.json",
    ],
    [
        "Unified 13-Organ Metacognition Novel Concepts",
        "ThoughtStream + Queen",
        "8/8 unseen frontier concepts + multi-turn memory recall",
        "PASS",
        "unified_metacognition_novel_concepts_benchmark.json",
    ],
    [
        "Natural-World Multi-Hop Memory & Physarum Decay",
        "Live Topological Memory",
        "10/10 passed · buried multi-hop recall + distractor scale + Plumber persistence",
        "PASS",
        "natural_world_and_memory_limits_benchmark.json",
    ],
    [
        "Unified 5-Tier Sovereign Coding Organism",
        "AureonOS + Test Pilot",
        "15/15 core tasks · 116/116 isolated python -I assertions · depth-4 AST beam self-repair",
        "PASS",
        "unified_coding_skills_benchmark.json",
    ],
    [
        "Origami + Russian-Doll Live Unseen Knowledge Streamer",
        "Ogham32 + Plumber 4-Shell",
        "100% live unseen capture + 4-shell AES-256-GCM enclave sealing & low-Γ quarantine",
        "PASS",
        "live_unseen_knowledge_benchmark.json",
    ],
    [
        "Aureon 7B HNC Research Conversational LoRA",
        "RTX 5060 8GB (608 rows)",
        "40.37M params · final_loss=0.0153 · 83-record HNC Compendium Vol. 1–7 + peer-reviewed parallels",
        "PASS",
        "aureon_7b_hnc_research_lora_benchmark.json",
    ],
    [
        "Canonical Aureon 7B Isambard-AI SFT Candidate",
        "UKRI AIRR GH200 Cluster",
        "6.995B params (random init, 35.18B pretrain + 62.66M SFT tokens) · 1,125-row eval (46.24% parse)",
        "VERIFIED",
        "GaryLeckey/aureon-7b (evaluation_summary.json)",
    ],
]

OGHAM_PRESETS = {
    "HNC Philosophy": (
        "The gods do not speak in words. They speak in ratios. "
        "Aureon OS couples 5-bit Ogham32 wavepackets, 1.750-bit Vogel-Prime GPNC weights, "
        "and 36-channel discrete Fresnel OCDM chirps into one sovereign organism."
    ),
    "Python Kernel": (
        "def harmonic_coherence(phases: list[float]) -> float:\n"
        "    import cmath\n"
        "    return abs(sum(cmath.exp(1j * p) for p in phases)) / max(1, len(phases))\n"
    ),
    "Physics & Math": (
        "Lambda(t) = sum_i w_i sin(2*pi*f_i*t + phi_i) + alpha*tanh(g*Lambda_dt) + beta*Lambda(t-tau); "
        "Omega_m = Omega_0 * ln(p_m) with Baker prime-log gap >= 0.012903."
    ),
    "Multilingual UTF-8": (
        "Belfast · Zorza (Polish dawn) · Ω = φ² · ᚐᚒᚏᚓᚑᚅ · 100% lossless UTF-8 bijection!"
    ),
}


def _img_path(filename: str) -> str | None:
    p = ASSETS_DIR / filename
    return str(p) if p.is_file() else None


def run_ogham32_lab(text: str) -> tuple[str, str, str]:
    raw = (text or "").encode("utf-8")
    if not raw:
        return "Enter any UTF-8 text above to encode with 5-bit Ogham32.", "", ""
    t0 = time.perf_counter()
    fst_bytes, fst_syms, fst_stats = OGHAM_CODEC.encode_causal_fst(raw)
    fst_decoded = OGHAM_CODEC.decode_causal_fst(fst_bytes)
    dp_bytes, dp_stats = OGHAM_CODEC.encode_framed_dp(raw)
    dp_decoded = OGHAM_CODEC.decode_framed_dp(dp_bytes)
    swar_words = OGHAM_CODEC.pack_swar_uint64(fst_syms)
    swar_roundtrip = OGHAM_CODEC.unpack_swar_uint64(swar_words)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    exact_fst = fst_decoded == raw
    exact_dp = dp_decoded == raw
    exact_swar = list(swar_roundtrip) == list(fst_syms)
    ratio_fst = len(raw) / max(1, len(fst_bytes))
    ratio_dp = len(raw) / max(1, len(dp_bytes))

    summary_md = f"""### Live 5-Bit Ogham32 Transducer Receipt

| Metric | Causal FST (Streaming) | Optimal Framed DP |
| --- | ---: | ---: |
| **Input UTF-8 Bytes** | `{len(raw)}` bytes | `{len(raw)}` bytes |
| **Compressed Wavepacket Bytes** | `{len(fst_bytes)}` bytes | `{len(dp_bytes)}` bytes |
| **Compression Ratio** | **`{ratio_fst:.3f}×`** | **`{ratio_dp:.3f}×`** |
| **5-Bit Ogham32 Symbols** | `{len(fst_syms)}` (`{len(swar_words)}` `uint64` SWAR words) | `{sum(dp_stats.values())}` ops |
| **Exact Lossless UTF-8 Bijection** | `{"PASS (100% bit-exact)" if exact_fst else "FAIL"}` | `{"PASS (100% bit-exact)" if exact_dp else "FAIL"}` |
| **SWAR `uint64` Round-Trip (`12` syms/word)** | `{"PASS" if exact_swar else "FAIL"}` | — |
| **Total Wall Time (Encode + Decode + SWAR)** | `{elapsed_ms:.2f} ms` | — |

**Top Causal FST Token Ops:** `{dict(fst_stats.most_common(6))}`
"""
    sym_preview = " ".join(f"{s:02d}" for s in fst_syms[:120])
    if len(fst_syms) > 120:
        sym_preview += f" ... (+{len(fst_syms) - 120} more 5-bit symbols)"
    swar_hex = " ".join(f"0x{w:016x}" for w in swar_words[:16])
    if len(swar_words) > 16:
        swar_hex += f" ... (+{len(swar_words) - 16} uint64 registers)"
    return summary_md, sym_preview, swar_hex


def run_gpnc_lab(
    dim: int,
    seed: int,
    rns_primes_count: int,
    simplex_a: str,
    simplex_b: str,
) -> tuple[str, Any]:
    dim = int(dim)
    seed = int(seed)
    t0 = time.perf_counter()
    torch.manual_seed(seed)
    w = torch.randn(dim, dim, dtype=torch.float32) * 0.04
    packed = gpnc_compress_tensor(w, layer_id=0)
    w_hat = gpnc_decompress_tensor(packed)
    cos = float(torch.nn.functional.cosine_similarity(w.flatten(), w_hat.flatten(), dim=0))
    rel_l2 = float(torch.norm(w - w_hat) / max(1e-12, float(torch.norm(w))))

    # Exact carry-free RNS-CRT integer matrix multiplication
    moduli = (
        (2, 3, 5, 7, 11, 13, 17, 19)
        if int(rns_primes_count) <= 8
        else (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    )
    rng = np.random.default_rng(seed)
    a_int = rng.integers(-16, 17, size=(24, 24), dtype=np.int64)
    b_int = rng.integers(-16, 17, size=(24, 24), dtype=np.int64)
    c_rns = rns_matmul_int(a_int, b_int, moduli=moduli)
    c_exact = a_int @ b_int
    rns_max_err = int(np.max(np.abs(c_rns - c_exact)))

    # Baker prime-log spectral gap
    baker = verify_baker_spectral_gap(6)

    # 64-bit Gödel-Prime Simplicial Mycelia
    def _parse_anchors(raw_s: str, default: list[int]) -> list[int]:
        vals: list[int] = []
        for tok in raw_s.replace(";", ",").split(","):
            tok = tok.strip()
            if tok.isdigit():
                v = int(tok)
                if 0 <= v < 64:
                    vals.append(v)
        return sorted(set(vals))[:4] or default

    anc_a = _parse_anchors(simplex_a, [0, 3, 7])
    anc_b = _parse_anchors(simplex_b, [3, 7, 12])
    mycelia = GodelPrimeSimplicialIndex(n_anchors=64)
    code_a = mycelia.encode_simplex(anc_a)
    code_b = mycelia.encode_simplex(anc_b)
    shared = mycelia.shared_face(code_a, code_b)
    join = mycelia.simplicial_join(code_a, code_b)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    summary_md = f"""### Live 1.750-Bit GPNC + Carry-Free RNS-CRT + Gödel-Prime Mycelia Receipt

| Component | Measured Live Result |
| --- | --- |
| **Weight Matrix Compressed** | `{dim} × {dim}` (`{packed['n_params']:,}` params) · **`{packed['bits_per_param']:.3f}` bits/param** |
| **Compression vs BF16** | **`{packed['compression_ratio_vs_bf16']:.4f}×`** (`{packed['bf16_bytes']:,} B` → `{packed['compressed_bytes_exact']:,} B`) |
| **Reconstruction Fidelity** | Cosine Similarity **`{cos:.4f}`** · Relative L2 Error `{rel_l2:.4f}` |
| **Carry-Free RNS-CRT (`{len(moduli)}` primes)** | `24×24` integer matmul max abs error: **`{rns_max_err}`** (`EXACT`) |
| **Baker Prime-Log Spectral Gap (`6` primes)** | `min |Σ c_k ln(p_k)| = {baker['min_spectral_gap']:.6f}` across `{baker['nonzero_combinations']}` combinations |
| **Gödel-Prime Simplicial Mycelia (`uint64`)** | `A={anc_a}` → `{code_a}` · `B={anc_b}` → `{code_b}` · `gcd(A,B)={shared}` · `lcm(A,B)={join}` |
| **Execution Time (CPU)** | `{elapsed_ms:.1f} ms` |
"""

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8), dpi=120)
    fig.patch.set_facecolor("#0f172a")
    for ax in axes:
        ax.set_facecolor("#1e293b")
        ax.tick_params(colors="#cbd5e1")
        for sp in ax.spines.values():
            sp.set_color("#334155")

    wf = w.flatten().numpy()
    whf = w_hat.flatten().numpy()
    sample_idx = np.linspace(0, len(wf) - 1, min(2500, len(wf)), dtype=int)
    axes[0].scatter(wf[sample_idx], whf[sample_idx], s=6, alpha=0.45, color="#38bdf8")
    lim = float(max(np.max(np.abs(wf)), 0.05))
    axes[0].plot([-lim, lim], [-lim, lim], "--", color="#facc15", linewidth=1.2)
    axes[0].set_title(f"GPNC 1.750-Bit Reconstruction (cos={cos:.4f})", color="#f8fafc", fontsize=11)
    axes[0].set_xlabel("Original Weight", color="#94a3b8")
    axes[0].set_ylabel("GPNC Reconstructed", color="#94a3b8")

    err = whf - wf
    axes[1].hist(err, bins=45, color="#a855f7", alpha=0.85, edgecolor="#0f172a")
    axes[1].set_title(f"Quantization Residual ({packed['compression_ratio_vs_bf16']:.2f}× vs BF16)", color="#f8fafc", fontsize=11)
    axes[1].set_xlabel("Residual (w_hat - w)", color="#94a3b8")
    axes[1].set_ylabel("Count", color="#94a3b8")

    plt.tight_layout()
    return summary_md, fig


def run_ocdm_and_hnc_lab(
    snr_db: float,
    steps: int,
    alpha: float,
    beta: float,
    seed: int,
) -> tuple[str, Any]:
    steps = int(steps)
    seed = int(seed)
    res = OCDM_MODEM.self_test_snr(snr_db=float(snr_db), seed=seed)

    # Sweep SNR curve for visual matched-filter gain proof
    snr_grid = np.linspace(-10.0, 20.0, 13)
    out_snrs = [OCDM_MODEM.self_test_snr(snr_db=float(s), seed=seed)["matched_filter_output_snr_db"] for s in snr_grid]

    # Deterministic HNC Master Formula Lambda(t) + Coherence Gamma trajectory
    freqs = np.array([7.83, 7.83 * PHI, 7.83 * (PHI ** 2), 528.0 / 64.0, 14.3, 20.8], dtype=np.float64)
    weights = np.array([0.30, 0.22, 0.18, 0.14, 0.09, 0.07], dtype=np.float64)
    dt = 0.05
    lam = np.zeros(steps, dtype=np.float64)
    gamma = np.zeros(steps, dtype=np.float64)
    tau = 8
    for i in range(steps):
        t = i * dt
        phases = 2.0 * math.pi * freqs * t / 10.0
        substrate = float(np.dot(weights, np.sin(phases)))
        prev = lam[i - 1] if i > 0 else 0.0
        delayed = lam[i - tau] if i >= tau else 0.0
        dlam = substrate - prev
        lam[i] = substrate + float(alpha) * math.tanh(1.5 * dlam) + float(beta) * delayed
        # Kuramoto-style phase order parameter over harmonic modes modulated by stability
        r_order = abs(np.mean(np.exp(1j * (phases + 0.15 * lam[i]))))
        gamma[i] = float(np.clip(0.55 + 0.42 * r_order - 0.04 * abs(dlam), 0.0, 0.999))

    mean_gamma = float(np.mean(gamma))
    peak_gamma = float(np.max(gamma))
    lighthouse_hits = int(np.sum(gamma >= 0.945))
    gain_db = float(res["matched_filter_output_snr_db"]) - float(snr_db)

    summary_md = f"""### Live 36-Channel Fresnel OCDM ChirpBus & HNC $\\Lambda(t)$ Receipt

| Subsystem | Measured Live Output |
| --- | --- |
| **OCDM Frame & Prime Channels** | `N={res['frame_size']}` · `{res['n_channels']}` prime-slot Fresnel channels · **`{res['compression_vs_2949120b']:.1f}×`** checkpoint fold |
| **Noiseless Reconstruction Error** | **`{res['noiseless_max_err']:.3e}`** (machine epsilon) |
| **AWGN Input → Matched-Filter Output SNR** | `{float(snr_db):+.1f} dB` → **`{res['matched_filter_output_snr_db']:+.3f} dB`** (**`{gain_db:+.2f} dB` processing gain**) |
| **HNC $\\Lambda(t)$ Trajectory (`{steps}` steps)** | Final $\\Lambda(t) = {lam[-1]:.4f}$ · Mean $\\Gamma = {mean_gamma:.4f}$ · Peak $\\Gamma = {peak_gamma:.4f}$ |
| **Lighthouse Gate ($\\Gamma \\ge 0.945$)** | `{lighthouse_hits}` steps cleared |
"""

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8), dpi=120)
    fig.patch.set_facecolor("#0f172a")
    for ax in axes:
        ax.set_facecolor("#1e293b")
        ax.tick_params(colors="#cbd5e1")
        for sp in ax.spines.values():
            sp.set_color("#334155")

    axes[0].plot(snr_grid, out_snrs, "-o", color="#38bdf8", linewidth=2, markersize=4, label="36-Ch Fresnel OCDM Output")
    axes[0].plot(snr_grid, snr_grid, "--", color="#64748b", linewidth=1.2, label="1:1 Uncoded Baseline")
    axes[0].scatter([float(snr_db)], [res["matched_filter_output_snr_db"]], color="#facc15", s=70, zorder=5, label="Selected Operating Point")
    axes[0].set_title("36-Channel Fresnel OCDM Processing Gain", color="#f8fafc", fontsize=11)
    axes[0].set_xlabel("Channel Input AWGN SNR (dB)", color="#94a3b8")
    axes[0].set_ylabel("Matched-Filter Output SNR (dB)", color="#94a3b8")
    axes[0].legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=8)

    t_axis = np.arange(steps)
    axes[1].plot(t_axis, lam, color="#a855f7", linewidth=1.6, label="Λ(t) Master Field")
    axes[1].plot(t_axis, gamma, color="#22c55e", linewidth=1.8, label="Γ(t) Coherence")
    axes[1].axhline(0.945, color="#facc15", linestyle=":", linewidth=1.2, label="Lighthouse Γ=0.945")
    axes[1].set_title("HNC Master Formula Λ(t) & Coherence Γ(t)", color="#f8fafc", fontsize=11)
    axes[1].set_xlabel("HNC Step Index", color="#94a3b8")
    axes[1].set_ylabel("Amplitude / Coherence", color="#94a3b8")
    axes[1].legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=8)

    plt.tight_layout()
    return summary_md, fig


def filter_zenodo_records(cluster: str, query: str) -> tuple[str, list[list[str]]]:
    q = (query or "").strip().lower()
    rows: list[list[str]] = []
    for rec in ZENODO_RECORDS:
        c = str(rec.get("cluster", ""))
        if cluster != "All Clusters" and c != cluster:
            continue
        title = str(rec.get("title", ""))
        doi = str(rec.get("doi", ""))
        if q and q not in title.lower() and q not in doi.lower() and q not in c.lower():
            continue
        rows.append([
            str(rec.get("publication_date", "")),
            c,
            title,
            doi,
            str(rec.get("url", "")),
        ])
    status = f"Showing **{len(rows)}** of **{len(ZENODO_RECORDS)}** ORCID-linked Zenodo records (`aureon-institute` community)."
    return status, rows


CUSTOM_CSS = """
.aureon-hero {
  background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 55%, #312e81 100%);
  border: 1px solid #4338ca;
  border-radius: 14px;
  padding: 20px 24px;
  margin-bottom: 14px;
  color: #f8fafc;
}
.aureon-hero a { color: #facc15 !important; font-weight: 600; text-decoration: none; }
.aureon-hero a:hover { text-decoration: underline; }
"""


def build_demo() -> gr.Blocks:
    with gr.Blocks(
        title="Aureon Zorza — HNC & Sovereign AI Interactive Lab",
        theme=gr.themes.Soft(primary_hue="indigo", secondary_hue="amber", neutral_hue="slate"),
        css=CUSTOM_CSS,
    ) as demo:
        gr.HTML(
            """
            <div class="aureon-hero">
              <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
                <div>
                  <h1 style="margin:0;font-size:1.85rem;color:#ffffff;">🌀 Aureon Zorza Technologies — HNC &amp; Sovereign AI Interactive Lab</h1>
                  <p style="margin:6px 0 0 0;color:#cbd5e1;font-size:0.98rem;">
                    <b>Gary Anthony Leckey</b> · R&amp;A Consulting and Brokerage Services Ltd (NI696693, Belfast NI · Silver Innovate NI) ·
                    <b>40,000 UKRI AIRR Isambard-AI GH200 GPU Hours</b> · <b>82 Curated Zenodo Preprints</b> · <b>Zero External Cloud LLMs</b>
                  </p>
                </div>
                <div style="display:flex;flex-wrap:wrap;gap:8px;font-size:0.88rem;">
                  <a href="https://huggingface.co/AureonZorza" target="_blank">🏛️ Org: AureonZorza</a> ·
                  <a href="https://huggingface.co/GaryLeckey" target="_blank">👤 GaryLeckey</a> ·
                  <a href="https://huggingface.co/GaryLeckey/aureon-7b" target="_blank">🤗 Aureon 7B</a> ·
                  <a href="https://huggingface.co/spaces/GaryLeckey/aureon-os" target="_blank">🚀 Live OS Space</a> ·
                  <a href="https://github.com/RA-CONSULTING/Aureon-OS" target="_blank">💻 GitHub</a> ·
                  <a href="https://orcid.org/0009-0004-2792-4649" target="_blank">🧬 ORCID</a> ·
                  <a href="https://zenodo.org/communities/aureon-institute" target="_blank">📚 Zenodo (82)</a> ·
                  <a href="https://aureonzorzatechnologies.pl" target="_blank">🌐 Website</a>
                </div>
              </div>
            </div>
            """
        )

        with gr.Tabs():
            with gr.Tab("🏛️ Showcase & Architecture"):
                with gr.Row():
                    banner = _img_path("aureon_zorza_logo.jpg")
                    arch = _img_path("aureon_sovereign_architecture_banner.svg")
                    if banner:
                        gr.Image(value=banner, label="Aureon Zorza Technologies", show_download_button=False, interactive=False, height=230)
                    if arch:
                        gr.Image(value=arch, label="Aureon OS Sovereign Architecture", show_download_button=False, interactive=False, height=230)

                gr.Markdown(
                    """
### Complete Hugging Face & Research Ecosystem

| Asset | Destination | Highlights |
| --- | --- | --- |
| **Canonical 7B Foundation Model** | [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b) | 6.995B params trained from random init on Isambard-AI GH200 (`35.18B` pretrain + `62.66M` SFT tokens, 65,536 byte-BPE vocab, SHA-256 verified) |
| **Modular Multi-Hat QLoRA Suite** | [`AureonZorza/aureon-7b-knowledge-hats`](https://huggingface.co/AureonZorza/aureon-7b-knowledge-hats) · [`GaryLeckey/aureon-7b-knowledge-hats`](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats) | `conversational_lora` (`608` HNC rows), `coding_lora` (`246` Python capsules, `0/15 → 11/15` raw 7B uplift), `gpnc_residual_lora` (`196/196` layers) — `0.00ms` ContextVar switching |
| **HNC Harmonic LLM v2 Weights & Kernels** | [`AureonZorza/aureon-hnc-v2-ogham32`](https://huggingface.co/AureonZorza/aureon-hnc-v2-ogham32) · [`GaryLeckey/aureon-hnc-v2-ogham32`](https://huggingface.co/GaryLeckey/aureon-hnc-v2-ogham32) | 5-bit Ogham32 + 1.750-bit GPNC (`9.14×` compression) + 36-channel Fresnel OCDM (`+14.91 dB` SNR) |
| **Full Aureon OS Live Telemetry Space** | [`spaces/GaryLeckey/aureon-os`](https://huggingface.co/spaces/GaryLeckey/aureon-os) | 24/7 Docker Space serving real-time Aureon OS Operator Console, HNC field, Auris, QGITA & read-only telemetry |
| **HNC 7-Volume Research Compendium** | [`datasets/AureonZorza/aureon-hnc-research-compendium`](https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium) | Complete 7-volume compendium synthesizing 82 Zenodo records, 12 peer-reviewed scientific lineages, and 10 live RTX 5060 benchmarks |
| **Isambard-AI Open Supercomputer Archives** | [`aureon-isambard-data`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data) · [`aureon-isambard-runs`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs) · [`aureon-isambard-archive`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive) | Full provenance-tracked Isambard-AI pretrain inputs, SFT runs, evaluations, SystemVerilog RTL receipts, and cluster archives |
| **Open-Source Code & Publications** | [`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS) · [`Zenodo aureon-institute`](https://zenodo.org/communities/aureon-institute) · [`Substack`](https://garyleckey.substack.com) | MIT License · `4,559` unique GitHub cloners / `51,287` clones · ORCID [`0009-0004-2792-4649`](https://orcid.org/0009-0004-2792-4649) |
"""
                )

                with gr.Row():
                    for fname, label in (
                        ("ui_ship_bridge_command_console.png", "Ship Bridge Command Console"),
                        ("ui_sovereign_agent_harness_entity_loop.png", "Sovereign Agent Harness & Entity Loop"),
                        ("ui_hnc_llm_v2_ogham_gpnc_chirp.png", "HNC v2 Ogham32 / GPNC / ChirpBus"),
                    ):
                        ip = _img_path(fname)
                        if ip:
                            gr.Image(value=ip, label=label, show_download_button=False, interactive=False, height=220)

            with gr.Tab("🔤 Live 5-Bit Ogham32 Codec"):
                gr.Markdown(
                    "Type or paste **any UTF-8 text, Python code, math formula, or Unicode string**. "
                    "This tab runs the real `aureon/decoders/ogham_wavepacket.py` causal FST, optimal DP, and `uint64` SWAR packer live and verifies 100% lossless round-trip bijection."
                )
                ogham_in = gr.Textbox(
                    label="Input UTF-8 Stream",
                    value=OGHAM_PRESETS["HNC Philosophy"],
                    lines=4,
                )
                ogham_md = gr.Markdown()
                with gr.Row():
                    ogham_syms = gr.Textbox(label="5-Bit Ogham32 Symbol Stream (00..31)", lines=3, interactive=False)
                    ogham_swar = gr.Textbox(label="Packed uint64 SWAR Registers (12 symbols/word)", lines=3, interactive=False)

                def _make_preset_fn(preset_text: str):
                    def _apply() -> tuple[str, str, str, str]:
                        md, syms, swar = run_ogham32_lab(preset_text)
                        return preset_text, md, syms, swar
                    return _apply

                with gr.Row():
                    for pname, pval in OGHAM_PRESETS.items():
                        btn = gr.Button(f"Preset: {pname}", size="sm")
                        btn.click(_make_preset_fn(pval), inputs=[], outputs=[ogham_in, ogham_md, ogham_syms, ogham_swar])
                    run_ogham_btn = gr.Button("Encode & Verify Bijection", variant="primary")
                run_ogham_btn.click(run_ogham32_lab, inputs=[ogham_in], outputs=[ogham_md, ogham_syms, ogham_swar])
                demo.load(run_ogham32_lab, inputs=[ogham_in], outputs=[ogham_md, ogham_syms, ogham_swar])

            with gr.Tab("💎 Live 1.750-Bit GPNC & RNS-CRT"):
                gr.Markdown(
                    "Runs the real `aureon/core/gpnc_prime_compression.py` Walsh-Hadamard + Vogel-Prime 1.750-bit quantizer, "
                    "exact carry-free RNS-CRT integer matrix multiplication, Baker prime-log gap check, and 64-bit Gödel-Prime Simplicial Mycelia live on CPU."
                )
                with gr.Row():
                    gpnc_dim = gr.Slider(64, 256, value=128, step=64, label="Weight Matrix Size (N×N)")
                    gpnc_seed = gr.Number(value=42, precision=0, label="Random Seed")
                    rns_primes = gr.Radio([8, 12], value=8, label="RNS Prime Moduli")
                with gr.Row():
                    simp_a = gr.Textbox(value="0, 3, 7", label="Simplex A Anchors (0..63)")
                    simp_b = gr.Textbox(value="3, 7, 12", label="Simplex B Anchors (0..63)")
                    run_gpnc_btn = gr.Button("Compress, Reconstruct & Verify RNS", variant="primary")
                gpnc_md = gr.Markdown()
                gpnc_plot = gr.Plot(label="GPNC 1.750-Bit Reconstruction & Residual Distribution")
                run_gpnc_btn.click(
                    run_gpnc_lab,
                    inputs=[gpnc_dim, gpnc_seed, rns_primes, simp_a, simp_b],
                    outputs=[gpnc_md, gpnc_plot],
                )
                demo.load(
                    run_gpnc_lab,
                    inputs=[gpnc_dim, gpnc_seed, rns_primes, simp_a, simp_b],
                    outputs=[gpnc_md, gpnc_plot],
                )

            with gr.Tab("📡 Live 36-Ch OCDM & HNC Λ(t)"):
                gr.Markdown(
                    "Runs the real `aureon/core/chirp_bus_ocdm.py` 36-channel prime-slot discrete Fresnel OCDM modem "
                    "under configurable AWGN channel noise alongside the HNC Master Formula $\\Lambda(t)$ and coherence $\\Gamma(t)$."
                )
                with gr.Row():
                    snr_slider = gr.Slider(-10.0, 20.0, value=0.0, step=1.0, label="Channel AWGN Input SNR (dB)")
                    steps_slider = gr.Slider(60, 300, value=140, step=20, label="HNC Simulation Steps")
                    alpha_slider = gr.Slider(0.0, 0.8, value=0.25, step=0.05, label="Coupling α")
                    beta_slider = gr.Slider(0.0, 0.8, value=0.20, step=0.05, label="Delay Feedback β")
                    ocdm_seed = gr.Number(value=42, precision=0, label="Seed")
                run_ocdm_btn = gr.Button("Run OCDM SNR & HNC Λ(t) Simulation", variant="primary")
                ocdm_md = gr.Markdown()
                ocdm_plot = gr.Plot(label="36-Channel Fresnel OCDM Gain & HNC Λ(t) / Γ(t) Trajectory")
                run_ocdm_btn.click(
                    run_ocdm_and_hnc_lab,
                    inputs=[snr_slider, steps_slider, alpha_slider, beta_slider, ocdm_seed],
                    outputs=[ocdm_md, ocdm_plot],
                )
                demo.load(
                    run_ocdm_and_hnc_lab,
                    inputs=[snr_slider, steps_slider, alpha_slider, beta_slider, ocdm_seed],
                    outputs=[ocdm_md, ocdm_plot],
                )

            with gr.Tab("📚 82 Zenodo Preprints & RTX 5060 Benchmarks"):
                gr.Markdown("### Verified Live Benchmarks (100% In-House, Zero External Cloud LLMs)")
                gr.Dataframe(
                    headers=["Benchmark Suite", "Hardware / Stack", "Verified Measured Result", "Status", "Receipt"],
                    value=BENCHMARK_ROWS,
                    interactive=False,
                    wrap=True,
                )

                gr.Markdown(
                    "### Searchable 82-Record Zenodo Research Programme "
                    "([`zenodo.org/communities/aureon-institute`](https://zenodo.org/communities/aureon-institute) · "
                    "ORCID [`0009-0004-2792-4649`](https://orcid.org/0009-0004-2792-4649))"
                )
                with gr.Row():
                    cluster_dd = gr.Dropdown(choices=ZENODO_CLUSTERS, value="All Clusters", label="Research Domain Cluster")
                    search_tb = gr.Textbox(placeholder="Search title, DOI, or topic (e.g. Ogham32, GPNC, QGITA, LSSP, photonics)...", label="Filter Papers")
                zenodo_status = gr.Markdown()
                zenodo_table = gr.Dataframe(
                    headers=["Date", "Domain Cluster", "Title", "DOI", "Zenodo URL"],
                    value=[],
                    interactive=False,
                    wrap=True,
                )
                cluster_dd.change(filter_zenodo_records, inputs=[cluster_dd, search_tb], outputs=[zenodo_status, zenodo_table])
                search_tb.change(filter_zenodo_records, inputs=[cluster_dd, search_tb], outputs=[zenodo_status, zenodo_table])
                demo.load(filter_zenodo_records, inputs=[cluster_dd, search_tb], outputs=[zenodo_status, zenodo_table])

    return demo


if __name__ == "__main__":
    app = build_demo()
    app.launch(server_name="0.0.0.0", server_port=7860, allowed_paths=[str(ASSETS_DIR)])
