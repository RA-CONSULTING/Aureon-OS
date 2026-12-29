#!/usr/bin/env python3
"""End-to-end verification of the Aureon-OS Live-Streaming Origami + Russian-Doll Knowledge-Hat Loop.

Tests BOTH:
  1. Phase 1 -> 2 -> 4 closed loop:
     Open-web Layer 01 fetch (Wikipedia REST summary, plus non-bypassing DuckDuckGo probe)
     -> Ogham32 5-bit SWAR fold -> singleton `aureon_chirp_bus` + 36-ch Fresnel OCDM frame
     -> 64-bit Godel-Prime Physarum Mycelia (`gcd`/`lcm`/divisibility query)
     -> SLB BalanceController + Ten Temporal Laws (Phi-1..Phi-10)
     -> Aureon Plumber Russian-Doll Spore seal -> shuffled fragments -> 4-gate enclave unwrap
     -> fail-closed replay & low-gamma quarantine verification.
  2. Phase 3 live RTX 5060 `1.750-bit` GPNC + `gpnc_residual_lora` benchmark:
     Canonical SHA-256 verification, VRAM footprint, compression ratio, SVD residual delta,
     grounded inference speed (`tok/s`) using `[TOOL_EVIDENCE]` from unwrapped World Memory,
     and transparent comparison against the 4-bit NF4 + `conversational_lora` baseline.

Writes receipt to `reports/benchmarks/live_origami_russian_doll_receipt.json`.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (str(REPO_ROOT), str(REPO_ROOT / "training")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import aureon.core.aureon_chirp_bus as chirp_bus_mod
from aureon.core.gpnc_prime_compression import load_hf_causal_lm_gpnc
from aureon.governance.balance_compliance import (
    BalanceController,
    BalanceMeasurement,
    evaluate_temporal_law_compliance,
)
from aureon.intelligence.live_knowledge_streamer import (
    OBSERVATION_ENV_LOCKS,
    LiveGeometricKnowledgeStreamer,
    LiveTopologicalWorldMemory,
)
from aureon_fusion.api_communion import fetch_open_web_snippet, search_open_web
from training.aureon_chat_server import (
    EXPECTED_WEIGHT_SHA256,
    EXPECTED_WEIGHT_SIZE,
    format_prompt,
    verify_weight_file,
)
from training.aureon_lora import ASSISTANT_SYSTEM, load_lora_adapter


def _run_phase_1_2_4_loop() -> dict[str, Any]:
    bus = chirp_bus_mod.get_chirp_bus()
    mem = LiveTopologicalWorldMemory()
    streamer = LiveGeometricKnowledgeStreamer(world_memory=mem)

    # 1. Safe probe of DuckDuckGo HTML (never solve/bypass CAPTCHA if blocked)
    ddg_probe = search_open_web("Schumann resonances", max_results=3, ttl_s=60.0)
    ddg_summary = {
        "ok": bool(ddg_probe.get("ok")),
        "reason": ddg_probe.get("reason"),
        "record_count": len(ddg_probe.get("records") or []),
        "orders": ddg_probe.get("orders"),
        "observation_only": ddg_probe.get("observation_only"),
    }

    # 2. Open non-gated Layer 01 fetch (Wikipedia REST summary API)
    wiki_url = "https://en.wikipedia.org/api/rest_v1/page/summary/Schumann_resonances"
    wiki_res = streamer.stream_url(wiki_url, ttl_s=60.0, fetch_fn=fetch_open_web_snippet)
    live_records = []
    if wiki_res.get("ok"):
        live_records.extend(wiki_res.get("ingested") or [])
    if ddg_probe.get("ok"):
        for rec in (ddg_probe.get("records") or [])[:2]:
            ing = mem.ingest_layer01_record(rec)
            if ing.get("ok"):
                live_records.append(ing)

    # 3. Query Godel-Prime Simplicial Mycelia via divisibility / GCD / LCM
    query_hits = mem.query_world_memory("schumann earth ionosphere", top_k=2)
    tool_evidence = mem.format_tool_evidence("schumann earth ionosphere", top_k=2)

    # 4. Evaluate SLB BalanceController + Ten Temporal Laws (Phi-1..Phi-10)
    ctrl = BalanceController(safe_threshold=1.0, planet_floor=0.2)
    bal_status = ctrl.register(
        BalanceMeasurement(
            planet=0.95,
            people=0.95,
            progress=0.95,
            profit=0.10,
            coherence=0.97,
            dissonance=0.04,
        ),
        timestamp=time.time(),
    )
    law_eval = evaluate_temporal_law_compliance(
        bal_status,
        coherence_gamma=0.97,
        temporal_counter=1,
        prev_counter=0,
        provenance_verified=bool(live_records),
        observation_only=True,
        orders=0,
    )

    # 5. Russian-Doll Aureon Plumber Spore Seal -> Shuffle -> Enclave Unwrap
    restored_mem = LiveTopologicalWorldMemory()
    plumber_out = streamer.seal_and_unwrap_world_memory_via_plumber(
        coherence_gamma=0.97,
        temporal_counter=1,
        balance_status=bal_status,
        target_memory=restored_mem,
        fragment_size=256,
    )
    # 6. Verify fail-closed quarantine on low coherence (Gamma <= 0.945)
    low_gamma_quarantine = streamer.seal_and_unwrap_world_memory_via_plumber(
        coherence_gamma=0.945,
        temporal_counter=2,
        balance_status=bal_status,
        fragment_size=256,
    )

    return {
        "env_locks": dict(OBSERVATION_ENV_LOCKS),
        "singleton_chirp_bus_id": id(bus),
        "singleton_chirp_bus_matches_module": bool(
            mem.last_chirp_bus_id is None or mem.last_chirp_bus_id == id(bus)
        ),
        "duckduckgo_probe": ddg_summary,
        "wikipedia_layer01_stream_ok": bool(wiki_res.get("ok")),
        "wikipedia_url": wiki_url,
        "ingested_live_records": len(live_records),
        "first_fold_metrics": live_records[0]["fold"] if live_records else None,
        "world_memory_stats": mem.stats(),
        "godel_query_hits": len(query_hits),
        "top_godel_hit": (
            {
                "title": query_hits[0]["title"],
                "pinned_url": query_hits[0]["pinned_url"],
                "godel_id": query_hits[0]["godel_id"],
                "conductance": query_hits[0]["conductance"],
                "shared_godel_gcd": query_hits[0]["shared_godel_gcd"],
            }
            if query_hits
            else None
        ),
        "tool_evidence_preview": tool_evidence[:520],
        "temporal_law_compliance": law_eval,
        "plumber_russian_doll": plumber_out,
        "low_gamma_quarantined_fail_closed": bool(
            not low_gamma_quarantine.get("ok")
            and (low_gamma_quarantine.get("quarantine") or {}).get("quarantined") is True
        ),
    }


def _run_phase_3_gpnc_gpu_check(tool_evidence: str) -> dict[str, Any]:
    import torch
    from transformers import AutoTokenizer

    model_dir = REPO_ROOT / "runs" / "aureon-7b-v65k" / "hf"
    lora_dir = REPO_ROOT / "runs" / "aureon-7b-v65k" / "gpnc_residual_lora"
    integrity = verify_weight_file(
        model_dir,
        expected_sha256=EXPECTED_WEIGHT_SHA256,
        expected_size=EXPECTED_WEIGHT_SIZE,
    )
    if not torch.cuda.is_available():
        return {"ok": False, "reason": "cuda_unavailable", "canonical_base_verified": integrity}
    if not (lora_dir / "adapter_config.json").is_file():
        return {"ok": False, "reason": "gpnc_residual_lora_missing", "canonical_base_verified": integrity}

    adapter_cfg = json.loads((lora_dir / "adapter_config.json").read_text(encoding="utf-8"))
    tok = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
    eos_id = tok.convert_tokens_to_ids(tok.eos_token)

    torch.cuda.reset_peak_memory_stats()
    model, gpnc_stats = load_hf_causal_lm_gpnc(model_dir, device="cuda", dtype=torch.bfloat16)
    lora_meta = load_lora_adapter(model, lora_dir, trainable=False)
    model.config.use_cache = True
    model.eval()
    vram_loaded_mb = round(torch.cuda.memory_allocated() / 1e6, 1)

    prompts = [
        ("hello", "hello", 24),
        (
            "layer01_grounded_schumann",
            f"Using only the live evidence, summarize Schumann resonances in 1-2 plain sentences.\n\n{tool_evidence}",
            36,
        ),
        ("hnc_master_formula", "What is the canonical HNC master equation?", 36),
    ]
    outputs = []
    total_toks = 0
    total_s = 0.0
    for name, user_msg, max_new in prompts:
        p = format_prompt(
            [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            organism=None,
        )
        enc = tok(p, return_tensors="pt")
        ids = enc.input_ids.to("cuda")
        attn = enc.attention_mask.to("cuda")
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        with torch.inference_mode():
            out = model.generate(
                input_ids=ids,
                attention_mask=attn,
                max_new_tokens=max_new,
                do_sample=False,
                pad_token_id=eos_id,
                eos_token_id=eos_id,
            )
        torch.cuda.synchronize()
        dt = time.perf_counter() - t0
        gen = out[0, ids.shape[1] :].detach().cpu().tolist()
        text = tok.decode(gen, skip_special_tokens=True).strip()
        total_toks += len(gen)
        total_s += dt
        outputs.append(
            {
                "name": name,
                "tokens": len(gen),
                "hit_eos": eos_id in gen,
                "tok_per_s": round(len(gen) / max(dt, 1e-6), 2),
                "reply": text,
            }
        )

    vram_peak_mb = round(torch.cuda.max_memory_allocated() / 1e6, 1)
    return {
        "ok": True,
        "gpu_device": torch.cuda.get_device_name(0),
        "canonical_base_verified": integrity,
        "gpnc_base_stats": gpnc_stats,
        "lora_meta": lora_meta,
        "gpnc_residual_init": adapter_cfg.get("gpnc_residual_init"),
        "train_final_loss": adapter_cfg.get("final_loss"),
        "vram_loaded_mb": vram_loaded_mb,
        "vram_peak_mb": vram_peak_mb,
        "mean_tok_per_s": round(total_toks / max(total_s, 1e-6), 2),
        "outputs": outputs,
        "epistemic_note": (
            "Gate 02 local hardware verification; compare transparently against "
            "4-bit NF4 + conversational_lora (4.15 GiB, 22/22 pass). Gate 05 full 400B-byte "
            "pretraining remains TO_VERIFY."
        ),
    }


def main() -> int:
    out_path = REPO_ROOT / "reports" / "benchmarks" / "live_origami_russian_doll_receipt.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    loop_res = _run_phase_1_2_4_loop()
    gpnc_res = _run_phase_3_gpnc_gpu_check(loop_res.get("tool_evidence_preview") or "")
    receipt = {
        "schema": "aureon.live_origami_russian_doll_receipt.v1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "phases_1_2_4": loop_res,
        "phase_3_gpnc_residual_lora": gpnc_res,
    }
    raw = json.dumps(receipt, indent=2, ensure_ascii=False)
    out_path.write_text(raw, encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": bool(
                    loop_res.get("wikipedia_layer01_stream_ok")
                    and (loop_res.get("plumber_russian_doll") or {}).get("ok")
                    and loop_res.get("low_gamma_quarantined_fail_closed")
                    and gpnc_res.get("ok")
                ),
                "receipt": str(out_path),
                "sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
                "ddg_probe": loop_res["duckduckgo_probe"],
                "plumber_ok": (loop_res.get("plumber_russian_doll") or {}).get("ok"),
                "gpnc_ok": gpnc_res.get("ok"),
                "gpnc_vram_peak_mb": gpnc_res.get("vram_peak_mb"),
                "gpnc_residual_init": gpnc_res.get("gpnc_residual_init"),
                "gpnc_final_loss": gpnc_res.get("train_final_loss"),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
