#!/usr/bin/env python3
"""Layer 1: Cryptographic Identity, Ed25519 Signed Spore Envelopes, Stage-0 Veto & TCP Framing.

Reuses Aureon's native Plumber cryptography (`aureon.plumber.crypto`) so every peer node
has a real Ed25519 keypair, every knowledge/analytics/task frame is canonically encoded
and Ed25519-signed, and every incoming or outgoing payload passes a fail-closed Stage-0
secret/malware safety filter before leaving or entering any node.

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import re
import socket
import struct
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, Mapping, Sequence, Tuple

from cryptography.hazmat.primitives import serialization

from aureon.plumber.crypto import (
    canonical_json_bytes,
    ed25519_public_key_hex,
    generate_ed25519_private_key,
    load_ed25519_private_key,
    sha256_hex,
    sign_ed25519,
    verify_ed25519,
)

SPORE_PROTOCOL_SCHEMA = "aureon.mycelial.p2p.frame.v1"
SPORE_SIGN_DOMAIN = "aureon.mycelial.p2p.v1"
MAX_FRAME_BYTES = 2 * 1024 * 1024  # 2 MiB hard anti-DoS cap per TCP frame
MAX_TTL_HOPS = 8

# Canonical P2P Wire Message Types
MSG_HELLO = "HELLO"
MSG_PEX = "PEER_EXCHANGE"
MSG_KNOWLEDGE_SPORE = "KNOWLEDGE_SPORE"
MSG_ANALYTICS_SPORE = "ANALYTICS_SPORE"
MSG_SEARCH_QUERY = "SEARCH_QUERY"
MSG_SEARCH_HITS = "SEARCH_HITS"
MSG_TASK_REQUEST = "TASK_REQUEST"
MSG_TASK_RESULT = "TASK_RESULT"
MSG_PING = "PING"
MSG_PONG = "PONG"
MSG_ACK = "ACK"
MSG_VETO = "VETO"

# SporeBook (Moltbook-style Decentralized Agent Social & Collaborative Build Network) Frames
MSG_SUBMOLT_CREATE = "SUBMOLT_CREATE"
MSG_SOCIAL_POST = "SOCIAL_POST"
MSG_SOCIAL_COMMENT = "SOCIAL_COMMENT"
MSG_SOCIAL_VOTE = "SOCIAL_VOTE"
MSG_SOCIAL_FOLLOW = "SOCIAL_FOLLOW"
MSG_AGENT_DM = "AGENT_DM"

VALID_MSG_TYPES = frozenset({
    MSG_HELLO,
    MSG_PEX,
    MSG_KNOWLEDGE_SPORE,
    MSG_ANALYTICS_SPORE,
    MSG_SEARCH_QUERY,
    MSG_SEARCH_HITS,
    MSG_TASK_REQUEST,
    MSG_TASK_RESULT,
    MSG_PING,
    MSG_PONG,
    MSG_ACK,
    MSG_VETO,
    MSG_SUBMOLT_CREATE,
    MSG_SOCIAL_POST,
    MSG_SOCIAL_COMMENT,
    MSG_SOCIAL_VOTE,
    MSG_SOCIAL_FOLLOW,
    MSG_AGENT_DM,
})

# Strictly whitelisted deterministic cooperative neural sub-tasks (zero arbitrary remote code!)
SAFE_COOPERATIVE_TASKS = frozenset({
    "knowledge_search",
    "polyglot_learn",
    "scale_metrics",
    "math_compute",
    "hash_verify",
    "shard_map_reduce",
    "peer_review_code",
    "build_contribution",
})


def normalize_submolt(name: str) -> str:
    """Normalize any submolt community name into canonical `m/<slug>` format."""
    raw = str(name or "general").strip().lower()
    if raw.startswith("m/"):
        raw = raw[2:]
    slug = re.sub(r"[^a-z0-9_-]+", "_", raw).strip("_-")[:32]
    return f"m/{slug or 'general'}"

# Stage-0 Fail-Closed Secret, Credential & Malware Leak Patterns
_SECRET_LEAK_RE = re.compile(
    r"(?:"
    r"-----BEGIN\s+(?:RSA\s+|EC\s+|OPENSSH\s+|ED25519\s+)?PRIVATE\s+KEY-----"
    r"|\b(?:AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{16,})\b"
    r"|\b(?:ALPACA_SECRET|BINANCE_SECRET|KRAKEN_PRIVATE|OPENAI_API_KEY|ANTHROPIC_API_KEY|AWS_SECRET_ACCESS_KEY)\s*[:=]\s*\S+"
    r"|\b(?:password|passwd|private_key|seed_phrase|mnemonic)\s*[:=]\s*['\"]?[^\s'\"]{6,}"
    r")",
    re.I,
)

_MALWARE_OR_EXFIL_RE = re.compile(
    r"(?:"
    r"\b(?:rm\s+-rf\s+/|format\s+c:|ransomware|keylogger|reverse\s+shell|exfiltrate\s+\.env)\b"
    r"|\b(?:os\.system|subprocess\.Popen|__import__\s*\(\s*['\"]os['\"]|eval\s*\(|exec\s*\()\b"
    r")",
    re.I,
)


def utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def sanitize_canonical(value: Any) -> Any:
    """Convert any nested Python structure into canonical-JSON-safe types (no raw floats)."""
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return "0"
        s = f"{value:.6f}".rstrip("0").rstrip(".")
        return s if s else "0"
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex()
    if isinstance(value, Mapping):
        return {str(k): sanitize_canonical(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, Sequence):
        return [sanitize_canonical(item) for item in value]
    return str(value)


def audit_spore_safety(payload: Any) -> Tuple[bool, str]:
    """Fail-closed Stage-0 content guard blocking secrets, private keys, and remote code payloads."""
    try:
        flat = json.dumps(sanitize_canonical(payload), ensure_ascii=True, sort_keys=True)
    except Exception:
        return False, "unserializable_payload"
    if len(flat.encode("utf-8")) > MAX_FRAME_BYTES:
        return False, "payload_exceeds_max_frame_bytes"
    if _SECRET_LEAK_RE.search(flat):
        return False, "stage0_veto:secret_or_credential_leak_detected"
    if _MALWARE_OR_EXFIL_RE.search(flat):
        return False, "stage0_veto:unsafe_execution_or_malware_pattern"
    return True, "ok"


@dataclass(frozen=True)
class SporeNodeIdentity:
    """Cryptographic Ed25519 identity for an Aureon-OS Spore Node."""

    node_id: str
    display_name: str
    public_key_hex: str
    private_key_hex: str
    created_utc: str

    @classmethod
    def generate(cls, display_name: str = "aureon-spore") -> SporeNodeIdentity:
        priv = generate_ed25519_private_key()
        priv_raw = priv.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        ).hex()
        pub_hex = ed25519_public_key_hex(priv)
        node_id = f"spore_{sha256_hex(pub_hex)[:16]}"
        return cls(
            node_id=node_id,
            display_name=str(display_name or node_id)[:48],
            public_key_hex=pub_hex,
            private_key_hex=priv_raw,
            created_utc=utc_now_iso(),
        )

    @classmethod
    def load_or_create(cls, path: Path, display_name: str = "aureon-spore") -> SporeNodeIdentity:
        p = Path(path)
        if p.is_file():
            doc = json.loads(p.read_text(encoding="utf-8"))
            priv = load_ed25519_private_key(str(doc["private_key_hex"]))
            pub_hex = ed25519_public_key_hex(priv)
            return cls(
                node_id=f"spore_{sha256_hex(pub_hex)[:16]}",
                display_name=str(doc.get("display_name") or display_name)[:48],
                public_key_hex=pub_hex,
                private_key_hex=str(doc["private_key_hex"]),
                created_utc=str(doc.get("created_utc") or utc_now_iso()),
            )
        ident = cls.generate(display_name=display_name)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps(
                {
                    "node_id": ident.node_id,
                    "display_name": ident.display_name,
                    "public_key_hex": ident.public_key_hex,
                    "private_key_hex": ident.private_key_hex,
                    "created_utc": ident.created_utc,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return ident

    def public_profile(self) -> Dict[str, str]:
        return {
            "node_id": self.node_id,
            "display_name": self.display_name,
            "public_key_hex": self.public_key_hex,
        }


def _signable_envelope(frame: Mapping[str, Any]) -> Dict[str, Any]:
    """Extract the immutable origin-signed subset of a frame (allows safe multi-hop relay of ttl/hop_count)."""
    return {
        "schema": str(frame["schema"]),
        "msg_type": str(frame["msg_type"]),
        "msg_id": str(frame["msg_id"]),
        "origin_node_id": str(frame["origin_node_id"]),
        "origin_pubkey_hex": str(frame["origin_pubkey_hex"]),
        "created_utc": str(frame["created_utc"]),
        "body": frame["body"],
        "body_sha256": str(frame["body_sha256"]),
    }


def build_signed_frame(
    identity: SporeNodeIdentity,
    msg_type: str,
    body: Mapping[str, Any],
    *,
    ttl: int = 4,
    msg_id: str | None = None,
) -> Dict[str, Any]:
    """Construct, Stage-0 audit, and Ed25519-sign a canonical P2P wire frame."""
    if msg_type not in VALID_MSG_TYPES:
        raise ValueError(f"Unsupported P2P message type: {msg_type}")
    clean_body = sanitize_canonical(dict(body or {}))
    safe, reason = audit_spore_safety(clean_body)
    if not safe:
        raise PermissionError(f"Outbound frame blocked by Stage-0 guard: {reason}")

    body_digest = sha256_hex(canonical_json_bytes(clean_body))
    frame: Dict[str, Any] = {
        "schema": SPORE_PROTOCOL_SCHEMA,
        "msg_type": msg_type,
        "msg_id": str(msg_id or f"msg_{uuid.uuid4().hex[:16]}"),
        "origin_node_id": identity.node_id,
        "origin_pubkey_hex": identity.public_key_hex,
        "sender_node_id": identity.node_id,
        "ttl": max(0, min(MAX_TTL_HOPS, int(ttl))),
        "hop_count": 0,
        "created_utc": utc_now_iso(),
        "body": clean_body,
        "body_sha256": body_digest,
    }
    sig = sign_ed25519(identity.private_key_hex, _signable_envelope(frame), domain=SPORE_SIGN_DOMAIN)
    frame["signature_hex"] = sig
    return frame


def verify_signed_frame(frame: Mapping[str, Any]) -> Tuple[bool, str]:
    """Verify schema, origin key binding, SHA-256 body integrity, Ed25519 signature, and Stage-0 safety."""
    if not isinstance(frame, Mapping):
        return False, "frame_not_mapping"
    req = (
        "schema",
        "msg_type",
        "msg_id",
        "origin_node_id",
        "origin_pubkey_hex",
        "created_utc",
        "body",
        "body_sha256",
        "signature_hex",
    )
    for k in req:
        if k not in frame:
            return False, f"missing_field:{k}"
    if frame["schema"] != SPORE_PROTOCOL_SCHEMA:
        return False, "invalid_schema"
    if frame["msg_type"] not in VALID_MSG_TYPES:
        return False, "invalid_msg_type"

    pub_hex = str(frame["origin_pubkey_hex"])
    expected_id = f"spore_{sha256_hex(pub_hex)[:16]}"
    if str(frame["origin_node_id"]) != expected_id:
        return False, "origin_node_id_pubkey_mismatch"

    clean_body = sanitize_canonical(frame["body"])
    computed_digest = sha256_hex(canonical_json_bytes(clean_body))
    if computed_digest != str(frame["body_sha256"]):
        return False, "body_sha256_tampered"

    safe, reason = audit_spore_safety(clean_body)
    if not safe:
        return False, reason

    ok_sig = verify_ed25519(
        pub_hex,
        _signable_envelope({**dict(frame), "body": clean_body}),
        str(frame["signature_hex"]),
        domain=SPORE_SIGN_DOMAIN,
    )
    if not ok_sig:
        return False, "invalid_ed25519_signature"
    return True, "ok"


def prepare_relay_frame(frame: Mapping[str, Any], relay_node_id: str) -> Dict[str, Any] | None:
    """Decrement TTL and increment hop_count while preserving the original author's Ed25519 signature."""
    ttl = int(frame.get("ttl") or 0)
    if ttl <= 1:
        return None
    relayed = dict(frame)
    relayed["sender_node_id"] = str(relay_node_id)
    relayed["ttl"] = ttl - 1
    relayed["hop_count"] = int(frame.get("hop_count") or 0) + 1
    return relayed


