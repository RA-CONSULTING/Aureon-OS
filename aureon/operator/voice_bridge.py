"""
🕶️ Voice / glasses bridge — the "brain chip without circuits" seam.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

The vision: a two-way conversation with Aureon streamed to a pair of Ray-Ban
glasses — you talk, Aureon answers, no PC load, the data centre a black box.

This module is the SKETCH of that path, not the finished thing. It wires a
transcribed utterance → :class:`AureonOperator` → text-for-speech, and marks the
capture/playback edges with ``# TODO(glasses)`` so the hardware layer has clean
seams to land on. It leans on the existing unified voice agent
(``aureon/autonomous/aureon_unified_voice_agent.py``) when present, and falls
back to returning plain text otherwise.

Nothing here reaches the network by itself — it only calls the operator, which
is offline-first.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict

from aureon.operator.aureon_operator import AureonOperator

logger = logging.getLogger("aureon.operator.voice_bridge")


@dataclass
class VoiceTurn:
    """One round-trip of the two-way conversation."""

    heard: str = ""
    spoke: str = ""
    trace_id: str = ""
    verdict: str = "APPROVED"
    blocked: bool = False
    detail: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "heard": self.heard,
            "spoke": self.spoke,
            "trace_id": self.trace_id,
            "verdict": self.verdict,
            "blocked": self.blocked,
            "detail": self.detail,
        }


class VoiceGlassesBridge:
    """Routes a spoken utterance through the operator or two-way engine and returns speakable text."""

    def __init__(
        self,
        operator: AureonOperator | None = None,
        session_id: str | None = None,
        two_way_system: Any = None,
    ):
        self.operator = operator or AureonOperator()
        self.session_id = session_id
        self.two_way_system = two_way_system
        self._voice_agent = None
        self._voice_agent_tried = False

    # -- capture edge -----------------------------------------------------------

    def listen(self) -> str:
        """
        Return the next transcribed utterance from the glasses mic.

        # TODO(glasses): wire Ray-Ban mic capture + streaming STT here. For now
        # this raises so callers use ``say()`` or ``converse()`` with an already-transcribed string.
        """
        raise NotImplementedError(
            "glasses mic capture not wired yet — call say(transcribed_text) instead"
        )

    # -- the round-trip ---------------------------------------------------------

    def say(self, utterance: str) -> VoiceTurn:
        """Take a transcribed utterance, route it through the operator, return the reply."""
        resp = self.operator.respond(utterance, session_id=self.session_id)
        turn = VoiceTurn(
            heard=utterance,
            spoke=resp.text,
            trace_id=resp.trace_id,
            verdict=resp.conscience_verdict,
            blocked=resp.blocked,
            detail={
                "providers": [a.provider for a in resp.answers if a.ok],
                "agreement": resp.consensus.agreement if resp.consensus else 0.0,
                "sources": [s.get("path", "") for s in (resp.grounding.sources if resp.grounding else [])],
            },
        )
        self._speak(turn.spoke)
        return turn

    def converse(
        self,
        utterance: str,
        *,
        voice: str | None = None,
        dialect: str | None = None,
        world_state: Any = None,
        synthesize_audio: bool = False,
    ) -> VoiceTurn:
        """Offline-first stateful two-way conversation turn for glasses/earpiece callers."""
        if self.two_way_system is None:
            from aureon.intelligence.aureon_two_way_conversation import (
                AureonTwoWayConversationSystem,
            )

            self.two_way_system = AureonTwoWayConversationSystem(session_state_path=None)
        res = self.two_way_system.converse(
            utterance,
            peer_id=self.session_id or "glasses_peer",
            source="glasses_bridge",
            voice=voice,
            dialect=dialect,
            world_state=world_state,
            synthesize_audio=synthesize_audio,
        )
        turn = VoiceTurn(
            heard=utterance,
            spoke=res.reply,
            trace_id=res.turn_id,
            verdict="APPROVED",
            blocked=False,
            detail={
                "route": res.route,
                "voice": res.voice,
                "dialect": res.dialect,
                "awaiting_clarification": res.awaiting_clarification,
                "follow_up_question": res.follow_up_question,
                "coreference_resolutions": res.coreference_resolutions,
                "cross_turn_contradictions": res.cross_turn_contradictions,
                "sources": res.knowing_sources,
                "audio": res.audio,
            },
        )
        if not synthesize_audio:
            self._speak(turn.spoke)
        return turn

    # -- playback edge ----------------------------------------------------------

    def _speak(self, text: str) -> None:
        """
        Emit ``text`` as speech to the glasses earpiece.

        Uses the unified voice agent's TTS if available; otherwise a no-op.
        # TODO(glasses): route audio to the Ray-Ban speaker / bone-conduction path.
        """
        agent = self._get_voice_agent()
        if agent is None:
            logger.debug("no voice agent; would speak: %s", text[:80])
            return
        for method in ("speak_text", "speak", "say", "tts"):
            fn = getattr(agent, method, None)
            if callable(fn):
                try:
                    fn(text)
                    return
                except Exception as exc:  # noqa: BLE001
                    logger.debug("voice agent %s failed: %s", method, exc)
        logger.debug("voice agent present but no speak method; text: %s", text[:80])

    def _get_voice_agent(self):
        if self._voice_agent_tried:
            return self._voice_agent
        self._voice_agent_tried = True
        try:
            from aureon.autonomous import aureon_unified_voice_agent as uva

            for factory in ("get_voice_agent", "UnifiedVoiceAgent", "AureonUnifiedVoiceAgent", "VoiceAgent"):
                obj = getattr(uva, factory, None)
                if obj is not None:
                    if factory == "UnifiedVoiceAgent" and callable(obj):
                        self._voice_agent = obj(speak_enabled=False)
                    else:
                        self._voice_agent = obj() if callable(obj) else obj
                    break
        except Exception as exc:  # noqa: BLE001
            logger.debug("unified voice agent unavailable: %s", exc)
            self._voice_agent = None
        return self._voice_agent


__all__ = ["VoiceGlassesBridge", "VoiceTurn"]
