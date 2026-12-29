"""Source Law of Balance (SLB) Compliance & Ten Temporal Laws (Phi-1 to Phi-10).

Ported from `sources/NEXUS-LIVE-FEED-/slb/compliance.py` into Aureon-OS's governance
layer with zero behavioral drift, adding the Ten Temporal Laws validator and a
tighten-only Coherence Gate bridge.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Deque, List, Sequence


@dataclass(frozen=True)
class BalanceWeights:
    """Weights applied to the Balance functional (Planet >= People >= Progress >= Profit)."""

    planet: float = 1.0
    people: float = 0.8
    progress: float = 0.6
    profit: float = 0.0
    dissonance: float = 0.7
    coherence: float = 0.5

    def __post_init__(self) -> None:
        if min(self.planet, self.people, self.progress, self.profit, self.dissonance, self.coherence) < 0:
            raise ValueError("weights must be non-negative")
        if not (self.planet >= self.people >= self.progress):
            raise ValueError("weights must satisfy planet >= people >= progress")
        if not (self.progress >= self.profit):
            raise ValueError("progress weight must be >= profit weight")


@dataclass(frozen=True)
class BalanceMeasurement:
    """Normalized benefits and signals used to evaluate the Balance functional."""

    planet: float
    people: float
    progress: float
    profit: float
    coherence: float
    dissonance: float

    def clamped(self) -> "BalanceMeasurement":
        return BalanceMeasurement(
            *(
                max(0.0, min(1.0, value))
                for value in (
                    self.planet,
                    self.people,
                    self.progress,
                    self.profit,
                    self.coherence,
                    self.dissonance,
                )
            )
        )


def compute_balance(measurement: BalanceMeasurement, weights: BalanceWeights) -> float:
    """Compute B(t) = sum w_i (1 - V_i)^2 + w_D D^2 - w_Lambda Lambda."""
    normalized = measurement.clamped()
    return (
        weights.planet * (1.0 - normalized.planet) ** 2
        + weights.people * (1.0 - normalized.people) ** 2
        + weights.progress * (1.0 - normalized.progress) ** 2
        + weights.profit * (1.0 - normalized.profit) ** 2
        + weights.dissonance * (normalized.dissonance ** 2)
        - weights.coherence * normalized.coherence
    )


@dataclass(frozen=True)
class BalanceSnapshot:
    timestamp: float
    measurement: BalanceMeasurement
    balance: float


@dataclass
class BalanceStatus:
    snapshot: BalanceSnapshot
    is_safe: bool
    average_derivative: float
    violations: List[str] = field(default_factory=list)

    @property
    def requires_halt(self) -> bool:
        return bool(self.violations)


class BalanceController:
    """Streaming Lyapunov-style Balance guard enforcing B(t) <= B_safe and dB/dt <= 0."""

    def __init__(
        self,
        *,
        weights: BalanceWeights | None = None,
        safe_threshold: float = 3.0,
        trend_window_seconds: float = 24 * 3600.0,
        supply_window_seconds: float = 30 * 24 * 3600.0,
        planet_floor: float = 0.2,
        coherence_spike: float = 0.05,
        epsilon: float = 1e-3,
    ) -> None:
        self.weights = weights or BalanceWeights()
        self.safe_threshold = safe_threshold
        self.trend_window_seconds = trend_window_seconds
        self.supply_window_seconds = max(supply_window_seconds, trend_window_seconds)
        self.planet_floor = planet_floor
        self.coherence_spike = coherence_spike
        self.epsilon = epsilon
        self._history: Deque[BalanceSnapshot] = deque()

    def register(self, measurement: BalanceMeasurement, *, timestamp: float) -> BalanceStatus:
        balance_value = compute_balance(measurement, self.weights)
        snapshot = BalanceSnapshot(timestamp=timestamp, measurement=measurement, balance=balance_value)
        self._history.append(snapshot)

        lower_bound = timestamp - self.supply_window_seconds
        while self._history and self._history[0].timestamp < lower_bound:
            self._history.popleft()

        violations: List[str] = []
        average_derivative = self._average_derivative(self.trend_window_seconds)

        if balance_value > self.safe_threshold:
            violations.append("balance above safe threshold")
        if average_derivative is not None and average_derivative > self.epsilon:
            violations.append("balance trending upward (avg_dB_dt > 0)")
        if measurement.planet < self.planet_floor:
            violations.append("planetary floor breached")

        previous = self._history[-2] if len(self._history) >= 2 else None
        if previous is not None:
            coherence_delta = measurement.coherence - previous.measurement.coherence
            if coherence_delta > self.coherence_spike:
                if (
                    measurement.planet + self.epsilon < previous.measurement.planet
                    and measurement.people + self.epsilon < previous.measurement.people
                ):
                    violations.append("false coherence spike detected")

        return BalanceStatus(
            snapshot=snapshot,
            is_safe=not violations,
            average_derivative=average_derivative or 0.0,
            violations=violations,
        )

    def _average_derivative(self, window_seconds: float) -> float | None:
        if not self._history:
            return None
        latest = self._history[-1]
        cutoff = latest.timestamp - window_seconds
        start_snapshot = None
        for entry in self._history:
            if entry.timestamp >= cutoff:
                start_snapshot = entry
                break
        if start_snapshot is None or start_snapshot.timestamp == latest.timestamp:
            return 0.0
        return (latest.balance - start_snapshot.balance) / (latest.timestamp - start_snapshot.timestamp)

    def supply_brake_active(self) -> bool:
        derivative = self._average_derivative(self.supply_window_seconds)
        return False if derivative is None else derivative >= 0.0

    def last_snapshot(self) -> BalanceSnapshot | None:
        return self._history[-1] if self._history else None

    def second_last_snapshot(self) -> BalanceSnapshot | None:
        return self._history[-2] if len(self._history) >= 2 else None


def should_mint(previous: BalanceSnapshot, current: BalanceSnapshot, *, epsilon: float = 1e-3) -> bool:
    if current.balance >= previous.balance:
        return False
    prev_meas = previous.measurement
    curr_meas = current.measurement
    return (
        curr_meas.planet >= prev_meas.planet + epsilon
        and curr_meas.people >= prev_meas.people + epsilon
        and curr_meas.progress >= prev_meas.progress + epsilon
    )


def compute_gini(values: Sequence[float]) -> float:
    if not values:
        raise ValueError("values must not be empty")
    if any(value < 0 for value in values):
        raise ValueError("values must be non-negative")
    sorted_values = sorted(values)
    n = len(sorted_values)
    cumulative = 0.0
    weighted_sum = 0.0
    for index, value in enumerate(sorted_values, start=1):
        cumulative += value
        weighted_sum += index * value
    if cumulative == 0:
        return 0.0
    return (2 * weighted_sum) / (n * cumulative) - (n + 1) / n


def governance_is_within_bounds(values: Sequence[float], *, gini_max: float) -> bool:
    return compute_gini(values) < gini_max


def check_autonomy_guard(*, can_reduce_agency: bool, has_zero_coercion_alternative: bool) -> bool:
    if not can_reduce_agency:
        return True
    return has_zero_coercion_alternative


def detect_false_signal(
    previous: BalanceSnapshot,
    current: BalanceSnapshot,
    *,
    spike: float,
    epsilon: float,
) -> bool:
    coherence_delta = current.measurement.coherence - previous.measurement.coherence
    if coherence_delta <= spike:
        return False
    return (
        current.measurement.planet + epsilon < previous.measurement.planet
        and current.measurement.people + epsilon < previous.measurement.people
    )


TEN_TEMPORAL_LAWS: tuple[dict[str, str], ...] = (
    {"id": "Phi-1", "name": "Non-Domination", "rule": "Actions may not reduce operator or third-party agency without zero-coercion alternatives."},
    {"id": "Phi-2", "name": "Coherence-Before-Action", "rule": "Consequential release requires verified live HNC coherence above threshold."},
    {"id": "Phi-3", "name": "Monotonic Causality (T_n)", "rule": "Temporal state counters must strictly advance (T_n > T_{n-1}); replay is denied."},
    {"id": "Phi-4", "name": "Planetary Floor", "rule": "Normalized planetary wellbeing metric must stay above planet_floor."},
    {"id": "Phi-5", "name": "Layer 01 Provenance Truth", "rule": "External web/API inputs must carry pinned URL and observedAt/retrievedAt UTC; zero fabricated fallbacks."},
    {"id": "Phi-6", "name": "Zero-Coercion Guard", "rule": "No irreversible external action without explicit human approval queue sign-off."},
    {"id": "Phi-7", "name": "False-Signal Rejection", "rule": "Reject sudden coherence spikes coinciding with falling planetary and human indicators."},
    {"id": "Phi-8", "name": "Audited Consequence Boundary", "rule": "Balance functional B(t) must remain <= safe_threshold with non-positive trend."},
    {"id": "Phi-9", "name": "Threshold Quorum Sovereignty", "rule": "Sealed Plumber Knowledge-Hats require distinct source, observer, and policy quorum permits."},
    {"id": "Phi-10", "name": "Observation-Only Feeders", "rule": "Live open-web ingestion enforces orders=0 and never mutates exchange accounts."},
)


def evaluate_temporal_law_compliance(
    balance_status: BalanceStatus,
    *,
    coherence_gamma: float,
    temporal_counter: int,
    prev_counter: int,
    coherence_floor: float = 0.945,
    can_reduce_agency: bool = False,
    has_zero_coercion_alternative: bool = True,
    provenance_verified: bool = True,
    human_approval_required: bool = True,
    quorum_satisfied: bool = True,
    observation_only: bool = True,
    orders: int = 0,
) -> dict[str, Any]:
    """Evaluate all Ten Temporal Laws (Phi-1..Phi-10) deterministically and fail-closed."""
    violations: list[str] = []
    if not check_autonomy_guard(
        can_reduce_agency=can_reduce_agency,
        has_zero_coercion_alternative=has_zero_coercion_alternative,
    ):
        violations.append("Phi-1:non_domination_violated")
    if float(coherence_gamma) <= float(coherence_floor):
        violations.append("Phi-2:coherence_below_floor")
    if int(temporal_counter) <= int(prev_counter):
        violations.append("Phi-3:temporal_counter_not_monotonic")
    if any("planetary floor" in v for v in balance_status.violations):
        violations.append("Phi-4:planetary_floor_breached")
    if not provenance_verified:
        violations.append("Phi-5:layer01_provenance_missing")
    if not human_approval_required:
        violations.append("Phi-6:human_approval_gate_bypassed")
    if any("false coherence spike" in v for v in balance_status.violations):
        violations.append("Phi-7:false_coherence_spike")
    if any("balance above safe threshold" in v or "balance trending upward" in v for v in balance_status.violations):
        violations.append("Phi-8:balance_functional_unsafe")
    if not quorum_satisfied:
        violations.append("Phi-9:threshold_quorum_unsatisfied")
    if (not observation_only) or int(orders) != 0:
        violations.append("Phi-10:observation_only_orders_zero_violated")

    return {
        "ok": not violations,
        "law_count": len(TEN_TEMPORAL_LAWS),
        "violations": violations,
        "balance_value": round(balance_status.snapshot.balance, 6),
        "balance_is_safe": balance_status.is_safe,
        "average_derivative": round(balance_status.average_derivative, 6),
        "coherence_gamma": float(coherence_gamma),
        "temporal_counter": int(temporal_counter),
    }


__all__ = [
    "BalanceController",
    "BalanceMeasurement",
    "BalanceSnapshot",
    "BalanceStatus",
    "BalanceWeights",
    "TEN_TEMPORAL_LAWS",
    "check_autonomy_guard",
    "compute_balance",
    "compute_gini",
    "detect_false_signal",
    "evaluate_temporal_law_compliance",
    "governance_is_within_bounds",
    "should_mint",
]
