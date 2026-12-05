"""Refuse-to-fabricate render tests + wave measured-material loader tests."""

import math
import sys
import types

import pytest


@pytest.fixture()
def production_posture(monkeypatch):
    """Force the live-data policy into a production posture (no pytest exemption)."""
    monkeypatch.delenv("AUREON_ALLOW_SIM_FALLBACK", raising=False)
    monkeypatch.setenv("AUREON_RUNTIME_PROFILE", "production")
    yield


def test_visualizer_refuses_simulated_market_data_in_production(production_posture):
    import aureon.harmonic.aureon_sacred_waveform_visualizer as viz

    shell = types.SimpleNamespace(get_wave_scanner_data=lambda: {})
    with pytest.raises(RuntimeError, match="simulated_wave_data_refused"):
        viz.LiveSacredWaveformVisualizer.generate_demo_data(shell)


def test_visualizer_demo_data_allowed_only_in_declared_fixture_posture(monkeypatch):
    import aureon.harmonic.aureon_sacred_waveform_visualizer as viz

    monkeypatch.setenv("AUREON_ALLOW_SIM_FALLBACK", "1")
    monkeypatch.delenv("AUREON_RUNTIME_PROFILE", raising=False)
    shell = types.SimpleNamespace(get_wave_scanner_data=lambda: {})
    payload = viz.LiveSacredWaveformVisualizer.generate_demo_data(shell)
    assert payload["symbol"] == "BTC/USD"


def test_live_monitor_formatters_render_no_data_not_zeros():
    from aureon.monitors.aureon_live_monitor import format_pct, format_usd

    assert format_usd(None) == "no data"
    assert format_usd("n/a") == "no data"
    assert format_usd(float("nan")) == "no data"
    assert format_usd(5) == "$5.00"
    assert format_pct(None) == "no data"
    assert format_pct(float("inf")) == "no data"
    assert format_pct(2.5) == "+2.50%"


def test_harmonic_visual_ui_temporal_river_no_data(production_posture):
    from aureon.harmonic.aureon_harmonic_visual_ui import HarmonicVisualUI

    ui = HarmonicVisualUI(width=120, height=40)
    ui.state.temporal_past = None
    ui.state.temporal_present = None
    ui.state.temporal_future = None
    river = ui.render_temporal_river()
    assert river.count("no data") == 3
    assert " PAST " and "PRESENT" and "FUTURE"

    # Measured present renders; absent past/future stay labeled.
    ui.state.temporal_present = 10.0
    river2 = ui.render_temporal_river()
    assert "no data" in river2
    assert "PRESENT" in river2 and "no data" in river2.split("PRESENT")[1]


def test_harmonic_visual_ui_radar_copy_honest_temporals():
    from aureon_radar.harmonic.aureon_harmonic_visual_ui import HarmonicVisualUI as RadarUI

    ui = RadarUI(width=120, height=40)
    assert ui.state.temporal_past is None
    assert ui.state.temporal_present is None
    assert ui.state.temporal_future is None
    assert "no data" in ui.render_temporal_river()


def test_wave_loader_falls_back_to_labeled_fixture_pending_measured_values():
    from aureon.wave.live_state import WaveLiveRun

    run = WaveLiveRun(modality="rf")
    snap = {"step": 0}
    run.start()
    deadline = None
    import time

    deadline = time.time() + 10
    while time.time() < deadline:
        snap = run.snapshot()
        if snap["step"] > 0:
            break
        time.sleep(0.1)
    try:
        assert snap["step"] > 0
        assert "sealed_reference_fixture" in snap["material_note"]
        assert snap["provenance"]["source_kind"] == "test-fixture"
    finally:
        run.stop()


def test_wave_loader_accepts_complete_measured_row(tmp_path, monkeypatch):
    measured_csv = tmp_path / "measured_plate.csv"
    measured_csv.write_text(
        "# operator-measured plate\n"
        "sample_id,source_kind,sio2_wt_pct,fe3o4_vol_frac,epsilon_r,tan_delta,density_kg_m3,velocity_m_s,plate_thickness_m,roughness_std_m\n"
        "my_plate_01,derived,71.2,0.052,5.5,0.012,2350.0,5600.0,0.011,0.0006\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("AUREON_WAVE_MATERIAL_CSV", str(measured_csv))
    from aureon.wave.live_state import load_measured_material

    conversion, note = load_measured_material()
    assert conversion is not None
    assert conversion.valid
    assert conversion.provenance.sample_id == "my_plate_01"
    assert conversion.provenance.source_kind == "derived"
    assert conversion.provenance.raw_format == "csv_row"
    assert note.startswith("measured_material:")


def test_wave_loader_rejects_placeholder_rows(tmp_path, monkeypatch):
    placeholder_csv = tmp_path / "placeholder.csv"
    placeholder_csv.write_text(
        "sample_id,source_kind,sio2_wt_pct,fe3o4_vol_frac,epsilon_r,tan_delta,density_kg_m3,velocity_m_s,plate_thickness_m,roughness_std_m\n"
        "plate_01,derived,,,,,,,,\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("AUREON_WAVE_MATERIAL_CSV", str(placeholder_csv))
    from aureon.wave.live_state import load_measured_material

    conversion, note = load_measured_material()
    assert conversion is None
    assert "awaiting_measured_values" in note
