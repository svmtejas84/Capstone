#!/usr/bin/env python3
"""Post-hoc scoring of the Bengaluru v2 without station embedding (blr_regularised.py, V2REG_NOEMB=1).

The 2026 test was already scored once with the frozen protocol-v4 models (commit 8f34470). This model was designed and
tuned afterwards on validation only, so its 2026 numbers are post-hoc. Output: results/protocol_v4_blr/v2fix_posthoc.md
  V2REG_NOEMB=1 LONDON_PROTOCOL=v4_blr python london/model/blr_regularised_score.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
assert os.environ.get('V2REG_NOEMB') == '1'
import compare_v4 as c  # noqa: E402
from analyze import holm, label, paired  # noqa: E402
from blr_regularised import RegV2Context, cell_dir, chosen  # noqa: E402
from context import HORIZONS, RUNS, SEEDS  # noqa: E402

c.NAMES['v2fix'] = 'ST-PIGNN v2 without station embedding (post-hoc)'


def predict():
    for split in ('validation', 'test'):
        for h, cfg in chosen().items():
            ctx = None
            for s in SEEDS:
                out = c.pred_file(split, 'v2fix', h, s)
                if out.exists():
                    continue
                d = cell_dir(h, cfg, s); rec = json.loads((d/'COMPLETE.json').read_text())
                ctx = ctx or RegV2Context(h, cfg['dim'], cfg['dropout'])
                m = ctx.make(); m.load_state_dict(torch.load(d/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
                assert c.sha(d/'best.pt') == rec['checkpoint_sha256']
                r = ctx.evaluate(m, split, collect=True); out.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(out, pred=r['pred'], truth=r['truth'], time_index=r['time_index'], station_index=r['station_index'])
                print(split, h, s, round(r['mae'], 3), flush=True)


def report():
    sel = json.loads(c.SELECTION.read_text()); md = []
    models = ['v2fix', 'v2', 'hv2', 'lgbm', 'v1', 'attn', 'dcrnn', 'gwnet']
    for split in ('validation', 'test'):
        es = {}
        for h in HORIZONS:
            es[h], _ = c.common(split, h, models)
            es[h]['blend'] = c.blend(es[h], sel['blend'][str(h)]['lgbm_weight'])
        show = models + ['blend', 'ridge']
        md += ['', f'## {split} MAE (µg/m³, 5-seed ensembles, common pairs)', '', '| Model | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |',
               '|---|' + '---|'*len(HORIZONS)]
        md += [f'| {c.NAMES[m]} | ' + ' | '.join(f'{c.mae(es[h][m]):.3f}' for h in HORIZONS) + ' |' for m in show]
        if split == 'test':
            for b in ['v2', 'lgbm', 'blend', 'v1', 'ridge', 'dcrnn', 'gwnet', 'attn']:
                res = []
                for h in HORIZONS:
                    A, B = es[h]['v2fix'], es[h][b]
                    r = paired(A['t'], A['y'], A['pred'], B['pred']); mb = c.mae(B)
                    r.update(horizon=h, seeds_better=int(sum(np.abs(p - A['y']).mean() < mb for p in A['seed_preds']))); res.append(r)
                holm(res)
                md += ['', f'### v2 without embedding vs {c.NAMES[b]} (2026, post-hoc)', '', '| Horizon | A − B | 95% CI | Holm p | Seeds | Result |', '|---|---|---|---|---|---|']
                md += [f"| {r['horizon']} h | {r['diff_mae']:+.3f} | [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.3f} | {r['seeds_better']}/5 | "
                       f"{label(r, r['seeds_better'])} |" for r in res]
    head = ['# Bengaluru: ST-PIGNN v2 without station embedding (post-hoc)', '',
            'Designed and tuned on validation after the single 2026 scoring of protocol v4, so the 2026 numbers are post-hoc. '
            f"Settings per horizon: {json.dumps({str(k): v for k, v in chosen().items()})}."]
    (RUNS/'v2fix_posthoc.md').write_text('\n'.join(head + md) + '\n'); print('\n'.join(head + md))


if __name__ == '__main__':
    predict(); report()
