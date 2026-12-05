import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "stages/hnc-quantum-benchmark"
R = json.load(open(f"{OUT}/results.json"))
NS = ["2", "3", "4"]
HW = list(R["hardware"])
cols = {"HNC obsidian stack": "#c58b00", "HNC quartz stack": "#3a7", "Ideal wave (2^N modes)": "#999",
        HW[0]: "#1f4e9c", HW[1]: "#5b8bd6", HW[2]: "#9db9e8", "Ideal QC": "#000"}

fig, ax = plt.subplots(1, 2, figsize=(13, 4.3), sharey=True)
for a, task in zip(ax, ["BV", "Grover1"]):
    series = {
        "HNC obsidian stack": [R["stack"][f"obsidian|{task}|{n}"]["mean"] for n in NS],
        "HNC quartz stack": [R["stack"][f"quartz|{task}|{n}"]["mean"] for n in NS],
        "Ideal wave (2^N modes)": [R["quantum"][n]["ideal_wave_2^N_modes"][task] for n in NS],
        **{h: [R["quantum"][n][h][task] for n in NS] for h in HW},
        "Ideal QC": [R["quantum"][n]["ideal_QC"][task] for n in NS],
    }
    w = 0.11
    for i, (k, v) in enumerate(series.items()):
        a.bar(np.arange(3) + (i - 3) * w, v, w, label=k, color=cols[k])
    a.plot(np.arange(3), [R["quantum"][n]["random_guess"] for n in NS], "r_", ms=40, mew=2, label="random guess")
    a.set_xticks(range(3)); a.set_xticklabels([f"N = {n}" for n in NS])
    a.set_title({"BV": "Bernstein–Vazirani (one query)", "Grover1": "Grover search (one query)"}[task])
    a.set_ylim(0, 1.05)
ax[0].set_ylabel("success probability"); ax[1].legend(fontsize=7, loc="upper right")
fig.tight_layout(); fig.savefig(f"{OUT}/task_benchmarks.png", dpi=120)

fig, ax = plt.subplots(1, 2, figsize=(12, 4))
c = R["chsh"]
names = ["HNC stack /\nclassical waves", "any classical\n(Bell bound)"] + [h.split(" (")[0] for h in HW] + ["ideal QC"]
vals = [c["classical_wave_random_phase"], 2.0] + [c[h] for h in HW] + [c["ideal_QC"]]
ax[0].bar(names, vals, color=["#c58b00", "#bbb"] + [cols[h] for h in HW] + ["#000"])
ax[0].axhline(2, color="r", ls="--"); ax[0].set_ylabel("CHSH S"); ax[0].set_title("Bell test (S > 2 = non-classical)")
ax[0].tick_params(axis="x", labelsize=7)
n = np.arange(1, 161)
ax[1].semilogy(n, 2.0 ** n, color="#c58b00", label="wave modes needed (2^N)")
ax[1].semilogy(n, n, color="#1f4e9c", label="qubits needed (N)")
ax[1].axhline(16, color="#c58b00", ls=":", label="this stack: 16 emitters")
for h in HW:
    ax[1].axvline(R["hardware"][h]["qubits"], color=cols[h], lw=1, alpha=.8)
ax[1].set_xlabel("problem size N (qubit-equivalents)"); ax[1].set_ylabel("physical resources")
ax[1].set_title("Scaling: vertical lines = current QC sizes"); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(f"{OUT}/chsh_and_scaling.png", dpi=120)
print("ok")
