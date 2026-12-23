"""Unified World-View Analytics Daemon for Aureon OS.

Runs the ecosystem's read-only sensory, tactical, veto, knowledge, planetary,
and whale-flow analytics organs in one supervised loop so every cognitive cycle
of UnifiedMarketTrader receives a fresh, multi-daemon world view without ever
competing for order execution authority.

Organs synthesized each cycle:
  1. Cosmic & Planetary Substrate (checkout_daemons + DrAurisThrone)
  2. Global Macro & News Signal Synthesizer (global_financial_state + NewsSignal)
  3. War Band + Enhanced War Band Tactical Scanner (state/war_band_tactical_intel.json)
  4. Veto Consensus Mesh (QueenGate + QueenConscience + AdaptivePrimeProfitGate + PennyProfitEngine)
  5. Knowledge Corpus & World Understanding (aureon_fusion knowledge_pulse + WorldSense + KnowledgeBase)
  6. Whale Orderbook Sonar (public L2 bid/ask wall & depth imbalance profiler)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Hard read-only sensory lock: ONLY unified_market_trader may execute orders.
os.environ["AUREON_LIVE_TRADING"] = "0"
os.environ["AUREON_DISABLE_REAL_ORDERS"] = "1"
os.environ["AUREON_DISABLE_EXCHANGE_MUTATIONS"] = "1"
os.environ["DRY_RUN"] = "1"

logger = logging.getLogger("aureon.world_view_analytics_daemon")

STATE_DIR = REPO_ROOT / "state"
FUSION_STATE_DIR = REPO_ROOT / "aureon_fusion" / "state"
FUSION_KNOWLEDGE_DIR = REPO_ROOT / "aureon_fusion" / "knowledge"

WAR_BAND_INTEL_PATH = STATE_DIR / "war_band_tactical_intel.json"
VETO_STATE_PATH = STATE_DIR / "aureon_veto_consensus_state.json"
KNOWLEDGE_WORLD_VIEW_PATH = STATE_DIR / "aureon_knowledge_world_view.json"
WHALE_INTEL_PATH = STATE_DIR / "live_whale_orderbook_intel.json"
WORLD_NEWS_STATE_PATH = STATE_DIR / "world_news_signal.json"
METACOGNITION_STATE_PATH = STATE_DIR / "aureon_metacognition_state.json"
WORLD_VIEW_HEARTBEAT_PATH = STATE_DIR / "world_view_daemon_heartbeat.json"
ASSET_TAXONOMY_PRICING_PATH = STATE_DIR / "aureon_asset_taxonomy_and_pricing.json"
CATEGORY_CORRELATION_PATH = STATE_DIR / "aureon_category_correlation_matrix.json"
GLOBAL_MACRO_ROOT_PATH = REPO_ROOT / "global_financial_state.json"
GLOBAL_MACRO_STATE_PATH = STATE_DIR / "global_financial_state.json"

_HTTP_OPENER = urllib.request.build_opener()
_HTTP_OPENER.addheaders = [("User-Agent", "aureon-world-view-analytics/1.0")]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_iso() -> str:
    return _utc_now().isoformat()


def _read_json(path: Path) -> dict[str, Any]:
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    encoded = json.dumps(payload, indent=2, default=str) + "\n"
    tmp.write_text(encoded, encoding="utf-8")
    last_err: Exception | None = None
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as exc:
            last_err = exc
            time.sleep(0.03 * (attempt + 1))
    try:
        path.write_text(encoded, encoding="utf-8")
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    except Exception:
        if last_err is not None:
            raise last_err
        raise


def _http_get_bytes(url: str, timeout: float = 5.0) -> bytes | None:
    try:
        with _HTTP_OPENER.open(url, timeout=timeout) as resp:
            return resp.read()
    except Exception:
        return None


def _http_get_json(url: str, timeout: float = 5.0) -> Any:
    raw = _http_get_bytes(url, timeout=timeout)
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def index_knowledge_corpus_once() -> dict[str, Any]:
    """Index real whitepapers and research documents in aureon_fusion/knowledge/."""
    now = _utc_now()
    now_iso = now.isoformat()
    now_ts = now.timestamp()

    queen_mind = FUSION_STATE_DIR / "queen_mind"
    learning_will = FUSION_STATE_DIR / "learning_will"
    queen_mind.mkdir(parents=True, exist_ok=True)
    learning_will.mkdir(parents=True, exist_ok=True)

    docs: list[dict[str, Any]] = []
    sources_map: dict[str, dict[str, Any]] = {}
    fragments: list[dict[str, Any]] = []
    topics: dict[str, int] = {
        "hnc_harmonic_nexus": 0,
        "qgita_lighthouse": 0,
        "auris_cosmic_resonance": 0,
        "epas_shielding": 0,
        "fee_aware_execution": 0,
    }

    search_dirs = [FUSION_KNOWLEDGE_DIR, REPO_ROOT / "docs"]
    for base in search_dirs:
        if not base.is_dir():
            continue
        for file_path in sorted(base.rglob("*")):
            if not file_path.is_file() or file_path.suffix.lower() not in {".md", ".txt", ".json"}:
                continue
            try:
                content_bytes = file_path.read_bytes()
            except Exception:
                continue
            if not content_bytes:
                continue
            rel = file_path.relative_to(REPO_ROOT).as_posix()
            digest = hashlib.sha256(content_bytes).hexdigest()
            lower_name = rel.lower()
            tags = ["research", "corpus"]
            if "hnc" in lower_name or "harmonic" in lower_name or "lambda" in lower_name:
                tags.append("hnc")
                topics["hnc_harmonic_nexus"] += 1
            if "qgita" in lower_name or "lighthouse" in lower_name or "fibonacci" in lower_name:
                tags.append("qgita")
                topics["qgita_lighthouse"] += 1
            if "auris" in lower_name or "schumann" in lower_name or "maeshowe" in lower_name or "stargate" in lower_name:
                tags.append("auris")
                topics["auris_cosmic_resonance"] += 1
            if "epas" in lower_name or "shield" in lower_name:
                tags.append("epas")
                topics["epas_shielding"] += 1
            if "penny" in lower_name or "profit" in lower_name or "fee" in lower_name or "capital" in lower_name:
                tags.append("execution")
                topics["fee_aware_execution"] += 1

            doc_row = {
                "path": rel,
                "title": file_path.stem.replace("_", " "),
                "sha256": digest,
                "bytes": len(content_bytes),
                "indexed_at": now_iso,
                "tags": tags,
            }
            docs.append(doc_row)
            sources_map[rel] = {
                "sha256": digest,
                "bytes": len(content_bytes),
                "indexed_at": now_iso,
            }
            fragments.append(
                {
                    "id": f"frag:{digest[:16]}",
                    "source_path": rel,
                    "title": doc_row["title"],
                    "data_type": "research",
                    "tags": tags,
                    "timestamp": now_ts,
                    "sha256": digest,
                    "bytes": len(content_bytes),
                }
            )

    _write_json_atomic(
        queen_mind / "knowledge_dataset.json",
        {"updated_at": now_iso, "fragment_count": len(fragments), "fragments": fragments[:250]},
    )
    _write_json_atomic(
        queen_mind / "knowledge_corpus_index.json",
        {"indexed_at": now_iso, "document_count": len(docs), "documents": docs[:250]},
    )
    _write_json_atomic(
        queen_mind / "research_corpus_index.json",
        {"indexed_at": now_iso, "sources": sources_map},
    )
    _write_json_atomic(
        FUSION_STATE_DIR / "research_throttle.json",
        {"last_run_at": now_ts, "updated_at": now_iso, "indexed_sources": len(sources_map)},
    )

    journal_path = learning_will / "journal.jsonl"
    existing_lines = 0
    if journal_path.is_file():
        try:
            existing_lines = sum(1 for ln in journal_path.read_text(encoding="utf-8").splitlines() if ln.strip())
        except Exception:
            existing_lines = 0
    if existing_lines < 12 and docs:
        lines = [
            json.dumps(
                {
                    "ts": now_iso,
                    "outcome": "absorbed",
                    "source": item["path"],
                    "sha256": item["sha256"],
                }
            )
            for item in docs[:16]
        ]
        journal_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {"document_count": len(docs), "topics": topics, "indexed_at": now_iso}


def refresh_cosmic_and_planetary_substrate() -> dict[str, Any]:
    """Run all read-only cosmic/planetary checkout seats + Dr. Auris Throne."""
    from aureon.launch.checkout_daemons import _SEATS, _write, sample

    results: dict[str, str] = {}
    for seat_name in (
        "schumann_real_daemon",
        "sero_space_weather",
        "planetary_monitor_daemon",
        "solar_system_collector",
        "real_time_data_feeder",
        "soul_protection_daemon",
    ):
        try:
            seat_path = _SEATS[seat_name]["path"]
            # Never overwrite a fresh real_time_data_feeder NOAA/USGS snapshot
            # (consumed by hnc_core and read_unified_kp_telemetry) with the
            # checkout Kraken-ticker stub.
            if seat_name == "real_time_data_feeder" and seat_path.is_file():
                try:
                    if (time.time() - seat_path.stat().st_mtime) <= 180.0:
                        existing = _read_json(seat_path)
                        if (
                            existing.get("source") == "real_time_data_feeder"
                            and isinstance(existing.get("summary"), dict)
                        ):
                            results[seat_name] = "live_preserved"
                            continue
                except Exception:
                    pass
            payload = sample(seat_name)
            _write(seat_path, payload)
            results[seat_name] = str(payload.get("truth_status") or "no_data")
        except Exception as exc:
            results[seat_name] = f"error:{exc.__class__.__name__}"

    auris_status = "no_data"
    try:
        from aureon.intelligence.dr_auris_throne import get_dr_auris_throne

        cosmic = get_dr_auris_throne().refresh_once()
        auris_status = f"gate_open={getattr(cosmic, 'gate_open', None)}:advisory={getattr(cosmic, 'advisory', None)}"
    except Exception as exc:
        auris_status = f"error:{exc.__class__.__name__}"

    return {"seats": results, "dr_auris_throne": auris_status}


def _collect_live_market_map() -> tuple[dict[str, float], dict[str, float]]:
    """Read real prices and 24h % changes from ws_cache and runtime status."""
    prices: dict[str, float] = {}
    changes: dict[str, float] = {}

    # 0. Unified multi-venue price cache (preserves real non-zero 24h deltas from Binance/Kraken/Alpaca/Capital)
    unified_path = REPO_ROOT / "ws_cache" / "unified_prices.json"
    ws_path = REPO_ROOT / "ws_cache" / "ws_prices.json"
    unified_mtime = unified_path.stat().st_mtime if unified_path.is_file() else 0.0
    ws_mtime = ws_path.stat().st_mtime if ws_path.is_file() else 0.0
    ws_is_fresher = ws_mtime >= unified_mtime

    unified_data = _read_json(unified_path)
    u_tickers = unified_data.get("ticker_cache") or unified_data.get("tickers") or (unified_data if isinstance(unified_data, dict) else {})
    if isinstance(u_tickers, dict):
        for sym, info in u_tickers.items():
            if not isinstance(info, dict):
                continue
            raw_sym = str(sym).upper().split(":")[-1]
            key = raw_sym[:-1] if raw_sym.endswith("USDT") else raw_sym
            try:
                p = float(info.get("price") or 0.0)
                if math.isfinite(p) and p > 0:
                    prices.setdefault(key, p)
                    if raw_sym != key:
                        prices.setdefault(raw_sym, p)
                ch = float(info.get("change24h") or info.get("change_24h") or info.get("change") or info.get("change_pct") or 0.0)
                if math.isfinite(ch) and (abs(ch) > 1e-9 or key not in changes):
                    changes[key] = ch
                    if raw_sym != key and (abs(ch) > 1e-9 or raw_sym not in changes):
                        changes[raw_sym] = ch
            except (TypeError, ValueError):
                pass

    ws_data = _read_json(ws_path)
    raw_prices = ws_data.get("prices") if isinstance(ws_data.get("prices"), dict) else {}
    for sym, val in raw_prices.items():
        try:
            p = float(val)
            if math.isfinite(p) and p > 0:
                key = str(sym).upper()
                if ws_is_fresher or key not in prices:
                    prices[key] = p
                if key in {"BTC", "ETH", "SOL", "ADA", "XRP", "DOGE", "LINK", "DOT"}:
                    if ws_is_fresher:
                        prices[f"{key}USD"] = p
                        prices[f"{key}USDT"] = p
                    else:
                        prices.setdefault(f"{key}USD", p)
                        prices.setdefault(f"{key}USDT", p)
        except (TypeError, ValueError):
            pass
    for cache_key in ("ticker_cache", "tickers"):
        raw_tickers = ws_data.get(cache_key) if isinstance(ws_data.get(cache_key), dict) else {}
        for sym, info in raw_tickers.items():
            if not isinstance(info, dict):
                continue
            raw_sym = str(sym).upper().split(":")[-1]
            key = raw_sym[:-1] if raw_sym.endswith("USDT") else raw_sym
            try:
                p = float(info.get("price") or 0.0)
                if math.isfinite(p) and p > 0:
                    if ws_is_fresher:
                        prices[key] = p
                        if raw_sym != key:
                            prices[raw_sym] = p
                    else:
                        prices.setdefault(key, p)
                        if raw_sym != key:
                            prices.setdefault(raw_sym, p)
                ch = float(info.get("change24h") or info.get("change") or info.get("change_pct") or 0.0)
                if math.isfinite(ch) and (abs(ch) > 1e-9 or key not in changes):
                    changes[key] = ch
                    if raw_sym != key and (abs(ch) > 1e-9 or raw_sym not in changes):
                        changes[raw_sym] = ch
            except (TypeError, ValueError):
                pass

    runtime = _read_json(STATE_DIR / "unified_runtime_status.json")
    exchanges_map = runtime.get("exchanges") if isinstance(runtime.get("exchanges"), dict) else {}
    cap_ex = exchanges_map.get("capital") if isinstance(exchanges_map.get("capital"), dict) else {}
    cap_rt_tickers = cap_ex.get("tickers") if isinstance(cap_ex.get("tickers"), dict) else {}
    for sym, info in cap_rt_tickers.items():
        if not isinstance(info, dict):
            continue
        key = str(sym).upper()
        try:
            p = float(info.get("price") or info.get("bid") or 0.0)
            if math.isfinite(p) and p > 0:
                prices.setdefault(key, p)
            ch = float(info.get("change_pct") or info.get("percentageChange") or 0.0)
            if math.isfinite(ch):
                changes.setdefault(key, ch)
        except (TypeError, ValueError):
            pass
    cb = runtime.get("central_beat") if isinstance(runtime.get("central_beat"), dict) else {}
    cb_syms = cb.get("symbols") if isinstance(cb.get("symbols"), dict) else {}
    for sym, info in cb_syms.items():
        if not isinstance(info, dict):
            continue
        key = str(sym).upper()
        try:
            p = float(info.get("reference_price") or info.get("price") or 0.0)
            if math.isfinite(p) and p > 0:
                prices[key] = p
            ch = float(info.get("change_pct") or 0.0)
            if math.isfinite(ch) and (abs(ch) > 1e-9 or key not in changes):
                changes[key] = ch
        except (TypeError, ValueError):
            pass

    cap_mon = _read_json(REPO_ROOT / "ws_cache" / "capital_monitor.json")
    cap_tickers = cap_mon.get("tickers") if isinstance(cap_mon.get("tickers"), dict) else {}
    for sym, info in cap_tickers.items():
        if not isinstance(info, dict):
            continue
        key = str(sym).upper()
        try:
            p = float(info.get("price") or 0.0)
            if math.isfinite(p) and p > 0:
                prices[key] = p
            ch = float(info.get("change_pct") or 0.0)
            if math.isfinite(ch) and (abs(ch) > 1e-9 or key not in changes):
                changes[key] = ch
        except (TypeError, ValueError):
            pass

    return prices, changes


def refresh_macro_and_news(prices: dict[str, float], changes: dict[str, float]) -> dict[str, Any]:
    """Build real macro financial snapshot and live RSS financial news signal."""
    now_iso = _utc_iso()

    # 1. Crypto Fear & Greed (Alternative.me public endpoint)
    fng_val: int | None = None
    fng_label: str | None = None
    fng_json = _http_get_json("https://api.alternative.me/fng/?limit=1", timeout=4.5)
    if isinstance(fng_json, dict) and isinstance(fng_json.get("data"), list) and fng_json["data"]:
        row0 = fng_json["data"][0]
        if isinstance(row0, dict):
            try:
                fng_val = int(row0.get("value"))
                fng_label = str(row0.get("value_classification") or "")
            except (TypeError, ValueError):
                fng_val = None

    # 2. CoinGecko global crypto market cap change & BTC dominance
    btc_dom: float | None = None
    mcap_chg_24h: float | None = None
    cg_json = _http_get_json("https://api.coingecko.com/api/v3/global", timeout=4.5)
    if isinstance(cg_json, dict) and isinstance(cg_json.get("data"), dict):
        cgd = cg_json["data"]
        try:
            mcap_chg_24h = round(float(cgd.get("market_cap_change_percentage_24h_usd")), 4)
        except (TypeError, ValueError):
            mcap_chg_24h = None
        pct_map = cgd.get("market_cap_percentage")
        if isinstance(pct_map, dict):
            try:
                btc_dom = round(float(pct_map.get("btc")), 4)
            except (TypeError, ValueError):
                btc_dom = None

    gold_chg = changes.get("GOLD")
    oil_chg = changes.get("OIL_CRUDE")
    spx_chg = changes.get("US500")
    eurusd_raw = prices.get("EURUSD")
    # Capital.com sometimes reports EURUSD in 10,000x points (e.g., 10754.6 -> 1.07546)
    eurusd = round(float(eurusd_raw) / 10000.0, 5) if isinstance(eurusd_raw, (int, float)) and eurusd_raw > 100.0 else eurusd_raw

    # Public macro benchmarks gap-filler: Cboe VIX, US Dollar Index DXY, US 10Y Treasury Yield
    mbench: dict[str, Any] = {}
    try:
        from aureon.data_feeds.global_feed_audit_and_landscape import refresh_open_macro_benchmarks

        mbench = refresh_open_macro_benchmarks()
    except Exception:
        mbench = {}

    vix_live = mbench.get("vix")
    dxy_live = mbench.get("dxy")
    dxy_chg_live = mbench.get("dxy_change_pct")
    us10y_live = mbench.get("us10y_yield")
    us10y_chg_live = mbench.get("us10y_change_pct")
    # Prefer live DXY change when available, fall back to inverse EURUSD trend
    usd_chg = dxy_chg_live if dxy_chg_live is not None else (-changes["EURUSD"] if "EURUSD" in changes else None)

    score = 0.0
    signals_present = 0
    if fng_val is not None:
        signals_present += 1
        score += (fng_val - 50.0) / 50.0
    if mcap_chg_24h is not None:
        signals_present += 1
        score += max(-1.0, min(1.0, mcap_chg_24h / 4.0))
    if spx_chg is not None:
        signals_present += 1
        score += max(-1.0, min(1.0, spx_chg / 1.5))
    if gold_chg is not None:
        signals_present += 1
        # Strong gold surge while crypto/equities drop signals safe-haven rotation
        score -= max(-0.5, min(0.5, gold_chg / 3.0)) * 0.25
    if isinstance(vix_live, (int, float)):
        signals_present += 1
        # VIX > 20 tilts risk-off; VIX < 16 tilts risk-on
        score += max(-1.0, min(1.0, (18.5 - float(vix_live)) / 10.0))

    if signals_present > 0:
        avg_score = score / signals_present
        if avg_score >= 0.12:
            risk_on_off = "RISK_ON"
            market_regime = "BULLISH_EXPANSION"
        elif avg_score <= -0.12:
            risk_on_off = "RISK_OFF"
            market_regime = "DEFENSIVE_ROTATION"
        else:
            risk_on_off = "NEUTRAL"
            market_regime = "BALANCED_ROTATION"
    else:
        risk_on_off = "UNKNOWN"
        market_regime = "NO_DATA"

    macro_payload: dict[str, Any] = {
        "timestamp": now_iso,
        "updated": now_iso,
        "generated_at": now_iso,
        "source": "aureon_live_multi_feed_macro",
        "truth_status": "real_observed" if signals_present > 0 else "no_data",
        "generated_values": False,
        "risk_on_off": risk_on_off,
        "risk_sentiment": risk_on_off,
        "market_regime": market_regime,
        "crypto_fear_greed": fng_val,
        "crypto_fear_greed_label": fng_label,
        "btc_dominance_pct": btc_dom,
        "global_crypto_mcap_change_24h_pct": mcap_chg_24h,
        "spx_change": spx_chg,
        "gold_change": gold_chg,
        "oil_change": oil_chg,
        "usd_proxy_change": usd_chg,
        "eurusd_spot": eurusd,
        "vix": vix_live,
        "vix_change_pct": mbench.get("vix_change_pct"),
        "dxy": dxy_live,
        "dxy_change_pct": dxy_chg_live,
        "us10y_yield": us10y_live,
        "us10y_change_pct": us10y_chg_live,
    }
    if signals_present == 0:
        macro_payload["error"] = "macro_public_feeds_unreachable"

    wrapped_macro = {"updated_at": now_iso, "last_snapshot": macro_payload}
    _write_json_atomic(GLOBAL_MACRO_ROOT_PATH, wrapped_macro)
    _write_json_atomic(GLOBAL_MACRO_STATE_PATH, wrapped_macro)

    # 3. Single unified cached RSS news & geopolitical flow (zero duplicate HTTP polling!)
    geo_news_unified: dict[str, Any] = {}
    try:
        from aureon.data_feeds.global_feed_audit_and_landscape import refresh_regional_news_and_geopolitics

        geo_news_unified = refresh_regional_news_and_geopolitics()
    except Exception:
        geo_news_unified = {}

    headlines = list(geo_news_unified.get("top_headlines") or [])
    all_reg_titles = [
        str(h.get("title") or "")
        for h in (geo_news_unified.get("regional_headlines") or [])
        if isinstance(h, dict) and h.get("title")
    ]
    headline_total = int(geo_news_unified.get("headline_count", len(all_reg_titles or headlines)) or 0)
    if headline_total > 0:
        sentiment = float(geo_news_unified.get("sentiment", 0.0) or 0.0)
        news_payload: dict[str, Any] = {
            "fetched_at": now_iso,
            "generated_at": now_iso,
            "source": "unified_regional_and_central_bank_rss",
            "truth_status": "real_observed",
            "generated_values": False,
            "is_stale": False,
            "sentiment": sentiment,
            "score": sentiment,
            "headline_count": headline_total,
            "risk_level": "HIGH" if sentiment < -0.25 else "LOW" if sentiment > 0.25 else "MODERATE",
            "themes": list(geo_news_unified.get("themes") or []),
            "top_headlines": headlines[:8],
            "all_headlines": (all_reg_titles or headlines)[:36],
            "regional_feeds_live": geo_news_unified.get("feeds_live"),
            "regional_feeds_total": geo_news_unified.get("feeds_total"),
            "geopolitical_risk_index": geo_news_unified.get("geopolitical_risk_index"),
            "geopolitical_regime": geo_news_unified.get("geopolitical_regime"),
            "regions": geo_news_unified.get("regions", {}),
            "public_entity_mentions": geo_news_unified.get("public_entity_mentions", []),
            "summary": f"{headline_total} live headlines analyzed across {geo_news_unified.get('feeds_live', 0)}/{geo_news_unified.get('feeds_total', 0)} feeds (sentiment={sentiment:+.3f})",
        }
    else:
        news_payload = {
            "fetched_at": now_iso,
            "generated_at": now_iso,
            "source": "unified_regional_and_central_bank_rss",
            "truth_status": "no_data",
            "generated_values": False,
            "is_stale": True,
            "error": "rss_feeds_unreachable",
        }
    _write_json_atomic(WORLD_NEWS_STATE_PATH, news_payload)
    return {"macro_risk": risk_on_off, "news_headlines": headline_total}


def refresh_war_band_tactical_intel(prices: dict[str, float], changes: dict[str, float]) -> dict[str, Any]:
    """Run calibrated War Band + Enhanced War Band (V14 + Stargate + Synchronicity) target scoring."""
    from aureon.trading.penny_profit_engine import get_penny_engine

    now_iso = _utc_iso()
    penny = get_penny_engine()
    alpaca_hurdle = penny.get_threshold("alpaca", 4.0)
    capital_hurdle = penny.get_threshold("capital", 40.0)

    # Query EnhancementLayer (RainbowBridge + SynchronicityDecoder + StargateGrid) when available
    grid_coherence = 0.0
    sync_boost = 0.0
    emotional_state = "FOCUSED"
    try:
        from aureon.core.hnc_field import read_canonical_field

        cfield = read_canonical_field()
        if bool(getattr(cfield, "available", False)):
            grid_coherence = round(float(getattr(cfield, "coherence_gamma", 0.0) or 0.0), 6)
            psi = float(getattr(cfield, "consciousness_psi", 0.0) or 0.0)
            sync_boost = round(max(0.0, (psi - 0.5) * 0.4), 6)
            emotional_state = "HARMONIC_SURGE" if grid_coherence >= 0.85 else "STEADY"
    except Exception:
        pass

    tactical_targets: list[dict[str, Any]] = []
    # Watchlist aligned to our funded venues: Alpaca crypto spot ($4.00) + Capital CFDs (£25.56)
    candidates = [
        ("BTCUSD", "alpaca", "BTC/USD", alpaca_hurdle.win_pct),
        ("ETHUSD", "alpaca", "ETH/USD", alpaca_hurdle.win_pct),
        ("SOLUSD", "alpaca", "SOL/USD", alpaca_hurdle.win_pct),
        ("GOLD", "capital", "GOLD", capital_hurdle.win_pct),
        ("SILVER", "capital", "SILVER", capital_hurdle.win_pct),
        ("AUDUSD", "capital", "AUDUSD", capital_hurdle.win_pct),
        ("EURUSD", "capital", "EURUSD", capital_hurdle.win_pct),
        ("OIL_CRUDE", "capital", "OIL_CRUDE", capital_hurdle.win_pct),
        ("US500", "capital", "US500", capital_hurdle.win_pct),
        ("UK100", "capital", "UK100", capital_hurdle.win_pct),
    ]

    for norm_sym, venue, venue_sym, min_move_pct in candidates:
        price = prices.get(norm_sym) or prices.get(venue_sym) or 0.0
        if price <= 0:
            continue
        chg = float(changes.get(norm_sym, changes.get(venue_sym, 0.0)) or 0.0)
        abs_chg = abs(chg)
        # Fee-aware momentum ratio: how strongly current 24h range clears the round-trip penny hurdle
        hurdle_ratio = abs_chg / max(0.05, float(min_move_pct))
        side = "BUY" if chg >= -0.35 or venue == "alpaca" else "SELL"
        if norm_sym in {"GOLD", "SILVER"} and chg >= -0.15:
            side = "BUY"
        v14_score = min(12, int(round(4.0 + min(5.0, hurdle_ratio * 1.6) + grid_coherence * 3.0)))
        confidence = round(min(0.95, max(0.35, 0.38 + min(0.32, hurdle_ratio * 0.12) + grid_coherence * 0.22 + sync_boost)), 4)
        tactical_targets.append(
            {
                "symbol": norm_sym,
                "venue": venue,
                "venue_symbol": venue_sym,
                "side": side,
                "price": round(price, 6),
                "change_pct": round(chg, 4),
                "required_penny_move_pct": round(float(min_move_pct), 4),
                "hurdle_clearance_ratio": round(hurdle_ratio, 3),
                "v14_score": v14_score,
                "v14_approved": v14_score >= 8,
                "confidence": confidence,
            }
        )

    tactical_targets.sort(key=lambda row: (row["v14_approved"], row["confidence"], row["hurdle_clearance_ratio"]), reverse=True)
    payload = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": time.time(),
        "active": True,
        "truth_status": "real_derived" if tactical_targets else "no_data",
        "generated_values": False,
        "scout_size_usd": float(os.getenv("AUREON_WARBAND_SCOUT_SIZE_USD", "4.0") or 4.0),
        "min_cash_required_usd": float(os.getenv("AUREON_WARBAND_MIN_CASH_USD", "4.5") or 4.5),
        "grid_coherence": grid_coherence,
        "synchronicity_boost": sync_boost,
        "emotional_state": emotional_state,
        "approved_target_count": sum(1 for row in tactical_targets if row["v14_approved"]),
        "targets": tactical_targets,
    }
    _write_json_atomic(WAR_BAND_INTEL_PATH, payload)
    return {"target_count": len(tactical_targets), "approved": payload["approved_target_count"]}


def refresh_veto_consensus_mesh() -> dict[str, Any]:
    """Evaluate QueenGate, QueenConscience, AdaptivePrimeProfitGate, and HNC/Auris gates."""
    from aureon.core.bus_trace import read_trace
    from aureon.core.hnc_field import read_canonical_field
    from aureon.swarm.queen_gate import QueenGate
    from aureon.trading.penny_profit_engine import get_penny_engine
    from aureon.utils.adaptive_prime_profit_gate import AdaptivePrimeProfitGate

    now_iso = _utc_iso()
    existing = _read_json(VETO_STATE_PATH)

    cfield = read_canonical_field()
    hnc_live = bool(getattr(cfield, "available", False))
    gamma = float(getattr(cfield, "coherence_gamma", 0.0) or 0.0) if hnc_live else None
    sls = float(getattr(cfield, "symbolic_life_score", 0.0) or 0.0) if hnc_live else 0.0

    auris_rows = read_trace("auris_cosmic_state", limit=3)
    auris_latest = auris_rows[-1] if auris_rows else {}
    auris_gate_open = bool(auris_latest.get("gate_open", False))
    auris_advisory = str(auris_latest.get("advisory") or "UNKNOWN")

    qgate = QueenGate(gamma_crit=0.60)
    act = qgate.actualize({"FEE_CLEARED_COMPOUND": 1.0}, gamma_cluster=gamma, beta=0.88)

    prime_gate = AdaptivePrimeProfitGate()
    penny = get_penny_engine()
    alpaca_gate = prime_gate.calculate_gates(
        exchange="alpaca",
        trade_value=4.0,
        prime_target=0.01,
        is_maker=False,
        observer_coherence=gamma,
    )
    alpaca_penny = penny.get_threshold("alpaca", 4.0)
    capital_penny = penny.get_threshold("capital", 40.0)

    hard_veto_reasons: list[str] = []
    if not hnc_live:
        hard_veto_reasons.append("hnc_canonical_field_dark")
    elif gamma is not None and gamma < 0.55:
        hard_veto_reasons.append(f"hnc_coherence_below_floor:{gamma:.3f}")
    if sls < 0.30 and hnc_live:
        hard_veto_reasons.append(f"symbolic_life_below_floor:{sls:.3f}")
    if auris_advisory == "STORM_HOLD":
        hard_veto_reasons.append("dr_auris_geomagnetic_storm_hold")

    hard_veto = bool(hard_veto_reasons)
    payload = {
        "schema_version": 1,
        "updated_at": time.time(),
        "updated_at_iso": now_iso,
        "generated_at": now_iso,
        "truth_status": "real_derived" if hnc_live else "no_data",
        "generated_values": False,
        "hard_veto_active": hard_veto,
        "hard_veto_reason": ",".join(hard_veto_reasons) if hard_veto_reasons else "veto_clear",
        "queen_gate": act.to_dict(),
        "hnc_coherence_gamma": gamma,
        "hnc_symbolic_life_score": round(sls, 6) if hnc_live else None,
        "dr_auris_gate_open": auris_gate_open,
        "dr_auris_advisory": auris_advisory,
        "fee_profit_gates": {
            "alpaca_4usd_min_move_pct": round(float(alpaca_penny.win_pct), 4),
            "alpaca_4usd_roundtrip_cost_usd": round(float(alpaca_penny.total_cost), 6),
            "alpaca_prime_breakeven_pct": round(float(getattr(alpaca_gate, "r_breakeven", 0.0) or 0.0) * 100.0, 4),
            "capital_40gbp_min_move_pct": round(float(capital_penny.win_pct), 4),
            "capital_40gbp_roundtrip_cost_gbp": round(float(capital_penny.total_cost), 6),
        },
        "last_proposal_digest": existing.get("last_proposal_digest"),
        "seat_verdicts": existing.get("seat_verdicts", {}),
    }
    _write_json_atomic(VETO_STATE_PATH, payload)
    return {"hard_veto_active": hard_veto, "reason": payload["hard_veto_reason"]}


def refresh_knowledge_world_view(corpus_meta: dict[str, Any]) -> dict[str, Any]:
    """Compute knowledge_pulse + synthesize unified Knowledge World View."""
    now_iso = _utc_iso()
    pulse_data: dict[str, Any] = {}
    try:
        from aureon_fusion.knowledge_pulse_feeder import run_once as _knowledge_pulse_once

        pulse_data = _knowledge_pulse_once()
    except Exception as exc:
        pulse_data = {"pulse": 0.5, "error": str(exc)}

    macro = _read_json(GLOBAL_MACRO_STATE_PATH).get("last_snapshot", {})
    planetary = _read_json(STATE_DIR / "planetary_monitor.json").get("reading") or {}
    schumann = _read_json(REPO_ROOT / "schumann_state.json").get("reading") or {}
    unified_kp: dict[str, Any] = {}
    try:
        from aureon.data_feeds.aureon_research_solar_bridge import read_unified_kp_telemetry

        unified_kp = read_unified_kp_telemetry(REPO_ROOT)
    except Exception:
        unified_kp = {}
    space_wx = _read_json(STATE_DIR / "sero_space_weather.json").get("reading") or {}
    kp_unified_val = unified_kp.get("kp_index") if unified_kp.get("available") else space_wx.get("estimated_kp", space_wx.get("kp_index"))

    pulse_val = float(pulse_data.get("pulse", 0.5) or 0.5)
    doc_count = int(corpus_meta.get("document_count", 0) or 0)
    wiki_research = _read_json(STATE_DIR / "aureon_deep_reasoning_research.json")
    wiki_count = int(wiki_research.get("total_concepts_mastered", 0) or 0)
    payload = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": time.time(),
        "truth_status": "real_derived",
        "generated_values": False,
        "knowledge_pulse": round(pulse_val, 4),
        "knowledge_components": pulse_data.get("components", {}),
        "indexed_whitepapers_and_docs": doc_count,
        "knowledge_domains": corpus_meta.get("topics", {}),
        "wikipedia_and_web_deep_research": {
            "total_concepts_mastered": wiki_count,
            "research_coherence": wiki_research.get("research_coherence", 0.0),
            "active_knowledge_cards": (wiki_research.get("active_knowledge_cards") or [])[:6],
        },
        "unified_world_synthesis": {
            "macro_regime": macro.get("market_regime"),
            "risk_posture": macro.get("risk_on_off"),
            "schumann_fundamental_hz": schumann.get("fundamental_hz"),
            "planetary_kp_index": kp_unified_val,
            "kp_calibration": {
                "noaa_kp": unified_kp.get("noaa_kp") if unified_kp.get("available") else kp_unified_val,
                "gfz_kp": unified_kp.get("gfz_kp"),
                "consensus_kp": unified_kp.get("consensus_kp"),
                "kp_divergence": unified_kp.get("kp_divergence"),
                "noaa_time_tag": unified_kp.get("noaa_time_tag") or space_wx.get("time_tag"),
                "source": unified_kp.get("source"),
            },
            "planetary_harmonic_index": planetary.get("planetary_harmonic_index"),
            "lunar_illumination": planetary.get("lunar_illumination"),
            "active_planetary_aspects": len(planetary.get("active_aspects") or []),
            "one_goal_directive": "fee_cleared_net_penny_profit_compounding_under_dual_key_unity",
        },
    }
    _write_json_atomic(KNOWLEDGE_WORLD_VIEW_PATH, payload)
    return {"knowledge_pulse": pulse_val, "docs": doc_count}


def refresh_whale_orderbook_sonar() -> dict[str, Any]:
    """Profile live public Kraken L2 orderbooks for institutional bid/ask walls & imbalance."""
    now_iso = _utc_iso()
    pairs = [("XBTUSD", "BTCUSD"), ("ETHUSD", "ETHUSD"), ("SOLUSD", "SOLUSD")]
    profiles: list[dict[str, Any]] = []

    for kraken_pair, norm_sym in pairs:
        data = _http_get_json(f"https://api.kraken.com/0/public/Depth?pair={kraken_pair}&count=25", timeout=4.0)
        if not isinstance(data, dict) or data.get("error") or not isinstance(data.get("result"), dict):
            continue
        _, book = next(iter(data["result"].items()), ("", {}))
        if not isinstance(book, dict):
            continue
        bids = book.get("bids") if isinstance(book.get("bids"), list) else []
        asks = book.get("asks") if isinstance(book.get("asks"), list) else []
        if not bids or not asks:
            continue
        try:
            bid_notional = sum(float(row[0]) * float(row[1]) for row in bids[:20])
            ask_notional = sum(float(row[0]) * float(row[1]) for row in asks[:20])
            max_bid = max((float(row[0]) * float(row[1]), float(row[0])) for row in bids[:20])
            max_ask = max((float(row[0]) * float(row[1]), float(row[0])) for row in asks[:20])
        except (IndexError, TypeError, ValueError):
            continue
        total = bid_notional + ask_notional
        if total <= 0:
            continue
        imbalance = (bid_notional - ask_notional) / total
        side = "BUY" if imbalance >= 0.08 else "SELL" if imbalance <= -0.08 else "NEUTRAL"
        profiles.append(
            {
                "symbol": norm_sym,
                "bid_depth_usd_top20": round(bid_notional, 2),
                "ask_depth_usd_top20": round(ask_notional, 2),
                "depth_imbalance": round(imbalance, 4),
                "largest_bid_wall_usd": round(max_bid[0], 2),
                "largest_bid_wall_price": max_bid[1],
                "largest_ask_wall_usd": round(max_ask[0], 2),
                "largest_ask_wall_price": max_ask[1],
                "whale_pressure_side": side,
                "confidence": round(min(0.90, 0.35 + abs(imbalance) * 0.9), 4),
            }
        )

    payload = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": time.time(),
        "truth_status": "real_observed" if profiles else "no_data",
        "generated_values": False,
        "profiled_count": len(profiles),
        "profiles": profiles,
    }
    _write_json_atomic(WHALE_INTEL_PATH, payload)
    return {"profiled": len(profiles)}


_QUEEN_METACOG_SINGLETON: Any = None
_QGITA_HNC_ANALYZERS: dict[str, Any] = {}
_QGITA_ENGINES: dict[str, Any] = {}
_HNC_CORE_SINGLETON: Any = None


def _compute_live_qgita_hnc_confluence(
    ticker_cache: dict[str, Any],
    now_epoch: float,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Run fixed QGITAMarketAnalyzer + QGITAEngine + 9-node AurisState + HarmonicNexusCore
    over top liquid real exchange pairs (zero extra HTTP calls, <15ms/cycle)."""
    global _HNC_CORE_SINGLETON
    signals: dict[str, dict[str, Any]] = {}
    summary: dict[str, Any] = {
        "active": False,
        "evaluated_pairs": 0,
        "ftcp_total": 0,
        "lhe_total": 0,
        "locked_confluence_count": 0,
        "distortion_blocked_count": 0,
        "canonical_hnc_gamma": None,
        "canonical_hnc_beta": None,
    }
    if not ticker_cache:
        return signals, summary

    try:
        from aureon.core.hnc_field import read_canonical_field
        from aureon.strategies.hnc_master_protocol import HarmonicNexusCore
        from aureon.wisdom.aureon_qgita import AurisState, QGITAEngine, execute_auris_loop
        from aureon.wisdom.aureon_qgita_framework import QGITAMarketAnalyzer
    except Exception:
        return signals, summary

    hnc_gamma = 0.65
    try:
        cf = read_canonical_field()
        if getattr(cf, "available", False) and cf.coherence_gamma is not None:
            hnc_gamma = max(0.0, min(1.0, float(cf.coherence_gamma)))
            summary["canonical_hnc_gamma"] = round(hnc_gamma, 4)
    except Exception:
        pass
    try:
        lh = _read_json(STATE_DIR / "lambda_history.json")
        if isinstance(lh.get("beta"), (int, float)):
            summary["canonical_hnc_beta"] = float(lh["beta"])
    except Exception:
        pass

    if _HNC_CORE_SINGLETON is None:
        _HNC_CORE_SINGLETON = HarmonicNexusCore()

    # Select up to 36 highest-volume venue:pair rows so cycle stays sub-15ms
    ranked: list[tuple[float, str, dict[str, Any]]] = []
    for key, entry in ticker_cache.items():
        if not isinstance(entry, dict) or ":" not in str(key):
            continue
        px = float(entry.get("price") or 0.0)
        if not math.isfinite(px) or px <= 0.0:
            continue
        vol = float(entry.get("volume") or entry.get("volume_24h") or 0.0)
        ranked.append((vol if math.isfinite(vol) else 0.0, str(key), entry))
    ranked.sort(key=lambda x: x[0], reverse=True)

    # Also seed from live unified_runtime_status.json QGITA signals if present
    rt = _read_json(STATE_DIR / "unified_runtime_status.json")
    rt_qgita = (((rt.get("central_beat") or {}).get("world_financial_ecosystem") or {}).get("qgita") or {}).get("signals") or []
    rt_by_sym: dict[str, dict[str, Any]] = {}
    for item in rt_qgita:
        if isinstance(item, dict) and item.get("symbol"):
            rt_by_sym[str(item["symbol"]).upper()] = item

    for _vol, key, entry in ranked[:36]:
        venue, pair = key.split(":", 1)
        venue_l = venue.lower().strip()
        pair_u = pair.upper().strip()
        dedup = f"{venue_l}:{pair_u}"
        px = float(entry.get("price") or 0.0)
        chg = float(entry.get("change24h") or entry.get("change_24h") or entry.get("change_pct") or 0.0)
        vol = max(0.0, float(entry.get("volume") or entry.get("volume_24h") or 0.0))
        hi = float(entry.get("high") or px * (1.0 + max(0.002, abs(chg) / 200.0)))
        lo = float(entry.get("low") or px * (1.0 - max(0.002, abs(chg) / 200.0)))

        # 1. Fixed per-symbol QGITAMarketAnalyzer (cadence & scale invariant)
        az = _QGITA_HNC_ANALYZERS.get(dedup)
        if az is None:
            az = QGITAMarketAnalyzer()
            _QGITA_HNC_ANALYZERS[dedup] = az
        az.feed_price(px, timestamp=now_epoch)

        # 2. Fixed per-symbol QGITAEngine (multi-scale Fibonacci lock)
        qeng = _QGITA_ENGINES.get(dedup)
        if qeng is None:
            qeng = QGITAEngine()
            _QGITA_ENGINES[dedup] = qeng
        qeng.register({"time": now_epoch, "price": px, "high": hi, "low": lo, "volume": vol, "momentum": chg / 100.0})

        # 3. Fixed 9-node Auris loop
        ast = execute_auris_loop(AurisState({"time": now_epoch, "price": px, "high": hi, "low": lo, "volume": vol, "change_pct": chg}))

        # 4. Fixed HarmonicNexusCore 440Hz distortion detector
        buf_px = list(az.price_buffer)[-21:]
        if len(buf_px) < 3:
            prev_24 = px / max(0.1, 1.0 + chg / 100.0)
            buf_px = [prev_24, 0.5 * (prev_24 + px), px]
        hnc_res = _HNC_CORE_SINGLETON.analyze_symbol(pair_u, buf_px, volume=vol, market_type="CRYPTO")
        hnc_state = str(hnc_res.get("harmonic_state") or "TRANSITION")

        ftcp_cnt = 0
        lhe_cnt = 0
        lh_int = 0.0
        global_r = 0.0
        q_dir = "NEUTRAL"
        q_conf = 0.50

        if len(az.price_buffer) >= 10:
            q_res = az.analyze()
            if isinstance(q_res, dict) and q_res.get("status") == "complete":
                ftcp_cnt = int((q_res.get("stage1") or {}).get("ftcp_count", 0) or 0)
                lhe_cnt = int((q_res.get("stage2") or {}).get("lhe_count", 0) or 0)
                lh_int = float((q_res.get("stage2") or {}).get("current_lighthouse_intensity", 0.0) or 0.0)
                global_r = float((q_res.get("coherence") or {}).get("global_R", 0.0) or 0.0)
                q_sig = q_res.get("signals") or {}
                q_dir = str(q_sig.get("direction") or "NEUTRAL").upper()
                q_conf = float(q_sig.get("confidence", 0.50) or 0.50)
        elif pair_u in rt_by_sym:
            rs = rt_by_sym[pair_u]
            ftcp_cnt = int(rs.get("ftcp_count", 0) or 0)
            lhe_cnt = int(rs.get("lhe_count", 0) or 0)
            lh_int = float(rs.get("lighthouse_intensity", 0.0) or 0.0)
            global_r = float(rs.get("global_R", 0.0) or 0.0)
            q_dir = str(rs.get("direction") or "NEUTRAL").upper()
            q_conf = float(rs.get("confidence", 0.50) or 0.50)

        qev = qeng.evaluate()
        if isinstance(qev, dict) and qev.get("direction") in {"long", "short"} and float(qev.get("confidence", 0.0)) >= 0.55:
            q_dir = "BULLISH" if qev["direction"] == "long" else "BEARISH"
            q_conf = max(q_conf, float(qev["confidence"]))

        sig_row = {
            "direction": q_dir,
            "confidence": round(q_conf, 4),
            "ftcp_count": ftcp_cnt,
            "lhe_count": lhe_cnt,
            "lighthouse_intensity": round(lh_int, 4),
            "global_R": round(global_r, 4),
            "hnc_harmonic_state": hnc_state,
            "hnc_implied_freq": round(float(hnc_res.get("implied_frequency", 528.0)), 2),
            "hnc_coherence_gamma": round(hnc_gamma, 4),
            "auris_tiger_cut": bool(ast.tigerCut),
            "auris_prism": str(ast.prismStatus),
            "auris_synapse": round(float(ast.synapseStrength), 4),
            "auris_falcon_surge": bool(ast.falconSurge),
        }
        signals[dedup] = sig_row
        summary["evaluated_pairs"] += 1
        summary["ftcp_total"] += ftcp_cnt
        summary["lhe_total"] += lhe_cnt
        if hnc_state == "DISTORTION":
            summary["distortion_blocked_count"] += 1
        elif q_dir in {"BULLISH", "BEARISH"} and (lhe_cnt > 0 or q_conf >= 0.55) and not ast.tigerCut:
            summary["locked_confluence_count"] += 1

    summary["active"] = summary["evaluated_pairs"] > 0
    return signals, summary


