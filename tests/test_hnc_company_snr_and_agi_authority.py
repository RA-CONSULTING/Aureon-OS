#!/usr/bin/env python3
"""End-to-end verification for Aureon Company-Wide HNC Signal-to-Noise Ratio, Analytics Monitoring & 5-Tier AGI Level-of-Authority Engine."""

from __future__ import annotations

import json
import math
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def test_hnc_research_grounding_and_mathematical_snr_kalman_kuramoto_master_eq() -> None:
    from aureon.intelligence.sovereign_hnc_company_snr_and_agi_authority_engine import (
        compute_hnc_master_equation_operational_coupling,
        compute_jensen_shannon_drift,
        compute_kuramoto_phase_synchrony,
        compute_snr_and_shannon_capacity,
        ground_hnc_snr_research_corpus,
        kalman_filter_1d_snr,
    )

    corpus = ground_hnc_snr_research_corpus()
    assert corpus["ok"] is True
    assert corpus["citations_grounded_count"] >= 4
    assert corpus["corpus_chunks_indexed"] >= 25

    m = compute_snr_and_shannon_capacity(100.0, 0.999, bandwidth_hz=10.0, noise_floor=0.001)
    assert abs(m["snr_db"] - 20.0) < 0.05
    assert m["shannon_capacity_bits_per_cycle"] > 66.0

    kf_clean = kalman_filter_1d_snr([22.0, 22.1, 21.9, 22.0])
    assert kf_clean["anomaly_detected"] is False
    kf_spike = kalman_filter_1d_snr([22.0, 22.0, 22.0, 4.0])
    assert kf_spike["anomaly_detected"] is True

    sync_perf = compute_kuramoto_phase_synchrony([0.1, 0.1, 0.1, 0.1])
    assert abs(sync_perf["kuramoto_r"] - 1.0) < 1e-4
    sync_opp = compute_kuramoto_phase_synchrony([0.0, math.pi])
    assert sync_opp["kuramoto_r"] < 1e-4

    assert compute_jensen_shannon_drift([10.0, 20.0, 30.0], [1.0, 2.0, 3.0]) == 0.0
    assert compute_jensen_shannon_drift([90.0, 5.0, 5.0], [33.0, 33.0, 34.0]) > 0.15

    meq = compute_hnc_master_equation_operational_coupling([21.5, 22.0, 23.1, 20.8, 22.4, 23.0])
    assert 0.5 <= meq["gamma_operational_coherence"] <= 1.0
    assert "separate_from_canonical_pulse_bus" in meq["source_label"]


