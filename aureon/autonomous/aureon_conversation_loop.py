#!/usr/bin/env python3
"""
Safe local voice conversation loop.

This unified service connects:
- voice input (microphone when available, otherwise simulated inbox/prompt)
- the safe voice command bridge
- Queen voice output for acknowledgements
"""

from __future__ import annotations

import argparse
import builtins
import importlib.util
import json
import logging
import os
import re
import shutil
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_THIS_DIR, "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

_VOICE_ACTIVITY_FEED_PATH = Path(_REPO_ROOT) / "state" / "voice_activity_feed.jsonl"
_DEFAULT_AUDIO_DIR = Path(_REPO_ROOT) / "state" / "conversation_audio"

_SILENT_LISTEN_REASONS = frozenset({
    "",
    "speech_recognition_unavailable",
    "listening timed out while waiting for phrase to start",
    "no_speech_detected",
    "empty_transcript",
    "recognition_failed",
})


def _clean_for_spoken_voice(text: str, max_chars: int = 480) -> str:
    """Convert rich markdown/technical replies into smooth natural spoken sentences."""
    raw = str(text or "")
    # Drop fenced code blocks from spoken audio
    raw = re.sub(r"```.*?```", " ", raw, flags=re.S)
    # Remove raw hex SHA hashes, backticks, markdown emphasis/links
    raw = re.sub(r"\(sha256:[0-9a-fA-F]+\)", "", raw)
    raw = re.sub(r"\bsha256:[0-9a-fA-F]+\b", "", raw)
    raw = re.sub(r"https?://\S+", "", raw)
    raw = re.sub(r"`([^`]+)`", r"\1", raw)
    raw = re.sub(r"[*_#>~]+", " ", raw)
    raw = raw.replace("Λ(t)", "Lambda").replace("Γ", "Gamma").replace("ψ", "Psi")
    raw = re.sub(r"\s+", " ", raw).strip()
    if len(raw) <= max_chars:
        return raw
    clipped = raw[:max_chars]
    last_stop = max(clipped.rfind(". "), clipped.rfind("! "), clipped.rfind("? "))
    if last_stop >= int(max_chars * 0.45):
        return clipped[: last_stop + 1].strip()
    return clipped.rsplit(" ", 1)[0].strip() + "."

from aureon.autonomous.aureon_voice_command_bridge import VoiceCommandBridge, build_default_voice_bridge
from aureon.autonomous.aureon_elephant_memory import ElephantMemory, build_default_elephant_memory

try:
    from aureon.queen.queen_voice_engine import (
        QueenVoiceEngine,
        TTS_AVAILABLE as QUEEN_TTS_AVAILABLE,
    )
    HAS_QUEEN_VOICE = True
except Exception:
    QueenVoiceEngine = None  # type: ignore
    QUEEN_TTS_AVAILABLE = False
    HAS_QUEEN_VOICE = False

try:
    import pyttsx3  # type: ignore
    HAS_PYTTSX3 = True
except Exception:
    pyttsx3 = None  # type: ignore
    HAS_PYTTSX3 = False

try:
    import speech_recognition as sr  # type: ignore
    HAS_SPEECH_RECOGNITION = True
except Exception:
    sr = None  # type: ignore
    HAS_SPEECH_RECOGNITION = False

HAS_POCKETSPHINX = importlib.util.find_spec("pocketsphinx") is not None
HAS_ESPEAK_NG = shutil.which("espeak-ng") is not None

try:
    from aureon.autonomous.aureon_kimi_voice_adapter import KimiVoiceAdapter
except Exception:
    KimiVoiceAdapter = None  # type: ignore

try:
    from aureon.autonomous.aureon_agent_core import AureonAgentCore
    HAS_AGENT_CORE = True
except Exception:
    AureonAgentCore = None  # type: ignore
    HAS_AGENT_CORE = False

try:
    from aureon.intelligence.aureon_two_way_conversation import (
        AureonTwoWayConversationSystem,
        synthesize_reply_wav,
    )
    HAS_TWO_WAY = True
except Exception:
    AureonTwoWayConversationSystem = None  # type: ignore
    synthesize_reply_wav = None  # type: ignore
    HAS_TWO_WAY = False


