"""Offline parity & precision tests for unified fractional Kp ingestion across Aureon-OS.

Verifies zero integer truncation (0.33 / 0.67 preserved), zero ``estimated_kp: None``
fallback traps, zero fabricated 1.0/2.0 defaults, live ``hnc_core_state.json`` protection,
and consistent dual-authority Kp metadata flow into Dr. Auris Throne and Aureon 7B.
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from aureon.data_feeds import aureon_space_weather_bridge as sw_bridge
from aureon.data_feeds.aureon_research_solar_bridge import (
    _parse_kp_dual_authority,
    extract_latest_noaa_kp,
    extract_precise_kp_from_row,
    read_unified_kp_telemetry,
)
from aureon.data_feeds.global_feed_audit_and_landscape import (
    compute_macro_climate_geo_energy_correlations,
)
from aureon.intelligence.auris_aureon_7b_bridge import _build_sources_and_narrative
from aureon.intelligence.big_wheel_goal_nexus import sync_hnc_core_state_bridge
from aureon.intelligence.dr_auris_throne import _space_weather_evidence_receipt
from aureon.intelligence.emotional_cognitive_architecture import (
    refresh_stargazing_sky_context,
)
from aureon.launch import checkout_daemons
from aureon_fusion import faculty_refresh, flight_recorder, hnc_core

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_root_module(name: str, filename: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / filename)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_extract_precise_kp_handles_fractional_zero_and_none_traps() -> None:
    assert extract_precise_kp_from_row({"kp_index": 0, "estimated_kp": 0.33, "kp": "0P"}) == 0.33
    assert extract_precise_kp_from_row({"kp_index": 0, "estimated_kp": 0.67, "kp": "1M"}) == 0.67
    assert extract_precise_kp_from_row({"kp_index": 0, "estimated_kp": 0.0, "kp": "0Z"}) == 0.0
    assert extract_precise_kp_from_row({"kp_index": 1, "estimated_kp": None, "kp": "1Z"}) == 1.0
    assert extract_precise_kp_from_row({"kp": "0P", "kp_index": 0}) == 0.0
    assert extract_precise_kp_from_row({"estimated_kp": True, "kp_index": False}) is None

    # Out-of-order NOAA 1m rows select newest timestamp, not list tail
    rows = [
        {"time_tag": "2026-12-18T20:16:00", "kp_index": 0, "estimated_kp": 0.33, "kp": "0P"},
        {"time_tag": "2026-12-18T20:10:00", "kp_index": 0, "estimated_kp": 0.0, "kp": "0Z"},
    ]
    parsed = extract_latest_noaa_kp(rows)
    assert parsed is not None
    assert parsed["estimated_kp"] == 0.33
    assert parsed["kp_index"] == 0.33
    assert parsed["kp_index_int"] == 0
    assert parsed["kp_label"] == "0P"
    assert parsed["time_tag"] == "2026-12-18T20:16:00"

    dual = _parse_kp_dual_authority(
        rows,
        {"Kp": [0.0], "datetime": ["2026-12-18T18:00:00Z"], "status": ["pre"]},
    )
    assert dual["noaa_kp"] == 0.33
    assert dual["gfz_kp"] == 0.0
    assert dual["consensus_kp"] == 0.33
    assert dual["kp_divergence"] == 0.33
    assert dual["noaa_kp_label"] == "0P"
    assert dual["noaa_kp_int"] == 0


def test_read_unified_kp_telemetry_picks_newest_and_never_fabricates(tmp_path: Path) -> None:
    empty = read_unified_kp_telemetry(tmp_path)
    assert empty["available"] is False
    assert empty["truth_status"] == "no_data"
    assert empty["kp_index"] is None
    assert empty["consensus_kp"] is None
    assert empty["generated_values"] is False

    now = time.time()
    (tmp_path / "state").mkdir(parents=True, exist_ok=True)
    # Older research snapshot (20:12Z, 0.0) + GFZ Potsdam (0.0)
    (tmp_path / "state" / "aureon_research_solar_telemetry.json").write_text(
        json.dumps(
            {
                "kp_telemetry": {
                    "available": True,
                    "noaa_kp": 0.0,
                    "noaa_time_tag": "2026-12-18T20:12:00",
                    "gfz_kp": 0.0,
                    "gfz_time_tag": "2026-12-18T18:00:00Z",
                    "gfz_status": "pre",
                    "consensus_kp": 0.0,
                    "kp_divergence": 0.0,
                }
            }
        ),
        encoding="utf-8",
    )
    # Newer feeder snapshot (20:16Z, estimated_kp=0.33, floored kp_index=0)
    (tmp_path / "real_time_data.json").write_text(
        json.dumps(
            {
                "summary": {
                    "kp": {
                        "timestamp": "2026-12-18T20:16:00",
                        "kp_index": 0,
                        "estimated_kp": 0.33,
                        "kp": "0P",
                    },
                    "solar_wind": {"speed": 304.8, "density": 1.52},
                }
            }
        ),
        encoding="utf-8",
    )
    # Stale/floored checkout snapshot (20:15Z, 0)
    (tmp_path / "state" / "sero_space_weather.json").write_text(
        json.dumps(
            {
                "reading": {
                    "kp_index": 0,
                    "time_tag": "2026-12-18T20:15:00",
                }
            }
        ),
        encoding="utf-8",
    )
    # Lagging 3-hr solar_cme snapshot with newer file generated_at must NOT beat live 1m NOAA
    (tmp_path / "state" / "aureon_solar_cme_harmonic_calibration.json").write_text(
        json.dumps(
            {
                "generated_at": "2026-12-18T20:59:59+00:00",
                "live_space_weather_telemetry": {
                    "current_kp": 1.0,
                    "kp_3h_noaa": 1.0,
                },
            }
        ),
        encoding="utf-8",
    )

    unified = read_unified_kp_telemetry(tmp_path, max_age_sec=900.0, now=now)
    assert unified["available"] is True
    assert unified["truth_status"] == "live"
    assert unified["kp_index"] == 0.33
    assert unified["noaa_kp"] == 0.33
    assert unified["kp_label"] == "0P"
    assert unified["gfz_kp"] == 0.0
    assert unified["consensus_kp"] == 0.33
    assert unified["kp_divergence"] == 0.33
    assert unified["solar_wind_speed_km_s"] == 304.8
    assert unified["source"] == "real_time_data_feeder"


def test_checkout_daemons_preserves_fractional_kp_and_gfz_metadata(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = [
        {"time_tag": "2026-12-18T20:16:00", "kp_index": 0, "estimated_kp": 0.67, "kp": "1M"},
        {"time_tag": "2026-12-18T20:10:00", "kp_index": 0, "estimated_kp": 0.0, "kp": "0Z"},
    ]

    class _FakeResp(io.BytesIO):
        def __enter__(self) -> _FakeResp:
            return self

        def __exit__(self, *args: Any) -> bool:
            return False

    (tmp_path / "state").mkdir(parents=True, exist_ok=True)
    (tmp_path / "state" / "aureon_research_solar_telemetry.json").write_text(
        json.dumps(
            {
                "kp_telemetry": {
                    "gfz_kp": 0.333,
                    "gfz_time_tag": "2026-12-18T18:00:00Z",
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(checkout_daemons, "REPO", tmp_path)
    monkeypatch.setattr(
        checkout_daemons.urllib.request,
        "urlopen",
        lambda *a, **k: _FakeResp(json.dumps(payload).encode("utf-8")),
    )

    out = checkout_daemons._noaa_kp()
    assert out is not None
    assert out["kp_index"] == 0.67
    assert out["estimated_kp"] == 0.67
    assert out["kp_index_int"] == 0
    assert out["kp_label"] == "1M"
    assert out["gfz_kp"] == 0.333
    assert out["consensus_kp"] == 0.67
    assert out["kp_divergence"] == 0.337

    solar_sys = checkout_daemons._solar_system_telemetry()
    assert solar_sys is not None
    assert solar_sys["kp_index"] == 0.67
    assert solar_sys["estimated_kp"] == 0.67
    assert solar_sys["kp_divergence"] == 0.337


def test_feeder_sero_faculty_hnc_core_and_flight_recorder_parity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = [
        {"time_tag": "2026-12-18T20:16:00", "kp_index": 0, "estimated_kp": 0.33, "kp": "0P"},
        {"time_tag": "2026-12-18T20:12:00", "kp_index": 0, "estimated_kp": 0.0, "kp": "0Z"},
    ]

    feeder = _load_root_module("rtd_kp_parity_test", "real_time_data_feeder.py")
    try:
        summary = feeder.extract_kp_summary(rows)
        assert summary["estimated_kp"] == 0.33
        assert summary["canonical_kp"] == 0.33
        assert summary["kp_index"] == 0
        assert summary["timestamp"] == "2026-12-18T20:16:00"
    finally:
        sys.modules.pop("rtd_kp_parity_test", None)

    sero = _load_root_module("sero_kp_parity_test", "sero_space_weather.py")
    try:
        monkeypatch.setattr(sero, "communion_get_json", lambda *a, **k: rows)
        monkeypatch.setattr(sero, "fetch_cme_alerts", lambda *a, **k: [])
        snap = sero.fetch_space_weather()
        assert snap.kp_index == 0.33
    finally:
        sys.modules.pop("sero_kp_parity_test", None)

    # Faculty refresh picks estimated_kp=0.33 over integer kp_index=0
    fr_kp = faculty_refresh._latest_kp(rows)
    assert fr_kp is not None
    assert fr_kp["estimated_kp"] == 0.33
    assert fr_kp["canonical_kp"] == 0.33

    # Flight recorder prints fractional estimated_kp
    rec_summary = flight_recorder._value_summary(
        "real_time_data",
        {"summary": {"kp": summary, "solar_wind": {"speed": 310.0}, "xray": {"flux": 1e-7}, "quakes": {"count": 2}}},
    )
    assert "kp_index=0.33" in rec_summary

    # hnc_core handles {"estimated_kp": None, "kp_index": 1} cleanly AND prefers 0.33 when present
    rtd_path = tmp_path / "real_time_data.json"
    now_iso = datetime.now(UTC).isoformat()
    rtd_path.write_text(
        json.dumps(
            {
                "timestamp": now_iso,
                "summary": {
                    "kp": {"timestamp": now_iso, "kp_index": 1, "estimated_kp": None, "kp": "1Z"},
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(hnc_core, "LIVE_DATA_PATH", rtd_path)
    monkeypatch.setattr(hnc_core, "SCHUMANN_STATE_PATH", tmp_path / "missing_sch.json")
    monkeypatch.setattr(hnc_core, "KNOWLEDGE_PULSE_PATH", tmp_path / "missing_kp.json")
    monkeypatch.setattr(hnc_core, "RADAR_SIGNALS_PATH", tmp_path / "missing_ms.jsonl")
    monkeypatch.setattr(hnc_core, "PLANETARY_SIGNALS_PATH", tmp_path / "missing_ps.jsonl")
    _readings, meta = hnc_core.gather_readings()
    assert meta["kp"] == 1.0
    assert meta["kp_label"] == "1Z"
    rtd_path.write_text(
        json.dumps(
            {
                "timestamp": now_iso,
                "summary": {
                    "kp": {"timestamp": now_iso, "kp_index": 0, "estimated_kp": 0.33, "kp": "0P"},
                },
            }
        ),
        encoding="utf-8",
    )
    _readings2, meta2 = hnc_core.gather_readings()
    assert meta2["kp"] == 0.33
    assert meta2["kp_label"] == "0P"


def test_space_weather_bridge_handles_none_estimated_kp_and_attaches_consensus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    now_dt = datetime.now(UTC).replace(microsecond=0)
    older_dt = now_dt - timedelta(minutes=5)

    class _Resp:
        def __init__(self, payload: Any) -> None:
            self._payload = payload
            self.headers: dict[str, str] = {}

        def raise_for_status(self) -> None:
            return None

        def json(self) -> Any:
            return self._payload

    monkeypatch.setattr(
        sw_bridge.requests,
        "get",
        lambda *a, **k: _Resp(
            [
                {"time_tag": now_dt.isoformat(), "estimated_kp": 0.33, "kp_index": 0, "kp": "0P"},
                {"time_tag": older_dt.isoformat(), "estimated_kp": None, "kp_index": 1, "kp": "1Z"},
            ]
        ),
    )
    bridge = sw_bridge.SpaceWeatherBridge()
    got = bridge._fetch_kp_index()
    assert got == {"current_kp": 0.33, "source_timestamp": now_dt.isoformat()}

    monkeypatch.setattr(
        "aureon.data_feeds.aureon_research_solar_bridge.load_cached_research_solar_telemetry",
        lambda max_age_sec=900.0: {"kp_telemetry": {"gfz_kp": 0.667}},
    )
    reading = sw_bridge.SpaceWeatherReading(
        timestamp=time.time(),
        kp_index=0.33,
        kp_category="Quiet",
        solar_wind_speed=305.0,
        solar_wind_density=1.6,
        bz_component=-0.5,
        solar_flares_24h=0,
        geomagnetic_storm_3day="quiet",
        active_sources=["NOAA-KP", "NOAA-SolarWind"],
        source_timestamps={"NOAA-KP": now_dt.isoformat(), "NOAA-SolarWind": now_dt.isoformat()},
    )
    bridge.attach_cached_research_telemetry(reading)
    assert reading.gfz_kp_index == 0.667
    assert reading.consensus_kp_index == 0.667
    assert reading.kp_divergence == 0.337


def test_big_wheel_stargazing_and_audit_read_live_kp_and_protect_fusion_state(tmp_path: Path) -> None:
    sdir = tmp_path / "state"
    fusion_dir = tmp_path / "aureon_fusion" / "state"
    sdir.mkdir(parents=True, exist_ok=True)
    fusion_dir.mkdir(parents=True, exist_ok=True)

    # Live hnc_core daemon state with integer "step" must NOT be overwritten
    live_fusion_doc = {"organ": "hnc_core", "step": 5111, "inputs": {"kp": 0.33}}
    (fusion_dir / "hnc_core_state.json").write_text(json.dumps(live_fusion_doc), encoding="utf-8")

    (sdir / "aureon_metacognition_state.json").write_text(
        json.dumps({"hnc_substrate": {"coherence_gamma": 0.72, "consciousness_psi": 0.75, "symbolic_life_score": 0.61}}),
        encoding="utf-8",
    )
    (sdir / "sero_space_weather.json").write_text(
        json.dumps({"reading": {"kp_index": 0.33, "estimated_kp": 0.33, "time_tag": "2026-12-18T20:16:00"}}),
        encoding="utf-8",
    )
    (sdir / "aureon_research_solar_telemetry.json").write_text(
        json.dumps({"kp_telemetry": {"noaa_kp": 0.33, "noaa_time_tag": "2026-12-18T20:16:00", "gfz_kp": 0.0}}),
        encoding="utf-8",
    )

    sync_res = sync_hnc_core_state_bridge(tmp_path)
    assert sync_res["synced"] is True
    # Live fusion hnc_core_state.json stayed untouched
    assert json.loads((fusion_dir / "hnc_core_state.json").read_text(encoding="utf-8"))["step"] == 5111
    # state/hnc_core_state.json got real fractional Kp (not hallucinated 2.0) and None for absent solar wind
    synced_doc = json.loads((sdir / "hnc_core_state.json").read_text(encoding="utf-8"))
    assert synced_doc["inputs"]["kp"] == 0.33
    assert synced_doc["inputs"]["gfz_kp"] == 0.0
    assert synced_doc["inputs"]["consensus_kp"] == 0.33
    assert synced_doc["inputs"]["kp_divergence"] == 0.33
    assert synced_doc["inputs"]["solar_wind_speed"] is None

    # Stargazing sky context reads "reading" (not "payload") and preserves 0.33
    sky = refresh_stargazing_sky_context(tmp_path, force=True)
    assert sky["celestial_oracles"]["geomagnetic_kp_index"] == 0.33
    assert sky["celestial_oracles"]["kp_calibration"]["gfz_kp"] == 0.0

    # Global feed audit preserves 0.33 and does not invent 2.0 when missing
    corr = compute_macro_climate_geo_energy_correlations(
        energy_flow={},
        macro={},
        geo_news={},
        climate={},
        space_wx={"reading": {"estimated_kp": 0.67, "gfz_kp": 0.333, "consensus_kp": 0.67, "kp_divergence": 0.337}},
        microstructure={},
    )
    assert corr["channels"]["geophysical_space_weather_regime"]["kp_index"] == 0.67
    assert corr["channels"]["geophysical_space_weather_regime"]["gfz_kp"] == 0.333


def test_dr_auris_receipt_and_7b_narrative_carry_dual_authority_kp() -> None:
    now = time.time()
    ts_iso = datetime.fromtimestamp(now - 5.0, tz=UTC).isoformat().replace("+00:00", "Z")
    receipt = _space_weather_evidence_receipt(
        {
            "timestamp": now - 1.0,
            "truth_status": "live",
            "generated_values": False,
            "kp_index": 0.33,
            "gfz_kp_index": 0.0,
            "consensus_kp_index": 0.33,
            "kp_divergence": 0.33,
            "kp_category": "Quiet",
            "solar_wind_speed": 304.8,
            "bz_component": -0.7,
            "active_sources": ["NOAA-KP", "NOAA-SolarWind"],
            "source_timestamps": {"NOAA-KP": ts_iso, "NOAA-SolarWind": ts_iso},
        },
        cosmic_score_value=0.82,
        now=now,
        max_age_s=600.0,
    )
    assert receipt is not None
    assert receipt["kp_index"] == 0.33
    assert receipt["gfz_kp_index"] == 0.0
    assert receipt["consensus_kp_index"] == 0.33
    assert receipt["kp_divergence"] == 0.33

    # Realistic 7-second NTP/CDN Date clock skew must not fail-close space_weather,
    # while a fabricated +120s future timestamp is still strictly rejected.
    skewed_iso = datetime.fromtimestamp(now + 7.0, tz=UTC).isoformat().replace("+00:00", "Z")
    skewed = _space_weather_evidence_receipt(
        {
            "timestamp": now,
            "truth_status": "live",
            "generated_values": False,
            "kp_index": 0.33,
            "kp_category": "Quiet",
            "solar_wind_speed": 304.8,
            "bz_component": -0.7,
            "active_sources": ["NOAA-KP", "NOAA-SolarWind", "NOAA-Forecast"],
            "source_timestamps": {
                "NOAA-KP": ts_iso,
                "NOAA-SolarWind": ts_iso,
                "NOAA-Forecast": skewed_iso,
            },
        },
        cosmic_score_value=0.82,
        now=now,
        max_age_s=600.0,
    )
    assert skewed is not None
    far_future_iso = datetime.fromtimestamp(now + 120.0, tz=UTC).isoformat().replace("+00:00", "Z")
    rejected = _space_weather_evidence_receipt(
        {
            "timestamp": now,
            "truth_status": "live",
            "generated_values": False,
            "kp_index": 0.33,
            "kp_category": "Quiet",
            "solar_wind_speed": 304.8,
            "bz_component": -0.7,
            "active_sources": ["NOAA-KP", "NOAA-SolarWind", "NOAA-Forecast"],
            "source_timestamps": {
                "NOAA-KP": ts_iso,
                "NOAA-SolarWind": ts_iso,
                "NOAA-Forecast": far_future_iso,
            },
        },
        cosmic_score_value=0.82,
        now=now,
        max_age_s=600.0,
    )
    assert rejected is None

    throne_state = SimpleNamespace(
        data_available=True,
        receipt_id="auris:test:1",
        data_status="live",
        kp_index=0.33,
        gfz_kp_index=0.0,
        consensus_kp_index=0.33,
        kp_divergence=0.33,
        kp_category="Quiet",
        schumann_hz=7.83,
        earth_blessing=0.85,
        gate_open=True,
        advisory="OBSERVE",
        lambda_t=1.2,
        coherence_gamma=0.72,
        consciousness_psi=0.81,
    )
    sources, narrative = _build_sources_and_narrative(
        throne_state=throne_state,
        canonical=SimpleNamespace(available=False),
        research_solar={
            "feeds_live": 7,
            "feeds_total": 7,
            "truth_status": "live",
            "kp_telemetry": {
                "noaa_kp": 0.33,
                "gfz_kp": 0.0,
                "consensus_kp": 0.33,
                "kp_divergence": 0.33,
                "noaa_time_tag": "2026-12-18T20:16:00",
            },
            "goes_xrs_telemetry": {"flare_class": "B1.6"},
            "glotec_hubs_telemetry": {"mean_hub_tec_tecu": 14.2},
        },
        solar_obs={},
        solar_harm={},
    )
    assert "kp=0.330(Quiet)" in sources["S1_auris_throne"]
    assert "gfz_kp=0.000" in sources["S1_auris_throne"]
    assert "kp_divergence=0.330" in sources["S1_auris_throne"]
    assert "noaa_kp=0.33" in sources["S2_ionospheric_rf"]
    assert "consensus_kp=0.33" in sources["S2_ionospheric_rf"]
    assert "Kp 0.330" in narrative
