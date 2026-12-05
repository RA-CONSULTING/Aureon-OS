"""Organism wiring tests: wave seat, organ entry, port guard, status telemetry, launcher list."""

from __future__ import annotations

import json
import socket
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_wave_seat_and_connector_present():
    from aureon.core.organism_circulation import _DEFAULT_CONNECTORS, circulation_seats

    seats = {seat["name"]: seat for seat in circulation_seats()}
    assert "wave" in seats
    assert seats["wave"]["module"] == "aureon.wave.live_state"
    assert _DEFAULT_CONNECTORS.get("wave") is True


def test_wave_reading_from_status_file(tmp_path, monkeypatch):
    import aureon.core.organism_circulation as circulation

    status = tmp_path / "wave_live_status.json"
    status.write_text(
        json.dumps(
            {
                "step": 42,
                "snr_db": 8.1,
                "transmission_efficiency": 0.03,
                "modality": "rf",
                "closed_loop": True,
                "gate_a_passed": True,
                "gate_b_passed": True,
                "null_control_passed": True,
                "updated_utc": "2026-12-03T20:00:00+00:00",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(circulation, "_WAVE_STATUS_FILE", status)
    reading = circulation._wave_reading()
    assert reading["wave_step"] == 42
    assert reading["wave_snr_db"] == 8.1
    assert reading["wave_gate_a"] is True
    assert circulation._observed_loop("wave", reading) == "running"

    monkeypatch.setattr(circulation, "_WAVE_STATUS_FILE", tmp_path / "missing.json")
    missing = circulation._wave_reading()
    assert missing["wave_step"] is None
    assert circulation._observed_loop("wave", missing) == "idle"


def test_registry_entry_and_master_inventory():
    from aureon.launch.master import DASHBOARD_ORGANS, build_inventory
    from aureon_fusion.organ_registry import ORGANS

    spec = ORGANS["wave_dashboard"]
    assert spec["module"] == "aureon.wave.dashboard"
    assert spec["port"] == 13337
    assert spec["args"] == ["--port", "13337"]
    assert "AUREON_THOUGHT_BUS_PATH" in spec["env"]
    assert "wave_dashboard" in DASHBOARD_ORGANS

    components, error = build_inventory(ROOT)
    assert error is None
    names = [component.name for component in components]
    assert "organ/wave_dashboard" in names


def test_port_available_and_mind_hub_wrapper(monkeypatch):
    import aureon_fusion.organ_registry as registry

    # free ephemeral port
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    free_port = probe.getsockname()[1]
    probe.close()
    assert registry.port_available(free_port) is True

    # bound port is reported busy
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    busy_port = listener.getsockname()[1]
    try:
        assert registry.port_available(busy_port) is False
    finally:
        listener.close()

    called = []
    monkeypatch.setattr(registry, "port_available", lambda port: called.append(port) or True)
    assert registry.mind_hub_port_available() is True
    assert called == [13002]


def test_launcher_starts_the_wave_dashboard():
    text = (ROOT / "scripts" / "launch" / "aureon-local-organism.ps1").read_text(encoding="utf-8")
    assert "organ/wave_dashboard" in text


def test_wave_status_telemetry_writes_file_and_bus(tmp_path, monkeypatch):
    import aureon.wave.live_state as live_state

    status_path = tmp_path / "wave_live_status.json"
    monkeypatch.setenv("AUREON_WAVE_STATUS_PATH", str(status_path))
    monkeypatch.setattr(live_state, "WAVE_STATUS_INTERVAL_S", 0.05)
    monkeypatch.setattr(live_state, "WAVE_BUS_PUBLISH_INTERVAL_S", 0.0)

    run = live_state.WaveLiveRun(enable_status_telemetry=True)
    run.start()
    try:
        deadline = time.time() + 10
        payload = None
        while time.time() < deadline:
            if status_path.is_file():
                try:
                    payload = json.loads(status_path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    payload = None
                if payload and payload.get("step", 0) > 0:
                    break
            time.sleep(0.05)
        assert payload is not None, "status file never appeared"
        assert payload["ok"] is True
        assert payload["step"] > 0
        assert payload["modality"] == "rf"
        assert "updated_utc" in payload
    finally:
        run.stop()

    from aureon.core.aureon_thought_bus import get_thought_bus

    recent = get_thought_bus().get_recent(200)
    topics = [
        item.get("topic", "") if isinstance(item, dict) else getattr(item, "topic", "")
        for item in recent
    ]
    assert "obsidian_wave.substrate_live" in topics


def test_wave_status_telemetry_disabled_by_default(tmp_path, monkeypatch):
    import aureon.wave.live_state as live_state

    status_path = tmp_path / "should_not_exist.json"
    monkeypatch.setenv("AUREON_WAVE_STATUS_PATH", str(status_path))
    run = live_state.WaveLiveRun()  # telemetry opt-in only
    run.start()
    try:
        time.sleep(0.4)
    finally:
        run.stop()
    assert not status_path.exists()
