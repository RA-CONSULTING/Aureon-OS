#!/usr/bin/env python3
"""Live Hardware Verification: Voice Output (TTS), Mic Input, STT, 7B Voice Cognition & Desktop Control.

Runs real end-to-end checks on this Windows PC:
  1. Offline TTS (`pyttsx3` / Windows SAPI `Microsoft Hazel Desktop en-GB`):
     saves `state/voice_test_stt_input.wav` AND speaks live through speakers/headphones.
  2. Live microphone capture via `sounddevice` (1.0s @ 16 kHz) + `speech_recognition.Microphone` (PyAudio).
  3. End-to-end STT round-trip via `KimiVoiceAdapter.recognize_audio()` on the synthesized WAV.
  4. Voice -> `SovereignAutonomousCognition` (`aureon-7b-v65k` + live HNC/energy tools) round-trip.
  5. Live desktop control via `LazyPyAutoGUIBackend` & `SafeDesktopControl`:
     screen size, real PNG screenshot capture, foreground window metadata,
     voice `"arm desktop live"`, `"move mouse to x1, y1"` (+60px nudge, verified!),
     return to exact `(x0, y0)` (verified!), and emergency-stop toggle check.
     Never clicks or types into any user window.

Saves BOM-free UTF-8 JSON receipt to `state/voice_mic_desktop_test.json`.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIR = REPO_ROOT / "training"
NLTK_DIR = REPO_ROOT / ".venv" / "nltk_data"
for _p in (str(REPO_ROOT), str(TRAINING_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
if NLTK_DIR.is_dir():
    os.environ.setdefault("NLTK_DATA", str(NLTK_DIR))

import numpy as np
import pyttsx3
import sounddevice as sd
import speech_recognition as sr

from aureon.autonomous.aureon_governed_desktop_gateway import LazyPyAutoGUIBackend
from aureon.autonomous.aureon_kimi_voice_adapter import (
    HAS_FASTER_WHISPER,
    HAS_POCKETSPHINX,
    KimiVoiceAdapter,
)
from aureon.autonomous.aureon_unified_voice_agent import UnifiedVoiceAgent

OUT_RECEIPT = REPO_ROOT / "state" / "voice_mic_desktop_test.json"
STT_WAV = REPO_ROOT / "state" / "voice_test_stt_input.wav"


def test_tts_and_wav() -> dict[str, Any]:
    res: dict[str, Any] = {"ok": False}
    t0 = time.perf_counter()
    try:
        STT_WAV.parent.mkdir(parents=True, exist_ok=True)
        wav_eng = pyttsx3.init()
        chosen_voice = ""
        for v in wav_eng.getProperty("voices") or []:
            name = str(getattr(v, "name", "") or "")
            if "hazel" in name.lower() or "en-gb" in name.lower():
                wav_eng.setProperty("voice", v.id)
                chosen_voice = name
                break
        wav_eng.setProperty("rate", 170)
        wav_eng.save_to_file("Aureon status check", str(STT_WAV))
        wav_eng.runAndWait()
        wav_eng.stop()

        wav_size = STT_WAV.stat().st_size if STT_WAV.is_file() else 0

        # Live audible output through UnifiedVoiceAgent -> ConversationLoop._speak (pyttsx3 SAPI)
        agent = UnifiedVoiceAgent(speak_enabled=True, peer_id="live_hw_test")
        phrase = "Aureon OS voice engine live test. Full autonomy and Aureon 7B are online on this computer."
        agent.speak_text(phrase)
        st = agent.status()
        loop_st = agent.loop.status()
        res = {
            "ok": wav_size > 4000 and loop_st.get("last_tts_backend") == "pyttsx3_sapi",
            "backend": loop_st.get("last_tts_backend"),
            "voice": loop_st.get("last_tts_voice") or chosen_voice,
            "wav_path": str(STT_WAV),
            "wav_bytes": wav_size,
            "spoken_phrase": phrase,
            "queen_gtts_shadow_fixed": loop_st.get("local_tts_enabled") is True,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "agent_last_error": st.get("last_error") or "",
        }
    except Exception as exc:
        res = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    return res


def test_microphone_capture() -> dict[str, Any]:
    res: dict[str, Any] = {"ok": False}
    t0 = time.perf_counter()
    try:
        devs = sd.query_devices()
        inputs = [
            {"index": i, "name": d["name"], "channels": int(d["max_input_channels"])}
            for i, d in enumerate(devs)
            if int(d["max_input_channels"]) > 0
        ]
        # 1.0s mono 16kHz live capture via sounddevice
        frames = sd.rec(16000, samplerate=16000, channels=1, dtype="float32")
        sd.wait()
        arr = np.asarray(frames, dtype=np.float32).flatten()
        rms = float(np.sqrt(np.mean(arr ** 2))) if arr.size else 0.0
        peak = float(np.max(np.abs(arr))) if arr.size else 0.0
        dbfs = round(20.0 * math.log10(max(rms, 1e-9)), 2)

        # Verify PyAudio stream through speech_recognition.Microphone
        pyaudio_ok = False
        energy_threshold = None
        pyaudio_err = ""
        try:
            r = sr.Recognizer()
            with sr.Microphone() as src:
                r.adjust_for_ambient_noise(src, duration=0.4)
                energy_threshold = round(float(r.energy_threshold), 2)
                pyaudio_ok = True
        except Exception as exc:
            pyaudio_err = f"{type(exc).__name__}: {exc}"

        res = {
            "ok": bool(inputs) and arr.size == 16000 and pyaudio_ok,
            "input_device_count": len(inputs),
            "input_devices": inputs[:5],
            "sample_count": int(arr.size),
            "rms": round(rms, 6),
            "peak": round(peak, 6),
            "dbfs": dbfs,
            "pyaudio_mic_stream_ok": pyaudio_ok,
            "calibrated_energy_threshold": energy_threshold,
            "pyaudio_error": pyaudio_err,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }
    except Exception as exc:
        res = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    return res


def test_stt_roundtrip() -> dict[str, Any]:
    res: dict[str, Any] = {"ok": False}
    t0 = time.perf_counter()
    try:
        adapter = KimiVoiceAdapter(backend="auto")
        r = sr.Recognizer()
        with sr.AudioFile(str(STT_WAV)) as src:
            audio = r.record(src)
        rec = adapter.recognize_audio(r, audio)
        res = {
            "ok": bool(rec.ok),
            "backend": rec.backend,
            "transcript": rec.text,
            "reason": rec.reason,
            "offline_stt_installed": {
                "faster_whisper": HAS_FASTER_WHISPER,
                "pocketsphinx": HAS_POCKETSPHINX,
            },
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }
    except Exception as exc:
        res = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    return res


def test_voice_to_7b_cognition() -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        agent = UnifiedVoiceAgent(speak_enabled=False, peer_id="live_hw_voice_7b")
        out = agent.handle_text("whats the energy look like", source="voice_live_test")
        rcpt = out.get("receipt") or {}
        return {
            "ok": out.get("ok") is True and out.get("route") == "sovereign_7b" and rcpt.get("borrowed_model_fallback") is False,
            "route": out.get("route"),
            "borrowed_model_fallback": rcpt.get("borrowed_model_fallback"),
            "tools_executed": rcpt.get("tools_executed") or [],
            "reply_preview": str(out.get("reply") or "")[:240],
            "aureon_7b_ms": (rcpt.get("aureon_7b") or {}).get("elapsed_ms"),
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def test_desktop_control() -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        backend = LazyPyAutoGUIBackend()
        screen_w, screen_h = backend.screen_size()
        x0, y0 = backend.pointer_position()
        win = backend.foreground_window()
        png_bytes = backend.capture_screen()
        is_png = png_bytes[:8] == b"\x89PNG\r\n\x1a\n"

        agent = UnifiedVoiceAgent(speak_enabled=False, peer_id="live_hw_desktop")
        ctl = agent.loop.voice_bridge.desktop_control

        # Clear any stale stop file and stale pending actions before test
        if ctl.is_emergency_stopped():
            ctl.clear_emergency_stop()
        ctl.clear_pending()

        arm_res = agent.handle_text("arm desktop live", source="voice_hw_test")
        armed_live = bool(ctl.armed and not ctl.dry_run)

        dx = 60 if x0 + 100 < screen_w else -60
        x1 = max(40, min(screen_w - 40, x0 + dx))
        y1 = max(40, min(screen_h - 40, y0))

        # Two-step documented voice flow: propose -> "approve next desktop action"
        mv1 = agent.handle_text(f"move mouse to {x1}, {y1}", source="voice_hw_test")
        ap1 = agent.handle_text("approve next desktop action", source="voice_hw_test")
        ax1, ay1 = backend.pointer_position()
        moved_ok = abs(ax1 - x1) <= 5 and abs(ay1 - y1) <= 5

        # Return cursor cleanly to original spot via voice proposal + approval
        mv2 = agent.handle_text(f"move mouse to {x0}, {y0}", source="voice_hw_test")
        ap2 = agent.handle_text("approve next desktop action", source="voice_hw_test")
        ax2, ay2 = backend.pointer_position()
        returned_ok = abs(ax2 - x0) <= 5 and abs(ay2 - y0) <= 5

        # Verify emergency stop toggle works, then leave controller cleanly disarmed dry-run until user arms it
        ctl.emergency_stop()
        estop_active = ctl.is_emergency_stopped() and not ctl.armed
        ctl.clear_emergency_stop()
        ctl.set_live_mode(False)

        import pyautogui as _pg
        failsafe = bool(getattr(_pg, "FAILSAFE", False))

        return {
            "ok": bool(is_png and len(png_bytes) > 10000 and armed_live and ap1.get("ok") and ap2.get("ok") and moved_ok and returned_ok and estop_active and failsafe),
            "screen_size": [int(screen_w), int(screen_h)],
            "screenshot_png_valid": is_png,
            "screenshot_bytes": len(png_bytes),
            "foreground_window": {
                "handle": int(win.handle),
                "width": int(win.width),
                "height": int(win.height),
                "title_length": len(win.title or ""),
            },
            "cursor_start": [int(x0), int(y0)],
            "cursor_target": [int(x1), int(y1)],
            "cursor_after_move": [int(ax1), int(ay1)],
            "cursor_after_return": [int(ax2), int(ay2)],
            "moved_ok": moved_ok,
            "returned_ok": returned_ok,
            "armed_live_via_voice": armed_live,
            "arm_reply": arm_res.get("reply"),
            "move1_reply": mv1.get("reply"),
            "approve1_reply": ap1.get("reply"),
            "approve1_ok": bool(ap1.get("ok")),
            "move2_reply": mv2.get("reply"),
            "approve2_reply": ap2.get("reply"),
            "approve2_ok": bool(ap2.get("ok")),
            "emergency_stop_verified": estop_active,
            "pyautogui_failsafe": failsafe,
            "final_desktop_state": {"armed": ctl.armed, "dry_run": ctl.dry_run, "emergency_stopped": ctl.is_emergency_stopped()},
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def main() -> int:
    print("=== 1/5 AUDIBLE TTS (pyttsx3 / Windows SAPI) ===", flush=True)
    tts_res = test_tts_and_wav()
    print(json.dumps(tts_res, indent=2), flush=True)

    print("=== 2/5 MICROPHONE HARDWARE CAPTURE (sounddevice + PyAudio) ===", flush=True)
    mic_res = test_microphone_capture()
    print(json.dumps(mic_res, indent=2), flush=True)

    print("=== 3/5 STT ROUND-TRIP (KimiVoiceAdapter) ===", flush=True)
    stt_res = test_stt_roundtrip()
    print(json.dumps(stt_res, indent=2), flush=True)

    print("=== 4/5 VOICE -> AUREON 7B COGNITION ROUND-TRIP ===", flush=True)
    cog_res = test_voice_to_7b_cognition()
    print(json.dumps(cog_res, indent=2), flush=True)

    print("=== 5/5 LIVE DESKTOP / COMPUTER CONTROL ===", flush=True)
    desk_res = test_desktop_control()
    print(json.dumps(desk_res, indent=2), flush=True)

    report = {
        "schema_version": "aureon-voice-mic-desktop-test-v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tts": tts_res,
        "microphone": mic_res,
        "stt": stt_res,
        "voice_to_7b_cognition": cog_res,
        "desktop_control": desk_res,
        "all_passed": all(bool(x.get("ok")) for x in (tts_res, mic_res, stt_res, cog_res, desk_res)),
    }
    OUT_RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    OUT_RECEIPT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("=== SUMMARY ===")
    for k in ("tts", "microphone", "stt", "voice_to_7b_cognition", "desktop_control"):
        print(f"  {k:24s}: {'PASS' if report[k].get('ok') else 'FAIL'}")
    print(f"Receipt saved: {OUT_RECEIPT}")
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
