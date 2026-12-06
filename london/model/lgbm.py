#!/usr/bin/env python3
"""Protocol-v2 candidate C1: LightGBM on lag + weather features (CPU).

How it works. For every scored (target hour T, station s) pair, with issue hour
c = T - h, one row of tabular features is built from the v1 arrays using only
rows <= c (pollutant rows already hold the previous hour's measurement, so
nothing after c - 1 is used). A separate model per horizon predicts the change in
standardised log PM2.5 relative to the last observed value (the anchor), the
same target the neural models learn. Missing measurements stay NaN; LightGBM
learns which way to send them, so nothing is imputed.

Why LightGBM. Gradient-boosted trees are the strongest standard tabular
baseline for short-term air-quality forecasting. If the neural model's edge over
ridge is just "nonlinear use of lags and weather", a tree model with explicit
lags should match or beat it.

Selection (2023 validation only): objective {l2, l1} x num_leaves {31, 127} at
seed 11, number of trees by early stopping on validation MAE in µg/m³. Then
5 seeds (bagging and feature sampling differ by seed) of the chosen setting.

Usage:
  python london/model/lgbm.py --stage all          # grid + seeds, validation only
  python london/model/lgbm.py --split test         # post-test 2024 scoring, needs protocol_v2 selection
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from attention import RUNS2, SELECTION2, V2  # noqa: E402
from baselines import scored_pairs  # noqa: E402
from context import HORIZONS, SEEDS, LondonContext  # noqa: E402

OUT = V2/'lgbm'
PRED = V2/'{split}_predictions'/'lgbm'
GRID = [dict(objective=o, num_leaves=n) for o in ('l2', 'l1') for n in (31, 127)]
BASE = dict(learning_rate=0.03, feature_fraction=0.7, bagging_fraction=0.8, bagging_freq=1, min_data_in_leaf=100,
            lambda_l2=1.0, num_threads=16, verbose=-1, max_bin=255)
MAX_TREES, PATIENCE = 4000, 200
PM_LAGS = range(24)
OTHER_LAGS = (0, 1, 2, 3, 6, 12, 23)
CH = dict(pm25=0, pm10=3, no2=6)  # value_z channel; +1 is the valid flag


def tabular(ctx, t, s):
    """Feature matrix for pairs (t, s). Every row index used is <= c = t - h."""
    h = ctx.horizon; c = t - h; F = ctx.features; T = len(F)
    assert (c >= 0).all()
    cols, names = [], []

    def add(x, name):
        cols.append(np.asarray(x, np.float32)); names.append(name)

    def val(row, ch, st=s):
        ok = (row >= 0) & (row <= c)
        r = np.clip(row, 0, T - 1)
        v = F[r, st, ch]
        return np.where(ok & (F[r, st, ch + 1] > 0), v, np.nan)

    for k, name in enumerate(ctx.fit['feature_names']):
        add(F[c, s, k], name)                                   # the 16 v1 channels at the issue hour
    add((np.log1p(np.clip(ctx.anchor[c, s], 0, None)) - ctx.mu)/ctx.sd, 'anchor_z')
    lags = np.stack([val(c - k, CH['pm25']) for k in PM_LAGS], 1)
    for k in PM_LAGS:
        add(lags[:, k], f'pm25_lag{k}')
    for p in ('pm10', 'no2'):
        for k in OTHER_LAGS:
            add(val(c - k, CH[p]), f'{p}_lag{k}')
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        for w in (6, 24):
            x = lags[:, :w]
            add(np.nanmean(x, 1), f'pm25_mean{w}'); add(np.nanstd(x, 1), f'pm25_std{w}')
            add(np.nanmin(x, 1), f'pm25_min{w}'); add(np.nanmax(x, 1), f'pm25_max{w}')
            add(np.isfinite(x).sum(1), f'pm25_count{w}')
        add(lags[:, 0] - lags[:, 3], 'pm25_change3')
        # same hour yesterday / two days ago: the measurement of hour T-24 sits in row T-23
        add(val(t - 23, CH['pm25']), 'pm25_T_minus_24'); add(val(t - 47, CH['pm25']), 'pm25_T_minus_48')
        # other stations at the issue hour
        for k in (0, 1, 3):
            r = np.clip(c - k, 0, T - 1)
            net = np.where(F[r, :, 1] > 0, F[r, :, 0], np.nan)
            add(np.nanmedian(net, 1), f'network_median_lag{k}')
        add(lags[:, 0] - cols[names.index('network_median_lag0')], 'pm25_minus_network')
        src, dst = ctx.edge_np
        nb = np.full((ctx.n, 4), -1)
        for j in range(ctx.n):
            got = src[dst == j][:4]; nb[j, :len(got)] = got
        neigh = np.stack([np.where(F[c, nb[s, q], 1] > 0, F[c, nb[s, q], 0], np.nan) for q in range(4)], 1)
        add(np.nanmean(neigh, 1), 'knn4_mean_lag0')
        names_w = [n for n in ctx.fit['feature_names'] if n.startswith('cds_era5')]
        for n in names_w:
            k = ctx.fit['feature_names'].index(n)
            add(np.mean([F[np.clip(c - j, 0, T - 1), s, k] for j in range(6)], 0), n + '_mean6')
    when = ctx.times[t]
    add(when.hour, 'target_hour'); add(when.dayofweek, 'target_weekday'); add(when.dayofyear, 'target_dayofyear')
    add(ctx.times[c].hour, 'issue_hour'); add(s, 'station')
    return np.column_stack(cols), names


def residual_target(ctx, t, s):
    y = (np.log1p(np.clip(ctx.y[t, s], 0, None)) - ctx.mu)/ctx.sd
    return y - (np.log1p(np.clip(ctx.anchor[t - ctx.horizon, s], 0, None)) - ctx.mu)/ctx.sd


def to_ug(ctx, z, t, s):
    anchor_z = (np.log1p(np.clip(ctx.anchor[t - ctx.horizon, s], 0, None)) - ctx.mu)/ctx.sd
    return np.expm1((z + anchor_z)*ctx.sd + ctx.mu)


class Data:
    def __init__(self, h, splits=('train', 'validation')):
        self.ctx = ctx = LondonContext(h, 'original', device='cpu')
        self.pairs = {k: scored_pairs(ctx, k) for k in splits}
        self.x = {}
        for k, (t, s) in self.pairs.items():
            self.x[k], self.names = tabular(ctx, t, s)
        self.truth = {k: ctx.y[t, s] for k, (t, s) in self.pairs.items()}


def fit(d, params, seed):
    ctx = d.ctx; (tt, st), (tv, sv) = d.pairs['train'], d.pairs['validation']
    yv = d.truth['validation']

    def mae_ug(pred, _):
        return 'mae_ug', float(np.abs(to_ug(ctx, pred, tv, sv) - yv).mean()), False

    cat = [d.names.index('station')]
    train = lgb.Dataset(d.x['train'], residual_target(ctx, tt, st), feature_name=d.names, categorical_feature=cat, free_raw_data=False)
    valid = lgb.Dataset(d.x['validation'], residual_target(ctx, tv, sv), reference=train, categorical_feature=cat)
    start = time.perf_counter()
    booster = lgb.train(BASE | params | dict(seed=seed, metric='None'), train, MAX_TREES, valid_sets=[valid], feval=mae_ug,
                        callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
    pred = to_ug(ctx, booster.predict(d.x['validation'], num_iteration=booster.best_iteration), tv, sv)
    return booster, dict(horizon_hours=ctx.horizon, seed=seed, **params, best_iteration=booster.best_iteration,
                         validation_mae=float(np.abs(pred - yv).mean()), elapsed_seconds=time.perf_counter() - start,
                         n_train=len(tt), n_features=len(d.names), array_sha256=ctx.array_sha256), pred


def save_pred(split, h, seed, pred, d):
    out = Path(str(PRED).format(split=split))/f'h{h}_seed{seed}.npz'; out.parent.mkdir(parents=True, exist_ok=True)
    t, s = d.pairs[split]
    np.savez_compressed(out, pred=pred, truth=d.truth[split], time_index=t, station_index=s)


def run(stage):
    OUT.mkdir(parents=True, exist_ok=True); RUNS2.mkdir(parents=True, exist_ok=True)
    grid_file, seed_file = RUNS2/'lgbm_grid.json', RUNS2/'lgbm_seeds.json'
    grid = json.loads(grid_file.read_text()) if grid_file.exists() else []
    seeds = json.loads(seed_file.read_text()) if seed_file.exists() else []
    for h in HORIZONS:
        d = Data(h)
        if stage in ('grid', 'all'):
            for params in GRID:
                if any(r['horizon_hours'] == h and r['objective'] == params['objective'] and r['num_leaves'] == params['num_leaves'] for r in grid):
                    continue
                booster, rec, _ = fit(d, params, 11); grid.append(rec); print(json.dumps(rec), flush=True)
                grid_file.write_text(json.dumps(grid, indent=2) + '\n')
        if stage in ('seeds', 'all'):
            best = min((r for r in grid if r['horizon_hours'] == h), key=lambda r: (r['validation_mae'], r['num_leaves']))
            params = dict(objective=best['objective'], num_leaves=best['num_leaves'])
            for seed in SEEDS:
                model_file = OUT/f'h{h}_seed{seed}.txt'
                if model_file.exists():
                    continue
                booster, rec, pred = fit(d, params, seed)
                booster.save_model(str(model_file), num_iteration=booster.best_iteration)
                imp = dict(zip(d.names, booster.feature_importance('gain').tolist()))
                rec['top_features_gain'] = dict(sorted(imp.items(), key=lambda kv: -kv[1])[:15])
                save_pred('validation', h, seed, pred, d)
                seeds.append(rec); print(json.dumps(rec), flush=True)
                seed_file.write_text(json.dumps(seeds, indent=2) + '\n')


def score_test():
    if not SELECTION2.exists():
        sys.exit('post-test 2024 scoring is locked until results/protocol_v2/VALIDATION_SELECTION.json is committed')
    for h in HORIZONS:
        d = Data(h, splits=('test',)); t, s = d.pairs['test']
        for seed in SEEDS:
            booster = lgb.Booster(model_file=str(OUT/f'h{h}_seed{seed}.txt'))
            pred = to_ug(d.ctx, booster.predict(d.x['test']), t, s)
            save_pred('test', h, seed, pred, d)
            print(json.dumps(dict(h=h, seed=seed, post_test_mae=float(np.abs(pred - d.truth['test']).mean()))), flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', choices=['grid', 'seeds', 'all'], default='all')
    ap.add_argument('--split', choices=['validation', 'test'], default='validation')
    a = ap.parse_args()
    score_test() if a.split == 'test' else run(a.stage)
