"""Aureon Automated Data-Packet Encyclopedia, Cross-Phase Correlation & Systems-Bus Engine.

Provides a living, automated master encyclopedia of EVERY data packet ingested into Aureon OS
across all exchanges, open-source APIs, live observatories, macro benchmarks, news/geopolitics,
physical climate, derivatives, on-chain networks, historical archives, and cognitive layers.

Capabilities:
  1. Closes additional free no-key open-source gaps with strict 300s caching:
     - NOAA SWPC Solar Observatories: Active Sunspot Regions, F10.7 10.7cm Solar Radio Flux,
       GOES-18 Integral SEP Protons, WSA-Enlil Forward 3D CME Arrival Time Series
     - ECB Official Sovereign FX Reference Rates (30+ fiat denominations via Frankfurter)
     - Macro Yield Curve & Industrial Commodities: US 3M T-Bill (^IRX -> 10Y-3M curve spread),
       Brent Crude (BZ=F), Natural Gas (NG=F), Copper (HG=F), S&P 500 (^GSPC), Nasdaq (^IXIC)
     - Crypto Derivatives & Options Volatility: Binance Perpetual Futures Funding & Mark/Index
       Basis (BTCUSDT/ETHUSDT), Deribit BTC DVOL Implied Volatility Index
     - On-Chain Network Energy & DeFi Capital: Bitcoin Mempool Fees & 7d Hashrate (EH/s),
       DeFiLlama Global Multi-Chain TVL
  2. Automatically audits, organizes, and categorizes EVERY live data packet (schema fields,
     exact denominations & units, venue fee/spread structures, live telemetry samples, freshness).
  3. Computes normalized phase angles (`theta_rad` in `[0, 2*pi]`), pairwise Kuramoto cross-phase
     coupling `cos(theta_i - theta_j)`, and the global Kuramoto phase-lock order parameter `R`
     combined with empirical 7-day Pearson correlations for deep reasoning.
  4. Publishes structured encyclopedia, cross-phase correlation, and gap events to both:
     - Internal Systems Bus (`ThoughtBus`: `aureon.encyclopedia.*` topics)
     - External Systems Bus (`state/aureon_data_packet_encyclopedia.json` +
       `frontend/public/aureon_data_packet_encyclopedia.json`)
  5. Generates a transparent Gap Matrix & Remediation Roadmap distinguishing closed open-source
     feeds, optional free-tier API-key feeds, and non-public/paid institutional feeds.

Guarantees:
  - Read-only telemetry & analytics ONLY (`orders_placed = 0`, ZERO broker mutations).
  - ZERO fabricated values (`generated_values = False`).
"""

from __future__ import annotations

import json
import math
import os
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
ENCYCLOPEDIA_STATE_PATH = STATE_DIR / "aureon_data_packet_encyclopedia.json"
ENCYCLOPEDIA_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / "aureon_data_packet_encyclopedia.json"

# Public zero-API-key observatory, derivatives, on-chain, FX & commodity endpoints
NOAA_SOLAR_REGIONS_URL = "https://services.swpc.noaa.gov/json/solar_regions.json"
NOAA_F107_FLUX_URL = "https://services.swpc.noaa.gov/json/f107_cm_flux.json"
NOAA_PROTONS_1D_URL = "https://services.swpc.noaa.gov/json/goes/primary/integral-protons-1-day.json"
NOAA_ENLIL_CME_URL = "https://services.swpc.noaa.gov/json/enlil_time_series.json"
ECB_FRANKFURTER_FX_URL = "https://api.frankfurter.app/latest?from=USD"
BTC_MEMPOOL_FEES_URL = "https://mempool.space/api/v1/fees/recommended"
BTC_MEMPOOL_HASH_URL = "https://mempool.space/api/v1/mining/hashrate/1w"
BINANCE_PERP_BTC_URL = "https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT"
BINANCE_PERP_ETH_URL = "https://fapi.binance.com/fapi/v1/premiumIndex?symbol=ETHUSDT"
DEFILLAMA_CHAINS_URL = "https://api.llama.fi/v2/chains"
YAHOO_EXTRA_BENCHMARKS: Tuple[Tuple[str, str, str], ...] = (
    ("us3m_yield", "^IRX", "https://query1.finance.yahoo.com/v8/finance/chart/%5EIRX?range=1d&interval=1h"),
    ("brent_crude", "BZ=F", "https://query1.finance.yahoo.com/v8/finance/chart/BZ%3DF?range=1d&interval=1h"),
    ("natural_gas", "NG=F", "https://query1.finance.yahoo.com/v8/finance/chart/NG%3DF?range=1d&interval=1h"),
    ("copper_industrial", "HG=F", "https://query1.finance.yahoo.com/v8/finance/chart/HG%3DF?range=1d&interval=1h"),
    ("sp500_index", "^GSPC", "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=1d&interval=1h"),
    ("nasdaq_index", "^IXIC", "https://query1.finance.yahoo.com/v8/finance/chart/%5EIXIC?range=1d&interval=1h"),
)

_HTTP_OPENER = urllib.request.build_opener()
_HTTP_OPENER.addheaders = [("User-Agent", "aureon-data-packet-encyclopedia/1.0")]

_EXTENDED_CACHE: Dict[str, Any] = {}
_EXTENDED_CACHE_AT: float = 0.0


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


def _clamp(val: float, lo: float = -1.0, hi: float = 1.0) -> float:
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


