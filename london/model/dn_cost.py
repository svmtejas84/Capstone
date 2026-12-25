#!/usr/bin/env python3
"""Compute cost of DN-GBM against LightGBM at one horizon: DN feature time, training time (same threads, seed 11,
frozen settings, early stopping on validation) and prediction time per 1,000 forecasts.
  LONDON_PROTOCOL=v4|v4_blr python london/model/dn_cost.py [--h 6] [--threads 8]   -> results/protocol_<p>/dn_cost.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import RUNS  # noqa: E402
from departure import DepartureContext  # noqa: E402
from lgbm import BASE, MAX_TREES, PATIENCE, Data, residual_target, to_ug  # noqa: E402
from lgbm_departure import dep_features  # noqa: E402
from lgbm_oof import settings  # noqa: E402


def main(h, threads):
    t0 = time.perf_counter(); d = Data(h, splits=('train', 'validation')); t_tab = time.perf_counter() - t0
    t0 = time.perf_counter(); dc = DepartureContext(h, 'full', 32, device='cpu'); t_ctx = time.perf_counter() - t0
    t0 = time.perf_counter(); F = {k: dep_features(dc, *d.pairs[k])[0] for k in ('train', 'validation')}; t_dep = time.perf_counter() - t0
    n_pairs = sum(len(d.pairs[k][0]) for k in ('train', 'validation'))
    params, _ = settings(h); ctx = d.ctx; (tt, st), (tv, sv) = d.pairs['train'], d.pairs['validation']; yv = d.truth['validation']
    out = dict(horizon=h, threads=threads, n_train=len(tt), n_validation=len(tv), tabular_features_s=t_tab, dn_context_s=t_ctx,
               dn_features_s=t_dep, dn_features_us_per_pair=1e6*t_dep/n_pairs)
    for name, X in (('lgbm', d.x), ('dngbm', {k: np.column_stack((d.x[k], F[k])) for k in F})):
        names = d.names + (['dep_mu', 'dep_sigma', 'dep_anchor', 'dep_own_issue', 'dep_upwind_mean', 'dep_upwind_n'] if name == 'dngbm' else [])
        cat = [names.index('station')]
        tr = lgb.Dataset(X['train'], residual_target(ctx, tt, st), feature_name=names, categorical_feature=cat, free_raw_data=False)
        va = lgb.Dataset(X['validation'], residual_target(ctx, tv, sv), reference=tr, categorical_feature=cat)
        feval = lambda p, _: ('mae_ug', float(np.abs(to_ug(ctx, p, tv, sv) - yv).mean()), False)
        t0 = time.perf_counter()
        b = lgb.train(BASE | params | dict(seed=11, metric='None', num_threads=threads), tr, MAX_TREES, valid_sets=[va], feval=feval,
                      callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
        fit = time.perf_counter() - t0
        t0 = time.perf_counter(); b.predict(X['validation'], num_iteration=b.best_iteration, num_threads=1); pr = time.perf_counter() - t0
        out[name] = dict(fit_s=fit, trees=b.best_iteration, predict_ms_per_1000_1thread=1e3*pr/len(tv)*1000, n_features=len(names))
        print(name, out[name], flush=True)
    (RUNS/'dn_cost.json').write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--h', type=int, default=6); ap.add_argument('--threads', type=int, default=8)
    a = ap.parse_args(); main(a.h, a.threads)
