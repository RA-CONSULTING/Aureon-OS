"""Unit tests for Phase 4A BalanceController parity and Ten Temporal Laws (Phi-1..Phi-10)."""

from __future__ import annotations

import pytest

from aureon.governance.balance_compliance import (
    TEN_TEMPORAL_LAWS,
    BalanceController,
    BalanceMeasurement,
    BalanceWeights,
    check_autonomy_guard,
    compute_balance,
    compute_gini,
    detect_false_signal,
    evaluate_temporal_law_compliance,
    should_mint,
)
from aureon.operator.coherence_gate import apply_temporal_balance_tightening


def test_balance_functional_and_controller_parity() -> None:
    weights = BalanceWeights(planet=1.0, people=0.8, progress=0.6, profit=0.2, dissonance=0.7, coherence=0.5)
    m = BalanceMeasurement(planet=0.92, people=0.88, progress=0.86, profit=0.55, coherence=0.61, dissonance=0.12)
    expected = (
        1.0 * (1 - 0.92) ** 2
        + 0.8 * (1 - 0.88) ** 2
        + 0.6 * (1 - 0.86) ** 2
        + 0.2 * (1 - 0.55) ** 2
        + 0.7 * (0.12 ** 2)
        - 0.5 * 0.61
    )
    assert compute_balance(m, weights) == pytest.approx(expected)

    ctrl = BalanceController(weights=weights, safe_threshold=0.5, trend_window_seconds=10.0, planet_floor=0.2)
    s1 = ctrl.register(
        BalanceMeasurement(planet=0.95, people=0.94, progress=0.90, profit=0.5, coherence=0.6, dissonance=0.1),
        timestamp=0.0,
    )
    assert s1.is_safe is True

    s2 = ctrl.register(
        BalanceMeasurement(planet=0.96, people=0.95, progress=0.92, profit=0.5, coherence=0.7, dissonance=0.08),
        timestamp=5.0,
    )
    assert s2.is_safe is True
    assert should_mint(s1.snapshot, s2.snapshot) is True

    s3 = ctrl.register(
        BalanceMeasurement(planet=0.10, people=0.50, progress=0.50, profit=0.9, coherence=0.95, dissonance=0.2),
        timestamp=8.0,
    )
    assert s3.is_safe is False
    assert "planetary floor breached" in s3.violations
    assert detect_false_signal(s2.snapshot, s3.snapshot, spike=0.05, epsilon=1e-3) is True
    assert compute_gini([1.0, 1.0, 1.0]) == pytest.approx(0.0)
    assert check_autonomy_guard(can_reduce_agency=True, has_zero_coercion_alternative=False) is False


def test_ten_temporal_laws_and_tighten_only_coherence_gate() -> None:
    assert len(TEN_TEMPORAL_LAWS) == 10
    ctrl = BalanceController(safe_threshold=1.0, planet_floor=0.2)
    ok_status = ctrl.register(
        BalanceMeasurement(planet=0.95, people=0.95, progress=0.95, profit=0.2, coherence=0.96, dissonance=0.05),
        timestamp=1.0,
    )
    comp_ok = evaluate_temporal_law_compliance(
        ok_status,
        coherence_gamma=0.96,
        temporal_counter=2,
        prev_counter=1,
        observation_only=True,
        orders=0,
    )
    assert comp_ok["ok"] is True

    base_aperture = {"aperture": "full", "reasons": []}
    assert apply_temporal_balance_tightening(base_aperture, comp_ok)["aperture"] == "full"

    comp_bad = evaluate_temporal_law_compliance(
        ok_status,
        coherence_gamma=0.80,
        temporal_counter=1,
        prev_counter=1,
        observation_only=False,
        orders=1,
    )
    assert comp_bad["ok"] is False
    tight = apply_temporal_balance_tightening(base_aperture, comp_bad)
    assert tight["aperture"] == "refuse"
    # Tighten-only: never loosens an already-refused gate
    assert apply_temporal_balance_tightening({"aperture": "refuse", "reasons": []}, comp_ok)["aperture"] == "refuse"
