"""Fail-closed, rate-limited clients and parsers across all five open archival RF ecosystems."""

from __future__ import annotations

import collections
import contextlib
import csv
import gzip
import json
import math
import re
import shutil
import time
import urllib.parse
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, TextIO

import numpy as np
import requests
from numpy.typing import NDArray

from .provenance import TruthStatus, datetime_utc_to_mjd, mjd_to_datetime_utc, verify_file_md5

# July 11, 2026 00:00:00 UTC — five-digit NORAD catalog exhaustion boundary
SIX_DIGIT_NORAD_CUTOFF_MJD = 61232.0


@dataclass(frozen=True)
class ObservatorySpec:
    key: str
    name: str
    lat_deg: float
    lon_deg: float
    alt_m: float
    dish_diameter_m: float
    t_sys_k: float
    gnss_ncn_stations: tuple[str, ...]
    gnss_bkg_stations: tuple[str, ...]
    rstn_preferred: tuple[str, ...]


OBSERVATORIES: dict[str, ObservatorySpec] = {
    "GBT": ObservatorySpec(
        key="GBT",
        name="Green Bank Telescope 100 m",
        lat_deg=38.4331,
        lon_deg=-79.8398,
        alt_m=807.4,
        dish_diameter_m=100.0,
        t_sys_k=22.0,
        gnss_ncn_stations=("wvgb", "usn8", "gode"),
        gnss_bkg_stations=("USN800USA", "GODE00USA"),
        rstn_preferred=("sagamore-hill", "palehua", "san-vito", "learmonth"),
    ),
    "PARKES": ObservatorySpec(
        key="PARKES",
        name="Parkes 64 m (Murriyang)",
        lat_deg=-32.9984,
        lon_deg=148.2636,
        alt_m=414.8,
        dish_diameter_m=64.0,
        t_sys_k=25.0,
        gnss_ncn_stations=(),
        gnss_bkg_stations=("PARK00AUS", "TID100AUS"),
        rstn_preferred=("learmonth", "palehua", "san-vito", "sagamore-hill"),
    ),
    "ATA": ObservatorySpec(
        key="ATA",
        name="Allen Telescope Array (HCRO)",
        lat_deg=40.8178,
        lon_deg=-121.4733,
        alt_m=1008.0,
        dish_diameter_m=6.1,
        t_sys_k=45.0,
        gnss_ncn_stations=("quin",),
        gnss_bkg_stations=("QUIN00USA",),
        rstn_preferred=("palehua", "sagamore-hill", "learmonth", "san-vito"),
    ),
}


def resolve_observatory(telescope_name: str) -> ObservatorySpec:
    norm = telescope_name.strip().upper()
    if "PARKES" in norm or "MURRIYANG" in norm or norm == "PKS":
        return OBSERVATORIES["PARKES"]
    if "ATA" in norm or "ALLEN" in norm or "HCRO" in norm:
        return OBSERVATORIES["ATA"]
    return OBSERVATORIES["GBT"]


class BreakthroughListenClient:
    """Plain-HTTP metadata client (Dec 2026 TLS cert workaround) + HTTPS MD5-verified payload fetcher."""

    API_BASE = "http://seti.berkeley.edu/opendata/api"

    def __init__(self, cache_dir: Path, timeout_s: float = 30.0) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.timeout_s = timeout_s
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "Aureon-HNC-RF-Benchmark/1.0"})

    def list_telescopes(self) -> list[str]:
        resp = self.session.get(f"{self.API_BASE}/list-telescopes", timeout=self.timeout_s)
        resp.raise_for_status()
        payload = resp.json()
        return [str(x) for x in payload.get("data", [])]

    def query_cx_band_files(
        self,
        target: str = "",
        freq_start_mhz: float = 4950.0,
        freq_end_mhz: float = 10050.0,
        mjd_start: float | None = None,
        mjd_end: float | None = None,
        cadence: bool = True,
        telescopes: str | None = None,
        file_types: str | None = None,
        grades: str | None = None,
        min_size: int | None = None,
        max_size: int | None = None,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "target": target,
            "freq-start": freq_start_mhz,
            "freq-end": freq_end_mhz,
            "limit": limit,
        }
        if cadence:
            params["cadence"] = "True"
        if mjd_start is not None:
            params["time-start"] = mjd_start
        if mjd_end is not None:
            params["time-end"] = mjd_end
        if telescopes is not None:
            params["telescopes"] = telescopes
        if file_types is not None:
            params["file-types"] = file_types
        if grades is not None:
            params["grades"] = grades
        if min_size is not None:
            params["minSize"] = min_size
        if max_size is not None:
            params["maxSize"] = max_size

        resp = self.session.get(
            f"{self.API_BASE}/query-files", params=params, timeout=self.timeout_s
        )
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("result") != "success":
            raise RuntimeError(f"HOLD:bl_api_error:{payload.get('message', 'unknown')}")
        rows: list[dict[str, Any]] = list(payload.get("data", []))
        if len(rows) >= 500:
            raise RuntimeError("HOLD:bl_query_hit_500_file_ceiling_shard_mjd_or_freq")
        return rows

    def query_cx_band_files_sharded(
        self,
        *,
        target: str = "",
        freq_start_mhz: float = 3950.0,
        freq_end_mhz: float = 10700.0,
        mjd_start: float = 57388.0,  # 2016-01-01
        mjd_end: float = 61405.0,  # 2027-01-01
        cadence: bool = True,
        telescopes: str | None = None,
        file_types: str | None = None,
        min_size: int | None = None,
        max_size: int | None = None,
        min_window_days: float = 0.0005,
    ) -> list[dict[str, Any]]:
        """Recursively bisect MJD/frequency windows so queries never truncate at the 500-file ceiling."""
        stack: list[tuple[float, float, float, float]] = [
            (mjd_start, mjd_end, freq_start_mhz, freq_end_mhz)
        ]
        collected: list[dict[str, Any]] = []
        seen_keys: set[str] = set()

        while stack:
            lo, hi, f_lo, f_hi = stack.pop()
            try:
                rows = self.query_cx_band_files(
                    target=target,
                    freq_start_mhz=f_lo,
                    freq_end_mhz=f_hi,
                    mjd_start=lo,
                    mjd_end=hi,
                    cadence=cadence,
                    telescopes=telescopes,
                    file_types=file_types,
                    min_size=min_size,
                    max_size=max_size,
                )
            except RuntimeError as exc:
                if "bl_query_hit_500_file_ceiling" in str(exc):
                    if (hi - lo) > min_window_days:
                        mid = 0.5 * (lo + hi)
                        stack.append((mid, hi, f_lo, f_hi))
                        stack.append((lo, mid, f_lo, f_hi))
                        continue
                    if (f_hi - f_lo) > 50.0:
                        f_mid = 0.5 * (f_lo + f_hi)
                        stack.append((lo, hi, f_mid, f_hi))
                        stack.append((lo, hi, f_lo, f_mid))
                        continue
                raise

            for row in rows:
                dedup_key = str(
                    row.get("url")
                    or row.get("md5sum")
                    or f"{row.get('target')}:{row.get('mjd')}:{row.get('center_freq')}"
                )
                if dedup_key not in seen_keys:
                    seen_keys.add(dedup_key)
                    collected.append(row)
        return collected

    def resolve_cadence(self, cadence_url: str) -> list[dict[str, Any]]:
        token = cadence_url.rstrip("/").split("/")[-1]
        resp = self.session.get(
            f"{self.API_BASE}/get-cadence/{token}", timeout=self.timeout_s
        )
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("result") != "success":
            raise RuntimeError(f"HOLD:bl_cadence_error:{payload.get('message', 'unknown')}")
        return list(payload.get("data", []))

    def download_verified(
        self,
        file_url: str,
        expected_md5: str,
        *,
        dest_dir: Path | None = None,
        timeout_s: float = 600.0,
        expected_size_bytes: int = 0,
        min_free_bytes: int = 1_800_000_000,
    ) -> Path:
        target_dir = dest_dir or self.cache_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        fname = Path(urllib.parse.urlparse(file_url).path).name
        dest = target_dir / fname
        if dest.exists():
            ok, _ = verify_file_md5(dest, expected_md5)
            if ok:
                return dest
            dest.unlink()

        free_b = shutil.disk_usage(target_dir).free
        need_b = max(expected_size_bytes, 0) + min_free_bytes
        if free_b < need_b:
            raise RuntimeError(
                f"HOLD:local_disk_free_space_guard(free={free_b},need={need_b})"
            )

        tmp_dest = target_dir / f".{fname}.part"
        try:
            with self.session.get(file_url, stream=True, timeout=timeout_s) as r:
                r.raise_for_status()
                with tmp_dest.open("wb") as fh:
                    for chunk in r.iter_content(chunk_size=8_388_608):
                        if chunk:
                            fh.write(chunk)
            ok, actual_md5 = verify_file_md5(tmp_dest, expected_md5)
            if not ok:
                tmp_dest.unlink(missing_ok=True)
                raise RuntimeError(
                    f"HOLD:bl_md5_mismatch(expected={expected_md5},actual={actual_md5})"
                )
            tmp_dest.replace(dest)
        except Exception:
            tmp_dest.unlink(missing_ok=True)
            raise
        return dest


