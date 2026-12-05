"""
Wave-Computer Backends — where an HNC-DWC node's light actually comes from.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

One interface, four sources, each named for what it is:

* ``RecordedNodeBackend`` — a calibrated node REPLAYED from its measured
  output distribution P[instance][window] (the shipped ``hnc_dwc_pool_v3``
  pool: 64 slice8 + 64 slice4 + 24 bv2 nodes). It answers queries; it cannot
  be retrained — asking it to is refused with the reason named.
* ``HNCDWCSimBackend`` — the full HNC-DWC v2 physics simulation (16 emitters
  at 5 GHz, 5 obsidian plates, 5 × 64-pixel HNC-programmable phase planes,
  detector noise). Trainable. The physics ships in ``aureon.swarm.hnc_dwc_physics``,
  so any device can build nodes from the ground up.
* ``PhysicalNodeBackend`` — a wave-computer rig attached over USB serial or TCP
  that speaks the AUREON-WAVE/1 line protocol (below). The rig declares its own
  substrate; Aureon admits it only after it passes calibration probes.
* ``ToyLinearBackend`` — a small random linear optical map for fast tests of
  the swarm mechanics. It is not a model of any hardware and says so.

Interface (all backends):
    kind, n_windows, n_instances, answers        — task geometry
    detect(instance, rng) -> int                 — one detection event (one shot)
    distribution(instance) -> list[float]        — current P[instance] (rows sum to 1)
Trainable backends add:
    n_params; read(theta, rng, att=None) -> ndarray (windows × instances, noisy powers)
    load(theta, att) — install trained phases + attenuator gains

AUREON-WAVE/1 (one ASCII line each way, newline-terminated):
    HELLO AUREON-WAVE/1      → NODE <node_id> <kind> <substrate> <n_windows>
    SHOT <instance>          → DET <window>                (one detection event)
    COUNTS <instance> <n>    → COUNTS <c0> … <c_{W-1}>     (optional, n shots at once)
    anything unsupported     → ERR <reason>
``kind`` is slice8 | slice4 | bv2; ``substrate`` is physical | simulated.

HONESTY BOUNDARY: Recorded, HNC-DWC sim and Toy backends are simulation. A
PhysicalNodeBackend carries the substrate its rig declares ("declared_by_device");
Aureon cannot verify the physics of a remote rig, only its measured behaviour.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np

__all__ = ["KINDS", "POOL_PATH", "PROTOCOL", "RecordedNodeBackend", "HNCDWCSimBackend",
           "ToyLinearBackend", "PhysicalNodeBackend", "TcpTransport", "SerialTransport",
           "open_transport", "RigEmulator", "load_pool"]

#: task geometry per node kind: (items per node, has a "none" window)
KINDS: dict[str, dict[str, Any]] = {
    "slice8": {"items": 8, "none": True, "labels": [f"item_{i}" for i in range(8)] + ["none"]},
    "slice4": {"items": 4, "none": True, "labels": [f"item_{i}" for i in range(4)] + ["none"]},
    "bv2": {"items": 4, "none": False, "labels": ["00", "01", "10", "11"]},
}
#: the shipped calibrated pool (simulated nodes, Dec 2026 campaign)
POOL_PATH = Path(__file__).with_name("data") / "hnc_dwc_pool_v3.json"


class _Geometry:
    def _init_geometry(self, kind: str) -> None:
        if kind not in KINDS:
            raise ValueError(f"unknown node kind '{kind}' — known: {sorted(KINDS)}")
        self.kind = kind
        self.labels = list(KINDS[kind]["labels"])
        self.n_windows = len(self.labels)
        self.n_instances = self.n_windows
        self.answers = list(range(self.n_windows))


class RecordedNodeBackend(_Geometry):
    """A calibrated node replayed from its measured output distribution."""

    trainable = False

    def __init__(self, node_id: str, kind: str, P: list[list[float]],
                 energy_on_answer: list[float] | None = None,
                 gains: list[float] | None = None, theta: list[float] | None = None,
                 stack_seed: int | None = None, recipe: str | None = None):
        self._init_geometry(kind)
        P_arr = np.clip(np.asarray(P, float), 0.0, None)
        if P_arr.shape != (self.n_instances, self.n_windows):
            raise ValueError(f"node '{node_id}': P must be {self.n_instances}×{self.n_windows}, "
                             f"got {P_arr.shape}")
        self.P = P_arr / P_arr.sum(1, keepdims=True)
        self._cdf = np.cumsum(self.P, 1)
        self.node_id = str(node_id)
        self.energy_on_answer = energy_on_answer
        self.gains, self.theta = gains, theta
        self.stack_seed, self.recipe = stack_seed, recipe

    def detect(self, instance: int, rng: np.random.Generator) -> int:
        return int(min(np.searchsorted(self._cdf[instance], rng.random()), self.n_windows - 1))

    def distribution(self, instance: int) -> list[float]:
        return self.P[instance].tolist()

    def read(self, *_: Any, **__: Any) -> None:
        raise NotImplementedError(f"node '{self.node_id}' is a recorded replay — retraining needs a "
                                  f"physics backend (HNCDWCSimBackend) or hardware")


def load_pool(path: str | os.PathLike | None = None) -> dict[str, list[RecordedNodeBackend]]:
    """Load the calibrated pool, grouped by kind, in stable node-id order."""
    raw = json.loads(Path(path or POOL_PATH).read_text())
    out: dict[str, list[RecordedNodeBackend]] = {}
    for n in sorted(raw["nodes"], key=lambda n: n["node_id"]):
        out.setdefault(n["kind"], []).append(RecordedNodeBackend(
            n["node_id"], n["kind"], n["P"], n.get("energy_on_answer"), n.get("gains"),
            n.get("theta"), n.get("stack_seed"), n.get("recipe")))
    return out


class _Trainable(_Geometry):
    trainable = True
    sigma_det = 0.0

    def load(self, theta: np.ndarray, att: np.ndarray | None = None) -> None:
        self.theta = np.asarray(theta, float)
        self.att = None if att is None else np.asarray(att, float)

    def _powers(self, theta: np.ndarray) -> np.ndarray:            # windows × instances, noiseless
        raise NotImplementedError

    def read(self, theta: np.ndarray, rng: np.random.Generator,
             att: np.ndarray | None = None) -> np.ndarray:
        """One noisy detector read of every instance; attenuators act BEFORE detector noise."""
        I = self._powers(theta)
        if att is not None:
            I = I * np.asarray(att)[:, None]
        return np.maximum(I + rng.normal(0.0, self.sigma_det, I.shape), 0.0)

    def _require_loaded(self) -> None:
        if getattr(self, "theta", None) is None:
            raise RuntimeError("node not trained/loaded — call load(theta, att) first")

    def distribution(self, instance: int, rng: np.random.Generator | None = None,
                     reps: int = 40) -> list[float]:
        self._require_loaded()
        rng = rng or np.random.default_rng(0)
        acc = np.zeros(self.n_windows)
        for _ in range(reps):
            col = self.read(self.theta, rng, self.att)[:, instance]
            acc += col / (col.sum() + 1e-15)
        return (acc / reps).tolist()

    def detect(self, instance: int, rng: np.random.Generator) -> int:
        """One shot: a noisy read, then one detection event drawn from the window powers."""
        self._require_loaded()
        col = self.read(self.theta, rng, self.att)[:, instance]
        tot = col.sum()
        if tot <= 0:
            return int(rng.integers(self.n_windows))
        return int(min(np.searchsorted(np.cumsum(col / tot), rng.random()), self.n_windows - 1))


class HNCDWCSimBackend(_Trainable):
    """The HNC-DWC v2 physics simulation as a trainable node (shipped physics, any device)."""

    substrate = "simulated"

    def __init__(self, stack_seed: int, kind: str, sim_root: str | os.PathLike | None = None):
        self._init_geometry(kind)
        self.stack_seed = int(stack_seed)
        self.node_id = f"hnc-dwc-sim-{kind}-{stack_seed}"
        if kind == "bv2":
            from aureon.swarm.hnc_dwc_physics import bv_instances

            ph, g = bv_instances(4), np.repeat(np.arange(4), 4)
        else:
            s = KINDS[kind]["items"]
            ph = np.zeros((s + 1, s))
            for m in range(s):
                ph[m, m] = np.pi
            g = np.repeat(np.arange(s), 16 // s)
        self.dark = False
        root = sim_root or os.environ.get("AUREON_HNC_DWC_SIM", "")
        if root:                                   # legacy: the original study code on disk
            self._d, self._start, self.sigma_det = self._external(Path(root).resolve(), ph, g)
        else:
            from aureon.swarm import hnc_dwc_physics as PH

            self._d = PH.NodeOptics(self.stack_seed, self.n_windows, ph, g)
            self._start, self.sigma_det = PH.hnc_train_emit_only, float(PH.SIG_DET)
        self.n_params = self._d.npar
        self.n_emitters = 16
        self.theta, self.att = None, None

    def _external(self, root: Path, ph: np.ndarray, g: np.ndarray):
        dirs = [root / d for d in ("hnc-obsidian-sim", "hnc-quantum-benchmark", "hnc-dwc-v2")]
        if not all(d.is_dir() for d in dirs):
            self.dark = True
            raise RuntimeError("HNC-DWC simulation DARK — AUREON_HNC_DWC_SIM does not hold hnc-obsidian-sim/, "
                               "hnc-quantum-benchmark/, hnc-dwc-v2/ (unset it to use the shipped physics)")
        for d in dirs:
            if str(d) not in sys.path:
                sys.path.insert(0, str(d))
        cwd = os.getcwd()
        try:
            os.chdir(root.parent)
            import hnc_dwc_v2 as V                    # noqa: E402
            import hnc_quantum_benchmark as QB        # noqa: E402
        finally:
            os.chdir(cwd)
        d = V.DWC.__new__(V.DWC)
        d.ops, d.Pin = V.build_ops(self.stack_seed, "obsidian")
        d.npar = 16 + V.N_PLANES * V.NPIX
        d.M = self.n_windows
        d.D = QB.det_masks(d.M)[:, ::V.STRIDE].astype(float)
        d.ph_or, d.ans, d.O = ph, np.arange(d.M), np.exp(1j * ph[:, g])
        return d, V.hnc_train_emit_only, float(V.S.SIG_DET)

    def _powers(self, theta: np.ndarray) -> np.ndarray:
        return self._d.metric(self._d.forward(np.asarray(theta, float)))

    def emitter_only_start(self, rng: np.random.Generator) -> np.ndarray:
        """The v2 start: 700 HNC cycles on the 16 emitter phases only (planes flat)."""
        return self._start(self._d, self.stack_seed, rng)


class ToyLinearBackend(_Trainable):
    """Small random linear optical map — for testing swarm mechanics only, not hardware."""

    def __init__(self, seed: int, kind: str = "slice4", n_modes: int = 24, sigma_det: float = 0.002):
        self._init_geometry(kind)
        self.node_id = f"toy-{kind}-{seed}"
        r = np.random.default_rng(seed)
        self.n_emitters = 16
        self.n_params = self.n_emitters + n_modes
        self._A = (r.normal(size=(n_modes, self.n_emitters)) + 1j * r.normal(size=(n_modes, self.n_emitters))) / 4
        self._B = (r.normal(size=(n_modes, n_modes)) + 1j * r.normal(size=(n_modes, n_modes))) / np.sqrt(n_modes)
        self._D = np.zeros((self.n_windows, n_modes))
        for w, idx in enumerate(np.array_split(np.arange(n_modes), self.n_windows)):
            self._D[w, idx] = 1.0
        s = KINDS[kind]["items"]
        if KINDS[kind]["none"]:
            ph = np.zeros((s + 1, s))
            for m in range(s):
                ph[m, m] = np.pi
        else:
            ph = np.array([[np.pi * (bin(a & x).count("1") % 2) for x in range(4)] for a in range(4)])
        g = np.repeat(np.arange(s), self.n_emitters // s)
        self._O = np.exp(1j * ph[:, g])
        self.sigma_det = float(sigma_det)
        self.theta, self.att = None, None

    def _powers(self, theta: np.ndarray) -> np.ndarray:
        th = np.asarray(theta, float)
        E = self._A @ (self._O * np.exp(1j * th[:self.n_emitters])).T
        E = self._B @ (np.exp(1j * th[self.n_emitters:])[:, None] * E)
        return self._D @ np.abs(E) ** 2 / (self.n_emitters * 4)

    def emitter_only_start(self, rng: np.random.Generator) -> np.ndarray:
        return np.zeros(self.n_params)


# ═════════════════════════════════════════════════════════════════════════════
# Physical rigs — AUREON-WAVE/1 over TCP or USB serial
# ═════════════════════════════════════════════════════════════════════════════
PROTOCOL = "AUREON-WAVE/1"


class TcpTransport:
    """One line out, one line back, over TCP."""

    def __init__(self, host: str, port: int, timeout: float = 2.0):
        import socket

        self.endpoint = f"tcp://{host}:{port}"
        self._sock = socket.create_connection((host, int(port)), timeout=timeout)
        self._f = self._sock.makefile("rwb")

    def request(self, line: str) -> str:
        self._f.write((line.strip() + "\n").encode("ascii"))
        self._f.flush()
        reply = self._f.readline()
        if not reply:
            raise ConnectionError(f"{self.endpoint}: connection closed")
        return reply.decode("ascii", "replace").strip()

    def close(self) -> None:
        try:
            self._f.close()
            self._sock.close()
        except Exception:  # noqa: BLE001
            pass


class SerialTransport:
    """One line out, one line back, over a USB serial port (needs the pyserial package)."""

    def __init__(self, port: str, baud: int = 115200, timeout: float = 2.0):
        try:
            import serial  # type: ignore
        except ImportError as exc:
            raise RuntimeError("serial rigs need the pyserial package") from exc
        self.endpoint = f"serial://{port}?baud={baud}"
        self._ser = serial.Serial(port, baud, timeout=timeout)

    def request(self, line: str) -> str:
        self._ser.write((line.strip() + "\n").encode("ascii"))
        self._ser.flush()
        reply = self._ser.readline()
        if not reply:
            raise TimeoutError(f"{self.endpoint}: no reply")
        return reply.decode("ascii", "replace").strip()

    def close(self) -> None:
        try:
            self._ser.close()
        except Exception:  # noqa: BLE001
            pass


def open_transport(endpoint: str, timeout: float = 2.0) -> Any:
    """``tcp://host:port`` or ``serial:///dev/ttyUSB0?baud=115200`` (``serial://COM3`` on Windows)."""
    from urllib.parse import parse_qs, urlparse

    u = urlparse(endpoint)
    if u.scheme == "tcp":
        return TcpTransport(u.hostname or "127.0.0.1", u.port or 7777, timeout)
    if u.scheme == "serial":
        port = (u.netloc + u.path) or u.path
        baud = int((parse_qs(u.query).get("baud") or ["115200"])[0])
        return SerialTransport(port, baud, timeout)
    raise ValueError(f"unknown wave-node endpoint '{endpoint}' (tcp://… or serial://…)")


