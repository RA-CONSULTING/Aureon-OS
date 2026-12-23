"""Unit tests for the backend HOTL FocusDirector Attention & Choreography Engine."""

from __future__ import annotations

import json
import time
from pathlib import Path

from aureon.core.focus_director import FocusDirector


def _write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


def test_fail_closed_no_signal_when_no_substrates(tmp_path: Path) -> None:
    fd = FocusDirector(repo_root=tmp_path, write_release_ledger_on_hold=False)
    frame = fd.step(now_ts=1_700_000_000.0)
    assert frame["type"] == "ui.focus_frame"
    assert frame["generated_values"] is False
    assert frame["mode"] == "NO_SIGNAL"
    assert frame["truth_status"] == "no_data"
    assert frame["trace"]["values"] == []
    assert "NO SIGNAL" in frame["rationale_strip"]


def test_nominal_patrol_and_real_utc_terminator_when_quiet(tmp_path: Path) -> None:
    now = time.time()
    # Provide fresh but calm HNC trace so substrates are alive with no high-salience anomalies
    trace_path = tmp_path / "state" / "hnc_live_trace.jsonl"
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"gamma": 0.85, "lambda_t": 8.4, "symbolic_life_score": 0.55} for _ in range(10)]
    trace_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    fd = FocusDirector(repo_root=tmp_path, write_release_ledger_on_hold=False)
    frame = fd.step(now_ts=now)
    assert frame["mode"] == "NOMINAL_PATROL"
    assert frame["posture"] == "AUTONOMOUS_WATCH"
    assert len(frame["trace"]["values"]) == 10
    assert -180.0 <= frame["camera"]["subsolar_lon_deg"] <= 180.0
    assert -24.0 <= frame["camera"]["subsolar_lat_deg"] <= 24.0
    assert "NOMINAL PATROL" in frame["rationale_strip"]


def test_dwell_lock_hysteresis_queue_and_sha256_receipts(tmp_path: Path) -> None:
    now = time.time()
    trace_path = tmp_path / "state" / "hnc_live_trace.jsonl"
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    trace_path.write_text(json.dumps({"gamma": 0.85, "lambda_t": 8.4}) + "\n", encoding="utf-8")

    fd = FocusDirector(repo_root=tmp_path, min_dwell_s=8.0, max_dwell_s=20.0, write_release_ledger_on_hold=False)

    # Drop malformed envelope fail-closed
    assert fd.ingest_thought({"bad": "envelope"}, now_ts=now) is None
    assert fd._dropped_malformed >= 1

    # Ingest moderate solar event -> wins focus on S01
    e1 = fd.ingest_thought(
        {"id": "t1", "ts": now, "source": "solar_monitor", "topic": "solar.cme.alert", "payload": {"snr_sigma": 3.2}},
        now_ts=now,
    )
    assert e1 is not None and e1.station == "S01"
    f1 = fd.step(now_ts=now)
    assert f1["mode"] == "AUTO_FOCUS"
    assert f1["station"] == "S01"
    assert f1["latest_receipt"] is not None
    assert fd.verify_receipt_chain() is True

    # Ingest higher-salience fusion event 2s later -> MUST wait in queue because dwell < 8s!
    e2 = fd.ingest_thought(
        {"id": "t2", "ts": now + 2.0, "source": "fusion_engine", "topic": "trading.intent.published", "payload": {"snr_sigma": 4.4, "symbol": "BTCUSD"}},
        now_ts=now + 2.0,
    )
    assert e2 is not None and e2.station == "S03"
    f2 = fd.step(now_ts=now + 2.0)
    assert f2["station"] == "S01"  # Dwell lock held!
    assert len(f2["next_queue"]) == 1
    assert f2["next_queue"][0]["station"] == "S03"

    # After min_dwell_s (8.5s) -> higher-salience queued event preempts smoothly!
    f3 = fd.step(now_ts=now + 9.0)
    assert f3["station"] == "S03"
    assert f3["receipt_count"] == 2
    assert fd.verify_receipt_chain() is True


def test_global_hold_preempts_immediately_and_releases_cleanly(tmp_path: Path) -> None:
    now = time.time()
    trace_path = tmp_path / "state" / "hnc_live_trace.jsonl"
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    trace_path.write_text(json.dumps({"gamma": 0.88, "lambda_t": 8.2}) + "\n", encoding="utf-8")

    fd = FocusDirector(repo_root=tmp_path, min_dwell_s=8.0, write_release_ledger_on_hold=False)
    fd.ingest_thought(
        {"id": "t1", "ts": now, "source": "solar", "topic": "solar.flare", "payload": {"snr_sigma": 3.5}},
        now_ts=now,
    )
    f1 = fd.step(now_ts=now)
    assert f1["station"] == "S01"

    # Trip GLOBAL HOLD immediately mid-dwell -> locks S05 crimson HARD_HOLD fail-closed
    tripped = fd.trip_global_hold(reason="operator_test_veto", actor="qa_operator")
    assert tripped["ok"] is True
    assert tripped["frame"]["posture"] == "HARD_HOLD"
    assert tripped["frame"]["station"] == "S05"
    assert tripped["frame"]["decision"]["verdict"] == "HOLD_VETO"
    assert tripped["frame"]["camera"]["reticle_state"] == "HARD_HOLD"
    assert fd.verify_receipt_chain() is True

    # Persisted hold survives reload
    fd2 = FocusDirector(repo_root=tmp_path, min_dwell_s=8.0, write_release_ledger_on_hold=False)
    f_reload = fd2.step(now_ts=now + 1.0)
    assert f_reload["posture"] == "HARD_HOLD"

    # Release hold returns cleanly to AUTONOMOUS_WATCH
    rel = fd2.release_global_hold(reason="all_clear", actor="qa_operator")
    assert rel["ok"] is True
    assert rel["frame"]["posture"] == "AUTONOMOUS_WATCH"
    assert fd2.verify_receipt_chain() is True


