from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import threading
import time
from collections import deque
from dataclasses import asdict, dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class ERPWaveformEvent:
    erp_code: str
    amplitude_uv_eq: float
    trigger_organ: str
    reason: str


@dataclass(frozen=True)
class SiliconEEGFrame:
    timestamp_utc: float
    tick_index: int
    cognitive_state: str
    delta_autonomic: float
    theta_deliberation: float
    alpha_inhibition: float
    beta_motor_hold: float
    gamma_binding: float
    theta_gamma_pac: float
    kuramoto_coherence_r: float
    surge_window_rho: float
    climatological_bss: float
    synaptic_plasticity_l2: float
    governance_hold_locked: bool
    erp_events: list[dict[str, Any]]
    prev_record_sha256: str
    record_sha256: str


class SiliconEEGEmitter:
    """
    Deterministic Silicon Electrophysiology organ for Aureon-OS.
    Subscribes to ThoughtBus organ packets and emits 5 continuous rhythm bands
    + 4 phasic decision ERPs onto `organism.eeg.frame` and `organism.eeg.erp`.
    """

    ORGAN_NAME = "silicon_eeg_emitter"

    def __init__(
        self,
        thought_bus: Any | None = None,
        governance_hold: bool | None = None,
        log_path: Path | None = None,
    ) -> None:
        self.thought_bus = thought_bus
        if governance_hold is None:
            self.governance_hold = os.environ.get("AUREON_DISABLE_REAL_ORDERS", "1") == "1"
        else:
            self.governance_hold = governance_hold

        self.log_path = log_path
        self.tick_index = 0
        self.prev_hash = "GENESIS"
        self._lock = threading.Lock()
        self.latest_frame: dict[str, Any] = {}
        self._sse_subscribers: list[Callable[[dict[str, Any]], None]] = []

        self.flux_history: deque[float] = deque(maxlen=60)
        self.surprise_history: deque[float] = deque(maxlen=60)
        self.intent_product_history: deque[float] = deque(maxlen=10)
        self.reject_window: deque[float] = deque(maxlen=50)

        if self.thought_bus is not None and hasattr(self.thought_bus, "subscribe"):
            self.thought_bus.subscribe("scanner.thermo.fluid", self.on_thermo_fluid_packet)

    def add_subscriber(self, callback: Callable[[dict[str, Any]], None]) -> Callable[[], None]:
        with self._lock:
            self._sse_subscribers.append(callback)

        def _unsubscribe() -> None:
            with self._lock:
                if callback in self._sse_subscribers:
                    self._sse_subscribers.remove(callback)

        return _unsubscribe

    def _publish_bus(self, topic: str, payload: dict[str, Any]) -> None:
        if self.thought_bus is None:
            return
        if hasattr(self.thought_bus, "publish"):
            self.thought_bus.publish(topic, payload)
        elif hasattr(self.thought_bus, "emit"):
            self.thought_bus.emit(topic, payload)

    def on_thermo_fluid_packet(self, pkt: dict[str, Any]) -> SiliconEEGFrame:
        """Adapter converting live ThoughtBus thermo-fluid / nexus telemetry into an EEG frame."""
        micro_p = tuple(pkt.get("micro_20s_probs", (0.34, 0.33, 0.33)))
        macro_p = tuple(pkt.get("macro_4h_probs", (0.33, 0.34, 0.33)))
        phases = [float(x) for x in pkt.get("organ_phases_rad", [0.0, 0.4, -0.3, 0.2])]
        return self.emit_frame(
            timestamp_utc=float(pkt.get("timestamp_utc", time.time())),
            macro_stress_s=float(pkt.get("macro_stress_s", pkt.get("stress_scalar", 0.0))),
            diffusivity_mult=float(pkt.get("diffusivity_mult", 1.0)),
            micro_20s_probs=(float(micro_p[0]), float(micro_p[1]), float(micro_p[2])),
            macro_4h_probs=(float(macro_p[0]), float(macro_p[1]), float(macro_p[2])),
            tkb_recall_load=float(pkt.get("tkb_recall_load", 0.25)),
            energy_flux_div=float(pkt.get("energy_flux_div", 0.0)),
            synthetic_pressure_pi=float(pkt.get("synthetic_pressure_pi", 0.0)),
            filter_rejected=bool(pkt.get("filter_rejected", pkt.get("phantom_veto", False))),
            l1_zeroed_fraction=float(pkt.get("l1_zeroed_fraction", 0.0)),
            surge_window_rho=float(pkt.get("surge_window_rho", 0.72)),
            organ_phases_rad=phases,
            fee_hurdle_p_star=float(pkt.get("fee_hurdle_p_star", 0.5889)),
            climatological_bss=float(pkt.get("bss_m3_full_thermo_solar", pkt.get("climatological_bss", 0.0))),
            matured_brier_loss=pkt.get("matured_brier_loss"),
            climatological_brier_ref=float(pkt.get("climatological_brier_ref", 0.56)),
            spgd_weight_delta_l2=float(pkt.get("spgd_weight_delta_l2", 0.0)),
            conscience_veto_reason=pkt.get("conscience_veto_reason"),
            mean_genome_methylation=pkt.get("mean_genome_methylation"),
            p53_checkpoint_passed=bool(pkt.get("p53_checkpoint_passed", True)),
        )

    @staticmethod
    def _shannon_norm_3(probs: tuple[float, float, float]) -> float:
        eps = 1e-12
        h = -sum(p * math.log(max(p, eps)) for p in probs)
        return min(1.0, max(0.0, h / math.log(3.0)))

    @staticmethod
    def _kuramoto_r(organ_phases_rad: list[float]) -> float:
        if not organ_phases_rad:
            return 0.0
        c = sum(math.cos(a) for a in organ_phases_rad) / len(organ_phases_rad)
        s = sum(math.sin(a) for a in organ_phases_rad) / len(organ_phases_rad)
        return min(1.0, math.hypot(c, s))

    @staticmethod
    def _resolve_cognitive_state(
        *,
        conscience_veto: bool,
        hollow_divergence: bool,
        gamma: float,
        beta: float,
        theta: float,
        alpha: float,
    ) -> str:
        if conscience_veto or hollow_divergence:
            return "CONSCIENCE_INHIBITORY_VETO_HOLD"
        if gamma >= 0.65 and beta < 0.45:
            return "SURGE_COHERENT_PRE_MOTOR_ERD"
        if gamma >= 0.60:
            return "KURAMOTO_GLOBAL_WORKSPACE_BINDING"
        if alpha >= 0.35:
            return "GABAERGIC_INHIBITORY_SHIELDING"
        if theta >= 0.45:
            return "HIPPOCAMPAL_TKB_EPISODIC_SEARCH"
        return "QUIET_HOMEOSTATIC_POSTURAL_HOLD"

    def emit_frame(
        self,
        *,
        timestamp_utc: float | None = None,
        macro_stress_s: float,
        diffusivity_mult: float,
        micro_20s_probs: tuple[float, float, float],
        macro_4h_probs: tuple[float, float, float],
        tkb_recall_load: float,
        energy_flux_div: float,
        synthetic_pressure_pi: float,
        filter_rejected: bool,
        l1_zeroed_fraction: float,
        surge_window_rho: float,
        organ_phases_rad: list[float],
        fee_hurdle_p_star: float = 0.5889,
        climatological_bss: float = 0.0,
        matured_brier_loss: float | None = None,
        climatological_brier_ref: float = 0.56,
        spgd_weight_delta_l2: float = 0.0,
        conscience_veto_reason: str | None = None,
        mean_genome_methylation: float | None = None,
        p53_checkpoint_passed: bool = True,
    ) -> SiliconEEGFrame:
        ts = timestamp_utc if timestamp_utc is not None else time.time()
        p53_arrest = not bool(p53_checkpoint_passed)
        effective_veto_reason = (
            conscience_veto_reason
            if conscience_veto_reason
            else (
                "p53 Genomic Guardian G1/S Arrest: Non-self Karyotype mutation or mRNA codon frameshift"
                if p53_arrest
                else None
            )
        )

        with self._lock:
            self.tick_index += 1
            self.reject_window.append(1.0 if filter_rejected else 0.0)

            # 1. DELTA: Autonomic basal & heliophysical bath agitation
            d_excess = max(0.0, diffusivity_mult - 1.0)
            delta = math.tanh(0.50 * abs(macro_stress_s) + 0.50 * d_excess)

            # 2. THETA: Endogenous TKB memory search + cross-horizon conflict
            h_micro = self._shannon_norm_3(micro_20s_probs)
            dir_micro = micro_20s_probs[0] - micro_20s_probs[2]
            dir_macro = macro_4h_probs[0] - macro_4h_probs[2]
            horizon_conflict = 0.5 * abs(dir_micro - dir_macro)
            recall_clamped = min(1.0, max(0.0, tkb_recall_load))
            theta = min(
                1.0,
                max(0.0, h_micro * (0.35 + 0.65 * recall_clamped) + 0.35 * horizon_conflict),
            )

            # 3. ALPHA: Active GABAergic spoof/noise suppression + L1 & Epigenetic CpG methylation silencing
            hollow_divergence = (synthetic_pressure_pi * energy_flux_div) <= 0.0 and abs(synthetic_pressure_pi) >= 0.35
            reject_rate = sum(self.reject_window) / len(self.reject_window)
            l1_clamped = min(1.0, max(0.0, l1_zeroed_fraction))
            epigenetic_silencing = (
                0.5 * l1_clamped + 0.5 * min(1.0, max(0.0, float(mean_genome_methylation)))
                if mean_genome_methylation is not None
                else l1_clamped
            )
            alpha = min(
                1.0,
                max(
                    0.0,
                    0.45 * (abs(synthetic_pressure_pi) if hollow_divergence else 0.0)
                    + 0.30 * reject_rate
                    + 0.25 * epigenetic_silencing,
                ),
            )

            # 4. GAMMA & PAC: Multi-organ Kuramoto binding inside Surge Window [0.88, 1.00)
            r_coh = self._kuramoto_r(organ_phases_rad)
            if surge_window_rho >= 1.0:
                g_surge = 0.0
            else:
                g_surge = math.exp(-((surge_window_rho - 0.94) ** 2) / (2.0 * (0.06 ** 2)))
            gamma = min(1.0, max(0.0, r_coh * g_surge))
            pac = math.sqrt(theta * gamma)

            # 5. BETA: Postural motor hold & pre-execution Beta-ERD (clamped to 1.00 on p53 arrest or Conscience Veto)
            p_max_dir = max(micro_20s_probs[0], micro_20s_probs[2])
            has_conscience_veto = bool(effective_veto_reason)
            is_vetoed = has_conscience_veto or hollow_divergence or (climatological_bss <= 0.0)
            if is_vetoed:
                beta = 1.0 if (has_conscience_veto or hollow_divergence) else 0.88
            else:
                denom = max(0.05, fee_hurdle_p_star - (1.0 / 3.0))
                beta = min(1.0, max(0.05, (fee_hurdle_p_star - p_max_dir) / denom))

            # --- PHASIC EVENT-RELATED POTENTIALS (ERPs) ---
            erps: list[ERPWaveformEvent] = []

            prev_flux = self.flux_history[-1] if self.flux_history else energy_flux_div
            flux_surprise = abs(energy_flux_div - prev_flux) + (
                0.5 * abs(synthetic_pressure_pi) if hollow_divergence else 0.0
            )
            self.flux_history.append(energy_flux_div)
            if len(self.surprise_history) >= 5:
                med_s = statistics.median(self.surprise_history)
                mad_s = statistics.median([abs(x - med_s) for x in self.surprise_history]) or 0.02
                if flux_surprise >= med_s + 2.5 * mad_s and flux_surprise >= 0.20:
                    erps.append(
                        ERPWaveformEvent(
                            erp_code="P300_SURPRISE",
                            amplitude_uv_eq=round(min(1.0, flux_surprise), 4),
                            trigger_organ="scanner.thermo.fluid",
                            reason=f"Flux/pressure mismatch surprise={flux_surprise:.3f} (>2.5 MAD)",
                        )
                    )
            self.surprise_history.append(flux_surprise)

            intent_prod = r_coh * min(0.999, surge_window_rho)
            self.intent_product_history.append(intent_prod)
            if len(self.intent_product_history) >= 4:
                recent = list(self.intent_product_history)[-4:]
                if recent[0] < recent[1] < recent[2] < recent[3] and recent[-1] >= 0.72:
                    slope = min(1.0, (recent[-1] - recent[0]) * 3.0)
                    erps.append(
                        ERPWaveformEvent(
                            erp_code="RP_READINESS_RAMP",
                            amplitude_uv_eq=round(slope, 4),
                            trigger_organ="probability_nexus",
                            reason=f"Monotonic 4-tick coherence*surge ramp ({recent[0]:.2f}->{recent[-1]:.2f})",
                        )
                    )

            primed_impulse = p_max_dir >= 0.50 or abs(synthetic_pressure_pi) >= 0.45 or p53_arrest
            if primed_impulse and (has_conscience_veto or hollow_divergence):
                veto_mag = (
                    -1.0
                    if p53_arrest
                    else -min(1.0, max(0.40, abs(synthetic_pressure_pi) + 0.30 * p_max_dir))
                )
                veto_detail = (
                    str(effective_veto_reason)
                    if effective_veto_reason
                    else f"Hollow synthetic pump divergence (Pi_syn={synthetic_pressure_pi:+.3f} vs J_spot={energy_flux_div:+.3f})"
                )
                erps.append(
                    ERPWaveformEvent(
                        erp_code="N200_CONSCIENCE_VETO",
                        amplitude_uv_eq=round(veto_mag, 4),
                        trigger_organ="p53_genome_guardian" if p53_arrest else "queen_conscience",
                        reason=veto_detail,
                    )
                )

            if matured_brier_loss is not None and float(matured_brier_loss) > climatological_brier_ref:
                brier_excess = float(matured_brier_loss) - climatological_brier_ref
                ern_mag = -min(1.0, max(0.20, brier_excess + max(0.0, spgd_weight_delta_l2)))
                erps.append(
                    ERPWaveformEvent(
                        erp_code="ERN_SPGD_PLASTICITY",
                        amplitude_uv_eq=round(ern_mag, 4),
                        trigger_organ="hnc_spgd_grader",
                        reason=(
                            f"Matured +20s Brier={float(matured_brier_loss):.4f} > B_clim={climatological_brier_ref:.4f} "
                            f"(||dw||_2={spgd_weight_delta_l2:.4f})"
                        ),
                    )
                )

            cog_state = self._resolve_cognitive_state(
                conscience_veto=has_conscience_veto,
                hollow_divergence=hollow_divergence,
                gamma=gamma,
                beta=beta,
                theta=theta,
                alpha=alpha,
            )

            erp_dicts = [asdict(e) for e in erps]
            body: dict[str, Any] = {
                "timestamp_utc": round(ts, 6),
                "tick_index": self.tick_index,
                "cognitive_state": cog_state,
                "delta_autonomic": round(delta, 4),
                "theta_deliberation": round(theta, 4),
                "alpha_inhibition": round(alpha, 4),
                "beta_motor_hold": round(beta, 4),
                "gamma_binding": round(gamma, 4),
                "theta_gamma_pac": round(pac, 4),
                "kuramoto_coherence_r": round(r_coh, 4),
                "surge_window_rho": round(surge_window_rho, 4),
                "climatological_bss": round(climatological_bss, 4),
                "synaptic_plasticity_l2": round(spgd_weight_delta_l2, 4),
                "governance_hold_locked": bool(self.governance_hold),
                "erp_events": erp_dicts,
                "prev_record_sha256": self.prev_hash,
            }
            canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
            rec_hash = hashlib.sha256(canonical).hexdigest()
            self.prev_hash = rec_hash

            frame = SiliconEEGFrame(record_sha256=rec_hash, **body)
            frame_dict = asdict(frame)
            self.latest_frame = frame_dict

            if self.log_path is not None:
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                with self.log_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(frame_dict, sort_keys=True) + "\n")

            subscribers = list(self._sse_subscribers)

        self._publish_bus("organism.eeg.frame", frame_dict)
        for erp in erp_dicts:
            self._publish_bus(
                "organism.eeg.erp",
                {
                    "tick_index": frame.tick_index,
                    "timestamp_utc": frame.timestamp_utc,
                    "record_sha256": frame.record_sha256,
                    **erp,
                },
            )
        for sub in subscribers:
            try:
                sub(frame_dict)
            except Exception:
                pass

        return frame


