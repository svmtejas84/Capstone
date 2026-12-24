#!/usr/bin/env python3
"""Hybrid ST-PIGNN v2 on LightGBM (protocol v4, amendment 2).

Forecast z = z_LightGBM + g(x): a neural correction on top of LightGBM's forecast (standardised log PM2.5). The
correction's head starts at zero, so the untrained hybrid is exactly LightGBM.
  * training years: z_LightGBM from out-of-fold LightGBM (lgbm_oof.py), so the correction learns LightGBM's
    real errors on hours it never saw;
  * validation and test: the frozen 5-seed LightGBM baseline ensemble.

Arms (all on the same inputs: v2's features plus two longer-range ones):
  hv2        ST-PIGNN v2 (local transport graph + transport-biased all-station attention)   <- candidate
  hv2_local  v2 with the local graph only                                                    control
  hattn      the attention model (no transport graph or bias)                                control

Regularised: dropout 0.2, weight decay 0.05, no wind penalty, best validation epoch from epoch 1.
Grid on hv2 at seed 11, lookback 24: LR {1e-4, 3e-4} x hidden {32, 64} per horizon; then 5 seeds of every arm.

  python london/model/hybrid.py --stage grid|seeds|all
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from attention import STAttention  # noqa: E402
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from stpignn_v2 import STPIGNN2, V2Context  # noqa: E402
from train import atomic_json, train_cell  # noqa: E402

assert PROTOCOL.startswith('v4')
TRAIN = DATA/'training_hybrid'
LOOKBACK = 24
LRS, DIMS = [0.0001, 0.0003], [32, 64]
ARMS = ['hv2', 'hv2_local', 'hattn']
GRID_FILE = RUNS/'hybrid_grid_selection.json'
DROPOUT, WEIGHT_DECAY = 0.2, 0.05


def lgbm_forecast(ctx):
    """Dense [T, N] LightGBM forecast in µg/m³ (NaN where LightGBM has none) for ctx's horizon."""
    h = ctx.horizon; out = np.full((len(ctx.times), ctx.n), np.nan)
    z = np.load(DATA/'lgbm_oof'/f'h{h}.npz')
    assert str(z['array_sha256']) == ctx.array_sha256
    out[z['time_index'], z['station_index']] = z['pred']
    for split in ('validation', 'test'):
        files = [DATA/f'{split}_predictions'/'lgbm'/f'h{h}_seed{s}.npz' for s in SEEDS]
        if not all(f.exists() for f in files):
            continue
        zs = [np.load(f) for f in files]
        for q in zs[1:]:
            assert np.array_equal(q['time_index'], zs[0]['time_index']) and np.array_equal(q['station_index'], zs[0]['station_index'])
        out[zs[0]['time_index'], zs[0]['station_index']] = np.mean([q['pred'] for q in zs], 0)
    return out


