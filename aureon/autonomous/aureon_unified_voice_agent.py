#!/usr/bin/env python3
"""
Unified Aureon voice agent.

This wraps microphone listening, intent cognition, dynamic fallback,
memory, and desktop execution into one runtime surface.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_THIS_DIR, "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from aureon.autonomous.aureon_conversation_loop import ConversationLoop, build_default_conversation_loop


DEFAULT_STATE_PATH = Path("state/unified_voice_agent_state.json")


class UnifiedVoiceAgent:
    def __init__(
        self,
        speak_enabled: bool = True,
        state_path: Path | None = None,
        peer_id: str = "local_operator",
        two_way_system: Any = None,
    ) -> None:
        self.peer_id = peer_id
        self.loop: ConversationLoop = ConversationLoop(
            speak_enabled=speak_enabled,
            peer_id=peer_id,
            two_way_system=two_way_system,
        )
        self.state_path = Path(state_path or DEFAULT_STATE_PATH)
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self._persist()

    def start_microphone(self) -> None:
        self.loop.run_agent_mode(interval=1.0, microphone=True)

    def start_inbox(self) -> None:
        self.loop.run_agent_mode(interval=1.0, microphone=False)

    def handle_text(self, text: str, source: str = "cli", peer_id: Optional[str] = None) -> Dict[str, Any]:
        result = self.loop.handle_text(text, source=source, peer_id=peer_id or self.peer_id)
        self._persist()
        return result

    def converse(
        self,
        text: str,
        *,
        peer_id: Optional[str] = None,
        source: str = "voice_agent",
        voice: Optional[str] = None,
        dialect: Optional[str] = None,
        world_state: Any = None,
        synthesize_audio: bool = False,
    ) -> Dict[str, Any]:
        """Run a stateful bidirectional turn through the unified Two-Way Conversation System."""
        pid = peer_id or self.peer_id
        if self.loop.two_way is None:
            return self.handle_text(text, source=source, peer_id=pid)
        turn = self.loop.two_way.converse(
            text,
            peer_id=pid,
            source=source,
            voice=voice,
            dialect=dialect,
            world_state=world_state,
            synthesize_audio=synthesize_audio,
        )
        payload = turn.to_dict()
        self.loop.last_heard = text
        self.loop.last_reply = turn.reply
        self.loop.recent_exchanges.append({
            "heard": text,
            "reply": turn.reply,
            "source": source,
            "result": {"ok": True, "route": f"two_way:{turn.route}", "turn": payload},
        })
        self.loop.recent_exchanges = self.loop.recent_exchanges[-self.loop.max_recent:]
        if synthesize_audio and turn.audio.get("wav_path"):
            self.loop.last_audio_path = str(turn.audio["wav_path"])
        elif self.loop.speak_enabled:
            self.loop._speak(turn.reply, dialect=turn.dialect)
        self._persist()
        return {"ok": True, "reply": turn.reply, "route": turn.route, "turn": payload}

    def start_repl(
        self,
        peer_id: Optional[str] = None,
        voice: Optional[str] = None,
        dialect: Optional[str] = None,
        synthesize_audio: bool = False,
    ) -> int:
        if self.loop.two_way is None:
            raise RuntimeError("Two-way conversation engine is unavailable")
        return self.loop.two_way.run_repl(
            peer_id=peer_id or self.peer_id,
            voice=voice,
            dialect=dialect,
            synthesize_audio=synthesize_audio,
        )

    def speak_text(self, text: str, dialect: Optional[str] = None) -> Dict[str, Any]:
        self.loop._speak(text, dialect=dialect)
        self.loop.last_reply = text
        self._persist()
        return {"ok": True, "spoken": text, "audio_path": self.loop.last_audio_path}

    def status(self) -> Dict[str, Any]:
        desktop = self.loop.voice_bridge.desktop_control.status()
        voice = self.loop.voice_bridge.status()
        loop_status = self.loop.status()
        payload = {
            "agent": "AureonUnifiedVoiceAgent",
            "running": self.loop.running,
            "voice_output_available": loop_status.get("voice_output_available", False),
            "espeak_ng_available": loop_status.get("espeak_ng_available", False),
            "two_way_enabled": loop_status.get("two_way_enabled", False),
            "two_way_session": loop_status.get("two_way_session"),
            "last_audio_path": loop_status.get("last_audio_path", ""),
            "speech": self.loop.voice_adapter.status() if self.loop.voice_adapter is not None else {},
            "desktop": {
                "armed": desktop.get("armed", False),
                "dry_run": desktop.get("dry_run", True),
                "emergency_stopped": desktop.get("emergency_stopped", False),
                "last_result": desktop.get("last_result", {}),
            },
            "cognition": voice.get("cognition", {}),
            "memory": self.loop.memory.status(),
            "last_heard": self.loop.last_heard,
            "last_reply": self.loop.last_reply,
            "last_error": self.loop.last_error,
        }
        return payload

    def _persist(self) -> None:
        self.state_path.write_text(json.dumps(self.status(), indent=2), encoding="utf-8")


_DEFAULT_VOICE_AGENT: Optional[UnifiedVoiceAgent] = None


def get_voice_agent(speak_enabled: bool = False) -> UnifiedVoiceAgent:
    """Return a shared UnifiedVoiceAgent instance (offline-safe factory)."""
    global _DEFAULT_VOICE_AGENT
    if _DEFAULT_VOICE_AGENT is None:
        _DEFAULT_VOICE_AGENT = UnifiedVoiceAgent(speak_enabled=speak_enabled)
    return _DEFAULT_VOICE_AGENT


def main() -> int:
    parser = argparse.ArgumentParser(description="Unified Aureon voice agent")
    parser.add_argument("--mic", action="store_true", help="Run continuous microphone mode")
    parser.add_argument("--inbox", action="store_true", help="Run continuous inbox mode")
    parser.add_argument("--repl", action="store_true", help="Run interactive two-way REPL")
    parser.add_argument("--demo", action="store_true", help="Run multi-turn two-way conversation demo")
    parser.add_argument("--say", type=str, default="", help="Process a single command or turn")
    parser.add_argument("--speak-text", type=str, default="", help="Speak a literal phrase")
    parser.add_argument("--peer", type=str, default="local_operator", help="Conversation peer/session ID")
    parser.add_argument("--voice", type=str, default="", help="Voice register override")
    parser.add_argument("--dialect", type=str, default="", help="Dialect variety override")
    parser.add_argument("--status", action="store_true", help="Print unified status")
    parser.add_argument("--no-speak", action="store_true", help="Disable spoken replies")
    parser.add_argument("--live-desktop", action="store_true", help="Arm SafeDesktopControl live with voice auto-approval (FAILSAFE=True)")
    parser.add_argument("--speech-backend", type=str, default="", help="Speech backend: auto, faster_whisper, google, google_first, sphinx")
    parser.add_argument("--mic-device-index", type=int, default=-1, help="Override microphone device index")
    args = parser.parse_args()

    if args.speech_backend:
        os.environ["AUREON_SPEECH_BACKEND"] = args.speech_backend
    if args.mic_device_index >= 0:
        os.environ["AUREON_MIC_DEVICE_INDEX"] = str(args.mic_device_index)
    if args.live_desktop:
        os.environ["AUREON_AUTO_APPROVE_LIVE_VOICE"] = "1"

    agent = UnifiedVoiceAgent(speak_enabled=not args.no_speak, peer_id=args.peer)
    if args.live_desktop:
        agent.loop.voice_bridge.desktop_control.arm_live()

    if args.demo and agent.loop.two_way is not None:
        print(json.dumps(agent.loop.two_way.run_demo(synthesize_audio=True), indent=2))
        return 0
    if args.speak_text:
        print(json.dumps(agent.speak_text(args.speak_text, dialect=args.dialect or None), indent=2))
        return 0
    if args.say:
        if args.voice or args.dialect:
            print(json.dumps(agent.converse(args.say, peer_id=args.peer, voice=args.voice or None, dialect=args.dialect or None), indent=2))
        else:
            print(json.dumps(agent.handle_text(args.say, peer_id=args.peer), indent=2))
        return 0
    if args.repl:
        return agent.start_repl(peer_id=args.peer, voice=args.voice or None, dialect=args.dialect or None)
    if args.status or (not args.mic and not args.inbox):
        print(json.dumps(agent.status(), indent=2))
        return 0
    try:
        if args.mic:
            agent.start_microphone()
        else:
            agent.start_inbox()
    except KeyboardInterrupt:
        agent.loop.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
