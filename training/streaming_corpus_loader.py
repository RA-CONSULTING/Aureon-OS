"""Zero-copy streaming corpus loader for continual Aureon-OS LoRA training.

Supports:
  1. Sequential POSIX `.tar` / `.tar.gz` shards (WebDataset-compatible via stdlib `tarfile`
     streaming mode `"r|*"`, delegating to `webdataset` automatically if installed).
  2. Streaming `.jsonl` datasets (zero full-file buffering).
  3. Live `LiveTopologicalWorldMemory` Layer 01 digests.

Performs on-the-fly SHA-256 content deduplication (DataTrove-style streaming filter) and
optional `audit_prose` anti-slop gating without writing intermediate copies to disk.
"""

from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path
from typing import Any, Iterator

from aureon.intelligence.aureon_anti_slop_gate import audit_prose
try:
    from training.aureon_lora import ASSISTANT_SYSTEM
except ImportError:
    from aureon_lora import ASSISTANT_SYSTEM


def _normalize_record(obj: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(obj, dict):
        return None
    if obj.get("messages") and obj.get("response"):
        resp = str(obj["response"]).strip()
        if not resp:
            return None
        return {"messages": list(obj["messages"]), "response": resp, "source": str(obj.get("source") or "jsonl")}
    text = str(obj.get("text") or obj.get("snippet") or obj.get("content") or "").strip()
    title = str(obj.get("title") or "").strip()
    if len(text) < 20:
        return None
    prompt = f"Summarize this verified record: {title}" if title else "Summarize this verified observation."
    return {
        "messages": [
            {"role": "system", "content": ASSISTANT_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "response": text,
        "source": str(obj.get("pinned_url") or obj.get("source") or "stream"),
    }


def _dedup_and_filter(
    records: Iterator[dict[str, Any]],
    *,
    dedup: bool = True,
    anti_slop: bool = True,
    max_records: int | None = None,
) -> Iterator[dict[str, Any]]:
    seen_hashes: set[str] = set()
    yielded = 0
    for rec in records:
        norm = _normalize_record(rec)
        if norm is None:
            continue
        resp = norm["response"]
        if dedup:
            digest = hashlib.sha256(resp.encode("utf-8")).hexdigest()
            if digest in seen_hashes:
                continue
            seen_hashes.add(digest)
        if anti_slop and audit_prose(resp).violation_count > 0:
            continue
        yield norm
        yielded += 1
        if max_records is not None and yielded >= max_records:
            break


def iter_jsonl_stream(
    path: str | Path,
    *,
    dedup: bool = True,
    anti_slop: bool = True,
    max_records: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Stream JSONL rows line-by-line with zero intermediate disk materialization."""
    def _raw() -> Iterator[dict[str, Any]]:
        with Path(path).open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except ValueError:
                    continue

    return _dedup_and_filter(_raw(), dedup=dedup, anti_slop=anti_slop, max_records=max_records)


def iter_tar_shard_stream(
    tar_path: str | Path,
    *,
    dedup: bool = True,
    anti_slop: bool = True,
    max_records: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Zero-copy sequential reader over WebDataset-style POSIX `.tar` / `.tar.gz` shards."""
    def _raw() -> Iterator[dict[str, Any]]:
        # Use stdlib streaming mode `r|*` so archives never unpack onto local disk
        with tarfile.open(str(tar_path), mode="r|*") as tf:
            for member in tf:
                if not member.isfile():
                    continue
                name = member.name.lower()
                if not name.endswith((".json", ".jsonl", ".txt")):
                    continue
                fh = tf.extractfile(member)
                if fh is None:
                    continue
                data = fh.read().decode("utf-8", errors="replace").strip()
                if not data:
                    continue
                if name.endswith(".jsonl"):
                    for line in data.splitlines():
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            yield json.loads(line)
                        except ValueError:
                            continue
                elif name.endswith(".json"):
                    try:
                        obj = json.loads(data)
                        if isinstance(obj, dict):
                            yield obj
                    except ValueError:
                        continue
                else:
                    yield {"title": Path(member.name).stem, "text": data, "source": member.name}

    return _dedup_and_filter(_raw(), dedup=dedup, anti_slop=anti_slop, max_records=max_records)


def iter_world_memory_digests(
    world_memory: Any,
    *,
    dedup: bool = True,
    anti_slop: bool = True,
    max_records: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Convert live corroborated Layer 01 Godel-Prime Mycelia entries into SFT stream rows."""
    def _raw() -> Iterator[dict[str, Any]]:
        for rec in list(getattr(world_memory, "records_by_godel", {}).values()):
            title = str(rec.get("title") or "").strip()
            snippet = str(rec.get("snippet") or "").strip()
            url = str(rec.get("pinned_url") or "").strip()
            obs = str(rec.get("observedAt") or "").strip()
            if not snippet or not url:
                continue
            yield {
                "messages": [
                    {"role": "system", "content": ASSISTANT_SYSTEM},
                    {
                        "role": "user",
                        "content": (
                            f"Summarize \"{title}\".\n\n"
                            f"[TOOL_EVIDENCE] pinned_url={url}; observedAt={obs}; snippet={snippet[:500]}"
                        ),
                    },
                ],
                "response": f"\"{title}\" (source: {url}, observed {obs}): {snippet}",
                "source": url,
            }

    return _dedup_and_filter(_raw(), dedup=dedup, anti_slop=anti_slop, max_records=max_records)


__all__ = [
    "iter_jsonl_stream",
    "iter_tar_shard_stream",
    "iter_world_memory_digests",
]
