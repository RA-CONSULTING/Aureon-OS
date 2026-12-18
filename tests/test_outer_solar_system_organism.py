"""Offline unit and organism-integration tests for the Full Solar System Observatory."""

from __future__ import annotations

import math
import urllib.parse
from pathlib import Path
from typing import Any

from aureon.core.aureon_thought_bus import ThoughtBus
from aureon.core.metacognition_monitor import MetacognitionMonitor
from aureon.core.organism_daemon import breathe_field
from aureon.data_feeds.aureon_outer_solar_system_observatory import (
    JPL_CAD_URL,
    JPL_FIREBALL_URL,
    OBLIQUITY_J2000_RAD,
    compute_solar_system_mechanics,
    load_cached_outer_solar_system_observatory,
    parse_horizons_csv_vector,
    parse_jpl_cad_and_fireballs,
    parse_nasa_dsn_xml,
    refresh_outer_solar_system_observatory,
)
from aureon.queen.world_sense import WorldSense


def _ecliptic_to_icrf(xe: float, ye: float, ze: float) -> tuple[float, float, float]:
    """Inverse of IAU J2000 ICRF -> ecliptic rotation for constructing test fixtures."""
    cos_e = math.cos(OBLIQUITY_J2000_RAD)
    sin_e = math.sin(OBLIQUITY_J2000_RAD)
    return xe, ye * cos_e - ze * sin_e, ye * sin_e + ze * cos_e


def _circular_orbit_icrf(
    r_au: float,
    lon_deg: float,
    *,
    lat_deg: float = 0.0,
    v_au_d: float | None = None,
) -> tuple[float, float, float, float, float, float]:
    """Construct realistic barycentric ICRF (x, y, z, vx, vy, vz) for a body at (r, lon, lat)."""
    lon = math.radians(lon_deg)
    lat = math.radians(lat_deg)
    xe = r_au * math.cos(lat) * math.cos(lon)
    ye = r_au * math.cos(lat) * math.sin(lon)
    ze = r_au * math.sin(lat)
    speed = (0.01720209895 / math.sqrt(max(r_au, 0.1))) if v_au_d is None else v_au_d
    vxe = -speed * math.sin(lon)
    vye = speed * math.cos(lon)
    vze = 0.0
    x, y, z = _ecliptic_to_icrf(xe, ye, ze)
    vx, vy, vz = _ecliptic_to_icrf(vxe, vye, vze)
    return x, y, z, vx, vy, vz


def _make_horizons_json(
    x: float, y: float, z: float, vx: float, vy: float, vz: float
) -> dict[str, Any]:
    rg = math.sqrt(x * x + y * y + z * z)
    lt = rg * 0.00577551833
    csv_line = (
        f"2461393.000000000, A.D. 2026-Dec-18 12:00:00.0000, "
        f"{x:.10E}, {y:.10E}, {z:.10E}, "
        f"{vx:.10E}, {vy:.10E}, {vz:.10E}, "
        f"{lt:.10E}, {rg:.10E}, 1.0000000000E-04,"
    )
    return {"result": f"$$SOE\n{csv_line}\n$$EOE\n"}


def _build_fixture_horizons_by_id() -> dict[str, dict[str, Any]]:
    """Deterministic 15-body Solar System fixture matching Dec 2026 outer-planet geometry."""
    # Sun offset 0.0050 AU (~1.075 R_sun) from Solar System Barycenter
    sun_xyz = _ecliptic_to_icrf(0.0042, 0.0027, 0.0001)
    sun_v = _ecliptic_to_icrf(-0.000005, 0.000006, 0.0)
    fixtures: dict[str, tuple[float, float, float, float, float, float]] = {
        "10": (*sun_xyz, *sun_v),
        "199": _circular_orbit_icrf(0.466, 210.0),
        "299": _circular_orbit_icrf(0.715, 145.0),
        "399": _circular_orbit_icrf(0.984, 86.0),
        "301": _circular_orbit_icrf(0.986, 86.15),
        "499": _circular_orbit_icrf(1.634, 152.0),
        # Outer planets: Saturn & Neptune in tight ~1.5 deg conjunction
        "599": _circular_orbit_icrf(5.329, 138.0),
        "699": _circular_orbit_icrf(9.409, 12.5),
        "799": _circular_orbit_icrf(19.422, 62.0),
        "899": _circular_orbit_icrf(29.875, 14.0),
        "999": _circular_orbit_icrf(35.668, 304.0, lat_deg=-3.5),
        # Outer & interstellar spacecraft
        "-61": _circular_orbit_icrf(5.329, 138.02),
        "-98": _circular_orbit_icrf(66.330, 298.0, v_au_d=0.0079),
        "-32": _circular_orbit_icrf(144.770, 294.0, lat_deg=-32.0, v_au_d=0.0088),
        "-31": _circular_orbit_icrf(172.686, 255.0, lat_deg=35.0, v_au_d=0.0097),
    }
    return {naif_id: _make_horizons_json(*vec) for naif_id, vec in fixtures.items()}