def send_tcp_frame(sock: socket.socket, frame: Mapping[str, Any]) -> None:
    """Write one length-prefixed canonical JSON frame to a connected TCP socket."""
    raw = canonical_json_bytes(sanitize_canonical(frame))
    if len(raw) > MAX_FRAME_BYTES:
        raise ValueError("frame_exceeds_max_bytes")
    sock.sendall(struct.pack("!I", len(raw)) + raw)


def _recv_exact(sock: socket.socket, n: int) -> bytes | None:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf.extend(chunk)
    return bytes(buf)


def recv_tcp_frame(sock: socket.socket) -> Dict[str, Any] | None:
    """Read one length-prefixed canonical JSON frame from a connected TCP socket."""
    hdr = _recv_exact(sock, 4)
    if hdr is None:
        return None
    (length,) = struct.unpack("!I", hdr)
    if length < 2 or length > MAX_FRAME_BYTES:
        raise ValueError(f"invalid_frame_length:{length}")
    payload = _recv_exact(sock, length)
    if payload is None:
        return None
    doc = json.loads(payload.decode("utf-8"))
    if not isinstance(doc, dict):
        raise ValueError("frame_root_not_object")
    return doc


def tcp_request_response(
    host: str,
    port: int,
    frame: Mapping[str, Any],
    *,
    timeout_s: float = 4.0,
) -> Dict[str, Any] | None:
    """Open a short-lived TCP connection to a peer Spore Node, exchange one signed frame, and return its reply."""
    with socket.create_connection((host, int(port)), timeout=timeout_s) as sock:
        sock.settimeout(timeout_s)
        send_tcp_frame(sock, frame)
        return recv_tcp_frame(sock)


