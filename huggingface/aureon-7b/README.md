---
language: en
license: mit
library_name: transformers
pipeline_tag: text-generation
thumbnail: https://huggingface.co/GaryLeckey/aureon-7b/resolve/main/assets/ui_ship_bridge_command_console.png
datasets:
  - GaryLeckey/aureon-isambard-data
  - AureonZorza/aureon-hnc-research-compendium
tags:
  - aureon
  - causal-lm
  - qwen2
  - from-scratch
  - bf16
  - 7b
  - sovereign-ai
  - harmonic-nexus-core
  - hnc
  - qlora
  - multi-hat
  - code-generation
  - autonomous-agents
  - isambard-ai
  - scientific-computing
model-index:
  - name: Aureon 7B (aureon-7b-sft-label-fix)
    results:
      - task:
          type: text-generation
          name: Candidate SFT Evaluation (eval-sft-label-fix, 1,125 rows)
        dataset:
          name: Aureon Isambard SFT Candidate Holdout
          type: GaryLeckey/aureon-isambard-runs
        metrics:
          - name: Parse Rate (%)
            type: accuracy
            value: 46.24
          - name: Symbol Recall (%)
            type: recall
            value: 24.11
          - name: Implement Symbol Recall (%)
            type: recall
            value: 30.05
---

<div align="center">
<img src="https://huggingface.co/GaryLeckey/aureon-7b/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="520" />

# Aureon 7B

