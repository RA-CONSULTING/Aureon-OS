from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from aureon.evaluation.memory_research import (
    ARMS,
    MAX_LOGICAL_BYTES,
    MIB,
    PHI_INVERSE_SQUARED,
    PHI_SQUARED,
    SCHEMA_VERSION,
    UNIT_BYTES,
    ControllerTelemetry,
    FixedController,
    MemoryAction,
    MemoryBounds,
    OnlineMemoryCalibrator,
    Phi2TensorController,
    ProcessTreeGuard,
    ReactiveController,
    ResearchModelAdapter,
    ResearchProtocol,
    SafetyError,
    ScalarMemoryFeedbackTensor,
    ScheduledSegment,
    SegmentResult,
    SparseNamespace,
    _mean_ci95,
    analyse_segments,
    execute_segment,
    generate_block_schedule,
    make_controller,
)


def _protocol(**overrides) -> ResearchProtocol:
    values = {
        "logical_size_bytes": 4 * MIB,
        "read_bytes": 48 * UNIT_BYTES,
        "windows": 12,
        "sample_interval_s": 0.002,
        "timeout_s": 20.0,
        "minimum_available_bytes": 0,
        "minimum_disk_free_bytes": 0,
        "maximum_process_private_bytes": 1024 * MIB,
    }
    values.update(overrides)
    return ResearchProtocol(**values)


def _segment(arm: str = "fixed", block: int = 1) -> ScheduledSegment:
    return ScheduledSegment(
        run_id=f"test-{block}-{arm}",
        arm=arm,
        block_index=block,
        sequence_position=1,
        workload_seed=1000 + block,
        block_randomization_id=f"random-{block}",
    )


def _result(arm: str, block: int, *, private: int = 100, throughput: float = 1000.0, digest: str = "same") -> SegmentResult:
    return SegmentResult(
        run_id=f"block-{block}-{arm}",
        arm=arm,
        block_index=block,
        sequence_position=list(ARMS).index(arm) + 1,
        workload_seed=1000 + block,
        block_randomization_id=f"random-{block}",
        cache_state="cold",
        logical_size_bytes=4 * MIB,
        requested_read_bytes=48 * UNIT_BYTES,
        completed_read_bytes=48 * UNIT_BYTES,
        generated_bytes=48 * UNIT_BYTES,
        cache_hits=0,
        cache_misses=48,
        output_sha256=digest,
        duration_s=1.0,
        throughput_bytes_per_second=throughput,
        latency_p50_s=0.1,
        latency_p95_s=0.2,
        latency_p99_s=0.3,
        peak_rss_bytes=private,
        mean_rss_bytes=float(private),
        peak_private_bytes=private,
        mean_private_bytes=float(private),
        minimum_system_available_bytes=1,
        peak_commit_charge_bytes=1,
        hard_page_fault_delta=0,
        disk_free_start_bytes=1,
        disk_free_end_bytes=1,
        telemetry_samples=3,
        telemetry_cap_reached=False,
        controller_cpu_s=0.0,
        controller_trace=[],
        errors=[],
        quality_valid=True,
        quality_errors=[],
    )


def test_sparse_namespace_is_deterministic_without_materializing_namespace():
    namespace = SparseNamespace(MAX_LOGICAL_BYTES, 42)
    index = namespace.unit_count - 1
    first = namespace.read_unit(index)
    assert len(first) == UNIT_BYTES
    assert first == namespace.read_unit(index)
    assert first != namespace.read_unit(index - 1)
    assert namespace.unit_count == MAX_LOGICAL_BYTES // UNIT_BYTES


def test_access_schedule_is_seeded_and_has_hot_and_cold_reads():
    namespace = SparseNamespace(4 * MIB, 42)
    first = namespace.access_schedule(256 * UNIT_BYTES, 99)
    assert first == namespace.access_schedule(256 * UNIT_BYTES, 99)
    assert len(first) == 256
    assert len(set(first)) > 32


def test_protocol_rejects_unsafe_or_unmeasurable_sizes():
    with pytest.raises(ValueError, match="4 TiB"):
        SparseNamespace(MAX_LOGICAL_BYTES + UNIT_BYTES, 1)
    with pytest.raises(ValueError, match="12 windows"):
        _protocol(windows=11)
    with pytest.raises(ValueError, match="multiple"):
        _protocol(read_bytes=UNIT_BYTES + 1)
    with pytest.raises(ValueError, match="256 MiB"):
        _protocol(read_bytes=256 * MIB + UNIT_BYTES)
    with pytest.raises(ValueError, match="bounded"):
        _protocol(blocks=101)
    with pytest.raises(ValueError, match="unit size"):
        SparseNamespace(4 * MIB, 1, unit_size_bytes=0)


