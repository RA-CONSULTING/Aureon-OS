from aureon.wave.converter import convert_obsidian_substrate
from aureon.wave.gate_runner import run_full_gate_audit
from aureon.wave.wave_kernels import RFDiffractiveAdapter


def test_connector_rejects_invalid_provenance_and_physics() -> None:
    bad_prov = convert_obsidian_substrate({"sample_id": "bad_1", "source_kind": "missing"})
    assert not bad_prov.valid
    assert bad_prov.rejection_reason == "invalid_or_missing_provenance"
    assert bad_prov.harmonic_packet is None
    assert bad_prov.physical_packet is None

    bad_eps = convert_obsidian_substrate(
        {
            "sample_id": "bad_2",
            "source_kind": "test-fixture",
            "sio2_wt_pct": 72.0,
            "fe3o4_vol_frac": 0.04,
            "epsilon_r": 0.9,
            "tan_delta": 0.015,
            "density_kg_m3": 2400.0,
            "velocity_m_s": 5800.0,
            "plate_thickness_m": 0.012,
            "roughness_std_m": 0.0008,
        }
    )
    assert not bad_eps.valid
    assert bad_eps.rejection_reason == "unphysical_permittivity_le_1"
    assert bad_eps.physical_packet is None


def test_csv_ingest_and_determinism() -> None:
    csv_row = "obs_csv_01,derived,73.5,0.045,6.0,0.015,2400.0,5800.0,0.012,0.0008"
    res_a = convert_obsidian_substrate(csv_row, seed=99)
    res_b = convert_obsidian_substrate(csv_row, seed=99)
    assert res_a.valid and res_b.valid
    assert res_a.provenance.raw_format == "csv_row"
    assert res_a.harmonic_packet == res_b.harmonic_packet
    assert res_a.physical_packet == res_b.physical_packet


def test_kernel_blocks_invalid_conversion() -> None:
    bad = convert_obsidian_substrate({"sample_id": "bad_3", "source_kind": "unknown_source"})
    try:
        RFDiffractiveAdapter(bad)
        raise AssertionError("Expected ValueError for invalid conversion payload")
    except ValueError as exc:
        assert "invalid_or_missing_provenance" in str(exc)


def test_rf_and_acoustic_gate_audits() -> None:
    rf_report = run_full_gate_audit(modality="rf", steps=120)
    assert rf_report.gate_a_passed
    assert rf_report.gate_b_passed
    assert rf_report.null_control_passed

    ac_report = run_full_gate_audit(modality="acoustic", steps=120)
    assert ac_report.gate_a_passed
    assert ac_report.null_control_passed


if __name__ == "__main__":
    test_connector_rejects_invalid_provenance_and_physics()
    test_csv_ingest_and_determinism()
    test_kernel_blocks_invalid_conversion()
    test_rf_and_acoustic_gate_audits()
    print("ALL_OBSIDIAN_WAVE_TESTS_PASSED")
