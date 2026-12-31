"""Comprehensive tests for the Aureon Operational Flagship CLI (`aureon/cli`)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch

from aureon.cli.context_loader import expand_prompt_attachments, is_sensitive_path, load_safe_context_file
from aureon.cli.flagship_cli import _normalize_argv, build_cli_parser, main, run_doctor
from aureon.cli.session_store import FlagshipSessionStore
from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM


def test_context_loader_expands_at_mentions_and_blocks_secrets(tmp_path: Path) -> None:
    sample_py = tmp_path / "sample_kernel.py"
    sample_py.write_text("def double_val(x: int) -> int:\n    return x * 2\n", encoding="utf-8")
    env_file = tmp_path / ".env"
    env_file.write_text("KRAKEN_API_SECRET=topsecret123\n", encoding="utf-8")

    is_sens, reason = is_sensitive_path(env_file)
    assert is_sens is True
    assert "secret_file_blocked" in reason

    blocked_load = load_safe_context_file(".env", base_dir=tmp_path)
    assert blocked_load["ok"] is False
    assert blocked_load["blocked"] is True

    expanded, receipts = expand_prompt_attachments(
        "Explain @sample_kernel.py and check edge cases",
        base_dir=tmp_path,
    )
    assert len(receipts) == 1
    assert receipts[0]["ok"] is True
    assert "def double_val" in expanded
    assert "User Request:" in expanded

    # Attempting to @-mention .env triggers fail-closed refusal without reading secret contents
    blocked_prompt, b_rec = expand_prompt_attachments("Read @.env now", base_dir=tmp_path)
    assert "topsecret123" not in blocked_prompt
    assert b_rec[0]["blocked"] is True


def test_session_store_persistence_and_markdown_export(tmp_path: Path) -> None:
    store = FlagshipSessionStore(sessions_dir=tmp_path / "sessions")
    history = [
        {"role": "user", "content": "whats your name"},
        {"role": "assistant", "content": "My name is Aureon."},
    ]
    receipts = [
        {
            "mode": "sovereign_identity",
            "backend": "ollama",
            "packed_tokens": 146,
            "words": 4,
            "sources_used": ["hnc_corpus"],
            "elapsed_ms": 420,
        }
    ]
    saved = store.save("alpha-lab", history, pinned_files=["README.md"], turn_receipts=receipts)
    assert saved.is_file()

    loaded = store.load("alpha-lab")
    assert loaded["exists"] is True
    assert loaded["turn_count"] == 1
    assert loaded["pinned_files"] == ["README.md"]

    listed = store.list_sessions()
    assert len(listed) == 1
    assert listed[0]["session_id"] == "alpha-lab"

    md_path = tmp_path / "transcript.md"
    store.export_markdown(md_path, session_id="alpha-lab", history=history, turn_receipts=receipts)
    md_txt = md_path.read_text(encoding="utf-8")
    assert "Aureon Flagship 32K Session Transcript" in md_txt
    assert "My name is Aureon." in md_txt
    assert "sovereign_identity" in md_txt


def test_cli_argv_normalization_handles_bare_prompts_subcommands_and_legacy_flags() -> None:
    assert _normalize_argv(["hello world"]) == ["ask", "hello world"]
    assert _normalize_argv(["--json", "whats your name"]) == ["ask", "--json", "whats your name"]
    assert _normalize_argv(["doctor", "--json"]) == ["doctor", "--json"]
    assert _normalize_argv(["code", "write binary search"]) == ["code", "write binary search"]
    assert _normalize_argv(["--repl"]) == ["--repl"]
    assert _normalize_argv(["--serve", "--port", "11436"]) == ["--serve", "--port", "11436"]

    parser = build_cli_parser()
    parsed = parser.parse_args(_normalize_argv(["--max-tokens", "512", "explain Ogham32"]))
    assert parsed.subcommand == "ask"
    assert parsed.max_tokens == 512
    assert parsed.prompt == ["explain", "Ogham32"] if len(parsed.prompt) == 2 else parsed.prompt == ["explain Ogham32"]


def test_doctor_and_physics_cli_subcommands_json() -> None:
    engine = FlagshipAureonLLM(
        backend="inprocess",
        inprocess_generate_fn=lambda msgs, mx, tp: "Aureon Flagship ready.",
        allow_network=False,
    )
    rep = run_doctor(engine)
    assert rep["schema"] == "aureon.flagship_cli_doctor.v1"
    assert rep["total"] == 10
    assert rep["passed"] >= 8
    assert rep["external_llm_required"] is False

    buf = io.StringIO()
    with patch("sys.stdout", buf):
        rc = main(["physics", "--json", "Compute Lorentz factor for a proton moving at v = 0.99c"])
    assert rc == 0
    phys_doc = json.loads(buf.getvalue())
    assert phys_doc["domain"] == "special_relativity"
    assert phys_doc["verified"] is True
    assert phys_doc["gamma"] > 7.0


def test_ask_does_not_block_on_non_tty_open_stdin() -> None:
    class UnclosedNonTtyPipe:
        def isatty(self) -> bool:
            return False

        def fileno(self) -> int:
            raise OSError("synthetic pipe")

        def read(self) -> str:
            raise AssertionError("sys.stdin.read() must not block when prompt args are given without --stdin")

    from aureon.cli.flagship_cli import _read_piped_stdin_if_any

    with patch("sys.stdin", UnclosedNonTtyPipe()):
        assert _read_piped_stdin_if_any(explicit_stdin=False, has_prompt=True) == ""


def test_sovereign_operational_primitives_execute_and_block_secrets() -> None:
    from aureon.code_architect.primitives import (
        PRIMITIVE_NAMES,
        SOVEREIGN_OPERATIONAL_PRIMITIVE_NAMES,
        get_safe_globals,
    )

    g = get_safe_globals()
    for pname in SOVEREIGN_OPERATIONAL_PRIMITIVE_NAMES:
        assert pname in PRIMITIVE_NAMES
        assert callable(g[pname])

    og = g["ogham32_encode"]("Aureon Flagship 32K Ogham32 lossless probe")
    assert og["ok"] is True
    assert og["lossless_roundtrip"] is True
    assert og["swar_roundtrip"] is True

    gp = g["gpnc_probe"](dim=32, seed=7)
    assert gp["ok"] is True
    assert gp["bits_per_param"] == 1.75
    assert gp["rns_p8_max_abs_error"] == 0
    assert gp["baker_min_spectral_gap"] > 0.01

    oc = g["ocdm_probe"](snr_db=0.0, seed=42)
    assert oc["ok"] is True
    assert oc["noiseless_max_err"] < 1e-12

    ph = g["physics_solve"]("Compute Lorentz factor for a proton at v = 0.99c")
    assert ph["ok"] is True
    assert ph["verified"] is True

    ro = g["repo_outline"]("aureon/cli/flagship_cli.py")
    assert ro["ok"] is True
    assert ro["function_count"] >= 4

    blocked = g["repo_outline"](".env")
    assert blocked["ok"] is False
    assert blocked["blocked"] is True

    snap = g["organism_snapshot"]()
    assert "coherence_gamma" in snap
    assert "connectome_nodes" in snap


def test_flagship_skill_engine_l1_to_l4_dag_forging_and_workflow_composition(tmp_path: Path) -> None:
    from aureon.cli.skill_engine import CORE_OPERATIONAL_SKILLS, FlagshipSkillEngine
    from aureon.code_architect.skill_library import SkillLibrary

    lib = SkillLibrary(storage_dir=tmp_path / "skills")
    sk_eng = FlagshipSkillEngine(library=lib, thought_bus=None)

    listing = sk_eng.list_skills()
    assert listing["total_in_library"] == len(CORE_OPERATIONAL_SKILLS)
    assert listing["total_in_library"] >= 16
    assert listing["has_cycles"] is False

    # Execute L3 multi-skill DAG (`skill_hnc_full_kernel_certification`)
    cert = sk_eng.execute_skill("skill_hnc_full_kernel_certification", params={"dim": 32})
    assert cert["ok"] is True
    assert cert["return_value"]["ok"] is True
    assert cert["return_value"]["stages_passed"] == 3
    assert len(cert["dependency_chain"]) == 4

    # Execute L4 executive role (`skill_sovereign_chief_architect`)
    role_out = sk_eng.execute_skill("skill_sovereign_chief_architect", params={"dim": 32})
    assert role_out["ok"] is True
    assert role_out["return_value"]["ok"] is True

    # Forge a dynamic skill through an injected FlagshipAureonLLM (verifies import-stripping + AST gate + dry-run)
    fake_llm = FlagshipAureonLLM(
        backend="inprocess",
        inprocess_generate_fn=lambda msgs, mx, tp: (
            "```python\n"
            "import math\n"
            "def custom_fn(**kwargs):\n"
            "    xs = [float(v) for v in kwargs.get('values', [3.0, 4.0])]\n"
            "    norm = math.sqrt(sum(v * v for v in xs))\n"
            "    og = ogham32_encode('harmonic_norm')\n"
            "    return {'ok': bool(og.get('ok')), 'l2_norm': round(norm, 4)}\n"
            "```"
        ),
        allow_network=False,
        auto_crystallize=False,
    )
    forged = sk_eng.forge_skill(
        "Compute Euclidean L2 vector norm and Ogham32 tag",
        name="skill_vector_harmonic_norm",
        sample_params={"values": [3.0, 4.0]},
        engine=fake_llm,
    )
    assert forged["ok"] is True
    assert forged["skill_name"] == "skill_vector_harmonic_norm"
    assert forged["synthesized_via"].startswith("flagship_7b:")
    assert forged["dry_run"]["return_value"]["l2_norm"] == 5.0

    # Compose a brand-new L3 workflow chaining forged skill + latency profiler
    composed = sk_eng.compose_workflow_skill(
        "norm_and_latency_pipeline",
        ["skill_vector_harmonic_norm", "skill_log_latency_profiler"],
        params={"values": [6.0, 8.0], "samples_ms": [10.0, 12.0, 15.0]},
    )
    assert composed["ok"] is True
    assert composed["workflow_name"] == "skill_wf_norm_and_latency_pipeline"
    assert composed["execution"]["return_value"]["steps_passed"] == 2

    # Batch verification across all skills in library
    scorecard = sk_eng.test_all_skills()
    assert scorecard["ok"] is True
    assert scorecard["operational_passed"] == scorecard["operational_executed"]


def test_cli_run_skills_and_repo_subcommands_json() -> None:
    # 1. `aureon run skill_gpnc_rns_verifier --args '{"dim":32}' --json`
    buf = io.StringIO()
    with patch("sys.stdout", buf):
        rc = main(["run", "skill_gpnc_rns_verifier", "--args", '{"dim": 32}', "--json"])
    assert rc == 0
    run_doc = json.loads(buf.getvalue())
    assert run_doc["ok"] is True
    assert run_doc["return_value"]["invariants"]["rns_zero_error"] is True

    # 2. `aureon skills inspect skill_hnc_full_kernel_certification --json`
    buf2 = io.StringIO()
    with patch("sys.stdout", buf2):
        rc2 = main(["skills", "inspect", "skill_hnc_full_kernel_certification", "--json"])
    assert rc2 == 0
    insp = json.loads(buf2.getvalue())
    assert insp["ok"] is True
    assert insp["static_safe"] is True
    assert "skill_gpnc_rns_verifier" in insp["resolved_dependency_order"]

    # 3. `aureon repo outline aureon/cli/skill_engine.py --json` + Stage-0 `.env` block
    buf3 = io.StringIO()
    with patch("sys.stdout", buf3):
        rc3 = main(["repo", "outline", "aureon/cli/skill_engine.py", "--json"])
    assert rc3 == 0
    out_doc = json.loads(buf3.getvalue())
    assert out_doc["ok"] is True
    assert any(c["name"] == "FlagshipSkillEngine" for c in out_doc["classes"])

    buf4 = io.StringIO()
    with patch("sys.stdout", buf4):
        rc4 = main(["repo", "outline", ".env", "--json"])
    assert rc4 == 1
    blk_doc = json.loads(buf4.getvalue())
    assert blk_doc["ok"] is False
    assert blk_doc["blocked"] is True


def test_parse_optional_json_args_handles_powershell_stripped_quotes_and_kv() -> None:
    from aureon.cli.flagship_cli import _parse_optional_json_args

    assert _parse_optional_json_args("") == {}
    assert _parse_optional_json_args('{"dim": 64}') == {"dim": 64}
    # Windows PowerShell 5.1 -> cmd.exe strips inner double quotes (`{dim: 64, high: 200.0, active: true}`)
    assert _parse_optional_json_args("{dim: 64, high: 200.0, active: true, mode: fast}") == {
        "dim": 64,
        "high": 200.0,
        "active": True,
        "mode": "fast",
    }
    # Ergonomic key=val shorthand
    assert _parse_optional_json_args("high=200.5,low=100,dim=64,allow_network=false") == {
        "high": 200.5,
        "low": 100,
        "dim": 64,
        "allow_network": False,
    }


def test_do_orchestrator_routes_shooter_game_and_weather_cleanly() -> None:
    from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator

    orch = AutonomousToolUseOrchestrator()

    # 1. `/do build be a simple shotter game` must route to coding_organism_solve, NEVER HNC coherence probe
    res = orch.run(
        "build be a simple shotter game",
        allow_network=False,
        synthesize_with_llm=False,
    )
    assert res["ok"] is True
    assert res["steps_total"] == 1
    step0 = res["steps_executed"][0]
    assert step0["tool"] == "coding_organism_solve"
    assert "SpaceShooterGame" in res["summary_markdown"]
    assert "```python" in res["summary_markdown"]
    assert "skill_probe_hnc_coherence_stability" not in res["summary_markdown"]

    # 2. Dry-run weather goal routes cleanly to world_pull_thread
    wx_plan = orch.plan_steps("check the weather today in belfast", allow_network=False)
    assert wx_plan and wx_plan[0]["tool"] == "world_pull_thread"


def test_windows_prompt_session_disables_buggy_bottom_toolbar_by_default(monkeypatch) -> None:
    import aureon.cli.terminal_ui as tui

    captured: dict = {}

    class _FakePT:
        def prompt(self, msg, **kwargs):
            captured["msg"] = msg
            captured["kwargs"] = kwargs
            return "hello"

    sess = tui.SovereignPromptSession.__new__(tui.SovereignPromptSession)
    sess._pt_session = _FakePT()
    sess._pt_html_cls = lambda s: s
    sess._pt_style_cls = type("S", (), {"from_dict": staticmethod(lambda d: d)})
    monkeypatch.setattr(tui.os, "name", "nt")
    monkeypatch.delenv("AUREON_BOTTOM_TOOLBAR", raising=False)
    monkeypatch.setattr(tui.SovereignPromptSession, "enhanced_active", property(lambda self: True))

    out = sess.prompt(
        session_id="default",
        turn_count=3,
        packed_tokens=512,
        context_window=32768,
        pinned_count=0,
        stream_mode=True,
        long_mode=False,
        compact_mode=False,
        theme=tui.get_ui_theme("zorza"),
    )
    assert out == "hello"
    assert captured["kwargs"].get("bottom_toolbar") is None
    assert "3t" in str(captured["msg"])


def test_cli_fix_subcommand_and_do_self_repair_pipeline_with_stage0_guards(tmp_path: Path) -> None:
    from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
    from aureon.cli.unified_toolbox import get_unified_toolbox

    # 1. `aureon fix <file.py> --apply --json` repairs multi-bug file in-place & preserves assertions
    buggy_p = tmp_path / "buggy_prod.py"
    buggy_p.write_text(
        "def prod_to(n: int) -> int:\n"
        "    res = 0\n"
        "    for i in range(1, n):\n"
        "        res *= i\n"
        "    return res\n\n"
        "assert prod_to(0) == 1\n"
        "assert prod_to(4) == 24\n",
        encoding="utf-8",
    )
    buf = io.StringIO()
    with patch("sys.stdout", buf):
        rc = main(["fix", str(buggy_p), "--apply", "--json"])
    assert rc == 0
    fix_doc = json.loads(buf.getvalue())
    assert fix_doc["ok"] is True
    assert fix_doc["applied"] is True
    assert fix_doc["test_pilot"]["tests_passed"] == 2
    repaired_disk = buggy_p.read_text(encoding="utf-8")
    assert "res = 1" in repaired_disk and "n + 1" in repaired_disk
    assert "assert prod_to(4) == 24" in repaired_disk

    # 2. Stage-0 `.env` protection on `aureon fix` and `self_repair_python_file`
    buf_env = io.StringIO()
    with patch("sys.stdout", buf_env):
        rc_env = main(["fix", ".env", "--json"])
    assert rc_env == 1
    assert json.loads(buf_env.getvalue()).get("blocked") is True

    tb = get_unified_toolbox()
    ro_block = tb.execute(
        "self_repair_python_file",
        {"path": "aureon/cli/session_store.py"},
        allow_mutations=False,
    )
    assert ro_block["ok"] is False and ro_block["blocked"] is True

    # 3. `AutonomousToolUseOrchestrator.plan_steps` decomposes compound Senior-Dev fix + ruff + pytest -k ticket
    orch = AutonomousToolUseOrchestrator(toolbox=tb)
    plan = orch.plan_steps(
        "fix aureon/cli/session_store.py, lint aureon/cli/session_store.py with ruff, "
        "and run pytest tests/test_flagship_cli.py -k test_cli_argv_normalization"
    )
    assert [s["tool"] for s in plan] == ["self_repair_python_file", "ruff_check_file", "pytest_run_targeted"]
    assert plan[2]["arguments"] == {
        "test_path": "tests/test_flagship_cli.py",
        "k": "test_cli_argv_normalization",
    }


def test_cli_repo_audit_and_orchestrator_routing() -> None:
    from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
    from aureon.cli.unified_toolbox import get_unified_toolbox

    # 1. `aureon repo audit aureon/cli --json` succeeds cleanly with 0 runtime bugs
    buf = io.StringIO()
    with patch("sys.stdout", buf):
        rc = main(["repo", "audit", "aureon/cli", "--json"])
    assert rc == 0
    doc = json.loads(buf.getvalue())
    assert doc["ok"] is True
    assert doc["clean"] is True
    assert doc["files_scanned"] > 0
    assert doc["total_issues"] == 0
    assert doc["syntax_errors"] == []
    assert doc["syntax_warnings"] == []

    # 2. Stage-0 `.env` protection on `aureon repo audit` and `repo_codebase_bug_audit`
    buf_env = io.StringIO()
    with patch("sys.stdout", buf_env):
        rc_env = main(["repo", "audit", ".env", "--json"])
    assert rc_env == 1
    env_doc = json.loads(buf_env.getvalue())
    assert env_doc["ok"] is False
    assert env_doc["blocked"] is True

    tb = get_unified_toolbox()
    tb_env = tb.execute("repo_codebase_bug_audit", {"scope": ".env"})
    assert tb_env["ok"] is False and tb_env.get("blocked") is True and tb_env["result"]["blocked"] is True

    tb_cli = tb.execute("repo_codebase_bug_audit", {"scope": "aureon/cli"})
    assert tb_cli["ok"] is True and tb_cli["result"]["clean"] is True and tb_cli["result"]["total_issues"] == 0

    # 3. `AutonomousToolUseOrchestrator.plan_steps` routes codebase audit goals to `repo_codebase_bug_audit`
    orch = AutonomousToolUseOrchestrator(toolbox=tb)
    plan = orch.plan_steps("audit codebase for runtime bugs")
    assert len(plan) >= 1
    assert plan[0]["tool"] == "repo_codebase_bug_audit"


def test_cli_production_selftest_wiring_and_anti_scramble() -> None:
    from aureon.cli.flagship_cli import KNOWN_SUBCOMMANDS, build_cli_parser
    from aureon.cli.production_selftest import has_scramble_or_deflection
    from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
    from aureon.cli.unified_toolbox import get_unified_toolbox
    from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM

    # 1. CLI subcommand & parser expose `selftest --quick --json`
    assert "selftest" in KNOWN_SUBCOMMANDS
    parsed = build_cli_parser().parse_args(["selftest", "--quick", "--json"])
    assert parsed.subcommand == "selftest" and parsed.quick is True and parsed.json is True

    # 2. `system_production_selftest` is registered & routed by AutonomousToolUseOrchestrator
    tb = get_unified_toolbox(refresh_skills=False)
    insp = tb.inspect("system_production_selftest")
    assert insp["ok"] is True and insp["effect"] == "read_only"

    orch = AutonomousToolUseOrchestrator(toolbox=tb)
    plan = orch.plan_steps("run quick production selftest")
    assert len(plan) == 1
    assert plan[0]["tool"] == "system_production_selftest"
    assert plan[0]["arguments"] == {"quick": True}

    # 3. Anti-scramble & anti-deflection detector catches known defects and accepts clean prose
    assert has_scramble_or_deflection("Define serendipity", "Srendipoyity is a great word")[0] is True
    assert has_scramble_or_deflection("Explain recursion to a 10 year old", "alarithtical problems:Youstart")[0] is True
    assert has_scramble_or_deflection("Run a codebase bug audit on aureon/cli", "I'm here and running locally on your PC.")[0] is True
    assert has_scramble_or_deflection("Define serendipity", "**serendipity**: fortunate accidental discovery.")[0] is False

    # 4. Flagship Mode A3 routes natural-language codebase audit directly to `repo_codebase_bug_audit`
    eng = FlagshipAureonLLM(allow_network=False)
    res_nl = eng.complete([{"role": "user", "content": "Run a codebase bug audit on aureon/cli"}], enable_on_the_fly=True)
    assert res_nl["ok"] is True
    assert res_nl["mode"] == "unified_flagship_frontier_orchestrator"
    assert "repo_codebase_bug_audit" in (res_nl.get("tools_executed") or [])
    assert has_scramble_or_deflection("Run a codebase bug audit on aureon/cli", res_nl["reply"])[0] is False







