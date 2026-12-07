#!/usr/bin/env python3
"""Score every committed test cell once (v1: 2024, v3: 2025) and save per-pair predictions.

Needs results/protocol_<v>/VALIDATION_SELECTION.json (the test lock). Each cell's
best.pt is checked against its COMPLETE.json hash before use. Output:
data/processed/model/protocol_<v>/test_predictions/<stage>/<cell>.npz.
`--split validation` writes validation predictions of the graph/lag/cross cells
(no lock), which the analysis and the v3 blend need.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import SELECTION, LondonContext, tag  # noqa: E402
from train import TRAIN  # noqa: E402

OUT = TRAIN.parent/'test_predictions'  # --split validation writes validation_predictions


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--split', choices=['test', 'validation'], default='test'); a = ap.parse_args()
    out_dir = TRAIN.parent/f'{tag(a.split)}_predictions'; contexts = {}
    if a.split == 'test':
        if not SELECTION.exists():
            sys.exit(f'test is locked until {SELECTION} is committed')
        sel = json.loads(SELECTION.read_text()); names = sel['test_cells']; array_sha = sel['array_sha256']
    else:  # validation predictions of the RQ1/RQ2 cells, for analysis and blending before the test unlock
        names = sorted(f'{p.parent.parent.name}/{p.parent.name}' for st in ('graph', 'lag', 'cross')
                       for p in TRAIN.glob(f'{st}/*/COMPLETE.json'))
        array_sha = None
    recs = {n: json.loads((TRAIN/n/'COMPLETE.json').read_text()) for n in names}
    for name in sorted(recs, key=lambda n: (recs[n]['horizon_hours'], recs[n]['variant'], n)):
        out = out_dir/f'{name}.npz'
        if out.exists():
            continue
        cell = TRAIN/name; rec = recs[name]
        assert sha(cell/'best.pt') == rec['checkpoint_sha256'] and rec['array_sha256'] == (array_sha or rec['array_sha256']), name
        key = (rec['horizon_hours'], rec['variant'])
        if key not in contexts:
            contexts = {key: LondonContext(*key)}  # one context at a time keeps memory low
        ctx = contexts[key]
        model = ctx.make(); model.load_state_dict(torch.load(cell/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
        r = ctx.evaluate(model, a.split, collect=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(out, pred=r['pred'], truth=r['truth'], time_index=r['time_index'], station_index=r['station_index'])
        print(json.dumps(dict(cell=name, split=a.split, n=r['n'], mae=r['mae'])), flush=True)


if __name__ == '__main__':
    main()
