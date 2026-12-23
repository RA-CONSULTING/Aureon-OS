"""Deterministic offline unit tests for 2026 Planetary, Orbital, Seismic, Aviation & Crypto normalizers."""

from __future__ import annotations

import base64
import math
from pathlib import Path

from aureon.planetary.command_feeds import (
    CELESTRAK_MIN_TTL_S,
    EVIDENCE_L01,
    OpenSkyCreditGovernor,
    celestrak_cache_path,
    dead_reckon_aircraft,
    kp_to_noaa_g_scale,
    normalize_binance_agg_trade,
    normalize_celestrak_omm,
    normalize_eonet_events,
    normalize_kraken_v2_trade,
    normalize_opensky_states,
    normalize_swpc_kp_and_scales,
    normalize_swpc_ovation_aurora,
    normalize_swpc_solar_wind_imf,
    normalize_swpc_solar_wind_plasma,
    normalize_swpc_xrays_and_alerts,
    normalize_usgs_earthquakes,
)


def test_swpc_solar_wind_filters_inactive_and_sorts_descending() -> None:
    rows = [
        {"time_tag": "2026-12-23T12:00:00Z", "active": True, "proton_speed": 420.0, "proton_density": 4.0, "proton_temperature": 90000, "proton_vx_gse": -418.0},
        # Newer timestamp, but inactive backup spacecraft -> MUST be ignored!
        {"time_tag": "2026-12-23T12:05:00Z", "active": False, "proton_speed": 999.0, "proton_density": 99.0, "proton_temperature": 500000, "proton_vx_gse": -990.0},
        {"time_tag": "2026-12-23T12:02:00Z", "active": True, "proton_speed": 500.0, "proton_density": 6.0, "proton_temperature": 120000, "proton_vx_gse": -495.0},
    ]
    out = normalize_swpc_solar_wind_plasma(rows, retrieved_ts=1_798_030_000.0)
    assert out["available"] is True
    assert out["proton_speed_km_s"] == 500.0
    assert out["proton_density_cm3"] == 6.0
    assert out["observedAt"] == "2026-12-23T12:02:00Z"
    assert out["l1_transit_eta_min"] == 50.0  # 1_500_000 / 500 / 60
    assert out["dynamic_pressure_npa"] is not None and out["dynamic_pressure_npa"] > 2.0
    assert out["evidence_layer"] == EVIDENCE_L01
    assert out["orders"] == 0
    assert out["release_boundary"] == "HOLD"


def test_swpc_imf_uses_gsm_not_gse() -> None:
    rows = [
        {"time_tag": "2026-12-23T12:01:00Z", "active": True, "bt": 9.4, "bz_gsm": -7.2, "bz_gse": +4.1, "bx_gsm": 1.1, "by_gsm": -2.3},
        {"time_tag": "2026-12-23T12:02:00Z", "active": False, "bt": 25.0, "bz_gsm": -20.0},
    ]
    out = normalize_swpc_solar_wind_imf(rows, retrieved_ts=1_798_030_000.0)
    assert out["coordinate_frame"] == "GSM"
    assert out["bz_gsm_nt"] == -7.2
    assert out["southward_coupling"] is True


