from dataclasses import asdict
import json
import sys
import numpy as np

from .controller import MeasurementOnlySPSAController
from .converter import convert_obsidian_substrate
from .schemas import ConversionResult, GateAuditReport, GateMetrics, HarmonicSubstratePacket
from .wave_kernels import AcousticPhononicAdapter, BaseDiffractiveWaveAdapter, RFDiffractiveAdapter


def evaluate_hnc_telemetry(harmonic_packet: HarmonicSubstratePacket) -> dict[str, object]:
    """
    Isolated HNC telemetry lane. Attaches to aureon.evaluation.brain_proof when run
    inside the Aureon-OS repository; falls back cleanly to deterministic mode-coherence telemetry.
    """
    try:
        from aureon.evaluation.brain_proof import evaluate_brain  # type: ignore

        proof = evaluate_brain()
        return {
            "telemetry_source": "aureon.evaluation.brain_proof",
            "brain_proof": str(proof),
            "mode_frequencies_hz": harmonic_packet.mode_frequencies_hz,
            "saturating_nonlinearity_gain": harmonic_packet.saturating_nonlinearity_gain,
        }
    except Exception as exc:
        # Deterministic standalone harmonic field coherence estimate (strictly telemetry only)
        weights = np.array(harmonic_packet.mode_weights)
        coupling = np.array(harmonic_packet.dipole_coupling_matrix)
        spectral_coh = float(np.mean(coupling @ weights) / (np.max(weights) + 1e-9))
        return {
            "telemetry_source": f"standalone_fallback:{type(exc).__name__}",
            "hnc_internal_coherence": round(spectral_coh, 6),
            "mode_frequencies_hz": harmonic_packet.mode_frequencies_hz,
            "saturating_nonlinearity_gain": harmonic_packet.saturating_nonlinearity_gain,
            "memory_delay_steps": harmonic_packet.memory_delay_steps,
        }


def _run_arm(
    arm_name: str,
    adapter_cls: type[BaseDiffractiveWaveAdapter],
    conv: ConversionResult,
    *,
    closed_loop: bool,
    shuffle_null: bool,
    steps: int = 150,
    target_ch: int = 2,
) -> GateMetrics:
    adapter = adapter_cls(conv)
    ctrl = MeasurementOnlySPSAController()
    rng = np.random.default_rng(101)
    drift = np.zeros(8)

    snrs, targets, effs = [], [], []
    for _ in range(steps):
        drift += rng.normal(0.0, 0.04, size=8)
        out = ctrl.step(adapter, target_ch=target_ch, drift=drift, closed_loop=closed_loop, shuffle_null=shuffle_null)
        snrs.append(out["snr_db"])
        targets.append(out["target_i"])
        effs.append(out["eff"])

    steady_snr = np.array(snrs[-50:])
    steady_target = np.array(targets[-50:])
    xor_acc = ctrl.evaluate_xor_separability(adapter, drift=drift, shuffle_null=shuffle_null)

    return GateMetrics(
        arm_name=arm_name,
        mean_routing_snr_db=round(float(np.mean(steady_snr)), 2),
        fringe_lock_std=round(float(np.std(steady_target)), 4),
        transmission_efficiency=round(float(np.mean(effs[-50:])), 4),
        xor_accuracy=xor_acc,
    )


def run_full_gate_audit(modality: str = "rf", steps: int = 150) -> GateAuditReport:
    adapter_cls: type[BaseDiffractiveWaveAdapter] = (
        RFDiffractiveAdapter if modality.lower() == "rf" else AcousticPhononicAdapter
    )

    obsidian = convert_obsidian_substrate(
        {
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
    )
    quartz = convert_obsidian_substrate(
        {
            "sample_id": "qtz_fixture_01",
            "source_kind": "test-fixture",
            "sio2_wt_pct": 99.9,
            "fe3o4_vol_frac": 0.0,
            "epsilon_r": 3.8,
            "tan_delta": 0.0001,
            "density_kg_m3": 2203.0,
            "velocity_m_s": 5970.0,
            "plate_thickness_m": 0.012,
            "roughness_std_m": 0.00005,
        }
    )

    if not obsidian.valid or obsidian.harmonic_packet is None or not quartz.valid:
        raise RuntimeError("Reference fixture validation failed unexpectedly.")

    hnc_telemetry = evaluate_hnc_telemetry(obsidian.harmonic_packet)
    gate_a_cl = _run_arm("gate_a_obsidian_closed_loop", adapter_cls, obsidian, closed_loop=True, shuffle_null=False, steps=steps)
    gate_a_ol = _run_arm("gate_a_obsidian_open_loop", adapter_cls, obsidian, closed_loop=False, shuffle_null=False, steps=steps)
    gate_b_qtz = _run_arm("gate_b_quartz_closed_loop", adapter_cls, quartz, closed_loop=True, shuffle_null=False, steps=steps)
    null_shuf = _run_arm("null_shuffled_geometry", adapter_cls, obsidian, closed_loop=True, shuffle_null=True, steps=steps)

    gate_a_passed = (gate_a_cl.mean_routing_snr_db - gate_a_ol.mean_routing_snr_db) > 3.0
    gate_b_passed = gate_b_qtz.transmission_efficiency > gate_a_cl.transmission_efficiency
    null_passed = gate_a_cl.mean_routing_snr_db > (null_shuf.mean_routing_snr_db + 2.0)

    return GateAuditReport(
        modality=modality.lower(),
        provenance=obsidian.provenance,
        hnc_telemetry=hnc_telemetry,
        gate_a_closed_loop=gate_a_cl,
        gate_a_open_loop=gate_a_ol,
        gate_b_quartz_closed=gate_b_qtz,
        null_shuffled_geometry=null_shuf,
        gate_a_passed=gate_a_passed,
        gate_b_passed=gate_b_passed,
        null_control_passed=null_passed,
    )


if __name__ == "__main__":
    selected_modality = sys.argv[1] if len(sys.argv) > 1 else "rf"
    report = run_full_gate_audit(modality=selected_modality)
    print(json.dumps(asdict(report), indent=2))
