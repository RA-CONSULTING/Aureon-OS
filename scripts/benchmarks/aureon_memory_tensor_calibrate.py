#!/usr/bin/env python3
"""Calibrate the isolated HNC phi-squared tensor without using the final seed."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

os.environ["AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS"] = "1"
os.environ["AUREON_AUDIT_MODE"] = "1"
os.environ["AUREON_ACTIVATE_ON_IMPORT"] = "0"
os.environ.pop("AUREON_QUEEN_REPAIR_ROOT", None)
os.environ.pop("AUREON_REDIS_URL", None)

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aureon.evaluation.memory_research import (  # noqa: E402
    MAX_LOGICAL_BYTES,
    MIB,
    PHI_INVERSE_SQUARED,
    ResearchProtocol,
    SafetyError,
    collect_preflight,
)
from scripts.benchmarks.aureon_memory_research import _fresh_runs, _report_from_runs  # noqa: E402


def calibration_score(memory_change: float, throughput_change: float) -> float:
    """Worst margin against the preregistered memory and throughput gates."""
    return min(-memory_change - 0.05, throughput_change + 0.05)


def candidate_grid() -> list[dict]:
    candidates = []
    for horizon in (3, 8):
        for gain in (0.9, 1.0, 1.1):
            for chunk_kib in (16, 64):
                candidates.append({
                    "name": f"h{horizon:02d}-g{gain:.2f}-c{chunk_kib:02d}",
                    "tensor_horizon": horizon,
                    "tensor_gain": gain,
                    "tensor_max_cache_entries": 32,
                    "tensor_max_chunk_bytes": chunk_kib * 1024,
                    "tensor_max_workers": 2,
                })
    return candidates


def temporal_candidate_grid() -> list[dict]:
    candidates = []
    for horizon in (8, 21):
        for gain in (0.9, 1.0):
            candidates.append({
                "name": f"h{horizon:02d}-g{gain:.2f}-c64",
                "tensor_horizon": horizon,
                "tensor_gain": gain,
                "tensor_max_cache_entries": 32,
                "tensor_max_chunk_bytes": 64 * 1024,
                "tensor_max_workers": 2,
            })
    return candidates

def online_candidate_grid() -> list[dict]:
    candidates = []
    for horizon in (8, 21):
        for dwell in (5, 10):
            candidates.append({
                "name": f"h{horizon:02d}-d{dwell:02d}-online",
                "tensor_horizon": horizon,
                "tensor_gain": 1.0,
                "tensor_max_cache_entries": 32,
                "tensor_max_chunk_bytes": 64 * 1024,
                "tensor_max_workers": 2,
                "online_calibration_dwell_windows": dwell,
            })
    return candidates

def swarm_candidate_grid() -> list[dict]:
    candidates = []
    for alpha in (0.2, 0.3):
        for eta in (1.0, 1.5):
            candidates.append({
                "name": f"a{alpha:.2f}-e{eta:.2f}-swarm",
                "swarm_agent_alpha": alpha,
                "swarm_agent_eta": eta,
            })
    return candidates

def _write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _summary(report: dict, candidate: dict, raw_path: Path) -> dict:
    analysis = report["analysis"]
    binary_envelope = report["protocol"]["research_variant"] == "hnc_closed_loop_swarm"
    if binary_envelope:
        memory = analysis["binary_envelope"]["memory"]
        throughput = analysis["binary_envelope"]["throughput_bytes_per_second"]
    else:
        memory = analysis["memory"]
        throughput = analysis["throughput_bytes_per_second"]
    complete = (
        analysis["complete_valid_blocks"] == report["protocol"]["blocks"]
        and not analysis["correctness_errors"]
        and all(run["quality_valid"] for run in report["runs"])
        and memory.get("mean") is not None
        and throughput.get("mean") is not None
    )
    summary = {
        "name": candidate["name"],
        "config": {key: value for key, value in candidate.items() if key != "name"},
        "raw_report": str(raw_path.relative_to(ROOT)),
        "eligible": complete,
        "valid_blocks": analysis["complete_valid_blocks"],
        "quality_valid_runs": sum(run["quality_valid"] for run in report["runs"]),
        "run_count": len(report["runs"]),
        "correctness_errors": analysis["correctness_errors"],
        "comparison": "binary_envelope" if binary_envelope else "research_minus_reactive",
        "substrate_goal_passed": analysis.get("substrate_goal_passed", False),
    }
    if complete:
        memory_change = memory["mean"] / memory["control_mean"]
        throughput_change = throughput["mean"] / throughput["control_mean"]
        summary.update({
            "memory_candidate_mean": memory["candidate_mean"],
            "memory_control_mean": memory["control_mean"],
            "memory_change_fraction": memory_change,
            "throughput_candidate_mean": throughput["candidate_mean"],
            "throughput_control_mean": throughput["control_mean"],
            "throughput_change_fraction": throughput_change,
            "score": calibration_score(memory_change, throughput_change),
        })
    return summary


def _run_candidate(
    candidate: dict,
    *,
    research_variant: str,
    seed: int,
    blocks: int,
    read_mib: float,
    stage: str,
    raw_dir: Path,
    temporal: bool,
) -> dict:
    config = {key: value for key, value in candidate.items() if key != "name"}
    protocol = ResearchProtocol(
        mode="deterministic",
        profile="pilot",
        seed=seed,
        logical_size_bytes=MAX_LOGICAL_BYTES,
        read_bytes=int(read_mib * MIB),
        windows=128 if temporal else 20,
        blocks=blocks,
        warmup_units=32,
        controller_warmup_windows=100 if temporal else 0,
        controller_warmup_read_bytes=int(read_mib * MIB / 4) if temporal else 0,
        timeout_s=240.0,
        research_variant=research_variant,
        **config,
    )
    preflight = collect_preflight(protocol, ROOT, include_firmware=False)
    if not preflight["safe"]:
        raise SafetyError(f"calibration preflight failed for {candidate['name']}: {preflight['reasons']}")
    report = _report_from_runs(protocol, preflight, _fresh_runs(protocol, ROOT))
    raw_path = raw_dir / f"{stage}-{seed}-{candidate['name']}.json"
    _write(raw_path, report)
    return _summary(report, candidate, raw_path)


def _ranked(candidates: list[dict]) -> list[dict]:
    eligible = [candidate for candidate in candidates if candidate["eligible"]]
    return sorted(eligible, key=lambda candidate: (-candidate["score"], candidate["name"]))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--research-variant",
        choices=[
            "hnc_phi2_tensor",
            "hnc_legacy_druid",
            "hnc_legacy_druid_online",
            "hnc_closed_loop_swarm",
        ],
        default="hnc_phi2_tensor",
    )
    parser.add_argument("--train-seed", type=int)
    parser.add_argument("--validation-seed", type=int)
    parser.add_argument("--reserved-seed", type=int)
    parser.add_argument("--blocks", type=int, default=2)
    parser.add_argument("--read-mib", type=float, default=16.0)
    parser.add_argument("--top", type=int)
    parser.add_argument("--temporal", action="store_true", help="use 100 warmup and 128 measured HNC decisions")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--raw-dir", type=Path)
    args = parser.parse_args(argv)
    online = args.research_variant == "hnc_legacy_druid_online"
    swarm = args.research_variant == "hnc_closed_loop_swarm"
    temporal = args.temporal or online or swarm
    legacy = args.research_variant in {"hnc_legacy_druid", "hnc_legacy_druid_online"}
    if args.temporal and not (legacy or swarm):
        parser.error("temporal calibration requires a legacy Druid or closed-loop swarm variant")
    if swarm:
        stem = "closed_loop_swarm"
    elif online:
        stem = "legacy_druid_online"
    else:
        stem = "legacy_druid_temporal" if temporal else ("legacy_druid" if legacy else "phi2")
    if swarm:
        default_seeds = (20261208, 20261209, 20261210)
    elif online:
        default_seeds = (20261204, 20261205, 20261206)
    elif temporal:
        default_seeds = (20261201, 20261202, 20261203)
    else:
        default_seeds = (20261127, 20261128, 20261129) if legacy else (20261123, 20261124, 20261126)
    train_seed = args.train_seed if args.train_seed is not None else default_seeds[0]
    validation_seed = args.validation_seed if args.validation_seed is not None else default_seeds[1]
    reserved_seed = args.reserved_seed if args.reserved_seed is not None else default_seeds[2]
    output = args.output or ROOT / f"reports/research/aureon_memory_{stem}_calibration.json"
    raw_dir = args.raw_dir or ROOT / f"reports/research/{stem}_calibration"
    if len({train_seed, validation_seed, reserved_seed}) != 3:
        parser.error("training, validation, and reserved seeds must be distinct")
    top = args.top if args.top is not None else (2 if temporal else 3)
    if not 1 <= args.blocks <= 10 or not 1 <= top <= 3 or not 0 < args.read_mib <= 64:
        parser.error("use 1-10 blocks, top 1-3, and reads no greater than 64 MiB")

    grid = (
        swarm_candidate_grid()
        if swarm
        else online_candidate_grid()
        if online
        else temporal_candidate_grid()
        if temporal
        else candidate_grid()
    )
    if args.dry_run:
        protocol = ResearchProtocol(
            research_variant=args.research_variant,
            windows=128 if temporal else 20,
            controller_warmup_windows=100 if temporal else 0,
            controller_warmup_read_bytes=MIB if temporal else 0,
        )
        print(json.dumps({
            "candidates": grid,
            "seeds": {"training": train_seed, "validation": validation_seed, "reserved": reserved_seed},
            "temporal": {
                "enabled": temporal,
                "warmup_windows": 100 if temporal else 0,
                "measurement_windows": 128 if temporal else 20,
            },
            "preflight": collect_preflight(protocol, ROOT),
        }, indent=2))
        return 0

    training = [
        _run_candidate(
            candidate,
            research_variant=args.research_variant,
            seed=train_seed,
            blocks=args.blocks,
            read_mib=args.read_mib,
            stage="train",
            raw_dir=raw_dir,
            temporal=temporal,
        )
        for candidate in grid
    ]
    shortlisted = _ranked(training)[:top]
    if not shortlisted:
        raise SafetyError("no calibration candidate completed valid paired blocks")
    selected_names = {candidate["name"] for candidate in shortlisted}
    grid_by_name = {candidate["name"]: candidate for candidate in grid}
    validation = [
        _run_candidate(
            grid_by_name[candidate["name"]],
            research_variant=args.research_variant,
            seed=validation_seed,
            blocks=args.blocks,
            read_mib=args.read_mib,
            stage="validation",
            raw_dir=raw_dir,
            temporal=temporal,
        )
        for candidate in shortlisted
    ]
    validated = _ranked(validation)
    if not validated:
        raise SafetyError("all shortlisted candidates failed validation")
    selected = validated[0]
    selected_config = grid_by_name[selected["name"]]
    result = {
        "schema_version": "aureon-memory-phi2-calibration-v1",
        "created_utc": datetime.now(UTC).isoformat(),
        "claim_state": "HOLD",
        "integration_gate": "HOLD",
        "research_variant": args.research_variant,
        "temporal_protocol": {
            "enabled": temporal,
            "warmup_windows": 100 if temporal else 0,
            "measurement_windows": 128 if temporal else 20,
            "state_reset_between_phases": False,
        },
        "online_calibration": {
            "enabled": online,
            "gain_offsets": (-0.5, -0.25, 0.0, 0.25, 0.5),
            "throughput_floor": 0.95,
            "freeze_at_measurement": True,
            "selection_rule": "minimum mean memory among throughput-eligible gains",
        },
        "closed_loop_swarm": {
            "enabled": swarm,
            "lambda_readings": 6,
            "swarm_agents": 2,
            "actions": ["grow", "hold", "shrink"],
            "neutral_hold_vector": True,
            "closed_loop_realize": True,
            "selection_comparison": "binary_envelope" if swarm else None,
        },
        "kernel": {
            "enabled": args.research_variant != "hnc_closed_loop_swarm",
            "equation": "Theta_n = sum_k w_k Phi_(n-k)",
            "weights": "w_k = phi^(-2k), normalized over available history",
            "phi_inverse_squared": PHI_INVERSE_SQUARED,
            "provenance": "new bounded benchmark research choice; not supplied by the HNC paper",
        },
        "selection_rule": "maximize min(memory_improvement - 0.05, throughput_change + 0.05)",
        "selection_control": "binary_envelope" if swarm else "reactive",
        "seeds": {
            "training": train_seed,
            "validation": validation_seed,
            "reserved_final": reserved_seed,
        },
        "training": training,
        "validation": validation,
        "shortlisted": sorted(selected_names),
        "selected": selected_config,
        "selected_validation_score": selected["score"],
        "reserved_final_protocol": {
            "seed": reserved_seed,
            "blocks": 10,
            "read_bytes": 64 * MIB,
            "windows": 128 if temporal else 20,
            "controller_warmup_windows": 100 if temporal else 0,
            "controller_warmup_read_bytes": 16 * MIB if temporal else 0,
            "online_calibration_dwell_windows": selected_config.get("online_calibration_dwell_windows"),
            "swarm_agent_alpha": selected_config.get("swarm_agent_alpha"),
            "swarm_agent_eta": selected_config.get("swarm_agent_eta"),
            "logical_size_bytes": MAX_LOGICAL_BYTES,
            "fresh_processes": True,
            "executed_by_this_script": False,
        },
    }
    if legacy:
        result["legacy_druid_mapping"] = {
            "hnc_beta": 0.25,
            "coherence_shutdown": 0.35,
            "coherence_target": 0.945,
            "tensor_input": "hnc_lambda",
            "provenance": "new scheduler mapping using fixed EPAS/Druid HNC constants",
        }
    _write(output, result)
    print(json.dumps({
        "calibration_report": str(output),
        "selected": selected_config,
        "selected_validation_score": selected["score"],
        "reserved_final_seed": reserved_seed,
        "final_seed_executed": False,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