def test_rf_benchmark_and_veto_state_ingestion(tmp_path: Path) -> None:
    now = time.time()
    rf_audit = tmp_path / "state" / "rf_cx_local" / "runs" / "cx_local_sweep" / "shard_0000" / "rf_benchmark_audit.jsonl"
    rf_audit.parent.mkdir(parents=True, exist_ok=True)
    rf_audit.write_text(
        json.dumps({"g1_status": "EXEMPT_ARCHIVAL", "gate_trail": [{"gate_id": "G0", "metrics": {"z_lag_max": 51.1}, "reason": "clock_comb_veto"}]})
        + "\n",
        encoding="utf-8",
    )
    fd = FocusDirector(repo_root=tmp_path, write_release_ledger_on_hold=False)
    frame = fd.step(now_ts=now)
    assert frame["station"] == "S01"
    assert "hnc_rf_benchmark" in frame["trigger"]
    assert "51.10" in frame["trigger"]

    # Hard veto in aureon_veto_consensus_state.json forces HARD_HOLD automatically
    _write_json(
        tmp_path / "state" / "aureon_veto_consensus_state.json",
        {"hard_veto_active": True, "hard_veto_reason": "risk_envelope_breach", "queen_gate": {"actualized": False}},
    )
    frame2 = fd.step(now_ts=now + 1.0)
    assert frame2["posture"] == "HARD_HOLD"
    assert frame2["station"] == "S05"
    assert frame2["decision"]["hard_veto_active"] is True


def test_section_5c_4hz_60s_exponential_decay_and_hysteresis_simulation(tmp_path: Path) -> None:
    """Verify Section 5C 4 Hz (240-tick / 60s) anti-thrash hysteresis & S=2.0 HOLD preemption."""
    from aureon.core.focus_director import FocusEvent

    t_start = 1_798_030_000.0
    trace_path = tmp_path / "state" / "hnc_live_trace.jsonl"
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    trace_path.write_text(json.dumps({"gamma": 0.88, "lambda_t": 8.0}) + "\n", encoding="utf-8")

    fd = FocusDirector(repo_root=tmp_path, min_dwell_s=8.0, max_dwell_s=40.0, hysteresis_margin=0.12, write_release_ledger_on_hold=False)
    transitions: list[tuple[float, str]] = []
    prev_station: str | None = None

    # Seed Station 1 at t=0 (S=0.50)
    fd._enqueue(FocusEvent("init-s1", t_start, "S01", "01", "RF-SOLAR", "sim", "initial solar", 0.50, 2.0, 0.01, 0))

    for tick in range(240):  # 60s at 4 Hz
        t = t_start + tick * 0.25
        # At t=12.0s: S02 burst S=0.76 (> S_active(12)=0.50*exp(-1)=0.184 + 0.12) -> switches to S02!
        if tick == 48:
            fd._enqueue(FocusEvent("b-s2", t, "S02", "08", "DR_AURIS_7B", "sim", "auris pulse", 0.76, 3.2, 0.03, 1))
        # At t=14.0s (2s after switch): competing S03 burst S=0.88 -> MUST be suppressed by 8s dwell lock!
        if tick == 56:
            fd._enqueue(FocusEvent("b-s3-suppressed", t, "S03", "07", "FUSION_FLOW", "sim", "competing burst", 0.88, 3.9, 0.02, 1))
        # At t=45.0s: Tier-0 HOLD trigger S=2.0 -> MUST preempt immediately to S05!
        if tick == 180:
            fd._enqueue(FocusEvent("b-hold", t, "S05", "11", "GOVERNANCE_HOLD", "sim", "TIER-0 HOLD", 2.0, 6.0, 0.0, 3))

        frame = fd.step(now_ts=t)
        if frame["station"] != prev_station:
            transitions.append((round(t - t_start, 2), frame["station"]))
            prev_station = frame["station"]

        # Verify burst at t=14.0s did NOT switch station prematurely (stays S02 until dwell >= 8s at t=20s)
        if tick == 56:
            assert frame["station"] == "S02"
        # Verify Tier-0 HOLD at t=45.0s preempted immediately to S05
        if tick == 180:
            assert frame["station"] == "S05"
            assert frame["salience_s0"] == 2.0

    # Total transitions bounded cleanly (anti-thrash verified: S01 -> S02 -> S03 after dwell -> S05 at 45s)
    assert len(transitions) <= 5
    assert transitions[0] == (0.0, "S01")
    assert (12.0, "S02") in transitions
    assert (45.0, "S05") in transitions

