"""Tests for Nexus-Earth-Codex 10-Layer Revival, Scientific V&V Audit, and Kraken Queen-Unity Wiring."""

from __future__ import annotations

import inspect
from pathlib import Path

from aureon.autonomous.nexus_earth_codex_revival_engine import (
    PRIME_SEAL_ID,
    boot_and_calibrate_nexus_earth_codex,
    build_nexus_earth_codex_snapshot,
)


def test_nexus_earth_codex_all_10_layers_calibrated_and_truthful():
    snap = boot_and_calibrate_nexus_earth_codex(publish_bus=False)
    assert snap["truth_status"] == "real_observed_and_derived"
    assert snap["generated_values"] is False
    assert snap["zero_duplicate_api_calls"] is True
    assert snap["orders_placed"] == 0
    assert snap["execution_authority"] == "unified_market_trader_only"
    assert snap["prime_seal"] == PRIME_SEAL_ID
    assert snap["receipt_sha256"]

    s = snap["summary"]
    assert s["layers_total"] == 10
    assert s["layers_online"] == 10
    assert s["layers_calibrated"] == 10
    assert 0.0 < s["nexus_codex_coherence"] <= 1.0
    assert 0.0 < s["prime_concordance_10_9_1"] <= 1.0
    assert s["chronicle_chain_verified"] is True
    assert s["vv_gates_total"] == 8
    assert s["vv_gates_passed"] >= 7

    layers = snap["layers"]
    expected = {
        "harmonic_nexus_operator_chain",
        "observatory_metrics_engine",
        "auris_cognitive_safeguard_and_aca_gate",
        "nexus_ping_pong_resonance_field",
        "earth_live_data_10_9_1_and_aura_validator",
        "aureon_institute_symbolic_compiler_codex",
        "chronicle_v7_provenance_ledger",
        "scientific_vv_utre_hnc_audit",
        "kimi_immune_tracker_and_geopolitical_benchmark",
        "final_loss_prevention_and_nexus_consensus",
    }
    assert set(layers.keys()) == expected
    for lid in expected:
        assert layers[lid]["active"] is True, f"Layer {lid} inactive: {layers[lid]}"
        assert layers[lid]["calibrated"] is True


def test_chronicle_v7_sha256_chain_continuity(tmp_path: Path):
    # Isolated temp repo_root verifies genesis -> link #2 SHA-256 continuity cleanly
    (tmp_path / "state").mkdir(parents=True, exist_ok=True)
    snap1 = build_nexus_earth_codex_snapshot(repo_root=tmp_path, boot_mode="boot", publish_bus=False)
    snap2 = build_nexus_earth_codex_snapshot(repo_root=tmp_path, boot_mode="cycle", publish_bus=False)
    c1 = snap1["layers"]["chronicle_v7_provenance_ledger"]
    c2 = snap2["layers"]["chronicle_v7_provenance_ledger"]
    assert c1["chain_verified"] is True
    assert c2["chain_verified"] is True
    assert c2["sequence"] == c1["sequence"] + 1
    assert c2["entries_verified"] == 2
    assert c2["head_hash"] != c1["head_hash"]


def test_nexus_earth_codex_launcher_and_organ_wiring():
    from aureon.launch.master import resolve_only
    from aureon_fusion.organ_registry import ORGANS

    assert "nexus_earth_codex_mesh" in ORGANS
    org = ORGANS["nexus_earth_codex_mesh"]
    assert org["module"] == "aureon.autonomous.nexus_earth_codex_revival_engine"
    assert org["env"]["AUREON_DISABLE_REAL_ORDERS"] == "1"
    assert org["env"]["AUREON_SHARED_SUBSTRATE_ONLY"] == "1"

    names = [f"organ/{k}" for k in ORGANS]
    wanted, unknown = resolve_only("nexus_codex,quackers,legacy_unification", names)
    assert unknown == []
    assert "organ/nexus_earth_codex_mesh" in wanted
    assert "organ/quantum_quackers_mesh" in wanted
    assert "organ/repo_legacy_unification" in wanted


def test_unified_market_trader_wires_canonical_queen_unity_into_kraken_margin():
    """Regression guard: _init_kraken must forward unity composition so Kraken profit closes never veto."""
    from aureon.exchanges.unified_market_trader import UnifiedMarketTrader

    init_src = inspect.getsource(UnifiedMarketTrader._init_kraken)
    brains_src = inspect.getsource(UnifiedMarketTrader._install_unity_exchange_brains)
    assert "_trusted_unity_plan_supplier_ids_ref" in brains_src
    assert "unity_composition=getattr(self, \"_unity_composition_ref\", None)" in init_src
    assert "unity_plan_supplier=getattr(self, \"_unity_plan_supplier_ref\", None)" in init_src
    assert "trusted_unity_plan_supplier_ids=getattr(self, \"_trusted_unity_plan_supplier_ids_ref\", ())" in init_src
