"""Verified 2026 Online Telemetry Feed Normalizers, Credit Governors & Disk Caches.

Enforces all non-negotiable governance & epistemic safety boundaries:
  * Release boundary: HOLD (AUREON_LIVE_TRADING=0, AUREON_DISABLE_REAL_ORDERS=1,
    AUREON_SHARED_SUBSTRATE_ONLY=1, orders=0). Never emits order mutations.
  * Four-Layer Public Evidence Discipline: every packet carries Layer 01–04
    provenance, pinned upstream URL, observedAt UTC, retrievedAt UTC, poll
    cadence, git HEAD context, and explicit LIVE/DELAYED/STALE/PARTIAL/OFFLINE
    freshness status (last-known-good geometry retained without synthetic filler).
  * 2026 Six-Digit NORAD Catalog Rule: CelesTrak is strictly queried via
    FORMAT=json (CCSDS OMM JSON, NEVER FORMAT=tle) and cached to distinct
    per-group filenames (celestrak_<group>_omm.json) with >= 6h TTL.
  * NOAA SWPC Guardrails: >= 60s poll floor, HTTP 200 + JSON Content-Type check,
    active === true filter + descending UTC time_tag sort on RTSW wind/mag,
    strict bz_gsm (never bz_gse), fractional Kp in thirds (4.67 < G1), full 72h
    /text/3-day-forecast.txt parsing, alerts Valid To / Now Valid Until parsing,
    and 360x181 OVATION Prime GPU grid packing.
  * USGS strict properties.type == "earthquake" + feature.id dedupe + 3-tuple
    [lon, lat, depth_km] + Unix ms -> UTC.
  * OpenSky 2026 Auth & Credit Governor: HTTP Basic Auth retired (anonymous or
    optional OAuth2 client-credentials Bearer via env), 400 anon / 4,000 OAuth2
    credits/day rate floors + HTTP 429 backoff + dead-reckoning along true_track.
  * Read-only Binance Spot aggTrade (m=true -> SELL, m=false -> BUY) & Kraken
    Spot v2 trade normalizers (orders=0).
"""

from __future__ import annotations

import base64
import json
import math
import os
import re
import ssl
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

from aureon_fusion.paths import PLANETARY_MONITOR, WORKSPACE

# Canonical upstream endpoints (Layer 01 Source-linked)
SWPC_BASE = "https://services.swpc.noaa.gov"
SWPC_WIND_URL = f"{SWPC_BASE}/json/rtsw/rtsw_wind_1m.json"
SWPC_MAG_URL = f"{SWPC_BASE}/json/rtsw/rtsw_mag_1m.json"
SWPC_KP_1M_URL = f"{SWPC_BASE}/json/planetary_k_index_1m.json"
SWPC_KP_7D_URL = f"{SWPC_BASE}/products/noaa-planetary-k-index.json"
SWPC_SCALES_URL = f"{SWPC_BASE}/products/noaa-scales.json"
SWPC_FORECAST_3D_URL = f"{SWPC_BASE}/text/3-day-forecast.txt"
SWPC_XRAYS_URL = f"{SWPC_BASE}/json/goes/primary/xrays-6-hour.json"
SWPC_ALERTS_URL = f"{SWPC_BASE}/products/alerts.json"
SWPC_OVATION_URL = f"{SWPC_BASE}/json/ovation_aurora_latest.json"
SWPC_GLOTEC_INDEX_URL = f"{SWPC_BASE}/products/glotec/geojson_2d_urt/"

CELESTRAK_STATIONS_OMM_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=json"
CELESTRAK_ACTIVE_OMM_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=json"
CELESTRAK_MIN_TTL_S = 6 * 3600  # >= 6 hours minimum operational refresh

USGS_ALL_DAY_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
EONET_OPEN_URL = "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=100"
OPENSKY_STATES_URL = "https://opensky-network.org/api/states/all"
OPENSKY_TOKEN_URL = "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"

# <25 deg^2 regional bounding box around Belfast / UK-Ireland (1 credit/call)
BELFAST_REGIONAL_BBOX: dict[str, float] = {
    "lamin": 51.0,
    "lomin": -9.0,
    "lamax": 56.0,
    "lomax": -4.0,
}

EVIDENCE_L01 = "Layer 01: Source-linked"
EVIDENCE_L02 = "Layer 02: Company-recorded"
EVIDENCE_L03 = "Layer 03: Authority required"
EVIDENCE_L04 = "Layer 04: Approval bounded"

_USER_AGENT = "AureonOS-PlanetaryCommand/2.3 (HOLD; orders=0; read-only telemetry)"
_TLS_CONTEXT = ssl.create_default_context()
_GIT_HEAD_CACHE: str | None = None

_VALID_TO_RE = re.compile(
    r"(?:Valid\s+To|Now\s+Valid\s+Until)\s*:\s*([0-9]{4}\s+[A-Za-z]{3}\s+[0-9]{1,2}\s+[0-9]{4}\s+UTC)",
    re.IGNORECASE,
)
_FORECAST_3D_ROW_RE = re.compile(
    r"^\s*([0-9]{2}-[0-9]{2}UT)\s+([0-9]+(?:\.[0-9]+)?)(?:\s*\(G[0-9]\))?\s+"
    r"([0-9]+(?:\.[0-9]+)?)(?:\s*\(G[0-9]\))?\s+([0-9]+(?:\.[0-9]+)?)(?:\s*\(G[0-9]\))?",
    re.MULTILINE,
)


