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

# Aureon 7B Instruct — GGUF (`Q4_K_M` & `Q8_0`)

**Run Aureon 7B locally in 1 command with Ollama, LM Studio, or `llama.cpp` (CPU or 6 GB+ GPU) — zero external cloud LLM APIs.**

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Base Model: Aureon 7B](https://img.shields.io/badge/%F0%9F%A4%97%20Base-GaryLeckey%2Faureon--7b-ffd21e.svg)](https://huggingface.co/GaryLeckey/aureon-7b)
[![Interactive HNC Lab + MCP](https://img.shields.io/badge/%F0%9F%A7%AA%20Live%20HNC%20Lab%20%2B%20MCP-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![Live OS Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20OS%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![GitHub](https://img.shields.io/badge/GitHub-RA--CONSULTING%2FAureon--OS-181717.svg)](https://github.com/RA-CONSULTING/Aureon-OS)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)
</div>

---

## Run Immediately in One Command

### Option 1 — Ollama (Plug & Play — Built-In Aureon System Prompt & Template)
```bash
ollama run hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M
```
*(Or `ollama run hf.co/GaryLeckey/aureon-7b-GGUF:Q8_0` for 8-bit precision. The repository ships LFS-tracked Ollama `system`, `template`, and `params` layers so `ollama run` automatically loads the exact Aureon-OS system prompt, multi-turn chat template, `temperature=0.2`, `repeat_penalty=1.12`, and `<eos>` stop tokens out of the box — no manual `Modelfile` needed. If you pulled an older revision before the config layers were added, run `ollama pull hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M` once to update.)*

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
- **Merged Knowledge Hat**: [`conversational_lora`](https://huggingface.co/AureonZorza/aureon-7b-knowledge-hats) (`40,370,176` trainable params, 608 rows spanning the 7-Volume HNC Master Compendium, 82 Zenodo preprints, and peer-reviewed scientific parallels, `final_loss=0.0153`), merged analytically on CPU (`W + (32/16) * B @ A`) prior to `llama.cpp b13815` conversion (`tokenizer.ggml.pre = gpt-2`, verified `1.000` token-ID parity on chat & HNC prose).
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
