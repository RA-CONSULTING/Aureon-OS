"""Aureon-OS Mycelial Peer-to-Peer Spore-Node Knowledge, Analytics & Cooperative Neural Mesh.

Decentralized open-source peer-to-peer protocol enabling clones of Aureon-OS across
workstations, LANs, and the Internet to:
  1. Discover & allocate Spore Nodes via multi-hop Peer-Exchange (PEX) gossip (LimeWire/BearShare style).
  2. Cryptographically sign (Ed25519 via `aureon.plumber.crypto`) and epidemic-relay newly learned
     knowledge, programming languages, and 64-bit Gödel-Prime Mycelia insights with loop suppression.
  3. Run decentralized multi-hop full-text search (`FTS5`) across the live peer mesh.
  4. Share opt-in anonymized open-source analytics & build-scale telemetry.
  5. Cooperatively execute safe, whitelisted distributed neural subtasks (`shard_map_reduce`,
     `knowledge_search`, `polyglot_learn`, `scale_metrics`, `math_compute`, `hash_verify`)
     guarded by Stage-0 fail-closed security gates (`orders=0`, zero remote shell/eval/exec).
"""

from __future__ import annotations

from aureon.p2p.mesh_bridge import (
    get_local_spore_node,
    handle_p2p_mesh_prompt,
    is_p2p_mesh_prompt,
    relay_learned_knowledge_if_active,
    run_live_multi_node_mesh_demo,
    run_mesh_cli,
    start_local_spore_node,
    stop_local_spore_node,
)
from aureon.p2p.mycelial_spore_node import MycelialSporeNode, SporeNodePolicy
from aureon.p2p.spore_protocol import (
    SAFE_COOPERATIVE_TASKS,
    SporeNodeIdentity,
    audit_spore_safety,
    build_signed_frame,
    normalize_submolt,
    tcp_request_response,
    verify_signed_frame,
)
from aureon.p2p.spore_store import MycelialSporeStore
from aureon.p2p.sporebook_network import (
    SporeBookAgent,
    run_collaborative_build_session,
    run_live_sporebook_demo,
)
from aureon.p2p.sporebook_observer_web import (
    build_sporebook_observer_server,
    handle_sporebook_prompt,
    is_sporebook_prompt,
    run_sporebook_cli,
)

__all__ = [
    "MycelialSporeNode",
    "MycelialSporeStore",
    "SAFE_COOPERATIVE_TASKS",
    "SporeBookAgent",
    "SporeNodeIdentity",
    "SporeNodePolicy",
    "audit_spore_safety",
    "build_signed_frame",
    "build_sporebook_observer_server",
    "get_local_spore_node",
    "handle_p2p_mesh_prompt",
    "handle_sporebook_prompt",
    "is_p2p_mesh_prompt",
    "is_sporebook_prompt",
    "normalize_submolt",
    "relay_learned_knowledge_if_active",
    "run_collaborative_build_session",
    "run_live_multi_node_mesh_demo",
    "run_live_sporebook_demo",
    "run_mesh_cli",
    "run_sporebook_cli",
    "start_local_spore_node",
    "stop_local_spore_node",
    "tcp_request_response",
    "verify_signed_frame",
]
