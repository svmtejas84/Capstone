#!/usr/bin/env python3
"""Integrity check for the backcast/forward chain (reads no value of the window being tested).

Under LONDON_PROTOCOL=<p>, the rebuilt arrays must give exactly the protocol v4 validation predictions of both frozen
boosters (seed 11, 1 h and 24 h). With --against-v4-test (dry run only) the 'test' predictions must also equal v4's
2026 test predictions on the shared hours.
"""
import argparse
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, PROTOCOL  # noqa: E402
from departure import DepartureContext  # noqa: E402
from lgbm import Data, to_ug  # noqa: E402
from lgbm_departure import dep_features  # noqa: E402

BASE = DATA.parent/('protocol_v4_blr' if '_blr' in PROTOCOL else 'protocol_v4')


def preds(h, split):
    d = Data(h, splits=(split,)); t, s = d.pairs[split]
    p = to_ug(d.ctx, lgb.Booster(model_file=str(DATA/f'lgbm/h{h}_seed11.txt')).predict(d.x[split]), t, s)
    dc = DepartureContext(h, 'full', 32, device='cpu'); X = np.column_stack((d.x[split], dep_features(dc, t, s)[0]))
    p2 = to_ug(d.ctx, lgb.Booster(model_file=str(DATA/f'lgbm_departure/h{h}_seed11.txt')).predict(X), t, s)
    return d.ctx.times[t].asi8, s, p, p2


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--against-v4-test', action='store_true'); a = ap.parse_args()
    import pandas as pd
    for split in ['validation'] + (['test'] if a.against_v4_test else []):
        folder = 'validation_predictions' if split == 'validation' else 'test_predictions'
        for h in (1, 24):
            tt, s, p, p2 = preds(h, split)
            for name, q in (('lgbm', p), ('v4_lgbmdep', p2)):
                o = np.load(BASE/folder/name/f'h{h}_seed11.npz')
                t0 = pd.to_datetime(np.load(BASE/f"london_{BASE.name[9:]}_causal_arrays.npz")['times_ns'], utc=True)[o['time_index']].asi8
                k1, k2 = tt*1000 + s, t0*1000 + o['station_index']
                both, i1, i2 = np.intersect1d(k1, k2, return_indices=True)
                err = float(np.abs(q[i1] - o['pred'][i2]).max())
                print(split, h, name, 'shared', len(both), 'of', len(k1), 'max diff', err, flush=True)
                assert len(both) > 0 and err == 0 and (split == 'test' or len(both) == len(k1) == len(k2))


if __name__ == '__main__':
    main()
