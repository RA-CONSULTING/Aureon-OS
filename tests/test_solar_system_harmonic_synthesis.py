"""Offline unit & organism-integration tests for Planetary & Solar System Harmonics."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from aureon.core.aureon_thought_bus import ThoughtBus
from aureon.core.hnc_field import read_subfields
from aureon.core.metacognition_monitor import MetacognitionMonitor
from aureon.core.organism_daemon import breathe_field
from aureon.data_feeds.aureon_outer_solar_system_observatory import (
    OBLIQUITY_J2000_RAD,
    compute_solar_system_mechanics,
)
from aureon.harmonic.aureon_solar_system_harmonic_synthesis import (
    JPL_HIGH_VEL_FIREBALL_URL,
    JPL_SBDB_HYPERBOLIC_URL,
    JPL_SBDB_NONGRAV_AST_URL,
    JPL_SBDB_RETROGRADE_AST_URL,
    JPL_SENTRY_URL,
    compute_phi_squared_bridge_and_corridor,
    compute_planetary_cosmic_octave_and_resonances,
    load_cached_solar_system_harmonic_synthesis,
    refresh_solar_system_harmonic_synthesis,
    score_harmonic_survey_catalog,
    step_astronomical_psi_coherence,
)
from aureon.harmonic.global_harmonic_field import GlobalHarmonicField
from aureon.saas.cognitive import field_producers


def _ecliptic_to_icrf(xe: float, ye: float, ze: float) -> tuple[float, float, float]:
    cos_e = math.cos(OBLIQUITY_J2000_RAD)
    sin_e = math.sin(OBLIQUITY_J2000_RAD)
    return xe, ye * cos_e - ze * sin_e, ye * sin_e + ze * cos_e


def _planet_vec(
    r_au: float,
    lon_deg: float,
    sun_pos: tuple[float, float, float] = (0.0042, 0.0025, 0.0001),
    sun_vel: tuple[float, float, float] = (-0.000004, 0.000005, 0.0),
) -> dict[str, float]:
    lon = math.radians(lon_deg)
    xe, ye, ze = r_au * math.cos(lon), r_au * math.sin(lon), 0.0
    speed = 0.01720209895 / math.sqrt(r_au)
    vxe, vye, vze = -speed * math.sin(lon), speed * math.cos(lon), 0.0
    x, y, z = _ecliptic_to_icrf(xe, ye, ze)
    vx, vy, vz = _ecliptic_to_icrf(vxe, vye, vze)
    bx, by, bz = sun_pos[0] + x, sun_pos[1] + y, sun_pos[2] + z
    bvx, bvy, bvz = sun_vel[0] + vx, sun_vel[1] + vy, sun_vel[2] + vz
    return {
        "jd_tdb": 2461393.0,
        "x_au": bx,
        "y_au": by,
        "z_au": bz,
        "vx_au_d": bvx,
        "vy_au_d": bvy,
        "vz_au_d": bvz,
        "lt_days": r_au * 0.0057755,
        "rg_ssb_au": math.sqrt(bx * bx + by * by + bz * bz),
        "rr_ssb_au_d": 0.0,
    }


def _build_fixture_observatory_snapshot() -> dict[str, Any]:
    vectors: dict[str, dict[str, float]] = {
        "Sun": {
            "jd_tdb": 2461393.0,
            "x_au": 0.0042,
            "y_au": 0.0025,
            "z_au": 0.0001,
            "vx_au_d": -0.000004,
            "vy_au_d": 0.000005,
            "vz_au_d": 0.0,
            "lt_days": 0.0,
            "rg_ssb_au": 0.0049,
            "rr_ssb_au_d": 0.0,
        },
        "Mercury": _planet_vec(0.3871, 210.0),
        "Venus": _planet_vec(0.7233, 145.0),
        "Earth": _planet_vec(1.0000, 86.0),
        "Mars": _planet_vec(1.5237, 152.0),
        "Jupiter": _planet_vec(5.2034, 138.0),
        "Saturn": _planet_vec(9.5371, 13.5),
        "Uranus": _planet_vec(19.1913, 63.5),
        "Neptune": _planet_vec(30.0690, 3.1),
        "Pluto": _planet_vec(39.4820, 304.5),
        "Voyager_1": _planet_vec(172.68, 256.8),
    }
    mech = compute_solar_system_mechanics(
        vectors, solar_wind_speed_km_s=350.0, solar_wind_density_p_cm3=3.0
    )
    return {
        "truth_status": "real_derived",
        "generated_values": False,
        "orders_placed": 0,
        "bodies": mech["bodies"],
        "barycenter_dynamics": mech["barycenter_dynamics"],
        "synodic_harmonics": mech["synodic_harmonics"],
        "inner_heliosphere_g5": {"hnc_g5_verdict": "PASS"},
    }


_SAMPLE_SBDB_HYPERBOLIC = {
    "fields": ["full_name", "pdes", "e", "i", "q", "tp", "A1", "A2", "class"],
    "data": [
        ["C/2025 N1 (ATLAS)", "2025 N1", "6.1414", "175.11", "1.352", "2460977.995", "4.6e-08", "-9.6e-09", "HYP"],
        ["C/2019 Q4 (Borisov)", "2019 Q4", "3.3565", "44.05", "2.007", "2458826.053", "4.9e-08", "1.9e-08", "HYP"],
        ["'Oumuamua (A/2017 U1)", "2017 U1", "1.2011", "122.74", "0.256", "2458006.009", "2.8e-07", "1.4e-08", "HYA"],
    ],
}

_SAMPLE_SBDB_NONGRAV = {
    "fields": ["full_name", "pdes", "e", "i", "q", "a", "tp", "A1", "A2", "class"],
    "data": [
        ["(2003 RM)", "2003 RM", "0.6020", "10.86", "1.164", "2.924", "2452935.5", "1.2e-11", "0.0", "AMO"],
        ["(1998 KY26)", "1998 KY26", "0.2000", "1.49", "0.983", "1.229", "2450970.5", "3.7e-11", "-2.2e-13", "APO"],
        ["(2010 RF12)", "2010 RF12", "0.1880", "0.88", "0.861", "1.060", "2455447.5", "3.4e-11", "0.0", "APO"],
        ["(2010 VL65)", "2010 VL65", "0.1450", "4.40", "0.910", "1.064", "2455500.0", "1.8e-11", "0.0", "APO"],
    ],
}

_SAMPLE_SBDB_RETROGRADE = {
    "fields": ["full_name", "pdes", "e", "i", "q", "a", "tp", "A1", "A2", "class"],
    "data": [
        ["514107 Ka'epaoka'awela (2015 BZ509)", "514107", "0.3810", "163.02", "3.180", "5.139", "2456990.5", None, None, "OMB"],
    ],
}

_SAMPLE_SENTRY = {
    "count": "2",
    "data": [
        {"des": "2010 RF12", "ip": "0.102", "ps_cum": "-2.95", "v_inf": "5.10", "range": "2095-2122"},
        {"des": "2020 CD3", "ip": "0.0085", "ps_cum": "-4.10", "v_inf": "1.20", "range": "2082-2110"},
    ],
}

_SAMPLE_FIREBALLS = {
    "fields": ["date", "energy", "impact-e", "lat", "lat-dir", "lon", "lon-dir", "alt", "vel"],
    "data": [
        ["2026-01-30 12:14:00", "120.0", "3.4", "10.0", "N", "20.0", "W", "35.0", "71.1"],
        ["2014-01-08 17:05:34", "130.0", "3.8", "1.3", "S", "147.6", "E", "18.7", "44.8"],
    ],
}


def test_phi_bridge_cosmic_octave_and_osculating_resonances(tmp_path: Path) -> None:
    obs_snap = _build_fixture_observatory_snapshot()
    bodies = obs_snap["bodies"]

    # Step 1A exact Vis-Viva & Laplace-Runge-Lenz elements present on planets
    assert 0.99 < bodies["Earth"]["osculating_semi_major_axis_au"] < 1.01
    assert 360.0 < bodies["Earth"]["osculating_period_days"] < 370.0
    assert bodies["Earth"]["osculating_eccentricity"] < 0.05

    # φ² Coherence Bridge (528.422 Hz -> NIST H21cm ± 1.29 ppb)
    bridge = compute_phi_squared_bridge_and_corridor(bodies)
    assert abs(bridge["error_ppb"] - 1.291) < 0.05
    assert 8.0 < bridge["wow_3i_atlas_sep_deg"] < 9.2
    assert "Jupiter" in bridge["body_doppler_h21_map"]

    # Cousto Cosmic Octave + canonical orbital mean-motion & Fibonacci resonances
    octave = compute_planetary_cosmic_octave_and_resonances(
        bodies, schumann_hz=7.83, base=tmp_path
    )
    assert octave["planets_mapped"] == 9
    for pname in ("Mercury", "Venus", "Earth", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"):
        hz = octave["cosmic_octave_bodies"][pname]["cousto_octave_hz"]
        assert 128.0 <= hz < 256.0
    assert octave["venus_earth_pentagram_alignment"] is not None
    assert octave["venus_earth_pentagram_alignment"] > 0.90
    assert abs(octave["schumann_and_epas_carrier"]["phi_x_schumann_optimal_hz"] - 12.669206) < 0.001


def test_harmonic_survey_table3_scoring_doorbell_and_sentry() -> None:
    survey = score_harmonic_survey_catalog(
        _SAMPLE_SBDB_HYPERBOLIC,
        _SAMPLE_SBDB_NONGRAV,
        _SAMPLE_SBDB_RETROGRADE,
        _SAMPLE_SENTRY,
        _SAMPLE_FIREBALLS,
    )
    assert survey["available"] is True
    assert survey["catalog_objects_scored"] == 8
    assert survey["dark_comets_on_sentry_count"] == 1
    assert survey["dark_comets_on_sentry_watch"][0]["designation"] == "2010 RF12"

    by_pdes = {o["pdes"]: o for o in survey["top_harmonic_candidates"]}
    assert by_pdes["2003 RM"]["harmonic_score_100"] >= 70
    assert by_pdes["2003 RM"]["is_dark_comet"] is True
    assert by_pdes["514107"]["nearest_phi_power"] == "phi^-2"
    assert by_pdes["514107"]["phi_error_pct"] < 1.0
    assert by_pdes["2025 N1"]["twist_channel"] == "Z_retrograde"

    five_ch = survey["doorbell_five_channels"]
    assert len(five_ch["channel_1_temporal_stave"]["stave_21bit"]) == 21
    assert five_ch["channel_1_temporal_stave"]["active_slots_count"] >= 4
    assert len(five_ch["channel_2_eccentricity_chord"]["bass_voice_bound_tight_phi"]) >= 2
    assert len(five_ch["channel_2_eccentricity_chord"]["treble_voice_hyperbolic"]) == 3
    assert five_ch["channel_3_velocity_staircase"]["high_velocity_fireballs_ge_35_km_s"][0]["velocity_km_s"] == 71.1
    assert survey["vera_rubin_preregistered_predictions"]["P1_velocity_step3_111_5_km_s"]["status"] == "AWAITING_NEW_DETECTION"


def test_zenodo_17529554_psi_and_full_organism_wiring(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path / "traces"))
    obs_snap = _build_fixture_observatory_snapshot()

    def _fake_json_getter(url: str) -> Any:
        mapping = {
            JPL_SBDB_HYPERBOLIC_URL: _SAMPLE_SBDB_HYPERBOLIC,
            JPL_SBDB_NONGRAV_AST_URL: _SAMPLE_SBDB_NONGRAV,
            JPL_SBDB_RETROGRADE_AST_URL: _SAMPLE_SBDB_RETROGRADE,
            JPL_SENTRY_URL: _SAMPLE_SENTRY,
            JPL_HIGH_VEL_FIREBALL_URL: _SAMPLE_FIREBALLS,
        }
        return mapping.get(url)

    # 1. MetacognitionMonitor reports honest no_data before synthesis state exists
    mon = MetacognitionMonitor()
    mon._engine._state_path = tmp_path / "state" / "metacog_lambda.json"  # noqa: SLF001
    before = mon.assess()
    assert before.signals["solar_harmonic_research"]["truth_status"] == "no_data"

    # 2. Refresh full PEFCφS synthesis offline & feed into isolated ThoughtBus
    bus = ThoughtBus(persist_path=str(tmp_path / "state" / "thoughts.jsonl"))
    now_ts = 1_797_589_500.0
    snap = refresh_solar_system_harmonic_synthesis(
        root=tmp_path,
        force=True,
        json_getter=_fake_json_getter,
        observatory_snapshot=obs_snap,
        schumann_hz=7.83,
        persist=True,
        publish_bus=True,
        bus=bus,
        now=now_ts,
    )

    assert snap["truth_status"] == "real_derived"
    assert snap["generated_values"] is False
    assert snap["orders_placed"] == 0
    assert len(snap["research_corpus_provenance"]) == 12
    assert "Breakthrough Listen" in snap["scientific_evidence_boundary"]
    assert 0.5 <= float(snap["planetary_harmonic_organism_coherence"]) <= 1.0
    assert snap["pefc_layer2_coherence_dynamics"]["purity_P_t"] > 1.0
    assert snap["pefc_layer4_organism_output"]["subfield_published"] is True
    assert "harmonic.solar_system.synthesis" in snap["pefc_layer4_organism_output"]["topics_published"]
    assert (tmp_path / "state" / "aureon_solar_system_harmonic_synthesis.json").is_file()
    assert (tmp_path / "state" / "solar_harmonic_research_lambda.json").is_file()
    assert (tmp_path / "state" / "planetary_harmonic_psi_state.json").is_file()

    # Recursive Ψ_t updates deterministically on a second step
    psi2 = step_astronomical_psi_coherence(
        base=tmp_path,
        orbital_resonance_precision=0.95,
        outer_kuramoto_r=0.55,
        schumann_hz=7.83,
        g5_verdict="PASS",
        survey_score_norm=0.80,
        persist=True,
    )
    assert psi2["steps"] == 2

    # Zero-HTTP cache read
    cached = load_cached_solar_system_harmonic_synthesis(
        root=tmp_path, max_age_sec=600.0, now=now_ts + 20.0
    )
    assert cached is not None

    # 3. Organism consensus & SaaS field_producers mark solar_harmonic_research LIVE
    consensus = breathe_field({"bus": bus})
    assert consensus is not None
    assert "solar_harmonic_research" in consensus["blended"]["sources"]
    pm = field_producers(read_subfields(bus))
    by_src = {p["source"]: p for p in pm["producers"]}
    assert by_src["solar_harmonic_research"]["live"] is True
    assert "outer_solar_system_observatory" in by_src

    # 4. MetacognitionMonitor Signal #19 picks up real_derived coherence
    after = mon.assess()
    assert after.available is True
    assert after.signals["solar_harmonic_research"]["truth_status"] == "real_derived"

    # 5. GlobalHarmonicField Stargate/Fibonacci layer hydrates from cached synthesis
    monkeypatch.setattr(
        "aureon.harmonic.aureon_solar_system_harmonic_synthesis.load_cached_solar_system_harmonic_synthesis",
        lambda **kwargs: snap,
    )
    ghf = GlobalHarmonicField()
    stargate = ghf.update_stargate_layer(None)
    assert stargate.sources.get("active_node") == "SOLAR_HARMONIC_PEFC_PHIS"
    assert abs(stargate.frequency - 12.669206) < 0.01
    assert ghf.state.fibonacci_resonance > 0.90


def test_fail_closed_when_all_harmonic_sources_absent(tmp_path: Path) -> None:
    bus = ThoughtBus(persist_path=str(tmp_path / "state" / "empty.jsonl"))
    snap = refresh_solar_system_harmonic_synthesis(
        root=tmp_path,
        force=True,
        json_getter=lambda _url: None,
        observatory_snapshot={},
        persist=False,
        publish_bus=True,
        bus=bus,
        now=1_797_589_500.0,
    )
    assert snap["truth_status"] == "no_data"
    assert snap["generated_values"] is False
    assert snap["orders_placed"] == 0
    assert snap["planetary_harmonic_organism_coherence"] is None
    assert snap["pefc_layer4_organism_output"]["published"] is False
