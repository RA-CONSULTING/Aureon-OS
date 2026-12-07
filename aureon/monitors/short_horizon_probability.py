#!/usr/bin/env python3
"""Run the live multi-venue 20-second HNC forecast and calibration ledger."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Sequence

from aureon.data_feeds.unified_ws_feed import UnifiedWSFeed
from aureon.evaluation.short_horizon_calibration import (
    LogisticCalibrator,
    build_calibration_receipt,
    load_ledger_records,
    render_markdown,
)
from aureon.strategies.short_horizon_forecast import (
    LEDGER_PATH,
    SNAPSHOT_PATH,
    ShortHorizonForecastService,
)

logger = logging.getLogger("aureon.monitors.short_horizon_probability")

ASSET_UNIVERSE = (
    "BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "AVAX", "DOT", "ATOM", "NEAR",
    "APT", "SUI", "ARB", "OP", "POL", "TON", "RENDER", "UNI", "AAVE", "LINK",
    "FET", "INJ", "WLD", "DOGE", "SHIB", "PEPE", "BONK", "WIF", "LTC", "XLM",
    "TRX", "HBAR",
)
DEFAULT_SYMBOLS = tuple(f"{asset}/USD" for asset in ASSET_UNIVERSE)
CALIBRATION_JSON = "state/short_horizon/calibration.json"
CALIBRATION_MD = "state/short_horizon/calibration.md"
CALIBRATOR_PATH = "state/short_horizon/calibrator.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Live 20-second HNC forecast monitor")
    parser.add_argument("--symbols", nargs="+", default=None)
    parser.add_argument("--horizon", type=float, default=20.0)
    parser.add_argument("--issue-interval", type=float, default=10.0)
    parser.add_argument("--consensus-interval", type=float, default=0.5)
    parser.add_argument("--tick-max-age", type=float, default=15.0)
    parser.add_argument("--maturity-max-age", type=float, default=3.0)
    parser.add_argument("--maturity-tolerance", type=float, default=1.5)
    parser.add_argument("--min-sources", type=int, default=1)
    parser.add_argument("--ledger", default=LEDGER_PATH)
    parser.add_argument("--snapshot", default=SNAPSHOT_PATH)
    parser.add_argument("--calibrator", default=CALIBRATOR_PATH)
    parser.add_argument("--calibration-json", default=CALIBRATION_JSON)
    parser.add_argument("--calibration-md", default=CALIBRATION_MD)
    parser.add_argument("--refit-interval", type=float, default=1800.0)
    parser.add_argument("--min-calibration", type=int, default=100)
    parser.add_argument("--min-validation", type=int, default=50)
    parser.add_argument("--min-holdout", type=int, default=50)
    parser.add_argument("--report-interval", type=float, default=60.0)
    parser.add_argument("--ledger-max-mb", type=float, default=256.0)
    parser.add_argument("--keep-ledger-records", type=int, default=100_000)
    parser.add_argument("--duration", type=float, default=0.0)
    parser.add_argument("--no-binance", action="store_true")
    parser.add_argument("--kraken", action="store_true")
    parser.add_argument("--no-kraken", action="store_true")
    parser.add_argument("--no-coinbase", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    return parser


def _load_calibrator(path: str) -> LogisticCalibrator | None:
    if not path or not Path(path).exists():
        return None
    try:
        return LogisticCalibrator.load(path)
    except Exception as exc:
        logger.warning("calibrator not loaded: %s", type(exc).__name__)
        return None


def _trim_ledger(path: str, max_mb: float, keep_records: int) -> None:
    if max_mb <= 0.0 or keep_records <= 0:
        return
    ledger = Path(path)
    if not ledger.exists() or ledger.stat().st_size <= max_mb * 1024.0 * 1024.0:
        return
    records = load_ledger_records(ledger)
    keep = records[-keep_records:]
    temporary = ledger.with_suffix(ledger.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        for record in keep:
            event = (
                "outcome"
                if record.get("status") in {"matured", "censored"}
                else "forecast"
            )
            handle.write(
                json.dumps(
                    {"schema": "aureon.short-horizon.event.v1", "event": event, "forecast": record},
                    sort_keys=True,
                    allow_nan=False,
                )
                + "\n"
            )
    temporary.replace(ledger)
    logger.warning("ledger rotated to %d records at %s", len(keep), ledger)


def _refit(service: ShortHorizonForecastService, args: argparse.Namespace) -> None:
    try:
        report = build_calibration_receipt(
            args.ledger,
            horizon_seconds=args.horizon,
            min_calibration_samples=args.min_calibration,
            min_validation_samples=args.min_validation,
            min_holdout_samples=args.min_holdout,
            evidence_tag="measured",
            generated_at=time.time(),
        )
        json_path = Path(args.calibration_json)
        md_path = Path(args.calibration_md)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        md_path.write_text(render_markdown(report), encoding="utf-8")
        calibrator_payload = report.get("calibrator")
        deployed = bool(report.get("deployable_calibrator"))
        if calibrator_payload and deployed:
            calibrator = LogisticCalibrator.from_dict(calibrator_payload)
            calibrator.save(args.calibrator)
            service.calibrator = calibrator
        logger.info(
            "calibration refit verdict=%s status=%s skill=%s deployed=%s counts=%s",
            report.get("verdict"),
            report.get("calibration_status"),
            report.get("skill_status"),
            deployed,
            report.get("counts"),
        )
    except Exception as exc:
        logger.warning("calibration refit failed: %s", type(exc).__name__)


def _summary(service: ShortHorizonForecastService) -> dict:
    payload = service.snapshot()
    compact = []
    for item in payload["items"]:
        forecast = item.get("forecast") or {}
        compact.append(
            {
                "symbol": item["symbol"],
                "status": item["status"],
                "issued_at": forecast.get("issued_at"),
                "target_at": forecast.get("target_at"),
                "raw_probability_up": forecast.get("raw_probability_up"),
                "calibrated_probability_up": forecast.get("calibrated_probability_up"),
                "probability_up": forecast.get("probability_up"),
                "direction": forecast.get("direction"),
                "source_count": forecast.get("source_count"),
                "calibration_status": forecast.get("calibration_status"),
            }
        )
    return {
        "counts": payload["counts"],
        "rejections": payload["rejections"],
        "items": compact,
    }


async def run(args: argparse.Namespace) -> int:
    symbols = tuple(args.symbols) if args.symbols else DEFAULT_SYMBOLS
    service = ShortHorizonForecastService(
        symbols=symbols,
        horizon_seconds=args.horizon,
        issue_interval_seconds=args.issue_interval,
        consensus_interval_seconds=args.consensus_interval,
        tick_max_age_seconds=args.tick_max_age,
        maturity_max_age_seconds=args.maturity_max_age,
        maturity_tolerance_seconds=args.maturity_tolerance,
        min_sources=args.min_sources,
        calibrator=_load_calibrator(args.calibrator),
        ledger_path=args.ledger,
        snapshot_path=args.snapshot,
    )
    feed = UnifiedWSFeed(
        enable_binance=not args.no_binance,
        enable_kraken=bool(args.kraken and not args.no_kraken),
        enable_capital=False,
        enable_coinbase=not args.no_coinbase,
        enable_coingecko=False,
    )
    feed.on_tick(service.ingest_tick)
    await feed.start(symbols=list(symbols))
    service.write_snapshot()
    started = time.monotonic()
    last_refit = started
    logger.info("predicting %d assets every %.1fs", len(symbols), args.issue_interval)
    try:
        while True:
            await asyncio.sleep(max(0.5, float(args.report_interval)))
            now = time.monotonic()
            _trim_ledger(args.ledger, args.ledger_max_mb, args.keep_ledger_records)
            if args.refit_interval > 0.0 and now - last_refit >= args.refit_interval:
                _refit(service, args)
                last_refit = now
            service.expire(time.time())
            service.write_snapshot()
            if not args.quiet:
                print(json.dumps(_summary(service), sort_keys=True), flush=True)
            if args.duration > 0.0 and now - started >= args.duration:
                break
    except asyncio.CancelledError:
        pass
    finally:
        await feed.stop()
        service.write_snapshot()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    for path in (
        args.ledger,
        args.snapshot,
        args.calibrator,
        args.calibration_json,
        args.calibration_md,
    ):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
