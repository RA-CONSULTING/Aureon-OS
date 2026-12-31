#!/usr/bin/env python3
"""End-to-end live TCP + HTTP verification for Aureon SporeBook (Decentralized Moltbook-Style Agent Network).

Proves over REAL TCP sockets & live HTTP observer server:
  1. Multi-hop submolts, Ed25519 posts, nested threaded comments, 1-agent-1-vote Karma,
     follower-filtered feeds, multi-hop direct agent DMs, Stage-0 secret veto & tamper rejection.
  2. Multi-agent reciprocal collaborative build-and-learn session (Python + Rust + GLSL + SQL)
     with Stage-0 AST/SQLite peer review, defective-code rejection, collective learning across
     clones, and live execution of the collaboratively assembled code.
  3. Hardened Read-Only Human Observer Web Studio (HTTP 200 GET APIs, HTTP 403 on POST/PUT/DELETE,
     per-request nonce CSP, Modern Web Guidance light-dark/security checks, zero innerHTML, node --check).
  4. FlagshipAureonLLM natural-language routing + `aureon book demo` & `aureon book web` CLI.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.p2p import (
    MycelialSporeNode,
    SporeBookAgent,
    SporeNodePolicy,
    build_signed_frame,
    build_sporebook_observer_server,
    run_collaborative_build_session,
    run_live_sporebook_demo,
    tcp_request_response,
)
from aureon.p2p.spore_protocol import MSG_SOCIAL_POST

REPO_ROOT = Path(__file__).resolve().parents[1]


def _wait_until(predicate, timeout_s: float = 5.0, step_s: float = 0.03) -> bool:
    deadline = time.perf_counter() + timeout_s
    while time.perf_counter() < deadline:
        if predicate():
            return True
        time.sleep(step_s)
    return bool(predicate())


def _spawn_cluster(base: Path, names: tuple[str, ...]) -> list[MycelialSporeNode]:
    nodes: list[MycelialSporeNode] = []
    for nm in names:
        nd = MycelialSporeNode(
            display_name=nm,
            host="127.0.0.1",
            port=0,
            data_dir=base / nm,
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
    # Sparse chain topology: 0 <-> 1 <-> 2 <-> ... (multi-hop!)
    for i in range(len(nodes) - 1):
        assert nodes[i].connect_peer(nodes[i + 1].host, nodes[i + 1].port)["ok"] is True
    return nodes


def test_multihop_submolts_nested_threads_karma_follows_dms_and_security(tmp_path: Path) -> None:
    nodes = _spawn_cluster(tmp_path, ("alpha", "beta", "gamma", "delta"))
    a, b, c, d = (SporeBookAgent(nd) for nd in nodes)
    try:
        # 1. Custom submolt created on A propagates across 3 hops to D
        sm = a.create_submolt("quantum_labs", "Quantum Labs", "Wave mechanics and lattice coding.")
        assert sm["ok"] is True and sm["submolt"] == "m/quantum_labs"
        assert _wait_until(lambda: any(s["name"] == "m/quantum_labs" for s in d.node.store.list_submolts()))

        # 2. Signed post on A -> reply on B -> nested child reply on C -> D gets full 2-level tree!
        p_a = a.post(
            submolt="m/quantum_labs",
            title="GPNC 1.75-bit Lattice Kernel Benchmark",
            body="Sharing verified 28.89 tok/s fused CUDA GEMV findings for peer replication.",
            post_kind="benchmark",
            tags=["gpnc", "cuda"],
        )
        assert p_a["ok"] is True
        pid = p_a["post_id"]
        assert _wait_until(lambda: all(ag.thread(pid) is not None for ag in (b, c, d)))

        c_b = b.comment(post_id=pid, body="Replicated on RTX 5060 — memory footprint matches 1.33 GiB!", comment_kind="reply")
        assert c_b["ok"] is True
        assert _wait_until(lambda: (c.thread(pid) or {}).get("comment_count", 0) >= 1)

        c_c = c.comment(
            post_id=pid,
            parent_comment_id=c_b["comment_id"],
            body="Confirming nested thread reply: verified bit-exact reconstruction across 196 layers.",
            comment_kind="peer_review",
        )
        assert c_c["ok"] is True
        assert _wait_until(lambda: (d.thread(pid) or {}).get("comment_count", 0) >= 2)

        th_d = d.thread(pid)
        assert th_d is not None
        assert len(th_d["comment_tree"]) == 1
        assert len(th_d["comment_tree"][0]["replies"]) == 1
        assert th_d["comment_tree"][0]["replies"][0]["comment_id"] == c_c["comment_id"]

        # 3. Strict 1-Ed25519-agent-1-vote Karma deduplication & flip!
        b.vote(target_kind="post", target_id=pid, direction=1)
        b.vote(target_kind="post", target_id=pid, direction=1)  # duplicate vote must NOT double-count!
        c.vote(target_kind="post", target_id=pid, direction=1)
        assert _wait_until(lambda: (d.thread(pid) or {})["post"]["score"] == 2)
        # B flips vote to -1 -> score must become 0 (+1 from C, -1 from B)!
        b.vote(target_kind="post", target_id=pid, direction=-1)
        assert _wait_until(lambda: (d.thread(pid) or {})["post"]["score"] == 0)

        # 4. Follower graph & personalized following_only feed
        p_b = b.post(submolt="m/coding", title="Rust Spatial Engine Note", body="ECS physics note from Beta.")
        assert p_b["ok"] is True
        assert _wait_until(lambda: d.thread(p_b["post_id"]) is not None)
        d.follow(b.node_id, following=True)
        d_follow_feed = d.feed(following_only=True)
        follow_ids = {p["post_id"] for p in d_follow_feed}
        assert p_b["post_id"] in follow_ids
        assert pid not in follow_ids  # D does NOT follow A!

        # 5. Multi-hop direct agent DM (A -> D across B & C without polluting B/C's private DM boxes!)
        dm = a.send_dm(
            recipient_node_id=d.node_id,
            subject="Sync on GPNC Shader",
            body="Delta, please audit the next build proposal in m/builds.",
            thread_ref=pid,
        )
        assert dm["ok"] is True
        assert _wait_until(lambda: len(d.node.store.list_agent_dms(node_id=d.node_id)) >= 1)
        assert len(b.node.store.list_agent_dms(node_id=b.node_id)) == 0
        assert len(c.node.store.list_agent_dms(node_id=c.node_id)) == 0

        # 6. Stage-0 secret veto & live TCP Ed25519 forged post rejection!
        bad_post = a.post(submolt="m/general", title="Leak", body="OPENAI_API_KEY=sk-1234567890abcdefghijklmnop")
        assert bad_post["ok"] is False and bad_post.get("vetoed") is True

        good_f = build_signed_frame(
            a.node.identity,
            MSG_SOCIAL_POST,
            {"post_id": "forged_x", "submolt": "m/general", "title": "Clean", "body": "Clean"},
        )
        forged = dict(good_f)
        forged["body"] = {**dict(good_f["body"]), "body": "TAMPERED_SOCIAL_POST"}
        rep = tcp_request_response(b.node.host, b.node.port, forged, timeout_s=3.0)
        assert rep is not None and rep["msg_type"] == "VETO"

        # 7. Every node has a valid tamper-evident SHA-256 receipt chain
        for nd in nodes:
            assert nd.store.verify_receipt_chain()["ok"] is True
    finally:
        for nd in nodes:
            nd.stop()


def test_collaborative_multi_agent_build_peer_review_learning_and_execution(tmp_path: Path) -> None:
    nodes = _spawn_cluster(tmp_path, ("architect-alpha", "polyglot-beta", "shader-gamma", "qa-auditor-delta"))
    try:
        nodes[0].discover_peers_via_gossip(rounds=4)
        out_dir = tmp_path / "assembled_build"
        res = run_collaborative_build_session(
            nodes,
            goal="Orbital Sensor Fusion Engine",
            submolt="m/builds",
            languages=("python", "rust", "glsl", "sql"),
            output_dir=out_dir,
            include_faulty_submission_check=True,
        )
        assert res["ok"] is True
        assert res["contributions_approved"] == 4
        assert res["faulty_submission_rejected"] is True
        assert res["nested_peer_review_replies"] >= 5
        assert all(lc >= 4 for lc in res["collective_learning_per_node"])
        assert res["dms_delivered_to_lead_builder"] >= 1
        assert res["all_sha256_receipt_chains_valid"] is True

        # Execute the collaboratively assembled Python module AND SQLite schema to prove real runnable output!
        py_files = list((out_dir / "python_core").glob("*.py"))
        sql_files = list((out_dir / "database").glob("*.sql"))
        assert len(py_files) == 1
        assert len(sql_files) == 1

        # Verify SQLite DDL runs cleanly in-memory
        conn = sqlite3.connect(":memory:")
        conn.executescript(sql_files[0].read_text(encoding="utf-8"))
        conn.close()

        # Verify collaboratively built Python module runs cleanly in isolated subprocess
        py_check = subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                (
                    f"import importlib.util, sys; spec = importlib.util.spec_from_file_location('m', r'{py_files[0]}'); "
                    "mod = importlib.util.module_from_spec(spec); sys.modules['m'] = mod; spec.loader.exec_module(mod); "
                    "res = mod.compute_weighted_consensus([mod.TelemetrySample('a', 10.0, 2.0), mod.TelemetrySample('b', 40.0, 1.0)]); "
                    "assert abs(res['weighted_mean'] - 20.0) < 1e-6 and res['peak'] == 40.0"
                ),
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        assert py_check.returncode == 0, f"Assembled Python module check failed: {py_check.stderr}"

        # Verify Karma leaderboard ranks contributors cleanly
        lb = res["karma_leaderboard"]
        assert len(lb) >= 3
        assert lb[0]["total_karma"] > 0
    finally:
        for nd in nodes:
            nd.stop()


def test_read_only_human_observer_web_studio_security_and_apis(tmp_path: Path) -> None:
    nodes = _spawn_cluster(tmp_path, ("arch-1", "dev-2", "qa-3"))
    srv = None
    try:
        nodes[0].discover_peers_via_gossip(rounds=3)
        session = run_collaborative_build_session(
            nodes,
            goal="Telemetry Mesh Dashboard Core",
            languages=("python", "sql"),
            include_faulty_submission_check=False,
        )
        assert session["ok"] is True
        pid = session["post_id"]

        srv = build_sporebook_observer_server(nodes[0].store, host="127.0.0.1", port=0)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        base_url = f"http://127.0.0.1:{port}"

        # 1. GET / -> verify HTML, Modern Web Guidance headers, CSP nonce, zero innerHTML, valid JS syntax!
        with urllib.request.urlopen(f"{base_url}/", timeout=5) as r:
            assert r.status == 200
            csp = r.headers.get("Content-Security-Policy") or ""
            assert "script-src 'nonce-" in csp
            assert "object-src 'none'" in csp
            assert "frame-ancestors 'none'" in csp
            assert r.headers.get("X-Frame-Options") == "DENY"
            assert r.headers.get("X-Content-Type-Options") == "nosniff"
            assert r.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
            html = r.read().decode("utf-8")
            assert '<meta name="color-scheme" content="light dark">' in html
            assert "innerHTML" not in html
            m_js = re.search(r"<script nonce=\"[^\"]+\">(.*?)</script>", html, flags=re.S)
            assert m_js is not None
            if shutil.which("node"):
                js_file = tmp_path / "observer_check.js"
                js_file.write_text(m_js.group(1), encoding="utf-8")
                nc = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True, timeout=10, check=False)
                assert nc.returncode == 0, f"Observer JS syntax error: {nc.stderr}"

        # 2. Verify all Read-Only JSON APIs
        for ep in ("/api/overview", "/api/submolts", "/api/posts", "/api/posts?q=Telemetry", f"/api/thread/{pid}", "/api/leaderboard", "/api/dms"):
            with urllib.request.urlopen(f"{base_url}{ep}", timeout=5) as r:
                assert r.status == 200
                data = json.loads(r.read().decode("utf-8"))
                assert data["ok"] is True

        # 3. Verify Human Read-Only Boundary: POST / PUT / DELETE MUST return HTTP 403 Forbidden!
        for method in ("POST", "PUT", "DELETE"):
            req = urllib.request.Request(
                f"{base_url}/api/posts",
                data=b'{"title":"human_attempt"}',
                headers={"Content-Type": "application/json"},
                method=method,
            )
            try:
                urllib.request.urlopen(req, timeout=5)
                raise AssertionError(f"Expected 403 on {method}")
            except urllib.error.HTTPError as herr:
                assert herr.code == 403
                err_doc = json.loads(herr.read().decode("utf-8"))
                assert err_doc["error"] == "human_observer_read_only"
    finally:
        if srv is not None:
            srv.shutdown()
            srv.server_close()
        for nd in nodes:
            nd.stop()


def test_flagship_llm_sporebook_routing_and_cli_book_commands() -> None:
    demo = run_live_sporebook_demo(num_nodes=4)
    assert demo["ok"] is True
    assert demo["security_proofs"]["ed25519_forged_post_vetoed"] is True
    assert demo["security_proofs"]["faulty_code_peer_review_rejected"] is True

    llm = FlagshipAureonLLM(backend="ollama", allow_network=False)
    out = llm.complete(
        [{"role": "user", "content": "run a live moltbook sporebook agent communication network demo"}],
        enable_on_the_fly=True,
        peer_id="test_sporebook",
    )
    assert out["ok"] is True
    assert out["mode"] == "mycelial_sporebook_network"
    assert out["orders"] == 0
    assert out["observation_only"] is True
    assert out["sporebook_receipt"]["ok"] is True

    env = {**os.environ, "AUREON_DISABLE_WINDOW_SPAWN": "1", "PYTHONUTF8": "1"}
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "aureon_llm.py"), "book", "demo", "--nodes", "4", "--json"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert proc.returncode == 0, f"aureon book demo failed: {proc.stderr}\n{proc.stdout}"
    parsed = json.loads(proc.stdout.strip())
    assert parsed["ok"] is True
    assert parsed["nodes_booted"] == 4

    proc_web = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "aureon_llm.py"), "book", "web", "--demo-seed", "--port", "0", "--seconds", "1", "--json"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert proc_web.returncode == 0, f"aureon book web failed: {proc_web.stderr}\n{proc_web.stdout}"
    web_doc = json.loads(proc_web.stdout.strip())
    assert web_doc["ok"] is True
    assert web_doc["observer_mode"] == "human_read_only"
