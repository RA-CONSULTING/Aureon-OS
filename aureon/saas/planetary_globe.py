"""Aggregated Planetary, Harmonic & Market Command Console read-only SaaS payload.

Mounted onto the :8790 Operator & SaaS Flask gateway via ``register_saas_routes(app)``:
  * GET /api/planetary/globe   — Layer 01 feeds + Layer 02 HNC/Auris/RF/DWC + Layer 03/04 governance
  * GET /api/planetary/ovation — NOAA OVATION 360x181 GPU aurora grid (base64 Uint8Array)
  * GET /api/planetary/omm     — Cached CelesTrak CCSDS OMM JSON (stations + active, 6-digit NORAD intact)
  * GET /api/planetary/stream  — SSE fan-out for live planetary + FocusDirector updates

Strictly offline-safe under ``AUREON_LLM_OFFLINE=1`` / ``AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS=1``,
preserving ``orders=0`` and ``release_boundary="HOLD"``.
"""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aureon.planetary.command_feeds import (
    EVIDENCE_L02,
    EVIDENCE_L03,
    EVIDENCE_L04,
    build_planetary_feed_bundle,
    fetch_or_load_celestrak_omm,
)
from aureon.saas.substrates import build_substrates_payload

_ROOT = Path(__file__).resolve().parents[2]
_STATE_DIR = _ROOT / "state"


def _allow_live_network(requested: bool = False) -> bool:
    if not requested:
        return False
    if os.environ.get("AUREON_LLM_OFFLINE") == "1" or os.environ.get("AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS") == "1":
        return False
    return not os.environ.get("PYTEST_CURRENT_TEST")


