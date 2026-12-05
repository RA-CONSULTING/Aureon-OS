"""
Wave Bootstrap — plug-and-play: Aureon builds its own wave swarm on whatever device it lands on.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

On boot (``ensure_wave_swarm_built``), with no configuration:

1. **Profile** the device and **plan** the build (``aureon.swarm.wave_device``).
2. **Write the build as a skill.** The Code Architect writes a device-specific skill,
   ``wave_build_<device>``, whose code calls the wave primitives with the plan's numbers.
   It goes through Aureon's own SkillValidator (static safety, Queen, harmonic
   alignment), is stored in the SkillLibrary, and is run by the SkillExecutor. If the
   validator blocks it, the same steps run directly and the block is recorded.
3. **Find rigs.** Configured endpoints (AUREON_WAVE_NODES, ``wave_nodes.json``), plus
   USB serial ports when pyserial is present (AUREON_WAVE_AUTOPROBE_SERIAL=0 turns this
   off; AUREON_WAVE_SERIAL_DENY lists ports never to touch). Each gets one
   ``HELLO AUREON-WAVE/1``.
4. **Admit rigs by measurement.** Every instance is probed (AUREON_WAVE_RIG_PROBE_SHOTS,
   default 1000 shots). The rig is admitted only if its measured P passes the admission
   rule below, with the floor computed from shipped nodes measured the same way
   (same shot count). Its substrate is what the rig declares.
5. **Train its own nodes from the ground up**, in a background process at low priority:
   fresh device-unique stacks on the shipped physics, Casimir groups of 8, full recipe.
   After each group, every node is measured and kept only if it passes the admission
   rule. Progress is resumable.
6. **Assemble the pool.** Admitted rig nodes, then admitted device-built nodes, replace
   shipped nodes one for one, so every recipe size holds while the device takes over its
   own swarm. Each node carries ``origin`` (rig | device_built | shipped) and ``substrate``.

Admission rule (fixed before any node was built): the node's measured detection
distribution P must give a probe accuracy (mean of its diagonal) ≥ WAVE_GAMMA_CRIT, and
a swarm score ≥ the 25th percentile of the shipped pool's nodes of the same kind.

State lives in ``state/wave_swarm/`` (AUREON_WAVE_STATE_DIR). CLI:
``python -m aureon.swarm.wave_bootstrap status | build | train | profile``.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger("aureon.swarm.wave_bootstrap")

__all__ = ["state_dir", "admission_floor", "admit", "discover_rigs", "admit_rigs", "train_groups",
           "start_training", "load_device_pool", "build_status", "write_build_skill",
           "ensure_wave_swarm_built", "wave_primitives", "get_wave_device", "pool_substrate", "SCORE_K"]

_REPO_ROOT = Path(__file__).resolve().parents[2]
SCORE_K = {"slice8": 32, "slice4": 16, "bv2": 4}
KIND_SEED_OFFSET = {"bv2": 0, "slice8": 300, "slice4": 600}
_SESSION: dict[str, Any] = {}
_LOCK = threading.RLock()


# ── state ──────────────────────────────────────────────────────────────────────
def state_dir(create: bool = True) -> Path:
    d = Path(os.environ.get("AUREON_WAVE_STATE_DIR") or (_REPO_ROOT / "state" / "wave_swarm"))
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def _read(name: str, default: Any = None) -> Any:
    try:
        return json.loads((state_dir(create=False) / name).read_text())
    except Exception:  # noqa: BLE001
        return default


def _write(name: str, data: Any) -> None:
    p = state_dir() / name
    tmp = p.with_suffix(p.suffix + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(data, indent=1, default=float))
    os.replace(tmp, p)


# ── admission ──────────────────────────────────────────────────────────────────
_FLOORS: dict[tuple[str, int], float] = {}


def admission_floor(kind: str, shots: int = 0) -> float:
    """25th percentile of the shipped pool's swarm scores for ``kind``.

    ``shots`` > 0: each shipped node is first measured the way a rig is — ``shots``
    detections per instance (seeded multinomial) — so a rig is compared like for like.
    """
    key = (kind, int(shots))
    if key not in _FLOORS:
        import numpy as np

        from aureon.swarm.wave_backends import load_pool
        from aureon.swarm.wave_computer import swarm_score

        rng = np.random.default_rng(20261205)
        scores = []
        for b in load_pool()[kind]:
            P = np.asarray(b.P)
            if shots:
                P = np.array([rng.multinomial(shots, row / row.sum()) for row in P], float) / shots
            scores.append(swarm_score(P, kind, SCORE_K[kind]))
        _FLOORS[key] = float(np.percentile(scores, 25))
    return _FLOORS[key]


def admit(P: Any, kind: str, shots: int = 0) -> dict[str, Any]:
    import numpy as np

    from aureon.swarm.wave_computer import WAVE_GAMMA_CRIT, swarm_score

    P = np.asarray(P, float)
    P = P / np.maximum(P.sum(1, keepdims=True), 1e-15)
    gamma = float(np.mean(np.diag(P)))
    score = float(swarm_score(P, kind, SCORE_K[kind]))
    floor = admission_floor(kind, shots)
    ok = gamma >= WAVE_GAMMA_CRIT and score >= floor
    why = [] if ok else ([f"probe accuracy {gamma:.3f} < Γ_crit {WAVE_GAMMA_CRIT}"] if gamma < WAVE_GAMMA_CRIT else []) + \
        ([f"swarm score {score:.4f} < shipped 25th pct {floor:.4f}"] if score < floor else [])
    return {"admitted": ok, "gamma": round(gamma, 4), "score": round(score, 5), "floor": round(floor, 5),
            "reasons": why}


# ── rigs ───────────────────────────────────────────────────────────────────────
def discover_rigs(endpoints: list[str] | None = None, autoprobe_serial: bool | None = None) -> list[dict[str, Any]]:
    """Handshake every candidate endpoint once. Never raises; failures are named."""
    from aureon.swarm.wave_backends import PhysicalNodeBackend
    from aureon.swarm.wave_device import _serial_ports, configured_endpoints

    eps = list(endpoints) if endpoints is not None else configured_endpoints(state_dir())
    if autoprobe_serial is None:
        autoprobe_serial = os.environ.get("AUREON_WAVE_AUTOPROBE_SERIAL", "1") != "0"
    if autoprobe_serial:
        ports, how = _serial_ports()
        deny = {p.strip() for p in os.environ.get("AUREON_WAVE_SERIAL_DENY", "").split(",") if p.strip()}
        if how == "pyserial":
            eps += [f"serial://{p}?baud=115200" for p in ports if p not in deny]
    found = []
    for ep in dict.fromkeys(eps):
        try:
            b = PhysicalNodeBackend(ep, timeout=float(os.environ.get("AUREON_WAVE_RIG_TIMEOUT", "1.0")))
            found.append({"endpoint": ep, "ok": True, "node_id": b.node_id, "kind": b.kind,
                          "substrate": b.substrate, "backend": b})
        except Exception as exc:  # noqa: BLE001
            found.append({"endpoint": ep, "ok": False, "error": f"{type(exc).__name__}: {exc}"[:160]})
    return found


def admit_rigs(found: list[dict[str, Any]], shots: int | None = None) -> list[dict[str, Any]]:
    """Probe every instance of every handshaken rig; admit by the rule; persist."""
    shots = shots or int(os.environ.get("AUREON_WAVE_RIG_PROBE_SHOTS", "1000"))
    rows = []
    for f in found:
        if not f.get("ok"):
            continue
        b = f["backend"]
        try:
            P = [b.distribution(m, shots) for m in range(b.n_instances)]
            a = admit(P, b.kind, shots)
        except Exception as exc:  # noqa: BLE001
            P, a = None, {"admitted": False, "reasons": [f"probe failed: {type(exc).__name__}: {exc}"[:160]]}
        rows.append({"endpoint": f["endpoint"], "node_id": b.node_id, "kind": b.kind, "substrate": b.substrate,
                     "declared_by_device": True, "P": P, "probe_shots": shots, **a, "ts": time.time()})
    _write("rigs.json", {"rigs": rows, "ts": time.time()})
    return rows


# ── ground-up training ────────────────────────────────────────────────────────
def _train_one_group(job: dict[str, Any]) -> list[dict[str, Any]]:
    """Worker: train one Casimir group of fresh nodes, measure each, apply admission."""
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(v, "1")
    import numpy as np

    from aureon.swarm import wave_computer as W
    from aureon.swarm.wave_backends import HNCDWCSimBackend

    kind, seeds = job["kind"], job["seeds"]
    t0 = time.time()
    bs = [HNCDWCSimBackend(s, kind) for s in seeds]
    W.train_casimir_group(bs, cycles=job["cycles"], seed=f"device|{job['plan_id']}|{kind}|{seeds[0]}",
                          telemetry_every=0)
    out = []
    for b in bs:
        rng = np.random.default_rng(b.stack_seed + 77)
        P = [b.distribution(m, rng) for m in range(b.n_instances)]
        out.append({"node_id": f"device-{job['device_id'][:8]}-{kind}-{b.stack_seed}", "kind": kind, "P": P,
                    "theta": np.asarray(b.theta).tolist(),
                    "gains": None if b.att is None else np.asarray(b.att).tolist(),
                    "stack_seed": b.stack_seed, "recipe": f"device-built|cycles={job['cycles']}|casimir8|att",
                    "origin": "device_built", "substrate": "simulated", **admit(P, kind),
                    "train_s": round((time.time() - t0) / len(bs), 1), "ts": time.time()})
    return out


def _pending_groups(plan: dict[str, Any], done_seeds: set[int], cycles: int) -> list[dict[str, Any]]:
    jobs = []
    g = plan["group"]
    for kind in plan["order"]:
        n = plan["target"].get(kind, 0)
        base = plan["seed_base"] + KIND_SEED_OFFSET[kind]
        for i in range(0, n, g):
            seeds = [base + j for j in range(i, min(i + g, n))]
            if len(seeds) < 2:
                seeds.append(base + n)                  # Casimir flow needs ≥ 2 agents
            if all(s in done_seeds for s in seeds):
                continue
            jobs.append({"kind": kind, "seeds": seeds, "cycles": cycles, "plan_id": plan["plan_id"],
                         "device_id": plan["device_id"]})
    return jobs


def train_groups(plan: dict[str, Any], workers: int | None = None, max_groups: int | None = None) -> dict[str, Any]:
    """Train every pending group (resumable). Runs in the background process or inline in tests."""
    from aureon.swarm.wave_computer import HNC_CYCLES

    cycles = int(os.environ.get("AUREON_WAVE_BUILD_CYCLES", HNC_CYCLES))
    local = _read("nodes_local.json", {"nodes": []})
    done = {n["stack_seed"] for n in local["nodes"]}
    jobs = _pending_groups(plan, done, cycles)[: max_groups or None]
    workers = max(1, int(workers or plan.get("workers") or 1))
    _write("train_job.json", {"pid": os.getpid(), "plan_id": plan["plan_id"], "state": "training",
                              "groups_pending": len(jobs), "started": time.time()})

    def _merge(rows: list[dict[str, Any]]) -> None:
        cur = _read("nodes_local.json", {"nodes": []})
        have = {n["stack_seed"] for n in cur["nodes"]}
        cur["nodes"] += [r for r in rows if r["stack_seed"] not in have]
        cur["plan_id"], cur["ts"] = plan["plan_id"], time.time()
        _write("nodes_local.json", cur)

    if workers == 1 or len(jobs) <= 1:
        for j in jobs:
            _merge(_train_one_group(j))
    else:
        import multiprocessing as mp

        with mp.get_context("spawn").Pool(workers) as pool:
            for rows in pool.imap_unordered(_train_one_group, jobs):
                _merge(rows)
    _write("train_job.json", {"pid": os.getpid(), "plan_id": plan["plan_id"], "state": "done",
                              "groups_trained": len(jobs), "finished": time.time()})
    return {"ok": True, "groups_trained": len(jobs)}


def _pid_alive(pid: Any) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except Exception:  # noqa: BLE001
        return False


def start_training(plan: dict[str, Any]) -> dict[str, Any]:
    """Launch the background build if the plan says build and work remains. Idempotent."""
    if plan.get("mode") != "build":
        return {"ok": True, "started": False, "reason": f"mode {plan.get('mode')}: {plan.get('reasons')}"}
    if os.environ.get("PYTEST_CURRENT_TEST") and os.environ.get("AUREON_WAVE_BUILD_IN_TESTS") != "1":
        return {"ok": True, "started": False, "reason": "under pytest (set AUREON_WAVE_BUILD_IN_TESTS=1 to train)"}
    from aureon.swarm.wave_computer import HNC_CYCLES

    done = {n["stack_seed"] for n in _read("nodes_local.json", {"nodes": []})["nodes"]}
    pending = _pending_groups(plan, done, int(os.environ.get("AUREON_WAVE_BUILD_CYCLES", HNC_CYCLES)))
    if not pending:
        return {"ok": True, "started": False, "reason": "build complete"}
    job = _read("train_job.json", {}) or {}
    if job.get("state") == "training" and _pid_alive(job.get("pid")):
        return {"ok": True, "started": False, "reason": f"already training (pid {job['pid']})"}
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               PYTHONPATH=os.pathsep.join([str(_REPO_ROOT), os.environ.get("PYTHONPATH", "")]),
               AUREON_WAVE_STATE_DIR=str(state_dir()))
    log = open(state_dir() / "train.log", "ab")
    kw: dict[str, Any] = {"env": env, "stdout": log, "stderr": log, "stdin": subprocess.DEVNULL,
                          "cwd": str(_REPO_ROOT)}
    if os.name == "posix":
        kw["start_new_session"] = True
        kw["preexec_fn"] = lambda: os.nice(10)
    else:
        kw["creationflags"] = 0x00004000 | 0x00000008     # BELOW_NORMAL_PRIORITY | DETACHED_PROCESS
    proc = subprocess.Popen([sys.executable, "-m", "aureon.swarm.wave_bootstrap", "train"], **kw)
    _write("train_job.json", {"pid": proc.pid, "plan_id": plan["plan_id"], "state": "training",
                              "groups_pending": len(pending), "started": time.time()})
    return {"ok": True, "started": True, "pid": proc.pid, "groups_pending": len(pending)}


# ── the pool this device actually runs ────────────────────────────────────────
def load_device_pool(include_rigs: bool = True) -> tuple[dict[str, list[Any]], dict[str, Any]]:
    """Admitted rigs + admitted device-built nodes replace shipped nodes one for one."""
    from aureon.swarm.wave_backends import PhysicalNodeBackend, RecordedNodeBackend, load_pool

    shipped = load_pool()
    rigs = [r for r in (_read("rigs.json", {}) or {}).get("rigs", []) if r.get("admitted")] if include_rigs else []
    local = [n for n in _read("nodes_local.json", {"nodes": []})["nodes"] if n.get("admitted")]
    pool, comp = {}, {}
    for kind, base in shipped.items():
        mine = []
        for r in (x for x in rigs if x["kind"] == kind):
            try:
                b = PhysicalNodeBackend(r["endpoint"])
                b.origin = "rig"
                mine.append(b)
            except Exception as exc:  # noqa: BLE001
                logger.warning("admitted rig %s unreachable: %s", r["endpoint"], exc)
        for n in (x for x in local if x["kind"] == kind):
            b = RecordedNodeBackend(n["node_id"], kind, n["P"], None, n.get("gains"), n.get("theta"),
                                    n.get("stack_seed"), n.get("recipe"))
            b.origin, b.substrate = "device_built", "simulated"
            mine.append(b)
        for b in base:
            b.origin, b.substrate = "shipped", "simulated"
        keep = max(0, len(base) - len(mine))
        pool[kind] = mine + base[:keep]
        comp[kind] = {"rig": sum(getattr(b, "origin", "") == "rig" for b in mine),
                      "device_built": sum(getattr(b, "origin", "") == "device_built" for b in mine),
                      "shipped": keep,
                      "physical": sum(getattr(b, "substrate", "") == "physical" for b in mine)}
    return pool, comp


def pool_substrate(comp: dict[str, Any]) -> str:
    phys = sum(c["physical"] for c in comp.values())
    total = sum(c["rig"] + c["device_built"] + c["shipped"] for c in comp.values())
    return "physical" if phys and phys == total else ("hybrid" if phys else "simulated")


# ── status ─────────────────────────────────────────────────────────────────────
def build_status() -> dict[str, Any]:
    """Read-only view of this device's build."""
    plan = _read("plan.json") or {}
    local = _read("nodes_local.json", {"nodes": []})["nodes"]
    job = _read("train_job.json", {}) or {}
    rigs = (_read("rigs.json", {}) or {}).get("rigs", [])
    prog = {}
    for kind, n in (plan.get("target") or {}).items():
        mine = [x for x in local if x["kind"] == kind]
        prog[kind] = {"target": n, "built": len(mine), "admitted": sum(bool(x.get("admitted")) for x in mine)}
    built = sum(p["built"] for p in prog.values())
    remaining = sum(max(0, p["target"] - p["built"]) for p in prog.values())
    eta = None
    measured = [x["train_s"] for x in local if x.get("train_s")]
    per_node = (sum(measured) / len(measured)) if measured else plan.get("per_node_s")
    if per_node and plan.get("workers"):
        eta = round(remaining * per_node / plan["workers"] / 3600, 2)
    return {"available": bool(plan), "truth_status": "real_derived" if plan else "no_data",
            "device": _read("device_profile.json"), "plan": plan, "progress": prog, "built": built,
            "remaining": remaining, "eta_hours_remaining": eta,
            "per_node_s": None if per_node is None else round(per_node, 1),
            "per_node_basis": "measured on this device" if measured else "benchmark estimate",
            "training": job.get("state") == "training" and _pid_alive(job.get("pid")), "job": job,
            "rigs": [{k: r.get(k) for k in ("endpoint", "node_id", "kind", "substrate", "admitted", "gamma",
                                            "score", "reasons")} for r in rigs],
            "skill": _read("build_skill.json"), "ts": time.time()}


