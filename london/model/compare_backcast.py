#!/usr/bin/env python3
"""Score the backcast once (docs/PROTOCOL_V4_BACKCAST.md): frozen LightGBM + departure features (A) vs LightGBM (B).

Also scores the forward test (docs/PROTOCOL_V4_FORWARD.md). Run after lgbm.py --split test and lgbm_departure.py
--split test under the backcast or forward protocol, whose 'test' period is that window. Writes
results/protocol_<p>/backcast.md|forward.md and .json.
  LONDON_PROTOCOL=v4_blr_bc|v4_bc|v4_blr_fw|v4_fw python london/model/compare_backcast.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import BLOCK, holm, label, paired  # noqa: E402
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS, LondonContext  # noqa: E402

ARMS = {'lgbmdep': 'v4_lgbmdep', 'lgbm': 'lgbm'}


def load(arm, h):
    z = [np.load(DATA/'test_predictions'/ARMS[arm]/f'h{h}_seed{s}.npz') for s in SEEDS]
    for e in z[1:]:
        assert np.array_equal(e['time_index'], z[0]['time_index']) and np.array_equal(e['station_index'], z[0]['station_index'])
    return z[0]['time_index'], z[0]['station_index'], z[0]['truth'], [e['pred'] for e in z]


def exact_signflip(t, y, a, b):
    """Sign-flip p over every sign pattern of the 7-day blocks (only when there are at most 20 blocks), with a
    tolerance so the observed pattern always counts. Reported next to the Monte Carlo p of analyze.paired."""
    d = np.abs(a - y) - np.abs(b - y); blk = (t - t.min())//BLOCK; D = np.bincount(blk, weights=d); D = D[D != 0]
    if len(D) > 20:
        return None
    signs = 1 - 2*((np.arange(2**len(D))[:, None] >> np.arange(len(D))[None]) & 1)
    null = np.abs(signs @ D)
    return float(np.mean(null >= abs(D.sum()) - 1e-9*np.abs(D).sum()))


def main():
    city = 'Bengaluru' if '_blr' in PROTOCOL else 'London'
    kind = 'forward test' if '_fw' in PROTOCOL else 'backcast'
    doc = 'PROTOCOL_V4_FORWARD.md' if '_fw' in PROTOCOL else 'PROTOCOL_V4_BACKCAST.md'
    # only the frozen boosters may be scored
    frozen = json.loads((Path(__file__).resolve().parents[1]/'results/protocol_v4_backcast/frozen_models.json').read_text())['models']
    for d in ('lgbm', 'lgbm_departure'):
        for name, h in frozen[f"protocol_{'v4_blr' if city == 'Bengaluru' else 'v4'}/{d}"].items():
            assert hashlib.sha256((DATA/d/name).read_bytes()).hexdigest() == h, f'{d}/{name} is not the frozen booster'
    rows, res, years = [], [], {}
    for h in HORIZONS:
        t, s, y, A = load('lgbmdep', h); t2, s2, y2, B = load('lgbm', h)
        assert np.array_equal(t, t2) and np.array_equal(s, s2) and np.allclose(y, y2)
        ctx = LondonContext(h, 'original', device='cpu'); pers = ctx.anchor[t - h, s]
        a, b = np.mean(A, 0), np.mean(B, 0)
        r = paired(t, y, a, b); mb = float(np.abs(b - y).mean())
        r['p_exact'] = exact_signflip(t, y, a, b)
        if r['p_exact'] is not None and '_fw' in PROTOCOL:  # forward rule: the larger of the two p values
            r['p'] = max(r['p'], r['p_exact'])
        r.update(horizon=h, n=len(t), mae_a=float(np.abs(a - y).mean()), mae_b=mb, mae_persistence=float(np.abs(pers - y).mean()),
                 seeds_better=int(sum(np.abs(p - y).mean() < mb for p in A)))
        res.append(r)
        yr = ctx.times[t].year.to_numpy()
        years[h] = {int(k): dict(n=int((yr == k).sum()), mae_a=float(np.abs(a - y)[yr == k].mean()),
                                 mae_b=float(np.abs(b - y)[yr == k].mean())) for k in np.unique(yr)}
    holm(res)
    md = [f'# {city} {kind}: LightGBM + departure features vs LightGBM (scored once)', '',
          f'Pre-registered in `london/docs/{doc}`. Frozen protocol v4 boosters (hashes checked), 5-seed ensembles; '
          f'period {ctx.fit["periods"]["test"][0]} to {ctx.fit["periods"]["test"][1]}, never used before.', '',
          '| Horizon | Pairs | Persistence | LightGBM | LightGBM + departure | A − B | 95% CI | Holm p | Seeds | Result |',
          '|---|---|---|---|---|---|---|---|---|---|']
    md += [f"| {r['horizon']} h | {r['n']} | {r['mae_persistence']:.3f} | {r['mae_b']:.3f} | {r['mae_a']:.3f} | {r['diff_mae']:+.3f} | "
           f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.3f} | {r['seeds_better']}/5 | {label(r, r['seeds_better'])} |" for r in res]
    if any(r['p_exact'] is not None for r in res):
        md += ['', 'Exact sign-flip p over all block sign patterns (before Holm): ' +
               ', '.join(f"{r['horizon']} h {r['p_exact']:.4f}" for r in res) +
               ('. The forward rule uses the larger of this and the Monte Carlo p.' if '_fw' in PROTOCOL else '.')]
    md += ['', '## By year (descriptive, no test)', '', '| Horizon | Year | Pairs | LightGBM | LightGBM + departure | A − B |', '|---|---|---|---|---|---|']
    md += [f"| {h} h | {k} | {v['n']} | {v['mae_b']:.3f} | {v['mae_a']:.3f} | {v['mae_a'] - v['mae_b']:+.3f} |"
           for h in HORIZONS for k, v in years[h].items()]
    (RUNS/f"{kind.split()[0]}.md").write_text('\n'.join(md) + '\n')
    (RUNS/f"{kind.split()[0]}.json").write_text(json.dumps(dict(tests=res, by_year=years), indent=1, default=float) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