def test_swpc_kp_thirds_g_scale_and_72h_text_forecast() -> None:
    assert kp_to_noaa_g_scale(4.67) == "G0"  # 5- is strictly below G1!
    assert kp_to_noaa_g_scale(5.0) == "G1"
    assert kp_to_noaa_g_scale(6.0) == "G2"
    assert kp_to_noaa_g_scale(7.0) == "G3"
    assert kp_to_noaa_g_scale(8.33) == "G4"
    assert kp_to_noaa_g_scale(9.0) == "G5"

    kp_7d = [
        ["time_tag", "Kp", "a_running", "station_count"],
        ["2026-12-23 09:00:00.000", "4.67", "39", "8"],
    ]
    forecast_txt = """
NOAA Kp index breakdown Dec 23-25 2026
00-03UT       3.33         4.00         2.67
03-06UT       4.67         5.00 (G1)    3.00
06-09UT       3.00         3.33         2.33
"""
    scales = {"0": {"DateStamp": "2026-12-23", "TimeStamp": "12:00:00", "R": {"Scale": "0"}, "S": {"Scale": "0"}, "G": {"Scale": "0"}}}
    out = normalize_swpc_kp_and_scales(None, kp_7d, scales, forecast_txt, retrieved_ts=1_798_030_000.0)
    assert out["canonical_kp"] == 4.67
    assert out["derived_g_scale"] == "G0"
    assert out["forecast_72h_slots_count"] == 9
    assert "0" in out["scales"]


def test_swpc_alerts_valid_to_parsing_mixed_crlf() -> None:
    alerts = [
        {
            "product_id": "WARK05",
            "issue_datetime": "2026-12-23 11:00:00.000",
            "message": "Space Weather Message Code: WARK05\r\nWARNING: Geomagnetic K-index of 5 expected\nValid To: 2026 Dec 23 1800 UTC\r\n",
        },
        {
            "product_id": "WARK04",
            "issue_datetime": "2026-12-22 10:00:00.000",
            "message": "EXPIRED WARNING\r\nNow Valid Until: 2026 Dec 22 2300 UTC\n",
        },
    ]
    # 2026-12-23 12:00:00 UTC
    now_ts = 1_798_027_200.0
    out = normalize_swpc_xrays_and_alerts([], alerts, now_ts=now_ts, retrieved_ts=now_ts)
    assert out["total_alerts_parsed"] == 2
    assert out["active_alerts_count"] == 1
    assert out["active_alerts"][0]["product_id"] == "WARK05"


def test_swpc_ovation_aurora_360x181_gpu_grid() -> None:
    raw = {
        "Observation Time": "2026-12-23T12:00:00Z",
        "Forecast Time": "2026-12-23T12:45:00Z",
        "coordinates": [[0, -90, 5], [350, 68, 78], [180, 90, 12]],
    }
    out = normalize_swpc_ovation_aurora(raw, retrieved_ts=1_798_027_200.0, include_grid_b64=True)
    assert out["available"] is True
    assert out["width"] == 360 and out["height"] == 181
    assert out["max_aurora_pct"] == 78
    assert out["peak_lon_deg"] == -10  # 350 -> -10 deg E
    assert out["peak_lat_deg"] == 68
    decoded = base64.b64decode(out["grid_b64"])
    assert len(decoded) == 360 * 181
    assert decoded[(68 + 90) * 360 + 350] == 78


def test_celestrak_six_digit_norad_omm_and_distinct_cache_path(tmp_path: Path) -> None:
    records = [
        {
            "OBJECT_NAME": "ISS (ZARYA)",
            "OBJECT_ID": "1998-067A",
            "EPOCH": "2026-12-23T10:00:00.000000",
            "MEAN_MOTION": 15.495,
            "ECCENTRICITY": 0.0005,
            "INCLINATION": 51.64,
            "RA_OF_ASC_NODE": 120.1,
            "ARG_OF_PERICENTER": 45.2,
            "MEAN_ANOMALY": 12.3,
            "NORAD_CAT_ID": 25544,
        },
        {
            "OBJECT_NAME": "POST-ROLLOVER-SAT",
            "OBJECT_ID": "2026-101A",
            "EPOCH": "2026-12-23T11:30:00.000000",
            "MEAN_MOTION": 15.12,
            "ECCENTRICITY": 0.0002,
            "INCLINATION": 53.1,
            "RA_OF_ASC_NODE": 88.4,
            "ARG_OF_PERICENTER": 10.0,
            "MEAN_ANOMALY": 200.0,
            "NORAD_CAT_ID": 100421,  # Post July 11, 2026 six-digit NORAD catalog ID!
        },
    ]
    out = normalize_celestrak_omm(records, group="active", retrieved_ts=1_798_027_200.0)
    assert out["format"] == "CCSDS_OMM_JSON"
    assert out["count"] == 2
    assert out["six_digit_norad_count"] == 1
    assert out["objects"][1]["NORAD_CAT_ID"] == 100421
    assert out["poll_cadence_s"] >= CELESTRAK_MIN_TTL_S

    p_st = celestrak_cache_path("stations", cache_dir=tmp_path)
    p_ac = celestrak_cache_path("active", cache_dir=tmp_path)
    assert p_st.name == "celestrak_stations_omm.json"
    assert p_ac.name == "celestrak_active_omm.json"
    assert p_st != p_ac and "gp.php" not in p_st.name


