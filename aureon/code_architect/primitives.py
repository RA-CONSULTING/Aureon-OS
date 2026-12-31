"""
Primitives — the safe callables that skills can use
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Every self-written skill runs in a sandboxed exec context where the only
callables available are:

  • VM control primitives      (screenshot, click, type_text, hotkey, …)
  • Local agent primitives     (execute_shell via the SafeDesktopControl stub)
  • Skill library primitives   (call_skill — invoke another skill by name)
  • Cognitive primitives       (ai_reason, consult_queen, consult_pillars,
                                 synthesise_insight, remember, recall)
  • Math + time + random utils (deterministic, safe standard library)
  • Logging primitive          (emit_event)

Nothing else. No `open()` writes, no imports, no eval/exec, no __import__,
no network calls beyond what the VM control layer exposes.

The safe globals dict is assembled by `get_safe_globals(executor)` and
passed into exec() by the SkillExecutor.
"""

from __future__ import annotations

import json
import logging
import math
import random
import time
from typing import Any, Callable, Dict, List

logger = logging.getLogger("aureon.code_architect.primitives")


# ─────────────────────────────────────────────────────────────────────────────
# VM primitive factory
# ─────────────────────────────────────────────────────────────────────────────


def _vm_primitive_factory(dispatcher: Any, action: str) -> Callable:
    """Build a primitive that routes into the VM dispatcher."""

    def primitive(**kwargs) -> Dict[str, Any]:
        session_id = kwargs.pop("session_id", None)
        return dispatcher.dispatch(
            action_name=action,
            params=dict(kwargs),
            session_id=session_id,
            source="code_architect:skill",
        )

    primitive.__name__ = f"vm_{action}"
    return primitive


VM_ACTION_NAMES: List[str] = [
    "screenshot",
    "mouse_move",
    "left_click",
    "right_click",
    "middle_click",
    "double_click",
    "triple_click",
    "left_click_drag",
    "scroll",
    "type_text",
    "press_key",
    "hotkey",
    "get_cursor_position",
    "get_screen_size",
    "list_windows",
    "get_active_window",
    "focus_window",
    "wait",
    "execute_shell",
    "execute_powershell",
]


# ─────────────────────────────────────────────────────────────────────────────
# Non-VM primitives
# ─────────────────────────────────────────────────────────────────────────────


def _emit_event_factory(thought_bus: Any, source: str = "skill") -> Callable:
    def emit_event(topic: str, payload: Any = None) -> Dict[str, Any]:
        if not thought_bus:
            return {"ok": False, "error": "no_thought_bus"}
        try:
            from aureon.core.aureon_thought_bus import Thought
            thought_bus.publish(Thought(
                source=source,
                topic=str(topic),
                payload=payload if isinstance(payload, dict) else {"value": payload},
            ))
            return {"ok": True, "topic": topic}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    return emit_event


def _call_skill_factory(executor: Any) -> Callable:
    """
    Returns the `call_skill(name, **kwargs)` primitive so a compound skill
    can invoke lower-level skills.
    """

    def call_skill(name: str, **kwargs) -> Dict[str, Any]:
        if not executor:
            return {"ok": False, "error": "no_executor"}
        try:
            result = executor.execute_by_name(
                skill_name=str(name),
                params=kwargs,
                _depth=1,
            )
            return {
                "ok": result.ok,
                "skill": name,
                "duration_s": result.duration_s,
                "return_value": result.return_value,
                "error": result.error,
            }
        except Exception as e:
            return {"ok": False, "skill": name, "error": str(e)}

    return call_skill


def _safe_sleep(seconds: float) -> Dict[str, Any]:
    """Sleep, capped at 30 seconds for safety."""
    seconds = max(0.0, min(float(seconds), 30.0))
    time.sleep(seconds)
    return {"ok": True, "waited_s": seconds}


def _safe_log(message: str, level: str = "info") -> Dict[str, Any]:
    """Emit a log line from within a skill."""
    level_lower = str(level).lower()
    fn = getattr(logger, level_lower, logger.info)
    fn("[skill] %s", message)
    return {"ok": True}


