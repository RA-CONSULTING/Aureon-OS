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
| `HNCDWCSimBackend` | The full v2 physics simulation, shipped in `aureon.swarm.hnc_dwc_physics` (bit-identical to the study code) | Yes |
| `PhysicalNodeBackend` | A rig on USB serial or TCP speaking AUREON-WAVE/1; substrate is what the rig declares | No; it trains on its own hardware |
| `RigEmulator` | Serves any backend over AUREON-WAVE/1 on a local TCP port, for tests and rig bring-up; always declares `simulated` | n/a |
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

## How every thought travels the wave system (`aureon.swarm.wave_relay`)

The organism daemon installs the **wave relay** at boot. It taps every thought on the ThoughtBus through one `"*"` subscription. The bus's own topic delivery is unchanged; the relay runs alongside it.

1. **Carrier.** Each thought becomes a wave carrier:
   - **frequency:** its topic family's band on the Solfeggio plan from `aureon_lattice`, 396–963 Hz, plus a 0.6 Hz family channel;
   - **amplitude:** vitality, 1.0 for vital, 0.5 for normal, 0.25 for low priority;
   - **coherence:** the blended field Γ at that moment.
2. **Receiver nodes.** Tuned receivers pick up by resonance, using `amplitude / (1 + ((f − f0)/bw)²) ≥ threshold`. There is one receiver per band and a broadband `vital_monitor`. Organs add their own with `add_receiver` or `tune_to(family)`.
3. **Baton relay.** The baton passes from receiver to receiver, strongest first. Vital handoffs are written to `state/baton_relay.jsonl`, the file the baton monitor and viewer already read.
4. **Chirp bus.** Vital thoughts become 8-byte chirps. The **chirp pump** hears every chirp from every process and frees the ring. A `ChirpListener` lets any process hear every chirp with its own cursor.

| Band | Hz | Families |
|---|---|---|
| UT | 396 | risk, system, validation, alert, error |
| RE | 417 | execution, orca, opportunity, miner, harvest |
| MI | 528 | symbolic, hnc, harmonic, auris, love |
| FA | 639 | mycelium, bridge, hive, chain, persona, mirror |
| SOL | 741 | market, probability, timeline, intelligence, research |
| LA | 852 | meta, metacognition, queen, goal, organism, skill, task |
| SI | 963 | vault, accounting, memory, standing, runtime |

Before this, nothing read the chirp ring. It filled after 511 chirps, and every later emit was undelivered.

Health is written to trace `wave_relay_status` each breath. MetacognitionMonitor reads it as signal `wave_relay`, scored as vital chirp delivery. It is also exposed in the catalog surface `wave_relay` and at `GET /api/wave-relay`. Opt out with `AUREON_WAVE_RELAY=0`.

## Plug and play on any device (`wave_device`, `wave_bootstrap`, `wave_realdata`)

At boot the organism daemon calls `ensure_wave_swarm_built` on its own thread, so boot never waits (about 1.5 s of work):

1. **Profile.** `profile_device()` reads the OS, usable CPUs, RAM, free disk, load, NVIDIA GPUs, USB serial ports, USB SDRs and configured rig endpoints. It also times a node read on the shipped physics.
2. **Plan.** `plan_build()` picks the worker count: CPUs − 1, capped at 0.4 GB of RAM per worker. It builds in the order bv2, then slice8, then slice4, up to the shipped composition (24 / 64 / 64). Stack seeds are unique to the device. Under 1.5 GB free RAM, it runs `replay_only` (shipped pool, nothing built).
3. **Aureon writes the build as a skill.** The Code Architect writes `wave_build_<device>`, whose code calls the wave primitives with the plan's numbers. Aureon's SkillValidator checks it (static safety, Queen, harmonic alignment), the SkillLibrary stores it, and the SkillExecutor runs it. If the validator blocks it, the same steps run directly and `build_skill.json` records the block.
4. **Rigs.** One `HELLO AUREON-WAVE/1` goes to every configured endpoint (`AUREON_WAVE_NODES`, `state/wave_swarm/wave_nodes.json`) and, if pyserial is installed, every USB serial port. Each instance is then probed with 1000 shots, and the rig is admitted by the rule below.
5. **Ground-up training.** A background process (`nice 10`, resumable) trains fresh Casimir groups of 8 at the full recipe. Each node is measured and admitted or refused.
6. **Pool.** Admitted rig nodes, then admitted device-built nodes, replace shipped nodes one for one. Every recipe size holds while the device takes over its own swarm. The organ reads this pool and stamps each check with `composition`, `build` progress and `substrate`: `simulated`, `hybrid` (some nodes declare physical) or `physical`.

**Admission rule** (fixed before any node was built), applied to the node's measured P:
- probe accuracy (mean of the diagonal) ≥ Γ_crit 0.5;
- swarm score ≥ the 25th percentile of the shipped pool's nodes of the same kind.

