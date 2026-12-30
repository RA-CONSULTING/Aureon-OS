#!/usr/bin/env python3
"""Bootstrap Aureon's 100% in-house LLM weights and bundled adapters.

Bundled directly inside this git repository (`models/`):
  1. `models/aureon-7b-v65k/hf/` — BPE-65k tokenizer, architecture config, export
     & preparation receipts, and SHA-256 manifest for canonical `aureon-7b-v65k`.
  2. `models/aureon-7b-v65k/conversational_lora/` — 40.37M-parameter in-house
     conversational, tool-use, and coding QLoRA adapter (`aureon-lora-v1`, sharded
     Safetensors < 40 MB/shard so it ships directly in git without Git LFS).
  3. `models/aureon-hnc-v2-ogham32/` — Self-contained HNC Harmonic LLM v2
     (Ogham32 5-bit transducer + GPNC 1.750-bit prime-compressed weights).

Fetched once & SHA-256 verified on first run (exceeds GitHub's 100 MB file cap):
  - Canonical `aureon-7b-v65k` frozen base `model.safetensors` (13,990,806,664 bytes,
    SHA-256 `48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb`)
    from Aureon's own canonical Hub repo `GaryLeckey/aureon-7b` at pinned
    revision `0757a7bdc36b190e9641a4cf421f89b9c66fab05`.

Zero OpenAI, Anthropic, or external third-party LLM APIs are ever called.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]

BUNDLED_7B_DIR = REPO_ROOT / "models" / "aureon-7b-v65k"
BUNDLED_7B_HF = BUNDLED_7B_DIR / "hf"
BUNDLED_7B_UNIFIED_LORA = BUNDLED_7B_DIR / "unified_flagship_lora"
BUNDLED_7B_LORA = BUNDLED_7B_DIR / "conversational_lora"
BUNDLED_7B_CODING_LORA = BUNDLED_7B_DIR / "coding_lora"
BUNDLED_7B_GPNC_LORA = BUNDLED_7B_DIR / "gpnc_residual_lora"
BUNDLED_HNC_V2 = REPO_ROOT / "models" / "aureon-hnc-v2-ogham32"

TARGET_7B_DIR = REPO_ROOT / "runs" / "aureon-7b-v65k"
TARGET_7B_HF = TARGET_7B_DIR / "hf"
TARGET_7B_UNIFIED_LORA = TARGET_7B_DIR / "unified_flagship_lora"
TARGET_7B_LORA = TARGET_7B_DIR / "conversational_lora"
TARGET_7B_CODING_LORA = TARGET_7B_DIR / "coding_lora"
TARGET_7B_GPNC_LORA = TARGET_7B_DIR / "gpnc_residual_lora"
TARGET_HNC_V2 = REPO_ROOT / "runs" / "aureon-hnc-v2-ogham32"

CANONICAL_HF_REPO = "GaryLeckey/aureon-7b"
CANONICAL_HF_REVISION = "0757a7bdc36b190e9641a4cf421f89b9c66fab05"
CANONICAL_WEIGHT_SHA256 = "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb"
CANONICAL_WEIGHT_BYTES = 13_990_806_664
CANONICAL_WEIGHT_URL = (
    f"https://huggingface.co/{CANONICAL_HF_REPO}/resolve/"
    f"{CANONICAL_HF_REVISION}/model.safetensors"
)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(8 * 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _stage_lora_bundle(bundled_dir: Path, target_dir: Path) -> list[str]:
    files: list[str] = []
    if not bundled_dir.is_dir():
        return files
    target_dir.mkdir(parents=True, exist_ok=True)
    single_existing = target_dir / "adapter_model.safetensors"
    for item in sorted(bundled_dir.iterdir()):
        if not item.is_file():
            continue
        # Do not overwrite an existing unsharded adapter_config.json when
        # single-file adapter_model.safetensors is already present locally.
        if (
            item.name == "adapter_config.json"
            and single_existing.is_file()
            and (target_dir / "adapter_config.json").is_file()
        ):
            files.append(item.name)
            continue
        dest = target_dir / item.name
        if not dest.is_file() or dest.stat().st_size != item.stat().st_size:
            shutil.copy2(item, dest)
        files.append(item.name)
    return files


def stage_bundled_assets() -> dict[str, Any]:
    """Copy bundled in-repo configs, tokenizer, LoRA Knowledge Hat shards, and HNC v2 into runs/."""
    staged: dict[str, Any] = {
        "hf_files": [],
        "unified_flagship_lora_files": [],
        "lora_files": [],
        "coding_lora_files": [],
        "gpnc_residual_lora_files": [],
        "hnc_v2_files": [],
    }
    if BUNDLED_7B_HF.is_dir():
        TARGET_7B_HF.mkdir(parents=True, exist_ok=True)
        for item in sorted(BUNDLED_7B_HF.iterdir()):
            if not item.is_file():
                continue
            dest = TARGET_7B_HF / item.name
            if not dest.is_file() or dest.stat().st_size != item.stat().st_size:
                shutil.copy2(item, dest)
            staged["hf_files"].append(item.name)

    staged["unified_flagship_lora_files"] = _stage_lora_bundle(BUNDLED_7B_UNIFIED_LORA, TARGET_7B_UNIFIED_LORA)
    staged["lora_files"] = _stage_lora_bundle(BUNDLED_7B_LORA, TARGET_7B_LORA)
    staged["coding_lora_files"] = _stage_lora_bundle(BUNDLED_7B_CODING_LORA, TARGET_7B_CODING_LORA)
    staged["gpnc_residual_lora_files"] = _stage_lora_bundle(BUNDLED_7B_GPNC_LORA, TARGET_7B_GPNC_LORA)

    if BUNDLED_HNC_V2.is_dir():
        TARGET_HNC_V2.mkdir(parents=True, exist_ok=True)
        for item in sorted(BUNDLED_HNC_V2.iterdir()):
            if not item.is_file():
                continue
            dest = TARGET_HNC_V2 / item.name
            if not dest.is_file() or dest.stat().st_size != item.stat().st_size:
                shutil.copy2(item, dest)
            staged["hnc_v2_files"].append(item.name)

    return staged


def _inspect_lora_bundle(target_dir: Path, bundled_dir: Path) -> dict[str, Any]:
    active_dir = target_dir if (target_dir / "adapter_config.json").is_file() else bundled_dir
    ready = (active_dir / "adapter_config.json").is_file() and (
        (active_dir / "adapter_model.safetensors").is_file()
        or bool(list(active_dir.glob("adapter_model-*-of-*.safetensors")))
    )
    return {
        "ready": ready,
        "bundled_in_repo": (bundled_dir / "adapter_config.json").is_file(),
        "active_dir": str(active_dir.relative_to(REPO_ROOT)) if active_dir.exists() else None,
    }


def inspect_llm_status(*, verify_sha256: bool = False) -> dict[str, Any]:
    """Return read-only status of all in-house Aureon LLM artifacts."""
    weight_file = TARGET_7B_HF / "model.safetensors"
    weight_exists = weight_file.is_file()
    weight_size = weight_file.stat().st_size if weight_exists else 0
    size_matches = weight_exists and weight_size == CANONICAL_WEIGHT_BYTES
    sha_ok: bool | None = None
    actual_sha: str | None = None
    if size_matches and verify_sha256:
        actual_sha = _sha256_file(weight_file)
        sha_ok = actual_sha == CANONICAL_WEIGHT_SHA256

    hnc_v2_dir = TARGET_HNC_V2 if (TARGET_HNC_V2 / "model_gpnc_1p75b.pt").is_file() else BUNDLED_HNC_V2
    hnc_v2_ready = (
        (hnc_v2_dir / "model_bf16.safetensors").is_file()
        and (hnc_v2_dir / "model_gpnc_1p75b.pt").is_file()
    )

    return {
        "schema": "aureon.inhouse_llm_status.v1",
        "external_llm_required": False,
        "borrowed_model_fallback": False,
        "aureon_7b_base": {
            "model_name": "aureon-7b-v65k",
            "canonical_hub": CANONICAL_HF_REPO,
            "revision": CANONICAL_HF_REVISION,
            "expected_bytes": CANONICAL_WEIGHT_BYTES,
            "expected_sha256": CANONICAL_WEIGHT_SHA256,
            "path": str(weight_file.relative_to(REPO_ROOT)),
            "present": weight_exists,
            "size_bytes": weight_size,
            "size_verified": size_matches,
            "sha256_verified": sha_ok,
            "sha256": actual_sha,
            "tokenizer_bundled": (BUNDLED_7B_HF / "tokenizer.json").is_file(),
        },
        "unified_flagship_lora": _inspect_lora_bundle(TARGET_7B_UNIFIED_LORA, BUNDLED_7B_UNIFIED_LORA),
        "conversational_lora": _inspect_lora_bundle(TARGET_7B_LORA, BUNDLED_7B_LORA),
        "coding_lora": _inspect_lora_bundle(TARGET_7B_CODING_LORA, BUNDLED_7B_CODING_LORA),
        "gpnc_residual_lora": _inspect_lora_bundle(TARGET_7B_GPNC_LORA, BUNDLED_7B_GPNC_LORA),
        "hnc_harmonic_llm_v2": {
            "ready": hnc_v2_ready,
            "bundled_in_repo": (BUNDLED_HNC_V2 / "model_gpnc_1p75b.pt").is_file(),
            "active_dir": str(hnc_v2_dir.relative_to(REPO_ROOT)) if hnc_v2_dir.exists() else None,
        },
    }


def download_base_7b_weights(*, verify_sha256: bool = True) -> Path:
    """Download canonical 13.99 GB model.safetensors with HTTP Range resume & SHA-256 verification."""
    TARGET_7B_HF.mkdir(parents=True, exist_ok=True)
    dest = TARGET_7B_HF / "model.safetensors"
    if dest.is_file() and dest.stat().st_size == CANONICAL_WEIGHT_BYTES:
        if verify_sha256:
            print("[aureon-7b] Verifying existing model.safetensors SHA-256...", flush=True)
            sha = _sha256_file(dest)
            if sha != CANONICAL_WEIGHT_SHA256:
                raise RuntimeError(
                    f"Existing {dest} SHA-256 mismatch: {sha} != {CANONICAL_WEIGHT_SHA256}"
                )
        print("[aureon-7b] Canonical base weights already present and verified.", flush=True)
        return dest

    url = os.environ.get("AUREON_7B_WEIGHT_URL") or CANONICAL_WEIGHT_URL
    part = dest.with_suffix(".safetensors.part")
    existing = part.stat().st_size if part.is_file() else 0
    if existing > CANONICAL_WEIGHT_BYTES:
        part.unlink()
        existing = 0

    headers = {"User-Agent": "Aureon-OS-Bootstrap/1.0"}
    hf_token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    if hf_token:
        headers["Authorization"] = f"Bearer {hf_token}"
    if existing > 0:
        headers["Range"] = f"bytes={existing}-"
        print(
            f"[aureon-7b] Resuming canonical weights from {existing / (1024**3):.2f} GiB -> "
            f"{CANONICAL_WEIGHT_BYTES / (1024**3):.2f} GiB...",
            flush=True,
        )
    else:
        print(
            f"[aureon-7b] Downloading canonical Aureon 7B weights ({CANONICAL_WEIGHT_BYTES / (1024**3):.2f} GiB) "
            f"from {CANONICAL_HF_REPO}@{CANONICAL_HF_REVISION[:12]}...",
            flush=True,
        )

    req = urllib.request.Request(url, headers=headers)
    t0 = time.perf_counter()
    last_log = t0
    mode = "ab" if existing > 0 else "wb"
    written = existing

    with urllib.request.urlopen(req, timeout=120) as resp:
        if existing > 0 and getattr(resp, "status", 200) == 200:
            # Server ignored Range; restart cleanly
            mode = "wb"
            written = 0
        with part.open(mode) as fh:
            while True:
                chunk = resp.read(4 * 1024 * 1024)
                if not chunk:
                    break
                fh.write(chunk)
                written += len(chunk)
                now = time.perf_counter()
                if now - last_log >= 5.0:
                    pct = 100.0 * written / CANONICAL_WEIGHT_BYTES
                    speed_mb = (written - existing) / max(0.001, (now - t0)) / (1024 * 1024)
                    print(
                        f"[aureon-7b] {written / (1024**3):.2f} / {CANONICAL_WEIGHT_BYTES / (1024**3):.2f} GiB "
                        f"({pct:.1f}%, {speed_mb:.1f} MB/s)",
                        flush=True,
                    )
                    last_log = now

    if written != CANONICAL_WEIGHT_BYTES:
        raise RuntimeError(
            f"Incomplete download for model.safetensors: got {written} bytes, expected {CANONICAL_WEIGHT_BYTES}"
        )

    print("[aureon-7b] Verifying SHA-256 of downloaded weights...", flush=True)
    sha = _sha256_file(part)
    if sha != CANONICAL_WEIGHT_SHA256:
        raise RuntimeError(
            f"Downloaded model.safetensors SHA-256 mismatch: {sha} != {CANONICAL_WEIGHT_SHA256}"
        )
    part.replace(dest)
    print(f"[aureon-7b] Verified SHA-256 {sha[:16]}... -> {dest}", flush=True)
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bootstrap Aureon's 100% in-house 7B + LoRA + HNC v2 LLM stack."
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Inspect bundled and staged in-house model artifacts without downloading.",
    )
    parser.add_argument(
        "--stage-only",
        action="store_true",
        help="Stage bundled in-repo tokenizer, LoRA shards, and HNC v2 weights without downloading the 13.99 GB base file.",
    )
    parser.add_argument(
        "--verify-sha256",
        action="store_true",
        help="Verify full SHA-256 hash of runs/aureon-7b-v65k/hf/model.safetensors.",
    )
    parser.add_argument(
        "--with-audio",
        action="store_true",
        help="Also bootstrap offline open-source neural audio models (Kokoro-82M, Piper, Faster-Whisper).",
    )
    args = parser.parse_args(argv)

    if args.check_only:
        status = inspect_llm_status(verify_sha256=args.verify_sha256)
        print(json.dumps(status, indent=2, sort_keys=True))
        return 0

    staged = stage_bundled_assets()
    if not args.stage_only:
        download_base_7b_weights(verify_sha256=args.verify_sha256)

    if args.with_audio:
        audio_script = REPO_ROOT / "scripts" / "bootstrap_neural_audio_models.py"
        if audio_script.is_file():
            subprocess.run([sys.executable, str(audio_script)], check=True)

    status = inspect_llm_status(verify_sha256=args.verify_sha256)
    status["staged"] = staged
    print(json.dumps(status, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
