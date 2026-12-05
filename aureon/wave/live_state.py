"""Shared live run loop for the obsidian-wave dashboards (browser + terminal).

One continuously running, measurement-only SPSA control loop drives everything the
dashboards render: emitter phases, receiver detector intensities, routing SNR,
transmission efficiency, gate audits and HNC telemetry. Zero synthetic data — every
rendered figure comes from a live kernel run (wave_kernels forward passes) or from
the same sealed telemetry lane the CLI reports use.

Threads:
    loop      - converts the seeded fixture once, rebuilds the adapter on modality
                change, advances the drift random walk, steps the SPSA controller,
                and snapshots state under a lock.
    audit     - triggered on a step cadence (or on reconfigure) to refresh a full
                GateAuditReport in the background.
    telemetry - computes the sealed HNC telemetry lane once at startup.
"""

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

import json
import threading
import time
import os
from collections import deque
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from .controller import MeasurementOnlySPSAController
from .converter import convert_obsidian_substrate
from .gate_runner import evaluate_hnc_telemetry, run_full_gate_audit
from .wave_kernels import AcousticPhononicAdapter, RFDiffractiveAdapter

OBSIDIAN_FIXTURE: dict[str, Any] = {
    "sample_id": "obs_fixture_01",
    "source_kind": "test-fixture",
    "sio2_wt_pct": 73.5,
    "fe3o4_vol_frac": 0.045,
    "epsilon_r": 6.0,
    "tan_delta": 0.015,
    "density_kg_m3": 2400.0,
    "velocity_m_s": 5800.0,
    "plate_thickness_m": 0.012,
    "roughness_std_m": 0.0008,
}

ADAPTERS: dict[str, type] = {
    "rf": RFDiffractiveAdapter,
    "acoustic": AcousticPhononicAdapter,
}

AUDIT_EVERY_STEPS = 240
LOOP_TICK_SLEEP_S = 0.004
DRIFT_SCALE = 0.04

MATERIAL_CSV_OVERRIDE_ENV = "AUREON_WAVE_MATERIAL_CSV"
MATERIAL_CSV_RELATIVE = Path("data") / "wave_material.csv"
_MATERIAL_PROVENANCE = ("live", "derived", "cached")
_WAVE_ROOT = Path(__file__).resolve().parents[2]
WAVE_STATUS_PATH = Path(os.environ.get("AUREON_WAVE_STATUS_PATH", "")) if os.environ.get("AUREON_WAVE_STATUS_PATH") else _WAVE_ROOT / "state" / "wave_live_status.json"
WAVE_STATUS_INTERVAL_S = 2.0
WAVE_BUS_PUBLISH_INTERVAL_S = 5.0


