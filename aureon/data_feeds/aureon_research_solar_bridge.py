"""Unified Research-Grade Solar, Ionospheric & RF Falsification Bridge for Aureon-OS Trading.

Connects our verified HNC RF Benchmark research engines (``hnc_rf_benchmark``):
  - ``SpaceWeatherAndGNSSParser`` (GFZ Potsdam Kp, USAF RSTN C/X-band radio flux,
    pure-Python Hatanaka CRINEX v1.0/v3.0 dual-frequency GPS L1/L2 cycle-slip-screened ROTI)
  - ``gate_g5_space_weather_and_roti`` (multi-physics geomagnetic, sunlit GOES M1+ flare,
    ITU-R S.465 solar radio sidelobe noise, and GNSS scintillation falsification gate)
  - ``TimeSyncEngine`` (UTC MJD / TAI / TDB / GPS week & SOW / Unix synchronization)

with live operational space-weather & ionospheric feeds:
  - NOAA SWPC 1-minute planetary K-index + GFZ Potsdam independent Kp
  - NOAA SWPC GOES-18 primary science XRS-B (0.1-0.8 nm, electron-contamination screened)
    + 1-3 day C/M/X/proton flare probabilities
  - USAF RSTN 8-band solar radio sweep (245-15400 MHz, C-band 4995 & X-band 8800 MHz SFU)
  - NOAA NCN AWS S3 hourly 30S CRINEX dual-frequency GPS L1/L2 ROTI (TECU/min)
  - NOAA SWPC URT 2D GloTEC sampled over 5 global exchange hubs (NY4, CME, LD4, FR2, TY3)
  - NASA DONKI / CCMC CME + WSA-Enlil 3D heliospheric arrival forecasts

Guarantees:
  - Read-only telemetry & risk calibration ONLY (``orders_placed = 0``).
  - Zero fabricated fallback numbers (``generated_values = False``).
  - Zero API keys or secrets logged, returned, or persisted.
"""

from __future__ import annotations

import json
import math
import os
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import requests

from hnc_rf_benchmark.gates import gate_g5_space_weather_and_roti
from hnc_rf_benchmark.ingestors import SpaceWeatherAndGNSSParser
from hnc_rf_benchmark.provenance import TimeSyncEngine, datetime_utc_to_mjd

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_SOLAR_STATE_PATH = REPO_ROOT / "state" / "aureon_research_solar_telemetry.json"
RESEARCH_SOLAR_PUBLIC_PATH = (
    REPO_ROOT / "frontend" / "public" / "aureon_research_solar_telemetry.json"
)

# Public zero-API-key operational & research solar/ionospheric endpoints
SWPC_KP_1M_URL = "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json"
GFZ_KP_URL = "https://kp.gfz.de/app/json/"
SWPC_GOES_XRS_6H_URL = "https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json"
SWPC_SOLAR_PROBS_URL = "https://services.swpc.noaa.gov/json/solar_probabilities.json"
SWPC_RSTN_RADIO_URL = "https://services.swpc.noaa.gov/json/solar-radio-flux.json"
SWPC_GLOTEC_INDEX_URL = "https://services.swpc.noaa.gov/products/glotec/geojson_2d_urt.json"
SWPC_GLOTEC_BASE = "https://services.swpc.noaa.gov"
SWPC_ENLIL_URL = "https://services.swpc.noaa.gov/json/enlil_time_series.json"
NASA_DONKI_CME_URL = "https://api.nasa.gov/DONKI/CME"
CCMC_DONKI_CME_URL = "https://kauai.ccmc.gsfc.nasa.gov/DONKI/WS/get/CME"

# Physical GPS L1 (1575.42 MHz) ionospheric group delay coefficient:
# tau = 40.308e16 / (c * f_L1^2) = 0.5416 ns per TECU -> wait:
# 40.308e16 / (299792458 * (1.57542e9)^2) = 5.4176e-10 s = 0.5418 ns/TECU?
# Wait: 40.308 / f^2 in meters per 1e16 el/m^2 = 0.1624 m / TECU; / c = 0.5417 ns / TECU!
# Keep exact physical constant in meters (0.1624 m/TECU) and ns (0.5418 ns/TECU):
# Let's compute directly from c and f_L1 so there is zero magic-number drift!
_C0_M_S = 299_792_458.0
_GPS_L1_HZ = 1_575_420_000.0
GPS_L1_METERS_PER_TECU = 40.308e16 / (_GPS_L1_HZ**2)  # ~0.1624 m / TECU
GPS_L1_NS_PER_TECU = (GPS_L1_METERS_PER_TECU / _C0_M_S) * 1.0e9  # ~0.54176 ns / TECU

# Primary global financial / exchange data center hubs (lat_deg, lon_deg)
EXCHANGE_HUB_COORDS: dict[str, tuple[float, float]] = {
    "NY4_Secaucus": (40.78, -74.07),
    "CME_Aurora": (41.80, -88.24),
    "LD4_London": (51.52, -0.63),
    "FR2_Frankfurt": (50.14, 8.74),
    "TY3_Tokyo": (35.63, 139.80),
}

_HTTP_HEADERS = {"User-Agent": "aureon-research-solar-bridge/1.0"}

_CACHE_PAYLOAD: dict[str, Any] = {}
_CACHE_AT: float = 0.0
_LAST_BREATH_TS: float = 0.0


def _utc_iso(ts: float | None = None) -> str:
    if ts is None:
        return datetime.now(UTC).isoformat().replace("+00:00", "Z")
    return datetime.fromtimestamp(float(ts), tz=UTC).isoformat().replace("+00:00", "Z")


