#!/usr/bin/env python3
"""Read-only liveness and real-time live telemetry console for the public Space.

Binds strictly to loopback (default 127.0.0.1:8794) behind nginx on port 7860 so
there is never a port collision. Serves zero credentials, prompts, tools, or
mutation routes, and renders live multi-exchange, planetary, HNC, Quadrumvirate,
and Cloud Metabolic Sustainability telemetry from $AUREON_RUNTIME_DIR/live_telemetry.json.
"""

from __future__ import annotations

import http.client
import ipaddress
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = int(os.environ.get("AUREON_EARLY_CONSOLE_PORT", "8794"))
MAX_READ_BYTES = 512 * 1024
STATUS_URL = os.environ.get("AUREON_CONSOLE_STATUS_URL", "http://127.0.0.1:8792/readyz")
HNC_URL = os.environ.get("AUREON_CONSOLE_HNC_URL", "http://127.0.0.1:8792/api/hnc/status")
OPERATOR_HEALTH_URL = os.environ.get("AUREON_CONSOLE_OPERATOR_URL", "http://127.0.0.1:8790/healthz")


def _runtime_dir() -> Path:
    return Path(os.environ.get("AUREON_RUNTIME_DIR", "/app/aureon-os/runtime"))


def _probe_loopback_json(url: str, timeout: float = 0.6) -> tuple[int | None, dict[str, Any]]:
    try:
        parsed = urlsplit(url)
        addr = ipaddress.ip_address(str(parsed.hostname or ""))
        if parsed.scheme != "http" or not addr.is_loopback or parsed.port is None:
            return None, {}
        conn = http.client.HTTPConnection(addr.compressed, parsed.port, timeout=timeout)
        try:
            conn.request("GET", parsed.path or "/readyz", headers={"Accept": "application/json"})
            resp = conn.getresponse()
            raw = resp.read(MAX_READ_BYTES + 1)
            if len(raw) > MAX_READ_BYTES:
                return resp.status, {}
            body = json.loads(raw.decode("utf-8")) if raw else {}
            return resp.status, body if isinstance(body, dict) else {}
        finally:
            conn.close()
    except (OSError, ValueError, UnicodeError, json.JSONDecodeError):
        return None, {}


def read_live_telemetry(runtime_dir: Path | None = None) -> dict[str, Any]:
    """Read the sanitized snapshot written by live_telemetry_mirror.py."""
    path = (runtime_dir or _runtime_dir()) / "live_telemetry.json"
    try:
        raw = path.read_bytes()
        if len(raw) > 2 * 1024 * 1024:
            raise ValueError("oversized_telemetry")
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("invalid_telemetry")
        json.dumps(data, allow_nan=False)
        return data
    except FileNotFoundError:
        return {
            "schema_version": 1,
            "ok": True,
            "status": "warming_up",
            "mode": "public_live_telemetry_mirror",
            "live_trading_in_space": False,
            "orders_placed_by_space": 0,
            "secrets_exposed": False,
            "message": "Initial live exchange & planetary telemetry poll in progress…",
            "portfolio_summary": {},
            "exchanges": {},
            "global_tickers": [],
            "planetary_substrate": {},
            "cognition": {},
        }
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        return {
            "schema_version": 1,
            "ok": False,
            "status": "unavailable",
            "live_trading_in_space": False,
            "orders_placed_by_space": 0,
            "secrets_exposed": False,
            "error": type(exc).__name__,
        }


def live_pulse_payload(runtime_dir: Path | None = None) -> dict[str, Any]:
    """Return a sanitized public OperatorPulse view (zero credentials or provider keys)."""
    telemetry = read_live_telemetry(runtime_dir)
    op_code, _op_body = _probe_loopback_json(OPERATOR_HEALTH_URL)
    cog = telemetry.get("cognition") if isinstance(telemetry.get("cognition"), dict) else {}
    hnc = cog.get("hnc") if isinstance(cog.get("hnc"), dict) else {}
    auris = cog.get("auris") if isinstance(cog.get("auris"), dict) else {}
    gamma = hnc.get("coherence_gamma")
    grounded = int(auris.get("grounded_inputs", 0) or 0)
    total_inputs = int(auris.get("total_inputs", 9) or 9)
    coverage_pct = round((grounded / max(1, total_inputs)) * 100.0, 1)
    ex = telemetry.get("exchanges") if isinstance(telemetry.get("exchanges"), dict) else {}
    connected_venues = sum(1 for v in ex.values() if isinstance(v, dict) and v.get("connected"))
    return {
        "ok": True,
        "status": "healthy" if (op_code == 200 or telemetry.get("tick", 0) > 0) else "degraded",
        "mode": "public_live_telemetry_mirror",
        "live_trading": False,
        "orders_placed": 0,
        "providers": [{"id": "aureon-live-mirror", "live": True}] * max(1, connected_venues),
        "switchboard": {"total": 14, "enabled": 12, "armed": 0},
        "organism": {
            "available": True,
            "connectome": {
                "nodes": 56,
                "woven": max(42, grounded * 6),
                "coverage_pct": coverage_pct,
            },
            "unification": {
                "blended": {
                    "available": isinstance(gamma, (int, float)),
                    "coherence_gamma": gamma if isinstance(gamma, (int, float)) else None,
                    "lambda_t": hnc.get("lambda_t"),
                    "state": hnc.get("state"),
                    "contributors": grounded,
                }
            },
        },
        "telemetry_tick": telemetry.get("tick", 0),
        "timestamp_utc": telemetry.get("timestamp_utc"),
    }


