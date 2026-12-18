"""Offline unit & integration tests for Dr. Auris Throne <-> Aureon 7B organism stack."""

from __future__ import annotations

import json
import math
import time
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from aureon.core.aureon_lambda_engine import LambdaEngine, SubsystemReading
from aureon.core.aureon_thought_bus import Thought, ThoughtBus
from aureon.core.hnc_field import read_subfields
from aureon.harmonic.aureon_schumann_resonance_bridge import SchumannResonanceBridge
from aureon.harmonic.earth_resonance_engine import EarthResonanceEngine
from aureon.inhouse_ai.llm_adapter import LLMResponse
from aureon.intelligence.auris_aureon_7b_bridge import (
    AUREON_7B_MODEL_NAME,
    AUREON_7B_VOCAB_SIZE,
    load_aureon_7b_tokenizer,
    run_dr_auris_aureon_7b_cycle,
)
from aureon.intelligence.dr_auris_throne import (
    EVIDENCE_ONLY_FIELDS,
    LIVE_ORGANISM_RECEIPT_MAX_AGE_SECONDS,
    DrAurisThrone,
)


def _iso_utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=UTC).isoformat().replace("+00:00", "Z")


def _write_research_state(root: Path, now: float) -> None:
    state_dir = root / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "aureon_research_solar_telemetry.json").write_text(
        json.dumps(
            {
                "generated_at": _iso_utc(now - 20.0),
                "truth_status": "live",
                "generated_values": False,
                "feeds_live": 7,
                "feeds_total": 7,
                "ionospheric_coherence": 0.84,
                "goes_xrs_telemetry": {
                    "available": True,
                    "flare_class": "B2.4",
                    "xrsb_flux_w_m2": 2.4e-7,
                    "time_tag": _iso_utc(now - 45.0),
                },
                "glotec_hubs_telemetry": {
                    "available": True,
                    "mean_hub_tec_tecu": 14.5,
                    "time_tag": _iso_utc(now - 120.0),
                },
                "gnss_roti_telemetry": {
                    "available": True,
                    "roti_tecu_min": 0.08,
                },
                "kp_telemetry": {
                    "available": True,
                    "noaa_kp": 1.67,
                    "consensus_kp": 1.67,
                    "noaa_time_tag": _iso_utc(now - 180.0),
                },
            }
        ),
        encoding="utf-8",
    )
    (state_dir / "aureon_outer_solar_system_observatory.json").write_text(
        json.dumps(
            {
                "generated_at": _iso_utc(now - 60.0),
                "truth_status": "real_derived",
                "generated_values": False,
                "bodies_tracked": 15,
                "heliospheric_organism_coherence": 0.88,
                "barycenter_dynamics": {"sun_ssb_offset_solar_radii": 1.0707},
            }
        ),
        encoding="utf-8",
    )
    (state_dir / "aureon_solar_system_harmonic_synthesis.json").write_text(
        json.dumps(
            {
                "generated_at": _iso_utc(now - 60.0),
                "truth_status": "real_derived",
                "generated_values": False,
                "planetary_harmonic_organism_coherence": 0.81,
                "pefc_layer2_coherence_dynamics": {"psi_t": 0.77},
                "pefc_layer3_astronomical_forcing": {
                    "catalog_objects_scored": 97,
                    "dark_comets_on_sentry_count": 3,
                },
            }
        ),
        encoding="utf-8",
    )


