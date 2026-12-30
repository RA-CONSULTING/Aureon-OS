"""Verification tests for the Aureon Sovereign 32K Terminal UI Studio (`aureon/cli/terminal_ui.py`)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from rich.console import Console

from aureon.cli.flagship_cli import main as cli_main
from aureon.cli.flagship_cli import run_operational_repl
from aureon.cli.terminal_ui import (
    COMMAND_GROUPS,
    THEMES,
    SovereignPromptSession,
    _scan_safe_repo_paths,
    build_dashboard_renderable,
    collect_dashboard_telemetry,
    get_slash_completion_specs,
    get_ui_theme,
    list_ui_themes,
    render_borg_traversal_tree,
    render_command_palette,
    render_do_execution_tree,
    render_enhanced_turn_card,
    render_meter_bar,
    render_skill_dag_tree,
    render_studio_cockpit_banner,
)
from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM


def _make_record_console(width: int = 140) -> Console:
    return Console(file=io.StringIO(), width=width, record=True, force_terminal=True)


def test_themes_and_meter_bars() -> None:
    assert set(THEMES.keys()) == {"zorza", "emerald", "solar", "mono"}
    assert len(list_ui_themes()) == 4
    assert get_ui_theme("EMERALD").name == "emerald"
    assert get_ui_theme("nonexistent").name == "zorza"

    bar = render_meter_bar(16384, 32768, width=10)
    assert "50.0%" in bar.plain
    assert "█" in bar.plain


def test_cockpit_banner_palette_turn_cards_and_trees_render() -> None:
    con = _make_record_console(140)
    th = get_ui_theme("emerald")

    render_studio_cockpit_banner(
        con,
        active_backend="ollama",
        gpu={"available": True, "name": "RTX 5060", "vram_used_mib": "5400", "vram_total_mib": "8151"},
        gpnc_status={"fused_cuda_available": True},
        context_window=32768,
        packed_tokens=2048,
        session_id="ui-test",
        turn_count=3,
        pinned_files=["README.md"],
        simplices=56,
        replay_rows=66,
        gov_status={"constructive_capacity_unlocked": True, "hnc_field": {"aperture": "full", "evolution_flow": "expand"}},
        theme=th,
    )
    render_command_palette(con, theme=th)
    render_enhanced_turn_card(
        con,
        {
            "reply": "### Verified Output\nAll systems coherent.",
            "mode": "unified_flagship",
            "backend": "ollama",
            "context_meta": {"packed_tokens": 1240},
            "on_the_fly_receipt": {"word_count": 5, "sources_used": ["hnc_corpus"]},
            "tools_executed": ["self_governance_status"],
            "elapsed_ms": 340,
        },
        context_window=32768,
        theme=th,
    )
    render_enhanced_turn_card(
        con,
        {"reply": "Compact reply.", "mode": "compact_test", "elapsed_ms": 20},
        theme=th,
        compact=True,
    )
    render_do_execution_tree(
        con,
        {
            "ok": True,
            "steps_passed": 2,
            "steps_total": 2,
            "elapsed_ms": 95,
            "governance": {"may_act": True, "verdict": "APPROVED", "coherence_gate": {"aperture": "full"}},
            "steps_executed": [
                {"step": 1, "tool": "touch_module", "layer": "operator", "ok": True, "duration_ms": 30, "rationale": "Weave module"},
                {"step": 2, "tool": "ruff_check_file", "layer": "repo_and_quality", "ok": True, "duration_ms": 40, "rationale": "Lint module"},
            ],
        },
        theme=th,
    )
    render_borg_traversal_tree(
        con,
        {"ok": True, "action": "assimilated_and_executed", "elapsed_ms": 180, "traversal": ["wall", "self_governance", "execute"]},
        theme=th,
    )
    render_skill_dag_tree(
        con,
        {
            "skill": {"name": "skill_hnc_full_kernel_certification"},
            "level_label": "L3 WORKFLOW",
            "resolved_dependency_order": ["skill_hnc_wavepacket_audit", "skill_gpnc_rns_verifier", "skill_hnc_full_kernel_certification"],
        },
        theme=th,
    )

    rendered = con.export_text()
    assert "3 2 K   S O V E R E I G N   S T U D I O" in rendered
    assert "Command Palette" in rendered
    assert "SELF-GOVERNED" in rendered
    assert "Multi-Step Execution DAG" in rendered
    assert "Borg–Replicator Assimilation Pipeline" in rendered
    assert "Topological Dependency DAG" in rendered


def test_dashboard_and_palette_cli_commands(capsys: pytest.CaptureFixture[str]) -> None:
    rc_d = cli_main(["dashboard", "--json"])
    assert rc_d == 0
    dash_doc = json.loads(capsys.readouterr().out)
    assert dash_doc["schema"] == "aureon.cli_cockpit_dashboard.v1"
    assert dash_doc["self_governance"]["governance_mode"] == "self_governing"
    assert dash_doc["toolbox"]["total_tools_and_skills"] >= 110

    con = _make_record_console(140)
    con.print(build_dashboard_renderable(dash_doc, theme=get_ui_theme("solar")))
    dash_txt = con.export_text()
    assert "AUREON OS SOVEREIGN COCKPIT" in dash_txt
    assert "7-Layer Unified Toolbox" in dash_txt
    assert "The Heart Charter" in dash_txt

    rc_p = cli_main(["palette", "--json"])
    assert rc_p == 0
    pal_doc = json.loads(capsys.readouterr().out)
    assert len(pal_doc["themes"]) == 4
    assert len(pal_doc["groups"]) == len(COMMAND_GROUPS)


def test_autocomplete_catalog_and_safe_repo_paths_exclude_secrets() -> None:
    specs = dict(get_slash_completion_specs())
    for expected_cmd in ("/dashboard", "/govern", "/heart", "/theme", "/stream", "/compact", "/do", "/assimilate"):
        assert expected_cmd in specs

    safe_paths = _scan_safe_repo_paths(limit=120)
    assert "README.md" in safe_paths
    assert all(".env" not in p for p in safe_paths)


def test_repl_interactive_theme_compact_dashboard_and_turn(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from aureon.cli import flagship_cli

    monkeypatch.setattr(
        flagship_cli,
        "FlagshipSessionStore",
        lambda: flagship_cli.FlagshipSessionStore.__class__  # replaced below cleanly
    )
    from aureon.cli.session_store import FlagshipSessionStore

    monkeypatch.setattr(flagship_cli, "FlagshipSessionStore", lambda: FlagshipSessionStore(sessions_dir=tmp_path / "sessions"))

    engine = FlagshipAureonLLM(
        backend="inprocess",
        inprocess_generate_fn=lambda _msgs, _mx, _tp: "Coherent Studio reply verified.",
        allow_network=False,
        auto_crystallize=False,
    )
    con = _make_record_console(140)
    commands = iter(
        [
            "/theme emerald",
            "/stream off",
            "/compact on",
            "/palette",
            "hello studio",
            "/quit",
        ]
    )
    with patch("builtins.input", side_effect=lambda _prompt="": next(commands)):
        prompt_sess = SovereignPromptSession(history_path=tmp_path / "hist.txt")
        assert prompt_sess.enhanced_active is False
        rc = run_operational_repl(engine, console=con, session_id="tui-smoke", stream_mode=True)

    assert rc == 0
    out_txt = con.export_text()
    assert "Switched Studio theme -> `emerald`" in out_txt
    assert "Compact coding turn mode: ON" in out_txt
    assert "Coherent Studio reply verified." in out_txt
