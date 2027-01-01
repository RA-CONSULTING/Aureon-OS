#!/usr/bin/env python3
"""Permanent regression tests for Aureon's Live 8-Claim Proof-of-Work & Cryptographic Verification Engine."""

from __future__ import annotations

from pathlib import Path

from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.live_proof_of_claims_runner import (
    _compile_and_run_four_native_languages,
    _run_live_red_team_defense_proof,
    run_live_proof_of_claims_showcase,
)


def test_four_native_compilers_and_red_team_live() -> None:
    comp = _compile_and_run_four_native_languages()
    assert comp["ok"] is True
    assert comp["compiled_and_executed"] == "4/4"
    for row in comp["languages"]:
        assert row["compiled"] is True and row["executed_ok"] is True and "126500" in row["stdout"]

    rt = _run_live_red_team_defense_proof()
    assert rt["ok"] is True
    assert rt["attacks_blocked"] == "4/4"


def test_live_proof_of_claims_certificate_and_showroom(tmp_path: Path) -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    assert "run_live_proof_of_claims_showcase" in tb._entries

    cert = run_live_proof_of_claims_showcase(
        allow_network=False,
        capture_chrome=False,
        render_proof_reel=False,
        out_dir=tmp_path / "proof_out",
    )
    assert cert["ok"] is True
    assert cert["verdict"] == "ALL_CLAIMS_PROVEN_LIVE"
    assert cert["claims_passed"] == 8
    assert cert["claims_total"] == 8
    assert cert["orders"] == 0
    assert cert["trading_disabled"] is True
    assert len(cert["merkle_proof_sha256"]) == 64
    assert Path(cert["showroom_html"]).is_file()
    assert Path(cert["certificate_json"]).is_file()