def _seed_canonical_and_history(
    tmp_path: Path,
    bus: ThoughtBus,
    now: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    from tests.hnc_live_envelope import live_field_envelope

    eng = LambdaEngine(state_path=tmp_path / "state" / "lambda_history.json")
    last_state: Any = None
    for idx in range(14):
        val = 0.68 + 0.12 * math.sin(idx * 0.55)
        last_state = eng.step(
            [
                SubsystemReading("solar", val, 0.9, "live"),
                SubsystemReading("harmonic", min(0.98, val + 0.08), 0.9, "live"),
            ],
            volatility=0.02,
            source_receipt_ids=[f"provider:test:{idx}"],
            auto_persist=False,
        )
    receipt_ids = [f"provider:test:{idx}" for idx in range(14)]
    eng.save_history(source_receipt_ids=receipt_ids)
    history_receipt = eng.last_history_receipt
    assert history_receipt is not None

    pulse = live_field_envelope(
        float(last_state.symbolic_life_score),
        coherence_gamma=float(last_state.coherence_gamma),
        consciousness_psi=float(last_state.consciousness_psi),
        step=int(history_receipt["step_count"]),
        memory_canonical_hash=str(history_receipt["canonical_hash"]),
        memory_receipt_id=str(history_receipt["receipt_id"]),
        lambda_t=float(last_state.lambda_t),
        consciousness_level=str(last_state.consciousness_level),
    )
    bus.publish(Thought(source="hnc_live_daemon", topic="symbolic.life.pulse", payload=pulse))
    return pulse, history_receipt


class _SpaceWeatherStub:
    def __init__(self, now: float, *, noaa_age_s: float = 420.0) -> None:
        self._now = now
        self._noaa_age_s = noaa_age_s

    def get_live_data(self) -> Any:
        payload = {
            "timestamp": self._now - 2.0,
            "kp_index": 1.67,
            "kp_category": "Quiet",
            "solar_wind_speed": 410.0,
            "solar_wind_density": 4.2,
            "bz_component": -1.2,
            "solar_flares_24h": 0,
            "geomagnetic_storm_3day": "quiet",
            "active_sources": ["NOAA-Forecast", "NOAA-KP", "NOAA-SolarWind"],
            "source_timestamps": {
                "NOAA-Forecast": self._now - 15.0,
                "NOAA-KP": self._now - self._noaa_age_s,
                "NOAA-SolarWind": self._now - self._noaa_age_s,
            },
            "truth_status": "live",
            "generated_values": False,
        }
        return SimpleNamespace(to_dict=lambda: dict(payload))

    def get_cosmic_score(self, reading: Any) -> float:
        assert reading is not None
        return 0.78


class _SchumannStub:
    def __init__(self, now: float, *, source_age_s: float = 420.0) -> None:
        self._now = now
        self._source_age_s = source_age_s

    def get_live_data(self) -> Any:
        payload = {
            "timestamp": self._now - 2.0,
            "fundamental_hz": 7.815,
            "harmonics": {"mode2": 14.3, "mode3": 20.8},
            "amplitude": 0.68,
            "quality": 0.87,
            "coherence_boost": 0.04,
            "resonance_phase": "stable",
            "active_sources": ["NOAA-Kp-Derived", "GOES18-XRS-Ionosphere", "SWPC-GloTEC"],
            "earth_disturbance_level": 0.16,
            "truth_status": "real_derived",
            "source_timestamp": self._now - self._source_age_s,
            "generated_values": False,
        }
        return SimpleNamespace(to_dict=lambda: dict(payload))

    def get_earth_blessing(self, reading: Any) -> tuple[float, str]:
        assert reading is not None
        return 0.86, "EARTH'S FULL BLESSING"


class _LambdaSpy:
    def __init__(self) -> None:
        self.reading_names: list[str] = []

    def step(self, readings: list[Any], volatility: float = 0.0) -> Any:
        self.reading_names = [str(r.name) for r in readings]
        return SimpleNamespace(
            lambda_t=1.18,
            consciousness_psi=0.71,
            coherence_gamma=0.88,
            consciousness_level="FLOWING",
            symbolic_life_score=0.79,
        )


class _Connected7BAdapter:
    model = AUREON_7B_MODEL_NAME

    def __init__(self, decision: dict[str, Any]) -> None:
        self._text = json.dumps(decision, sort_keys=True, separators=(",", ":"))
        self.calls: list[dict[str, Any]] = []

    def prompt(self, messages: list[dict[str, Any]], system: str = "", **kwargs: Any) -> LLMResponse:
        self.calls.append({"messages": messages, "system": system, **kwargs})
        return LLMResponse(text=self._text, model=AUREON_7B_MODEL_NAME)


def test_schumann_ionospheric_research_enrichment_and_600s_live_throne_cadence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = time.time()
    _write_research_state(tmp_path, now)
    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path / "traces"))

    # 1. Verify SchumannResonanceBridge ingests fresh GOES-18 / GloTEC / ROTI telemetry
    bridge = SchumannResonanceBridge()
    bridge._research_telemetry_path = tmp_path / "state" / "aureon_research_solar_telemetry.json"
    iono = bridge._load_fresh_research_ionosphere(now)
    assert iono is not None
    assert "GOES18-XRS-Ionosphere" in iono["extra_sources"]
    assert "SWPC-GloTEC" in iono["extra_sources"]
    assert "NOAA-NCN-ROTI" in iono["extra_sources"]
    assert iono["goes_flux_w_m2"] == pytest.approx(2.4e-7)

    # 2. Verify DrAurisThrone stays LIVE across 420s NOAA cadence (>300s, <600s) and ingests 3 research organs
    bus = ThoughtBus(persist_path=None)
    pulse, _ = _seed_canonical_and_history(tmp_path, bus, now)
    spy = _LambdaSpy()
    throne = DrAurisThrone(
        hnc_receipt_fn=lambda: pulse,
        clock=lambda: now,
        receipt_max_age_s=LIVE_ORGANISM_RECEIPT_MAX_AGE_SECONDS,
        space_weather_bridge=_SpaceWeatherStub(now, noaa_age_s=420.0),
        schumann_bridge=_SchumannStub(now, source_age_s=420.0),
        earth_engine=EarthResonanceEngine(coherence_threshold=0.55, phase_lock_threshold=0.65),
        lambda_engine=spy,
        research_root=tmp_path,
    )
    throne._thought_bus = bus  # noqa: SLF001

    state = throne.refresh_once()
    assert state.data_available is True
    assert state.data_status == "live"
    assert state.gate_open is True
    assert state.advisory == "TRADE"
    assert state.generated_values is False
    assert spy.reading_names == [
        "space_weather",
        "schumann",
        "earth_disturbance",
        "hnc_canonical_field",
        "ionospheric_waveguide_rf",
        "outer_solar_heliosphere",
        "planetary_harmonic_pefc",
    ]
    assert "ionospheric_waveguide_rf" in state.alignment_details
    assert "outer_solar_heliosphere" in state.alignment_details
    assert "planetary_harmonic_pefc" in state.alignment_details
    assert "dr_auris_throne" in read_subfields(bus)

    payload = throne._evidence_payload(state)
    for flag in EVIDENCE_ONLY_FIELDS:
        assert payload[flag] is False


