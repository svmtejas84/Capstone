#!/usr/bin/env python3
"""Post-hoc (after the single 2026 scoring): a regularised ST-PIGNN v2 for Bengaluru.

Why. In protocol v4, v2 alone overfit Bengaluru's 15 stations: its validation error is lowest after epoch 1, and the
inherited epoch-10 selection rule kept overfit checkpoints. This fixes the training, not the test:
  * smaller model (hidden 16 or 32), dropout {0.2, 0.4}, weight decay 0.05, LR {1e-4, 3e-4};
  * best validation epoch from epoch 1; no wind penalty;
  * Gaussian input noise (sd 0.1 on the standardised inputs) during training only;
  * round 2 (V2REG_NOEMB=1, the fix): no learned station embedding. A validation ablation at seed 11 showed the
    embedding memorises each station's level, which shifts between the training and validation periods (1 h:
    8.65 with it, 7.85 without; 3 h: 11.20 and 9.74). Grid: hidden {32, 64} x LR {3e-4, 1e-3}, dropout 0.2.
Every choice uses 2025-07 .. 2026-03 validation only. The 2026 test has already been scored once with the frozen v4
models, so the 2026 numbers of this model are post-hoc and are reported as such (docs/PROTOCOL_V4_RESULTS.md).

  LONDON_PROTOCOL=v4_blr python london/model/blr_regularised.py --stage grid|seeds|all
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from stpignn_v2 import STPIGNN2, V2Context  # noqa: E402
from train import atomic_json, train_cell  # noqa: E402

assert PROTOCOL == 'v4_blr'
import os
NOEMB = os.environ.get('V2REG_NOEMB') == '1'
TRAIN = DATA/('training_v2reg_noemb' if NOEMB else 'training_v2reg')
LOOKBACK, WEIGHT_DECAY, NOISE = 24, 0.05, 0.1
GRID = [dict(dim=d, dropout=p, lr=lr) for d in (16, 32) for p in (0.2, 0.4) for lr in (0.0001, 0.0003)]
if NOEMB:
    GRID = [dict(dim=d, dropout=0.2, lr=lr) for d in (32, 64) for lr in (0.0003, 0.001)]
GRID_FILE = RUNS/('v2reg_noemb_grid_selection.json' if NOEMB else 'v2reg_grid_selection.json')


class RegV2Context(V2Context):
    def __init__(self, horizon, dim, dropout, device=None):
        super().__init__(horizon, LOOKBACK, use_attention=True, device=device)
        self.dim, self.dropout = dim, dropout
        self.variant = f'v2reg_d{dim}_p{dropout:g}' + ('_noemb' if NOEMB else '')
        self.cfg = dict(self.cfg, neural_hidden_dim=dim, neural_weight_decay=WEIGHT_DECAY)
        self.select_from = 1

    def make(self):
        m = STPIGNN2(self.features.shape[-1], self.n, self.edge_np[0], self.edge_np[1], self.dim, dropout=self.dropout,
                     use_attention=True).to(self.device)
        if NOEMB:
            m.station.weight.data.zero_(); m.station.weight.requires_grad_(False)
        return m

    def forward(self, model, x, anchor):
        if model.training:
            x = x + NOISE*torch.randn_like(x)
        return super().forward(model, x, anchor)


def cell_name(h, c, seed):
    return f"h{h}_d{c['dim']}_p{c['dropout']:g}_lr{c['lr']:g}_seed{seed}"


def cell_dir(h, c, seed):
    return TRAIN/('grid' if seed == 11 else 'seeds')/cell_name(h, c, seed)


def stage_grid():
    rows = []
    for h in HORIZONS:
        for c in GRID:
            ctx = RegV2Context(h, c['dim'], c['dropout'])
            rows.append(train_cell(ctx, cell_dir(h, c, 11), c['lr'], 11) | c)
            print(json.dumps(rows[-1]), flush=True)
    sel = {}
    for h in HORIZONS:
        b = min((r for r in rows if r['horizon_hours'] == h), key=lambda r: (round(r['validation_mae'], 4), r['dim'], -r['dropout'], r['lr']))
        sel[str(h)] = dict(dim=b['dim'], dropout=b['dropout'], lr=b['lr'], validation_mae=b['validation_mae'])
    atomic_json(GRID_FILE, dict(rule='seed 11; lowest validation MAE (4 dp); ties to smaller model, more dropout, lower LR',
                                selected=sel, cells=rows))


def chosen():
    return {int(k): v for k, v in json.loads(GRID_FILE.read_text())['selected'].items()}


def stage_seeds():
    rows = []
    for h, c in chosen().items():
        ctx = RegV2Context(h, c['dim'], c['dropout'])
        for seed in SEEDS:
            rows.append(train_cell(ctx, cell_dir(h, c, seed), c['lr'], seed)); print(json.dumps(rows[-1]), flush=True)
    atomic_json(RUNS/('training_v2reg_noemb_seeds.json' if NOEMB else 'training_v2reg_seeds.json'), rows)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--stage', choices=['grid', 'seeds', 'all'], default='all')
    a = ap.parse_args()
    if a.stage in ('grid', 'all'):
        stage_grid()
    if a.stage in ('seeds', 'all'):
        stage_seeds()
