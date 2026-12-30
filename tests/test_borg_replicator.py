"""End-to-end verification tests for the Borg–Replicator On-The-Fly Skill Assimilation Engine."""

from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.flagship_cli import main
from aureon.cli.skill_engine import FlagshipSkillEngine
from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.code_architect.skill_library import SkillLibrary


def test_borg_replicator_7_check_hypothesis_proof_benchmark() -> None:
    borg = BorgReplicatorEngine()
    proof = borg.run_hypothesis_proof_benchmark(allow_network=False)

    assert proof["schema"] == "aureon.borg_replicator_hypothesis_proof.v1"
    assert proof["ok"] is True, json.dumps(proof, indent=2)
    assert proof["passed"] == 7
    assert proof["total"] == 7
    assert proof["hypothesis_verdict"] == "PROVEN_END_TO_END"


def test_borg_replicator_reduced_coherence_parks_network_but_completes_locally(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AUREON_ASSIMILATION_PATH", str(tmp_path / "ledger.jsonl"))
    lib = SkillLibrary(storage_dir=tmp_path / "skills")
    sk_eng = FlagshipSkillEngine(library=lib, thought_bus=None, auto_seed=True)
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False, skill_engine=sk_eng)
    borg = BorgReplicatorEngine(skill_engine=sk_eng, toolbox=tb, skills_md_root=tmp_path / "skills_md")

    # Gamma = 0.45 (< GAMMA_FULL 0.6) -> aperture == "reduced" -> network parked cleanly, local replication succeeds!
    res = borg.assimilate_and_execute(
        "Encode 'AAAABBBCCDAA' using run-length encoding and verify lossless round-trip",
        allow_network=True,
        gamma_override=0.45,
        advisory_open=True,
    )
    assert res["ok"] is True
    assert res["coherence_gate"]["aperture"] == "reduced"
    assert res["acquisition"]["network_permitted"] is False
    assert len(res["acquisition"]["parked_possibilities"]) >= 1
    assert res["assimilated_new_skill"] is True
    assert res["assimilation_gate"]["assimilated"] is True
    rv = res["execution"]["return_value"]
    assert rv["encoded"] == "A4B3C2D1A2"
    assert rv["lossless"] is True

    # Verify portable SKILL.md was exported cleanly
    assert Path(res["skill_md"]["skill_md_path"]).is_file()


def test_orchestrator_auto_triggers_borg_assimilation_on_missing_capability(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AUREON_ASSIMILATION_PATH", str(tmp_path / "ledger.jsonl"))
    lib = SkillLibrary(storage_dir=tmp_path / "skills")
    sk_eng = FlagshipSkillEngine(library=lib, thought_bus=None, auto_seed=True)
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False, skill_engine=sk_eng)
    borg = BorgReplicatorEngine(skill_engine=sk_eng, toolbox=tb, skills_md_root=tmp_path / "skills_md")

    with patch("aureon.cli.borg_replicator.get_borg_replicator", return_value=borg):
        orch = AutonomousToolUseOrchestrator(toolbox=tb)
        out = orch.run(
            "Compare semantic versions '1.4.2' and '1.10.0', and check SKILL.md packages",
            max_steps=4,
            allow_mutations=False,
            allow_network=False,
            synthesize_with_llm=False,
        )

    assert out["ok"] is True
    assert out["steps_total"] == 2
    assert out["steps_passed"] == 2
    tools_ran = [s["tool"] for s in out["steps_executed"]]
    assert "borg_assimilate_skill" in tools_ran
    assert "skill_md_list" in tools_ran
    borg_step = next(s for s in out["steps_executed"] if s["tool"] == "borg_assimilate_skill")
    assert borg_step["result"]["execution"]["return_value"]["newer"] == "1.10.0"


def test_cli_assimilate_prove_and_ledger_json() -> None:
    buf = io.StringIO()
    with patch("sys.stdout", buf):
        rc = main(["assimilate", "prove", "--no-network", "--json"])
    assert rc == 0
    doc = json.loads(buf.getvalue())
    assert doc["ok"] is True
    assert doc["hypothesis_verdict"] == "PROVEN_END_TO_END"

    buf2 = io.StringIO()
    with patch("sys.stdout", buf2):
        rc2 = main(["replicate", "ledger", "--json"])
    assert rc2 == 0
    doc2 = json.loads(buf2.getvalue())
    assert doc2["ok"] is True
    assert "records" in doc2
