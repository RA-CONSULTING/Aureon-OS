"""HNC-DWC live organ — throttled, resumable training of the wave computer in Aureon OS.

Runs the paper's official engine in-process (aureon.wave.dwc.runner.import_official_modules)
as a day-to-day organism organ:

    * default cell: obsidian · Bernstein–Vazirani · N=2  (headline 0.994 cell)
    * HNC momentum-SPSA exactly as the paper (mu=0.82, kappa=1.5, alpha=0.72):
      700 emitter warm-up cycles at delta=0.3, then all 336 phases at delta=0.15
    * bounded duty cycle: AUREON_DWC_CYCLES_PER_TICK cycles every AUREON_DWC_INTERVAL_S
    * checkpoints theta/v + RNG states to state/dwc_checkpoint.json (atomic), resumes
    * writes state/dwc_live_status.json and publishes obsidian_wave.dwc_live telemetry
    * optional daily measured proof refresh in a quiet window (AUREON_DWC_DAILY_PROOF=1)

No orders, no exchange access; this organ only trains a simulated wave computer and
publishes measured figures. The paper's own metric framing is preserved: success is
normalised to detected power, and etaE (fraction of emitted power on the answer
detector) is reported alongside so the N=3 trade-off stays visible.

    python -m aureon.wave.dwc.worker run
    python -m aureon.wave.dwc.worker run --ticks 2 --cycles 2 --interval 0
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

from .runner import import_official_modules

REPO_ROOT = Path(__file__).resolve().parents[3]
STATE_DIR = REPO_ROOT / "state"
CHECKPOINT_PATH = STATE_DIR / "dwc_checkpoint.json"
STATUS_PATH = STATE_DIR / "dwc_live_status.json"
PROOF_LOG_PATH = STATE_DIR / "dwc_daily_proof.log"

DEFAULT_CELL = "obsidian:BV:2"
DEFAULT_CYCLES_PER_TICK = 8
DEFAULT_INTERVAL_S = 3.0
DEFAULT_CHECKPOINT_TICKS = 10
EMITTER_WARMUP_CYCLES = 700
EMITTER_DELTA = 0.3
PLANE_DELTA = 0.15
MU = 0.82
KAPPA = 1.5
ALPHA = 0.72
PROOF_WINDOW_HOURS = (2, 4)


def _env_int(name: str, default: int) -> int:
    try:
        return int(float(os.environ.get(name, "").strip() or default))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "").strip() or default)
    except ValueError:
        return default


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    os.replace(temporary, path)


def _parse_cell(cell: str) -> tuple[str, str, int]:
    parts = cell.split(":")
    if len(parts) != 3:
        raise ValueError(f"cell_must_be_material:task:N_got:{cell}")
    material, task, n_text = parts
    if material not in {"obsidian", "quartz", "air"}:
        raise ValueError(f"unknown_material:{material}")
    if task not in {"BV", "Grover1"}:
        raise ValueError(f"unknown_task:{task}")
    n = int(n_text)
    if n not in {2, 3}:
        raise ValueError("live_cell_supports_N2_N3_only")
    return material, task, n


def _publish(payload: dict[str, Any]) -> None:
    try:
        from aureon.core.aureon_thought_bus import think

        think(payload, topic="obsidian_wave.dwc_live", source="obsidian_wave")
    except Exception:
        pass


class DWCTrainer:
    """Stateful HNC trainer over the official DWC engine with resumable checkpoints."""

    def __init__(
        self,
        *,
        cell: str = DEFAULT_CELL,
        seed: int = 42,
        state_dir: Path | None = None,
    ):
        self.cell = cell
        self.material, self.task, self.n_qubits = _parse_cell(cell)
        self.seed = seed
        self.state_dir = Path(state_dir) if state_dir else STATE_DIR
        self.checkpoint_path = self.state_dir / "dwc_checkpoint.json"
        self.status_path = self.state_dir / "dwc_live_status.json"
        self.proof_log_path = self.state_dir / "dwc_daily_proof.log"

        modules = import_official_modules()
        self._v2 = modules["V2"]
        self.engine = self._v2.DWC(seed, self.material, self.task, self.n_qubits)
        self.n_par = int(self.engine.npar)

        self.theta = np.zeros(self.n_par)
        self.v = np.zeros(self.n_par)
        self.emitter_cycles = 0
        self.plane_cycles = 0
        self.best_success = 0.0
        self.measure_rng = np.random.default_rng(seed + 900)
        self.perturb_rng = np.random.default_rng(seed)
        self.emitter_rng = np.random.default_rng(seed + 1)
        self.last_proof_utc: str | None = None
        self.last_proof_status: str | None = None
        self.ticks = 0
        self._load_checkpoint()

    # ------------------------------------------------------------- checkpoint
    def _load_checkpoint(self) -> None:
        try:
            payload = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        except Exception:
            return
        if payload.get("cell") != self.cell or int(payload.get("seed", -1)) != self.seed:
            return
        try:
            self.theta = np.asarray(payload["theta"], dtype=float)
            self.v = np.asarray(payload["v"], dtype=float)
            self.emitter_cycles = int(payload.get("emitter_cycles", 0))
            self.plane_cycles = int(payload.get("plane_cycles", 0))
            self.best_success = float(payload.get("best_success", 0.0))
            self.last_proof_utc = payload.get("last_proof_utc")
            self.last_proof_status = payload.get("last_proof_status")
            for rng, key in (
                (self.measure_rng, "measure_rng"),
                (self.perturb_rng, "perturb_rng"),
                (self.emitter_rng, "emitter_rng"),
            ):
                state = payload.get(key)
                if isinstance(state, dict):
                    rng.bit_generator.state = state
        except Exception:
            self.theta = np.zeros(self.n_par)
            self.v = np.zeros(self.n_par)
            self.emitter_cycles = 0
            self.plane_cycles = 0

    def _checkpoint_payload(self) -> dict[str, Any]:
        return {
            "cell": self.cell,
            "seed": self.seed,
            "theta": self.theta.tolist(),
            "v": self.v.tolist(),
            "emitter_cycles": self.emitter_cycles,
            "plane_cycles": self.plane_cycles,
            "best_success": self.best_success,
            "last_proof_utc": self.last_proof_utc,
            "last_proof_status": self.last_proof_status,
            "measure_rng": self.measure_rng.bit_generator.state,
            "perturb_rng": self.perturb_rng.bit_generator.state,
            "emitter_rng": self.emitter_rng.bit_generator.state,
            "saved_utc": _utc_now(),
        }

    def save_checkpoint(self) -> None:
        _atomic_write_json(self.checkpoint_path, self._checkpoint_payload())

    # ------------------------------------------------------------------ train
    @property
    def phase(self) -> str:
        return "emitter" if self.emitter_cycles < EMITTER_WARMUP_CYCLES else "planes"

    def step_cycle(self) -> dict[str, float]:
        """One official HNC cycle; returns the measured (J, etaE) of the accepted step."""
        if self.phase == "emitter":
            delta = np.zeros(self.n_par)
            delta[:16] = EMITTER_DELTA * self.emitter_rng.choice([-1.0, 1.0], 16)
            j_plus = float(self.engine.success(self.theta + delta, True, self.measure_rng)[0].mean())
            j_minus = float(self.engine.success(self.theta - delta, True, self.measure_rng)[0].mean())
            grad = (j_plus - j_minus) / (abs(j_plus) + abs(j_minus) + 1e-9)
            self.v[:16] = MU * self.v[:16] + KAPPA * grad * delta[:16]
            self.theta[:16] += ALPHA * self.v[:16]
            self.emitter_cycles += 1
        else:
            delta = PLANE_DELTA * self.perturb_rng.choice([-1.0, 1.0], self.n_par)
            j_plus = float(self.engine.success(self.theta + delta, True, self.measure_rng)[0].mean())
            j_minus = float(self.engine.success(self.theta - delta, True, self.measure_rng)[0].mean())
            grad = (j_plus - j_minus) / (abs(j_plus) + abs(j_minus) + 1e-9)
            self.v = MU * self.v + KAPPA * grad * delta
            self.theta = self.theta + ALPHA * self.v
            self.plane_cycles += 1
        frac, energy = self.engine.success(self.theta, True, self.measure_rng)
        success = float(frac.mean())
        eta = float(energy.mean())
        self.best_success = max(self.best_success, success)
        return {"success": success, "energy_on_answer": eta}

    def run_cycles(self, cycles: int) -> dict[str, float]:
        measurement: dict[str, float] = {"success": 0.0, "energy_on_answer": 0.0}
        for _ in range(max(1, cycles)):
            measurement = self.step_cycle()
        return measurement

    # ----------------------------------------------------------------- status
    def status_payload(self, measurement: dict[str, float] | None = None) -> dict[str, Any]:
        measurement = measurement or {"success": 0.0, "energy_on_answer": 0.0}
        return {
            "ok": True,
            "cell": self.cell,
            "material": self.material,
            "task": self.task,
            "n_qubits": self.n_qubits,
            "seed": self.seed,
            "phase": self.phase,
            "emitter_cycles": self.emitter_cycles,
            "plane_cycles": self.plane_cycles,
            "total_cycles": self.emitter_cycles + self.plane_cycles,
            "success": round(float(measurement["success"]), 6),
            "energy_on_answer": round(float(measurement["energy_on_answer"]), 8),
            "best_success": round(float(self.best_success), 6),
            "ticks": self.ticks,
            "cycles_per_tick": _env_int("AUREON_DWC_CYCLES_PER_TICK", DEFAULT_CYCLES_PER_TICK),
            "interval_s": _env_float("AUREON_DWC_INTERVAL_S", DEFAULT_INTERVAL_S),
            "daily_proof": {
                "last_utc": self.last_proof_utc,
                "last_status": self.last_proof_status,
            },
            "claim_boundary": "simulated wave computer; success normalised to detected power; no orders",
            "updated_utc": _utc_now(),
        }

    def write_status(self, measurement: dict[str, float] | None = None) -> dict[str, Any]:
        payload = self.status_payload(measurement)
        _atomic_write_json(self.status_path, payload)
        return payload

    # ------------------------------------------------------------ daily proof
    def maybe_run_daily_proof(self) -> None:
        if not _env_flag("AUREON_DWC_DAILY_PROOF", True):
            return
        now = datetime.now()
        start_hour, end_hour = PROOF_WINDOW_HOURS
        if not (start_hour <= now.hour < end_hour):
            return
        if self.last_proof_utc:
            try:
                last = datetime.fromisoformat(self.last_proof_utc)
                if (datetime.now(UTC) - last).total_seconds() < 23.5 * 3600:
                    return
            except ValueError:
                pass
        try:
            env = os.environ.copy()
            env.setdefault("AUREON_LLM_OFFLINE", "1")
            completed = subprocess.run(
                [sys.executable, "-m", "aureon.evaluation.dwc_proof"],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=2100,
            )
            self.last_proof_utc = _utc_now()
            report_path = REPO_ROOT / "reports" / "measured" / "dwc.json"
            try:
                status = json.loads(report_path.read_text(encoding="utf-8")).get("status", "unknown")
            except Exception:
                status = "unreadable"
            self.last_proof_status = status
            self.proof_log_path.write_text(
                f"{_utc_now()} exit={completed.returncode} status={status}\n{completed.stdout[-4000:]}\n{completed.stderr[-2000:]}\n",
                encoding="utf-8",
            )
        except Exception as exc:  # never kill the organ for a proof refresh
            self.last_proof_utc = _utc_now()
            self.last_proof_status = f"error:{type(exc).__name__}"
            try:
                self.proof_log_path.write_text(f"{_utc_now()} proof error: {exc}\n", encoding="utf-8")
            except Exception:
                pass


def run_loop(
    *,
    cell: str = DEFAULT_CELL,
    cycles_per_tick: int | None = None,
    interval_s: float | None = None,
    checkpoint_ticks: int | None = None,
    max_ticks: int | None = None,
    stop_event: threading.Event | None = None,
    trainer: DWCTrainer | None = None,
) -> None:
    stop_event = stop_event or threading.Event()
    trainer = trainer or DWCTrainer(cell=cell)
    cycles = cycles_per_tick if cycles_per_tick is not None else _env_int("AUREON_DWC_CYCLES_PER_TICK", DEFAULT_CYCLES_PER_TICK)
    interval = interval_s if interval_s is not None else _env_float("AUREON_DWC_INTERVAL_S", DEFAULT_INTERVAL_S)
    save_every = checkpoint_ticks if checkpoint_ticks is not None else _env_int("AUREON_DWC_CHECKPOINT_TICKS", DEFAULT_CHECKPOINT_TICKS)

    trainer.maybe_run_daily_proof()
    while not stop_event.is_set():
        measurement = trainer.run_cycles(max(1, cycles))
        trainer.ticks += 1
        status = trainer.write_status(measurement)
        _publish(
            {
                "cell": status["cell"],
                "phase": status["phase"],
                "success": status["success"],
                "energy_on_answer": status["energy_on_answer"],
                "best_success": status["best_success"],
                "total_cycles": status["total_cycles"],
            }
        )
        if save_every > 0 and trainer.ticks % save_every == 0:
            trainer.save_checkpoint()
        if max_ticks is not None and trainer.ticks >= max_ticks:
            break
        stop_event.wait(interval)
    trainer.save_checkpoint()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="HNC-DWC live training organ (simulation only, no orders)")
    parser.add_argument("command", nargs="?", default="run", choices=("run",))
    parser.add_argument("--cell", default=os.environ.get("AUREON_DWC_CELL", DEFAULT_CELL))
    parser.add_argument("--cycles", type=int, default=None, help="cycles per tick")
    parser.add_argument("--interval", type=float, default=None, help="seconds between ticks")
    parser.add_argument("--checkpoint-ticks", type=int, default=None)
    parser.add_argument("--ticks", type=int, default=None, help="stop after N ticks (testing)")
    args = parser.parse_args(argv)

    stop_event = threading.Event()

    def _stop(_signum, _frame):
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _stop)
        except (ValueError, OSError):
            pass

    run_loop(
        cell=args.cell,
        cycles_per_tick=args.cycles,
        interval_s=args.interval,
        checkpoint_ticks=args.checkpoint_ticks,
        max_ticks=args.ticks,
        stop_event=stop_event,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
