from __future__ import annotations

import json
import time
from pathlib import Path

from aureon.conversion.aureon_conversion_ladder import ConversionLadder
from aureon.conversion.snowball_conversion_engine import SNOWBALL_CONFIG
from aureon.scanners.ira_sniper_mode import get_sniper_config
from aureon.trading.unified_sniper_brain import TrainedSniperParams
from aureon.wisdom.guerrilla_warfare_engine import GUERRILLA_CONFIG


def test_micro_capital_penny_profit_calibration_across_legacy_payloads() -> None:
    ladder = ConversionLadder()
    assert ladder.min_value_usd <= 4.0
    assert ladder.penny_min_net >= 0.01
    assert ladder.exchange_priority[0] == "capital"

    assert SNOWBALL_CONFIG["min_hold_usd"] <= 4.0
    assert SNOWBALL_CONFIG["min_net_gain_usd"] >= 0.01
    assert SNOWBALL_CONFIG["venue_roundtrip_hurdles"]["capital"] < 0.002

    sniper_cfg = get_sniper_config()
    assert sniper_cfg["POSITION_SIZE_USD"] <= 4.0
    assert sniper_cfg["ZERO_LOSS_MODE"] is True

    # Venue-calibrated 4.0 GBP/USD penny kill thresholds:
    # Capital 0%-commission CFD threshold must be orders of magnitude tighter than 1.52% crypto hurdle
    cap_thresh = TrainedSniperParams.get_win_threshold(4.0, exchange="capital")
    alp_thresh = TrainedSniperParams.get_win_threshold(4.0, exchange="alpaca")
    krk_thresh = TrainedSniperParams.get_win_threshold(4.0, exchange="kraken")
    assert 0.01 < cap_thresh < 0.02
    assert 0.01 < alp_thresh < 0.025
    assert krk_thresh > alp_thresh
    assert TrainedSniperParams.is_confirmed_kill(0.015, 4.0, exchange="capital") is True
    assert TrainedSniperParams.is_confirmed_kill(0.005, 4.0, exchange="capital") is False

    assert GUERRILLA_CONFIG["COLUMN_SIZE_USD"] <= 4.0
    assert GUERRILLA_CONFIG["PENNY_PROFIT_TARGET"] >= 0.01


def test_shared_substrate_and_tandem_engine_zero_mutation_contract() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    tandem_path = repo_root / "state" / "aureon_legacy_payloads_tandem.json"
    if not tandem_path.is_file() or (
        time.time() - float(json.loads(tandem_path.read_text(encoding="utf-8")).get("updated_at", 0.0)) > 600.0
    ):
        from aureon.trading.legacy_payloads_tandem import refresh_legacy_payloads_tandem

        refresh_legacy_payloads_tandem()
    assert tandem_path.is_file()
    payload = json.loads(tandem_path.read_text(encoding="utf-8"))
    assert payload["generated_values"] is False
    assert payload["zero_duplicate_api_calls"] is True
    assert payload["orders_placed"] == 0
    assert payload["execution_authority"] == "unified_market_trader_only"
    assert payload["active_payload_count"] == 8
    assert payload["total_payload_count"] == 8
    assert time.time() - float(payload["updated_at"]) <= 600.0
