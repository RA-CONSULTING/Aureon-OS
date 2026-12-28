"""Offline regression tests for the upgraded Aureon-OS Solar & Trading Research Systems.

100% offline/mock-only: zero outbound HTTP calls and zero exchange orders.
"""

from __future__ import annotations

import asyncio
import gzip
import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from aureon.analytics.solar_cme_harmonic_calibrator import run_solar_cme_harmonic_calibration
from aureon.data_feeds.aureon_research_solar_bridge import (
    EXCHANGE_HUB_COORDS,
    GPS_L1_NS_PER_TECU,
    refresh_research_solar_telemetry,
)
from aureon.data_feeds.aureon_space_weather_bridge import SpaceWeatherBridge, SpaceWeatherReading
from aureon.queen.queen_solar_system_awareness import QueenSolarSystemAwareness
from aureon.strategies.category_probability_calibrator import calibrate_candidate_probability
from hnc_rf_benchmark.ingestors import SpaceWeatherAndGNSSParser

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_synthetic_crinex_gz(hour_utc: datetime, *, disturbed: bool = False) -> bytes:
    """Build a valid gzipped CRINEX v1.0 12-epoch 30S GPS L1/L2 stream inside hour_utc."""
    yy = hour_utc.year % 100
    mo = hour_utc.month
    dy = hour_utc.day
    hr = hour_utc.hour
    header = [
        "1.0                 COMPACT RINEX FORMAT                    CRINEX VERS   / TYPE",
        "     2.11           OBSERVATION DATA    M (MIXED)           RINEX VERSION / TYPE",
        "     2    L1    L2                                          # / TYPES OF OBSERV",
        "                                                            END OF HEADER",
    ]
    # Start at minute 25 inside the target UTC hour (within ±1800s of HH:30 center)
    body = [
        f"&{yy:2d} {mo:2d} {dy:2d} {hr:2d} 25  0.0000000  0  1G07",
        "",
        "3&100000000 3&77922078",
    ]
    # Build carrier phases: quiet linear rate vs strong ionospheric ROTI oscillation
    l1_prev = 100_000_000
    l2_prev = 77_922_078
    for k in range(1, 14):
        sec_tot = k * 30
        mm = 25 + sec_tot // 60
        ss = sec_tot % 60
        ss_patch = "&0" if ss == 0 else f"{ss:2d}"
        body.append(f"             {mm:2d} {ss_patch}")
        body.append("")
        if disturbed:
            # Alternating +/- 350 milli-cycles on L1 (~0.63 TECU/step -> ROTI > 0.5 TECU/min, below 0.60 slip? Use 180 mcyc!)
            # 1 cycle L1 = ~1.811 TECU; 120 milli-cycles -> 0.217 TECU step -> d2 <= 0.44 < 0.60 slip limit,
            # ROT = ±0.43 TECU/min -> ROTI ~ 0.45 TECU/min (> 0.142 Gate G5 30S threshold!)
            jitter = 120 if (k % 2 == 1) else -120
            l1_cur = l1_prev + 1_000_000 + jitter
            l2_cur = l2_prev + 779_221
            body.append(f"0&{l1_cur} 0&{l2_cur}")
            l1_prev = l1_cur
            l2_prev = l2_cur
        else:
            if k == 1:
                body.append("1000000 779221")
            else:
                body.append("0 0")
    return gzip.compress(("\n".join(header + body) + "\n").encode("ascii"))


def _make_glotec_geojson(hub_tecs: dict[str, tuple[float, float]]) -> dict[str, Any]:
    features = []
    for hub, (lat, lon) in EXCHANGE_HUB_COORDS.items():
        tec, anom = hub_tecs[hub]
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "tec": tec,
                    "anomaly": anom,
                    "hmF2": 320.5,
                    "NmF2": 7.5e11,
                    "quality_flag": 0,
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


