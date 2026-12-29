---
title: Aureon OS / HNC Live Telemetry
emoji: 🌀
colorFrom: indigo
colorTo: yellow
sdk: docker
app_port: 7860
suggested_hardware: cpu-basic
license: mit
short_description: Real-time Aureon OS live telemetry & HNC console
models:
  - GaryLeckey/aureon-7b
  - GaryLeckey/aureon-7b-knowledge-hats
  - GaryLeckey/aureon-hnc-v2-ogham32
---

# Aureon OS / Harmonic Nexus Core — Live Real-Time Telemetry Space

*The gods do not speak in words. They speak in ratios.*

This is the public, real-time Aureon OS telemetry mirror and HNC evidence deployment running 24/7 on Hugging Face Spaces. An isolated pre-unset read-only collector streams live multi-exchange portfolio balances, open positions, recent fills, global CFD/crypto quotes, space-weather & seismic substrates, HNC coherence (`Γ` / `Λ(t)`), QGITA, Auris, Seer, Lyra, Quadrumvirate alignment, and Cloud Metabolic Sustainability — while the public HTTP edge remains strictly read-only (`orders_placed_by_space=0`, zero credentials in web worker processes).

- Source: [RA-CONSULTING/Aureon-OS](https://github.com/RA-CONSULTING/Aureon-OS)
- Canonical 7B Model: [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b)
- Modular LoRA Knowledge Hats: [GaryLeckey/aureon-7b-knowledge-hats](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats) (`conversational_lora`, `coding_lora`, `gpnc_residual_lora`)
- HNC Harmonic LLM v2: [GaryLeckey/aureon-hnc-v2-ogham32](https://huggingface.co/GaryLeckey/aureon-hnc-v2-ogham32) (5-bit Ogham32 + 1.750-bit GPNC + 36-ch OCDM)
- Public MCP Mirror: [GaryLeckey/aureon-public](https://huggingface.co/GaryLeckey/aureon-public)
- Isambard Data & SFT Corpora: [GaryLeckey/aureon-isambard-data](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data)
- Isambard Runs & Benchmarks: [GaryLeckey/aureon-isambard-runs](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs)
- Consolidated Archive: [GaryLeckey/aureon-isambard-archive](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive)

## Consolidated December 2026 Intelligence Stack Included

This Space runs from the consolidated `RA-CONSULTING/Aureon-OS` `main` branch including:
- **Origami + Russian-Doll Live Knowledge Streamer**: 5-bit Ogham32 lossless wavepacket folding, 36-channel discrete Fresnel OCDM, singleton ChirpBus, 64-bit Gödel-Prime Simplicial Mycelia, and 4-shell `aureon/plumber/` AES-256-GCM enclave sealing with fail-closed low-`Γ` quarantine.
- **27-Domain / 43-Provider Keyless Open-Source Ingestion Hub**: Live real-time streaming & recursive multi-hop `pull_the_thread` entity gathering (`15/15` verified live benchmark).
- **Frontier Physics Compute & 13-Organ Unified Metacognitive Reasoner**: Exact PDE/ODE/Hamiltonian/RNS-CRT/Bell-CHSH engines unified with `ThoughtStreamLoop`, `WaveSwarmMetacognition`, and `QueenConscience`.
- **Dual-Layer Sovereign Coding Organism**: Multi-Hat LoRA (`conversational`, `coding`, `base_only`) paired with live Python stdlib introspection, Layer 01 algorithm spec streaming, depth-4 multi-bug AST beam-search self-repair, isolated `python -I` Test Pilot verification, and continual replay crystallization.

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