# ── primitives (the vocabulary Aureon's own skills are written in) ───────────
def _ok(**kw: Any) -> dict[str, Any]:
    return {"ok": True, **kw}


def _fail(exc: Exception, step: str) -> dict[str, Any]:
    return {"ok": False, "step": step, "error": f"{type(exc).__name__}: {exc}"[:200]}


def wave_profile_device() -> dict[str, Any]:
    try:
        from aureon.swarm.wave_device import plan_build, profile_device

        prof = profile_device(state_dir())
        plan = plan_build(prof)
        with _LOCK:
            _SESSION["profile"], _SESSION["plan"] = prof, plan
        _write("device_profile.json", prof.to_dict())
        _write("plan.json", plan.to_dict())
        return _ok(step="profile", device_id=prof.device_id, cpus=prof.cpu_usable, ram_gb=prof.ram_available_gb,
                   mode=plan.mode, workers=plan.workers, eta_hours=plan.eta_hours)
    except Exception as exc:  # noqa: BLE001
        return _fail(exc, "profile")


def wave_discover_rigs(endpoints: list[str] | None = None) -> dict[str, Any]:
    try:
        found = discover_rigs(endpoints)
        with _LOCK:
            _SESSION["found"] = found
        return _ok(step="discover", candidates=len(found), handshaken=sum(f["ok"] for f in found),
                   failures=[{"endpoint": f["endpoint"], "error": f["error"]} for f in found if not f["ok"]])
    except Exception as exc:  # noqa: BLE001
        return _fail(exc, "discover")


