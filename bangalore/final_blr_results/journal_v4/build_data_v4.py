"""Bengaluru protocol-v4 arrays (london/docs/PROTOCOL_V4.md): the V5 data pipeline extended to 22 Dec 2026.

Same steps as the V5 arrays, in one script:
  1. src.stpignn.data_v2.build with configs/data_v4.yaml (corrected, cutoff-safe half-hour weather), which only
     changes the end date, the split dates and the raw folders (data/raw/stations_v4, weather_v4: the 2022-25
     files plus the 23 Dec 2026 OpenAQ / Open-Meteo pulls, which replace 2026_partial.parquet).
  2. The v2m transform: PM2.5 and PM10 channels as standardised log1p (training statistics).
  3. The V3 causal rule: pollutant channels and the observation mask lagged one row; anchor strictly before issue.
Splits: train 2022-01-01..2025-06-29 (unchanged), validation 2025-07-01..2026-03-28 (the old exposed test, now used
for selection only), test 2026-04-01..2026-12-22. Nothing here reads or summarises a test-period value.
Run from bangalore/:  PYTHONPATH=. python final_blr_results/journal_v4/build_data_v4.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.stpignn.data_v2 import build
from src.stpignn.paths import REPO_ROOT

OUT = REPO_ROOT/'final_blr_results/journal_v4/data'
V5 = REPO_ROOT/'final_blr_results/controlled_validation_v3/data_manifests/data_v3_causal_arrays.npz'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data, extra = build(REPO_ROOT/'configs/data_v4.yaml', weather_half_hour_rule=True, weather_cutoff_safe=True)
    train = data.split_masks['train']
    f = data.features.copy()
    pm25 = np.clip(data.imputed_target, 0, 500)
    pm10 = np.clip(f[:, :, 1]*data.fit['feature_stds'][1] + data.fit['feature_means'][1], 0, 500)
    yt = data.observed_target[train]; ylog = np.log1p(yt[np.isfinite(yt)])
    m25, s25 = float(ylog.mean()), float(ylog.std())
    l10 = np.log1p(pm10[train]); m10, s10 = float(l10.mean()), float(l10.std())
    f[:, :, 0] = (np.log1p(pm25) - m25)/s25
    f[:, :, 1] = (np.log1p(pm10) - m10)/s10
    # V3 causal rule
    g = f.copy(); g[1:, :, :5] = f[:-1, :, :5]; g[0, :, :5] = 0.
    input_obs = np.zeros_like(data.observed_mask); input_obs[1:] = data.observed_mask[:-1]
    tier = data.imputation_tier.copy(); tier[1:] = data.imputation_tier[:-1]; tier[0] = 'M'
    y = data.observed_target; times = data.times
    with np.errstate(all='ignore'):
        smean = np.nanmean(y[train], axis=0)
    smean = np.where(np.isfinite(smean), smean, np.nanmean(y[train]))
    ffill = pd.DataFrame(y).ffill().to_numpy(np.float32)
    anchor = np.empty_like(y, dtype=np.float32); anchor[0] = smean
    anchor[1:] = np.where(np.isfinite(ffill[:-1]), ffill[:-1], smean[None, :])
    assert np.isfinite(g).all() and np.isfinite(anchor).all()
    arrays = OUT/'data_v4_causal_arrays.npz'; tmp = arrays.with_suffix('.tmp.npz')
    np.savez_compressed(tmp, times_ns=times.asi8, station_ids=data.station_ids, node_indices=data.node_indices,
                        coordinates=data.coordinates, elevation_m=data.elevation_m, features=g,
                        raw_wind_degrees=data.raw_wind_degrees, observed_target=y, observed_mask=data.observed_mask,
                        imputed_target=pm25, imputation_tier=tier, input_observed_mask=input_obs, input_anchor=anchor)
    tmp.replace(arrays)
    # Integrity check against the V5 arrays on the shared training period, where the raw files are identical.
    v5 = np.load(V5, allow_pickle=True)
    shared = np.isin(data.station_ids, v5['station_ids'])
    t5 = pd.to_datetime(v5['times_ns'], utc=True); tr5 = np.asarray(t5 <= pd.Timestamp('2025-06-29T23:00Z'))
    tr4 = np.asarray(times <= pd.Timestamp('2025-06-29T23:00Z'))
    idx = [list(data.station_ids).index(s) for s in v5['station_ids'] if s in set(data.station_ids)]
    k5 = [i for i, s in enumerate(v5['station_ids']) if s in set(data.station_ids)]
    same_target = np.array_equal(y[tr4][:, idx], v5['observed_target'][tr5][:, k5], equal_nan=True)
    feat_diff = float(np.abs(g[tr4][:, idx] - v5['features'][tr5][:, k5]).max())
    splits = {k: [str(times[m].min()), str(times[m].max())] for k, m in data.split_masks.items() if m.any()}
    info = dict(config='configs/data_v4.yaml', arrays=str(arrays.relative_to(REPO_ROOT)), arrays_sha256=sha(arrays),
                stations=[int(s) for s in data.station_ids], shared_with_v5=int(shared.sum()), splits=splits,
                target_log1p_mean=m25, target_log1p_sd=s25, pm10_log1p_mean=m10, pm10_log1p_sd=s10, fit=data.fit,
                provenance=extra['provenance'], train_period_targets_identical_to_v5=bool(same_target),
                train_period_max_feature_difference_vs_v5=feat_diff,
                observed_targets_by_split={k: int(data.observed_mask[m].sum()) for k, m in data.split_masks.items()})
    (OUT/'data_v4_fit.json').write_text(json.dumps(info, indent=2, default=str) + '\n')
    print(json.dumps({k: v for k, v in info.items() if k not in ('fit', 'provenance')}, indent=1, default=str))


if __name__ == '__main__':
    main()