def _atomic_write_status(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    os.replace(temporary, path)


def _publish_wave_status(payload: dict[str, Any]) -> None:
    try:
        from aureon.core.aureon_thought_bus import think

        think(payload, topic="obsidian_wave.substrate_live", source="obsidian_wave")
    except Exception:
        pass


def load_measured_material() -> tuple[Any, str]:
    """
    Read the real measured substrate record (data/wave_material.csv, overridable
    via AUREON_WAVE_MATERIAL_CSV) and route the first complete row through the
    connector's full physics validation ladder.

    Returns (ConversionResult | None, note). A row counts only when every one of
    the 8 measured fields is non-blank and source_kind is a physical-record
    provenance (live/derived/cached). Placeholders are never rendered: anything
    incomplete keeps the caller on the sealed reference fixture, clearly labeled.
    """
    override = os.environ.get(MATERIAL_CSV_OVERRIDE_ENV, "").strip()
    csv_path = Path(override) if override else (_WAVE_ROOT / MATERIAL_CSV_RELATIVE)
    if not csv_path.is_absolute():
        csv_path = _WAVE_ROOT / csv_path
    if not csv_path.is_file():
        return None, f"material_csv_absent:{csv_path.name}"

    import csv as _csv

    accepted_note = ""
    try:
        rows = [
            line for line in csv_path.read_text(encoding="utf-8-sig").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        if not rows:
            return None, "material_csv_empty"
        reader = _csv.reader(rows)
        values: list[list[str]] = [row for row in reader]
    except Exception as exc:
        return None, f"material_csv_read_error:{type(exc).__name__}"

    if not values:
        return None, "material_csv_empty"
    if [c.strip().lower() for c in values[0][:10]] == [
        "sample_id", "source_kind", "sio2_wt_pct", "fe3o4_vol_frac", "epsilon_r",
        "tan_delta", "density_kg_m3", "velocity_m_s", "plate_thickness_m", "roughness_std_m",
    ]:
        values = values[1:]

    complete_seen = 0
    for row in values:
        cells = [c.strip() for c in row]
        if len(cells) < 10 or any(not c for c in cells[:10]):
            continue
        complete_seen += 1
        row_text = ",".join(cells[:10])
        result = convert_obsidian_substrate(row_text)
        if not result.valid:
            accepted_note += f"|rejected:{result.rejection_reason}"
            continue
        if result.provenance.source_kind not in _MATERIAL_PROVENANCE:
            accepted_note += f"|rejected:nonphysical_provenance:{result.provenance.source_kind}"
            continue
        return (
            result,
            f"measured_material:{result.provenance.sample_id}:"
            f"digest_{result.provenance.digest_sha256[:12]}",
        )
    if complete_seen:
        note = f"material_row_incomplete_or_invalid:awaiting_measured_values{accepted_note}"
    else:
        note = "material_row_placeholder_only:awaiting_measured_values"
    return None, note


class WaveLiveRun:
    """Thread-safe live substrate run; one instance serves every dashboard view."""

    def __init__(
        self,
        modality: str = "rf",
        closed_loop: bool = True,
        shuffle_null: bool = False,
        target_ch: int = 2,
        *,
        audit_steps: int = 120,
        history: int = 240,
        seed: int = 101,
        conversion: Any = None,
        enable_status_telemetry: bool = False,
    ):
        if modality not in ADAPTERS:
            raise ValueError(f"unknown_modality:{modality}")
        if not 0 <= int(target_ch) <= 3:
            raise ValueError("target_ch_must_be_0_to_3")
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._audit_kick = threading.Event()
        self._threads: list[threading.Thread] = []
        self._cfg: dict[str, Any] = {
            "modality": modality,
            "closed_loop": bool(closed_loop),
            "shuffle_null": bool(shuffle_null),
            "target_ch": int(target_ch),
        }
        self._audit_steps = int(audit_steps)
        self._history: deque[float] = deque(maxlen=int(history))
        self._seed = int(seed)
        self._status_telemetry_enabled = bool(enable_status_telemetry)
        if conversion is not None:
            self._conv = conversion
            self._material_note = "explicit_conversion_injected"
        else:
            measured, note = load_measured_material()
            if measured is not None:
                self._conv = measured
                self._material_note = note
            else:
                self._conv = convert_obsidian_substrate(OBSIDIAN_FIXTURE)
                self._material_note = f"sealed_reference_fixture:{note}"

        self._step = 0
        self._phases = [0.0] * 8
        self._intensities = [0.0] * 4
        self._snr_db = 0.0
        self._eff = 0.0
        self._plate: dict[str, Any] | None = None
        self._gate_report: dict[str, Any] | None = None
        self._hnc_telemetry: dict[str, Any] | None = None
        self._error: str | None = None

    # ------------------------------------------------------------- lifecycle
    def start(self) -> None:
        if self._threads:
            return
        loop = threading.Thread(target=self._run_loop, daemon=True, name="obsidian-wave-loop")
        audit = threading.Thread(target=self._run_audit_worker, daemon=True, name="obsidian-wave-audit")
        telemetry = threading.Thread(target=self._run_telemetry_worker, daemon=True, name="obsidian-wave-telemetry")
        threads = [loop, audit, telemetry]
        if self._status_telemetry_enabled:
            threads.append(
                threading.Thread(target=self._run_status_worker, daemon=True, name="obsidian-wave-status")
            )
        self._threads = threads
        for thread in self._threads:
            thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._audit_kick.set()
        for thread in self._threads:
            thread.join(timeout=3.0)
        self._threads = []

    def reconfigure(self, **changes: Any) -> dict[str, Any]:
        """Hot-swap modality / loop mode / null arm / target detector."""
        unknown = [key for key in changes if key not in self._cfg]
        if unknown:
            raise ValueError(f"unknown_config_keys:{unknown}")
        if "modality" in changes and changes["modality"] not in ADAPTERS:
            raise ValueError(f"unknown_modality:{changes['modality']}")
        if "target_ch" in changes and not 0 <= int(changes["target_ch"]) <= 3:
            raise ValueError("target_ch_must_be_0_to_3")
        with self._lock:
            self._cfg.update(changes)
            cfg = dict(self._cfg)
        self._audit_kick.set()
        return cfg

    # -------------------------------------------------------------- snapshot
    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "config": dict(self._cfg),
                "step": int(self._step),
                "phases": list(self._phases),
                "intensities": list(self._intensities),
                "snr_db": float(self._snr_db),
                "transmission_efficiency": float(self._eff),
                "snr_history": list(self._history),
                "plate": self._plate,
                "gate_report": self._gate_report,
                "hnc_telemetry": self._hnc_telemetry,
                "provenance": self._provenance_json(),
                "material_note": self._material_note,
                "error": self._error,
                "ts": time.time(),
            }

    def _provenance_json(self) -> dict[str, Any]:
        prov = self._conv.provenance
        return {
            "sample_id": prov.sample_id,
            "source_kind": prov.source_kind,
            "raw_format": prov.raw_format,
            "digest_sha256": prov.digest_sha256,
            "seed": prov.seed,
        }

    # ----------------------------------------------------------------- plate
    @staticmethod
    def _plate_snapshot(adapter: Any) -> dict[str, Any]:
        pkt = adapter.pkt
        return {
            "width_m": float(adapter.width_m),
            "slit_period_m": float(pkt.slit_period_m),
            "plate_thickness_m": float(pkt.plate_thickness_m),
            "roughness_m": list(pkt.roughness_profile_m),
            "masks": [np.asarray(mask).astype(int).tolist() for mask in adapter.masks],
            "emitter_x": [float(v) for v in adapter.emitter_x],
            "detector_centers": [float(v) for v in adapter.detector_centers],
            "num_layers": int(adapter.num_layers),
        }

    # ----------------------------------------------------------------- loops
    def _run_loop(self) -> None:
        rng = np.random.default_rng(self._seed)
        drift = np.zeros(8)
        ctrl = MeasurementOnlySPSAController()
        adapter: Any = None
        built_modality: str | None = None
        steps_since_audit = 0
        try:
            while not self._stop.is_set():
                with self._lock:
                    cfg = dict(self._cfg)
                if adapter is None or built_modality != cfg["modality"]:
                    adapter = ADAPTERS[cfg["modality"]](self._conv)
                    built_modality = cfg["modality"]
                    ctrl = MeasurementOnlySPSAController()
                    with self._lock:
                        self._plate = self._plate_snapshot(adapter)
                drift = drift + rng.normal(0.0, DRIFT_SCALE, size=8)
                out = ctrl.step(
                    adapter,
                    target_ch=cfg["target_ch"],
                    drift=drift,
                    closed_loop=cfg["closed_loop"],
                    shuffle_null=cfg["shuffle_null"],
                )
                # ctrl.step returns scalars only; take one final detector-plane readout
                # (identical phases + drift -> deterministic intensities) for the views.
                res = adapter.forward(ctrl.phases, drift, shuffle_null=cfg["shuffle_null"])
                intensities = res["intensities"]
                with self._lock:
                    self._step += 1
                    self._phases = [float(v) for v in ctrl.phases]
                    self._intensities = [float(v) for v in intensities]
                    self._snr_db = float(out["snr_db"])
                    self._eff = float(out["eff"])
                    self._history.append(self._snr_db)
                steps_since_audit += 1
                if steps_since_audit >= AUDIT_EVERY_STEPS:
                    self._audit_kick.set()
                    steps_since_audit = 0
                time.sleep(LOOP_TICK_SLEEP_S)
        except Exception as exc:  # pragma: no cover - defensive: never kill the thread silently
            with self._lock:
                self._error = f"loop_error:{type(exc).__name__}:{exc}"

    def _run_audit_worker(self) -> None:
        while not self._stop.is_set():
            self._audit_kick.wait(timeout=1.0)
            if self._stop.is_set():
                break
            self._audit_kick.clear()
            with self._lock:
                modality = self._cfg["modality"]
            try:
                report = run_full_gate_audit(modality=modality, steps=self._audit_steps)
                with self._lock:
                    self._gate_report = asdict(report)
            except Exception as exc:  # pragma: no cover - defensive
                with self._lock:
                    self._error = f"audit_error:{type(exc).__name__}:{exc}"

    def _run_telemetry_worker(self) -> None:
        try:
            packet = self._conv.harmonic_packet
            if packet is None:
                return
            telemetry = evaluate_hnc_telemetry(packet)
            with self._lock:
                self._hnc_telemetry = telemetry
        except Exception as exc:  # pragma: no cover - defensive
            with self._lock:
                self._error = f"telemetry_error:{type(exc).__name__}:{exc}"

    # ------------------------------------------------------ status telemetry
    def _status_payload(self, snap: dict[str, Any]) -> dict[str, Any]:
        cfg = snap["config"]
        gate = snap.get("gate_report") or {}
        hnc = snap.get("hnc_telemetry") or {}
        return {
            "ok": snap.get("error") is None,
            "modality": cfg["modality"],
            "closed_loop": cfg["closed_loop"],
            "shuffle_null": cfg["shuffle_null"],
            "target_ch": cfg["target_ch"],
            "step": snap["step"],
            "snr_db": snap["snr_db"],
            "transmission_efficiency": snap["transmission_efficiency"],
            "gate_a_passed": gate.get("gate_a_passed"),
            "gate_b_passed": gate.get("gate_b_passed"),
            "null_control_passed": gate.get("null_control_passed"),
            "hnc_internal_coherence": hnc.get("hnc_internal_coherence"),
            "material_note": snap.get("material_note"),
            "provenance": snap.get("provenance"),
            "error": snap.get("error"),
            "claim_boundary": "measurement-only simulation; no orders",
            "updated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    def _run_status_worker(self) -> None:
        last_publish = 0.0
        while not self._stop.is_set():
            self._stop.wait(WAVE_STATUS_INTERVAL_S)
            if self._stop.is_set():
                break
            path = Path(os.environ.get("AUREON_WAVE_STATUS_PATH") or WAVE_STATUS_PATH)
            payload = self._status_payload(self.snapshot())
            try:
                _atomic_write_status(path, payload)
            except OSError:
                pass
            now = time.monotonic()
            if now - last_publish >= WAVE_BUS_PUBLISH_INTERVAL_S:
                _publish_wave_status(payload)
                last_publish = now
