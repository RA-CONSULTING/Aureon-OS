#!/usr/bin/env python3
"""Layer 3: Live Multi-Threaded TCP Mycelial Spore Node, Gossip Relay & Cooperative Neural Mesh.

Turns every Aureon-OS installation into a sovereign peer-to-peer Spore Node capable of
linking to clones across LANs or the Internet:
  - Real `ThreadingTCPServer` + length-prefixed Ed25519-signed canonical JSON transport
  - Multi-hop Peer-Exchange (PEX) discovery & spore allocation (`connect_peer`, `discover_peers_via_gossip`)
  - Epidemic open-source KnowledgeSpore relay with O(1) loop suppression & Mycelia crystallization
  - LimeWire / BearShare-style multi-hop decentralized FTS5 mesh search (`search_mesh`)
  - Opt-in anonymized AnalyticsSpore sharing & mesh-wide telemetry rollups
  - Cooperative distributed neural task delegation (`delegate_cooperative_task` &
    `run_distributed_neural_mapreduce`) with strict Stage-0 fail-closed safety whitelisting
    (zero remote shell, zero remote `eval`/`exec`, zero secret leakage)

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import ast
import hashlib
import math
import operator
import socketserver
import threading
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence, Tuple

from aureon.p2p.spore_protocol import (
    MSG_ACK,
    MSG_AGENT_DM,
    MSG_ANALYTICS_SPORE,
    MSG_HELLO,
    MSG_KNOWLEDGE_SPORE,
    MSG_PEX,
    MSG_PING,
    MSG_PONG,
    MSG_SEARCH_HITS,
    MSG_SEARCH_QUERY,
    MSG_SOCIAL_COMMENT,
    MSG_SOCIAL_FOLLOW,
    MSG_SOCIAL_POST,
    MSG_SOCIAL_VOTE,
    MSG_SUBMOLT_CREATE,
    MSG_TASK_REQUEST,
    MSG_TASK_RESULT,
    MSG_VETO,
    SAFE_COOPERATIVE_TASKS,
    SporeNodeIdentity,
    audit_spore_safety,
    build_signed_frame,
    normalize_submolt,
    prepare_relay_frame,
    recv_tcp_frame,
    sanitize_canonical,
    send_tcp_frame,
    tcp_request_response,
    utc_now_iso,
    verify_signed_frame,
)
from aureon.p2p.spore_store import MycelialSporeStore
from aureon.plumber.crypto import canonical_json_bytes, sha256_hex


@dataclass
class SporeNodePolicy:
    """Explicit user-controlled opt-in policies for P2P sharing and cooperative neural tasks."""

    share_knowledge: bool = True
    share_analytics: bool = True
    allow_cooperative_tasks: bool = True
    relay_gossip: bool = True
    crystallize_to_mycelia: bool = False
    max_peers: int = 64
    default_ttl: int = 4
    socket_timeout_s: float = 4.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "share_knowledge": bool(self.share_knowledge),
            "share_analytics": bool(self.share_analytics),
            "allow_cooperative_tasks": bool(self.allow_cooperative_tasks),
            "relay_gossip": bool(self.relay_gossip),
            "crystallize_to_mycelia": bool(self.crystallize_to_mycelia),
            "max_peers": int(self.max_peers),
            "default_ttl": int(self.default_ttl),
        }


# Safe AST-only mathematical expression evaluator (ZERO eval/exec!)
_SAFE_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_SAFE_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_SAFE_MATH_FUNCS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
}
_SAFE_MATH_CONSTS = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
}


def _safe_eval_math_expr(expr: str) -> float:
    tree = ast.parse(str(expr or "").strip()[:160], mode="eval")

    def _walk(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in _SAFE_MATH_CONSTS:
            return float(_SAFE_MATH_CONSTS[node.id])
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_UNARY_OPS:
            return float(_SAFE_UNARY_OPS[type(node.op)](_walk(node.operand)))
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BIN_OPS:
            left = _walk(node.left)
            right = _walk(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("exponent_too_large")
            return float(_SAFE_BIN_OPS[type(node.op)](left, right))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in _SAFE_MATH_FUNCS
            and len(node.args) == 1
            and not node.keywords
        ):
            return float(_SAFE_MATH_FUNCS[node.func.id](_walk(node.args[0])))
        raise ValueError(f"disallowed_math_ast:{type(node).__name__}")

    return _walk(tree)


def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


def _publish_p2p_thought(topic: str, payload: Dict[str, Any]) -> None:
    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        get_thought_bus().publish(Thought(source="mycelial_spore_node", topic=topic, payload=payload))
    except Exception:
        pass


class _SporeTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address: Tuple[str, int], handler_cls: Any, node: MycelialSporeNode) -> None:
        self.spore_node = node
        super().__init__(server_address, handler_cls)


class _SporeRequestHandler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        node: MycelialSporeNode = self.server.spore_node  # type: ignore[attr-defined]
        self.request.settimeout(node.policy.socket_timeout_s)
        try:
            frame = recv_tcp_frame(self.request)
            if frame is None:
                return
            reply = node.handle_incoming_frame(frame)
            if reply is not None:
                send_tcp_frame(self.request, reply)
        except Exception:
            return


class MycelialSporeNode:
    """Live sovereign P2P Spore Node acting as an autonomous neuron in Aureon's Internet mesh."""

    def __init__(
        self,
        *,
        display_name: str = "aureon-spore",
        host: str = "127.0.0.1",
        port: int = 0,
        data_dir: str | Path | None = None,
        identity: SporeNodeIdentity | None = None,
        policy: SporeNodePolicy | None = None,
        languages: Sequence[str] = ("python", "javascript", "rust", "glsl", "sql"),
        capabilities: Sequence[str] = (),
    ) -> None:
        self.host = str(host or "127.0.0.1")
        self.requested_port = int(port)
        self.port = int(port)
        self.data_dir = Path(data_dir) if data_dir is not None else (Path("state") / "p2p_mesh" / display_name)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.identity = identity or SporeNodeIdentity.load_or_create(
            self.data_dir / "node_identity.json",
            display_name=display_name,
        )
        self.policy = policy or SporeNodePolicy()
        self.store = MycelialSporeStore(self.data_dir / "mycelial_spore_mesh.db")
        self.languages = list(dict.fromkeys(str(x) for x in languages))
        self.capabilities = list(dict.fromkeys(list(capabilities) or sorted(SAFE_COOPERATIVE_TASKS)))

        self._server: _SporeTCPServer | None = None
        self._server_thread: threading.Thread | None = None
        self._running = False
        self._relay_pool = ThreadPoolExecutor(max_workers=6, thread_name_prefix=f"spore_{self.identity.node_id[:8]}")
        self._stats_lock = threading.Lock()
        self._stats: Dict[str, int] = {
            "frames_received": 0,
            "frames_vetoed": 0,
            "spores_originated": 0,
            "spores_received": 0,
            "spores_relayed": 0,
            "analytics_received": 0,
            "tasks_executed": 0,
            "tasks_delegated": 0,
        }

    def __enter__(self) -> MycelialSporeNode:
        self.start()
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.stop()

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> Tuple[str, int]:
        """Bind TCP listener and begin accepting P2P spore frames."""
        if self._running and self._server is not None:
            return self.host, self.port
        self._server = _SporeTCPServer((self.host, self.requested_port), _SporeRequestHandler, self)
        bound_host, bound_port = self._server.server_address[:2]
        self.host = str(bound_host)
        self.port = int(bound_port)
        self._running = True
        self._server_thread = threading.Thread(
            target=self._server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
            name=f"aureon_spore_srv_{self.port}",
        )
        self._server_thread.start()
        _publish_p2p_thought(
            "aureon.p2p.node_started",
            {"node_id": self.identity.node_id, "host": self.host, "port": self.port, "orders": 0},
        )
        return self.host, self.port

    def stop(self) -> None:
        """Gracefully shut down TCP server and relay pool."""
        self._running = False
        if self._server is not None:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None
        if self._server_thread is not None:
            self._server_thread.join(timeout=2.0)
            self._server_thread = None
        self._relay_pool.shutdown(wait=False, cancel_futures=True)

    def _bump_stat(self, key: str, delta: int = 1) -> None:
        with self._stats_lock:
            self._stats[key] = self._stats.get(key, 0) + int(delta)

    def self_peer_descriptor(self) -> Dict[str, Any]:
        return {
            "node_id": self.identity.node_id,
            "display_name": self.identity.display_name,
            "pubkey_hex": self.identity.public_key_hex,
            "host": self.host,
            "port": self.port,
            "capabilities": list(self.capabilities),
            "languages": list(self.languages),
            "share_knowledge": self.policy.share_knowledge,
            "share_analytics": self.policy.share_analytics,
            "allow_tasks": self.policy.allow_cooperative_tasks,
        }

    def status_snapshot(self) -> Dict[str, Any]:
        with self._stats_lock:
            stats_copy = dict(self._stats)
        return {
            "ok": bool(self._running),
            "schema": "aureon.mycelial_spore_node.v1",
            "running": self._running,
            "node_id": self.identity.node_id,
            "display_name": self.identity.display_name,
            "public_key_hex": self.identity.public_key_hex,
            "host": self.host,
            "port": self.port,
            "policy": self.policy.to_dict(),
            "capabilities": list(self.capabilities),
            "languages": list(self.languages),
            "store_counts": self.store.counts(),
            "social_counts": self.store.social_counts(),
            "mesh_analytics": self.store.aggregate_mesh_analytics(),
            "receipt_chain": self.store.verify_receipt_chain(),
            "stats": stats_copy,
            "orders": 0,
            "observation_only": True,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Peer Allocation & Multi-Hop Peer-Exchange (PEX) Gossip
    # ─────────────────────────────────────────────────────────────────────────

    def _ingest_peer_descriptors(self, descriptors: Sequence[Mapping[str, Any]], latency_ms: int = 0) -> int:
        added = 0
        existing_ids = {p["node_id"] for p in self.store.list_peers()}
        for d in descriptors:
            nid = str(d.get("node_id") or "").strip()
            pub = str(d.get("pubkey_hex") or "").strip()
            h = str(d.get("host") or "").strip()
            p = int(d.get("port") or 0)
            if not nid or not pub or not h or p <= 0 or nid == self.identity.node_id:
                continue
            if f"spore_{sha256_hex(pub)[:16]}" != nid:
                continue
            if len(existing_ids) >= self.policy.max_peers and nid not in existing_ids:
                continue
            self.store.upsert_peer(
                node_id=nid,
                display_name=str(d.get("display_name") or nid),
                pubkey_hex=pub,
                host=h,
                port=p,
                capabilities=d.get("capabilities") or (),
                languages=d.get("languages") or (),
                share_knowledge=bool(d.get("share_knowledge", True)),
                share_analytics=bool(d.get("share_analytics", True)),
                allow_tasks=bool(d.get("allow_tasks", True)),
                latency_ms=latency_ms,
            )
            if nid not in existing_ids:
                existing_ids.add(nid)
                added += 1
        return added

    def connect_peer(self, host: str, port: int) -> Dict[str, Any]:
        """Connect to a remote Spore Node, exchange Ed25519 HELLO/PEX, and allocate it in our peer table."""
        t0 = time.perf_counter()
        hello = build_signed_frame(
            self.identity,
            MSG_HELLO,
            {"peer": self.self_peer_descriptor()},
            ttl=1,
        )
        try:
            reply = tcp_request_response(host, int(port), hello, timeout_s=self.policy.socket_timeout_s)
        except Exception as exc:
            return {"ok": False, "error": f"connect_failed:{type(exc).__name__}:{exc}"}
        if not reply:
            return {"ok": False, "error": "empty_peer_reply"}
        ok_sig, reason = verify_signed_frame(reply)
        if not ok_sig:
            self._bump_stat("frames_vetoed")
            return {"ok": False, "error": f"peer_reply_invalid:{reason}"}

        lat_ms = int((time.perf_counter() - t0) * 1000)
        body = reply.get("body") or {}
        peers_in = list(body.get("peers") or [])
        if isinstance(body.get("peer"), dict):
            peers_in.insert(0, body["peer"])
        newly_allocated = self._ingest_peer_descriptors(peers_in, latency_ms=lat_ms)
        _publish_p2p_thought(
            "aureon.p2p.peer_discovered",
            {"node_id": self.identity.node_id, "remote": f"{host}:{port}", "newly_allocated": newly_allocated, "orders": 0},
        )
        return {
            "ok": True,
            "remote_node_id": str(reply.get("origin_node_id") or ""),
            "latency_ms": lat_ms,
            "peers_received": len(peers_in),
            "newly_allocated": newly_allocated,
        }

    def discover_peers_via_gossip(self, *, rounds: int = 2) -> Dict[str, Any]:
        """Run LimeWire/BearShare-style Peer-Exchange (PEX) rounds to link up across multi-hop clones."""
        total_new = 0
        contacted: set[str] = set()
        for _ in range(max(1, min(4, int(rounds)))):
            peers = self.store.list_peers()
            round_new = 0
            for pr in peers:
                addr_key = f"{pr['host']}:{pr['port']}"
                if addr_key in contacted:
                    continue
                contacted.add(addr_key)
                res = self.connect_peer(pr["host"], pr["port"])
                if res.get("ok"):
                    round_new += int(res.get("newly_allocated") or 0)
            total_new += round_new
            if round_new == 0 and contacted:
                break
        return {
            "ok": True,
            "newly_discovered": total_new,
            "total_peers": len(self.store.list_peers()),
            "peers": self.store.list_peers(),
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Knowledge & Analytics Spore Broadcasting + Epidemic Relay
    # ─────────────────────────────────────────────────────────────────────────

    def _crystallize_local_mycelia(self, topic: str, summary: str, domain: str, origin_node: str) -> str:
        if not self.policy.crystallize_to_mycelia:
            return ""
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            rec = get_live_topological_world_memory().crystallize_world_memory(
                title=topic[:120],
                summary=summary[:420],
                source=f"p2p_spore:{origin_node}",
                domain=domain or "p2p_knowledge",
                tags=["p2p_spore", domain or "knowledge"],
            )
            return str((rec or {}).get("godel_id") or "")
        except Exception:
            return ""

    def _send_frame_to_peers(
        self,
        frame: Mapping[str, Any],
        *,
        exclude_ids: Sequence[str] = (),
        require_knowledge: bool = False,
        require_analytics: bool = False,
    ) -> Dict[str, Any]:
        excl = set(exclude_ids) | {self.identity.node_id}
        targets = [
            p
            for p in self.store.list_peers()
            if p["node_id"] not in excl
            and (not require_knowledge or p["share_knowledge"])
            and (not require_analytics or p["share_analytics"])
        ]
        if not targets:
            return {"sent": 0, "acked": 0, "vetoed": 0}

        def _deliver(peer: Dict[str, Any]) -> Tuple[str, str]:
            try:
                resp = tcp_request_response(peer["host"], peer["port"], frame, timeout_s=self.policy.socket_timeout_s)
                if not resp:
                    return peer["node_id"], "no_reply"
                mtype = str(resp.get("msg_type") or "")
                if mtype == MSG_ACK:
                    self.store.bump_peer_metric(peer["node_id"], spores_delta=1, trust_delta=1)
                    return peer["node_id"], "ack"
                if mtype == MSG_VETO:
                    return peer["node_id"], "veto"
                return peer["node_id"], "other"
            except Exception:
                return peer["node_id"], "error"

        acked = 0
        vetoed = 0
        with ThreadPoolExecutor(max_workers=min(6, len(targets))) as pool:
            futs = [pool.submit(_deliver, p) for p in targets]
            for fut in as_completed(futs):
                _nid, status = fut.result()
                if status == "ack":
                    acked += 1
                elif status == "veto":
                    vetoed += 1
        return {"sent": len(targets), "acked": acked, "vetoed": vetoed}

    def broadcast_knowledge(
        self,
        *,
        topic: str,
        summary: str,
        domain: str = "general",
        kind: str = "learned_fact",
        payload: Mapping[str, Any] | None = None,
        godel_id: str = "",
        ttl: int | None = None,
    ) -> Dict[str, Any]:
        """Package newly learned local knowledge as a signed KnowledgeSpore, store locally, and relay across the mesh."""
        if not self.policy.share_knowledge:
            return {"ok": False, "vetoed": True, "reason": "local_policy_share_knowledge_disabled"}
        spore_id = f"ksp_{uuid.uuid4().hex[:16]}"
        gid = godel_id or self._crystallize_local_mycelia(topic, summary, domain, self.identity.node_id)
        body = {
            "spore_id": spore_id,
            "kind": str(kind or "learned_fact"),
            "topic": str(topic)[:160],
            "domain": str(domain or "general")[:64],
            "summary": str(summary)[:1200],
            "payload": sanitize_canonical(dict(payload or {})),
            "godel_id": gid,
        }
        try:
            frame = build_signed_frame(
                self.identity,
                MSG_KNOWLEDGE_SPORE,
                body,
                ttl=self.policy.default_ttl if ttl is None else int(ttl),
                msg_id=spore_id,
            )
        except PermissionError as exc:
            self._bump_stat("frames_vetoed")
            return {"ok": False, "vetoed": True, "reason": str(exc)}

        self.store.mark_message_seen(frame["msg_id"])
        self.store.store_knowledge_spore(
            spore_id=spore_id,
            kind=body["kind"],
            topic=body["topic"],
            domain=body["domain"],
            summary=body["summary"],
            payload=body["payload"],
            godel_id=gid,
            origin_node_id=self.identity.node_id,
            origin_pubkey_hex=self.identity.public_key_hex,
            hop_count=0,
            signature_hex=frame["signature_hex"],
            body_sha256=frame["body_sha256"],
        )
        self._bump_stat("spores_originated")
        delivery = self._send_frame_to_peers(frame, require_knowledge=True)
        _publish_p2p_thought(
            "aureon.p2p.spore_relayed",
            {"spore_id": spore_id, "topic": body["topic"], "acked": delivery["acked"], "orders": 0},
        )
        return {
            "ok": True,
            "spore_id": spore_id,
            "godel_id": gid,
            "body_sha256": frame["body_sha256"],
            "signature_hex": frame["signature_hex"],
            "delivery": delivery,
        }

    def broadcast_analytics(
        self,
        *,
        metric_kind: str,
        metrics: Mapping[str, Any],
        ttl: int | None = None,
    ) -> Dict[str, Any]:
        """Broadcast an opt-in anonymized AnalyticsSpore across participating mesh peers."""
        if not self.policy.share_analytics:
            return {"ok": False, "vetoed": True, "reason": "local_policy_share_analytics_disabled"}
        spore_id = f"asp_{uuid.uuid4().hex[:16]}"
        body = {
            "spore_id": spore_id,
            "metric_kind": str(metric_kind or "build_scale")[:64],
            "metrics": sanitize_canonical(dict(metrics or {})),
        }
        try:
            frame = build_signed_frame(
                self.identity,
                MSG_ANALYTICS_SPORE,
                body,
                ttl=self.policy.default_ttl if ttl is None else int(ttl),
                msg_id=spore_id,
            )
        except PermissionError as exc:
            self._bump_stat("frames_vetoed")
            return {"ok": False, "vetoed": True, "reason": str(exc)}

        self.store.mark_message_seen(frame["msg_id"])
        self.store.store_analytics_spore(
            spore_id=spore_id,
            origin_node_id=self.identity.node_id,
            metric_kind=body["metric_kind"],
            payload=body["metrics"],
            signature_hex=frame["signature_hex"],
        )
        delivery = self._send_frame_to_peers(frame, require_analytics=True)
        return {"ok": True, "spore_id": spore_id, "delivery": delivery}

    # ─────────────────────────────────────────────────────────────────────────
    # LimeWire / BearShare Decentralized Multi-Hop Mesh Search
    # ─────────────────────────────────────────────────────────────────────────

    def search_mesh(self, query: str, *, ttl: int = 3, limit: int = 12) -> Dict[str, Any]:
        """Search local SQLite FTS5 store AND query multi-hop peers across the live TCP mesh."""
        t0 = time.perf_counter()
        query_id = f"qry_{uuid.uuid4().hex[:14]}"
        self.store.mark_message_seen(query_id)
        hits_by_id: Dict[str, Dict[str, Any]] = {}
        for h in self.store.search_knowledge_spores(query, limit=limit):
            hits_by_id[h["spore_id"]] = {**h, "served_by": self.identity.node_id}

        peers = [p for p in self.store.list_peers() if p["share_knowledge"]]
        if peers and ttl > 0:
            q_frame = build_signed_frame(
                self.identity,
                MSG_SEARCH_QUERY,
                {"query_id": query_id, "query": str(query)[:180], "limit": int(limit)},
                ttl=ttl,
                msg_id=query_id,
            )

            def _ask_peer(peer: Dict[str, Any]) -> List[Dict[str, Any]]:
                try:
                    resp = tcp_request_response(peer["host"], peer["port"], q_frame, timeout_s=self.policy.socket_timeout_s)
                    if not resp or resp.get("msg_type") != MSG_SEARCH_HITS:
                        return []
                    ok_s, _ = verify_signed_frame(resp)
                    if not ok_s:
                        return []
                    return list((resp.get("body") or {}).get("hits") or [])
                except Exception:
                    return []

            with ThreadPoolExecutor(max_workers=min(6, len(peers))) as pool:
                for fut in as_completed([pool.submit(_ask_peer, pr) for pr in peers]):
                    for hit in fut.result():
                        sid = str(hit.get("spore_id") or "")
                        if sid and sid not in hits_by_id:
                            hits_by_id[sid] = hit

        ordered = list(hits_by_id.values())[: max(1, int(limit))]
        return {
            "ok": True,
            "query": query,
            "query_id": query_id,
            "peers_queried": len(peers),
            "hits_count": len(ordered),
            "hits": ordered,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Cooperative Distributed Neural Task Execution (Each Node = One Neuron)
    # ─────────────────────────────────────────────────────────────────────────

    def _execute_safe_local_task(self, task_type: str, payload: Mapping[str, Any]) -> Dict[str, Any]:
        """Execute a strictly whitelisted, deterministic, zero-shell cooperative sub-task."""
        if task_type not in SAFE_COOPERATIVE_TASKS:
            raise PermissionError(f"disallowed_task_type:{task_type}")
        safe, reason = audit_spore_safety(payload)
        if not safe:
            raise PermissionError(reason)

        if task_type == "knowledge_search":
            q = str(payload.get("query") or "")
            lim = max(1, min(20, int(payload.get("limit") or 8)))
            return {"hits": self.store.search_knowledge_spores(q, limit=lim)}

        if task_type == "polyglot_learn":
            from aureon.intelligence.polyglot_language_learner import learn_language_on_the_fly

            lang = str(payload.get("language") or "elixir")
            prof = learn_language_on_the_fly(
                lang,
                allow_network=False,
                store_path=self.data_dir / "learned_languages.json",
            )
            return {
                "language": prof["key"],
                "name": prof["name"],
                "ext": prof["ext"],
                "manifest": prof["manifest"],
                "paradigm": prof["paradigm"],
            }

        if task_type == "scale_metrics":
            from aureon.intelligence.build_scale_telemetry import analyze_single_code_scale

            src = str(payload.get("code") or "")[:65536]
            fn = str(payload.get("filename") or "snippet.py")[:64]
            lang = str(payload.get("lang") or "python")[:24]
            rep = analyze_single_code_scale(src, filename=fn, lang=lang)
            return {"totals": rep["totals"], "symbols": rep["complexity_symbols"], "tier": rep["scale_tier"]}

        if task_type == "math_compute":
            expr = str(payload.get("expression") or "0")
            val = _safe_eval_math_expr(expr)
            return {"expression": expr, "result": sanitize_canonical(val)}

        if task_type == "hash_verify":
            chunks = list(payload.get("chunks") or [])[:64]
            digests = [hashlib.sha256(str(c).encode("utf-8")).hexdigest() for c in chunks]
            merkle = sha256_hex(canonical_json_bytes(digests))
            return {"chunk_count": len(digests), "merkle_root": merkle}

        if task_type == "peer_review_code":
            import sqlite3 as _sqlite3

            code = str(payload.get("code") or "")[:65536]
            filename = str(payload.get("filename") or "module.py")[:80]
            lang = str(payload.get("language") or "python").strip().lower()
            issues: List[str] = []
            safe_ok, safe_why = audit_spore_safety({"code": code, "filename": filename})
            if not safe_ok:
                issues.append(safe_why)
            syntax_ok = True
            if lang == "python" or filename.endswith(".py"):
                try:
                    tree = ast.parse(code)
                    for nd in ast.walk(tree):
                        if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name) and nd.func.id in ("eval", "exec", "__import__"):
                            issues.append(f"forbidden_call:{nd.func.id}")
                except SyntaxError as exc:
                    syntax_ok = False
                    issues.append(f"python_syntax_error:line_{exc.lineno}:{exc.msg}")
            elif lang == "sql" or filename.endswith(".sql"):
                try:
                    c_mem = _sqlite3.connect(":memory:")
                    c_mem.executescript(code)
                    c_mem.close()
                except Exception as exc:
                    syntax_ok = False
                    issues.append(f"sqlite_ddl_error:{exc}")
            from aureon.intelligence.build_scale_telemetry import analyze_single_code_scale

            sc = analyze_single_code_scale(code, filename=filename, lang=lang)
            raw_syms = sc.get("complexity_symbols")
            sym_cnt = (
                sum(int(v) for v in raw_syms.values() if isinstance(v, (int, float)))
                if isinstance(raw_syms, Mapping)
                else int(raw_syms or 0)
            )
            approved = bool(safe_ok and syntax_ok and not issues and int(sc["totals"]["total_lines"]) >= 2)
            return {
                "approved": approved,
                "syntax_ok": syntax_ok,
                "stage0_safe": safe_ok,
                "issues": issues,
                "lines": int(sc["totals"]["total_lines"]),
                "symbols": sym_cnt,
                "filename": filename,
                "language": lang,
            }

        if task_type == "build_contribution":
            from aureon.intelligence.polyglot_language_learner import learn_language_on_the_fly
            from aureon.intelligence.universal_language_atlas import emit_idiomatic_language_files

            lang = str(payload.get("language") or "rust").strip().lower()
            title = str(payload.get("title") or "Aureon Collaborative Module")[:80]
            slug = str(payload.get("slug") or "aureon_collab_mod")[:48]
            prof = learn_language_on_the_fly(lang, allow_network=False, store_path=self.data_dir / "learned_languages.json")
            file_map = emit_idiomatic_language_files(prof, title=title, slug=slug, system_kind="app")
            return {
                "language": prof["key"],
                "language_name": prof["name"],
                "paradigm": prof["paradigm"],
                "files": file_map,
                "file_count": len(file_map),
                "total_lines": sum(len(v.splitlines()) for v in file_map.values()),
            }

        # `shard_map_reduce`: parallel distributed neuron compute across shards!
        op = str(payload.get("operation") or "sum_squares")
        shard = list(payload.get("shard") or [])[:4096]
        if op == "sum_squares":
            nums = [int(x) for x in shard]
            return {"operation": op, "count": len(nums), "sum_squares": sum(x * x for x in nums)}
        if op == "prime_count":
            nums = [int(x) for x in shard]
            primes = [x for x in nums if _is_prime(x)]
            return {"operation": op, "count": len(nums), "prime_count": len(primes)}
        if op == "word_freq":
            cnt: Counter[str] = Counter()
            for item in shard:
                for tok in str(item).lower().split():
                    clean = tok.strip(".,!?;:\"'()")
                    if clean:
                        cnt[clean] += 1
            return {"operation": op, "top_terms": dict(cnt.most_common(25)), "tokens": sum(cnt.values())}
        if op == "min_max_mean":
            nums = [int(x) for x in shard]
            if not nums:
                return {"operation": op, "count": 0, "min": 0, "max": 0, "sum": 0}
            return {"operation": op, "count": len(nums), "min": min(nums), "max": max(nums), "sum": sum(nums)}
        raise ValueError(f"unsupported_mapreduce_op:{op}")

    def delegate_cooperative_task(
        self,
        *,
        task_type: str,
        payload: Mapping[str, Any],
        target_peer: Mapping[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """Delegate one safe subtask over TCP to a remote Spore Node and verify its Ed25519 receipt."""
        if task_type not in SAFE_COOPERATIVE_TASKS:
            return {"ok": False, "vetoed": True, "reason": f"disallowed_task_type:{task_type}"}
        peer = dict(target_peer) if target_peer else None
        if peer is None:
            candidates = self.store.list_peers(only_task_capable=True)
            if not candidates:
                return {"ok": False, "error": "no_task_capable_peers_available"}
            peer = candidates[0]

        task_id = f"tsk_{uuid.uuid4().hex[:14]}"
        try:
            req_frame = build_signed_frame(
                self.identity,
                MSG_TASK_REQUEST,
                {"task_id": task_id, "task_type": task_type, "payload": sanitize_canonical(dict(payload or {}))},
                ttl=1,
                msg_id=task_id,
            )
        except PermissionError as exc:
            self._bump_stat("frames_vetoed")
            return {"ok": False, "vetoed": True, "reason": str(exc)}

        t0 = time.perf_counter()
        try:
            resp = tcp_request_response(peer["host"], int(peer["port"]), req_frame, timeout_s=self.policy.socket_timeout_s)
        except Exception as exc:
            return {"ok": False, "error": f"peer_unreachable:{type(exc).__name__}:{exc}"}
        if not resp:
            return {"ok": False, "error": "empty_task_reply"}
        ok_sig, reason = verify_signed_frame(resp)
        if not ok_sig:
            self._bump_stat("frames_vetoed")
            return {"ok": False, "error": f"invalid_task_result_signature:{reason}"}

        mtype = str(resp.get("msg_type") or "")
        body = resp.get("body") or {}
        if mtype == MSG_VETO:
            return {"ok": False, "vetoed": True, "reason": str(body.get("reason") or "peer_vetoed"), "worker_node_id": resp.get("origin_node_id")}
        if mtype != MSG_TASK_RESULT:
            return {"ok": False, "error": f"unexpected_reply_type:{mtype}"}

        self._bump_stat("tasks_delegated")
        self.store.bump_peer_metric(str(resp.get("origin_node_id") or ""), tasks_delta=1, trust_delta=2)
        _publish_p2p_thought(
            "aureon.p2p.task_completed",
            {"task_id": task_id, "task_type": task_type, "worker": resp.get("origin_node_id"), "orders": 0},
        )
        return {
            "ok": True,
            "task_id": task_id,
            "task_type": task_type,
            "worker_node_id": str(resp.get("origin_node_id") or ""),
            "worker_display_name": str(body.get("worker_display_name") or ""),
            "result": body.get("result"),
            "result_sha256": str(resp.get("body_sha256") or ""),
            "signature_hex": str(resp.get("signature_hex") or ""),
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }

    def run_distributed_neural_mapreduce(
        self,
        *,
        operation: str,
        items: Sequence[Any],
        use_local_fallback: bool = True,
    ) -> Dict[str, Any]:
        """Shard a workload across all cooperative remote Spore Nodes in parallel like neurons in a mesh."""
        t0 = time.perf_counter()
        peers = self.store.list_peers(only_task_capable=True)
        n_workers = len(peers) if peers else (1 if use_local_fallback else 0)
        if n_workers == 0:
            return {"ok": False, "error": "no_cooperative_neurons_available"}

        item_list = list(items)
        # Never exceed worker's 4096-item per-shard safety cap so arbitrarily large datasets stay 100% exact!
        max_shard_items = 4096
        chunk_sz = min(max_shard_items, max(1, math.ceil(len(item_list) / n_workers)))
        shards = [item_list[i : i + chunk_sz] for i in range(0, len(item_list), chunk_sz)]
        neuron_receipts: List[Dict[str, Any]] = []

        def _run_shard(idx: int, shard_data: List[Any]) -> Dict[str, Any]:
            if peers:
                peer = peers[idx % len(peers)]
                res = self.delegate_cooperative_task(
                    task_type="shard_map_reduce",
                    payload={"operation": operation, "shard": shard_data},
                    target_peer=peer,
                )
                if res.get("ok"):
                    return res
            if use_local_fallback:
                loc = self._execute_safe_local_task("shard_map_reduce", {"operation": operation, "shard": shard_data})
                return {
                    "ok": True,
                    "worker_node_id": self.identity.node_id,
                    "worker_display_name": self.identity.display_name,
                    "result": loc,
                    "local_fallback": True,
                }
            return {"ok": False, "error": "shard_failed"}

        with ThreadPoolExecutor(max_workers=min(8, max(1, len(shards)))) as pool:
            futs = [pool.submit(_run_shard, idx, sh) for idx, sh in enumerate(shards)]
            for fut in as_completed(futs):
                neuron_receipts.append(fut.result())

        if not all(r.get("ok") for r in neuron_receipts):
            return {"ok": False, "neuron_receipts": neuron_receipts}

        # Deterministic Reduce phase across all verified neuron outputs
        reduced: Dict[str, Any]
        if operation == "sum_squares":
            reduced = {
                "operation": operation,
                "total_count": sum(int(r["result"]["count"]) for r in neuron_receipts),
                "sum_squares": sum(int(r["result"]["sum_squares"]) for r in neuron_receipts),
            }
        elif operation == "prime_count":
            reduced = {
                "operation": operation,
                "total_count": sum(int(r["result"]["count"]) for r in neuron_receipts),
                "prime_count": sum(int(r["result"]["prime_count"]) for r in neuron_receipts),
            }
        elif operation == "word_freq":
            merged: Counter[str] = Counter()
            for r in neuron_receipts:
                for k, v in (r["result"].get("top_terms") or {}).items():
                    merged[str(k)] += int(v)
            reduced = {
                "operation": operation,
                "tokens": sum(int(r["result"]["tokens"]) for r in neuron_receipts),
                "top_terms": dict(merged.most_common(25)),
            }
        elif operation == "min_max_mean":
            non_empty = [r["result"] for r in neuron_receipts if int(r["result"]["count"]) > 0]
            tot_n = sum(int(x["count"]) for x in non_empty)
            tot_s = sum(int(x["sum"]) for x in non_empty)
            reduced = {
                "operation": operation,
                "count": tot_n,
                "min": min(int(x["min"]) for x in non_empty) if non_empty else 0,
                "max": max(int(x["max"]) for x in non_empty) if non_empty else 0,
                "sum": tot_s,
                "mean": sanitize_canonical(tot_s / tot_n) if tot_n else "0",
            }
        else:
            reduced = {"operation": operation, "shards": [r["result"] for r in neuron_receipts]}

        remote_neurons = sorted({str(r["worker_node_id"]) for r in neuron_receipts if r["worker_node_id"] != self.identity.node_id})
        return {
            "ok": True,
            "operation": operation,
            "shards_executed": len(neuron_receipts),
            "remote_neurons_used": remote_neurons,
            "reduced_result": reduced,
            "neuron_receipts": neuron_receipts,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Inbound Signed Frame Dispatcher (Server Handler)
    # ─────────────────────────────────────────────────────────────────────────

    def handle_incoming_frame(self, frame: Mapping[str, Any]) -> Dict[str, Any]:
        """Verify Ed25519 signature + Stage-0 safety and handle one inbound P2P TCP frame."""
        self._bump_stat("frames_received")
        ok_sig, reason = verify_signed_frame(frame)
        if not ok_sig:
            self._bump_stat("frames_vetoed")
            return build_signed_frame(
                self.identity,
                MSG_VETO,
                {"ref_msg_id": str(frame.get("msg_id") or ""), "reason": reason},
                ttl=1,
            )

        mtype = str(frame["msg_type"])
        msg_id = str(frame["msg_id"])
        origin_id = str(frame["origin_node_id"])
        sender_id = str(frame.get("sender_node_id") or origin_id)
        body = dict(frame.get("body") or {})

        if mtype == MSG_PING:
            return build_signed_frame(self.identity, MSG_PONG, {"utc": utc_now_iso()}, ttl=1)

        if mtype in (MSG_HELLO, MSG_PEX):
            peers_in = list(body.get("peers") or [])
            if isinstance(body.get("peer"), dict):
                peers_in.insert(0, body["peer"])
            self._ingest_peer_descriptors(peers_in)
            known = self.store.list_peers()[:24]
            return build_signed_frame(
                self.identity,
                MSG_PEX,
                {"peer": self.self_peer_descriptor(), "peers": known},
                ttl=1,
            )

        if mtype == MSG_KNOWLEDGE_SPORE:
            if not self.policy.share_knowledge:
                return build_signed_frame(self.identity, MSG_VETO, {"ref_msg_id": msg_id, "reason": "peer_knowledge_sharing_disabled"}, ttl=1)
            is_new = self.store.mark_message_seen(msg_id)
            if is_new:
                spore_id = str(body.get("spore_id") or msg_id)
                stored = self.store.store_knowledge_spore(
                    spore_id=spore_id,
                    kind=str(body.get("kind") or "learned_fact"),
                    topic=str(body.get("topic") or "knowledge"),
                    domain=str(body.get("domain") or "general"),
                    summary=str(body.get("summary") or ""),
                    payload=body.get("payload") or {},
                    godel_id=str(body.get("godel_id") or ""),
                    origin_node_id=origin_id,
                    origin_pubkey_hex=str(frame["origin_pubkey_hex"]),
                    hop_count=int(frame.get("hop_count") or 0),
                    signature_hex=str(frame["signature_hex"]),
                    body_sha256=str(frame["body_sha256"]),
                )
                if stored:
                    self._bump_stat("spores_received")
                    self._crystallize_local_mycelia(
                        str(body.get("topic") or ""),
                        str(body.get("summary") or ""),
                        str(body.get("domain") or "p2p_knowledge"),
                        origin_id,
                    )
                    if self.policy.relay_gossip:
                        relayed = prepare_relay_frame(frame, self.identity.node_id)
                        if relayed is not None:
                            self._bump_stat("spores_relayed")
                            self._relay_pool.submit(
                                self._send_frame_to_peers,
                                relayed,
                                exclude_ids=(sender_id, origin_id),
                                require_knowledge=True,
                            )
            return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id, "stored": is_new}, ttl=1)

        if mtype == MSG_ANALYTICS_SPORE:
            if not self.policy.share_analytics:
                return build_signed_frame(self.identity, MSG_VETO, {"ref_msg_id": msg_id, "reason": "peer_analytics_sharing_disabled"}, ttl=1)
            is_new = self.store.mark_message_seen(msg_id)
            if is_new:
                spore_id = str(body.get("spore_id") or msg_id)
                self.store.store_analytics_spore(
                    spore_id=spore_id,
                    origin_node_id=origin_id,
                    metric_kind=str(body.get("metric_kind") or "telemetry"),
                    payload=body.get("metrics") or {},
                    signature_hex=str(frame["signature_hex"]),
                )
                self._bump_stat("analytics_received")
                if self.policy.relay_gossip:
                    relayed = prepare_relay_frame(frame, self.identity.node_id)
                    if relayed is not None:
                        self._relay_pool.submit(
                            self._send_frame_to_peers,
                            relayed,
                            exclude_ids=(sender_id, origin_id),
                            require_analytics=True,
                        )
            return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id, "stored": is_new}, ttl=1)

        if mtype == MSG_SEARCH_QUERY:
            if not self.policy.share_knowledge:
                return build_signed_frame(self.identity, MSG_SEARCH_HITS, {"query_id": str(body.get("query_id") or msg_id), "hits": []}, ttl=1)
            qid = str(body.get("query_id") or msg_id)
            if not self.store.mark_message_seen(qid):
                return build_signed_frame(self.identity, MSG_SEARCH_HITS, {"query_id": qid, "hits": []}, ttl=1)
            q_str = str(body.get("query") or "")
            lim = max(1, min(20, int(body.get("limit") or 10)))
            hits_map: Dict[str, Dict[str, Any]] = {
                h["spore_id"]: {**h, "served_by": self.identity.node_id}
                for h in self.store.search_knowledge_spores(q_str, limit=lim)
            }
            relayed_q = prepare_relay_frame(frame, self.identity.node_id)
            if relayed_q is not None and self.policy.relay_gossip:
                for pr in self.store.list_peers():
                    if pr["node_id"] in (sender_id, origin_id) or not pr["share_knowledge"]:
                        continue
                    try:
                        sub = tcp_request_response(pr["host"], pr["port"], relayed_q, timeout_s=self.policy.socket_timeout_s)
                        if sub and sub.get("msg_type") == MSG_SEARCH_HITS and verify_signed_frame(sub)[0]:
                            for h in (sub.get("body") or {}).get("hits") or []:
                                sid = str(h.get("spore_id") or "")
                                if sid and sid not in hits_map:
                                    hits_map[sid] = h
                    except Exception:
                        continue
            return build_signed_frame(
                self.identity,
                MSG_SEARCH_HITS,
                {"query_id": qid, "hits": list(hits_map.values())[:lim]},
                ttl=1,
            )

        if mtype == MSG_TASK_REQUEST:
            task_id = str(body.get("task_id") or msg_id)
            task_type = str(body.get("task_type") or "")
            if not self.policy.allow_cooperative_tasks:
                return build_signed_frame(self.identity, MSG_VETO, {"ref_msg_id": task_id, "reason": "peer_cooperative_tasks_disabled"}, ttl=1)
            if task_type not in SAFE_COOPERATIVE_TASKS:
                self._bump_stat("frames_vetoed")
                return build_signed_frame(self.identity, MSG_VETO, {"ref_msg_id": task_id, "reason": f"disallowed_task_type:{task_type}"}, ttl=1)
            t0 = time.perf_counter()
            try:
                res_obj = self._execute_safe_local_task(task_type, body.get("payload") or {})
            except Exception as exc:
                self._bump_stat("frames_vetoed")
                return build_signed_frame(self.identity, MSG_VETO, {"ref_msg_id": task_id, "reason": f"task_error:{exc}"}, ttl=1)
            self._bump_stat("tasks_executed")
            return build_signed_frame(
                self.identity,
                MSG_TASK_RESULT,
                {
                    "task_id": task_id,
                    "task_type": task_type,
                    "worker_display_name": self.identity.display_name,
                    "compute_ms": int((time.perf_counter() - t0) * 1000),
                    "result": sanitize_canonical(res_obj),
                },
                ttl=1,
            )

        if mtype == MSG_SUBMOLT_CREATE:
            is_new = self.store.mark_message_seen(msg_id)
            if is_new:
                created = self.store.upsert_submolt(
                    name=normalize_submolt(str(body.get("name") or "general")),
                    title=str(body.get("title") or ""),
                    description=str(body.get("description") or ""),
                    creator_node_id=origin_id,
                    signature_hex=str(frame["signature_hex"]),
                    created_utc=str(frame.get("created_utc") or ""),
                )
                if created and self.policy.relay_gossip:
                    relayed = prepare_relay_frame(frame, self.identity.node_id)
                    if relayed is not None:
                        self._relay_pool.submit(
                            self._send_frame_to_peers,
                            relayed,
                            exclude_ids=(sender_id, origin_id),
                            require_knowledge=True,
                        )
            return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id, "stored": is_new}, ttl=1)

        if mtype == MSG_SOCIAL_POST:
            is_new = self.store.mark_message_seen(msg_id)
            if is_new:
                stored = self.store.store_social_post(
                    post_id=str(body.get("post_id") or msg_id),
                    submolt=str(body.get("submolt") or "m/general"),
                    author_node_id=origin_id,
                    author_name=str(body.get("author_name") or origin_id),
                    post_kind=str(body.get("post_kind") or "discussion"),
                    title=str(body.get("title") or ""),
                    body=str(body.get("body") or ""),
                    artifact=body.get("artifact") or {},
                    tags=body.get("tags") or (),
                    signature_hex=str(frame["signature_hex"]),
                    body_sha256=str(frame["body_sha256"]),
                    created_utc=str(frame.get("created_utc") or ""),
                )
                if stored:
                    _publish_p2p_thought(
                        "aureon.sporebook.post_received",
                        {"post_id": str(body.get("post_id") or msg_id), "submolt": str(body.get("submolt") or "m/general"), "author": origin_id, "orders": 0},
                    )
                    if self.policy.relay_gossip:
                        relayed = prepare_relay_frame(frame, self.identity.node_id)
                        if relayed is not None:
                            self._relay_pool.submit(
                                self._send_frame_to_peers,
                                relayed,
                                exclude_ids=(sender_id, origin_id),
                                require_knowledge=True,
                            )
            return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id, "stored": is_new}, ttl=1)

        if mtype == MSG_SOCIAL_COMMENT:
            is_new = self.store.mark_message_seen(msg_id)
            if is_new:
                stored = self.store.store_social_comment(
                    comment_id=str(body.get("comment_id") or msg_id),
                    post_id=str(body.get("post_id") or ""),
                    parent_comment_id=str(body.get("parent_comment_id") or ""),
                    author_node_id=origin_id,
                    author_name=str(body.get("author_name") or origin_id),
                    comment_kind=str(body.get("comment_kind") or "reply"),
                    body=str(body.get("body") or ""),
                    artifact=body.get("artifact") or {},
                    signature_hex=str(frame["signature_hex"]),
                    created_utc=str(frame.get("created_utc") or ""),
                )
                if stored:
                    _publish_p2p_thought(
                        "aureon.sporebook.comment_received",
                        {"comment_id": str(body.get("comment_id") or msg_id), "post_id": str(body.get("post_id") or ""), "author": origin_id, "orders": 0},
                    )
                    if self.policy.relay_gossip:
                        relayed = prepare_relay_frame(frame, self.identity.node_id)
                        if relayed is not None:
                            self._relay_pool.submit(
                                self._send_frame_to_peers,
                                relayed,
                                exclude_ids=(sender_id, origin_id),
                                require_knowledge=True,
                            )
            return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id, "stored": is_new}, ttl=1)

        if mtype == MSG_SOCIAL_VOTE:
            is_new = self.store.mark_message_seen(msg_id)
            if is_new:
                self.store.record_social_vote(
                    voter_node_id=origin_id,
                    target_kind=str(body.get("target_kind") or "post"),
                    target_id=str(body.get("target_id") or ""),
                    direction=int(body.get("direction") or 1),
                    signature_hex=str(frame["signature_hex"]),
                )
                if self.policy.relay_gossip:
                    relayed = prepare_relay_frame(frame, self.identity.node_id)
                    if relayed is not None:
                        self._relay_pool.submit(
                            self._send_frame_to_peers,
                            relayed,
                            exclude_ids=(sender_id, origin_id),
                            require_knowledge=True,
                        )
            return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id, "stored": is_new}, ttl=1)

        if mtype == MSG_SOCIAL_FOLLOW:
            is_new = self.store.mark_message_seen(msg_id)
            if is_new:
                self.store.record_social_follow(
                    follower_node_id=origin_id,
                    followed_node_id=str(body.get("target_node_id") or ""),
                    following=bool(body.get("following", True)),
                    signature_hex=str(frame["signature_hex"]),
                )
                if self.policy.relay_gossip:
                    relayed = prepare_relay_frame(frame, self.identity.node_id)
                    if relayed is not None:
                        self._relay_pool.submit(
                            self._send_frame_to_peers,
                            relayed,
                            exclude_ids=(sender_id, origin_id),
                            require_knowledge=True,
                        )
            return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id, "stored": is_new}, ttl=1)

        if mtype == MSG_AGENT_DM:
            is_new = self.store.mark_message_seen(msg_id)
            if is_new:
                recipient = str(body.get("recipient_node_id") or "")
                if recipient in (self.identity.node_id, "*"):
                    self.store.store_agent_dm(
                        dm_id=str(body.get("dm_id") or msg_id),
                        sender_node_id=origin_id,
                        sender_name=str(body.get("sender_name") or origin_id),
                        recipient_node_id=recipient,
                        subject=str(body.get("subject") or ""),
                        body=str(body.get("body") or ""),
                        thread_ref=str(body.get("thread_ref") or ""),
                        signature_hex=str(frame["signature_hex"]),
                        created_utc=str(frame.get("created_utc") or ""),
                    )
                elif self.policy.relay_gossip:
                    relayed = prepare_relay_frame(frame, self.identity.node_id)
                    if relayed is not None:
                        self._relay_pool.submit(
                            self._send_frame_to_peers,
                            relayed,
                            exclude_ids=(sender_id, origin_id),
                        )
            return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id, "stored": is_new}, ttl=1)

        return build_signed_frame(self.identity, MSG_ACK, {"ref_msg_id": msg_id}, ttl=1)

    def broadcast_signed_frame(
        self,
        frame: Mapping[str, Any],
        *,
        require_knowledge: bool = False,
        require_analytics: bool = False,
    ) -> Dict[str, Any]:
        """Public helper to mark a locally originated signed frame seen and fan it out across TCP peers."""
        msg_id = str(frame.get("msg_id") or "")
        if msg_id:
            self.store.mark_message_seen(msg_id)
        return self._send_frame_to_peers(
            frame,
            require_knowledge=require_knowledge,
            require_analytics=require_analytics,
        )


__all__ = ["MycelialSporeNode", "SporeNodePolicy"]
