"""Aureon Neural Audio Engine — Open-Source Offline TTS, STT & VAD Stack.

Gives Aureon-OS real, expressive, offline-first neural voices and ears using
100% open-source CPU-optimized models stored outside git in
``/home/antigravity/aureon-audio-models/`` (override with
``AUREON_AUDIO_MODELS_DIR``):

  1. **Kokoro-82M v1.0 ONNX** (Apache-2.0, 24,000 Hz, 54 voices) — studio
     neural TTS with authentic voice-embedding blending (e.g., ``street_poet``
     blends ``bm_fable`` x ``bm_george`` 50/50 in style space).
  2. **Piper VITS Regional Voices** (MIT, 22,050 Hz, 5 regional models) —
     authentic regional neural voices for Irish English (Dublin), Scottish
     English (Ulster-Scots), Northern England, British English, and US English.
  3. **Faster-Whisper ``base`` (CTranslate2 int8)** (MIT, 16,000 Hz, 99
     languages) — offline multilingual speech-to-text.
  4. **Silero VAD ONNX** (MIT, bundled via ``faster_whisper.vad``) — real
     voice activity detection for turn-taking and silence trimming.
  5. **Fallback chain:** ``kokoro`` / ``piper`` -> ``espeak-ng`` (zero
     cloud dependency, zero fabricated Hz, ``borrowed_model_fallback=False``).

Uses ``soundfile`` (libsndfile) for lossless WAV I/O so it never collides with
``aureon/wave`` when ``aureon/`` is on ``sys.path`` under ``pytest``.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Optional

import numpy as np

_THIS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _THIS_DIR.parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

SCHEMA_VERSION = "aureon.neural_audio.v1"


def _resolve_default_models_dir() -> Path:
    env_dir = (os.getenv("AUREON_AUDIO_MODELS_DIR") or "").strip()
    if env_dir:
        return Path(env_dir)
    linux_default = Path("/home/antigravity/aureon-audio-models")
    if linux_default.is_dir():
        return linux_default
    return _REPO_ROOT.parent / "aureon-audio-models"


DEFAULT_MODELS_DIR = _resolve_default_models_dir()

# Ensure repo .venv Scripts directory is visible to shutil.which/subprocess (e.g. bundled ffmpeg.exe)
_VENV_SCRIPTS = _REPO_ROOT / ".venv" / "Scripts"
if (_VENV_SCRIPTS / "ffmpeg.exe").is_file() and str(_VENV_SCRIPTS) not in os.environ.get("PATH", ""):
    os.environ["PATH"] = str(_VENV_SCRIPTS) + os.pathsep + os.environ.get("PATH", "")

# Check optional packages cleanly without crashing import on bare environments
HAS_SOUNDFILE = importlib.util.find_spec("soundfile") is not None
HAS_KOKORO = importlib.util.find_spec("kokoro_onnx") is not None
HAS_PIPER = (
    importlib.util.find_spec("piper_tts") is not None
    or importlib.util.find_spec("piper") is not None
)
HAS_FASTER_WHISPER = importlib.util.find_spec("faster_whisper") is not None
HAS_FFMPEG = (
    shutil.which("ffmpeg") is not None
    or (_VENV_SCRIPTS / "ffmpeg.exe").is_file()
)
HAS_ESPEAK_NG = (
    shutil.which("espeak-ng") is not None
    or importlib.util.find_spec("espeakng_loader") is not None
)

# ---------------------------------------------------------------------------
# Voice & Dialect Routing Maps
# ---------------------------------------------------------------------------

# Kokoro-82M voice spec: (voice_id_or_blend, lang_code)
KOKORO_VOICE_BY_AUREON_VOICE: dict[str, tuple[str | tuple[tuple[str, float], ...], str]] = {
    "natural": ("bf_emma", "en-gb"),
    "poet": ("bm_fable", "en-gb"),
    "gangster": ("bm_george", "en-gb"),
    "street_poet": ((("bm_fable", 0.5), ("bm_george", 0.5)), "en-gb"),
    "banksman": ("bm_daniel", "en-gb"),
    "world_correspondent": ("bf_emma", "en-gb"),
    "whitehall_institutional": ("bm_lewis", "en-gb"),
}

KOKORO_DIALECT_OVERRIDES: dict[str, tuple[str, str]] = {
    "aave_us_street": ("am_fenrir", "en-us"),
    "aus_nz": ("bm_daniel", "en-gb"),
    "london_mle_cockney": ("bm_george", "en-gb"),
    "ulster_belfast": ("bm_fable", "en-gb"),
    "nigerian_pidgin": ("bf_emma", "en-gb"),
    "indian_english": ("hf_alpha", "en-gb"),
    "south_african_english": ("bm_lewis", "en-gb"),
    "singlish_sea": ("bf_alice", "en-gb"),
    "jamaican_patois": ("bm_george", "en-gb"),
    "gaelic_celtic_codeswitch": ("bm_fable", "en-gb"),
    "global_multilingual_idioms": ("bf_emma", "en-gb"),
    "standard_plain": ("bm_daniel", "en-gb"),
}

# Piper VITS regional voice routing (preferred when engine="auto" for regional accents)
PIPER_VOICE_BY_DIALECT: dict[str, str] = {
    "dublin_irish": "en_GB-jenny_dioco-medium",
    "scottish_ulster_scots": "en_GB-alba-medium",
    "northern_england": "en_GB-northern_english_male-medium",
    "gaelic_celtic_codeswitch": "en_GB-jenny_dioco-medium",
}

PIPER_FALLBACK_VOICE_BY_AUREON_VOICE: dict[str, str] = {
    "natural": "en_GB-jenny_dioco-medium",
    "poet": "en_GB-alba-medium",
    "gangster": "en_GB-northern_english_male-medium",
    "street_poet": "en_GB-alan-medium",
    "banksman": "en_GB-alan-medium",
    "world_correspondent": "en_GB-jenny_dioco-medium",
    "whitehall_institutional": "en_GB-alan-medium",
}


def _clean_tts_text(text: str) -> str:
    clean = re.sub(r"[*_`#>\[\]]+", " ", text or "")
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean


def _safe_stem(stem: Optional[str]) -> str:
    raw = stem or f"aureon_{int(time.time() * 1000)}"
    return re.sub(r"[^A-Za-z0-9._-]+", "_", raw)


def _compute_acoustic_summary(text: str) -> dict[str, float]:
    """Attach real CMUdict/Hillenbrand acoustics without duplicating code."""
    try:
        from aureon.intelligence.aureon_natural_language_matrix import (
            extract_physical_text_profile,
        )

        phys = extract_physical_text_profile(text)
        return {
            "mean_f1_hz": round(float(phys.get("mean_f1_hz", 0.0)), 2),
            "vowel_dispersion_bark": round(float(phys.get("vowel_dispersion_bark", 0.0)), 4),
            "npvi": round(float(phys.get("npvi", 0.0)), 2),
        }
    except Exception:
        return {"mean_f1_hz": 0.0, "vowel_dispersion_bark": 0.0, "npvi": 0.0}


def _load_audio_16k_mono(audio_path: Path) -> tuple[np.ndarray, float]:
    """Load WAV/MP3/OGG/FLAC into 16 kHz mono float32 numpy array."""
    import soundfile as sf
    from scipy.signal import resample_poly

    path = Path(audio_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    try:
        data, sr = sf.read(str(path), dtype="float32", always_2d=False)
    except Exception:
        if not HAS_FFMPEG:
            raise
        fd, tmp_wav = tempfile.mkstemp(prefix="aureon_conv_", suffix=".wav")
        os.close(fd)
        try:
            subprocess.check_call(
                ["ffmpeg", "-y", "-i", str(path), "-ac", "1", "-ar", "16000", tmp_wav],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
            data, sr = sf.read(tmp_wav, dtype="float32", always_2d=False)
        finally:
            Path(tmp_wav).unlink(missing_ok=True)

    arr = np.asarray(data, dtype=np.float32)
    if arr.ndim > 1:
        arr = arr.mean(axis=1)
    duration_sec = float(len(arr)) / max(int(sr), 1)
    if int(sr) != 16000 and len(arr) > 0:
        from math import gcd

        g = gcd(16000, int(sr))
        arr = resample_poly(arr, 16000 // g, int(sr) // g).astype(np.float32)
    return arr, duration_sec


def _import_piper_voice():
    import sysconfig

    prev_wave = sys.modules.get("wave")
    swapped = False
    if prev_wave is None or not hasattr(prev_wave, "Wave_write"):
        stdlib_wave_path = Path(sysconfig.get_paths()["stdlib"]) / "wave.py"
        spec = importlib.util.spec_from_file_location("wave", stdlib_wave_path)
        if spec is not None and spec.loader is not None:
            std_wave = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(std_wave)
            sys.modules["wave"] = std_wave
            swapped = True
    try:
        try:
            from piper_tts.voice import PiperVoice

            return PiperVoice
        except ImportError:
            from piper.voice import PiperVoice  # type: ignore[import-not-found]

            return PiperVoice
    finally:
        if swapped:
            if prev_wave is not None:
                sys.modules["wave"] = prev_wave
            else:
                sys.modules.pop("wave", None)


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


class AureonNeuralAudioEngine:
    """Thread-safe, lazy-loading open-source neural TTS/STT/VAD engine."""

    def __init__(self, models_dir: Path | str | None = None) -> None:
        self.models_dir = Path(models_dir or DEFAULT_MODELS_DIR)
        self.kokoro_model_path = self.models_dir / "kokoro" / "kokoro-v1.0.onnx"
        self.kokoro_voices_path = self.models_dir / "kokoro" / "voices-v1.0.bin"
        self.piper_dir = self.models_dir / "piper"
        self.whisper_dir = self.models_dir / "whisper" / "faster-whisper-base"

        self._lock = threading.RLock()
        self._kokoro: Any = None
        self._kokoro_voices: list[str] = []
        self._piper_cache: dict[str, Any] = {}
        self._whisper: Any = None

    # ── Availability & status ────────────────────────────────────────────────

    def kokoro_ready(self) -> bool:
        return (
            HAS_KOKORO
            and HAS_SOUNDFILE
            and self.kokoro_model_path.is_file()
            and self.kokoro_voices_path.is_file()
        )

    def available_piper_voices(self) -> list[str]:
        if not self.piper_dir.is_dir():
            return []
        return sorted(
            p.stem
            for p in self.piper_dir.glob("*.onnx")
            if p.with_suffix(".onnx.json").is_file()
        )

    def piper_ready(self) -> bool:
        return HAS_PIPER and HAS_SOUNDFILE and len(self.available_piper_voices()) > 0

    def whisper_ready(self) -> bool:
        return (
            HAS_FASTER_WHISPER
            and HAS_SOUNDFILE
            and (self.whisper_dir / "model.bin").is_file()
        )

    def status(self) -> dict[str, Any]:
        piper_voices = self.available_piper_voices()
        manifest_path = self.models_dir / "manifest.json"
        total_mb = 0.0
        kokoro_voice_count = len(self._kokoro_voices)
        if manifest_path.is_file():
            try:
                m = json.loads(manifest_path.read_text(encoding="utf-8"))
                total_mb = float(m.get("total_mb") or 0.0)
                if not kokoro_voice_count:
                    for item in m.get("stack") or []:
                        if "Kokoro" in str(item.get("name", "")):
                            kokoro_voice_count = int(item.get("voice_count") or 0)
            except Exception:
                pass
        return {
            "schema": SCHEMA_VERSION,
            "models_dir": str(self.models_dir),
            "total_models_mb": total_mb,
            "packages": {
                "kokoro_onnx": HAS_KOKORO,
                "piper_tts": HAS_PIPER,
                "faster_whisper": HAS_FASTER_WHISPER,
                "soundfile": HAS_SOUNDFILE,
                "ffmpeg": HAS_FFMPEG,
                "espeak_ng": HAS_ESPEAK_NG,
            },
            "kokoro": {
                "ready": self.kokoro_ready(),
                "sample_rate_hz": 24000,
                "voice_count": kokoro_voice_count,
                "license": "Apache-2.0",
            },
            "piper": {
                "ready": self.piper_ready(),
                "sample_rate_hz": 22050,
                "voices": piper_voices,
                "license": "MIT",
            },
            "whisper": {
                "ready": self.whisper_ready(),
                "model": "faster-whisper-base (int8)",
                "sample_rate_hz": 16000,
                "license": "MIT",
            },
            "silero_vad": {
                "ready": HAS_FASTER_WHISPER and HAS_SOUNDFILE,
                "license": "MIT",
            },
            "borrowed_model_fallback": False,
        }

    # ── Lazy loaders ─────────────────────────────────────────────────────────

    def _get_kokoro(self) -> Any:
        if self._kokoro is None:
            from kokoro_onnx import Kokoro

            self._kokoro = Kokoro(
                str(self.kokoro_model_path),
                str(self.kokoro_voices_path),
            )
            self._kokoro_voices = list(self._kokoro.get_voices())
        return self._kokoro

    def _get_piper(self, voice_name: str) -> Any:
        if voice_name not in self._piper_cache:
            model_path = self.piper_dir / f"{voice_name}.onnx"
            if not model_path.is_file():
                raise FileNotFoundError(f"Piper voice not found: {model_path}")
            PiperVoice = _import_piper_voice()
            self._piper_cache[voice_name] = PiperVoice.load(str(model_path))
        return self._piper_cache[voice_name]

    def _get_whisper(self) -> Any:
        if self._whisper is None:
            from faster_whisper import WhisperModel

            self._whisper = WhisperModel(
                str(self.whisper_dir),
                device="cpu",
                compute_type="int8",
                local_files_only=True,
            )
        return self._whisper

    # ── Neural TTS Synthesis ─────────────────────────────────────────────────

    def _resolve_kokoro_voice(self, voice: str, dialect: str, kokoro: Any) -> tuple[Any, str, str]:
        avail = set(self._kokoro_voices)
        spec, lang = KOKORO_VOICE_BY_AUREON_VOICE.get(voice, ("bm_daniel", "en-gb"))
        # Apply regional dialect override only for non-default accents, preserving
        # street_poet's signature bm_fable+bm_george blend in Ulster/plain and
        # world_correspondent's bf_emma in plain/global registers.
        if (
            dialect in KOKORO_DIALECT_OVERRIDES
            and dialect not in ("standard_plain", "ulster_belfast", "global_multilingual_idioms")
            and voice in ("street_poet", "banksman", "world_correspondent")
        ):
            ov_voice, ov_lang = KOKORO_DIALECT_OVERRIDES[dialect]
            if ov_voice in avail:
                spec, lang = ov_voice, ov_lang
        if isinstance(spec, tuple):
            # Real style-space embedding blend (e.g. street_poet = 50% bm_fable + 50% bm_george)
            valid_parts = [(name, w) for name, w in spec if name in avail]
            if valid_parts:
                total_w = sum(w for _, w in valid_parts) or 1.0
                style_vec = None
                labels = []
                for name, w in valid_parts:
                    vec = np.asarray(kokoro.get_voice_style(name), dtype=np.float32) * (w / total_w)
                    style_vec = vec if style_vec is None else (style_vec + vec)
                    labels.append(f"{name}:{w / total_w:.2f}")
                return style_vec, "+".join(labels), lang
            spec = "bm_daniel"
        if spec in avail:
            return spec, spec, lang
        fallback = next((v for v in ("bm_daniel", "bm_fable", "af_heart") if v in avail), self._kokoro_voices[0])
        return fallback, fallback, lang

    def _pick_piper_voice(self, voice: str, dialect: str) -> Optional[str]:
        avail = set(self.available_piper_voices())
        if not avail:
            return None
        cand = PIPER_VOICE_BY_DIALECT.get(dialect)
        if cand and cand in avail:
            return cand
        cand2 = PIPER_FALLBACK_VOICE_BY_AUREON_VOICE.get(voice)
        if cand2 and cand2 in avail:
            return cand2
        return sorted(avail)[0]

    def synthesize(
        self,
        text: str,
        *,
        voice: str = "street_poet",
        dialect: str = "standard_plain",
        engine: str = "auto",
        speed: float = 1.0,
        out_path: Path | None = None,
        out_dir: Path | None = None,
        filename_stem: str | None = None,
    ) -> dict[str, Any]:
        """Synthesize lossless neural WAV speech via Kokoro-82M, Piper VITS, or espeak-ng."""
        clean = _clean_tts_text(text)
        if not clean:
            return {"synthesized": False, "engine": engine, "error": "empty_text", "borrowed_model_fallback": False}

        target_path: Optional[Path] = None
        if out_path is not None:
            target_path = Path(out_path)
            target_path.parent.mkdir(parents=True, exist_ok=True)
        elif out_dir is not None:
            od = Path(out_dir)
            od.mkdir(parents=True, exist_ok=True)
            target_path = od / f"{_safe_stem(filename_stem)}.wav"

        mode = (engine or "auto").strip().lower()
        order: list[str]
        if mode == "kokoro":
            order = ["kokoro"]
        elif mode == "piper":
            order = ["piper"]
        elif mode == "espeak-ng":
            order = ["espeak-ng"]
        else:
            # Auto: prefer Piper for authentic Irish/Scottish/Northern English regional voices
            if dialect in PIPER_VOICE_BY_DIALECT and self.piper_ready():
                order = ["piper", "kokoro", "espeak-ng"]
            else:
                order = ["kokoro", "piper", "espeak-ng"]

        errors: list[str] = []
        for eng in order:
            try:
                if eng == "kokoro" and self.kokoro_ready():
                    return self._synth_kokoro(clean, voice=voice, dialect=dialect, speed=speed, target_path=target_path)
                if eng == "piper" and self.piper_ready():
                    return self._synth_piper(clean, voice=voice, dialect=dialect, target_path=target_path)
                if eng == "espeak-ng" and HAS_ESPEAK_NG:
                    return self._synth_espeak(clean, dialect=dialect, target_path=target_path)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{eng}: {exc}")

        return {
            "synthesized": False,
            "engine": mode,
            "error": "; ".join(errors) or "no_audio_engine_available",
            "borrowed_model_fallback": False,
        }

    def _synth_kokoro(
        self,
        clean: str,
        *,
        voice: str,
        dialect: str,
        speed: float,
        target_path: Optional[Path],
    ) -> dict[str, Any]:
        import soundfile as sf

        with self._lock:
            kokoro = self._get_kokoro()
            voice_arg, voice_label, lang = self._resolve_kokoro_voice(voice, dialect, kokoro)
            t0 = time.perf_counter()
            samples, sr = kokoro.create(clean, voice=voice_arg, speed=float(speed), lang=lang)
            synth_sec = time.perf_counter() - t0

        arr = np.asarray(samples, dtype=np.float32)
        sr_int = int(sr)
        duration_sec = len(arr) / max(sr_int, 1)
        rms = float(np.sqrt(np.mean(arr ** 2))) if len(arr) else 0.0

        pcm_bytes_len = 0
        wav_path_str: Optional[str] = None
        if target_path is not None:
            sf.write(str(target_path), arr, sr_int, subtype="PCM_16")
            pcm_bytes_len = int(target_path.stat().st_size)
            wav_path_str = str(target_path)
        else:
            pcm_bytes_len = int(len(arr) * 2 + 44)

        return {
            "synthesized": True,
            "engine": "kokoro-82m",
            "neural": True,
            "voice_id": voice_label,
            "lang": lang,
            "aureon_voice": voice,
            "dialect": dialect,
            "sample_rate_hz": sr_int,
            "nframes": int(len(arr)),
            "duration_sec": round(duration_sec, 3),
            "synth_sec": round(synth_sec, 3),
            "rtf": round(synth_sec / max(duration_sec, 1e-6), 3),
            "rms_energy": round(rms, 5),
            "pcm_bytes_len": pcm_bytes_len,
            "wav_path": wav_path_str,
            "borrowed_model_fallback": False,
            **_compute_acoustic_summary(clean),
        }

    def _synth_piper(
        self,
        clean: str,
        *,
        voice: str,
        dialect: str,
        target_path: Optional[Path],
    ) -> dict[str, Any]:
        import soundfile as sf

        voice_name = self._pick_piper_voice(voice, dialect)
        if not voice_name:
            raise RuntimeError("No Piper voices installed")

        with self._lock:
            pv = self._get_piper(voice_name)
            t0 = time.perf_counter()
            chunks = list(pv.synthesize(clean))
            synth_sec = time.perf_counter() - t0

        if not chunks:
            raise RuntimeError(f"Piper returned zero audio chunks for {voice_name}")
        sr_int = int(chunks[0].sample_rate)
        arr = np.concatenate([np.asarray(c.audio_float_array, dtype=np.float32) for c in chunks])
        duration_sec = len(arr) / max(sr_int, 1)
        rms = float(np.sqrt(np.mean(arr ** 2))) if len(arr) else 0.0

        pcm_bytes_len = 0
        wav_path_str: Optional[str] = None
        if target_path is not None:
            sf.write(str(target_path), arr, sr_int, subtype="PCM_16")
            pcm_bytes_len = int(target_path.stat().st_size)
            wav_path_str = str(target_path)
        else:
            pcm_bytes_len = int(len(arr) * 2 + 44)

        return {
            "synthesized": True,
            "engine": "piper-vits",
            "neural": True,
            "voice_id": voice_name,
            "aureon_voice": voice,
            "dialect": dialect,
            "sample_rate_hz": sr_int,
            "nframes": int(len(arr)),
            "duration_sec": round(duration_sec, 3),
            "synth_sec": round(synth_sec, 3),
            "rtf": round(synth_sec / max(duration_sec, 1e-6), 3),
            "rms_energy": round(rms, 5),
            "pcm_bytes_len": pcm_bytes_len,
            "wav_path": wav_path_str,
            "borrowed_model_fallback": False,
            **_compute_acoustic_summary(clean),
        }

    def _synth_espeak(
        self,
        clean: str,
        *,
        dialect: str,
        target_path: Optional[Path],
    ) -> dict[str, Any]:
        import soundfile as sf

        from aureon.intelligence.regional_dialect_engine import DIALECT_PROFILES

        espeak_voice = (
            DIALECT_PROFILES[dialect].espeak_voice
            if dialect in DIALECT_PROFILES
            else "en-gb"
        )
        tmp_path: Optional[Path] = None
        if target_path is None:
            fd, tmp_name = tempfile.mkstemp(prefix="aureon_espeak_", suffix=".wav")
            os.close(fd)
            tmp_path = Path(tmp_name)
            dest = tmp_path
            wav_path_str: Optional[str] = None
        else:
            dest = target_path
            wav_path_str = str(target_path)

        t0 = time.perf_counter()
        try:
            if shutil.which("espeak-ng") is not None:
                subprocess.check_call(
                    ["espeak-ng", "-v", espeak_voice, "-s", "160", "-w", str(dest), clean],
                    timeout=15,
                )
                synth_sec = time.perf_counter() - t0
                data, sr_int = sf.read(str(dest), dtype="float32", always_2d=False)
                pcm_bytes_len = int(dest.stat().st_size)
            else:
                # In-process ctypes fallback using bundled espeakng_loader DLL
                import ctypes
                import espeakng_loader

                lib = espeakng_loader.load_library()
                if lib is None:
                    raise RuntimeError("espeakng_loader library unavailable")
                data_path = espeakng_loader.get_data_path().encode("utf-8")
                sr_int = int(lib.espeak_Initialize(2, 0, data_path, 0))
                if sr_int <= 0:
                    sr_int = 22050
                chunks_i16: list[np.ndarray] = []
                CB_TYPE = ctypes.CFUNCTYPE(
                    ctypes.c_int,
                    ctypes.POINTER(ctypes.c_short),
                    ctypes.c_int,
                    ctypes.c_void_p,
                )

                def _cb(wav_ptr, num_samples, _events):
                    if wav_ptr and num_samples > 0:
                        buf = ctypes.cast(
                            wav_ptr, ctypes.POINTER(ctypes.c_short * num_samples)
                        ).contents
                        chunks_i16.append(np.ctypeslib.as_array(buf).copy())
                    return 0

                cb_ref = CB_TYPE(_cb)
                lib.espeak_SetSynthCallback(cb_ref)
                lib.espeak_SetVoiceByName(espeak_voice.encode("utf-8"))
                lib.espeak_SetParameter(1, 160, 0)  # espeakRATE=1
                enc = clean.encode("utf-8")
                lib.espeak_Synth(enc, len(enc) + 1, 0, 0, 0, 1, None, None)
                lib.espeak_Synchronize()
                synth_sec = time.perf_counter() - t0
                if not chunks_i16:
                    raise RuntimeError("espeak-ng DLL returned zero samples")
                arr_i16 = np.concatenate(chunks_i16)
                data = arr_i16.astype(np.float32) / 32768.0
                sf.write(str(dest), data, sr_int, subtype="PCM_16")
                pcm_bytes_len = int(dest.stat().st_size)
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

        arr = np.asarray(data, dtype=np.float32)
        duration_sec = len(arr) / max(int(sr_int), 1)
        rms = float(np.sqrt(np.mean(arr ** 2))) if len(arr) else 0.0
        return {
            "synthesized": True,
            "engine": "espeak-ng",
            "neural": False,
            "voice_id": espeak_voice,
            "dialect": dialect,
            "sample_rate_hz": int(sr_int),
            "nframes": int(len(arr)),
            "duration_sec": round(duration_sec, 3),
            "synth_sec": round(synth_sec, 3),
            "rtf": round(synth_sec / max(duration_sec, 1e-6), 3),
            "rms_energy": round(rms, 5),
            "pcm_bytes_len": pcm_bytes_len,
            "wav_path": wav_path_str,
            "borrowed_model_fallback": False,
            **_compute_acoustic_summary(clean),
        }

    # ── Silero VAD & Faster-Whisper STT ──────────────────────────────────────

    def detect_speech_segments(self, audio_path: Path | str) -> dict[str, Any]:
        """Run Silero VAD ONNX to detect active speech segments for turn-taking."""
        if not (HAS_FASTER_WHISPER and HAS_SOUNDFILE):
            return {"ok": False, "error": "silero_vad_unavailable", "speech_segments": []}
        from faster_whisper import vad as fw_vad

        arr, total_dur = _load_audio_16k_mono(Path(audio_path))
        stamps = fw_vad.get_speech_timestamps(arr, sampling_rate=16000)
        segs = [
            {
                "start_sec": round(float(s["start"]) / 16000.0, 3),
                "end_sec": round(float(s["end"]) / 16000.0, 3),
            }
            for s in stamps
        ]
        speech_dur = sum(max(0.0, s["end_sec"] - s["start_sec"]) for s in segs)
        return {
            "ok": True,
            "engine": "silero-vad-onnx",
            "speech_segments": segs,
            "speech_duration_sec": round(speech_dur, 3),
            "total_duration_sec": round(total_dur, 3),
            "speech_ratio": round(speech_dur / max(total_dur, 1e-6), 4),
        }

    def play_wav(self, wav_path: Path | str, *, block: bool = True) -> dict[str, Any]:
        """Play a synthesized WAV file aloud via sounddevice with Windows winsound fallback."""
        path = Path(wav_path)
        if not path.is_file():
            return {"ok": False, "error": f"wav_not_found:{path}"}
        errors: list[str] = []
        try:
            import sounddevice as sd
            import soundfile as sf

            data, sr = sf.read(str(path), dtype="float32", always_2d=False)
            sd.play(data, int(sr), blocking=bool(block))
            return {
                "ok": True,
                "backend": "sounddevice",
                "sample_rate_hz": int(sr),
                "wav_path": str(path),
            }
        except Exception as exc:  # noqa: BLE001
            errors.append(f"sounddevice:{exc}")

        if sys.platform == "win32":
            try:
                import winsound

                flags = winsound.SND_FILENAME | (0 if block else winsound.SND_ASYNC)
                winsound.PlaySound(str(path), flags)
                return {
                    "ok": True,
                    "backend": "winsound",
                    "wav_path": str(path),
                }
            except Exception as exc:  # noqa: BLE001
                errors.append(f"winsound:{exc}")

        return {"ok": False, "error": "; ".join(errors) or "no_playback_backend", "wav_path": str(path)}

    def transcribe(
        self,
        audio_path: Path | str | np.ndarray,
        *,
        language: Optional[str] = None,
        vad_filter: bool = True,
        initial_prompt: Optional[str] = None,
    ) -> dict[str, Any]:
        """Transcribe audio offline via Faster-Whisper base (CTranslate2 int8)."""
        if not self.whisper_ready():
            return {
                "ok": False,
                "text": "",
                "engine": "faster-whisper",
                "error": "whisper_model_unavailable",
                "borrowed_model_fallback": False,
            }

        if isinstance(audio_path, np.ndarray):
            arr = np.asarray(audio_path, dtype=np.float32)
            if arr.ndim > 1:
                arr = arr.mean(axis=1)
            total_dur = float(len(arr)) / 16000.0
        else:
            arr, total_dur = _load_audio_16k_mono(Path(audio_path))
        with self._lock:
            wm = self._get_whisper()
            t0 = time.perf_counter()
            kwargs: dict[str, Any] = {
                "language": language,
                "vad_filter": vad_filter,
                "beam_size": 5,
            }
            if initial_prompt:
                kwargs["initial_prompt"] = initial_prompt
            seg_iter, info = wm.transcribe(arr, **kwargs)
            segments = []
            texts = []
            for seg in seg_iter:
                t = seg.text.strip()
                if t:
                    texts.append(t)
                segments.append({
                    "start_sec": round(float(seg.start), 3),
                    "end_sec": round(float(seg.end), 3),
                    "text": t,
                })
            transcribe_sec = time.perf_counter() - t0

        full_text = " ".join(texts).strip()
        return {
            "ok": True,
            "engine": "faster-whisper",
            "model": "base-int8",
            "text": full_text,
            "language": str(getattr(info, "language", "")),
            "language_probability": round(float(getattr(info, "language_probability", 0.0)), 4),
            "duration_sec": round(total_dur, 3),
            "transcribe_sec": round(transcribe_sec, 3),
            "rtf": round(transcribe_sec / max(total_dur, 1e-6), 3),
            "vad_applied": bool(vad_filter),
            "segments": segments,
            "borrowed_model_fallback": False,
        }

    # ── End-to-End Voice-to-Voice Round-Trip ─────────────────────────────────

    def round_trip_audio_turn(
        self,
        audio_in_path: Path | str,
        conversation_system: Any,
        *,
        peer_id: str = "voice_peer",
        voice: Optional[str] = None,
        dialect: Optional[str] = None,
        tts_engine: str = "auto",
        out_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Full voice-to-voice turn: Audio -> Silero VAD -> Whisper STT -> Aureon -> Neural TTS WAV."""
        vad_info = self.detect_speech_segments(audio_in_path)
        stt = self.transcribe(audio_in_path, vad_filter=True)
        heard_text = str(stt.get("text") or "").strip()
        if not stt.get("ok") or not heard_text:
            return {
                "ok": False,
                "stage": "stt",
                "vad": vad_info,
                "stt": stt,
                "borrowed_model_fallback": False,
            }

        turn = conversation_system.converse(
            heard_text,
            peer_id=peer_id,
            source="neural_audio_stt",
            voice=voice,
            dialect=dialect,
            synthesize_audio=False,
        )
        tts = self.synthesize(
            turn.reply,
            voice=turn.voice,
            dialect=turn.dialect,
            engine=tts_engine,
            out_dir=out_dir or conversation_system.audio_output_dir,
            filename_stem=f"{peer_id}_t{turn.turn_index:02d}_{turn.voice}",
        )
        return {
            "ok": bool(tts.get("synthesized")),
            "vad": vad_info,
            "stt": stt,
            "turn": turn.to_dict(),
            "tts": tts,
            "borrowed_model_fallback": False,
        }

    # ── Voice Showcase & Round-Trip Proof Generator ──────────────────────────

    def generate_voice_samples(
        self,
        out_dir: Path,
        *,
        audit_out: Path | None = None,
    ) -> dict[str, Any]:
        """Generate real playable WAV showcase clips + live voice-to-voice proof."""
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        specs = [
            ("poet_kokoro", "poet", "ulster_belfast", "kokoro",
             "No forged signature ever anchored a steel beam against a coast gale. Weigh the load, score every reading in ink, and leave the margin wide for doubt."),
            ("gangster_kokoro", "gangster", "london_mle_cockney", "kokoro",
             "Nobody slips a backdoor into my kit. Rig the docket and you pay the debt yourself. Check each bolt and shut the yard gate the instant a digit smells bent."),
            ("street_poet_kokoro", "street_poet", "ulster_belfast", "kokoro",
             "Men who forge a docket always bet the fog will hide the wreck. No backdoor touches this steel rig. Weigh the load on the quay and keep every doubt in pencil."),
            ("world_correspondent_kokoro", "world_correspondent", "standard_plain", "kokoro",
             "From Belfast quays to Lagos yards and Mumbai ports, dock crews refuse hidden backdoors inside a shared ledger. Measure first, record in ink, and leave missing feeds blank."),
            ("dublin_irish_piper", "poet", "dublin_irish", "piper",
             "Story horse, I will yeah hand over the keys to that rig. The ledger stays honest and every true count goes down in ink before dark."),
            ("scottish_piper", "banksman", "scottish_ulster_scots", "piper",
             "I dinnae ken why they rush the lift in dreich wind. Hold the gate, check the bolts, and mark the true weight on the board."),
            ("northern_england_piper", "gangster", "northern_england", "piper",
             "Ey up our kid, dead chuffed the lift is sorted. Hand me the straight count and we leave nowt to chance on the yard floor."),
        ]

        samples = []
        for stem, voice, dialect, eng, text in specs:
            res = self.synthesize(
                text,
                voice=voice,
                dialect=dialect,
                engine=eng,
                out_path=out_dir / f"{stem}.wav",
            )
            samples.append({"name": stem, "text": text, **res})

        # Live voice-to-voice round-trip proof (Piper -> VAD -> Whisper -> Aureon -> Kokoro -> Whisper)
        from aureon.intelligence.aureon_two_way_conversation import (
            AureonTwoWayConversationSystem,
        )

        prompt_wav = out_dir / "roundtrip_prompt_piper.wav"
        prompt_text = "What is 17 times 24?"
        prompt_tts = self.synthesize(
            prompt_text,
            voice="banksman",
            dialect="northern_england",
            engine="piper",
            out_path=prompt_wav,
        )
        conv = AureonTwoWayConversationSystem(
            session_state_path=None,
            audio_output_dir=out_dir,
            use_meaning_resolver=False,
            allow_live_world_sense=False,
        )
        rt = self.round_trip_audio_turn(
            prompt_wav,
            conv,
            peer_id="roundtrip_proof",
            voice="gangster",
            dialect="london_mle_cockney",
            tts_engine="kokoro",
            out_dir=out_dir,
        )
        reply_verify = (
            self.transcribe(rt["tts"]["wav_path"], vad_filter=True)
            if rt.get("tts", {}).get("wav_path")
            else {"ok": False, "text": ""}
        )

        summary = {
            "schema": SCHEMA_VERSION,
            "models_status": self.status(),
            "samples_count": len(samples),
            "samples_synthesized": sum(1 for s in samples if s.get("synthesized")),
            "samples": samples,
            "round_trip_proof": {
                "prompt_text": prompt_text,
                "prompt_tts": prompt_tts,
                "vad": rt.get("vad"),
                "inbound_stt": rt.get("stt"),
                "aureon_reply": (rt.get("turn") or {}).get("reply"),
                "aureon_route": (rt.get("turn") or {}).get("route"),
                "outbound_tts": rt.get("tts"),
                "reply_back_transcription": reply_verify,
                "answer_408_confirmed": bool(
                    "408" in str(reply_verify.get("text") or "")
                    or "four hundred" in str(reply_verify.get("text") or "").lower()
                ),
            },
            "borrowed_model_fallback": False,
        }
        if audit_out is not None:
            ap = Path(audit_out)
            ap.parent.mkdir(parents=True, exist_ok=True)
            ap.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary


