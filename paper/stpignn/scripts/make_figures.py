"""Figures of the ST-PIGNN data-rich / data-sparse paper, drawn from the committed result files. Usage: python paper/stpignn/scripts/make_figures.py"""
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]; R = ROOT/'london/results'; OUT = Path(__file__).resolve().parents[1]/'figures'
BLUE, ORANGE, GREY, INK = '#257de0', '#f47230', '#8a8a8a', '#191919'
plt.rcParams.update({'font.family': 'serif', 'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8, 'xtick.labelsize': 7,
                     'ytick.labelsize': 7.5, 'axes.edgecolor': '#bbbbbb', 'axes.linewidth': 0.6, 'text.color': INK, 'axes.labelcolor': INK,
                     'pdf.fonttype': 42})


def networks():
    def km(rows, lat, lon):
        P = np.array([(float(r[lat]), float(r[lon])) for r in rows]); c = P.mean(0)
        return np.stack(((P[:, 1] - c[1])*111.32*math.cos(math.radians(c[0])), (P[:, 0] - c[0])*111.2), 1)
    l = list(csv.DictReader(open(R/'protocol_v4/network.csv'))); b = list(csv.DictReader(open(ROOT/'bangalore/results/stations_v2.csv')))
    L, B = km(l, 'latitude', 'longitude'), km(b, 'latitude', 'longitude'); s = np.array([r['scored_test'] == 'True' for r in l])
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 3.1), sharex=True, sharey=True)
    ax[0].scatter(*L[~s].T, s=26, facecolor='white', edgecolor=BLUE, lw=1.1, label='input only'); ax[0].scatter(*L[s].T, s=26, color=BLUE, edgecolor='white', lw=.5, label='input and scored in 2026')
    ax[0].set_title(f'(a) London, data-rich: {len(L)} stations', loc='left'); ax[0].legend(frameon=False, loc='lower left', fontsize=7)
    ax[1].scatter(*B.T, s=26, color=BLUE, edgecolor='white', lw=.5); ax[1].set_title(f'(b) Bengaluru, data-sparse: {len(B)} stations', loc='left')
    for a in ax:
        a.set_aspect('equal'); a.set_xlabel('km east of the network centre'); a.grid(color='#eeeeee', lw=.6); a.set_axisbelow(True)
        a.set_xlim(-29, 23); a.set_ylim(-20, 20)
    ax[0].set_ylabel('km north'); fig.tight_layout(); fig.savefig(OUT/'networks.pdf'); plt.close(fig)


def forest(rows, horizons, name, height, xlabel, xlim, labels, left):
    """rows: [(label, {h: contrast})]; one panel per horizon; blue = graph transformer better under the rule, orange = other better, grey = neither."""
    fig, axes = plt.subplots(1, len(horizons), figsize=(6.9, height), sharey=True)
    for ax, h in zip(axes, horizons):
        for i, (_, d) in enumerate(rows):
            r = d[h]; k = r['class']; col = {'a': BLUE, 'b': ORANGE, 'n': GREY}[k]
            lo, hi, m = (100*r[x]/r['mae_b'] for x in ('ci_low', 'ci_high', 'diff_mae'))
            if m < xlim[0]:  # off the axis: an arrow and the value
                ax.annotate(f'{m:.0f}%'.replace('-', '\u2212'), (xlim[0], i), (xlim[0]*.42, i), fontsize=7, va='center', ha='center', color=INK,
                            arrowprops=dict(arrowstyle='->', color=col, lw=1.4)); continue
            ax.plot([max(lo, xlim[0]), min(hi, xlim[1])], [i, i], color=col, lw=1.6, solid_capstyle='round')
            ax.plot(m, i, 'o' if k != 'b' else 's', ms=5.5, color=col if k != 'n' else 'white', mec=col, mew=1.2)
        ax.axvline(0, color='#666666', lw=.7); ax.set_title(f'{h} h', loc='left'); ax.set_xlim(*xlim); ax.grid(axis='x', color='#eeeeee', lw=.6)
        ax.set_axisbelow(True); ax.tick_params(length=0); [ax.spines[s].set_visible(False) for s in ('top', 'right', 'left')]
    axes[0].set_yticks(range(len(rows))); axes[0].set_yticklabels([n for n, _ in rows]); axes[0].invert_yaxis()
    H = [plt.Line2D([], [], marker='o', color=BLUE, lw=1.6, ms=5.5), plt.Line2D([], [], marker='o', color=GREY, mfc='white', lw=1.6, ms=5.5),
         plt.Line2D([], [], marker='s', color=ORANGE, lw=1.6, ms=5.5)][:len(labels)]
    fig.legend(H, labels, loc='upper center', ncol=len(labels), frameon=False, fontsize=7.5)
    fig.supxlabel(xlabel, fontsize=8, y=.02); fig.tight_layout(rect=(0, .03, 1, .93), w_pad=.6); fig.savefig(OUT/name); plt.close(fig)


