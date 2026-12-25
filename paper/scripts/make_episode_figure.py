"""Figure: example forecasts in the pre-registered confirmation (Bengaluru 2019-2021). The window is chosen by a fixed rule,
to be typical: among 14-day station windows with at least 70% of hours scored at 6 h (stepped by one day), the one whose
6 h MAE difference (DN-GBM minus LightGBM) is closest to the difference over the whole period. Run with PYTHONPATH=london/.deps:bangalore LONDON_PROTOCOL=v4_blr_bc."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'london/model'))
from compare_backcast import load  # noqa: E402
from context import LondonContext  # noqa: E402

plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7})
W = 14*24
series = {}
for h in (6, 24):
    t, s, y, A = load('lgbmdep', h); _, _, _, B = load('lgbm', h)
    ctx = LondonContext(h, 'original', device='cpu')
    series[h] = (t, s, y, np.mean(A, 0), np.mean(B, 0), ctx.anchor[t - h, s], ctx)
t, s, y, dn, gb, *_ = series[6]; ctx = series[6][-1]
target = float(np.mean(np.abs(dn - y) - np.abs(gb - y))); best = None
for k in np.unique(s):
    m = s == k; d = np.full(len(ctx.times), np.nan); d[t[m]] = (np.abs(dn - y) - np.abs(gb - y))[m]
    ok = pd.Series(np.isfinite(d).astype(float)).rolling(W).mean().to_numpy()
    md = pd.Series(d).rolling(W, min_periods=1).mean().to_numpy()
    for i in range(W - 1, len(d), 24):
        if ok[i] >= 0.7 and (best is None or abs(md[i] - target) < best[0]):
            best = (abs(md[i] - target), k, i - W + 1, i + 1)
print('overall 6 h difference', round(target, 3))
_, k, a, b = best
print('station', ctx.station_ids[k], ctx.times[a], ctx.times[b - 1], 'distance', round(best[0], 4))
fig, axes = plt.subplots(2, 1, figsize=(7.0, 4.4), sharex=True)
for ax, h in zip(axes, (6, 24)):
    t, s, y, dn, gb, pers, ctx = series[h]
    m = (s == k) & (t >= a) & (t < b); tt = ctx.times[t[m]].tz_convert('Asia/Kolkata')
    o = np.argsort(t[m]); tt = tt[o]
    def line(v, **kw):
        full = pd.Series(v[m][o], index=tt).asfreq('h'); ax.plot(full.index, full.values, **kw)
    line(y, color='k', lw=1.0, label='Observed')
    line(pers, color='0.6', lw=0.7, ls=':', label='Persistence')
    line(gb, color='#dd8452', lw=0.9, label=f'LightGBM (MAE {np.abs(gb[m]-y[m]).mean():.1f})')
    line(dn, color='#4c72b0', lw=0.9, label=f'DN-GBM (MAE {np.abs(dn[m]-y[m]).mean():.1f})')
    ax.set_ylabel('PM$_{2.5}$ (µg m$^{-3}$)'); ax.set_title(f'({"ab"[h == 24]}) {h} h ahead', loc='right')
    ax.legend(frameon=False, ncol=4, loc='lower left', bbox_to_anchor=(0.0, 1.0))
fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(ROOT/'paper/figures/dn_episode.pdf')
