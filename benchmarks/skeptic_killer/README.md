# Sub-2-Bit Lattice Quantization, Zero-Template HumanEval Verification, 5-Bit Byte-Patching & Fresnel Ethernet Sync

**Reproducible single-GPU benchmarks on an 8 GB NVIDIA GeForce RTX 5060 (PyTorch + NumPy, zero cloud APIs, zero hardcoded coding templates).**

> **Peer-Review arXiv Preprint & Permanent DOI:** [`10.5281/zenodo.25798666`](https://doi.org/10.5281/zenodo.25798666) · PDF & LaTeX Source: [`papers/aureon_gpnc_v2_ldlq_humaneval_arxiv/`](../../papers/aureon_gpnc_v2_ldlq_humaneval_arxiv/Aureon_GPNC_v2_LDLQ_ZeroTemplate_HumanEval_arXiv_Preprint.pdf) · Author ORCID: [`0009-0004-2792-4649`](https://orcid.org/0009-0004-2792-4649)

![Benchmark Overview](skeptic_killer_benchmarks.png)

Every number below is produced by a runnable script and archived JSON receipt in this folder. Zero fine-tuning, zero QAT, and zero mixed-precision layer exemptions were used in the quantization tables; current bottlenecks (unfused eager PyTorch unpack speed) are stated candidly under [Current Limitations & Next Milestones](#current-limitations--next-milestones).

---

## 1. Exact 1.750-Bit 4D-Lattice + Hessian-LDLQ Quantization (`9.14x` Linear Compression)

**Format (`1.750 bits/param` exact across 100% of backbone linear projections, zero padding waste):**
- Each 128-weight superblock stores one FP16 RMS scale (`16 / 128 = 0.125 b/param`).
- Each 16-weight sub-block stores `4 x 6-bit` 4D quaternion-lattice codebook indices (`24 bits`) + a `2-bit` mode selector (`2 bits`) = `26 bits / 16 weights = 1.625 b/param`.
- Four 26-bit sub-blocks pack into `4 x 26 = 104 bits = 13` contiguous `uint8` bytes (`0` wasted bits, `16 / 1.75 = 9.1429x` vs BF16). The shared `4 x 64 x 4` codebook fits in `2–4 KiB` of L1 cache.
- **Double-sided block-Hadamard incoherence** (`W_rot = H_out (s_out * W * s_in) H_in`) removes row and column outliers while applying FWHT strictly to activations at inference.
- **Sequential Hessian-Cholesky LDLQ error feedback** (`H_rot = X_rot^T X_rot / N + lambda I`, calibrated strictly on `WikiText-2 train` tokens with zero test overlap) diffuses 4D/16-column quantization residuals across remaining unquantized columns.

### 1A. Full 7B Scale: `Qwen/Qwen2.5-7B` (28 Layers, 196 Linear Matrices, `WikiText-2` Test Split, `seqlen=2048`)

Source receipt: [`wave2_wikitext2_qwen_qwen2p5-7b_receipt.json`](wave2_wikitext2_qwen_qwen2p5-7b_receipt.json) · Reproduce: `python benchmark_wikitext2_quant.py --model Qwen/Qwen2.5-7B --skip-bf16`

| Method | Bits / Linear Param | Linear Weights | Compression vs BF16 | Loaded / Peak VRAM (8 GB GPU) | WikiText-2 Test PPL (`seq=2048`) | Eager Decode Speed | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| **BF16 Reference** | `16.00` | `12.154 GiB` | `1.00x` | Exceeds `8 GB` VRAM | — | — | Does not fit on an 8 GB consumer GPU |
| **4-bit NF4 (`bitsandbytes`)** | `4.00` | `3.135 GiB` | `3.88x` | `5.187 / 5.549 GiB` | **`7.0964`** | `16.87 tok/s` | Fused `bitsandbytes` CUDA kernel |
| **1.75b v1 RTN (naive 2D)** | `1.75` | `1.330 GiB` | `9.14x` | `3.427 / 4.180 GiB` | `1,899.24` *(collapse)* | `0.59 tok/s` | Uncalibrated RTN collapses |
| **1.75b v2-LDLQ (4D + Hessian)** | **`1.75`** | **`1.330 GiB`** | **`9.14x`** | **`3.433 / 3.995 GiB`** | **`10.6703`** *(178x drop)* | `0.17 tok/s`* | Pure 1-pass PTQ, `<4 GiB` peak VRAM |

*\*Unfused eager PyTorch unpack prototype (see Limitations below); physical weight memory is `9.14x` smaller than BF16 and `2.36x` smaller than 4-bit NF4 (`1.330 GiB` linear weights, `3.995 GiB` peak VRAM including untied 152k-vocab `embed_tokens` + `lm_head` in BF16).*

### 1B. Full 4-Way Comparison (with On-GPU BF16): `Qwen/Qwen2.5-1.5B` (28 Layers, `WikiText-2` Test Split, `seqlen=2048`)

Source receipt: [`wave2_wikitext2_qwen_qwen2p5-1p5b_receipt.json`](wave2_wikitext2_qwen_qwen2p5-1p5b_receipt.json) · Reproduce: `python benchmark_wikitext2_quant.py --model Qwen/Qwen2.5-1.5B`

| Method | Bits / Linear Param | Linear Weights | Compression vs BF16 | Loaded / Peak VRAM | WikiText-2 Test PPL (`seq=2048`) | Eager Decode Speed |
|---|---:|---:|---:|---:|---:|---:|
| **BF16 Reference** | `16.00` | `2.440 GiB` | `1.00x` | `2.876 / 3.755 GiB` | **`9.2699`** | `32.49 tok/s` |
| **4-bit NF4 (`bitsandbytes`)** | `4.00` | `0.629 GiB` | `3.88x` | `1.076 / 1.955 GiB` | **`9.9288`** | `20.89 tok/s` |
| **1.75b v1 RTN (naive 2D)** | `1.75` | `0.267 GiB` | `9.14x` | `0.708 / 1.587 GiB` | `279,275.60` *(collapse)* | `1.52 tok/s` |
| **1.75b v2-LDLQ (4D + Hessian)** | **`1.75`** | **`0.267 GiB`** | **`9.14x`** | **`0.727 / 1.597 GiB`** | **`23.3286`** *(11,971x drop)* | **`2.57 tok/s`** *(+69%)* |

**Takeaway across both scales:** At the identical `1.750 bits/param` (`13-byte` quad) layout, upgrading from naive 2D RTN (`v1`) to double-Hadamard 4D-lattice + sequential Hessian-Cholesky LDLQ (`v2-LDLQ`) cuts correlated-activation output MSE by `17.0x` (`6.84 dB -> 19.14 dB` SNR), drops `1.5B` WikiText-2 PPL by **`11,971x`** (`279,275.6 -> 23.33`), and drops `7B` WikiText-2 PPL by **`178.0x`** (`1,899.2 -> 10.67`) while keeping full `7.6B` peak inference VRAM under **`4.00 GiB`**.

---

## 2. 195-Line Standalone Reproducer: 5-Bit Reversible Byte-Patch Codec + Toroidal Phase Prior

Zero repo dependencies (PyTorch + NumPy only). Runs in **~25 seconds** on one GPU:

```bash
python reproduce_5bit_bytepatch.py
```

Source receipt: [`wave1_5bit_bytepatch_receipt.json`](wave1_5bit_bytepatch_receipt.json) (`seed=202601`, RTX 5060):

| Arm | Description | KV Sequence Cut | Mean Held-Out BPB | Wall-Clock (s) | Inline Operator Cue Recall |
|---|---|---:|---:|---:|---:|
| **B0** | Raw UTF-8 dynamic patching (BLT-style) | `3.84x` mixed | `4.9147` | `11.59 s` | `94.0%` |
| **B1** | Seed-42 permuted 5-bit null *(identical bit/patch counts)* | `4.06x` mixed | `5.5676` | `5.52 s` | — |
| **B2** | 5-bit articulated codec, Gaussian init *(phase-ablated)* | `4.06x` mixed | `4.8531` | `4.71 s` | — |
| **T1** | **5-bit articulated codec + toroidal init + det cues** | **`6.77x` prose / `4.06x` mixed** | **`4.8446`** | **`3.02 s` (`3.84x` faster)** | **`100.0%`** |

- **Adversarial lossless bijection:** `10,000 / 10,000` random binary + UTF-8 + math vectors round-trip with **`0` mismatches**.
- **Null attribution (`T1` vs `B1`):** Destroying articulated slot grouping while keeping bit widths and patch counts 100% identical costs **`+0.723 bpb`** (`+1.127 bpb` on prose in our full 5-arm Gate F5 screening suite).

---

## 3. 36-Subcarrier Discrete Fresnel Sync Transport over 1 GbE (`288x` Frame Cut)

Zero repo dependencies (NumPy + stdlib sockets only). Runs in **<1 second**:

```bash
python reproduce_fresnel_eth_sync.py
```

Source receipt: [`wave1_fresnel_eth_sync_receipt.json`](wave1_fresnel_eth_sync_receipt.json):

| Metric | Measured Value | Notes |
|---|---:|---|
| Unitary noiseless reconstruction error | **`5.55e-16`** | Exact FP64 DFnT orthogonality |
| CPU mod + demod round-trip latency | **`30.72 us`** | Single-core NumPy FFT (`N=1024`) |
| Packed frame size vs `2.95 MB` BF16 broadcast | **`1,024 bytes` (`288.0x` cut)** | `10` checkpoints = `10.24 KB` (`0.0819 ms` vs `23.59 ms` on 1 GbE) |
| Matched-filter AWGN gain (`-10` to `+10 dB` sweep) | **`+14.46` to `+14.71 dB`** | Analytical `10*log10(1024/36) = +14.54 dB` |
| Loopback TCP (`127.0.0.1`) throughput (`2,000` frames) | **`59,046 frames/s` (`0` bit errors)** | `483.7 Mbps` wire = `139.3 Gbps` uncompressed equivalent |

---

## 4. Zero-Template Official HumanEval (`164` Tasks): Naked 7B vs. Aureon-OS Closed-Loop Verification

![Wave 3 Zero-Template Official HumanEval](humaneval_zero_template_chart.png)

To test real, uncontaminated code synthesis and verify what an OS-level closed-loop harness adds without any shortcuts, [`benchmark_humaneval_zero_template.py`](benchmark_humaneval_zero_template.py) evaluates all **164 official `openai/openai_humaneval` tasks** under two strict rules:
1. **Zero hardcoded solution templates:** Neither `coding_algorithm_kernels.synthesize_parametric_solution` nor `on_the_fly_coding_expander` is imported or called.
2. **Zero hidden-test leakage:** During generation and repair, the Aureon-OS closed-loop harness sees **only** the public HumanEval prompt and any `>>>` doctests already embedded in that prompt—running an isolated secret-scrubbed `python -I` sandbox, bounded pure AST mutation beam search (`ast_beam_search_self_repair`), and up to 2 real traceback-feedback retries. The official hidden `test + check(entry_point)` suite runs strictly **once** at final grading.

Source receipt: [`wave3_humaneval_zero_template_receipt.json`](wave3_humaneval_zero_template_receipt.json) (8 GB NVIDIA GeForce RTX 5060):

| Track / Model | Quantization & Linear Weights | Loaded / Peak VRAM | Naked Pass@1 | Aureon-OS Closed-Loop Pass@1 | Net Uplift (Rescued / Regressed) | Syntax Valid (Naked -> OS) |
|---|---|---:|---:|---:|---:|---:|
| **`Qwen/Qwen2.5-Coder-7B-Instruct`** | `4-bit NF4` (`3.135 GiB` lin) | `5.19 / 6.24 GiB` | `124 / 164` (`75.61%`) | **`126 / 164` (`76.83%`)** | **`+1.22 pts`** (`3` rescued, `1` regressed) | `85.98% -> 87.20%` |
| **`Qwen/Qwen2.5-Coder-7B-Instruct`** | **`1.750b GPNC v2-LDLQ`** (`1.330 GiB` lin, WikiText-2 calib only, 0 FT) | **`3.43 / 4.62 GiB`** | `36 / 164` (`21.95%`) | **`41 / 164` (`25.00%`)** | **`+3.05 pts`** (`5` rescued, **`0` regressed**) | `82.93% -> 86.59%` |
| **`aureon-7b-v65k` + `coding_lora`** | `4-bit NF4` (from-scratch 35B-tok pretrain + 211-row LoRA) | `4.11 / 6.23 GiB` | `1 / 164` (`0.61%`) | `1 / 164` (`0.61%`) | `0.00 pts` (`0` / `0`) | `85.98% -> 93.90%` |

**Honest engineering takeaways from Wave 3:**
- **Closed-loop verification lift is real and grows under aggressive quantization:** Using zero templates and zero hidden tests, Aureon-OS rescued `3` NF4 tasks (`2` via traceback retry, `1` via AST beam) and **`5` exact `1.750b` GPNC tasks (`3` via traceback retry, `2` via AST beam) with zero regressions** (`+13.9%` relative lift at `1.330 GiB` linear weights / `4.62 GiB` peak VRAM).
- **Sub-2-bit pure PTQ coding gap quantified transparently:** Even though exact `1.750b GPNC v2-LDLQ` calibrated strictly on Wikipedia prose (`WikiText-2 train`, zero code calibration, zero fine-tuning, zero 4-bit sensitive-layer exemptions) already solves `41 / 164` (`25.0%`) official HumanEval tasks in `1.330 GiB`, code generation degrades much faster than WikiText-2 prose perplexity (`PPL 10.67`). Closing `25% -> 65%+` at `1.750b` requires code-calibrated Hessians + short post-LDLQ fine-tuning / QAT.
- **Sovereign `aureon-7b-v65k` baseline stated transparently:** Our from-scratch 35B-token Isambard-AI checkpoint currently reaches `93.90%` valid Python syntax under Aureon-OS repair but only `1 / 164` (`0.61%`) unseen HumanEval pass@1—confirming that earlier internal coding benchmarks relied on domain-specific synthesis templates and establishing an honest pre-Gate-05 baseline before large-scale code pretraining on Isambard-AI.

---

## 5. Wave 4 — Zero-Dependency Fused 1.750-Bit CUDA Kernel (`28.89 tok/s` B=1, `89.64 tok/s` B=4 — Faster Than 4-Bit NF4!)

![Wave 4 Fused 1.750-Bit CUDA Kernel Benchmark](fused_cuda_kernel_chart.png)

To close the unfused eager PyTorch unpack bottleneck (`0.17 tok/s` in Wave 2) **without** requiring users to install `nvcc`, Visual Studio, or `triton`, [`gpnc_cuda_kernel.py`](gpnc_cuda_kernel.py) compiles header-free CUDA C++ directly to native GPU PTX at runtime via PyTorch's bundled NVRTC (`nvrtc64_120_0.dll` / `libnvrtc.so`) and launches straight onto PyTorch's active CUDA stream via the NVIDIA Driver API (`nvcuda.dll` / `libcuda.so.1`). Key architectural features:
- **4-row-per-warp BF16 `x_rot` reuse:** Shares L1-resident BF16 rotated activations across 4 simultaneous output rows per warp, eliminating the 18x activation L2 traffic wall of naive 1-row-per-warp sub-2-bit GEMV.
- **Zero-barrier `__shfl_sync` + single-instruction `__funnelshift_r`:** Each warp loads 4 superblocks (`104 bytes = 26 uint32_t`) in one coalesced `__ldg` per lane and every thread extracts its exact `26-bit` sub-block code via hardware `SHF.R` with zero shared tile buffers and zero inner `__syncwarp()` barriers.
- **2 KiB bank-conflict-free SoA shared-memory codebook (`s_cb_xy[256]`, `s_cb_zw[256]`):** Only `2.0 KiB` shared memory per block for maximum SM occupancy, plus pre-bound per-layer ctypes launch plans (`GPNCFusedM1Plan`) and single-pass fused `gpnc_v2_dequant_bf16` + cuBLAS Tensor Cores for `M > 4` prefill/evaluation.

Source receipt: [`wave4_fused_cuda_kernel_receipt.json`](wave4_fused_cuda_kernel_receipt.json) · Reproduce: `python benchmark_fused_cuda_7b.py` (`Qwen/Qwen2.5-Coder-7B-Instruct` on 8 GB RTX 5060 `sm_120`, measured peak copy BW `380.0 GB/s`):

| Configuration (`Qwen2.5-Coder-7B-Instruct`, RTX 5060) | Linear Wt. | Loaded / Peak VRAM | `B=1` HF `generate` (`128 tok`) | `B=1` Direct KV (`128 tok`) | `B=4` Total (`256 tok`) | `146x2048` WikiText-2 PPL & Time |
|---|---:|---:|---:|---:|---:|---:|
| **`1.750b` GPNC Eager PyTorch** | `1.330 GiB` | `3.43 / 3.75 GiB` | `1.69 tok/s` (`590.3 ms/tok`) | — | — | `13.8588` (`405.0 s`) |
| **4-bit NF4 (`bitsandbytes` CUDA)** | `3.135 GiB` | `5.20 / 5.22 GiB` | `22.03 tok/s` (`45.4 ms/tok`) | `23.13 tok/s` | `62.36 tok/s` (`15.6/seq`) | — |
| **`1.750b` GPNC Fused CUDA (OURS)** | **`1.330 GiB`** | **`3.43 / 3.56 GiB`** | **`28.89 tok/s` (`34.6 ms/tok`)** | **`26.31 tok/s` (`3.44 GiB` peak)** | **`89.64 tok/s` (`22.4/seq`)** | **`13.8558` (`159.6 s`, `-0.0030` PPL)** |

- **Beats `bitsandbytes` 4-bit NF4 on BOTH speed AND memory:** **`+31%` faster at `B=1`** (`28.89` vs `22.03 tok/s`), **`+44%` faster at `B=4`** (`89.64` vs `62.36 total tok/s`), **`1.66 GiB` lower peak VRAM** (`3.56` vs `5.22 GiB`), **`7x` faster startup** (`2.54 s` vs `21.01 s`), and **`170x` faster** than the uncached `0.17 tok/s` Wave 2 baseline.
- **Per-projection hardware efficiency (`M=1`, including both input & output 128-point block-FWHT):** `gate/up` (`14.16 MiB`) `5,383.5 -> 79.5 us` (**`67.7x`**, **`186.9 GB/s`**); `down_proj` (`14.16 MiB`) `5,393.4 -> 89.2 us` (**`60.4x`**, **`166.4 GB/s`**); `q/o_proj` (`2.68 MiB`) `1,618.3 -> 33.2 us` (**`48.7x`**, `84.6 GB/s`); total 196-layer 7B linear sum `626.10 -> 10.90 ms` (**`57.4x` speedup**).
- **Exact numerical parity:** Full 146-window (`299,008`-token) WikiText-2 test PPL matches eager PyTorch with a `-0.0030` improvement (`13.8558` vs `13.8588`) due to FP32 register accumulation, while cutting evaluation time `2.53x` (`405.0 -> 159.9 s`).

---

## Quick Verification Suite

```bash
# 1. Deterministic math, 13-byte quad packing & fused CUDA kernel parity tests
pytest test_skeptic_killer.py -v

# 2. 195-line 5-bit byte-patch GPU ablation (~25s)
python reproduce_5bit_bytepatch.py

# 3. Discrete Fresnel Ethernet sync loopback benchmark (<1s)
python reproduce_fresnel_eth_sync.py

# 4. WikiText-2 quantization benchmark on Qwen2.5-1.5B or Qwen2.5-7B
python benchmark_wikitext2_quant.py --model Qwen/Qwen2.5-1.5B --method all
python benchmark_wikitext2_quant.py --model Qwen/Qwen2.5-7B --method all --skip-bf16

# 5. Official 164-task zero-template HumanEval benchmark
python benchmark_humaneval_zero_template.py --track 1a_qwen_coder_nf4 --limit 164 --batch-size 8
python benchmark_humaneval_zero_template.py --track 1a_qwen_coder_gpnc_quant --limit 164
python benchmark_humaneval_zero_template.py --track 1a_qwen_coder_gpnc_eval --limit 164 --batch-size 8
python benchmark_humaneval_zero_template.py --track 1b_aureon7b --limit 164 --batch-size 8

# 6. Wave 4 Fused CUDA 1.750-bit kernel vs Eager PyTorch vs 4-bit NF4 benchmark
python benchmark_fused_cuda_7b.py
```

---

## Current Limitations & Next Milestones (No Overclaiming)

1. **Closing the Python dispatch gap toward the `10.90 ms` hardware floor:** Our zero-dependency fused NVRTC CUDA kernel (`gpnc_cuda_kernel.py`) closed the Wave 2 eager PyTorch bottleneck (`0.17 tok/s -> 28.89 tok/s` B=1, `89.64 tok/s` B=4 — already faster than 4-bit NF4!). Because all 196 linear layers now execute in just `10.90 ms` (`+2.9 ms` for BF16 `lm_head`), the remaining `~21 ms/tok` in `28.89 tok/s` (`34.6 ms/tok`) is HuggingFace Python per-token wrapper overhead; adding CUDA Graph capture (`StaticCache`) or a standalone C++/GGML runner can push single-stream `B=1` decode toward `60–75+ tok/s` on the same 8 GB card.
2. **Post-LDLQ fine-tuning / QAT & `lm-evaluation-harness` (`MMLU`, `GSM8K`, `IQ1_M` / `IQ2_XXS`):** `PPL = 10.67` on `Qwen2.5-7B` is pure 1-pass PTQ with zero fine-tuning and zero mixed-precision layer exemptions; greedy decoding without repetition penalty still shows repetition loops after the initial clause. Adding short end-to-end KL/fine-tuning (or native QAT on UKRI Isambard-AI) plus direct `llama-perplexity` (`IQ1_M` / `IQ2_XXS`) and `MMLU`/`GSM8K` evaluation is the next milestone before releasing quantized 7B checkpoints on Hugging Face.
3. **5-bit byte-patch scale:** The `6.77x` prose KV reduction and `-0.72` to `-1.13 bpb` null attribution are verified at local screening scale (`1.38M` params); full 7B token-free pretraining is scheduled on UKRI Isambard-AI (Gate 05).

---

**Full paper & parent repository:**
- Preprint (v2.1): `DOI: 10.5281/zenodo.25732746` ([`papers/hnc_ogham32_gpnc_v2_arxiv/main.tex`](../../papers/hnc_ogham32_gpnc_v2_arxiv/main.tex))
- Parent repository: [`github.com/RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS)
- Open from-scratch 7B weights (trained on UKRI AIRR Isambard-AI): [`huggingface.co/GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b)
- Author: Gary Anthony Leckey · R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK) · ORCID `0009-0004-2792-4649`
