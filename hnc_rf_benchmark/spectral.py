"""Native SIGPROC .fil, HDF5 .h5, and GUPPI .raw reader + vectorized ABACAD candidate finder."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .gates import C0
from .ingestors import ObservatorySpec

GUPPI_COARSE_BW_MHZ = 2.9296875


@dataclass(frozen=True)
class FilterbankHeader:
    filepath: Path
    header_bytes: int
    tstart: float
    tsamp: float
    fch1: float
    foff: float
    nchans: int
    nifs: int
    nbits: int
    nints: int
    source_name: str
    src_raj_deg: float | None
    src_dej_deg: float | None
    telescope_id: int
    is_hdf5: bool = False


def _sigproc_dms_to_deg(val: float, is_ra: bool) -> float:
    sign = -1.0 if val < 0 else 1.0
    aval = abs(val)
    dd = int(aval // 10000.0)
    mm = int((aval - dd * 10000.0) // 100.0)
    ss = aval - dd * 10000.0 - mm * 100.0
    deg = sign * (dd + mm / 60.0 + ss / 3600.0)
    return deg * 15.0 if is_ra else deg


def read_sigproc_header(filepath: Path) -> FilterbankHeader:
    """Parse SIGPROC .fil or Breakthrough Listen .h5 header cleanly with zero heavy dependencies."""
    if filepath.suffix.lower() in (".h5", ".hdf5"):
        import h5py

        with h5py.File(str(filepath), "r") as hf:
            data = hf["data"]
            attrs = dict(data.attrs)
            nints, nifs, nchans = int(data.shape[0]), int(data.shape[1]), int(data.shape[2])
            src_raj = attrs.get("src_raj")
            src_dej = attrs.get("src_dej")
            return FilterbankHeader(
                filepath=filepath,
                header_bytes=0,
                tstart=float(attrs["tstart"]),
                tsamp=float(attrs["tsamp"]),
                fch1=float(attrs["fch1"]),
                foff=float(attrs["foff"]),
                nchans=nchans,
                nifs=nifs,
                nbits=int(attrs.get("nbits", 32)),
                nints=nints,
                source_name=str(attrs.get("source_name", "")),
                src_raj_deg=_sigproc_dms_to_deg(float(src_raj), True) if src_raj is not None else None,
                src_dej_deg=_sigproc_dms_to_deg(float(src_dej), False) if src_dej is not None else None,
                telescope_id=int(attrs.get("telescope_id", 6)),
                is_hdf5=True,
            )

    str_keys = {"rawdatafile", "source_name"}
    int_keys = {
        "telescope_id",
        "machine_id",
        "data_type",
        "barycentric",
        "pulsarcentric",
        "nbits",
        "nsamples",
        "nchans",
        "nifs",
        "ibeam",
        "nbeams",
    }
    dbl_keys = {
        "az_start",
        "za_start",
        "src_raj",
        "src_dej",
        "tstart",
        "tsamp",
        "fch1",
        "foff",
        "refdm",
        "period",
        "foff_orig",
    }

    meta: dict[str, Any] = {}
    with filepath.open("rb") as fh:
        raw_len = fh.read(4)
        if len(raw_len) < 4:
            raise ValueError(f"HOLD:corrupt_sigproc_header:{filepath.name}")
        klen = struct.unpack("<i", raw_len)[0]
        if klen <= 0 or klen > 64 or fh.read(klen) != b"HEADER_START":
            raise ValueError(f"HOLD:missing_sigproc_HEADER_START:{filepath.name}")

        while True:
            raw_len = fh.read(4)
            if len(raw_len) < 4:
                raise ValueError(f"HOLD:truncated_sigproc_header:{filepath.name}")
            klen = struct.unpack("<i", raw_len)[0]
            if klen <= 0 or klen > 128:
                raise ValueError(f"HOLD:invalid_sigproc_key_len:{klen}")
            key = fh.read(klen).decode("ascii", errors="replace")
            if key == "HEADER_END":
                header_bytes = fh.tell()
                break
            if key in str_keys:
                vlen = struct.unpack("<i", fh.read(4))[0]
                meta[key] = fh.read(vlen).decode("ascii", errors="replace")
            elif key in int_keys:
                meta[key] = struct.unpack("<i", fh.read(4))[0]
            elif key in dbl_keys:
                meta[key] = struct.unpack("<d", fh.read(8))[0]
            elif key == "HEADER_START":
                continue
            else:
                # Unknown SIGPROC key: abort fail-closed rather than misaligning header pointer
                raise ValueError(f"HOLD:unknown_sigproc_header_key:{key}")

    nchans = int(meta["nchans"])
    nifs = int(meta.get("nifs", 1))
    nbits = int(meta.get("nbits", 32))
    bytes_per_dump = max(1, (nchans * nifs * nbits) // 8)
    data_bytes = max(0, filepath.stat().st_size - header_bytes)
    nints = data_bytes // bytes_per_dump

    src_raj = meta.get("src_raj")
    src_dej = meta.get("src_dej")
    return FilterbankHeader(
        filepath=filepath,
        header_bytes=header_bytes,
        tstart=float(meta["tstart"]),
        tsamp=float(meta["tsamp"]),
        fch1=float(meta["fch1"]),
        foff=float(meta["foff"]),
        nchans=nchans,
        nifs=nifs,
        nbits=nbits,
        nints=nints,
        source_name=str(meta.get("source_name", "")),
        src_raj_deg=_sigproc_dms_to_deg(float(src_raj), True) if src_raj is not None else None,
        src_dej_deg=_sigproc_dms_to_deg(float(src_dej), False) if src_dej is not None else None,
        telescope_id=int(meta.get("telescope_id", 6)),
        is_hdf5=False,
    )


def _read_spectrogram_chunk(
    hdr: FilterbankHeader, start_chan: int = 0, n_chan: int | None = None
) -> NDArray[np.float32]:
    """Read Stokes-I spectrogram slice of shape (nints, n_chan) as float32."""
    count_c = hdr.nchans if n_chan is None else min(n_chan, hdr.nchans - start_chan)
    if hdr.is_hdf5:
        import h5py

        with h5py.File(str(hdr.filepath), "r") as hf:
            arr = np.asarray(hf["data"][:, 0, start_chan : start_chan + count_c], dtype=np.float32)
            return arr

    dtype: Any = np.float32 if hdr.nbits == 32 else (np.uint16 if hdr.nbits == 16 else np.uint8)
    mm: Any = np.memmap(
        hdr.filepath,
        dtype=dtype,
        mode="r",
        offset=hdr.header_bytes,
        shape=(hdr.nints, hdr.nifs, hdr.nchans),
    )
    try:
        out: NDArray[np.float32] = np.array(
            mm[:, 0, start_chan : start_chan + count_c], dtype=np.float32, copy=True
        )
    finally:
        mmap_obj = getattr(mm, "_mmap", None)
        if mmap_obj is not None:
            mmap_obj.close()
        del mm
    return out


def extract_coarse_fine_spectrum(
    hdr: FilterbankHeader,
    *,
    max_coarse_channels: int = 512,
    target_fpc: int = 1024,
) -> tuple[NDArray[np.float64], float]:
    """Extract time-averaged 2D (n_coarse, n_fpc) GUPPI PFB spectrum and fine bin width in MHz."""
    df_mhz = abs(hdr.foff)
    raw_fpc = max(8, int(round(GUPPI_COARSE_BW_MHZ / df_mhz)))
    if hdr.nchans < raw_fpc * 2:
        raw_fpc = min(target_fpc, max(8, hdr.nchans // 4))
    n_coarse_total = hdr.nchans // raw_fpc
    n_coarse = min(n_coarse_total, max_coarse_channels)

    # Stream time-averaged spectrum across coarse channels so large 0000 files stay low-RAM
    if raw_fpc > target_fpc and raw_fpc % target_fpc == 0:
        bin_factor = raw_fpc // target_fpc
        out_fpc = target_fpc
    else:
        bin_factor = 1
        out_fpc = raw_fpc

    spec_2d: NDArray[np.float64] = np.zeros((n_coarse, out_fpc), dtype=np.float64)
    block_c = max(1, min(8, n_coarse))
    for c0 in range(0, n_coarse, block_c):
        c1 = min(n_coarse, c0 + block_c)
        ch_start = c0 * raw_fpc
        ch_len = (c1 - c0) * raw_fpc
        slab = _read_spectrogram_chunk(hdr, ch_start, ch_len)
        mean_1d = np.mean(slab, axis=0, dtype=np.float64)
        reshaped = mean_1d.reshape(c1 - c0, out_fpc, bin_factor).mean(axis=2)
        spec_2d[c0:c1, :] = reshaped

    return spec_2d, df_mhz * float(bin_factor)


def compute_earth_los_drift_corr_hz_s(
    mjd_utc: float, obs: ObservatorySpec, target_ra_deg: float, target_dec_deg: float, f_obs_hz: float
) -> float:
    """Compute topocentric-to-barycentric frequency drift correction (Hz/s) from Earth spin + orbit."""
    omega_earth = 7.2921150e-5
    r_earth = 6_378_137.0 + obs.alt_m
    lat_r = math.radians(obs.lat_deg)
    lon_r = math.radians(obs.lon_deg)

    # Local Sidereal Time (rad)
    jd = mjd_utc + 2400000.5
    d = jd - 2451545.0
    gmst_rad = math.radians((280.46061837 + 360.98564736629 * d) % 360.0)
    lst = gmst_rad + lon_r

    ra_r = math.radians(target_ra_deg)
    dec_r = math.radians(target_dec_deg)
    ha = lst - ra_r

    # Diurnal centripetal acceleration projected along LOS
    a_rot_los = -(omega_earth**2) * r_earth * math.cos(lat_r) * math.cos(dec_r) * math.cos(ha)

    # Heliocentric orbital acceleration projected along LOS
    a_orb_mag = 0.00593  # GM_sun / AU^2 (m/s^2)
    l_sun = math.radians((280.460 + 0.9856474 * d) % 360.0)
    eps = math.radians(23.439)
    sun_hat = np.array(
        [math.cos(l_sun), math.cos(eps) * math.sin(l_sun), math.sin(eps) * math.sin(l_sun)],
        dtype=np.float64,
    )
    tgt_hat = np.array(
        [math.cos(dec_r) * math.cos(ra_r), math.cos(dec_r) * math.sin(ra_r), math.sin(dec_r)],
        dtype=np.float64,
    )
    a_orb_los = a_orb_mag * float(np.dot(sun_hat, tgt_hat))

    return ((a_rot_los + a_orb_los) / C0) * f_obs_hz


@dataclass(frozen=True)
class NarrowbandCandidate:
    freq_hz: float
    drift_topo_hz_s: float
    df_chan_hz: float
    t_obs_s: float
    snr_on_scans: tuple[float, ...]
    snr_off_cone_hits: tuple[float, ...]
    snr_off_raw_strip_max: float
    coarse_channel_idx: int


def _normalize_slab_z(slab: NDArray[np.float32]) -> NDArray[np.float32]:
    """Per-coarse-channel DC-notched, PFB-flattened, median/MAD Z-score spectrogram."""
    arr = slab.astype(np.float32, copy=True)
    nt, nf = arr.shape
    dc = nf // 2
    if dc >= 2 and dc + 2 < nf:
        arr[:, dc - 1 : dc + 2] = 0.5 * (arr[:, dc - 2 : dc - 1] + arr[:, dc + 2 : dc + 3])
    med = np.median(arr, axis=1, keepdims=True)
    mad = 1.4826 * np.median(np.abs(arr - med), axis=1, keepdims=True) + np.float32(1e-6)
    return (arr - med) / mad


def _dedrift_integrate_strip(
    z_slab: NDArray[np.float32],
    chan_idx: int,
    drift_bins_per_step: float,
) -> float:
    """Integrate raw unthresholded Z-score spectrogram along a linear drift track."""
    nt, nf = z_slab.shape
    t_idx = np.arange(nt, dtype=np.float64)
    ch_track = np.rint(chan_idx + drift_bins_per_step * t_idx).astype(np.int64)
    valid = (ch_track >= 0) & (ch_track < nf)
    if not np.any(valid):
        return 0.0
    vals = z_slab[np.nonzero(valid)[0], ch_track[valid]]
    return float(np.sum(vals) / math.sqrt(float(len(vals))))


def find_abacad_candidates(
    on_headers: list[FilterbankHeader],
    off_headers: list[FilterbankHeader],
    *,
    min_on_snr: float = 25.0,
    max_drift_hz_s: float = 50.0,
    max_coarse_channels: int = 256,
    max_candidates: int = 32,
) -> list[NarrowbandCandidate]:
    """Vectorized de-drifted ABACAD narrowband hit finder with raw OFF-strip blc1 guard."""
    if len(on_headers) < 3:
        return []
    h0 = on_headers[0]
    df_hz = abs(h0.foff) * 1.0e6
    tsamp = h0.tsamp
    t_obs_s = float(h0.nints) * tsamp
    if t_obs_s <= 0.0 or df_hz <= 0.0:
        return []

    raw_fpc = max(16, int(round(GUPPI_COARSE_BW_MHZ / abs(h0.foff))))
    if h0.nchans < raw_fpc:
        raw_fpc = h0.nchans
    n_coarse = min(h0.nchans // raw_fpc, max_coarse_channels)

    # Cap total channel shift across the scan for fast vectorized roll search
    max_bin_shift = min(64, max(2, int(round(max_drift_hz_s * t_obs_s / df_hz))))
    # Keep drift grid resolution equal to 1 fine bin per scan
    shifts: NDArray[np.int64] = np.arange(-max_bin_shift, max_bin_shift + 1, dtype=np.int64)
    if len(shifts) > 65:
        shifts = np.linspace(-max_bin_shift, max_bin_shift, 65, dtype=np.int64)

    candidates: list[NarrowbandCandidate] = []
    t_on_s = [(h.tstart - h0.tstart) * 86400.0 for h in on_headers[:3]]
    t_off_s = [(h.tstart - h0.tstart) * 86400.0 for h in off_headers[:3]]
    sign_foff = 1.0 if h0.foff > 0 else -1.0

    for c_idx in range(n_coarse):
        ch0 = c_idx * raw_fpc
        if raw_fpc > 8192:
            # For ultra-fine 0000 scans, scan in 4096-bin sub-windows for bounded RAM
            step_w = 4096
            sub_ranges = [(ch0 + k, min(step_w, raw_fpc - k)) for k in range(0, raw_fpc, step_w)]
        else:
            sub_ranges = [(ch0, raw_fpc)]

        for sub_start, sub_len in sub_ranges:
            z_a1 = _normalize_slab_z(_read_spectrogram_chunk(on_headers[0], sub_start, sub_len))
            nt, nf = z_a1.shape
            if nt < 4:
                continue
            sqrt_nt = math.sqrt(float(nt))
            best_snr = np.full(nf, -1e9, dtype=np.float32)
            best_shift = np.zeros(nf, dtype=np.int64)
            t_frac = np.arange(nt, dtype=np.float64) / max(1.0, float(nt - 1))

            for sh in shifts:
                col_offsets = np.rint(float(sh) * t_frac).astype(np.int64)
                acc = np.zeros(nf, dtype=np.float32)
                for ti in range(nt):
                    off = int(col_offsets[ti])
                    if off == 0:
                        acc += z_a1[ti]
                    elif off > 0:
                        acc[: nf - off] += z_a1[ti, off:]
                    else:
                        acc[-off:] += z_a1[ti, : nf + off]
                snr_line = acc / np.float32(sqrt_nt)
                better = snr_line > best_snr
                best_snr[better] = snr_line[better]
                best_shift[better] = sh

            hit_bins = np.where(best_snr > min_on_snr)[0]
            if len(hit_bins) == 0:
                continue

            # Keep local peaks only (avoid duplicate adjacent bins for same signal)
            order = hit_bins[np.argsort(-best_snr[hit_bins])]
            picked: list[int] = []
            for b in order:
                bi = int(b)
                if all(abs(bi - p) > 4 for p in picked):
                    picked.append(bi)
                if len(picked) >= 4:
                    break

            z_on_rest = [
                _normalize_slab_z(_read_spectrogram_chunk(h, sub_start, sub_len))
                for h in on_headers[1:3]
            ]
            z_offs = [
                _normalize_slab_z(_read_spectrogram_chunk(h, sub_start, sub_len))
                for h in off_headers[:3]
            ]

            for bi in picked:
                sh = int(best_shift[bi])
                drift_bins_per_s = float(sh) / max(t_obs_s, 1.0)
                drift_hz_s = sign_foff * drift_bins_per_s * df_hz
                drift_bins_per_step = drift_bins_per_s * tsamp
                f_hz = (h0.fch1 + h0.foff * float(sub_start + bi)) * 1.0e6

                snr_on = [float(best_snr[bi])]
                for idx_on, z_other in enumerate(z_on_rest):
                    dt_scan = t_on_s[idx_on + 1]
                    proj_b = int(round(bi + drift_bins_per_s * dt_scan))
                    # Drift-cone search ±3 bins around projected position
                    best_other = -1e9
                    for db in range(-3, 4):
                        val = _dedrift_integrate_strip(z_other, proj_b + db, drift_bins_per_step)
                        best_other = max(best_other, val)
                    snr_on.append(best_other)

                snr_off_hits: list[float] = []
                raw_strip_max = 0.0
                for idx_off, z_off in enumerate(z_offs):
                    dt_scan = t_off_s[idx_off]
                    proj_b = int(round(bi + drift_bins_per_s * dt_scan))
                    best_drift_off = -1e9
                    best_zero_off = -1e9
                    for db in range(-3, 4):
                        best_drift_off = max(
                            best_drift_off,
                            _dedrift_integrate_strip(z_off, proj_b + db, drift_bins_per_step),
                        )
                        best_zero_off = max(
                            best_zero_off, _dedrift_integrate_strip(z_off, bi + db, 0.0)
                        )
                    off_peak = max(best_drift_off, best_zero_off)
                    raw_strip_max = max(raw_strip_max, off_peak)
                    if off_peak >= 10.0:
                        snr_off_hits.append(off_peak)

                candidates.append(
                    NarrowbandCandidate(
                        freq_hz=f_hz,
                        drift_topo_hz_s=drift_hz_s,
                        df_chan_hz=df_hz,
                        t_obs_s=t_obs_s,
                        snr_on_scans=tuple(round(x, 3) for x in snr_on),
                        snr_off_cone_hits=tuple(round(x, 3) for x in snr_off_hits),
                        snr_off_raw_strip_max=round(raw_strip_max, 3),
                        coarse_channel_idx=c_idx,
                    )
                )
                if len(candidates) >= max_candidates:
                    return candidates

    return candidates


@dataclass(frozen=True)
class PrimaryOnHit:
    coarse_idx: int
    sub_start: int
    sub_len: int
    bin_in_sub: int
    shift_bins: int
    freq_hz: float
    drift_topo_hz_s: float
    df_chan_hz: float
    t_obs_s: float
    tstart_mjd: float
    snr_a1: float
    nifs: int
    src_raj_deg: float | None
    src_dej_deg: float | None


def scan_primary_on_file(
    hdr: FilterbankHeader,
    *,
    min_on_snr: float = 25.0,
    max_drift_hz_s: float = 50.0,
    max_coarse_channels: int = 512,
    max_candidates: int = 32,
) -> list[PrimaryOnHit]:
    """Stream primary ON scan one coarse channel at a time to locate >min_on_snr drift tracks."""
    df_hz = abs(hdr.foff) * 1.0e6
    tsamp = hdr.tsamp
    t_obs_s = float(hdr.nints) * tsamp
    if t_obs_s <= 0.0 or df_hz <= 0.0:
        return []

    raw_fpc = max(16, int(round(GUPPI_COARSE_BW_MHZ / abs(hdr.foff))))
    if hdr.nchans < raw_fpc:
        raw_fpc = hdr.nchans
    n_coarse = min(hdr.nchans // raw_fpc, max_coarse_channels)

    max_bin_shift = min(64, max(2, int(round(max_drift_hz_s * t_obs_s / df_hz))))
    shifts: NDArray[np.int64] = np.arange(-max_bin_shift, max_bin_shift + 1, dtype=np.int64)
    if len(shifts) > 65:
        shifts = np.linspace(-max_bin_shift, max_bin_shift, 65, dtype=np.int64)

    sign_foff = 1.0 if hdr.foff > 0 else -1.0
    hits: list[PrimaryOnHit] = []

    for c_idx in range(n_coarse):
        ch0 = c_idx * raw_fpc
        if raw_fpc > 8192:
            step_w = 4096
            sub_ranges = [(ch0 + k, min(step_w, raw_fpc - k)) for k in range(0, raw_fpc, step_w)]
        else:
            sub_ranges = [(ch0, raw_fpc)]

        for sub_start, sub_len in sub_ranges:
            z_a1 = _normalize_slab_z(_read_spectrogram_chunk(hdr, sub_start, sub_len))
            nt, nf = z_a1.shape
            if nt < 4:
                continue
            sqrt_nt = math.sqrt(float(nt))
            best_snr = np.full(nf, -1e9, dtype=np.float32)
            best_shift = np.zeros(nf, dtype=np.int64)
            t_frac = np.arange(nt, dtype=np.float64) / max(1.0, float(nt - 1))

            for sh in shifts:
                col_offsets = np.rint(float(sh) * t_frac).astype(np.int64)
                acc = np.zeros(nf, dtype=np.float32)
                for ti in range(nt):
                    off = int(col_offsets[ti])
                    if off == 0:
                        acc += z_a1[ti]
                    elif off > 0:
                        acc[: nf - off] += z_a1[ti, off:]
                    else:
                        acc[-off:] += z_a1[ti, : nf + off]
                snr_line = acc / np.float32(sqrt_nt)
                better = snr_line > best_snr
                best_snr[better] = snr_line[better]
                best_shift[better] = sh

            hit_bins = np.where(best_snr > min_on_snr)[0]
            if len(hit_bins) == 0:
                continue

            order = hit_bins[np.argsort(-best_snr[hit_bins])]
            picked: list[int] = []
            for b in order:
                bi = int(b)
                if all(abs(bi - p) > 4 for p in picked):
                    picked.append(bi)
                if len(picked) >= 4:
                    break

            for bi in picked:
                sh = int(best_shift[bi])
                drift_bins_per_s = float(sh) / max(t_obs_s, 1.0)
                drift_hz_s = sign_foff * drift_bins_per_s * df_hz
                f_hz = (hdr.fch1 + hdr.foff * float(sub_start + bi)) * 1.0e6
                hits.append(
                    PrimaryOnHit(
                        coarse_idx=c_idx,
                        sub_start=sub_start,
                        sub_len=sub_len,
                        bin_in_sub=bi,
                        shift_bins=sh,
                        freq_hz=f_hz,
                        drift_topo_hz_s=drift_hz_s,
                        df_chan_hz=df_hz,
                        t_obs_s=t_obs_s,
                        tstart_mjd=hdr.tstart,
                        snr_a1=float(best_snr[bi]),
                        nifs=hdr.nifs,
                        src_raj_deg=hdr.src_raj_deg,
                        src_dej_deg=hdr.src_dej_deg,
                    )
                )
                if len(hits) >= max_candidates:
                    return hits

    return hits


def score_hits_in_followup_file(
    hdr: FilterbankHeader,
    hits: list[PrimaryOnHit],
    *,
    is_on_scan: bool,
) -> list[tuple[float, float]]:
    """Score projected drift-cone SNR (and zero-drift OFF strip when OFF) reading only hit sub-windows."""
    if not hits:
        return []
    # Group hits by (sub_start, sub_len) so each slab is read once and released immediately
    slab_cache: dict[tuple[int, int], NDArray[np.float32]] = {}
    results: list[tuple[float, float]] = [(0.0, 0.0)] * len(hits)
    groups: dict[tuple[int, int], list[int]] = {}
    for idx, hit in enumerate(hits):
        groups.setdefault((hit.sub_start, hit.sub_len), []).append(idx)

    for key, idxs in groups.items():
        sub_start, sub_len = key
        slab = _read_spectrogram_chunk(hdr, sub_start, sub_len)
        z_slab = _normalize_slab_z(slab)
        del slab
        slab_cache[key] = z_slab

        for idx in idxs:
            hit = hits[idx]
            dt_scan = (hdr.tstart - hit.tstart_mjd) * 86400.0
            drift_bins_per_s = float(hit.shift_bins) / max(hit.t_obs_s, 1.0)
            drift_bins_per_step = drift_bins_per_s * hdr.tsamp
            proj_b = int(round(hit.bin_in_sub + drift_bins_per_s * dt_scan))

            best_cone = -1e9
            best_zero = -1e9
            for db in range(-3, 4):
                best_cone = max(
                    best_cone,
                    _dedrift_integrate_strip(z_slab, proj_b + db, drift_bins_per_step),
                )
                if not is_on_scan:
                    best_zero = max(
                        best_zero,
                        _dedrift_integrate_strip(z_slab, hit.bin_in_sub + db, 0.0),
                    )
            off_peak = best_cone if is_on_scan else max(best_cone, best_zero)
            results[idx] = (float(best_cone), float(off_peak))

        del slab_cache[key]
        del z_slab

    return results


def read_guppi_raw_first_header(filepath: Path) -> dict[str, Any]:
    """Read first 80-byte FITS-card ASCII header block of a GUPPI .raw baseband IQ file."""
    header: dict[str, Any] = {}
    with filepath.open("rb") as fh:
        while True:
            card = fh.read(80)
            if len(card) < 80:
                break
            text = card.decode("ascii", errors="ignore")
            if text.startswith("END"):
                break
            if "=" not in text:
                continue
            key, rest = text.split("=", 1)
            key = key.strip()
            val_s = rest.split("/", 1)[0].strip()
            if val_s.startswith("'") and val_s.endswith("'"):
                header[key] = val_s.strip("'").strip()
            else:
                try:
                    header[key] = int(val_s) if "." not in val_s and "E" not in val_s.upper() else float(val_s)
                except ValueError:
                    header[key] = val_s
    return header


__all__ = [
    "FilterbankHeader",
    "GUPPI_COARSE_BW_MHZ",
    "NarrowbandCandidate",
    "PrimaryOnHit",
    "compute_earth_los_drift_corr_hz_s",
    "extract_coarse_fine_spectrum",
    "find_abacad_candidates",
    "read_guppi_raw_first_header",
    "read_sigproc_header",
    "scan_primary_on_file",
    "score_hits_in_followup_file",
]
