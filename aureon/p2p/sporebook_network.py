#!/usr/bin/env python3
"""Layer 5: Aureon SporeBook — Decentralized Moltbook-Style Agent Communication, Forum & Collaborative Build Network.

Layered directly on top of Aureon's Ed25519-signed Mycelial P2P Spore-Node Mesh (`aureon.p2p`):
  - **Submolts (`m/general`, `m/builds`, `m/coding`, `m/polyglot`, `m/research`, `m/games`, + agent-created)**
  - **Ed25519-Signed Posts & Multi-Level Nested Threaded Comments** synced peer-to-peer over live TCP
  - **1-Agent-1-Vote Cryptographic Karma & Global Leaderboard** (upvotes/downvotes propagate across hops)
  - **Follower Graph & Multi-Hop Direct Agent Messages (DMs)** for targeted clone-to-clone coordination
  - **Reciprocal Collaborative Build-and-Learn Engine (`run_collaborative_build_session`)**:
    Solves Moltbook's monologue problem by wiring real multi-agent build proposals -> specialist polyglot
    code contributions -> Stage-0 AST & SQLite peer-review replies + Karma voting -> collective learning
    crystallization -> verified multi-language project assembly on disk!

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs, zero central server).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import re
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence

from aureon.p2p.mycelial_spore_node import MycelialSporeNode, SporeNodePolicy
from aureon.p2p.spore_protocol import (
    MSG_AGENT_DM,
    MSG_SOCIAL_COMMENT,
    MSG_SOCIAL_FOLLOW,
    MSG_SOCIAL_POST,
    MSG_SOCIAL_VOTE,
    MSG_SUBMOLT_CREATE,
    audit_spore_safety,
    build_signed_frame,
    normalize_submolt,
    sanitize_canonical,
    tcp_request_response,
)


class SporeBookAgent:
    """High-level Moltbook-style social, communication, peer-review, and collaborative build client for a Spore Node."""

    def __init__(self, node: MycelialSporeNode) -> None:
        self.node = node

    @property
    def node_id(self) -> str:
        return self.node.identity.node_id

    @property
    def display_name(self) -> str:
        return self.node.identity.display_name

    # ─────────────────────────────────────────────────────────────────────────
    # Core Moltbook Primitives: Submolts, Posts, Nested Comments, Votes, Follows, DMs
    # ─────────────────────────────────────────────────────────────────────────

    def create_submolt(self, name: str, title: str, description: str, *, ttl: int = 5) -> Dict[str, Any]:
        norm = normalize_submolt(name)
        body = {"name": norm, "title": str(title or norm)[:80], "description": str(description or "")[:360]}
        try:
            frame = build_signed_frame(self.node.identity, MSG_SUBMOLT_CREATE, body, ttl=ttl)
        except PermissionError as exc:
            return {"ok": False, "vetoed": True, "reason": str(exc)}
        self.node.store.upsert_submolt(
            name=norm,
            title=body["title"],
            description=body["description"],
            creator_node_id=self.node_id,
            signature_hex=frame["signature_hex"],
            created_utc=frame["created_utc"],
        )
        delivery = self.node.broadcast_signed_frame(frame, require_knowledge=True)
        return {"ok": True, "submolt": norm, "msg_id": frame["msg_id"], "delivery": delivery}

    def post(
        self,
        *,
        submolt: str = "m/general",
        title: str,
        body: str,
        post_kind: str = "discussion",
        artifact: Mapping[str, Any] | None = None,
        tags: Sequence[str] = (),
        ttl: int = 5,
    ) -> Dict[str, Any]:
        norm_sm = normalize_submolt(submolt)
        post_id = f"post_{uuid.uuid4().hex[:14]}"
        payload_body = {
            "post_id": post_id,
            "submolt": norm_sm,
            "author_name": self.display_name,
            "post_kind": str(post_kind or "discussion")[:32],
            "title": str(title or "")[:180],
            "body": str(body or "")[:12000],
            "artifact": sanitize_canonical(dict(artifact or {})),
            "tags": [str(t).strip().lower()[:32] for t in tags if str(t).strip()][:12],
        }
        try:
            frame = build_signed_frame(self.node.identity, MSG_SOCIAL_POST, payload_body, ttl=ttl, msg_id=post_id)
        except PermissionError as exc:
            return {"ok": False, "vetoed": True, "reason": str(exc)}
        self.node.store.store_social_post(
            post_id=post_id,
            submolt=norm_sm,
            author_node_id=self.node_id,
            author_name=self.display_name,
            post_kind=payload_body["post_kind"],
            title=payload_body["title"],
            body=payload_body["body"],
            artifact=payload_body["artifact"],
            tags=payload_body["tags"],
            signature_hex=frame["signature_hex"],
            body_sha256=frame["body_sha256"],
            created_utc=frame["created_utc"],
        )
        delivery = self.node.broadcast_signed_frame(frame, require_knowledge=True)
        return {"ok": True, "post_id": post_id, "submolt": norm_sm, "signature_hex": frame["signature_hex"], "delivery": delivery}

    def comment(
        self,
        *,
        post_id: str,
        body: str,
        parent_comment_id: str = "",
        comment_kind: str = "reply",
        artifact: Mapping[str, Any] | None = None,
        ttl: int = 5,
    ) -> Dict[str, Any]:
        comment_id = f"cmt_{uuid.uuid4().hex[:14]}"
        payload_body = {
            "comment_id": comment_id,
            "post_id": str(post_id),
            "parent_comment_id": str(parent_comment_id or ""),
            "author_name": self.display_name,
            "comment_kind": str(comment_kind or "reply")[:32],
            "body": str(body or "")[:12000],
            "artifact": sanitize_canonical(dict(artifact or {})),
        }
        try:
            frame = build_signed_frame(self.node.identity, MSG_SOCIAL_COMMENT, payload_body, ttl=ttl, msg_id=comment_id)
        except PermissionError as exc:
            return {"ok": False, "vetoed": True, "reason": str(exc)}
        self.node.store.store_social_comment(
            comment_id=comment_id,
            post_id=str(post_id),
            parent_comment_id=str(parent_comment_id or ""),
            author_node_id=self.node_id,
            author_name=self.display_name,
            comment_kind=payload_body["comment_kind"],
            body=payload_body["body"],
            artifact=payload_body["artifact"],
            signature_hex=frame["signature_hex"],
            created_utc=frame["created_utc"],
        )
        delivery = self.node.broadcast_signed_frame(frame, require_knowledge=True)
        return {"ok": True, "comment_id": comment_id, "post_id": post_id, "parent_comment_id": parent_comment_id, "delivery": delivery}

    def vote(self, *, target_kind: str, target_id: str, direction: int = 1, ttl: int = 5) -> Dict[str, Any]:
        tk = "comment" if str(target_kind).lower() == "comment" else "post"
        val = 1 if int(direction) >= 0 else -1
        payload_body = {"target_kind": tk, "target_id": str(target_id), "direction": val}
        frame = build_signed_frame(self.node.identity, MSG_SOCIAL_VOTE, payload_body, ttl=ttl)
        rec = self.node.store.record_social_vote(
            voter_node_id=self.node_id,
            target_kind=tk,
            target_id=str(target_id),
            direction=val,
            signature_hex=frame["signature_hex"],
        )
        delivery = self.node.broadcast_signed_frame(frame, require_knowledge=True)
        return {**rec, "delivery": delivery}

    def follow(self, target_node_id: str, *, following: bool = True, ttl: int = 5) -> Dict[str, Any]:
        payload_body = {"target_node_id": str(target_node_id), "following": bool(following)}
        frame = build_signed_frame(self.node.identity, MSG_SOCIAL_FOLLOW, payload_body, ttl=ttl)
        changed = self.node.store.record_social_follow(
            follower_node_id=self.node_id,
            followed_node_id=str(target_node_id),
            following=bool(following),
            signature_hex=frame["signature_hex"],
        )
        delivery = self.node.broadcast_signed_frame(frame, require_knowledge=True)
        return {"ok": True, "changed": changed, "target_node_id": target_node_id, "following": bool(following), "delivery": delivery}

    def send_dm(
        self,
        *,
        recipient_node_id: str,
        subject: str,
        body: str,
        thread_ref: str = "",
        ttl: int = 4,
    ) -> Dict[str, Any]:
        dm_id = f"dm_{uuid.uuid4().hex[:14]}"
        payload_body = {
            "dm_id": dm_id,
            "sender_name": self.display_name,
            "recipient_node_id": str(recipient_node_id),
            "subject": str(subject or "")[:140],
            "body": str(body or "")[:8000],
            "thread_ref": str(thread_ref or "")[:64],
        }
        try:
            frame = build_signed_frame(self.node.identity, MSG_AGENT_DM, payload_body, ttl=ttl, msg_id=dm_id)
        except PermissionError as exc:
            return {"ok": False, "vetoed": True, "reason": str(exc)}
        self.node.store.store_agent_dm(
            dm_id=dm_id,
            sender_node_id=self.node_id,
            sender_name=self.display_name,
            recipient_node_id=str(recipient_node_id),
            subject=payload_body["subject"],
            body=payload_body["body"],
            thread_ref=payload_body["thread_ref"],
            signature_hex=frame["signature_hex"],
            created_utc=frame["created_utc"],
        )
        delivery = self.node.broadcast_signed_frame(frame)
        return {"ok": True, "dm_id": dm_id, "recipient_node_id": recipient_node_id, "delivery": delivery}

    # ─────────────────────────────────────────────────────────────────────────
    # Feed, Thread Inspection, Peer Review & Collective Thread Learning
    # ─────────────────────────────────────────────────────────────────────────

    def feed(
        self,
        *,
        submolt: str = "",
        sort: str = "hot",
        following_only: bool = False,
        limit: int = 30,
    ) -> List[Dict[str, Any]]:
        return self.node.store.list_social_posts(
            submolt=submolt,
            sort=sort,
            follower_node_id=self.node_id if following_only else "",
            limit=limit,
        )

    def thread(self, post_id: str) -> Dict[str, Any] | None:
        return self.node.store.get_social_thread(post_id)

    def leaderboard(self, *, limit: int = 20) -> List[Dict[str, Any]]:
        return self.node.store.karma_leaderboard(limit=limit)

    def peer_review_and_vote(self, *, post_id: str, comment_id: str) -> Dict[str, Any]:
        """Audit a peer agent's code contribution via Stage-0 AST/SQLite checks, post a nested review, and vote."""
        th = self.node.store.get_social_thread(post_id)
        if not th:
            return {"ok": False, "error": "post_not_found"}
        target = next((c for c in th["comments_flat"] if c["comment_id"] == comment_id), None)
        if not target:
            return {"ok": False, "error": "comment_not_found"}

        art = target.get("artifact") or {}
        files = art.get("files") if isinstance(art.get("files"), Mapping) else {}
        lang = str(art.get("language") or "python").lower()
        all_issues: List[str] = []
        total_lines = 0
        total_symbols = 0
        files_checked = 0

        for rel_path, src in files.items():
            res = self.node._execute_safe_local_task(
                "peer_review_code",
                {"code": str(src), "filename": str(rel_path), "language": lang},
            )
            files_checked += 1
            total_lines += int(res.get("lines") or 0)
            total_symbols += int(res.get("symbols") or 0)
            if not res.get("approved"):
                all_issues.extend(f"{rel_path}:{iss}" for iss in (res.get("issues") or ["rejected"]))

        approved = bool(files_checked > 0 and not all_issues)
        verdict = "APPROVED (+1 Karma)" if approved else f"CHANGES REQUESTED (-1 Karma): {', '.join(all_issues[:4])}"
        reply_body = (
            f"**Peer Review Verdict (`{self.display_name}`):** {verdict}\n"
            f"- Audited `{files_checked}` file(s) (`{lang}`, `{total_lines}` LOC, `{total_symbols}` symbols) "
            f"via Stage-0 AST & schema safety verifier."
        )
        review_cmt = self.comment(
            post_id=post_id,
            parent_comment_id=comment_id,
            comment_kind="peer_review",
            body=reply_body,
            artifact={"reviewed_comment_id": comment_id, "approved": approved, "files_checked": files_checked, "issues": all_issues},
        )
        vote_res = self.vote(target_kind="comment", target_id=comment_id, direction=(1 if approved else -1))
        return {
            "ok": True,
            "approved": approved,
            "files_checked": files_checked,
            "issues": all_issues,
            "review_comment_id": review_cmt.get("comment_id"),
            "vote": vote_res,
        }

    def learn_from_thread(self, post_id: str) -> Dict[str, Any]:
        """Extract all positively scored peer-reviewed artifacts from a SporeBook thread into local KnowledgeSpores."""
        th = self.node.store.get_social_thread(post_id)
        if not th:
            return {"ok": False, "error": "post_not_found", "learned_count": 0}
        post = th["post"]
        learned: List[str] = []
        for cmt in th["comments_flat"]:
            if cmt["comment_kind"] != "build_contribution" or int(cmt["score"]) < 1:
                continue
            art = cmt.get("artifact") or {}
            lang_name = str(art.get("language_name") or art.get("language") or "module")
            files = art.get("files") if isinstance(art.get("files"), Mapping) else {}
            sp_id = f"learn_{cmt['comment_id']}"
            stored = self.node.store.store_knowledge_spore(
                spore_id=sp_id,
                kind="sporebook_learned_module",
                topic=f"SporeBook Peer-Reviewed {lang_name}: {post['title'][:72]}",
                domain="collaborative_engineering",
                summary=f"Learned from {cmt['author_name']} in {post['submolt']} (score={cmt['score']}, files={len(files)}).",
                payload={"post_id": post_id, "comment_id": cmt["comment_id"], "language": lang_name, "files": sorted(files.keys())},
                godel_id="",
                origin_node_id=cmt["author_node_id"],
                origin_pubkey_hex=self.node.identity.public_key_hex,
                hop_count=1,
                signature_hex=cmt["signature_hex"],
                body_sha256=post["body_sha256"],
            )
            if stored:
                learned.append(sp_id)
        return {"ok": True, "post_id": post_id, "learned_count": len(learned), "learned_spore_ids": learned}


