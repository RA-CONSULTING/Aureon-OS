---
title: QGITA adapter
emoji: "🔷"
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 5.49.1
app_file: app.py
pinned: false
license: mit
---

# QGITA adapter

Status: local scaffold, not a live Space. Go-live: **HOLD**. The process binds to `127.0.0.1` unless Gary's own yes and `AUREON_HF_LISTENER=1` are both set. Live trading is off.

Licence: **MIT**, the same licence as the Aureon OS [`LICENSE`](https://github.com/RA-CONSULTING/Aureon-OS/blob/a00f744d2e686e916e45b81dd4222408c368e305/LICENSE).

Events come from the QGITA adapter `QGITAMarketAnalyzer.analyze`. The Space does not reimplement the detector and does not show the adapter's signals object.

The bundled series is a replay of `data/de440_timeseries.csv`, column `Lambda`. The committed record tags that series cited-unverified and says it is not public market data. Link: [qgita_snr.json](https://github.com/RA-CONSULTING/Aureon-OS/blob/a00f744d2e686e916e45b81dd4222408c368e305/reports/measured/qgita_snr.json).

| Figure | Value | Label |
| --- | --- | --- |
| Adapter FTCP count on the derived series | 0 | cited |
| Adapter lighthouse count on the derived series | 0 | cited |
| Detection rate | HOLD | HOLD |
| False-alarm rate | HOLD | HOLD |

A count from a fresh adapter call in this process is labelled inferred. Schumann f0: **null**, **HOLD**.

Trade readiness: **HOLD**. Auris joined to Lambda: **HOLD**.

This Space makes no track-record, return, or performance claim. Refused imports: aureon.exchanges, aureon.trading, unified_margin_trader, aureon.bots, aureon.bots_intelligence, aureon.bridges, aureon.scanners. No keys are present.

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
