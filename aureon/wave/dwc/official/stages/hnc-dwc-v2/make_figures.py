import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "stages/hnc-dwc-v2"
R = json.load(open(f"{OUT}/results.json")); D = R["dwc"]; Q = R["quantum"]
Ns = [2, 3, 4]
series = [
    ("HNC stack, emitters only (old)", lambda t, N: D[f"obsidian|{t}|{N}|emitters_only_hnc"]["success"], "#bbb"),
    ("HNC-DWC v2 (HNC planes)", lambda t, N: D[f"obsidian|{t}|{N}|hnc_planes"]["success"], "#c58b00"),
    ("v2 + QIM loop at surge edge", lambda t, N: D[f"obsidian|{t}|{N}|hnc_planes_plus_qim_loop"]["success"], "#2a6"),
    ("v2, 3-bit + 1° drift", lambda t, N: D[f"obsidian|{t}|{N}|hnc_planes_3bit_drift1deg"]["success"], "#e0b84d"),
    ("Google Willow", lambda t, N: Q[str(N)]["Google Willow (105 SC)"][t], "#4a76b8"),
    ("IBM Heron r3", lambda t, N: Q[str(N)]["IBM Heron r3 (156 SC)"][t], "#7a4fb0"),
    ("Quantinuum Helios", lambda t, N: Q[str(N)]["Quantinuum Helios (98 ions)"][t], "#333"),
]
fig, ax = plt.subplots(1, 2, figsize=(14, 4.6)); w = 0.115
for a, t in zip(ax, ["BV", "Grover1"]):
    for i, (lab, f, c) in enumerate(series):
        a.bar(np.arange(3) + (i - 3) * w, [f(t, N) for N in Ns], w, color=c, label=lab)
    a.plot(np.arange(3), [1 / 2 ** N for N in Ns], "r_", ms=40, mew=2, label="random guess")
    if t == "Grover1":
        a.plot(np.arange(3), [Q[str(N)]["ideal_QC"]["Grover1"] for N in Ns], "k*", ms=10, label="ideal QC, one query")
    a.set_xticks(range(3)); a.set_xticklabels([f"N = {N}" for N in Ns]); a.set_ylim(0, 1.05)
    a.set_title("Bernstein–Vazirani" if t == "BV" else "Grover, one oracle query")
ax[0].set_ylabel("success (power fraction on correct detector)")
ax[1].legend(fontsize=7, loc="upper right", ncol=2)
fig.tight_layout(); fig.savefig(f"{OUT}/v2_vs_quantum.png", dpi=120)

fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
mats = [("obsidian", "#c58b00"), ("quartz", "#4a76b8"), ("air", "#999")]
for i, (m, c) in enumerate(mats):
    v = [D[f"{m}|{t}|{N}|hnc_planes"]["success"] for t in ("BV", "Grover1") for N in Ns]
    ax[0].bar(np.arange(6) + (i - 1) * 0.27, v, 0.27, color=c, label=m + " + planes")
ax[0].set_xticks(range(6)); ax[0].set_xticklabels([f"{t[:2]} N={N}" for t in ("BV", "Grover") for N in Ns], fontsize=8)
ax[0].set_ylim(0, 1.05); ax[0].set_ylabel("success"); ax[0].legend(fontsize=8); ax[0].set_title("Material control: same HNC planes")
for t, mk in (("BV", "o"), ("Grover1", "s")):
    for k, c in (("emitters_only_hnc", "#bbb"), ("hnc_planes", "#c58b00"), ("hnc_planes_plus_qim_loop", "#2a6")):
        ax[1].scatter([D[f"obsidian|{t}|{N}|{k}"]["energy_on_answer"] * 100 for N in Ns],
                      [D[f"obsidian|{t}|{N}|{k}"]["success"] for N in Ns], c=c, marker=mk, s=40)
ax[1].set_xscale("log"); ax[1].set_xlabel("emitted power landing on the correct detector (%)")
ax[1].set_ylabel("success"); ax[1].set_title("Accuracy is bought with discarded light\n(○ BV, □ Grover; grey old, gold v2, green v2+loop)")
fig.tight_layout(); fig.savefig(f"{OUT}/v2_material_and_energy.png", dpi=120)
print("ok")