def london():
    f = json.loads((R/'protocol_v4/v4_test.json').read_text())['families']
    names = [('Ridge', 'ridge'), ('GINE-GRU + daily lag', 'ST-PIGNN v1 + daily lag'), ('DCRNN', 'DCRNN'), ('Graph WaveNet', 'Graph WaveNet'),
             ('LightGBM', 'LightGBM'), ('GRU-transformer, no graph', 'attention'), ('LightGBM + GRU-transf. blend', 'LightGBM + attention blend')]
    cls = {'A better': 'a', 'B better': 'b', 'inconclusive': 'n'}
    rows = [(n, {r['horizon']: r | {'class': cls[r['result']]} for r in f[f'ST-PIGNN v2 alone vs {k}']}) for n, k in names]
    forest(rows, [1, 3, 6, 12, 24], 'london_forest.pdf', 2.9, 'Graph transformer error minus reference error, % of the reference (negative: graph transformer better)', (-16, 10),
           ['graph transformer better under the full rule', 'neither', 'reference better'], .2)


def controls():
    f = json.loads((R/'stage0/stage0.json').read_text())['contrasts']
    names = [('Shuffled wind', 'shuffled_wind'), ('Swapped station positions', 'swapped_map'), ('Distance only', 'distance_only'),
             ('No transport information', 'no_transport'), ('No station embedding', 'no_embedding'), ('Own station only', 'self_only'), ('Distances in metres', 'raw_metres')]
    rows = [(n, {r['horizon']: r | {'class': 'a' if r['passes'] else 'n'} for r in f[k]}) for n, k in names]
    forest(rows, [1, 3, 6], 'controls.pdf', 2.9, 'Full model error minus altered model error, % of the altered model (negative: full model better)', (-5, 2.5),
           ['full model better, all four conditions met', 'conditions not met'], .2)


def skill():
    """2026 MAE relative to persistence in both cities. Persistence is the value scored on the test pairs by london/model/v1_contrasts.py."""
    names = [('GRU-graph transformer', 'v2', BLUE, 'o'), ('GINE-GRU + daily lag', 'v1', ORANGE, 's'), ('LightGBM', 'lgbm', '#4a3aa7', '^'),
             ('Graph WaveNet', 'gwnet', '#1baf7a', 'D'), ('DCRNN', 'dcrnn', '#e87ba4', 'v'), ('Ridge', 'ridge', GREY, 'P')]
    pers = json.loads((Path(__file__).parent/'persistence_2026.json').read_text())
    H = [1, 3, 6, 12, 24]; fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.9), sharey=True)
    for ax, (d, c) in zip(axes, (('protocol_v4', 'London'), ('protocol_v4_blr', 'Bengaluru'))):
        t = json.loads((R/d/'v4_test.json').read_text())['table']
        for n, k, col, m in names:
            y = [100*(t[str(h)]['mae'][k]/pers[c][str(h)] - 1) for h in H]; own = k in ('v2', 'v1')
            ax.plot(range(5), y, color=col, marker=m, ms=5 if own else 4, lw=2.2 if own else 1.1, label=n, zorder=3 if own else 2, mec='white', mew=.5)
        ax.axhline(0, color='#444444', lw=.8); ax.text(4.1, .5, 'persistence', fontsize=6.5, ha='right', va='bottom')
        ax.set_xticks(range(5)); ax.set_xticklabels(H); ax.set_xlabel('Forecast horizon (h)'); ax.grid(axis='y', color='#eeeeee', lw=.6); ax.set_axisbelow(True)
        [ax.spines[x].set_visible(False) for x in ('top', 'right')]
    axes[0].set_title('(a) London, data-rich', loc='left'); axes[1].set_title('(b) Bengaluru, data-sparse', loc='left')
    axes[0].set_ylabel('MAE relative to persistence (%)'); fig.legend(*axes[0].get_legend_handles_labels(), loc='upper center', ncol=6, frameon=False, fontsize=7, columnspacing=1.2, handlelength=1.8)
    fig.tight_layout(rect=(0, 0, 1, .93)); fig.savefig(OUT/'skill.pdf'); plt.close(fig)


