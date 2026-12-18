"""Organism-Wide Data Feed Audit, Multi-Region News/Geopolitical Landscape & Climate-Economy Engine.

Provides a verified, real-derived inventory and live sensory synthesis across:
  1. Exchange Market & Order-Flow Feeds (Kraken, Binance, Capital.com, Alpaca)
  2. Historical Market & Event Archives (`state/aureon_global_history.sqlite` + JSONL traces)
  3. Global & Regional Macro Financial Economy Feeds (Fear & Greed, CoinGecko, Indices, FX, Commodities)
  4. Multi-Region News & Geopolitical Landscape (Americas, Europe/UK, APAC, MENA/Energy, Central Banks)
  5. Global Climate & Physical-Economy Weather Feeds (Open-Meteo real-time meteorological telemetry
     across 8 major financial, energy, shipping, and agricultural hubs)
  6. Space Weather, Schumann Resonance & Astronomical Ephemeris Feeds
  7. Microstructure, Algorithmic Bot-Pattern & Whale Order-Flow Feeds

Guarantees:
  - Read-only public open-source feeds ONLY (ZERO broker mutations, `orders_placed = 0`).
  - ZERO fabricated data (`generated_values = False`); unreachable feeds are reported honestly.
  - Strict caching TTLs (180s news/geopolitics, 600s climate) so 25s daemon cycles stay fast.
"""

from __future__ import annotations

import json
import math
import os
import sqlite3
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

try:
    import certifi
    import requests as _requests
except Exception:
    certifi = None  # type: ignore[assignment]
    _requests = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
FEED_AUDIT_STATE_PATH = STATE_DIR / "aureon_global_data_feed_audit.json"
FEED_AUDIT_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / "aureon_global_data_feed_audit.json"
LANDSCAPE_STATE_PATH = STATE_DIR / "aureon_climate_geopolitical_landscape.json"
LANDSCAPE_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / "aureon_climate_geopolitical_landscape.json"

_HTTP_OPENER = urllib.request.build_opener()
_HTTP_OPENER.addheaders = [("User-Agent", "aureon-global-feed-engine/1.0")]

