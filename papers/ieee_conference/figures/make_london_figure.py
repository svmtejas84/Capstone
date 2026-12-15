import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = "london/results/"
H = [1, 3, 6, 12, 24]
def base(p):
    d = json.load(open(R + p)); out = {}
    for r in d: out.setdefault(r['method'], {})[r['horizon_hours']] = r['mae']
    return out
b3 = base("protocol_v3/baselines_test.json")
st  = [2.343, 2.942, 3.489, 3.975, 4.502]
lag = [2.334, 2.911, 3.445, 3.976, 4.474]
K = "black"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "legend.fontsize": 7,
                     "axes.edgecolor": K, "axes.labelcolor": K, "xtick.color": K, "ytick.color": K,
                     "lines.linewidth": 1.0, "lines.markersize": 3.8})
mk = dict(color=K, markeredgecolor=K)
fig, ax = plt.subplots(1, 2, figsize=(7.16, 2.45))
a = ax[0]
series = [  # (values, label, linestyle, marker, filled)
    ([b3["station_train_mean"][h] for h in H], "Station mean",            ":",  "x", True),
    ([b3["same_hour_yesterday"][h] for h in H], "Same-hour-yesterday",    (0, (1, 1.5)), "+", True),
    ([b3["persistence"][h] for h in H],        "Persistence",             "-.", "^", False),
    ([b3["ridge"][h] for h in H],              "Ridge (lags + weather)",  "--", "s", False),
    (st,                                       "ST-PIGNN",                "-",  "o", True),
    (lag,                                      "ST-PIGNN + daily lag",    "-",  "o", False),
]
for y, lab, ls, m, filled in series:
    a.plot(H, y, linestyle=ls, marker=m, label=lab,
           markerfacecolor=(K if filled else "white"), **mk)
a.set_xticks(H); a.set_xlabel("Forecast horizon (h)"); a.set_ylabel("MAE (µg/m³)")
a.set_title("(a) London 2025 test (scored once), 107,571 pairs/horizon")
a.set_ylim(2.1, 6.6); a.set_yticks([2.5, 3, 3.5, 4, 4.5, 5, 5.5])
a.legend(loc="upper center", frameon=False, ncol=3, fontsize=6.3, columnspacing=0.8, handlelength=2.2)
a = ax[1]
v1 = [(-0.179,-0.246,-0.127),(-0.221,-0.288,-0.159),(-0.232,-0.316,-0.150),(-0.184,-0.272,-0.098),(-0.102,-0.165,-0.042)]
v3 = [(-0.826,-1.315,-0.485),(-0.510,-0.732,-0.339),(-0.499,-0.721,-0.335),(-0.380,-0.561,-0.239),(-0.056,-0.187,0.063)]
for data, lab, ls, m, filled, off in [(v1, "2024 test, 21 stations", "--", "s", False, -0.3),
                                       (v3, "2025 test, 13 stations", "-",  "o", True,  0.3)]:
    x = [h + off for h in H]; y = [d[0] for d in data]
    a.errorbar(x, y, yerr=[[d[0]-d[1] for d in data], [d[2]-d[0] for d in data]],
               linestyle=ls, marker=m, capsize=2.5, ecolor=K, elinewidth=0.8,
               markerfacecolor=(K if filled else "white"), label=lab, **mk)
a.axhline(0, color=K, lw=0.6)
a.set_xticks(H); a.set_xlabel("Forecast horizon (h)"); a.set_ylabel("ΔMAE vs ridge (µg/m³)")
a.set_title("(b) ST-PIGNN − ridge, 7-day block 95% CI")
a.legend(loc="lower right", frameon=False)
fig.tight_layout(pad=0.4)
fig.savefig("papers/ieee_conference/figures/ldn_results.pdf")
