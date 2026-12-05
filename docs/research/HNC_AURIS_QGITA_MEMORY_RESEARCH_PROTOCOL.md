# HNC / Auris / QGITA Memory Research Protocol

## Claim boundary

This protocol tests whether Aureon's HNC, Auris, and QGITA logic can make **better bounded scheduling decisions** for a memory-constrained workload. It does not make physical RAM larger, turn 4 GB into 4 TB, change BIOS timings or voltages, alter the pagefile, or establish a quantum-memory effect.

The large target is a **sparse logical namespace**, capped at 4 TiB. A deterministic SHAKE-256 function generates a unit only when that unit is accessed. No 4 TiB file is created and no untouched namespace is allocated. The output digest proves that each controller performed the same logical reads, not that a 4 TiB physical store exists.

All deterministic results are labelled `synthetic` for the workload and `measured_local` for the host telemetry. A pilot is always `exploratory`. The integration gate remains `HOLD` even when a confirmation analysis passes; integration requires a separate review and approval.

## Experimental design

Each randomized block contains one segment for each arm:

| Arm | Policy | Purpose |
|---|---|---|
| `fixed` | Unchanging worker, queue, cache, and chunk settings | Fixed-policy baseline |
| `reactive` | Ordinary RAM-pressure thresholds with the same bounds | Conventional adaptive control |
| `research` | HNC state, Auris consensus, and QGITA regime signals | Candidate controller |

The block seed determines one shared access schedule for all three arms. Arm order is shuffled within the block. Each segment uses a fresh cache and controller. Confirmation mode uses fresh worker processes and held-out block seeds are required for a later replication report.

The research controller has 12 or more decision windows. HNC runs with `auto_persist=False` and a new isolated state path. Auris receives a small read-only telemetry vault. QGITA receives normalized memory-pressure observations and becomes active after its required 10 samples. No production ThoughtBus, market analyzer singleton, exchange adapter, or canonical HNC history is used.

Controllers may change only:

- worker count;
- pending queue capacity;
- bounded cache entries; and
- chunk size.

The bounds clamp every decision and cap estimated payload bytes. They do not authorize arbitrary allocations or operating-system changes.

## Safety preflight and aborts

The CLI records read-only host and firmware inventory, RAM availability, commit charge, swap, disk space, AC state, and matching Aureon launcher/monitor processes. It refuses to run when resource floors fail or an Aureon launcher/health monitor is present.

The deterministic defaults are deliberately small: 1 GiB logical namespace, 4 MiB actual reads per arm, 12 windows, two maximum workers, and a 16 MiB controller-payload ceiling. Actual reads are capped at 256 MiB per segment, blocks at 100, and warmup units at 4096. The micro-pilot can be made smaller with `--logical-gib` and `--read-mib`. Logical namespace size and actual bytes read are separate measurements.

A run aborts on low available RAM, excessive process-tree private bytes, low disk space, or its deadline. Owned child processes are tracked and cleaned up. Telemetry sampling is bounded. Cold-cache and warm-cache runs are labelled separately.

No BIOS, voltage, timing, pagefile, startup, trading, exchange, or production-launcher setting is part of this protocol.

## HNC φ² memory-tensor calibration

The optional `hnc_phi2_tensor` research variant is an HNC-only ablation. It does not load Auris, QGITA, LambdaEngine, or NumPy. The original `hnc_auris_qgita` variant remains unchanged and selectable, so reports from the two controllers cannot be silently conflated.

The variant specializes the existing HNC memory convolution $\Theta_n = \sum_k w_k\Phi_{n-k}$ to a scalar, equivalent to a symmetric $1\times1$ field. Its normalized causal kernel is:

$$w_k \propto \phi^{-2k}$$

This kernel and the φ²-scaled grow/shrink actions are **new benchmark research choices**, not constants supplied by the HNC paper. The scalar implementation avoids NumPy import overhead; a focused test checks its numerical result against `aureon/harmonic/hnc_memory_feedback_tensor.py`.

Calibration uses fresh workers and two independent seed sets. Twelve candidates vary the tensor horizon, gain, and chunk ceiling. The selection rule maximizes the worse of the two preregistered margins: memory improvement minus 5%, or throughput change plus 5%. The top three training candidates advance to validation. The reserved final seed is recorded but never executed by the calibration script.

```powershell
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_tensor_calibrate.py --dry-run
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_tensor_calibrate.py
```

The 2026-11-21 calibration used training seed `20261123`, validation seed `20261124`, and reserved final seed `20261126`. It selected a three-sample horizon, gain 1.0, a 32-entry cache ceiling, and a 16 KiB chunk ceiling. The reserved confirmation used ten blocks and 64 MiB actual reads per arm:

