#!/usr/bin/env python3
"""Bengaluru backcast arrays in the London layout (docs/PROTOCOL_V4_BACKCAST.md): protocol v4_blr_bc.

Rows from 2022 on are copied from protocol_v4_blr (byte-identical); the 2019-2021 rows are converted from
data_v4bc_causal_arrays.npz with the rules of convert_bengaluru_v4.py and the v4 training fit. The 'test' period of
this protocol is the backcast (2019-01-15 to 2021-12-30); train and validation are those of v4, so every
train-period statistic the models use is unchanged. The frozen v4 boosters are copied in after a hash check
against results/protocol_v4_backcast/frozen_models.json.
  python london/model/convert_bengaluru_backcast.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

LONDON = Path(__file__).resolve().parents[1]
SRC = LONDON.parent/'bangalore/final_blr_results/journal_v4/data'
V4 = LONDON/'data/processed/model/protocol_v4_blr'
OUT = LONDON/'data/processed/model/protocol_v4_blr_bc'
RUNS = LONDON/'results/protocol_v4_blr_bc'
BACKCAST = ('2019-01-15T00:00:00Z', '2021-12-30T23:00:00Z')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    z = np.load(SRC/'data_v4bc_causal_arrays.npz', allow_pickle=True)
    v4 = np.load(V4/'london_v4_blr_causal_arrays.npz', allow_pickle=True)
    fit4 = json.loads((V4/'london_v4_blr_fit.json').read_text())
    src_fit = json.loads((SRC/'data_v4_fit.json').read_text())['fit']
    times = pd.to_datetime(z['times_ns'], utc=True)
    T0 = int(np.flatnonzero(times == pd.Timestamp('2022-01-01T00:00Z'))[0])
    assert np.array_equal(z['times_ns'][T0:], v4['times_ns'])
    F = z['features'][:T0]; T, N, _ = F.shape
    obs_in = z['input_observed_mask'][:T0]
    age = np.full((T, N), 168.0); last = -10**9*np.ones(N)
    for t in range(T):
        last = np.where(obs_in[t], t, last); age[t] = np.minimum(t - last, 168)
    one, zero = np.ones((T, N), np.float32), np.zeros((T, N), np.float32)
    chans = [F[..., 0], obs_in.astype(np.float32), age/168.0, F[..., 1], one, zero, F[..., 2], one, zero]
    chans += [F[..., k] for k in range(3, 13)]
    feats = np.stack(chans, -1).astype(np.float32)
    speed = np.clip(F[:, 0, 5]*src_fit['feature_stds'][5] + src_fit['feature_means'][5], 0, None)
    towards = np.deg2rad(z['raw_wind_degrees'][:T0] + 180.0)
    u = np.repeat((speed*np.sin(towards))[:, None], N, 1).astype(np.float32)
    v = np.repeat((speed*np.cos(towards))[:, None], N, 1).astype(np.float32)
    cat = lambda a, b: np.concatenate((a, b))
    OUT.mkdir(parents=True, exist_ok=True); RUNS.mkdir(parents=True, exist_ok=True)
    arr = OUT/'london_v4_blr_bc_causal_arrays.npz'; tmp = OUT/'london_v4_blr_bc_causal_arrays.tmp.npz'
    np.savez_compressed(tmp, times_ns=z['times_ns'], station_ids=v4['station_ids'], coordinates=v4['coordinates'],
                        elevation_m=v4['elevation_m'], features=cat(feats, v4['features']),
                        observed_target=cat(z['observed_target'][:T0].astype(np.float32), v4['observed_target']),
                        observed_mask=cat(z['observed_mask'][:T0], v4['observed_mask']),
                        input_observed_mask=cat(obs_in, v4['input_observed_mask']),
                        input_anchor=cat(z['input_anchor'][:T0], v4['input_anchor']),
                        wind_u=cat(u, v4['wind_u']), wind_v=cat(v, v4['wind_v']), feature_names=v4['feature_names'])
    tmp.replace(arr)
    fit = dict(fit4, protocol='docs/PROTOCOL_V4_BACKCAST.md (Bengaluru)', periods=dict(fit4['periods'], test=list(BACKCAST)),
               source=str(SRC/'data_v4bc_causal_arrays.npz'), v4_arrays_sha256=fit4['arrays_sha256'], arrays_sha256=sha(arr),
               note="'test' is the 2019-2021 backcast; train and validation are protocol v4's")
    (OUT/'london_v4_blr_bc_fit.json').write_text(json.dumps(fit, indent=2) + '\n')
    frozen = json.loads((LONDON/'results/protocol_v4_backcast/frozen_models.json').read_text())['models']
    for arm in ('lgbm', 'lgbm_departure'):
        (OUT/arm).mkdir(exist_ok=True)
        for name, h in frozen[f'protocol_v4_blr/{arm}'].items():
            src = V4/arm/name; assert sha(src) == h, src
            shutil.copy2(src, OUT/arm/name); assert sha(OUT/arm/name) == h
    # the v4 selection (blend weights) unlocks the 'test' split for these frozen models
    shutil.copy2(LONDON/'results/protocol_v4_blr/VALIDATION_SELECTION.json', RUNS/'VALIDATION_SELECTION.json')
    print(json.dumps(dict(arrays=str(arr), sha256=fit['arrays_sha256'], periods=fit['periods'], rows=len(times)), indent=1))


if __name__ == '__main__':
    main()
