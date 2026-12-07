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
from context import HORIZONS, PROTOCOL, SEEDS, WEATHER, tag  # noqa: E402
from train import TRAIN as TRAIN1  # noqa: E402
from train_v2 import TRAIN2, cell_name, chosen  # noqa: E402

V1 = TRAIN1.parent
BLEND = PROTOCOL != 'v1'  # v3: LightGBM + attention weighted mean, weight chosen on validation
WEIGHTS = [round(0.1*i, 1) for i in range(11)]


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
                out = V2/f'{tag(split)}_predictions'/('attn_self' if self_only else 'attn')/f'h{h}_seed{seed}.npz'
                if out.exists():
                    continue
                model = ctx.make(); model.load_state_dict(torch.load(cell/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
                r = ctx.evaluate(model, split, collect=True)
                out.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(out, pred=r['pred'], truth=r['truth'], time_index=r['time_index'], station_index=r['station_index'])
                print(json.dumps(dict(split=split, model=out.parent.name, h=h, seed=seed, mae=r['mae'])), flush=True)


def blend_weights():
    """Per horizon, the LightGBM weight w (attention gets 1 - w) with the lowest validation MAE; ties to w nearer 0.5."""
    out = {}
    for h in HORIZONS:
        a, b = ensemble('validation', 'lgbm', h), ensemble('validation', 'attn', h)
        assert np.array_equal(a['t'], b['t']) and np.array_equal(a['s'], b['s'])
        mae = {w: float(np.abs(w*a['pred'] + (1 - w)*b['pred'] - a['y']).mean()) for w in WEIGHTS}
        w = min(mae, key=lambda k: (round(mae[k], 6), abs(k - 0.5)))
        out[str(h)] = dict(lgbm_weight=w, validation_mae=mae[w], curve=mae)
    return out


def ensemble(split, model, h):
    if model == 'blend':
        w = (json.loads(SELECTION2.read_text())['blend'] if SELECTION2.exists() else blend_weights())[str(h)]['lgbm_weight']
        a, b = ensemble(split, 'lgbm', h), ensemble(split, 'attn', h)
        assert np.array_equal(a['t'], b['t']) and np.array_equal(a['s'], b['s'])
        a['seed_preds'] = [w*p + (1 - w)*q for p, q in zip(a['seed_preds'], b['seed_preds'])]
        a['pred'] = w*a['pred'] + (1 - w)*b['pred']
        return a
    if model == 'v1':
        files = [V1/f'{tag(split)}_predictions'/'graph'/f'h{h}_seed{s}_original.npz' for s in SEEDS]
    else:
        files = [V2/f'{tag(split)}_predictions'/model/f'h{h}_seed{s}.npz' for s in SEEDS]
    zs = [np.load(f) for f in files]
    t, s, y = zs[0]['time_index'], zs[0]['station_index'], zs[0]['truth']
    for z in zs[1:]:
        assert np.array_equal(z['time_index'], t) and np.array_equal(z['station_index'], s)
    return dict(t=t, s=s, y=y, pred=np.mean([z['pred'] for z in zs], 0), seed_preds=[z['pred'] for z in zs])


def ridge(split, h, t, s):
    z = np.load(V1/'baselines'/f'{tag(split)}_h{h}.npz')
    assert np.array_equal(z['time_index'], t) and np.array_equal(z['station_index'], s), 'ridge pairs differ'
    return z['ridge']


def analyze(split):
    if split == 'test' and not SELECTION2.exists():
        sys.exit('post-test 2024 is locked until results/protocol_v2/VALIDATION_SELECTION.json is committed')
    names = {'lgbm': 'LightGBM', 'attn': 'attention', 'attn_self': 'attention, self only', 'v1': 'v1 GINEConv-GRU',
             'blend': 'blend (LightGBM + attention)'}
    pairs = ({'blend_vs_v1 (primary)': ('blend', 'v1')} if BLEND else {}) | {'lgbm_vs_v1': ('lgbm', 'v1'), 'attn_vs_v1': ('attn', 'v1'), 'attn_vs_attn_self': ('attn', 'attn_self'),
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
    for a in (('blend',) if BLEND else ()) + ('lgbm', 'attn', 'v1'):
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
    title = {('v1', 'test'): 'POST-TEST 2024', ('v1', 'validation'): '2023 validation',
           ('v3', 'test'): '2025 test, scored once', ('v3', 'validation'): '2024 validation'}[(PROTOCOL, split)]
    if WEATHER:
        tag_text = {'ifs_stitched': 'latest IFS forecast run', 'ifs_day1': "previous day's IFS forecast"}[WEATHER]
        title = f'2025, frozen models, weather inputs = {tag_text} instead of ERA5'
    stem = f'analysis_{split}' if PROTOCOL == 'v1' else f'comparisons_{tag(split)}'  # v3: analyze.py owns analysis_*
    (RUNS2/f'{stem}.json').write_text(json.dumps(out, indent=2) + '\n')
    lines = [f"# London protocol {'v2' if PROTOCOL == 'v1' else PROTOCOL} comparisons ({title})", '',
             'Differences are A minus B in MAE (µg/m³) on identical pairs, 5-seed ensembles; negative means A is better. '
             '95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.', '']
    if split == 'validation':
        lines += ['Validation also chose every model\'s settings and stopping point, so these numbers are optimistic for all models '
                  'and decide only which candidates go forward.', '']
    elif PROTOCOL == 'v1':
        lines += ['**Post-test:** these candidates were designed after 2024 was scored once under protocol v1. '
                  'Treat these as supporting evidence; the clean check is 2025.', '']
    for fam, rs in out.items():
        lines += [f'## {fam}', '', '| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |', '|---|---|---|---|---|---|---|---|---|']
        for r in rs:
            lines.append(f"| {r['horizon']} | {r['a']} | {r['b']} | {r['mae_a']:.3f} | {r['mae_b']:.3f} | {r['diff_mae']:+.3f} | "
                         f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.4f} | {r['result']} |")
        lines.append('')
    (RUNS2/f'{stem}.md').write_text('\n'.join(lines))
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
    extra = {}
    if BLEND:  # v3: one selection file for every model (GINEConv-GRU stages, baselines, LightGBM, attention, blend)
        import write_selection
        extra = write_selection.build() | dict(blend=blend_weights(),
                                               scored_stations=json.loads((V1/f'london_{PROTOCOL}_fit.json').read_text())['scored_stations'])
    sel = extra | dict(protocol='docs/LONDON_PROTOCOL_V2.md' if not BLEND else f'docs/LONDON_PROTOCOL_{PROTOCOL.upper()}.md',
               status='post-test (2024 already scored once under protocol v1)' if not BLEND else 'pre-test: no 2025 value read before this file',
               written_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'), git_head=head,
               array_sha256=json.loads((V1/f'london_{PROTOCOL}_fit.json').read_text())['arrays_sha256'],
               lgbm=lgbm, attention=attn, comparisons=['lgbm vs v1', 'attn vs v1', 'attn vs attn_self', 'lgbm vs attn',
                                                      'each vs ridge'])
    print(json.dumps(sel, indent=2))
    if write:
        if SELECTION2.exists():
            sys.exit(f'{SELECTION2} already exists; selection is written once')
        SELECTION2.write_text(json.dumps(sel, indent=2) + '\n'); print('wrote', SELECTION2)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('step', choices=['predict', 'select', 'analyze'])
    ap.add_argument('--split', choices=['validation', 'test'], default='validation'); ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    {'predict': lambda: predict(a.split), 'select': lambda: select(a.write), 'analyze': lambda: analyze(a.split)}[a.step]()
