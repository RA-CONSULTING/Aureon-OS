"""
HNC Diffractive Wave Computer v2: keep the wins, drop what didn't work, go after the quantum numbers.

KEPT   HNC (SPGD, momentum 0.82) as the controller, now training everything
       QIM contactless loop with HNC-tuned Coherent Field Stabilisers
       Surge-edge operation (loop gain held at 0.97 of the lasing edge, telemetry-sized pump)
DROPPED Fe3O4 nonlinearity (no effect at Lumina-calibrated strength), theta = pi/2 setpoint,
       raw QGITA timing, Auris tones, feed-threshold amplification, CHSH as a target (Bell bound)
ADDED  5 HNC-programmable phase planes (RIS, 64 pixels each, 1.25 cm) after each plate

Linear model: the stack is linear once the nonlinearity is dropped, so each segment is
pre-computed as a transfer matrix on a 512-point grid (2.3 mm, lambda/26) from the BPM.

Pass criteria (fixed before running), per N = 2, 3, 4, success = power fraction on the correct
detector (same metric as the quantum benchmark):
  V1  HNC-DWC v2 >= Google Willow on BV and on one-query Grover at every N
  V2  HNC-DWC v2 >= Quantinuum Helios (best device) on the same
  V3  Still >= Willow with 3-bit phase quantisation and 1 deg rms phase drift
Also reported: energy on the correct detector (fraction of emitted power), and the
material control (obsidian vs quartz vs air with the same planes).
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import sys, json, time
import numpy as np

sys.path.insert(0, "stages/hnc-obsidian-sim")
sys.path.insert(0, "stages/hnc-quantum-benchmark")
import hnc_obsidian_sim as S
import hnc_quantum_benchmark as QB

OUT = "stages/hnc-dwc-v2"
STRIDE = 4
XS = S.X[::STRIDE]; NS = len(XS)
NPIX, PIX_HALF = 64, 0.40
PIX = np.clip(((XS + PIX_HALF) / (2 * PIX_HALF / NPIX)).astype(int), -1, NPIX)
PIX[(XS < -PIX_HALF) | (XS >= PIX_HALF)] = -1
N_PLANES = 5


def plate(st, E, l):
    m = st.masks[l]; dz = S.D0 / S.N_SUB
    E = E * (1 + m * (st.t_face - 1))
    lin = np.exp(1j * S.K0 * ((st.n - 1) + 1j * st.kappa) * dz * m).astype(np.complex64)
    for _ in range(S.N_SUB):
        E = S.prop(E, dz) * lin
    E = E * np.exp(1j * S.K0 * ((st.n - 1) + 1j * st.kappa) * st.rough[l]).astype(np.complex64)
    return E * (1 + m * (st.t_face - 1))


def build_ops(seed, material):
    geom = "none" if material == "air" else "periodic"
    st = S.Stack(seed, "quartz" if material == "air" else material, geom, 0.0)
    def seg(Ein, k):
        if k == 0:
            return plate(st, S.prop(Ein, S.GAP), 0)
        if k < N_PLANES:
            return plate(st, S.prop(Ein, st.gaps[k - 1]), k)
        return S.prop(Ein, S.L_OUT)
    ops = []
    E = seg(S.G_EMIT.astype(np.complex64), 0)
    ops.append(E[:, ::STRIDE].T.copy())                      # (NS, 16)
    basis = np.zeros((NS, S.NX), np.complex64)
    for i in range(NS):
        basis[i, i * STRIDE:(i + 1) * STRIDE] = 1.0
    for k in range(1, N_PLANES + 1):
        cols = []
        for b0 in range(0, NS, 128):
            cols.append(seg(basis[b0:b0 + 128], k)[:, ::STRIDE])
        ops.append(np.concatenate(cols).T.copy())          # (NS, NS)
    return ops, st.P_in / STRIDE


class DWC:
    def __init__(self, seed, material, task, N):
        self.ops, self.Pin = build_ops(seed, material)
        self.M = 2 ** N
        self.D = QB.det_masks(self.M)[:, ::STRIDE].astype(float)      # (M, NS)
        self.ph_or, self.ans = QB.instances(task, N)
        g = np.repeat(np.arange(self.M), 16 // self.M)
        self.O = np.exp(1j * self.ph_or[:, g])                         # (B, 16)
        self.npar = 16 + N_PLANES * NPIX

    def planes(self, th):
        P = np.ones((N_PLANES, NS), complex)
        pp = th[16:].reshape(N_PLANES, NPIX)
        ok = PIX >= 0
        P[:, ok] = np.exp(1j * pp[:, PIX[ok]])
        return P

    def forward(self, th, keep=False):
        s = np.exp(1j * th[:16])
        E = self.ops[0] @ (self.O * s).T                               # (NS, B)
        P = self.planes(th); us = []
        for k in range(N_PLANES):
            u = P[k][:, None] * E; us.append(u)
            E = self.ops[k + 1] @ u
        return (E, us, s) if keep else E

    def metric(self, E):
        I = self.D @ (np.abs(E) ** 2) * S.DX * STRIDE / self.Pin        # (M, B) fraction of emitted power
        return I

    def success(self, th, noise=True, rng=None):
        I = self.metric(self.forward(th))
        if noise:
            I = np.maximum(I + rng.normal(0, S.SIG_DET, I.shape), 0)
        frac = I[self.ans, np.arange(self.M)] / (I.sum(0) + 1e-15)
        return frac, I[self.ans, np.arange(self.M)]

    def grad(self, th):
        E, us, s = self.forward(th, keep=True)
        I = self.metric(E); B = self.M
        Sb = I.sum(0); J = I[self.ans, np.arange(B)] / Sb
        c = S.DX * STRIDE / self.Pin
        Da = self.D[self.ans].T; Dall = self.D.sum(0)[:, None]
        G = c * (Da - J[None, :] * Dall) * E / Sb[None, :] / B          # dJ/dE*
        P = self.planes(th); gp = np.zeros((N_PLANES, NPIX))
        for k in reversed(range(N_PLANES)):
            Gu = self.ops[k + 1].conj().T @ G
            gx = -2 * np.imag(np.conj(Gu) * us[k]).sum(1)
            ok = PIX >= 0
            gp[k] = np.bincount(PIX[ok], gx[ok], NPIX)
            G = np.conj(P[k])[:, None] * Gu
        Ge = self.ops[0].conj().T @ G                                    # (16, B)
        z = np.conj(Ge) * (self.O * s).T
        gs = -2 * np.imag(z).sum(1)
        return J.mean(), np.concatenate([gs, gp.ravel()])


def hnc_train(d, iters, seed, delta=0.15, init=None, rng_noise=None):
    """Aureon HNC: perturb +/- delta, read, momentum 0.82, update. Reads are noisy detector readings."""
    hr = np.random.default_rng(seed)
    th = np.zeros(d.npar) if init is None else init.copy(); v = np.zeros_like(th)
    for it in range(iters):
        dl = delta * hr.choice([-1.0, 1.0], d.npar)
        Jp = d.success(th + dl, True, rng_noise)[0].mean(); Jm = d.success(th - dl, True, rng_noise)[0].mean()
        g = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        v = 0.82 * v + 1.5 * g * dl
        th = th + 0.72 * v
    return th


def adam_design(d, iters=1500, lr=0.05, seed=0):
    th = np.random.default_rng(seed).normal(0, 0.1, d.npar); m = np.zeros_like(th); v = np.zeros_like(th)
    for t in range(1, iters + 1):
        J, g = d.grad(th)
        m = 0.9 * m + 0.1 * g; v = 0.999 * v + 0.001 * g * g
        th = th + lr * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8)
    return th


def evaluate(d, th, rng, quant_bits=None, drift_deg=0.0, reps=20):
    out = []
    for _ in range(reps):
        t = th.copy()
        if quant_bits:
            q = 2 * np.pi / 2 ** quant_bits
            t[16:] = np.round(t[16:] / q) * q
        if drift_deg:
            t = t + rng.normal(0, np.deg2rad(drift_deg), len(t))
        f, e = d.success(t, True, rng)
        out.append((f.mean(), e.mean()))
    o = np.array(out)
    return float(o[:, 0].mean()), float(o[:, 1].mean())


# ------------------------------ QIM loop on top -----------------------------------
def loop_eval(d, th, seed, rng, cycles=400):
    """Close the QIM loop around the trained DWC: 16 pickups at the output plane -> stabilisers -> emitters.
    HNC tunes the 16 stabiliser phases with the loop at 0.97 of the lasing edge."""
    s = np.exp(1j * th[:16]); P = d.planes(th)
    F = d.ops[0]
    for k in range(N_PLANES):
        F = d.ops[k + 1] @ (P[k][:, None] * F)                          # (NS, 16) emitter -> output
    pick = (np.abs(XS[None, :] - S.EX[:, None]) < 0.008).astype(float)
    Pk = pick @ F; Pn = Pk / np.linalg.norm(Pk, 2)
    Q = np.einsum("mx,xj,xk->mjk", d.D, F.conj(), F) * S.DX * STRIDE / d.Pin
    M = d.M
    def solve(g, stab, noise=True):
        fr, en = [], []
        for b in range(M):
            L = g * (d.O[b][:, None] * np.exp(1j * stab)[:, None] * Pn)
            lam = np.max(np.abs(np.linalg.eigvals(L))) if g > 0 else 0
            if lam >= 1:
                fr.append(0.0); en.append(0.0); continue
            a = np.linalg.solve(np.eye(16) - L, d.O[b] * s)
            I = 0.5 * np.real(np.einsum("j,mjk,k->m", a.conj(), Q, a))
            if noise:
                I = np.maximum(I + rng.normal(0, S.SIG_DET, M), 0)
            fr.append(I[d.ans[b]] / (I.sum() + 1e-15)); en.append(I[d.ans[b]])
        return np.mean(fr), np.mean(en)
    hr = np.random.default_rng(seed + 5); stab = np.zeros(16); v = np.zeros(16)
    g_edge = 1.0
    for g in np.linspace(0.2, 2.0, 37):                                 # find lasing edge with stab = 0
        if max(np.max(np.abs(np.linalg.eigvals(g * (d.O[b][:, None] * Pn)))) for b in range(M)) >= 1:
            g_edge = g; break
    g_op = 0.97 * g_edge
    for _ in range(cycles):
        dl = 0.3 * hr.choice([-1.0, 1.0], 16)
        Jp = solve(g_op, stab + dl)[0]; Jm = solve(g_op, stab - dl)[0]
        gr = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        v = 0.82 * v + 1.5 * gr * dl; stab = stab + 0.72 * v
    r = [solve(g_op, stab) for _ in range(10)]
    return float(np.mean([x[0] for x in r])), float(np.mean([x[1] for x in r]))


def job(args):
    seed, material, task, N = args
    rng = np.random.default_rng(seed + 900)
    d = DWC(seed, material, task, N)
    res = {}
    base = np.zeros(d.npar)                                             # planes off, emitters only
    th_e = hnc_train_emit_only(d, seed, rng)
    res["emitters_only_hnc"] = evaluate(d, th_e, rng)
    th_h = hnc_train(d, 6000, seed, init=th_e, rng_noise=rng)
    res["hnc_planes"] = evaluate(d, th_h, rng)
    res["hnc_planes_3bit_drift1deg"] = evaluate(d, th_h, rng, quant_bits=3, drift_deg=1.0)
    if material == "obsidian":
        th_a = adam_design(d, seed=seed)
        res["gradient_design_ref"] = evaluate(d, th_a, rng)
        res["hnc_planes_plus_qim_loop"] = loop_eval(d, th_h, seed, rng)
    return args, res


def hnc_train_emit_only(d, seed, rng):
    hr = np.random.default_rng(seed + 1); th = np.zeros(d.npar); v = np.zeros(16)
    for _ in range(700):
        dl = np.zeros(d.npar); dl[:16] = 0.3 * hr.choice([-1.0, 1.0], 16)
        Jp = d.success(th + dl, True, rng)[0].mean(); Jm = d.success(th - dl, True, rng)[0].mean()
        g = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        v = 0.82 * v + 1.5 * g * dl[:16]; th[:16] += 0.72 * v
    return th


if __name__ == "__main__":
    from multiprocessing import Pool
    t0 = time.time()
    SEEDS = list(range(42, 48))
    jobs = [(s, m, t, N) for s in SEEDS for m in ("obsidian", "quartz", "air") for t in ("BV", "Grover1") for N in (2, 3, 4)]
    with Pool(8) as pool:
        out = pool.map(job, jobs, chunksize=1)
    agg = {}
    for (s, m, t, N), r in out:
        for k, (f, e) in r.items():
            agg.setdefault(f"{m}|{t}|{N}|{k}", []).append((f, e))
    R = {"dwc": {k: dict(success=float(np.mean([x[0] for x in v])), sd=float(np.std([x[0] for x in v], ddof=1)),
                         energy_on_answer=float(np.mean([x[1] for x in v])), n=len(v)) for k, v in agg.items()}}
    qb = json.load(open("stages/hnc-quantum-benchmark/results.json"))["quantum"]
    R["quantum"] = {N: {dev: qb[str(N)][dev] for dev in ("Quantinuum Helios (98 ions)", "Google Willow (105 SC)",
                    "IBM Heron r3 (156 SC)", "ideal_QC")} for N in (2, 3, 4)}
    R["runtime_s"] = time.time() - t0
    json.dump(R, open(f"{OUT}/results.json", "w"), indent=1)
    print("done", R["runtime_s"])