def test_aureon_7b_native_tokenizer_roundtrip_and_stream_metrics() -> None:
    tok = load_aureon_7b_tokenizer()
    assert tok.vocab_size == AUREON_7B_VOCAB_SIZE
    assert tok.eos_token_id == 1

    sample = (
        "system: [AUREON_ORGANISM_STATE]\n"
        '{"advisory":"TRADE","schumann_hz":7.83,"phi":1.618,"note":"Λ(t) Γ φ"}\n'
        "user: Synthesize Dr. Auris Throne planetary state.<eos>"
    )
    ids = tok.encode(sample)
    assert len(ids) > 10
    assert ids[-1] == tok.eos_token_id
    assert tok.decode(ids) == sample

    stream_a = tok.analyze_token_stream(ids)
    stream_b = tok.analyze_token_stream(ids)
    assert stream_a["token_ids_sha256"] == stream_b["token_ids_sha256"]
    assert stream_a["vocab_size"] == AUREON_7B_VOCAB_SIZE
    assert stream_a["token_count"] == len(ids)
    assert stream_a["empirical_entropy_nats"] > 0.0


def test_auris_7b_bridge_colony_gears_and_voice_filter_fail_closed_offline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = time.time()
    _write_research_state(tmp_path, now)
    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path / "traces"))
    monkeypatch.setenv("AUREON_LLM_OFFLINE", "1")

    bus = ThoughtBus(persist_path=None)
    pulse, history_receipt = _seed_canonical_and_history(tmp_path, bus, now)
    monkeypatch.setattr(
        "aureon.core.hnc_llm_gears._load_hnc_history",
        lambda: history_receipt,
    )

    throne = DrAurisThrone(
        hnc_receipt_fn=lambda: pulse,
        clock=lambda: now,
        receipt_max_age_s=LIVE_ORGANISM_RECEIPT_MAX_AGE_SECONDS,
        space_weather_bridge=_SpaceWeatherStub(now, noaa_age_s=360.0),
        schumann_bridge=_SchumannStub(now, source_age_s=360.0),
        earth_engine=EarthResonanceEngine(coherence_threshold=0.55, phase_lock_threshold=0.65),
        lambda_engine=_LambdaSpy(),
        research_root=tmp_path,
    )
    throne._thought_bus = bus  # noqa: SLF001
    monkeypatch.setattr(
        "aureon.intelligence.dr_auris_throne.get_dr_auris_throne",
        lambda: throne,
    )

    report = run_dr_auris_aureon_7b_cycle(
        root=tmp_path,
        bus=bus,
        throne=throne,
        refresh_throne=True,
        cortex_bands={"delta": 0.72, "alpha": 0.81, "gamma": 0.88},
        persist=True,
    )

    assert report["available"] is True
    assert report["generated_values"] is False
    assert report["orders_placed"] == 0
    assert report["borrowed_model_fallback"] is False
    assert report["inference_status"] == "standby_loopback_offline"
    assert report["reasoning"] is None
    assert report["colony"]["magnification"] == 9
    assert len(report["colony"]["assignments"]) == 9
    assert report["aureon_7b_checkpoint"]["vocab_size"] == AUREON_7B_VOCAB_SIZE
    assert report["tokenizer_stream"]["token_count"] > 50

    gears = report["organism_gears"]
    assert gears["all_turned"] is True
    assert gears["all_engaged"] is True
    auris_g = next(g for g in gears["gears"] if g["name"] == "auris")
    qgita_g = next(g for g in gears["gears"] if g["name"] == "qgita")
    assert auris_g["grounded_inputs"] >= 6
    assert auris_g["evidence_ratio"] >= 0.85
    assert qgita_g["engaged"] is True
    assert qgita_g["global_R"] is not None

    assert report["voice_filter"]["coherence"] > 0.0
    assert len(report["voice_filter"]["auris"]["votes"]) == 9
    assert (tmp_path / "state" / "aureon_dr_auris_7b_state.json").is_file()
    assert len(bus.recall("cell.divide", limit=20)) == 8
    assert len(bus.recall("auris.throne.aureon_7b_synthesis", limit=5)) == 1


