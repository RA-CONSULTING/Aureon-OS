"""Stateless mathematical implementations of HNC-DWC RF falsification Gates G0 and G2-G6."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .provenance import (
    GateResult,
    GateVerdict,
    ProvenanceEnvelope,
    TruthStatus,
    simulation_fallback_allowed,
)

C0 = 299792458.0
KB = 1.380649e-23
CLOCK_CATALOG_MHZ: tuple[float, ...] = (
    2.000004,
    10.0,
    16.000038,
    25.0,
    33.333333,
    50.0,
    100.0,
    125.0,
)


def gate_g0_provenance_and_comb(
    env: ProvenanceEnvelope,
    spec_coarse_fine: NDArray[Any] | None,
    df_fine_mhz: float = 2.9296875 / 1024.0,
) -> GateResult:
    if simulation_fallback_allowed():
        return GateResult(
            "G0",
            GateVerdict.HOLD,
            "simulated_feed_env_flag_active_forbidden_in_benchmark",
        )
    if env.truth_status in (TruthStatus.TEST_FIXTURE, TruthStatus.NO_DATA) or env.blockers:
        return GateResult(
            "G0",
            GateVerdict.HOLD,
            f"provenance_blocked:{env.truth_status.value}:{list(env.blockers)}",
        )
    if not env.expected_md5 or env.expected_md5.strip().lower() != (env.computed_md5 or "").strip().lower():
        return GateResult("G0", GateVerdict.HOLD, "md5_checksum_missing_or_mismatch")
    if spec_coarse_fine is None or spec_coarse_fine.ndim != 2:
        return GateResult(
            "G0", GateVerdict.HOLD, "missing_2d_coarse_fine_spectrum_for_comb_audit"
        )

    n_c, n_fpc = spec_coarse_fine.shape
    if n_c < 2 or n_fpc < 8:
        return GateResult(
            "G0",
            GateVerdict.HOLD,
            f"insufficient_coarse_fine_dimensions(n_c={n_c},n_fpc={n_fpc})",
        )

    s2: NDArray[np.float64] = np.asarray(spec_coarse_fine, dtype=np.float64).copy()
    dc = n_fpc // 2
    if dc >= 2 and dc + 2 < n_fpc:
        s2[:, dc - 1 : dc + 2] = 0.5 * (
            s2[:, dc - 2 : dc - 1] + s2[:, dc + 2 : dc + 3]
        )
    pfb_template = np.median(s2, axis=0)
    s2 /= pfb_template[None, :] + 1e-12

    med_r = np.median(s2, axis=1, keepdims=True)
    mad_r = 1.4826 * np.median(np.abs(s2 - med_r), axis=1, keepdims=True) + 1e-12
    z_spec = ((s2 - med_r) / mad_r).ravel()

    n_tot = len(z_spec)
    ind = (z_spec > 2.6).astype(np.float64)
    p_hat = float(np.mean(ind))
    n_fft = 1 << int(math.ceil(math.log2(max(2, 2 * n_tot))))
    counts = np.real(np.fft.irfft(np.abs(np.fft.rfft(ind, n=n_fft)) ** 2, n=n_fft))[:n_tot]

    span_mhz = float(n_c * n_fpc) * df_fine_mhz
    min_b = max(1, int(0.5 / df_fine_mhz))
    max_b = min(n_tot - 16, int(min(110.0, 0.70 * span_mhz) / df_fine_mhz))
    if max_b <= min_b:
        return GateResult(
            "G0",
            GateVerdict.HOLD,
            f"insufficient_bandwidth_for_comb_audit(span_mhz={span_mhz:.3f})",
        )

    m_lags: NDArray[np.float64] = np.arange(n_tot - min_b, n_tot - max_b, -1, dtype=np.float64)
    mu_l = m_lags * (p_hat**2)
    sd_l = np.sqrt(np.maximum(mu_l * (1.0 - p_hat**2), 1e-9))
    z_lag_blind = (counts[min_b:max_b] - mu_l) / sd_l
    z_lag_max = float(np.max(z_lag_blind))

    folded_scores: dict[str, float] = {}
    for f_clk in CLOCK_CATALOG_MHZ:
        max_h = min(8, int((0.75 * span_mhz) // f_clk))
        if max_h < 1:
            continue
        z_harms: list[float] = []
        for h in range(1, max_h + 1):
            b0 = int(round((h * f_clk) / df_fine_mhz))
            best = -1e9
            for b in range(max(1, b0 - 2), min(n_tot - 10, b0 + 3)):
                ml = float(n_tot - b)
                mul = ml * (p_hat**2)
                sdl = math.sqrt(max(mul * (1.0 - p_hat**2), 1e-9))
                best = max(best, float((counts[b] - mul) / sdl))
            if best > -1e8:
                z_harms.append(best)
        if z_harms:
            folded_scores[f"{f_clk:.6f}"] = float(sum(z_harms) / math.sqrt(len(z_harms)))

    z_fold_max = max(folded_scores.values()) if folded_scores else 0.0
    dominant_clk = (
        max(folded_scores.items(), key=lambda kv: kv[1])[0] if folded_scores else None
    )
    metrics: dict[str, Any] = {
        "z_lag_max": round(z_lag_max, 2),
        "z_fold_max": round(z_fold_max, 2),
        "dominant_clock_mhz": dominant_clk,
        "occupancy_p_hat": round(p_hat, 6),
        "span_mhz": round(span_mhz, 3),
    }
    if z_lag_max >= 6.5 or z_fold_max >= 5.5:
        return GateResult(
            "G0",
            GateVerdict.VETO,
            f"clock_comb_veto(Z_lag={z_lag_max:.2f},Z_fold={z_fold_max:.2f})",
            metrics,
        )
    return GateResult(
        "G0", GateVerdict.PASS, "provenance_and_pfb_debiased_comb_clean", metrics
    )


def gate_g2_spatial_localization(obs: dict[str, Any]) -> GateResult:
    mode = str(obs.get("mode", "ABACAD"))
    if mode == "ABACAD":
        snr_a = [float(x) for x in obs.get("snr_on_scans", [])]
        if len(snr_a) < 3:
            return GateResult(
                "G2",
                GateVerdict.HOLD,
                f"incomplete_abacad_on_scans(count={len(snr_a)}<3)",
            )
        if min(snr_a) <= 25.0:
            return GateResult(
                "G2",
                GateVerdict.VETO,
                f"abacad_weak_on_detection(min_A={min(snr_a):.2f}<=25.0)",
                {"min_snr_on": round(min(snr_a), 3)},
            )
        snr_off_hits = [float(x) for x in obs.get("snr_off_cone_hits", [])]
        snr_off_raw_strip = float(obs.get("snr_off_raw_strip_max", 0.0))
        metrics = {
            "min_snr_on": round(min(snr_a), 3),
            "max_snr_off_hit": round(max(snr_off_hits), 3) if snr_off_hits else 0.0,
            "snr_off_raw_strip_max": round(snr_off_raw_strip, 3),
        }
        if (snr_off_hits and max(snr_off_hits) >= 20.0) or snr_off_raw_strip >= 4.5:
            return GateResult(
                "G2", GateVerdict.VETO, "abacad_off_scan_drift_cone_leakage", metrics
            )
        return GateResult("G2", GateVerdict.PASS, "abacad_spatial_on_only_verified", metrics)

    if mode == "BLADE":
        n_ant = int(obs["n_antennas"])
        snr_ratio = float(obs["snr_on"]) / max(float(obs["snr_off"]), 1e-6)
        p_on = np.asarray(obs["patch_on"], dtype=np.float64).ravel()
        p_off = np.asarray(obs["patch_off"], dtype=np.float64).ravel()
        p_on = p_on - np.mean(p_on)
        p_off = p_off - np.mean(p_off)
        dot = float(
            abs(np.dot(p_on, p_off))
            / (np.linalg.norm(p_on) * np.linalg.norm(p_off) + 1e-15)
        )
        thresh = math.sqrt(float(n_ant))
        if snr_ratio <= thresh or dot >= 0.15:
            return GateResult(
                "G2",
                GateVerdict.VETO,
                f"blade_dual_beam_rfi(ratio={snr_ratio:.2f}<={thresh:.2f},DOT={dot:.3f})",
                {"snr_ratio": round(snr_ratio, 4), "dot": round(dot, 4)},
            )
        return GateResult(
            "G2",
            GateVerdict.PASS,
            "blade_dual_beam_localized",
            {"snr_ratio": round(snr_ratio, 4), "dot": round(dot, 4)},
        )

    return GateResult("G2", GateVerdict.HOLD, f"unsupported_spatial_mode:{mode}")


def gate_g3_kinematic_drift_and_vlbi(obs: dict[str, Any]) -> GateResult:
    df_topo = float(obs["drift_topo_hz_s"])
    df_chan = float(obs["df_chan_hz"])
    t_obs = float(obs["t_obs_s"])
    f_obs_hz = float(obs["f_obs_hz"])
    df_min = max(df_chan / t_obs, 0.005)
    df_max = float(obs.get("drift_max_hz_s", 200.0e-9 * f_obs_hz))

    # Critical Rule: Reject stationary ground transmitters in TOPOCENTRIC frame BEFORE barycentering
    if abs(df_topo) < df_min:
        return GateResult(
            "G3",
            GateVerdict.VETO,
            f"topocentric_zero_drift_rfi(|df_topo|={abs(df_topo):.5f}<{df_min:.5f})",
            {"df_topo_hz_s": df_topo, "df_min_hz_s": df_min},
        )
    if abs(df_topo) > df_max:
        return GateResult(
            "G3",
            GateVerdict.VETO,
            f"exceeds_astrophysical_drift_ceiling(|df_topo|={abs(df_topo):.2f})",
            {"df_topo_hz_s": df_topo, "df_max_hz_s": df_max},
        )

    if "vlbi_baseline_m" in obs:
        b_norm = float(obs["vlbi_baseline_m"])
        tau_meas_s = float(obs["vlbi_delay_s"])
        tau_model_s = float(obs["vlbi_model_delay_s"])
        sigma_tau_s = float(obs.get("vlbi_sigma_delay_s", 1.0e-7))
        if abs(tau_meas_s) > (b_norm / C0) or abs(tau_meas_s - tau_model_s) > 3.0 * sigma_tau_s:
            return GateResult(
                "G3",
                GateVerdict.VETO,
                "vlbi_causal_delay_or_phase_center_mismatch",
            )
        if "vlbi_fringe_hz" in obs and "vlbi_model_fringe_hz" in obs:
            f_fringe = float(obs["vlbi_fringe_hz"])
            f_model = float(obs["vlbi_model_fringe_hz"])
            sigma_f = float(obs.get("vlbi_sigma_fringe_hz", 0.5))
            if abs(f_fringe - f_model) > 3.0 * sigma_f:
                return GateResult(
                    "G3",
                    GateVerdict.VETO,
                    "vlbi_astrometric_fringe_rate_mismatch",
                )

    df_bary = df_topo - float(obs.get("earth_los_drift_corr_hz_s", 0.0))
    return GateResult(
        "G3",
        GateVerdict.PASS,
        "topocentric_and_barycentric_kinematics_valid",
        {"df_topo_hz_s": round(df_topo, 6), "df_bary_hz_s": round(df_bary, 6)},
    )


def gate_g4_aerospace_mask(obs: dict[str, Any]) -> GateResult:
    omm_age_days = obs.get("omm_epoch_age_days")
    is_leo = bool(obs.get("nearest_sat_is_leo", True))
    if omm_age_days is None:
        return GateResult(
            "G4", GateVerdict.HOLD, "blocker:missing_historical_spacetrack_gp_history"
        )
    max_age = 2.0 if is_leo else 7.0
    if abs(float(omm_age_days)) > max_age:
        return GateResult(
            "G4",
            GateVerdict.HOLD,
            f"blocker:stale_omm_epoch(|dt|={abs(float(omm_age_days)):.2f}d>{max_age}d)",
        )

    f_hz = float(obs["f_obs_hz"])
    f_mhz = f_hz / 1.0e6
    dish_m = float(obs.get("dish_diameter_m", 100.0))
    hpbw_deg = math.degrees(1.22 * (C0 / f_hz) / dish_m)

    dt_d = abs(float(omm_age_days))
    dx_along_m = math.sqrt(
        1000.0**2 + (1800.0 * dt_d) ** 2 + (0.5 * 1.6e-7 * (dt_d * 86400.0) ** 2) ** 2
    )
    slant_m = float(obs.get("nearest_sat_range_m", 550_000.0))
    sigma_psi_deg = math.degrees(math.atan2(dx_along_m, slant_m)) if is_leo else 0.03

    psi_sat_deg = float(obs.get("nearest_sat_sep_deg", 180.0))
    zone_a_deg = max(5.0 * hpbw_deg, 1.5) + 3.0 * sigma_psi_deg
    if psi_sat_deg <= zone_a_deg:
        return GateResult(
            "G4",
            GateVerdict.VETO,
            f"zone_a_satellite_cone_hit(psi={psi_sat_deg:.3f}<={zone_a_deg:.3f}deg)",
            {"psi_sat_deg": round(psi_sat_deg, 4), "zone_a_deg": round(zone_a_deg, 4)},
        )

    in_sat_dl = any(
        lo <= f_mhz <= hi
        for lo, hi in (
            (3700.0, 4200.0),
            (5090.0, 5250.0),
            (6700.0, 7075.0),
            (7250.0, 7750.0),
            (8025.0, 8500.0),
            (10700.0, 11700.0),
        )
    )
    if psi_sat_deg <= 15.0 and in_sat_dl and bool(obs.get("sat_radial_doppler_match", False)):
        return GateResult(
            "G4",
            GateVerdict.VETO,
            "zone_b_sidelobe_satellite_kinematic_match",
            {"psi_sat_deg": round(psi_sat_deg, 4), "f_mhz": round(f_mhz, 3)},
        )

    if obs.get("adsb_horizon_checked") is not True:
        return GateResult(
            "G4",
            GateVerdict.HOLD,
            "blocker:missing_archival_adsb_trino_or_adsblol_coverage",
        )

    in_airborne_radar = any(
        lo <= f_mhz <= hi
        for lo, hi in (
            (5350.0, 5470.0),
            (8750.0, 8850.0),
            (9000.0, 9200.0),
            (9300.0, 9500.0),
        )
    )
    if bool(obs.get("aircraft_above_horizon", False)) and (
        in_airborne_radar or bool(obs.get("aircraft_doppler_match", False))
    ):
        return GateResult("G4", GateVerdict.VETO, "airborne_cx_radar_or_doppler_veto")

    return GateResult(
        "G4",
        GateVerdict.PASS,
        "aerospace_orbital_and_airborne_masks_clear",
        {
            "psi_sat_deg": round(psi_sat_deg, 4),
            "zone_a_deg": round(zone_a_deg, 4),
            "omm_age_days": round(dt_d, 4),
        },
    )


def gate_g5_space_weather_and_roti(obs: dict[str, Any]) -> GateResult:
    for key in (
        "kp_index",
        "solar_sfu_interp",
        "solar_elongation_deg",
        "roti_tecu_min",
        "rinex_cadence",
    ):
        if obs.get(key) is None:
            return GateResult(
                "G5", GateVerdict.HOLD, f"blocker:missing_space_weather_field:{key}"
            )

    kp = float(obs["kp_index"])
    if kp >= 5.0:
        return GateResult("G5", GateVerdict.VETO, f"geomagnetic_storm_veto(Kp={kp:.2f}>=5.0)")

    psi_sun = float(obs["solar_elongation_deg"])
    f_hz = float(obs["f_obs_hz"])
    min_sun_deg = 5.0 if f_hz < 7.0e9 else 3.0
    if psi_sun < min_sun_deg:
        return GateResult(
            "G5",
            GateVerdict.VETO,
            f"inner_solar_exclusion_cone(psi_sun={psi_sun:.2f}<{min_sun_deg}deg)",
        )

    xrsb = float(obs.get("goes_xrsb_w_m2", 0.0))
    if int(obs.get("goes_xrsb_flags", 0)) != 0:
        return GateResult("G5", GateVerdict.HOLD, "blocker:goes_xrsb_bad_quality_flag")
    if psi_sun < 90.0 and xrsb >= 1.0e-5:
        return GateResult(
            "G5", GateVerdict.VETO, f"sunlit_goes_m_x_flare_veto(xrsb={xrsb:.2e}W/m2)"
        )

    g_dbi = (32.0 - 25.0 * math.log10(max(psi_sun, 1.0))) if psi_sun <= 48.0 else -10.0
    g_lin = 10.0 ** (g_dbi / 10.0)
    lam = C0 / f_hz
    dt_sun_k = (float(obs["solar_sfu_interp"]) * 1.0e-22 * (lam**2) * g_lin) / (
        8.0 * math.pi * KB
    )
    tsys_k = float(obs.get("t_sys_k", 22.0))
    if dt_sun_k >= 0.10 * tsys_k:
        return GateResult(
            "G5",
            GateVerdict.VETO,
            f"itu_s465_solar_sidelobe_contamination(dT_sun={dt_sun_k:.2f}K)",
            {"dT_sun_K": round(dt_sun_k, 4), "t_sys_k": tsys_k},
        )

    if not bool(obs.get("gnss_cycle_slip_screened", False)):
        return GateResult(
            "G5", GateVerdict.HOLD, "blocker:unscreened_gnss_carrier_phase_cycle_slips"
        )

    cadence = str(obs["rinex_cadence"]).upper()
    roti_val = float(obs["roti_tecu_min"])
    roti_limit = 0.500 if cadence == "01S" else 0.142
    if roti_val >= roti_limit:
        return GateResult(
            "G5",
            GateVerdict.VETO,
            f"gnss_roti_scintillation_veto({roti_val:.3f}>={roti_limit:.3f}@{cadence})",
            {"roti_tecu_min": round(roti_val, 4), "roti_limit": roti_limit, "cadence": cadence},
        )

    return GateResult(
        "G5",
        GateVerdict.PASS,
        "space_weather_solar_sidelobe_and_roti_quiet",
        {
            "kp_index": round(kp, 3),
            "dT_sun_K": round(dt_sun_k, 4),
            "psi_sun_deg": round(psi_sun, 2),
            "roti_tecu_min": round(roti_val, 4),
            "rinex_cadence": cadence,
        },
    )


def _kim_powers_max_bicoherence(
    z_iq: NDArray[np.complex128], seg_len: int = 128
) -> tuple[float, int, int]:
    n = len(z_iq)
    step = seg_len // 2
    starts = list(range(0, n - seg_len + 1, step))
    m_seg = len(starts)
    if m_seg < 15:
        raise ValueError("HOLD:insufficient_iq_samples_for_bicoherence_segments")

    win = np.hanning(seg_len)
    q = seg_len // 4
    idx = np.arange(1, q)
    k_sum = idx[:, None] + idx[None, :]

    num_b: NDArray[np.complex128] = np.zeros((len(idx), len(idx)), dtype=np.complex128)
    den_1: NDArray[np.float64] = np.zeros((len(idx), len(idx)), dtype=np.float64)
    den_2: NDArray[np.float64] = np.zeros((len(idx), len(idx)), dtype=np.float64)

    for st in starts:
        seg = (z_iq[st : st + seg_len] - np.mean(z_iq[st : st + seg_len])) * win
        xf = np.fft.fft(seg)
        prod = xf[idx][:, None] * xf[idx][None, :]
        x12 = xf[k_sum]
        num_b += prod * np.conj(x12)
        den_1 += np.abs(prod) ** 2
        den_2 += np.abs(x12) ** 2

    b2_grid = (np.abs(num_b) ** 2) / (den_1 * den_2 + 1e-15)
    tri_mask = np.triu(np.ones_like(b2_grid, dtype=bool))
    n_tri = int(np.sum(tri_mask))
    return float(np.max(b2_grid[tri_mask])), m_seg, n_tri


def gate_g6_iq_coherence_bicoherence_stokes(obs: dict[str, Any]) -> GateResult:
    if not bool(obs.get("has_complex_raw_iq", False)) or int(obs.get("nifs", 1)) < 4:
        return GateResult(
            "G6",
            GateVerdict.HOLD,
            "blocker:archival_stokes_I_only_no_complex_raw_IQ",
        )

    z_dechirped = np.asarray(obs["dechirped_iq"], dtype=np.complex128)
    n_blks = 48
    blk_len = len(z_dechirped) // n_blks
    if blk_len < 8:
        return GateResult(
            "G6", GateVerdict.HOLD, "blocker:iq_record_too_short_for_48_phase_blocks"
        )

    blks = z_dechirped[: n_blks * blk_len].reshape(n_blks, blk_len).mean(axis=1)
    v_phi = float(1.0 - np.abs(np.mean(blks / (np.abs(blks) + 1e-15))))
    ph_unwrapped = np.unwrap(np.angle(blks))
    lags = np.array([1.0, 2.0, 4.0, 8.0, 12.0], dtype=np.float64)
    lag_vars = np.array(
        [
            float(np.mean((ph_unwrapped[int(lag) :] - ph_unwrapped[: -int(lag)]) ** 2))
            for lag in lags
        ],
        dtype=np.float64,
    )
    d_wiener = float(max(0.0, float(np.polyfit(lags, lag_vars, 1)[0])))

    if v_phi >= 0.05 or d_wiener >= 0.02:
        return GateResult(
            "G6",
            GateVerdict.VETO,
            f"unpinned_phase_diffusion(V_phi={v_phi:.4f},D_wiener={d_wiener:.4f})",
            {"V_phi": round(v_phi, 4), "D_wiener": round(d_wiener, 4)},
        )

    try:
        b2_max, m_seg, n_tri = _kim_powers_max_bicoherence(z_dechirped)
    except ValueError as exc:
        return GateResult("G6", GateVerdict.HOLD, str(exc))

    b2_crit = 1.0 - (1.0 - (0.999 ** (1.0 / float(n_tri)))) ** (1.0 / float(m_seg - 1))
    if b2_max >= b2_crit:
        return GateResult(
            "G6",
            GateVerdict.VETO,
            f"nonlinear_im3_drfm_bicoherence(b2={b2_max:.3f}>={b2_crit:.3f})",
            {"b2_max": round(b2_max, 4), "b2_crit": round(b2_crit, 4), "M": m_seg},
        )

    subband_freqs_hz = np.asarray(obs.get("subband_freqs_hz", []), dtype=np.float64)
    chi2_red_val: float | None = None
    if len(subband_freqs_hz) >= 4:
        lam2 = (C0 / subband_freqs_hz) ** 2
        if (float(np.max(lam2) - np.min(lam2)) >= 5.0e-4) and float(
            obs.get("lin_pol_frac", 0.0)
        ) >= 0.15:
            stokes_q = np.asarray(obs["subband_stokes_q"], dtype=np.float64)
            stokes_u = np.asarray(obs["subband_stokes_u"], dtype=np.float64)
            sigma_chi = np.asarray(
                obs.get("subband_sigma_chi_rad", np.full_like(lam2, 0.02)),
                dtype=np.float64,
            )
            chi = 0.5 * np.unwrap(np.arctan2(stokes_u, stokes_q) * 2.0)
            weights = 1.0 / np.maximum(sigma_chi, 1e-4)
            rm_hat, chi0_hat = np.polyfit(lam2, chi, 1, w=weights)
            chi2_red_val = float(
                np.sum(((chi - (chi0_hat + rm_hat * lam2)) / sigma_chi) ** 2)
                / max(1, len(lam2) - 2)
            )
            if chi2_red_val > 2.5:
                return GateResult(
                    "G6",
                    GateVerdict.VETO,
                    f"non_dispersive_stokes_scrambling(chi2_red={chi2_red_val:.2f})",
                    {"chi2_red": round(chi2_red_val, 3), "rm_hat": round(float(rm_hat), 3)},
                )
        elif obs.get("parallactic_stokes_locked_to_feed") is True:
            return GateResult(
                "G6",
                GateVerdict.VETO,
                "narrowband_polarization_fixed_to_local_feed_cabin",
            )
    elif obs.get("parallactic_stokes_locked_to_feed") is True:
        return GateResult(
            "G6",
            GateVerdict.VETO,
            "narrowband_polarization_fixed_to_local_feed_cabin",
        )

    out_metrics: dict[str, Any] = {
        "V_phi": round(v_phi, 4),
        "D_wiener": round(d_wiener, 4),
        "b2_max": round(b2_max, 3),
        "b2_crit": round(b2_crit, 3),
    }
    if chi2_red_val is not None:
        out_metrics["chi2_red"] = round(chi2_red_val, 3)

    return GateResult(
        "G6",
        GateVerdict.PASS,
        "unconfirmed_signal_of_interest_pending_epoch2_reobservation",
        out_metrics,
    )