# ---------------------------------------------------------------------------
# Singleton & CLI
# ---------------------------------------------------------------------------

_ENGINE_SINGLETON: Optional[AureonNeuralAudioEngine] = None
_ENGINE_LOCK = threading.Lock()


def get_neural_audio_engine(models_dir: Path | str | None = None) -> AureonNeuralAudioEngine:
    global _ENGINE_SINGLETON
    if models_dir is not None:
        return AureonNeuralAudioEngine(models_dir=models_dir)
    with _ENGINE_LOCK:
        if _ENGINE_SINGLETON is None:
            _ENGINE_SINGLETON = AureonNeuralAudioEngine()
        return _ENGINE_SINGLETON


def main() -> int:
    parser = argparse.ArgumentParser(description="Aureon Open-Source Neural Audio Engine")
    parser.add_argument("--status", action="store_true", help="Print stack & model readiness")
    parser.add_argument("--speak", type=str, default="", help="Synthesize text to WAV")
    parser.add_argument("--voice", type=str, default="street_poet", help="Aureon voice ID")
    parser.add_argument("--dialect", type=str, default="standard_plain", help="Dialect ID")
    parser.add_argument("--engine", type=str, default="auto", choices=["auto", "kokoro", "piper", "espeak-ng"])
    parser.add_argument("--out", type=str, default="", help="Output WAV path")
    parser.add_argument("--transcribe", type=str, default="", help="Transcribe audio file offline")
    parser.add_argument("--demo-samples", type=str, default="", help="Generate voice showcase WAVs into directory")
    parser.add_argument("--audit-out", type=str, default="", help="Write JSON audit summary path")
    args = parser.parse_args()

    eng = get_neural_audio_engine()

    if args.demo_samples:
        out = eng.generate_voice_samples(
            Path(args.demo_samples),
            audit_out=Path(args.audit_out) if args.audit_out else None,
        )
        print(json.dumps({
            "schema": out["schema"],
            "samples_synthesized": out["samples_synthesized"],
            "samples_count": out["samples_count"],
            "round_trip_inbound_stt": out["round_trip_proof"]["inbound_stt"].get("text"),
            "round_trip_reply_stt": out["round_trip_proof"]["reply_back_transcription"].get("text"),
            "answer_408_confirmed": out["round_trip_proof"]["answer_408_confirmed"],
            "audit_out": args.audit_out or None,
        }, indent=2))
        return 0
    if args.speak:
        out_p = Path(args.out) if args.out else Path("/home/antigravity/aureon-screenplay/voice_samples/cli_out.wav")
        print(json.dumps(eng.synthesize(args.speak, voice=args.voice, dialect=args.dialect, engine=args.engine, out_path=out_p), indent=2))
        return 0
    if args.transcribe:
        print(json.dumps(eng.transcribe(Path(args.transcribe)), indent=2))
        return 0

    print(json.dumps(eng.status(), indent=2))
    return 0


__all__ = [
    "SCHEMA_VERSION",
    "DEFAULT_MODELS_DIR",
    "HAS_KOKORO",
    "HAS_PIPER",
    "HAS_FASTER_WHISPER",
    "HAS_SOUNDFILE",
    "HAS_FFMPEG",
    "HAS_ESPEAK_NG",
    "KOKORO_VOICE_BY_AUREON_VOICE",
    "KOKORO_DIALECT_OVERRIDES",
    "PIPER_VOICE_BY_DIALECT",
    "AureonNeuralAudioEngine",
    "get_neural_audio_engine",
]

if __name__ == "__main__":
    raise SystemExit(main())
