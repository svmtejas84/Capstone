#!/usr/bin/env python3
"""Ablation of the departure-from-normal (DN) features of lgbm_departure.py, on validation only.

Variants (same frozen objective/leaves, trees by early stopping on validation, as DN-GBM):
  full            all six DN features (= lgbm_departure.py; recomputed here with the same seeds)
  no_upwind       without dep_upwind_mean and dep_upwind_n
  no_delay        upwind mean taken at the issue hour (no advection delay)
  no_normal       without dep_mu and dep_sigma (the departures stay)
  anchor_only     only dep_anchor
  no_anchor_dep   without dep_anchor
Writes results/protocol_<p>/dn_ablation.json and .md.  LONDON_PROTOCOL=v4|v4_blr python london/model/dn_ablation.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import holm, paired  # noqa: E402
from context import HORIZONS, PROTOCOL, RUNS  # noqa: E402
from departure import DepartureContext  # noqa: E402
from lgbm import BASE, MAX_TREES, PATIENCE, Data, residual_target, to_ug  # noqa: E402
from lgbm_departure import dep_features  # noqa: E402
from lgbm_oof import settings  # noqa: E402

SEEDS = [11, 23, 37] if PROTOCOL == 'v4_blr' else [11]
DEP = ['dep_mu', 'dep_sigma', 'dep_anchor', 'dep_own_issue', 'dep_upwind_mean', 'dep_upwind_n']
VARIANTS = {'full': DEP, 'no_upwind': DEP[:4], 'no_delay': DEP, 'no_normal': DEP[2:], 'anchor_only': ['dep_anchor'],
            'no_anchor_dep': [d for d in DEP if d != 'dep_anchor']}
OUT = RUNS/'dn_ablation.json'


def undelayed_upwind(dc, t, s, chunk=200000):
    """Upwind mean of departures as in dep_features, but read at the issue hour c - 1 (no advection delay)."""
    c = t - dc.horizon; n = dc.n; out = np.full(len(t), np.nan, np.float32); cm1 = np.maximum(c - 1, 0)
    for a in range(0, len(t), chunk):
        cc, ss = c[a:a + chunk], s[a:a + chunk]
        ang = dc.towards[cc] - dc.pair_bearing[ss]
        along = np.nan_to_num(dc.speed[cc]*np.cos(ang), nan=0.0)
        tau = np.where(along > 0.5, dc.pair_km[ss]/np.maximum(along*3.6, 1e-3), np.inf)
        ok = (tau <= 24) & (np.arange(n)[None] != ss[:, None])
        dep = dc.dep_hour[cm1[a:a + chunk]]; ok &= np.isfinite(dep)
        k = ok.sum(1); m = np.where(ok, dep, 0).sum(1)/np.maximum(k, 1); m[k == 0] = np.nan; out[a:a + chunk] = m
    return out


def main():
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    os.environ.setdefault('OMP_NUM_THREADS', '16')
    for h in HORIZONS:
        d = Data(h, splits=('train', 'validation')); dc = DepartureContext(h, 'full', 32, device='cpu')
        F = {k: dep_features(dc, *d.pairs[k])[0] for k in ('train', 'validation')}
        U = {k: undelayed_upwind(dc, *d.pairs[k]) for k in ('train', 'validation')}
        params, _ = settings(h); ctx = d.ctx
        (tt, st), (tv, sv) = d.pairs['train'], d.pairs['validation']; yv = d.truth['validation']
        for v, cols in VARIANTS.items():
            for seed in SEEDS:
                key = f'{v}|{h}|{seed}'
                if key in res:
                    continue
                X = {}
                for k in ('train', 'validation'):
                    f = F[k].copy()
                    if v == 'no_delay':
                        f[:, DEP.index('dep_upwind_mean')] = U[k]
                    X[k] = np.column_stack((d.x[k], f[:, [DEP.index(c) for c in cols]]))
                names = d.names + cols; cat = [names.index('station')]
                tr = lgb.Dataset(X['train'], residual_target(ctx, tt, st), feature_name=names, categorical_feature=cat, free_raw_data=False)
                va = lgb.Dataset(X['validation'], residual_target(ctx, tv, sv), reference=tr, categorical_feature=cat)
                feval = lambda p, _: ('mae_ug', float(np.abs(to_ug(ctx, p, tv, sv) - yv).mean()), False)
                b = lgb.train(BASE | params | dict(seed=seed, metric='None'), tr, MAX_TREES, valid_sets=[va], feval=feval,
                              callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
                pred = to_ug(ctx, b.predict(X['validation'], num_iteration=b.best_iteration), tv, sv)
                res[key] = dict(mae=float(np.abs(pred - yv).mean()), trees=b.best_iteration)
                np.save(RUNS/f'dn_ablation_pred_{v}_h{h}_s{seed}.npy', pred.astype(np.float32))
                OUT.write_text(json.dumps(res, indent=1)); print(key, res[key], flush=True)
        np.save(RUNS/f'dn_ablation_truth_h{h}.npy', yv.astype(np.float32)); np.save(RUNS/f'dn_ablation_t_h{h}.npy', tv)
    # report: ensemble over seeds; paired test of each variant against full
    md = [f'# DN feature ablation ({PROTOCOL}, validation; seeds {SEEDS})', '', '| Variant | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |',
          '|---|' + '---|'*len(HORIZONS)]
    ens = {(v, h): np.mean([np.load(RUNS/f'dn_ablation_pred_{v}_h{h}_s{s}.npy') for s in SEEDS], 0) for v in VARIANTS for h in HORIZONS}
    y = {h: np.load(RUNS/f'dn_ablation_truth_h{h}.npy') for h in HORIZONS}; t = {h: np.load(RUNS/f'dn_ablation_t_h{h}.npy') for h in HORIZONS}
    for v in VARIANTS:
        md.append(f'| {v} | ' + ' | '.join(f'{np.abs(ens[v, h] - y[h]).mean():.3f}' for h in HORIZONS) + ' |')
    tests = {}
    for v in [x for x in VARIANTS if x != 'full']:
        rows = [paired(t[h], y[h], ens[v, h], ens['full', h]) | dict(horizon=h) for h in HORIZONS]; holm(rows); tests[v] = rows
        md.append(''); md.append(f'{v} − full: ' + ', '.join(f"{r['horizon']} h {r['diff_mae']:+.3f} ({'worse' if r['ci_low'] > 0 and r['p_holm'] < .05 else 'better' if r['ci_high'] < 0 and r['p_holm'] < .05 else 'tie'})" for r in rows))
    (RUNS/'dn_ablation.md').write_text('\n'.join(md) + '\n'); (RUNS/'dn_ablation_tests.json').write_text(json.dumps(tests, indent=1, default=float))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
