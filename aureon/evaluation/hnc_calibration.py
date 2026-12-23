"""Measured HNC parameter calibration for the live Master-Equation engine.

Runs the repo's real fitter (`aureon.observer.fitter.fit_full`) over the merged
live trace (rotated + active `state/hnc_live_trace.jsonl*`), with a chronological
train/holdout split and the documented stability-island policy:

    alpha, g, beta, tau = fit on the training window (tau grid search)
    beta is clamped into the documented stable island [0.6, 1.1] (never publish a
    chaotic regime); the raw fit is recorded alongside
    holdout: R^2 and RMSE on the unseen tail (burn-in dropped, no leakage)
    install only when holdout R^2 > 0 and RMSE < holdout std (beats predicting the mean)

Writes the fitted parameters to BOTH loader paths:
    state/hnc_fitted_params.json              (root daemon / status / proof)
    aureon_fusion/state/hnc_fitted_params.json (fusion hnc_core organ)
and a receipt pair reports/measured/hnc_calibration.{json,md}.

This module calibrates by validation; it never tunes safety thresholds (Queen
veto, Auris bands, QGITA gates) and places no orders.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

from aureon.core import hnc_params
from aureon.observer import fitter

SCHEMA = "aureon.hnc-calibration.v1"
REPORT_STEM = "hnc_calibration"
DEFAULT_SOURCES = (
    "state/hnc_live_trace.jsonl.2",
    "state/hnc_live_trace.jsonl.1",
    "state/hnc_live_trace.jsonl",
)
STABLE_BETA = (0.60, 0.92)
MIN_ACTIVE_ALPHA = 0.05
MAX_ACTIVE_ALPHA = 1.50
G_DAMPED_BOUNDS = (0.10, 4.0)
DRIFT_SATURATION_MEDIAN_THRESHOLD = 20.0
MAX_STEADY_STATE_TANH = 0.985
DEFAULT_DELTA_T = 5


def _default_root(root: Path | None) -> Path:
    if root is not None:
        return Path(root)
    return Path(__file__).resolve().parents[2]


def _git(root: Path) -> dict[str, Any]:
    def run(args: list[str]) -> str:
        try:
            completed = subprocess.run(
                ["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30
            )
            return completed.stdout.strip()
        except Exception:
            return ""

    return {
        "head": run(["rev-parse", "HEAD"]),
        "dirty": bool(run(["status", "--porcelain"])),
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_merged_trace(root: Path, sources: tuple[str, ...] | list[str]) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Load all trace rotations, dedupe by step, order chronologically."""
    rows: dict[int, float] = {}
    provenance: list[dict[str, Any]] = []
    for name in sources:
        path = root / name
        if not path.is_file():
            provenance.append({"path": name, "present": False})
            continue
        before = len(rows)
        count = 0
        skipped = 0
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                    step = int(row.get("step"))
                    lam = float(row["lambda_t"])
                except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                    skipped += 1
                    continue
                rows[step] = lam
                count += 1
        provenance.append(
            {
                "path": name,
                "present": True,
                "rows_read": count,
                "rows_new": len(rows) - before,
                "skipped": skipped,
                "sha256": _sha256(path),
            }
        )
    ordered_steps = sorted(rows)
    values = np.array([rows[step] for step in ordered_steps], dtype=float)
    provenance.append(
        {
            "merged_samples": int(values.size),
            "step_min": ordered_steps[0] if ordered_steps else None,
            "step_max": ordered_steps[-1] if ordered_steps else None,
        }
    )
    return values, provenance


