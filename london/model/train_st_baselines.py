#!/usr/bin/env python3
"""Restart-safe protocol-v4 training of the published baselines DCRNN and Graph WaveNet (validation 2025 only).

  grid   seed 11, LR {3e-4, 1e-3} x 5 horizons, per architecture (20 fits)
  seeds  chosen LR per horizon, seeds 23/37/51/79 (40 fits; seed 11 reused)
Usage: LONDON_PROTOCOL=v4 PYTHONPATH=london/.deps:bangalore python london/model/train_st_baselines.py --stage all
"""
from __future__ import annotations

import argparse
import fcntl
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from st_baselines import STBaselineContext  # noqa: E402
from train import atomic_json, train_cell  # noqa: E402

assert PROTOCOL.startswith('v4')
TRAIN = DATA/'training_st'
ARCHS, LRS = ['gwnet', 'dcrnn'], [0.0003, 0.001]
GRID_FILE = RUNS/'st_baselines_grid_selection.json'


def stage_grid():
    rows = []
    for arch in ARCHS:
        for h in HORIZONS:
            ctx = STBaselineContext(h, arch)
            for lr in LRS:
                rows.append(train_cell(ctx, TRAIN/'grid'/f'{arch}_h{h}_lr{lr:g}_seed11', lr, 11) | dict(arch=arch))
                print(json.dumps(rows[-1]), flush=True)
    sel = {a: {str(h): min((r for r in rows if r['arch'] == a and r['horizon_hours'] == h),
                           key=lambda r: (round(r['validation_mae'], 4), r['learning_rate']))['learning_rate']
               for h in HORIZONS} for a in ARCHS}
    atomic_json(GRID_FILE, dict(rule='seed 11; lowest validation MAE (4 dp); ties to lower LR', selected=sel, cells=rows))


def stage_seeds():
    sel = json.loads(GRID_FILE.read_text())['selected']; rows = []
    for arch in ARCHS:
        for h in HORIZONS:
            lr = sel[arch][str(h)]; ctx = STBaselineContext(h, arch)
            for seed in SEEDS:
                out = TRAIN/('grid' if seed == 11 else 'seeds')/f'{arch}_h{h}_lr{lr:g}_seed{seed}'
                rows.append(train_cell(ctx, out, lr, seed) | dict(arch=arch, cell=str(out.relative_to(TRAIN))))
                print(json.dumps(rows[-1]), flush=True)
    atomic_json(RUNS/'training_st_seeds_summary.json', rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--stage', required=True, choices=['grid', 'seeds', 'all']); a = p.parse_args()
    TRAIN.mkdir(parents=True, exist_ok=True); RUNS.mkdir(parents=True, exist_ok=True)
    lock = (TRAIN/'campaign.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('another baseline campaign is already running')
    for stage in (['grid', 'seeds'] if a.stage == 'all' else [a.stage]):
        {'grid': stage_grid, 'seeds': stage_seeds}[stage]()
        (TRAIN/f'{stage}_COMPLETE').write_text('COMPLETE\n')
