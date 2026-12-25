#!/usr/bin/env python3
"""Bengaluru forward arrays in the London layout (docs/PROTOCOL_V4_FORWARD.md): protocol v4_blr_fw.

Rows up to 22 Dec 2026 are copied from protocol_v4_blr; later rows are converted from data_v4fw_causal_arrays.npz
with convert_bengaluru_v4.py's rules (the age channel runs over the whole timeline, as in v4). 'test' of this
protocol is the forward window; train and validation are v4's. The frozen boosters are copied in after a hash check.
  python london/model/convert_bengaluru_forward.py [--dry-run]
--dry-run (arrays built with --end 2026-12-22, so nothing new): protocol v4_blr_fwdry whose 'test' is 1-22 Dec 2026,
already scored in protocol v4, to exercise the whole chain without touching the forward window.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np

LONDON = Path(__file__).resolve().parents[1]
SRC = LONDON.parent/'bangalore/final_blr_results/journal_v4/data'
V4 = LONDON/'data/processed/model/protocol_v4_blr'
OUT = LONDON/'data/processed/model/protocol_v4_blr_fw'
RUNS = LONDON/'results/protocol_v4_blr_fw'
FORWARD = ('2026-12-23T00:00:00Z', '2027-02-28T23:00:00Z')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    global OUT, RUNS, FORWARD
    ap = argparse.ArgumentParser(); ap.add_argument('--dry-run', action='store_true')
    if ap.parse_args().dry_run:
        OUT, RUNS = LONDON/'data/processed/model/protocol_v4_blr_fwdry', LONDON/'results/protocol_v4_blr_fwdry'
        FORWARD = ('2026-12-01T00:00:00Z', '2026-12-22T23:00:00Z')
    z = np.load(SRC/'data_v4fw_causal_arrays.npz', allow_pickle=True); v4 = np.load(V4/'london_v4_blr_causal_arrays.npz', allow_pickle=True)
    fit4 = json.loads((V4/'london_v4_blr_fit.json').read_text()); src_fit = json.loads((SRC/'data_v4_fit.json').read_text())['fit']
    T4 = len(v4['times_ns']); assert np.array_equal(z['times_ns'][:T4], v4['times_ns'])
    F = z['features']; T, N, _ = F.shape; obs_in = z['input_observed_mask']
    age = np.full((T, N), 168.0); last = -10**9*np.ones(N)
    for t in range(T):
        last = np.where(obs_in[t], t, last); age[t] = np.minimum(t - last, 168)
    one, zero = np.ones((T, N), np.float32), np.zeros((T, N), np.float32)
    feats = np.stack([F[..., 0], obs_in.astype(np.float32), age/168.0, F[..., 1], one, zero, F[..., 2], one, zero]
                     + [F[..., k] for k in range(3, 13)], -1).astype(np.float32)
    speed = np.clip(F[:, 0, 5]*src_fit['feature_stds'][5] + src_fit['feature_means'][5], 0, None)
    towards = np.deg2rad(z['raw_wind_degrees'] + 180.0)
    u = np.repeat((speed*np.sin(towards))[:, None], N, 1).astype(np.float32); v = np.repeat((speed*np.cos(towards))[:, None], N, 1).astype(np.float32)
    assert np.allclose(feats[:T4], v4['features'], atol=1e-6) and np.allclose(u[:T4], v4['wind_u'], atol=1e-5)
    n = slice(T4, None); cat = lambda old, new: np.concatenate((old, new[n].astype(old.dtype)))
    OUT.mkdir(parents=True, exist_ok=True); RUNS.mkdir(parents=True, exist_ok=True)
    arr = OUT/f'london_{OUT.name[9:]}_causal_arrays.npz'; tmp = OUT/f'london_{OUT.name[9:]}_causal_arrays.tmp.npz'
    np.savez_compressed(tmp, times_ns=z['times_ns'], station_ids=v4['station_ids'], coordinates=v4['coordinates'], elevation_m=v4['elevation_m'],
                        features=cat(v4['features'], feats), observed_target=cat(v4['observed_target'], z['observed_target']),
                        observed_mask=cat(v4['observed_mask'], z['observed_mask']), input_observed_mask=cat(v4['input_observed_mask'], obs_in),
                        input_anchor=cat(v4['input_anchor'], z['input_anchor']), wind_u=cat(v4['wind_u'], u), wind_v=cat(v4['wind_v'], v),
                        feature_names=v4['feature_names'])
    tmp.replace(arr)
    fit = dict(fit4, protocol='docs/PROTOCOL_V4_FORWARD.md (Bengaluru)', periods=dict(fit4['periods'], test=list(FORWARD)),
               v4_arrays_sha256=fit4['arrays_sha256'], arrays_sha256=sha(arr), new_rows=int(T - T4),
               note="'test' is the forward window; train and validation are protocol v4's")
    (OUT/f'london_{OUT.name[9:]}_fit.json').write_text(json.dumps(fit, indent=2) + '\n')
    frozen = json.loads((LONDON/'results/protocol_v4_backcast/frozen_models.json').read_text())['models']
    for a in ('lgbm', 'lgbm_departure'):
        (OUT/a).mkdir(exist_ok=True)
        for name, h in frozen[f'protocol_v4_blr/{a}'].items():
            assert sha(V4/a/name) == h; shutil.copy2(V4/a/name, OUT/a/name)
    for f in ('VALIDATION_SELECTION.json', 'lgbm_grid.json', 'lgbm_seeds.json'):
        shutil.copy2(LONDON/'results/protocol_v4_blr'/f, RUNS/f)
    print(json.dumps(dict(sha256=fit['arrays_sha256'], new_rows=fit['new_rows'], periods=fit['periods']), indent=1))


if __name__ == '__main__':
    main()