def test_fetch_live_hourly_gnss_roti_30s_quiet_and_disturbed() -> None:
    now_dt = datetime(2026, 12, 18, 9, 15, 0, tzinfo=UTC)
    target_hr = now_dt - timedelta(hours=2)
    quiet_gz = _make_synthetic_crinex_gz(target_hr, disturbed=False)
    disturbed_gz = _make_synthetic_crinex_gz(target_hr, disturbed=True)
    hr_letter = chr(ord("a") + target_hr.hour)

    def _get_quiet(url: str) -> bytes | None:
        if f"wvgb352{hr_letter}.26d.gz" in url:
            return quiet_gz
        return None

    res_q = SpaceWeatherAndGNSSParser.fetch_live_hourly_gnss_roti_30s(
        now_utc=now_dt, bytes_getter=_get_quiet
    )
    assert res_q is not None
    assert res_q["station_id"] == "wvgb"
    assert res_q["gnss_cycle_slip_screened"] is True
    assert res_q["rinex_cadence"] == "30S"
    assert res_q["roti_tecu_min"] < 0.05
    assert res_q["scintillation_active"] is False

    def _get_disturbed(url: str) -> bytes | None:
        if f"wvgb352{hr_letter}.26d.gz" in url:
            return disturbed_gz
        return None

    res_d = SpaceWeatherAndGNSSParser.fetch_live_hourly_gnss_roti_30s(
        now_utc=now_dt, bytes_getter=_get_disturbed
    )
    assert res_d is not None
    assert res_d["roti_tecu_min"] >= 0.142
    assert res_d["scintillation_active"] is True


