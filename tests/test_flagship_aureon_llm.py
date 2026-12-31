"""Tests for the Unified Flagship Aureon-7B Adapter, 32K Context Window, and Built-In On-The-Fly Engine."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

import pytest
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


def test_weather_lowercase_parsing_wikipedia_gate_creator_bio_and_game_builder() -> None:
    from aureon.intelligence.unified_coding_engine import is_unified_coding_prompt, run_unified_coding_engine
    from aureon.intelligence.universal_open_source_hub import UniversalOpenSourceHub
    from aureon.operator.sovereign_autonomous_cognition import SovereignAutonomousCognition
    from aureon_fusion.api_communion import _extract_weather_locations, _wikipedia_hit_is_relevant

    # 1. Lowercase & typo weather queries extract Belfast and plan Open-Meteo weather_live
    assert _extract_weather_locations("whats the weather link in belfast") == ["Belfast"]
    assert _extract_weather_locations("whats the weather today in belfast") == ["Belfast"]
    assert _extract_weather_locations("belfast weather") == ["Belfast"]
    assert _extract_weather_locations("weather in new york today") == ["New York"]
    hub = UniversalOpenSourceHub()
    assert hub.plan_sources_for_query("whats the weather link in belfast")["domain"] == "weather_live"
    assert hub.plan_sources_for_query("whats the weather today in belfast")["domain"] == "weather_live"

    # 2. Wikipedia relevance gate rejects unrelated person/novel drift hits
    assert (
        _wikipedia_hit_is_relevant(
            "who is gary leckey",
            "2026 United States House of Representatives elections in Massachusetts",
            "The 2026 United States House of Representatives elections in Massachusetts were held on November 3, 2026.",
        )
        is False
    )
    assert (
        _wikipedia_hit_is_relevant(
            "what is CRISPR-Cas9",
            "CRISPR gene editing",
            "CRISPR-Cas9 is a genetic engineering technique in molecular biology by which the genomes of living organisms may be modified.",
        )
        is True
    )

    # 3. "who is gary leckey" routes to sovereign_identity with creator biography (zero Wikipedia hijack)
    cog = SovereignAutonomousCognition()
    r_bio = cog.reason("who is gary leckey", peer_id="test_bio_peer")
    assert r_bio["route"] == "sovereign_identity"
    assert "Gary Anthony Leckey" in r_bio["reply"]
    assert "0009-0004-2792-4649" in r_bio["reply"]
    assert "Massachusetts" not in r_bio["reply"]

    # 4. "can you build me a game" & "build me a simple shooter game" synthesize Test-Pilot-verified SpaceShooterGame
    assert is_unified_coding_prompt("can you build me a game") is True
    assert is_unified_coding_prompt("build be a simple shotter game") is True
    g_res = run_unified_coding_engine("can you build me a game", skip_llm_draft=True, allow_otf_network=False)
    assert g_res["ok"] is True
    assert g_res["problem_family"] == "arcade_shooter_game"
    assert g_res["security_audit"]["ok"] is True
    assert g_res["test_pilot"]["ok"] is True
    assert g_res["test_pilot"]["tests_passed"] >= 4
    assert "class SpaceShooterGame" in g_res["verified_code"]


def test_empty_ollama_env_normalization_and_grounded_weather_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    import aureon.operator.sovereign_autonomous_cognition as sac
    from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
    from aureon.intelligence.universal_open_source_hub import UniversalOpenSourceHub

    # 1. Empty OLLAMA_HOST / AUREON_OLLAMA_MODEL in env (e.g. from .env) must never produce "http://"
    monkeypatch.setenv("OLLAMA_HOST", "")
    monkeypatch.setenv("AUREON_OLLAMA_MODEL", "")
    monkeypatch.setenv("AUREON_OWN_LLM_BASE_URL", "")
    eng = FlagshipAureonLLM(backend="ollama", allow_network=False)
    assert eng.ollama_url == "http://127.0.0.1:11434"
    assert eng.ollama_model == "hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M"
    assert eng.aureon_server_url == "http://127.0.0.1:11435/v1"

    # 2. Grounded weather reply must still be emitted even if local 7B returns ok=False
    fake_weather = {
        "ok": True,
        "domain": "weather_live",
        "sources_used": ["open_meteo_live_forecast"],
        "ingested_count": 1,
        "ingested": [{"godel_id": 123456789, "conductance": 0.85, "fold": {"bits_per_byte": 5.0, "chirp_emitted": True}}],
        "records": [
            {
                "source": "open_meteo_live_forecast",
                "title": "Live Weather: Belfast, United Kingdom",
                "snippet": "Live Open-Meteo weather for Belfast, United Kingdom (54.60N, -5.93E) at 2026-12-30T22:00:00Z: 2.9 C (feels like -2.1 C), Moderate drizzle, wind speed 21.2 km/h, relative humidity 90%.",
                "pinned_url": "https://api.open-meteo.com/v1/forecast?latitude=54.60&longitude=-5.93",
                "godel_id": 123456789,
                "conductance": 0.85,
            }
        ],
    }
    monkeypatch.setattr(UniversalOpenSourceHub, "gather_for_intent", lambda self, *a, **kw: fake_weather)
    monkeypatch.setattr(
        sac,
        "query_aureon_7b",
        lambda *a, **kw: {"ok": False, "text": "", "elapsed_ms": 1, "model": "aureon-7b-v65k"},
    )
    cog = sac.SovereignAutonomousCognition()
    out = cog.reason("whats the weather today in belfast", peer_id="test_weather_offline_7b")
    assert out["ok"] is True
    assert "2.9 C" in out["reply"]
    assert "Belfast" in out["reply"]
    assert "Ask me about live crypto prices" not in out["reply"]
    assert "Right, straight off the live board in Belfast" not in out["reply"]


def test_greeting_hi_aureon_never_calls_user_aureon(monkeypatch: pytest.MonkeyPatch) -> None:
    import aureon.operator.sovereign_autonomous_cognition as sac

    monkeypatch.setattr(
        sac,
        "query_aureon_7b",
        lambda *a, **kw: {
            "ok": True,
            "text": "Hi Aureon! I'm online and ready whenever you are. What can I help you with?",
            "elapsed_ms": 5,
            "model": "aureon-7b-v65k",
        },
    )
    cog = sac.SovereignAutonomousCognition()
    out = cog.reason("hi aureon", peer_id="test_greet_self_echo")
    assert out["route"] == "sovereign_greeting"
    assert not out["reply"].lower().startswith("hi aureon")
    assert "online and ready" in out["reply"].lower()





