from __future__ import annotations

from datetime import datetime, timezone

from aureon.trading.temporal_now_goal_eta_engine import (
    BILLION_GOAL_PROGRESS_PATH,
    QUANTUM_GOAL_STATE_PATH,
    classify_global_session_now,
    refresh_temporal_now_and_goal_eta,
)


def test_classify_global_session_london_ny_overlap() -> None:
    overlap_dt = datetime(2026, 12, 9, 14, 10, tzinfo=timezone.utc)  # Wednesday 14:10 UTC
    sess = classify_global_session_now(overlap_dt)
    assert sess["session_band"] == "LONDON_NEWYORK_POWER_OVERLAP"
    assert sess["liquidity_multiplier"] > 1.0
    assert "us_equities_etfs" in sess["active_substrates"]
    assert "global_indices" in sess["active_substrates"]


def test_temporal_now_and_goal_eta_engine_contract() -> None:
    report = refresh_temporal_now_and_goal_eta()
    assert report["generated_values"] is False
    assert report["zero_duplicate_api_calls"] is True
    assert report["orders_placed"] == 0
    assert report["execution_authority"] == "unified_market_trader_only"
    assert 0.0 < report["temporal_now_coherence"] <= 1.0

    now_sec = report["living_in_the_now"]
    assert now_sec["temporal_ground"]["grounded"] is True
    assert len(now_sec["temporal_ground"]["temporal_hash"]) == 16

    ladder = report["stepped_goal_eta_ladder"]
    for band in ("minute_now", "hour_intraday", "week_midterm", "month_longterm"):
        assert band in ladder
        step = ladder[band]
        assert step["current_capital_gbp"] > 0
        assert step["target_capital_gbp"] >= step["current_capital_gbp"]
        assert step["dynamic_eta_hours"] >= 0.0
        assert step["pace_status"] in {"ACHIEVED", "AHEAD_OF_ETA", "ON_PACE", "ACCELERATION_REQUIRED"}

    mh = report["multi_horizon_strategy_band"]
    assert mh["bands"] == ["minute_now", "hour_intraday", "week_midterm", "month_longterm"]
    assert QUANTUM_GOAL_STATE_PATH.is_file()
    assert BILLION_GOAL_PROGRESS_PATH.is_file()
