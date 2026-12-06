#!/usr/bin/env python3
"""Score every committed test cell on 2024 once and save per-pair predictions.

Needs results/protocol_v1/VALIDATION_SELECTION.json (the test lock). Each cell's
best.pt is checked against its COMPLETE.json hash before use. Output:
data/processed/model/protocol_v1/test_predictions/<stage>/<cell>.npz
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import SELECTION, LondonContext  # noqa: E402
from train import TRAIN  # noqa: E402

OUT = TRAIN.parent/'test_predictions'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if not SELECTION.exists():
        sys.exit('test is locked until results/protocol_v1/VALIDATION_SELECTION.json is committed')
    sel = json.loads(SELECTION.read_text()); contexts = {}
    recs = {n: json.loads((TRAIN/n/'COMPLETE.json').read_text()) for n in sel['test_cells']}
    for name in sorted(recs, key=lambda n: (recs[n]['horizon_hours'], recs[n]['variant'], n)):
        out = OUT/f'{name}.npz'
        if out.exists():
            continue
        cell = TRAIN/name; rec = recs[name]
        assert sha(cell/'best.pt') == rec['checkpoint_sha256'] and rec['array_sha256'] == sel['array_sha256'], name
        key = (rec['horizon_hours'], rec['variant'])
        if key not in contexts:
            contexts = {key: LondonContext(*key)}  # one context at a time keeps memory low
        ctx = contexts[key]
        model = ctx.make(); model.load_state_dict(torch.load(cell/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
        r = ctx.evaluate(model, 'test', collect=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(out, pred=r['pred'], truth=r['truth'], time_index=r['time_index'], station_index=r['station_index'])
        print(json.dumps(dict(cell=name, n=r['n'], test_mae=r['mae'])), flush=True)


if __name__ == '__main__':
    main()
