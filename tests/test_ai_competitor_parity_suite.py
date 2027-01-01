"""Regression tests for Aureon AI Competitor Intelligence & 6 Sovereign Parity Subsystems."""
from __future__ import annotations

from pathlib import Path

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.cli.unified_toolbox import UnifiedToolbox
from aureon.intelligence.ai_competitor_intelligence_engine import (
    audit_aureon_vs_ai_competitors,
    scan_ai_competitors_live,
)
from aureon.intelligence.autonomous_cli_dispatcher import try_autonomous_cli_dispatch
from aureon.intelligence.sovereign_competitor_parity_suite import (
    HybridSemanticCodebaseRAG,
    create_notebooklm_audio_overview,
    execute_workflow_dag,
    mcp_jsonrpc_dispatch,
    run_cited_deep_research,
    verify_sovereign_openai_gateway_live,
)


def test_competitor_recon_and_100pct_parity_introspection() -> None:
    recon = scan_ai_competitors_live(allow_network=False)
    assert recon["ok"] is True
    assert recon["companies_analyzed"] == 10
    for c in recon["competitors"]:
        assert c["what_they_do"] and c["what_they_do_best"] and c["who_buys_it"]

    audit = audit_aureon_vs_ai_competitors()
    assert audit["ok"] is True
    assert audit["after_parity_pct"] == 100.0
    assert audit["gaps_closed_count"] == 7
    assert audit["before_parity_count"] < audit["after_parity_count"]


def test_semantic_rag_notebooklm_cited_research_and_dag(tmp_path: Path) -> None:
    # 1. AST + Hybrid Vector Semantic Codebase RAG
    sample_py = tmp_path / "quantum_mesh.py"
    sample_py.write_text(
        "def compute_fresnel_chirp_sync(frames: int) -> int:\n"
        "    \"\"\"Discrete Fresnel OCDM chirp bus synchronization over Ethernet.\"\"\"\n"
        "    return frames * 36\n",
        encoding="utf-8",
    )
    sample_md = tmp_path / "strategy_brief.md"
    sample_md.write_text(
        "# Sovereign Strategy\nAureon-OS saves SMB teams 48,000 GBP per year in cloud AI subscriptions by running locally on an RTX 5060 GPU.\n",
        encoding="utf-8",
    )

    rag = HybridSemanticCodebaseRAG(db_path=tmp_path / "rag.db")
    idx = rag.index_paths([tmp_path])
    assert idx["ok"] is True and idx["total_chunks_in_index"] >= 2
    sr = rag.search("Fresnel OCDM chirp synchronization Ethernet", top_k=2)
    assert sr["ok"] is True and sr["matches"][0]["symbol"] == "compute_fresnel_chirp_sync"

    # 2. NotebookLM Grounded Q&A & 2-Host Script
    nb = create_notebooklm_audio_overview(
        [sample_md],
        topic_question="How much money does Aureon save on cloud AI subscriptions?",
        synthesize_audio=False,
        out_dir=tmp_path / "nb",
    )
    assert nb["ok"] is True and len(nb["dialogue_turns"]) == 4 and len(nb["cited_facts"]) >= 1

    # 3. Cited Deep Research (offline local RAG grounding check)
    dr = run_cited_deep_research("sovereign image generation RTX 5060", allow_network=False)
    assert dr["ok"] is True and "[1]" in dr["report_markdown"]

    # 4. n8n/Zapier Declarative DAG Workflow with Conditional Branching + SQLite SHA-256 Receipt
    out_art = tmp_path / "dag_out.md"
    dag = execute_workflow_dag(
        {
            "name": "unit_test_dag",
            "initial_payload": {"company": "Aureon Belfast"},
            "nodes": [
                {"id": "t0", "type": "trigger"},
                {"id": "cond", "type": "condition", "depends_on": ["t0"], "params": {"left": "{{t0.company}}", "op": "contains", "right": "Aureon"}},
                {"id": "emit", "type": "artifact_emit", "depends_on": ["cond"], "when_true": "cond.passed", "params": {"path": str(out_art), "content": "Verified {{t0.company}}"}},
            ],
        },
        db_path=tmp_path / "dag.db",
    )
    assert dag["ok"] is True and out_art.is_file() and "Verified Aureon Belfast" in out_art.read_text(encoding="utf-8")


def test_openai_mcp_gateway_toolbox_borg_and_cli(tmp_path: Path) -> None:
    # 1. Live loopback HTTP OpenAI + MCP JSON-RPC 2.0 Gateway
    gw = verify_sovereign_openai_gateway_live(test_audio=False)
    assert gw["ok"] is True and gw["endpoints_passed"] == gw["endpoints_total"]

    # 2. Direct MCP Stage-0 refusal on protected .env URI
    sec = mcp_jsonrpc_dispatch("resources/read", {"uri": "obsidian://vault/.env"})
    assert "error" in sec and sec["error"]["code"] == -32003

    # 3. UnifiedToolbox registration of all 9 new parity tools
    tb = UnifiedToolbox(include_vm=False, include_legacy_integrations=False)
    for name in (
        "scan_ai_competitors_live",
        "audit_aureon_vs_ai_competitors",
        "semantic_codebase_rag_search",
        "run_cited_deep_research",
        "create_notebooklm_audio_overview",
        "mcp_jsonrpc_dispatch",
        "verify_sovereign_openai_gateway_live",
        "execute_workflow_dag",
        "run_full_ai_competitor_parity_benchmark",
    ):
        assert name in tb._entries

    # 4. Borg + 64-Bit Mycelia Assimilation & Recall
    b_res = BorgReplicatorEngine.assimilate_competitor_parity_report(
        {"companies_analyzed": 10, "after_parity_pct": 100.0, "live_proofs_passed": 6, "live_proofs_total": 6},
        vault_path=tmp_path / "parity_vault.jsonl",
    )
    assert b_res["ok"] is True and b_res["mycelia_folded"] is True
    rec = BorgReplicatorEngine.recall_competitor_parity_reports(vault_path=tmp_path / "parity_vault.jsonl")
    assert rec["total_in_vault"] == 1

    # 5. Natural-Language CLI Dispatch
    d_par = try_autonomous_cli_dispatch("benchmark against other AI companies", engine=None)
    assert d_par is not None and d_par["ok"] is True and d_par["mode"] == "ai_competitor_parity_audit"
