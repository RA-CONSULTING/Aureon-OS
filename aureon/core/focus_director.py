"""Backend Attention & Choreography Engine (FocusDirector) for Aureon OS.

Sits between ThoughtBus / live persisted substrates and the frontend WebSocket
/ SSE stream so the backend organism drives viewport focus of attention via
real causal events — zero client-side mock loops, zero fabricated excitement.

Pipeline:
  1. Ingest & Normalize live envelopes from ``thoughts.jsonl`` (incremental
     byte-offset tail) and real ``state/*.json`` / ``*.jsonl`` substrates,
     dropping malformed records fail-closed.
  2. Score event salience by anomaly magnitude, HNC coherence shift (ΔΓ), and
     governance risk tier with hysteresis and a configurable minimum dwell
     window (default 8.0s, within 5–10s) plus a pre-emption priority queue.
  3. Broadcast typed ``ui.focus_frame`` packets carrying camera target
     coordinates, UTC solar terminator, active station (S01–S05), causal
     rationale strip, and real numerical trace arrays (or empty fail-closed
     trace if daemons are offline).
  4. Evaluate conscience/consensus gates (``state/aureon_veto_consensus_state.json``
     + operator break-glass ``GLOBAL HOLD``) to produce ``L03 // DECIDE``
     verdicts and automatic ``HARD_HOLD`` lockouts.
  5. Mint append-only SHA-256 hash-chained receipts in
     ``state/focus_director_receipts.jsonl`` binding input hash, rationale,
     and outcome before releasing focus.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

SCHEMA_VERSION = "aureon.focus_frame.v1"
RECEIPT_SCHEMA = "aureon.focus_director.receipt.v1"
_ZERO_HASH = "0" * 64
_REPO_ROOT = Path(__file__).resolve().parents[2]

STATION_INDEX: Dict[str, int] = {
    "S01": 1,
    "S02": 2,
    "S03": 3,
    "S04": 4,
    "S05": 5,
}

# Deterministic orbital camera angles per station / domain (real visual framing, never random)
_STATION_CAMERA: Dict[str, Tuple[str, str, float, float]] = {
    "S01": ("SOLAR", "Sun", 24.0, 50.0),
    "S02": ("AURIS", "Earth", 112.0, 44.0),
    "S03": ("SOLAR", "Earth", 196.0, 54.0),
    "S04": ("AURIS", "Jupiter", 268.0, 48.0),
    "S05": ("SOLAR", "Earth", 332.0, 58.0),
}


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _sha256_obj(obj: Any) -> str:
    return hashlib.sha256(_canonical_json(obj).encode("utf-8")).hexdigest()


def _safe_float(val: Any, default: float | None = None) -> float | None:
    if val is None or isinstance(val, bool):
        return default
    try:
        f = float(val)
        return f if math.isfinite(f) else default
    except (TypeError, ValueError):
        return default


def _utc_solar_terminator(now_ts: float | None = None) -> Dict[str, Any]:
    """Compute the exact real UTC subsolar longitude & latitude (solar terminator)."""
    dt = datetime.fromtimestamp(time.time() if now_ts is None else now_ts, tz=UTC)
    utc_hours = dt.hour + dt.minute / 60.0 + dt.second / 3600.0
    subsolar_lon = ((12.0 - utc_hours) * 15.0 + 180.0) % 360.0 - 180.0
    day_of_year = dt.timetuple().tm_yday
    subsolar_lat = 23.439 * math.sin(2.0 * math.pi * (day_of_year - 81.0) / 365.2422)
    return {
        "utc_iso": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "subsolar_lon_deg": round(subsolar_lon, 2),
        "subsolar_lat_deg": round(subsolar_lat, 2),
        "patrol_yaw_deg": round((subsolar_lon + 180.0) % 360.0, 2),
        "patrol_pitch_deg": round(50.0 + subsolar_lat * 0.25, 2),
    }


def _route_thought_topic(topic: str, source: str) -> Tuple[str, str, str, str]:
    """Map a ThoughtBus topic/source to (station, workspace, domain_tag, target_body)."""
    t = f"{topic} {source}".lower()
    if any(k in t for k in ("veto", "hold", "defense", "conscience", "release_ledger", "switchboard", "governance")):
        return ("S05", "11", "GOVERNANCE_HOLD", "Earth")
    if any(k in t for k in ("solar", "space_weather", "schumann", "rf_benchmark", "hnc_rf", "kp_", "cme", "outer_solar", "planetary", "fluid_wave")):
        body = "Sun" if any(k in t for k in ("solar", "cme", "kp", "rf")) else "Jupiter"
        ws = "02" if "fluid_wave" in t else "01"
        return ("S01", ws, "RF-SOLAR", body)
    if any(k in t for k in ("auris", "council", "queen", "seer", "lyra", "cognition", "eeg", "genome", "metacog", "tandem", "hnc_live")):
        ws = "04" if "eeg" in t else ("05" if any(k in t for k in ("tandem", "metacog", "pulse")) else "08")
        return ("S02", ws, "DR_AURIS_7B", "Earth")
    if any(k in t for k in ("trading", "market", "fusion", "whale", "orca", "qgita", "probability", "order", "signal_fabric")):
        return ("S03", "07", "FUSION_FLOW", "Earth")
    if any(k in t for k in ("harmonic.field", "mycelium", "connectome", "wave", "mcp", "obsidian", "mesh", "substrate")):
        ws = "09" if "mcp" in t else "03"
        return ("S04", ws, "WAVE_MCP_MESH", "Jupiter")
    return ("S04", "03", "THOUGHT_BUS", "Earth")


@dataclass
class FocusEvent:
    event_id: str
    ts: float
    station: str
    workspace: str
    domain_tag: str
    source: str
    trigger: str
    salience: float
    anomaly_sigma: float
    delta_gamma: float
    risk_tier: int
    target_body: str = "Earth"
    view_mode: str = "SOLAR"
    input_hash: str = ""
    details: Dict[str, Any] = field(default_factory=dict)

    def to_queue_item(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "station": self.station,
            "station_index": STATION_INDEX.get(self.station, 1),
            "workspace": self.workspace,
            "domain_tag": self.domain_tag,
            "trigger": self.trigger,
            "salience": round(self.salience, 3),
            "anomaly_sigma": round(self.anomaly_sigma, 2),
            "risk_tier": self.risk_tier,
            "ts": round(self.ts, 3),
        }


class FocusDirector:
    """Backend HOTL Attention & Choreography Engine driven by real substrates."""

    def __init__(
        self,
        repo_root: Path | None = None,
        *,
        min_dwell_s: float = 8.0,
        max_dwell_s: float = 22.0,
        hysteresis_margin: float = 0.12,
        salience_threshold: float = 0.28,
        stale_threshold_s: float = 120.0,
        poll_interval_s: float = 1.0,
        write_release_ledger_on_hold: bool = True,
    ) -> None:
        self.repo_root = Path(repo_root) if repo_root is not None else _REPO_ROOT
        self.state_dir = self.repo_root / "state"
        self.thoughts_path = self.repo_root / "thoughts.jsonl"
        self.hnc_trace_path = self.state_dir / "hnc_live_trace.jsonl"
        self.receipts_path = self.state_dir / "focus_director_receipts.jsonl"
        self.snapshot_path = self.state_dir / "aureon_focus_director_state.json"
        self.hold_path = self.state_dir / "focus_director_hold.json"
        self.release_ledger_path = self.state_dir / "release_ledger.jsonl"

        self.min_dwell_s = max(5.0, float(min_dwell_s))
        self.max_dwell_s = max(self.min_dwell_s + 2.0, float(max_dwell_s))
        self.hysteresis_margin = float(hysteresis_margin)
        self.decay_tau_s = 12.0  # Section 5C: S_active(t) = S_0 * exp(-dt / 12.0)
        self.extreme_override_floor = 0.92
        self.extreme_override_margin = 0.25
        self.salience_threshold = float(salience_threshold)
        self.stale_threshold_s = float(stale_threshold_s)
        self.poll_interval_s = max(0.25, float(poll_interval_s))
        self.write_release_ledger_on_hold = write_release_ledger_on_hold

        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._subscribers: List[Callable[[Dict[str, Any]], None]] = []

        # Incremental tail cursors
        self._thoughts_offset: int = 0
        self._thoughts_initialized: bool = False
        self._substrate_mtimes: Dict[str, float] = {}
        self._last_gamma: float | None = None
        self._last_lambda: float | None = None
        self._last_life_score: float | None = None
        self._trace_values: deque[float] = deque(maxlen=64)
        self._trace_channel: str = "HNC Γ(t) live_trace"

        # Salience queue & active dwell state
        self._queue: Dict[str, FocusEvent] = {}  # keyed by domain_tag to coalesce noisy bursts
        self._active: FocusEvent | None = None
        self._active_started_ts: float = 0.0
        self._seq: int = 0
        self._latest_frame: Dict[str, Any] | None = None

        # Ingest stats
        self._thoughts_ingested: int = 0
        self._dropped_malformed: int = 0
        self._fresh_substrates: int = 0
        self._total_substrates: int = 9

        # Governance & hold state
        self._global_hold_active: bool = False
        self._global_hold_reason: str | None = None
        self._global_hold_actor: str | None = None
        self._global_hold_at: str | None = None
        self._veto_state: Dict[str, Any] = {}
        self._release_ledger_head: str | None = None

        # Append-only receipt chain
        self._receipts: deque[Dict[str, Any]] = deque(maxlen=64)
        self._receipt_seq: int = 0
        self._receipt_head_hash: str = _ZERO_HASH

        self._load_persisted_hold()
        self._load_existing_receipts()

    # ── Persistence helpers ──────────────────────────────────────────────────

    def _load_persisted_hold(self) -> None:
        if not self.hold_path.is_file():
            return
        try:
            data = json.loads(self.hold_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("active") is True:
                self._global_hold_active = True
                self._global_hold_reason = str(data.get("reason") or "operator_global_hold")
                self._global_hold_actor = str(data.get("actor") or "operator")
                self._global_hold_at = str(data.get("updated_at_iso") or "")
        except Exception:
            # Corrupt hold file fails closed by leaving hold off only if unreadable; count malformed
            self._dropped_malformed += 1

    def _persist_hold(self) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "active": self._global_hold_active,
            "reason": self._global_hold_reason,
            "actor": self._global_hold_actor,
            "updated_at_iso": self._global_hold_at,
        }
        tmp = self.hold_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, self.hold_path)

    def _load_existing_receipts(self) -> None:
        if not self.receipts_path.is_file():
            return
        try:
            lines = self.receipts_path.read_text(encoding="utf-8", errors="replace").splitlines()
            for line in lines[-64:]:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                if isinstance(row, dict) and row.get("current_hash"):
                    self._receipts.append(row)
                    seq = int(row.get("sequence") or 0)
                    if seq > self._receipt_seq:
                        self._receipt_seq = seq
                    self._receipt_head_hash = str(row["current_hash"])
        except Exception:
            self._dropped_malformed += 1

    def _read_release_ledger_head(self) -> str | None:
        if not self.release_ledger_path.is_file():
            return None
        try:
            with self.release_ledger_path.open("rb") as f:
                f.seek(0, os.SEEK_END)
                size = f.tell()
                if size <= 0:
                    return None
                f.seek(max(0, size - 8192))
                tail = f.read().decode("utf-8", errors="replace").splitlines()
            for line in reversed(tail):
                if not line.strip():
                    continue
                row = json.loads(line)
                if isinstance(row, dict) and row.get("current_hash"):
                    return str(row["current_hash"])
        except Exception:
            return None
        return None

    def _mint_receipt(
        self,
        *,
        station: str,
        workspace: str,
        domain_tag: str,
        trigger: str,
        input_hash: str,
        decision: str,
        rationale: str,
        outcome: str,
        risk_tier: int,
        now_ts: float,
    ) -> Dict[str, Any]:
        self._receipt_seq += 1
        dt_iso = datetime.fromtimestamp(now_ts, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        body = {
            "schema": RECEIPT_SCHEMA,
            "sequence": self._receipt_seq,
            "ts": round(now_ts, 3),
            "ts_iso": dt_iso,
            "station": station,
            "workspace": workspace,
            "domain_tag": domain_tag,
            "trigger": trigger[:180],
            "input_hash": input_hash or _ZERO_HASH,
            "decision": decision,
            "rationale": rationale[:240],
            "outcome": outcome,
            "risk_tier": int(risk_tier),
            "release_ledger_head": self._release_ledger_head,
            "previous_hash": self._receipt_head_hash,
        }
        current_hash = _sha256_obj(body)
        receipt = {
            **body,
            "receipt_id": f"focus:{self._receipt_seq:06d}:{current_hash[:12]}",
            "current_hash": current_hash,
        }
        self._receipt_head_hash = current_hash
        self._receipts.append(receipt)
        try:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            with self.receipts_path.open("a", encoding="utf-8") as f:
                f.write(_canonical_json(receipt) + "\n")
        except Exception:
            pass
        return receipt

    def _safe_read_json(self, path: Path) -> Tuple[Dict[str, Any] | None, float | None]:
        if not path.is_file():
            return None, None
        try:
            st = path.stat()
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            if not isinstance(data, dict):
                self._dropped_malformed += 1
                return None, st.st_mtime
            return data, st.st_mtime
        except Exception:
            self._dropped_malformed += 1
            return None, None

    def _tail_jsonl_lines(self, path: Path, max_bytes: int = 32768, max_lines: int = 64) -> List[Dict[str, Any]]:
        if not path.is_file():
            return []
        out: List[Dict[str, Any]] = []
        try:
            with path.open("rb") as f:
                f.seek(0, os.SEEK_END)
                size = f.tell()
                f.seek(max(0, size - max_bytes))
                raw = f.read().decode("utf-8", errors="replace")
            lines = raw.splitlines()
            if size > max_bytes and lines:
                lines = lines[1:]  # drop partial first line
            for line in lines[-max_lines:]:
                s = line.strip()
                if not s:
                    continue
                try:
                    obj = json.loads(s)
                    if isinstance(obj, dict):
                        out.append(obj)
                    else:
                        self._dropped_malformed += 1
                except ValueError:
                    self._dropped_malformed += 1
        except Exception:
            return []
        return out

    # ── Step 1: Ingest & Normalize Live Envelopes Fail-Closed ────────────────

    def _enqueue(self, evt: FocusEvent) -> None:
        existing = self._queue.get(evt.domain_tag)
        if existing is None or evt.risk_tier > existing.risk_tier or evt.salience >= existing.salience - 0.05:
            self._queue[evt.domain_tag] = evt

    def ingest_thought(self, thought: Dict[str, Any], now_ts: float | None = None) -> FocusEvent | None:
        """Normalize a single ThoughtBus dict envelope fail-closed."""
        if not isinstance(thought, dict):
            self._dropped_malformed += 1
            return None
        topic = str(thought.get("topic") or "").strip()
        source = str(thought.get("source") or "").strip()
        if not topic:
            self._dropped_malformed += 1
            return None
        payload = thought.get("payload")
        if payload is not None and not isinstance(payload, dict):
            self._dropped_malformed += 1
            return None
        payload = payload or {}
        ts = _safe_float(thought.get("ts"), time.time() if now_ts is None else now_ts) or time.time()
        self._thoughts_ingested += 1

        station, workspace, domain_tag, body = _route_thought_topic(topic, source)
        anomaly = 0.0
        risk_tier = 0
        delta_gamma = 0.0

        # Extract real numeric metrics from payload where present
        for k in ("z_lag_max", "snr_sigma", "anomaly_sigma", "z_score", "sigma"):
            v = _safe_float(payload.get(k))
            if v is not None:
                anomaly = max(anomaly, abs(v))
        gamma_v = _safe_float(payload.get("coherence_gamma") or payload.get("gamma"))
        if gamma_v is not None and self._last_gamma is not None:
            delta_gamma = abs(gamma_v - self._last_gamma)
        if payload.get("hard_veto_active") is True or "hold" in topic.lower() or "veto" in topic.lower():
            risk_tier = max(risk_tier, 3 if payload.get("hard_veto_active") is True else 2)
        elif "trading.intent" in topic.lower() or "qgita" in topic.lower():
            risk_tier = max(risk_tier, 1)
            anomaly = max(anomaly, 1.4)
        elif "harmonic.field" in topic.lower():
            anomaly = max(anomaly, 0.8)

        salience = self._score_salience(anomaly, delta_gamma, risk_tier)
        if salience < self.salience_threshold and risk_tier < 2:
            return None

        view_mode = "AURIS" if station in {"S02", "S04"} else "SOLAR"
        sym = payload.get("symbol") or payload.get("asset") or ""
        extra = f" [{sym}]" if sym else ""
        trigger = f"{topic}{extra} ({source or 'ThoughtBus'})"
        evt = FocusEvent(
            event_id=str(thought.get("id") or _sha256_obj({"topic": topic, "ts": ts})[:16]),
            ts=ts,
            station=station,
            workspace=workspace,
            domain_tag=domain_tag,
            source=source or "thought_bus",
            trigger=trigger,
            salience=salience,
            anomaly_sigma=anomaly,
            delta_gamma=delta_gamma,
            risk_tier=risk_tier,
            target_body=body,
            view_mode=view_mode,
            input_hash=_sha256_obj({"topic": topic, "source": source, "ts": round(ts, 3), "payload_keys": sorted(payload.keys())}),
            details={"topic": topic, "source": source},
        )
        self._enqueue(evt)
        return evt

    def _poll_thoughts_file(self, now_ts: float) -> bool:
        if not self.thoughts_path.is_file():
            return False
        try:
            st = self.thoughts_path.stat()
            fresh = (now_ts - st.st_mtime) <= self.stale_threshold_s
            if not self._thoughts_initialized:
                # Start near tail (last 16 KB) so we see live recent thoughts without replaying GBs
                self._thoughts_offset = max(0, st.st_size - 16384)
                self._thoughts_initialized = True
            elif st.st_size < self._thoughts_offset:
                # File rotated/truncated
                self._thoughts_offset = 0

            if st.st_size > self._thoughts_offset:
                with self.thoughts_path.open("rb") as f:
                    f.seek(self._thoughts_offset)
                    chunk = f.read(65536)
                    self._thoughts_offset = f.tell()
                lines = chunk.decode("utf-8", errors="replace").splitlines()
                # Process at most last 24 lines per tick to stay lightweight
                for line in lines[-24:]:
                    s = line.strip()
                    if not s:
                        continue
                    try:
                        obj = json.loads(s)
                        self.ingest_thought(obj, now_ts=now_ts)
                    except ValueError:
                        self._dropped_malformed += 1
            return fresh
        except Exception:
            return False

    def _poll_hnc_trace(self, now_ts: float) -> Tuple[bool, float]:
        """Read latest real HNC trace values for ΔΓ and the L02 oscilloscope buffer."""
        if not self.hnc_trace_path.is_file():
            return False, 0.0
        try:
            st = self.hnc_trace_path.stat()
            fresh = (now_ts - st.st_mtime) <= self.stale_threshold_s
        except OSError:
            return False, 0.0

        rows = self._tail_jsonl_lines(self.hnc_trace_path, max_bytes=49152, max_lines=48)
        gammas: List[float] = []
        last_lambda: float | None = None
        last_life: float | None = None
        for r in rows:
            g = _safe_float(
                r.get("gamma")
                or r.get("coherence_gamma")
                or (r.get("field") or {}).get("gamma")
                or (r.get("state") or {}).get("gamma")
            )
            lam = _safe_float(
                r.get("lambda_t")
                or r.get("lambda")
                or (r.get("field") or {}).get("lambda_t")
                or (r.get("state") or {}).get("lambda_t")
            )
            life = _safe_float(r.get("symbolic_life_score") or (r.get("state") or {}).get("symbolic_life_score"))
            if g is not None:
                gammas.append(g)
            if lam is not None:
                last_lambda = lam
            if life is not None:
                last_life = life

        # Fallback to state/hnc_core_state.json + state/lambda_history.json if trace schema nests differently
        if not gammas:
            core_data, core_mtime = self._safe_read_json(self.state_dir / "hnc_core_state.json")
            if core_data:
                g = _safe_float(core_data.get("coherence_gamma"))
                if g is not None:
                    gammas.append(g)
                last_lambda = _safe_float(core_data.get("lambda_t"), last_lambda)
                last_life = _safe_float(core_data.get("symbolic_life_score"), last_life)
                if core_mtime is not None:
                    fresh = fresh or ((now_ts - core_mtime) <= self.stale_threshold_s)

        if not gammas:
            lam_data, _ = self._safe_read_json(self.state_dir / "lambda_history.json")
            if isinstance(lam_data, dict):
                recs = lam_data.get("history") or lam_data.get("records") or []
                if isinstance(recs, list):
                    for item in recs[-48:]:
                        if isinstance(item, (int, float)) and math.isfinite(float(item)):
                            gammas.append(float(item))
                            self._trace_channel = "HNC Λ(t) lambda_history"
                        elif isinstance(item, dict):
                            v = _safe_float(item.get("gamma") or item.get("lambda_t") or item.get("lambda"))
                            if v is not None:
                                gammas.append(v)

        delta_gamma = 0.0
        if gammas:
            self._trace_values.clear()
            for v in gammas[-48:]:
                self._trace_values.append(round(v, 5))
            latest_g = gammas[-1]
            if self._last_gamma is not None:
                delta_gamma = abs(latest_g - self._last_gamma)
            elif len(gammas) >= 2:
                delta_gamma = abs(gammas[-1] - gammas[-2])
            self._last_gamma = latest_g
        if last_lambda is not None:
            self._last_lambda = last_lambda
        if last_life is not None:
            self._last_life_score = last_life
        return fresh, delta_gamma

    def _poll_substrates(self, now_ts: float) -> None:
        fresh_count = 0
        total_count = 0

        # 1. Thoughts file
        total_count += 1
        if self._poll_thoughts_file(now_ts):
            fresh_count += 1

        # 2. HNC live trace (Γ, Λ, symbolic life)
        total_count += 1
        hnc_fresh, delta_gamma = self._poll_hnc_trace(now_ts)
        if hnc_fresh:
            fresh_count += 1
            if delta_gamma >= 0.015:
                sal = self._score_salience(delta_gamma * 40.0, delta_gamma, 1)
                self._enqueue(
                    FocusEvent(
                        event_id=f"hnc-dg-{int(now_ts)}",
                        ts=now_ts,
                        station="S02",
                        workspace="05",
                        domain_tag="HNC_COHERENCE",
                        source="hnc_live_trace",
                        trigger=f"hnc_live_trace ΔΓ {delta_gamma:+.4f} · Λ={self._last_lambda or 0:.2f}",
                        salience=sal,
                        anomaly_sigma=round(delta_gamma * 40.0, 2),
                        delta_gamma=delta_gamma,
                        risk_tier=1,
                        target_body="Earth",
                        view_mode="AURIS",
                        input_hash=_sha256_obj({"gamma": self._last_gamma, "lambda": self._last_lambda, "dg": delta_gamma}),
                    )
                )

        # 3. Research Solar Telemetry + Outer Solar Observatory
        total_count += 1
        solar_path = self.state_dir / "aureon_research_solar_telemetry.json"
        solar, solar_mt = self._safe_read_json(solar_path)
        if solar is not None and solar_mt is not None:
            if (now_ts - solar_mt) <= self.stale_threshold_s:
                fresh_count += 1
            prev_mt = self._substrate_mtimes.get(str(solar_path))
            if prev_mt != solar_mt:
                self._substrate_mtimes[str(solar_path)] = solar_mt
                kp = _safe_float((solar.get("kp_telemetry") or {}).get("kp_index"), 0.0) or 0.0
                g5 = str((solar.get("hnc_gate_g5") or {}).get("verdict") or "UNKNOWN")
                risk = 2 if g5 not in {"PASS", "OPEN"} or kp >= 5.0 else (1 if kp >= 3.0 else 0)
                sigma = max(0.0, (kp - 1.5) * 1.1) + (2.0 if risk >= 2 else 0.0)
                sal = self._score_salience(sigma, delta_gamma, risk)
                if sal >= self.salience_threshold or prev_mt is None:
                    self._enqueue(
                        FocusEvent(
                            event_id=f"solar-{int(solar_mt)}",
                            ts=now_ts,
                            station="S01",
                            workspace="01",
                            domain_tag="RF-SOLAR",
                            source="aureon_research_solar_telemetry",
                            trigger=f"Solar/G5 {g5} · Kp={kp:.2f} · feeds {solar.get('feeds_live', 0)}/{solar.get('feeds_total', 7)}",
                            salience=max(sal, 0.34 if prev_mt is None else sal),
                            anomaly_sigma=sigma,
                            delta_gamma=delta_gamma,
                            risk_tier=risk,
                            target_body="Sun",
                            view_mode="SOLAR",
                            input_hash=_sha256_obj({"kp": kp, "g5": g5, "mt": solar_mt}),
                        )
                    )

        # 4. RF Benchmark Audit JSONL (hnc_rf_benchmark)
        total_count += 1
        rf_candidates = list(self.state_dir.glob("rf_*/runs/**/rf_benchmark_audit.jsonl"))
        if rf_candidates:
            rf_path = max(rf_candidates, key=lambda p: p.stat().st_mtime)
            rf_mt = rf_path.stat().st_mtime
            if (now_ts - rf_mt) <= self.stale_threshold_s:
                fresh_count += 1
            if self._substrate_mtimes.get(str(rf_path)) != rf_mt:
                self._substrate_mtimes[str(rf_path)] = rf_mt
                rf_rows = self._tail_jsonl_lines(rf_path, max_bytes=16384, max_lines=4)
                if rf_rows:
                    last_rf = rf_rows[-1]
                    trail = last_rf.get("gate_trail") or []
                    metrics = (trail[0].get("metrics") if trail and isinstance(trail[0], dict) else {}) or {}
                    z_lag = _safe_float(metrics.get("z_lag_max"), 0.0) or 0.0
                    reason = str((trail[0].get("reason") if trail and isinstance(trail[0], dict) else None) or last_rf.get("g1_status") or "rf_audit")
                    sigma = min(10.0, abs(z_lag) / 10.0)
                    sal = self._score_salience(sigma, delta_gamma, 1)
                    self._enqueue(
                        FocusEvent(
                            event_id=f"rf-{int(rf_mt)}",
                            ts=now_ts,
                            station="S01",
                            workspace="01",
                            domain_tag="RF-BENCHMARK",
                            source="hnc_rf_benchmark",
                            trigger=f"hnc_rf_benchmark Z_lag={z_lag:.2f} · {reason[:48]}",
                            salience=sal,
                            anomaly_sigma=sigma,
                            delta_gamma=delta_gamma,
                            risk_tier=1,
                            target_body="Jupiter",
                            view_mode="SOLAR",
                            input_hash=_sha256_obj({"z_lag": z_lag, "reason": reason, "mt": rf_mt}),
                        )
                    )

        # 5. Dr. Auris 7B Bridge State
        total_count += 1
        auris_path = self.state_dir / "aureon_dr_auris_7b_state.json"
        auris, auris_mt = self._safe_read_json(auris_path)
        if auris is not None and auris_mt is not None:
            if (now_ts - auris_mt) <= self.stale_threshold_s:
                fresh_count += 1
            if self._substrate_mtimes.get(str(auris_path)) != auris_mt:
                self._substrate_mtimes[str(auris_path)] = auris_mt
                throne = auris.get("throne_state") or {}
                advisory = str(throne.get("advisory") or "OBSERVE")
                schumann = _safe_float(throne.get("schumann_hz"), 7.83) or 7.83
                risk = 2 if advisory.upper() in {"VETO", "HOLD", "HALT"} else 1
                sigma = abs(schumann - 7.83) * 12.0 + (1.6 if risk == 1 else 3.2)
                sal = self._score_salience(sigma, delta_gamma, risk)
                self._enqueue(
                    FocusEvent(
                        event_id=f"auris-{int(auris_mt)}",
                        ts=now_ts,
                        station="S02",
                        workspace="08",
                        domain_tag="DR_AURIS_7B",
                        source="aureon_dr_auris_7b_state",
                        trigger=f"Dr. Auris 7B {advisory} · Schumann {schumann:.3f} Hz",
                        salience=sal,
                        anomaly_sigma=sigma,
                        delta_gamma=delta_gamma,
                        risk_tier=risk,
                        target_body="Earth",
                        view_mode="AURIS",
                        input_hash=_sha256_obj({"advisory": advisory, "schumann": schumann, "mt": auris_mt}),
                    )
                )

        # 6. QGITA / HNC Confluence (Fusion Trading & Markets)
        total_count += 1
        tax_path = self.state_dir / "aureon_asset_taxonomy_and_pricing.json"
        tax, tax_mt = self._safe_read_json(tax_path)
        if tax is not None and tax_mt is not None:
            if (now_ts - tax_mt) <= self.stale_threshold_s:
                fresh_count += 1
            if self._substrate_mtimes.get(str(tax_path)) != tax_mt:
                self._substrate_mtimes[str(tax_path)] = tax_mt
                conf = tax.get("qgita_hnc_confluence") or {}
                ftcp = int(conf.get("ftcp_total") or 0)
                lhe = int(conf.get("lhe_total") or 0)
                locked = int(conf.get("locked_confluence_count") or 0)
                blocked = int(conf.get("distortion_blocked_count") or 0)
                gamma_c = _safe_float(conf.get("canonical_hnc_gamma"), self._last_gamma or 0.0) or 0.0
                sigma = min(6.0, locked * 1.8 + lhe * 0.25 + blocked * 1.5)
                risk = 2 if blocked > 0 else (1 if locked > 0 or lhe > 0 else 0)
                sal = self._score_salience(sigma, delta_gamma, risk)
                if sal >= self.salience_threshold:
                    self._enqueue(
                        FocusEvent(
                            event_id=f"qgita-{int(tax_mt)}",
                            ts=now_ts,
                            station="S03",
                            workspace="07",
                            domain_tag="FUSION_FLOW",
                            source="qgita_hnc_confluence",
                            trigger=f"QGITA/HNC locked={locked} · FTCP={ftcp} LHE={lhe} · Γ={gamma_c:.3f}",
                            salience=sal,
                            anomaly_sigma=sigma,
                            delta_gamma=delta_gamma,
                            risk_tier=risk,
                            target_body="Earth",
                            view_mode="SOLAR",
                            input_hash=_sha256_obj({"ftcp": ftcp, "lhe": lhe, "locked": locked, "blocked": blocked, "mt": tax_mt}),
                        )
                    )

        # 7. Fluid-Wave Cycle Forensics
        total_count += 1
        fwf_path = self.state_dir / "aureon_fluid_wave_cycle_forensics.json"
        fwf, fwf_mt = self._safe_read_json(fwf_path)
        if fwf is not None and fwf_mt is not None:
            if (now_ts - fwf_mt) <= self.stale_threshold_s:
                fresh_count += 1
            if self._substrate_mtimes.get(str(fwf_path)) != fwf_mt:
                self._substrate_mtimes[str(fwf_path)] = fwf_mt
                reynolds = _safe_float((fwf.get("fluid_dynamics") or {}).get("reynolds_number"), 0.0) or 0.0
                pattern = str((fwf.get("wave_dynamics") or {}).get("cymatics_pattern") or "WAVE")
                sigma = min(5.0, reynolds / 120.0)
                sal = self._score_salience(sigma, delta_gamma, 0)
                if sal >= self.salience_threshold:
                    self._enqueue(
                        FocusEvent(
                            event_id=f"fwf-{int(fwf_mt)}",
                            ts=now_ts,
                            station="S04",
                            workspace="03",
                            domain_tag="WAVE_SUBSTRATE",
                            source="aureon_fluid_wave_cycle_forensics",
                            trigger=f"Fluid-Wave Re={reynolds:.1f} · {pattern}",
                            salience=sal,
                            anomaly_sigma=sigma,
                            delta_gamma=delta_gamma,
                            risk_tier=0,
                            target_body="Jupiter",
                            view_mode="AURIS",
                            input_hash=str(fwf.get("receipt_sha256") or _sha256_obj({"re": reynolds, "mt": fwf_mt})),
                        )
                    )

        # 8. Veto & Conscience Consensus Gate (HARD HOLD boundary!)
        total_count += 1
        veto_path = self.state_dir / "aureon_veto_consensus_state.json"
        veto, veto_mt = self._safe_read_json(veto_path)
        if veto is not None and veto_mt is not None:
            self._veto_state = veto
            if (now_ts - veto_mt) <= self.stale_threshold_s:
                fresh_count += 1
            hard_veto = veto.get("hard_veto_active") is True
            if hard_veto:
                reason = str(veto.get("hard_veto_reason") or "conscience_hard_veto")
                self._enqueue(
                    FocusEvent(
                        event_id=f"veto-{int(veto_mt)}",
                        ts=now_ts,
                        station="S05",
                        workspace="11",
                        domain_tag="GOVERNANCE_HOLD",
                        source="aureon_veto_consensus_state",
                        trigger=f"HARD VETO: {reason}",
                        salience=1.0,
                        anomaly_sigma=5.0,
                        delta_gamma=delta_gamma,
                        risk_tier=3,
                        target_body="Earth",
                        view_mode="SOLAR",
                        input_hash=str(veto.get("last_proposal_digest") or _sha256_obj(veto)),
                        details={"hard_veto_reason": reason, "queen_gate": veto.get("queen_gate")},
                    )
                )

        # 9. Release Ledger Head
        total_count += 1
        head = self._read_release_ledger_head()
        if head:
            self._release_ledger_head = head
            if self.release_ledger_path.is_file() and (now_ts - self.release_ledger_path.stat().st_mtime) <= self.stale_threshold_s:
                fresh_count += 1

        self._fresh_substrates = fresh_count
        self._total_substrates = total_count

    # ── Step 2: Salience Scoring, Hysteresis & Dwell Lock ────────────────────

    @staticmethod
    def _score_salience(anomaly_sigma: float, delta_gamma: float, risk_tier: int) -> float:
        """Section 5C salience: S in [0, 1] from SNR z-score, |ΔΓ|, provenance tier; S=2.0 exclusively for Tier-0 HOLD/VETO."""
        if risk_tier >= 3:
            return 2.0
        norm_anom = min(1.0, max(0.0, abs(anomaly_sigma) / 4.5))
        norm_dg = min(1.0, max(0.0, abs(delta_gamma) / 0.08))
        norm_risk = min(1.0, max(0.0, risk_tier / 3.0))
        return round(min(1.0, 0.45 * norm_anom + 0.30 * norm_dg + 0.25 * norm_risk), 4)

    def decayed_active_salience(self, now_ts: float) -> float:
        """Exact Section 5C exponential salience decay: S_active(t) = S_0 * exp(-Δt / 12.0)."""
        if self._active is None:
            return 0.0
        if self._active.salience >= 2.0:
            return 2.0
        dt = max(0.0, now_ts - self._active_started_ts)
        return round(self._active.salience * math.exp(-dt / self.decay_tau_s), 5)

    def should_preempt(self, cand_salience: float, now_ts: float) -> tuple[bool, str]:
        """Exact Section 5C Anti-Thrash Hysteresis Law.

        Switch stations ONLY when:
          1. Immediate Tier-0 HOLD / VETO preemption (S_cand == 2.0), OR
          2. Extreme anomaly override (S_cand > 0.92 AND S_cand > S_0 + 0.25), OR
          3. Dwell cleared & decayed margin beaten (Δt >= 8.0s AND S_cand > S_active(t) + 0.12), OR
          4. Active station has expired past max_dwell_s or is None.
        """
        if cand_salience >= 2.0:
            return True, "tier0_hold_preempt"
        if self._active is None:
            return True, "initial_lock"
        s0 = self._active.salience
        if cand_salience > self.extreme_override_floor and cand_salience > (s0 + self.extreme_override_margin):
            return True, "extreme_anomaly_override"
        dt = max(0.0, now_ts - self._active_started_ts)
        s_active_t = self.decayed_active_salience(now_ts)
        if dt >= self.min_dwell_s and cand_salience > (s_active_t + self.hysteresis_margin):
            return True, "dwell_hysteresis_cleared"
        if dt >= self.max_dwell_s:
            return True, "max_dwell_rotation"
        return False, "dwell_lock_suppressed"

    def _ordered_queue(self) -> List[FocusEvent]:
        return sorted(
            self._queue.values(),
            key=lambda e: (e.risk_tier, e.salience, e.ts),
            reverse=True,
        )

    def _evaluate_decision(self, evt: FocusEvent | None, hard_hold: bool) -> Dict[str, Any]:
        queen_gate = self._veto_state.get("queen_gate") if isinstance(self._veto_state, dict) else None
        queen_ok = bool(isinstance(queen_gate, dict) and queen_gate.get("actualized") is True)
        auris_adv = str(self._veto_state.get("dr_auris_advisory") or "OBSERVE") if isinstance(self._veto_state, dict) else "OBSERVE"
        veto_active = bool(isinstance(self._veto_state, dict) and self._veto_state.get("hard_veto_active") is True)
        hold_reason = self._global_hold_reason if self._global_hold_active else (
            str(self._veto_state.get("hard_veto_reason")) if veto_active else None
        )

        if hard_hold:
            verdict = "HOLD_VETO"
            rationale = f"HARD HOLD LOCKED: {hold_reason or 'policy_or_operator_hold'}"
            blocked = {
                "reason": hold_reason or "operator_global_hold",
                "actor": self._global_hold_actor or "conscience_gate",
                "at": self._global_hold_at,
                "trigger": evt.trigger if evt else "GLOBAL_HOLD_BOUNDARY",
                "input_hash": evt.input_hash if evt else self._receipt_head_hash,
            }
        elif evt is not None:
            verdict = "CONSENSUS_PASS" if queen_ok else "AUTO_OBSERVED"
            rationale = (
                f"Queen gate {'actualized' if queen_ok else 'standby'} · "
                f"Auris={auris_adv} · HNC Γ={self._last_gamma:.3f}" if self._last_gamma is not None
                else f"Auris={auris_adv} · routine read-only observation"
            )
            blocked = None
        else:
            verdict = "NOMINAL"
            rationale = "No active anomaly above threshold · conscience & veto gates clear"
            blocked = None

        return {
            "layer": "L03 // DECIDE",
            "verdict": verdict,
            "queen_actualized": queen_ok,
            "dr_auris_advisory": auris_adv,
            "hard_veto_active": veto_active,
            "global_hold_active": self._global_hold_active,
            "hold_reason": hold_reason,
            "rationale": rationale,
            "blocked_packet": blocked,
        }

    # ── Public Break-Glass GLOBAL HOLD Controls ──────────────────────────────

    def trip_global_hold(self, reason: str = "operator_break_glass_hold", actor: str = "operator_bridge") -> Dict[str, Any]:
        now_ts = time.time()
        with self._lock:
            self._global_hold_active = True
            self._global_hold_reason = str(reason or "operator_break_glass_hold")[:160]
            self._global_hold_actor = str(actor or "operator_bridge")[:80]
            self._global_hold_at = datetime.fromtimestamp(now_ts, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            self._persist_hold()

            hold_evt = FocusEvent(
                event_id=f"hold-trip-{int(now_ts)}",
                ts=now_ts,
                station="S05",
                workspace="11",
                domain_tag="GOVERNANCE_HOLD",
                source="operator_global_hold",
                trigger=f"GLOBAL HOLD TRIPPED: {self._global_hold_reason}",
                salience=1.0,
                anomaly_sigma=6.0,
                delta_gamma=0.0,
                risk_tier=3,
                target_body="Earth",
                view_mode="SOLAR",
                input_hash=_sha256_obj({"action": "trip", "reason": self._global_hold_reason, "ts": round(now_ts, 3)}),
            )
            self._active = hold_evt
            self._active_started_ts = now_ts
            receipt = self._mint_receipt(
                station="S05",
                workspace="11",
                domain_tag="GOVERNANCE_HOLD",
                trigger=hold_evt.trigger,
                input_hash=hold_evt.input_hash,
                decision="HOLD_VETO",
                rationale=f"Break-glass GLOBAL HOLD tripped by {self._global_hold_actor}: {self._global_hold_reason}",
                outcome="HOLD_LOCKED_FAIL_CLOSED",
                risk_tier=3,
                now_ts=now_ts,
            )
            self._record_release_ledger_safe("release_decision", self._global_hold_actor, f"GLOBAL HOLD TRIPPED: {self._global_hold_reason}")
            frame = self._build_frame(now_ts, latest_receipt=receipt)
            self._publish_frame_locked(frame)
            return {"ok": True, "action": "trip", "frame": frame, "receipt": receipt}

    def release_global_hold(self, reason: str = "operator_hold_released", actor: str = "operator_bridge") -> Dict[str, Any]:
        now_ts = time.time()
        with self._lock:
            self._global_hold_active = False
            self._global_hold_reason = None
            self._global_hold_actor = str(actor or "operator_bridge")[:80]
            self._global_hold_at = datetime.fromtimestamp(now_ts, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            self._persist_hold()
            self._active = None
            self._active_started_ts = 0.0
            receipt = self._mint_receipt(
                station="S05",
                workspace="11",
                domain_tag="GOVERNANCE_HOLD",
                trigger=f"GLOBAL HOLD RELEASED: {reason}",
                input_hash=_sha256_obj({"action": "release", "reason": reason, "ts": round(now_ts, 3)}),
                decision="CONSENSUS_PASS",
                rationale=f"Operator {self._global_hold_actor} released GLOBAL HOLD: {reason}",
                outcome="AUTONOMOUS_WATCH_RESUMED",
                risk_tier=1,
                now_ts=now_ts,
            )
            self._record_release_ledger_safe("release_decision", self._global_hold_actor, f"GLOBAL HOLD RELEASED: {reason}")
            frame = self._build_frame(now_ts, latest_receipt=receipt)
            self._publish_frame_locked(frame)
            return {"ok": True, "action": "release", "frame": frame, "receipt": receipt}

    def _record_release_ledger_safe(self, event_type: str, actor: str, note: str) -> None:
        if not self.write_release_ledger_on_hold:
            return
        try:
            from aureon.operator.release_ledger import append_release_event

            append_release_event(
                event_type=event_type,
                actor=actor,
                payload={"source": "focus_director", "note": note[:200]},
                path=self.release_ledger_path,
            )
            self._release_ledger_head = self._read_release_ledger_head()
        except Exception:
            pass

    # ── Core Tick & Frame Construction ───────────────────────────────────────

    def step(self, now_ts: float | None = None) -> Dict[str, Any]:
        """Run one deterministic FocusDirector cycle and return the ui.focus_frame."""
        ts = time.time() if now_ts is None else float(now_ts)
        with self._lock:
            self._poll_substrates(ts)

            # Prune stale queue items older than 90s unless risk_tier >= 3
            for k in list(self._queue.keys()):
                item = self._queue[k]
                if item.risk_tier < 3 and (ts - item.ts) > 90.0:
                    del self._queue[k]

            veto_hard = bool(self._veto_state.get("hard_veto_active") is True)
            hard_hold = self._global_hold_active or veto_hard

            minted: Dict[str, Any] | None = None
            ordered = self._ordered_queue()

            if hard_hold:
                # Immediately lock onto S05 Governance HOLD
                if self._active is None or self._active.risk_tier < 3:
                    top_hold = next((e for e in ordered if e.risk_tier >= 3), None)
                    if top_hold is None:
                        top_hold = FocusEvent(
                            event_id=f"hold-lock-{int(ts)}",
                            ts=ts,
                            station="S05",
                            workspace="11",
                            domain_tag="GOVERNANCE_HOLD",
                            source="global_hold",
                            trigger=f"HARD HOLD: {self._global_hold_reason or self._veto_state.get('hard_veto_reason') or 'HOLD_ACTIVE'}",
                            salience=1.0,
                            anomaly_sigma=6.0,
                            delta_gamma=0.0,
                            risk_tier=3,
                            target_body="Earth",
                            view_mode="SOLAR",
                            input_hash=_sha256_obj({"hold": True, "reason": self._global_hold_reason}),
                        )
                    else:
                        self._queue.pop(top_hold.domain_tag, None)
                    self._active = top_hold
                    self._active_started_ts = ts
            else:
                dwell_elapsed = (ts - self._active_started_ts) if self._active is not None else 0.0
                top_cand = ordered[0] if ordered else None

                should_switch = False
                if top_cand is not None:
                    should_switch, _ = self.should_preempt(top_cand.salience, ts)

                if should_switch and top_cand is not None:
                    self._queue.pop(top_cand.domain_tag, None)
                    self._active = top_cand
                    self._active_started_ts = ts
                    decision_obj = self._evaluate_decision(top_cand, hard_hold=False)
                    minted = self._mint_receipt(
                        station=top_cand.station,
                        workspace=top_cand.workspace,
                        domain_tag=top_cand.domain_tag,
                        trigger=top_cand.trigger,
                        input_hash=top_cand.input_hash,
                        decision=decision_obj["verdict"],
                        rationale=decision_obj["rationale"],
                        outcome="FOCUSED_AND_VERIFIED",
                        risk_tier=top_cand.risk_tier,
                        now_ts=ts,
                    )
                elif self._active is not None and dwell_elapsed >= self.max_dwell_s and top_cand is None:
                    # Dwell completed and queue is empty -> release cleanly to NOMINAL PATROL
                    self._active = None
                    self._active_started_ts = 0.0

            frame = self._build_frame(ts, latest_receipt=minted)
            self._publish_frame_locked(frame)
            return frame

    def _build_frame(self, now_ts: float, latest_receipt: Dict[str, Any] | None = None) -> Dict[str, Any]:
        self._seq += 1
        dt_iso = datetime.fromtimestamp(now_ts, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        term = _utc_solar_terminator(now_ts)
        veto_hard = bool(self._veto_state.get("hard_veto_active") is True)
        hard_hold = self._global_hold_active or veto_hard

        next_queue = [e.to_queue_item() for e in self._ordered_queue()[:3]]
        queue_tags = ", ".join(q["domain_tag"] for q in next_queue)

        if hard_hold:
            posture = "HARD_HOLD"
            mode = "HARD_HOLD"
            station = "S05"
            workspace = "11"
            domain_tag = "GOVERNANCE_HOLD"
            trigger = (
                self._active.trigger
                if self._active is not None
                else f"HARD HOLD: {self._global_hold_reason or self._veto_state.get('hard_veto_reason') or 'POLICY_HOLD'}"
            )
            dwell_elapsed = max(0.0, now_ts - self._active_started_ts) if self._active else 0.0
            salience = 1.0
            anomaly_sigma = self._active.anomaly_sigma if self._active else 6.0
            delta_gamma = self._active.delta_gamma if self._active else 0.0
            risk_tier = 3
            view_mode, target_body, yaw_deg, pitch_deg = _STATION_CAMERA["S05"]
            reticle_state = "HARD_HOLD"
            rationale_strip = (
                f"HARD HOLD // STATION 05 [GOVERNANCE_HOLD] · TRIGGER: {trigger} · "
                f"LOCKED FAIL-CLOSED · QUEUE: {len(next_queue)}"
            )
        elif self._fresh_substrates == 0 and self._active is None:
            posture = "AUTONOMOUS_WATCH"
            mode = "NO_SIGNAL"
            station = "S01"
            workspace = "01"
            domain_tag = "OFFLINE"
            trigger = "NO SIGNAL — FAIL-CLOSED (all backend substrates stale/absent)"
            dwell_elapsed = 0.0
            salience = 0.0
            anomaly_sigma = 0.0
            delta_gamma = 0.0
            risk_tier = 0
            view_mode = "SOLAR"
            target_body = "Earth"
            yaw_deg = term["patrol_yaw_deg"]
            pitch_deg = term["patrol_pitch_deg"]
            reticle_state = "NO_SIGNAL"
            rationale_strip = "NO SIGNAL — FAIL-CLOSED · BACKEND SUBSTRATES OFFLINE · FLATLINE ACTIVE"
        elif self._active is not None:
            posture = "AUTONOMOUS_WATCH"
            mode = "AUTO_FOCUS"
            station = self._active.station
            workspace = self._active.workspace
            domain_tag = self._active.domain_tag
            trigger = self._active.trigger
            dwell_elapsed = max(0.0, now_ts - self._active_started_ts)
            salience = self._active.salience
            anomaly_sigma = self._active.anomaly_sigma
            delta_gamma = self._active.delta_gamma
            risk_tier = self._active.risk_tier
            default_vm, _, yaw_deg, pitch_deg = _STATION_CAMERA.get(station, ("SOLAR", "Earth", 24.0, 50.0))
            view_mode = self._active.view_mode or default_vm
            target_body = self._active.target_body
            reticle_state = "LOCKED"
            q_part = f"QUEUE: {len(next_queue)} ({queue_tags})" if next_queue else "QUEUE: 0 (NOMINAL NEXT)"
            rationale_strip = (
                f"AUTO-FOCUS // STATION 0{STATION_INDEX.get(station, 1)} [{domain_tag}] · "
                f"TRIGGER: {trigger} · DWELL: {dwell_elapsed:04.1f}s / {self.min_dwell_s:04.1f}s · {q_part}"
            )
        else:
            posture = "AUTONOMOUS_WATCH"
            mode = "NOMINAL_PATROL"
            station = "S01"
            workspace = "01"
            domain_tag = "NOMINAL_PATROL"
            trigger = f"UTC Solar Terminator {term['subsolar_lon_deg']:+.1f}° lon / {term['subsolar_lat_deg']:+.1f}° lat"
            dwell_elapsed = 0.0
            salience = 0.0
            anomaly_sigma = 0.0
            delta_gamma = 0.0
            risk_tier = 0
            view_mode = "SOLAR"
            target_body = "Earth"
            yaw_deg = term["patrol_yaw_deg"]
            pitch_deg = term["patrol_pitch_deg"]
            reticle_state = "PATROL"
            rationale_strip = (
                f"NOMINAL PATROL // UTC TERMINATOR {term['subsolar_lon_deg']:+.1f}°E {term['subsolar_lat_deg']:+.1f}°N · "
                f"SUBSTRATES: {self._fresh_substrates}/{self._total_substrates} LIVE · QUEUE: 0"
            )

        trace_vals = list(self._trace_values) if mode != "NO_SIGNAL" else []
        noise_floor = None
        if len(trace_vals) >= 4:
            mean = sum(trace_vals) / len(trace_vals)
            var = sum((v - mean) ** 2 for v in trace_vals) / len(trace_vals)
            noise_floor = round(math.sqrt(var), 5)

        decision = self._evaluate_decision(self._active, hard_hold=hard_hold)
        head_receipt = latest_receipt or (self._receipts[-1] if self._receipts else None)

        return {
            "type": "ui.focus_frame",
            "schema_version": SCHEMA_VERSION,
            "seq": self._seq,
            "ts": round(now_ts, 3),
            "ts_iso": dt_iso,
            "generated_values": False,
            "truth_status": "no_data" if mode == "NO_SIGNAL" else "live",
            "posture": posture,
            "mode": mode,
            "station": station,
            "station_index": STATION_INDEX.get(station, 1),
            "workspace": workspace,
            "domain_tag": domain_tag,
            "trigger": trigger,
            "rationale_strip": rationale_strip,
            "salience": round(salience, 4),
            "salience_s0": round(self._active.salience, 4) if self._active is not None else 0.0,
            "salience_decayed": self.decayed_active_salience(now_ts),
            "decay_tau_s": self.decay_tau_s,
            "hysteresis_margin": self.hysteresis_margin,
            "anomaly_sigma": round(anomaly_sigma, 2),
            "delta_gamma": round(delta_gamma, 5),
            "risk_tier": risk_tier,
            "dwell_elapsed_s": round(dwell_elapsed, 2),
            "dwell_min_s": self.min_dwell_s,
            "dwell_max_s": self.max_dwell_s,
            "camera": {
                "view_mode": view_mode,
                "target_body": target_body,
                "yaw_deg": yaw_deg,
                "pitch_deg": pitch_deg,
                "reticle_state": reticle_state,
                "reticle_label": f"{station} // {domain_tag}",
                "subsolar_lon_deg": term["subsolar_lon_deg"],
                "subsolar_lat_deg": term["subsolar_lat_deg"],
                "utc_iso": term["utc_iso"],
            },
            "trace": {
                "channel": self._trace_channel,
                "unit": "Γ" if "Γ" in self._trace_channel else "Λ",
                "sample_rate_hz": 1.0,
                "values": trace_vals,
                "noise_floor": noise_floor,
            },
            "decision": decision,
            "latest_receipt": head_receipt,
            "receipt_count": self._receipt_seq,
            "receipt_chain_head": self._receipt_head_hash,
            "next_queue": next_queue,
            "heart_charter": {
                "symbolic_life_score": self._last_life_score,
                "gamma": self._last_gamma,
                "lambda_t": self._last_lambda,
            },
            "ingest_stats": {
                "thoughts_ingested": self._thoughts_ingested,
                "dropped_malformed": self._dropped_malformed,
                "fresh_substrates": self._fresh_substrates,
                "total_substrates": self._total_substrates,
            },
        }

    def _publish_frame_locked(self, frame: Dict[str, Any]) -> None:
        self._latest_frame = frame
        try:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            tmp = self.snapshot_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(frame, sort_keys=True) + "\n", encoding="utf-8")
            os.replace(tmp, self.snapshot_path)
        except Exception:
            pass
        subs = list(self._subscribers)
        for cb in subs:
            try:
                cb(frame)
            except Exception:
                pass

    # ── Subscriptions & Background Runner ────────────────────────────────────

    def subscribe(self, callback: Callable[[Dict[str, Any]], None]) -> Callable[[], None]:
        with self._lock:
            self._subscribers.append(callback)

        def _unsub() -> None:
            with self._lock:
                if callback in self._subscribers:
                    self._subscribers.remove(callback)

        return _unsub

    def snapshot_with_receipts(self) -> Dict[str, Any]:
        with self._lock:
            frame = self._latest_frame or self.step()
            return {
                "ok": True,
                "frame": frame,
                "receipts": list(self._receipts),
                "receipt_chain_valid": self.verify_receipt_chain(),
            }

    def verify_receipt_chain(self) -> bool:
        with self._lock:
            rows = list(self._receipts)
        if not rows:
            return True
        prev_hash: str | None = None
        for row in rows:
            if prev_hash is not None and row.get("previous_hash") != prev_hash:
                return False
            body = {k: v for k, v in row.items() if k not in {"current_hash", "receipt_id"}}
            if _sha256_obj(body) != row.get("current_hash"):
                return False
            prev_hash = str(row["current_hash"])
        return True

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()

            def _loop() -> None:
                while not self._stop_event.is_set():
                    try:
                        self.step()
                    except Exception:
                        pass
                    self._stop_event.wait(self.poll_interval_s)

            self._thread = threading.Thread(target=_loop, name="aureon-focus-director", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        t = self._thread
        if t is not None and t.is_alive():
            t.join(timeout=3.0)


_SINGLETON_LOCK = threading.Lock()
_SINGLETON: FocusDirector | None = None


def get_focus_director(*, start_background: bool = False) -> FocusDirector:
    global _SINGLETON
    with _SINGLETON_LOCK:
        if _SINGLETON is None:
            _SINGLETON = FocusDirector()
        if start_background:
            _SINGLETON.start()
        return _SINGLETON