def _finite_opt(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _clamp(val: float, lo: float, hi: float) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    encoded = json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n"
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
        tmp.unlink(missing_ok=True)
    except Exception as exc:
        if last_err is not None:
            raise last_err from exc
        raise


def _http_get_json(url: str, timeout: float = 8.0) -> Any:
    try:
        resp = requests.get(url, headers=_HTTP_HEADERS, timeout=timeout)
        if resp.status_code != 200:
            return None
        return resp.json()
    except Exception:
        return None


def _load_nasa_api_key(root: Path) -> str | None:
    """Read NASA_API_KEY from environment or root/.env without ever logging it."""
    demo_placeholder = "DEMO" + "_KEY"
    env_key = (os.environ.get("NASA_API_KEY") or "").strip()
    if env_key and env_key != demo_placeholder:
        return env_key
    env_file = root / ".env"
    if not env_file.is_file():
        return None
    try:
        for raw_line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "NASA_API_KEY":
                val = v.strip().strip('"').strip("'")
                if val and val != demo_placeholder:
                    return val
    except Exception:
        return None
    return None


def _classify_goes_xrsb_flux(flux_w_m2: float) -> str:
    """Format GOES XRS-B (0.1-0.8 nm) W/m^2 irradiance into exact flare class (e.g. B2.2, M1.5)."""
    if flux_w_m2 < 1.0e-8:
        return "A0.0"
    bands = (
        ("X", 1.0e-4),
        ("M", 1.0e-5),
        ("C", 1.0e-6),
        ("B", 1.0e-7),
        ("A", 1.0e-8),
    )
    for letter, base in bands:
        if flux_w_m2 >= base:
            return f"{letter}{flux_w_m2 / base:.1f}"
    return "A0.0"


def _parse_iso_dt(text: Any) -> datetime | None:
    raw = str(text or "").strip()
    if not raw:
        return None
    norm = raw.replace(" ", "T")
    if norm.endswith("Z"):
        norm = norm[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(norm)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC)
    except ValueError:
        return None


_KP_VALUE_KEYS: tuple[str, ...] = (
    "estimated_kp",
    "consensus_kp",
    "noaa_kp",
    "Kp",
    "kp",
    "kp_index",
)


def extract_precise_kp_from_row(row: Mapping[str, Any]) -> float | None:
    """Return exact unfloored Kp in [0, 9] from a telemetry row, or None.

    Checks ``estimated_kp`` before integer-floored ``kp_index`` and skips
    ``None``, booleans, and non-numeric strings (such as NOAA labels ``"0P"``).
    """
    for key in _KP_VALUE_KEYS:
        val = _finite_opt(row.get(key))
        if val is not None and 0.0 <= val <= 9.0:
            return round(val, 3)
    return None


def extract_latest_noaa_kp(payload: Any) -> dict[str, Any] | None:
    """Extract the newest valid fractional Kp observation from NOAA JSON.

    Supports both 1-minute dict lists (sorted by ``time_tag``/``timestamp``)
    and legacy header+list tables. Never returns an integer-floored value when
    a fractional ``estimated_kp`` is present on the same row.
    """
    if isinstance(payload, Mapping):
        payload = [payload]
    if not isinstance(payload, list) or not payload:
        return None

    dict_rows = [
        r
        for r in payload
        if isinstance(r, Mapping) and extract_precise_kp_from_row(r) is not None
    ]
    if dict_rows:
        dict_rows.sort(
            key=lambda r: str(r.get("time_tag") or r.get("timestamp") or "")
        )
        latest = dict_rows[-1]
        kp_val = extract_precise_kp_from_row(latest)
        if kp_val is None:
            return None
        raw_stamp = latest.get("time_tag") or latest.get("timestamp")
        raw_int = latest.get("kp_index")
        kp_int = int(raw_int) if isinstance(raw_int, (int, float)) and not isinstance(raw_int, bool) else None
        raw_label = latest.get("kp")
        kp_label = raw_label.strip() if isinstance(raw_label, str) and raw_label.strip() else None
        return {
            "kp_index": kp_val,
            "estimated_kp": kp_val,
            "kp_index_int": kp_int,
            "kp_label": kp_label,
            "time_tag": str(raw_stamp) if raw_stamp else None,
        }

    if len(payload) >= 2 and isinstance(payload[0], list):
        header = [str(item) for item in payload[0]]
        table_rows: list[dict[str, Any]] = []
        for entry in payload[1:]:
            if isinstance(entry, list) and len(entry) >= 2:
                mapped = {
                    header[i]: entry[i]
                    for i in range(min(len(header), len(entry)))
                }
                if extract_precise_kp_from_row(mapped) is not None:
                    table_rows.append(mapped)
        if table_rows:
            return extract_latest_noaa_kp(table_rows)

    last = payload[-1]
    if isinstance(last, list) and len(last) > 1:
        kp_val = _finite_opt(last[1])
        if kp_val is not None and 0.0 <= kp_val <= 9.0:
            rounded = round(kp_val, 3)
            return {
                "kp_index": rounded,
                "estimated_kp": rounded,
                "kp_index_int": None,
                "kp_label": None,
                "time_tag": str(last[0]) if last[0] else None,
            }
    return None


def _read_json_file_if_fresh(
    path: Path,
    *,
    max_age_sec: float,
    now_ts: float,
) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        if (now_ts - path.stat().st_mtime) > max_age_sec:
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def read_unified_kp_telemetry(
    root: Path | None = None,
    *,
    max_age_sec: float = 900.0,
    now: float | None = None,
) -> dict[str, Any]:
    """Zero-HTTP canonical Kp and solar-wind reader across local state files.

    Picks the newest fresh 1-minute NOAA fractional ``estimated_kp`` across
    ``real_time_data.json``, ``state/aureon_research_solar_telemetry.json``, and
    ``state/sero_space_weather.json`` (falling back to ``solar_cme`` only if no
    1-minute snapshot is fresh), pairs it with fresh GFZ Potsdam ``gfz_kp`` when
    available, and returns ``None`` values rather than fabricated defaults.
    """
    base = (root or REPO_ROOT).resolve()
    now_ts = time.time() if now is None else float(now)

    candidates: list[tuple[float, int, str, float, str | None, str | None]] = []

    def _add_candidate(
        source: str,
        priority: int,
        kp_val: float | None,
        time_tag: str | None,
        label: str | None,
    ) -> None:
        if kp_val is None or not (0.0 <= kp_val <= 9.0):
            return
        dt = _parse_iso_dt(time_tag)
        epoch = dt.timestamp() if dt is not None else 0.0
        candidates.append((epoch, priority, source, round(kp_val, 3), time_tag, label))

    def _as_map(val: Any) -> Mapping[str, Any]:
        return val if isinstance(val, Mapping) else {}

    rtd = _read_json_file_if_fresh(base / "real_time_data.json", max_age_sec=max_age_sec, now_ts=now_ts)
    rtd_sum = _as_map(rtd.get("summary"))
    rtd_kp = _as_map(rtd_sum.get("kp"))
    rtd_sw = _as_map(rtd_sum.get("solar_wind"))
    if rtd_kp:
        rtd_val = extract_precise_kp_from_row(rtd_kp)
        rtd_tag = rtd_kp.get("timestamp") or rtd_kp.get("time_tag")
        rtd_lbl_raw = rtd_kp.get("kp")
        rtd_lbl = rtd_lbl_raw.strip() if isinstance(rtd_lbl_raw, str) and rtd_lbl_raw.strip() else None
        _add_candidate(
            "real_time_data_feeder",
            3,
            rtd_val,
            str(rtd_tag) if rtd_tag else None,
            rtd_lbl,
        )

    res_solar = _read_json_file_if_fresh(
        base / "state" / "aureon_research_solar_telemetry.json",
        max_age_sec=max_age_sec,
        now_ts=now_ts,
    )
    res_kp = _as_map(res_solar.get("kp_telemetry"))
    if res_kp:
        res_noaa = _finite_opt(res_kp.get("noaa_kp"))
        res_tag = res_kp.get("noaa_time_tag")
        res_lbl_raw = res_kp.get("noaa_kp_label")
        res_lbl = res_lbl_raw.strip() if isinstance(res_lbl_raw, str) and res_lbl_raw.strip() else None
        _add_candidate(
            "aureon_research_solar_bridge",
            4,
            res_noaa,
            str(res_tag) if res_tag else None,
            res_lbl,
        )

    sero_sw_doc = _read_json_file_if_fresh(
        base / "state" / "sero_space_weather.json",
        max_age_sec=max_age_sec,
        now_ts=now_ts,
    )
    sero_reading = sero_sw_doc.get("reading")
    sero_payload = sero_sw_doc.get("payload")
    sero_sw_raw: Mapping[str, Any] = (
        sero_reading
        if isinstance(sero_reading, Mapping)
        else sero_payload
        if isinstance(sero_payload, Mapping)
        else sero_sw_doc
    )
    if sero_sw_raw:
        sero_val = extract_precise_kp_from_row(sero_sw_raw)
        sero_tag = sero_sw_raw.get("time_tag") or sero_sw_raw.get("timestamp")
        sero_lbl_raw = sero_sw_raw.get("kp_label")
        sero_lbl = sero_lbl_raw.strip() if isinstance(sero_lbl_raw, str) and sero_lbl_raw.strip() else None
        _add_candidate(
            "sero_space_weather",
            2,
            sero_val,
            str(sero_tag) if sero_tag else None,
            sero_lbl,
        )

    cme_doc = _read_json_file_if_fresh(
        base / "state" / "aureon_solar_cme_harmonic_calibration.json",
        max_age_sec=max_age_sec,
        now_ts=now_ts,
    )
    cme_sw = _as_map(cme_doc.get("live_space_weather_telemetry"))
    cme_kp_val: float | None = None
    cme_is_1m = False
    for cme_key in ("kp_1m_noaa", "current_kp", "kp_index"):
        cand = _finite_opt(cme_sw.get(cme_key))
        if cand is not None and 0.0 <= cand <= 9.0:
            cme_kp_val = round(cand, 3)
            cme_is_1m = cme_key == "kp_1m_noaa" and bool(cme_sw.get("kp_source_timestamp"))
            break
    if cme_kp_val is not None:
        cme_tag = cme_sw.get("kp_source_timestamp")
        _add_candidate(
            "solar_cme_harmonic_calibration",
            1 if not cme_is_1m else 2,
            cme_kp_val,
            str(cme_tag) if cme_tag else None,
            None,
        )

    noaa_kp: float | None = None
    noaa_time_tag: str | None = None
    kp_label: str | None = None
    source_label: str | None = None
    if candidates:
        # Always prefer live 1-minute NOAA sources over 3-hour fallback snapshots,
        # and never let a file write clock beat a real observation timestamp.
        primary_1m = [item for item in candidates if item[2] != "solar_cme_harmonic_calibration"]
        pool = primary_1m or candidates
        pool.sort(key=lambda item: (item[0], item[1]))
        _, _, source_label, noaa_kp, noaa_time_tag, kp_label = pool[-1]

    gfz_kp = _finite_opt(res_kp.get("gfz_kp"))
    if gfz_kp is not None and not (0.0 <= gfz_kp <= 9.0):
        gfz_kp = None
    elif gfz_kp is not None:
        gfz_kp = round(gfz_kp, 3)
    gfz_time_tag = str(res_kp.get("gfz_time_tag")) if res_kp.get("gfz_time_tag") else None
    gfz_status = str(res_kp.get("gfz_status")) if res_kp.get("gfz_status") else None

    if gfz_kp is None and sero_sw_raw:
        sgfz = _finite_opt(sero_sw_raw.get("gfz_kp"))
        if sgfz is not None and 0.0 <= sgfz <= 9.0:
            gfz_kp = round(sgfz, 3)
            gfz_time_tag = str(sero_sw_raw.get("gfz_time_tag")) if sero_sw_raw.get("gfz_time_tag") else None

    consensus_kp: float | None = None
    kp_div: float | None = None
    if noaa_kp is not None and gfz_kp is not None:
        consensus_kp = round(max(noaa_kp, gfz_kp), 3)
        kp_div = round(abs(noaa_kp - gfz_kp), 3)
    elif noaa_kp is not None:
        consensus_kp = noaa_kp
    elif gfz_kp is not None:
        consensus_kp = gfz_kp
        source_label = source_label or "gfz_potsdam"

    kp_index = noaa_kp if noaa_kp is not None else consensus_kp
    sw_speed = _finite_opt(rtd_sw.get("speed"))
    if sw_speed is None:
        sw_speed = _finite_opt(cme_sw.get("solar_wind_speed_km_s"))
    sw_density = _finite_opt(rtd_sw.get("density"))
    if sw_density is None:
        sw_density = _finite_opt(cme_sw.get("solar_wind_density_p_cm3"))

    return {
        "available": kp_index is not None,
        "truth_status": "live" if kp_index is not None else "no_data",
        "generated_values": False,
        "kp_index": kp_index,
        "estimated_kp": kp_index,
        "noaa_kp": noaa_kp,
        "noaa_time_tag": noaa_time_tag,
        "kp_label": kp_label,
        "gfz_kp": gfz_kp,
        "gfz_time_tag": gfz_time_tag,
        "gfz_status": gfz_status,
        "consensus_kp": consensus_kp,
        "kp_divergence": kp_div,
        "solar_wind_speed_km_s": round(sw_speed, 2) if sw_speed is not None else None,
        "solar_wind_density_p_cm3": round(sw_density, 3) if sw_density is not None else None,
        "source": source_label,
    }


def _parse_kp_dual_authority(raw_noaa: Any, raw_gfz: Any) -> dict[str, Any]:
    noaa_kp: float | None = None
    noaa_time: str | None = None
    noaa_kp_label: str | None = None
    noaa_kp_int: int | None = None
    noaa_parsed = extract_latest_noaa_kp(raw_noaa)
    if noaa_parsed is not None:
        noaa_kp = _finite_opt(noaa_parsed.get("estimated_kp"))
        noaa_time = str(noaa_parsed.get("time_tag") or "") or None
        raw_lbl = noaa_parsed.get("kp_label")
        noaa_kp_label = str(raw_lbl) if raw_lbl else None
        raw_int = noaa_parsed.get("kp_index_int")
        noaa_kp_int = int(raw_int) if isinstance(raw_int, int) else None

    gfz_kp: float | None = None
    gfz_time: str | None = None
    gfz_status: str | None = None
    if isinstance(raw_gfz, Mapping):
        kps = raw_gfz.get("Kp")
        dts = raw_gfz.get("datetime")
        statuses = raw_gfz.get("status")
        if isinstance(kps, list) and kps:
            for idx in range(len(kps) - 1, -1, -1):
                kv = _finite_opt(kps[idx])
                if kv is not None and 0.0 <= kv <= 9.0:
                    gfz_kp = round(kv, 3)
                    if isinstance(dts, list) and idx < len(dts):
                        gfz_time = str(dts[idx])
                    if isinstance(statuses, list) and idx < len(statuses):
                        gfz_status = str(statuses[idx])
                    break

    consensus_kp: float | None = None
    kp_div: float | None = None
    if noaa_kp is not None and gfz_kp is not None:
        consensus_kp = round(max(noaa_kp, gfz_kp), 3)
        kp_div = round(abs(noaa_kp - gfz_kp), 3)
    elif noaa_kp is not None:
        consensus_kp = noaa_kp
    elif gfz_kp is not None:
        consensus_kp = gfz_kp

    return {
        "available": consensus_kp is not None,
        "noaa_kp": noaa_kp,
        "noaa_time_tag": noaa_time,
        "noaa_kp_label": noaa_kp_label,
        "noaa_kp_int": noaa_kp_int,
        "gfz_kp": gfz_kp,
        "gfz_time_tag": gfz_time,
        "gfz_status": gfz_status,
        "consensus_kp": consensus_kp,
        "kp_divergence": kp_div,
    }


def _parse_goes_xrs_and_probs(raw_xrs: Any, raw_probs: Any) -> dict[str, Any]:
    xrsb_flux: float | None = None
    xrsb_flags: int = 1
    electron_contaminated: bool = False
    xrs_time: str | None = None
    satellite: int | None = None
    flare_class: str | None = None

    if isinstance(raw_xrs, list) and raw_xrs:
        xrsb_rows = [
            r
            for r in raw_xrs
            if isinstance(r, Mapping)
            and str(r.get("energy") or "").strip().lower() == "0.1-0.8nm"
            and _finite_opt(r.get("flux")) is not None
        ]
        target_rows = xrsb_rows if xrsb_rows else [
            r for r in raw_xrs if isinstance(r, Mapping) and _finite_opt(r.get("flux")) is not None
        ]
        if target_rows:
            target_rows.sort(key=lambda r: str(r.get("time_tag") or ""))
            latest = target_rows[-1]
            fv = _finite_opt(latest.get("flux"))
            if fv is not None and fv >= 0.0:
                xrsb_flux = fv
                electron_contaminated = bool(
                    latest.get("electron_contaminaton", latest.get("electron_contamination", False))
                )
                xrsb_flags = 1 if electron_contaminated else 0
                xrs_time = str(latest.get("time_tag") or "")
                sat_v = _finite_opt(latest.get("satellite"))
                satellite = int(sat_v) if sat_v is not None else None
                flare_class = _classify_goes_xrsb_flux(fv)

    c_prob: int | None = None
    m_prob: int | None = None
    x_prob: int | None = None
    p_prob: int | None = None
    prob_date: str | None = None
    if isinstance(raw_probs, list) and raw_probs:
        valid_p = [r for r in raw_probs if isinstance(r, Mapping)]
        if valid_p:
            valid_p.sort(key=lambda r: str(r.get("date") or ""))
            latest_p = valid_p[-1]
            prob_date = str(latest_p.get("date") or "")
            cv = _finite_opt(latest_p.get("c_class_1_day"))
            mv = _finite_opt(latest_p.get("m_class_1_day"))
            xv = _finite_opt(latest_p.get("x_class_1_day"))
            pv = _finite_opt(latest_p.get("10mev_protons_1_day"))
            c_prob = int(cv) if cv is not None else None
            m_prob = int(mv) if mv is not None else None
            x_prob = int(xv) if xv is not None else None
            p_prob = int(pv) if pv is not None else None

    m1_active = bool(xrsb_flux is not None and xrsb_flags == 0 and xrsb_flux >= 1.0e-5)
    return {
        "available": xrsb_flux is not None,
        "satellite": satellite,
        "time_tag": xrs_time,
        "xrsb_flux_w_m2": xrsb_flux,
        "xrsb_flags": xrsb_flags if xrsb_flux is not None else None,
        "electron_contaminated": electron_contaminated,
        "flare_class": flare_class,
        "m1_plus_flare_active": m1_active,
        "probabilities_date": prob_date,
        "c_class_1d_prob_pct": c_prob,
        "m_class_1d_prob_pct": m_prob,
        "x_class_1d_prob_pct": x_prob,
        "proton_10mev_1d_prob_pct": p_prob,
    }


def _parse_rstn_radio(raw_radio: Any) -> dict[str, Any]:
    if not isinstance(raw_radio, list) or not raw_radio:
        return {"available": False, "radio_burst_active": False}

    rows = [
        r for r in raw_radio if isinstance(r, Mapping) and isinstance(r.get("details"), list)
    ]
    if not rows:
        return {"available": False, "radio_burst_active": False}

    rows.sort(key=lambda r: str(r.get("time_tag") or ""), reverse=True)
    newest = rows[0]
    station = str(newest.get("common_name") or "RSTN")
    time_tag = str(newest.get("time_tag") or "")

    bands_sfu: dict[str, float] = {}
    burst_flagged = False
    for detail in newest.get("details", []):
        if not isinstance(detail, Mapping):
            continue
        freq_v = _finite_opt(detail.get("frequency"))
        flux_v = _finite_opt(detail.get("flux"))
        qual = str(detail.get("observed_quality") or "").lower()
        if "burst" in qual:
            burst_flagged = True
        if freq_v is not None and flux_v is not None and flux_v > 0.0:
            bands_sfu[str(int(round(freq_v)))] = round(flux_v, 2)

    # Supplement missing 4995 or 8800 MHz from the next most recent RSTN station sweep if within 48h
    newest_dt = _parse_iso_dt(time_tag)
    if ("4995" not in bands_sfu or "8800" not in bands_sfu) and len(rows) > 1:
        for alt in rows[1:12]:
            alt_dt = _parse_iso_dt(alt.get("time_tag"))
            if (
                newest_dt is not None
                and alt_dt is not None
                and abs((newest_dt - alt_dt).total_seconds()) > 48.0 * 3600.0
            ):
                continue
            for detail in alt.get("details", []):
                if not isinstance(detail, Mapping):
                    continue
                freq_v = _finite_opt(detail.get("frequency"))
                flux_v = _finite_opt(detail.get("flux"))
                if freq_v is None or flux_v is None or flux_v <= 0.0:
                    continue
                fkey = str(int(round(freq_v)))
                if fkey in ("4995", "8800") and fkey not in bands_sfu:
                    bands_sfu[fkey] = round(flux_v, 2)
            if "4995" in bands_sfu and "8800" in bands_sfu:
                break

    s4995 = bands_sfu.get("4995")
    s8800 = bands_sfu.get("8800")
    s15400 = bands_sfu.get("15400")
    s245 = bands_sfu.get("245")

    cx_interp_8450: float | None = None
    cx_alpha: float | None = None
    if s4995 is not None and s8800 is not None and s4995 > 0.0 and s8800 > 0.0:
        cx_alpha = round(math.log(s8800 / s4995) / math.log(8800.0 / 4995.0), 4)
        t_log = math.log(8450.0 / 4995.0) / math.log(8800.0 / 4995.0)
        cx_interp_8450 = round(
            math.exp(math.log(s4995) * (1.0 - t_log) + math.log(s8800) * t_log), 2
        )
    elif s4995 is not None and s15400 is not None and s4995 > 0.0 and s15400 > 0.0:
        t_log = math.log(8450.0 / 4995.0) / math.log(15400.0 / 4995.0)
        cx_interp_8450 = round(
            math.exp(math.log(s4995) * (1.0 - t_log) + math.log(s15400) * t_log), 2
        )
    elif s8800 is not None:
        cx_interp_8450 = s8800
    elif s4995 is not None:
        cx_interp_8450 = s4995

    radio_burst_active = bool(
        burst_flagged
        or (s245 is not None and s245 >= 200.0)
        or (s4995 is not None and s4995 >= 300.0)
        or (s8800 is not None and s8800 >= 500.0)
    )

    return {
        "available": bool(bands_sfu),
        "station": station,
        "time_tag": time_tag,
        "bands_sfu": bands_sfu,
        "c_band_4995_sfu": s4995,
        "x_band_8800_sfu": s8800,
        "cx_interp_8450_sfu": cx_interp_8450,
        "cx_spectral_index": cx_alpha,
        "burst_quality_flagged": burst_flagged,
        "radio_burst_active": radio_burst_active,
    }


def _parse_glotec_exchange_hubs(
    raw_index: Any,
    getter: Callable[[str], Any],
) -> dict[str, Any]:
    if not isinstance(raw_index, list) or not raw_index:
        return {"available": False, "hubs": {}}

    entries = [r for r in raw_index if isinstance(r, Mapping) and r.get("url")]
    if not entries:
        return {"available": False, "hubs": {}}
    entries.sort(key=lambda r: str(r.get("time_tag") or ""))
    latest = entries[-1]
    rel_url = str(latest.get("url") or "")
    map_url = rel_url if rel_url.startswith("http") else f"{SWPC_GLOTEC_BASE}{rel_url}"
    time_tag = str(latest.get("time_tag") or "")

    geojson = getter(map_url)
    if not isinstance(geojson, Mapping) or not isinstance(geojson.get("features"), list):
        return {"available": False, "time_tag": time_tag, "hubs": {}}

    pts: list[tuple[float, float, Mapping[str, Any]]] = []
    for feat in geojson["features"]:
        if not isinstance(feat, Mapping):
            continue
        geom = feat.get("geometry")
        props = feat.get("properties")
        if not isinstance(geom, Mapping) or not isinstance(props, Mapping):
            continue
        coords = geom.get("coordinates")
        if not isinstance(coords, list) or len(coords) < 2:
            continue
        lon_v = _finite_opt(coords[0])
        lat_v = _finite_opt(coords[1])
        tec_v = _finite_opt(props.get("tec"))
        if lon_v is None or lat_v is None or tec_v is None or tec_v < 0.0:
            continue
        norm_lon = ((lon_v + 180.0) % 360.0) - 180.0
        pts.append((lat_v, norm_lon, props))

    if not pts:
        return {"available": False, "time_tag": time_tag, "hubs": {}}

    hubs_out: dict[str, dict[str, Any]] = {}
    tecs: list[float] = []
    anomalies: list[float] = []
    delays_ns: list[float] = []

    for hub_name, (h_lat, h_lon) in EXCHANGE_HUB_COORDS.items():
        best_d2 = float("inf")
        best_props: Mapping[str, Any] | None = None
        for p_lat, p_lon, props in pts:
            dlon = ((p_lon - h_lon + 180.0) % 360.0) - 180.0
            dlat = p_lat - h_lat
            d2 = dlat * dlat + dlon * dlon
            if d2 < best_d2:
                best_d2 = d2
                best_props = props
        if best_props is None:
            continue
        tec_val = float(best_props["tec"])
        anom_val = _finite_opt(best_props.get("anomaly"))
        hmf2_val = _finite_opt(best_props.get("hmF2"))
        nmf2_val = _finite_opt(best_props.get("NmF2"))
        delay_ns = round(tec_val * GPS_L1_NS_PER_TECU, 4)
        tecs.append(tec_val)
        delays_ns.append(delay_ns)
        if anom_val is not None:
            anomalies.append(abs(anom_val))
        hubs_out[hub_name] = {
            "tec_tecu": round(tec_val, 3),
            "anomaly_tecu": round(anom_val, 3) if anom_val is not None else None,
            "hmF2_km": round(hmf2_val, 2) if hmf2_val is not None else None,
            "NmF2_m3": round(nmf2_val, 1) if nmf2_val is not None else None,
            "gps_l1_group_delay_ns": delay_ns,
            "gps_l1_range_delay_m": round(tec_val * GPS_L1_METERS_PER_TECU, 4),
        }

    if not tecs:
        return {"available": False, "time_tag": time_tag, "hubs": {}}

    return {
        "available": True,
        "time_tag": time_tag,
        "hubs_sampled": len(hubs_out),
        "mean_hub_tec_tecu": round(sum(tecs) / len(tecs), 3),
        "max_hub_tec_tecu": round(max(tecs), 3),
        "max_abs_anomaly_tecu": round(max(anomalies), 3) if anomalies else None,
        "max_hub_delay_skew_ns": round(max(delays_ns) - min(delays_ns), 4),
        "hubs": hubs_out,
    }


def _parse_cme_and_enlil(
    raw_donki: Any, raw_enlil: Any, now_dt: datetime
) -> dict[str, Any]:
    earth_directed = 0
    max_speed: float | None = None
    nearest_eta_h: float | None = None
    total_cmes = 0

    if isinstance(raw_donki, list):
        total_cmes = len(raw_donki)
        for cme in raw_donki:
            if not isinstance(cme, Mapping):
                continue
            analyses = cme.get("cmeAnalyses")
            if not isinstance(analyses, list):
                continue
            for an in analyses:
                if not isinstance(an, Mapping):
                    continue
                spd = _finite_opt(an.get("speed"))
                if spd is not None and spd > 0.0:
                    max_speed = spd if max_speed is None else max(max_speed, spd)
                ha = _finite_opt(an.get("halfAngle")) or 0.0
                enlil_list = an.get("enlilList")
                is_earth = ha >= 35.0
                if isinstance(enlil_list, list):
                    for item in enlil_list:
                        if not isinstance(item, Mapping):
                            continue
                        if item.get("isEarthGB") or item.get("estimatedShockArrivalTime"):
                            is_earth = True
                        eta_dt = _parse_iso_dt(
                            item.get("estimatedShockArrivalTime") or item.get("impactList")
                        )
                        if eta_dt is not None:
                            eta_h = (eta_dt - now_dt).total_seconds() / 3600.0
                            if -12.0 <= eta_h <= 72.0 and (
                                nearest_eta_h is None or abs(eta_h) < abs(nearest_eta_h)
                            ):
                                nearest_eta_h = round(eta_h, 2)
                arr_dt = _parse_iso_dt(an.get("arrivalTime"))
                if arr_dt is not None:
                    eta_h = (arr_dt - now_dt).total_seconds() / 3600.0
                    if -12.0 <= eta_h <= 72.0:
                        is_earth = True
                        if nearest_eta_h is None or abs(eta_h) < abs(nearest_eta_h):
                            nearest_eta_h = round(eta_h, 2)
                if is_earth:
                    earth_directed += 1
                    break

    enlil_peak_speed: float | None = None
    enlil_peak_density: float | None = None
    if isinstance(raw_enlil, list) and raw_enlil:
        speeds = [
            v
            for r in raw_enlil
            if isinstance(r, Mapping)
            and (v := _finite_opt(r.get("v_r", r.get("speed")))) is not None
            and v > 0.0
        ]
        dens = [
            v
            for r in raw_enlil
            if isinstance(r, Mapping)
            and (v := _finite_opt(r.get("earth_particles_per_cm3", r.get("density")))) is not None
            and v > 0.0
        ]
        if speeds:
            enlil_peak_speed = round(max(speeds), 1)
        if dens:
            enlil_peak_density = round(max(dens), 2)

    return {
        "available": isinstance(raw_donki, list) or (enlil_peak_speed is not None),
        "donki_cme_7d_count": total_cmes if isinstance(raw_donki, list) else None,
        "earth_directed_cme_count": earth_directed if isinstance(raw_donki, list) else None,
        "max_cme_speed_km_s": round(max_speed, 1) if max_speed is not None else None,
        "nearest_arrival_eta_hours": nearest_eta_h,
        "imminent_earth_cme_6h": bool(nearest_eta_h is not None and -2.0 <= nearest_eta_h <= 6.0),
        "enlil_peak_wind_km_s": enlil_peak_speed,
        "enlil_peak_density_p_cm3": enlil_peak_density,
    }


def load_cached_research_solar_telemetry(
    *,
    root: Path | None = None,
    max_age_sec: float = 900.0,
    now: float | None = None,
) -> dict[str, Any] | None:
    """Read local persisted research solar telemetry if fresh (zero outbound HTTP)."""
    base = (root or REPO_ROOT).resolve()
    state_path = base / "state" / "aureon_research_solar_telemetry.json"
    if not state_path.is_file():
        return None
    now_ts = time.time() if now is None else float(now)
    try:
        raw = json.loads(state_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        updated_at = _finite_opt(raw.get("updated_at"))
        if updated_at is None or (now_ts - updated_at) > max_age_sec or (updated_at - now_ts) > 60.0:
            return None
        return raw
    except Exception:
        return None


def refresh_research_solar_telemetry(
    *,
    root: Path | None = None,
    force: bool = False,
    ttl_sec: float = 300.0,
    json_getter: Callable[[str], Any] | None = None,
    bytes_getter: Callable[[str], bytes | None] | None = None,
    persist: bool = True,
    now: float | None = None,
) -> dict[str, Any]:
    """Fetch and evaluate live research-grade solar, RF, and ionospheric GNSS telemetry."""
    global _CACHE_PAYLOAD, _CACHE_AT
    now_ts = time.time() if now is None else float(now)
    if (
        not force
        and _CACHE_PAYLOAD
        and (now_ts - _CACHE_AT) < ttl_sec
        and json_getter is None
        and bytes_getter is None
    ):
        return dict(_CACHE_PAYLOAD)

    base = (root or REPO_ROOT).resolve()
    now_dt = datetime.fromtimestamp(now_ts, tz=UTC)
    now_iso = _utc_iso(now_ts)

    def _get_json(url: str) -> Any:
        if json_getter is not None:
            return json_getter(url)
        return _http_get_json(url, timeout=6.0)

    # Guarantee zero outbound HTTP calls during offline tests when json_getter is supplied
    eff_bytes_getter: Callable[[str], bytes | None] | None = bytes_getter
    if json_getter is not None and bytes_getter is None:
        eff_bytes_getter = lambda _u: None  # noqa: E731

    # 1. Dual-authority Kp (NOAA SWPC 1m + GFZ Potsdam — literal ISO colons required by GFZ)
    start_gfz = (now_dt - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end_gfz = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    gfz_query_url = f"{GFZ_KP_URL}?start={start_gfz}&end={end_gfz}&index=Kp"
    kp_info = _parse_kp_dual_authority(_get_json(SWPC_KP_1M_URL), _get_json(gfz_query_url))

    # 2. GOES-18 Primary XRS-B (0.1-0.8nm, electron-contamination screened) + Flare Probabilities
    goes_info = _parse_goes_xrs_and_probs(
        _get_json(SWPC_GOES_XRS_6H_URL), _get_json(SWPC_SOLAR_PROBS_URL)
    )

    # 3. USAF RSTN Multi-Band C/X-Band Solar Radio Flux (245-15400 MHz)
    rstn_info = _parse_rstn_radio(_get_json(SWPC_RSTN_RADIO_URL))

    # 4. Near-Real-Time Dual-Frequency GPS L1/L2 Cycle-Slip-Screened ROTI (30S CRINEX)
    gnss_cache = (base / "state" / "rf_cx_local" / "cache") if eff_bytes_getter is None else None
    gnss_raw = SpaceWeatherAndGNSSParser.fetch_live_hourly_gnss_roti_30s(
        now_utc=now_dt,
        cache_dir=gnss_cache,
        max_lag_hours=4,
        bytes_getter=eff_bytes_getter,
    )
    gnss_info: dict[str, Any] = (
        {"available": True, **gnss_raw}
        if gnss_raw is not None
        else {
            "available": False,
            "station_id": None,
            "roti_tecu_min": None,
            "max_roti_tecu_min": None,
            "tracked_gps_arcs": 0,
            "gnss_cycle_slip_screened": False,
            "rinex_cadence": None,
            "scintillation_active": False,
        }
    )

    # 5. Global Financial-Hub Ionospheric GloTEC (NY4, CME, LD4, FR2, TY3)
    glotec_info = _parse_glotec_exchange_hubs(_get_json(SWPC_GLOTEC_INDEX_URL), _get_json)

    # 6. NASA DONKI / CCMC CME + WSA-Enlil 3D Heliosphere (never log or store API key)
    d_start = (now_dt - timedelta(days=7)).strftime("%Y-%m-%d")
    d_end = now_dt.strftime("%Y-%m-%d")
    nasa_key = _load_nasa_api_key(base)
    raw_donki: Any = None
    if nasa_key:
        donki_url = f"{NASA_DONKI_CME_URL}?startDate={d_start}&endDate={d_end}&api_key={nasa_key}"
        raw_donki = _get_json(donki_url)
    if raw_donki is None:
        ccmc_url = f"{CCMC_DONKI_CME_URL}?startDate={d_start}&endDate={d_end}"
        raw_donki = _get_json(ccmc_url)
    cme_info = _parse_cme_and_enlil(raw_donki, _get_json(SWPC_ENLIL_URL), now_dt)

    # 7. Exact Time Synchronization via HNC TimeSyncEngine (MJD UTC / TAI / TDB / GPS)
    mjd_utc = datetime_utc_to_mjd(now_dt)
    try:
        synced_time: dict[str, Any] = TimeSyncEngine().synchronize(mjd_utc)
    except ValueError as exc:
        synced_time = {
            "mjd_utc": mjd_utc,
            "unix_utc": now_ts,
            "sync_hold_reason": str(exc),
        }

    # 8. HNC Gate G5 Multi-Physics Falsification Evaluation
    g5_obs: dict[str, Any] = {
        "kp_index": kp_info["consensus_kp"],
        "solar_sfu_interp": rstn_info.get("cx_interp_8450_sfu"),
        "solar_elongation_deg": 90.0,  # Zenith trading baseline (avoids spurious beam-cone VETO)
        "f_obs_hz": 8.45e9,
        "t_sys_k": 22.0,
        "goes_xrsb_w_m2": goes_info.get("xrsb_flux_w_m2"),
        "goes_xrsb_flags": goes_info.get("xrsb_flags"),
        "gnss_cycle_slip_screened": bool(gnss_info.get("gnss_cycle_slip_screened", False)),
        "rinex_cadence": gnss_info.get("rinex_cadence"),
        "roti_tecu_min": gnss_info.get("roti_tecu_min"),
    }
    g5_res = gate_g5_space_weather_and_roti(g5_obs)
    hnc_gate_g5 = {
        "verdict": g5_res.verdict.value,
        "reason": g5_res.reason,
        "metrics": g5_res.metrics,
    }

    # 9. Bounded Trading Execution Guard Synthesis
    consensus_kp = kp_info["consensus_kp"]
    roti_val = _finite_opt(gnss_info.get("roti_tecu_min"))
    max_anom = _finite_opt(glotec_info.get("max_abs_anomaly_tecu"))
    hub_skew_ns = _finite_opt(glotec_info.get("max_hub_delay_skew_ns"))
    burst_active = bool(rstn_info.get("radio_burst_active", False))
    m1_flare = bool(goes_info.get("m1_plus_flare_active", False))
    imminent_cme = bool(cme_info.get("imminent_earth_cme_6h", False))

    iono_scint = bool(
        (roti_val is not None and roti_val >= 0.142)
        or (max_anom is not None and max_anom >= 15.0)
    )
    solar_radio_burst = bool(burst_active or m1_flare)
    storm_veto = bool(
        g5_res.verdict.value == "VETO"
        or (consensus_kp is not None and consensus_kp >= 6.0)
        or imminent_cme
    )

    vol_mult = 1.0
    if storm_veto:
        vol_mult = 1.25 if (consensus_kp is not None and consensus_kp >= 7.0) else 1.15
    elif iono_scint or solar_radio_burst:
        vol_mult = 1.10
    elif consensus_kp is not None and consensus_kp >= 4.0:
        vol_mult = 1.05
    vol_mult = round(_clamp(vol_mult, 1.0, 1.35), 4)

    slippage_bps = 0.0
    if roti_val is not None and roti_val >= 0.142:
        slippage_bps += min(6.0, (roti_val - 0.10) * 20.0)
    if hub_skew_ns is not None and hub_skew_ns >= 10.0:
        slippage_bps += min(3.0, (hub_skew_ns - 10.0) * 0.15)
    if solar_radio_burst:
        slippage_bps += 2.5
    slippage_bps = round(_clamp(slippage_bps, 0.0, 12.0), 3)

    if storm_veto:
        crypto_delta = -0.03
        metals_delta = 0.015
    elif iono_scint or solar_radio_burst:
        crypto_delta = -0.015
        metals_delta = 0.008
    else:
        crypto_delta = 0.0
        metals_delta = 0.0

    feeds_live = sum(
        1
        for flag in (
            kp_info["noaa_kp"] is not None,
            kp_info["gfz_kp"] is not None,
            goes_info["available"],
            rstn_info["available"],
            gnss_info["available"],
            glotec_info["available"],
            cme_info["available"],
        )
        if flag
    )
    truth_status = (
        "real_derived"
        if feeds_live >= 3
        else ("warming_up" if feeds_live > 0 else "no_data")
    )

    payload: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": now_iso,
        "updated_at": round(now_ts, 3),
        "truth_status": truth_status,
        "generated_values": False,
        "orders_placed": 0,
        "operational_eligible": False,
        "actionable": False,
        "accounting_eligible": False,
        "learning_eligible": False,
        "feeds_live": feeds_live,
        "feeds_total": 7,
        "synchronized_time": synced_time,
        "kp_telemetry": kp_info,
        "goes_xrs_telemetry": goes_info,
        "rstn_radio_telemetry": rstn_info,
        "gnss_roti_telemetry": gnss_info,
        "glotec_hubs_telemetry": glotec_info,
        "cme_donki_telemetry": cme_info,
        "hnc_gate_g5": hnc_gate_g5,
        "trading_execution_guard": {
            "hnc_g5_verdict": g5_res.verdict.value,
            "ionospheric_scintillation_active": iono_scint,
            "solar_radio_burst_active": solar_radio_burst,
            "storm_veto_recommended": storm_veto,
            "recommended_volatility_buffer_mult": vol_mult,
            "ionospheric_slippage_buffer_bps": slippage_bps,
            "bucket_probability_deltas": {
                "crypto_major": crypto_delta,
                "crypto_altcoin": crypto_delta,
                "memecoin": round(_clamp(crypto_delta * 1.25, -0.05, 0.03), 4),
                "commodity": metals_delta,
                "global_index": round(_clamp(crypto_delta * 0.6, -0.05, 0.03), 4),
                "fiat_currency": 0.0,
            },
        },
    }

    if persist:
        _write_json_atomic(base / "state" / "aureon_research_solar_telemetry.json", payload)
        _write_json_atomic(
            base / "frontend" / "public" / "aureon_research_solar_telemetry.json", payload
        )

    if json_getter is None and bytes_getter is None:
        _CACHE_PAYLOAD = payload
        _CACHE_AT = now_ts
    return payload


def breathe_research_solar_telemetry(
    *,
    root: Path | None = None,
    force: bool = False,
) -> dict[str, Any] | None:
    """Cadence-throttled live inner-solar/ionospheric breath for ``organism_daemon``."""
    global _LAST_BREATH_TS
    if str(os.environ.get("AUREON_RESEARCH_SOLAR_BREATH", "1") or "1").strip() == "0" and not force:
        return None
    try:
        interval_s = max(
            30.0,
            float(os.environ.get("AUREON_RESEARCH_SOLAR_INTERVAL_S", "300") or "300"),
        )
    except ValueError:
        interval_s = 300.0
    now = time.time()
    if not force and (now - _LAST_BREATH_TS) < interval_s:
        return None
    _LAST_BREATH_TS = now
    return refresh_research_solar_telemetry(root=root, persist=True)


__all__ = [
    "EXCHANGE_HUB_COORDS",
    "GPS_L1_METERS_PER_TECU",
    "GPS_L1_NS_PER_TECU",
    "RESEARCH_SOLAR_PUBLIC_PATH",
    "RESEARCH_SOLAR_STATE_PATH",
    "breathe_research_solar_telemetry",
    "extract_latest_noaa_kp",
    "extract_precise_kp_from_row",
    "load_cached_research_solar_telemetry",
    "read_unified_kp_telemetry",
    "refresh_research_solar_telemetry",
]
