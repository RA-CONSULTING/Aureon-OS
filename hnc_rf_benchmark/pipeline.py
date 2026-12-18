"""Sequential fail-closed state-machine orchestrator, JSONL audit logger, and deterministic self-test."""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .gates import (
    gate_g0_provenance_and_comb,
    gate_g2_spatial_localization,
    gate_g3_kinematic_drift_and_vlbi,
    gate_g4_aerospace_mask,
    gate_g5_space_weather_and_roti,
    gate_g6_iq_coherence_bicoherence_stokes,
)
from .provenance import (
    GateResult,
    GateVerdict,
    ProvenanceEnvelope,
    TimeSyncEngine,
    TruthStatus,
)


class HncDwcArchivalBenchmarkPipeline:
    """Sequential fail-closed benchmark evaluator for Gates G0 and G2-G6 (G1 archival-exempt)."""

    def __init__(self, audit_jsonl_path: Path) -> None:
        self.audit_jsonl_path = audit_jsonl_path
        self.audit_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        self.time_engine = TimeSyncEngine()

    def evaluate(
        self,
        env: ProvenanceEnvelope,
        spec_coarse_fine: NDArray[Any] | None,
        obs_context: dict[str, Any],
        *,
        df_fine_mhz: float = 2.9296875 / 1024.0,
        record_downstream_diagnostics: bool = False,
    ) -> dict[str, Any]:
        """Evaluate Gates G0 and G2-G6 in strict fail-closed short-circuit sequence.

        If ``record_downstream_diagnostics=True`` and execution halts at a HOLD gate
        (e.g. HOLD @ G4 when Space-Track credentials are unset), the canonical
        ``terminal_gate`` and ``terminal_verdict`` remain strictly fail-closed HOLD,
        while non-blocking downstream gate readings are recorded under
        ``non_blocking_diagnostics`` for scientific transparency.
        """
        trail: list[dict[str, Any]] = []
        try:
            time_tuple = self.time_engine.synchronize(env.mjd_utc)
        except ValueError as exc:
            record: dict[str, Any] = {
                "provenance": env.to_dict(),
                "terminal_gate": "TIME_SYNC",
                "terminal_verdict": GateVerdict.HOLD.value,
                "terminal_reason": str(exc),
                "gate_trail": trail,
            }
            self._append_audit(record)
            return record

        steps: tuple[Callable[[], GateResult], ...] = (
            lambda: gate_g0_provenance_and_comb(env, spec_coarse_fine, df_fine_mhz=df_fine_mhz),
            lambda: gate_g2_spatial_localization(obs_context),
            lambda: gate_g3_kinematic_drift_and_vlbi(obs_context),
            lambda: gate_g4_aerospace_mask(obs_context),
            lambda: gate_g5_space_weather_and_roti(obs_context),
            lambda: gate_g6_iq_coherence_bicoherence_stokes(obs_context),
        )

        terminal_res = GateResult("G0", GateVerdict.HOLD, "uninitialized")
        halted_idx = len(steps)
        for idx, fn in enumerate(steps):
            res = fn()
            trail.append(
                {
                    "gate_id": res.gate_id,
                    "verdict": res.verdict.value,
                    "reason": res.reason,
                    "metrics": res.metrics,
                }
            )
            terminal_res = res
            if res.verdict in (GateVerdict.VETO, GateVerdict.HOLD):
                halted_idx = idx + 1
                break

        diagnostics: list[dict[str, Any]] = []
        if (
            record_downstream_diagnostics
            and terminal_res.verdict == GateVerdict.HOLD
            and halted_idx < len(steps)
        ):
            for fn in steps[halted_idx:]:
                try:
                    d_res = fn()
                    diagnostics.append(
                        {
                            "gate_id": d_res.gate_id,
                            "verdict": d_res.verdict.value,
                            "reason": d_res.reason,
                            "metrics": d_res.metrics,
                        }
                    )
                except Exception as exc:
                    diagnostics.append(
                        {
                            "gate_id": "DIAGNOSTIC_ERR",
                            "verdict": GateVerdict.HOLD.value,
                            "reason": str(exc),
                            "metrics": {},
                        }
                    )

        record = {
            "provenance": env.to_dict(),
            "synchronized_time": time_tuple,
            "g1_status": "EXEMPT_ARCHIVAL" if env.g1_hardware_exempt_archival else "REQUIRED",
            "terminal_gate": terminal_res.gate_id,
            "terminal_verdict": terminal_res.verdict.value,
            "terminal_reason": terminal_res.reason,
            "gate_trail": trail,
        }
        if diagnostics:
            record["non_blocking_diagnostics"] = diagnostics
        self._append_audit(record)
        return record

    def _append_audit(self, record: dict[str, Any]) -> None:
        with self.audit_jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")