def test_bounds_clamp_every_action_and_enforce_payload_ceiling():
    bounds = MemoryBounds()
    action = bounds.clamp(MemoryAction(999, 999, 999, 999 * MIB))
    assert action.worker_count <= bounds.max_workers
    assert action.queue_capacity <= bounds.max_queue
    assert action.cache_entries <= bounds.max_cache_entries
    assert action.chunk_size_bytes <= bounds.max_chunk_bytes
    assert action.estimated_payload_bytes() <= bounds.max_action_bytes
    assert action.chunk_size_bytes % UNIT_BYTES == 0


def test_fixed_and_reactive_controllers_obey_bounds():
    bounds = MemoryBounds()
    fixed = FixedController(bounds)
    high = _telemetry(pressure=0.95)
    low = _telemetry(pressure=0.2)
    initial = bounds.clamp(MemoryAction())
    assert fixed.decide(high, initial) == fixed.decide(low, initial)
    reactive = ReactiveController(bounds)
    shrunk = reactive.decide(high, initial)
    grown = reactive.decide(low, shrunk)
    assert shrunk.estimated_payload_bytes() < initial.estimated_payload_bytes()
    assert grown.estimated_payload_bytes() >= shrunk.estimated_payload_bytes()
    assert reactive.trace()


def _telemetry(*, pressure: float) -> ControllerTelemetry:
    total = 1000
    return ControllerTelemetry(
        system_total_bytes=total,
        system_available_bytes=int(total * (1 - pressure)),
        process_rss_bytes=100,
        process_private_bytes=100,
        cache_fill_ratio=0.5,
    )


def test_schedule_is_balanced_and_workload_seed_is_shared_within_block():
    first = generate_block_schedule(5, 123)
    assert [item.to_dict() for item in first] == [item.to_dict() for item in generate_block_schedule(5, 123)]
    for block in range(1, 6):
        segments = [item for item in first if item.block_index == block]
        assert {item.arm for item in segments} == set(ARMS)
        assert len({item.workload_seed for item in segments}) == 1


def test_real_sparse_workload_has_same_digest_across_controller_policies(tmp_path: Path):
    protocol = _protocol()
    bounds = MemoryBounds()
    results = []
    for arm in ("fixed", "reactive"):
        controller = FixedController(bounds) if arm == "fixed" else ReactiveController(bounds)
        result = execute_segment(protocol, _segment(arm), bounds, controller, disk_path=tmp_path)
        results.append(result)
        assert result.completed_read_bytes == protocol.read_bytes
        assert not result.errors
    assert results[0].output_sha256 == results[1].output_sha256
    assert results[0].peak_private_bytes is None or results[0].peak_private_bytes > 0
    assert results[0].cache_hits + results[0].cache_misses == results[0].completed_read_bytes // UNIT_BYTES


def test_warm_cache_is_explicitly_separate_from_cold_cache(tmp_path: Path):
    protocol = _protocol(warmup_units=2)
    result = execute_segment(protocol, _segment(), MemoryBounds(), FixedController(MemoryBounds()), disk_path=tmp_path)
    assert result.cache_state == "warm"
    assert result.completed_read_bytes == protocol.read_bytes


def test_research_adapter_uses_real_models_and_never_persists_hnc(tmp_path: Path):
    state_path = tmp_path / "isolated-hnc.json"
    adapter = ResearchModelAdapter(state_path)
    signals = [adapter.observe(_telemetry(pressure=0.4 + index / 100)) for index in range(12)]
    assert signals[-1].qgita_status == "complete"
    assert signals[-1].qgita_global_r is not None
    assert signals[-1].auris_consensus
    assert not state_path.exists()


def test_abort_returns_invalid_result_and_does_not_complete_work(tmp_path: Path):
    protocol = _protocol(minimum_available_bytes=10**18)
    result = execute_segment(protocol, _segment(), MemoryBounds(), FixedController(MemoryBounds()), disk_path=tmp_path)
    assert result.quality_valid is False
    assert result.completed_read_bytes == 0
    assert any("available RAM" in error for error in result.quality_errors)