For rigs, the shipped scores are computed from P measured with the same number of shots.

### AUREON-WAVE/1

Each message is one ASCII line in each direction:

| Host sends | Rig replies |
|---|---|
| `HELLO AUREON-WAVE/1` | `NODE <id> <slice8\|slice4\|bv2> <physical\|simulated> <windows>` |
| `SHOT <instance>` | `DET <window>` |
| `COUNTS <instance> <n>` (optional) | `COUNTS <c0> … <cW-1>`; or `ERR …`, after which the host falls back to single shots |

Windows: slice8 = 9, slice4 = 5 (items plus "none"), bv2 = 4. A rig that misreports its windows or does not speak the protocol is refused. Aureon can verify a rig's behaviour, not its physics.

### Real-data tasks

`realdata_check` takes one live snapshot: Aureon's market feed if it has enough pairs, otherwise Kraken's public full ticker through the read-only HTTP guard. It runs two tasks:
- **Grover N = 6:** which of the 64 most-traded USD pairs moved most since the open;
- **BV N = 8:** the up/down pattern of the 8 most-traded pairs.

Every answer is checked against the classical truth. The result is published as `wave.realdata.result` and added to each organ check (`AUREON_WAVE_REALDATA=0` turns it off). The oracle is built from data already read, so this is a real-input check, not a speedup.

### Environment

| Variable | Default | Effect |
|---|---|---|
| `AUREON_WAVE_BOOTSTRAP` | 1 | 0 skips the whole plug-and-play step |
| `AUREON_WAVE_BUILD` | 1 | 0 = replay_only (no training) |
| `AUREON_WAVE_BUILD_WORKERS` | CPUs − 1 | cap on training processes |
| `AUREON_WAVE_BUILD_TARGET` | `bv2:24,slice8:64,slice4:64` | nodes to build per kind |
| `AUREON_WAVE_BUILD_CYCLES` | 6000 | HNC cycles per node (lower only for tests) |
| `AUREON_WAVE_BUILD_IN_TESTS` | 0 | under pytest, boot never builds and training never starts unless this is 1 |
| `AUREON_WAVE_STATE_DIR` | `state/wave_swarm` | profile, plan, nodes, rigs, skill record, train log |
| `AUREON_WAVE_NODES` | none | comma-separated rig endpoints: `tcp://host:port`, `serial:///dev/ttyUSB0?baud=115200`, `serial://COM3` |
| `AUREON_WAVE_AUTOPROBE_SERIAL` | 1 | 0 = never probe USB serial ports |
| `AUREON_WAVE_SERIAL_DENY` | none | ports never to touch |
| `AUREON_WAVE_RIG_TIMEOUT` / `AUREON_WAVE_RIG_PROBE_SHOTS` | 1.0 s / 1000 | handshake timeout and calibration shots |
| `AUREON_WAVE_DEVICE_POOL` | 1 | 0 = organ uses the shipped pool only |
| `AUREON_WAVE_REALDATA` / `AUREON_WAVE_REALDATA_ROUNDS` | 1 / 20 | live real-data check per organ check |

CLI: `python -m aureon.swarm.wave_bootstrap status|profile|build|train`. Read-only surfaces: `GET /api/wave-device` and catalog surface `wave_device`.

### With the `aureon.wave` substrates

- **Same physics as the official package.** The shipped physics (`aureon.swarm.hnc_dwc_physics`) is bit-identical to the official HNC-DWC package in `aureon/wave/dwc/official/stages`. `tests/test_wave_plugplay.py` checks this whenever that package is present. Setting `AUREON_HNC_DWC_SIM=aureon/wave/dwc/official/stages` makes `HNCDWCSimBackend` run the official code directly.
- **In `GET /api/substrates`.** The consolidated payload (and `/api/organism`, `/api/pulse`) carries a `swarm` section next to the wave and DWC lanes. It holds the latest organ self-check (state, substrate, composition, sentinels, real-data check) and this device's build progress (built, admitted, training, skill status, rigs). It is read from the trace and `state/wave_swarm/` only, and never writes.

## Boundary

- **Simulation unless a rig says otherwise:** shipped and device-built nodes are simulated. A rig's `physical` substrate is its own declaration, and Aureon checks only its measured behaviour.
- **Per round, not per shot:** the claim is per parallel query round. Helios could also vote over shots, but sequentially.
- **Grover node count grows as 2^N.**
- **Pool reuse:** N = 8 needs 96 nodes but the pool holds 64 slice8 nodes, so 32 are reused copies.
- **Real data:** the oracle marks an answer already computed classically; no speedup claim.
- **A stock PC has no wave hardware:** on a device with no rig, "ground-up" means training simulated nodes on its own CPUs.
