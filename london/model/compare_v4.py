#!/usr/bin/env python3
"""Protocol-v4 predictions, frozen selection and comparisons (docs/PROTOCOL_V4.md). Works for both cities
(LONDON_PROTOCOL=v4 or v4_blr).

  python london/model/compare_v4.py predict --split validation   # 5-seed predictions of every neural model
  python london/model/compare_v4.py select [--write]              # validation table; --write freezes the selection
  python london/model/compare_v4.py predict --split test          # needs the committed selection (the 2026 unlock)
  python london/model/compare_v4.py analyze --split validation|test

Models: ST-PIGNN v2 (and its local-only control), v1 ST-PIGNN + daily lag, attention, LightGBM, the LightGBM +
attention blend, DCRNN, Graph WaveNet and ridge. The primary claim compares v2 with the best baseline per horizon,
where "best" is the lowest 2025-validation MAE of the 5-seed ensemble among all non-v2 models (fixed in the
selection file before 2026 is read). Statistics: analyze.paired (7-day block bootstrap CI, sign-flip p), Holm over
the 5 horizons, and "A better" needs CI < 0, Holm p < 0.05 and all 5 v2 seeds beating the baseline ensemble.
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
from attention import AttentionContext  # noqa: E402
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS, SELECTION, LondonContext  # noqa: E402
from st_baselines import STBaselineContext  # noqa: E402
from stpignn_v2 import V2Context  # noqa: E402

assert PROTOCOL.startswith('v4')
WEIGHTS = [round(0.1*i, 1) for i in range(11)]
NAMES = {'v2': 'ST-PIGNN v2', 'v2_local': 'ST-PIGNN v2, local graph only', 'v1': 'ST-PIGNN v1 + daily lag',
         'attn': 'attention', 'lgbm': 'LightGBM', 'blend': 'LightGBM + attention blend', 'dcrnn': 'DCRNN',
         'gwnet': 'Graph WaveNet', 'ridge': 'ridge', 'hv2': 'hybrid ST-PIGNN v2 (on LightGBM)',
         'hv2_local': 'hybrid v2, local graph only', 'hattn': 'hybrid attention (on LightGBM)'}
BASELINES = ['v1', 'attn', 'lgbm', 'blend', 'dcrnn', 'gwnet', 'ridge']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _json(p):
    return json.loads(Path(p).read_text())


def cells(model, h):
    """(context factory, [5 cell dirs]) for a neural model at horizon h, from the stage selection files."""
    if model in ('v2', 'v2_local'):
        sel = _json(RUNS/'v2_grid_selection.json')['selected'][str(h)]
        lb, lr, lam = sel['lookback'], sel['learning_rate'], sel['lam']
        from train_v4 import TRAIN, cell_name
        local = model == 'v2_local'
        dirs = [TRAIN/('local' if local else ('grid' if s == 11 else 'seeds'))/cell_name(h, lb, lr, lam, s, local) for s in SEEDS]
        return (lambda: V2Context(h, lb, use_attention=not local)), dirs
    if model == 'v1':
        return (lambda: LondonContext(h, 'lag24')), [DATA/'training'/'lag'/f'h{h}_seed{s}_lag24' for s in SEEDS]
    if model == 'attn':
        from train_v2 import TRAIN2, cell_name, chosen
        c = chosen()[h]; lb, lr = c['lookback'], c['learning_rate']
        return (lambda: AttentionContext(h, lb)), [TRAIN2/('grid' if s == 11 else 'seeds')/cell_name(h, lb, lr, s) for s in SEEDS]
    if model in ('hv2', 'hv2_local', 'hattn'):
        from hybrid import HybridContext, cell_dir, chosen as hchosen
        c = hchosen()[h]; lr, dim = c['learning_rate'], c['dim']
        return (lambda: HybridContext(h, model, dim)), [cell_dir(model, h, lr, dim, s) for s in SEEDS]
    if model in ('dcrnn', 'gwnet'):
        lr = _json(RUNS/'st_baselines_grid_selection.json')['selected'][model][str(h)]
        T = DATA/'training_st'
        return (lambda: STBaselineContext(h, model)), [T/('grid' if s == 11 else 'seeds')/f'{model}_h{h}_lr{lr:g}_seed{s}' for s in SEEDS]
    raise ValueError(model)


NEURAL = ['v2', 'v2_local', 'v1', 'attn', 'dcrnn', 'gwnet'] + (['hv2', 'hv2_local', 'hattn'] if (RUNS/'hybrid_grid_selection.json').exists() else [])
CANDIDATES = [m for m in ('hv2', 'hv2_local', 'hattn', 'v2', 'v2_local') if m in NEURAL]
ALL = CANDIDATES + ['v1', 'attn', 'lgbm', 'dcrnn', 'gwnet']


def pred_file(split, model, h, seed):
    return DATA/f'{split}_predictions'/('lgbm' if model == 'lgbm' else f'v4_{model}')/f'h{h}_seed{seed}.npz'


def predict(split, models):
    if split == 'test' and not SELECTION.exists():
        sys.exit(f'2026 is locked until {SELECTION} is committed')
    if split == 'test' and any(m.startswith('h') for m in models):
        assert all(pred_file('test', 'lgbm', h, s).exists() for h in HORIZONS for s in SEEDS), 'run lgbm.py --split test first'
    frozen = _json(SELECTION) if split == 'test' else None
    for model in models:
        for h in HORIZONS:
            make, dirs = cells(model, h); ctx = None
            for seed, d in zip(SEEDS, dirs):
                out = pred_file(split, model, h, seed)
                if out.exists():
                    continue
                rec = _json(d/'COMPLETE.json'); ck = sha(d/'best.pt')
                assert ck == rec['checkpoint_sha256'], d
                if frozen:
                    assert frozen['checkpoints'][str(d.relative_to(DATA))] == ck, f'{d} differs from the frozen selection'
                ctx = ctx or make()
                assert rec['array_sha256'] == ctx.array_sha256
                m = ctx.make(); m.load_state_dict(torch.load(d/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
                r = ctx.evaluate(m, split, collect=True)
                out.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(out, pred=r['pred'], truth=r['truth'], time_index=r['time_index'], station_index=r['station_index'])
                print(json.dumps(dict(split=split, model=model, h=h, seed=seed, mae=r['mae'])), flush=True)
            del ctx; torch.cuda.empty_cache()


def _load(split, model, h):
    zs = [np.load(pred_file(split, model, h, s)) for s in SEEDS]
    t, s_, y = zs[0]['time_index'], zs[0]['station_index'], zs[0]['truth']
    for z in zs[1:]:
        assert np.array_equal(z['time_index'], t) and np.array_equal(z['station_index'], s_)
    return dict(t=t, s=s_, y=y, seed_preds=[z['pred'] for z in zs])


def common(split, h, models):
    """Ensembles of all models on the (hour, station) pairs every model scores; ridge from baselines.py."""
    raw = {m: _load(split, m, h) for m in models if m not in ('blend', 'ridge')}
    rz = np.load(DATA/'baselines'/f'{split}_h{h}.npz')
    raw['ridge'] = dict(t=rz['time_index'], s=rz['station_index'], y=rz['truth'], seed_preds=[rz['ridge']]*len(SEEDS))
    key = lambda e: e['t'].astype(np.int64)*10000 + e['s']
    keys = None
    for e in raw.values():
        keys = key(e) if keys is None else np.intersect1d(keys, key(e))
    out, sizes = {}, {}
    for m, e in raw.items():
        k = key(e); sizes[m] = len(k); idx = np.searchsorted(k, keys) if np.all(np.diff(k) > 0) else None
        if idx is None:
            order = np.argsort(k); idx = order[np.searchsorted(k[order], keys)]
        sp = [p[idx] for p in e['seed_preds']]
        out[m] = dict(t=e['t'][idx], s=e['s'][idx], y=e['y'][idx], seed_preds=sp, pred=np.mean(sp, 0))
    ref = next(iter(out.values()))
    for e in out.values():
        assert np.array_equal(e['t'], ref['t']) and np.allclose(e['y'], ref['y'], atol=1e-3)
    return out, dict(common_pairs=int(len(keys)), pairs_per_model=sizes)


def blend(e, w):
    a, b = e['lgbm'], e['attn']
    sp = [w*p + (1 - w)*q for p, q in zip(a['seed_preds'], b['seed_preds'])]
    return dict(t=a['t'], s=a['s'], y=a['y'], seed_preds=sp, pred=np.mean(sp, 0))


def mae(e):
    return float(np.abs(e['pred'] - e['y']).mean())


def table(split, weights=None):
    rows = {}
    for h in HORIZONS:
        e, info = common(split, h, ALL)
        if weights is None:
            curve = {w: mae(blend(e, w)) for w in WEIGHTS}
            w = min(curve, key=lambda k: (round(curve[k], 6), abs(k - 0.5)))
        else:
            w = weights[str(h)]
        e['blend'] = blend(e, w)
        maes = {m: mae(v) for m, v in e.items()}
        best = min(BASELINES, key=lambda m: (round(maes[m], 6), BASELINES.index(m)))
        rows[h] = dict(mae=maes, blend_lgbm_weight=w, best_baseline=best, **info)
    return rows


def select(write):
    rows = table('validation')
    print('| Model | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |')
    for m in CANDIDATES + BASELINES:
        print(f'| {NAMES[m]} | ' + ' | '.join(f"{rows[h]['mae'][m]:.3f}" for h in HORIZONS) + ' |')
    print('best baseline:', {h: rows[h]['best_baseline'] for h in HORIZONS})
    if not write:
        return
    if SELECTION.exists():
        sys.exit(f'{SELECTION} exists: the selection is frozen')
    ck = {}
    for m in NEURAL:
        for h in HORIZONS:
            for d in cells(m, h)[1]:
                ck[str(d.relative_to(DATA))] = sha(d/'best.pt')
    for h in HORIZONS:
        for s in SEEDS:
            f = DATA/'lgbm'/f'h{h}_seed{s}.txt'
            ck[str(f.relative_to(DATA))] = sha(f)
    sel = dict(protocol='docs/PROTOCOL_V4.md', written_utc=datetime.now(timezone.utc).isoformat(),
               git_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
               note='Every choice below uses training and validation data only. No test-period value was read before this file.',
               array_sha256=LondonContext(1).array_sha256,
               v2=_json(RUNS/'v2_grid_selection.json')['selected'],
               hybrid=_json(RUNS/'hybrid_grid_selection.json')['selected'] if 'hv2' in NEURAL else None,
               primary_candidate='hv2' if 'hv2' in NEURAL else 'v2', blend={str(h): dict(lgbm_weight=rows[h]['blend_lgbm_weight'])
                                                                           for h in HORIZONS},
               best_baseline={str(h): rows[h]['best_baseline'] for h in HORIZONS},
               validation_mae={str(h): rows[h]['mae'] for h in HORIZONS}, checkpoints=ck)
    SELECTION.write_text(json.dumps(sel, indent=1) + '\n')
    print('wrote', SELECTION)


def analyze(split):
    if split == 'test' and not SELECTION.exists():
        sys.exit('2026 is locked')
    sel = _json(SELECTION) if SELECTION.exists() else None
    rows = table(split, {k: v['lgbm_weight'] for k, v in sel['blend'].items()} if sel else None)
    best = {h: (sel['best_baseline'][str(h)] if sel else rows[h]['best_baseline']) for h in HORIZONS}
    P = 'hv2' if 'hv2' in NEURAL else 'v2'
    fams = {f'{NAMES[P]} vs best baseline (primary)': (P, None)}
    if P == 'hv2':
        fams |= {'ST-PIGNN v2 alone vs best baseline (pre-registered claim)': ('v2', None),
                 'hybrid v2 vs hybrid local-only control': ('hv2', 'hv2_local'), 'hybrid v2 vs hybrid attention control': ('hv2', 'hattn')}
    fams |= {f'{NAMES[P]} vs {NAMES[b]}': (P, b) for b in BASELINES} | {'v2 alone vs local-only control': ('v2', 'v2_local')}
    if P == 'hv2':  # pre-registered secondary: v2 alone against each baseline
        fams |= {f'ST-PIGNN v2 alone vs {NAMES[b]}': ('v2', b) for b in BASELINES}
    out = {}
    es = {}
    for h in HORIZONS:
        es[h], _ = common(split, h, ALL); es[h]['blend'] = blend(es[h], rows[h]['blend_lgbm_weight'])
    for fam, (a, b) in fams.items():
        res = []
        for h in HORIZONS:
            e = es[h]
            bb = b or best[h]; A, B = e[a], e[bb]
            r = paired(A['t'], A['y'], A['pred'], B['pred'])
            mb = mae(B)
            r.update(horizon=h, a=NAMES[a], b=NAMES[bb], seeds_better=int(sum(np.abs(p - A['y']).mean() < mb for p in A['seed_preds'])))
            res.append(r)
        holm(res)
        for r in res:
            r['result'] = label(r, r['seeds_better'])
        out[fam] = res
    city = 'Bengaluru' if PROTOCOL == 'v4_blr' else 'London'
    title = {'validation': 'validation (selection data)', 'test': 'TEST, scored once'}[split]
    md = [f'# Protocol v4, {city}: {title}', '', 'MAE in µg/m³, 5-seed ensembles on the station-hours every model scores. '
          'A − B < 0 means model A (named in each section) is better. CI: 7-day block bootstrap; p: sign-flip, Holm over the 5 horizons. '
          '"A better" needs CI < 0, Holm p < 0.05 and 5/5 seeds of A better than the B ensemble.', '',
          '## MAE by model', '', '| Model | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---|'*len(HORIZONS)]
    for m in CANDIDATES + BASELINES:
        md.append(f'| {NAMES[m]} | ' + ' | '.join(f"{rows[h]['mae'][m]:.3f}" for h in HORIZONS) + ' |')
    md += ['', f"Pairs per horizon: {', '.join(str(rows[h]['common_pairs']) for h in HORIZONS)}."]
    for fam, res in out.items():
        md += ['', f'## {fam}', '', '| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |', '|---|---|---|---|---|---|---|']
        md += [f"| {r['horizon']} h | {r['b']} | {r['diff_mae']:+.3f} | [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.3f} | "
               f"{r['seeds_better']}/5 | {r['result']} |" for r in res]
    (RUNS/f'v4_{split}.json').write_text(json.dumps(dict(table={str(h): v for h, v in rows.items()}, families=out), indent=1, default=float) + '\n')
    (RUNS/f'v4_{split}.md').write_text('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['predict', 'select', 'analyze'])
    ap.add_argument('--split', choices=['validation', 'test'], default='validation'); ap.add_argument('--write', action='store_true')
    ap.add_argument('--models', default=','.join(NEURAL))
    a = ap.parse_args()
    {'predict': lambda: predict(a.split, a.models.split(',')), 'select': lambda: select(a.write), 'analyze': lambda: analyze(a.split)}[a.cmd]()