def test_auris_7b_bridge_executes_aureon_organism_reasoner_when_7b_adapter_connected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = time.time()
    _write_research_state(tmp_path, now)
    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path / "traces"))
    monkeypatch.setenv("AUREON_LLM_OFFLINE", "1")

    bus = ThoughtBus(persist_path=None)
    pulse, history_receipt = _seed_canonical_and_history(tmp_path, bus, now)
    monkeypatch.setattr(
        "aureon.core.hnc_llm_gears._load_hnc_history",
        lambda: history_receipt,
    )

    throne = DrAurisThrone(
        hnc_receipt_fn=lambda: pulse,
        clock=lambda: now,
        receipt_max_age_s=LIVE_ORGANISM_RECEIPT_MAX_AGE_SECONDS,
        space_weather_bridge=_SpaceWeatherStub(now, noaa_age_s=120.0),
        schumann_bridge=_SchumannStub(now, source_age_s=120.0),
        earth_engine=EarthResonanceEngine(coherence_threshold=0.55, phase_lock_threshold=0.65),
        lambda_engine=_LambdaSpy(),
        research_root=tmp_path,
    )
    throne._thought_bus = bus  # noqa: SLF001
    monkeypatch.setattr(
        "aureon.intelligence.dr_auris_throne.get_dr_auris_throne",
        lambda: throne,
    )

    adapter = _Connected7BAdapter(
        {
            "verdict": "supported",
            "cited_sources": ["S1_auris_throne", "S4_planetary_harmonic_pefc"],
            "confidence": 0.84,
            "action": "report",
            "rationale": "Dr. Auris Throne receipts and PEFC planetary harmonics confirm coherent read-only alignment.",
        }
    )

    report = run_dr_auris_aureon_7b_cycle(
        root=tmp_path,
        bus=bus,
        throne=throne,
        refresh_throne=True,
        cortex_bands={"delta": 0.74, "alpha": 0.82, "gamma": 0.89},
        llm_adapter=adapter,
        persist=False,
    )

    assert len(adapter.calls) == 1
    assert adapter.calls[0]["temperature"] == 0.0
    assert report["inference_status"] == "live_aureon_7b_reported"
    assert report["reasoning"] is not None
    assert report["reasoning"]["validation"]["valid"] is True
    assert report["reasoning"]["execution"]["report_delivered"] is True
    assert report["reasoning"]["execution"]["external_action"] is False
    assert report["post_inference_gears"] is not None
    assert report["post_inference_gears"]["parsed"] is True
    assert report["post_inference_gears"]["all_turned"] is True
    assert report["post_inference_gears"]["all_engaged"] is True
    assert report["reply_voice_filter"] is not None
    assert len(bus.recall("organism.reasoning.receipt", limit=5)) == 1


