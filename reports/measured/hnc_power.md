# HNC Powering & Calibration Receipt (aureon.hnc-power.v1)

Generated: `2026-12-03T17:13:27+00:00` · **status: `pass`**

## Calibration (measured, held)

- fit status: `hold` · installed: `False`
- fit_full on the merged live trace passed holdout-vs-mean and beta-stability, but the fitted parameters predicted the unseen tail marginally worse than the shipped defaults (0.999958 vs 0.999987 R2), so the no-regression guard held them back. Defaults remain in effect.

## Fusion HNC core: blind → powered

| Field | Before | After |
|---|---|---|
| input_count | 0 | 5 |
| coherence Γ | 0.5 (0.5 fallback) | 0.4959928847638737 (measured) |
| lambda_t | 55.290342828698996 | 56.99751465790677 |

## Live feeders

| File | Before age | After age |
|---|---|---|
| real_time_data.json | 1282051.6 s | 19.8 s |
| schumann_state.json | 1282051.6 s | 50.5 s |

## Metacognition snapshot (indicative)

| Metric | Before | After |
|---|---|---|
| self_coherence | 0.7235 | 0.5784 |
| divergence | 0.192 | 0.0181 |
| truth_status | real_derived | real_derived |

## Safety gates

- gate switchboard: `{"status": "pass", "grounded": true, "panel_evidence_ratio": 0.8571, "critical_passed": 19, "critical_total": 19, "informational_passed": 9, "informational_total": 9, "check_count": 28}`

## DWC organ

- `{"cell": "obsidian:BV:2", "phase": "planes", "success": 0.996047, "energy_on_answer": 0.05271899, "best_success": 0.996852}`

## Instrument note

The isolated observer benchmark cannot run beside the production live daemon: it correctly refuses with lambda_history_commit_failed_rollback (shared state lock), so its baseline zeros are an instrument artifact, not a field failure. Live-trace and fusion-core telemetry are the valid instruments here.

## Claim boundary

Measured operational state, no orders, no threshold tuning, simulation and live telemetry only. Calibration was measured and correctly held (no regression install).
