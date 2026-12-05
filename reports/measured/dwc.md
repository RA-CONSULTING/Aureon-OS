# HNC-DWC Computing Proof (aureon.dwc-proof.v1)

Generated: `2026-12-03T14:08:39+00:00`

**Status: `pass`** — `13/13` critical checks ok.

## Reproduction

- quantum table max |Δ| vs published: `2.22e-16` (fresh, in-process)
- Table 4 max |Δ| vs paper values: `0.0004` (vendored package)

| Reduced-budget v2 cell | untrained | trained (measured) | energy on answer |
|---|---|---|---|
| obsidian|BV|2 | 0.185 | 0.972 | 4.59% |
| obsidian|Grover1|2 | 0.176 | 0.954 | 3.66% |
| obsidian|Grover1|3 | 0.060 | 0.797 | 0.58% |

> Reduced budget: 150 emitter + 900 plane cycles per cell on this machine (paper: 700 + 6000 across six seeds).

## Headline (qubit-equivalents, vendored published results)

| Quantity | Measured | Reference |
|---|---|---|
| N=2 BV (v2) | 0.994 | Willow 0.980 |
| N=2 Grover1 (v2) | 0.993 | Willow 0.973 |
| N=3 Grover1 (v2) | 0.891 | ideal one-query 0.78; best processor 0.772 |
| N=3 Grover1 energy on answer | 0.65% | paper: 0.65% |
| N=4 BV / Grover1 (v2) | 0.547 / 0.239 | below processors |
| CHSH classical wave | 1.414 | ≤ 2 (classical bound) |

## Critical checks

- [x] quantum_table_reproduced_exactly
- [x] published_table4_matches_paper
- [x] reduced_budget_v2_training_improves_over_untrained
- [x] n2_bv_meets_willow
- [x] n2_grover_meets_willow
- [x] n3_grover_above_ideal_one_query_bound
- [x] n3_grover_beats_all_modelled_processors
- [x] n3_grover_energy_cost_under_2pct
- [x] n4_below_processors_bv
- [x] n4_below_processors_grover
- [x] chsh_classical_at_or_below_2
- [x] chsh_processors_exceed_2_4
- [x] material_independence_within_0p01

## Claim boundary

All figures are numerical simulations. Quantum tables and CHSH are re-derived here from the official module (deterministic, exact match required). The six-seed Table 4 numbers are the seed-locked vendored package outputs (integrity-checked against the paper); this machine (4 cores, ~100x slower BLAS than the paper's reference) only re-runs a reduced-budget v2 training. Success is normalised to detected power: at N=3 Grover the paper's 0.89 costs 0.65% of emitted power on the answer detector. No hardware measurement, no entanglement, no scaling advantage beyond N=3.
