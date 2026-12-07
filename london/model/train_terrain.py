#!/usr/bin/env python3
"""Restart-safe training of the terrain variants (protocol v3, train/validation only).

Stages (each skips cells that already have COMPLETE.json):
  smoke   one batch per variant: shapes, finite loss and gradients; zero terrain bias = base attention
  gnn     ST-PIGNN: tscaled / terrain / terrain_shuffled x 5 horizons x 5 seeds (75 fits), the
          protocol-v3 learning rate per horizon (results/protocol_v3/lr_selection.json)
  attn    attention: terrain / terrain_shuffled x 5 horizons x 5 seeds (50 fits), the chosen
          lookback and learning rate per horizon (attn_grid_selection.json)
  all     gnn, then attn

The fit is train.train_cell (same optimiser, epochs, early stopping, clipping and checkpoint
rule as every other v3 model), so the only difference is the terrain input.
Usage: LONDON_PROTOCOL=v3 PYTHONPATH=london/.deps:bangalore python london/model/train_terrain.py --stage all
"""
from __future__ import annotations

import argparse
import fcntl
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from terrain_models import TERRAIN_VARIANTS, AttentionTerrainContext, LondonTerrainContext  # noqa: E402
from train import atomic_json, seed_all, selected_lr, train_cell  # noqa: E402
from train_v2 import chosen  # noqa: E402

assert PROTOCOL == 'v3', 'terrain variants are defined on protocol v3'
TRAIN_T = DATA/'training_terrain'
ATTN_VARIANTS = ('terrain', 'terrain_shuffled')


def cell(kind, h, variant, seed):
    return TRAIN_T/kind/f'h{h}_{variant}_seed{seed}'


def stage_smoke():
    for ctx in [LondonTerrainContext(6, v) for v in TERRAIN_VARIANTS] + [AttentionTerrainContext(6, 24, 'terrain')]:
        seed_all(11)
        index, x, y, valid, anchor, _ = next(ctx.batches('train'))
        model = ctx.make(); z = ctx.forward(model, x, anchor)
        target = (torch.log1p(y.clamp_min(0)) - ctx.mu)/ctx.sd
        loss = ((z - target).square()*valid).sum()/valid.sum(); loss.backward()
        assert bool(torch.isfinite(loss)) and all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in model.parameters())
        if isinstance(ctx, AttentionTerrainContext):  # zero bias and zero head: untrained = persistence
            assert torch.allclose(z, (torch.log1p(anchor.clamp_min(0)) - ctx.mu)/ctx.sd)
        print(json.dumps(dict(variant=ctx.variant, batch=list(x.shape), params=sum(p.numel() for p in model.parameters()),
                              loss=float(loss), device=str(ctx.device))), flush=True)


def stage_gnn():
    lrs = selected_lr(); rows = []
    for h in HORIZONS:
        for v in TERRAIN_VARIANTS:
            ctx = LondonTerrainContext(h, v)
            for seed in SEEDS:
                rows.append(train_cell(ctx, cell('gnn', h, v, seed), lrs[h], seed)); print(json.dumps(rows[-1]), flush=True)
    atomic_json(RUNS/'training_terrain_gnn_summary.json', rows)


def stage_attn():
    sel = chosen(); rows = []
    for h in HORIZONS:
        lb, lr = sel[h]['lookback'], sel[h]['learning_rate']
        for v in ATTN_VARIANTS:
            ctx = AttentionTerrainContext(h, lb, v)
            for seed in SEEDS:
                rows.append(train_cell(ctx, cell('attn', h, v, seed), lr, seed) | dict(lookback=lb))
                print(json.dumps(rows[-1]), flush=True)
    atomic_json(RUNS/'training_terrain_attn_summary.json', rows)


def main():
    p = argparse.ArgumentParser(); p.add_argument('--stage', required=True, choices=['smoke', 'gnn', 'attn', 'all'])
    a = p.parse_args()
    if a.stage == 'smoke':
        return stage_smoke()
    TRAIN_T.mkdir(parents=True, exist_ok=True)
    lock = (TRAIN_T/'campaign.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('another terrain campaign is already running')
    for stage in (['gnn', 'attn'] if a.stage == 'all' else [a.stage]):
        {'gnn': stage_gnn, 'attn': stage_attn}[stage]()
        (TRAIN_T/f'{stage}_COMPLETE').write_text('COMPLETE\n')


if __name__ == '__main__':
    main()