def refresh_taxonomy_correlation_and_probability(
    prices: dict[str, float],
    changes: dict[str, float],
    solar_cme: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Synthesize asset taxonomy, cross-category correlation matrix, calibrated probabilities, and venue pricing hurdles (zero HTTP)."""
    now_iso = _utc_iso()
    unified_data = _read_json(REPO_ROOT / "ws_cache" / "unified_prices.json")
    ticker_cache = unified_data.get("ticker_cache") if isinstance(unified_data.get("ticker_cache"), dict) else {}

    taxonomy_summary: dict[str, Any] = {}
    corr_snapshot: dict[str, Any] = {}
    prob_matrix: dict[str, Any] = {}

    try:
        from aureon.data_feeds.asset_pair_taxonomy import summarize_substrate_taxonomy

        taxonomy_summary = summarize_substrate_taxonomy(ticker_cache)
    except Exception as exc:
        taxonomy_summary = {"error": str(exc)}

    try:
        from aureon.analytics.cross_asset_correlator import CrossAssetCorrelator

        correlator = CrossAssetCorrelator()
        corr_snapshot = correlator.build_correlation_matrix_snapshot(changes, prices)
        peg_health = taxonomy_summary.get("stablecoin_peg_health") if isinstance(taxonomy_summary, dict) else {}
        if isinstance(peg_health, dict):
            corr_snapshot["stablecoin_peg_health"] = peg_health
            corr_snapshot["depeg_stress"] = bool(peg_health.get("depeg_stress", False))
        _write_json_atomic(CATEGORY_CORRELATION_PATH, corr_snapshot)
    except Exception as exc:
        corr_snapshot = {"error": str(exc), "correlation_regime": "UNKNOWN"}

    # Unified global energy flow (written by planetary_substrate_hub) — strip bulky price_memory
    energy_flow = _read_json(STATE_DIR / "global_energy_flow.json")
    energy_flow.pop("price_memory", None)

    history_scores: dict[str, float] = {}
    calibration_params: dict[str, Any] = {}
    try:
        from aureon.strategies.unified_probability_backtester import load_history_validation_scores

        history_scores = load_history_validation_scores()
    except Exception:
        history_scores = {}
    try:
        from aureon.autonomous.global_energy_prediction_engine import load_probability_calibration_params

        calibration_params = load_probability_calibration_params(STATE_DIR)
    except Exception:
        calibration_params = {}

    qgita_hnc_signals: dict[str, dict[str, Any]] = {}
    qgita_hnc_summary: dict[str, Any] = {"active": False, "evaluated_pairs": 0}
    try:
        qgita_hnc_signals, qgita_hnc_summary = _compute_live_qgita_hnc_confluence(ticker_cache, time.time())
    except Exception:
        qgita_hnc_signals = {}

    try:
        from aureon.strategies.category_probability_calibrator import build_calibrated_probability_matrix

        solar_cal_ctx = (
            solar_cme.get("live_probability_field_calibration")
            if isinstance(solar_cme, dict) and isinstance(solar_cme.get("live_probability_field_calibration"), dict)
            else None
        )
        prior_5w = _read_json(STATE_DIR / "aureon_deep_reasoning_5w_angles.json")
        narr_guard_ctx = (
            ((prior_5w.get("synthesized_verdict") or {}).get("probability_guard"))
            if isinstance(prior_5w.get("synthesized_verdict"), dict)
            else None
        )
        prob_matrix = build_calibrated_probability_matrix(
            ticker_cache,
            correlation_snapshot=corr_snapshot,
            top_n=24,
            history_scores=history_scores,
            energy_flow=energy_flow if energy_flow.get("buckets") else None,
            solar_cme_context=solar_cal_ctx,
            narrative_context=narr_guard_ctx,
            calibration_params=calibration_params if calibration_params else None,
            qgita_hnc_signals=qgita_hnc_signals if qgita_hnc_signals else None,
        )
    except Exception as exc:
        prob_matrix = {"error": str(exc), "evaluated_directional_pairs": 0, "actionable_pairs": 0}

    unified_backtest: dict[str, Any] = {}
    try:
        from aureon.strategies.unified_probability_backtester import run_unified_backtest_cycle

        if ticker_cache and isinstance(prob_matrix.get("top_calibrated_opportunities"), list):
            unified_backtest = run_unified_backtest_cycle(prob_matrix, ticker_cache)
    except Exception as exc:
        unified_backtest = {"error": str(exc), "total_graded": 0, "truth_status": "error"}

    bundle = {
        "schema_version": 1,
        "generated_at": now_iso,
        "truth_status": "real_derived" if ticker_cache else "no_data",
        "generated_values": False,
        "taxonomy_summary": taxonomy_summary,
        "pricing_structure_summary": taxonomy_summary.get("pricing_structure_summary", {}),
        "calibrated_probability_matrix": prob_matrix,
        "qgita_hnc_confluence": qgita_hnc_summary,
        "energy_flow": energy_flow,
        "unified_backtest": unified_backtest,
    }
    _write_json_atomic(ASSET_TAXONOMY_PRICING_PATH, bundle)

    return {
        "taxonomy_summary": taxonomy_summary,
        "correlation_matrix": corr_snapshot,
        "calibrated_probability_matrix": prob_matrix,
        "energy_flow": energy_flow,
        "unified_backtest": unified_backtest,
    }


def refresh_seer_lyra_and_metacognition(
    prices: dict[str, float],
    changes: dict[str, float],
    taxonomy_corr_bundle: dict[str, Any] | None = None,
    geo_news: dict[str, Any] | None = None,
    climate: dict[str, Any] | None = None,
    microstructure: dict[str, Any] | None = None,
    solar_cme: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run Seer (9 Oracles), Lyra (6 Chambers), Quadrumvirate + 4-Wave Collapse, and 5-W Meta-Cognition."""
    global _QUEEN_METACOG_SINGLETON
    now_iso = _utc_iso()

    # Build live market context from multi-exchange prices & changes
    ticker_cache = {
        sym: {"price": px, "change_pct": float(changes.get(sym, 0.0) or 0.0)}
        for sym, px in list(prices.items())[:120]
    }
    chg_list = [float(v) for v in changes.values() if isinstance(v, (int, float))]
    hnc_gamma = 0.70
    hnc_psi = 0.65
    hnc_sls = 0.55
    try:
        from aureon.core.hnc_field import read_canonical_field

        cf = read_canonical_field()
        if bool(getattr(cf, "available", False)):
            if cf.coherence_gamma is not None:
                hnc_gamma = float(cf.coherence_gamma)
            if cf.consciousness_psi is not None:
                hnc_psi = float(cf.consciousness_psi)
            if cf.symbolic_life_score is not None:
                hnc_sls = float(cf.symbolic_life_score)
    except Exception:
        pass

    macro_snap = _read_json(GLOBAL_MACRO_STATE_PATH).get("last_snapshot", {})
    mkt_ctx: dict[str, Any] = {
        "prices": dict(list(prices.items())[:80]),
        "changes": dict(list(changes.items())[:80]),
        "momentum": (sum(chg_list) / len(chg_list)) if chg_list else 0.0,
        "volatility": ((max(chg_list) - min(chg_list)) if len(chg_list) >= 2 else 1.0),
        "volume_ratio": min(2.5, 0.8 + len(prices) / 40.0),
        "coherence": hnc_gamma,
    }
    if macro_snap.get("crypto_fear_greed") is not None:
        mkt_ctx["fear_greed_index"] = macro_snap["crypto_fear_greed"]
    tc_bundle = taxonomy_corr_bundle if isinstance(taxonomy_corr_bundle, dict) else {}
    tax_sum = tc_bundle.get("taxonomy_summary") if isinstance(tc_bundle.get("taxonomy_summary"), dict) else {}
    corr_mat = tc_bundle.get("correlation_matrix") if isinstance(tc_bundle.get("correlation_matrix"), dict) else {}
    prob_mat = tc_bundle.get("calibrated_probability_matrix") if isinstance(tc_bundle.get("calibrated_probability_matrix"), dict) else {}
    if tax_sum:
        mkt_ctx["asset_taxonomy"] = {
            "per_category": tax_sum.get("per_category", {}),
            "directional_tradable_count": tax_sum.get("directional_tradable_count", 0),
            "stable_peg_pair_count": tax_sum.get("stable_peg_pair_count", 0),
            "stablecoin_peg_health": tax_sum.get("stablecoin_peg_health", {}),
        }
    if corr_mat:
        mkt_ctx["correlation_regime"] = corr_mat.get("correlation_regime", "UNKNOWN")
        mkt_ctx["category_moves"] = corr_mat.get("category_moves", {})
        mkt_ctx["memecoin_froth_alert"] = bool(corr_mat.get("memecoin_froth_alert", False))
    if prob_mat:
        mkt_ctx["calibrated_probability_summary"] = {
            "evaluated_directional_pairs": prob_mat.get("evaluated_directional_pairs", 0),
            "actionable_pairs": prob_mat.get("actionable_pairs", 0),
            "blocked_stable_peg_pairs": prob_mat.get("blocked_stable_peg_pairs", 0),
        }
    energy_ctx = tc_bundle.get("energy_flow") if isinstance(tc_bundle.get("energy_flow"), dict) else {}
    backtest_ctx = tc_bundle.get("unified_backtest") if isinstance(tc_bundle.get("unified_backtest"), dict) else {}
    energy_rot = energy_ctx.get("rotation") if isinstance(energy_ctx.get("rotation"), dict) else {}
    energy_fluid = energy_ctx.get("fluid") if isinstance(energy_ctx.get("fluid"), dict) else {}
    ef_pressure = float(energy_ctx.get("global_pressure", 0.0) or 0.0)
    bt_graded = int(backtest_ctx.get("total_graded", 0) or 0)
    bt_brier = float(backtest_ctx.get("brier_score", 0.25) or 0.25)
    bt_hit = float(backtest_ctx.get("hit_rate", 0.0) or 0.0)
    global_energy_flow_compact: dict[str, Any] = {}
    if energy_ctx:
        global_energy_flow_compact = {
            "total_energy_usd": energy_ctx.get("total_energy_usd"),
            "net_directional_flow_usd": energy_ctx.get("net_directional_flow_usd"),
            "global_pressure": energy_ctx.get("global_pressure"),
            "flow_regime": energy_ctx.get("flow_regime"),
            "reynolds_index": energy_fluid.get("reynolds_index"),
            "viscosity_bps": energy_fluid.get("viscosity_bps"),
            "turbulence_pct": energy_fluid.get("turbulence_pct"),
            "directional_instrument_count": energy_ctx.get("directional_instrument_count"),
            "dominant_inflow_bucket": energy_rot.get("dominant_inflow_bucket"),
            "dominant_outflow_bucket": energy_rot.get("dominant_outflow_bucket"),
            "rotation_intensity": energy_rot.get("rotation_intensity"),
            "stablecoin_reservoir": energy_ctx.get("stablecoin_reservoir"),
            "bucket_pressure": {
                b: (info or {}).get("pressure")
                for b, info in (energy_ctx.get("buckets") or {}).items()
                if isinstance(info, dict)
            },
        }
        mkt_ctx["global_energy_flow"] = {
            "global_pressure": energy_ctx.get("global_pressure"),
            "flow_regime": energy_ctx.get("flow_regime"),
            "dominant_inflow_bucket": energy_rot.get("dominant_inflow_bucket"),
            "dominant_outflow_bucket": energy_rot.get("dominant_outflow_bucket"),
            "total_energy_usd": energy_ctx.get("total_energy_usd"),
        }
    unified_backtest_compact: dict[str, Any] = {}
    if backtest_ctx:
        unified_backtest_compact = {
            "truth_status": backtest_ctx.get("truth_status"),
            "total_graded": bt_graded,
            "pending_count": backtest_ctx.get("pending_count", 0),
            "hit_rate": backtest_ctx.get("hit_rate"),
            "direction_hit_rate": backtest_ctx.get("direction_hit_rate"),
            "brier_score": backtest_ctx.get("brier_score"),
            "horizon_sec": backtest_ctx.get("horizon_sec"),
            "per_bucket_smoothed": {
                b: (info or {}).get("smoothed_score")
                for b, info in (backtest_ctx.get("per_bucket") or {}).items()
                if isinstance(info, dict)
            },
        }
        mkt_ctx["unified_backtest"] = {
            "hit_rate": backtest_ctx.get("hit_rate"),
            "brier_score": backtest_ctx.get("brier_score"),
            "total_graded": bt_graded,
        }

    # 1. Lyra (6 Resonance Chambers) first so Seer's Sentiment Oracle sees fresh Lyra resonance
    lyra_summary: dict[str, Any] = {}
    try:
        from aureon.trading.aureon_lyra import get_lyra

        lyra = get_lyra()
        lyra.update_context(positions={}, ticker_cache=ticker_cache, market_data=mkt_ctx)
        lyra.feel()
        lyra_summary = lyra.get_resonance_summary()
    except Exception as exc:
        lyra_summary = {"error": str(exc), "grade": "UNKNOWN", "unified_score": 0.5}

    # 2. Seer (9 Oracles + WarCounsel + 191 Ancient Star-Chart Runes + Maeshowe Lattice)
    seer_summary: dict[str, Any] = {}
    try:
        from aureon.intelligence.aureon_seer import get_seer

        seer = get_seer()
        seer.update_context(positions={}, ticker_cache=ticker_cache, market_data=mkt_ctx)
        seer.see()
        seer_summary = seer.get_vision_summary()
    except Exception as exc:
        seer_summary = {"error": str(exc), "grade": "UNKNOWN", "unified_score": 0.5}

    # 3. Quadrumvirate 4-Pillar Consensus + Temporal Consensus + 4-Wave Probability Field Collapse
    quad_summary: dict[str, Any] = {}
    temporal_summary: dict[str, Any] = {}
    collapse_summary: dict[str, Any] = {}
    try:
        from aureon.intelligence.aureon_seer_integration import (
            collapse_probability_field,
            get_temporal_consensus,
            get_triumvirate_consensus,
        )

        quad_summary = get_triumvirate_consensus(queen_confidence=max(0.45, hnc_gamma))
        temporal_summary = get_temporal_consensus()
        collapse_raw = collapse_probability_field(
            queen_confidence=max(0.45, hnc_gamma),
            symbol="GOLD",
        )
        collapse_summary = {
            "field_coherence": collapse_raw.get("field_coherence"),
            "field_entropy": collapse_raw.get("field_entropy"),
            "action": collapse_raw.get("action"),
            "waves": collapse_raw.get("waves"),
            "collapse_narrative": collapse_raw.get("collapse_narrative"),
        }
    except Exception as exc:
        quad_summary = {"error": str(exc), "passed": False}

    # 3.5 Awakened Legacy Payloads Tandem Engine (Leapfrog, Orca, Sniper, Guerrilla, King, Enigma, Mirror, Harvester)
    tandem_summary: dict[str, Any] = {}
    try:
        from aureon.trading.legacy_payloads_tandem import refresh_legacy_payloads_tandem

        tandem_raw = refresh_legacy_payloads_tandem()
        tandem_summary = {
            "active_payload_count": tandem_raw.get("active_payload_count", 0),
            "total_payload_count": tandem_raw.get("total_payload_count", 8),
            "tandem_coherence": tandem_raw.get("tandem_coherence", 0.0),
            "top_tandem_target": tandem_raw.get("top_tandem_target", {}),
            "enigma_grade": ((tandem_raw.get("payloads") or {}).get("enigma_codebreaker") or {}).get("highest_grade"),
            "orca_threat_level": ((tandem_raw.get("payloads") or {}).get("orca_kill_chain") or {}).get("predator_threat_level"),
            "compound_king_capital_gbp": ((tandem_raw.get("payloads") or {}).get("compound_king") or {}).get("current_capital_gbp"),
        }
    except Exception as exc:
        tandem_summary = {"error": str(exc), "active_payload_count": 0}

    # 3.6 Present-Moment ("Living in the Now") & Multi-Horizon Goal-ETA Optimizer
    temporal_eta_summary: dict[str, Any] = {}
    try:
        from aureon.trading.temporal_now_goal_eta_engine import refresh_temporal_now_and_goal_eta

        tnow_raw = refresh_temporal_now_and_goal_eta()
        top_cap = ((tnow_raw.get("multi_horizon_strategy_band") or {}).get("top_energy_capture_target") or {})
        ladder_g = tnow_raw.get("stepped_goal_eta_ladder") or {}
        temporal_eta_summary = {
            "temporal_now_coherence": tnow_raw.get("temporal_now_coherence", 0.0),
            "session_band": (((tnow_raw.get("living_in_the_now") or {}).get("active_global_session") or {}).get("session_band")),
            "governor_status": (((tnow_raw.get("living_in_the_now") or {}).get("temporal_ground") or {}).get("governor_status")),
            "grounded": (((tnow_raw.get("living_in_the_now") or {}).get("temporal_ground") or {}).get("grounded")),
            "top_capture_target": {
                "symbol": top_cap.get("symbol"),
                "venue": top_cap.get("venue"),
                "side": top_cap.get("side"),
                "strategy_tier": top_cap.get("strategy_tier"),
                "alignment_count": top_cap.get("alignment_count"),
                "eta_minutes": top_cap.get("eta_minutes"),
                "energy_capture_efficiency": top_cap.get("energy_capture_efficiency"),
            },
            "minute_goal_eta_min": (ladder_g.get("minute_now") or {}).get("dynamic_eta_minutes"),
            "hour_goal_eta_hr": (ladder_g.get("hour_intraday") or {}).get("dynamic_eta_hours"),
            "week_goal_pace": (ladder_g.get("week_midterm") or {}).get("pace_status"),
            "month_goal_pace": (ladder_g.get("month_longterm") or {}).get("pace_status"),
        }
    except Exception as exc:
        temporal_eta_summary = {"error": str(exc), "temporal_now_coherence": 0.0}

    # 3.7 Emotional Cognitive Architecture (10-state spectrum, Emotional-Death Guard, Stargazing & Silicon Ethos)
    emotional_summary: dict[str, Any] = {}
    emotional_raw: dict[str, Any] = {}
    try:
        from aureon.intelligence.emotional_cognitive_architecture import (
            evaluate_emotional_cognitive_architecture,
        )

        emotional_raw = evaluate_emotional_cognitive_architecture(root=REPO_ROOT, reflect_subfields=True, persist=True)
        ed_info = emotional_raw.get("emotional_death_awareness") or {}
        star_info = (emotional_raw.get("stargazing_sky_context") or {}).get("sky_catalog_scan") or {}
        emotional_summary = {
            "emotional_coherence": emotional_raw.get("emotional_coherence", 0.0),
            "blended_emotional_frequency_hz": emotional_raw.get("blended_emotional_frequency_hz", 528.0),
            "dominant_emotion": emotional_raw.get("dominant_emotion"),
            "dominant_constructive_emotion": emotional_raw.get("dominant_constructive_emotion"),
            "dominant_regulatory_emotion": emotional_raw.get("dominant_regulatory_emotion"),
            "boldness_sizing_multiplier": emotional_raw.get("boldness_sizing_multiplier", 1.0),
            "conviction_delta": emotional_raw.get("conviction_delta", 0.0),
            "emotional_death_status": ed_info.get("status"),
            "flatline_detected": ed_info.get("flatline_detected", False),
            "emotional_vitality_index": ed_info.get("emotional_vitality_index"),
            "sky_sources_mapped": star_info.get("total_sky_sources", 0),
            "converged_sky_cells": star_info.get("converged_sky_cells", 0),
            "active_creed": ((emotional_raw.get("entity_identity") or {}).get("creed")) or [],
            "spectrum_intensities": {
                k: (v or {}).get("intensity")
                for k, v in (emotional_raw.get("emotional_spectrum") or {}).items()
            },
        }
    except Exception as exc:
        emotional_summary = {"error": str(exc), "emotional_coherence": 0.0}

    # 3.8 Big Wheel & Sovereign Goal Engine Nexus (GrandWheel + AutonomyHub + GoalsWill + GoalExecutionEngine)
    big_wheel_summary: dict[str, Any] = {}
    try:
        from aureon.intelligence.big_wheel_goal_nexus import refresh_big_wheel_and_goal_nexus

        bw_raw = refresh_big_wheel_and_goal_nexus(root=REPO_ROOT, emotional_state=emotional_raw, persist=True)
        gw_block = bw_raw.get("grand_big_wheel") or {}
        ah_block = bw_raw.get("autonomy_big_wheel_hub") or {}
        sw_block = bw_raw.get("sovereign_goals_will") or {}
        qt_block = bw_raw.get("grand_big_wheel_quote_telemetry") or {}
        big_wheel_summary = {
            "wheel_goal_coherence": bw_raw.get("wheel_goal_coherence", 0.0),
            "grand_wheel_hq": gw_block.get("happiness_quotient"),
            "grand_wheel_bias": gw_block.get("subconscious_bias"),
            "valid_two_sided_quotes": qt_block.get("valid_two_sided_quotes", 0),
            "autonomy_hub_symbol": ah_block.get("symbol_evaluated"),
            "autonomy_hub_direction": ah_block.get("direction"),
            "autonomy_hub_confidence": ah_block.get("confidence"),
            "autonomy_hub_predictors": ah_block.get("predictor_count", 0),
            "goals_will_outcome": sw_block.get("consideration_outcome"),
            "goals_will_open_count": sw_block.get("open_goals_count", 0),
            "margin_proof_count": sw_block.get("margin_proof_count", 0),
        }
    except Exception as exc:
        big_wheel_summary = {"error": str(exc), "wheel_goal_coherence": 0.0}

    # 3.9 Autonomous Wikipedia & Public Web Deep-Reasoning Research Skill
    wiki_research_summary: dict[str, Any] = {}
    try:
        from aureon.intelligence.deep_reasoning_wiki_researcher import (
            refresh_deep_reasoning_wiki_research,
        )

        wk_raw = refresh_deep_reasoning_wiki_research(root=REPO_ROOT, emotional_state=emotional_raw, persist=True)
        wiki_research_summary = {
            "research_coherence": wk_raw.get("research_coherence", 0.0),
            "total_concepts_mastered": wk_raw.get("total_concepts_mastered", 0),
            "newly_researched_this_cycle": wk_raw.get("newly_researched_this_cycle", []),
            "research_metacognition": wk_raw.get("research_metacognition", {}),
            "top_titles": [c.get("title") for c in (wk_raw.get("active_knowledge_cards") or [])[:5]],
        }
    except Exception as exc:
        wiki_research_summary = {"error": str(exc), "research_coherence": 0.0}

    # 3.95 Organism-Wide Equity Energy-Pressure & Dynamic Capability Posture
    equity_pressure_summary: dict[str, Any] = {}
    ep_raw: dict[str, Any] = {}
    try:
        from aureon.trading.equity_energy_pressure_engine import compute_organism_energy_pressure

        ep_raw = compute_organism_energy_pressure(root=REPO_ROOT, persist=True)
        gep = ep_raw.get("global_equity_pressure") or {}
        equity_pressure_summary = {
            "dynamic_capability_mode": ep_raw.get("dynamic_capability_mode"),
            "energy_pressure_index": ep_raw.get("energy_pressure_index", 0.5),
            "goal_urgency_multiplier": ep_raw.get("goal_urgency_multiplier", 1.0),
            "total_equity_usd": gep.get("total_equity_usd", 0.0),
            "total_equity_gbp": gep.get("total_equity_gbp", 0.0),
            "total_deployable_pressure_usd": gep.get("total_deployable_pressure_usd", 0.0),
            "pressure_utilization_pct": gep.get("pressure_utilization_pct", 0.0),
            "armed_venue_count": gep.get("armed_venue_count", 0),
            "venues": ep_raw.get("venues", {}),
        }
    except Exception as exc:
        equity_pressure_summary = {"error": str(exc), "energy_pressure_index": 0.5}

    # 3.96 Substrate-Wide 5-Wave Observer Collapse + Institutional Gap-Closer + Narrative Veracity/Precursors/5-W + Global Feed Audit + SQLite Archival
    observer_collapse_raw: dict[str, Any] = {}
    gap_closer_raw: dict[str, Any] = {}
    deep_reasoning_5w_raw: dict[str, Any] = {}
    feed_audit_raw: dict[str, Any] = {}
    sqlite_archive_counts: dict[str, int] = {}
    solar_cme_safe = solar_cme if isinstance(solar_cme, dict) else _read_json(STATE_DIR / "aureon_solar_cme_harmonic_calibration.json")
    try:
        from aureon.analytics.microstructure_bot_and_collapse_engine import (
            persist_observations_to_history_sqlite,
            run_substrate_observer_collapse,
        )
        from aureon.data_feeds.aureon_institutional_observatory_gap_closer import (
            refresh_institutional_and_observatory_gap_closer,
        )
        from aureon.data_feeds.global_feed_audit_and_landscape import build_global_data_feed_audit
        from aureon.intelligence.narrative_veracity_and_precursor_engine import run_narrative_precursor_and_5w_reasoning

        gap_closer_raw = refresh_institutional_and_observatory_gap_closer(root=REPO_ROOT, persist=True)
        observer_collapse_raw = run_substrate_observer_collapse(
            root=REPO_ROOT,
            hnc_gamma=hnc_gamma,
            lyra_score=float(lyra_summary.get("unified_score", 0.55) or 0.55),
            seer_score=float(seer_summary.get("unified_score", 0.55) or 0.55),
            energy_flow=energy_ctx,
            microstructure=microstructure,
            geo_news=geo_news,
            climate=climate,
            prob_matrix=prob_mat,
            equity_pressure=ep_raw,
            persist=True,
        )
        fwf_state_pre = _read_json(STATE_DIR / "aureon_fluid_wave_cycle_forensics.json")
        deep_reasoning_5w_raw = run_narrative_precursor_and_5w_reasoning(
            root=REPO_ROOT,
            prices=prices,
            changes=changes,
            energy_flow=energy_ctx,
            macro=macro_snap,
            geo_news=geo_news or {},
            climate=climate or {},
            microstructure=microstructure or {},
            observer_collapse=observer_collapse_raw,
            solar_cme=solar_cme_safe,
            temporal_eta=temporal_eta_summary,
            gap_closer=gap_closer_raw,
            fluid_wave_forensics=fwf_state_pre,
            persist=True,
        )
        sqlite_archive_counts = persist_observations_to_history_sqlite(
            trades=(microstructure or {}).get("_recent_trades_batch") if isinstance(microstructure, dict) else None,
            macro=macro_snap,
            geo_news=geo_news,
            climate=climate,
            microstructure=microstructure,
            observer_collapse=observer_collapse_raw,
        )
        feed_audit_raw = build_global_data_feed_audit(
            root=REPO_ROOT,
            geo_news=geo_news,
            climate=climate,
            microstructure=microstructure,
            observer_collapse=observer_collapse_raw,
            solar_cme=solar_cme_safe,
            deep_reasoning_5w=deep_reasoning_5w_raw,
            gap_closer=gap_closer_raw,
            persist=True,
        )
    except Exception as exc:
        feed_audit_raw = {"error": str(exc)}

    encyclopedia_raw: dict[str, Any] = {}
    try:
        from aureon.data_feeds.aureon_data_packet_encyclopedia import build_data_packet_encyclopedia

        encyclopedia_raw = build_data_packet_encyclopedia(
            root=REPO_ROOT,
            geo_news=geo_news,
            climate=climate,
            microstructure=microstructure,
            observer_collapse=observer_collapse_raw,
            solar_cme=solar_cme_safe,
            deep_reasoning_5w=deep_reasoning_5w_raw,
            feed_audit=feed_audit_raw,
            gap_closer=gap_closer_raw,
            publish_bus=True,
            persist=True,
        )
    except Exception as exc:
        encyclopedia_raw = {"error": str(exc)}
    enc_sum = encyclopedia_raw.get("summary") if isinstance(encyclopedia_raw.get("summary"), dict) else {}

    audit_sum = feed_audit_raw.get("summary") if isinstance(feed_audit_raw.get("summary"), dict) else {}
    micro_safe = {k: v for k, v in (microstructure or {}).items() if not str(k).startswith("_")} if isinstance(microstructure, dict) else {}

    # 4. MetacognitionMonitor self-reflection (loops delayed self-term back into whole-body HNC blend)
    self_assess_dict: dict[str, Any] = {}
    try:
        from aureon.core.metacognition_monitor import get_metacognition_monitor

        assess = get_metacognition_monitor().reflect()
        self_assess_dict = assess.to_dict()
    except Exception as exc:
        self_assess_dict = {"available": False, "error": str(exc)}

    # 5. QueenMetacognition 5-W Self-Reflective Mirror & Dormant Seed Memory
    unified_kp_meta: dict[str, Any] = {}
    try:
        from aureon.data_feeds.aureon_research_solar_bridge import read_unified_kp_telemetry

        unified_kp_meta = read_unified_kp_telemetry(REPO_ROOT)
    except Exception:
        unified_kp_meta = {}
    if not unified_kp_meta.get("available"):
        kp_cal_score = 0.0
    elif unified_kp_meta.get("kp_divergence") is not None:
        kp_cal_score = round(max(0.0, 1.0 - min(1.0, float(unified_kp_meta["kp_divergence"]) / 3.0)), 4)
    else:
        kp_cal_score = 0.85

    queen_5w: dict[str, Any] = {}
    try:
        from aureon.queen.queen_metacognition import QueenMetacognition

        if _QUEEN_METACOG_SINGLETON is None:
            _QUEEN_METACOG_SINGLETON = QueenMetacognition()
        qmeta = _QUEEN_METACOG_SINGLETON
        seer_oracles = seer_summary.get("oracles") if isinstance(seer_summary.get("oracles"), dict) else {}
        lyra_chambers = lyra_summary.get("chambers") if isinstance(lyra_summary.get("chambers"), dict) else {}
        node_readings: dict[str, float] = {
            "hnc_substrate": round(hnc_gamma, 4),
            "seer_gaia": float((seer_oracles.get("gaia") or {}).get("score", 0.5) or 0.5),
            "seer_cosmos": float((seer_oracles.get("cosmos") or {}).get("score", 0.5) or 0.5),
            "seer_runes": float((seer_oracles.get("runes") or {}).get("score", 0.5) or 0.5),
            "seer_sentiment": float((seer_oracles.get("sentiment") or {}).get("score", 0.5) or 0.5),
            "seer_maeshowe": float((seer_oracles.get("maeshowe") or {}).get("score", 0.5) or 0.5),
            "lyra_emotion": float((lyra_chambers.get("emotion") or {}).get("score", 0.5) or 0.5),
            "lyra_earth": float((lyra_chambers.get("earth") or {}).get("score", 0.5) or 0.5),
            "lyra_harmony": float((lyra_chambers.get("harmony") or {}).get("score", 0.5) or 0.5),
            "lyra_voice": float((lyra_chambers.get("voice") or {}).get("score", 0.5) or 0.5),
            "lyra_solfeggio": float((lyra_chambers.get("solfeggio") or {}).get("score", 0.5) or 0.5),
            "lyra_spirit": float((lyra_chambers.get("spirit") or {}).get("score", 0.5) or 0.5),
            "legacy_payloads_tandem": float(tandem_summary.get("tandem_coherence", 0.5) or 0.5),
            "temporal_now_eta": float(temporal_eta_summary.get("temporal_now_coherence", 0.5) or 0.5),
            "emotional_cognitive_arch": float(emotional_summary.get("emotional_coherence", 0.5) or 0.5),
            "big_wheel_goal_nexus": float(big_wheel_summary.get("wheel_goal_coherence", 0.5) or 0.5),
            "wiki_deep_research": float(wiki_research_summary.get("research_coherence", 0.5) or 0.5),
            "taxonomy_clarity": round(min(1.0, float(tax_sum.get("directional_tradable_count", 0) or 0) / 500.0), 4) if tax_sum else 0.5,
            "correlation_coherence": 0.45 if bool(corr_mat.get("memecoin_froth_alert")) else 0.82 if corr_mat.get("correlation_regime") else 0.5,
            "probability_calibration": round(
                min(1.0, float(prob_mat.get("actionable_pairs", 0) or 0) / max(1.0, float(prob_mat.get("evaluated_directional_pairs", 1) or 1))),
                4,
            ) if prob_mat else 0.5,
            "pricing_hurdle_awareness": 0.90 if tax_sum.get("pricing_structure_summary") else 0.5,
            "global_energy_flow_clarity": round(min(1.0, 0.5 + 0.5 * abs(ef_pressure)), 4) if energy_ctx else 0.5,
            "unified_backtest_calibration": round(max(0.0, min(1.0, 1.0 - bt_brier)), 4) if bt_graded >= 10 else 0.5,
            "equity_energy_pressure": round(float(equity_pressure_summary.get("energy_pressure_index", 0.5) or 0.5), 4),
            "global_feed_coverage": round(float(audit_sum.get("coverage_ratio", 0.5) or 0.5), 4),
            "geopolitical_climate_clarity": round(1.0 - float((feed_audit_raw.get("cross_domain_correlations") or {}).get("composite_global_stress_index", 0.3) or 0.3), 4),
            "microstructure_bot_radar": round(1.0 - float(micro_safe.get("aggregate_manipulation_risk", 0.0) or 0.0), 4),
            "observer_wave_collapse": round(float(observer_collapse_raw.get("mean_field_coherence", 0.5) or 0.5), 4),
            "solar_cme_harmonic_calibration": round(1.0 - float(solar_cme_safe.get("geomagnetic_stress_index", 0.25) or 0.25), 4),
            "narrative_veracity_filter": round(float(((deep_reasoning_5w_raw.get("narrative_veracity_and_manipulation") or {}).get("mean_veracity_score", 0.5)) or 0.5), 4),
            "deep_reasoning_5w_logic": round(float(((deep_reasoning_5w_raw.get("synthesized_verdict") or {}).get("logic_coherence_score", 0.5)) or 0.5), 4),
            "data_packet_encyclopedia_coverage": round(float(enc_sum.get("packet_coverage_ratio", 0.5) or 0.5), 4),
            "cross_phase_kuramoto_coherence": round(float(enc_sum.get("kuramoto_phase_coherence_R", 0.5) or 0.5), 4),
            "institutional_gap_closer_coverage": round(float(gap_closer_raw.get("coverage_ratio", 0.5) or 0.5), 4),
            "gary_leckey_fluid_wave_forensics": round(float(((_read_json(STATE_DIR / "aureon_fluid_wave_cycle_forensics.json").get("summary") or {}).get("thinking_pathway_coherence", 0.72)) or 0.72), 4),
            "outer_solar_system_observatory": round(float((_read_json(STATE_DIR / "aureon_outer_solar_system_observatory.json").get("heliospheric_organism_coherence")) or 0.5), 4),
            "solar_harmonic_research_pefc": round(float((_read_json(STATE_DIR / "aureon_solar_system_harmonic_synthesis.json").get("planetary_harmonic_organism_coherence")) or 0.5), 4),
            "solar_kp_calibration": kp_cal_score,
            "tandem_cognitive_nexus": round(float((_read_json(STATE_DIR / "aureon_tandem_cognitive_nexus.json").get("tandem_coherence")) or 0.5), 4),
        }
        cog_action = str(collapse_summary.get("action") or quad_summary.get("consensus_action") or "HOLD")
        top_td = tandem_summary.get("top_tandem_target") if isinstance(tandem_summary.get("top_tandem_target"), dict) else {}
        top_tn = temporal_eta_summary.get("top_capture_target") if isinstance(temporal_eta_summary.get("top_capture_target"), dict) else {}
        ref = qmeta._reflect(
            {
                "action": cog_action,
                "coherence_gamma": float(self_assess_dict.get("self_coherence") or hnc_gamma),
                "consciousness_psi": float(self_assess_dict.get("psi") or hnc_psi),
                "vacuum_size": len(prices),
                "node_readings": node_readings,
                "reasoning": [
                    f"Seer={seer_summary.get('grade')}({float(seer_summary.get('unified_score', 0.5) or 0.5):.2f})",
                    f"Lyra={lyra_summary.get('grade')}({float(lyra_summary.get('unified_score', 0.5) or 0.5):.2f},{lyra_summary.get('emotional_frequency', 432):.0f}Hz)",
                    f"Quadrumvirate={quad_summary.get('passed')}:{quad_summary.get('consensus_action')}",
                    f"TandemPayloads={tandem_summary.get('active_payload_count', 0)}/8({top_td.get('symbol', 'NONE')}:{top_td.get('side', 'HOLD')})",
                    f"TemporalNow={temporal_eta_summary.get('session_band')}({top_tn.get('symbol', 'NONE')}:eta={top_tn.get('eta_minutes', 'n/a')}m)",
                    f"EmotionEthos={emotional_summary.get('dominant_emotion')}:{emotional_summary.get('emotional_death_status')}(bold={emotional_summary.get('boldness_sizing_multiplier')}x,sky={emotional_summary.get('sky_sources_mapped')})",
                    f"BigWheel={big_wheel_summary.get('autonomy_hub_symbol')}:{big_wheel_summary.get('autonomy_hub_direction')}(HQ={big_wheel_summary.get('grand_wheel_hq')},wiki={wiki_research_summary.get('total_concepts_mastered')})",
                    f"TaxonomyCorrProb={corr_mat.get('correlation_regime', 'UNKNOWN')}(dir={tax_sum.get('directional_tradable_count', 0)},peg_excl={tax_sum.get('stable_peg_pair_count', 0)},cal_act={prob_mat.get('actionable_pairs', 0)})",
                    f"EnergyFlow={energy_ctx.get('flow_regime', 'UNKNOWN')}(pressure={ef_pressure:.3f},in={energy_rot.get('dominant_inflow_bucket')},out={energy_rot.get('dominant_outflow_bucket')},backtest_hit={bt_hit:.3f}/n={bt_graded})",
                    f"EquityPressure={equity_pressure_summary.get('dynamic_capability_mode', 'BALANCED')}(eq=${float(equity_pressure_summary.get('total_equity_usd', 0.0) or 0.0):.2f},deploy=${float(equity_pressure_summary.get('total_deployable_pressure_usd', 0.0) or 0.0):.2f},urg={float(equity_pressure_summary.get('goal_urgency_multiplier', 1.0) or 1.0):.2f}x)",
                    f"GlobalFeeds={audit_sum.get('live_feeds', 0)}/{audit_sum.get('total_feeds_audited', 0)}(regions={len(audit_sum.get('regions_covered') or [])},geo={(geo_news or {}).get('geopolitical_regime', 'UNKNOWN')},clim={(climate or {}).get('climate_economy_regime', 'UNKNOWN')})",
                    f"MicroObserver={observer_collapse_raw.get('dominant_symbol')}:{observer_collapse_raw.get('dominant_action', 'HOLD')}(coh={observer_collapse_raw.get('mean_field_coherence', 0.5)},bots={micro_safe.get('aggregate_bot_activity_index', 0.0)},manip_alerts={micro_safe.get('manipulation_alert_count', 0)})",
                    f"SolarCME={solar_cme_safe.get('solar_cme_regime', 'UNKNOWN')}(stress={solar_cme_safe.get('geomagnetic_stress_index', 0.0)},btc_eth={(solar_cme_safe.get('live_probability_field_calibration') or {}).get('harmonic_bellwether_summary', {}).get('btc_eth_corr_7d')},au_ag={(solar_cme_safe.get('live_probability_field_calibration') or {}).get('harmonic_bellwether_summary', {}).get('gold_silver_corr_7d')})",
                    f"Deep5W={(deep_reasoning_5w_raw.get('synthesized_verdict') or {}).get('dominant_angle', 'UNKNOWN')}:{(deep_reasoning_5w_raw.get('synthesized_verdict') or {}).get('consensus_bias', 'UNKNOWN')}(veracity={(deep_reasoning_5w_raw.get('narrative_veracity_and_manipulation') or {}).get('mean_veracity_score')},precursor={((deep_reasoning_5w_raw.get('market_implied_event_precursors') or {}).get('dominant_precursor') or {}).get('hypothesis_id')})",
                    f"Encyclopedia={enc_sum.get('live_data_packets', 0)}/{enc_sum.get('total_data_packets_cataloged', 0)}(domains={enc_sum.get('domains_covered', 0)},R={enc_sum.get('kuramoto_phase_coherence_R')},phase={enc_sum.get('global_phase_regime')},dvol={enc_sum.get('deribit_btc_dvol_iv')},curve={enc_sum.get('yield_curve_10y_3m_spread')})",
                    f"SolarHarmonics=obs:{node_readings['outer_solar_system_observatory']:.2f},pefc:{node_readings['solar_harmonic_research_pefc']:.2f},tandem:{node_readings['tandem_cognitive_nexus']:.2f}",
                    f"KpCal=kp:{unified_kp_meta.get('kp_index')},gfz:{unified_kp_meta.get('gfz_kp')},cons:{unified_kp_meta.get('consensus_kp')},div:{unified_kp_meta.get('kp_divergence')},score:{kp_cal_score:.2f}",
                ],
            }
        )
        queen_5w = {
            "cycle": ref.cycle,
            "what_action": ref.action,
            "coherence_gamma": round(ref.coherence_gamma, 4),
            "consciousness_psi": round(ref.consciousness_psi, 4),
            "why_dominant_nodes": ref.dominant_nodes,
            "weakest_nodes": ref.weakest_nodes,
            "what_worked_strong_signals": ref.strong_signals,
            "what_failed_weak_signals": ref.weak_signals,
            "what_next_guidance": ref.guidance,
            "reasoning_summary": ref.reasoning_summary,
            "dormant_seed_count": len(getattr(qmeta, "_dormant_seeds", []) or []),
            "recent_insights": [
                {"pattern": ins.pattern, "severity": ins.severity, "guidance": ins.guidance}
                for ins in list(getattr(qmeta, "_insights", []) or [])[-5:]
            ],
        }
    except Exception as exc:
        queen_5w = {"error": str(exc)}

    # 5.5 Unified Tandem Cognitive Nexus zero-HTTP cross-tier synchronization
    try:
        from aureon.core.aureon_tandem_cognitive_nexus import breathe_tandem_cognitive_nexus

        breathe_tandem_cognitive_nexus(
            bus=None,
            root=REPO_ROOT,
            refresh_live_hnc=False,
            refresh_solar_feeds=False,
            refresh_world_pillars=False,
        )
    except Exception:
        pass

    runes_details = ((seer_summary.get("oracles") or {}).get("runes") or {}).get("details") or {}
    sent_details = ((seer_summary.get("oracles") or {}).get("sentiment") or {}).get("details") or {}
    maeshowe_details = ((seer_summary.get("oracles") or {}).get("maeshowe") or {}).get("details") or {}

    meta_payload = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": time.time(),
        "truth_status": "real_derived",
        "generated_values": False,
        "one_goal": "fee_cleared_net_penny_profit_compounding_under_dual_key_unity",
        "seer": {
            "grade": seer_summary.get("grade", "UNKNOWN"),
            "unified_score": seer_summary.get("unified_score", 0.5),
            "action": seer_summary.get("action", "HOLD"),
            "risk_modifier": seer_summary.get("risk_modifier", 1.0),
            "tactical_mode": seer_summary.get("tactical_mode", "STANDARD"),
            "active_runes": runes_details.get("total_active", 0),
            "dominant_rune": runes_details.get("dominant_rune", "None"),
            "convergence_count": runes_details.get("convergence_count", 0),
            "maeshowe_gamma": maeshowe_details.get("gamma"),
            "maeshowe_status": maeshowe_details.get("gamma_status"),
            "sentiment_oracles_active": sent_details.get("sentiment_oracles_active", []),
            "sentiment_oracles_skipped": sent_details.get("sentiment_oracles_skipped", []),
            "prophecy": seer_summary.get("prophecy", ""),
        },
        "lyra": {
            "grade": lyra_summary.get("grade", "UNKNOWN"),
            "unified_score": lyra_summary.get("unified_score", 0.5),
            "action": lyra_summary.get("action", "HOLD"),
            "position_multiplier": lyra_summary.get("position_multiplier", 1.0),
            "exit_urgency": lyra_summary.get("exit_urgency", "none"),
            "emotional_frequency_hz": lyra_summary.get("emotional_frequency", 432.0),
            "emotional_zone": lyra_summary.get("emotional_zone", "BALANCE"),
            "cymatics_pattern": (
                "MANDALA" if lyra_summary.get("grade") == "DIVINE_HARMONY"
                else "HEXAGON" if lyra_summary.get("grade") == "CLEAR_RESONANCE"
                else "STAR" if lyra_summary.get("grade") == "PARTIAL_HARMONY"
                else "SPIRAL"
            ),
            "chambers": lyra_summary.get("chambers", {}),
            "song": lyra_summary.get("song", ""),
        },
        "quadrumvirate": {
            "passed": quad_summary.get("passed"),
            "consensus_action": quad_summary.get("consensus_action"),
            "alignment_score": quad_summary.get("alignment_score"),
            "active_controller": quad_summary.get("active_controller"),
            "combined_sizing_modifier": quad_summary.get("combined_sizing_modifier"),
            "pillars": quad_summary.get("pillars", {}),
        },
        "temporal_consensus": temporal_summary,
        "probability_field_collapse": collapse_summary,
        "legacy_payloads_tandem": tandem_summary,
        "temporal_now_goal_eta": temporal_eta_summary,
        "emotional_cognitive_architecture": emotional_summary,
        "big_wheel_goal_nexus": big_wheel_summary,
        "deep_reasoning_wiki_research": wiki_research_summary,
        "asset_taxonomy_and_pricing": {
            "per_category": tax_sum.get("per_category", {}),
            "per_sub_category": tax_sum.get("per_sub_category", {}),
            "directional_tradable_count": tax_sum.get("directional_tradable_count", 0),
            "stable_peg_pair_count": tax_sum.get("stable_peg_pair_count", 0),
            "stablecoin_peg_health": tax_sum.get("stablecoin_peg_health", {}),
            "pricing_structure_summary": tax_sum.get("pricing_structure_summary", {}),
        },
        "category_correlation_matrix": {
            "macro_regime": corr_mat.get("macro_regime"),
            "correlation_regime": corr_mat.get("correlation_regime"),
            "category_moves": corr_mat.get("category_moves", {}),
            "memecoin_beta_vs_btc": corr_mat.get("memecoin_beta_vs_btc"),
            "memecoin_froth_alert": corr_mat.get("memecoin_froth_alert", False),
            "gold_tokenized_parity_bps": corr_mat.get("gold_tokenized_parity_bps"),
        },
        "calibrated_probability_matrix": {
            "evaluated_directional_pairs": prob_mat.get("evaluated_directional_pairs", 0),
            "blocked_stable_peg_pairs": prob_mat.get("blocked_stable_peg_pairs", 0),
            "actionable_pairs": prob_mat.get("actionable_pairs", 0),
            "per_category_calibration": prob_mat.get("per_category_calibration", {}),
        },
        "global_energy_flow": global_energy_flow_compact,
        "unified_probability_backtest": unified_backtest_compact,
        "cognitive_prediction_self_awareness": (_read_json(STATE_DIR / "aureon_global_energy_prediction_engine.json").get("cognitive_self_understanding") or {}),
        "fluid_wave_cycle_forensics": (_read_json(STATE_DIR / "aureon_fluid_wave_cycle_forensics.json").get("summary") or {}),
        "equity_energy_pressure": equity_pressure_summary,
        "global_data_feed_audit": audit_sum,
        "climate_geopolitical_landscape": {
            "geopolitical_regime": (geo_news or {}).get("geopolitical_regime"),
            "geopolitical_risk_index": (geo_news or {}).get("geopolitical_risk_index"),
            "regions_live": sorted(((geo_news or {}).get("regions") or {}).keys()),
            "public_entity_mentions": ((geo_news or {}).get("public_entity_mentions") or [])[:8],
            "climate_economy_regime": (climate or {}).get("climate_economy_regime"),
            "global_climate_stress_index": (climate or {}).get("global_climate_stress_index"),
            "energy_heating_cooling_demand_index": (climate or {}).get("energy_heating_cooling_demand_index"),
            "cross_domain_correlations": feed_audit_raw.get("cross_domain_correlations", {}),
        },
        "microstructure_bot_radar": {
            "symbols_profiled": micro_safe.get("symbols_profiled", 0),
            "live_trades_analyzed": micro_safe.get("live_trades_analyzed", 0),
            "institutional_session": (micro_safe.get("institutional_session") or {}).get("window"),
            "aggregate_flow_bias": micro_safe.get("aggregate_flow_bias", 0.0),
            "aggregate_bot_activity_index": micro_safe.get("aggregate_bot_activity_index", 0.0),
            "aggregate_manipulation_risk": micro_safe.get("aggregate_manipulation_risk", 0.0),
            "manipulation_alerts": micro_safe.get("manipulation_alerts", []),
        },
        "observer_collapse_matrix": {
            "assets_collapsed": observer_collapse_raw.get("assets_collapsed", 0),
            "actionable_collapses": observer_collapse_raw.get("actionable_collapses", 0),
            "mean_field_coherence": observer_collapse_raw.get("mean_field_coherence"),
            "mean_field_entropy": observer_collapse_raw.get("mean_field_entropy"),
            "dominant_symbol": observer_collapse_raw.get("dominant_symbol"),
            "dominant_action": observer_collapse_raw.get("dominant_action"),
        },
        "solar_cme_harmonic_calibration": {
            "regime": solar_cme_safe.get("solar_cme_regime"),
            "geomagnetic_stress_index": solar_cme_safe.get("geomagnetic_stress_index"),
            "harmonic_bellwether_summary": (solar_cme_safe.get("live_probability_field_calibration") or {}).get("harmonic_bellwether_summary", {}),
            "parallel_backtest_validation": solar_cme_safe.get("parallel_backtest_validation", {}),
        },
        "unified_solar_planetary_calibration": {
            **unified_kp_meta,
            "calibration_score": kp_cal_score,
        },
        "deep_reasoning_5w_and_precursors": {
            "synthesized_verdict": deep_reasoning_5w_raw.get("synthesized_verdict", {}),
            "narrative_regime": (deep_reasoning_5w_raw.get("narrative_veracity_and_manipulation") or {}).get("narrative_regime"),
            "mean_veracity_score": (deep_reasoning_5w_raw.get("narrative_veracity_and_manipulation") or {}).get("mean_veracity_score"),
            "flagged_narrative_count": (deep_reasoning_5w_raw.get("narrative_veracity_and_manipulation") or {}).get("flagged_narrative_count"),
            "dominant_precursor": ((deep_reasoning_5w_raw.get("market_implied_event_precursors") or {}).get("dominant_precursor") or {}).get("hypothesis_id"),
            "validated_prediction_summary": deep_reasoning_5w_raw.get("validated_prediction_summary", {}),
        },
        "data_packet_encyclopedia": {
            "summary": enc_sum,
            "by_domain": encyclopedia_raw.get("by_domain", {}),
            "cross_phase_correlations": {
                "kuramoto_order_parameter_R": (encyclopedia_raw.get("cross_phase_correlations") or {}).get("kuramoto_order_parameter_R"),
                "global_phase_regime": (encyclopedia_raw.get("cross_phase_correlations") or {}).get("global_phase_regime"),
                "strongest_in_phase_locks": (encyclopedia_raw.get("cross_phase_correlations") or {}).get("strongest_in_phase_locks", [])[:4],
                "strongest_anti_phase_divergences": (encyclopedia_raw.get("cross_phase_correlations") or {}).get("strongest_anti_phase_divergences", [])[:4],
            },
            "systems_bus_distribution": encyclopedia_raw.get("systems_bus_distribution", {}),
        },
        "sqlite_history_archive_delta": sqlite_archive_counts,
        "metacognition_monitor": self_assess_dict,
        "queen_metacognition_5w": queen_5w,
        "hnc_substrate": {
            "coherence_gamma": round(hnc_gamma, 4),
            "consciousness_psi": round(hnc_psi, 4),
            "symbolic_life_score": round(hnc_sls, 4),
        },
    }
    _write_json_atomic(METACOGNITION_STATE_PATH, meta_payload)
    return {
        "seer_grade": meta_payload["seer"]["grade"],
        "seer_score": round(float(meta_payload["seer"]["unified_score"] or 0.0), 3),
        "runes": meta_payload["seer"]["active_runes"],
        "lyra_grade": meta_payload["lyra"]["grade"],
        "lyra_hz": round(float(meta_payload["lyra"]["emotional_frequency_hz"] or 0.0), 1),
        "quad_passed": bool(meta_payload["quadrumvirate"]["passed"]),
        "tandem_payloads": f"{tandem_summary.get('active_payload_count', 0)}/{tandem_summary.get('total_payload_count', 8)}",
        "temporal_now_coherence": temporal_eta_summary.get("temporal_now_coherence"),
        "session_band": temporal_eta_summary.get("session_band"),
        "emotional_coherence": emotional_summary.get("emotional_coherence"),
        "dominant_emotion": emotional_summary.get("dominant_emotion"),
        "boldness_multiplier": emotional_summary.get("boldness_sizing_multiplier"),
        "wheel_goal_coherence": big_wheel_summary.get("wheel_goal_coherence"),
        "wiki_concepts_mastered": wiki_research_summary.get("total_concepts_mastered"),
        "equity_pressure_mode": equity_pressure_summary.get("dynamic_capability_mode"),
        "total_equity_usd": equity_pressure_summary.get("total_equity_usd"),
        "total_deployable_pressure_usd": equity_pressure_summary.get("total_deployable_pressure_usd"),
        "live_feeds_audited": f"{audit_sum.get('live_feeds', 0)}/{audit_sum.get('total_feeds_audited', 0)}",
        "observer_dominant": f"{observer_collapse_raw.get('dominant_symbol')}:{observer_collapse_raw.get('dominant_action', 'HOLD')}",
        "solar_cme_regime": solar_cme_safe.get("solar_cme_regime"),
        "dominant_angle_5w": (deep_reasoning_5w_raw.get("synthesized_verdict") or {}).get("dominant_angle"),
        "encyclopedia_packets": f"{enc_sum.get('live_data_packets', 0)}/{enc_sum.get('total_data_packets_cataloged', 0)}",
        "kuramoto_phase_R": enc_sum.get("kuramoto_phase_coherence_R"),
        "microstructure_trades": micro_safe.get("live_trades_analyzed", 0),
        "self_coherence": self_assess_dict.get("self_coherence"),
    }


