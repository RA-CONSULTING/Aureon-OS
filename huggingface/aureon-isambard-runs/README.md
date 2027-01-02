---
pretty_name: Aureon Isambard Runs & Verified Benchmarks
license: other
thumbnail: https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs/resolve/main/assets/ui_sovereign_agent_harness_entity_loop.png
configs:
  - config_name: verified_benchmarks
    default: true
    data_files:
      - split: train
        path: viewer/verified_benchmarks.jsonl
tags:
  - aureon
  - hnc
  - harmonic-nexus-core
  - isambard
  - isambard-ai
  - gh200
  - checkpoints
  - benchmarks
  - evaluation
  - qlora
---

<div align="center">
<img src="https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="480" />

# Aureon Isambard Runs & Verified Benchmarks

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Aureon 7B](https://img.shields.io/badge/%F0%9F%A4%97%20Model-GaryLeckey%2Faureon--7b-ffd21e.svg)](https://huggingface.co/GaryLeckey/aureon-7b)
[![Live Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![Interactive Lab](https://img.shields.io/badge/%F0%9F%A7%AA%20HNC%20Lab-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)
[![Zenodo](https://img.shields.io/badge/Zenodo-aureon--institute-024dad.svg)](https://zenodo.org/communities/aureon-institute)
</div>

Checksum-tracked preservation of approved artifacts from `/projects/u6vs/hnc-organism/runs/`, including checkpoints, alternate lineages, exports, logs, evaluations, and historical run directories, alongside the 10 verified December 2026 RTX 5060 sovereign benchmarks. Paths remain under `runs/` and `benchmarks/` in this repository.

This is an evidence archive, not a collection of equally validated deployable models. The only canonical public model candidate is the label-fixed SFT export published separately at [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b).

## Lineage map

- `runs/aureon-7b-v65k/`: active pretraining lineage at inspection. `latest.json` identified `ckpt_0019000.pt`, step 19,000, and 35,180,308,800 tokens.
- `runs/aureon-7b-sft-label-fix/`: release candidate lineage. `sft_0001578.pt` corresponds to 1,578 SFT steps and 62,658,432 supervised tokens; its `hf/` export contains 6,995,383,808 parameters and a 65,536-token vocabulary.
- `runs/aureon-7b-sft-now/`: earlier lineage retained for history. It must not be confused with the label-fixed candidate.
- `runs/eval-sft-label-fix.json`: the 1,125-row candidate evaluation used by the model card.

Cancelled jobs `8593291`, `8593292`, and `8593293` are not evidence of completed SFT, export, or evaluation. Logs and status files remain historical evidence and must be read with that distinction.

## Candidate evaluation

The existing evaluation measured a parse rate of 46.24% over 1,125 rows, symbol recall of 0.2411196294744682 over 775 scored rows, implementation symbol recall of 0.30049261083743845 over 638 implementation rows, and overall line F1 of 0.035554558485818205. These values describe the recorded evaluation only; they are not broad capability or benchmark claims.

## Integrity, rights, and exclusions

Every regular file is inventoried with relative path, size, SHA-256, destination, and provenance. Batches upload directly from Isambard and are reconciled against exact Hub revisions. Credentials, private keys, session material, sensitive personal data, and unclear third-party material are blocked and explicitly reported rather than omitted from accounting.

Aureon-authored code and documentation retain their upstream terms. This archive does not relicense third-party content, upstream model artifacts, or datasets that may appear in historical runs. `license: other` reflects that mixed provenance. Exact repository revisions and any unresolved blockers will be recorded in the final release manifest.

## December 2026 Consolidated Additions

- **`benchmarks/`**: 10 machine-verifiable local RTX 5060 live benchmark receipts covering:
  - Dual-Stage Internal `coding_lora` Hat + Held-Out Unseen On-The-Fly Coding Expansion (`internal_coding_hat_and_otf_benchmark.json`: `CONV 3/3`, `Raw7B 0/15 -> 11/15`, `AureonOS 15/15` + `8/8` unseen OTF + `29` Plumber-sealed simplices).
  - Unified 5-Tier Coding Skills (`unified_coding_skills_benchmark.json`: `15/15`, `116/116` assertions).
  - 27-Domain / 43-Provider Open-Source Coverage (`full_24_domain_coverage_benchmark.json`: `15/15`) & Universal Ingestion (`universal_open_source_ingestion_benchmark.json`).
  - Frontier Physics & Reasoning (`frontier_physics_and_reasoning_benchmark.json`: `12/12`), Novel Unseen Metacognitive Concepts (`unified_metacognition_novel_concepts_benchmark.json`: `8/8`), Natural-World Multi-Hop Memory & Decay (`natural_world_and_memory_limits_benchmark.json`: `10/10`), and Live Origami + Russian-Doll Knowledge Streaming (`live_unseen_knowledge_benchmark.json`, `live_origami_russian_doll_receipt.json`).
  - HNC Research LoRA evaluation (`aureon_7b_hnc_research_lora_benchmark.json`).
- **`adapters/`**: Full training configuration & provenance manifests (`adapter_config.json`) for `conversational_lora`, `coding_lora`, and `gpnc_residual_lora` (weights hosted in [GaryLeckey/aureon-7b-knowledge-hats](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats) and [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b)).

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