def test_owned_process_tree_is_cleaned_up():
    with ProcessTreeGuard() as guard:
        process = guard.popen([sys.executable, "-c", "import time; time.sleep(30)"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        assert process.poll() is None
    deadline = time.time() + 5
    while process.poll() is None and time.time() < deadline:
        time.sleep(0.02)
    assert process.poll() is not None


def test_analysis_requires_correctness_and_pilot_stays_inconclusive():
    protocol = _protocol(profile="pilot", blocks=1)
    results = [_result(arm, 1, private=80 if arm == "research" else 100) for arm in ARMS]
    analysis = analyse_segments(results, protocol)
    assert analysis["decision"] == "inconclusive"
    assert analysis["integration_gate"] == "HOLD"
    divergent = [_result(arm, 1, digest="different" if arm == "research" else "same") for arm in ARMS]
    assert analyse_segments(divergent, protocol)["decision"] == "invalid"


def test_confirmation_analysis_detects_memory_gain_only_with_throughput_guard():
    protocol = _protocol(profile="confirmation", blocks=10, minimum_complete_blocks=10)
    results = [
        _result(arm, block, private=80 if arm == "research" else 100)
        for block in range(1, 11)
        for arm in ARMS
    ]
    analysis = analyse_segments(results, protocol)
    assert analysis["decision"] == "improvement_observed"
    assert analysis["integration_review_eligible"] is True
    assert analysis["integration_gate"] == "HOLD"
    slowed = [
        _result(arm, block, private=80 if arm == "research" else 100, throughput=500 if arm == "research" else 1000)
        for block in range(1, 11)
        for arm in ARMS
    ]
    assert analyse_segments(slowed, protocol)["decision"] == "no_demonstrated_benefit"
    negligible = [
        _result(arm, block, private=99 if arm == "research" else 100)
        for block in range(1, 11)
        for arm in ARMS
    ]
    assert analyse_segments(negligible, protocol)["decision"] == "no_demonstrated_benefit"
    invalid = [replace(_result(arm, 1), quality_valid=False, quality_errors=["aborted"]) for arm in ARMS]
    assert analyse_segments(invalid, _protocol())["decision"] == "invalid"


def test_small_sample_effect_uses_student_t_interval():
    summary = _mean_ci95([float(value) for value in range(1, 11)])
    assert summary["method"] == "student_t_exploratory"
    assert summary["degrees_of_freedom"] == 9
    assert summary["mean"] == 5.5
    assert summary["ci95"] == pytest.approx([3.334149410331831, 7.665850589668169])


def test_worker_constructs_requested_ble_runtime_inside_process_guard(tmp_path: Path, monkeypatch):
    from scripts.benchmarks import aureon_memory_research as cli

    observed = {}

    class FakePublisher:
        def __init__(self, guard):
            observed["publisher_guard"] = guard

    def fake_execute(protocol, segment, bounds, controller, **kwargs):
        observed["runtime_session"] = kwargs["runtime_session"]
        observed["radio_condition"] = kwargs["radio_condition"]
        return _result(segment.arm, segment.block_index)

    monkeypatch.setattr(cli, "WindowsBLEPublisher", FakePublisher)
    monkeypatch.setattr(cli, "execute_segment", fake_execute)
    config = tmp_path / "worker.json"
    config.write_text(json.dumps({
        "protocol": _protocol().to_dict(),
        "segment": _segment("reactive").to_dict(),
        "disk_path": str(tmp_path),
        "runtime_session": "windows_ble_publisher",
        "radio_condition": "active",
    }), encoding="utf-8")

    assert cli._worker(config) == 0
    assert isinstance(observed["runtime_session"], FakePublisher)
    assert isinstance(observed["publisher_guard"], cli.ProcessTreeGuard)
    assert observed["radio_condition"] == "active"


def test_fresh_live_runs_pass_runtime_and_radio_configuration(tmp_path: Path, monkeypatch):
    from scripts.benchmarks import aureon_memory_research as cli

    observed = {}

    class FakeProcess:
        def communicate(self, timeout):
            return json.dumps(_result("research", 1).to_dict()), ""

    class FakeGuard:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def popen(self, command, **kwargs):
            payload = json.loads(Path(command[-1]).read_text(encoding="utf-8"))
            observed["runtime_session"] = payload["runtime_session"]
            observed["radio_condition"] = payload["radio_condition"]
            return FakeProcess()

    monkeypatch.setattr(cli, "ProcessTreeGuard", FakeGuard)
    monkeypatch.setattr(cli, "generate_block_schedule", lambda blocks, seed: [_segment("research")])
    monkeypatch.setattr(cli.time, "sleep", lambda seconds: observed.setdefault("settle_s", seconds))

    runs = cli._fresh_runs(
        _protocol(),
        tmp_path,
        runtime_session="windows_ble_publisher",
        radio_condition="active",
        settle_s=1.0,
    )
    assert len(runs) == 1
    assert observed == {
        "runtime_session": "windows_ble_publisher",
        "radio_condition": "active",
        "settle_s": 1.0,
    }

def test_phi2_scalar_tensor_matches_original_hnc_convolution():
    import numpy as np

    from aureon.harmonic.hnc_memory_feedback_tensor import memory_feedback_tensor

    tensor = ScalarMemoryFeedbackTensor(3)
    values = [1.0, 2.0, 3.0]
    observed = [tensor.observe(value) for value in values]
    expected = memory_feedback_tensor(
        np.array([[[value]] for value in values]),
        np.array(tensor.weights),
    )[0, 0] / math.fsum(tensor.weights)
    assert observed[-1] == pytest.approx(expected)
    assert tensor.weights[1] == pytest.approx(PHI_INVERSE_SQUARED)
    assert tensor.weights[0] / tensor.weights[1] == pytest.approx(PHI_SQUARED)
    tensor.reset()
    assert tensor.history_samples == 0
    assert tensor.observe(0.75) == pytest.approx(0.75)


def test_phi2_controller_respects_calibration_and_memory_bounds(tmp_path: Path):
    protocol = _protocol(
        research_variant="hnc_phi2_tensor",
        tensor_horizon=3,
        tensor_max_cache_entries=5,
        tensor_max_chunk_bytes=16 * UNIT_BYTES,
    )
    bounds = MemoryBounds()
    controller = make_controller("research", bounds, tmp_path / "new-hnc.json", protocol)
    assert isinstance(controller, Phi2TensorController)
    action = MemoryAction()
    for _ in range(20):
        action = controller.decide(_telemetry(pressure=0.2), action)
        assert action.cache_entries <= 5
        assert action.chunk_size_bytes <= 16 * UNIT_BYTES
        assert action.estimated_payload_bytes() <= bounds.max_action_bytes
    for _ in range(30):
        action = controller.decide(_telemetry(pressure=0.99), action)
    assert action.worker_count == bounds.min_workers
    assert action.queue_capacity == bounds.min_queue
    assert action.cache_entries == bounds.min_cache_entries
    assert action.chunk_size_bytes == bounds.min_chunk_bytes
    assert controller.trace()[-1]["tensor_kernel"] == "normalized_phi_inverse_squared"
    assert not (tmp_path / "new-hnc.json").exists()


def test_phi2_protocol_and_calibration_grid_are_bounded():
    from scripts.benchmarks.aureon_memory_tensor_calibrate import (
        calibration_score,
        candidate_grid,
        online_candidate_grid,
        swarm_candidate_grid,
        temporal_candidate_grid,
    )

    grid = candidate_grid()
    assert len(grid) == 12
    assert len({candidate["name"] for candidate in grid}) == 12
    temporal = temporal_candidate_grid()
    assert len(temporal) == 4
    assert {candidate["tensor_horizon"] for candidate in temporal} == {8, 21}
    online = online_candidate_grid()
    assert len(online) == 4
    assert {candidate["online_calibration_dwell_windows"] for candidate in online} == {5, 10}
    swarm = swarm_candidate_grid()
    assert len(swarm) == 4
    assert {candidate["swarm_agent_alpha"] for candidate in swarm} == {0.2, 0.3}
    assert {candidate["swarm_agent_eta"] for candidate in swarm} == {1.0, 1.5}
    assert calibration_score(-0.06, -0.04) == pytest.approx(0.01)
    assert calibration_score(0.10, 0.0) == pytest.approx(-0.15)
    with pytest.raises(ValueError, match="tensor horizon"):
        _protocol(research_variant="hnc_phi2_tensor", tensor_horizon=0)
    with pytest.raises(ValueError, match="tensor gain"):
        _protocol(research_variant="hnc_phi2_tensor", tensor_gain=2.0)
    with pytest.raises(ValueError, match="research variant"):
        _protocol(research_variant="unregistered")

def test_legacy_druid_variant_uses_original_beta_and_load_bearing_hnc(tmp_path: Path):
    code = r'''
import json
import sys
from pathlib import Path
from aureon.evaluation.memory_research import (
    MIB,
    UNIT_BYTES,
    ControllerTelemetry,
    LegacyDruidTensorController,
    MemoryAction,
    MemoryBounds,
    ResearchProtocol,
    make_controller,
)
protocol = ResearchProtocol(
    logical_size_bytes=4 * MIB,
    read_bytes=48 * UNIT_BYTES,
    windows=12,
    research_variant="hnc_legacy_druid",
    tensor_horizon=3,
)
state_path = Path(sys.argv[1])
controller = make_controller("research", MemoryBounds(), state_path, protocol)
assert isinstance(controller, LegacyDruidTensorController)
telemetry = ControllerTelemetry(
    system_total_bytes=1000,
    system_available_bytes=100,
    process_rss_bytes=100,
    process_private_bytes=100,
)
action = controller.decide(telemetry, MemoryAction())
trace = controller.trace()[-1]
signals = trace["signals"]
assert signals["hnc_alpha"] == 0.35
assert signals["hnc_beta"] == 0.25
assert signals["hnc_g"] == 2.5
assert signals["hnc_tau_samples"] == 10
assert signals["druid_coherence_shutdown"] == 0.35
assert signals["druid_coherence_target"] == 0.945
assert len(signals["hnc_source_sha256"]) == 64
assert len(signals["druid_source_sha256"]) == 64
assert trace["tensor_input"] == "hnc_lambda"
assert trace["research_variant"] == "hnc_legacy_druid"
assert 0.0 <= trace["druid_coherence_gate"] <= 1.0
assert action.estimated_payload_bytes() <= MemoryBounds().max_action_bytes
assert not state_path.exists()
print(json.dumps({"beta": signals["hnc_beta"], "tensor_input": trace["tensor_input"]}))
'''
    completed = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path / "legacy-state.json")],
        cwd=Path(__file__).parents[1],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout.strip().splitlines()[-1]) == {
        "beta": 0.25,
        "tensor_input": "hnc_lambda",
    }