class HybridContext(V2Context):
    def __init__(self, horizon, arm, dim, device=None):
        assert arm in ARMS
        super().__init__(horizon, LOOKBACK, use_attention=(arm == 'hv2'), device=device)
        self.arm, self.dim = arm, dim
        self.variant = f'{arm}_L{LOOKBACK}_d{dim}'
        self.cfg = dict(self.cfg, neural_hidden_dim=dim, neural_weight_decay=WEIGHT_DECAY)
        self.select_from = 1
        lg = lgbm_forecast(self)
        self.lg_z = ((np.log1p(np.clip(lg, 0, None)) - self.mu)/self.sd).astype(np.float32)

    def _extra(self):
        """v2's causal summaries plus PM2.5 at the target hour one week earlier (and its flag) and the 72 h mean."""
        base = super()._extra()
        F = self.features; T = len(F); t = np.arange(T)
        val = np.where(F[..., 1] > 0, F[..., 0], 0.0).astype(np.float64); ok = (F[..., 1] > 0).astype(np.float64)
        # hour (t + h) - 168 is held in row t + h - 167, which is <= t for every horizon <= 167
        assert self.horizon <= 167
        r = t + self.horizon - 167; good = r >= 0; rr = np.clip(r, 0, T - 1)
        week = np.where(good[:, None], val[rr], 0.0); week_ok = np.where(good[:, None], ok[rr], 0.0)
        cv = np.concatenate((np.zeros((1, self.n)), np.cumsum(val, 0))); co = np.concatenate((np.zeros((1, self.n)), np.cumsum(ok, 0)))
        lo = np.maximum(t + 1 - 72, 0); s = cv[t + 1] - cv[lo]; c = co[t + 1] - co[lo]
        m72 = np.where(c > 0, s/np.maximum(c, 1), 0.0)
        return np.concatenate((base, np.stack((week, week_ok, m72), -1).astype(np.float32)), -1)

    def make(self):
        cin = self.features.shape[-1]
        if self.arm == 'hattn':
            return STAttention(cin, self.n, self.dim, dropout=DROPOUT).to(self.device)
        return STPIGNN2(cin, self.n, self.edge_np[0], self.edge_np[1], self.dim, dropout=DROPOUT,
                        use_attention=self.use_attention).to(self.device)

    def batches(self, name, shuffle_seed=None):
        for b in super().batches(name, shuffle_seed):
            index, valid = b[0], b[3]
            lz = self.lg_z[index]; has = np.isfinite(lz)
            missing = valid.cpu().numpy() & ~has
            if name != 'train':
                assert not missing.any(), f'LightGBM has no {name} forecast for {int(missing.sum())} scored pairs'
            self._lgz = torch.as_tensor(np.nan_to_num(lz), device=self.device)
            self._has = torch.as_tensor(has, device=self.device)
            yield (index, b[1], b[2], valid & self._has, b[4], b[5])

    def forward(self, model, x, anchor):
        anchor_z = (torch.log1p(anchor.clamp_min(0)) - self.mu)/self.sd
        return model(x, self._edge, self._pair) + torch.where(self._has, self._lgz, anchor_z)


def cell_name(arm, h, lr, dim, seed):
    return f'{arm}_h{h}_lr{lr:g}_d{dim}_seed{seed}'


def cell_dir(arm, h, lr, dim, seed):
    return TRAIN/('grid' if arm == 'hv2' and seed == 11 else 'seeds')/cell_name(arm, h, lr, dim, seed)


def stage_grid():
    rows = []
    for h in HORIZONS:
        for dim in DIMS:
            ctx = HybridContext(h, 'hv2', dim)
            for lr in LRS:
                rows.append(train_cell(ctx, cell_dir('hv2', h, lr, dim, 11), lr, 11) | dict(dim=dim))
                print(json.dumps(rows[-1]), flush=True)
            del ctx; torch.cuda.empty_cache()
    sel = {}
    for h in HORIZONS:
        best = min((r for r in rows if r['horizon_hours'] == h), key=lambda r: (round(r['validation_mae'], 4), r['dim'], r['learning_rate']))
        sel[str(h)] = dict(learning_rate=best['learning_rate'], dim=best['dim'], validation_mae=best['validation_mae'])
    atomic_json(GRID_FILE, dict(rule='hv2, seed 11; lowest validation MAE (4 dp); ties to the smaller model, then lower LR',
                                selected=sel, cells=rows))


def chosen():
    return {int(k): v for k, v in json.loads(GRID_FILE.read_text())['selected'].items()}


def stage_seeds(arms):
    sel = chosen(); rows = []
    for arm in arms:
        for h in HORIZONS:
            lr, dim = sel[h]['learning_rate'], sel[h]['dim']
            ctx = HybridContext(h, arm, dim)
            for seed in SEEDS:
                out = cell_dir(arm, h, lr, dim, seed)
                rows.append(train_cell(ctx, out, lr, seed) | dict(arm=arm, dim=dim, cell=str(out.relative_to(TRAIN))))
                print(json.dumps(rows[-1]), flush=True)
            del ctx; torch.cuda.empty_cache()
    atomic_json(RUNS/f"training_hybrid_seeds_{'_'.join(arms)}.json", rows)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--stage', choices=['grid', 'seeds', 'all'], default='all')
    ap.add_argument('--arms', default=','.join(ARMS))
    a = ap.parse_args()
    if a.stage in ('grid', 'all'):
        stage_grid()
    if a.stage in ('seeds', 'all'):
        stage_seeds(a.arms.split(','))
