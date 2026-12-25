"""Figure: gain of the departure-from-normal features (LightGBM + DN minus LightGBM), from the result files."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

R = Path(__file__).resolve().parents[2]/'london/results'
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7})
H = [1, 3, 6, 12, 24]
# relative MAE change (%) = (A - B) / B; from departure_*.md / backcast.md tables (5-seed ensembles)
blr = {'Validation (2025-26)': ([7.148, 8.441, 9.264, 9.903, 10.382], [7.273, 8.685, 9.571, 10.146, 10.652]),
       '2026 test (post-hoc)': ([6.054, 7.178, 7.852, 8.463, 9.281], [6.174, 7.454, 8.215, 8.890, 9.568])}
bc = json.loads((R/'protocol_v4_blr_bc/backcast.json').read_text())['tests']
blr['2019-21 confirmation (pre-registered)'] = ([r['mae_a'] for r in bc], [r['mae_b'] for r in bc])
ldn = {'Validation (2025)': ([2.070, 2.615, 3.122, 3.679, 4.181], [2.080, 2.624, 3.126, 3.679, 4.204]),
       '2026 test (post-hoc)': ([1.958, 2.462, 2.856, 3.267, 3.647], [1.972, 2.481, 2.877, 3.294, 3.670])}
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5), sharey=True)
cols = ['#4c72b0', '#dd8452', '#55a868']
for ax, (title, d) in zip(axes, [('(a) Bengaluru', blr), ('(b) London', ldn)]):
    x = np.arange(len(H)); w = 0.8/len(d)
    for k, (name, (a, b)) in enumerate(d.items()):
        ax.bar(x + (k - (len(d) - 1)/2)*w, 100*(np.array(a) - np.array(b))/np.array(b), w, label=name, color=cols[k])
    ax.axhline(0, color='k', lw=0.6); ax.set_xticks(x); ax.set_xticklabels([f'{h} h' for h in H]); ax.set_title(title, loc='left')
    ax.legend(frameon=False, loc='lower left')
axes[0].set_ylabel('MAE change vs LightGBM (%)')
fig.tight_layout(); fig.savefig(Path(__file__).resolve().parents[1]/'figures/dn_gain.pdf')