def test_online_memory_calibrator_learns_bounded_gain_and_freezes():
    calibrator = OnlineMemoryCalibrator(1.0, dwell_windows=2)
    assert calibrator.gains == (0.5, 0.75, 1.0, 1.25, 1.5)
    memory = {0.5: 1200, 0.75: 800, 1.0: 700, 1.25: 600, 1.5: 500}
    throughput = {0.5: 1000.0, 0.75: 960.0, 1.0: 949.0, 1.25: 970.0, 1.5: 900.0}
    for step in range(20):
        gain = calibrator.gain_for_step(step)
        assert gain == calibrator.gains[(step // 2) % len(calibrator.gains)]
        calibrator.record(gain, memory[gain], throughput[gain])
    assert calibrator.freeze() == 1.25
    assert calibrator.freeze() == 1.25
    assert calibrator.gain_for_step(20) == 1.25
    assert calibrator.sample_counts == dict.fromkeys(calibrator.gains, 4)
    summary = {entry["gain"]: entry for entry in calibrator.summary()}
    assert summary[1.0]["mean_throughput_bytes_per_second"] == 949.0
    assert summary[1.5]["mean_memory_bytes"] == 500
    with pytest.raises(SafetyError, match="after it freezes"):
        calibrator.record(1.25, 100, 1000.0)


def test_online_calibrator_rejects_incomplete_evidence():
    calibrator = OnlineMemoryCalibrator(1.0, dwell_windows=1)
    calibrator.record(0.5, 1000, 1000.0)
    with pytest.raises(SafetyError, match="every bounded gain"):
        calibrator.freeze()


def test_online_legacy_hnc_calibrates_before_identical_measured_work(tmp_path: Path):
    code = r'''
import json
import sys
from pathlib import Path
from aureon.evaluation.memory_research import (
    FixedController, MemoryBounds, ResearchProtocol, execute_segment, make_controller,
)
protocol = ResearchProtocol(
    logical_size_bytes=4 * 1024 * 1024,
    read_bytes=48 * 4096,
    windows=12,
    sample_interval_s=0.002,
    timeout_s=20.0,
    minimum_available_bytes=0,
    minimum_disk_free_bytes=0,
    maximum_process_private_bytes=1024 * 1024 * 1024,
    research_variant="hnc_legacy_druid_online",
    controller_warmup_windows=20,
    controller_warmup_read_bytes=20 * 4096,
    online_calibration_dwell_windows=2,
)
segment = {
    "run_id": "online-test-research", "arm": "research", "block_index": 1,
    "sequence_position": 1, "workload_seed": 1001,
    "block_randomization_id": "random-1",
}
from aureon.evaluation.memory_research import ScheduledSegment
bounds = MemoryBounds()
state_path = Path(sys.argv[1]) / "new-hnc.json"
research = execute_segment(
    protocol, ScheduledSegment.from_dict(segment), bounds,
    make_controller("research", bounds, state_path, protocol), disk_path=Path(sys.argv[1]),
)
fixed = execute_segment(
    protocol, ScheduledSegment.from_dict({**segment, "arm": "fixed", "run_id": "online-test-fixed"}),
    bounds, FixedController(bounds), disk_path=Path(sys.argv[1]),
)
assert research.quality_valid, research.quality_errors
assert fixed.quality_valid, fixed.quality_errors
assert research.output_sha256 == fixed.output_sha256
assert research.controller_warmup_output_sha256 == fixed.controller_warmup_output_sha256
trace = research.controller_trace
assert len(trace) == 32
assert all(entry["online_calibration"]["phase"] == "adapting" for entry in trace[:20])
assert all(entry["online_calibration"]["phase"] == "frozen" for entry in trace[20:])
selected = trace[20]["online_calibration"]["selected_gain"]
assert selected in trace[20]["online_calibration"]["gain_candidates"]
assert all(entry["tensor_gain"] == selected for entry in trace[20:])
assert trace[20]["online_calibration"]["sample_counts"] == {gain: 4 for gain in trace[0]["online_calibration"]["gain_candidates"]}
assert "freeze_summary" in trace[20]["online_calibration"]
assert all("freeze_summary" not in entry["online_calibration"] for entry in trace[:20])
assert all("freeze_summary" not in entry["online_calibration"] for entry in trace[21:])
assert not state_path.exists()
print(json.dumps({"selected_gain": selected, "trace_length": len(trace)}))
'''
    completed = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout.strip().splitlines()[-1])["trace_length"] == 32

def test_closed_loop_swarm_executes_real_harmonic_systems_and_identical_work(tmp_path: Path):
    code = r'''
import json
import sys
from pathlib import Path
from aureon.evaluation.memory_research import (
    FixedController, MemoryBounds, ResearchProtocol, ScheduledSegment,
    execute_segment, make_controller,
)
protocol = ResearchProtocol(
    logical_size_bytes=4 * 1024 * 1024, read_bytes=48 * 4096, windows=12,
    sample_interval_s=0.002, timeout_s=20.0, minimum_available_bytes=0,
    minimum_disk_free_bytes=0, maximum_process_private_bytes=1024 * 1024 * 1024,
    research_variant="hnc_closed_loop_swarm", controller_warmup_windows=20,
    controller_warmup_read_bytes=20 * 4096,
)
segment = ScheduledSegment.from_dict({
    "run_id": "swarm-research", "arm": "research", "block_index": 1,
    "sequence_position": 1, "workload_seed": 1001, "block_randomization_id": "random-1",
})
bounds = MemoryBounds()
state_path = Path(sys.argv[1]) / "new-hnc.json"
controller = make_controller("research", bounds, state_path, protocol)
calls = {"engine": 0, "update": 0, "propose": 0, "cluster": 0, "gamma": 0}
original_engine_step = controller._engine.step
def engine_step(*args, **kwargs):
    calls["engine"] += 1
    assert kwargs["readings"] is not None and len(kwargs["readings"]) == 6
    assert kwargs["auto_persist"] is False and kwargs["vault"] is None
    return original_engine_step(*args, **kwargs)
controller._engine.step = engine_step
for agent in controller._cluster.agents:
    original_update = agent.update
    original_propose = agent.propose
    def update(*args, _original=original_update, **kwargs):
        calls["update"] += 1
        return _original(*args, **kwargs)
    def propose(*args, _original=original_propose, **kwargs):
        calls["propose"] += 1
        return _original(*args, **kwargs)
    agent.update = update
    agent.propose = propose
original_cluster_step = controller._cluster.step
def cluster_step(*args, **kwargs):
    calls["cluster"] += 1
    return original_cluster_step(*args, **kwargs)
controller._cluster.step = cluster_step
original_gamma = controller._cluster.coherence.gamma
def gamma():
    calls["gamma"] += 1
    return original_gamma()
controller._cluster.coherence.gamma = gamma
research = execute_segment(protocol, segment, bounds, controller, disk_path=Path(sys.argv[1]))
fixed = execute_segment(
    protocol,
    ScheduledSegment.from_dict({**segment.to_dict(), "arm": "fixed", "run_id": "swarm-fixed"}),
    bounds, FixedController(bounds), disk_path=Path(sys.argv[1]),
)
assert research.quality_valid, research.quality_errors
assert fixed.quality_valid, fixed.quality_errors
assert research.output_sha256 == fixed.output_sha256
assert research.controller_warmup_output_sha256 == fixed.controller_warmup_output_sha256
trace = research.controller_trace
assert len(trace) == 32
assert calls == {"engine": 32, "update": 64, "propose": 64, "cluster": 32, "gamma": 64}
assert all(len(entry["context"]) == 8 for entry in trace)
assert all(entry["hnc_state"]["step"] == index + 1 for index, entry in enumerate(trace))
assert len({entry["hnc_state"]["coherence_gamma"] for entry in trace}) > 1
assert trace[10]["echo_active"] and not any(entry["echo_active"] for entry in trace[:10])
assert all(entry["cluster_tick"]["gamma"] is None for entry in trace[:7])
assert any(entry["cluster_tick"]["gamma"] is not None for entry in trace[7:])
assert all(entry["action"]["chunk_size_bytes"] <= 64 * 1024 for entry in trace)
assert all(entry["action"]["cache_entries"] <= 32 for entry in trace)
assert all(len(entry["provenance"]["source_sha256"]) == 4 for entry in trace)
assert not state_path.exists()
print(json.dumps({"calls": calls, "trace_length": len(trace)}))
'''
    completed = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)],
        capture_output=True, text=True, timeout=90, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout.strip().splitlines()[-1])["trace_length"] == 32