def _read_json_file(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        parsed = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _read_rf_benchmark_latest() -> dict[str, Any]:
    candidates = list(_STATE_DIR.glob("rf_*/runs/**/rf_benchmark_audit.jsonl"))
    if not candidates:
        return {
            "available": False,
            "evidence_layer": EVIDENCE_L02,
            "truth_status": "no_data",
            "latest": None,
        }
    newest = max(candidates, key=lambda p: p.stat().st_mtime)
    try:
        lines = newest.read_text(encoding="utf-8", errors="replace").splitlines()
        last_row = json.loads(lines[-1]) if lines else None
    except Exception:
        last_row = None
    return {
        "available": isinstance(last_row, dict),
        "evidence_layer": EVIDENCE_L02,
        "truth_status": "real_derived" if isinstance(last_row, dict) else "no_data",
        "retrievedAt": datetime.fromtimestamp(newest.stat().st_mtime, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "latest": last_row if isinstance(last_row, dict) else None,
    }


def _build_auris_9_nodes_layer() -> dict[str, Any]:
    """Read real 9-node Auris telemetry honestly, surfacing hold_nodes & no_data without filler."""
    node_names = [
        "Owl",
        "Deer",
        "Dolphin",
        "Tiger",
        "Hummingbird",
        "CargoShip",
        "Clownfish",
        "Falcon",
        "Panda",
    ]
    auris7b = _read_json_file(_STATE_DIR / "aureon_dr_auris_7b_state.json")
    votes_raw = (((auris7b or {}).get("voice_filter") or {}).get("auris") or {}).get("votes")
    vote_by_name: dict[str, dict[str, Any]] = {}
    if isinstance(votes_raw, list):
        for row in votes_raw:
            if isinstance(row, dict) and row.get("node"):
                vote_by_name[str(row["node"]).lower()] = row

    nodes: list[dict[str, Any]] = []
    hold_nodes: list[str] = []
    for name in node_names:
        v = vote_by_name.get(name.lower())
        if v is None:
            hold_nodes.append(name)
            nodes.append(
                {
                    "name": name,
                    "status": "no_data",
                    "confidence": None,
                    "verdict": "HOLD",
                    "reasoning": "awaiting_live_series",
                }
            )
        else:
            verdict = str(v.get("verdict") or "HOLD")
            if verdict.upper() in {"HOLD", "VETO", "NO_DATA"}:
                hold_nodes.append(name)
            nodes.append(
                {
                    "name": name,
                    "status": "live",
                    "confidence": v.get("confidence"),
                    "verdict": verdict,
                    "reasoning": v.get("reasoning"),
                }
            )

    return {
        "evidence_layer": EVIDENCE_L02,
        "caveat": "Company-recorded HNC/Auris lattice interpretation; never implies independent validation.",
        "available": len(vote_by_name) > 0,
        "truth_status": "real_derived" if len(vote_by_name) > 0 else "no_data",
        "nodes": nodes,
        "hold_nodes": hold_nodes,
        "throne_state": (auris7b or {}).get("throne_state"),
        "orders": 0,
    }


def build_planetary_globe_payload(
    *,
    refresh: bool = False,
    include_ovation: bool = False,
    include_omm: bool = False,
) -> dict[str, Any]:
    """Compose the full Four-Layer Planetary, Harmonic & Market Command snapshot."""
    allow_net = _allow_live_network(refresh)
    layer01_feeds = build_planetary_feed_bundle(
        allow_network=allow_net,
        include_ovation_grid=include_ovation,
        include_omm=include_omm,
        publish_thought_bus=allow_net,
    )

    hnc_core = _read_json_file(_STATE_DIR / "hnc_core_state.json")
    veto_state = _read_json_file(_STATE_DIR / "aureon_veto_consensus_state.json")
    focus_state = _read_json_file(_STATE_DIR / "aureon_focus_director_state.json")
    substrates = build_substrates_payload()
    rf_bench = _read_rf_benchmark_latest()
    auris_lattice = _build_auris_9_nodes_layer()

    now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    any_live = bool(
        (hnc_core is not None)
        or (layer01_feeds["swpc"]["kp_and_scales"].get("available"))
        or (layer01_feeds["hazards"]["usgs_earthquakes"].get("available"))
    )

    return {
        "schema": "aureon.saas.planetary_globe.v1",
        "available": True,
        "truth_status": "real_derived" if any_live else "no_data",
        "generated_at": now_iso,
        "generated_values": False,
        "release_boundary": "HOLD",
        "orders": 0,
        "heart_charter": {
            "alive": True,
            "love": "stewardship",
            "power": "bounded_read_only",
            "symbolic_life_score": (hnc_core or {}).get("symbolic_life_score"),
        },
        "layer_01_source_linked": layer01_feeds,
        "layer_02_company_recorded": {
            "evidence_layer": EVIDENCE_L02,
            "caveat": "Internal HNC, Auris, RF & obsidian_wave DWC telemetry; does not imply external validation.",
            "hnc_field": hnc_core,
            "auris_lattice": auris_lattice,
            "rf_benchmark": rf_bench,
            "wave_dwc_substrates": substrates,
        },
        "layer_03_authority_required": {
            "evidence_layer": EVIDENCE_L03,
            "release_boundary": "HOLD",
            "default_approval": False,
            "conscience_veto": veto_state,
            "approval_states_allowed": ["approve", "revise", "decline"],
        },
        "layer_04_approval_bounded": {
            "evidence_layer": EVIDENCE_L04,
            "focus_director": focus_state,
            "disclosure_scope": "public_research_telemetry_only",
        },
    }


def build_planetary_ovation_payload(*, refresh: bool = False) -> dict[str, Any]:
    bundle = build_planetary_feed_bundle(
        allow_network=_allow_live_network(refresh),
        include_ovation_grid=True,
        include_omm=False,
        publish_thought_bus=False,
    )
    return {
        "schema": "aureon.saas.planetary_ovation.v1",
        "release_boundary": "HOLD",
        "orders": 0,
        "ovation": bundle["swpc"]["ovation_aurora"],
    }


def build_planetary_omm_payload(*, refresh: bool = False) -> dict[str, Any]:
    allow_net = _allow_live_network(refresh)
    stations = fetch_or_load_celestrak_omm("stations", allow_network=allow_net)
    active = fetch_or_load_celestrak_omm("active", allow_network=allow_net)
    return {
        "schema": "aureon.saas.planetary_omm.v1",
        "release_boundary": "HOLD",
        "orders": 0,
        "norad_six_digit_rule": "CCSDS_OMM_JSON_REQUIRED",
        "stations": stations,
        "active": active,
    }


def iter_planetary_sse_events(*, max_events: int = 0, interval_s: float = 2.0):
    """Yield SSE data lines carrying live planetary + FocusDirector frames."""
    sent = 0
    while True:
        payload = {
            "type": "planetary.globe.tick",
            "ts": round(time.time(), 3),
            "ts_iso": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "release_boundary": "HOLD",
            "orders": 0,
            "hnc_field": _read_json_file(_STATE_DIR / "hnc_core_state.json"),
            "focus_frame": _read_json_file(_STATE_DIR / "aureon_focus_director_state.json"),
            "veto_state": _read_json_file(_STATE_DIR / "aureon_veto_consensus_state.json"),
        }
        yield f"data: {json.dumps(payload, sort_keys=True)}\n\n"
        sent += 1
        if max_events > 0 and sent >= max_events:
            break
        time.sleep(interval_s)