def run_offline_self_test(audit_path: Path) -> list[dict[str, Any]]:
    """Run all 7 deterministic offline state-machine benchmark scenarios (Section 3.2)."""
    rng = np.random.default_rng(20261217)
    pipe = HncDwcArchivalBenchmarkPipeline(audit_path)

    # Synthesize realistic 4-node (256 coarse x 1024 fine = 750 MHz) PFB-shaped quiet spectrum with DC spikes
    u = np.linspace(-1.0, 1.0, 1024, endpoint=False)
    pfb = 1.0 / (1.0 + (np.abs(u) / 0.86) ** 10)
    quiet_spec = rng.gamma(shape=280.0, scale=1.0 / 280.0, size=(256, 1024)) * pfb[None, :]
    quiet_spec[:, 512] *= 1.35

    # Inject a weak 4.5-sigma-per-tooth 2.000004 MHz blc1-type comb onto a copy of quiet_spec
    comb_spec = quiet_spec.copy()
    flat_comb = comb_spec.ravel()
    df_fine_mhz = 2.9296875 / 1024.0
    sigma_est = float(np.std(quiet_spec[:, 200:800]))
    step_bins = 2.000004 / df_fine_mhz
    k_teeth = int(len(flat_comb) / step_bins)
    for tooth in range(1, k_teeth):
        idx = int(round(tooth * step_bins))
        if 0 <= idx < len(flat_comb):
            flat_comb[idx] += 4.5 * sigma_est
    comb_spec = flat_comb.reshape(256, 1024)

    clean_iq = 1.0 * np.exp(1j * 0.35) + 0.22 * (
        rng.standard_normal(2048) + 1j * rng.standard_normal(2048)
    )
    f_sub = np.linspace(5.0e9, 10.0e9, 8)
    lam2 = (299792458.0 / f_sub) ** 2
    chi_true = 0.4 + 4.42 * lam2

    env_ok = ProvenanceEnvelope(
        trace_id="bench-cx-0007-pass",
        source_uri="https://bldata.berkeley.edu/sample_xband_0000.raw",
        truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
        mjd_utc=59839.738229,
        expected_md5="d41d8cd98f00b204e9800998ecf8427e",
        computed_md5="d41d8cd98f00b204e9800998ecf8427e",
    )
    ctx_ok: dict[str, Any] = {
        "mode": "ABACAD",
        "snr_on_scans": [38.4, 36.1, 39.2],
        "snr_off_cone_hits": [4.1, 3.8, 4.4],
        "snr_off_raw_strip_max": 2.9,
        "drift_topo_hz_s": -0.415,
        "df_chan_hz": 2.7939677,
        "t_obs_s": 300.0,
        "f_obs_hz": 8.45e9,
        "earth_los_drift_corr_hz_s": -0.612,
        "omm_epoch_age_days": 0.35,
        "nearest_sat_is_leo": True,
        "nearest_sat_sep_deg": 19.4,
        "nearest_sat_range_m": 560_000.0,
        "adsb_horizon_checked": True,
        "aircraft_above_horizon": False,
        "kp_index": 1.67,
        "solar_sfu_interp": 248.0,
        "solar_elongation_deg": 64.0,
        "goes_xrsb_w_m2": 4.2e-7,
        "goes_xrsb_flags": 0,
        "t_sys_k": 22.0,
        "gnss_cycle_slip_screened": True,
        "rinex_cadence": "30S",
        "roti_tecu_min": 0.048,
        "has_complex_raw_iq": True,
        "nifs": 4,
        "dechirped_iq": clean_iq,
        "lin_pol_frac": 0.65,
        "subband_freqs_hz": f_sub,
        "subband_stokes_q": np.cos(2.0 * chi_true),
        "subband_stokes_u": np.sin(2.0 * chi_true),
    }

    scenarios: list[tuple[str, ProvenanceEnvelope, NDArray[Any] | None, dict[str, Any], str, str]] = [
        (
            "1. Simulated Fixture Feed",
            ProvenanceEnvelope(
                trace_id="bench-cx-0001-fixture",
                source_uri="fixture://synthetic",
                truth_status=TruthStatus.TEST_FIXTURE,
                mjd_utc=59839.7,
                expected_md5="d41d8cd98f00b204e9800998ecf8427e",
                computed_md5="d41d8cd98f00b204e9800998ecf8427e",
            ),
            quiet_spec,
            ctx_ok,
            "HOLD",
            "G0",
        ),
        (
            "2. blc1-Type Clock Comb",
            ProvenanceEnvelope(
                trace_id="bench-cx-0002-comb",
                source_uri=env_ok.source_uri,
                truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
                mjd_utc=env_ok.mjd_utc,
                expected_md5=env_ok.expected_md5,
                computed_md5=env_ok.computed_md5,
            ),
            comb_spec,
            ctx_ok,
            "VETO",
            "G0",
        ),
        (
            "3. Stationary Ground Link (Barycenter Trap)",
            ProvenanceEnvelope(
                trace_id="bench-cx-0003-ground",
                source_uri=env_ok.source_uri,
                truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
                mjd_utc=env_ok.mjd_utc,
                expected_md5=env_ok.expected_md5,
                computed_md5=env_ok.computed_md5,
            ),
            quiet_spec,
            {**ctx_ok, "drift_topo_hz_s": 0.001},
            "VETO",
            "G3",
        ),
        (
            "4. Archival MJD + Stale CelesTrak OMM",
            ProvenanceEnvelope(
                trace_id="bench-cx-0004-stale-omm",
                source_uri=env_ok.source_uri,
                truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
                mjd_utc=env_ok.mjd_utc,
                expected_md5=env_ok.expected_md5,
                computed_md5=env_ok.computed_md5,
            ),
            quiet_spec,
            {**ctx_ok, "omm_epoch_age_days": 1552.0},
            "HOLD",
            "G4",
        ),
        (
            "5. Daily 30S RINEX Scintillation",
            ProvenanceEnvelope(
                trace_id="bench-cx-0005-roti30",
                source_uri=env_ok.source_uri,
                truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
                mjd_utc=env_ok.mjd_utc,
                expected_md5=env_ok.expected_md5,
                computed_md5=env_ok.computed_md5,
            ),
            quiet_spec,
            {**ctx_ok, "kp_index": 3.3, "roti_tecu_min": 0.220, "rinex_cadence": "30S"},
            "VETO",
            "G5",
        ),
        (
            "6. Standard Stokes-I .fil Hit",
            ProvenanceEnvelope(
                trace_id="bench-cx-0006-stokes-i",
                source_uri="https://bldata.berkeley.edu/sample_cband_0002.fil",
                truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
                mjd_utc=env_ok.mjd_utc,
                expected_md5=env_ok.expected_md5,
                computed_md5=env_ok.computed_md5,
            ),
            quiet_spec,
            {**ctx_ok, "has_complex_raw_iq": False, "nifs": 1},
            "HOLD",
            "G6",
        ),
        (
            "7. Dual-Pol GUPPI .raw Benchmark",
            env_ok,
            quiet_spec,
            ctx_ok,
            "PASS",
            "G6",
        ),
    ]

    results: list[dict[str, Any]] = []
    for label, env, spec, ctx, exp_verdict, exp_gate in scenarios:
        out = pipe.evaluate(env, spec, ctx)
        results.append(out)
        ok = out["terminal_verdict"] == exp_verdict and out["terminal_gate"] == exp_gate
        status = "OK" if ok else "FAIL"
        print(
            f"[{status}] {label}: {out['terminal_verdict']} @ {out['terminal_gate']} "
            f"({out['terminal_reason']})"
        )
        if not ok:
            raise AssertionError(
                f"Self-test mismatch on {label}: got {out['terminal_verdict']}@{out['terminal_gate']}, "
                f"expected {exp_verdict}@{exp_gate}"
            )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="HNC-DWC Fail-Closed C/X-Band RF Falsification Benchmark"
    )
    parser.add_argument(
        "--self-test", action="store_true", help="Run deterministic offline 7-scenario self-test suite"
    )
    parser.add_argument(
        "--audit-log", type=Path, default=Path("state/rf_benchmark_audit.jsonl")
    )
    args = parser.parse_args()
    if args.self_test:
        run_offline_self_test(args.audit_log)
