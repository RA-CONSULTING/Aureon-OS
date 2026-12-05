"""Consolidated read-only status for the Aureon substrate integrations.

One payload for the SaaS surfaces, built strictly from files on disk:

    * obsidian-wave live lane      state/wave_live_status.json
    * HNC-DWC live organ           state/dwc_live_status.json
    * measured proofs              reports/measured/{wave,dwc,hnc_calibration,hnc_power}.json
    * HNC wave swarm               trace hnc_wave_swarm_calibration (latest organ self-check)
    * plug-and-play device build   state/wave_swarm/ (profile, plan, nodes, rigs, build skill)

Never boots an engine, never writes state, never raises: a missing file degrades
its section to ``available:false / truth_status:no_data`` and the consolidated
payload records every source file with its age. Figures are cited from the
receipts; the live lanes are real_derived telemetry from the running organs.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[2]
WAVE_STATUS_PATH = _ROOT / "state" / "wave_live_status.json"
DWC_STATUS_PATH = _ROOT / "state" / "dwc_live_status.json"
REPORTS_DIR = _ROOT / "reports" / "measured"
PROOF_FILES = {
    "wave": "wave.json",
    "dwc": "dwc.json",
    "hnc_calibration": "hnc_calibration.json",
    "hnc_power": "hnc_power.json",
}
LIVE_FRESH_S = 300.0


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return payload if isinstance(payload, dict) else None


def _age_s(path: Path) -> float | None:
    try:
        return round(time.time() - path.stat().st_mtime, 1)
    except OSError:
        return None


def _live_section(path: Path, fields: tuple[str, ...]) -> dict[str, Any]:
    payload = _read_json(path)
    if payload is None:
        return {"available": False, "truth_status": "no_data", "freshness_s": None, "live": None}
    live = {key: payload.get(key) for key in fields}
    age = _age_s(path)
    live["updated_utc"] = payload.get("updated_utc")
    return {
        "available": True,
        "truth_status": "real_derived",
        "freshness_s": age,
        "fresh": bool(age is not None and age <= LIVE_FRESH_S),
        "live": live,
    }


def _proof_section(name: str) -> dict[str, Any]:
    path = REPORTS_DIR / PROOF_FILES[name]
    payload = _read_json(path)
    if payload is None:
        return {"available": False, "truth_status": "no_data", "status": "unavailable"}
    checks = payload.get("critical_checks") or {}
    section: dict[str, Any] = {
        "available": True,
        "truth_status": "real_derived",
        "status": payload.get("status"),
        "generated_utc": payload.get("generated_utc"),
        "critical_checks_passed": sum(1 for value in checks.values() if value) if isinstance(checks, dict) else None,
        "critical_checks_total": len(checks) if isinstance(checks, dict) else None,
    }
    headline = payload.get("headline")
    if isinstance(headline, dict):
        section["headline"] = {
            key: headline.get(key)
            for key in (
                "n2_bv",
                "n2_grover",
                "n3_grover",
                "n3_grover_energy_fraction",
                "chsh_classical_wave",
            )
        }
    fit = payload.get("fit") or {}
    if isinstance(fit, dict) and fit:
        holdout = (payload.get("holdout") or {}).get("fitted_clamped_beta") or {}
        section["calibration"] = {
            "installed": payload.get("installed"),
            "holdout_r_squared": holdout.get("r_squared"),
            "beta_clamped": fit.get("beta_clamped"),
        }
    gates = payload.get("gates")
    if isinstance(gates, dict):
        section["gates_status"] = gates.get("status")
    return section


def _swarm_calibration() -> dict[str, Any] | None:
    """Latest fresh wave-swarm organ row (read-only trace), else None."""
    try:
        from aureon.swarm.wave_metacognition import read_latest_calibration

        return read_latest_calibration()
    except Exception:
        return None


def _swarm_build() -> dict[str, Any]:
    """This device's plug-and-play build (read-only state files)."""
    try:
        from aureon.swarm.wave_bootstrap import build_status

        return build_status()
    except Exception:
        return {"available": False}


def _swarm_section() -> dict[str, Any]:
    row = _swarm_calibration()
    build = _swarm_build()
    out: dict[str, Any] = {"available": bool(row) or bool(build.get("available")),
                           "truth_status": "real_derived" if (row or build.get("available")) else "no_data"}
    if row:
        out["calibration"] = {
            "state": row.get("state"), "substrate": row.get("substrate"), "recipe_intact": row.get("recipe_intact"),
            "gamma_min": row.get("gamma_min"), "helios_confidence": row.get("helios_confidence"),
            "composition": row.get("composition"),
            "sentinels": [{k: s.get(k) for k in ("task", "N", "nodes", "success", "helios", "margin_se")}
                          for s in row.get("sentinels") or []],
            "realdata": row.get("realdata"), "ts": row.get("ts"),
        }
    if build.get("available"):
        rigs = build.get("rigs") or []
        out["device_build"] = {
            "mode": (build.get("plan") or {}).get("mode"), "workers": (build.get("plan") or {}).get("workers"),
            "progress": build.get("progress"), "built": build.get("built"), "remaining": build.get("remaining"),
            "training": build.get("training"), "eta_hours_remaining": build.get("eta_hours_remaining"),
            "skill_status": (build.get("skill") or {}).get("status"),
            "rigs_admitted": sum(bool(r.get("admitted")) for r in rigs), "rigs_seen": len(rigs),
        }
    return out


def build_substrates_payload() -> dict[str, Any]:
    """Consolidated substrate status for GET /api/substrates, /api/organism and /api/pulse."""
    try:
        wave = _live_section(
            WAVE_STATUS_PATH,
            ("modality", "closed_loop", "shuffle_null", "step", "snr_db", "transmission_efficiency",
             "gate_a_passed", "gate_b_passed", "null_control_passed", "material_note"),
        )
        dwc = _live_section(
            DWC_STATUS_PATH,
            ("cell", "phase", "success", "energy_on_answer", "best_success", "total_cycles", "emitter_cycles", "plane_cycles"),
        )
        proofs = {name: _proof_section(name) for name in PROOF_FILES}
        swarm = _swarm_section()
        any_live = wave["available"] or dwc["available"] or swarm["available"]
        any_proof = any(section["available"] for section in proofs.values())
        truth_status = "real_derived" if (any_live or any_proof) else "no_data"
        sources = [
            {"file": "state/wave_live_status.json", "available": wave["available"], "age_s": wave["freshness_s"]},
            {"file": "state/dwc_live_status.json", "available": dwc["available"], "age_s": dwc["freshness_s"]},
        ] + [
            {"file": f"reports/measured/{PROOF_FILES[name]}", "available": section["available"]}
            for name, section in proofs.items()
        ] + [
            {"file": "trace:hnc_wave_swarm_calibration", "available": "calibration" in swarm},
            {"file": "state/wave_swarm/", "available": "device_build" in swarm},
        ]
        return {
            "available": bool(any_live or any_proof),
            "truth_status": truth_status,
            "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
            "wave": {**wave, "proof": proofs["wave"]},
            "dwc": {**dwc, "proof": proofs["dwc"]},
            "hnc": {
                "calibration": proofs["hnc_calibration"],
                "power": proofs["hnc_power"],
            },
            "swarm": swarm,
            "sources": sources,
            "claim_boundary": (
                "Read-only substrate telemetry and cited receipts. Wave and DWC lanes are "
                "measurement-only simulations; the wave swarm is simulated unless an admitted rig "
                "declares physical; no orders. Missing files render no_data, never "
                "a fabricated value."
            ),
        }
    except Exception as exc:  # never sink a GET on a substrate read
        return {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
