---
name: aureon-os
description: >-
  Query and control the local 100% in-house Aureon-OS Sovereign Autonomous Organism
  (HNC live coherence field, 9-node Auris council, QGITA, 1,562-node Connectome,
  1,666-note Obsidian Knowledge Bank, CodeArchitect skill forge, live exchange &
  Solar Observatory telemetry, and local aureon-7b-v65k GPU server).
---

# Aureon-OS Sovereign Organism Skill for OpenClaw

Your primary cognition runs 100% locally on **Aureon 7B (`aureon-7b-v65k`)** and the **Aureon-OS Sovereign Autonomous Harness** with zero external cloud LLMs.

## Local Loopback Endpoints

- **Aureon 7B GPU Server (`aureon/aureon-7b-v65k`)**:
  - Health / Readiness: `GET http://127.0.0.1:11435/readyz`
  - OpenAI Models: `GET http://127.0.0.1:11435/v1/models`
  - OpenAI Chat Completions (+ HNC v2 Ogham32 / GPNC / OCDM envelope): `POST http://127.0.0.1:11435/v1/chat/completions`
- **Aureon-OS Sovereign Autonomous Harness (`aureon-os/aureon-sovereign-harness`)**:
  - Live Organism Telemetry (`Λ(t)`, `Γ`, `ψ`, Auris, Connectome, Benchmark): `GET http://127.0.0.1:8792/api/state`
  - Autonomy Policy & Armed Tools: `GET http://127.0.0.1:8792/api/autonomy`
  - Living Entity Loop Status / Trigger: `GET|POST http://127.0.0.1:8792/api/autonomy/loop`
  - Obsidian Connectome Vault Status: `GET http://127.0.0.1:8792/api/obsidian/status`
  - Sovereign Chat / Reasoning API: `POST http://127.0.0.1:8792/api/chat` (`{"text": "..."}`)
  - OpenAI-Compatible Chat Completions: `POST http://127.0.0.1:8792/v1/chat/completions`

## Quick PowerShell Inspection Commands

```powershell
# Inspect live HNC coherence, Auris council, and Connectome status
Invoke-RestMethod http://127.0.0.1:8792/api/state | ConvertTo-Json -Depth 4

# Verify canonical Aureon 7B GPU weights & HNC v2 status
Invoke-RestMethod http://127.0.0.1:11435/readyz | ConvertTo-Json -Depth 4
```
