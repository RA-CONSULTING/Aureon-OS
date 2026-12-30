"""Tests for UnifiedToolbox (7 Aureon-OS layers), OSS GitHub/HF Hub, SKILL.md standard, and AutonomousToolUseOrchestrator."""

from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch

from aureon.cli.flagship_cli import main
from aureon.cli.oss_hub import (
    OSS_ECOSYSTEM_CATALOG,
    adopt_oss_skill,
    discover_local_skill_mds,
    export_library_skill_to_skill_md,
    read_skill_md,
    ruff_lint_path,
)
from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
from aureon.cli.unified_toolbox import UnifiedToolbox


def test_new_operational_primitives_and_ruff_stage0_guard() -> None:
    from aureon.code_architect.primitives import PRIMITIVE_NAMES, get_safe_globals

    g = get_safe_globals()
    for name in ("github_search", "hf_search", "ruff_lint", "skill_md_read"):
        assert name in PRIMITIVE_NAMES
        assert callable(g[name])

    gh = g["github_search"](query="smolagents", allow_network=False)
    assert gh["ok"] is True
    assert gh["count"] >= 1

    hf = g["hf_search"](query="function calling", kind="datasets", allow_network=False)
    assert hf["ok"] is True
    assert hf["count"] >= 1

    rf = g["ruff_lint"]("aureon/cli/oss_hub.py")
    assert rf["ok"] is True
    assert "issue_count" in rf

    # Stage-0 credential boundary on ruff_lint
    rf_env = ruff_lint_path(".env")
    assert rf_env["ok"] is False
    assert rf_env["blocked"] is True

    sm = g["skill_md_read"]("")
    assert sm["ok"] is True
    assert sm["count"] >= 4


def test_unified_toolbox_unifies_all_seven_aureon_layers_and_exports_openai_schema() -> None:
    tb = UnifiedToolbox(include_vm=True, include_legacy_integrations=True)
    summary = tb.summary()

    assert summary["ok"] is True
    assert summary["total_tools_and_skills"] >= 80
    layers = summary["by_layer"]
    for expected_layer in (
        "operator",
        "office",
        "azyra",
        "vm_control",
        "repo_and_quality",
        "intelligence_and_oss",
        "skills",
    ):
        assert layers.get(expected_layer, 0) >= 1, f"missing layer {expected_layer}"

    # Verify relevance search ranks ruff + AST tools cleanly
    hits = tb.search_tools("ruff python lint ast outline", top_k=6)
    hit_names = [h["name"] for h in hits]
    assert "ruff_check_file" in hit_names
    assert "repo_ast_outline" in hit_names

    # OpenAI tool schema export
    schemas = tb.to_openai_tools(names=["ruff_check_file", "github_search_repos", "skill:skill_gpnc_rns_verifier"])
    assert len(schemas) == 3
    assert all(s["type"] == "function" and "parameters" in s["function"] for s in schemas)

    # Mutation guard fails closed when allow_mutations=False
    blocked_mut = tb.execute("write_repo_file", {"path": "tmp_x.py", "content": "x=1"}, allow_mutations=False)
    assert blocked_mut["ok"] is False
    assert blocked_mut["blocked"] is True

    # Unified dispatch runs both native tools and `skill:*` entries
    r_ast = tb.execute("repo_ast_outline", {"path": "aureon/cli/unified_toolbox.py"})
    assert r_ast["ok"] is True
    assert any(c["name"] == "UnifiedToolbox" for c in r_ast["result"]["classes"])

    r_sk = tb.execute("skill:skill_python_ruff_quality_gate", {"path": "aureon/cli/oss_hub.py"})
    assert r_sk["ok"] is True
    assert r_sk["result"]["return_value"]["ok"] is True


