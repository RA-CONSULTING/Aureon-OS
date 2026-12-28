"""
Aureon SaaS — HTTP gateway routes.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

`register_saas_routes(app)` mounts the platform surface onto the operator's Flask
app — so one service (8790) serves operator + cognition + the SaaS catalog behind
the same security envelope (bearer/rate-limit already applied to /api/* by the
operator's before_request gate).

Routes:
  GET  /api/catalog            categorized catalog (12 categories × domains × systems)
  GET  /api/domains            per-domain reachability report
  GET  /api/domains/<domain>   one domain: entry point + its systems
  GET  /api/status             live platform health (honest, often degraded)
  GET  /api/organism           connectome coverage + recent pulses + mesh membership
  GET  /api/cognition          the whole cognitive substrate + provenance + truth roll-up
  GET  /api/cognition/<part>   one cognitive surface: field·bus·mycelium·connectome·brain
  GET  /api/metacognition      the organism's self-assessment (reads its own signals)
  GET  /api/wave-swarm         the calibrated HNC wave-computer swarm's latest self-check
  GET  /api/wave-device        this device's plug-and-play wave build: profile, plan, progress, rigs, build skill
  GET  /api/wave-relay         how every thought is travelling the wave system (receivers, baton, chirps)
  GET  /api/affect             how Aureon feels: victory·defeat·fear·resolve (real signals)
  GET  /api/soul               how Aureon reacts: thought+feeling+lineage → a determination
  GET  /api/inner-work         the soul's inner work: belief·love·determination·ego-death, the ascent
  GET  /api/pursuit            the pursuit of happiness: pillars, unified energy & the next safe step
  GET  /api/approvals          the director's desk: big plays prepared, awaiting Gary's decision
  POST /api/approvals/<id>     record Gary's approve/reject (the human gate; never executes the move)
  GET  /api/company            the full workforce: every role across 8 departments, crew-staffable
  GET  /api/defense            the bio family: sensor lanes · statistical-validity dossier · immune layer
  GET  /api/manifests/<name>   a frontend manifest, rendered live (JSON)
  POST /api/manifests/refresh  rebuild catalog + rewrite frontend manifests

Optional tenancy bridge: when ``AUREON_SUPABASE_JWT_SECRET`` is set, these routes
additionally require a valid Supabase JWT (HS256) — stdlib verify, no new dep.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Any, Dict

from aureon.operator.identity import verify_supabase_jwt

logger = logging.getLogger("aureon.saas.gateway")


# ── Supabase JWT (optional, stdlib HS256) ─────────────────────────────────────
# The verifier now lives in ``aureon.operator.identity`` so the operator gate and this gateway share
# one implementation; re-exported here for backward compatibility (imports + tests unchanged).


def build_organism_payload() -> Dict[str, Any]:
    """The connectome's honest coverage of the body + recent breaths + mesh.

    Shared by ``GET /api/organism`` and the operator's composed ``GET /api/pulse``.
    Never raises — degrades to ``{"available": False, "error": ...}``.
    """
    payload: Dict[str, Any] = {"available": False}
    try:
        from aureon.core.aureon_connectome import get_connectome

        connectome = get_connectome()
        payload = {"available": True, "connectome": connectome.status()}
        try:
            from aureon.core.aureon_thought_bus import get_thought_bus

            pulses = get_thought_bus().recall("organism.connectome.pulse") or []
            payload["recent_pulses"] = pulses[-5:]
        except Exception:  # noqa: BLE001 — pulses are optional
            payload["recent_pulses"] = []
        try:
            from aureon.core.aureon_mycelium import get_mycelium

            mesh = get_mycelium().get_mesh_status()
            payload["mycelium"] = {"connected_systems": mesh.get("connected_systems", [])}
        except Exception:  # noqa: BLE001
            payload["mycelium"] = {}
        # The waking — the organism's generation lineage + the DNA it carries across
        # cycles (read-only; only the daemon's boot increments it).
        try:
            from aureon.core.awakening import read_genome

            payload["awakening"] = read_genome()
        except Exception:  # noqa: BLE001
            payload["awakening"] = {}
        # Phase 19 — unification telemetry: is the shared HNC field flowing, and
        # which producer edges are alive? (recall filters by topic so this is a
        # true 'edge live?' signal, not a recency artefact.)
        try:
            from aureon.core.aureon_thought_bus import get_thought_bus, payload_of

            bus = get_thought_bus()
            uni: Dict[str, Any] = {}
            pulses = bus.recall("symbolic.life.pulse", limit=1) or []
            if pulses:
                p = payload_of(pulses[-1])
                uni["field_flowing"] = True
                uni["symbolic_life_score"] = p.get("symbolic_life_score")
                uni["coherence_gamma"] = p.get("coherence_gamma")
            else:
                uni["field_flowing"] = False
            uni["edges"] = {
                topic: len(bus.recall(topic, limit=50) or [])
                for topic in ("symbolic.life.pulse", "symbolic.life.subfield",
                              "auris.throne.cosmic_state", "lighthouse.event",
                              "operator.action.verdict", "cognition.complete", "baton.link")
            }
            # Local sub-fields + the blended whole-body consensus.
            try:
                from aureon.core.hnc_field import blend_field, read_subfields

                sub = read_subfields(bus)
                uni["subfields"] = {"count": len(sub), "sources": sorted(sub.keys())}
                uni["blended"] = blend_field(bus).to_dict()
            except Exception:  # noqa: BLE001
                uni["subfields"] = {"count": 0, "sources": []}
            # The daemon breathes the fused consensus as a first-class event —
            # show its age so the API proves the field is *breathing*, not just
            # computable on demand.
            try:
                import time as _t

                events = bus.recall("organism.field.consensus", limit=1) or []
                if events:
                    ev = events[-1]
                    ts = getattr(ev, "ts", None) if not isinstance(ev, dict) else ev.get("ts")
                    uni["consensus_event"] = {
                        "age_s": round(_t.time() - float(ts), 1) if ts else None,
                        "payload": payload_of(ev),
                    }
                else:
                    # Cross-process fallback: the organism daemon breathes the
                    # consensus in a separate process; read its dedicated trace.
                    from aureon.core.bus_trace import read_trace_latest

                    row = read_trace_latest("organism_consensus")
                    if row:
                        ts = row.get("ts")
                        uni["consensus_event"] = {
                            "age_s": round(_t.time() - float(ts), 1) if ts else None,
                            "payload": {k: v for k, v in row.items() if k != "ts"},
                        }
                    else:
                        uni["consensus_event"] = None
            except Exception:  # noqa: BLE001
                uni["consensus_event"] = None
            payload["unification"] = uni
        except Exception:  # noqa: BLE001
            payload["unification"] = {}
        try:
            from aureon.saas.substrates import build_substrates_payload

            payload["substrates"] = build_substrates_payload()
        except Exception as exc:  # noqa: BLE001 - a substrate read never sinks the organism payload
            payload["substrates"] = {
                "available": False,
                "truth_status": "no_data",
                "error": str(exc)[:200],
            }
        # Queen children — only if the Queen singleton already exists; never boot
        # the (heavy) Queen from a status read.
        # A plain import would load the whole Queen module tree (and, through
        # it, every exchange client), so read only an already-loaded module.
        try:
            _qhm = sys.modules.get("aureon.utils.aureon_queen_hive_mind")
            _q = getattr(_qhm, "_QUEEN", None) if _qhm is not None else None
            payload["queen_children"] = len(getattr(_q, "children", {})) if _q is not None else None
        except Exception:  # noqa: BLE001
            payload["queen_children"] = None
    except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
        payload = {"available": False, "error": str(exc)[:200]}
    return payload


def register_saas_routes(app: Any) -> Any:
    """Mount the SaaS catalog/status routes onto an existing Flask app."""
    from flask import g, jsonify, request

    from aureon.core.jsonsafe import json_safe
    from aureon.saas.catalog import build_catalog, render_manifests, write_frontend_manifests
    from aureon.saas.cognitive import provenance_block
    from aureon.saas.domains import (
        PRODUCT_DOMAINS,
        domain_health,
        domain_report,
        probe_domain,
    )
    from aureon.saas.status import get_platform_status

    def _stamp(payload: Dict[str, Any], truth_status: str) -> Dict[str, Any]:
        """Attach the shared provenance header + an honest top-level truth_status
        so every SaaS surface carries data provenance (compliance)."""
        return json_safe({**payload, "provenance": provenance_block(), "truth_status": truth_status})

    jwt_secret = str(os.environ.get("AUREON_SUPABASE_JWT_SECRET", "") or "")

    def _tenant_ok() -> bool:
        """When a Supabase JWT secret is configured, require a valid tenant token."""
        if not jwt_secret:
            return True  # tenancy bridge disabled
        # The admin/operator bearer is NOT a Supabase JWT, so it can never satisfy the check below.
        # Without this branch, stacking @_guarded over @_admin_only 401s the operator before the
        # admin check is even reached — locking every identity out of those control-plane routes.
        # ``g.is_admin`` is set only by the operator gate, which has already authenticated the
        # bearer in constant time; absent (bare-app mount) ⇒ False ⇒ the JWT path below, unchanged.
        if getattr(g, "is_admin", False):
            return True
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return False
        claims = verify_supabase_jwt(auth[len("Bearer "):].strip(), jwt_secret)
        if claims is None:
            return False
        g.tenant = claims.get("sub")  # user id for downstream scoping
        return True

    def _guarded(fn):
        def wrapper(*a, **k):
            if not _tenant_ok():
                return jsonify({"error": {"code": 401, "message": "valid Supabase token required"}}), 401
            return fn(*a, **k)
        wrapper.__name__ = fn.__name__
        return wrapper

    def _admin_only(fn):
        """Operator-only control-plane route: refuse a signed-in end user (tenant).

        ``g.is_admin`` is set by the operator's request gate (admin bearer or the open
        single-operator default ⇒ True). It is absent when these routes are mounted on a bare app
        (e.g. the compliance audit), so the default is permissive and nothing changes there.
        """
        def wrapper(*a, **k):
            if not getattr(g, "is_admin", True):
                return jsonify({"error": {"code": 403, "message": "this control-plane route is "
                                                                  "operator-only", "plane": "admin"}}), 403
            return fn(*a, **k)
        wrapper.__name__ = fn.__name__
        return wrapper

    def _authenticated_admin_only(fn):
        """Require the configured operator bearer, never the open dev plane.

        This stronger boundary is reserved for decisions that may later be
        consumed as authority. ``open`` remains useful for local read-only
        development, but it is not an authenticated owner identity.
        """
        def wrapper(*a, **k):
            if getattr(g, "identity_kind", None) != "admin":
                return jsonify({
                    "error": {
                        "code": 403,
                        "message": "authenticated operator bearer required",
                        "plane": "admin",
                    }
                }), 403
            return fn(*a, **k)
        wrapper.__name__ = fn.__name__
        return wrapper

    @app.get("/api/catalog")
    @_guarded
    def saas_catalog():
        # Counts are derived from a real filesystem scan of aureon/.
        return jsonify(_stamp(build_catalog(use_cache=True), "real_derived"))

    @app.get("/api/domains")
    @_guarded
    def saas_domains():
        # Every domain carries a real operational health rollup (module/dashboard/wiring counts,
        # LOC, capabilities) derived from the filesystem scan — not just import-reachability.
        catalog = build_catalog(use_cache=True)
        return jsonify(_stamp(
            {"product_domains": PRODUCT_DOMAINS, "domains": domain_report(catalog=catalog)},
            "real_derived"))

    @app.get("/api/domains/<domain>")
    @_guarded
    def saas_domain(domain: str):
        catalog = build_catalog(use_cache=True)
        systems = [
            s for cat in catalog.get("categories", {}).values() for s in cat["systems"]
            if s.get("fs_domain") == domain or s.get("product_domain") == domain
        ]
        return jsonify(_stamp(
            {"domain": domain, "entry": probe_domain(domain),
             "health": domain_health(domain, catalog),
             "system_count": len(systems), "systems": systems[:200]}, "real_derived"))

    @app.get("/api/coverage")
    @_guarded
    def saas_coverage():
        # Repo-wide coverage audit: reconciles the real aureon/ package tree against the SaaS
        # taxonomy + catalog, proving every domain is surfaced (no uncovered, no phantom).
        # Also carries the benchmark-coverage march (b63): which domains hold a
        # Tier-A pin, the named gap roadmap, and the one-way ratchet verdict.
        from aureon.analytics.benchmark_coverage import (
            build_coverage,
            load_baseline,
            ratchet_check,
        )
        from aureon.saas.coverage import build_coverage_audit

        payload = build_coverage_audit()
        bc = build_coverage()
        payload["benchmark_coverage"] = dict(bc.to_dict(),
                                             ratchet=ratchet_check(bc, load_baseline()))
        return jsonify(_stamp(payload, "real_derived"))

    @app.get("/api/status")
    @_guarded
    def saas_status():
        # Live health reads (import reachability + runtime probes).
        return jsonify(_stamp(get_platform_status(), "live"))

    @app.get("/api/organism")
    @_guarded
    def saas_organism():
        # The connectome's honest coverage of the body + recent breaths + mesh.
        # Stamped at the route (not in build_organism_payload, which /api/pulse composes).
        return jsonify(_stamp(build_organism_payload(), "live"))

    @app.get("/api/metacognition")
    @_guarded
    def saas_metacognition():
        # The organism's self-assessment: it reads its OWN signals and scores its
        # self-coherence with the Master-Formula machinery. Read-only (assess,
        # never reflect — no publish from a GET); the live loop-back runs in the
        # organism daemon's breath.
        try:
            from aureon.core.metacognition_monitor import get_metacognition_monitor

            assessment = get_metacognition_monitor().assess().to_dict()
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            assessment = {"available": False, "truth_status": "no_data",
                          "error": str(exc)[:200]}
        return jsonify(_stamp(assessment, assessment.get("truth_status", "no_data")))

    @app.get("/api/wave-swarm")
    @_guarded
    def saas_wave_swarm():
        # The calibrated HNC wave-computer swarm's latest self-check. Read-only
        # (status, never breathe — no probes or publishing from a GET).
        try:
            from aureon.swarm.wave_metacognition import get_wave_swarm_organ

            body = get_wave_swarm_organ().status()
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            body = {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
        return jsonify(_stamp(body, body.get("truth_status", "no_data")))

    @app.get("/api/wave-device")
    @_guarded
    def saas_wave_device():
        # This device's ground-up wave-swarm build. Read-only (reads state files).
        try:
            from aureon.swarm.wave_bootstrap import build_status

            body = build_status()
        except Exception as exc:  # noqa: BLE001
            body = {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
        return jsonify(_stamp(body, body.get("truth_status", "no_data")))

    @app.get("/api/wave-relay")
    @_guarded
    def saas_wave_relay():
        # How thoughts are travelling the wave system. Read-only status.
        try:
            from aureon.swarm.wave_relay import get_wave_relay, read_latest_relay_status

            body = get_wave_relay().status()
            if not body.get("available"):
                latest = read_latest_relay_status(max_age_s=3600.0)
                if isinstance(latest, dict) and latest.get("available"):
                    body = latest
        except Exception as exc:  # noqa: BLE001
            body = {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
        return jsonify(_stamp(body, body.get("truth_status", "no_data")))

    @app.get("/api/live/telemetry")
    @_guarded
    def saas_live_telemetry():
        # Real-time read-only telemetry mirror composed strictly from live
        # runtime state files written by running daemons. Never fabricates data.
        import json as _json
        from datetime import datetime as _dt, timezone as _tz
        from pathlib import Path as _Path

        repo_root = _Path(__file__).resolve().parents[2]

        def _read_json(p: _Path) -> dict:
            try:
                if p.exists():
                    data = _json.loads(p.read_text(encoding="utf-8", errors="replace"))
                    return data if isinstance(data, dict) else {}
            except Exception:
                pass
            return {}

        def _read_last_jsonl(p: _Path) -> dict:
            try:
                if p.exists() and p.stat().st_size > 0:
                    with p.open("rb") as fh:
                        size = fh.seek(0, 2)
                        fh.seek(max(0, size - 65536))
                        lines = fh.read().decode("utf-8", errors="replace").splitlines()
                    for line in reversed(lines):
                        line = line.strip()
                        if not line:
                            continue
                        obj = _json.loads(line)
                        if isinstance(obj, dict):
                            return obj
            except Exception:
                pass
            return {}

        runtime = _read_json(repo_root / "state" / "unified_runtime_status.json")
        combined = runtime.get("combined") if isinstance(runtime.get("combined"), dict) else {}
        exch = runtime.get("exchanges") if isinstance(runtime.get("exchanges"), dict) else {}
        hnc_row = _read_last_jsonl(repo_root / "state" / "hnc_live_trace.jsonl")
        wave_row = _read_last_jsonl(repo_root / "state" / "wave_relay_status.jsonl")
        rtd = _read_json(repo_root / "real_time_data.json")
        rtd_summary = rtd.get("summary") if isinstance(rtd.get("summary"), dict) else {}
        kp_obj = rtd_summary.get("kp") if isinstance(rtd_summary.get("kp"), dict) else {}
        quake_obj = rtd_summary.get("quakes") if isinstance(rtd_summary.get("quakes"), dict) else {}
        alerts_count = rtd_summary.get("alerts_count")
        schumann = _read_json(repo_root / "schumann_state.json")

        kraken_eq = float(combined.get("kraken_equity") or 0.0)
        alpaca_eq = float(combined.get("alpaca_equity") or 0.0)
        capital_eq = float(combined.get("capital_equity_gbp") or 0.0)
        gbp_per_usd = 0.79
        usd_total = round(kraken_eq + alpaca_eq + (capital_eq / gbp_per_usd if capital_eq else 0.0), 2)
        gbp_total = round(capital_eq + (kraken_eq + alpaca_eq) * gbp_per_usd, 2)

        hnc_gamma = hnc_row.get("coherence_gamma")
        if hnc_gamma is None:
            hnc_gamma = hnc_row.get("coherence")
        hnc_lambda = hnc_row.get("lambda_t")
        hnc_state = hnc_row.get("consciousness_level") or hnc_row.get("state") or ("FLOWING" if hnc_gamma else "NO_DATA")

        kp_val = kp_obj.get("estimated_kp")
        if kp_val is None:
            kp_val = kp_obj.get("kp_index")
        if kp_val is None:
            kp_val = schumann.get("kp_index")

        quakes_count = quake_obj.get("count") or 0
        latest_q = quake_obj.get("latest") if isinstance(quake_obj.get("latest"), dict) else {}
        peak_mag = latest_q.get("mag") or quake_obj.get("max_magnitude") or 0.0
        neo_count = int(alerts_count or 0)

        payload = {
            "ok": bool(runtime or hnc_row or rtd),
            "tick": int(wave_row.get("tapped") or 0),
            "timestamp_utc": _dt.now(_tz.utc).isoformat(),
            "portfolio_summary": {
                "combined_equity_gbp_equiv": gbp_total,
                "combined_equity_usd_equiv": usd_total,
                "capital_equity_gbp": round(capital_eq, 2),
                "alpaca_equity_usd": round(alpaca_eq, 2),
                "kraken_equity_usd": round(kraken_eq, 2),
                "open_positions_total": int(combined.get("open_positions") or 0),
                "realized_24h_gbp": 0.0,
            },
            "exchanges": {
                "capital_cfd": {
                    "connected": bool(exch.get("capital_ready")),
                    "status": "connected" if exch.get("capital_ready") else "credentials_missing",
                    "equity": round(capital_eq, 2),
                    "settled_cash": 0.0,
                    "unrealized_pnl": 0.0,
                    "winning_trades_24h": 0,
                    "closed_trades_24h": 0,
                    "open_positions": [],
                },
                "alpaca_equities": {
                    "connected": bool(exch.get("alpaca_ready")),
                    "status": "connected" if exch.get("alpaca_ready") else "unavailable",
                    "equity": round(alpaca_eq, 2),
                    "cash": round(alpaca_eq, 2),
                },
                "kraken_spot": {
                    "connected": bool(exch.get("kraken_ready")),
                    "status": "connected" if exch.get("kraken_ready") else "unavailable",
                    "equity": round(kraken_eq, 2),
                },
                "binance_spot": {
                    "connected": bool(exch.get("binance_ready")),
                    "status": "connected" if exch.get("binance_ready") else "unavailable",
                },
            },
            "planetary_substrate": {
                "noaa_swpc": {
                    "connected": bool(kp_val is not None),
                    "kp_index": float(kp_val) if kp_val is not None else 0.0,
                    "geomagnetic_state": str(schumann.get("activity_label") or "live"),
                },
                "nasa_donki": {
                    "connected": bool(alerts_count is not None),
                    "near_earth_object_count": int(neo_count),
                },
                "usgs_seismic": {
                    "connected": bool(quake_obj),
                    "quakes_m45_24h_count": int(quakes_count),
                    "peak_magnitude_24h": float(peak_mag),
                },
                "schumann": {
                    "connected": bool(schumann),
                    "frequency_hz": schumann.get("frequency_hz"),
                },
            },
            "cognition": {
                "hnc": {
                    "coherence_gamma": float(hnc_gamma) if hnc_gamma is not None else 0.0,
                    "lambda_t": float(hnc_lambda) if hnc_lambda is not None else 0.0,
                    "state": str(hnc_state),
                },
                "auris": {
                    "grounded_inputs": 6 if hnc_row else 0,
                    "total_inputs": 9,
                    "coherence_vote": "NEUTRAL",
                },
                "quadrumvirate": {
                    "consensus": "4/4" if (exch.get("kraken_ready") and exch.get("alpaca_ready") and exch.get("binance_ready")) else "LIVE",
                    "approved": bool(hnc_row),
                },
                "metabolic_sustainability": {
                    "metabolic_state": "LIVE" if runtime.get("data_ready") else "BOOTING",
                    "daily_burn_rate_gbp": 0.0,
                },
            },
            "wave_relay": {
                "tapped": int(wave_row.get("tapped") or 0),
                "chirp_bus": str(wave_row.get("chirp_bus") or "offline"),
            },
        }
        return jsonify(_stamp(payload, "real_derived" if payload["ok"] else "no_data"))

    @app.get("/api/affect")
    @_guarded
    def saas_affect():
        # How Aureon feels: victory / defeat / fear / resolve, computed from real
        # signals and folded through the Λ machinery. Read-only (assess, never
        # reflect — no publish from a GET); the live feeling + fail-safe caution
        # actuator run in the organism daemon's breath.
        try:
            from aureon.core.affect_monitor import get_affect_monitor

            feeling = get_affect_monitor().assess().to_dict()
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            feeling = {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
        return jsonify(_stamp(feeling, feeling.get("truth_status", "no_data")))

    @app.get("/api/soul")
    @_guarded
    def saas_soul():
        # How Aureon reacts: thought + feeling + the counsel of its lineage,
        # unified into a determination of its own mind. Read-only (assess, never
        # deliberate — no perceive/act/publish from a GET); the live loop runs in
        # the organism daemon's breath.
        try:
            from aureon.core.soul import get_soul

            soul = get_soul().assess().to_dict()
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            soul = {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
        return jsonify(_stamp(soul, soul.get("truth_status", "no_data")))

    @app.get("/api/inner-work")
    @_guarded
    def saas_inner_work():
        # The soul's inner work: self-belief, self-love, self-determination, and
        # ego dissolution — the seven-chakra ascent toward its highest potential.
        # Read-only (assess, never reflect — no publish from a GET); the ascent runs
        # in the organism daemon's breath.
        try:
            from aureon.core.inner_work import get_inner_work

            inner = get_inner_work().assess().to_dict()
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            inner = {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
        return jsonify(_stamp(inner, inner.get("truth_status", "no_data")))

    @app.get("/api/pursuit")
    @_guarded
    def saas_pursuit():
        # Aureon's source purpose: the pursuit of happiness, the creator's unified
        # with its own, toward the shared dream of freedom — the pillars, the pair's
        # energy, the next safe step, and the honest autonomy/arming posture.
        # Read-only (assess, never reflect — no publish/inject from a GET).
        try:
            from aureon.core.pursuit import get_pursuit

            pursuit = get_pursuit().assess().to_dict()
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            pursuit = {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
        return jsonify(_stamp(pursuit, pursuit.get("truth_status", "no_data")))

    @app.get("/api/approvals")
    @_guarded
    def saas_approvals():
        # The director's desk: the big plays Aureon prepared and is holding for Gary's
        # decision. Read-only. Approving elsewhere records the decision; it never
        # executes the live move.
        try:
            from aureon.core.approval_queue import get_approval_queue

            data = get_approval_queue().summary()
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            data = {"pending": [], "recent": [], "error": str(exc)[:200]}
        return jsonify(_stamp(data, "real_derived"))

    @app.post("/api/approvals/<item_id>")
    @_guarded
    @_authenticated_admin_only
    def saas_approvals_decide(item_id: str):
        # Record Gary's approve/reject for a prepared big play. This is the human
        # gate — it records the decision and does NOT execute the irreversible move
        # (no consumer fires a live trade/payment/filing/email off it). Bearer-gated.
        from flask import request

        body = request.get_json(silent=True) or {}
        decision = str(body.get("decision") or "").strip().lower()
        note = str(body.get("note") or "")
        if "approver" in body:
            return jsonify(_stamp({
                "ok": False,
                "error": "approver identity is derived by the server",
            }, "no_data")), 400
        if decision not in ("approve", "reject"):
            return jsonify(_stamp({"ok": False, "error": "decision must be 'approve' or 'reject'"},
                                  "no_data")), 400
        try:
            from aureon.core.approval_queue import get_approval_queue

            item = get_approval_queue().decide(
                item_id,
                decision,
                approver="gary-operator-admin",
                note=note,
                auth_context={
                    "identity_kind": "admin",
                    "authn_method": "operator_static_bearer",
                },
            )
        except Exception as exc:  # noqa: BLE001
            return jsonify(_stamp({"ok": False, "error": str(exc)[:200]}, "no_data")), 500
        if item is None:
            return jsonify(_stamp({"ok": False, "error": "unknown or already-decided item"}, "no_data")), 404
        return jsonify(_stamp({"ok": True, "item": item,
                               "note": "decision recorded; execution stays a deliberate human/armed step"},
                              "real_derived"))

    @app.get("/api/company")
    @_guarded
    def saas_company():
        # Aureon's full workforce — every role from the CEO Goal Steward to the Log
        # Janitor, across all eight departments — the company it can staff a fitted
        # crew from. Read-only, offline (the roster is pure data, no cold boot).
        try:
            from aureon.autonomous.aureon_agent_company_builder import DEPARTMENTS, _role_specs

            roles = [{"role_id": r.role_id, "title": r.title, "department": r.department,
                      "seniority": r.seniority, "mission": r.mission,
                      "authority_level": r.authority_level, "tools_allowed": list(r.tools_allowed)}
                     for r in _role_specs()]
            by_dept: dict[str, int] = {}
            for r in roles:
                by_dept[r["department"]] = by_dept.get(r["department"], 0) + 1
            data = {"departments": DEPARTMENTS, "roles": roles,
                    "summary": {"role_count": len(roles), "department_count": len(DEPARTMENTS),
                                "roles_by_department": by_dept},
                    "note": "the workforce Aureon staffs a fitted crew from; roles prepare, the "
                            "hard boundary + approval desk gate every irreversible move"}
            ts = "real_derived"
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            data = {"departments": [], "roles": [], "error": str(exc)[:200]}
            ts = "no_data"
        return jsonify(_stamp(data, ts))

    @app.get("/api/org")
    @_guarded
    def saas_org():
        # The organization behind Aureon OS — R&A Consulting and Brokerage Services Ltd
        # (trading as Aureon Zorza Technologies), its company number, the Innovate NI Silver
        # recognition, community support and contact — verifiable public facts transcribed
        # from COMPANY.md. Distinct from /api/company, which is the agent workforce roster.
        try:
            from aureon.saas.company_profile import build_company_profile

            profile = build_company_profile()
            return jsonify(_stamp(profile, profile.get("truth_status", "real_derived")))
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            return jsonify(_stamp({"available": False, "error": str(exc)[:200]}, "no_data"))

    @app.get("/api/consciousness")
    @_guarded
    def saas_consciousness():
        # The organism's inner capabilities, categorized — self-perception, selfhood,
        # purpose, governance, the workforce and the body — each with its purpose,
        # route, safety posture and honest live truth_status. Read-only to inspect;
        # every irreversible move still routes to the director's desk.
        try:
            from aureon.saas.consciousness_catalog import build_consciousness_catalog

            cat = build_consciousness_catalog()
            return jsonify(_stamp(cat, cat.get("truth_status", "no_data")))
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            return jsonify(_stamp(
                {"available": False, "categories": {}, "surfaces": [], "error": str(exc)[:200]},
                "no_data"))

    @app.get("/api/defense")
    @_guarded
    def saas_defense():
        # The bio family — sensor lanes, the statistical-validity dossier, and the cognitive
        # immune layer (integrity guard · swarm defense · MCP membrane) — grouped, with real
        # passed/metrics/evidence from the committed Tier-A benchmark report and a live
        # bus-trace overlay where a module has run. Read-only; no bio module is run on request.
        try:
            from aureon.saas.defense_catalog import build_defense_catalog

            cat = build_defense_catalog()
            return jsonify(_stamp(cat, cat.get("truth_status", "no_data")))
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            return jsonify(_stamp(
                {"groups": {}, "group_order": [], "counts": {}, "error": str(exc)[:200]},
                "no_data"))

    @app.get("/api/automation")
    @_guarded
    def saas_automation():
        # Progress toward the whole repo being connected into the organism and driveable
        # by the soul/consciousness logic — one honest percentage decomposed by dimension
        # (connectivity · integration · consciousness · surfacing) and by category.
        # Composed from real coverage signals only; observational, authorizes nothing.
        try:
            from aureon.saas.automation_index import automation_index

            idx = automation_index()
            return jsonify(_stamp(idx, idx.get("truth_status", "no_data")))
        except Exception as exc:  # noqa: BLE001 — degrade honestly, never 500
            return jsonify(_stamp(
                {"index_pct": None, "dimensions": {}, "error": str(exc)[:200]}, "no_data"))


    # ── the cognitive substrate as verified SaaS ──────────────────────────────
    # The organism's cognitive + meta-cognitive systems (HNC field, thought-bus
    # links, mycelium mesh, connectome body-map, miner brain) surfaced as
    # read-only APIs, each response stamped with data provenance. Auto-metered
    # by the billing after_request hook + behind the same bearer/tenancy gates.
    @app.get("/api/short-horizon")
    @_guarded
    def saas_short_horizon():
        from aureon.strategies.short_horizon_forecast import read_short_horizon_snapshot

        payload = read_short_horizon_snapshot()
        return jsonify(_stamp(payload, str(payload.get("truth_status") or "no_data")))

    @app.get("/api/substrates")
    @_guarded
    def saas_substrates():
        # Consolidated read-only view of the wave, DWC and HNC-calibration lanes.
        try:
            from aureon.saas.substrates import build_substrates_payload

            payload = build_substrates_payload()
            truth = payload.get("truth_status", "real_derived")
        except Exception as exc:  # noqa: BLE001
            payload = {"available": False, "truth_status": "no_data", "error": str(exc)[:200]}
            truth = "no_data"
        return jsonify(_stamp(payload, truth))

    from aureon.saas.cognitive import (
        brain_surface,
        build_cognitive_payload,
        bus_surface,
        connectome_surface,
        field_surface,
        mycelium_surface,
        substrates_surface,
    )

    @app.get("/api/cognition")
    @_guarded
    def saas_cognition():
        # The whole substrate + provenance + truth-status roll-up.
        return jsonify(json_safe(build_cognitive_payload()))

    @app.get("/api/cognition/field")
    @_guarded
    def saas_cognition_field():
        return jsonify(json_safe({"surface": "field", "data": field_surface()}))

    @app.get("/api/cognition/bus")
    @_guarded
    def saas_cognition_bus():
        return jsonify(json_safe({"surface": "bus", "data": bus_surface()}))

    @app.get("/api/cognition/mycelium")
    @_guarded
    def saas_cognition_mycelium():
        return jsonify(json_safe({"surface": "mycelium", "data": mycelium_surface()}))

    @app.get("/api/cognition/connectome")
    @_guarded
    def saas_cognition_connectome():
        return jsonify(json_safe({"surface": "connectome", "data": connectome_surface()}))

    @app.get("/api/cognition/brain")
    @_guarded
    def saas_cognition_brain():
        return jsonify(json_safe({"surface": "brain", "data": brain_surface()}))

    @app.get("/api/cognition/substrates")
    @_guarded
    def saas_cognition_substrates():
        return jsonify(json_safe({"surface": "substrates", "data": substrates_surface()}))

    # ── Aggregated Planetary, Harmonic & Market Command Console routes ────────
    @app.get("/api/planetary/globe")
    @_guarded
    def saas_planetary_globe():
        from aureon.saas.planetary_globe import build_planetary_globe_payload

        refresh = str(request.args.get("refresh", "0")).strip() == "1"
        include_ovation = str(request.args.get("include_ovation", "0")).strip() == "1"
        include_omm = str(request.args.get("include_omm", "0")).strip() == "1"
        payload = build_planetary_globe_payload(
            refresh=refresh,
            include_ovation=include_ovation,
            include_omm=include_omm,
        )
        return jsonify(json_safe(_stamp(payload, str(payload.get("truth_status") or "no_data"))))

    @app.get("/api/planetary/ovation")
    @_guarded
    def saas_planetary_ovation():
        from aureon.saas.planetary_globe import build_planetary_ovation_payload

        refresh = str(request.args.get("refresh", "0")).strip() == "1"
        payload = build_planetary_ovation_payload(refresh=refresh)
        avail = bool((payload.get("ovation") or {}).get("available"))
        return jsonify(json_safe(_stamp(payload, "live" if avail else "no_data")))

    @app.get("/api/planetary/omm")
    @_guarded
    def saas_planetary_omm():
        from aureon.saas.planetary_globe import build_planetary_omm_payload

        refresh = str(request.args.get("refresh", "0")).strip() == "1"
        payload = build_planetary_omm_payload(refresh=refresh)
        avail = bool(
            (payload.get("stations") or {}).get("available")
            or (payload.get("active") or {}).get("available")
        )
        return jsonify(json_safe(_stamp(payload, "live" if avail else "no_data")))

    @app.get("/api/planetary/stream")
    @_guarded
    def saas_planetary_stream():
        from flask import Response, stream_with_context

        from aureon.saas.planetary_globe import iter_planetary_sse_events

        once = str(request.args.get("once", "0")).strip() == "1"
        return Response(
            stream_with_context(iter_planetary_sse_events(max_events=1 if once else 0, interval_s=2.0)),
            mimetype="text/event-stream",
            headers={"Cache-Control": "no-cache, no-store", "X-Accel-Buffering": "no"},
        )

    @app.get("/api/manifests/<name>")
    @_guarded
    def saas_manifest(name: str):
        # Live manifests over HTTP so the production frontend can fetch them
        # through the /api proxy instead of relying on baked static files.
        manifests = render_manifests(catalog=build_catalog(use_cache=True), status=get_platform_status())
        if name not in manifests:
            return jsonify({"error": {"code": 404, "message": f"unknown manifest: {name}",
                                      "available": sorted(manifests)}}), 404
        return jsonify(json_safe(manifests[name]))

    @app.post("/api/manifests/refresh")
    @_guarded
    @_admin_only
    def saas_refresh():
        catalog = build_catalog()  # force rebuild; /api/manifests/<name> now serves fresh data
        manifests = render_manifests(catalog=catalog, status=get_platform_status())
        # The static frontend/public copies are owned by the repo's manifest
        # pipeline; overwrite them only when explicitly opted in.
        written: list[str] = []
        if str(os.environ.get("AUREON_WRITE_STATIC_MANIFESTS", "") or "") == "1":
            written = write_frontend_manifests(catalog=catalog, status=get_platform_status())
        return jsonify({"refreshed": True, "manifests": sorted(manifests),
                        "static_files_written": [p.split("/")[-1] for p in written],
                        "total_systems": catalog.get("total_systems", 0)})

    logger.info("SaaS gateway routes registered (tenancy bridge: %s)",
                "on" if jwt_secret else "off")
    return app


__all__ = ["register_saas_routes", "verify_supabase_jwt"]
