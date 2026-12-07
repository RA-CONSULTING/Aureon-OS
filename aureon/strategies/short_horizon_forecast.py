"""Twenty-second multi-venue forecast service and append-only ledger."""

from __future__ import annotations

import json
import logging
import math
import os
import time
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from statistics import median
from typing import Any, Deque, Dict, Iterable, List, Mapping, Sequence, Tuple

from aureon.strategies.hnc_probability_matrix import HNCProbabilityIntegration

FORECAST_SCHEMA = "aureon.short-horizon.forecast.v1"
EVENT_SCHEMA = "aureon.short-horizon.event.v1"
SNAPSHOT_SCHEMA = "aureon.short-horizon.live.v1"
DEFAULT_HORIZON_SECONDS = 20.0
DEFAULT_ISSUE_INTERVAL_SECONDS = 1.0
DEFAULT_CONSENSUS_INTERVAL_SECONDS = 0.25
DEFAULT_TICK_MAX_AGE_SECONDS = 5.0
DEFAULT_MATURITY_MAX_AGE_SECONDS = 3.0
DEFAULT_MATURITY_TOLERANCE_SECONDS = 1.5
USD_QUOTES = frozenset({"USD", "USDT", "USDC", "BUSD"})
SNAPSHOT_PATH = "state/short_horizon/latest.json"
LEDGER_PATH = "state/short_horizon/forecasts.jsonl"

logger = logging.getLogger(__name__)


def read_short_horizon_snapshot(
    path: str | Path | None = None,
    *,
    max_age_seconds: float = 15.0,
    now: float | None = None,
) -> Dict[str, Any]:
    target = Path(
        path or os.environ.get("AUREON_SHORT_HORIZON_SNAPSHOT") or SNAPSHOT_PATH
    )
    base = {
        "schema": SNAPSHOT_SCHEMA,
        "available": False,
        "truth_status": "no_data",
        "fresh": False,
        "age_s": None,
        "items": [],
        "counts": {},
        "rejections": {},
        "live_trading": False,
        "orders_placed": False,
    }
    if not target.exists():
        return {**base, "blocker": "snapshot_missing"}
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        return {**base, "blocker": "snapshot_unreadable"}
    if not isinstance(payload, dict) or payload.get("schema") != SNAPSHOT_SCHEMA:
        return {**base, "blocker": "snapshot_schema_mismatch"}
    checked_at = float(now if now is not None else time.time())
    generated_at = _positive(payload.get("generated_at"))
    age = checked_at - generated_at if generated_at is not None else None
    fresh = bool(age is not None and 0.0 <= age <= float(max_age_seconds))
    result = {
        **payload,
        "available": True,
        "fresh": fresh,
        "age_s": age,
        "truth_status": "real_derived" if fresh else "cached_real",
        "live_trading": False,
        "orders_placed": False,
    }
    if not fresh:
        result["blocker"] = "snapshot_stale"
    return result


def canonical_symbol(symbol: str) -> str:
    raw = str(symbol or "").strip().upper().replace("-", "/")
    if "/" not in raw:
        return raw
    base, quote = raw.split("/", 1)
    return f"{base}/USD" if quote in USD_QUOTES else raw


