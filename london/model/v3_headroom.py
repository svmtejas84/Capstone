#!/usr/bin/env python3
"""Is there room for ST-PIGNN v3? A development check on validation predictions that already exist (no training).

v3 would fuse a graph expert (the v2 family) with a tree expert (LightGBM + departure features). Before building it, this
script asks how much a fusion of the frozen models could gain, and whether the graph expert earns its place in it:

  static   one convex weight per horizon
  gated    the weight depends on the situation (how far the experts disagree, the forecast level, hour of day)

Weights are cross-fitted: validation is cut into 8 contiguous blocks, each scored with weights fitted on the other 7
(48 h purged at the edges). Partners for the tree expert: v2, attention (no transport), the departure network, v2 without
the embedding (Bengaluru), and v2 that sees no other station (London, 1 to 6 h). Every number is development evidence:
the frozen models were tuned on the same validation period. The 2026 test and everything after it are never read.

  LONDON_PROTOCOL=v4|v4_blr PYTHONPATH=london/.deps:bangalore python london/model/v3_headroom.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import holm, paired  # noqa: E402
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from train import atomic_json  # noqa: E402

assert PROTOCOL in ('v4', 'v4_blr')
PRED = DATA/'validation_predictions'
TREE, RAW_TREE = 'v4_lgbmdep', 'lgbm'
PARTNERS = {'v2': 'v4_v2', 'attention': 'v4_attn', 'departure_net': 'v4_dep_full', 'v2_no_embedding': 'v4_v2fix',
            'v2_self_only': 'stage0_self_only'}
FOLDS, PURGE_H = 8, 48
GRID = np.linspace(0, 1, 21)


def load(folder, h):
    files = [PRED/folder/f'h{h}_seed{s}.npz' for s in SEEDS]
    if not all(f.exists() for f in files):
        return None
    zs = [np.load(f) for f in files]
    key = zs[0]['time_index'].astype(np.int64)*10000 + zs[0]['station_index']
    for z in zs[1:]:
        assert np.array_equal(z['time_index'].astype(np.int64)*10000 + z['station_index'], key)
    o = np.argsort(key)
    return dict(key=key[o], y=zs[0]['truth'][o].astype(np.float64), p=np.stack([z['pred'][o] for z in zs]).astype(np.float64))


def folds(t):
    edges = np.linspace(t.min(), t.max() + 1, FOLDS + 1)
    for a, b in zip(edges[:-1], edges[1:]):
        held = (t >= a) & (t < b)
        yield held, (t < a - PURGE_H) | (t >= b + PURGE_H)


def static_fusion(tree, other, y, t):
    """Cross-fitted convex weight; the weight is chosen on the 5-seed ensembles and applied to every seed."""
    out, weights = np.empty_like(tree), []
    a, b = tree.mean(0), other.mean(0)
    for held, fit in folds(t):
        w = GRID[np.argmin([np.abs(g*a[fit] + (1 - g)*b[fit] - y[fit]).mean() for g in GRID])]
        out[:, held] = w*tree[:, held] + (1 - w)*other[:, held]; weights.append(float(w))
    return out, weights


def gated_fusion(tree, other, y, t):
    """Cross-fitted w = sigmoid(linear in situation features), minimising MAE."""
    def feats(a, b):
        la, lb = np.log1p(np.clip(a, 0, None)), np.log1p(np.clip(b, 0, None)); d = la - lb; ang = 2*np.pi*(t % 24)/24
        return np.stack((np.ones_like(d), d, np.abs(d), (la + lb)/2 - 2, np.sin(ang), np.cos(ang)), -1)
    out = np.empty_like(tree); a, b = tree.mean(0), other.mean(0); F = feats(a, b)
    T = lambda v: torch.as_tensor(v, dtype=torch.float64)
    for held, fit in folds(t):
        w = torch.zeros(F.shape[1], dtype=torch.float64, requires_grad=True)
        X, A, B, Y = T(F[fit]), T(a[fit]), T(b[fit]), T(y[fit])
        opt = torch.optim.LBFGS([w], max_iter=200, line_search_fn='strong_wolfe')

        def closure():
            opt.zero_grad(); g = torch.sigmoid(X @ w)
            loss = (g*A + (1 - g)*B - Y).abs().mean() + 1e-4*w[1:].square().sum(); loss.backward(); return loss
        opt.step(closure); w = w.detach().numpy()
        for k in range(len(tree)):
            g = 1/(1 + np.exp(-(feats(tree[k], other[k])[held] @ w))); out[k, held] = g*tree[k, held] + (1 - g)*other[k, held]
    return out


def contrast(t, y, a, b, h):
    r = paired(t, y, a.mean(0), b.mean(0)); err = lambda p: np.abs(p - y).mean()
    r.update(horizon=h, gain=-r['diff_mae']/r['mae_b'], matched_seeds_better=int(sum(err(p) < err(q) for p, q in zip(a, b))))
    return r


def main():
    table, weights, tests = {}, {}, {}
    for h in HORIZONS:
        raw = {'tree': load(TREE, h), 'lightgbm': load(RAW_TREE, h)} | {k: load(v, h) for k, v in PARTNERS.items()}
        raw = {k: v for k, v in raw.items() if v is not None}
        keys = None
        for e in raw.values():
            keys = e['key'] if keys is None else np.intersect1d(keys, e['key'], assume_unique=True)
        P = {k: e['p'][:, np.searchsorted(e['key'], keys)] for k, e in raw.items()}
        y = raw['tree']['y'][np.searchsorted(raw['tree']['key'], keys)]; t = (keys//10000).astype(np.int64)
        for k in [k for k in P if k not in ('tree', 'lightgbm')]:
            P[f'static: tree + {k}'], weights[f'{k} {h} h'] = static_fusion(P['tree'], P[k], y, t)
            P[f'gated: tree + {k}'] = gated_fusion(P['tree'], P[k], y, t)
        if 'v2' in P:  # is a third expert worth anything?
            P['static: tree + mean(v2, attention)'], _ = static_fusion(P['tree'], (P['v2'] + P['attention'])/2, y, t)
        for k, p in P.items():
            table.setdefault(k, {})[h] = float(np.abs(p.mean(0) - y).mean())
        graph = [k for k in ('v2', 'v2_no_embedding', 'departure_net') if k in P]
        for g in graph:
            for kind in ('static', 'gated'):
                A = f'{kind}: tree + {g}'
                for B in ['tree', f'{kind}: tree + attention', f'{kind}: tree + v2_self_only'] + (['static: tree + ' + g] if kind == 'gated' else []):
                    if B in P:
                        tests.setdefault(f'{A} vs {B}', []).append(contrast(t, y, P[A], P[B], h))
        print('horizon', h, 'pairs', len(keys), flush=True)
    for rows in tests.values():
        holm(rows)
    md = [f'# ST-PIGNN v3 headroom, protocol {PROTOCOL}, validation (development only)', '',
          'MAE (µg/m³) of 5-seed ensembles on common station-hours. Fusion weights are cross-fitted over 8 blocks.', '',
          '| Model | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|' + '---|'*len(HORIZONS)]
    md += [f'| {k} | ' + ' | '.join(f'{v[h]:.3f}' if h in v else '' for h in HORIZONS) + ' |' for k, v in table.items()]
    md += ['', '## Contrasts (A − B; negative = A better)', '', '| A vs B | h | Difference | 95% CI | Holm p | Matched seeds | Gain |', '|---|---|---|---|---|---|---|']
    md += [f"| {k} | {r['horizon']} | {r['diff_mae']:+.4f} | [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] | {r['p_holm']:.4f} | "
           f"{r['matched_seeds_better']}/5 | {100*r['gain']:+.2f}% |" for k, rows in tests.items() for r in rows]
    md += ['', '## Tree weight in each static fusion (8 folds)', ''] + [f'* {k}: {v}' for k, v in weights.items()]
    out = RUNS.parent/'v3'; out.mkdir(parents=True, exist_ok=True)
    atomic_json(out/f'headroom_{PROTOCOL}.json', dict(mae=table, tests=tests, tree_weight=weights))
    (out/f'headroom_{PROTOCOL}.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))


if __name__ == '__main__':
    main()
