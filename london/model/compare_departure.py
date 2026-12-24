#!/usr/bin/env python3
"""Predictions and paired comparisons for the departure-from-normal model and its controls (post-hoc, both cities).

  LONDON_PROTOCOL=v4|v4_blr python london/model/compare_departure.py --split validation|test
Writes results/protocol_<p>/departure_<split>.md. The test split is post-hoc: protocol v4 already scored 2026 once.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_v4 as c  # noqa: E402
from analyze import holm, label, paired  # noqa: E402
from context import HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from departure import DepartureContext, cell_dir, chosen  # noqa: E402

ARMS = {'dep_full': 'full', 'dep_nograph': 'nograph', 'dep_shufwind': 'shufwind'}
c.NAMES |= {'dep_full': 'departure model (full)', 'dep_nograph': 'departure model, no graph',
            'dep_shufwind': 'departure model, shuffled wind', 'lgbmdep': 'LightGBM + departure features'}


def predict(split):
    for m, arm in ARMS.items():
        for h, cfg in chosen().items():
            ctx = None
            for s in SEEDS:
                out = c.pred_file(split, m, h, s)
                if out.exists():
                    continue
                d = cell_dir(arm, h, cfg, s); rec = json.loads((d/'COMPLETE.json').read_text())
                assert c.sha(d/'best.pt') == rec['checkpoint_sha256']
                ctx = ctx or DepartureContext(h, arm, cfg['dim'])
                net = ctx.make(); net.load_state_dict(torch.load(d/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
                r = ctx.evaluate(net, split, collect=True); out.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(out, pred=r['pred'], truth=r['truth'], time_index=r['time_index'], station_index=r['station_index'])
            del ctx; torch.cuda.empty_cache()


def report(split):
    sel = json.loads(c.SELECTION.read_text())
    models = list(ARMS) + ['lgbmdep', 'v2', 'hv2', 'lgbm', 'v1', 'attn', 'dcrnn', 'gwnet']
    es = {}
    for h in HORIZONS:
        es[h], info = c.common(split, h, models)
        es[h]['blend'] = c.blend(es[h], sel['blend'][str(h)]['lgbm_weight'])
    city = 'Bengaluru' if PROTOCOL == 'v4_blr' else 'London'
    md = [f'# {city}: departure-from-normal model, {split}' + (' (post-hoc: 2026 was already scored once)' if split == 'test' else ''), '',
          f'MAE (µg/m³), 5-seed ensembles, {info["common_pairs"]} common pairs at 24 h. Settings chosen on validation: '
          f'{json.dumps({str(k): v for k, v in chosen().items()})}.', '',
          '| Model | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---|'*len(HORIZONS)]
    md += [f'| {c.NAMES[m]} | ' + ' | '.join(f'{c.mae(es[h][m]):.3f}' for h in HORIZONS) + ' |' for m in models + ['blend', 'ridge']]
    out = {}
    for b in ['dep_nograph', 'dep_shufwind', 'lgbmdep', 'lgbm', 'blend', 'v2', 'hv2', 'v1', 'attn', 'dcrnn', 'gwnet', 'ridge']:
        res = []
        for h in HORIZONS:
            A, B = es[h]['dep_full'], es[h][b]
            r = paired(A['t'], A['y'], A['pred'], B['pred']); mb = c.mae(B)
            r.update(horizon=h, seeds_better=int(sum(np.abs(p - A['y']).mean() < mb for p in A['seed_preds']))); res.append(r)
        holm(res); out[b] = res
        md += ['', f'## departure model vs {c.NAMES[b]}', '', '| Horizon | A − B | 95% CI | Holm p | Seeds | Result |', '|---|---|---|---|---|---|']
        md += [f"| {r['horizon']} h | {r['diff_mae']:+.3f} | [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.3f} | "
               f"{r['seeds_better']}/5 | {label(r, r['seeds_better'])} |" for r in res]
    (RUNS/f'departure_{split}.md').write_text('\n'.join(md) + '\n')
    (RUNS/f'departure_{split}.json').write_text(json.dumps(out, indent=1, default=float) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--split', choices=['validation', 'test'], default='validation')
    a = ap.parse_args(); predict(a.split); report(a.split)
