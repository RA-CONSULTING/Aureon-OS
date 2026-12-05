"""Isolated, memory-bounded HNC/Auris/QGITA research benchmarks.

The sparse namespace is synthetic. Resource measurements are local telemetry.
No result from this module changes physical RAM, firmware, the pagefile, or the
production Aureon runtime.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import platform
import queue
import random
import shutil
import statistics
import subprocess
import sys
import threading
import time
from collections import OrderedDict, deque
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Mapping, Protocol, Sequence

import psutil

SCHEMA_VERSION = "aureon-memory-research-v1"
UNIT_BYTES = 4096
MIB = 1024**2
GIB = 1024**3
TIB = 1024**4
MAX_LOGICAL_BYTES = 4 * TIB
MAX_READ_BYTES = 256 * MIB
MAX_WARMUP_UNITS = 4096
MAX_BLOCKS = 100
ARMS = ("fixed", "reactive", "research")
PHI = (1.0 + math.sqrt(5.0)) / 2.0
PHI_SQUARED = PHI * PHI
PHI_INVERSE_SQUARED = 1.0 / PHI_SQUARED
RESEARCH_VARIANTS = (
    "hnc_auris_qgita",
    "hnc_phi2_tensor",
    "hnc_legacy_druid",
    "hnc_legacy_druid_online",
    "hnc_closed_loop_swarm",
)


class SafetyError(RuntimeError):
    """A benchmark safety or isolation precondition failed."""


class ControllerArm(StrEnum):
    FIXED = "fixed"
    REACTIVE = "reactive"
    RESEARCH = "research"


@dataclass(frozen=True)
class ResearchProtocol:
    mode: str = "deterministic"
    profile: str = "pilot"
    seed: int = 20261121
    logical_size_bytes: int = GIB
    read_bytes: int = 4 * MIB
    unit_size_bytes: int = UNIT_BYTES
    windows: int = 20
    blocks: int = 1
    warmup_units: int = 0
    sample_interval_s: float = 0.05
    timeout_s: float = 90.0
    minimum_available_bytes: int = 128 * MIB
    maximum_process_private_bytes: int = 256 * MIB
    minimum_disk_free_bytes: int = GIB
    maximum_samples: int = 4096
    minimum_complete_blocks: int = 10
    throughput_noninferiority_fraction: float = 0.05
    minimum_memory_improvement_fraction: float = 0.05
    research_variant: str = "hnc_auris_qgita"
    tensor_horizon: int = 8
    tensor_gain: float = 1.0
    tensor_max_cache_entries: int = 32
    tensor_max_chunk_bytes: int = 64 * 1024
    tensor_max_workers: int = 2
    controller_warmup_windows: int = 0
    controller_warmup_read_bytes: int = 0
    online_calibration_dwell_windows: int = 5
    swarm_agent_alpha: float = 0.3
    swarm_agent_eta: float = 1.0

    def __post_init__(self) -> None:
        if self.mode not in {"deterministic", "live-ble"}:
            raise ValueError("mode must be deterministic or live-ble")
        if self.profile not in {"pilot", "confirmation"}:
            raise ValueError("profile must be pilot or confirmation")
        if self.seed < 0:
            raise ValueError("seed must be non-negative")
        if not UNIT_BYTES <= self.unit_size_bytes <= MIB:
            raise ValueError("unit size must be between 4 KiB and 1 MiB")
        if self.unit_size_bytes % UNIT_BYTES:
            raise ValueError("unit size must be a multiple of 4 KiB")
        if not self.unit_size_bytes <= self.logical_size_bytes <= MAX_LOGICAL_BYTES:
            raise ValueError("logical size must be between one unit and 4 TiB")
        if self.logical_size_bytes % self.unit_size_bytes:
            raise ValueError("logical size must be a multiple of the unit size")
        if self.read_bytes < self.unit_size_bytes or self.read_bytes % self.unit_size_bytes:
            raise ValueError("read bytes must be a positive multiple of the unit size")
        if self.read_bytes > MAX_READ_BYTES:
            raise ValueError("actual reads are capped at 256 MiB per segment")
        if not 12 <= self.windows <= 512:
            raise ValueError("at least 12 windows and at most 512 measurement windows are required")
        if self.read_bytes // self.unit_size_bytes < self.windows:
            raise ValueError("read bytes must provide at least one unit per measurement window")
        if not 1 <= self.blocks <= MAX_BLOCKS or not 0 <= self.warmup_units <= MAX_WARMUP_UNITS:
            raise ValueError("blocks or warmup units exceed the bounded research limits")
        if self.sample_interval_s <= 0 or self.timeout_s <= 0:
            raise ValueError("sample interval and timeout must be positive")
        if self.maximum_samples < 2:
            raise ValueError("at least two telemetry samples are required")
        if not 0 <= self.throughput_noninferiority_fraction < 1:
            raise ValueError("throughput non-inferiority fraction must be in [0, 1)")
        if not 0 <= self.minimum_memory_improvement_fraction < 1:
            raise ValueError("minimum memory improvement fraction must be in [0, 1)")
        if self.research_variant not in RESEARCH_VARIANTS:
            raise ValueError(f"research variant must be one of {RESEARCH_VARIANTS}")
        if not 1 <= self.tensor_horizon <= 34:
            raise ValueError("tensor horizon must be between 1 and 34 samples")
        if not math.isfinite(self.tensor_gain) or not 0.5 <= self.tensor_gain <= 1.5:
            raise ValueError("tensor gain must be finite and between 0.5 and 1.5")
        if not 0 <= self.tensor_max_cache_entries <= 32:
            raise ValueError("tensor cache ceiling must be between 0 and 32 entries")
        if (
            not UNIT_BYTES <= self.tensor_max_chunk_bytes <= 256 * 1024
            or self.tensor_max_chunk_bytes % UNIT_BYTES
        ):
            raise ValueError("tensor chunk ceiling must be a bounded multiple of 4 KiB")
        if not 1 <= self.tensor_max_workers <= 2:
            raise ValueError("tensor worker ceiling must be between 1 and 2")
        if not 1 <= self.online_calibration_dwell_windows <= 32:
            raise ValueError("online calibration dwell must be between 1 and 32 windows")
        if not math.isfinite(self.swarm_agent_alpha) or not 0.1 <= self.swarm_agent_alpha <= 0.6:
            raise ValueError("swarm agent alpha must be finite and between 0.1 and 0.6")
        if not math.isfinite(self.swarm_agent_eta) or not 0.25 <= self.swarm_agent_eta <= 2.0:
            raise ValueError("swarm agent eta must be finite and between 0.25 and 2.0")
        if (self.controller_warmup_windows == 0) != (self.controller_warmup_read_bytes == 0):
            raise ValueError("controller warmup windows and read bytes must be configured together")
        if self.controller_warmup_windows:
            if not 1 <= self.controller_warmup_windows <= 256:
                raise ValueError("controller warmup windows must be between 1 and 256")
            if (
                self.controller_warmup_read_bytes < self.unit_size_bytes
                or self.controller_warmup_read_bytes > 64 * MIB
                or self.controller_warmup_read_bytes % self.unit_size_bytes
            ):
                raise ValueError("controller warmup reads must be bounded whole units up to 64 MiB")
            if self.controller_warmup_read_bytes // self.unit_size_bytes < self.controller_warmup_windows:
                raise ValueError("controller warmup reads must provide one unit per warmup window")
        if self.research_variant == "hnc_closed_loop_swarm" and self.controller_warmup_windows < 20:
            raise ValueError("closed-loop swarm requires at least 20 controller warmup windows")
        if self.research_variant == "hnc_legacy_druid_online":
            minimum_adaptation = 10 * self.online_calibration_dwell_windows
            if self.controller_warmup_windows < minimum_adaptation:
                raise ValueError(
                    "online calibration requires at least two complete gain rounds "
                    f"({minimum_adaptation} warmup windows)"
                )

    @classmethod
    def for_profile(cls, profile: str, *, mode: str = "deterministic") -> ResearchProtocol:
        if profile == "confirmation":
            return cls(
                mode=mode,
                profile=profile,
                logical_size_bytes=MAX_LOGICAL_BYTES,
                read_bytes=64 * MIB,
                windows=20,
                blocks=10,
                warmup_units=32,
                timeout_s=240.0,
            )
        return cls(mode=mode)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MemoryAction:
    worker_count: int = 2
    queue_capacity: int = 2
    cache_entries: int = 8
    chunk_size_bytes: int = 64 * 1024

    def estimated_payload_bytes(self) -> int:
        return self.chunk_size_bytes * (
            self.worker_count + self.queue_capacity + self.cache_entries
        )


@dataclass(frozen=True)
class MemoryBounds:
    min_workers: int = 1
    max_workers: int = 2
    min_queue: int = 1
    max_queue: int = 4
    min_cache_entries: int = 0
    max_cache_entries: int = 32
    min_chunk_bytes: int = UNIT_BYTES
    max_chunk_bytes: int = 256 * 1024
    max_action_bytes: int = 16 * MIB

    def __post_init__(self) -> None:
        if self.min_workers < 1 or self.max_workers < self.min_workers:
            raise ValueError("invalid worker bounds")
        if self.min_queue < 1 or self.max_queue < self.min_queue:
            raise ValueError("invalid queue bounds")
        if self.min_cache_entries < 0 or self.max_cache_entries < self.min_cache_entries:
            raise ValueError("invalid cache bounds")
        if self.min_chunk_bytes < UNIT_BYTES or self.max_chunk_bytes < self.min_chunk_bytes:
            raise ValueError("invalid chunk bounds")
        minimum = self.min_chunk_bytes * (self.min_workers + self.min_queue)
        if self.max_action_bytes < minimum:
            raise ValueError("maximum action bytes cannot hold the minimum action")

    def clamp(self, action: MemoryAction) -> MemoryAction:
        workers = min(self.max_workers, max(self.min_workers, int(action.worker_count)))
        queue_capacity = min(self.max_queue, max(self.min_queue, int(action.queue_capacity)))
        cache_entries = min(
            self.max_cache_entries,
            max(self.min_cache_entries, int(action.cache_entries)),
        )
        chunk = min(self.max_chunk_bytes, max(self.min_chunk_bytes, int(action.chunk_size_bytes)))
        chunk = max(self.min_chunk_bytes, (chunk // UNIT_BYTES) * UNIT_BYTES)

        allowed_cache = self.max_action_bytes // chunk - workers - queue_capacity
        cache_entries = max(self.min_cache_entries, min(cache_entries, allowed_cache))
        allowed_queue = self.max_action_bytes // chunk - workers - cache_entries
        queue_capacity = max(self.min_queue, min(queue_capacity, allowed_queue))
        allowed_workers = self.max_action_bytes // chunk - queue_capacity - cache_entries
        workers = max(self.min_workers, min(workers, allowed_workers))
        units = max(1, workers + queue_capacity + cache_entries)
        chunk = min(chunk, self.max_action_bytes // units)
        chunk = (chunk // UNIT_BYTES) * UNIT_BYTES
        if chunk < self.min_chunk_bytes:
            raise SafetyError("memory bounds cannot contain the requested action")
        result = MemoryAction(workers, queue_capacity, cache_entries, chunk)
        if result.estimated_payload_bytes() > self.max_action_bytes:
            raise SafetyError("clamped action exceeds the payload ceiling")
        return result


@dataclass(frozen=True)
class ControllerTelemetry:
    system_total_bytes: int
    system_available_bytes: int
    process_rss_bytes: int
    process_private_bytes: int | None
    throughput_bytes_per_second: float = 0.0
    cache_fill_ratio: float = 0.0
    error_rate: float = 0.0

    @property
    def pressure(self) -> float:
        if self.system_total_bytes <= 0:
            return 1.0
        return min(1.0, max(0.0, 1.0 - self.system_available_bytes / self.system_total_bytes))


class Controller(Protocol):
    def decide(
        self,
        telemetry: ControllerTelemetry,
        previous: MemoryAction,
    ) -> MemoryAction: ...

    def trace(self) -> list[dict[str, Any]]: ...


def _shrink(action: MemoryAction, bounds: MemoryBounds) -> MemoryAction:
    return bounds.clamp(
        MemoryAction(
            worker_count=max(bounds.min_workers, action.worker_count - 1),
            queue_capacity=max(bounds.min_queue, action.queue_capacity - 1),
            cache_entries=max(bounds.min_cache_entries, action.cache_entries // 2),
            chunk_size_bytes=max(bounds.min_chunk_bytes, action.chunk_size_bytes // 2),
        )
    )


def _grow(action: MemoryAction, bounds: MemoryBounds) -> MemoryAction:
    chunk = min(bounds.max_chunk_bytes, action.chunk_size_bytes * 2)
    cache = min(bounds.max_cache_entries, action.cache_entries + 2)
    queue_capacity = min(bounds.max_queue, action.queue_capacity + 1)
    workers = min(bounds.max_workers, action.worker_count + 1)
    return bounds.clamp(MemoryAction(workers, queue_capacity, cache, chunk))


class FixedController:
    def __init__(self, bounds: MemoryBounds):
        self._action = bounds.clamp(MemoryAction())
        self._trace: list[dict[str, Any]] = []

    def decide(self, telemetry: ControllerTelemetry, previous: MemoryAction) -> MemoryAction:
        del telemetry, previous
        self._trace.append({"action": asdict(self._action), "reason": "fixed"})
        return self._action

    def trace(self) -> list[dict[str, Any]]:
        return list(self._trace)


class ReactiveController:
    def __init__(self, bounds: MemoryBounds, *, high_pressure: float = 0.85, low_pressure: float = 0.65):
        self._bounds = bounds
        self._high = high_pressure
        self._low = low_pressure
        self._trace: list[dict[str, Any]] = []

    def decide(self, telemetry: ControllerTelemetry, previous: MemoryAction) -> MemoryAction:
        previous = self._bounds.clamp(previous)
        if telemetry.pressure >= self._high or telemetry.error_rate > 0:
            action = _shrink(previous, self._bounds)
            reason = "pressure_or_error"
        elif telemetry.pressure <= self._low:
            action = _grow(previous, self._bounds)
            reason = "headroom"
        else:
            action = previous
            reason = "hold"
        self._trace.append(
            {"action": asdict(action), "reason": reason, "pressure": telemetry.pressure}
        )
        return action

    def trace(self) -> list[dict[str, Any]]:
        return list(self._trace)


@dataclass(frozen=True)
class ResearchSignals:
    hnc_lambda: float
    hnc_coherence: float
    hnc_stability: float
    auris_consensus: str
    auris_confidence: float
    qgita_status: str
    qgita_global_r: float | None
    qgita_lighthouse: float | None
    qgita_regime: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class _ResearchVault:
    def __init__(self, telemetry: ControllerTelemetry, state: Any):
        pressure = telemetry.pressure
        self.last_casimir_force = pressure * 10.0
        self.last_lambda_t = float(state.lambda_t)
        self.dominant_frequency_hz = 528.0
        self.love_amplitude = 1.0 - pressure
        self.gratitude_score = 1.0 - telemetry.error_rate
        self.cortex_snapshot = {
            "gamma": max(0.0, float(getattr(state, "coherence_gamma", 0.0))),
            "delta": pressure,
        }
        self.dominant_chakra = "foundation" if pressure >= 0.85 else "love"
        self.max_size = 1000
        self._size = int(1000 * min(1.0, max(0.0, telemetry.cache_fill_ratio)))

    def __len__(self) -> int:
        return self._size


class ResearchModelAdapter:
    """Fresh process-local HNC, Auris, and QGITA instances."""

    def __init__(self, state_path: Path):
        if state_path.exists():
            raise SafetyError("research HNC state path must be new and isolated")
        os.environ["AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS"] = "1"
        os.environ["AUREON_AUDIT_MODE"] = "1"
        os.environ["AUREON_ACTIVATE_ON_IMPORT"] = "0"
        os.environ.pop("AUREON_QUEEN_REPAIR_ROOT", None)
        os.environ.pop("AUREON_REDIS_URL", None)

        from aureon.core.aureon_lambda_engine import LambdaEngine
        from aureon.wisdom.aureon_qgita_framework import QGITAMarketAnalyzer

        self._engine = LambdaEngine(state_path=state_path)
        self._auris = self._load_auris()()
        self._qgita = QGITAMarketAnalyzer()
        self._steps = 0

    @staticmethod
    def _load_auris() -> type:
        module_name = "_aureon_memory_research_auris"
        if module_name in sys.modules:
            return sys.modules[module_name].AurisMetacognition
        path = Path(__file__).resolve().parents[1] / "vault" / "auris_metacognition.py"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise SafetyError("cannot load the isolated Auris implementation")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module.AurisMetacognition

    def observe(self, telemetry: ControllerTelemetry) -> ResearchSignals:
        self._steps += 1
        state = self._engine.step(
            readings=None,
            volatility=telemetry.pressure,
            vault=None,
            auto_persist=False,
        )
        vote = self._auris.vote(_ResearchVault(telemetry, state))
        self._qgita.feed_price(max(1e-9, telemetry.pressure), timestamp=float(self._steps))
        raw = self._qgita.analyze()
        complete = raw.get("status") == "complete"
        coherence = raw.get("coherence", {}) if complete else {}
        stage2 = raw.get("stage2", {}) if complete else {}
        return ResearchSignals(
            hnc_lambda=float(state.lambda_t),
            hnc_coherence=float(getattr(state, "coherence_gamma", 0.0)),
            hnc_stability=float(getattr(state, "stability", 0.0)),
            auris_consensus=str(vote.consensus),
            auris_confidence=float(vote.confidence),
            qgita_status=str(raw.get("status", "unknown")),
            qgita_global_r=float(coherence["global_R"]) if complete else None,
            qgita_lighthouse=(
                float(stage2["current_lighthouse_intensity"]) if complete else None
            ),
            qgita_regime=str(raw.get("regime", "warming_up")),
        )


class ResearchController:
    def __init__(self, bounds: MemoryBounds, state_path: Path):
        self._bounds = bounds
        self._reactive = ReactiveController(bounds)
        self._models = ResearchModelAdapter(state_path)
        self._trace: list[dict[str, Any]] = []

    def decide(self, telemetry: ControllerTelemetry, previous: MemoryAction) -> MemoryAction:
        action = self._reactive.decide(telemetry, previous)
        signals = self._models.observe(telemetry)
        stabilize = (
            signals.auris_consensus in {"SELL", "STABILISE"}
            or signals.qgita_regime == "chaotic"
            or signals.hnc_stability < 0.25
        )
        expand = (
            signals.auris_consensus in {"BUY", "RALLY"}
            and signals.qgita_regime == "coherent"
            and signals.hnc_stability >= 0.6
            and telemetry.pressure < 0.65
        )
        if stabilize:
            action = _shrink(action, self._bounds)
            reason = "research_stabilise"
        elif expand:
            action = _grow(action, self._bounds)
            reason = "research_expand"
        else:
            reason = "research_hold"
        self._trace.append(
            {"action": asdict(action), "reason": reason, "signals": signals.to_dict()}
        )
        return action

    def trace(self) -> list[dict[str, Any]]:
        return list(self._trace)


class ScalarMemoryFeedbackTensor:
    """NumPy-free 1x1 specialization of the HNC memory convolution.

    The normalized phi^-2 kernel is a new benchmark research choice, not a
    constant supplied by the HNC paper. Lags beyond the available history
    contribute nothing and the remaining weights are renormalized.
    """

    def __init__(self, horizon: int):
        if not 1 <= horizon <= 34:
            raise ValueError("tensor horizon must be between 1 and 34 samples")
        self.weights = tuple(PHI_INVERSE_SQUARED**lag for lag in range(horizon))
        self._history: deque[float] = deque(maxlen=horizon)

    def observe(self, phi_now: float) -> float:
        value = float(phi_now)
        if not math.isfinite(value):
            raise ValueError("tensor field must be finite")
        self._history.append(value)
        weights = self.weights[: len(self._history)]
        normalizer = math.fsum(weights)
        return math.fsum(
            weight * sample
            for weight, sample in zip(weights, reversed(self._history), strict=True)
        ) / normalizer

    @property
    def history_samples(self) -> int:
        return len(self._history)

    def reset(self) -> None:
        self._history.clear()


class Phi2TensorController:
    """Bounded reactive control driven by an HNC phi-squared memory tensor."""

    def __init__(self, bounds: MemoryBounds, protocol: ResearchProtocol):
        self._bounds = bounds
        self._tensor = ScalarMemoryFeedbackTensor(protocol.tensor_horizon)
        self._gain = protocol.tensor_gain
        self._ceiling = bounds.clamp(
            MemoryAction(
                worker_count=protocol.tensor_max_workers,
                queue_capacity=2,
                cache_entries=protocol.tensor_max_cache_entries,
                chunk_size_bytes=protocol.tensor_max_chunk_bytes,
            )
        )
        self._high = 0.85
        self._low = 0.65
        self._trace: list[dict[str, Any]] = []

    def _limit(self, action: MemoryAction) -> MemoryAction:
        return self._bounds.clamp(
            MemoryAction(
                worker_count=min(action.worker_count, self._ceiling.worker_count),
                queue_capacity=min(action.queue_capacity, self._ceiling.queue_capacity),
                cache_entries=min(action.cache_entries, self._ceiling.cache_entries),
                chunk_size_bytes=min(action.chunk_size_bytes, self._ceiling.chunk_size_bytes),
            )
        )

    def _shrink(self, action: MemoryAction) -> MemoryAction:
        chunk = int(action.chunk_size_bytes / PHI_SQUARED)
        chunk = max(self._bounds.min_chunk_bytes, (chunk // UNIT_BYTES) * UNIT_BYTES)
        return self._bounds.clamp(
            MemoryAction(
                worker_count=max(self._bounds.min_workers, action.worker_count - 1),
                queue_capacity=max(self._bounds.min_queue, action.queue_capacity - 1),
                cache_entries=max(
                    self._bounds.min_cache_entries,
                    int(action.cache_entries / PHI_SQUARED),
                ),
                chunk_size_bytes=chunk,
            )
        )

    def _grow(self, action: MemoryAction) -> MemoryAction:
        cache = max(action.cache_entries + 1, math.ceil(action.cache_entries * PHI_SQUARED))
        chunk = max(
            action.chunk_size_bytes + UNIT_BYTES,
            math.ceil(action.chunk_size_bytes * PHI_SQUARED / UNIT_BYTES) * UNIT_BYTES,
        )
        return self._limit(
            MemoryAction(
                worker_count=min(self._ceiling.worker_count, action.worker_count + 1),
                queue_capacity=min(self._ceiling.queue_capacity, action.queue_capacity + 1),
                cache_entries=min(self._ceiling.cache_entries, cache),
                chunk_size_bytes=min(self._ceiling.chunk_size_bytes, chunk),
            )
        )

    def decide(self, telemetry: ControllerTelemetry, previous: MemoryAction) -> MemoryAction:
        previous = self._limit(self._bounds.clamp(previous))
        theta = self._tensor.observe(telemetry.pressure)
        effective_pressure = min(1.0, max(0.0, self._gain * theta))
        if telemetry.error_rate > 0 or effective_pressure >= self._high:
            action = self._shrink(previous)
            reason = "phi2_tensor_shrink"
        elif effective_pressure <= self._low:
            action = self._grow(previous)
            reason = "phi2_tensor_grow"
        else:
            action = previous
            reason = "phi2_tensor_hold"
        self._trace.append(
            {
                "action": asdict(action),
                "reason": reason,
                "pressure": telemetry.pressure,
                "tensor_theta": theta,
                "effective_pressure": effective_pressure,
                "tensor_gain": self._gain,
                "tensor_kernel": "normalized_phi_inverse_squared",
                "tensor_horizon": len(self._tensor.weights),
                "tensor_history_samples": self._tensor.history_samples,
                "research_variant": "hnc_phi2_tensor",
            }
        )
        return action

    def trace(self) -> list[dict[str, Any]]:
        return list(self._trace)

class LegacyDruidAdapter:
    """Isolated LambdaEngine with its original beta and EPAS/Druid constants."""

    def __init__(self, state_path: Path):
        if state_path.exists():
            raise SafetyError("legacy Druid HNC state path must be new and isolated")
        os.environ["AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS"] = "1"
        os.environ["AUREON_AUDIT_MODE"] = "1"
        os.environ["AUREON_ACTIVATE_ON_IMPORT"] = "0"
        os.environ["AUREON_HNC_BETA"] = "0.25"
        os.environ.pop("AUREON_QUEEN_REPAIR_ROOT", None)
        os.environ.pop("AUREON_REDIS_URL", None)
        from aureon.core import aureon_lambda_engine as engine_module

        expected = {"ALPHA": 0.35, "G": 2.5, "BETA": 0.25, "TAU": 10}
        for name, value in expected.items():
            if not math.isclose(float(getattr(engine_module, name)), value, rel_tol=0.0, abs_tol=1e-12):
                raise SafetyError(f"legacy Druid {name} mismatch; use a fresh worker before HNC import")
        self._engine = engine_module.LambdaEngine(state_path=state_path)
        engine_path = Path(engine_module.__file__).resolve()
        druid_path = (
            Path(__file__).resolve().parents[2]
            / "aureon_fusion"
            / "knowledge"
            / "whitepapers"
            / "EPAS_Unified_Architecture_v2.md"
        )
        self._provenance = {
            "hnc_alpha": float(engine_module.ALPHA),
            "hnc_beta": float(engine_module.BETA),
            "hnc_g": float(engine_module.G),
            "hnc_tau_samples": int(engine_module.TAU),
            "hnc_source": str(engine_path.relative_to(Path(__file__).resolve().parents[2])),
            "hnc_source_sha256": hashlib.sha256(engine_path.read_bytes()).hexdigest(),
            "druid_source": "aureon_fusion/knowledge/whitepapers/EPAS_Unified_Architecture_v2.md",
            "druid_source_sha256": hashlib.sha256(druid_path.read_bytes()).hexdigest(),
        }

    def observe(self, telemetry: ControllerTelemetry) -> dict[str, Any]:
        state = self._engine.step(
            readings=None,
            volatility=telemetry.pressure,
            vault=None,
            auto_persist=False,
        )
        return {
            **self._provenance,
            "hnc_lambda": float(state.lambda_t),
            "hnc_coherence": float(getattr(state, "coherence_gamma", 0.0)),
            "hnc_stability": float(getattr(state, "stability", 0.0)),
            "druid_coherence_shutdown": 0.35,
            "druid_coherence_target": 0.945,
        }


class LegacyDruidTensorController(Phi2TensorController):
    """Phi-squared tensor scheduling driven by legacy HNC and Druid coherence."""

    def __init__(self, bounds: MemoryBounds, protocol: ResearchProtocol, state_path: Path):
        super().__init__(bounds, protocol)
        self._legacy = LegacyDruidAdapter(state_path)

    def decide(self, telemetry: ControllerTelemetry, previous: MemoryAction) -> MemoryAction:
        previous = self._limit(self._bounds.clamp(previous))
        signals = self._legacy.observe(telemetry)
        theta = self._tensor.observe(signals["hnc_lambda"])
        coherence = signals["hnc_coherence"]
        shutdown = signals["druid_coherence_shutdown"]
        target = signals["druid_coherence_target"]
        coherence_gate = min(1.0, max(0.0, (coherence - shutdown) / (target - shutdown)))
        hnc_adjustment = self._gain * coherence_gate * math.tanh(theta)
        effective_pressure = min(1.0, max(0.0, telemetry.pressure - hnc_adjustment))
        if telemetry.error_rate > 0 or coherence <= shutdown or effective_pressure >= self._high:
            action = self._shrink(previous)
            reason = "legacy_druid_shrink"
        elif effective_pressure <= self._low:
            action = self._grow(previous)
            reason = "legacy_druid_grow"
        else:
            action = previous
            reason = "legacy_druid_hold"
        self._trace.append(
            {
                "action": asdict(action),
                "reason": reason,
                "pressure": telemetry.pressure,
                "tensor_theta": theta,
                "tensor_input": "hnc_lambda",
                "tensor_gain": self._gain,
                "tensor_kernel": "normalized_phi_inverse_squared",
                "tensor_horizon": len(self._tensor.weights),
                "tensor_history_samples": self._tensor.history_samples,
                "druid_coherence_gate": coherence_gate,
                "effective_pressure": effective_pressure,
                "research_variant": "hnc_legacy_druid",
                "signals": signals,
            }
        )
        return action
class OnlineMemoryCalibrator:
    """Repeated-interval gain calibration using only measured local outcomes."""

    gain_offsets = (-0.5, -0.25, 0.0, 0.25, 0.5)
    throughput_floor = 0.95

    def __init__(self, center_gain: float, dwell_windows: int):
        self.gains = tuple(sorted({
            min(1.5, max(0.5, round(center_gain + offset, 2)))
            for offset in self.gain_offsets
        }))
        self.dwell_windows = dwell_windows
        self._samples: dict[float, list[tuple[int, float]]] = {gain: [] for gain in self.gains}
        self._selected_gain: float | None = None

    def gain_for_step(self, step: int) -> float:
        if self._selected_gain is not None:
            return self._selected_gain
        index = (step // self.dwell_windows) % len(self.gains)
        return self.gains[index]

    def record(self, gain: float, memory_bytes: int, throughput: float) -> None:
        if self._selected_gain is not None:
            raise SafetyError("cannot change online calibration after it freezes")
        if (
            gain not in self._samples
            or memory_bytes <= 0
            or not math.isfinite(throughput)
            or throughput < 0
        ):
            raise SafetyError("invalid online calibration outcome")
        self._samples[gain].append((memory_bytes, throughput))

    def summary(self) -> list[dict[str, float | int]]:
        return [
            {
                "gain": gain,
                "samples": len(samples),
                "mean_memory_bytes": statistics.fmean(sample[0] for sample in samples),
                "peak_memory_bytes": max(sample[0] for sample in samples),
                "mean_throughput_bytes_per_second": statistics.fmean(
                    sample[1] for sample in samples
                ),
            }
            for gain, samples in self._samples.items()
            if samples
        ]

    def freeze(self) -> float:
        if self._selected_gain is not None:
            return self._selected_gain
        summary = self.summary()
        if {entry["gain"] for entry in summary} != set(self.gains):
            raise SafetyError("online calibration did not observe every bounded gain")
        reference = max(entry["mean_throughput_bytes_per_second"] for entry in summary)
        eligible = [
            entry for entry in summary
            if entry["mean_throughput_bytes_per_second"] >= self.throughput_floor * reference
        ]
        if not eligible:
            raise SafetyError("online calibration has no throughput-eligible gain")
        selected = min(eligible, key=lambda entry: (entry["mean_memory_bytes"], entry["gain"]))
        self._selected_gain = float(selected["gain"])
        return self._selected_gain

    @property
    def selected_gain(self) -> float | None:
        return self._selected_gain

    @property
    def sample_counts(self) -> dict[float, int]:
        return {gain: len(samples) for gain, samples in self._samples.items()}


class LegacyDruidOnlineController(LegacyDruidTensorController):
    """Legacy HNC control with warmup-only, measured-memory gain calibration."""

    def __init__(self, bounds: MemoryBounds, protocol: ResearchProtocol, state_path: Path):
        super().__init__(bounds, protocol, state_path)
        self._calibrator = OnlineMemoryCalibrator(
            protocol.tensor_gain,
            protocol.online_calibration_dwell_windows,
        )
        self._warmup_windows = protocol.controller_warmup_windows
        self._steps = 0
        self._pending_gain: float | None = None
        self._freeze_summary: dict[str, Any] | None = None

    def _record_outcome(self, telemetry: ControllerTelemetry) -> None:
        if self._pending_gain is None or self._calibrator.selected_gain is not None:
            return
        memory = telemetry.process_private_bytes
        if memory is None:
            memory = telemetry.process_rss_bytes
        self._calibrator.record(
            self._pending_gain,
            memory,
            telemetry.throughput_bytes_per_second,
        )

    def decide(self, telemetry: ControllerTelemetry, previous: MemoryAction) -> MemoryAction:
        self._record_outcome(telemetry)
        adapting = self._steps < self._warmup_windows
        just_froze = False
        if adapting:
            self._gain = self._calibrator.gain_for_step(self._steps)
        else:
            if self._calibrator.selected_gain is None:
                self._gain = self._calibrator.freeze()
                self._freeze_summary = {
                    "selection_rule": "minimum mean memory at >=95% of best candidate throughput",
                    "throughput_floor": OnlineMemoryCalibrator.throughput_floor,
                    "candidates": self._calibrator.summary(),
                }
                just_froze = True
            self._gain = self._calibrator.gain_for_step(self._steps)
        action = super().decide(telemetry, previous)
        self._pending_gain = self._gain if adapting else None
        self._steps += 1
        entry = self._trace[-1]
        entry["research_variant"] = "hnc_legacy_druid_online"
        entry["online_calibration"] = {
            "phase": "adapting" if adapting else "frozen",
            "dwell_windows": self._calibrator.dwell_windows,
            "gain_candidates": list(self._calibrator.gains),
            "selected_gain": self._calibrator.selected_gain,
            "sample_counts": self._calibrator.sample_counts,
            "frozen_after_warmup_windows": self._warmup_windows,
        }
        if just_froze:
            entry["online_calibration"]["freeze_summary"] = self._freeze_summary
        return action

class HarmonicSwarmController:
    """Closed-loop memory control through the repository's HNC and swarm systems."""

    actions = ("grow", "hold", "shrink")
    action_vectors = {
        "shrink": [1.0, 1.0, 1.0, -1.0, 0.0, 1.0, 0.0, 0.0],
        "grow": [-1.0, -1.0, -1.0, 1.0, 0.0, -1.0, 1.0, 1.0],
        "hold": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    }

    def __init__(self, bounds: MemoryBounds, protocol: ResearchProtocol, state_path: Path):
        if state_path.exists():
            raise SafetyError("closed-loop swarm HNC state path must be new and isolated")
        os.environ["AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS"] = "1"
        os.environ["AUREON_AUDIT_MODE"] = "1"
        os.environ["AUREON_ACTIVATE_ON_IMPORT"] = "0"
        os.environ.pop("AUREON_HNC_BETA", None)
        from aureon.core import aureon_lambda_engine as engine_module
        from aureon.swarm import agent as agent_module
        from aureon.swarm import coherence as coherence_module
        from aureon.swarm import company as company_module

        self._engine = engine_module.LambdaEngine(state_path=state_path)
        self._reading_type = engine_module.SubsystemReading
        self._tau = int(engine_module.TAU)
        agents = [
            agent_module.SwarmAgent(
                "memory-observer",
                "observer",
                list(self.actions),
                alpha=protocol.swarm_agent_alpha,
                eta=protocol.swarm_agent_eta,
                dim=8,
            ),
            agent_module.SwarmAgent(
                "memory-controller",
                "controller",
                list(self.actions),
                alpha=protocol.swarm_agent_alpha,
                eta=protocol.swarm_agent_eta,
                dim=8,
            ),
        ]
        self._cluster = company_module.Cluster("memory-substrate", agents, window=8)
        self._bounds = bounds
        self._maximum_private_bytes = protocol.maximum_process_private_bytes
        self._available_guard_bytes = 2 * protocol.minimum_available_bytes
        self._ceiling = bounds.clamp(MemoryAction(2, 2, 32, 64 * 1024))
        self._last_throughput = 0.0
        self._trace: list[dict[str, Any]] = []
        root = Path(__file__).resolve().parents[2]
        paths = {
            "lambda_engine": Path(engine_module.__file__).resolve(),
            "swarm_agent": Path(agent_module.__file__).resolve(),
            "swarm_cluster": Path(company_module.__file__).resolve(),
            "cluster_coherence": Path(coherence_module.__file__).resolve(),
        }
        self._provenance = {
            "hnc_alpha": float(engine_module.ALPHA),
            "hnc_beta": float(engine_module.BETA),
            "hnc_g": float(engine_module.G),
            "hnc_tau_samples": self._tau,
            "swarm_agent_alpha": protocol.swarm_agent_alpha,
            "swarm_agent_eta": protocol.swarm_agent_eta,
            "source_sha256": {
                name: hashlib.sha256(path.read_bytes()).hexdigest()
                for name, path in paths.items()
            },
            "source_paths": {
                name: str(path.relative_to(root)) for name, path in paths.items()
            },
        }

    @staticmethod
    def _unit(value: float, name: str) -> float:
        value = float(value)
        if not math.isfinite(value):
            raise SafetyError(f"non-finite harmonic input: {name}")
        return min(1.0, max(0.0, value))

    def _limit(self, action: MemoryAction) -> MemoryAction:
        action = self._bounds.clamp(action)
        return self._bounds.clamp(MemoryAction(
            worker_count=min(action.worker_count, self._ceiling.worker_count),
            queue_capacity=min(action.queue_capacity, self._ceiling.queue_capacity),
            cache_entries=min(action.cache_entries, self._ceiling.cache_entries),
            chunk_size_bytes=min(action.chunk_size_bytes, self._ceiling.chunk_size_bytes),
        ))

    def _grow(self, action: MemoryAction) -> MemoryAction:
        return self._limit(MemoryAction(
            worker_count=action.worker_count + 1,
            queue_capacity=action.queue_capacity + 1,
            cache_entries=action.cache_entries + 2,
            chunk_size_bytes=action.chunk_size_bytes * 2,
        ))

    def decide(self, telemetry: ControllerTelemetry, previous: MemoryAction) -> MemoryAction:
        previous = self._limit(previous)
        pressure = self._unit(telemetry.pressure, "system_pressure")
        private = telemetry.process_private_bytes
        if private is None:
            private = telemetry.process_rss_bytes
        memory_ratio = self._unit(
            private / self._maximum_private_bytes,
            "process_memory",
        )
        payload_ratio = self._unit(
            previous.estimated_payload_bytes() / self._bounds.max_action_bytes,
            "action_payload",
        )
        current_throughput = float(telemetry.throughput_bytes_per_second)
        if not math.isfinite(current_throughput) or current_throughput < 0:
            raise SafetyError("non-finite or negative harmonic throughput input")
        if current_throughput > 0 and self._last_throughput > 0:
            throughput_health = self._unit(
                0.5 + 0.5 * math.tanh(math.log(current_throughput / self._last_throughput)),
                "throughput_health",
            )
        else:
            throughput_health = 0.5
        self._last_throughput = current_throughput
        cache_fill = self._unit(telemetry.cache_fill_ratio, "cache_fill")
        error_rate = self._unit(telemetry.error_rate, "error_rate")
        values = (
            pressure,
            memory_ratio,
            payload_ratio,
            throughput_health,
            cache_fill,
            error_rate,
        )
        names = (
            "system_pressure",
            "process_memory",
            "action_payload",
            "throughput_health",
            "cache_fill",
            "error_rate",
        )
        readings = [
            self._reading_type(name=name, value=value, confidence=1.0, state="measured")
            for name, value in zip(names, values, strict=True)
        ]
        state = self._engine.step(
            readings=readings,
            volatility=pressure,
            vault=None,
            auto_persist=False,
        )
        lambda_value = float(state.lambda_t)
        psi = float(state.consciousness_psi)
        echo_signal = float(state.echo_signal)
        if not all(math.isfinite(value) for value in (lambda_value, psi, echo_signal)):
            raise SafetyError("harmonic substrate returned a non-finite state")
        context = [2.0 * value - 1.0 for value in values]
        context.extend((math.tanh(lambda_value), 2.0 * psi - 1.0))
        echo = (
            [math.tanh(echo_signal)] * 8
            if state.step > self._tau
            else None
        )
        tick = self._cluster.step(context, self.action_vectors, echo)
        gamma = tick["gamma"]
        hard_override = (
            error_rate > 0
            or telemetry.system_available_bytes <= self._available_guard_bytes
            or memory_ratio >= 0.85
        )
        if hard_override:
            mode = "shrink"
            reason = "harmonic_swarm_safety_shrink"
        elif gamma is None:
            mode = "hold"
            reason = "harmonic_swarm_cold_hold"
        else:
            mode = sorted(
                tick["joint_mass"].items(),
                key=lambda item: (-item[1], item[0]),
            )[0][0]
            reason = f"harmonic_swarm_{mode}"
            if gamma < 0 and mode == "grow":
                mode = "hold"
                reason = "harmonic_swarm_incoherent_hold"
        if mode == "shrink":
            action = self._limit(_shrink(previous, self._bounds))
        elif mode == "grow":
            action = self._grow(previous)
        else:
            action = previous
        self._cluster.realize(self.action_vectors[mode])
        self._trace.append({
            "action": asdict(action),
            "reason": reason,
            "mode": mode,
            "hard_override": hard_override,
            "available_guard_bytes": self._available_guard_bytes,
            "research_variant": "hnc_closed_loop_swarm",
            "readings": dict(zip(names, values, strict=True)),
            "context": context,
            "echo_active": echo is not None,
            "hnc_state": {
                "step": state.step,
                "lambda_t": lambda_value,
                "substrate": state.substrate,
                "observer": state.observer,
                "echo": state.echo,
                "echo_signal": echo_signal,
                "coherence_gamma": state.coherence_gamma,
                "coherence_nonlinear": state.coherence_nonlinear,
                "coherence_phi": state.coherence_phi,
                "consciousness_psi": psi,
                "consciousness_level": state.consciousness_level,
                "effective_gain": state.effective_gain,
                "symbolic_life_score": state.symbolic_life_score,
            },
            "cluster_tick": tick,
            "agents": [agent.to_dict() for agent in self._cluster.agents],
            "provenance": self._provenance,
        })
        return action

    def trace(self) -> list[dict[str, Any]]:
        return list(self._trace)