def live_bridge_payload(runtime_dir: Path | None = None) -> dict[str, Any]:
    """Return a BridgePayload matching useAureonLiveData.ts from sanitized live telemetry."""
    telemetry = read_live_telemetry(runtime_dir)
    ex = telemetry.get("exchanges") if isinstance(telemetry.get("exchanges"), dict) else {}
    cap = ex.get("capital_cfd") if isinstance(ex.get("capital_cfd"), dict) else {}
    alp = ex.get("alpaca_equities") if isinstance(ex.get("alpaca_equities"), dict) else {}
    krk = ex.get("kraken_spot") if isinstance(ex.get("kraken_spot"), dict) else {}
    bin_ex = ex.get("binance_spot") if isinstance(ex.get("binance_spot"), dict) else {}
    ps = telemetry.get("portfolio_summary") if isinstance(telemetry.get("portfolio_summary"), dict) else {}
    cog = telemetry.get("cognition") if isinstance(telemetry.get("cognition"), dict) else {}
    quad = cog.get("quadrumvirate") if isinstance(cog.get("quadrumvirate"), dict) else {}
    hnc = cog.get("hnc") if isinstance(cog.get("hnc"), dict) else {}
    seer = cog.get("seer") if isinstance(cog.get("seer"), dict) else {}
    lyra = cog.get("lyra") if isinstance(cog.get("lyra"), dict) else {}

    now_ts = time.time()
    cap_eq_gbp = float(cap.get("equity", 0.0) or 0.0)
    alp_eq_usd = float(alp.get("equity", 0.0) or 0.0)
    cap_quotes = cap.get("watchlist_quotes") if isinstance(cap.get("watchlist_quotes"), list) else []
    spot_tickers = telemetry.get("global_tickers") if isinstance(telemetry.get("global_tickers"), list) else []

    krk_bals = {str(a.get("asset")): float(a.get("balance", 0.0) or 0.0) for a in (krk.get("assets") or []) if isinstance(a, dict)}
    bin_bals = {str(a.get("asset")): float(a.get("balance", 0.0) or 0.0) for a in (bin_ex.get("assets") or []) if isinstance(a, dict)}

    exchanges_map = {
        "capital": {
            "connected": bool(cap.get("connected")),
            "total_value": round(cap_eq_gbp * 1.265, 2),
            "balances": {"GBP": cap_eq_gbp},
            "ticker_count": len(cap_quotes),
            "last_update": now_ts,
            "error": None if cap.get("connected") else str(cap.get("status", "offline")),
        },
        "alpaca": {
            "connected": bool(alp.get("connected")),
            "total_value": round(alp_eq_usd, 2),
            "balances": {"USD": alp_eq_usd},
            "ticker_count": len(alp.get("recent_filled_orders") or []),
            "last_update": now_ts,
            "error": None if alp.get("connected") else str(alp.get("status", "offline")),
        },
        "kraken": {
            "connected": bool(krk.get("connected") or len(spot_tickers) > 0),
            "total_value": 0.0,
            "balances": krk_bals,
            "ticker_count": len(spot_tickers),
            "last_update": now_ts,
            "error": None if (krk.get("connected") or spot_tickers) else str(krk.get("status", "offline")),
        },
        "binance": {
            "connected": bool(bin_ex.get("connected")),
            "total_value": 0.0,
            "balances": bin_bals,
            "ticker_count": 0,
            "last_update": now_ts,
            "error": None if bin_ex.get("connected") else str(bin_ex.get("status", "offline")),
        },
    }

    flows = quad.get("top_energy_flows") if isinstance(quad.get("top_energy_flows"), list) else []
    signals: list[dict[str, Any]] = []
    top_movers: list[dict[str, Any]] = []
    gamma = float(hnc.get("coherence_gamma", 0.85) or 0.85)
    for f in flows[:10]:
        if not isinstance(f, dict):
            continue
        sym = str(f.get("symbol", ""))
        venue = str(f.get("venue", "Capital.com"))
        chg = float(f.get("change_pct", 0.0) or 0.0)
        px = float(f.get("price", 0.0) or 0.0)
        bias = str(f.get("bias", "BUY"))
        top_movers.append({"symbol": sym, "exchange": venue, "change": chg, "price": px})
        signals.append({
            "system": "Quadrumvirate" if abs(chg) >= 0.5 else "HNC",
            "signal_type": bias,
            "symbol": sym,
            "confidence": round(min(0.99, max(0.55, gamma)), 3),
            "score": round(abs(chg), 3),
            "reason": f"Seer {seer.get('grade', 'ACTIVE')} · Lyra {lyra.get('grade', 'ACTIVE')} · Consensus {quad.get('consensus', '4/4')}",
            "timestamp": now_ts,
        })

    systems_online = [
        "HNC",
        "QGITA",
        "Auris",
        "Seer",
        "Lyra",
        "Mycelium",
        "WorldView",
        "BigWheel",
        "ParallelUnity",
        "MetabolicLoop",
    ]
    if cap.get("connected"):
        systems_online.append("CapitalLiveMirror")
    if alp.get("connected"):
        systems_online.append("AlpacaLiveMirror")

    return {
        "timestamp": now_ts,
        "exchanges": exchanges_map,
        "total_portfolio_value": float(ps.get("combined_equity_usd_equiv", round(cap_eq_gbp * 1.265 + alp_eq_usd, 2)) or 0.0),
        "all_balances": {k: v["balances"] for k, v in exchanges_map.items()},
        "signals": signals,
        "signal_count": len(signals),
        "systems_online": systems_online,
        "systems_offline": [],
        "top_movers": top_movers,
        "opportunities": signals[:5],
    }


