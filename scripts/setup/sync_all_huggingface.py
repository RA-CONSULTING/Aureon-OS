#!/usr/bin/env python3
"""Synchronize all Aureon-OS Hugging Face models, Knowledge Hats, datasets, public MCP mirror, and live Space.

Updates 8 public Hugging Face destinations under `GaryLeckey`:
  1. `GaryLeckey/aureon-7b` (Model) — updated card + Modular LoRA Knowledge Hats + HNC v2 + benchmarks
     (canonical 13.99 GB `model.safetensors` & base metadata files remain 100% untouched).
  2. `GaryLeckey/aureon-7b-knowledge-hats` (Model) — standalone Multi-Hat QLoRA adapter repository
     (`conversational_lora`, `coding_lora`, `gpnc_residual_lora`, `aureon_lora.py`, benchmark receipts).
  3. `GaryLeckey/aureon-hnc-v2-ogham32` (Model) — standalone 5-bit Ogham32 + 1.750-bit GPNC model + kernels.
  4. `GaryLeckey/aureon-public` (Model) — synced `mcp/aureon_public/` read-only MCP code mirror & links.
  5. `GaryLeckey/aureon-isambard-data` (Dataset) — dataset card + verified SFT corpora + HNC Compendiums Vol. 1-7 + tokenizer.
  6. `GaryLeckey/aureon-isambard-runs` (Dataset) — dataset card + 10 verified live benchmark JSON receipts + adapter configs.
  7. `GaryLeckey/aureon-isambard-archive` (Dataset) — dataset card + HNC Compendiums Vol. 1-7 + hardware verification receipts + release manifest.
  8. `GaryLeckey/aureon-os` (Space) — full consolidated Space deployment via `deploy/huggingface/publish_space.py`
     (keeping `cpu-basic` default with zero paid hardware billing triggered).

Security & Safety Invariants:
  - Token is read ONLY from `HF_TOKEN` / `HUGGING_FACE_HUB_TOKEN`, untracked local `.env`, or `~/.cache/huggingface/token`.
  - Token values are NEVER printed, logged, committed, or written into receipts.
  - Every staged text file is scanned against high-confidence secret patterns prior to upload.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

EXPECTED_OWNER = "GaryLeckey"
CANONICAL_MODEL_REV = "0757a7bdc36b190e9641a4cf421f89b9c66fab05"
RECEIPT_PATH = REPO_ROOT / "reports" / "huggingface_sync_receipt.json"

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[bytes]], ...] = (
    ("private key", re.compile(br"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Hugging Face token", re.compile(br"(?<![A-Za-z0-9])hf_[A-Za-z0-9]{24,}(?![A-Za-z0-9])")),
    ("GitHub token", re.compile(br"(?<![A-Za-z0-9])(?:ghp|github_pat)_[A-Za-z0-9_]{24,}")),
    ("AWS access key", re.compile(br"(?<![A-Z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Z0-9])")),
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git_head() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True, encoding="utf-8"
    ).strip()


def _load_hf_token() -> str:
    for key in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    env_file = REPO_ROOT / ".env"
    if env_file.is_file():
        for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = raw.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            if k.strip() in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"):
                v = v.strip().strip('"').strip("'")
                if v:
                    return v
    tok_cache = Path.home() / ".cache" / "huggingface" / "token"
    if tok_cache.is_file():
        val = tok_cache.read_text(encoding="utf-8", errors="ignore").strip()
        if val:
            return val
    return ""


def _scan_bytes_for_secrets(label: str, data: bytes) -> None:
    if label.endswith((".safetensors", ".pt", ".png", ".jpg", ".pdf")):
        return
    for name, pat in SECRET_PATTERNS:
        if pat.search(data):
            raise RuntimeError(f"Secret gate refused upload: possible {name} detected in {label}")


def _build_knowledge_hats_readme(source_commit: str) -> str:
    return f"""---
language: en
license: mit
library_name: pytorch
base_model: GaryLeckey/aureon-7b
tags:
  - aureon
  - lora
  - qlora
  - multi-hat
  - coding
  - hnc
  - sovereign-ai