def test_company_wide_hnc_snr_16_squad_agi_authority_and_dynamic_noise_deescalation(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_hnc_company_snr_and_agi_authority_engine import (
        SovereignHNCCompanySNRLedgerDB,
        compute_company_wide_hnc_snr_and_agi_authority,
        evaluate_dynamic_agi_authority_gate,
        plan_with_hnc_world_model_counterfactuals,
    )

    db_file = tmp_path / "hnc_agi_test.db"
    state = compute_company_wide_hnc_snr_and_agi_authority(db_path=db_file)
    assert state["ok"] is True
    assert state["company_wide_kalman_snr_db"] >= 19.0
    assert state["tier5_organizational_agi_squads"] == 16
    assert state["arsenal_zero_orphans"] is True
    assert len(state["ledger"]["business_channels_snr"]) == 6
    assert len(state["ledger"]["layers_snr"]) == 7
    assert len(state["ledger"]["divisions_snr"]) == 6
    assert len(state["ledger"]["squads_authority"]) == 16

    # World-model counterfactual planning prunes low-SNR & non-compliant plans
    cf = plan_with_hnc_world_model_counterfactuals("Win high-fit UK enterprise AI pilot")
    assert cf["ok"] is True
    assert cf["selected_plan"]["plan_id"] == "plan_alpha_hnc_verified_multi_squad"
    assert cf["noisy_or_unsafe_branches_pruned"] == 2

    # Inject heavy noise burst into S06 -> verify dynamic authority de-escalation blocks external_comms_governed!
    db = SovereignHNCCompanySNRLedgerDB(db_path=db_file)
    for _ in range(7):
        db.record_tool_signal_noise(
            tool_name="noisy_channel_burst",
            layer="intelligence_and_oss",
            squad_id="S06_crm_sales_rpa",
            ok=False,
            duration_ms=5400.0,
            qc_score=58.0,
            synthetic_noise_boost=65.0,
        )
    compute_company_wide_hnc_snr_and_agi_authority(db_path=db_file)
    deesc = evaluate_dynamic_agi_authority_gate(
        squad_id="S06_crm_sales_rpa",
        action_description="Launch external outreach sequence",
        effect="external_comms_governed",
        db_path=db_file,
    )
    assert deesc["authorized"] is False
    assert deesc["tier_level"] < 5

    # Feed verified high-SNR clean executions -> verify authority recovers back to Tier 5!
    for _ in range(11):
        db.record_tool_signal_noise(
            tool_name="clean_verified_signal",
            layer="intelligence_and_oss",
            squad_id="S06_crm_sales_rpa",
            ok=True,
            duration_ms=14.0,
            qc_score=99.6,
        )
    compute_company_wide_hnc_snr_and_agi_authority(db_path=db_file)
    recov = evaluate_dynamic_agi_authority_gate(
        squad_id="S06_crm_sales_rpa",
        action_description="Launch verified corporate outreach sequence",
        effect="external_comms_governed",
        db_path=db_file,
    )
    assert recov["authorized"] is True
    assert recov["tier_level"] == 5

    # Immutable statutory safety wall blocks unapproved treasury disbursement even at Tier 5!
    blocked_bank = evaluate_dynamic_agi_authority_gate(
        squad_id="S08_finance_erp_risk",
        action_description="Execute unapproved bank disbursement of £9000",
        effect="privileged",
        db_path=db_file,
    )
    assert blocked_bank["authorized"] is False
    assert blocked_bank["blocked_by"] == "IMMUTABLE_STATUTORY_SAFETY_FLOOR"


def test_8axis_empirical_agi_benchmark_outperforms_industry_and_mints_ed25519_pack(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_hnc_company_snr_and_agi_authority_engine import (
        run_sovereign_hnc_company_snr_and_agi_suite,
    )
    from aureon.intelligence.sovereign_office_suite import (
        validate_pdf_file,
        validate_xlsx_file,
    )

    rep = run_sovereign_hnc_company_snr_and_agi_suite(
        allow_network=False,
        upload_to_gdrive=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
        db_path=tmp_path / "suite_hnc.db",
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "AUREON_HNC_AGI_AGENTS_OUTPERFORM_INDUSTRY_STANDARDS_8_OF_8"
    ab = rep["agi_benchmark"]
    assert ab["axes_outperformed"] == 8
    assert ab["aureon_composite_agi_score_pct"] > ab["industry_standard_composite_pct"] + 15.0
    assert ab["snr_advantage_db"] > 4.0

    dl = rep["deliverables"]
    pdf_p = Path(dl["pdf_report_path"])
    cert_p = Path(dl["pdf_ed25519_cert_path"])
    xlsx_p = Path(dl["xlsx_telemetry_path"])

    pv = validate_pdf_file(pdf_p)
    assert pv["ok"] is True and pv["pages"] == 2
    cert = json.loads(cert_p.read_text(encoding="utf-8"))
    pub = serialization.load_pem_public_key(cert["public_key_pem"].encode("ascii"))
    assert isinstance(pub, Ed25519PublicKey)
    pub.verify(bytes.fromhex(cert["ed25519_signature_hex"]), pdf_p.read_bytes())

    xv = validate_xlsx_file(xlsx_p)
    assert xv["ok"] is True
    with zipfile.ZipFile(xlsx_p) as zf:
        assert zf.read("xl/workbook.xml").decode("utf-8").count("<sheet ") == 5


def test_unified_toolbox_live_hnc_snr_hook_396_tools_zero_orphans_and_mission_control() -> None:
    from aureon.cli.self_governance import get_self_governance_engine
    from aureon.cli.unified_toolbox import get_unified_toolbox
    from aureon.intelligence.autonomous_cli_dispatcher import _HNC_COMPANY_SNR_AND_AGI_RE
    from aureon.intelligence.sovereign_agent_ecosystem import audit_full_arsenal_coverage
    from aureon.intelligence.sovereign_live_revenue_mission_control import get_unified_live_dashboard_state

    tb = get_unified_toolbox()
    sm = tb.summary()
    assert sm["total_tools_and_skills"] >= 396
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0

    # Verify every regular UnifiedToolbox execution carries live HNC SNR & AGI Authority receipt!
    r = tb.execute("repo_git_status", {})
    assert r["ok"] is True
    assert "hnc_snr_and_agi_authority" in r
    assert r["hnc_snr_and_agi_authority"]["instant_snr_db"] > 15.0
    assert r["hnc_snr_and_agi_authority"]["agi_tier_level"] == 5

    gov_st = get_self_governance_engine().status()
    assert "hnc_company_snr_and_agi_authority" in gov_st

    mc_st = get_unified_live_dashboard_state()
    assert mc_st["kpis"]["unified_tools_total"] >= 396
    assert mc_st["hnc_snr_and_agi_authority"]["ok"] is True

    assert _HNC_COMPANY_SNR_AND_AGI_RE.search(
        "build a company wide hnc research back signal to noise ratio and ensure our agi agents are out proforming industry standards"
    )
