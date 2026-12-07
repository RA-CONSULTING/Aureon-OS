from __future__ import annotations

import json
import math
import time
from pathlib import Path

import pytest

from aureon.data_feeds.unified_ws_feed import NormalizedTick
from aureon.evaluation.short_horizon_calibration import (
    FEATURE_NAMES,
    LogisticCalibrator,
    build_calibration_receipt,
    chronological_split,
    load_ledger_records,
)
from aureon.strategies.hnc_probability_matrix import HNCProbabilityIntegration
from aureon.strategies.short_horizon_forecast import (
    SNAPSHOT_SCHEMA,
    ShortHorizonForecastService,
    canonical_symbol,
    read_short_horizon_snapshot,
)


class FakeIntegration:
    def __init__(self, probability: float = 0.62) -> None:
        self.probability = probability
        self.calls = []

    def feed_live_ticker_frame(self, **kwargs):
        self.calls.append(dict(kwargs))
        return {
            "status": "ok",
            "probability_up": self.probability,
            "probability_down": 1.0 - self.probability,
            "expected_price_20s": float(kwargs["price"]) * 1.0004,
            "diagnostics": {
                "directional_score": 0.2,
                "momentum_per_sec": 0.00001,
                "avg_orderbook_imbalance": 0.0,
                "avg_spread_ratio": 0.0002,
                "volume_impulse": 0.0,
                "avg_coherence": 0.9,
            },
        }


def tick(
    *,
    exchange: str,
    symbol: str,
    timestamp: float,
    price: float,
    received_at: float | None = None,
    spread: float = 0.2,
) -> NormalizedTick:
    return NormalizedTick(
        symbol=symbol,
        exchange=exchange,
        bid=price - spread / 2.0,
        ask=price + spread / 2.0,
        last=price,
        volume_24h=1000.0,
        source_timestamp=timestamp,
        received_at=timestamp if received_at is None else received_at,
        raw_symbol=symbol.replace("/", ""),
    )


def service(tmp_path: Path, *, min_sources: int = 2) -> ShortHorizonForecastService:
    return ShortHorizonForecastService(
        symbols=("BTC/USD",),
        horizon_seconds=20.0,
        issue_interval_seconds=0.0,
        consensus_interval_seconds=0.0,
        tick_max_age_seconds=5.0,
        maturity_tolerance_seconds=1.0,
        min_sources=min_sources,
        integration=FakeIntegration(),
        ledger_path=tmp_path / "forecasts.jsonl",
        snapshot_path=tmp_path / "latest.json",
        clock=lambda: 1_000_000.0,
    )


def test_canonical_symbol_treats_usd_stables_as_usd() -> None:
    assert canonical_symbol("BTC/USDT") == "BTC/USD"
    assert canonical_symbol("btc-usdc") == "BTC/USD"
    assert canonical_symbol("ETH/BTC") == "ETH/BTC"


def test_service_issues_and_matures_twenty_second_forecast(tmp_path: Path) -> None:
    forecast_service = service(tmp_path)
    first = forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=100.0, price=100.0)
    )
    assert first == []

    issued = forecast_service.ingest_tick(
        tick(exchange="coinbase", symbol="BTC/USD", timestamp=100.0, price=100.2)
    )
    assert len(issued) == 1
    forecast = issued[0]
    assert forecast.status == "pending"
    assert forecast.issued_at == 100.0
    assert forecast.target_at == 120.0
    assert forecast.horizon_seconds == 20.0
    assert forecast.source_count == 2
    assert forecast.sources == ["binance", "coinbase"]
    assert forecast.baseline_price == pytest.approx(100.1)
    assert forecast.raw_probability_up == 0.62
    assert forecast.probability_up == 0.62
    assert forecast.direction == "UP"
    assert forecast.calibration_status == "uncalibrated_insufficient_matured_forecasts"
    assert forecast.features["source_count"] == 2.0

    forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=120.0, price=101.0)
    )
    forecast_service.ingest_tick(
        tick(exchange="coinbase", symbol="BTC/USD", timestamp=120.0, price=101.2)
    )

    assert forecast.status == "matured"
    assert forecast.outcome_at == 120.0
    assert forecast.outcome_price == pytest.approx(101.1)
    assert forecast.outcome_return_bps == pytest.approx(99.9001, abs=0.01)
    assert forecast.outcome_direction == "UP"
    assert forecast.label_up == 1.0
    assert forecast.direction_correct is True
    assert forecast.outcome_sources == ["binance", "coinbase"]
    assert forecast_service.counts["forecasts_issued"] >= 2
    assert forecast_service.counts["forecasts_matured"] == 1

    events = [json.loads(line) for line in (tmp_path / "forecasts.jsonl").read_text().splitlines()]
    assert [event["event"] for event in events].count("forecast") >= 2
    assert any(event["event"] == "outcome" for event in events)
    reconciled = load_ledger_records(tmp_path / "forecasts.jsonl")
    matured = next(record for record in reconciled if record["forecast_id"] == forecast.forecast_id)
    assert matured["status"] == "matured"
    assert matured["label_up"] == 1.0
    assert matured["features"] == forecast.features
    snapshot = json.loads((tmp_path / "latest.json").read_text())
    assert snapshot["schema"] == "aureon.short-horizon.live.v1"
    assert snapshot["live_trading"] is False
    assert snapshot["orders_placed"] is False
    assert snapshot["items"][0]["symbol"] == "BTC/USD"
    assert snapshot["items"][0]["calibration"]["calibrated"] is False


