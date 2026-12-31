#!/usr/bin/env python3
"""End-to-end live TCP verification for Aureon-OS Mycelial P2P Spore-Node Mesh.

Tests real multi-node TCP sockets (no mocked sockets), Ed25519 cryptographic signing,
Stage-0 secret/malware exfiltration veto, multi-hop PEX peer allocation, epidemic knowledge
relay, polyglot learner auto-relay, LimeWire/BearShare decentralized FTS5 search, opt-in
policy controls, distributed cooperative neural MapReduce across remote TCP neurons,
SQLite WAL restart persistence, Flagship LLM Mode A6e routing, and `aureon mesh` CLI.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

import aureon.p2p.mesh_bridge as mesh_bridge
from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
from aureon.intelligence.polyglot_language_learner import learn_language_on_the_fly
from aureon.p2p import (
    MycelialSporeNode,
    SporeNodeIdentity,
    SporeNodePolicy,
    audit_spore_safety,
    build_signed_frame,
    run_live_multi_node_mesh_demo,
    run_mesh_cli,
    tcp_request_response,
    verify_signed_frame,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _wait_until(predicate, timeout_s: float = 4.0, step_s: float = 0.04) -> bool:
    deadline = time.perf_counter() + timeout_s
    while time.perf_counter() < deadline:
        if predicate():
            return True
        time.sleep(step_s)
    return bool(predicate())


def _make_node(base: Path, name: str, *, policy: SporeNodePolicy | None = None) -> MycelialSporeNode:
    nd = MycelialSporeNode(
        display_name=name,
        host="127.0.0.1",
        port=0,
        data_dir=base / name,
        policy=policy
        or SporeNodePolicy(
            share_knowledge=True,
            share_analytics=True,
            allow_cooperative_tasks=True,
            relay_gossip=True,
            crystallize_to_mycelia=False,
        ),
    )
    nd.start()
    return nd


def test_ed25519_signing_float_canonicalization_and_stage0_veto(tmp_path: Path) -> None:
    ident = SporeNodeIdentity.load_or_create(tmp_path / "id_a", display_name="alpha")
    frame = build_signed_frame(
        ident,
        "KNOWLEDGE_SPORE",
        {"spore_id": "sp1", "topic": "GPNC", "summary": "1.75-bit compression", "score": 0.987654321},
    )
    v_ok, v_reason = verify_signed_frame(frame)
    assert v_ok is True and v_reason == "ok"

    # Bit-flip tamper must fail verification
    tampered = dict(frame)
    tampered["body"] = {**dict(frame["body"]), "summary": "TAMPERED_DATA"}
    v_bad, bad_reason = verify_signed_frame(tampered)
    assert v_bad is False and bad_reason != "ok"

    # Stage-0 fail-closed secret & malware filter
    for bad_payload in (
        {"summary": "OPENAI_API_KEY=sk-1234567890abcdefghijklmnop"},
        {"summary": "-----BEGIN PRIVATE KEY----- MIIEv..."},
        {"summary": "run os.system('rm -rf /') now"},
        {"summary": "eval(user_code)"},
    ):
        safe, _why = audit_spore_safety(bad_payload)
        assert safe is False, f"Expected Stage-0 veto on {bad_payload}"


def test_three_node_chain_pex_discovery_epidemic_relay_and_mesh_search(tmp_path: Path) -> None:
    nodes = [_make_node(tmp_path, n) for n in ("spore_a", "spore_b", "spore_c")]
    a, b, c = nodes
    try:
        # Chain topology only: A <-> B <-> C (A does not directly connect to C!)
        assert a.connect_peer(b.host, b.port)["ok"] is True
        assert b.connect_peer(c.host, c.port)["ok"] is True

        # Multi-hop PEX gossip lets A discover C via B
        pex = a.discover_peers_via_gossip(rounds=3)
        assert pex["ok"] is True
        assert pex["total_peers"] >= 2
        known_ids = {p["node_id"] for p in a.store.list_peers()}
        assert c.identity.node_id in known_ids

        # Broadcast knowledge from A -> must propagate across B to C and suppress loops
        bcast = a.broadcast_knowledge(
            topic="Fresnel OCDM ChirpBus",
            summary="36-channel prime-slot Discrete Fresnel optical/Ethernet carrier bus achieving +14.9 dB SNR.",
            domain="networking",
            kind="research_finding",
            payload={"channels": 36, "snr_db": 14.908},
            ttl=4,
        )
        assert bcast["ok"] is True
        assert _wait_until(lambda: all(nd.store.counts()["knowledge_spores"] >= 1 for nd in nodes))

        # Verify every node holds the verified spore AND valid SHA-256 receipt chain
        for nd in nodes:
            assert nd.store.counts()["knowledge_spores"] == 1
            chain = nd.store.verify_receipt_chain()
            assert chain["ok"] is True
            assert chain["entries"] >= 1

        # LimeWire/BearShare multi-hop decentralized FTS5 search from C!
        search_res = c.search_mesh("Fresnel ChirpBus", ttl=3, limit=10)
        assert search_res["ok"] is True
        assert search_res["hits_count"] >= 1
        assert any("Fresnel" in h["topic"] for h in search_res["hits"])

        # Live TCP tamper rejection directly against node B
        good = build_signed_frame(
            a.identity,
            "KNOWLEDGE_SPORE",
            {"spore_id": "bad_1", "topic": "ok", "summary": "ok"},
        )
        tampered = dict(good)
        tampered["body"] = {**dict(good["body"]), "summary": "MALICIOUS_OVERRIDE"}
        rep = tcp_request_response(b.host, b.port, tampered, timeout_s=3.0)
        assert rep is not None and rep["msg_type"] == "VETO"
    finally:
        for nd in nodes:
            nd.stop()


def test_polyglot_learner_auto_relays_to_remote_clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    node_a = _make_node(tmp_path, "learner_a")
    node_b = _make_node(tmp_path, "clone_b")
    try:
        assert node_a.connect_peer(node_b.host, node_b.port)["ok"] is True
        monkeypatch.setattr(mesh_bridge, "_LOCAL_NODE", node_a)

        lang_store = tmp_path / "learned_languages.json"
        prof = learn_language_on_the_fly("quantumscript", allow_network=False, store_path=lang_store)
        assert prof["newly_learned"] is True
        assert prof.get("p2p_mesh_relay", {}).get("ok") is True

        assert _wait_until(lambda: node_b.store.counts()["knowledge_spores"] >= 1)
        hits = node_b.store.search_knowledge_spores("Quantumscript", limit=5)
        assert len(hits) >= 1
        assert "Quantumscript" in hits[0]["topic"]
    finally:
        monkeypatch.setattr(mesh_bridge, "_LOCAL_NODE", None)
        node_a.stop()
        node_b.stop()


def test_opt_in_policies_analytics_and_distributed_neural_mapreduce(tmp_path: Path) -> None:
    coord = _make_node(tmp_path, "coord")
    worker1 = _make_node(tmp_path, "neuron_1")
    worker2 = _make_node(tmp_path, "neuron_2")
    private_node = _make_node(
        tmp_path,
        "private_optout",
        policy=SporeNodePolicy(
            share_knowledge=True,
            share_analytics=False,
            allow_cooperative_tasks=False,
            relay_gossip=True,
            crystallize_to_mycelia=False,
        ),
    )
    nodes = [coord, worker1, worker2, private_node]
    try:
        for peer in (worker1, worker2, private_node):
            assert coord.connect_peer(peer.host, peer.port)["ok"] is True

        # Opt-out enforcement: private_node refuses cooperative tasks AND refuses broadcasting analytics
        deny_ana = private_node.broadcast_analytics(metric_kind="build_scale", metrics={"total_lines": 100})
        assert deny_ana["ok"] is False

        deny_task = coord.delegate_cooperative_task(
            task_type="math_compute",
            payload={"expression": "6 * 7"},
            target_peer={"host": private_node.host, "port": private_node.port},
        )
        assert deny_task["ok"] is False
        assert deny_task.get("vetoed") is True

        # Unauthorized task type MUST be rejected by worker1 even when tasks are enabled
        bad_task = coord.delegate_cooperative_task(
            task_type="shell_exec",
            payload={"cmd": "whoami"},
            target_peer={"host": worker1.host, "port": worker1.port},
        )
        assert bad_task["ok"] is False
        assert bad_task.get("vetoed") is True

        # Safe whitelisted cooperative tasks on remote TCP neurons
        math_res = coord.delegate_cooperative_task(
            task_type="math_compute",
            payload={"expression": "(12 ** 2) + sqrt(144)"},
            target_peer={"host": worker1.host, "port": worker1.port},
        )
        assert math_res["ok"] is True
        assert abs(float(math_res["result"]["result"]) - 156.0) < 1e-9

        # Unsafe function call inside math_compute MUST be vetoed at AST level
        bad_math = coord.delegate_cooperative_task(
            task_type="math_compute",
            payload={"expression": "open('secret.txt')"},
            target_peer={"host": worker1.host, "port": worker1.port},
        )
        assert bad_math["ok"] is False
        assert bad_math.get("vetoed") is True

        hash_res = coord.delegate_cooperative_task(
            task_type="hash_verify",
            payload={"chunks": ["aureon-mycelial-spore", "ed25519-chain"]},
            target_peer={"host": worker2.host, "port": worker2.port},
        )
        assert hash_res["ok"] is True
        assert hash_res["result"]["chunk_count"] == 2
        assert len(str(hash_res["result"]["merkle_root"])) == 64

        poly_res = coord.delegate_cooperative_task(
            task_type="polyglot_learn",
            payload={"language": "crystal"},
            target_peer={"host": worker1.host, "port": worker1.port},
        )
        assert poly_res["ok"] is True
        assert poly_res["result"]["name"] == "Crystal"

        scale_res = coord.delegate_cooperative_task(
            task_type="scale_metrics",
            payload={"code": "def f(x):\n    return x * x\n", "filename": "calc.py", "lang": "python"},
            target_peer={"host": worker2.host, "port": worker2.port},
        )
        assert scale_res["ok"] is True
        assert int(scale_res["result"]["totals"]["total_lines"]) >= 2

        # Distributed Neural MapReduce across live remote TCP neurons!
        nums = list(range(1, 301))
        mr_sq = coord.run_distributed_neural_mapreduce(operation="sum_squares", items=nums)
        assert mr_sq["ok"] is True
        assert mr_sq["reduced_result"]["sum_squares"] == sum(x * x for x in nums)
        assert len(mr_sq["remote_neurons_used"]) >= 2

        mr_pr = coord.run_distributed_neural_mapreduce(operation="prime_count", items=list(range(1, 201)))
        assert mr_pr["ok"] is True
        assert mr_pr["reduced_result"]["prime_count"] == 46  # exact number of primes <= 200

        mr_wf = coord.run_distributed_neural_mapreduce(
            operation="word_freq",
            items=["aureon mesh spore", "spore neural mesh", "aureon p2p mesh"],
        )
        assert mr_wf["ok"] is True
        assert mr_wf["reduced_result"]["top_terms"]["mesh"] == 3

        mr_mm = coord.run_distributed_neural_mapreduce(operation="min_max_mean", items=[10, 20, 30, 40, 50])
        assert mr_mm["ok"] is True
        assert mr_mm["reduced_result"]["min"] == 10
        assert mr_mm["reduced_result"]["max"] == 50
        assert abs(float(mr_mm["reduced_result"]["mean"]) - 30.0) < 1e-6

        # Open-source analytics rollup across opt-in nodes
        worker1.broadcast_analytics(metric_kind="build_scale", metrics={"total_lines": 1500, "builds_count": 1, "languages": ["python", "rust"]})
        worker2.broadcast_analytics(metric_kind="build_scale", metrics={"total_lines": 2500, "builds_count": 2, "languages": ["zig", "glsl"]})
        assert _wait_until(lambda: coord.store.counts()["analytics_spores"] >= 2)
        agg = coord.store.aggregate_mesh_analytics()
        assert agg["mesh_total_lines_reported"] >= 4000
        assert "rust" in agg["mesh_languages_observed"]
        assert "zig" in agg["mesh_languages_observed"]
    finally:
        for nd in nodes:
            nd.stop()


def test_sqlite_wal_restart_persistence_and_receipt_chain(tmp_path: Path) -> None:
    node_dir = tmp_path / "persistent_spore"
    n1 = MycelialSporeNode(
        display_name="belfast-prime",
        host="127.0.0.1",
        port=0,
        data_dir=node_dir,
        policy=SporeNodePolicy(crystallize_to_mycelia=False),
    )
    n1.start()
    orig_id = n1.identity.node_id
    orig_pub = n1.identity.public_key_hex
    n1.broadcast_knowledge(
        topic="Persistent Mycelia Spore",
        summary="Survives clean restart with intact Ed25519 identity and SHA-256 chain.",
        domain="persistence",
    )
    n1.stop()

    # Re-instantiate fresh node on the same data_dir
    n2 = MycelialSporeNode(
        display_name="belfast-prime",
        host="127.0.0.1",
        port=0,
        data_dir=node_dir,
        policy=SporeNodePolicy(crystallize_to_mycelia=False),
    )
    n2.start()
    try:
        assert n2.identity.node_id == orig_id
        assert n2.identity.public_key_hex == orig_pub
        assert n2.store.counts()["knowledge_spores"] == 1
        assert n2.store.verify_receipt_chain()["ok"] is True

        # Tamper directly with the SQLite receipt table -> cryptographic chain MUST catch it!
        with n2.store._connect() as conn:
            conn.execute("UPDATE receipt_chain SET event_type = 'forged_event' WHERE seq = 1")
        tampered_chain = n2.store.verify_receipt_chain()
        assert tampered_chain["ok"] is False
        assert tampered_chain["broken_seq"] == 1
    finally:
        n2.stop()


def test_flagship_llm_mode_a6e_and_mesh_cli_end_to_end() -> None:
    demo = run_live_multi_node_mesh_demo(num_nodes=3)
    assert demo["ok"] is True
    assert demo["security_proofs"]["ed25519_tamper_rejected"] is True
    assert demo["security_proofs"]["stage0_secret_leak_blocked"] is True
    assert demo["security_proofs"]["all_sha256_receipt_chains_valid"] is True

    # Flagship LLM Mode A6e natural-language routing
    llm = FlagshipAureonLLM(backend="ollama", allow_network=False)
    out = llm.complete(
        [{"role": "user", "content": "run a live multi-node mycelial p2p spore node mesh demo"}],
        enable_on_the_fly=True,
        peer_id="test_p2p_mesh",
    )
    assert out["ok"] is True
    assert out["mode"] == "mycelial_p2p_spore_mesh"
    assert out["orders"] == 0
    assert out["observation_only"] is True
    assert out["mesh_receipt"]["ok"] is True

    # CLI direct runner + subprocess `aureon mesh demo --nodes 3 --json`
    cli_st = run_mesh_cli("status")
    assert cli_st["ok"] is True

    env = {**os.environ, "AUREON_DISABLE_WINDOW_SPAWN": "1", "PYTHONUTF8": "1"}
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "aureon_llm.py"), "mesh", "demo", "--nodes", "3", "--json"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert proc.returncode == 0, f"CLI mesh demo failed: {proc.stderr}\n{proc.stdout}"
    parsed = json.loads(proc.stdout.strip())
    assert parsed["ok"] is True
    assert parsed["nodes_booted"] == 3
    assert parsed["distributed_neural_mapreduce"]["ok"] is True


def test_five_node_four_hop_chain_and_mid_flight_neuron_fault_tolerance(tmp_path: Path) -> None:
    """Prove 4-hop chain propagation (A->B->C->D->E) AND graceful failover when a remote neuron drops offline."""
    nodes = [_make_node(tmp_path, f"chain_{i}") for i in range(5)]
    try:
        # Linear chain: 0 <-> 1 <-> 2 <-> 3 <-> 4 (4 hops from node 0 to node 4!)
        for i in range(4):
            assert nodes[i].connect_peer(nodes[i + 1].host, nodes[i + 1].port)["ok"] is True

        # Broadcast from node 0 with TTL=5 -> MUST reach node 4 across 4 TCP hops!
        res_sp = nodes[0].broadcast_knowledge(
            topic="Four-Hop Universal Spore Allocation",
            summary="Signed knowledge spore traversing 4 live TCP hops across an Aureon clone chain.",
            domain="distributed_mesh",
            ttl=5,
        )
        assert res_sp["ok"] is True
        assert _wait_until(lambda: nodes[4].store.counts()["knowledge_spores"] >= 1, timeout_s=5.0)
        assert all(nd.store.counts()["knowledge_spores"] == 1 for nd in nodes)

        # Now discover all peers from node 0, then KILL node 3 mid-flight!
        pex = nodes[0].discover_peers_via_gossip(rounds=4)
        assert pex["total_peers"] >= 4
        nodes[3].stop()

        # Distributed neural MapReduce MUST still succeed cleanly with exact answer despite dead neuron,
        # including workloads exceeding 4096 * n_workers (25,000 items -> multi-wave round-robin sharding)!
        nums = list(range(1, 25_001))
        mr = nodes[0].run_distributed_neural_mapreduce(operation="sum_squares", items=nums)
        assert mr["ok"] is True
        assert mr["reduced_result"]["sum_squares"] == sum(x * x for x in nums)
        mr_pr = nodes[0].run_distributed_neural_mapreduce(operation="prime_count", items=nums)
        assert mr_pr["ok"] is True
        assert mr_pr["reduced_result"]["prime_count"] == 2762
    finally:
        for nd in nodes:
            nd.stop()
