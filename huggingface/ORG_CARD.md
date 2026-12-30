<div align="center">
<img src="https://huggingface.co/GaryLeckey/aureon-7b/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="540" />

# Aureon Zorza Technologies

**Sovereign Foundation Models · Harmonic Nexus Core (HNC) · Autonomous Operating Systems**

*Technology brand of **R&A Consulting and Brokerage Services Ltd** (Companies House **NI696693** · Belfast, Northern Ireland) · **Silver Innovate NI** Innovator · Research identity: **Aureon Institute** · Founder & Chief Architect: **Gary Anthony Leckey** ([ORCID 0009-0004-2792-4649](https://orcid.org/0009-0004-2792-4649))*

[![Showcase Portal](https://img.shields.io/badge/%F0%9F%8C%90%20Showcase%20Portal-AureonZorza%2Faureon--zorza--showcase-ff9d00.svg)](https://huggingface.co/spaces/AureonZorza/aureon-zorza-showcase)
[![Live OS Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20OS%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![Interactive HNC Lab + MCP](https://img.shields.io/badge/%F0%9F%A7%AA%20Interactive%20Lab%20%2B%20MCP-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/RA-CONSULTING/Aureon-OS/blob/main/notebooks/aureon_hnc_v2_quickstart.ipynb)
[![GitHub](https://img.shields.io/badge/GitHub-RA--CONSULTING%2FAureon--OS-181717.svg)](https://github.com/RA-CONSULTING/Aureon-OS)
[![Zenodo: 82 Records](https://img.shields.io/badge/Zenodo-aureon--institute%20(82)-024dad.svg)](https://zenodo.org/communities/aureon-institute)
[![Website](https://img.shields.io/badge/Web-aureonzorzatechnologies.pl-0ea5e9.svg)](https://aureonzorzatechnologies.pl)
[![Substack](https://img.shields.io/badge/Substack-garyleckey.substack.com-FF6719.svg)](https://garyleckey.substack.com)
</div>

---

## What We Build

We engineer **Aureon OS** and the **Harmonic Nexus Core (HNC)** — a 100% in-house, MIT-licensed sovereign AI stack spanning from-scratch 7B pretraining on **40,000 awarded UKRI AIRR Isambard-AI GH200 GPU hours** (Projects `0261-1607-9572-1` & `0261-0823-6285-1`) down to consumer 8 GB GPU deployment with zero external cloud LLM APIs:

- **Canonical 7B LLM from Random Init**: [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b) (`6.995B` params, `65,536` byte-BPE vocab, `35.18B` pretrain + `62.66M` SFT tokens, immutable SHA-256 verified weights) · **1-Command Ollama / LM Studio GGUF**: [`GaryLeckey/aureon-7b-GGUF`](https://huggingface.co/GaryLeckey/aureon-7b-GGUF) (`Q4_K_M` `3.96 GiB` & `Q8_0` `6.93 GiB`).
- **Modular Multi-Hat QLoRA Suite**: [`AureonZorza/aureon-7b-knowledge-hats`](https://huggingface.co/AureonZorza/aureon-7b-knowledge-hats) (`conversational_lora`, `coding_lora`, `gpnc_residual_lora` — `0.00ms` ContextVar switching on one shared 4-bit NF4 base; `0/15 → 11/15` raw 7B coding uplift, `15/15` + `8/8` unseen OTF with Aureon-OS).
- **HNC Harmonic LLM v2**: [`AureonZorza/aureon-hnc-v2-ogham32`](https://huggingface.co/AureonZorza/aureon-hnc-v2-ogham32) — reversible **5-bit Ogham32** lossless wavepacket codec (`4.26×` wall speedup), **1.750-bit GPNC** Walsh-Hadamard + Vogel-Prime quantization (`9.14×` 7B weight cut: `13.03 GiB → 1.43 GiB`, `0`-error carry-free RNS-CRT matmul), and **36-channel discrete Fresnel OCDM ChirpBus** (`+14.91 dB` matched-filter SNR at `0 dB` AWGN).
- **Live Interactive Spaces**:
  - [`AureonZorza/aureon-zorza-showcase`](https://huggingface.co/spaces/AureonZorza/aureon-zorza-showcase) — Instant zero-sleep company, architecture, benchmark & 82-paper Zenodo showcase portal.
  - [`GaryLeckey/aureon-hnc-lab`](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab) — Interactive live CPU lab executing the real Ogham32, GPNC, RNS-CRT, OCDM & HNC Λ(t) kernels.
  - [`GaryLeckey/aureon-os`](https://huggingface.co/spaces/GaryLeckey/aureon-os) — 24/7 live Aureon OS telemetry & Operator Console Space.
- **Open Science & Supercomputer Archives**: [`AureonZorza/aureon-hnc-research-compendium`](https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium), [`GaryLeckey/aureon-isambard-data`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data), [`GaryLeckey/aureon-isambard-runs`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs), and [`GaryLeckey/aureon-isambard-archive`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive).
- **Flagship Preprint**: *The HNC Harmonic LLM (v2.1) with Ogham32 Wavepackets and 1.75-Bit Geometric Prime Number Compression* — DOI [`10.5281/zenodo.25732746`](https://doi.org/10.5281/zenodo.25732746) · Full 82-record portfolio at [`zenodo.org/communities/aureon-institute`](https://zenodo.org/communities/aureon-institute).

License: **MIT** (`RA-CONSULTING/Aureon-OS`).
