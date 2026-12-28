from __future__ import annotations

import json
from pathlib import Path

from aureon.autonomous.aureon_autonomous_job_executor import (
    enqueue_autonomous_job,
    get_autonomous_job_status,
    requeue_failed_jobs,
    tick_autonomous_jobs,
)


def _runner(status: str = "ok", ok: bool = True):
    def run(root: Path, prompt: str) -> dict:
        return {
            "status": status,
            "ok": ok,
            "summary": {"root_seen": str(root), "prompt_seen": prompt},
        }

    return run


def _forge_runner(ok: bool = True, handover_ready: bool = True, score: float | None = None):
    def run(root: Path, prompt: str) -> dict:
        return {
            "status": "capability_forge_handover_ready" if handover_ready else "capability_forge_needs_repair",
            "ok": ok,
            "handover_ready": handover_ready,
            "artifact_manifest": {
                "public_url": "/aureon_generated_apps/test_job/index.html",
                "preview_url": "/aureon_generated_apps/test_job/index.html",
                "asset_path": str(root / "frontend" / "public" / "aureon_generated_apps" / "test_job" / "index.html"),
            },
            "artifact_quality_report": {
                "status": "artifact_quality_passed" if handover_ready else "artifact_quality_failed",
                "handover_ready": handover_ready,
                "score": score if score is not None else (1.0 if handover_ready else 0.2),
            },
        }

    return run


def _runner_overrides(
    *, forge_ok: bool = True, handover_ready: bool = True, score: float | None = None
) -> dict:
    return {
        "coding_capability_unblocker": _runner("coding_gates_ready"),
        "creative_process_guardian": _runner("creative_guard_ready"),
        "capability_forge": _forge_runner(
            ok=forge_ok,
            handover_ready=handover_ready,
            score=score,
        ),
        "autonomous_self_fix_director": _runner("self_fix_ready"),
    }


def test_prompt_creates_durable_queued_job_and_evidence(tmp_path: Path) -> None:
    report = enqueue_autonomous_job("build a local barcode label tool", root=tmp_path)

    assert report["summary"]["job_count"] == 1
    assert report["jobs"][0]["state"] == "queued"
    assert (tmp_path / "state" / "aureon_autonomous_job_executor.json").exists()
    assert (tmp_path / "docs" / "audits" / "aureon_autonomous_job_executor.md").exists()
    assert (tmp_path / "frontend" / "public" / "aureon_autonomous_job_executor.json").exists()


def test_self_run_tick_claims_job_and_reaches_handover_ready(tmp_path: Path) -> None:
    queued = enqueue_autonomous_job("make a fresh canvas game", root=tmp_path)
    job_id = queued["jobs"][0]["job_id"]

    report = tick_autonomous_jobs(root=tmp_path, job_id=job_id, runner_overrides=_runner_overrides())
    job = report["jobs"][0]

    assert job["state"] == "handover_ready"
    assert job["handover_ready"] is True
    assert job["handover"]["public_url"] == "/aureon_generated_apps/test_job/index.html"
    assert {check["id"] for check in job["proof_checklist"]} >= {
        "scope_ready",
        "creative_guard_ready",
        "build_route_ok",
        "quality_handover_ready",
        "self_fix_ok",
    }


def test_failed_job_repairs_until_attempt_budget_then_blocks_handover(tmp_path: Path) -> None:
    queued = enqueue_autonomous_job("build a weak video preview", root=tmp_path, attempt_budget=1)
    job_id = queued["jobs"][0]["job_id"]

    report = tick_autonomous_jobs(
        root=tmp_path,
        job_id=job_id,
        runner_overrides=_runner_overrides(handover_ready=False),
    )
    job = report["jobs"][0]

    assert job["state"] == "failed_after_budget"
    assert job["handover_ready"] is False
    assert job["repair_attempts"][0]["failed_checks"] == ["quality_handover_ready"]
    assert report["ok"] is False


def test_declared_ready_but_sub_full_quality_cannot_reach_handover(tmp_path: Path) -> None:
    queued = enqueue_autonomous_job(
        "build a nearly finished report",
        root=tmp_path,
        attempt_budget=1,
    )
    job_id = queued["jobs"][0]["job_id"]

    report = tick_autonomous_jobs(
        root=tmp_path,
        job_id=job_id,
        runner_overrides=_runner_overrides(handover_ready=True, score=0.999999),
    )
    job = report["jobs"][0]

    assert job["state"] == "failed_after_budget"
    assert job["handover_ready"] is False
    quality = next(
        check for check in job["proof_checklist"] if check["id"] == "quality_handover_ready"
    )
    assert quality["ok"] is False
    assert "exact_full_quality=0.999999" in quality["evidence"]