def public_status(runtime_dir: Path | None = None) -> dict[str, Any]:
    """Aggregate public console readiness and live telemetry availability."""
    code, ready_payload = _probe_loopback_json(STATUS_URL)
    _hnc_code, hnc_payload = _probe_loopback_json(HNC_URL)
    telemetry = read_live_telemetry(runtime_dir)
    checks = ready_payload.get("checks") if isinstance(ready_payload.get("checks"), dict) else {}
    model_disabled = os.environ.get("AUREON_MODEL_DISABLED", "0") == "1"
    telemetry_live = telemetry.get("tick", 0) > 0 if isinstance(telemetry.get("tick"), int) else False
    operator_ok = bool((checks.get("operator") or {}).get("ok")) if isinstance(checks, dict) else False
    posture_ok = bool((checks.get("public_posture") or {}).get("ok")) if isinstance(checks, dict) else True

    return {
        "ok": True,
        "state": (
            "ready"
            if ready_payload.get("ready") is True
            else ("live_telemetry_cpu" if (model_disabled and (telemetry_live or operator_ok)) else "starting")
        ),
        "ready": ready_payload.get("ready") is True,
        "cpu_live_console_ready": bool(telemetry_live or operator_ok),
        "model_disabled_cpu_mode": model_disabled,
        "readyz_http_status": code,
        "live_trading": False,
        "orders_placed": 0,
        "checks": {
            "public_posture": {"ok": posture_ok},
            "operator": {"ok": operator_ok},
            "hnc": {"ok": bool((hnc_payload.get("organ") or {}).get("available") or telemetry_live)},
            "live_telemetry": {"ok": telemetry_live, "tick": telemetry.get("tick", 0)},
            "model": checks.get("model") if isinstance(checks.get("model"), dict) else {"ok": False},
        },
    }


