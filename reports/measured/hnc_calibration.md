# HNC Parameter Calibration (aureon.hnc-calibration.v1)

Generated: `2026-12-23T09:36:07+00:00` · **status: `pass`** · installed: `True`

## Trace

- `state/hnc_live_trace.jsonl.2` — absent
- `state/hnc_live_trace.jsonl.1` — absent
- `state/hnc_live_trace.jsonl` — 1796 rows (1796 new), sha256 `dce353caa1eaaeaf…`
- merged: 1796 samples, steps 218745..220540

Split: train 1257 / holdout 539 (chronological)

## Fit

- raw: α=0.100801 g=0.1 β=0.991885 τ=10 · train R²=0.98788
- installed: α=0.46156 g=0.1 β=0.92 τ=10 Δt=5 (β clamped into stability island)

## Holdout (unseen tail)

| Params | R² | RMSE | std |
|---|---|---|---|
| defaults | 0.948982 | 0.331739 | 1.468708 |
| fitted (raw β) | 0.98801 | 0.160824 | 1.468708 |
| fitted (clamped β) | 0.983358 | 0.189468 | 1.468708 |

## Acceptance

- [x] holdout_beats_mean
- [x] holdout_rmse_below_std
- [x] beta_within_stability_island
- [x] observer_active_not_saturated
- [x] holdout_not_worse_than_defaults

## Commands

- calibrate: `python -m aureon.evaluation.hnc_calibration`
- rollback: `delete state/hnc_fitted_params.json and aureon_fusion/state/hnc_fitted_params.json, then restart hnc_live_daemon + hnc_core`
- after_proof: `python -m aureon.observer.benchmark --duration 300 --tag after-fitted`

## Claim boundary

Fit of the live LambdaEngine master equation on the recorded live trace; holdout metrics are out-of-sample on the chronological tail. Safety thresholds (Queen veto, Auris bands, QGITA gates) were not tuned.