class PhysicalNodeBackend(_Geometry):
    """A rig speaking AUREON-WAVE/1. It answers shots; it is not retrained from here."""

    trainable = False

    def __init__(self, endpoint: str, transport: Any = None, timeout: float = 2.0):
        self.endpoint = endpoint
        self._t = transport or open_transport(endpoint, timeout)
        reply = self._t.request(f"HELLO {PROTOCOL}").split()
        if len(reply) != 5 or reply[0] != "NODE":
            raise ValueError(f"{endpoint}: not an AUREON-WAVE/1 node (replied {' '.join(reply)[:80]!r})")
        _, rid, kind, substrate, nw = reply
        self._init_geometry(kind)
        if int(nw) != self.n_windows:
            raise ValueError(f"{endpoint}: {kind} needs {self.n_windows} windows, rig reports {nw}")
        self.substrate = substrate if substrate in ("physical", "simulated") else "unknown"
        self.declared_by_device = True
        self.node_id = f"{rid}@{endpoint}"
        self._counts_ok = True

    def detect(self, instance: int, rng: np.random.Generator | None = None) -> int:
        r = self._t.request(f"SHOT {int(instance)}").split()
        if len(r) != 2 or r[0] != "DET":
            raise RuntimeError(f"{self.node_id}: bad shot reply {' '.join(r)[:60]!r}")
        w = int(r[1])
        if not 0 <= w < self.n_windows:
            raise RuntimeError(f"{self.node_id}: window {w} out of range")
        return w

    def counts(self, instance: int, shots: int) -> list[int]:
        if self._counts_ok:
            r = self._t.request(f"COUNTS {int(instance)} {int(shots)}").split()
            if r and r[0] == "COUNTS" and len(r) == self.n_windows + 1:
                return [int(x) for x in r[1:]]
            self._counts_ok = False                   # rig does not batch: fall back to single shots
        c = [0] * self.n_windows
        for _ in range(int(shots)):
            c[self.detect(instance)] += 1
        return c

    def distribution(self, instance: int, shots: int = 200) -> list[float]:
        c = np.asarray(self.counts(instance, shots), float)
        return (c / max(c.sum(), 1.0)).tolist()

    def read(self, *_: Any, **__: Any) -> None:
        raise NotImplementedError(f"{self.node_id} is a physical rig — it trains on its own hardware")

    def close(self) -> None:
        self._t.close()


