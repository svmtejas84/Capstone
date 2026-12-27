#!/usr/bin/env python3
"""Selection, single test scoring and the pattern rule (multicity/PROTOCOL.md).

  LONDON_PROTOCOL=v4_<city> python multicity/score.py select    # freezes checkpoints; needs every fit finished
  LONDON_PROTOCOL=v4_<city> python multicity/score.py predict validation|test
  LONDON_PROTOCOL=v4_<city> python multicity/score.py analyze validation|test
  python multicity/score.py verdict                             # all four cities, test
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
KIND = {'tokyo': 'rich', 'nagoya': 'rich', 'lucknow': 'sparse', 'matsue': 'sparse'}
NAME = {'v2': 'GRU-graph transformer', 'v1': 'GINE-GRU with daily lag', 'lgbm': 'LightGBM', 'dcrnn': 'DCRNN',
        'gwnet': 'Graph WaveNet', 'ridge': 'Ridge', 'persistence': 'Persistence'}
NEURAL = ['v2', 'v1', 'dcrnn', 'gwnet']
OUT = ROOT/'results'
if sys.argv[1] != 'verdict':
    sys.path.insert(0, str(ROOT.parent/'london/model'))
    import compare_v4 as cv  # noqa: E402
    from analyze import holm, label, paired  # noqa: E402
    from context import DATA, HORIZONS, PROTOCOL, SEEDS, SELECTION, LondonContext  # noqa: E402
    CITY = PROTOCOL[3:]; assert CITY in KIND


def select():
    if SELECTION.exists():
        print('selection already frozen'); return
    ck = {}
    for m in NEURAL:
        for h in HORIZONS:
            for d in cv.cells(m, h)[1]:
                ck[str(d.relative_to(DATA))] = cv.sha(d/'best.pt')
    for h in HORIZONS:
        for s in SEEDS:
            f = DATA/'lgbm'/f'h{h}_seed{s}.txt'; ck[str(f.relative_to(DATA))] = cv.sha(f)
    rec = dict(protocol='multicity/PROTOCOL.md', written_utc=datetime.now(timezone.utc).isoformat(), array_sha256=LondonContext(1, device='cpu').array_sha256,
               note='Every choice uses training and validation data only.', checkpoints=ck)
    tmp = SELECTION.with_suffix('.tmp'); tmp.write_text(json.dumps(rec, indent=1) + '\n'); tmp.replace(SELECTION)


def predict(split):
    cv.predict(split, NEURAL)


def analyze(split):
    if split == 'test':
        frozen = json.loads(SELECTION.read_text())['checkpoints']
        for h in HORIZONS:
            for s in SEEDS:
                assert cv.sha(DATA/'lgbm'/f'h{h}_seed{s}.txt') == frozen[f'lgbm/h{h}_seed{s}.txt']
    A, B = ('v2', 'v1') if KIND[CITY] == 'rich' else ('v1', 'v2')
    pairs = [(A, B)] + [(a, b) for a in ('v2', 'v1') for b in ('lgbm', 'ridge', 'dcrnn', 'gwnet')]
    es, mae, n = {}, {}, {}
    for h in HORIZONS:
        e, info = cv.common(split, h, NEURAL + ['lgbm']); es[h] = e; n[h] = info['common_pairs']
        z = np.load(DATA/'baselines'/f'{split}_h{h}.npz'); key = z['time_index'].astype(np.int64)*10000 + z['station_index']
        o = np.argsort(key); r = e['ridge']; at = o[np.searchsorted(key[o], r['t'].astype(np.int64)*10000 + r['s'])]
        mae[h] = {m: cv.mae(v) for m, v in e.items()} | {'persistence': float(np.abs(z['persistence'][at] - r['y']).mean())}
    fams = {}
    for a, b in pairs:
        res = []
        for h in HORIZONS:
            x, y = es[h][a], es[h][b]; r = paired(x['t'], x['y'], x['pred'], y['pred'])
            r.update(horizon=h, seeds_better=int(sum(np.abs(p - x['y']).mean() < mae[h][b] for p in x['seed_preds'])),
                     b_seeds_better=int(sum(np.abs(p - x['y']).mean() < mae[h][a] for p in y['seed_preds']))); res.append(r)
        holm(res)
        for r in res:
            r['result'] = label(r, r['seeds_better'])
        fams[f'{a} vs {b}'] = res
    OUT.mkdir(exist_ok=True)
    (OUT/f'{CITY}_{split}.json').write_text(json.dumps(dict(city=CITY, kind=KIND[CITY], split=split, pairs=n, mae=mae, primary=f'{A} vs {B}',
                                                            comparisons=fams), indent=1, default=float) + '\n')
    md = [f'# {CITY.title()} ({KIND[CITY]}), {split}', '', 'MAE in µg/m³, 5-seed ensembles on the same station-hours.', '',
          '| Model | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---|'*5]
    md += [f'| {NAME[m]} | ' + ' | '.join(f'{mae[h][m]:.3f}' for h in HORIZONS) + ' |' for m in NAME]
    md += ['', 'Station-hours: ' + ', '.join(str(n[h]) for h in HORIZONS), '', '| A vs B (A − B) | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---|'*5]
    for f, res in fams.items():
        a, b = f.split(' vs ')
        md.append(f'| {NAME[a]} vs {NAME[b]}' + (' (primary)' if f == f'{A} vs {B}' else '') + ' | ' + ' | '.join(
            f"{r['diff_mae']:+.3f} [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] p={r['p_holm']:.3f} {r['seeds_better']}/5 {r['result']}" for r in res) + ' |')
    (OUT/f'{CITY}_{split}.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))


def verdict():
    out = {}
    for c, k in KIND.items():
        d = json.loads((OUT/f'{c}_test.json').read_text()); r = {x['horizon']: x['result'] for x in d['comparisons'][d['primary']]}
        out[c] = dict(kind=k, primary=d['primary'], h1=r[1], h3=r[3], supports=r[1] == r[3] == 'A better', opposite='B better' in (r[1], r[3]))
    s = [v['supports'] for v in out.values()]; kinds = {v['kind'] for v in out.values() if v['supports']}
    v = 'repeats' if all(s) else 'partly repeats' if len(kinds) == 2 and not any(x['opposite'] for x in out.values()) else 'does not repeat'
    text = json.dumps(dict(verdict=f'the pattern {v}', cities=out), indent=1); (OUT/'VERDICT.json').write_text(text + '\n'); print(text)


if __name__ == '__main__':
    c = sys.argv[1]
    verdict() if c == 'verdict' else select() if c == 'select' else {'predict': predict, 'analyze': analyze}[c](sys.argv[2])