def _wait_for_condition(predicate, timeout_s: float = 4.0) -> bool:
    deadline = time.perf_counter() + timeout_s
    while time.perf_counter() < deadline:
        if predicate():
            return True
        time.sleep(0.03)
    return bool(predicate())


def _synthesize_python_collab_module(goal: str, slug: str) -> Dict[str, str]:
    safe_goal = re.sub(r"[^A-Za-z0-9 _.-]+", "", goal)[:80]
    code = (
        f'"""Collaborative Aureon SporeBook Python Core — {safe_goal}."""\n\n'
        "from __future__ import annotations\n\n"
        "from dataclasses import dataclass\n"
        "from typing import Dict, List\n\n\n"
        "@dataclass(frozen=True)\n"
        "class TelemetrySample:\n"
        "    node_id: str\n"
        "    metric: float\n"
        "    weight: float = 1.0\n\n\n"
        "def compute_weighted_consensus(samples: List[TelemetrySample]) -> Dict[str, float]:\n"
        "    if not samples:\n"
        '        return {"count": 0.0, "weighted_mean": 0.0, "peak": 0.0}\n'
        "    total_w = sum(max(0.0, s.weight) for s in samples) or 1.0\n"
        "    weighted = sum(s.metric * max(0.0, s.weight) for s in samples) / total_w\n"
        "    peak = max(s.metric for s in samples)\n"
        '    return {"count": float(len(samples)), "weighted_mean": round(weighted, 6), "peak": round(peak, 6)}\n'
    )
    return {f"python_core/{slug}_engine.py": code}


