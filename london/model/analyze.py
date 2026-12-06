#!/usr/bin/env python3
"""Protocol-v1 analysis: ensembles, paired block-bootstrap CIs, sign-flip p-values, Holm.

Every comparison is A minus B in MAE (µg/m³) on identical (hour, station) pairs,
so a negative difference means A is better.
  * 95% CI: 2,000 moving-block bootstrap resamples of 7-day (168 h) blocks of
    calendar hours (seed 2026). Blocks keep autocorrelated episodes together.
  * p-value: sign-flip test over non-overlapping 7-day blocks (10,000 flips,
    seed 2027), two-sided. Holm adjustment within each family.
  * Verdict family: graph/original 5-seed ensemble vs the validation-chosen best
    baseline per horizon. "works" = CI < 0, Holm p < 0.05, 5/5 seeds better;
    "does not beat" = CI > 0 and Holm p < 0.05; else "inconclusive".

Usage: python london/model/analyze.py [--split test|validation]
(validation needs predictions written with --split validation; used only to
check the code path before the test unlock.)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import HORIZONS, RUNS, SEEDS, SELECTION  # noqa: E402
from train import TRAIN  # noqa: E402

BLOCK = 168
N_BOOT = 2000
N_FLIP = 10000
BASE = TRAIN.parent/'baselines'


def load_cell(pred_dir, stage, name):
    z = np.load(pred_dir/stage/f'{name}.npz')
    return z['time_index'], z['station_index'], z['pred'], z['truth']


def ensemble(pred_dir, stage, h, variant, suffix=''):
    seeds = []
    for s in SEEDS:
        t, st, p, y = load_cell(pred_dir, stage, f'h{h}_seed{s}_{variant}{suffix}')
        if seeds:
            assert np.array_equal(t, seeds[0][0]) and np.array_equal(st, seeds[0][1])
        seeds.append((t, st, p, y))
    t, st, _, y = seeds[0]
    return dict(t=t, s=st, y=y, pred=np.mean([x[2] for x in seeds], 0), seed_preds=[x[2] for x in seeds])


def baseline(split, h, method, t, s):
    z = np.load(BASE/f'{split}_h{h}.npz')
    assert np.array_equal(z['time_index'], t) and np.array_equal(z['station_index'], s), 'baseline pairs differ'
    return z[method]


def paired(t, y, a, b):
    """Difference in MAE (a - b), bootstrap CI, sign-flip p."""
    d = np.abs(a - y) - np.abs(b - y)
    stat = float(d.mean())
    t0 = t - t.min(); L = int(t0.max()) + 1
    sums = np.bincount(t0, weights=d, minlength=L); cnt = np.bincount(t0, minlength=L).astype(float)
    cs, cc = np.concatenate([[0], np.cumsum(sums)]), np.concatenate([[0], np.cumsum(cnt)])
    nb = int(np.ceil(L/BLOCK)); rng = np.random.default_rng(2026)
    starts = rng.integers(0, L - BLOCK + 1, size=(N_BOOT, nb))
    boot = (cs[starts + BLOCK] - cs[starts]).sum(1)/(cc[starts + BLOCK] - cc[starts]).sum(1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    blk = t0//BLOCK; D = np.bincount(blk, weights=d); N = len(d)
    flips = np.random.default_rng(2027).choice([-1., 1.], size=(N_FLIP, len(D)))
    null = flips @ D/N
    p = float((1 + np.sum(np.abs(null) >= abs(stat)))/(1 + N_FLIP))
    return dict(diff_mae=stat, ci_low=float(lo), ci_high=float(hi), p=p, n_pairs=int(len(d)),
                mae_a=float(np.abs(a - y).mean()), mae_b=float(np.abs(b - y).mean()))


def holm(rows):
    order = sorted(range(len(rows)), key=lambda i: rows[i]['p']); m = len(rows); running = 0.
    for k, i in enumerate(order):
        running = max(running, min(1., (m - k)*rows[i]['p'])); rows[i]['p_holm'] = running
    return rows


def label(r, seeds_better=None):
    sig = r['p_holm'] < .05
    if r['ci_high'] < 0 and sig and (seeds_better is None or seeds_better == len(SEEDS)):
        return 'A better'
    if r['ci_low'] > 0 and sig:
        return 'B better'
    return 'inconclusive'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--split', choices=['test', 'validation'], default='test'); a = ap.parse_args()
    if a.split == 'test' and not SELECTION.exists():
        sys.exit('test is locked until results/protocol_v1/VALIDATION_SELECTION.json is committed')
    sel = json.loads(SELECTION.read_text()) if SELECTION.exists() else None
    pred_dir = TRAIN.parent/('test_predictions' if a.split == 'test' else 'validation_predictions')
    best = sel['verdict']['comparator_best_baseline'] if sel else {
        str(r['horizon_hours']): r for r in sorted(json.loads((RUNS/'baselines_validation.json').read_text()), key=lambda r: -r['mae'])}
    out = {}

    rows = []
    for h in HORIZONS:
        e = ensemble(pred_dir, 'graph', h, 'original'); m = best[str(h)]['method']
        b = baseline(a.split, h, m, e['t'], e['s'])
        r = paired(e['t'], e['y'], e['pred'], b)
        mae_b = np.abs(b - e['y']).mean()
        r.update(horizon=h, a='graph/original ensemble', b=m,
                 seeds_better=int(sum(np.abs(p - e['y']).mean() < mae_b for p in e['seed_preds'])),
                 seed_mae=[float(np.abs(p - e['y']).mean()) for p in e['seed_preds']])
        rows.append(r)
    holm(rows)
    for r in rows:
        x = label(r, r['seeds_better'])
        r['verdict'] = {'A better': 'works', 'B better': 'does not beat baselines', 'inconclusive': 'inconclusive'}[x]
    out['verdict'] = rows

    def family(pairs):
        res = []
        for h, (sa, va, xa), (sb, vb, xb) in pairs:
            ea, eb = ensemble(pred_dir, sa, h, va, xa), ensemble(pred_dir, sb, h, vb, xb)
            assert np.array_equal(ea['t'], eb['t']) and np.array_equal(ea['s'], eb['s'])
            r = paired(ea['t'], ea['y'], ea['pred'], eb['pred'])
            r.update(horizon=h, a=f'{sa}/{va}{xa}', b=f'{sb}/{vb}{xb}'); res.append(r)
        holm(res)
        for r in res: r['result'] = label(r)
        return res

    g = lambda v: ('graph', v, '')
    out['rq1_graph'] = family([(h, g('original'), g(c)) for h in HORIZONS for c in ('self_loops', 'rewired')])
    out['rq2_lag'] = family([(h, ('lag', 'lag24', ''), g('original')) for h in HORIZONS] +
                            [(6, ('lag', 'lag24', ''), ('cross', c, '')) for c in ('lag24_self_loops', 'lag24_rewired')])
    if sel:
        lam = sel['rq3_penalty']['selected_lambda']
        f = lambda fam: ('fairness', 'original', f'_{fam}_lambda{lam[fam]["lambda_max"]:g}')
        out['rq3_penalty'] = family([(6, f('actual_wind'), f(o)) for o in lam if o != 'actual_wind'] +
                                    [(6, f('actual_wind'), g('original'))])
    (RUNS/f'analysis_{a.split}.json').write_text(json.dumps(out, indent=2) + '\n')
    lines = [f'# London protocol v1 analysis ({a.split})', '',
             'Differences are A minus B in MAE (µg/m³); negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.', '']
    for fam, rs in out.items():
        lines += [f'## {fam}', '', '| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |', '|---|---|---|---|---|---|---|---|---|']
        for r in rs:
            res = r.get('verdict') or r['result']
            if 'seeds_better' in r: res += f" ({r['seeds_better']}/5 seeds better)"
            lines.append(f"| {r['horizon']} | {r['a']} | {r['b']} | {r['mae_a']:.3f} | {r['mae_b']:.3f} | {r['diff_mae']:+.3f} | "
                         f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.4f} | {res} |")
        lines.append('')
    (RUNS/f'analysis_{a.split}.md').write_text('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