---

# Aureon 7B Modular LoRA Knowledge Hats (`aureon-lora-v1`)

Pure-PyTorch, zero-external-PEFT **Modular LoRA Knowledge Hats** (`r=16, alpha=32`, `40,370,176` trainable parameters across `196` linear projections each) built for canonical [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b) (`model.safetensors` SHA-256 `48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb`).

All hats share the exact same frozen 4-bit NF4 base weights on a single 8 GB GPU (`~5.1–6.6 GiB` VRAM total) and switch instantaneously at `0.00ms` overhead per request via `ContextVar` (`aureon_lora.py` / `training/aureon_chat_server.py`).

## Included Knowledge Hats

| Hat Directory | Role | Training Corpus | Measured Benchmarks |
| --- | --- | --- | --- |
| `conversational_lora/` | Natural English + HNC Research & Live Telemetry | 608 rows spanning the 83-record HNC Master Compendium (Vol. 1–7) & peer-reviewed scientific parallels (`final_loss=0.0153`) | `3/3` conversational/HNC prose non-regression under dual-hat serving (zero code bleed) |
| `coding_lora/` | Sovereign Python Algorithms, Concurrency & Bug Repair | 246 execution-verified Python capsules (`0` held-out leakage across `OTF1–OTF8`, `final_loss=0.0029`) | Lifts direct raw 7B execution passes from `0/15 -> 11/15` across Tiers 1–4; paired with Aureon-OS On-The-Fly Expander scores `15/15` core (`116/116` assertions) + `8/8` unseen held-out tasks (`35/35` assertions) |
| `gpnc_residual_lora/` | 1.750-Bit GPNC Quantization-Residual Calibration | Truncated-SVD residual calibration over `196/196` Vogel-Prime GPNC linear layers | Restores low-rank weight fidelity on top of 9.14× compressed GPNC base weights |

## Quick Usage (Aureon-OS)

```bash
git clone https://github.com/RA-CONSULTING/Aureon-OS.git
cd Aureon-OS
python training/aureon_chat_server.py \\
  --model runs/aureon-7b-v65k/hf \\
  --host 127.0.0.1 --port 11435 --require-cuda --quantize 4bit \\
  --lora-adapter models/aureon-7b-v65k/conversational_lora \\
  --coding-lora models/aureon-7b-v65k/coding_lora
```