logger = logging.getLogger(__name__)

DEFAULT_STATE_PATH = Path("state/conversation_loop_state.json")


def safe_print(*args: Any, **kwargs: Any) -> None:
    try:
        builtins.print(*args, **kwargs)
    except Exception:
        pass


class ConversationLoop:
    def __init__(
        self,
        voice_bridge: Optional[VoiceCommandBridge] = None,
        state_path: Optional[Path] = None,
        speak_enabled: bool = True,
        memory: Optional[ElephantMemory] = None,
        two_way_system: Optional[Any] = None,
        peer_id: str = "local_operator",
        enable_two_way: bool = True,
        audio_output_dir: Optional[Path] = None,
    ) -> None:
        self.voice_bridge = voice_bridge or build_default_voice_bridge()
        self.memory = memory or build_default_elephant_memory()
        self.state_path = Path(state_path or DEFAULT_STATE_PATH)
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.peer_id = (peer_id or "").strip() or "local_operator"
        self.speak_enabled = bool(speak_enabled)
        self.audio_output_dir = Path(audio_output_dir) if audio_output_dir is not None else _DEFAULT_AUDIO_DIR
        self.audio_output_dir.mkdir(parents=True, exist_ok=True)
        self.last_audio_path = ""

        self.running = False
        self.last_error = ""
        self.last_heard = ""
        self.last_reply = ""
        self.recent_exchanges: list[Dict[str, Any]] = []
        self.max_recent = 20
        # Only instantiate QueenVoiceEngine when gTTS+pygame are actually available;
        # otherwise fall through cleanly to offline Windows SAPI / pyttsx3.
        self.voice_engine = (
            QueenVoiceEngine(enabled=speak_enabled)
            if HAS_QUEEN_VOICE and QUEEN_TTS_AVAILABLE and QueenVoiceEngine is not None
            else None
        )
        self.local_tts_enabled = bool(speak_enabled and self.voice_engine is None and HAS_PYTTSX3)
        self.espeak_fallback_enabled = bool(
            speak_enabled and self.voice_engine is None and not HAS_PYTTSX3 and HAS_ESPEAK_NG
        )
        self.last_tts_backend = ""
        self.last_tts_voice = ""
        self._local_tts_engine = None
        self._local_tts_lock = threading.Lock()
        self._sovereign_cognition = None
        backend = os.getenv("AUREON_SPEECH_BACKEND", "auto")
        self.voice_adapter = KimiVoiceAdapter(backend=backend) if KimiVoiceAdapter is not None else None

        # Unified two-way conversation engine (offline-first, stateful, multi-turn)
        self.two_way: Optional[Any] = two_way_system
        if self.two_way is None and enable_two_way and HAS_TWO_WAY and AureonTwoWayConversationSystem is not None:
            try:
                sess_path = self.state_path.parent / "two_way_conversation_sessions.json"
                self.two_way = AureonTwoWayConversationSystem(
                    session_state_path=sess_path,
                    audio_output_dir=self.audio_output_dir,
                    use_meaning_resolver=False,
                )
            except Exception as exc:
                logger.debug("Two-way conversation engine init skipped: %s", exc)
                self.two_way = None

        # Agent core for autonomous task execution
        self._agent = None
        if HAS_AGENT_CORE and AureonAgentCore is not None:
            try:
                self._agent = AureonAgentCore()
            except Exception:
                self._agent = None

        self._persist()

    @staticmethod
    def _is_explicit_bridge_command(text: str) -> bool:
        lower = text.strip().lower()
        exact = {
            "approve next desktop action",
            "approve desktop action",
            "arm desktop dry run",
            "arm desktop dry",
            "enable desktop dry run",
            "arm desktop live",
            "enable live desktop",
            "enable desktop live mode",
            "disarm desktop",
            "disable desktop control",
            "clear desktop actions",
            "clear pending desktop actions",
            "approve next code proposal",
            "approve code proposal",
            "reject next code proposal",
            "reject code proposal",
            "clear code proposals",
            "clear pending code proposals",
            "emergency stop",
        }
        if lower in exact:
            return True
        prefixes = (
            "search repo ",
            "search files ",
            "search for ",
            "inspect file ",
            "open file ",
            "type ",
            "press key ",
            "move mouse ",
            "click ",
        )
        return any(lower.startswith(p) for p in prefixes)

    def _get_sovereign_cognition(self) -> Optional[Any]:
        if os.getenv("AUREON_VOICE_USE_7B", "1").strip().lower() in {"0", "false", "no", "off"}:
            return None
        if self._sovereign_cognition is None:
            try:
                from aureon.operator.sovereign_autonomous_cognition import (
                    SovereignAutonomousCognition,
                )

                self._sovereign_cognition = SovereignAutonomousCognition()
            except Exception as exc:
                logger.debug("SovereignAutonomousCognition unavailable for voice loop: %s", exc)
                self._sovereign_cognition = None
        return self._sovereign_cognition

    def handle_text(self, text: str, source: str = "text", peer_id: Optional[str] = None) -> Dict[str, Any]:
        pid = (peer_id or self.peer_id).strip() or "local_operator"
        self.memory.remember_transcript(text=text, source=source)
        self.memory.set_default_objective_from_text(text)

        # Route natural-language speech through SovereignAutonomousCognition (100% in-house 7B + 18 tools)
        # while keeping explicit desktop/code/bridge commands routed directly to SafeDesktopControl.
        if not self._is_explicit_bridge_command(text):
            cog = self._get_sovereign_cognition()
            if cog is not None:
                try:
                    out = cog.reason(text, peer_id=pid)
                    if out.get("ok") and out.get("reply"):
                        reply = str(out["reply"])
                        spoken = _clean_for_spoken_voice(str(out.get("spoken_reply") or reply))
                        result = {
                            "ok": True,
                            "route": str(out.get("route") or "sovereign_7b"),
                            "borrowed_model_fallback": bool(out.get("borrowed_model_fallback")),
                            "tools_executed": list(out.get("tools_executed") or []),
                            "mutations_executed": list(out.get("mutations_executed") or []),
                        }
                        self.memory.remember_result(result, source="conversation_loop")
                        self.last_heard = text
                        self.last_reply = reply
                        self.recent_exchanges.append({
                            "heard": text,
                            "reply": reply,
                            "source": source,
                            "result": result,
                            "ts": time.time(),
                        })
                        self.recent_exchanges = self.recent_exchanges[-self.max_recent:]
                        self._speak(spoken, dialect=out.get("dialect"), voice=out.get("voice"))
                        self._log_voice_activity(
                            heard=text,
                            reply=reply,
                            spoken=spoken,
                            source=source,
                            route=result["route"],
                            tools=result["tools_executed"],
                            mutations=result["mutations_executed"],
                        )
                        self._persist()
                        return {"ok": True, "route": result["route"], "result": result, "reply": reply, "receipt": out}
                except Exception as exc:
                    self.last_error = str(exc)
                    logger.debug("sovereign_7b voice fallback to two_way: %s", exc)

        # Fallback: Route natural multi-turn conversation through the Two-Way engine
        if self.two_way is not None and not self._is_explicit_bridge_command(text):
            turn = self.two_way.converse(text, peer_id=pid, source=source)
            turn_dict = turn.to_dict()
            result = {"ok": True, "route": f"two_way:{turn.route}", "turn": turn_dict}
            self.memory.remember_result(result, source="conversation_loop")
            reply = turn.reply
            self.last_heard = text
            self.last_reply = reply
            self.recent_exchanges.append({
                "heard": text,
                "reply": reply,
                "source": source,
                "result": result,
                "ts": time.time(),
            })
            self.recent_exchanges = self.recent_exchanges[-self.max_recent:]
            self._speak(reply, dialect=turn.dialect)
            self._persist()
            return {"ok": True, "result": result, "reply": reply, "turn": turn_dict}

        result = self._handle_agent_command(text=text, source=source)
        bridge_status = self.voice_bridge.status()
        cognition = dict(bridge_status.get("cognition", {}) or {})
        last_intent = dict(cognition.get("last_intent", {}) or {})
        if last_intent:
            self.memory.remember_intent(last_intent, source="voice_cognition")
        # Fall back cleanly to two-way conversation if bridge couldn't match a command
        if self.two_way is not None and (
            result.get("route") == "generic_task" or not result.get("ok", False)
        ):
            turn = self.two_way.converse(text, peer_id=pid, source=source)
            turn_dict = turn.to_dict()
            result = {"ok": True, "route": f"two_way:{turn.route}", "turn": turn_dict}
            reply = turn.reply
            self.memory.remember_result(result, source="conversation_loop")
            self.last_heard = text
            self.last_reply = reply
            self.recent_exchanges.append({
                "heard": text,
                "reply": reply,
                "source": source,
                "result": result,
                "ts": time.time(),
            })
            self.recent_exchanges = self.recent_exchanges[-self.max_recent:]
            self._speak(reply, dialect=turn.dialect)
            self._persist()
            return {"ok": True, "result": result, "reply": reply, "turn": turn_dict}

        self.memory.remember_result(result, source="conversation_loop")
        if result.get("ok"):
            self.memory.advance_step(note=str(result.get("route") or "completed"))
        reply = self._build_reply(text, result)
        self.last_heard = text
        self.last_reply = reply
        self.recent_exchanges.append({
            "heard": text,
            "reply": reply,
            "source": source,
            "result": result,
            "ts": time.time(),
        })
        self.recent_exchanges = self.recent_exchanges[-self.max_recent:]
        self._speak(reply)
        self._log_voice_activity(
            heard=text,
            reply=reply,
            spoken=_clean_for_spoken_voice(reply),
            source=source,
            route=str(result.get("route") or "bridge"),
            tools=[str(result.get("route") or "bridge")],
            mutations=[],
        )
        self._persist()
        return {"ok": True, "result": result, "reply": reply}

    def process_inbox(self) -> Dict[str, Any]:
        before = len(self.voice_bridge.recent_commands)
        processed = self.voice_bridge.process_inbox()
        after_items = self.voice_bridge.recent_commands[before:]
        for item in after_items:
            text = str(item.get("text") or "")
            result = dict(item.get("result") or {})
            reply = self._build_reply(text, result)
            self.last_heard = text
            self.last_reply = reply
            self.recent_exchanges.append({
                "heard": text,
                "reply": reply,
                "source": str(item.get("source") or "inbox"),
                "result": result,
                "ts": time.time(),
            })
            self.recent_exchanges = self.recent_exchanges[-self.max_recent:]
            self._speak(reply)
        self._persist()
        return {"processed": processed.get("processed", 0), "reply_count": len(after_items)}

    def run_agent_mode(self, interval: float = 0.4, microphone: bool = False) -> None:
        self.running = True
        self._persist()
        mode = "microphone" if microphone else "inbox"
        st = self.status()
        neural_tts = bool(st.get("neural_audio_available"))
        whisper_ok = bool((st.get("voice_adapter") or {}).get("faster_whisper_ready"))
        safe_print(f"VOICE AGENT: starting in {mode} mode (100% in-house neural audio)")
        safe_print(f"VOICE AGENT: speech_recognition_available={HAS_SPEECH_RECOGNITION}")
        safe_print(f"VOICE AGENT: faster_whisper_ready={whisper_ok} (local Silero VAD + Whisper)")
        safe_print(f"VOICE AGENT: neural_tts_ready={neural_tts} (Kokoro-82M 24kHz + Piper VITS)")
        safe_print(f"VOICE AGENT: voice_output_available={st.get('voice_output_available', False)}")
        safe_print(f"VOICE AGENT: inbox={self.voice_bridge.inbox_path}")
        if microphone and not HAS_SPEECH_RECOGNITION:
            safe_print("VOICE AGENT: microphone mode requested, but speech_recognition is not installed.")
        self._speak(
            f"Aureon voice engine is online in {mode} mode. Neural speech and local listening are ready.",
            voice="street_poet",
            dialect="standard_plain",
        )
        while self.running:
            try:
                if microphone and HAS_SPEECH_RECOGNITION:
                    safe_print("VOICE AGENT: listening for microphone input...")
                    heard = self.listen_once(timeout=3.0, phrase_time_limit=10.0)
                    if heard.get("ok"):
                        safe_print(f"VOICE AGENT: heard -> {self.last_heard}")
                        safe_print(f"VOICE AGENT: reply [{self.last_tts_backend}|{self.last_tts_voice}] -> {self.last_reply}")
                    else:
                        reason = str(heard.get("reason") or "")
                        if reason not in _SILENT_LISTEN_REASONS:
                            self.last_error = reason
                            safe_print(f"VOICE AGENT: error -> {self.last_error}")
                            self._persist()
                else:
                    result = self.process_inbox()
                    if result.get("processed"):
                        safe_print(f"VOICE AGENT: processed {result.get('processed', 0)} queued voice command(s)")
                        safe_print(f"VOICE AGENT: last heard -> {self.last_heard}")
                        safe_print(f"VOICE AGENT: last reply -> {self.last_reply}")
            except Exception as exc:
                self.last_error = str(exc)
                safe_print(f"VOICE AGENT: fatal loop error -> {self.last_error}")
                self._persist()
            else:
                self._persist()
            time.sleep(interval)

    def listen_once(self, timeout: float = 5.0, phrase_time_limit: float = 8.0) -> Dict[str, Any]:
        if not HAS_SPEECH_RECOGNITION or sr is None:
            return {"ok": False, "reason": "speech_recognition_unavailable"}
        try:
            if self.voice_adapter is not None:
                result = self.voice_adapter.recognize_microphone(timeout=timeout, phrase_time_limit=phrase_time_limit)
                if result.ok and result.text:
                    return self.handle_text(result.text, source=f"microphone:{result.backend}")
                self.last_error = result.reason or "recognition_failed"
                self._persist()
                return {"ok": False, "reason": self.last_error, "backend": result.backend}

            recognizer = sr.Recognizer()
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            heard = recognizer.recognize_google(audio)
            return self.handle_text(heard, source="microphone:google")
        except Exception as exc:
            self.last_error = str(exc)
            self._persist()
            return {"ok": False, "reason": self.last_error}

    def run_polling(self, interval: float = 1.0) -> None:
        self.running = True
        self._persist()
        safe_print("VOICE LOOP: inbox mode active")
        safe_print(f"VOICE LOOP: inbox={self.voice_bridge.inbox_path}")
        self._speak("Voice conversation loop online.")
        while self.running:
            try:
                result = self.process_inbox()
                if result.get("processed"):
                    safe_print(f"VOICE LOOP: processed {result.get('processed', 0)} queued voice command(s)")
            except Exception as exc:
                self.last_error = str(exc)
                safe_print(f"VOICE LOOP: error -> {self.last_error}")
                self._persist()
            else:
                self._persist()
            time.sleep(interval)

    def stop(self) -> None:
        self.running = False
        self._persist()

    def status(self) -> Dict[str, Any]:
        two_way_session = None
        if self.two_way is not None:
            try:
                two_way_session = self.two_way.session_summary(self.peer_id).get("session")
            except Exception:
                two_way_session = None
        neural_ready = False
        try:
            from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

            eng = get_neural_audio_engine()
            neural_ready = bool(eng.kokoro_ready() or eng.piper_ready())
        except Exception:
            neural_ready = False
        return {
            "running": self.running,
            "speech_recognition_available": HAS_SPEECH_RECOGNITION,
            "pocketsphinx_available": HAS_POCKETSPHINX,
            "espeak_ng_available": HAS_ESPEAK_NG,
            "neural_audio_available": neural_ready,
            "local_tts_enabled": self.local_tts_enabled,
            "last_tts_backend": self.last_tts_backend,
            "last_tts_voice": self.last_tts_voice,
            "sovereign_7b_enabled": os.getenv("AUREON_VOICE_USE_7B", "1").strip().lower() not in {"0", "false", "no", "off"},
            "voice_output_available": self.voice_engine is not None or self.local_tts_enabled or neural_ready or self.espeak_fallback_enabled,
            "two_way_enabled": self.two_way is not None,
            "two_way_session": two_way_session,
            "last_audio_path": self.last_audio_path,
            "last_error": self.last_error,
            "last_heard": self.last_heard,
            "last_reply": self.last_reply,
            "recent_exchanges": self.recent_exchanges[-10:],
            "voice_adapter": self.voice_adapter.status() if self.voice_adapter is not None else {},
            "agent_core_available": self._agent is not None,
            "voice_bridge": self.voice_bridge.status(),
            "memory": self.memory.status(),
        }

    def _build_reply(self, text: str, result: Dict[str, Any]) -> str:
        route = str(result.get("route") or "")
        if route == "approve_desktop":
            inner = result.get("result") or {}
            if result.get("ok"):
                return "I approved the next desktop action."
            return f"I could not approve a desktop action: {inner.get('reason', 'nothing pending')}."
        if route == "approve_code":
            inner = result.get("result") or {}
            if result.get("ok"):
                return "I approved the next code proposal."
            return f"I could not approve a code proposal: {inner.get('reason', 'nothing pending')}."
        if route == "reject_code":
            inner = result.get("result") or {}
            if result.get("ok"):
                return "I rejected the next code proposal."
            return f"I could not reject a code proposal: {inner.get('reason', 'nothing pending')}."
        if route == "clear_desktop_pending":
            return "I cleared pending desktop actions."
        if route == "arm_desktop_dry":
            return "Desktop control is armed in dry-run mode."
        if route == "arm_desktop_live":
            return "Desktop control is armed in live mode."
        if route == "disarm_desktop":
            return "Desktop control is disarmed."
        if route == "clear_code_pending":
            return "I cleared pending code proposals."
        if route == "repo_search":
            hits = result.get("hits") or []
            return f"I searched the repo for {text}. I found {len(hits)} top matches and queued the search result."
        if route == "repo_inspect":
            file_info = result.get("file") or {}
            path = file_info.get("path") or "that file"
            return f"I inspected {path} and queued it for review."
        if route == "dynamic_external_skill":
            return str(result.get("message") or "I prepared that external request.")
        if route == "dynamic_wiki_grounding":
            if result.get("ok"):
                wiki = result.get("wiki_context") or {}
                return f"I used Wikipedia to ground your request around {wiki.get('title', 'that topic')} and prepared the next action."
            return "I tried to ground that request with Wikipedia, but I still need a clearer instruction."
        if route == "meta_reflection":
            return str(result.get("message") or "I reflected on your request.")
        if route == "meta_help":
            return str(result.get("message") or "I can help with repo, code, and desktop commands.")
        if route == "meta_clarify":
            return str(result.get("reason") or "I need more detail to understand that command.")
        if route == "code_proposal":
            return "I turned that into a code proposal and queued it for review."
        if route in {"desktop_type_proposal", "desktop_key_proposal"}:
            proposal = result.get("proposal") or {}
            if proposal.get("status") == "executed":
                return "I executed that desktop action."
            return "I converted that into a desktop action proposal. It still needs approval."
        if route in {"desktop_move_proposal", "desktop_click_proposal"}:
            proposal = result.get("proposal") or {}
            if proposal.get("status") == "executed":
                return "I executed that desktop action."
            return "I queued that desktop action. It still needs approval."
        if route == "desktop_emergency_stop":
            return "Emergency stop is now active."
        if route == "agent_core":
            steps = result.get("steps", 0)
            return f"I handled that through my agent core in {steps} step(s)."
        if route == "generic_task":
            return "I queued that as a task."
        if not result.get("ok", False):
            return f"I could not process that command: {result.get('reason', 'unknown error')}."
        return "Command processed."

    def _handle_agent_command(self, text: str, source: str) -> Dict[str, Any]:
        lower = text.strip().lower()
        desktop_ctl = self.voice_bridge.desktop_control
        code_ctl = self.voice_bridge.code_control

        if lower in {"approve next desktop action", "approve desktop action"}:
            result = desktop_ctl.approve_next(confirm_token=desktop_ctl.confirmation_token)
            return {"ok": bool(result.ok), "route": "approve_desktop", "result": result.__dict__}
        if lower in {"arm desktop dry run", "arm desktop dry", "enable desktop dry run"}:
            desktop_ctl.arm_dry_run()
            return {"ok": True, "route": "arm_desktop_dry"}
        if lower in {"arm desktop live", "enable live desktop", "enable desktop live mode"}:
            desktop_ctl.arm_live()
            return {"ok": True, "route": "arm_desktop_live"}
        if lower in {"disarm desktop", "disable desktop control"}:
            desktop_ctl.disarm()
            return {"ok": True, "route": "disarm_desktop"}
        if lower in {"clear desktop actions", "clear pending desktop actions"}:
            desktop_ctl.clear_pending()
            return {"ok": True, "route": "clear_desktop_pending"}
        if lower in {"approve next code proposal", "approve code proposal"}:
            result = code_ctl.approve_next(reviewer=f"voice:{source}")
            return {"ok": bool(result.get("ok")), "route": "approve_code", "result": result}
        if lower in {"reject next code proposal", "reject code proposal"}:
            result = code_ctl.reject_next(reviewer=f"voice:{source}", reason="voice_rejected")
            return {"ok": bool(result.get("ok")), "route": "reject_code", "result": result}
        if lower in {"clear code proposals", "clear pending code proposals"}:
            code_ctl.clear_pending()
            return {"ok": True, "route": "clear_code_pending"}
        bridge_result = self.voice_bridge.submit_command(text=text, source=source)

        # Fallback to AureonAgentCore when the voice bridge couldn't match
        # a specific intent (indicated by generic/fallback routes)
        if self._agent and not bridge_result.get("ok", False):
            try:
                plan = self._agent.plan_task(text)
                if plan:
                    agent_results = []
                    for step in plan:
                        step_result = self._agent.execute(
                            intent=step["intent"],
                            params=step.get("params", {}),
                        )
                        agent_results.append(step_result)
                    return {
                        "ok": True,
                        "route": "agent_core",
                        "agent_results": agent_results,
                        "steps": len(plan),
                    }
            except Exception as exc:
                logger.debug("Agent core fallback failed: %s", exc)

        return bridge_result

    def _log_voice_activity(
        self,
        *,
        heard: str,
        reply: str,
        spoken: str,
        source: str,
        route: str,
        tools: list[str],
        mutations: list[Dict[str, Any]],
    ) -> None:
        rec = {
            "ts": round(time.time(), 3),
            "source": source,
            "route": route,
            "heard": heard,
            "reply": reply,
            "spoken": spoken,
            "tts_backend": self.last_tts_backend,
            "tts_voice": self.last_tts_voice,
            "wav_path": self.last_audio_path,
            "tools_executed": list(tools or []),
            "mutations_count": len(mutations or []),
        }
        try:
            _VOICE_ACTIVITY_FEED_PATH.parent.mkdir(parents=True, exist_ok=True)
            with _VOICE_ACTIVITY_FEED_PATH.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        except Exception:
            pass
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="aureon_conversation_loop",
                    topic="voice.turn.completed",
                    payload=rec,
                )
            )
        except Exception:
            pass

    def _speak(self, text: str, dialect: Optional[str] = None, voice: Optional[str] = None) -> None:
        spoken = _clean_for_spoken_voice(text, max_chars=480)
        if not spoken or not self.speak_enabled:
            return
        # 1. Primary: 100% open-source offline Neural Audio (Kokoro-82M 24kHz / Piper VITS 22.05kHz)
        try:
            from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

            eng = get_neural_audio_engine()
            if eng.kokoro_ready() or eng.piper_ready():
                out_dir = self.audio_output_dir or _DEFAULT_AUDIO_DIR
                out_dir.mkdir(parents=True, exist_ok=True)
                v_id = voice or "street_poet"
                d_id = dialect or "standard_plain"
                res = eng.synthesize(
                    spoken,
                    voice=v_id,
                    dialect=d_id,
                    engine="auto",
                    out_dir=out_dir,
                    filename_stem=f"voice_{int(time.time() * 1000)}_{v_id}",
                )
                if res.get("synthesized") and res.get("wav_path"):
                    self.last_audio_path = str(res["wav_path"])
                    self.last_tts_backend = str(res.get("engine") or "kokoro-82m")
                    self.last_tts_voice = str(res.get("voice_id") or v_id)
                    play_res = eng.play_wav(self.last_audio_path, block=True)
                    if not play_res.get("ok"):
                        self.last_error = str(play_res.get("error") or "")
                    return
        except Exception as exc:
            self.last_error = str(exc)

        # 2. Secondary: QueenVoiceEngine (only when gTTS+pygame explicitly available)
        if self.voice_engine is not None:
            try:
                self.voice_engine.speak(spoken, priority=2, category="status")
                self.last_tts_backend = "queen_gtts_pygame"
                return
            except Exception as exc:
                self.last_error = str(exc)

        # 3. Emergency fallback: offline pyttsx3 SAPI
        if self.local_tts_enabled and HAS_PYTTSX3 and pyttsx3 is not None:
            try:
                with self._local_tts_lock:
                    if self._local_tts_engine is None:
                        eng_sapi = pyttsx3.init()
                        eng_sapi.setProperty("rate", 175)
                        self._local_tts_engine = eng_sapi
                    self._local_tts_engine.say(spoken)
                    self._local_tts_engine.runAndWait()
                self.last_tts_backend = "pyttsx3_sapi"
                return
            except Exception as exc:
                self.last_error = str(exc)

        # 4. Offline WAV-only fallback (espeak-ng)
        if synthesize_reply_wav is not None:
            try:
                audio = synthesize_reply_wav(
                    spoken,
                    voice=voice or "street_poet",
                    dialect=dialect or "standard_plain",
                    tts_engine="auto",
                    out_dir=self.audio_output_dir,
                )
                if audio.get("synthesized") and audio.get("wav_path"):
                    self.last_audio_path = str(audio["wav_path"])
                    self.last_tts_backend = str(audio.get("engine") or "wav_fallback")
            except Exception as exc:
                self.last_error = str(exc)

    def _persist(self) -> None:
        self.state_path.write_text(json.dumps(self.status(), indent=2), encoding="utf-8")


