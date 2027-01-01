#!/usr/bin/env python3
"""Multimodal Video-to-Text Converter & On-the-Fly Self-Learning Engine for Aureon-OS.

Converts any local video (MP4, MKV, WebM, MOV, AVI) or audio file into rich, timestamped
multimodal text and feeds the extracted lessons straight into Aureon's living memory so
Aureon continuously learns on the fly how to become the best version of itself:

  1. Local Speech-to-Text (STT):
     - Extracts exact 16 kHz mono PCM via bundled `imageio_ffmpeg` + stdlib `wave` (zero PyAV issues)
     - Transcribes locally with `faster-whisper` (`tiny.en` / `base.en` int8 — 100% offline, zero cloud APIs)
  2. Visual Scene Detection + On-Screen Neural OCR:
     - Samples deduplicated keyframes across the video using OpenCV (`cv2.VideoCapture`) + 64-bit `dHash`
     - Extracts slide titles, terminal commands, code snippets, diagrams & UI labels with `RapidOCR` ONNX
  3. Chronological Multimodal Fusion & Disk Export:
     - Merges `[MM:SS]` Spoken Audio + On-Screen OCR into clean `.txt`, `.md`, and `.json` dossiers
  4. On-the-Fly Self-Improvement Synthesis ("Best Version of Itself"):
     - Extracts key concepts, concrete self-improvement directives, target Aureon organs, and SFT Q&A lessons
  5. Permanent Collective Assimilation:
     - Borg Video Learning Vault (`state/borg_video_learning_vault.jsonl`)
     - Layer 01 -> 5-bit Ogham32 -> 36-ch OCDM ChirpBus -> 64-bit Gödel-Prime Physarum Mycelia
     - Continual On-the-Fly SFT Replay Crystallizer (`crystallize_flagship_on_the_fly_turn`)
     - `ThoughtBus` broadcast (`aureon.video.knowledge_assimilated`)
  6. Folder Batch Feeder (`feed_videos_directory_to_learn`):
     - Feeds entire folders of videos automatically with SHA-256 deduplication so new videos are learned on the fly

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import hashlib
import json
import re
import subprocess
import tempfile
import threading
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_VIDEO_KNOWLEDGE_DIR = REPO_ROOT / "state" / "video_knowledge"
VIDEO_EXTENSIONS = frozenset({".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v", ".wav", ".mp3", ".m4a"})

_WHISPER_LOCK = threading.Lock()
_WHISPER_CACHE: Dict[str, Any] = {}

_STOP_WORDS = frozenset(
    {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has",
        "had", "not", "but", "can", "will", "about", "into", "over", "after", "before", "under",
        "between", "through", "your", "our", "you", "they", "their", "there", "these", "those",
        "which", "while", "where", "when", "what", "who", "how", "all", "any", "both", "each",
        "more", "most", "other", "some", "such", "only", "own", "same", "than", "too", "very",
        "just", "also", "been", "being", "does", "did", "doing", "out", "its", "may", "might",
        "should", "would", "could", "like", "then", "now", "here", "today", "welcome", "click",
        "step", "one", "two", "three", "four", "five", "six", "let", "see", "make", "using",
        "onto", "next", "live", "local", "system", "systems", "application", "applications",
    }
)

_ORGAN_SIGNALS: Dict[str, tuple[str, ...]] = {
    "coding_workforce": ("code", "python", "rust", "cpp", "golang", "compiler", "binary", "ast", "refactor", "test", "api", "sqlite", "database", "algorithm"),
    "enterprise_suite_builder": ("crm", "saas", "invoice", "vat", "kanban", "governance", "audit", "treasury", "okr", "payroll", "boardroom", "fortune", "corporate", "grant"),
    "creative_media_research_station": ("design", "artwork", "svg", "color", "palette", "contrast", "ocr", "vision", "opencv", "camera", "video", "ffmpeg", "storyboard", "animation", "ux", "ui"),
    "hnc_mirror_arena": ("competitor", "competition", "mirror", "probability", "bayesian", "coherence", "gamma", "ping", "pong", "benchmark", "market", "strategy", "win"),
    "borg_replicator": ("borg", "assimilate", "vault", "skill", "learn", "knowledge", "mycelia", "recall", "playbook", "github", "open-source"),
    "self_governance": ("security", "sha256", "hash", "rbac", "gdpr", "compliance", "audit", "stage-0", "veto", "safety", "sovereign"),
    "interactive_build_interviewer": ("prompt", "interview", "schematic", "walkthrough", "setup", "guided", "onboarding", "tutorial", "human"),
}


def _fmt_ts(seconds: float) -> str:
    sec = max(0, int(round(seconds)))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(262_144)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _get_whisper_model(model_size: str = "tiny.en") -> Any:
    key = (model_size or "tiny.en").strip()
    with _WHISPER_LOCK:
        if key not in _WHISPER_CACHE:
            try:
                from faster_whisper import WhisperModel

                _WHISPER_CACHE[key] = WhisperModel(key, device="cpu", compute_type="int8")
            except Exception:
                _WHISPER_CACHE[key] = False
    val = _WHISPER_CACHE[key]
    return val if val is not False else None


def video_to_text_capabilities() -> Dict[str, Any]:
    """Report live local Speech-to-Text, FFmpeg, OpenCV, and RapidOCR readiness."""
    stt_ok = False
    stt_ver = ""
    try:
        import faster_whisper

        stt_ok = True
        stt_ver = str(getattr(faster_whisper, "__version__", "installed"))
    except Exception:
        pass

    ffmpeg_bin = ""
    try:
        import imageio_ffmpeg

        ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass

    from aureon.intelligence.creative_media_research_station import OCRAndVisualRecognizer

    vis_caps = OCRAndVisualRecognizer.capabilities()
    return {
        "ok": True,
        "stt_ready": stt_ok,
        "stt_engine": f"faster-whisper {stt_ver} (local int8)" if stt_ok else "unavailable",
        "ffmpeg_ready": bool(ffmpeg_bin and Path(ffmpeg_bin).is_file()),
        "opencv_ready": vis_caps["opencv_ready"],
        "neural_ocr_ready": vis_caps["neural_ocr_ready"],
        "orders": 0,
        "observation_only": True,
    }


def extract_audio_pcm_16k(
    media_path: str | Path,
    *,
    max_duration_sec: float | None = None,
) -> Dict[str, Any]:
    """Extract 16 kHz mono float32 PCM audio from any video/audio file via bundled ffmpeg (zero PyAV dependency)."""
    p = Path(media_path)
    if not p.is_file():
        return {"ok": False, "has_audio": False, "error": f"File not found: {media_path}"}
    try:
        import imageio_ffmpeg

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        return {"ok": False, "has_audio": False, "error": f"ffmpeg unavailable: {exc}"}

    with tempfile.TemporaryDirectory(prefix="aureon_v2t_aud_") as td:
        pcm_path = Path(td) / "audio_16k.s16"
        cmd = [ffmpeg_exe, "-y", "-v", "error"]
        if max_duration_sec is not None and float(max_duration_sec) > 0:
            cmd.extend(["-t", str(float(max_duration_sec))])
        cmd.extend(["-i", str(p), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", str(pcm_path)])
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
        if proc.returncode != 0 or not pcm_path.is_file() or pcm_path.stat().st_size < 3200:
            # Video may legitimately contain no audio track (e.g., silent screen capture / storyboard)
            return {
                "ok": True,
                "has_audio": False,
                "duration_sec": 0.0,
                "pcm": np.zeros(0, dtype=np.float32),
                "note": "no_audio_track_detected",
            }
        sr = 16000
        raw = pcm_path.read_bytes()
        raw = raw[: len(raw) - (len(raw) % 2)]
        pcm = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        dur = round(len(pcm) / float(sr), 2)
        rms = float(np.sqrt(np.mean(pcm * pcm))) if len(pcm) > 0 else 0.0
        return {
            "ok": True,
            "has_audio": len(pcm) >= 1600 and rms > 1e-4,
            "duration_sec": dur,
            "sample_rate": sr,
            "rms_energy": round(rms, 5),
            "pcm": pcm,
        }


def transcribe_pcm_local(
    pcm: np.ndarray,
    *,
    model_size: str = "tiny.en",
    beam_size: int = 1,
) -> Dict[str, Any]:
    """Transcribe a 16 kHz float32 numpy PCM array locally using faster-whisper."""
    t0 = time.perf_counter()
    if pcm is None or len(pcm) < 1600:
        return {"ok": True, "engine": "faster-whisper", "language": "en", "segments": [], "full_text": "", "word_count": 0, "elapsed_ms": 0}
    model = _get_whisper_model(model_size)
    if model is None:
        return {"ok": False, "engine": "unavailable", "segments": [], "full_text": "", "word_count": 0, "error": "faster-whisper model unavailable"}
    try:
        segs_iter, info = model.transcribe(pcm, beam_size=max(1, int(beam_size)), vad_filter=False)
        segments: List[Dict[str, Any]] = []
        texts: List[str] = []
        for s in segs_iter:
            txt = str(s.text or "").strip()
            if not txt:
                continue
            segments.append(
                {
                    "start": round(float(s.start), 2),
                    "end": round(float(s.end), 2),
                    "timestamp": f"[{_fmt_ts(float(s.start))} -> {_fmt_ts(float(s.end))}]",
                    "text": txt,
                }
            )
            texts.append(txt)
        full_txt = " ".join(texts).strip()
        return {
            "ok": True,
            "engine": f"faster-whisper:{model_size}",
            "language": str(getattr(info, "language", "en") or "en"),
            "duration_sec": round(float(getattr(info, "duration", len(pcm) / 16000.0)), 2),
            "segments": segments,
            "full_text": full_txt,
            "word_count": len(full_txt.split()),
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }
    except Exception as exc:
        return {"ok": False, "engine": f"faster-whisper:{model_size}", "segments": [], "full_text": "", "word_count": 0, "error": f"{type(exc).__name__}: {exc}"}


def extract_visual_scene_ocr(
    video_path: str | Path,
    *,
    max_keyframes: int = 8,
    max_duration_sec: float | None = None,
) -> Dict[str, Any]:
    """Sample deduplicated keyframes across a video via OpenCV and run RapidOCR ONNX to extract on-screen text."""
    from aureon.intelligence.creative_media_research_station import OCRAndVisualRecognizer

    p = Path(video_path)
    if not p.is_file() or p.suffix.lower() in (".wav", ".mp3", ".m4a"):
        return {"ok": True, "video_duration_sec": 0.0, "fps": 0.0, "frames_total": 0, "keyframes": [], "full_ocr_text": ""}

    t0 = time.perf_counter()
    try:
        import cv2
    except Exception as exc:
        return {"ok": False, "keyframes": [], "full_ocr_text": "", "error": f"opencv unavailable: {exc}"}

    cap = cv2.VideoCapture(str(p))
    if not cap.isOpened():
        return {"ok": False, "keyframes": [], "full_ocr_text": "", "error": f"Could not open video: {p.name}"}
    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 12.0)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        vid_dur = round(total_frames / max(1.0, fps), 2) if total_frames > 0 else 0.0
        eff_frames = total_frames
        if max_duration_sec is not None and float(max_duration_sec) > 0 and fps > 0:
            eff_frames = min(total_frames, max(1, int(float(max_duration_sec) * fps)))
        n_samples = max(1, min(int(max_keyframes), max(1, eff_frames)))
        sample_indices = (
            [0]
            if n_samples == 1 or eff_frames <= 1
            else sorted({int(round(i * (eff_frames - 1) / float(n_samples - 1))) for i in range(n_samples)})
        )

        keyframes: List[Dict[str, Any]] = []
        seen_hashes: set[str] = set()
        seen_lines: set[str] = set()
        dedup_ocr_all: List[str] = []

        for f_idx in sample_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
            ok_f, bgr = cap.read()
            if not ok_f or bgr is None:
                continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            im = Image.fromarray(rgb)
            an = OCRAndVisualRecognizer.analyze_image(im, run_ocr=True, max_ocr_lines=40)
            dh = str((an.get("visual_metrics") or {}).get("dhash_64") or "")
            if dh and dh in seen_hashes:
                continue
            if dh:
                seen_hashes.add(dh)
            ts_sec = round(f_idx / max(1.0, fps), 2)
            ocr_block = an.get("ocr") or {}
            lines = [str(ln.get("text") or "").strip() for ln in (ocr_block.get("lines") or []) if str(ln.get("text") or "").strip()]
            novel_lines: List[str] = []
            for ln in lines:
                norm = ln.lower()
                if norm not in seen_lines and len(ln) >= 3:
                    seen_lines.add(norm)
                    novel_lines.append(ln)
                    dedup_ocr_all.append(ln)
            keyframes.append(
                {
                    "frame_index": f_idx,
                    "timestamp_sec": ts_sec,
                    "timestamp": f"[{_fmt_ts(ts_sec)}]",
                    "dhash_64": dh,
                    "theme_polarity": an.get("theme_polarity"),
                    "design_craft_score": an.get("design_craft_score"),
                    "dominant_colors": [c["hex"] for c in (an.get("dominant_palette") or [])[:4]],
                    "ocr_lines_count": len(lines),
                    "novel_ocr_lines": novel_lines[:20],
                }
            )
    finally:
        cap.release()

    return {
        "ok": True,
        "video_duration_sec": vid_dur,
        "fps": round(fps, 2),
        "frames_total": total_frames,
        "keyframes_analyzed": len(keyframes),
        "keyframes": keyframes,
        "full_ocr_text": "\n".join(dedup_ocr_all),
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }


def synthesize_self_improvement_lessons(
    video_title: str,
    speech_text: str,
    ocr_text: str,
    *,
    focus_goal: str = "",
) -> Dict[str, Any]:
    """Distill raw speech + visual OCR into structured Self-Improvement Lessons & SFT Q&A for Aureon."""
    combined = f"{speech_text}\n{ocr_text}".strip()
    low = combined.lower()

    # 1. Extract top salient domain concepts
    tokens = [
        t for t in re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{3,28}", low)
        if t not in _STOP_WORDS and not t.isdigit()
    ]
    top_concepts = [w for w, _ in Counter(tokens).most_common(14)]

    # 2. Match relevant Aureon organs that can improve from this video
    target_organs: List[str] = []
    for organ, kws in _ORGAN_SIGNALS.items():
        if any(k in low for k in kws):
            target_organs.append(organ)
    if not target_organs:
        target_organs = ["borg_replicator", "live_knowledge_streamer"]

    # 3. Distill crisp self-improvement sentences (actionable rules/patterns from speech & slides)
    raw_sents = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+|\n+", combined)
        if 28 <= len(s.strip()) <= 260
    ]
    action_verbs = (
        "build", "verify", "test", "compile", "scan", "assimilate", "audit", "switch",
        "convert", "create", "design", "automate", "launch", "secure", "seal", "check",
        "use", "improve", "optimize", "render", "extract", "track", "persist",
    )
    scored_sents: List[tuple[int, str]] = []
    seen_s: set[str] = set()
    for s in raw_sents:
        sl = s.lower()
        key = re.sub(r"[^a-z0-9]+", "", sl)[:60]
        if key in seen_s:
            continue
        seen_s.add(key)
        sc = sum(2 for v in action_verbs if re.search(rf"\b{v}\b", sl))
        sc += sum(1 for c in top_concepts[:8] if c in sl)
        if sc > 0:
            scored_sents.append((sc, s))
    scored_sents.sort(key=lambda kv: (-kv[0], len(kv[1])))
    key_takeaways = [s for _, s in scored_sents[:6]]
    if not key_takeaways and raw_sents:
        key_takeaways = raw_sents[:4]

    # 4. Synthesize concrete "Best Version of Itself" self-upgrade directives
    directives: List[str] = []
    if "coding_workforce" in target_organs:
        directives.append("Upgrade local multi-language code synthesis, native binary compilation & isolated back-testing using patterns extracted from this video.")
    if "enterprise_suite_builder" in target_organs:
        directives.append("Enrich Fortune-500 enterprise SaaS workflows (CRM, VAT, Grants, Governance SHA-256 chain, Multi-FX P&L & OKRs) with verified UX flows seen in this video.")
    if "creative_media_research_station" in target_organs:
        directives.append("Strengthen visual hierarchy, WCAG AA contrast, OCR legibility, camera ingestion, and H.264 video production standards.")
    if "hnc_mirror_arena" in target_organs:
        directives.append("Feed extracted competitor signals and probability benchmarks into Alpha-vs-Omega HNC Mirror-Clone Ping-Pong duels.")
    if "self_governance" in target_organs:
        directives.append("Preserve zero-eval Stage-0 AST security, tamper-evident SHA-256 receipts, and 100% local sovereign data privacy.")
    if focus_goal.strip():
        directives.insert(0, f"Apply extracted video insights directly to active goal: {focus_goal.strip()}")
    if not directives:
        directives.append(f"Assimilate concepts ({', '.join(top_concepts[:6])}) into Borg Vault & 64-bit Mycelia for future builds.")

    # 5. Build structured continual-learning SFT Q&A pair
    sft_prompt = (
        f"What key engineering, operational, and self-improvement lessons did Aureon learn from video '{video_title}'?"
        + (f" Focus: {focus_goal.strip()}" if focus_goal.strip() else "")
    )
    sft_answer = (
        f"From '{video_title}', Aureon extracted concepts [{', '.join(top_concepts[:8])}] targeting organs [{', '.join(target_organs)}].\n"
        "Key Takeaways:\n"
        + "\n".join(f"- {t}" for t in key_takeaways[:5])
        + "\nSelf-Improvement Directives:\n"
        + "\n".join(f"- {d}" for d in directives[:4])
    )

    return {
        "top_concepts": top_concepts,
        "target_organs": target_organs,
        "key_takeaways": key_takeaways,
        "self_improvement_directives": directives,
        "sft_qa": {"prompt": sft_prompt, "answer": sft_answer},
    }


def _build_fused_markdown(
    video_name: str,
    stt: Dict[str, Any],
    vis: Dict[str, Any],
    lessons: Dict[str, Any],
    meta: Dict[str, Any],
) -> str:
    events: List[tuple[float, str, str]] = []
    for seg in (stt.get("segments") or []):
        events.append((float(seg["start"]), "SPEECH", f"{seg['timestamp']} {seg['text']}"))
    for kf in (vis.get("keyframes") or []):
        if kf.get("novel_ocr_lines"):
            txt = " | ".join(kf["novel_ocr_lines"][:8])
            events.append((float(kf["timestamp_sec"]), "VISUAL_OCR", f"{kf['timestamp']} [On-Screen OCR · Craft {kf.get('design_craft_score', 0)}/100] {txt}"))
    events.sort(key=lambda e: (e[0], 0 if e[1] == "VISUAL_OCR" else 1))

    lines = [
        f"# Video-to-Text Knowledge Dossier — {video_name}",
        f"- **Ingested UTC:** `{meta['ingested_utc']}` · **SHA-256:** `{meta['video_sha256'][:16]}...`",
        f"- **Speech Engine:** `{stt.get('engine', 'none')}` (`{stt.get('word_count', 0)}` words) · **Visual OCR Keyframes:** `{vis.get('keyframes_analyzed', 0)}`",
        f"- **Target Aureon Organs:** `{', '.join(lessons.get('target_organs') or [])}`",
        f"- **Top Concepts:** `{', '.join((lessons.get('top_concepts') or [])[:12])}`",
        "",
        "## Self-Improvement Directives (How Aureon Upgrades Itself)",
        *[f"- {d}" for d in (lessons.get("self_improvement_directives") or [])],
        "",
        "## Key Extracted Takeaways",
        *[f"- {t}" for t in (lessons.get("key_takeaways") or [])],
        "",
        "## Chronological Multimodal Timeline (Audio Speech + On-Screen Visual OCR)",
        *[f"- **{kind}** {line}" for _, kind, line in events],
    ]
    return "\n".join(lines)


def ingest_video_and_learn_on_the_fly(
    video_path: str | Path,
    *,
    focus_goal: str = "",
    max_duration_sec: float | None = None,
    max_keyframes: int = 8,
    model_size: str = "tiny.en",
    learn_to_borg: bool = True,
    crystallize_sft: bool = True,
    store_dir: str | Path | None = None,
    borg_video_vault_path: Path | None = None,
) -> Dict[str, Any]:
    """Convert any local video/audio file to multimodal Speech + Visual OCR text and learn on the fly."""
    t0 = time.perf_counter()
    p = Path(video_path)
    if not p.is_file():
        return {"ok": False, "error": f"Video file not found: {video_path}", "orders": 0, "observation_only": True}

    sha = _file_sha256(p)
    slug = re.sub(r"[^a-z0-9]+", "_", p.stem.lower()).strip("_")[:48] or "video"
    utc_now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Stage 1: Audio Extraction + Local Neural Speech-to-Text
    aud = extract_audio_pcm_16k(p, max_duration_sec=max_duration_sec)
    stt = (
        transcribe_pcm_local(aud["pcm"], model_size=model_size)
        if aud.get("has_audio")
        else {"ok": True, "engine": "silent_video", "language": "en", "duration_sec": 0.0, "segments": [], "full_text": "", "word_count": 0, "elapsed_ms": 0}
    )

    # Stage 2: OpenCV Keyframe Scene Sampling + Local RapidOCR On-Screen Text
    vis = extract_visual_scene_ocr(p, max_keyframes=max_keyframes, max_duration_sec=max_duration_sec)

    # Stage 3: Distill Self-Improvement Lessons & Organ Directives
    lessons = synthesize_self_improvement_lessons(
        p.name,
        str(stt.get("full_text") or ""),
        str(vis.get("full_ocr_text") or ""),
        focus_goal=focus_goal,
    )

    meta = {
        "video_file": str(p),
        "video_name": p.name,
        "video_sha256": sha,
        "size_bytes": p.stat().st_size,
        "ingested_utc": utc_now,
        "focus_goal": focus_goal,
    }
    fused_md = _build_fused_markdown(p.name, stt, vis, lessons, meta)
    fused_plain = (
        f"[SPEECH TRANSCRIPT]\n{stt.get('full_text') or '(no spoken audio)'}\n\n"
        f"[ON-SCREEN VISUAL OCR]\n{vis.get('full_ocr_text') or '(no visual text)'}\n"
    )

    # Stage 4: Save Clean Text, Markdown & Structured JSON Knowledge Dossier
    out_root = Path(store_dir) if store_dir is not None else DEFAULT_VIDEO_KNOWLEDGE_DIR
    item_dir = out_root / f"{slug}_{sha[:8]}"
    item_dir.mkdir(parents=True, exist_ok=True)
    txt_path = item_dir / "transcript.txt"
    md_path = item_dir / "knowledge_dossier.md"
    json_path = item_dir / "knowledge_dossier.json"
    txt_path.write_text(fused_plain, encoding="utf-8")
    md_path.write_text(fused_md, encoding="utf-8")

    report: Dict[str, Any] = {
        "schema": "aureon.video_to_text_learning.v1",
        "ok": True,
        "video_id": f"vid_{sha[:14]}",
        "meta": meta,
        "speech": {k: v for k, v in stt.items() if k != "pcm"},
        "visual_ocr": vis,
        "self_improvement": lessons,
        "artifacts": {
            "transcript_txt": str(txt_path),
            "dossier_md": str(md_path),
            "dossier_json": str(json_path),
        },
        "transcript_preview": fused_plain[:900],
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "orders": 0,
        "observation_only": True,
    }

    # Stage 5: Assimilate into Borg Video Learning Vault + 64-Bit Gödel-Prime Mycelia + ThoughtBus
    borg_res: Dict[str, Any] = {"enabled": bool(learn_to_borg), "assimilated": False}
    if learn_to_borg:
        try:
            from aureon.cli.borg_replicator import BorgReplicatorEngine

            borg_res = BorgReplicatorEngine.assimilate_video_learning(
                report,
                vault_path=borg_video_vault_path,
            )
        except Exception as exc:
            borg_res = {"enabled": True, "assimilated": False, "error": str(exc)}
    report["borg_video_assimilation"] = borg_res

    # Stage 6: On-the-Fly Continual SFT Replay Crystallization (so Aureon-7B learns directly!)
    sft_res: Dict[str, Any] = {"enabled": bool(crystallize_sft), "crystallized": False}
    if crystallize_sft and (stt.get("word_count", 0) >= 4 or len(vis.get("full_ocr_text") or "") >= 16):
        try:
            from aureon.intelligence.flagship_aureon_llm import crystallize_flagship_on_the_fly_turn

            qa = lessons["sft_qa"]
            c_out = crystallize_flagship_on_the_fly_turn(
                qa["prompt"],
                qa["answer"],
                route="video_to_text_self_learning",
                on_the_fly_receipt={
                    "triggered": True,
                    "video_id": report["video_id"],
                    "sources_used": [p.name, stt.get("engine", "stt"), "rapidocr_onnx", "borg_video_learning_vault"],
                },
            )
            sft_res = {"enabled": True, "crystallized": bool(c_out), "detail": c_out if isinstance(c_out, dict) else {"ok": bool(c_out)}}
        except Exception as exc:
            sft_res = {"enabled": True, "crystallized": False, "error": str(exc)}
    report["sft_crystallization"] = sft_res

    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def feed_videos_directory_to_learn(
    folder_path: str | Path,
    *,
    focus_goal: str = "",
    recursive: bool = False,
    limit: int = 10,
    max_duration_sec: float | None = 120.0,
    max_keyframes: int = 6,
    model_size: str = "tiny.en",
    store_dir: str | Path | None = None,
    borg_video_vault_path: Path | None = None,
    crystallize_sft: bool = True,
) -> Dict[str, Any]:
    """Batch-feed a folder of videos into Aureon's Video-to-Text On-the-Fly Self-Learner with SHA-256 deduplication."""
    t0 = time.perf_counter()
    root = Path(folder_path)
    if not root.is_dir():
        return {"ok": False, "error": f"Directory not found: {folder_path}", "orders": 0, "observation_only": True}

    candidates = sorted(
        [
            f for f in (root.rglob("*") if recursive else root.iterdir())
            if f.is_file() and f.suffix.lower() in VIDEO_EXTENSIONS
        ]
    )[: max(1, min(50, int(limit)))]

    # Check already-assimilated SHA-256 video IDs in Borg Vault to skip redundant re-processing
    from aureon.cli.borg_replicator import BorgReplicatorEngine

    existing_ids: set[str] = set()
    vpath = BorgReplicatorEngine.video_vault_path(borg_video_vault_path)
    if vpath.is_file():
        for ln in vpath.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                existing_ids.add(str(json.loads(ln).get("video_id") or ""))
            except Exception:
                continue

    processed: List[Dict[str, Any]] = []
    skipped: List[str] = []
    for vid in candidates:
        vid_id = f"vid_{_file_sha256(vid)[:14]}"
        if vid_id in existing_ids:
            skipped.append(vid.name)
            continue
        rep = ingest_video_and_learn_on_the_fly(
            vid,
            focus_goal=focus_goal,
            max_duration_sec=max_duration_sec,
            max_keyframes=max_keyframes,
            model_size=model_size,
            learn_to_borg=True,
            crystallize_sft=crystallize_sft,
            store_dir=store_dir,
            borg_video_vault_path=borg_video_vault_path,
        )
        processed.append(
            {
                "video_name": vid.name,
                "video_id": rep.get("video_id"),
                "ok": rep.get("ok"),
                "speech_words": (rep.get("speech") or {}).get("word_count", 0),
                "ocr_keyframes": (rep.get("visual_ocr") or {}).get("keyframes_analyzed", 0),
                "target_organs": (rep.get("self_improvement") or {}).get("target_organs", []),
                "mycelia_folded": (rep.get("borg_video_assimilation") or {}).get("mycelia_folded", False),
                "transcript_txt": (rep.get("artifacts") or {}).get("transcript_txt", ""),
            }
        )
        existing_ids.add(vid_id)

    return {
        "ok": True,
        "folder": str(root),
        "videos_found": len(candidates),
        "newly_learned_count": len(processed),
        "skipped_already_learned_count": len(skipped),
        "skipped_files": skipped,
        "learned_videos": processed,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "orders": 0,
        "observation_only": True,
    }


__all__ = [
    "extract_audio_pcm_16k",
    "extract_visual_scene_ocr",
    "feed_videos_directory_to_learn",
    "ingest_video_and_learn_on_the_fly",
    "synthesize_self_improvement_lessons",
    "transcribe_pcm_local",
    "video_to_text_capabilities",
]