class OrbitalCatalogClient:
    """OMM-only CelesTrak live cache (>=2h TTL) + Space-Track gp_history archival fetcher (30/min, 300/hr)."""

    CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php"
    SPACETRACK_BASE = "https://www.space-track.org"

    def __init__(
        self,
        cache_dir: Path,
        st_user: str | None = None,
        st_password: str | None = None,
    ) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.st_user = st_user
        self.st_password = st_password
        self.session = requests.Session()
        self._authenticated = False
        self._min_timestamps: collections.deque[float] = collections.deque()
        self._hr_timestamps: collections.deque[float] = collections.deque()

    def fetch_celestrak_current_omm(
        self, group: str = "active", fmt: str = "json"
    ) -> list[dict[str, Any]]:
        if fmt.lower() in ("tle", "3le"):
            raise ValueError(
                "BANNED_FORMAT:legacy_5digit_tle_drops_post_july2026_6digit_satellites_use_json_omm"
            )
        cache_file = self.cache_dir / f"celestrak_{group}.omm.json"
        if cache_file.exists() and (time.time() - cache_file.stat().st_mtime) < 7500.0:
            return list(json.loads(cache_file.read_text(encoding="utf-8")))

        resp = self.session.get(
            self.CELESTRAK_URL, params={"GROUP": group, "FORMAT": "json"}, timeout=30.0
        )
        resp.raise_for_status()
        data = resp.json()
        cache_file.write_text(json.dumps(data), encoding="utf-8")
        return list(data)

    def _throttle_spacetrack(self) -> None:
        now = time.monotonic()
        while self._min_timestamps and (now - self._min_timestamps[0]) > 60.0:
            self._min_timestamps.popleft()
        while self._hr_timestamps and (now - self._hr_timestamps[0]) > 3600.0:
            self._hr_timestamps.popleft()
        if len(self._min_timestamps) >= 28:
            time.sleep(max(0.1, 60.5 - (now - self._min_timestamps[0])))
        if len(self._hr_timestamps) >= 290:
            raise RuntimeError("HOLD:spacetrack_hourly_quota_near_limit_300_req_hr")
        stamp = time.monotonic()
        self._min_timestamps.append(stamp)
        self._hr_timestamps.append(stamp)

    def fetch_archival_omm_window(self, start_ymd: str, end_ymd: str) -> list[dict[str, Any]]:
        cache_file = self.cache_dir / f"spacetrack_gp_history_{start_ymd}_{end_ymd}.json"
        if cache_file.exists():
            return list(json.loads(cache_file.read_text(encoding="utf-8")))
        if not self.st_user or not self.st_password:
            raise RuntimeError(
                "HOLD:missing_spacetrack_credentials_cannot_use_celestrak_for_archival_mjd"
            )

        if not self._authenticated:
            self._throttle_spacetrack()
            r_auth = self.session.post(
                f"{self.SPACETRACK_BASE}/ajaxauth/login",
                data={"identity": self.st_user, "password": self.st_password},
                timeout=30.0,
            )
            r_auth.raise_for_status()
            if isinstance(r_auth.json(), dict) and r_auth.json().get("Login") == "Failed":
                raise RuntimeError("HOLD:spacetrack_authentication_failed")
            self._authenticated = True

        self._throttle_spacetrack()
        url = (
            f"{self.SPACETRACK_BASE}/basicspacedata/query/class/gp_history/"
            f"EPOCH/{start_ymd}--{end_ymd}/orderby/EPOCH%20ASC/format/json"
        )
        resp = self.session.get(url, timeout=120.0)
        resp.raise_for_status()
        records = resp.json()
        cache_file.write_text(json.dumps(records), encoding="utf-8")
        return list(records)

    @staticmethod
    def _geodetic_to_ecef_km(lat_deg: float, lon_deg: float, alt_m: float) -> NDArray[np.float64]:
        a = 6378.137
        f = 1.0 / 298.257223563
        e2 = f * (2.0 - f)
        lat = math.radians(lat_deg)
        lon = math.radians(lon_deg)
        n = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
        h_km = alt_m / 1000.0
        x = (n + h_km) * math.cos(lat) * math.cos(lon)
        y = (n + h_km) * math.cos(lat) * math.sin(lon)
        z = (n * (1.0 - e2) + h_km) * math.sin(lat)
        return np.array([x, y, z], dtype=np.float64)

    @staticmethod
    def _gmst_rad(mjd_utc: float) -> float:
        jd = mjd_utc + 2400000.5
        d = jd - 2451545.0
        gmst_deg = (280.46061837 + 360.98564736629 * d) % 360.0
        return math.radians(gmst_deg)

    @classmethod
    def evaluate_orbital_catalog(
        cls,
        *,
        mjd_utc: float,
        obs: ObservatorySpec,
        target_ra_deg: float,
        target_dec_deg: float,
        f_obs_hz: float,
        drift_topo_hz_s: float,
        omm_records: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Propagate archival OMM records via SGP4 to compute nearest satellite separation & Doppler."""
        from sgp4 import omm as sgp4_omm
        from sgp4.api import Satrec, jday

        if not omm_records:
            return {"omm_epoch_age_days": None}

        dt = mjd_to_datetime_utc(mjd_utc)
        jd, fr = jday(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second + dt.microsecond * 1e-6)
        gmst = cls._gmst_rad(mjd_utc)
        obs_ecef = cls._geodetic_to_ecef_km(obs.lat_deg, obs.lon_deg, obs.alt_m)
        cos_g, sin_g = math.cos(gmst), math.sin(gmst)
        # Rotate observatory ECEF into quasi-inertial TEME frame
        obs_teme = np.array(
            [
                cos_g * obs_ecef[0] - sin_g * obs_ecef[1],
                sin_g * obs_ecef[0] + cos_g * obs_ecef[1],
                obs_ecef[2],
            ],
            dtype=np.float64,
        )

        ra_r = math.radians(target_ra_deg)
        dec_r = math.radians(target_dec_deg)
        target_hat = np.array(
            [math.cos(dec_r) * math.cos(ra_r), math.cos(dec_r) * math.sin(ra_r), math.sin(dec_r)],
            dtype=np.float64,
        )

        best_sep = 180.0
        best_range_m = 550_000.0
        best_age_days: float | None = None
        best_is_leo = True
        best_doppler_match = False
        best_norad: str | None = None

        for rec in omm_records:
            try:
                sat = Satrec()
                if "MEAN_MOTION" in rec and "EPOCH" in rec:
                    sgp4_omm.initialize(sat, rec)
                    n_rev_day = float(rec["MEAN_MOTION"])
                elif "line1" in rec and "line2" in rec:
                    if mjd_utc >= SIX_DIGIT_NORAD_CUTOFF_MJD:
                        continue  # Strictly refuse legacy 5-digit TLE post-July 11, 2026
                    sat = Satrec.twoline2rv(str(rec["line1"]), str(rec["line2"]))
                    n_rev_day = float(sat.no_kozai) * 1440.0 / (2.0 * math.pi)
                else:
                    continue

                sat_mjd = float(sat.jdsatepoch + sat.jdsatepochF - 2400000.5)
                age_days = abs(mjd_utc - sat_mjd)
                is_leo = n_rev_day > 2.0
                if best_age_days is None or age_days < best_age_days:
                    best_age_days = age_days
                    best_is_leo = is_leo

                err, r_km, _ = sat.sgp4(jd, fr)
                if err != 0:
                    continue
                rho_vec = np.asarray(r_km, dtype=np.float64) - obs_teme
                rho_norm = float(np.linalg.norm(rho_vec))
                if rho_norm <= 1.0:
                    continue
                cos_sep = float(np.clip(np.dot(rho_vec, target_hat) / rho_norm, -1.0, 1.0))
                sep_deg = math.degrees(math.acos(cos_sep))

                if sep_deg < best_sep:
                    best_sep = sep_deg
                    best_range_m = rho_norm * 1000.0
                    best_age_days = age_days
                    best_is_leo = is_leo
                    best_norad = str(rec.get("NORAD_CAT_ID", getattr(sat, "satnum", "")))

                    if sep_deg <= 15.0:
                        # Numerical second derivative of slant range (dt = 1.0 s)
                        dt_s = 1.0
                        e_p, r_p, _ = sat.sgp4(jd, fr + dt_s / 86400.0)
                        e_m, r_m, _ = sat.sgp4(jd, fr - dt_s / 86400.0)
                        if e_p == 0 and e_m == 0:
                            gp = cls._gmst_rad(mjd_utc + dt_s / 86400.0)
                            gm = cls._gmst_rad(mjd_utc - dt_s / 86400.0)
                            obs_p = np.array(
                                [
                                    math.cos(gp) * obs_ecef[0] - math.sin(gp) * obs_ecef[1],
                                    math.sin(gp) * obs_ecef[0] + math.cos(gp) * obs_ecef[1],
                                    obs_ecef[2],
                                ],
                                dtype=np.float64,
                            )
                            obs_m = np.array(
                                [
                                    math.cos(gm) * obs_ecef[0] - math.sin(gm) * obs_ecef[1],
                                    math.sin(gm) * obs_ecef[0] + math.cos(gm) * obs_ecef[1],
                                    obs_ecef[2],
                                ],
                                dtype=np.float64,
                            )
                            rho_p = float(np.linalg.norm(np.asarray(r_p) - obs_p)) * 1000.0
                            rho_m = float(np.linalg.norm(np.asarray(r_m) - obs_m)) * 1000.0
                            ddot_rho = (rho_p - 2.0 * best_range_m + rho_m) / (dt_s**2)
                            expected_drift = -f_obs_hz * ddot_rho / 299792458.0
                            sigma_df = 40.5 * max(0.25, age_days) if is_leo else 0.5
                            best_doppler_match = abs(drift_topo_hz_s - expected_drift) <= (
                                3.0 * sigma_df + 0.5
                            )
            except Exception:
                continue

        return {
            "omm_epoch_age_days": best_age_days,
            "nearest_sat_is_leo": best_is_leo,
            "nearest_sat_sep_deg": best_sep,
            "nearest_sat_range_m": best_range_m,
            "sat_radial_doppler_match": best_doppler_match,
            "nearest_sat_norad_id": best_norad,
        }


@dataclass(frozen=True)
class AircraftHorizonBox:
    lamin: float
    lomin: float
    lamax: float
    lomax: float
    area_sq_deg: float
    rest_credit_cost: int


class AircraftStateClient:
    """OpenSky OAuth2 REST (<=3600s) + Partition-Safe Trino SQL Builder (>3600s) + adsb.lol fallback."""

    TOKEN_URL = (
        "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"
    )
    STATES_URL = "https://opensky-network.org/api/states/all"

    def __init__(self, client_id: str | None = None, client_secret: str | None = None) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self._token: str | None = None
        self._token_expiry: float = 0.0
        self.session = requests.Session()

    @staticmethod
    def compute_horizon_box(
        lat_deg: float, lon_deg: float, min_el_deg: float = 5.0, max_alt_km: float = 13.0
    ) -> AircraftHorizonBox:
        r_e = 6371.0
        el = math.radians(min_el_deg)
        slant_km = -r_e * math.sin(el) + math.sqrt(
            (r_e * math.sin(el)) ** 2 + 2.0 * r_e * max_alt_km + max_alt_km**2
        )
        dlat = math.degrees(slant_km / r_e)
        dlon = dlat / max(0.1, math.cos(math.radians(lat_deg)))
        area = (2.0 * dlat) * (2.0 * dlon)
        cost = 1 if area <= 25.0 else (2 if area <= 100.0 else (3 if area <= 400.0 else 4))
        return AircraftHorizonBox(
            lat_deg - dlat, lon_deg - dlon, lat_deg + dlat, lon_deg + dlon, area, cost
        )

    def _bearer_token(self) -> str:
        if self._token and time.time() < (self._token_expiry - 30.0):
            return self._token
        if not self.client_id or not self.client_secret:
            raise RuntimeError("HOLD:missing_opensky_oauth2_client_credentials")
        resp = self.session.post(
            self.TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        tok_data = resp.json()
        self._token = str(tok_data["access_token"])
        self._token_expiry = time.time() + float(tok_data.get("expires_in", 1800))
        return self._token

    @staticmethod
    def build_trino_archival_sql(unix_start: int, unix_end: int, box: AircraftHorizonBox) -> str:
        hr_start = (unix_start // 3600) * 3600
        hr_end = (unix_end // 3600) * 3600
        return (
            "SELECT time, icao24, lat, lon, velocity, heading, vertrate, baroaltitude, geoaltitude, lastcontact "
            "FROM minio.osky.state_vectors_data4 "
            f"WHERE hour >= {hr_start} AND hour <= {hr_end} "
            f"AND time BETWEEN {unix_start} AND {unix_end} "
            "AND (time - lastcontact) <= 15 "
            f"AND lat BETWEEN {box.lamin:.5f} AND {box.lamax:.5f} "
            f"AND lon BETWEEN {box.lomin:.5f} AND {box.lomax:.5f}"
        )

    def fetch_realtime_or_fail_archival(
        self, unix_obs: int, box: AircraftHorizonBox
    ) -> dict[str, Any]:
        age_s = time.time() - float(unix_obs)
        if age_s > 3600.0:
            sql = self.build_trino_archival_sql(unix_obs - 150, unix_obs + 150, box)
            raise RuntimeError(
                f"HOLD:opensky_rest_1hr_limit_exceeded_execute_trino_or_adsblol_archive:{sql}"
            )
        token = self._bearer_token()
        resp = self.session.get(
            self.STATES_URL,
            headers={"Authorization": f"Bearer {token}"},
            params={
                "time": int(unix_obs),
                "lamin": box.lamin,
                "lomin": box.lomin,
                "lamax": box.lamax,
                "lomax": box.lomax,
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        return dict(resp.json())


@contextlib.contextmanager
def _open_ascii_or_gz(path: Path) -> Iterator[TextIO]:
    if path.suffix.lower() == ".gz":
        with gzip.open(path, "rt", encoding="ascii", errors="ignore") as fh:
            yield fh
    else:
        with path.open("rt", encoding="ascii", errors="ignore") as fh:
            yield fh


class SpaceWeatherAndGNSSParser:
    """GFZ Kp client, NCEI GOES XRS & RSTN 1s 4995/8800 MHz parsers, and cycle-slip-screened GNSS ROTI."""

    GFZ_KP_URL = "https://kp.gfz.de/app/json/"
    NCEI_GOES_BASE = (
        "https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes"
    )
    NCEI_RSTN_BASE = (
        "https://www.ngdc.noaa.gov/stp/space-weather/solar-data/solar-features/solar-radio/rstn-1-second"
    )
    BKG_IGS_OBS_BASE = "https://igs.bkg.bund.de/root_ftp/IGS/obs"
    NOAA_NCN_S3_BASE = "https://noaa-cors-pds.s3.amazonaws.com/rinex"

    GPS_F1_HZ = 1575.42e6
    GPS_F2_HZ = 1227.60e6
    C0 = 299792458.0
    TECU_PER_M_GPS = (
        (1.0 / 40.308e16)
        * (GPS_F1_HZ**2 * GPS_F2_HZ**2)
        / (GPS_F1_HZ**2 - GPS_F2_HZ**2)
    )

    @classmethod
    def fetch_gfz_kp(
        cls,
        start_iso_z: str,
        end_iso_z: str,
        definitive_only: bool = True,
        cache_dir: Path | None = None,
    ) -> tuple[float, TruthStatus]:
        cache_file: Path | None = None
        if cache_dir is not None:
            cache_dir.mkdir(parents=True, exist_ok=True)
            slug = re.sub(r"[^0-9A-Za-z_-]+", "_", f"{start_iso_z}_{end_iso_z}_{definitive_only}")
            cache_file = cache_dir / f"gfz_kp_{slug}.json"
            if cache_file.exists():
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                return float(cached["kp"]), TruthStatus(str(cached["truth_status"]))

        params: dict[str, str] = {"start": start_iso_z, "end": end_iso_z, "index": "Kp"}
        if definitive_only:
            params["status"] = "def"
        resp = requests.get(cls.GFZ_KP_URL, params=params, timeout=20.0)
        resp.raise_for_status()
        payload = resp.json()
        vals = payload.get("Kp", [])
        if not vals and definitive_only:
            # Fall back cleanly to provisional nowcast for recent/current month
            return cls.fetch_gfz_kp(
                start_iso_z, end_iso_z, definitive_only=False, cache_dir=cache_dir
            )
        if not vals:
            raise RuntimeError("HOLD:gfz_kp_no_records_for_epoch")
        statuses = payload.get("status", [])
        t_stat = (
            TruthStatus.ARCHIVAL_CALIBRATED
            if statuses and all(s == "def" for s in statuses)
            else TruthStatus.REAL_DERIVED
        )
        kp_max = float(max(vals))
        if cache_file is not None:
            cache_file.write_text(
                json.dumps({"kp": kp_max, "truth_status": t_stat.value}), encoding="utf-8"
            )
        return kp_max, t_stat

    @staticmethod
    def _decode_rstn_token(tok: str, legacy_abcp: bool = False) -> float | None:
        tok = tok.strip()
        if not tok or not tok.lstrip("-").isdigit():
            return None
        if legacy_abcp and len(tok) == 4:
            mant = float(tok[:3]) / 100.0
            exp = int(tok[3])
            return mant * (10.0**exp)
        val = float(tok)
        return val if val > 0.0 else None

    @classmethod
    def parse_rstn_1sec_file(
        cls, rstn_path: Path, legacy_abcp: bool = False
    ) -> dict[int, tuple[float, float]]:
        """Parse plain or .gz RSTN 1s file (.OBS, .K7O, .lis, .txt) into {sec_of_day: (sfu_4995, sfu_8800)}."""
        records: dict[int, tuple[float, float]] = {}
        with _open_ascii_or_gz(rstn_path) as fh:
            for line in fh:
                parts = line.strip().split()
                if len(parts) < 9:
                    continue
                tok0 = parts[0]
                if len(tok0) == 6 and tok0.isdigit():
                    hms = tok0
                elif len(tok0) == 18 and tok0[4:].isdigit():
                    hms = tok0[-6:]
                else:
                    continue
                hh, mm, ss = int(hms[:2]), int(hms[2:4]), int(hms[4:6])
                if hh > 23 or mm > 59 or ss > 59:
                    continue
                sod = hh * 3600 + mm * 60 + ss
                # Columns: 0=TIME, 1=245, 2=410, 3=610, 4=1415, 5=2695, 6=4995, 7=8800, 8=15400
                f4995 = cls._decode_rstn_token(parts[6], legacy_abcp=legacy_abcp)
                f8800 = cls._decode_rstn_token(parts[7], legacy_abcp=legacy_abcp)
                if f4995 is not None and f8800 is not None and f4995 >= 30.0 and f8800 >= 50.0:
                    records[sod] = (f4995, f8800)  # Latest clock-corrected entry overwrites overlap
        return dict(sorted(records.items()))

    @classmethod
    def fetch_rstn_sfu_for_mjd(
        cls,
        mjd_utc: float,
        f_obs_hz: float,
        cache_dir: Path,
        preferred_stations: tuple[str, ...] = (
            "sagamore-hill",
            "san-vito",
            "palehua",
            "learmonth",
        ),
    ) -> tuple[float, str] | None:
        """Fetch and log-interpolate 1s USAF RSTN 4995/8800 MHz solar flux over open HTTPS."""
        cache_dir.mkdir(parents=True, exist_ok=True)
        dt = mjd_to_datetime_utc(mjd_utc)
        mon = dt.strftime("%b").lower()
        dd = f"{dt.day:02d}"
        mm = f"{dt.month:02d}"
        yy = f"{dt.year % 100:02d}"
        sod_target = dt.hour * 3600 + dt.minute * 60 + dt.second
        best_candidate: tuple[int, float, str] | None = None

        for station in preferred_stations:
            st_dir = cache_dir / "rstn" / station / str(dt.year) / mm
            st_dir.mkdir(parents=True, exist_ok=True)

            local_path: Path | None = None
            for existing in sorted(st_dir.iterdir()):
                if (
                    existing.is_file()
                    and existing.stat().st_size > 0
                    and (f"{dd}{mon}{yy}" in existing.name.lower() or f"{yy}{mm}{dd}" in existing.name.lower())
                ):
                    local_path = existing
                    break

            if local_path is None:
                month_url = f"{cls.NCEI_RSTN_BASE}/{station}/{dt.year}/{mm}/"
                idx_cache = st_dir / "_index.html"
                idx_text = ""
                if idx_cache.exists():
                    idx_text = idx_cache.read_text(encoding="utf-8", errors="ignore")
                else:
                    try:
                        idx_resp = requests.get(month_url, timeout=15.0)
                        if idx_resp.status_code == 200:
                            idx_text = idx_resp.text
                            idx_cache.write_text(idx_text, encoding="utf-8")
                    except Exception:
                        continue

                day_pat = re.compile(
                    rf'href="([^"]*(?:{dd}{mon}{yy}|{yy}{mm}{dd})[^"]*)"',
                    re.IGNORECASE,
                )
                match = day_pat.search(idx_text)
                if match:
                    fname = match.group(1)
                    try:
                        file_resp = requests.get(f"{month_url}{fname}", timeout=30.0)
                        if file_resp.status_code == 200 and file_resp.content:
                            local_path = st_dir / Path(fname).name
                            local_path.write_bytes(file_resp.content)
                    except Exception:
                        continue

            if local_path is None:
                continue

            recs = cls.parse_rstn_1sec_file(local_path)
            if not recs:
                continue
            sods = np.array(list(recs.keys()), dtype=np.int64)
            nearest_idx = int(np.argmin(np.abs(sods - sod_target)))
            delta_s = abs(int(sods[nearest_idx]) - sod_target)
            if delta_s <= 21600:
                sfu_4995, sfu_8800 = recs[int(sods[nearest_idx])]
                f_mhz = max(1000.0, f_obs_hz / 1.0e6)
                t_log = (math.log(f_mhz) - math.log(4995.0)) / (
                    math.log(8800.0) - math.log(4995.0)
                )
                t_log = max(-0.5, min(1.5, t_log))
                sfu_interp = math.exp(
                    math.log(max(sfu_4995, 1.0)) * (1.0 - t_log)
                    + math.log(max(sfu_8800, 1.0)) * t_log
                )
                src = f"{station}:{local_path.name}@{int(sods[nearest_idx])}s(dt={delta_s}s)"
                if best_candidate is None or delta_s < best_candidate[0]:
                    best_candidate = (delta_s, sfu_interp, src)
                if delta_s <= 60:
                    return sfu_interp, src

        if best_candidate is not None:
            return best_candidate[1], best_candidate[2]
        return None

    @classmethod
    def fetch_goes_xrs_for_mjd(
        cls, mjd_utc: float, cache_dir: Path
    ) -> tuple[float, int, str] | None:
        """Fetch science-calibrated GOES XRS-B (0.1-0.8 nm) flux & quality flags over open HTTPS."""
        cache_dir.mkdir(parents=True, exist_ok=True)
        dt = mjd_to_datetime_utc(mjd_utc)
        goes_dir = cache_dir / "goes_xrs"
        goes_dir.mkdir(parents=True, exist_ok=True)

        # Try GOES-R L2 science daily NetCDF4 first (goes16/goes18/goes19)
        day_str = dt.strftime("%Y%m%d")
        for sat in ("goes16", "goes18", "goes19"):
            sat_code = sat.replace("goes", "g")
            day_cache = goes_dir / f"xrs_{sat_code}_{day_str}.json"
            if day_cache.exists():
                cached = json.loads(day_cache.read_text(encoding="utf-8"))
                return float(cached["xrsb_flux"]), int(cached["xrsb_flags"]), str(cached["source"])

            base_url = (
                f"{cls.NCEI_GOES_BASE}/{sat}/l2/data/xrsf-l2-avg1m_science/"
                f"{dt.year}/{dt.month:02d}/"
            )
            try:
                idx = requests.get(base_url, timeout=15.0)
                if idx.status_code != 200:
                    continue
                pat = re.compile(rf'href="(sci_xrsf-l2-avg1m_{sat_code}_d{day_str}_[^"]+\.nc)"')
                m = pat.search(idx.text)
                if not m:
                    continue
                nc_name = m.group(1)
                nc_path = goes_dir / nc_name
                if not nc_path.exists():
                    r = requests.get(f"{base_url}{nc_name}", timeout=30.0)
                    if r.status_code != 200:
                        continue
                    nc_path.write_bytes(r.content)

                import netCDF4

                with netCDF4.Dataset(str(nc_path), "r") as ds:
                    times_s = np.asarray(ds.variables["time"][:], dtype=np.float64)
                    xrsb = np.asarray(ds.variables["xrsb_flux"][:], dtype=np.float64)
                    flags = np.asarray(ds.variables["xrsb_flags"][:], dtype=np.int64)
                # GOES-R time is seconds since 2000-01-01 12:00:00 UTC (J2000)
                j2000_unix = datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC).timestamp()
                obs_unix = (mjd_utc - 40587.0) * 86400.0
                target_t = obs_unix - j2000_unix
                idx_near = int(np.argmin(np.abs(times_s - target_t)))
                # Check ±5 minute window around observation for any flare peak with flags == 0
                win = np.abs(times_s - target_t) <= 300.0
                good_win = win & (flags == 0) & np.isfinite(xrsb)
                if np.any(good_win):
                    flux_val = float(np.max(xrsb[good_win]))
                    flag_val = 0
                else:
                    flux_val = float(xrsb[idx_near]) if np.isfinite(xrsb[idx_near]) else 0.0
                    flag_val = int(flags[idx_near])
                day_cache.write_text(
                    json.dumps({"xrsb_flux": flux_val, "xrsb_flags": flag_val, "source": nc_name}),
                    encoding="utf-8",
                )
                return flux_val, flag_val, nc_name
            except Exception:
                continue

        # Fallback: NOAA NCEI multi-satellite flare summary CSV (1995-2024+)
        csv_cache = goes_dir / f"flrpt_{dt.year}.csv"
        if not csv_cache.exists():
            try:
                csv_base = f"{cls.NCEI_GOES_BASE}/multi/l2/data/xrsf-l2-flrpt_science/csv/"
                idx = requests.get(csv_base, timeout=15.0)
                if idx.status_code == 200:
                    m = re.search(rf'href="([^"]*{dt.year}[^"]*\.csv)"', idx.text)
                    if m:
                        r = requests.get(f"{csv_base}{m.group(1)}", timeout=30.0)
                        if r.status_code == 200:
                            csv_cache.write_bytes(r.content)
            except Exception:
                return None

        if csv_cache.exists():
            obs_dt = mjd_to_datetime_utc(mjd_utc)
            max_flux = 1.0e-8  # quiet baseline when no flare overlaps within ±15 min
            with csv_cache.open("rt", encoding="utf-8", errors="ignore") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    t_peak = row.get("peak_time") or row.get("max_time") or ""
                    if not t_peak:
                        continue
                    try:
                        pdt = datetime.fromisoformat(t_peak.replace("Z", "+00:00"))
                        if abs((pdt - obs_dt).total_seconds()) <= 900.0:
                            flux_s = row.get("peak_flux") or row.get("xrsb_flux") or "0"
                            max_flux = max(max_flux, float(flux_s))
                    except Exception:
                        continue
            return max_flux, 0, csv_cache.name

        return None

    @staticmethod
    def solar_elongation_deg(mjd_utc: float, target_ra_deg: float, target_dec_deg: float) -> float:
        """Compute angular separation (deg) between target (RA, Dec) and Sun at MJD_UTC."""
        n = mjd_utc - 51544.5  # days since J2000.0
        l_sun = math.radians((280.460 + 0.9856474 * n) % 360.0)
        g_sun = math.radians((357.528 + 0.9856003 * n) % 360.0)
        lam = l_sun + math.radians(1.915 * math.sin(g_sun) + 0.020 * math.sin(2.0 * g_sun))
        eps = math.radians(23.439 - 0.0000004 * n)

        sun_ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))
        sun_dec = math.asin(max(-1.0, min(1.0, math.sin(eps) * math.sin(lam))))

        t_ra = math.radians(target_ra_deg)
        t_dec = math.radians(target_dec_deg)
        cos_psi = math.sin(t_dec) * math.sin(sun_dec) + math.cos(t_dec) * math.cos(
            sun_dec
        ) * math.cos(t_ra - sun_ra)
        return math.degrees(math.acos(max(-1.0, min(1.0, cos_psi))))

    @classmethod
    def compute_screened_roti(
        cls,
        phi1_cycles: NDArray[np.float64],
        phi2_cycles: NDArray[np.float64],
        dt_s: float,
    ) -> tuple[float, bool]:
        """Compute 5-minute ROTI (TECU/min) after geometry-free second-difference cycle-slip rejection."""
        lam1 = cls.C0 / cls.GPS_F1_HZ
        lam2 = cls.C0 / cls.GPS_F2_HZ
        stec = cls.TECU_PER_M_GPS * (lam1 * phi1_cycles - lam2 * phi2_cycles)

        if len(stec) < (11 if dt_s >= 15.0 else 120):
            raise ValueError("HOLD:insufficient_gnss_epochs_in_5min_window")

        d2_stec = np.abs(np.diff(stec, n=2))
        slip_limit_tecu = 0.60 if dt_s >= 15.0 else 0.25
        clean_mask: NDArray[np.bool_] = np.ones(len(stec) - 1, dtype=bool)
        slip_indices = np.where(d2_stec > slip_limit_tecu)[0]
        for idx in slip_indices:
            clean_mask[idx : min(len(clean_mask), idx + 2)] = False

        rot_all = np.diff(stec) / (dt_s / 60.0)
        rot_clean = rot_all[clean_mask]
        if len(rot_clean) < max(6, int(0.6 * len(rot_all))):
            raise ValueError("HOLD:excessive_gnss_cycle_slips_in_arc")

        return float(np.std(rot_clean, ddof=1)), True

    @classmethod
    def _parse_rinex_gps_l1_l2_window(
        cls, rinex_text: str, center_gps_dt: datetime, half_window_s: float = 300.0
    ) -> dict[str, list[tuple[float, float, float]]]:
        """Fast pure-Python RINEX v2/v3 parser extracting GPS L1/L2 carrier phase near center_gps_dt."""
        lines = rinex_text.splitlines()
        version = 3
        v2_obs_types: list[str] = []
        v3_gps_obs: list[str] = []
        body_start = 0

        for idx, line in enumerate(lines):
            label = line[60:].strip() if len(line) >= 60 else ""
            if "RINEX VERSION" in label:
                try:
                    version = int(float(line[:9].strip()))
                except ValueError:
                    version = 3
            elif "# / TYPES OF OBSERV" in label:
                chunk = line[6:60].split()
                v2_obs_types.extend(chunk)
            elif "SYS / # / OBS TYPES" in label and (
                line.startswith("G") or (line.startswith(" ") and v3_gps_obs)
            ):
                v3_gps_obs.extend(line[7:60].split())
            elif "END OF HEADER" in label:
                body_start = idx + 1
                break

        def pick_l1_l2(obs_list: list[str]) -> tuple[int, int] | None:
            l1_idx = next((i for i, t in enumerate(obs_list) if t in ("L1C", "L1W", "L1", "L1S")), -1)
            l2_idx = next((i for i, t in enumerate(obs_list) if t in ("L2W", "L2L", "L2X", "L2", "L2C")), -1)
            if l1_idx < 0 or l2_idx < 0:
                return None
            return l1_idx, l2_idx

        sats: dict[str, list[tuple[float, float, float]]] = {}
        i = body_start
        n_lines = len(lines)

        if version >= 3:
            indices = pick_l1_l2(v3_gps_obs)
            if indices is None:
                return {}
            i1, i2 = indices
            while i < n_lines:
                line = lines[i]
                if not line.startswith(">"):
                    i += 1
                    continue
                parts = line[1:].split()
                if len(parts) < 8:
                    i += 1
                    continue
                try:
                    yr, mo, dy, hr, mn = (int(parts[k]) for k in range(5))
                    sec = float(parts[5])
                    n_sat = int(parts[7])
                    ep_dt = datetime(yr, mo, dy, hr, mn, int(sec), tzinfo=UTC) + timedelta(
                        seconds=sec - int(sec)
                    )
                except ValueError:
                    i += 1
                    continue
                dt_off = (ep_dt - center_gps_dt).total_seconds()
                if abs(dt_off) <= half_window_s:
                    for sline in lines[i + 1 : i + 1 + n_sat]:
                        if not sline.startswith("G"):
                            continue
                        prn = sline[:3]
                        s1 = sline[3 + i1 * 16 : 3 + i1 * 16 + 14].strip()
                        s2 = sline[3 + i2 * 16 : 3 + i2 * 16 + 14].strip()
                        if s1 and s2:
                            try:
                                sats.setdefault(prn, []).append((dt_off, float(s1), float(s2)))
                            except ValueError:
                                pass
                i += 1 + n_sat
        else:
            indices = pick_l1_l2(v2_obs_types)
            if indices is None:
                return {}
            i1, i2 = indices
            n_obs = len(v2_obs_types)
            lines_per_sat = (n_obs + 4) // 5
            while i < n_lines:
                line = lines[i]
                if len(line) < 32 or not line[1:3].strip().isdigit():
                    i += 1
                    continue
                try:
                    yy = int(line[1:3])
                    yr = 2000 + yy if yy < 80 else 1900 + yy
                    mo, dy, hr, mn = int(line[4:6]), int(line[7:9]), int(line[10:12]), int(line[13:15])
                    sec = float(line[15:26])
                    flag = int(line[28:29])
                    n_sat = int(line[29:32])
                except ValueError:
                    i += 1
                    continue
                if flag not in (0, 1):
                    i += 1
                    continue
                sat_str = line[32:68]
                extra_sat_lines = max(0, (n_sat - 12 + 11) // 12)
                for k in range(extra_sat_lines):
                    if i + 1 + k < n_lines:
                        sat_str += lines[i + 1 + k][32:68]
                prns = [sat_str[3 * k : 3 * k + 3].strip() for k in range(n_sat)]
                i += 1 + extra_sat_lines

                ep_dt = datetime(yr, mo, dy, hr, mn, int(sec), tzinfo=UTC) + timedelta(
                    seconds=sec - int(sec)
                )
                dt_off = (ep_dt - center_gps_dt).total_seconds()
                if abs(dt_off) <= half_window_s:
                    for prn in prns:
                        block = "".join(
                            lines[i + k].ljust(80) for k in range(lines_per_sat) if i + k < n_lines
                        )
                        i += lines_per_sat
                        if not prn.startswith("G"):
                            continue
                        s1 = block[i1 * 16 : i1 * 16 + 14].strip()
                        s2 = block[i2 * 16 : i2 * 16 + 14].strip()
                        if s1 and s2:
                            try:
                                sats.setdefault(prn, []).append((dt_off, float(s1), float(s2)))
                            except ValueError:
                                pass
                else:
                    i += n_sat * lines_per_sat

        return sats

    @classmethod
    def _parse_crinex_gps_l1_l2_window(
        cls, crx_text: str, center_gps_dt: datetime, half_window_s: float = 300.0
    ) -> dict[str, list[tuple[float, float, float]]]:
        """Pure-Python Hatanaka Compact RINEX (CRINEX v1.0 & v3.0) GPS L1/L2 extractor."""
        lines = crx_text.splitlines()
        crx_ver = 1
        v2_obs: list[str] = []
        v3_obs: dict[str, list[str]] = {}
        cur_sys = ""
        body_start = 0

        for idx, ln in enumerate(lines):
            lbl = ln[60:].strip() if len(ln) >= 60 else ""
            if "CRINEX VERS" in lbl:
                crx_ver = 3 if ln.strip().startswith("3") else 1
            elif "# / TYPES OF OBSERV" in lbl:
                v2_obs.extend(ln[6:60].split())
            elif "SYS / # / OBS TYPES" in lbl:
                if ln and ln[0] != " ":
                    cur_sys = ln[0]
                    v3_obs[cur_sys] = ln[7:60].split()
                elif cur_sys:
                    v3_obs[cur_sys].extend(ln[7:60].split())
            elif "END OF HEADER" in lbl:
                body_start = idx + 1
                break

        gps_obs = v3_obs.get("G", []) if crx_ver >= 3 else v2_obs
        i1 = next((i for i, t in enumerate(gps_obs) if t in ("L1C", "L1W", "L1", "L1S")), -1)
        i2 = next((i for i, t in enumerate(gps_obs) if t in ("L2W", "L2L", "L2X", "L2", "L2C")), -1)
        if i1 < 0 or i2 < 0:
            return {}

        epoch_buf: list[str] = []
        # state[(prn, obs_idx)] = (m_cur, max_m, y_list)
        state: dict[tuple[str, int], tuple[int, int, list[int]]] = {}
        sats_out: dict[str, list[tuple[float, float, float]]] = {}
        i = body_start
        n_lines = len(lines)

        while i < n_lines:
            raw_ep = lines[i]
            i += 1
            if not raw_ep and i >= n_lines:
                break

            if crx_ver == 1:
                if raw_ep.startswith("&"):
                    epoch_buf = list(" " + raw_ep[1:])
                    state.clear()
                else:
                    if len(raw_ep) > len(epoch_buf):
                        epoch_buf.extend([" "] * (len(raw_ep) - len(epoch_buf)))
                    for j, ch in enumerate(raw_ep):
                        if ch == "&":
                            epoch_buf[j] = " "
                        elif ch != " ":
                            epoch_buf[j] = ch
                ep_str = "".join(epoch_buf)
                try:
                    yy = int(ep_str[1:3])
                    yr = 2000 + yy if yy < 80 else 1900 + yy
                    mo = int(ep_str[4:6])
                    dy = int(ep_str[7:9])
                    hr = int(ep_str[10:12])
                    mn = int(ep_str[13:15])
                    sec = float(ep_str[15:26])
                    flag = int(ep_str[28:29])
                    n_sat = int(ep_str[29:32])
                except ValueError:
                    continue
                if flag > 1:
                    i += n_sat
                    continue
                prns = [ep_str[32 + 3 * k : 35 + 3 * k].strip() for k in range(n_sat)]
            else:
                if raw_ep.startswith(">"):
                    epoch_buf = list(raw_ep)
                    state.clear()
                else:
                    if len(raw_ep) > len(epoch_buf):
                        epoch_buf.extend([" "] * (len(raw_ep) - len(epoch_buf)))
                    for j, ch in enumerate(raw_ep):
                        if ch == "&":
                            epoch_buf[j] = " "
                        elif ch != " ":
                            epoch_buf[j] = ch
                ep_str = "".join(epoch_buf)
                try:
                    yr = int(ep_str[2:6])
                    mo = int(ep_str[7:9])
                    dy = int(ep_str[10:12])
                    hr = int(ep_str[13:15])
                    mn = int(ep_str[16:18])
                    sec = float(ep_str[19:29])
                    flag = int(ep_str[31:32])
                    n_sat = int(ep_str[32:35])
                except ValueError:
                    continue
                if flag > 1:
                    i += n_sat
                    continue
                prns = [ep_str[41 + 3 * k : 44 + 3 * k].strip() for k in range(n_sat)]

            # Consume clock-offset line
            if i < n_lines:
                i += 1

            ep_dt = datetime(yr, mo, dy, hr, mn, int(sec), tzinfo=UTC) + timedelta(
                seconds=sec - int(sec)
            )
            dt_off = (ep_dt - center_gps_dt).total_seconds()
            if dt_off > half_window_s + 60.0:
                break

            for k in range(n_sat):
                if i >= n_lines:
                    break
                sln = lines[i]
                i += 1
                prn = prns[k]
                if not prn.startswith("G"):
                    continue
                parts = sln.split(" ")
                vals: dict[int, float] = {}
                for obs_idx in (i1, i2):
                    tok = parts[obs_idx] if obs_idx < len(parts) else ""
                    key = (prn, obs_idx)
                    if not tok:
                        state.pop(key, None)
                        continue
                    if "&" in tok:
                        m_s, v_s = tok.split("&", 1)
                        try:
                            max_m = int(m_s)
                            v0 = int(v_s)
                        except ValueError:
                            state.pop(key, None)
                            continue
                        state[key] = (0, max_m, [v0] + [0] * max_m)
                        vals[obs_idx] = v0 / 1000.0
                    else:
                        st = state.get(key)
                        if st is None:
                            continue
                        m_cur, max_m, y = st
                        try:
                            d = int(tok)
                        except ValueError:
                            state.pop(key, None)
                            continue
                        if m_cur < max_m:
                            m_cur += 1
                        y_prev = y[:]
                        y[m_cur] = d
                        for ord_k in range(m_cur - 1, -1, -1):
                            y[ord_k] = y_prev[ord_k] + y[ord_k + 1]
                        state[key] = (m_cur, max_m, y)
                        vals[obs_idx] = y[0] / 1000.0
                if abs(dt_off) <= half_window_s and i1 in vals and i2 in vals:
                    sats_out.setdefault(prn, []).append((dt_off, vals[i1], vals[i2]))

        return sats_out

    @classmethod
    def fetch_gnss_roti_30s(
        cls,
        mjd_utc: float,
        obs: ObservatorySpec,
        cache_dir: Path,
    ) -> tuple[float, bool, str, str] | None:
        """Download unauthenticated 30S RINEX/CRINEX (NOAA NCN S3 / BKG IGS HTTPS) and compute screened ROTI."""
        cache_dir.mkdir(parents=True, exist_ok=True)
        # Convert UTC MJD to GPS Time (+18s during 2017-2026)
        gps_dt = mjd_to_datetime_utc(mjd_utc) + timedelta(seconds=18.0)
        yyyy = gps_dt.year
        yy = f"{yyyy % 100:02d}"
        ddd = f"{gps_dt.timetuple().tm_yday:03d}"

        gnss_dir = cache_dir / "gnss" / str(yyyy) / ddd
        gnss_dir.mkdir(parents=True, exist_ok=True)

        urls: list[tuple[str, str]] = []
        hr_letter = chr(ord("a") + gps_dt.hour)
        for st in obs.gnss_ncn_stations:
            urls.append(
                (st, f"{cls.NOAA_NCN_S3_BASE}/{yyyy}/{ddd}/{st}/{st}{ddd}0.{yy}d.gz")
            )
            urls.append(
                (st, f"{cls.NOAA_NCN_S3_BASE}/{yyyy}/{ddd}/{st}/{st}{ddd}{hr_letter}.{yy}d.gz")
            )
        for st in obs.gnss_bkg_stations:
            urls.append(
                (
                    st,
                    f"{cls.BKG_IGS_OBS_BASE}/{yyyy}/{ddd}/{st}_R_{yyyy}{ddd}0000_01D_30S_MO.crx.gz",
                )
            )

        for station_id, url in urls:
            local_gz = gnss_dir / Path(urllib.parse.urlparse(url).path).name
            if not local_gz.exists():
                try:
                    resp = requests.get(url, timeout=45.0)
                    if resp.status_code != 200 or not resp.content:
                        continue
                    local_gz.write_bytes(resp.content)
                except Exception:
                    continue

            try:
                raw_bytes = gzip.decompress(local_gz.read_bytes())
                raw_text = raw_bytes.decode("ascii", errors="ignore")
                if "COMPACT RINEX FORMAT" in raw_text[:1024]:
                    sat_series = cls._parse_crinex_gps_l1_l2_window(
                        raw_text, gps_dt, half_window_s=300.0
                    )
                else:
                    sat_series = cls._parse_rinex_gps_l1_l2_window(
                        raw_text, gps_dt, half_window_s=300.0
                    )
                rotis: list[float] = []
                for rows in sat_series.values():
                    if len(rows) < 11:
                        continue
                    rows.sort(key=lambda r: r[0])
                    ts = np.array([r[0] for r in rows], dtype=np.float64)
                    # Require regular 30s spacing without multi-minute outages
                    if np.max(np.diff(ts)) > 65.0:
                        continue
                    p1 = np.array([r[1] for r in rows], dtype=np.float64)
                    p2 = np.array([r[2] for r in rows], dtype=np.float64)
                    try:
                        roti_val, ok = cls.compute_screened_roti(p1, p2, dt_s=30.0)
                        if ok and math.isfinite(roti_val):
                            rotis.append(roti_val)
                    except ValueError:
                        continue
                if rotis:
                    # Median across tracked GPS arcs rejects low-elevation horizon multipath while catching overhead storms
                    return float(np.median(rotis)), True, "30S", station_id
            except Exception:
                continue

        return None

    @classmethod
    def fetch_live_hourly_gnss_roti_30s(
        cls,
        now_utc: datetime | None = None,
        stations: tuple[str, ...] = ("wvgb", "gode", "usn8"),
        cache_dir: Path | None = None,
        max_lag_hours: int = 4,
        bytes_getter: Callable[[str], bytes | None] | None = None,
    ) -> dict[str, Any] | None:
        """Fetch near-real-time hourly NOAA NCN 30S CRINEX and compute cycle-slip-screened ROTI."""
        ref_utc = now_utc or datetime.now(UTC)
        if ref_utc.tzinfo is None:
            ref_utc = ref_utc.replace(tzinfo=UTC)

        for lag_h in range(1, max(1, int(max_lag_hours)) + 1):
            gps_dt = ref_utc + timedelta(seconds=18.0) - timedelta(hours=lag_h)
            yyyy = gps_dt.year
            yy = f"{yyyy % 100:02d}"
            ddd = f"{gps_dt.timetuple().tm_yday:03d}"
            hr_letter = chr(ord("a") + gps_dt.hour)
            center_gps = gps_dt.replace(minute=30, second=0, microsecond=0)
            hour_utc_dt = (ref_utc - timedelta(hours=lag_h)).replace(
                minute=0, second=0, microsecond=0
            )
            hour_utc_iso = hour_utc_dt.isoformat().replace("+00:00", "Z")

            for st in stations:
                url = (
                    f"{cls.NOAA_NCN_S3_BASE}/{yyyy}/{ddd}/{st}/"
                    f"{st}{ddd}{hr_letter}.{yy}d.gz"
                )
                gz_bytes: bytes | None = None
                if bytes_getter is not None:
                    try:
                        gz_bytes = bytes_getter(url)
                    except Exception:
                        gz_bytes = None
                else:
                    local_gz: Path | None = None
                    if cache_dir is not None:
                        gnss_dir = cache_dir / "gnss_hourly" / str(yyyy) / ddd
                        gnss_dir.mkdir(parents=True, exist_ok=True)
                        local_gz = gnss_dir / f"{st}{ddd}{hr_letter}.{yy}d.gz"
                        if local_gz.exists() and local_gz.stat().st_size > 0:
                            gz_bytes = local_gz.read_bytes()
                    if gz_bytes is None:
                        try:
                            resp = requests.get(url, timeout=15.0)
                            if resp.status_code == 200 and resp.content:
                                gz_bytes = resp.content
                                if local_gz is not None:
                                    local_gz.write_bytes(gz_bytes)
                        except Exception:
                            gz_bytes = None

                if not gz_bytes:
                    continue

                try:
                    raw_bytes = (
                        gzip.decompress(gz_bytes)
                        if gz_bytes[:2] == b"\x1f\x8b"
                        else gz_bytes
                    )
                    raw_text = raw_bytes.decode("ascii", errors="ignore")
                    if "COMPACT RINEX FORMAT" in raw_text[:1024]:
                        sat_series = cls._parse_crinex_gps_l1_l2_window(
                            raw_text, center_gps, half_window_s=1800.0
                        )
                    else:
                        sat_series = cls._parse_rinex_gps_l1_l2_window(
                            raw_text, center_gps, half_window_s=1800.0
                        )
                    rotis: list[float] = []
                    for rows in sat_series.values():
                        if len(rows) < 11:
                            continue
                        rows.sort(key=lambda r: r[0])
                        ts = np.array([r[0] for r in rows], dtype=np.float64)
                        if np.max(np.diff(ts)) > 65.0:
                            continue
                        p1 = np.array([r[1] for r in rows], dtype=np.float64)
                        p2 = np.array([r[2] for r in rows], dtype=np.float64)
                        try:
                            roti_val, ok = cls.compute_screened_roti(p1, p2, dt_s=30.0)
                            if ok and math.isfinite(roti_val):
                                rotis.append(roti_val)
                        except ValueError:
                            continue
                    if rotis:
                        med_roti = float(np.median(rotis))
                        max_roti = float(np.max(rotis))
                        return {
                            "station_id": st,
                            "url": url,
                            "hour_utc": hour_utc_iso,
                            "lag_hours": lag_h,
                            "tracked_gps_arcs": len(rotis),
                            "roti_tecu_min": round(med_roti, 5),
                            "max_roti_tecu_min": round(max_roti, 5),
                            "gnss_cycle_slip_screened": True,
                            "rinex_cadence": "30S",
                            "scintillation_active": bool(med_roti >= 0.142),
                        }
                except Exception:
                    continue

        return None


def mjd_window_to_iso_dates(mjd_utc: float, pad_days: float = 2.0) -> tuple[str, str]:
    d0 = mjd_to_datetime_utc(mjd_utc - pad_days)
    d1 = mjd_to_datetime_utc(mjd_utc + pad_days)
    return d0.strftime("%Y-%m-%d"), d1.strftime("%Y-%m-%d")


__all__ = [
    "AircraftHorizonBox",
    "AircraftStateClient",
    "BreakthroughListenClient",
    "OBSERVATORIES",
    "ObservatorySpec",
    "OrbitalCatalogClient",
    "SIX_DIGIT_NORAD_CUTOFF_MJD",
    "SpaceWeatherAndGNSSParser",
    "datetime_utc_to_mjd",
    "mjd_window_to_iso_dates",
    "resolve_observatory",
]
