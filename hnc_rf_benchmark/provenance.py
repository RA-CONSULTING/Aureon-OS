"""Fail-closed provenance contracts, MD5 verification, and UTC/TAI/TDB/GPS/GUPPI time sync."""

from __future__ import annotations

import hashlib
import math
import os
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any


class TruthStatus(StrEnum):
    LIVE = "live"
    REAL_DERIVED = "real_derived"
    ARCHIVAL_CALIBRATED = "archival_calibrated"
    TEST_FIXTURE = "test_fixture"
    NO_DATA = "no_data"


class GateVerdict(StrEnum):
    PASS = "PASS"
    VETO = "VETO"
    HOLD = "HOLD"


@dataclass(frozen=True)
class ProvenanceEnvelope:
    trace_id: str
    source_uri: str
    truth_status: TruthStatus
    mjd_utc: float
    expected_md5: str | None = None
    computed_md5: str | None = None
    g1_hardware_exempt_archival: bool = True
    blockers: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["truth_status"] = self.truth_status.value
        payload["blockers"] = list(self.blockers)
        return payload


@dataclass(frozen=True)
class GateResult:
    gate_id: str
    verdict: GateVerdict
    reason: str
    metrics: dict[str, Any] = field(default_factory=dict)


def simulation_fallback_allowed() -> bool:
    return os.environ.get("AUREON_ALLOW_SIMULATED_FEED", "0").strip() == "1"


def verify_file_md5(
    filepath: Path, expected_md5: str, chunk_bytes: int = 8_388_608
) -> tuple[bool, str]:
    hasher = hashlib.md5()
    with filepath.open("rb") as fh:
        while chunk := fh.read(chunk_bytes):
            hasher.update(chunk)
    digest = hasher.hexdigest().lower()
    return (digest == expected_md5.strip().lower()), digest


def mjd_to_datetime_utc(mjd_utc: float) -> datetime:
    """Convert UTC Modified Julian Date to timezone-aware UTC datetime."""
    unix_s = (mjd_utc - 40587.0) * 86400.0
    return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=unix_s)


def datetime_utc_to_mjd(dt: datetime) -> float:
    """Convert timezone-aware UTC datetime to UTC Modified Julian Date."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return 40587.0 + dt.timestamp() / 86400.0


class TimeSyncEngine:
    """Fail-closed UTC MJD <-> TAI, TDB, GPS, Unix, Trino hour, and GUPPI RAW block synchronizer."""

    # Official post-2009 IERS Bulletin C leap-second table: (effective_mjd_utc, tai_minus_utc_seconds)
    LEAP_SECONDS: tuple[tuple[float, float], ...] = (
        (54832.0, 34.0),  # 2009-01-01
        (56109.0, 35.0),  # 2012-07-01
        (57204.0, 36.0),  # 2015-07-01
        (57754.0, 37.0),  # 2017-01-01 (valid through Dec 2026)
    )

    def __init__(self, table_expiry_mjd: float = 61587.0) -> None:
        self.table_expiry_mjd = table_expiry_mjd

    def tai_minus_utc(self, mjd_utc: float) -> float:
        if mjd_utc > self.table_expiry_mjd:
            raise ValueError(
                f"HOLD:iers_leap_second_table_expired(mjd={mjd_utc:.4f}>{self.table_expiry_mjd:.1f})"
            )
        for eff_mjd, delta_at in reversed(self.LEAP_SECONDS):
            if mjd_utc >= eff_mjd:
                return delta_at
        raise ValueError(f"HOLD:epoch_precedes_leap_second_table(mjd={mjd_utc:.4f})")

    def synchronize(self, mjd_utc: float) -> dict[str, float | int]:
        delta_at = self.tai_minus_utc(mjd_utc)
        mjd_tai = mjd_utc + delta_at / 86400.0
        tt_mjd = mjd_tai + 32.184 / 86400.0
        t_cent = (tt_mjd - 51544.5) / 36525.0
        g_rad = math.radians(357.53 + 35999.050 * t_cent)
        tdb_minus_tt_s = 0.001657 * math.sin(g_rad) + 0.000022 * math.sin(2.0 * g_rad)
        mjd_tdb = tt_mjd + tdb_minus_tt_s / 86400.0

        unix_utc = (mjd_utc - 40587.0) * 86400.0
        trino_hour_partition = int(math.floor(unix_utc / 3600.0) * 3600)

        # Exact GPS Time: TAI - GPS = 19.0 s fixed since 1980-01-06 00:00:00 UTC (MJD 44244.0)
        gps_total_s = (mjd_tai - 44244.0) * 86400.0 - 19.0
        gps_week = int(gps_total_s // 604800.0)
        gps_sow = float(gps_total_s % 604800.0)

        return {
            "mjd_utc": mjd_utc,
            "mjd_tai": mjd_tai,
            "mjd_tdb": mjd_tdb,
            "tai_minus_utc_s": delta_at,
            "unix_utc": unix_utc,
            "trino_hour_partition": trino_hour_partition,
            "gps_week": gps_week,
            "gps_sow": gps_sow,
        }

    @staticmethod
    def guppi_raw_block_mjd(header: dict[str, Any]) -> float:
        """Exact UTC MJD of first sample in a GUPPI .raw block from packet index telemetry."""
        if int(header.get("STTVALID", 0)) != 1:
            raise ValueError("HOLD:guppi_header_sttvalid_zero")
        stt_imjd = int(header["STT_IMJD"])
        stt_smjd = int(header["STT_SMJD"])
        stt_offs = float(header.get("STT_OFFS", 0.0))
        pktidx = int(header["PKTIDX"])
        piperblk = int(header["PIPERBLK"])
        blocsize = int(header["BLOCSIZE"])
        obsnchan = int(header["OBSNCHAN"])
        npol = int(header["NPOL"])
        nbits = int(header.get("NBITS", 8))
        tbin = float(header["TBIN"])

        bytes_per_step = obsnchan * npol * (nbits // 8)
        nt_block = blocsize // bytes_per_step
        t_offset_s = (pktidx / float(piperblk)) * nt_block * tbin
        return float(stt_imjd) + (float(stt_smjd) + stt_offs + t_offset_s) / 86400.0