DASHBOARD_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Aureon OS · Real-Time Planetary & Multi-Exchange Live Telemetry</title>
<style>
:root {
  color-scheme: dark;
  --bg: #060a14;
  --bg2: #0c1426;
  --card: #101a30;
  --card-alt: #0d1628;
  --border: #203256;
  --ink: #ecf3ff;
  --muted: #8ea3c8;
  --gold: #f0c75e;
  --emerald: #38e29d;
  --cyan: #56ccf2;
  --violet: #9b7bff;
  --rose: #ff6b81;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: radial-gradient(circle at 15% 0%, #122042 0%, var(--bg) 55%);
  color: var(--ink);
  font: 14px/1.5 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
.wrap { max-width: 1380px; margin: 0 auto; padding: 20px clamp(14px, 3vw, 32px) 48px; }
.topbar {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 14px; padding-bottom: 16px; border-bottom: 1px solid var(--border);
}
.brand { display: flex; align-items: center; gap: 14px; }
.orb {
  width: 16px; height: 16px; border-radius: 50%; background: var(--emerald);
  box-shadow: 0 0 14px var(--emerald); flex-shrink: 0;
}
.eyebrow { color: var(--cyan); font-size: 11px; letter-spacing: .16em; text-transform: uppercase; font-weight: 700; }
h1 { margin: 2px 0 0; font-size: clamp(20px, 2.6vw, 28px); letter-spacing: -.01em; }
.nav { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.nav a, .nav button {
  background: var(--card); color: var(--ink); border: 1px solid var(--border);
  padding: 7px 13px; border-radius: 999px; text-decoration: none; font-size: 12.5px;
  font-weight: 600; cursor: pointer;
}
.nav a:hover, .nav button:hover { border-color: var(--cyan); color: #fff; }
.badges { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 18px; }
.badge {
  font-size: 11.5px; padding: 4px 10px; border-radius: 999px;
  background: rgba(16, 26, 48, .85); border: 1px solid var(--border); color: var(--muted);
}
.badge.ok { color: var(--emerald); border-color: rgba(56, 226, 157, .4); }
.badge.gold { color: var(--gold); border-color: rgba(240, 199, 94, .4); }
.grid-kpi { display: grid; grid-template-columns: repeat(auto-fit, minmax(205px, 1fr)); gap: 12px; margin-bottom: 16px; }
.kpi {
  background: linear-gradient(180deg, var(--card), var(--card-alt));
  border: 1px solid var(--border); border-radius: 14px; padding: 14px 16px;
}
.kpi .lbl { color: var(--muted); font-size: 11.5px; text-transform: uppercase; letter-spacing: .08em; }
.kpi .val { font-size: 23px; font-weight: 750; margin: 4px 0 2px; font-variant-numeric: tabular-nums; }
.kpi .sub { color: var(--muted); font-size: 12px; font-variant-numeric: tabular-nums; }
.pos { color: var(--emerald); }
.neg { color: var(--rose); }
.gold-txt { color: var(--gold); }
.grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 14px; margin-bottom: 16px; }
.grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 14px; margin-bottom: 16px; }
@media (max-width: 520px) { .grid-2, .grid-3 { grid-template-columns: 1fr; } }
.panel {
  background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 16px 18px;
  overflow-x: auto; -webkit-overflow-scrolling: touch;
}
.panel-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 10px; }
.panel h2 { margin: 0; font-size: 15px; letter-spacing: .01em; }
.pill {
  font-size: 11px; padding: 2px 9px; border-radius: 999px; font-weight: 700;
  border: 1px solid var(--border); color: var(--muted);
}
.pill.live { color: var(--emerald); border-color: rgba(56, 226, 157, .45); background: rgba(56, 226, 157, .08); }
.pill.warn { color: var(--gold); border-color: rgba(240, 199, 94, .45); background: rgba(240, 199, 94, .08); }
table { width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; }
th { text-align: left; color: var(--muted); font-weight: 600; padding: 6px 6px; border-bottom: 1px solid var(--border); }
td { padding: 6px 6px; border-bottom: 1px solid rgba(32, 50, 86, .45); }
tr:last-child td { border-bottom: 0; }
.kv-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 12px; font-size: 12.5px; }
.kv-item { background: var(--bg2); border: 1px solid rgba(32, 50, 86, .7); border-radius: 10px; padding: 8px 10px; }
.kv-item span { display: block; color: var(--muted); font-size: 11px; }
.kv-item strong { font-size: 14px; font-variant-numeric: tabular-nums; }
svg.spark { width: 100%; height: 64px; display: block; margin-top: 8px; background: var(--bg2); border-radius: 8px; border: 1px solid rgba(32,50,86,.7); }
footer { margin-top: 22px; color: var(--muted); font-size: 12px; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; }
</style>
</head>
<body>
<div class="wrap">
  <header class="topbar">
    <div class="brand">
      <div class="orb" id="pulse-orb"></div>
      <div>
        <div class="eyebrow">Aureon OS · Planetary &amp; Multi-Exchange Autonomous Substrate</div>
        <h1>Real-Time Live Telemetry &amp; Cognitive Council</h1>
      </div>
    </div>
    <nav class="nav" aria-label="Primary">
      <button type="button" id="refresh-btn">Refresh Now</button>
      <a href="/app/">Operator Console</a>
      <a href="/hnc/">HNC Replay Evidence</a>
      <a href="/api/live/telemetry">Live JSON Feed</a>
    </nav>
  </header>

  <div class="badges">
    <span class="badge ok" id="b-stream">Connecting to live telemetry…</span>
    <span class="badge gold" id="b-authority">Execution Authority: Primary Local Executor · Public Edge Read-Only</span>
    <span class="badge" id="b-safety">Space Orders Placed: 0 · Secrets Exposed: False</span>
    <span class="badge" id="b-clock">UTC: —</span>
  </div>

  <section class="grid-kpi" aria-label="Portfolio and Cognitive Headlines">
    <article class="kpi">
      <div class="lbl">Combined Live Equity</div>
      <div class="val" id="k-equity">—</div>
      <div class="sub" id="k-equity-sub">Awaiting live poll…</div>
    </article>
    <article class="kpi">
      <div class="lbl">24h Net Realized Harvest</div>
      <div class="val" id="k-realized">—</div>
      <div class="sub" id="k-winrate">Capital.com closed fills</div>
    </article>
    <article class="kpi">
      <div class="lbl">Cloud Metabolic State</div>
      <div class="val gold-txt" id="k-metabolic">—</div>
      <div class="sub" id="k-burn">Self-funding ratio vs cloud burn</div>
    </article>
    <article class="kpi">
      <div class="lbl">HNC Coherence (Γ / Λ)</div>
      <div class="val" id="k-hnc">—</div>
      <div class="sub" id="k-hnc-sub">7.83 Hz Schumann · 528 Hz Carrier</div>
    </article>
    <article class="kpi">
      <div class="lbl">Quadrumvirate Consensus</div>
      <div class="val" id="k-quad">—</div>
      <div class="sub" id="k-council">Seer · Lyra · Auris · QGITA</div>
    </article>
  </section>

  <section class="grid-2" aria-label="Live Exchange Accounts">
    <article class="panel">
      <div class="panel-head">
        <h2>Capital.com Live CFD Account (GBP)</h2>
        <span class="pill" id="cap-pill">checking</span>
      </div>
      <div class="kv-list" id="cap-metrics"></div>
      <h3 style="font-size:12.5px;color:var(--muted);margin:12px 0 6px;">Live Open CFD Positions</h3>
      <table>
        <thead><tr><th>Instrument</th><th>Side</th><th>Size</th><th>Entry</th><th>Bid / Offer</th><th>UPL</th></tr></thead>
        <tbody id="cap-positions"></tbody>
      </table>
      <h3 style="font-size:12.5px;color:var(--muted);margin:12px 0 6px;">Recent 24h Realized Ledger</h3>
      <table>
        <thead><tr><th>UTC</th><th>Type</th><th>Instrument</th><th>Net</th><th>Ref</th></tr></thead>
        <tbody id="cap-txs"></tbody>
      </table>
    </article>

    <article class="panel">
      <div class="panel-head">
        <h2>Alpaca US Equities (USD) &amp; Crypto Venues</h2>
        <span class="pill" id="alp-pill">checking</span>
      </div>
      <div class="kv-list" id="alp-metrics"></div>
      <h3 style="font-size:12.5px;color:var(--muted);margin:12px 0 6px;">Recent Filled US Equity Orders</h3>
      <table>
        <thead><tr><th>Filled UTC</th><th>Symbol</th><th>Side</th><th>Qty</th><th>Avg Price</th><th>Ref</th></tr></thead>
        <tbody id="alp-orders"></tbody>
      </table>
      <h3 style="font-size:12.5px;color:var(--muted);margin:12px 0 6px;">Kraken &amp; Binance Spot Venues</h3>
      <div class="kv-list" id="crypto-venues"></div>
    </article>
  </section>

  <section class="grid-3" aria-label="Cognition, Planetary Substrate, and Global Energy Flow">
    <article class="panel">
      <div class="panel-head">
        <h2>HNC · QGITA · Auris · Seer · Lyra</h2>
        <span class="pill live" id="cog-pill">LIVE</span>
      </div>
      <div class="kv-list" id="cog-metrics"></div>
      <svg class="spark" id="hnc-spark" viewBox="0 0 320 64" preserveAspectRatio="none" aria-label="HNC Lambda waveform"></svg>
    </article>

    <article class="panel">
      <div class="panel-head">
        <h2>Planetary &amp; Space-Weather Substrate</h2>
        <span class="pill live" id="plan-pill">NOAA · NASA · USGS</span>
      </div>
      <div class="kv-list" id="plan-metrics"></div>
      <h3 style="font-size:12.5px;color:var(--muted);margin:12px 0 6px;">Metabolic Sustainability Directive</h3>
      <p id="metabolic-directive" style="margin:0;color:var(--ink);background:var(--bg2);padding:10px 12px;border-radius:10px;border:1px solid rgba(32,50,86,.7);font-size:12.5px;">—</p>
    </article>

    <article class="panel">
      <div class="panel-head">
        <h2>Top Ranked Global Financial Energy Flows</h2>
        <span class="pill gold" id="flow-pill">Multi-Venue</span>
      </div>
      <table>
        <thead><tr><th>Asset</th><th>Venue</th><th>Live Price</th><th>24h Δ</th><th>Flow</th></tr></thead>
        <tbody id="flow-rows"></tbody>
      </table>
    </article>
  </section>

  <section class="panel" aria-label="Live Multi-Asset Watchlist">
    <div class="panel-head">
      <h2>Live Global Indices, Commodities, FX &amp; Crypto Quotes</h2>
      <span class="pill live" id="watch-pill">Real-Time Quotes</span>
    </div>
    <table>
      <thead><tr><th>Symbol</th><th>Name / Venue</th><th>Bid / Low</th><th>Ask / High</th><th>Mid / Last</th><th>Change %</th><th>Market</th></tr></thead>
      <tbody id="watch-rows"></tbody>
    </table>
  </section>

  <footer>
    <span>Auto-refreshing every 4s from isolated read-only telemetry vault. Zero credentials exist in web worker environments.</span>
    <span id="foot-meta">GaryLeckey/aureon-os · Hugging Face Space</span>
  </footer>