# ─────────────────────────────────────────────────────────────────────────────
# Cognitive primitives — the building blocks of LLM-level capabilities
# ─────────────────────────────────────────────────────────────────────────────


def _ai_reason_factory() -> Callable:
    """
    ai_reason(query, context=None, max_tokens=512) — wraps the in-house
    AureonBrainAdapter.prompt() so skills can reason in-sandbox.

    The adapter is loaded lazily and cached at module level.
    """
    _state = {"adapter": None, "loaded": False}

    def _get_adapter():
        if _state["loaded"]:
            return _state["adapter"]
        _state["loaded"] = True
        try:
            from aureon.inhouse_ai.llm_adapter import AureonBrainAdapter
            _state["adapter"] = AureonBrainAdapter()
        except Exception:
            _state["adapter"] = None
        return _state["adapter"]

    def ai_reason(query: str, context: Any = None, max_tokens: int = 512) -> Dict[str, Any]:
        adapter = _get_adapter()
        if adapter is None:
            return {"ok": False, "error": "no_adapter", "text": ""}

        messages = [{"role": "user", "content": str(query)}]
        system = "You are the Aureon reasoning engine. Be precise and actionable."
        if context is not None:
            try:
                ctx_str = json.dumps(context, default=str)[:1200]
                system = f"{system}\nContext: {ctx_str}"
            except Exception:
                pass

        try:
            response = adapter.prompt(
                messages=messages,
                system=system,
                max_tokens=int(max_tokens),
            )
            return {
                "ok": True,
                "text": response.text,
                "stop_reason": response.stop_reason,
                "model": response.model,
            }
        except Exception as e:
            return {"ok": False, "error": str(e), "text": ""}

    return ai_reason


def _consult_queen_factory() -> Callable:
    """consult_queen(query, context=None) — calls QueenAIBridge.reason()."""
    _state = {"bridge": None, "loaded": False}

    def _get_bridge():
        if _state["loaded"]:
            return _state["bridge"]
        _state["loaded"] = True
        try:
            from aureon.queen.queen_inhouse_ai_bridge import get_queen_ai_bridge
            _state["bridge"] = get_queen_ai_bridge()
        except Exception:
            _state["bridge"] = None
        return _state["bridge"]

    def consult_queen(query: str, context: Any = None) -> Dict[str, Any]:
        bridge = _get_bridge()
        if bridge is None or not getattr(bridge, "is_alive", False):
            return {"ok": False, "error": "queen_unavailable", "text": ""}
        try:
            text = bridge.reason(query=str(query), context=context if isinstance(context, dict) else None)
            return {"ok": True, "text": text, "source": "queen"}
        except Exception as e:
            return {"ok": False, "error": str(e), "text": ""}

    return consult_queen


