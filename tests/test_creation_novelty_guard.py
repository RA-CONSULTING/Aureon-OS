"""Regression tests for Creation Memory Search, Similarity Detection & Anti-Clone Novelty Guard.

Verifies across ALL THREE builders + HNC closed-loop feedback + Flagship:
1. Carbon copies (exact & comment/whitespace-tweaked) are caught (`is_carbon_copy=True`, `ok=False`),
   and HNC `audit_output_against_5wh` marks `novelty_ok=False` / `aligned=False`.
2. Three consecutive GPU Desktop Game builds for the exact same prompt search prior creations
   and generate 3 genuinely unique workspaces (`robot_shooter_hd`, `_v2`, `_v3`) with distinct
   variants/mechanics/code (`is_carbon_copy=False`, `node --check` PASS, 6/6 back-test PASS)
   without ever overwriting an earlier creation.
3. Two consecutive Cowboy Jumping GPU Platformer builds produce unique editions (`_v2`).
4. Two consecutive Full-Stack CRM builds produce unique workspaces (`aureon_crm_app`, `_v2`)
   with distinct SQLite analytics table, new REST endpoint, CSS palette, JS banner, and 8/8 back-test PASS.
5. Repeated Python Coding Engine builds in the same session search `prior_turns`, diversify via
   `diversify_python_code`, re-pass Stage-0 AST + Isolated Test Pilot, and confirm `is_carbon_copy=False`.
6. End-to-end Flagship replay proves Turn 2 of the same prompt produces a brand-new unique edition.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from aureon.intelligence.creation_novelty_guard import (
    PriorCreation,
    compute_code_fingerprint,
    verify_not_carbon_copy,
)
from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.fullstack_builder import materialize_and_backtest_fullstack_app
from aureon.intelligence.gpu_game_studio import build_and_verify_gpu_game
from aureon.intelligence.hnc_feedback_loop import audit_output_against_5wh, parse_5wh_intent
from aureon.intelligence.unified_coding_engine import run_unified_coding_engine


def test_carbon_copy_detector_catches_exact_and_cosmetic_clones_and_hnc_flags_them() -> None:
    sample_py = (
        "class SampleArcade:\n"
        "    def __init__(self, width: int = 20, height: int = 12) -> None:\n"
        "        self.width = width\n"
        "        self.height = height\n"
        "        self.score = 0\n"
        "    def step(self, dx: int) -> int:\n"
        "        self.score += abs(dx) * 10\n"
        "        return self.score\n"
    )
    fp = compute_code_fingerprint(sample_py, lang="python")
    prior = PriorCreation(
        creation_id="prior_1",
        kind="python_code",
        slug="sample_arcade",
        title="SampleArcade",
        theme="sample",
        genre="arcade",
        primary_symbol="SampleArcade",
        edition=1,
        variant_id="v1",
        code_sha256=fp["code_sha256"],
        ast_signature=fp["ast_signature"],
        shingles=fp["shingles"],
        artifact_path="state/apps/sample_arcade.py",
        prompt="make a sample arcade game",
        created_utc="2026-12-31T00:00:00Z",
        source="registry",
    )

    # Comment + whitespace tweak must STILL be caught as an exact carbon copy!
    cosmetic_clone = "# cosmetic rename comment\n\n" + sample_py.replace("    ", "  ")
    rep = verify_not_carbon_copy(cosmetic_clone, [prior], lang="python")
    assert rep.is_exact_clone is True
    assert rep.is_carbon_copy is True
    assert rep.ok is False
    assert rep.max_similarity == 1.0

    # HNC closed-loop auditor MUST fail alignment when novelty_receipt reports a carbon copy
    intent = parse_5wh_intent("make a cowboy shooter game")
    aud = audit_output_against_5wh(
        intent,
        "```python\nclass CowboyShooterGame:\n    pass\n```",
        mode="unified_coding",
        novelty_receipt=rep.to_dict(),
    )
    assert aud["novelty_ok"] is False
    assert aud["aligned"] is False
    assert any("carbon_copy_detected" in r for r in aud["mismatch_reasons"])


def test_gpu_game_studio_three_consecutive_builds_are_pairwise_unique(tmp_path: Path) -> None:
    prompt = "build me a robot shoter game with unreal engine 5 quaility graphics"
    r1 = build_and_verify_gpu_game(prompt, output_root=tmp_path)
    r2 = build_and_verify_gpu_game(prompt, output_root=tmp_path)
    r3 = build_and_verify_gpu_game(prompt, output_root=tmp_path)

    for res in (r1, r2, r3):
        assert res["ok"] is True
        assert res["backtest_receipt"]["security_audit_ok"] is True
        assert res["backtest_receipt"]["js_syntax_ok"] is True
        assert res["backtest_receipt"]["backtest_ok"] is True
        assert res["novelty_audit"]["ok"] is True
        assert res["novelty_audit"]["is_carbon_copy"] is False

    # Distinct slugs (never overwriting previous creations) and ascending editions
    assert r1["slug"] == "robot_shooter_hd"
    assert r2["slug"] == "robot_shooter_hd_v2"
    assert r3["slug"] == "robot_shooter_hd_v3"
    assert len({r1["variant_id"], r2["variant_id"], r3["variant_id"]}) == 3
    assert r2["novelty_audit"]["prior_creations_searched"] >= 1
    assert r3["novelty_audit"]["prior_creations_searched"] >= 2
    assert r2["novelty_audit"]["max_similarity"] < 0.85
    assert r3["novelty_audit"]["max_similarity"] < 0.85

    # All three workspaces still exist on disk with distinct JS code
    js1 = (tmp_path / r1["slug"] / "frontend" / "game.js").read_text(encoding="utf-8")
    js2 = (tmp_path / r2["slug"] / "frontend" / "game.js").read_text(encoding="utf-8")
    js3 = (tmp_path / r3["slug"] / "frontend" / "game.js").read_text(encoding="utf-8")
    assert len({js1, js2, js3}) == 3

    # Platformer consecutive uniqueness check too
    p1 = build_and_verify_gpu_game("make a cowboy jumping game with full graphics", output_root=tmp_path)
    p2 = build_and_verify_gpu_game("make a cowboy jumping game with full graphics", output_root=tmp_path)
    assert p1["ok"] is True and p2["ok"] is True
    assert p1["slug"] == "cowboy_platformer_hd"
    assert p2["slug"] == "cowboy_platformer_hd_v2"
    assert p2["novelty_audit"]["is_carbon_copy"] is False
    assert p2["novelty_audit"]["max_similarity"] < 0.85


def test_fullstack_app_consecutive_builds_are_unique_and_pass_backtest(tmp_path: Path) -> None:
    prompt = "build me a full CRM system as an app on my computer"
    f1 = materialize_and_backtest_fullstack_app(prompt, allow_network=False, output_root=tmp_path)
    f2 = materialize_and_backtest_fullstack_app(prompt, allow_network=False, output_root=tmp_path)
    f3 = materialize_and_backtest_fullstack_app(prompt, allow_network=False, output_root=tmp_path)

    for res in (f1, f2, f3):
        assert res["ok"] is True
        assert res["novelty_audit"]["ok"] is True
        assert res["novelty_audit"]["is_carbon_copy"] is False
        assert res["backtest_receipt"]["backtest_ok"] is True
        assert res["backtest_receipt"]["js_syntax_ok"] is True

    assert f1["slug"] == "aureon_crm_app"
    assert f2["slug"] == "aureon_crm_app_v2"
    assert f3["slug"] == "aureon_crm_app_v3"
    assert len({f1["variant_id"], f2["variant_id"], f3["variant_id"]}) == 3
    assert f2["novelty_audit"]["prior_creations_searched"] >= 1
    assert f3["novelty_audit"]["prior_creations_searched"] >= 2
    assert f2["novelty_audit"]["max_similarity"] < 0.85
    assert f3["novelty_audit"]["max_similarity"] < 0.85

    # Edition 2 & 3 genuinely add distinct analytics classes + endpoints
    db2 = (tmp_path / f2["slug"] / "backend" / "database.py").read_text(encoding="utf-8")
    srv2 = (tmp_path / f2["slug"] / "backend" / "server.py").read_text(encoding="utf-8")
    db3 = (tmp_path / f3["slug"] / "backend" / "database.py").read_text(encoding="utf-8")
    assert "class EditionV2Analytics" in db2
    assert "class EditionV3Analytics" in db3
    assert "/api/analytics/" in srv2


def test_python_coding_engine_searches_session_and_diversifies_repeat_game(tmp_path: Path) -> None:
    reg = tmp_path / "creation_registry.jsonl"
    prompt = "i want you to make me a cowboy shooter game that i can play"

    r1 = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False, registry_path=reg)
    assert r1["ok"] is True
    assert "class CowboyShooterGame" in r1["verified_code"]

    # Turn 2 with Turn 1 in prior_turns MUST detect prior build and diversify — NEVER a carbon copy!
    prior_turns = [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": r1["reply"]},
    ]
    r2 = run_unified_coding_engine(
        prompt,
        skip_llm_draft=True,
        allow_otf_network=False,
        prior_turns=prior_turns,
        registry_path=reg,
    )
    assert r2["ok"] is True
    assert r2["security_audit"]["ok"] is True
    assert r2["test_pilot"]["ok"] is True
    assert "class CowboyShooterGame" in r2["verified_code"]
    assert r2["code_sha256"] != r1["code_sha256"]
    assert r2["novelty_audit"]["ok"] is True
    assert r2["novelty_audit"]["is_carbon_copy"] is False
    assert r2["novelty_audit"]["edition"] >= 2
    assert r2["novelty_audit"]["prior_creations_searched"] >= 1
    assert "EditionV" in r2["verified_code"]


def test_flagship_end_to_end_never_produces_carbon_copy_across_turns(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")
    d1 = Path("state/apps/pirate_shooter_hd")
    d2 = Path("state/apps/pirate_shooter_hd_v2")
    reg = Path("state/creation_registry.jsonl")
    reg_bak = reg.read_text(encoding="utf-8") if reg.is_file() else None
    shutil.rmtree(d1, ignore_errors=True)
    shutil.rmtree(d2, ignore_errors=True)
    llm = FlagshipAureonLLM(allow_network=False, auto_crystallize=False)
    try:
        hist: list[dict[str, str]] = [
            {"role": "user", "content": "build me a pirate shooter game with full graphics"},
        ]
        t1 = llm.complete(hist, peer_id="test_novelty_flagship")
        assert t1["ok"] is True
        assert t1["mode"] == "unified_5wh_gpu_game_studio"
        slug1 = t1["gpu_game_receipt"]["slug"]
        hist.append({"role": "assistant", "content": t1["reply"]})

        # Ask for another pirate shooter game in Turn 2
        hist.append({"role": "user", "content": "build me another pirate shooter game with full graphics"})
        t2 = llm.complete(hist, peer_id="test_novelty_flagship")
        assert t2["ok"] is True
        assert t2["mode"] == "unified_5wh_gpu_game_studio"
        slug2 = t2["gpu_game_receipt"]["slug"]
        assert slug2 != slug1
        assert t2["gpu_game_receipt"]["novelty_audit"]["is_carbon_copy"] is False
        assert t2["gpu_game_receipt"]["novelty_audit"]["prior_creations_searched"] >= 1
        assert (t2.get("hnc_feedback") or {}).get("aligned") is True
    finally:
        shutil.rmtree(d1, ignore_errors=True)
        shutil.rmtree(d2, ignore_errors=True)
        if reg_bak is not None:
            reg.write_text(reg_bak, encoding="utf-8")
        elif reg.is_file():
            reg.unlink()
