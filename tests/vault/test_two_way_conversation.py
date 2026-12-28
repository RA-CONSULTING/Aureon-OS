"""Comprehensive tests for Aureon Two-Way Conversation System & unified older modules."""

from __future__ import annotations

import json
import threading
import urllib.request
from pathlib import Path

from aureon.autonomous.aureon_conversation_loop import ConversationLoop
from aureon.autonomous.aureon_unified_voice_agent import UnifiedVoiceAgent, get_voice_agent
from aureon.core.aureon_thought_bus import Thought, ThoughtBus
from aureon.intelligence.aureon_two_way_conversation import (
    SCHEMA_VERSION,
    TOPIC_AUREON_REPLY,
    TOPIC_HUMAN_UTTERANCE,
    AureonTwoWayConversationSystem,
    _stdlib_wave,
    create_conversation_http_server,
)
from aureon.operator.voice_bridge import VoiceGlassesBridge
from aureon.queen.conversation_memory import ConversationMemory


def _make_system(tmp_path: Path, **kwargs) -> AureonTwoWayConversationSystem:
    mem = ConversationMemory(persist_path=str(tmp_path / "conv_mem.json"), autoload=False)
    return AureonTwoWayConversationSystem(
        conversation_memory=mem,
        session_state_path=tmp_path / "sessions.json",
        audio_output_dir=tmp_path / "audio",
        use_meaning_resolver=False,
        allow_live_world_sense=False,
        **kwargs,
    )


def test_cold_start_clarification_and_resolution(tmp_path: Path) -> None:
    sys_obj = _make_system(tmp_path)

    t1 = sys_obj.converse("Did he sign it?", peer_id="p1")
    assert t1.route == "clarification_request"
    assert t1.awaiting_clarification is True
    assert t1.follow_up_question is not None
    assert "he" in t1.reply.lower() and "it" in t1.reply.lower()
    assert t1.verification["slop_violations"] == 0
    assert t1.verification["slash_gloss_artifacts"] == 0
    assert t1.borrowed_model_fallback is False

    t2 = sys_obj.converse("The foreman and the girder ledger in Belfast.", peer_id="p1")
    assert t2.route == "clarification_resolved"
    assert t2.awaiting_clarification is False
    assert "foreman" in t2.reply.lower()
    assert "girder ledger" in t2.reply.lower()
    assert "belfast" in t2.reply.lower()
    assert len(t2.coreference_resolutions) == 2

    t3 = sys_obj.converse("Did he stamp it there?", peer_id="p1")
    assert t3.route == "coreference_dialogue"
    tokens = {r["token"] for r in t3.coreference_resolutions}
    assert tokens == {"he", "it", "there"}
    assert "foreman" in t3.resolved_utterance.lower()
    assert "girder ledger" in t3.resolved_utterance.lower()
    assert "belfast" in t3.resolved_utterance.lower()


def test_cross_turn_contradiction_polarity_flip_and_role_reversal(tmp_path: Path) -> None:
    sys_obj = _make_system(tmp_path)

    t1 = sys_obj.converse("The foreman signed the girder ledger.", peer_id="c1")
    assert t1.route == "statement_logged"

    t2 = sys_obj.converse("The foreman did not sign the girder ledger.", peer_id="c1")
    assert t2.route == "contradiction_detected"
    assert t2.awaiting_clarification is True
    assert t2.cross_turn_contradictions[0]["relation"] == "POLARITY_FLIP"
    assert "POLARITY_FLIP" in t2.reply

    t3 = sys_obj.converse("Keep the latest statement.", peer_id="c1")
    assert t3.route == "contradiction_resolved"
    assert t3.awaiting_clarification is False
    assert "did not sign" in t3.reply.lower()

    # Role reversal on a second peer
    sys_obj.converse("The foreman bribed the inspector.", peer_id="c2")
    tr = sys_obj.converse("The inspector bribed the foreman.", peer_id="c2")
    assert tr.route == "contradiction_detected"
    assert tr.cross_turn_contradictions[0]["relation"] == "ROLE_REVERSAL"


