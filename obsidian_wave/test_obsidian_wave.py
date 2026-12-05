"""Compatibility shim -> canonical tests: `aureon.wave.test_obsidian_wave`."""

from aureon.wave.test_obsidian_wave import (  # noqa: F401
    test_connector_rejects_invalid_provenance_and_physics,
    test_csv_ingest_and_determinism,
    test_kernel_blocks_invalid_conversion,
    test_rf_and_acoustic_gate_audits,
)

if __name__ == "__main__":
    test_connector_rejects_invalid_provenance_and_physics()
    test_csv_ingest_and_determinism()
    test_kernel_blocks_invalid_conversion()
    test_rf_and_acoustic_gate_audits()
    print("ALL_OBSIDIAN_WAVE_TESTS_PASSED")
