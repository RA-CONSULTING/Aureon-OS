import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "stages/hnc-surge-window"
R = json.load(open(f"{OUT}/results.json"))

# Figure 1: surge map (per-loop curves from stage 2, normalised to each loop's own edge g*)
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for a, (t, N) in zip(ax, [("Grover1", 2), ("BV", 2)]):
    for o in R["stage2_raw"][f"{t}|{N}"]:
        c = o["curve"]; g = np.array(c["g"]) / o["g_star"]
        a.plot(g, c["success"], color="#c58b00", alpha=0.5, lw=1)
        las = np.array(c["lasing"])
        a.fill_between(g, 0, 1, where=las > 0, color="#a33", alpha=0.03, lw=0)
    a.axvline(1.0, color="k", ls="--", lw=1, label="surge edge g* (gain ≈ loss, no lasing)")
    a.axhline(o["no_loop"], color="#999", ls=":", label="no loop")
    a.set_xlim(0, 1.6); a.set_ylim(0, 1)
    a.set_xlabel("loop gain ÷ surge edge  (G/L)"); a.set_ylabel("success probability")
    a.set_title(f"{'Grover (one source query)' if t == 'Grover1' else 'Bernstein–Vazirani'}, N = {N}: 8 obsidian stacks")
    a.text(1.25, 0.9, "lasing:\ninput lost", color="#a33", fontsize=9)
ax[0].legend(fontsize=8, loc="lower left")
fig.tight_layout(); fig.savefig(f"{OUT}/surge_map.png", dpi=120)

# Figure 2: example time series
s = R["series_example"]; g = np.array(s["g"]) / s["g_star"]; T = len(g); t = np.arange(T)
fig, ax = plt.subplots(2, 1, figsize=(12, 5.5), sharex=True)
ax[0].plot(t, g, color="#333", lw=1)
ax[0].axhspan(0.9, 1.0, color="#3a7", alpha=0.25, label="surge window (0.9–1.0 G/L)")
ax[0].axhspan(1.0, max(1.6, g.max()), color="#a33", alpha=0.1, label="past threshold (lasing)")
tr = np.where(np.array(s["trig"]) > 0)[0]
ax[0].plot(tr, g[tr], "v", color="#c58b00", ms=8, label="QGITA flag (z-scored feed)")
ax[0].axvline(180, color="k", ls=":", lw=1)
ax[0].set_ylabel("net loop gain G/L at fixed pump"); ax[0].legend(fontsize=8, loc="upper right")
ax[1].plot(t, s["light"], color="#c58b00", lw=1); ax[1].set_ylabel("QGITA lighthouse intensity")
ax[1].set_xlabel("time step (first 180 = QGITA warm-up)")
ax[0].set_title("Grover N = 2, stack 42: drifting loop loss opens and closes surge windows")
fig.tight_layout(); fig.savefig(f"{OUT}/surge_timeseries.png", dpi=120)

# Figure 3: strategies
S2 = R["stage2"]; keys = ["Grover1|2", "Grover1|3", "BV|2", "BV|3"]
strat = [("no_loop", "no loop", "#999"), ("random_fixed_pump", "random timing", "#777"),
         ("threshold", "feed threshold", "#58a"), ("window_band", "telemetry G/L band detector", "#7a4fb0"), ("qgita", "QGITA flags (z)", "#c58b00"),
         ("qgita_lighthouse_top10", "QGITA lighthouse top 10%", "#e0a800"),
         ("surge_sized_random", "surge-sized, random timing", "#3a7"),
         ("surge_sized_qgita", "surge-sized + QGITA", "#2a6"), ("oracle", "oracle timing", "#333")]
fig, a = plt.subplots(figsize=(12, 4.3)); w = 0.095
for i, (k, lab, c) in enumerate(strat):
    v = [S2[x][k] if S2[x][k] is not None else np.nan for x in keys]
    a.bar(np.arange(4) + (i - 4) * w, v, w, color=c, label=lab)
a.set_xticks(range(4)); a.set_xticklabels(["Grover N=2", "Grover N=3", "BV N=2", "BV N=3"])
a.set_ylabel("mean success per amplified burst"); a.set_ylim(0, 1); a.legend(fontsize=7, ncol=4, loc="upper right")
a.set_title("When and how to amplify: equal burst count, 8 obsidian stacks each")
fig.tight_layout(); fig.savefig(f"{OUT}/amplification_strategies.png", dpi=120)
print("ok")
