"""SaaS substrate surface tests: builder shape, degradation, gateway, organism/pulse, tenancy."""

from __future__ import annotations

import json
import time

import pytest

# Cold imports (pandas via the organism/mycelium chain) and the repo scan can be
# slow on a busy host; these are contract tests, not latency tests.
pytestmark = pytest.mark.timeout(180)


def _write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


@pytest.fixture()
def staged_substrates(tmp_path, monkeypatch):
    import aureon.saas.substrates as substrates

    wave_status = tmp_path / "wave_live_status.json"
    dwc_status = tmp_path / "dwc_live_status.json"
    reports = tmp_path / "reports"

    _write(
        wave_status,
        {
            "ok": True,
            "modality": "rf",
            "closed_loop": True,
            "step": 1234,
            "snr_db": 8.4,
            "transmission_efficiency": 0.031,
            "gate_a_passed": True,
            "gate_b_passed": True,
            "null_control_passed": True,
            "material_note": "sealed_reference_fixture",
            "updated_utc": "2026-12-03T20:00:00+00:00",
        },
    )
    _write(
        dwc_status,
        {
            "ok": True,
            "cell": "obsidian:BV:2",
            "phase": "planes",
            "success": 0.9989,
            "energy_on_answer": 0.05,
            "best_success": 0.999,
            "total_cycles": 160000,
            "updated_utc": "2026-12-03T20:00:00+00:00",
        },
    )
    _write(
        reports / "wave.json",
        {"schema": "aureon.wave-proof.v1", "status": "pass", "critical_checks": {"a": True, "b": True}},
    )
    _write(
        reports / "dwc.json",
        {
            "schema": "aureon.dwc-proof.v1",
            "status": "pass",
            "critical_checks": {"a": True},
            "headline": {"n2_bv": 0.994, "n2_grover": 0.993, "n3_grover": 0.891},
        },
    )
    _write(
        reports / "hnc_calibration.json",
        {
            "schema": "aureon.hnc-calibration.v1",
            "status": "hold",
            "installed": False,
            "fit": {"beta_clamped": False},
            "holdout": {"fitted_clamped_beta": {"r_squared": 0.999958}},
        },
    )
    _write(
        reports / "hnc_power.json",
        {"schema": "aureon.hnc-power.v1", "status": "pass", "gates": {"status": "pass"}},
    )

    monkeypatch.setattr(substrates, "WAVE_STATUS_PATH", wave_status)
    monkeypatch.setattr(substrates, "DWC_STATUS_PATH", dwc_status)
    monkeypatch.setattr(substrates, "REPORTS_DIR", reports)
    monkeypatch.setattr(substrates, "_swarm_calibration", lambda: {
        "state": "calibrated", "substrate": "simulated", "recipe_intact": True, "gamma_min": 0.65,
        "helios_confidence": 0.9, "composition": {"slice8": {"rig": 0, "device_built": 24, "shipped": 40,
                                                              "physical": 0}},
        "sentinels": [{"task": "grover", "N": 6, "nodes": 24, "success": 0.69, "helios": 0.66, "margin_se": 3.0}],
        "realdata": None, "ts": time.time()})
    monkeypatch.setattr(substrates, "_swarm_build", lambda: {"available": False})
    return substrates


def test_builder_consolidates_live_and_proofs(staged_substrates):
    payload = staged_substrates.build_substrates_payload()
    assert payload["available"] is True
    assert payload["truth_status"] == "real_derived"
    assert payload["wave"]["fresh"] is True
    assert payload["wave"]["live"]["step"] == 1234
    assert payload["wave"]["proof"]["status"] == "pass"
    assert payload["wave"]["proof"]["critical_checks_passed"] == 2
    assert payload["dwc"]["live"]["success"] == 0.9989
    assert payload["dwc"]["proof"]["headline"]["n2_bv"] == 0.994
    assert payload["hnc"]["calibration"]["status"] == "hold"
    assert payload["hnc"]["calibration"]["calibration"]["holdout_r_squared"] == 0.999958
    assert payload["hnc"]["power"]["gates_status"] == "pass"
    assert payload["swarm"]["calibration"]["sentinels"][0]["success"] == 0.69
    assert payload["swarm"]["calibration"]["composition"]["slice8"]["device_built"] == 24
    assert "device_build" not in payload["swarm"]
    json.dumps(payload)  # strict JSON safe


def test_builder_degrades_to_no_data_when_missing(tmp_path, monkeypatch):
    import aureon.saas.substrates as substrates

    monkeypatch.setattr(substrates, "WAVE_STATUS_PATH", tmp_path / "missing_wave.json")
    monkeypatch.setattr(substrates, "DWC_STATUS_PATH", tmp_path / "missing_dwc.json")
    monkeypatch.setattr(substrates, "REPORTS_DIR", tmp_path / "missing_reports")
    monkeypatch.setattr(substrates, "_swarm_calibration", lambda: None)
    monkeypatch.setattr(substrates, "_swarm_build", lambda: {"available": False})
    payload = substrates.build_substrates_payload()
    assert payload["available"] is False
    assert payload["truth_status"] == "no_data"
    assert payload["wave"]["available"] is False
    assert payload["dwc"]["proof"]["status"] == "unavailable"
    assert payload["swarm"] == {"available": False, "truth_status": "no_data"}
    json.dumps(payload)


def test_gateway_route_and_cognitive_surface(staged_substrates):
    from flask import Flask

    from aureon.saas.gateway import register_saas_routes

    app = Flask(__name__)
    register_saas_routes(app)
    client = app.test_client()

    response = client.get("/api/substrates")
    assert response.status_code == 200
    body = response.get_json()
    assert body["truth_status"] == "real_derived"
    assert body["dwc"]["proof"]["status"] == "pass"
    assert body["provenance"]["source_registry_count"] >= 0

    part = client.get("/api/cognition/substrates")
    assert part.status_code == 200
    assert part.get_json()["surface"] == "substrates"

    # The full /api/cognition payload builds the heavy connectome scan on this
    # host (>60s), so the registry contract is asserted directly instead.
    from aureon.saas.cognitive import _SURFACE_BUILDERS

    assert "substrates" in _SURFACE_BUILDERS

    organism = client.get("/api/organism").get_json()
    assert organism["substrates"]["dwc"]["live"]["phase"] == "planes"


def test_substrate_routes_are_tenant_visible():
    # Source contract: importing the full operator server pulls pandas and can
    # exceed the default test timeout on a busy host; the allowlist literals are
    # the contract we pin here.
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "aureon" / "operator" / "operator_server.py").read_text(
        encoding="utf-8"
    )
    assert '("GET", "/api/substrates")' in source
    assert '("GET", "/api/cognition/substrates")' in source


def test_measured_proof_index_knows_the_new_reports():
    from pathlib import Path

    source = Path(__file__).resolve().parents[1] / "aureon" / "evaluation" / "measured_proof.py"
    text = source.read_text(encoding="utf-8")
    for name in ('"dwc.json"', '"hnc_calibration.json"', '"hnc_power.json"', '"wave.json"'):
        assert name in text
    assert "wave_status" in text and "dwc_n2_bv" in text and "hnc_calibration_status" in text
