import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "stages/hnc-obsidian-sim"
R = json.load(open(f"{OUT}/results.json"))
m = lambda a: float(np.mean(a)); s = lambda a: float(np.std(a, ddof=1) / np.sqrt(len(a)))

# Gate A trace + bars
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw=dict(width_ratios=[2, 1]))
t = R["traces_seed42"]
ax[0].plot(t["A_cl"], label="HNC closed loop", color="#c58b00")
ax[0].plot(t["A_ol"], label="static open loop", color="#555")
ax[0].set_xlabel("cycle (drift running)"); ax[0].set_ylabel("routing SNR (dB)")
ax[0].set_title("Gate A, stack seed 42"); ax[0].legend()
A = R["gate_A"]
ax[1].bar(["closed", "open"], [m(A["snr_closed"]), m(A["snr_open"])],
          yerr=[s(A["snr_closed"]), s(A["snr_open"])], color=["#c58b00", "#555"])
ax[1].set_title(f"10 stacks, p={A['p_snr']:.3g}"); ax[1].set_ylabel("mean routing SNR (dB)")
fig.tight_layout(); fig.savefig(f"{OUT}/gate_A.png", dpi=130)

# Null + Gate B routing
N, B = R["null"], R["gate_B_routing"]
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
lab = ["periodic\nobsidian", "shuffled\nobsidian", "air only\n(no plates)", "periodic\nquartz"]
vals = [N["snr_periodic"], N["snr_shuffled"], N["snr_air_only"], B["snr_quartz"]]
ax[0].bar(lab, [m(v) for v in vals], yerr=[s(v) for v in vals],
          color=["#c58b00", "#a33", "#888", "#3a7"])
ax[0].set_ylabel("closed-loop routing SNR (dB)"); ax[0].set_title(f"Null control (periodic vs shuffled p={N['p']:.3g})")
e = [B["det_energy_obsidian"], B["det_energy_quartz"]]
ax[1].bar(["obsidian", "quartz"], [100 * m(v) for v in e], yerr=[100 * s(v) for v in e], color=["#c58b00", "#3a7"])
ax[1].set_ylabel("% of emitted power on the 4 detectors"); ax[1].set_title("Gate B: energy reaching receivers")
fig.tight_layout(); fig.savefig(f"{OUT}/null_and_gateB_energy.png", dpi=130)

# Gate B logic sweep
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
for i, task in enumerate(["xor", "parity3"]):
    L = R["gate_B_logic"][task]
    ks = [k for k in L if k.startswith("obsidian")]
    x = [float(k.split("_")[-1]) for k in ks]
    acc = [m(L[k]["acc"]) for k in ks]
    xp = [max(v, 0.003) for v in x]
    ax[i].semilogx(xp, acc, "o-", color="#c58b00", label="obsidian")
    ax[i].axhline(m(L["quartz"]["acc"]), color="#3a7", ls="--", label="quartz (linear)")
    ax[i].set_ylim(0.4, 1.05); ax[i].set_xlabel("Fe3O4 nonlinear phase per plate, rad (0 plotted at 0.003)")
    ax[i].set_ylabel("accuracy, single detector + threshold")
    ax[i].set_title("2-bit XOR (as designed)" if task == "xor" else "3-bit parity (supplementary)")
    ax[i].legend()
fig.tight_layout(); fig.savefig(f"{OUT}/gate_B_logic.png", dpi=130)

# summary table
rows = []
def add(name, a, b, p, crit): rows.append((name, a, b, p, crit))
summary = {
 "gateA": dict(snr_cl=m(A["snr_closed"]), snr_ol=m(A["snr_open"]), lv_cl=m(A["lockvar_closed"]),
               lv_ol=m(A["lockvar_open"]), p_snr=A["p_snr"], p_lock=A["p_lock"]),
 "null": dict(per=m(N["snr_periodic"]), sh=m(N["snr_shuffled"]), air=m(N["snr_air_only"]), p=N["p"]),
 "B": dict(e_obs=m(B["det_energy_obsidian"]), e_q=m(B["det_energy_quartz"]),
           snr_obs=m(B["snr_obsidian"]), snr_q=m(B["snr_quartz"])),
 "logic": {task: {k: dict(acc=m(v["acc"]), margin=m(v["margin"]), p=v.get("p_vs_quartz"))
                  for k, v in R["gate_B_logic"][task].items()} for task in ("xor", "parity3")},
}
json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1)
print(json.dumps(summary, indent=1))