def test_closed_loop_swarm_real_causal_ablations_change_actions(tmp_path: Path):
    code = r'''
import math
import sys
from dataclasses import replace
from pathlib import Path
from aureon.evaluation.memory_research import (
    ControllerTelemetry, HarmonicSwarmController, MemoryAction, MemoryBounds,
    ResearchProtocol, SafetyError,
)
protocol = ResearchProtocol(
    research_variant="hnc_closed_loop_swarm", controller_warmup_windows=20,
    controller_warmup_read_bytes=20 * 4096,
)
def telemetry(kind, i):
    if kind == "low":
        available, private, throughput, cache = 3.5, 25, (2 + i) * 1e6, 0.2
    else:
        available, private, throughput, cache = 0.8, 200, (34 - i) * 1e6, 0.9
    return ControllerTelemetry(
        system_total_bytes=4 * 1024**3,
        system_available_bytes=int(available * 1024**3),
        process_rss_bytes=private * 1024**2,
        process_private_bytes=private * 1024**2,
        throughput_bytes_per_second=throughput,
        cache_fill_ratio=cache,
    )
def run(kind, ablation="base", changes=None):
    path = Path(sys.argv[1]) / f"{kind}-{ablation}.json"
    controller = HarmonicSwarmController(MemoryBounds(), protocol, path)
    if ablation == "neutral":
        original = controller._engine.step
        def neutral(*args, **kwargs):
            state = original(*args, **kwargs)
            return replace(state, lambda_t=0.0, consciousness_psi=0.5)
        controller._engine.step = neutral
    elif ablation == "no_echo":
        original = controller._engine.step
        def no_echo(*args, **kwargs):
            state = original(*args, **kwargs)
            return replace(state, lambda_t=state.lambda_t-state.echo, echo=0.0, echo_signal=0.0)
        controller._engine.step = no_echo
    elif ablation == "frozen_agents":
        for agent in controller._cluster.agents:
            agent.update = lambda *args, **kwargs: None
    elif ablation == "negative_coherence":
        controller._cluster.coherence.gamma = lambda: -1.0
    previous = MemoryAction()
    for i in range(32):
        reading = telemetry(kind, i)
        if changes and i in changes:
            reading = replace(
                reading,
                process_private_bytes=changes[i] * 1024**2,
                process_rss_bytes=changes[i] * 1024**2,
            )
        previous = controller.decide(reading, previous)
    assert not path.exists()
    return [(entry["mode"], tuple(entry["action"].values())) for entry in controller.trace()]
for kind, ablations in (("low", ("neutral", "frozen_agents")), ("high", ("no_echo", "negative_coherence"))):
    base = run(kind)
    assert any(mode == ("grow" if kind == "low" else "shrink") for mode, _ in base)
    for ablation in ablations:
        other = run(kind, ablation)
        assert any(a != b for a, b in zip(base, other)), (kind, ablation)
base = run("low")
past_changed = run("low", "past-change", {index: 120 for index in range(2, 7)})
assert any(a != b for a, b in zip(base[7:], past_changed[7:]))
future_changed = run("low", "future-change", {31: 200})
assert base[:31] == future_changed[:31]
controller = HarmonicSwarmController(MemoryBounds(), protocol, Path(sys.argv[1]) / "safety.json")
unsafe = replace(telemetry("low", 1), system_available_bytes=0, error_rate=1.0)
previous = controller.decide(unsafe, MemoryAction(2, 2, 32, 64 * 1024))
assert previous.worker_count == 1 and previous.queue_capacity == 1
assert previous.cache_entries == 16 and previous.chunk_size_bytes == 32 * 1024
try:
    controller.decide(replace(unsafe, throughput_bytes_per_second=math.nan), previous)
except SafetyError:
    pass
else:
    raise AssertionError("non-finite throughput was not rejected")
print("causal_ablations_valid")
'''
    completed = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)],
        capture_output=True, text=True, timeout=120, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip().splitlines()[-1] == "causal_ablations_valid"

