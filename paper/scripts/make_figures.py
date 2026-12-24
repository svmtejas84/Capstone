"""Build the London and cross-city figures of the journal manuscript from the
frozen result files in the Capstone repository (no model is re-run).

Usage: python make_figures.py <path-to-Capstone-repo> <output-figure-dir>
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
V3 = REPO / "london/results/protocol_v3"
BLR_EXPL = REPO / "bangalore/results/explainability_v5_final/explainability.json"
H = [1, 3, 6, 12, 24]

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.titlesize": 8.5,
    "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
OKABE = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2",
         "#D55E00", "#CC79A7", "#999999"]


def load(p):
    return json.loads(Path(p).read_text())


# ---------------------------------------------------------------- 1. network map
rows = list(csv.DictReader(open(V3 / "network_all_sites.csv")))
fig, ax = plt.subplots(figsize=(3.5, 3.3))
types = sorted({r["site_type"] for r in rows})
marker = {t: m for t, m in zip(types, ["o", "s", "^", "D", "v", "P"])}
for r in rows:
    lon, lat = float(r["longitude"]), float(r["latitude"])
    innet = r["in_network"] == "True"
    scored = r["scored_test"] == "True"
    if not innet:
        ax.scatter(lon, lat, s=9, marker="x", c="#bbbbbb", lw=0.7, zorder=1)
        continue
    ax.scatter(lon, lat, s=26 if scored else 16, marker=marker[r["site_type"]],
               facecolor=OKABE[6] if scored else "white", edgecolor="black",
               lw=0.6, zorder=3 if scored else 2)
from matplotlib.lines import Line2D
handles = [Line2D([], [], marker=marker[t], ls="", mfc="white", mec="black", ms=4,
                  label=t) for t in types if any(r["site_type"] == t and r["in_network"] == "True" for r in rows)]
handles += [Line2D([], [], marker="o", ls="", mfc=OKABE[6], mec="black", ms=4.5,
                   label="scored on 2025 test"),
            Line2D([], [], marker="x", ls="", mec="#999999", ms=4,
                   label="excluded (<25% training cover)")]
ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2), frameon=False, fontsize=6, ncol=2)
ax.set_xlabel("Longitude (°)")
ax.set_ylabel("Latitude (°)")
ax.set_aspect(1 / np.cos(np.deg2rad(51.5)))
n_net = sum(r["in_network"] == "True" for r in rows)
n_sc = sum(r["scored_test"] == "True" for r in rows)
ax.set_title(f"LAQN PM$_{{2.5}}$ sites: {len(rows)} screened, {n_net} in network, {n_sc} scored")
fig.savefig(OUT / "london_network.pdf")
plt.close(fig)

# --------------------------------------------------------- 2. London MAE curves
base = {}
for r in load(V3 / "baselines_test.json"):
    base.setdefault(r["method"], {})[r["horizon_hours"]] = r["mae"]
comp = load(V3 / "comparisons_test.json")


def mae_of(family, side):
    return {c["horizon"]: c["mae_a" if side == "a" else "mae_b"] for c in comp[family]}


series = [
    ("Persistence", base["persistence"], OKABE[8], "--", "o"),
    ("Ridge", base["ridge"], OKABE[0], "--", "s"),
    ("ST-PIGNN (Bengaluru model)", mae_of("v1_vs_ridge", "a"), OKABE[5], "-", "^"),
    ("LightGBM", mae_of("lgbm_vs_v1", "a"), OKABE[3], "-", "D"),
    ("Cross-station attention", mae_of("attn_vs_v1", "a"), OKABE[7], "-", "v"),
    ("Blend (LightGBM + attention)", mae_of("blend_vs_v1 (primary)", "a"), OKABE[6], "-", "o"),
]
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5))
for name, d, c, ls, mk in series:
    axes[0].plot(H, [d[h] for h in H], ls=ls, marker=mk, ms=3.5, c=c, lw=1.1, label=name)
axes[0].set_xticks(H)
axes[0].set_xlabel("Forecast horizon (h)")
axes[0].set_ylabel("MAE (µg m$^{-3}$)")
axes[0].set_title("(a) 2025 test MAE, 107,571 paired station-hours per horizon")
axes[0].legend(frameon=False, loc="lower right", fontsize=6)
ridge = base["ridge"]
for name, d, c, ls, mk in series[2:]:
    axes[1].plot(H, [100 * (d[h] - ridge[h]) / ridge[h] for h in H], marker=mk,
                 ms=3.5, c=c, lw=1.1, label=name)
axes[1].plot(H, [100 * (base["persistence"][h] - ridge[h]) / ridge[h] for h in H],
             ls="--", marker="o", ms=3.5, c=OKABE[8], lw=1.0, label="Persistence")
axes[1].axhline(0, c="black", lw=0.6)
axes[1].set_xticks(H)
axes[1].set_xlabel("Forecast horizon (h)")
axes[1].set_ylabel("MAE relative to ridge (%)")
axes[1].set_title("(b) Skill relative to the ridge baseline")
fig.tight_layout()
fig.savefig(OUT / "london_mae.pdf")
plt.close(fig)

# ------------------------------------------------- 3. London paired contrasts
fams = [
    ("blend_vs_v1 (primary)", "Blend − ST-PIGNN"),
    ("lgbm_vs_v1", "LightGBM − ST-PIGNN"),
    ("attn_vs_v1", "Attention − ST-PIGNN"),
    ("attn_vs_attn_self", "Attention − self-only"),
    ("v1_vs_ridge", "ST-PIGNN − ridge"),
]
fig, axes = plt.subplots(1, len(fams), figsize=(7.0, 2.1), sharey=True)
for ax, (key, lab) in zip(axes, fams):
    rs = sorted(comp[key], key=lambda c: c["horizon"])
    y = np.arange(len(rs))
    for yi, c in zip(y, rs):
        sig = c["result"].startswith("A better") or c["result"].startswith("B better")
        col = OKABE[6] if sig else OKABE[8]
        ax.errorbar(c["diff_mae"], yi, xerr=[[c["diff_mae"] - c["ci_low"]], [c["ci_high"] - c["diff_mae"]]],
                    fmt="o", ms=3.5, c=col, mfc=col if sig else "white", lw=1, capsize=1.5)
    ax.axvline(0, c="black", lw=0.6)
    ax.set_title(lab, fontsize=7.5)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{c['horizon']} h" for c in rs])
    ax.invert_yaxis()
    ax.tick_params(axis="x", labelsize=6.5)
axes[0].set_ylabel("Horizon")
fig.supxlabel("Paired ΔMAE (µg m$^{-3}$), 95% seven-day block-bootstrap CI; filled = Holm p < 0.05", fontsize=7.5)
fig.tight_layout()
fig.savefig(OUT / "london_contrasts.pdf")
plt.close(fig)

# ----------------------------------------- 4. permutation importance heatmap
LE = load(V3 / "explainability.json")
BE = load(BLR_EXPL)
groups = [
    ("Own PM$_{2.5}$ history", {"*": "PM2.5 history"}),
    ("Daily lag (Bengaluru)", {"blr": "daily lag (PM2.5 24 h before target)"}),
    ("Other stations", {"gnn": "other stations (all channels)", "attn": "other stations (all channels)",
                        "lgbm": "other stations PM2.5", "blr": "other stations (all channels)"}),
    ("Wind", {"*": "wind"}),
    ("Temperature", {"*": "temperature"}),
    ("Calendar", {"*": "calendar"}),
    ("Humidity", {"*": "humidity"}),
    ("Pressure", {"*": "pressure"}),
    ("PM$_{10}$", {"*": "PM10"}),
    ("NO$_2$", {"*": "NO2"}),
]
models = [("gnn", "London ST-PIGNN"), ("attn", "London attention"),
          ("lgbm", "London LightGBM"), ("blr", "Bengaluru ST-PIGNN+lag")]
M = np.full((len(groups), len(models) * len(H)), np.nan)
for j, (mk, _) in enumerate(models):
    for k, h in enumerate(H):
        perm = (BE[str(h)] if mk == "blr" else LE[str(h)][mk])["permutation"]
        for i, (_, keys) in enumerate(groups):
            key = keys.get(mk, keys.get("*"))
            if key in perm:
                M[i, j * len(H) + k] = perm[key]["pct"]
fig, ax = plt.subplots(figsize=(7.0, 2.6))
im = ax.imshow(np.clip(M, -5, 80), cmap="Blues", vmin=-5, vmax=80, aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M[i, j]
        if np.isnan(v):
            ax.text(j, i, "–", ha="center", va="center", fontsize=5.5, c="#888888")
        else:
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=5.5,
                    c="white" if v > 45 else "black")
ax.set_yticks(range(len(groups)))
ax.set_yticklabels([g for g, _ in groups])
ax.set_xticks(range(M.shape[1]))
ax.set_xticklabels([f"{h}" for _ in models for h in H])
for j in range(1, len(models)):
    ax.axvline(j * len(H) - 0.5, c="white", lw=2)
for j, (_, lab) in enumerate(models):
    ax.text(j * len(H) + 2, -0.95, lab, ha="center", va="bottom", fontsize=7)
ax.set_xlabel("Forecast horizon (h)")
ax.spines[:].set_visible(False)
cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
cb.set_label("Rise in MAE when scrambled (% of sample MAE)", fontsize=6.5)
fig.savefig(OUT / "permutation_heatmap.pdf")
plt.close(fig)

# --------------------------------------------- 5. forecast-weather sensitivity
ws = {"ifs_stitched": {}, "ifs_day1": {}}
for src in ws:
    a = load(V3 / f"baselines_test_{src}.json")
    for r in a:
        if r["method"] == "ridge":
            ws[src].setdefault("Ridge", {})[r["horizon_hours"]] = r["mae"]
    c = load(V3 / f"comparisons_test_{src}.json")
    for fam, a_name in [("v1_vs_ridge", "ST-PIGNN"), ("lgbm_vs_v1", "LightGBM"),
                        ("attn_vs_v1", "Attention"), ("blend_vs_v1 (primary)", "Blend")]:
        ws[src][a_name] = {x["horizon"]: x["mae_a"] for x in c[fam]}
era = {"Ridge": base["ridge"], "ST-PIGNN": mae_of("v1_vs_ridge", "a"),
       "LightGBM": mae_of("lgbm_vs_v1", "a"), "Attention": mae_of("attn_vs_v1", "a"),
       "Blend": mae_of("blend_vs_v1 (primary)", "a")}
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.1), sharey=True)
cols = {"Ridge": OKABE[0], "ST-PIGNN": OKABE[5], "LightGBM": OKABE[3],
        "Attention": OKABE[7], "Blend": OKABE[6]}
for ax, (src, title) in zip(axes, [("ifs_stitched", "(a) Latest IFS run (lead 0–6 h)"),
                                    ("ifs_day1", "(b) Previous day's IFS run (lead 24–30 h)")]):
    for m in era:
        ax.plot(H, [100 * (ws[src][m][h] - era[m][h]) / era[m][h] for h in H], marker="o",
                ms=3, lw=1, c=cols[m], label=m)
    ax.axhline(0, c="black", lw=0.6)
    ax.set_xticks(H)
    ax.set_xlabel("Forecast horizon (h)")
    ax.set_title(title)
axes[0].set_ylabel("ΔMAE vs ERA5 (%)")
axes[1].legend(frameon=False, ncol=1, loc="center left", bbox_to_anchor=(1.0, 0.5))
fig.tight_layout()
fig.savefig(OUT / "forecast_weather.pdf")
plt.close(fig)
print("figures written to", OUT)
