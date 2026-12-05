# HNC Diffractive Wave Computing: simulation code

Code, seeds and results for G. Leckey, "Feedback-Trained Diffractive Wave Computing with the Harmonic Nexus Core: Design, Simulation, and a Small-Scale Benchmark Against Noisy Quantum Processors" (2026).

All results are numerical simulations.

## Requirements
- Python >= 3.11 (tested on 3.14.4)
- numpy 2.5.5, scipy 1.18.1, matplotlib
- Stage 2 (and Stage 5, which imports it) needs the Aureon-OS source for the QGITA detector:
  `git clone https://github.com/RA-CONSULTING/Aureon-OS.git` into this folder, tested at commit `4c3600e3a344c78325473d40bba841252caa361c`.
  You can also point the environment variable `AUREON_OS` at an existing checkout.

## Run order
Run every command from this folder. Each stage writes `results.json` into its own folder, and `make_figures.py` draws that stage's figures.

| Stage | Script | Paper section | Runtime (8 cores) |
|---|---|---|---|
| 1 | `stages/hnc-obsidian-sim/hnc_obsidian_sim.py` | Table 1 (Gate A, nulls, logic) | ~6 min |
| 2 | `stages/hnc-fwm-injection/hnc_fwm_injection_sim.py` | Table 1 (FWM, Auris, timing) | ~1 min |
| 3 | `stages/hnc-quantum-benchmark/hnc_quantum_benchmark.py` | Sec. 3, CHSH | ~5 min |
| 4 | `stages/hnc-qim-calibration/hnc_qim_calibration.py` | Table 2, Fig. 2 | ~8 min |
| 5 | `stages/hnc-surge-window/hnc_surge_window.py` | Table 3, Fig. 3 | ~2 min |
| 6 | `stages/hnc-dwc-v2/hnc_dwc_v2.py` | Table 4, Figs. 4-5 | ~19 min |

Stages 3-6 import Stage 1; Stages 4-6 read `stages/hnc-quantum-benchmark/results.json`. The `results.json` files included here are the ones reported in the paper.

## Licence
[Choose a licence, e.g. MIT or Apache-2.0]