def test_reports_without_temporal_fields_remain_compatible():
    assert ResearchProtocol().windows == 20
    payload = asdict(_result("research", 1))
    for field in (
        "controller_warmup_windows",
        "controller_warmup_requested_bytes",
        "controller_warmup_completed_bytes",
        "controller_warmup_output_sha256",
    ):
        payload.pop(field)
    restored = SegmentResult.from_dict(payload)
    assert restored.controller_warmup_windows == 0
    assert restored.controller_warmup_requested_bytes == 0
    assert restored.controller_warmup_completed_bytes == 0
    assert restored.controller_warmup_output_sha256 is None

def test_controller_warmup_is_continuous_and_does_not_change_measured_digest(tmp_path: Path):
    class CountingController:
        def __init__(self):
            self.count = 0
            self._trace = []

        def decide(self, telemetry, previous):
            del telemetry, previous
            self.count += 1
            action = MemoryAction(1, 1, min(32, self.count), UNIT_BYTES)
            self._trace.append({"count": self.count, "action": asdict(action)})
            return action

        def trace(self):
            return list(self._trace)

    baseline_protocol = _protocol()
    baseline = execute_segment(
        baseline_protocol,
        _segment(),
        MemoryBounds(),
        CountingController(),
        disk_path=tmp_path,
    )
    protocol = _protocol(
        controller_warmup_windows=5,
        controller_warmup_read_bytes=10 * UNIT_BYTES,
    )
    warmed = execute_segment(
        protocol,
        _segment(),
        MemoryBounds(),
        CountingController(),
        disk_path=tmp_path,
    )
    assert warmed.quality_valid, warmed.quality_errors
    assert warmed.output_sha256 == baseline.output_sha256
    assert warmed.completed_read_bytes == baseline.completed_read_bytes
    assert warmed.controller_warmup_windows == 5
    assert warmed.controller_warmup_requested_bytes == 10 * UNIT_BYTES
    assert warmed.controller_warmup_completed_bytes == 10 * UNIT_BYTES
    assert warmed.controller_warmup_output_sha256 != warmed.output_sha256
    assert len(warmed.controller_trace) == 17
    assert [entry["count"] for entry in warmed.controller_trace] == list(range(1, 18))
    assert warmed.workload_context["controller_warmup"]["duration_s"] > 0