class SparseNamespace:
    """A deterministic logical namespace; only requested units are materialized."""

    def __init__(self, logical_size_bytes: int, seed: int, unit_size_bytes: int = UNIT_BYTES):
        if unit_size_bytes < UNIT_BYTES or unit_size_bytes % UNIT_BYTES:
            raise ValueError("unit size must be a positive multiple of 4 KiB")
        if seed < 0:
            raise ValueError("namespace seed must be non-negative")
        if logical_size_bytes > MAX_LOGICAL_BYTES:
            raise ValueError("logical namespace is capped at 4 TiB")
        if logical_size_bytes <= 0 or logical_size_bytes % unit_size_bytes:
            raise ValueError("logical namespace must contain whole units")
        self.logical_size_bytes = logical_size_bytes
        self.seed = seed
        self.unit_size_bytes = unit_size_bytes
        self.unit_count = logical_size_bytes // unit_size_bytes

    def read_unit(self, index: int) -> bytes:
        if not 0 <= index < self.unit_count:
            raise IndexError("logical unit is outside the namespace")
        material = (
            b"aureon-memory-research-v1"
            + self.seed.to_bytes(8, "little", signed=False)
            + index.to_bytes(8, "little", signed=False)
        )
        return hashlib.shake_256(material).digest(self.unit_size_bytes)

    def access_schedule(self, read_bytes: int, seed: int) -> list[int]:
        if read_bytes <= 0 or read_bytes % self.unit_size_bytes:
            raise ValueError("read bytes must contain whole units")
        rng = random.Random(seed)
        hot_units = min(32, self.unit_count)
        schedule = []
        for _ in range(read_bytes // self.unit_size_bytes):
            if rng.random() < 0.7:
                schedule.append(rng.randrange(hot_units))
            else:
                schedule.append(rng.randrange(self.unit_count))
        return schedule


class BoundedBlockCache:
    def __init__(self, namespace: SparseNamespace):
        self._namespace = namespace
        self._entries: OrderedDict[int, bytes] = OrderedDict()
        self._limit = 0
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def set_limit(self, limit: int) -> None:
        with self._lock:
            self._limit = max(0, limit)
            while len(self._entries) > self._limit:
                self._entries.popitem(last=False)

    def get_or_generate(self, index: int) -> bytes:
        with self._lock:
            value = self._entries.get(index)
            if value is not None:
                self._entries.move_to_end(index)
                self.hits += 1
                return value
            self.misses += 1
        value = self._namespace.read_unit(index)
        with self._lock:
            if self._limit > 0:
                self._entries[index] = value
                self._entries.move_to_end(index)
                while len(self._entries) > self._limit:
                    self._entries.popitem(last=False)
        return value

    @property
    def fill_ratio(self) -> float:
        with self._lock:
            return len(self._entries) / self._limit if self._limit else 0.0

    def reset_stats(self) -> None:
        with self._lock:
            self.hits = 0
            self.misses = 0


@dataclass(frozen=True)
class ScheduledSegment:
    run_id: str
    arm: str
    block_index: int
    sequence_position: int
    workload_seed: int
    block_randomization_id: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> ScheduledSegment:
        return cls(**dict(value))


def generate_block_schedule(blocks: int, seed: int) -> list[ScheduledSegment]:
    if blocks < 1:
        raise ValueError("blocks must be at least one")
    rng = random.Random(seed)
    schedule: list[ScheduledSegment] = []
    for block in range(1, blocks + 1):
        order = list(ARMS)
        rng.shuffle(order)
        randomization_id = hashlib.sha256(
            f"{seed}:{block}:{','.join(order)}".encode()
        ).hexdigest()[:16]
        workload_seed = seed + block * 1009
        for position, arm in enumerate(order, start=1):
            schedule.append(
                ScheduledSegment(
                    run_id=f"block-{block:03d}-{arm}",
                    arm=arm,
                    block_index=block,
                    sequence_position=position,
                    workload_seed=workload_seed,
                    block_randomization_id=randomization_id,
                )
            )
    return schedule


@dataclass(frozen=True)
class TelemetrySample:
    elapsed_s: float
    rss_bytes: int
    private_bytes: int | None
    system_total_bytes: int
    system_available_bytes: int
    commit_charge_bytes: int | None
    hard_page_faults: int | None
    swap_used_bytes: int | None
    disk_free_bytes: int


def _commit_charge_bytes() -> int | None:
    if os.name != "nt":
        return None
    try:
        import ctypes

        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.c_ulong),
                ("memory_load", ctypes.c_ulong),
                ("total_phys", ctypes.c_ulonglong),
                ("avail_phys", ctypes.c_ulonglong),
                ("total_page_file", ctypes.c_ulonglong),
                ("avail_page_file", ctypes.c_ulonglong),
                ("total_virtual", ctypes.c_ulonglong),
                ("avail_virtual", ctypes.c_ulonglong),
                ("avail_extended_virtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatus()
        status.length = ctypes.sizeof(MemoryStatus)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return max(0, int(status.total_page_file - status.avail_page_file))
    except (AttributeError, OSError, ValueError):
        return None


class ProcessTreeTelemetry:
    def __init__(self, disk_path: Path, maximum_samples: int, interval_s: float):
        self._process = psutil.Process()
        self._disk_path = disk_path
        self._maximum_samples = maximum_samples
        self._interval_s = interval_s
        self._samples: list[TelemetrySample] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._started = 0.0
        self.cap_reached = False

    def sample(self) -> TelemetrySample:
        processes = [self._process]
        try:
            processes.extend(self._process.children(recursive=True))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        rss = 0
        private = 0
        private_available = False
        faults = 0
        faults_available = False
        for process in processes:
            try:
                # psutil exposes Windows private bytes and page faults through
                # memory_info(); memory_info_ex() is not available in all versions.
                info = process.memory_info()
                rss += max(0, int(info.rss))
                value = getattr(info, "private", None)
                if value is not None:
                    private += max(0, int(value))
                    private_available = True
                fault_value = getattr(info, "num_page_faults", None)
                if fault_value is not None:
                    faults += max(0, int(fault_value))
                    faults_available = True
            except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError):
                continue
        virtual = psutil.virtual_memory()
        try:
            swap_used: int | None = int(psutil.swap_memory().used)
        except (AttributeError, OSError):
            swap_used = None
        return TelemetrySample(
            elapsed_s=max(0.0, time.perf_counter() - self._started),
            rss_bytes=rss,
            private_bytes=private if private_available else None,
            system_total_bytes=int(virtual.total),
            system_available_bytes=int(virtual.available),
            commit_charge_bytes=_commit_charge_bytes(),
            hard_page_faults=faults if faults_available else None,
            swap_used_bytes=swap_used,
            disk_free_bytes=int(shutil.disk_usage(self._disk_path).free),
        )

    def _run(self) -> None:
        while not self._stop.is_set():
            if len(self._samples) >= self._maximum_samples:
                self.cap_reached = True
                return
            self._samples.append(self.sample())
            self._stop.wait(self._interval_s)

    def start(self) -> None:
        self._started = time.perf_counter()
        self._thread = threading.Thread(target=self._run, name="memory-research-telemetry", daemon=True)
        self._thread.start()

    def stop(self) -> list[TelemetrySample]:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=max(1.0, self._interval_s * 4))
        if not self._samples:
            self._samples.append(self.sample())
        return list(self._samples)


