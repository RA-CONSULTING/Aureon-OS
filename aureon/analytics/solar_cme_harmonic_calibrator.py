"""Solar, Flare & CME Harmonic Calibration Engine (Parallel to Backtesting & Live Probability Fields).

Empirically aligns real open-source space-weather and geophysical telemetry:
  - NOAA SWPC 7-day GOES X-ray solar flares (`xray-flares-7-day.json`)
  - NOAA SWPC CME / geomagnetic / radio-blackout alerts & watches (`alerts.json`)
  - NOAA SWPC R/S/G space-weather scales & 3-day probabilities (`noaa-scales.json`)
  - NOAA SWPC 7-day 3-hour Planetary Kp index (`noaa-planetary-k-index.json`)
  - NOAA SWPC / Kyoto 7-day hourly Dst storm index (`kyoto-dst.json`)
  - NOAA SWPC real-time 1-minute solar wind plasma & IMF Bz (`rtsw_wind_1m.json`, `rtsw_mag_1m.json`)
  - USGS global M4.5+ earthquakes geophysical hazard feed (`4.5_day.geojson`)

against real multi-horizon (minute, hour, day) market bars for the 4 core Aureon
harmonic bellwethers:
  - Bitcoin (`BTC`)
  - Ethereum (`ETH`)
  - Gold (`GOLD` / `GC=F` / `PAXGUSD`)
  - Silver (`SILVER` / `SI=F`)

Guarantees:
  - Read-only public open-source feeds + local SQLite/state reads ONLY (`orders_placed = 0`).
  - ZERO fabricated numbers (`generated_values = False`): reports exact sample sizes `n`,
    realized correlations, empirical Brier scores, and honest `warming_up` / `real_derived`
    status when disturbed solar/CME buckets have small sample counts.
  - Strict 300s caching TTL so 25s daemon cycles remain sub-second on cache hits.
"""

from __future__ import annotations

import json
import math
import os
import sqlite3
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
HISTORY_DB_PATH = STATE_DIR / "aureon_global_history.sqlite"
SOLAR_CME_STATE_PATH = STATE_DIR / "aureon_solar_cme_harmonic_calibration.json"
SOLAR_CME_PUBLIC_PATH = REPO_ROOT / "frontend" / "public" / "aureon_solar_cme_harmonic_calibration.json"

# Public zero-API-key NOAA SWPC & USGS endpoints
NOAA_SCALES_URL = "https://services.swpc.noaa.gov/products/noaa-scales.json"
NOAA_FLARES_7D_URL = "https://services.swpc.noaa.gov/json/goes/primary/xray-flares-7-day.json"
NOAA_ALERTS_URL = "https://services.swpc.noaa.gov/products/alerts.json"
NOAA_KP_7D_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
NOAA_DST_7D_URL = "https://services.swpc.noaa.gov/products/kyoto-dst.json"
NOAA_RTSW_WIND_URL = "https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json"
NOAA_RTSW_MAG_URL = "https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json"
USGS_EQ_DAY_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"

# Public Yahoo Finance chart URLs for the 4 harmonic bellwethers (hour + minute bars)
HARMONIC_YAHOO_SYMBOLS: Dict[str, str] = {
    "BTC": "BTC-USD",
    "ETH": "ETH-USD",
    "GOLD": "GC%3DF",
    "SILVER": "SI%3DF",
}
HARMONIC_ASSETS: Tuple[str, ...] = ("BTC", "ETH", "GOLD", "SILVER")
HARMONIC_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("BTC", "ETH"),
    ("GOLD", "SILVER"),
    ("BTC", "GOLD"),
    ("BTC", "SILVER"),
    ("ETH", "GOLD"),
    ("ETH", "SILVER"),
)

_HTTP_OPENER = urllib.request.build_opener()
_HTTP_OPENER.addheaders = [("User-Agent", "aureon-solar-cme-calibrator/1.0")]

_CACHE_RESULT: Dict[str, Any] = {}
_CACHE_AT: float = 0.0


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


