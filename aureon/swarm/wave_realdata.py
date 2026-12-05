"""
Wave Real Data — live market questions answered through the wave swarm.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Two tasks, both on a live snapshot of the market:

* **Grover N = 6 — "which of the 64 most traded USD pairs moved most since the open?"**
  Items are the top 64 USD pairs by 24h USD volume (vwap × volume), sorted by
  volume. The oracle marks the pair with the largest |last/open − 1|. The swarm
  answers in one parallel query round.
* **BV N = 8 — "read the up/down pattern of the 8 most traded pairs."**
  Bit k is 1 if pair k is above its open. The swarm reads the 8-bit pattern in
  one round.

Source order: Aureon's shared market feed (``fresh_quotes``) if it holds enough
pairs with a 24h move, otherwise Kraken's public full ticker, fetched through
Aureon's read-only HTTP guard. No keys, no orders: read-only.

HONESTY BOUNDARY: the oracle is built from data that has already been read, so
the marked item is known classically before the swarm runs. This exercises the
swarm on real inputs and checks every answer against the classical truth. It is
not a speedup claim and not a trading signal. The swarm here is the device's
pool (simulated, device-built, or rig nodes, stamped per check).

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import time
from typing import Any

__all__ = ["fetch_universe", "grover_search", "bv_readout", "realdata_check"]

_CACHE: dict[str, Any] = {}
CACHE_S = 60.0


def _from_feed(need: int) -> list[dict[str, Any]] | None:
    try:
        from aureon.data_feeds.shared_market_feed import fresh_quotes

        rows, seen = [], set()
        for q in fresh_quotes():
            ch, vol = q.get("change_24h_pct"), q.get("volume_24h_quote")
            if ch is None or not vol or q["base"] in seen:
                continue
            seen.add(q["base"])
            rows.append({"symbol": f"{q['base']}/{q.get('venue')}", "move": float(ch) / 100.0,
                         "volume_usd": float(vol)})
        return rows if len(rows) >= need else None
    except Exception:  # noqa: BLE001
        return None


def _from_kraken() -> list[dict[str, Any]]:
    from aureon.data_feeds.shared_market_feed import KRAKEN_URL, _http_get_json

    payload = _http_get_json(KRAKEN_URL)
    if not isinstance(payload, dict) or payload.get("error"):
        raise RuntimeError(f"kraken_error: {payload.get('error') if isinstance(payload, dict) else 'bad payload'}")
    rows = []
    for pair, r in (payload.get("result") or {}).items():
        if not pair.endswith("USD") or ".d" in pair:
            continue
        try:
            last, opn = float(r["c"][0]), float(r["o"])
            vol_usd = float(r["v"][1]) * float(r["p"][1])
        except (KeyError, TypeError, ValueError, IndexError):
            continue
        if last > 0 and opn > 0 and vol_usd > 0:
            rows.append({"symbol": pair, "move": last / opn - 1.0, "volume_usd": vol_usd})
    return rows


def fetch_universe(need: int = 64, *, rows: list[dict[str, Any]] | None = None,
                   source: str | None = None) -> dict[str, Any]:
    """Top-``need`` USD pairs by 24h USD volume. ``rows`` injects a snapshot (tests, replays)."""
    now = time.time()
    if rows is None:
        hit = _CACHE.get("u")
        if hit and now - hit["fetched_at"] < CACHE_S and len(hit["items"]) >= need:
            return hit
        rows = _from_feed(need)
        source = "aureon.shared_market_feed (fresh_quotes)"
        if rows is None:
            rows = _from_kraken()
            source = "kraken:GET /0/public/Ticker (public, all pairs, read-only guard)"
    items = sorted(rows, key=lambda x: -x["volume_usd"])[:need]
    if len(items) < need:
        raise RuntimeError(f"only {len(items)} USD pairs with volume; need {need}")
    u = {"items": items, "source": source or "injected", "fetched_at": now}
    if source and source != "injected":
        _CACHE["u"] = u
    return u


def grover_search(pool: dict[str, list[Any]], universe: dict[str, Any], rounds: int = 1,
                  seed: str = "aureon-realdata") -> dict[str, Any]:
    from aureon.swarm.wave_computer import GroverOracle, build_grover_company

    items = universe["items"][:64]
    marked = max(range(64), key=lambda i: abs(items[i]["move"]))
    co = build_grover_company(6, pool, seed=f"{seed}|grover|{universe['fetched_at']:.0f}")
    co.calibrate()
    res = [co.query(GroverOracle(6, marked)) for _ in range(rounds)]
    answers = [r["answer"] for r in res]
    ok = sum(r["correct"] for r in res)
    return {"task": "grover", "N": 6, "question": "largest |move since open| among top-64 USD pairs by volume",
            "truth_index": marked, "truth_symbol": items[marked]["symbol"],
            "truth_move_pct": round(100 * items[marked]["move"], 3), "rounds": rounds, "correct": ok,
            "accuracy": ok / rounds, "refused": sum(a is None for a in answers),
            "answers": [None if a is None else items[a]["symbol"] for a in answers],
            "nodes": co.n_nodes}


def bv_readout(pool: dict[str, list[Any]], universe: dict[str, Any], rounds: int = 1,
               seed: str = "aureon-realdata") -> dict[str, Any]:
    from aureon.swarm.wave_computer import BVOracle, build_bv_company

    items = universe["items"][:8]
    secret = sum(int(it["move"] > 0) << k for k, it in enumerate(items))
    co = build_bv_company(8, pool, seed=f"{seed}|bv|{universe['fetched_at']:.0f}")
    co.calibrate()
    res = [co.query(BVOracle(8, secret)) for _ in range(rounds)]
    ok = sum(r["correct"] for r in res)
    pat = lambda v: None if v is None else {it["symbol"]: ("up" if (v >> k) & 1 else "down")  # noqa: E731
                                            for k, it in enumerate(items)}
    return {"task": "bv", "N": 8, "question": "up/down since open for the top-8 USD pairs by volume",
            "truth_pattern": pat(secret), "truth_bits": format(secret, "08b"), "rounds": rounds, "correct": ok,
            "accuracy": ok / rounds, "refused": sum(r["answer"] is None for r in res),
            "first_answer": pat(res[0]["answer"]) if res else None,
            "answers_bits": [None if r["answer"] is None else format(r["answer"], "08b") for r in res],
            "nodes": co.n_nodes}


def realdata_check(pool: dict[str, list[Any]] | None = None, rounds: int = 20, *,
                   universe: dict[str, Any] | None = None, bus: Any = None) -> dict[str, Any]:
    """One live snapshot → Grover N=6 and BV N=8 through the swarm; every answer checked."""
    if pool is None:
        from aureon.swarm.wave_bootstrap import load_device_pool, pool_substrate

        pool, comp = load_device_pool()
        substrate = pool_substrate(comp)
    else:
        subs = {getattr(b, "substrate", "simulated") for v in pool.values() for b in v}
        substrate = "physical" if subs == {"physical"} else ("hybrid" if "physical" in subs else "simulated")
    try:
        u = universe or fetch_universe(64)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"no market data: {type(exc).__name__}: {exc}"[:200]}
    g = grover_search(pool, u, rounds)
    b = bv_readout(pool, u, rounds)
    out = {"ok": True, "grover": g, "bv": b, "source": u["source"], "fetched_at": u["fetched_at"],
           "substrate": substrate, "verified_classically": True,
           "boundary": "oracle built from data already read; checks the swarm on real inputs, no speedup claim"}
    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        (bus or get_thought_bus()).publish(Thought(source="aureon.swarm.wave_realdata", topic="wave.realdata.result",
                                                   payload={"grover_accuracy": g["accuracy"],
                                                            "grover_truth": g["truth_symbol"],
                                                            "bv_accuracy": b["accuracy"],
                                                            "bv_truth": b["truth_bits"], "source": u["source"],
                                                            "substrate": substrate}))
    except Exception:  # noqa: BLE001
        pass
    return out