```powershell
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode deterministic --profile confirmation --blocks 10 --logical-gib 4096 --seed 20261126 --research-variant hnc_phi2_tensor --tensor-horizon 3 --tensor-gain 1.0 --tensor-max-cache 32 --tensor-max-chunk-kib 16 --tensor-max-workers 2
```

The held-out result was `no_demonstrated_benefit`: peak private memory was 0.55% higher and mean throughput was 10.87% lower than reactive control. All 30 runs passed quality gates and all ten blocks had identical work and digests. See [the calibration record](../../reports/research/aureon_memory_phi2_calibration.json) and [the held-out report](../../reports/research/aureon_memory_phi2_tensor_heldout.json). The final seed has now been consumed and must not be reused as a future held-out seed.
## Legacy HNC with Project Druid calibration

The `hnc_legacy_druid` variant uses `LambdaEngine` with its documented original echo gain `AUREON_HNC_BETA=0.25`, set only inside the fresh benchmark worker. Runtime checks require α = 0.35, g = 2.5, β = 0.25, and τ = 10 samples. Each research trace records SHA-256 hashes of `aureon/core/aureon_lambda_engine.py` and `aureon_fusion/knowledge/whitepapers/EPAS_Unified_Architecture_v2.md`.

This is current `LambdaEngine` with its legacy echo semantics, not a checkout of the complete historical engine. Auris and QGITA are not loaded in this HNC-only variant. The legacy HNC Λ signal is the tensor input, so it is load-bearing rather than cosmetic.

Project Druid supplies the HNC constants and coherence values Γ = 0.35 and Γ = 0.945. It does not define a cache/chunk scheduler. The benchmark therefore explicitly introduces this new mapping:

- Γ at or below 0.35 forces a bounded shrink.
- Between 0.35 and 0.945, coherence scales the HNC adjustment linearly.
- Γ at or above 0.945 permits the full adjustment.
- Tensor gain, horizon, cache, chunk, and worker ceilings remain bounded calibration inputs.

Calibration used training seed `20261127`, validation seed `20261128`, and reserved final seed `20261129`. It selected a three-sample horizon, gain 0.9, a 32-entry cache ceiling, and a 64 KiB chunk ceiling. The final configuration was not retuned after seeing the reserved result.

The reserved result was `no_demonstrated_benefit`. Mean peak private memory decreased by 0.164%, below the required 5% and with an interval including zero. Mean throughput decreased by 1.017%; its 95% interval of −4.167% to +2.133% passed the 5% non-inferiority gate. All 30 runs passed quality gates and all ten blocks had identical work and digests. See [the legacy-Druid calibration record](../../reports/research/aureon_memory_legacy_druid_calibration.json) and [the legacy-Druid held-out report](../../reports/research/aureon_memory_legacy_druid_heldout.json). Seed `20261129` is now consumed and cannot be reused as a future held-out seed.
### Continuous 100-warmup / 128-measurement experiment

The earlier 20-window result did not test accumulated HNC history. The temporal experiment fills the engine's 100-sample history before measurement, then retains the same controller, previous action, cache, and HNC state for 128 measured decisions. Each arm performs 16 MiB of warmup reads and 64 MiB of measured reads. Warmup output, bytes, duration, and controller CPU are recorded separately. Measured digests, telemetry, latency, throughput, and peak-memory sampling begin only after warmup.

Four candidates were frozen before temporal training: horizons 8 and 21, gains 0.9 and 1.0, 32 cache entries, 64 KiB chunks, and two workers. Training seed `20261201` shortlisted two candidates; validation seed `20261202` selected horizon 21 and gain 0.9. Seed `20261203` remained unexecuted until the final comparison. A separate timing smoke used seed `20261130` and did not select a candidate.

The ten-block reserved result was:

| Controller | Mean peak private memory | Mean steady-state throughput |
|---|---:|---:|
| Reactive | 23,918,182.4 bytes | 14,348,617.20 B/s |
| Fixed | 24,707,481.6 bytes | 20,549,286.57 B/s |
| Legacy HNC + Druid temporal | 24,083,660.8 bytes | 13,937,836.96 B/s |

| Paired effect | Result | 95% interval |
|---|---|---|
| Peak memory | **+165,478.4 bytes (+0.692%)** | −0.676% to +2.059% |
| Throughput | **−2.863%** | −13.456% to +7.730% |
| p95 latency | −0.0002596 s | −0.0008369 s to +0.0003178 s |