def test_skill_md_discovery_export_and_safe_local_adoption(tmp_path: Path) -> None:
    mds = discover_local_skill_mds()
    md_names = {s["name"] for s in mds}
    assert "aureon-flagship-cli" in md_names
    assert "aureon-os" in md_names or "aureon-harmonic-design-suite" in md_names

    read_doc = read_skill_md("aureon-flagship-cli")
    assert read_doc["ok"] is True
    assert "UnifiedToolbox" in read_doc["description"]
    assert "Aureon Flagship 32K CLI" in read_doc["body"]

    # Export an Aureon SkillLibrary skill to a portable agentskills.io SKILL.md bundle
    exp = export_library_skill_to_skill_md("skill_gpnc_rns_verifier", skills_root=tmp_path / "exported_skills")
    assert exp["ok"] is True
    assert Path(exp["skill_md_path"]).is_file()
    assert Path(exp["runner_script_path"]).is_file()
    assert "aureon_skill_name: skill_gpnc_rns_verifier" in Path(exp["skill_md_path"]).read_text(encoding="utf-8")

    # Adopt a local SKILL.md into an isolated SkillLibrary safely
    from aureon.cli.skill_engine import FlagshipSkillEngine
    from aureon.code_architect.skill_library import SkillLibrary

    iso_eng = FlagshipSkillEngine(library=SkillLibrary(storage_dir=tmp_path / "iso_skills"), thought_bus=None, auto_seed=False)
    src_dir = tmp_path / "community-fib-skill"
    src_dir.mkdir()
    (src_dir / "SKILL.md").write_text(
        "---\n"
        "name: community-fib-zones\n"
        "description: Calculate Fibonacci retracement levels and golden ratio harmonic zones.\n"
        "license: MIT\n"
        "---\n\n# Community Fibonacci Zones\nCompute retracement levels.\n",
        encoding="utf-8",
    )
    adopted = adopt_oss_skill(
        str(src_dir),
        skill_name="skill_oss_test_fib_zones",
        skills_root=tmp_path / "adopted_skills",
        skill_engine=iso_eng,
        allow_network=False,
    )
    assert adopted["ok"] is True
    assert Path(adopted["adopted_skill_md"]).is_file()
    assert adopted["forged_skill"]["dry_run"]["ok"] is True


def test_autonomous_multi_step_tool_use_orchestrator_chains_tools_and_skills() -> None:
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=True)
    orch = AutonomousToolUseOrchestrator(toolbox=tb)

    res = orch.run(
        "Outline aureon/cli/repo_ops.py, run ruff lint on it, check SKILL.md packages, and certify the HNC kernel",
        max_steps=5,
        allow_mutations=False,
        allow_network=False,
        synthesize_with_llm=False,
    )
    assert res["ok"] is True
    assert res["steps_total"] == 4
    assert res["steps_passed"] == 4
    tools_ran = [s["tool"] for s in res["steps_executed"]]
    assert "repo_ast_outline" in tools_ran
    assert "ruff_check_file" in tools_ran
    assert "skill_md_list" in tools_ran
    assert "skill:skill_hnc_full_kernel_certification" in tools_ran
    assert "Autonomous Multi-Step Execution Report (4/4 steps verified)" in res["summary_markdown"]


def test_cli_tools_hub_and_do_subcommands_json() -> None:
    # 1. `aureon tools list --json`
    b1 = io.StringIO()
    with patch("sys.stdout", b1):
        rc1 = main(["tools", "list", "--json"])
    assert rc1 == 0
    d1 = json.loads(b1.getvalue())
    assert d1["ok"] is True
    assert d1["summary"]["total_tools_and_skills"] >= 80

    # 2. `aureon hub catalog --json` + `aureon hub skills --json`
    b2 = io.StringIO()
    with patch("sys.stdout", b2):
        rc2 = main(["hub", "catalog", "--json"])
    assert rc2 == 0
    d2 = json.loads(b2.getvalue())
    assert d2["count"] == len(OSS_ECOSYSTEM_CATALOG)

    b3 = io.StringIO()
    with patch("sys.stdout", b3):
        rc3 = main(["hub", "skills", "--json"])
    assert rc3 == 0
    d3 = json.loads(b3.getvalue())
    assert d3["count"] >= 4

    # 3. `aureon do --no-llm --json`
    b4 = io.StringIO()
    with patch("sys.stdout", b4):
        rc4 = main(["do", "--no-llm", "--json", "Outline aureon/cli/oss_hub.py and run ruff lint on it"])
    assert rc4 == 0
    d4 = json.loads(b4.getvalue())
    assert d4["ok"] is True
    assert d4["steps_passed"] == 2
