# Wave & Substrates dashboard surface

The SaaS view of Aureon OS's substrate integrations: the obsidian-wave lane, the
HNC-DWC computing organ, and the HNC calibration/power receipts. Read-only.

## Where it comes from

| Endpoint | Builder | Sources |
|---|---|---|
| `GET /api/substrates` | `aureon/saas/substrates.py::build_substrates_payload` | live: `state/wave_live_status.json`, `state/dwc_live_status.json`; receipts: `reports/measured/{wave,dwc,hnc_calibration,hnc_power}.json` |
| `GET /api/cognition/substrates` | `aureon/saas/cognitive.py::substrates_surface` | same builder (sixth cognition surface) |
| embedded | `build_organism_payload()` (`aureon/saas/gateway.py`) | same builder, appears in `/api/organism` and `/api/pulse` |
| agent tool | `substrate_status` (`mcp/aureon_public/tools.py`) | same files, cited only |

- Auth: behind the operator gate (`Bearer AUREON_OPERATOR_API_KEY` / Supabase JWT).
  Tenant-visible read-only (`GET /api/substrates`, `GET /api/cognition/substrates`
  are in `_TENANT_SHOWCASE`).
- Provenance: `truth_status: real_derived` when any cited file exists; every
  section degrades to `available:false / no_data` when its file is missing.
  `sources` lists file availability + age; `claim_boundary` states the limits.

## Live lanes

- **Wave** — dashboard organ `wave_dashboard` (`aureon/wave/dashboard.py`) on
  `127.0.0.1:13337`, supervised by the organism launcher. Writes its status file
  every 2 s and publishes `obsidian_wave.substrate_live` to the thought bus
  every 5 s (`aureon/wave/live_state.py`). Gates A/B/Null come from the
  background audit, not from a synthetic counter.
- **HNC-DWC** — organ `dwc_worker` (`aureon/wave/dwc/worker.py`) training the
  paper's engine from noisy detector readings; status file
  `state/dwc_live_status.json`. Proof: `reports/measured/dwc.json` (13/13
  critical checks at last run; N=2 parity/exceed vs noise-modelled processors,
  N=3 detected-power result at 0.65% energy cost, N=4 below processors,
  classical CHSH 1.41).
- **HNC calibration/power** — `reports/measured/hnc_calibration.json` (measured
  fit, holdout-gated, currently HOLD so defaults remain) and
  `reports/measured/hnc_power.json` (feeder powering receipt; fusion core
  `input_count` 0→5, Γ fallback→measured).

## What it does NOT do

- No orders, no exchange access, no engine construction inside a GET.
- No fabricated fallbacks: missing data renders `no_data`, never a value.
- Not a quantum-equivalence claim: the DWC lane is a classical wave computer;
  its N=3 result above the one-query bound is normalised to detected power and
  costs 0.65% of emitted energy (see the proof's claim boundary).

## Frontend

Card "Wave & Substrates — live integration lanes" on the **Systems & Coverage**
page (`frontend/src/shell/pages/SystemsCoveragePage.tsx`), polling
`/api/substrates` every 5 s via `fetchSubstrates()` in
`frontend/src/services/apiClient.ts`. Shows wave step/SNR, DWC J/ηE/cycles,
proof check counts, calibration/power status and source freshness; honest
offline state when the gateway is down.

## Operations

```
python -m aureon.wave.dashboard                 # standalone dev UI (port 13337)
python -m aureon.evaluation.hnc_calibration     # measured fit (holdout-gated)
python -m aureon.evaluation.dwc_proof           # measured DWC proof
python -m aureon.evaluation.measured_proof      # refresh reports/measured/index.json
```
