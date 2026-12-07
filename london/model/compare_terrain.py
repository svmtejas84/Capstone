#!/usr/bin/env python3
"""Predictions and paired comparisons for the terrain variants (London protocol v3).

  python london/model/compare_terrain.py predict --split validation|test
  python london/model/compare_terrain.py analyze --split validation|test

Every comparison is A minus B in MAE (µg/m³) on identical (hour, station) pairs, 5-seed
ensembles, 7-day block bootstrap CI and sign-flip p with Holm inside each family
(analyze.py). The terrain blend weight is chosen on 2024 validation only. 2025 was
scored once before the terrain variants existed, so every 2025 table is POST-TEST.
Writes results/protocol_v3/terrain_<split>.{json,md}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import holm, label, paired  # noqa: E402
from context import DATA, HORIZONS, RUNS, SEEDS, SELECTION  # noqa: E402
from terrain_models import TERRAIN_VARIANTS, AttentionTerrainContext, LondonTerrainContext  # noqa: E402
from train_terrain import ATTN_VARIANTS, cell  # noqa: E402
from train_v2 import chosen  # noqa: E402

WEIGHTS = [round(0.1*i, 1) for i in range(11)]
BLEND_FILE = RUNS/'terrain_blend.json'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def predict(split, kinds=('gnn', 'attn')):
    if split == 'test' and not SELECTION.exists():
        sys.exit('test locked')
    sel = chosen()
    for kind, variants in (('gnn', TERRAIN_VARIANTS), ('attn', ATTN_VARIANTS)):
        if kind not in kinds:
            continue
        for h in HORIZONS:
            for v in variants:
                ctx = None
                for seed in SEEDS:
                    out = DATA/f'{split}_predictions'/f'terrain_{kind}'/f'h{h}_{v}_seed{seed}.npz'
                    if out.exists():
                        continue
                    c = cell(kind, h, v, seed); rec = json.loads((c/'COMPLETE.json').read_text())
                    assert sha(c/'best.pt') == rec['checkpoint_sha256']
                    ctx = ctx or (LondonTerrainContext(h, v) if kind == 'gnn' else AttentionTerrainContext(h, sel[h]['lookback'], v))
                    assert rec['array_sha256'] == ctx.array_sha256
                    model = ctx.make(); model.load_state_dict(torch.load(c/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
                    r = ctx.evaluate(model, split, collect=True)
                    out.parent.mkdir(parents=True, exist_ok=True)
                    np.savez_compressed(out, pred=r['pred'], truth=r['truth'], time_index=r['time_index'], station_index=r['station_index'])
                    print(json.dumps(dict(split=split, kind=kind, h=h, variant=v, seed=seed, mae=r['mae'])), flush=True)


def files(split, model, h):
    P = DATA/f'{split}_predictions'
    if model == 'gnn_original':
        return [P/'graph'/f'h{h}_seed{s}_original.npz' for s in SEEDS]
    if model in ('attn', 'lgbm'):
        return [P/model/f'h{h}_seed{s}.npz' for s in SEEDS]
    kind, v = model.split(':')
    if kind == 'lgbm':
        return [P/f'lgbm_terrain_{v}'/f'h{h}_seed{s}.npz' for s in SEEDS]
    return [P/f'terrain_{kind}'/f'h{h}_{v}_seed{s}.npz' for s in SEEDS]


def ensemble(split, model, h):
    if model.startswith('blend'):
        a, b = ('lgbm:terrain', 'attn:terrain') if model == 'blend_terrain' else ('lgbm', 'attn')
        w = (blend_weights() if model == 'blend_terrain' else
             json.loads(SELECTION.read_text())['blend'])[str(h)]['lgbm_weight']
        ea, eb = ensemble(split, a, h), ensemble(split, b, h)
        assert np.array_equal(ea['t'], eb['t']) and np.array_equal(ea['s'], eb['s'])
        ea['seed_preds'] = [w*p + (1 - w)*q for p, q in zip(ea['seed_preds'], eb['seed_preds'])]
        ea['pred'] = w*ea['pred'] + (1 - w)*eb['pred']
        return ea
    zs = [np.load(f) for f in files(split, model, h)]
    t, s = zs[0]['time_index'], zs[0]['station_index']
    for z in zs[1:]:
        assert np.array_equal(z['time_index'], t) and np.array_equal(z['station_index'], s)
    return dict(t=t, s=s, y=zs[0]['truth'], pred=np.mean([z['pred'] for z in zs], 0), seed_preds=[z['pred'] for z in zs])


def blend_weights():
    if BLEND_FILE.exists():
        return json.loads(BLEND_FILE.read_text())
    out = {}
    for h in HORIZONS:
        a, b = ensemble('validation', 'lgbm:terrain', h), ensemble('validation', 'attn:terrain', h)
        mae = {w: float(np.abs(w*a['pred'] + (1 - w)*b['pred'] - a['y']).mean()) for w in WEIGHTS}
        w = min(mae, key=lambda k: (round(mae[k], 6), abs(k - 0.5)))
        out[str(h)] = dict(lgbm_weight=w, validation_mae=mae[w], curve=mae)
    BLEND_FILE.write_text(json.dumps(out, indent=1) + '\n')
    return out


NAMES = {'gnn_original': 'ST-PIGNN (v3, raw-metre edges)', 'gnn:tscaled': 'ST-PIGNN, scaled edges + wind, no terrain',
         'gnn:terrain': 'ST-PIGNN + terrain', 'gnn:terrain_shuffled': 'ST-PIGNN + shuffled terrain',
         'attn': 'attention (v3)', 'attn:terrain': 'attention + terrain bias', 'attn:terrain_shuffled': 'attention + shuffled terrain',
         'lgbm': 'LightGBM (v3)', 'lgbm:tscaled': 'LightGBM + upwind PM2.5', 'lgbm:terrain': 'LightGBM + upwind terrain',
         'lgbm:terrain_shuffled': 'LightGBM + shuffled terrain', 'blend': 'v3 blend', 'blend_terrain': 'terrain blend'}
FAMILIES = {
    'gnn: real vs shuffled terrain': ('gnn:terrain', 'gnn:terrain_shuffled'),
    'gnn: terrain vs no terrain': ('gnn:terrain', 'gnn:tscaled'),
    'gnn: scaled edges vs v3 edges': ('gnn:tscaled', 'gnn_original'),
    'gnn: terrain model vs v3 model': ('gnn:terrain', 'gnn_original'),
    'attention: real vs shuffled terrain': ('attn:terrain', 'attn:terrain_shuffled'),
    'attention: terrain vs v3': ('attn:terrain', 'attn'),
    'lgbm: real vs shuffled terrain': ('lgbm:terrain', 'lgbm:terrain_shuffled'),
    'lgbm: terrain vs upwind only': ('lgbm:terrain', 'lgbm:tscaled'),
    'lgbm: upwind only vs v3': ('lgbm:tscaled', 'lgbm'),
    'blend: terrain blend vs v3 blend': ('blend_terrain', 'blend'),
}


def analyze(split):
    out = {}; maes = {}
    for fam, (a, b) in FAMILIES.items():
        rows = []
        for h in HORIZONS:
            ea, eb = ensemble(split, a, h), ensemble(split, b, h)
            assert np.array_equal(ea['t'], eb['t']) and np.array_equal(ea['s'], eb['s'])
            r = paired(ea['t'], ea['y'], ea['pred'], eb['pred'])
            mb = [np.abs(p - eb['y']).mean() for p in eb['seed_preds']]
            r.update(horizon=h, a=NAMES[a], b=NAMES[b],
                     seeds_better=int(sum(np.abs(p - ea['y']).mean() < np.mean(mb) for p in ea['seed_preds'])))
            rows.append(r); maes.setdefault(a, {})[h] = r['mae_a']; maes.setdefault(b, {})[h] = r['mae_b']
        holm(rows)
        for r in rows:
            r['result'] = label(r, r['seeds_better'])
        out[fam] = rows
    title = 'POST-TEST 2025 (exploratory: 2025 was scored once before these variants existed)' if split == 'test' else '2024 validation'
    md = [f'# London terrain variants: {title}', '',
          'MAE in µg/m³ (5-seed ensembles, identical station-hours). Differences are A − B; negative means A is better. '
          'CI: 7-day block bootstrap; p: sign-flip, Holm within each family of 5 horizons. '
          '"A better" needs CI below 0, Holm p < 0.05 and 5/5 seeds better.', '', '## MAE by model', '',
          '| Model | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---|'*len(HORIZONS)]
    for m in NAMES:
        if m in maes:
            md.append(f'| {NAMES[m]} | ' + ' | '.join(f'{maes[m][h]:.3f}' for h in HORIZONS) + ' |')
    for fam, rows in out.items():
        md += ['', f'## {fam}', '', '| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |', '|---|---|---|---|---|---|']
        md += [f"| {r['horizon']} h | {r['diff_mae']:+.3f} | [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.3f} | "
               f"{r['seeds_better']}/5 | {r['result']} |" for r in rows]
    if split == 'validation':
        md += ['', '## Terrain blend weights (chosen on 2024)', '', '| Horizon | LightGBM weight | Validation MAE |', '|---|---|---|']
        md += [f"| {h} h | {v['lgbm_weight']} | {v['validation_mae']:.3f} |" for h, v in ((h, blend_weights()[str(h)]) for h in HORIZONS)]
    (RUNS/f'terrain_{split}.json').write_text(json.dumps(dict(mae=maes, families=out), indent=1, default=float) + '\n')
    (RUNS/f'terrain_{split}.md').write_text('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['predict', 'analyze']); ap.add_argument('--split', choices=['validation', 'test'], required=True)
    ap.add_argument('--kind', choices=['gnn', 'attn'])
    a = ap.parse_args()
    predict(a.split, (a.kind,) if a.kind else ('gnn', 'attn')) if a.cmd == 'predict' else analyze(a.split)
