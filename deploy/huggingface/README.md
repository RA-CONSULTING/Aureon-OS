---
title: Aureon OS / HNC Live Telemetry
emoji: 🌀
colorFrom: indigo
colorTo: yellow
sdk: docker
app_port: 7860
suggested_hardware: cpu-basic
license: mit
short_description: Real-time Aureon OS live telemetry, multi-exchange mirror & HNC
models:
  - GaryLeckey/aureon-7b
---

# Aureon OS / Harmonic Nexus Core — Live Real-Time Telemetry Space

*The gods do not speak in words. They speak in ratios.*

This is the public, real-time Aureon OS telemetry mirror and HNC evidence deployment running 24/7 on Hugging Face Spaces. An isolated pre-unset read-only collector streams live multi-exchange portfolio balances, open positions, recent fills, global CFD/crypto quotes, space-weather & seismic substrates, HNC coherence (`Γ` / `Λ(t)`), QGITA, Auris, Seer, Lyra, Quadrumvirate alignment, and Cloud Metabolic Sustainability — while the public HTTP edge remains strictly read-only (`orders_placed_by_space=0`, zero credentials in web worker processes).

- Source: [RA-CONSULTING/Aureon-OS](https://github.com/RA-CONSULTING/Aureon-OS)
- Model and evaluation: [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b)
- Isambard data: [GaryLeckey/aureon-isambard-data](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data)
- Isambard runs: [GaryLeckey/aureon-isambard-runs](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs)
- Remaining archive: [GaryLeckey/aureon-isambard-archive](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive)

## Explore Live Endpoints

- `/` serves the real-time Aureon OS Live Telemetry & Cognitive Organism Dashboard (auto-refreshing every 4 seconds).
- `/api/live/telemetry` returns the sanitized real-time multi-exchange, planetary, HNC, Quadrumvirate, and metabolic JSON feed.
- `/app/` serves the rebuilt Aureon Operator React console.
- `/hnc/` is the accessible HNC deterministic replay & evidence view.
- `/api/hnc/status` reads the live HNC organ and canonical field state.
- `/api/hnc/replay` compares a fresh rerun with the committed HNC record, with multiverse off and on.
- `/api/hnc/organism-replay` labels recorded circulation separately from the seed `20261024` synthetic fault block.
- `/healthz` is process liveness (`200`). `/readyz` remains strict aggregate CUDA own-model readiness (`200` on GPU when `GaryLeckey/aureon-7b` is loaded; `503` on `cpu-basic` where the 14 GB 7B weight loader is intentionally held idle to protect 16 GB RAM).

## Security & Single-Executor Boundary

**Order execution inside this public Space is unconditionally disabled (`AUREON_LIVE_TRADING=0`, `AUREON_DISABLE_REAL_ORDERS=1`, `AUREON_DISABLE_EXCHANGE_MUTATIONS=1`).** Live order authority remains on the primary private executor so two instances never conflict on broker sessions. Encrypted Hugging Face Space Secrets are read once into a sealed in-memory vault by the isolated read-only collector and immediately scrubbed from `os.environ`; `supervisord`, `nginx`, `operator`, `demo_api`, and `frontend` run with zero credentials in memory or environment, and every public telemetry snapshot is recursively scrubbed against secret keys, emails, account numbers, deal IDs, paths, and secret substrings.
