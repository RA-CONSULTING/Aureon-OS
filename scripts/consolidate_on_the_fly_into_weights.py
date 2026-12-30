#!/usr/bin/env python3
"""Consolidate Crystallized On-The-Fly Runtime Discoveries into Flagship Aureon-7B SFT Corpus.

Merges SHA-256 deduplicated, anti-slop verified runtime discoveries from:
  - `state/flagship_on_the_fly_replay.jsonl` (physics, Layer 01 world syntheses, long-form reports, code)
  - `state/coding_on_the_fly_replay.jsonl` (Test-Pilot verified Python coding skills)
directly into `training/sft/aureon_flagship_master_sft.jsonl` (or `--out`) so a single
continual Rank-32 QLoRA pass permanently absorbs newly discovered runtime knowledge into
Flagship Aureon-7B's neural weights while leaving canonical Isambard-AI base weights untouched.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.intelligence.flagship_aureon_llm import FLAGSHIP_SYSTEM_PROMPT

DEFAULT_BASE_SFT = REPO_ROOT / "training" / "sft" / "aureon_flagship_master_sft.jsonl"
DEFAULT_FLAGSHIP_REPLAY = REPO_ROOT / "state" / "flagship_on_the_fly_replay.jsonl"
DEFAULT_CODING_REPLAY = REPO_ROOT / "state" / "coding_on_the_fly_replay.jsonl"


def _row_signature(messages: List[Dict[str, Any]], response: str) -> str:
    user_turns = [str(m.get("content") or "").strip().lower() for m in messages if m.get("role") == "user"]
    key = "||".join(re.sub(r"\s+", " ", u)[:400] for u in user_turns) + "##" + re.sub(r"\s+", " ", response.lower())[:260]
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def consolidate_replay_into_sft(
    *,
    base_sft_path: Path = DEFAULT_BASE_SFT,
    flagship_replay_path: Path = DEFAULT_FLAGSHIP_REPLAY,
    coding_replay_path: Path = DEFAULT_CODING_REPLAY,
    out_sft_path: Path | None = None,
) -> Dict[str, Any]:
    target_out = Path(out_sft_path or base_sft_path)
    seen_sigs: set[str] = set()
    merged_rows: List[Dict[str, Any]] = []

    if base_sft_path.is_file():
        for ln in base_sft_path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            rec = json.loads(ln)
            msgs = rec.get("messages") or []
            resp = str(rec.get("response") or "").strip()
            if not msgs or not resp:
                continue
            sig = _row_signature(msgs, resp)
            if sig not in seen_sigs:
                seen_sigs.add(sig)
                merged_rows.append(rec)

    base_count = len(merged_rows)
    added_flagship = 0
    added_coding = 0

    for src_path, kind in ((flagship_replay_path, "flagship"), (coding_replay_path, "coding")):
        if not src_path.is_file():
            continue
        for ln in src_path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rec = json.loads(ln)
            except Exception:
                continue
            msgs = rec.get("messages") or []
            resp = str(rec.get("response") or "").strip()
            if not msgs and rec.get("prompt"):
                msgs = [
                    {"role": "system", "content": FLAGSHIP_SYSTEM_PROMPT},
                    {"role": "user", "content": str(rec["prompt"]).strip()},
                ]
            if not msgs or not resp:
                continue
            sig = _row_signature(msgs, resp)
            if sig in seen_sigs:
                continue
            seen_sigs.add(sig)
            merged_rows.append(
                {
                    "id": rec.get("id") or f"otf_{kind}_{sig[:12]}",
                    "category": rec.get("category") or f"crystallized_{kind}_otf",
                    "messages": msgs,
                    "response": resp,
                }
            )
            if kind == "flagship":
                added_flagship += 1
            else:
                added_coding += 1

    target_out.parent.mkdir(parents=True, exist_ok=True)
    with target_out.open("w", encoding="utf-8") as fh:
        for row in merged_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    return {
        "base_rows": base_count,
        "added_flagship_replay_rows": added_flagship,
        "added_coding_replay_rows": added_coding,
        "total_rows": len(merged_rows),
        "out_sft_path": str(target_out),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Consolidate On-The-Fly runtime replay into Flagship SFT corpus")
    ap.add_argument("--base-sft", default=str(DEFAULT_BASE_SFT))
    ap.add_argument("--flagship-replay", default=str(DEFAULT_FLAGSHIP_REPLAY))
    ap.add_argument("--coding-replay", default=str(DEFAULT_CODING_REPLAY))
    ap.add_argument("--out", default="")
    ap.add_argument("--train", action="store_true", help="Run 1-epoch continual Rank-32 QLoRA update after merging")
    args = ap.parse_args()

    receipt = consolidate_replay_into_sft(
        base_sft_path=Path(args.base_sft),
        flagship_replay_path=Path(args.flagship_replay),
        coding_replay_path=Path(args.coding_replay),
        out_sft_path=Path(args.out) if args.out else None,
    )
    print(json.dumps(receipt, indent=2), flush=True)

    if args.train and (receipt["added_flagship_replay_rows"] + receipt["added_coding_replay_rows"] > 0):
        cmd = [
            sys.executable,
            str(REPO_ROOT / "training" / "train_conversational_lora.py"),
            "--data",
            receipt["out_sft_path"],
            "--out",
            str(REPO_ROOT / "runs" / "aureon-7b-v65k" / "unified_flagship_lora"),
            "--resume-lora",
            str(REPO_ROOT / "runs" / "aureon-7b-v65k" / "unified_flagship_lora"),
            "--mirror-sharded-out",
            str(REPO_ROOT / "models" / "aureon-7b-v65k" / "unified_flagship_lora"),
            "--r",
            "32",
            "--alpha",
            "64.0",
            "--seq-len",
            "1280",
            "--batch-size",
            "1",
            "--grad-accum",
            "8",
            "--epochs",
            "1",
            "--lr",
            "5.0e-5",
        ]
        return subprocess.call(cmd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
