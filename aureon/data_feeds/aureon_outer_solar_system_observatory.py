"""Full Solar System & Outer-Planet Observatory for the Aureon-OS Organism.

Provides a unified, fail-closed, real-ephemeris observation of the entire Solar
System — from the Sun and inner terrestrial worlds out through the outer gas &
ice giants (Jupiter, Saturn, Uranus, Neptune), Kuiper Belt (Pluto, New Horizons),
and interstellar boundary probes (Voyager 1 & Voyager 2) — fused with live NASA
Deep Space Network (DSN Now) S/X/Ka-band spacecraft telemetry, JPL Small-Body
Close Approaches (CAD), CNEOS Fireballs, and our HNC Gate G5 inner-heliosphere
research bridge.

Organism Integration:
  - Steps an isolated ``LambdaEngine`` (``state/outer_solar_system_lambda.json``)
    over real measured ``SubsystemReading`` values and calls
    ``hnc_field.publish_subfield("outer_solar_system_observatory", ...)`` so
    ``blend_field()`` weaves the heliospheric state into ``organism.field.consensus``.
  - Publishes structured events onto ``ThoughtBus``:
      * ``solar_system.observatory.snapshot``
      * ``solar_system.outer_planets.ephemeris``
      * ``solar_system.dsn.telemetry``
  - Mirrors compact rows to cross-process trace ``outer_solar_system`` and persists
    atomically to ``state/aureon_outer_solar_system_observatory.json`` and
    ``frontend/public/aureon_outer_solar_system_observatory.json``.

Guarantees:
  - Read-only observation & organism cognition ONLY (``orders_placed = 0``).
  - ZERO fabricated numbers (``generated_values = False``).
  - Injectable ``json_getter`` / ``text_getter`` for 100% offline deterministic tests.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import logging
import math
import os
import threading
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import requests

from aureon.data_feeds.aureon_research_solar_bridge import (
    load_cached_research_solar_telemetry,
    refresh_research_solar_telemetry,
)
from hnc_rf_benchmark.provenance import TimeSyncEngine, datetime_utc_to_mjd

logger = logging.getLogger("aureon.data_feeds.outer_solar_system_observatory")

REPO_ROOT = Path(__file__).resolve().parents[2]
OBSERVATORY_STATE_PATH = REPO_ROOT / "state" / "aureon_outer_solar_system_observatory.json"
OBSERVATORY_PUBLIC_PATH = (
    REPO_ROOT / "frontend" / "public" / "aureon_outer_solar_system_observatory.json"
)

# Public zero-API-key NASA / JPL Solar System & Deep Space endpoints
JPL_HORIZONS_URL = "https://ssd.jpl.nasa.gov/api/horizons.api"
NASA_DSN_XML_URL = "https://eyes.nasa.gov/dsn/data/dsn.xml"
JPL_CAD_URL = "https://ssd-api.jpl.nasa.gov/cad.api?date-min=now&date-max=%2B60&dist-max=0.05"
JPL_FIREBALL_URL = "https://ssd-api.jpl.nasa.gov/fireball.api?limit=8"

# IAU 2015 / JPL DE441 exact astrometric & gravitational constants
AU_KM = 149_597_870.700
C_KM_S = 299_792.458
SOLAR_RADIUS_KM = 695_700.0
LUNAR_DISTANCE_KM = 384_400.0
SECONDS_PER_DAY = 86_400.0
OBLIQUITY_J2000_RAD = math.radians(23.439291111)  # 84381.406 arcsec

# Canonical 15-body Solar System + Outer-Heliosphere roster (name, JPL NAIF ID, zone)
SOLAR_SYSTEM_BODIES: tuple[tuple[str, str, str], ...] = (
    ("Sun", "10", "star"),
    ("Mercury", "199", "inner_planet"),
    ("Venus", "299", "inner_planet"),
    ("Earth", "399", "inner_planet"),
    ("Moon", "301", "cislunar"),
    ("Mars", "499", "inner_planet"),
    ("Jupiter", "599", "outer_gas_giant"),
    ("Saturn", "699", "outer_gas_giant"),
    ("Uranus", "799", "outer_ice_giant"),
    ("Neptune", "899", "outer_ice_giant"),
    ("Pluto", "999", "kuiper_belt"),
    ("Juno", "-61", "outer_probe"),
    ("New_Horizons", "-98", "kuiper_probe"),
    ("Voyager_2", "-32", "interstellar_probe"),
    ("Voyager_1", "-31", "interstellar_probe"),
)

PLANET_NAMES: tuple[str, ...] = (
    "Mercury",
    "Venus",
    "Earth",
    "Mars",
    "Jupiter",
    "Saturn",
    "Uranus",
    "Neptune",
    "Pluto",
)
OUTER_PLANET_NAMES: tuple[str, ...] = ("Jupiter", "Saturn", "Uranus", "Neptune", "Pluto")
OUTER_SYNODIC_PAIRS: tuple[tuple[str, str], ...] = (
    ("Jupiter", "Saturn"),
    ("Saturn", "Uranus"),
    ("Uranus", "Neptune"),
    ("Saturn", "Neptune"),
    ("Jupiter", "Uranus"),
    ("Jupiter", "Neptune"),
    ("Neptune", "Pluto"),
)

# Standard gravitational parameters GM (km^3 / s^2, JPL DE441)
GM_KM3_S2: dict[str, float] = {
    "Sun": 132_712_440_041.93938,
    "Mercury": 22_031.868551,
    "Venus": 324_858.592000,
    "Earth": 398_600.435507,
    "Moon": 4_902.800118,
    "Mars": 42_828.375816,
    "Jupiter": 126_712_764.100000,
    "Saturn": 37_940_584.841800,
    "Uranus": 5_794_556.400000,
    "Neptune": 6_836_527.100580,
    "Pluto": 975.500000,
}

# Known outer-solar-system / deep-space DSN spacecraft codes
OUTER_AND_DEEP_SPACE_CRAFT: frozenset[str] = frozenset(
    {
        "VGR1",
        "VGR2",
        "NHPC",
        "JUNO",
        "EURC",
        "LUCY",
        "PSYCHE",
        "PSYC",
        "JWST",
        "STA",
        "SOHO",
        "SPP",
        "MRO",
        "MVN",
        "ODY",
        "MSL",
        "M20",
        "TGO",
        "MEX",
        "BEPI",
        "SOLO",
        "JUICE",
    }
)

_HTTP_HEADERS = {"User-Agent": "aureon-outer-solar-system-observatory/1.0"}

_CACHE_LOCK = threading.RLock()
_CACHE_PAYLOAD: dict[str, Any] = {}
_CACHE_AT: float = 0.0
_LAST_BREATH_PUBLISH_AT: float = 0.0
_REFRESH_IN_FLIGHT = False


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


def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _as_dict(val: Any) -> dict[str, Any]:
    return dict(val) if isinstance(val, Mapping) else {}


def _as_list(val: Any) -> list[Any]:
    return list(val) if isinstance(val, list) else []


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


def _http_get_json(url: str, timeout: float = 12.0) -> Any:
    for attempt in range(2):
        try:
            resp = requests.get(url, headers=_HTTP_HEADERS, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code == 503 and attempt == 0:
                time.sleep(0.35)
                continue
            return None
        except Exception:
            if attempt == 0:
                time.sleep(0.25)
                continue
            return None
    return None


def _http_get_text(url: str, timeout: float = 10.0) -> str | None:
    try:
        resp = requests.get(url, headers=_HTTP_HEADERS, timeout=timeout)
        if resp.status_code == 200:
            return resp.text
        return None
    except Exception:
        return None


def _build_horizons_vector_url(naif_id: str, start_utc: str, stop_utc: str) -> str:
    params = {
        "format": "json",
        "COMMAND": f"'{naif_id}'",
        "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": "'VECTORS'",
        "CENTER": "'500@0'",
        "REF_PLANE": "'FRAME'",
        "START_TIME": f"'{start_utc}'",
        "STOP_TIME": f"'{stop_utc}'",
        "STEP_SIZE": "'1d'",
        "OUT_UNITS": "'AU-D'",
        "CSV_FORMAT": "'YES'",
    }
    return f"{JPL_HORIZONS_URL}?{urllib.parse.urlencode(params)}"


def parse_horizons_csv_vector(payload: Any) -> dict[str, float] | None:
    """Parse one JPL Horizons JSON VECTORS CSV response into barycentric ICRF AU & AU/day."""
    if not isinstance(payload, Mapping):
        return None
    txt = str(payload.get("result") or "")
    if "$$SOE" not in txt or "$$EOE" not in txt:
        return None
    block = txt.split("$$SOE", 1)[1].split("$$EOE", 1)[0].strip()
    if not block:
        return None
    first_line = block.splitlines()[0].strip()
    parts = [p.strip() for p in first_line.split(",")]
    if len(parts) < 11:
        return None
    try:
        jd_tdb = float(parts[0])
        x, y, z = float(parts[2]), float(parts[3]), float(parts[4])
        vx, vy, vz = float(parts[5]), float(parts[6]), float(parts[7])
        lt_days = float(parts[8])
        rg_au = float(parts[9])
        rr_au_d = float(parts[10])
    except ValueError:
        return None
    if not all(math.isfinite(v) for v in (jd_tdb, x, y, z, vx, vy, vz, lt_days, rg_au, rr_au_d)):
        return None
    return {
        "jd_tdb": jd_tdb,
        "x_au": x,
        "y_au": y,
        "z_au": z,
        "vx_au_d": vx,
        "vy_au_d": vy,
        "vz_au_d": vz,
        "lt_days": lt_days,
        "rg_ssb_au": rg_au,
        "rr_ssb_au_d": rr_au_d,
    }


def propagate_vector_linear(vec: Mapping[str, float], dt_days: float) -> dict[str, float]:
    """Propagate a barycentric state vector linearly over small dt_days (minutes)."""
    x = vec["x_au"] + vec["vx_au_d"] * dt_days
    y = vec["y_au"] + vec["vy_au_d"] * dt_days
    z = vec["z_au"] + vec["vz_au_d"] * dt_days
    rg = math.sqrt(x * x + y * y + z * z)
    return {
        **dict(vec),
        "jd_tdb": vec["jd_tdb"] + dt_days,
        "x_au": x,
        "y_au": y,
        "z_au": z,
        "rg_ssb_au": rg,
    }


def _icrf_to_ecliptic(x: float, y: float, z: float) -> tuple[float, float, float]:
    cos_e = math.cos(OBLIQUITY_J2000_RAD)
    sin_e = math.sin(OBLIQUITY_J2000_RAD)
    xe = x
    ye = y * cos_e + z * sin_e
    ze = -y * sin_e + z * cos_e
    return xe, ye, ze


def _vec_norm(v: tuple[float, float, float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _vec_cross(
    a: tuple[float, float, float], b: tuple[float, float, float]
) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vec_dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _angle_deg_between(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    na = _vec_norm(a)
    nb = _vec_norm(b)
    if na <= 1e-18 or nb <= 1e-18:
        return 0.0
    cos_t = max(-1.0, min(1.0, _vec_dot(a, b) / (na * nb)))
    return math.degrees(math.acos(cos_t))


def compute_solar_system_mechanics(
    vectors: Mapping[str, Mapping[str, float]],
    *,
    solar_wind_speed_km_s: float | None = None,
    solar_wind_density_p_cm3: float | None = None,
) -> dict[str, Any]:
    """Derive exact astrometry, SSB wobble, outer-planet angular momentum, aspects, and wind lag."""
    sun = vectors.get("Sun")
    earth = vectors.get("Earth")
    bodies_out: dict[str, dict[str, Any]] = {}
    au_d_to_km_s = AU_KM / SECONDS_PER_DAY

    p_dyn_1au_npa: float | None = None
    if (
        solar_wind_speed_km_s is not None
        and solar_wind_density_p_cm3 is not None
        and solar_wind_speed_km_s > 0.0
        and solar_wind_density_p_cm3 > 0.0
    ):
        p_dyn_1au_npa = solar_wind_density_p_cm3 * (solar_wind_speed_km_s**2) * 1.6726e-6

    zone_by_name = {name: zone for name, _id, zone in SOLAR_SYSTEM_BODIES}
    naif_by_name = {name: nid for name, nid, _zone in SOLAR_SYSTEM_BODIES}

    for name, vec in vectors.items():
        r_ssb = (vec["x_au"], vec["y_au"], vec["z_au"])
        v_ssb = (vec["vx_au_d"], vec["vy_au_d"], vec["vz_au_d"])
        r_ssb_au = _vec_norm(r_ssb)
        v_ssb_km_s = _vec_norm(v_ssb) * au_d_to_km_s

        entry: dict[str, Any] = {
            "naif_id": naif_by_name.get(name, ""),
            "zone": zone_by_name.get(name, "body"),
            "r_ssb_au": round(r_ssb_au, 6),
            "v_ssb_km_s": round(v_ssb_km_s, 4),
            "ssb_light_time_hours": round((r_ssb_au * AU_KM / C_KM_S) / 3600.0, 5),
        }

        # Heliocentric coordinates & J2000 ecliptic longitude/latitude
        if sun is not None and name != "Sun":
            rh = (
                r_ssb[0] - sun["x_au"],
                r_ssb[1] - sun["y_au"],
                r_ssb[2] - sun["z_au"],
            )
            vh = (
                v_ssb[0] - sun["vx_au_d"],
                v_ssb[1] - sun["vy_au_d"],
                v_ssb[2] - sun["vz_au_d"],
            )
            r_helio = _vec_norm(rh)
            v_helio = _vec_norm(vh) * au_d_to_km_s
            xe, ye, ze = _icrf_to_ecliptic(*rh)
            lon_deg = math.degrees(math.atan2(ye, xe)) % 360.0
            lat_deg = math.degrees(math.asin(max(-1.0, min(1.0, ze / max(1e-18, r_helio)))))
            # Exact Vis-Viva & Laplace-Runge-Lenz osculating elements
            rh_km = (rh[0] * AU_KM, rh[1] * AU_KM, rh[2] * AU_KM)
            vh_km_s = (vh[0] * au_d_to_km_s, vh[1] * au_d_to_km_s, vh[2] * au_d_to_km_s)
            h_km2_s = _vec_norm(_vec_cross(rh_km, vh_km_s))
            mu_sun = GM_KM3_S2["Sun"]
            r_km = max(1.0, r_helio * AU_KM)
            eps_km2_s2 = 0.5 * (v_helio * v_helio) - (mu_sun / r_km)
            inv_a_km = (2.0 / r_km) - ((v_helio * v_helio) / mu_sun)
            osc_a_au: float | None = (
                round((1.0 / inv_a_km) / AU_KM, 6) if abs(inv_a_km) > 1e-18 else None
            )
            e_sq = max(0.0, 1.0 + (2.0 * eps_km2_s2 * (h_km2_s * h_km2_s)) / (mu_sun * mu_sun))
            osc_e = round(math.sqrt(e_sq), 6)
            osc_period_days: float | None = (
                round(
                    (2.0 * math.pi * math.sqrt(((1.0 / inv_a_km) ** 3) / mu_sun)) / SECONDS_PER_DAY,
                    4,
                )
                if inv_a_km > 1e-18
                else None
            )
            entry.update(
                {
                    "r_helio_au": round(r_helio, 6),
                    "v_helio_km_s": round(v_helio, 4),
                    "helio_ecliptic_lon_deg": round(lon_deg, 4),
                    "helio_ecliptic_lat_deg": round(lat_deg, 4),
                    "osculating_semi_major_axis_au": osc_a_au,
                    "osculating_eccentricity": osc_e,
                    "osculating_period_days": osc_period_days,
                    "specific_angular_momentum_km2_s": round(h_km2_s, 2),
                }
            )
            if (
                solar_wind_speed_km_s is not None
                and solar_wind_speed_km_s > 0.0
                and r_helio > 1.0
            ):
                transit_days = ((r_helio - 1.0) * AU_KM / solar_wind_speed_km_s) / SECONDS_PER_DAY
                entry["solar_wind_lag_from_1au_days"] = round(transit_days, 2)
            if p_dyn_1au_npa is not None and r_helio > 0.1:
                entry["scaled_solar_wind_pressure_npa"] = round(
                    p_dyn_1au_npa / (r_helio * r_helio), 6
                )

        # Geocentric astrometry from Earth
        if earth is not None and name != "Earth":
            dg = (
                r_ssb[0] - earth["x_au"],
                r_ssb[1] - earth["y_au"],
                r_ssb[2] - earth["z_au"],
            )
            dvg = (
                v_ssb[0] - earth["vx_au_d"],
                v_ssb[1] - earth["vy_au_d"],
                v_ssb[2] - earth["vz_au_d"],
            )
            delta_au = _vec_norm(dg)
            one_way_s = (delta_au * AU_KM) / C_KM_S
            deldot_km_s = (_vec_dot(dg, dvg) / max(1e-18, delta_au)) * au_d_to_km_s
            ra_deg = math.degrees(math.atan2(dg[1], dg[0])) % 360.0
            dec_deg = math.degrees(math.asin(max(-1.0, min(1.0, dg[2] / max(1e-18, delta_au)))))
            entry.update(
                {
                    "delta_earth_au": round(delta_au, 6),
                    "one_way_light_min": round(one_way_s / 60.0, 3),
                    "round_trip_light_hours": round((2.0 * one_way_s) / 3600.0, 5),
                    "radial_doppler_km_s": round(deldot_km_s, 4),
                    "ra_deg": round(ra_deg, 4),
                    "dec_deg": round(dec_deg, 4),
                }
            )
            if sun is not None and name != "Sun":
                e_to_sun = (
                    sun["x_au"] - earth["x_au"],
                    sun["y_au"] - earth["y_au"],
                    sun["z_au"] - earth["z_au"],
                )
                t_to_sun = (
                    sun["x_au"] - r_ssb[0],
                    sun["y_au"] - r_ssb[1],
                    sun["z_au"] - r_ssb[2],
                )
                t_to_earth = (-dg[0], -dg[1], -dg[2])
                entry["solar_elongation_deg"] = round(_angle_deg_between(e_to_sun, dg), 3)
                entry["phase_angle_deg"] = round(_angle_deg_between(t_to_sun, t_to_earth), 3)

        bodies_out[name] = entry

    # Solar System Barycenter (SSB) wobble & outer-planet orbital angular momentum share
    barycenter_dynamics: dict[str, Any] = {"available": sun is not None}
    if sun is not None:
        sun_r_au = _vec_norm((sun["x_au"], sun["y_au"], sun["z_au"]))
        sun_v_m_s = (
            _vec_norm((sun["vx_au_d"], sun["vy_au_d"], sun["vz_au_d"])) * au_d_to_km_s * 1000.0
        )
        sun_r_km = sun_r_au * AU_KM
        sun_r_solar = sun_r_km / SOLAR_RADIUS_KM
        barycenter_dynamics.update(
            {
                "sun_ssb_offset_au": round(sun_r_au, 6),
                "sun_ssb_offset_km": round(sun_r_km, 1),
                "sun_ssb_offset_solar_radii": round(sun_r_solar, 4),
                "sun_outside_barycenter": bool(sun_r_solar >= 1.0),
                "sun_ssb_speed_m_s": round(sun_v_m_s, 3),
            }
        )

    # Planetary orbital angular momentum L_p = GM_p * (r_ssb x v_ssb)
    l_total = [0.0, 0.0, 0.0]
    l_outer = [0.0, 0.0, 0.0]
    l_by_planet: dict[str, float] = {}
    tidal_sum_s2 = 0.0
    for pname in PLANET_NAMES:
        pvec = vectors.get(pname)
        gm = GM_KM3_S2.get(pname)
        if pvec is None or gm is None:
            continue
        r_p = (pvec["x_au"], pvec["y_au"], pvec["z_au"])
        v_p = (pvec["vx_au_d"], pvec["vy_au_d"], pvec["vz_au_d"])
        lx, ly, lz = _vec_cross(r_p, v_p)
        lp = (gm * lx, gm * ly, gm * lz)
        l_mag = _vec_norm(lp)
        l_by_planet[pname] = l_mag
        for k in range(3):
            l_total[k] += lp[k]
            if pname in OUTER_PLANET_NAMES:
                l_outer[k] += lp[k]
        if sun is not None and pname in OUTER_PLANET_NAMES:
            r_km = max(1.0, _vec_norm((r_p[0] - sun["x_au"], r_p[1] - sun["y_au"], r_p[2] - sun["z_au"])) * AU_KM)
            tidal_sum_s2 += gm / (r_km**3)

    l_total_mag = _vec_norm((l_total[0], l_total[1], l_total[2]))
    l_outer_mag = _vec_norm((l_outer[0], l_outer[1], l_outer[2]))
    if l_total_mag > 0.0:
        barycenter_dynamics["outer_planets_angular_momentum_share_pct"] = round(
            (l_outer_mag / l_total_mag) * 100.0, 3
        )
        barycenter_dynamics["angular_momentum_share_pct_by_planet"] = {
            p: round((m / l_total_mag) * 100.0, 3) for p, m in l_by_planet.items()
        }
        barycenter_dynamics["outer_giants_solar_tidal_index_1e18_s2"] = round(
            tidal_sum_s2 * 1.0e18, 4
        )

    # Outer-planet synodic harmonic matrix & Kuramoto order parameters
    def _kuramoto_r(names: tuple[str, ...]) -> float | None:
        lons = [
            bodies_out[n]["helio_ecliptic_lon_deg"]
            for n in names
            if n in bodies_out and "helio_ecliptic_lon_deg" in bodies_out[n]
        ]
        if len(lons) < 2:
            return None
        cx = sum(math.cos(math.radians(lon)) for lon in lons) / len(lons)
        sy = sum(math.sin(math.radians(lon)) for lon in lons) / len(lons)
        return round(math.sqrt(cx * cx + sy * sy), 4)

    outer_pair_seps: dict[str, float] = {}
    active_outer_aspects: list[dict[str, Any]] = []
    for a_name, b_name in OUTER_SYNODIC_PAIRS:
        ba = bodies_out.get(a_name, {})
        bb = bodies_out.get(b_name, {})
        if "helio_ecliptic_lon_deg" not in ba or "helio_ecliptic_lon_deg" not in bb:
            continue
        sep = abs(((ba["helio_ecliptic_lon_deg"] - bb["helio_ecliptic_lon_deg"] + 180.0) % 360.0) - 180.0)
        pair_key = f"{a_name}-{b_name}"
        outer_pair_seps[pair_key] = round(sep, 3)
        for aspect_name, target_deg in (
            ("conjunction", 0.0),
            ("sextile", 60.0),
            ("square", 90.0),
            ("trine", 120.0),
            ("opposition", 180.0),
        ):
            orb = abs(sep - target_deg)
            if orb <= 8.0:
                active_outer_aspects.append(
                    {
                        "pair": pair_key,
                        "aspect": aspect_name,
                        "separation_deg": round(sep, 3),
                        "orb_deg": round(orb, 3),
                    }
                )
    active_outer_aspects.sort(key=lambda item: float(item["orb_deg"]))

    synodic_harmonics = {
        "outer_giants_kuramoto_R": _kuramoto_r(OUTER_PLANET_NAMES),
        "full_planetary_kuramoto_R": _kuramoto_r(PLANET_NAMES),
        "outer_pair_separations_deg": outer_pair_seps,
        "active_outer_aspects": active_outer_aspects,
    }

    # Jupiter radio / magnetosphere window
    jup = bodies_out.get("Jupiter")
    jupiter_radio_window: dict[str, Any] = {"available": jup is not None}
    if jup is not None:
        elong = jup.get("solar_elongation_deg")
        jupiter_radio_window.update(
            {
                "delta_earth_au": jup.get("delta_earth_au"),
                "one_way_light_min": jup.get("one_way_light_min"),
                "solar_elongation_deg": elong,
                "opposition_radio_favorability": (
                    round(_clamp(float(elong) / 180.0, 0.0, 1.0), 4)
                    if isinstance(elong, (int, float))
                    else None
                ),
                "solar_wind_lag_days": jup.get("solar_wind_lag_from_1au_days"),
                "scaled_solar_wind_pressure_npa": jup.get("scaled_solar_wind_pressure_npa"),
            }
        )

    return {
        "bodies": bodies_out,
        "barycenter_dynamics": barycenter_dynamics,
        "synodic_harmonics": synodic_harmonics,
        "jupiter_radio_window": jupiter_radio_window,
    }


def parse_nasa_dsn_xml(xml_text: str | None) -> dict[str, Any]:
    """Parse NASA Deep Space Network Now XML telemetry across Goldstone, Madrid & Canberra."""
    if not xml_text or "<dsn" not in xml_text:
        return {"available": False, "active_links": [], "outer_spacecraft_links": []}
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {"available": False, "active_links": [], "outer_spacecraft_links": []}

    stations: dict[str, str] = {}
    for st in root.findall("station"):
        sname = str(st.attrib.get("name") or "")
        fname = str(st.attrib.get("friendlyName") or sname)
        if sname:
            stations[sname] = fname

    active_links: list[dict[str, Any]] = []
    outer_links: list[dict[str, Any]] = []
    spacecraft_seen: set[str] = set()

    for dish in root.findall("dish"):
        dish_name = str(dish.attrib.get("name") or "")
        # Infer complex from dish numbering: 1x/2x Goldstone, 3x/4x Canberra, 5x/6x Madrid
        complex_name = "Unknown"
        digits = "".join(ch for ch in dish_name if ch.isdigit())
        if digits.startswith(("1", "2")):
            complex_name = stations.get("gdscc", "Goldstone")
        elif digits.startswith(("3", "4")):
            complex_name = stations.get("cdscc", "Canberra")
        elif digits.startswith(("5", "6")):
            complex_name = stations.get("mdscc", "Madrid")

        targets = dish.findall("target")
        down_by_sc: dict[str, list[dict[str, Any]]] = {}
        for ds in dish.findall("downSignal"):
            sc = str(ds.attrib.get("spacecraft") or "").upper()
            if not sc or sc == "DSN":
                continue
            down_by_sc.setdefault(sc, []).append(
                {
                    "band": str(ds.attrib.get("band") or ""),
                    "signal_type": str(ds.attrib.get("signalType") or ""),
                    "power_dbm": _finite_opt(ds.attrib.get("power")),
                    "data_rate_bps": _finite_opt(ds.attrib.get("dataRate")),
                    "frequency_hz": _finite_opt(ds.attrib.get("frequency")),
                }
            )

        for tgt in targets:
            sc = str(tgt.attrib.get("name") or "").upper()
            if not sc or sc == "DSN":
                continue
            spacecraft_seen.add(sc)
            rtlt_v = _finite_opt(tgt.attrib.get("rtlt"))
            link = {
                "dish": dish_name,
                "complex": complex_name,
                "spacecraft": sc,
                "rtlt_s": rtlt_v if (rtlt_v is not None and rtlt_v > 0.0) else None,
                "downlinks": down_by_sc.get(sc, []),
                "is_outer_or_deep_space": sc in OUTER_AND_DEEP_SPACE_CRAFT,
            }
            active_links.append(link)
            if link["is_outer_or_deep_space"]:
                outer_links.append(link)

    return {
        "available": True,
        "stations_online": len(stations),
        "active_spacecraft_count": len(spacecraft_seen),
        "active_spacecraft": sorted(spacecraft_seen),
        "active_links_count": len(active_links),
        "outer_spacecraft_links_count": len(outer_links),
        "active_links": active_links[:24],
        "outer_spacecraft_links": outer_links[:16],
    }


def parse_jpl_cad_and_fireballs(raw_cad: Any, raw_fireball: Any) -> dict[str, Any]:
    """Parse JPL SBDB Close-Approach Data (CAD) and CNEOS atmospheric bolide fireballs."""
    cad_count: int | None = None
    closest_obj: dict[str, Any] | None = None
    max_v_rel: float | None = None

    if isinstance(raw_cad, Mapping) and isinstance(raw_cad.get("fields"), list):
        fields = [str(f) for f in raw_cad["fields"]]
        rows = _as_list(raw_cad.get("data"))
        cad_count = len(rows)
        idx_des = fields.index("des") if "des" in fields else -1
        idx_cd = fields.index("cd") if "cd" in fields else -1
        idx_dist = fields.index("dist") if "dist" in fields else -1
        idx_vrel = fields.index("v_rel") if "v_rel" in fields else -1
        idx_h = fields.index("h") if "h" in fields else -1
        min_dist_au: float | None = None
        for row in rows:
            if not isinstance(row, list):
                continue
            d_au = _finite_opt(row[idx_dist]) if 0 <= idx_dist < len(row) else None
            vr = _finite_opt(row[idx_vrel]) if 0 <= idx_vrel < len(row) else None
            if vr is not None:
                max_v_rel = vr if max_v_rel is None else max(max_v_rel, vr)
            if d_au is not None and (min_dist_au is None or d_au < min_dist_au):
                min_dist_au = d_au
                closest_obj = {
                    "designation": str(row[idx_des]) if 0 <= idx_des < len(row) else "unknown",
                    "close_approach_utc": str(row[idx_cd]) if 0 <= idx_cd < len(row) else "",
                    "dist_au": round(d_au, 6),
                    "dist_lunar": round((d_au * AU_KM) / LUNAR_DISTANCE_KM, 3),
                    "v_rel_km_s": round(vr, 3) if vr is not None else None,
                    "abs_mag_h": _finite_opt(row[idx_h]) if 0 <= idx_h < len(row) else None,
                }

    fb_count: int | None = None
    max_impact_kt: float | None = None
    latest_fb_date: str | None = None
    if isinstance(raw_fireball, Mapping) and isinstance(raw_fireball.get("fields"), list):
        fields = [str(f) for f in raw_fireball["fields"]]
        rows = _as_list(raw_fireball.get("data"))
        fb_count = len(rows)
        idx_dt = fields.index("date") if "date" in fields else -1
        idx_ie = fields.index("impact-e") if "impact-e" in fields else -1
        for i_r, row in enumerate(rows):
            if not isinstance(row, list):
                continue
            if i_r == 0 and 0 <= idx_dt < len(row):
                latest_fb_date = str(row[idx_dt])
            ie = _finite_opt(row[idx_ie]) if 0 <= idx_ie < len(row) else None
            if ie is not None:
                max_impact_kt = ie if max_impact_kt is None else max(max_impact_kt, ie)

    return {
        "available": cad_count is not None or fb_count is not None,
        "close_approaches_60d_count": cad_count,
        "closest_approach": closest_obj,
        "max_close_approach_v_rel_km_s": round(max_v_rel, 3) if max_v_rel is not None else None,
        "recent_fireballs_count": fb_count,
        "latest_fireball_utc": latest_fb_date,
        "max_fireball_impact_kt": round(max_impact_kt, 3) if max_impact_kt is not None else None,
    }


def _read_live_solar_wind(
    base: Path, inner_telemetry: Mapping[str, Any] | None
) -> tuple[float | None, float | None]:
    """Read real L1 solar wind speed & density from local state caches (zero extra HTTP)."""
    if isinstance(inner_telemetry, Mapping):
        sw_v = _finite_opt(inner_telemetry.get("solar_wind_speed_km_s"))
        sw_d = _finite_opt(inner_telemetry.get("solar_wind_density_p_cm3"))
        if sw_v is not None:
            return sw_v, sw_d
    cal_path = base / "state" / "aureon_solar_cme_harmonic_calibration.json"
    if cal_path.is_file():
        try:
            doc = json.loads(cal_path.read_text(encoding="utf-8"))
            sw = doc.get("live_space_weather_telemetry") or {}
            sp = _finite_opt(sw.get("solar_wind_speed_km_s"))
            dn = _finite_opt(sw.get("solar_wind_density_p_cm3"))
            if sp is not None:
                return sp, dn
        except Exception:
            pass
    return None, None


def publish_solar_system_to_organism(
    payload: Mapping[str, Any],
    *,
    root: Path | None = None,
    bus: Any = None,
) -> dict[str, Any]:
    """Feed the Full Solar System & Outer-Planet Observatory state into the Aureon-OS organism.

    Steps an isolated ``LambdaEngine`` (``state/outer_solar_system_lambda.json``),
    publishes ``symbolic.life.subfield`` (``outer_solar_system_observatory``) so
    ``hnc_field.blend_field()`` blends it into ``organism.field.consensus``, emits
    structured ``ThoughtBus`` topics, and appends cross-process trace ``outer_solar_system``.
    """
    if payload.get("truth_status") not in {"real_observed", "real_derived"}:
        return {"published": False, "reason": "observatory_no_data"}

    base = (root or REPO_ROOT).resolve()
    bodies = _as_dict(payload.get("bodies"))
    bary = _as_dict(payload.get("barycenter_dynamics"))
    syn = _as_dict(payload.get("synodic_harmonics"))
    dsn = _as_dict(payload.get("dsn_telemetry"))
    inner = _as_dict(payload.get("inner_heliosphere_g5"))
    sb = _as_dict(payload.get("small_bodies"))

    outer_count = sum(1 for n in OUTER_PLANET_NAMES if n in bodies)
    ephem_score = _clamp(len(bodies) / float(len(SOLAR_SYSTEM_BODIES)))
    kuramoto_outer = _finite_opt(syn.get("outer_giants_kuramoto_R"))
    ssb_r = _finite_opt(bary.get("sun_ssb_offset_solar_radii"))
    # Sun-SSB displacement normally ranges 0.0..2.2 R_sun; normalize to [0, 1] stability metric
    bary_score = _clamp(1.0 - min(1.0, (ssb_r or 0.0) / 3.0) * 0.35) if ssb_r is not None else 0.5
    dsn_score = (
        _clamp(0.55 + min(0.45, float(dsn.get("outer_spacecraft_links_count") or 0) * 0.12))
        if dsn.get("available")
        else 0.0
    )
    g5_verdict = str(inner.get("hnc_g5_verdict") or "HOLD").upper()
    g5_score = 0.92 if g5_verdict == "PASS" else (0.35 if g5_verdict == "VETO" else 0.65)
    closest = _as_dict(sb.get("closest_approach"))
    dist_ld = _finite_opt(closest.get("dist_lunar"))
    sb_score = 0.90 if (dist_ld is None or dist_ld >= 3.0) else _clamp(dist_ld / 3.0, 0.35, 0.90)

    lambda_summary: dict[str, Any] = {}
    published_subfield = False
    published_topics: list[str] = []

    try:
        from aureon.core.aureon_lambda_engine import LambdaEngine, SubsystemReading
        from aureon.core.hnc_field import publish_subfield

        engine = LambdaEngine(state_path=base / "state" / "outer_solar_system_lambda.json")

        readings = [
            SubsystemReading("outer_planets_ephemeris", ephem_score, 0.95, f"{len(bodies)}_bodies_{outer_count}_outer"),
            SubsystemReading(
                "solar_barycenter_dynamics",
                kuramoto_outer if kuramoto_outer is not None else bary_score,
                0.88,
                f"ssb={ssb_r or 0.0:.3f}Rsun",
            ),
            SubsystemReading("inner_heliosphere_gate_g5", g5_score, 0.90, g5_verdict),
        ]
        if dsn.get("available"):
            readings.append(
                SubsystemReading(
                    "dsn_deep_space_links",
                    dsn_score,
                    0.85,
                    f"dsn_links={dsn.get('active_links_count', 0)}",
                )
            )
        if sb.get("available"):
            readings.append(
                SubsystemReading(
                    "small_body_environment",
                    sb_score,
                    0.75,
                    f"cad60d={sb.get('close_approaches_60d_count', 0)}",
                )
            )

        lstate = engine.step(readings, volatility=0.05 if g5_verdict == "PASS" else 0.15)
        receipt_id = f"outer_solar_system:{payload.get('generated_at') or 'live'}"
        engine.save_history(source_receipt_ids=[receipt_id])
        publish_subfield("outer_solar_system_observatory", lstate, bus=bus)
        published_subfield = True
        lambda_summary = {
            "lambda_t": round(float(lstate.lambda_t), 4),
            "coherence_gamma": round(float(lstate.coherence_gamma), 4),
            "symbolic_life_score": round(float(lstate.symbolic_life_score), 4),
            "consciousness_psi": round(float(lstate.consciousness_psi), 4),
            "consciousness_level": str(lstate.consciousness_level),
        }
    except Exception as exc:
        logger.debug("outer_solar_system Lambda/subfield publish skipped: %s", exc)

    # Publish structured thoughts onto ThoughtBus
    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        target_bus = bus if bus is not None else get_thought_bus()
        if target_bus is not None:
            outer_subset = {
                name: bodies[name]
                for name in (*OUTER_PLANET_NAMES, "Juno", "New_Horizons", "Voyager_2", "Voyager_1")
                if name in bodies
            }
            snap_payload = {
                "timestamp": payload.get("generated_at"),
                "truth_status": payload.get("truth_status"),
                "generated_values": False,
                "orders_placed": 0,
                "bodies_tracked": len(bodies),
                "heliospheric_organism_coherence": payload.get("heliospheric_organism_coherence"),
                "sun_ssb_offset_solar_radii": bary.get("sun_ssb_offset_solar_radii"),
                "outer_planets_angular_momentum_share_pct": bary.get(
                    "outer_planets_angular_momentum_share_pct"
                ),
                "outer_giants_kuramoto_R": syn.get("outer_giants_kuramoto_R"),
                "active_outer_aspects": syn.get("active_outer_aspects", []),
                "hnc_g5_verdict": g5_verdict,
                "dsn_active_spacecraft": dsn.get("active_spacecraft", []),
                "lambda_subfield": lambda_summary,
            }
            target_bus.publish(
                Thought(
                    source="outer_solar_system_observatory",
                    topic="solar_system.observatory.snapshot",
                    payload=snap_payload,
                )
            )
            published_topics.append("solar_system.observatory.snapshot")

            target_bus.publish(
                Thought(
                    source="outer_solar_system_observatory",
                    topic="solar_system.outer_planets.ephemeris",
                    payload={
                        "timestamp": payload.get("generated_at"),
                        "outer_bodies": outer_subset,
                        "synodic_harmonics": syn,
                    },
                )
            )
            published_topics.append("solar_system.outer_planets.ephemeris")

            if dsn.get("available"):
                target_bus.publish(
                    Thought(
                        source="outer_solar_system_observatory",
                        topic="solar_system.dsn.telemetry",
                        payload={
                            "timestamp": payload.get("generated_at"),
                            "active_spacecraft": dsn.get("active_spacecraft", []),
                            "outer_spacecraft_links": dsn.get("outer_spacecraft_links", []),
                        },
                    )
                )
                published_topics.append("solar_system.dsn.telemetry")
    except Exception as exc:
        logger.debug("outer_solar_system ThoughtBus publish skipped: %s", exc)

    # Mirror summary to cross-process trace
    try:
        from aureon.core.bus_trace import append_trace

        append_trace(
            "outer_solar_system",
            {
                "ts": time.time(),
                "truth_status": payload.get("truth_status"),
                "bodies_tracked": len(bodies),
                "heliospheric_organism_coherence": payload.get("heliospheric_organism_coherence"),
                "sun_ssb_offset_solar_radii": bary.get("sun_ssb_offset_solar_radii"),
                "outer_giants_kuramoto_R": syn.get("outer_giants_kuramoto_R"),
                "dsn_active_links": dsn.get("active_links_count", 0),
                "hnc_g5_verdict": g5_verdict,
                "lambda_subfield": lambda_summary,
            },
            cap=200,
        )
    except Exception:
        pass

    return {
        "published": published_subfield or bool(published_topics),
        "subfield_published": published_subfield,
        "topics_published": published_topics,
        "lambda_subfield": lambda_summary,
    }


def load_cached_outer_solar_system_observatory(
    *,
    root: Path | None = None,
    max_age_sec: float = 1800.0,
    now: float | None = None,
) -> dict[str, Any] | None:
    """Read local persisted full Solar System observatory snapshot if fresh (zero HTTP)."""
    base = (root or REPO_ROOT).resolve()
    state_path = base / "state" / "aureon_outer_solar_system_observatory.json"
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


def refresh_outer_solar_system_observatory(
    *,
    root: Path | None = None,
    force: bool = False,
    ttl_sec: float = 900.0,
    json_getter: Callable[[str], Any] | None = None,
    text_getter: Callable[[str], str | None] | None = None,
    inner_solar_telemetry: Mapping[str, Any] | None = None,
    persist: bool = True,
    publish_bus: bool = True,
    bus: Any = None,
    now: float | None = None,
) -> dict[str, Any]:
    """Fetch full 15-body Solar System & Outer-Planet telemetry and feed it to the organism."""
    global _CACHE_PAYLOAD, _CACHE_AT
    now_ts = time.time() if now is None else float(now)
    with _CACHE_LOCK:
        if (
            not force
            and _CACHE_PAYLOAD
            and (now_ts - _CACHE_AT) < ttl_sec
            and json_getter is None
            and text_getter is None
        ):
            cached_copy = dict(_CACHE_PAYLOAD)
            if publish_bus:
                publish_solar_system_to_organism(cached_copy, root=root, bus=bus)
            return cached_copy

    base = (root or REPO_ROOT).resolve()
    now_dt = datetime.fromtimestamp(now_ts, tz=UTC)
    now_iso = _utc_iso(now_ts)
    start_str = now_dt.strftime("%Y-%m-%d %H:%M")
    stop_str = (now_dt + timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")

    def _get_json(url: str) -> Any:
        if json_getter is not None:
            return json_getter(url)
        return _http_get_json(url, timeout=12.0)

    def _get_text(url: str) -> str | None:
        if text_getter is not None:
            return text_getter(url)
        if json_getter is not None:
            return None
        return _http_get_text(url, timeout=10.0)

    # 1. Fetch all 15 JPL Horizons DE440/441 barycentric state vectors politely (max_workers=4)
    vectors: dict[str, dict[str, float]] = {}

    def _fetch_one_body(name: str, naif_id: str) -> tuple[str, dict[str, float] | None]:
        url = _build_horizons_vector_url(naif_id, start_str, stop_str)
        raw = _get_json(url)
        return name, parse_horizons_csv_vector(raw)

    if json_getter is not None:
        for bname, nid, _zone in SOLAR_SYSTEM_BODIES:
            _n, vec = _fetch_one_body(bname, nid)
            if vec is not None:
                vectors[bname] = vec
    else:
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = [pool.submit(_fetch_one_body, bname, nid) for bname, nid, _z in SOLAR_SYSTEM_BODIES]
            for fut in as_completed(futs):
                try:
                    bname, vec = fut.result()
                    if vec is not None:
                        vectors[bname] = vec
                except Exception:
                    continue

    # Preserve canonical body order
    ordered_vectors = {
        bname: vectors[bname] for bname, _nid, _z in SOLAR_SYSTEM_BODIES if bname in vectors
    }

    # 2. Fetch NASA Deep Space Network Now XML telemetry
    dsn_info = parse_nasa_dsn_xml(_get_text(NASA_DSN_XML_URL))

    # 3. Fetch JPL Small-Body Close Approaches (CAD) and CNEOS Fireballs
    sb_info = parse_jpl_cad_and_fireballs(_get_json(JPL_CAD_URL), _get_json(JPL_FIREBALL_URL))

    # 4. Fuse Inner-Heliosphere Research Telemetry (GFZ/NOAA Kp, GOES XRS-B, RSTN, GNSS ROTI, GloTEC, Gate G5)
    inner_snap: dict[str, Any] = {}
    if isinstance(inner_solar_telemetry, Mapping):
        inner_snap = dict(inner_solar_telemetry)
    elif json_getter is None:
        cached_inner = load_cached_research_solar_telemetry(root=base, max_age_sec=900.0, now=now_ts)
        if cached_inner is not None:
            inner_snap = cached_inner
        else:
            try:
                inner_snap = refresh_research_solar_telemetry(
                    root=base, persist=persist, now=now_ts
                )
            except Exception:
                inner_snap = {}

    sw_speed, sw_density = _read_live_solar_wind(base, inner_snap)

    # 5. Compute exact astrometry, SSB wobble, angular momentum, outer-giant synodic aspects & wind ladder
    mechanics = compute_solar_system_mechanics(
        ordered_vectors,
        solar_wind_speed_km_s=sw_speed,
        solar_wind_density_p_cm3=sw_density,
    )

    # 6. Synchronized Time Envelope via HNC TimeSyncEngine
    mjd_utc = datetime_utc_to_mjd(now_dt)
    try:
        synced_time: dict[str, Any] = TimeSyncEngine().synchronize(mjd_utc)
    except ValueError as exc:
        synced_time = {"mjd_utc": mjd_utc, "unix_utc": now_ts, "sync_hold_reason": str(exc)}

    inner_g5 = _as_dict(inner_snap.get("hnc_gate_g5"))
    inner_kp = _as_dict(inner_snap.get("kp_telemetry"))
    inner_gnss = _as_dict(inner_snap.get("gnss_roti_telemetry"))
    inner_rstn = _as_dict(inner_snap.get("rstn_radio_telemetry"))
    inner_glotec = _as_dict(inner_snap.get("glotec_hubs_telemetry"))

    inner_summary = {
        "available": bool(inner_snap),
        "hnc_g5_verdict": str(inner_g5.get("verdict") or "HOLD"),
        "hnc_g5_reason": str(inner_g5.get("reason") or ""),
        "consensus_kp": inner_kp.get("consensus_kp"),
        "gnss_roti_tecu_min": inner_gnss.get("roti_tecu_min"),
        "rstn_c_band_4995_sfu": inner_rstn.get("c_band_4995_sfu"),
        "rstn_x_band_8800_sfu": inner_rstn.get("x_band_8800_sfu"),
        "rstn_radio_burst_active": bool(inner_rstn.get("radio_burst_active", False)),
        "glotec_mean_hub_tec_tecu": inner_glotec.get("mean_hub_tec_tecu"),
        "solar_wind_speed_km_s": sw_speed,
        "solar_wind_density_p_cm3": sw_density,
    }

    feeds_live = sum(
        1
        for flag in (
            len(ordered_vectors) >= 10,
            all(p in ordered_vectors for p in OUTER_PLANET_NAMES),
            dsn_info["available"],
            sb_info["available"],
            inner_summary["available"],
        )
        if flag
    )
    truth_status = (
        "real_derived"
        if feeds_live >= 2 or len(ordered_vectors) >= 6
        else ("warming_up" if (ordered_vectors or dsn_info["available"] or sb_info["available"]) else "no_data")
    )

    # Composite heliospheric organism coherence in [0, 1] (None if no_data)
    heliospheric_coherence: float | None = None
    if truth_status in {"real_observed", "real_derived"}:
        ephem_frac = len(ordered_vectors) / float(len(SOLAR_SYSTEM_BODIES))
        g5_v = inner_summary["hnc_g5_verdict"]
        g5_factor = 0.95 if g5_v == "PASS" else (0.40 if g5_v == "VETO" else 0.72)
        k_outer = _finite_opt(mechanics["synodic_harmonics"].get("outer_giants_kuramoto_R"))
        k_factor = k_outer if k_outer is not None else 0.65
        dsn_factor = 0.90 if dsn_info["available"] else 0.65
        heliospheric_coherence = round(
            _clamp(0.35 * ephem_frac + 0.30 * g5_factor + 0.20 * k_factor + 0.15 * dsn_factor),
            4,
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
        "feeds_total": 5,
        "bodies_tracked": len(ordered_vectors),
        "bodies_total": len(SOLAR_SYSTEM_BODIES),
        "heliospheric_organism_coherence": heliospheric_coherence,
        "synchronized_time": synced_time,
        "bodies": mechanics["bodies"],
        "barycenter_dynamics": mechanics["barycenter_dynamics"],
        "synodic_harmonics": mechanics["synodic_harmonics"],
        "jupiter_radio_window": mechanics["jupiter_radio_window"],
        "dsn_telemetry": dsn_info,
        "small_bodies": sb_info,
        "inner_heliosphere_g5": inner_summary,
        "organism_feed_status": {"published": False},
    }

    if publish_bus and truth_status in {"real_observed", "real_derived"}:
        payload["organism_feed_status"] = publish_solar_system_to_organism(
            payload, root=base, bus=bus
        )

    if persist:
        _write_json_atomic(base / "state" / "aureon_outer_solar_system_observatory.json", payload)
        _write_json_atomic(
            base / "frontend" / "public" / "aureon_outer_solar_system_observatory.json", payload
        )

    if json_getter is None and text_getter is None:
        with _CACHE_LOCK:
            _CACHE_PAYLOAD = payload
            _CACHE_AT = now_ts
    return payload


def breathe_outer_solar_system_observatory(
    *,
    root: Path | None = None,
    bus: Any = None,
    refresh_ttl_sec: float = 900.0,
    republish_interval_sec: float = 60.0,
) -> dict[str, Any] | None:
    """Non-blocking organism breath hook: keeps the heliospheric sub-field fresh without stalling."""
    global _LAST_BREATH_PUBLISH_AT, _REFRESH_IN_FLIGHT
    now_ts = time.time()
    cached = load_cached_outer_solar_system_observatory(
        root=root, max_age_sec=refresh_ttl_sec, now=now_ts
    )
    if cached is not None:
        if (now_ts - _LAST_BREATH_PUBLISH_AT) >= republish_interval_sec:
            publish_solar_system_to_organism(cached, root=root, bus=bus)
            _LAST_BREATH_PUBLISH_AT = now_ts
        return cached

    # Cache missing or expired: spawn at most one background refresh thread (skipped in pytest)
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None
    with _CACHE_LOCK:
        if _REFRESH_IN_FLIGHT:
            return None
        _REFRESH_IN_FLIGHT = True

    def _bg_refresh() -> None:
        global _REFRESH_IN_FLIGHT, _LAST_BREATH_PUBLISH_AT
        try:
            refresh_outer_solar_system_observatory(
                root=root, force=True, persist=True, publish_bus=True, bus=bus
            )
            _LAST_BREATH_PUBLISH_AT = time.time()
        except Exception as exc:
            logger.debug("outer_solar_system background refresh skipped: %s", exc)
        finally:
            with _CACHE_LOCK:
                _REFRESH_IN_FLIGHT = False

    threading.Thread(
        target=_bg_refresh,
        name="outer-solar-observatory-refresh",
        daemon=True,
    ).start()
    return None


__all__ = [
    "AU_KM",
    "GM_KM3_S2",
    "JPL_CAD_URL",
    "JPL_FIREBALL_URL",
    "JPL_HORIZONS_URL",
    "NASA_DSN_XML_URL",
    "OBSERVATORY_PUBLIC_PATH",
    "OBSERVATORY_STATE_PATH",
    "OUTER_PLANET_NAMES",
    "PLANET_NAMES",
    "SOLAR_SYSTEM_BODIES",
    "breathe_outer_solar_system_observatory",
    "compute_solar_system_mechanics",
    "load_cached_outer_solar_system_observatory",
    "parse_horizons_csv_vector",
    "parse_jpl_cad_and_fireballs",
    "parse_nasa_dsn_xml",
    "propagate_vector_linear",
    "publish_solar_system_to_organism",
    "refresh_outer_solar_system_observatory",
]