def wave_admit_rigs() -> dict[str, Any]:
    try:
        rows = admit_rigs(_SESSION.get("found") or [])
        return _ok(step="admit", probed=len(rows), admitted=sum(r["admitted"] for r in rows),
                   refused=[{"endpoint": r["endpoint"], "reasons": r["reasons"]} for r in rows if not r["admitted"]])
    except Exception as exc:  # noqa: BLE001
        return _fail(exc, "admit")


def wave_train_nodes(plan: str | None = None, workers: int | None = None) -> dict[str, Any]:
    try:
        p = _read("plan.json") or {}
        if plan and p.get("plan_id") != plan:
            return {"ok": False, "step": "train", "error": f"plan {plan} is not this device's current plan"}
        if workers is not None:
            p["workers"] = int(workers)
        return {"step": "train", **start_training(p)}
    except Exception as exc:  # noqa: BLE001
        return _fail(exc, "train")


def wave_assemble_pool() -> dict[str, Any]:
    try:
        _, comp = load_device_pool()
        _write("manifest.json", {"composition": comp, "substrate": pool_substrate(comp), "ts": time.time()})
        return _ok(step="assemble", composition=comp, substrate=pool_substrate(comp))
    except Exception as exc:  # noqa: BLE001
        return _fail(exc, "assemble")