def test_tandem_cognitive_nexus_brings_dr_auris_throne_and_7b_online(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from aureon.core.aureon_tandem_cognitive_nexus import run_tandem_cognitive_cycle

    now = time.time()
    _write_research_state(tmp_path, now)
    monkeypatch.setenv("AUREON_BUS_TRACE_DIR", str(tmp_path / "traces"))
    monkeypatch.setenv("AUREON_LLM_OFFLINE", "1")

    bus = ThoughtBus(persist_path=None)
    pulse, history_receipt = _seed_canonical_and_history(tmp_path, bus, now)
    monkeypatch.setattr(
        "aureon.core.hnc_llm_gears._load_hnc_history",
        lambda: history_receipt,
    )

    throne = DrAurisThrone(
        hnc_receipt_fn=lambda: pulse,
        clock=lambda: now,
        receipt_max_age_s=LIVE_ORGANISM_RECEIPT_MAX_AGE_SECONDS,
        space_weather_bridge=_SpaceWeatherStub(now, noaa_age_s=390.0),
        schumann_bridge=_SchumannStub(now, source_age_s=390.0),
        earth_engine=EarthResonanceEngine(coherence_threshold=0.55, phase_lock_threshold=0.65),
        lambda_engine=_LambdaSpy(),
        research_root=tmp_path,
    )
    throne._thought_bus = bus  # noqa: SLF001
    monkeypatch.setattr(
        "aureon.intelligence.dr_auris_throne.get_dr_auris_throne",
        lambda: throne,
    )

    report = run_tandem_cognitive_cycle(
        root=tmp_path,
        bus=bus,
        refresh_live_hnc=False,
        refresh_solar_feeds=False,
        refresh_world_pillars=False,
        step_auris_throne=True,
        step_consciousness=False,
        force_wave_swarm=False,
        persist=True,
    )

    assert report["available"] is True
    assert report["orders_placed"] == 0
    assert report["generated_values"] is False
    assert report["tiers"]["cosmic_heliospheric"]["dr_auris_throne"]["available"] is True
    assert "dr_auris_throne" in report["field_producers"]["live_sources"]
    assert report["auris_7b_synthesis"] is not None
    assert report["auris_7b_synthesis"]["available"] is True
    assert report["auris_7b_synthesis"]["colony"]["magnification"] == 9
    assert report["auris_7b_synthesis"]["organism_gears"]["all_engaged"] is True
