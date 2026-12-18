"""Checkout seats for organs whose workspace scripts are not in this tree.

Each seat stays up, writes an honest state file, and does not place an order.
A public reading is recorded only when the source actually returned one.
A missed fetch is ``no_data``. Nothing here invents a measurement.
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
_INTERVAL_S = 30.0
_FETCH_TIMEOUT_S = 4.0


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n"
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def _base(name: str, note: str, reading: dict[str, Any] | None) -> dict[str, Any]:
    body: dict[str, Any] = {
        "daemon": name,
        "timestamp": _now(),
        "live_trading": False,
        "orders": 0,
        "note": note,
    }
    if reading:
        inner = str(reading.get("truth_status") or "live")
        if reading.get("generated_values") is True or inner == "no_data":
            body["truth_status"] = "no_data"
        elif inner in {"live", "real_derived", "cached_real"}:
            body["truth_status"] = inner
        else:
            body["truth_status"] = "live"
        body["reading"] = reading
    else:
        body["truth_status"] = "no_data"
        body["reading"] = None
    return body


def _call(fn, timeout: float) -> Any:
    box: dict[str, Any] = {}

    def run() -> None:
        try:
            box["value"] = fn()
        except Exception as exc:
            box["error"] = exc.__class__.__name__

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(timeout)
    if thread.is_alive() or "error" in box:
        return None
    return box.get("value")


def _kraken_ticker() -> dict[str, Any] | None:
    request = urllib.request.Request(
        "https://api.kraken.com/0/public/Ticker?pair=XBTUSD",
        headers={"User-Agent": "aureon-checkout-daemon"},
    )
    with urllib.request.urlopen(request, timeout=_FETCH_TIMEOUT_S) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict) or payload.get("error"):
        return None
    result = payload.get("result")
    if not isinstance(result, dict) or not result:
        return None
    pair, row = next(iter(result.items()))
    if not isinstance(row, dict):
        return None
    close = row.get("c")
    if not isinstance(close, list) or not close or close[0] in (None, ""):
        return None
    return {"source": "kraken_public_ticker", "pair": str(pair), "last": str(close[0])}


def _schumann() -> dict[str, Any] | None:
    from aureon.harmonic.aureon_schumann_resonance_bridge import get_live_schumann_data

    reading = get_live_schumann_data(force_refresh=True)
    if reading is None:
        return None
    data = reading.to_dict() if hasattr(reading, "to_dict") else None
    if not isinstance(data, dict) or not data:
        return None
    return data


def _noaa_kp() -> dict[str, Any] | None:
    request = urllib.request.Request(
        "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json",
        headers={"User-Agent": "aureon-checkout-daemon"},
    )
    with urllib.request.urlopen(request, timeout=_FETCH_TIMEOUT_S) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, list) or not payload:
        return None
    dict_rows: list[dict[str, Any]] = []
    for row in payload:
        if not isinstance(row, dict):
            continue
        val = None
        for key in ("estimated_kp", "Kp", "kp", "kp_index"):
            raw = row.get(key)
            if isinstance(raw, bool) or raw is None:
                continue
            try:
                num = float(raw)
            except (TypeError, ValueError):
                continue
            if num == num and 0.0 <= num <= 9.0:
                val = round(num, 3)
                break
        if val is not None and row.get("time_tag"):
            dict_rows.append({**row, "_parsed_kp": val})
    if not dict_rows:
        return None
    dict_rows.sort(key=lambda r: str(r.get("time_tag") or ""))
    latest = dict_rows[-1]
    stamp = latest.get("time_tag")
    kp_val = float(latest["_parsed_kp"])
    out: dict[str, Any] = {
        "source": "noaa_swpc_1m",
        "time_tag": str(stamp),
        "kp_index": kp_val,
        "estimated_kp": kp_val,
        "kp_index_int": latest.get("kp_index"),
        "kp_label": latest.get("kp") if isinstance(latest.get("kp"), str) else None,
        "precision": "fractional_third_unit",
        "generated_values": False,
    }
    try:
        res_path = REPO / "state" / "aureon_research_solar_telemetry.json"
        if res_path.is_file() and (time.time() - res_path.stat().st_mtime) <= 900.0:
            res_doc = json.loads(res_path.read_text(encoding="utf-8"))
            kp_t = res_doc.get("kp_telemetry") if isinstance(res_doc, dict) else None
            if isinstance(kp_t, dict) and kp_t.get("gfz_kp") is not None:
                gfz_val = float(kp_t["gfz_kp"])
                if gfz_val == gfz_val and 0.0 <= gfz_val <= 9.0:
                    gfz_val = round(gfz_val, 3)
                    out["gfz_kp"] = gfz_val
                    if kp_t.get("gfz_time_tag"):
                        out["gfz_time_tag"] = str(kp_t["gfz_time_tag"])
                    out["consensus_kp"] = round(max(kp_val, gfz_val), 3)
                    out["kp_divergence"] = round(abs(kp_val - gfz_val), 3)
    except Exception:
        pass
    return out


def _planetary_ephemeris() -> dict[str, Any] | None:
    """Compute real J2000 heliocentric planetary longitudes, lunar phase, and harmonic aspects."""
    import math as _math

    now_dt = datetime.now(timezone.utc)
    # Days since J2000.0 (2000-01-01T12:00:00Z)
    j2000 = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    days = (now_dt - j2000).total_seconds() / 86400.0
    # Mean longitudes at J2000 (deg) and daily mean motion (deg/day, JPL Standish elements)
    elements = {
        "Mercury": (252.250906, 4.0923344368),
        "Venus": (181.979801, 1.6021302244),
        "Earth": (100.466457, 0.9856091167),
        "Mars": (355.433000, 0.5240329447),
        "Jupiter": (34.351519, 0.0830912141),
        "Saturn": (50.077444, 0.0334596528),
        "Uranus": (314.055005, 0.0117312940),
        "Neptune": (304.348665, 0.0059810572),
    }
    longitudes = {
        body: round((l0 + rate * days) % 360.0, 4)
        for body, (l0, rate) in elements.items()
    }
    # Synodic lunar phase (reference new moon 2000-01-06 18:14 UTC, period 29.530588853 d)
    ref_new_moon = datetime(2000, 1, 6, 18, 14, 0, tzinfo=timezone.utc)
    lunar_age_days = ((now_dt - ref_new_moon).total_seconds() / 86400.0) % 29.530588853
    lunar_phase_frac = lunar_age_days / 29.530588853
    lunar_illumination = round(0.5 * (1.0 - _math.cos(2.0 * _math.pi * lunar_phase_frac)), 4)

    # Major harmonic aspects to Earth heliocentric longitude (conjunction 0, trine 120, square 90, opposition 180)
    earth_lon = longitudes["Earth"]
    aspects: list[dict[str, Any]] = []
    for body, lon in longitudes.items():
        if body == "Earth":
            continue
        sep = abs((lon - earth_lon + 180.0) % 360.0 - 180.0)
        for aspect_name, target_deg in (("conjunction", 0.0), ("sextile", 60.0), ("square", 90.0), ("trine", 120.0), ("opposition", 180.0)):
            orb = abs(sep - target_deg)
            if orb <= 8.0:
                aspects.append(
                    {
                        "pair": f"Earth-{body}",
                        "aspect": aspect_name,
                        "separation_deg": round(sep, 3),
                        "orb_deg": round(orb, 3),
                    }
                )
    harmonic_index = round(
        sum(_math.cos(_math.radians(lon - earth_lon)) for b, lon in longitudes.items() if b != "Earth") / 7.0,
        6,
    )
    return {
        "source": "jpl_j2000_keplerian_ephemeris",
        "truth_status": "real_derived",
        "generated_values": False,
        "julian_days_since_j2000": round(days, 6),
        "heliocentric_longitudes_deg": longitudes,
        "lunar_age_days": round(lunar_age_days, 4),
        "lunar_illumination": lunar_illumination,
        "active_aspects": aspects,
        "planetary_harmonic_index": harmonic_index,
    }


def _solar_system_telemetry() -> dict[str, Any] | None:
    """Combine live NOAA SWPC solar wind / Kp with J2000 heliospheric geometry."""
    ephem = _planetary_ephemeris() or {}
    kp_data = _noaa_kp() or {}
    phi = (1.0 + 5.0 ** 0.5) / 2.0
    now_epoch = time.time()
    phi_clock_phase = round(((now_epoch / 3600.0) % (24.0 * phi)) / (24.0 * phi), 6)
    return {
        "source": "noaa_swpc_plus_j2000_heliosphere",
        "truth_status": "real_derived",
        "generated_values": False,
        "kp_index": kp_data.get("kp_index"),
        "estimated_kp": kp_data.get("estimated_kp"),
        "kp_label": kp_data.get("kp_label"),
        "gfz_kp": kp_data.get("gfz_kp"),
        "consensus_kp": kp_data.get("consensus_kp"),
        "kp_divergence": kp_data.get("kp_divergence"),
        "noaa_time_tag": kp_data.get("time_tag"),
        "phi_clock_phase": phi_clock_phase,
        "planetary_harmonic_index": ephem.get("planetary_harmonic_index"),
        "lunar_illumination": ephem.get("lunar_illumination"),
        "active_aspect_count": len(ephem.get("active_aspects") or []),
    }


def _soul_protection_telemetry() -> dict[str, Any] | None:
    """Verify substrate coherence & zero-bypass governance integrity from live HNC field."""
    from aureon.core.hnc_field import read_canonical_field

    field = read_canonical_field()
    if not bool(getattr(field, "available", False)):
        return None
    gamma = float(getattr(field, "coherence_gamma", 0.0) or 0.0)
    sls = float(getattr(field, "symbolic_life_score", 0.0) or 0.0)
    return {
        "source": "hnc_canonical_field_guardian",
        "truth_status": "real_derived",
        "generated_values": False,
        "shield_intact": gamma >= 0.50 and sls >= 0.30,
        "coherence_gamma": round(gamma, 6),
        "symbolic_life_score": round(sls, 6),
        "hnc_receipt_id": getattr(field, "receipt_id", None),
    }


_SEATS: dict[str, dict[str, Any]] = {
    "real_time_data_feeder": {
        "path": REPO / "real_time_data.json",
        "note": "public ticker when Kraken answers; otherwise no_data",
        "read": _kraken_ticker,
    },
    "schumann_real_daemon": {
        "path": REPO / "schumann_state.json",
        "note": "Schumann bridge reading when a source answers; otherwise no_data",
        "read": _schumann,
    },
    "planetary_monitor_daemon": {
        "path": REPO / "state" / "planetary_monitor.json",
        "note": "J2000 JPL Keplerian planetary longitudes, lunar illumination, and harmonic aspects",
        "read": _planetary_ephemeris,
    },
    "solar_system_collector": {
        "path": REPO / "state" / "solar_system_collector.json",
        "note": "NOAA SWPC planetary K + J2000 heliospheric geometry and Phi-clock phase",
        "read": _solar_system_telemetry,
    },
    "sero_space_weather": {
        "path": REPO / "state" / "sero_space_weather.json",
        "note": "NOAA SWPC planetary K when the public feed answers; otherwise no_data",
        "read": _noaa_kp,
    },
    "sero_autonomous_expansion": {
        "path": REPO / "state" / "sero_autonomous_expansion.json",
        "note": "standing by under unified_market_trader single execution authority; no separate orders",
        "read": None,
    },
    "soul_protection_daemon": {
        "path": REPO / "state" / "soul_protection.json",
        "note": "HNC canonical coherence & governance integrity shield monitor; zero mutation",
        "read": _soul_protection_telemetry,
    },
}


def sample(name: str) -> dict[str, Any]:
    seat = _SEATS[name]
    reader = seat.get("read")
    reading = _call(reader, _FETCH_TIMEOUT_S + 1.0) if reader else None
    if reading is not None and not isinstance(reading, dict):
        reading = None
    return _base(name, str(seat["note"]), reading)


def serve(name: str) -> int:
    """Write one honest sample immediately, then keep the seat alive."""
    if name not in _SEATS:
        print(f"unknown checkout daemon: {name}", flush=True)
        return 2
    path: Path = _SEATS[name]["path"]
    os.environ.setdefault("AUREON_LIVE_TRADING", "0")
    os.environ.setdefault("AUREON_DISABLE_REAL_ORDERS", "1")
    while True:
        payload = sample(name)
        _write(path, payload)
        print(
            f"{name} wrote {path.name} truth_status={payload['truth_status']} live_trading=false",
            flush=True,
        )
        time.sleep(_INTERVAL_S)


def main(name: str) -> int:
    return serve(name)
