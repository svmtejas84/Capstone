#!/usr/bin/env python3
"""Build results/protocol_v1/VALIDATION_SELECTION.json from validation results only.

Records every choice made before the 2024 test year is read:
  * learning rate per horizon (lr stage)
  * best simple baseline per horizon (verdict comparator)
  * best lambda per penalty family (RQ3), ties to the smaller lambda
  * the exact list of cells that will be scored on test

Without --write it only prints the selection. Writing the file unlocks the test
year in context.py and baselines.py, so commit and push it straight after.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import HORIZONS, PROTOCOL, RUNS, SEEDS, SELECTION  # noqa: E402

STATEMENT = {'v1': 'All choices below use 2021-22 training and 2023 validation only. No 2024 value was read before this file.',
             'v3': 'All choices below use 2021-23 training and 2024 validation only. No 2025 value was read before this file.'}[PROTOCOL]
import monitor  # noqa: E402

EXPECTED = monitor.STAGES


def build():
    done = monitor.completed()
    counts = done.groupby('stage').size().to_dict()
    missing = {s: (n, counts.get(s, 0)) for s, n in EXPECTED.items() if counts.get(s, 0) != n}
    if missing:
        sys.exit(f'campaign incomplete (expected, found): {missing}')
    lr = json.loads((RUNS/'lr_selection.json').read_text())['selected']
    base = pd.DataFrame(json.loads((RUNS/'baselines_validation.json').read_text()))
    best_base = {str(h): dict(method=g.loc[g.mae.idxmin(), 'method'], validation_mae=float(g.mae.min()))
                 for h, g in base.groupby('horizon_hours')}
    fair = done[done.stage == 'fairness'].groupby(['family', 'lambda_max']).validation_mae.mean().reset_index()
    lam = {}
    for fam, g in fair.groupby('family'):
        g = g.sort_values(['validation_mae', 'lambda_max'])
        lam[fam] = dict(lambda_max=float(g.iloc[0].lambda_max), validation_mae_seed_mean=float(g.iloc[0].validation_mae))
    cells = []
    for r in done.itertuples():
        if r.stage == 'lr':
            continue
        if r.stage == 'fairness' and r.lambda_max != lam[r.family]['lambda_max']:
            continue
        cells.append(f'{r.stage}/{r.cell}')
    return dict(
        protocol='docs/LONDON_PROTOCOL_V1.md',
        written_utc=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        statement=STATEMENT,
        array_sha256=done.array_sha256.iloc[0],
        seeds=SEEDS, horizons=HORIZONS,
        learning_rate=lr,
        verdict=dict(model='graph/original, 5-seed ensemble mean', comparator_best_baseline=best_base,
                     rule='CI of paired MAE difference (model - baseline) entirely below 0, Holm-adjusted across 5 horizons, and 5/5 seeds better'),
        rq1_graph=dict(variants=['original', 'self_loops', 'rewired'], horizons=HORIZONS),
        rq2_lag=dict(variants=['original', 'lag24'], horizons=HORIZONS, cross_6h=['lag24', 'lag24_self_loops', 'lag24_rewired']),
        rq3_penalty=dict(horizon=6, zero_penalty='graph/original at 6 h', selected_lambda=lam),
        extra_candidates=[],
        test_cells=sorted(cells), n_test_cells=len(cells),
    )


def main():
    p = argparse.ArgumentParser(); p.add_argument('--write', action='store_true'); a = p.parse_args()
    sel = build()
    text = json.dumps(sel, indent=2) + '\n'
    if not a.write:
        print(text[:4000]); print('(dry run; nothing written)'); return
    if SELECTION.exists():
        sys.exit(f'{SELECTION} already exists; selection is written once')
    SELECTION.write_text(text); print('wrote', SELECTION)


if __name__ == '__main__':
    main()