def test_warmup_work_mismatch_invalidates_analysis():
    protocol = _protocol(profile="confirmation", blocks=10, minimum_complete_blocks=10)
    results = [
        replace(
            _result(arm, block),
            controller_warmup_windows=5,
            controller_warmup_requested_bytes=10 * UNIT_BYTES,
            controller_warmup_completed_bytes=10 * UNIT_BYTES,
            controller_warmup_output_sha256="warm-different" if arm == "research" else "warm-same",
        )
        for block in range(1, 11)
        for arm in ARMS
    ]
    assert analyse_segments(results, protocol)["decision"] == "invalid"


def test_temporal_protocol_requires_complete_warmup_and_units_per_window():
    with pytest.raises(ValueError, match="two complete gain rounds"):
        _protocol(research_variant="hnc_legacy_druid_online")
    with pytest.raises(ValueError, match="at least 20 controller warmup"):
        _protocol(research_variant="hnc_closed_loop_swarm")
    with pytest.raises(ValueError, match="configured together"):
        _protocol(controller_warmup_windows=5)
    with pytest.raises(ValueError, match="one unit per warmup window"):
        _protocol(controller_warmup_windows=5, controller_warmup_read_bytes=4 * UNIT_BYTES)
    with pytest.raises(ValueError, match="one unit per measurement window"):
        _protocol(windows=49)

