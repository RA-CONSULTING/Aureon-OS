import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "stages/hnc-fwm-injection"
R = json.load(open(f"{OUT}/results.json"))
M = np.load(f"{OUT}/maps.npy", allow_pickle=True).item()
fb, maps = M["fb"] / 1e9, M["maps"]
AUR = {k: 5.0 * v / 528 for k, v in R["auris_hz"].items()}

# 1. WHAT: efficiency maps
fig, ax = plt.subplots(1, 3, figsize=(14, 4.4), sharey=True)
vmax = np.log10(max(np.nanmax(m) for m in maps.values()))
for a, (g, E) in zip(ax, maps.items()):
    im = a.pcolormesh(fb, fb, np.log10(E.T), vmin=vmax - 4, vmax=vmax, cmap="magma", shading="auto")
    b = R["what"]["best_global"][g]
    a.plot(b["fp"] / 1e9, b["fs"] / 1e9, "c*", ms=14, label="global best")
    s = b["best_sep_1GHz"]; a.plot(s["fp"] / 1e9, s["fs"] / 1e9, "co", mfc="none", ms=10, label="best, ≥1 GHz apart")
    t = np.array([v for v in AUR.values() if 2 <= v <= 10])
    TP, TS = np.meshgrid(t, t); a.plot(TP, TS, "w+", ms=6, alpha=.8)
    a.set_title(g); a.set_xlabel("pump f_p (GHz)")
a.plot([], [], "w+", label="Auris tone pairs (528→5 GHz)")
ax[0].set_ylabel("signal f_s (GHz)"); ax[-1].legend(loc="lower right", fontsize=8)
fig.colorbar(im, ax=ax, label="log10 idler efficiency (arb., common scale)")
fig.savefig(f"{OUT}/what_harmonics_maps.png", dpi=120, bbox_inches="tight")

# 2. WHEN: timing gain vs matched random
S = R["timing_summary"]
keys = ["periodic_10pct", "qgita[zscore]", "qgita+kelly[zscore]", "qgita[x100+100]", "qgita+kelly[x100+100]",
        "casimir_low_drift", "feed_threshold", "oracle_top10"]
labels = ["periodic", "QGITA\n(z-score)", "QGITA+Kelly\n(z-score)", "QGITA\n(×100+100)", "QGITA+Kelly\n(×100+100)",
          "Casimir\nlow drift", "simple feed\nthreshold", "oracle\n(hindsight)"]
fig, ax = plt.subplots(figsize=(11, 4))
for i, k in enumerate(keys):
    vals = [d[k]["timing_gain"] for d in R["timing_per_seed"] if d.get(k)]
    col = "#c58b00" if "qgita" in k else ("#3a7" if k in ("casimir_low_drift", "feed_threshold") else "#888")
    ax.bar(i, np.mean(vals), color=col, alpha=.8)
    ax.plot(np.full(len(vals), i) + np.random.default_rng(i).uniform(-.15, .15, len(vals)), vals, "k.", ms=4)
ax.axhline(1, color="k", lw=1, ls="--")
ax.set_xticks(range(len(keys))); ax.set_xticklabels(labels, fontsize=8)
ax.set_ylabel("idler output ÷ random bursts\n(same count, same energy)")
ax.set_title("WHEN to amplify: timing gain over matched random timing (10 stacks; QGITA on raw feed never fired)")
fig.tight_layout(); fig.savefig(f"{OUT}/when_timing_gain.png", dpi=120)

# 3. WHERE + signature
sg = np.load(f"{OUT}/signature.npy", allow_pickle=True).item()
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
share = R["what"]["best_global"]["gapped (3 cm air)"]["per_plate_share"]
ax[0].bar(range(1, 6), np.array(share) * 100, color="#c58b00")
ax[0].set_xlabel("plate (1 = emitter side)"); ax[0].set_ylabel("% of idler generation")
ax[0].set_title("WHERE in the gapped stack the idler is made\n(best pair 7.4 / 7.5 GHz)")
ax[1].plot(sg["sweep"] / np.pi, sg["linear"], color="#555", label="linear fringe (pump phase)")
ax[1].plot(sg["sweep"] / np.pi, sg["idler"], color="#c58b00", label="FWM idler fringe")
ax[1].set_xlabel("pump phase difference between slits (π rad)"); ax[1].set_ylabel("normalised intensity, target detector")
ax[1].set_title("Double-slit signature: idler fringes move 2× faster"); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(f"{OUT}/where_and_2x_signature.png", dpi=120)
print("ok")
