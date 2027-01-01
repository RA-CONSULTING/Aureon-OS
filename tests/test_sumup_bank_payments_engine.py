#!/usr/bin/env python3
"""Tests for Aureon Sovereign SumUp Business Banking, UK VAT Invoicing & Cash-Energy Engine."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.integrations.sumup_bank_payments_engine import (
    SovereignSumUpOperationsLedger,
    create_sumup_invoice_and_payment_link,
    reconcile_sumup_to_frs102_ledger,
    run_sovereign_sumup_banking_suite,
    stage_outgoing_payment_or_refund_request,
    sumup_vault_readiness,
    sync_sumup_live_account,
)
from aureon.intelligence.autonomous_cli_dispatcher import _SUMUP_BANKING_RE, try_autonomous_cli_dispatch
from aureon.intelligence.interactive_build_interviewer import should_start_build_interview
from aureon.intelligence.sovereign_agent_ecosystem import _classify_tool_to_squad, audit_full_arsenal_coverage


def test_sumup_vault_readiness_exposes_zero_secrets() -> None:
    st = sumup_vault_readiness()
    assert st["ok"] is True
    assert st["service"] == "sumup_bank_api"
    assert st["secrets_exposed"] is False
    assert "sup_sk_" not in str(st)


def test_sumup_offline_sync_and_uk_frs102_reconciliation(tmp_path: Path) -> None:
    sync = sync_sumup_live_account(allow_live=False)
    assert sync["ok"] is True
    assert sync["secrets_exposed"] is False
    assert sync["merchant_profile"]["currency"] == "GBP"
    assert sync["payouts_summary"]["net_deposited_gbp"] == 22.88

    frs = reconcile_sumup_to_frs102_ledger(sync, out_dir=tmp_path)
    assert frs["ok"] is True
    assert frs["forensic_verdict"] == "FORENSIC_LEDGER_CLEAN"
    assert frs["forensic_variance_gbp"] == 0.0
    assert frs["balance_sheet_balanced"] is True
    assert frs["bank_reconciled"] is True
    assert frs["reconciled_net_bank_cash_gbp"] == 22.88


def test_uk_vat_invoice_payment_link_and_zero_trust_spend_gates(tmp_path: Path) -> None:
    inv = create_sumup_invoice_and_payment_link(
        customer_name="Belfast Precision Ltd",
        customer_email="finance@example.co.uk",
        description="Aureon Private AI Suite License",
        net_amount_gbp=1000.00,
        vat_rate_pct=20.0,
        invoice_number="INV-TEST-001",
        allow_live_checkout=False,
        stage_gmail_draft=False,
        out_dir=tmp_path,
    )
    assert inv["ok"] is True
    assert inv["net_gbp"] == 1000.00
    assert inv["vat_gbp"] == 200.00
    assert inv["gross_gbp"] == 1200.00
    assert inv["hosted_checkout_url"].startswith("https://checkout.sumup.com/pay/")
    assert Path(inv["invoice_html_path"]).is_file()
    assert Path(inv["invoice_md_path"]).is_file()
    assert len(inv["record_sha256"]) == 64
    assert inv["external_emails_auto_sent"] == 0

    ok_v = stage_outgoing_payment_or_refund_request(
        request_type="VENDOR_PAYMENT",
        squad_id="S08_finance_erp_risk",
        cost_centre="DIV-05_FINANCE_OFFICE",
        payee_name="UK Hosting Supplier",
        reference="INV-HOST-1",
        amount_gbp=150.00,
        out_dir=tmp_path,
    )
    assert ok_v["ok"] is True
    assert ok_v["status"] == "PENDING_DIRECTOR_APPROVAL"
    assert ok_v["outgoing_payments_executed"] == 0
    assert ok_v["refunds_executed"] == 0

    blk_v = stage_outgoing_payment_or_refund_request(
        request_type="REFUND",
        squad_id="S09_brand_design_marketing",
        cost_centre="DIV-04_COMMERCIAL_GROWTH",
        payee_name="Huge Unapproved Spend",
        reference="OVER-BUDGET-1",
        amount_gbp=50000.00,
        out_dir=tmp_path,
    )
    assert blk_v["ok"] is False
    assert "BLOCKED" in blk_v["status"]
    assert blk_v["outgoing_payments_executed"] == 0

    ops = SovereignSumUpOperationsLedger(tmp_path / "sumup_invoices_and_payments.sqlite3").summary()
    assert ops["invoices_count"] == 1
    assert ops["pending_director_approvals"] == 1
    assert ops["blocked_over_budget"] == 1
    assert ops["executed_live_count"] == 0


def test_304_tools_zero_orphans_borg_and_cli_8ab(tmp_path: Path) -> None:
    tb = UnifiedToolbox()
    names = {t["name"] for t in tb.list_entries(include_vm=True)}
    expected = {
        "sumup_sync_live_account_and_payouts",
        "sumup_generate_invoice_and_payment_link",
        "sumup_stage_outgoing_payment_voucher",
        "run_sovereign_sumup_banking_suite",
    }
    assert expected.issubset(names)
    assert len(names) >= 304

    cov = audit_full_arsenal_coverage()
    assert cov["ok"] is True
    assert cov["total_tools_in_arsenal"] >= 304
    assert cov["unassigned_tools_count"] == 0
    assert cov["layers_covered"] == 7
    for tname in expected:
        assert _classify_tool_to_squad(tname, "intelligence_and_oss", []) == "S08_finance_erp_risk"

    vpath = tmp_path / "borg_sumup.jsonl"
    ass = BorgReplicatorEngine.assimilate_sumup_banking(
        {
            "run_id": "sumup_test_01",
            "merchant_code": "MSAGM9YS",
            "live_connected": True,
            "payouts_count": 633,
            "net_deposited_gbp": 2500.0,
            "frs102_clean": True,
            "live_checkout_verified": True,
            "qc_mean_score": 100.0,
        },
        vault_path=vpath,
    )
    assert ass["ok"] is True
    rec = BorgReplicatorEngine.recall_sumup_banking(limit=3, vault_path=vpath)
    assert rec["total_in_vault"] == 1
    assert rec["matches"][0]["merchant_code"] == "MSAGM9YS"
    assert rec["matches"][0]["secrets_exposed"] is False

    prompt = "integrate our SumUp business bank account API to generate invoices and earn cash energy"
    assert _SUMUP_BANKING_RE.search(prompt) is not None
    assert should_start_build_interview(prompt) is False

    rep = run_sovereign_sumup_banking_suite(
        allow_live=False,
        verify_live_checkout_roundtrip=True,
        send_director_briefing=False,
        capture_chrome=False,
        sync_to_obsidian=False,
        out_dir=tmp_path,
    )
    assert rep["ok"] is True
    assert rep["verdict"] == "SUMUP_BUSINESS_BANKING_AND_INVOICING_LIVE"
    assert rep["outgoing_payments_executed"] == 0
    assert rep["refunds_executed"] == 0
    assert rep["secrets_exposed"] is False
    assert Path(rep["telemetry_png"]).is_file()
    assert Path(rep["studio_ui"]["html_path"]).is_file()

    cli_res = try_autonomous_cli_dispatch(prompt, None, allow_network=False)
    assert cli_res is not None
    assert cli_res["ok"] is True
    assert cli_res["mode"] == "sovereign_sumup_banking_suite"
    assert "outgoing_payments_executed=0" in cli_res["reply"]
