#!/usr/bin/env python3
"""Restart-safe protocol-v4 training of ST-PIGNN v2 (train 2021-24, validation 2025 only).

Stages (each skips cells that already have COMPLETE.json):
  grid      seed 11: lookback {24, 48} x LR {3e-4, 1e-3} x penalty lambda {0, 0.1} x 5 horizons (40 fits)
  seeds     the chosen (lookback, LR, lambda) per horizon, seeds 23/37/51/79 (20 fits; seed 11 reused)
  local     control: no all-station attention (local transport graph only), chosen setting, 5 seeds (25 fits)
  all       grid, seeds, local

The fit is train.train_cell (optimiser, epochs, early stopping, clipping, checkpoint rule unchanged).
Usage: LONDON_PROTOCOL=v4 PYTHONPATH=london/.deps:bangalore python london/model/train_v4.py --stage all
"""
from __future__ import annotations

import argparse
import fcntl
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from stpignn_v2 import V2Context  # noqa: E402
from train import atomic_json, train_cell  # noqa: E402

assert PROTOCOL.startswith('v4'), 'ST-PIGNN v2 is defined on protocol v4 (LONDON_PROTOCOL=v4 or v4_blr)'
TRAIN = DATA/'training_v2'
LOOKBACKS, LRS, LAMBDAS = [24, 48], [0.0003, 0.001], [0.0, 0.1]
GRID_FILE = RUNS/'v2_grid_selection.json'


def cell_name(h, lookback, lr, lam, seed, local=False):
    return f"h{h}_L{lookback}_lr{lr:g}_lam{lam:g}_seed{seed}" + ('_local' if local else '')


def fit(ctx, out, lr, lam, seed):
    return train_cell(ctx, out, lr, seed, 'actual_wind' if lam else None, lam)


def stage_grid():
    rows = []
    for h in HORIZONS:
        for lb in LOOKBACKS:
            ctx = V2Context(h, lb)
            for lr in LRS:
                for lam in LAMBDAS:
                    rows.append(fit(ctx, TRAIN/'grid'/cell_name(h, lb, lr, lam, 11), lr, lam, 11) | dict(lookback=lb))
                    print(json.dumps(rows[-1]), flush=True)
    chosen = {}
    for h in HORIZONS:
        best = min((r for r in rows if r['horizon_hours'] == h),
                   key=lambda r: (round(r['validation_mae'], 4), r['lambda_max'] == 0, r['lookback'], r['learning_rate']))
        chosen[str(h)] = dict(lookback=best['lookback'], learning_rate=best['learning_rate'], lam=best['lambda_max'],
                              validation_mae=best['validation_mae'])
    atomic_json(GRID_FILE, dict(rule='seed 11; lowest validation MAE (4 dp); ties prefer the physics penalty, then shorter '
                                     'lookback, then lower LR', selected=chosen, cells=rows))


def chosen():
    if not GRID_FILE.exists():
        raise FileNotFoundError('run --stage grid first')
    return {int(k): v for k, v in json.loads(GRID_FILE.read_text())['selected'].items()}


def stage_seeds(local):
    sel = chosen(); rows = []
    for h in HORIZONS:
        lb, lr, lam = sel[h]['lookback'], sel[h]['learning_rate'], sel[h]['lam']
        ctx = V2Context(h, lb, use_attention=not local)
        for seed in SEEDS:
            if seed == 11 and not local:
                out = TRAIN/'grid'/cell_name(h, lb, lr, lam, 11)
            else:
                out = TRAIN/('local' if local else 'seeds')/cell_name(h, lb, lr, lam, seed, local)
            rows.append(fit(ctx, out, lr, lam, seed) | dict(lookback=lb, cell=str(out.relative_to(TRAIN))))
            print(json.dumps(rows[-1]), flush=True)
    atomic_json(RUNS/f"training_v2_{'local' if local else 'seeds'}_summary.json", rows)


def main():
    p = argparse.ArgumentParser(); p.add_argument('--stage', required=True, choices=['grid', 'seeds', 'local', 'all'])
    a = p.parse_args(); RUNS.mkdir(parents=True, exist_ok=True); TRAIN.mkdir(parents=True, exist_ok=True)
    lock = (TRAIN/'campaign.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('another ST-PIGNN v2 campaign is already running')
    for stage in (['grid', 'seeds', 'local'] if a.stage == 'all' else [a.stage]):
        {'grid': stage_grid, 'seeds': lambda: stage_seeds(False), 'local': lambda: stage_seeds(True)}[stage]()
        (TRAIN/f'{stage}_COMPLETE').write_text('COMPLETE\n')


if __name__ == '__main__':
    main()
