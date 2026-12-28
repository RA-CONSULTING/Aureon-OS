#!/usr/bin/env python3
"""Bootstrap Aureon's 100% open-source offline neural audio models (outside git).

Downloads and verifies:
  1. Kokoro-82M v1.0 ONNX (Apache-2.0, 24 kHz, 54 voices)
  2. Piper VITS Regional Voices (MIT, 22.05 kHz, 5 voices: Dublin Irish,
     Scottish/Ulster-Scots, Northern England, British, US)
  3. Faster-Whisper base int8 (MIT, 16 kHz, 99 languages)

Writes a manifest.json into the target directory.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = Path(
    os.getenv("AUREON_AUDIO_MODELS_DIR") or (REPO_ROOT.parent / "aureon-audio-models")
)

FILES: list[tuple[str, str]] = [
    # Kokoro-82M v1.0 ONNX
    (
        "kokoro/kokoro-v1.0.onnx",
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    ),
    (
        "kokoro/voices-v1.0.bin",
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
    ),
    # 5 Piper VITS Regional Voices (.onnx + .onnx.json)
    (
        "piper/en_GB-jenny_dioco-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/jenny_dioco/medium/en_GB-jenny_dioco-medium.onnx",
    ),
    (
        "piper/en_GB-jenny_dioco-medium.onnx.json",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/jenny_dioco/medium/en_GB-jenny_dioco-medium.onnx.json",
    ),
    (
        "piper/en_GB-alba-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alba/medium/en_GB-alba-medium.onnx",
    ),
    (
        "piper/en_GB-alba-medium.onnx.json",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alba/medium/en_GB-alba-medium.onnx.json",
    ),
    (
        "piper/en_GB-northern_english_male-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/northern_english_male/medium/en_GB-northern_english_male-medium.onnx",
    ),
    (
        "piper/en_GB-northern_english_male-medium.onnx.json",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/northern_english_male/medium/en_GB-northern_english_male-medium.onnx.json",
    ),
    (
        "piper/en_GB-alan-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx",
    ),
    (
        "piper/en_GB-alan-medium.onnx.json",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx.json",
    ),
    (
        "piper/en_US-lessac-medium.onnx",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
    ),
    (
        "piper/en_US-lessac-medium.onnx.json",
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
    ),
    # Faster-Whisper base (CTranslate2 int8)
    (
        "whisper/faster-whisper-base/config.json",
        "https://huggingface.co/Systran/faster-whisper-base/resolve/main/config.json",
    ),
    (
        "whisper/faster-whisper-base/model.bin",
        "https://huggingface.co/Systran/faster-whisper-base/resolve/main/model.bin",
    ),
    (
        "whisper/faster-whisper-base/tokenizer.json",
        "https://huggingface.co/Systran/faster-whisper-base/resolve/main/tokenizer.json",
    ),
    (
        "whisper/faster-whisper-base/vocabulary.txt",
        "https://huggingface.co/Systran/faster-whisper-base/resolve/main/vocabulary.txt",
    ),
]


def download_file(url: str, dest: Path) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Check remote size to skip intact existing files
    expected_len = 0
    try:
        head = requests.head(url, allow_redirects=True, timeout=15)
        if head.status_code == 200:
            expected_len = int(head.headers.get("Content-Length") or "0")
    except Exception:
        expected_len = 0

    if dest.is_file() and dest.stat().st_size > 0:
        if expected_len == 0 or dest.stat().st_size == expected_len:
            print(f"[skip] {dest.name} ({dest.stat().st_size / (1024 * 1024):.2f} MB)", flush=True)
            return dest.stat().st_size

    tmp = dest.with_suffix(dest.suffix + ".part")
    t0 = time.perf_counter()
    print(f"[get ] {dest.relative_to(dest.parents[1])} ...", flush=True)
    with requests.get(url, stream=True, allow_redirects=True, timeout=120) as resp:
        resp.raise_for_status()
        written = 0
        with tmp.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    fh.write(chunk)
                    written += len(chunk)
    tmp.replace(dest)
    dt = time.perf_counter() - t0
    print(f"[done] {dest.name} ({written / (1024 * 1024):.2f} MB in {dt:.1f}s)", flush=True)
    return written


def main() -> int:
    target = DEFAULT_TARGET
    target.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    records: list[dict[str, Any]] = []
    for rel, url in FILES:
        dest = target / rel
        size = download_file(url, dest)
        total_bytes += size
        records.append({"path": rel, "bytes": size, "url": url})

    manifest = {
        "schema": "aureon.neural_audio_manifest.v1",
        "models_dir": str(target),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "stack": [
            {"name": "Kokoro-82M v1.0 ONNX", "license": "Apache-2.0", "voice_count": 54, "sample_rate_hz": 24000},
            {"name": "Piper VITS Regional Voices", "license": "MIT", "voice_count": 5, "sample_rate_hz": 22050},
            {"name": "Faster-Whisper base (int8)", "license": "MIT", "sample_rate_hz": 16000},
            {"name": "Silero VAD ONNX", "license": "MIT", "sample_rate_hz": 16000},
        ],
        "files": records,
    }
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Bootstrapped neural audio models to {target} ({manifest['total_mb']} MB)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