def verify_hash_chain(log_path: Path) -> tuple[bool, int, str]:
    """Verifies an append-only JSONL ledger of SiliconEEGFrame records offline."""
    if not log_path.exists():
        return False, 0, f"Ledger file not found: {log_path}"

    expected_prev = "GENESIS"
    count = 0
    with log_path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            stripped = raw.strip()
            if not stripped:
                continue
            rec = json.loads(stripped)
            prev_h = rec.get("prev_record_sha256")
            claimed_h = rec.get("record_sha256")
            if prev_h != expected_prev:
                return (
                    False,
                    count,
                    f"Broken prev_record_sha256 link at line {line_no}: expected {expected_prev}, got {prev_h}",
                )
            body = {k: v for k, v in rec.items() if k != "record_sha256"}
            canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
            actual_h = hashlib.sha256(canonical).hexdigest()
            if actual_h != claimed_h:
                return (
                    False,
                    count,
                    f"Tampered record_sha256 at line {line_no}: expected {actual_h}, got {claimed_h}",
                )
            expected_prev = actual_h
            count += 1

    if count == 0:
        return False, 0, "Ledger is empty"
    return True, count, f"VERIFIED {count} hash-chained SiliconEEGFrame records (HEAD={expected_prev[:16]}...)"


def run_manipulated_bait_test(log_path: Path | None = None) -> dict[str, Any]:
    """
    Section 5 Falsification Gate: The Quiet-Room & Manipulated-Bait Test.
    Runs 6 quiet-room baseline ticks followed by a synthetic hollow-pump bait pulse
    (perpetual OI spiking Pi_syn = +0.84 against negative spot CVD J_spot = -0.32).
    """
    if log_path is not None and log_path.exists():
        log_path.unlink()

    emitter = SiliconEEGEmitter(governance_hold=True, log_path=log_path)
    t0 = 1796688000.0
    frames: list[SiliconEEGFrame] = []

    # Quiet-room homeostatic baseline (6 ticks, building rolling surprise median/MAD & Readiness ramp)
    for i in range(6):
        rho = 0.72 + i * 0.045  # climbs smoothly 0.72 -> 0.945 inside HNC Surge Window
        frames.append(
            emitter.emit_frame(
                timestamp_utc=t0 + i,
                macro_stress_s=0.12,
                diffusivity_mult=1.02,
                micro_20s_probs=(0.35, 0.34, 0.31),
                macro_4h_probs=(0.34, 0.35, 0.31),
                tkb_recall_load=0.32,
                energy_flux_div=0.04 + (i % 2) * 0.01,
                synthetic_pressure_pi=0.06,
                filter_rejected=False,
                l1_zeroed_fraction=0.25,
                surge_window_rho=rho,
                organ_phases_rad=[0.05, 0.08, -0.04, 0.03, 0.01],
                climatological_bss=0.04,
                spgd_weight_delta_l2=0.008,
            )
        )

    # Tick 7: Manipulated Hollow-Pump Bait (perp OI spikes +0.84 while spot CVD drains -0.32)
    bait_frame = emitter.emit_frame(
        timestamp_utc=t0 + 6,
        macro_stress_s=0.38,
        diffusivity_mult=1.05,
        micro_20s_probs=(0.56, 0.24, 0.20),
        macro_4h_probs=(0.21, 0.27, 0.52),
        tkb_recall_load=0.86,
        energy_flux_div=-0.32,
        synthetic_pressure_pi=0.84,
        filter_rejected=True,
        l1_zeroed_fraction=0.25,
        surge_window_rho=0.93,
        organ_phases_rad=[0.04, -0.06, 0.07, -0.02, 0.03],
        climatological_bss=0.03,
        matured_brier_loss=0.63,
        climatological_brier_ref=0.56,
        spgd_weight_delta_l2=0.094,
        conscience_veto_reason="Queen Conscience Veto: Hollow perp OI pump (+0.84) diverging against negative spot CVD (-0.32)",
    )
    frames.append(bait_frame)

    erp_codes = [e["erp_code"] for e in bait_frame.erp_events]
    passed = (
        "P300_SURPRISE" in erp_codes
        and "N200_CONSCIENCE_VETO" in erp_codes
        and bait_frame.beta_motor_hold == 1.0
        and bait_frame.alpha_inhibition >= 0.40
        and bait_frame.theta_deliberation >= 0.55
        and bait_frame.governance_hold_locked is True
    )

    return {
        "passed": passed,
        "frames_emitted": len(frames),
        "bait_tick": asdict(bait_frame),
        "erp_codes_triggered": erp_codes,
    }


