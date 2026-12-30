---
pretty_name: Aureon Isambard Research Archive
license: other
thumbnail: https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive/resolve/main/assets/antarctic_4d_panels.png
tags:
  - aureon
  - hnc
  - harmonic-nexus-core
  - isambard
  - isambard-ai
  - research-archive
  - scientific-computing
  - hardware-verification
  - rtl
---

<div align="center">
<img src="https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive/resolve/main/assets/aureon_zorza_logo.jpg" alt="Aureon Zorza Technologies" width="480" />

# Aureon Isambard Research Archive

[![Organization: AureonZorza](https://img.shields.io/badge/%F0%9F%A4%97%20Org-AureonZorza-ff9d00.svg)](https://huggingface.co/AureonZorza)
[![Aureon 7B](https://img.shields.io/badge/%F0%9F%A4%97%20Model-GaryLeckey%2Faureon--7b-ffd21e.svg)](https://huggingface.co/GaryLeckey/aureon-7b)
[![Live Space](https://img.shields.io/badge/%F0%9F%9A%80%20Live%20Space-GaryLeckey%2Faureon--os-00b894.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-os)
[![Interactive Lab](https://img.shields.io/badge/%F0%9F%A7%AA%20HNC%20Lab-GaryLeckey%2Faureon--hnc--lab-6366f1.svg)](https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--2792--4649-A6CE39.svg)](https://orcid.org/0009-0004-2792-4649)
[![Zenodo](https://img.shields.io/badge/Zenodo-aureon--institute-024dad.svg)](https://zenodo.org/communities/aureon-institute)
</div>

Preservation of approved content from `/projects/u6vs/hnc-organism/` that is not assigned to the canonical model, training-data, or run repositories, alongside the complete 7-Volume HNC Master Compendium and SystemVerilog hardware verification receipts. Files retain their source-relative layout beneath `hnc-organism/`.

The archive includes HNC campaign evidence, raw streams, manifests, cluster-source snapshots, research records, and operational artifacts found in the source tree. Its purpose is traceability: the consolidated Aureon OS release and the Aureon 7B candidate can be connected back to the environment that produced them.

## Related release components

- Canonical model: [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b)
- Training inputs: [GaryLeckey/aureon-isambard-data](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data)
- Runs and evaluations: [GaryLeckey/aureon-isambard-runs](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs)
- Consolidated source: [RA-CONSULTING/Aureon-OS](https://github.com/RA-CONSULTING/Aureon-OS)
- Public demonstration: [GaryLeckey/aureon-os](https://huggingface.co/spaces/GaryLeckey/aureon-os)

## Evidence and limitations

Historical logs, cancelled jobs, partial outputs, alternate experiments, and source snapshots are preserved as historical records, not promoted to successful results. Quantitative HNC claims remain tied to their original evidence and reproduction paths in the source repository. The archive itself is not independent validation of those claims.

The transfer does not silently discard material. Its public inventory records relative path, size, SHA-256, category, destination, and provenance. Blocked items appear in an explicit report with reasons. Credentials, private keys, session material, sensitive personal data, and material without redistribution permission are never approved for public upload.

Aureon-authored material retains its existing license. Third-party snapshots and evidence retain their own terms; `license: other` denotes mixed provenance and grants no additional rights. Exact revisions, transferred totals, verification results, and unresolved blockers belong in the final signed release manifest after the real release paths pass.

## December 2026 Consolidated Additions

- **`compendiums/`**: Complete 7-volume HNC Master Compendium (83 Zenodo records + peer-reviewed scientific parallels in Vol. 7).
- **`hardware_verification/`**: Verification receipts for SystemVerilog RTL & simulation suites (`edge_gpnc`, `japan_assured_chirp`, `photonic_metasurface`, `qgita_sense`, `quantum_qgita_readout`).
- **`release_manifest_2026_12_29.json`**: Cross-linked release manifest connecting `RA-CONSULTING/Aureon-OS`, [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b), [GaryLeckey/aureon-7b-knowledge-hats](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats), [GaryLeckey/aureon-hnc-v2-ogham32](https://huggingface.co/GaryLeckey/aureon-hnc-v2-ogham32), [GaryLeckey/aureon-public](https://huggingface.co/GaryLeckey/aureon-public), [spaces/GaryLeckey/aureon-os](https://huggingface.co/spaces/GaryLeckey/aureon-os), and the three Isambard datasets.