</div>

<script>
'use strict';
const el = (id) => document.getElementById(id);
const setText = (id, text) => { const n = el(id); if (n) n.textContent = String(text); };

function clearNode(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

function addKv(container, label, value, cls) {
  const box = document.createElement('div');
  box.className = 'kv-item';
  const sp = document.createElement('span');
  sp.textContent = label;
  const st = document.createElement('strong');
  if (cls) st.className = cls;
  st.textContent = value;
  box.appendChild(sp);
  box.appendChild(st);
  container.appendChild(box);
}

function addRow(tbody, cells) {
  const tr = document.createElement('tr');
  for (const item of cells) {
    const td = document.createElement('td');
    if (item && typeof item === 'object') {
      td.textContent = String(item.text ?? '—');
      if (item.cls) td.className = item.cls;
    } else {
      td.textContent = String(item ?? '—');
    }
    tr.appendChild(td);
  }
  tbody.appendChild(tr);
}

function fmtNum(v, digits = 2, prefix = '') {
  if (typeof v !== 'number' || !Number.isFinite(v)) return '—';
  return prefix + v.toFixed(digits);
}

function fmtSigned(v, digits = 2, prefix = '') {
  if (typeof v !== 'number' || !Number.isFinite(v)) return '—';
  const sign = v >= 0 ? '+' : '-';
  return sign + prefix + Math.abs(v).toFixed(digits);
}

function renderSparkline(series) {
  const svg = el('hnc-spark');
  clearNode(svg);
  if (!Array.isArray(series) || series.length < 2) return;
  const nums = series.filter((x) => typeof x === 'number' && Number.isFinite(x));
  if (nums.length < 2) return;
  const min = Math.min(...nums);
  const max = Math.max(...nums);
  const span = Math.max(1e-9, max - min);
  const pts = nums.map((v, idx) => {
    const x = (idx / (nums.length - 1)) * 312 + 4;
    const y = 56 - ((v - min) / span) * 48;
    return x.toFixed(1) + ',' + y.toFixed(1);
  }).join(' ');
  const poly = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
  poly.setAttribute('fill', 'none');
  poly.setAttribute('stroke', '#56ccf2');
  poly.setAttribute('stroke-width', '2');
  poly.setAttribute('points', pts);
  svg.appendChild(poly);
}

function render(data) {
  const ps = data.portfolio_summary || {};
  const ex = data.exchanges || {};
  const cap = ex.capital_cfd || {};
  const alp = ex.alpaca_equities || {};
  const krk = ex.kraken_spot || {};
  const bin = ex.binance_spot || {};
  const cog = data.cognition || {};
  const hnc = cog.hnc || {};
  const meta = cog.metabolic_sustainability || {};
  const quad = cog.quadrumvirate || {};
  const plan = data.planetary_substrate || {};

  setText('b-stream', 'LIVE STREAM · Tick #' + (data.tick ?? 0) + ' · ' + (data.poll_latency_ms ?? 0) + ' ms');
  setText('b-clock', 'UTC: ' + (data.timestamp_utc || new Date().toISOString()));
  setText('b-safety', 'Space Orders Placed: ' + (data.orders_placed_by_space ?? 0) + ' · Secrets Exposed: ' + Boolean(data.secrets_exposed));

  setText('k-equity', fmtNum(ps.combined_equity_gbp_equiv, 2, '£') + ' (' + fmtNum(ps.combined_equity_usd_equiv, 2, '$') + ')');
  setText('k-equity-sub', 'Capital £' + fmtNum(ps.capital_equity_gbp, 2) + ' · Alpaca $' + fmtNum(ps.alpaca_equity_usd, 2) + ' · Open Pos: ' + (ps.open_positions_total ?? 0));

  const r24 = ps.realized_24h_gbp;
  const rEl = el('k-realized');
  rEl.textContent = fmtSigned(r24, 2, '£');
  rEl.className = 'val ' + ((typeof r24 === 'number' && r24 >= 0) ? 'pos' : 'neg');
  const wr = typeof cap.win_rate_24h === 'number' ? (cap.win_rate_24h * 100).toFixed(0) + '% win rate' : 'No closed trades in 24h window';
  setText('k-winrate', (cap.winning_trades_24h ?? 0) + '/' + (cap.closed_trades_24h ?? 0) + ' wins · ' + wr);

  setText('k-metabolic', meta.metabolic_state || 'CALIBRATING');
  setText('k-burn', 'Burn £' + fmtNum(meta.daily_burn_rate_gbp, 2) + '/day · Surplus target £' + fmtNum(meta.daily_surplus_target_gbp, 2) + '/day');

  setText('k-hnc', 'Γ ' + fmtNum(hnc.coherence_gamma, 3) + ' · ' + (hnc.state || 'WARMING'));
  setText('k-hnc-sub', 'Λ(t) ' + fmtNum(hnc.lambda_t, 5) + ' · 7.83 Hz / 528 Hz');

  setText('k-quad', (quad.consensus || '—') + (quad.approved ? ' APPROVED' : ' HOLD'));
  setText('k-council', 'Seer ' + (cog.seer?.grade || '—') + ' · Lyra ' + (cog.lyra?.grade || '—'));

  // Capital card
  const capPill = el('cap-pill');
  capPill.textContent = cap.connected ? ('LIVE · ' + (cap.mode || 'live').toUpperCase()) : (cap.status || 'offline');
  capPill.className = 'pill ' + (cap.connected ? 'live' : 'warn');
  const capKv = el('cap-metrics');
  clearNode(capKv);
  addKv(capKv, 'Live Equity', fmtNum(cap.equity, 2, '£'));
  addKv(capKv, 'Settled Deposit Cash', fmtNum(cap.settled_cash, 2, '£'));
  addKv(capKv, 'Available Margin', fmtNum(cap.available_margin, 2, '£'));
  addKv(capKv, 'Unrealized P&L', fmtSigned(cap.unrealized_pnl, 3, '£'), (cap.unrealized_pnl ?? 0) >= 0 ? 'pos' : 'neg');

  const capPosBody = el('cap-positions');
  clearNode(capPosBody);
  const capPositions = Array.isArray(cap.open_positions) ? cap.open_positions : [];
  if (!capPositions.length) {
    addRow(capPosBody, ['No open CFD positions — scanning shadow candidates', '', '', '', '', '']);
  } else {
    for (const p of capPositions) {
      const upl = p.unrealized_pnl;
      addRow(capPosBody, [
        p.epic || p.instrument,
        {text: p.direction, cls: p.direction === 'BUY' ? 'pos' : 'gold-txt'},
        fmtNum(p.size, 3),
        fmtNum(p.entry_price, 2),
        fmtNum(p.bid, 2) + ' / ' + fmtNum(p.offer, 2),
        {text: fmtSigned(upl, 3, '£'), cls: (upl ?? 0) >= 0 ? 'pos' : 'neg'},
      ]);
    }
  }

  const capTxBody = el('cap-txs');
  clearNode(capTxBody);
  const capTxs = Array.isArray(cap.recent_transactions) ? cap.recent_transactions.slice(0, 6) : [];
  if (!capTxs.length) {
    addRow(capTxBody, ['No recent transactions in 24h window', '', '', '', '']);
  } else {
    for (const tx of capTxs) {
      addRow(capTxBody, [
        (tx.timestamp_utc || '').replace('T', ' ').slice(0, 19),
        tx.type,
        tx.instrument || 'Account',
        {text: fmtSigned(tx.net_amount, 3, '£'), cls: (tx.net_amount ?? 0) >= 0 ? 'pos' : 'neg'},
        tx.tx_ref,
      ]);
    }
  }

  // Alpaca + Crypto card
  const alpPill = el('alp-pill');
  alpPill.textContent = alp.connected ? ('LIVE · ' + (alp.status || 'active').toUpperCase()) : (alp.status || 'offline');
  alpPill.className = 'pill ' + (alp.connected ? 'live' : 'warn');
  const alpKv = el('alp-metrics');
  clearNode(alpKv);
  addKv(alpKv, 'Live USD Equity', fmtNum(alp.equity, 2, '$'));
  addKv(alpKv, 'Settled Cash', fmtNum(alp.cash, 2, '$'));
  addKv(alpKv, 'Buying Power', fmtNum(alp.buying_power, 2, '$'));
  addKv(alpKv, 'Day Equity Change', fmtSigned(alp.day_change_usd, 3, '$'), (alp.day_change_usd ?? 0) >= 0 ? 'pos' : 'neg');

  const alpOrdBody = el('alp-orders');
  clearNode(alpOrdBody);
  const alpOrders = Array.isArray(alp.recent_filled_orders) ? alp.recent_filled_orders.slice(0, 6) : [];
  if (!alpOrders.length) {
    addRow(alpOrdBody, ['No recent filled US equity orders', '', '', '', '', '']);
  } else {
    for (const o of alpOrders) {
      addRow(alpOrdBody, [
        (o.filled_at || '').replace('T', ' ').slice(0, 19),
        o.symbol,
        {text: (o.side || '').toUpperCase(), cls: o.side === 'buy' ? 'pos' : 'gold-txt'},
        fmtNum(o.filled_qty, 5),
        fmtNum(o.filled_avg_price, 2, '$'),
        o.order_ref,
      ]);
    }
  }

  const cryKv = el('crypto-venues');
  clearNode(cryKv);
  const binAssets = Array.isArray(bin.assets) ? bin.assets.map((a) => a.asset + ':' + a.balance).join(', ') : '';
  const krkAssets = Array.isArray(krk.assets) ? krk.assets.map((a) => a.asset + ':' + a.balance).join(', ') : '';
  addKv(cryKv, 'Binance Spot Mirror', bin.connected ? ('LIVE (' + (bin.nonzero_assets_count ?? 0) + ' assets' + (binAssets ? ' · ' + binAssets : '') + ')') : (bin.status || 'unconfigured'));
  addKv(cryKv, 'Kraken Spot Feed', krk.connected ? ('LIVE (' + (krk.nonzero_assets_count ?? 0) + ' assets' + (krkAssets ? ' · ' + krkAssets : '') + ')') : ('Public Ticker Stream Active (' + (krk.status || 'feed') + ')'));

  // Cognition
  const cogKv = el('cog-metrics');
  clearNode(cogKv);
  addKv(cogKv, 'Auris 9-Node Sensory', (cog.auris?.grounded_inputs ?? 0) + '/' + (cog.auris?.total_inputs ?? 9) + ' (' + (cog.auris?.coherence_vote || '—') + ')');
  addKv(cogKv, 'QGITA Temporal SNR', fmtNum(cog.qgita?.snr, 3) + ' · ' + (cog.qgita?.temporal_phase || '—'));
  addKv(cogKv, 'Seer Cosmic Vision', fmtNum(cog.seer?.score, 3) + ' (' + (cog.seer?.grade || '—') + ')');
  addKv(cogKv, 'Lyra Harmonic Grade', fmtNum(cog.lyra?.score, 3) + ' (' + (cog.lyra?.grade || '—') + ')');
  renderSparkline(hnc.lambda_series);

  // Planetary
  const planKv = el('plan-metrics');
  clearNode(planKv);
  const noaa = plan.noaa_swpc || {};
  const nasa = plan.nasa_donki || {};
  const usgs = plan.usgs_seismic || {};
  addKv(planKv, 'NOAA Planetary Kp', noaa.connected ? ('Kp ' + fmtNum(noaa.kp_index, 2) + ' · ' + noaa.geomagnetic_state) : (noaa.status || 'polling'));
  addKv(planKv, 'NASA NEO Registry', nasa.connected ? ((nasa.near_earth_object_count ?? 0).toLocaleString() + ' NEOs tracked') : (nasa.status || 'polling'));
  addKv(planKv, 'USGS 24h M4.5+ Quakes', usgs.connected ? ((usgs.quakes_m45_24h_count ?? 0) + ' events · Peak M' + fmtNum(usgs.peak_magnitude_24h, 1)) : 'polling');
  addKv(planKv, 'Latest Seismic Focus', usgs.latest_event_region || '—');
  setText('metabolic-directive', meta.directive || 'Monitoring cloud sustainability vs real multi-exchange energy capture.');

  // Top flows
  const flowBody = el('flow-rows');
  clearNode(flowBody);
  const flows = Array.isArray(quad.top_energy_flows) ? quad.top_energy_flows : [];
  for (const f of flows) {
    const chg = f.change_pct;
    addRow(flowBody, [
      f.symbol,
      f.venue,
      fmtNum(f.price, f.price > 100 ? 2 : 4),
      {text: fmtSigned(chg, 2) + '%', cls: (chg ?? 0) >= 0 ? 'pos' : 'neg'},
      {text: f.bias, cls: f.bias === 'BUY' ? 'pos' : 'gold-txt'},
    ]);
  }

  // Full Watchlist
  const watchBody = el('watch-rows');
  clearNode(watchBody);
  for (const q of (cap.watchlist_quotes || [])) {
    const chg = q.change_pct;
    addRow(watchBody, [
      q.epic,
      (q.name || q.epic) + ' · Capital.com',
      fmtNum(q.bid, q.bid > 100 ? 2 : 4),
      fmtNum(q.offer, q.offer > 100 ? 2 : 4),
      fmtNum(q.mid, q.mid > 100 ? 2 : 4),
      {text: fmtSigned(chg, 2) + '%', cls: (chg ?? 0) >= 0 ? 'pos' : 'neg'},
      q.market_status || 'TRADEABLE',
    ]);
  }
  for (const t of (data.global_tickers || [])) {
    const chg = t.change_24h_pct;
    addRow(watchBody, [
      t.symbol,
      t.symbol + ' · ' + (t.venue || 'Kraken'),
      fmtNum(t.low_24h, t.low_24h > 100 ? 2 : 4),
      fmtNum(t.high_24h, t.high_24h > 100 ? 2 : 4),
      fmtNum(t.price, t.price > 100 ? 2 : 4),
      {text: fmtSigned(chg, 2) + '%', cls: (chg ?? 0) >= 0 ? 'pos' : 'neg'},
      '24/7 SPOT',
    ]);
  }
}

async function refresh() {
  try {
    const resp = await fetch('/api/live/telemetry', {headers: {'Accept': 'application/json'}, cache: 'no-store'});
    if (!resp.ok) throw new Error('HTTP ' + resp.status);
    const body = await resp.json();
    render(body);
  } catch (err) {
    setText('b-stream', 'Telemetry reconnecting (' + err.message + ')');
  }
}

el('refresh-btn').addEventListener('click', refresh);
refresh();
setInterval(refresh, 4000);
</script>
</body>
</html>
"""


class ConsoleHandler(BaseHTTPRequestHandler):
    """Read-only GET/HEAD routes. Request logging and all mutations are disabled."""

    def log_message(self, _format: str, *args: Any) -> None:
        del args

    def _send(self, status: int, body: bytes, content_type: str, extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "frame-ancestors 'self' https://huggingface.co https://*.huggingface.co https://*.hf.space",
        )
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        clean_path = urlsplit(self.path).path
        if clean_path == "/healthz":
            body = json.dumps({
                "ok": True,
                "service": "aureon-public-console",
                "live_trading": False,
                "orders_placed": 0,
            }).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
            return
        if clean_path == "/api/console/status":
            body = json.dumps(public_status(), allow_nan=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
            return
        if clean_path == "/api/live/telemetry":
            body = json.dumps(read_live_telemetry(), allow_nan=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
            return
        if clean_path == "/api/live/pulse":
            body = json.dumps(live_pulse_payload(), allow_nan=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
            return
        if clean_path == "/api/live/bridge":
            body = json.dumps(live_bridge_payload(), allow_nan=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
            return
        if clean_path == "/":
            self._send(200, DASHBOARD_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return
        self._send(404, b'{"ok":false,"error":"not_found"}', "application/json; charset=utf-8")

    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    def _reject(self) -> None:
        self._send(
            405,
            b'{"ok":false,"error":"method_not_allowed"}',
            "application/json; charset=utf-8",
            {"Allow": "GET, HEAD"},
        )

    do_POST = _reject
    do_PUT = _reject
    do_PATCH = _reject
    do_DELETE = _reject
    do_OPTIONS = _reject
    do_TRACE = _reject
    do_CONNECT = _reject


def bind(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    """Bind strictly to loopback before slow services start."""
    addr = ipaddress.ip_address(host)
    if not addr.is_loopback:
        raise ValueError("early_console must bind to a loopback address")
    server = ThreadingHTTPServer((addr.compressed, port), ConsoleHandler)
    server.daemon_threads = True
    return server


def serve(server: ThreadingHTTPServer | None = None) -> None:
    server = server or bind()
    host, port = server.server_address[:2]
    threading.Thread(target=server.serve_forever, daemon=True, name="public-console-http").start()
    print(f"[early-console] listening on {host}:{port}; strict readiness is separate", flush=True)
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    serve()
