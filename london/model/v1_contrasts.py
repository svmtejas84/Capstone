#!/usr/bin/env python3
"""Paired tests for ST-PIGNN v1 + daily lag on the 2026 test, from the predictions saved when 2026 was scored once.

Protocol v4 pre-registered comparisons for v2 and the hybrid only, so these v1 rows are post-hoc: no model is run, trained
or chosen here. Same pairs, statistics and win rule as compare_v4.py. Persistence is added as a reference row.
  LONDON_PROTOCOL=v4|v4_blr PYTHONPATH=london/.deps:bangalore python london/model/v1_contrasts.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_v4 as c  # noqa: E402
from analyze import holm, label, paired  # noqa: E402
from context import HORIZONS, PROTOCOL, RUNS  # noqa: E402
from train import atomic_json  # noqa: E402

REFS = ['persistence', 'ridge', 'attn', 'dcrnn', 'gwnet', 'lgbm', 'blend', 'v2']


def main():
    sel = c._json(c.SELECTION); es, mae = {}, {}
    for h in HORIZONS:
        e, _ = c.common('test', h, c.ALL); e['blend'] = c.blend(e, sel['blend'][str(h)]['lgbm_weight'])
        z = np.load(c.DATA/'baselines'/f'test_h{h}.npz')
        if 'persistence' in z.files:
            key = z['time_index'].astype(np.int64)*10000 + z['station_index']; o = np.argsort(key)
            want = e['v1']['t'].astype(np.int64)*10000 + e['v1']['s']; i = o[np.searchsorted(key[o], want)]
            assert np.array_equal(key[i], want)
            e['persistence'] = dict(e['v1'], pred=z['persistence'][i], seed_preds=[z['persistence'][i]]*5)
        es[h] = e; mae[h] = {m: c.mae(v) for m, v in e.items()}
    out = {}
    for ref in REFS:
        if ref not in es[1]:
            print('missing:', ref); continue
        for a in ['v1'] + (['v2'] if ref == 'persistence' else []):
            rows = []
            for h in HORIZONS:
                A, B = es[h][a], es[h][ref]; r = paired(A['t'], A['y'], A['pred'], B['pred'])
                r.update(horizon=h, seeds_better=int(sum(np.abs(p - A['y']).mean() < mae[h][ref] for p in A['seed_preds']))); rows.append(r)
            for r in holm(rows):
                r['result'] = label(r, r['seeds_better'])
            out[f'{a} vs {ref}'] = rows
    md = [f'# ST-PIGNN v1 + daily lag on the 2026 test, protocol {PROTOCOL} (post-hoc tests on saved predictions)', '',
          '| Contrast | h | A - B | 95% CI | Holm p | Seeds | Result |', '|---|---|---|---|---|---|---|']
    md += [f"| {k} | {r['horizon']} | {r['diff_mae']:+.3f} | [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.3f} | {r['seeds_better']}/5 | "
           f"{r['result']} |" for k, rows in out.items() for r in rows]
    if 'persistence' in es[1]:
        md += ['', 'Persistence MAE: ' + ', '.join(f"{h} h {mae[h]['persistence']:.3f}" for h in HORIZONS)]
    atomic_json(RUNS/'v1_contrasts_test.json', dict(mae=mae, tests=out))
    (RUNS/'v1_contrasts_test.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))


if __name__ == '__main__':
    main()
