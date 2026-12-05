"""
HNC-controlled obsidian diffractive stack -- numerical twin of the bench design.

Tests the three receiver-plane gates exactly as written in the hypothesis:
  Gate A  closed-loop HNC vs static open-loop drive, same obsidian stack, under drift
  Gate B  obsidian vs reference fused quartz (energy loss + XOR separability)
  Null    shuffled geometry with HNC still active must collapse routing SNR

Model: 2D (x-z) scalar microwave field at 5 GHz, wide-angle angular-spectrum
split-step propagation through alternating air gaps and segmented plates
(obsidian bars with air slits = multi-slit layers). Plates carry complex index
n + i*kappa, fracture roughness delta_d(x), single-pass Fresnel interface loss,
Fe3O4 Kerr-like phase gamma_Fe(x)|E|^2 and per-cycle spin phase jitter.
Forward-only: multiple reflections / true Bragg bandgaps are NOT captured.

HNC loop (as specified): each cycle perturb all emitter phases by +/-delta,
read receiver intensities, update next-cycle phases; memory term delta_M=0.82.

Pass criteria are fixed in CRITERIA below before any run.
All randomness is seed-locked.
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import json, time, sys
import numpy as np
from scipy.stats import wilcoxon

OUT = "stages/hnc-obsidian-sim"

# --------------------------- pre-registered criteria ----------------------------
CRITERIA = {
    "gate_A": "closed-loop mean routing SNR >= open-loop + 3 dB AND lower fringe-lock "
              "variance, paired Wilcoxon p < 0.01 across 10 stacks",
    "gate_B_loss": "report energy reaching detector plane, obsidian vs quartz (descriptive)",
    "gate_B_xor": "obsidian XOR margin > quartz XOR margin, paired Wilcoxon p < 0.01 "
                  "(Fe3O4 must ADD separability)",
    "null": "shuffled-geometry closed-loop routing SNR <= periodic - 3 dB, paired Wilcoxon "
            "p < 0.01 (geometry, not controller, does the work)",
    "supp_parity3": "supplementary (not one of the three gates): 3-bit parity on one "
                    "detector with a single threshold -- impossible for linear wave + "
                    "square-law detection, so success requires a real material nonlinearity",
}

# ------------------------------- physical setup ---------------------------------
C0 = 299792458.0
F = 5e9
LAM = C0 / F                      # 6.0 cm
K0 = 2 * np.pi / LAM
NX = 2048
WIDTH = 1.20                      # m, computational window
X = (np.arange(NX) - NX / 2) * (WIDTH / NX)
DX = WIDTH / NX
KX = 2 * np.pi * np.fft.fftfreq(NX, d=DX)
KZ = np.sqrt((K0 ** 2 - KX ** 2).astype(complex))       # evanescent -> decays
ABSORB = np.exp(-((np.abs(X) / 0.50) ** 16)).astype(np.complex64)

N_EMIT = 16
PITCH = LAM / 2
EX = (np.arange(N_EMIT) - (N_EMIT - 1) / 2) * PITCH
W_EMIT = 0.008
G_EMIT = np.exp(-((X[None, :] - EX[:, None]) / W_EMIT) ** 2).astype(np.complex64)

N_PLATES = 5
D0 = 0.010                        # plate thickness 1 cm
GAP = LAM / 2                     # 3 cm air gaps
BAR_PERIOD = LAM / 2
BAR_W = BAR_PERIOD / 2
L_OUT = 0.30
N_SUB = 4
DET_C = np.array([-0.12, -0.04, 0.04, 0.12])
DET_W = 0.03
DET_MASK = (np.abs(X[None, :] - DET_C[:, None]) < DET_W / 2).astype(np.float32)

MATERIALS = {
    #            eps_r  tan_d   rough(m)  spin_jitter(rad)  dn/dT
    "obsidian": (6.0,   1e-2,   0.5e-3,   0.02,             1e-4),
    "quartz":   (3.8,   1e-4,   0.02e-3,  0.0,              1e-5),
}

_HCACHE = {}
def H(dz):
    if dz not in _HCACHE:
        _HCACHE[dz] = np.exp(1j * KZ * dz).astype(np.complex64)
    return _HCACHE[dz]

def prop(E, dz):
    return np.fft.ifft(np.fft.fft(E, axis=-1) * H(round(dz, 9)), axis=-1) * ABSORB

def smooth_field(rng, sigma, corr):
    w = rng.standard_normal(NX)
    k = np.exp(-(KX * corr) ** 2 / 4)
    f = np.real(np.fft.ifft(np.fft.fft(w) * k))
    return sigma * f / (f.std() + 1e-12)


class Stack:
    def __init__(self, seed, material="obsidian", geometry="periodic", phi_nl=0.0):
        rng = np.random.default_rng(seed)
        self.rng_noise = np.random.default_rng(seed + 10_000)
        eps, tand, rough, spin, dndt = MATERIALS[material]
        self.n = np.sqrt(eps)
        self.kappa = self.n * tand / 2
        self.dndt = dndt
        self.spin = spin
        R = ((self.n - 1) / (self.n + 1)) ** 2
        self.t_face = np.sqrt(1 - R)
        self.masks, self.rough, self.gfe, self.gaps = [], [], [], []
        for l in range(N_PLATES):
            if geometry == "periodic":
                off = (l % 2) * BAR_PERIOD / 2
                m = (np.mod(X - off, BAR_PERIOD) < BAR_W) & (np.abs(X) < 0.40)
                gap = GAP
            elif geometry == "shuffled":
                nb = int(0.80 / BAR_PERIOD)
                m = np.zeros(NX, bool)
                for _ in range(nb):
                    c = rng.uniform(-0.40, 0.40); w = rng.uniform(0.5, 1.5) * BAR_W
                    m |= np.abs(X - c) < w / 2
                gap = rng.uniform(0.5, 1.5) * GAP
            elif geometry == "none":
                m = np.zeros(NX, bool); gap = GAP
            self.masks.append(m.astype(np.float32))
            self.rough.append(smooth_field(rng, rough, 0.005) * m)
            # Fe3O4 cluster density: lognormal, mean 1, inside glass only
            self.gfe.append(np.exp(smooth_field(rng, 0.8, 0.003) - 0.32) * m)
            self.gaps.append(gap)
        E0 = np.exp(1j * np.zeros(N_EMIT)) @ G_EMIT
        self.I_ref = float(np.mean(np.abs(E0[np.abs(X) < EX.max()]) ** 2))
        # gamma such that phi_nl = nonlinear phase across one plate at I_ref
        self.gamma0 = phi_nl / (self.I_ref * D0) if material == "obsidian" else 0.0
        self.P_in = float(np.sum(np.abs(G_EMIT) ** 2) * DX)

    def forward(self, phases, dT=0.0, spin_draw=True):
        """phases: (B, N_EMIT) -> detector intensities (B, 4), output field."""
        E = (np.exp(1j * phases).astype(np.complex64)) @ G_EMIT
        E = prop(E, GAP)
        n_eff = self.n + self.dndt * dT
        dz = D0 / N_SUB
        for l in range(N_PLATES):
            m = self.masks[l]
            E = E * (1 + m * (self.t_face - 1))
            lin = np.exp(1j * K0 * ((n_eff - 1) + 1j * self.kappa) * dz * m).astype(np.complex64)
            for s in range(N_SUB):
                E = prop(E, dz)
                E = E * lin
                if self.gamma0:
                    E = E * np.exp(1j * self.gamma0 * self.gfe[l] * np.abs(E) ** 2 * dz)
            rough_ph = K0 * ((n_eff - 1) + 1j * self.kappa) * self.rough[l]
            E = E * np.exp(1j * rough_ph).astype(np.complex64)
            if self.spin and spin_draw:
                E = E * np.exp(1j * m * smooth_field(self.rng_noise, self.spin, 0.003))
            E = E * (1 + m * (self.t_face - 1))
            E = prop(E, self.gaps[l] if l < N_PLATES - 1 else L_OUT)
        I = (np.abs(E) ** 2) @ DET_MASK.T * DX
        return I / self.P_in, E


# ------------------------------- drift model ------------------------------------
class Drift:
    """RF-chain phase random walk per emitter + room temperature wander."""
    def __init__(self, seed, sigma_deg=1.0):
        self.rng = np.random.default_rng(seed + 20_000)
        self.sig = np.deg2rad(sigma_deg)
        self.phase = np.zeros(N_EMIT)
        self.t = 0
    def step(self):
        self.t += 1
        self.phase += self.rng.normal(0, self.sig, N_EMIT)
        dT = 2.0 * np.sin(2 * np.pi * self.t / 400) + 0.5 * self.rng.standard_normal()
        return self.phase.copy(), dT


SIG_DET = 1e-5      # detector noise floor (fraction of input power)

def read(stack, phases, dT=0.0):
    I, _ = stack.forward(np.atleast_2d(phases), dT)
    return I + stack.rng_noise.normal(0, SIG_DET, I.shape)

def snr_db(I, tgt):
    oth = np.delete(I, tgt, axis=-1).mean(-1)
    return 10 * np.log10(np.maximum(I[..., tgt], 1e-12) / (np.maximum(oth, 0) + SIG_DET))


# ------------------------------- HNC controller ---------------------------------
class HNC:
    """Closed-loop phase controller: perturb, read receivers, update next cycle."""
    def __init__(self, seed, delta=0.25, gain=1.5, memory=0.82):
        self.rng = np.random.default_rng(seed + 30_000)
        self.phi = np.zeros(N_EMIT)
        self.v = np.zeros(N_EMIT)
        self.delta, self.gain, self.mem = delta, gain, memory
    def step(self, objective):
        d = self.delta * self.rng.choice([-1.0, 1.0], N_EMIT)
        Jp, Jm = objective(np.stack([self.phi + d, self.phi - d]))
        g = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        self.v = self.mem * self.v + self.gain * g * d
        self.phi = self.phi + (1 - self.mem) * self.v * 4
        return 0.5 * (Jp + Jm)


def routing_objective(stack, tgt, drift_phase, dT):
    def J(ph):
        I = read(stack, ph + drift_phase, dT)
        return I[:, tgt] / (I.sum(1) + 1e-9)
    return J


# ------------------------------- experiments ------------------------------------
N_CAL, N_RUN, TGT = 400, 800, 1

def run_routing(seed, material="obsidian", geometry="periodic", closed=True, phi_nl=0.0,
                drift_deg=1.0):
    st = Stack(seed, material, geometry, phi_nl)
    hnc = HNC(seed)
    for _ in range(N_CAL):                                  # calibration, no drift
        hnc.step(routing_objective(st, TGT, 0.0, 0.0))
    I_cal = read(st, hnc.phi)[0]
    dr = Drift(seed, drift_deg)
    snr, It = [], []
    for _ in range(N_RUN):
        dph, dT = dr.step()
        if closed:
            hnc.step(routing_objective(st, TGT, dph, dT))
        I = read(st, hnc.phi + dph, dT)[0]
        snr.append(snr_db(I, TGT)); It.append(I[TGT])
    It = np.array(It)
    return dict(snr_cal=float(snr_db(I_cal, TGT)), snr_mean=float(np.mean(snr)),
                lock_var=float(np.var(It / max(I_cal[TGT], 1e-12))),
                det_energy=float(I_cal.sum()), snr_trace=np.array(snr))


BITS2 = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
BITS3 = np.array([[a, b, c] for a in (0, 1) for b in (0, 1) for c in (0, 1)])

def encode(bits, nb):
    """Data -> relative phase delays: input bit j adds pi to emitter group j."""
    grp = np.array_split(np.arange(N_EMIT), nb)
    ph = np.zeros((len(bits), N_EMIT))
    for j, g in enumerate(grp):
        ph[:, g] += np.pi * bits[:, [j]]
    return ph

def run_logic(seed, material, phi_nl, task="xor", n_cycles=700):
    st = Stack(seed, material, "periodic", phi_nl)
    bits = BITS2 if task == "xor" else BITS3
    label = bits.sum(1) % 2
    enc = encode(bits, bits.shape[1])
    hnc = HNC(seed, delta=0.3, gain=1.5)
    def margin(I):  # I: (n_inputs,) on detector TGT, normalised
        I = I / (I.mean() + 1e-12)
        return I[label == 1].min() - I[label == 0].max()
    def J(ph2):
        out = []
        for ph in ph2:
            I = read(st, enc + ph[None, :])[:, TGT]
            out.append(margin(I))
        return np.array(out)
    for _ in range(n_cycles):
        hnc.step(J)
    I = np.mean([read(st, enc + hnc.phi[None, :])[:, TGT] for _ in range(5)], 0)
    m = margin(I)
    In = I / I.mean()
    thr = 0.5 * (In[label == 1].min() + In[label == 0].max())
    acc = float(np.mean((In > thr) == label)) if m > 0 else float(
        max(np.mean((In > t) == label) for t in In))
    return dict(margin=float(m), acc=acc)


def wil(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if np.allclose(a, b): return 1.0
    return float(wilcoxon(a, b).pvalue)


def _job(args):
    import hashlib
    kind, kw = args
    os.makedirs(f"{OUT}/cache", exist_ok=True)
    fn = f"{OUT}/cache/" + hashlib.md5(json.dumps([kind, kw], sort_keys=True).encode()).hexdigest() + ".json"
    if os.path.exists(fn):
        return json.load(open(fn))
    if kind == "route":
        r = run_routing(**kw); r["snr_trace"] = r["snr_trace"].tolist()
    else:
        r = run_logic(**kw)
    json.dump(r, open(fn, "w"))
    return r


if __name__ == "__main__":
    from multiprocessing import Pool
    t0 = time.time()
    SEEDS = list(range(42, 52))
    PHI = 0.01                      # assumed Fe3O4 phase per plate at reference drive
    SWEEP = [0.0, 0.01, 0.1, 0.3, 1.0, 3.0]
    jobs = {}
    for s in SEEDS:
        jobs[("A_cl", s)] = ("route", dict(seed=s, closed=True, phi_nl=PHI))
        jobs[("A_ol", s)] = ("route", dict(seed=s, closed=False, phi_nl=PHI))
        jobs[("N_sh", s)] = ("route", dict(seed=s, geometry="shuffled", closed=True, phi_nl=PHI))
        jobs[("N_air", s)] = ("route", dict(seed=s, geometry="none", closed=True))
        jobs[("B_q", s)] = ("route", dict(seed=s, material="quartz", closed=True))
        for task in ("xor", "parity3"):
            jobs[(f"{task}|quartz", s)] = ("logic", dict(seed=s, material="quartz", phi_nl=0.0, task=task))
            for p in SWEEP:
                jobs[(f"{task}|obsidian_phiNL_{p}", s)] = ("logic", dict(seed=s, material="obsidian", phi_nl=p, task=task))
    keys = list(jobs)
    with Pool(8) as pool:
        outs = pool.map(_job, [jobs[k] for k in keys], chunksize=1)
    R = dict(zip(keys, outs))
    g = lambda name, k: [R[(name, s)][k] for s in SEEDS]
    res = {"criteria": CRITERIA, "seeds": SEEDS, "phi_nl_default": PHI}
    res["gate_A"] = dict(snr_closed=g("A_cl", "snr_mean"), snr_open=g("A_ol", "snr_mean"),
        lockvar_closed=g("A_cl", "lock_var"), lockvar_open=g("A_ol", "lock_var"),
        snr_cal=g("A_cl", "snr_cal"))
    res["gate_A"]["p_snr"] = wil(res["gate_A"]["snr_closed"], res["gate_A"]["snr_open"])
    res["gate_A"]["p_lock"] = wil(res["gate_A"]["lockvar_closed"], res["gate_A"]["lockvar_open"])
    res["null"] = dict(snr_periodic=g("A_cl", "snr_mean"), snr_shuffled=g("N_sh", "snr_mean"),
        snr_air_only=g("N_air", "snr_mean"))
    res["null"]["p"] = wil(res["null"]["snr_periodic"], res["null"]["snr_shuffled"])
    res["gate_B_routing"] = dict(det_energy_obsidian=g("A_cl", "det_energy"),
        det_energy_quartz=g("B_q", "det_energy"), snr_obsidian=g("A_cl", "snr_mean"),
        snr_quartz=g("B_q", "snr_mean"))
    res["traces_seed42"] = {k: R[(k, 42)]["snr_trace"] for k in ("A_cl", "A_ol", "N_sh", "B_q", "N_air")}
    res["gate_B_logic"] = {}
    for task in ("xor", "parity3"):
        q = g(f"{task}|quartz", "margin")
        d = {"quartz": dict(margin=q, acc=g(f"{task}|quartz", "acc"))}
        for p in SWEEP:
            nm = f"{task}|obsidian_phiNL_{p}"
            d[f"obsidian_phiNL_{p}"] = dict(margin=g(nm, "margin"), acc=g(nm, "acc"),
                                            p_vs_quartz=wil(g(nm, "margin"), q))
        res["gate_B_logic"][task] = d
    res["runtime_s"] = time.time() - t0
    json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)
    print("done", res["runtime_s"])
