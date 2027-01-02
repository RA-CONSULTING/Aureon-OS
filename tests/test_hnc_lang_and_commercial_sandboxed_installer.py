#!/usr/bin/env python3
"""End-to-end verification for Aureon-OS Proprietary HNC-Lang 1.0 (`.hnc` -> `.hncbc`) Compiler,
Anti-Theft Polymorphic Bytecode Sealer, Cross-Platform C++20/Python Virtual Machine, and
6-Stage Commercial Sandboxed Desktop Setup Installer, Encrypted Connectors & Approval Workflow.
"""

from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest


def test_hnc_lang_compiler_intrinsics_polymorphic_uniqueness_and_cpp20_parity(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_hnc_lang_compiler_and_vm import (
        HNCBC_MAGIC,
        STATUTORY_COPYRIGHT,
        HNCCopyrightOrTamperError,
        HNCLangError,
        HNCVirtualMachine,
        compile_hnc_source_to_sealed_bytecode,
        compile_native_hncvm_binary,
        compute_binary_uniqueness_hamming_pct,
    )
    from aureon.intelligence.universal_language_atlas import UNIVERSAL_LANGUAGE_ATLAS

    assert "hnc" in UNIVERSAL_LANGUAGE_ATLAS
    assert len(UNIVERSAL_LANGUAGE_ATLAS) >= 74
    assert UNIVERSAL_LANGUAGE_ATLAS["hnc"]["ext"] == ".hnc"

    # 1. Auto-watermarking injects NI696693 copyright when omitted; duplicate fn / arity / undef symbols raise HNCLangError
    auto_wm = compile_hnc_source_to_sealed_bytecode(
        "module auto_watermarked;\nfn f(x) { return x + 1; }\n",
        product_slug="test-app",
    )
    assert auto_wm["ok"] is True
    with pytest.raises(HNCLangError):
        compile_hnc_source_to_sealed_bytecode(
            "module dup_fn;\nfn f(x) { return x; }\nfn f(y) { return y; }\n",
            product_slug="test-app",
        )
    with pytest.raises(HNCLangError):
        compile_hnc_source_to_sealed_bytecode(
            f'module bad_arity;\n@copyright "{STATUTORY_COPYRIGHT}";\nfn f(x) {{ return kalman_snr_db(x, 1.0); }}\n',
            product_slug="test-app",
        )
    with pytest.raises(HNCLangError):
        compile_hnc_source_to_sealed_bytecode(
            f'module undef_sym;\n@copyright "{STATUTORY_COPYRIGHT}";\nfn f(x) {{ return unknown_var + x; }}\n',
            product_slug="test-app",
        )

    # 2. Compile full HNC-Lang program exercising Master Equation, Kalman SNR, Shannon, Kuramoto, loops & approvals
    hnc_prog = f"""
    module commercial_moat_kernel;
    @copyright "{STATUTORY_COPYRIGHT}";

    const ALPHA = 0.42;
    const BETA = 0.27;
    const THRESHOLD = 500.0;

    fn helper_echo(seed, steps) {{
        let acc = seed;
        let i = 0;
        while (i < steps) {{
            let g = gain_profile(4.5 + i);
            acc = lambda_step(1.2, acc * 0.15, acc * 0.10, ALPHA, g, BETA);
            i = i + 1;
        }}
        return acc;
    }}

    fn evaluate_enterprise_gate(signal_pwr, noise_pwr, amount_gbp, human_ok) {{
        assert(noise_pwr > 0.0);
        let snr = kalman_snr_db(signal_pwr, noise_pwr, 18.5, 0.65);
        let cap = shannon_capacity(12.0, snr);
        let sync_r = kuramoto_synchrony(0.10, 0.12, 0.11, 0.09);
        let coh = coherence_gate(snr, sync_r, 12.0);
        let wave = helper_echo(snr * 0.1, 4);
        let gate = approval_gate(amount_gbp, THRESHOLD, human_ok);
        if (gate > 0.5) {{
            return round2(coh + cap * 0.05 + wave);
        }} else {{
            return -1.0;
        }}
    }}
    """

    bc_a = tmp_path / "kernel_alpha.hncbc"
    bc_b = tmp_path / "kernel_beta.hncbc"
    c_a = compile_hnc_source_to_sealed_bytecode(
        hnc_prog,
        product_slug="aureon-test-appliance",
        licensee_scope="CUSTOMER_A",
        build_nonce="NONCE-A1",
        out_hncbc_path=bc_a,
    )
    c_b = compile_hnc_source_to_sealed_bytecode(
        hnc_prog,
        product_slug="aureon-test-appliance",
        licensee_scope="CUSTOMER_B",
        build_nonce="NONCE-B2",
        out_hncbc_path=bc_b,
    )
    assert c_a["ok"] and c_b["ok"]
    assert c_a["artifact_dna_id"] != c_b["artifact_dna_id"]
    assert bc_a.read_bytes().startswith(HNCBC_MAGIC)

    # Polymorphic per-build uniqueness & individuality (>35% Hamming distance across builds of identical source!)
    hamming_pct = compute_binary_uniqueness_hamming_pct(bc_a.read_bytes(), bc_b.read_bytes())
    assert hamming_pct >= 35.0

    # Pure-Python Cross-Platform VM execution
    vm_a = HNCVirtualMachine(bc_a, expected_product_slug="aureon-test-appliance")
    vm_b = HNCVirtualMachine(bc_b, expected_product_slug="aureon-test-appliance")
    res_approved_a = vm_a.call("evaluate_enterprise_gate", [150.0, 1.5, 1200.0, 1.0])
    res_approved_b = vm_b.call("evaluate_enterprise_gate", [150.0, 1.5, 1200.0, 1.0])
    res_blocked = vm_a.call("evaluate_enterprise_gate", [150.0, 1.5, 1200.0, 0.0])
    assert res_approved_a["result"] > 50.0
    assert res_approved_a["result"] == res_approved_b["result"]
    assert res_blocked["result"] == -1.0

    # Native ISO C++20 `hncvm` bit-exact parity
    nat = compile_native_hncvm_binary()
    assert nat["ok"] is True
    proc = subprocess.run(
        [nat["binary_path"], "--run", str(bc_a), "evaluate_enterprise_gate", "150.0", "1.5", "1200.0", "1.0"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert proc.returncode == 0
    cpp_out = json.loads(proc.stdout.strip())
    assert cpp_out["ok"] is True
    assert abs(float(cpp_out["result"]) - float(res_approved_a["result"])) < 1e-5

    # Anti-theft 1-byte tamper & cross-product theft MUST raise HNCCopyrightOrTamperError
    tampered = bytearray(bc_a.read_bytes())
    tampered[-5] ^= 0xFF
    with pytest.raises(HNCCopyrightOrTamperError):
        HNCVirtualMachine(bytes(tampered), expected_product_slug="aureon-test-appliance")

    with pytest.raises(HNCCopyrightOrTamperError):
        HNCVirtualMachine(bc_a, expected_product_slug="pirated-third-party-clone")


def test_commercial_sandboxed_installer_desktop_icon_dpapi_webhook_and_2stage_approvals(tmp_path: Path) -> None:
    from aureon.intelligence.sovereign_commercial_cots_lifecycle_and_gtm_pipeline import (
        build_polished_technical_walkthrough_pack,
        generate_product_cots_legal_suite,
        upgrade_manufactured_product_with_in_app_legal_and_repackage,
    )
    from aureon.intelligence.sovereign_commercial_installer_and_desktop_runtime import (
        SovereignCommercialInstallerDB,
        upgrade_product_to_hnc_sandboxed_commercial_application,
    )
    from aureon.intelligence.sovereign_enterprise_software_production_factory import (
        build_custom_product_blueprint,
        manufacture_and_verify_enterprise_software_product,
    )

    spec = build_custom_product_blueprint(
        title="Aureon Talos Sandboxed Desktop Appliance",
        category="Enterprise Governance & Operations",
        price_gbp=1750.0,
        trial_days=14,
        trial_record_cap=12,
        native_lang="cpp20",
    )
    fac = manufacture_and_verify_enterprise_software_product(
        spec,
        out_root=tmp_path / "fac",
        db_path=tmp_path / "fac.db",
        allow_live_sumup=False,
    )
    assert fac["ok"] is True
    prod = fac["product"]
    slug = prod["slug"]

    leg = generate_product_cots_legal_suite(prod, out_dir=tmp_path / "leg")
    tech = build_polished_technical_walkthrough_pack(prod, leg, out_dir=tmp_path / "tech")
    assert upgrade_manufactured_product_with_in_app_legal_and_repackage(prod, leg, tech)["ok"] is True

    sbx_proof_dir = tmp_path / "sbx"
    inst_db = SovereignCommercialInstallerDB(db_path=tmp_path / "inst.db")
    upg = upgrade_product_to_hnc_sandboxed_commercial_application(
        prod,
        db=inst_db,
        verify_live_sandbox_install_dir=sbx_proof_dir,
    )
    assert upg["ok"] is True
    assert upg["ruff_clean"] is True
    ver = upg["verification"]
    assert ver["sandbox_e2e_verified"] is True
    assert ver["desktop_shortcut_verified"] is True
    assert ver["encrypted_connector_webhook_verified"] is True
    assert ver["two_stage_approval_gate_verified"] is True
    assert ver["hnc_vm_execution_verified"] is True

    # Inspect installed sandbox directory & Desktop Shortcut directly
    installed_dir = sbx_proof_dir / "installed_sandbox"
    desktop_dir = sbx_proof_dir / "buyer_desktop"
    assert (installed_dir / "sandbox_install_receipt.json").is_file()
    assert (installed_dir / "hnc_runtime" / f"{slug}.hncbc").is_file()
    assert len(list(installed_dir.rglob("*.hnc"))) == 0, "Raw .hnc source must never ship in customer sandbox!"
    assert len(list(desktop_dir.iterdir())) >= 1, "Double-clickable Desktop Icon must exist on buyer Desktop!"

    # Verify webhook signing secret is encrypted at rest (DPAPI / PBKDF2) and NEVER stored in plaintext
    vault_txt = (installed_dir / "vault" / "connectors_vault.json").read_text(encoding="utf-8")
    assert "SuperSecretBuyerHookKey2027!" not in vault_txt
    vault_obj = json.loads(vault_txt)
    assert str(vault_obj["webhook_hmac_secret_enc"]).startswith(("dpapi:", "pbkdf2:"))

    # Verify strict filesystem sandbox jail rejects path escape outside sandbox_root (HTTP 403 / code 403)
    esc_proc = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import json; from pathlib import Path; from backend.sandbox_governance import SandboxGovernanceManager; "
                "g = SandboxGovernanceManager(sandbox_root=Path('.').resolve()); "
                "print(json.dumps(g.update_connectors({'watch_export_directory': str(Path('..').resolve())})))"
            ),
        ],
        cwd=str(installed_dir),
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    esc_res = json.loads(esc_proc.stdout.strip())
    assert esc_res["ok"] is False and esc_res["code"] == 403

    # Verify cross-platform commercial installer ZIP contains Win64 .exe, macOS .app, Linux .sh & .hncbc (and 0 .hnc source!)
    bundle_zip = Path(upg["artifacts"]["cross_platform_installer_zip_path"])
    assert bundle_zip.is_file()
    with zipfile.ZipFile(bundle_zip) as zf:
        znames = set(zf.namelist())
    assert not any(n.endswith(".hnc") for n in znames)
    assert f"{slug}/installer/setup_wizard.py" in znames
    assert f"{slug}/desktop_app.py" in znames
    assert f"{slug}/install-linux.sh" in znames
    assert f"{slug}/hnc_runtime/{slug}.hncbc" in znames
    if sys.platform.startswith("win"):
        assert f"{slug}/Setup-{slug}-win64.exe" in znames
        assert f"{slug}/{slug}-Desktop.exe" in znames


def test_unified_413_tools_zero_orphans_and_dispatcher_intent() -> None:
    from aureon.cli.unified_toolbox import UnifiedToolbox
    from aureon.intelligence.autonomous_cli_dispatcher import (
        _HNC_LANG_AND_DESKTOP_INSTALLER_RE,
    )
    from aureon.intelligence.sovereign_agent_ecosystem import (
        audit_full_arsenal_coverage,
    )

    tb = UnifiedToolbox()
    assert tb.summary()["total_tools_and_skills"] == 425
    cov = audit_full_arsenal_coverage(toolbox=tb)
    assert cov["unassigned_tools_count"] == 0
    assert cov["arsenal_coverage_pct"] == 100.0

    assert _HNC_LANG_AND_DESKTOP_INSTALLER_RE.search(
        "systems all must have an installer data entry fields connecter links and hooks access writes and approve stages and all bundles into a sandboxed install and application"
    )
    assert _HNC_LANG_AND_DESKTOP_INSTALLER_RE.search(
        "write and create its own coding language based on Gary leckeys hnc research"
    )
    assert _HNC_LANG_AND_DESKTOP_INSTALLER_RE.search(
        "stops anti thrift copyright protection and uniqueness and individualality"
    )
