"""Russian-Doll Aureon Plumber Knowledge-Hat Envelope Bridge.

Wraps folded LoRA Hat shards, 64-bit Godel-Prime Mycelia snapshots, and Ogham32
wavepacket streams inside the existing audited `aureon.plumber` cryptographic
contracts (`PlumberPacketV0`, `SporeManifest`/`SporeFragment`, `TwinRuneSealV0`,
`SignedReceipt`, `QuorumPolicyV0`, `LocalReleaseEngine`, `LocalDevelopmentEnclave`).

Enforces:
  - 3 concentric Twin-Rune Observer Tumblers:
      * Outer Tumbler (1): Canonical HNC field coherence `coherence_gamma > 0.945`
      * Middle Tumbler (2): Heart & Conscience NO-VETO + SLB `BalanceController` safe
      * Inner Tumbler (3): Monotonic Now-State `T_n` (`temporal_counter > prev_counter`)
        + fresh challenge nonce + chained previous-state commitment
  - 4-Gate Immutable Exit Law via `LocalReleaseEngine` (`inspect_packet` ->
    `issue_gate` -> threshold quorum -> `LocalDevelopmentEnclave.execute`)
  - Bounded `MAX_SPORE_CIPHERTEXT_BYTES` (16 MiB + 16) enforced per packet so large
    LoRA adapters shard cleanly rather than overflowing transport ceilings.
  - Zero plaintext exposure outside the enclave callback (`local_development_only=True`,
    `production_release=False`).

This module uses `LocalDevelopmentEnclave` — a same-process Python reference boundary,
NOT a hardware TEE/HSM or production release service.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Literal

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from aureon.governance.balance_compliance import (
    BalanceStatus,
    evaluate_temporal_law_compliance,
)
from aureon.harmonic.hnc_quantum_packet_crypto import build_hnc_quantum_packet
from aureon.plumber.crypto import (
    b64url_decode,
    b64url_encode,
    domain_hash,
    ed25519_public_key_hex,
    generate_ed25519_private_key,
    sha256_hex,
)
from aureon.plumber.enclave import (
    INSECURE_OPT_IN_ACK,
    LocalComputationResult,
    LocalDevelopmentEnclave,
    LocalEnclaveExecutionReceipt,
)
from aureon.plumber.observer_transcript import ObserverTranscriptV0
from aureon.plumber.packet import (
    PacketDisposition,
    PacketReplayGuard,
    PacketTrustPolicy,
    add_packet_signature,
    bind_hnc_packet,
)
from aureon.plumber.quorum import AuthorityPermit, QuorumPolicyV0
from aureon.plumber.receipts import ReceiptKind, ReceiptVerdict, SignedReceipt
from aureon.plumber.release_engine import (
    LocalReleaseEngine,
    ReleaseDisposition,
    ReleaseExecutionReceipt,
)
from aureon.plumber.schema import PlumberPacketV0, SchemaError
from aureon.plumber.source_identity import build_source_identity_from_hnc_packet
from aureon.plumber.spore_transport import (
    MAX_SPORE_CIPHERTEXT_BYTES,
    SporeFragment,
    SporeManifest,
    fragment_ciphertext,
    reassemble_ciphertext,
)
from aureon.plumber.sympathetic_identity import SympatheticIdentityV0
from aureon.plumber.temporal_identity import TemporalIdentityV0
from aureon.plumber.twin_rune_seal import TwinRuneSealV0

KnowledgeHatKind = Literal["lora_hat", "mycelia_snapshot", "ogham_wavepacket_stream"]

COHERENCE_TUMBLER_THRESHOLD = 0.945
MAX_HAT_PLAINTEXT_BYTES = 16 * 1024 * 1024 - 1024  # Leaves room for AEAD tag + envelope margin
_REQUIRED_RECEIPT_KINDS = (
    ReceiptKind.FIELD,
    ReceiptKind.HEART,
    ReceiptKind.CONSCIENCE,
    ReceiptKind.GOVERNANCE,
)


@dataclass(frozen=True, slots=True)
class QuarantineVerdict:
    """Fail-closed quarantine record emitted whenever a tumbler or gate refuses a hat."""

    quarantined: bool
    stage: str
    denial_codes: tuple[str, ...]
    packet_identity: str
    hat_kind: str
    local_development_only: bool = True
    production_release: bool = False

    def public_summary(self) -> dict[str, Any]:
        return {
            "quarantined": self.quarantined,
            "stage": self.stage,
            "denial_codes": list(self.denial_codes),
            "packet_identity": self.packet_identity,
            "hat_kind": self.hat_kind,
            "local_development_only": self.local_development_only,
            "production_release": self.production_release,
        }


@dataclass(frozen=True, slots=True)
class SealedKnowledgeHatEnvelope:
    """Ciphertext-only Russian-Doll envelope; holds zero plaintext bytes."""

    hat_kind: KnowledgeHatKind
    packet_identity: str
    session_identity: str
    purpose: str
    temporal_counter: int
    coherence_gamma: float
    plaintext_size: int
    plaintext_sha256: str
    packet: PlumberPacketV0
    observer_transcript: ObserverTranscriptV0
    sympathetic_identity: SympatheticIdentityV0
    quorum_policy: QuorumPolicyV0
    quorum_permits: tuple[AuthorityPermit, ...]
    manifest: SporeManifest
    hnc_packet_header: Mapping[str, Any]
    twin_rune_seal_commitment: str
    local_development_only: bool = True
    production_release: bool = False

    def public_summary(self) -> dict[str, Any]:
        return {
            "hat_kind": self.hat_kind,
            "packet_identity": self.packet_identity,
            "session_identity": self.session_identity,
            "purpose": self.purpose,
            "temporal_counter": self.temporal_counter,
            "coherence_gamma": self.coherence_gamma,
            "plaintext_size": self.plaintext_size,
            "plaintext_sha256": self.plaintext_sha256,
            "fragment_count": self.manifest.fragment_count,
            "ciphertext_size": self.manifest.ciphertext_size,
            "twin_rune_seal_commitment": self.twin_rune_seal_commitment,
            "packet_commitment": self.packet.packet_commitment,
            "local_development_only": self.local_development_only,
            "production_release": self.production_release,
        }


@dataclass(frozen=True, slots=True)
class UnwrapOutcome:
    """Outcome of attempting to unwrap a Knowledge-Hat inside the local Plumber enclave."""

    ok: bool
    quarantine: QuarantineVerdict | None
    release_receipt: ReleaseExecutionReceipt | None
    enclave_receipt: LocalEnclaveExecutionReceipt | None
    result_commitment: str | None
    local_development_only: bool = True
    production_release: bool = False

    def public_summary(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "quarantine": self.quarantine.public_summary() if self.quarantine else None,
            "release_receipt": self.release_receipt.public_summary() if self.release_receipt else None,
            "enclave_receipt": self.enclave_receipt.public_summary() if self.enclave_receipt else None,
            "result_commitment": self.result_commitment,
            "local_development_only": self.local_development_only,
            "production_release": self.production_release,
        }


def _fixed_decimal(value: float, places: int = 6) -> str:
    """Format float as canonical Plumber fixed decimal (no trailing zeroes or leading +)."""
    text = f"{float(value):.{places}f}".rstrip("0").rstrip(".")
    return "0" if text in {"", "-0"} else text


def _check_three_tumblers(
    *,
    coherence_gamma: float,
    heart_approved: bool,
    conscience_approved: bool,
    temporal_counter: int,
    prev_counter: int,
    balance_status: BalanceStatus | None,
) -> tuple[str, ...]:
    codes: list[str] = []
    # Outer Tumbler (Tumbler 1): strict Gamma > 0.945
    if float(coherence_gamma) <= COHERENCE_TUMBLER_THRESHOLD:
        codes.append("tumbler_1:coherence_not_above_0.945")
    # Middle Tumbler (Tumbler 2): Heart & Conscience NO-VETO + Balance safe
    if not heart_approved:
        codes.append("tumbler_2:heart_veto")
    if not conscience_approved:
        codes.append("tumbler_2:conscience_veto")
    if balance_status is not None:
        law_check = evaluate_temporal_law_compliance(
            balance_status,
            coherence_gamma=coherence_gamma,
            temporal_counter=temporal_counter,
            prev_counter=prev_counter,
            coherence_floor=COHERENCE_TUMBLER_THRESHOLD,
        )
        if not law_check["ok"]:
            codes.extend(f"tumbler_2:{v}" for v in law_check["violations"])
    # Inner Tumbler (Tumbler 3): strict monotonic Now-State T_n
    if int(temporal_counter) <= int(prev_counter):
        codes.append("tumbler_3:temporal_counter_not_monotonic")
    return tuple(sorted(set(codes)))


class KnowledgeHatPlumberSession:
    """Local-development session pinning trust keys, replay state, and enclave policy."""

    def __init__(
        self,
        *,
        session_identity: str = "aureon-knowledge-hat-session-v1",
        allowed_purposes: Sequence[str] = (
            "aureon.plumber.knowledge_hat.lora_hat",
            "aureon.plumber.knowledge_hat.mycelia_snapshot",
            "aureon.plumber.knowledge_hat.ogham_wavepacket_stream",
        ),
        hardware_identity_commitment: str | None = None,
        operator_identity_commitment: str | None = None,
        master_key: bytes | None = None,
        insecure_opt_in: str = INSECURE_OPT_IN_ACK,
    ) -> None:
        self.session_identity = session_identity
        self.allowed_purposes = tuple(allowed_purposes)
        self.master_key = master_key if master_key is not None else os.urandom(32)
        if len(self.master_key) < 32:
            raise ValueError("Plumber master_key must be at least 32 bytes")

        self.hardware_identity_commitment = hardware_identity_commitment or domain_hash(
            "aureon.plumber.hw", {"session": session_identity}
        )
        self.operator_identity_commitment = operator_identity_commitment or domain_hash(
            "aureon.plumber.operator", {"session": session_identity}
        )
        self.policy = QuorumPolicyV0.build()
        self._packet_signer: Ed25519PrivateKey = generate_ed25519_private_key()
        self._receipt_keys: dict[ReceiptKind, Ed25519PrivateKey] = {
            kind: generate_ed25519_private_key() for kind in _REQUIRED_RECEIPT_KINDS
        }
        self._quorum_keys: dict[str, Ed25519PrivateKey] = {
            role: generate_ed25519_private_key() for role in self.policy.required_roles
        }
        self.trust_policy = PacketTrustPolicy.build(
            packet_signer_public_keys=(ed25519_public_key_hex(self._packet_signer),),
            receipt_authorities={
                str(kind): {
                    "authority_id": f"{kind}-authority",
                    "public_key": ed25519_public_key_hex(key),
                }
                for kind, key in self._receipt_keys.items()
            },
            quorum_authorities={
                role: {
                    "authority_id": f"{role}-authority",
                    "public_key": ed25519_public_key_hex(key),
                }
                for role, key in self._quorum_keys.items()
            },
            expected_hardware_identity_commitment=self.hardware_identity_commitment,
            expected_operator_identity_commitment=self.operator_identity_commitment,
        )
        self.replay_guard = PacketReplayGuard()
        self.enclave = LocalDevelopmentEnclave(
            allowed_purposes=self.allowed_purposes,
            insecure_opt_in=insecure_opt_in,
        )
        self.engine = LocalReleaseEngine(
            trust_policy=self.trust_policy,
            required_quorum_policy_commitment=self.policy.policy_commitment,
            replay_guard=self.replay_guard,
            enclave=self.enclave,
        )
        self._prev_counter: int = 0
        self._prev_state_commitment: str = domain_hash(
            "aureon.plumber.genesis", {"session": session_identity}
        )

    def seal_knowledge_hat(
        self,
        payload_bytes: bytes,
        *,
        hat_kind: KnowledgeHatKind,
        packet_identity: str,
        coherence_gamma: float,
        temporal_counter: int,
        now: datetime,
        heart_approved: bool = True,
        conscience_approved: bool = True,
        balance_status: BalanceStatus | None = None,
        fragment_size: int = 65536,
        ttl_seconds: int = 600,
    ) -> tuple[SealedKnowledgeHatEnvelope, tuple[SporeFragment, ...]] | QuarantineVerdict:
        """Seal a Knowledge-Hat payload into order-independent encrypted Plumber spores."""
        if not isinstance(payload_bytes, (bytes, bytearray)) or not payload_bytes:
            return QuarantineVerdict(
                quarantined=True,
                stage="payload_validation",
                denial_codes=("payload_empty_or_invalid",),
                packet_identity=packet_identity,
                hat_kind=hat_kind,
            )
        raw = bytes(payload_bytes)
        now = now.replace(microsecond=0)
        if len(raw) > MAX_HAT_PLAINTEXT_BYTES:
            return QuarantineVerdict(
                quarantined=True,
                stage="payload_size_limit",
                denial_codes=("payload_exceeds_spore_limit_16mib",),
                packet_identity=packet_identity,
                hat_kind=hat_kind,
            )

        purpose = f"aureon.plumber.knowledge_hat.{hat_kind}"
        if purpose not in self.allowed_purposes:
            return QuarantineVerdict(
                quarantined=True,
                stage="purpose_policy",
                denial_codes=("purpose_not_allowed",),
                packet_identity=packet_identity,
                hat_kind=hat_kind,
            )

        tumbler_denials = _check_three_tumblers(
            coherence_gamma=coherence_gamma,
            heart_approved=heart_approved,
            conscience_approved=conscience_approved,
            temporal_counter=temporal_counter,
            prev_counter=self._prev_counter,
            balance_status=balance_status,
        )
        if tumbler_denials:
            return QuarantineVerdict(
                quarantined=True,
                stage="twin_rune_tumblers",
                denial_codes=tumbler_denials,
                packet_identity=packet_identity,
                hat_kind=hat_kind,
            )

        nonce = os.urandom(12)
        hnc_packet = build_hnc_quantum_packet(
            raw,
            self.master_key,
            purpose=purpose,
            nonce=nonce,
        )
        ciphertext = b64url_decode(hnc_packet["ciphertext_b64"], max_bytes=MAX_SPORE_CIPHERTEXT_BYTES)
        binding = bind_hnc_packet(hnc_packet)
        source = build_source_identity_from_hnc_packet(hnc_packet)

        challenge = sha256_hex(os.urandom(32))
        nonce_commitment = sha256_hex(nonce)
        runtime_meas = domain_hash(
            "aureon.plumber.runtime",
            {"hat_kind": hat_kind, "counter": int(temporal_counter), "size": len(raw)},
        )
        field_receipt_comm = domain_hash(
            "aureon.plumber.field_state",
            {"gamma": _fixed_decimal(coherence_gamma), "counter": int(temporal_counter)},
        )
        transition_comm = domain_hash(
            "aureon.plumber.transition",
            {"prev": self._prev_state_commitment, "payload": sha256_hex(raw)},
        )

        observer = ObserverTranscriptV0.build(
            packet_identity=packet_identity,
            session_identity=self.session_identity,
            purpose_commitment=binding.purpose_commitment,
            challenge_commitment=challenge,
            canonical_hnc_values={"coherence": _fixed_decimal(coherence_gamma)},
            trajectory_commitments=(transition_comm,),
            coherence=_fixed_decimal(coherence_gamma),
            consciousness_proxy=None,
            symbolic_life=True,
            hnc_parameters={"lambda": "0.25", "tumbler_floor": _fixed_decimal(COHERENCE_TUMBLER_THRESHOLD)},
            rock_commitments=(),
            active_mode="stable",
            active_plateau="layer01-streaming",
            transition_commitment=transition_comm,
            regime="bounded",
            divergence_score="0.05",
            source_receipt_commitments=(source.provenance_receipt_commitment,),
        )
        temporal = TemporalIdentityV0.build(
            packet_identity=packet_identity,
            session_identity=self.session_identity,
            previous_state_commitment=self._prev_state_commitment,
            nonce_commitment=nonce_commitment,
            counter=int(temporal_counter),
            field_receipt_commitment=field_receipt_comm,
            observer_receipt_commitment=observer.transcript_commitment,
            runtime_measurement_commitment=runtime_meas,
            issued_at=now,
            expires_at=now + timedelta(seconds=int(ttl_seconds)),
        )
        rune = TwinRuneSealV0.build(
            source_identity_commitment=source.identity_commitment,
            observer_transcript_commitment=observer.transcript_commitment,
            temporal_identity_commitment=temporal.temporal_commitment,
            purpose_commitment=binding.purpose_commitment,
            challenge_commitment=challenge,
        )
        sympathetic = SympatheticIdentityV0.build(
            source_identity_commitment=source.identity_commitment,
            hardware_identity_commitment=self.hardware_identity_commitment,
            operator_identity_commitment=self.operator_identity_commitment,
            temporal_identity_commitment=temporal.temporal_commitment,
            observer_identity_commitment=observer.transcript_commitment,
            purpose_commitment=binding.purpose_commitment,
            policy_commitment=self.policy.policy_commitment,
        )

        receipts = {
            kind: SignedReceipt.issue(
                kind=kind,
                packet_identity=packet_identity,
                session_identity=self.session_identity,
                purpose_commitment=observer.purpose_commitment,
                source_identity_commitment=source.identity_commitment,
                temporal_identity_commitment=temporal.temporal_commitment,
                observer_transcript_commitment=observer.transcript_commitment,
                policy_commitment=self.policy.policy_commitment,
                runtime_measurement_commitment=temporal.runtime_measurement_commitment,
                verdict=ReceiptVerdict.APPROVED,
                issued_at=now,
                expires_at=now + timedelta(seconds=int(ttl_seconds)),
                signer_id=f"{kind}-authority",
                private_key=self._receipt_keys[kind],
            )
            for kind in _REQUIRED_RECEIPT_KINDS
        }
        permits = tuple(
            AuthorityPermit.issue(
                role=role,
                authority_id=f"{role}-authority",
                packet_identity=packet_identity,
                session_identity=self.session_identity,
                purpose_commitment=binding.purpose_commitment,
                policy_commitment=self.policy.policy_commitment,
                wrapped_share_commitment=domain_hash(
                    "aureon.plumber.share",
                    {"role": role, "packet": packet_identity, "counter": int(temporal_counter)},
                ),
                issued_at=now,
                expires_at=now + timedelta(seconds=int(ttl_seconds)),
                private_key=self._quorum_keys[role],
            )
            for role in self.policy.required_roles
        )

        manifest, fragments = fragment_ciphertext(
            ciphertext,
            packet_identity=packet_identity,
            stream_identity=f"{hat_kind}-stream",
            temporal_epoch=int(temporal_counter),
            route_id="aureon-plumber-local-route",
            challenge_commitment=challenge,
            expires_at=now + timedelta(seconds=int(ttl_seconds)),
            fragment_size=max(16, int(fragment_size)),
        )
        packet = PlumberPacketV0.build(
            packet_identity=packet_identity,
            source_identity=source.to_dict(),
            temporal_identity=temporal.to_dict(),
            requested_purpose=purpose,
            hnc_observer_challenge=challenge,
            canonical_field_receipt=receipts[ReceiptKind.FIELD].to_dict(),
            observer_transcript_commitment=observer.transcript_commitment,
            twin_rune_seal=rune.to_dict(),
            sympathetic_identity_commitment=sympathetic.identity_commitment,
            heart_receipt=receipts[ReceiptKind.HEART].to_dict(),
            conscience_receipt=receipts[ReceiptKind.CONSCIENCE].to_dict(),
            governance_receipt=receipts[ReceiptKind.GOVERNANCE].to_dict(),
            quorum_policy=self.policy.to_dict(),
            encrypted_payload=binding.to_dict(),
            spore_manifest=manifest.to_dict(),
        )
        signed_packet = add_packet_signature(packet, self._packet_signer)

        # Register the temporal anchor for this counter chain strictly before inspection
        self.replay_guard.register_temporal_anchor(
            temporal.session_identity,
            expected_previous_state_commitment=temporal.previous_state_commitment,
            minimum_counter=temporal.counter - 1,
            expected_field_receipt_commitment=temporal.field_receipt_commitment,
            expected_runtime_measurement_commitment=temporal.runtime_measurement_commitment,
        )
        self._prev_counter = int(temporal_counter)
        self._prev_state_commitment = signed_packet.packet_commitment

        # Store HNC packet header WITHOUT ciphertext so unwrap MUST prove spore reassembly
        hnc_header = {k: v for k, v in hnc_packet.items() if k != "ciphertext_b64"}
        envelope = SealedKnowledgeHatEnvelope(
            hat_kind=hat_kind,
            packet_identity=packet_identity,
            session_identity=self.session_identity,
            purpose=purpose,
            temporal_counter=int(temporal_counter),
            coherence_gamma=float(coherence_gamma),
            plaintext_size=len(raw),
            plaintext_sha256=sha256_hex(raw),
            packet=signed_packet,
            observer_transcript=observer,
            sympathetic_identity=sympathetic,
            quorum_policy=self.policy,
            quorum_permits=permits,
            manifest=manifest,
            hnc_packet_header=hnc_header,
            twin_rune_seal_commitment=rune.seal_commitment,
        )
        return envelope, fragments

    def unwrap_knowledge_hat(
        self,
        envelope: SealedKnowledgeHatEnvelope,
        fragments: Sequence[SporeFragment],
        *,
        processor_id: str,
        consumer: Callable[[bytes], dict[str, str] | str],
        now: datetime,
        override_permits: Sequence[AuthorityPermit] | None = None,
    ) -> UnwrapOutcome:
        """Reassemble order-independent spores, enforce 4-gate Plumber exit law, run consumer inside enclave.

        Never returns raw decrypted bytes. Any tamper, missing fragment, replay, low coherence,
        or missing quorum triggers a fail-closed `QuarantineVerdict`.
        """
        if envelope.coherence_gamma <= COHERENCE_TUMBLER_THRESHOLD:
            return UnwrapOutcome(
                ok=False,
                quarantine=QuarantineVerdict(
                    quarantined=True,
                    stage="tumbler_1_coherence",
                    denial_codes=("coherence_not_above_0.945",),
                    packet_identity=envelope.packet_identity,
                    hat_kind=envelope.hat_kind,
                ),
                release_receipt=None,
                enclave_receipt=None,
                result_commitment=None,
            )

        try:
            now = now.replace(microsecond=0)
            ciphertext = reassemble_ciphertext(envelope.manifest, fragments, now=now)
        except SchemaError as exc:
            return UnwrapOutcome(
                ok=False,
                quarantine=QuarantineVerdict(
                    quarantined=True,
                    stage="spore_reassembly",
                    denial_codes=(str(exc.code),),
                    packet_identity=envelope.packet_identity,
                    hat_kind=envelope.hat_kind,
                ),
                release_receipt=None,
                enclave_receipt=None,
                result_commitment=None,
            )

        hnc_packet = dict(envelope.hnc_packet_header)
        hnc_packet["ciphertext_b64"] = b64url_encode(ciphertext)

        permits = override_permits if override_permits is not None else envelope.quorum_permits
        inspection = self.engine.inspect_packet(
            envelope.packet,
            hnc_packet,
            observer_transcript=envelope.observer_transcript,
            sympathetic_identity=envelope.sympathetic_identity,
            quorum_permits=permits,
            now=now,
        )
        if inspection.disposition is not PacketDisposition.VALID:
            return UnwrapOutcome(
                ok=False,
                quarantine=QuarantineVerdict(
                    quarantined=True,
                    stage="packet_inspection",
                    denial_codes=tuple(str(c) for c in inspection.denial_codes),
                    packet_identity=envelope.packet_identity,
                    hat_kind=envelope.hat_kind,
                ),
                release_receipt=None,
                enclave_receipt=None,
                result_commitment=None,
            )

        gate = self.engine.issue_gate(inspection)

        captured_commitment: list[str] = []

        def _enclave_processor(view: memoryview) -> LocalComputationResult:
            plaintext = view.tobytes()
            outcome = consumer(plaintext)
            if isinstance(outcome, dict):
                ev_map = {
                    str(k): (
                        str(v)
                        if isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)
                        else sha256_hex(f"{k}={v}".encode("utf-8"))
                    )
                    for k, v in outcome.items()
                }
                res_comm = domain_hash("aureon.plumber.hat_outcome", ev_map)
            else:
                res_comm = sha256_hex(str(outcome).encode("utf-8"))
                ev_map = {"outcome_sha256": res_comm}
            captured_commitment.append(res_comm)
            return LocalComputationResult(
                outcome_code="knowledge_hat_loaded",
                result_commitment=res_comm,
                evidence_commitments=ev_map,
            )

        rel_receipt, enc_receipt = self.engine.execute(
            inspection,
            gate,
            hnc_packet,
            master_key=self.master_key,
            expected_purpose=envelope.purpose,
            processor_id=processor_id,
            processor=_enclave_processor,
            now=now,
        )
        if rel_receipt.disposition is not ReleaseDisposition.COMPLETED_LOCAL:
            return UnwrapOutcome(
                ok=False,
                quarantine=QuarantineVerdict(
                    quarantined=True,
                    stage="release_execution",
                    denial_codes=tuple(str(c) for c in rel_receipt.denial_codes),
                    packet_identity=envelope.packet_identity,
                    hat_kind=envelope.hat_kind,
                ),
                release_receipt=rel_receipt,
                enclave_receipt=enc_receipt,
                result_commitment=None,
            )
        return UnwrapOutcome(
            ok=True,
            quarantine=None,
            release_receipt=rel_receipt,
            enclave_receipt=enc_receipt,
            result_commitment=captured_commitment[0] if captured_commitment else None,
        )


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


__all__ = [
    "COHERENCE_TUMBLER_THRESHOLD",
    "KnowledgeHatKind",
    "KnowledgeHatPlumberSession",
    "MAX_HAT_PLAINTEXT_BYTES",
    "QuarantineVerdict",
    "SealedKnowledgeHatEnvelope",
    "UnwrapOutcome",
    "digest_bytes",
]