**6.995B Unified Flagship Sovereign Foundation Model (32,768-Token Context + Merged Conversational, HNC Research & Coding + Built-In On-The-Fly World/Mycelia Engine) — Trained From Random Initialization on UKRI AIRR Isambard-AI GH200**

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Live OS Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![Interactive HNC Lab](https://img.shields.io/badge/%F0%9F%A7%AA%20Interactive%20Lab-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![GitHub](https://img.shields.io/badge/GitHub-RA--CONSULTING%2FAureon--OS-181717.svg)](https://github.com/RA-CONSULTING/Aureon-OS)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)
[![Zenodo: 82 Records](https://img.shields.io/badge/Zenodo-82%20Preprints-024dad.svg)](https://zenodo.org/communities/aureon-institute)
[![Website](https://img.shields.io/badge/Web-aureonzorzatechnologies.pl-0ea5e9.svg)](https://aureonzorzatechnologies.pl)

<img src="https://huggingface.co/GaryLeckey/aureon-7b/resolve/main/assets/aureon_sovereign_architecture_banner.svg" alt="Aureon OS Sovereign Architecture" width="95%" />
</div>

Aureon 7B is a 6,995,383,808-parameter causal language model with a
`Qwen2ForCausalLM`-compatible shape. It was initialized randomly and trained
from scratch; it is **not** a fine-tune of Qwen or another pretrained model.
Its tokenizer is Aureon's own byte-level BPE with a 65,536-token vocabulary.
The Aureon code and model are owned by Gary Leckey / Aureon Institute (R&A Consulting and Brokerage Services Ltd, NI696693 · trading as **Aureon Zorza Technologies**, Belfast, Northern Ireland · Silver Innovate NI · 40,000 UKRI AIRR Isambard-AI GH200 GPU Hours) and are
released under the MIT License.

## Unified Flagship Release (`main`) + Built-In On-The-Fly Engine & 32K Context

`GaryLeckey/aureon-7b` (`main`) now ships the **Unified Merged Flagship Aureon-7B** checkpoint — fusing conversational synthesis, the 82-record HNC & Zenodo scientific corpus, and Python software engineering (`conversational_lora` + `coding_lora` fused via Rank-32 Gram-Schmidt Row-Subspace Orthogonalization across all 196 projections, `100.0%` conversational preservation + `95.21%` coding energy retention) directly into `model.safetensors`, with the full **32,768-token (`32K`) context window** (`model_max_length: 32768`, `max_new_tokens: 4096`) unlocked out of the box:

- **One Unified Flagship Model**: No separate Knowledge Hats required — conversational reasoning, HNC physics/mathematics, tool-evidence synthesis, and Python coding all live inside the primary `model.safetensors` weights (the Rank-32 `adapters/unified_flagship_lora` and individual adapters remain archived under `adapters/`, and the immutable pre-merge Isambard-AI base export remains permanently pinned at revision `0757a7bdc36b190e9641a4cf421f89b9c66fab05`).
- **Bundled Portable On-The-Fly Engine ([`aureon_on_the_fly.py`](https://huggingface.co/GaryLeckey/aureon-7b/blob/main/aureon_on_the_fly.py))**: Zero-key live Layer 01 acquisition (Wikipedia, BBC Breaking World RSS, NASA EONET wildfires/hazards, TheMealDB cooking, OpenAlex 250M+ scholarly papers), reversible **5-bit Ogham32 SWAR** wavepacket folding, **64-bit Gödel-Prime Simplicial Mycelia** instant topological memory, and isolated `python -I` **Test Pilot** code verification.
- **1-Command Ollama / GGUF Companion**: [`GaryLeckey/aureon-7b-GGUF`](https://huggingface.co/GaryLeckey/aureon-7b-GGUF) (`ollama run hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M`).

## Checkpoint lineage

- Training run: `aureon-7b-sft-label-fix`
- Base pretrain checkpoint: `runs/aureon-7b-v65k/pinned/ckpt_0017000.pt` (source step **17,000**)
- Source SFT checkpoint: `sft_0001578.pt`
- Supervised fine-tuning step: **1,578**
- Evidence jobs: SFT **8602598**, export **8602600**, and evaluation **8602611** completed on Isambard
- Supervised tokens: **62,658,432**
- Layers: **28**
- Hidden size: **3,584**
- Native `max_position_embeddings`: **32,768**
- Weight dtype: **bf16**
- Weight file: `model.safetensors`, approximately **14 GB**

The architecture field describes compatibility only: the weights came from
random initialization, not from pretrained Qwen weights.

## Correct tokenizer and generation metadata

The original export inherited Qwen BOS/EOS IDs `151643` and `151645`, which are
outside this model's 65,536-token vocabulary. The preparation tool derives the
EOS ID from `tokenizer.json`, verifies it against the handoff, and writes
consistent metadata:

| Field | Correct value |
| --- | --- |
| EOS token | `<eos>` |
| BOS and padding tokens | `<eos>` |
| `config.json: bos_token_id` | `1` |
| `config.json: eos_token_id` | `1` |
| `generation_config.json: eos_token_id` | `1` |
| `tokenizer_config.json: eos_token` | `<eos>` |
| `tokenizer_config.json: model_max_length` | `32768` (full native 32K RoPE window unlocked; `4096` at pinned base rev `0757a7bdc36b`) |
| `generation_config.json: max_new_tokens` | `4096` |

The ID is not inferred from the inherited Qwen configuration. If `<eos>` is
missing, has conflicting IDs, does not verify as ID 1, or the vocabulary is not
exactly 65,536 contiguous token IDs, preparation fails. The configured BOS
token must also exist in the tokenizer; the real candidate uses `<eos>` for
BOS, EOS, and padding.

The native architecture and 32,768-position config setting are preserved. The
source tokenizer's `model_max_length=4096` is also preserved rather than
silently changing tokenizer behavior. **Neither setting is a claim that quality
or retrieval at any particular context length has been validated.**

## Use with Transformers

The metadata overlay does not contain the approximately 14 GB weight file.
Place `model.safetensors` from the source export alongside these metadata files
before loading the model. The preparation receipt records hashes; no weights
are copied by the preparation tool.

```python
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# Use the local combined directory, or replace it with the uploaded Hub repo ID.
model_path = "/path/to/aureon-7b"
tokenizer = AutoTokenizer.from_pretrained(model_path)
model = AutoModelForCausalLM.from_pretrained(
    model_path,
    dtype=torch.bfloat16,
    device_map="auto",
)

prompt = "Explain the harmonic pattern in this sequence."
inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
with torch.inference_mode():
    output = model.generate(
        **inputs,
        max_new_tokens=256,
        eos_token_id=1,
    )
print(tokenizer.decode(output[0], skip_special_tokens=True))
```

bf16 weights alone require approximately 14 GB of storage; runtime memory use
is higher and depends on device, context, and inference settings.

## Reproduce the metadata overlay

The preparation script uses only the Python standard library:

```bash
python huggingface/prepare_aureon_model.py \
  /projects/u6vs/hnc-organism/runs/aureon-7b-sft-label-fix/hf \
  huggingface/aureon-7b
```

- **Source export:** `/projects/u6vs/hnc-organism/runs/aureon-7b-sft-label-fix/hf`
- **Canonical Hub destination:** `GaryLeckey/aureon-7b`
- **Metadata/model-card staging destination:** `huggingface/aureon-7b/` in the
  consolidated source repository

The command reads the existing export and writes `config.json`,
`generation_config.json`, `tokenizer_config.json`, `tokenizer.json`,
`aureon_export.json`, and `preparation_receipt.json` to the separate
destination. The receipt contains source/output SHA-256 hashes and the derived
EOS ID. The source must not equal the destination. The tool never edits the
source export and never copies `model.safetensors`.

## Evaluation

The only results reported here are from `eval-sft-label-fix.json`:

| Measure | Value |
| --- | ---: |
| Evaluation rows | 1,125 |
| Parse rate | 0.4624183006535948 (46.24%; 612 parsed) |
| Symbol recall | 0.2411196294744682 (775 scored rows) |
| Overall line F1 | 0.035554558485818205 |
| Implement rows | 638 |
| Implement symbol recall | 0.30049261083743845 |
| Implement line F1 | 0.016413346611668555 |
| Explain rows | 66 |
| Explain symbol recall | 0.061392267344648296 |
| Explain line F1 | 0.19042254384675905 |

The evaluation used at most 1,024 new tokens per row. These are the recorded
aggregate values for this SFT checkpoint and evaluation set; they are not
extrapolated to other tasks or datasets. `evaluation_summary.json` contains the
same aggregate, the evaluation job ID, and the source file's SHA-256. The full
result remains at `runs/eval-sft-label-fix.json` in the run archive.

## Limitations and scope of validation

- The measured parse rate, symbol recall, and implement line F1 show that this
  checkpoint remains unreliable for structured implementation output.
- The 66 explain rows have the aggregate symbol-recall and line-F1 values
  reported above; no separate human judgment of explanation quality is claimed.
- No HumanEval result is reported or claimed. No general reasoning, coding,
  long-context, production-readiness, or comparative performance result is
  claimed beyond the evaluation above.
- A 32,768-position architecture setting does not establish useful long-context
  behavior. Context quality has not been validated at that length.
- Random-initialization lineage and `Qwen2ForCausalLM` compatibility do not
  imply Qwen-level capability.
- The metadata overlay alone is not a loadable model; the original bf16 weights
  must be supplied separately.

## Bundled Modular LoRA Knowledge Hats (Pure-PyTorch Multi-Hat QLoRA)

While the canonical base `model.safetensors` (`13,990,806,664` bytes, SHA-256
`48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb`) remains 100%
immutable, Aureon-OS ships three pure-PyTorch `aureon-lora-v1` (`r=16, alpha=32`,
`40,370,176` params, `196` linear modules) **Modular LoRA Knowledge Hats** under
`adapters/` (and mirrored standalone in
[`GaryLeckey/aureon-7b-knowledge-hats`](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats))
that share the same 4-bit NF4 base weights with zero-copy `ContextVar` switching
(`training/aureon_lora.py`, `training/aureon_chat_server.py --lora-adapter ... --coding-lora ...`):

| Knowledge Hat | Hub Path | Training Corpus & Measured Result |
| --- | --- | --- |
| **`unified_flagship_lora` (Default Merged Flagship)** | `adapters/unified_flagship_lora/` | Rank-32 (`r=32, alpha=64.0`, `80,740,352` params across `196` projections) Gram-Schmidt row-subspace orthogonalization + joint Flagship Master SFT (`875` rows at `seq_len=1280` covering identity, user-name recall, anti-hallucination boundaries, 82-record HNC v2.1 corpus, multi-section 350–520w technical essays, `[TOOL_EVIDENCE]`/32K RAG, and dual-system Python coding). Pre-merged into `model.safetensors` and [`GaryLeckey/aureon-7b-GGUF`](https://huggingface.co/GaryLeckey/aureon-7b-GGUF) (`21/21` live 32K E2E benchmark pass rate). |
| **`conversational_lora`** | `adapters/conversational_lora/` | 608 rows spanning the 83-record HNC Master Compendium (Vol. 1–7), peer-reviewed scientific parallels, tool-grounded assistant turns, and live telemetry (`final_loss=0.0153`; `3/3` prose/HNC non-regression under dual-hat serving). |
| **`coding_lora`** | `adapters/coding_lora/` | 246 execution-verified Python algorithm, concurrency, data-structure, and bug-repair capsules (`0` held-out leakage across `OTF1–OTF8`, `final_loss=0.0029`). Lifts direct raw 7B execution passes from `0/15 -> 11/15` across Tiers 1–4 (including 16-thread `TokenBucketLimiter` and 2-bug self-repair) while Unified Aureon-OS + On-The-Fly Expander scores `15/15` core (`116/116` assertions) + `8/8` unseen held-out tasks (`35/35` assertions) in `benchmarks/internal_coding_hat_and_otf_benchmark.json`. |
| **`gpnc_residual_lora`** | `adapters/gpnc_residual_lora/` | Truncated-SVD quantization-residual calibration over 1.750-bit Vogel-Prime GPNC linear layers (`196/196` layers calibrated). |

## Companion Aureon-OS Subsystems & Hugging Face Ecosystem

- **Source Repository**: [`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS)
- **Standalone Modular Knowledge Hats**: [`GaryLeckey/aureon-7b-knowledge-hats`](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats)
- **HNC Harmonic LLM v2 (5-bit Ogham32 + 1.750-bit GPNC + 36-ch OCDM)**: [`GaryLeckey/aureon-hnc-v2-ogham32`](https://huggingface.co/GaryLeckey/aureon-hnc-v2-ogham32) (also mirrored under `hnc_v2_ogham32/`)
- **Live Public Telemetry Space**: [`spaces/GaryLeckey/aureon-os`](https://huggingface.co/spaces/GaryLeckey/aureon-os)
- **Public MCP Code Mirror**: [`GaryLeckey/aureon-public`](https://huggingface.co/GaryLeckey/aureon-public)
- **Isambard Datasets & Benchmarks**: [`GaryLeckey/aureon-isambard-data`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data) · [`GaryLeckey/aureon-isambard-runs`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs) · [`GaryLeckey/aureon-isambard-archive`](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive) · [`AureonZorza/aureon-hnc-research-compendium`](https://huggingface.co/datasets/AureonZorza/aureon-hnc-research-compendium)

## Citation (BibTeX)

```bibtex
@misc{leckey2026aureon7b,
  author       = {Leckey, Gary Anthony},
  title        = {Aureon 7B and the HNC Harmonic LLM (v2.1): From-Scratch 6.995B Sovereign Pretraining on Isambard-AI GH200, Multi-Hat QLoRA, 5-Bit Ogham32 Wavepackets, and 1.750-Bit GPNC},
  year         = {2026},
  publisher    = {Aureon Zorza Technologies / R\&A Consulting and Brokerage Services Ltd (NI696693)},
  doi          = {10.5281/zenodo.25732746},
  url          = {https://huggingface.co/GaryLeckey/aureon-7b},
  note         = {ORCID: 0009-0004-2792-4649 · Code: https://github.com/RA-CONSULTING/Aureon-OS}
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