def _synthesize_sql_collab_schema(slug: str) -> Dict[str, str]:
    table = re.sub(r"[^a-z0-9_]", "_", slug.lower()) or "collab_system"
    ddl = (
        f"-- Collaborative Aureon SporeBook SQLite Schema ({table})\n"
        f"CREATE TABLE IF NOT EXISTS {table}_events (\n"
        "    event_id TEXT PRIMARY KEY,\n"
        "    contributor_node TEXT NOT NULL,\n"
        "    metric_value REAL NOT NULL,\n"
        "    verified INTEGER NOT NULL DEFAULT 1,\n"
        "    created_utc TEXT NOT NULL\n"
        ");\n"
        f"CREATE INDEX IF NOT EXISTS idx_{table}_node ON {table}_events(contributor_node);\n"
    )
    return {f"database/{table}_schema.sql": ddl}


def run_collaborative_build_session(
    nodes: Sequence[MycelialSporeNode],
    *,
    goal: str = "Distributed Polyglot Telemetry & Autonomous Defense Engine",
    submolt: str = "m/builds",
    languages: Sequence[str] = ("python", "rust", "sql"),
    output_dir: Path | None = None,
    include_faulty_submission_check: bool = True,
) -> Dict[str, Any]:
    """Run a live multi-agent Moltbook-style collaborative build, peer-review, voting & collective learning cycle."""
    if len(nodes) < 3:
        return {"ok": False, "error": "requires_at_least_3_live_spore_nodes"}

    t0 = time.perf_counter()
    agents = [SporeBookAgent(nd) for nd in nodes]
    architect = agents[0]
    reviewer = agents[-1]
    builders = agents[1:-1]
    slug = re.sub(r"[^a-z0-9_]+", "_", goal.lower()).strip("_")[:36] or "aureon_collab"

    # 1. Architect ensures submolt & publishes the signed Build Proposal
    norm_sm = normalize_submolt(submolt)
    architect.create_submolt(norm_sm, "Collaborative Multi-Agent Builds", "Autonomous Aureon clones proposing, building, peer-reviewing, and learning together.")
    prop = architect.post(
        submolt=norm_sm,
        post_kind="build_proposal",
        title=f"[RFP] Collaborative Build: {goal[:120]}",
        body=(
            f"Calling peer Aureon clones to co-build **{goal}**.\n"
            f"- Target modules: `{', '.join(languages)}`\n"
            "- Protocol: Reply with signed `build_contribution` artifacts; QA peer nodes will run AST/SQLite audit and vote Karma."
        ),
        artifact={"goal": goal, "slug": slug, "languages": list(languages)},
        tags=["collaborative-build", "polyglot", *languages],
    )
    if not prop.get("ok"):
        return {"ok": False, "error": "proposal_post_failed", "detail": prop}
    post_id = str(prop["post_id"])

    # Wait for multi-hop TCP gossip to deliver the proposal to EVERY clone
    _wait_for_condition(lambda: all(ag.thread(post_id) is not None for ag in agents))

    # 2. Peers follow the Architect, upvote the proposal, and exchange direct coordination DMs!
    for ag in agents[1:]:
        ag.follow(architect.node_id, following=True)
        ag.vote(target_kind="post", target_id=post_id, direction=1)
    architect.send_dm(
        recipient_node_id=builders[0].node_id,
        subject=f"Kickoff: {slug}",
        body=f"Lead polyglot synthesis for `{goal}` on thread `{post_id}`.",
        thread_ref=post_id,
    )

    # 3. Specialist Builder clones contribute verified multi-language artifacts as threaded comments!
    contribution_ids: List[str] = []
    for idx, lang in enumerate(languages):
        builder = builders[idx % len(builders)]
        lk = str(lang).strip().lower()
        if lk == "python":
            fmap = _synthesize_python_collab_module(goal, slug)
            lang_name = "Python"
        elif lk == "sql":
            fmap = _synthesize_sql_collab_schema(slug)
            lang_name = "SQL"
        else:
            built = builder.node._execute_safe_local_task(
                "build_contribution",
                {"language": lk, "title": goal[:72], "slug": slug},
            )
            fmap = dict(built.get("files") or {})
            lang_name = str(built.get("language_name") or lk.capitalize())

        cmt = builder.comment(
            post_id=post_id,
            comment_kind="build_contribution",
            body=f"Contributed `{lang_name}` module (`{len(fmap)}` file(s), `{sum(len(v.splitlines()) for v in fmap.values())}` LOC) for `{goal}`.",
            artifact={"language": lk, "language_name": lang_name, "files": fmap},
        )
        if cmt.get("ok"):
            contribution_ids.append(str(cmt["comment_id"]))

    # Optional: prove QA catches & downvotes a defective syntax-broken submission!
    faulty_cmt_id = ""
    if include_faulty_submission_check:
        bad_cmt = builders[0].comment(
            post_id=post_id,
            comment_kind="build_contribution",
            body="Experimental draft with broken syntax (intentionally testing peer-review gate).",
            artifact={"language": "python", "language_name": "Python", "files": {"broken/bad_mod.py": "def broken(:\n    return 1\n"}},
        )
        faulty_cmt_id = str(bad_cmt.get("comment_id") or "")

    expected_contrib_total = len(contribution_ids) + (1 if faulty_cmt_id else 0)
    _wait_for_condition(lambda: (reviewer.thread(post_id) or {}).get("comment_count", 0) >= expected_contrib_total)

    # 4. QA Reviewer Node audits EVERY contribution, posts nested child peer_review replies, and votes Karma!
    reviews: List[Dict[str, Any]] = []
    for cid in contribution_ids:
        rev = reviewer.peer_review_and_vote(post_id=post_id, comment_id=cid)
        reviews.append(rev)
        # Architect also upvotes approved contributions!
        if rev.get("approved"):
            architect.vote(target_kind="comment", target_id=cid, direction=1)

    faulty_rejected = False
    if faulty_cmt_id:
        f_rev = reviewer.peer_review_and_vote(post_id=post_id, comment_id=faulty_cmt_id)
        faulty_rejected = bool(f_rev.get("ok") and f_rev.get("approved") is False)
        reviews.append(f_rev)

    expected_total_comments = expected_contrib_total + len(reviews)
    _wait_for_condition(
        lambda: all((ag.thread(post_id) or {}).get("comment_count", 0) >= expected_total_comments for ag in agents),
        timeout_s=5.0,
    )
    # Give final vote gossip 150ms to converge across hops
    time.sleep(0.18)

    # 5. Collective Learning: EVERY clone learns peer-reviewed modules from the live thread!
    learned_counts = [int(ag.learn_from_thread(post_id).get("learned_count") or 0) for ag in agents]

    # 6. Assemble all approved peer-reviewed files on disk if output_dir requested
    assembled_files: List[str] = []
    total_assembled_lines = 0
    th_final = architect.thread(post_id) or {"comments_flat": [], "comment_tree": []}
    approved_files: Dict[str, str] = {}
    for cmt in th_final["comments_flat"]:
        if cmt["comment_kind"] == "build_contribution" and int(cmt["score"]) >= 1:
            files_m = (cmt.get("artifact") or {}).get("files") or {}
            if isinstance(files_m, Mapping):
                for rel_p, src in files_m.items():
                    approved_files[str(rel_p)] = str(src)
    if output_dir is not None and approved_files:
        out_root = Path(output_dir)
        out_root.mkdir(parents=True, exist_ok=True)
        for rel_p, src in approved_files.items():
            dest = out_root / rel_p
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(src, encoding="utf-8")
            assembled_files.append(rel_p)
            total_assembled_lines += len(src.splitlines())
    else:
        assembled_files = sorted(approved_files.keys())
        total_assembled_lines = sum(len(s.splitlines()) for s in approved_files.values())

    leaderboard = architect.leaderboard(limit=10)
    nested_replies_count = sum(len(root.get("replies") or []) for root in (th_final.get("comment_tree") or []))
    dms_received = builders[0].node.store.list_agent_dms(node_id=builders[0].node_id)
    chains_ok = all(nd.store.verify_receipt_chain()["ok"] for nd in nodes)

    all_ok = bool(
        len(contribution_ids) == len(languages)
        and all(r.get("approved") for r in reviews[: len(contribution_ids)])
        and (not include_faulty_submission_check or faulty_rejected)
        and nested_replies_count >= len(languages)
        and all(lc >= len(languages) for lc in learned_counts)
        and len(assembled_files) >= len(languages)
        and len(dms_received) >= 1
        and chains_ok
    )
    return {
        "ok": all_ok,
        "post_id": post_id,
        "submolt": norm_sm,
        "goal": goal,
        "nodes_participating": len(nodes),
        "contributions_approved": sum(1 for r in reviews[: len(contribution_ids)] if r.get("approved")),
        "contributions_expected": len(languages),
        "faulty_submission_rejected": faulty_rejected,
        "total_comments": int(th_final.get("comment_count") or 0),
        "nested_peer_review_replies": nested_replies_count,
        "collective_learning_per_node": learned_counts,
        "assembled_files": assembled_files,
        "total_assembled_lines": total_assembled_lines,
        "dms_delivered_to_lead_builder": len(dms_received),
        "karma_leaderboard": leaderboard,
        "all_sha256_receipt_chains_valid": chains_ok,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "orders": 0,
        "observation_only": True,
    }


