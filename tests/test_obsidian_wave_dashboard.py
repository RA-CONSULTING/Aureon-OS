"""Dashboard tests: browser HTTP surface + rich TUI frame, all backed by the live WaveLiveRun loop."""

import json
import time
import urllib.error
import urllib.request

import pytest

from aureon.wave.dashboard import start_background_server, stop_background_server
from aureon.wave.live_state import WaveLiveRun
from aureon.wave.tui import render_once

REQUIRED_STATE_KEYS = {
    "config",
    "step",
    "phases",
    "intensities",
    "snr_db",
    "transmission_efficiency",
    "snr_history",
    "plate",
    "gate_report",
    "hnc_telemetry",
    "provenance",
    "error",
    "ts",
}


def _wait_for(predicate, timeout=10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.1)
    return False


def test_browser_dashboard_serves_live_loop():
    run = WaveLiveRun(modality="rf", closed_loop=True, target_ch=2)
    run.start()
    thread, ctx, stop_evt = start_background_server(run, port=0)
    try:
        port = ctx["port"]
        html = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10).read().decode("utf-8")
        assert "OBSIDIAN WAVE" in html
        assert "<canvas" in html
        assert "/api/state" in html

        assert _wait_for(lambda: run.snapshot()["step"] > 0)
        state = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=10).read().decode("utf-8"))
        assert set(state) >= REQUIRED_STATE_KEYS
        assert state["step"] > 0
        assert len(state["phases"]) == 8 and len(state["intensities"]) == 4
        assert state["provenance"]["digest_sha256"]

        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/config",
            data=json.dumps({"modality": "acoustic", "closed_loop": False, "target_ch": 0}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        response = json.loads(urllib.request.urlopen(request, timeout=10).read().decode("utf-8"))
        assert response["ok"] is True
        assert response["config"]["modality"] == "acoustic"
        assert response["config"]["closed_loop"] is False
        assert response["config"]["target_ch"] == 0
        assert _wait_for(lambda: run.snapshot()["config"]["modality"] == "acoustic")

        bad = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/config",
            data=b'{"modality":"microwave"}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(bad, timeout=10)
            raise AssertionError("expected 400 for invalid modality")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
    finally:
        stop_background_server(thread, stop_evt)
        run.stop()


def test_dashboard_state_is_json_serializable_and_live_data_only():
    run = WaveLiveRun(modality="rf")
    run.start()
    try:
        assert _wait_for(lambda: run.snapshot()["step"] > 0)
        snapshot = run.snapshot()
        payload = json.dumps(snapshot)  # must serialize for aiohttp json_response
        assert isinstance(payload, str)
        # The plate cross-section is measured material data, not decoration:
        plate = snapshot["plate"]
        assert len(plate["roughness_m"]) == 256 and len(plate["masks"]) == 4
        assert plate["slit_period_m"] == pytest.approx(0.045)
    finally:
        run.stop()


def test_tui_renders_one_frame():
    frame = render_once(seconds=1.0)
    assert "OBSIDIAN WAVE" in frame
    assert "routing SNR @ target" in frame
    assert len(frame.splitlines()) >= 5