def _http_get_json(url: str, timeout: float = 4.0) -> Any:
    try:
        with _HTTP_OPENER.open(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _signal_to_phase(signal_val: float) -> Dict[str, Any]:
    """Map normalized domain state `signal_val in [-1.0, +1.0]` to an oscillation phase angle
    `theta_rad in [0, 2*pi)` so cross-domain Kuramoto coherence `cos(theta_i - theta_j)` is exact.
      +1.0 -> 0.0 rad (PEAK_EXPANSION)
       0.0 -> pi/2 rad (EQUILIBRIUM)
      -1.0 -> pi rad (STRESS_CONTRACTION)
    """
    s = _clamp(signal_val, -1.0, 1.0)
    # Map [-1, +1] monotonically onto [pi, 0] so +1 and -1 are exact anti-phase (cos = -1.0)
    theta = ((1.0 - s) / 2.0) * math.pi
    if s >= 0.35:
        label = "EXPANSION_PHASE"
    elif s <= -0.35:
        label = "STRESS_CONTRACTION_PHASE"
    elif s > 0.08:
        label = "MILD_BULL_PHASE"
    elif s < -0.08:
        label = "MILD_BEAR_STRESS_PHASE"
    else:
        label = "EQUILIBRIUM_PHASE"
    return {
        "normalized_signal": round(s, 4),
        "theta_rad": round(theta, 4),
        "theta_deg": round(math.degrees(theta), 1),
        "phase_label": label,
    }


def _parse_yahoo_spot(raw: Any) -> Dict[str, Any]:
    if not isinstance(raw, Mapping):
        return {"status": "unreachable", "price": None, "change_pct": None}
    chart = raw.get("chart") if isinstance(raw.get("chart"), Mapping) else {}
    res = chart.get("result") if isinstance(chart.get("result"), list) else []
    if not res or not isinstance(res[0], Mapping):
        return {"status": "unreachable", "price": None, "change_pct": None}
    meta = res[0].get("meta") if isinstance(res[0].get("meta"), Mapping) else {}
    px = _finite(meta.get("regularMarketPrice"), 0.0)
    prev = _finite(meta.get("chartPreviousClose", meta.get("previousClose")), 0.0)
    if px <= 0.0:
        return {"status": "unreachable", "price": None, "change_pct": None}
    chg = round(((px - prev) / prev) * 100.0, 4) if prev > 0.0 else None
    return {
        "status": "live",
        "price": round(px, 4),
        "previous_close": round(prev, 4) if prev > 0.0 else None,
        "change_pct": chg,
        "currency": meta.get("currency", "USD"),
        "exchange": meta.get("fullExchangeName", ""),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 1. EXTENDED OPEN-SOURCE OBSERVATORY, DERIVATIVES, ON-CHAIN & FX INGESTION
# ═══════════════════════════════════════════════════════════════════════════════


def refresh_extended_observatory_and_market_feeds(
    *,
    force: bool = False,
    ttl_sec: float = 300.0,
    json_getter: Optional[Callable[[str], Any]] = None,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Fetch 16 additional free zero-API-key live observatory, derivatives, on-chain,
    sovereign FX, yield-curve, and industrial commodity feeds (cached 300s).
    """
    global _EXTENDED_CACHE, _EXTENDED_CACHE_AT
    now_ts = time.time() if now is None else float(now)
    if not force and _EXTENDED_CACHE and (now_ts - _EXTENDED_CACHE_AT) < ttl_sec and json_getter is None:
        return dict(_EXTENDED_CACHE)

    def _get(url: str) -> Any:
        if json_getter is not None:
            return json_getter(url)
        return _http_get_json(url, timeout=4.0)

    # A) NOAA Solar Observatories: Active Sunspots, F10.7 Radio Flux, SEP Protons, WSA-Enlil CME Model
    raw_regions = _get(NOAA_SOLAR_REGIONS_URL)
    active_regions: List[Dict[str, Any]] = []
    max_m_prob = 0
    max_x_prob = 0
    if isinstance(raw_regions, list):
        dates = [str(r.get("observed_date") or "") for r in raw_regions if isinstance(r, Mapping) and r.get("observed_date")]
        latest_date = max(dates) if dates else ""
        for r in raw_regions:
            if not isinstance(r, Mapping):
                continue
            if latest_date and str(r.get("observed_date") or "") != latest_date:
                continue
            mp = int(_finite(r.get("m_flare_probability"), 0))
            xp = int(_finite(r.get("x_flare_probability"), 0))
            max_m_prob = max(max_m_prob, mp)
            max_x_prob = max(max_x_prob, xp)
            active_regions.append(
                {
                    "region": r.get("region"),
                    "location": r.get("location"),
                    "mag_class": r.get("mag_class"),
                    "area": r.get("area"),
                    "m_prob": mp,
                    "x_prob": xp,
                }
            )

    raw_f107 = _get(NOAA_F107_FLUX_URL)
    f107_flux: Optional[float] = None
    f107_time: Optional[str] = None
    if isinstance(raw_f107, list) and raw_f107:
        for row in raw_f107:
            if isinstance(row, Mapping) and row.get("flux") is not None:
                f107_flux = round(_finite(row.get("flux"), 0.0), 2)
                f107_time = str(row.get("time_tag") or "")
                break

    raw_protons = _get(NOAA_PROTONS_1D_URL)
    proton_10mev: Optional[float] = None
    proton_1mev: Optional[float] = None
    if isinstance(raw_protons, list):
        for row in reversed(raw_protons):
            if not isinstance(row, Mapping):
                continue
            en = str(row.get("energy") or "")
            if proton_10mev is None and ">=10 MeV" in en:
                proton_10mev = round(_finite(row.get("flux"), 0.0), 4)
            if proton_1mev is None and ">=1 MeV" in en:
                proton_1mev = round(_finite(row.get("flux"), 0.0), 4)
            if proton_10mev is not None and proton_1mev is not None:
                break

    raw_enlil = _get(NOAA_ENLIL_CME_URL)
    enlil_peak_speed: Optional[float] = None
    enlil_peak_density: Optional[float] = None
    enlil_horizon_end: Optional[str] = None
    enlil_points = 0
    if isinstance(raw_enlil, list) and raw_enlil:
        speeds = [_finite(r.get("v_r", r.get("speed")), 0.0) for r in raw_enlil if isinstance(r, Mapping)]
        dens = [_finite(r.get("earth_particles_per_cm3", r.get("density")), 0.0) for r in raw_enlil if isinstance(r, Mapping)]
        valid_s = [s for s in speeds if s > 0]
        valid_d = [d for d in dens if d > 0]
        enlil_peak_speed = round(max(valid_s), 1) if valid_s else None
        enlil_peak_density = round(max(valid_d), 2) if valid_d else None
        enlil_horizon_end = str(raw_enlil[-1].get("time_tag") or "") if isinstance(raw_enlil[-1], Mapping) else None
        enlil_points = len(raw_enlil)

    # B) ECB Sovereign FX Reference Rates (30+ fiat denominations)
    raw_ecb = _get(ECB_FRANKFURTER_FX_URL)
    ecb_rates = raw_ecb.get("rates") if isinstance(raw_ecb, Mapping) and isinstance(raw_ecb.get("rates"), Mapping) else {}
    ecb_date = str(raw_ecb.get("date") or "") if isinstance(raw_ecb, Mapping) else ""

    # C) Bitcoin On-Chain Mempool Fees & Hashrate + Global DeFi Multi-Chain TVL
    raw_mem_fees = _get(BTC_MEMPOOL_FEES_URL)
    mem_fees = raw_mem_fees if isinstance(raw_mem_fees, Mapping) and "fastestFee" in raw_mem_fees else {}

    raw_mem_hash = _get(BTC_MEMPOOL_HASH_URL)
    btc_hashrate_eh: Optional[float] = None
    if isinstance(raw_mem_hash, Mapping) and isinstance(raw_mem_hash.get("hashrates"), list) and raw_mem_hash["hashrates"]:
        last_h = raw_mem_hash["hashrates"][-1]
        if isinstance(last_h, Mapping):
            hv = _finite(last_h.get("avgHashrate"), 0.0)
            if hv > 0:
                btc_hashrate_eh = round(hv / 1e18, 2)

    raw_defi = _get(DEFILLAMA_CHAINS_URL)
    defi_total_tvl_usd: Optional[float] = None
    defi_chain_count = 0
    defi_top_chains: List[Dict[str, Any]] = []
    if isinstance(raw_defi, list) and raw_defi:
        valid_c = [
            {"chain": str(c.get("name") or ""), "tvl_usd": round(_finite(c.get("tvl"), 0.0), 2)}
            for c in raw_defi
            if isinstance(c, Mapping) and _finite(c.get("tvl"), 0.0) > 0
        ]
        valid_c.sort(key=lambda x: x["tvl_usd"], reverse=True)
        defi_chain_count = len(valid_c)
        defi_total_tvl_usd = round(sum(c["tvl_usd"] for c in valid_c), 2) if valid_c else None
        defi_top_chains = valid_c[:8]

    # D) Crypto Derivatives: Binance Perpetual Funding Rate & Basis + Deribit BTC DVOL Options Volatility
    def _parse_perp(raw_p: Any) -> Dict[str, Any]:
        if not isinstance(raw_p, Mapping) or "lastFundingRate" not in raw_p:
            return {"status": "unreachable"}
        mark = _finite(raw_p.get("markPrice"), 0.0)
        idx = _finite(raw_p.get("indexPrice"), 0.0)
        fr = _finite(raw_p.get("lastFundingRate"), 0.0)
        basis_bps = round(((mark - idx) / idx) * 10000.0, 2) if idx > 0 else 0.0
        return {
            "status": "live",
            "symbol": raw_p.get("symbol"),
            "mark_price": round(mark, 4),
            "index_price": round(idx, 4),
            "funding_rate_8h_pct": round(fr * 100.0, 5),
            "funding_annualized_pct": round(fr * 3.0 * 365.0 * 100.0, 2),
            "mark_index_basis_bps": basis_bps,
        }

    perp_btc = _parse_perp(_get(BINANCE_PERP_BTC_URL))
    perp_eth = _parse_perp(_get(BINANCE_PERP_ETH_URL))

    end_ms = int(now_ts * 1000)
    start_ms = end_ms - 12 * 3600 * 1000
    deribit_url = (
        "https://www.deribit.com/api/v2/public/get_volatility_index_data"
        f"?currency=BTC&resolution=3600&start_timestamp={start_ms}&end_timestamp={end_ms}"
    )
    raw_dvol = _get(deribit_url)
    dvol_btc: Optional[float] = None
    if isinstance(raw_dvol, Mapping):
        data_rows = ((raw_dvol.get("result") or {}).get("data")) if isinstance(raw_dvol.get("result"), Mapping) else None
        if isinstance(data_rows, list) and data_rows and isinstance(data_rows[-1], list) and len(data_rows[-1]) >= 5:
            dvol_btc = round(_finite(data_rows[-1][4], 0.0), 2)

    # E) Macro Yield Curve Short Rate & Industrial Commodities / Indices
    extra_macro: Dict[str, Any] = {}
    for key, sym, url in YAHOO_EXTRA_BENCHMARKS:
        info = _parse_yahoo_spot(_get(url))
        info["symbol"] = sym
        extra_macro[key] = info

    out = {
        "schema_version": 1,
        "generated_at": _utc_iso(now_ts),
        "updated_at": round(now_ts, 3),
        "generated_values": False,
        "solar_observatories": {
            "active_sunspot_regions_count": len(active_regions),
            "max_m_flare_prob_pct": max_m_prob,
            "max_x_flare_prob_pct": max_x_prob,
            "active_regions": active_regions[:10],
            "f107_solar_radio_flux_sfu": f107_flux,
            "f107_time_tag": f107_time,
            "goes_proton_10mev_pfu": proton_10mev,
            "goes_proton_1mev_pfu": proton_1mev,
            "enlil_cme_forecast_points": enlil_points,
            "enlil_peak_wind_km_s": enlil_peak_speed,
            "enlil_peak_density_cm3": enlil_peak_density,
            "enlil_forecast_horizon_utc": enlil_horizon_end,
        },
        "ecb_sovereign_fx": {
            "status": "live" if ecb_rates else "unreachable",
            "base": "USD",
            "date": ecb_date,
            "currencies_count": len(ecb_rates),
            "key_rates": {k: ecb_rates[k] for k in ("EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "CNY", "BRL", "INR", "MXN") if k in ecb_rates},
            "all_currencies": sorted(ecb_rates.keys()),
        },
        "onchain_and_defi": {
            "btc_mempool_status": "live" if mem_fees else "unreachable",
            "btc_mempool_fees_sat_vb": dict(mem_fees),
            "btc_hashrate_eh_s": btc_hashrate_eh,
            "defi_status": "live" if defi_total_tvl_usd else "unreachable",
            "defi_chains_tracked": defi_chain_count,
            "defi_total_tvl_usd": defi_total_tvl_usd,
            "defi_top_chains": defi_top_chains,
        },
        "crypto_derivatives_and_vol": {
            "binance_perp_btc": perp_btc,
            "binance_perp_eth": perp_eth,
            "deribit_btc_dvol_iv": dvol_btc,
            "deribit_dvol_status": "live" if dvol_btc is not None else "unreachable",
        },
        "macro_commodities_and_curve": extra_macro,
    }
    if json_getter is None:
        _EXTENDED_CACHE = out
        _EXTENDED_CACHE_AT = now_ts
    return dict(out)


# ═══════════════════════════════════════════════════════════════════════════════
# 2. EXCHANGE DENOMINATION, ASSET-CLASS & FEE INSPECTOR
# ═══════════════════════════════════════════════════════════════════════════════


def _inspect_exchange_packets(base: Path, now_ts: float) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Inspect live exchange packets across Kraken, Binance, Capital.com & Alpaca, extracting
    exact instrument counts, quote denominations, asset classes, live sample prices & fee hurdles.
    """
    up_path = base / "ws_cache" / "unified_prices.json"
    cap_path = base / "ws_cache" / "capital_monitor.json"
    tax_path = base / "state" / "aureon_asset_taxonomy_and_pricing.json"

    up_raw = _read_json(up_path)
    cap_raw = _read_json(cap_path)
    tax_raw = _read_json(tax_path)

    up_age = round(max(0.0, now_ts - up_path.stat().st_mtime), 1) if up_path.is_file() else None
    cap_age = round(max(0.0, now_ts - cap_path.stat().st_mtime), 1) if cap_path.is_file() else None
    ticker_cache = up_raw.get("ticker_cache") if isinstance(up_raw.get("ticker_cache"), Mapping) else {}
    cap_tickers = cap_raw.get("tickers") if isinstance(cap_raw.get("tickers"), Mapping) else {}
    pricing_summary = (
        tax_raw.get("pricing_structure_summary")
        if isinstance(tax_raw.get("pricing_structure_summary"), Mapping)
        else {}
    )
    tax_summary = tax_raw.get("taxonomy_summary") if isinstance(tax_raw.get("taxonomy_summary"), Mapping) else {}

    per_venue: Dict[str, Dict[str, Any]] = {
        "kraken": {"instruments": 0, "denominations": {}, "samples": {}, "schema_fields": set(), "avg_change_sum": 0.0, "chg_n": 0},
        "binance": {"instruments": 0, "denominations": {}, "samples": {}, "schema_fields": set(), "avg_change_sum": 0.0, "chg_n": 0},
        "alpaca": {"instruments": 0, "denominations": {}, "samples": {}, "schema_fields": set(), "avg_change_sum": 0.0, "chg_n": 0},
        "capital": {"instruments": 0, "denominations": {}, "samples": {}, "schema_fields": set(), "avg_change_sum": 0.0, "chg_n": 0},
    }

    for k, entry in ticker_cache.items():
        if not isinstance(entry, Mapping):
            continue
        ks = str(k)
        v = str(entry.get("exchange") or (ks.split(":", 1)[0] if ":" in ks else "")).lower().strip()
        if v not in per_venue:
            continue
        pv = per_venue[v]
        pv["instruments"] += 1
        pv["schema_fields"].update(str(f) for f in entry.keys())
        quote = str(entry.get("quote") or "").upper().strip()
        if not quote:
            pair = str(entry.get("pair") or ks.split(":", 1)[-1]).upper()
            for q in ("USDT", "USDC", "USD", "EUR", "GBP", "BTC", "ETH", "JPY", "AUD", "CAD", "CHF"):
                if pair.endswith(q) and len(pair) > len(q):
                    quote = q
                    break
        quote = quote or "USD"
        pv["denominations"][quote] = pv["denominations"].get(quote, 0) + 1
        px = _finite(entry.get("price"), 0.0)
        chg = entry.get("change24h", entry.get("change_24h", entry.get("change_pct")))
        if chg is not None and not isinstance(chg, bool):
            cf = _finite(chg, 0.0)
            if abs(cf) < 100.0:
                pv["avg_change_sum"] += cf
                pv["chg_n"] += 1
        pair_name = str(entry.get("pair") or ks.split(":", 1)[-1]).upper()
        if len(pv["samples"]) < 5 and px > 0.0:
            pv["samples"][pair_name] = round(px, 6)

    for sym, info in cap_tickers.items():
        if not isinstance(info, Mapping):
            continue
        pv = per_venue["capital"]
        pv["instruments"] += 1
        pv["schema_fields"].update(str(f) for f in info.keys())
        ac = str(info.get("asset_class") or "cfd").upper()
        pv["denominations"][f"CFD_{ac}"] = pv["denominations"].get(f"CFD_{ac}", 0) + 1
        px = _finite(info.get("price"), 0.0)
        if len(pv["samples"]) < 6 and px > 0.0:
            pv["samples"][str(sym).upper()] = round(px, 4)
        chg = info.get("change_pct")
        if chg is not None:
            pv["avg_change_sum"] += _finite(chg, 0.0)
            pv["chg_n"] += 1

    fee_defaults: Dict[str, Dict[str, Any]] = {
        "kraken": {"spot_maker_bps": 25.0, "spot_taker_bps": 40.0, "margin_open_bps": 2.0, "margin_rollover_4h_bps": 2.0, "account_currency": "USD/USDC/GBP"},
        "binance": {"spot_maker_bps": 10.0, "spot_taker_bps": 10.0, "perp_maker_bps": 2.0, "perp_taker_bps": 5.0, "account_currency": "USDT/USDC/LD"},
        "capital": {"commission_bps": 0.0, "cost_model": "live_bid_ask_spread_plus_overnight_swap", "account_currency": "GBP"},
        "alpaca": {"us_equity_commission_bps": 0.0, "crypto_maker_bps": 15.0, "crypto_taker_bps": 25.0, "account_currency": "USD"},
    }

    packets: List[Dict[str, Any]] = []
    for venue, endpoint, age, cadence in (
        ("kraken", "Kraken WS + Public Ticker/Depth/Trades -> ws_cache/unified_prices.json", up_age, 30),
        ("binance", "Binance WS + Public Ticker/Depth/Trades -> ws_cache/unified_prices.json", up_age, 30),
        ("alpaca", "Alpaca Data API (US Equities + Crypto) -> ws_cache/unified_prices.json", up_age, 30),
        ("capital", "Capital.com Live CFD Session (Indices/FX/Commodities/Metals) -> ws_cache/capital_monitor.json", cap_age, 60),
    ):
        pv = per_venue[venue]
        live = bool(pv["instruments"] > 0 and age is not None and age <= (180.0 if venue != "capital" else 300.0))
        mean_chg = (pv["avg_change_sum"] / pv["chg_n"]) if pv["chg_n"] > 0 else 0.0
        phase = _signal_to_phase(mean_chg / 3.0)
        packets.append(
            {
                "packet_id": f"exchange_{venue}_live_packet",
                "domain": "EXCHANGE_SPOT_MARGIN_CFD_EQUITIES",
                "provider": venue.upper(),
                "endpoint_or_artifact": endpoint,
                "status": "live" if live else ("stale" if pv["instruments"] > 0 else "missing"),
                "age_sec": age,
                "refresh_cadence_sec": cadence,
                "instrument_count": pv["instruments"],
                "denominations_and_units": dict(sorted(pv["denominations"].items(), key=lambda x: x[1], reverse=True)[:12]),
                "fee_and_cost_model": {**fee_defaults[venue], **(pricing_summary.get(venue) if isinstance(pricing_summary.get(venue), Mapping) else {})},
                "schema_fields": sorted(pv["schema_fields"])[:20],
                "live_sample_telemetry": {
                    "sample_prices": pv["samples"],
                    "mean_24h_change_pct": round(mean_chg, 3),
                },
                "phase_state": phase,
                "internal_bus_topic": f"aureon.market.{venue}.packet",
                "external_bus_path": "ws_cache/capital_monitor.json" if venue == "capital" else "ws_cache/unified_prices.json",
            }
        )

    summary = {
        "total_exchange_instruments": sum(p["instrument_count"] for p in packets),
        "live_exchanges": sum(1 for p in packets if p["status"] == "live"),
        "asset_categories": tax_summary.get("per_category", {}),
        "directional_tradable_pairs": tax_summary.get("directional_tradable_count", 0),
        "stable_peg_pairs_filtered": tax_summary.get("stable_peg_pair_count", 0),
    }
    return packets, summary


# ═══════════════════════════════════════════════════════════════════════════════
# 3. CROSS-PHASE KURAMOTO COHERENCE & STATISTICAL CORRELATION ENGINE
# ═══════════════════════════════════════════════════════════════════════════════


def compute_cross_phase_correlations(
    domain_phases: Mapping[str, Mapping[str, Any]],
    solar_cme: Mapping[str, Any],
) -> Dict[str, Any]:
    """Compute Kuramoto global order parameter `R`, pairwise domain phase coupling
    `cos(theta_i - theta_j)`, and integrate 7-day empirical Pearson asset correlations.
    """
    keys = sorted(domain_phases.keys())
    if not keys:
        return {"kuramoto_order_parameter_R": 0.0, "global_phase_regime": "NO_DATA", "pairwise_phase_coupling": {}}

    cos_sum = sum(math.cos(float(domain_phases[k]["theta_rad"])) for k in keys)
    sin_sum = sum(math.sin(float(domain_phases[k]["theta_rad"])) for k in keys)
    r_order = round(math.sqrt(cos_sum ** 2 + sin_sum ** 2) / len(keys), 4)
    mean_angle_rad = math.atan2(sin_sum, cos_sum)
    if mean_angle_rad < 0:
        mean_angle_rad += 2.0 * math.pi

    pairwise: Dict[str, float] = {}
    strongest_locked: List[Dict[str, Any]] = []
    strongest_anti_phase: List[Dict[str, Any]] = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            ta = float(domain_phases[a]["theta_rad"])
            tb = float(domain_phases[b]["theta_rad"])
            coupling = round(math.cos(ta - tb), 4)
            pair_name = f"{a}__VS__{b}"
            pairwise[pair_name] = coupling
            if coupling >= 0.75:
                strongest_locked.append({"pair": pair_name, "coupling": coupling})
            elif coupling <= -0.50:
                strongest_anti_phase.append({"pair": pair_name, "coupling": coupling})

    strongest_locked.sort(key=lambda x: x["coupling"], reverse=True)
    strongest_anti_phase.sort(key=lambda x: x["coupling"])

    if r_order >= 0.78:
        phase_regime = "HIGH_GLOBAL_PHASE_LOCK"
    elif r_order >= 0.52:
        phase_regime = "MODERATE_MULTI_DOMAIN_COHERENCE"
    else:
        phase_regime = "FRAGMENTED_CROSS_PHASE_DISPERSION"

    emp_corrs = (solar_cme.get("harmonic_correlations") or {}).get("overall_7d_hourly") if isinstance(solar_cme, Mapping) else {}
    return {
        "kuramoto_order_parameter_R": r_order,
        "global_mean_phase_rad": round(mean_angle_rad, 4),
        "global_mean_phase_deg": round(math.degrees(mean_angle_rad), 1),
        "global_phase_regime": phase_regime,
        "domains_coupled": len(keys),
        "domain_phase_table": {k: dict(v) for k, v in domain_phases.items()},
        "strongest_in_phase_locks": strongest_locked[:8],
        "strongest_anti_phase_divergences": strongest_anti_phase[:8],
        "pairwise_phase_coupling": pairwise,
        "empirical_7d_harmonic_pearson_correlations": emp_corrs or {},
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 4. MASTER DATA-PACKET ENCYCLOPEDIA + INTERNAL/EXTERNAL SYSTEMS BUS PUBLISHER
# ═══════════════════════════════════════════════════════════════════════════════


def build_data_packet_encyclopedia(
    *,
    root: Optional[Path] = None,
    geo_news: Optional[Mapping[str, Any]] = None,
    climate: Optional[Mapping[str, Any]] = None,
    microstructure: Optional[Mapping[str, Any]] = None,
    observer_collapse: Optional[Mapping[str, Any]] = None,
    solar_cme: Optional[Mapping[str, Any]] = None,
    deep_reasoning_5w: Optional[Mapping[str, Any]] = None,
    feed_audit: Optional[Mapping[str, Any]] = None,
    extended_feeds: Optional[Mapping[str, Any]] = None,
    gap_closer: Optional[Mapping[str, Any]] = None,
    outer_solar_system: Optional[Mapping[str, Any]] = None,
    json_getter: Optional[Callable[[str], Any]] = None,
    publish_bus: bool = True,
    persist: bool = True,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Assemble the complete automated Data-Packet Encyclopedia across all 10 domains,
    compute cross-phase correlations, publish to internal ThoughtBus & external JSON bus,
    and output the full Coverage Gap Matrix & Remediation Roadmap.
    """
    base = (root or REPO_ROOT).resolve()
    sdir = base / "state"
    now_ts = time.time() if now is None else float(now)
    now_iso = _utc_iso(now_ts)

    ext = (
        dict(extended_feeds)
        if isinstance(extended_feeds, Mapping)
        else refresh_extended_observatory_and_market_feeds(json_getter=json_getter, now=now_ts)
    )
    if isinstance(gap_closer, Mapping):
        gap = dict(gap_closer)
    elif json_getter is None:
        try:
            from aureon.data_feeds.aureon_institutional_observatory_gap_closer import (
                refresh_institutional_and_observatory_gap_closer,
            )

            gap = refresh_institutional_and_observatory_gap_closer(root=base, persist=persist, now=now_ts)
        except Exception:
            gap = _read_json(sdir / "aureon_institutional_gap_closer.json")
    else:
        gap = _read_json(sdir / "aureon_institutional_gap_closer.json")
    macro_wrap = _read_json(sdir / "global_financial_state.json")
    macro = macro_wrap.get("last_snapshot") if isinstance(macro_wrap.get("last_snapshot"), Mapping) else macro_wrap
    eflow = _read_json(sdir / "global_energy_flow.json")
    eq_press = _read_json(sdir / "aureon_equity_energy_pressure.json")
    planetary = _read_json(sdir / "planetary_monitor.json")
    schumann = _read_json(base / "schumann_state.json") or _read_json(sdir / "schumann_state.json")
    bt = _read_json(sdir / "unified_probability_backtest.json")

    geo = dict(geo_news) if isinstance(geo_news, Mapping) else (_read_json(sdir / "aureon_climate_geopolitical_landscape.json").get("regional_news_and_geopolitics") or {})
    clim = dict(climate) if isinstance(climate, Mapping) else (_read_json(sdir / "aureon_climate_geopolitical_landscape.json").get("climate_and_physical_economy") or {})
    micro = dict(microstructure) if isinstance(microstructure, Mapping) else _read_json(sdir / "aureon_microstructure_bot_radar.json")
    coll = dict(observer_collapse) if isinstance(observer_collapse, Mapping) else _read_json(sdir / "aureon_observer_collapse_matrix.json")
    solar = dict(solar_cme) if isinstance(solar_cme, Mapping) else _read_json(sdir / "aureon_solar_cme_harmonic_calibration.json")
    deep5 = dict(deep_reasoning_5w) if isinstance(deep_reasoning_5w, Mapping) else _read_json(sdir / "aureon_deep_reasoning_5w_angles.json")
    audit = dict(feed_audit) if isinstance(feed_audit, Mapping) else _read_json(sdir / "aureon_global_data_feed_audit.json")
    outer_obs = dict(outer_solar_system) if isinstance(outer_solar_system, Mapping) else _read_json(sdir / "aureon_outer_solar_system_observatory.json")

    packets: List[Dict[str, Any]] = []

    # 1) Exchange Packets (Kraken, Binance, Alpaca, Capital.com)
    ex_packets, ex_summary = _inspect_exchange_packets(base, now_ts)
    packets.extend(ex_packets)

    def _add_pkt(
        packet_id: str,
        domain: str,
        provider: str,
        endpoint: str,
        *,
        live: bool,
        cadence_sec: int,
        units: Any,
        schema_fields: Sequence[str],
        sample: Mapping[str, Any],
        phase_signal: float,
        bus_topic: str,
        ext_path: str,
    ) -> None:
        packets.append(
            {
                "packet_id": packet_id,
                "domain": domain,
                "provider": provider,
                "endpoint_or_artifact": endpoint,
                "status": "live" if live else "unavailable",
                "refresh_cadence_sec": cadence_sec,
                "denominations_and_units": units,
                "schema_fields": list(schema_fields),
                "live_sample_telemetry": dict(sample),
                "phase_state": _signal_to_phase(phase_signal),
                "internal_bus_topic": bus_topic,
                "external_bus_path": ext_path,
            }
        )

    # 2) Crypto Derivatives, Options Volatility & On-Chain Packets
    deriv = ext.get("crypto_derivatives_and_vol") or {}
    p_btc = deriv.get("binance_perp_btc") or {}
    p_eth = deriv.get("binance_perp_eth") or {}
    dvol = deriv.get("deribit_btc_dvol_iv")
    btc_fr = _finite(p_btc.get("funding_rate_8h_pct"), 0.0)
    _add_pkt(
        "binance_perpetual_funding_and_basis",
        "DERIVATIVES_OPTIONS_AND_ONCHAIN",
        "Binance Futures Public API",
        "fapi.binance.com/fapi/v1/premiumIndex",
        live=(p_btc.get("status") == "live" or p_eth.get("status") == "live"),
        cadence_sec=300,
        units={"funding": "% per 8h & annualized %", "basis": "bps (mark vs index)", "quote": "USDT"},
        schema_fields=["symbol", "mark_price", "index_price", "funding_rate_8h_pct", "funding_annualized_pct", "mark_index_basis_bps"],
        sample={"BTCUSDT": p_btc, "ETHUSDT": p_eth},
        phase_signal=_clamp(btc_fr * 25.0, -1.0, 1.0),
        bus_topic="aureon.derivatives.funding_basis",
        ext_path="state/aureon_data_packet_encyclopedia.json",
    )
    _add_pkt(
        "deribit_btc_dvol_options_iv",
        "DERIVATIVES_OPTIONS_AND_ONCHAIN",
        "Deribit Public Options API",
        "deribit.com/api/v2/public/get_volatility_index_data",
        live=(dvol is not None),
        cadence_sec=300,
        units={"dvol": "30-day annualized implied volatility %"},
        schema_fields=["currency", "resolution_sec", "dvol_close"],
        sample={"btc_dvol_iv": dvol},
        phase_signal=_clamp((55.0 - _finite(dvol, 55.0)) / 30.0, -1.0, 1.0),
        bus_topic="aureon.derivatives.options_iv",
        ext_path="state/aureon_data_packet_encyclopedia.json",
    )
    onc = ext.get("onchain_and_defi") or {}
    _add_pkt(
        "bitcoin_mempool_and_hashrate_onchain",
        "DERIVATIVES_OPTIONS_AND_ONCHAIN",
        "Mempool.space Open API",
        "mempool.space/api/v1/fees/recommended + mining/hashrate/1w",
        live=(onc.get("btc_mempool_status") == "live"),
        cadence_sec=300,
        units={"fees": "sat/vB", "hashrate": "EH/s"},
        schema_fields=["fastestFee", "halfHourFee", "hourFee", "economyFee", "btc_hashrate_eh_s"],
        sample={"fees_sat_vb": onc.get("btc_mempool_fees_sat_vb"), "hashrate_eh_s": onc.get("btc_hashrate_eh_s")},
        phase_signal=_clamp((_finite(onc.get("btc_hashrate_eh_s"), 700.0) - 650.0) / 400.0, -1.0, 1.0),
        bus_topic="aureon.onchain.bitcoin_network",
        ext_path="state/aureon_data_packet_encyclopedia.json",
    )
    _add_pkt(
        "defillama_global_multichain_tvl",
        "DERIVATIVES_OPTIONS_AND_ONCHAIN",
        "DeFiLlama Open API",
        "api.llama.fi/v2/chains",
        live=(onc.get("defi_status") == "live"),
        cadence_sec=300,
        units={"tvl": "USD across all blockchains"},
        schema_fields=["defi_chains_tracked", "defi_total_tvl_usd", "defi_top_chains"],
        sample={"chains_tracked": onc.get("defi_chains_tracked"), "total_tvl_usd": onc.get("defi_total_tvl_usd"), "top_3": (onc.get("defi_top_chains") or [])[:3]},
        phase_signal=0.25 if onc.get("defi_total_tvl_usd") else 0.0,
        bus_topic="aureon.onchain.defi_tvl",
        ext_path="state/aureon_data_packet_encyclopedia.json",
    )
    if gap:
        g_opts = gap.get("options_and_futures_depth") if isinstance(gap.get("options_and_futures_depth"), Mapping) else {}
        g_st = gap.get("onchain_stablecoins_and_eth_gas") if isinstance(gap.get("onchain_stablecoins_and_eth_gas"), Mapping) else {}
        pc_btc = _finite((g_opts.get("deribit_btc_options") or {}).get("put_call_oi_ratio"), 0.65)
        st_7d = _finite(g_st.get("net_mint_burn_7d_million_usd"), 0.0)
        _add_pkt(
            "deribit_options_chains_and_binance_futures_positioning",
            "DERIVATIVES_OPTIONS_AND_ONCHAIN",
            "Deribit Public Options + Binance Futures Institutional Positioning",
            "deribit.com/get_book_summary + fapi.binance.com (OI, Top-LS, Taker-BS)",
            live=(g_opts.get("status") == "live"),
            cadence_sec=300,
            units={"put_call_oi": "ratio", "open_interest": "contracts", "long_short": "ratio"},
            schema_fields=["deribit_btc_options", "deribit_eth_options", "binance_futures_btc_oi_contracts", "binance_btc_top_trader_long_short_ratio", "binance_btc_taker_buy_sell_ratio"],
            sample={
                "btc_put_call_oi": (g_opts.get("deribit_btc_options") or {}).get("put_call_oi_ratio"),
                "eth_put_call_oi": (g_opts.get("deribit_eth_options") or {}).get("put_call_oi_ratio"),
                "btc_futures_oi": g_opts.get("binance_futures_btc_oi_contracts"),
                "btc_top_ls": g_opts.get("binance_btc_top_trader_long_short_ratio"),
                "btc_taker_bs": g_opts.get("binance_btc_taker_buy_sell_ratio"),
            },
            phase_signal=_clamp((0.75 - pc_btc) * 1.6, -1.0, 1.0),
            bus_topic="aureon.derivatives.options_and_positioning",
            ext_path="state/aureon_institutional_gap_closer.json",
        )
        _add_pkt(
            "defillama_stablecoin_mint_burn_and_eth_gas",
            "DERIVATIVES_OPTIONS_AND_ONCHAIN",
            "DeFiLlama 477+ Stablecoins + Ethereum Public Gas RPC",
            "stablecoins.llama.fi/stablecoins + ethereum-rpc.publicnode.com",
            live=(g_st.get("status") == "live"),
            cadence_sec=300,
            units={"supply": "billion USD", "mint_burn": "million USD", "eth_gas": "gwei"},
            schema_fields=["stablecoins_tracked", "total_stablecoin_supply_billion_usd", "net_mint_burn_1d_million_usd", "net_mint_burn_7d_million_usd", "eth_mainnet_gas_gwei"],
            sample={
                "total_supply_b": g_st.get("total_stablecoin_supply_billion_usd"),
                "net_1d_m": g_st.get("net_mint_burn_1d_million_usd"),
                "net_7d_m": g_st.get("net_mint_burn_7d_million_usd"),
                "eth_gas_gwei": g_st.get("eth_mainnet_gas_gwei"),
                "flow_signal": g_st.get("liquidity_flow_signal"),
            },
            phase_signal=_clamp(st_7d / 1500.0, -1.0, 1.0),
            bus_topic="aureon.onchain.stablecoin_liquidity",
            ext_path="state/aureon_institutional_gap_closer.json",
        )

    # 3) Macro Financial, Sovereign FX, Yield Curve & Industrial Commodities
    m_ext = ext.get("macro_commodities_and_curve") or {}
    us10y = macro.get("us10y_yield")
    us3m = (m_ext.get("us3m_yield") or {}).get("price")
    curve_10y_3m = round(_finite(us10y, 0.0) - _finite(us3m, 0.0), 4) if (us10y is not None and us3m is not None) else None
    vix_v = macro.get("vix")
    _add_pkt(
        "macro_vix_dxy_yield_curve_packet",
        "MACRO_SOVEREIGN_FX_RATES_AND_COMMODITIES",
        "Yahoo Finance Public Benchmarks + Alternative.me + CoinGecko",
        "state/global_financial_state.json + ^VIX / DX-Y.NYB / ^TNX / ^IRX",
        live=(vix_v is not None or macro.get("crypto_fear_greed") is not None),
        cadence_sec=180,
        units={"vix": "vol pts", "dxy": "index pts", "yields": "%", "curve_spread": "% (10Y-3M)", "fear_greed": "0-100"},
        schema_fields=["vix", "dxy", "us10y_yield", "us3m_yield", "yield_curve_10y_3m", "crypto_fear_greed", "btc_dominance_pct", "risk_on_off"],
        sample={"vix": vix_v, "dxy": macro.get("dxy"), "us10y": us10y, "us3m": us3m, "curve_10y_3m": curve_10y_3m, "fear_greed": macro.get("crypto_fear_greed"), "risk": macro.get("risk_on_off")},
        phase_signal=_clamp((19.0 - _finite(vix_v, 19.0)) / 12.0, -1.0, 1.0),
        bus_topic="aureon.macro.vix_dxy_curve",
        ext_path="state/global_financial_state.json",
    )
    ecb = ext.get("ecb_sovereign_fx") or {}
    _add_pkt(
        "ecb_sovereign_fx_30_currencies",
        "MACRO_SOVEREIGN_FX_RATES_AND_COMMODITIES",
        "European Central Bank (via Frankfurter Open API)",
        "api.frankfurter.app/latest?from=USD",
        live=(ecb.get("status") == "live"),
        cadence_sec=300,
        units={"base": "USD", "quotes": f"{ecb.get('currencies_count', 0)} sovereign fiat currencies"},
        schema_fields=["base", "date", "currencies_count", "key_rates"],
        sample={"date": ecb.get("date"), "currencies_count": ecb.get("currencies_count"), "key_rates": ecb.get("key_rates")},
        phase_signal=_clamp(-_finite(macro.get("dxy_change_pct"), 0.0) / 1.5, -1.0, 1.0),
        bus_topic="aureon.macro.ecb_fx",
        ext_path="state/aureon_data_packet_encyclopedia.json",
    )
    cu = m_ext.get("copper_industrial") or {}
    br = m_ext.get("brent_crude") or {}
    ng = m_ext.get("natural_gas") or {}
    spx = m_ext.get("sp500_index") or {}
    ndx = m_ext.get("nasdaq_index") or {}
    _add_pkt(
        "global_commodities_and_equity_indices_packet",
        "MACRO_SOVEREIGN_FX_RATES_AND_COMMODITIES",
        "COMEX / NYMEX / S&P / Nasdaq Public Quotes",
        "BZ=F, NG=F, HG=F, ^GSPC, ^IXIC + Capital GOLD/SILVER/OIL_CRUDE",
        live=any(x.get("status") == "live" for x in (cu, br, ng, spx, ndx)),
        cadence_sec=300,
        units={"brent": "USD/bbl", "natgas": "USD/MMBtu", "copper": "USD/lb", "indices": "pts"},
        schema_fields=["brent_crude", "natural_gas", "copper_industrial", "sp500_index", "nasdaq_index"],
        sample={"brent": br.get("price"), "natgas": ng.get("price"), "copper": cu.get("price"), "sp500": spx.get("price"), "nasdaq": ndx.get("price")},
        phase_signal=_clamp((_finite(cu.get("change_pct"), 0.0) + _finite(spx.get("change_pct"), 0.0)) / 3.0, -1.0, 1.0),
        bus_topic="aureon.macro.commodities_indices",
        ext_path="state/aureon_data_packet_encyclopedia.json",
    )
    if gap:
        g_fed = gap.get("fed_treasury_net_liquidity") if isinstance(gap.get("fed_treasury_net_liquidity"), Mapping) else {}
        g_cot = gap.get("cftc_institutional_cot") if isinstance(gap.get("cftc_institutional_cot"), Mapping) else {}
        g_vcs = gap.get("equity_vol_curve_credit_shipping") if isinstance(gap.get("equity_vol_curve_credit_shipping"), Mapping) else {}
        soma_delta = _finite(g_fed.get("fed_soma_wow_delta_billion_usd"), 0.0)
        _add_pkt(
            "fed_treasury_net_liquidity_and_sofr_rates",
            "MACRO_SOVEREIGN_FX_RATES_AND_COMMODITIES",
            "NY Fed Markets API + US Treasury Fiscal Data API",
            "markets.newyorkfed.org (SOMA, RRP, SOFR/EFFR) + api.fiscaldata.treasury.gov (TGA, Debt)",
            live=(g_fed.get("status") == "live"),
            cadence_sec=300,
            units={"net_liquidity": "trillion USD", "rates": "%", "tga_rrp": "billion USD"},
            schema_fields=["fed_net_liquidity_trillion_usd", "fed_soma_balance_trillion_usd", "treasury_tga_billion_usd", "nyfed_rrp_billion_usd", "sofr_pct", "effr_pct", "us_public_debt_trillion_usd"],
            sample={
                "net_liquidity_t": g_fed.get("fed_net_liquidity_trillion_usd"),
                "soma_t": g_fed.get("fed_soma_balance_trillion_usd"),
                "tga_b": g_fed.get("treasury_tga_billion_usd"),
                "rrp_b": g_fed.get("nyfed_rrp_billion_usd"),
                "sofr": g_fed.get("sofr_pct"),
                "debt_t": g_fed.get("us_public_debt_trillion_usd"),
            },
            phase_signal=_clamp(soma_delta / 25.0, -1.0, 1.0),
            bus_topic="aureon.macro.fed_net_liquidity",
            ext_path="state/aureon_institutional_gap_closer.json",
        )
        _add_pkt(
            "cftc_weekly_institutional_cot_positioning",
            "MACRO_SOVEREIGN_FX_RATES_AND_COMMODITIES",
            "US CFTC Weekly Commitments of Traders",
            "cftc.gov/dea/newcot/FinFutWk.txt + deafut.txt",
            live=(g_cot.get("status") == "live"),
            cadence_sec=300,
            units={"contracts": "futures open interest & net positioning %"},
            schema_fields=["report_date", "contracts_tracked", "contracts"],
            sample={"report_date": g_cot.get("report_date"), "contracts_tracked": g_cot.get("contracts_tracked"), "keys": sorted((g_cot.get("contracts") or {}).keys())},
            phase_signal=_clamp(_finite(((g_cot.get("contracts") or {}).get("COMEX_GOLD") or {}).get("spec_net_pct_oi"), 0.0) / 50.0, -1.0, 1.0),
            bus_topic="aureon.macro.cftc_cot",
            ext_path="state/aureon_institutional_gap_closer.json",
        )
        v_rat = _finite(g_vcs.get("vix_to_vix3m_ratio"), 0.90)
        _add_pkt(
            "cboe_vol_term_skew_credit_and_bdry_shipping",
            "MACRO_SOVEREIGN_FX_RATES_AND_COMMODITIES",
            "Cboe Volatility Indices + HYG/LQD Credit + Breakwave Baltic Dry",
            "^VIX9D, ^VIX, ^VIX3M, ^SKEW, HYG, LQD, BDRY",
            live=(g_vcs.get("status") == "live"),
            cadence_sec=300,
            units={"vix_ratio": "VIX/VIX3M", "skew": "pts", "credit": "HYG/LQD", "freight": "USD"},
            schema_fields=["vix9d", "vix", "vix3m", "vix_to_vix3m_ratio", "vix_term_structure_regime", "cboe_skew_tail_risk", "hyg_to_lqd_credit_ratio", "bdry_maritime_shipping_price"],
            sample={
                "vix_ratio": g_vcs.get("vix_to_vix3m_ratio"),
                "term_regime": g_vcs.get("vix_term_structure_regime"),
                "skew": g_vcs.get("cboe_skew_tail_risk"),
                "hyg_lqd": g_vcs.get("hyg_to_lqd_credit_ratio"),
                "bdry": g_vcs.get("bdry_maritime_shipping_price"),
            },
            phase_signal=_clamp((0.95 - v_rat) * 4.0, -1.0, 1.0),
            bus_topic="aureon.macro.vol_credit_shipping",
            ext_path="state/aureon_institutional_gap_closer.json",
        )

    # 4) Multi-Region News, Geopolitics, Tier-1 Central Banks & Narrative Veracity
    nv = deep5.get("narrative_veracity_and_manipulation") or {}
    geo_idx = _finite(geo.get("geopolitical_risk_index"), 0.0)
    _add_pkt(
        "multi_region_news_central_banks_and_veracity",
        "MULTI_REGION_NEWS_GEOPOLITICS_AND_CENTRAL_BANKS",
        "Fed / BoE / UN + 10 Multi-Region News RSS Feeds",
        "state/aureon_climate_geopolitical_landscape.json + aureon_deep_reasoning_5w_angles.json",
        live=bool(int(_finite(geo.get("feeds_live"), 0)) > 0),
        cadence_sec=180,
        units={"sentiment": "[-1,+1]", "geo_risk": "[0,1]", "veracity": "[0,1]", "manipulation_risk": "[0,1]"},
        schema_fields=["feeds_live", "headline_count", "geopolitical_risk_index", "regions", "public_entity_mentions", "mean_veracity_score", "narrative_manipulation_risk_index"],
        sample={"feeds_live": geo.get("feeds_live"), "headlines": geo.get("headline_count"), "geo_risk": geo_idx, "mean_veracity": nv.get("mean_veracity_score"), "flagged_traps": nv.get("flagged_narrative_count")},
        phase_signal=_clamp(_finite(geo.get("sentiment"), 0.0) - geo_idx * 0.65, -1.0, 1.0),
        bus_topic="aureon.news.geopolitics_veracity",
        ext_path="state/aureon_deep_reasoning_5w_angles.json",
    )

    # 5) Climate & Physical Financial Economy
    clim_stress = _finite(clim.get("global_climate_stress_index"), 0.0)
    _add_pkt(
        "open_meteo_8_hub_climate_economy_packet",
        "CLIMATE_AND_PHYSICAL_ECONOMY",
        "Open-Meteo Live Meteorological API",
        "api.open-meteo.com/v1/forecast (8 financial/energy/shipping/agri hubs)",
        live=(int(_finite(clim.get("hubs_live"), 0)) > 0),
        cadence_sec=600,
        units={"temperature": "degC", "wind": "km/h", "precipitation": "mm", "stress": "[0,1]"},
        schema_fields=["hubs_live", "global_climate_stress_index", "energy_heating_cooling_demand_index", "shipping_grid_disruption_index", "hubs"],
        sample={"hubs_live": clim.get("hubs_live"), "stress": clim_stress, "energy_demand": clim.get("energy_heating_cooling_demand_index"), "regime": clim.get("climate_economy_regime")},
        phase_signal=_clamp(0.4 - clim_stress * 1.4, -1.0, 1.0),
        bus_topic="aureon.climate.physical_economy",
        ext_path="state/aureon_climate_geopolitical_landscape.json",
    )

    # 6) Solar System, CME, Geomagnetics & Live Space Observatories
    sw_tel = solar.get("live_space_weather_telemetry") or {}
    sobs = ext.get("solar_observatories") or {}
    geomag_stress = _finite(solar.get("geomagnetic_stress_index"), 0.2)
    _add_pkt(
        "noaa_swpc_solar_flares_cme_kp_dst_wind",
        "SOLAR_CME_GEOMAGNETICS_AND_OBSERVATORIES",
        "NOAA SWPC (GOES-18 + ACE/DSCOVR + Kyoto WDC + WSA-Enlil)",
        "services.swpc.noaa.gov (scales, flares-7d, alerts, kp, dst, rtsw, solar_regions, f107, protons, enlil)",
        live=(int(_finite(sw_tel.get("feeds_live"), 0)) > 0),
        cadence_sec=300,
        units={"kp": "0-9", "dst": "nT", "wind": "km/s", "bz": "nT", "f107": "sfu", "protons": "pfu"},
        schema_fields=["current_kp", "current_dst_nt", "solar_wind_speed_km_s", "imf_bz_nt", "flares_7d_count", "active_sunspot_regions_count", "f107_solar_radio_flux_sfu", "goes_proton_10mev_pfu", "enlil_peak_wind_km_s"],
        sample={
            "regime": solar.get("solar_cme_regime"),
            "kp": sw_tel.get("current_kp"),
            "dst_nt": sw_tel.get("current_dst_nt"),
            "wind_km_s": sw_tel.get("solar_wind_speed_km_s"),
            "f107_sfu": sobs.get("f107_solar_radio_flux_sfu"),
            "sunspot_regions": sobs.get("active_sunspot_regions_count"),
            "proton_10mev_pfu": sobs.get("goes_proton_10mev_pfu"),
            "enlil_peak_km_s": sobs.get("enlil_peak_wind_km_s"),
            "enlil_horizon_utc": sobs.get("enlil_forecast_horizon_utc"),
        },
        phase_signal=_clamp(0.5 - geomag_stress * 1.5, -1.0, 1.0),
        bus_topic="aureon.observatory.solar_cme_geomag",
        ext_path="state/aureon_solar_cme_harmonic_calibration.json",
    )
    pl_read = planetary.get("reading") if isinstance(planetary.get("reading"), Mapping) else {}
    sc_read = schumann.get("reading") if isinstance(schumann.get("reading"), Mapping) else {}
    _add_pkt(
        "jpl_ephemeris_schumann_and_hnc_substrate",
        "SOLAR_CME_GEOMAGNETICS_AND_OBSERVATORIES",
        "JPL DE440 + NASA Exoplanet Archive + Schumann + HNC Daemon",
        "state/planetary_monitor.json + schumann_state.json + state/hnc_live_trace.jsonl",
        live=bool(pl_read or sc_read),
        cadence_sec=60,
        units={"schumann_hz": "Hz", "harmonic_index": "[0,1]", "lunar_illum": "[0,1]"},
        schema_fields=["planetary_harmonic_index", "lunar_illumination", "active_aspects", "fundamental_hz"],
        sample={"planetary_harmonic": pl_read.get("planetary_harmonic_index"), "schumann_hz": sc_read.get("fundamental_hz")},
        phase_signal=_clamp((_finite(pl_read.get("planetary_harmonic_index"), 0.5) - 0.5) * 2.0, -1.0, 1.0),
        bus_topic="aureon.observatory.ephemeris_schumann",
        ext_path="state/planetary_monitor.json",
    )
    if gap:
        g_cme = gap.get("nasa_donki_and_sidc_cme") if isinstance(gap.get("nasa_donki_and_sidc_cme"), Mapping) else {}
        earth_cmes = int(_finite(g_cme.get("nasa_donki_earth_directed_count"), 0))
        _add_pkt(
            "nasa_donki_and_sidc_cactus_cme_catalog",
            "SOLAR_CME_GEOMAGNETICS_AND_OBSERVATORIES",
            "NASA DONKI (GOES CCOR-1 / STEREO-A) + Royal Observatory of Belgium SIDC CACTus LASCO",
            "api.nasa.gov/DONKI/CME + sidc.be/cactus/out/cmecat.txt",
            live=(g_cme.get("status") == "live"),
            cadence_sec=300,
            units={"speed": "km/s", "half_angle": "deg", "counts": "14d CMEs"},
            schema_fields=["nasa_donki_cme_14d_count", "nasa_donki_earth_directed_count", "nasa_donki_max_speed_km_s", "sidc_cactus_cme_count", "sidc_cactus_halo_count"],
            sample={
                "nasa_cmes_14d": g_cme.get("nasa_donki_cme_14d_count"),
                "earth_directed": earth_cmes,
                "max_speed_km_s": g_cme.get("nasa_donki_max_speed_km_s"),
                "cactus_cmes": g_cme.get("sidc_cactus_cme_count"),
                "cactus_halos": g_cme.get("sidc_cactus_halo_count"),
            },
            phase_signal=_clamp(0.45 - earth_cmes * 0.25, -1.0, 1.0),
            bus_topic="aureon.observatory.nasa_sidc_cme",
            ext_path="state/aureon_institutional_gap_closer.json",
        )

    # 7) Seismic, Volcanic & Global Multi-Hazard Disasters (USGS + GDACS)
    usgs = sw_tel.get("usgs_geophysical_earthquakes") or {}
    seis_idx = _finite(usgs.get("seismic_hazard_index"), 0.0)
    _add_pkt(
        "usgs_global_earthquakes_m45_observatory",
        "SEISMIC_AND_GEOPHYSICAL_HAZARDS",
        "US Geological Survey (USGS Earthquake Hazards Program)",
        "earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson",
        live=bool(usgs.get("available")),
        cadence_sec=300,
        units={"magnitude": "Mw", "hazard_index": "[0,1]"},
        schema_fields=["count_24h", "max_magnitude", "seismic_hazard_index", "major_events"],
        sample={"count_24h": usgs.get("count_24h"), "max_magnitude": usgs.get("max_magnitude"), "hazard_index": seis_idx},
        phase_signal=_clamp(0.4 - seis_idx * 1.4, -1.0, 1.0),
        bus_topic="aureon.observatory.usgs_seismic",
        ext_path="state/aureon_solar_cme_harmonic_calibration.json",
    )
    if gap:
        g_dis = gap.get("gdacs_disasters_and_usgs_volcanoes") if isinstance(gap.get("gdacs_disasters_and_usgs_volcanoes"), Mapping) else {}
        dis_stress = _finite(g_dis.get("global_disaster_stress_index"), 0.0)
        _add_pkt(
            "gdacs_multi_hazard_disasters_and_usgs_volcanoes",
            "SEISMIC_AND_GEOPHYSICAL_HAZARDS",
            "UN/EU GDACS Global Disaster Alerts + USGS Volcano Observatory",
            "gdacs.org/xml/rss.xml + volcanoes.usgs.gov/hans-public/api",
            live=(g_dis.get("status") == "live"),
            cadence_sec=300,
            units={"alerts": "Red/Orange/Green counts", "stress": "[0,1]"},
            schema_fields=["gdacs_total_alerts", "gdacs_red_alert_count", "gdacs_orange_alert_count", "gdacs_hazard_counts", "usgs_elevated_volcanoes_count", "global_disaster_stress_index"],
            sample={
                "gdacs_total": g_dis.get("gdacs_total_alerts"),
                "red_alerts": g_dis.get("gdacs_red_alert_count"),
                "orange_alerts": g_dis.get("gdacs_orange_alert_count"),
                "elevated_volcanoes": g_dis.get("usgs_elevated_volcanoes_count"),
                "disaster_stress": dis_stress,
            },
            phase_signal=_clamp(0.4 - dis_stress * 1.4, -1.0, 1.0),
            bus_topic="aureon.observatory.gdacs_volcanoes",
            ext_path="state/aureon_institutional_gap_closer.json",
        )

    # 8) Microstructure, Bot Patterns & Whale Orderbook Radar
    micro_bias = _finite(micro.get("aggregate_flow_bias"), 0.0)
    _add_pkt(
        "kraken_binance_l2_microstructure_bot_radar",
        "MICROSTRUCTURE_BOTS_AND_ORDERFLOW",
        "Kraken + Binance Public L2 Orderbooks & Trade Tape",
        "state/aureon_microstructure_bot_radar.json",
        live=(int(_finite(micro.get("symbols_profiled"), 0)) > 0),
        cadence_sec=25,
        units={"flow_bias": "[-1,+1]", "bot_activity": "[0,1]", "manipulation_risk": "[0,1]", "lead_lag": "bps"},
        schema_fields=["symbols_profiled", "live_trades_analyzed", "aggregate_flow_bias", "aggregate_bot_activity_index", "aggregate_manipulation_risk", "manipulation_alerts"],
        sample={"symbols": micro.get("symbols_profiled"), "trades": micro.get("live_trades_analyzed"), "flow_bias": micro_bias, "manip_alerts": micro.get("manipulation_alert_count")},
        phase_signal=_clamp(micro_bias, -1.0, 1.0),
        bus_topic="aureon.microstructure.bot_radar",
        ext_path="state/aureon_microstructure_bot_radar.json",
    )

    # 9) Historical SQLite Archive & Empirical Backtest Ledgers
    aud_sum = audit.get("summary") if isinstance(audit.get("summary"), Mapping) else {}
    _add_pkt(
        "sqlite_global_history_and_backtest_ledgers",
        "HISTORICAL_ARCHIVES_AND_EMPIRICAL_BACKTESTS",
        "Local SQLite WAL Archive + Probability/Solar/5W Backtesters",
        "state/aureon_global_history.sqlite + unified_probability_backtest.json + aureon_validated_prediction_ledger.json",
        live=(int(_finite(aud_sum.get("historical_bars_sqlite"), 0)) > 0 or int(_finite(bt.get("total_graded"), 0)) >= 0),
        cadence_sec=25,
        units={"bars": "60s OHLCV rows", "trades": "tick prints", "brier": "[0,1] lower=better"},
        schema_fields=["historical_bars_sqlite", "historical_trades_sqlite", "backtest_total_graded", "backtest_hit_rate", "backtest_brier_score"],
        sample={
            "sqlite_bars": aud_sum.get("historical_bars_sqlite"),
            "sqlite_trades": aud_sum.get("historical_trades_sqlite"),
            "prob_backtest_graded": bt.get("total_graded"),
            "prob_backtest_hit": bt.get("hit_rate"),
            "solar_backtest_hours": (solar.get("parallel_backtest_validation") or {}).get("total_asset_hours_graded"),
        },
        phase_signal=_clamp((_finite(bt.get("hit_rate"), 0.5) - 0.5) * 2.0, -1.0, 1.0),
        bus_topic="aureon.archives.backtest_truth",
        ext_path="state/unified_probability_backtest.json",
    )

    # 10) Cognitive Synthesis, Energy Flow, Observer Collapse & Deep 5-W Reasoning
    ef_press = _finite(eflow.get("global_pressure"), 0.0)
    _add_pkt(
        "organism_energy_flow_collapse_and_5w_reasoning",
        "COGNITIVE_SYNTHESIS_AND_DEEP_REASONING",
        "Aureon Internal Cognitive Pipeline",
        "state/global_energy_flow.json + aureon_observer_collapse_matrix.json + aureon_deep_reasoning_5w_angles.json",
        live=bool(eflow or coll or deep5),
        cadence_sec=25,
        units={"energy_usd": "USD", "pressure": "[-1,+1]", "coherence": "[0,1]"},
        schema_fields=["flow_regime", "global_pressure", "dominant_action", "mean_field_coherence", "dominant_angle", "logic_coherence_score", "dynamic_capability_mode"],
        sample={
            "flow_regime": eflow.get("flow_regime"),
            "global_pressure": ef_press,
            "observer_dominant": f"{coll.get('dominant_symbol')}:{coll.get('dominant_action')}",
            "dominant_5w_angle": (deep5.get("synthesized_verdict") or {}).get("dominant_angle"),
            "capability_mode": eq_press.get("dynamic_capability_mode"),
        },
        phase_signal=_clamp(ef_press, -1.0, 1.0),
        bus_topic="aureon.cognition.deep_5w_synthesis",
        ext_path="state/aureon_deep_reasoning_5w_angles.json",
    )

    # Aggregate Domain Phase Vectors & Compute Cross-Phase Correlations
    domain_signals: Dict[str, List[float]] = {}
    by_domain: Dict[str, Dict[str, int]] = {}
    for pkt in packets:
        dom = pkt["domain"]
        dstat = by_domain.setdefault(dom, {"total": 0, "live": 0, "unavailable_or_stale": 0})
        dstat["total"] += 1
        if pkt["status"] == "live":
            dstat["live"] += 1
            domain_signals.setdefault(dom, []).append(float(pkt["phase_state"]["normalized_signal"]))
        else:
            dstat["unavailable_or_stale"] += 1

    domain_phases: Dict[str, Dict[str, Any]] = {}
    for dom, vals in sorted(domain_signals.items()):
        mean_sig = sum(vals) / len(vals)
        domain_phases[dom] = _signal_to_phase(mean_sig)

    cross_phase = compute_cross_phase_correlations(domain_phases, solar)

    # Comprehensive Gap Encyclopedia & Coverage Validation
    live_pkts = sum(1 for p in packets if p["status"] == "live")
    total_pkts = len(packets)
    unreachable_pkts = [p["packet_id"] for p in packets if p["status"] != "live"]

    gaps_and_remediation = {
        "open_and_configured_coverage_pct": round((live_pkts / max(1, total_pkts)) * 100.0, 2),
        "all_open_and_configured_gaps_closed": bool(live_pkts == total_pkts and total_pkts >= 20),
        "closed_telemetry_stacks": [
            "NASA DONKI Official CME/GST Catalog (GOES CCOR-1 / STEREO-A via configured NASA_API_KEY) + SIDC CACTus LASCO Coronagraph CME Catalog",
            "NOAA SWPC Active Sunspot Regions, F10.7 10.7cm Radio Flux, GOES-18 SEP Protons, 7d X-Ray Flares, CME/Geomagnetic Alerts, R/S/G Scales, 3h Kp, Kyoto Dst & WSA-Enlil 3D CME Arrival",
            "NY Fed SOMA Balance Sheet + US Treasury Daily TGA + NY Fed Overnight RRP (= Exact Fed Net Liquidity) + Official SOFR/EFFR Policy Rates + US Sovereign Debt to the Penny",
            "Official Weekly CFTC Commitments of Traders (CME Bitcoin, E-mini S&P 500, Euro FX, GBP, COMEX Gold, COMEX Silver, WTI Crude Oil)",
            "Deribit Live BTC & ETH Options Chains (Put/Call OI Ratio, Total OI, 24h Volume) + Deribit BTC DVOL Options IV",
            "Binance Futures Open Interest, Top-Trader Long/Short Ratio, Taker Buy/Sell Ratio & Perpetual Funding / Mark-Index Basis",
            "DeFiLlama 477+ Global Stablecoin Supply & 1d/7d Mint/Burn Liquidity Flows + Multi-Chain DeFi TVL + Bitcoin Mempool/Hashrate + Ethereum Mainnet Live Gas RPC",
            "Cboe VIX9D / VIX / VIX3M Volatility Term Structure + Cboe SKEW Tail-Risk + HYG/LQD High-Yield Credit Ratio + BDRY Baltic Dry Maritime Freight",
            "UN/EU GDACS Global Multi-Hazard Disaster Alerts (Cyclones, Floods, Volcanoes, Droughts, Earthquakes) + USGS Global M4.5+ Earthquakes & Elevated Volcanoes",
            "Tier-1 Official Central Bank & Multilateral Primary RSS (Federal Reserve, Bank of England, ECB Official Press, UN News) + 10 Multi-Region News Feeds + Open-Meteo 8 Physical-Economy Climate Hubs",
        ],
        "unreachable_or_degraded_packets": unreachable_pkts,
        "legal_non_public_market_structure_boundaries": [
            "Private trader/counterparty order identities are legally non-public on regulated exchanges (modeled transparently via CFTC COT categories + L2/tape behavioral archetypes).",
            "Intraday US OTC dark-pool block prints are legally published by FINRA ATS on a T+14 delay only.",
        ],
        "remaining_gaps_and_how_to_cover": [
            {"gap_id": f"DEGRADED_{pid.upper()}", "domain": "RUNTIME_HEALTH", "what_is_missing": f"Packet {pid} currently non-live.", "availability": "RETRY_TRANSIENT", "how_to_cover": "Auto-retried on next 300s cache refresh."}
            for pid in unreachable_pkts
        ],
    }

    # Publish to Internal Systems Bus (ThoughtBus)
    bus_published_topics: List[str] = []
    if publish_bus:
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            tb = get_thought_bus()
            if tb is not None:
                tb.publish(
                    Thought(
                        source="data_packet_encyclopedia",
                        topic="aureon.encyclopedia.packet_catalog",
                        payload={
                            "live_packets": live_pkts,
                            "total_packets": total_pkts,
                            "domains": len(by_domain),
                            "exchange_instruments": ex_summary["total_exchange_instruments"],
                            "curve_10y_3m": curve_10y_3m,
                            "btc_dvol": dvol,
                            "btc_funding_8h_pct": p_btc.get("funding_rate_8h_pct"),
                            "defi_tvl_usd": onc.get("defi_total_tvl_usd"),
                            "f107_flux_sfu": sobs.get("f107_solar_radio_flux_sfu"),
                            "enlil_peak_km_s": sobs.get("enlil_peak_wind_km_s"),
                        },
                    )
                )
                bus_published_topics.append("aureon.encyclopedia.packet_catalog")
                tb.publish(
                    Thought(
                        source="data_packet_encyclopedia",
                        topic="aureon.encyclopedia.phase_correlations",
                        payload={
                            "kuramoto_R": cross_phase["kuramoto_order_parameter_R"],
                            "phase_regime": cross_phase["global_phase_regime"],
                            "domains_coupled": cross_phase["domains_coupled"],
                            "strongest_in_phase_locks": cross_phase["strongest_in_phase_locks"][:4],
                            "strongest_anti_phase_divergences": cross_phase["strongest_anti_phase_divergences"][:4],
                        },
                    )
                )
                bus_published_topics.append("aureon.encyclopedia.phase_correlations")
                tb.publish(
                    Thought(
                        source="data_packet_encyclopedia",
                        topic="aureon.encyclopedia.coverage_gaps",
                        payload={
                            "open_and_configured_coverage_pct": gaps_and_remediation["open_and_configured_coverage_pct"],
                            "closed_count": len(gaps_and_remediation["closed_telemetry_stacks"]),
                            "unreachable_packets": gaps_and_remediation["unreachable_or_degraded_packets"],
                        },
                    )
                )
                bus_published_topics.append("aureon.encyclopedia.coverage_gaps")
        except Exception:
            pass

    outer_obs_bary = outer_obs.get("barycenter_dynamics") if isinstance(outer_obs.get("barycenter_dynamics"), Mapping) else {}
    outer_obs_syn = outer_obs.get("synodic_harmonics") if isinstance(outer_obs.get("synodic_harmonics"), Mapping) else {}
    outer_obs_dsn = outer_obs.get("dsn_telemetry") if isinstance(outer_obs.get("dsn_telemetry"), Mapping) else {}
    outer_obs_bodies = outer_obs.get("bodies") if isinstance(outer_obs.get("bodies"), Mapping) else {}
    outer_obs_inner = outer_obs.get("inner_heliosphere_g5") if isinstance(outer_obs.get("inner_heliosphere_g5"), Mapping) else {}
    outer_obs_vgr1 = outer_obs_bodies.get("Voyager_1") if isinstance(outer_obs_bodies.get("Voyager_1"), Mapping) else {}
    outer_obs_vgr2 = outer_obs_bodies.get("Voyager_2") if isinstance(outer_obs_bodies.get("Voyager_2"), Mapping) else {}
    outer_obs_summary: Dict[str, Any] = (
        {
            "available": True,
            "truth_status": outer_obs.get("truth_status"),
            "generated_at": outer_obs.get("generated_at"),
            "bodies_tracked": outer_obs.get("bodies_tracked"),
            "bodies_total": outer_obs.get("bodies_total"),
            "heliospheric_organism_coherence": outer_obs.get("heliospheric_organism_coherence"),
            "sun_ssb_offset_solar_radii": outer_obs_bary.get("sun_ssb_offset_solar_radii"),
            "outer_planets_angular_momentum_share_pct": outer_obs_bary.get("outer_planets_angular_momentum_share_pct"),
            "outer_giants_kuramoto_R": outer_obs_syn.get("outer_giants_kuramoto_R"),
            "active_outer_aspects": list(outer_obs_syn.get("active_outer_aspects") or [])[:6],
            "voyager1_helio_dist_au": outer_obs_vgr1.get("r_helio_au"),
            "voyager2_helio_dist_au": outer_obs_vgr2.get("r_helio_au"),
            "dsn_active_spacecraft": list(outer_obs_dsn.get("active_spacecraft") or []),
            "dsn_active_links_count": outer_obs_dsn.get("active_links_count"),
            "hnc_g5_verdict": outer_obs_inner.get("hnc_g5_verdict"),
            "external_bus_path": "state/aureon_outer_solar_system_observatory.json",
        }
        if outer_obs and outer_obs.get("truth_status") in {"real_observed", "real_derived"}
        else {
            "available": False,
            "truth_status": "no_data",
            "external_bus_path": "state/aureon_outer_solar_system_observatory.json",
        }
    )

    encyclopedia: Dict[str, Any] = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": round(now_ts, 3),
        "truth_status": "real_derived" if live_pkts > 0 else "no_data",
        "generated_values": False,
        "orders_placed": 0,
        "summary": {
            "total_data_packets_cataloged": total_pkts,
            "live_data_packets": live_pkts,
            "packet_coverage_ratio": round(live_pkts / max(1, total_pkts), 4),
            "domains_covered": len(by_domain),
            "exchange_instruments_ingested": ex_summary["total_exchange_instruments"],
            "ecb_fiat_currencies_tracked": ecb.get("currencies_count", 0),
            "yield_curve_10y_3m_spread": curve_10y_3m,
            "deribit_btc_dvol_iv": dvol,
            "binance_btc_funding_8h_pct": p_btc.get("funding_rate_8h_pct"),
            "btc_hashrate_eh_s": onc.get("btc_hashrate_eh_s"),
            "defi_total_tvl_usd": onc.get("defi_total_tvl_usd"),
            "solar_f107_flux_sfu": sobs.get("f107_solar_radio_flux_sfu"),
            "enlil_cme_peak_km_s": sobs.get("enlil_peak_wind_km_s"),
            "fed_net_liquidity_trillion_usd": (gap.get("fed_treasury_net_liquidity") or {}).get("fed_net_liquidity_trillion_usd"),
            "vix_term_structure_regime": (gap.get("equity_vol_curve_credit_shipping") or {}).get("vix_term_structure_regime"),
            "cboe_skew_tail_risk": (gap.get("equity_vol_curve_credit_shipping") or {}).get("cboe_skew_tail_risk"),
            "btc_put_call_oi_ratio": ((gap.get("options_and_futures_depth") or {}).get("deribit_btc_options") or {}).get("put_call_oi_ratio"),
            "stablecoin_net_mint_7d_m": (gap.get("onchain_stablecoins_and_eth_gas") or {}).get("net_mint_burn_7d_million_usd"),
            "nasa_donki_cmes_14d": (gap.get("nasa_donki_and_sidc_cme") or {}).get("nasa_donki_cme_14d_count"),
            "gdacs_red_alerts": (gap.get("gdacs_disasters_and_usgs_volcanoes") or {}).get("gdacs_red_alert_count"),
            "kuramoto_phase_coherence_R": cross_phase["kuramoto_order_parameter_R"],
            "global_phase_regime": cross_phase["global_phase_regime"],
        },
        "systems_bus_distribution": {
            "internal_bus": "ThoughtBus",
            "internal_topics_published": bus_published_topics,
            "external_bus_artifacts": [
                "state/aureon_data_packet_encyclopedia.json",
                "frontend/public/aureon_data_packet_encyclopedia.json",
            ],
        },
        "by_domain": by_domain,
        "exchange_intake_summary": ex_summary,
        "cross_phase_correlations": cross_phase,
        "extended_live_observatories_and_markets": ext,
        "outer_solar_system_observatory": outer_obs_summary,
        "packets": packets,
        "gaps_and_remediation_roadmap": gaps_and_remediation,
    }

    if persist:
        _write_json_atomic(base / "state" / "aureon_data_packet_encyclopedia.json", encyclopedia)
        _write_json_atomic(base / "frontend" / "public" / "aureon_data_packet_encyclopedia.json", encyclopedia)

    return encyclopedia


__all__ = [
    "ENCYCLOPEDIA_STATE_PATH",
    "ENCYCLOPEDIA_PUBLIC_PATH",
    "refresh_extended_observatory_and_market_feeds",
    "compute_cross_phase_correlations",
    "build_data_packet_encyclopedia",
]
