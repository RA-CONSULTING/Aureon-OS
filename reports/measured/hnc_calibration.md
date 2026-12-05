# HNC Parameter Calibration (aureon.hnc-calibration.v1)

Generated: `2026-12-03T16:38:59+00:00` · **status: `hold`** · installed: `False`

## Trace

- `state/hnc_live_trace.jsonl.2` — 5504 rows (5504 new), sha256 `68d1857895248304…`
- `state/hnc_live_trace.jsonl.1` — 9099 rows (9099 new), sha256 `fb78a4e0de90c396…`
- `state/hnc_live_trace.jsonl` — 1688 rows (1688 new), sha256 `8b962d59ec868697…`
- merged: 16291 samples, steps 1..16626

Split: train 11403 / holdout 4888 (chronological)

## Fit

- raw: α=0.059214 g=2.630843 β=1.00001 τ=1 · train R²=0.999995
- installed: α=0.059214 g=2.630843 β=1.00001 τ=1 Δt=5

## Holdout (unseen tail)

| Params | R² | RMSE | std |
|---|---|---|---|
| defaults | 0.999987 | 0.315314 | 87.802249 |
| fitted (raw β) | 0.999958 | 0.572174 | 87.913211 |
| fitted (clamped β) | 0.999958 | 0.572174 | 87.913211 |

## Acceptance

- [x] holdout_beats_mean
- [x] holdout_rmse_below_std
- [x] beta_within_stability_island
- [ ] holdout_not_worse_than_defaults

## Commands

- calibrate: `python -m aureon.evaluation.hnc_calibration`
- rollback: `delete state/hnc_fitted_params.json and aureon_fusion/state/hnc_fitted_params.json, then restart hnc_live_daemon + hnc_core`
- after_proof: `python -m aureon.observer.benchmark --duration 300 --tag after-fitted`

## Claim boundary

Fit of the live LambdaEngine master equation on the recorded live trace; holdout metrics are out-of-sample on the chronological tail. Safety thresholds (Queen veto, Auris bands, QGITA gates) were not tuned.