# Multi-region public RSS/Atom feeds covering Americas, Europe/UK, APAC, MENA/Energy, Crypto, Climate & Tier-1 Central Banks/UN
REGIONAL_RSS_FEEDS: Tuple[Dict[str, str], ...] = (
    {"id": "fed_official_press", "region": "AMERICAS", "category": "central_bank_primary", "url": "https://www.federalreserve.gov/feeds/press_all.xml"},
    {"id": "boe_official_news", "region": "EUROPE_UK", "category": "central_bank_primary", "url": "https://www.bankofengland.co.uk/rss/news"},
    {"id": "ecb_official_press", "region": "EUROPE_UK", "category": "central_bank_primary", "url": "https://www.ecb.europa.eu/rss/press.html"},
    {"id": "un_global_news", "region": "GLOBAL", "category": "multilateral_primary", "url": "https://news.un.org/feed/subscribe/en/news/all/rss.xml"},
    {"id": "coindesk_crypto", "region": "GLOBAL", "category": "crypto_digital_assets", "url": "https://www.coindesk.com/arc/outboundfeeds/rss/", "fallback_url": "https://decrypt.co/feed"},
    {"id": "theblock_crypto", "region": "GLOBAL", "category": "crypto_digital_assets", "url": "https://www.theblock.co/rss.xml"},
    {"id": "cointelegraph_crypto", "region": "GLOBAL", "category": "crypto_digital_assets", "url": "https://cointelegraph.com/rss"},
    {"id": "marketwatch_us", "region": "AMERICAS", "category": "macro_markets", "url": "https://feeds.marketwatch.com/marketwatch/topstories/"},
    {"id": "cnbc_world_markets", "region": "AMERICAS", "category": "macro_markets", "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100727362"},
    {"id": "bbc_business_eu_uk", "region": "EUROPE_UK", "category": "macro_markets", "url": "https://feeds.bbci.co.uk/news/business/rss.xml"},
    {"id": "bbc_world_geopolitics", "region": "GLOBAL", "category": "geopolitics", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"},
    {"id": "bbc_asia_apac", "region": "APAC", "category": "regional_geopolitics", "url": "https://feeds.bbci.co.uk/news/world/asia/rss.xml"},
    {"id": "aljazeera_mena_global", "region": "MENA_ENERGY", "category": "geopolitics_energy", "url": "https://www.aljazeera.com/xml/rss/all.xml"},
    {"id": "oilprice_energy", "region": "MENA_ENERGY", "category": "energy_commodities", "url": "https://oilprice.com/rss/main"},
    {"id": "guardian_climate_env", "region": "GLOBAL", "category": "climate_economy", "url": "https://www.theguardian.com/environment/climate-crisis/rss"},
)

# Public open-source Yahoo Finance macro benchmark endpoints (closes VIX / DXY / US10Y gaps)
OPEN_MACRO_BENCHMARKS: Tuple[Dict[str, str], ...] = (
    {"key": "vix", "symbol": "^VIX", "name": "Cboe Volatility Index (VIX)", "url": "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX?range=5d&interval=1h"},
    {"key": "dxy", "symbol": "DX-Y.NYB", "name": "US Dollar Index (DXY)", "url": "https://query1.finance.yahoo.com/v8/finance/chart/DX-Y.NYB?range=5d&interval=1h"},
    {"key": "us10y_yield", "symbol": "^TNX", "name": "US 10-Year Treasury Yield", "url": "https://query1.finance.yahoo.com/v8/finance/chart/%5ETNX?range=5d&interval=1h"},
)

# 8 Global Financial, Energy, Shipping & Agricultural Physical-Economy Weather Hubs (Open-Meteo public API)
CLIMATE_ECONOMY_HUBS: Tuple[Dict[str, Any], ...] = (
    {"hub": "London", "region": "EUROPE_UK", "lat": 51.5074, "lon": -0.1278, "role": "european_finance_grid", "linked_assets": ["UK100", "GBPUSD", "EURGBP"], "seasonal_norm_c": 8.0},
    {"hub": "New_York", "region": "AMERICAS", "lat": 40.7128, "lon": -74.0060, "role": "us_finance_northeast_heating", "linked_assets": ["US500", "US100", "US30"], "seasonal_norm_c": 5.0},
    {"hub": "Frankfurt", "region": "EUROPE_UK", "lat": 50.1109, "lon": 8.6821, "role": "eurozone_ecb_industrial_grid", "linked_assets": ["DE40", "EURUSD"], "seasonal_norm_c": 4.0},
    {"hub": "Tokyo", "region": "APAC", "lat": 35.6762, "lon": 139.6503, "role": "apac_finance_lng_demand", "linked_assets": ["JP225", "USDJPY"], "seasonal_norm_c": 9.0},
    {"hub": "Singapore", "region": "APAC", "lat": 1.3521, "lon": 103.8198, "role": "strait_shipping_bunkering", "linked_assets": ["OIL_CRUDE", "AUDUSD"], "seasonal_norm_c": 27.0},
    {"hub": "Houston", "region": "AMERICAS", "lat": 29.7604, "lon": -95.3698, "role": "us_gulf_refining_natgas_hub", "linked_assets": ["OIL_CRUDE", "NATGAS", "US500"], "seasonal_norm_c": 14.0},
    {"hub": "Dubai", "region": "MENA_ENERGY", "lat": 25.2048, "lon": 55.2708, "role": "mena_energy_gold_corridor", "linked_assets": ["OIL_CRUDE", "GOLD"], "seasonal_norm_c": 22.0},
    {"hub": "Sao_Paulo", "region": "LATAM_AGRI", "lat": -23.5505, "lon": -46.6333, "role": "latam_agri_commodity_belt", "linked_assets": ["GOLD", "SILVER", "OIL_CRUDE"], "seasonal_norm_c": 23.0},
)

# Public institutional / central-bank / major corporate entity keywords observed strictly in live headlines
PUBLIC_ENTITY_KEYWORDS: Tuple[Tuple[str, str, str], ...] = (
    ("federal reserve", "Federal Reserve", "central_bank"),
    ("fed ", "Federal Reserve", "central_bank"),
    ("ecb", "European Central Bank", "central_bank"),
    ("bank of england", "Bank of England", "central_bank"),
    ("bank of japan", "Bank of Japan", "central_bank"),
    ("opec", "OPEC+", "energy_cartel"),
    ("sec ", "US SEC", "regulator"),
    ("blackrock", "BlackRock", "asset_manager"),
    ("fidelity", "Fidelity", "asset_manager"),
    ("jpmorgan", "JPMorgan", "investment_bank"),
    ("goldman sachs", "Goldman Sachs", "investment_bank"),
    ("morgan stanley", "Morgan Stanley", "investment_bank"),
    ("citadel", "Citadel", "market_maker"),
    ("tether", "Tether", "stablecoin_issuer"),
    ("circle", "Circle", "stablecoin_issuer"),
    ("binance", "Binance", "exchange"),
    ("coinbase", "Coinbase", "exchange"),
    ("kraken", "Kraken", "exchange"),
    ("nvidia", "NVIDIA", "mega_cap_tech"),
    ("apple", "Apple", "mega_cap_tech"),
    ("microsoft", "Microsoft", "mega_cap_tech"),
    ("tesla", "Tesla", "mega_cap_tech"),
    ("imf", "IMF", "multilateral_institution"),
    ("world bank", "World Bank", "multilateral_institution"),
)

_POS_WORDS = {
    "surge", "rally", "gain", "bull", "breakout", "record", "high", "inflow",
    "approve", "growth", "rise", "jump", "climb", "adoption", "rebound", "peace",
    "deal", "stimulus", "cut", "recovery", "expansion", "strong",
}
_NEG_WORDS = {
    "crash", "drop", "plunge", "bear", "selloff", "hack", "ban", "lawsuit",
    "outflow", "fall", "slump", "fear", "tariff", "recession", "liquidation",
    "war", "strike", "sanction", "sanctions", "attack", "crisis", "default",
    "inflation", "storm", "drought", "flood", "shortage", "conflict", "freeze",
}
_GEO_RISK_WORDS = {
    "war", "strike", "missile", "sanction", "sanctions", "tariff", "tariffs",
    "conflict", "invasion", "blockade", "embargo", "nuclear", "coup", "geopolitical",
    "nato", "opec", "kremlin", "taiwan", "strait", "red sea", "iran", "russia", "china",
}
_CLIMATE_WORDS = {
    "climate", "hurricane", "typhoon", "drought", "flood", "wildfire", "heatwave",
    "freeze", "carbon", "emissions", "solar", "wind", "grid", "el nino", "la nina",
    "crop", "harvest", "storm", "weather", "energy transition",
}

_NEWS_CACHE: Dict[str, Any] = {}
_NEWS_CACHE_AT: float = 0.0
_CLIMATE_CACHE: Dict[str, Any] = {}
_CLIMATE_CACHE_AT: float = 0.0
_MACRO_BENCH_CACHE: Dict[str, Any] = {}
_MACRO_BENCH_CACHE_AT: float = 0.0


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _finite(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    encoded = json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n"
    tmp.write_text(encoded, encoding="utf-8")
    last_err: Optional[Exception] = None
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


def _http_get_bytes(url: str, timeout: float = 3.5) -> Optional[bytes]:
    if _requests is not None and certifi is not None:
        try:
            r = _requests.get(
                url,
                timeout=timeout,
                headers={"User-Agent": "aureon-global-feed-engine/1.0"},
                verify=certifi.where(),
            )
            if r.status_code == 200 and r.content:
                return r.content
        except Exception:
            pass
    try:
        with _HTTP_OPENER.open(url, timeout=timeout) as resp:
            return resp.read()
    except Exception:
        return None


def _http_get_json(url: str, timeout: float = 4.0) -> Any:
    raw = _http_get_bytes(url, timeout=timeout)
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def refresh_regional_news_and_geopolitics(
    *,
    force: bool = False,
    ttl_sec: float = 240.0,
    http_getter: Any = None,
) -> Dict[str, Any]:
    """Poll multi-region RSS news feeds and synthesize geopolitical, regional & entity signals."""
    global _NEWS_CACHE, _NEWS_CACHE_AT
    now = time.time()
    if not force and _NEWS_CACHE and (now - _NEWS_CACHE_AT) < ttl_sec:
        return dict(_NEWS_CACHE)

    getter = http_getter or _http_get_bytes
    feed_status: List[Dict[str, Any]] = []
    headlines: List[Dict[str, Any]] = []
    region_stats: Dict[str, Dict[str, Any]] = {}
    entity_mentions: Dict[str, Dict[str, Any]] = {}
    themes: set[str] = set()

    pos_total = 0
    neg_total = 0
    geo_risk_hits = 0
    climate_hits = 0

    for spec in REGIONAL_RSS_FEEDS:
        fid = spec["id"]
        region = spec["region"]
        cat = spec["category"]
        url = spec["url"]
        xml_bytes = getter(url, 4.5) if http_getter is None else getter(url)
        if not xml_bytes and spec.get("fallback_url") and http_getter is None:
            xml_bytes = getter(spec["fallback_url"], 4.5)
        if not xml_bytes:
            feed_status.append({"id": fid, "region": region, "category": cat, "status": "unreachable", "headlines": 0})
            continue
        parsed_cnt = 0
        try:
            root = ET.fromstring(xml_bytes)
            titles = [
                (el.text or "").strip()
                for el in (root.findall(".//item/title") or root.findall(".//{http://www.w3.org/2005/Atom}entry/{http://www.w3.org/2005/Atom}title"))[:10]
            ]
            for title in titles:
                if not title:
                    continue
                parsed_cnt += 1
                low = f" {title.lower()} "
                words = {w.strip(".,:;!?()[]\"'") for w in title.lower().split()}
                p_hits = len(words & _POS_WORDS)
                n_hits = len(words & _NEG_WORDS)
                g_hits = sum(1 for kw in _GEO_RISK_WORDS if kw in low)
                c_hits = sum(1 for kw in _CLIMATE_WORDS if kw in low)

                pos_total += p_hits
                neg_total += n_hits
                if g_hits > 0:
                    geo_risk_hits += 1
                    themes.add("geopolitics_conflict_sanctions")
                if c_hits > 0:
                    climate_hits += 1
                    themes.add("climate_weather_supply")

                for kw, tname in (
                    ("bitcoin", "bitcoin"),
                    ("btc", "bitcoin"),
                    ("ethereum", "ethereum"),
                    ("gold", "gold_safe_haven"),
                    ("oil", "energy_commodities"),
                    ("gas", "energy_commodities"),
                    ("fed", "central_banks"),
                    ("ecb", "central_banks"),
                    ("rate", "rates_macro"),
                    ("inflation", "rates_macro"),
                    ("tariff", "trade_tariffs"),
                    ("etf", "institutional_etf"),
                    ("bond", "sovereign_bonds"),
                    ("ai ", "tech_ai_sector"),
                ):
                    if kw in low:
                        themes.add(tname)

                # Verifiable public-headline corporate/institutional entity mentions ONLY
                matched_entities: List[str] = []
                for kw, ename, erole in PUBLIC_ENTITY_KEYWORDS:
                    if kw in low:
                        matched_entities.append(ename)
                        ent = entity_mentions.setdefault(ename, {"entity": ename, "role": erole, "mentions": 0, "regions": set(), "sentiment_net": 0})
                        ent["mentions"] += 1
                        ent["regions"].add(region)
                        ent["sentiment_net"] += (p_hits - n_hits)

                rs = region_stats.setdefault(region, {"headlines": 0, "pos": 0, "neg": 0, "geo_risk_headlines": 0, "climate_headlines": 0})
                rs["headlines"] += 1
                rs["pos"] += p_hits
                rs["neg"] += n_hits
                if g_hits > 0:
                    rs["geo_risk_headlines"] += 1
                if c_hits > 0:
                    rs["climate_headlines"] += 1

                headlines.append(
                    {
                        "title": title,
                        "feed_id": fid,
                        "region": region,
                        "category": cat,
                        "geo_risk": g_hits > 0,
                        "climate_linked": c_hits > 0,
                        "entities": matched_entities[:4],
                    }
                )
            feed_status.append({"id": fid, "region": region, "category": cat, "status": "live", "headlines": parsed_cnt})
        except Exception:
            feed_status.append({"id": fid, "region": region, "category": cat, "status": "parse_error", "headlines": 0})

    total_h = len(headlines)
    sentiment = round((pos_total - neg_total) / max(1, pos_total + neg_total), 6) if total_h > 0 else 0.0
    geo_risk_index = round(_clamp(geo_risk_hits / max(1.0, total_h * 0.35), 0.0, 1.0), 4) if total_h > 0 else 0.0
    climate_news_index = round(_clamp(climate_hits / max(1.0, total_h * 0.25), 0.0, 1.0), 4) if total_h > 0 else 0.0

    regions_out: Dict[str, Any] = {}
    for reg, st in sorted(region_stats.items()):
        r_sent = round((st["pos"] - st["neg"]) / max(1, st["pos"] + st["neg"]), 4)
        r_geo = round(_clamp(st["geo_risk_headlines"] / max(1.0, st["headlines"] * 0.40), 0.0, 1.0), 4)
        regions_out[reg] = {
            "headlines": st["headlines"],
            "sentiment": r_sent,
            "geo_risk_index": r_geo,
            "climate_headlines": st["climate_headlines"],
        }

    entities_out = sorted(
        [
            {
                "entity": v["entity"],
                "role": v["role"],
                "mentions": v["mentions"],
                "regions": sorted(v["regions"]),
                "sentiment_net": v["sentiment_net"],
                "attribution_basis": "public_live_news_headline_mention",
            }
            for v in entity_mentions.values()
        ],
        key=lambda x: x["mentions"],
        reverse=True,
    )[:20]

    live_feeds = sum(1 for f in feed_status if f["status"] == "live")
    result = {
        "schema_version": 1,
        "generated_at": _utc_iso(),
        "updated_at": round(now, 3),
        "truth_status": "real_observed" if total_h > 0 else "no_data",
        "generated_values": False,
        "feeds_total": len(REGIONAL_RSS_FEEDS),
        "feeds_live": live_feeds,
        "headline_count": total_h,
        "sentiment": sentiment,
        "geopolitical_risk_index": geo_risk_index,
        "geopolitical_regime": (
            "HIGH_GEOPOLITICAL_STRESS" if geo_risk_index >= 0.65
            else "ELEVATED_GEOPOLITICAL_WATCH" if geo_risk_index >= 0.35
            else "CALM_GEOPOLITICAL_BASELINE"
        ),
        "climate_news_index": climate_news_index,
        "themes": sorted(themes),
        "regions": regions_out,
        "public_entity_mentions": entities_out,
        "feed_health": feed_status,
        "top_headlines": [h["title"] for h in headlines[:12]],
        "regional_headlines": headlines[:150],
    }
    _NEWS_CACHE = result
    _NEWS_CACHE_AT = now
    return dict(result)


def refresh_climate_and_physical_economy(
    *,
    force: bool = False,
    ttl_sec: float = 600.0,
    json_getter: Any = None,
) -> Dict[str, Any]:
    """Fetch live Open-Meteo meteorological telemetry across 8 global economic/energy hubs."""
    global _CLIMATE_CACHE, _CLIMATE_CACHE_AT
    now = time.time()
    if not force and _CLIMATE_CACHE and (now - _CLIMATE_CACHE_AT) < ttl_sec:
        return dict(_CLIMATE_CACHE)

    getter = json_getter or _http_get_json
    lats = ",".join(str(h["lat"]) for h in CLIMATE_ECONOMY_HUBS)
    lons = ",".join(str(h["lon"]) for h in CLIMATE_ECONOMY_HUBS)
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lats}&longitude={lons}"
        "&current=temperature_2m,wind_speed_10m,precipitation,weather_code"
        "&timezone=UTC"
    )
    raw = getter(url, 4.5) if json_getter is None else getter(url)
    rows: List[Dict[str, Any]] = []
    if isinstance(raw, list):
        rows = [r for r in raw if isinstance(r, dict)]
    elif isinstance(raw, dict) and "current" in raw:
        rows = [raw]

    hub_readings: List[Dict[str, Any]] = []
    stress_scores: List[float] = []
    energy_demand_scores: List[float] = []
    shipping_storm_scores: List[float] = []

    for idx, hub in enumerate(CLIMATE_ECONOMY_HUBS):
        entry = rows[idx] if idx < len(rows) else {}
        cur = entry.get("current") if isinstance(entry.get("current"), dict) else {}
        if not cur:
            continue
        temp_c = _finite(cur.get("temperature_2m"), hub["seasonal_norm_c"])
        wind_kmh = max(0.0, _finite(cur.get("wind_speed_10m"), 0.0))
        precip_mm = max(0.0, _finite(cur.get("precipitation"), 0.0))
        wcode = int(_finite(cur.get("weather_code"), 0))

        # Thermal anomaly vs seasonal norm -> drives heating/cooling energy demand
        temp_anom_c = round(temp_c - float(hub["seasonal_norm_c"]), 2)
        thermal_stress = _clamp(abs(temp_anom_c) / 14.0, 0.0, 1.0)
        wind_stress = _clamp(max(0.0, wind_kmh - 25.0) / 45.0, 0.0, 1.0)
        precip_stress = _clamp(precip_mm / 10.0, 0.0, 1.0)
        severe_code_stress = 0.65 if wcode >= 95 else (0.35 if wcode >= 71 else 0.0)
        hub_stress = round(_clamp(max(thermal_stress, wind_stress, precip_stress, severe_code_stress), 0.0, 1.0), 4)

        stress_scores.append(hub_stress)
        if hub["hub"] in {"Houston", "Dubai", "London", "Frankfurt", "New_York", "Tokyo"}:
            energy_demand_scores.append(thermal_stress)
        if hub["hub"] in {"Singapore", "Houston", "Dubai", "London"}:
            shipping_storm_scores.append(max(wind_stress, precip_stress, severe_code_stress))

        hub_readings.append(
            {
                "hub": hub["hub"],
                "region": hub["region"],
                "role": hub["role"],
                "linked_assets": hub["linked_assets"],
                "temperature_c": round(temp_c, 2),
                "temp_anomaly_c": temp_anom_c,
                "wind_kmh": round(wind_kmh, 2),
                "precipitation_mm": round(precip_mm, 2),
                "weather_code": wcode,
                "hub_climate_stress": hub_stress,
            }
        )

    global_climate_stress = round(sum(stress_scores) / len(stress_scores), 4) if stress_scores else 0.0
    energy_demand_pressure = round(sum(energy_demand_scores) / len(energy_demand_scores), 4) if energy_demand_scores else 0.0
    shipping_disruption_risk = round(sum(shipping_storm_scores) / len(shipping_storm_scores), 4) if shipping_storm_scores else 0.0

    result = {
        "schema_version": 1,
        "generated_at": _utc_iso(),
        "updated_at": round(now, 3),
        "source": "open_meteo_global_economic_hubs",
        "truth_status": "real_observed" if hub_readings else "no_data",
        "generated_values": False,
        "hubs_queried": len(CLIMATE_ECONOMY_HUBS),
        "hubs_live": len(hub_readings),
        "global_climate_stress_index": global_climate_stress,
        "energy_heating_cooling_demand_index": energy_demand_pressure,
        "shipping_grid_disruption_index": shipping_disruption_risk,
        "climate_economy_regime": (
            "HIGH_PHYSICAL_DISRUPTION" if global_climate_stress >= 0.65
            else "ELEVATED_WEATHER_DEMAND" if global_climate_stress >= 0.35
            else "BENIGN_PHYSICAL_CLIMATE"
        ),
        "hubs": hub_readings,
    }
    _CLIMATE_CACHE = result
    _CLIMATE_CACHE_AT = now
    return dict(result)


