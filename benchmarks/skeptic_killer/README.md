# Sub-2-Bit Lattice Quantization, 5-Bit Byte-Patching & Fresnel Ethernet Sync

**Reproducible single-GPU benchmarks on an 8 GB NVIDIA GeForce RTX 5060 (PyTorch + NumPy, zero cloud APIs).**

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

## Quick Verification Suite

```bash
# 1. Deterministic math & 13-byte quad packing invariant tests (<15s on CPU)
pytest test_skeptic_killer.py -v

# 2. 195-line 5-bit byte-patch GPU ablation (~25s)
python reproduce_5bit_bytepatch.py

# 3. Discrete Fresnel Ethernet sync loopback benchmark (<1s)
python reproduce_fresnel_eth_sync.py

# 4. WikiText-2 quantization benchmark on Qwen2.5-1.5B or Qwen2.5-7B
python benchmark_wikitext2_quant.py --model Qwen/Qwen2.5-1.5B --method all
python benchmark_wikitext2_quant.py --model Qwen/Qwen2.5-7B --method all --skip-bf16
```

---

## Current Limitations & Next Milestones (No Overclaiming)

1. **Fused dequant-GEMV kernel required for serving speed:** `GPNCv2QuadLinear` currently unpacks full dense BF16 matrices in eager PyTorch (`2.57 tok/s` on `1.5B`, `0.17 tok/s` on `7B`). Replacing eager PyTorch unpacking with a fused CUDA / Triton / GGML matvec kernel keeping the `2 KiB` 4D LUT in shared memory is the next engineering step to target `60–100+ tok/s` on consumer RTX GPUs.
2. **Post-LDLQ fine-tuning / QAT & `lm-evaluation-harness` (`MMLU`, `GSM8K`, `IQ1_M` / `IQ2_XXS`):** `PPL = 10.67` on `Qwen2.5-7B` is pure 1-pass PTQ with zero fine-tuning and zero mixed-precision layer exemptions; greedy decoding without repetition penalty still shows repetition loops after the initial clause. Adding short end-to-end KL/fine-tuning (or native QAT on UKRI Isambard-AI) plus direct `llama-perplexity` (`IQ1_M` / `IQ2_XXS`) and `MMLU`/`GSM8K` evaluation is the next milestone before releasing quantized 7B checkpoints on Hugging Face.
3. **5-bit byte-patch scale:** The `6.77x` prose KV reduction and `-0.72` to `-1.13 bpb` null attribution are verified at local screening scale (`1.38M` params); full 7B token-free pretraining is scheduled on UKRI Isambard-AI (Gate 05).

---

**Full paper & parent repository:**
- Preprint (v2.1): `DOI: 10.5281/zenodo.25732746` ([`papers/hnc_ogham32_gpnc_v2_arxiv/main.tex`](../../papers/hnc_ogham32_gpnc_v2_arxiv/main.tex))
- Parent repository: [`github.com/RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS)
- Open from-scratch 7B weights (trained on UKRI AIRR Isambard-AI): [`huggingface.co/GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b)
- Author: Gary Anthony Leckey · R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK) · ORCID `0009-0004-2792-4649`