def wave_realdata_check(rounds: int = 20) -> dict[str, Any]:
    try:
        from aureon.swarm.wave_realdata import realdata_check

        pool, comp = load_device_pool()
        return {"step": "realdata", **realdata_check(pool, rounds=int(rounds))}
    except Exception as exc:  # noqa: BLE001
        return _fail(exc, "realdata")


def wave_primitives() -> dict[str, Any]:
    return {"wave_profile_device": wave_profile_device, "wave_discover_rigs": wave_discover_rigs,
            "wave_admit_rigs": wave_admit_rigs, "wave_train_nodes": wave_train_nodes,
            "wave_assemble_pool": wave_assemble_pool, "wave_realdata_check": wave_realdata_check}


# ── Aureon writes its own build ───────────────────────────────────────────────
def _skill_code(name: str, prof: Any, plan: Any, endpoints: list[str]) -> str:
    desc = (f"Ground-up HNC wave-swarm build for {prof.hostname} ({prof.os} {prof.machine}, "
            f"{prof.cpu_usable} CPUs, {prof.ram_available_gb} GB free): {plan.mode}, {plan.workers} workers, "
            f"target {plan.target}, about {plan.eta_hours} h")
    lines = [f"def {name}(**kwargs):", f'    """{desc}"""', "    results = []",
             "    results.append(wave_profile_device())",
             f"    results.append(wave_discover_rigs(endpoints={json.dumps(endpoints)}))",
             "    results.append(wave_admit_rigs())"]
    if plan.mode == "build":
        lines.append(f'    results.append(wave_train_nodes(plan="{plan.plan_id}", workers={plan.workers}))')
    lines += ["    results.append(wave_assemble_pool())",
              "    return {'ok': all(r.get('ok', False) for r in results), 'steps': len(results), 'results': results}"]
    return "\n".join(lines)


