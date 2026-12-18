"""Offline deterministic contract tests for HNC-DWC C/X-Band RF Falsification Pipeline."""

from __future__ import annotations

import json
import struct
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest

from aureon.connectors.isambard_rf import IsambardRFConfig, IsambardRFConnector
from hnc_rf_benchmark.catalog_sharding import _evaluate_cadence
from hnc_rf_benchmark.gates import (
    gate_g0_provenance_and_comb,
    gate_g2_spatial_localization,
    gate_g3_kinematic_drift_and_vlbi,
    gate_g4_aerospace_mask,
    gate_g5_space_weather_and_roti,
    gate_g6_iq_coherence_bicoherence_stokes,
)
from hnc_rf_benchmark.ingestors import (
    AircraftStateClient,
    BreakthroughListenClient,
    OrbitalCatalogClient,
    SpaceWeatherAndGNSSParser,
)
from hnc_rf_benchmark.pipeline import HncDwcArchivalBenchmarkPipeline, run_offline_self_test
from hnc_rf_benchmark.provenance import (
    GateVerdict,
    ProvenanceEnvelope,
    TimeSyncEngine,
    TruthStatus,
    verify_file_md5,
)
from hnc_rf_benchmark.spectral import (
    extract_coarse_fine_spectrum,
    find_abacad_candidates,
    read_sigproc_header,
    scan_primary_on_file,
    score_hits_in_followup_file,
)