def _utc_iso(ts: float | None = None) -> str:
    return datetime.fromtimestamp(time.time() if ts is None else ts, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        out = float(val)
        return out if math.isfinite(out) else None
    except (TypeError, ValueError):
        return None


def _safe_int(val: Any) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _git_head() -> str:
    global _GIT_HEAD_CACHE
    if _GIT_HEAD_CACHE is not None:
        return _GIT_HEAD_CACHE
    try:
        out = subprocess.check_output(
            ["git", "-C", str(WORKSPACE), "rev-parse", "--short=12", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2.0,
        ).strip()
        _GIT_HEAD_CACHE = out or "unknown"
    except Exception:
        _GIT_HEAD_CACHE = "unknown"
    return _GIT_HEAD_CACHE


def compute_freshness(
    observed_at_ts: float | None,
    retrieved_at_ts: float | None,
    poll_cadence_s: float,
    *,
    now_ts: float | None = None,
    partial: bool = False,
) -> str:
    """Honest staleness badge: LIVE | DELAYED | STALE | PARTIAL | OFFLINE."""
    if retrieved_at_ts is None:
        return "OFFLINE"
    now = time.time() if now_ts is None else now_ts
    ref = observed_at_ts if observed_at_ts is not None else retrieved_at_ts
    age = max(0.0, now - ref)
    if age > max(poll_cadence_s * 6.0, 900.0):
        return "STALE"
    if age > max(poll_cadence_s * 2.5, 240.0):
        return "DELAYED"
    return "PARTIAL" if partial else "LIVE"


def _parse_utc_timestamp(raw: Any) -> tuple[str | None, float | None]:
    if raw is None:
        return None, None
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        val = float(raw)
        if val > 1e11:  # Unix milliseconds
            val /= 1000.0
        if not math.isfinite(val) or val <= 0:
            return None, None
        return _utc_iso(val), val
    text = str(raw).strip()
    if not text:
        return None, None
    # Common NOAA / ISO / RFC3339 variants
    cleaned = text.replace("Z", "+00:00")
    for fmt in (
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y %b %d %H%M UTC",
    ):
        try:
            dt = datetime.strptime(text, fmt).replace(tzinfo=UTC)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ"), dt.timestamp()
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        dt_utc = dt.astimezone(UTC)
        return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), dt_utc.timestamp()
    except ValueError:
        return None, None


def stamp_layer01_envelope(
    data: dict[str, Any],
    *,
    source_url: str,
    observed_at: str | None,
    observed_ts: float | None,
    retrieved_ts: float | None,
    poll_cadence_s: int,
    partial: bool = False,
) -> dict[str, Any]:
    """Attach mandatory Four-Layer Public Evidence (Layer 01) + HOLD metadata."""
    freshness = compute_freshness(observed_ts, retrieved_ts, poll_cadence_s, partial=partial)
    return {
        **data,
        "evidence_layer": EVIDENCE_L01,
        "source_url": source_url,
        "observedAt": observed_at,
        "retrievedAt": _utc_iso(retrieved_ts) if retrieved_ts is not None else None,
        "poll_cadence_s": int(poll_cadence_s),
        "freshness": freshness,
        "git_head": _git_head(),
        "orders": 0,
        "release_boundary": "HOLD",
        "generated_values": False,
    }


def _strict_fetch(
    url: str,
    *,
    expect_json: bool = True,
    headers: Mapping[str, str] | None = None,
    timeout_s: float = 15.0,
) -> tuple[int, str, bytes]:
    """TLS-verified HTTP GET enforcing HTTP 200 and JSON Content-Type when required."""
    req_headers = {"User-Agent": _USER_AGENT}
    if expect_json:
        req_headers["Accept"] = "application/json"
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout_s, context=_TLS_CONTEXT) as resp:
        status = int(getattr(resp, "status", 200))
        ctype = str(resp.headers.get("Content-Type") or "")
        body = resp.read()
    if status != 200:
        raise ValueError(f"upstream_http_{status}")
    if expect_json and "json" not in ctype.lower():
        # SWPC returns Apache text/html on 404 or directory paths — ALWAYS refuse HTML fail-closed!
        # NASA EONET v3 serves valid JSON under application/rss+xml; accept only non-HTML JSON bodies.
        stripped = body.lstrip()
        if "html" in ctype.lower() or not stripped.startswith((b"{", b"[")):
            raise ValueError(f"non_json_content_type:{ctype[:64]}")
    return status, ctype, body


# ═════════════════════════════════════════════════════════════════════════════
# A. NOAA SWPC SPACE WEATHER NORMALIZERS
# ═════════════════════════════════════════════════════════════════════════════


