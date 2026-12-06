#!/usr/bin/env python3
"""Restart-safe protocol-v2 training of the attention candidate (train/validation only).

Stages (each skips cells that already have COMPLETE.json):
  smoke      one batch per configuration: shapes, finite loss and gradients, parameter count
  grid       seed 11, lookback {24, 48} x LR {3e-4, 1e-3, 3e-3} x 5 horizons (30 fits)
  seeds      the chosen (lookback, LR) per horizon, seeds 23/37/51/79 (20 fits; seed 11 reused)
  self       control: attention restricted to self, chosen setting, 5 seeds (25 fits)
  all        grid, seeds, self

The fit itself is v1's train.train_cell (same optimiser, epochs, early stopping,
gradient clipping and checkpoint rule), so any difference comes from the model.
Usage: python london/model/train_v2.py --stage all
"""
from __future__ import annotations

import argparse
import fcntl
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from attention import RUNS2, V2, AttentionContext  # noqa: E402
from context import HORIZONS, SEEDS  # noqa: E402
from train import atomic_json, seed_all, train_cell  # noqa: E402

TRAIN2 = V2/'training'
LOOKBACKS = [24, 48]
LRS = [0.0003, 0.001, 0.003]
GRID_FILE = RUNS2/'attn_grid_selection.json'
EXPECTED = {'grid': 30, 'seeds': 20, 'self': 25}


def cell_name(h, lookback, lr, seed, self_only=False):
    return f"h{h}_L{lookback}_lr{lr:g}_seed{seed}" + ('_self' if self_only else '')


def stage_smoke():
    for h, lookback, self_only in [(6, 24, False), (6, 48, False), (6, 24, True)]:
        ctx = AttentionContext(h, lookback, self_only); seed_all(11)
        index, x, y, valid, anchor, _ = next(ctx.batches('train'))
        model = ctx.make(); z = ctx.forward(model, x, anchor)
        target = (torch.log1p(y.clamp_min(0)) - ctx.mu)/ctx.sd
        loss = ((z - target).square()*valid).sum()/valid.sum(); loss.backward()
        assert bool(torch.isfinite(loss)) and all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in model.parameters())
        # zero-initialised head: an untrained model predicts exactly the anchor (persistence)
        assert torch.allclose(z, (torch.log1p(anchor.clamp_min(0)) - ctx.mu)/ctx.sd)
        print(json.dumps(dict(variant=ctx.variant, batch=list(x.shape), params=sum(p.numel() for p in model.parameters()),
                              loss=float(loss), hours={k: len(v) for k, v in ctx.hours.items()}, device=str(ctx.device))), flush=True)


def stage_grid():
    rows = []
    for h in HORIZONS:
        for lookback in LOOKBACKS:
            ctx = AttentionContext(h, lookback)
            for lr in LRS:
                rows.append(train_cell(ctx, TRAIN2/'grid'/cell_name(h, lookback, lr, 11), lr, 11) | dict(lookback=lookback))
                print(json.dumps(rows[-1]), flush=True)
    chosen = {}
    for h in HORIZONS:
        best = min((r for r in rows if r['horizon_hours'] == h), key=lambda r: (r['validation_mae'], r['lookback'], r['learning_rate']))
        chosen[str(h)] = dict(lookback=best['lookback'], learning_rate=best['learning_rate'], validation_mae=best['validation_mae'])
    atomic_json(GRID_FILE, dict(rule='seed 11; lowest validation MAE; ties to shorter lookback, then lower LR', selected=chosen, cells=rows))


def chosen():
    if not GRID_FILE.exists():
        raise FileNotFoundError('run --stage grid first')
    return {int(k): v for k, v in json.loads(GRID_FILE.read_text())['selected'].items()}


def stage_seeds(self_only):
    sel = chosen(); rows = []
    for h in HORIZONS:
        lb, lr = sel[h]['lookback'], sel[h]['learning_rate']
        ctx = AttentionContext(h, lb, self_only)
        for seed in SEEDS:
            if seed == 11 and not self_only:
                out = TRAIN2/'grid'/cell_name(h, lb, lr, 11)  # already fitted in the grid
            else:
                out = TRAIN2/('self' if self_only else 'seeds')/cell_name(h, lb, lr, seed, self_only)
            rows.append(train_cell(ctx, out, lr, seed) | dict(lookback=lb, cell=str(out.relative_to(TRAIN2))))
            print(json.dumps(rows[-1]), flush=True)
    atomic_json(RUNS2/f"training_attn_{'self' if self_only else 'seeds'}_summary.json", rows)


def main():
    p = argparse.ArgumentParser(); p.add_argument('--stage', required=True, choices=['smoke', 'grid', 'seeds', 'self', 'all'])
    a = p.parse_args(); RUNS2.mkdir(parents=True, exist_ok=True)
    if a.stage == 'smoke':
        return stage_smoke()
    TRAIN2.mkdir(parents=True, exist_ok=True)
    lock = (TRAIN2/'campaign.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('another protocol-v2 attention campaign is already running')
    for stage in (['grid', 'seeds', 'self'] if a.stage == 'all' else [a.stage]):
        {'grid': stage_grid, 'seeds': lambda: stage_seeds(False), 'self': lambda: stage_seeds(True)}[stage]()
        (TRAIN2/f'{stage}_COMPLETE').write_text('COMPLETE\n')


if __name__ == '__main__':
    main()