_SAMPLE_DSN_XML = """<?xml version="1.0" encoding="UTF-8"?>
<dsn>
  <station name="gdscc" friendlyName="Goldstone" />
  <station name="mdscc" friendlyName="Madrid" />
  <station name="cdscc" friendlyName="Canberra" />
  <dish name="DSS63">
    <downSignal signalType="data" dataRate="40" frequency="8420432097" power="-160.2" band="X" spacecraft="VGR1" />
    <target name="VGR1" rtlt="172300" />
  </dish>
  <dish name="DSS25">
    <downSignal signalType="data" dataRate="12000" frequency="8415000000" power="-145.5" band="X" spacecraft="EURC" />
    <target name="EURC" rtlt="1950" />
  </dish>
  <dish name="DSS54">
    <downSignal signalType="data" dataRate="20000" frequency="8430000000" power="-140.1" band="X" spacecraft="LUCY" />
    <target name="LUCY" rtlt="3100" />
  </dish>
</dsn>
"""

_SAMPLE_CAD_JSON = {
    "fields": ["des", "orbit_id", "jd", "cd", "dist", "dist_min", "dist_max", "v_rel", "v_inf", "t_sigma_f", "h"],
    "data": [
        ["2026 XY1", "12", "2461400.5", "2026-Dec-25 04:12", "0.0120", "0.0118", "0.0122", "14.25", "14.21", "< 00:01", "24.8"],
        ["2026 AB2", "8", "2461412.5", "2027-Jan-06 18:00", "0.0315", "0.0310", "0.0320", "9.80", "9.76", "< 00:01", "22.1"],
    ],
}

_SAMPLE_FIREBALL_JSON = {
    "fields": ["date", "energy", "impact-e", "lat", "lat-dir", "lon", "lon-dir", "alt", "vel"],
    "data": [
        ["2026-12-10 08:15:22", "4.2", "0.14", "12.4", "N", "45.1", "W", "36.2", "18.4"],
        ["2026-11-28 21:04:01", "11.5", "0.33", "28.1", "S", "112.0", "E", "31.0", "21.2"],
    ],
}

_SAMPLE_INNER_TELEMETRY = {
    "hnc_gate_g5": {"verdict": "PASS", "reason": "All inner-heliosphere feeds quiet"},
    "kp_telemetry": {"consensus_kp": 2.33},
    "gnss_roti_telemetry": {"roti_tecu_min": 0.08},
    "rstn_radio_telemetry": {"c_band_4995_sfu": 145.0, "x_band_8800_sfu": 265.0, "radio_burst_active": False},
    "glotec_hubs_telemetry": {"mean_hub_tec_tecu": 19.4},
    "solar_wind_speed_km_s": 420.0,
    "solar_wind_density_p_cm3": 4.8,
}


