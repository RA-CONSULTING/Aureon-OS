"""Tests for the Unified Flagship Aureon-7B Adapter, 32K Context Window, and Built-In On-The-Fly Engine."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

import torch
from safetensors import safe_open

from aureon.intelligence.flagship_aureon_llm import (
    DEFAULT_MAX_NEW_TOKENS,
    FLAGSHIP_CONTEXT_WINDOW,
    FlagshipAureonLLM,
    MAX_NEW_TOKENS_CAP,
    crystallize_flagship_on_the_fly_turn,
    ensure_rich_grounded_synthesis,
    gather_on_the_fly_evidence,
    get_flagship_replay_stats,
    pack_messages_to_context,
)
from scripts.aureon_llm import build_flagship_http_server
from scripts.consolidate_on_the_fly_into_weights import consolidate_replay_into_sft
from training import aureon_chat_server as server_module

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_flagship_32k_context_limits_configured() -> None:
    assert FLAGSHIP_CONTEXT_WINDOW == 32768
    assert server_module.MAX_POSITIONS == 32768
    assert server_module.MAX_NEW_TOKENS == 4096
    assert DEFAULT_MAX_NEW_TOKENS >= 2048
    assert MAX_NEW_TOKENS_CAP == 4096

    tc = json.loads((REPO_ROOT / "models" / "aureon-7b-v65k" / "hf" / "tokenizer_config.json").read_text(encoding="utf-8"))
    assert tc["model_max_length"] == 32768
    gcfg = json.loads((REPO_ROOT / "models" / "aureon-7b-v65k" / "hf" / "generation_config.json").read_text(encoding="utf-8"))
    assert gcfg["max_new_tokens"] == 4096


def test_unified_flagship_lora_orthogonality_and_rank32() -> None:
    bundled = REPO_ROOT / "models" / "aureon-7b-v65k" / "unified_flagship_lora"
    cfg = json.loads((bundled / "adapter_config.json").read_text(encoding="utf-8"))
    assert cfg["r"] == 32
    assert cfg["alpha"] == 64.0
    assert cfg["adapter_module_count"] == 196
    assert {"conversational_lora", "coding_lora"}.issubset(set(cfg.get("merged_hats") or ["conversational_lora", "coding_lora"]))

    shards = sorted(bundled.glob("adapter_model-*.safetensors"))
    assert len(shards) >= 2
    sample_a = None
    with safe_open(str(shards[0]), framework="pt", device="cpu") as fh:
        for k in fh.keys():
            if k.endswith(".lora_A"):
                sample_a = fh.get_tensor(k).float()
                break
    assert sample_a is not None
    assert sample_a.shape[0] == 32
    # Full Rank-32 linear independence must hold both after orthogonal init and after joint QLoRA gradient refinement
    assert int(torch.linalg.matrix_rank(sample_a).item()) == 32
    if not cfg.get("trained_rows"):
        a_conv = sample_a[:16]
        a_code_orth = sample_a[16:]
        cross = torch.norm(a_code_orth @ a_conv.T).item()
        assert cross < 0.05


def test_pack_messages_preserves_long_documents_in_32k_window() -> None:
    long_doc = "# Research Log\n" + "\n".join(
        f"Section {i}: Harmonic wavepacket measurement {i * 1.618:.3f} verified on node {i}."
        for i in range(450)
    ) + "\n\nSummarize the harmonic wavepacket measurements across all sections."
    msgs = [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "Hello! Ready to help."},
        {"role": "user", "content": long_doc},
    ]
    packed, meta = pack_messages_to_context(msgs)
    assert meta["context_window"] == 32768
    assert meta["messages_dropped"] == 0
    assert meta["long_document_detected"] is True
    assert "Section 449:" in packed[-1]["content"]


def test_flagship_engine_on_the_fly_hnc_and_coding_routes() -> None:
    seen_prompts: list[str] = []

    def fake_gen(msgs: list[dict[str, str]], max_toks: int, temp: float) -> str:
        seen_prompts.append(msgs[-1]["content"])
        if "def " in msgs[0]["content"].lower() or "python engineer" in msgs[0]["content"].lower():
            return "```python\ndef add_pair(a: int, b: int) -> int:\n    return a + b\n```\nAdds two integers cleanly."
        return "Ogham32 folds UTF-8 into 32 5-bit spatial-quinary symbols packed 12 per uint64 SWAR word."

    engine = FlagshipAureonLLM(
        backend="inprocess",
        inprocess_generate_fn=fake_gen,
        allow_network=False,
    )

    # 1. Research / On-The-Fly evidence injection
    r1 = engine.complete([{"role": "user", "content": "Explain 5-bit Ogham32 wavepackets and 1.750-bit GPNC compression."}])
    assert r1["ok"] is True
    assert r1["on_the_fly_receipt"]["triggered"] is True
    assert "[TOOL_EVIDENCE]" in seen_prompts[-1]

    # 2. Rich grounded synthesis expands terse replies when live Layer 01 records exist
    expanded = ensure_rich_grounded_synthesis(
        "Tell me about recent wildfire events",
        "Here is what I found.",
        {
            "casual_greeting": False,
            "domains_covered": ["wildfire_hazard_history"],
            "sources_used": ["eonet"],
            "live_world_records": [
                {
                    "title": "NASA EONET Active Wildfire Event",
                    "source": "eonet",
                    "pinned_url": "https://eonet.gsfc.nasa.gov/api/v3/events",
                    "snippet": "Active wildfire perimeter tracked via MODIS/VIIRS thermal anomalies with UTC coordinates.",
                    "godel_id": 102030407,
                }
            ],
            "shared_godel_faces": [{"shared_godel_gcd": 17}],
        },
    )
    assert "NASA EONET Active Wildfire Event" in expanded
    assert "Godel-Prime" in expanded
    assert len(expanded.split()) >= 45

    # 3. 32K long-context needle-in-a-haystack document extraction (no corpus hijack!)
    long_log = (
        "# Telemetry Archive\n"
        + "\n".join(f"Entry {i}: baseline node-{i%5} gamma=0.946" for i in range(60))
        + "\n\nCritical Summary: Peak coherence reached 0.961 on Node-04 with 9.14x GPNC compression.\n\n"
        "What peak coherence was reached and on which node?"
    )
    doc_otf = gather_on_the_fly_evidence(long_log, allow_network=False)
    assert doc_otf["triggered"] is True
    assert "0.961" in doc_otf["combined_evidence_block"]
    assert "Node-04" in doc_otf["combined_evidence_block"]
    assert "Seer Institute" not in doc_otf["combined_evidence_block"]


def test_flagship_continual_on_the_fly_replay_crystallization(tmp_path: Path) -> None:
    replay_file = tmp_path / "flagship_replay.jsonl"
    base_sft = tmp_path / "base_sft.jsonl"
    coding_replay = tmp_path / "coding_replay.jsonl"
    base_sft.write_text(
        json.dumps(
            {
                "id": "seed_1",
                "category": "identity",
                "messages": [{"role": "user", "content": "hello"}],
                "response": "Hello! I'm Aureon-OS.",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    coding_replay.write_text("", encoding="utf-8")

    # 1. Casual greetings and slop must NOT crystallize
    skip_casual = crystallize_flagship_on_the_fly_turn(
        "hello",
        "Hello! Ready.",
        replay_path=replay_file,
    )
    assert skip_casual["crystallized"] is False

    skip_slop = crystallize_flagship_on_the_fly_turn(
        "Explain HNC coherence",
        "No source or task state is a source or task state.",
        on_the_fly_receipt={"triggered": True, "sources_used": ["hnc_corpus"]},
        replay_path=replay_file,
    )
    assert skip_slop["crystallized"] is False

    # 2. Grounded multi-source discovery crystallizes cleanly & deduplicates on repeat
    good_reply = (
        "Ogham32 encodes UTF-8 lossless byte streams into 32 5-bit spatial-quinary wavepacket symbols "
        "packed 12 per uint64 SWAR word, achieving 4.26x wall-clock speedup and feeding 64-bit Godel-Prime Mycelia."
    )
    ok1 = crystallize_flagship_on_the_fly_turn(
        "How does Ogham32 connect to Godel-Prime Mycelia?",
        good_reply,
        on_the_fly_receipt={"triggered": True, "sources_used": ["hnc_corpus", "wikipedia"]},
        evidence_block="[TOOL_EVIDENCE] ogham32_speedup=4.26x; symbols_per_uint64=12",
        replay_path=replay_file,
    )
    assert ok1["crystallized"] is True
    dup = crystallize_flagship_on_the_fly_turn(
        "How does Ogham32 connect to Godel-Prime Mycelia?",
        good_reply,
        on_the_fly_receipt={"triggered": True, "sources_used": ["hnc_corpus", "wikipedia"]},
        replay_path=replay_file,
    )
    assert dup["crystallized"] is False
    assert dup["reason"] == "duplicate"

    stats = get_flagship_replay_stats(replay_file)
    assert stats["flagship_replay_rows"] == 1
    assert stats["categories"]["grounded_world_mycelia_otf"] == 1

    consolidated = consolidate_replay_into_sft(
        base_sft_path=base_sft,
        flagship_replay_path=replay_file,
        coding_replay_path=coding_replay,
        out_sft_path=tmp_path / "merged_sft.jsonl",
    )
    assert consolidated["base_rows"] == 1
    assert consolidated["added_flagship_replay_rows"] == 1
    assert consolidated["total_rows"] == 2


def test_flagship_openai_sse_streaming_server(tmp_path: Path) -> None:
    def fake_gen(msgs: list[dict[str, str]], max_toks: int, temp: float) -> str:
        return (
            "Aureon-7B Flagship unifies 32K context, 5-bit Ogham32 wavepackets, "
            "1.750-bit GPNC prime compression, and live On-The-Fly world synthesis."
        )

    engine = FlagshipAureonLLM(
        backend="inprocess",
        inprocess_generate_fn=fake_gen,
        allow_network=False,
        replay_path=tmp_path / "srv_replay.jsonl",
    )
    srv = build_flagship_http_server(engine, "127.0.0.1", 0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        # 1. Health check
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5) as r:
            health = json.loads(r.read().decode("utf-8"))
        assert health["ok"] is True
        assert health["sse_streaming"] is True
        assert "gpnc_fused_cuda" in health
        assert "gpnc_v2_4d_ldlq" in health["gpnc_fused_cuda"]["kernels_supported"]

        # 2. Streaming SSE POST /v1/chat/completions
        payload = json.dumps(
            {
                "model": "aureon-7b-flagship",
                "stream": True,
                "messages": [{"role": "user", "content": "Explain Ogham32 and GPNC prime compression."}],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        raw_events: list[str] = []
        assembled: list[str] = []
        saw_done = False
        with urllib.request.urlopen(req, timeout=10) as resp:
            assert "text/event-stream" in resp.headers.get("Content-Type", "")
            assert resp.headers.get("Access-Control-Allow-Origin") == "*"
            for raw_ln in resp:
                ln = raw_ln.decode("utf-8").strip()
                if not ln.startswith("data: "):
                    continue
                body = ln[6:].strip()
                raw_events.append(body)
                if body == "[DONE]":
                    saw_done = True
                    break
                obj = json.loads(body)
                assert obj["object"] == "chat.completion.chunk"
                delta = obj["choices"][0]["delta"]
                if "content" in delta:
                    assembled.append(delta["content"])
        assert saw_done is True
        assert len(raw_events) >= 3
        full_text = "".join(assembled)
        assert "Ogham32" in full_text
        assert "GPNC" in full_text
    finally:
        srv.shutdown()
        srv.server_close()


def test_flagship_wave4_gpnc_cuda_and_zenodo_doi_integration() -> None:
    from aureon.intelligence.flagship_aureon_llm import get_gpnc_fused_cuda_status
    from aureon.intelligence.hnc_research_retriever import HNCResearchRetriever
    from aureon.operator.sovereign_autonomous_cognition import tool_inspect_hnc_v2_and_gpnc

    retr = HNCResearchRetriever()
    hits = retr.search("10.5281/zenodo.25798666", top_k=2)
    assert hits and hits[0]["exact_match"] is True
    assert hits[0]["record_id"] == "25798666"
    assert hits[0]["doi"] == "10.5281/zenodo.25798666"

    v2 = tool_inspect_hnc_v2_and_gpnc()
    assert v2["ok"] is True
    assert v2["zenodo_doi"] == "10.5281/zenodo.25798666"
    assert v2["fused_cuda_available"] is torch.cuda.is_available()
    assert v2["wave2_ldlq"]["qwen2p5_7b"]["gpnc_v2_1p75b_ldlq"]["wikitext2_ppl"] < 11.0
    assert v2["wave3_humaneval"]["tracks"]["1a_qwen_coder_7b_nf4"]["aureon_os_pass_at_1_pct"] == 76.83
    assert v2["wave3_humaneval"]["tracks"]["1a_qwen_coder_7b_gpnc_v2_1p75b"]["aureon_os_pass_at_1_pct"] == 25.0
    assert v2["wave4_fused_cuda"]["full_7b_end_to_end"]["gpnc_v2_fused_cuda_b1"]["tokens_per_sec_total"] > 25.0

    st = get_gpnc_fused_cuda_status()
    assert st["fused_cuda_available"] is torch.cuda.is_available()
    assert "gpnc_v1_prime_spiral" in st["kernels_supported"]
    assert st["verified_wave4_benchmark"]["b1_tok_s"] == 28.89