_WV_STAGE_CACHE: dict[str, tuple[float, Any]] = {}


def _run_stage_cached(
    stage_name: str,
    ttl_sec: float,
    fn: Any,
    timings: dict[str, float],
    default: Any,
) -> Any:
    """Run a slow external-HTTP stage with TTL caching while tracking exact elapsed seconds."""
    now = time.time()
    cached = _WV_STAGE_CACHE.get(stage_name)
    if cached is not None and (now - cached[0]) < ttl_sec:
        timings[stage_name] = 0.0
        return cached[1]
    t0 = time.time()
    try:
        res = fn()
        _WV_STAGE_CACHE[stage_name] = (time.time(), res)
        timings[stage_name] = round(time.time() - t0, 3)
        return res
    except Exception as exc:
        timings[stage_name] = round(time.time() - t0, 3)
        if cached is not None:
            return cached[1]
        if isinstance(default, dict):
            out = dict(default)
            out["error"] = str(exc)
            return out
        return default


def run_cycle(corpus_meta: dict[str, Any]) -> dict[str, Any]:
    started = time.time()
    stage_timings: dict[str, float] = {}
    substrate = _run_stage_cached(
        "cosmic_substrate",
        90.0,
        refresh_cosmic_and_planetary_substrate,
        stage_timings,
        {},
    )
    planetary_hub: dict[str, Any] = _run_stage_cached(
        "planetary_hub",
        30.0,
        lambda: __import__(
            "aureon.data_feeds.planetary_substrate_hub",
            fromlist=["sync_planetary_market_substrate"],
        ).sync_planetary_market_substrate(),
        stage_timings,
        {"fresh_venue_count": 0},
    )
    t_mkt = time.time()
    prices, changes = _collect_live_market_map()
    stage_timings["live_market_map"] = round(time.time() - t_mkt, 3)
    macro_news = _run_stage_cached(
        "macro_news",
        90.0,
        lambda: refresh_macro_and_news(prices, changes),
        stage_timings,
        {"macro_risk": "UNKNOWN", "news_headlines": 0},
    )
    geo_news: dict[str, Any] = {}
    climate: dict[str, Any] = {}
    microstructure: dict[str, Any] = {}
    t_geo = time.time()
    try:
        from aureon.data_feeds.global_feed_audit_and_landscape import (
            refresh_climate_and_physical_economy,
            refresh_regional_news_and_geopolitics,
        )

        geo_news = refresh_regional_news_and_geopolitics()
        climate = refresh_climate_and_physical_economy()
        if geo_news.get("truth_status") == "real_observed":
            existing_news = _read_json(WORLD_NEWS_STATE_PATH)
            existing_news.update(
                {
                    "regional_feeds_live": geo_news.get("feeds_live"),
                    "regional_feeds_total": geo_news.get("feeds_total"),
                    "geopolitical_risk_index": geo_news.get("geopolitical_risk_index"),
                    "geopolitical_regime": geo_news.get("geopolitical_regime"),
                    "regions": geo_news.get("regions", {}),
                    "public_entity_mentions": geo_news.get("public_entity_mentions", []),
                }
            )
            _write_json_atomic(WORLD_NEWS_STATE_PATH, existing_news)
    except Exception as exc:
        geo_news = {"error": str(exc)}
    stage_timings["geo_climate"] = round(time.time() - t_geo, 3)

    t_wb = time.time()
    war_band = refresh_war_band_tactical_intel(prices, changes)
    veto = refresh_veto_consensus_mesh()
    knowledge = refresh_knowledge_world_view(corpus_meta)
    whales = refresh_whale_orderbook_sonar()
    stage_timings["warband_veto_whales"] = round(time.time() - t_wb, 3)

    microstructure = _run_stage_cached(
        "microstructure",
        45.0,
        lambda: __import__(
            "aureon.analytics.microstructure_bot_and_collapse_engine",
            fromlist=["refresh_microstructure_bot_radar"],
        ).refresh_microstructure_bot_radar(root=REPO_ROOT, persist=True),
        stage_timings,
        {},
    )
    solar_cme: dict[str, Any] = _run_stage_cached(
        "solar_cme",
        180.0,
        lambda: __import__(
            "aureon.analytics.solar_cme_harmonic_calibrator",
            fromlist=["run_solar_cme_harmonic_calibration"],
        ).run_solar_cme_harmonic_calibration(root=REPO_ROOT, persist=True),
        stage_timings,
        {},
    )
    outer_solar_system: dict[str, Any] = _run_stage_cached(
        "outer_solar_system",
        600.0,
        lambda: __import__(
            "aureon.data_feeds.aureon_outer_solar_system_observatory",
            fromlist=["refresh_outer_solar_system_observatory"],
        ).refresh_outer_solar_system_observatory(root=REPO_ROOT, persist=True, publish_bus=True),
        stage_timings,
        {},
    )
    solar_harmonic_research: dict[str, Any] = _run_stage_cached(
        "solar_harmonic_research",
        600.0,
        lambda: __import__(
            "aureon.harmonic.aureon_solar_system_harmonic_synthesis",
            fromlist=["refresh_solar_system_harmonic_synthesis"],
        ).refresh_solar_system_harmonic_synthesis(root=REPO_ROOT, persist=True, publish_bus=True),
        stage_timings,
        {},
    )
    t_tax = time.time()
    taxonomy_corr_bundle = refresh_taxonomy_correlation_and_probability(prices, changes, solar_cme=solar_cme)
    stage_timings["taxonomy_corr_prob"] = round(time.time() - t_tax, 3)

    t_cog = time.time()
    cognition = refresh_seer_lyra_and_metacognition(
        prices,
        changes,
        taxonomy_corr_bundle=taxonomy_corr_bundle,
        geo_news=geo_news,
        climate=climate,
        microstructure=microstructure,
        solar_cme=solar_cme,
    )
    stage_timings["seer_lyra_metacog"] = round(time.time() - t_cog, 3)

    quantum_quackers_mesh: dict[str, Any] = _run_stage_cached(
        "quantum_quackers_mesh",
        45.0,
        lambda: (
            __import__(
                "aureon.autonomous.quantum_quackers_revival_engine",
                fromlist=["run_quantum_quackers_revival_mesh"],
            )
            .run_quantum_quackers_revival_mesh(root=REPO_ROOT, boot_mode=False)
            .get("summary")
            or {}
        ),
        stage_timings,
        {},
    )

    nexus_earth_codex_mesh: dict[str, Any] = _run_stage_cached(
        "nexus_earth_codex_mesh",
        45.0,
        lambda: (
            __import__(
                "aureon.autonomous.nexus_earth_codex_revival_engine",
                fromlist=["run_nexus_earth_codex_mesh"],
            )
            .run_nexus_earth_codex_mesh(root=REPO_ROOT, boot_mode=False, publish_bus=True)
            .get("summary")
            or {}
        ),
        stage_timings,
        {},
    )

    fluid_wave_forensics: dict[str, Any] = _run_stage_cached(
        "fluid_wave_forensics",
        45.0,
        lambda: (
            __import__(
                "aureon.autonomous.fluid_wave_cycle_forensics_engine",
                fromlist=["run_fluid_wave_cycle_forensics"],
            )
            .run_fluid_wave_cycle_forensics(root=REPO_ROOT, boot_mode=False, publish_bus=True, persist=True)
            .get("summary")
            or {}
        ),
        stage_timings,
        {},
    )

    global_energy_predictions: dict[str, Any] = _run_stage_cached(
        "global_energy_predictions",
        45.0,
        lambda: (
            __import__(
                "aureon.autonomous.global_energy_prediction_engine",
                fromlist=["run_global_energy_prediction_cycle"],
            )
            .run_global_energy_prediction_cycle(root=REPO_ROOT, boot_mode=False, publish_bus=True)
            .get("summary")
            or {}
        ),
        stage_timings,
        {},
    )

    repo_legacy_unification: dict[str, Any] = _run_stage_cached(
        "repo_legacy_unification",
        45.0,
        lambda: (
            __import__(
                "aureon.autonomous.repo_legacy_unification_engine",
                fromlist=["run_repo_legacy_unification"],
            )
            .run_repo_legacy_unification(root=REPO_ROOT, boot_mode=False, publish_bus=True)
            .get("summary")
            or {}
        ),
        stage_timings,
        {},
    )

    t_fc = time.time()
    full_cycle_underwriter: dict[str, Any] = {}
    try:
        from aureon.trading.full_cycle_now_leapfrog_underwriter import run_full_cycle_underwriter

        fc_snap = run_full_cycle_underwriter(state_dir=STATE_DIR, publish_bus=True)
        if isinstance(fc_snap, dict):
            full_cycle_underwriter = dict(fc_snap.get("summary") or {})
    except Exception as exc:
        full_cycle_underwriter = {"error": str(exc)}
    stage_timings["full_cycle_underwriter"] = round(time.time() - t_fc, 3)

    t_sh = time.time()
    shadow_telemetry_summary: dict[str, Any] = {}
    try:
        from aureon.autonomous.shadow_trade_telemetry_engine import run_shadow_trade_telemetry_step

        shadow_telemetry_summary = run_shadow_trade_telemetry_step(root=REPO_ROOT)
    except Exception as exc:
        shadow_telemetry_summary = {"error": str(exc)}
    stage_timings["shadow_trade_telemetry"] = round(time.time() - t_sh, 3)

    parallel_unity_summary: dict[str, Any] = {}
    try:
        psu_path = STATE_DIR / "aureon_parallel_strategy_unity.json"
        psu_stale = (not psu_path.is_file()) or ((time.time() - psu_path.stat().st_mtime) >= 120.0)
        if psu_path.is_file():
            existing_psu = _read_json(psu_path)
            if isinstance(existing_psu.get("summary"), dict):
                parallel_unity_summary = dict(existing_psu["summary"])
        if psu_stale:
            import threading as _psu_threading
            prev_t = globals().get("_PARALLEL_UNITY_THREAD")
            if prev_t is None or not prev_t.is_alive():
                def _bg_parallel_unity() -> None:
                    try:
                        from aureon.trading.parallel_strategy_unity import build_parallel_strategy_unity_snapshot
                        build_parallel_strategy_unity_snapshot(root=REPO_ROOT)
                    except Exception:
                        pass
                t = _psu_threading.Thread(target=_bg_parallel_unity, name="world-view-parallel-unity", daemon=True)
                globals()["_PARALLEL_UNITY_THREAD"] = t
                t.start()
    except Exception as exc:
        parallel_unity_summary = {"error": str(exc)}

    heartbeat = {
        "schema_version": 1,
        "generated_at": _utc_iso(),
        "pid": os.getpid(),
        "live_trading": False,
        "orders_placed": 0,
        "cycle_elapsed_sec": round(time.time() - started, 3),
        "stage_timings_sec": stage_timings,
        "substrate": substrate,
        "planetary_hub": {
            "fresh_venues": planetary_hub.get("fresh_venues", []),
            "fresh_venue_count": planetary_hub.get("fresh_venue_count", 0),
            "unified_instrument_count": planetary_hub.get("unified_instrument_count", 0),
            "global_asset_coverage": planetary_hub.get("global_asset_coverage"),
            "macro_rotation_regime": planetary_hub.get("macro_rotation_regime"),
        },
        "taxonomy_and_correlation": {
            "correlation_regime": (taxonomy_corr_bundle.get("correlation_matrix") or {}).get("correlation_regime"),
            "directional_tradable_count": (taxonomy_corr_bundle.get("taxonomy_summary") or {}).get("directional_tradable_count", 0),
            "stable_peg_pair_count": (taxonomy_corr_bundle.get("taxonomy_summary") or {}).get("stable_peg_pair_count", 0),
            "calibrated_actionable_pairs": (taxonomy_corr_bundle.get("calibrated_probability_matrix") or {}).get("actionable_pairs", 0),
            "global_energy_flow": {
                "total_energy_usd": (taxonomy_corr_bundle.get("energy_flow") or {}).get("total_energy_usd"),
                "global_pressure": (taxonomy_corr_bundle.get("energy_flow") or {}).get("global_pressure"),
                "flow_regime": (taxonomy_corr_bundle.get("energy_flow") or {}).get("flow_regime"),
                "rotation": (taxonomy_corr_bundle.get("energy_flow") or {}).get("rotation"),
            },
            "unified_probability_backtest": {
                "truth_status": (taxonomy_corr_bundle.get("unified_backtest") or {}).get("truth_status"),
                "total_graded": (taxonomy_corr_bundle.get("unified_backtest") or {}).get("total_graded", 0),
                "pending_count": (taxonomy_corr_bundle.get("unified_backtest") or {}).get("pending_count", 0),
                "hit_rate": (taxonomy_corr_bundle.get("unified_backtest") or {}).get("hit_rate"),
                "brier_score": (taxonomy_corr_bundle.get("unified_backtest") or {}).get("brier_score"),
            },
        },
        "macro_news": macro_news,
        "war_band": war_band,
        "veto": veto,
        "knowledge": knowledge,
        "whales": whales,
        "cognition": cognition,
        "parallel_strategy_unity": parallel_unity_summary,
        "quantum_quackers_mesh": quantum_quackers_mesh,
        "nexus_earth_codex_mesh": nexus_earth_codex_mesh,
        "fluid_wave_forensics": fluid_wave_forensics,
        "global_energy_predictions": global_energy_predictions,
        "repo_legacy_unification": repo_legacy_unification,
        "full_cycle_underwriter": full_cycle_underwriter,
        "exchange_energy_playbook": (
            _read_json(STATE_DIR / "aureon_exchange_energy_playbook.json").get("energy_playbook", {})
            if (STATE_DIR / "aureon_exchange_energy_playbook.json").is_file()
            else {}
        ),
        "shadow_trade_telemetry": shadow_telemetry_summary,
        "outer_solar_system_observatory": {
            "truth_status": outer_solar_system.get("truth_status"),
            "bodies_tracked": outer_solar_system.get("bodies_tracked"),
            "bodies_total": outer_solar_system.get("bodies_total"),
            "heliospheric_organism_coherence": outer_solar_system.get("heliospheric_organism_coherence"),
            "sun_ssb_offset_solar_radii": (outer_solar_system.get("barycenter_dynamics") or {}).get(
                "sun_ssb_offset_solar_radii"
            ),
            "outer_giants_kuramoto_R": (outer_solar_system.get("synodic_harmonics") or {}).get(
                "outer_giants_kuramoto_R"
            ),
            "active_outer_aspects": [
                f"{a.get('pair')}:{a.get('aspect')}"
                for a in ((outer_solar_system.get("synodic_harmonics") or {}).get("active_outer_aspects") or [])[:4]
                if isinstance(a, dict)
            ],
            "voyager1_au": ((outer_solar_system.get("bodies") or {}).get("Voyager_1") or {}).get(
                "r_helio_au"
            ),
            "dsn_active_links": (outer_solar_system.get("dsn_telemetry") or {}).get("active_links_count"),
            "hnc_g5_verdict": (outer_solar_system.get("inner_heliosphere_g5") or {}).get("hnc_g5_verdict"),
        },
        "solar_system_harmonic_research": {
            "truth_status": solar_harmonic_research.get("truth_status"),
            "planetary_harmonic_organism_coherence": solar_harmonic_research.get(
                "planetary_harmonic_organism_coherence"
            ),
            "psi_t": (solar_harmonic_research.get("pefc_layer2_coherence_dynamics") or {}).get("psi_t"),
            "purity_P_t": (solar_harmonic_research.get("pefc_layer2_coherence_dynamics") or {}).get(
                "purity_P_t"
            ),
            "phi_bridge_error_ppb": (
                (solar_harmonic_research.get("pefc_layer1_phi_substrate") or {}).get(
                    "phi_squared_bridge"
                )
                or {}
            ).get("error_ppb"),
            "mean_orbital_resonance_precision": (
                (solar_harmonic_research.get("pefc_layer1_phi_substrate") or {}).get(
                    "planetary_cosmic_octave"
                )
                or {}
            ).get("mean_orbital_resonance_precision"),
            "catalog_objects_scored": (
                solar_harmonic_research.get("pefc_layer3_astronomical_forcing") or {}
            ).get("catalog_objects_scored"),
            "dark_comets_on_sentry_count": (
                solar_harmonic_research.get("pefc_layer3_astronomical_forcing") or {}
            ).get("dark_comets_on_sentry_count"),
            "top_harmonic_candidate": (
                (
                    (solar_harmonic_research.get("pefc_layer3_astronomical_forcing") or {}).get(
                        "top_harmonic_candidates"
                    )
                    or [{}]
                )[0]
            ).get("full_name"),
        },
    }
    _write_json_atomic(WORLD_VIEW_HEARTBEAT_PATH, heartbeat)
    return heartbeat


