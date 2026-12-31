"""
HNC four-wave-mixing double-slit chain: WHEN, WHERE and WHAT harmonics to inject.

Chain tested (each stage mapped to the Aureon-OS code where it exists):
  HNC          closed-loop phase control of pump/signal emitters at two slits
               (perturb -> read receivers -> update, memory 0.82)
  FWM          idler f_i = 2 f_p - f_s generated in Fe3O4-bearing obsidian
  Casimir      aureon/vault/casimir_quantifier.py is a drift meter between the
               present state and a tau-delayed state; used here the same way on
               the receiver feed (low drift = stable = amplify)
  Kelly        aureon/wisdom/aureon_qgita.py kelly_criterion(p, R) * KELLY_MULTIPLIER
               with p = 0.55*confidence, R = 1.5 + confidence (RiskManager.evaluate)
  QGITA        aureon.wisdom.aureon_qgita_framework.QGITAMarketAnalyzer, unmodified,
               run on a rolling 180-sample window of the receiver feed
  Auris        the 9 Auris node tones (aureon_qgita.py CONFIG FREQ_*), mapped into
               the 2-10 GHz band by f = 5 GHz * f_node / f_ref (f_ref = 528 or 432 Hz)
  Contact stack  not defined in Aureon-OS; modelled as plates pressed together
               (50 um residual air gap) and compared with gapped stack and monolith.

Physics: 1D transfer-matrix fields (all multiple reflections and Bragg effects
included) at pump, signal and idler; idler output by reciprocity
  t_i  ~  w_i * integral_glass  E_p(z)^2 E_s(z)* E_i_rev(z) dz
(undepleted pump; Fe3O4 gamma uniform -> cancels in all comparisons).
Two slits far field gives the double-slit idler pattern with phase 2phi_p - phi_s.

Energy rule for amplification: every strategy spends the SAME total drive energy.
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import sys, json, time
import numpy as np
from scipy.stats import wilcoxon

AOS = os.environ.get("AUREON_OS", "Aureon-OS")
sys.path.insert(0, AOS)
from aureon.wisdom.aureon_qgita_framework import QGITAMarketAnalyzer
from aureon.wisdom.aureon_qgita import kelly_criterion, CONFIG as QCFG

OUT = "stages/hnc-fwm-injection"
C0 = 299792458.0
EPS, TAND = 6.0, 1e-2
N_G = np.sqrt(EPS) * (1 + 0.5j * TAND)
D_PLATE, N_PLATES = 0.010, 5
DF = 25e6
FGRID = np.arange(0.5e9, 18.0e9 + DF / 2, DF)
BAND = (2e9, 10e9)
NZ = 100

AURIS_HZ = {k[5:].title(): v for k, v in QCFG.items() if k.startswith("FREQ_")}

GEOMS = {
    "gapped (3 cm air)": ("stack", 0.03),
    "contact (50 um)": ("stack", 50e-6),
    "monolith 5 cm": ("mono", 0.0),
}


def layers_for(kind, gap, dd=None):
    dd = np.zeros(N_PLATES) if dd is None else dd
    if kind == "mono":
        return [(N_G, N_PLATES * D_PLATE + dd.sum(), True)]
    L = []
    for i in range(N_PLATES):
        L.append((N_G, D_PLATE + dd[i], True))
        if i < N_PLATES - 1:
            L.append((1.0 + 0j, gap, False))
    return L


def tmm_fields(layers, f):
    """Fields inside glass layers for unit incidence from the left. f: (nf,)."""
    k0 = 2 * np.pi * f / C0
    ns = [1.0 + 0j] + [l[0] for l in layers] + [1.0 + 0j]
    ds = [0.0] + [l[1] for l in layers] + [0.0]
    nf = len(f)
    M = np.tile(np.eye(2, dtype=complex), (nf, 1, 1))
    mats = []
    for j in range(len(ns) - 1):
        kj, kj1 = ns[j] * k0, ns[j + 1] * k0
        ph = np.exp(1j * kj * ds[j])
        r = kj / kj1
        T = np.empty((nf, 2, 2), complex)
        T[:, 0, 0] = 0.5 * (1 + r) * ph; T[:, 0, 1] = 0.5 * (1 - r) / ph
        T[:, 1, 0] = 0.5 * (1 - r) * ph; T[:, 1, 1] = 0.5 * (1 + r) / ph
        mats.append(T)
        M = T @ M
    r0 = -M[:, 1, 0] / M[:, 1, 1]
    AB = np.stack([np.ones(nf, complex), r0], 1)
    out, j_layer = [], 0
    for j in range(len(ns) - 1):
        AB = np.einsum("fij,fj->fi", mats[j], AB)
        if j + 1 <= len(layers):
            n, d, glass = layers[j]
            if glass:
                z = (np.arange(NZ) + 0.5) / NZ * d
                kz = (n * k0)[:, None] * z[None, :]
                out.append(AB[:, :1] * np.exp(1j * kz) + AB[:, 1:] * np.exp(-1j * kz))
    t = AB[:, 0]
    return out, t


def stack_fields(layers):
    fwd, t = tmm_fields(layers, FGRID)
    rev, _ = tmm_fields(layers[::-1], FGRID)
    rev = [r[:, ::-1] for r in rev[::-1]]          # mirror back to forward coordinates
    dz = np.array([l[1] / NZ for l in layers if l[2]])
    return fwd, rev, t, dz


def fidx(f):
    return np.rint((np.asarray(f) - FGRID[0]) / DF).astype(int)


def fwm_amp(fields, fp, fs, per_plate=False):
    """Complex idler amplitude (arb. units, common constant) for pump fp, signal fs."""
    fwd, rev, _, dz = fields
    ip, is_, ii = fidx(fp), fidx(fs), fidx(2 * np.asarray(fp) - np.asarray(fs))
    wi = 2 * np.pi * FGRID[ii] / C0
    parts = [wi[..., None] * (fw[ip] ** 2 * np.conj(fw[is_]) * rv[ii]) * d
             for fw, rv, d in zip(fwd, rev, dz)]
    parts = np.stack([p.sum(-1) for p in parts], -1)
    return parts if per_plate else parts.sum(-1)


def efficiency_map(fields):
    fb = FGRID[(FGRID >= BAND[0] - 1) & (FGRID <= BAND[1] + 1)]
    FP, FS = np.meshgrid(fb, fb, indexing="ij")
    FI = 2 * FP - FS
    ok = (FI >= BAND[0]) & (FI <= BAND[1]) & (np.abs(FP - FS) >= 100e6)
    E = np.full(FP.shape, np.nan)
    for a in range(len(fb)):
        m = ok[a]
        if m.any():
            E[a, m] = np.abs(fwm_amp(fields, FP[a, m], FS[a, m])) ** 2
    return fb, E


def auris_tones(fref):
    return {k: float(np.rint(5e9 * v / fref / DF) * DF) for k, v in AURIS_HZ.items()}


def best_pair(fb, E, tones):
    """Best valid (pump, signal) pair among tones, read from the efficiency map."""
    idx = np.rint((np.asarray(tones) - fb[0]) / DF).astype(int)
    sub = E[np.ix_(idx, idx)]
    if np.all(np.isnan(sub)):
        return (0.0, None), []
    a, b = np.unravel_index(np.nanargmax(sub), sub.shape)
    return (float(sub[a, b]), (float(tones[a]), float(tones[b]))), sub[~np.isnan(sub)].tolist()


# ------------------------------ double slit + HNC -------------------------------
DET_TH = np.deg2rad([-15, -5, 5, 15]); TGT = 2
SLIT_S = 0.10
T_STEPS, WIN = 1500, 180
SIG_FEED = 0.02


class HNC:
    def __init__(self, rng, n=4, delta=0.3, gain=1.5, memory=0.82):
        self.rng, self.phi, self.v = rng, np.zeros(n), np.zeros(n)
        self.delta, self.gain, self.mem = delta, gain, memory
    def step(self, J):
        d = self.delta * self.rng.choice([-1.0, 1.0], len(self.phi))
        Jp, Jm = J(self.phi + d), J(self.phi - d)
        g = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        self.v = self.mem * self.v + self.gain * g * d
        self.phi = self.phi + (1 - self.mem) * self.v * 4


def idler_pattern(A, phases, fi):
    """phases = [phi_p1, phi_s1, phi_p2, phi_s2]; returns intensity at 4 detectors."""
    ki = 2 * np.pi * fi / C0
    psi1 = 2 * phases[0] - phases[1]
    psi2 = 2 * phases[2] - phases[3]
    E = A[0] * np.exp(1j * psi1) + A[1] * np.exp(1j * (psi2 + ki * SLIT_S * np.sin(DET_TH)))
    return np.abs(E) ** 2 / (abs(A[0]) + abs(A[1])) ** 2


def run_timeseries(seed, geom, fp, fs, drift_deg=1.0):
    rng = np.random.default_rng(seed)
    kind, gap = GEOMS[geom]
    A = np.array([fwm_amp(stack_fields(layers_for(kind, gap, rng.normal(0, 0.5e-3, N_PLATES))), fp, fs)
                  for _ in range(2)])
    fi = 2 * fp - fs
    hnc = HNC(np.random.default_rng(seed + 1))
    drift = np.zeros(4)
    eta, feed = np.zeros(T_STEPS), np.zeros(T_STEPS)
    for _ in range(300):                                    # calibration lock
        hnc.step(lambda ph: idler_pattern(A, ph, fi)[TGT] + rng.normal(0, SIG_FEED))
    for t in range(T_STEPS):
        drift += rng.normal(0, np.deg2rad(drift_deg), 4)
        hnc.step(lambda ph, _d=drift: idler_pattern(A, ph + _d, fi)[TGT] + rng.normal(0, SIG_FEED))
        eta[t] = idler_pattern(A, hnc.phi + drift, fi)[TGT]
        feed[t] = eta[t] + rng.normal(0, SIG_FEED)
    return eta, feed


def qgita_series(feed):
    trig, conf, light = np.zeros(len(feed), bool), np.full(len(feed), 0.5), np.zeros(len(feed))
    for t in range(WIN, len(feed)):
        a = QGITAMarketAnalyzer()
        for i, v in enumerate(feed[t - WIN:t]):
            a.feed_price(float(v), timestamp=float(i))
        o = a.analyze()
        if o.get("status") != "complete":
            continue
        s2 = o["stage2"]
        light[t] = float(s2["current_lighthouse_intensity"])
        conf[t] = float(o["signals"]["confidence"])
        trig[t] = bool(o["signals"]["structural_event"]) or light[t] > float(s2["detection_threshold"])
    return trig, conf, light


def kelly_frac(conf):
    return np.array([kelly_criterion(0.55 * c, 1.5 + c) * QCFG["KELLY_MULTIPLIER"] for c in conf])


def output(eta, w):
    return float(np.sum(eta * w ** 3))


def bursts(T, idx, weights=None):
    """Baseline drive 1 everywhere + extra energy T spread over idx (by weights)."""
    w = np.ones(T)
    if len(idx) == 0:
        return None
    weights = np.ones(len(idx)) if weights is None else np.asarray(weights, float)
    if weights.sum() <= 0:
        return None
    w[idx] += T * weights / weights.sum()
    return w


QG_SCALINGS = {
    "raw": lambda f: f,
    "zscore": lambda f: (f - f.mean()) / f.std(),
    "x100+100": lambda f: 100 * f + 100,
}


def timing_eval(eta, feed, qg, rng, n_perm=300):
    T = len(eta); t0 = WIN
    e, f = eta[t0:], feed[t0:]
    Tn = len(e)
    res = {"constant": output(e, np.full(Tn, 2.0))}
    K10 = int(0.10 * Tn)
    def matched(idx, weights=None):
        w = bursts(Tn, idx, weights)
        if w is None:
            return None
        own = output(e, w)
        null = [output(e, bursts(Tn, rng.choice(Tn, len(idx), replace=False),
                                 None if weights is None else rng.permutation(weights)))
                for _ in range(n_perm)]
        return dict(n=len(idx), out=own, random_matched=float(np.mean(null)),
                    timing_gain=own / float(np.mean(null)),
                    concentration_gain=float(np.mean(null)) / res["constant"],
                    peak_drive=float(w.max()))
    res["periodic_10pct"] = matched(np.arange(0, Tn, 10))
    for nm, (trig, conf) in qg.items():
        q_idx = np.where(trig[t0:])[0]
        res[f"qgita[{nm}]"] = matched(q_idx)
        kf = kelly_frac(conf[t0:])
        res[f"qgita+kelly[{nm}]"] = matched(q_idx, kf[q_idx]) if len(q_idx) and kf[q_idx].sum() > 0 else None
        res[f"kelly_nonzero_steps[{nm}]"] = int((kf > 0).sum())
    # Casimir-style drift meter: |feed(t) - feed(t - tau)| on causal smoothed feed
    tau = 10
    sm = np.convolve(feed, np.ones(5) / 5, "same")
    drift = np.abs(sm - np.roll(sm, tau))[t0:]
    thr = np.quantile(np.abs(sm[tau:t0] - sm[:t0 - tau]), 0.10)
    res["casimir_low_drift"] = matched(np.where(drift < thr)[0])
    # conventional baseline: feed above its trailing 90th percentile
    th_idx = [i for i in range(Tn) if f[i] > np.quantile(feed[t0 + i - WIN:t0 + i], 0.90)]
    res["feed_threshold"] = matched(np.array(th_idx, int))
    res["oracle_top10"] = matched(np.argsort(e)[-K10:])
    return res


def two_x_signature(A, fi):
    sweep = np.linspace(0, 4 * np.pi, 400)
    idl = [idler_pattern(A, np.array([0, 0, s, 0]), fi)[TGT] for s in sweep]
    kp = 2 * np.pi * (fi) / C0
    lin = [abs(1 + np.exp(1j * (s + kp * SLIT_S * np.sin(DET_TH[TGT])))) ** 2 / 4 for s in sweep]
    return sweep, np.array(idl), np.array(lin)


if __name__ == "__main__":
    t0 = time.time()
    SEEDS = list(range(42, 52))
    R = {"auris_hz": AURIS_HZ}
    maps, best_global, auris = {}, {}, {}
    rng = np.random.default_rng(7)
    for g, (kind, gap) in GEOMS.items():
        fl = stack_fields(layers_for(kind, gap))
        fb, E = efficiency_map(fl)
        maps[g] = E
        a, b = np.unravel_index(np.nanargmax(E), E.shape)
        best_global[g] = dict(fp=fb[a], fs=fb[b], fi=2 * fb[a] - fb[b], eff=float(E[a, b]),
                              median=float(np.nanmedian(E)))
        FP, FS = np.meshgrid(fb, fb, indexing="ij")
        Es = np.where(np.abs(FP - FS) >= 1e9, E, np.nan)
        a2, b2 = np.unravel_index(np.nanargmax(Es), Es.shape)
        best_global[g]["best_sep_1GHz"] = dict(fp=fb[a2], fs=fb[b2], fi=2 * fb[a2] - fb[b2],
                                               eff=float(Es[a2, b2]))
        per = np.abs(fwm_amp(fl, fb[a], fb[b], per_plate=True)) ** 2
        best_global[g]["per_plate_share"] = (per / per.sum()).tolist()
        auris[g] = {}
        for fref in (528.0, 432.0):
            tones = [t for t in auris_tones(fref).values() if BAND[0] <= t <= BAND[1]]
            (bv, bp), allv = best_pair(fb, E, tones)
            nulls = []
            for _ in range(2000):
                rt = list(rng.choice(fb, len(tones), replace=False))
                nulls.append(best_pair(fb, E, rt)[0][0])
            nulls = np.array(nulls)
            auris[g][str(int(fref))] = dict(
                best_eff=bv, best_pair=bp, n_valid_pairs=len(allv),
                frac_of_global=bv / best_global[g]["eff"],
                percentile_vs_random_9_tone_sets=float((nulls < bv).mean() * 100),
                random_set_best_median=float(np.median(nulls)))
        print(g, best_global[g], auris[g], round(time.time() - t0), flush=True)
    R["what"] = dict(best_global=best_global, auris=auris)
    np.save(f"{OUT}/maps.npy", dict(fb=fb, maps=maps), allow_pickle=True)

    # time series on best geometry & best pair
    gbest = max(best_global, key=lambda g: best_global[g]["eff"])
    fp, fs = best_global[gbest]["fp"], best_global[gbest]["fs"]
    R["timing_geometry"] = gbest
    timing, sig = [], None
    for s in SEEDS:
        eta, feed = run_timeseries(s, gbest, fp, fs)
        qg = {}
        for nm, fn in QG_SCALINGS.items():
            trig, conf, light = qgita_series(fn(feed))
            qg[nm] = (trig, conf)
        timing.append(timing_eval(eta, feed, qg, np.random.default_rng(s + 99)))
        if s == SEEDS[0]:
            np.save(f"{OUT}/series_seed42.npy", dict(eta=eta, feed=feed,
                    **{f"trig_{k}": v[0] for k, v in qg.items()}), allow_pickle=True)
        print("seed", s, {k: (v["timing_gain"] if isinstance(v, dict) else v) for k, v in timing[-1].items()},
              round(time.time() - t0), flush=True)
    R["timing_per_seed"] = timing
    summ = {}
    keys = ["periodic_10pct"] + [f"{a}[{n}]" for n in QG_SCALINGS for a in ("qgita", "qgita+kelly")] + \
           ["casimir_low_drift", "feed_threshold", "oracle_top10"]
    for k in keys:
        vals = [d[k] for d in timing if d.get(k)]
        if not vals:
            summ[k] = dict(n_seeds_firing=0); continue
        tg = [v["timing_gain"] for v in vals]
        summ[k] = dict(n_seeds_firing=len(vals), mean_triggers=float(np.mean([v["n"] for v in vals])),
                       timing_gain_mean=float(np.mean(tg)), timing_gain_min=float(np.min(tg)),
                       timing_gain_max=float(np.max(tg)),
                       p_vs_random=float(wilcoxon(np.array(tg) - 1).pvalue) if len(tg) >= 6 and np.ptp(tg) > 0 else None,
                       concentration_gain_mean=float(np.mean([v["concentration_gain"] for v in vals])),
                       peak_drive_mean=float(np.mean([v["peak_drive"] for v in vals])))
    for n in QG_SCALINGS:
        summ[f"kelly_nonzero_steps_mean[{n}]"] = float(np.mean([d[f"kelly_nonzero_steps[{n}]"] for d in timing]))
    R["timing_summary"] = summ
    # 2x fringe signature
    kind, gap = GEOMS[gbest]
    fl = stack_fields(layers_for(kind, gap))
    A = np.array([fwm_amp(fl, fp, fs)] * 2)
    sw, idl, lin = two_x_signature(A, 2 * fp - fs)
    np.save(f"{OUT}/signature.npy", dict(sweep=sw, idler=idl, linear=lin), allow_pickle=True)
    R["runtime_s"] = time.time() - t0
    json.dump(R, open(f"{OUT}/results.json", "w"), indent=1, default=float)
    print("done", R["runtime_s"])
