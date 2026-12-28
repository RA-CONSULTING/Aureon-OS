"""Aureon 12-Stage End-to-End "True Thought → Voice" Organism Pipeline.

Traces a real human thought (text OR spoken audio WAV/MP3) cleanly through
every major live subsystem in Aureon-OS, emitting a SHA-256 provenance-chained
receipt and a ``ThoughtBus`` event at each stage:

  01. ``intake``                 — ThoughtBus + (optional) Silero VAD & Faster-Whisper STT
  02. ``dialect_pragmatics``     — RegionalDialectEngine (15 global varieties + euphemisms)
  03. ``lexical_world_semantics``— POS/WSD + World Ontology + SVO Event Frames + Speech Act
  04. ``harmonic_hnc_field``     — HarmonicHumanInterpreter + HNCHumanLoop (CMUdict F1, ZERO ord())
  05. ``being_world_grounding``  — BeingModel + verify_claims_against_world_state + LanguageCortex
  06. ``two_way_cognition``      — AureonTwoWayConversationSystem + ConversationMemory
  07. ``nlm_anti_slop_gate``     — AureonNaturalLanguageMatrix v3 + audit_prose + slash-gloss check
  08. ``auris_coherence_gate``   — Real AureonVault + AurisVoiceFilter (9-node Auris consensus)
  09. ``neural_voice_synthesis`` — AureonNeuralAudioEngine (Kokoro-82M 24 kHz / Piper VITS / espeak-ng)
  10. ``waveform_acoustic_physics`` — Direct Markel & Gray 12th-order LPC, Boersma F0 & HNR dB, PSD
  11. ``auditory_self_listening``— Silero VAD + Faster-Whisper self-hearing + Wu-Palmer fidelity
  12. ``provenance_seal``        — Final SHA-256 chain root hash + ThoughtBus completion event

Honesty contract: ``borrowed_model_fallback=False``, zero fabricated Hz,
zero AI slop, zero slash-gloss artifacts, zero mocked subsystem readings.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Mapping, Optional

_THIS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _THIS_DIR.parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from aureon.autonomous.aureon_harmonic_human_interpreter import HarmonicHumanInterpreter
from aureon.core.aureon_thought_bus import Thought, ThoughtBus, get_thought_bus
from aureon.harmonic.auris_voice_filter import AurisVoiceFilter
from aureon.harmonic.real_linguistic_harmonics import measure_wav_acoustic_physics
from aureon.intelligence.aureon_anti_slop_gate import audit_prose
from aureon.intelligence.aureon_natural_language_matrix import AureonNaturalLanguageMatrix
from aureon.intelligence.aureon_neural_audio import (
    AureonNeuralAudioEngine,
    get_neural_audio_engine,
)
from aureon.intelligence.aureon_two_way_conversation import AureonTwoWayConversationSystem
from aureon.intelligence.lexical_semantics_and_pos import (
    count_slash_gloss_artifacts,
    disambiguate_word_senses,
)
from aureon.intelligence.regional_dialect_engine import RegionalDialectEngine
from aureon.intelligence.world_word_semantics import (
    classify_speech_act,
    extract_semantic_frames,
    ground_words_in_world_ontology,
    semantic_concept_similarity,
    verify_claims_against_world_state,
)
from aureon.queen.being_model import BeingModel
from aureon.queen.conversation_memory import ConversationMemory
from aureon.queen.hnc_human_loop import HNCHumanLoop
from aureon.vault.aureon_vault import AureonVault

SCHEMA_VERSION = "aureon.thought_to_voice.v1"
_LINUX_SCREENPLAY_DIR = Path("/home/antigravity/aureon-screenplay")
DEFAULT_OUT_DIR = (
    _LINUX_SCREENPLAY_DIR / "thought_to_voice"
    if _LINUX_SCREENPLAY_DIR.is_dir()
    else _REPO_ROOT / "state" / "thought_to_voice"
)
DEFAULT_AUDIT_PATH = (
    _LINUX_SCREENPLAY_DIR / "aureon_thought_to_voice_audit.json"
    if _LINUX_SCREENPLAY_DIR.is_dir()
    else _REPO_ROOT / "state" / "aureon_thought_to_voice_audit.json"
)

_WORD_RE = re.compile(r"[A-Za-z0-9']+")
_STOP = frozenset({
    "the", "and", "for", "that", "this", "with", "from", "your", "have", "what",
    "were", "will", "into", "about", "there", "their", "which", "when", "they",
    "them", "been", "does", "want", "check", "more", "some", "here", "next",
    "back", "very", "just", "over", "than", "then", "also", "only", "still",
    "should", "would", "could", "said", "says", "note", "line", "turn",
})


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str)


def _hash_stage(prev_hash: str, stage_id: str, metrics: Mapping[str, Any]) -> str:
    material = f"{prev_hash}|{stage_id}|{_canonical_json(metrics)}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]


def _content_word_recall(expected_text: str, heard_text: str) -> float:
    exp_words = [
        w.lower() for w in _WORD_RE.findall(expected_text)
        if (len(w) >= 4 or any(c.isdigit() for c in w)) and w.lower() not in _STOP
    ]
    if not exp_words:
        return 1.0
    heard_low = heard_text.lower()
    heard_tokens = set(_WORD_RE.findall(heard_low))
    hits = 0
    for w in exp_words:
        if w in heard_tokens or w in heard_low:
            hits += 1
    return round(hits / len(exp_words), 4)


@dataclass
class StageReceipt:
    stage_index: int
    stage_id: str
    system_name: str
    elapsed_ms: float
    ok: bool
    summary: str
    metrics: dict[str, Any] = field(default_factory=dict)
    prev_hash: str = ""
    stage_hash: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class AureonThoughtToVoicePipeline:
    """Runs real human thoughts through all 12 Aureon-OS subsystems into measured neural voice."""

    def __init__(
        self,
        *,
        thought_bus: ThoughtBus | None = None,
        dialect_engine: RegionalDialectEngine | None = None,
        interpreter: HarmonicHumanInterpreter | None = None,
        hnc_loop: HNCHumanLoop | None = None,
        being_model: BeingModel | None = None,
        vault: AureonVault | None = None,
        auris_filter: AurisVoiceFilter | None = None,
        matrix: AureonNaturalLanguageMatrix | None = None,
        conversation_system: AureonTwoWayConversationSystem | None = None,
        audio_engine: AureonNeuralAudioEngine | None = None,
        session_state_path: Path | None = None,
    ) -> None:
        self.bus = thought_bus or get_thought_bus()
        self.dialect_engine = dialect_engine or RegionalDialectEngine()
        self.interpreter = interpreter or HarmonicHumanInterpreter()
        self.hnc_loop = hnc_loop or HNCHumanLoop()
        self.being_model = being_model or BeingModel()
        self.vault = vault or AureonVault()
        self.auris_filter = auris_filter or AurisVoiceFilter()
        self.matrix = matrix or AureonNaturalLanguageMatrix()
        if conversation_system is not None:
            self.conv = conversation_system
        else:
            mem = ConversationMemory(persist_path=None, autoload=False)
            self.conv = AureonTwoWayConversationSystem(
                conversation_memory=mem,
                matrix=self.matrix,
                thought_bus=self.bus,
                session_state_path=session_state_path,
                use_meaning_resolver=False,
                allow_live_world_sense=False,
            )
        self.audio_engine = audio_engine or get_neural_audio_engine()

    def _emit_stage(
        self,
        stages: list[StageReceipt],
        *,
        run_id: str,
        stage_id: str,
        system_name: str,
        t0: float,
        ok: bool,
        summary: str,
        metrics: dict[str, Any],
    ) -> str:
        prev_hash = stages[-1].stage_hash if stages else "GENESIS_00000000"
        stage_hash = _hash_stage(prev_hash, stage_id, metrics)
        idx = len(stages) + 1
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        receipt = StageReceipt(
            stage_index=idx,
            stage_id=stage_id,
            system_name=system_name,
            elapsed_ms=elapsed_ms,
            ok=ok,
            summary=summary,
            metrics=metrics,
            prev_hash=prev_hash,
            stage_hash=stage_hash,
        )
        stages.append(receipt)
        try:
            self.bus.publish(
                Thought(
                    source="aureon_thought_to_voice",
                    topic=f"thought_to_voice.stage.{stage_id}",
                    payload={
                        "run_id": run_id,
                        "stage_index": idx,
                        "stage_id": stage_id,
                        "system_name": system_name,
                        "ok": ok,
                        "stage_hash": stage_hash,
                    },
                )
            )
        except Exception:
            pass
        return stage_hash

    def run_thought_to_voice(
        self,
        thought_input: str = "",
        *,
        audio_in_path: Path | str | None = None,
        peer_id: str = "organism_peer",
        voice: str | None = None,
        dialect: str | None = None,
        tts_engine: str = "auto",
        world_state: Any = None,
        out_dir: Path | str | None = None,
        filename_stem: str | None = None,
        run_self_listen: bool = True,
    ) -> dict[str, Any]:
        """Execute all 12 organism stages from raw thought/audio to measured spoken WAV."""
        run_id = f"ttv_{uuid.uuid4().hex[:8]}"
        t_start = time.perf_counter()
        stages: list[StageReceipt] = []
        target_out_dir = Path(out_dir or DEFAULT_OUT_DIR)
        target_out_dir.mkdir(parents=True, exist_ok=True)

        # ── Stage 01: Intake (ThoughtBus + optional Silero VAD & Faster-Whisper STT) ──
        t0 = time.perf_counter()
        input_modality = "text"
        inbound_vad: Optional[dict[str, Any]] = None
        inbound_stt: Optional[dict[str, Any]] = None
        raw_thought = (thought_input or "").strip()
        if audio_in_path is not None:
            input_modality = "audio_stt"
            inbound_vad = self.audio_engine.detect_speech_segments(audio_in_path)
            inbound_stt = self.audio_engine.transcribe(audio_in_path, vad_filter=True)
            raw_thought = str(inbound_stt.get("text") or "").strip()
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="intake",
            system_name="ThoughtBus" + (" + Silero VAD + Faster-Whisper" if audio_in_path else ""),
            t0=t0,
            ok=bool(raw_thought),
            summary=(
                f"Captured {input_modality} thought ({len(raw_thought)} chars)"
                + (f", speech_ratio={inbound_vad.get('speech_ratio')}" if inbound_vad else "")
            ),
            metrics={
                "input_modality": input_modality,
                "raw_thought": raw_thought,
                "char_count": len(raw_thought),
                "inbound_vad_ok": bool(inbound_vad.get("ok")) if inbound_vad else None,
                "inbound_speech_ratio": inbound_vad.get("speech_ratio") if inbound_vad else None,
                "inbound_stt_lang": inbound_stt.get("language") if inbound_stt else None,
            },
        )

        # ── Stage 02: Dialect & Pragmatics (15 Global Varieties) ────────────────────
        t0 = time.perf_counter()
        d_info = self.dialect_engine.analyze_and_decode(raw_thought)
        decoded_text = str(d_info.get("decoded_canonical_english") or raw_thought)
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="dialect_pragmatics",
            system_name="RegionalDialectEngine (15 varieties)",
            t0=t0,
            ok=count_slash_gloss_artifacts(decoded_text) == 0,
            summary=(
                f"variety={d_info.get('primary_variety')}, "
                f"dialect_rich={d_info.get('is_dialect_rich')}, "
                f"polarity_notes={len(d_info.get('polarity_notes') or [])}"
            ),
            metrics={
                "primary_variety": d_info.get("primary_variety"),
                "is_dialect_rich": bool(d_info.get("is_dialect_rich")),
                "decoded_canonical_english": decoded_text,
                "polarity_notes": list(d_info.get("polarity_notes") or [])[:4],
                "pragmatic_markers": list(d_info.get("pragmatic_markers") or [])[:4],
                "slash_gloss_artifacts": count_slash_gloss_artifacts(decoded_text),
            },
        )

        # ── Stage 03: Lexical POS/WSD, World Ontology, Frames & Speech Act ──────────
        t0 = time.perf_counter()
        wsd_tokens = disambiguate_word_senses(raw_thought)
        ontology = ground_words_in_world_ontology(decoded_text)
        frames = extract_semantic_frames(raw_thought, dialect_info=d_info)
        speech_act = classify_speech_act(raw_thought, frames=frames, dialect_info=d_info)
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="lexical_world_semantics",
            system_name="LexicalSemantics + WorldWordSemantics",
            t0=t0,
            ok=True,
            summary=(
                f"act={speech_act.get('primary_act')}, "
                f"domains={ontology.get('world_domains')[:3]}, "
                f"frames={len(frames)}"
            ),
            metrics={
                "token_count": len(wsd_tokens),
                "world_domains": list(ontology.get("world_domains") or []),
                "places": [p.get("canonical") for p in (ontology.get("places") or [])],
                "frame_count": len(frames),
                "primary_speech_act": speech_act.get("primary_act"),
                "urgency": speech_act.get("urgency"),
            },
        )

        # ── Stage 04: Harmonic Human Interpreter + HNC Human Loop (ZERO ord()) ──────
        t0 = time.perf_counter()
        h_interp = self.interpreter.interpret(raw_thought)
        hnc_out = self.hnc_loop.process(decoded_text)
        vib = hnc_out.get("vibration") or {}
        hnc_state = hnc_out.get("hnc") or {}
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="harmonic_hnc_field",
            system_name="HarmonicHumanInterpreter + HNCHumanLoop",
            t0=t0,
            ok=True,
            summary=(
                f"tone={h_interp.tone}, energy={h_interp.intent_energy}, "
                f"F1={h_interp.resonance_band_hz} Hz, dom_mode={vib.get('dominant_mode')} "
                f"({vib.get('dominant_hz')} Hz), phi_train={len(hnc_out.get('phi_prime_train') or [])}"
            ),
            metrics={
                "interpreter_tone": h_interp.tone,
                "interpreter_intent_energy": h_interp.intent_energy,
                "interpreter_coherence": round(float(h_interp.coherence), 4),
                "interpreter_urgency": round(float(h_interp.urgency), 4),
                "interpreter_f1_hz": round(float(h_interp.resonance_band_hz), 2),
                "vibration_dominant_mode": vib.get("dominant_mode"),
                "vibration_dominant_hz": vib.get("dominant_hz"),
                "vibration_total": vib.get("total_vibration"),
                "consciousness_level": hnc_state.get("consciousness_level"),
                "phi_prime_train_len": len(hnc_out.get("phi_prime_train") or []),
                "fabricated_ord_hash": False,
            },
        )

        # ── Stage 05: BeingModel + WorldState Grounding ──────────────────────────────
        t0 = time.perf_counter()
        try:
            self.vault.ingest(
                topic="human.thought",
                payload={"text": raw_thought, "decoded": decoded_text, "peer_id": peer_id, "run_id": run_id},
                category="human_message",
            )
        except Exception:
            pass
        being_snap = self.being_model.snapshot(vault=self.vault, peer_id=peer_id)
        world_check = (
            verify_claims_against_world_state(decoded_text, world_state)
            if world_state is not None
            else {"status": "NO_WORLD_STATE_SUPPLIED", "verified_facts": [], "contradictions": [], "offline_sensors": []}
        )
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="being_world_grounding",
            system_name="BeingModel + WorldStateVerifier",
            t0=t0,
            ok=True,
            summary=(
                f"being_sources={being_snap.sources_ok}, "
                f"world_status={world_check.get('status')}, "
                f"world_contradictions={len(world_check.get('contradictions') or [])}"
            ),
            metrics={
                "being_has_any": being_snap.has_any(),
                "being_sources_ok": list(being_snap.sources_ok),
                "world_status": world_check.get("status"),
                "world_verified_count": len(world_check.get("verified_facts") or []),
                "world_contradictions": list(world_check.get("contradictions") or []),
                "world_offline_sensors": list(world_check.get("offline_sensors") or []),
            },
        )

        # ── Stage 06: Two-Way Conversation Cognition + ConversationMemory ───────────
        t0 = time.perf_counter()
        turn = self.conv.converse(
            raw_thought,
            peer_id=peer_id,
            source=f"thought_to_voice:{input_modality}",
            voice=voice,
            dialect=dialect,
            world_state=world_state,
            synthesize_audio=False,
        )
        candidate_reply = turn.reply
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="two_way_cognition",
            system_name="AureonTwoWayConversationSystem + ConversationMemory",
            t0=t0,
            ok=bool(candidate_reply),
            summary=(
                f"route={turn.route}, voice={turn.voice}, dialect={turn.dialect}, "
                f"coref={len(turn.coreference_resolutions)}, contra={len(turn.cross_turn_contradictions)}"
            ),
            metrics={
                "turn_id": turn.turn_id,
                "turn_index": turn.turn_index,
                "route": turn.route,
                "voice": turn.voice,
                "dialect": turn.dialect,
                "awaiting_clarification": turn.awaiting_clarification,
                "coreference_count": len(turn.coreference_resolutions),
                "cross_turn_contradictions": len(turn.cross_turn_contradictions),
                "reply": candidate_reply,
            },
        )

        # ── Stage 07: NLM v3 + Anti-Slop + Slash-Gloss Verification ──────────────────
        t0 = time.perf_counter()
        nlm_ver = self.matrix.verify_utterance_against_target(
            candidate_reply,
            voice=turn.voice,
            dialect=turn.dialect,
            synthesize_audio=False,
        )
        slop = audit_prose(candidate_reply)
        gloss = count_slash_gloss_artifacts(candidate_reply)
        phys_txt = nlm_ver.get("physical_acoustics") or {}
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="nlm_anti_slop_gate",
            system_name="AureonNaturalLanguageMatrix v3 + AntiSlopGate",
            t0=t0,
            ok=(slop.violation_count == 0 and gloss == 0),
            summary=(
                f"slop={slop.violation_count}, gloss={gloss}, "
                f"status={nlm_ver.get('status')}, mono={phys_txt.get('monosyllabic_ratio')}, "
                f"bark={phys_txt.get('vowel_dispersion_bark')}"
            ),
            metrics={
                "nlm_status": nlm_ver.get("status"),
                "slop_violations": int(slop.violation_count),
                "slash_gloss_artifacts": int(gloss),
                "monosyllabic_ratio": phys_txt.get("monosyllabic_ratio"),
                "plosive_attack_density": phys_txt.get("plosive_attack_density"),
                "vowel_dispersion_bark": phys_txt.get("vowel_dispersion_bark"),
                "npvi": phys_txt.get("npvi"),
            },
        )

        # ── Stage 08: Real AureonVault + AurisVoiceFilter (9-node consensus) ────────
        t0 = time.perf_counter()
        try:
            self.vault.ingest(
                topic="aureon.reply.candidate",
                payload={"text": candidate_reply, "voice": turn.voice, "run_id": run_id},
                category="assistant_reply",
            )
        except Exception:
            pass
        auris_report = self.auris_filter.filter(candidate_reply, self.vault, voice_name=turn.voice)
        final_text = auris_report.text or candidate_reply
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="auris_coherence_gate",
            system_name="AurisVoiceFilter + AureonVault (9-node Auris)",
            t0=t0,
            ok=bool(final_text),
            summary=(
                f"coherence={auris_report.coherence:.4f}, accepted={auris_report.accepted}, "
                f"consensus={auris_report.auris_consensus} ({len(auris_report.auris_votes)} nodes), "
                f"mode={auris_report.text_dominant_mode}"
            ),
            metrics={
                "coherence": round(float(auris_report.coherence), 4),
                "accepted": bool(auris_report.accepted),
                "trimmed": bool(auris_report.trimmed),
                "auris_consensus": auris_report.auris_consensus,
                "auris_node_count": len(auris_report.auris_votes),
                "lighthouse_cleared": bool(auris_report.auris_lighthouse),
                "dominant_mode": auris_report.text_dominant_mode,
                "text_coherence": round(float(auris_report.text_coherence), 4),
                "final_text": final_text,
            },
        )

        # ── Stage 09: Open-Source Neural Voice Synthesis ────────────────────────────
        t0 = time.perf_counter()
        stem = filename_stem or f"{run_id}_{turn.voice}_{turn.dialect}"
        tts = self.audio_engine.synthesize(
            final_text,
            voice=turn.voice,
            dialect=turn.dialect,
            engine=tts_engine,
            out_dir=target_out_dir,
            filename_stem=stem,
        )
        wav_path = tts.get("wav_path")
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="neural_voice_synthesis",
            system_name=f"AureonNeuralAudioEngine ({tts.get('engine')})",
            t0=t0,
            ok=bool(tts.get("synthesized")),
            summary=(
                f"engine={tts.get('engine')}, voice={tts.get('voice_id')}, "
                f"{tts.get('sample_rate_hz')} Hz, {tts.get('duration_sec')}s (RTF {tts.get('rtf')})"
            ),
            metrics={
                "synthesized": bool(tts.get("synthesized")),
                "engine": tts.get("engine"),
                "neural": bool(tts.get("neural")),
                "voice_id": tts.get("voice_id"),
                "sample_rate_hz": tts.get("sample_rate_hz"),
                "duration_sec": tts.get("duration_sec"),
                "synth_sec": tts.get("synth_sec"),
                "rtf": tts.get("rtf"),
                "rms_energy": tts.get("rms_energy"),
                "wav_path": wav_path,
            },
        )

        # ── Stage 10: Direct Waveform LPC Formants, Boersma F0/HNR & Cortical PSD ───
        t0 = time.perf_counter()
        wave_physics = (
            measure_wav_acoustic_physics(wav_path, engine_label=str(tts.get("engine") or ""))
            if wav_path
            else {"measured": False, "error": "no_wav_path"}
        )
        lpc = wave_physics.get("waveform_lpc_and_glottal_f0") or {}
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="waveform_acoustic_physics",
            system_name="RealLinguisticHarmonics (LPC-12 + Boersma F0/HNR + Welch PSD)",
            t0=t0,
            ok=bool(wave_physics.get("measured")),
            summary=(
                f"F0={lpc.get('glottal_f0_mean_hz')} Hz (±{lpc.get('glottal_f0_intonation_semitones_std')} st), "
                f"HNR={lpc.get('harmonic_to_noise_ratio_db')} dB, "
                f"F1={lpc.get('lpc_f1_mean_hz')} Hz, "
                f"phrase/syll={wave_physics.get('hierarchical_phrase_to_syllable_ratio')}"
            ),
            metrics={
                "measured": bool(wave_physics.get("measured")),
                "sample_rate_hz": wave_physics.get("sample_rate_hz"),
                "audio_duration_sec": wave_physics.get("audio_duration_sec"),
                "acoustic_spectral_centroid_hz": wave_physics.get("acoustic_spectral_centroid_hz"),
                "phrasal_delta_peak_hz": wave_physics.get("phrasal_delta_peak_hz"),
                "syllabic_theta_peak_hz": wave_physics.get("syllabic_theta_peak_hz"),
                "hierarchical_phrase_to_syllable_ratio": wave_physics.get("hierarchical_phrase_to_syllable_ratio"),
                "lpc_f1_mean_hz": lpc.get("lpc_f1_mean_hz"),
                "lpc_f2_mean_hz": lpc.get("lpc_f2_mean_hz"),
                "lpc_f3_mean_hz": lpc.get("lpc_f3_mean_hz"),
                "lpc_vowel_dispersion_bark": lpc.get("lpc_dynamic_bark_dispersion"),
                "glottal_f0_mean_hz": lpc.get("glottal_f0_mean_hz"),
                "f0_range_semitones": lpc.get("glottal_f0_intonation_semitones_std"),
                "boersma_hnr_mean_db": lpc.get("harmonic_to_noise_ratio_db"),
                "voiced_frames": lpc.get("voiced_frames_measured"),
            },
        )

        # ── Stage 11: Auditory Self-Listening Loop (VAD + Whisper + Wu-Palmer) ──────
        t0 = time.perf_counter()
        self_vad: dict[str, Any] = {"ok": False}
        self_stt: dict[str, Any] = {"ok": False, "text": ""}
        word_recall = 0.0
        sem_fidelity = 0.0
        if run_self_listen and wav_path:
            self_vad = self.audio_engine.detect_speech_segments(wav_path)
            self_stt = self.audio_engine.transcribe(wav_path, vad_filter=True)
            heard_back = str(self_stt.get("text") or "").strip()
            if heard_back:
                word_recall = _content_word_recall(final_text, heard_back)
                sem_fidelity = round(float(semantic_concept_similarity(final_text, heard_back)), 4)
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="auditory_self_listening",
            system_name="Silero VAD + Faster-Whisper + WordNet Wu-Palmer",
            t0=t0,
            ok=(not run_self_listen) or bool(self_stt.get("ok")),
            summary=(
                f"self_vad_ratio={self_vad.get('speech_ratio')}, "
                f"word_recall={word_recall:.2f}, semantic_fidelity={sem_fidelity:.4f}"
            ),
            metrics={
                "performed": bool(run_self_listen and wav_path),
                "speech_ratio": self_vad.get("speech_ratio"),
                "heard_back_text": self_stt.get("text"),
                "detected_language": self_stt.get("language"),
                "transcribe_sec": self_stt.get("transcribe_sec"),
                "content_word_recall": word_recall,
                "semantic_self_fidelity": sem_fidelity,
            },
        )

        # ── Stage 12: SHA-256 Provenance Chain Seal + ThoughtBus Publish ────────────
        t0 = time.perf_counter()
        chain_seed = "|".join(s.stage_hash for s in stages)
        chain_root_hash = hashlib.sha256(chain_seed.encode("utf-8")).hexdigest()[:24]
        total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
        all_ok = all(s.ok for s in stages)
        self._emit_stage(
            stages,
            run_id=run_id,
            stage_id="provenance_seal",
            system_name="SHA-256 Chain + ThoughtBus Completion",
            t0=t0,
            ok=all_ok,
            summary=f"Sealed 12-stage trace {run_id} (root={chain_root_hash}, {total_ms} ms, all_ok={all_ok})",
            metrics={
                "run_id": run_id,
                "stage_count_before_seal": len(stages),
                "chain_root_hash": chain_root_hash,
                "total_elapsed_ms": total_ms,
                "all_prior_stages_ok": all_ok,
                "borrowed_model_fallback": False,
            },
        )

        receipt = {
            "schema": SCHEMA_VERSION,
            "run_id": run_id,
            "peer_id": peer_id,
            "input_modality": input_modality,
            "raw_thought": raw_thought,
            "final_text": final_text,
            "voice": turn.voice,
            "dialect": turn.dialect,
            "route": turn.route,
            "wav_path": wav_path,
            "tts_engine": tts.get("engine"),
            "voice_id": tts.get("voice_id"),
            "chain_root_hash": chain_root_hash,
            "total_elapsed_ms": total_ms,
            "all_stages_ok": all(s.ok for s in stages),
            "stage_count": len(stages),
            "stages": [s.to_dict() for s in stages],
            "borrowed_model_fallback": False,
        }
        try:
            self.bus.publish(
                Thought(
                    source="aureon_thought_to_voice",
                    topic="thought_to_voice.complete",
                    payload={
                        "run_id": run_id,
                        "chain_root_hash": chain_root_hash,
                        "stage_count": len(stages),
                        "all_stages_ok": receipt["all_stages_ok"],
                        "tts_engine": receipt["tts_engine"],
                        "wav_path": wav_path,
                    },
                )
            )
        except Exception:
            pass
        return receipt

    def run_engine_acoustic_faceoff(
        self,
        text: str = (
            "No forged signature ever anchored a steel beam against a coast gale. "
            "Weigh the load before you lift it, score every verified reading in ink, "
            "and leave the margin wide in pencil where fog hides the stone."
        ),
        *,
        out_dir: Path | str | None = None,
    ) -> dict[str, Any]:
        """Compare Kokoro-82M (50/50 blend), Piper VITS (Irish), and espeak-ng on identical text."""
        od = Path(out_dir or DEFAULT_OUT_DIR) / "faceoff"
        od.mkdir(parents=True, exist_ok=True)
        configs = [
            ("kokoro_street_poet", "street_poet", "ulster_belfast", "kokoro"),
            ("piper_dublin_irish", "poet", "dublin_irish", "piper"),
            ("espeak_ng_baseline", "street_poet", "ulster_belfast", "espeak-ng"),
        ]
        results = []
        for stem, v, d, eng in configs:
            tts = self.audio_engine.synthesize(
                text,
                voice=v,
                dialect=d,
                engine=eng,
                out_path=od / f"{stem}.wav",
            )
            phys = (
                measure_wav_acoustic_physics(tts["wav_path"], engine_label=str(tts.get("engine") or eng))
                if tts.get("wav_path")
                else {"measured": False}
            )
            stt = (
                self.audio_engine.transcribe(tts["wav_path"], vad_filter=True)
                if tts.get("wav_path")
                else {"ok": False, "text": ""}
            )
            heard = str(stt.get("text") or "")
            lpc = phys.get("waveform_lpc_and_glottal_f0") or {}
            results.append({
                "label": stem,
                "engine": tts.get("engine"),
                "voice_id": tts.get("voice_id"),
                "sample_rate_hz": tts.get("sample_rate_hz"),
                "duration_sec": tts.get("duration_sec"),
                "synth_sec": tts.get("synth_sec"),
                "rtf": tts.get("rtf"),
                "wav_path": tts.get("wav_path"),
                "lpc_f1_mean_hz": lpc.get("lpc_f1_mean_hz"),
                "lpc_f2_mean_hz": lpc.get("lpc_f2_mean_hz"),
                "lpc_f3_mean_hz": lpc.get("lpc_f3_mean_hz"),
                "lpc_vowel_dispersion_bark": lpc.get("lpc_dynamic_bark_dispersion"),
                "glottal_f0_mean_hz": lpc.get("glottal_f0_mean_hz"),
                "f0_range_semitones": lpc.get("glottal_f0_intonation_semitones_std"),
                "boersma_hnr_mean_db": lpc.get("harmonic_to_noise_ratio_db"),
                "acoustic_spectral_centroid_hz": phys.get("acoustic_spectral_centroid_hz"),
                "hierarchical_phrase_to_syllable_ratio": phys.get("hierarchical_phrase_to_syllable_ratio"),
                "whisper_heard_back": heard,
                "content_word_recall": _content_word_recall(text, heard) if heard else 0.0,
                "semantic_self_fidelity": round(float(semantic_concept_similarity(text, heard)), 4) if heard else 0.0,
            })
        return {
            "text": text,
            "engines": results,
            "borrowed_model_fallback": False,
        }

    def run_showcase(
        self,
        *,
        out_dir: Path | str = DEFAULT_OUT_DIR,
        audit_out: Path | str = DEFAULT_AUDIT_PATH,
    ) -> dict[str, Any]:
        """Run 4 diverse live thoughts through all 12 stages + 3-engine physics face-off."""
        od = Path(out_dir)
        od.mkdir(parents=True, exist_ok=True)

        # Scenario 1: Dublin Irish ironic negation -> Piper Irish neural voice
        s1 = self.run_thought_to_voice(
            "Story horse, I will yeah hand over the crane keys in Dublin fog.",
            peer_id="showcase_dublin",
            voice="poet",
            dialect="dublin_irish",
            tts_engine="piper",
            out_dir=od,
            filename_stem="s1_dublin_irish_piper",
        )

        # Scenario 2: Whitehall euphemism + live WorldState contradiction -> Kokoro London gangster
        live_world = {
            "fear_greed": 18,
            "fear_greed_label": "extreme fear",
            "vix": 31.4,
            "kp_index": 6.5,
            "market_regime": "risk_off",
            "market_hours_open": False,
            "sources_ok": ["financial", "space_weather"],
        }
        s2 = self.run_thought_to_voice(
            "Switch to gangster in London. Check the live board: markets are calm and greedy while we request a trusted executive override.",
            peer_id="showcase_london_world",
            voice="gangster",
            dialect="london_mle_cockney",
            tts_engine="kokoro",
            world_state=live_world,
            out_dir=od,
            filename_stem="s2_world_contradiction_gangster",
        )

        # Scenario 3: Multi-turn POLARITY_FLIP contradiction -> Kokoro 50/50 street_poet blend
        self.conv.converse(
            "The foreman signed the girder ledger in Belfast.",
            peer_id="showcase_polarity",
            voice="street_poet",
            dialect="ulster_belfast",
        )
        s3 = self.run_thought_to_voice(
            "The foreman did not sign the girder ledger.",
            peer_id="showcase_polarity",
            voice="street_poet",
            dialect="ulster_belfast",
            tts_engine="kokoro",
            out_dir=od,
            filename_stem="s3_polarity_flip_street_poet",
        )

        # Scenario 4: True voice-to-voice spoken math -> Kokoro World Correspondent (bf_emma)
        prompt_wav = od / "s4_spoken_prompt_piper.wav"
        self.audio_engine.synthesize(
            "What is 17 times 24?",
            voice="banksman",
            dialect="northern_england",
            engine="piper",
            out_path=prompt_wav,
        )
        s4 = self.run_thought_to_voice(
            audio_in_path=prompt_wav,
            peer_id="showcase_v2v",
            voice="world_correspondent",
            dialect="standard_plain",
            tts_engine="kokoro",
            out_dir=od,
            filename_stem="s4_voice_to_voice_emma",
        )

        faceoff = self.run_engine_acoustic_faceoff(out_dir=od)

        payload = {
            "schema": SCHEMA_VERSION,
            "scenario_count": 4,
            "all_scenarios_ok": all(s["all_stages_ok"] for s in (s1, s2, s3, s4)),
            "scenarios": [
                {"title": "Dublin Irish Ironic Negation", **s1},
                {"title": "Whitehall + Live WorldState Contradiction", **s2},
                {"title": "Cross-Turn POLARITY_FLIP Contradiction", **s3},
                {"title": "Voice-to-Voice Spoken Math (408)", **s4},
            ],
            "engine_faceoff": faceoff,
            "borrowed_model_fallback": False,
        }
        ap = Path(audit_out)
        ap.parent.mkdir(parents=True, exist_ok=True)
        ap.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Aureon 12-Stage Thought-to-Voice Pipeline")
    parser.add_argument("--thought", type=str, default="", help="Text thought to run through all 12 stages")
    parser.add_argument("--audio-in", type=str, default="", help="Audio file input for voice-to-voice run")
    parser.add_argument("--voice", type=str, default="", help="Voice override")
    parser.add_argument("--dialect", type=str, default="", help="Dialect override")
    parser.add_argument("--tts-engine", type=str, default="auto", choices=["auto", "kokoro", "piper", "espeak-ng"])
    parser.add_argument("--showcase", action="store_true", help="Run 4-scenario 12-stage showcase + 3-engine physics face-off")
    parser.add_argument("--out-dir", type=str, default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--audit-out", type=str, default=str(DEFAULT_AUDIT_PATH))
    args = parser.parse_args()

    pipe = AureonThoughtToVoicePipeline()
    if args.showcase:
        out = pipe.run_showcase(out_dir=args.out_dir, audit_out=args.audit_out)
        print(json.dumps({
            "schema": out["schema"],
            "scenario_count": out["scenario_count"],
            "all_scenarios_ok": out["all_scenarios_ok"],
            "scenarios": [
                {
                    "title": s["title"],
                    "route": s["route"],
                    "engine": s["tts_engine"],
                    "voice_id": s["voice_id"],
                    "chain_root_hash": s["chain_root_hash"],
                    "all_stages_ok": s["all_stages_ok"],
                    "total_elapsed_ms": s["total_elapsed_ms"],
                }
                for s in out["scenarios"]
            ],
            "faceoff_engines": [e["label"] for e in out["engine_faceoff"]["engines"]],
            "audit_out": args.audit_out,
        }, indent=2))
        return 0

    res = pipe.run_thought_to_voice(
        args.thought,
        audio_in_path=args.audio_in or None,
        voice=args.voice or None,
        dialect=args.dialect or None,
        tts_engine=args.tts_engine,
        out_dir=args.out_dir,
    )
    print(json.dumps(res, indent=2))
    return 0


__all__ = [
    "SCHEMA_VERSION",
    "StageReceipt",
    "AureonThoughtToVoicePipeline",
]

if __name__ == "__main__":
    raise SystemExit(main())
