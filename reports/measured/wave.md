# Wave Substrate Proof (aureon.wave-proof.v1)

Generated: `2026-12-02T14:19:43+00:00`

**Status: `pass`** — `12/12` critical checks ok.

## Gate audits

| Modality | Gate A (closed − open) | Gate B (quartz eff − obs eff) | Null margin (closed − null) | Passed |
|---|---|---|---|---|
| rf | +7.62 dB (CL 8.35 / OL 0.73) | +0.0192 | +7.11 dB | A=True, B=True, N=True |
| acoustic | +7.61 dB (CL 2.46 / OL -5.15) | +0.0000 | +2.36 dB | A=True, B=False, N=True |

## Wave compute engine (free-running routing holdout)

| Modality | trained_real | shuffled_null | random_phase | vs chance | vs null | vs random |
|---|---|---|---|---|---|---|
| rf | 1.0000 | 0.2750 | 0.1750 | +0.7500 | +0.7250 | +0.8250 |
| acoustic | 1.0000 | 0.1750 | 0.0000 | +0.7500 | +0.8250 | +1.0000 |

## Critical checks

- [x] rf_gate_a
- [x] rf_gate_b
- [x] rf_null_control
- [x] acoustic_gate_a
- [x] acoustic_null_control
- [x] rf_routing_accuracy_beats_chance
- [x] rf_routing_beats_shuffled_null
- [x] rf_routing_beats_random_phase
- [x] acoustic_routing_accuracy_beats_chance
- [x] acoustic_routing_beats_shuffled_null
- [x] acoustic_routing_beats_random_phase
- [x] deterministic_arms_repeat_identically

## Claim boundary

All figures are measurements internal to this diffraction kernel stack (Gate A/B/Null arms, shuffled-geometry nulls, seeded random-phase baselines, chance level 0.25). This report does not claim standing against external quantum or classical hardware.

> Diagnostic: logic_table_accuracy (XOR ridge readout) saturates at 1.0 for every geometry on this fixture and is carried as a diagnostic only; routing_accuracy under free-running drift is the discriminative compute figure.
