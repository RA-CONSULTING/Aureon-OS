"""Tests for the Unified Flagship Aureon-7B Adapter, 32K Context Window, and Built-In On-The-Fly Engine."""

from __future__ import annotations

import json
from pathlib import Path

import torch
from safetensors import safe_open

from aureon.intelligence.flagship_aureon_llm import (
    DEFAULT_MAX_NEW_TOKENS,
    FLAGSHIP_CONTEXT_WINDOW,
    FlagshipAureonLLM,
    MAX_NEW_TOKENS_CAP,
    ensure_rich_grounded_synthesis,
    gather_on_the_fly_evidence,
    pack_messages_to_context,
)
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
    assert set(cfg["merged_hats"]) == {"conversational_lora", "coding_lora"}
    assert cfg["code_subspace_weight"] == 0.5
    assert cfg["mean_coding_energy_retention"] > 0.94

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
    # Top 16 rows (conversational) and bottom 16 rows (orthogonalized coding) must have near-zero inner product
    a_conv = sample_a[:16]
    a_code_orth = sample_a[16:]
    cross = torch.norm(a_code_orth @ a_conv.T).item()
    # BF16 quantization leaves only ~1e-3 rounding noise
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

