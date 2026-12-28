#!/usr/bin/env python3
"""
Minimal Kimi/Aureon voice adapter for local microphone transcription.

This is intentionally small and focused: it provides a stable local
recognition interface for the conversation loop while keeping the
existing Aureon routing and safety controls in place.
"""

from __future__ import annotations

import importlib.util
import os
from dataclasses import dataclass
import io
from typing import Optional

import numpy as np

try:
    import speech_recognition as sr  # type: ignore
except Exception:
    sr = None  # type: ignore


HAS_SPEECH_RECOGNITION = sr is not None
HAS_POCKETSPHINX = importlib.util.find_spec("pocketsphinx") is not None
HAS_FASTER_WHISPER = importlib.util.find_spec("faster_whisper") is not None

AUREON_WHISPER_INITIAL_PROMPT = (
    "Aureon, Aureon-OS, Queen Sero, HNC, Lambda, Gamma, Auris, QGITA, "
    "Schumann, Connectome, Mycelium, CodeArchitect, Belfast, Kraken, Binance, Alpaca."
)
_WHISPER_SILENCE_HALLUCINATIONS = frozenset({
    "thank you",
    "thank you.",
    "thanks for watching",
    "thanks for watching.",
    "thank you for watching",
    "thank you for watching.",
    "you",
    "bye",
    "bye.",
    "mbc",
})


@dataclass
class KimiRecognitionResult:
    ok: bool
    text: str = ""
    backend: str = "unavailable"
    reason: str = ""