def write_build_skill(prof: Any, plan: Any, library: Any = None, endpoints: list[str] | None = None) -> dict[str, Any]:
    """Write, validate and store this device's build skill. Returns the skill record."""
    from aureon.code_architect.skill import Skill, SkillLevel, SkillProposal, SkillStatus
    from aureon.code_architect.validator import SkillValidator

    from aureon.swarm.wave_device import configured_endpoints

    name = f"wave_build_{prof.device_id[:8]}"
    eps = endpoints if endpoints is not None else configured_endpoints(state_dir())
    code = _skill_code(name, prof, plan, eps)
    prop = SkillProposal(name=name, description=f"Plug-and-play HNC wave swarm build for device {prof.device_id}",
                         level=SkillLevel.TASK, category="wave_compute", code=code, entry_function=name,
                         reasoning=f"device profile → plan {plan.plan_id}", target="local",
                         created_by="aureon.swarm.wave_bootstrap")
    v = SkillValidator().validate(prop)
    skill = Skill.from_proposal(prop)
    skill.status = SkillStatus.VALIDATED if v.validated else SkillStatus.BLOCKED
    skill.queen_verdict, skill.queen_confidence = v.queen_verdict, v.queen_confidence
    skill.pillar_alignment_score, skill.pillar_lighthouse = v.pillar_alignment_score, v.pillar_lighthouse
    skill.tags = ["wave_swarm", "plug_and_play", f"device:{prof.device_id}"]
    if library is None:
        from aureon.code_architect.skill_library import get_skill_library

        library = get_skill_library()
    library.add(skill)
    rec = {"name": name, "plan_id": plan.plan_id, "status": skill.status.value, "validation": v.reasoning,
           "static_errors": v.static_errors, "code": code, "ts": time.time()}
    _write("build_skill.json", rec)
    return {"skill": skill, "library": library, "record": rec}