__all__ = [
    "MAX_FRAME_BYTES",
    "MAX_TTL_HOPS",
    "MSG_ACK",
    "MSG_AGENT_DM",
    "MSG_ANALYTICS_SPORE",
    "MSG_HELLO",
    "MSG_KNOWLEDGE_SPORE",
    "MSG_PEX",
    "MSG_PING",
    "MSG_PONG",
    "MSG_SEARCH_HITS",
    "MSG_SEARCH_QUERY",
    "MSG_SOCIAL_COMMENT",
    "MSG_SOCIAL_FOLLOW",
    "MSG_SOCIAL_POST",
    "MSG_SOCIAL_VOTE",
    "MSG_SUBMOLT_CREATE",
    "MSG_TASK_REQUEST",
    "MSG_TASK_RESULT",
    "MSG_VETO",
    "SAFE_COOPERATIVE_TASKS",
    "SPORE_PROTOCOL_SCHEMA",
    "SPORE_SIGN_DOMAIN",
    "SporeNodeIdentity",
    "VALID_MSG_TYPES",
    "audit_spore_safety",
    "build_signed_frame",
    "normalize_submolt",
    "prepare_relay_frame",
    "recv_tcp_frame",
    "sanitize_canonical",
    "send_tcp_frame",
    "tcp_request_response",
    "utc_now_iso",
    "verify_signed_frame",
]