def build_default_conversation_loop(speak_enabled: bool = True) -> ConversationLoop:
    return ConversationLoop(speak_enabled=speak_enabled)


def main() -> int:
    parser = argparse.ArgumentParser(description="Safe local voice conversation loop")
    parser.add_argument("--say", type=str, default="", help="Process a single text command or conversational turn")
    parser.add_argument("--repl", action="store_true", help="Run interactive multi-turn two-way REPL")
    parser.add_argument("--peer", type=str, default="local_operator", help="Conversation peer/session ID")
    parser.add_argument("--poll", action="store_true", help="Poll the simulated inbox continuously")
    parser.add_argument("--agent", action="store_true", help="Run continuous safe agent mode")
    parser.add_argument("--mic-agent", action="store_true", help="Run continuous agent mode using microphone when available")
    parser.add_argument("--listen-once", action="store_true", help="Capture a single microphone utterance")
    parser.add_argument("--no-speak", action="store_true", help="Disable spoken replies")
    args = parser.parse_args()

    loop = ConversationLoop(speak_enabled=not args.no_speak, peer_id=args.peer)

    if args.repl and loop.two_way is not None:
        return loop.two_way.run_repl(peer_id=args.peer)
    if args.say:
        safe_print("VOICE LOOP: one-shot text mode")
        print(json.dumps(loop.handle_text(args.say, source="cli", peer_id=args.peer), indent=2))
        return 0
    if args.listen_once:
        safe_print("VOICE LOOP: microphone single-shot mode")
        print(json.dumps(loop.listen_once(), indent=2))
        return 0
    if args.poll:
        safe_print("VOICE LOOP: starting continuous inbox polling")
        try:
            loop.run_polling(interval=1.0)
        except KeyboardInterrupt:
            loop.stop()
        return 0
    if args.agent or args.mic_agent:
        safe_print("VOICE LOOP: starting continuous agent mode")
        try:
            loop.run_agent_mode(interval=1.0, microphone=args.mic_agent)
        except KeyboardInterrupt:
            loop.stop()
        return 0

    safe_print("VOICE LOOP: status mode")
    print(json.dumps(loop.status(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