def holdout_metrics(values: np.ndarray, alpha: float, g: float, beta: float, tau: int, delta_t: int) -> dict[str, float]:
    """R^2/RMSE of alpha*tanh(g*roll_dt) + beta*x(t-tau) on the given sequence (no train leakage)."""
    arr = np.asarray(values, dtype=float)
    n = arr.size
    if n < delta_t + tau + 10:
        return {"r_squared": float("nan"), "rmse": float("nan"), "std": float("nan"), "n": float(n)}
    cs = np.cumsum(arr, dtype=float)
    cs[delta_t:] = cs[delta_t:] - cs[:-delta_t]
    rolled_full = cs[delta_t - 1:] / float(delta_t)
    start = max(delta_t - 1, tau)
    targets = arr[start:]
    rolled = rolled_full[start - (delta_t - 1):]
    lag = arr[start - tau: n - tau]
    if not (len(targets) == len(rolled) == len(lag)):
        return {"r_squared": float("nan"), "rmse": float("nan"), "std": float("nan"), "n": 0.0}
    pred = alpha * np.tanh(g * rolled) + beta * lag
    ss_res = float(np.sum((targets - pred) ** 2))
    ss_tot = float(np.sum((targets - targets.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    rmse = float(np.sqrt(ss_res / len(targets)))
    return {"r_squared": round(r2, 6), "rmse": round(rmse, 6), "std": round(float(np.std(targets)), 6), "n": float(len(targets))}


def _fit_damped_full(
    train: np.ndarray,
    *,
    delta_t: int,
    tau_candidates: tuple[int, ...] = fitter.TAU_CANDIDATES,
    max_g: float | None = None,
) -> tuple[float, float, float, int, float]:
    """Fit α·tanh(g·Λ̄_Δt) + β·Λ(t-τ) strictly inside the damped stability island."""
    from scipy.optimize import curve_fit

    arr = np.asarray(train, dtype=float)
    n = arr.size
    if n < fitter.MIN_SAMPLES:
        raise ValueError(f"need at least {fitter.MIN_SAMPLES} samples, got {n}")
    dt = max(1, int(delta_t))
    cs = np.cumsum(arr, dtype=float)
    cs[dt:] = cs[dt:] - cs[:-dt]
    rolled_full = cs[dt - 1 :] / float(dt)

    best: tuple[float, float, float, int, float] | None = None
    g_upper = max(G_DAMPED_BOUNDS[0] + 1e-4, float(max_g)) if max_g is not None else G_DAMPED_BOUNDS[1]
    lower = [MIN_ACTIVE_ALPHA, G_DAMPED_BOUNDS[0], STABLE_BETA[0]]
    upper = [MAX_ACTIVE_ALPHA, min(G_DAMPED_BOUNDS[1], g_upper), STABLE_BETA[1]]
    for tau in tau_candidates:
        if tau < 1 or tau >= n - dt:
            continue
        start = max(dt - 1, tau)
        targets = arr[start:]
        rolled = rolled_full[start - (dt - 1) :]
        lag = arr[start - tau : n - tau]
        if not (len(targets) == len(rolled) == len(lag)) or len(targets) < fitter.MIN_SAMPLES // 2:
            continue

        def _model(_x: np.ndarray, alpha: float, g: float, beta: float, _r=rolled, _l=lag) -> np.ndarray:
            return alpha * np.tanh(g * _r) + beta * _l

        x_dummy = np.arange(len(targets), dtype=float)
        g_init = min(0.80, 0.5 * (lower[1] + upper[1]))
        try:
            popt, _ = curve_fit(
                _model,
                x_dummy,
                targets,
                p0=[0.35, g_init, 0.80],
                bounds=(lower, upper),
                maxfev=6000,
            )
        except Exception:
            continue
        alpha, g, beta = float(popt[0]), float(popt[1]), float(popt[2])
        pred = _model(x_dummy, alpha, g, beta)
        ss_res = float(np.sum((targets - pred) ** 2))
        ss_tot = float(np.sum((targets - targets.mean()) ** 2))
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        if best is None or r2 > best[4]:
            best = (alpha, g, beta, int(tau), r2)

    if best is None:
        raise RuntimeError("no tau candidate produced a valid damped fit")
    return best


def simulate_damped_equilibrium(
    alpha: float,
    g: float,
    beta: float,
    tau: int,
    delta_t: int,
    *,
    substrate_mean: float = 0.34,
    steps: int = 400,
) -> dict[str, float]:
    """Check steady-state Λ(t) boundedness and observer tanh(g·Λ̄) nonsaturation."""
    import math as _math

    freqs = (7.83, 14.3, 20.8, 33.8, 528.0, 963.0)
    weights = (0.25, 0.15, 0.10, 0.05, 0.30, 0.15)
    hist = [0.5] * max(30, int(tau) + int(delta_t) + 5)
    dt = max(1, int(delta_t))
    lag_tau = max(1, int(tau))
    obs_vals: list[float] = []
    for step in range(1, steps + 1):
        hsum = sum(w * _math.sin(2.0 * _math.pi * (f / 1000.0) * step) for f, w in zip(freqs, weights))
        sub = 0.5 * hsum + substrate_mean
        lavg = sum(hist[-dt:]) / float(dt)
        obs_resp = _math.tanh(g * lavg)
        lam = sub + alpha * obs_resp + beta * hist[-lag_tau]
        hist.append(lam)
        if step > steps - 60:
            obs_vals.append(abs(obs_resp))
    tail = np.asarray(hist[-60:], dtype=float)
    return {
        "lambda_mean": round(float(np.mean(tail)), 6),
        "lambda_std": round(float(np.std(tail)), 6),
        "lambda_max": round(float(np.max(np.abs(tail))), 6),
        "observer_tanh_mean": round(float(np.mean(obs_vals)), 6),
        "observer_tanh_max": round(float(np.max(obs_vals)), 6),
    }


def evaluate_hnc_calibration(
    root: Path | None = None,
    *,
    sources: tuple[str, ...] | list[str] = DEFAULT_SOURCES,
    train_fraction: float = 0.7,
    delta_t: int = DEFAULT_DELTA_T,
    dry_run: bool = False,
    write: bool = True,
) -> dict[str, Any]:
    root_path = _default_root(root)
    values, provenance = load_merged_trace(root_path, list(sources))
    if values.size < fitter.MIN_SAMPLES:
        raise RuntimeError(f"trace_too_short:{values.size}<{fitter.MIN_SAMPLES}")

    split = max(fitter.MIN_SAMPLES, int(values.size * train_fraction))
    split = min(split, values.size - 10)
    train_raw = values[:split]
    holdout_raw = values[split:]

    # Detect drift-saturated unit-root traces (e.g. legacy β=1.0 runaway Λ ≈ 14,130 where tanh ≡ 1.0).
    # Detrend strictly using training-window slope/intercept so there is zero future holdout leakage.
    median_abs = float(np.median(np.abs(train_raw)))
    trace_drift_saturated = median_abs > DRIFT_SATURATION_MEDIAN_THRESHOLD
    drift_slope = 0.0
    drift_intercept = 0.0
    if trace_drift_saturated:
        t_train = np.arange(train_raw.size, dtype=float)
        t_hold = np.arange(train_raw.size, values.size, dtype=float)
        slope_f, intercept_f = np.polyfit(t_train, train_raw, 1)
        drift_slope = float(slope_f)
        drift_intercept = float(intercept_f)
        train = train_raw - (drift_slope * t_train + drift_intercept)
        holdout = holdout_raw - (drift_slope * t_hold + drift_intercept)
    else:
        train = train_raw
        holdout = holdout_raw

    raw = fitter.fit_full(train, delta_t=delta_t)
    raw_alpha, raw_g, raw_beta, raw_tau, raw_r2_train = raw

    # Strictly damped stability-island fit (β ∈ [0.60, 0.92], α >= 0.05)
    damped_alpha, damped_g, damped_beta, tau_best, r2_train = _fit_damped_full(
        train, delta_t=delta_t
    )
    beta_clamped = float(min(max(damped_beta, STABLE_BETA[0]), STABLE_BETA[1]))
    eq_check = simulate_damped_equilibrium(damped_alpha, damped_g, beta_clamped, tau_best, delta_t)
    # If fitted g would saturate the equilibrium observer tanh(g*Λ*) >= 0.985, re-fit with
    # physically nonsaturated g ceiling (tanh(1.8) ≈ 0.947) so the observer stays responsive.
    if eq_check["observer_tanh_max"] >= MAX_STEADY_STATE_TANH and eq_check["lambda_max"] > 0.0:
        g_cap = max(G_DAMPED_BOUNDS[0], 1.8 / max(1.0, eq_check["lambda_max"]))
        damped_alpha, damped_g, damped_beta, tau_best, r2_train = _fit_damped_full(
            train, delta_t=delta_t, max_g=g_cap
        )
        beta_clamped = float(min(max(damped_beta, STABLE_BETA[0]), STABLE_BETA[1]))
        eq_check = simulate_damped_equilibrium(damped_alpha, damped_g, beta_clamped, tau_best, delta_t)
    beta_clamp_applied = abs(beta_clamped - raw_beta) > 1e-6 or trace_drift_saturated

    before = hnc_params.HNCParams()
    baseline_beta_eval = float(min(max(before.beta, STABLE_BETA[0]), STABLE_BETA[1]))
    baseline_defaults_unstable = not (STABLE_BETA[0] <= before.beta <= STABLE_BETA[1])
    baseline_holdout = holdout_metrics(
        holdout,
        before.alpha,
        before.g,
        baseline_beta_eval if baseline_defaults_unstable else before.beta,
        before.tau,
        before.delta_t,
    )
    fitted_holdout_raw = holdout_metrics(holdout, raw_alpha, raw_g, raw_beta, raw_tau, delta_t)
    fitted_holdout = holdout_metrics(holdout, damped_alpha, damped_g, beta_clamped, tau_best, delta_t)

    acceptance = {
        "holdout_beats_mean": fitted_holdout["r_squared"] > 0.0,
        "holdout_rmse_below_std": fitted_holdout["rmse"] < fitted_holdout["std"],
        "beta_within_stability_island": STABLE_BETA[0] <= beta_clamped <= STABLE_BETA[1],
        "observer_active_not_saturated": (
            damped_alpha >= MIN_ACTIVE_ALPHA and eq_check["observer_tanh_max"] < MAX_STEADY_STATE_TANH
        ),
        # Quality guard: never install a damped fit that predicts worse than damped defaults.
        "holdout_not_worse_than_defaults": fitted_holdout["r_squared"] >= baseline_holdout["r_squared"],
    }
    status = "pass" if all(acceptance.values()) else "hold"

    commands = {
        "calibrate": "python -m aureon.evaluation.hnc_calibration",
        "rollback": "delete state/hnc_fitted_params.json and aureon_fusion/state/hnc_fitted_params.json, then restart hnc_live_daemon + hnc_core",
        "after_proof": "python -m aureon.observer.benchmark --duration 300 --tag after-fitted",
    }

    fitted_at = int(datetime.now(UTC).timestamp())
    fit_mode_tag = "damped_detrended_full" if trace_drift_saturated else "damped_full"
    fitted_from = (
        f"trace:{','.join(sources)};samples:{int(values.size)};split:{split};"
        f"mode:{fit_mode_tag};delta_t:{delta_t};tau:{tau_best};beta_policy:damped_{STABLE_BETA[0]}_{STABLE_BETA[1]};"
        f"holdout_r2:{fitted_holdout['r_squared']}"
    )

    installed = False
    if status == "pass" and not dry_run:
        payload = {
            "alpha": round(damped_alpha, 6),
            "g": round(damped_g, 6),
            "beta": round(beta_clamped, 6),
            "tau": int(tau_best),
            "delta_t": int(delta_t),
            "fitted_at": fitted_at,
            "fitted_from": fitted_from,
            "r_squared": round(float(r2_train), 6),
        }
        for rel in ("state/hnc_fitted_params.json", "aureon_fusion/state/hnc_fitted_params.json"):
            target = root_path / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_suffix(".json.tmp")
            temporary.write_text(json.dumps(payload, indent=1), encoding="utf-8")
            temporary.replace(target)
        installed = True

    report: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "status": status,
        "dry_run": dry_run,
        "installed": installed,
        "trace": provenance,
        "split": {"train": int(train.size), "holdout": int(holdout.size), "train_fraction": train_fraction},
        "fit": {
            "mode": fit_mode_tag,
            "trace_drift_saturated": trace_drift_saturated,
            "train_drift_slope_per_step": round(drift_slope, 6),
            "delta_t": delta_t,
            "tau_candidates": list(fitter.TAU_CANDIDATES),
            "alpha_bounds": [MIN_ACTIVE_ALPHA, MAX_ACTIVE_ALPHA],
            "g_bounds": list(G_DAMPED_BOUNDS),
            "beta_bounds": list(STABLE_BETA),
            "raw": {
                "alpha": round(raw_alpha, 6),
                "g": round(raw_g, 6),
                "beta": round(raw_beta, 6),
                "tau": int(raw_tau),
                "train_r_squared": round(float(raw_r2_train), 6),
            },
            "installed_params": {
                "alpha": round(damped_alpha, 6),
                "g": round(damped_g, 6),
                "beta": round(beta_clamped, 6),
                "tau": int(tau_best),
                "delta_t": int(delta_t),
            },
            "equilibrium_check": eq_check,
            "beta_clamped": beta_clamp_applied,
            "beta_policy": f"damped_stability_island_{STABLE_BETA[0]}_{STABLE_BETA[1]}",
        },
        "holdout": {
            "baseline_defaults": baseline_holdout,
            "fitted_raw_beta": fitted_holdout_raw,
            "fitted_clamped_beta": fitted_holdout,
        },
        "acceptance": acceptance,
        "commands": commands,
        "git": _git(root_path),
        "claim_boundary": (
            "Fit of the live LambdaEngine master equation on the recorded live trace; "
            "holdout metrics are out-of-sample on the chronological tail. Safety "
            "thresholds (Queen veto, Auris bands, QGITA gates) were not tuned."
        ),
    }

    try:
        from aureon.core.aureon_thought_bus import think

        think(
            {"status": status, "installed": installed, "holdout_r2": fitted_holdout["r_squared"], "beta": beta_clamped},
            topic="obsidian_wave.hnc_calibration",
            source="obsidian_wave",
        )
    except Exception:
        pass

    if write:
        reports_dir = root_path / "reports" / "measured"
        reports_dir.mkdir(parents=True, exist_ok=True)
        (reports_dir / f"{REPORT_STEM}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (reports_dir / f"{REPORT_STEM}.md").write_text(render_hnc_calibration_markdown(report), encoding="utf-8")
        report["written"] = {
            "json": str(reports_dir / f"{REPORT_STEM}.json"),
            "md": str(reports_dir / f"{REPORT_STEM}.md"),
        }
    return report


def render_hnc_calibration_markdown(report: dict[str, Any]) -> str:
    fit = report["fit"]
    hold = report["holdout"]
    lines = [f"# HNC Parameter Calibration ({report['schema']})", ""]
    lines.append(f"Generated: `{report['generated_utc']}` · **status: `{report['status']}`** · installed: `{report['installed']}`")
    lines.append("")
    lines.append("## Trace")
    lines.append("")
    for row in report["trace"]:
        if row.get("present"):
            lines.append(f"- `{row['path']}` — {row['rows_read']} rows ({row['rows_new']} new), sha256 `{row['sha256'][:16]}…`")
        elif row.get("merged_samples") is not None:
            lines.append(f"- merged: {row['merged_samples']} samples, steps {row.get('step_min')}..{row.get('step_max')}")
        else:
            lines.append(f"- `{row['path']}` — absent")
    lines.append("")
    lines.append(f"Split: train {report['split']['train']} / holdout {report['split']['holdout']} (chronological)")
    lines.append("")
    lines.append("## Fit")
    lines.append("")
    raw = fit["raw"]
    inst = fit["installed_params"]
    lines.append(f"- raw: α={raw['alpha']} g={raw['g']} β={raw['beta']} τ={raw['tau']} · train R²={raw['train_r_squared']}")
    lines.append(f"- installed: α={inst['alpha']} g={inst['g']} β={inst['beta']} τ={inst['tau']} Δt={inst['delta_t']}"
                 + (" (β clamped into stability island)" if fit["beta_clamped"] else ""))
    lines.append("")
    lines.append("## Holdout (unseen tail)")
    lines.append("")
    lines.append("| Params | R² | RMSE | std |")
    lines.append("|---|---|---|---|")
    for name, m in (("defaults", hold["baseline_defaults"]), ("fitted (raw β)", hold["fitted_raw_beta"]), ("fitted (clamped β)", hold["fitted_clamped_beta"])):
        lines.append(f"| {name} | {m['r_squared']} | {m['rmse']} | {m['std']} |")
    lines.append("")
    lines.append("## Acceptance")
    lines.append("")
    for name, ok in report["acceptance"].items():
        lines.append(f"- [{'x' if ok else ' '}] {name}")
    lines.append("")
    lines.append("## Commands")
    lines.append("")
    for name, cmd in report["commands"].items():
        lines.append(f"- {name}: `{cmd}`")
    lines.append("")
    lines.append("## Claim boundary")
    lines.append("")
    lines.append(report["claim_boundary"])
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    dry_run = "--dry-run" in argv
    write = "--no-write" not in argv
    report = evaluate_hnc_calibration(dry_run=dry_run, write=write)
    if report.get("written"):
        print(f"wrote {report['written']['json']}")
        print(f"wrote {report['written']['md']}")
    print(f"status: {report['status']} installed: {report['installed']}")
    print(f"raw:      alpha={report['fit']['raw']['alpha']} g={report['fit']['raw']['g']} beta={report['fit']['raw']['beta']} tau={report['fit']['raw']['tau']} train R2={report['fit']['raw']['train_r_squared']}")
    print(f"holdout:  defaults R2={report['holdout']['baseline_defaults']['r_squared']} -> fitted R2={report['holdout']['fitted_clamped_beta']['r_squared']}")
    for name, ok in report["acceptance"].items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
