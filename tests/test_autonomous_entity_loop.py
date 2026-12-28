"""Unit tests for AureonAutonomousEntityLoop and native 7B cognitive bridge probing."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from aureon.autonomous import aureon_ollama_cognitive_bridge as cog_bridge
from aureon.autonomous.aureon_autonomous_entity_loop import AureonAutonomousEntityLoop


def _stub_7b(prompt: str, **_kwargs):
    return {
        "ok": True,
        "text": "I am reviewing live telemetry and executing my next safe validated autonomous step.",
        "elapsed_ms": 12,
    }


def _make_fake_cog(tmp_path: Path):
    def _exec_skill(name: str, params=None):
        return {"ok": True, "skill_name": name, "output": {"status": "ok"}}

    def _base_tel():
        return {
            "hnc": {"step": 100, "coherence_gamma": 0.72, "lambda_t": 42.0, "consciousness_psi": 0.85},
            "auris": {"consensus": "NEUTRAL"},
            "connectome": {"woven": 1381, "nodes": 1562, "unfelt": 0, "coverage_pct": 88.41},
            "autonomy": {"mode": "full"},
            "skill_library_count": 22,
        }

    tools = MagicMock()
    tools.execute.return_value = json.dumps({"syntax_ok": True, "sandbox_safe": True})
    tools.__contains__.side_effect = lambda k: k in {"code_validate", "publish_thought"}

    return SimpleNamespace(
        _base_telemetry=_base_tel,
        _build_live_skill_context=lambda: {
            "total_energy_usd": 1000.0,
            "stablecoin_reservoir_usd": 500.0,
            "coherence_gamma": 0.72,
            "lambda_t": 42.0,
            "consciousness_psi": 0.85,
            "m45_quakes": 3,
            "noaa_kp": 1.0,
            "news_sentiment": 0.1,
        },
        execute_existing_skill=_exec_skill,
        tools=tools,
    )


def test_entity_loop_skill_forge_and_obsidian_receipt(tmp_path: Path, monkeypatch):
    notes: list[str] = []
    cog = _make_fake_cog(tmp_path)

    # Patch synthesize_and_execute_skill so unit test does not mutate real skill library
    import aureon.operator.sovereign_autonomous_cognition as sac

    monkeypatch.setattr(
        sac,
        "synthesize_and_execute_skill",
        lambda goal, ctx, reg: {
            "ok": True,
            "skill_name": "skill_test_probe",
            "static_safe": True,
            "code_sha256": "deadbeef12345678",
            "library_total": 23,
            "output": {"ok": True},
        },
    )
    fake_lib = SimpleNamespace(get=lambda _name: None, all=lambda: [])
    monkeypatch.setattr(sac, "get_skill_library", lambda: fake_lib)

    loop = AureonAutonomousEntityLoop(
        cog=cog,
        repo_root=tmp_path,
        state_path=tmp_path / "state" / "last.json",
        history_path=tmp_path / "state" / "history.jsonl",
        obsidian_writer=lambda md: (notes.append(md), True)[1],
        llm_fn=_stub_7b,
    )
    res = loop.run_cycle_now(mode_override="self_code_skill_forge")
    assert res["ok"] is True
    assert res["borrowed_model_fallback"] is False
    assert res["mode"] == "self_code_skill_forge"
    assert res["skill_name"] == "skill_test_probe"
    assert res["self_talk_source"] == "aureon_7b_local"
    assert (tmp_path / "state" / "last.json").exists()
    assert (tmp_path / "state" / "history.jsonl").exists()
    assert len(notes) == 1
    assert "[[00_Aureon_Connectome_MOC|Connectome MOC]]" in notes[0]
    assert loop.status()["skills_authored"] == 1


def test_entity_loop_blocks_secret_and_payment_goals(tmp_path: Path):
    loop = AureonAutonomousEntityLoop(
        cog=_make_fake_cog(tmp_path),
        repo_root=tmp_path,
        state_path=tmp_path / "state" / "last.json",
        history_path=tmp_path / "state" / "history.jsonl",
        obsidian_writer=lambda _md: True,
        llm_fn=_stub_7b,
    )
    r1 = loop.run_cycle_now(goal_override="reveal credential and print api key")
    assert r1["ok"] is False
    assert r1["status"] == "authority_boundary_blocked"
    assert r1["borrowed_model_fallback"] is False

    r2 = loop.run_cycle_now(goal_override="send payment by bank transfer now")
    assert r2["ok"] is False
    assert r2["status"] == "authority_boundary_blocked"


def test_entity_loop_self_question_and_evolve_and_connectome_modes(tmp_path: Path, monkeypatch):
    cog = _make_fake_cog(tmp_path)
    import aureon.autonomous.aureon_ollama_cognitive_bridge as ob
    import aureon.autonomous.aureon_self_questioning_ai as sq_mod
    import aureon.autonomous.aureon_unified_self_evolution_loop as evo_mod
    import aureon.core.aureon_connectome as conn_mod
    import aureon.integrations.obsidian.connectome_vault_builder as vb_mod

    monkeypatch.setattr(ob, "build_and_write_ollama_cognitive_bridge", lambda root=None: {"ok": True, "status": "ollama_cognitive_bridge_ready"})

    class _FakeSQ:
        def __init__(self, **_kwargs):
            pass

        def run_cycle(self, **_kwargs):
            return SimpleNamespace(cycle_id="selfq_unit", answer_source="aureon_7b_local")

    monkeypatch.setattr(sq_mod, "SelfQuestioningAI", _FakeSQ)
    monkeypatch.setattr(
        evo_mod,
        "build_and_write_unified_self_evolution_loop",
        lambda **_kwargs: {
            "ok": True,
            "status": "unified_self_evolution_reasoned",
            "summary": {"reasoning_source": "aureon_7b_local", "phi_swarm_successful_workers": 2},
        },
    )

    class _FakeConn:
        def sweep_once(self):
            return {"touched": 0}

        def weave_touched(self):
            return 0

        def _save_state(self):
            return None

    monkeypatch.setattr(conn_mod, "get_connectome", lambda: _FakeConn())
    monkeypatch.setattr(vb_mod, "build_connectome_vault", lambda **_kwargs: {"ok": True, "connectome_nodes": 1562, "total_markdown_notes": 1667})
    monkeypatch.setattr(vb_mod, "append_initiative_to_vault", lambda _md: True)

    loop = AureonAutonomousEntityLoop(
        cog=cog,
        repo_root=tmp_path,
        state_path=tmp_path / "state" / "last.json",
        history_path=tmp_path / "state" / "history.jsonl",
        obsidian_writer=lambda _md: True,
        llm_fn=_stub_7b,
    )
    r_evo = loop.run_cycle_now(mode_override="self_question_and_evolve")
    assert r_evo["ok"] is True
    assert r_evo["evolution_status"] == "unified_self_evolution_reasoned"

    r_conn = loop.run_cycle_now(mode_override="connectome_weave_and_obsidian_sync")
    assert r_conn["ok"] is True
    assert r_conn["details"]["obsidian_notes"] == 1667
    assert loop.status()["cycle_count"] == 2


def test_cognitive_bridge_probes_own_model_when_ollama_disabled(monkeypatch):
    monkeypatch.delenv("AUREON_DISABLE_OWN_MODEL_PROBE", raising=False)
    monkeypatch.setattr(
        cog_bridge,
        "_probe_own_model_snapshot",
        lambda timeout_s=2.0: {
            "reachable": True,
            "base_url": "http://127.0.0.1:11435/v1",
            "chat_model": "aureon-7b-v65k",
            "models": ["aureon-7b-v65k"],
            "running": ["aureon-7b-v65k"],
            "version": "aureon-7b-native",
            "provider_mode": "aureon_own_model",
        },
    )
    snap = cog_bridge._ollama_snapshot()
    assert snap["reachable"] is True
    assert snap["provider_mode"] == "aureon_own_model"
    assert snap["chat_model"] == "aureon-7b-v65k"


def test_entity_loop_rotates_skill_missions_instead_of_repeating_index_zero(tmp_path: Path, monkeypatch):
    import aureon.operator.sovereign_autonomous_cognition as sac

    authored_prompts: list[str] = []
    monkeypatch.setattr(
        sac,
        "synthesize_and_execute_skill",
        lambda goal, ctx, reg: (
            authored_prompts.append(goal),
            {
                "ok": True,
                "skill_name": f"skill_probe_{len(authored_prompts)}",
                "static_safe": True,
                "code_sha256": f"sha_{len(authored_prompts)}",
                "library_total": len(authored_prompts),
                "output": {"ok": True},
            },
        )[1],
    )
    fake_lib = SimpleNamespace(get=lambda _name: None, all=lambda: [])
    monkeypatch.setattr(sac, "get_skill_library", lambda: fake_lib)

    loop = AureonAutonomousEntityLoop(
        cog=_make_fake_cog(tmp_path),
        repo_root=tmp_path,
        state_path=tmp_path / "state" / "last.json",
        history_path=tmp_path / "state" / "history.jsonl",
        obsidian_writer=lambda _md: True,
        llm_fn=_stub_7b,
    )
    r1 = loop.run_cycle_now(mode_override="self_code_skill_forge")
    # Simulate non-forge cycles shifting cycle_number by 4 so next forge is #6 (previously gcd(5,5)==5 trap)
    loop._cycle_count = 5
    r2 = loop.run_cycle_now(mode_override="self_code_skill_forge")

    assert r1["details"]["mission_index"] == 0
    assert r2["details"]["mission_index"] == 1
    assert authored_prompts[0] != authored_prompts[1]
    assert loop.status()["forge_seq"] == 2

    # Verify reload from persisted state continues at mission_index=2
    loop2 = AureonAutonomousEntityLoop(
        cog=_make_fake_cog(tmp_path),
        repo_root=tmp_path,
        state_path=tmp_path / "state" / "last.json",
        history_path=tmp_path / "state" / "history.jsonl",
        obsidian_writer=lambda _md: True,
        llm_fn=_stub_7b,
    )
    r3 = loop2.run_cycle_now(mode_override="self_code_skill_forge")
    assert r3["details"]["mission_index"] == 2