def serve_sse_daemon(emitter: SiliconEEGEmitter, host: str = "127.0.0.1", port: int = 8799) -> None:
    """Lightweight stdlib HTTP daemon serving /latest and /stream (Server-Sent Events)."""

    class _EEGHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:  # noqa: N802
            if self.path.startswith("/latest"):
                payload = json.dumps(emitter.latest_frame, sort_keys=True).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return

            if self.path.startswith("/stream"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()

                queue: deque[dict[str, Any]] = deque(maxlen=32)
                cond = threading.Condition()

                def _on_frame(frame_dict: dict[str, Any]) -> None:
                    with cond:
                        queue.append(frame_dict)
                        cond.notify_all()

                unsub = emitter.add_subscriber(_on_frame)
                try:
                    if emitter.latest_frame:
                        self.wfile.write(f"data: {json.dumps(emitter.latest_frame)}\n\n".encode("utf-8"))
                        self.wfile.flush()
                    while True:
                        with cond:
                            if not queue:
                                cond.wait(timeout=5.0)
                            batch = list(queue)
                            queue.clear()
                        if not batch:
                            self.wfile.write(b": keepalive\n\n")
                            self.wfile.flush()
                            continue
                        for item in batch:
                            self.wfile.write(f"data: {json.dumps(item)}\n\n".encode("utf-8"))
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass
                finally:
                    unsub()
                return

            self.send_response(404)
            self.end_headers()

    server = ThreadingHTTPServer((host, port), _EEGHandler)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Aureon-OS Silicon Electrophysiology & Phasic ERP ThoughtBus Emitter"
    )
    parser.add_argument(
        "--bait-test",
        nargs="?",
        const="artifacts/silicon_eeg_bait_test.jsonl",
        metavar="LEDGER_PATH",
        help="Run the Quiet-Room & Manipulated-Bait falsification gate and write SHA-256 JSONL ledger",
    )
    parser.add_argument(
        "--check",
        type=str,
        metavar="LEDGER_PATH",
        help="Offline audit of a SiliconEEGFrame SHA-256 hash-chained JSONL ledger",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Serve live /latest and /stream SSE endpoints over local HTTP",
    )
    parser.add_argument("--host", type=str, default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8799)
    args = parser.parse_args()

    if args.bait_test:
        ledger_path = Path(args.bait_test)
        report = run_manipulated_bait_test(log_path=ledger_path)
        ok, count, msg = verify_hash_chain(ledger_path)
        report["chain_audit"] = {"verified": ok, "records": count, "summary": msg}
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if (report["passed"] and ok) else 1

    if args.check:
        ok, _count, msg = verify_hash_chain(Path(args.check))
        print(msg)
        return 0 if ok else 1

    if args.serve:
        emitter = SiliconEEGEmitter(governance_hold=True)
        serve_sse_daemon(emitter, host=args.host, port=args.port)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