def test_horizons_csv_and_solar_system_mechanics() -> None:
    fixtures = _build_fixture_horizons_by_id()
    parsed = {
        name: parse_horizons_csv_vector(fixtures[naif_id])
        for name, naif_id in (
            ("Sun", "10"),
            ("Mercury", "199"),
            ("Venus", "299"),
            ("Earth", "399"),
            ("Moon", "301"),
            ("Mars", "499"),
            ("Jupiter", "599"),
            ("Saturn", "699"),
            ("Uranus", "799"),
            ("Neptune", "899"),
            ("Pluto", "999"),
            ("Juno", "-61"),
            ("New_Horizons", "-98"),
            ("Voyager_2", "-32"),
            ("Voyager_1", "-31"),
        )
    }
    assert all(v is not None for v in parsed.values())
    vectors = {k: v for k, v in parsed.items() if v is not None}

    # Malformed Horizons payloads fail closed
    assert parse_horizons_csv_vector({"result": "no markers"}) is None
    assert parse_horizons_csv_vector(None) is None

    mech = compute_solar_system_mechanics(
        vectors, solar_wind_speed_km_s=420.0, solar_wind_density_p_cm3=4.8
    )

    bary = mech["barycenter_dynamics"]
    assert bary["sun_ssb_offset_solar_radii"] > 1.0
    assert bary["sun_outside_barycenter"] is True
    assert bary["outer_planets_angular_momentum_share_pct"] > 98.0

    syn = mech["synodic_harmonics"]
    assert 0.0 <= float(syn["outer_giants_kuramoto_R"]) <= 1.0
    sat_nep = [a for a in syn["active_outer_aspects"] if a["pair"] == "Saturn-Neptune"]
    assert sat_nep and sat_nep[0]["aspect"] == "conjunction"
    assert sat_nep[0]["orb_deg"] < 3.0

    # Ballistic solar wind lag increases monotonically from Jupiter -> Voyager 1
    bodies = mech["bodies"]
    assert 172.0 < bodies["Voyager_1"]["r_helio_au"] < 173.5
    assert 23.0 < bodies["Voyager_1"]["one_way_light_min"] / 60.0 < 25.0
    assert bodies["Jupiter"]["solar_wind_lag_from_1au_days"] < bodies["Saturn"]["solar_wind_lag_from_1au_days"]
    assert bodies["Saturn"]["solar_wind_lag_from_1au_days"] < bodies["Voyager_1"]["solar_wind_lag_from_1au_days"]
    assert mech["jupiter_radio_window"]["available"] is True


def test_nasa_dsn_cad_and_fireball_parsers() -> None:
    dsn = parse_nasa_dsn_xml(_SAMPLE_DSN_XML)
    assert dsn["available"] is True
    assert dsn["stations_online"] == 3
    assert set(dsn["active_spacecraft"]) == {"VGR1", "EURC", "LUCY"}
    assert dsn["outer_spacecraft_links_count"] == 3
    vgr1_links = [lnk for lnk in dsn["outer_spacecraft_links"] if lnk["spacecraft"] == "VGR1"]
    assert vgr1_links[0]["dish"] == "DSS63"
    assert vgr1_links[0]["complex"] == "Madrid"
    assert vgr1_links[0]["downlinks"][0]["power_dbm"] == -160.2
    assert parse_nasa_dsn_xml("<broken") == {
        "available": False,
        "active_links": [],
        "outer_spacecraft_links": [],
    }

    sb = parse_jpl_cad_and_fireballs(_SAMPLE_CAD_JSON, _SAMPLE_FIREBALL_JSON)
    assert sb["available"] is True
    assert sb["close_approaches_60d_count"] == 2
    assert sb["closest_approach"]["designation"] == "2026 XY1"
    assert sb["recent_fireballs_count"] == 2
    assert sb["max_fireball_impact_kt"] == 0.33