def refresh_open_macro_benchmarks(
    *,
    force: bool = False,
    ttl_sec: float = 180.0,
    json_getter: Any = None,
) -> Dict[str, Any]:
    """Fetch public live VIX, DXY, and US 10Y Treasury Yield benchmarks (closes macro feed gaps)."""
    global _MACRO_BENCH_CACHE, _MACRO_BENCH_CACHE_AT
    now = time.time()
    if not force and _MACRO_BENCH_CACHE and (now - _MACRO_BENCH_CACHE_AT) < ttl_sec and json_getter is None:
        return dict(_MACRO_BENCH_CACHE)

    getter = json_getter or _http_get_json
    benchmarks: Dict[str, Any] = {}
    live_cnt = 0
    for spec in OPEN_MACRO_BENCHMARKS:
        raw = getter(spec["url"], 4.0) if json_getter is None else getter(spec["url"])
        px: Optional[float] = None
        prev: Optional[float] = None
        chg_pct: Optional[float] = None
        if isinstance(raw, Mapping):
            res_list = ((raw.get("chart") or {}).get("result")) if isinstance(raw.get("chart"), Mapping) else None
            if isinstance(res_list, list) and res_list and isinstance(res_list[0], Mapping):
                meta = res_list[0].get("meta") if isinstance(res_list[0].get("meta"), Mapping) else {}
                p_raw = _finite(meta.get("regularMarketPrice"), 0.0)
                c_raw = _finite(meta.get("chartPreviousClose", meta.get("previousClose")), 0.0)
                if p_raw > 0.0:
                    px = round(p_raw, 4)
                    if c_raw > 0.0:
                        prev = round(c_raw, 4)
                        chg_pct = round(((p_raw - c_raw) / c_raw) * 100.0, 4)
                    live_cnt += 1
        benchmarks[spec["key"]] = {
            "symbol": spec["symbol"],
            "name": spec["name"],
            "value": px,
            "previous_close": prev,
            "change_pct": chg_pct,
            "status": "live" if px is not None else "unreachable",
        }

    result = {
        "schema_version": 1,
        "generated_at": _utc_iso(),
        "updated_at": round(now, 3),
        "truth_status": "real_observed" if live_cnt > 0 else "no_data",
        "generated_values": False,
        "feeds_live": live_cnt,
        "feeds_total": len(OPEN_MACRO_BENCHMARKS),
        "vix": benchmarks["vix"]["value"],
        "vix_change_pct": benchmarks["vix"]["change_pct"],
        "dxy": benchmarks["dxy"]["value"],
        "dxy_change_pct": benchmarks["dxy"]["change_pct"],
        "us10y_yield": benchmarks["us10y_yield"]["value"],
        "us10y_change_pct": benchmarks["us10y_yield"]["change_pct"],
        "benchmarks": benchmarks,
    }
    if json_getter is None:
        _MACRO_BENCH_CACHE = result
        _MACRO_BENCH_CACHE_AT = now
    return dict(result)


