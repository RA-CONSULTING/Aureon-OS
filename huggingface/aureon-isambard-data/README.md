---
pretty_name: Aureon Isambard Data
license: other
thumbnail: https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data/resolve/main/assets/aureon_sovereign_architecture_banner.svg
configs:
  - config_name: sft_hnc_research
    default: true
    data_files:
      - split: train
        path: viewer/sft_hnc_research.jsonl
  - config_name: sft_coding_capsules
    data_files:
      - split: train
        path: viewer/sft_coding_capsules.jsonl
tags:
  - aureon
  - hnc
  - harmonic-nexus-core
  - isambard
  - isambard-ai
  - gh200
  - training-data
  - sft
  - code-generation
  - scientific-computing
---

<div align="center">
<img src="https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="480" />

# Aureon Isambard Data

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Aureon 7B](https://img.shields.io/badge/%F0%9F%A4%97%20Model-GaryLeckey%2Faureon--7b-ffd21e.svg)](https://huggingface.co/GaryLeckey/aureon-7b)
[![Live Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![Interactive Lab](https://img.shields.io/badge/%F0%9F%A7%AA%20HNC%20Lab-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)
[![Zenodo](https://img.shields.io/badge/Zenodo-aureon--institute-024dad.svg)](https://zenodo.org/communities/aureon-institute)
</div>

Direct, checksum-tracked preservation of the approved training inputs used by the Aureon Isambard work (40,000 awarded UKRI AIRR Isambard-AI GH200 GPU Hours · Gary Anthony Leckey / Aureon Zorza Technologies). This is one component of the consolidated Aureon release, not a blanket relicensing of upstream datasets.

## Source mapping

| Isambard source | Repository destination |
| --- | --- |
| `/projects/u6vs/pretrain/` | `pretrain/` |
| `/projects/u6vs/hnc-organism/training/sft/` | `training/sft/` |
| `/projects/u6vs/hnc-organism/training/aureon_tokenizer.json` | `training/aureon_tokenizer.json` |
| `/projects/u6vs/hnc-organism/training/aureon_tokenizer.report.json` | `training/aureon_tokenizer.report.json` |

The tokenizer report records a 65,536-token vocabulary, a passing round-trip check, and approximately 4.057 characters per token on its Python holdout. Historical handoff estimates described roughly 562 GB of source corpus and 505 GB of token shards. Those are not current measured totals; the inventory and reconciliation manifests are authoritative when published.

## Provenance and licensing

This repository has mixed provenance. `license: other` does not grant rights that an upstream source did not grant. Source revisions, original per-row fields, attribution, and transformation records must remain attached to their corresponding files.

| Source | Observed terms | Publication rule |
| --- | --- | --- |
| [FineWeb](https://huggingface.co/datasets/HuggingFaceFW/fineweb) and [FineWeb-Edu](https://huggingface.co/datasets/HuggingFaceFW/fineweb-edu) | ODC-BY 1.0; source cards also reference Common Crawl terms | Preserve attribution, source notices, and revisions. See [ODC-BY 1.0](https://opendatacommons.org/licenses/by/1-0/) and [Common Crawl terms](https://commoncrawl.org/terms-of-use). |
| [SmolLM-Corpus](https://huggingface.co/datasets/HuggingFaceTB/smollm-corpus) | ODC-BY; its `python-edu` files are metadata, with content obtained separately from Software Heritage and subject to The Stack v2 terms | Preserve the upstream metadata and The Stack provenance. Metadata availability alone does not clear separately downloaded source text. |
| [CodeParrot Clean](https://huggingface.co/datasets/codeparrot/codeparrot-clean) | The card describes per-row license fields but does not declare one simple repository-wide license | Do not infer a blanket license. Raw mirrors remain blocked until the applicable per-file terms and redistribution scope are reviewed. |
| [The Stack dedup](https://huggingface.co/datasets/bigcode/the-stack-dedup) | Gated upstream source; its public card was not available as license evidence during review | Blocked by default. Never bypass access controls or treat a downloadable mirror as permission. |
| Aureon-generated SFT and tokenizer artifacts | Release provenance is recorded per artifact | Publish only after source, privacy, and transformation checks pass. |

Derived token shards are not automatically cleared by the license on a script or tokenizer. Their source lineage must be retained and any unresolved source batch must be named in the blocked report.

## Integrity and exclusions

The transfer inventory records relative path, byte size, SHA-256, category, destination, and provenance for every regular file. Uploads resume from on-disk state on Isambard and are reconciled against Hub revisions and object hashes. No archive data is staged on the release PC.

Credentials, private keys, session material, sensitive personal data, and material without redistribution permission are excluded and reported. A blocked item is not silently dropped from accounting. Final release verification requires all blockers to be resolved; an explicitly acknowledged partial upload is only a migration checkpoint, not the completed release.

Canonical model: [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b). Source: [RA-CONSULTING/Aureon-OS](https://github.com/RA-CONSULTING/Aureon-OS). Public demonstration: [GaryLeckey/aureon-os](https://huggingface.co/spaces/GaryLeckey/aureon-os). Exact revisions will be linked in the final release manifest after validation.

## December 2026 Consolidated Additions

- **`sft/aureon_hnc_full_research_sft.jsonl`**: 608-row in-house supervised corpus covering the 83-record HNC Master Compendium, peer-reviewed scientific parallels, and tool-grounded assistant turns.
- **`sft/aureon_coding_sft.jsonl`**: 246 execution-verified Python algorithm, concurrency, data-structure, and bug-repair capsules (`0` held-out leakage across `OTF1–OTF8`).
- **`compendiums/`**: Complete 7-volume HNC Master Compendium (`HNC_Compendium_Vol1` through `HNC_Compendium_Vol7_Peer_Reviewed_Citations_and_Scientific_Parallels.md`).
- **`tokenizer/aureon_tokenizer.json`**: Canonical 65,536-token byte-level BPE tokenizer paired with [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b) and [GaryLeckey/aureon-7b-knowledge-hats](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats).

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
