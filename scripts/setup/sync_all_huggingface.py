#!/usr/bin/env python3
"""Synchronize all Aureon-OS Hugging Face models, Knowledge Hats, datasets, Spaces, org showcase, and Collections.

Updates all public Hugging Face destinations across BOTH `GaryLeckey` (personal Pro) AND `AureonZorza` (organization):
  Personal (`GaryLeckey`):
    1. `GaryLeckey/aureon-7b` (Model) — upgraded visual card + assets + Modular LoRA Knowledge Hats + HNC v2 + benchmarks
       (canonical 13.99 GB `model.safetensors` & base metadata files remain 100% untouched).
    2. `GaryLeckey/aureon-7b-knowledge-hats` (Model) — Multi-Hat QLoRA adapter repository + visuals.
    3. `GaryLeckey/aureon-hnc-v2-ogham32` (Model) — 5-bit Ogham32 + 1.750-bit GPNC model + kernels + visuals.
    4. `GaryLeckey/aureon-public` (Model) — synced `mcp/aureon_public/` read-only MCP code mirror & links + visuals.
    5. `GaryLeckey/aureon-isambard-data` (Dataset) — visual card + SFT corpora + HNC Compendiums Vol. 1-7 + tokenizer.
    6. `GaryLeckey/aureon-isambard-runs` (Dataset) — visual card + verified live benchmark JSON receipts + adapter configs.
    7. `GaryLeckey/aureon-isambard-archive` (Dataset) — visual card + HNC Compendiums Vol. 1-7 + hardware verification receipts.
    8. `GaryLeckey/aureon-os` (Docker Space) — consolidated Space deployment via exact Git-blob delta (`cpu-basic`).
    9. `GaryLeckey/aureon-hnc-lab` (Gradio Space) — interactive live CPU HNC v2, Ogham32, GPNC, OCDM & 82-paper Zenodo lab.

  Organization (`AureonZorza` — Aureon Zorza Technologies):
   10. `AureonZorza/aureon-7b-knowledge-hats` (Model) — Org-hosted Multi-Hat QLoRA suite + `aureon_lora.py` + visuals.
   11. `AureonZorza/aureon-hnc-v2-ogham32` (Model) — Org-hosted HNC Harmonic LLM v2 + Ogham32/GPNC/OCDM kernels + visuals.
   12. `AureonZorza/aureon-hnc-research-compendium` (Dataset) — 7-Volume HNC Compendium + 82-record Zenodo audit + 10 RTX 5060 benchmarks + deterministic runs.
   13. `AureonZorza/aureon-zorza-showcase` (Static Space) — Zero-sleep interactive showcase portal for Aureon Zorza Technologies.

  Curated Hugging Face Collections (4 total — 2 on `GaryLeckey`, 2 on `AureonZorza`):
   - `Aureon Sovereign LLM & Autonomous OS` (GaryLeckey)
   - `Harmonic Nexus Core (HNC) Research & Isambard-AI Archives` (GaryLeckey)
   - `Aureon OS & Sovereign Foundation Models` (AureonZorza)
   - `HNC Research Compendium, Benchmarks & Isambard-AI Data` (AureonZorza)

Security & Safety Invariants:
  - Token is read ONLY from `HF_TOKEN` / `HUGGING_FACE_HUB_TOKEN`, untracked local `.env`, or `~/.cache/huggingface/token`.
  - Token values are NEVER printed, logged, committed, or written into receipts.
  - Every staged text file is scanned against high-confidence secret patterns prior to upload.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

EXPECTED_OWNER = "GaryLeckey"
ORG_OWNER = "AureonZorza"
CANONICAL_MODEL_REV = "0757a7bdc36b190e9641a4cf421f89b9c66fab05"
RECEIPT_PATH = REPO_ROOT / "reports" / "huggingface_sync_receipt.json"

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[bytes]], ...] = (
    ("private key", re.compile(br"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Hugging Face token", re.compile(br"(?<![A-Za-z0-9])hf_[A-Za-z0-9]{24,}(?![A-Za-z0-9])")),
    ("GitHub token", re.compile(br"(?<![A-Za-z0-9])(?:ghp|github_pat)_[A-Za-z0-9_]{24,}")),
    ("AWS access key", re.compile(br"(?<![A-Z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Z0-9])")),
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git_head() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True, encoding="utf-8"
    ).strip()


def _load_hf_token() -> str:
    for key in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    env_file = REPO_ROOT / ".env"
    if env_file.is_file():
        for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = raw.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            if k.strip() in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"):
                v = v.strip().strip('"').strip("'")
                if v:
                    return v
    tok_cache = Path.home() / ".cache" / "huggingface" / "token"
    if tok_cache.is_file():
        val = tok_cache.read_text(encoding="utf-8", errors="ignore").strip()
        if val:
            return val
    return ""


def _scan_bytes_for_secrets(label: str, data: bytes) -> None:
    if label.endswith((".safetensors", ".pt", ".png", ".jpg", ".jpeg", ".pdf", ".svg", ".webp")):
        return
    for name, pat in SECRET_PATTERNS:
        if pat.search(data):
            raise RuntimeError(f"Secret gate refused upload: possible {name} detected in {label}")


def _build_knowledge_hats_readme(source_commit: str, repo_id: str) -> str:
    return f"""---
language: en
license: mit
library_name: pytorch
pipeline_tag: text-generation
base_model: GaryLeckey/aureon-7b
thumbnail: https://huggingface.co/{repo_id}/resolve/main/assets/ui_autonomous_code_and_market_feeds.png
datasets:
  - GaryLeckey/aureon-isambard-data
  - AureonZorza/aureon-hnc-research-compendium
tags:
  - aureon
  - lora
  - qlora
  - multi-hat
  - code-generation
  - python
  - autonomous-agents
  - hnc
  - harmonic-nexus-core
  - sovereign-ai
model-index:
  - name: Aureon 7B Multi-Hat QLoRA (coding_lora + conversational_lora)
    results:
      - task:
          type: text-generation
          name: Sovereign Python Coding & Non-Regression (RTX 5060 8GB)
        dataset:
          name: Aureon Sovereign Coding & OTF Benchmark Suite
          type: AureonZorza/aureon-hnc-research-compendium
        metrics:
          - name: Raw 7B Coding Pass Rate (11/15)
            type: accuracy
            value: 73.33
          - name: Aureon-OS Core Coding (15/15)
            type: accuracy
            value: 100.0
          - name: Unseen Held-Out OTF Expansion (8/8)
            type: accuracy
            value: 100.0
          - name: Conversational Non-Regression (3/3)
            type: accuracy
            value: 100.0
---

<div align="center">
<img src="https://huggingface.co/{repo_id}/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="480" />

