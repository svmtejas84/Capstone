#!/usr/bin/env python3
"""Control for departure.py: LightGBM given the same departure-from-normal information (post-hoc, both cities).

LightGBM's 84 features (lgbm.py) plus, per (target hour, station): the recent normal mu and spread sigma, the anchor's
departure, the station's departure at the issue hour, and the mean departure of upwind stations delayed by advection
(the unweighted version of the graph term) with its count. Settings (objective, leaves) are the frozen LightGBM ones;
tree count by early stopping on validation, as for the baseline; 5 seeds. Output: DATA/{split}_predictions/v4_lgbmdep/.
  LONDON_PROTOCOL=v4|v4_blr python london/model/lgbm_departure.py [--split validation|test]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, HORIZONS, RUNS, SEEDS  # noqa: E402
from departure import DepartureContext  # noqa: E402
from lgbm import BASE, MAX_TREES, PATIENCE, Data, residual_target, to_ug  # noqa: E402
from lgbm_oof import settings  # noqa: E402

OUT = DATA/'lgbm_departure'


def dep_features(dc, t, s, chunk=200000):
    h = dc.horizon; c = t - h; n = dc.n; T = len(dc.times)
    mu, sig = dc.mu_c[c, s], dc.sig_c[c, s]
    az = (np.log1p(np.clip(dc.anchor[c, s], 0, None)) - dc.mu)/dc.sd
    own = dc.dep_hour[np.maximum(c - 1, 0), s]
    up_mean = np.zeros(len(t)); up_n = np.zeros(len(t))
    for a in range(0, len(t), chunk):
        cc, ss = c[a:a + chunk], s[a:a + chunk]
        spd, to = dc.speed[cc], dc.towards[cc]                      # [P, N] wind at the source stations
        ang = to - dc.pair_bearing[ss]                               # j -> i bearings for receiver i = ss
        along = np.nan_to_num(spd*np.cos(ang), nan=0.0)
        tau = np.where(along > 0.5, dc.pair_km[ss]/np.maximum(along*3.6, 1e-3), np.inf)
        ok = (tau <= 24) & (np.arange(n)[None] != ss[:, None])
        lag = np.clip(cc[:, None] - 1 - np.round(np.where(ok, tau, 0)).astype(int), 0, T - 1)
        dep = dc.dep_hour[lag, np.arange(n)[None]]
        ok &= np.isfinite(dep)
        up_n[a:a + chunk] = ok.sum(1); up_mean[a:a + chunk] = np.where(ok, dep, 0).sum(1)/np.maximum(ok.sum(1), 1)
    up_mean[up_n == 0] = np.nan
    cols = np.column_stack((mu, sig, (az - mu)/sig, own, up_mean, up_n)).astype(np.float32)
    return cols, ['dep_mu', 'dep_sigma', 'dep_anchor', 'dep_own_issue', 'dep_upwind_mean', 'dep_upwind_n']


def run(split):
    OUT.mkdir(parents=True, exist_ok=True); log = []
    for h in HORIZONS:
        splits = ('train', 'validation') if split == 'validation' else ('test',)
        d = Data(h, splits=splits); dc = DepartureContext(h, 'full', 32, device='cpu')
        extra = {k: dep_features(dc, *d.pairs[k]) for k in splits}
        X = {k: np.column_stack((d.x[k], extra[k][0])) for k in splits}; names = d.names + extra[splits[0]][1]
        params, _ = settings(h); cat = [names.index('station')]
        for seed in SEEDS:
            f = OUT/f'h{h}_seed{seed}.txt'
            if split == 'validation':
                (tt, st), (tv, sv) = d.pairs['train'], d.pairs['validation']; yv = d.truth['validation']; ctx = d.ctx
                if not f.exists():
                    tr = lgb.Dataset(X['train'], residual_target(ctx, tt, st), feature_name=names, categorical_feature=cat, free_raw_data=False)
                    va = lgb.Dataset(X['validation'], residual_target(ctx, tv, sv), reference=tr, categorical_feature=cat)
                    feval = lambda p, _: ('mae_ug', float(np.abs(to_ug(ctx, p, tv, sv) - yv).mean()), False)
                    b = lgb.train(BASE | params | dict(seed=seed, metric='None'), tr, MAX_TREES, valid_sets=[va], feval=feval,
                                  callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
                    b.save_model(str(f), num_iteration=b.best_iteration)
            b = lgb.Booster(model_file=str(f)); k = splits[-1]; tk, sk = d.pairs[k]
            pred = to_ug(d.ctx, b.predict(X[k]), tk, sk)
            out = DATA/f'{k}_predictions'/'v4_lgbmdep'/f'h{h}_seed{seed}.npz'; out.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(out, pred=pred, truth=d.truth[k], time_index=tk, station_index=sk)
            rec = dict(split=k, horizon_hours=h, seed=seed, mae=float(np.abs(pred - d.truth[k]).mean())); log.append(rec); print(json.dumps(rec), flush=True)
    (RUNS/f'lgbm_departure_{split}.json').write_text(json.dumps(log, indent=1) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--split', choices=['validation', 'test'], default='validation')
    run(ap.parse_args().split)