def test_full_organism_feed_consensus_metacognition_and_world_sense(tmp_path: Path) -> None:
    horizons_by_id = _build_fixture_horizons_by_id()

    def _fake_json_getter(url: str) -> Any:
        if "horizons.api" in url:
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            cmd = qs.get("COMMAND", [""])[0].strip("'")
            return horizons_by_id.get(cmd)
        if url == JPL_CAD_URL:
            return _SAMPLE_CAD_JSON
        if url == JPL_FIREBALL_URL:
            return _SAMPLE_FIREBALL_JSON
        return None

    def _fake_text_getter(url: str) -> str | None:
        if "dsn.xml" in url:
            return _SAMPLE_DSN_XML
        return None

    # 1. Verify MetacognitionMonitor reports honest no_data before observatory state exists
    mon = MetacognitionMonitor()
    mon._engine._state_path = tmp_path / "state" / "metacog_lambda.json"  # noqa: SLF001
    before = mon.assess()
    assert before.signals["outer_solar_system"]["truth_status"] == "no_data"

    # 2. Refresh observatory offline and feed directly into an isolated ThoughtBus
    bus = ThoughtBus(persist_path=str(tmp_path / "state" / "thoughts.jsonl"))
    now_ts = 1_797_588_000.0
    snap = refresh_outer_solar_system_observatory(
        root=tmp_path,
        force=True,
        json_getter=_fake_json_getter,
        text_getter=_fake_text_getter,
        inner_solar_telemetry=_SAMPLE_INNER_TELEMETRY,
        persist=True,
        publish_bus=True,
        bus=bus,
        now=now_ts,
    )

    assert snap["truth_status"] == "real_derived"
    assert snap["generated_values"] is False
    assert snap["orders_placed"] == 0
    assert snap["bodies_tracked"] == 15
    assert snap["feeds_live"] == 5
    assert 0.5 <= float(snap["heliospheric_organism_coherence"]) <= 1.0
    assert snap["organism_feed_status"]["subfield_published"] is True
    assert "solar_system.observatory.snapshot" in snap["organism_feed_status"]["topics_published"]
    assert (tmp_path / "state" / "aureon_outer_solar_system_observatory.json").is_file()
    assert (tmp_path / "state" / "outer_solar_system_lambda.json").is_file()

    # Cached reader returns the fresh snapshot with zero HTTP
    cached = load_cached_outer_solar_system_observatory(root=tmp_path, max_age_sec=600.0, now=now_ts + 30.0)
    assert cached is not None
    assert cached["bodies_tracked"] == 15

    # 3. Organism daemon field blend receives outer_solar_system_observatory in consensus
    consensus = breathe_field({"bus": bus})
    assert consensus is not None
    assert "outer_solar_system_observatory" in consensus["blended"]["sources"]

    # 4. MetacognitionMonitor picks up Signal #18 from tmp_path/state
    after = mon.assess()
    assert after.available is True
    assert after.signals["outer_solar_system"]["truth_status"] == "real_derived"
    assert after.signals["outer_solar_system"]["value"] == round(
        float(snap["heliospheric_organism_coherence"]), 4
    )

    # 5. WorldSense ingests the observatory snapshot and renders compact heliosphere prompt line
    ws = WorldSense(
        sources={
            "dr_auris": lambda: {"advisory": "OBSERVE", "kp_index": 2.3},
            "schumann": lambda: {"fundamental_hz": 7.84, "earth_blessing": 0.85},
            "earth_gate": lambda: (True, "open"),
            "space_weather": lambda: {"kp_index": 2.3},
            "financial": lambda: {"crypto_fear_greed": 48, "crypto_fg_classification": "NEUTRAL"},
            "news": lambda: {"geo_risk": 0.25, "risk_level": "LOW"},
            "solar_system": lambda: snap,
        }
    )
    wstate = ws.snapshot()
    assert wstate.sources_failed == []
    assert "solar_system" in wstate.sources_ok
    assert wstate.sun_ssb_offset_r_sun is not None and wstate.sun_ssb_offset_r_sun > 1.0
    assert wstate.voyager1_au is not None and wstate.voyager1_au > 170.0
    assert any("Saturn-Neptune:conjunction" in a for a in wstate.outer_planet_alignments)
    assert "VGR1" in wstate.dsn_active_spacecraft
    assert wstate.hnc_g5_verdict == "PASS"
    prompt = wstate.render_for_prompt(max_chars=420)
    assert len(prompt) <= 420
    assert "OBSERVE" in prompt
    assert "7.84" in prompt
    assert "heliosphere:" in prompt


def test_fail_closed_when_all_endpoints_unavailable(tmp_path: Path) -> None:
    bus = ThoughtBus(persist_path=str(tmp_path / "state" / "empty_thoughts.jsonl"))
    snap = refresh_outer_solar_system_observatory(
        root=tmp_path,
        force=True,
        json_getter=lambda _url: None,
        text_getter=lambda _url: None,
        inner_solar_telemetry={},
        persist=False,
        publish_bus=True,
        bus=bus,
        now=1_797_588_000.0,
    )
    assert snap["truth_status"] == "no_data"
    assert snap["generated_values"] is False
    assert snap["orders_placed"] == 0
    assert snap["bodies_tracked"] == 0
    assert snap["heliospheric_organism_coherence"] is None
    assert snap["organism_feed_status"]["published"] is False
