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

## Boundary

- **Simulation only:** every node is simulated or a replayed simulation.
- **Per round, not per shot:** the claim is per parallel query round. Helios could also vote over shots, but sequentially.
- **Grover node count grows as 2^N.**
- **Pool reuse:** N = 8 needs 96 nodes but the pool holds 64 slice8 nodes, so 32 are reused copies.