def test_world_state_contradiction_and_offline_honesty(tmp_path: Path) -> None:
    sys_obj = _make_system(tmp_path)
    live_ws = {
        "fear_greed": 18,
        "fear_greed_label": "extreme fear",
        "vix": 31.4,
        "kp_index": 6.5,
        "market_regime": "risk_off",
        "market_hours_open": False,
        "sources_ok": ["financial", "space_weather"],
    }

    t1 = sys_obj.converse(
        "Check the live board: markets are calm and greedy.",
        peer_id="w1",
        world_state=live_ws,
    )
    assert t1.route == "world_state_contradiction"
    assert t1.world_alignment is not None
    assert len(t1.world_alignment["contradictions"]) >= 1
    assert "fear_greed=18" in t1.reply

    t2 = sys_obj.converse(
        "Check the live board: markets are greedy.",
        peer_id="w2",
        world_state={},
    )
    assert t2.route == "world_state_offline"
    assert t2.world_alignment is not None
    assert t2.world_alignment["status"] == "UNVERIFIED_OFFLINE"
    assert "blank" in t2.reply.lower() or "empty" in t2.reply.lower()


def test_voice_dialect_switching_math_followup_repeat_and_recall(tmp_path: Path) -> None:
    sys_obj = _make_system(tmp_path)

    ts = sys_obj.converse("Switch to gangster in London.", peer_id="m1")
    assert ts.route == "mode_switch"
    assert ts.voice == "gangster"
    assert ts.dialect == "london_mle_cockney"

    t_math = sys_obj.converse("What is 17 * 24?", peer_id="m1")
    assert t_math.route == "math"
    assert "408" in t_math.reply

    t_follow = sys_obj.converse("Add 12 to that.", peer_id="m1")
    assert t_follow.route == "followup_math"
    assert "420" in t_follow.reply

    t_rep = sys_obj.converse("Say that again as poet.", peer_id="m1")
    assert t_rep.route == "repeat_rerender"
    assert t_rep.voice == "poet"
    assert "420" in t_rep.reply

    t_rec = sys_obj.converse("What did I say earlier?", peer_id="m1")
    assert t_rec.route == "memory_recall"
    assert "17 * 24" in t_rec.reply
    assert "420" in t_rec.reply

    # Session persists across a fresh instance pointing at the same files
    sys2 = AureonTwoWayConversationSystem(
        conversation_memory=ConversationMemory(persist_path=str(tmp_path / "conv_mem.json"), autoload=True),
        session_state_path=tmp_path / "sessions.json",
        use_meaning_resolver=False,
    )
    summary = sys2.session_summary("m1")
    assert summary["session"]["voice"] == "poet"
    assert summary["session"]["dialect"] == "london_mle_cockney"
    assert summary["memory_turn_count"] >= 10


def test_real_espeak_wav_synthesis(tmp_path: Path) -> None:
    sys_obj = _make_system(tmp_path)
    t = sys_obj.converse(
        "Switch to street poet in Belfast.",
        peer_id="aud1",
        synthesize_audio=True,
        tts_engine="espeak-ng",
    )
    assert t.audio["synthesized"] is True
    assert t.audio["engine"] == "espeak-ng"
    assert t.audio["sample_rate_hz"] == 22050
    assert t.audio["duration_sec"] > 0.5
    wav_path = Path(t.audio["wav_path"])
    assert wav_path.exists()
    with _stdlib_wave().open(str(wav_path), "rb") as wf:
        assert wf.getframerate() == 22050
        assert wf.getnframes() > 0