The throughput non-inferiority gate passed because the lower interval bound is above −5%. The primary memory gate failed: the long-run controller used more memory than reactive on average. Latency improved in the point estimate, but its interval included zero. The decision was `no_demonstrated_benefit`.

HNC dynamics were not frozen. Across research traces, mean Λ was +0.0898 during the first ten warmup decisions and −0.1070 during the last 20 measured decisions. Shrink reasons increased from 11 of 100 early decisions to 159 of 200 late decisions. Coherence was `0.5` in every trace, so the Druid coherence gate did not vary; this is a property of the current legacy `LambdaEngine`, not evidence of adaptive coherence.

All 30 runs passed quality gates. Every trace contained 228 decisions, all arms completed identical warmup and measured reads, and both warmup and measured digests matched within every block. No reserved-seed result was used during calibration.

Reproduce the already-consumed experiment with:

```powershell
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_tensor_calibrate.py --research-variant hnc_legacy_druid --temporal
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode deterministic --profile confirmation --blocks 10 --read-mib 64 --windows 128 --controller-warmup-windows 100 --controller-warmup-read-mib 16 --seed 20261203 --research-variant hnc_legacy_druid --tensor-horizon 21 --tensor-gain 0.9 --tensor-max-cache 32 --tensor-max-chunk-kib 64 --tensor-max-workers 2 --output reports/research/aureon_memory_legacy_druid_temporal_heldout.json
```

See [the temporal calibration record](../../reports/research/aureon_memory_legacy_druid_temporal_calibration.json), [the continuity smoke](../../reports/research/aureon_memory_legacy_druid_temporal_smoke.json), and [the temporal held-out report](../../reports/research/aureon_memory_legacy_druid_temporal_heldout.json). Raw candidate reports are under `reports/research/legacy_druid_temporal_calibration/`. These are steady-state results after warmup, not cold-start measurements. Seeds `20261130`, `20261201`, `20261202`, and `20261203` are consumed for their respective roles.

### Online memory self-calibration protocol

The `hnc_legacy_druid_online` variant adds measured-memory calibration without changing the legacy HNC constants or the bounded action space. It is a separate variant; all fixed-gain results remain unchanged.

Before the new training seed is executed, the learning rule is fixed as follows:

- Five gains are centered on 1.0 with offsets −0.50, −0.25, 0.0, +0.25, and +0.50, clipped to the existing safe interval [0.5, 1.5].
- Gains run round-robin in dwell intervals of five or ten controller decisions during the existing 100-decision warmup. At least two complete rounds are required.
- The next window's process private bytes and completed-window throughput are attributed to the preceding gain. RSS is an explicit fallback only when private bytes are unavailable.
- At the first measured decision, every candidate must have outcomes. Candidates must retain at least 95% of the best candidate's mean throughput. Among those candidates, the calibrator selects the lowest mean process memory, with the lower gain breaking an exact tie.
- The selected gain then freezes for all 128 measured decisions. HNC state and temporal feedback continue; only gain learning stops. No measured-phase outcomes can change the selected gain.
- Every decision records its calibration phase, candidate gains, selected gain, and sample counts. The first measured decision also records the complete candidate summary and selection rule.

This candidate-internal 95% screen is not a substitute for the experiment's reactive-control throughput non-inferiority test. Calibration is part of the algorithm and runs independently inside each research block, including on the reserved workload; experimenters do not inspect or manually adjust its per-block selections. Online calibration can manage only the bounded cache, chunk, queue, and worker settings. It cannot increase physical RAM.

Four candidates vary tensor horizon {8, 21} and dwell {5, 10}. The reserved training, validation, and final seeds are `20261204`, `20261205`, and `20261206`. No result for these seeds existed when this rule was added.
#### Online calibration result

Training seed `20261204` and validation seed `20261205` selected horizon 8 and five-step dwell intervals. Validation memory was 0.812% higher than reactive and throughput was 1.164% lower. The two validation blocks selected different gains, 0.75 and 1.5, showing that the warmup estimates were not stable across workloads.

The configuration remained unchanged for the ten-block reserved run on seed `20261206`:

| Controller | Mean peak private memory | Mean steady-state throughput |
|---|---:|---:|
| Reactive | 23,994,777.6 bytes | 10,552,443.72 B/s |
| Fixed | 24,319,590.4 bytes | 15,785,876.98 B/s |
| Online-calibrated legacy HNC | 25,321,472.0 bytes | 10,470,104.17 B/s |

