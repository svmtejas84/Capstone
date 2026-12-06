#!/usr/bin/env python3
"""Protocol-v2 predictions, selection file and comparisons.

  python london/model/compare_v2.py predict --split validation   # attention 5-seed predictions on 2023
  python london/model/compare_v2.py select [--write]              # print / write results/protocol_v2/VALIDATION_SELECTION.json
  python london/model/compare_v2.py predict --split test          # post-test 2024 (needs the selection file)
  python london/model/compare_v2.py analyze --split validation|test

Every comparison is A minus B in MAE (µg/m³) on identical (hour, station)
pairs, 5-seed ensembles, 7-day block bootstrap CI and 7-day sign-flip p with
Holm inside each family (analyze.py from v1). On 2024 every table is headed
POST-TEST: these models were designed after 2024 was scored once under v1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import holm, label, paired  # noqa: E402
from attention import RUNS2, SELECTION2, V2, AttentionContext  # noqa: E402
from context import HORIZONS, SEEDS  # noqa: E402
from train import TRAIN as TRAIN1  # noqa: E402
from train_v2 import TRAIN2, cell_name, chosen  # noqa: E402

V1 = TRAIN1.parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def attn_cells(h, self_only):
    sel = chosen()[h]; lb, lr = sel['lookback'], sel['learning_rate']
    out = []
    for seed in SEEDS:
        if self_only:
            out.append(TRAIN2/'self'/cell_name(h, lb, lr, seed, True))
        else:
            out.append(TRAIN2/('grid' if seed == 11 else 'seeds')/cell_name(h, lb, lr, seed))
    return lb, out


def predict(split):
    if split == 'test' and not SELECTION2.exists():
        sys.exit('post-test 2024 is locked until results/protocol_v2/VALIDATION_SELECTION.json is committed')
    for h in HORIZONS:
        for self_only in (False, True):
            lb, cells = attn_cells(h, self_only)
            ctx = AttentionContext(h, lb, self_only)
            for seed, cell in zip(SEEDS, cells):
                rec = json.loads((cell/'COMPLETE.json').read_text())
                assert sha(cell/'best.pt') == rec['checkpoint_sha256'] and rec['array_sha256'] == ctx.array_sha256, cell
                out = V2/f'{split}_predictions'/('attn_self' if self_only else 'attn')/f'h{h}_seed{seed}.npz'
                if out.exists():
                    continue
                model = ctx.make(); model.load_state_dict(torch.load(cell/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
                r = ctx.evaluate(model, split, collect=True)
                out.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(out, pred=r['pred'], truth=r['truth'], time_index=r['time_index'], station_index=r['station_index'])
                print(json.dumps(dict(split=split, model=out.parent.name, h=h, seed=seed, mae=r['mae'])), flush=True)


def ensemble(split, model, h):
    if model == 'v1':
        files = [V1/f'{split}_predictions'/'graph'/f'h{h}_seed{s}_original.npz' for s in SEEDS]
    else:
        files = [V2/f'{split}_predictions'/model/f'h{h}_seed{s}.npz' for s in SEEDS]
    zs = [np.load(f) for f in files]
    t, s, y = zs[0]['time_index'], zs[0]['station_index'], zs[0]['truth']
    for z in zs[1:]:
        assert np.array_equal(z['time_index'], t) and np.array_equal(z['station_index'], s)
    return dict(t=t, s=s, y=y, pred=np.mean([z['pred'] for z in zs], 0), seed_preds=[z['pred'] for z in zs])


def ridge(split, h, t, s):
    z = np.load(V1/'baselines'/f'{split}_h{h}.npz')
    assert np.array_equal(z['time_index'], t) and np.array_equal(z['station_index'], s), 'ridge pairs differ'
    return z['ridge']


def analyze(split):
    if split == 'test' and not SELECTION2.exists():
        sys.exit('post-test 2024 is locked until results/protocol_v2/VALIDATION_SELECTION.json is committed')
    names = {'lgbm': 'LightGBM', 'attn': 'attention', 'attn_self': 'attention, self only', 'v1': 'v1 GINEConv-GRU'}
    pairs = {'lgbm_vs_v1': ('lgbm', 'v1'), 'attn_vs_v1': ('attn', 'v1'), 'attn_vs_attn_self': ('attn', 'attn_self'),
             'lgbm_vs_attn': ('lgbm', 'attn')}
    out = {}
    for fam, (a, b) in pairs.items():
        rows = []
        for h in HORIZONS:
            ea, eb = ensemble(split, a, h), ensemble(split, b, h)
            assert np.array_equal(ea['t'], eb['t']) and np.array_equal(ea['s'], eb['s'])
            r = paired(ea['t'], ea['y'], ea['pred'], eb['pred']); r.update(horizon=h, a=names[a], b=names[b]); rows.append(r)
        holm(rows)
        for r in rows:
            r['result'] = label(r)
        out[fam] = rows
    for a in ('lgbm', 'attn', 'v1'):
        rows = []
        for h in HORIZONS:
            e = ensemble(split, a, h); b = ridge(split, h, e['t'], e['s'])
            r = paired(e['t'], e['y'], e['pred'], b); mae_b = np.abs(b - e['y']).mean()
            r.update(horizon=h, a=names[a], b='ridge', seeds_better=int(sum(np.abs(p - e['y']).mean() < mae_b for p in e['seed_preds'])))
            rows.append(r)
        holm(rows)
        for r in rows:
            r['result'] = label(r, r['seeds_better']) + f" ({r['seeds_better']}/5 seeds better)"
        out[f'{a}_vs_ridge'] = rows
    tag = 'POST-TEST 2024' if split == 'test' else '2023 validation'
    (RUNS2/f'analysis_{split}.json').write_text(json.dumps(out, indent=2) + '\n')
    lines = [f'# London protocol v2 comparisons ({tag})', '',
             'Differences are A minus B in MAE (µg/m³) on identical pairs, 5-seed ensembles; negative means A is better. '
             '95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.', '']
    if split == 'validation':
        lines += ['Validation also chose every model\'s settings and stopping point, so these numbers are optimistic for all models '
                  'and decide only which candidates go forward.', '']
    else:
        lines += ['**Post-test:** these candidates were designed after 2024 was scored once under protocol v1. '
                  'Treat these as supporting evidence; the clean check is 2025.', '']
    for fam, rs in out.items():
        lines += [f'## {fam}', '', '| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |', '|---|---|---|---|---|---|---|---|---|']
        for r in rs:
            lines.append(f"| {r['horizon']} | {r['a']} | {r['b']} | {r['mae_a']:.3f} | {r['mae_b']:.3f} | {r['diff_mae']:+.3f} | "
                         f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.4f} | {r['result']} |")
        lines.append('')
    (RUNS2/f'analysis_{split}.md').write_text('\n'.join(lines))
    print('\n'.join(lines))


def select(write):
    lg = json.loads((RUNS2/'lgbm_grid.json').read_text()); seeds = json.loads((RUNS2/'lgbm_seeds.json').read_text())
    lgbm = {}
    for h in HORIZONS:
        best = min((r for r in lg if r['horizon_hours'] == h), key=lambda r: (r['validation_mae'], r['num_leaves']))
        files = [V2/'lgbm'/f'h{h}_seed{s}.txt' for s in SEEDS]
        lgbm[str(h)] = dict(objective=best['objective'], num_leaves=best['num_leaves'],
                            model_sha256={f.name: sha(f) for f in files},
                            best_iterations=[r['best_iteration'] for r in seeds if r['horizon_hours'] == h])
    attn = {}
    for h in HORIZONS:
        for self_only in (False, True):
            lb, cells = attn_cells(h, self_only)
            attn.setdefault(str(h), dict(lookback=lb, learning_rate=chosen()[h]['learning_rate']))
            attn[str(h)]['self_cells' if self_only else 'cells'] = {
                str(c.relative_to(TRAIN2)): json.loads((c/'COMPLETE.json').read_text())['checkpoint_sha256'] for c in cells}
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, cwd=RUNS2).stdout.strip()
    sel = dict(protocol='docs/LONDON_PROTOCOL_V2.md', status='post-test (2024 already scored once under protocol v1)',
               written_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'), git_head=head,
               array_sha256=json.loads((V1/'london_v1_fit.json').read_text())['arrays_sha256'],
               lgbm=lgbm, attention=attn, comparisons=['lgbm vs v1', 'attn vs v1', 'attn vs attn_self', 'lgbm vs attn',
                                                      'each vs ridge'])
    print(json.dumps(sel, indent=2))
    if write:
        SELECTION2.write_text(json.dumps(sel, indent=2) + '\n'); print('wrote', SELECTION2)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('step', choices=['predict', 'select', 'analyze'])
    ap.add_argument('--split', choices=['validation', 'test'], default='validation'); ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    {'predict': lambda: predict(a.split), 'select': lambda: select(a.write), 'analyze': lambda: analyze(a.split)}[a.step]()
