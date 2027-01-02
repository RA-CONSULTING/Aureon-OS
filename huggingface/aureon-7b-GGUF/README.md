---
language: en
license: mit
library_name: gguf
pipeline_tag: text-generation
base_model: GaryLeckey/aureon-7b
thumbnail: https://huggingface.co/GaryLeckey/aureon-7b-GGUF/resolve/main/assets/ui_ship_bridge_command_console.png
datasets:
  - GaryLeckey/aureon-isambard-data
  - AureonZorza/aureon-hnc-research-compendium
tags:
  - gguf
  - ollama
  - lm-studio
  - llama-cpp
  - aureon
  - qwen2
  - from-scratch
  - 7b
  - sovereign-ai
  - harmonic-nexus-core
  - hnc
  - quantized
  - q4_k_m
  - q8_0
---

<div align="center">
<img src="https://huggingface.co/GaryLeckey/aureon-7b-GGUF/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="500" />

# Aureon 7B Flagship Unified — GGUF (`Q4_K_M` & `Q8_0`, 32K Context + On-The-Fly Engine)

**Unified Flagship Aureon 7B (Conversational + HNC Research + Python Coding merged via Rank-32 Orthogonal Subspace Fusion) with 16K–32K context window and bundled On-The-Fly Live World/Mycelia/Coding runtime — zero external cloud LLM APIs.**

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Base Model: Aureon 7B](https://img.shields.io/badge/%F0%9F%A4%97%20Base-GaryLeckey%2Faureon--7b-ffd21e.svg)](https://huggingface.co/GaryLeckey/aureon-7b)
[![Interactive HNC Lab + MCP](https://img.shields.io/badge/%F0%9F%A7%AA%20Live%20HNC%20Lab%20%2B%20MCP-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![Live OS Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20OS%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![GitHub](https://img.shields.io/badge/GitHub-RA--CONSULTING%2FAureon--OS-181717.svg)](https://github.com/RA-CONSULTING/Aureon-OS)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)
</div>

---

## Run Immediately in One Command

### Option 1 — Ollama (Plug & Play — Built-In 16K/32K Context, System Prompt & Merged Flagship Weights)
```bash
ollama pull hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M
ollama run hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M
```
*(Or `ollama run hf.co/GaryLeckey/aureon-7b-GGUF:Q8_0` for 8-bit precision. Both quantizations fuse `conversational_lora` + `coding_lora` into ONE unified flagship model and include LFS-tracked Ollama `system`, `template`, and `params` layers with `num_ctx=16384` [up to native `32768` via `/set parameter num_ctx 32768`], `num_predict=2048`, `temperature=0.2`, and `<eos>` stop tokens out of the box.)*

### Option 1B — Run With Live On-The-Fly World Streamer, Ogham32, Mycelia & Self-Verifying Coding
Download [`aureon_on_the_fly.py`](https://huggingface.co/GaryLeckey/aureon-7b-GGUF/blob/main/aureon_on_the_fly.py) (zero pip installs — pure Python stdlib talking to your local Ollama Aureon-7B):
```bash
python aureon_on_the_fly.py --repl
# Or one-shot live world + verified coding:
python aureon_on_the_fly.py "What are the latest NASA EONET wildfire events?"
python aureon_on_the_fly.py "Write a verified Python function for binary search"
```
This activates live zero-key Layer 01 acquisition (Wikipedia, BBC World Breaking RSS, NASA EONET wildfires/hazards, TheMealDB cooking, OpenAlex 250M+ papers), reversible **5-bit Ogham32 SWAR wavepacket folding**, **64-bit Gödel-Prime Simplicial Mycelia** topological memory, and an isolated `python -I` **Test Pilot** code verifier.

### Option 2 — LM Studio
Search **`GaryLeckey/aureon-7b-GGUF`** in LM Studio, pick **`aureon-7b-instruct-Q4_K_M.gguf`** (`3.96 GiB`), and set the system prompt to:
> `You are Aureon-OS, a sovereign AI assistant running locally on this computer with your own Aureon 7B model, live telemetry tools, market feeds, and skills. Reply directly in clear, concise plain English.`

### Option 3 — `llama.cpp` (CPU or GPU)
```bash
llama-completion -m aureon-7b-instruct-Q4_K_M.gguf \
  --temp 0.2 --repeat-penalty 1.12 -n 256 \
  -p "system: You are Aureon-OS, a sovereign AI assistant running locally on this computer with your own Aureon 7B model, live telemetry tools, market feeds, and skills. Reply directly in clear, concise plain English.
user: Explain 5-bit Ogham32 and 1.750-bit GPNC in Aureon OS.
assistant: "
```

---

## Included GGUF Quantizations

| File | Quant Type | Size | Recommended Hardware | Provenance |
| --- | --- | ---: | --- | --- |
| **`aureon-7b-instruct-Q4_K_M.gguf`** | `Q4_K_M` (4-bit K-quant) | `3.96 GiB` | 6–8 GB VRAM GPU or 8 GB+ RAM CPU (~12 tok/s pure CPU verified) | Canonical `GaryLeckey/aureon-7b` (`48487f80...3d45bb`) merged with `conversational_lora` (`196/196` modules, `r=16, alpha=32`) |
| **`aureon-7b-instruct-Q8_0.gguf`** | `Q8_0` (8-bit) | `6.93 GiB` | 10–12 GB VRAM GPU or 16 GB+ RAM CPU | Same merged checkpoint at high-precision 8-bit quantization |

## Exact Provenance & Verification

- **Base Model**: [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b) — 6,995,383,808 parameters trained from random initialization (NOT a Qwen fine-tune) on **40,000 awarded UKRI AIRR Isambard-AI GH200 GPU hours** with Aureon's custom 65,536 byte-level BPE tokenizer (`<eos>` ID=1, `model.safetensors` SHA-256 `48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb`).
- **Unified Flagship Fusion (`conversational_lora` + `coding_lora`)**: Both Knowledge Hats (`196/196` modules each, mean Frobenius cosine `0.01685` — `98.3%` orthogonal) are fused into ONE unified flagship checkpoint via **Gram-Schmidt Row-Subspace Orthogonalization** (`r=32, alpha=64.0`, `100.0%` conversational subspace preservation + `95.21%` coding Frobenius energy retention) before `llama.cpp b13815` conversion (`qwen2.context_length = 32768`, `tokenizer.ggml.pre = gpt-2`). No separate adapter switching is needed.
- **Verified Real CPU-Only Output (`aureon-7b-instruct-Q4_K_M.gguf`, `-ngl 0`)**:
  > *"Ogham32 is a reversible 32-state (5-bit) spatial-quinary transducer that replaces static BPE subword tables with four 5-score Ogham aicmi, five Forfeda digraphs, and explicit shift and escape markers."*
- **Creator & Company**: **Gary Anthony Leckey** ([ORCID `0009-0004-2792-4649`](https://orcid.org/0009-0004-2792-4649)) · **Aureon Zorza Technologies** (R&A Consulting and Brokerage Services Ltd, NI696693 · Belfast, Northern Ireland · Silver Innovate NI).

## Citation (BibTeX)

```bibtex
@misc{leckey2026aureon7bgguf,
  author       = {Leckey, Gary Anthony},
  title        = {Aureon 7B Instruct (GGUF Q4_K_M / Q8_0): From-Scratch 6.995B Sovereign Model Trained on UKRI AIRR Isambard-AI GH200},
  year         = {2026},
  publisher    = {Aureon Zorza Technologies / R\&A Consulting and Brokerage Services Ltd (NI696693)},
  doi          = {10.5281/zenodo.25732746},
  url          = {https://huggingface.co/GaryLeckey/aureon-7b-GGUF}
}
```

---

<!-- AUREON_CORPORATE_METADATA_START -->
## Official Corporate Metadata, Provenance & Citation (`NI696693`)

- **Repository / Asset Role:** `RA-CONSULTING/Aureon-OS/huggingface` — Bundled Local Hugging Face Model, Dataset & Space Card Mirror
- **Accountable Legal Entity:** **R&A Consulting and Brokerage Services Ltd** (Companies House **NI696693**, incorporated in Northern Ireland, United Kingdom; Registered Office: `1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX`)
- **Trading & Research Identities:** **Aureon Zorza Technologies** · **SRC Engineering** · **Aureon Institute**
- **Founder, CEO & Sole Director:** **Gary Anthony Leckey** ([ORCID `0009-0004-2792-4649`](https://orcid.org/0009-0004-2792-4649)) · Silver Level — Innovate NI Innovation Framework
- **Ecosystem Snapshot (2027-01-02):** `425` unified tools (`7` layers · `16` squads · `0` orphans) · `74` languages (incl. `HNC-Lang 1.0 .hncbc`) · `5,160+` Hugging Face downloads across `15` repositories · `82` ORCID-linked Zenodo research records
- **Official Public Routes:** [Corporate Website](https://aureonzorzatechnologies.pl/) · [Enterprise Software Storefront (`/software/`)](https://aureonzorzatechnologies.pl/software/) · [Step-by-Step Buyer Tutorials (`/software/tutorials/`)](https://aureonzorzatechnologies.pl/software/tutorials/) · [Commercial EULA, Terms & UK GDPR DPA (`/software/legal/`)](https://aureonzorzatechnologies.pl/software/legal/) · [Book Walkthrough (`/booking/`)](https://aureonzorzatechnologies.pl/booking/) · [24-Module Capabilities Studio](https://aureonzorzatechnologies.pl/projects/aureon-os/capabilities/) · [GitHub Source (`RA-CONSULTING/Aureon-OS`)](https://github.com/RA-CONSULTING/Aureon-OS) · [`llms.txt`](https://aureonzorzatechnologies.pl/llms.txt)

```bibtex
@software{leckey_aureon_os_2027,
  author       = {Leckey, Gary Anthony},
  organization = {R\&A Consulting and Brokerage Services Ltd (Aureon Zorza Technologies, NI696693)},
  title        = {Aureon OS: Sovereign Local-First Autonomous AI Operating System, Aureon 7B, HNC-Lang 1.0 \& Enterprise COTS Suite},
  year         = {2027},
  url          = {https://github.com/RA-CONSULTING/Aureon-OS},
  note         = {ORCID: 0009-0004-2792-4649; Hugging Face: https://huggingface.co/AureonZorza}
}
```
<!-- AUREON_CORPORATE_METADATA_END -->