def test_jsonl_thought_bus_and_loopback_http_transports(tmp_path: Path) -> None:
    bus = ThoughtBus()
    captured = []
    bus.subscribe(TOPIC_AUREON_REPLY, lambda th: captured.append(th))

    sys_obj = _make_system(tmp_path, thought_bus=bus)
    assert sys_obj.attach_thought_bus() is True

    # 1. ThoughtBus bidirectional round-trip
    bus.publish(Thought(
        source="test_client",
        topic=TOPIC_HUMAN_UTTERANCE,
        payload={"text": "What is 6 * 7?", "peer_id": "tb_peer"},
    ))
    assert len(captured) == 1
    assert "42" in captured[0].payload["reply"]

    # 2. JSONL inbox/outbox
    inbox = tmp_path / "inbox.jsonl"
    outbox = tmp_path / "outbox.jsonl"
    cursor = tmp_path / "cursor.txt"
    inbox.write_text(json.dumps({"text": "What is 9 + 11?", "peer_id": "j1"}) + "\n", encoding="utf-8")
    res = sys_obj.process_jsonl_inbox(inbox, outbox, cursor_path=cursor)
    assert res["processed"] == 1
    out_rows = [json.loads(line) for line in outbox.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert "20" in out_rows[0]["reply"]
    # Second call with no new lines processes 0
    assert sys_obj.process_jsonl_inbox(inbox, outbox, cursor_path=cursor)["processed"] == 0

    # 3. Loopback HTTP API
    srv = create_conversation_http_server(sys_obj, host="127.0.0.1", port=0)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/conversation/turn",
            data=json.dumps({"text": "What is 5 * 9?", "peer_id": "http1"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            turn_data = json.loads(resp.read().decode("utf-8"))
        assert turn_data["schema"] == SCHEMA_VERSION
        assert "45" in turn_data["reply"]

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/conversation/session?peer_id=http1", timeout=5) as resp:
            sess = json.loads(resp.read().decode("utf-8"))
        assert sess["session"]["turn_count"] == 1

        reset_req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/conversation/reset",
            data=json.dumps({"peer_id": "http1"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(reset_req, timeout=5) as resp:
            rst = json.loads(resp.read().decode("utf-8"))
        assert rst["reset"] is True
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=2)


def test_unified_older_repo_modules(tmp_path: Path) -> None:
    sys_obj = _make_system(tmp_path)

    # 1. ConversationLoop routes conversational turns cleanly (not "I queued that as a task.")
    loop = ConversationLoop(
        state_path=tmp_path / "loop_state.json",
        speak_enabled=False,
        two_way_system=sys_obj,
        peer_id="loop_p1",
    )
    r1 = loop.handle_text("What is 8 * 8?")
    assert r1["ok"] is True
    assert r1["result"]["route"] == "two_way:math"
    assert "64" in r1["reply"]
    assert "queued that as a task" not in r1["reply"].lower()

    # Explicit desktop safety command still routes through VoiceCommandBridge
    r_cmd = loop.handle_text("disarm desktop")
    assert r_cmd["ok"] is True
    assert r_cmd["result"]["route"] == "disarm_desktop"

    # 2. UnifiedVoiceAgent converse() + get_voice_agent() factory
    agent = UnifiedVoiceAgent(
        speak_enabled=False,
        state_path=tmp_path / "agent_state.json",
        peer_id="agent_p1",
        two_way_system=sys_obj,
    )
    a_res = agent.converse("Switch to banksman in Dublin.")
    assert a_res["ok"] is True
    assert a_res["turn"]["voice"] == "banksman"
    assert a_res["turn"]["dialect"] == "dublin_irish"
    assert callable(get_voice_agent)

    # 3. VoiceGlassesBridge factory bug fixed + offline-first converse()
    bridge = VoiceGlassesBridge(session_id="glasses_p1", two_way_system=sys_obj)
    g1 = bridge.converse("What is 12 + 30?")
    assert "42" in g1.spoke
    assert g1.detail["route"] == "math"
    assert bridge._get_voice_agent() is not None