| Paired effect | Result | 95% interval |
|---|---|---|
| Peak memory | **+1,326,694.4 bytes (+5.529%)** | **+4.444% to +6.614%** |
| Throughput | **−0.780%** | −12.848% to +11.288% |
| p95 latency | −0.00001153 s | −0.00012004 s to +0.00009698 s |

The memory interval is entirely in the harmful direction. Throughput non-inferiority passed, but the primary memory gate failed decisively and the decision was `no_demonstrated_benefit`.

The online algorithm itself executed as specified. Each gain received 20 outcomes in every research block, calibration froze after exactly 100 warmup decisions, and all 128 measured decisions used the frozen gain. Eight blocks selected 0.5, one selected 0.75, and one selected 1.5. Thus the negative result is not explained by missing samples, accidental continued learning, or a reset at the phase boundary. Warmup mean-memory selection did not generalize to lower post-warmup peak memory.

All 30 runs passed quality gates, all traces contained 228 decisions, and warmup and measured work and digests matched within every block. Seed `20261206` was executed only after selection was complete and must not be used to tune another confirmation run. Independent smoke seed `20261207` verified timing and trace completeness without selecting the candidate grid.

Reproduce the consumed experiment with:

```powershell
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_tensor_calibrate.py --research-variant hnc_legacy_druid_online
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode deterministic --profile confirmation --blocks 10 --read-mib 64 --windows 128 --controller-warmup-windows 100 --controller-warmup-read-mib 16 --seed 20261206 --research-variant hnc_legacy_druid_online --tensor-horizon 8 --tensor-gain 1.0 --tensor-max-cache 32 --tensor-max-chunk-kib 64 --tensor-max-workers 2 --online-calibration-dwell-windows 5 --output reports/research/aureon_memory_legacy_druid_online_heldout.json
```

See [the online calibration record](../../reports/research/aureon_memory_legacy_druid_online_calibration.json), [the online smoke](../../reports/research/aureon_memory_legacy_druid_online_smoke.json), and [the online held-out report](../../reports/research/aureon_memory_legacy_druid_online_heldout.json). Raw reports are under `reports/research/legacy_druid_online_calibration/`. This is evidence against this specific online gain-selection law, not a general claim that all possible memory calibration methods must fail.

### Closed-loop harmonic swarm protocol

The `hnc_closed_loop_swarm` variant is an architecture change, not another gain adjustment to the failed Druid adapters. It uses the repository's actual `LambdaEngine`, two eight-dimensional `SwarmAgent` instances, one `Cluster`, `ClusterCoherence`, and `Cluster.realize()` feedback. It does not import NumPy, SciPy, Auris, QGITA, ThoughtBus, exchange code, or canonical live-field state.

Each decision supplies six real normalized `SubsystemReading` values: system pressure, process memory relative to the protocol ceiling, previous-action payload, throughput health from a bounded log ratio, cache fill, and error rate. The engine runs with a new state path, `vault=None`, and `auto_persist=False`. Six centered telemetry values plus $\tanh(\Lambda)$ and $2\psi-1$ form the cluster context. After HNC step τ, `echo_signal` forms the cluster's delayed echo vector. Source hashes and actual HNC/swarm constants are recorded in every research trace.

The three fixed action directions are grow, shrink, and a neutral zero hold vector. Neutral hold avoids giving the hold action an artificial alignment advantage. The cluster updates both agent recursions and their probability simplexes, measures rolling coherence, and steers the joint proposal. The selected action is fed back through `Cluster.realize()` so realized actions affect later steering. The agents' unused `substrate()` methods are not represented as additional active oscillators.

Errors, available RAM at or below twice the configured emergency floor (normally 256 MiB), or process-memory ratio of at least 0.85 force a bounded shrink after the harmonic update. The existing 128 MiB emergency abort remains unchanged. This absolute guard replaced a pilot-stage 0.85 system-pressure override because the first smoke showed that host pressure could keep every decision in hard override and prevent a genuine harmonic-control test. Cold cluster coherence holds. Negative coherence prevents growth. Otherwise the largest joint probability mass selects the action with lexical tie-breaking. Grow and shrink affect workers, queue, cache, and chunk size; the ceiling remains two workers, queue two, 32 cache entries, and 64 KiB chunks.

The causal tests replay real controllers against neutralized $\Lambda/\psi$, removed echo, frozen agent updates, and forced negative coherence. They require actual actions to change, not merely labels or source hashes. Execution spies count the real engine, agent, cluster, and coherence calls. Further tests change only past memory samples and verify later actions change, then change only a future sample and verify the earlier action trace is identical.

