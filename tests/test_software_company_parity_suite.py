"""Regression tests for Aureon Global Software Company Intelligence & 6 Sovereign Enterprise Systems."""
from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.autonomous_cli_dispatcher import try_autonomous_cli_dispatch
from aureon.intelligence.software_company_intelligence_engine import (
    audit_aureon_vs_software_companies,
    scan_software_companies_live,
)
from aureon.intelligence.sovereign_enterprise_software_suite import (
    SovereignAgileSprintAndTeamHubEngine,
    SovereignIAMAndHRISPayrollEngine,
    agile_sprint_and_team_hub_run,
    billing_subscriptions_engine_run,
    commerce_and_sla_helpdesk_run,
    erp_double_entry_ledger_report,
    iam_rbac_and_uk_payroll_run,
    observability_apm_snapshot,
)


def test_software_company_recon_and_100pct_enterprise_parity() -> None:
    recon = scan_software_companies_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["companies_analyzed"] == 10
    assert recon["estimated_annual_saas_rent_replaced_gbp"] > 30_000

    audit = audit_aureon_vs_software_companies()
    assert audit["ok"] is True
    assert audit["after_parity_pct"] == 100.0
    assert audit["gaps_closed_count"] == 9
    assert audit["before_parity_count"] < audit["after_parity_count"]


def test_all_six_sovereign_enterprise_software_systems_live(tmp_path: Path) -> None:
    # 1. Double-entry ERP + UK VAT + accounting identity
    erp = erp_double_entry_ledger_report(state_dir=tmp_path)
    assert erp["ok"] is True
    assert erp["trial_balance_balanced"] is True
    assert erp["variance_gbp"] == 0.0
    assert erp["balance_sheet"]["accounting_identity_holds"] is True
    assert erp["unbalanced_journal_rejected"] is True

    # 2. Stripe-parity idempotency + proration + HMAC webhook
    bill = billing_subscriptions_engine_run(state_dir=tmp_path)
    assert bill["ok"] is True
    assert bill["duplicate_charge_prevented"] is True
    assert bill["prorated_upgrade_gbp"] == 200.0
    assert bill["webhook_hmac_verified"] is True

    # 3. Shopify atomic oversell block + Zendesk SLA routing
    com = commerce_and_sla_helpdesk_run(state_dir=tmp_path)
    assert com["ok"] is True
    assert com["oversell_atomically_blocked"] is True
    assert com["p1_ticket"]["routed_queue"] == "sre_incident"
    assert com["p3_ticket"]["routed_queue"] == "billing_finance"

    # 4. Jira/Linear sprints + dependency cycle check + Slack messaging
    ag = agile_sprint_and_team_hub_run(state_dir=tmp_path)
    assert ag["ok"] is True and ag["sprint_metrics"]["completed_points"] == 13
    # Prove cycle detection catches circular blockers!
    ag_cyc = SovereignAgileSprintAndTeamHubEngine(tmp_path / "cyc.db")
    ag_cyc.upsert_issue("A", "S1", "Task A", 3, blocked_by="B")
    ag_cyc.upsert_issue("B", "S1", "Task B", 3, blocked_by="A")
    assert ag_cyc.sprint_metrics_and_cycle_check("S1")["dependency_cycle_detected"] is True

    # 5 & 6. Okta/Workday live HTTP RBAC (403 fail-closed) + Audit Chain + UK PAYE + Datadog/Sentry APM
    iam = iam_rbac_and_uk_payroll_run(state_dir=tmp_path)
    assert iam["ok"] is True
    assert iam["rbac_viewer_403_enforced"] is True
    assert iam["audit_chain_verified"]["ok"] is True
    assert iam["uk_payslip_72k"]["monthly_net_pay_gbp"] > 4000.0

    apm = observability_apm_snapshot(state_dir=tmp_path)
    assert apm["ok"] is True and apm["total_spans"] >= 3
    assert apm["grouped_error_issues"][0]["occurrences"] == 2

    # UK PAYE Personal Allowance taper check (> £100k)
    ps_120k = SovereignIAMAndHRISPayrollEngine.calculate_uk_monthly_payslip(120000.0)
    assert ps_120k["monthly_net_pay_gbp"] < ps_120k["monthly_gross_gbp"]


def test_software_parity_toolbox_borg_and_cli_routing(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in (
        "scan_software_companies_live",
        "audit_aureon_vs_software_companies",
        "erp_double_entry_ledger_report",
        "billing_subscriptions_engine_run",
        "commerce_and_sla_helpdesk_run",
        "agile_sprint_and_team_hub_run",
        "observability_apm_snapshot",
        "iam_rbac_and_uk_payroll_run",
        "run_full_software_company_parity_benchmark",
    ):
        assert name in tb._entries

    b_res = BorgReplicatorEngine.assimilate_software_parity_report(
        {"companies_analyzed": 10, "annual_saas_rent_replaced_gbp": 47480, "after_parity_pct": 100.0, "live_proofs_passed": 6, "live_proofs_total": 6},
        vault_path=tmp_path / "sw_parity.jsonl",
    )
    assert b_res["ok"] is True and b_res["mycelia_folded"] is True
    assert BorgReplicatorEngine.recall_software_parity_reports(vault_path=tmp_path / "sw_parity.jsonl")["total_in_vault"] == 1

    d_sw = try_autonomous_cli_dispatch("benchmark against other software companies", engine=None)
    assert d_sw is not None and d_sw["ok"] is True and d_sw["mode"] == "software_company_parity_audit"

    d_pay = try_autonomous_cli_dispatch("calculate uk payroll for 60000", engine=None)
    assert d_pay is not None and d_pay["ok"] is True and d_pay["mode"] == "sovereign_uk_payroll_calc"
