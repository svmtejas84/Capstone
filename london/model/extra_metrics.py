#!/usr/bin/env python3
"""RMSE, R^2 and MAE of the five-seed ensembles on the scored test pairs, for every model with saved test predictions.
  LONDON_PROTOCOL=v4|v4_blr|v4_blr_bc python london/model/extra_metrics.py  -> results/protocol_<p>/extra_metrics.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, HORIZONS, RUNS  # noqa: E402

out = {}
for d in sorted((DATA/'test_predictions').iterdir()):
    for h in HORIZONS:
        files = sorted(d.glob(f'h{h}_seed*.npz'))
        if not files:
            continue
        z = [np.load(f) for f in files]; y = z[0]['truth']; p = np.mean([e['pred'] for e in z], 0)
        key = (z[0]['time_index'].astype(np.int64)*1000 + z[0]['station_index']).tobytes()
        out.setdefault(d.name, {})[h] = dict(n=int(len(y)), seeds=len(z), mae=float(np.abs(p - y).mean()), rmse=float(np.sqrt(((p - y)**2).mean())),
                                              r2=float(1 - ((p - y)**2).sum()/((y - y.mean())**2).sum()), bias=float((p - y).mean()),
                                              pairs_hash=hash(key))
for h in HORIZONS:  # all models must be scored on the same pairs
    hs = {m: v[h]['pairs_hash'] for m, v in out.items() if h in v}
    print(h, 'identical pairs' if len(set(hs.values())) == 1 else f'DIFFERENT PAIRS {hs}')
for v in out.values():
    for r in v.values():
        r.pop('pairs_hash')
(RUNS/'extra_metrics.json').write_text(json.dumps(out, indent=1) + '\n')
for m, v in out.items():
    print(f'{m:16s}', ' '.join(f"{v[h]['rmse']:6.3f}/{v[h]['r2']:.3f}" for h in HORIZONS if h in v))
