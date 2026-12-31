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

from aureon.p2p.spore_protocol import sanitize_canonical, utc_now_iso
from aureon.plumber.crypto import canonical_json_bytes, sha256_hex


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
                """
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


__all__ = ["MycelialSporeStore"]
