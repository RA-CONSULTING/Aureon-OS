"""Tests for Aureon's Obsidian Connectome Vault Builder."""

from __future__ import annotations

import json
from pathlib import Path

from aureon.integrations.obsidian.connectome_vault_builder import (
    append_initiative_to_vault,
    build_connectome_vault,
    refresh_live_dashboard_note,
)
from aureon.integrations.obsidian.obsidian_bridge import ObsidianBridge


def test_build_connectome_vault_with_ast_wikilinks(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "state").mkdir(parents=True)
    mod_a = repo / "aureon" / "core" / "alpha_node.py"
    mod_b = repo / "aureon" / "decoders" / "beta_wave.py"
    mod_a.parent.mkdir(parents=True)
    mod_b.parent.mkdir(parents=True)

    mod_a.write_text(
        '"""Alpha core node."""\nfrom aureon.decoders import beta_wave\nclass Alpha:\n    pass\ndef run_alpha():\n    return beta_wave\n',
        encoding="utf-8",
    )
    mod_b.write_text(
        '"""Beta decoder."""\ndef decode_wave(x):\n    return x\n',
        encoding="utf-8",
    )
    (repo / "state" / "organism_connectome.json").write_text(
        json.dumps(
            {
                "saved_at": 1.0,
                "records": {
                    "aureon.core.alpha_node": {"status": "woven", "felt_via": "live_runtime_import"},
                    "aureon.decoders.beta_wave": {"status": "woven", "felt_via": "live_runtime_import"},
                },
            }
        ),
        encoding="utf-8",
    )
    (repo / "state" / "hnc_v2_gpnc_verification_receipt.json").write_text(
        json.dumps({"compression_ratio_vs_bf16": 9.1429}),
        encoding="utf-8",
    )
    (repo / "state" / "coding_agent_skill_base.json").write_text(
        json.dumps({"skills": [{"name": "wave_check", "status": "validated", "category": "wave", "description": "Check waves"}]}),
        encoding="utf-8",
    )

    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "Welcome.md").write_text("User welcome note", encoding="utf-8")

    out = build_connectome_vault(vault, repo_root=repo, full=True, merge_legacy=False)
    assert out["ok"] is True
    assert out["connectome_nodes"] == 2
    assert out["domains"] == 2
    assert out["modules_written"] == 2
    assert out["wikilink_edges"] == 1
    assert out["graph_seeded"] is True
    assert (vault / "Welcome.md").read_text(encoding="utf-8") == "User welcome note"

    for core_note in (
        "00_Aureon_Connectome_MOC.md",
        "01_Live_Organism_Dashboard.md",
        "02_HNC_LLM_v2_and_7B_Architecture.md",
        "03_Autonomous_Goals_and_Directives.md",
        "04_Validated_Skills_Index.md",
        "Domains/core.md",
        "Domains/decoders.md",
        "Connectome/core/aureon.core.alpha_node.md",
        "Connectome/decoders/aureon.decoders.beta_wave.md",
    ):
        assert (vault / core_note).is_file(), f"missing {core_note}"

    alpha_text = (vault / "Connectome/core/aureon.core.alpha_node.md").read_text(encoding="utf-8")
    assert "[[Connectome/decoders/aureon.decoders.beta_wave|aureon.decoders.beta_wave]]" in alpha_text
    assert "`Alpha`" in alpha_text
    assert "`run_alpha()`" in alpha_text

    skills_text = (vault / "04_Validated_Skills_Index.md").read_text(encoding="utf-8")
    assert "wave_check" in skills_text

    bridge = ObsidianBridge(vault_path=str(vault), prefer_filesystem=True)
    hits = bridge.search("beta_wave")
    assert hits

    dash = refresh_live_dashboard_note(vault, repo_root=repo)
    assert dash["ok"] is True

    assert append_initiative_to_vault("## Test Initiative\nDoing check.", vault_path=vault) is True
    assert "Test Initiative" in (vault / "03_Autonomous_Goals_and_Directives.md").read_text(encoding="utf-8")
