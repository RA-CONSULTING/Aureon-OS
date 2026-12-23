# Aureon OS Blind Exchange Walk-Forward Backtest & Speed Audit

- Generated: `2026-12-23T10:03:15+00:00` (`elapsed=43.51s`, `orders_placed=0`)
- Real exchange symbols: `27` (Binance + Kraken 15m OHLCV)
- Strict chronological split: Burn-In `2026-12-14T00:15:00+00:00` → Blind Holdout `2026-12-19T13:15:00+00:00` to `2026-12-23T05:45:00+00:00`
- Overall Verdict: **`PASS`**

## Blind Holdout Comparison Across Horizons

| Horizon | Model | N | Hit% | Dir% | Brier | ECE | BSS | Avg Gross% | Avg Net% | Top-10% p vs Hit% |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 15m | Legacy Pre-Fix | 4450 | 8.9% | 47.3% | 0.0823 | 0.0491 | -0.0124 | +0.0052% | -0.6924% | p=0.175 vs 12.6% (+0.006%) |
| 15m | New Raw (Pre-PAVA) | 4450 | 9.0% | 47.6% | 0.1267 | 0.1877 | -0.5488 | +0.0065% | -0.6911% | p=0.501 vs 13.3% (-0.006%) |
| 15m | New Calibrated (Blind) | 4450 | 9.0% | 47.6% | 0.0798 | 0.0209 | +0.0241 | +0.0065% | -0.6911% | p=0.170 vs 14.8% (+0.011%) |
| 30m | Legacy Pre-Fix | 4450 | 14.6% | 48.3% | 0.1243 | 0.0431 | +0.0031 | +0.0042% | -0.6934% | p=0.236 vs 19.8% (-0.006%) |
| 30m | New Raw (Pre-PAVA) | 4450 | 14.7% | 48.7% | 0.1460 | 0.1306 | -0.1643 | +0.0069% | -0.6907% | p=0.501 vs 18.0% (-0.013%) |
| 30m | New Calibrated (Blind) | 4450 | 14.7% | 48.7% | 0.1205 | 0.0208 | +0.0390 | +0.0069% | -0.6907% | p=0.245 vs 22.0% (+0.004%) |
| 1h | Legacy Pre-Fix | 4450 | 20.9% | 48.4% | 0.1636 | 0.0433 | +0.0104 | -0.0058% | -0.7034% | p=0.319 vs 25.8% (-0.012%) |
| 1h | New Raw (Pre-PAVA) | 4450 | 21.1% | 48.8% | 0.1700 | 0.0708 | -0.0197 | -0.0014% | -0.6990% | p=0.501 vs 22.2% (-0.054%) |
| 1h | New Calibrated (Blind) | 4450 | 21.1% | 48.8% | 0.1594 | 0.0309 | +0.0443 | -0.0014% | -0.6990% | p=0.349 vs 27.9% (-0.003%) |
| 4h | Legacy Pre-Fix | 4450 | 32.0% | 48.6% | 0.2156 | 0.0581 | +0.0087 | -0.2002% | -0.8978% | p=0.425 vs 35.7% (-0.097%) |
| 4h | New Raw (Pre-PAVA) | 4450 | 32.2% | 49.0% | 0.2099 | 0.0784 | +0.0380 | -0.1907% | -0.8883% | p=0.501 vs 34.8% (-0.223%) |
| 4h | New Calibrated (Blind) | 4450 | 32.2% | 49.0% | 0.2050 | 0.0537 | +0.0608 | -0.1907% | -0.8883% | p=0.467 vs 33.5% (-0.361%) |

## 15m Directional Diagnostics by 24h Extension (`z = |chg24h| / sigma_24h`)

| Extension Bucket | N | New Hit% | New Dir% | New Gross% | Mean-Rev Dir% | Mean-Rev Gross% |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0-0.5_flat | 3596 | 8.9% | 47.7% | +0.0032% | 47.3% | -0.0016% |
| 0.5-1.2_trend | 811 | 9.2% | 47.5% | +0.0212% | 47.5% | -0.0212% |
| 1.2-2.0_extended | 33 | 9.1% | 48.5% | +0.0101% | 45.5% | -0.0101% |
| 2.0+_blowoff | 10 | 30.0% | 50.0% | +0.0019% | 50.0% | -0.0019% |

## Speed, Invariants & Live HNC Convergence

- Matrix calibration (874 live pairs): median `486.04 ms`, max `555.15 ms`
- Unified backtest cycle: `78.33 ms`
- HNC `LambdaEngine.step()`: `485.08 ms` for 1,000 steps (`2061.5` steps/sec)
- HNC 1,000-step attractor: `Λ_mean=7.8381`, `tanh_max=0.6731` (nonsaturated!)
- Invariants (`NaNs=0`, `out_of_range=0`, `sub_noise_leaks=0`): **`True`**
