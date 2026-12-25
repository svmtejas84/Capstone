#!/usr/bin/env python3
"""Score the backcast once (docs/PROTOCOL_V4_BACKCAST.md): frozen LightGBM + departure features (A) vs LightGBM (B).

Run after lgbm.py --split test and lgbm_departure.py --split test under the backcast protocol, whose 'test' period
is the backcast. Writes results/protocol_<p>/backcast.md and .json.
  LONDON_PROTOCOL=v4_blr_bc|v4_bc python london/model/compare_backcast.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import holm, label, paired  # noqa: E402
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS, LondonContext  # noqa: E402

ARMS = {'lgbmdep': 'v4_lgbmdep', 'lgbm': 'lgbm'}


def load(arm, h):
    z = [np.load(DATA/'test_predictions'/ARMS[arm]/f'h{h}_seed{s}.npz') for s in SEEDS]
    for e in z[1:]:
        assert np.array_equal(e['time_index'], z[0]['time_index']) and np.array_equal(e['station_index'], z[0]['station_index'])
    return z[0]['time_index'], z[0]['station_index'], z[0]['truth'], [e['pred'] for e in z]


def main():
    city = 'Bengaluru' if PROTOCOL == 'v4_blr_bc' else 'London'
    rows, res, years = [], [], {}
    for h in HORIZONS:
        t, s, y, A = load('lgbmdep', h); t2, s2, y2, B = load('lgbm', h)
        assert np.array_equal(t, t2) and np.array_equal(s, s2) and np.allclose(y, y2)
        ctx = LondonContext(h, 'original', device='cpu'); pers = ctx.anchor[t - h, s]
        a, b = np.mean(A, 0), np.mean(B, 0)
        r = paired(t, y, a, b); mb = float(np.abs(b - y).mean())
        r.update(horizon=h, n=len(t), mae_a=float(np.abs(a - y).mean()), mae_b=mb, mae_persistence=float(np.abs(pers - y).mean()),
                 seeds_better=int(sum(np.abs(p - y).mean() < mb for p in A)))
        res.append(r)
        yr = ctx.times[t].year.to_numpy()
        years[h] = {int(k): dict(n=int((yr == k).sum()), mae_a=float(np.abs(a - y)[yr == k].mean()),
                                 mae_b=float(np.abs(b - y)[yr == k].mean())) for k in np.unique(yr)}
    holm(res)
    md = [f'# {city} backcast: LightGBM + departure features vs LightGBM (scored once)', '',
          'Pre-registered in `london/docs/PROTOCOL_V4_BACKCAST.md`. Frozen protocol v4 boosters, 5-seed ensembles; '
          'the backcast years precede the training data and were never used before.', '',
          '| Horizon | Pairs | Persistence | LightGBM | LightGBM + departure | A − B | 95% CI | Holm p | Seeds | Result |',
          '|---|---|---|---|---|---|---|---|---|---|']
    md += [f"| {r['horizon']} h | {r['n']} | {r['mae_persistence']:.3f} | {r['mae_b']:.3f} | {r['mae_a']:.3f} | {r['diff_mae']:+.3f} | "
           f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.3f} | {r['seeds_better']}/5 | {label(r, r['seeds_better'])} |" for r in res]
    md += ['', '## By year (descriptive, no test)', '', '| Horizon | Year | Pairs | LightGBM | LightGBM + departure | A − B |', '|---|---|---|---|---|---|']
    md += [f"| {h} h | {k} | {v['n']} | {v['mae_b']:.3f} | {v['mae_a']:.3f} | {v['mae_a'] - v['mae_b']:+.3f} |"
           for h in HORIZONS for k, v in years[h].items()]
    (RUNS/'backcast.md').write_text('\n'.join(md) + '\n')
    (RUNS/'backcast.json').write_text(json.dumps(dict(tests=res, by_year=years), indent=1, default=float) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
