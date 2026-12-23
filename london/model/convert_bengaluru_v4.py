#!/usr/bin/env python3
"""Put the Bengaluru protocol-v4 arrays into the London array layout, so every protocol-v4 model and training
script runs on Bengaluru unchanged with LONDON_PROTOCOL=v4_blr (docs/PROTOCOL_V4.md, amendment 1).

Source: bangalore/final_blr_results/journal_v4/data/data_v4_causal_arrays.npz (V5 pipeline extended to Dec 2026).
London layout: pollutant triplets (value_z, valid, age_frac) for PM2.5, PM10 and NO2 first (causally lagged), then
the remaining channels. Bengaluru keeps only an observation mask for PM2.5; PM10 and NO2 are train-filled series,
so their valid flag is 1 and their age is 0 (the same information the V5 model saw). Wind u/v come from the city
wind speed and direction. Scoring follows the Bengaluru V5 rule: every station is an input and every observed
station-hour is scored (Bengaluru coverage is too sparse for London's 50% station rule).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

LONDON = Path(__file__).resolve().parents[1]
SRC = LONDON.parent/'bangalore/final_blr_results/journal_v4/data'
OUT = LONDON/'data/processed/model/protocol_v4_blr'
RUNS = LONDON/'results/protocol_v4_blr'
PERIODS = {'train': ('2022-01-01T00:00:00Z', '2025-06-29T23:00:00Z'),
           'validation': ('2025-07-01T00:00:00Z', '2026-03-28T23:00:00Z'),
           'test': ('2026-04-01T00:00:00Z', '2026-12-22T23:00:00Z')}
NAMES_REST = ['so2_z', 'co_z', 'wind_speed_z', 'wind_gusts_z', 'temperature_z', 'humidity_z', 'surface_pressure_z',
              'wind_direction_sin', 'wind_direction_cos', 'elevation_z']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    z = np.load(SRC/'data_v4_causal_arrays.npz', allow_pickle=True)
    info = json.loads((SRC/'data_v4_fit.json').read_text())
    F = z['features']; T, N, _ = F.shape
    obs_in = z['input_observed_mask']  # already lagged one row, like F[..., :5]
    age = np.full((T, N), 168.0)
    last = -10**9*np.ones(N)
    for t in range(T):
        last = np.where(obs_in[t], t, last); age[t] = np.minimum(t - last, 168)
    one, zero = np.ones((T, N), np.float32), np.zeros((T, N), np.float32)
    chans = [F[..., 0], obs_in.astype(np.float32), age/168.0, F[..., 1], one, zero, F[..., 2], one, zero]
    chans += [F[..., k] for k in range(3, 13)]
    feats = np.stack(chans, -1).astype(np.float32)
    names = ['pm25_value_z', 'pm25_valid', 'pm25_age_frac', 'pm10_value_z', 'pm10_valid', 'pm10_age_frac',
             'no2_value_z', 'no2_valid', 'no2_age_frac'] + NAMES_REST
    fit = info['fit']
    speed = np.clip(F[:, 0, 5]*fit['feature_stds'][5] + fit['feature_means'][5], 0, None)
    towards = np.deg2rad(z['raw_wind_degrees'] + 180.0)
    u = np.repeat((speed*np.sin(towards))[:, None], N, 1).astype(np.float32)
    v = np.repeat((speed*np.cos(towards))[:, None], N, 1).astype(np.float32)
    times = pd.to_datetime(z['times_ns'], utc=True)
    y = z['observed_target']; train = np.asarray((times >= PERIODS['train'][0]) & (times <= PERIODS['train'][1]))
    yt = y[train][z['observed_mask'][train]]
    OUT.mkdir(parents=True, exist_ok=True); RUNS.mkdir(parents=True, exist_ok=True)
    arr = OUT/'london_v4_blr_causal_arrays.npz'; tmp = OUT/'london_v4_blr_causal_arrays.tmp.npz'
    np.savez_compressed(tmp, times_ns=z['times_ns'], station_ids=z['station_ids'].astype(str),
                        coordinates=z['coordinates'].astype(np.float32), elevation_m=z['elevation_m'], features=feats,
                        observed_target=y.astype(np.float32), observed_mask=z['observed_mask'],
                        input_observed_mask=obs_in, input_anchor=z['input_anchor'], wind_u=u, wind_v=v,
                        feature_names=np.array(names))
    tmp.replace(arr)
    out = dict(protocol='docs/PROTOCOL_V4.md (amendment 1, Bengaluru)', source=str((SRC/'data_v4_causal_arrays.npz')),
               source_sha256=info['arrays_sha256'], periods=PERIODS, embargo_hours=24, history_hours=12,
               horizons=[1, 3, 6, 12, 24], feature_names=names, n_causally_lagged_channels=9,
               target_log1p_mean=info['target_log1p_mean'], target_log1p_sd=info['target_log1p_sd'],
               target_train_sd=float(np.clip(yt, 0, None).std()), stations=[str(s) for s in z['station_ids']],
               crs='EPSG:32643', scoring='every observed station-hour (Bengaluru V5 rule)', arrays_sha256=sha(arr))
    (OUT/'london_v4_blr_fit.json').write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'feature_names'}, indent=1))


if __name__ == '__main__':
    main()
