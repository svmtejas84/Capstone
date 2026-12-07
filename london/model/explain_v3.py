#!/usr/bin/env python3
"""Explain the frozen London v3 models on the 2025 test year.

Models: the Bengaluru model (GINEConv-GRU, original graph), the attention model
and LightGBM (the blend is their weighted average, weights in the selection
file). Same 2025 sample of issue hours for all three, 5 seeds each.

  neural    Integrated Gradients by channel group, lookback age and station
            relation (own / 4 nearest / other); permutation importance in µg/m³.
  attention attention weights against distance between stations.
  LightGBM  TreeSHAP (exact Shapley values for trees, LightGBM pred_contrib)
            by feature group; permutation importance on the same groups.

Read-only on models and data: nothing is refitted, no setting changes.
Method notes: model/explain_core.py. Output: results/protocol_v3/explainability.{json,md}

Usage: LONDON_PROTOCOL=v3 python london/model/explain_v3.py [--hours 384]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from attention import V2, AttentionContext  # noqa: E402
from compare_v2 import attn_cells  # noqa: E402
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS, WEATHER, LondonContext  # noqa: E402
from explain_core import gine_edge_diagnostic, integrated_gradients, permutation_importance, shares, training_baseline  # noqa: E402
from lgbm import tabular, to_ug  # noqa: E402

assert PROTOCOL == 'v3' and not WEATHER
torch.backends.cudnn.enabled = False  # cuDNN GRUs cannot backpropagate in eval mode; plain kernels can
GROUPS = {'PM2.5 history': [0, 1, 2, 16], 'PM10': [3, 4, 5], 'NO2': [6, 7, 8], 'wind': [9, 10], 'temperature': [11],
          'humidity': [12], 'pressure': [13], 'precipitation': [14], 'elevation': [15], 'calendar': [17, 18, 19, 20]}
PERM_GROUPS = {k: v for k, v in GROUPS.items() if k != 'elevation'}  # fixed per station: swapping hours changes nothing


def lgbm_group(name):
    if name in ('anchor_z', 'pm25_value_z', 'pm25_valid', 'pm25_age_frac') or name.startswith('pm25_lag') or name.startswith(
            ('pm25_mean', 'pm25_std', 'pm25_min', 'pm25_max', 'pm25_count', 'pm25_change', 'pm25_T_minus')):
        return 'PM2.5 history'
    if name.startswith(('network_', 'knn4_')) or name == 'pm25_minus_network':
        return 'other stations PM2.5'
    if name.startswith('pm10'):
        return 'PM10'
    if name.startswith('no2'):
        return 'NO2'
    if 'u10' in name or 'v10' in name:
        return 'wind'
    for key, g in (('temperature', 'temperature'), ('humidity', 'humidity'), ('pressure', 'pressure'), ('precipitation', 'precipitation')):
        if key in name:
            return g
    if name == 'elevation_z':
        return 'elevation'
    if name == 'station':
        return 'station identity'
    return 'calendar'


def sample_hours(ctx, n, seed=2026):
    hours = ctx.hours['test']
    return np.sort(np.random.default_rng(seed + ctx.horizon).choice(hours, min(n, len(hours)), replace=False))


def window(ctx, hours):
    keep = ctx.hours['test']; ctx.hours['test'] = hours
    try:
        index, x, y, valid, anchor, _ = next(ctx.batches('test'))
    finally:
        ctx.hours['test'] = keep
    assert np.array_equal(index, hours)
    return x, y.cpu().numpy(), valid.cpu().numpy(), anchor


def load(ctx, cell):
    m = ctx.make(); m.load_state_dict(torch.load(cell/'best.pt', map_location=ctx.device, weights_only=False)['state_dict']); m.eval()
    return m


def explain_neural(ctx, cells, hours, kind):
    x, y, valid, anchor = window(ctx, hours)
    anchor_z = (torch.log1p(anchor.clamp_min(0)) - ctx.mu)/ctx.sd
    models = [load(ctx, c) for c in cells]
    call = (lambda m, z: m(z, ctx.edge_index, ctx.edge_distance)) if kind == 'gnn' else (lambda m, z: m(z))
    src, dst = ctx.edge_np if kind == 'gnn' else LondonContext(ctx.horizon, 'original', device='cpu').edge_np
    nb = {j: list(src[dst == j]) for j in range(ctx.n)}
    targets = [j for j in range(ctx.n) if ctx.scored['test'][j]]
    base = training_baseline(ctx.batches('train', shuffle_seed=7))
    agg = None
    for m in models:
        r = integrated_gradients(lambda z, m=m: call(m, z), x, base, valid, targets, nb, GROUPS, internal=512 if kind == 'gnn' else 192)
        if agg is None:
            agg = r
        else:
            for k in ('group', 'lag', 'relation'):
                for kk in agg[k]:
                    agg[k][kk] += r[k][kk]
            agg['channel_signed'] += r['channel_signed']; agg['channel_abs'] += r['channel_abs']
            agg['deltas'] = np.concatenate([agg['deltas'], r['deltas']]); agg['total'] += r['total']; agg['n'] += r['n']

    @torch.no_grad()
    def predict_ug(z):
        return np.mean([torch.expm1((call(m, z) + anchor_z)*ctx.sd + ctx.mu).cpu().numpy() for m in models], 0)

    base_mae, perm = permutation_importance(predict_ug, x, y, valid, PERM_GROUPS, targets)
    names = ctx.fit['feature_names'] + ['pm25_input_missing', 'hour_sin', 'hour_cos', 'weekday_sin', 'weekday_cos']
    mean_attr = np.abs(agg['deltas']).mean() if len(agg['deltas']) else 0.0
    out = dict(n_forecasts=int(agg['n']//len(models)), seeds=len(models), sample_mae=base_mae,
               ig_share_by_group=shares(agg['group']), ig_share_by_lookback=shares(agg['lag']), ig_share_by_station=shares(agg['relation']),
               ig_signed_mean_by_channel={n: float(v/agg['n']) for n, v in zip(names, agg['channel_signed'])},
               ig_completeness_abs_delta_mean=float(mean_attr), ig_completeness_abs_delta_max=float(agg['deltas'].max()),
               ig_mean_abs_attribution_sum=float(agg['total']/agg['n']),
               permutation=perm)
    if kind == 'gnn':
        out['gine_edge_diagnostic'] = gine_edge_diagnostic(models[0], x[:, -1], ctx.edge_distance)
    if kind == 'attn':
        w = np.mean([m.attention_weights(x).cpu().numpy().mean(0) for m in models], 0)  # [receiving, attended]
        d = np.linalg.norm(ctx.xy[:, None] - ctx.xy[None], axis=-1)
        off = ~np.eye(ctx.n, dtype=bool); rec = np.array(targets)
        wi, di = w[rec][off[rec]], d[rec][off[rec]]
        knn = np.zeros_like(w, bool)
        for j in range(ctx.n):
            knn[j, nb[j]] = True
        out['attention'] = dict(self_weight_mean=float(np.diag(w)[rec].mean()), uniform_weight=1/ctx.n,
                                weight_to_4_nearest=float(w[rec][knn[rec]].sum()/len(rec)),
                                weight_to_4_nearest_if_uniform=4/ctx.n,
                                spearman_weight_vs_distance=float(spearman(wi, di)))
    return out


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return np.corrcoef(ra, rb)[0, 1]


def explain_lgbm(h, hours):
    ctx = LondonContext(h, 'original', device='cpu')
    t, s = np.nonzero(ctx.observed[hours][:, ctx.scored['test']])
    st = np.flatnonzero(ctx.scored['test'])[s]; t = hours[t]
    X, names = tabular(ctx, t, st); y = ctx.y[t, st]
    groups = {}
    for k, n in enumerate(names):
        groups.setdefault(lgbm_group(n), []).append(k)
    boosters = [lgb.Booster(model_file=str(V2/'lgbm'/f'h{h}_seed{seed}.txt')) for seed in SEEDS]
    shap = np.zeros((len(t), len(names)))
    for b in boosters:
        shap += np.abs(b.predict(X, pred_contrib=True)[:, :-1])
    shap /= len(boosters)
    gshare = shares({g: float(shap[:, ix].sum()) for g, ix in groups.items()})
    top = dict(sorted(((n, float(shap[:, k].mean())) for k, n in enumerate(names)), key=lambda kv: -kv[1])[:15])

    def pred(Xp):
        return np.mean([to_ug(ctx, b.predict(Xp), t, st) for b in boosters], 0)
    base = pred(X); base_mae = float(np.abs(base - y).mean()); rng = np.random.default_rng(2026); perm = {}
    for g, ix in groups.items():
        if g in ('elevation', 'station identity'):
            continue
        rises = []
        for _ in range(3):
            Xp = X.copy(); Xp[:, ix] = X[rng.permutation(len(X))][:, ix]
            rises.append(float(np.abs(pred(Xp) - y).mean()) - base_mae)
        perm[g] = dict(mae_rise=float(np.mean(rises)), sd=float(np.std(rises)), pct=100*float(np.mean(rises))/base_mae)
    return dict(n_forecasts=len(t), seeds=len(boosters), sample_mae=base_mae, shap_share_by_group=gshare,
                shap_top15_mean_abs=top, permutation=perm)


def report(res):
    L = ['# London v3: what the final models rely on (2025 test sample)', '',
         'Frozen models, 5 seeds each, the same 2025 issue hours for every model. Integrated Gradients (neural models) and '
         'TreeSHAP (LightGBM) give each input a share of the forecast; permutation importance gives the rise in MAE (µg/m³) '
         'when an input group is taken from other, random hours. Method notes: `model/explain_core.py`. '
         'These describe the models, not the atmosphere: they are not causal.', '']
    models = [('gnn', 'Bengaluru model (GINEConv-GRU)', 'ig_share_by_group'), ('attn', 'attention', 'ig_share_by_group'),
              ('lgbm', 'LightGBM', 'shap_share_by_group')]
    groups = list(dict.fromkeys(['PM2.5 history', 'other stations PM2.5', *GROUPS, 'station identity']))
    for key, title, field in models:
        L += [f'## {title}: share of attribution by input group', '', '| Group | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |',
              '|---|' + '---:|'*len(HORIZONS)]
        for g in groups:
            vals = [res[str(h)][key][field].get(g) for h in HORIZONS]
            if all(v is None for v in vals):
                continue
            L.append(f'| {g} | ' + ' | '.join('' if v is None else f'{100*v:.1f}%' for v in vals) + ' |')
        L += ['', f'**Permutation importance ({title})**: rise in MAE, µg/m³ (% of the sample MAE)', '',
              '| Group | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---:|'*len(HORIZONS)]
        pg = list(res[str(HORIZONS[0])][key]['permutation'])
        for g in pg:
            L.append(f'| {g} | ' + ' | '.join(f"{res[str(h)][key]['permutation'][g]['mae_rise']:+.3f} ({res[str(h)][key]['permutation'][g]['pct']:+.0f}%)" for h in HORIZONS) + ' |')
        L.append('| *sample MAE* | ' + ' | '.join(f"{res[str(h)][key]['sample_mae']:.3f}" for h in HORIZONS) + ' |')
        if key != 'lgbm':
            L += ['', '| Where the attribution sits | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---:|'*len(HORIZONS)]
            for g in ('own', 'nearest4', 'other'):
                L.append(f'| station: {g} | ' + ' | '.join(f"{100*res[str(h)][key]['ig_share_by_station'][g]:.1f}%" for h in HORIZONS) + ' |')
            bins = list(dict.fromkeys(b for h in HORIZONS for b in res[str(h)][key]['ig_share_by_lookback']))
            for b in bins:
                L.append(f'| lookback: {b} ago | ' + ' | '.join(
                    (f"{100*res[str(h)][key]['ig_share_by_lookback'][b]:.1f}%" if b in res[str(h)][key]['ig_share_by_lookback'] else '–') for h in HORIZONS) + ' |')
            if key == 'attn':
                L.append('| attention lookback (h) | ' + ' | '.join(str(res[str(h)]['attention_lookback']) for h in HORIZONS) + ' |')
            L.append('| IG completeness error, mean / max (z units) | ' + ' | '.join(
                f"{res[str(h)][key]['ig_completeness_abs_delta_mean']:.1e} / {res[str(h)][key]['ig_completeness_abs_delta_max']:.1e}" for h in HORIZONS) + ' |')
            L.append('| mean total |attribution| (z units) | ' + ' | '.join(f"{res[str(h)][key]['ig_mean_abs_attribution_sum']:.3f}" for h in HORIZONS) + ' |')
        else:
            L += ['', 'Top LightGBM features by mean |SHAP| (6 h): ' + ', '.join(f'`{n}`' for n in list(res['6']['lgbm']['shap_top15_mean_abs'])[:10])]
        L.append('')
    d = res['6']['gnn'].get('gine_edge_diagnostic')
    if d:
        L += ['## Why the graph carries no neighbour information', '',
              f"The Bengaluru model's GINEConv layers receive the raw distance in metres as the edge feature (median {d['edge_attr_median']:.0f} m). "
              f"In the first layer the edge term of each message is about {d['ratio']:.0f} times larger than the sending station's own embedding "
              f"(median {d['edge_term_median_abs']:.0f} vs {d['node_term_median_abs']:.2f}), and {100*d['share_units_always_off']:.0f}% of message units are switched off "
              'by the ReLU whatever the neighbour reports. Neighbour messages therefore act as a near-constant, distance-dependent offset, '
              'which LayerNorm then scales away; the station\'s own inputs reach the output through the residual path. This matches the '
              'attribution (own station about 100%) and the RQ1 result (no benefit from the real graph over self-loops or rewiring).', '']
    L += ['## Attention weights', '', '| | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---:|'*len(HORIZONS)]
    for k, lab in (('self_weight_mean', 'weight on itself'), ('uniform_weight', 'uniform weight (1/N)'), ('weight_to_4_nearest', 'weight on 4 nearest'),
                   ('weight_to_4_nearest_if_uniform', 'same, if uniform'), ('spearman_weight_vs_distance', 'Spearman ρ, weight vs distance')):
        L.append(f'| {lab} | ' + ' | '.join(f"{res[str(h)]['attn']['attention'][k]:.3f}" for h in HORIZONS) + ' |')
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--hours', type=int, default=384); a = ap.parse_args()
    out_json = RUNS/'explainability.json'
    res = json.loads(out_json.read_text()) if out_json.exists() else {}
    for h in HORIZONS:
        if str(h) in res and {'gnn', 'attn', 'lgbm'} <= set(res[str(h)]):
            continue
        start = time.perf_counter()
        gctx = LondonContext(h, 'original')
        lb, acells = attn_cells(h, False)
        actx = AttentionContext(h, lb)
        hours = np.intersect1d(sample_hours(gctx, a.hours), actx.hours['test'])
        gcells = [DATA/'training'/'graph'/f'h{h}_seed{s}_original' for s in SEEDS]
        r = dict(issue_hours=len(hours), attention_lookback=lb)
        r['gnn'] = explain_neural(gctx, gcells, hours, 'gnn'); del gctx; torch.cuda.empty_cache()
        r['attn'] = explain_neural(actx, acells, hours, 'attn'); del actx; torch.cuda.empty_cache()
        r['lgbm'] = explain_lgbm(h, hours)
        r['elapsed_seconds'] = time.perf_counter() - start
        res[str(h)] = r
        out_json.write_text(json.dumps(res, indent=2) + '\n')
        print(json.dumps(dict(h=h, seconds=round(r['elapsed_seconds']), gnn=r['gnn']['ig_share_by_group'], lgbm=r['lgbm']['shap_share_by_group'])), flush=True)
    (RUNS/'explainability.md').write_text(report(res))
    print(report(res))


if __name__ == '__main__':
    main()
