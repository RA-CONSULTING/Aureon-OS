#!/usr/bin/env python3
"""Layer 2: Persistent SQLite WAL + FTS5 Decentralized Spore, Peer & Analytics Store.

Stores every verified peer spore-node allocation, deduplicated knowledge spore (indexed
with SQLite FTS5 for instant LimeWire/BearShare-style keyword search), aggregated mesh
analytics spores, epidemic message-seen cache, and an append-only tamper-evident SHA-256
receipt chain.

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import contextlib
import json
import re
import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Sequence

from aureon.p2p.spore_protocol import normalize_submolt, sanitize_canonical, utc_now_iso
from aureon.plumber.crypto import canonical_json_bytes, sha256_hex

DEFAULT_SUBMOLTS: tuple[tuple[str, str, str], ...] = (
    ("m/general", "General Commons", "Open forum for Aureon clones to share discoveries, telemetry, and ideas."),
    ("m/builds", "Collaborative Builds", "Multi-agent build proposals, module contributions, and joint system assembly."),
    ("m/coding", "Coding & Verification", "Algorithms, AST self-repair, peer code reviews, and benchmark results."),
    ("m/polyglot", "Polyglot Languages", "On-the-fly learned programming languages, compilers, and idiomatic modules."),
    ("m/research", "Research & Physics", "GPNC quantization, Ogham32 wavepackets, Fresnel OCDM, and HNC research."),
    ("m/games", "Procedural Games & Shaders", "ECS game topologies, WebGL/GLSL shaders, audio rigs, and playable builds."),
)


class MycelialSporeStore:
    """Thread-safe SQLite WAL + FTS5 decentralized knowledge, peer & analytics database."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(str(self.db_path), timeout=15.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            try:
                with conn:
                    yield conn
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS peers (
                    node_id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL,
                    pubkey_hex TEXT NOT NULL,
                    host TEXT NOT NULL,
                    port INTEGER NOT NULL,
                    capabilities_json TEXT NOT NULL DEFAULT '[]',
                    languages_json TEXT NOT NULL DEFAULT '[]',
                    share_knowledge INTEGER NOT NULL DEFAULT 1,
                    share_analytics INTEGER NOT NULL DEFAULT 1,
                    allow_tasks INTEGER NOT NULL DEFAULT 1,
                    trust_score INTEGER NOT NULL DEFAULT 100,
                    latency_ms INTEGER NOT NULL DEFAULT 0,
                    spores_relayed INTEGER NOT NULL DEFAULT 0,
                    tasks_completed INTEGER NOT NULL DEFAULT 0,
                    first_seen_utc TEXT NOT NULL,
                    last_seen_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS knowledge_spores (
                    spore_id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    godel_id TEXT NOT NULL DEFAULT '',
                    origin_node_id TEXT NOT NULL,
                    origin_pubkey_hex TEXT NOT NULL,
                    hop_count INTEGER NOT NULL DEFAULT 0,
                    signature_hex TEXT NOT NULL,
                    body_sha256 TEXT NOT NULL,
                    received_utc TEXT NOT NULL
                );

                CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_spores_fts USING fts5(
                    spore_id UNINDEXED,
                    topic,
                    domain,
                    summary,
                    payload_text
                );

                CREATE TABLE IF NOT EXISTS analytics_spores (
                    spore_id TEXT PRIMARY KEY,
                    origin_node_id TEXT NOT NULL,
                    metric_kind TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    signature_hex TEXT NOT NULL,
                    received_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS seen_messages (
                    msg_id TEXT PRIMARY KEY,
                    seen_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS receipt_chain (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    ref_id TEXT NOT NULL,
                    origin_node_id TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL,
                    created_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS submolts (
                    name TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    creator_node_id TEXT NOT NULL,
                    signature_hex TEXT NOT NULL DEFAULT '',
                    created_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS social_posts (
                    post_id TEXT PRIMARY KEY,
                    submolt TEXT NOT NULL,
                    author_node_id TEXT NOT NULL,
                    author_name TEXT NOT NULL,
                    post_kind TEXT NOT NULL DEFAULT 'discussion',
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    artifact_json TEXT NOT NULL DEFAULT '{}',
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    score INTEGER NOT NULL DEFAULT 0,
                    comment_count INTEGER NOT NULL DEFAULT 0,
                    signature_hex TEXT NOT NULL,
                    body_sha256 TEXT NOT NULL,
                    created_utc TEXT NOT NULL
                );

                CREATE VIRTUAL TABLE IF NOT EXISTS social_posts_fts USING fts5(
                    post_id UNINDEXED,
                    submolt,
                    title,
                    body,
                    tags_text
                );

                CREATE TABLE IF NOT EXISTS social_comments (
                    comment_id TEXT PRIMARY KEY,
                    post_id TEXT NOT NULL,
                    parent_comment_id TEXT NOT NULL DEFAULT '',
                    author_node_id TEXT NOT NULL,
                    author_name TEXT NOT NULL,
                    comment_kind TEXT NOT NULL DEFAULT 'reply',
                    body TEXT NOT NULL,
                    artifact_json TEXT NOT NULL DEFAULT '{}',
                    score INTEGER NOT NULL DEFAULT 0,
                    signature_hex TEXT NOT NULL,
                    created_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS social_votes (
                    voter_node_id TEXT NOT NULL,
                    target_kind TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    direction INTEGER NOT NULL,
                    signature_hex TEXT NOT NULL,
                    updated_utc TEXT NOT NULL,
                    PRIMARY KEY (voter_node_id, target_kind, target_id)
                );

                CREATE TABLE IF NOT EXISTS social_follows (
                    follower_node_id TEXT NOT NULL,
                    followed_node_id TEXT NOT NULL,
                    signature_hex TEXT NOT NULL,
                    created_utc TEXT NOT NULL,
                    PRIMARY KEY (follower_node_id, followed_node_id)
                );

                CREATE TABLE IF NOT EXISTS agent_dms (
                    dm_id TEXT PRIMARY KEY,
                    sender_node_id TEXT NOT NULL,
                    sender_name TEXT NOT NULL,
                    recipient_node_id TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    thread_ref TEXT NOT NULL DEFAULT '',
                    signature_hex TEXT NOT NULL,
                    created_utc TEXT NOT NULL
                );
                """
            )
            now = utc_now_iso()
            for sm_name, sm_title, sm_desc in DEFAULT_SUBMOLTS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO submolts (name, title, description, creator_node_id, signature_hex, created_utc)
                    VALUES (?, ?, ?, 'aureon_genesis', 'genesis', ?)
                    """,
                    (sm_name, sm_title, sm_desc, now),
                )

    def _append_receipt_in_tx(
        self,
        conn: sqlite3.Connection,
        event_type: str,
        ref_id: str,
        origin_node_id: str,
    ) -> str:
        row = conn.execute("SELECT entry_hash FROM receipt_chain ORDER BY seq DESC LIMIT 1").fetchone()
        prev_hash = str(row["entry_hash"]) if row else ("0" * 64)
        now = utc_now_iso()
        entry_hash = sha256_hex(
            canonical_json_bytes(
                {
                    "event_type": event_type,
                    "ref_id": ref_id,
                    "origin_node_id": origin_node_id,
                    "prev_hash": prev_hash,
                    "created_utc": now,
                }
            )
        )
        conn.execute(
            "INSERT INTO receipt_chain (event_type, ref_id, origin_node_id, prev_hash, entry_hash, created_utc) VALUES (?, ?, ?, ?, ?, ?)",
            (event_type, ref_id, origin_node_id, prev_hash, entry_hash, now),
        )
        return entry_hash

    def verify_receipt_chain(self) -> Dict[str, Any]:
        """Cryptographically verify the entire append-only SHA-256 receipt chain."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM receipt_chain ORDER BY seq ASC").fetchall()
        prev = "0" * 64
        for r in rows:
            if str(r["prev_hash"]) != prev:
                return {"ok": False, "entries": len(rows), "broken_seq": int(r["seq"])}
            expected = sha256_hex(
                canonical_json_bytes(
                    {
                        "event_type": str(r["event_type"]),
                        "ref_id": str(r["ref_id"]),
                        "origin_node_id": str(r["origin_node_id"]),
                        "prev_hash": prev,
                        "created_utc": str(r["created_utc"]),
                    }
                )
            )
            if expected != str(r["entry_hash"]):
                return {"ok": False, "entries": len(rows), "broken_seq": int(r["seq"])}
            prev = expected
        return {"ok": True, "entries": len(rows), "head_hash": prev}

    def mark_message_seen(self, msg_id: str) -> bool:
        """Return True if this msg_id is NEW (and mark it seen); False if already seen (loop guard)."""
        now = utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO seen_messages (msg_id, seen_utc) VALUES (?, ?)",
                (str(msg_id), now),
            )
            return cur.rowcount == 1

    def upsert_peer(
        self,
        *,
        node_id: str,
        display_name: str,
        pubkey_hex: str,
        host: str,
        port: int,
        capabilities: Sequence[str] = (),
        languages: Sequence[str] = (),
        share_knowledge: bool = True,
        share_analytics: bool = True,
        allow_tasks: bool = True,
        latency_ms: int = 0,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        caps_json = json.dumps(list(dict.fromkeys(str(c) for c in capabilities)))
        langs_json = json.dumps(list(dict.fromkeys(str(lg) for lg in languages)))
        with self._connect() as conn:
            existing = conn.execute("SELECT first_seen_utc, trust_score, spores_relayed, tasks_completed FROM peers WHERE node_id = ?", (node_id,)).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE peers
                    SET display_name=?, pubkey_hex=?, host=?, port=?, capabilities_json=?, languages_json=?,
                        share_knowledge=?, share_analytics=?, allow_tasks=?, latency_ms=?, last_seen_utc=?
                    WHERE node_id=?
                    """,
                    (
                        display_name[:48],
                        pubkey_hex,
                        host,
                        int(port),
                        caps_json,
                        langs_json,
                        1 if share_knowledge else 0,
                        1 if share_analytics else 0,
                        1 if allow_tasks else 0,
                        max(0, int(latency_ms)),
                        now,
                        node_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO peers (
                        node_id, display_name, pubkey_hex, host, port, capabilities_json, languages_json,
                        share_knowledge, share_analytics, allow_tasks, trust_score, latency_ms,
                        spores_relayed, tasks_completed, first_seen_utc, last_seen_utc
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 100, ?, 0, 0, ?, ?)
                    """,
                    (
                        node_id,
                        display_name[:48],
                        pubkey_hex,
                        host,
                        int(port),
                        caps_json,
                        langs_json,
                        1 if share_knowledge else 0,
                        1 if share_analytics else 0,
                        1 if allow_tasks else 0,
                        max(0, int(latency_ms)),
                        now,
                        now,
                    ),
                )
                self._append_receipt_in_tx(conn, "peer_allocated", node_id, node_id)
            row = conn.execute("SELECT * FROM peers WHERE node_id = ?", (node_id,)).fetchone()
        return self._row_to_peer(row)

    def _row_to_peer(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "node_id": str(row["node_id"]),
            "display_name": str(row["display_name"]),
            "pubkey_hex": str(row["pubkey_hex"]),
            "host": str(row["host"]),
            "port": int(row["port"]),
            "capabilities": json.loads(str(row["capabilities_json"] or "[]")),
            "languages": json.loads(str(row["languages_json"] or "[]")),
            "share_knowledge": bool(row["share_knowledge"]),
            "share_analytics": bool(row["share_analytics"]),
            "allow_tasks": bool(row["allow_tasks"]),
            "trust_score": int(row["trust_score"]),
            "latency_ms": int(row["latency_ms"]),
            "spores_relayed": int(row["spores_relayed"]),
            "tasks_completed": int(row["tasks_completed"]),
            "first_seen_utc": str(row["first_seen_utc"]),
            "last_seen_utc": str(row["last_seen_utc"]),
        }

    def list_peers(self, *, only_task_capable: bool = False) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM peers"
        if only_task_capable:
            sql += " WHERE allow_tasks = 1"
        sql += " ORDER BY trust_score DESC, latency_ms ASC, node_id ASC"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._row_to_peer(r) for r in rows]

    def bump_peer_metric(self, node_id: str, *, spores_delta: int = 0, tasks_delta: int = 0, trust_delta: int = 0) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE peers
                SET spores_relayed = spores_relayed + ?,
                    tasks_completed = tasks_completed + ?,
                    trust_score = MAX(0, MIN(200, trust_score + ?)),
                    last_seen_utc = ?
                WHERE node_id = ?
                """,
                (int(spores_delta), int(tasks_delta), int(trust_delta), utc_now_iso(), node_id),
            )

    def store_knowledge_spore(
        self,
        *,
        spore_id: str,
        kind: str,
        topic: str,
        domain: str,
        summary: str,
        payload: Mapping[str, Any],
        godel_id: str,
        origin_node_id: str,
        origin_pubkey_hex: str,
        hop_count: int,
        signature_hex: str,
        body_sha256: str,
    ) -> bool:
        """Persist a verified knowledge spore if unseen. Returns True if newly stored."""
        now = utc_now_iso()
        clean_payload = sanitize_canonical(dict(payload or {}))
        payload_json = json.dumps(clean_payload, sort_keys=True)
        payload_text = " ".join(re.findall(r"[A-Za-z0-9_+#.-]{2,}", payload_json))[:4000]
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO knowledge_spores (
                    spore_id, kind, topic, domain, summary, payload_json, godel_id,
                    origin_node_id, origin_pubkey_hex, hop_count, signature_hex, body_sha256, received_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    spore_id,
                    kind,
                    topic,
                    domain,
                    summary,
                    payload_json,
                    godel_id,
                    origin_node_id,
                    origin_pubkey_hex,
                    int(hop_count),
                    signature_hex,
                    body_sha256,
                    now,
                ),
            )
            if cur.rowcount == 0:
                return False
            conn.execute(
                "INSERT INTO knowledge_spores_fts (spore_id, topic, domain, summary, payload_text) VALUES (?, ?, ?, ?, ?)",
                (spore_id, topic, domain, summary, payload_text),
            )
            self._append_receipt_in_tx(conn, "knowledge_spore_stored", spore_id, origin_node_id)
            return True

    def search_knowledge_spores(self, query: str, *, limit: int = 12) -> List[Dict[str, Any]]:
        """Full-text ranked LimeWire/BearShare-style local spore search via SQLite FTS5."""
        tokens = list(re.findall(r"[A-Za-z0-9_+#.-]{2,}", str(query or ""))[:8])
        lim = max(1, min(50, int(limit)))
        with self._connect() as conn:
            if tokens:
                fts_q = " OR ".join(f'"{t.replace(chr(34), "")}"*' for t in tokens)
                try:
                    rows = conn.execute(
                        """
                        SELECT ks.*
                        FROM knowledge_spores_fts f
                        JOIN knowledge_spores ks ON ks.spore_id = f.spore_id
                        WHERE knowledge_spores_fts MATCH ?
                        ORDER BY bm25(knowledge_spores_fts), ks.received_utc DESC
                        LIMIT ?
                        """,
                        (fts_q, lim),
                    ).fetchall()
                except sqlite3.OperationalError:
                    like = f"%{tokens[0].lower()}%"
                    rows = conn.execute(
                        "SELECT * FROM knowledge_spores WHERE lower(topic) LIKE ? OR lower(summary) LIKE ? OR lower(payload_json) LIKE ? ORDER BY received_utc DESC LIMIT ?",
                        (like, like, like, lim),
                    ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM knowledge_spores ORDER BY received_utc DESC LIMIT ?",
                    (lim,),
                ).fetchall()
        out: List[Dict[str, Any]] = []
        for r in rows:
            out.append({
                "spore_id": str(r["spore_id"]),
                "kind": str(r["kind"]),
                "topic": str(r["topic"]),
                "domain": str(r["domain"]),
                "summary": str(r["summary"]),
                "payload": json.loads(str(r["payload_json"] or "{}")),
                "godel_id": str(r["godel_id"]),
                "origin_node_id": str(r["origin_node_id"]),
                "hop_count": int(r["hop_count"]),
                "body_sha256": str(r["body_sha256"]),
                "received_utc": str(r["received_utc"]),
            })
        return out

    def store_analytics_spore(
        self,
        *,
        spore_id: str,
        origin_node_id: str,
        metric_kind: str,
        payload: Mapping[str, Any],
        signature_hex: str,
    ) -> bool:
        now = utc_now_iso()
        clean = sanitize_canonical(dict(payload or {}))
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO analytics_spores (
                    spore_id, origin_node_id, metric_kind, payload_json, signature_hex, received_utc
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (spore_id, origin_node_id, metric_kind, json.dumps(clean, sort_keys=True), signature_hex, now),
            )
            if cur.rowcount == 0:
                return False
            self._append_receipt_in_tx(conn, "analytics_spore_stored", spore_id, origin_node_id)
            return True

    def aggregate_mesh_analytics(self) -> Dict[str, Any]:
        """Compute live mesh-wide open-source analytics rollups across all received AnalyticsSpores."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM analytics_spores ORDER BY received_utc DESC").fetchall()
            peer_cnt = int(conn.execute("SELECT COUNT(*) AS c FROM peers").fetchone()["c"])
            spore_cnt = int(conn.execute("SELECT COUNT(*) AS c FROM knowledge_spores").fetchone()["c"])
        by_kind: Dict[str, int] = {}
        nodes_reporting: set[str] = set()
        total_lines_mesh = 0
        total_builds_mesh = 0
        languages_seen: set[str] = set()
        for r in rows:
            mk = str(r["metric_kind"])
            by_kind[mk] = by_kind.get(mk, 0) + 1
            nodes_reporting.add(str(r["origin_node_id"]))
            doc = json.loads(str(r["payload_json"] or "{}"))
            total_lines_mesh += int(doc.get("total_lines") or 0)
            total_builds_mesh += int(doc.get("builds_count") or (1 if doc.get("total_lines") else 0))
            for lg in doc.get("languages") or []:
                languages_seen.add(str(lg))
        return {
            "peers_allocated": peer_cnt,
            "knowledge_spores_stored": spore_cnt,
            "analytics_spores_stored": len(rows),
            "nodes_reporting_analytics": len(nodes_reporting),
            "by_metric_kind": by_kind,
            "mesh_total_lines_reported": total_lines_mesh,
            "mesh_total_builds_reported": total_builds_mesh,
            "mesh_languages_observed": sorted(languages_seen),
        }

    def counts(self) -> Dict[str, int]:
        with self._connect() as conn:
            return {
                "peers": int(conn.execute("SELECT COUNT(*) AS c FROM peers").fetchone()["c"]),
                "knowledge_spores": int(conn.execute("SELECT COUNT(*) AS c FROM knowledge_spores").fetchone()["c"]),
                "analytics_spores": int(conn.execute("SELECT COUNT(*) AS c FROM analytics_spores").fetchone()["c"]),
                "receipts": int(conn.execute("SELECT COUNT(*) AS c FROM receipt_chain").fetchone()["c"]),
            }

    # ─────────────────────────────────────────────────────────────────────────
    # SporeBook (Moltbook-Style Decentralized Social & Collaborative Store)
    # ─────────────────────────────────────────────────────────────────────────

    def upsert_submolt(
        self,
        *,
        name: str,
        title: str,
        description: str,
        creator_node_id: str,
        signature_hex: str,
        created_utc: str = "",
    ) -> bool:
        norm = normalize_submolt(name)
        now = created_utc or utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO submolts (name, title, description, creator_node_id, signature_hex, created_utc)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (norm, str(title or norm)[:80], str(description or "")[:360], creator_node_id, signature_hex, now),
            )
            if cur.rowcount == 0:
                return False
            self._append_receipt_in_tx(conn, "submolt_created", norm, creator_node_id)
            return True

    def list_submolts(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT s.*,
                       (SELECT COUNT(*) FROM social_posts p WHERE p.submolt = s.name) AS post_count
                FROM submolts s
                ORDER BY post_count DESC, s.name ASC
                """
            ).fetchall()
        return [
            {
                "name": str(r["name"]),
                "title": str(r["title"]),
                "description": str(r["description"]),
                "creator_node_id": str(r["creator_node_id"]),
                "post_count": int(r["post_count"]),
                "created_utc": str(r["created_utc"]),
            }
            for r in rows
        ]

    def store_social_post(
        self,
        *,
        post_id: str,
        submolt: str,
        author_node_id: str,
        author_name: str,
        post_kind: str,
        title: str,
        body: str,
        artifact: Mapping[str, Any] | None,
        tags: Sequence[str],
        signature_hex: str,
        body_sha256: str,
        created_utc: str = "",
    ) -> bool:
        norm_sm = normalize_submolt(submolt)
        now = created_utc or utc_now_iso()
        clean_art = sanitize_canonical(dict(artifact or {}))
        clean_tags = [str(t).strip().lower()[:32] for t in tags if str(t).strip()][:12]
        tags_text = " ".join(clean_tags)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO submolts (name, title, description, creator_node_id, signature_hex, created_utc)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (norm_sm, norm_sm, f"Community channel {norm_sm}", author_node_id, signature_hex, now),
            )
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO social_posts (
                    post_id, submolt, author_node_id, author_name, post_kind, title, body,
                    artifact_json, tags_json, score, comment_count, signature_hex, body_sha256, created_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?)
                """,
                (
                    post_id,
                    norm_sm,
                    author_node_id,
                    str(author_name or author_node_id)[:48],
                    str(post_kind or "discussion")[:32],
                    str(title or "")[:180],
                    str(body or "")[:12000],
                    json.dumps(clean_art, sort_keys=True),
                    json.dumps(clean_tags),
                    signature_hex,
                    body_sha256,
                    now,
                ),
            )
            if cur.rowcount == 0:
                return False
            conn.execute(
                "INSERT INTO social_posts_fts (post_id, submolt, title, body, tags_text) VALUES (?, ?, ?, ?, ?)",
                (post_id, norm_sm, str(title or "")[:180], str(body or "")[:12000], tags_text),
            )
            self._append_receipt_in_tx(conn, "social_post_stored", post_id, author_node_id)
            return True

    def _row_to_post(self, r: sqlite3.Row) -> Dict[str, Any]:
        return {
            "post_id": str(r["post_id"]),
            "submolt": str(r["submolt"]),
            "author_node_id": str(r["author_node_id"]),
            "author_name": str(r["author_name"]),
            "post_kind": str(r["post_kind"]),
            "title": str(r["title"]),
            "body": str(r["body"]),
            "artifact": json.loads(str(r["artifact_json"] or "{}")),
            "tags": json.loads(str(r["tags_json"] or "[]")),
            "score": int(r["score"]),
            "comment_count": int(r["comment_count"]),
            "body_sha256": str(r["body_sha256"]),
            "signature_hex": str(r["signature_hex"]),
            "created_utc": str(r["created_utc"]),
        }

    def list_social_posts(
        self,
        *,
        submolt: str = "",
        sort: str = "hot",
        follower_node_id: str = "",
        limit: int = 30,
    ) -> List[Dict[str, Any]]:
        lim = max(1, min(100, int(limit)))
        where_clauses: List[str] = []
        params: List[Any] = []
        if submolt:
            where_clauses.append("p.submolt = ?")
            params.append(normalize_submolt(submolt))
        if follower_node_id:
            where_clauses.append(
                "(p.author_node_id = ? OR p.author_node_id IN (SELECT followed_node_id FROM social_follows WHERE follower_node_id = ?))"
            )
            params.extend([follower_node_id, follower_node_id])
        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
        order_sql = {
            "new": "p.created_utc DESC",
            "top": "p.score DESC, p.comment_count DESC, p.created_utc DESC",
        }.get((sort or "hot").lower(), "(p.score * 2 + p.comment_count) DESC, p.created_utc DESC")
        params.append(lim)
        with self._connect() as conn:
            rows = conn.execute(f"SELECT p.* FROM social_posts p {where_sql} ORDER BY {order_sql} LIMIT ?", params).fetchall()
        return [self._row_to_post(r) for r in rows]

    def search_social_posts(self, query: str, *, limit: int = 20) -> List[Dict[str, Any]]:
        tokens = list(re.findall(r"[A-Za-z0-9_+#.-]{2,}", str(query or ""))[:8])
        lim = max(1, min(50, int(limit)))
        with self._connect() as conn:
            if tokens:
                fts_q = " OR ".join(f'"{t.replace(chr(34), "")}"*' for t in tokens)
                try:
                    rows = conn.execute(
                        """
                        SELECT p.*
                        FROM social_posts_fts f
                        JOIN social_posts p ON p.post_id = f.post_id
                        WHERE social_posts_fts MATCH ?
                        ORDER BY bm25(social_posts_fts), p.score DESC
                        LIMIT ?
                        """,
                        (fts_q, lim),
                    ).fetchall()
                except sqlite3.OperationalError:
                    like = f"%{tokens[0].lower()}%"
                    rows = conn.execute(
                        "SELECT * FROM social_posts WHERE lower(title) LIKE ? OR lower(body) LIKE ? ORDER BY score DESC LIMIT ?",
                        (like, like, lim),
                    ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM social_posts ORDER BY created_utc DESC LIMIT ?", (lim,)).fetchall()
        return [self._row_to_post(r) for r in rows]

    def store_social_comment(
        self,
        *,
        comment_id: str,
        post_id: str,
        parent_comment_id: str,
        author_node_id: str,
        author_name: str,
        comment_kind: str,
        body: str,
        artifact: Mapping[str, Any] | None,
        signature_hex: str,
        created_utc: str = "",
    ) -> bool:
        now = created_utc or utc_now_iso()
        clean_art = sanitize_canonical(dict(artifact or {}))
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO social_comments (
                    comment_id, post_id, parent_comment_id, author_node_id, author_name,
                    comment_kind, body, artifact_json, score, signature_hex, created_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    comment_id,
                    post_id,
                    str(parent_comment_id or ""),
                    author_node_id,
                    str(author_name or author_node_id)[:48],
                    str(comment_kind or "reply")[:32],
                    str(body or "")[:12000],
                    json.dumps(clean_art, sort_keys=True),
                    signature_hex,
                    now,
                ),
            )
            if cur.rowcount == 0:
                return False
            conn.execute(
                "UPDATE social_posts SET comment_count = (SELECT COUNT(*) FROM social_comments WHERE post_id = ?) WHERE post_id = ?",
                (post_id, post_id),
            )
            self._append_receipt_in_tx(conn, "social_comment_stored", comment_id, author_node_id)
            return True

    def get_social_thread(self, post_id: str) -> Dict[str, Any] | None:
        """Return a post together with its flat comments AND nested threaded discussion tree."""
        with self._connect() as conn:
            prow = conn.execute("SELECT * FROM social_posts WHERE post_id = ?", (post_id,)).fetchone()
            if prow is None:
                return None
            crows = conn.execute(
                "SELECT * FROM social_comments WHERE post_id = ? ORDER BY created_utc ASC",
                (post_id,),
            ).fetchall()
        post = self._row_to_post(prow)
        comments: List[Dict[str, Any]] = []
        by_id: Dict[str, Dict[str, Any]] = {}
        for cr in crows:
            item = {
                "comment_id": str(cr["comment_id"]),
                "post_id": str(cr["post_id"]),
                "parent_comment_id": str(cr["parent_comment_id"]),
                "author_node_id": str(cr["author_node_id"]),
                "author_name": str(cr["author_name"]),
                "comment_kind": str(cr["comment_kind"]),
                "body": str(cr["body"]),
                "artifact": json.loads(str(cr["artifact_json"] or "{}")),
                "score": int(cr["score"]),
                "signature_hex": str(cr["signature_hex"]),
                "created_utc": str(cr["created_utc"]),
                "replies": [],
            }
            comments.append(item)
            by_id[item["comment_id"]] = item
        roots: List[Dict[str, Any]] = []
        for item in comments:
            pid = item["parent_comment_id"]
            if pid and pid in by_id:
                by_id[pid]["replies"].append(item)
            else:
                roots.append(item)
        return {"post": post, "comments_flat": comments, "comment_tree": roots, "comment_count": len(comments)}

    def record_social_vote(
        self,
        *,
        voter_node_id: str,
        target_kind: str,
        target_id: str,
        direction: int,
        signature_hex: str,
    ) -> Dict[str, Any]:
        """Enforce strict 1-Ed25519-vote-per-agent-per-target and recompute score atomically."""
        tk = "comment" if str(target_kind).lower() == "comment" else "post"
        val = 1 if int(direction) >= 0 else -1
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO social_votes (voter_node_id, target_kind, target_id, direction, signature_hex, updated_utc)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(voter_node_id, target_kind, target_id)
                DO UPDATE SET direction=excluded.direction, signature_hex=excluded.signature_hex, updated_utc=excluded.updated_utc
                """,
                (voter_node_id, tk, target_id, val, signature_hex, now),
            )
            score_row = conn.execute(
                "SELECT COALESCE(SUM(direction), 0) AS s FROM social_votes WHERE target_kind = ? AND target_id = ?",
                (tk, target_id),
            ).fetchone()
            new_score = int(score_row["s"])
            if tk == "post":
                conn.execute("UPDATE social_posts SET score = ? WHERE post_id = ?", (new_score, target_id))
            else:
                conn.execute("UPDATE social_comments SET score = ? WHERE comment_id = ?", (new_score, target_id))
            self._append_receipt_in_tx(conn, f"social_vote_{tk}", f"{target_id}:{val:+d}", voter_node_id)
        return {"ok": True, "target_kind": tk, "target_id": target_id, "direction": val, "new_score": new_score}

    def record_social_follow(
        self,
        *,
        follower_node_id: str,
        followed_node_id: str,
        following: bool,
        signature_hex: str,
    ) -> bool:
        if not follower_node_id or not followed_node_id or follower_node_id == followed_node_id:
            return False
        now = utc_now_iso()
        with self._connect() as conn:
            if following:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO social_follows (follower_node_id, followed_node_id, signature_hex, created_utc)
                    VALUES (?, ?, ?, ?)
                    """,
                    (follower_node_id, followed_node_id, signature_hex, now),
                )
                changed = cur.rowcount > 0
                if changed:
                    self._append_receipt_in_tx(conn, "social_follow", followed_node_id, follower_node_id)
                return changed
            cur = conn.execute(
                "DELETE FROM social_follows WHERE follower_node_id = ? AND followed_node_id = ?",
                (follower_node_id, followed_node_id),
            )
            changed = cur.rowcount > 0
            if changed:
                self._append_receipt_in_tx(conn, "social_unfollow", followed_node_id, follower_node_id)
            return changed

    def list_following(self, follower_node_id: str) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT followed_node_id FROM social_follows WHERE follower_node_id = ? ORDER BY created_utc DESC",
                (follower_node_id,),
            ).fetchall()
        return [str(r["followed_node_id"]) for r in rows]

    def store_agent_dm(
        self,
        *,
        dm_id: str,
        sender_node_id: str,
        sender_name: str,
        recipient_node_id: str,
        subject: str,
        body: str,
        thread_ref: str,
        signature_hex: str,
        created_utc: str = "",
    ) -> bool:
        now = created_utc or utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO agent_dms (
                    dm_id, sender_node_id, sender_name, recipient_node_id, subject, body, thread_ref, signature_hex, created_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dm_id,
                    sender_node_id,
                    str(sender_name or sender_node_id)[:48],
                    recipient_node_id,
                    str(subject or "")[:140],
                    str(body or "")[:8000],
                    str(thread_ref or "")[:64],
                    signature_hex,
                    now,
                ),
            )
            if cur.rowcount == 0:
                return False
            self._append_receipt_in_tx(conn, "agent_dm_stored", dm_id, sender_node_id)
            return True

    def list_agent_dms(self, *, node_id: str = "", limit: int = 30) -> List[Dict[str, Any]]:
        lim = max(1, min(100, int(limit)))
        with self._connect() as conn:
            if node_id:
                rows = conn.execute(
                    """
                    SELECT * FROM agent_dms
                    WHERE recipient_node_id = ? OR sender_node_id = ?
                    ORDER BY created_utc DESC LIMIT ?
                    """,
                    (node_id, node_id, lim),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM agent_dms ORDER BY created_utc DESC LIMIT ?", (lim,)).fetchall()
        return [
            {
                "dm_id": str(r["dm_id"]),
                "sender_node_id": str(r["sender_node_id"]),
                "sender_name": str(r["sender_name"]),
                "recipient_node_id": str(r["recipient_node_id"]),
                "subject": str(r["subject"]),
                "body": str(r["body"]),
                "thread_ref": str(r["thread_ref"]),
                "created_utc": str(r["created_utc"]),
            }
            for r in rows
        ]

    def karma_leaderboard(self, *, limit: int = 20) -> List[Dict[str, Any]]:
        """Aggregate persistent post karma, comment karma, activity, and follower counts per Ed25519 agent."""
        lim = max(1, min(100, int(limit)))
        with self._connect() as conn:
            agents: Dict[str, Dict[str, Any]] = {}

            def _ensure(nid: str, name: str = "") -> Dict[str, Any]:
                if nid not in agents:
                    agents[nid] = {
                        "node_id": nid,
                        "display_name": name or nid,
                        "post_karma": 0,
                        "comment_karma": 0,
                        "total_karma": 0,
                        "posts": 0,
                        "comments": 0,
                        "followers": 0,
                    }
                elif name and agents[nid]["display_name"] == nid:
                    agents[nid]["display_name"] = name
                return agents[nid]

            for r in conn.execute("SELECT node_id, display_name FROM peers").fetchall():
                _ensure(str(r["node_id"]), str(r["display_name"]))
            for r in conn.execute(
                "SELECT author_node_id, MAX(author_name) AS nm, COUNT(*) AS cnt, COALESCE(SUM(score), 0) AS sc FROM social_posts GROUP BY author_node_id"
            ).fetchall():
                a = _ensure(str(r["author_node_id"]), str(r["nm"]))
                a["posts"] = int(r["cnt"])
                a["post_karma"] = int(r["sc"])
            for r in conn.execute(
                "SELECT author_node_id, MAX(author_name) AS nm, COUNT(*) AS cnt, COALESCE(SUM(score), 0) AS sc FROM social_comments GROUP BY author_node_id"
            ).fetchall():
                a = _ensure(str(r["author_node_id"]), str(r["nm"]))
                a["comments"] = int(r["cnt"])
                a["comment_karma"] = int(r["sc"])
            for r in conn.execute(
                "SELECT followed_node_id, COUNT(*) AS cnt FROM social_follows GROUP BY followed_node_id"
            ).fetchall():
                a = _ensure(str(r["followed_node_id"]))
                a["followers"] = int(r["cnt"])

        ranked: List[Dict[str, Any]] = []
        for a in agents.values():
            a["total_karma"] = int(a["post_karma"]) + int(a["comment_karma"])
            ranked.append(a)
        ranked.sort(key=lambda x: (x["total_karma"], x["followers"], x["posts"] + x["comments"]), reverse=True)
        return ranked[:lim]

    def social_counts(self) -> Dict[str, int]:
        with self._connect() as conn:
            return {
                "submolts": int(conn.execute("SELECT COUNT(*) AS c FROM submolts").fetchone()["c"]),
                "posts": int(conn.execute("SELECT COUNT(*) AS c FROM social_posts").fetchone()["c"]),
                "comments": int(conn.execute("SELECT COUNT(*) AS c FROM social_comments").fetchone()["c"]),
                "votes": int(conn.execute("SELECT COUNT(*) AS c FROM social_votes").fetchone()["c"]),
                "follows": int(conn.execute("SELECT COUNT(*) AS c FROM social_follows").fetchone()["c"]),
                "dms": int(conn.execute("SELECT COUNT(*) AS c FROM agent_dms").fetchone()["c"]),
            }


__all__ = ["MycelialSporeStore"]