Four candidates vary swarm alpha {0.2, 0.3} and eta {1.0, 1.5}. Selection uses the binary-envelope memory and throughput margins. Training seed `20261208`, validation seed `20261209`, and reserved seed `20261210` had not been executed when this protocol was added. Timing smokes use seeds `20261211` and `20261212`, distinct from training, validation, reserved confirmation, and all earlier consumed seeds. The first smoke exposed the hard-override issue above; the second checks the corrected guard before training.
## Harmonic-substrate success criterion

The research goal is not merely to show that HNC state evolves or that a parameter can be calibrated online. The goal is a working harmonic substrate that outperforms conventional binary control on identical work while using the repository's harmonic systems as load-bearing computation.

Reports therefore include a `substrate_goal_passed` field in addition to the original reactive-primary decision. The substrate goal requires:

- the original complete-block, correctness, memory-effect, and reactive-throughput gates;
- at least 5% lower peak memory than the lower-memory binary arm within each block, with the paired 95% interval below zero; and
- throughput non-inferiority within 5% of the faster binary arm within each block, using the paired interval lower bound.

This per-block minimum-memory/maximum-throughput envelope is deliberately conservative and may combine fixed and reactive strengths. It prevents calling a result better than binary when only the weaker conventional arm was beaten. It does not open the integration gate by itself.
## Measurements and decision

Each segment records:

- requested and completed logical reads, generated bytes, cache hits/misses, and SHA-256 output digest;
- process-tree peak/mean RSS and private bytes where exposed by `psutil`;
- system available RAM, commit charge, hard page faults where exposed, swap, and disk free space;
- throughput, p50/p95/p99 chunk latency, controller CPU time, errors, and quality gates; and
- the research controller's HNC/Auris/QGITA trace.

The primary paired effect is `research - reactive` within a valid block. The memory metric is peak private bytes, with an explicit RSS fallback when private bytes are unavailable. A confirmation decision of `improvement_observed` requires at least 10 complete valid blocks, identical reads and digests, a 95% interval showing lower memory, at least 5% mean memory improvement, and the pre-registered 5% throughput non-inferiority guard. Paired-effect intervals use Student's t distribution with the exact available degrees of freedom; intervals below 30 observations remain exploratory and cannot open the integration gate. Latency and controller overhead remain visible so a slower, smaller run is not mislabeled as a win.

Invalid, negative, null, and inconclusive outcomes are retained. No physical-capacity claim is allowed by the result schema.

## Commands

From the repository root, using the existing virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_aureon_memory_research.py tests/test_aureon_bluetooth_battery_logic.py --basetemp C:\Users\samle\Temp\pytest-memory-research -p no:cacheprovider
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode deterministic --dry-run
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode deterministic --profile pilot --logical-gib 0.00390625 --read-mib 0.25
```

Scale the sparse namespace without creating a large file only after smaller runs pass:

```powershell
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode deterministic --profile pilot --logical-gib 1024 --read-mib 4
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode deterministic --profile pilot --logical-gib 4096 --read-mib 4
```

Confirmation defaults to ten blocks, fresh processes, a 4 TiB logical namespace, and 64 MiB actual reads per arm. It should be run only after the pilot has established safe settings and acceptable runtime:

```powershell
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode deterministic --profile confirmation
```

Reports are written below `reports/research/` and conform to [the versioned result schema](schemas/AUREON_MEMORY_RESEARCH_V1.schema.json).

## Live Bluetooth workload

Live BLE is a second workload, not a battery experiment. It requires a valid deterministic report and verifiable AC power:

```powershell
.\.venv\Scripts\python.exe scripts\benchmarks\aureon_memory_research.py --mode live-ble --profile pilot --deterministic-report reports\research\aureon_memory_deterministic_micro_pilot.json
```

Every active arm and the radio-off reference runs in a fresh worker process. The optional Windows WinRT publisher starts as an owned child of that worker, so worker telemetry includes the complete publisher process tree without carrying imports, allocators, or model state between arms. The current repository has no independent advertisement observer. Consequently, publisher startup can be observed, but actual over-the-air advertisement cadence is **not** assumed or fabricated. Active live runs remain exploratory and fail cadence-dependent quality gates until an independent measured-cadence observer is added. Any invalid live run makes the CLI exit nonzero. The existing Bluetooth battery protocol and its inconclusive battery evidence are not reused as RAM evidence.

## Integration gate

Do not wire this controller into the normal Aureon runtime from a pilot. A later integration proposal needs repeated held-out results, identical correctness, bounded paging and disk use, no leaked processes, acceptable latency/overhead, and explicit user approval. Until then, Aureon remains stopped and the research controller is an offline benchmark only.
