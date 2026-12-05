"""
HNC-DWC physics — the numerical twin of one HNC diffractive wave-computer node, shipped in Aureon-OS.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Vendored from the Dec 2026 HNC-DWC v2 study (hnc_obsidian_sim, hnc_quantum_benchmark,
hnc_dwc_v2) so any device running Aureon-OS can build and train nodes from the ground up,
with no external simulation folder. Only what a node needs is kept:

* a 2D (x-z) scalar microwave field at 5 GHz on a 2048-point grid (1.2 m window),
  wide-angle angular-spectrum propagation with an absorbing edge;
* 16 emitters (λ/2 pitch), 5 segmented obsidian plates (ε_r 6.0, tan δ 1e-2, 0.5 mm
  fracture roughness, Fresnel face loss), λ/2 air gaps, 30 cm to the detector plane;
* 5 HNC-programmable phase planes (64 pixels over ±0.40 m) after each plate;
* the stack pre-computed as transfer matrices on a 512-point grid (stride 4);
* detector windows and the BV / Grover oracle phase patterns.

The stack is linear (the Fe3O4 nonlinearity was dropped in v2 because it had no effect),
so the Fe3O4 density draw is kept only to preserve the seed-locked random stream: node
``stack_seed`` here gives the same optical stack as the original study.

This is a SIMULATION. Nodes built from it are stamped ``substrate = "simulated"``.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import numpy as np

# ── physical setup (hnc_obsidian_sim) ──────────────────────────────────────────
C0 = 299792458.0
F = 5e9
LAM = C0 / F
K0 = 2 * np.pi / LAM
NX = 2048
WIDTH = 1.20
X = (np.arange(NX) - NX / 2) * (WIDTH / NX)
DX = WIDTH / NX
KX = 2 * np.pi * np.fft.fftfreq(NX, d=DX)
KZ = np.sqrt((K0 ** 2 - KX ** 2).astype(complex))
ABSORB = np.exp(-((np.abs(X) / 0.50) ** 16)).astype(np.complex64)
N_EMIT = 16
PITCH = LAM / 2
EX = (np.arange(N_EMIT) - (N_EMIT - 1) / 2) * PITCH
W_EMIT = 0.008
G_EMIT = np.exp(-((X[None, :] - EX[:, None]) / W_EMIT) ** 2).astype(np.complex64)
N_PLATES = 5
D0 = 0.010
GAP = LAM / 2
BAR_PERIOD = LAM / 2
BAR_W = BAR_PERIOD / 2
L_OUT = 0.30
N_SUB = 4
SIG_DET = 1e-5
MATERIALS = {"obsidian": (6.0, 1e-2, 0.5e-3), "quartz": (3.8, 1e-4, 0.02e-3)}

# ── v2 phase planes ─────────────────────────────────────────────────────────────
STRIDE = 4
XS = X[::STRIDE]
NS = len(XS)
NPIX, PIX_HALF = 64, 0.40
PIX = np.clip(((XS + PIX_HALF) / (2 * PIX_HALF / NPIX)).astype(int), -1, NPIX)
PIX[(XS < -PIX_HALF) | (XS >= PIX_HALF)] = -1
N_PLANES = 5

_HCACHE: dict[float, np.ndarray] = {}


def _H(dz: float) -> np.ndarray:
    if dz not in _HCACHE:
        _HCACHE[dz] = np.exp(1j * KZ * dz).astype(np.complex64)
    return _HCACHE[dz]


def prop(E: np.ndarray, dz: float) -> np.ndarray:
    return np.fft.ifft(np.fft.fft(E, axis=-1) * _H(round(dz, 9)), axis=-1) * ABSORB


def _smooth_field(rng: np.random.Generator, sigma: float, corr: float) -> np.ndarray:
    w = rng.standard_normal(NX)
    k = np.exp(-(KX * corr) ** 2 / 4)
    f = np.real(np.fft.ifft(np.fft.fft(w) * k))
    return sigma * f / (f.std() + 1e-12)


class Stack:
    """One periodic segmented plate stack, seed-locked (same draws as the original study)."""

    def __init__(self, seed: int, material: str = "obsidian"):
        rng = np.random.default_rng(seed)
        eps, tand, rough = MATERIALS[material]
        self.n = np.sqrt(eps)
        self.kappa = self.n * tand / 2
        R = ((self.n - 1) / (self.n + 1)) ** 2
        self.t_face = np.sqrt(1 - R)
        self.masks, self.rough, self.gaps = [], [], []
        for layer in range(N_PLATES):
            off = (layer % 2) * BAR_PERIOD / 2
            m = ((np.mod(X - off, BAR_PERIOD) < BAR_W) & (np.abs(X) < 0.40)).astype(np.float32)
            self.masks.append(m)
            self.rough.append(_smooth_field(rng, rough, 0.005) * m)
            _smooth_field(rng, 0.8, 0.003)            # Fe3O4 density draw: kept for the seed stream
            self.gaps.append(GAP)
        self.P_in = float(np.sum(np.abs(G_EMIT) ** 2) * DX)


def _plate(st: Stack, E: np.ndarray, layer: int) -> np.ndarray:
    m = st.masks[layer]
    dz = D0 / N_SUB
    E = E * (1 + m * (st.t_face - 1))
    lin = np.exp(1j * K0 * ((st.n - 1) + 1j * st.kappa) * dz * m).astype(np.complex64)
    for _ in range(N_SUB):
        E = prop(E, dz) * lin
    E = E * np.exp(1j * K0 * ((st.n - 1) + 1j * st.kappa) * st.rough[layer]).astype(np.complex64)
    return E * (1 + m * (st.t_face - 1))


def build_ops(seed: int, material: str = "obsidian") -> tuple[list[np.ndarray], float]:
    """Transfer matrices of the stack segments (emitters → plane 1 → … → detector plane)."""
    st = Stack(seed, material)

    def seg(Ein: np.ndarray, k: int) -> np.ndarray:
        if k == 0:
            return _plate(st, prop(Ein, GAP), 0)
        if k < N_PLANES:
            return _plate(st, prop(Ein, st.gaps[k - 1]), k)
        return prop(Ein, L_OUT)

    ops = [seg(G_EMIT.astype(np.complex64), 0)[:, ::STRIDE].T.copy()]
    basis = np.zeros((NS, NX), np.complex64)
    for i in range(NS):
        basis[i, i * STRIDE:(i + 1) * STRIDE] = 1.0
    for k in range(1, N_PLANES + 1):
        cols = [seg(basis[b0:b0 + 128], k)[:, ::STRIDE] for b0 in range(0, NS, 128)]
        ops.append(np.concatenate(cols).T.copy())
    return ops, st.P_in / STRIDE


def det_masks(M: int) -> np.ndarray:
    c = np.linspace(-0.18, 0.18, M)
    w = 0.36 / M
    return (np.abs(X[None, :] - c[:, None]) < w / 2).astype(np.float32)


def bv_instances(M: int) -> np.ndarray:
    return np.array([[np.pi * (bin(s & x).count("1") % 2) for x in range(M)] for s in range(M)])


class NodeOptics:
    """One node's optics: oracle-programmed emitters → stack with phase planes → detector windows."""

    def __init__(self, stack_seed: int, n_windows: int, oracle_phases: np.ndarray, groups: np.ndarray,
                 material: str = "obsidian"):
        self.ops, self.Pin = build_ops(stack_seed, material)
        self.M = n_windows
        self.D = det_masks(n_windows)[:, ::STRIDE].astype(float)
        self.ph_or = np.asarray(oracle_phases, float)
        self.ans = np.arange(n_windows)
        self.O = np.exp(1j * self.ph_or[:, groups])
        self.npar = N_EMIT + N_PLANES * NPIX

    def planes(self, th: np.ndarray) -> np.ndarray:
        P = np.ones((N_PLANES, NS), complex)
        pp = th[N_EMIT:].reshape(N_PLANES, NPIX)
        ok = PIX >= 0
        P[:, ok] = np.exp(1j * pp[:, PIX[ok]])
        return P

    def forward(self, th: np.ndarray) -> np.ndarray:
        s = np.exp(1j * th[:N_EMIT])
        E = self.ops[0] @ (self.O * s).T
        P = self.planes(th)
        for k in range(N_PLANES):
            E = self.ops[k + 1] @ (P[k][:, None] * E)
        return E

    def metric(self, E: np.ndarray) -> np.ndarray:
        """Windows × instances, fraction of emitted power on each detector window."""
        return self.D @ (np.abs(E) ** 2) * DX * STRIDE / self.Pin

    def success(self, th: np.ndarray, noise: bool, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
        I = self.metric(self.forward(th))
        if noise:
            I = np.maximum(I + rng.normal(0, SIG_DET, I.shape), 0)
        frac = I[self.ans, np.arange(self.M)] / (I.sum(0) + 1e-15)
        return frac, I[self.ans, np.arange(self.M)]


def hnc_train_emit_only(d: NodeOptics, seed: int, rng: np.random.Generator) -> np.ndarray:
    """The v2 start: 700 HNC cycles on the 16 emitter phases only (planes flat)."""
    hr = np.random.default_rng(seed + 1)
    th = np.zeros(d.npar)
    v = np.zeros(N_EMIT)
    for _ in range(700):
        dl = np.zeros(d.npar)
        dl[:N_EMIT] = 0.3 * hr.choice([-1.0, 1.0], N_EMIT)
        Jp = d.success(th + dl, True, rng)[0].mean()
        Jm = d.success(th - dl, True, rng)[0].mean()
        g = (Jp - Jm) / (abs(Jp) + abs(Jm) + 1e-9)
        v = 0.82 * v + 1.5 * g * dl[:N_EMIT]
        th[:N_EMIT] += 0.72 * v
    return th
