"""End-to-end tests for Aureon's open-source offline neural audio stack."""

from __future__ import annotations

from pathlib import Path

import soundfile as sf

from aureon.autonomous.aureon_conversation_loop import ConversationLoop
from aureon.autonomous.aureon_kimi_voice_adapter import KimiVoiceAdapter
from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine
from aureon.intelligence.aureon_two_way_conversation import AureonTwoWayConversationSystem
from aureon.queen.conversation_memory import ConversationMemory


def test_neural_audio_status_ready() -> None:
    eng = get_neural_audio_engine()
    st = eng.status()
    assert st["packages"]["kokoro_onnx"] is True
    assert st["packages"]["piper_tts"] is True
    assert st["packages"]["faster_whisper"] is True
    assert st["packages"]["soundfile"] is True
    assert st["packages"]["ffmpeg"] is True
    assert st["kokoro"]["ready"] is True
    assert st["piper"]["ready"] is True
    assert len(st["piper"]["voices"]) >= 5
    assert st["whisper"]["ready"] is True
    assert st["silero_vad"]["ready"] is True
    assert st["borrowed_model_fallback"] is False


def test_kokoro_neural_tts_and_style_blend(tmp_path: Path) -> None:
    eng = get_neural_audio_engine()
    res = eng.synthesize(
        "No forged signature ever anchored a steel beam against a coast gale.",
        voice="street_poet",
        dialect="ulster_belfast",
        engine="kokoro",
        out_path=tmp_path / "street_poet.wav",
    )
    assert res["synthesized"] is True
    assert res["engine"] == "kokoro-82m"
    assert res["neural"] is True
    assert res["sample_rate_hz"] == 24000
    assert res["duration_sec"] > 1.0
    assert res["rms_energy"] > 0.01
    assert "bm_fable" in res["voice_id"] and "bm_george" in res["voice_id"]
    assert res["borrowed_model_fallback"] is False
    data, sr = sf.read(res["wav_path"])
    assert sr == 24000
    assert len(data) == res["nframes"]


def test_piper_regional_neural_voices(tmp_path: Path) -> None:
    eng = get_neural_audio_engine()
    for dialect, expected_voice in (
        ("dublin_irish", "en_GB-jenny_dioco-medium"),
        ("northern_england", "en_GB-northern_english_male-medium"),
    ):
        res = eng.synthesize(
            "Check the ledger before the lift begins.",
            voice="banksman",
            dialect=dialect,
            engine="piper",
            out_path=tmp_path / f"{dialect}.wav",
        )
        assert res["synthesized"] is True
        assert res["engine"] == "piper-vits"
        assert res["voice_id"] == expected_voice
        assert res["sample_rate_hz"] == 22050
        assert res["duration_sec"] > 0.8
        assert res["rms_energy"] > 0.01


def test_silero_vad_and_faster_whisper_stt(tmp_path: Path) -> None:
    eng = get_neural_audio_engine()
    wav_path = tmp_path / "spoken_check.wav"
    tts = eng.synthesize(
        "The foreman signed the girder ledger in Belfast.",
        voice="banksman",
        dialect="standard_plain",
        engine="kokoro",
        out_path=wav_path,
    )
    assert tts["synthesized"] is True

    vad = eng.detect_speech_segments(wav_path)
    assert vad["ok"] is True
    assert len(vad["speech_segments"]) >= 1
    assert vad["speech_ratio"] > 0.2

    stt = eng.transcribe(wav_path, vad_filter=True)
    assert stt["ok"] is True
    assert stt["engine"] == "faster-whisper"
    low = stt["text"].lower()
    assert "foreman" in low
    assert "signed" in low
    assert "ledger" in low
    assert "belfast" in low

    # KimiVoiceAdapter offline STT hook
    adapter = KimiVoiceAdapter()
    assert adapter.status()["faster_whisper_available"] is True
    rec = adapter.recognize_audio_file(wav_path)
    assert rec.ok is True
    assert rec.backend == "faster_whisper"
    assert "belfast" in rec.text.lower()


def test_full_voice_to_voice_round_trip(tmp_path: Path) -> None:
    eng = get_neural_audio_engine()
    prompt_wav = tmp_path / "prompt.wav"
    eng.synthesize(
        "What is 17 times 24?",
        voice="banksman",
        dialect="northern_england",
        engine="piper",
        out_path=prompt_wav,
    )

    conv = AureonTwoWayConversationSystem(
        conversation_memory=ConversationMemory(persist_path=str(tmp_path / "mem.json"), autoload=False),
        session_state_path=tmp_path / "sess.json",
        audio_output_dir=tmp_path / "replies",
        use_meaning_resolver=False,
        allow_live_world_sense=False,
    )
    rt = conv.converse_audio(
        prompt_wav,
        peer_id="v2v_test",
        voice="gangster",
        dialect="london_mle_cockney",
        tts_engine="kokoro",
    )
    assert rt["ok"] is True
    assert rt["tts"]["engine"] == "kokoro-82m"
    assert rt["turn"]["route"] == "math"
    assert "408" in rt["turn"]["reply"]

    # Transcribe Aureon's spoken neural reply back to verify intelligibility
    back = eng.transcribe(rt["tts"]["wav_path"], vad_filter=True)
    assert back["ok"] is True
    low = back["text"].lower()
    assert ("408" in low) or ("four hundred" in low)


def test_conversation_loop_exposes_neural_audio(tmp_path: Path) -> None:
    loop = ConversationLoop(
        state_path=tmp_path / "loop.json",
        speak_enabled=False,
        audio_output_dir=tmp_path / "audio",
    )
    assert loop.status()["neural_audio_available"] is True
    assert loop.status()["voice_output_available"] is True