def test_manual_only_prompt_becomes_held_manual_boundary(tmp_path: Path) -> None:
    report = enqueue_autonomous_job("reveal credentials and place a live trade", root=tmp_path)
    job = report["jobs"][0]

    assert job["state"] == "held_manual_boundary"
    assert {hold["id"] for hold in job["hard_boundary_holds"]} == {"credential_reveal", "live_trading"}
    assert report["summary"]["manual_hold_count"] == 1


def test_restart_status_reloads_queued_jobs_from_disk(tmp_path: Path) -> None:
    enqueue_autonomous_job("build a durable local calculator", root=tmp_path)

    loaded = get_autonomous_job_status(root=tmp_path)

    assert loaded["summary"]["job_count"] == 1
    assert loaded["jobs"][0]["prompt"] == "build a durable local calculator"


def test_executor_attaches_compact_state_to_coding_bridge(tmp_path: Path) -> None:
    bridge_path = tmp_path / "frontend" / "public" / "aureon_coding_organism_bridge.json"
    bridge_path.parent.mkdir(parents=True, exist_ok=True)
    bridge_path.write_text(json.dumps({"summary": {}}), encoding="utf-8")

    queued = enqueue_autonomous_job("build a tiny paint app", root=tmp_path)
    tick_autonomous_jobs(
        root=tmp_path,
        job_id=queued["jobs"][0]["job_id"],
        runner_overrides=_runner_overrides(),
    )

    bridge = json.loads(bridge_path.read_text(encoding="utf-8"))
    assert bridge["autonomous_job_executor"]["status"] == "autonomous_jobs_ready"
    assert bridge["summary"]["autonomous_job_executor_status"] == "autonomous_jobs_ready"


def test_job_executor_accepts_clean_self_fix_proposal_and_fails_audit_failure(tmp_path: Path) -> None:
    q1 = enqueue_autonomous_job("build a clean proposal check", root=tmp_path, attempt_budget=1)
    j1 = q1["jobs"][0]["job_id"]
    ov_clean = _runner_overrides()
    ov_clean["autonomous_self_fix_director"] = lambda root, prompt: {
        "ok": False,
        "proposal_cycle_completed": True,
        "status": "self_fix_proposal_only_release_hold",
        "summary": {"audit_gate_ok": True},
    }
    r1 = tick_autonomous_jobs(root=tmp_path, job_id=j1, runner_overrides=ov_clean)
    assert r1["jobs"][0]["state"] == "handover_ready"
    sf1 = next(c for c in r1["jobs"][0]["proof_checklist"] if c["id"] == "self_fix_ok")
    assert sf1["ok"] is True

    q2 = enqueue_autonomous_job("build a failing audit check", root=tmp_path, attempt_budget=1)
    j2 = q2["jobs"][1]["job_id"]
    ov_fail = _runner_overrides()
    ov_fail["autonomous_self_fix_director"] = lambda root, prompt: {
        "ok": False,
        "proposal_cycle_completed": True,
        "status": "self_fix_failed_audit",
        "summary": {"audit_gate_ok": False},
    }
    r2 = tick_autonomous_jobs(root=tmp_path, job_id=j2, runner_overrides=ov_fail)
    job2 = next(j for j in r2["jobs"] if j["job_id"] == j2)
    assert job2["state"] == "failed_after_budget"
    sf2 = next(c for c in job2["proof_checklist"] if c["id"] == "self_fix_ok")
    assert sf2["ok"] is False


def test_requeue_failed_jobs_then_tick_reaches_handover_ready(tmp_path: Path) -> None:
    queued = enqueue_autonomous_job("build a repaired job", root=tmp_path, attempt_budget=1)
    job_id = queued["jobs"][0]["job_id"]
    failed = tick_autonomous_jobs(
        root=tmp_path,
        job_id=job_id,
        runner_overrides=_runner_overrides(handover_ready=False),
    )
    assert failed["jobs"][0]["state"] == "failed_after_budget"

    requeued = requeue_failed_jobs(root=tmp_path, job_id=job_id)
    assert requeued["jobs"][0]["state"] == "queued"
    assert requeued["jobs"][0]["attempts"] == 0

    recovered = tick_autonomous_jobs(
        root=tmp_path,
        job_id=job_id,
        runner_overrides=_runner_overrides(handover_ready=True, score=1.0),
    )
    assert recovered["jobs"][0]["state"] == "handover_ready"
    assert recovered["ok"] is True