def _write_synthetic_sigproc_fil(
    path: Path,
    *,
    tstart: float,
    fch1: float = 8500.0,
    foff: float = -(2.9296875 / 1024.0),
    tsamp: float = 1.0737418,
    n_coarse: int = 8,
    n_fpc: int = 1024,
    nints: int = 32,
    inject_chan: int | None = None,
    inject_drift_bins_per_scan: float = 0.0,
    inject_amp_sigma: float = 0.0,
    seed: int = 42,
) -> Path:
    rng = np.random.default_rng(seed)
    nchans = n_coarse * n_fpc

    def pack_str(key: str, val: str | None = None) -> bytes:
        kb = key.encode("ascii")
        out = struct.pack("<i", len(kb)) + kb
        if val is not None:
            vb = val.encode("ascii")
            out += struct.pack("<i", len(vb)) + vb
        return out

    def pack_int(key: str, val: int) -> bytes:
        kb = key.encode("ascii")
        return struct.pack("<i", len(kb)) + kb + struct.pack("<i", val)

    def pack_dbl(key: str, val: float) -> bytes:
        kb = key.encode("ascii")
        return struct.pack("<i", len(kb)) + kb + struct.pack("<d", val)

    header = b"".join(
        [
            pack_str("HEADER_START"),
            pack_str("source_name", "SYNTH_TARGET"),
            pack_int("telescope_id", 6),
            pack_int("nchans", nchans),
            pack_int("nifs", 1),
            pack_int("nbits", 32),
            pack_dbl("tstart", tstart),
            pack_dbl("tsamp", tsamp),
            pack_dbl("fch1", fch1),
            pack_dbl("foff", foff),
            pack_dbl("src_raj", 120000.0),
            pack_dbl("src_dej", 300000.0),
            pack_str("HEADER_END"),
        ]
    )

    u = np.linspace(-1.0, 1.0, n_fpc, endpoint=False)
    pfb = (1.0 / (1.0 + (np.abs(u) / 0.86) ** 10)).astype(np.float32)
    data = rng.gamma(shape=280.0, scale=1.0 / 280.0, size=(nints, n_coarse, n_fpc)).astype(np.float32)
    data *= pfb[None, None, :]
    data[:, :, n_fpc // 2] *= 1.35
    flat = data.reshape(nints, nchans)

    if inject_chan is not None and inject_amp_sigma > 0.0:
        sigma = float(np.std(flat[:, 200:800]))
        t_frac = np.arange(nints, dtype=np.float64) / max(1.0, float(nints - 1))
        for ti in range(nints):
            ch = int(round(inject_chan + inject_drift_bins_per_scan * t_frac[ti]))
            if 0 <= ch < nchans:
                flat[ti, ch] += np.float32(inject_amp_sigma * sigma)

    with path.open("wb") as fh:
        fh.write(header)
        fh.write(flat.tobytes())
    return path


def test_offline_7_scenario_self_test(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_ALLOW_SIMULATED_FEED", "0")
    audit = tmp_path / "audit.jsonl"
    results = run_offline_self_test(audit)
    assert len(results) == 7
    lines = [json.loads(ln) for ln in audit.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 7
    assert lines[0]["terminal_verdict"] == "HOLD" and lines[0]["terminal_gate"] == "G0"
    assert lines[1]["terminal_verdict"] == "VETO" and lines[1]["terminal_gate"] == "G0"
    assert lines[2]["terminal_verdict"] == "VETO" and lines[2]["terminal_gate"] == "G3"
    assert lines[3]["terminal_verdict"] == "HOLD" and lines[3]["terminal_gate"] == "G4"
    assert lines[4]["terminal_verdict"] == "VETO" and lines[4]["terminal_gate"] == "G5"
    assert lines[5]["terminal_verdict"] == "HOLD" and lines[5]["terminal_gate"] == "G6"
    assert lines[6]["terminal_verdict"] == "PASS" and lines[6]["terminal_gate"] == "G6"
    assert all(r["g1_status"] == "EXEMPT_ARCHIVAL" for r in lines)


def test_simulated_feed_env_flag_halts_g0(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_ALLOW_SIMULATED_FEED", "1")
    env = ProvenanceEnvelope(
        trace_id="t-sim",
        source_uri="https://bldata.berkeley.edu/a.fil",
        truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
        mjd_utc=59839.7,
        expected_md5="abc",
        computed_md5="abc",
    )
    res = gate_g0_provenance_and_comb(env, np.ones((8, 64)))
    assert res.verdict == GateVerdict.HOLD
    assert "simulated_feed" in res.reason


def test_time_sync_and_guppi_raw_block_mjd() -> None:
    eng = TimeSyncEngine()
    synced = eng.synchronize(58832.5)
    assert synced["tai_minus_utc_s"] == 37.0
    assert abs(float(synced["mjd_tai"]) - (58832.5 + 37.0 / 86400.0)) < 1e-12
    assert int(synced["trino_hour_partition"]) % 3600 == 0

    with pytest.raises(ValueError, match="HOLD:iers_leap_second_table_expired"):
        eng.synchronize(62000.0)

    hdr = {
        "STTVALID": 1,
        "STT_IMJD": 58832,
        "STT_SMJD": 43200,
        "STT_OFFS": 0.0,
        "PKTIDX": 16384,
        "PIPERBLK": 16384,
        "BLOCSIZE": 134217728,
        "OBSNCHAN": 64,
        "NPOL": 4,
        "NBITS": 8,
        "TBIN": 3.4133333333333334e-7,
    }
    mjd_blk = eng.guppi_raw_block_mjd(hdr)
    assert abs(mjd_blk - (58832.0 + (43200.0 + 0.17895697066666666) / 86400.0)) < 1e-11

    with pytest.raises(ValueError, match="HOLD:guppi_header_sttvalid_zero"):
        eng.guppi_raw_block_mjd({**hdr, "STTVALID": 0})


def test_celestrak_tle_ban_and_opensky_1hr_wall(tmp_path: Path) -> None:
    orb = OrbitalCatalogClient(cache_dir=tmp_path)
    with pytest.raises(ValueError, match="BANNED_FORMAT"):
        orb.fetch_celestrak_current_omm(group="active", fmt="tle")

    ac = AircraftStateClient()
    box = ac.compute_horizon_box(38.4331, -79.8398)
    assert box.rest_credit_cost == 1
    assert 6.0 < box.area_sq_deg < 10.0

    with pytest.raises(RuntimeError, match="HOLD:opensky_rest_1hr_limit_exceeded"):
        ac.fetch_realtime_or_fail_archival(1576368000, box)

    sql = ac.build_trino_archival_sql(1576368000, 1576368300, box)
    assert "WHERE hour >=" in sql
    assert "(time - lastcontact) <= 15" in sql


def test_gnss_cycle_slip_excision_and_roti_scaling() -> None:
    # Quiet 30S GPS arc with a single 1-cycle L1 slip injected mid-arc
    n = 11
    rng = np.random.default_rng(7)
    phi1 = 1e6 + np.cumsum(rng.normal(0.0, 0.005, size=n))
    phi2 = (1227.60 / 1575.42) * phi1 + rng.normal(0.0, 0.003, size=n)
    phi1_slip = phi1.copy()
    phi1_slip[5:] += 1.0  # 1-cycle slip -> ~1.811 TECU step

    roti_val, screened = SpaceWeatherAndGNSSParser.compute_screened_roti(
        phi1_slip, phi2, dt_s=30.0
    )
    assert screened is True
    assert roti_val < 0.142  # Slip cleanly excised instead of spurious 1.145 TECU/min spike


def test_blade_mode_and_bicoherence_and_wiener_vetoes() -> None:
    rng = np.random.default_rng(123)
    p_on = rng.standard_normal((16, 16))
    p_off_corr = p_on + 0.05 * rng.standard_normal((16, 16))
    res_bad = gate_g2_spatial_localization(
        {
            "mode": "BLADE",
            "n_antennas": 28,
            "snr_on": 30.0,
            "snr_off": 2.0,
            "patch_on": p_on,
            "patch_off": p_off_corr,
        }
    )
    assert res_bad.verdict == GateVerdict.VETO

    # Free-running Schawlow-Townes phase random walk must be vetoed by Wiener diffusion slope
    rw_phase = np.cumsum(rng.normal(0.0, 0.5, size=48))
    rw_iq = np.repeat(np.exp(1j * rw_phase), 48)
    res_rw = gate_g6_iq_coherence_bicoherence_stokes(
        {"has_complex_raw_iq": True, "nifs": 4, "dechirped_iq": rw_iq}
    )
    assert res_rw.verdict == GateVerdict.VETO
    assert "unpinned_phase_diffusion" in res_rw.reason


def test_g4_g5_edge_gates_and_diagnostics(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUREON_ALLOW_SIMULATED_FEED", "0")
    res_g4 = gate_g4_aerospace_mask(
        {
            "omm_epoch_age_days": 0.25,
            "nearest_sat_is_leo": True,
            "f_obs_hz": 9.6e9,
            "dish_diameter_m": 100.0,
            "nearest_sat_sep_deg": 0.8,
            "nearest_sat_range_m": 550_000.0,
            "adsb_horizon_checked": True,
        }
    )
    assert res_g4.verdict == GateVerdict.VETO
    assert "zone_a_satellite_cone_hit" in res_g4.reason

    # Quiet Sun at 5 deg elongation at 4995 MHz raises Tsys > 10% (74.7 SFU threshold vs 150 SFU quiet Sun)
    res_g5 = gate_g5_space_weather_and_roti(
        {
            "kp_index": 1.0,
            "solar_sfu_interp": 150.0,
            "solar_elongation_deg": 5.0,
            "f_obs_hz": 4.995e9,
            "t_sys_k": 22.0,
            "goes_xrsb_w_m2": 1e-7,
            "goes_xrsb_flags": 0,
            "gnss_cycle_slip_screened": True,
            "rinex_cadence": "30S",
            "roti_tecu_min": 0.03,
        }
    )
    assert res_g5.verdict == GateVerdict.VETO
    assert "itu_s465_solar_sidelobe_contamination" in res_g5.reason

    # Verify non_blocking_diagnostics preserves canonical HOLD @ G4 while logging G5/G6
    pipe = HncDwcArchivalBenchmarkPipeline(tmp_path / "diag.jsonl")
    rng = np.random.default_rng(1)
    # Realistic 1-node GUPPI 0002 (64 coarse x 1024 fine = 187.5 MHz)
    spec = rng.gamma(280.0, 1.0 / 280.0, size=(64, 1024))
    env = ProvenanceEnvelope(
        trace_id="diag-test",
        source_uri="https://bldata.berkeley.edu/x.fil",
        truth_status=TruthStatus.ARCHIVAL_CALIBRATED,
        mjd_utc=58832.5,
        expected_md5="a",
        computed_md5="a",
    )
    rec = pipe.evaluate(
        env,
        spec,
        {
            "mode": "ABACAD",
            "snr_on_scans": [35.0, 34.0, 36.0],
            "snr_off_cone_hits": [],
            "snr_off_raw_strip_max": 1.5,
            "drift_topo_hz_s": -0.45,
            "df_chan_hz": 2.8,
            "t_obs_s": 300.0,
            "f_obs_hz": 8.4e9,
            "omm_epoch_age_days": None,
            "kp_index": 1.3,
            "solar_sfu_interp": 250.0,
            "solar_elongation_deg": 75.0,
            "goes_xrsb_w_m2": 1e-7,
            "goes_xrsb_flags": 0,
            "gnss_cycle_slip_screened": True,
            "rinex_cadence": "30S",
            "roti_tecu_min": 0.04,
            "has_complex_raw_iq": False,
            "nifs": 1,
        },
        df_fine_mhz=2.9296875 / 1024.0,
        record_downstream_diagnostics=True,
    )
    assert rec["terminal_verdict"] == "HOLD"
    assert rec["terminal_gate"] == "G4"
    diags = {d["gate_id"]: d["verdict"] for d in rec["non_blocking_diagnostics"]}
    assert diags["G5"] == "PASS"
    assert diags["G6"] == "HOLD"


def test_sigproc_fil_reader_and_abacad_finder(tmp_path: Path) -> None:
    on_paths = [
        _write_synthetic_sigproc_fil(
            tmp_path / f"on_{i}.fil",
            tstart=58832.5 + i * (600.0 / 86400.0),
            inject_chan=2300 + i * 2,
            inject_drift_bins_per_scan=1.0,
            inject_amp_sigma=12.0,
            seed=10 + i,
        )
        for i in range(3)
    ]
    off_paths = [
        _write_synthetic_sigproc_fil(
            tmp_path / f"off_{i}.fil",
            tstart=58832.5 + (i * 600.0 + 300.0) / 86400.0,
            seed=20 + i,
        )
        for i in range(3)
    ]
    on_hdrs = [read_sigproc_header(p) for p in on_paths]
    off_hdrs = [read_sigproc_header(p) for p in off_paths]

    spec_2d, df_mhz = extract_coarse_fine_spectrum(on_hdrs[0])
    assert spec_2d.shape == (8, 1024)
    assert abs(df_mhz - 2.9296875 / 1024.0) < 1e-6

    ok_md5, digest = verify_file_md5(on_paths[0], "0" * 32)
    assert ok_md5 is False and len(digest) == 32

    cands = find_abacad_candidates(on_hdrs, off_hdrs, min_on_snr=20.0)
    assert len(cands) >= 1
    assert cands[0].snr_on_scans[0] > 20.0
    assert cands[0].snr_off_raw_strip_max < 4.5


def test_g3_barycenter_trap_and_vlbi() -> None:
    # Stationary ground emitter has |df_topo| = 0.001 < 0.00931 Hz/s even though barycentric drift != 0
    res_gnd = gate_g3_kinematic_drift_and_vlbi(
        {
            "drift_topo_hz_s": 0.001,
            "df_chan_hz": 2.7939677,
            "t_obs_s": 300.0,
            "f_obs_hz": 8.45e9,
            "earth_los_drift_corr_hz_s": -0.95,
        }
    )
    assert res_gnd.verdict == GateVerdict.VETO
    assert "topocentric_zero_drift_rfi" in res_gnd.reason

    # Non-causal VLBI delay exceeding ||b|| / c must be vetoed
    res_vlbi = gate_g3_kinematic_drift_and_vlbi(
        {
            "drift_topo_hz_s": -0.45,
            "df_chan_hz": 2.7939677,
            "t_obs_s": 300.0,
            "f_obs_hz": 8.45e9,
            "vlbi_baseline_m": 3_505_700.0,
            "vlbi_delay_s": 0.020,  # > 11.694 ms causal bound
            "vlbi_model_delay_s": 0.005,
        }
    )
    assert res_vlbi.verdict == GateVerdict.VETO
    assert "vlbi_causal_delay" in res_vlbi.reason


def test_one_file_at_a_time_streaming_and_windows_unlink(tmp_path: Path) -> None:
    on0 = _write_synthetic_sigproc_fil(
        tmp_path / "stream_on_0.fil",
        tstart=58832.5,
        inject_chan=2300,
        inject_drift_bins_per_scan=1.0,
        inject_amp_sigma=12.0,
        seed=101,
    )
    h0 = read_sigproc_header(on0)
    spec_2d, _ = extract_coarse_fine_spectrum(h0)
    hits = scan_primary_on_file(h0, min_on_snr=20.0)
    assert spec_2d.shape == (8, 1024)
    assert len(hits) >= 1
    # Must succeed immediately on Windows without PermissionError [WinError 32]
    on0.unlink()
    assert not on0.exists()

    on1 = _write_synthetic_sigproc_fil(
        tmp_path / "stream_on_1.fil",
        tstart=58832.5 + 600.0 / 86400.0,
        inject_chan=2300 + int(round(hits[0].shift_bins * (600.0 / hits[0].t_obs_s))),
        inject_drift_bins_per_scan=1.0,
        inject_amp_sigma=12.0,
        seed=102,
    )
    scored_on = score_hits_in_followup_file(read_sigproc_header(on1), hits, is_on_scan=True)
    on1.unlink()
    assert not on1.exists()
    assert scored_on[0][0] > 15.0

    off0 = _write_synthetic_sigproc_fil(
        tmp_path / "stream_off_0.fil",
        tstart=58832.5 + 300.0 / 86400.0,
        seed=103,
    )
    scored_off = score_hits_in_followup_file(read_sigproc_header(off0), hits, is_on_scan=False)
    off0.unlink()
    assert not off0.exists()
    assert scored_off[0][1] < 4.5

    # Verify disk-space safety guard fails closed cleanly when free space is below floor
    bl = BreakthroughListenClient(cache_dir=tmp_path)
    with pytest.raises(RuntimeError, match="HOLD:local_disk_free_space_guard"):
        bl.download_verified(
            "https://bldata.berkeley.edu/huge_test.fil",
            "d41d8cd98f00b204e9800998ecf8427e",
            expected_size_bytes=10**18,
        )


def test_pure_python_crinex_v1_and_v3_parser() -> None:
    # Synthetic 12-epoch CRINEX v1.0 GPS L1/L2 stream with constant linear carrier-phase rate
    header = [
        "1.0                 COMPACT RINEX FORMAT                    CRINEX VERS   / TYPE",
        "     2.11           OBSERVATION DATA    M (MIXED)           RINEX VERSION / TYPE",
        "     2    L1    L2                                          # / TYPES OF OBSERV",
        "                                                            END OF HEADER",
    ]
    # L1 starts at 100000.000 cycles (100000000 milli-cycles), +1000.000 cycles/30s (d1=1000000, d2=0, d3=0)
    # L2 starts at 77922.078 cycles (77922078 milli-cycles), +779.221 cycles/30s (d1=779221, d2=0, d3=0)
    body = [
        "&19 12 21  8 50  0.0000000  0  1G07",
        "",
        "3&100000000 3&77922078",
    ]
    for k in range(1, 12):
        sec_tot = k * 30
        mm = 50 + sec_tot // 60
        ss = sec_tot % 60
        ss_patch = "&0" if ss == 0 else f"{ss:2d}"
        body.append(f"             {mm:2d} {ss_patch}")
        body.append("")
        if k == 1:
            body.append("1000000 779221")
        else:
            body.append("0 0")
    crx_text = "\n".join(header + body) + "\n"
    center = datetime(2019, 12, 21, 8, 53, 0, tzinfo=UTC)
    sats = SpaceWeatherAndGNSSParser._parse_crinex_gps_l1_l2_window(crx_text, center, half_window_s=300.0)
    assert "G07" in sats and len(sats["G07"]) == 12
    p1 = np.array([r[1] for r in sats["G07"]], dtype=np.float64)
    p2 = np.array([r[2] for r in sats["G07"]], dtype=np.float64)
    assert abs(p1[0] - 100000.0) < 1e-6
    assert abs(p1[-1] - 111000.0) < 1e-6
    roti_val, screened = SpaceWeatherAndGNSSParser.compute_screened_roti(p1, p2, dt_s=30.0)
    assert screened is True
    assert roti_val < 0.01


def test_isambard_rf_connector_fail_closed_when_ssh_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("shutil.which", lambda _: None)
    conn = IsambardRFConnector(IsambardRFConfig())
    st = conn.status()
    assert st.available is False
    assert st.blocker is not None and "ssh" in st.blocker.lower()


def test_evaluate_cadence_upfront_byte_cap_blocks_before_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AUREON_ALLOW_SIMULATED_FEED", "0")
    seed_files = [
        {
            "url": f"http://blpd0.ssl.berkeley.edu/on_{i}.gpuspec.0002.fil",
            "md5sum": "d41d8cd98f00b204e9800998ecf8427e",
            "mjd": 57934.907 + i * 0.004,
            "size": 70_000_000,
            "target": "BHIP_61711",
            "center_freq": 5845.2,
            "ra": 189.79,
            "decl": -27.14,
        }
        for i in range(3)
    ] + [
        {
            "url": f"http://blpd0.ssl.berkeley.edu/off_{i}.gpuspec.0002.fil",
            "md5sum": "d41d8cd98f00b204e9800998ecf8427e",
            "mjd": 57934.909 + i * 0.004,
            "size": 70_000_000 if i < 2 else 252_182_908,
            "target": f"BHIP_OFF_{i}",
            "center_freq": 5845.2,
            "ra": 190.10,
            "decl": -27.00,
        }
        for i in range(3)
    ]
    cad = {
        "cadence_key": "session:GBT:C:0002:585:BHIP_61711:57934.9070",
        "cadence_url": "",
        "target": "BHIP_61711",
        "telescope": "GBT",
        "band": "C",
        "product": "0002",
        "mjd_min": 57934.907,
        "center_freq_mhz": 5845.2,
        "ra_deg": 189.79,
        "decl_deg": -27.14,
        "on_count": 3,
        "off_count": 3,
        "seed_files": seed_files,
    }
    bl_client = BreakthroughListenClient(cache_dir=tmp_path / "dl")
    orb_client = OrbitalCatalogClient(cache_dir=tmp_path / "orb")
    pipe = HncDwcArchivalBenchmarkPipeline(tmp_path / "audit.jsonl")

    def _fail_download(*_args: object, **_kwargs: object) -> Path:
        raise AssertionError("must not download")

    monkeypatch.setattr(bl_client, "download_verified", _fail_download)
    summary = _evaluate_cadence(
        cad=cad,
        bl_client=bl_client,
        orb_client=orb_client,
        pipe=pipe,
        work_dir=tmp_path / "dl",
        shared_cache=tmp_path / "cache",
        max_file_bytes=250_000_000,
        keep_downloads=False,
        record_diagnostics=True,
    )
    assert summary["verdict_counts"] == {"HOLD@G0": 1}
    assert "252182908>250000000" in str(summary["status"])