class ProcessTreeGuard:
    """Own and clean up only subprocesses explicitly started by the benchmark."""

    def __init__(self):
        self._roots: list[subprocess.Popen[Any]] = []

    def popen(self, *args: Any, **kwargs: Any) -> subprocess.Popen[Any]:
        process = subprocess.Popen(*args, **kwargs)
        self._roots.append(process)
        return process

    def cleanup(self) -> None:
        for root in reversed(self._roots):
            if root.poll() is not None:
                continue
            try:
                process = psutil.Process(root.pid)
                children = process.children(recursive=True)
                for child in reversed(children):
                    try:
                        child.terminate()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                process.terminate()
                _, alive = psutil.wait_procs([process, *children], timeout=2.0)
                for item in alive:
                    try:
                        item.kill()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

    def __enter__(self) -> ProcessTreeGuard:
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.cleanup()


class RuntimeSession(Protocol):
    def start(self) -> None: ...
    def stop(self) -> None: ...
    def metadata(self) -> dict[str, Any]: ...


class WindowsBLEPublisher:
    """Exploratory WinRT publisher; cadence requires an independent observer."""

    def __init__(self, guard: ProcessTreeGuard, payload: bytes = b"AUREON01"):
        self._guard = guard
        self._payload = payload[:16]
        self._process: subprocess.Popen[Any] | None = None
        self._metadata: dict[str, Any] = {
            "backend": "windows_winrt_publisher",
            "payload_sha256": hashlib.sha256(self._payload).hexdigest(),
            "payload_encoding": "manufacturer_data_bytes",
            "company_id": "0xFFFE",
            "publisher_status": "not_started",
            "measured_advertisement_rate_hz": None,
            "cadence_status": "unavailable_requires_independent_observer",
        }

    def start(self) -> None:
        if os.name != "nt":
            raise SafetyError("the Windows BLE publisher is unavailable on this platform")
        powershell = shutil.which("powershell.exe") or shutil.which("powershell")
        if powershell is None:
            raise SafetyError("PowerShell is required for the isolated WinRT BLE publisher")
        payload = ",".join(str(value) for value in self._payload)
        script = (
            "$ErrorActionPreference='Stop'; "
            "$w=[Windows.Storage.Streams.DataWriter,Windows.Storage.Streams,ContentType=WindowsRuntime]::new(); "
            f"$w.WriteBytes([byte[]]({payload})); "
            "$m=[Windows.Devices.Bluetooth.Advertisement.BluetoothLEManufacturerData,"
            "Windows.Devices.Bluetooth,ContentType=WindowsRuntime]::new(); "
            "$m.CompanyId=0xFFFE; "
            "$name=[Text.Encoding]::UTF8.GetString([byte[]](68,97,116,97)); "
            "[Windows.Devices.Bluetooth.Advertisement.BluetoothLEManufacturerData]"
            ".GetProperty($name).SetValue($m,$w.DetachBuffer()); "
            "$p=[Windows.Devices.Bluetooth.Advertisement.BluetoothLEAdvertisementPublisher,"
            "Windows.Devices.Bluetooth,ContentType=WindowsRuntime]::new(); "
            "$list=[System.Collections.Generic.ICollection`1"
            "[Windows.Devices.Bluetooth.Advertisement.BluetoothLEManufacturerData]]; "
            "$add=[Text.Encoding]::UTF8.GetString([byte[]](65,100,100)); "
            "$list.GetMethod($add).Invoke($p.Advertisement.ManufacturerData,@($m)); "
            "$p.Start(); "
            "$started=[Windows.Devices.Bluetooth.Advertisement.BluetoothLEAdvertisementPublisherStatus]::Started; "
            "for($i=0; $i -lt 40 -and $p.Status -ne $started; $i++){Start-Sleep -Milliseconds 250}; "
            "if($p.Status -ne $started){[Console]::Error.WriteLine($p.Status); exit 4}; "
            "[Console]::WriteLine('READY'); [Console]::Out.Flush(); "
            "while ($true) { Start-Sleep -Seconds 1 }"
        )
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self._process = self._guard.popen(
            [powershell, "-NoProfile", "-NonInteractive", "-Command", script],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            creationflags=creationflags,
        )
        lines: queue.Queue[str] = queue.Queue()

        def read_ready() -> None:
            try:
                lines.put(self._process.stdout.readline())
            except (OSError, ValueError):
                lines.put("")

        reader = threading.Thread(target=read_ready, daemon=True)
        reader.start()
        try:
            ready = lines.get(timeout=15.0).strip()
        except queue.Empty as exc:
            raise SafetyError(self._startup_error("BLE publisher did not become ready within fifteen seconds")) from exc
        if ready != "READY":
            raise SafetyError(self._startup_error("BLE publisher failed before confirming startup"))
        if self._process.poll() is not None:
            raise SafetyError(self._startup_error("BLE publisher exited during startup"))
        self._metadata["publisher_status"] = "started"
        self._metadata["publisher_pid"] = self._process.pid

    def _startup_error(self, fallback: str) -> str:
        if self._process is None:
            return fallback
        if self._process.poll() is None:
            self._guard.cleanup()
        try:
            _, stderr = self._process.communicate(timeout=2)
        except (OSError, subprocess.TimeoutExpired, ValueError):
            stderr = ""
        detail = " ".join((stderr or "").strip().splitlines())
        self._metadata["startup_error"] = detail[-500:]
        return f"{fallback}: {detail[-300:]}" if detail else fallback

    def stop(self) -> None:
        self._guard.cleanup()
        if self._process is not None and self._process.poll() is None:
            self._process.terminate()
        if self._metadata["publisher_status"] == "started":
            self._metadata["publisher_status"] = "stopped"

    def metadata(self) -> dict[str, Any]:
        return dict(self._metadata)


