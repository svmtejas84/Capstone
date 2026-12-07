#!/usr/bin/env python3
"""LightGBM with terrain-aware upwind features (protocol v3; validation, then post-test 2025).

The v3 LightGBM already sees the station's own lags, the network and its 4 nearest
neighbours, but nothing about which neighbours are *upwind* or what terrain lies
between. For each scored (target hour T, station s) with issue hour c = T - h this
adds, from rows <= c only:

  tscaled            upwind_pm25: PM2.5 at the other stations within 15 km, weighted by
                     how directly their wind blows towards s (cos of the angle, >0 only),
                     wind speed and 1/(1 + d/2 km); upwind_weight: the total weight
  terrain            + ground_z, tpi500, tpi2000 (bare earth, m) of s, and over the same
                     upwind weights: upwind_climb (mean z_s - z_j: positive = the air has to
                     climb to reach s), upwind_barrier (mean ridge height in between, m),
                     upwind_wind_grade (mean wind along x grade)
  terrain_shuffled   the same terrain features with terrain reassigned to the wrong stations

Same per-horizon objective and leaves as the v3 LightGBM (lgbm_grid.json), 5 seeds.
  python london/model/lgbm_terrain.py                  # fit on 2021-23, validate on 2024
  python london/model/lgbm_terrain.py --split test     # post-test 2025 (2025 was already scored once)
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lgbm  # noqa: E402
from context import ARR, HORIZONS, RUNS, SEEDS, tag  # noqa: E402
from terrain_models import load_terrain  # noqa: E402

VARIANTS = ('tscaled', 'terrain', 'terrain_shuffled')
OUT = lgbm.V2/'lgbm_terrain'
PRED = lgbm.V2/'{split}_predictions'/'lgbm_terrain_{variant}'
RADIUS_M, SCALE_M = 15000.0, 2000.0


class Upwind:
    def __init__(self, ctx, variant):
        self.ctx, self.variant = ctx, variant
        z = np.load(ARR); u, v = z['wind_u'], z['wind_v']
        self.speed = np.hypot(u, v); self.towards = np.where(self.speed > 0, np.arctan2(u, v), np.nan)
        xy = ctx.xy; n = ctx.n
        delta = xy[None, :, :] - xy[:, None, :]          # [j, s]: from source j to receiver s
        self.bearing = np.arctan2(delta[..., 0], delta[..., 1])
        self.dist = np.linalg.norm(delta, axis=-1)
        self.near = (self.dist > 0) & (self.dist <= RADIUS_M)
        self.t = load_terrain('london', ctx.station_ids, 'terrain_shuffled' if variant == 'terrain_shuffled' else 'terrain')

    def features(self, c, s):
        F = self.ctx.features
        spd, to = self.speed[c], self.towards[c]          # [B, N] at each source station j
        bearing = self.bearing[:, s].T                    # [B, j]: direction j -> this row's station
        cosang = np.cos(to - bearing)
        w = np.nan_to_num(np.clip(cosang, 0, None)*spd, nan=0.0)*self.near[:, s].T/(1 + self.dist[:, s].T/SCALE_M)
        pm = np.where(F[c, :, 1] > 0, F[c, :, 0], np.nan)  # PM2.5 value_z at the issue hour
        ok = np.isfinite(pm) & (w > 0)
        ww = np.where(ok, w, 0); tot = ww.sum(1)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', RuntimeWarning)
            cols = {'upwind_pm25': np.where(tot > 0, (ww*np.nan_to_num(pm)).sum(1)/tot, np.nan), 'upwind_weight': tot}
            if self.variant != 'tscaled':
                t = self.t; wz = np.where(w > 0, w, 0); wt = wz.sum(1)
                climb = t['z'][s][:, None] - t['z'][None, :]          # z_s - z_j
                barrier = t['barrier'][:, s].T                         # between j and s
                along = np.nan_to_num(spd*cosang, nan=0.0)
                wgrade = along*(t['grade'][:, s].T)
                mean = lambda x: np.where(wt > 0, (wz*x).sum(1)/wt, np.nan)
                cols.update(ground_z=t['z'][s], tpi500=t['tpi500'][s], tpi2000=t['tpi2000'][s],
                            upwind_climb=mean(climb), upwind_barrier=mean(barrier), upwind_wind_grade=mean(wgrade))
        return cols


class Data(lgbm.Data):
    def __init__(self, h, variant, splits=('train', 'validation')):
        super().__init__(h, splits)
        up = Upwind(self.ctx, variant); extra = None
        for k, (t, s) in self.pairs.items():
            parts = []
            for a in range(0, len(t), 200000):
                parts.append(up.features(t[a:a+200000] - h, s[a:a+200000]))
            extra = {n: np.concatenate([p[n] for p in parts]).astype(np.float32) for n in parts[0]}
            self.x[k] = np.column_stack([self.x[k]] + list(extra.values()))
        self.names = self.names + list(extra)


def params_for(h):
    grid = json.loads((RUNS/'lgbm_grid.json').read_text())
    best = min((r for r in grid if r['horizon_hours'] == h), key=lambda r: (r['validation_mae'], r['num_leaves']))
    return dict(objective=best['objective'], num_leaves=best['num_leaves'])


def save(split, variant, h, seed, pred, d):
    out = Path(str(PRED).format(split=tag(split), variant=variant))/f'h{h}_seed{seed}.npz'
    out.parent.mkdir(parents=True, exist_ok=True); t, s = d.pairs[split]
    np.savez_compressed(out, pred=pred, truth=d.truth[split], time_index=t, station_index=s)


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    log = RUNS/'lgbm_terrain_seeds.json'
    rows = json.loads(log.read_text()) if log.exists() else []
    for h in HORIZONS:
        for variant in VARIANTS:
            d = None
            for seed in SEEDS:
                model_file = OUT/f'h{h}_{variant}_seed{seed}.txt'
                if model_file.exists():
                    continue
                d = d or Data(h, variant)
                booster, rec, pred = lgbm.fit(d, params_for(h), seed)
                booster.save_model(str(model_file), num_iteration=booster.best_iteration)
                imp = dict(zip(d.names, booster.feature_importance('gain').tolist()))
                rec.update(variant=variant, top_features_gain=dict(sorted(imp.items(), key=lambda kv: -kv[1])[:15]),
                           terrain_gain_share=sum(v for k, v in imp.items() if k.startswith(('upwind', 'ground_z', 'tpi')))/sum(imp.values()))
                save('validation', variant, h, seed, pred, d)
                rows.append(rec); print(json.dumps(rec), flush=True)
                log.write_text(json.dumps(rows, indent=2) + '\n')


def score_test():
    for h in HORIZONS:
        for variant in VARIANTS:
            d = Data(h, variant, splits=('test',)); t, s = d.pairs['test']
            for seed in SEEDS:
                booster = lgb.Booster(model_file=str(OUT/f'h{h}_{variant}_seed{seed}.txt'))
                pred = lgbm.to_ug(d.ctx, booster.predict(d.x['test']), t, s)
                save('test', variant, h, seed, pred, d)
                print(json.dumps(dict(h=h, variant=variant, seed=seed, post_test_mae=float(np.abs(pred - d.truth['test']).mean()))), flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--split', choices=['validation', 'test'], default='validation')
    score_test() if ap.parse_args().split == 'test' else run()
