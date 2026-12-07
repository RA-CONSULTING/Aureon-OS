"""Chronological calibration and validation for twenty-second forecasts."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence

import numpy as np

from aureon.evidence.metrics import auroc, auroc_interval, wilson_interval

CALIBRATOR_SCHEMA = "aureon.short-horizon.calibrator.v1"
RECEIPT_SCHEMA = "aureon.short-horizon.calibration.v1"
FEATURE_NAMES = (
    "raw_edge",
    "momentum_per_sec",
    "imbalance",
    "spread_bps",
    "dispersion_bps",
    "cross_venue_coherence",
    "ret_1s_bps",
    "ret_5s_bps",
    "ret_20s_bps",
    "vol_5s_bps",
    "source_count",
)


def _finite(value: Any, default: float = 0.0) -> float:
    if value is None or isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return number if math.isfinite(number) else default


def _clip_probability(value: float) -> float:
    return min(1.0 - 1e-12, max(1e-12, float(value)))


def _sigmoid(values: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(values, -60.0, 60.0)))


class LogisticCalibrator:
    def __init__(
        self,
        *,
        feature_names: Sequence[str] = FEATURE_NAMES,
        l2: float = 0.1,
        learning_rate: float = 0.5,
        iterations: int = 4000,
    ) -> None:
        self.feature_names = tuple(str(name) for name in feature_names)
        self.l2 = float(l2)
        self.learning_rate = float(learning_rate)
        self.iterations = int(iterations)
        self.means = np.zeros(len(self.feature_names), dtype=float)
        self.scales = np.ones(len(self.feature_names), dtype=float)
        self.coefficients = np.zeros(len(self.feature_names), dtype=float)
        self.intercept = 0.0
        self.metadata: Dict[str, Any] = {
            "status": "unfitted",
            "calibrated": False,
            "sample_count": 0,
        }

    def _row(self, features: Mapping[str, Any]) -> np.ndarray:
        return np.array(
            [_finite(features.get(name)) for name in self.feature_names],
            dtype=float,
        )

    def _matrix(self, rows: Iterable[Mapping[str, Any]]) -> np.ndarray:
        values = [self._row(row) for row in rows]
        if not values:
            return np.zeros((0, len(self.feature_names)), dtype=float)
        return np.vstack(values)

    def fit(
        self,
        features: Sequence[Mapping[str, Any]],
        labels: Sequence[float],
        *,
        metadata: Mapping[str, Any] | None = None,
    ) -> LogisticCalibrator:
        if len(features) != len(labels):
            raise ValueError("features and labels differ in length")
        if len(features) < 2:
            raise ValueError("calibration needs at least two samples")
        y = np.array([float(value) for value in labels], dtype=float)
        if not np.isfinite(y).all() or not np.isin(y, [0.0, 1.0]).all():
            raise ValueError("labels must be zero or one")
        if float(y.mean()) in (0.0, 1.0):
            raise ValueError("calibration needs both outcome classes")
        x = self._matrix(features)
        self.means = x.mean(axis=0)
        scales = x.std(axis=0)
        self.scales = np.where(scales > 1e-9, scales, 1.0)
        z = (x - self.means) / self.scales
        weights = np.zeros(z.shape[1], dtype=float)
        intercept = math.log(float(y.mean()) / float(1.0 - y.mean()))
        count = float(len(y))
        for _ in range(self.iterations):
            probabilities = _sigmoid(z @ weights + intercept)
            residual = probabilities - y
            gradient = (z.T @ residual) / count + (self.l2 / count) * weights
            intercept_gradient = float(residual.mean())
            weights -= self.learning_rate * gradient
            intercept -= self.learning_rate * intercept_gradient
        self.coefficients = weights
        self.intercept = float(intercept)
        self.metadata = {
            "status": "fitted",
            "calibrated": True,
            "sample_count": int(len(y)),
            "positive_rate": float(y.mean()),
            "feature_names": list(self.feature_names),
            "l2": self.l2,
            "learning_rate": self.learning_rate,
            "iterations": self.iterations,
        }
        if metadata:
            self.metadata.update({str(key): value for key, value in metadata.items()})
        return self

    def predict_proba(self, features: Mapping[str, Any]) -> float:
        if self.metadata.get("status") != "fitted":
            raise ValueError("calibrator is not fitted")
        row = self._row(features)
        standardized = (row - self.means) / self.scales
        return float(_sigmoid(np.array([standardized @ self.coefficients + self.intercept]))[0])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": CALIBRATOR_SCHEMA,
            "feature_names": list(self.feature_names),
            "means": [float(value) for value in self.means],
            "scales": [float(value) for value in self.scales],
            "coefficients": [float(value) for value in self.coefficients],
            "intercept": float(self.intercept),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> LogisticCalibrator:
        if payload.get("schema") != CALIBRATOR_SCHEMA:
            raise ValueError("unsupported calibrator schema")
        feature_names = tuple(str(name) for name in payload.get("feature_names") or ())
        if not feature_names:
            raise ValueError("calibrator feature_names are required")
        calibrator = cls(feature_names=feature_names)
        calibrator.means = np.array([float(value) for value in payload["means"]], dtype=float)
        calibrator.scales = np.array([float(value) for value in payload["scales"]], dtype=float)
        calibrator.coefficients = np.array(
            [float(value) for value in payload["coefficients"]], dtype=float
        )
        calibrator.intercept = float(payload["intercept"])
        calibrator.metadata = dict(payload.get("metadata") or {})
        if len(calibrator.means) != len(feature_names):
            raise ValueError("calibrator mean count does not match feature_names")
        if len(calibrator.scales) != len(feature_names):
            raise ValueError("calibrator scale count does not match feature_names")
        if len(calibrator.coefficients) != len(feature_names):
            raise ValueError("calibrator coefficient count does not match feature_names")
        return calibrator

    def save(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(
            json.dumps(self.to_dict(), sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(target)

    @classmethod
    def load(cls, path: str | Path) -> LogisticCalibrator:
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def load_ledger_records(path: str | Path) -> List[Dict[str, Any]]:
    records: Dict[str, Dict[str, Any]] = {}
    ledger = Path(path)
    if not ledger.exists():
        return []
    with ledger.open("r", encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            try:
                event = json.loads(text)
            except (TypeError, ValueError, json.JSONDecodeError):
                continue
            if not isinstance(event, dict):
                continue
            forecast = event.get("forecast")
            if not isinstance(forecast, dict):
                continue
            forecast_id = str(forecast.get("forecast_id") or "")
            if not forecast_id:
                continue
            records[forecast_id] = {**records.get(forecast_id, {}), **forecast}
    return sorted(records.values(), key=lambda record: _finite(record.get("issued_at")))


def _matured(records: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    return [
        dict(record)
        for record in records
        if record.get("status") == "matured"
        and record.get("label_up") in (0.0, 1.0)
        and _finite(record.get("issued_at")) > 0.0
    ]


def chronological_split(
    records: Sequence[Mapping[str, Any]],
    *,
    calibration_fraction: float = 0.5,
    validation_fraction: float = 0.25,
    purge_seconds: float = 20.0,
) -> Dict[str, Any]:
    ordered = sorted(
        (dict(record) for record in records),
        key=lambda record: _finite(record.get("issued_at")),
    )
    total = len(ordered)
    if total < 3:
        return {
            "calibration": [],
            "validation": [],
            "holdout": [],
            "purged": 0,
            "total": total,
            "cutoffs": {},
        }
    if not 0.0 < calibration_fraction < 1.0:
        raise ValueError("calibration_fraction must be in (0, 1)")
    if not 0.0 < validation_fraction < 1.0 - calibration_fraction:
        raise ValueError("validation_fraction leaves no holdout")
    calibration_end_index = max(1, min(total - 2, int(total * calibration_fraction)))
    validation_end_index = max(
        calibration_end_index + 1,
        min(total - 1, int(total * (calibration_fraction + validation_fraction))),
    )
    calibration = ordered[:calibration_end_index]
    validation_pool = ordered[calibration_end_index:validation_end_index]
    holdout_pool = ordered[validation_end_index:]
    t1 = _finite(calibration[-1].get("issued_at"))
    t2 = _finite(ordered[validation_end_index - 1].get("issued_at"))
    validation = [
        record
        for record in validation_pool
        if _finite(record.get("issued_at")) >= t1 + purge_seconds
    ]
    holdout = [
        record
        for record in holdout_pool
        if _finite(record.get("issued_at")) >= t2 + purge_seconds
    ]
    return {
        "calibration": calibration,
        "validation": validation,
        "holdout": holdout,
        "purged": len(validation_pool) - len(validation) + len(holdout_pool) - len(holdout),
        "total": total,
        "cutoffs": {
            "calibration_end": t1,
            "validation_end": t2,
            "purge_seconds": purge_seconds,
        },
    }


def _labels(records: Sequence[Mapping[str, Any]]) -> np.ndarray:
    return np.array([float(record["label_up"]) for record in records], dtype=float)


def _probabilities(records: Sequence[Mapping[str, Any]], key: str) -> np.ndarray:
    return np.array(
        [_clip_probability(_finite(record.get(key), 0.5)) for record in records],
        dtype=float,
    )


def _reliability(
    labels: np.ndarray, probabilities: np.ndarray, bins: int = 10
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    if len(labels) == 0:
        return rows
    edges = np.linspace(0.0, 1.0, bins + 1)
    for index in range(bins):
        low = float(edges[index])
        high = float(edges[index + 1])
        if index == bins - 1:
            mask = (probabilities >= low) & (probabilities <= high)
        else:
            mask = (probabilities >= low) & (probabilities < high)
        count = int(mask.sum())
        if count == 0:
            continue
        rows.append(
            {
                "lower": low,
                "upper": high,
                "count": count,
                "mean_predicted": float(probabilities[mask].mean()),
                "observed_rate": float(labels[mask].mean()),
            }
        )
    return rows


def evaluate_probabilities(
    records: Sequence[Mapping[str, Any]], probability_key: str
) -> Dict[str, Any]:
    usable = [
        record
        for record in records
        if record.get("label_up") in (0.0, 1.0)
        and record.get(probability_key) is not None
    ]
    if not usable:
        return {
            "samples": 0,
            "brier": None,
            "log_loss": None,
            "accuracy": None,
            "accuracy_ci95": None,
            "auroc": None,
            "auroc_ci95": None,
            "reliability": [],
            "expected_calibration_error": None,
            "positive_rate": None,
        }
    labels = _labels(usable)
    probabilities = _probabilities(usable, probability_key)
    predictions = (probabilities >= 0.5).astype(float)
    correct = int((predictions == labels).sum())
    brier = float(np.mean((probabilities - labels) ** 2))
    log_loss = float(
        -np.mean(labels * np.log(probabilities) + (1.0 - labels) * np.log(1.0 - probabilities))
    )
    positives = [float(value) for value, label in zip(probabilities, labels, strict=True) if label == 1.0]
    negatives = [float(value) for value, label in zip(probabilities, labels, strict=True) if label == 0.0]
    auc = auroc(positives, negatives)
    reliability = _reliability(labels, probabilities)
    ece = sum(
        row["count"] / len(labels) * abs(row["mean_predicted"] - row["observed_rate"])
        for row in reliability
    )
    return {
        "samples": int(len(labels)),
        "positives": int(labels.sum()),
        "negatives": int(len(labels) - labels.sum()),
        "positive_rate": float(labels.mean()),
        "brier": brier,
        "log_loss": log_loss,
        "accuracy": correct / len(labels),
        "accuracy_ci95": wilson_interval(correct, len(labels)),
        "auroc": auc,
        "auroc_ci95": auroc_interval(auc, int(labels.sum()), int(len(labels) - labels.sum())),
        "reliability": reliability,
        "expected_calibration_error": float(ece),
    }


def _block_bootstrap(
    records: Sequence[Mapping[str, Any]],
    *,
    left_key: str,
    right_key: str,
    metric: str,
    block_length: int = 20,
    samples: int = 400,
    seed: int = 20261207,
) -> List[float] | None:
    usable = [
        record
        for record in records
        if record.get("label_up") in (0.0, 1.0)
        and record.get(left_key) is not None
        and record.get(right_key) is not None
    ]
    if len(usable) < max(10, block_length * 2):
        return None
    labels = _labels(usable)
    left = _probabilities(usable, left_key)
    right = _probabilities(usable, right_key)
    rng = np.random.default_rng(seed)
    block_count = int(math.ceil(len(usable) / block_length))
    deltas: List[float] = []
    for _ in range(samples):
        starts = rng.integers(0, len(usable), size=block_count)
        indices = np.concatenate(
            [np.arange(start, min(start + block_length, len(usable))) for start in starts]
        )[: len(usable)]
        if metric == "brier":
            left_value = float(np.mean((left[indices] - labels[indices]) ** 2))
            right_value = float(np.mean((right[indices] - labels[indices]) ** 2))
        elif metric == "log_loss":
            left_value = float(
                -np.mean(
                    labels[indices] * np.log(left[indices])
                    + (1.0 - labels[indices]) * np.log(1.0 - left[indices])
                )
            )
            right_value = float(
                -np.mean(
                    labels[indices] * np.log(right[indices])
                    + (1.0 - labels[indices]) * np.log(1.0 - right[indices])
                )
            )
        else:
            raise ValueError("unsupported bootstrap metric")
        deltas.append(left_value - right_value)
    return [float(np.percentile(deltas, 2.5)), float(np.percentile(deltas, 97.5))]


def build_calibration_receipt(
    ledger_path: str | Path,
    *,
    horizon_seconds: float = 20.0,
    calibration_fraction: float = 0.5,
    validation_fraction: float = 0.25,
    min_calibration_samples: int = 100,
    min_validation_samples: int = 50,
    min_holdout_samples: int = 50,
    seed: int = 20261207,
    evidence_tag: str = "measured",
    generated_at: float | None = None,
) -> Dict[str, Any]:
    records = load_ledger_records(ledger_path)
    matured = _matured(records)
    split = chronological_split(
        matured,
        calibration_fraction=calibration_fraction,
        validation_fraction=validation_fraction,
        purge_seconds=float(horizon_seconds),
    )
    counts = {
        "ledger_records": len(records),
        "matured_scored": len(matured),
        "calibration": len(split["calibration"]),
        "validation": len(split["validation"]),
        "holdout": len(split["holdout"]),
        "purged": split["purged"],
        "censored": sum(
            1 for record in records if record.get("status") == "censored"
        ),
    }
    report: Dict[str, Any] = {
        "schema": RECEIPT_SCHEMA,
        "evidence_tag": evidence_tag,
        "generated_at": generated_at,
        "horizon_seconds": float(horizon_seconds),
        "counts": counts,
        "split_cutoffs": split["cutoffs"],
        "verdict": "hold_insufficient_matured_forecasts",
        "calibration_status": "hold",
        "skill_status": "hold",
        "deployable_calibrator": False,
        "calibrator": None,
        "metrics": {},
        "live_trading": False,
        "orders_placed": False,
        "release_boundary": "HOLD",
    }
    requirements = {
        "calibration": min_calibration_samples,
        "validation": min_validation_samples,
        "holdout": min_holdout_samples,
    }
    shortfall = {
        name: {"have": counts[name], "need": need}
        for name, need in requirements.items()
        if counts[name] < need
    }
    if shortfall:
        report["shortfall"] = shortfall
        report["reason"] = (
            "Matured prospective forecasts must accumulate before calibration and "
            "chronological validation can be claimed."
        )
        return report

    calibrator = LogisticCalibrator().fit(
        [record["features"] for record in split["calibration"]],
        [record["label_up"] for record in split["calibration"]],
        metadata={
            "symbols": sorted(
                {str(record.get("symbol")) for record in split["calibration"]}
            ),
            "horizon_seconds": float(horizon_seconds),
        },
    )
    for partition in ("validation", "holdout"):
        for record in split[partition]:
            record["calibrated_probability_up"] = calibrator.predict_proba(record["features"])

    raw_validation = evaluate_probabilities(split["validation"], "raw_probability_up")
    calibrated_validation = evaluate_probabilities(
        split["validation"], "calibrated_probability_up"
    )
    raw_holdout = evaluate_probabilities(split["holdout"], "raw_probability_up")
    calibrated_holdout = evaluate_probabilities(
        split["holdout"], "calibrated_probability_up"
    )
    base_rate = float(_labels(split["calibration"]).mean())
    for record in split["validation"] + split["holdout"]:
        record["base_rate_probability_up"] = base_rate
    base_validation = evaluate_probabilities(split["validation"], "base_rate_probability_up")
    base_holdout = evaluate_probabilities(split["holdout"], "base_rate_probability_up")

    report["metrics"] = {
        "validation": {
            "raw": raw_validation,
            "calibrated": calibrated_validation,
            "base_rate": base_validation,
        },
        "holdout": {
            "raw": raw_holdout,
            "calibrated": calibrated_holdout,
            "base_rate": base_holdout,
        },
        "calibrated_minus_raw": {
            "validation_brier_delta": (
                None
                if calibrated_validation["brier"] is None or raw_validation["brier"] is None
                else calibrated_validation["brier"] - raw_validation["brier"]
            ),
            "holdout_brier_delta": (
                None
                if calibrated_holdout["brier"] is None or raw_holdout["brier"] is None
                else calibrated_holdout["brier"] - raw_holdout["brier"]
            ),
            "holdout_brier_delta_ci95": _block_bootstrap(
                split["holdout"],
                left_key="calibrated_probability_up",
                right_key="raw_probability_up",
                metric="brier",
                block_length=max(2, int(round(float(horizon_seconds)))),
                seed=seed,
            ),
        },
    }
    holdout_auc_ci = calibrated_holdout.get("auroc_ci95")
    if holdout_auc_ci and holdout_auc_ci[0] > 0.5:
        report["skill_status"] = "edge_measured_on_holdout"
    else:
        report["skill_status"] = "no_edge_established_on_holdout"
    ece = calibrated_holdout.get("expected_calibration_error")
    report["calibration_status"] = (
        "calibrated"
        if ece is not None and ece <= 0.05
        else "miscalibrated"
    )
    report["verdict"] = "calibration_measured_on_chronological_holdout"
    holdout_delta = report["metrics"]["calibrated_minus_raw"]["holdout_brier_delta"]
    report["deployable_calibrator"] = bool(
        report["calibration_status"] == "calibrated"
        and holdout_delta is not None
        and holdout_delta <= 0.0
    )
    report["calibrator"] = calibrator.to_dict()
    report["calibrator"]["metadata"]["fit_seed"] = int(seed)
    report["calibrator"]["metadata"]["status"] = "fitted"
    report["calibrator"]["metadata"]["calibrated"] = True
    return report


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# 20-second HNC forecast calibration",
        "",
        f"- Schema: `{report.get('schema')}`",
        f"- Evidence: `{report.get('evidence_tag')}`",
        f"- Horizon: {report.get('horizon_seconds')} seconds",
        f"- Verdict: **{report.get('verdict')}**",
        f"- Calibration: **{report.get('calibration_status')}**",
        f"- Skill: **{report.get('skill_status')}**",
        f"- Deployable calibrator: **{report.get('deployable_calibrator')}**",
        f"- Live trading: {report.get('live_trading')}",
        f"- Orders placed: {report.get('orders_placed')}",
        "",
        "## Counts",
        "",
    ]
    counts = report.get("counts") or {}
    for key in sorted(counts):
        lines.append(f"- {key}: {counts[key]}")
    if report.get("shortfall"):
        lines.extend(["", "## Shortfall", ""])
        for key, value in report["shortfall"].items():
            lines.append(f"- {key}: {value['have']} / {value['need']}")
    metrics = report.get("metrics") or {}
    for partition in ("validation", "holdout"):
        block = metrics.get(partition)
        if not block:
            continue
        lines.extend(["", f"## {partition.title()}", ""])
        lines.append("| model | samples | brier | log loss | accuracy | AUROC | ECE |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        for model in ("raw", "calibrated", "base_rate"):
            values = block.get(model) or {}
            lines.append(
                "| {model} | {samples} | {brier} | {log_loss} | {accuracy} | {auc} | {ece} |".format(
                    model=model,
                    samples=values.get("samples"),
                    brier=_format(values.get("brier")),
                    log_loss=_format(values.get("log_loss")),
                    accuracy=_format(values.get("accuracy")),
                    auc=_format(values.get("auroc")),
                    ece=_format(values.get("expected_calibration_error")),
                )
            )
    lines.extend(
        [
            "",
            "Calibration uses chronological calibration and holdout partitions with a",
            "purge gap of one forecast horizon. Overlapping forecasts are not independent",
            "samples; the receipt includes a moving-block bootstrap interval. No trading",
            "authority is granted by this report.",
            "",
        ]
    )
    return "\n".join(lines)


def _format(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.4f}"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Calibrate and validate 20-second forecasts")
    parser.add_argument("--ledger", default="state/short_horizon/forecasts.jsonl")
    parser.add_argument("--horizon", type=float, default=20.0)
    parser.add_argument("--min-calibration", type=int, default=100)
    parser.add_argument("--min-validation", type=int, default=50)
    parser.add_argument("--min-holdout", type=int, default=50)
    parser.add_argument("--out-json", default="reports/measured/short_horizon_calibration.json")
    parser.add_argument("--out-md", default="reports/measured/short_horizon_calibration.md")
    parser.add_argument("--calibrator-out", default="state/short_horizon/calibrator.json")
    parser.add_argument("--evidence-tag", default="measured")
    args = parser.parse_args(list(argv) if argv is not None else None)
    report = build_calibration_receipt(
        args.ledger,
        horizon_seconds=args.horizon,
        min_calibration_samples=args.min_calibration,
        min_validation_samples=args.min_validation,
        min_holdout_samples=args.min_holdout,
        evidence_tag=args.evidence_tag,
    )
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    out_md.write_text(render_markdown(report), encoding="utf-8")
    if report.get("calibrator"):
        LogisticCalibrator.from_dict(report["calibrator"]).save(args.calibrator_out)
    print(json.dumps({"verdict": report["verdict"], "counts": report["counts"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
