"""
Benchmark: HNC-controlled obsidian diffractive stack vs standard quantum systems.

Systems
  HNC stack   the obsidian (and quartz) stack model from hnc-obsidian-sim, 16 emitters,
              2^N detector windows; HNC calibration phases trained once over ALL
              oracle instances (perturb -> read -> update, memory 0.82), then frozen.
              Oracle enters as phase delays on emitters (one basis state per emitter
              group) -- the hypothesis' own input encoding. One pass = one oracle query.
  Ideal wave  perfect programmable 2^N-mode linear interferometer (upper bound for
              any classical wave machine).
  Ideal QC    exact statevector.
  Noisy QC    density-matrix simulation with depolarising gate errors + readout
              bit-flips at published error rates (table HARDWARE).

Tasks (N = 2, 3, 4 bit/qubit equivalents)
  BV       Bernstein-Vazirani, success averaged over all 2^N secret strings
  Grover1  find 1 marked item of 2^N with ONE oracle query
  GroverOpt  quantum with optimal iteration count (wave stack is single pass)
  CHSH     Bell parameter S
  Scaling  resources for N-qubit-equivalent state spaces

Pre-registered criteria (fixed before running)
  C1  HNC stack success >= noisy-hardware success on BV and Grover1 at every N
  C2  HNC stack beats random guessing (1/2^N) by >= 2x at every N
  C3  CHSH S > 2 needed to claim quantum-equivalent correlations
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import sys, json, time, itertools
import numpy as np

sys.path.insert(0, "stages/hnc-obsidian-sim")
import hnc_obsidian_sim as S

OUT = "stages/hnc-quantum-benchmark"

# --------------------------- published hardware figures ---------------------------
HARDWARE = {
    "Quantinuum Helios (98 ions)": dict(e1=2.5e-5, e2=7.9e-4, ro=3.3e-4, qubits=98,
        src="Helios Nature 2026 / Quantinuum launch Nov 2025: 1Q 2.5e-5, 2Q 7.9e-4, SPAM 3.3e-4"),
    "Google Willow (105 SC)": dict(e1=3.5e-4, e2=3.3e-3, ro=7.7e-3, qubits=105,
        src="Willow spec sheet Dec 2024: 1Q 0.035%, CZ 0.33%, readout 0.77%"),
    "IBM Heron r3 (156 SC)": dict(e1=2.5e-4, e2=2.9e-3, ro=3.9e-3, qubits=156,
        src="IBM Quantum platform Oct 2026 (ibm_boston): EPLG 0.29%, median readout 3.9e-3; 1Q assumed 2.5e-4"),
}

# ------------------------------- density matrix QC --------------------------------
I2 = np.eye(2); X = np.array([[0, 1], [1, 0]]); Hd = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
def Ry(t): return np.array([[np.cos(t / 2), -np.sin(t / 2)], [np.sin(t / 2), np.cos(t / 2)]])

class DM:
    def __init__(self, n, noise=None):
        self.n = n; d = 2 ** n
        self.rho = np.zeros((d, d), complex); self.rho[0, 0] = 1
        self.noise = noise or dict(e1=0, e2=0, ro=0)
    def _full(self, U, qs):
        n = self.n; k = len(qs)
        U = U.reshape([2] * 2 * k)
        return U, qs
    def apply(self, U, qs):
        n, k = self.n, len(qs)
        r = self.rho.reshape([2] * 2 * n)
        Ut = U.reshape([2] * 2 * k)
        # left multiply
        r = np.tensordot(Ut, r, axes=(list(range(k, 2 * k)), qs))
        r = np.moveaxis(r, list(range(k)), qs)
        # right multiply by U^dagger
        Uc = Ut.conj()
        r = np.tensordot(r, Uc, axes=([n + q for q in qs], list(range(k, 2 * k))))
        r = np.moveaxis(r, list(range(2 * n - k, 2 * n)), [n + q for q in qs])
        self.rho = r.reshape(2 ** n, 2 ** n)
    def depol(self, qs, p):
        if p <= 0: return
        n = self.n; k = len(qs)
        # replace reduced state on qs with maximally mixed with prob p
        r = self.rho.reshape([2] * 2 * n)
        tr = np.trace(r, axis1=qs[0], axis2=n + qs[0]) if k == 1 else None
        if k == 1:
            mixed = np.multiply.outer(tr, I2 / 2)  # axes: rest..., q, q'
            rest = [i for i in range(2 * n) if i not in (qs[0], n + qs[0])]
            mixed = np.moveaxis(mixed, [2 * n - 2, 2 * n - 1], [qs[0], n + qs[0]])
        else:
            a, b = qs
            t = np.trace(r, axis1=a, axis2=n + a)
            # after removing a, indices shift
            bb = b - (1 if b > a else 0); nb = (n - 1) + bb - (0)
            t = np.trace(t, axis1=bb, axis2=(n - 1) + bb)
            mixed = np.multiply.outer(t, np.einsum("ij,kl->ikjl", I2 / 2, I2 / 2).reshape(2, 2, 2, 2))
            # mixed axes: rest(2n-4), a, b, a', b'
            src = [2 * n - 4, 2 * n - 3, 2 * n - 2, 2 * n - 1]
            mixed = np.moveaxis(mixed, src, [a, b, n + a, n + b])
        self.rho = ((1 - p) * r + p * mixed).reshape(2 ** n, 2 ** n)
    def g1(self, U, q):
        self.apply(U, [q]); self.depol([q], 2 * self.noise["e1"])
    def g2(self, U, a, b):
        self.apply(U, [a, b]); self.depol([a, b], 4 / 3 * self.noise["e2"])
    def probs(self, qs):
        p = np.real(np.diag(self.rho)).reshape([2] * self.n)
        other = tuple(i for i in range(self.n) if i not in qs)
        p = p.sum(axis=other) if other else p
        p = p.reshape(-1)
        e = self.noise["ro"]
        if e > 0:
            k = len(qs); flip = np.array([[1 - e, e], [e, 1 - e]])
            p = p.reshape([2] * k)
            for ax in range(k):
                p = np.moveaxis(np.tensordot(flip, p, axes=(1, ax)), 0, ax)
            p = p.reshape(-1)
        return p

CX = np.eye(4)[[0, 1, 3, 2]]
CZ = np.diag([1, 1, 1, -1]).astype(complex)

def mcz(dm, qs, n_cx, n_1q):
    d = 2 ** len(qs); U = np.eye(d, dtype=complex); U[-1, -1] = -1
    dm.apply(U, qs)
    pairs = list(itertools.combinations(qs, 2))
    for i in range(n_cx):
        dm.depol(list(pairs[i % len(pairs)]), 4 / 3 * dm.noise["e2"])
    for i in range(n_1q):
        dm.depol([qs[i % len(qs)]], 2 * dm.noise["e1"])

MCZ_COST = {2: (1, 0), 3: (6, 9), 4: (14, 16)}   # (CNOTs, 1q gates) in standard decompositions

def qc_bv(N, noise):
    succ = []
    for s in range(2 ** N):
        bits = [(s >> (N - 1 - i)) & 1 for i in range(N)]
        dm = DM(N + 1, noise)
        dm.g1(X, N)
        for q in range(N + 1): dm.g1(Hd, q)
        for i, b in enumerate(bits):
            if b: dm.g2(CX, i, N)
        for q in range(N): dm.g1(Hd, q)
        succ.append(dm.probs(list(range(N)))[s])
    return float(np.mean(succ))

def qc_grover(N, noise, iters):
    succ = []
    cx, c1 = MCZ_COST[N]
    for m in range(2 ** N):
        bits = [(m >> (N - 1 - i)) & 1 for i in range(N)]
        dm = DM(N, noise)
        for q in range(N): dm.g1(Hd, q)
        for _ in range(iters):
            for i, b in enumerate(bits):
                if not b: dm.g1(X, i)
            mcz(dm, list(range(N)), cx, c1)
            for i, b in enumerate(bits):
                if not b: dm.g1(X, i)
            for q in range(N): dm.g1(Hd, q); dm.g1(X, q)
            mcz(dm, list(range(N)), cx, c1)
            for q in range(N): dm.g1(X, q); dm.g1(Hd, q)
        succ.append(dm.probs(list(range(N)))[m])
    return float(np.mean(succ))

def grover_opt_iters(N):
    th = np.arcsin(1 / np.sqrt(2 ** N)); return int(np.floor(np.pi / (4 * th)))

def qc_chsh(noise):
    def E(a, b):
        dm = DM(2, noise)
        dm.g1(Hd, 0); dm.g2(CX, 0, 1)
        dm.g1(Ry(-a), 0); dm.g1(Ry(-b), 1)
        p = dm.probs([0, 1])
        return p[0] - p[1] - p[2] + p[3]
    a0, a1, b0, b1 = 0, np.pi / 2, np.pi / 4, -np.pi / 4
    return float(E(a0, b0) + E(a0, b1) + E(a1, b0) - E(a1, b1))

def classical_wave_chsh(n_shots=200000, seed=1):
    """Two separated receivers, shared classical field with random phase; intensity correlation."""
    rng = np.random.default_rng(seed)
    th = rng.uniform(0, 2 * np.pi, n_shots)
    def E(a, b):
        IA = np.abs(1 + np.exp(1j * (th + a))) ** 2
        IB = np.abs(1 + np.exp(1j * (th + b))) ** 2
        return float(np.corrcoef(IA, IB)[0, 1] * 0.5)   # 50% max two-point visibility
    a0, a1, b0, b1 = 0, np.pi / 2, np.pi / 4, -np.pi / 4
    # best local-hidden-variable strategy gives 2 exactly (Bell bound)
    return float(E(a0, b0) + E(a0, b1) + E(a1, b0) - E(a1, b1))

# ------------------------------- ideal wave machine -------------------------------
def walsh(N):
    H = np.array([[1]])
    for _ in range(N): H = np.kron(H, Hd)
    return H

def wave_ideal_bv(N):
    W = walsh(N); M = 2 ** N; s_ok = []
    for s in range(M):
        u = np.array([(-1) ** bin(s & x).count("1") for x in range(M)]) / np.sqrt(M)
        s_ok.append(abs((W @ u)[s]) ** 2)
    return float(np.mean(s_ok))

def wave_ideal_grover1(N):
    M = 2 ** N; th = np.arcsin(1 / np.sqrt(M)); return float(np.sin(3 * th) ** 2)

# ------------------------------- HNC on the stack --------------------------------
def det_masks(M):
    c = np.linspace(-0.18, 0.18, M); w = 0.36 / M
    return (np.abs(S.X[None, :] - c[:, None]) < w / 2).astype(np.float32)

def instances(task, N):
    M = 2 ** N
    if task == "BV":
        ph = np.array([[np.pi * (bin(s & x).count("1") % 2) for x in range(M)] for s in range(M)])
    else:
        ph = np.array([[np.pi * (x == m) for x in range(M)] for m in range(M)])
    return ph, np.arange(M)          # oracle phases per mode, correct detector index

def run_stack(seed, material, task, N, cycles=700):
    st = S.Stack(seed, material, "periodic", 0.01 if material == "obsidian" else 0.0)
    M = 2 ** N; group = np.repeat(np.arange(M), S.N_EMIT // M)
    D = det_masks(M)
    ph_or, ans = instances(task, N)
    rng = np.random.default_rng(seed + 5)
    def success(cal, noisy=True):
        ph = (ph_or + cal[None, :])[:, group]
        _, E = st.forward(ph)
        I = (np.abs(E) ** 2) @ D.T * S.DX / st.P_in
        if noisy:
            I = I + rng.normal(0, S.SIG_DET, I.shape)
        I = np.maximum(I, 0)
        return I[np.arange(M), ans] / (I.sum(1) + 1e-12)
    cal = np.zeros(M); v = np.zeros(M); hrng = np.random.default_rng(seed + 7)
    for _ in range(cycles):
        d = 0.3 * hrng.choice([-1.0, 1.0], M)
        Jp, Jm = success(cal + d).mean(), success(cal - d).mean()
        g = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        v = 0.82 * v + 1.5 * g * d
        cal = cal + 0.18 * v * 4
    return float(np.mean([success(cal).mean() for _ in range(5)]))

def _job(args):
    return args, run_stack(*args)


if __name__ == "__main__":
    from multiprocessing import Pool
    t0 = time.time()
    R = {"hardware": HARDWARE, "criteria": __doc__.split("Pre-registered criteria (fixed before running)")[1].strip()}
    NS = [2, 3, 4]
    q = {}
    for N in NS:
        k = grover_opt_iters(N)
        row = {"random_guess": 1 / 2 ** N, "ideal_wave_2^N_modes": {"BV": wave_ideal_bv(N), "Grover1": wave_ideal_grover1(N)},
               "ideal_QC": {"BV": qc_bv(N, None), "Grover1": qc_grover(N, None, 1), "GroverOpt": qc_grover(N, None, k)},
               "grover_opt_iters": k}
        for name, hw in HARDWARE.items():
            row[name] = {"BV": qc_bv(N, hw), "Grover1": qc_grover(N, hw, 1), "GroverOpt": qc_grover(N, hw, k)}
        q[N] = row
        print("QC", N, round(time.time() - t0, 1), flush=True)
    R["quantum"] = q
    R["chsh"] = {"ideal_QC": qc_chsh(None), "classical_wave_random_phase": classical_wave_chsh(),
                 "classical_bound_any_LHV": 2.0,
                 **{n: qc_chsh(hw) for n, hw in HARDWARE.items()}}
    SEEDS = list(range(42, 50))
    jobs = [(s, mat, task, N) for s in SEEDS for mat in ("obsidian", "quartz") for task in ("BV", "Grover1") for N in NS]
    with Pool(8) as pool:
        outs = pool.map(_job, jobs, chunksize=1)
    st = {}
    for (s, mat, task, N), v in outs:
        st.setdefault(f"{mat}|{task}|{N}", []).append(v)
    R["stack"] = {k: dict(mean=float(np.mean(v)), sd=float(np.std(v, ddof=1)), per_seed=v) for k, v in st.items()}
    # scaling: modes the stack/any wave machine needs vs qubits
    R["scaling"] = {
        "stack_modes_available": S.N_EMIT, "max_qubit_equivalent_this_stack": int(np.log2(S.N_EMIT)),
        "aperture_mode_limit_80cm_at_5GHz": int(2 * 0.80 / S.LAM),
        "modes_needed": {n: f"2^{n} = {2.0 ** n:.3g}" for n in (4, 10, 20, 53, 105, 156)},
    }
    R["runtime_s"] = time.time() - t0
    json.dump(R, open(f"{OUT}/results.json", "w"), indent=1)
    print("done", R["runtime_s"])
