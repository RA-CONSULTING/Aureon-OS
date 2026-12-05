# HNC Wave-Computer Swarm in Aureon-OS

`aureon.swarm.wave_computer` runs HNC diffractive wave-computer (HNC-DWC) nodes as a Harmonic Swarm, using the existing `QueenGate` and `CausalEchoBus` unchanged.

## How the doctrine maps

| Harmonic Swarm | Wave-computer swarm |
|---|---|
| Agent | One HNC-DWC node: 16 emitters at 5 GHz, 5 obsidian plates, 5 × 64-pixel HNC phase planes |
| Cluster (≥ 2 agents, never one) | One problem slice held by R replica nodes (R = 3–7) |
| Soft mass | Each node's detection event for the round; joint mass = vote fractions |
| Γ (measured, `None` while warming) | Calibration coherence: rolling accuracy over 32 known-answer probe shots |
| QueenGate | Actualizes each slice's answer. Below `WAVE_GAMMA_CRIT` (0.5), the slice is refused and flagged for HNC recalibration |
| CausalEchoBus | Realized rounds only (action index per slice); refused rounds go to the UED |
| HNC recursion | HNC SPGD on the node's phases from noisy detector reads, with Casimir flow across a group of 8 during training |

"Casimir flow" is the agent-fluid coupling: agents are treated as molecules, and their mass flows toward the best agents' phase centroid. It is software coordination, not vacuum Casimir physics.

## Use

```python
from aureon.swarm.wave_computer import build_grover_company, build_bv_company, GroverOracle

co = build_grover_company(8)          # calibrated recipe: 32 slices x 3 replicas = 96 nodes
co.calibrate()                        # warms every slice's Γ with known-answer probes
r = co.query(GroverOracle(8, 173))    # one parallel round -> {"answer", "correct", "refusals", ...}
print(co.run(1000)["success"], co.report()["beats_helios"])
```

Training new nodes requires the physics simulation. Set `AUREON_HNC_DWC_SIM` to the folder that holds `hnc-obsidian-sim/`, `hnc-quantum-benchmark/` and `hnc-dwc-v2/`:

```python
from aureon.swarm.wave_backends import HNCDWCSimBackend
from aureon.swarm.wave_computer import train_casimir_group
group = [HNCDWCSimBackend(70000 + i, "slice8") for i in range(8)]
train_casimir_group(group)            # 6000 HNC cycles with Casimir flow, then 600-cycle attenuator calibration
```

## Backends

| Backend | What it is | Trainable |
|---|---|---|
| `RecordedNodeBackend` | A calibrated node replayed from its measured output distribution (shipped pool `data/hnc_dwc_pool_v3.json`: 64 slice8, 64 slice4, 24 bv2) | No; retraining is refused by name |
| `HNCDWCSimBackend` | The full v2 physics simulation | Yes; reports itself DARK if the code is absent |
| `ToyLinearBackend` | A small random linear map for tests | Yes; not a hardware model |

## Validated recipe (through the QueenGate, 4000 rounds)

Each configuration is the cheapest that beats Quantinuum Helios at its best Grover iteration count by at least 2 standard errors.

| N | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|
| Grover nodes | 14 | 28 | 28 | 24 | 48 | 96 |
| Swarm success | 0.934 | 0.928 | 0.854 | 0.692 | 0.654 | 0.639 |
| Helios | 0.924 | 0.891 | 0.805 | 0.660 | 0.480 | 0.299 |

Bernstein–Vazirani uses 3 nodes per 2-bit block (12 at N = 8). Success was 0.999–1.000 at every N, against Helios's 0.995–0.999.

## In the metacognitive loop (`aureon.swarm.wave_metacognition`)

On every 4th organism breath (`AUREON_WAVE_SWARM_EVERY`), before the whole-body blend, the **wave-swarm organ** checks the calibrated patch and feeds the result into every thought process that reads the field.

| Step | What happens | Who reads it |
|---|---|---|
| Sentinel check | Grover N = 6 (24 nodes) and BV N = 8 (12 nodes) are built from the shipped pool. Γ is warmed with probes, then 200 new query rounds run through the QueenGate. The Helios margin is taken over a rolling 2000-round window | n/a |
| Local field | The organ's own LambdaEngine (`state/wave_swarm_lambda.json`) steps on four readings: wave_gamma_min, wave_gamma_mean, wave_helios_confidence and wave_recipe_integrity, plus the canonical field | n/a |
| Sub-field `hnc_wave_swarm` | Published to `symbolic.life.subfield` | `blend_field` → every LambdaEngine producer and the MetacognitionMonitor's self-agreement |
| Trace `hnc_wave_swarm_calibration` | One row per check, stamped `substrate: simulated`, `truth_status: real_derived` | MetacognitionMonitor signal `wave_swarm`; Queen metacognition `_deep_review` reading `meta_wave_swarm`; consciousness catalog surface `hnc_wave_swarm`; `GET /api/wave-swarm` |
| Concern `hnc.wave_swarm.recalibrate` | Raised if a slice falls below Γ_crit, a sentinel is significantly below Helios (z < −2), or the recipe or pool differs from the calibrated patch (pool sha256 `77b4c37f…`) | ThoughtBus subscribers |

Stale rows (older than 1 h) are `no_data`. `status()` and the API route only read. Opt out with `AUREON_WAVE_SWARM_BREATH=0`. Each check takes about 0.3 s.

## Boundary

- **Simulation only:** every node is simulated or a replayed simulation.
- **Per round, not per shot:** the claim is per parallel query round. Helios could also vote over shots, but sequentially.
- **Grover node count grows as 2^N.**
- **Pool reuse:** N = 8 needs 96 nodes but the pool holds 64 slice8 nodes, so 32 are reused copies.