def ensure_wave_swarm_built(bus: Any = None, library: Any = None) -> dict[str, Any]:
    """The plug-and-play entry point (organism boot). Fast; heavy training runs in the background."""
    if os.environ.get("AUREON_WAVE_BOOTSTRAP", "1") == "0":
        return {"ok": True, "skipped": "AUREON_WAVE_BOOTSTRAP=0"}
    t0 = time.time()
    first = wave_profile_device()
    if not first.get("ok"):
        return first
    prof, plan = _SESSION["profile"], _SESSION["plan"]
    path, result = "skill", None
    try:
        from aureon.code_architect.executor import SkillExecutor

        w = write_build_skill(prof, plan, library)
        if w["record"]["status"] == "validated":
            ex = SkillExecutor(library=w["library"], thought_bus=bus)
            res = ex.execute(w["skill"])
            result = res.return_value if res.ok else {"ok": False, "error": res.error}
            if not res.ok:
                path = f"skill failed ({res.error}); direct"
        else:
            path = f"skill blocked ({w['record']['validation']}); direct"
    except Exception as exc:  # noqa: BLE001
        path = f"skill unavailable ({type(exc).__name__}: {exc}); direct"[:200]
    if result is None or not result.get("ok"):
        steps = [first, wave_discover_rigs(), wave_admit_rigs()]
        if plan.mode == "build":
            steps.append(wave_train_nodes(plan=plan.plan_id, workers=plan.workers))
        steps.append(wave_assemble_pool())
        result = {"ok": all(s.get("ok") for s in steps), "steps": len(steps), "results": steps}
    out = {"ok": bool(result.get("ok")), "path": path, "device_id": prof.device_id, "mode": plan.mode,
           "workers": plan.workers, "eta_hours": plan.eta_hours, "boot_s": round(time.time() - t0, 2),
           "result": result}
    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        b = bus if bus is not None else get_thought_bus()
        b.publish(Thought(source="aureon.swarm.wave_bootstrap", topic="wave.build.status",
                          payload={k: v for k, v in out.items() if k != "result"}))
    except Exception:  # noqa: BLE001
        pass
    return out


class _WaveDevice:
    """Read-only handle for the consciousness catalog."""

    def status(self) -> dict[str, Any]:
        return build_status()


def get_wave_device() -> _WaveDevice:
    return _WaveDevice()


def _main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "status"
    if cmd == "profile":
        print(json.dumps(wave_profile_device(), indent=1))
    elif cmd == "build":
        print(json.dumps({k: v for k, v in ensure_wave_swarm_built().items()}, indent=1, default=str))
    elif cmd == "train":
        plan = _read("plan.json")
        if not plan:
            print("no plan: run `build` first")
            return 2
        print(json.dumps(train_groups(plan), indent=1))
    else:
        print(json.dumps(build_status(), indent=1, default=str))
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    raise SystemExit(_main(sys.argv))