def main() -> int:
    parser = argparse.ArgumentParser(description="Aureon Unified World-View Analytics Daemon")
    parser.add_argument("--once", action="store_true", help="Run one full world-view cycle and exit")
    parser.add_argument("--interval", type=float, default=25.0, help="Seconds between analytics cycles")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    corpus_meta = index_knowledge_corpus_once()
    last_corpus_at = time.time()

    # Pull all Quantum Quackers 12-layer, Nexus-Earth-Codex 10-layer, legacy modules, and dormant state organs online & calibrated on launch
    try:
        from aureon.autonomous.fluid_wave_cycle_forensics_engine import boot_and_calibrate_fluid_wave_forensics
        from aureon.autonomous.global_energy_prediction_engine import boot_and_calibrate_energy_predictions
        from aureon.autonomous.nexus_earth_codex_revival_engine import boot_and_calibrate_nexus_earth_codex
        from aureon.autonomous.quantum_quackers_revival_engine import boot_and_calibrate_quantum_quackers
        from aureon.autonomous.repo_legacy_unification_engine import boot_and_calibrate_repo_legacy_systems

        if args.once:
            boot_and_calibrate_fluid_wave_forensics(root=REPO_ROOT)
            boot_and_calibrate_energy_predictions(root=REPO_ROOT)
            boot_and_calibrate_quantum_quackers(root=REPO_ROOT)
            boot_and_calibrate_nexus_earth_codex(root=REPO_ROOT)
            boot_and_calibrate_repo_legacy_systems(root=REPO_ROOT)
        else:
            import threading as _boot_threading

            def _launch_legacy_boot() -> None:
                try:
                    fw_res = boot_and_calibrate_fluid_wave_forensics(root=REPO_ROOT)
                    fs = fw_res.get("summary") or {}
                    print(
                        f"[WORLD-VIEW:BOOT] fluid-wave forensics calibrated: "
                        f"regime={fs.get('fluid_regime')}(Re={fs.get('crypto_reynolds')}) "
                        f"cymatics={fs.get('cymatic_pattern')} phase={fs.get('live_cycle_phase')} "
                        f"cycles={fs.get('crypto_cycles_mapped')}({fs.get('live_swing_markers_mapped')} markers) "
                        f"shaper={fs.get('dominant_energy_shaper')}({fs.get('dominant_energy_shaper_pct')}%) "
                        f"analog={fs.get('nearest_historical_analog')}",
                        flush=True,
                    )
                except Exception as exc:
                    logger.warning("Launch fluid-wave forensics boot pass skipped: %s", exc)
                try:
                    ep_res = boot_and_calibrate_energy_predictions(root=REPO_ROOT)
                    es = ep_res.get("summary") or {}
                    print(
                        f"[WORLD-VIEW:BOOT] energy-predictions calibrated: "
                        f"graded={es.get('total_graded_predictions_tracked')} "
                        f"pending_ef={es.get('energy_flow_pending')} "
                        f"brier={es.get('raw_brier_score')}->{es.get('recalibrated_brier_score')} "
                        f"reward={es.get('cumulative_reward_score')}",
                        flush=True,
                    )
                except Exception as exc:
                    logger.warning("Launch energy-predictions boot pass skipped: %s", exc)
                try:
                    qq_res = boot_and_calibrate_quantum_quackers(root=REPO_ROOT)
                    qs = qq_res.get("summary") or {}
                    print(
                        f"[WORLD-VIEW:BOOT] quantum-quackers revived: "
                        f"layers={qs.get('layers_online')}/{qs.get('layers_total')} "
                        f"commandos={qs.get('provincial_commandos_online')}/4 "
                        f"prism={qs.get('prism_output_hz')}Hz "
                        f"coherence={qs.get('quackers_coherence')}",
                        flush=True,
                    )
                except Exception as exc:
                    logger.warning("Launch quantum-quackers boot pass skipped: %s", exc)
                try:
                    nx_res = boot_and_calibrate_nexus_earth_codex(root=REPO_ROOT)
                    ns = nx_res.get("summary") or {}
                    print(
                        f"[WORLD-VIEW:BOOT] nexus-earth-codex revived: "
                        f"layers={ns.get('layers_online')}/{ns.get('layers_total')} "
                        f"vv={ns.get('vv_gates_passed')}/{ns.get('vv_gates_total')}({ns.get('vv_verdict')}) "
                        f"10-9-1={ns.get('prime_concordance_10_9_1')} "
                        f"coherence={ns.get('nexus_codex_coherence')}",
                        flush=True,
                    )
                except Exception as exc:
                    logger.warning("Launch nexus-earth-codex boot pass skipped: %s", exc)
                try:
                    res = boot_and_calibrate_repo_legacy_systems(root=REPO_ROOT)
                    s = res.get("summary") or {}
                    print(
                        f"[WORLD-VIEW:BOOT] whole-repo legacy unified: "
                        f"families={s.get('legacy_families_online')}/{s.get('legacy_families_total')} "
                        f"organs={s.get('dormant_organs_revived')}/{s.get('dormant_organs_total')} "
                        f"connectome={s.get('connectome_coverage_pct')}% "
                        f"coherence={s.get('unification_coherence')}",
                        flush=True,
                    )
                except Exception as exc:
                    logger.warning("Launch legacy boot pass skipped: %s", exc)

            _boot_threading.Thread(
                target=_launch_legacy_boot,
                name="world-view-legacy-boot",
                daemon=True,
            ).start()
    except Exception as exc:
        logger.warning("Could not schedule launch legacy boot pass: %s", exc)

    while True:
        if time.time() - last_corpus_at >= 600.0:
            corpus_meta = index_knowledge_corpus_once()
            last_corpus_at = time.time()
        summary = run_cycle(corpus_meta)
        rlu = summary.get("repo_legacy_unification") or {}
        qqm = summary.get("quantum_quackers_mesh") or {}
        nxm = summary.get("nexus_earth_codex_mesh") or {}
        fwm = summary.get("fluid_wave_forensics") or {}
        epm = summary.get("global_energy_predictions") or {}
        print(
            f"[WORLD-VIEW] elapsed={summary['cycle_elapsed_sec']}s "
            f"macro={summary['macro_news']['macro_risk']} "
            f"news={summary['macro_news']['news_headlines']} "
            f"warband={summary['war_band']['approved']}/{summary['war_band']['target_count']} "
            f"veto_clear={not summary['veto']['hard_veto_active']} "
            f"knowledge_pulse={summary['knowledge']['knowledge_pulse']} "
            f"whales={summary['whales']['profiled']} "
            f"seer={summary['cognition']['seer_grade']}({summary['cognition']['seer_score']},runes={summary['cognition']['runes']}) "
            f"lyra={summary['cognition']['lyra_grade']}({summary['cognition']['lyra_hz']}Hz) "
            f"quackers={qqm.get('layers_online', 0)}/{qqm.get('layers_total', 12)} "
            f"nexus_codex={nxm.get('layers_online', 0)}/{nxm.get('layers_total', 10)} "
            f"fwf=Re:{fwm.get('crypto_reynolds', '?')}/{fwm.get('cymatic_pattern', '?')}/{fwm.get('dominant_energy_shaper', '?')} "
            f"epred=brier:{epm.get('recalibrated_brier_score', '?')}(rew:{epm.get('cumulative_reward_score', 0)}) "
            f"legacy={rlu.get('legacy_families_online', 0)}/{rlu.get('legacy_families_total', 20)} "
            f"metacog={summary['cognition']['self_coherence']}",
            flush=True,
        )
        if args.once:
            return 0
        time.sleep(max(5.0, float(args.interval)))


if __name__ == "__main__":
    raise SystemExit(main())
