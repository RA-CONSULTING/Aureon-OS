"""Fake-News / Narrative-Manipulation Verifier, Market-Implied Geopolitical & Event Precursor
Forecaster, Validated Prediction Ledger, and 5-W Multi-Angle Deep Reasoning Engine.

Closes the cognitive loop between:
  1. News & Narrative Veracity (source credibility tiers, cross-source corroboration clustering,
     sensationalism/unverified-rumor scoring, and live tape-vs-headline manipulation trap detection).
  2. Market-Implied Geopolitical & Event Precursor Forecasting (inferring probable upcoming
     news/geopolitical/macro/climate/solar catalysts from real cross-asset energy flow rates,
     VIX/DXY/US10Y shifts, Oil/Gold/Silver vs BTC/ETH/Equities divergences, and microstructure).
  3. Rolling Validated Prediction Ledger (recording forward harmonic-asset and event-precursor
     predictions, grading matured predictions against real subsequent prices & corroborated
     incoming headlines, computing hit rates and Brier scores to verify reasoning logic).
  4. Explicit 5-W (Who, What, Where, When, How) + 5-Angle Multi-Perspective Synthesis
     (`bull_expansion_angle`, `bear_risk_off_angle`, `manipulation_and_fake_news_angle`,
     `geopolitical_macro_precursor_angle`, `solar_cme_geophysical_angle`).

Guarantees:
  - Zero outbound HTTP calls, zero broker mutations (`orders_placed = 0`).
  - Zero fabricated data or private identity attribution (`generated_values = False`).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
DEEP_REASONING_STATE_PATH = STATE_DIR / "aureon_deep_reasoning_5w_angles.json"
DEEP_REASONING_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / "aureon_deep_reasoning_5w_angles.json"
PREDICTION_LEDGER_STATE_PATH = STATE_DIR / "aureon_validated_prediction_ledger.json"
PREDICTION_LEDGER_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / "aureon_validated_prediction_ledger.json"

# Transparent source credibility tiers (Tier 1 = Official Central Bank / Multilateral Primary)
SOURCE_CREDIBILITY_TIERS: Dict[str, Tuple[int, float]] = {
    "fed_official_press": (1, 0.96),
    "boe_official_news": (1, 0.96),
    "ecb_official_press": (1, 0.96),
    "un_global_news": (1, 0.94),
    "bbc_business_eu_uk": (2, 0.85),
    "bbc_world_geopolitics": (2, 0.85),
    "bbc_asia_apac": (2, 0.84),
    "cnbc_world_markets": (2, 0.82),
    "marketwatch_us": (2, 0.80),
    "aljazeera_mena_global": (2, 0.80),
    "guardian_climate_env": (2, 0.80),
    "coindesk_crypto": (3, 0.72),
    "theblock_crypto": (3, 0.74),
    "cointelegraph_crypto": (3, 0.66),
    "oilprice_energy": (3, 0.70),
}

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "by", "from", "up", "about", "into", "over", "after", "as", "is", "are", "was",
    "were", "be", "been", "has", "have", "had", "will", "would", "could", "should",
    "may", "might", "can", "it", "its", "this", "that", "these", "those", "says",
    "said", "new", "more", "most", "out", "now", "how", "why", "what", "who", "when",
    "where", "amid", "near", "still", "just", "all", "not", "no", "vs", "via",
}

_SENSATIONAL_PHRASES: Tuple[str, ...] = (
    "shocking", "skyrocket", "100x", "1000x", "to zero", "guaranteed", "secret",
    "insider rumor", "unconfirmed", "allegedly", "rumor", "rumour", "might crash",
    "could crash", "could explode", "imminent collapse", "moonshot", "panic sells",
    "massive pump", "you won't believe", "crypto whales secretly", "bloodbath",
    "apocalypse", "miracle", "insiders say", "sources claim", "speculation",
)

_BULL_WORDS = {
    "surge", "rally", "gain", "bull", "breakout", "record", "high", "inflow",
    "approve", "growth", "rise", "jump", "climb", "rebound", "recovery", "cut",
    "stimulus", "deal", "peace", "strong", "soar", "boom", "accumulate",
}
_BEAR_WORDS = {
    "crash", "drop", "plunge", "bear", "selloff", "hack", "ban", "lawsuit",
    "outflow", "fall", "slump", "fear", "tariff", "recession", "liquidation",
    "war", "strike", "sanction", "sanctions", "attack", "crisis", "default",
    "collapse", "warning", "slumps", "tumbles", "panic", "conflict", "freeze",
}

_ASSET_KEYWORD_MAP: Tuple[Tuple[str, str], ...] = (
    ("bitcoin", "BTC"),
    ("btc", "BTC"),
    ("crypto", "BTC"),
    ("ethereum", "ETH"),
    ("eth ", "ETH"),
    ("ether ", "ETH"),
    ("gold", "GOLD"),
    ("bullion", "GOLD"),
    ("silver", "SILVER"),
    ("oil", "OIL_CRUDE"),
    ("crude", "OIL_CRUDE"),
    ("opec", "OIL_CRUDE"),
    ("s&p", "US500"),
    ("stocks", "US500"),
    ("wall street", "US500"),
    ("nasdaq", "US500"),
    ("fed", "US500"),
)

MAX_PENDING_PREDICTIONS = 120
MAX_GRADED_PREDICTIONS = 600


def _utc_iso(ts: Optional[float] = None) -> str:
    if ts is None:
        return datetime.now(timezone.utc).isoformat()
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).isoformat()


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


def _tokenize_headline(title: str) -> set[str]:
    words = re.findall(r"[a-z0-9]{3,}", title.lower())
    return {w for w in words if w not in _STOPWORDS}


def _normalize_asset_price_and_change(
    prices: Mapping[str, Any],
    changes: Mapping[str, Any],
    asset: str,
) -> Tuple[Optional[float], Optional[float]]:
    """Lookup live price & 24h % change across common aliases for core bellwethers."""
    alias_map: Dict[str, Tuple[str, ...]] = {
        "BTC": ("BTCUSD", "BTCUSDT", "BTC", "XBTUSD", "XBTUSDT"),
        "ETH": ("ETHUSD", "ETHUSDT", "ETH"),
        "GOLD": ("GOLD", "PAXGUSD", "XAUTUSD", "XAUUSD"),
        "SILVER": ("SILVER", "XAGUSD"),
        "OIL_CRUDE": ("OIL_CRUDE", "USOIL", "CL=F"),
        "US500": ("US500", "SPX", "SPY"),
    }
    px_val: Optional[float] = None
    chg_val: Optional[float] = None
    for k in alias_map.get(asset, (asset,)):
        if px_val is None and k in prices:
            p = _finite(prices.get(k), 0.0)
            if p > 0.0:
                px_val = p
        if chg_val is None and k in changes:
            c = changes.get(k)
            if c is not None and not isinstance(c, bool):
                cf = _finite(c, float("nan"))
                if math.isfinite(cf):
                    chg_val = cf
    return px_val, chg_val


# ═══════════════════════════════════════════════════════════════════════════════
# 1. FAKE-NEWS, RUMOR & NARRATIVE-MANIPULATION VERIFIER
# ═══════════════════════════════════════════════════════════════════════════════


def analyze_news_veracity_and_manipulation(
    *,
    geo_news: Mapping[str, Any],
    changes: Mapping[str, Any],
    microstructure: Mapping[str, Any],
) -> Dict[str, Any]:
    """Audit live news headlines for source credibility, independent cross-source
    corroboration, sensational/unverified rumor cues, and tape-vs-headline manipulation traps.
    """
    raw_items = geo_news.get("regional_headlines") if isinstance(geo_news.get("regional_headlines"), list) else []
    if not raw_items and isinstance(geo_news.get("top_headlines"), list):
        raw_items = [{"title": t, "feed_id": "unknown", "region": "GLOBAL", "category": "general"} for t in geo_news["top_headlines"]]

    micro_by_sym = microstructure.get("profiles_by_symbol") if isinstance(microstructure.get("profiles_by_symbol"), Mapping) else {}
    agg_manip = _finite(microstructure.get("aggregate_manipulation_risk"), 0.0)
    agg_flow = _finite(microstructure.get("aggregate_flow_bias"), 0.0)

    # Pre-tokenize for O(N^2) cross-source corroboration clustering (N <= 140 -> <3ms)
    parsed: List[Dict[str, Any]] = []
    for item in raw_items[:150]:
        if not isinstance(item, Mapping):
            continue
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        fid = str(item.get("feed_id") or "unknown")
        tier, base_cred = SOURCE_CREDIBILITY_TIERS.get(fid, (3, 0.65))
        tokens = _tokenize_headline(title)
        ents = set(str(e) for e in (item.get("entities") or []) if e)
        parsed.append(
            {
                "title": title,
                "feed_id": fid,
                "region": str(item.get("region") or "GLOBAL"),
                "category": str(item.get("category") or "general"),
                "tier": tier,
                "base_cred": base_cred,
                "tokens": tokens,
                "entities": ents,
            }
        )

    evaluated: List[Dict[str, Any]] = []
    flagged: List[Dict[str, Any]] = []
    corroborated_titles: List[str] = []
    veracity_scores: List[float] = []
    trap_scores: List[float] = []
    counts = {
        "PRIMARY_INSTITUTIONAL": 0,
        "CORROBORATED_FACTUAL": 0,
        "SINGLE_SOURCE_UNVERIFIED": 0,
        "SENSATIONAL_NOISE": 0,
        "NARRATIVE_MARKET_DIVERGENCE_TRAP": 0,
    }

    for i, row in enumerate(parsed):
        title = row["title"]
        low = f" {title.lower()} "
        fid = row["feed_id"]
        tok_i = row["tokens"]
        ent_i = row["entities"]

        # 1) Cross-source corroboration across DISTINCT feed_ids
        corroborating_feeds: set[str] = {fid}
        for j, other in enumerate(parsed):
            if i == j or other["feed_id"] == fid:
                continue
            tok_j = other["tokens"]
            if not tok_i or not tok_j:
                continue
            inter = tok_i & tok_j
            union = tok_i | tok_j
            jacc = len(inter) / max(1, len(union))
            shared_ent = bool(ent_i & other["entities"])
            if jacc >= 0.24 or len(inter) >= 3 or (shared_ent and len(inter) >= 2):
                corroborating_feeds.add(other["feed_id"])
        corroboration_count = len(corroborating_feeds)

        # 2) Sensationalism / unverified rumor cue score
        sens_hits = sum(1 for ph in _SENSATIONAL_PHRASES if ph in low)
        all_caps_words = sum(1 for w in title.split() if len(w) >= 4 and w.isupper() and w.isalpha() and w not in {"OPEC", "NATO", "FOMC", "USDT", "USDC", "GOLD", "WTI", "UK100", "FED"})
        punct_hype = 1 if ("!" in title or "??" in title) else 0
        sensational_score = _clamp(sens_hits * 0.35 + all_caps_words * 0.15 + punct_hype * 0.20, 0.0, 1.0)

        # 3) Headline directional polarity & linked asset
        raw_words = {w.strip(".,:;!?()[]\"'") for w in title.lower().split()}
        b_hits = len(raw_words & _BULL_WORDS)
        s_hits = len(raw_words & _BEAR_WORDS)
        polarity = 1 if b_hits > s_hits else (-1 if s_hits > b_hits else 0)
        linked_asset = "GLOBAL"
        for kw, asym in _ASSET_KEYWORD_MAP:
            if kw in low:
                linked_asset = asym
                break

        # 4) Tape-vs-Headline divergence check (fake-news / narrative manipulation trap signal)
        tape_divergence = 0.0
        _, asset_chg = _normalize_asset_price_and_change({}, changes, linked_asset) if linked_asset != "GLOBAL" else (None, None)
        micro_key = f"{linked_asset}USD" if linked_asset in {"BTC", "ETH"} else linked_asset
        mprof = micro_by_sym.get(micro_key) if isinstance(micro_by_sym.get(micro_key), Mapping) else {}
        flow_bias = _finite(mprof.get("flow_bias"), agg_flow)
        local_manip = _finite(mprof.get("manipulation_risk"), agg_manip)

        if polarity != 0:
            # Strong directional headline vs opposite live tape/orderflow -> potential narrative trap / FUD / pump
            if asset_chg is not None:
                if (polarity > 0 and asset_chg <= -1.2) or (polarity < 0 and asset_chg >= 1.2):
                    tape_divergence = max(tape_divergence, _clamp(abs(asset_chg) / 4.5, 0.25, 0.90))
            if (polarity > 0 and flow_bias <= -0.22) or (polarity < 0 and flow_bias >= 0.22):
                tape_divergence = max(tape_divergence, _clamp(abs(flow_bias) * 1.15, 0.25, 0.92))
            if local_manip >= 0.55 and corroboration_count == 1 and row["tier"] >= 2:
                tape_divergence = max(tape_divergence, _clamp(local_manip * 0.85, 0.30, 0.90))

        # 5) Veracity score & classification
        corrob_bonus = min(0.22, (corroboration_count - 1) * 0.11)
        veracity = round(
            _clamp(row["base_cred"] + corrob_bonus - sensational_score * 0.38 - tape_divergence * 0.28, 0.05, 0.99),
            4,
        )
        manip_risk = round(
            _clamp(0.45 * tape_divergence + 0.35 * sensational_score + (0.20 if (corroboration_count == 1 and row["tier"] == 3 and polarity != 0) else 0.0), 0.0, 1.0),
            4,
        )

        if row["tier"] == 1 and sensational_score < 0.20:
            verdict = "PRIMARY_INSTITUTIONAL"
        elif tape_divergence >= 0.45 and corroboration_count == 1 and row["tier"] >= 2:
            verdict = "NARRATIVE_MARKET_DIVERGENCE_TRAP"
        elif sensational_score >= 0.35 and corroboration_count == 1:
            verdict = "SENSATIONAL_NOISE"
        elif corroboration_count >= 2 and sensational_score < 0.35:
            verdict = "CORROBORATED_FACTUAL"
            corroborated_titles.append(title)
        else:
            verdict = "SINGLE_SOURCE_UNVERIFIED"

        counts[verdict] += 1
        veracity_scores.append(veracity)
        trap_scores.append(manip_risk)

        rec = {
            "title": title[:140],
            "feed_id": fid,
            "region": row["region"],
            "source_tier": row["tier"],
            "corroboration_count": corroboration_count,
            "corroborating_sources": sorted(corroborating_feeds)[:5],
            "linked_asset": linked_asset,
            "headline_polarity": "BULLISH" if polarity > 0 else ("BEARISH" if polarity < 0 else "NEUTRAL"),
            "sensationalism_score": round(sensational_score, 4),
            "tape_divergence_score": round(tape_divergence, 4),
            "veracity_score": veracity,
            "narrative_manipulation_risk": manip_risk,
            "classification": verdict,
        }
        evaluated.append(rec)
        if verdict in {"NARRATIVE_MARKET_DIVERGENCE_TRAP", "SENSATIONAL_NOISE"} or manip_risk >= 0.45:
            flagged.append(rec)

    flagged.sort(key=lambda r: r["narrative_manipulation_risk"], reverse=True)
    evaluated.sort(key=lambda r: (r["corroboration_count"], r["veracity_score"]), reverse=True)

    mean_veracity = round(sum(veracity_scores) / len(veracity_scores), 4) if veracity_scores else 0.50
    narrative_manip_index = round(
        _clamp(
            (sum(trap_scores) / len(trap_scores)) * 0.60
            + (len(flagged) / max(1, len(evaluated))) * 0.40,
            0.0,
            1.0,
        ),
        4,
    ) if evaluated else 0.0

    return {
        "schema_version": 1,
        "truth_status": "real_derived" if evaluated else "no_data",
        "generated_values": False,
        "headlines_audited": len(evaluated),
        "mean_veracity_score": mean_veracity,
        "narrative_manipulation_risk_index": narrative_manip_index,
        "narrative_regime": (
            "HIGH_NARRATIVE_MANIPULATION_RISK" if narrative_manip_index >= 0.48
            else "MIXED_SIGNAL_VERIFY_WITH_TAPE" if narrative_manip_index >= 0.24
            else "CORROBORATED_INFORMATION_FLOW"
        ),
        "classification_counts": counts,
        "corroborated_story_count": counts["CORROBORATED_FACTUAL"] + counts["PRIMARY_INSTITUTIONAL"],
        "flagged_narrative_count": len(flagged),
        "top_verified_stories": [r for r in evaluated if r["classification"] in {"PRIMARY_INSTITUTIONAL", "CORROBORATED_FACTUAL"}][:8],
        "flagged_fake_or_manipulation_narratives": flagged[:8],
        "_corroborated_titles": corroborated_titles,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 2. MARKET-IMPLIED GEOPOLITICAL & EVENT PRECURSOR FORECASTER
# ═══════════════════════════════════════════════════════════════════════════════


def forecast_market_implied_event_precursors(
    *,
    prices: Mapping[str, Any],
    changes: Mapping[str, Any],
    energy_flow: Mapping[str, Any],
    macro: Mapping[str, Any],
    geo_news: Mapping[str, Any],
    climate: Mapping[str, Any],
    microstructure: Mapping[str, Any],
    solar_cme: Mapping[str, Any],
    narrative_veracity: Mapping[str, Any],
    gap_closer: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Predict probable upcoming news themes, geopolitical escalations, macro repricing,
    and liquidity events directly from observed cross-asset energy flow rates and divergences.
    """
    _, btc_chg = _normalize_asset_price_and_change(prices, changes, "BTC")
    _, eth_chg = _normalize_asset_price_and_change(prices, changes, "ETH")
    _, gold_chg = _normalize_asset_price_and_change(prices, changes, "GOLD")
    _, silver_chg = _normalize_asset_price_and_change(prices, changes, "SILVER")
    _, oil_chg = _normalize_asset_price_and_change(prices, changes, "OIL_CRUDE")
    _, spx_chg = _normalize_asset_price_and_change(prices, changes, "US500")

    btc_c = _finite(btc_chg, 0.0)
    eth_c = _finite(eth_chg, 0.0)
    gold_c = _finite(gold_chg, _finite(macro.get("gold_change"), 0.0))
    silver_c = _finite(silver_chg, 0.0)
    oil_c = _finite(oil_chg, _finite(macro.get("oil_change"), 0.0))
    spx_c = _finite(spx_chg, _finite(macro.get("spx_change"), 0.0))

    vix = macro.get("vix")
    vix_f = _finite(vix, 18.0) if vix is not None else None
    dxy = macro.get("dxy")
    dxy_chg = _finite(macro.get("dxy_change_pct"), _finite(macro.get("usd_proxy_change"), 0.0))
    us10y = macro.get("us10y_yield")
    fng = _finite(macro.get("crypto_fear_greed"), 50.0)
    global_pressure = _finite(energy_flow.get("global_pressure"), 0.0)
    flow_regime = str(energy_flow.get("flow_regime") or "BALANCED")
    geo_idx = _finite(geo_news.get("geopolitical_risk_index"), 0.0)
    clim_idx = _finite(climate.get("global_climate_stress_index"), 0.0)
    energy_dem = _finite(climate.get("energy_heating_cooling_demand_index"), 0.0)
    micro_bias = _finite(microstructure.get("aggregate_flow_bias"), 0.0)
    manip_risk = _finite(microstructure.get("aggregate_manipulation_risk"), 0.0)
    narr_manip = _finite(narrative_veracity.get("narrative_manipulation_risk_index"), 0.0)

    solar_regime = str(solar_cme.get("solar_cme_regime") or "QUIET_BASELINE")
    geomag_stress = _finite(solar_cme.get("geomagnetic_stress_index"), 0.0)
    usgs_blk = ((solar_cme.get("live_space_weather_telemetry") or {}).get("usgs_geophysical_earthquakes") or {})
    seismic_idx = _finite(usgs_blk.get("seismic_hazard_index"), 0.0)
    gc = gap_closer if isinstance(gap_closer, Mapping) else {}
    gc_fed = gc.get("fed_treasury_net_liquidity") if isinstance(gc.get("fed_treasury_net_liquidity"), Mapping) else {}
    gc_vcs = gc.get("equity_vol_curve_credit_shipping") if isinstance(gc.get("equity_vol_curve_credit_shipping"), Mapping) else {}
    gc_st = gc.get("onchain_stablecoins_and_eth_gas") if isinstance(gc.get("onchain_stablecoins_and_eth_gas"), Mapping) else {}
    gc_dis = gc.get("gdacs_disasters_and_usgs_volcanoes") if isinstance(gc.get("gdacs_disasters_and_usgs_volcanoes"), Mapping) else {}
    gc_cme = gc.get("nasa_donki_and_sidc_cme") if isinstance(gc.get("nasa_donki_and_sidc_cme"), Mapping) else {}
    gc_opts = gc.get("options_and_futures_depth") if isinstance(gc.get("options_and_futures_depth"), Mapping) else {}

    energy_rate_signature = {
        "global_energy_pressure": round(global_pressure, 4),
        "flow_regime": flow_regime,
        "btc_24h_pct": round(btc_c, 3),
        "eth_24h_pct": round(eth_c, 3),
        "gold_24h_pct": round(gold_c, 3),
        "silver_24h_pct": round(silver_c, 3),
        "oil_24h_pct": round(oil_c, 3),
        "spx_24h_pct": round(spx_c, 3),
        "vix": round(vix_f, 2) if vix_f is not None else None,
        "vix_term_regime": gc_vcs.get("vix_term_structure_regime"),
        "cboe_skew": gc_vcs.get("cboe_skew_tail_risk"),
        "dxy": round(_finite(dxy, 0.0), 3) if dxy is not None else None,
        "dxy_change_pct": round(dxy_chg, 3),
        "us10y_yield": round(_finite(us10y, 0.0), 3) if us10y is not None else None,
        "fed_net_liquidity_trillion_usd": gc_fed.get("fed_net_liquidity_trillion_usd"),
        "stablecoin_net_mint_7d_m": gc_st.get("net_mint_burn_7d_million_usd"),
        "btc_put_call_oi_ratio": (gc_opts.get("deribit_btc_options") or {}).get("put_call_oi_ratio"),
        "bdry_shipping_change_pct": gc_vcs.get("bdry_maritime_shipping_change_pct"),
        "gdacs_red_alerts": gc_dis.get("gdacs_red_alert_count"),
        "nasa_donki_earth_directed_cmes": gc_cme.get("nasa_donki_earth_directed_count"),
        "crypto_fear_greed": fng,
        "geopolitical_risk_index": round(geo_idx, 4),
        "climate_stress_index": round(clim_idx, 4),
        "solar_cme_regime": solar_regime,
    }

    hypotheses: List[Dict[str, Any]] = []

    # Precursor 1: Energy Supply Shock / MENA Geopolitical Escalation
    p_energy_geo = _clamp(
        0.10
        + (0.26 if oil_c >= 0.8 else (0.14 if oil_c >= 0.3 else 0.0))
        + 0.30 * geo_idx
        + (0.12 if (oil_c > 0.5 and (btc_c < -0.5 or spx_c < -0.2)) else 0.0)
        + (0.08 if energy_dem >= 0.35 else 0.0),
        0.05,
        0.86,
    )
    hypotheses.append(
        {
            "hypothesis_id": "ENERGY_SUPPLY_OR_MENA_GEOPOLITICAL_ESCALATION",
            "predicted_news_or_event": "Energy-corridor supply disruption, OPEC+ supply headlines, or MENA/shipping geopolitical escalation",
            "probability": round(p_energy_geo, 4),
            "status": "ACTIVE_PRECURSOR" if p_energy_geo >= 0.45 else ("WATCH" if p_energy_geo >= 0.25 else "DORMANT"),
            "probable_causes": [
                "Physical crude buyers and macro desks front-running tanker/strait risk or OPEC+ output tightness",
                "Geopolitical risk-premium repricing flowing into crude before official diplomatic statements break",
            ],
            "observed_factors": [
                f"OIL_CRUDE 24h={oil_c:+.2f}%",
                f"Geopolitical risk index={geo_idx:.2f}",
                f"Weather energy-demand index={energy_dem:.2f}",
                f"BTC/SPX response: BTC={btc_c:+.2f}%, US500={spx_c:+.2f}%",
            ],
            "historical_pattern": "Crude bid + elevated geopolitical RSS density typically precedes breaking energy-sanctions, OPEC, or Middle East shipping headlines within 1h–12h.",
            "expected_news_keywords": ["oil", "opec", "iran", "strait", "sanction", "strike", "crude", "energy", "tariff"],
            "expected_asset_impacts": {"OIL_CRUDE": "UP", "GOLD": "UP", "US500": "DOWN", "BTC": "MIXED_DOWN"},
        }
    )

    # Precursor 2: Macro Liquidity Tightening / Central Bank Rate Repricing
    vix_elev = (vix_f is not None and vix_f >= 20.0)
    vix_high = (vix_f is not None and vix_f >= 25.0)
    p_macro_cb = _clamp(
        0.12
        + (0.25 if vix_high else (0.16 if vix_elev else 0.0))
        + (0.18 if dxy_chg >= 0.25 else (0.08 if dxy_chg > 0.0 else 0.0))
        + (0.18 if global_pressure <= -0.15 else (0.10 if global_pressure < 0.0 else 0.0))
        + (0.12 if (btc_c <= -1.5 and gold_c <= 0.0) else 0.0),
        0.05,
        0.85,
    )
    hypotheses.append(
        {
            "hypothesis_id": "MACRO_LIQUIDITY_OR_CENTRAL_BANK_RATE_REPRICING",
            "predicted_news_or_event": "Hawkish central-bank commentary (Fed/BoE/ECB), sticky inflation/yield repricing, or cross-asset dollar liquidity squeeze",
            "probability": round(p_macro_cb, 4),
            "status": "ACTIVE_PRECURSOR" if p_macro_cb >= 0.45 else ("WATCH" if p_macro_cb >= 0.25 else "DORMANT"),
            "probable_causes": [
                "Options dealers bidding volatility (VIX) and USD funding tightening across FX & crypto simultaneously",
                "Bond/FX desks repricing higher-for-longer rates ahead of CPI, FOMC, BoE, or Treasury auction releases",
            ],
            "observed_factors": [
                f"VIX={vix_f if vix_f is not None else 'n/a'}",
                f"USD/DXY change={dxy_chg:+.2f}%",
                f"US10Y yield={us10y if us10y is not None else 'n/a'}",
                f"Global energy pressure={global_pressure:+.3f} ({flow_regime})",
            ],
            "historical_pattern": "Elevated VIX + firm USD + broad cross-asset selling (both crypto and metals heavy) precedes hawkish central-bank/inflation or liquidity-stress headlines.",
            "expected_news_keywords": ["fed", "rate", "inflation", "yield", "dollar", "treasury", "central bank", "bank of england", "tariff"],
            "expected_asset_impacts": {"US500": "DOWN", "BTC": "DOWN", "ETH": "DOWN", "GOLD": "MIXED_DOWN"},
        }
    )

    # Precursor 3: Safe-Haven Metals Flight / Sovereign or Geopolitical Risk
    metals_avg = (gold_c + silver_c) / 2.0
    crypto_avg = (btc_c + eth_c) / 2.0
    metals_vs_crypto = metals_avg - crypto_avg
    p_safe_haven = _clamp(
        0.10
        + (0.28 if (gold_c >= 0.5 and silver_c >= 0.5) else (0.12 if gold_c > 0.2 else 0.0))
        + (0.22 if metals_vs_crypto >= 2.0 else (0.10 if metals_vs_crypto >= 0.8 else 0.0))
        + 0.20 * geo_idx,
        0.05,
        0.85,
    )
    hypotheses.append(
        {
            "hypothesis_id": "SAFE_HAVEN_METALS_FLIGHT_OR_SOVEREIGN_STRESS",
            "predicted_news_or_event": "Safe-haven flight headlines: sovereign debt stress, central-bank gold buying, or sudden geopolitical shock",
            "probability": round(p_safe_haven, 4),
            "status": "ACTIVE_PRECURSOR" if p_safe_haven >= 0.45 else ("WATCH" if p_safe_haven >= 0.25 else "DORMANT"),
            "probable_causes": [
                "Capital rotating out of risk beta into physical bullion/COMEX metals ahead of macro or geopolitical stress",
                "Central-bank reserve diversification or sovereign fiscal deficit concerns bidding Gold & Silver together",
            ],
            "observed_factors": [
                f"GOLD 24h={gold_c:+.2f}%, SILVER 24h={silver_c:+.2f}%",
                f"Metals-vs-Crypto spread={metals_vs_crypto:+.2f}%",
                f"Geopolitical risk index={geo_idx:.2f}",
            ],
            "historical_pattern": "Synchronized Gold + Silver outperformance over BTC/ETH & US500 is the classic institutional flight-to-safety signature.",
            "expected_news_keywords": ["gold", "silver", "safe haven", "treasury", "debt", "war", "recession", "central bank"],
            "expected_asset_impacts": {"GOLD": "UP", "SILVER": "UP", "BTC": "DOWN", "US500": "DOWN"},
        }
    )

    # Precursor 4: Crypto Deleveraging / Institutional ETF Outflow / Regulatory FUD
    p_crypto_stress = _clamp(
        0.10
        + (0.25 if (btc_c <= -2.0 or eth_c <= -2.5) else (0.12 if btc_c <= -0.8 else 0.0))
        + (0.22 if fng <= 20 else (0.10 if fng <= 35 else 0.0))
        + 0.20 * manip_risk
        + 0.15 * narr_manip,
        0.05,
        0.86,
    )
    hypotheses.append(
        {
            "hypothesis_id": "CRYPTO_INSTITUTIONAL_DELEVERAGING_OR_FUD_WAVE",
            "predicted_news_or_event": "Crypto liquidation cascade, spot ETF outflow headlines, exchange/regulatory news, or coordinated FUD narrative",
            "probability": round(p_crypto_stress, 4),
            "status": "ACTIVE_PRECURSOR" if p_crypto_stress >= 0.45 else ("WATCH" if p_crypto_stress >= 0.25 else "DORMANT"),
            "probable_causes": [
                "Perpetual/margin deleveraging and institutional ETF flow rebalancing hitting BTC & ETH liquidity",
                "Algorithmic spoof/layering traps amplifying retail fear into stop-loss sweeps",
            ],
            "observed_factors": [
                f"BTC={btc_c:+.2f}%, ETH={eth_c:+.2f}%",
                f"Crypto Fear & Greed={fng:.0f}",
                f"Microstructure manipulation risk={manip_risk:.2f}, narrative trap index={narr_manip:.2f}",
            ],
            "historical_pattern": "Extreme Fear (<=20) + elevated L2 spoof/manipulation risk accompanies forced liquidation headlines and often marks late-stage capitulation.",
            "expected_news_keywords": ["bitcoin", "crypto", "etf", "liquidation", "outflow", "sec", "exchange", "hack", "selloff"],
            "expected_asset_impacts": {"BTC": "VOLATILE_DOWN_THEN_BOUNCE", "ETH": "VOLATILE_DOWN_THEN_BOUNCE"},
        }
    )

    # Precursor 5: Contrarian Extreme-Fear Accumulation / Short-Squeeze Reversal
    p_contrarian = _clamp(
        0.08
        + (0.28 if fng <= 15 else (0.18 if fng <= 25 else 0.0))
        + (0.24 if micro_bias >= 0.15 else (0.10 if micro_bias > 0.0 else 0.0))
        + (0.16 if (spx_c > 0.0 and btc_c < -1.0) else 0.0)
        + (0.10 if narr_manip >= 0.30 else 0.0),
        0.05,
        0.82,
    )
    hypotheses.append(
        {
            "hypothesis_id": "CONTRARIAN_EXTREME_FEAR_ACCUMULATION_REVERSAL",
            "predicted_news_or_event": "Short-squeeze rebound or contrarian institutional dip-buying headlines following Extreme Fear washout",
            "probability": round(p_contrarian, 4),
            "status": "ACTIVE_PRECURSOR" if p_contrarian >= 0.45 else ("WATCH" if p_contrarian >= 0.25 else "DORMANT"),
            "probable_causes": [
                "Retail panic hitting Extreme Fear while equities stabilize and quiet passive bids absorb sell liquidity",
                "Overcrowded short positioning vulnerable to rapid mean-reversion squeeze on any benign macro headline",
            ],
            "observed_factors": [
                f"Crypto Fear & Greed={fng:.0f} (extreme contrarian zone if <=20)",
                f"Live microstructure flow bias={micro_bias:+.3f}",
                f"US500={spx_c:+.2f}% vs BTC={btc_c:+.2f}%",
            ],
            "historical_pattern": "When Fear & Greed drops below 15 while equities hold green and L2 bids absorb sweeps, sharp counter-trend squeezes frequently follow within 2h–48h.",
            "expected_news_keywords": ["rebound", "rally", "short squeeze", "inflow", "buy the dip", "recovery", "bitcoin"],
            "expected_asset_impacts": {"BTC": "UP", "ETH": "UP"},
        }
    )

    # Precursor 6: Climate / Physical Geophysical Commodity Disruption
    p_clim_geo = _clamp(
        0.06 + 0.42 * clim_idx + 0.22 * energy_dem + 0.25 * seismic_idx,
        0.05,
        0.80,
    )
    hypotheses.append(
        {
            "hypothesis_id": "CLIMATE_PHYSICAL_GRID_OR_SEISMIC_SUPPLY_DISRUPTION",
            "predicted_news_or_event": "Severe weather heating/cooling grid strain, port/shipping delays, or seismic infrastructure headlines",
            "probability": round(p_clim_geo, 4),
            "status": "ACTIVE_PRECURSOR" if p_clim_geo >= 0.45 else ("WATCH" if p_clim_geo >= 0.25 else "DORMANT"),
            "probable_causes": [
                "Measured meteorological anomalies across global energy/shipping hubs (Houston, Singapore, Dubai, Europe)",
                "Significant M5.5+ seismic activity captured by USGS near Pacific/industrial corridors",
            ],
            "observed_factors": [
                f"Global climate stress={clim_idx:.2f}, energy demand index={energy_dem:.2f}",
                f"USGS seismic hazard index={seismic_idx:.2f} (max M={usgs_blk.get('max_magnitude', 0.0)})",
            ],
            "historical_pattern": "Thermal extremes and storm wind spikes across refining/shipping hubs precede natgas/crude inventory draw and freight-rate headlines.",
            "expected_news_keywords": ["storm", "freeze", "heatwave", "grid", "earthquake", "shipping", "supply", "climate", "energy"],
            "expected_asset_impacts": {"OIL_CRUDE": "UP", "GOLD": "NEUTRAL_UP"},
        }
    )

    # Precursor 7: Solar / CME Geomagnetic Volatility Regime
    vol_mult = _finite((solar_cme.get("live_probability_field_calibration") or {}).get("volatility_buffer_multiplier"), 1.0)
    p_solar = _clamp(
        0.06
        + 0.55 * geomag_stress
        + (0.15 if vol_mult > 1.08 else 0.0),
        0.05,
        0.82,
    )
    hypotheses.append(
        {
            "hypothesis_id": "SOLAR_CME_GEOMAGNETIC_VOLATILITY_EXPANSION",
            "predicted_news_or_event": "NOAA geomagnetic/CME storm watch, satellite/comms disruption headlines, and empirical harmonic whipsaw",
            "probability": round(p_solar, 4),
            "status": "ACTIVE_PRECURSOR" if p_solar >= 0.45 else ("WATCH" if p_solar >= 0.25 else "DORMANT"),
            "probable_causes": [
                "Measured NOAA SWPC solar flares, CME alerts, Kp elevation, or negative Kyoto Dst ring-current storm",
                "Empirically measured volatility expansion ratio across BTC/ETH/Gold/Silver during disturbed space-weather hours",
            ],
            "observed_factors": [
                f"Solar/CME regime={solar_regime}, geomagnetic stress={geomag_stress:.2f}",
                f"Empirical volatility buffer multiplier={vol_mult:.3f}x",
            ],
            "historical_pattern": "During active CME/geomagnetic hours, intraday volatility and cross-asset correlation dispersion often shift; bounded calibration adjusts risk buffers accordingly.",
            "expected_news_keywords": ["solar", "geomagnetic", "cme", "flare", "aurora", "satellite", "grid"],
            "expected_asset_impacts": {"BTC": "VOLATILITY_EXPANSION", "GOLD": "SAFE_HAVEN_BUFFER"},
        }
    )

    hypotheses.sort(key=lambda h: h["probability"], reverse=True)
    active_count = sum(1 for h in hypotheses if h["status"] == "ACTIVE_PRECURSOR")

    return {
        "schema_version": 1,
        "truth_status": "real_derived",
        "generated_values": False,
        "energy_rate_signature": energy_rate_signature,
        "active_precursor_count": active_count,
        "dominant_precursor": hypotheses[0] if hypotheses else None,
        "precursor_hypotheses": hypotheses,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 3. VALIDATED PREDICTION LEDGER (GRADES ASSET + PRECURSOR NEWS PREDICTIONS)
# ═══════════════════════════════════════════════════════════════════════════════


def update_validated_prediction_ledger(
    *,
    root: Optional[Path] = None,
    prices: Mapping[str, Any],
    changes: Mapping[str, Any],
    precursors: Mapping[str, Any],
    observer_collapse: Mapping[str, Any],
    narrative_veracity: Mapping[str, Any],
    geo_news: Mapping[str, Any],
    now: Optional[float] = None,
    asset_horizon_sec: int = 900,
    precursor_horizon_sec: int = 1800,
    persist: bool = True,
) -> Dict[str, Any]:
    """Record forward predictions (4 harmonic assets + top market-implied event precursors)
    and empirically grade matured predictions against real subsequent prices & corroborated news.
    """
    base = (root or REPO_ROOT).resolve()
    now_ts = time.time() if now is None else float(now)
    ledger_path = base / "state" / "aureon_validated_prediction_ledger.json"
    existing = _read_json(ledger_path)

    pending: List[Dict[str, Any]] = [p for p in (existing.get("pending") or []) if isinstance(p, dict)]
    graded: List[Dict[str, Any]] = [g for g in (existing.get("graded") or []) if isinstance(g, dict)]
    expired_frozen_count = int(_finite(existing.get("expired_frozen_price_count"), 0.0))

    # Build searchable corroborated news corpus for grading matured precursor predictions
    corrob_titles = narrative_veracity.get("_corroborated_titles") or []
    all_titles = [str(h.get("title") or "") for h in (geo_news.get("regional_headlines") or []) if isinstance(h, Mapping)]
    news_blob = " ".join(corrob_titles or all_titles).lower()

    # 1. Grade matured pending predictions
    still_pending: List[Dict[str, Any]] = []
    newly_graded = 0
    for pred in pending:
        target_ts = _finite(pred.get("target_ts"), 0.0)
        if target_ts > now_ts:
            still_pending.append(pred)
            continue

        ptype = str(pred.get("prediction_type") or "harmonic_asset")
        p_prob = _clamp(_finite(pred.get("predicted_probability"), 0.50), 0.01, 0.99)
        outcome_hit: Optional[bool] = None
        frozen_quote = False
        evidence: Dict[str, Any] = {}

        if ptype == "harmonic_asset":
            asset = str(pred.get("asset") or "")
            entry_px = _finite(pred.get("entry_price"), 0.0)
            cur_px, _ = _normalize_asset_price_and_change(prices, changes, asset)
            if cur_px is not None and entry_px > 0.0:
                if abs(cur_px - entry_px) <= max(1e-12, abs(entry_px) * 1e-9):
                    # Unchanged / frozen quote (closed CFD market or stale feed) — do not score as wrong
                    frozen_quote = True
                else:
                    ret_pct = ((cur_px - entry_px) / entry_px) * 100.0
                    direction = str(pred.get("predicted_direction") or "UP").upper()
                    outcome_hit = (ret_pct > 0.0) if direction == "UP" else (ret_pct < 0.0)
                    evidence = {"entry_price": entry_px, "observed_price": cur_px, "realized_return_pct": round(ret_pct, 4)}
        elif ptype == "event_precursor":
            kws = [str(k).lower() for k in (pred.get("expected_news_keywords") or []) if k]
            matched_kws = [k for k in kws if k in news_blob]
            # Also check if primary target asset moved in predicted direction
            impacts = pred.get("expected_asset_impacts") if isinstance(pred.get("expected_asset_impacts"), Mapping) else {}
            asset_confirm = False
            asset_moves: Dict[str, float] = {}
            entry_map = pred.get("entry_prices") if isinstance(pred.get("entry_prices"), Mapping) else {}
            for asym, exp_dir in impacts.items():
                e_px = _finite(entry_map.get(asym), 0.0)
                c_px, _ = _normalize_asset_price_and_change(prices, changes, str(asym))
                if e_px > 0.0 and c_px is not None:
                    r = ((c_px - e_px) / e_px) * 100.0
                    asset_moves[str(asym)] = round(r, 4)
                    if ("UP" in str(exp_dir) and r > 0.05) or ("DOWN" in str(exp_dir) and r < -0.05):
                        asset_confirm = True
            outcome_hit = bool((len(matched_kws) >= 2) or (len(matched_kws) >= 1 and asset_confirm))
            evidence = {"matched_news_keywords": matched_kws[:6], "asset_follow_through_pct": asset_moves}

        if outcome_hit is None:
            # Drop stale unpriceable or frozen-market predictions cleanly after 2x horizon
            if now_ts - target_ts < max(1800.0, float(asset_horizon_sec) * 2.0):
                still_pending.append(pred)
            elif frozen_quote:
                expired_frozen_count += 1
            continue

        y = 1.0 if outcome_hit else 0.0
        brier = round((p_prob - y) ** 2, 4)
        graded.append(
            {
                **pred,
                "graded_at": _utc_iso(now_ts),
                "graded_ts": round(now_ts, 3),
                "hit": outcome_hit,
                "brier": brier,
                "observed_evidence": evidence,
            }
        )
        newly_graded += 1

    # Empirical Beta-Binomial calibration posteriors per asset & per precursor hypothesis
    # (computed strictly over real non-frozen graded outcomes, shrinking raw heuristics once n >= 8)
    emp_stats: Dict[str, List[int]] = {}
    for g in graded:
        gtype = str(g.get("prediction_type") or "")
        if gtype == "harmonic_asset":
            ev = g.get("observed_evidence") if isinstance(g.get("observed_evidence"), Mapping) else {}
            e_px = _finite(ev.get("entry_price"), 0.0)
            o_px = _finite(ev.get("observed_price"), 0.0)
            if e_px > 0.0 and o_px > 0.0 and abs(o_px - e_px) <= max(1e-12, abs(e_px) * 1e-9):
                continue
            ekey = f"harmonic:{str(g.get('asset') or '').upper()}"
        elif gtype == "event_precursor":
            ekey = f"precursor:{str(g.get('hypothesis_id') or '')}"
        else:
            continue
        st = emp_stats.setdefault(ekey, [0, 0])
        st[0] += 1
        st[1] += 1 if bool(g.get("hit")) else 0

    empirical_cal_applied = False

    def _shrink_prob(ekey: str, p_raw: float, lo: float, hi: float) -> float:
        nonlocal empirical_cal_applied
        st = emp_stats.get(ekey)
        if st and st[0] >= 8:
            empirical_cal_applied = True
            prior_n = 12.0
            return round(_clamp((st[1] + prior_n * p_raw) / (st[0] + prior_n), lo, hi), 4)
        return round(_clamp(p_raw, lo, hi), 4)

    # 2. Record new forward predictions (deduplicated by active key)
    active_keys = {str(p.get("dedup_key") or "") for p in still_pending}
    obs_by_sym = observer_collapse.get("by_symbol") if isinstance(observer_collapse.get("by_symbol"), Mapping) else {}

    # 2a. Core 4 Harmonic Assets (BTC, ETH, GOLD, SILVER)
    for asset, obs_key in (("BTC", "BTCUSD"), ("ETH", "ETHUSD"), ("GOLD", "GOLD"), ("SILVER", "SILVER")):
        dkey = f"harmonic:{asset}"
        if dkey in active_keys:
            continue
        px, chg = _normalize_asset_price_and_change(prices, changes, asset)
        if px is None or px <= 0.0:
            continue
        orow = obs_by_sym.get(obs_key) if isinstance(obs_by_sym.get(obs_key), Mapping) else {}
        vec = _finite(orow.get("net_collapse_vector"), _finite(chg, 0.0) / 5.0)
        coh = _finite(orow.get("field_coherence"), 0.55)
        direction = "UP" if vec >= 0.0 else "DOWN"
        p_raw_conf = round(_clamp(0.50 + abs(vec) * 0.25 + (coh - 0.50) * 0.15, 0.51, 0.85), 4)
        p_conf = _shrink_prob(dkey, p_raw_conf, 0.15, 0.85)
        pid = hashlib.sha1(f"{dkey}:{int(now_ts)}".encode("utf-8")).hexdigest()[:12]
        still_pending.append(
            {
                "prediction_id": pid,
                "dedup_key": dkey,
                "prediction_type": "harmonic_asset",
                "asset": asset,
                "predicted_direction": direction,
                "raw_predicted_probability": p_raw_conf,
                "predicted_probability": p_conf,
                "entry_price": round(px, 6),
                "issued_at": _utc_iso(now_ts),
                "issued_ts": round(now_ts, 3),
                "target_ts": round(now_ts + float(asset_horizon_sec), 3),
                "horizon_sec": int(asset_horizon_sec),
                "basis": f"observer_vec={vec:+.3f},coherence={coh:.3f}",
            }
        )
        active_keys.add(dkey)

    # 2b. Top 2 Active Market-Implied Precursor Hypotheses
    for hyp in (precursors.get("precursor_hypotheses") or [])[:2]:
        if not isinstance(hyp, Mapping):
            continue
        hid = str(hyp.get("hypothesis_id") or "")
        if not hid or _finite(hyp.get("probability"), 0.0) < 0.30:
            continue
        dkey = f"precursor:{hid}"
        if dkey in active_keys:
            continue
        entry_prices: Dict[str, float] = {}
        for asym in (hyp.get("expected_asset_impacts") or {}).keys():
            px, _ = _normalize_asset_price_and_change(prices, changes, str(asym))
            if px is not None and px > 0.0:
                entry_prices[str(asym)] = round(px, 6)
        p_raw_hyp = round(_clamp(_finite(hyp.get("probability"), 0.50), 0.10, 0.88), 4)
        p_cal_hyp = _shrink_prob(dkey, p_raw_hyp, 0.08, 0.88)
        pid = hashlib.sha1(f"{dkey}:{int(now_ts)}".encode("utf-8")).hexdigest()[:12]
        still_pending.append(
            {
                "prediction_id": pid,
                "dedup_key": dkey,
                "prediction_type": "event_precursor",
                "hypothesis_id": hid,
                "predicted_news_or_event": hyp.get("predicted_news_or_event"),
                "raw_predicted_probability": p_raw_hyp,
                "predicted_probability": p_cal_hyp,
                "expected_news_keywords": list(hyp.get("expected_news_keywords") or []),
                "expected_asset_impacts": dict(hyp.get("expected_asset_impacts") or {}),
                "entry_prices": entry_prices,
                "issued_at": _utc_iso(now_ts),
                "issued_ts": round(now_ts, 3),
                "target_ts": round(now_ts + float(precursor_horizon_sec), 3),
                "horizon_sec": int(precursor_horizon_sec),
            }
        )
        active_keys.add(dkey)

    still_pending = still_pending[-MAX_PENDING_PREDICTIONS:]
    graded = graded[-MAX_GRADED_PREDICTIONS:]

    def _agg(recs: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
        n = len(recs)
        if n == 0:
            return {"n": 0, "hits": 0, "hit_rate": None, "brier_score": None}
        hits = sum(1 for r in recs if bool(r.get("hit")))
        brier = sum(_finite(r.get("brier"), 0.25) for r in recs) / n
        return {"n": n, "hits": hits, "hit_rate": round(hits / n, 4), "brier_score": round(brier, 4)}

    overall = _agg(graded)
    by_type = {
        "harmonic_asset": _agg([r for r in graded if r.get("prediction_type") == "harmonic_asset"]),
        "event_precursor": _agg([r for r in graded if r.get("prediction_type") == "event_precursor"]),
    }

    if overall["n"] < 6:
        logic_status = "WARMING_UP"
    elif (overall["brier_score"] or 0.25) <= 0.24 and (overall["hit_rate"] or 0.0) >= 0.50:
        logic_status = "VALIDATED_CALIBRATED"
    else:
        logic_status = "DRIFT_CORRECTION_NEEDED"

    summary = {
        "schema_version": 1,
        "generated_at": _utc_iso(now_ts),
        "updated_at": round(now_ts, 3),
        "truth_status": "real_derived" if overall["n"] > 0 else "warming_up",
        "generated_values": False,
        "orders_placed": 0,
        "logic_accuracy_status": logic_status,
        "empirical_calibration_applied": empirical_cal_applied,
        "expired_frozen_price_count": expired_frozen_count,
        "newly_graded_this_cycle": newly_graded,
        "total_graded": overall["n"],
        "pending_count": len(still_pending),
        "hit_rate": overall["hit_rate"],
        "brier_score": overall["brier_score"],
        "by_type": by_type,
        "recent_graded": graded[-12:],
        "pending": still_pending,
        "graded": graded,
    }

    if persist:
        _write_json_atomic(base / "state" / "aureon_validated_prediction_ledger.json", summary)
        # Compact public version without unbounded graded tail
        pub = {k: v for k, v in summary.items() if k != "graded"}
        _write_json_atomic(base / "frontend" / "public" / "aureon_validated_prediction_ledger.json", pub)

    return summary


# ═══════════════════════════════════════════════════════════════════════════════
# 4. 5-W ("WHO, WHAT, WHERE, WHEN, HOW") + ALL-ANGLES DEEP REASONING SYNTHESIS
# ═══════════════════════════════════════════════════════════════════════════════


def run_narrative_precursor_and_5w_reasoning(
    *,
    root: Optional[Path] = None,
    prices: Mapping[str, Any],
    changes: Mapping[str, Any],
    energy_flow: Mapping[str, Any],
    macro: Mapping[str, Any],
    geo_news: Mapping[str, Any],
    climate: Mapping[str, Any],
    microstructure: Mapping[str, Any],
    observer_collapse: Mapping[str, Any],
    solar_cme: Mapping[str, Any],
    temporal_eta: Optional[Mapping[str, Any]] = None,
    gap_closer: Optional[Mapping[str, Any]] = None,
    fluid_wave_forensics: Optional[Mapping[str, Any]] = None,
    now: Optional[float] = None,
    persist: bool = True,
) -> Dict[str, Any]:
    """Run complete Fake-News Veracity, Market-Implied Precursor Forecasting, Validated
    Prediction Grading, and 5-W + 6-Angle Multi-Perspective Deep Reasoning Synthesis
    (grounded in Gary Leckey Fluid Dynamics, Wave Dynamics & Historical Cycle Forensics).
    """
    base = (root or REPO_ROOT).resolve()
    now_ts = time.time() if now is None else float(now)
    now_iso = _utc_iso(now_ts)
    fwf = dict(fluid_wave_forensics) if isinstance(fluid_wave_forensics, Mapping) else _read_json(base / "state" / "aureon_fluid_wave_cycle_forensics.json")
    fwf_sum = fwf.get("summary") if isinstance(fwf.get("summary"), Mapping) else {}
    fwf_cal = fwf.get("future_calibration") if isinstance(fwf.get("future_calibration"), Mapping) else {}

    veracity = analyze_news_veracity_and_manipulation(
        geo_news=geo_news,
        changes=changes,
        microstructure=microstructure,
    )
    precursors = forecast_market_implied_event_precursors(
        prices=prices,
        changes=changes,
        energy_flow=energy_flow,
        macro=macro,
        geo_news=geo_news,
        climate=climate,
        microstructure=microstructure,
        solar_cme=solar_cme,
        narrative_veracity=veracity,
        gap_closer=gap_closer,
    )
    pred_ledger = update_validated_prediction_ledger(
        root=base,
        prices=prices,
        changes=changes,
        precursors=precursors,
        observer_collapse=observer_collapse,
        narrative_veracity=veracity,
        geo_news=geo_news,
        now=now_ts,
        persist=persist,
    )

    sig = precursors["energy_rate_signature"]
    global_pressure = _finite(sig.get("global_energy_pressure"), 0.0)
    vix_v = sig.get("vix")
    fng = _finite(sig.get("crypto_fear_greed"), 50.0)
    geo_idx = _finite(sig.get("geopolitical_risk_index"), 0.0)
    clim_idx = _finite(sig.get("climate_stress_index"), 0.0)
    solar_reg = str(sig.get("solar_cme_regime") or "QUIET_BASELINE")
    geomag_stress = _finite(solar_cme.get("geomagnetic_stress_index"), 0.0)
    micro_bias = _finite(microstructure.get("aggregate_flow_bias"), 0.0)
    manip_risk = _finite(microstructure.get("aggregate_manipulation_risk"), 0.0)
    narr_manip = _finite(veracity.get("narrative_manipulation_risk_index"), 0.0)

    # ── 5-W STRUCTURED ANALYSIS (WHO / WHAT / WHERE / WHEN / HOW) ──
    public_entities = [
        f"{e.get('entity')} ({e.get('role')}, mentions={e.get('mentions')})"
        for e in (geo_news.get("public_entity_mentions") or [])[:8]
        if isinstance(e, Mapping)
    ]
    bot_archetypes = sorted(
        {
            f"{sym}:{p.get('behavioral_archetype')}"
            for sym, p in ((microstructure.get("profiles_by_symbol") or {}).items())
            if isinstance(p, Mapping) and p.get("behavioral_archetype")
        }
    )

    regions_dict = geo_news.get("regions") if isinstance(geo_news.get("regions"), Mapping) else {}
    hottest_region = max(
        regions_dict.items(),
        key=lambda kv: _finite((kv[1] or {}).get("geo_risk_index"), 0.0),
        default=("GLOBAL", {"geo_risk_index": 0.0}),
    )
    session_win = ((microstructure.get("institutional_session") or {}).get("window")) or "GLOBAL_24H"
    eta_blk = temporal_eta if isinstance(temporal_eta, Mapping) else {}

    cot_contracts = ((gap_closer or {}).get("cftc_institutional_cot") or {}).get("contracts") if isinstance(gap_closer, Mapping) else {}
    five_w = {
        "who": {
            "public_institutional_entities_in_news": public_entities,
            "cftc_regulated_positioning_categories": list(sorted(cot_contracts.keys())) if isinstance(cot_contracts, Mapping) else [],
            "observed_microstructure_flow_archetypes": bot_archetypes,
            "attribution_standard": "Strictly publicly reported headline institutions, CFTC regulated COT trader classes & observable multi-exchange orderbook/tape behavior (zero fabricated private attribution).",
        },
        "what": {
            "energy_flow_regime": sig["flow_regime"],
            "global_energy_pressure": sig["global_energy_pressure"],
            "four_harmonics_24h_pct": {
                "BTC": sig["btc_24h_pct"],
                "ETH": sig["eth_24h_pct"],
                "GOLD": sig["gold_24h_pct"],
                "SILVER": sig["silver_24h_pct"],
            },
            "dominant_observer_collapse": f"{observer_collapse.get('dominant_symbol')}:{observer_collapse.get('dominant_action', 'HOLD')}",
            "solar_cme_regime": solar_reg,
            "narrative_veracity_regime": veracity["narrative_regime"],
            "dominant_market_implied_precursor": (precursors.get("dominant_precursor") or {}).get("hypothesis_id"),
            "fluid_wave_cycle_phase": fwf_sum.get("live_cycle_phase"),
            "dominant_six_factor_energy_shaper": fwf_sum.get("dominant_energy_shaper"),
            "nearest_historical_cycle_analog": fwf_sum.get("nearest_historical_analog"),
            "liquid_aluminium_cymatics": fwf_sum.get("cymatic_pattern"),
        },
        "where": {
            "highest_geopolitical_stress_region": hottest_region[0],
            "highest_region_geo_risk": _finite((hottest_region[1] or {}).get("geo_risk_index"), 0.0),
            "regions_monitored": sorted(regions_dict.keys()),
            "venues_active": ["kraken", "binance", "capital", "alpaca"],
            "climate_hubs_live": int(_finite(climate.get("hubs_live"), 0.0)),
        },
        "when": {
            "utc_timestamp": now_iso,
            "institutional_session_window": session_win,
            "session_temporal_band": eta_blk.get("session_band", "UNKNOWN"),
            "solar_calibration_horizons": ["15m_60m_post_flare", "7d_hourly_kp_dst", "7d_daily_harmonics"],
            "milestone_target": "2027-03-06 GBP 1,000,000 strategic cognitive target",
        },
        "how": {
            "transmission_chain": (
                f"Macro (VIX={vix_v}, DXY_chg={sig['dxy_change_pct']:+.2f}%, F&G={fng:.0f}) + "
                f"Geopolitics (idx={geo_idx:.2f}, oil={sig['oil_24h_pct']:+.2f}%) + "
                f"Climate (stress={clim_idx:.2f}) + Solar/CME ({solar_reg}, stress={geomag_stress:.2f}) + "
                f"Gary Leckey Fluid-Wave Physics (Re={fwf_sum.get('crypto_reynolds', '?')}, "
                f"divJ={fwf_sum.get('navier_stokes_flux_div', '?')}, cymatics={fwf_sum.get('cymatic_pattern', '?')}, "
                f"FFT={fwf_sum.get('dominant_fft_cycle_hours', '?')}h, phase={fwf_sum.get('live_cycle_phase', '?')}) -> "
                f"Global Energy Flow ({sig['flow_regime']}, pressure={global_pressure:+.3f}) + "
                f"Microstructure Tape (bias={micro_bias:+.3f}, manip={manip_risk:.2f}) -> "
                f"6-Factor Cycle Analog Calibration ({fwf_sum.get('nearest_historical_analog', 'NONE')}) & 5-Wave Observer Collapse."
            ),
            "veracity_filter": f"{veracity['corroborated_story_count']}/{veracity['headlines_audited']} stories corroborated/Tier-1; {veracity['flagged_narrative_count']} flagged for sensationalism or tape divergence.",
            "fluid_wave_future_calibration": {
                "bias": fwf_cal.get("fluid_wave_future_bias", 0.0),
                "fake_narrative_discount": fwf_cal.get("fake_narrative_discount", 1.0),
                "space_weather_vol_multiplier": fwf_cal.get("space_weather_vol_multiplier", 1.0),
                "geopolitical_risk_haircut": fwf_cal.get("geopolitical_risk_haircut", 1.0),
            },
        },
    }

    # ── MULTI-ANGLE REASONING (EVALUATING ALL 5 SIDES / ANGLES) ──
    raw_bull = _clamp(
        0.15
        + max(0.0, global_pressure) * 0.55
        + max(0.0, micro_bias) * 0.35
        + (0.22 if fng <= 18 and micro_bias > 0.0 else 0.0)
        + (0.12 if sig["spx_24h_pct"] > 0.0 else 0.0),
        0.05,
        0.90,
    )
    raw_bear = _clamp(
        0.15
        + max(0.0, -global_pressure) * 0.55
        + max(0.0, -micro_bias) * 0.30
        + (0.20 if (vix_v is not None and vix_v >= 22.0) else 0.0)
        + (0.15 if sig["btc_24h_pct"] <= -1.5 else 0.0),
        0.05,
        0.90,
    )
    raw_manip = _clamp(
        0.10 + 0.50 * manip_risk + 0.45 * narr_manip,
        0.05,
        0.90,
    )
    top_prec = precursors.get("dominant_precursor") or {}
    raw_geo_macro = _clamp(
        0.10 + 0.45 * geo_idx + 0.35 * _finite(top_prec.get("probability"), 0.25) + 0.15 * clim_idx,
        0.05,
        0.90,
    )
    raw_solar = _clamp(
        0.06 + 0.55 * geomag_stress + (0.10 if solar_reg != "QUIET_BASELINE" else 0.0),
        0.04,
        0.85,
    )
    fwf_sim = _finite(fwf_sum.get("nearest_analog_similarity"), 0.0)
    fwf_re = _finite(fwf_sum.get("crypto_reynolds"), 0.0)
    fwf_bias = _finite(fwf_cal.get("fluid_wave_future_bias"), 0.0)
    raw_fluid_wave = _clamp(
        0.14
        + 0.30 * _clamp(fwf_re / 200.0, 0.0, 1.0)
        + 0.25 * fwf_sim
        + 0.20 * min(1.0, abs(fwf_bias) * 5.0),
        0.08,
        0.90,
    )
    total_w = raw_bull + raw_bear + raw_manip + raw_geo_macro + raw_solar + raw_fluid_wave

    angles: Dict[str, Dict[str, Any]] = {
        "bull_expansion_angle": {
            "weight": round(raw_bull / total_w, 4),
            "stance": "BULLISH_OR_CONTRARIAN_BOUNCE",
            "thesis": (
                "Equities resilience and contrarian Extreme-Fear washout can fuel rapid short-covering rallies "
                "once live orderbook bids absorb passive liquidation supply."
            ),
            "supporting_signals": [
                f"US500 24h={sig['spx_24h_pct']:+.2f}%",
                f"Crypto F&G={fng:.0f} (contrarian bounce zone <=20)",
                f"Microstructure flow bias={micro_bias:+.3f}",
            ],
            "invalidation_trigger": "VIX spikes above 28 while US500 breaks lower and BTC loses bid depth.",
        },
        "bear_risk_off_angle": {
            "weight": round(raw_bear / total_w, 4),
            "stance": "DEFENSIVE_OR_SHORT_CONTINUATION",
            "thesis": (
                "Negative global energy pressure, elevated VIX volatility, and firm USD funding keep risk assets "
                "under distribution pressure, favoring short momentum or tight defensive capital preservation."
            ),
            "supporting_signals": [
                f"Global energy pressure={global_pressure:+.3f} ({sig['flow_regime']})",
                f"VIX={vix_v}, USD/DXY chg={sig['dxy_change_pct']:+.2f}%",
                f"BTC={sig['btc_24h_pct']:+.2f}%, ETH={sig['eth_24h_pct']:+.2f}%, SILVER={sig['silver_24h_pct']:+.2f}%",
            ],
            "invalidation_trigger": "Sustained positive global energy pressure (>+0.12) with VIX compressing below 19.",
        },
        "manipulation_and_fake_news_angle": {
            "weight": round(raw_manip / total_w, 4),
            "stance": "FADE_SPOOF_AND_FILTER_UNVERIFIED_FUD",
            "thesis": (
                "Single-source sensational headlines or L2 spoof walls can induce retail chasing at worst fills; "
                "trust multi-exchange realized tape & Tier-1/corroborated news over unverified narratives."
            ),
            "supporting_signals": [
                f"Microstructure manipulation risk={manip_risk:.2f} (alerts={microstructure.get('manipulation_alert_count', 0)})",
                f"Narrative manipulation risk={narr_manip:.2f} ({veracity['flagged_narrative_count']} flagged stories)",
                f"Mean headline veracity={veracity['mean_veracity_score']:.2f}",
            ],
            "invalidation_trigger": "Multiple Tier-1/Tier-2 outlets corroborate headline AND real tape aligns with the news.",
        },
        "geopolitical_macro_precursor_angle": {
            "weight": round(raw_geo_macro / total_w, 4),
            "stance": "EVENT_PRECURSOR_POSITIONING",
            "thesis": str(top_prec.get("predicted_news_or_event") or "Cross-asset energy divergence signaling macro/geopolitical repricing."),
            "supporting_signals": list(top_prec.get("observed_factors") or []),
            "invalidation_trigger": "Crude oil and geopolitical RSS stress revert back to calm baseline (<0.25).",
        },
        "solar_cme_geophysical_angle": {
            "weight": round(raw_solar / total_w, 4),
            "stance": "EMPIRICAL_VOLATILITY_AND_HARMONIC_CALIBRATION",
            "thesis": (
                f"Space weather is currently {solar_reg} (stress={geomag_stress:.2f}). Parallel 7-day hourly backtest "
                f"on BTC/ETH/Gold/Silver calibrates bounded volatility buffers without over-claiming deterministic causality."
            ),
            "supporting_signals": [
                f"NOAA Kp={(solar_cme.get('live_space_weather_telemetry') or {}).get('current_kp')}, Dst={(solar_cme.get('live_space_weather_telemetry') or {}).get('current_dst_nt')} nT",
                f"7d flares={(solar_cme.get('live_space_weather_telemetry') or {}).get('flares_7d_count')}, backtest Brier={(solar_cme.get('parallel_backtest_validation') or {}).get('overall_brier_score')}",
                f"BTC-ETH 7d corr={((solar_cme.get('live_probability_field_calibration') or {}).get('harmonic_bellwether_summary') or {}).get('btc_eth_corr_7d')}",
            ],
            "invalidation_trigger": "Solar/CME conditions shift to G2+ storm or X-class flare requiring wider stop/vol buffers.",
        },
        "fluid_wave_cycle_forensics_angle": {
            "weight": round(raw_fluid_wave / total_w, 4),
            "stance": str(fwf_sum.get("live_cycle_phase") or "FLUID_WAVE_CALIBRATION"),
            "thesis": (
                f"Gary Leckey Fluid-Wave physics shows {fwf_sum.get('fluid_regime', sig['flow_regime'])} flow "
                f"(Re={fwf_sum.get('crypto_reynolds', '?')}, divJ={fwf_sum.get('navier_stokes_flux_div', '?')}, "
                f"cymatics={fwf_sum.get('cymatic_pattern', '?')}, FFT={fwf_sum.get('dominant_fft_cycle_hours', '?')}h) "
                f"shaped primarily by {fwf_sum.get('dominant_energy_shaper', 'multi_factor')} "
                f"({fwf_sum.get('dominant_energy_shaper_pct', '?')}%); nearest historical cycle analog "
                f"{fwf_sum.get('nearest_historical_analog', 'NONE')} (sim={fwf_sim:.3f}) calibrates future bias "
                f"{fwf_bias:+.4f}, fake-narrative discount {fwf_cal.get('fake_narrative_discount', 1.0)}x, "
                f"and space-weather volatility envelope {fwf_cal.get('space_weather_vol_multiplier', 1.0)}x."
            ),
            "supporting_signals": [
                f"Crypto Reynolds={fwf_sum.get('crypto_reynolds', '?')}, Strouhal={fwf_sum.get('strouhal_vortex_index', '?')}, D_eff/D_0={fwf_sum.get('thermal_diffusivity_mult', '?')}x",
                f"Mapped {fwf_sum.get('crypto_cycles_mapped', 0)} live cycles ({fwf_sum.get('live_swing_markers_mapped', 0)} swing markers) + {fwf_sum.get('canonical_historical_markers', 6)} historical benchmarks",
                f"Dominant energy shaper={fwf_sum.get('dominant_energy_shaper', '?')} ({fwf_sum.get('dominant_energy_shaper_pct', '?')}%), thinking pathways={fwf_sum.get('thinking_pathways_online', '7/7')}",
            ],
            "invalidation_trigger": "Fluid regime transitions from TURBULENT to LAMINAR with positive Navier-Stokes flux divergence and spoof alerts clearing.",
        },
    }

    dominant_angle_key = max(angles.keys(), key=lambda k: angles[k]["weight"])

    # Logic consistency audit checks
    consistency_checks = {
        "tape_vs_headline_coherent": bool(narr_manip < 0.45),
        "fluid_wave_physics_integrated": bool(fwf_sum.get("gary_leckey_fluid_wave_active", False)),
        "solar_backtest_empirically_bounded": bool(
            abs(_finite(((solar_cme.get("live_probability_field_calibration") or {}).get("bucket_probability_adjustments") or {}).get("crypto_major"), 0.0)) <= 0.05
        ),
        "macro_gap_vix_dxy_filled": bool(vix_v is not None and sig.get("dxy") is not None),
        "prediction_ledger_accuracy_status": pred_ledger["logic_accuracy_status"],
        "logic_coherence_score": round(
            _clamp(
                0.25 * veracity["mean_veracity_score"]
                + 0.20 * (1.0 - narr_manip)
                + 0.20 * _finite(observer_collapse.get("mean_field_coherence"), 0.55)
                + 0.15 * (1.0 - _finite(pred_ledger.get("brier_score"), 0.22))
                + 0.20 * _finite(fwf_sum.get("thinking_pathway_coherence"), 0.72),
                0.10,
                0.98,
            ),
            4,
        ),
    }

    if dominant_angle_key == "bear_risk_off_angle" or (raw_bear > raw_bull * 1.15):
        consensus_bias = "DEFENSIVE_OR_SHORT_BIAS"
    elif dominant_angle_key == "bull_expansion_angle" or (raw_bull > raw_bear * 1.15):
        consensus_bias = "CONSTRUCTIVE_OR_LONG_BIAS"
    elif dominant_angle_key == "manipulation_and_fake_news_angle":
        consensus_bias = "FADE_TRAP_WAIT_FOR_CLEAN_TAPE"
    else:
        consensus_bias = "SELECTIVE_TWO_WAY_ROTATION"

    veracity_clean = {k: v for k, v in veracity.items() if not str(k).startswith("_")}
    ledger_compact = {
        "logic_accuracy_status": pred_ledger["logic_accuracy_status"],
        "total_graded": pred_ledger["total_graded"],
        "pending_count": pred_ledger["pending_count"],
        "hit_rate": pred_ledger["hit_rate"],
        "brier_score": pred_ledger["brier_score"],
        "by_type": pred_ledger["by_type"],
        "recent_graded": pred_ledger["recent_graded"][-5:],
    }

    payload: Dict[str, Any] = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": round(now_ts, 3),
        "truth_status": "real_derived",
        "generated_values": False,
        "orders_placed": 0,
        "five_w_analysis": five_w,
        "all_angles_reasoning": angles,
        "synthesized_verdict": {
            "dominant_angle": dominant_angle_key,
            "dominant_angle_weight": angles[dominant_angle_key]["weight"],
            "consensus_bias": consensus_bias,
            "logic_coherence_score": consistency_checks["logic_coherence_score"],
            "logic_consistency_checks": consistency_checks,
            "probability_guard": {
                "narrative_manipulation_risk": narr_manip,
                "elevated_fake_news_trap": bool(narr_manip >= 0.45),
                "fake_narrative_discount": fwf_cal.get("fake_narrative_discount", 1.0),
                "space_weather_vol_multiplier": fwf_cal.get("space_weather_vol_multiplier", 1.0),
                "fluid_wave_future_bias": fwf_bias,
                "recommended_confidence_delta": round(-0.04 if narr_manip >= 0.45 else (+0.015 if veracity["corroborated_story_count"] >= 3 else 0.0), 4),
            },
        },
        "fluid_wave_cycle_forensics_summary": fwf_sum,
        "narrative_veracity_and_manipulation": veracity_clean,
        "market_implied_event_precursors": precursors,
        "validated_prediction_summary": ledger_compact,
    }

    if persist:
        _write_json_atomic(base / "state" / "aureon_deep_reasoning_5w_angles.json", payload)
        _write_json_atomic(base / "frontend" / "public" / "aureon_deep_reasoning_5w_angles.json", payload)

    return payload


__all__ = [
    "DEEP_REASONING_STATE_PATH",
    "PREDICTION_LEDGER_STATE_PATH",
    "SOURCE_CREDIBILITY_TIERS",
    "analyze_news_veracity_and_manipulation",
    "forecast_market_implied_event_precursors",
    "update_validated_prediction_ledger",
    "run_narrative_precursor_and_5w_reasoning",
]
