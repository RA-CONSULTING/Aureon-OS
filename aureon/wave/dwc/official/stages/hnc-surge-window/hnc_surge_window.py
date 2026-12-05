"""
Surge windows in the HNC + QIM loop, found by QGITA and used to time amplification.

Definitions taken from Gary Leckey's research:
  Lumina subsystem paper: "the Surge Window is the targeted operating regime where Lumina's net gain is
      exactly balanced by losses ... dI/dt = (G - L) I, in the Surge Window G ~ L"; hard cap 15 kW.
  HNC whitepaper: "a natural surge window - a period when the cavity's damping was reduced and its
      susceptibility to harmonic injection increased".

Model (extends stages/hnc-qim-calibration): 16 emitters -> obsidian stack -> 16 pickups
-> Coherent Field Stabilisers (16 phases, HNC-tuned) -> gain stage -> back to emitters; oracle on every pass.
Loop operator L = g * O * Phi * P/||P||   (g = net loop gain incl. 50% coupler; g < 1 always stable).
If the spectral radius of L reaches 1 the loop lases: the gain clamp (15 kW) holds the power and the
output is the loop's own dominant mode, independent of the input (computation lost).

Stage 1  Surge map: success and build-up vs g (0 .. 1.6); HNC trained at each g, and trained once at g=0.64.
Stage 2  Time domain: loop loss drifts (slow AR(1), log-normal), so the net gain at fixed pump wanders and
         surge windows (G ~ L, below threshold) open and close. A weak probe gives a noisy telemetry feed.
         QGITA (Aureon-OS QGITAMarketAnalyzer, unmodified) watches the feed; amplification bursts
         (10% duty-equivalent energy) are fired on its flags. Compared at equal number of bursts with
         random, periodic, trailing-90th-percentile threshold, and hindsight oracle timing, plus
         "surge-sized" bursts where the pump is scaled from telemetry to hold g at the surge target.
Pre-registered pass criteria (Stage 2), per task and N, 8 seeds:
  S1  QGITA timing beats matched random timing in mean success per burst (Wilcoxon p < 0.01)
  S2  QGITA timing is at least as good as the simple threshold baseline
  S3  surge-sized amplification beats fixed-pump amplification
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import sys, json, time
import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, "stages/hnc-obsidian-sim")
sys.path.insert(0, "stages/hnc-quantum-benchmark")
sys.path.insert(0, "stages/hnc-qim-calibration")
sys.path.insert(0, "stages/hnc-fwm-injection")
import hnc_obsidian_sim as S
import hnc_quantum_benchmark as QB
import hnc_qim_calibration as QC

OUT = "stages/hnc-surge-window"
G_GRID = [0.0, 0.3, 0.5, 0.64, 0.75, 0.85, 0.9, 0.95, 1.0, 1.1, 1.25, 1.6]
T_STEPS, WIN, BURST_FRAC = 1200, 180, 0.10


class Loop:
    def __init__(self, seed, material, task, N):
        self.lm = QC.LoopModel(seed, material, N)
        self.Pn = self.lm.P / np.linalg.norm(self.lm.P, 2)
        self.M = 2 ** N
        self.ph_or, self.ans = QB.instances(task, N)
        self.group = self.lm.group
        self.rng = np.random.default_rng(seed + 17)

    def solve(self, g, src, stab):
        """Return per-instance detector intensities (M,M), build-up (M,), lasing flags (M,)."""
        M = self.M
        s = np.exp(1j * src[self.group]); I = np.zeros((M, M)); B = np.zeros(M); las = np.zeros(M, bool)
        for b in range(M):
            O = np.exp(1j * self.ph_or[b][self.group])
            L = g * (O[:, None] * np.exp(1j * stab)[:, None] * self.Pn)
            if g > 0:
                ev, V = np.linalg.eig(L); k = np.argmax(np.abs(ev)); lam = abs(ev[k])
            else:
                lam = 0.0
            if lam >= 1.0:
                a = V[:, k] * np.sqrt(16.0); las[b] = True; B[b] = np.inf
            else:
                a = np.linalg.solve(np.eye(16) - L, O * s); B[b] = np.sum(np.abs(a) ** 2) / 16.0
            c = 0.5 if g > 0 else 1.0
            I[b] = c * np.real(np.einsum("j,mjk,k->m", a.conj(), self.lm.Q, a))
        return I, B, las

    def success(self, g, src, stab, noise=True):
        I, B, las = self.solve(g, src, stab)
        if noise:
            I = np.maximum(I + self.rng.normal(0, S.SIG_DET, I.shape), 0)
        p = I[np.arange(self.M), self.ans] / (I.sum(1) + 1e-12)
        return p, B, las

    def train(self, g, cycles=400, seed=0, init=None):
        M = self.M; p = np.zeros(M + 16) if init is None else np.concatenate(init); v = np.zeros_like(p); hr = np.random.default_rng(seed + 11)
        J = lambda q: float(self.success(g, q[:M], q[M:])[0].mean())
        for _ in range(cycles):
            d = 0.3 * hr.choice([-1.0, 1.0], len(p))
            Jp, Jm = J(p + d), J(p - d)
            gr = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
            v = 0.82 * v + 1.5 * gr * d; p = p + 0.72 * v
        return p[:M], p[M:]


def stage1(args):
    seed, material, task, N = args
    lp = Loop(seed, material, task, N)
    out = {"fixed": {}, "tracked": {}}
    src0, stab0 = lp.train(0.64, seed=seed)
    for g in G_GRID:
        p, B, las = lp.success(g, src0, stab0, noise=False)
        out["fixed"][g] = dict(success=float(p.mean()), buildup=float(np.mean(np.where(las, np.nan, B))) if not las.all() else None,
                               lasing_frac=float(las.mean()))
        sg, tg = lp.train(g, cycles=250, seed=seed + 1, init=(src0, stab0))
        p, B, las = lp.success(g, sg, tg, noise=False)
        out["tracked"][g] = dict(success=float(p.mean()), lasing_frac=float(las.mean()))
    return args, out


# ------------------------------------ Stage 2 ------------------------------------
def loss_drift(rng, T):
    """log loop transmission: slow AR(1) (tau ~ 40 steps) + rare damping dips (natural surge windows)."""
    x = np.zeros(T); a = np.exp(-1 / 40)  # noqa
    for t in range(1, T):
        x[t] = a * x[t - 1] + np.sqrt(1 - a * a) * 0.12 * rng.normal()
    dips = np.zeros(T)
    for t0 in rng.choice(T, 8, replace=False):
        w = rng.integers(10, 30); dips[t0:t0 + w] += 0.15 * np.hanning(min(w, T - t0))
    return np.exp(x + dips)                     # multiplies loop gain


def stage2(args):
    seed, material, task, N = args
    rng = np.random.default_rng(seed + 101)
    lp = Loop(seed, material, task, N)
    src, stab = lp.train(0.64, cycles=400, seed=seed)
    src, stab = lp.train(0.95, cycles=200, seed=seed + 1, init=(src, stab))
    gg = np.linspace(0, 1.8, 73)
    tab = [lp.success(g, src, stab, noise=False) for g in gg]
    succ = np.array([t[0].mean() for t in tab]); lasf = np.array([t[2].mean() for t in tab])
    ok = lasf == 0
    g_star = float(gg[ok][np.argmax(succ[ok])])            # surge edge: best success with no instance lasing
    g_target = 0.97 * g_star
    S_of = lambda g: np.interp(g, gg, succ)
    ell = loss_drift(rng, T_STEPS)
    g_fixed = g_target / np.median(ell)
    g_t = g_fixed * ell
    probe = 0.2 * g_t
    feed = 1 / (1 - probe ** 2) + rng.normal(0, 0.004, T_STEPS)
    ell_hat = np.sqrt(np.clip(1 - 1 / np.maximum(feed, 1.0001), 1e-6, None)) / (0.2 * g_fixed)
    t0 = WIN; Tn = T_STEPS - t0; K = int(BURST_FRAC * Tn)
    from hnc_fwm_injection_sim import qgita_series
    qg = {nm: qgita_series(fn(feed)) for nm, fn in
          (("zscore", lambda f: (f - f.mean()) / f.std()), ("x100+100", lambda f: 100 * f + 100))}
    trig, conf, light = qg["zscore"]
    gt = g_t[t0:]
    res = dict(g_star=g_star, g_target=g_target, frac_time_lasing=float(np.mean(np.interp(gt, gg, lasf) > 0)),
               frac_time_in_window=float(np.mean(np.abs(gt - g_star) < 0.1 * g_star) ))
    q_idx = np.where(trig[t0:])[0]
    res["n_qgita"] = int(len(q_idx))
    def score(idx, sized=False):
        if len(idx) == 0:
            return None
        g = np.full(len(idx), g_target) * (ell[t0:][idx] / ell_hat[t0:][idx]) if sized else gt[idx]
        return float(np.mean(S_of(g)))
    def matched(idx):
        own = score(idx)
        null = [score(rng.choice(Tn, len(idx), replace=False)) for _ in range(300)] if len(idx) else [np.nan]
        return dict(n=int(len(idx)), success=own, random=float(np.mean(null)),
                    pct=float(np.mean(np.array(null) < own)) if own is not None else None)
    res["qgita"] = matched(q_idx)
    res["n_qgita_x100"] = int(qg["x100+100"][0][t0:].sum())
    res["qgita_x100"] = matched(np.where(qg["x100+100"][0][t0:])[0])
    res["qgita_lighthouse_top10"] = matched(np.argsort(-light[t0:])[:K])
    res["series"] = None
    th = np.array([i for i in range(Tn) if feed[t0 + i] > np.quantile(feed[t0 + i - WIN:t0 + i], 0.90)], int)
    res["threshold"] = matched(th)
    ghat = g_fixed * ell_hat[t0:] / g_star
    res["window_band"] = matched(np.where((ghat > 0.88) & (ghat < 1.0))[0])
    res["periodic"] = matched(np.arange(0, Tn, 10))
    res["oracle"] = matched(np.argsort(-np.abs(S_of(gt)))[:K])
    res["random_fixed_pump"] = float(np.mean([score(rng.choice(Tn, K, replace=False)) for _ in range(300)]))
    res["surge_sized_random"] = float(np.mean([score(rng.choice(Tn, K, replace=False), sized=True) for _ in range(300)]))
    res["surge_sized_qgita"] = score(q_idx, sized=True)
    res["no_loop"] = float(S_of(0.0))
    if seed == 42 and task == "Grover1" and N == 2:
        res["series"] = dict(g=g_t.tolist(), feed=feed.tolist(), trig=trig.astype(int).tolist(),
                             light=light.tolist(), g_star=g_star)
    res["curve"] = dict(g=gg.tolist(), success=succ.tolist(), lasing=lasf.tolist())
    return args, res


if __name__ == "__main__":
    from multiprocessing import Pool
    t0 = time.time()
    SEEDS = list(range(42, 50))
    R = {}
    jobs1 = [(s, m, t, N) for s in SEEDS for m in ("obsidian", "quartz") for t in ("BV", "Grover1") for N in (2, 3)]
    with Pool(8) as pool:
        out1 = pool.map(stage1, jobs1, chunksize=1)
    print("stage1", round(time.time() - t0), flush=True)
    st1 = {}
    for (s, m, t, N), o in out1:
        for mode in ("fixed", "tracked"):
            for g, d in o[mode].items():
                st1.setdefault(f"{m}|{t}|{N}|{mode}|{g}", []).append(d)
    R["stage1"] = {k: dict(success=float(np.mean([d["success"] for d in v])),
                           sd=float(np.std([d["success"] for d in v], ddof=1)),
                           lasing_frac=float(np.mean([d["lasing_frac"] for d in v]))) for k, v in st1.items()}
    jobs2 = [(s, "obsidian", t, N) for s in SEEDS for t in ("BV", "Grover1") for N in (2, 3)]
    with Pool(8) as pool:
        out2 = pool.map(stage2, jobs2, chunksize=1)
    print("stage2", round(time.time() - t0), flush=True)
    st2 = {}
    for (s, m, t, N), o in out2:
        st2.setdefault(f"{t}|{N}", []).append(o)
    R["stage2_raw"] = {k: [{kk: vv for kk, vv in o.items() if kk != "series"} for o in v] for k, v in st2.items()}
    summ = {}
    for k, v in st2.items():
        q = [o["qgita"] for o in v if o["qgita"]["success"] is not None]
        d = dict(n_seeds=len(v), qgita_fired_seeds=len(q),
                 mean_qgita_bursts=float(np.mean([o["n_qgita"] for o in v])),
                 mean_qgita_x100_bursts=float(np.mean([o["n_qgita_x100"] for o in v])),
                 g_star=float(np.mean([o["g_star"] for o in v])),
                 frac_time_lasing=float(np.mean([o["frac_time_lasing"] for o in v])),
                 frac_time_in_window=float(np.mean([o["frac_time_in_window"] for o in v])))
        for key in ("qgita", "qgita_x100", "qgita_lighthouse_top10", "threshold", "window_band", "periodic", "oracle"):
            xs = [o[key] for o in v if o[key]["success"] is not None]
            d[key] = float(np.mean([x["success"] for x in xs])) if xs else None
            d[key + "_vs_random"] = float(np.mean([x["success"] - x["random"] for x in xs])) if xs else None
            if len(xs) >= 6:
                diff = [x["success"] - x["random"] for x in xs]
                d[key + "_p"] = float(wilcoxon(diff, alternative="greater").pvalue) if any(diff) else 1.0
        for key in ("random_fixed_pump", "surge_sized_random", "no_loop"):
            d[key] = float(np.mean([o[key] for o in v]))
        sq = [o["surge_sized_qgita"] for o in v if o["surge_sized_qgita"] is not None]
        d["surge_sized_qgita"] = float(np.mean(sq)) if sq else None
        d["S3_p"] = float(wilcoxon([o["surge_sized_random"] - o["random_fixed_pump"] for o in v], alternative="greater").pvalue)
        summ[k] = d
    R["stage2"] = summ
    R["series_example"] = next(o["series"] for o in st2["Grover1|2"] if o["series"])
    R["runtime_s"] = time.time() - t0
    json.dump(R, open(f"{OUT}/results.json", "w"), indent=1, default=float)
    for f in ("miner_brain.log", "qgita.log"):
        if os.path.exists(f): os.remove(f)
    print(json.dumps(summ, indent=1))
