"""
The Wave-Computer Swarm — HNC diffractive wave computers run as a Harmonic Swarm.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

The Harmonic Swarm doctrine, carried onto HNC-DWC hardware nodes (16 emitters
at 5 GHz, 5 obsidian plates, 5 × 64-pixel HNC-programmable phase planes):

* **Agent = one wave-computer node.** It is trained and calibrated by the
  HNC from noisy detector readings only, never from a model of its own stack.
* **No node owns a task.** A problem slice is held by a CLUSTER of R ≥ 2
  replica nodes; a one-node cluster is refused with the reason named. The
  calibrated recipe runs R = 3–7.
* **Soft mass, never hard votes.** Each node contributes the detection event
  of its shot as probability mass over its detector windows; the cluster's
  joint mass is the mean. Ties are broken by a hash-seeded jitter of 1e-9:
  deterministic, and unbiased between windows.
* **Queen's Gate.** Each slice's answer is actualized by the existing
  QueenGate (island of stability, b46 tighten-only, conscience veto). Γ for a
  wave cluster is CALIBRATION COHERENCE: the rolling fraction of known-answer
  probe shots the cluster got right. It is measured, it reads ``None`` while
  warming, and a cluster below WAVE_GAMMA_CRIT is refused and flagged for HNC
  recalibration.
* **Realized-only memory.** A query round whose every slice actualized writes
  ONE increment (the action index per slice) to the CausalEchoBus. A refused
  round parks its ensemble in the UED.
* **Casimir flow (training only).** This is the agent-fluid coupling, with
  agents as molecules and mass flowing toward the high-J agents' phase
  centroid (β_c) and viscosity aligning momenta (ν). It is software
  coordination, not vacuum Casimir physics. It passed its pre-registered test
  (8/8 swarms, p = 0.004) and was kept.

Calibrated recipe (Dec 2026 campaign, pre-registered screens, fresh-seed
confirmation):
    train in groups of 8 with Casimir flow (β_c 0.01, ν 0.1), 6000 HNC cycles,
    half the objective weight on "none"; then HNC-tune per-window detector
    attenuators (600 cycles) on the swarm score. Dropped after failing their
    screens: 12000 cycles, annealed δ, training directly on the swarm score.

Nodes to beat Quantinuum Helios at its best Grover iteration count, in ONE
parallel query round, by >= 2 standard errors through the QueenGate
(simulation): N=3..8 → 14, 28, 28, 24, 48, 96 nodes. BV: 3 nodes per 2-bit
block.

HONESTY BOUNDARY: the numbers come from simulation. The claim is per ROUND,
not per shot (Helios could vote over sequential shots). Grover node count
grows as 2^N. Nodes are replayed from a simulated pool, or run in the physics
simulation; hardware is a separate step.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import hashlib
from collections import deque
from typing import Any, Callable, Sequence

import numpy as np

from aureon.swarm.memory_bus import CausalEchoBus
from aureon.swarm.queen_gate import QueenGate
from aureon.swarm.wave_backends import KINDS, load_pool

__all__ = [
    "HNC_DELTA", "HNC_MOMENTUM", "HNC_GAIN", "HNC_STEP", "HNC_CYCLES",
    "CASIMIR_BETA", "CASIMIR_NU", "CASIMIR_TEMP", "CASIMIR_GROUP",
    "ATT_CYCLES", "ATT_DELTA", "ATT_FLOOR", "NONE_WEIGHT", "WAVE_GAMMA_CRIT", "WAVE_BETA",
    "GROVER_RECIPE", "HELIOS_GROVER_BEST", "HELIOS_BV",
    "WaveNodeAgent", "CalibrationCoherence", "WaveCluster", "WaveCompany",
    "GroverOracle", "BVOracle", "build_grover_company", "build_bv_company",
    "hnc_spgd", "node_objective", "vote3", "swarm_score", "calibrate_attenuators",
    "train_casimir_group",
]

# ── named constants — the calibrated recipe, never inline magic ─────────────
HNC_DELTA = 0.15         # ± perturbation (rad)
HNC_MOMENTUM = 0.82
HNC_GAIN = 1.5
HNC_STEP = 0.72
HNC_CYCLES = 6000        # 12000 tested and dropped (worse)
CASIMIR_BETA = 0.01      # flow toward the J-weighted phase centroid
CASIMIR_NU = 0.1         # viscosity: momentum alignment
CASIMIR_TEMP = 0.02      # softmax temperature on agent J
CASIMIR_GROUP = 8        # agents co-trained together
ATT_CYCLES = 600         # detector-attenuator calibration
ATT_DELTA = 0.05
ATT_FLOOR = 0.02
NONE_WEIGHT = 0.5        # fraction of the training objective on the "none" window
WAVE_GAMMA_CRIT = 0.5    # a cluster right on < half its probes is refused
WAVE_BETA = 0.9          # echo coupling, inside the island of stability
#: cheapest configuration per N that beats Helios by >= 2 standard errors when run
#: through the QueenGate (4000 rounds, shipped pool): (node kind, replicas per slice)
GROVER_RECIPE: dict[int, tuple[str, int]] = {
    3: ("slice4", 7), 4: ("slice4", 7), 5: ("slice8", 7),
    6: ("slice8", 3), 7: ("slice8", 3), 8: ("slice8", 3),
}
#: Quantinuum Helios references (noise-modelled, same benchmark as the paper)
HELIOS_GROVER_BEST = {3: 0.924, 4: 0.891, 5: 0.805, 6: 0.660, 7: 0.480, 8: 0.299}
HELIOS_BV = {2: 0.9986, 4: 0.9972, 6: 0.9966, 8: 0.9947}


def _seed(*parts: Any) -> int:
    return int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:8], "big")


def _rng(*parts: Any) -> np.random.Generator:
    return np.random.default_rng(_seed(*parts))


# ═════════════════════════════════════════════════════════════════════════════
# Agents, coherence, clusters
# ═════════════════════════════════════════════════════════════════════════════
class WaveNodeAgent:
    """One HNC-DWC node as a swarm agent. Its soft mass is the detection event of its shot."""

    def __init__(self, backend: Any, agent_id: str | None = None):
        self.backend = backend
        self.agent_id = str(agent_id or backend.node_id)
        self.kind = backend.kind
        self.actions = list(backend.labels)
        self.p: dict[str, float] = {a: 1.0 / len(self.actions) for a in self.actions}
        self.last_window: int | None = None

    def shoot(self, instance: int, rng: np.random.Generator) -> dict[str, float]:
        w = self.backend.detect(instance, rng)
        self.last_window = w
        self.p = {a: float(i == w) for i, a in enumerate(self.actions)}
        return dict(self.p)

    def to_dict(self) -> dict[str, Any]:
        return {"agent_id": self.agent_id, "kind": self.kind, "last_window": self.last_window,
                "p": dict(self.p), "recipe": getattr(self.backend, "recipe", None)}


class CalibrationCoherence:
    """Γ for a wave cluster: rolling fraction of known-answer probe shots answered right."""

    def __init__(self, window: int = 32):
        if window < 3:
            raise ValueError("a calibration window needs at least 3 probes")
        self.window = int(window)
        self._hits: deque[bool] = deque(maxlen=self.window)

    def push(self, correct: bool) -> None:
        self._hits.append(bool(correct))

    @property
    def warm(self) -> bool:
        return len(self._hits) >= self.window

    def gamma(self) -> float | None:
        """Measured probe accuracy; ``None`` while warming — never a placeholder."""
        if not self.warm:
            return None
        return sum(self._hits) / len(self._hits)

    def to_dict(self) -> dict[str, Any]:
        return {"window": self.window, "probes": len(self._hits), "warm": self.warm,
                "gamma": self.gamma()}


class WaveCluster:
    """One problem slice held by R ≥ 2 replica wave-computer nodes."""

    def __init__(self, name: str, agents: Sequence[WaveNodeAgent], *, beta: float = WAVE_BETA,
                 window: int = 32):
        if len(agents) < 2:
            raise ValueError(f"cluster '{name}': a slice is never owned by a single node — "
                             f"couple at least 2 (got {len(agents)})")
        kinds = {a.kind for a in agents}
        if len(kinds) != 1:
            raise ValueError(f"cluster '{name}': replicas must share one node kind (got {sorted(kinds)})")
        self.name = str(name)
        self.agents = list(agents)
        self.kind = self.agents[0].kind
        self.actions = list(self.agents[0].actions)
        self.items = KINDS[self.kind]["items"]
        self.beta = float(beta)
        self.coherence = CalibrationCoherence(window=window)

    def step(self, instance: int, rng: np.random.Generator) -> dict[str, Any]:
        """One parallel shot of every replica → joint soft mass (tie-jittered, seeded)."""
        masses = [a.shoot(instance, rng) for a in self.agents]
        votes = {act: sum(m[act] for m in masses) / len(masses) for act in self.actions}
        jitter = rng.uniform(0.0, 1e-9, len(self.actions))
        joint = {act: votes[act] + float(j) for act, j in zip(self.actions, jitter)}
        return {"cluster": self.name, "votes": votes, "joint_mass": joint,
                "gamma": self.coherence.gamma(), "beta": self.beta,
                "replicas": len(self.agents)}

    def probe(self, instance: int, rng: np.random.Generator) -> bool:
        """A known-answer calibration shot: measures Γ, actualizes nothing."""
        tick = self.step(instance, rng)
        guess = max(tick["joint_mass"], key=tick["joint_mass"].get)
        ok = guess == self.actions[instance]
        self.coherence.push(ok)
        return ok


# ═════════════════════════════════════════════════════════════════════════════
# Oracles
# ═════════════════════════════════════════════════════════════════════════════
class GroverOracle:
    """Marks one of 2^N items; each slice node sees its local item or 'none'."""

    task = "grover"

    def __init__(self, N: int, marked: int):
        if not 0 <= marked < 2 ** N:
            raise ValueError(f"marked item {marked} outside 0..{2 ** N - 1}")
        self.N, self.truth = int(N), int(marked)

    def instance(self, k: int, items: int) -> int:
        local = self.truth - k * items
        return local if 0 <= local < items else items      # 'none' window


class BVOracle:
    """Bernstein–Vazirani secret; block k sees bits (2k, 2k+1)."""

    task = "bv"

    def __init__(self, N: int, secret: int):
        if N % 2 or not 0 <= secret < 2 ** N:
            raise ValueError("BV needs even N and secret in 0..2^N−1")
        self.N, self.truth = int(N), int(secret)

    def instance(self, k: int, items: int = 4) -> int:
        return (self.truth >> (2 * k)) & 3


# ═════════════════════════════════════════════════════════════════════════════
# The company
# ═════════════════════════════════════════════════════════════════════════════
class WaveCompany:
    """Slices under one Queen and one echo bus; one query round = one parallel shot of every node."""

    def __init__(self, task: str, N: int, clusters: Sequence[WaveCluster], *,
                 gamma_crit: float = WAVE_GAMMA_CRIT, tau: int = 1, seed: str = "aureon-wave",
                 veto: Callable[[str], bool] | None = None, meta: dict[str, Any] | None = None):
        if task not in ("grover", "bv"):
            raise ValueError("task must be 'grover' or 'bv'")
        if not clusters:
            raise ValueError("a wave company needs at least one slice")
        names = [c.name for c in clusters]
        if len(set(names)) != len(names):
            raise ValueError(f"duplicate slice names: {sorted(names)}")
        if task == "grover":
            if any(not KINDS[c.kind]["none"] for c in clusters):
                raise ValueError("Grover slices need nodes with a 'none' window")
            if sum(c.items for c in clusters) != 2 ** N:
                raise ValueError(f"slices cover {sum(c.items for c in clusters)} items, need 2^{N}")
        elif len(clusters) != N // 2 or any(c.kind != "bv2" for c in clusters):
            raise ValueError(f"BV over {N} bits needs {N // 2} bv2 blocks")
        self.task, self.N, self.seed = task, int(N), str(seed)
        self.clusters = list(clusters)
        self.bus = CausalEchoBus(tau=tau)
        kw: dict[str, Any] = {"gamma_crit": gamma_crit}
        if veto is not None:
            kw["veto"] = veto
        self.queen = QueenGate(**kw)
        self.ledger: list[dict[str, Any]] = []
        self.meta = dict(meta or {})
        self._t = 0

    @property
    def n_nodes(self) -> int:
        return sum(len(c.agents) for c in self.clusters)

    # ── calibration (Γ) ───────────────────────────────────────────────────
    def calibrate(self, probes: int | None = None) -> dict[str, Any]:
        """Known-answer probes per slice (uniform over its windows) until every Γ is warm."""
        out = {}
        for c in self.clusters:
            r = _rng(self.seed, "probe", c.name)
            n = probes or c.coherence.window
            hits = sum(c.probe(int(r.integers(len(c.actions))), r) for _ in range(n))
            out[c.name] = {"probes": n, "hits": hits, "gamma": c.coherence.gamma()}
        return out

    # ── one query round ───────────────────────────────────────────────────
    def query(self, oracle: GroverOracle | BVOracle) -> dict[str, Any]:
        if oracle.task != self.task or oracle.N != self.N:
            raise ValueError("oracle does not match this company's task/N")
        t = self._t
        self._t += 1
        echo = self.bus.echo(t)
        r = _rng(self.seed, "round", t)
        decisions, ticks, picks = [], [], []
        for k, c in enumerate(self.clusters):
            tick = c.step(oracle.instance(k, c.items), r)
            d = self.queen.actualize(tick["joint_mass"], tick["gamma"], c.beta)
            ticks.append(tick)
            decisions.append(d.to_dict())
            picks.append(d.action)
        actualized = all(p is not None for p in picks)
        answer = self._decode(picks) if actualized else None
        if actualized:
            self.bus.record_realized(t, [float(c.actions.index(p)) for c, p in zip(self.clusters, picks)])
        else:
            ens = {f"{tk['cluster']}:{a}": v for tk in ticks for a, v in tk["votes"].items()}
            self.bus.record_possibilities(t, ens)
        entry = {"t": t, "echo_live": echo is not None, "actualized": actualized, "answer": answer,
                 "truth": oracle.truth, "correct": answer == oracle.truth,
                 "refusals": [d["reasons"] for d in decisions if not d["actualized"]]}
        self.ledger.append(entry)
        return entry

    def _decode(self, picks: list[str]) -> int | None:
        if self.task == "bv":
            return sum(int(p, 2) << (2 * k) for k, p in enumerate(picks))
        claims, base = [], 0
        for c, p in zip(self.clusters, picks):
            if p != "none":
                claims.append(base + c.actions.index(p))
            base += c.items
        return claims[0] if len(claims) == 1 else None      # 0 or ≥2 claims: no answer

    def run(self, rounds: int) -> dict[str, Any]:
        """Seeded random oracles, one query round each; returns the measured success rate."""
        r = _rng(self.seed, "oracles", self.task, self.N)
        mk = GroverOracle if self.task == "grover" else BVOracle
        res = [self.query(mk(self.N, int(r.integers(2 ** self.N)))) for _ in range(rounds)]
        ok = sum(x["correct"] for x in res)
        return {"rounds": rounds, "correct": ok, "success": ok / rounds,
                "refused_rounds": sum(not x["actualized"] for x in res)}

    def report(self) -> dict[str, Any]:
        ref = (HELIOS_GROVER_BEST if self.task == "grover" else HELIOS_BV).get(self.N)
        done = [e for e in self.ledger]
        succ = (sum(e["correct"] for e in done) / len(done)) if done else None
        return {
            "task": self.task, "N": self.N, "nodes": self.n_nodes,
            "slices": [{"name": c.name, "kind": c.kind, "replicas": len(c.agents),
                        "coherence": c.coherence.to_dict()} for c in self.clusters],
            "rounds": len(done), "success": succ, "helios_reference": ref,
            "beats_helios": (succ is not None and ref is not None and succ >= ref),
            "decisions_total": len(self.queen.decisions),
            "decisions_actualized": sum(d.actualized for d in self.queen.decisions),
            "bus": self.bus.to_dict(), "meta": self.meta,
            "boundary": ("simulated wave-computer swarm; claim is per parallel query round, "
                         "not per shot; Grover node count grows as 2^N"),
        }


# ═════════════════════════════════════════════════════════════════════════════
# Builders from the calibrated pool
# ═════════════════════════════════════════════════════════════════════════════
def _draw(nodes: list[Any], n: int, seed: str) -> tuple[list[Any], int]:
    r = _rng(seed, "draw", len(nodes), n)
    idx = list(r.permutation(len(nodes)))
    while len(idx) < n:
        idx += list(r.permutation(len(nodes)))
    return [nodes[i] for i in idx[:n]], max(0, n - len(nodes))


def build_grover_company(N: int, pool: dict[str, list[Any]] | None = None, *, kind: str | None = None,
                         replicas: int | None = None, seed: str = "aureon-wave",
                         gamma_crit: float = WAVE_GAMMA_CRIT) -> WaveCompany:
    """K = 2^N / items slices × R replicas; defaults to the calibrated recipe for N."""
    pool = pool or load_pool()
    dk, dr = GROVER_RECIPE.get(N, ("slice8", 3))
    kind, R = kind or dk, replicas or dr
    s = KINDS[kind]["items"]
    if 2 ** N % s:
        raise ValueError(f"2^{N} items do not split into {kind} slices")
    K = 2 ** N // s
    nodes, reused = _draw(pool[kind], K * R, f"{seed}|grover|{N}|{kind}|{R}")
    clusters = [WaveCluster(f"slice_{k:03d}", [WaveNodeAgent(b, f"{b.node_id}@slice_{k:03d}#{j}")
                                               for j, b in enumerate(nodes[k * R:(k + 1) * R])])
                for k in range(K)]
    return WaveCompany("grover", N, clusters, seed=f"{seed}|grover|{N}", gamma_crit=gamma_crit,
                       meta={"kind": kind, "replicas": R, "slices": K, "reused_pool_nodes": reused})


def build_bv_company(N: int, pool: dict[str, list[Any]] | None = None, *, replicas: int = 3,
                     seed: str = "aureon-wave", gamma_crit: float = WAVE_GAMMA_CRIT) -> WaveCompany:
    pool = pool or load_pool()
    K = N // 2
    nodes, reused = _draw(pool["bv2"], K * replicas, f"{seed}|bv|{N}|{replicas}")
    clusters = [WaveCluster(f"block_{k:02d}", [WaveNodeAgent(b, f"{b.node_id}@block_{k:02d}#{j}")
                                               for j, b in enumerate(nodes[k * replicas:(k + 1) * replicas])])
                for k in range(K)]
    return WaveCompany("bv", N, clusters, seed=f"{seed}|bv|{N}", gamma_crit=gamma_crit,
                       meta={"kind": "bv2", "replicas": replicas, "slices": K, "reused_pool_nodes": reused})


# ═════════════════════════════════════════════════════════════════════════════
# HNC training & calibration (trainable backends only)
# ═════════════════════════════════════════════════════════════════════════════
def hnc_spgd(theta: np.ndarray, objective: Callable[[np.ndarray], float], cycles: int,
             rng: np.random.Generator, delta: float = HNC_DELTA) -> np.ndarray:
    """Aureon HNC: perturb ±δ, read both, normalised difference, momentum 0.82, update."""
    th = np.asarray(theta, float).copy()
    v = np.zeros_like(th)
    for _ in range(cycles):
        dl = delta * rng.choice([-1.0, 1.0], th.size)
        fp, fm = objective(th + dl), objective(th - dl)
        g = (fp - fm) / (abs(fp) + abs(fm) + 1e-12)
        v = HNC_MOMENTUM * v + HNC_GAIN * g * dl
        th = th + HNC_STEP * v
    return th


def _fractions(I: np.ndarray, answers: Sequence[int]) -> np.ndarray:
    return I[list(answers), np.arange(I.shape[1])] / (I.sum(0) + 1e-15)


def node_objective(backend: Any, theta: np.ndarray, rng: np.random.Generator) -> float:
    """One noisy read → training objective (NONE_WEIGHT of it on the 'none' window)."""
    f = _fractions(backend.read(theta, rng), backend.answers)
    if not KINDS[backend.kind]["none"]:
        return float(f.mean())
    s = KINDS[backend.kind]["items"]
    return float((1 - NONE_WEIGHT) * f[:s].mean() + NONE_WEIGHT * f[s])


def vote3(p: Sequence[float], target: int) -> float:
    """Exact probability that a 3-replica plurality (random tie-break) lands on ``target``."""
    q = np.clip(np.asarray(p, float), 0, None)
    q = q / q.sum()
    pt, o = q[target], np.delete(q, target)
    return float(pt ** 3 + 3 * pt ** 2 * (1 - pt) + pt * ((1 - pt) ** 2 - np.sum(o ** 2)))


def swarm_score(P: np.ndarray, kind: str, K: int) -> float:
    """Benchmark score of a K-slice, R=3 swarm of copies of one node."""
    P = np.asarray(P, float)
    if KINDS[kind]["none"]:
        s = KINDS[kind]["items"]
        return float(np.mean([vote3(P[m], m) for m in range(s)]) * vote3(P[s], s) ** (K - 1))
    return float(np.mean([vote3(P[a], a) for a in range(P.shape[0])]) ** K)


def calibrate_attenuators(backend: Any, theta: np.ndarray, rng: np.random.Generator, K: int,
                          cycles: int = ATT_CYCLES) -> np.ndarray:
    """HNC-tune one attenuator gain per detector window (noise enters AFTER attenuation)."""
    def obj(a: np.ndarray) -> float:
        I = backend.read(theta, rng, np.clip(a, ATT_FLOOR, 1.0))
        return swarm_score((I / (I.sum(0) + 1e-15)).T, backend.kind, K)
    return np.clip(hnc_spgd(np.ones(backend.n_windows), obj, cycles, rng, delta=ATT_DELTA), ATT_FLOOR, 1.0)


def train_casimir_group(backends: Sequence[Any], *, cycles: int = HNC_CYCLES, K: int | None = None,
                        attenuators: bool = True, seed: str = "aureon-wave",
                        beta: float = CASIMIR_BETA, nu: float = CASIMIR_NU,
                        telemetry_every: int = 100) -> dict[str, Any]:
    """Train a group of nodes together with Casimir flow, then calibrate attenuators; loads results.

    Each agent runs its own HNC from its own noisy reads; after every cycle the
    agent mass flows toward the J-weighted circular centroid of the group's
    phases (β_c) and momenta align (ν). No extra measurements are taken.
    """
    if any(not getattr(b, "trainable", False) for b in backends):
        raise ValueError("every node in a training group needs a trainable backend")
    if len(backends) < 2:
        raise ValueError("Casimir flow needs at least 2 agents")
    n = len(backends)
    K = K or {"slice8": 32, "slice4": 16, "bv2": 4}[backends[0].kind]
    rn = [_rng(seed, "noise", b.node_id) for b in backends]
    rh = [_rng(seed, "hnc", b.node_id) for b in backends]
    th = [b.emitter_only_start(rn[i]) for i, b in enumerate(backends)]
    vs = [np.zeros_like(th[0]) for _ in range(n)]
    curve: list[float] = []
    for c in range(cycles):
        J = np.zeros(n)
        for i, b in enumerate(backends):
            dl = HNC_DELTA * rh[i].choice([-1.0, 1.0], th[i].size)
            fp, fm = node_objective(b, th[i] + dl, rn[i]), node_objective(b, th[i] - dl, rn[i])
            vs[i] = HNC_MOMENTUM * vs[i] + HNC_GAIN * (fp - fm) / (abs(fp) + abs(fm) + 1e-12) * dl
            J[i] = 0.5 * (fp + fm)                          # telemetry the agent already has
        w = np.exp((J - J.max()) / CASIMIR_TEMP)
        w /= w.sum()
        cen = np.angle(sum(w[i] * np.exp(1j * th[i]) for i in range(n)))
        vbar = sum(vs) / n
        for i in range(n):
            vs[i] = vs[i] + nu * (vbar - vs[i]) + beta * ((cen - th[i] + np.pi) % (2 * np.pi) - np.pi)
            th[i] = th[i] + HNC_STEP * vs[i]
        if telemetry_every and (c + 1) % telemetry_every == 0:
            curve.append(float(J.mean()))
    nodes = []
    for i, b in enumerate(backends):
        att = calibrate_attenuators(b, th[i], rn[i], K) if attenuators else None
        b.load(th[i], att)
        P = np.array([b.distribution(m, rn[i]) for m in range(b.n_instances)])
        nodes.append({"node_id": b.node_id, "score": swarm_score(P, b.kind, K),
                      "gains": None if att is None else att.tolist()})
    return {"cycles": cycles, "beta": beta, "nu": nu, "curve": curve, "nodes": nodes}
