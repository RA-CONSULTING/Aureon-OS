# Sub-2-Bit Lattice Quantization, 5-Bit Byte-Patching & Fresnel Ethernet Sync

**Reproducible single-GPU benchmarks on an 8 GB NVIDIA GeForce RTX 5060 (PyTorch + NumPy, zero cloud APIs).**

![Benchmark Overview](skeptic_killer_benchmarks.png)

Every table below is backed by a runnable script and machine-generated JSON receipt in this folder. Unmeasured metrics and current engineering bottlenecks are stated explicitly under [Current Limitations & Next Milestones](#current-limitations--next-milestones).

---

## 1. Exact 1.750-Bit 4D-Lattice + Hessian-LDLQ Quantization (`9.14x` Linear Compression)

**Format (`1.750 bits/param` exact, zero padding waste):**
- Each 128-weight superblock stores one FP16 RMS scale (`16 / 128 = 0.125 b/param`).
- Each 16-weight sub-block stores `4 x 6-bit` 4D quaternion-lattice codebook indices (`24 bits`) + a `2-bit` mode selector (`2 bits`) = `26 bits / 16 weights = 1.625 b/param`.
- Four 26-bit sub-blocks pack into `4 x 26 = 104 bits = 13` contiguous `uint8` bytes (`0` wasted bits, `16 / 1.75 = 9.1429x` vs BF16). The shared `4 x 64 x 4` codebook occupies `2–4 KiB` in L1 cache.
- **Double-sided block-Hadamard incoherence** (`W_rot = H_out (s_out * W * s_in) H_in`) eliminates row and column outliers while applying FWHT strictly to activations at inference.
- **Sequential Hessian-Cholesky LDLQ error feedback** (`H_rot = X_rot^T X_rot / N + lambda I`, calibrated strictly on `WikiText-2 train` tokens with zero test leakage) diffuses 4D/16-column quantization residuals across remaining unquantized columns.

### Head-to-Head on `Qwen/Qwen2.5-1.5B` (28 Layers, `WikiText-2` Test Split, `seqlen=2048`, 146 Windows)

Source receipt: [`wave2_wikitext2_qwen_qwen2p5-1p5b_receipt.json`](wave2_wikitext2_qwen_qwen2p5-1p5b_receipt.json) · Reproduce: `python benchmark_wikitext2_quant.py --model Qwen/Qwen2.5-1.5B`

| Method | Bits / Linear Param | Linear Weights | Compression vs BF16 | Loaded / Peak VRAM | WikiText-2 Test PPL (`seq=2048`) | Eager Decode Speed | Sample Continuation (Greedy) |
|---|---:|---:|---:|---:|---:|---:|---|
| **BF16 Reference** | `16.00` | `2.440 GiB` | `1.00x` | `2.876 / 3.755 GiB` | **`9.2699`** | `32.49 tok/s` | *"the memory bandwidth. The memory bandwidth is the amount of data..."* |
| **4-bit NF4 (`bitsandbytes`)** | `4.00` | `0.629 GiB` | `3.88x` | `1.076 / 1.955 GiB` | **`9.9288`** | `20.89 tok/s` | *"the memory bandwidth. The memory bandwidth is limited by..."* |
| **1.75b v1 RTN (naive 2D)** | `1.75` | `0.267 GiB` | `9.14x` | `0.708 / 1.587 GiB` | `279,275.60` *(collapse)* | `1.52 tok/s` | `", .,  in  in  in in..."` *(gibberish)* |
| **1.75b v2-LDLQ (4D + Hessian)** | **`1.75`** | **`0.267 GiB`** | **`9.14x`** | **`0.727 / 1.597 GiB`** | **`23.3286`** *(11,971x drop)* | **`2.57 tok/s`** *(+69%)* | *"the memory bottleneck of the CPU. The CPU is a 10 GB consumer GPU..."* |

**Key takeaway:** Upgrading from naive 2D round-to-nearest (`v1`) to double-Hadamard 4D-lattice + sequential Hessian-Cholesky LDLQ (`v2-LDLQ`) at the **identical `1.750 bits/param` (`13-byte` quad)** footprint cuts correlated-activation output MSE by `17.0x` (`6.84 dB -> 19.14 dB` SNR) and drops 28-layer `Qwen2.5-1.5B` WikiText-2 test perplexity by **`11,971x`** (`279,275.6 -> 23.33`) with zero mixed-precision layer exemptions and zero fine-tuning. At full 7B scale (`6.525B` linear params), the exact same 13-byte quad layout fits all 196 linear projections into **`1.33 GiB` CUDA buffers** (`2.32 GiB` loaded VRAM).

---

## 2. 195-Line Standalone Reproducer: 5-Bit Reversible Byte-Patch Codec + Toroidal Phase Prior

Zero repo dependencies (PyTorch + NumPy only). Runs in **~25 seconds** on one GPU:

```bash
python reproduce_5bit_bytepatch.py
```

Tests whether replacing raw 8-bit UTF-8 inputs inside a Byte Latent Transformer (BLT)-style dynamic patcher with a lossless **5-bit articulated byte codec** (`20` vowel/consonant slots + `8` frequent bigrams + `(3,5)` raw-byte hysteresis escape), unit-norm toroidal phase initialization, and deterministic `{=, $, \}` post-operator patch boundaries improves byte-normalized cross-entropy (`BPB_raw`) and compute speed.

Source receipt: [`wave1_5bit_bytepatch_receipt.json`](wave1_5bit_bytepatch_receipt.json) (`seed=202601`, RTX 5060):

| Arm | Description | KV Sequence Cut | Mean Held-Out BPB | Wall-Clock (s) | Inline Operator Cue Recall |
|---|---|---:|---:|---:|---:|
| **B0** | Raw UTF-8 dynamic patching (BLT-style) | `3.84x` mixed | `4.9147` | `11.59 s` | `94.0%` |
| **B1** | Seed-42 permuted 5-bit null *(identical bit/patch counts)* | `4.06x` mixed | `5.5676` | `5.52 s` | — |
| **B2** | 5-bit articulated codec, Gaussian init *(phase-ablated)* | `4.06x` mixed | `4.8531` | `4.71 s` | — |
| **T1** | **5-bit articulated codec + toroidal init + det cues** | **`6.77x` prose / `4.06x` mixed** | **`4.8446`** | **`3.02 s` (`3.84x` faster)** | **`100.0%`** |

- **Adversarial lossless bijection:** `10,000 / 10,000` random binary + UTF-8 + math vectors round-trip with **`0` mismatches**.
- **Null attribution (`T1` vs `B1`):** Destroying the articulated slot grouping while keeping bit widths and patch counts 100% identical degrades held-out cross-entropy by **`+0.723 bpb`** (`+1.127 bpb` on prose in the full 5-arm Gate F5 screening suite).

---

## 3. 36-Subcarrier Discrete Fresnel Sync Transport over 1 GbE (`288x` Frame Cut)

Zero repo dependencies (NumPy + stdlib sockets only). Runs in **<1 second**:

```bash
python reproduce_fresnel_eth_sync.py
```

Multiplexes 36 prime-indexed subcarriers (`k_m = p_m mod 1024`) through a unitary 3-stage FFT Discrete Fresnel Transform (DFnT) and packs `36 x 14` FP16 state modes into fixed **`1,024-byte`** wire frames for low-bandwidth Ethernet / WAN distributed sync (e.g., DiLoCo outer steps or home-LAN clusters).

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
# 1. Run deterministic math & packing invariant tests (<20s on CPU)
pytest test_skeptic_killer.py -v

# 2. Run 195-line 5-bit byte-patch GPU ablation (~25s)
python reproduce_5bit_bytepatch.py

# 3. Run Discrete Fresnel Ethernet sync loopback benchmark (<1s)
python reproduce_fresnel_eth_sync.py

# 4. Run full 4-way WikiText-2 quantization benchmark on any Hugging Face CausalLM
python benchmark_wikitext2_quant.py --model Qwen/Qwen2.5-1.5B --method all
```

---

## Current Limitations & Next Milestones (No Overclaiming)

1. **Unfused eager PyTorch decode speed (`2.57 tok/s`):** `GPNCv2QuadLinear` currently unpacks each linear matrix into BF16 inside eager PyTorch (`~196` unpack calls/token). Reaching `llama.cpp IQ2_XXS` speeds (`60–100+ tok/s` on an RTX 5060) requires a fused CUDA / Triton / GGML dequant-GEMV kernel (next engineering milestone).
2. **7B-scale `WikiText-2` / `MMLU` / `GSM8K` & `IQ1_M` / `IQ2_XXS` comparison:** The `23.33` PPL result above is measured on `Qwen2.5-1.5B` (28 layers, `0.267 GiB` weights) with pure 1-pass PTQ and zero fine-tuning. Running `GPNC v2-LDLQ` on `Qwen2.5-7B` / `Llama-3.1-8B` with post-LDLQ fine-tuning (or native QAT on UKRI Isambard-AI) plus `lm-evaluation-harness` (`MMLU`, `GSM8K`) and direct `llama.cpp IQ1_M` / `IQ2_XXS` comparison is the next milestone before publishing quantized 7B weights to Hugging Face.
3. **5-bit byte-patch scale:** The `6.77x` prose KV reduction and `-0.72` to `-1.13 bpb` null attribution are verified at local screening scale (`1.38M` params); full 7B token-free pretraining is scheduled for Gate 05 on UKRI Isambard-AI.

---

**Full paper & parent repository:**
- Preprint (v2.1): `DOI: 10.5281/zenodo.25732746` ([`papers/hnc_ogham32_gpnc_v2_arxiv/main.tex`](../../papers/hnc_ogham32_gpnc_v2_arxiv/main.tex))
- Parent repository: [`github.com/RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS)
- Open from-scratch 7B weights (trained on UKRI AIRR Isambard-AI): [`huggingface.co/GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b)
- Author: Gary Anthony Leckey · R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK) · ORCID `0009-0004-2792-4649`
