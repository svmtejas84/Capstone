#!/usr/bin/env python3
"""Score the Bengaluru terrain variants against the V5 final model (lag24) on validation and test.

Validation is the selection evidence. The Bengaluru test period was exposed in earlier
rounds, so every test number here is exploratory, as in V5. Ensembles of 5 seeds on
identical station-hours; paired MAE differences with 7-day block bootstrap CIs and
sign-flip p, Holm within each family (london/model/analyze.py).
Run from bangalore/:  PYTHONPATH=.:../london/model python final_blr_results/terrain_v6/compare.py
Writes final_blr_results/terrain_v6/TERRAIN_RESULTS.{md,json}.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import train_terrain as tt  # noqa: E402  (patches the V5 context; must come before the V5 import below)
from analyze import holm, label, paired  # noqa: E402
from final_blr_results.controlled_validation_v3.scripts.train_controls import HORIZONS, SEEDS  # noqa: E402

V5 = HERE.parent/'controlled_validation_v5'
MODELS = ('lag24',) + tt.VARIANTS
NAMES = {'lag24': 'V5 final (ST-PIGNN + daily lag)', 'lag24_tscaled': 'scaled edges + wind, no terrain',
         'lag24_terrain': '+ SRTM terrain', 'lag24_terrain_shuffled': '+ shuffled terrain'}
FAMILIES = {'real vs shuffled terrain': ('lag24_terrain', 'lag24_terrain_shuffled'),
            'terrain vs no terrain': ('lag24_terrain', 'lag24_tscaled'),
            'scaled edges vs V5 edges': ('lag24_tscaled', 'lag24'),
            'terrain model vs V5 final': ('lag24_terrain', 'lag24')}


def predictions(split, model, h):
    out = HERE/'predictions'/f'{split}_h{h}_{model}.npz'
    if out.exists():
        z = np.load(out); return {k: z[k] for k in z.files}
    ctx = tt.v5.ExperimentalContext(h, 'lag24') if model == 'lag24' else tt.TerrainContext(h, model)
    preds = []
    for seed in SEEDS:
        cell = (V5 if model == 'lag24' else HERE)/'training'/model/f'h{h}_seed{seed}'
        rec = json.loads((cell/'COMPLETE.json').read_text())
        assert hashlib.sha256((cell/'best.pt').read_bytes()).hexdigest() == rec['checkpoint_sha256']
        m = ctx.make('stpignn_lambda0')
        m.load_state_dict(torch.load(cell/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
        r = ctx.evaluate(m, 'stpignn_lambda0', split, collect=True); preds.append(r['pred'])
    res = dict(pred=np.mean(preds, 0), seed_preds=np.stack(preds), truth=r['truth'], time_index=r['time_index'],
               station_index=r['station_index'])
    out.parent.mkdir(parents=True, exist_ok=True); np.savez_compressed(out, **res)
    return res


def main():
    report, md = {}, ['# Bengaluru terrain variants (V5 final model + SRTM terrain)', '',
                      'MAE in µg/m³, 5-seed ensembles on identical station-hours. A − B < 0 means A is better. '
                      'Validation selects; the test period was exposed in earlier rounds, so test rows are exploratory.']
    for split in ('validation', 'test'):
        e = {(m, h): predictions(split, m, h) for m in MODELS for h in HORIZONS}
        md += ['', f'## {split.title()}: MAE', '', '| Model | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---|'*5]
        md += [f'| {NAMES[m]} | ' + ' | '.join(f"{np.abs(e[m, h]['pred'] - e[m, h]['truth']).mean():.3f}" for h in HORIZONS) + ' |' for m in MODELS]
        rep = {}
        for fam, (a, b) in FAMILIES.items():
            rows = []
            for h in HORIZONS:
                A, B = e[a, h], e[b, h]
                assert np.array_equal(A['time_index'], B['time_index']) and np.array_equal(A['station_index'], B['station_index'])
                r = paired(A['time_index'], A['truth'], A['pred'], B['pred'])
                mb = np.mean([np.abs(p - B['truth']).mean() for p in B['seed_preds']])
                r.update(horizon=h, seeds_better=int(sum(np.abs(p - A['truth']).mean() < mb for p in A['seed_preds'])))
                rows.append(r)
            holm(rows)
            for r in rows:
                r['result'] = label(r, r['seeds_better'])
            rep[fam] = rows
            md += ['', f'### {split.title()}: {fam} ({NAMES[a]} − {NAMES[b]})', '',
                   '| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |', '|---|---|---|---|---|---|']
            md += [f"| {r['horizon']} h | {r['diff_mae']:+.3f} | [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.3f} | "
                   f"{r['seeds_better']}/5 | {r['result']} |" for r in rows]
        report[split] = rep
    (HERE/'TERRAIN_RESULTS.json').write_text(json.dumps(report, indent=1, default=float) + '\n')
    (HERE/'TERRAIN_RESULTS.md').write_text('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