def permutation():
    L = json.loads((R/'protocol_v3/explainability.json').read_text()); B = json.loads((ROOT/'bangalore/results/explainability_v5_final/explainability.json').read_text())
    oth = 'other stations (all channels)'; H = [1, 3, 6, 12, 24]
    groups = [('Own PM$_{2.5}$ history', 'PM2.5 history'), ('Daily lag', 'daily lag (PM2.5 24 h before target)'), ('Other stations', oth), ('Wind', 'wind'), ('Temperature', 'temperature'),
              ('Calendar', 'calendar'), ('Humidity', 'humidity'), ('Pressure', 'pressure'), ('PM$_{10}$', 'PM10'), ('NO$_2$', 'NO2')]
    models = [('gnn', 'London\nGINE-GRU'), ('attn', 'London\nGRU-transformer, no graph'), ('lgbm', 'London\nLightGBM'), ('blr', 'Bengaluru\nGINE-GRU + daily lag')]
    M = np.full((len(groups), 20), np.nan)
    for j, (m, _) in enumerate(models):
        for k, h in enumerate(H):
            p = (B[str(h)] if m == 'blr' else L[str(h)][m])['permutation']
            for i, (_, g) in enumerate(groups):
                g = 'other stations PM2.5' if g == oth and m == 'lgbm' else g
                if g in p: M[i, 5*j + k] = p[g]['pct']
    fig, ax = plt.subplots(figsize=(7, 2.9)); im = ax.imshow(np.clip(M, 0, 80), cmap='Blues', vmin=0, vmax=80, aspect='auto')
    for (i, j), v in np.ndenumerate(M):
        ax.text(j, i, '\u2013' if np.isnan(v) else f'{v:.0f}'.replace('-0', '0').replace('-', '\u2212'), ha='center', va='center', fontsize=6, color='white' if v > 45 else INK)
    ax.set_yticks(range(len(groups))); ax.set_yticklabels([g for g, _ in groups]); ax.set_xticks(range(20)); ax.set_xticklabels(H*4); ax.set_xlabel('Forecast horizon (h)')
    for j, (_, n) in enumerate(models):
        ax.text(5*j + 2, -.75, n, ha='center', va='bottom', fontsize=7)
        if j: ax.axvline(5*j - .5, color='white', lw=3)
    ax.spines[:].set_visible(False); ax.tick_params(length=0); fig.colorbar(im, ax=ax, fraction=.025, pad=.01).set_label('Rise in MAE (%)', fontsize=7)
    fig.savefig(OUT/'permutation_heatmap.pdf', bbox_inches='tight'); plt.close(fig)


