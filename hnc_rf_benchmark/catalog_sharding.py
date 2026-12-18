"""Breakthrough Listen C/X-band catalog discovery, deterministic sharding, and Isambard Slurm worker."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .ingestors import (
    BreakthroughListenClient,
    OrbitalCatalogClient,
    SpaceWeatherAndGNSSParser,
    mjd_window_to_iso_dates,
    resolve_observatory,
)
from .pipeline import HncDwcArchivalBenchmarkPipeline
from .provenance import (
    GateVerdict,
    ProvenanceEnvelope,
    TruthStatus,
    mjd_to_datetime_utc,
)
from .spectral import (
    NarrowbandCandidate,
    compute_earth_los_drift_corr_hz_s,
    extract_coarse_fine_spectrum,
    read_sigproc_header,
    scan_primary_on_file,
    score_hits_in_followup_file,
)

MANIFEST_SCHEMA = "hnc-rf-cx-survey.manifest.v1"


def _utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _classify_product(url_or_name: str) -> str:
    low = url_or_name.lower()
    if ".0000." in low:
        return "0000"
    if ".0001." in low:
        return "0001"
    if ".0002." in low:
        return "0002"
    if low.endswith(".raw"):
        return "raw"
    return "other"


def _classify_band(center_freq_mhz: float) -> str:
    if 3900.0 <= center_freq_mhz < 8000.0:
        return "C"
    if 8000.0 <= center_freq_mhz <= 11200.0:
        return "X"
    return "other"


def _reconstruct_abacad_cadences(
    rows: list[dict[str, Any]], *, product_filter: str
) -> list[dict[str, Any]]:
    """Cluster raw Breakthrough Listen files into deterministic ABACAD ON/OFF cadences."""
    filtered: list[dict[str, Any]] = []
    for row in rows:
        url = str(row.get("url") or "")
        if not url:
            continue
        prod = _classify_product(url)
        if product_filter != "all" and prod != product_filter:
            continue
        c_freq = float(row.get("center_freq") or 0.0)
        band = _classify_band(c_freq)
        if band == "other":
            continue
        filtered.append({**row, "_prod": prod, "_band": band, "_cfreq": c_freq})

    # Partition by (telescope, band, product, 10-MHz center-freq channel) to keep matching GUPPI nodes together
    buckets: dict[tuple[str, str, str, int], list[dict[str, Any]]] = {}
    for r in filtered:
        tel = str(r.get("telescope") or "GBT").strip().upper()
        f_bucket = int(round(float(r["_cfreq"]) / 10.0))
        buckets.setdefault((tel, str(r["_band"]), str(r["_prod"]), f_bucket), []).append(r)

    cadences: list[dict[str, Any]] = []
    # 20-minute continuity window groups consecutive 5-min ON/OFF scans into ABACAD sessions
    max_gap_days = 20.0 / 1440.0

    def flush_session(
        sess: list[dict[str, Any]],
        tel_key: str,
        band_key: str,
        prod_key: str,
        fb_key: int,
    ) -> None:
        if not sess:
            return
        # Partition long runs into bounded <=6-scan ABACAD blocks without recursion
        chunks = [sess[k : k + 6] for k in range(0, len(sess), 6)] if len(sess) > 6 else [sess]
        for chunk in chunks:
            counts: dict[str, int] = {}
            for s in chunk:
                t = str(s.get("target") or "").strip()
                counts[t] = counts.get(t, 0) + 1
            primary_target = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
            on_rows = [s for s in chunk if str(s.get("target") or "").strip() == primary_target]
            first_on = on_rows[0] if on_rows else chunk[0]
            mjd_min = min(float(s.get("mjd") or 0.0) for s in chunk)
            cad_url = next(
                (str(s.get("cadence_url") or "") for s in chunk if s.get("cadence_url")), ""
            )
            key = (
                cad_url
                or f"session:{tel_key}:{band_key}:{prod_key}:{fb_key}:{primary_target}:{mjd_min:.4f}"
            )
            cadences.append(
                {
                    "cadence_key": key,
                    "cadence_url": cad_url,
                    "target": primary_target,
                    "telescope": tel_key,
                    "band": band_key,
                    "product": prod_key,
                    "mjd_min": mjd_min,
                    "center_freq_mhz": float(first_on["_cfreq"]),
                    "ra_deg": float(first_on.get("ra") or 0.0),
                    "decl_deg": float(first_on.get("decl") or 0.0),
                    "on_count": len(on_rows),
                    "off_count": len(chunk) - len(on_rows),
                    "seed_files": [
                        {
                            "url": str(s.get("url") or ""),
                            "md5sum": str(s.get("md5sum") or ""),
                            "mjd": float(s.get("mjd") or 0.0),
                            "size": int(s.get("size") or 0),
                            "target": str(s.get("target") or ""),
                            "quality": str(s.get("quality") or ""),
                            "center_freq": float(s["_cfreq"]),
                            "ra": float(s.get("ra") or 0.0),
                            "decl": float(s.get("decl") or 0.0),
                        }
                        for s in chunk
                    ],
                }
            )

    for (tel, band, prod, f_bucket), items in buckets.items():
        items.sort(key=lambda x: float(x.get("mjd") or 0.0))
        session: list[dict[str, Any]] = []

        for item in items:
            if not session:
                session = [item]
                continue
            gap = float(item.get("mjd") or 0.0) - float(session[-1].get("mjd") or 0.0)
            if gap <= max_gap_days and len(session) < 12:
                session.append(item)
            else:
                flush_session(session, tel, band, prod, f_bucket)
                session = [item]
        flush_session(session, tel, band, prod, f_bucket)

    # Prefer full ABACAD cadences (>=3 ON scans) first, then chronological
    cadences.sort(
        key=lambda c: (0 if int(c.get("on_count", 0)) >= 3 else 1, float(c["mjd_min"]), str(c["cadence_key"]))
    )
    return cadences


def build_cx_catalog_manifest(
    *,
    output_manifest: Path,
    cache_dir: Path,
    shard_count: int = 64,
    product_filter: str = "0002",
    target_filter: str = "",
    freq_start_mhz: float = 3950.0,
    freq_end_mhz: float = 10700.0,
    mjd_start: float = 57388.0,
    mjd_end: float = 61405.0,
    cadence_only: bool = False,
    file_types: str | None = "filterbank",
    max_size: int | None = None,
    min_on_scans: int = 1,
    max_cadences: int | None = None,
) -> dict[str, Any]:
    """Query Breakthrough Listen C/X-band archive over plain HTTP and build deterministic shards."""
    client = BreakthroughListenClient(cache_dir=cache_dir)
    print(
        f"[discover] Querying Breakthrough Listen C/X-band ({freq_start_mhz}-{freq_end_mhz} MHz, "
        f"MJD {mjd_start}-{mjd_end}, target={target_filter!r}, product={product_filter}, "
        f"file_types={file_types}, max_size={max_size}, cadence={cadence_only})...",
        flush=True,
    )
    rows = client.query_cx_band_files_sharded(
        target=target_filter,
        freq_start_mhz=freq_start_mhz,
        freq_end_mhz=freq_end_mhz,
        mjd_start=mjd_start,
        mjd_end=mjd_end,
        cadence=cadence_only,
        file_types=file_types,
        max_size=max_size,
    )
    if max_size is not None:
        rows = [r for r in rows if int(r.get("size") or 0) <= max_size]
    print(f"[discover] Retrieved {len(rows)} raw catalog rows.", flush=True)

    cadences = _reconstruct_abacad_cadences(rows, product_filter=product_filter)
    if min_on_scans > 1:
        cadences = [c for c in cadences if int(c.get("on_count", 0)) >= min_on_scans]
    if max_cadences is not None and max_cadences > 0:
        cadences = cadences[:max_cadences]

    c_count = sum(1 for c in cadences if c["band"] == "C")
    x_count = sum(1 for c in cadences if c["band"] == "X")
    full_abacad = sum(1 for c in cadences if int(c.get("on_count", 0)) >= 3 and int(c.get("off_count", 0)) >= 1)
    eff_shards = max(1, min(shard_count, len(cadences))) if cadences else 1
    shards: list[dict[str, Any]] = [{"shard_index": i, "cadences": []} for i in range(eff_shards)]
    for idx, cad in enumerate(cadences):
        shards[idx % eff_shards]["cadences"].append(cad)

    for sh in shards:
        canonical = json.dumps(sh["cadences"], sort_keys=True, separators=(",", ":")).encode("utf-8")
        sh["cadence_count"] = len(sh["cadences"])
        sh["shard_sha256"] = hashlib.sha256(canonical).hexdigest()

    manifest: dict[str, Any] = {
        "schema_version": MANIFEST_SCHEMA,
        "created_at": _utc_now(),
        "query": {
            "target": target_filter,
            "freq_start_mhz": freq_start_mhz,
            "freq_end_mhz": freq_end_mhz,
            "mjd_start": mjd_start,
            "mjd_end": mjd_end,
            "product_filter": product_filter,
            "file_types": file_types,
            "max_size": max_size,
            "min_on_scans": min_on_scans,
        },
        "summary": {
            "raw_rows": len(rows),
            "total_cadences": len(cadences),
            "full_abacad_cadences": full_abacad,
            "c_band_cadences": c_count,
            "x_band_cadences": x_count,
            "shard_count": eff_shards,
        },
        "shards": shards,
    }
    output_manifest.parent.mkdir(parents=True, exist_ok=True)
    output_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"[discover] Wrote manifest {output_manifest} "
        f"(total={len(cadences)}, full_abacad={full_abacad}, C={c_count}, X={x_count}, shards={eff_shards}).",
        flush=True,
    )
    return manifest


def _resolve_space_weather_context(
    *,
    mjd_utc: float,
    f_obs_hz: float,
    target_ra_deg: float,
    target_dec_deg: float,
    telescope_name: str,
    cache_dir: Path,
) -> dict[str, Any]:
    """Fetch real archival GFZ Kp, NCEI GOES XRS, NCEI RSTN 1s SFU, and BKG/NCN 30S GNSS ROTI."""
    obs = resolve_observatory(telescope_name)
    dt = mjd_to_datetime_utc(mjd_utc)
    day_start = dt.strftime("%Y-%m-%dT00:00:00Z")
    day_end = dt.strftime("%Y-%m-%dT23:59:59Z")

    ctx: dict[str, Any] = {
        "dish_diameter_m": obs.dish_diameter_m,
        "t_sys_k": obs.t_sys_k,
        "solar_elongation_deg": SpaceWeatherAndGNSSParser.solar_elongation_deg(
            mjd_utc, target_ra_deg, target_dec_deg
        ),
        "space_weather_sources": {},
    }

    try:
        kp_val, kp_truth = SpaceWeatherAndGNSSParser.fetch_gfz_kp(
            day_start, day_end, definitive_only=True, cache_dir=cache_dir / "gfz"
        )
        ctx["kp_index"] = kp_val
        ctx["space_weather_sources"]["kp"] = f"gfz_potsdam:{kp_truth.value}"
    except Exception as exc:
        ctx["kp_index"] = None
        ctx["space_weather_sources"]["kp_error"] = str(exc)

    try:
        goes = SpaceWeatherAndGNSSParser.fetch_goes_xrs_for_mjd(mjd_utc, cache_dir)
        if goes is not None:
            ctx["goes_xrsb_w_m2"], ctx["goes_xrsb_flags"], src = goes
            ctx["space_weather_sources"]["goes"] = src
    except Exception as exc:
        ctx["space_weather_sources"]["goes_error"] = str(exc)

    try:
        rstn = SpaceWeatherAndGNSSParser.fetch_rstn_sfu_for_mjd(
            mjd_utc, f_obs_hz, cache_dir, preferred_stations=obs.rstn_preferred
        )
        if rstn is not None:
            ctx["solar_sfu_interp"], src = rstn
            ctx["space_weather_sources"]["rstn"] = src
        else:
            ctx["solar_sfu_interp"] = None
    except Exception as exc:
        ctx["solar_sfu_interp"] = None
        ctx["space_weather_sources"]["rstn_error"] = str(exc)

    try:
        roti = SpaceWeatherAndGNSSParser.fetch_gnss_roti_30s(mjd_utc, obs, cache_dir)
        if roti is not None:
            ctx["roti_tecu_min"], ctx["gnss_cycle_slip_screened"], ctx["rinex_cadence"], st = roti
            ctx["space_weather_sources"]["gnss"] = f"{st}:30S"
        else:
            ctx["roti_tecu_min"] = None
            ctx["gnss_cycle_slip_screened"] = False
            ctx["rinex_cadence"] = None
    except Exception as exc:
        ctx["roti_tecu_min"] = None
        ctx["gnss_cycle_slip_screened"] = False
        ctx["rinex_cadence"] = None
        ctx["space_weather_sources"]["gnss_error"] = str(exc)

    return ctx


def _evaluate_cadence(
    *,
    cad: dict[str, Any],
    bl_client: BreakthroughListenClient,
    orb_client: OrbitalCatalogClient,
    pipe: HncDwcArchivalBenchmarkPipeline,
    work_dir: Path,
    shared_cache: Path,
    max_file_bytes: int,
    keep_downloads: bool,
    record_diagnostics: bool,
    verify_all_files: bool = False,
) -> dict[str, Any]:
    cad_key = str(cad["cadence_key"])
    target_name = str(cad["target"])
    telescope = str(cad.get("telescope") or "GBT")
    obs_spec = resolve_observatory(telescope)
    mjd_ref = float(cad.get("mjd_min") or 0.0)
    ra_deg = float(cad.get("ra_deg") or 0.0)
    dec_deg = float(cad.get("decl_deg") or 0.0)
    c_freq_mhz = float(cad.get("center_freq_mhz") or 6000.0)
    prod = str(cad.get("product") or "0002")

    # Resolve full ABACAD cadence member files when cadence_url is present
    member_files: list[dict[str, Any]] = list(cad.get("seed_files", []))
    cad_url = str(cad.get("cadence_url") or "")
    if cad_url:
        try:
            resolved = bl_client.resolve_cadence(cad_url)
            filtered = [
                r
                for r in resolved
                if _classify_product(str(r.get("url") or "")) == prod
                and abs(float(r.get("center_freq") or c_freq_mhz) - c_freq_mhz) < 2500.0
            ]
            if filtered:
                member_files = filtered
        except Exception:
            pass

    member_files.sort(key=lambda r: float(r.get("mjd") or 0.0))
    on_meta = [
        r for r in member_files if str(r.get("target") or "").strip().upper() == target_name.strip().upper()
    ]
    off_meta = [
        r for r in member_files if str(r.get("target") or "").strip().upper() != target_name.strip().upper()
    ]

    summary: dict[str, Any] = {
        "cadence_key": cad_key,
        "target": target_name,
        "telescope": telescope,
        "band": cad.get("band"),
        "product": prod,
        "mjd_utc": mjd_ref,
        "on_files_found": len(on_meta),
        "off_files_found": len(off_meta),
        "verdict_counts": {},
        "candidates_evaluated": 0,
        "status": "ok",
    }

    if not on_meta:
        env = ProvenanceEnvelope(
            trace_id=f"{target_name}:{mjd_ref:.5f}:empty",
            source_uri=cad_url or cad_key,
            truth_status=TruthStatus.NO_DATA,
            mjd_utc=mjd_ref if mjd_ref > 54832.0 else 58832.0,
            blockers=("no_on_target_files_in_cadence",),
        )
        rec = pipe.evaluate(env, None, {})
        summary["verdict_counts"][f"{rec['terminal_verdict']}@{rec['terminal_gate']}"] = 1
        return summary

    selected_on = on_meta[:3]
    selected_off = off_meta[:3]
    primary_meta = selected_on[0]
    primary_md5 = str(primary_meta.get("md5sum") or "")
    primary_url = str(primary_meta.get("url") or "")

    def _download_one(meta_row: dict[str, Any]) -> Path:
        fsize = int(meta_row.get("size") or 0)
        if fsize > max_file_bytes:
            raise RuntimeError(f"HOLD:file_exceeds_sweep_byte_cap({fsize}>{max_file_bytes})")
        furl = str(meta_row.get("url") or "")
        fmd5 = str(meta_row.get("md5sum") or "")
        if not furl or not fmd5:
            raise RuntimeError("HOLD:missing_file_url_or_md5sum")
        return bl_client.download_verified(
            furl,
            fmd5,
            dest_dir=work_dir,
            expected_size_bytes=fsize,
        )

    try:
        oversized = [
            int(m.get("size") or 0)
            for m in (selected_on + selected_off)
            if int(m.get("size") or 0) > max_file_bytes
        ]
        if oversized:
            raise RuntimeError(
                f"HOLD:file_exceeds_sweep_byte_cap({max(oversized)}>{max_file_bytes})"
            )

        # Step A: One-file-at-a-time download -> MD5 verify -> stream A1 -> immediate unlink
        local_a1 = _download_one(primary_meta)
        try:
            h0 = read_sigproc_header(local_a1)
            spec_2d, df_fine_mhz = extract_coarse_fine_spectrum(h0)
            hits = scan_primary_on_file(h0)
            obs_mjd = h0.tstart if h0.tstart > 54832.0 else mjd_ref
            tgt_ra = h0.src_raj_deg if h0.src_raj_deg is not None else ra_deg
            tgt_dec = h0.src_dej_deg if h0.src_dej_deg is not None else dec_deg
            nifs_a1 = h0.nifs
        finally:
            if not keep_downloads:
                local_a1.unlink(missing_ok=True)

        # Step B: Fetch shared open space-weather + GNSS ROTI and archival orbital catalog once
        sw_ctx = _resolve_space_weather_context(
            mjd_utc=obs_mjd,
            f_obs_hz=c_freq_mhz * 1.0e6,
            target_ra_deg=tgt_ra,
            target_dec_deg=tgt_dec,
            telescope_name=telescope,
            cache_dir=shared_cache,
        )

        omm_records: list[dict[str, Any]] = []
        d_start, d_end = mjd_window_to_iso_dates(obs_mjd, pad_days=2.0)
        try:
            omm_records = orb_client.fetch_archival_omm_window(d_start, d_end)
        except Exception:
            omm_records = []

        # Step C: Smart short-circuit when A1 contains zero >25-sigma narrowband candidates
        if not hits and not verify_all_files:
            env = ProvenanceEnvelope(
                trace_id=f"{target_name}:{obs_mjd:.5f}:g0_scan_audit",
                source_uri=primary_url,
                truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
                mjd_utc=obs_mjd,
                expected_md5=primary_md5,
                computed_md5=primary_md5,
            )
            g0_ctx = {
                "mode": "ABACAD",
                "snr_on_scans": [0.0, 0.0, 0.0] if len(selected_on) >= 3 else [0.0] * len(selected_on),
                "snr_off_cone_hits": [],
                "snr_off_raw_strip_max": 0.0,
                "f_obs_hz": c_freq_mhz * 1.0e6,
                **sw_ctx,
            }
            rec = pipe.evaluate(
                env,
                spec_2d,
                g0_ctx,
                df_fine_mhz=df_fine_mhz,
                record_downstream_diagnostics=record_diagnostics,
            )
            key = f"{rec['terminal_verdict']}@{rec['terminal_gate']}"
            summary["verdict_counts"][key] = summary["verdict_counts"].get(key, 0) + 1
            summary["note"] = "no_on_candidates_above_25sigma"
            return summary

        # Step D: Stream follow-up ON (A2, A3) and OFF (B, C, D) scans one file at a time
        snr_on_by_hit: list[list[float]] = [[h.snr_a1] for h in hits]
        snr_off_hits_by_hit: list[list[float]] = [[] for _ in hits]
        raw_strip_max_by_hit: list[float] = [0.0 for _ in hits]

        for on_row in selected_on[1:3]:
            local_p = _download_one(on_row)
            try:
                hdr_on = read_sigproc_header(local_p)
                scored = score_hits_in_followup_file(hdr_on, hits, is_on_scan=True)
                for idx_h, (cone_snr, _) in enumerate(scored):
                    snr_on_by_hit[idx_h].append(cone_snr)
            finally:
                if not keep_downloads:
                    local_p.unlink(missing_ok=True)

        for off_row in selected_off[:3]:
            local_p = _download_one(off_row)
            try:
                hdr_off = read_sigproc_header(local_p)
                scored = score_hits_in_followup_file(hdr_off, hits, is_on_scan=False)
                for idx_h, (_, off_peak) in enumerate(scored):
                    raw_strip_max_by_hit[idx_h] = max(raw_strip_max_by_hit[idx_h], off_peak)
                    if off_peak >= 10.0:
                        snr_off_hits_by_hit[idx_h].append(off_peak)
            finally:
                if not keep_downloads:
                    local_p.unlink(missing_ok=True)

        if not hits:
            env = ProvenanceEnvelope(
                trace_id=f"{target_name}:{obs_mjd:.5f}:g0_scan_audit",
                source_uri=primary_url,
                truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
                mjd_utc=obs_mjd,
                expected_md5=primary_md5,
                computed_md5=primary_md5,
            )
            g0_ctx = {
                "mode": "ABACAD",
                "snr_on_scans": [0.0] * len(selected_on),
                "snr_off_cone_hits": [],
                "snr_off_raw_strip_max": 0.0,
                "f_obs_hz": c_freq_mhz * 1.0e6,
                **sw_ctx,
            }
            rec = pipe.evaluate(
                env,
                spec_2d,
                g0_ctx,
                df_fine_mhz=df_fine_mhz,
                record_downstream_diagnostics=record_diagnostics,
            )
            key = f"{rec['terminal_verdict']}@{rec['terminal_gate']}"
            summary["verdict_counts"][key] = summary["verdict_counts"].get(key, 0) + 1
            summary["note"] = "no_on_candidates_above_25sigma"
            return summary

        candidates = [
            NarrowbandCandidate(
                freq_hz=h.freq_hz,
                drift_topo_hz_s=h.drift_topo_hz_s,
                df_chan_hz=h.df_chan_hz,
                t_obs_s=h.t_obs_s,
                snr_on_scans=tuple(round(x, 3) for x in snr_on_by_hit[idx_h]),
                snr_off_cone_hits=tuple(round(x, 3) for x in snr_off_hits_by_hit[idx_h]),
                snr_off_raw_strip_max=round(raw_strip_max_by_hit[idx_h], 3),
                coarse_channel_idx=h.coarse_idx,
            )
            for idx_h, h in enumerate(hits)
        ]

        for cand_idx, cand in enumerate(candidates):
            earth_corr = compute_earth_los_drift_corr_hz_s(
                obs_mjd, obs_spec, tgt_ra, tgt_dec, cand.freq_hz
            )
            orb_ctx = (
                OrbitalCatalogClient.evaluate_orbital_catalog(
                    mjd_utc=obs_mjd,
                    obs=obs_spec,
                    target_ra_deg=tgt_ra,
                    target_dec_deg=tgt_dec,
                    f_obs_hz=cand.freq_hz,
                    drift_topo_hz_s=cand.drift_topo_hz_s,
                    omm_records=omm_records,
                )
                if omm_records
                else {"omm_epoch_age_days": None}
            )
            env = ProvenanceEnvelope(
                trace_id=f"{target_name}:{obs_mjd:.5f}:cand{cand_idx:02d}:{cand.freq_hz/1e6:.4f}MHz",
                source_uri=primary_url,
                truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
                mjd_utc=obs_mjd,
                expected_md5=primary_md5,
                computed_md5=primary_md5,
            )
            obs_ctx: dict[str, Any] = {
                "mode": "ABACAD",
                "snr_on_scans": list(cand.snr_on_scans),
                "snr_off_cone_hits": list(cand.snr_off_cone_hits),
                "snr_off_raw_strip_max": cand.snr_off_raw_strip_max,
                "drift_topo_hz_s": cand.drift_topo_hz_s,
                "df_chan_hz": cand.df_chan_hz,
                "t_obs_s": cand.t_obs_s,
                "f_obs_hz": cand.freq_hz,
                "earth_los_drift_corr_hz_s": earth_corr,
                "adsb_horizon_checked": False,
                "aircraft_above_horizon": False,
                "has_complex_raw_iq": False,
                "nifs": nifs_a1,
                **sw_ctx,
                **orb_ctx,
            }
            rec = pipe.evaluate(
                env,
                spec_2d,
                obs_ctx,
                df_fine_mhz=df_fine_mhz,
                record_downstream_diagnostics=record_diagnostics,
            )
            key = f"{rec['terminal_verdict']}@{rec['terminal_gate']}"
            summary["verdict_counts"][key] = summary["verdict_counts"].get(key, 0) + 1
            summary["candidates_evaluated"] = int(summary["candidates_evaluated"]) + 1

    except Exception as exc:
        env = ProvenanceEnvelope(
            trace_id=f"{target_name}:{mjd_ref:.5f}:ingest_hold",
            source_uri=primary_url or cad_key,
            truth_status=TruthStatus.NO_DATA,
            mjd_utc=mjd_ref if mjd_ref > 54832.0 else 58832.0,
            blockers=(str(exc),),
        )
        rec = pipe.evaluate(env, None, {})
        key = f"{rec['terminal_verdict']}@{rec['terminal_gate']}"
        summary["verdict_counts"][key] = summary["verdict_counts"].get(key, 0) + 1
        summary["status"] = f"hold:{exc}"

    return summary


def run_shard(
    *,
    manifest_path: Path,
    shard_index: int,
    output_root: Path,
    shared_cache: Path,
    max_file_bytes: int = 2_500_000_000,
    keep_downloads: bool = False,
    record_diagnostics: bool = True,
    max_cadences_in_shard: int | None = None,
    verify_all_files: bool = False,
) -> dict[str, Any]:
    """Execute one deterministic shard of the C/X-band Breakthrough Listen survey."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shards = manifest["shards"]
    if shard_index < 0 or shard_index >= len(shards):
        raise IndexError(f"shard_index {shard_index} outside 0..{len(shards)-1}")

    shard = shards[shard_index]
    cadences: list[dict[str, Any]] = list(shard["cadences"])
    if max_cadences_in_shard is not None and max_cadences_in_shard > 0:
        cadences = cadences[:max_cadences_in_shard]

    shard_dir = output_root / f"shard_{shard_index:04d}"
    work_dir = shard_dir / "tmp_dl"
    shard_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    audit_path = shard_dir / "rf_benchmark_audit.jsonl"
    pipe = HncDwcArchivalBenchmarkPipeline(audit_path)
    bl_client = BreakthroughListenClient(cache_dir=work_dir)
    orb_client = OrbitalCatalogClient(
        cache_dir=shared_cache / "orbital",
        st_user=os.environ.get("SPACETRACK_USER") or None,
        st_password=os.environ.get("SPACETRACK_PASSWORD") or None,
    )

    t0 = time.monotonic()
    cadence_summaries: list[dict[str, Any]] = []
    totals: dict[str, int] = {}

    for idx, cad in enumerate(cadences):
        c_sum = _evaluate_cadence(
            cad=cad,
            bl_client=bl_client,
            orb_client=orb_client,
            pipe=pipe,
            work_dir=work_dir,
            shared_cache=shared_cache,
            max_file_bytes=max_file_bytes,
            keep_downloads=keep_downloads,
            record_diagnostics=record_diagnostics,
            verify_all_files=verify_all_files,
        )
        cadence_summaries.append(c_sum)
        for k, v in c_sum.get("verdict_counts", {}).items():
            totals[k] = totals.get(k, 0) + int(v)
        print(
            f"[shard {shard_index:04d}] ({idx+1}/{len(cadences)}) "
            f"{c_sum['target']} [{c_sum['band']}] -> {c_sum['verdict_counts']}",
            flush=True,
        )

    receipt = {
        "schema_version": "hnc-rf-cx-survey.shard-receipt.v1",
        "shard_index": shard_index,
        "manifest_path": str(manifest_path),
        "completed_at": _utc_now(),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "cadences_processed": len(cadence_summaries),
        "verdict_totals": totals,
        "audit_jsonl": str(audit_path),
        "cadences": cadence_summaries,
    }
    receipt_path = shard_dir / "shard_receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def aggregate_receipts(output_root: Path, summary_out: Path) -> dict[str, Any]:
    """Aggregate all shard receipts into a single provenance-verified campaign summary."""
    receipt_paths = sorted(output_root.glob("shard_*/shard_receipt.json"))
    totals: dict[str, int] = {}
    total_cadences = 0
    total_candidates = 0
    pass_records: list[dict[str, Any]] = []
    hold_g6_records: list[dict[str, Any]] = []
    hold_g4_g5_clean_records: list[dict[str, Any]] = []

    for rp in receipt_paths:
        rec = json.loads(rp.read_text(encoding="utf-8"))
        total_cadences += int(rec.get("cadences_processed", 0))
        for k, v in rec.get("verdict_totals", {}).items():
            totals[k] = totals.get(k, 0) + int(v)
        audit_p = Path(rec.get("audit_jsonl", ""))
        if audit_p.exists():
            with audit_p.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    row = json.loads(line)
                    total_candidates += 1
                    verdict = row.get("terminal_verdict")
                    gate = row.get("terminal_gate")
                    if verdict == GateVerdict.PASS.value and gate == "G6":
                        pass_records.append(row)
                    elif verdict == GateVerdict.HOLD.value and gate == "G6":
                        hold_g6_records.append(row)
                    elif verdict == GateVerdict.HOLD.value and gate == "G4":
                        diags = row.get("non_blocking_diagnostics", [])
                        if any(
                            d.get("gate_id") == "G5" and d.get("verdict") == "PASS" for d in diags
                        ):
                            hold_g4_g5_clean_records.append(row)

    summary = {
        "schema_version": "hnc-rf-cx-survey.summary.v1",
        "generated_at": _utc_now(),
        "shards_completed": len(receipt_paths),
        "cadences_processed": total_cadences,
        "audit_records_total": total_candidates,
        "verdict_totals": dict(sorted(totals.items())),
        "pass_at_g6_count": len(pass_records),
        "hold_at_g6_stokes_i_survivors": len(hold_g6_records),
        "hold_at_g4_with_g5_pass_diagnostics": len(hold_g4_g5_clean_records),
        "top_survivors_preview": (pass_records + hold_g6_records + hold_g4_g5_clean_records)[:25],
    }
    summary_out.parent.mkdir(parents=True, exist_ok=True)
    summary_out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Breakthrough Listen C/X-Band Survey Sharding & Isambard Worker"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_disc = sub.add_parser("discover", help="Query Breakthrough Listen and write sharded manifest")
    p_disc.add_argument("--output", type=Path, required=True)
    p_disc.add_argument("--cache-dir", type=Path, default=Path("state/bl_cache"))
    p_disc.add_argument("--shards", type=int, default=64)
    p_disc.add_argument("--product", type=str, default="0002")
    p_disc.add_argument("--target", type=str, default="")
    p_disc.add_argument("--freq-start", type=float, default=3950.0)
    p_disc.add_argument("--freq-end", type=float, default=10700.0)
    p_disc.add_argument("--mjd-start", type=float, default=57388.0)
    p_disc.add_argument("--mjd-end", type=float, default=61405.0)
    p_disc.add_argument("--cadence-only", action="store_true")
    p_disc.add_argument("--file-types", type=str, default="filterbank")
    p_disc.add_argument("--max-size", type=int, default=None)
    p_disc.add_argument("--min-on-scans", type=int, default=1)
    p_disc.add_argument("--max-cadences", type=int, default=None)

    p_run = sub.add_parser("run-shard", help="Execute one deterministic survey shard")
    p_run.add_argument("--manifest", type=Path, required=True)
    p_run.add_argument("--shard-index", type=int, required=True)
    p_run.add_argument("--output-root", type=Path, required=True)
    p_run.add_argument("--shared-cache", type=Path, required=True)
    p_run.add_argument("--max-file-bytes", type=int, default=2_500_000_000)
    p_run.add_argument("--keep-downloads", action="store_true")
    p_run.add_argument("--no-diagnostics", action="store_true")
    p_run.add_argument("--max-cadences", type=int, default=None)
    p_run.add_argument("--verify-all-files", action="store_true")

    p_agg = sub.add_parser("aggregate", help="Aggregate shard receipts into campaign summary")
    p_agg.add_argument("--output-root", type=Path, required=True)
    p_agg.add_argument("--summary-out", type=Path, required=True)

    args = parser.parse_args(argv)
    if args.cmd == "discover":
        build_cx_catalog_manifest(
            output_manifest=args.output,
            cache_dir=args.cache_dir,
            shard_count=args.shards,
            product_filter=args.product,
            target_filter=args.target,
            freq_start_mhz=args.freq_start,
            freq_end_mhz=args.freq_end,
            mjd_start=args.mjd_start,
            mjd_end=args.mjd_end,
            cadence_only=args.cadence_only,
            file_types=args.file_types if args.file_types != "all" else None,
            max_size=args.max_size,
            min_on_scans=args.min_on_scans,
            max_cadences=args.max_cadences,
        )
        return 0
    if args.cmd == "run-shard":
        run_shard(
            manifest_path=args.manifest,
            shard_index=args.shard_index,
            output_root=args.output_root,
            shared_cache=args.shared_cache,
            max_file_bytes=args.max_file_bytes,
            keep_downloads=args.keep_downloads,
            record_diagnostics=not args.no_diagnostics,
            max_cadences_in_shard=args.max_cadences,
            verify_all_files=args.verify_all_files,
        )
        return 0
    if args.cmd == "aggregate":
        res = aggregate_receipts(args.output_root, args.summary_out)
        print(json.dumps(res, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