def test_research_solar_bridge_quiet_pass_and_disturbed_veto(tmp_path: Path) -> None:
    now_dt = datetime(2026, 12, 18, 9, 15, 0, tzinfo=UTC)
    now_ts = now_dt.timestamp()
    target_hr = now_dt - timedelta(hours=2)
    hr_letter = chr(ord("a") + target_hr.hour)
    quiet_gz = _make_synthetic_crinex_gz(target_hr, disturbed=False)
    disturbed_gz = _make_synthetic_crinex_gz(target_hr, disturbed=True)

    glotec_quiet = _make_glotec_geojson(
        {
            "NY4_Secaucus": (18.0, 1.2),
            "CME_Aurora": (17.5, 0.8),
            "LD4_London": (14.0, -0.5),
            "FR2_Frankfurt": (14.5, -0.4),
            "TY3_Tokyo": (22.0, 2.0),
        }
    )

    def _mock_quiet_json(url: str) -> Any:
        if "planetary_k_index_1m" in url:
            return [{"time_tag": "2026-12-18T09:10:00", "estimated_kp": 1.67}]
        if "kp.gfz.de" in url:
            return {"datetime": ["2026-12-18T06:00:00Z"], "Kp": [2.0], "status": ["pre"]}
        if "xrays-6-hour" in url:
            return [
                {
                    "time_tag": "2026-12-18T09:14:00Z",
                    "satellite": 18,
                    "flux": 2.2e-7,
                    "electron_contaminaton": False,
                    "energy": "0.1-0.8nm",
                }
            ]
        if "solar_probabilities" in url:
            return [{"date": "2026-12-18T00:00:00", "c_class_1_day": 20, "m_class_1_day": 5, "x_class_1_day": 1, "10mev_protons_1_day": 1}]
        if "solar-radio-flux" in url:
            return [
                {
                    "time_tag": "2026-12-18T08:00:00",
                    "common_name": "San Vito",
                    "details": [
                        {"frequency": 4995, "flux": 140, "observed_quality": "Good quality"},
                        {"frequency": 8800, "flux": 240, "observed_quality": "Good quality"},
                    ],
                }
            ]
        if "geojson_2d_urt.json" in url:
            return [{"url": "/products/glotec/geojson_2d_urt/map.geojson", "time_tag": "2026-12-18T08:45:00Z"}]
        if "map.geojson" in url:
            return glotec_quiet
        if "DONKI/CME" in url:
            return []
        if "enlil_time_series" in url:
            return [{"time_tag": "2026-12-19T12:00:00", "v_r": 420.0, "earth_particles_per_cm3": 6.5}]
        return None

    res_q = refresh_research_solar_telemetry(
        root=tmp_path,
        force=True,
        json_getter=_mock_quiet_json,
        bytes_getter=lambda u: quiet_gz if f"wvgb352{hr_letter}.26d.gz" in u else None,
        persist=True,
        now=now_ts,
    )
    assert res_q["generated_values"] is False
    assert res_q["orders_placed"] == 0
    assert res_q["truth_status"] == "real_derived"
    assert res_q["feeds_live"] == 7
    assert res_q["kp_telemetry"]["consensus_kp"] == 2.0
    assert res_q["kp_telemetry"]["kp_divergence"] == pytest.approx(0.33, abs=1e-3)
    assert res_q["goes_xrs_telemetry"]["flare_class"] == "B2.2"
    assert res_q["rstn_radio_telemetry"]["c_band_4995_sfu"] == 140.0
    assert res_q["rstn_radio_telemetry"]["x_band_8800_sfu"] == 240.0
    assert res_q["glotec_hubs_telemetry"]["hubs_sampled"] == 5
    expected_skew = round((22.0 - 14.0) * GPS_L1_NS_PER_TECU, 4)
    assert res_q["glotec_hubs_telemetry"]["max_hub_delay_skew_ns"] == pytest.approx(expected_skew, abs=1e-3)
    assert res_q["hnc_gate_g5"]["verdict"] == "PASS"
    assert res_q["trading_execution_guard"]["storm_veto_recommended"] is False
    assert (tmp_path / "state" / "aureon_research_solar_telemetry.json").is_file()

    # Disturbed scenario: M2.5 flare + RSTN burst + high GNSS ROTI -> HNC Gate G5 VETO
    def _mock_storm_json(url: str) -> Any:
        if "planetary_k_index_1m" in url:
            return [{"time_tag": "2026-12-18T09:10:00", "estimated_kp": 5.67}]
        if "kp.gfz.de" in url:
            return {"datetime": ["2026-12-18T06:00:00Z"], "Kp": [6.0], "status": ["pre"]}
        if "xrays-6-hour" in url:
            return [
                {
                    "time_tag": "2026-12-18T09:14:00Z",
                    "satellite": 18,
                    "flux": 2.5e-5,
                    "electron_contaminaton": False,
                    "energy": "0.1-0.8nm",
                }
            ]
        if "solar-radio-flux" in url:
            return [
                {
                    "time_tag": "2026-12-18T08:30:00",
                    "common_name": "Sagamore Hill",
                    "details": [
                        {"frequency": 4995, "flux": 420, "observed_quality": "Uncertain - burst progress"},
                        {"frequency": 8800, "flux": 610, "observed_quality": "Uncertain - burst progress"},
                    ],
                }
            ]
        return _mock_quiet_json(url)

    res_s = refresh_research_solar_telemetry(
        root=tmp_path,
        force=True,
        json_getter=_mock_storm_json,
        bytes_getter=lambda u: disturbed_gz if f"wvgb352{hr_letter}.26d.gz" in u else None,
        persist=False,
        now=now_ts,
    )
    assert res_s["hnc_gate_g5"]["verdict"] == "VETO"
    assert res_s["rstn_radio_telemetry"]["radio_burst_active"] is True
    assert res_s["goes_xrs_telemetry"]["m1_plus_flare_active"] is True
    assert res_s["trading_execution_guard"]["storm_veto_recommended"] is True
    assert res_s["trading_execution_guard"]["ionospheric_slippage_buffer_bps"] > 0.0


