#!/usr/bin/env python3
"""Explain the final Bengaluru model (V5 ST-PIGNN + daily lag) on its test period.

Same methods as London (`london/model/explain_core.py`): Integrated Gradients
by channel group, lookback age and station relation (own / 4 nearest / other),
and permutation importance in µg/m³, on a fixed sample of test issue hours,
5 seeds. Read-only: frozen V5 checkpoints from
final_blr_results/controlled_validation_v5/training/lag24/ (hashes checked).

Earlier Captum runs (final_three_pillars/captum) covered older v2c/v2r
checkpoints on 9-18 hand-picked examples; this covers the final model.

Run from bangalore/:  PYTHONPATH=. python scripts/explain_v5_final.py
Output: results/explainability_v5_final/explainability.{json,md}
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT.parent/'london/model')]
from explain_core import gine_edge_diagnostic, integrated_gradients, permutation_importance, shares, training_baseline  # noqa: E402
from final_blr_results.controlled_validation_v5.scripts.train_graph_lag import V5, ExperimentalContext  # noqa: E402

torch.backends.cudnn.enabled = False
SEEDS, HORIZONS = [11, 23, 37, 51, 79], [1, 3, 6, 12, 24]
NAMES = ['pm25_lagged', 'pm10', 'no2', 'so2', 'co', 'wind_speed', 'wind_gusts', 'temperature', 'humidity', 'surface_pressure',
         'wind_direction_sin', 'wind_direction_cos', 'elevation', 'pm25_input_imputed', 'hour_sin', 'hour_cos', 'weekday_sin',
         'weekday_cos', 'daily_lag_value', 'daily_lag_genuine', 'daily_lag_age']
GROUPS = {'PM2.5 history': [0, 13], 'daily lag (PM2.5 24 h before target)': [18, 19, 20], 'PM10': [1], 'NO2': [2], 'SO2': [3],
          'CO': [4], 'wind': [5, 6, 10, 11], 'temperature': [7], 'humidity': [8], 'pressure': [9], 'elevation': [12],
          'calendar': [14, 15, 16, 17]}
PERM = {k: v for k, v in GROUPS.items() if k != 'elevation'}
OUT = ROOT/'results/explainability_v5_final'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def explain(h, n_hours=384):
    ctx = ExperimentalContext(h, 'lag24')
    hours = np.sort(np.random.default_rng(2026 + h).choice(ctx.hours['test'], min(n_hours, len(ctx.hours['test'])), replace=False))
    keep = ctx.hours['test']; ctx.hours['test'] = hours
    index, x, y, valid, anchor, wind = next(ctx.batches('test')); ctx.hours['test'] = keep
    assert np.array_equal(index, hours)
    y, valid = y.cpu().numpy(), valid.cpu().numpy()
    anchor_z = (torch.log1p(anchor.clamp_min(0)) - ctx.mu)/ctx.sd
    models = []
    for s in SEEDS:
        cell = V5/'training'/'lag24'/f'h{h}_seed{s}'
        rec = json.loads((cell/'COMPLETE.json').read_text()); assert sha(cell/'best.pt') == rec['checkpoint_sha256']
        m = ctx.make('stpignn_lambda0'); m.load_state_dict(torch.load(cell/'best.pt', map_location=ctx.device, weights_only=False)['state_dict']); m.eval()
        models.append(m)
    call = lambda m, z: m(z, ctx.edge_index, ctx.edge_distance)  # noqa: E731
    src, dst = ctx.edge_index.cpu().numpy()
    nb = {j: list(src[dst == j]) for j in range(ctx.n)}
    targets = [j for j in range(ctx.n) if valid[:, j].any()]
    base = training_baseline(ctx.batches('train', shuffle_seed=7))
    agg = None
    for m in models:
        r = integrated_gradients(lambda z, m=m: call(m, z), x, base, valid, targets, nb, GROUPS, internal=512)
        if agg is None:
            agg = r
        else:
            for k in ('group', 'lag', 'relation'):
                for kk in agg[k]:
                    agg[k][kk] += r[k][kk]
            agg['channel_signed'] += r['channel_signed']; agg['deltas'] = np.concatenate([agg['deltas'], r['deltas']])
            agg['total'] += r['total']; agg['n'] += r['n']

    @torch.no_grad()
    def predict_ug(z):
        return np.mean([torch.expm1((call(m, z) + anchor_z)*ctx.sd + ctx.mu).cpu().numpy() for m in models], 0)
    base_mae, perm = permutation_importance(predict_ug, x, y, valid, PERM, targets)
    diag = gine_edge_diagnostic(models[0], x[:, -1], ctx.edge_distance)
    return dict(gine_edge_diagnostic=diag, issue_hours=len(hours), n_forecasts=int(agg['n']//len(models)), seeds=len(models), sample_mae=base_mae,
                ig_share_by_group=shares(agg['group']), ig_share_by_lookback=shares(agg['lag']), ig_share_by_station=shares(agg['relation']),
                ig_signed_mean_by_channel={n: float(v/agg['n']) for n, v in zip(NAMES, agg['channel_signed'])},
                ig_completeness_abs_delta_mean=float(agg['deltas'].mean()), ig_completeness_abs_delta_max=float(agg['deltas'].max()),
                ig_mean_abs_attribution_sum=float(agg['total']/agg['n']), permutation=perm)


def report(res):
    H = HORIZONS
    L = ['# Bengaluru final model (V5 ST-PIGNN + daily lag): what it relies on', '',
         'Test period 2025-09-23 to 2026-03-28 (examined in earlier rounds, so descriptive only), fixed sample of issue hours, '
         '5 frozen seeds. Integrated Gradients share by input group, lookback age and station; permutation importance as the '
         'rise in MAE (µg/m³) when a group is taken from other random hours. Not causal. Method: `london/model/explain_core.py`.', '',
         '## Share of Integrated Gradients attribution by input group', '', '| Group | ' + ' | '.join(f'{h} h' for h in H) + ' |',
         '|---|' + '---:|'*len(H)]
    for g in GROUPS:
        L.append(f'| {g} | ' + ' | '.join(f"{100*res[str(h)]['ig_share_by_group'][g]:.1f}%" for h in H) + ' |')
    L += ['', '## Permutation importance: rise in MAE, µg/m³ (% of sample MAE)', '', '| Group | ' + ' | '.join(f'{h} h' for h in H) + ' |',
          '|---|' + '---:|'*len(H)]
    for g in res[str(H[0])]['permutation']:
        L.append(f'| {g} | ' + ' | '.join(f"{res[str(h)]['permutation'][g]['mae_rise']:+.2f} ({res[str(h)]['permutation'][g]['pct']:+.0f}%)" for h in H) + ' |')
    L.append('| *sample MAE* | ' + ' | '.join(f"{res[str(h)]['sample_mae']:.2f}" for h in H) + ' |')
    L += ['', '## Where the attribution sits', '', '| | ' + ' | '.join(f'{h} h' for h in H) + ' |', '|---|' + '---:|'*len(H)]
    for g in ('own', 'nearest4', 'other'):
        L.append(f'| station: {g} | ' + ' | '.join(f"{100*res[str(h)]['ig_share_by_station'][g]:.1f}%" for h in H) + ' |')
    for b in res[str(H[0])]['ig_share_by_lookback']:
        L.append(f'| lookback: {b} ago | ' + ' | '.join(f"{100*res[str(h)]['ig_share_by_lookback'][b]:.1f}%" for h in H) + ' |')
    L.append('| IG completeness error, mean / max (z units) | ' + ' | '.join(
        f"{res[str(h)]['ig_completeness_abs_delta_mean']:.1e} / {res[str(h)]['ig_completeness_abs_delta_max']:.1e}" for h in H) + ' |')
    d = res['6']['gine_edge_diagnostic']
    L += ['', f"GINEConv edge-term check (6 h, seed 11): raw distance median {d['edge_attr_median']:.0f} m; edge term {d['ratio']:.0f}x the sender embedding; "
          f"{100*d['share_units_always_off']:.0f}% of message units always off. Neighbour messages carry almost no information about the neighbour's inputs.", '']
    L.append('| forecasts explained | ' + ' | '.join(str(res[str(h)]['n_forecasts']) for h in H) + ' |')
    return '\n'.join(L) + '\n'


def main():
    OUT.mkdir(parents=True, exist_ok=True); f = OUT/'explainability.json'
    res = json.loads(f.read_text()) if f.exists() else {}
    for h in HORIZONS:
        if str(h) in res:
            continue
        t = time.perf_counter(); res[str(h)] = explain(h); res[str(h)]['elapsed_seconds'] = time.perf_counter() - t
        f.write_text(json.dumps(res, indent=2) + '\n')
        print(json.dumps(dict(h=h, groups=res[str(h)]['ig_share_by_group'])), flush=True)
    (OUT/'explainability.md').write_text(report(res)); print(report(res))


if __name__ == '__main__':
    main()
