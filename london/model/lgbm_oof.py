#!/usr/bin/env python3
"""Out-of-fold LightGBM forecasts for the training years (protocol v4, amendment 2).

The hybrid models learn a correction on top of LightGBM. To train that correction honestly, LightGBM's forecast for a
training hour must come from a model that never saw that hour. Each calendar year of the training period is forecast
by LightGBM models fitted on the other training years, with 7 days purged on each side of the held-out year. Settings
(objective, leaves) and each seed's tree count are those of the frozen LightGBM baseline (lgbm.py); the 5 seed
forecasts are averaged in µg/m³, as the baseline ensemble is.

Output: DATA/lgbm_oof/h{h}.npz with time_index, station_index, pred (µg/m³), fold (year).
Usage: LONDON_PROTOCOL=v4 python london/model/lgbm_oof.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from lgbm import BASE, Data, residual_target, to_ug  # noqa: E402

assert PROTOCOL.startswith('v4')
OUT = DATA/'lgbm_oof'
PURGE_H = 168


def settings(h):
    grid = json.loads((RUNS/'lgbm_grid.json').read_text()); seeds = json.loads((RUNS/'lgbm_seeds.json').read_text())
    best = min((r for r in grid if r['horizon_hours'] == h), key=lambda r: (r['validation_mae'], r['num_leaves']))
    params = dict(objective=best['objective'], num_leaves=best['num_leaves'])
    trees = {r['seed']: r['best_iteration'] for r in seeds if r['horizon_hours'] == h}
    for r in seeds:
        if r['horizon_hours'] == h:
            assert r['objective'] == params['objective'] and r['num_leaves'] == params['num_leaves']
    return params, trees


def main():
    OUT.mkdir(parents=True, exist_ok=True); log = []
    for h in HORIZONS:
        out = OUT/f'h{h}.npz'
        if out.exists():
            continue
        d = Data(h, splits=('train',)); ctx = d.ctx; t, s = d.pairs['train']; X = d.x['train']
        target = residual_target(ctx, t, s); year = ctx.times[t].year.to_numpy()
        params, trees = settings(h); cat = [d.names.index('station')]
        pred = np.full(len(t), np.nan)
        for y in np.unique(year):
            held = year == y
            lo, hi = t[held].min() - PURGE_H, t[held].max() + PURGE_H
            fit_rows = ~held & ((t < lo) | (t > hi))
            ds = lgb.Dataset(X[fit_rows], target[fit_rows], feature_name=d.names, categorical_feature=cat, free_raw_data=False)
            seeds = []
            for seed in SEEDS:
                b = lgb.train(BASE | params | dict(seed=seed, metric='None'), ds, trees[seed])
                seeds.append(to_ug(ctx, b.predict(X[held]), t[held], s[held]))
            pred[held] = np.mean(seeds, 0)
            rec = dict(horizon_hours=h, fold=int(y), n_fit=int(fit_rows.sum()), n_held=int(held.sum()),
                       oof_mae=float(np.abs(pred[held] - d.truth['train'][held]).mean()))
            log.append(rec); print(json.dumps(rec), flush=True)
        assert np.isfinite(pred).all()
        np.savez_compressed(out, time_index=t, station_index=s, pred=pred, truth=d.truth['train'], fold=year,
                            array_sha256=ctx.array_sha256)
    if log:
        f = RUNS/'lgbm_oof.json'; old = json.loads(f.read_text()) if f.exists() else []
        f.write_text(json.dumps(old + log, indent=1) + '\n')


if __name__ == '__main__':
    main()