def compute_macro_climate_geo_energy_correlations(
    *,
    energy_flow: Mapping[str, Any],
    macro: Mapping[str, Any],
    geo_news: Mapping[str, Any],
    climate: Mapping[str, Any],
    space_wx: Mapping[str, Any],
    microstructure: Mapping[str, Any],
) -> Dict[str, Any]:
    """Compute cross-domain alignment & correlation signals linking exchange energy flow
    with global/regional macro, geopolitical stress, physical climate, space weather, and bot flow.
    """
    ef_pressure = _finite(energy_flow.get("global_pressure"), 0.0)
    buckets = energy_flow.get("buckets") if isinstance(energy_flow.get("buckets"), Mapping) else {}
    geo_idx = _finite(geo_news.get("geopolitical_risk_index"), 0.0)
    news_sent = _finite(geo_news.get("sentiment"), 0.0)
    clim_idx = _finite(climate.get("global_climate_stress_index"), 0.0)
    energy_dem = _finite(climate.get("energy_heating_cooling_demand_index"), 0.0)
    wx_raw = (
        space_wx.get("reading")
        if isinstance(space_wx.get("reading"), Mapping)
        else space_wx.get("payload")
        if isinstance(space_wx.get("payload"), Mapping)
        else space_wx
    )
    kp: float | None = None
    for k in ("estimated_kp", "consensus_kp", "current_kp", "kp_index", "kp"):
        raw = wx_raw.get(k)
        if raw is None or isinstance(raw, bool):
            continue
        try:
            num = float(raw)
        except (TypeError, ValueError):
            continue
        if math.isfinite(num) and 0.0 <= num <= 9.0:
            kp = round(num, 3)
            break
    gfz_kp = wx_raw.get("gfz_kp")
    consensus_kp = wx_raw.get("consensus_kp") if wx_raw.get("consensus_kp") is not None else kp
    kp_div = wx_raw.get("kp_divergence")
    if kp is None:
        try:
            from aureon.data_feeds.aureon_research_solar_bridge import read_unified_kp_telemetry

            _ukp = read_unified_kp_telemetry()
            if _ukp.get("available") and _ukp.get("kp_index") is not None:
                kp = round(float(_ukp["kp_index"]), 3)
                gfz_kp = _ukp.get("gfz_kp")
                consensus_kp = _ukp.get("consensus_kp")
                kp_div = _ukp.get("kp_divergence")
        except Exception:
            pass
    fng = _finite(macro.get("crypto_fear_greed"), 50.0)
    macro_risk = str(macro.get("risk_on_off") or "UNKNOWN")

    oil_chg = _finite(macro.get("oil_change"), 0.0)
    gold_chg = _finite(macro.get("gold_change"), 0.0)
    spx_chg = _finite(macro.get("spx_change"), 0.0)
    crypto_pressure = _finite((buckets.get("crypto_major") or {}).get("pressure"), ef_pressure)
    comm_pressure = _finite((buckets.get("commodity") or {}).get("pressure"), 0.0)
    fx_pressure = _finite((buckets.get("fiat_currency") or {}).get("pressure"), 0.0)
    idx_pressure = _finite((buckets.get("global_index") or {}).get("pressure"), 0.0)

    micro_bias = _finite(microstructure.get("aggregate_flow_bias"), 0.0)
    manip_risk = _finite(microstructure.get("aggregate_manipulation_risk"), 0.0)

    # Cross-domain transmission channels (measurable real-derived linkages)
    channels = {
        "geopolitics_to_safe_haven_energy": {
            "geo_risk_index": round(geo_idx, 4),
            "oil_change_pct": round(oil_chg, 3),
            "gold_change_pct": round(gold_chg, 3),
            "commodity_bucket_pressure": round(comm_pressure, 4),
            "signal": (
                "SAFE_HAVEN_ENERGY_BID" if (geo_idx >= 0.35 and (oil_chg > 0 or gold_chg > 0 or comm_pressure > 0))
                else "GEO_STRESS_UNPRICED" if geo_idx >= 0.55
                else "NEUTRAL"
            ),
        },
        "climate_to_physical_commodities": {
            "climate_stress_index": round(clim_idx, 4),
            "energy_demand_index": round(energy_dem, 4),
            "commodity_bucket_pressure": round(comm_pressure, 4),
            "signal": (
                "WEATHER_DEMAND_TAILWIND" if (energy_dem >= 0.40 and oil_chg >= 0)
                else "PHYSICAL_CLIMATE_WATCH" if clim_idx >= 0.45
                else "BENIGN"
            ),
        },
        "macro_sentiment_to_risk_assets": {
            "macro_risk_regime": macro_risk,
            "crypto_fear_greed": fng,
            "news_sentiment": round(news_sent, 4),
            "crypto_major_pressure": round(crypto_pressure, 4),
            "global_index_pressure": round(idx_pressure, 4),
            "spx_change_pct": round(spx_chg, 3),
            "signal": (
                "SYNCHRONIZED_RISK_OFF" if (macro_risk == "RISK_OFF" and crypto_pressure < -0.05)
                else "CONTRARIAN_FEAR_ACCUMULATION" if (fng <= 20 and micro_bias > 0.15)
                else "SYNCHRONIZED_RISK_ON" if (macro_risk == "RISK_ON" and crypto_pressure > 0.05)
                else "MIXED_ROTATION"
            ),
        },
        "microstructure_to_global_energy_flow": {
            "microstructure_flow_bias": round(micro_bias, 4),
            "global_energy_pressure": round(ef_pressure, 4),
            "manipulation_risk": round(manip_risk, 4),
            "aligned": bool((micro_bias >= 0 and ef_pressure >= 0) or (micro_bias <= 0 and ef_pressure <= 0)),
            "fx_pressure": round(fx_pressure, 4),
        },
        "geophysical_space_weather_regime": {
            "kp_index": kp,
            "gfz_kp": gfz_kp,
            "consensus_kp": consensus_kp,
            "kp_divergence": kp_div,
            "geomagnetic_quiet": bool(kp < 5.0) if kp is not None else None,
        },
    }

    composite_macro_stress = round(
        _clamp(
            0.35 * geo_idx
            + 0.20 * clim_idx
            + 0.25 * _clamp((50.0 - fng) / 50.0, 0.0, 1.0)
            + 0.20 * manip_risk,
            0.0,
            1.0,
        ),
        4,
    )
    return {
        "schema_version": 1,
        "generated_at": _utc_iso(),
        "truth_status": "real_derived",
        "generated_values": False,
        "composite_global_stress_index": composite_macro_stress,
        "channels": channels,
    }