def test_future_data_does_not_change_issued_forecast(tmp_path: Path) -> None:
    forecast_service = service(tmp_path)
    forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=100.0, price=100.0)
    )
    forecast = forecast_service.ingest_tick(
        tick(exchange="coinbase", symbol="BTC/USD", timestamp=100.0, price=100.2)
    )[0]
    before = forecast.to_dict()

    forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=119.0, price=500.0)
    )
    forecast_service.ingest_tick(
        tick(exchange="coinbase", symbol="BTC/USD", timestamp=119.0, price=500.2)
    )
    after = forecast.to_dict()
    for key in (
        "issued_at",
        "target_at",
        "baseline_price",
        "raw_probability_up",
        "probability_up",
        "features",
        "source_prices",
    ):
        assert after[key] == before[key]
    assert after["status"] == "pending"


def test_out_of_order_missing_and_stale_ticks_are_rejected(tmp_path: Path) -> None:
    forecast_service = service(tmp_path, min_sources=1)
    forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=100.0, price=100.0)
    )
    forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=99.0, price=101.0)
    )
    missing = NormalizedTick(
        symbol="BTC/USDT",
        exchange="binance",
        bid=99.9,
        ask=100.1,
        last=100.0,
        source_timestamp=None,
        received_at=100.0,
    )
    forecast_service.ingest_tick(missing)
    forecast_service.ingest_tick(
        tick(
            exchange="coinbase",
            symbol="BTC/USD",
            timestamp=100.0,
            price=100.0,
            received_at=110.0,
        )
    )
    assert forecast_service.counts["ticks_rejected"] == 3
    assert forecast_service.rejections["out_of_order_tick"] == 1
    assert forecast_service.rejections["missing_source_timestamp"] == 1
    assert forecast_service.rejections["stale_tick"] == 1


def test_maturity_window_miss_censors_instead_of_reusing_latest_price(tmp_path: Path) -> None:
    forecast_service = service(tmp_path, min_sources=1)
    issued = forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=100.0, price=100.0)
    )[0]
    forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=125.0, price=110.0)
    )
    assert issued.status == "censored"
    assert issued.censored_reason == "maturity_window_missed"
    assert issued.outcome_price is None
    assert issued.scored is False


def _calibration_record(index: int, feature_value: float, spacing: float = 21.0) -> dict:
    features = dict.fromkeys(FEATURE_NAMES, 0.0)
    features["ret_1s_bps"] = feature_value * 100.0
    features["source_count"] = 2.0
    return {
        "forecast_id": f"BTCUSD-{index:06d}",
        "status": "matured",
        "symbol": "BTC/USD",
        "issued_at": 1_000.0 + index * spacing,
        "target_at": 1_020.0 + index * spacing,
        "horizon_seconds": 20.0,
        "label_up": 1.0 if feature_value > 0.0 else 0.0,
        "raw_probability_up": 0.5,
        "features": features,
    }