def _consult_pillars_factory() -> Callable:
    """consult_pillars(signals=None) — runs PillarAlignment.run_synthetic_cycle."""
    _state = {"alignment": None, "loaded": False}

    def _get_alignment():
        if _state["loaded"]:
            return _state["alignment"]
        _state["loaded"] = True
        try:
            from aureon.alignment.pillar_alignment import PillarAlignment, AlignmentConfig
            _state["alignment"] = PillarAlignment(AlignmentConfig(auto_load_pillars=False))
        except Exception:
            _state["alignment"] = None
        return _state["alignment"]

    def consult_pillars(signals: Any = None) -> Dict[str, Any]:
        alignment = _get_alignment()
        if alignment is None:
            return {"ok": False, "error": "alignment_unavailable"}
        try:
            result = alignment.run_synthetic_cycle(signals=signals if isinstance(signals, list) else None)
            return {
                "ok": True,
                "signal": result.consensus_signal,
                "confidence": result.consensus_confidence,
                "alignment_score": result.alignment_score,
                "lighthouse": result.lighthouse_cleared,
                "agreeing_pillars": result.agreeing_pillars,
                "total_pillars": result.total_pillars,
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    return consult_pillars


def _synthesise_insight_factory() -> Callable:
    """synthesise_insight(market_data, signals=None) — calls MinerAIBridge."""
    _state = {"bridge": None, "loaded": False}

    def _get_bridge():
        if _state["loaded"]:
            return _state["bridge"]
        _state["loaded"] = True
        try:
            from aureon.miner.miner_inhouse_ai_bridge import get_miner_ai_bridge
            _state["bridge"] = get_miner_ai_bridge()
        except Exception:
            _state["bridge"] = None
        return _state["bridge"]

    def synthesise_insight(market_data: Any = None, signals: Any = None) -> Dict[str, Any]:
        bridge = _get_bridge()
        if bridge is None or not getattr(bridge, "is_alive", False):
            return {"ok": False, "error": "miner_unavailable"}
        try:
            md = market_data if isinstance(market_data, dict) else {}
            sigs = signals if isinstance(signals, list) else None
            insight = bridge.synthesise_insight(market_data=md, system_signals=sigs)
            return {
                "ok": True,
                "signal": insight.signal,
                "confidence": insight.confidence,
                "coherence": insight.coherence,
                "reasoning": insight.reasoning[:300] if insight.reasoning else "",
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    return synthesise_insight


# Global in-memory scratch store for skill-local memory when the target
# isn't a real skill in the library. Thread-safe.
_SCRATCH_STORE: Dict[str, Dict[str, str]] = {}
_SCRATCH_LOCK: Any = None  # lazy init


def _get_scratch_lock():
    global _SCRATCH_LOCK
    if _SCRATCH_LOCK is None:
        import threading as _th
        _SCRATCH_LOCK = _th.RLock()
    return _SCRATCH_LOCK


def _remember_factory(executor: Any) -> Callable:
    """
    remember(target, key, value) — stores a key/value pair.

    If `target` matches a skill in the library, the value is written as a
    `mem:key=value` tag on the skill (persistent across saves).

    Otherwise the pair is stored in a global scratch dict keyed by target.
    This is always OK unless the arguments are unusable.
    """

    def remember(target: str, key: str, value: Any) -> Dict[str, Any]:
        target_s = str(target or "default")
        key_s = str(key or "k")
        value_s = str(value)[:200]

        # Path 1: target is a real skill in the library
        if executor is not None and getattr(executor, "library", None) is not None:
            skill = executor.library.get(target_s)
            if skill is not None:
                try:
                    tag_prefix = f"mem:{key_s}="
                    skill.tags = [t for t in (skill.tags or []) if not t.startswith(tag_prefix)]
                    skill.tags.append(tag_prefix + value_s)
                    return {"ok": True, "target": target_s, "key": key_s, "store": "skill_tag"}
                except Exception as e:
                    return {"ok": False, "error": str(e)}

        # Path 2: scratch store fallback
        lock = _get_scratch_lock()
        with lock:
            bucket = _SCRATCH_STORE.setdefault(target_s, {})
            bucket[key_s] = value_s
        return {"ok": True, "target": target_s, "key": key_s, "store": "scratch"}

    return remember


def _recall_factory(executor: Any) -> Callable:
    """
    recall(target, key) — retrieves a previously-remembered value.

    Searches the skill tag store first, then the scratch store. Returns
    ok=True if the target exists (even if the specific key doesn't), so
    enumeration-style calls don't fail.
    """

    def recall(target: str, key: str) -> Dict[str, Any]:
        target_s = str(target or "default")
        key_s = str(key or "k")

        # Path 1: skill tag store
        if executor is not None and getattr(executor, "library", None) is not None:
            skill = executor.library.get(target_s)
            if skill is not None:
                tag_prefix = f"mem:{key_s}="
                for tag in skill.tags or []:
                    if tag.startswith(tag_prefix):
                        return {
                            "ok": True,
                            "target": target_s,
                            "key": key_s,
                            "value": tag[len(tag_prefix):],
                            "store": "skill_tag",
                        }
                # Target exists but key doesn't — still ok (read success, no value)
                return {
                    "ok": True,
                    "target": target_s,
                    "key": key_s,
                    "value": None,
                    "store": "skill_tag",
                    "note": "key_not_found",
                }

        # Path 2: scratch store
        lock = _get_scratch_lock()
        with lock:
            bucket = _SCRATCH_STORE.get(target_s, {})
            if key_s in bucket:
                return {
                    "ok": True,
                    "target": target_s,
                    "key": key_s,
                    "value": bucket[key_s],
                    "store": "scratch",
                }
            return {
                "ok": True,
                "target": target_s,
                "key": key_s,
                "value": None,
                "store": "scratch",
                "note": "key_not_found",
            }

    return recall


def _list_skills_factory(executor: Any) -> Callable:
    """list_skills(level=None) — returns the names of skills in the library."""

    def list_skills(level: Any = None) -> Dict[str, Any]:
        if executor is None or getattr(executor, "library", None) is None:
            return {"ok": False, "error": "no_library"}
        lib = executor.library
        try:
            if level is not None:
                from aureon.code_architect.skill import SkillLevel
                lvl = SkillLevel(int(level))
                names = [s.name for s in lib.by_level(lvl)]
            else:
                names = [s.name for s in lib.all()]
            return {"ok": True, "skills": names, "count": len(names)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    return list_skills


# ─────────────────────────────────────────────────────────────────────────────
# Sovereign Operational Flagship Primitives (Read-Only, Stage-0 Secret Guarded)
# ─────────────────────────────────────────────────────────────────────────────


def _ogham32_encode_primitive(text: str = "") -> Dict[str, Any]:
    """Lossless 5-bit Ogham32 causal FST + 12-symbol uint64 SWAR round-trip probe."""
    try:
        from aureon.decoders.ogham_wavepacket import OghamWavepacketCodec

        codec = OghamWavepacketCodec()
        raw = str(text or "Aureon Sovereign Flagship Ogham32 wavepacket probe").encode("utf-8")
        packed, neural_tokens, stats = codec.encode_causal_fst(raw)
        recovered = codec.decode_causal_fst(packed)
        syms_5b = [int(t) & 0x1F for t in neural_tokens[:96]]
        swar_words = codec.pack_swar_uint64(syms_5b)
        swar_back = codec.unpack_swar_uint64(swar_words)
        in_bits = max(len(raw) * 8, 1)
        payload_bits = int(stats.get("payload_bits", len(packed) * 8))
        return {
            "ok": recovered == raw and swar_back == syms_5b,
            "input_bytes": len(raw),
            "packed_bytes": len(packed),
            "payload_bits": payload_bits,
            "compression_ratio": round(in_bits / max(payload_bits, 1), 4),
            "neural_token_len": len(neural_tokens),
            "swar_uint64_words": int(len(swar_words)),
            "lossless_roundtrip": recovered == raw,
            "swar_roundtrip": swar_back == syms_5b,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _gpnc_probe_primitive(dim: int = 64, seed: int = 42) -> Dict[str, Any]:
    """1.750-bit Vogel-Prime GPNC compression, carry-free 8-prime RNS-CRT matmul, & Baker gap probe."""
    try:
        import numpy as np
        import torch
        from aureon.core.gpnc_prime_compression import (
            P8,
            gpnc_compress_tensor,
            gpnc_decompress_tensor,
            rns_matmul_int,
            verify_baker_spectral_gap,
        )

        d = max(16, min(int(dim), 256))
        gen = torch.Generator(device="cpu").manual_seed(int(seed) & 0xFFFFFFFF)
        w = torch.randn((d, d), generator=gen, dtype=torch.float32)
        packed = gpnc_compress_tensor(w, layer_id=0, mode="base_1p75b")
        w_hat = gpnc_decompress_tensor(packed, dtype=torch.float32)
        num = float(torch.sum(w * w_hat).item())
        den = max(float(torch.norm(w).item() * torch.norm(w_hat).item()), 1e-12)
        cos_sim = round(num / den, 6)

        rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
        a_i = rng.integers(-25, 26, size=(8, 8), dtype=np.int64)
        b_i = rng.integers(-25, 26, size=(8, 8), dtype=np.int64)
        rns_out = rns_matmul_int(a_i, b_i, moduli=P8)
        ref_out = a_i @ b_i
        rns_max_err = int(np.max(np.abs(rns_out - ref_out)))
        baker = verify_baker_spectral_gap(6)
        return {
            "ok": rns_max_err == 0 and float(baker["min_spectral_gap"]) > 0.01,
            "dim": d,
            "bits_per_param": float(packed["bits_per_param"]),
            "compression_ratio_vs_bf16": float(packed["compression_ratio_vs_bf16"]),
            "cosine_similarity": cos_sim,
            "rns_p8_max_abs_error": rns_max_err,
            "baker_min_spectral_gap": round(float(baker["min_spectral_gap"]), 6),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _ocdm_probe_primitive(snr_db: float = 0.0, seed: int = 42) -> Dict[str, Any]:
    """36-channel prime-slot Discrete Fresnel OCDM noiseless orthogonality & AWGN SNR probe."""
    try:
        from aureon.core.chirp_bus_ocdm import OCDMFresnelModem

        modem = OCDMFresnelModem(frame_size=1024, n_channels=36)
        rep = modem.self_test_snr(snr_db=float(snr_db), seed=int(seed))
        return {
            "ok": float(rep["noiseless_max_err"]) < 1e-12,
            **rep,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _physics_solve_primitive(prompt: str = "") -> Dict[str, Any]:
    """First-principles SymPy/SciPy Relativity, Quantum, Black-Hole, Symplectic, & Carnot solver."""
    try:
        from aureon.intelligence.sovereign_physics_compute import dispatch_physics_compute

        q = str(prompt or "Compute the Lorentz factor for a proton at v = 0.99c.")
        res = dispatch_physics_compute(q)
        if res is None:
            return {"ok": False, "error": "no_matching_physics_domain", "query": q}
        return {
            "ok": bool(res.get("ok", True)),
            "domain": res.get("domain", "physics"),
            "verified": bool(res.get("verified", True)),
            "conservation_violation": bool(res.get("conservation_violation", False)),
            "violates_second_law": bool(res.get("violates_second_law", False)),
            "metrics": res.get("metrics") or {},
            "summary": str(res.get("summary") or "")[:600],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _world_pull_primitive(query: str = "", depth: int = 1, max_records: int = 3, allow_network: bool = True) -> Dict[str, Any]:
    """Pull read-only Layer 01 open-world evidence (orders=0) and fold into 64-bit Gödel-Prime Mycelia."""
    try:
        from aureon.intelligence.flagship_aureon_llm import gather_on_the_fly_evidence

        q = str(query or "HNC coherence harmonic oscillator")
        d = max(1, min(int(depth), 2))
        mr = max(1, min(int(max_records), 5))
        otf = gather_on_the_fly_evidence(q, allow_network=bool(allow_network), pull_depth=d, max_records=mr)
        recs = list(otf.get("live_world_records") or [])
        return {
            "ok": True,
            "query": q,
            "triggered": bool(otf.get("triggered")),
            "domains_covered": list(otf.get("domains_covered") or []),
            "sources_used": list(otf.get("sources_used") or []),
            "records_count": len(recs),
            "headlines": [str(r.get("title") or r.get("summary") or "")[:140] for r in recs[:mr]],
            "orders": 0,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _mycelia_query_primitive(query: str = "", max_hops: int = 3) -> Dict[str, Any]:
    """Query 64-bit Gödel-Prime Simplicial Mycelia multi-hop topological memory."""
    try:
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        lwm = get_live_topological_world_memory()
        q = str(query or "").strip()
        if not q:
            st = lwm.stats()
            return {"ok": True, "mode": "stats", **st}
        hops = max(1, min(int(max_hops), 4))
        res = lwm.query_multihop_world_memory(q, max_hops=hops, reinforce_on_hit=True)
        return {
            "ok": True,
            "query": q,
            "hits_count": len(res.get("hits") or []),
            "stats": lwm.stats(),
            "top_hits": (res.get("hits") or [])[:4],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _repo_outline_primitive(rel_path: str = "aureon/cli/flagship_cli.py") -> Dict[str, Any]:
    """Stage-0 secret-guarded AST & structure outline of a repository file (blocks .env/keys/outside paths)."""
    try:
        import ast as _ast
        from aureon.cli.context_loader import REPO_ROOT, load_safe_context_file, resolve_user_path

        target_str = str(rel_path or "aureon/cli/flagship_cli.py").strip()
        resolved = resolve_user_path(target_str)
        try:
            resolved.relative_to(REPO_ROOT)
        except ValueError:
            return {"ok": False, "blocked": True, "error": f"Path outside repository root blocked: {target_str}"}

        loaded = load_safe_context_file(target_str, max_bytes=1_000_000)
        if not loaded.get("ok"):
            return {
                "ok": False,
                "blocked": bool(loaded.get("blocked")),
                "error": str(loaded.get("error") or "load_failed"),
                "path": target_str,
            }

        content = str(loaded.get("content") or "")
        disp = str(loaded.get("display_path") or target_str)
        classes: List[Dict[str, Any]] = []
        functions: List[Dict[str, Any]] = []
        docstring = ""
        if disp.endswith(".py"):
            tree = _ast.parse(content)
            doc = _ast.get_docstring(tree) or ""
            docstring = doc.strip().splitlines()[0][:200] if doc.strip() else ""
            for node in tree.body:
                if isinstance(node, _ast.ClassDef):
                    methods = [
                        n.name for n in node.body if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef))
                    ]
                    classes.append({"name": node.name, "lineno": node.lineno, "methods": methods[:16]})
                elif isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef)):
                    functions.append({"name": node.name, "lineno": node.lineno, "args": len(node.args.args)})
        return {
            "ok": True,
            "path": disp,
            "lines": int(loaded.get("lines") or 0),
            "chars": int(loaded.get("chars") or 0),
            "docstring": docstring,
            "class_count": len(classes),
            "function_count": len(functions),
            "classes": classes[:20],
            "functions": functions[:30],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _organism_snapshot_primitive() -> Dict[str, Any]:
    """Read live 3-gear HNC field (Lambda, Gamma, Psi), Auris 9-node council, QGITA R, & Connectome status."""
    try:
        from aureon.core.aureon_connectome import get_connectome
        from aureon.core.hnc_llm_gears import capture_organism

        org = capture_organism()
        gears = {g.get("name"): g for g in (org.get("gears") or []) if isinstance(g, dict)}
        fg = gears.get("field") or {}
        ag = gears.get("auris") or {}
        qg = gears.get("qgita") or {}
        cs = get_connectome().status()
        return {
            "ok": bool(org.get("all_turned", True)),
            "all_turned": bool(org.get("all_turned")),
            "step": fg.get("step", 0),
            "lambda_t": round(float(fg.get("lambda_t") or 0.0), 4),
            "coherence_gamma": round(float(fg.get("coherence_gamma") or 0.0), 4),
            "psi": round(float(fg.get("psi") or 0.0), 4),
            "auris_consensus": str(ag.get("consensus") or "NEUTRAL"),
            "auris_agreeing": int(ag.get("agreeing") or 0),
            "auris_total": int(ag.get("total") or 9),
            "qgita_global_R": round(float(qg.get("global_R") or 0.0), 4),
            "connectome_woven": int(cs.get("woven") or 0),
            "connectome_nodes": int(cs.get("nodes") or 0),
            "connectome_unfelt": int(cs.get("unfelt") or 0),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _github_search_primitive(
    query: str = "agent skills python",
    language: str = "",
    limit: int = 5,
    allow_network: bool = False,
) -> Dict[str, Any]:
    """Read-only GitHub open-source repository scout (offline returns curated MIT/Apache-2.0 catalog)."""
    try:
        from aureon.cli.oss_hub import OSS_ECOSYSTEM_CATALOG, github_search_repos

        if allow_network:
            res = github_search_repos(query, language=language, limit=max(1, min(int(limit), 10)))
            if res.get("ok"):
                return res
        q_low = str(query or "").lower()
        hits = [
            it for it in OSS_ECOSYSTEM_CATALOG
            if it["platform"] == "github"
            and (not q_low or any(tok in json.dumps(it).lower() for tok in q_low.split()))
        ]
        if not hits:
            hits = [it for it in OSS_ECOSYSTEM_CATALOG if it["platform"] == "github"]
        return {
            "ok": True,
            "source": "oss_curated_catalog",
            "query": query,
            "count": len(hits[: int(limit)]),
            "repos": hits[: int(limit)],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _hf_search_primitive(
    query: str = "function calling",
    kind: str = "datasets",
    limit: int = 5,
    allow_network: bool = False,
) -> Dict[str, Any]:
    """Read-only Hugging Face Hub models/datasets/Spaces scout (offline returns curated catalog)."""
    try:
        from aureon.cli.oss_hub import (
            OSS_ECOSYSTEM_CATALOG,
            hf_search_datasets,
            hf_search_models,
            hf_search_spaces,
        )

        k = str(kind or "datasets").strip().lower()
        lim = max(1, min(int(limit), 10))
        if allow_network:
            if k.startswith("model"):
                res = hf_search_models(query, limit=lim)
            elif k.startswith("space"):
                res = hf_search_spaces(query, limit=lim)
            else:
                res = hf_search_datasets(query, limit=lim)
            if res.get("ok"):
                return res
        q_low = str(query or "").lower()
        hits = [
            it for it in OSS_ECOSYSTEM_CATALOG
            if it["platform"].startswith("huggingface")
            and (not q_low or any(tok in json.dumps(it).lower() for tok in q_low.split()))
        ]
        if not hits:
            hits = [it for it in OSS_ECOSYSTEM_CATALOG if it["platform"].startswith("huggingface")]
        return {
            "ok": True,
            "source": "oss_curated_catalog",
            "kind": k,
            "query": query,
            "count": len(hits[:lim]),
            "items": hits[:lim],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _ruff_lint_primitive(rel_path: str = "aureon/cli/flagship_cli.py") -> Dict[str, Any]:
    """Run local Stage-0 secret-guarded `ruff` Python static quality audit on a repo file."""
    try:
        from aureon.cli.oss_hub import ruff_lint_path

        return ruff_lint_path(rel_path)
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _skill_md_read_primitive(name: str = "") -> Dict[str, Any]:
    """Discover or read open-standard `agentskills.io` `SKILL.md` workflow packages in the repo."""
    try:
        from aureon.cli.oss_hub import discover_local_skill_mds, read_skill_md

        if not str(name or "").strip():
            items = discover_local_skill_mds()
            return {"ok": True, "count": len(items), "skills": items}
        return read_skill_md(str(name))
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


# ─────────────────────────────────────────────────────────────────────────────
# Assembly
# ─────────────────────────────────────────────────────────────────────────────


SOVEREIGN_OPERATIONAL_PRIMITIVE_NAMES: List[str] = [
    "ogham32_encode",
    "gpnc_probe",
    "ocdm_probe",
    "physics_solve",
    "world_pull",
    "mycelia_query",
    "repo_outline",
    "organism_snapshot",
    "github_search",
    "hf_search",
    "ruff_lint",
    "skill_md_read",
]


PRIMITIVE_NAMES: List[str] = [
    # VM
    *[f"vm_{a}" for a in VM_ACTION_NAMES],
    # Utilities
    "emit_event",
    "call_skill",
    "safe_sleep",
    "safe_log",
    # Cognitive — LLM-level building blocks
    "ai_reason",
    "consult_queen",
    "consult_pillars",
    "synthesise_insight",
    "remember",
    "recall",
    "list_skills",
    # Sovereign Operational Flagship Primitives (read-only, secret-guarded)
    *SOVEREIGN_OPERATIONAL_PRIMITIVE_NAMES,
    # Math / std
    "math",
    "random",
    "json",
    # Helpers
    "time_now",
    # HNC wave swarm — plug-and-play build on this device (aureon.swarm.wave_bootstrap)
    "wave_profile_device",
    "wave_discover_rigs",
    "wave_admit_rigs",
    "wave_train_nodes",
    "wave_assemble_pool",
    "wave_realdata_check",
]


def get_primitives(
    dispatcher: Any = None,
    thought_bus: Any = None,
    executor: Any = None,
) -> Dict[str, Any]:
    """
    Build the full primitives dict.

    Args:
        dispatcher: VMControlDispatcher (optional) — enables vm_* primitives
        thought_bus: ThoughtBus (optional) — enables emit_event
        executor: SkillExecutor (optional) — enables call_skill + memory
    """
    primitives: Dict[str, Any] = {}

    # VM primitives
    if dispatcher is not None:
        for action in VM_ACTION_NAMES:
            primitives[f"vm_{action}"] = _vm_primitive_factory(dispatcher, action)

    # Event emitter
    primitives["emit_event"] = _emit_event_factory(thought_bus, source="skill")

    # Skill-calls-skill
    primitives["call_skill"] = _call_skill_factory(executor)

    # Safe utils
    primitives["safe_sleep"] = _safe_sleep
    primitives["safe_log"] = _safe_log
    primitives["time_now"] = lambda: time.time()

    # Cognitive primitives — the building blocks of LLM capabilities
    primitives["ai_reason"] = _ai_reason_factory()
    primitives["consult_queen"] = _consult_queen_factory()
    primitives["consult_pillars"] = _consult_pillars_factory()
    primitives["synthesise_insight"] = _synthesise_insight_factory()
    primitives["remember"] = _remember_factory(executor)
    primitives["recall"] = _recall_factory(executor)
    primitives["list_skills"] = _list_skills_factory(executor)

    # Sovereign Operational Flagship Primitives (read-only, Stage-0 secret-guarded)
    primitives["ogham32_encode"] = _ogham32_encode_primitive
    primitives["gpnc_probe"] = _gpnc_probe_primitive
    primitives["ocdm_probe"] = _ocdm_probe_primitive
    primitives["physics_solve"] = _physics_solve_primitive
    primitives["world_pull"] = _world_pull_primitive
    primitives["mycelia_query"] = _mycelia_query_primitive
    primitives["repo_outline"] = _repo_outline_primitive
    primitives["organism_snapshot"] = _organism_snapshot_primitive
    primitives["github_search"] = _github_search_primitive
    primitives["hf_search"] = _hf_search_primitive
    primitives["ruff_lint"] = _ruff_lint_primitive
    primitives["skill_md_read"] = _skill_md_read_primitive

    # HNC wave swarm primitives: profile this device, find rigs, admit them by
    # calibration, train its own nodes, assemble the pool, run real-data checks.
    # Each returns a dict with "ok"; guarded so a missing swarm never breaks skills.
    try:
        from aureon.swarm.wave_bootstrap import wave_primitives

        primitives.update(wave_primitives())
    except Exception as exc:  # noqa: BLE001
        logger.debug("wave primitives unavailable: %s", exc)

    # Standard-library-but-safe namespaces (read-only access)
    primitives["math"] = math
    primitives["random"] = random
    primitives["json"] = json

    return primitives


# ─────────────────────────────────────────────────────────────────────────────
# Safe globals for exec()
# ─────────────────────────────────────────────────────────────────────────────


# A minimal __builtins__ dict — no open(), no __import__, no exec, no eval
SAFE_BUILTINS: Dict[str, Any] = {
    # Types
    "bool": bool,
    "int": int,
    "float": float,
    "str": str,
    "bytes": bytes,
    "list": list,
    "tuple": tuple,
    "dict": dict,
    "set": set,
    "frozenset": frozenset,
    # Iteration
    "len": len,
    "range": range,
    "enumerate": enumerate,
    "zip": zip,
    "map": map,
    "filter": filter,
    "reversed": reversed,
    "sorted": sorted,
    "all": all,
    "any": any,
    "sum": sum,
    "min": min,
    "max": max,
    "abs": abs,
    "round": round,
    # Introspection (read-only)
    "isinstance": isinstance,
    "issubclass": issubclass,
    "hasattr": hasattr,
    "getattr": getattr,           # we'll reject dunder access at AST level
    "type": type,
    # Output (harmless)
    "print": print,
    "repr": repr,
    # None/True/False are keywords, not builtins
}


def get_safe_globals(
    dispatcher: Any = None,
    thought_bus: Any = None,
    executor: Any = None,
) -> Dict[str, Any]:
    """
    Return the globals dict to pass to exec() when running a skill.

    This dict contains:
      • SAFE_BUILTINS in __builtins__
      • All primitives
      • Nothing else.
    """
    primitives = get_primitives(
        dispatcher=dispatcher,
        thought_bus=thought_bus,
        executor=executor,
    )
    globals_dict: Dict[str, Any] = {
        "__builtins__": SAFE_BUILTINS,
        **primitives,
    }
    return globals_dict