def test_queen_solar_system_awareness_no_fake_kp_and_real_ionosphere(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    awareness = QueenSolarSystemAwareness()
    assert "state" in awareness.state_file
    assert "/workspaces/aureon-trading" not in awareness.state_file

    # Offline providers must return None, never hardcoded calm 2.0
    def _offline(*_args: Any, **_kwargs: Any) -> Any:
        raise OSError("offline")

    monkeypatch.setattr("aureon.queen.queen_solar_system_awareness.requests.get", _offline)
    monkeypatch.setattr(SpaceWeatherAndGNSSParser, "fetch_gfz_kp", classmethod(lambda cls, *a, **k: (_ for _ in ()).throw(OSError("offline"))))
    kp = asyncio.run(awareness._fetch_kp_index())
    assert kp is None

    # Real research telemetry populates measured GloTEC TEC + ROTI + Gate G5 VETO
    storm_telemetry = {
        "kp_telemetry": {"consensus_kp": 5.33, "noaa_kp": 5.0, "gfz_kp": 5.33},
        "glotec_hubs_telemetry": {
            "available": True,
            "mean_hub_tec_tecu": 31.4,
            "max_abs_anomaly_tecu": 18.2,
            "max_hub_delay_skew_ns": 9.8,
        },
        "gnss_roti_telemetry": {
            "available": True,
            "station_id": "wvgb",
            "roti_tecu_min": 0.245,
            "gnss_cycle_slip_screened": True,
        },
        "rstn_radio_telemetry": {
            "available": True,
            "c_band_4995_sfu": 360.0,
            "x_band_8800_sfu": 540.0,
            "radio_burst_active": True,
        },
        "goes_xrs_telemetry": {"xrsb_flux_w_m2": 3.0e-5},
        "hnc_gate_g5": {"verdict": "VETO", "reason": "kp_geomagnetic_storm"},
    }
    iono = asyncio.run(awareness.assess_ionosphere(research_telemetry=storm_telemetry))
    assert iono is not None
    assert iono.tec_units == pytest.approx(31.4)
    assert iono.roti_tecu_min == pytest.approx(0.245)
    assert iono.hnc_g5_verdict == "VETO"
    assert iono.hft_impact == "Major"

    async def _noop_schumann() -> None:
        awareness.schumann_current = None
        return None

    async def _keep_iono() -> Any:
        return iono

    monkeypatch.setattr(awareness, "fetch_schumann_data", _noop_schumann)
    monkeypatch.setattr(awareness, "assess_ionosphere", _keep_iono)
    vetoed, reason = asyncio.run(awareness.queen_cosmic_veto({"symbol": "BTC/USD"}))
    assert vetoed is True
    assert "Gate G5 VETO" in reason


def test_solar_system_collector_new_research_parsers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SERO_WORKSPACE", str(tmp_path))
    spec = importlib.util.spec_from_file_location("ssc_upgrade_test", REPO_ROOT / "aureon" / "daemons" / "solar_system_collector.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    c = mod.SolarSystemCollector.__new__(mod.SolarSystemCollector)

    xray = c._parse_xray(
        [
            {"time_tag": "2026-12-18T09:10:00Z", "energy": "0.05-0.4nm", "flux": 1e-8},
            {"time_tag": "2026-12-18T09:14:00Z", "energy": "0.1-0.8nm", "flux": 2.4e-5, "electron_contaminaton": False},
        ]
    )
    assert xray["flare_class"] == "M"
    assert xray["electron_contaminated"] is False

    rstn = c._parse_rstn_solar_radio(
        [
            {
                "time_tag": "2026-12-18T04:09:00",
                "common_name": "Learmonth",
                "details": [
                    {"frequency": 4995, "flux": 320, "observed_quality": "Uncertain - burst progress"},
                    {"frequency": 8800, "flux": 510, "observed_quality": "Good quality"},
                ],
            }
        ]
    )
    assert rstn["c_band_4995_sfu"] == 320.0
    assert rstn["x_band_8800_sfu"] == 510.0
    assert rstn["burst_active"] is True

    probs = c._parse_solar_probabilities(
        [{"date": "2026-12-18T00:00:00", "c_class_1_day": 40, "m_class_1_day": 15, "x_class_1_day": 30, "10mev_protons_1_day": 5}]
    )
    assert probs["x_class_1_day"] == 30

    enlil = c._parse_enlil_heliosphere(
        [{"time_tag": "2026-12-19T00:00:00", "v_r": 680.0, "earth_particles_per_cm3": 19.5}]
    )
    assert enlil["peak_wind_km_s"] == 680.0


def test_trading_calibrator_and_space_weather_bridge_g5_scintillation_guard(tmp_path: Path) -> None:
    # 1. SpaceWeatherBridge cosmic score responds to GOES M1+, RSTN burst, and GNSS ROTI
    bridge = SpaceWeatherBridge()
    base_reading = SpaceWeatherReading(
        timestamp=1_797_580_000.0,
        kp_index=2.0,
        kp_category="Quiet",
        solar_wind_speed=400.0,
        solar_wind_density=4.0,
        bz_component=0.5,
        solar_flares_24h=0,
        geomagnetic_storm_3day="Quiet",
        active_sources=["NOAA-KP", "NOAA-SolarWind"],
        source_timestamps={"NOAA-KP": "2026-12-18T09:10:00Z", "NOAA-SolarWind": "2026-12-18T09:10:00Z"},
    )
    storm_reading = SpaceWeatherReading(
        timestamp=1_797_580_000.0,
        kp_index=2.0,
        kp_category="Quiet",
        solar_wind_speed=400.0,
        solar_wind_density=4.0,
        bz_component=0.5,
        solar_flares_24h=0,
        geomagnetic_storm_3day="Quiet",
        active_sources=["NOAA-KP", "NOAA-SolarWind"],
        source_timestamps={"NOAA-KP": "2026-12-18T09:10:00Z", "NOAA-SolarWind": "2026-12-18T09:10:00Z"},
        goes_xrsb_flux_w_m2=2.0e-5,
        rstn_radio_burst_active=True,
        gnss_roti_tecu_min=0.22,
    )
    assert bridge.get_cosmic_score(storm_reading) < bridge.get_cosmic_score(base_reading)

    # 2. category_probability_calibrator applies bounded HNC Gate G5 ionospheric penalty
    quiet_cal = calibrate_candidate_probability(
        symbol="BTCUSD",
        venue="kraken",
        side="BUY",
        raw_confidence=0.68,
        price=90000.0,
        bid=89995.0,
        ask=90005.0,
        change_pct=1.8,
        solar_cme_context={
            "bucket_probability_adjustments": {"crypto_major": -0.01},
            "hnc_g5_verdict": "PASS",
            "gnss_roti_tecu_min": 0.06,
            "rstn_radio_burst_active": False,
        },
    )
    veto_cal = calibrate_candidate_probability(
        symbol="BTCUSD",
        venue="kraken",
        side="BUY",
        raw_confidence=0.68,
        price=90000.0,
        bid=89995.0,
        ask=90005.0,
        change_pct=1.8,
        solar_cme_context={
            "bucket_probability_adjustments": {"crypto_major": -0.01},
            "hnc_g5_verdict": "VETO",
            "gnss_roti_tecu_min": 0.22,
            "rstn_radio_burst_active": True,
        },
    )
    assert "hnc_g5_iono_adj" not in quiet_cal["factors"]
    assert veto_cal["factors"]["hnc_g5_iono_adj"] == pytest.approx(-0.025)
    assert veto_cal["calibrated_probability"] < quiet_cal["calibrated_probability"]

    # 3. run_solar_cme_harmonic_calibration carries research_telemetry cleanly into trading calibration
    res = run_solar_cme_harmonic_calibration(
        root=tmp_path,
        force=True,
        json_getter=lambda _u: None,
        research_telemetry={
            "feeds_live": 7,
            "feeds_total": 7,
            "kp_telemetry": {"consensus_kp": 2.3, "gfz_kp": 2.3, "kp_divergence": 0.1},
            "goes_xrs_telemetry": {"xrsb_flux_w_m2": 3.0e-5, "flare_class": "M3.0", "m1_plus_flare_active": True},
            "rstn_radio_telemetry": {"station": "San Vito", "c_band_4995_sfu": 350.0, "x_band_8800_sfu": 510.0, "radio_burst_active": True},
            "gnss_roti_telemetry": {"station_id": "wvgb", "roti_tecu_min": 0.19, "gnss_cycle_slip_screened": True},
            "glotec_hubs_telemetry": {"mean_hub_tec_tecu": 26.5, "max_hub_delay_skew_ns": 6.4},
            "hnc_gate_g5": {"verdict": "VETO", "reason": "goes_m1_plus_solar_flare"},
            "trading_execution_guard": {"ionospheric_slippage_buffer_bps": 4.3},
        },
        persist=False,
    )
    assert res["solar_cme_regime"] == "FLARE_ACTIVE"
    assert res["live_probability_field_calibration"]["hnc_g5_verdict"] == "VETO"
    assert res["live_probability_field_calibration"]["gnss_roti_tecu_min"] == 0.19
    assert res["live_probability_field_calibration"]["rstn_radio_burst_active"] is True
    assert res["live_probability_field_calibration"]["ionospheric_slippage_buffer_bps"] == 4.3
    assert res["research_solar_and_ionospheric_telemetry"]["gfz_kp"] == 2.3