def test_live_active_without_measured_cadence_is_not_confirmation_quality(tmp_path: Path):
    class FakeSession:
        def start(self):
            pass

        def stop(self):
            pass

        def metadata(self):
            return {"publisher_status": "started", "measured_advertisement_rate_hz": None}

    result = execute_segment(
        _protocol(),
        _segment(),
        MemoryBounds(),
        FixedController(MemoryBounds()),
        disk_path=tmp_path,
        runtime_session=FakeSession(),
        radio_condition="active",
    )
    assert result.quality_valid is False
    assert any("cadence" in error for error in result.quality_errors)


def test_substrate_goal_requires_beating_both_binary_arms():
    protocol = _protocol(profile="confirmation", blocks=10, minimum_complete_blocks=10)
    results = []
    for block in range(1, 11):
        values = {
            "fixed": {"private": 90, "throughput": 1200.0},
            "reactive": {"private": 100, "throughput": 1000.0},
            "research": {"private": 80, "throughput": 1141.0},
        }
        results.extend(_result(arm, block, **values[arm]) for arm in ARMS)
    analysis = analyse_segments(results, protocol)
    assert analysis["decision"] == "improvement_observed"
    assert analysis["binary_envelope"]["memory"]["control_mean"] == 90
    assert analysis["binary_envelope"]["throughput_bytes_per_second"]["control_mean"] == 1200
    assert analysis["substrate_goal_passed"] is True

    slower = [
        replace(result, throughput_bytes_per_second=1100.0)
        if result.arm == "research" else result
        for result in results
    ]
    slower_analysis = analyse_segments(slower, protocol)
    assert slower_analysis["decision"] == "improvement_observed"
    assert slower_analysis["binary_envelope"]["throughput_gate_passed"] is False
    assert slower_analysis["substrate_goal_passed"] is False

def test_private_byte_metric_falls_back_to_rss_when_needed():
    protocol = _protocol(profile="confirmation", blocks=10, minimum_complete_blocks=10)
    results = [
        replace(_result(arm, block), peak_private_bytes=None, mean_private_bytes=None)
        for block in range(1, 11)
        for arm in ARMS
    ]
    analysis = analyse_segments(results, protocol)
    assert analysis["memory_metric"] == "peak_rss_bytes"
    assert analysis["memory"]["source"] == "rss_fallback"


def test_result_is_json_serializable(tmp_path: Path):
    result = execute_segment(_protocol(), _segment(), MemoryBounds(), FixedController(MemoryBounds()), disk_path=tmp_path)
    json.dumps(result.to_dict(), allow_nan=False)


def test_versioned_schema_accepts_a_measured_report(tmp_path: Path):
    from jsonschema import Draft202012Validator

    protocol = _protocol()
    result = execute_segment(protocol, _segment(), MemoryBounds(), FixedController(MemoryBounds()), disk_path=tmp_path)
    report = {
        "schema_version": SCHEMA_VERSION,
        "protocol": protocol.to_dict(),
        "evidence_labels": ["synthetic", "measured_local", "exploratory"],
        "claim_boundary": "sparse synthetic namespace; no physical capacity claim",
        "integration_gate": "HOLD",
        "preflight": {
            "safe": True,
            "ram_total_bytes": 1,
            "ram_available_bytes": 1,
            "disk_free_bytes": 1,
            "physical_ram_changed": False,
            "bios_or_pagefile_changed": False,
        },
        "runs": [result.to_dict()],
        "analysis": analyse_segments([result], protocol),
    }
    schema_path = Path(__file__).parents[1] / "docs" / "research" / "schemas" / "AUREON_MEMORY_RESEARCH_V1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(report)
