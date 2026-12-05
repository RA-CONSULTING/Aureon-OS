"""
Wave Device — what this machine is, and what wave swarm it can build.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Plug-and-play step 1 and 2 for every device Aureon-OS is installed on:

* ``profile_device()`` reads the machine: OS, CPUs usable by this process, RAM,
  free disk, load, NVIDIA GPU (via nvidia-smi if present), USB serial ports,
  USB software-defined radios, configured wave-node endpoints, and a measured
  HNC training speed (a short micro-benchmark on the shipped physics).
  Standard library only; every probe is guarded and names what it could not read.
* ``plan_build(profile)`` sizes the ground-up build: how many worker processes
  (CPUs − 1, capped by RAM at ~0.4 GB each), which node kinds in which order
  (bv2 first for the BV sentinel, then slice8 for Grover N ≥ 5, then slice4),
  the target node counts (the shipped pool's composition, 24/64/64 by default),
  the device-unique stack seeds, and an honest time estimate. A device with
  under 1.5 GB free RAM, or that is asked not to build, runs ``replay_only``:
  it uses the shipped calibrated pool and builds nothing.

A USB SDR is reported as candidate hardware for an RF node; it is never used on
its own, because a radio is not a wave computer until a rig bridge speaks
AUREON-WAVE/1 for it.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import platform
import shutil
import subprocess
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

__all__ = ["DeviceProfile", "BuildPlan", "profile_device", "plan_build", "configured_endpoints",
           "KNOWN_SDR_USB_IDS", "DEFAULT_TARGET"]

#: vendor:product → name (USB SDRs worth naming as RF-node candidates)
KNOWN_SDR_USB_IDS = {
    "0bda:2838": "RTL-SDR (RTL2832U)", "0bda:2832": "RTL-SDR (RTL2832U)",
    "1d50:6089": "HackRF One", "1d50:60a1": "Airspy", "0456:b673": "ADALM-Pluto",
    "2500:0020": "Ettus USRP B200", "2500:0021": "Ettus USRP B200mini", "2500:0022": "Ettus USRP B205mini",
    "1d50:6108": "LimeSDR", "0403:601f": "LimeSDR-USB",
}
#: the shipped pool's composition — what a full ground-up build reproduces
DEFAULT_TARGET = {"bv2": 24, "slice8": 64, "slice4": 64}
GB_PER_WORKER = 0.4
MIN_FREE_GB = 1.5
READS_PER_NODE = 2 * 700 + 2 * 6000 + 2 * 600 + 400   # emitter start + HNC + attenuators + P readout


def _ram_gb() -> tuple[float | None, float | None]:
    try:                                                   # Linux
        info = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, v = line.split(":", 1)
            info[k] = float(v.split()[0]) / 1024 / 1024
        return round(info["MemTotal"], 2), round(info.get("MemAvailable", info["MemFree"]), 2)
    except Exception:  # noqa: BLE001
        pass
    try:                                                   # macOS
        tot = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True,
                                 timeout=3).stdout.strip())
        return round(tot / 2 ** 30, 2), None
    except Exception:  # noqa: BLE001
        pass
    try:                                                   # Windows
        import ctypes

        class _MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        ms = _MS()
        ms.dwLength = ctypes.sizeof(_MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))  # type: ignore[attr-defined]
        return round(ms.ullTotalPhys / 2 ** 30, 2), round(ms.ullAvailPhys / 2 ** 30, 2)
    except Exception:  # noqa: BLE001
        return None, None


def _usable_cpus() -> int:
    try:
        return len(os.sched_getaffinity(0))                # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        return os.cpu_count() or 1


def _gpus() -> list[str]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    try:
        out = subprocess.run([exe, "--query-gpu=name", "--format=csv,noheader"], capture_output=True,
                             text=True, timeout=5).stdout
        return [x.strip() for x in out.splitlines() if x.strip()]
    except Exception:  # noqa: BLE001
        return []


def _serial_ports() -> tuple[list[str], str]:
    try:
        from serial.tools import list_ports  # type: ignore

        return sorted(p.device for p in list_ports.comports()), "pyserial"
    except Exception:  # noqa: BLE001
        pats = ["/dev/ttyUSB*", "/dev/ttyACM*", "/dev/cu.usbserial*", "/dev/cu.usbmodem*"]
        return sorted({p for pat in pats for p in glob.glob(pat)}), "device-files (pyserial not installed)"


def _sdrs() -> list[dict[str, str]]:
    found = []
    for d in glob.glob("/sys/bus/usb/devices/*"):
        try:
            vid = Path(d, "idVendor").read_text().strip()
            pid = Path(d, "idProduct").read_text().strip()
        except OSError:
            continue
        name = KNOWN_SDR_USB_IDS.get(f"{vid}:{pid}")
        if name:
            found.append({"usb_id": f"{vid}:{pid}", "name": name, "role": "RF-node candidate (needs a rig bridge)"})
    return found


def configured_endpoints(state_dir: Path | None = None) -> list[str]:
    """Rig endpoints from AUREON_WAVE_NODES (comma-separated) and <state>/wave_nodes.json."""
    eps = [e.strip() for e in os.environ.get("AUREON_WAVE_NODES", "").split(",") if e.strip()]
    if state_dir is not None:
        try:
            eps += [str(e) for e in json.loads((state_dir / "wave_nodes.json").read_text()).get("endpoints", [])]
        except Exception:  # noqa: BLE001
            pass
    return list(dict.fromkeys(eps))


def _bench_read_s() -> float | None:
    """Seconds per noisy node read on this machine (shipped physics, slice8 node)."""
    try:
        import numpy as np

        from aureon.swarm.wave_backends import HNCDWCSimBackend
        from aureon.swarm.wave_computer import node_objective

        b = HNCDWCSimBackend(1, "slice8")
        rng = np.random.default_rng(0)
        th = np.zeros(b.n_params)
        node_objective(b, th, rng)
        t = time.perf_counter()
        for _ in range(20):
            node_objective(b, th, rng)
        return (time.perf_counter() - t) / 20
    except Exception:  # noqa: BLE001
        return None


@dataclass
class DeviceProfile:
    device_id: str
    hostname: str
    os: str
    os_release: str
    machine: str
    python: str
    cpu_logical: int
    cpu_usable: int
    ram_total_gb: float | None
    ram_available_gb: float | None
    disk_free_gb: float | None
    load_1m: float | None
    gpus: list[str] = field(default_factory=list)
    serial_ports: list[str] = field(default_factory=list)
    serial_probe: str = ""
    sdrs: list[dict[str, str]] = field(default_factory=list)
    endpoints: list[str] = field(default_factory=list)
    read_s: float | None = None
    notes: list[str] = field(default_factory=list)
    ts: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def profile_device(state_dir: Path | None = None, benchmark: bool = True) -> DeviceProfile:
    host = platform.node() or "unknown"
    did = hashlib.sha256(f"{host}|{platform.machine()}|{uuid.getnode()}".encode()).hexdigest()[:16]
    tot, avail = _ram_gb()
    try:
        disk = round(shutil.disk_usage(str(state_dir or Path.cwd())).free / 2 ** 30, 1)
    except Exception:  # noqa: BLE001
        disk = None
    try:
        load = round(os.getloadavg()[0], 2)
    except Exception:  # noqa: BLE001
        load = None
    ports, how = _serial_ports()
    p = DeviceProfile(device_id=did, hostname=host, os=platform.system(), os_release=platform.release(),
                      machine=platform.machine(), python=platform.python_version(),
                      cpu_logical=os.cpu_count() or 1, cpu_usable=_usable_cpus(), ram_total_gb=tot,
                      ram_available_gb=avail, disk_free_gb=disk, load_1m=load, gpus=_gpus(), serial_ports=ports,
                      serial_probe=how, sdrs=_sdrs(), endpoints=configured_endpoints(state_dir),
                      read_s=_bench_read_s() if benchmark else None, ts=time.time())
    if tot is None:
        p.notes.append("RAM could not be read; planning assumes 2 GB free")
    if p.gpus:
        p.notes.append("GPU present but unused: the node physics is small dense matrices, CPU-bound per node")
    if p.sdrs:
        p.notes.append("USB SDR found: an RF-node candidate once a rig bridge speaks AUREON-WAVE/1")
    return p


@dataclass
class BuildPlan:
    plan_id: str
    device_id: str
    mode: str                      # build | replay_only
    workers: int
    target: dict[str, int]
    order: list[str]
    group: int
    seed_base: int
    per_node_s: float | None
    eta_hours: float | None
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _target_from_env() -> dict[str, int]:
    raw = os.environ.get("AUREON_WAVE_BUILD_TARGET", "")
    if not raw:
        return dict(DEFAULT_TARGET)
    out = {}
    for part in raw.split(","):
        try:
            k, v = part.split(":")
            if k.strip() in DEFAULT_TARGET:
                out[k.strip()] = max(0, int(v))
        except ValueError:
            continue
    return out or dict(DEFAULT_TARGET)


def plan_build(profile: DeviceProfile, target: dict[str, int] | None = None) -> BuildPlan:
    from aureon.swarm.wave_computer import CASIMIR_GROUP

    target = dict(target or _target_from_env())
    reasons = []
    avail = profile.ram_available_gb if profile.ram_available_gb is not None else 2.0
    w_cpu = max(1, profile.cpu_usable - 1)
    w_ram = int(max(0.0, avail - 1.0) // GB_PER_WORKER)
    workers = max(0, min(w_cpu, w_ram, _env_int("AUREON_WAVE_BUILD_WORKERS", 1 << 30)))
    mode = "build"
    if os.environ.get("AUREON_WAVE_BUILD", "1") == "0":
        mode, workers = "replay_only", 0
        reasons.append("AUREON_WAVE_BUILD=0")
    elif avail < MIN_FREE_GB or workers < 1:
        mode, workers = "replay_only", 0
        reasons.append(f"{avail:.1f} GB free RAM < {MIN_FREE_GB} GB, or no worker fits")
    elif profile.read_s is None:
        mode, workers = "replay_only", 0
        reasons.append("the shipped physics did not run on this device (benchmark failed)")
    else:
        reasons.append(f"{profile.cpu_usable} usable CPUs, {avail:.1f} GB free → {workers} workers "
                       f"(CPUs−1 = {w_cpu}, RAM cap = {w_ram})")
    order = [k for k in ("bv2", "slice8", "slice4") if target.get(k)]
    per_node = None if profile.read_s is None else profile.read_s * READS_PER_NODE
    total = sum(target.values())
    eta = None if (per_node is None or not workers) else round(total * per_node / workers / 3600, 2)
    seed_base = 10_000_000 + int(profile.device_id[:6], 16) * 1000
    pid = hashlib.sha256(json.dumps([profile.device_id, target, workers, mode], sort_keys=True).encode()
                         ).hexdigest()[:12]
    return BuildPlan(plan_id=pid, device_id=profile.device_id, mode=mode, workers=workers, target=target,
                     order=order, group=CASIMIR_GROUP, seed_base=seed_base,
                     per_node_s=None if per_node is None else round(per_node, 1), eta_hours=eta, reasons=reasons)


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default
