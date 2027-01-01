"""Tests for Aureon's Enterprise Internal Accounting & Autonomous Agent Treasury System."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from unittest.mock import patch

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import _ENTERPRISE_ACCOUNTING_RE
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage
from aureon.intelligence.sovereign_enterprise_accounting_system import (
    ACCOUNTING_24_CAPABILITIES,
    ACCOUNTING_MARKET_LEADERS,
    UK_FRS102_CHART_OF_ACCOUNTS,
    AgentTreasuryController,
    SovereignGeneralLedger,
    audit_accounting_parity,
    compute_uk_corporation_tax,
    compute_uk_paye_payroll,
    generate_financial_statements,
    reconcile_bank_statement,
    run_sovereign_enterprise_accounting_system,
)


def test_ledger_double_entry_forensic_tamper_detection_uk_tax_and_treasury(tmp_path: Path):
    assert len(ACCOUNTING_MARKET_LEADERS) == 12
    assert len(ACCOUNTING_24_CAPABILITIES) == 24
    assert len(UK_FRS102_CHART_OF_ACCOUNTS) >= 28

    parity = audit_accounting_parity()
    assert parity["ok"] is True
    assert parity["after_parity_pct"] == 100.0
    assert parity["annual_accounting_spend_replaced_gbp"] == 279600

    # Double-entry SQLite GL + fail-closed unbalanced rejection + exact balance sheet
    dbp = tmp_path / "test_gl.sqlite3"
    gl = SovereignGeneralLedger(dbp)
    j1 = gl.post_journal(
        voucher_ref="JE-1",
        entry_date="2027-01-01",
        description="Opening capital",
        lines=[{"account_code": "1000", "debit_gbp": 10000.00}, {"account_code": "3000", "credit_gbp": 10000.00}],
    )
    assert j1["ok"] is True
    j2 = gl.post_journal(
        voucher_ref="JE-2",
        entry_date="2027-01-01",
        description="Sales invoice paid",
        lines=[
            {"account_code": "1000", "debit_gbp": 12000.00},
            {"account_code": "4000", "credit_gbp": 10000.00},
            {"account_code": "2100", "credit_gbp": 2000.00},
        ],
    )
    assert j2["ok"] is True

    bad = gl.post_journal(
        voucher_ref="JE-BAD",
        entry_date="2027-01-01",
        description="Unbalanced entry",
        lines=[{"account_code": "1000", "debit_gbp": 500.00}, {"account_code": "4000", "credit_gbp": 499.99}],
    )
    assert bad["ok"] is False and bad["blocked"] is True

    stmts = generate_financial_statements(gl)
    assert stmts["ok"] is True
    assert stmts["trial_balance"]["variance_pence"] == 0
    assert stmts["balance_sheet"]["accounting_equation_balanced"] is True
    assert stmts["balance_sheet"]["balance_variance_pence"] == 0

    recon = reconcile_bank_statement(gl, [{"amount_gbp": 10000.00}, {"amount_gbp": 12000.00}])
    assert recon["ok"] is True and recon["variance_pence"] == 0

    forensic_clean = gl.run_forensic_ledger_audit()
    assert forensic_clean["ok"] is True and forensic_clean["sha256_chain_intact"] is True

    # Simulate 1-penny malicious SQLite tampering and prove Big-4 forensic auditor catches it!
    with sqlite3.connect(str(dbp)) as conn:
        conn.execute("UPDATE journal_lines SET debit_pence = debit_pence + 1 WHERE id = 1")
    forensic_tampered = gl.run_forensic_ledger_audit()
    assert forensic_tampered["ok"] is False
    assert forensic_tampered["sha256_chain_intact"] is False
    assert forensic_tampered["verdict"] == "FORENSIC_DISCREPANCY_DETECTED"

    # Exact UK Corporation Tax bands (19%, Marginal Relief, 25%) + UK PAYE
    assert compute_uk_corporation_tax(40000.0)["corporation_tax_due_gbp"] == 7600.0
    mr = compute_uk_corporation_tax(100000.0)
    assert mr["rate_band"] == "MARGINAL_RELIEF_BAND"
    assert mr["corporation_tax_due_gbp"] == 22750.0
    assert compute_uk_corporation_tax(300000.0)["corporation_tax_due_gbp"] == 75000.0

    paye_dir = compute_uk_paye_payroll(annual_gross_salary_gbp=12570.0)
    assert paye_dir["paye_income_tax_gbp"] == 0.0
    assert paye_dir["employee_ni_gbp"] == 0.0
    assert paye_dir["hmrc_rti_submitted"] is False

    # Agent Treasury Controller: valid owner-gated voucher + hard over-budget block
    tc = AgentTreasuryController(tmp_path / "req.jsonl")
    ok_v = tc.submit_agent_requisition(
        squad_id="S04_websites_devops",
        cost_centre="DIV-03_WEBSITES_CLOUD",
        expense_account_code="5000",
        vendor="Home.pl",
        description="Domain renewal",
        net_amount_gbp=100.0,
    )
    assert ok_v["ok"] is True
    assert ok_v["voucher"]["status"] == "PENDING_DIRECTOR_APPROVAL"
    assert ok_v["voucher"]["bank_transfer_executed"] is False
    assert ok_v["voucher"]["gross_gbp"] == 120.0

    over_v = tc.submit_agent_requisition(
        squad_id="S04_websites_devops",
        cost_centre="DIV-03_WEBSITES_CLOUD",
        expense_account_code="5000",
        vendor="Big Cloud",
        description="Excessive spend",
        net_amount_gbp=5000.0,
    )
    assert over_v["ok"] is False and over_v["blocked"] is True


def test_toolbox_296_squad_s08_zero_orphans_borg_and_cli_8z(tmp_path: Path):
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()
    assert summary["total_tools_and_skills"] >= 296
    assert len(summary["by_layer"]) == 7

    for tname in (
        "accounting_scan_leaders_and_parity",
        "accounting_compute_uk_tax_and_payroll",
        "accounting_submit_agent_requisition",
        "run_sovereign_enterprise_accounting_system",
    ):
        info = tb.inspect(tname)
        assert info["ok"], f"Missing tool {tname}"
        assert info["layer"] == "intelligence_and_oss"
        assert _classify_tool_to_squad(tname, "intelligence_and_oss", []) == "S08_finance_erp_risk"

    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["ok"] is True
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0
    assert cov["schema_verified_pct"] == 100.0

    vp = tmp_path / "borg_acc.jsonl"
    ares = BorgReplicatorEngine.assimilate_enterprise_accounting(
        {
            "run_id": "acc_test_01",
            "leaders_verified": 12,
            "after_parity_pct": 100.0,
            "annual_replaced_gbp": 279600,
            "journals_audited": 9,
            "forensic_clean": True,
            "bank_reconciled": True,
            "qc_mean_score": 100.0,
        },
        vault_path=vp,
    )
    assert ares["ok"] and ares["assimilated"]
    rec = BorgReplicatorEngine.recall_enterprise_accounting(limit=3, vault_path=vp)
    assert rec["total_in_vault"] == 1

    assert _ENTERPRISE_ACCOUNTING_RE.search("build its enterprise level internal accounting solution")
    assert not should_start_build_interview("build its enterprise level internal accounting solution")


def test_enterprise_accounting_offline_end_to_end(tmp_path: Path):
    with patch.object(
        BorgReplicatorEngine,
        "enterprise_accounting_vault_path",
        staticmethod(lambda vp=None: vp or (tmp_path / "borg_acc_offline.jsonl")),
    ):
        rep = run_sovereign_enterprise_accounting_system(
            allow_network=False,
            send_director_briefing=False,
            capture_chrome=False,
            sync_to_obsidian=False,
            out_dir=tmp_path / "acc_out",
        )
    assert rep["ok"] is True
    assert rep["verdict"] == "SOVEREIGN_ENTERPRISE_ACCOUNTING_SYSTEM_VERIFIED"
    assert rep["forensic_audit"]["verdict"] == "FORENSIC_LEDGER_CLEAN"
    assert rep["bank_reconciliation"]["reconciled"] is True
    assert rep["guardrail_proofs"]["unbalanced_journal_rejected"] is True
    assert rep["guardrail_proofs"]["over_budget_agent_requisition_blocked"] is True
    assert rep["universal_qc_gate"]["ok"] is True
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()
    assert rep["bank_transfers_executed"] == 0
    assert rep["hmrc_submitted"] is False
    assert rep["orders"] == 0