def test_usgs_filters_non_tectonic_dedupes_and_handles_depth() -> None:
    geojson = {
        "features": [
            {"id": "eq1", "properties": {"type": "earthquake", "mag": 5.4, "place": "Iceland", "time": 1798027200000}, "geometry": {"coordinates": [-21.9, 64.1, 10.5]}},
            {"id": "eq1", "properties": {"type": "earthquake", "mag": 5.4, "place": "Iceland dup", "time": 1798027200000}, "geometry": {"coordinates": [-21.9, 64.1, 10.5]}},
            {"id": "eq_neg", "properties": {"type": "earthquake", "mag": -0.45, "place": "Alaska micro", "time": 1798027150000}, "geometry": {"coordinates": [-150.1, 61.2, 4.2]}},
            {"id": "nuc1", "properties": {"type": "nuclear explosion", "mag": 5.1, "place": "Test site", "time": 1798027100000}, "geometry": {"coordinates": [129.0, 41.3, 0.0]}},
        ]
    }
    out = normalize_usgs_earthquakes(geojson, retrieved_ts=1_798_027_200.0)
    assert out["count"] == 2
    assert out["excluded_non_tectonic"] == 1
    assert out["events"][0]["depth_km"] == 10.5
    assert out["events"][0]["lon"] == -21.9
    assert out["events"][1]["mag"] == -0.45
    assert isinstance(out["events"][1]["pulse_radius"], float)
    assert out["events"][1]["pulse_radius"] >= 0.015


def test_eonet_point_and_polygon_normalization() -> None:
    raw = {
        "events": [
            {
                "id": "EONET_1",
                "title": "Mount Etna Eruption",
                "categories": [{"id": "volcanoes", "title": "Volcanoes"}],
                "sources": [{"id": "SIV", "url": "https://example.org/etna"}],
                "geometry": [{"date": "2026-12-23T10:00:00Z", "type": "Point", "coordinates": [14.99, 37.75]}],
            },
            {
                "id": "EONET_2",
                "title": "Wildfire Perimeter",
                "categories": [{"id": "wildfires"}],
                "sources": [],
                "geometry": [{"date": "2026-12-23T11:00:00Z", "type": "Polygon", "coordinates": [[[-120.0, 38.0], [-119.0, 38.0], [-119.0, 39.0], [-120.0, 39.0]]]}],
            },
        ]
    }
    out = normalize_eonet_events(raw, retrieved_ts=1_798_027_200.0)
    assert out["count"] == 2
    assert out["events"][1]["lon"] == -119.5
    assert out["events"][1]["lat"] == 38.5


