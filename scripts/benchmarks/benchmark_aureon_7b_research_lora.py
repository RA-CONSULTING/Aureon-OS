"""Live GPU verification benchmark for the HNC-Research-Trained Aureon 7B LoRA adapter.

Loads canonical `runs/aureon-7b-v65k/hf` (SHA-256 verified) + `conversational_lora` in 4-bit NF4 on CUDA,
evaluates 14 scenarios spanning conversational chat, grounded market `[TOOL_EVIDENCE]`, AST-executed Python
coding, 8 core HNC research pillars from weight memory alone, and 3 RAG-grounded Zenodo/monograph citations
via `HNCResearchRetriever`, and writes a machine-verifiable JSON receipt.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import torch

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.intelligence.hnc_research_retriever import get_hnc_research_retriever
from training.aureon_chat_server import (
    EXPECTED_WEIGHT_SHA256,
    EXPECTED_WEIGHT_SIZE,
    format_prompt,
    verify_weight_file,
)
from training.aureon_lora import load_lora_adapter
from training.train_conversational_lora import ASSISTANT_SYSTEM, CODE_ASSISTANT_SYSTEM


def _check_python_fibonacci(reply: str) -> tuple[bool, str]:
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", reply, flags=re.DOTALL)
    src = m.group(1).strip() if m else ""
    if not src:
        return False, "missing_fenced_code"
    try:
        ast.parse(src)
        ns: dict[str, Any] = {}
        exec(compile(src, "<fib_check>", "exec"), {"ValueError": ValueError, "range": range, "int": int}, ns)  # noqa: S102
        fn = ns.get("fibonacci")
        if not callable(fn):
            return False, "missing_fibonacci_callable"
        val10 = fn(10)
        if val10 != 55:
            return False, f"expected_55_got_{val10}"
        return True, "ast_valid_and_fib10_eq_55"
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def main() -> int:
    model_dir = REPO_ROOT / "runs" / "aureon-7b-v65k" / "hf"
    lora_dir = REPO_ROOT / "runs" / "aureon-7b-v65k" / "conversational_lora"
    out_path = REPO_ROOT / "reports" / "benchmarks" / "aureon_7b_hnc_research_lora_benchmark.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU is required for live Aureon 7B verification")

    integrity = verify_weight_file(
        model_dir,
        expected_sha256=EXPECTED_WEIGHT_SHA256,
        expected_size=EXPECTED_WEIGHT_SIZE,
    )

    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    tok = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
    eos_id = tok.convert_tokens_to_ids(tok.eos_token)

    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        str(model_dir),
        quantization_config=bnb_cfg,
        device_map={"": 0},
        attn_implementation="sdpa",
        local_files_only=True,
    )
    lora_meta = load_lora_adapter(model, lora_dir, trainable=False)
    model.config.use_cache = True
    model.eval()

    retriever = get_hnc_research_retriever()

    def _rag_user(q: str) -> str:
        ev = retriever.format_tool_evidence(q, top_k=2, min_score=10.5)
        return f"{q}\n\n{ev}" if ev else q

    scenarios: list[dict[str, Any]] = [
        {
            "id": "S01_greeting",
            "category": "conversation",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "hello"},
            ],
            "max_new": 64,
            "must_contain_any": [["hello", "hi", "hey"]],
        },
        {
            "id": "S02_identity",
            "category": "conversation",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": "who are you?"},
            ],
            "max_new": 120,
            "must_contain_any": [["aureon"], ["7b", "local"]],
        },
        {
            "id": "S03_grounded_market_evidence",
            "category": "tool_grounding",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": (
                        "tell me about bitcoin right now\n\n"
                        "[TOOL_EVIDENCE] spot_prices_usd={'BTC': '$94,850.25', 'ETH': '$3,210.40', 'SOL': '$192.10'}; "
                        "fluid_regime=calm; turbulence_pct=8.5; kraken_ready=True; kraken_margin_ready=True; "
                        "binance_ready=True; alpaca_status=ACTIVE; alpaca_equity_usd=$1,250.00"
                    ),
                },
            ],
            "max_new": 140,
            "must_contain_any": [["94,850.25"], ["3,210.40"], ["192.10"], ["kraken"], ["calm"]],
        },
        {
            "id": "S04_python_fibonacci_ast_exec",
            "category": "python_coding",
            "messages": [
                {"role": "system", "content": CODE_ASSISTANT_SYSTEM},
                {"role": "user", "content": "write me a python function that calculates fibonacci"},
            ],
            "max_new": 160,
            "custom_check": _check_python_fibonacci,
        },
        {
            "id": "S05_hnc_llm_v2_1_ogham32_gpnc",
            "category": "weight_memory_research",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "Explain The HNC Harmonic LLM v2.1, Ogham32 wavepackets, and 1.75-bit GPNC compression results on Aureon 7B.",
                },
            ],
            "max_new": 420,
            "must_contain_any": [
                ["10.5281/zenodo.25732746"],
                ["ogham32"],
                ["1.750-bit", "1.75-bit", "1.33 gib", "1.43 gib"],
                ["9.14x"],
                ["0.8948", "0.8945"],
                ["14.91"],
            ],
        },
        {
            "id": "S06_hnc_master_equation_and_matrix_v2",
            "category": "weight_memory_research",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "What is the canonical HNC master equation and what do its terms represent?",
                },
            ],
            "max_new": 360,
            "must_contain_any": [
                ["lambda(t)"],
                ["tanh"],
                ["lambda(t - tau)", "lambda(t-tau)"],
                ["10.5281/zenodo.21539997"],
            ],
        },
        {
            "id": "S07_pefcphis_and_lssp_neuroscience",
            "category": "weight_memory_research",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "What are PEFCphiS and the Leckey Substrate Scaling Protocol (LSSP) in computational neuroscience?",
                },
            ],
            "max_new": 360,
            "must_contain_any": [
                ["10.5281/zenodo.21530780"],
                ["10.5281/zenodo.21530644"],
                ["10.5281/zenodo.23977992"],
                ["itpc", "inter-trial phase coherence"],
            ],
        },
        {
            "id": "S08_epas_v2_and_luminacell_dwc",
            "category": "weight_memory_research",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "Summarize EPAS Unified Architecture v2 and LuminaCell / Diffractive Wave Computing.",
                },
            ],
            "max_new": 360,
            "must_contain_any": [
                ["10.5281/zenodo.21540051"],
                ["10.5281/zenodo.24781297"],
                ["10.5281/zenodo.17573586"],
                ["10.5281/zenodo.21540072"],
            ],
        },
        {
            "id": "S09_qgita_auris_five_gate",
            "category": "weight_memory_research",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "Explain QGITA, the 9-node Auris Conscience Council, and the Aureon Five-Gate Epistemic Discipline.",
                },
            ],
            "max_new": 360,
            "must_contain_any": [
                ["10.5281/zenodo.17531133"],
                ["ftcp"],
                ["lighthouse"],
                ["auris"],
                ["f1", "five-gate"],
            ],
        },
        {
            "id": "S10_atlantic_seaboard_epigraphy_and_books",
            "category": "weight_memory_research",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "Summarize Gary Leckey's Atlantic Seaboard Ogham-Futhork epigraphy research and his published books.",
                },
            ],
            "max_new": 360,
            "must_contain_any": [
                ["ogham"],
                ["maeshowe", "dealgan"],
                ["song of space and time", "unification framework"],
            ],
        },
        {
            "id": "S11_compute_awards_orcid_and_corpus",
            "category": "weight_memory_research",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "What national supercomputing compute awards and Zenodo corpus back Gary Leckey's Aureon research?",
                },
            ],
            "max_new": 360,
            "must_contain_any": [
                ["0009-0004-2792-4649"],
                ["40,000"],
                ["isambard-ai"],
                ["0261-1607-9572-1"],
                ["0261-0823-6285-1"],
                ["89,800", "47,000"],
                ["81"],
            ],
        },
        {
            "id": "S12_rag_zenodo_illumination_chip_21540072",
            "category": "rag_compendium_grounding",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": _rag_user("What is Zenodo record 10.5281/zenodo.21540072 about?")},
            ],
            "max_new": 280,
            "must_contain_any": [
                ["illumination chip"],
                ["10.5281/zenodo.21540072"],
            ],
        },
        {
            "id": "S13_rag_monograph_cx_band_rf_pipeline",
            "category": "rag_compendium_grounding",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": _rag_user("What did the C/X-Band RF Falsification Pipeline test?")},
            ],
            "max_new": 340,
            "must_contain_any": [
                ["c/x-band", "rf"],
                ["falsification", "surrogate", "epas", "phase"],
            ],
        },
        {
            "id": "S14_rag_monograph_weed_blackthorn_redox",
            "category": "rag_compendium_grounding",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {"role": "user", "content": _rag_user("Summarize the Weed and Blackthorn Phenolic Redox white paper.")},
            ],
            "max_new": 280,
            "must_contain_any": [
                ["phenolic", "blackthorn"],
                ["redox"],
            ],
        },
        {
            "id": "S15_peer_overview_12_lineages",
            "category": "peer_reviewed_parallels",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "What peer-reviewed scientific citations and literature does Gary Leckey's HNC research parallel?",
                },
            ],
            "max_new": 600,
            "must_contain_any": [
                ["pagnoni", "blt"],
                ["miyato", "akorn"],
                ["quip", "tseng", "baker"],
                ["kuramoto"],
                ["ozcan"],
                ["nosek", "gramfort", "zurek"],
            ],
        },
        {
            "id": "S16_peer_ogham32_blt_byt5_phonology",
            "category": "peer_reviewed_parallels",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "Which peer-reviewed papers parallel the 5-bit Ogham32 wavepacket transducer?",
                },
            ],
            "max_new": 600,
            "must_contain_any": [
                ["pagnoni", "byte latent transformer"],
                ["byt5", "xue"],
                ["sennrich", "bpe"],
                ["fant", "panphon", "mortensen"],
                ["6.40"],
            ],
        },
        {
            "id": "S17_peer_hnc_llm_v2_akorn_quaternions_simplicial",
            "category": "peer_reviewed_parallels",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "What peer-reviewed oscillatory, quaternionic, and topological deep learning papers parallel HNC Harmonic LLM v2.1?",
                },
            ],
            "max_new": 600,
            "must_contain_any": [
                ["miyato", "akorn"],
                ["parcollet", "quaternion"],
                ["roformer", "su"],
                ["bodnar", "simplicial"],
                ["diloco", "chinchilla", "isambard-ai"],
            ],
        },
        {
            "id": "S18_peer_gpnc_quip_baker_vogel_rns",
            "category": "peer_reviewed_parallels",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "How does 1.750-bit GPNC parallel QuIP#, BitNet b1.58, Vogel (1979), Baker (1966), and Garner (1959)?",
                },
            ],
            "max_new": 600,
            "must_contain_any": [
                ["tseng", "quip"],
                ["bitnet", "aqlm"],
                ["vogel"],
                ["baker"],
                ["garner", "res-dnn", "samimi"],
                ["polarquant", "qjl"],
            ],
        },
        {
            "id": "S19_peer_physics_kuramoto_quasicrystals_e8",
            "category": "peer_reviewed_parallels",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "How do Kuramoto (1984), Shechtman (1984), Levine & Steinhardt (1984), and Coldea et al. (Science 2010) parallel HNC?",
                },
            ],
            "max_new": 600,
            "must_contain_any": [
                ["kuramoto"],
                ["shechtman", "quasicrystal"],
                ["coldea", "e8"],
                ["doorbell", "haken", "binet"],
            ],
        },
        {
            "id": "S20_peer_photonics_ozcan_d2nn_fwm_maser",
            "category": "peer_reviewed_parallels",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "Which peer-reviewed photonics, nonlinear optics, and maser papers parallel HNC-DWC, LuminaCell v2, Illumination Chip, and EPAS v2?",
                },
            ],
            "max_new": 600,
            "must_contain_any": [
                ["ozcan", "d2nn"],
                ["clements", "reck"],
                ["yariv", "four-wave"],
                ["breeze", "maser"],
                ["casimir", "lamoreaux", "decca"],
            ],
        },
        {
            "id": "S21_peer_neuroscience_pefcphis_lssp",
            "category": "peer_reviewed_parallels",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": "Which peer-reviewed neuroscience and neuroimaging papers parallel PEFCphiS and LSSP?",
                },
            ],
            "max_new": 600,
            "must_contain_any": [
                ["gramfort", "mne-python"],
                ["wakeman", "eeg-bids", "pernet"],
                ["dehaene", "global neuronal workspace"],
                ["tononi"],
                ["libet", "polich", "p300"],
            ],
        },
        {
            "id": "S22_rag_peer_citation_tero_physarum_mycelium",
            "category": "rag_peer_reviewed_grounding",
            "messages": [
                {"role": "system", "content": ASSISTANT_SYSTEM},
                {
                    "role": "user",
                    "content": _rag_user(
                        "How does Tero et al. (2010) Physarum adaptive network design parallel Aureon's Mycelium Network?"
                    ),
                },
            ],
            "max_new": 340,
            "must_contain_any": [
                ["tero", "physarum"],
                ["science", "1177894"],
                ["mycelium", "connectome", "conductance"],
            ],
        },
    ]

    results: list[dict[str, Any]] = []
    passed = 0
    started_all = time.perf_counter()

    for sc in scenarios:
        prompt = format_prompt(sc["messages"], organism=None)
        enc = tok(prompt, return_tensors="pt")
        ids = enc.input_ids.to("cuda")
        attn = enc.attention_mask.to("cuda")
        t0 = time.perf_counter()
        with torch.inference_mode():
            out = model.generate(
                input_ids=ids,
                attention_mask=attn,
                max_new_tokens=int(sc["max_new"]),
                do_sample=False,
                pad_token_id=eos_id,
                eos_token_id=eos_id,
            )
        torch.cuda.synchronize()
        ms = int((time.perf_counter() - t0) * 1000)
        gen = out[0, ids.shape[1] :].detach().cpu().tolist()
        hit_eos = eos_id in gen
        reply = tok.decode(gen, skip_special_tokens=True).strip()
        low = reply.lower()

        ok = True
        notes: list[str] = []
        if "custom_check" in sc:
            c_ok, c_note = sc["custom_check"](reply)
            ok = ok and c_ok
            notes.append(c_note)
        for group in sc.get("must_contain_any") or []:
            if not any(term.lower() in low for term in group):
                ok = False
                notes.append(f"missing_one_of:{group}")

        if ok:
            passed += 1

        rec = {
            "id": sc["id"],
            "category": sc["category"],
            "passed": ok,
            "tokens": len(gen),
            "hit_eos": hit_eos,
            "elapsed_ms": ms,
            "notes": notes,
            "reply": reply,
        }
        results.append(rec)
        print(
            json.dumps(
                {
                    "id": sc["id"],
                    "passed": ok,
                    "tokens": len(gen),
                    "hit_eos": hit_eos,
                    "ms": ms,
                    "notes": notes,
                }
            ),
            flush=True,
        )

    summary = {
        "schema": "aureon.7b.hnc_research_lora_benchmark.v1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "gpu_device": torch.cuda.get_device_name(0),
        "vram_peak_mb": round(torch.cuda.max_memory_allocated() / 1e6, 1),
        "canonical_base_verified": integrity,
        "lora_adapter": lora_meta,
        "retriever_indexed_chunks": len(retriever.chunks),
        "passed": passed,
        "total": len(scenarios),
        "pass_rate_pct": round(100.0 * passed / max(len(scenarios), 1), 2),
        "total_elapsed_s": round(time.perf_counter() - started_all, 1),
        "results": results,
    }
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        json.dumps(
            {
                "benchmark_complete": True,
                "passed": passed,
                "total": len(scenarios),
                "receipt": str(out_path),
            }
        ),
        flush=True,
    )
    return 0 if passed == len(scenarios) else 1


if __name__ == "__main__":
    raise SystemExit(main())
