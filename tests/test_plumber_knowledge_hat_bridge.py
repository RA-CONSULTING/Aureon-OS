"""Tests for Phase 4B Aureon Plumber Russian-Doll Knowledge-Hat Bridge."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta

from aureon.governance.balance_compliance import BalanceController, BalanceMeasurement
from aureon.intelligence.live_knowledge_streamer import LiveTopologicalWorldMemory
from aureon.intelligence.plumber_knowledge_hat_bridge import (
    KnowledgeHatPlumberSession,
    QuarantineVerdict,
    SealedKnowledgeHatEnvelope,
)

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)


def _healthy_balance():
    ctrl = BalanceController(safe_threshold=1.0, planet_floor=0.2)
    return ctrl.register(
        BalanceMeasurement(planet=0.95, people=0.95, progress=0.95, profit=0.2, coherence=0.97, dissonance=0.05),
        timestamp=1.0,
    )


def test_seal_shuffle_reassemble_and_unwrap_mycelia_snapshot_in_enclave() -> None:
    src_mem = LiveTopologicalWorldMemory()
    src_mem.ingest_layer01_record(
        {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "open_web",
            "pinned_url": "https://example.org/plumber-hat",
            "title": "Plumber Knowledge Hat",
            "snippet": "Order-independent encrypted spores carry Godel-Prime Mycelia snapshots.",
            "observedAt": "2026-12-29T12:00:00Z",
            "retrievedAt": "2026-12-29T12:00:01Z",
            "stale": False,
            "orders": 0,
            "observation_only": True,
        },
        publish_bus=False,
    )
    snap_bytes = src_mem.export_snapshot_bytes()

    session = KnowledgeHatPlumberSession()
    sealed = session.seal_knowledge_hat(
        snap_bytes,
        hat_kind="mycelia_snapshot",
        packet_identity="hat-mycelia-1",
        coherence_gamma=0.97,
        temporal_counter=1,
        now=NOW,
        balance_status=_healthy_balance(),
        fragment_size=64,
    )
    assert not isinstance(sealed, QuarantineVerdict)
    envelope, fragments = sealed
    assert isinstance(envelope, SealedKnowledgeHatEnvelope)
    assert len(fragments) >= 3
    # Envelope holds zero ciphertext or plaintext payload
    assert "ciphertext_b64" not in envelope.hnc_packet_header

    # Shuffle fragments out of order before unwrapping
    shuffled = list(fragments)
    random.Random(42).shuffle(shuffled)

    dst_mem = LiveTopologicalWorldMemory()
    outcome = session.unwrap_knowledge_hat(
        envelope,
        shuffled,
        processor_id="mycelia_loader",
        consumer=lambda pt: {"active_simplices": str(dst_mem.import_snapshot_bytes(pt)["active_simplices"])},
        now=NOW + timedelta(seconds=1),
    )
    assert outcome.ok is True
    assert outcome.quarantine is None
    assert outcome.enclave_receipt is not None
    assert outcome.enclave_receipt.local_development_only is True
    assert outcome.enclave_receipt.production_release is False
    assert dst_mem.stats()["active_simplices"] == 1

    # Replay attempt must quarantine fail-closed
    replay = session.unwrap_knowledge_hat(
        envelope,
        shuffled,
        processor_id="mycelia_loader",
        consumer=lambda pt: "should_not_run",
        now=NOW + timedelta(seconds=2),
    )
    assert replay.ok is False
    assert replay.quarantine is not None


def test_tumblers_and_tamper_quarantine_fail_closed() -> None:
    session = KnowledgeHatPlumberSession()
    bal = _healthy_balance()

    # Outer tumbler (Gamma <= 0.945) must fail closed
    low_gamma = session.seal_knowledge_hat(
        b"lora-hat-bytes",
        hat_kind="lora_hat",
        packet_identity="hat-low-gamma",
        coherence_gamma=0.945,
        temporal_counter=1,
        now=NOW,
        balance_status=bal,
    )
    assert isinstance(low_gamma, QuarantineVerdict)
    assert any("0.945" in c for c in low_gamma.denial_codes)

    # Middle tumbler (Conscience veto) must fail closed
    vetoed = session.seal_knowledge_hat(
        b"lora-hat-bytes",
        hat_kind="lora_hat",
        packet_identity="hat-veto",
        coherence_gamma=0.98,
        temporal_counter=1,
        now=NOW,
        conscience_approved=False,
        balance_status=bal,
    )
    assert isinstance(vetoed, QuarantineVerdict)
    assert "tumbler_2:conscience_veto" in vetoed.denial_codes

    # Valid seal, then tamper with 1 fragment and test missing quorum
    sealed = session.seal_knowledge_hat(
        b"lora-hat-bytes-0123456789abcdef" * 8,
        hat_kind="lora_hat",
        packet_identity="hat-tamper-test",
        coherence_gamma=0.98,
        temporal_counter=2,
        now=NOW,
        balance_status=bal,
        fragment_size=32,
    )
    assert not isinstance(sealed, QuarantineVerdict)
    env, frags = sealed

    # Missing fragment -> quarantine
    missing = session.unwrap_knowledge_hat(
        env,
        frags[:-1],
        processor_id="lora_verifier",
        consumer=lambda pt: "never",
        now=NOW + timedelta(seconds=1),
    )
    assert missing.ok is False
    assert missing.quarantine is not None
    assert missing.quarantine.stage == "spore_reassembly"

    # Missing quorum permit -> quarantine (zero callback execution)
    called = []
    no_quorum = session.unwrap_knowledge_hat(
        env,
        frags,
        processor_id="lora_verifier",
        consumer=lambda pt: (called.append(1) or "never"),
        now=NOW + timedelta(seconds=1),
        override_permits=env.quorum_permits[:1],
    )
    assert no_quorum.ok is False
    assert no_quorum.quarantine is not None
    assert called == []
