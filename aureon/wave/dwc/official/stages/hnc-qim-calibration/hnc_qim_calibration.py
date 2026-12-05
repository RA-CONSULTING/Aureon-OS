"""
Calibrate the HNC stack benchmark with Gary Leckey's QIM research
(LuminaCell v2, Zenodo 10.5281/zenodo.17573586) and the Lumina ZB-1 parameters
(Aureon-OS sources/NEXUS-LIVE-FEED-/lumina_subsystem_simulation.py).

Part A  Nonlinearity calibrated to Lumina gamma = 4.5e-3 /(W m) at ZB-1 powers
        0.5, 5, 15 kW over the 5 cm of glass  -> phi_NL = 0.11, 1.1, 3.4 rad per stack.
        Re-runs Bernstein-Vazirani and Grover (one query) on the full stack model.
Part B  QIM contactless feedback loop: 16 pickups at the output plane feed back to the
        16 emitters through Coherent Field Stabilisers (one phase each) and a gain
        stage held below threshold (spectral radius 0.9). Oracle phases act on every
        pass. Stabiliser settings: theta = 0 (QIM-Reflector, constructive),
        theta = pi/2 (Resonant Orthogonality Law), or learned by HNC.
Part C  Coherence Engine amplifier P_out = 0.25 (P_in - 2000 W), surge cap 15 kW:
        output vs burst duty at fixed mean electrical power, linear and through FWM (P^3).

Pre-registered expectations to check (from the QIM paper):
  Q1  theta = pi/2 (Resonant Orthogonality) gives the most stable / highest useful output
  Q2  the QIM loop raises task success above the no-loop stack
  Q3  at Lumina-calibrated nonlinearity, obsidian beats quartz on BV / Grover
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

OUT = "stages/hnc-qim-calibration"
GAMMA = 4.5e-3          # 1/(W m), Lumina ZB-1 "NONLINEAR_GAIN_COEFFICIENT"
L_GLASS = S.N_PLATES * S.D0
POWERS_KW = [0.5, 5.0, 15.0]
PHI_STACK = {p: GAMMA * p * 1e3 * L_GLASS for p in POWERS_KW}      # rad per stack


# ------------------------------- Part B: QIM loop --------------------------------
def emitter_responses(st):
    """Output-plane field for each emitter alone (linear, no spin jitter)."""
    fields = []
    for j in range(S.N_EMIT):
        E0 = S.G_EMIT[j][None, :]
        fields.append(forward_field(st, E0)[0])
    return np.array(fields)                     # (16, NX)

def forward_field(st, E):
    E = S.prop(E.astype(np.complex64), S.GAP)
    dz = S.D0 / S.N_SUB
    for l in range(S.N_PLATES):
        m = st.masks[l]
        E = E * (1 + m * (st.t_face - 1))
        lin = np.exp(1j * S.K0 * ((st.n - 1) + 1j * st.kappa) * dz * m).astype(np.complex64)
        for _ in range(S.N_SUB):
            E = S.prop(E, dz) * lin
        E = E * np.exp(1j * S.K0 * ((st.n - 1) + 1j * st.kappa) * st.rough[l]).astype(np.complex64)
        E = E * (1 + m * (st.t_face - 1))
        E = S.prop(E, st.gaps[l] if l < S.N_PLATES - 1 else S.L_OUT)
    return E

class LoopModel:
    def __init__(self, seed, material, N):
        st = S.Stack(seed, material, "periodic", 0.0)
        Tj = emitter_responses(st)                                   # (16, NX)
        pick = (np.abs(S.X[None, :] - S.EX[:, None]) < 0.008).astype(float)
        self.P = (pick @ Tj.T) * S.DX / np.sqrt(0.016)               # pickup k <- emitter j
        M = 2 ** N; self.M = M
        D = QB.det_masks(M)
        self.Q = np.einsum("mx,jx,kx->mjk", D, Tj.conj(), Tj) * S.DX / st.P_in
        self.rho = 0.9 / np.linalg.norm(self.P, 2)                   # below threshold for any phases
        self.group = np.repeat(np.arange(M), S.N_EMIT // M)
        self.rng = np.random.default_rng(seed + 3)

    def detect(self, src_ph, stab_ph, oracle_ph, loop=True, c=0.5):
        """src_ph (B,M) group phases; stab_ph (B,16); oracle_ph (B,M). Returns (B,M) intensities, buildup."""
        B = src_ph.shape[0]
        s = np.exp(1j * src_ph[:, self.group])
        O = np.exp(1j * oracle_ph[:, self.group])
        out, build = [], []
        for b in range(B):
            if loop:
                A = np.eye(16) - self.rho * np.sqrt(1 - c) * (O[b][:, None] * np.exp(1j * stab_ph[b])[:, None] * self.P)
                a = np.linalg.solve(A, O[b] * s[b])
                cc = c
            else:
                a = O[b] * s[b]; cc = 1.0
            I = cc * np.real(np.einsum("j,mjk,k->m", a.conj(), self.Q, a))
            out.append(I); build.append(np.sum(np.abs(a) ** 2) / np.sum(np.abs(s[b]) ** 2))
        I = np.array(out)
        I = np.maximum(I + self.rng.normal(0, S.SIG_DET, I.shape), 0)
        return I, np.array(build)

def run_loop_task(seed, material, task, N, mode, cycles=500):
    lm = LoopModel(seed, material, N)
    M = lm.M
    ph_or, ans = QB.instances(task, N)
    loop = mode != "no_loop"
    learn_stab = mode == "hnc_learned"
    theta = {"no_loop": 0.0, "qim_reflector_0": 0.0, "orthogonality_pi2": np.pi / 2, "hnc_learned": 0.0}[mode]
    params = np.zeros(M + (16 if learn_stab else 0))
    def unpack(p):
        src = p[:M]; stab = (p[M:] if learn_stab else np.zeros(16)) + theta
        return src, stab
    def J(p):
        src, stab = unpack(p)
        I, _ = lm.detect(np.tile(src, (M, 1)), np.tile(stab, (M, 1)), ph_or, loop)
        return float(np.mean(I[np.arange(M), ans] / (I.sum(1) + 1e-12)))
    v = np.zeros_like(params); hr = np.random.default_rng(seed + 11)
    for _ in range(cycles):
        d = 0.3 * hr.choice([-1.0, 1.0], len(params))
        Jp, Jm = J(params + d), J(params - d)
        g = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        v = 0.82 * v + 1.5 * g * d
        params = params + 0.72 * v
    src, stab = unpack(params)
    _, build = lm.detect(np.tile(src, (M, 1)), np.tile(stab, (M, 1)), ph_or, loop)
    return dict(success=float(np.mean([J(params) for _ in range(5)])), buildup=float(build.mean()))

def buildup_vs_theta(seed, material="obsidian"):
    lm = LoopModel(seed, material, 2)
    th = np.linspace(0, 2 * np.pi, 73)
    out = []
    for t in th:
        _, b = lm.detect(np.zeros((1, 4)), np.full((1, 16), t), np.zeros((1, 4)), True)
        out.append(float(b[0]))
    return th.tolist(), out


# ------------------------------- Part C: amplifier --------------------------------
def coherence_engine(p_in_w):
    return np.where(p_in_w >= 2000, 0.25 * (np.minimum(p_in_w, 15000) - 2000), 0.0)

def burst_table(mean_kw=(0.5, 1, 2, 5)):
    duties = np.array([1.0, 0.5, 0.3, 0.2, 0.133, 0.1, 0.05, 0.02])
    rows = []
    for m in mean_kw:
        for d in duties:
            peak = m * 1e3 / d
            capped = peak > 15000
            pout = coherence_engine(np.array(peak))
            rows.append(dict(mean_in_kw=m, duty=float(d), peak_in_kw=peak / 1e3, capped=bool(capped),
                             mean_out_w=float(d * pout), mean_fwm_rel=float(d * pout ** 3)))
    return rows


def run_stack_phi(seed, task, N, phi_plate, cycles=700):
    st = S.Stack(seed, "obsidian", "periodic", phi_plate)
    M = 2 ** N; group = np.repeat(np.arange(M), S.N_EMIT // M)
    D = QB.det_masks(M); ph_or, ans = QB.instances(task, N)
    rng = np.random.default_rng(seed + 5)
    def success(cal):
        _, E = st.forward((ph_or + cal[None, :])[:, group])
        I = np.maximum((np.abs(E) ** 2) @ D.T * S.DX / st.P_in + rng.normal(0, S.SIG_DET, (M, M)), 0)
        return I[np.arange(M), ans] / (I.sum(1) + 1e-12)
    cal = np.zeros(M); v = np.zeros(M); hr = np.random.default_rng(seed + 7)
    for _ in range(cycles):
        d = 0.3 * hr.choice([-1.0, 1.0], M)
        Jp, Jm = success(cal + d).mean(), success(cal - d).mean()
        g = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        v = 0.82 * v + 1.5 * g * d; cal = cal + 0.72 * v
    return float(np.mean([success(cal).mean() for _ in range(5)]))

def _jobA2(args):
    seed, task, N, p = args
    return args, run_stack_phi(seed, task, N, PHI_STACK[p] / S.N_PLATES)

def _jobB(args):
    return args, run_loop_task(*args)


if __name__ == "__main__":
    from multiprocessing import Pool
    t0 = time.time()
    SEEDS = list(range(42, 50))
    R = {"calibration_inputs": dict(gamma_per_W_m=GAMMA, glass_length_m=L_GLASS,
         phi_nl_per_stack=PHI_STACK, coherence_engine="P_out = 0.25 (P_in - 2000 W)", surge_cap_kW=15)}
    jobsA = [(s, t, N, p) for s in SEEDS for t in ("BV", "Grover1") for N in (3, 4) for p in POWERS_KW]
    modes = ["no_loop", "qim_reflector_0", "orthogonality_pi2", "hnc_learned"]
    jobsB = [(s, mat, t, N, m) for s in SEEDS for mat in ("obsidian", "quartz") for t in ("BV", "Grover1")
             for N in (2, 3, 4) for m in modes]
    with Pool(8) as pool:
        outB = pool.map(_jobB, jobsB, chunksize=4)
        print("B done", round(time.time() - t0), flush=True)
        outA = pool.map(_jobA2, jobsA, chunksize=1)
        print("A done", round(time.time() - t0), flush=True)
    A = {}
    for (s, t, N, p), v in outA:
        A.setdefault(f"{t}|{N}|{p}kW", []).append(v)
    R["A_nonlinear"] = {k: dict(mean=float(np.mean(v)), sd=float(np.std(v, ddof=1))) for k, v in A.items()}
    prev = json.load(open("stages/hnc-quantum-benchmark/results.json"))["stack"]
    R["A_reference_phi0.01_obsidian"] = {k: prev[k]["mean"] for k in prev if k.startswith("obsidian")}
    R["A_reference_quartz"] = {k: prev[k]["mean"] for k in prev if k.startswith("quartz")}
    B = {}
    for (s, mat, t, N, m), v in outB:
        B.setdefault(f"{mat}|{t}|{N}|{m}", []).append(v)
    R["B_loop"] = {k: dict(success=float(np.mean([x["success"] for x in v])),
                           success_sd=float(np.std([x["success"] for x in v], ddof=1)),
                           buildup=float(np.mean([x["buildup"] for x in v]))) for k, v in B.items()}
    th, b = buildup_vs_theta(42)
    R["B_buildup_vs_theta"] = dict(theta=th, buildup=b)
    R["C_amplifier"] = burst_table()
    R["runtime_s"] = time.time() - t0
    json.dump(R, open(f"{OUT}/results.json", "w"), indent=1, default=float)
    print("done", R["runtime_s"])