- Consolidated Source Commit: `{source_commit}` ([`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS))
- Base Model: [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b)
- HNC Harmonic LLM v2: [`GaryLeckey/aureon-hnc-v2-ogham32`](https://huggingface.co/GaryLeckey/aureon-hnc-v2-ogham32)
- Live Space: [`spaces/GaryLeckey/aureon-os`](https://huggingface.co/spaces/GaryLeckey/aureon-os)
"""


def _build_hnc_v2_readme(source_commit: str) -> str:
    return f"""---
language: en
license: mit
library_name: pytorch
tags:
  - aureon
  - hnc
  - ogham32
  - gpnc
  - prime-compression
  - ocdm
  - wavepacket
---

# Aureon HNC Harmonic LLM v2 (`Ogham32` + `GPNC` + `ChirpBus OCDM`)

Self-contained implementation and prototype weights for **Harmonic Nexus Core (HNC) Harmonic LLM v2** from [`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS) (commit `{source_commit}`):

- **5-Bit Ogham32 Lossless Wavepacket Transducer** (`ogham_wavepacket.py`): Reversible 32-state spatial-quinary codec (`1.55×–1.66×` prose compression, exact bijection verified across `5,000/5,000` fuzz vectors, `12` symbols packed per `uint64` SWAR register).
- **GPNC 1.750-Bit Vogel-Prime Spiral Compression** (`gpnc_prime_compression.py`): Walsh-Hadamard incoherence rotation + Vogel-Prime spiral quantization (`9.1429×` compression on canonical 7B weights: `13.03 GiB BF16 -> 1.43 GiB`) + exact zero-error carry-free RNS-CRT integer matrix multiplication + 64-bit Gödel-Prime Simplicial Mycelia.
- **36-Channel Discrete Fresnel OCDM ChirpBus** (`chirp_bus_ocdm.py`): Prime-slot orthogonal chirp division multiplexing (`+14.908 dB` SNR under `0 dB` AWGN, near-zero noiseless error).

## Included Artifacts

- `model_bf16.safetensors` (`10.93 MiB`) — Trained 5.65M-parameter local HNC v2 BF16 prototype checkpoint.
- `model_gpnc_1p75b.pt` (`4.38 MiB`) — 1.750-bit GPNC prime-compressed checkpoint.
- `verification_receipt.json` — Reproducible verification metrics.
- `ogham_wavepacket.py`, `gpnc_prime_compression.py`, `chirp_bus_ocdm.py` — Standalone MIT-licensed Python kernels.

## Related Repositories

- Canonical 7B Base Model: [`GaryLeckey/aureon-7b`](https://huggingface.co/GaryLeckey/aureon-7b)
- Modular LoRA Knowledge Hats: [`GaryLeckey/aureon-7b-knowledge-hats`](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats)
- Live Public Telemetry Space: [`spaces/GaryLeckey/aureon-os`](https://huggingface.co/spaces/GaryLeckey/aureon-os)
- Source Code: [`RA-CONSULTING/Aureon-OS`](https://github.com/RA-CONSULTING/Aureon-OS)
"""


def _build_aureon_public_readme(source_commit: str) -> str:
    base_readme = (REPO_ROOT / "mcp" / "aureon_public" / "README.md").read_text(encoding="utf-8")
    # Strip YAML frontmatter from mcp/aureon_public/README.md and replace with clean model-mirror frontmatter
    body = base_readme
    if body.startswith("---\n"):
        parts = body.split("---\n", 2)
        if len(parts) == 3:
            body = parts[2].lstrip()
    banner = f"""---
license: mit
tags:
  - mcp
  - aureon
  - hnc
---

**Code mirror, nothing runs here.** These files are synced from `mcp/aureon_public` in [RA-CONSULTING/Aureon-OS](https://github.com/RA-CONSULTING/Aureon-OS) (consolidated commit `{source_commit}`).

- **Live Telemetry Space**: [spaces/GaryLeckey/aureon-os](https://huggingface.co/spaces/GaryLeckey/aureon-os)
- **Canonical 7B Model**: [GaryLeckey/aureon-7b](https://huggingface.co/GaryLeckey/aureon-7b)
- **Modular LoRA Knowledge Hats**: [GaryLeckey/aureon-7b-knowledge-hats](https://huggingface.co/GaryLeckey/aureon-7b-knowledge-hats)
- **HNC Harmonic LLM v2**: [GaryLeckey/aureon-hnc-v2-ogham32](https://huggingface.co/GaryLeckey/aureon-hnc-v2-ogham32)
- **Isambard Datasets**: [aureon-isambard-data](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-data) · [aureon-isambard-runs](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-runs) · [aureon-isambard-archive](https://huggingface.co/datasets/GaryLeckey/aureon-isambard-archive)

---

"""
    return banner + body


def _collect_plan(source_commit: str, tmp_dir: Path) -> dict[str, dict[str, Any]]:
    """Build exact file maps for all 8 Hugging Face targets and scan all text bytes for secrets."""
    gen_hats_md = tmp_dir / "knowledge_hats_README.md"
    gen_hats_md.write_text(_build_knowledge_hats_readme(source_commit), encoding="utf-8")

    gen_hnc_v2_md = tmp_dir / "hnc_v2_README.md"
    gen_hnc_v2_md.write_text(_build_hnc_v2_readme(source_commit), encoding="utf-8")

    gen_public_md = tmp_dir / "aureon_public_README.md"
    gen_public_md.write_text(_build_aureon_public_readme(source_commit), encoding="utf-8")

    manifest_doc = {
        "schema": "aureon.huggingface_consolidated_release.v1",
        "generated_utc": _utc_now(),
        "github_repository": "RA-CONSULTING/Aureon-OS",
        "github_commit": source_commit,
        "canonical_7b_weight_sha256": "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb",
        "canonical_7b_weight_bytes": 13_990_806_664,
        "canonical_7b_base_revision": CANONICAL_MODEL_REV,
        "repositories": {
            "models": [
                "GaryLeckey/aureon-7b",
                "GaryLeckey/aureon-7b-knowledge-hats",
                "GaryLeckey/aureon-hnc-v2-ogham32",
                "GaryLeckey/aureon-public",
            ],
            "spaces": ["GaryLeckey/aureon-os"],
            "datasets": [
                "GaryLeckey/aureon-isambard-data",
                "GaryLeckey/aureon-isambard-runs",
                "GaryLeckey/aureon-isambard-archive",
            ],
        },
        "verified_benchmarks_included": sorted(
            p.name for p in (REPO_ROOT / "reports" / "benchmarks").glob("*.json")
        ),
        "governance": {
            "orders": 0,
            "observation_only": True,
            "external_cloud_llms": 0,
        },
    }
    gen_manifest = tmp_dir / "release_manifest_2026_12_29.json"
    gen_manifest.write_text(json.dumps(manifest_doc, indent=2) + "\n", encoding="utf-8")

    # Helper to map all regular files in a local folder under a remote prefix
    def _dir_map(local_dir: Path, remote_prefix: str, *, suffix_filter: tuple[str, ...] | None = None) -> dict[str, Path]:
        out: dict[str, Path] = {}
        if not local_dir.is_dir():
            return out
        for p in sorted(local_dir.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts or p.suffix == ".pyc":
                continue
            if suffix_filter and p.suffix not in suffix_filter:
                continue
            rel = p.relative_to(local_dir).as_posix()
            dest = f"{remote_prefix.rstrip('/')}/{rel}" if remote_prefix else rel
            out[dest] = p
        return out

    # 1. GaryLeckey/aureon-7b (NEVER touches model.safetensors or the 8 canonical base metadata files!)
    aureon_7b_files: dict[str, Path] = {
        "README.md": REPO_ROOT / "huggingface" / "aureon-7b" / "README.md",
        "adapters/aureon_lora.py": REPO_ROOT / "training" / "aureon_lora.py",
        "benchmarks/internal_coding_hat_and_otf_benchmark.json": REPO_ROOT / "reports" / "benchmarks" / "internal_coding_hat_and_otf_benchmark.json",
    }
    aureon_7b_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "conversational_lora", "adapters/conversational_lora"))
    aureon_7b_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "coding_lora", "adapters/coding_lora"))
    aureon_7b_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "gpnc_residual_lora", "adapters/gpnc_residual_lora"))
    aureon_7b_files.update(_dir_map(REPO_ROOT / "models" / "aureon-hnc-v2-ogham32", "hnc_v2_ogham32"))

    # 2. GaryLeckey/aureon-7b-knowledge-hats
    hats_files: dict[str, Path] = {
        "README.md": gen_hats_md,
        "aureon_lora.py": REPO_ROOT / "training" / "aureon_lora.py",
        "benchmarks/internal_coding_hat_and_otf_benchmark.json": REPO_ROOT / "reports" / "benchmarks" / "internal_coding_hat_and_otf_benchmark.json",
        "benchmarks/aureon_7b_hnc_research_lora_benchmark.json": REPO_ROOT / "reports" / "benchmarks" / "aureon_7b_hnc_research_lora_benchmark.json",
    }
    hats_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "conversational_lora", "conversational_lora"))
    hats_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "coding_lora", "coding_lora"))
    hats_files.update(_dir_map(REPO_ROOT / "models" / "aureon-7b-v65k" / "gpnc_residual_lora", "gpnc_residual_lora"))

    # 3. GaryLeckey/aureon-hnc-v2-ogham32
    hnc_v2_files: dict[str, Path] = {
        "README.md": gen_hnc_v2_md,
        "ogham_wavepacket.py": REPO_ROOT / "aureon" / "decoders" / "ogham_wavepacket.py",
        "gpnc_prime_compression.py": REPO_ROOT / "aureon" / "core" / "gpnc_prime_compression.py",
        "chirp_bus_ocdm.py": REPO_ROOT / "aureon" / "core" / "chirp_bus_ocdm.py",
    }
    hnc_v2_files.update(_dir_map(REPO_ROOT / "models" / "aureon-hnc-v2-ogham32", ""))

    # 4. GaryLeckey/aureon-public (mirror of mcp/aureon_public/)
    public_files = _dir_map(REPO_ROOT / "mcp" / "aureon_public", "")
    public_files["README.md"] = gen_public_md

    # 5. GaryLeckey/aureon-isambard-data (Dataset)
    data_files: dict[str, Path] = {
        "README.md": REPO_ROOT / "huggingface" / "aureon-isambard-data" / "README.md",
        "sft/aureon_hnc_full_research_sft.jsonl": REPO_ROOT / "training" / "sft" / "aureon_hnc_full_research_sft.jsonl",
        "sft/aureon_coding_sft.jsonl": REPO_ROOT / "training" / "sft" / "aureon_coding_sft.jsonl",
        "tokenizer/aureon_tokenizer.json": REPO_ROOT / "models" / "aureon-7b-v65k" / "hf" / "tokenizer.json",
    }
    data_files.update(_dir_map(REPO_ROOT / "docs" / "research" / "compendiums", "compendiums", suffix_filter=(".md",)))

    # 6. GaryLeckey/aureon-isambard-runs (Dataset)
    runs_files: dict[str, Path] = {
        "README.md": REPO_ROOT / "huggingface" / "aureon-isambard-runs" / "README.md",
        "adapters/conversational_lora/adapter_config.json": REPO_ROOT / "models" / "aureon-7b-v65k" / "conversational_lora" / "adapter_config.json",
        "adapters/coding_lora/adapter_config.json": REPO_ROOT / "models" / "aureon-7b-v65k" / "coding_lora" / "adapter_config.json",
        "adapters/gpnc_residual_lora/adapter_config.json": REPO_ROOT / "models" / "aureon-7b-v65k" / "gpnc_residual_lora" / "adapter_config.json",
    }
    runs_files.update(_dir_map(REPO_ROOT / "reports" / "benchmarks", "benchmarks", suffix_filter=(".json",)))

    # 7. GaryLeckey/aureon-isambard-archive (Dataset)
    archive_files: dict[str, Path] = {
        "README.md": REPO_ROOT / "huggingface" / "aureon-isambard-archive" / "README.md",
        "release_manifest_2026_12_29.json": gen_manifest,
    }
    archive_files.update(_dir_map(REPO_ROOT / "docs" / "research" / "compendiums", "compendiums", suffix_filter=(".md",)))
    for hw_receipt in sorted((REPO_ROOT / "hardware").glob("*/*_VERIFICATION_RECEIPT.json")):
        archive_files[f"hardware_verification/{hw_receipt.parent.name}_{hw_receipt.name}"] = hw_receipt

    targets: dict[str, dict[str, Any]] = {
        "GaryLeckey/aureon-7b": {"repo_type": "model", "create": False, "files": aureon_7b_files},
        "GaryLeckey/aureon-7b-knowledge-hats": {"repo_type": "model", "create": True, "files": hats_files},
        "GaryLeckey/aureon-hnc-v2-ogham32": {"repo_type": "model", "create": True, "files": hnc_v2_files},
        "GaryLeckey/aureon-public": {"repo_type": "model", "create": False, "files": public_files},
        "GaryLeckey/aureon-isambard-data": {"repo_type": "dataset", "create": False, "files": data_files},
        "GaryLeckey/aureon-isambard-runs": {"repo_type": "dataset", "create": False, "files": runs_files},
        "GaryLeckey/aureon-isambard-archive": {"repo_type": "dataset", "create": False, "files": archive_files},
    }

    # Verify every file exists and passes secret scanning before any upload
    for repo_id, spec in targets.items():
        for remote_path, local_path in spec["files"].items():
            if not local_path.is_file():
                raise FileNotFoundError(f"Missing local file for {repo_id}:{remote_path} -> {local_path}")
            _scan_bytes_for_secrets(f"{repo_id}:{remote_path}", local_path.read_bytes())

    return targets


def _publish_space_git_blob_delta(
    api: Any,
    source_commit: str,
    model_revision: str,
) -> dict[str, Any]:
    """Commit only the exact Git-blob SHA-1 / LFS-SHA-256 delta to GaryLeckey/aureon-os Space.

    Uses the exact same allowlist, overrides, required-path gate, and secret scanner as
    `deploy/huggingface/publish_space.py`, while avoiding re-uploading ~6,500 unchanged files
    so Hugging Face's 1 GB per-Space storage cap is respected without squashing Space history.
    """
    from deploy.huggingface import publish_space
    from huggingface_hub import CommitOperationAdd, CommitOperationDelete, HfApi

    # Anonymous check proves the pinned canonical model revision is publicly readable
    anon = HfApi(token=False)
    model_info = anon.model_info(repo_id=publish_space.MODEL_REPOSITORY, revision=model_revision)
    if getattr(model_info, "private", False):
        raise RuntimeError("Space publication requires a publicly readable model")
    if getattr(model_info, "sha", None) != model_revision:
        raise RuntimeError("anonymous model_info did not resolve the exact requested model_revision")

    entries = publish_space._selected_entries(publish_space._tree_entries(REPO_ROOT, source_commit))
    entry_by_path = {e.path: e for e in entries}
    final_map: dict[str, str] = {e.path: e.oid for e in entries}
    for src, dst in publish_space.OVERRIDES.items():
        if src not in entry_by_path:
            raise RuntimeError(f"Required Space override missing from HEAD: {src}")
        final_map[dst] = entry_by_path[src].oid

    missing = sorted(publish_space.REQUIRED_PATHS - set(final_map.keys()))
    if missing:
        raise RuntimeError(f"Space source is incomplete: {missing}")

    remote_info = api.repo_info(publish_space.SPACE_REPOSITORY, repo_type="space", files_metadata=True)
    remote = {s.rfilename: s for s in (remote_info.siblings or [])}

    ops: list[Any] = []
    added_or_updated = 0
    changed_bytes = 0

    with publish_space._blob_reader(REPO_ROOT) as read_blob:
        for path, oid in sorted(final_map.items()):
            rem = remote.get(path)
            if rem is not None and getattr(rem, "blob_id", None) == oid:
                continue
            content = read_blob(oid)
            publish_space._refuse_secret_content(path, content)
            lfs = getattr(rem, "lfs", None) if rem is not None else None
            lfs_sha = (lfs.get("sha256") if isinstance(lfs, dict) else getattr(lfs, "sha256", None)) if lfs else None
            if lfs_sha and hashlib.sha256(content).hexdigest() == lfs_sha:
                continue
            ops.append(CommitOperationAdd(path_in_repo=path, path_or_fileobj=content))
            added_or_updated += 1
            changed_bytes += len(content)

    to_delete = sorted(set(remote.keys()) - set(final_map.keys()) - {".gitattributes"})
    for del_path in to_delete:
        ops.append(CommitOperationDelete(path_in_repo=del_path))

    if ops:
        print(
            f"[hf-sync] Committing exact Space delta to {publish_space.SPACE_REPOSITORY}: "
            f"+/~{added_or_updated} files ({changed_bytes / (1024 * 1024):.2f} MB), -{len(to_delete)} stale files...",
            flush=True,
        )
        commit_info = api.create_commit(
            repo_id=publish_space.SPACE_REPOSITORY,
            repo_type="space",
            operations=ops,
            commit_message=f"Publish Aureon OS from source {source_commit}",
        )
        space_commit = str(getattr(commit_info, "oid", None) or getattr(commit_info, "sha", None) or "")
    else:
        space_commit = str(getattr(remote_info, "sha", "") or "")

    api.add_space_variable(
        repo_id=publish_space.SPACE_REPOSITORY,
        key=publish_space.MODEL_VARIABLE,
        value=model_revision,
    )
    return {
        "space_commit": space_commit,
        "file_count": len(final_map),
        "delta_files_uploaded": added_or_updated,
        "delta_mb": round(changed_bytes / (1024 * 1024), 3),
        "legacy_files_deleted": to_delete,
        "model_revision": model_revision,
        "hardware": {
            "requested": None,
            "request_accepted": False,
            "activated": False,
            "running_verified": False,
            "sleep_time": None,
        },
    }


def _verify_public_url(repo_id: str, repo_type: str) -> dict[str, Any]:
    prefix = "" if repo_type == "model" else f"{repo_type}s/"
    url = f"https://huggingface.co/{prefix}{repo_id}/raw/main/README.md"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Aureon-OS-HF-Verifier/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read()
            return {"url": f"https://huggingface.co/{prefix}{repo_id}", "readme_status": resp.status, "readme_bytes": len(body)}
    except Exception as exc:
        return {"url": f"https://huggingface.co/{prefix}{repo_id}", "readme_status": 0, "error": f"{type(exc).__name__}: {exc}"}


def _verify_all_8_public_repos() -> dict[str, dict[str, Any]]:
    from huggingface_hub import HfApi

    anon = HfApi(token=False)
    all_repos = [
        ("model", "GaryLeckey/aureon-7b"),
        ("model", "GaryLeckey/aureon-7b-knowledge-hats"),
        ("model", "GaryLeckey/aureon-hnc-v2-ogham32"),
        ("model", "GaryLeckey/aureon-public"),
        ("dataset", "GaryLeckey/aureon-isambard-data"),
        ("dataset", "GaryLeckey/aureon-isambard-runs"),
        ("dataset", "GaryLeckey/aureon-isambard-archive"),
        ("space", "GaryLeckey/aureon-os"),
    ]
    verified: dict[str, dict[str, Any]] = {}
    for rtype, rid in all_repos:
        info = anon.repo_info(rid, repo_type=rtype)
        v = _verify_public_url(rid, rtype)
        verified[rid] = {
            "repo_type": rtype,
            "commit_oid": str(info.sha or ""),
            "private": bool(info.private),
            "remote_files_count": len(info.siblings or []),
            **v,
        }
    return verified


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Validate all 8 targets & Space staging offline without Hub writes.")
    parser.add_argument("--execute", action="store_true", help="Upload all 8 repositories to Hugging Face Hub as GaryLeckey.")
    parser.add_argument("--skip-space", action="store_true", help="Skip Space upload (only update models & datasets).")
    parser.add_argument("--space-only", action="store_true", help="Only delta-publish GaryLeckey/aureon-os Space and verify all 8 repos.")
    args = parser.parse_args(argv)

    if not args.dry_run and not args.execute:
        args.dry_run = True

    from deploy.huggingface import publish_space

    source_commit = _git_head()
    with tempfile.TemporaryDirectory(prefix="aureon-hf-sync-") as td:
        tmp_dir = Path(td)
        targets = _collect_plan(source_commit, tmp_dir)

        if args.dry_run and not args.execute:
            space_dry = publish_space.publish_space(
                REPO_ROOT,
                model_revision=CANONICAL_MODEL_REV,
                publish=False,
            )
            summary = {
                "dry_run": True,
                "source_commit": source_commit,
                "secret_scan": "passed",
                "targets": {
                    rid: {
                        "repo_type": spec["repo_type"],
                        "create_if_missing": spec["create"],
                        "file_count": len(spec["files"]),
                        "total_mb": round(sum(p.stat().st_size for p in spec["files"].values()) / (1024 * 1024), 2),
                    }
                    for rid, spec in targets.items()
                },
                "GaryLeckey/aureon-os": {
                    "repo_type": "space",
                    "file_count": space_dry["file_count"],
                    "model_revision": CANONICAL_MODEL_REV,
                },
            }
            print(json.dumps(summary, indent=2, sort_keys=True))
            return 0

        # Execute mode
        token = _load_hf_token()
        if not token:
            print(json.dumps({"ok": False, "error": "HF_TOKEN not found in env, .env, or ~/.cache/huggingface/token"}))
            return 2

        from huggingface_hub import CommitOperationAdd, HfApi

        api = HfApi(token=token)
        who = api.whoami()
        if who.get("name") != EXPECTED_OWNER:
            print(json.dumps({"ok": False, "error": f"Token owner must be {EXPECTED_OWNER}, got {who.get('name')}"}))
            return 2

        results: dict[str, Any] = {}
        if not args.space_only:
            for repo_id, spec in targets.items():
                repo_type = spec["repo_type"]
                if spec["create"]:
                    api.create_repo(repo_id=repo_id, repo_type=repo_type, private=False, exist_ok=True)
                ops = [
                    CommitOperationAdd(path_in_repo=remote_path, path_or_fileobj=str(local_path))
                    for remote_path, local_path in sorted(spec["files"].items())
                ]
                print(f"[hf-sync] Committing {len(ops)} files to [{repo_type}] {repo_id}...", flush=True)
                commit_info = api.create_commit(
                    repo_id=repo_id,
                    repo_type=repo_type,
                    operations=ops,
                    commit_message=f"Update {repo_id} from RA-CONSULTING/Aureon-OS@{source_commit[:12]}",
                )
                oid = getattr(commit_info, "oid", None) or getattr(commit_info, "commit_url", "")
                verify = _verify_public_url(repo_id, repo_type)
                results[repo_id] = {
                    "repo_type": repo_type,
                    "files_uploaded": len(ops),
                    "commit_oid": str(oid),
                    **verify,
                }
                print(f"  -> OK oid={str(oid)[:12]} readme_http={verify.get('readme_status')}", flush=True)

        space_meta: dict[str, Any] | None = None
        if not args.skip_space:
            print("[hf-sync] Publishing live Docker Space GaryLeckey/aureon-os (Git-blob delta)...", flush=True)
            space_meta = _publish_space_git_blob_delta(api, source_commit, CANONICAL_MODEL_REV)
            print(
                f"  -> OK space_commit={space_meta['space_commit'][:12]} "
                f"staged={space_meta['file_count']} delta_uploaded={space_meta['delta_files_uploaded']} "
                f"({space_meta['delta_mb']} MB) deleted_legacy={len(space_meta['legacy_files_deleted'])}",
                flush=True,
            )

        verified_all = _verify_all_8_public_repos()
        for rid, vinfo in verified_all.items():
            merged = dict(results.get(rid) or {})
            merged.update(vinfo)
            if rid == "GaryLeckey/aureon-os" and space_meta is not None:
                merged["files_staged"] = space_meta["file_count"]
                merged["delta_files_uploaded"] = space_meta["delta_files_uploaded"]
                merged["delta_mb"] = space_meta["delta_mb"]
                merged["legacy_files_deleted"] = len(space_meta["legacy_files_deleted"])
                merged["model_revision"] = space_meta["model_revision"]
                merged["hardware"] = space_meta["hardware"]
            results[rid] = merged

        receipt = {
            "schema": "aureon.huggingface_sync_receipt.v1",
            "timestamp_utc": _utc_now(),
            "owner": EXPECTED_OWNER,
            "github_repository": "RA-CONSULTING/Aureon-OS",
            "github_source_commit": source_commit,
            "canonical_7b_base_revision": CANONICAL_MODEL_REV,
            "canonical_7b_weight_sha256": "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb",
            "repositories_updated": len(results),
            "results": results,
        }
        RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
        RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"\nSaved receipt: {RECEIPT_PATH}", flush=True)
        print(json.dumps(receipt, indent=2, sort_keys=True))
        all_ok = all(
            v.get("readme_status") == 200 and v.get("private") is False
            for v in results.values()
        )
        return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