def forecast_weather():
    H = [1, 3, 6, 12, 24]; V = R/'protocol_v3'; read = lambda p: json.loads((V/p).read_text())
    names = [('Ridge', None, GREY, 'P'), ('GINE-GRU', 'v1_vs_ridge', ORANGE, 's'), ('LightGBM', 'lgbm_vs_v1', '#4a3aa7', '^'),
             ('GRU-transformer, no graph', 'attn_vs_v1', '#1baf7a', 'D'), ('LightGBM + GRU-transformer blend', 'blend_vs_v1 (primary)', '#e87ba4', 'v')]

    def mae(suffix, fam):
        if fam is None: return {r['horizon_hours']: r['mae'] for r in read(f'baselines_test{suffix}.json') if r['method'] == 'ridge'}
        return {r['horizon']: r['mae_a'] for r in read(f'comparisons_test{suffix}.json')[fam]}
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.4), sharey=True)
    for ax, (sfx, t) in zip(axes, (('_ifs_stitched', '(a) Latest forecast run (0\u20136 h old)'), ('_ifs_day1', "(b) Previous day's run (24\u201330 h old)"))):
        for n, fam, col, m in names:
            e, f = mae('', fam), mae(sfx, fam); ax.plot(range(5), [100*(f[h]/e[h] - 1) for h in H], color=col, marker=m, ms=4, lw=1.3, label=n)
        ax.axhline(0, color='#444444', lw=.8); ax.set_xticks(range(5)); ax.set_xticklabels(H); ax.set_xlabel('Forecast horizon (h)'); ax.set_title(t, loc='left')
        ax.grid(axis='y', color='#eeeeee', lw=.6); ax.set_axisbelow(True); [ax.spines[x].set_visible(False) for x in ('top', 'right')]
    axes[0].set_ylabel('Change in MAE vs ERA5 (%)'); fig.legend(*axes[0].get_legend_handles_labels(), loc='upper center', ncol=5, frameon=False, fontsize=7, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0, 1, .92)); fig.savefig(OUT/'forecast_weather.pdf'); plt.close(fig)


def six_cities():
    """Graph transformer against four models in every city; framed cells pass the full decision rule."""
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle
    H = [1, 3, 6, 12, 24]; refs = [('GINE-GRU + daily lag', 'v1'), ('DCRNN', 'dcrnn'), ('Graph WaveNet', 'gwnet'), ('LightGBM', 'lgbm')]
    fam = {'v1': 'ST-PIGNN v1 + daily lag', 'dcrnn': 'DCRNN', 'gwnet': 'Graph WaveNet', 'lgbm': 'LightGBM'}
    cities = [('London (46)', 'protocol_v4'), ('Tokyo (50)', 'tokyo'), ('Nagoya (50)', 'nagoya'), ('Matsue (5)', 'matsue'), ('Lucknow (5)', 'lucknow'), ('Bengaluru (15)', 'protocol_v4_blr')]
    cmap = LinearSegmentedColormap.from_list('d', [BLUE, '#f4f4f4', ORANGE])
    fig, axes = plt.subplots(1, 4, figsize=(7, 2.6), sharey=True)
    for ax, (name, k) in zip(axes, refs):
        for i, (_, c) in enumerate(cities):
            if c.startswith('protocol'):
                rows = json.loads((R/c/'v4_test.json').read_text())['families'][f'ST-PIGNN v2 alone vs {fam[k]}']; flip = False
            else:
                comp = json.loads((ROOT/f'multicity/results/{c}_test.json').read_text())['comparisons']; flip = f'v2 vs {k}' not in comp
                rows = comp[f'{k} vs v2' if flip else f'v2 vs {k}']
            for r in rows:
                j = H.index(r['horizon']); v = 100*((r['mae_b']/r['mae_a'] if flip else r['mae_a']/r['mae_b']) - 1)
                ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, color=cmap((np.clip(v, -15, 15) + 15)/30), lw=0))
                if r['result'] in ('A better', 'B better'): ax.add_patch(Rectangle((j - .44, i - .44), .88, .88, fill=False, ec=INK, lw=1))
                ax.text(j, i, f'{v:+.0f}'.replace('-', '\u2212').replace('+0', '0').replace('\u22120', '0'), ha='center', va='center', fontsize=6.8, color=INK)
        ax.set_xlim(-.5, 4.5); ax.set_ylim(5.5, -.5); ax.set_xticks(range(5)); ax.set_xticklabels(H); ax.set_title('vs ' + name, loc='left'); ax.tick_params(length=0)
        [x.set_visible(False) for x in ax.spines.values()]
    axes[0].set_yticks(range(6)); axes[0].set_yticklabels([c for c, _ in cities]); fig.supxlabel('Forecast horizon (h)', fontsize=8, y=.03)
    fig.tight_layout(w_pad=.5); fig.savefig(OUT/'six_cities.pdf'); plt.close(fig)


if __name__ == '__main__':
    networks(); london(); controls(); skill(); permutation(); forecast_weather(); six_cities()