def _write_ledger(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(
                json.dumps({"event": "outcome", "forecast": record}, sort_keys=True) + "\n"
            )


def test_chronological_split_purges_horizon_overlap() -> None:
    records = []
    for index in range(120):
        feature = 0.1 if index % 2 else -0.1
        record = _calibration_record(index, feature, spacing=1.0)
        if index < 30:
            issued_at = 1_000.0 + index
        elif index < 60:
            issued_at = 1_070.0 + (index - 30)
        else:
            issued_at = 1_140.0 + (index - 60)
        record["issued_at"] = issued_at
        record["target_at"] = issued_at + 20.0
        records.append(record)
    split = chronological_split(records, purge_seconds=20.0)
    assert split["calibration"]
    assert split["validation"]
    assert split["holdout"]
    calibration_end = split["cutoffs"]["calibration_end"]
    validation_end = split["cutoffs"]["validation_end"]
    assert split["validation"][0]["issued_at"] >= calibration_end + 20.0
    assert split["holdout"][0]["issued_at"] >= validation_end + 20.0
    assert split["purged"] > 0


def test_calibration_receipt_measures_holdout_and_saves_calibrator(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.jsonl"
    records = []
    for index in range(800):
        value = ((index * 37) % 101) / 100.0 - 0.5
        records.append(_calibration_record(index, value))
    _write_ledger(ledger, records)

    report = build_calibration_receipt(
        ledger,
        min_calibration_samples=100,
        min_validation_samples=50,
        min_holdout_samples=50,
        evidence_tag="test_fixture",
    )
    assert report["verdict"] == "calibration_measured_on_chronological_holdout"
    assert report["calibration_status"] == "calibrated"
    assert report["skill_status"] == "edge_measured_on_holdout"
    holdout = report["metrics"]["holdout"]
    assert holdout["calibrated"]["brier"] < holdout["raw"]["brier"]
    assert holdout["calibrated"]["auroc"] > holdout["raw"]["auroc"]
    assert report["calibrator"]["metadata"]["sample_count"] == report["counts"]["calibration"]
    assert report["deployable_calibrator"] is True
    assert report["live_trading"] is False
    assert report["orders_placed"] is False

    calibrator = LogisticCalibrator.from_dict(report["calibrator"])
    sample = records[0]["features"]
    assert calibrator.predict_proba(sample) == pytest.approx(calibrator.predict_proba(sample))
    path = tmp_path / "calibrator.json"
    calibrator.save(path)
    loaded = LogisticCalibrator.load(path)
    assert loaded.predict_proba(sample) == pytest.approx(calibrator.predict_proba(sample))


def test_calibration_receipt_holds_until_matured_samples_exist(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.jsonl"
    _write_ledger(ledger, [_calibration_record(index, -0.1 if index % 2 else 0.1) for index in range(3)])
    report = build_calibration_receipt(ledger, evidence_tag="test_fixture")
    assert report["verdict"] == "hold_insufficient_matured_forecasts"
    assert report["calibration_status"] == "hold"
    assert report["deployable_calibrator"] is False
    assert report["calibrator"] is None
    assert report["metrics"] == {}


def test_ledger_rotation_keeps_latest_records(tmp_path: Path) -> None:
    from aureon.monitors.short_horizon_probability import _trim_ledger

    path = tmp_path / "ledger.jsonl"
    _write_ledger(path, [_calibration_record(index, 0.1 if index % 2 else -0.1) for index in range(10)])
    _trim_ledger(str(path), max_mb=0.000001, keep_records=3)
    loaded = load_ledger_records(path)
    assert [record["forecast_id"] for record in loaded] == [
        "BTCUSD-000007",
        "BTCUSD-000008",
        "BTCUSD-000009",
    ]
    assert all(record["features"] for record in loaded)


def test_ledger_load_deduplicates_by_latest_event(tmp_path: Path) -> None:
    path = tmp_path / "ledger.jsonl"
    forecast = _calibration_record(0, 0.1)
    pending = dict(forecast, status="pending", label_up=None)
    path.write_text(
        json.dumps({"event": "forecast", "forecast": pending}) + "\n"
        + json.dumps({"event": "outcome", "forecast": forecast}) + "\n",
        encoding="utf-8",
    )
    loaded = load_ledger_records(path)
    assert len(loaded) == 1
    assert loaded[0]["status"] == "matured"
    assert loaded[0]["label_up"] == 1.0


def test_wide_spread_drag_is_optional_for_direction() -> None:
    integration = HNCProbabilityIntegration()
    base = time.time()
    for index in range(8):
        integration.feed_live_ticker_frame(
            symbol="BTCUSD",
            source="binance",
            price=100.0,
            bid=99.0,
            ask=101.0,
            coherence=0.5,
            timestamp=base + index,
        )
    without_drag = integration.predict_short_horizon("BTCUSD", include_drag=False)
    with_drag = integration.predict_short_horizon("BTCUSD", include_drag=True)
    assert without_drag["probability_up"] == pytest.approx(0.5, abs=1e-9)
    assert with_drag["probability_up"] < without_drag["probability_up"]


def test_service_predicts_multiple_assets_independently(tmp_path: Path) -> None:
    forecast_service = ShortHorizonForecastService(
        symbols=("BTC/USD", "ETH/USD"),
        horizon_seconds=20.0,
        issue_interval_seconds=0.0,
        consensus_interval_seconds=0.0,
        min_sources=1,
        integration=FakeIntegration(probability=0.55),
        ledger_path=tmp_path / "forecasts.jsonl",
        snapshot_path=tmp_path / "latest.json",
        clock=lambda: 1_000_000.0,
    )
    btc = forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=100.0, price=100.0)
    )
    eth = forecast_service.ingest_tick(
        tick(exchange="coinbase", symbol="ETH/USD", timestamp=100.0, price=2000.0)
    )
    assert len(btc) == 1 and btc[0].symbol == "BTC/USD"
    assert len(eth) == 1 and eth[0].symbol == "ETH/USD"
    snapshot = forecast_service.snapshot()
    assert [item["symbol"] for item in snapshot["items"]] == ["BTC/USD", "ETH/USD"]
    assert all(item["status"] == "pending" for item in snapshot["items"])


def test_service_applies_frozen_calibrator_to_new_forecasts(tmp_path: Path) -> None:
    feature_rows = []
    labels = []
    for index in range(40):
        features = dict.fromkeys(FEATURE_NAMES, 0.0)
        features["ret_1s_bps"] = 10.0 if index % 2 else -10.0
        features["source_count"] = 2.0
        feature_rows.append(features)
        labels.append(1.0 if index % 2 else 0.0)
    calibrator = LogisticCalibrator().fit(feature_rows, labels)
    forecast_service = ShortHorizonForecastService(
        symbols=("BTC/USD",),
        horizon_seconds=20.0,
        issue_interval_seconds=0.0,
        consensus_interval_seconds=0.0,
        min_sources=2,
        integration=FakeIntegration(probability=0.4),
        calibrator=calibrator,
        clock=lambda: 1_000_000.0,
    )
    forecast_service.ingest_tick(
        tick(exchange="binance", symbol="BTC/USDT", timestamp=100.0, price=100.0)
    )
    issued = forecast_service.ingest_tick(
        tick(exchange="coinbase", symbol="BTC/USD", timestamp=100.0, price=100.2)
    )[0]
    assert issued.raw_probability_up == 0.4
    assert issued.calibrated_probability_up is not None
    assert issued.probability_up == issued.calibrated_probability_up
    assert issued.calibration_status == "fitted"
    assert forecast_service.snapshot()["items"][0]["calibration"]["sample_count"] == 40


def test_snapshot_reader_fails_closed_and_marks_stale(tmp_path: Path) -> None:
    missing = read_short_horizon_snapshot(tmp_path / "missing.json", now=100.0)
    assert missing["available"] is False
    assert missing["truth_status"] == "no_data"
    assert missing["blocker"] == "snapshot_missing"

    snapshot = {
        "schema": SNAPSHOT_SCHEMA,
        "generated_at": 100.0,
        "horizon_seconds": 20.0,
        "items": [],
        "counts": {},
        "rejections": {},
        "live_trading": True,
        "orders_placed": True,
    }
    path = tmp_path / "latest.json"
    path.write_text(json.dumps(snapshot), encoding="utf-8")
    fresh = read_short_horizon_snapshot(path, max_age_seconds=15.0, now=110.0)
    assert fresh["available"] is True
    assert fresh["fresh"] is True
    assert fresh["truth_status"] == "real_derived"
    assert fresh["live_trading"] is False
    assert fresh["orders_placed"] is False

    stale = read_short_horizon_snapshot(path, max_age_seconds=15.0, now=200.0)
    assert stale["fresh"] is False
    assert stale["truth_status"] == "cached_real"
    assert stale["blocker"] == "snapshot_stale"


def test_matrix_exposes_primary_twenty_second_horizon() -> None:
    integration = HNCProbabilityIntegration()
    base = time.time()
    for index in range(8):
        price = 100.0 + index * 0.02
        integration.feed_live_ticker_frame(
            symbol="BTCUSD",
            source="kraken",
            price=price,
            bid=price - 0.01,
            ask=price + 0.01,
            bid_size=120 + index * 5,
            ask_size=80,
            trade_volume=50 + index,
            coherence=0.7,
            timestamp=base + index * 5,
        )
    prediction = integration.predict_short_horizon("BTCUSD")
    assert prediction["status"] == "ok"
    assert prediction["primary_horizon_seconds"] == 20.0
    assert prediction["window_seconds"] == {
        "primary": 20.0,
        "secondary": 30,
        "extended": 40,
    }
    assert prediction["expected_price_20s"] > 0.0
    assert prediction["expected_price_30s"] > 0.0
    assert prediction["expected_price_40s"] > 0.0
    assert math.isfinite(prediction["diagnostics"]["directional_score"])