class KimiVoiceAdapter:
    """Local-first speech recognizer used by the Aureon conversation loop."""

    def __init__(self, backend: str = "auto") -> None:
        self.backend = (backend or "auto").strip().lower()
        self.last_backend = "unavailable"
        self.dynamic_energy_threshold = _read_bool("AUREON_DYNAMIC_ENERGY", True)
        self.energy_threshold = _read_int("AUREON_ENERGY_THRESHOLD", 300)
        self.pause_threshold = _read_float("AUREON_PAUSE_THRESHOLD", 0.8)
        self.non_speaking_duration = _read_float("AUREON_NON_SPEAKING_DURATION", 0.5)
        self.phrase_threshold = _read_float("AUREON_PHRASE_THRESHOLD", 0.3)
        self.operation_timeout = _read_float("AUREON_OPERATION_TIMEOUT", 8.0)
        self.adjust_duration = _read_float("AUREON_ADJUST_DURATION", 1.0)
        self.google_retries = max(1, _read_int("AUREON_GOOGLE_RETRIES", 2))
        self.capture_retries = max(1, _read_int("AUREON_CAPTURE_RETRIES", 2))
        self.microphone_index = _read_optional_int("AUREON_MIC_DEVICE_INDEX")

    def recognize_audio_file(
        self,
        audio_path: str | os.PathLike[str],
        *,
        language: Optional[str] = None,
        vad_filter: bool = True,
    ) -> KimiRecognitionResult:
        """Transcribe an audio file offline using local Faster-Whisper + Silero VAD."""
        if not HAS_FASTER_WHISPER:
            self.last_backend = "unavailable"
            return KimiRecognitionResult(
                ok=False,
                backend=self.last_backend,
                reason="faster_whisper_unavailable",
            )
        try:
            from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

            res = get_neural_audio_engine().transcribe(
                audio_path,
                language=language,
                vad_filter=vad_filter,
            )
            if res.get("ok") and str(res.get("text") or "").strip():
                self.last_backend = "faster_whisper"
                return KimiRecognitionResult(
                    ok=True,
                    text=str(res["text"]).strip(),
                    backend="faster_whisper",
                )
            self.last_backend = "faster_whisper"
            return KimiRecognitionResult(
                ok=False,
                backend="faster_whisper",
                reason=str(res.get("error") or "empty_transcript"),
            )
        except Exception as exc:
            self.last_backend = "faster_whisper"
            return KimiRecognitionResult(ok=False, backend="faster_whisper", reason=str(exc))

    def recognize_microphone(
        self,
        timeout: float = 5.0,
        phrase_time_limit: float = 8.0,
        adjust_duration: float = 0.5,
    ) -> KimiRecognitionResult:
        if not HAS_SPEECH_RECOGNITION or sr is None:
            self.last_backend = "unavailable"
            return KimiRecognitionResult(ok=False, backend=self.last_backend, reason="speech_recognition_unavailable")

        last_error = "no_speech_detected"
        for _ in range(self.capture_retries):
            recognizer = sr.Recognizer()
            self._configure_recognizer(recognizer)
            try:
                with sr.Microphone(device_index=self.microphone_index) as source:
                    recognizer.adjust_for_ambient_noise(source, duration=max(adjust_duration, self.adjust_duration))
                    audio = recognizer.listen(
                        source,
                        timeout=timeout,
                        phrase_time_limit=phrase_time_limit,
                    )
                return self.recognize_audio(recognizer, audio)
            except sr.WaitTimeoutError as exc:
                self.last_backend = self._backend_order()[0] if self._backend_order() else "unavailable"
                return KimiRecognitionResult(ok=False, backend=self.last_backend, reason=str(exc))
            except Exception as exc:
                last_error = str(exc)
        self.last_backend = self._backend_order()[-1] if self._backend_order() else "unavailable"
        return KimiRecognitionResult(ok=False, backend=self.last_backend, reason=last_error)

    def _recognize_faster_whisper_audio(self, audio: "sr.AudioData") -> KimiRecognitionResult:
        """Transcribe captured sr.AudioData 100% locally via Silero VAD + Faster-Whisper."""
        import soundfile as sf
        from faster_whisper import vad as fw_vad
        from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

        eng = get_neural_audio_engine()
        if not eng.whisper_ready():
            return KimiRecognitionResult(
                ok=False,
                backend="faster_whisper",
                reason="whisper_model_unavailable",
            )
        wav_bytes = audio.get_wav_data(convert_rate=16000, convert_width=2)
        arr, _sr = sf.read(io.BytesIO(wav_bytes), dtype="float32", always_2d=False)
        arr = np.asarray(arr, dtype=np.float32)
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        rms = float(np.sqrt(np.mean(arr ** 2))) if len(arr) else 0.0
        if len(arr) < 1600 or rms < 0.0035:
            return KimiRecognitionResult(
                ok=False,
                backend="faster_whisper",
                reason="no_speech_detected",
            )
        stamps = fw_vad.get_speech_timestamps(arr, sampling_rate=16000)
        if not stamps:
            return KimiRecognitionResult(
                ok=False,
                backend="faster_whisper",
                reason="no_speech_detected",
            )
        res = eng.transcribe(
            arr,
            language="en",
            vad_filter=True,
            initial_prompt=AUREON_WHISPER_INITIAL_PROMPT,
        )
        text = str(res.get("text") or "").strip()
        if not res.get("ok") or not text:
            return KimiRecognitionResult(
                ok=False,
                backend="faster_whisper",
                reason=str(res.get("error") or "empty_transcript"),
            )
        if text.lower() in _WHISPER_SILENCE_HALLUCINATIONS and rms < 0.015 and float(res.get("duration_sec") or 0.0) < 2.2:
            return KimiRecognitionResult(
                ok=False,
                backend="faster_whisper",
                reason="no_speech_detected",
            )
        return KimiRecognitionResult(ok=True, text=text, backend="faster_whisper")

    def recognize_audio(self, recognizer: "sr.Recognizer", audio: "sr.AudioData") -> KimiRecognitionResult:
        backends = self._backend_order()
        last_error = "recognition_failed"
        for backend in backends:
            try:
                if backend == "faster_whisper":
                    fw_res = self._recognize_faster_whisper_audio(audio)
                    self.last_backend = "faster_whisper"
                    if fw_res.ok:
                        return fw_res
                    # Do NOT fall back to cloud Google STT when Silero VAD confirms silence
                    if fw_res.reason in {"no_speech_detected", "empty_transcript"}:
                        return fw_res
                    last_error = fw_res.reason or "faster_whisper_failed"
                    continue
                if backend == "sphinx":
                    text = recognizer.recognize_sphinx(audio)
                elif backend == "google":
                    text = self._recognize_google_with_retries(recognizer, audio)
                else:
                    continue
                text = (text or "").strip()
                if text:
                    self.last_backend = backend
                    return KimiRecognitionResult(ok=True, text=text, backend=backend)
            except Exception as exc:
                last_error = str(exc)
                continue
        self.last_backend = backends[-1] if backends else "unavailable"
        return KimiRecognitionResult(ok=False, backend=self.last_backend, reason=last_error)

    def _whisper_ready(self) -> bool:
        if importlib.util.find_spec("faster_whisper") is None:
            return False
        try:
            from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

            return bool(get_neural_audio_engine().whisper_ready())
        except Exception:
            return False

    def status(self) -> dict:
        whisper_pkg = importlib.util.find_spec("faster_whisper") is not None
        return {
            "speech_recognition_available": HAS_SPEECH_RECOGNITION,
            "pocketsphinx_available": HAS_POCKETSPHINX,
            "faster_whisper_available": whisper_pkg,
            "faster_whisper_ready": self._whisper_ready(),
            "configured_backend": self.backend,
            "last_backend": self.last_backend,
            "microphone_index": self.microphone_index,
            "dynamic_energy_threshold": self.dynamic_energy_threshold,
            "energy_threshold": self.energy_threshold,
            "pause_threshold": self.pause_threshold,
            "non_speaking_duration": self.non_speaking_duration,
            "phrase_threshold": self.phrase_threshold,
            "adjust_duration": self.adjust_duration,
            "google_retries": self.google_retries,
            "capture_retries": self.capture_retries,
        }

    def _backend_order(self) -> list[str]:
        whisper_ok = self._whisper_ready()
        if self.backend in {"faster_whisper", "whisper", "local"}:
            return ["faster_whisper"] if whisper_ok else []
        if self.backend == "sphinx":
            return ["sphinx"] if HAS_POCKETSPHINX else []
        if self.backend == "google":
            return ["google"]
        if self.backend == "google_first":
            order = ["google"]
            if whisper_ok:
                order.append("faster_whisper")
            if HAS_POCKETSPHINX:
                order.append("sphinx")
            return order
        order: list[str] = []
        if whisper_ok:
            order.append("faster_whisper")
        if HAS_POCKETSPHINX:
            order.append("sphinx")
        if os.getenv("AUREON_STT_OFFLINE_ONLY", "0").strip().lower() not in {"1", "true", "yes"}:
            order.append("google")
        return order

    def _configure_recognizer(self, recognizer: "sr.Recognizer") -> None:
        recognizer.dynamic_energy_threshold = self.dynamic_energy_threshold
        recognizer.energy_threshold = self.energy_threshold
        recognizer.pause_threshold = self.pause_threshold
        recognizer.non_speaking_duration = self.non_speaking_duration
        recognizer.phrase_threshold = self.phrase_threshold
        recognizer.operation_timeout = self.operation_timeout

    def _recognize_google_with_retries(self, recognizer: "sr.Recognizer", audio: "sr.AudioData") -> str:
        last_error = "google_recognition_failed"
        for _ in range(self.google_retries):
            try:
                return recognizer.recognize_google(audio)
            except Exception as exc:
                last_error = str(exc)
        raise RuntimeError(last_error)


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value.strip())
    except Exception:
        return default


def _read_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return float(value.strip())
    except Exception:
        return default


def _read_optional_int(name: str) -> Optional[int]:
    value = os.getenv(name)
    if value is None or not value.strip():
        return None
    try:
        return int(value.strip())
    except Exception:
        return None