def normalize_swpc_solar_wind_plasma(
    rows: Sequence[Mapping[str, Any]],
    *,
    retrieved_ts: float | None = None,
) -> dict[str, Any]:
    """Filter active===true, sort descending by UTC time_tag, compute L1 ETA & dynamic pressure."""
    active_rows: list[tuple[float, str, Mapping[str, Any]]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        if row.get("active") is not True:
            continue
        iso, ts = _parse_utc_timestamp(row.get("time_tag"))
        if iso is None or ts is None:
            continue
        active_rows.append((ts, iso, row))
    active_rows.sort(key=lambda item: item[0], reverse=True)

    if not active_rows:
        return stamp_layer01_envelope(
            {
                "available": False,
                "proton_speed_km_s": None,
                "proton_density_cm3": None,
                "proton_temperature_k": None,
                "proton_vx_gse_km_s": None,
                "l1_transit_eta_min": None,
                "dynamic_pressure_npa": None,
                "active_sample_count": 0,
            },
            source_url=SWPC_WIND_URL,
            observed_at=None,
            observed_ts=None,
            retrieved_ts=retrieved_ts,
            poll_cadence_s=60,
        )

    latest_ts, latest_iso, latest = active_rows[0]
    speed = _safe_float(latest.get("proton_speed"))
    density = _safe_float(latest.get("proton_density"))
    temp = _safe_float(latest.get("proton_temperature"))
    vx_gse = _safe_float(latest.get("proton_vx_gse"))

    # L1 ~ 1.5e6 km sunward of Earth; dynamic pressure P_dyn [nPa] = 1.6726e-6 * n [cm^-3] * v^2 [(km/s)^2]
    eta_min = round((1_500_000.0 / speed) / 60.0, 1) if speed and speed > 0 else None
    p_dyn = round(1.6726e-6 * density * (speed ** 2), 3) if (speed is not None and density is not None and speed > 0 and density >= 0) else None

    return stamp_layer01_envelope(
        {
            "available": True,
            "proton_speed_km_s": round(speed, 2) if speed is not None else None,
            "proton_density_cm3": round(density, 3) if density is not None else None,
            "proton_temperature_k": round(temp, 1) if temp is not None else None,
            "proton_vx_gse_km_s": round(vx_gse, 2) if vx_gse is not None else None,
            "l1_transit_eta_min": eta_min,
            "dynamic_pressure_npa": p_dyn,
            "source_spacecraft": latest.get("source"),
            "active_sample_count": len(active_rows),
        },
        source_url=SWPC_WIND_URL,
        observed_at=latest_iso,
        observed_ts=latest_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=60,
    )


def normalize_swpc_solar_wind_imf(
    rows: Sequence[Mapping[str, Any]],
    *,
    retrieved_ts: float | None = None,
) -> dict[str, Any]:
    """Filter active===true, sort descending by UTC time_tag, strictly use bz_gsm (NOT bz_gse)."""
    active_rows: list[tuple[float, str, Mapping[str, Any]]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        if row.get("active") is not True:
            continue
        iso, ts = _parse_utc_timestamp(row.get("time_tag"))
        if iso is None or ts is None:
            continue
        active_rows.append((ts, iso, row))
    active_rows.sort(key=lambda item: item[0], reverse=True)

    if not active_rows:
        return stamp_layer01_envelope(
            {
                "available": False,
                "bt_nt": None,
                "bz_gsm_nt": None,
                "bx_gsm_nt": None,
                "by_gsm_nt": None,
                "coordinate_frame": "GSM",
                "active_sample_count": 0,
            },
            source_url=SWPC_MAG_URL,
            observed_at=None,
            observed_ts=None,
            retrieved_ts=retrieved_ts,
            poll_cadence_s=60,
        )

    latest_ts, latest_iso, latest = active_rows[0]
    bt = _safe_float(latest.get("bt"))
    bz_gsm = _safe_float(latest.get("bz_gsm"))
    bx_gsm = _safe_float(latest.get("bx_gsm"))
    by_gsm = _safe_float(latest.get("by_gsm"))

    return stamp_layer01_envelope(
        {
            "available": True,
            "bt_nt": round(bt, 3) if bt is not None else None,
            "bz_gsm_nt": round(bz_gsm, 3) if bz_gsm is not None else None,
            "bx_gsm_nt": round(bx_gsm, 3) if bx_gsm is not None else None,
            "by_gsm_nt": round(by_gsm, 3) if by_gsm is not None else None,
            "coordinate_frame": "GSM",
            "southward_coupling": bool(bz_gsm is not None and bz_gsm <= -5.0),
            "source_spacecraft": latest.get("source"),
            "active_sample_count": len(active_rows),
        },
        source_url=SWPC_MAG_URL,
        observed_at=latest_iso,
        observed_ts=latest_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=60,
    )


def kp_to_noaa_g_scale(kp: float | None) -> str:
    """Exact NOAA G-scale mapping: Kp 4.67 (5-) is < G1; integer 5=G1, 6=G2, 7=G3, 8/9-=G4, 9o=G5."""
    if kp is None or not math.isfinite(kp):
        return "UNKNOWN"
    if kp >= 9.0:
        return "G5"
    if kp >= 8.0:
        return "G4"
    if kp >= 7.0:
        return "G3"
    if kp >= 6.0:
        return "G2"
    if kp >= 5.0:
        return "G1"
    return "G0"


def parse_swpc_3day_forecast_txt(text: str) -> list[dict[str, Any]]:
    """Parse /text/3-day-forecast.txt to recover all 24 three-hour Kp slots across 72h."""
    slots: list[dict[str, Any]] = []
    if not text:
        return slots
    for match in _FORECAST_3D_ROW_RE.finditer(text):
        window, d1, d2, d3 = match.groups()
        slots.append(
            {
                "window_ut": window,
                "day1_kp": _safe_float(d1),
                "day2_kp": _safe_float(d2),
                "day3_kp": _safe_float(d3),
            }
        )
    return slots


def normalize_swpc_kp_and_scales(
    kp_1m: Sequence[Any] | None = None,
    kp_7d: Sequence[Any] | None = None,
    scales: Mapping[str, Any] | None = None,
    forecast_3d_text: str | None = None,
    *,
    retrieved_ts: float | None = None,
) -> dict[str, Any]:
    """Normalize 1-min Kp, 7-day 3-hour observed Kp (array or object format), G/S/R scales, and 72h text."""
    latest_1m_kp: float | None = None
    latest_obs_iso: str | None = None
    latest_obs_ts: float | None = None

    if isinstance(kp_1m, Sequence) and not isinstance(kp_1m, (str, bytes)):
        parsed_1m: list[tuple[float, str, float]] = []
        for row in kp_1m:
            if not isinstance(row, Mapping):
                continue
            iso, ts = _parse_utc_timestamp(row.get("time_tag"))
            val = _safe_float(row.get("estimated_kp"))
            if val is None:
                val = _safe_float(row.get("kp_index"))
            if iso is not None and ts is not None and val is not None:
                parsed_1m.append((ts, iso, val))
        parsed_1m.sort(key=lambda item: item[0], reverse=True)
        if parsed_1m:
            latest_obs_ts, latest_obs_iso, latest_1m_kp = parsed_1m[0]

    # Handle header-row + array-rows OR object-rows for /products/noaa-planetary-k-index.json
    observed_7d: list[dict[str, Any]] = []
    if isinstance(kp_7d, Sequence) and not isinstance(kp_7d, (str, bytes)) and len(kp_7d) > 0:
        first = kp_7d[0]
        if isinstance(first, list):
            header = [str(col).strip().lower() for col in first]
            for raw_row in kp_7d[1:]:
                if not isinstance(raw_row, list) or len(raw_row) < 2:
                    continue
                mapped = dict(zip(header, raw_row, strict=False))
                iso, ts = _parse_utc_timestamp(mapped.get("time_tag"))
                val = _safe_float(mapped.get("kp"))
                if iso and val is not None:
                    observed_7d.append({"time_tag": iso, "ts": ts, "kp": round(val, 2), "g_scale": kp_to_noaa_g_scale(val)})
        else:
            for row in kp_7d:
                if not isinstance(row, Mapping):
                    continue
                iso, ts = _parse_utc_timestamp(row.get("time_tag"))
                val = _safe_float(row.get("kp") if "kp" in row else row.get("Kp"))
                if iso and val is not None:
                    observed_7d.append({"time_tag": iso, "ts": ts, "kp": round(val, 2), "g_scale": kp_to_noaa_g_scale(val)})
    observed_7d.sort(key=lambda r: float(r.get("ts") or 0.0), reverse=True)
    latest_3h_kp = observed_7d[0]["kp"] if observed_7d else None
    if latest_obs_iso is None and observed_7d:
        latest_obs_iso = observed_7d[0]["time_tag"]
        latest_obs_ts = observed_7d[0]["ts"]

    # Parse current G/S/R scales ("-1", "0", "1", "2", "3")
    scales_out: dict[str, Any] = {}
    if isinstance(scales, Mapping):
        for slot_key in ("-1", "0", "1", "2", "3"):
            entry = scales.get(slot_key)
            if isinstance(entry, Mapping):
                scales_out[slot_key] = {
                    "DateStamp": entry.get("DateStamp"),
                    "TimeStamp": entry.get("TimeStamp"),
                    "R": entry.get("R"),
                    "S": entry.get("S"),
                    "G": entry.get("G"),
                }

    forecast_72h = parse_swpc_3day_forecast_txt(forecast_3d_text or "")
    canonical_kp = latest_1m_kp if latest_1m_kp is not None else latest_3h_kp

    return stamp_layer01_envelope(
        {
            "available": canonical_kp is not None or bool(scales_out),
            "kp_1m_estimated": round(latest_1m_kp, 3) if latest_1m_kp is not None else None,
            "kp_3h_observed": latest_3h_kp,
            "canonical_kp": round(canonical_kp, 3) if canonical_kp is not None else None,
            "derived_g_scale": kp_to_noaa_g_scale(canonical_kp),
            "scales": scales_out,
            "observed_7d_count": len(observed_7d),
            "forecast_72h_windows": forecast_72h,
            "forecast_72h_slots_count": len(forecast_72h) * 3,
        },
        source_url=SWPC_KP_1M_URL,
        observed_at=latest_obs_iso,
        observed_ts=latest_obs_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=60,
    )


def normalize_swpc_xrays_and_alerts(
    xrays: Sequence[Mapping[str, Any]] | None = None,
    alerts: Sequence[Mapping[str, Any]] | None = None,
    *,
    now_ts: float | None = None,
    retrieved_ts: float | None = None,
) -> dict[str, Any]:
    """Normalize GOES X-ray flux and parse SWPC alert active validity from Valid To / Now Valid Until."""
    now = time.time() if now_ts is None else now_ts
    latest_flux: float | None = None
    latest_iso: str | None = None
    latest_ts: float | None = None
    flare_class: str | None = None

    if isinstance(xrays, Sequence):
        valid_x: list[tuple[float, str, float]] = []
        for row in xrays:
            if not isinstance(row, Mapping):
                continue
            energy = str(row.get("energy") or "")
            if energy and "0.1-0.8" not in energy:
                continue
            iso, ts = _parse_utc_timestamp(row.get("time_tag"))
            flux = _safe_float(row.get("flux"))
            if iso and ts is not None and flux is not None:
                valid_x.append((ts, iso, flux))
        valid_x.sort(key=lambda item: item[0], reverse=True)
        if valid_x:
            latest_ts, latest_iso, latest_flux = valid_x[0]
            if latest_flux >= 1e-4:
                flare_class = f"X{latest_flux / 1e-4:.1f}"
            elif latest_flux >= 1e-5:
                flare_class = f"M{latest_flux / 1e-5:.1f}"
            elif latest_flux >= 1e-6:
                flare_class = f"C{latest_flux / 1e-6:.1f}"
            elif latest_flux >= 1e-7:
                flare_class = f"B{latest_flux / 1e-7:.1f}"
            else:
                flare_class = f"A{latest_flux / 1e-8:.1f}"

    parsed_alerts: list[dict[str, Any]] = []
    if isinstance(alerts, Sequence):
        for row in alerts[:40]:
            if not isinstance(row, Mapping):
                continue
            msg = str(row.get("message") or "").replace("\r\n", "\n")
            issue_iso, issue_ts = _parse_utc_timestamp(row.get("issue_datetime"))
            valid_match = _VALID_TO_RE.search(msg)
            valid_until_iso: str | None = None
            valid_until_ts: float | None = None
            is_active = False
            if valid_match:
                valid_until_iso, valid_until_ts = _parse_utc_timestamp(valid_match.group(1))
                is_active = bool(valid_until_ts is not None and valid_until_ts >= now)
            elif issue_ts is not None:
                # Warnings without Valid To remain advisory for 6h from issue
                is_active = (now - issue_ts) <= 6 * 3600
            first_line = next((ln.strip() for ln in msg.splitlines() if ln.strip()), "")
            parsed_alerts.append(
                {
                    "product_id": str(row.get("product_id") or ""),
                    "issue_datetime": issue_iso,
                    "valid_until": valid_until_iso,
                    "active": is_active,
                    "summary": first_line[:160],
                }
            )

    active_alerts = [a for a in parsed_alerts if a["active"]]
    return stamp_layer01_envelope(
        {
            "available": latest_flux is not None or bool(parsed_alerts),
            "xray_flux_w_m2": latest_flux,
            "flare_class": flare_class,
            "active_alerts_count": len(active_alerts),
            "active_alerts": active_alerts[:12],
            "total_alerts_parsed": len(parsed_alerts),
        },
        source_url=SWPC_ALERTS_URL,
        observed_at=latest_iso,
        observed_ts=latest_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=60,
    )


def normalize_swpc_ovation_aurora(
    raw: Mapping[str, Any] | None,
    *,
    retrieved_ts: float | None = None,
    include_grid_b64: bool = True,
) -> dict[str, Any]:
    """Pack 360x181 OVATION Prime aurora grid into Uint8Array(65160) base64 for direct GPU DataTexture."""
    if not isinstance(raw, Mapping):
        return stamp_layer01_envelope(
            {"available": False, "width": 360, "height": 181, "max_aurora_pct": None, "grid_b64": None},
            source_url=SWPC_OVATION_URL,
            observed_at=None,
            observed_ts=None,
            retrieved_ts=retrieved_ts,
            poll_cadence_s=60,
        )

    obs_iso, obs_ts = _parse_utc_timestamp(raw.get("Observation Time"))
    fcst_iso, _ = _parse_utc_timestamp(raw.get("Forecast Time"))
    coords = raw.get("coordinates")
    grid = bytearray(360 * 181)
    max_pct = 0
    peak_lon = 0
    peak_lat = 0
    nonzero_cells = 0

    if isinstance(coords, list):
        for pt in coords:
            if not isinstance(pt, (list, tuple)) or len(pt) < 3:
                continue
            lon = _safe_int(pt[0])
            lat = _safe_int(pt[1])
            pct = _safe_int(pt[2])
            if lon is None or lat is None or pct is None:
                continue
            if 0 <= lon < 360 and -90 <= lat <= 90:
                clamped = max(0, min(100, pct))
                row = lat + 90  # 0..180
                grid[row * 360 + lon] = clamped
                if clamped > 0:
                    nonzero_cells += 1
                if clamped > max_pct:
                    max_pct = clamped
                    peak_lon = lon if lon <= 180 else lon - 360
                    peak_lat = lat

    return stamp_layer01_envelope(
        {
            "available": isinstance(coords, list) and len(coords) > 0,
            "width": 360,
            "height": 181,
            "point_count": len(coords) if isinstance(coords, list) else 0,
            "nonzero_cells": nonzero_cells,
            "max_aurora_pct": max_pct,
            "peak_lon_deg": peak_lon,
            "peak_lat_deg": peak_lat,
            "forecast_time": fcst_iso,
            "grid_b64": base64.b64encode(bytes(grid)).decode("ascii") if include_grid_b64 else None,
        },
        source_url=SWPC_OVATION_URL,
        observed_at=obs_iso,
        observed_ts=obs_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=60,
    )


def normalize_swpc_glotec(
    raw: Mapping[str, Any] | None,
    *,
    retrieved_ts: float | None = None,
) -> dict[str, Any]:
    """Normalize NOAA GloTEC 2D GeoJSON TECU grid (1 TECU = 10^16 electrons/m^2)."""
    if not isinstance(raw, Mapping):
        return stamp_layer01_envelope(
            {"available": False, "max_tecu": None, "cells": []},
            source_url=SWPC_GLOTEC_INDEX_URL,
            observed_at=None,
            observed_ts=None,
            retrieved_ts=retrieved_ts,
            poll_cadence_s=600,
        )
    features = raw.get("features")
    cells: list[dict[str, Any]] = []
    max_tecu = 0.0
    if isinstance(features, list):
        for feat in features:
            if not isinstance(feat, Mapping):
                continue
            raw_props = feat.get("properties")
            props: Mapping[str, Any] = raw_props if isinstance(raw_props, Mapping) else {}
            raw_geom = feat.get("geometry")
            geom: Mapping[str, Any] = raw_geom if isinstance(raw_geom, Mapping) else {}
            tecu = _safe_float(props.get("tec") if "tec" in props else props.get("tecu"))
            coords = geom.get("coordinates")
            if tecu is not None and isinstance(coords, list) and len(coords) >= 2:
                lon = _safe_float(coords[0])
                lat = _safe_float(coords[1])
                if lon is not None and lat is not None:
                    if tecu > max_tecu:
                        max_tecu = tecu
                    if tecu >= 35.0:  # elevated ionospheric disturbance cells
                        cells.append({"lon": round(lon, 2), "lat": round(lat, 2), "tecu": round(tecu, 2)})
    cells.sort(key=lambda c: float(c["tecu"]), reverse=True)
    obs_iso, obs_ts = _parse_utc_timestamp(raw.get("timestamp") or raw.get("time_tag"))
    return stamp_layer01_envelope(
        {
            "available": isinstance(features, list) and len(features) > 0,
            "max_tecu": round(max_tecu, 2) if max_tecu > 0 else None,
            "elevated_cells_count": len(cells),
            "cells": cells[:120],
        },
        source_url=SWPC_GLOTEC_INDEX_URL,
        observed_at=obs_iso,
        observed_ts=obs_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=600,
    )


# ═════════════════════════════════════════════════════════════════════════════
# B. CELESTRAK CCSDS OMM JSON (CRITICAL 2026 SIX-DIGIT NORAD RULE)
# ═════════════════════════════════════════════════════════════════════════════


def normalize_celestrak_omm(
    records: Sequence[Mapping[str, Any]],
    *,
    group: str = "stations",
    source_url: str | None = None,
    retrieved_ts: float | None = None,
    max_objects: int = 2500,
) -> dict[str, Any]:
    """Normalize CCSDS OMM JSON preserving unconstrained integer 6-digit NORAD IDs (>= 100000)."""
    url = source_url or (CELESTRAK_STATIONS_OMM_URL if group == "stations" else CELESTRAK_ACTIVE_OMM_URL)
    cleaned: list[dict[str, Any]] = []
    six_digit_count = 0
    latest_epoch_iso: str | None = None
    latest_epoch_ts: float | None = None

    for rec in records:
        if not isinstance(rec, Mapping):
            continue
        norad = _safe_int(rec.get("NORAD_CAT_ID"))
        mean_motion = _safe_float(rec.get("MEAN_MOTION"))
        inclination = _safe_float(rec.get("INCLINATION"))
        ecc = _safe_float(rec.get("ECCENTRICITY"))
        raan = _safe_float(rec.get("RA_OF_ASC_NODE"))
        argp = _safe_float(rec.get("ARG_OF_PERICENTER"))
        ma = _safe_float(rec.get("MEAN_ANOMALY"))
        epoch_raw = str(rec.get("EPOCH") or "").strip()
        if norad is None or not epoch_raw or mean_motion is None or inclination is None or ecc is None or raan is None or argp is None or ma is None:
            continue
        if norad >= 100_000:
            six_digit_count += 1
        ep_iso, ep_ts = _parse_utc_timestamp(epoch_raw)
        if ep_ts is not None and (latest_epoch_ts is None or ep_ts > latest_epoch_ts):
            latest_epoch_ts = ep_ts
            latest_epoch_iso = ep_iso

        cleaned.append(
            {
                "OBJECT_NAME": str(rec.get("OBJECT_NAME") or f"NORAD-{norad}").strip(),
                "OBJECT_ID": str(rec.get("OBJECT_ID") or "").strip(),
                "EPOCH": epoch_raw,
                "MEAN_MOTION": mean_motion,
                "ECCENTRICITY": ecc,
                "INCLINATION": inclination,
                "RA_OF_ASC_NODE": raan,
                "ARG_OF_PERICENTER": argp,
                "MEAN_ANOMALY": ma,
                "EPHEMERIS_TYPE": _safe_int(rec.get("EPHEMERIS_TYPE")) or 0,
                "CLASSIFICATION_TYPE": str(rec.get("CLASSIFICATION_TYPE") or "U"),
                "NORAD_CAT_ID": norad,
                "ELEMENT_SET_NO": _safe_int(rec.get("ELEMENT_SET_NO")) or 999,
                "REV_AT_EPOCH": _safe_int(rec.get("REV_AT_EPOCH")) or 0,
                "BSTAR": _safe_float(rec.get("BSTAR")) or 0.0,
                "MEAN_MOTION_DOT": _safe_float(rec.get("MEAN_MOTION_DOT")) or 0.0,
                "MEAN_MOTION_DDOT": _safe_float(rec.get("MEAN_MOTION_DDOT")) or 0.0,
            }
        )
        if len(cleaned) >= max_objects:
            break

    return stamp_layer01_envelope(
        {
            "available": len(cleaned) > 0,
            "group": group,
            "format": "CCSDS_OMM_JSON",
            "count": len(cleaned),
            "six_digit_norad_count": six_digit_count,
            "objects": cleaned,
        },
        source_url=url,
        observed_at=latest_epoch_iso,
        observed_ts=latest_epoch_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=CELESTRAK_MIN_TTL_S,
    )


def celestrak_cache_path(group: str, cache_dir: Path | None = None) -> Path:
    """Distinct per-group disk cache filename (NEVER generic gp.php)."""
    safe = re.sub(r"[^a-z0-9_-]", "", group.lower()) or "stations"
    base = cache_dir if cache_dir is not None else PLANETARY_MONITOR
    return base / f"celestrak_{safe}_omm.json"


# ═════════════════════════════════════════════════════════════════════════════
# C. SEISMIC (USGS) & NATURAL HAZARDS (NASA EONET v3)
# ═════════════════════════════════════════════════════════════════════════════


def normalize_usgs_earthquakes(
    geojson: Mapping[str, Any] | None,
    *,
    retrieved_ts: float | None = None,
) -> dict[str, Any]:
    """Filter strictly properties.type==='earthquake', dedupe feature.id, parse 3-tuple [lon,lat,depth_km]."""
    if not isinstance(geojson, Mapping):
        return stamp_layer01_envelope(
            {"available": False, "count": 0, "excluded_non_tectonic": 0, "events": []},
            source_url=USGS_ALL_DAY_URL,
            observed_at=None,
            observed_ts=None,
            retrieved_ts=retrieved_ts,
            poll_cadence_s=60,
        )

    features = geojson.get("features")
    seen_ids: set[str] = set()
    events: list[dict[str, Any]] = []
    excluded_non_tectonic = 0
    latest_ts: float | None = None
    latest_iso: str | None = None

    if isinstance(features, list):
        for feat in features:
            if not isinstance(feat, Mapping):
                continue
            fid = str(feat.get("id") or "").strip()
            if not fid or fid in seen_ids:
                continue
            raw_props = feat.get("properties")
            props: Mapping[str, Any] = raw_props if isinstance(raw_props, Mapping) else {}
            if str(props.get("type") or "").strip().lower() != "earthquake":
                excluded_non_tectonic += 1
                continue
            raw_geom = feat.get("geometry")
            geom: Mapping[str, Any] = raw_geom if isinstance(raw_geom, Mapping) else {}
            coords = geom.get("coordinates")
            if not isinstance(coords, list) or len(coords) < 3:
                continue
            lon = _safe_float(coords[0])
            lat = _safe_float(coords[1])
            depth_km = _safe_float(coords[2])
            mag = _safe_float(props.get("mag"))
            time_iso, time_ts = _parse_utc_timestamp(props.get("time"))
            if lon is None or lat is None or depth_km is None:
                continue
            seen_ids.add(fid)
            if time_ts is not None and (latest_ts is None or time_ts > latest_ts):
                latest_ts = time_ts
                latest_iso = time_iso
            events.append(
                {
                    "id": fid,
                    "lon": round(lon, 4),
                    "lat": round(lat, 4),
                    "depth_km": round(depth_km, 2),
                    "mag": round(mag, 2) if mag is not None else 0.0,
                    "place": str(props.get("place") or ""),
                    "time_utc": time_iso,
                    "ts": time_ts,
                    "pulse_radius": round(
                        max(0.015, (max(0.0, mag if mag is not None else 1.0) ** 1.45) * 0.012), 4
                    ),
                    "depth_tier": "deep" if depth_km >= 300 else ("intermediate" if depth_km >= 70 else "shallow"),
                }
            )

    events.sort(key=lambda e: (float(e["mag"]), float(e["ts"] or 0.0)), reverse=True)
    return stamp_layer01_envelope(
        {
            "available": len(events) > 0,
            "count": len(events),
            "excluded_non_tectonic": excluded_non_tectonic,
            "max_mag": events[0]["mag"] if events else None,
            "events": events[:250],
        },
        source_url=USGS_ALL_DAY_URL,
        observed_at=latest_iso,
        observed_ts=latest_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=60,
    )


def normalize_eonet_events(
    raw: Mapping[str, Any] | None,
    *,
    retrieved_ts: float | None = None,
) -> dict[str, Any]:
    """Normalize NASA EONET v3 open planetary events (Point & Polygon geometries)."""
    if not isinstance(raw, Mapping):
        return stamp_layer01_envelope(
            {"available": False, "count": 0, "events": []},
            source_url=EONET_OPEN_URL,
            observed_at=None,
            observed_ts=None,
            retrieved_ts=retrieved_ts,
            poll_cadence_s=300,
        )

    raw_events = raw.get("events")
    out: list[dict[str, Any]] = []
    latest_ts: float | None = None
    latest_iso: str | None = None

    if isinstance(raw_events, list):
        for ev in raw_events:
            if not isinstance(ev, Mapping):
                continue
            geoms = ev.get("geometry")
            if not isinstance(geoms, list) or not geoms:
                continue
            latest_geom = geoms[-1] if isinstance(geoms[-1], Mapping) else None
            if latest_geom is None:
                continue
            gtype = str(latest_geom.get("type") or "Point")
            coords = latest_geom.get("coordinates")
            lon: float | None = None
            lat: float | None = None
            if gtype == "Point" and isinstance(coords, list) and len(coords) >= 2:
                lon = _safe_float(coords[0])
                lat = _safe_float(coords[1])
            elif gtype == "Polygon" and isinstance(coords, list) and coords and isinstance(coords[0], list):
                ring = coords[0]
                pts = [(_safe_float(p[0]), _safe_float(p[1])) for p in ring if isinstance(p, list) and len(p) >= 2]
                valid_pts = [(x, y) for x, y in pts if x is not None and y is not None]
                if valid_pts:
                    lon = sum(x for x, _ in valid_pts) / len(valid_pts)
                    lat = sum(y for _, y in valid_pts) / len(valid_pts)
            if lon is None or lat is None:
                continue
            date_iso, date_ts = _parse_utc_timestamp(latest_geom.get("date"))
            if date_ts is not None and (latest_ts is None or date_ts > latest_ts):
                latest_ts = date_ts
                latest_iso = date_iso
            cats = [
                str(c.get("id") or c.get("title") or "")
                for c in (ev.get("categories") or [])
                if isinstance(c, Mapping)
            ]
            sources = [
                str(s.get("url") or s.get("id") or "")
                for s in (ev.get("sources") or [])
                if isinstance(s, Mapping)
            ]
            out.append(
                {
                    "id": str(ev.get("id") or ""),
                    "title": str(ev.get("title") or ""),
                    "categories": cats,
                    "sources": sources,
                    "geometry_type": gtype,
                    "lon": round(lon, 4),
                    "lat": round(lat, 4),
                    "date_utc": date_iso,
                }
            )

    return stamp_layer01_envelope(
        {
            "available": len(out) > 0,
            "count": len(out),
            "events": out[:100],
        },
        source_url=EONET_OPEN_URL,
        observed_at=latest_iso,
        observed_ts=latest_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=300,
    )


# ═════════════════════════════════════════════════════════════════════════════
# D. AVIATION STATE VECTORS (OPENSKY 2026 AUTH & CREDIT GOVERNOR)
# ═════════════════════════════════════════════════════════════════════════════


@dataclass
class OpenSkyCreditGovernor:
    """Rate & credit governor aligned to OpenSky 2026 anonymous (400/d) & OAuth2 (4,000/d) budgets."""

    oauth2_enabled: bool = False
    daily_credits_used: int = 0
    day_utc: str = ""
    last_call_ts: float = 0.0
    backoff_until_ts: float = 0.0
    consecutive_429: int = 0

    @property
    def daily_budget(self) -> int:
        return 4000 if self.oauth2_enabled else 400

    def min_interval_s(self, *, regional_bbox: bool) -> float:
        if self.oauth2_enabled:
            return 25.0 if regional_bbox else 90.0
        return 240.0 if regional_bbox else 900.0

    def credit_cost(self, *, regional_bbox: bool) -> int:
        return 1 if regional_bbox else 4

    def can_poll(self, now_ts: float, *, regional_bbox: bool = True) -> tuple[bool, str]:
        today = time.strftime("%Y-%m-%d", time.gmtime(now_ts))
        if self.day_utc != today:
            self.day_utc = today
            self.daily_credits_used = 0
        if now_ts < self.backoff_until_ts:
            return False, "http_429_backoff"
        cost = self.credit_cost(regional_bbox=regional_bbox)
        if self.daily_credits_used + cost > self.daily_budget:
            return False, "daily_credit_budget_exhausted"
        if self.last_call_ts > 0 and (now_ts - self.last_call_ts) < self.min_interval_s(regional_bbox=regional_bbox):
            return False, "interval_governor_wait"
        return True, "ok"

    def record_call(self, now_ts: float, *, regional_bbox: bool = True, http_status: int = 200) -> None:
        today = time.strftime("%Y-%m-%d", time.gmtime(now_ts))
        if self.day_utc != today:
            self.day_utc = today
            self.daily_credits_used = 0
        self.last_call_ts = now_ts
        self.daily_credits_used += self.credit_cost(regional_bbox=regional_bbox)
        if http_status == 429:
            self.consecutive_429 += 1
            delay = min(3600.0, 120.0 * (2 ** min(5, self.consecutive_429 - 1)))
            self.backoff_until_ts = now_ts + delay
        elif http_status == 200:
            self.consecutive_429 = 0
            self.backoff_until_ts = 0.0


def normalize_opensky_states(
    raw: Mapping[str, Any] | None,
    *,
    regional_bbox: bool = True,
    retrieved_ts: float | None = None,
) -> dict[str, Any]:
    """Parse 2D OpenSky states[][] array indices per spec (0,1,2,5,6,7,8,9,10,11)."""
    if not isinstance(raw, Mapping):
        return stamp_layer01_envelope(
            {"available": False, "count": 0, "regional_bbox": regional_bbox, "aircraft": []},
            source_url=OPENSKY_STATES_URL,
            observed_at=None,
            observed_ts=None,
            retrieved_ts=retrieved_ts,
            poll_cadence_s=240 if regional_bbox else 900,
        )

    obs_iso, obs_ts = _parse_utc_timestamp(raw.get("time"))
    states = raw.get("states")
    aircraft: list[dict[str, Any]] = []
    if isinstance(states, list):
        for row in states:
            if not isinstance(row, list) or len(row) < 12:
                continue
            lon = _safe_float(row[5])
            lat = _safe_float(row[6])
            if lon is None or lat is None:
                continue
            aircraft.append(
                {
                    "icao24": str(row[0] or "").strip(),
                    "callsign": str(row[1] or "").strip(),
                    "origin_country": str(row[2] or "").strip(),
                    "lon": round(lon, 4),
                    "lat": round(lat, 4),
                    "baro_altitude_m": _safe_float(row[7]),
                    "on_ground": bool(row[8]),
                    "velocity_m_s": _safe_float(row[9]),
                    "true_track_deg": _safe_float(row[10]),
                    "vertical_rate_m_s": _safe_float(row[11]),
                }
            )
            if len(aircraft) >= 400:
                break

    return stamp_layer01_envelope(
        {
            "available": len(aircraft) > 0,
            "count": len(aircraft),
            "regional_bbox": regional_bbox,
            "bbox": BELFAST_REGIONAL_BBOX if regional_bbox else None,
            "aircraft": aircraft,
        },
        source_url=OPENSKY_STATES_URL,
        observed_at=obs_iso,
        observed_ts=obs_ts,
        retrieved_ts=retrieved_ts,
        poll_cadence_s=240 if regional_bbox else 900,
    )


def dead_reckon_aircraft(ac: Mapping[str, Any], dt_s: float) -> tuple[float, float]:
    """Dead-reckon (lon, lat) smoothly along true_track_deg at velocity_m_s over dt_s seconds."""
    lon = float(ac["lon"])
    lat = float(ac["lat"])
    vel = _safe_float(ac.get("velocity_m_s")) or 0.0
    track = _safe_float(ac.get("true_track_deg"))
    if ac.get("on_ground") or vel <= 0.0 or track is None or dt_s <= 0.0:
        return lon, lat
    dist_m = vel * dt_s
    earth_r = 6_371_000.0
    bearing = math.radians(track)
    lat_rad = math.radians(lat)
    d_lat = (dist_m * math.cos(bearing)) / earth_r
    cos_lat = max(0.05, math.cos(lat_rad))
    d_lon = (dist_m * math.sin(bearing)) / (earth_r * cos_lat)
    next_lat = max(-89.9, min(89.9, lat + math.degrees(d_lat)))
    next_lon = ((lon + math.degrees(d_lon) + 180.0) % 360.0) - 180.0
    return round(next_lon, 5), round(next_lat, 5)


# ═════════════════════════════════════════════════════════════════════════════
# E. READ-ONLY PUBLIC CRYPTO STREAM NORMALIZERS (orders=0)
# ═════════════════════════════════════════════════════════════════════════════


def normalize_binance_agg_trade(msg: Mapping[str, Any]) -> dict[str, Any] | None:
    """Normalize Binance Spot aggTrade: m===true -> SELL (taker hit bid), m===false -> BUY (taker lifted ask)."""
    data = msg.get("data") if isinstance(msg.get("data"), Mapping) else msg
    if not isinstance(data, Mapping) or data.get("e") != "aggTrade":
        return None
    price = _safe_float(data.get("p"))
    qty = _safe_float(data.get("q"))
    trade_iso, trade_ts = _parse_utc_timestamp(data.get("T"))
    if price is None or qty is None or trade_iso is None:
        return None
    is_buyer_maker = bool(data.get("m"))
    return {
        "venue": "binance",
        "symbol": str(data.get("s") or "").lower(),
        "side": "SELL" if is_buyer_maker else "BUY",
        "price": price,
        "qty": qty,
        "notional_usd": round(price * qty, 2),
        "trade_id": str(data.get("a") or ""),
        "observedAt": trade_iso,
        "ts": trade_ts,
        "orders": 0,
        "evidence_layer": EVIDENCE_L01,
    }


def normalize_kraken_v2_trade(msg: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Normalize Kraken Spot Public WebSocket v2 trade payload (orders=0)."""
    if not isinstance(msg, Mapping) or msg.get("channel") != "trade":
        return []
    rows = msg.get("data")
    if not isinstance(rows, list):
        return []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        price = _safe_float(row.get("price"))
        qty = _safe_float(row.get("qty"))
        obs_iso, obs_ts = _parse_utc_timestamp(row.get("timestamp"))
        if price is None or qty is None or obs_iso is None:
            continue
        out.append(
            {
                "venue": "kraken",
                "symbol": str(row.get("symbol") or ""),
                "side": str(row.get("side") or "").upper(),
                "price": price,
                "qty": qty,
                "notional_usd": round(price * qty, 2),
                "ord_type": str(row.get("ord_type") or ""),
                "trade_id": str(row.get("trade_id") or ""),
                "observedAt": obs_iso,
                "ts": obs_ts,
                "orders": 0,
                "evidence_layer": EVIDENCE_L01,
            }
        )
    return out


# ═════════════════════════════════════════════════════════════════════════════
# LIVE/CACHED DISK COLLECTOR & THOUGHTBUS PUBLISHER (HOLD / orders=0)
# ═════════════════════════════════════════════════════════════════════════════


def _write_atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _read_cached_json(path: Path) -> tuple[Any | None, float | None]:
    if not path.is_file():
        return None, None
    try:
        st = path.stat()
        return json.loads(path.read_text(encoding="utf-8", errors="replace")), st.st_mtime
    except Exception:
        return None, None


def _get_opensky_oauth_token() -> str | None:
    """Optional OAuth2 client-credentials Bearer token via env (HTTP Basic Auth retired)."""
    cid = os.environ.get("OPENSKY_CLIENT_ID", "").strip()
    csec = os.environ.get("OPENSKY_CLIENT_SECRET", "").strip()
    if not cid or not csec:
        return None
    data = urllib.parse.urlencode(
        {"grant_type": "client_credentials", "client_id": cid, "client_secret": csec}
    ).encode("utf-8")
    req = urllib.request.Request(
        OPENSKY_TOKEN_URL,
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": _USER_AGENT},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12.0, context=_TLS_CONTEXT) as resp:
            parsed = json.loads(resp.read().decode("utf-8", errors="replace"))
            tok = str(parsed.get("access_token") or "").strip()
            return tok or None
    except Exception:
        return None


_OPENSKY_GOVERNOR = OpenSkyCreditGovernor()


def fetch_or_load_celestrak_omm(
    group: str = "stations",
    *,
    allow_network: bool = False,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """Read cached CCSDS OMM JSON (distinct per-group file, >= 6h TTL), refreshing only when allowed & stale."""
    path = celestrak_cache_path(group, cache_dir=cache_dir)
    url = CELESTRAK_STATIONS_OMM_URL if group == "stations" else CELESTRAK_ACTIVE_OMM_URL
    cached, mtime = _read_cached_json(path)
    now = time.time()

    if allow_network and (mtime is None or (now - mtime) >= CELESTRAK_MIN_TTL_S):
        try:
            _, _, body = _strict_fetch(url, expect_json=True, timeout_s=18.0)
            raw_list = json.loads(body.decode("utf-8", errors="replace"))
            if isinstance(raw_list, list) and raw_list:
                _write_atomic_json(path, raw_list)
                cached = raw_list
                mtime = time.time()
        except Exception:
            pass

    if isinstance(cached, list):
        return normalize_celestrak_omm(cached, group=group, source_url=url, retrieved_ts=mtime)
    return normalize_celestrak_omm([], group=group, source_url=url, retrieved_ts=None)


def build_planetary_feed_bundle(
    *,
    allow_network: bool = False,
    include_ovation_grid: bool = False,
    include_omm: bool = False,
    publish_thought_bus: bool = False,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """Build the complete Layer 01 normalized planetary feed bundle (offline-safe & orders=0)."""
    base_dir = cache_dir if cache_dir is not None else PLANETARY_MONITOR
    base_dir.mkdir(parents=True, exist_ok=True)
    now = time.time()

    def _load_or_fetch_json(filename: str, url: str, min_ttl_s: float, *, extra_headers: Mapping[str, str] | None = None) -> tuple[Any | None, float | None]:
        p = base_dir / filename
        data, mt = _read_cached_json(p)
        if allow_network and (mt is None or (now - mt) >= min_ttl_s):
            # Route through shared aureon_fusion.api_communion cache/rate-limiter first when eligible
            if not extra_headers and "eonet.gsfc.nasa.gov" not in url:
                try:
                    from aureon_fusion.api_communion import get_json as _communion_get_json

                    shared = _communion_get_json(url, ttl_s=min_ttl_s, timeout=15.0)
                    if isinstance(shared, (dict, list)):
                        _write_atomic_json(p, shared)
                        return shared, time.time()
                except Exception:
                    pass
            try:
                _, _, body = _strict_fetch(url, expect_json=True, headers=extra_headers, timeout_s=15.0)
                parsed = json.loads(body.decode("utf-8", errors="replace"))
                _write_atomic_json(p, parsed)
                return parsed, time.time()
            except Exception:
                return data, mt
        return data, mt

    def _load_or_fetch_text(filename: str, url: str, min_ttl_s: float) -> tuple[str | None, float | None]:
        p = base_dir / filename
        mt = p.stat().st_mtime if p.is_file() else None
        text = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None
        if allow_network and (mt is None or (now - mt) >= min_ttl_s):
            try:
                _, _, body = _strict_fetch(url, expect_json=False, timeout_s=15.0)
                text = body.decode("utf-8", errors="replace")
                p.write_text(text, encoding="utf-8")
                mt = time.time()
            except Exception:
                pass
        return text, mt

    # A. NOAA SWPC (>= 60s)
    wind_raw, wind_mt = _load_or_fetch_json("swpc_rtsw_wind_1m.json", SWPC_WIND_URL, 60.0)
    mag_raw, mag_mt = _load_or_fetch_json("swpc_rtsw_mag_1m.json", SWPC_MAG_URL, 60.0)
    kp1m_raw, kp1m_mt = _load_or_fetch_json("swpc_kp_1m.json", SWPC_KP_1M_URL, 60.0)
    kp7d_raw, _ = _load_or_fetch_json("swpc_kp_7d.json", SWPC_KP_7D_URL, 300.0)
    scales_raw, _ = _load_or_fetch_json("swpc_scales.json", SWPC_SCALES_URL, 60.0)
    fcst_txt, _ = _load_or_fetch_text("swpc_3day_forecast.txt", SWPC_FORECAST_3D_URL, 600.0)
    xrays_raw, xrays_mt = _load_or_fetch_json("swpc_xrays_6h.json", SWPC_XRAYS_URL, 60.0)
    alerts_raw, alerts_mt = _load_or_fetch_json("swpc_alerts.json", SWPC_ALERTS_URL, 60.0)
    ovation_raw, ovation_mt = _load_or_fetch_json("swpc_ovation_latest.json", SWPC_OVATION_URL, 120.0)

    solar_wind = normalize_swpc_solar_wind_plasma(wind_raw if isinstance(wind_raw, list) else [], retrieved_ts=wind_mt)
    imf = normalize_swpc_solar_wind_imf(mag_raw if isinstance(mag_raw, list) else [], retrieved_ts=mag_mt)
    kp_scales = normalize_swpc_kp_and_scales(
        kp1m_raw if isinstance(kp1m_raw, list) else None,
        kp7d_raw if isinstance(kp7d_raw, list) else None,
        scales_raw if isinstance(scales_raw, dict) else None,
        fcst_txt,
        retrieved_ts=kp1m_mt,
    )
    xrays_alerts = normalize_swpc_xrays_and_alerts(
        xrays_raw if isinstance(xrays_raw, list) else None,
        alerts_raw if isinstance(alerts_raw, list) else None,
        now_ts=now,
        retrieved_ts=alerts_mt or xrays_mt,
    )
    ovation = normalize_swpc_ovation_aurora(
        ovation_raw if isinstance(ovation_raw, dict) else None,
        retrieved_ts=ovation_mt,
        include_grid_b64=include_ovation_grid,
    )

    # B. CelesTrak OMM JSON (stations + active, >= 6h TTL, 6-digit NORAD preserved)
    stations_omm = fetch_or_load_celestrak_omm("stations", allow_network=allow_network, cache_dir=base_dir)
    active_omm = fetch_or_load_celestrak_omm("active", allow_network=allow_network, cache_dir=base_dir)
    if not include_omm:
        stations_omm = {**stations_omm, "objects": stations_omm["objects"][:25]}
        active_omm = {**active_omm, "objects": []}

    # C. USGS Earthquakes (>= 60s) & NASA EONET v3 (>= 300s)
    usgs_raw, usgs_mt = _load_or_fetch_json("usgs_all_day.geojson", USGS_ALL_DAY_URL, 60.0)
    eonet_raw, eonet_mt = _load_or_fetch_json("nasa_eonet_open.json", EONET_OPEN_URL, 300.0)
    seismic = normalize_usgs_earthquakes(usgs_raw if isinstance(usgs_raw, dict) else None, retrieved_ts=usgs_mt)
    eonet = normalize_eonet_events(eonet_raw if isinstance(eonet_raw, dict) else None, retrieved_ts=eonet_mt)

    # D. OpenSky Regional Belfast/UK-Ireland Aviation (credit-governed)
    opensky_path = base_dir / "opensky_belfast_bbox.json"
    opensky_raw, opensky_mt = _read_cached_json(opensky_path)
    if allow_network:
        tok = _get_opensky_oauth_token()
        _OPENSKY_GOVERNOR.oauth2_enabled = bool(tok)
        allowed, _ = _OPENSKY_GOVERNOR.can_poll(now, regional_bbox=True)
        if allowed:
            bbox_q = urllib.parse.urlencode(BELFAST_REGIONAL_BBOX)
            headers = {"Authorization": f"Bearer {tok}"} if tok else None
            try:
                status, _, body = _strict_fetch(f"{OPENSKY_STATES_URL}?{bbox_q}", expect_json=True, headers=headers, timeout_s=12.0)
                _OPENSKY_GOVERNOR.record_call(now, regional_bbox=True, http_status=status)
                opensky_raw = json.loads(body.decode("utf-8", errors="replace"))
                _write_atomic_json(opensky_path, opensky_raw)
                opensky_mt = time.time()
            except urllib.error.HTTPError as exc:
                _OPENSKY_GOVERNOR.record_call(now, regional_bbox=True, http_status=exc.code)
            except Exception:
                pass
    aviation = normalize_opensky_states(
        opensky_raw if isinstance(opensky_raw, dict) else None,
        regional_bbox=True,
        retrieved_ts=opensky_mt,
    )

    bundle = {
        "schema": "aureon.planetary.command_feeds.v1",
        "generated_at": _utc_iso(now),
        "git_head": _git_head(),
        "release_boundary": "HOLD",
        "orders": 0,
        "generated_values": False,
        "heart_charter": {"alive": True, "love": "stewardship", "power": "bounded_read_only"},
        "swpc": {
            "solar_wind_plasma": solar_wind,
            "solar_wind_imf": imf,
            "kp_and_scales": kp_scales,
            "xrays_and_alerts": xrays_alerts,
            "ovation_aurora": ovation,
        },
        "orbital": {
            "stations": stations_omm,
            "active": active_omm,
        },
        "hazards": {
            "usgs_earthquakes": seismic,
            "nasa_eonet": eonet,
        },
        "aviation": aviation,
    }

    if publish_thought_bus:
        try:
            from aureon.core.aureon_thought_bus import get_thought_bus

            bus = get_thought_bus()
            cosmic_payload = {
                "kp": kp_scales.get("canonical_kp"),
                "g_scale": kp_scales.get("derived_g_scale"),
                "bz_gsm_nt": imf.get("bz_gsm_nt"),
                "proton_speed_km_s": solar_wind.get("proton_speed_km_s"),
                "max_aurora_pct": ovation.get("max_aurora_pct"),
                "seismic_count": seismic.get("count"),
                "eonet_count": eonet.get("count"),
                "aviation_count": aviation.get("count"),
                "orders": 0,
                "release_boundary": "HOLD",
                "heart_charter": bundle["heart_charter"],
            }
            bus.publish(
                "throne.cosmic_state",
                cosmic_payload,
                source="aureon.planetary.command_feeds",
            )
            kp_val = float(kp_scales.get("canonical_kp") or 0.0)
            bz_val = float(imf.get("bz_gsm_nt") or 0.0)
            max_mag = float(seismic.get("max_mag") or 0.0)
            alerts_n = int(xrays_alerts.get("active_alerts_count") or 0)
            if kp_val >= 5.0 or bz_val <= -5.0 or max_mag >= 5.0 or alerts_n > 0:
                bus.publish(
                    "lighthouse.event",
                    {
                        "event_type": "planetary_anomaly_watch",
                        "kp": kp_val,
                        "bz_gsm_nt": bz_val,
                        "max_quake_mag": max_mag,
                        "active_swpc_alerts": alerts_n,
                        "orders": 0,
                        "release_boundary": "HOLD",
                        "heart_charter": bundle["heart_charter"],
                    },
                    source="aureon.planetary.command_feeds",
                )
            bus.publish(
                "organism.connectome.pulse",
                {
                    "organ": "planetary_command_feeds",
                    "feeds_online": sum(
                        1
                        for item in (solar_wind, imf, kp_scales, ovation, seismic, eonet, aviation)
                        if item.get("available")
                    ),
                    "orders": 0,
                    "release_boundary": "HOLD",
                },
                source="aureon.planetary.command_feeds",
            )
        except Exception:
            pass

    return bundle
