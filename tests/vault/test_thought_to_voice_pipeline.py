"""End-to-end tests for the 12-stage Aureon Thought-to-Voice organism pipeline."""

from __future__ import annotations

from pathlib import Path

from aureon.core.aureon_thought_bus import ThoughtBus
from aureon.harmonic.real_linguistic_harmonics import measure_wav_acoustic_physics
from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine
from aureon.intelligence.aureon_thought_to_voice_pipeline import (
    SCHEMA_VERSION,
    AureonThoughtToVoicePipeline,
)
from aureon.intelligence.aureon_two_way_conversation import AureonTwoWayConversationSystem
from aureon.queen.conversation_memory import ConversationMemory
from aureon.queen.hnc_human_loop import compute_vibration_accumulator


def test_hnc_vibration_uses_real_cmudict_homophones_identical() -> None:
    v_rite = compute_vibration_accumulator("rite")
    v_right = compute_vibration_accumulator("right")
    v_write = compute_vibration_accumulator("write")
    assert v_rite["per_mode"] == v_right["per_mode"] == v_write["per_mode"]
    assert v_rite["dominant_mode"] == v_right["dominant_mode"] == v_write["dominant_mode"]
    assert v_rite["total_vibration"] > 0.0


def test_measure_wav_acoustic_physics_on_kokoro_neural_wav(tmp_path: Path) -> None:
    eng = get_neural_audio_engine()
    wav_path = tmp_path / "kokoro_phys.wav"
    tts = eng.synthesize(
        "No forged signature ever anchored a steel beam against a coast gale. Weigh the load before you lift it.",
        voice="street_poet",
        dialect="ulster_belfast",
        engine="kokoro",
        out_path=wav_path,
    )
    assert tts["synthesized"] is True
    phys = measure_wav_acoustic_physics(wav_path, engine_label="kokoro-82m")
    assert phys["measured"] is True
    assert phys["sample_rate_hz"] == 24000
    assert phys["audio_duration_sec"] > 2.0
    assert phys["rms_energy"] > 0.01
    lpc = phys["waveform_lpc_and_glottal_f0"]
    assert lpc.get("lpc_f1_mean_hz", 0) > 150.0
    assert lpc.get("lpc_f2_mean_hz", 0) > lpc.get("lpc_f1_mean_hz", 0)
    assert lpc.get("glottal_f0_mean_hz", 0) > 60.0
    assert lpc.get("harmonic_to_noise_ratio_db", 0) > 5.0
    assert lpc.get("glottal_f0_intonation_semitones_std", 0) > 1.0


def test_full_12_stage_text_thought_polarity_flip_and_thought_bus(tmp_path: Path) -> None:
    bus = ThoughtBus()
    stage_events = []
    complete_events = []
    bus.subscribe("thought_to_voice.stage.*", lambda t: stage_events.append(t))
    bus.subscribe("thought_to_voice.complete", lambda t: complete_events.append(t))

    conv = AureonTwoWayConversationSystem(
        conversation_memory=ConversationMemory(persist_path=None, autoload=False),
        thought_bus=bus,
        session_state_path=None,
        use_meaning_resolver=False,
        allow_live_world_sense=False,
    )
    pipe = AureonThoughtToVoicePipeline(thought_bus=bus, conversation_system=conv)

    conv.converse("The foreman signed the girder ledger in Belfast.", peer_id="p_pol")
    rec = pipe.run_thought_to_voice(
        "The foreman did not sign the girder ledger.",
        peer_id="p_pol",
        voice="street_poet",
        dialect="ulster_belfast",
        tts_engine="kokoro",
        out_dir=tmp_path,
        filename_stem="pol_flip",
    )
    assert rec["schema"] == SCHEMA_VERSION
    assert rec["stage_count"] == 12
    assert rec["all_stages_ok"] is True
    assert rec["route"] == "contradiction_detected"
    assert rec["tts_engine"] == "kokoro-82m"
    assert "bm_fable" in rec["voice_id"] and "bm_george" in rec["voice_id"]
    assert rec["borrowed_model_fallback"] is False
    assert len(rec["chain_root_hash"]) == 24
    assert len(stage_events) == 12
    assert len(complete_events) == 1
    assert rec["stages"][6]["metrics"]["slop_violations"] == 0
    assert rec["stages"][6]["metrics"]["slash_gloss_artifacts"] == 0
    assert rec["stages"][7]["metrics"]["auris_node_count"] == 9
    assert rec["stages"][9]["metrics"]["measured"] is True
    assert rec["stages"][10]["metrics"]["semantic_self_fidelity"] > 0.5


def test_full_12_stage_voice_to_voice_round_trip(tmp_path: Path) -> None:
    eng = get_neural_audio_engine()
    prompt_wav = tmp_path / "spoken_q.wav"
    eng.synthesize(
        "What is 17 times 24?",
        voice="banksman",
        dialect="northern_england",
        engine="piper",
        out_path=prompt_wav,
    )
    pipe = AureonThoughtToVoicePipeline()
    rec = pipe.run_thought_to_voice(
        audio_in_path=prompt_wav,
        peer_id="p_v2v",
        voice="world_correspondent",
        dialect="standard_plain",
        tts_engine="kokoro",
        out_dir=tmp_path,
        filename_stem="v2v_408",
    )
    assert rec["input_modality"] == "audio_stt"
    assert rec["stage_count"] == 12
    assert rec["all_stages_ok"] is True
    assert rec["voice_id"] == "bf_emma"
    assert "408" in rec["final_text"]
    heard_back = str(rec["stages"][10]["metrics"]["heard_back_text"] or "").lower()
    assert ("408" in heard_back) or ("four hundred" in heard_back)
    assert rec["stages"][10]["metrics"]["semantic_self_fidelity"] > 0.55


def test_engine_acoustic_faceoff_all_three_engines(tmp_path: Path) -> None:
    pipe = AureonThoughtToVoicePipeline()
    fo = pipe.run_engine_acoustic_faceoff(
        "Weigh the load before you lift it, score every verified reading in ink, and keep doubt in pencil.",
        out_dir=tmp_path,
    )
    assert fo["borrowed_model_fallback"] is False
    engines = {e["engine"] for e in fo["engines"]}
    assert engines == {"kokoro-82m", "piper-vits", "espeak-ng"}
    for e in fo["engines"]:
        assert e["duration_sec"] > 1.0
        assert e["lpc_f1_mean_hz"] is not None and e["lpc_f1_mean_hz"] > 150.0
        assert e["content_word_recall"] >= 0.4
