"""Unit tests for ShadowTradeTelemetryEngine (non-mutating shadow verification)."""

from __future__ import annotations

import json
from pathlib import Path

from aureon.autonomous.shadow_trade_telemetry_engine import run_shadow_trade_telemetry_step


def test_shadow_telemetry_opens_and_grades_right_and_wrong_without_fabricating(tmp_path: Path) -> None:
    sdir = tmp_path / "state"
    sdir.mkdir(parents=True, exist_ok=True)

    # Seed two real underwritten candidates (one BUY BTCUSD, one BUY ETHUSD)
    (sdir / "aureon_full_cycle_leapfrog_underwriter.json").write_text(
        json.dumps(
            {
                "underwritten_full_cycle_candidates": [
                    {
                        "symbol": "BTCUSD",
                        "venue": "kraken",
                        "market_type": "spot",
                        "side": "BUY",
                        "p_full_cycle": 0.68,
                        "underwritten_ev_net_bps": 22.5,
                        "expected_move_bps": 65.0,
                    },
                    {
                        "symbol": "ETHUSD",
                        "venue": "kraken",
                        "market_type": "spot",
                        "side": "BUY",
                        "p_full_cycle": 0.61,
                        "underwritten_ev_net_bps": 14.0,
                        "expected_move_bps": 50.0,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    # Step 1 at t=1000: opens 2 non-mutating shadows at real entry prices
    step1 = run_shadow_trade_telemetry_step(
        root=tmp_path,
        now_ts=1000.0,
        price_overrides={"BTC": 45000.0, "ETH": 1400.0},
        horizon_sec=90.0,
        target_move_pct=0.20,
    )
    assert step1["orders_placed"] == 0
    assert step1["generated_values"] is False
    assert step1["active_shadow_count"] == 2
    assert step1["validated_shadow_count"] == 0
    assert step1["missed_shadow_count"] == 0

    # Step 2 at t=1100 (+100s > 90s horizon): BTC rose +0.50% (RIGHT), ETH dropped -0.35% (WRONG)
    step2 = run_shadow_trade_telemetry_step(
        root=tmp_path,
        now_ts=1100.0,
        price_overrides={"BTC": 45225.0, "ETH": 1395.1},
        horizon_sec=90.0,
        target_move_pct=0.20,
    )
    assert step2["orders_placed"] == 0
    assert step2["validated_shadow_count"] == 1
    assert step2["missed_shadow_count"] == 1

    report = json.loads((sdir / "unified_shadow_trade_report.json").read_text(encoding="utf-8"))
    assert report["orders_placed"] == 0
    assert report["generated_values"] is False
    assert report["self_measurement"]["real_exchange_mutation"] is False
    verdicts = {row["symbol"]: row["status"] for row in report["prior_verifications"]}
    assert verdicts["BTCUSD"] == "shadow_validated"
    assert verdicts["ETHUSD"] == "shadow_missed"


def test_shadow_telemetry_respects_fresh_unified_market_trader_report(tmp_path: Path) -> None:
    sdir = tmp_path / "state"
    sdir.mkdir(parents=True, exist_ok=True)
    trader_payload = {
        "who": "unified_market_trader plus route/model/HNC validation agents",
        "status": "shadow_reporting_active",
        "shadows": [{"id": "trader-shadow-1", "symbol": "XAUUSD"}],
    }
    report_path = sdir / "unified_shadow_trade_report.json"
    report_path.write_text(json.dumps(trader_payload), encoding="utf-8")

    res = run_shadow_trade_telemetry_step(
        root=tmp_path,
        now_ts=2000.0,
        price_overrides={"BTC": 45500.0},
    )
    assert res["trader_owns_unified_report"] is True
    # Ensure trader's own report was left untouched
    after = json.loads(report_path.read_text(encoding="utf-8"))
    assert after["shadows"][0]["id"] == "trader-shadow-1"
    # While supplementary autonomous ledger was still written cleanly
    assert (sdir / "aureon_autonomous_shadow_ledger.json").is_file()