# Aureon 7B Modular LoRA Knowledge Hats (`aureon-lora-v1`)

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Base Model: Aureon 7B](https://img.shields.io/badge/%F0%9F%A4%97%20Base-GaryLeckey%2Faureon--7b-ffd21e.svg)](https://huggingface.co/GaryLeckey/aureon-7b)
[![Live OS Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![Interactive HNC Lab](https://img.shields.io/badge/%F0%9F%A7%AA%20HNC%20Lab-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![GitHub](https://img.shields.io/badge/GitHub-RA--CONSULTING%2FAureon--OS-181717.svg)](https://github.com/RA-CONSULTING/Aureon-OS)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)

<img src="https://huggingface.co/{repo_id}/resolve/main/assets/ui_autonomous_code_and_market_feeds.png" alt="Aureon OS Live Code Synthesis and Multi-Venue Feeds" width="88%" />
</div>

Pure-PyTorch, zero-external-PEFT **Modular LoRA Knowledge Hats** (`r=16, alpha=32`, `40,370,176` trainable parameters across `196` linear projections each) built by **Gary Anthony Leckey / Aureon Zorza Technologies** for canonical [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b) (`model.safetensors` SHA-256 `48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb`).

All hats share the exact same frozen 4-bit NF4 base weights on a single 8 GB GPU (`~5.1–6.6 GiB` VRAM total) and switch instantaneously at `0.00ms` overhead per request via `ContextVar` (`aureon_lora.py` / `training/aureon_chat_server.py`).

## Included Knowledge Hats

| Hat Directory | Role | Training Corpus | Measured Benchmarks |
| --- | --- | --- | --- |
| `conversational_lora/` | Natural English + HNC Research & Live Telemetry | 608 rows spanning the 82-record HNC Master Compendium (Vol. 1–7) & peer-reviewed scientific parallels (`final_loss=0.0153`) | `3/3` conversational/HNC prose non-regression under dual-hat serving (zero code bleed) |
| `coding_lora/` | Sovereign Python Algorithms, Concurrency & Bug Repair | 246 execution-verified Python capsules (`0` held-out leakage across `OTF1–OTF8`, `final_loss=0.0029`) | Lifts direct raw 7B execution passes from `0/15 -> 11/15` across Tiers 1–4; paired with Aureon-OS On-The-Fly Expander scores `15/15` core (`116/116` assertions) + `8/8` unseen held-out tasks (`35/35` assertions) |
| `gpnc_residual_lora/` | 1.750-Bit GPNC Quantization-Residual Calibration | Truncated-SVD residual calibration over `196/196` Vogel-Prime GPNC linear layers | Restores low-rank weight fidelity on top of 9.14× compressed GPNC base weights |

## Quick Usage (Aureon-OS)

```bash
git clone https://github.com/RA-CONSULTING/Aureon-OS.git
cd Aureon-OS
python training/aureon_chat_server.py \\
  --model runs/aureon-7b-v65k/hf \\
  --host 127.0.0.1 --port 11435 --require-cuda --quantize 4bit \\
  --lora-adapter models/aureon-7b-v65k/conversational_lora \\
  --coding-lora models/aureon-7b-v65k/coding_lora
```

- Consolidated Source Commit: `{source_commit}` ([`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS))
- Organization Showcase: [`huggingface.co/AureonZorza`](https://huggingface.co/AureonZorza)
- Base Model: [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b)
- HNC Harmonic LLM v2: [`AureonZorza/aureon-hnc-v2-ogham32`](https://huggingface.co/AureonZorza/aureon-hnc-v2-ogham32)
- Interactive Lab: [`spaces/GaryLeckey/aureon-hnc-lab`](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
- Live OS Space: [`spaces/GaryLeckey/aureon-os`](https://huggingface.co/spaces/GaryLeckey/aureon-os)

## Citation (BibTeX)

```bibtex
@misc{{leckey2026aureonhats,
  author       = {{Leckey, Gary Anthony}},
  title        = {{Aureon 7B Modular LoRA Knowledge Hats (conversational, coding, gpnc\\_residual)}},
  year         = {{2026}},
  publisher    = {{Aureon Zorza Technologies / R\\&A Consulting and Brokerage Services Ltd (NI696693)}},
  doi          = {{10.5281/zenodo.25732746}},
  url          = {{https://huggingface.co/{repo_id}}}
}}
```
"""


def _build_hnc_v2_readme(source_commit: str, repo_id: str) -> str:
    return f"""---
language: en
license: mit
library_name: pytorch
pipeline_tag: text-generation
thumbnail: https://huggingface.co/{repo_id}/resolve/main/assets/ui_hnc_llm_v2_ogham_gpnc_chirp.png
datasets:
  - AureonZorza/aureon-hnc-research-compendium
  - GaryLeckey/aureon-isambard-runs
tags:
  - aureon
  - hnc
  - harmonic-nexus-core
  - ogham32
  - gpnc
  - quantization
  - sub-2-bit
  - prime-compression
  - ocdm
  - wavepacket
  - scientific-computing
  - sovereign-ai
model-index:
  - name: HNC Harmonic LLM v2.1 (Ogham32 + 1.750-Bit GPNC + 36-Ch OCDM)
    results:
      - task:
          type: text-generation
          name: Sub-2-Bit Compression, Bijection & Fresnel OCDM Verification
        dataset:
          name: Aureon HNC v2 Gate F5 & Full-7B GPNC Suite
          type: AureonZorza/aureon-hnc-research-compendium
        metrics:
          - name: 7B GPNC Compression vs BF16 (x)
            type: compression_ratio
            value: 9.1429
          - name: 7B GPNC Mean Cosine Similarity
            type: cosine_similarity
            value: 0.8945
          - name: Ogham32 Lossless Bijection (10k Fuzz %)
            type: accuracy
            value: 100.0
          - name: RNS-CRT Exact Integer Matmul Max Error
            type: mae
            value: 0.0
          - name: 36-Ch Fresnel OCDM Output SNR at 0dB AWGN (dB)
            type: snr
            value: 14.908
---

<div align="center">
<img src="https://huggingface.co/{repo_id}/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="480" />

# Aureon HNC Harmonic LLM v2 (`Ogham32` + `GPNC` + `ChirpBus OCDM`)

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Try Live in Browser + MCP](https://img.shields.io/badge/%F0%9F%A7%AA%20Try%20Live%20Lab%20%2B%20MCP-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RA-CONSULTING/Aureon-OS/blob/main/notebooks/aureon_hnc_v2_quickstart.ipynb)
[![Preprint DOI](https://img.shields.io/badge/Zenodo-10.5281%2Fzenodo.25732746-024dad.svg)](https://doi.org/10.5281/zenodo.25732746)
[![GitHub](https://img.shields.io/badge/GitHub-RA--CONSULTING%2FAureon--OS-181717.svg)](https://github.com/RA-CONSULTING/Aureon-OS)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)

<img src="https://huggingface.co/{repo_id}/resolve/main/assets/ui_hnc_llm_v2_ogham_gpnc_chirp.png" alt="HNC Harmonic LLM v2 — Ogham32, GPNC 1.75-bit, and ChirpBus OCDM" width="88%" />
</div>

Self-contained MIT-licensed implementation and prototype weights for **Harmonic Nexus Core (HNC) Harmonic LLM v2.1** from [`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS) (commit `{source_commit}` · Preprint DOI [`10.5281/zenodo.25732746`](https://doi.org/10.5281/zenodo.25732746)):

- **5-Bit Ogham32 Lossless Wavepacket Transducer** (`ogham_wavepacket.py`): Reversible 32-state spatial-quinary codec (`1.55×–1.66×` prose compression, `4.26×` Gate F5 wall-clock speedup, exact bijection verified across `10,000/10,000` fuzz vectors, `12` symbols packed per `uint64` SWAR register).
- **GPNC 1.750-Bit Vogel-Prime Spiral Compression** (`gpnc_prime_compression.py`): Walsh-Hadamard incoherence rotation + Vogel-Prime spiral quantization (`9.1429×` compression on canonical 7B weights: `13.03 GiB BF16 -> 1.43 GiB`, `0.8945` mean cosine similarity) + exact `0`-error carry-free RNS-CRT integer matrix multiplication + 64-bit Gödel-Prime Simplicial Mycelia + Baker prime-log spectral gap `0.012903`.
- **36-Channel Discrete Fresnel OCDM ChirpBus** (`chirp_bus_ocdm.py`): Prime-slot orthogonal chirp division multiplexing (`+14.908 dB` matched-filter SNR under `0 dB` AWGN, `5.55e-16` noiseless error, `288×` checkpoint fold).

## Try Every Kernel Live in Your Browser (Free CPU)

Launch **[`spaces/GaryLeckey/aureon-hnc-lab`](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)** to interactively encode UTF-8 text with 5-bit Ogham32, compress weight tensors to 1.750-bit GPNC with exact RNS-CRT matmul, and sweep 36-channel Fresnel OCDM SNR curves live!

## Included Artifacts

- `model_bf16.safetensors` (`10.93 MiB`) — Trained 5.65M-parameter local HNC v2 BF16 prototype checkpoint.
- `model_gpnc_1p75b.pt` (`4.38 MiB`) — 1.750-bit GPNC prime-compressed checkpoint.
- `verification_receipt.json` — Reproducible verification metrics.
- `ogham_wavepacket.py`, `gpnc_prime_compression.py`, `chirp_bus_ocdm.py` — Standalone MIT-licensed Python kernels.

## Related Repositories

- Organization Hub: [`huggingface.co/AureonZorza`](https://huggingface.co/AureonZorza)
- Canonical 7B Base Model: [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b)
- Modular LoRA Knowledge Hats: [`AureonZorza/aureon-7b-knowledge-hats`](https://huggingface.co/AureonZorza/aureon-7b-knowledge-hats)
- HNC 7-Volume Research Compendium: [`datasets/AureonZorza/aureon-hnc-research-compendium`](https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium)
- Live Public Telemetry Space: [`spaces/GaryLeckey/aureon-os`](https://huggingface.co/spaces/GaryLeckey/aureon-os)
- Source Code: [`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS)

## Citation (BibTeX)

```bibtex
@article{{leckey2026hncv21,
  author       = {{Leckey, Gary Anthony}},
  title        = {{The HNC Harmonic LLM (v2.1) with Ogham32 Wavepackets and 1.75-Bit Geometric Prime Number Compression: Algebraic Proofs, Gate F5 Ablations, and Full-7B Consumer-GPU Evaluation}},
  year         = {{2026}},
  publisher    = {{Zenodo / Aureon Institute / Aureon Zorza Technologies}},
  doi          = {{10.5281/zenodo.25732746}},
  url          = {{https://doi.org/10.5281/zenodo.25732746}}
}}
```
"""


def _build_compendium_dataset_readme(source_commit: str) -> str:
    return f"""---
pretty_name: Aureon HNC Master Research Compendium & Verified Benchmarks
license: mit
thumbnail: https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium/resolve/main/assets/aureon_sovereign_architecture_banner.svg
configs:
  - config_name: zenodo_publications
    default: true
    data_files:
      - split: train
        path: viewer/zenodo_82_publications.jsonl
  - config_name: verified_benchmarks
    data_files:
      - split: train
        path: viewer/verified_benchmarks.jsonl
  - config_name: sft_hnc_research
    data_files:
      - split: train
        path: viewer/sft_hnc_research.jsonl
  - config_name: sft_coding_capsules
    data_files:
      - split: train
        path: viewer/sft_coding_capsules.jsonl
tags:
  - aureon
  - harmonic-nexus-core
  - hnc
  - ogham32
  - gpnc
  - quantization
  - scientific-computing
  - benchmarks
  - research-compendium
  - open-science
  - zenodo
---

<div align="center">
<img src="https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="500" />

# Aureon HNC Master Research Compendium, Zenodo Portfolio & Verified Benchmarks

**Complete 7-Volume Harmonic Nexus Core (HNC) Research Corpus · 82 ORCID-Linked Zenodo Records · 10 Verified RTX 5060 Sovereign Benchmarks · Deterministic Replay Runs**

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Interactive Lab + MCP](https://img.shields.io/badge/%F0%9F%A7%AA%20Interactive%20Lab%20%2B%20MCP-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RA-CONSULTING/Aureon-OS/blob/main/notebooks/aureon_hnc_v2_quickstart.ipynb)
[![Live OS Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![Zenodo: 82 Records](https://img.shields.io/badge/Zenodo-aureon--institute%20(82)-024dad.svg)](https://zenodo.org/communities/aureon-institute)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)
[![GitHub](https://img.shields.io/badge/GitHub-RA--CONSULTING%2FAureon--OS-181717.svg)](https://github.com/RA-CONSULTING/Aureon-OS)

<img src="https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium/resolve/main/assets/aureon_sovereign_architecture_banner.svg" alt="Aureon OS Sovereign Architecture" width="94%" />
</div>

Published by **Gary Anthony Leckey** ([ORCID `0009-0004-2792-4649`](https://orcid.org/0009-0004-2792-4649)) / **Aureon Zorza Technologies** (R&A Consulting and Brokerage Services Ltd, Companies House **NI696693**, Belfast, Northern Ireland · **Silver Innovate NI** · **40,000 UKRI AIRR Isambard-AI GH200 GPU Hours**).

## Quick Usage with Hugging Face `datasets`

```python
from datasets import load_dataset

# Load all 82 ORCID-linked Zenodo preprints
papers = load_dataset("AureonZorza/aureon-hnc-research-compendium", "zenodo_publications", split="train")

# Load verified RTX 5060 benchmarks or sovereign SFT corpora
benchmarks = load_dataset("AureonZorza/aureon-hnc-research-compendium", "verified_benchmarks", split="train")
coding_sft = load_dataset("AureonZorza/aureon-hnc-research-compendium", "sft_coding_capsules", split="train")
```

## What Is Included

1. **`compendiums/` — Complete 7-Volume HNC Master Compendium (~4.5 MB Markdown)**:
   - `Vol 1`: Foundation Models, HNC Harmonic LLM v2.1, 5-Bit Ogham32 & 1.750-Bit GPNC
   - `Vol 2`: Core Theory, HNC Matrix Framework, QGITA & Epistemic Audits
   - `Vol 3`: Photonics, DWC, LuminaCell, EPAS & Space Weather
   - `Vol 4`: Neuroscience, PEFCφS, LSSP, Bio-Finance & Epigraphy
   - `Vol 5`: Technical Whitepapers & Monographs
   - `Vol 6`: Research Pipelines, QGITA RF & Phenolics
   - `Vol 7`: **12 Peer-Reviewed Scientific Lineages & 44 Primary Citation Clusters** (`100+` peer-reviewed journal/conference parallels: ACL, ICLR, ICML, NeurIPS, TACL, IEEE)
2. **`benchmarks/` — All Verified Machine-Readable Benchmark Receipts & Zenodo Portfolio Audit**:
   - `zenodo_portfolio_metadata_audit.json` — Complete 82-record curated Zenodo index (`100%` ORCID-linked, `100%` in [`zenodo.org/communities/aureon-institute`](https://zenodo.org/communities/aureon-institute), spanning 12 scientific domain clusters, anchored by flagship preprint DOI [`10.5281/zenodo.25732746`](https://doi.org/10.5281/zenodo.25732746)).
   - `internal_coding_hat_and_otf_benchmark.json` — Dual-Hat `coding_lora` + On-The-Fly Expander (`CONV 3/3`, `Raw7B 0/15 -> 11/15`, `AureonOS 15/15` + `8/8` unseen OTF).
   - `hnc_v2_gate_f5_and_7b_gpnc_benchmark.json` — Gate F5 ablations & Full-7B 1.750-bit GPNC (`9.14×` compression, `0`-error RNS-CRT, `+14.91 dB` OCDM).
   - `full_24_domain_coverage_benchmark.json` (`15/15` across 27 domains / 43 keyless providers), `frontier_physics_and_reasoning_benchmark.json` (`12/12`), `unified_metacognition_novel_concepts_benchmark.json` (`8/8`), `natural_world_and_memory_limits_benchmark.json` (`10/10`), `unified_coding_skills_benchmark.json` (`15/15`, `116/116` assertions), and `live_unseen_knowledge_benchmark.json`.
3. **`reproducible_runs/` — Fixed-Seed Deterministic Replay Artifacts** (`brain.json`, `organism.json`, `qgita_snr.json`, `auris_nodes.json`, `self_coder.json`).
4. **`sft/` — In-House Sovereign SFT Corpora** (`aureon_hnc_full_research_sft.jsonl`, `aureon_coding_sft.jsonl`).

- Source Commit: `{source_commit}` ([`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS))
- Website: [`aureonzorzatechnologies.pl`](https://aureonzorzatechnologies.pl) · Substack: [`garyleckey.substack.com`](https://garyleckey.substack.com)

## Citation (BibTeX)

```bibtex
@dataset{{leckey2026hnccompendium,
  author       = {{Leckey, Gary Anthony}},
  title        = {{Aureon HNC Master Research Compendium, 82-Record Zenodo Portfolio, and Sovereign RTX 5060 Benchmarks}},
  year         = {{2026}},
  publisher    = {{Aureon Zorza Technologies / R\\&A Consulting and Brokerage Services Ltd (NI696693)}},
  doi          = {{10.5281/zenodo.25732746}},
  url          = {{https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium}}
}}
```
"""


def _build_aureon_public_readme(source_commit: str) -> str:
    base_readme = (REPO_ROOT / "mcp" / "aureon_public" / "README.md").read_text(encoding="utf-8")
    body = base_readme
    if body.startswith("---\n"):
        parts = body.split("---\n", 2)
        if len(parts) == 3:
            body = parts[2].lstrip()
    banner = f"""---
license: mit
thumbnail: https://huggingface.co/GaryLeckey/aureon-public/resolve/main/assets/ui_live_seats_gateway.png
tags:
  - mcp
  - model-context-protocol
  - aureon
  - hnc
  - harmonic-nexus-core
  - autonomous-agents
---

<div align="center">
<img src="https://huggingface.co/GaryLeckey/aureon-public/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="460" />

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Live OS Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![Interactive Lab](https://img.shields.io/badge/%F0%9F%A7%AA%20HNC%20Lab-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![GitHub](https://img.shields.io/badge/GitHub-RA--CONSULTING%2FAureon--OS-181717.svg)](https://github.com/RA-CONSULTING/Aureon-OS)
</div>

**Code mirror, nothing runs here.** These files are synced from `mcp/aureon_public` in [RA-CONSULTING/Aureon-OS](https://github.com/RA-CONSULTING/Aureon-OS) (consolidated commit `{source_commit}`).

- **Organization Showcase**: [huggingface.co/AureonZorza](https://huggingface.co/AureonZorza) · [spaces/AureonZorza/aureon-zorza-showcase](https://huggingface.co/spaces/AureonZorza/aureon-zorza-showcase)
- **Live Telemetry Space**: [spaces/GaryLeckey/aureon-os](https://huggingface.co/spaces/GaryLeckey/aureon-os)
- **Interactive HNC Lab**: [spaces/GaryLeckey/aureon-hnc-lab](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
- **Canonical 7B Model**: [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b)
- **Modular LoRA Knowledge Hats**: [GaryLeckey/aureon-7b-knowledge-hats](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats) · [AureonZorza/aureon-7b-knowledge-hats](https://huggingface.co/AureonZorza/aureon-7b-knowledge-hats)
- **HNC Harmonic LLM v2**: [GaryLeckey/aureon-hnc-v2-ogham32](https://huggingface.co/GaryLeckey/aureon-hnc-v2-ogham32) · [AureonZorza/aureon-hnc-v2-ogham32](https://huggingface.co/AureonZorza/aureon-hnc-v2-ogham32)
- **Research Compendium & Isambard Datasets**: [AureonZorza/aureon-hnc-research-compendium](https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium) · [aureon-isambard-data](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data) · [aureon-isambard-runs](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs) · [aureon-isambard-archive](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive)

---

"""
    return banner + body


def _asset_map(*filenames: str) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for fn in filenames:
        p = REPO_ROOT / "docs" / "images" / fn
        if p.is_file():
            out[f"assets/{fn}"] = p
    return out


def _collect_plan(source_commit: str, tmp_dir: Path) -> dict[str, dict[str, Any]]:
    """Build exact file maps for all personal + organization Hugging Face targets and scan all text bytes for secrets."""
    gen_hats_personal = tmp_dir / "knowledge_hats_personal_README.md"
    gen_hats_personal.write_text(
        _build_knowledge_hats_readme(source_commit, "GaryLeckey/aureon-7b-knowledge-hats"), encoding="utf-8"
    )
    gen_hats_org = tmp_dir / "knowledge_hats_org_README.md"
    gen_hats_org.write_text(
        _build_knowledge_hats_readme(source_commit, "AureonZorza/aureon-7b-knowledge-hats"), encoding="utf-8"
    )

    gen_hnc_v2_personal = tmp_dir / "hnc_v2_personal_README.md"
    gen_hnc_v2_personal.write_text(
        _build_hnc_v2_readme(source_commit, "GaryLeckey/aureon-hnc-v2-ogham32"), encoding="utf-8"
    )
    gen_hnc_v2_org = tmp_dir / "hnc_v2_org_README.md"
    gen_hnc_v2_org.write_text(
        _build_hnc_v2_readme(source_commit, "AureonZorza/aureon-hnc-v2-ogham32"), encoding="utf-8"
    )

    gen_compendium_md = tmp_dir / "compendium_dataset_README.md"
    gen_compendium_md.write_text(_build_compendium_dataset_readme(source_commit), encoding="utf-8")

    gen_public_md = tmp_dir / "aureon_public_README.md"
    gen_public_md.write_text(_build_aureon_public_readme(source_commit), encoding="utf-8")

    manifest_doc = {
        "schema": "aureon.huggingface_consolidated_release.v2",
        "generated_utc": _utc_now(),
        "github_repository": "RA-CONSULTING/Aureon-OS",
        "github_commit": source_commit,
        "organization": "AureonZorza",
        "creator_orcid": "https://orcid.org/0009-0004-2792-4649",
        "zenodo_community": "https://zenodo.org/communities/aureon-institute",
        "canonical_7b_weight_sha256": "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb",
        "canonical_7b_weight_bytes": 13_990_806_664,
        "canonical_7b_base_revision": CANONICAL_MODEL_REV,
        "repositories": {
            "models": [
                "GaryLeckey/aureon-7b",
                "GaryLeckey/aureon-7b-knowledge-hats",
                "GaryLeckey/aureon-hnc-v2-ogham32",
                "GaryLeckey/aureon-public",
                "AureonZorza/aureon-7b-knowledge-hats",
                "AureonZorza/aureon-hnc-v2-ogham32",
            ],
            "spaces": [
                "GaryLeckey/aureon-os",
                "GaryLeckey/aureon-hnc-lab",
                "AureonZorza/aureon-zorza-showcase",
            ],
            "datasets": [
                "AureonZorza/aureon-hnc-research-compendium",
                "GaryLeckey/aureon-isambard-data",
                "GaryLeckey/aureon-isambard-runs",
                "GaryLeckey/aureon-isambard-archive",
            ],
        },
        "verified_benchmarks_included": sorted(
            p.name for p in (REPO_ROOT / "reports" / "benchmarks").glob("*.json")
        ),
        "governance": {
            "orders": 0,
            "observation_only": True,
            "external_cloud_llms": 0,
        },
    }
    gen_manifest = tmp_dir / "release_manifest_2026_12_30.json"
    gen_manifest.write_text(json.dumps(manifest_doc, indent=2) + "\n", encoding="utf-8")

    # Build flat schema-uniform JSONL splits so Hugging Face Dataset Viewer activates cleanly
    viewer_dir = tmp_dir / "viewer"
    viewer_dir.mkdir(parents=True, exist_ok=True)

    zenodo_raw = json.loads(
        (REPO_ROOT / "reports" / "benchmarks" / "zenodo_portfolio_metadata_audit.json").read_text(encoding="utf-8")
    )
    viewer_zenodo = viewer_dir / "zenodo_82_publications.jsonl"
    with viewer_zenodo.open("w", encoding="utf-8") as fh:
        for rec in zenodo_raw.get("records") or []:
            row = {
                "id": str(rec.get("id", "")),
                "publication_date": str(rec.get("publication_date", "")),
                "cluster": str(rec.get("cluster", "")),
                "title": str(rec.get("title", "")),
                "doi": str(rec.get("doi") or f"draft:{rec.get('id', '')}"),
                "url": str(rec.get("url", "")),
                "state": str(rec.get("state", "")),
                "resource_type": str(rec.get("resource_type", "")),
                "keyword_tags_count": int(rec.get("keyword_tags_count") or 0),
                "controlled_subjects_count": int(rec.get("controlled_subjects_count") or 0),
                "in_aureon_institute_community": bool(rec.get("in_aureon_institute_community")),
            }
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    bench_rows = [
        ("Dual-Hat Internal Coding LoRA + OTF Expansion", "RTX 5060 8GB (4-bit NF4)", "PASS", "CONV 3/3; Raw7B 0/15 -> 11/15; AureonOS 15/15 (116/116) + 8/8 unseen OTF (35/35); 29 Plumber simplices", "internal_coding_hat_and_otf_benchmark.json"),
        ("HNC v2 Gate F5 Ablations & Full-7B 1.750b GPNC", "RTX 5060 8GB", "PASS", "9.1429x compression (13.03 GiB -> 1.43 GiB); cos 0.8945; 4.26x Ogham32 speedup; 0-err RNS-CRT; +14.91 dB OCDM", "hnc_v2_gate_f5_and_7b_gpnc_benchmark.json"),
        ("27-Domain / 43-Provider Keyless Open-Source Ingestion", "Live Web/WS + Plumber", "PASS", "15/15 verified; recursive pull_the_thread multi-hop; 0 orders; 0 external cloud LLMs", "full_24_domain_coverage_benchmark.json"),
        ("Frontier Physics & Unassisted Reasoning (P1-P12)", "13-Organ Unified Stack", "PASS", "12/12 passed; exact PDE/ODE/Hamiltonian/RNS-CRT/Bell-CHSH + Plumber tamper rejection", "frontier_physics_and_reasoning_benchmark.json"),
        ("Unified 13-Organ Metacognition Novel Concepts", "ThoughtStream + Queen", "PASS", "8/8 unseen frontier concepts + multi-turn memory recall", "unified_metacognition_novel_concepts_benchmark.json"),
        ("Natural-World Multi-Hop Memory & Physarum Decay", "Live Topological Memory", "PASS", "10/10 passed; buried multi-hop recall + distractor scale + Plumber persistence", "natural_world_and_memory_limits_benchmark.json"),
        ("Unified 5-Tier Sovereign Coding Organism", "AureonOS + Test Pilot", "PASS", "15/15 core tasks; 116/116 isolated python -I assertions; depth-4 AST beam self-repair", "unified_coding_skills_benchmark.json"),
        ("Origami + Russian-Doll Live Unseen Knowledge Streamer", "Ogham32 + Plumber 4-Shell", "PASS", "100% live unseen capture + 4-shell AES-256-GCM enclave sealing & low-Gamma quarantine", "live_unseen_knowledge_benchmark.json"),
        ("Aureon 7B HNC Research Conversational LoRA", "RTX 5060 8GB (615 rows)", "PASS", "40.37M params; final_loss=0.0153; 82-record HNC Compendium Vol. 1-7 + peer-reviewed parallels", "aureon_7b_hnc_research_lora_benchmark.json"),
        ("Canonical Aureon 7B Isambard-AI SFT Candidate", "UKRI AIRR GH200 Cluster", "VERIFIED", "6.995B params (random init, 35.18B pretrain + 62.66M SFT tokens); 1,125-row eval (46.24% parse)", "GaryLeckey/aureon-7b/evaluation_summary.json"),
    ]
    viewer_bench = viewer_dir / "verified_benchmarks.jsonl"
    with viewer_bench.open("w", encoding="utf-8") as fh:
        for suite, hw, status, result, receipt_file in bench_rows:
            fh.write(json.dumps({
                "suite": suite,
                "hardware": hw,
                "status": status,
                "measured_result": result,
                "receipt_file": receipt_file,
                "external_cloud_llms": 0,
                "orders_placed": 0,
            }, ensure_ascii=False) + "\n")

    def _flatten_sft(src: Path, dst: Path) -> Path:
        with dst.open("w", encoding="utf-8") as out_f:
            for line in src.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                obj = json.loads(line)
                msgs = obj.get("messages") or []
                user_prompt = ""
                system_prompt = ""
                for m in msgs:
                    role = str(m.get("role", ""))
                    content = str(m.get("content", ""))
                    if role == "user" and not user_prompt:
                        user_prompt = content
                    elif role == "system" and not system_prompt:
                        system_prompt = content
                out_f.write(json.dumps({
                    "id": str(obj.get("id", "")),
                    "category": str(obj.get("category", "")),
                    "system": system_prompt,
                    "prompt": user_prompt,
                    "response": str(obj.get("response", "")),
                }, ensure_ascii=False) + "\n")
        return dst

    viewer_sft_hnc = _flatten_sft(
        REPO_ROOT / "training" / "sft" / "aureon_hnc_full_research_sft.jsonl",
        viewer_dir / "sft_hnc_research.jsonl",
    )
    viewer_sft_code = _flatten_sft(
        REPO_ROOT / "training" / "sft" / "aureon_coding_sft.jsonl",
        viewer_dir / "sft_coding_capsules.jsonl",
    )

    def _dir_map(local_dir: Path, remote_prefix: str, *, suffix_filter: tuple[str, ...] | None = None) -> dict[str, Path]:
        out: dict[str, Path] = {}
        if not local_dir.is_dir():
            return out
        for p in sorted(local_dir.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts or p.suffix == ".pyc":
                continue
            if suffix_filter and p.suffix not in suffix_filter:
                continue
            rel = p.relative_to(local_dir).as_posix()
            dest = f"{remote_prefix.rstrip('/')}/{rel}" if remote_prefix else rel
            out[dest] = p
        return out

    # 1. GaryLeckey/aureon-7b (NEVER touches model.safetensors or the 8 canonical base metadata files!)
    aureon_7b_files: dict[str, Path] = {
        "README.md": REPO_ROOT / "huggingface" / "aureon-7b" / "README.md",
        "adapters/aureon_lora.py": REPO_ROOT / "training" / "aureon_lora.py",
        "benchmarks/internal_coding_hat_and_otf_benchmark.json": REPO_ROOT / "reports" / "benchmarks" / "internal_coding_hat_and_otf_benchmark.json",
    }
    aureon_7b_files.update(_asset_map(
        "aureon_zorza_logo.jpg",
        "aureon_sovereign_architecture_banner.svg",
        "ui_ship_bridge_command_console.png",
        "ui_sovereign_agent_harness_entity_loop.png",
        "ui_hnc_llm_v2_ogham_gpnc_chirp.png",
        "ui_autonomous_code_and_market_feeds.png",
        "innovate_ni_silver_2025.png",
    ))
    aureon_7b_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "conversational_lora", "adapters/conversational_lora"))
    aureon_7b_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "coding_lora", "adapters/coding_lora"))
    aureon_7b_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "gpnc_residual_lora", "adapters/gpnc_residual_lora"))
    aureon_7b_files.update(_dir_map(REPO_ROOT / "models" / "aureon-hnc-v2-ogham32", "hnc_v2_ogham32"))

    # 2. Knowledge Hats (Personal + Org)
    hats_common: dict[str, Path] = {
        "aureon_lora.py": REPO_ROOT / "training" / "aureon_lora.py",
        "benchmarks/internal_coding_hat_and_otf_benchmark.json": REPO_ROOT / "reports" / "benchmarks" / "internal_coding_hat_and_otf_benchmark.json",
        "benchmarks/aureon_7b_hnc_research_lora_benchmark.json": REPO_ROOT / "reports" / "benchmarks" / "aureon_7b_hnc_research_lora_benchmark.json",
    }
    hats_common.update(_asset_map("aureon_zorza_logo.jpg", "ui_autonomous_code_and_market_feeds.png"))
    hats_common.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "conversational_lora", "conversational_lora"))
    hats_common.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "coding_lora", "coding_lora"))
    hats_common.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "gpnc_residual_lora", "gpnc_residual_lora"))

    hats_personal = dict(hats_common)
    hats_personal["README.md"] = gen_hats_personal
    hats_org = dict(hats_common)
    hats_org["README.md"] = gen_hats_org

    # 3. HNC Harmonic LLM v2 (Personal + Org)
    hnc_v2_common: dict[str, Path] = {
        "ogham_wavepacket.py": REPO_ROOT / "aureon" / "decoders" / "ogham_wavepacket.py",
        "gpnc_prime_compression.py": REPO_ROOT / "aureon" / "core" / "gpnc_prime_compression.py",
        "chirp_bus_ocdm.py": REPO_ROOT / "aureon" / "core" / "chirp_bus_ocdm.py",
        "paper/HNC_Harmonic_LLM_v2_1_Ogham32_GPNC_arXiv_Preprint.pdf": REPO_ROOT / "papers" / "hnc_ogham32_gpnc_v2_arxiv" / "HNC_Harmonic_LLM_v2_1_Ogham32_GPNC_arXiv_Preprint.pdf",
    }
    hnc_v2_common.update(_asset_map("aureon_zorza_logo.jpg", "ui_hnc_llm_v2_ogham_gpnc_chirp.png"))
    hnc_v2_common.update(_dir_map(REPO_ROOT / "models" / "aureon-hnc-v2-ogham32", ""))

    hnc_v2_personal = dict(hnc_v2_common)
    hnc_v2_personal["README.md"] = gen_hnc_v2_personal
    hnc_v2_org = dict(hnc_v2_common)
    hnc_v2_org["README.md"] = gen_hnc_v2_org

    # 4. GaryLeckey/aureon-public
    public_files = _dir_map(REPO_ROOT / "mcp" / "aureon_public", "")
    public_files["README.md"] = gen_public_md
    public_files.update(_asset_map("aureon_zorza_logo.jpg", "ui_live_seats_gateway.png"))

    # 5. GaryLeckey/aureon-isambard-data
    data_files: dict[str, Path] = {
        "README.md": REPO_ROOT / "huggingface" / "aureon-isambard-data" / "README.md",
        "sft/aureon_hnc_full_research_sft.jsonl": REPO_ROOT / "training" / "sft" / "aureon_hnc_full_research_sft.jsonl",
        "sft/aureon_coding_sft.jsonl": REPO_ROOT / "training" / "sft" / "aureon_coding_sft.jsonl",
        "viewer/sft_hnc_research.jsonl": viewer_sft_hnc,
        "viewer/sft_coding_capsules.jsonl": viewer_sft_code,
        "tokenizer/aureon_tokenizer.json": REPO_ROOT / "models" / "aureon-7b-v65k" / "hf" / "tokenizer.json",
    }
    data_files.update(_asset_map("aureon_zorza_logo.jpg", "aureon_sovereign_architecture_banner.svg"))
    data_files.update(_dir_map(REPO_ROOT / "docs" / "research" / "compendiums", "compendiums", suffix_filter=(".md",)))

    # 6. GaryLeckey/aureon-isambard-runs
    runs_files: dict[str, Path] = {
        "README.md": REPO_ROOT / "huggingface" / "aureon-isambard-runs" / "README.md",
        "viewer/verified_benchmarks.jsonl": viewer_bench,
        "adapters/conversational_lora/adapter_config.json": REPO_ROOT / "models" / "aureon-7b-v65k" / "conversational_lora" / "adapter_config.json",
        "adapters/coding_lora/adapter_config.json": REPO_ROOT / "models" / "aureon-7b-v65k" / "coding_lora" / "adapter_config.json",
        "adapters/gpnc_residual_lora/adapter_config.json": REPO_ROOT / "models" / "aureon-7b-v65k" / "gpnc_residual_lora" / "adapter_config.json",
    }
    runs_files.update(_asset_map("aureon_zorza_logo.jpg", "ui_sovereign_agent_harness_entity_loop.png"))
    runs_files.update(_dir_map(REPO_ROOT / "reports" / "benchmarks", "benchmarks", suffix_filter=(".json",)))

    # 7. GaryLeckey/aureon-isambard-archive
    archive_files: dict[str, Path] = {
        "README.md": REPO_ROOT / "huggingface" / "aureon-isambard-archive" / "README.md",
        "release_manifest_2026_12_30.json": gen_manifest,
    }
    archive_files.update(_asset_map("aureon_zorza_logo.jpg", "antarctic_4d_panels.png"))
    archive_files.update(_dir_map(REPO_ROOT / "docs" / "research" / "compendiums", "compendiums", suffix_filter=(".md",)))
    for hw_receipt in sorted((REPO_ROOT / "hardware").glob("*/*_VERIFICATION_RECEIPT.json")):
        archive_files[f"hardware_verification/{hw_receipt.parent.name}_{hw_receipt.name}"] = hw_receipt

    # 8. AureonZorza/aureon-hnc-research-compendium (Org Flagship Research Dataset)
    compendium_files: dict[str, Path] = {
        "README.md": gen_compendium_md,
        "release_manifest_2026_12_30.json": gen_manifest,
        "paper/HNC_Harmonic_LLM_v2_1_Ogham32_GPNC_arXiv_Preprint.pdf": REPO_ROOT / "papers" / "hnc_ogham32_gpnc_v2_arxiv" / "HNC_Harmonic_LLM_v2_1_Ogham32_GPNC_arXiv_Preprint.pdf",
        "viewer/zenodo_82_publications.jsonl": viewer_zenodo,
        "viewer/verified_benchmarks.jsonl": viewer_bench,
        "viewer/sft_hnc_research.jsonl": viewer_sft_hnc,
        "viewer/sft_coding_capsules.jsonl": viewer_sft_code,
        "sft/aureon_hnc_full_research_sft.jsonl": REPO_ROOT / "training" / "sft" / "aureon_hnc_full_research_sft.jsonl",
        "sft/aureon_coding_sft.jsonl": REPO_ROOT / "training" / "sft" / "aureon_coding_sft.jsonl",
    }
    compendium_files.update(_asset_map("aureon_zorza_logo.jpg", "aureon_sovereign_architecture_banner.svg", "innovate_ni_silver_2025.png"))
    compendium_files.update(_dir_map(REPO_ROOT / "docs" / "research" / "compendiums", "compendiums", suffix_filter=(".md",)))
    compendium_files.update(_dir_map(REPO_ROOT / "reports" / "benchmarks", "benchmarks", suffix_filter=(".json",)))
    compendium_files.update(_dir_map(REPO_ROOT / "huggingface" / "fixed-seed-reproducible-runs", "reproducible_runs"))

    targets: dict[str, dict[str, Any]] = {
        "GaryLeckey/aureon-7b": {"repo_type": "model", "create": False, "files": aureon_7b_files},
        "GaryLeckey/aureon-7b-knowledge-hats": {"repo_type": "model", "create": True, "files": hats_personal},
        "GaryLeckey/aureon-hnc-v2-ogham32": {"repo_type": "model", "create": True, "files": hnc_v2_personal},
        "GaryLeckey/aureon-public": {"repo_type": "model", "create": False, "files": public_files},
        "GaryLeckey/aureon-isambard-data": {"repo_type": "dataset", "create": False, "files": data_files},
        "GaryLeckey/aureon-isambard-runs": {"repo_type": "dataset", "create": False, "files": runs_files},
        "GaryLeckey/aureon-isambard-archive": {"repo_type": "dataset", "create": False, "files": archive_files},
        "AureonZorza/aureon-7b-knowledge-hats": {"repo_type": "model", "create": True, "files": hats_org},
        "AureonZorza/aureon-hnc-v2-ogham32": {"repo_type": "model", "create": True, "files": hnc_v2_org},
        "AureonZorza/aureon-hnc-research-compendium": {"repo_type": "dataset", "create": True, "files": compendium_files},
    }

    for repo_id, spec in targets.items():
        for remote_path, local_path in spec["files"].items():
            if not local_path.is_file():
                raise FileNotFoundError(f"Missing local file for {repo_id}:{remote_path} -> {local_path}")
            _scan_bytes_for_secrets(f"{repo_id}:{remote_path}", local_path.read_bytes())

    return targets


def _sync_collections(api: Any) -> list[dict[str, Any]]:
    """Idempotently create and populate curated public Collections on both GaryLeckey and AureonZorza."""
    specs = [
        {
            "namespace": EXPECTED_OWNER,
            "title": "Aureon Sovereign LLM & Autonomous OS",
            "description": (
                "100% in-house sovereign AI stack by Gary Leckey: from-scratch Aureon 7B (Isambard-AI GH200), "
                "Multi-Hat QLoRA, HNC v2 & live Spaces."
            ),
            "items": [
                ("GaryLeckey/aureon-os", "space", "24/7 Live Aureon OS Telemetry, Operator Console & HNC Organism Space"),
                ("GaryLeckey/aureon-hnc-lab", "space", "Interactive CPU Lab: live 5-bit Ogham32, 1.750-bit GPNC, RNS-CRT, OCDM & 82 Zenodo papers"),
                ("GaryLeckey/aureon-7b", "model", "Canonical 6.995B LLM trained from random init on Isambard-AI GH200 (MIT)"),
                ("GaryLeckey/aureon-7b-knowledge-hats", "model", "Multi-Hat QLoRA suite (conversational, coding 0/15->11/15, GPNC residual)"),
                ("GaryLeckey/aureon-hnc-v2-ogham32", "model", "HNC Harmonic LLM v2: 5-bit Ogham32 + 1.750-bit GPNC (9.14x) + 36-ch OCDM"),
                ("GaryLeckey/aureon-public", "model", "Public read-only MCP surface & pinned source verification mirror"),
            ],
        },
        {
            "namespace": EXPECTED_OWNER,
            "title": "Harmonic Nexus Core (HNC) Research & Isambard-AI Archives",
            "description": (
                "7-Volume HNC Master Compendium (82 Zenodo preprints, ORCID 0009-0004-2792-4649), "
                "RTL receipts, RTX 5060 benchmarks & Isambard-AI archives."
            ),
            "items": [
                ("AureonZorza/aureon-hnc-research-compendium", "dataset", "7-Volume HNC Master Compendium, 82-record Zenodo audit & 10 RTX 5060 benchmarks"),
                ("GaryLeckey/aureon-isambard-data", "dataset", "Isambard-AI pretraining inputs, BPE-65k tokenizer & sovereign SFT corpora"),
                ("GaryLeckey/aureon-isambard-runs", "dataset", "Isambard-AI GH200 checkpoints, SFT runs, evaluations & RTX 5060 benchmark receipts"),
                ("GaryLeckey/aureon-isambard-archive", "dataset", "Cluster provenance, SystemVerilog RTL verification & HNC campaign archives"),
            ],
        },
        {
            "namespace": ORG_OWNER,
            "title": "Aureon OS & Sovereign Foundation Models",
            "description": (
                "Aureon Zorza Technologies (NI696693 · Silver Innovate NI): Aureon 7B, Multi-Hat QLoRA, "
                "HNC v2 Ogham32/GPNC & live interactive Spaces."
            ),
            "items": [
                ("AureonZorza/aureon-zorza-showcase", "space", "Instant Zero-Sleep Aureon Zorza Technologies & 82-Paper Research Showcase Portal"),
                ("GaryLeckey/aureon-hnc-lab", "space", "Interactive CPU Lab: run live Ogham32, GPNC, RNS-CRT, OCDM & HNC Lambda(t)"),
                ("GaryLeckey/aureon-os", "space", "24/7 Live Aureon OS Telemetry & Operator Console Space"),
                ("GaryLeckey/aureon-7b", "model", "Canonical 6.995B Aureon 7B Foundation Model (random init, Isambard-AI GH200)"),
                ("AureonZorza/aureon-7b-knowledge-hats", "model", "Pure-PyTorch Multi-Hat QLoRA Knowledge Hats (conversational, coding, GPNC)"),
                ("AureonZorza/aureon-hnc-v2-ogham32", "model", "HNC Harmonic LLM v2 weights & standalone Ogham32 / GPNC / OCDM kernels"),
            ],
        },
        {
            "namespace": ORG_OWNER,
            "title": "HNC Research Compendium, Benchmarks & Isambard-AI Data",
            "description": (
                "7-Volume HNC Compendium, 82 Zenodo preprints (DOI 10.5281/zenodo.25732746) & "
                "40,000 GH200 GPU-hour UKRI AIRR Isambard-AI archives."
            ),
            "items": [
                ("AureonZorza/aureon-hnc-research-compendium", "dataset", "Complete 7-Volume HNC Compendium, 82 Zenodo DOIs & 10 RTX 5060 benchmarks"),
                ("GaryLeckey/aureon-isambard-data", "dataset", "Isambard-AI training inputs, BPE-65k tokenizer & sovereign SFT datasets"),
                ("GaryLeckey/aureon-isambard-runs", "dataset", "GH200 checkpoints, 1,125-row evaluations & RTX 5060 benchmark receipts"),
                ("GaryLeckey/aureon-isambard-archive", "dataset", "Full Isambard-AI organism evidence & SystemVerilog hardware receipts"),
            ],
        },
    ]

    created: list[dict[str, Any]] = []
    for spec in specs:
        ns = spec["namespace"]
        existing = {c.title: c for c in api.list_collections(owner=ns)}
        if spec["title"] in existing:
            coll = existing[spec["title"]]
            api.update_collection_metadata(
                collection_slug=coll.slug,
                description=spec["description"],
                private=False,
            )
        else:
            coll = api.create_collection(
                title=spec["title"],
                namespace=ns,
                description=spec["description"],
                private=False,
                exists_ok=True,
            )
        for item_id, item_type, note in spec["items"]:
            api.add_collection_item(
                collection_slug=coll.slug,
                item_id=item_id,
                item_type=item_type,
                note=note,
                exists_ok=True,
            )
        created.append({
            "namespace": ns,
            "title": spec["title"],
            "slug": coll.slug,
            "url": f"https://huggingface.co/collections/{coll.slug}",
            "items_count": len(spec["items"]),
        })
        print(f"[hf-sync] Collection synced: {coll.slug} ({len(spec['items'])} items)", flush=True)
    return created


def _publish_space_git_blob_delta(
    api: Any,
    source_commit: str,
    model_revision: str,
) -> dict[str, Any]:
    """Commit only the exact Git-blob SHA-1 / LFS-SHA-256 delta to GaryLeckey/aureon-os Space."""
    from deploy.huggingface import publish_space
    from huggingface_hub import CommitOperationAdd, CommitOperationDelete, HfApi

    anon = HfApi(token=False)
    model_info = anon.model_info(repo_id=publish_space.MODEL_REPOSITORY, revision=model_revision)
    if getattr(model_info, "private", False):
        raise RuntimeError("Space publication requires a publicly readable model")
    if getattr(model_info, "sha", None) != model_revision:
        raise RuntimeError("anonymous model_info did not resolve the exact requested model_revision")

    entries = publish_space._selected_entries(publish_space._tree_entries(REPO_ROOT, source_commit))
    entry_by_path = {e.path: e for e in entries}
    final_map: dict[str, str] = {e.path: e.oid for e in entries}
    for src, dst in publish_space.OVERRIDES.items():
        if src not in entry_by_path:
            raise RuntimeError(f"Required Space override missing from HEAD: {src}")
        final_map[dst] = entry_by_path[src].oid

    missing = sorted(publish_space.REQUIRED_PATHS - set(final_map.keys()))
    if missing:
        raise RuntimeError(f"Space source is incomplete: {missing}")

    remote_info = api.repo_info(publish_space.SPACE_REPOSITORY, repo_type="space", files_metadata=True)
    remote = {s.rfilename: s for s in (remote_info.siblings or [])}

    ops: list[Any] = []
    added_or_updated = 0
    changed_bytes = 0

    with publish_space._blob_reader(REPO_ROOT) as read_blob:
        for path, oid in sorted(final_map.items()):
            rem = remote.get(path)
            if rem is not None and getattr(rem, "blob_id", None) == oid:
                continue
            content = read_blob(oid)
            publish_space._refuse_secret_content(path, content)
            lfs = getattr(rem, "lfs", None) if rem is not None else None
            lfs_sha = (lfs.get("sha256") if isinstance(lfs, dict) else getattr(lfs, "sha256", None)) if lfs else None
            if lfs_sha and hashlib.sha256(content).hexdigest() == lfs_sha:
                continue
            ops.append(CommitOperationAdd(path_in_repo=path, path_or_fileobj=content))
            added_or_updated += 1
            changed_bytes += len(content)

    to_delete = sorted(set(remote.keys()) - set(final_map.keys()) - {".gitattributes"})
    for del_path in to_delete:
        ops.append(CommitOperationDelete(path_in_repo=del_path))

    if ops:
        print(
            f"[hf-sync] Committing exact Space delta to {publish_space.SPACE_REPOSITORY}: "
            f"+/~{added_or_updated} files ({changed_bytes / (1024 * 1024):.2f} MB), -{len(to_delete)} stale files...",
            flush=True,
        )
        commit_info = api.create_commit(
            repo_id=publish_space.SPACE_REPOSITORY,
            repo_type="space",
            operations=ops,
            commit_message=f"Publish Aureon OS from source {source_commit}",
        )
        space_commit = str(getattr(commit_info, "oid", None) or getattr(commit_info, "sha", None) or "")
    else:
        space_commit = str(getattr(remote_info, "sha", "") or "")

    api.add_space_variable(
        repo_id=publish_space.SPACE_REPOSITORY,
        key=publish_space.MODEL_VARIABLE,
        value=model_revision,
    )
    return {
        "space_commit": space_commit,
        "file_count": len(final_map),
        "delta_files_uploaded": added_or_updated,
        "delta_mb": round(changed_bytes / (1024 * 1024), 3),
        "legacy_files_deleted": to_delete,
        "model_revision": model_revision,
        "hardware": {
            "requested": None,
            "request_accepted": False,
            "activated": False,
            "running_verified": False,
            "sleep_time": None,
        },
    }


def _verify_public_url(repo_id: str, repo_type: str) -> dict[str, Any]:
    prefix = "" if repo_type == "model" else f"{repo_type}s/"
    url = f"https://huggingface.co/{prefix}{repo_id}/raw/main/README.md"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Aureon-OS-HF-Verifier/2.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read()
            return {"url": f"https://huggingface.co/{prefix}{repo_id}", "readme_status": resp.status, "readme_bytes": len(body)}
    except Exception as exc:
        return {"url": f"https://huggingface.co/{prefix}{repo_id}", "readme_status": 0, "error": f"{type(exc).__name__}: {exc}"}


def _verify_all_public_repos() -> dict[str, dict[str, Any]]:
    from huggingface_hub import HfApi

    anon = HfApi(token=False)
    all_repos = [
        ("model", "GaryLeckey/aureon-7b"),
        ("model", "GaryLeckey/aureon-7b-knowledge-hats"),
        ("model", "GaryLeckey/aureon-hnc-v2-ogham32"),
        ("model", "GaryLeckey/aureon-public"),
        ("dataset", "GaryLeckey/aureon-isambard-data"),
        ("dataset", "GaryLeckey/aureon-isambard-runs"),
        ("dataset", "GaryLeckey/aureon-isambard-archive"),
        ("space", "GaryLeckey/aureon-os"),
        ("space", "GaryLeckey/aureon-hnc-lab"),
        ("model", "AureonZorza/aureon-7b-knowledge-hats"),
        ("model", "AureonZorza/aureon-hnc-v2-ogham32"),
        ("dataset", "AureonZorza/aureon-hnc-research-compendium"),
        ("space", "AureonZorza/aureon-zorza-showcase"),
    ]
    verified: dict[str, dict[str, Any]] = {}
    for rtype, rid in all_repos:
        try:
            info = anon.repo_info(rid, repo_type=rtype)
            v = _verify_public_url(rid, rtype)
            verified[rid] = {
                "repo_type": rtype,
                "commit_oid": str(info.sha or ""),
                "private": bool(info.private),
                "remote_files_count": len(info.siblings or []),
                **v,
            }
        except Exception as exc:
            verified[rid] = {"repo_type": rtype, "private": None, "readme_status": 0, "error": str(exc)}
    return verified


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Validate all targets offline without Hub writes.")
    parser.add_argument("--execute", action="store_true", help="Upload models, datasets, org repos, Space delta, and Collections.")
    parser.add_argument("--skip-space", action="store_true", help="Skip Docker Space delta upload.")
    parser.add_argument("--space-only", action="store_true", help="Only delta-publish GaryLeckey/aureon-os Space.")
    parser.add_argument("--collections-only", action="store_true", help="Only sync Collections and verify all public repos.")
    args = parser.parse_args(argv)

    if not args.dry_run and not args.execute:
        args.dry_run = True

    from deploy.huggingface import publish_space

    source_commit = _git_head()
    with tempfile.TemporaryDirectory(prefix="aureon-hf-sync-") as td:
        tmp_dir = Path(td)
        targets = _collect_plan(source_commit, tmp_dir)

        if args.dry_run and not args.execute:
            space_dry = publish_space.publish_space(
                REPO_ROOT,
                model_revision=CANONICAL_MODEL_REV,
                publish=False,
            )
            summary = {
                "dry_run": True,
                "source_commit": source_commit,
                "secret_scan": "passed",
                "targets": {
                    rid: {
                        "repo_type": spec["repo_type"],
                        "create_if_missing": spec["create"],
                        "file_count": len(spec["files"]),
                        "total_mb": round(sum(p.stat().st_size for p in spec["files"].values()) / (1024 * 1024), 2),
                    }
                    for rid, spec in targets.items()
                },
                "GaryLeckey/aureon-os": {
                    "repo_type": "space",
                    "file_count": space_dry["file_count"],
                    "model_revision": CANONICAL_MODEL_REV,
                },
            }
            print(json.dumps(summary, indent=2, sort_keys=True))
            return 0

        token = _load_hf_token()
        if not token:
            print(json.dumps({"ok": False, "error": "HF_TOKEN not found in env, .env, or ~/.cache/huggingface/token"}))
            return 2

        from huggingface_hub import CommitOperationAdd, HfApi

        api = HfApi(token=token)
        who = api.whoami()
        if who.get("name") != EXPECTED_OWNER:
            print(json.dumps({"ok": False, "error": f"Token owner must be {EXPECTED_OWNER}, got {who.get('name')}"}))
            return 2

        results: dict[str, Any] = {}
        if not args.space_only and not args.collections_only:
            for repo_id, spec in targets.items():
                repo_type = spec["repo_type"]
                if spec["create"]:
                    api.create_repo(repo_id=repo_id, repo_type=repo_type, private=False, exist_ok=True)
                ops = [
                    CommitOperationAdd(path_in_repo=remote_path, path_or_fileobj=str(local_path))
                    for remote_path, local_path in sorted(spec["files"].items())
                ]
                print(f"[hf-sync] Committing {len(ops)} files to [{repo_type}] {repo_id}...", flush=True)
                commit_info = api.create_commit(
                    repo_id=repo_id,
                    repo_type=repo_type,
                    operations=ops,
                    commit_message=f"Update {repo_id} with showcase visuals & metadata from RA-CONSULTING/Aureon-OS@{source_commit[:12]}",
                )
                oid = getattr(commit_info, "oid", None) or getattr(commit_info, "commit_url", "")
                verify = _verify_public_url(repo_id, repo_type)
                results[repo_id] = {
                    "repo_type": repo_type,
                    "files_uploaded": len(ops),
                    "commit_oid": str(oid),
                    **verify,
                }
                print(f"  -> OK oid={str(oid)[:12]} readme_http={verify.get('readme_status')}", flush=True)

        space_meta: dict[str, Any] | None = None
        if not args.skip_space and not args.collections_only:
            print("[hf-sync] Publishing live Docker Space GaryLeckey/aureon-os (Git-blob delta)...", flush=True)
            space_meta = _publish_space_git_blob_delta(api, source_commit, CANONICAL_MODEL_REV)
            print(
                f"  -> OK space_commit={space_meta['space_commit'][:12]} "
                f"staged={space_meta['file_count']} delta_uploaded={space_meta['delta_files_uploaded']} "
                f"({space_meta['delta_mb']} MB) deleted_legacy={len(space_meta['legacy_files_deleted'])}",
                flush=True,
            )

        collections = _sync_collections(api) if (not args.space_only or args.collections_only) else []

        verified_all = _verify_all_public_repos()
        for rid, vinfo in verified_all.items():
            merged = dict(results.get(rid) or {})
            merged.update(vinfo)
            if rid == "GaryLeckey/aureon-os" and space_meta is not None:
                merged["files_staged"] = space_meta["file_count"]
                merged["delta_files_uploaded"] = space_meta["delta_files_uploaded"]
                merged["delta_mb"] = space_meta["delta_mb"]
                merged["legacy_files_deleted"] = len(space_meta["legacy_files_deleted"])
                merged["model_revision"] = space_meta["model_revision"]
                merged["hardware"] = space_meta["hardware"]
            results[rid] = merged

        receipt = {
            "schema": "aureon.huggingface_sync_receipt.v2",
            "timestamp_utc": _utc_now(),
            "owner": EXPECTED_OWNER,
            "organization": ORG_OWNER,
            "github_repository": "RA-CONSULTING/Aureon-OS",
            "github_source_commit": source_commit,
            "canonical_7b_base_revision": CANONICAL_MODEL_REV,
            "canonical_7b_weight_sha256": "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb",
            "repositories_verified": len(results),
            "collections": collections,
            "results": results,
        }
        RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"\nSaved receipt: {RECEIPT_PATH}", flush=True)
        all_ok = all(
            v.get("readme_status") == 200 and v.get("private") is False
            for v in results.values()
        )
        print("ALL_OK:", all_ok, "COUNT:", len(results))
        return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