def _positive(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number > 0.0 else None


def _finite(value: Any, default: float = 0.0) -> float:
    if value is None or isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return number if math.isfinite(number) else default


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if hasattr(value, "item"):
        return _json_safe(value.item())
    return value


@dataclass
class ShortHorizonForecast:
    forecast_id: str
    schema: str
    status: str
    symbol: str
    issued_at: float
    target_at: float
    horizon_seconds: float
    baseline_price: float
    baseline_bid: float
    baseline_ask: float
    sources: List[str]
    source_timestamps: Dict[str, float]
    source_prices: Dict[str, float]
    source_count: int
    dispersion_bps: float
    spread_bps: float
    cross_venue_coherence: float
    raw_probability_up: float | None
    calibrated_probability_up: float | None
    probability_up: float | None
    direction: str
    calibration_status: str
    expected_price: float | None
    expected_return_bps: float | None
    features: Dict[str, float]
    diagnostics: Dict[str, Any]
    model_version: str
    outcome_at: float | None = None
    outcome_price: float | None = None
    outcome_return_bps: float | None = None
    outcome_direction: str | None = None
    outcome_sources: List[str] = field(default_factory=list)
    outcome_source_timestamps: Dict[str, float] = field(default_factory=dict)
    outcome_source_prices: Dict[str, float] = field(default_factory=dict)
    label_up: float | None = None
    direction_correct: bool | None = None
    scored: bool = False
    censored_reason: str | None = None

    def to_dict(self) -> Dict[str, Any]:
        return _json_safe(asdict(self))


class ShortHorizonForecastService:
    """Build 20-second forecasts from fresh venue ticks, then score them at maturity."""

    def __init__(
        self,
        *,
        symbols: Iterable[str] = ("BTC/USD",),
        horizon_seconds: float = DEFAULT_HORIZON_SECONDS,
        issue_interval_seconds: float = DEFAULT_ISSUE_INTERVAL_SECONDS,
        consensus_interval_seconds: float = DEFAULT_CONSENSUS_INTERVAL_SECONDS,
        tick_max_age_seconds: float = DEFAULT_TICK_MAX_AGE_SECONDS,
        maturity_max_age_seconds: float = DEFAULT_MATURITY_MAX_AGE_SECONDS,
        maturity_tolerance_seconds: float = DEFAULT_MATURITY_TOLERANCE_SECONDS,
        min_sources: int = 1,
        integration: HNCProbabilityIntegration | None = None,
        calibrator: Any = None,
        ledger_path: str | Path | None = None,
        snapshot_path: str | Path | None = None,
        snapshot_min_interval_seconds: float = 5.0,
        clock: Any = time.time,
        model_version: str = "aureon-short-horizon.v1",
    ) -> None:
        self.symbols = tuple(dict.fromkeys(canonical_symbol(symbol) for symbol in symbols))
        if not self.symbols:
            raise ValueError("at least one symbol is required")
        if not 0.0 < float(horizon_seconds) <= 3600.0:
            raise ValueError("horizon_seconds must be in (0, 3600]")
        if float(issue_interval_seconds) < 0.0 or float(consensus_interval_seconds) < 0.0:
            raise ValueError("sampling intervals cannot be negative")
        if (
            float(tick_max_age_seconds) <= 0.0
            or float(maturity_max_age_seconds) <= 0.0
            or float(maturity_tolerance_seconds) < 0.0
        ):
            raise ValueError("freshness and maturity windows must be positive")
        if int(min_sources) < 1:
            raise ValueError("min_sources must be at least one")
        if float(snapshot_min_interval_seconds) < 0.0:
            raise ValueError("snapshot_min_interval_seconds cannot be negative")
        self.horizon_seconds = float(horizon_seconds)
        self.issue_interval_seconds = float(issue_interval_seconds)
        self.consensus_interval_seconds = float(consensus_interval_seconds)
        self.tick_max_age_seconds = float(tick_max_age_seconds)
        self.maturity_max_age_seconds = float(maturity_max_age_seconds)
        self.maturity_tolerance_seconds = float(maturity_tolerance_seconds)
        self.min_sources = int(min_sources)
        self.integration = integration or HNCProbabilityIntegration()
        self.calibrator = calibrator
        self.ledger_path = Path(ledger_path) if ledger_path else None
        self.snapshot_path = Path(snapshot_path) if snapshot_path else None
        self.snapshot_min_interval_seconds = float(snapshot_min_interval_seconds)
        self._last_snapshot_at: float | None = None
        self.clock = clock
        self.model_version = model_version
        self._latest: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self._history: Dict[str, Deque[Tuple[float, float]]] = defaultdict(lambda: deque(maxlen=4800))
        self._last_consensus_at: Dict[str, float] = {}
        self._last_issue_at: Dict[str, float] = {}
        self._last_prediction: Dict[str, Dict[str, Any]] = {}
        self._pending: Dict[str, ShortHorizonForecast] = {}
        self._forecasts: Dict[str, ShortHorizonForecast] = {}
        self._latest_forecast: Dict[str, str] = {}
        self._sequence = 0
        self.counts: Dict[str, int] = {
            "ticks_seen": 0,
            "ticks_accepted": 0,
            "ticks_rejected": 0,
            "forecasts_issued": 0,
            "forecasts_matured": 0,
            "forecasts_censored": 0,
        }
        self.rejections: Dict[str, int] = defaultdict(int)

    def ingest_tick(self, tick: Any, received_at: float | None = None) -> List[ShortHorizonForecast]:
        self.counts["ticks_seen"] += 1
        now = _positive(
            received_at if received_at is not None else getattr(tick, "received_at", None)
        )
        exchange = str(getattr(tick, "exchange", "") or "").strip().lower()
        symbol = canonical_symbol(getattr(tick, "symbol", ""))
        source_timestamp = _positive(getattr(tick, "source_timestamp", None))
        bid = _positive(getattr(tick, "bid", None))
        ask = _positive(getattr(tick, "ask", None))
        last = _positive(getattr(tick, "last", None))
        reason = ""
        if symbol not in self.symbols:
            reason = "unconfigured_symbol"
        elif not exchange:
            reason = "missing_exchange"
        elif source_timestamp is None:
            reason = "missing_source_timestamp"
        elif bid is None or ask is None or last is None:
            reason = "invalid_quote"
        elif ask < bid:
            reason = "crossed_quote"
        elif now is None:
            reason = "missing_receipt_time"
        elif now - source_timestamp > self.tick_max_age_seconds:
            reason = "stale_tick"
        key = (symbol, exchange)
        previous = self._latest.get(key)
        if not reason and previous is not None and source_timestamp <= previous["source_timestamp"]:
            reason = "out_of_order_tick"
        if reason:
            self.counts["ticks_rejected"] += 1
            self.rejections[reason] += 1
            return []

        self.counts["ticks_accepted"] += 1
        mid = (bid + ask) / 2.0
        self._latest[key] = {
            "symbol": symbol,
            "exchange": exchange,
            "source_timestamp": source_timestamp,
            "received_at": now,
            "bid": bid,
            "ask": ask,
            "last": last,
            "mid": mid,
        }

        self._mature(symbol, source_timestamp)
        issued: List[ShortHorizonForecast] = []
        snapshot = self._consensus(symbol, source_timestamp)
        if snapshot is None:
            return issued
        self._feed_if_due(symbol, snapshot)
        record = self._issue_if_due(symbol, snapshot)
        if record is not None:
            issued.append(record)
        self.expire(now)
        if issued:
            self._write_snapshot()
        return issued

    def expire(self, now_ts: float) -> None:
        cutoff = _finite(now_ts)
        expired = [
            forecast
            for forecast in self._pending.values()
            if forecast.target_at + self.maturity_tolerance_seconds < cutoff
        ]
        for forecast in expired:
            self._censor(forecast, "maturity_window_missed")
        if expired:
            self._write_snapshot()

    def write_snapshot(self, *, force: bool = True) -> None:
        self._write_snapshot(force=force)

    @staticmethod
    def _snapshot_forecast(forecast: ShortHorizonForecast) -> Dict[str, Any]:
        return {
            "forecast_id": forecast.forecast_id,
            "status": forecast.status,
            "symbol": forecast.symbol,
            "issued_at": forecast.issued_at,
            "target_at": forecast.target_at,
            "horizon_seconds": forecast.horizon_seconds,
            "baseline_price": forecast.baseline_price,
            "sources": forecast.sources,
            "source_count": forecast.source_count,
            "raw_probability_up": forecast.raw_probability_up,
            "calibrated_probability_up": forecast.calibrated_probability_up,
            "probability_up": forecast.probability_up,
            "direction": forecast.direction,
            "calibration_status": forecast.calibration_status,
            "expected_price": forecast.expected_price,
            "expected_return_bps": forecast.expected_return_bps,
            "outcome_at": forecast.outcome_at,
            "outcome_price": forecast.outcome_price,
            "outcome_return_bps": forecast.outcome_return_bps,
            "outcome_direction": forecast.outcome_direction,
            "direction_correct": forecast.direction_correct,
            "scored": forecast.scored,
            "censored_reason": forecast.censored_reason,
        }

    def snapshot(self) -> Dict[str, Any]:
        items: List[Dict[str, Any]] = []
        for symbol in self.symbols:
            forecast_id = self._latest_forecast.get(symbol)
            forecast = self._forecasts.get(forecast_id) if forecast_id else None
            items.append(
                {
                    "symbol": symbol,
                    "status": forecast.status if forecast else "no_forecast",
                    "forecast": self._snapshot_forecast(forecast) if forecast else None,
                    "calibration": self.calibration_status(),
                }
            )
        return {
            "schema": SNAPSHOT_SCHEMA,
            "generated_at": _finite(self.clock()),
            "horizon_seconds": self.horizon_seconds,
            "items": items,
            "counts": dict(self.counts),
            "rejections": dict(self.rejections),
            "live_trading": False,
            "orders_placed": False,
        }

    def calibration_status(self) -> Dict[str, Any]:
        if self.calibrator is None:
            return {
                "status": "uncalibrated_insufficient_matured_forecasts",
                "sample_count": 0,
                "calibrated": False,
            }
        metadata = getattr(self.calibrator, "metadata", None)
        if not isinstance(metadata, Mapping):
            metadata = {}
        payload = dict(metadata)
        payload.setdefault("status", "calibrated")
        payload.setdefault("calibrated", True)
        payload.setdefault("sample_count", 0)
        return _json_safe(payload)

    def _consensus(
        self, symbol: str, at_ts: float, *, max_age_seconds: float | None = None
    ) -> Dict[str, Any] | None:
        max_age = self.tick_max_age_seconds if max_age_seconds is None else max_age_seconds
        active = [
            tick
            for (tick_symbol, _exchange), tick in self._latest.items()
            if tick_symbol == symbol
            and tick["source_timestamp"] <= at_ts
            and at_ts - tick["source_timestamp"] <= max_age
        ]
        if len(active) < self.min_sources:
            return None
        mids = [tick["mid"] for tick in active]
        bids = [tick["bid"] for tick in active]
        asks = [tick["ask"] for tick in active]
        price = float(median(mids))
        if price <= 0.0:
            return None
        dispersion = 0.0
        if len(mids) > 1:
            mean = sum(mids) / len(mids)
            variance = sum((mid - mean) ** 2 for mid in mids) / len(mids)
            dispersion = math.sqrt(variance) / price * 10_000.0
        spread = float(median([(ask - bid) / ((ask + bid) / 2.0) for bid, ask in zip(bids, asks, strict=True)])) * 10_000.0
        sources = sorted(tick["exchange"] for tick in active)
        return {
            "timestamp": max(tick["source_timestamp"] for tick in active),
            "price": price,
            "bid": float(median(bids)),
            "ask": float(median(asks)),
            "spread_bps": spread,
            "dispersion_bps": dispersion,
            "coherence": _clamp(1.0 - dispersion / 25.0, 0.0, 1.0),
            "sources": sources,
            "source_timestamps": {tick["exchange"]: tick["source_timestamp"] for tick in active},
            "source_prices": {tick["exchange"]: tick["mid"] for tick in active},
        }

    def _feed_if_due(self, symbol: str, snapshot: Dict[str, Any]) -> None:
        at_ts = float(snapshot["timestamp"])
        previous = self._last_consensus_at.get(symbol)
        if previous is not None and at_ts - previous < self.consensus_interval_seconds:
            return
        history = self._history[symbol]
        history.append((at_ts, float(snapshot["price"])))
        while history and at_ts - history[0][0] > 180.0:
            history.popleft()
        self._last_consensus_at[symbol] = at_ts
        try:
            self._last_prediction[symbol] = self.integration.feed_live_ticker_frame(
                symbol=symbol,
                source="consensus",
                price=float(snapshot["price"]),
                bid=float(snapshot["bid"]),
                ask=float(snapshot["ask"]),
                bid_size=0.0,
                ask_size=0.0,
                trade_volume=0.0,
                coherence=0.5,
                timestamp=at_ts,
                include_drag=False,
            )
        except Exception as exc:
            logger.warning("short-horizon matrix update failed: %s", type(exc).__name__)
            self._last_prediction[symbol] = {"status": "engine_error"}

    def _issue_if_due(
        self, symbol: str, snapshot: Dict[str, Any]
    ) -> ShortHorizonForecast | None:
        at_ts = float(snapshot["timestamp"])
        previous = self._last_issue_at.get(symbol)
        if previous is not None and (
            at_ts <= previous or at_ts - previous < self.issue_interval_seconds
        ):
            return None
        prediction = self._last_prediction.get(symbol) or {}
        if prediction.get("status") != "ok":
            return None
        raw_probability = _finite(prediction.get("probability_up"), 0.5)
        diagnostics = dict(prediction.get("diagnostics") or {})
        history = self._history[symbol]
        features = self._features(snapshot, raw_probability, diagnostics, history)
        calibrated = None
        calibration_status = "uncalibrated_insufficient_matured_forecasts"
        if self.calibrator is not None:
            try:
                calibrated = float(self.calibrator.predict_proba(features))
                if not math.isfinite(calibrated) or not 0.0 <= calibrated <= 1.0:
                    raise ValueError("calibrator returned an invalid probability")
                calibration_status = str(
                    self.calibration_status().get("status") or "calibrated"
                )
            except Exception as exc:
                logger.warning("short-horizon calibrator failed: %s", type(exc).__name__)
                calibrated = None
                calibration_status = "calibrator_error"
        probability = calibrated if calibrated is not None else raw_probability
        direction = "UP" if probability > 0.5 else "DOWN" if probability < 0.5 else "FLAT"
        expected_price = _finite(prediction.get("expected_price_20s"), snapshot["price"])
        self._sequence += 1
        forecast_id = f"{symbol.replace('/', '')}-{int(round(at_ts * 1000))}-{self._sequence:06d}"
        record = ShortHorizonForecast(
            forecast_id=forecast_id,
            schema=FORECAST_SCHEMA,
            status="pending",
            symbol=symbol,
            issued_at=at_ts,
            target_at=at_ts + self.horizon_seconds,
            horizon_seconds=self.horizon_seconds,
            baseline_price=float(snapshot["price"]),
            baseline_bid=float(snapshot["bid"]),
            baseline_ask=float(snapshot["ask"]),
            sources=list(snapshot["sources"]),
            source_timestamps=dict(snapshot["source_timestamps"]),
            source_prices=dict(snapshot["source_prices"]),
            source_count=len(snapshot["sources"]),
            dispersion_bps=float(snapshot["dispersion_bps"]),
            spread_bps=float(snapshot["spread_bps"]),
            cross_venue_coherence=float(snapshot["coherence"]),
            raw_probability_up=raw_probability,
            calibrated_probability_up=calibrated,
            probability_up=probability,
            direction=direction,
            calibration_status=calibration_status,
            expected_price=expected_price,
            expected_return_bps=(expected_price / snapshot["price"] - 1.0) * 10_000.0,
            features=features,
            diagnostics={
                "matrix": diagnostics,
                "coherence_basis": "neutral_matrix_input_cross_venue_agreement_is_a_feature",
                "imbalance_observed": False,
                "trade_volume_observed": False,
            },
            model_version=self.model_version,
        )
        self._last_issue_at[symbol] = at_ts
        self._pending[forecast_id] = record
        self._forecasts[forecast_id] = record
        self._latest_forecast[symbol] = forecast_id
        self.counts["forecasts_issued"] += 1
        self._append_event("forecast", record)
        return record

    def _features(
        self,
        snapshot: Dict[str, Any],
        raw_probability: float,
        diagnostics: Mapping[str, Any],
        history: Sequence[Tuple[float, float]],
    ) -> Dict[str, float]:
        at_ts = float(snapshot["timestamp"])
        current = _finite(snapshot.get("price"))
        return {
            "raw_edge": _clamp((raw_probability - 0.5) / 0.45, -1.0, 1.0),
            "momentum_per_sec": _finite(diagnostics.get("momentum_per_sec")),
            "imbalance": _finite(diagnostics.get("avg_orderbook_imbalance")),
            "spread_bps": _finite(snapshot.get("spread_bps")),
            "dispersion_bps": _finite(snapshot.get("dispersion_bps")),
            "cross_venue_coherence": _finite(snapshot.get("coherence"), 0.5),
            "ret_1s_bps": self._return_bps(history, at_ts, 1.0, current),
            "ret_5s_bps": self._return_bps(history, at_ts, 5.0, current),
            "ret_20s_bps": self._return_bps(history, at_ts, 20.0, current),
            "vol_5s_bps": self._realized_vol_bps(history, at_ts, 5.0),
            "source_count": float(len(snapshot.get("sources") or ())),
        }

    @staticmethod
    def _return_bps(
        history: Sequence[Tuple[float, float]], at_ts: float, lag: float, current: float
    ) -> float:
        target = at_ts - lag
        reference = None
        for timestamp, price in history:
            if timestamp <= target:
                reference = price
            else:
                break
        if reference is None or reference <= 0.0 or current <= 0.0:
            return 0.0
        return (current / reference - 1.0) * 10_000.0

    @staticmethod
    def _realized_vol_bps(history: Sequence[Tuple[float, float]], at_ts: float, window: float) -> float:
        points = [(timestamp, price) for timestamp, price in history if at_ts - timestamp <= window]
        if len(points) < 3:
            return 0.0
        returns = [
            math.log(points[index][1] / points[index - 1][1]) * 10_000.0
            for index in range(1, len(points))
            if points[index - 1][1] > 0.0 and points[index][1] > 0.0
        ]
        if len(returns) < 2:
            return 0.0
        mean = sum(returns) / len(returns)
        variance = sum((value - mean) ** 2 for value in returns) / (len(returns) - 1)
        return math.sqrt(max(0.0, variance))

    def _mature(self, symbol: str, at_ts: float) -> None:
        snapshot = self._consensus(
            symbol, at_ts, max_age_seconds=self.maturity_max_age_seconds
        )
        if snapshot is None:
            return
        matured: List[ShortHorizonForecast] = []
        for forecast in list(self._pending.values()):
            if forecast.symbol != symbol or forecast.target_at > snapshot["timestamp"]:
                continue
            if snapshot["timestamp"] - forecast.target_at > self.maturity_tolerance_seconds:
                self._censor(forecast, "maturity_window_missed")
                continue
            outcome_price = float(snapshot["price"])
            outcome_return = (outcome_price / forecast.baseline_price - 1.0) * 10_000.0
            if outcome_return > 0.0:
                outcome_direction = "UP"
                label = 1.0
            elif outcome_return < 0.0:
                outcome_direction = "DOWN"
                label = 0.0
            else:
                outcome_direction = "FLAT"
                label = None
            forecast.status = "matured"
            forecast.outcome_at = float(snapshot["timestamp"])
            forecast.outcome_price = outcome_price
            forecast.outcome_return_bps = outcome_return
            forecast.outcome_direction = outcome_direction
            forecast.outcome_sources = list(snapshot["sources"])
            forecast.outcome_source_timestamps = dict(snapshot["source_timestamps"])
            forecast.outcome_source_prices = dict(snapshot["source_prices"])
            forecast.label_up = label
            forecast.scored = label is not None and forecast.direction in {"UP", "DOWN"}
            forecast.direction_correct = (
                forecast.direction == outcome_direction if forecast.scored else None
            )
            del self._pending[forecast.forecast_id]
            self._forecasts[forecast.forecast_id] = forecast
            self.counts["forecasts_matured"] += 1
            self._append_event("outcome", forecast)
            matured.append(forecast)
        if matured:
            self._write_snapshot()

    def _censor(self, forecast: ShortHorizonForecast, reason: str) -> None:
        forecast.status = "censored"
        forecast.censored_reason = reason
        forecast.scored = False
        self._pending.pop(forecast.forecast_id, None)
        self._forecasts[forecast.forecast_id] = forecast
        self.counts["forecasts_censored"] += 1
        self._append_event("outcome", forecast)

    @staticmethod
    def _ledger_forecast(forecast: ShortHorizonForecast, event: str) -> Dict[str, Any]:
        if event == "forecast":
            return {
                "forecast_id": forecast.forecast_id,
                "schema": forecast.schema,
                "status": forecast.status,
                "symbol": forecast.symbol,
                "issued_at": forecast.issued_at,
                "target_at": forecast.target_at,
                "horizon_seconds": forecast.horizon_seconds,
                "baseline_price": forecast.baseline_price,
                "sources": forecast.sources,
                "source_count": forecast.source_count,
                "dispersion_bps": forecast.dispersion_bps,
                "spread_bps": forecast.spread_bps,
                "cross_venue_coherence": forecast.cross_venue_coherence,
                "raw_probability_up": forecast.raw_probability_up,
                "calibrated_probability_up": forecast.calibrated_probability_up,
                "probability_up": forecast.probability_up,
                "direction": forecast.direction,
                "calibration_status": forecast.calibration_status,
                "expected_price": forecast.expected_price,
                "expected_return_bps": forecast.expected_return_bps,
                "features": forecast.features,
                "model_version": forecast.model_version,
            }
        return {
            "forecast_id": forecast.forecast_id,
            "status": forecast.status,
            "symbol": forecast.symbol,
            "outcome_at": forecast.outcome_at,
            "outcome_price": forecast.outcome_price,
            "outcome_return_bps": forecast.outcome_return_bps,
            "outcome_direction": forecast.outcome_direction,
            "label_up": forecast.label_up,
            "direction_correct": forecast.direction_correct,
            "scored": forecast.scored,
            "censored_reason": forecast.censored_reason,
        }

    def _append_event(self, event: str, forecast: ShortHorizonForecast) -> None:
        if self.ledger_path is None:
            return
        payload = {
            "schema": EVENT_SCHEMA,
            "event": event,
            "recorded_at": _finite(self.clock()),
            "forecast": self._ledger_forecast(forecast, event),
        }
        try:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            with self.ledger_path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(_json_safe(payload), sort_keys=True, allow_nan=False) + "\n")
        except Exception as exc:
            logger.warning("short-horizon ledger append failed: %s", type(exc).__name__)

    def _write_snapshot(self, *, force: bool = False) -> None:
        if self.snapshot_path is None:
            return
        now = _finite(self.clock())
        if (
            not force
            and self._last_snapshot_at is not None
            and now - self._last_snapshot_at < self.snapshot_min_interval_seconds
        ):
            return
        try:
            self.snapshot_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.snapshot_path.with_suffix(self.snapshot_path.suffix + ".tmp")
            temporary.write_text(
                json.dumps(_json_safe(self.snapshot()), sort_keys=True, allow_nan=False) + "\n",
                encoding="utf-8",
            )
            os.replace(temporary, self.snapshot_path)
            self._last_snapshot_at = now
        except Exception as exc:
            logger.warning("short-horizon snapshot write failed: %s", type(exc).__name__)
