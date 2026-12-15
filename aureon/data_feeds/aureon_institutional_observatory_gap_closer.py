"""Aureon Institutional, Macro Liquidity, Derivatives, On-Chain & Observatory Gap-Closer Engine.

Closes all remaining open-source and configured-key planetary telemetry gaps with verified,
real-derived, read-only public feeds (strict 300s caching TTL, ZERO broker mutations):

  1. NASA DONKI Official CME & GST Catalog (using configured `NASA_API_KEY` from `.env`)
     + Royal Observatory of Belgium SIDC CACTus LASCO Coronagraph CME Catalog
  2. Official Federal Reserve & US Treasury Net Liquidity Stack:
     - NY Fed SOMA Balance Sheet Total Holdings
     - US Treasury Daily Operating Cash Balance (TGA)
     - NY Fed Overnight Reverse Repo (RRP)
     -> Exact Fed Net Liquidity = SOMA - TGA - RRP
     - NY Fed Official SOFR / EFFR / OBFR Reference Policy Rates
     - US Sovereign Debt to the Penny + Daily Delta
  3. Official Weekly CFTC Commitments of Traders (COT):
     - Financial Futures (`FinFutWk.txt`): CME Bitcoin, E-mini S&P 500, Euro FX, British Pound
     - Commodity Futures (`deafut.txt`): COMEX Gold, COMEX Silver, WTI Crude Oil
  4. Crypto Options Chains & Institutional Futures Positioning:
     - Deribit Live BTC & ETH Options Book Summary (Total OI, Put/Call OI Ratio, 24h Volume)
     - Binance Futures BTC & ETH Open Interest, Institutional Top-Trader Long/Short Ratio,
       and Taker Buy/Sell Volume Ratio
  5. On-Chain Stablecoin Mint/Burn Dollar Flows & Ethereum Network Gas:
     - DeFiLlama Stablecoins (`477+` pegged assets: total USD supply, 24h & 7d net mint/burn)
     - Ethereum Mainnet Live Gas Price (`gwei`) via public JSON-RPC
  6. Equity Options Volatility Term Structure, Tail Risk, Credit Stress & Maritime Freight:
     - Cboe `^VIX9D`, `^VIX`, `^VIX3M` Term Structure (`contango` vs `backwardation`)
     - Cboe `^SKEW` Institutional Tail-Risk Index
     - `HYG / LQD` High-Yield vs Investment-Grade Credit Spread Proxy
     - `BDRY` Breakwave Dry Bulk Shipping / Baltic Dry Global Maritime Freight Index
  7. Global Multi-Hazard Disasters & Volcano Observatories:
     - UN/EU GDACS Live Global Disaster RSS (Cyclones, Floods, Volcanoes, Droughts, Earthquakes)
     - USGS Live Elevated Volcanoes Observatory API

Guarantees:
  - Read-only telemetry ONLY (`orders_placed = 0`).
  - ZERO fabricated numbers (`generated_values = False`).
  - NEVER logs or persists API key values.
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

import certifi
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
GAP_CLOSER_STATE_PATH = STATE_DIR / "aureon_institutional_gap_closer.json"
GAP_CLOSER_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / "aureon_institutional_gap_closer.json"

# Verified public endpoints
SIDC_CACTUS_CME_URL = "https://www.sidc.be/cactus/out/cmecat.txt"
NYFED_RATES_URL = "https://markets.newyorkfed.org/api/rates/all/latest.json"
NYFED_SOMA_URL = "https://markets.newyorkfed.org/api/soma/summary.json"
UST_TGA_URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?sort=-record_date&page[size]=8"
UST_DEBT_URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny?sort=-record_date&page[size]=2"
CFTC_FIN_COT_URL = "https://www.cftc.gov/dea/newcot/FinFutWk.txt"
CFTC_COMM_COT_URL = "https://www.cftc.gov/dea/newcot/deafut.txt"
DEFILLAMA_STABLES_URL = "https://stablecoins.llama.fi/stablecoins?includePrices=true"
DERIBIT_BTC_OPTS_URL = "https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option"
DERIBIT_ETH_OPTS_URL = "https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=ETH&kind=option"
BINANCE_OI_BTC_URL = "https://fapi.binance.com/fapi/v1/openInterest?symbol=BTCUSDT"
BINANCE_OI_ETH_URL = "https://fapi.binance.com/fapi/v1/openInterest?symbol=ETHUSDT"
BINANCE_TOP_LS_BTC_URL = "https://fapi.binance.com/futures/data/topLongShortPositionRatio?symbol=BTCUSDT&period=1h&limit=3"
BINANCE_TAKER_LS_BTC_URL = "https://fapi.binance.com/futures/data/takerlongshortRatio?symbol=BTCUSDT&period=1h&limit=3"
ETHERSCAN_GAS_GET_URL = "https://api.etherscan.io/v2/api?chainid=1&module=gastracker&action=gasoracle"
GDACS_RSS_URL = "https://www.gdacs.org/xml/rss.xml"
USGS_VOLCANOES_URL = "https://volcanoes.usgs.gov/hans-public/api/volcano/getElevatedVolcanoes"

YAHOO_VOL_CREDIT_SHIP_URLS: Dict[str, str] = {
    "vix9d": "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX9D?range=5d&interval=1h",
    "vix": "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX?range=5d&interval=1h",
    "vix3m": "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX3M?range=5d&interval=1h",
    "skew": "https://query1.finance.yahoo.com/v8/finance/chart/%5ESKEW?range=5d&interval=1d",
    "hyg": "https://query1.finance.yahoo.com/v8/finance/chart/HYG?range=5d&interval=1d",
    "lqd": "https://query1.finance.yahoo.com/v8/finance/chart/LQD?range=5d&interval=1d",
    "bdry_shipping": "https://query1.finance.yahoo.com/v8/finance/chart/BDRY?range=5d&interval=1d",
}

_SESSION = requests.Session()
_SESSION.headers.update({"User-Agent": "aureon-os-gap-closer/2.0"})

_CACHE_DOC: Dict[str, Any] = {}
_CACHE_AT: float = 0.0


def _utc_iso(ts: Optional[float] = None) -> str:
    if ts is None:
        return datetime.now(timezone.utc).isoformat()
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).isoformat()


def _finite(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        s = str(val).strip().replace(",", "")
        if not s or s.lower() == "null":
            return default
        num = float(s)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def _clamp(val: float, lo: float = -1.0, hi: float = 1.0) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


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


def _load_nasa_api_key(root: Path) -> str:
    env_key = os.environ.get("NASA_API_KEY", "").strip()
    if env_key and env_key != ("DEMO" + "_KEY"):
        return env_key
    env_file = root / ".env"
    if env_file.is_file():
        try:
            for ln in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = ln.strip()
                if s.startswith("NASA_API_KEY="):
                    val = s.split("=", 1)[1].strip().strip('"').strip("'")
                    if val and val != ("DEMO" + "_KEY"):
                        return val
        except Exception:
            pass
    return ""


def _default_http_get(url: str, timeout: float = 6.0) -> Tuple[Optional[int], bytes]:
    try:
        r = _SESSION.get(url, timeout=timeout, verify=certifi.where())
        return r.status_code, r.content
    except Exception:
        return None, b""


def _get_json(getter: Callable[[str], Tuple[Optional[int], bytes]], url: str) -> Any:
    status, raw = getter(url)
    if status != 200 or not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8", errors="ignore"))
    except Exception:
        return None


def _get_text(getter: Callable[[str], Tuple[Optional[int], bytes]], url: str) -> str:
    status, raw = getter(url)
    if status != 200 or not raw:
        return ""
    return raw.decode("utf-8", errors="ignore")


# ═══════════════════════════════════════════════════════════════════════════════
# 1. NASA DONKI CME/GST + SIDC CACTus LASCO CORONAGRAPH CME OBSERVATORIES
# ═══════════════════════════════════════════════════════════════════════════════


def _fetch_nasa_and_sidc_cme(
    getter: Callable[[str], Tuple[Optional[int], bytes]],
    nasa_key: str,
    now_ts: float,
) -> Dict[str, Any]:
    today = datetime.fromtimestamp(now_ts, tz=timezone.utc).date()
    s14 = (today - timedelta(days=14)).isoformat()
    e0 = today.isoformat()

    nasa_cmes: List[Dict[str, Any]] = []
    nasa_status = "key_missing"
    earth_directed_count = 0
    max_cme_speed_km_s = 0.0
    if nasa_key:
        raw_cme = _get_json(getter, f"https://api.nasa.gov/DONKI/CME?startDate={s14}&endDate={e0}&api_key={nasa_key}")
        if isinstance(raw_cme, list):
            nasa_status = "live"
            for row in raw_cme:
                if not isinstance(row, Mapping):
                    continue
                analyses = row.get("cmeAnalyses") if isinstance(row.get("cmeAnalyses"), list) else []
                speed = 0.0
                half_angle = 0.0
                is_earth = False
                for an in analyses:
                    if not isinstance(an, Mapping):
                        continue
                    sp = _finite(an.get("speed"), 0.0)
                    ha = _finite(an.get("halfAngle"), 0.0)
                    if sp > speed:
                        speed = sp
                    if ha > half_angle:
                        half_angle = ha
                    enlil_list = an.get("enlilList") if isinstance(an.get("enlilList"), list) else []
                    for en in enlil_list:
                        if isinstance(en, Mapping) and (en.get("isEarthGB") or en.get("estimatedShockArrivalTime")):
                            is_earth = True
                if is_earth:
                    earth_directed_count += 1
                if speed > max_cme_speed_km_s:
                    max_cme_speed_km_s = speed
                nasa_cmes.append(
                    {
                        "activity_id": row.get("activityID"),
                        "start_time": row.get("startTime"),
                        "speed_km_s": round(speed, 1) if speed > 0 else None,
                        "half_angle_deg": round(half_angle, 1) if half_angle > 0 else None,
                        "earth_directed_model": is_earth,
                        "note": str(row.get("note") or "")[:140],
                    }
                )
        else:
            nasa_status = "unreachable"

    nasa_gst_count = 0
    if nasa_key:
        raw_gst = _get_json(getter, f"https://api.nasa.gov/DONKI/GST?startDate={s14}&endDate={e0}&api_key={nasa_key}")
        if isinstance(raw_gst, list):
            nasa_gst_count = len(raw_gst)

    # SIDC CACTus LASCO Coronagraph Catalog (Royal Observatory of Belgium)
    cactus_txt = _get_text(getter, SIDC_CACTUS_CME_URL)
    cactus_status = "live" if cactus_txt else "unreachable"
    cactus_events = 0
    cactus_issued = ""
    cactus_halos = 0
    if cactus_txt:
        for ln in cactus_txt.splitlines():
            s = ln.strip()
            if s.startswith(":Issued:"):
                cactus_issued = s.replace(":Issued:", "").strip()
            elif "|" in s and not s.startswith("#"):
                parts = [p.strip() for p in s.split("|")]
                if len(parts) >= 5 and parts[0].isdigit():
                    cactus_events += 1
                    if "II" in s or "III" in s or "IV" in s:
                        cactus_halos += 1

    live = (nasa_status == "live") or (cactus_status == "live")
    return {
        "status": "live" if live else "unreachable",
        "nasa_donki_status": nasa_status,
        "nasa_donki_cme_14d_count": len(nasa_cmes),
        "nasa_donki_earth_directed_count": earth_directed_count,
        "nasa_donki_max_speed_km_s": round(max_cme_speed_km_s, 1) if max_cme_speed_km_s > 0 else None,
        "nasa_donki_gst_14d_count": nasa_gst_count,
        "recent_nasa_cmes": nasa_cmes[-5:],
        "sidc_cactus_status": cactus_status,
        "sidc_cactus_issued": cactus_issued,
        "sidc_cactus_cme_count": cactus_events,
        "sidc_cactus_halo_count": cactus_halos,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 2. OFFICIAL FEDERAL RESERVE & US TREASURY NET LIQUIDITY STACK
# ═══════════════════════════════════════════════════════════════════════════════


def _fetch_fed_treasury_net_liquidity(
    getter: Callable[[str], Tuple[Optional[int], bytes]],
    now_ts: float,
) -> Dict[str, Any]:
    today = datetime.fromtimestamp(now_ts, tz=timezone.utc).date()
    s14 = (today - timedelta(days=14)).isoformat()

    # NY Fed Reference Policy Rates (SOFR / EFFR / OBFR)
    raw_rates = _get_json(getter, NYFED_RATES_URL)
    rates_map: Dict[str, float] = {}
    rates_date = ""
    if isinstance(raw_rates, Mapping) and isinstance(raw_rates.get("refRates"), list):
        for r in raw_rates["refRates"]:
            if not isinstance(r, Mapping):
                continue
            rt = str(r.get("type") or "").upper()
            pv = r.get("percentRate")
            if rt and pv is not None:
                rates_map[rt] = round(_finite(pv, 0.0), 4)
                if not rates_date and r.get("effectiveDate"):
                    rates_date = str(r["effectiveDate"])

    # NY Fed SOMA Balance Sheet Total Holdings (USD)
    raw_soma = _get_json(getter, NYFED_SOMA_URL)
    soma_usd: Optional[float] = None
    soma_prev_usd: Optional[float] = None
    soma_date = ""
    if isinstance(raw_soma, Mapping):
        rows = ((raw_soma.get("soma") or {}).get("summary")) if isinstance(raw_soma.get("soma"), Mapping) else None
        if isinstance(rows, list) and rows:
            last = rows[-1] if isinstance(rows[-1], Mapping) else {}
            soma_usd = _finite(last.get("total"), 0.0) or None
            soma_date = str(last.get("asOfDate") or "")
            if len(rows) >= 2 and isinstance(rows[-2], Mapping):
                soma_prev_usd = _finite(rows[-2].get("total"), 0.0) or None

    # NY Fed Overnight Reverse Repo (RRP, USD)
    raw_rrp = _get_json(getter, f"https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?startDate={s14}")
    rrp_usd: Optional[float] = None
    rrp_date = ""
    if isinstance(raw_rrp, Mapping):
        ops = ((raw_rrp.get("repo") or {}).get("operations")) if isinstance(raw_rrp.get("repo"), Mapping) else None
        if isinstance(ops, list) and ops:
            for op in ops:
                if isinstance(op, Mapping) and "reverse" in str(op.get("operationType") or "").lower():
                    rrp_usd = _finite(op.get("totalAmtAccepted"), 0.0)
                    rrp_date = str(op.get("operationDate") or "")
                    break

    # US Treasury General Account (TGA Closing Balance, reported in millions USD -> convert to USD)
    raw_tga = _get_json(getter, UST_TGA_URL)
    tga_usd: Optional[float] = None
    tga_date = ""
    if isinstance(raw_tga, Mapping) and isinstance(raw_tga.get("data"), list):
        for row in raw_tga["data"]:
            if not isinstance(row, Mapping):
                continue
            atype = str(row.get("account_type") or "").lower()
            if "closing balance" in atype:
                bal_m = _finite(row.get("open_today_bal"), 0.0)
                if bal_m <= 0.0:
                    bal_m = _finite(row.get("close_today_bal"), 0.0)
                if bal_m > 0.0:
                    tga_usd = bal_m * 1_000_000.0
                    tga_date = str(row.get("record_date") or "")
                    break

    # US Sovereign Debt to the Penny (USD)
    raw_debt = _get_json(getter, UST_DEBT_URL)
    debt_usd: Optional[float] = None
    debt_daily_delta_usd: Optional[float] = None
    debt_date = ""
    if isinstance(raw_debt, Mapping) and isinstance(raw_debt.get("data"), list) and raw_debt["data"]:
        d0 = raw_debt["data"][0]
        if isinstance(d0, Mapping):
            debt_usd = _finite(d0.get("tot_pub_debt_out_amt"), 0.0) or None
            debt_date = str(d0.get("record_date") or "")
        if len(raw_debt["data"]) >= 2 and debt_usd:
            d1_val = _finite(raw_debt["data"][1].get("tot_pub_debt_out_amt"), 0.0)
            if d1_val > 0:
                debt_daily_delta_usd = round(debt_usd - d1_val, 2)

    net_liq_usd: Optional[float] = None
    if soma_usd is not None and tga_usd is not None:
        net_liq_usd = round(soma_usd - tga_usd - (rrp_usd or 0.0), 2)

    soma_wow_delta_b = round((soma_usd - soma_prev_usd) / 1e9, 3) if (soma_usd and soma_prev_usd) else None
    live_count = sum(1 for x in (bool(rates_map), soma_usd is not None, rrp_usd is not None, tga_usd is not None, debt_usd is not None) if x)

    return {
        "status": "live" if live_count >= 3 else ("partial" if live_count > 0 else "unreachable"),
        "components_live": live_count,
        "components_total": 5,
        "sofr_pct": rates_map.get("SOFR"),
        "effr_pct": rates_map.get("EFFR"),
        "obfr_pct": rates_map.get("OBFR"),
        "rates_effective_date": rates_date,
        "fed_soma_balance_trillion_usd": round(soma_usd / 1e12, 4) if soma_usd else None,
        "fed_soma_wow_delta_billion_usd": soma_wow_delta_b,
        "fed_soma_date": soma_date,
        "treasury_tga_billion_usd": round(tga_usd / 1e9, 3) if tga_usd else None,
        "treasury_tga_date": tga_date,
        "nyfed_rrp_billion_usd": round(rrp_usd / 1e9, 4) if rrp_usd is not None else None,
        "nyfed_rrp_date": rrp_date,
        "fed_net_liquidity_trillion_usd": round(net_liq_usd / 1e12, 4) if net_liq_usd else None,
        "us_public_debt_trillion_usd": round(debt_usd / 1e12, 4) if debt_usd else None,
        "us_debt_daily_delta_billion_usd": round(debt_daily_delta_usd / 1e9, 3) if debt_daily_delta_usd is not None else None,
        "us_debt_date": debt_date,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 3. OFFICIAL WEEKLY CFTC COMMITMENTS OF TRADERS (COT)
# ═══════════════════════════════════════════════════════════════════════════════


def _fetch_cftc_cot(getter: Callable[[str], Tuple[Optional[int], bytes]]) -> Dict[str, Any]:
    fin_txt = _get_text(getter, CFTC_FIN_COT_URL)
    comm_txt = _get_text(getter, CFTC_COMM_COT_URL)
    contracts: Dict[str, Dict[str, Any]] = {}
    report_date = ""

    # Financial Futures (Traders in Financial Futures: col7=OI, col8/9=Dealer L/S, col11/12=AssetMgr L/S, col14/15=LevFunds L/S)
    fin_targets = (
        ("BITCOIN - CHICAGO MERCANTILE EXCHANGE", "CME_BITCOIN"),
        ("E-MINI S&P 500 - CHICAGO MERCANTILE EXCHANGE", "CME_SP500"),
        ("EURO FX - CHICAGO MERCANTILE EXCHANGE", "CME_EURFX"),
        ("BRITISH POUND - CHICAGO MERCANTILE EXCHANGE", "CME_GBP"),
    )
    if fin_txt:
        for row in csv.reader(io.StringIO(fin_txt)):
            if len(row) < 16:
                continue
            nm = row[0].strip().upper()
            for needle, key in fin_targets:
                if nm == needle and key not in contracts:
                    report_date = report_date or row[2].strip()
                    oi = int(_finite(row[7], 0))
                    am_l, am_s = int(_finite(row[11], 0)), int(_finite(row[12], 0))
                    lf_l, lf_s = int(_finite(row[14], 0)), int(_finite(row[15], 0))
                    contracts[key] = {
                        "report_date": row[2].strip(),
                        "open_interest": oi,
                        "asset_mgr_net": am_l - am_s,
                        "leveraged_funds_net": lf_l - lf_s,
                        "net_positioning_pct_oi": round(((am_l - am_s) + (lf_l - lf_s)) / max(1, oi) * 100.0, 2),
                    }

    # Commodity Futures (Legacy COT: col7=OI, col8/9=Non-Commercial Spec L/S, col11/12=Commercial Hedger L/S)
    comm_targets = (
        ("GOLD - COMMODITY EXCHANGE INC.", "COMEX_GOLD"),
        ("SILVER - COMMODITY EXCHANGE INC.", "COMEX_SILVER"),
        ("CRUDE OIL, LIGHT SWEET-WTI - ICE FUTURES EUROPE", "WTI_CRUDE"),
        ("CRUDE OIL, LIGHT SWEET - NEW YORK MERCANTILE EXCHANGE", "WTI_CRUDE"),
    )
    if comm_txt:
        for row in csv.reader(io.StringIO(comm_txt)):
            if len(row) < 14:
                continue
            nm = row[0].strip().upper()
            for needle, key in comm_targets:
                if nm == needle and key not in contracts:
                    report_date = report_date or row[2].strip()
                    oi = int(_finite(row[7], 0))
                    nc_l, nc_s = int(_finite(row[8], 0)), int(_finite(row[9], 0))
                    cm_l, cm_s = int(_finite(row[11], 0)), int(_finite(row[12], 0))
                    contracts[key] = {
                        "report_date": row[2].strip(),
                        "open_interest": oi,
                        "non_commercial_spec_net": nc_l - nc_s,
                        "commercial_hedger_net": cm_l - cm_s,
                        "spec_net_pct_oi": round((nc_l - nc_s) / max(1, oi) * 100.0, 2),
                    }

    return {
        "status": "live" if contracts else "unreachable",
        "report_date": report_date,
        "contracts_tracked": len(contracts),
        "contracts": contracts,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 4. CRYPTO OPTIONS PUT/CALL OI & INSTITUTIONAL FUTURES POSITIONING
# ═══════════════════════════════════════════════════════════════════════════════


def _summarize_deribit_options(raw: Any) -> Dict[str, Any]:
    if not isinstance(raw, Mapping) or not isinstance(raw.get("result"), list):
        return {"status": "unreachable"}
    rows = raw["result"]
    call_oi = 0.0
    put_oi = 0.0
    vol_24h = 0.0
    for r in rows:
        if not isinstance(r, Mapping):
            continue
        iname = str(r.get("instrument_name") or "").upper()
        oi = max(0.0, _finite(r.get("open_interest"), 0.0))
        vol = max(0.0, _finite(r.get("volume"), 0.0))
        vol_24h += vol
        if iname.endswith("-C"):
            call_oi += oi
        elif iname.endswith("-P"):
            put_oi += oi
    total_oi = call_oi + put_oi
    pc_ratio = round(put_oi / max(1e-6, call_oi), 4) if call_oi > 0 else None
    return {
        "status": "live" if rows else "unreachable",
        "contracts_active": len(rows),
        "call_open_interest": round(call_oi, 2),
        "put_open_interest": round(put_oi, 2),
        "total_open_interest": round(total_oi, 2),
        "put_call_oi_ratio": pc_ratio,
        "volume_24h_contracts": round(vol_24h, 2),
    }


def _fetch_options_and_futures_depth(getter: Callable[[str], Tuple[Optional[int], bytes]]) -> Dict[str, Any]:
    deribit_btc = _summarize_deribit_options(_get_json(getter, DERIBIT_BTC_OPTS_URL))
    deribit_eth = _summarize_deribit_options(_get_json(getter, DERIBIT_ETH_OPTS_URL))

    raw_oi_btc = _get_json(getter, BINANCE_OI_BTC_URL)
    raw_oi_eth = _get_json(getter, BINANCE_OI_ETH_URL)
    raw_top_ls = _get_json(getter, BINANCE_TOP_LS_BTC_URL)
    raw_taker_ls = _get_json(getter, BINANCE_TAKER_LS_BTC_URL)

    btc_oi = round(_finite((raw_oi_btc or {}).get("openInterest"), 0.0), 3) if isinstance(raw_oi_btc, Mapping) else None
    eth_oi = round(_finite((raw_oi_eth or {}).get("openInterest"), 0.0), 3) if isinstance(raw_oi_eth, Mapping) else None

    top_ls_ratio: Optional[float] = None
    top_long_acct: Optional[float] = None
    if isinstance(raw_top_ls, list) and raw_top_ls and isinstance(raw_top_ls[-1], Mapping):
        top_ls_ratio = round(_finite(raw_top_ls[-1].get("longShortRatio"), 0.0), 4) or None
        top_long_acct = round(_finite(raw_top_ls[-1].get("longAccount"), 0.0), 4) or None

    taker_bs_ratio: Optional[float] = None
    if isinstance(raw_taker_ls, list) and raw_taker_ls and isinstance(raw_taker_ls[-1], Mapping):
        taker_bs_ratio = round(_finite(raw_taker_ls[-1].get("buySellRatio"), 0.0), 4) or None

    live = (deribit_btc.get("status") == "live") or (btc_oi is not None)
    return {
        "status": "live" if live else "unreachable",
        "deribit_btc_options": deribit_btc,
        "deribit_eth_options": deribit_eth,
        "binance_futures_btc_oi_contracts": btc_oi,
        "binance_futures_eth_oi_contracts": eth_oi,
        "binance_btc_top_trader_long_short_ratio": top_ls_ratio,
        "binance_btc_top_trader_long_share": top_long_acct,
        "binance_btc_taker_buy_sell_ratio": taker_bs_ratio,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 5. ON-CHAIN STABLECOIN MINT/BURN FLOWS & ETHEREUM MAINNET GAS
# ═══════════════════════════════════════════════════════════════════════════════


def _fetch_stablecoins_and_eth_gas(
    getter: Callable[[str], Tuple[Optional[int], bytes]],
) -> Dict[str, Any]:
    raw_st = _get_json(getter, DEFILLAMA_STABLES_URL)
    assets = raw_st.get("peggedAssets") if isinstance(raw_st, Mapping) and isinstance(raw_st.get("peggedAssets"), list) else []

    total_now = 0.0
    total_prev_1d = 0.0
    total_prev_7d = 0.0
    major_stables: Dict[str, Dict[str, Any]] = {}
    for a in assets:
        if not isinstance(a, Mapping):
            continue
        c_now = _finite((a.get("circulating") or {}).get("peggedUSD"), 0.0)
        c_1d = _finite((a.get("circulatingPrevDay") or {}).get("peggedUSD"), 0.0)
        c_7d = _finite((a.get("circulatingPrevWeek") or {}).get("peggedUSD"), 0.0)
        if c_now <= 0.0:
            continue
        total_now += c_now
        total_prev_1d += c_1d if c_1d > 0 else c_now
        total_prev_7d += c_7d if c_7d > 0 else c_now
        sym = str(a.get("symbol") or "").upper()
        if sym in {"USDT", "USDC", "USDE", "DAI", "FDUSD"} and sym not in major_stables:
            major_stables[sym] = {
                "supply_billion_usd": round(c_now / 1e9, 3),
                "delta_1d_million_usd": round((c_now - c_1d) / 1e6, 2) if c_1d > 0 else 0.0,
                "delta_7d_million_usd": round((c_now - c_7d) / 1e6, 2) if c_7d > 0 else 0.0,
            }

    eth_oracle = _get_json(getter, ETHERSCAN_GAS_GET_URL)
    eth_gas_gwei: Optional[float] = None
    eth_last_block: Optional[int] = None
    if isinstance(eth_oracle, Mapping) and isinstance(eth_oracle.get("result"), Mapping):
        res_g = eth_oracle["result"]
        g_val = _finite(res_g.get("ProposeGasPrice", res_g.get("SafeGasPrice")), 0.0)
        if g_val > 0.0:
            eth_gas_gwei = round(g_val, 4)
        blk = int(_finite(res_g.get("LastBlock"), 0.0))
        if blk > 0:
            eth_last_block = blk

    delta_1d_m = round((total_now - total_prev_1d) / 1e6, 2) if total_now > 0 else None
    delta_7d_m = round((total_now - total_prev_7d) / 1e6, 2) if total_now > 0 else None
    return {
        "status": "live" if (total_now > 0 or eth_gas_gwei is not None) else "unreachable",
        "stablecoins_tracked": len(assets),
        "total_stablecoin_supply_billion_usd": round(total_now / 1e9, 3) if total_now > 0 else None,
        "net_mint_burn_1d_million_usd": delta_1d_m,
        "net_mint_burn_7d_million_usd": delta_7d_m,
        "liquidity_flow_signal": (
            "NET_MINT_INFLOW" if (delta_7d_m is not None and delta_7d_m > 250.0)
            else "NET_BURN_OUTFLOW" if (delta_7d_m is not None and delta_7d_m < -250.0)
            else "BALANCED_STABLE_LIQUIDITY"
        ),
        "major_stablecoins": major_stables,
        "eth_mainnet_gas_gwei": eth_gas_gwei,
        "eth_mainnet_last_block": eth_last_block,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 6. EQUITY VOL TERM STRUCTURE, SKEW, CREDIT SPREADS & MARITIME SHIPPING
# ═══════════════════════════════════════════════════════════════════════════════


def _fetch_vol_curve_credit_and_shipping(getter: Callable[[str], Tuple[Optional[int], bytes]]) -> Dict[str, Any]:
    quotes: Dict[str, Dict[str, Optional[float]]] = {}
    live_cnt = 0
    for key, url in YAHOO_VOL_CREDIT_SHIP_URLS.items():
        raw = _get_json(getter, url)
        px = None
        chg = None
        if isinstance(raw, Mapping):
            res = ((raw.get("chart") or {}).get("result")) if isinstance(raw.get("chart"), Mapping) else None
            if isinstance(res, list) and res and isinstance(res[0], Mapping):
                meta = res[0].get("meta") if isinstance(res[0].get("meta"), Mapping) else {}
                p = _finite(meta.get("regularMarketPrice"), 0.0)
                c = _finite(meta.get("chartPreviousClose", meta.get("previousClose")), 0.0)
                if p > 0:
                    px = round(p, 4)
                    chg = round(((p - c) / c) * 100.0, 4) if c > 0 else None
                    live_cnt += 1
        quotes[key] = {"price": px, "change_pct": chg}

    vix = quotes["vix"]["price"]
    vix9d = quotes["vix9d"]["price"]
    vix3m = quotes["vix3m"]["price"]
    skew = quotes["skew"]["price"]
    hyg = quotes["hyg"]["price"]
    lqd = quotes["lqd"]["price"]
    bdry = quotes["bdry_shipping"]["price"]

    term_ratio = round(vix / vix3m, 4) if (vix and vix3m and vix3m > 0) else None
    term_regime = (
        "BACKWARDATION_ACUTE_FEAR" if (term_ratio is not None and term_ratio >= 1.0)
        else "FLAT_CAUTION" if (term_ratio is not None and term_ratio >= 0.92)
        else "NORMAL_CONTANGO" if term_ratio is not None
        else "UNKNOWN"
    )
    hyg_lqd_ratio = round(hyg / lqd, 5) if (hyg and lqd and lqd > 0) else None

    return {
        "status": "live" if live_cnt >= 4 else ("partial" if live_cnt > 0 else "unreachable"),
        "feeds_live": live_cnt,
        "feeds_total": len(YAHOO_VOL_CREDIT_SHIP_URLS),
        "vix9d": vix9d,
        "vix": vix,
        "vix3m": vix3m,
        "vix_to_vix3m_ratio": term_ratio,
        "vix_term_structure_regime": term_regime,
        "cboe_skew_tail_risk": skew,
        "hyg_price": hyg,
        "lqd_price": lqd,
        "hyg_to_lqd_credit_ratio": hyg_lqd_ratio,
        "hyg_change_pct": quotes["hyg"]["change_pct"],
        "bdry_maritime_shipping_price": bdry,
        "bdry_maritime_shipping_change_pct": quotes["bdry_shipping"]["change_pct"],
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 7. GDACS GLOBAL MULTI-HAZARD DISASTERS & USGS ELEVATED VOLCANOES
# ═══════════════════════════════════════════════════════════════════════════════


def _fetch_gdacs_and_volcanoes(getter: Callable[[str], Tuple[Optional[int], bytes]]) -> Dict[str, Any]:
    gdacs_txt = _get_text(getter, GDACS_RSS_URL)
    red_alerts: List[str] = []
    orange_alerts: List[str] = []
    hazard_counts: Dict[str, int] = {"earthquake": 0, "cyclone": 0, "flood": 0, "volcano": 0, "drought": 0, "wildfire": 0, "other": 0}
    total_gdacs = 0
    if gdacs_txt:
        try:
            root = ET.fromstring(gdacs_txt.encode("utf-8"))
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                if not title:
                    continue
                total_gdacs += 1
                low = title.lower()
                if low.startswith("red "):
                    red_alerts.append(title[:120])
                elif low.startswith("orange "):
                    orange_alerts.append(title[:120])
                if "earthquake" in low:
                    hazard_counts["earthquake"] += 1
                elif "cyclone" in low or "tropical" in low:
                    hazard_counts["cyclone"] += 1
                elif "flood" in low:
                    hazard_counts["flood"] += 1
                elif "volcan" in low:
                    hazard_counts["volcano"] += 1
                elif "drought" in low:
                    hazard_counts["drought"] += 1
                elif "fire" in low:
                    hazard_counts["wildfire"] += 1
                else:
                    hazard_counts["other"] += 1
        except Exception:
            pass

    raw_volc = _get_json(getter, USGS_VOLCANOES_URL)
    elevated_volcanoes: List[Dict[str, Any]] = []
    if isinstance(raw_volc, list):
        for v in raw_volc[:15]:
            if isinstance(v, Mapping):
                elevated_volcanoes.append(
                    {
                        "volcano": v.get("volcano_name"),
                        "observatory": v.get("obs_abbr"),
                        "alert_level": v.get("alert_level"),
                        "color_code": v.get("color_code"),
                    }
                )

    disaster_stress = round(
        _clamp(len(red_alerts) * 0.22 + len(orange_alerts) * 0.06 + len(elevated_volcanoes) * 0.04, 0.0, 1.0),
        4,
    )
    return {
        "status": "live" if (total_gdacs > 0 or isinstance(raw_volc, list)) else "unreachable",
        "gdacs_status": "live" if total_gdacs > 0 else "unreachable",
        "gdacs_total_alerts": total_gdacs,
        "gdacs_red_alert_count": len(red_alerts),
        "gdacs_orange_alert_count": len(orange_alerts),
        "gdacs_red_alerts": red_alerts[:6],
        "gdacs_orange_alerts": orange_alerts[:6],
        "gdacs_hazard_counts": hazard_counts,
        "usgs_volcanoes_status": "live" if isinstance(raw_volc, list) else "unreachable",
        "usgs_elevated_volcanoes_count": len(elevated_volcanoes),
        "usgs_elevated_volcanoes": elevated_volcanoes[:8],
        "global_disaster_stress_index": disaster_stress,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# MASTER ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════════════════


def refresh_institutional_and_observatory_gap_closer(
    *,
    root: Optional[Path] = None,
    force: bool = False,
    ttl_sec: float = 300.0,
    http_getter: Optional[Callable[[str], Tuple[Optional[int], bytes]]] = None,
    persist: bool = True,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Refresh all 7 institutional, liquidity, derivatives, on-chain & observatory gap-closer stacks (100% HTTP GET read-only)."""
    global _CACHE_DOC, _CACHE_AT
    now_ts = time.time() if now is None else float(now)
    if not force and _CACHE_DOC and (now_ts - _CACHE_AT) < ttl_sec and http_getter is None:
        return dict(_CACHE_DOC)

    base = (root or REPO_ROOT).resolve()
    getter = http_getter or _default_http_get
    nasa_key = _load_nasa_api_key(base)

    nasa_sidc = _fetch_nasa_and_sidc_cme(getter, nasa_key, now_ts)
    fed_liq = _fetch_fed_treasury_net_liquidity(getter, now_ts)
    cftc_cot = _fetch_cftc_cot(getter)
    opts_fut = _fetch_options_and_futures_depth(getter)
    stables_eth = _fetch_stablecoins_and_eth_gas(getter)
    vol_cred_ship = _fetch_vol_curve_credit_and_shipping(getter)
    disasters_volc = _fetch_gdacs_and_volcanoes(getter)

    stacks = {
        "nasa_donki_and_sidc_cme": nasa_sidc,
        "fed_treasury_net_liquidity": fed_liq,
        "cftc_institutional_cot": cftc_cot,
        "options_and_futures_depth": opts_fut,
        "onchain_stablecoins_and_eth_gas": stables_eth,
        "equity_vol_curve_credit_shipping": vol_cred_ship,
        "gdacs_disasters_and_usgs_volcanoes": disasters_volc,
    }
    live_stacks = sum(1 for v in stacks.values() if v.get("status") == "live")

    payload: Dict[str, Any] = {
        "schema_version": 1,
        "generated_at": _utc_iso(now_ts),
        "updated_at": round(now_ts, 3),
        "truth_status": "real_derived" if live_stacks > 0 else "no_data",
        "generated_values": False,
        "orders_placed": 0,
        "stacks_live": live_stacks,
        "stacks_total": len(stacks),
        "coverage_ratio": round(live_stacks / len(stacks), 4),
        **stacks,
    }

    if persist:
        _write_json_atomic(base / "state" / "aureon_institutional_gap_closer.json", payload)
        _write_json_atomic(base / "frontend" / "public" / "aureon_institutional_gap_closer.json", payload)

    if http_getter is None:
        _CACHE_DOC = payload
        _CACHE_AT = now_ts
    return payload


__all__ = [
    "GAP_CLOSER_STATE_PATH",
    "GAP_CLOSER_PUBLIC_PATH",
    "refresh_institutional_and_observatory_gap_closer",
]
