import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "stages/hnc-qim-calibration"
R = json.load(open(f"{OUT}/results.json"))
B = R["B_loop"]
modes = ["no_loop", "qim_reflector_0", "orthogonality_pi2", "hnc_learned"]
mlab = ["no loop", "QIM-Reflector\nθ = 0", "Resonant Orthogonality\nθ = π/2", "HNC-learned\nstabilisers"]
mcol = ["#999", "#3a7", "#a33", "#c58b00"]

fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
for a, task in zip(ax[:2], ["BV", "Grover1"]):
    for i, m in enumerate(modes):
        v = [B[f"obsidian|{task}|{N}|{m}"]["success"] for N in (2, 3, 4)]
        e = [B[f"obsidian|{task}|{N}|{m}"]["success_sd"] for N in (2, 3, 4)]
        a.bar(np.arange(3) + (i - 1.5) * 0.2, v, 0.2, yerr=e, color=mcol[i], label=mlab[i])
    a.plot(np.arange(3), [1 / 4, 1 / 8, 1 / 16], "r_", ms=30, mew=2, label="random guess")
    a.set_xticks(range(3)); a.set_xticklabels(["N = 2", "N = 3", "N = 4"]); a.set_ylim(0, 1)
    a.set_title(("Bernstein–Vazirani" if task == "BV" else "Grover (one source query)") + ", obsidian + QIM loop")
ax[0].set_ylabel("success probability"); ax[0].legend(fontsize=7)
th = np.array(R["B_buildup_vs_theta"]["theta"]); b = R["B_buildup_vs_theta"]["buildup"]
ax[2].plot(th / np.pi, b, color="#c58b00")
ax[2].axvline(0.5, color="#a33", ls="--", label="Resonant Orthogonality θ = π/2")
ax[2].axvline(0, color="#3a7", ls="--", label="QIM-Reflector θ = 0")
ax[2].set_xlabel("uniform stabiliser phase θ (π rad)"); ax[2].set_ylabel("loop build-up (circulating ÷ source power)")
ax[2].set_title("Loop build-up vs stabiliser phase"); ax[2].legend(fontsize=7)
fig.tight_layout(); fig.savefig(f"{OUT}/qim_loop_calibration.png", dpi=120)

fig, ax = plt.subplots(1, 2, figsize=(12, 4))
A = R["A_nonlinear"]; ref = R["A_reference_phi0.01_obsidian"]; refq = R["A_reference_quartz"]
P = [0.5, 5.0, 15.0]
for a, task in zip([ax[0]], ["BV"]):
    pass
for i, (task, N) in enumerate([("BV", 3), ("BV", 4), ("Grover1", 3), ("Grover1", 4)]):
    y = [A[f"{task}|{N}|{p}kW"]["mean"] for p in P]
    ax[0].plot(P, y, "o-", label=f"{task} N={N}", color=plt.cm.tab10(i))
    ax[0].axhline(refq[f"quartz|{task}|{N}"], color=plt.cm.tab10(i), ls=":", lw=1)
ax[0].set_xlabel("drive power (kW) → Lumina φ_NL = 0.11, 1.1, 3.4 rad"); ax[0].set_ylabel("success (obsidian)")
ax[0].set_title("Lumina-calibrated nonlinearity (dotted = quartz)"); ax[0].legend(fontsize=8)
C = R["C_amplifier"]
for m in (0.5, 1, 2, 5):
    rows = [r for r in C if r["mean_in_kw"] == m]
    ax[1].plot([r["duty"] for r in rows], [r["mean_out_w"] for r in rows], "o-", label=f"mean input {m} kW")
ax[1].set_xscale("log"); ax[1].set_xlabel("burst duty cycle"); ax[1].set_ylabel("mean coherent output (W)")
ax[1].set_title("Coherence Engine (2 kW threshold, 25% slope, 15 kW cap)"); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(f"{OUT}/nonlinear_and_amplifier.png", dpi=120)
print("ok")