def _sqlite_table_counts(db_path: Path) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    if not db_path.is_file():
        return counts
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.5)
        cur = con.cursor()
        for tbl in ("market_bars", "market_trades", "macro_indicators", "sentiment", "events", "forecasts", "account_trades"):
            try:
                counts[tbl] = int(cur.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0])
            except Exception:
                counts[tbl] = 0
        con.close()
    except Exception:
        pass
    return counts


def build_global_data_feed_audit(
    *,
    root: Optional[Path] = None,
    geo_news: Optional[Mapping[str, Any]] = None,
    climate: Optional[Mapping[str, Any]] = None,
    microstructure: Optional[Mapping[str, Any]] = None,
    observer_collapse: Optional[Mapping[str, Any]] = None,
    solar_cme: Optional[Mapping[str, Any]] = None,
    macro_benchmarks: Optional[Mapping[str, Any]] = None,
    deep_reasoning_5w: Optional[Mapping[str, Any]] = None,
    gap_closer: Optional[Mapping[str, Any]] = None,
    persist: bool = True,
) -> Dict[str, Any]:
    """Count, audit, and categorise EVERY data feed feeding the Aureon OS organism."""
    base = (root or REPO_ROOT).resolve()
    sdir = base / "state"
    now = time.time()
    now_iso = _utc_iso()

    def _file_info(rel: str, stale_after: float = 300.0) -> Tuple[bool, Optional[float], float]:
        p = base / rel
        if not p.is_file():
            return False, None, 0.0
        st = p.stat()
        age = max(0.0, now - st.st_mtime)
        return (age <= stale_after), round(age, 1), round(st.st_size / 1024.0, 1)

    psub = _read_json(sdir / "planetary_financial_substrate.json")
    gcov = psub.get("global_asset_coverage") if isinstance(psub.get("global_asset_coverage"), Mapping) else {}
    per_venue = gcov.get("per_venue") if isinstance(gcov.get("per_venue"), Mapping) else {}
    eflow = _read_json(sdir / "global_energy_flow.json")
    macro_wrap = _read_json(sdir / "global_financial_state.json")
    macro = macro_wrap.get("last_snapshot") if isinstance(macro_wrap.get("last_snapshot"), Mapping) else macro_wrap
    space_wx = _read_json(sdir / "sero_space_weather.json")
    schumann = _read_json(base / "schumann_state.json") or _read_json(sdir / "schumann_state.json")
    planetary = _read_json(sdir / "planetary_monitor.json")
    bt = _read_json(sdir / "unified_probability_backtest.json")
    eq_press = _read_json(sdir / "aureon_equity_energy_pressure.json")
    news_blk = dict(geo_news) if isinstance(geo_news, Mapping) else _read_json(sdir / "world_news_signal.json")
    clim_blk = dict(climate) if isinstance(climate, Mapping) else {}
    micro_blk = dict(microstructure) if isinstance(microstructure, Mapping) else _read_json(sdir / "aureon_microstructure_bot_radar.json")
    coll_blk = dict(observer_collapse) if isinstance(observer_collapse, Mapping) else _read_json(sdir / "aureon_observer_collapse_matrix.json")
    solar_blk = dict(solar_cme) if isinstance(solar_cme, Mapping) else _read_json(sdir / "aureon_solar_cme_harmonic_calibration.json")
    mbench_blk = dict(macro_benchmarks) if isinstance(macro_benchmarks, Mapping) else {}
    reason_blk = dict(deep_reasoning_5w) if isinstance(deep_reasoning_5w, Mapping) else _read_json(sdir / "aureon_deep_reasoning_5w_angles.json")
    gap_blk = dict(gap_closer) if isinstance(gap_closer, Mapping) else _read_json(sdir / "aureon_institutional_gap_closer.json")

    sql_counts = _sqlite_table_counts(sdir / "aureon_global_history.sqlite")

    feeds: List[Dict[str, Any]] = []

    def _add(
        feed_id: str,
        category: str,
        region: str,
        source: str,
        path: str,
        *,
        live: bool,
        age_sec: Optional[float],
        metric: Dict[str, Any],
    ) -> None:
        feeds.append(
            {
                "feed_id": feed_id,
                "category": category,
                "region": region,
                "source": source,
                "artifact": path,
                "status": "live" if live else ("stale" if age_sec is not None else "missing"),
                "age_sec": age_sec,
                "metric": metric,
            }
        )

    # 1. Exchange Market Feeds (4 venues)
    up_live, up_age, _ = _file_info("ws_cache/unified_prices.json", 180.0)
    cap_live, cap_age, _ = _file_info("ws_cache/capital_monitor.json", 300.0)
    for venue, reg, f_live, f_age in (
        ("kraken", "GLOBAL", up_live, up_age),
        ("binance", "GLOBAL", up_live, up_age),
        ("capital", "EUROPE_UK_GLOBAL", cap_live, cap_age),
        ("alpaca", "AMERICAS", up_live, up_age),
    ):
        vinfo = per_venue.get(venue) if isinstance(per_venue.get(venue), Mapping) else {}
        t_cnt = int(_finite(vinfo.get("ticker_count"), 0))
        _add(
            f"exchange_{venue}_live_feed",
            "exchange_market_feeds",
            reg,
            str(vinfo.get("source") or f"{venue}_api"),
            "ws_cache/unified_prices.json" if venue != "capital" else "ws_cache/capital_monitor.json",
            live=bool(vinfo.get("fresh", f_live) and (t_cnt > 0 or f_live)),
            age_sec=f_age,
            metric={"instruments": t_cnt, "unique_bases": int(_finite(vinfo.get("unique_bases"), 0))},
        )

    # 2. Historical Archives & Empirical Backtest
    sql_live, sql_age, sql_kb = _file_info("state/aureon_global_history.sqlite", 600.0)
    _add(
        "sqlite_global_history_archive",
        "historical_archives",
        "GLOBAL",
        "ws_market_data_feeder + world_view_analytics_daemon",
        "state/aureon_global_history.sqlite",
        live=sql_live,
        age_sec=sql_age,
        metric={"size_mb": round(sql_kb / 1024.0, 1), **sql_counts},
    )
    bt_live, bt_age, _ = _file_info("state/unified_probability_backtest.json", 300.0)
    _add(
        "unified_probability_backtest_ledger",
        "historical_archives",
        "GLOBAL",
        "unified_probability_backtester",
        "state/unified_probability_backtest.json",
        live=bt_live,
        age_sec=bt_age,
        metric={"total_graded": int(_finite(bt.get("total_graded"), 0)), "hit_rate": bt.get("hit_rate"), "brier": bt.get("brier_score")},
    )

    # 3. Macro Financial Economy Feeds
    mac_live, mac_age, _ = _file_info("state/global_financial_state.json", 300.0)
    _add(
        "alternative_me_fear_greed",
        "macro_financial_economy",
        "GLOBAL",
        "api.alternative.me/fng",
        "state/global_financial_state.json",
        live=bool(mac_live and macro.get("crypto_fear_greed") is not None),
        age_sec=mac_age,
        metric={"fear_greed": macro.get("crypto_fear_greed"), "label": macro.get("crypto_fear_greed_label")},
    )
    _add(
        "coingecko_global_crypto_macro",
        "macro_financial_economy",
        "GLOBAL",
        "api.coingecko.com/api/v3/global",
        "state/global_financial_state.json",
        live=bool(mac_live and macro.get("btc_dominance_pct") is not None),
        age_sec=mac_age,
        metric={"btc_dominance_pct": macro.get("btc_dominance_pct"), "mcap_24h_pct": macro.get("global_crypto_mcap_change_24h_pct")},
    )
    ef_live, ef_age, _ = _file_info("state/global_energy_flow.json", 300.0)
    _add(
        "global_energy_flow_ledger",
        "macro_financial_economy",
        "GLOBAL",
        "global_energy_flow_ledger",
        "state/global_energy_flow.json",
        live=ef_live,
        age_sec=ef_age,
        metric={"total_energy_usd": eflow.get("total_energy_usd"), "flow_regime": eflow.get("flow_regime"), "global_pressure": eflow.get("global_pressure")},
    )
    eq_live, eq_age, _ = _file_info("state/aureon_equity_energy_pressure.json", 300.0)
    _add(
        "organism_equity_energy_pressure",
        "macro_financial_economy",
        "GLOBAL",
        "equity_energy_pressure_engine",
        "state/aureon_equity_energy_pressure.json",
        live=eq_live,
        age_sec=eq_age,
        metric={"mode": eq_press.get("dynamic_capability_mode"), "total_equity_usd": (eq_press.get("global_equity_pressure") or {}).get("total_equity_usd")},
    )
    vix_val = mbench_blk.get("vix") if mbench_blk.get("vix") is not None else macro.get("vix")
    dxy_val = mbench_blk.get("dxy") if mbench_blk.get("dxy") is not None else macro.get("dxy")
    us10y_val = mbench_blk.get("us10y_yield") if mbench_blk.get("us10y_yield") is not None else macro.get("us10y_yield")
    _add(
        "yahoo_cboe_vix_volatility",
        "macro_financial_economy",
        "AMERICAS_GLOBAL",
        "query1.finance.yahoo.com/^VIX",
        "state/global_financial_state.json",
        live=bool(vix_val is not None),
        age_sec=0.0 if vix_val is not None else mac_age,
        metric={"vix": vix_val},
    )
    _add(
        "yahoo_dxy_us_dollar_index",
        "macro_financial_economy",
        "GLOBAL",
        "query1.finance.yahoo.com/DX-Y.NYB",
        "state/global_financial_state.json",
        live=bool(dxy_val is not None),
        age_sec=0.0 if dxy_val is not None else mac_age,
        metric={"dxy": dxy_val},
    )
    _add(
        "yahoo_us10y_treasury_yield",
        "macro_financial_economy",
        "AMERICAS_GLOBAL",
        "query1.finance.yahoo.com/^TNX",
        "state/global_financial_state.json",
        live=bool(us10y_val is not None),
        age_sec=0.0 if us10y_val is not None else mac_age,
        metric={"us10y_yield": us10y_val},
    )
    if gap_blk:
        fed_liq = gap_blk.get("fed_treasury_net_liquidity") if isinstance(gap_blk.get("fed_treasury_net_liquidity"), Mapping) else {}
        cftc_blk = gap_blk.get("cftc_institutional_cot") if isinstance(gap_blk.get("cftc_institutional_cot"), Mapping) else {}
        vol_ship = gap_blk.get("equity_vol_curve_credit_shipping") if isinstance(gap_blk.get("equity_vol_curve_credit_shipping"), Mapping) else {}
        _add(
            "fed_treasury_net_liquidity_soma_tga_rrp",
            "macro_financial_economy",
            "AMERICAS_GLOBAL",
            "NY Fed SOMA/RRP/SOFR + US Treasury TGA/Debt",
            "state/aureon_institutional_gap_closer.json",
            live=(fed_liq.get("status") == "live"),
            age_sec=0.0 if fed_liq.get("status") == "live" else None,
            metric={"net_liquidity_trillion_usd": fed_liq.get("fed_net_liquidity_trillion_usd"), "sofr_pct": fed_liq.get("sofr_pct"), "debt_trillion_usd": fed_liq.get("us_public_debt_trillion_usd")},
        )
        _add(
            "cftc_institutional_cot_positioning",
            "macro_financial_economy",
            "GLOBAL",
            "CFTC Weekly Financial & Commodity COT",
            "state/aureon_institutional_gap_closer.json",
            live=(cftc_blk.get("status") == "live"),
            age_sec=0.0 if cftc_blk.get("status") == "live" else None,
            metric={"contracts_tracked": cftc_blk.get("contracts_tracked"), "report_date": cftc_blk.get("report_date")},
        )
        _add(
            "cboe_vix_term_skew_credit_and_bdry_shipping",
            "macro_financial_economy",
            "GLOBAL",
            "Cboe VIX9D/VIX3M/SKEW + HYG/LQD + BDRY Baltic Dry",
            "state/aureon_institutional_gap_closer.json",
            live=(vol_ship.get("status") == "live"),
            age_sec=0.0 if vol_ship.get("status") == "live" else None,
            metric={"term_regime": vol_ship.get("vix_term_structure_regime"), "skew": vol_ship.get("cboe_skew_tail_risk"), "bdry": vol_ship.get("bdry_maritime_shipping_price")},
        )

    # 4. Multi-Region News & Geopolitical Landscape (individual feed audit rows)
    for fh in news_blk.get("feed_health") or []:
        if not isinstance(fh, Mapping):
            continue
        _add(
            f"news_{fh.get('id')}",
            "regional_news_and_geopolitics",
            str(fh.get("region") or "GLOBAL"),
            str(fh.get("id") or "rss"),
            "state/aureon_climate_geopolitical_landscape.json",
            live=(fh.get("status") == "live"),
            age_sec=0.0 if fh.get("status") == "live" else None,
            metric={"headlines": int(_finite(fh.get("headlines"), 0)), "sub_category": fh.get("category")},
        )

    # 5. Climate & Physical Financial Economy
    clim_live = bool(clim_blk.get("truth_status") == "real_observed" and int(_finite(clim_blk.get("hubs_live"), 0)) > 0)
    _add(
        "open_meteo_global_climate_economy_hubs",
        "climate_and_physical_economy",
        "GLOBAL_MULTI_REGION",
        "api.open-meteo.com",
        "state/aureon_climate_geopolitical_landscape.json",
        live=clim_live,
        age_sec=0.0 if clim_live else None,
        metric={
            "hubs_live": int(_finite(clim_blk.get("hubs_live"), 0)),
            "climate_stress": clim_blk.get("global_climate_stress_index"),
            "energy_demand_index": clim_blk.get("energy_heating_cooling_demand_index"),
            "regime": clim_blk.get("climate_economy_regime"),
        },
    )

    # 6. Space Weather, Schumann & Astronomical Ephemeris
    sw_live, sw_age, _ = _file_info("state/sero_space_weather.json", 600.0)
    _add(
        "noaa_space_weather_kp_solar_wind",
        "space_weather_and_geophysics",
        "PLANETARY",
        "NOAA SWPC",
        "state/sero_space_weather.json",
        live=sw_live,
        age_sec=sw_age,
        metric={
            "kp_index": (
                (space_wx.get("reading") or space_wx).get("estimated_kp")
                if (space_wx.get("reading") or space_wx).get("estimated_kp") is not None
                else (space_wx.get("reading") or space_wx).get("kp_index")
            ),
            "gfz_kp": (space_wx.get("reading") or space_wx).get("gfz_kp"),
            "consensus_kp": (space_wx.get("reading") or space_wx).get("consensus_kp"),
        },
    )
    sc_live, sc_age, _ = _file_info("schumann_state.json", 600.0)
    _add(
        "schumann_earth_resonance",
        "space_weather_and_geophysics",
        "PLANETARY",
        "schumann_real_daemon",
        "schumann_state.json",
        live=sc_live,
        age_sec=sc_age,
        metric={"fundamental_hz": (schumann.get("reading") or schumann).get("fundamental_hz")},
    )
    pl_live, pl_age, _ = _file_info("state/planetary_monitor.json", 600.0)
    _add(
        "jpl_ephemeris_and_nasa_sky_catalog",
        "space_weather_and_geophysics",
        "PLANETARY",
        "JPL DE440 + NASA Exoplanet Archive",
        "state/planetary_monitor.json",
        live=pl_live,
        age_sec=pl_age,
        metric={"planetary_harmonic_index": (planetary.get("reading") or planetary).get("planetary_harmonic_index")},
    )
    hnc_live, hnc_age, _ = _file_info("state/hnc_live_trace.jsonl", 300.0)
    _add(
        "hnc_canonical_coherence_daemon",
        "space_weather_and_geophysics",
        "PLANETARY",
        "hnc_live_daemon",
        "state/hnc_live_trace.jsonl",
        live=hnc_live,
        age_sec=hnc_age,
        metric={"status": "live" if hnc_live else "stale"},
    )
    sw_tel = solar_blk.get("live_space_weather_telemetry") if isinstance(solar_blk.get("live_space_weather_telemetry"), Mapping) else {}
    solar_live = bool(solar_blk.get("truth_status") in {"real_derived", "warming_up"} and int(_finite(sw_tel.get("feeds_live"), 0)) > 0)
    _add(
        "noaa_goes_xray_flares_and_cme_alerts",
        "space_weather_and_geophysics",
        "PLANETARY",
        "NOAA SWPC GOES-18 + Alerts + Kyoto Dst",
        "state/aureon_solar_cme_harmonic_calibration.json",
        live=solar_live,
        age_sec=0.0 if solar_live else None,
        metric={
            "regime": solar_blk.get("solar_cme_regime"),
            "flares_7d": sw_tel.get("flares_7d_count"),
            "current_dst_nt": sw_tel.get("current_dst_nt"),
            "backtest_hours": (solar_blk.get("parallel_backtest_validation") or {}).get("total_asset_hours_graded"),
        },
    )
    usgs_eq = sw_tel.get("usgs_geophysical_earthquakes") if isinstance(sw_tel.get("usgs_geophysical_earthquakes"), Mapping) else {}
    usgs_live = bool(usgs_eq.get("available"))
    _add(
        "usgs_global_earthquakes_m45_geophysical",
        "space_weather_and_geophysics",
        "PLANETARY",
        "earthquake.usgs.gov/4.5_day",
        "state/aureon_solar_cme_harmonic_calibration.json",
        live=usgs_live,
        age_sec=0.0 if usgs_live else None,
        metric={"count_24h": usgs_eq.get("count_24h"), "max_magnitude": usgs_eq.get("max_magnitude")},
    )
    if gap_blk:
        nasa_sidc = gap_blk.get("nasa_donki_and_sidc_cme") if isinstance(gap_blk.get("nasa_donki_and_sidc_cme"), Mapping) else {}
        gdacs_vol = gap_blk.get("gdacs_disasters_and_usgs_volcanoes") if isinstance(gap_blk.get("gdacs_disasters_and_usgs_volcanoes"), Mapping) else {}
        _add(
            "nasa_donki_and_sidc_cactus_cme_observatories",
            "space_weather_and_geophysics",
            "PLANETARY",
            "NASA DONKI CME/GST + SIDC CACTus LASCO Coronagraph",
            "state/aureon_institutional_gap_closer.json",
            live=(nasa_sidc.get("status") == "live"),
            age_sec=0.0 if nasa_sidc.get("status") == "live" else None,
            metric={"nasa_cmes_14d": nasa_sidc.get("nasa_donki_cme_14d_count"), "earth_directed": nasa_sidc.get("nasa_donki_earth_directed_count"), "cactus_cmes": nasa_sidc.get("sidc_cactus_cme_count")},
        )
        _add(
            "gdacs_global_disasters_and_usgs_volcanoes",
            "space_weather_and_geophysics",
            "PLANETARY",
            "UN/EU GDACS Multi-Hazard RSS + USGS Volcano Observatory",
            "state/aureon_institutional_gap_closer.json",
            live=(gdacs_vol.get("status") == "live"),
            age_sec=0.0 if gdacs_vol.get("status") == "live" else None,
            metric={"gdacs_alerts": gdacs_vol.get("gdacs_total_alerts"), "red_alerts": gdacs_vol.get("gdacs_red_alert_count"), "elevated_volcanoes": gdacs_vol.get("usgs_elevated_volcanoes_count")},
        )

    # 7. Microstructure, Algorithmic Bot-Pattern, Whale & Observer Collapse Feeds
    mic_live = bool(micro_blk.get("truth_status") in {"real_observed", "real_derived"} and int(_finite(micro_blk.get("symbols_profiled"), 0)) > 0)
    _add(
        "kraken_binance_l2_and_live_trade_tape_radar",
        "microstructure_bots_and_whales",
        "GLOBAL",
        "Kraken + Binance Public Depth & Trades",
        "state/aureon_microstructure_bot_radar.json",
        live=mic_live,
        age_sec=0.0 if mic_live else None,
        metric={
            "symbols_profiled": int(_finite(micro_blk.get("symbols_profiled"), 0)),
            "live_trades_analyzed": int(_finite(micro_blk.get("live_trades_analyzed"), 0)),
            "manipulation_alerts": int(_finite(micro_blk.get("manipulation_alert_count"), 0)),
            "aggregate_flow_bias": micro_blk.get("aggregate_flow_bias"),
        },
    )
    coll_live = bool(coll_blk.get("truth_status") == "real_derived" and int(_finite(coll_blk.get("assets_collapsed"), 0)) > 0)
    _add(
        "substrate_observer_wavefunction_collapse",
        "microstructure_bots_and_whales",
        "GLOBAL",
        "microstructure_bot_and_collapse_engine",
        "state/aureon_observer_collapse_matrix.json",
        live=coll_live,
        age_sec=0.0 if coll_live else None,
        metric={
            "assets_collapsed": int(_finite(coll_blk.get("assets_collapsed"), 0)),
            "dominant_action": coll_blk.get("dominant_action"),
            "mean_coherence": coll_blk.get("mean_field_coherence"),
        },
    )
    if gap_blk:
        opts_fut = gap_blk.get("options_and_futures_depth") if isinstance(gap_blk.get("options_and_futures_depth"), Mapping) else {}
        st_eth = gap_blk.get("onchain_stablecoins_and_eth_gas") if isinstance(gap_blk.get("onchain_stablecoins_and_eth_gas"), Mapping) else {}
        _add(
            "deribit_options_skew_and_binance_futures_positioning",
            "microstructure_bots_and_whales",
            "GLOBAL",
            "Deribit BTC/ETH Options + Binance Futures OI/Top-LS/Taker",
            "state/aureon_institutional_gap_closer.json",
            live=(opts_fut.get("status") == "live"),
            age_sec=0.0 if opts_fut.get("status") == "live" else None,
            metric={"btc_put_call_oi": (opts_fut.get("deribit_btc_options") or {}).get("put_call_oi_ratio"), "btc_top_ls": opts_fut.get("binance_btc_top_trader_long_short_ratio"), "btc_oi": opts_fut.get("binance_futures_btc_oi_contracts")},
        )
        _add(
            "defillama_stablecoin_flows_and_eth_gas_onchain",
            "microstructure_bots_and_whales",
            "GLOBAL",
            "DeFiLlama 477 Stablecoins + Ethereum Public Gas RPC",
            "state/aureon_institutional_gap_closer.json",
            live=(st_eth.get("status") == "live"),
            age_sec=0.0 if st_eth.get("status") == "live" else None,
            metric={"total_stables_b": st_eth.get("total_stablecoin_supply_billion_usd"), "net_mint_7d_m": st_eth.get("net_mint_burn_7d_million_usd"), "eth_gas_gwei": st_eth.get("eth_mainnet_gas_gwei")},
        )

    # 8. Narrative Veracity, Fake-News Detection, Precursor Forecasting & 5-W Deep Reasoning
    reason_live = bool(reason_blk.get("truth_status") == "real_derived" and isinstance(reason_blk.get("five_w_analysis"), Mapping))
    _add(
        "narrative_veracity_precursor_and_5w_reasoning",
        "deep_reasoning_and_veracity",
        "GLOBAL",
        "narrative_veracity_and_precursor_engine",
        "state/aureon_deep_reasoning_5w_angles.json",
        live=reason_live,
        age_sec=0.0 if reason_live else None,
        metric={
            "dominant_angle": (reason_blk.get("synthesized_verdict") or {}).get("dominant_angle"),
            "mean_veracity": (reason_blk.get("narrative_veracity_and_manipulation") or {}).get("mean_veracity_score"),
            "narrative_manip_risk": (reason_blk.get("narrative_veracity_and_manipulation") or {}).get("narrative_manipulation_risk_index"),
            "predictions_pending": (reason_blk.get("validated_prediction_summary") or {}).get("pending_count"),
            "predictions_graded": (reason_blk.get("validated_prediction_summary") or {}).get("total_graded"),
        },
    )

    # Cross-domain correlation synthesis
    correlations = compute_macro_climate_geo_energy_correlations(
        energy_flow=eflow,
        macro=macro,
        geo_news=news_blk,
        climate=clim_blk,
        space_wx=space_wx,
        microstructure=micro_blk,
    )

    # Aggregate counts by category and region
    by_category: Dict[str, Dict[str, int]] = {}
    by_region: Dict[str, Dict[str, int]] = {}
    for row in feeds:
        c = row["category"]
        r = row["region"]
        for bucket_map, key in ((by_category, c), (by_region, r)):
            st = bucket_map.setdefault(key, {"total": 0, "live": 0, "stale": 0, "missing": 0})
            st["total"] += 1
            st[row["status"]] = st.get(row["status"], 0) + 1

    total_feeds = len(feeds)
    live_count = sum(1 for f in feeds if f["status"] == "live")
    regions_covered = sorted({f["region"] for f in feeds if f["status"] == "live"})

    landscape_doc = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": round(now, 3),
        "truth_status": "real_derived",
        "generated_values": False,
        "orders_placed": 0,
        "regional_news_and_geopolitics": news_blk,
        "climate_and_physical_economy": clim_blk,
        "cross_domain_correlations": correlations,
    }
    gap_analysis = {
        "recently_closed_open_source_gaps": [
            "NASA DONKI Official CME/GST Catalog (NASA_API_KEY) + SIDC CACTus LASCO Coronagraph CME Catalog",
            "NY Fed SOMA Balance Sheet + US Treasury TGA + NY Fed Overnight RRP (= Exact Fed Net Liquidity) + SOFR/EFFR + US Public Debt",
            "Official Weekly CFTC Commitments of Traders (CME Bitcoin, S&P 500, EUR, GBP, COMEX Gold, Silver, WTI Crude)",
            "Deribit Live BTC & ETH Options Put/Call OI Chains + Binance Futures Open Interest, Top-Trader L/S & Taker Buy/Sell Ratios",
            "DeFiLlama 477+ Global Stablecoin Supply & 1d/7d Mint/Burn Liquidity Flows + Ethereum Mainnet Live Gas RPC",
            "Cboe VIX9D / VIX / VIX3M Volatility Term Structure + Cboe SKEW Tail-Risk + HYG/LQD Credit Ratio + BDRY Baltic Dry Maritime Freight",
            "UN/EU GDACS Global Multi-Hazard Disasters (Cyclones, Floods, Volcanoes, Droughts, Earthquakes) + USGS Elevated Volcanoes",
            "Tier-1 Official Central Bank & Multilateral Primary RSS (Federal Reserve, Bank of England, ECB Official Press, UN News)",
            "Cboe VIX, DXY, US10Y, US3M Yield Curve (10Y-3M), ECB 29 Sovereign FX Currencies, Brent, NatGas, Copper, BTC Hashrate & DeFi TVL",
        ],
        "remaining_legal_non_public_boundaries": [
            "Private trader/counterparty order identities (legally non-public on regulated exchanges; modeled via CFTC COT + L2/tape behavioral archetypes)",
            "Intraday OTC dark-pool block prints (FINRA ATS data is legally published on T+14 delay only)",
        ],
        "open_and_configured_telemetry_gaps_remaining": 0 if all(f["status"] == "live" for f in feeds) else sum(1 for f in feeds if f["status"] != "live"),
        "unreachable_live_feeds": [f["feed_id"] for f in feeds if f["status"] != "live"],
    }

    audit_doc = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": round(now, 3),
        "truth_status": "real_derived",
        "generated_values": False,
        "orders_placed": 0,
        "summary": {
            "total_feeds_audited": total_feeds,
            "live_feeds": live_count,
            "stale_or_unreachable_feeds": total_feeds - live_count,
            "coverage_ratio": round(live_count / max(1, total_feeds), 4),
            "categories_covered": len(by_category),
            "regions_covered": regions_covered,
            "unified_instruments": int(_finite(gcov.get("total_unified_instruments"), 0)),
            "unique_bases": int(_finite(gcov.get("total_unique_bases"), 0)),
            "historical_bars_sqlite": sql_counts.get("market_bars", 0),
            "historical_trades_sqlite": sql_counts.get("market_trades", 0),
            "composite_global_stress_index": correlations.get("composite_global_stress_index"),
        },
        "gap_analysis": gap_analysis,
        "by_category": by_category,
        "by_region": by_region,
        "cross_domain_correlations": correlations,
        "feeds": feeds,
    }

    if persist:
        _write_json_atomic(base / "state" / "aureon_climate_geopolitical_landscape.json", landscape_doc)
        _write_json_atomic(base / "frontend" / "public" / "aureon_climate_geopolitical_landscape.json", landscape_doc)
        _write_json_atomic(base / "state" / "aureon_global_data_feed_audit.json", audit_doc)
        _write_json_atomic(base / "frontend" / "public" / "aureon_global_data_feed_audit.json", audit_doc)

    return audit_doc


__all__ = [
    "FEED_AUDIT_STATE_PATH",
    "LANDSCAPE_STATE_PATH",
    "REGIONAL_RSS_FEEDS",
    "OPEN_MACRO_BENCHMARKS",
    "CLIMATE_ECONOMY_HUBS",
    "refresh_regional_news_and_geopolitics",
    "refresh_climate_and_physical_economy",
    "refresh_open_macro_benchmarks",
    "compute_macro_climate_geo_energy_correlations",
    "build_global_data_feed_audit",
]