class RigEmulator:
    """A local TCP server that serves any backend over AUREON-WAVE/1, for tests and rig bring-up.

    It always declares ``substrate = simulated``: it is the protocol, not the physics.
    """

    def __init__(self, backend: Any, host: str = "127.0.0.1", port: int = 0, seed: int = 0):
        import socketserver
        import threading

        be, rng = backend, np.random.default_rng(seed)
        lock = threading.Lock()

        class _H(socketserver.StreamRequestHandler):
            def handle(self) -> None:
                for raw in self.rfile:
                    parts = raw.decode("ascii", "replace").split()
                    try:
                        if parts[:1] == ["HELLO"]:
                            out = f"NODE emu-{be.node_id} {be.kind} simulated {be.n_windows}"
                        elif parts[:1] == ["SHOT"]:
                            with lock:
                                out = f"DET {be.detect(int(parts[1]), rng)}"
                        elif parts[:1] == ["COUNTS"]:
                            c = [0] * be.n_windows
                            with lock:
                                for _ in range(int(parts[2])):
                                    c[be.detect(int(parts[1]), rng)] += 1
                            out = "COUNTS " + " ".join(map(str, c))
                        else:
                            out = "ERR unsupported"
                    except Exception as exc:  # noqa: BLE001
                        out = f"ERR {type(exc).__name__}"
                    self.wfile.write((out + "\n").encode("ascii"))
                    self.wfile.flush()

        class _S(socketserver.ThreadingTCPServer):
            daemon_threads = True
            allow_reuse_address = True

        self._srv = _S((host, port), _H)
        self.endpoint = f"tcp://{host}:{self._srv.server_address[1]}"
        self._th = threading.Thread(target=self._srv.serve_forever, daemon=True)

    def start(self) -> "RigEmulator":
        self._th.start()
        return self

    def stop(self) -> None:
        self._srv.shutdown()
        self._srv.server_close()