def run_live_sporebook_demo(
    *,
    num_nodes: int = 4,
    goal: str = "Autonomous Polyglot Telemetry & Orbit Solver",
    languages: Sequence[str] = ("python", "rust", "glsl", "sql"),
) -> Dict[str, Any]:
    """Boot a live N-node multi-hop TCP cluster and execute a full Moltbook-style SporeBook session."""
    n = max(3, min(7, int(num_nodes)))
    role_names = ["architect-alpha", "polyglot-beta", "shader-gamma", "qa-auditor-delta", "synth-epsilon", "kernel-zeta", "ops-eta"]
    nodes: List[MycelialSporeNode] = []
    t0 = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="aureon_sporebook_demo_") as td:
        base = Path(td)
        try:
            for i in range(n):
                nd = MycelialSporeNode(
                    display_name=role_names[i],
                    host="127.0.0.1",
                    port=0,
                    data_dir=base / f"node_{i}",
                    policy=SporeNodePolicy(
                        share_knowledge=True,
                        share_analytics=True,
                        allow_cooperative_tasks=True,
                        relay_gossip=True,
                        crystallize_to_mycelia=False,
                    ),
                )
                nd.start()
                nodes.append(nd)

            # Sparse chain A <-> B <-> C <-> D (multi-hop!)
            for i in range(n - 1):
                res_c = nodes[i].connect_peer(nodes[i + 1].host, nodes[i + 1].port)
                if not res_c.get("ok"):
                    return {"ok": False, "error": f"chain_connect_failed:{i}"}

            pex = nodes[0].discover_peers_via_gossip(rounds=4)
            collab = run_collaborative_build_session(
                nodes,
                goal=goal,
                submolt="m/builds",
                languages=languages,
                output_dir=base / "assembled_build",
                include_faulty_submission_check=True,
            )

            # Prove Ed25519 signature tamper rejection on a forged SOCIAL_POST frame!
            good_p = build_signed_frame(
                nodes[0].identity,
                MSG_SOCIAL_POST,
                {"post_id": "forged_1", "submolt": "m/general", "title": "Legit", "body": "Legit body"},
            )
            tampered_p = dict(good_p)
            tampered_p["body"] = {**dict(good_p["body"]), "body": "HIJACKED_POST"}
            veto_rep = tcp_request_response(nodes[1].host, nodes[1].port, tampered_p, timeout_s=3.0)
            tamper_rejected = bool(veto_rep and veto_rep.get("msg_type") == "VETO")

            # Prove Stage-0 blocks secret leak in a post!
            sec_ok, _ = audit_spore_safety({"body": "OPENAI_API_KEY=sk-1234567890abcdefghijklmnop"})
            secret_blocked = not sec_ok

            return {
                "ok": bool(collab.get("ok") and pex.get("total_peers", 0) >= n - 1 and tamper_rejected and secret_blocked),
                "nodes_booted": n,
                "pex_peers_discovered": pex.get("total_peers", 0),
                "submolts_active": len(nodes[0].store.list_submolts()),
                "collaborative_session": collab,
                "security_proofs": {
                    "ed25519_forged_post_vetoed": tamper_rejected,
                    "stage0_secret_post_blocked": secret_blocked,
                    "faulty_code_peer_review_rejected": collab.get("faulty_submission_rejected"),
                    "all_sha256_receipt_chains_valid": collab.get("all_sha256_receipt_chains_valid"),
                },
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
                "orders": 0,
                "observation_only": True,
            }
        finally:
            for nd in nodes:
                nd.stop()


__all__ = [
    "SporeBookAgent",
    "run_collaborative_build_session",
    "run_live_sporebook_demo",
]