def _parse_ts(text: Any) -> Optional[float]:
    raw = str(text or "").strip()
    if not raw:
        return None
    norm = raw.replace(" ", "T")
    if norm.endswith("Z"):
        norm = norm[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(norm)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        return None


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


def _http_get_json(url: str, timeout: float = 4.5) -> Any:
    try:
        with _HTTP_OPENER.open(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _pearson_corr(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    n = min(len(xs), len(ys))
    if n < 3:
        return None
    x = [float(v) for v in xs[:n]]
    y = [float(v) for v in ys[:n]]
    mx = sum(x) / n
    my = sum(y) / n
    vx = sum((v - mx) ** 2 for v in x)
    vy = sum((v - my) ** 2 for v in y)
    if vx <= 1e-18 or vy <= 1e-18:
        return None
    cov = sum((x[i] - mx) * (y[i] - my) for i in range(n))
    return round(max(-1.0, min(1.0, cov / math.sqrt(vx * vy))), 4)


def _flare_class_rank(flare_class: str) -> Tuple[str, float]:
    """Convert GOES flare class string (e.g. 'C4.2', 'M1.8', 'X2.0') into (letter, log_strength)."""
    txt = str(flare_class or "").strip().upper()
    if not txt:
        return ("NONE", 0.0)
    letter = txt[0]
    mag = _finite(txt[1:], 1.0)
    base = {"A": 0.1, "B": 0.25, "C": 0.50, "M": 0.80, "X": 1.0}.get(letter, 0.0)
    if base <= 0.0:
        return ("NONE", 0.0)
    return (letter, round(_clamp(base + min(0.18, math.log10(max(1.0, mag)) * 0.15), 0.0, 1.0), 4))


def _parse_yahoo_bars(payload: Any) -> List[Tuple[int, float]]:
    """Extract sorted list of (epoch_sec, close_price) from Yahoo Finance chart JSON."""
    if not isinstance(payload, Mapping):
        return []
    chart = payload.get("chart")
    if not isinstance(chart, Mapping):
        return []
    results = chart.get("result")
    if not isinstance(results, list) or not results or not isinstance(results[0], Mapping):
        return []
    r0 = results[0]
    ts_list = r0.get("timestamp")
    indicators = r0.get("indicators") if isinstance(r0.get("indicators"), Mapping) else {}
    quotes = indicators.get("quote") if isinstance(indicators.get("quote"), list) else []
    if not isinstance(ts_list, list) or not quotes or not isinstance(quotes[0], Mapping):
        return []
    closes = quotes[0].get("close")
    if not isinstance(closes, list):
        return []
    out: List[Tuple[int, float]] = []
    for ts_val, c_val in zip(ts_list, closes):
        px = _finite(c_val, 0.0)
        if px > 0.0 and isinstance(ts_val, (int, float)):
            out.append((int(ts_val), px))
    out.sort(key=lambda x: x[0])
    return out


def _load_sqlite_minute_bars(
    db_path: Path,
    symbols: Sequence[str],
    since_sec: float,
) -> List[Tuple[int, float]]:
    """Read real 60s bars from local SQLite history DB using indexed (symbol, time_start_ms)."""
    if not db_path.is_file():
        return []
    since_ms = int(since_sec * 1000)
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.5)
        cur = con.cursor()
        for sym in symbols:
            rows = cur.execute(
                "SELECT time_start_ms, close FROM market_bars "
                "WHERE symbol = ? AND time_start_ms >= ? AND close > 0 "
                "ORDER BY time_start_ms ASC LIMIT 12000",
                (sym, since_ms),
            ).fetchall()
            if rows:
                con.close()
                # Deduplicate by minute bucket
                by_min: Dict[int, float] = {}
                for t_ms, close_px in rows:
                    sec = (int(t_ms) // 60000) * 60
                    px = _finite(close_px, 0.0)
                    if px > 0.0:
                        by_min[sec] = px
                return sorted(by_min.items())
        con.close()
    except Exception:
        pass
    return []


def _parse_noaa_alerts(raw_alerts: Any) -> Dict[str, Any]:
    """Parse NOAA SWPC alerts feed for CME, Type II/IV radio sweeps, geomagnetic storms & blackouts."""
    rows = raw_alerts if isinstance(raw_alerts, list) else []
    cme_events: List[Dict[str, Any]] = []
    geomag_events: List[Dict[str, Any]] = []
    flare_blackout_events: List[Dict[str, Any]] = []
    alert_hours: Dict[int, List[str]] = {}

    for row in rows[:80]:
        if not isinstance(row, Mapping):
            continue
        pid = str(row.get("product_id") or "").upper()
        issued_str = str(row.get("issue_datetime") or "")
        ts = _parse_ts(issued_str)
        msg = str(row.get("message") or "")
        msg_up = msg.upper()

        tags: List[str] = []
        if any(k in msg_up for k in ("CME", "CORONAL MASS EJECTION", "TYPE II", "TYPE IV", "HALO")):
            tags.append("CME")
            cme_events.append({"product_id": pid, "issued": issued_str, "ts": ts, "summary": msg.splitlines()[0][:120] if msg else pid})
        if any(k in msg_up for k in ("GEOMAGNETIC", "K-INDEX", "K04", "K05", "K06", "K07", "STORM", "WATA", "WARG")) or pid.startswith(("K0", "A2", "A3", "A4", "A5")):
            tags.append("GEOMAG")
            geomag_events.append({"product_id": pid, "issued": issued_str, "ts": ts, "summary": msg.splitlines()[0][:120] if msg else pid})
        if any(k in msg_up for k in ("X-RAY", "RADIO BLACKOUT", "PROTON", "ELECTRON", "M5", "X1", "X2")):
            tags.append("RADIATION_FLARE")
            flare_blackout_events.append({"product_id": pid, "issued": issued_str, "ts": ts, "summary": msg.splitlines()[0][:120] if msg else pid})

        if ts is not None and tags:
            hr_bucket = (int(ts) // 3600) * 3600
            alert_hours.setdefault(hr_bucket, []).extend(tags)

    return {
        "total_alerts": len(rows),
        "cme_alert_count": len(cme_events),
        "geomagnetic_alert_count": len(geomag_events),
        "radiation_flare_alert_count": len(flare_blackout_events),
        "recent_cme_alerts": cme_events[:8],
        "recent_geomagnetic_alerts": geomag_events[:8],
        "recent_radiation_alerts": flare_blackout_events[:8],
        "alert_hours": alert_hours,
    }


def _parse_noaa_scales(raw_scales: Any) -> Dict[str, Any]:
    if not isinstance(raw_scales, Mapping):
        return {"available": False}
    cur = raw_scales.get("0") if isinstance(raw_scales.get("0"), Mapping) else {}
    day1 = raw_scales.get("1") if isinstance(raw_scales.get("1"), Mapping) else {}
    day2 = raw_scales.get("2") if isinstance(raw_scales.get("2"), Mapping) else {}

    def _s_int(blk: Mapping[str, Any], key: str) -> int:
        sub = blk.get(key) if isinstance(blk.get(key), Mapping) else {}
        return int(_finite(sub.get("Scale"), 0.0))

    r_cur = _s_int(cur, "R")
    s_cur = _s_int(cur, "S")
    g_cur = _s_int(cur, "G")
    d1_r = day1.get("R") if isinstance(day1.get("R"), Mapping) else {}
    d1_s = day1.get("S") if isinstance(day1.get("S"), Mapping) else {}
    d2_g = day2.get("G") if isinstance(day2.get("G"), Mapping) else {}

    return {
        "available": True,
        "date_stamp": cur.get("DateStamp"),
        "time_stamp": cur.get("TimeStamp"),
        "current_R_radio_blackout": r_cur,
        "current_S_solar_radiation": s_cur,
        "current_G_geomagnetic_storm": g_cur,
        "forecast_24h_R1_R2_prob_pct": int(_finite(d1_r.get("MinorProb"), 0.0)),
        "forecast_24h_R3_plus_prob_pct": int(_finite(d1_r.get("MajorProb"), 0.0)),
        "forecast_24h_S1_plus_prob_pct": int(_finite(d1_s.get("Prob"), 0.0)),
        "forecast_next_day_G_scale": int(_finite(d2_g.get("Scale"), 0.0)),
    }


def _parse_usgs_earthquakes(raw_usgs: Any) -> Dict[str, Any]:
    if not isinstance(raw_usgs, Mapping) or not isinstance(raw_usgs.get("features"), list):
        return {"available": False, "count_24h": 0, "max_magnitude": 0.0, "major_events": []}
    feats = raw_usgs["features"]
    mags: List[float] = []
    major: List[Dict[str, Any]] = []
    for f in feats:
        if not isinstance(f, Mapping):
            continue
        props = f.get("properties") if isinstance(f.get("properties"), Mapping) else {}
        mag = _finite(props.get("mag"), 0.0)
        if mag <= 0.0:
            continue
        mags.append(mag)
        if mag >= 5.5:
            major.append(
                {
                    "magnitude": round(mag, 2),
                    "place": str(props.get("place") or ""),
                    "tsumi_flag": int(_finite(props.get("tsunami"), 0.0)),
                }
            )
    major.sort(key=lambda x: x["magnitude"], reverse=True)
    max_mag = round(max(mags), 2) if mags else 0.0
    seismic_stress = round(_clamp((max_mag - 4.5) / 3.5, 0.0, 1.0), 4) if mags else 0.0
    return {
        "available": True,
        "count_24h": len(mags),
        "max_magnitude": max_mag,
        "seismic_hazard_index": seismic_stress,
        "major_events": major[:5],
    }


def _bars_to_hourly_returns(bars: Sequence[Tuple[int, float]]) -> Dict[int, float]:
    """Convert sorted (epoch_sec, close) bars into hourly % return dict keyed by hour epoch."""
    by_hr: Dict[int, float] = {}
    for ts, px in bars:
        if px > 0:
            hr = (int(ts) // 3600) * 3600
            by_hr[hr] = px
    hrs = sorted(by_hr.keys())
    rets: Dict[int, float] = {}
    for i in range(1, len(hrs)):
        h_prev, h_cur = hrs[i - 1], hrs[i]
        # Skip multi-day weekend gaps (> 6 hours) for clean hourly return alignment
        if (h_cur - h_prev) > 6 * 3600:
            continue
        p0, p1 = by_hr[h_prev], by_hr[h_cur]
        if p0 > 0:
            rets[h_cur] = round(((p1 - p0) / p0) * 100.0, 5)
    return rets


def _bars_to_daily_returns(bars: Sequence[Tuple[int, float]]) -> Dict[str, float]:
    """Compute UTC day % returns (open-close within day or prev-day close to day close)."""
    by_day: Dict[str, List[float]] = {}
    for ts, px in bars:
        if px > 0:
            dstr = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
            by_day.setdefault(dstr, []).append(px)
    days = sorted(by_day.keys())
    out: Dict[str, float] = {}
    prev_close: Optional[float] = None
    for d in days:
        seq = by_day[d]
        first_p, last_p = seq[0], seq[-1]
        ref = prev_close if (prev_close is not None and prev_close > 0) else first_p
        if ref > 0:
            out[d] = round(((last_p - ref) / ref) * 100.0, 4)
        prev_close = last_p
    return out


def _evaluate_flare_minute_responses(
    flares: Sequence[Mapping[str, Any]],
    minute_bars_by_asset: Mapping[str, Sequence[Tuple[int, float]]],
) -> Dict[str, Any]:
    """Measure real 15-minute and 60-minute post-flare return & volatility across BTC/ETH/GOLD/SILVER."""
    per_asset: Dict[str, Dict[str, Any]] = {}
    for asset in HARMONIC_ASSETS:
        bars = minute_bars_by_asset.get(asset) or []
        if len(bars) < 20:
            per_asset[asset] = {"sample_n_15m": 0, "sample_n_60m": 0, "status": "insufficient_minute_bars"}
            continue
        ts_list = [b[0] for b in bars]
        px_map = {b[0]: b[1] for b in bars}
        min_ts, max_ts = ts_list[0], ts_list[-1]

        def _nearest_px(
            target_sec: int,
            max_tol: int = 300,
            _min_ts: int = min_ts,
            _max_ts: int = max_ts,
            _ts_list: Sequence[int] = ts_list,
            _px_map: Mapping[int, float] = px_map,
        ) -> Optional[float]:
            if target_sec < _min_ts - max_tol or target_sec > _max_ts + max_tol:
                return None
            # Binary search
            lo, hi = 0, len(_ts_list) - 1
            while lo < hi:
                mid = (lo + hi) // 2
                if _ts_list[mid] < target_sec:
                    lo = mid + 1
                else:
                    hi = mid
            best_t = _ts_list[lo]
            if lo > 0 and abs(_ts_list[lo - 1] - target_sec) < abs(best_t - target_sec):
                best_t = _ts_list[lo - 1]
            if abs(best_t - target_sec) <= max_tol:
                return _px_map[best_t]
            return None

        r15_list: List[float] = []
        r60_list: List[float] = []
        cm_r15_list: List[float] = []
        for fl in flares:
            t_max = _parse_ts(fl.get("max_time") or fl.get("begin_time") or fl.get("time_tag"))
            if t_max is None:
                continue
            p0 = _nearest_px(int(t_max), max_tol=240)
            if not p0 or p0 <= 0:
                continue
            p15 = _nearest_px(int(t_max) + 900, max_tol=240)
            p60 = _nearest_px(int(t_max) + 3600, max_tol=360)
            letter, _ = _flare_class_rank(str(fl.get("max_class") or ""))
            if p15 is not None:
                ret15 = ((p15 - p0) / p0) * 100.0
                r15_list.append(ret15)
                if letter in {"C", "M", "X"}:
                    cm_r15_list.append(ret15)
            if p60 is not None:
                r60_list.append(((p60 - p0) / p0) * 100.0)

        def _stats(vals: List[float]) -> Dict[str, Any]:
            if not vals:
                return {"n": 0, "mean_ret_pct": None, "abs_vol_pct": None, "up_rate": None}
            n = len(vals)
            mean_r = sum(vals) / n
            abs_v = sum(abs(v) for v in vals) / n
            up_r = sum(1 for v in vals if v > 0) / n
            return {
                "n": n,
                "mean_ret_pct": round(mean_r, 4),
                "abs_vol_pct": round(abs_v, 4),
                "up_rate": round(up_r, 4),
            }

        per_asset[asset] = {
            "bars_available": len(bars),
            "post_flare_15m": _stats(r15_list),
            "post_flare_60m": _stats(r60_list),
            "post_cmx_flare_15m": _stats(cm_r15_list),
            "status": "real_derived" if (r15_list or r60_list) else "warming_up",
        }
    return per_asset


def run_solar_cme_harmonic_calibration(
    *,
    root: Optional[Path] = None,
    force: bool = False,
    ttl_sec: float = 300.0,
    json_getter: Optional[Callable[[str], Any]] = None,
    research_telemetry: Optional[Mapping[str, Any]] = None,
    persist: bool = True,
) -> Dict[str, Any]:
    """Fetch live NOAA SWPC solar/CME + USGS geophysical feeds + HNC research solar/GNSS feeds,
    align across minute/hour/day horizons with Bitcoin, ETH, Gold, and Silver, and compute
    empirically calibrated regime correlations, backtest Brier scores, and bounded live
    probability adjustments.
    """
    global _CACHE_RESULT, _CACHE_AT
    now = time.time()
    if (
        not force
        and _CACHE_RESULT
        and (now - _CACHE_AT) < ttl_sec
        and json_getter is None
        and research_telemetry is None
    ):
        return dict(_CACHE_RESULT)

    base = (root or REPO_ROOT).resolve()
    now_iso = _utc_iso(now)

    def _get(url: str) -> Any:
        if json_getter is not None:
            return json_getter(url)
        return _http_get_json(url, timeout=4.5)

    # 1. Live Space Weather, Solar Flare, CME Alert & Geophysical Feeds
    raw_scales = _get(NOAA_SCALES_URL)
    raw_flares = _get(NOAA_FLARES_7D_URL)
    raw_alerts = _get(NOAA_ALERTS_URL)
    raw_kp = _get(NOAA_KP_7D_URL)
    raw_dst = _get(NOAA_DST_7D_URL)
    raw_wind = _get(NOAA_RTSW_WIND_URL)
    raw_mag = _get(NOAA_RTSW_MAG_URL)
    raw_usgs = _get(USGS_EQ_DAY_URL)

    scales = _parse_noaa_scales(raw_scales)
    flares: List[Dict[str, Any]] = [r for r in (raw_flares if isinstance(raw_flares, list) else []) if isinstance(r, Mapping)]
    alerts_info = _parse_noaa_alerts(raw_alerts)
    usgs_info = _parse_usgs_earthquakes(raw_usgs)

    # Parse 7-day Kp series -> hourly lookup
    kp_points: List[Tuple[int, float]] = []
    if isinstance(raw_kp, list):
        for row in raw_kp:
            if isinstance(row, Mapping):
                ts = _parse_ts(row.get("time_tag"))
                kp_v = _finite(row.get("Kp", row.get("kp")), -1.0)
                if ts is not None and kp_v >= 0.0:
                    kp_points.append((int(ts), kp_v))
    kp_points.sort(key=lambda x: x[0])

    # Parse 7-day Kyoto Dst hourly series
    dst_by_hour: Dict[int, float] = {}
    if isinstance(raw_dst, list):
        for row in raw_dst:
            if isinstance(row, Mapping):
                ts = _parse_ts(row.get("time_tag"))
                d_val = row.get("dst")
                if ts is not None and d_val is not None:
                    dv = _finite(d_val, 0.0)
                    dst_by_hour[(int(ts) // 3600) * 3600] = dv

    # Parse real-time solar wind plasma & IMF Bz
    latest_wind_speed: Optional[float] = None
    latest_density: Optional[float] = None
    if isinstance(raw_wind, list):
        for row in raw_wind:
            if isinstance(row, Mapping) and row.get("proton_speed") is not None:
                latest_wind_speed = round(_finite(row.get("proton_speed"), 0.0), 2)
                latest_density = round(_finite(row.get("proton_density"), 0.0), 2)
                break
    latest_bz: Optional[float] = None
    latest_bt: Optional[float] = None
    if isinstance(raw_mag, list):
        for row in raw_mag:
            if isinstance(row, Mapping) and row.get("bz_gsm") is not None:
                latest_bz = round(_finite(row.get("bz_gsm"), 0.0), 2)
                latest_bt = round(_finite(row.get("bt"), 0.0), 2)
                break

    kp_3h_latest = kp_points[-1][1] if kp_points else None
    current_kp = kp_3h_latest
    max_kp_7d = round(max(v for _, v in kp_points), 2) if kp_points else None
    current_dst = dst_by_hour[max(dst_by_hour.keys())] if dst_by_hour else None
    min_dst_7d = round(min(dst_by_hour.values()), 2) if dst_by_hour else None

    # Flare summary (24h & 7d)
    flares_24h: List[Dict[str, Any]] = []
    flare_flux_by_hour: Dict[int, float] = {}
    flare_class_counts_7d: Dict[str, int] = {"A": 0, "B": 0, "C": 0, "M": 0, "X": 0}
    strongest_flare_7d = {"max_class": "NONE", "strength": 0.0, "max_time": None}
    for fl in flares:
        t_max = _parse_ts(fl.get("max_time") or fl.get("begin_time") or fl.get("time_tag"))
        mcls = str(fl.get("max_class") or "")
        letter, strength = _flare_class_rank(mcls)
        if letter in flare_class_counts_7d:
            flare_class_counts_7d[letter] += 1
        if strength > strongest_flare_7d["strength"]:
            strongest_flare_7d = {"max_class": mcls, "strength": strength, "max_time": fl.get("max_time")}
        if t_max is not None:
            hr = (int(t_max) // 3600) * 3600
            xrl = _finite(fl.get("max_xrlong"), 0.0)
            flare_flux_by_hour[hr] = max(flare_flux_by_hour.get(hr, 0.0), xrl)
            if (now - t_max) <= 86400.0:
                flares_24h.append({"max_class": mcls, "max_time": fl.get("max_time"), "max_xrlong": xrl})

    # 2. Fetch Real Multi-Horizon Market Bars for BTC, ETH, GOLD, SILVER
    hourly_bars: Dict[str, List[Tuple[int, float]]] = {}
    minute_bars: Dict[str, List[Tuple[int, float]]] = {}
    db_path = base / "state" / "aureon_global_history.sqlite"

    for asset, ysym in HARMONIC_YAHOO_SYMBOLS.items():
        y_1h = _get(f"https://query1.finance.yahoo.com/v8/finance/chart/{ysym}?range=7d&interval=1h")
        hourly_bars[asset] = _parse_yahoo_bars(y_1h)
        # Prefer local SQLite 60s bars for BTC/ETH/Gold-proxy, supplement with Yahoo 1m for Gold/Silver
        if asset == "BTC":
            mb = _load_sqlite_minute_bars(db_path, ("BTCUSD", "BTCUSDT"), now - 7 * 86400)
        elif asset == "ETH":
            mb = _load_sqlite_minute_bars(db_path, ("ETHUSD", "ETHUSDT"), now - 7 * 86400)
        elif asset == "GOLD":
            mb = _load_sqlite_minute_bars(db_path, ("PAXGUSD", "XAUTUSD"), now - 7 * 86400)
            if len(mb) < 60:
                mb = _parse_yahoo_bars(_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{ysym}?range=1d&interval=1m"))
        else:
            mb = _parse_yahoo_bars(_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{ysym}?range=1d&interval=1m"))
        minute_bars[asset] = mb

    # 3. Hourly Horizon Alignment & Empirical Correlation / Regime Analysis (7d)
    hourly_rets: Dict[str, Dict[int, float]] = {a: _bars_to_hourly_returns(hourly_bars[a]) for a in HARMONIC_ASSETS}
    all_hours = sorted(
        set().union(*(hourly_rets[a].keys() for a in HARMONIC_ASSETS))
    )

    def _kp_at_hour(hr: int) -> Optional[float]:
        if not kp_points:
            return None
        best_v = None
        for t_kp, v_kp in kp_points:
            if t_kp <= hr:
                best_v = v_kp
            else:
                break
        return best_v if best_v is not None else kp_points[0][1]

    alert_hours_map = alerts_info["alert_hours"]
    quiet_hours: List[int] = []
    disturbed_hours: List[int] = []
    hour_solar_table: Dict[int, Dict[str, Any]] = {}

    for hr in all_hours:
        kp_v = _kp_at_hour(hr)
        dst_v = dst_by_hour.get(hr)
        fx_v = flare_flux_by_hour.get(hr, 0.0)
        al_tags = alert_hours_map.get(hr, [])
        is_disturbed = bool(
            (kp_v is not None and kp_v >= 3.0)
            or (dst_v is not None and dst_v <= -20.0)
            or (fx_v >= 1e-6)  # C1.0+ solar flare
            or bool(al_tags)
        )
        hour_solar_table[hr] = {
            "kp": kp_v,
            "dst": dst_v,
            "flare_flux": fx_v,
            "alert_tags": al_tags,
            "disturbed": is_disturbed,
        }
        if is_disturbed:
            disturbed_hours.append(hr)
        else:
            quiet_hours.append(hr)

    # Cross-harmonic correlations overall, in QUIET solar hours, and in DISTURBED/CME solar hours
    def _pair_corrs(hour_subset: Sequence[int]) -> Dict[str, Any]:
        res: Dict[str, Any] = {}
        for a, b in HARMONIC_PAIRS:
            xs, ys = [], []
            for h in hour_subset:
                if h in hourly_rets[a] and h in hourly_rets[b]:
                    xs.append(hourly_rets[a][h])
                    ys.append(hourly_rets[b][h])
            res[f"{a}_{b}"] = {"corr": _pearson_corr(xs, ys), "n": len(xs)}
        return res

    overall_harmonic_corrs = _pair_corrs(all_hours)
    quiet_harmonic_corrs = _pair_corrs(quiet_hours)
    disturbed_harmonic_corrs = _pair_corrs(disturbed_hours)

    # Per-asset empirical behavior & solar-index correlations (Kp, Dst, FlareFlux) + Backtest Brier Score
    per_asset_hourly_calibration: Dict[str, Any] = {}
    brier_terms: List[float] = []
    hit_terms: List[int] = []

    for asset in HARMONIC_ASSETS:
        rmap = hourly_rets[asset]
        q_rets = [rmap[h] for h in quiet_hours if h in rmap]
        d_rets = [rmap[h] for h in disturbed_hours if h in rmap]

        kp_x, kp_y = [], []
        dst_x, dst_y = [], []
        for h, ret in rmap.items():
            st = hour_solar_table.get(h, {})
            if st.get("kp") is not None:
                kp_x.append(float(st["kp"]))
                kp_y.append(ret)
            if st.get("dst") is not None:
                dst_x.append(float(st["dst"]))
                dst_y.append(ret)

        q_mean = round(sum(q_rets) / len(q_rets), 5) if q_rets else None
        d_mean = round(sum(d_rets) / len(d_rets), 5) if d_rets else None
        q_vol = round(sum(abs(v) for v in q_rets) / len(q_rets), 5) if q_rets else None
        d_vol = round(sum(abs(v) for v in d_rets) / len(d_rets), 5) if d_rets else None
        vol_ratio = round(d_vol / max(1e-6, q_vol), 4) if (q_vol is not None and d_vol is not None and q_vol > 0) else None
        q_up = round(sum(1 for v in q_rets if v > 0) / len(q_rets), 4) if q_rets else None
        d_up = round(sum(1 for v in d_rets if v > 0) / len(d_rets), 4) if d_rets else None

        # Walk-forward expanding-window empirical backtest (predicting next-hour up probability from regime prior)
        sorted_hrs = sorted(rmap.keys())
        asset_brier: List[float] = []
        asset_hits: List[int] = []
        q_up_cnt, q_tot = 2.0, 4.0  # Laplace prior 0.50
        d_up_cnt, d_tot = 2.0, 4.0
        for h in sorted_hrs:
            ret = rmap[h]
            y_up = 1.0 if ret > 0.0 else 0.0
            is_d = bool(hour_solar_table.get(h, {}).get("disturbed", False))
            p_pred = (d_up_cnt / d_tot) if is_d else (q_up_cnt / q_tot)
            asset_brier.append((p_pred - y_up) ** 2)
            pred_up = p_pred >= 0.5
            asset_hits.append(1 if (pred_up == (y_up == 1.0)) else 0)
            if is_d:
                d_up_cnt += y_up
                d_tot += 1.0
            else:
                q_up_cnt += y_up
                q_tot += 1.0

        brier_terms.extend(asset_brier)
        hit_terms.extend(asset_hits)

        per_asset_hourly_calibration[asset] = {
            "total_hours": len(rmap),
            "quiet_hours": {"n": len(q_rets), "mean_ret_pct": q_mean, "mean_abs_vol_pct": q_vol, "up_rate": q_up},
            "disturbed_solar_cme_hours": {"n": len(d_rets), "mean_ret_pct": d_mean, "mean_abs_vol_pct": d_vol, "up_rate": d_up},
            "disturbed_vs_quiet_vol_ratio": vol_ratio,
            "corr_with_kp": _pearson_corr(kp_x, kp_y),
            "corr_with_dst": _pearson_corr(dst_x, dst_y),
            "walk_forward_backtest": {
                "n": len(asset_brier),
                "hit_rate": round(sum(asset_hits) / len(asset_hits), 4) if asset_hits else None,
                "brier_score": round(sum(asset_brier) / len(asset_brier), 4) if asset_brier else None,
            },
        }

    # 4. Daily Horizon Alignment (exact days with flares/Kp/Dst vs BTC/ETH/GOLD/SILVER daily returns)
    daily_rets = {a: _bars_to_daily_returns(hourly_bars[a]) for a in HARMONIC_ASSETS}
    all_days = sorted(set().union(*(daily_rets[a].keys() for a in HARMONIC_ASSETS)))
    day_timeline: List[Dict[str, Any]] = []
    for dstr in all_days[-7:]:
        d_kp = [v for t, v in kp_points if datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d") == dstr]
        d_dst = [v for t, v in dst_by_hour.items() if datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d") == dstr]
        d_flares = [
            str(fl.get("max_class") or "")
            for fl in flares
            if str(fl.get("max_time") or fl.get("time_tag") or "").startswith(dstr)
        ]
        asset_day_ret = {a: daily_rets[a].get(dstr) for a in HARMONIC_ASSETS}
        present_vals = [v for v in asset_day_ret.values() if isinstance(v, (int, float))]
        btc_r = asset_day_ret.get("BTC")
        gold_r = asset_day_ret.get("GOLD")
        if len(present_vals) >= 3 and all(v > 0 for v in present_vals):
            pattern = "HARMONIC_CONVERGENCE_UP"
        elif len(present_vals) >= 3 and all(v < 0 for v in present_vals):
            pattern = "HARMONIC_CONVERGENCE_DOWN"
        elif isinstance(btc_r, (int, float)) and isinstance(gold_r, (int, float)) and (btc_r * gold_r < 0):
            pattern = "METALS_VS_CRYPTO_DIVERGENCE"
        else:
            pattern = "MIXED_DISPERSION"
        day_timeline.append(
            {
                "date_utc": dstr,
                "max_kp": round(max(d_kp), 2) if d_kp else None,
                "min_dst_nt": round(min(d_dst), 1) if d_dst else None,
                "flare_count": len(d_flares),
                "top_flares": d_flares[-3:],
                "returns_pct": asset_day_ret,
                "harmonic_pattern": pattern,
            }
        )

    # 5. Minute Horizon Post-Flare Response
    minute_flare_response = _evaluate_flare_minute_responses(flares, minute_bars)

    # 6. Classify Current Live Solar & CME Regime + Bounded Probability Field Calibration
    research_snap: Dict[str, Any] = {}
    if isinstance(research_telemetry, Mapping):
        research_snap = dict(research_telemetry)
    else:
        try:
            from aureon.data_feeds.aureon_research_solar_bridge import (
                refresh_research_solar_telemetry,
            )

            research_snap = refresh_research_solar_telemetry(
                root=base,
                force=force,
                ttl_sec=ttl_sec,
                json_getter=json_getter,
                persist=persist,
                now=now,
            )
        except Exception:
            research_snap = {}

    r_kp = research_snap.get("kp_telemetry") if isinstance(research_snap.get("kp_telemetry"), Mapping) else {}
    r_goes = research_snap.get("goes_xrs_telemetry") if isinstance(research_snap.get("goes_xrs_telemetry"), Mapping) else {}
    r_rstn = research_snap.get("rstn_radio_telemetry") if isinstance(research_snap.get("rstn_radio_telemetry"), Mapping) else {}
    r_gnss = research_snap.get("gnss_roti_telemetry") if isinstance(research_snap.get("gnss_roti_telemetry"), Mapping) else {}
    r_glotec = research_snap.get("glotec_hubs_telemetry") if isinstance(research_snap.get("glotec_hubs_telemetry"), Mapping) else {}
    r_g5 = research_snap.get("hnc_gate_g5") if isinstance(research_snap.get("hnc_gate_g5"), Mapping) else {}
    r_guard = research_snap.get("trading_execution_guard") if isinstance(research_snap.get("trading_execution_guard"), Mapping) else {}

    hnc_g5_verdict = str(r_g5.get("verdict") or "HOLD")
    hnc_g5_reason = str(r_g5.get("reason") or "")
    gnss_roti_val = r_gnss.get("roti_tecu_min")
    gnss_roti_num = _finite(gnss_roti_val, -1.0) if gnss_roti_val is not None else None
    rstn_burst_active = bool(r_rstn.get("radio_burst_active", False))
    goes_m1_live = bool(r_goes.get("m1_plus_flare_active", False))
    glotec_skew_ns = r_glotec.get("max_hub_delay_skew_ns")
    iono_slippage_bps = round(_finite(r_guard.get("ionospheric_slippage_buffer_bps"), 0.0), 3)

    unified_kp: Dict[str, Any] = {}
    if json_getter is None:
        try:
            from aureon.data_feeds.aureon_research_solar_bridge import (
                read_unified_kp_telemetry,
            )

            unified_kp = read_unified_kp_telemetry(base, max_age_sec=900.0, now=now)
        except Exception:
            unified_kp = {}

    # Prefer live 1-minute NOAA estimated_kp when running live (json_getter is None)
    # while keeping 3-hour kp_points for historical 7-day correlations and offline mocks.
    kp_1m_noaa: Optional[float] = None
    if json_getter is None:
        ukp_1m = (
            unified_kp.get("noaa_kp")
            if unified_kp.get("source") != "solar_cme_harmonic_calibration"
            else None
        )
        for cand in (ukp_1m, r_kp.get("noaa_kp")):
            if cand is not None and not isinstance(cand, bool):
                val = _finite(cand, -1.0)
                if 0.0 <= val <= 9.0:
                    kp_1m_noaa = round(val, 3)
                    break
        if kp_1m_noaa is not None:
            current_kp = kp_1m_noaa
        elif r_kp.get("consensus_kp") is not None:
            current_kp = round(_finite(r_kp.get("consensus_kp"), 0.0), 3)

    gfz_kp_val: Optional[float] = None
    raw_gfz_cand = r_kp.get("gfz_kp")
    if raw_gfz_cand is None and json_getter is None:
        raw_gfz_cand = unified_kp.get("gfz_kp")
    if raw_gfz_cand is not None and not isinstance(raw_gfz_cand, bool):
        gv = _finite(raw_gfz_cand, -1.0)
        if 0.0 <= gv <= 9.0:
            gfz_kp_val = round(gv, 3)

    consensus_kp_val: Optional[float] = None
    kp_divergence_val: Optional[float] = None
    if current_kp is not None and gfz_kp_val is not None:
        consensus_kp_val = round(max(current_kp, gfz_kp_val), 3)
        kp_divergence_val = round(abs(current_kp - gfz_kp_val), 3)
    elif current_kp is not None:
        consensus_kp_val = round(current_kp, 3)
    elif gfz_kp_val is not None:
        consensus_kp_val = gfz_kp_val

    kp_source_timestamp = (
        (unified_kp.get("noaa_time_tag") if json_getter is None else None)
        or r_kp.get("noaa_time_tag")
    )

    r_sc = int(scales.get("current_R_radio_blackout", 0) or 0)
    s_sc = int(scales.get("current_S_solar_radiation", 0) or 0)
    g_sc = int(scales.get("current_G_geomagnetic_storm", 0) or 0)
    kp_now = _finite(consensus_kp_val, 0.0) if consensus_kp_val is not None else 0.0
    dst_now = _finite(current_dst, 0.0)
    bz_now = _finite(latest_bz, 0.0)
    wind_now = _finite(latest_wind_speed, 380.0)
    cme_recent_24h = sum(1 for e in alerts_info["recent_cme_alerts"] if e.get("ts") and (now - float(e["ts"])) <= 86400.0)
    mx_flares_24h = sum(1 for fl in flares_24h if _flare_class_rank(str(fl.get("max_class") or ""))[0] in {"M", "X"})

    if g_sc >= 3 or r_sc >= 3 or kp_now >= 7.0 or dst_now <= -100.0:
        solar_cme_regime = "SEVERE_SOLAR_CME_STORM"
        geomag_stress = 0.90
    elif g_sc >= 1 or cme_recent_24h > 0 or kp_now >= 5.0 or dst_now <= -50.0 or (bz_now <= -8.0 and wind_now >= 500.0):
        solar_cme_regime = "CME_STORM_WATCH"
        geomag_stress = 0.68
    elif r_sc >= 1 or mx_flares_24h > 0 or s_sc >= 1 or goes_m1_live or rstn_burst_active:
        solar_cme_regime = "FLARE_ACTIVE"
        geomag_stress = 0.52
    elif kp_now >= 3.5 or dst_now <= -25.0 or wind_now >= 520.0 or (gnss_roti_num is not None and gnss_roti_num >= 0.142) or hnc_g5_verdict == "VETO":
        solar_cme_regime = "GEOMAGNETIC_UNSETTLED"
        geomag_stress = 0.35
    else:
        solar_cme_regime = "QUIET_BASELINE"
        geomag_stress = round(_clamp(kp_now / 12.0 + max(0.0, -dst_now) / 150.0, 0.0, 0.30), 4)

    if gnss_roti_num is not None and gnss_roti_num >= 0.142:
        geomag_stress = round(_clamp(geomag_stress + min(0.18, gnss_roti_num * 0.4), 0.0, 0.98), 4)
    if rstn_burst_active:
        geomag_stress = round(_clamp(geomag_stress + 0.10, 0.0, 0.98), 4)

    # Empirical dampening: cap probability adjustment tightly in [-0.05, +0.03] scaled by sample confidence
    n_disturbed = len(disturbed_hours)
    sample_confidence = round(_clamp(n_disturbed / 36.0, 0.10, 1.0), 4)
    btc_vol_exp = _finite((per_asset_hourly_calibration.get("BTC") or {}).get("disturbed_vs_quiet_vol_ratio"), 1.0)
    gold_d_mean = _finite(((per_asset_hourly_calibration.get("GOLD") or {}).get("disturbed_solar_cme_hours") or {}).get("mean_ret_pct"), 0.0)
    btc_d_mean = _finite(((per_asset_hourly_calibration.get("BTC") or {}).get("disturbed_solar_cme_hours") or {}).get("mean_ret_pct"), 0.0)

    if solar_cme_regime in {"SEVERE_SOLAR_CME_STORM", "CME_STORM_WATCH"}:
        # Elevated geomagnetic/CME storm increases intraday whipsaw -> slightly tighter risk-asset confidence, small safe-haven buffer if supported
        crypto_adj = round(_clamp((-0.03 if btc_d_mean <= 0 else -0.015) * sample_confidence, -0.05, 0.02), 4)
        metals_adj = round(_clamp((+0.02 if gold_d_mean >= 0 else -0.01) * sample_confidence, -0.03, 0.03), 4)
        vol_buffer_mult = round(_clamp(max(1.05, min(1.35, btc_vol_exp)), 1.0, 1.35), 4)
    elif solar_cme_regime in {"FLARE_ACTIVE", "GEOMAGNETIC_UNSETTLED"}:
        crypto_adj = round(_clamp(-0.012 * sample_confidence, -0.03, 0.02), 4)
        metals_adj = round(_clamp((+0.01 if gold_d_mean > 0 else 0.0) * sample_confidence, -0.02, 0.02), 4)
        vol_buffer_mult = round(_clamp(max(1.0, min(1.20, btc_vol_exp)), 1.0, 1.20), 4)
    else:
        crypto_adj = 0.005
        metals_adj = 0.005
        vol_buffer_mult = 1.0

    feeds_live = sum(
        1
        for x in (
            scales.get("available"),
            bool(flares),
            alerts_info["total_alerts"] > 0,
            bool(kp_points),
            bool(dst_by_hour),
            latest_wind_speed is not None,
            usgs_info.get("available"),
        )
        if x
    )
    overall_bt_brier = round(sum(brier_terms) / len(brier_terms), 4) if brier_terms else None
    overall_bt_hit = round(sum(hit_terms) / len(hit_terms), 4) if hit_terms else None
    truth_status = "real_derived" if (feeds_live >= 3 and len(all_hours) >= 24) else ("warming_up" if feeds_live > 0 else "no_data")

    planetary_harmonic_summary: Dict[str, Any] = {"available": False, "truth_status": "no_data"}
    try:
        from aureon.harmonic.aureon_solar_system_harmonic_synthesis import (
            load_cached_solar_system_harmonic_synthesis,
        )

        sh_snap = load_cached_solar_system_harmonic_synthesis(root=base, max_age_sec=1800.0, now=now)
        if isinstance(sh_snap, dict) and sh_snap.get("truth_status") in {"real_observed", "real_derived"}:
            sh_l1 = sh_snap.get("pefc_layer1_phi_substrate") or {}
            sh_bridge = sh_l1.get("phi_squared_bridge") or {}
            sh_oct = sh_l1.get("planetary_cosmic_octave") or {}
            sh_l2 = sh_snap.get("pefc_layer2_coherence_dynamics") or {}
            sh_l3 = sh_snap.get("pefc_layer3_astronomical_forcing") or {}
            sh_top = (sh_l3.get("top_harmonic_candidates") or [{}])[0]
            planetary_harmonic_summary = {
                "available": True,
                "truth_status": sh_snap.get("truth_status"),
                "planetary_harmonic_organism_coherence": sh_snap.get("planetary_harmonic_organism_coherence"),
                "psi_t": sh_l2.get("psi_t"),
                "purity_P_t": sh_l2.get("purity_P_t"),
                "phi_bridge_error_ppb": sh_bridge.get("error_ppb"),
                "mean_orbital_resonance_precision": sh_oct.get("mean_orbital_resonance_precision"),
                "venus_earth_pentagram_alignment": sh_oct.get("venus_earth_pentagram_alignment"),
                "phi_x_schumann_optimal_hz": (sh_oct.get("schumann_and_epas_carrier") or {}).get(
                    "phi_x_schumann_optimal_hz"
                ),
                "top_harmonic_candidate": sh_top.get("full_name"),
                "dark_comets_on_sentry_count": sh_l3.get("dark_comets_on_sentry_count", 0),
            }
    except Exception:
        pass

    payload: Dict[str, Any] = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": round(now, 3),
        "truth_status": truth_status,
        "generated_values": False,
        "orders_placed": 0,
        "solar_cme_regime": solar_cme_regime,
        "geomagnetic_stress_index": round(geomag_stress, 4),
        "sample_confidence": sample_confidence,
        "planetary_harmonic_research": planetary_harmonic_summary,
        "live_space_weather_telemetry": {
            "feeds_live": feeds_live,
            "feeds_total": 7,
            "current_kp": current_kp,
            "kp_index": current_kp,
            "kp_1m_noaa": kp_1m_noaa,
            "kp_3h_noaa": kp_3h_latest,
            "gfz_kp": gfz_kp_val,
            "consensus_kp": consensus_kp_val,
            "kp_divergence": kp_divergence_val,
            "kp_source_timestamp": kp_source_timestamp,
            "max_kp_7d": max_kp_7d,
            "current_dst_nt": current_dst,
            "min_dst_7d_nt": min_dst_7d,
            "solar_wind_speed_km_s": latest_wind_speed,
            "solar_wind_density_p_cm3": latest_density,
            "imf_bz_nt": latest_bz,
            "imf_bt_nt": latest_bt,
            "noaa_scales": scales,
            "flares_24h_count": len(flares_24h),
            "mx_flares_24h_count": mx_flares_24h,
            "flares_7d_count": len(flares),
            "flare_class_counts_7d": flare_class_counts_7d,
            "strongest_flare_7d": strongest_flare_7d,
            "cme_alerts_24h_count": cme_recent_24h,
            "alerts_summary": {
                k: v for k, v in alerts_info.items() if k != "alert_hours"
            },
            "usgs_geophysical_earthquakes": usgs_info,
        },
        "harmonic_correlations": {
            "assets": list(HARMONIC_ASSETS),
            "hours_analyzed": len(all_hours),
            "quiet_hours_n": len(quiet_hours),
            "disturbed_solar_cme_hours_n": len(disturbed_hours),
            "overall_7d_hourly": overall_harmonic_corrs,
            "quiet_solar_regime_hourly": quiet_harmonic_corrs,
            "disturbed_solar_cme_regime_hourly": disturbed_harmonic_corrs,
        },
        "horizons": {
            "minutes_post_flare": minute_flare_response,
            "hours_regime_calibration": per_asset_hourly_calibration,
            "days_7d_timeline": day_timeline,
        },
        "parallel_backtest_validation": {
            "method": "expanding_window_walk_forward_solar_regime_prior",
            "total_asset_hours_graded": len(brier_terms),
            "overall_hit_rate": overall_bt_hit,
            "overall_brier_score": overall_bt_brier,
            "status": "real_derived" if len(brier_terms) >= 40 else "warming_up",
        },
        "research_solar_and_ionospheric_telemetry": {
            "feeds_live": int(_finite(research_snap.get("feeds_live"), 0.0)),
            "feeds_total": int(_finite(research_snap.get("feeds_total"), 7.0)),
            "gfz_kp": r_kp.get("gfz_kp"),
            "kp_consensus": r_kp.get("consensus_kp"),
            "kp_authority_divergence": r_kp.get("kp_divergence"),
            "goes_xrsb_w_m2": r_goes.get("xrsb_flux_w_m2"),
            "goes_flare_class": r_goes.get("flare_class"),
            "rstn_station": r_rstn.get("station"),
            "rstn_c_band_4995_sfu": r_rstn.get("c_band_4995_sfu"),
            "rstn_x_band_8800_sfu": r_rstn.get("x_band_8800_sfu"),
            "rstn_radio_burst_active": rstn_burst_active,
            "gnss_station": r_gnss.get("station_id"),
            "gnss_roti_tecu_min": gnss_roti_val,
            "gnss_cycle_slip_screened": bool(r_gnss.get("gnss_cycle_slip_screened", False)),
            "glotec_mean_hub_tec_tecu": r_glotec.get("mean_hub_tec_tecu"),
            "glotec_max_hub_delay_skew_ns": glotec_skew_ns,
            "hnc_g5_verdict": hnc_g5_verdict,
            "hnc_g5_reason": hnc_g5_reason,
        },
        "live_probability_field_calibration": {
            "regime": solar_cme_regime,
            "volatility_buffer_multiplier": vol_buffer_mult,
            "hnc_g5_verdict": hnc_g5_verdict,
            "gnss_roti_tecu_min": gnss_roti_val,
            "rstn_radio_burst_active": rstn_burst_active,
            "glotec_max_hub_delay_skew_ns": glotec_skew_ns,
            "ionospheric_slippage_buffer_bps": iono_slippage_bps,
            "bucket_probability_adjustments": {
                "crypto_major": crypto_adj,
                "crypto_altcoin": crypto_adj,
                "memecoin": round(crypto_adj * 1.25, 4),
                "commodity": metals_adj,
                "global_index": round(crypto_adj * 0.6, 4),
                "fiat_currency": 0.0,
            },
            "harmonic_bellwether_summary": {
                "btc_eth_corr_7d": (overall_harmonic_corrs.get("BTC_ETH") or {}).get("corr"),
                "gold_silver_corr_7d": (overall_harmonic_corrs.get("GOLD_SILVER") or {}).get("corr"),
                "btc_gold_corr_7d": (overall_harmonic_corrs.get("BTC_GOLD") or {}).get("corr"),
                "btc_silver_corr_7d": (overall_harmonic_corrs.get("BTC_SILVER") or {}).get("corr"),
            },
        },
    }

    if persist:
        _write_json_atomic(base / "state" / "aureon_solar_cme_harmonic_calibration.json", payload)
        _write_json_atomic(base / "frontend" / "public" / "aureon_solar_cme_harmonic_calibration.json", payload)

    if json_getter is None:
        _CACHE_RESULT = payload
        _CACHE_AT = now
    return payload


__all__ = [
    "SOLAR_CME_STATE_PATH",
    "SOLAR_CME_PUBLIC_PATH",
    "HARMONIC_ASSETS",
    "run_solar_cme_harmonic_calibration",
]
