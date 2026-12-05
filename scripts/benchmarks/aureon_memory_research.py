#!/usr/bin/env python3
"""Run the isolated Aureon memory research benchmark."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

# These flags must precede every Aureon import. They affect this benchmark
# process only and prevent import-time runtime activation or shared-state I/O.
os.environ["AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS"] = "1"
os.environ["AUREON_AUDIT_MODE"] = "1"
os.environ["AUREON_ACTIVATE_ON_IMPORT"] = "0"
os.environ.pop("AUREON_QUEEN_REPAIR_ROOT", None)
os.environ.pop("AUREON_REDIS_URL", None)

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aureon.evaluation.memory_research import (  # noqa: E402
    GIB,
    MIB,
    SCHEMA_VERSION,
    MemoryBounds,
    ProcessTreeGuard,
    ResearchProtocol,
    SafetyError,
    ScheduledSegment,
    SegmentResult,
    WindowsBLEPublisher,
    analyse_segments,
    collect_preflight,
    execute_segment,
    generate_block_schedule,
    make_controller,
    run_experiment,
)


def _protocol(args: argparse.Namespace) -> ResearchProtocol:
    protocol = ResearchProtocol.for_profile(args.profile, mode=args.mode)
    values = protocol.to_dict()
    if args.logical_gib is not None:
        values["logical_size_bytes"] = int(args.logical_gib * GIB)
    if args.read_mib is not None:
        values["read_bytes"] = int(args.read_mib * MIB)
    if args.blocks is not None:
        values["blocks"] = args.blocks
    if args.windows is not None:
        values["windows"] = args.windows
    if args.controller_warmup_windows is not None:
        values["controller_warmup_windows"] = args.controller_warmup_windows
    if args.controller_warmup_read_mib is not None:
        values["controller_warmup_read_bytes"] = int(args.controller_warmup_read_mib * MIB)
    if args.seed is not None:
        values["seed"] = args.seed
    values["research_variant"] = args.research_variant
    if args.tensor_gain is not None:
        values["tensor_gain"] = args.tensor_gain
    if args.tensor_horizon is not None:
        values["tensor_horizon"] = args.tensor_horizon
    if args.tensor_max_cache is not None:
        values["tensor_max_cache_entries"] = args.tensor_max_cache
    if args.tensor_max_chunk_kib is not None:
        values["tensor_max_chunk_bytes"] = args.tensor_max_chunk_kib * 1024
    if args.tensor_max_workers is not None:
        values["tensor_max_workers"] = args.tensor_max_workers
    if args.online_calibration_dwell_windows is not None:
        values["online_calibration_dwell_windows"] = args.online_calibration_dwell_windows
    if args.swarm_agent_alpha is not None:
        values["swarm_agent_alpha"] = args.swarm_agent_alpha
    if args.swarm_agent_eta is not None:
        values["swarm_agent_eta"] = args.swarm_agent_eta
    return ResearchProtocol(**values)


def _dump(value: object) -> str:
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))


def _worker(path: Path) -> int:
    payload = json.loads(path.read_text(encoding="utf-8"))
    protocol = ResearchProtocol(**payload["protocol"])
    segment = ScheduledSegment.from_dict(payload["segment"])
    with ProcessTreeGuard() as guard:
        runtime_name = payload.get("runtime_session")
        if runtime_name == "windows_ble_publisher":
            runtime_session = WindowsBLEPublisher(guard)
        elif runtime_name is None:
            runtime_session = None
        else:
            raise SafetyError(f"unsupported worker runtime session: {runtime_name}")
        with tempfile.TemporaryDirectory(prefix="aureon-memory-worker-") as temporary:
            bounds = MemoryBounds()
            controller = make_controller(
                segment.arm, bounds, Path(temporary) / "new-hnc-state.json", protocol
            )
            result = execute_segment(
                protocol,
                segment,
                bounds,
                controller,
                disk_path=Path(payload["disk_path"]),
                runtime_session=runtime_session,
                radio_condition=payload.get("radio_condition", "not_applicable"),
            )
    print(_dump(result.to_dict()))
    return 0 if result.quality_valid else 1


def _fresh_runs(
    protocol: ResearchProtocol,
    disk_path: Path,
    *,
    segments: list[ScheduledSegment] | None = None,
    runtime_session: str | None = None,
    radio_condition: str = "not_applicable",
    settle_s: float = 0.0,
) -> list[SegmentResult]:
    results: list[SegmentResult] = []
    schedule = segments if segments is not None else generate_block_schedule(protocol.blocks, protocol.seed)
    with tempfile.TemporaryDirectory(prefix="aureon-memory-orchestrator-") as temporary:
        for segment in schedule:
            config_path = Path(temporary) / f"{segment.run_id}.json"
            config_path.write_text(
                _dump({
                    "protocol": protocol.to_dict(),
                    "segment": segment.to_dict(),
                    "disk_path": str(disk_path),
                    "runtime_session": runtime_session,
                    "radio_condition": radio_condition,
                }),
                encoding="utf-8",
            )
            with ProcessTreeGuard() as guard:
                process = guard.popen(
                    [sys.executable, str(Path(__file__).resolve()), "--worker", str(config_path)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                try:
                    stdout, stderr = process.communicate(timeout=protocol.timeout_s + 30)
                except subprocess.TimeoutExpired as exc:
                    raise SafetyError(f"fresh worker timed out for {segment.run_id}") from exc
            if not stdout.strip():
                raise RuntimeError(f"fresh worker returned no result for {segment.run_id}: {stderr[-500:]}")
            try:
                result = SegmentResult.from_dict(json.loads(stdout.strip().splitlines()[-1]))
            except (json.JSONDecodeError, TypeError) as exc:
                raise RuntimeError(f"invalid fresh worker result for {segment.run_id}: {stderr[-500:]}") from exc
            results.append(result)
            if settle_s:
                time.sleep(settle_s)
    return results


def _report_from_runs(protocol: ResearchProtocol, preflight: dict, runs: list[SegmentResult]) -> dict:
    labels = ["measured_local", "exploratory" if protocol.profile == "pilot" else "controlled_single_host"]
    if protocol.mode == "deterministic":
        labels.insert(0, "synthetic")
    return {
        "schema_version": SCHEMA_VERSION,
        "protocol": protocol.to_dict(),
        "evidence_labels": labels,
        "claim_boundary": (
            "The namespace is sparse and synthetic. Measured local memory telemetry does not show "
            "that physical RAM increased or that a 4 TiB store was materialized."
        ),
        "integration_gate": "HOLD",
        "preflight": preflight,
        "runs": [run.to_dict() for run in runs],
        "analysis": analyse_segments(runs, protocol),
    }


def _check_deterministic_gate(path: Path) -> None:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SafetyError("deterministic gate report cannot be read") from exc
    if report.get("schema_version") != SCHEMA_VERSION:
        raise SafetyError("deterministic gate report has the wrong schema")
    if report.get("protocol", {}).get("mode") != "deterministic":
        raise SafetyError("live BLE requires a deterministic gate report")
    runs = report.get("runs", [])
    if not runs or any(not run.get("quality_valid") for run in runs):
        raise SafetyError("deterministic gate contains an invalid or incomplete run")
    if report.get("analysis", {}).get("correctness_errors"):
        raise SafetyError("deterministic gate contains correctness errors")


def _run_live(protocol: ResearchProtocol, disk_path: Path, gate_path: Path) -> dict:
    _check_deterministic_gate(gate_path)
    preflight = collect_preflight(protocol, disk_path)
    if not preflight["safe"]:
        raise SafetyError("; ".join(preflight["reasons"]))
    if preflight["ac_online"] is not True:
        raise SafetyError("live BLE RAM runs require verifiable AC power")
    # The publisher belongs to the fresh worker, not this orchestrator. Worker
    # telemetry therefore includes the complete owned BLE process tree without
    # carrying imports, allocators, or model state between controller arms.
    runs = _fresh_runs(
        protocol,
        disk_path,
        runtime_session="windows_ble_publisher",
        radio_condition="active",
        settle_s=1.0,
    )
    # A radio-off reference is contextual only; it is not mixed into the paired
    # active-radio controller comparison.
    fixed = next(s for s in generate_block_schedule(1, protocol.seed) if s.arm == "fixed")
    off_segment = ScheduledSegment.from_dict({**fixed.to_dict(), "run_id": "radio-off-reference"})
    off = _fresh_runs(protocol, disk_path, segments=[off_segment], radio_condition="off")[0]
    report = _report_from_runs(protocol, preflight, runs)
    report["evidence_labels"] = ["measured_local", "exploratory"]
    report["radio_off_reference"] = off.to_dict()
    report["live_ble_note"] = (
        "The WinRT publisher confirms startup only. No independent advertisement observer is "
        "available in this repository, so cadence-dependent quality gates remain invalid."
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["deterministic", "live-ble"], default="deterministic")
    parser.add_argument("--profile", choices=["pilot", "confirmation"], default="pilot")
    parser.add_argument("--dry-run", action="store_true", help="collect preflight without running workload")
    parser.add_argument("--logical-gib", type=float, help="sparse logical namespace size in GiB, max 4096")
    parser.add_argument("--read-mib", type=float, help="actual generated reads per arm in MiB")
    parser.add_argument("--blocks", type=int)
    parser.add_argument("--windows", type=int)
    parser.add_argument("--controller-warmup-windows", type=int)
    parser.add_argument("--controller-warmup-read-mib", type=float)
    parser.add_argument("--seed", type=int)
    parser.add_argument(
        "--research-variant",
        choices=[
            "hnc_auris_qgita",
            "hnc_phi2_tensor",
            "hnc_legacy_druid",
            "hnc_legacy_druid_online",
            "hnc_closed_loop_swarm",
        ],
        default="hnc_auris_qgita",
    )
    parser.add_argument("--tensor-gain", type=float)
    parser.add_argument("--tensor-horizon", type=int)
    parser.add_argument("--tensor-max-cache", type=int)
    parser.add_argument("--tensor-max-chunk-kib", type=int)
    parser.add_argument("--tensor-max-workers", type=int)
    parser.add_argument("--online-calibration-dwell-windows", type=int)
    parser.add_argument("--swarm-agent-alpha", type=float)
    parser.add_argument("--swarm-agent-eta", type=float)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--deterministic-report", type=Path, help="required valid deterministic gate for live BLE")
    parser.add_argument("--no-fresh-process", action="store_true", help="keep confirmation segments in this process")
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker is not None:
        return _worker(args.worker)
    try:
        protocol = _protocol(args)
        disk_path = ROOT
        if args.dry_run:
            preflight = collect_preflight(protocol, disk_path)
            print(json.dumps({"mode": protocol.mode, "profile": protocol.profile, "preflight": preflight}, indent=2))
            return 0 if preflight["safe"] else 2
        if protocol.mode == "live-ble":
            if args.deterministic_report is None:
                raise SafetyError("--deterministic-report is required for live BLE")
            report = _run_live(protocol, disk_path, args.deterministic_report)
        elif protocol.profile == "confirmation" and not args.no_fresh_process:
            preflight = collect_preflight(protocol, disk_path)
            if not preflight["safe"]:
                raise SafetyError("; ".join(preflight["reasons"]))
            report = _report_from_runs(protocol, preflight, _fresh_runs(protocol, disk_path))
        else:
            report = run_experiment(protocol, disk_path=disk_path)
        output = args.output
        if output is None:
            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
            output = ROOT / "reports" / "research" / f"aureon_memory_{protocol.mode}_{protocol.profile}_{stamp}.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print(json.dumps({
            "report": str(output),
            "decision": report["analysis"]["decision"],
            "quality_valid_runs": sum(bool(run["quality_valid"]) for run in report["runs"]),
            "run_count": len(report["runs"]),
            "integration_gate": report["integration_gate"],
        }, indent=2))
        all_quality = bool(report["runs"]) and all(run["quality_valid"] for run in report["runs"])
        return 0 if report["analysis"]["decision"] != "invalid" and all_quality else 1
    except (SafetyError, ValueError, RuntimeError, OSError) as exc:
        print(f"memory research stopped: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
