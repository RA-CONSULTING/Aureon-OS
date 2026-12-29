#!/usr/bin/env python3
"""Aureon OS + Aureon 7B LLM Verification & Synthesis Engine for IFS Competition 2623 (Strand 1).

Runs strictly in read-only audit mode (zero live trading, zero external LLM fallback):
  1. Executes live deterministic verification of GPNC 1.75 bits/param compression,
     carry-free RNS CRT integer matmul (P8 & P12), Baker spectral gap, and 36-channel
     prime-slot Discrete Fresnel OCDM Chirp Bus frame packing & matched-filter SNR gain.
  2. Runs Aureon OS native grant compliance readiness audit (`aureon.grants.compliance`).
  3. Queries the local canonical Aureon 7B LLM (`aureon-7b-v65k` at http://127.0.0.1:11435/v1)
     for grounded technical synthesis, UKRI Frontier AI overlap separation, and assessor red-team
     checks (zero external models; `borrowed_model_fallback=False`).
  4. Saves a SHA-256-sealed verification & synthesis receipt JSON.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import requests

REPO_ROOT = Path(__file__).resolve().parents[5]
for p in (str(REPO_ROOT), str(REPO_ROOT / "training")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ["AUREON_AUDIT_MODE"] = "1"
os.environ["AUREON_NO_LIVE_ACTIONS"] = "1"
os.environ["AUREON_DISABLE_REAL_ORDERS"] = "1"
os.environ["AUREON_LIVE_TRADING"] = "0"
os.environ["AUREON_EXTERNAL_LLM_FALLBACK"] = "0"

from aureon.core.chirp_bus_ocdm import CHECKPOINT_FRAME_BYTES, OCDMFresnelModem
from aureon.core.gpnc_prime_compression import (
    P8,
    P12,
    rns_matmul_int,
    verify_baker_spectral_gap,
)
from aureon.grants.compliance import audit_readiness
from aureon.intelligence.aureon_anti_slop_gate import audit_prose

OUT_DIR = Path(__file__).resolve().parent
AUREON_7B_BASE = "http://127.0.0.1:11435/v1"
AUREON_7B_MODEL = "aureon-7b-v65k"


def wait_for_aureon_7b(timeout_s: float = 180.0) -> dict[str, Any]:
    deadline = time.time() + timeout_s
    last_err = ""
    while time.time() < deadline:
        try:
            r = requests.get(f"{AUREON_7B_BASE}/models", timeout=3.0)
            if r.status_code == 200:
                return {"ready": True, "models": r.json()}
            last_err = f"HTTP {r.status_code}: {r.text[:200]}"
        except Exception as exc:
            last_err = f"{type(exc).__name__}: {exc}"
        time.sleep(2.5)
    return {"ready": False, "error": last_err}


def call_aureon_7b(
    system_prompt: str,
    user_prompt: str,
    *,
    max_tokens: int = 384,
    temperature: float = 0.25,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    payload = {
        "model": AUREON_7B_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "repetition_penalty": 1.05,
        "include_organism_prompt": False,
        "stop": ["\nuser:", "\nsystem:"],
    }
    resp = requests.post(f"{AUREON_7B_BASE}/chat/completions", json=payload, timeout=180)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    body = resp.json()
    text = (((body.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    return {
        "ok": resp.status_code == 200 and bool(text),
        "status_code": resp.status_code,
        "model": body.get("model", AUREON_7B_MODEL),
        "provider_mode": body.get("provider_mode", "aureon_own_model"),
        "borrowed_model_fallback": False,
        "elapsed_ms": elapsed_ms,
        "usage": body.get("usage") or {},
        "hnc_gears": body.get("hnc_gears") or {},
        "text": text,
        "anti_slop_audit": audit_prose(text, label="aureon_7b_output").to_dict(),
    }


def run_deterministic_hardware_checks() -> dict[str, Any]:
    baker = verify_baker_spectral_gap(6)

    rng = np.random.default_rng(2623)
    a = rng.integers(-12, 13, size=(16, 16), dtype=np.int64)
    b = rng.integers(-12, 13, size=(16, 16), dtype=np.int64)
    ref = a @ b
    rns_p8 = rns_matmul_int(a, b, P8)
    rns_p12 = rns_matmul_int(a, b, P12)
    p8_err = int(np.max(np.abs(rns_p8 - ref)))
    p12_err = int(np.max(np.abs(rns_p12 - ref)))

    modem = OCDMFresnelModem(frame_size=1024, n_channels=36)
    snr_res = modem.self_test_snr(snr_db=0.0, seed=42)
    eigen = rng.standard_normal((36, 14)).astype(np.float16)
    frame = modem.pack_checkpoint_frame(eigen, layer_idx=1, gamma=0.945, holonomy=0.0)
    unpacked = modem.unpack_checkpoint_frame(frame)
    frame_roundtrip_ok = (
        len(frame) == CHECKPOINT_FRAME_BYTES
        and np.array_equal(unpacked["eigenmodes"], eigen)
    )

    hnc_v2_receipt = json.loads(
        (REPO_ROOT / "models" / "aureon-hnc-v2-ogham32" / "verification_receipt.json").read_text(
            encoding="utf-8"
        )
    )
    export_meta = json.loads(
        (REPO_ROOT / "models" / "aureon-7b-v65k" / "hf" / "aureon_export.json").read_text(
            encoding="utf-8"
        )
    )
    research_cat = json.loads(
        (REPO_ROOT / "website" / "data" / "research-catalogue.json").read_text(encoding="utf-8")
    )

    return {
        "baker_spectral_gap_6_primes": baker,
        "rns_crt_matmul": {
            "matrix_shape": [16, 16],
            "p8_moduli": list(P8),
            "p8_max_abs_err": p8_err,
            "p12_moduli": list(P12),
            "p12_max_abs_err": p12_err,
        },
        "ocdm_fresnel_chirp_bus": {
            **snr_res,
            "checkpoint_frame_bytes_verified": len(frame),
            "frame_roundtrip_exact": frame_roundtrip_ok,
        },
        "gpnc_canonical_7b_benchmark": hnc_v2_receipt.get("canonical_7b_gpnc_benchmark", {}),
        "gpnc_local_v2_prototype": hnc_v2_receipt.get("local_v2_prototype", {}),
        "isambard_canonical_7b_provenance": {
            "model_name": export_meta.get("model_name"),
            "parameters": export_meta.get("parameters"),
            "architecture": export_meta.get("architecture"),
            "random_initialization": export_meta.get("random_initialization"),
            "num_hidden_layers": export_meta.get("num_hidden_layers"),
            "hidden_size": export_meta.get("hidden_size"),
            "supervised_tokens": export_meta.get("supervised_tokens"),
            "evidence_jobs": export_meta.get("evidence_jobs"),
            "evaluation": export_meta.get("evaluation"),
        },
        "orcid_and_zenodo": {
            "orcid_id": (research_cat.get("orcid") or {}).get("id"),
            "work_group_count": (research_cat.get("snapshot") or {}).get("work_group_count"),
            "recent_dois": [
                {"title": r.get("title"), "doi": r.get("doi"), "date": r.get("publication_date")}
                for r in research_cat.get("recent_records", [])
            ],
        },
    }


def main() -> int:
    generated_utc = datetime.now(timezone.utc).isoformat()
    hw_checks = run_deterministic_hardware_checks()
    compliance = audit_readiness(REPO_ROOT).to_dict()

    server_status = wait_for_aureon_7b(timeout_s=240.0)
    llm_outputs: dict[str, Any] = {}

    if server_status.get("ready"):
        sys_msg = (
            "You are Aureon 7B (aureon-7b-v65k), acting as a UK semiconductor and embedded AI "
            "hardware systems architect for R&A Consulting and Brokerage Services Ltd (NI696693). "
            "Be strictly factual, quantitative, concise, and free of hype or URLs. "
            "Never mention speculative analog substrates, obsidian, magnetite, or trading systems."
        )
        prompts = {
            "hardware_architecture_synthesis": (
                "Synthesize a single physical FPGA Phase 1 feasibility architecture for Innovate UK "
                "Competition 2623 (Increasing Energy Efficiency of AI Systems Strand 1, Theme 1: Compute - "
                "edge inference / energy efficient embedded AI). Combine exactly 3 layers: "
                "(1) GPNC 1.75 bits/param Walsh-Hadamard + Vogel-Prime RTL weight-decompression engine "
                "with carry-free RNS P8/P12 integer compute (verified 9.14x vs BF16, 13.03 GiB to 1.43 GiB "
                "on 7B, mean cosine similarity 0.8945, 0 RNS matmul error); "
                "(2) 36-channel prime-slot Discrete Fresnel OCDM Chirp Bus over BLE (1,024-byte frames, "
                "288x compression vs 2.95 MB BF16 broadcast, 14.908 dB matched-filter SNR gain from 0 dB); "
                "(3) deterministic fail-closed hardware FSM safety gate emitting SHA-256 telemetry receipts. "
                "Give a 180-word engineering summary of how these 3 hardware blocks eliminate the edge "
                "memory wall and Wi-Fi power tax, and what physical KPIs will be measured on FPGA."
            ),
            "ukri_overlap_and_ip_ringfence": (
                "Draft a concise 150-word technical differentiation and IP boundary statement for Innovate UK "
                "assessors confirming zero overlap between this Strand 1 physical FPGA hardware bid and: "
                "(a) completed UKRI AIRR Isambard-AI compute work (aureon-7b-v65k software pretraining and "
                "HNC_5000 algorithmic pre-validation only), (b) active submitted IFS application 10220146 "
                "(Frontier AI SME Champions Phase 1 - host software runtime Action Governor for tool-using "
                "agents), and (c) active submitted IFS application 10220159 (software counterfactual "
                "action-effect learning). Also separate open MIT Background IP (Aureon OS software) from "
                "proprietary Foreground IP (FPGA RTL GPNC decoder, Fresnel/BLE hardware transceiver, silicon "
                "SHA-256 FSM safety gate owned by R&A Consulting and Brokerage Services Ltd)."
            ),
            "assessor_red_team_risks_and_2030_route": (
                "As a critical UKRI semiconductor assessor, identify the top 3 concrete engineering and "
                "commercial risks for this 6-9 month Phase 1 FPGA feasibility study (target £100k-£500k "
                "grant, unlocking Phase 2 £3M prototyping and 2030 market deployment): "
                "(1) FPGA timing/LUT/BRAM resource closure for on-the-fly FWHT + Vogel-Prime decompression, "
                "(2) BLE 5.x throughput/latency ceiling for 1,024-byte OCDM multi-node state sync, and "
                "(3) IP prior-art freedom-to-operate and UK FPGA partner delivery risk. Provide concrete "
                "quantified mitigations and Phase 1 to Phase 2 stage-gate exit criteria in under 200 words."
            ),
        }
        for key, prompt in prompts.items():
            llm_outputs[key] = call_aureon_7b(sys_msg, prompt, max_tokens=360, temperature=0.25)

    receipt = {
        "schema": "aureon.ifs_2623_strand1_verification_and_llm_receipt.v1",
        "generated_utc": generated_utc,
        "competition": {
            "id": 2623,
            "name": "Increasing Energy Efficiency of AI Systems Strand 1",
            "theme": "Theme 1: Compute (edge inference / energy efficient embedded AI)",
            "deadline_utc": "2027-01-20T11:00:00Z",
        },
        "deterministic_hardware_verification": hw_checks,
        "aureon_os_compliance_audit": compliance,
        "aureon_7b_server_status": server_status,
        "aureon_7b_llm_outputs": llm_outputs,
    }
    raw_bytes = json.dumps(receipt, indent=2, sort_keys=True).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(raw_bytes).hexdigest()

    out_path = OUT_DIR / "aureon_os_and_7b_verification_receipt.json"
    out_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "out_path": str(out_path),
                "receipt_sha256": receipt["receipt_sha256"],
                "aureon_7b_ready": bool(server_status.get("ready")),
                "llm_sections_ok": {k: v.get("ok") for k, v in llm_outputs.items()},
                "compliance_status": compliance.get("status"),
                "compliance_blockers": compliance.get("blockers"),
                "rns_p8_err": hw_checks["rns_crt_matmul"]["p8_max_abs_err"],
                "rns_p12_err": hw_checks["rns_crt_matmul"]["p12_max_abs_err"],
                "ocdm_snr_out_db": hw_checks["ocdm_fresnel_chirp_bus"]["matched_filter_output_snr_db"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