def test_opensky_credit_governor_and_dead_reckoning() -> None:
    gov = OpenSkyCreditGovernor(oauth2_enabled=False)
    assert gov.daily_budget == 400
    assert gov.min_interval_s(regional_bbox=False) == 900.0
    assert gov.min_interval_s(regional_bbox=True) == 240.0

    t0 = 1_798_027_200.0
    ok, _ = gov.can_poll(t0, regional_bbox=True)
    assert ok is True
    gov.record_call(t0, regional_bbox=True, http_status=200)
    ok_too_soon, reason = gov.can_poll(t0 + 60.0, regional_bbox=True)
    assert ok_too_soon is False and reason == "interval_governor_wait"

    # HTTP 429 triggers immediate backoff
    gov.record_call(t0 + 250.0, regional_bbox=True, http_status=429)
    ok_429, reason_429 = gov.can_poll(t0 + 300.0, regional_bbox=True)
    assert ok_429 is False and reason_429 == "http_429_backoff"

    raw = {
        "time": int(t0),
        "states": [
            ["406a1b", "EZY123  ", "United Kingdom", int(t0), int(t0), -5.93, 54.60, 10000.0, False, 230.0, 90.0, 0.0],
        ],
    }
    parsed = normalize_opensky_states(raw, regional_bbox=True, retrieved_ts=t0)
    assert parsed["count"] == 1
    ac = parsed["aircraft"][0]
    assert ac["callsign"] == "EZY123"
    new_lon, new_lat = dead_reckon_aircraft(ac, 60.0)
    assert new_lon > ac["lon"]  # heading 90 deg (due East) increases longitude
    assert math.isclose(new_lat, ac["lat"], abs_tol=1e-4)


def test_binance_and_kraken_readonly_normalizers() -> None:
    b_sell = normalize_binance_agg_trade({"e": "aggTrade", "s": "BTCUSDT", "p": "92000.5", "q": "0.25", "T": 1798027200000, "m": True, "a": 99})
    b_buy = normalize_binance_agg_trade({"e": "aggTrade", "s": "ETHUSDT", "p": "3400.0", "q": "1.5", "T": 1798027201000, "m": False, "a": 100})
    assert b_sell is not None and b_sell["side"] == "SELL" and b_sell["orders"] == 0 and b_sell["symbol"] == "btcusdt"
    assert b_buy is not None and b_buy["side"] == "BUY" and b_buy["orders"] == 0

    k_rows = normalize_kraken_v2_trade({
        "channel": "trade",
        "data": [{"symbol": "BTC/USD", "side": "buy", "price": 92010.0, "qty": 0.1, "ord_type": "market", "trade_id": 55, "timestamp": "2026-12-23T12:00:00Z"}],
    })
    assert len(k_rows) == 1 and k_rows[0]["side"] == "BUY" and k_rows[0]["orders"] == 0


def test_planetary_saas_gateway_routes_and_tenant_showcase_offline() -> None:
    from flask import Flask

    from aureon.operator.operator_server import _TENANT_SHOWCASE
    from aureon.saas.gateway import register_saas_routes

    for route in (
        ("GET", "/api/planetary/globe"),
        ("GET", "/api/planetary/ovation"),
        ("GET", "/api/planetary/omm"),
        ("GET", "/api/planetary/stream"),
    ):
        assert route in _TENANT_SHOWCASE

    app = Flask(__name__)
    register_saas_routes(app)
    client = app.test_client()

    r_globe = client.get("/api/planetary/globe")
    assert r_globe.status_code == 200
    g = r_globe.get_json()
    assert g["schema"] == "aureon.saas.planetary_globe.v1"
    assert g["release_boundary"] == "HOLD"
    assert g["orders"] == 0
    assert "layer_01_source_linked" in g
    assert "layer_02_company_recorded" in g
    assert "layer_03_authority_required" in g

    r_ov = client.get("/api/planetary/ovation")
    assert r_ov.status_code == 200
    assert r_ov.get_json()["orders"] == 0

    r_omm = client.get("/api/planetary/omm")
    assert r_omm.status_code == 200
    assert r_omm.get_json()["norad_six_digit_rule"] == "CCSDS_OMM_JSON_REQUIRED"

    r_sse = client.get("/api/planetary/stream?once=1")
    assert r_sse.status_code == 200
    assert b"planetary.globe.tick" in r_sse.data