def _percentile(values: Sequence[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return float(ordered[lower])
    weight = position - lower
    return float(ordered[lower] * (1.0 - weight) + ordered[upper] * weight)


def _controller_telemetry(sample: TelemetrySample, throughput: float, cache_fill: float) -> ControllerTelemetry:
    return ControllerTelemetry(
        system_total_bytes=sample.system_total_bytes,
        system_available_bytes=sample.system_available_bytes,
        process_rss_bytes=sample.rss_bytes,
        process_private_bytes=sample.private_bytes,
        throughput_bytes_per_second=throughput,
        cache_fill_ratio=cache_fill,
    )


def _check_sample_safety(sample: TelemetrySample, protocol: ResearchProtocol) -> None:
    if sample.system_available_bytes < protocol.minimum_available_bytes:
        raise SafetyError("system available RAM crossed the abort floor")
    private = sample.private_bytes if sample.private_bytes is not None else sample.rss_bytes
    if private > protocol.maximum_process_private_bytes:
        raise SafetyError("benchmark process-tree private bytes crossed the abort ceiling")
    if sample.disk_free_bytes < protocol.minimum_disk_free_bytes:
        raise SafetyError("disk free space crossed the abort floor")


def _execute_window(
    units: Sequence[int],
    action: MemoryAction,
    cache: BoundedBlockCache,
    unit_size: int,
    digest: Any,
    deadline: float,
) -> list[float]:
    units_per_chunk = max(1, action.chunk_size_bytes // unit_size)
    groups = [units[index : index + units_per_chunk] for index in range(0, len(units), units_per_chunk)]
    latencies: list[float] = []
    cache.set_limit(action.cache_entries)

    def read_group(group: Sequence[int]) -> bytes:
        return b"".join(cache.get_or_generate(index) for index in group)

    with ThreadPoolExecutor(max_workers=action.worker_count) as executor:
        pending: deque[tuple[Future[bytes], float]] = deque()
        next_group = 0
        pending_limit = action.worker_count + action.queue_capacity
        while next_group < len(groups) and len(pending) < pending_limit:
            pending.append((executor.submit(read_group, groups[next_group]), time.perf_counter()))
            next_group += 1
        while pending:
            remaining = deadline - time.perf_counter()
            if remaining <= 0:
                raise TimeoutError("benchmark window exceeded the run deadline")
            future, submitted = pending.popleft()
            data = future.result(timeout=remaining)
            digest.update(data)
            latencies.append(time.perf_counter() - submitted)
            if next_group < len(groups):
                pending.append((executor.submit(read_group, groups[next_group]), time.perf_counter()))
                next_group += 1
    return latencies


@dataclass
class SegmentResult:
    run_id: str
    arm: str
    block_index: int
    sequence_position: int
    workload_seed: int
    block_randomization_id: str
    cache_state: str
    logical_size_bytes: int
    requested_read_bytes: int
    completed_read_bytes: int
    generated_bytes: int
    cache_hits: int
    cache_misses: int
    output_sha256: str
    duration_s: float
    throughput_bytes_per_second: float
    latency_p50_s: float
    latency_p95_s: float
    latency_p99_s: float
    peak_rss_bytes: int
    mean_rss_bytes: float
    peak_private_bytes: int | None
    mean_private_bytes: float | None
    minimum_system_available_bytes: int
    peak_commit_charge_bytes: int | None
    hard_page_fault_delta: int | None
    disk_free_start_bytes: int
    disk_free_end_bytes: int
    telemetry_samples: int
    telemetry_cap_reached: bool
    controller_cpu_s: float
    controller_trace: list[dict[str, Any]]
    errors: list[str]
    quality_valid: bool
    quality_errors: list[str]
    workload_context: dict[str, Any] = field(default_factory=dict)
    controller_warmup_windows: int = 0
    controller_warmup_requested_bytes: int = 0
    controller_warmup_completed_bytes: int = 0
    controller_warmup_output_sha256: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> SegmentResult:
        return cls(**dict(value))


def execute_segment(
    protocol: ResearchProtocol,
    segment: ScheduledSegment,
    bounds: MemoryBounds,
    controller: Controller,
    *,
    disk_path: Path,
    runtime_session: RuntimeSession | None = None,
    radio_condition: str = "not_applicable",
) -> SegmentResult:
    namespace = SparseNamespace(protocol.logical_size_bytes, segment.workload_seed, protocol.unit_size_bytes)
    schedule = namespace.access_schedule(protocol.read_bytes, segment.workload_seed ^ 0x5EED)
    cache = BoundedBlockCache(namespace)
    initial_action = bounds.clamp(MemoryAction())
    cache.set_limit(initial_action.cache_entries)
    if protocol.warmup_units:
        warmup = namespace.access_schedule(
            protocol.warmup_units * protocol.unit_size_bytes,
            segment.workload_seed ^ 0xBEEF,
        )
        for index in warmup:
            cache.get_or_generate(index)
        cache.reset_stats()
    cache_state = "warm" if protocol.warmup_units or protocol.controller_warmup_windows else "cold"
    sampler = ProcessTreeTelemetry(disk_path, protocol.maximum_samples, protocol.sample_interval_s)
    digest = hashlib.sha256()
    warmup_digest = hashlib.sha256() if protocol.controller_warmup_windows else None
    latencies: list[float] = []
    errors: list[str] = []
    completed_units = 0
    warmup_completed_units = 0
    controller_cpu = 0.0
    warmup_cpu = 0.0
    warmup_duration = 0.0
    previous_action = initial_action
    previous_throughput = 0.0
    started = time.perf_counter()
    deadline = started + protocol.timeout_s
    disk_start = int(shutil.disk_usage(disk_path).free)
    session_started = False
    sampler_started = False

    def run_schedule(
        selected_schedule: Sequence[int],
        windows: int,
        selected_digest: Any,
        selected_latencies: list[float],
        selected_deadline: float,
        action_before: MemoryAction,
        throughput_before: float,
    ) -> tuple[int, MemoryAction, float, float]:
        completed = 0
        decision_cpu = 0.0
        base, extra = divmod(len(selected_schedule), windows)
        cursor = 0
        for window in range(windows):
            count = base + (1 if window < extra else 0)
            units = selected_schedule[cursor : cursor + count]
            cursor += count
            if not units:
                continue
            if time.perf_counter() >= selected_deadline:
                raise TimeoutError("benchmark exceeded the phase deadline")
            current = sampler.sample()
            _check_sample_safety(current, protocol)
            telemetry = _controller_telemetry(current, throughput_before, cache.fill_ratio)
            decision_started = time.perf_counter()
            action = bounds.clamp(controller.decide(telemetry, action_before))
            decision_cpu += time.perf_counter() - decision_started
            window_started = time.perf_counter()
            selected_latencies.extend(
                _execute_window(
                    units,
                    action,
                    cache,
                    protocol.unit_size_bytes,
                    selected_digest,
                    selected_deadline,
                )
            )
            window_duration = max(1e-9, time.perf_counter() - window_started)
            completed += len(units)
            throughput_before = len(units) * protocol.unit_size_bytes / window_duration
            action_before = action
        return completed, action_before, throughput_before, decision_cpu

    try:
        _check_sample_safety(sampler.sample(), protocol)
        if runtime_session is not None:
            runtime_session.start()
            session_started = True
        if protocol.controller_warmup_windows:
            warmup_schedule = namespace.access_schedule(
                protocol.controller_warmup_read_bytes,
                segment.workload_seed ^ 0xC0DE,
            )
            warmup_started = time.perf_counter()
            (
                warmup_completed_units,
                previous_action,
                previous_throughput,
                warmup_cpu,
            ) = run_schedule(
                warmup_schedule,
                protocol.controller_warmup_windows,
                warmup_digest,
                [],
                deadline,
                previous_action,
                previous_throughput,
            )
            warmup_duration = max(1e-9, time.perf_counter() - warmup_started)
            warmup_bytes = warmup_completed_units * protocol.unit_size_bytes
            if warmup_bytes != protocol.controller_warmup_read_bytes:
                raise SafetyError("controller warmup did not complete its requested reads")
            cache.reset_stats()
            # Steady-state measurement excludes warmup time and telemetry but
            # deliberately retains controller, cache, and allocator state.
            started = time.perf_counter()
            deadline = started + protocol.timeout_s
        sampler.start()
        sampler_started = True
        completed_units, previous_action, previous_throughput, controller_cpu = run_schedule(
            schedule,
            protocol.windows,
            digest,
            latencies,
            deadline,
            previous_action,
            previous_throughput,
        )
    except Exception as exc:
        # A failed optional model or radio backend is an invalid measurement,
        # not permission to bypass cleanup or abort the whole experiment.
        errors.append(f"{type(exc).__name__}: {exc}")
    finally:
        samples = sampler.stop() if sampler_started else [sampler.sample()]
        if session_started and runtime_session is not None:
            try:
                runtime_session.stop()
            except Exception as exc:
                errors.append(f"runtime cleanup {type(exc).__name__}: {exc}")
    duration = max(1e-9, time.perf_counter() - started)
    completed_bytes = completed_units * protocol.unit_size_bytes
    warmup_completed_bytes = warmup_completed_units * protocol.unit_size_bytes
    warmup_output = warmup_digest.hexdigest() if warmup_digest is not None else None
    rss_values = [sample.rss_bytes for sample in samples]
    private_values = [sample.private_bytes for sample in samples if sample.private_bytes is not None]
    commits = [sample.commit_charge_bytes for sample in samples if sample.commit_charge_bytes is not None]
    faults = [sample.hard_page_faults for sample in samples if sample.hard_page_faults is not None]
    quality_errors = list(errors)
    if completed_bytes != protocol.read_bytes:
        quality_errors.append("workload did not complete the requested reads")
    if warmup_completed_bytes != protocol.controller_warmup_read_bytes:
        quality_errors.append("controller warmup did not complete the requested reads")
    if sampler.cap_reached:
        quality_errors.append("telemetry sample cap reached")
    if len(samples) < 2:
        quality_errors.append("insufficient telemetry samples")
    if radio_condition == "active":
        context = runtime_session.metadata() if runtime_session is not None else {}
        if context.get("publisher_status") not in {"started", "stopped"}:
            quality_errors.append("live BLE publisher startup was not confirmed")
        if context.get("measured_advertisement_rate_hz") is None:
            quality_errors.append("measured advertisement cadence is unavailable")
    context = runtime_session.metadata() if runtime_session is not None else {}
    context["radio_condition"] = radio_condition
    context["controller_warmup"] = {
        "windows": protocol.controller_warmup_windows,
        "duration_s": warmup_duration,
        "controller_cpu_s": warmup_cpu,
        "requested_read_bytes": protocol.controller_warmup_read_bytes,
        "completed_read_bytes": warmup_completed_bytes,
        "output_sha256": warmup_output,
    }
    return SegmentResult(
        run_id=segment.run_id,
        arm=segment.arm,
        block_index=segment.block_index,
        sequence_position=segment.sequence_position,
        workload_seed=segment.workload_seed,
        block_randomization_id=segment.block_randomization_id,
        cache_state=cache_state,
        logical_size_bytes=protocol.logical_size_bytes,
        requested_read_bytes=protocol.read_bytes,
        completed_read_bytes=completed_bytes,
        generated_bytes=cache.misses * protocol.unit_size_bytes,
        cache_hits=cache.hits,
        cache_misses=cache.misses,
        output_sha256=digest.hexdigest(),
        duration_s=duration,
        throughput_bytes_per_second=completed_bytes / duration,
        latency_p50_s=_percentile(latencies, 0.50),
        latency_p95_s=_percentile(latencies, 0.95),
        latency_p99_s=_percentile(latencies, 0.99),
        peak_rss_bytes=max(rss_values, default=0),
        mean_rss_bytes=statistics.fmean(rss_values) if rss_values else 0.0,
        peak_private_bytes=max(private_values) if private_values else None,
        mean_private_bytes=statistics.fmean(private_values) if private_values else None,
        minimum_system_available_bytes=min(
            (sample.system_available_bytes for sample in samples),
            default=0,
        ),
        peak_commit_charge_bytes=max(commits) if commits else None,
        hard_page_fault_delta=(faults[-1] - faults[0]) if len(faults) >= 2 else None,
        disk_free_start_bytes=disk_start,
        disk_free_end_bytes=int(shutil.disk_usage(disk_path).free),
        telemetry_samples=len(samples),
        telemetry_cap_reached=sampler.cap_reached,
        controller_cpu_s=controller_cpu,
        controller_trace=controller.trace(),
        errors=errors,
        quality_valid=not quality_errors,
        quality_errors=quality_errors,
        workload_context=context,
        controller_warmup_windows=protocol.controller_warmup_windows,
        controller_warmup_requested_bytes=protocol.controller_warmup_read_bytes,
        controller_warmup_completed_bytes=warmup_completed_bytes,
        controller_warmup_output_sha256=warmup_output,
    )


def make_controller(
    arm: str,
    bounds: MemoryBounds,
    state_path: Path,
    protocol: ResearchProtocol | None = None,
) -> Controller:
    if arm == ControllerArm.FIXED:
        return FixedController(bounds)
    if arm == ControllerArm.REACTIVE:
        return ReactiveController(bounds)
    if arm == ControllerArm.RESEARCH:
        if protocol is not None and protocol.research_variant == "hnc_phi2_tensor":
            return Phi2TensorController(bounds, protocol)
        if protocol is not None and protocol.research_variant == "hnc_closed_loop_swarm":
            return HarmonicSwarmController(bounds, protocol, state_path)
        if protocol is not None and protocol.research_variant == "hnc_legacy_druid_online":
            return LegacyDruidOnlineController(bounds, protocol, state_path)
        if protocol is not None and protocol.research_variant == "hnc_legacy_druid":
            return LegacyDruidTensorController(bounds, protocol, state_path)
        return ResearchController(bounds, state_path)
    raise ValueError(f"unknown controller arm: {arm}")


def collect_preflight(
    protocol: ResearchProtocol,
    disk_path: Path,
    *,
    include_firmware: bool = True,
) -> dict[str, Any]:
    virtual = psutil.virtual_memory()
    disk = shutil.disk_usage(disk_path)
    battery = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    current_pid = os.getpid()
    aureon_processes = []
    markers = ("aureon-local-organism", "aureon-master", "aureon_health_monitor.py")
    for process in psutil.process_iter(("pid", "name", "cmdline")):
        try:
            if process.pid == current_pid:
                continue
            command = " ".join(process.info.get("cmdline") or []).lower()
            if any(marker in command for marker in markers):
                aureon_processes.append({"pid": process.pid, "name": process.info.get("name")})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    firmware: dict[str, Any] = {"attempted": include_firmware, "available": False}
    if include_firmware and os.name == "nt":
        powershell = shutil.which("powershell.exe") or shutil.which("powershell")
        if powershell:
            command = (
                "Get-CimInstance Win32_PhysicalMemory | "
                "Select-Object Capacity,Speed,Manufacturer,PartNumber | "
                "ConvertTo-Json -Compress"
            )
            try:
                completed = subprocess.run(
                    [powershell, "-NoProfile", "-NonInteractive", "-Command", command],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                if completed.returncode == 0 and completed.stdout.strip():
                    firmware = {
                        "attempted": True,
                        "available": True,
                        "modules": json.loads(completed.stdout),
                    }
                else:
                    firmware["error"] = "firmware inventory command failed"
            except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
                firmware["error"] = type(exc).__name__
        else:
            firmware["error"] = "PowerShell unavailable"
    reasons = []
    if virtual.available < protocol.minimum_available_bytes:
        reasons.append("available RAM is below the run floor")
    if disk.free < protocol.minimum_disk_free_bytes:
        reasons.append("disk free space is below the run floor")
    if aureon_processes:
        reasons.append("an Aureon launcher or health monitor is running")
    if protocol.mode == "live-ble" and battery is not None and not battery.power_plugged:
        reasons.append("live BLE RAM runs require AC power")
    return {
        "safe": not reasons,
        "reasons": reasons,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "cpu_count": psutil.cpu_count(),
        "ram_total_bytes": int(virtual.total),
        "ram_available_bytes": int(virtual.available),
        "ram_percent": float(virtual.percent),
        "commit_charge_bytes": _commit_charge_bytes(),
        "swap": dict(psutil.swap_memory()._asdict()),
        "disk_total_bytes": int(disk.total),
        "disk_free_bytes": int(disk.free),
        "ac_online": bool(battery.power_plugged) if battery is not None else None,
        "aureon_processes": aureon_processes,
        "firmware_memory": firmware,
        "physical_ram_changed": False,
        "bios_or_pagefile_changed": False,
    }


def _mean_ci95(values: Sequence[float]) -> dict[str, Any]:
    if not values:
        return {"n": 0, "mean": None, "ci95": None}
    mean = statistics.fmean(values)
    if len(values) < 2:
        return {"n": 1, "mean": mean, "ci95": [mean, mean], "method": "single_observation"}
    # Import only during post-run analysis. Worker memory measurements must not
    # pay the SciPy import cost or include its allocations.
    from scipy.stats import t

    degrees_of_freedom = len(values) - 1
    standard_error = statistics.stdev(values) / math.sqrt(len(values))
    margin = float(t.ppf(0.975, degrees_of_freedom)) * standard_error
    return {
        "n": len(values),
        "mean": mean,
        "ci95": [mean - margin, mean + margin],
        "method": "student_t_exploratory" if len(values) < 30 else "student_t",
        "degrees_of_freedom": degrees_of_freedom,
    }


def analyse_segments(results: Sequence[SegmentResult], protocol: ResearchProtocol) -> dict[str, Any]:
    by_block: dict[int, dict[str, SegmentResult]] = {}
    for result in results:
        by_block.setdefault(result.block_index, {})[result.arm] = result
    valid_blocks = []
    correctness_errors = []
    for block, arms in sorted(by_block.items()):
        if set(arms) != set(ARMS):
            correctness_errors.append(f"block {block} is incomplete")
            continue
        digests = {arms[arm].output_sha256 for arm in ARMS}
        reads = {arms[arm].completed_read_bytes for arm in ARMS}
        logical_sizes = {arms[arm].logical_size_bytes for arm in ARMS}
        workload_seeds = {arms[arm].workload_seed for arm in ARMS}
        requested_reads = {arms[arm].requested_read_bytes for arm in ARMS}
        warmup_digests = {arms[arm].controller_warmup_output_sha256 for arm in ARMS}
        warmup_reads = {arms[arm].controller_warmup_completed_bytes for arm in ARMS}
        warmup_requested = {arms[arm].controller_warmup_requested_bytes for arm in ARMS}
        warmup_windows = {arms[arm].controller_warmup_windows for arm in ARMS}
        if (
            len(digests) != 1
            or len(reads) != 1
            or len(logical_sizes) != 1
            or len(workload_seeds) != 1
            or len(requested_reads) != 1
            or len(warmup_digests) != 1
            or len(warmup_reads) != 1
            or len(warmup_requested) != 1
            or len(warmup_windows) != 1
        ):
            correctness_errors.append(f"block {block} has divergent work or output")
            continue
        if any(not arms[arm].quality_valid for arm in ARMS):
            continue
        valid_blocks.append((block, arms))

    def effect(metric: str) -> dict[str, Any]:
        pairs = [(arms["research"], arms["reactive"]) for _, arms in valid_blocks]
        deltas = [float(getattr(candidate, metric)) - float(getattr(control, metric)) for candidate, control in pairs]
        summary = _mean_ci95(deltas)
        summary["candidate_mean"] = (
            statistics.fmean(float(getattr(candidate, metric)) for candidate, _ in pairs)
            if pairs else None
        )
        summary["control_mean"] = (
            statistics.fmean(float(getattr(control, metric)) for _, control in pairs)
            if pairs else None
        )
        summary["metric"] = metric
        return summary

    def binary_envelope_effect(metric: str, selector: str) -> dict[str, Any]:
        pairs = []
        for _, arms in valid_blocks:
            controls = [float(getattr(arms[arm], metric)) for arm in ("fixed", "reactive")]
            control = min(controls) if selector == "minimum" else max(controls)
            pairs.append((float(getattr(arms["research"], metric)), control))
        deltas = [candidate - control for candidate, control in pairs]
        summary = _mean_ci95(deltas)
        summary["candidate_mean"] = (
            statistics.fmean(candidate for candidate, _ in pairs) if pairs else None
        )
        summary["control_mean"] = (
            statistics.fmean(control for _, control in pairs) if pairs else None
        )
        summary["metric"] = metric
        summary["control_selection"] = f"{selector}_of_fixed_and_reactive_within_each_block"
        return summary

    private_available = bool(results) and all(
        result.peak_private_bytes is not None for result in results
    )
    memory_metric = "peak_private_bytes" if private_available else "peak_rss_bytes"
    memory = effect(memory_metric) if valid_blocks else {
        "n": 0, "mean": None, "ci95": None, "metric": memory_metric
    }
    memory["source"] = "private_bytes" if private_available else "rss_fallback"
    throughput = effect("throughput_bytes_per_second")
    latency = effect("latency_p95_s")
    binary_memory = binary_envelope_effect(memory_metric, "minimum")
    binary_throughput = binary_envelope_effect("throughput_bytes_per_second", "maximum")
    binary_memory["source"] = memory["source"]
    binary_memory_pass = bool(
        binary_memory.get("ci95") is not None
        and binary_memory["ci95"][1] < 0
        and binary_memory["control_mean"] > 0
        and -binary_memory["mean"] / binary_memory["control_mean"]
        >= protocol.minimum_memory_improvement_fraction
    )
    binary_throughput_pass = bool(
        binary_throughput.get("ci95") is not None
        and binary_throughput["control_mean"] > 0
        and binary_throughput["ci95"][0]
        >= -binary_throughput["control_mean"] * protocol.throughput_noninferiority_fraction
    )
    decision = "inconclusive"
    reasons = ["pilot results cannot open the integration gate"] if protocol.profile == "pilot" else []
    if correctness_errors:
        decision = "invalid"
        reasons.extend(correctness_errors)
    elif results and not valid_blocks and any(not result.quality_valid for result in results):
        decision = "invalid"
        reasons.append("no complete valid blocks remain after quality gates")
    elif len(valid_blocks) < protocol.minimum_complete_blocks:
        reasons.append("insufficient complete valid blocks")
    elif memory.get("ci95") is None:
        reasons.append("memory telemetry is unavailable")
    else:
        memory_improved = memory["ci95"][1] < 0
        memory_control_mean = memory["control_mean"]
        practical_memory_gain = (
            memory_control_mean is not None
            and memory_control_mean > 0
            and -memory["mean"] / memory_control_mean >= protocol.minimum_memory_improvement_fraction
        )
        control_mean = throughput["control_mean"]
        allowed_loss = abs(control_mean) * protocol.throughput_noninferiority_fraction
        throughput_preserved = throughput["ci95"][0] >= -allowed_loss
        if memory_improved and practical_memory_gain and throughput_preserved:
            decision = "improvement_observed"
            reasons.append("paired memory, practical-effect, and throughput gates passed")
        else:
            decision = "no_demonstrated_benefit"
            reasons.append("paired memory, practical-effect, or throughput gate did not pass")
    return {
        "decision": decision,
        "complete_valid_blocks": len(valid_blocks),
        "required_blocks": protocol.minimum_complete_blocks,
        "primary_comparison": "research_minus_reactive",
        "memory": memory,
        "memory_metric": memory_metric,
        "throughput_bytes_per_second": throughput,
        "latency_p95_s": latency,
        "binary_envelope": {
            "memory": binary_memory,
            "throughput_bytes_per_second": binary_throughput,
            "memory_gate_passed": binary_memory_pass,
            "throughput_gate_passed": binary_throughput_pass,
        },
        "substrate_goal_passed": (
            decision == "improvement_observed" and binary_memory_pass and binary_throughput_pass
        ),
        "correctness_errors": correctness_errors,
        "reasons": reasons,
        "integration_gate": "HOLD",
        "integration_review_eligible": decision == "improvement_observed",
        "physical_capacity_claim_allowed": False,
    }


def run_experiment(
    protocol: ResearchProtocol,
    *,
    disk_path: Path,
    results: Sequence[SegmentResult] | None = None,
) -> dict[str, Any]:
    preflight = collect_preflight(protocol, disk_path)
    if not preflight["safe"]:
        raise SafetyError("; ".join(preflight["reasons"]))
    import tempfile

    collected = list(results or [])
    bounds = MemoryBounds()
    with tempfile.TemporaryDirectory(prefix="aureon-memory-research-") as temporary:
        for segment in generate_block_schedule(protocol.blocks, protocol.seed)[len(collected) :]:
            controller = make_controller(
                segment.arm, bounds, Path(temporary) / f"{segment.run_id}.json", protocol
            )
            collected.append(execute_segment(protocol, segment, bounds, controller, disk_path=disk_path))
    labels = ["measured_local", "exploratory" if protocol.profile == "pilot" else "controlled_single_host"]
    if protocol.mode == "deterministic":
        labels.insert(0, "synthetic")
    return {
        "schema_version": SCHEMA_VERSION,
        "protocol": protocol.to_dict(),
        "evidence_labels": labels,
        "claim_boundary": (
            "The namespace is sparse and synthetic. Measured local memory telemetry does not show "
            "that physical RAM increased or that a 4 TiB store was materialized."
        ),
        "integration_gate": "HOLD",
        "preflight": preflight,
        "runs": [result.to_dict() for result in collected],
        "analysis": analyse_segments(collected, protocol),
    }
