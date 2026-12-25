"""Bengaluru backcast arrays (london/docs/PROTOCOL_V4_BACKCAST.md): 2019-2021 rows in front of the v4 arrays.

1. src.stpignn.data_v2.build with configs/data_v4bc.yaml: the v4 config with timeline_start_utc 2019-01-01 and raw
   folders that add the 2019-2021 OpenAQ-archive and Open-Meteo pulls. Every fit uses the 2022-25 train split.
2. Rows before 2022 are rescaled with the v4 training fit (data_v4_fit.json), so no statistic comes from the new
   build; then the v4 transform and causal rule, exactly as build_data_v4.py.
3. Rows from 2022 on are copied byte for byte from data_v4_causal_arrays.npz.
Checks printed: the imputation fit equals v4's, and the rebuilt 2022+ rows match v4 apart from the first hours of
2022 (forward fill can now reach back into 2021). No backcast concentration is summarised.
Run from bangalore/:  PYTHONPATH=. python final_blr_results/journal_v4/build_data_v4_backcast.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.stpignn.data_v2 import build
from src.stpignn.paths import REPO_ROOT

D = REPO_ROOT/'final_blr_results/journal_v4/data'
SPLIT = pd.Timestamp('2022-01-01T00:00:00Z')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    v4 = np.load(D/'data_v4_causal_arrays.npz', allow_pickle=True); info = json.loads((D/'data_v4_fit.json').read_text())
    data, extra = build(REPO_ROOT/'configs/data_v4bc.yaml', weather_half_hour_rule=True, weather_cutoff_safe=True)
    assert list(data.station_ids) == list(v4['station_ids']), 'station set changed'
    fit0, fit1 = info['fit'], data.fit
    checks = {k: bool(np.allclose(np.asarray(fit0[k], float), np.asarray(fit1[k], float), equal_nan=True))
              for k in ('feature_train_medians',)}
    imp0, imp1 = fit0['imputation'], fit1['imputation']
    checks['imputation_ratio'] = bool(np.allclose([imp0['ratio_by_station'][k] for k in imp0['ratio_by_station']],
                                                [imp1['ratio_by_station'][k] for k in imp0['ratio_by_station']], equal_nan=True))
    checks['imputation_climatology'] = bool(np.allclose(np.asarray(imp0['climatology'], float), np.asarray(imp1['climatology'], float), equal_nan=True))
    checks['feature_mean_max_rel_diff'] = float(np.max(np.abs(np.array(fit1['feature_means']) - fit0['feature_means'])/np.array(fit0['feature_stds'])))
    checks['feature_std_max_rel_diff'] = float(np.max(np.abs(np.array(fit1['feature_stds'])/fit0['feature_stds'] - 1)))
    assert checks['imputation_ratio'] and checks['imputation_climatology'] and checks['feature_train_medians'], checks
    times = data.times; T0 = int(np.flatnonzero(times == SPLIT)[0])
    # rescale with the v4 training fit
    m1, s1 = np.array(fit1['feature_means']), np.array(fit1['feature_stds'])
    m0, s0 = np.array(fit0['feature_means']), np.array(fit0['feature_stds'])
    f = (((data.features.astype(np.float64)*s1 + m1) - m0)/s0).astype(np.float32)
    m25, s25, m10, s10 = info['target_log1p_mean'], info['target_log1p_sd'], info['pm10_log1p_mean'], info['pm10_log1p_sd']
    pm25 = np.clip(data.imputed_target, 0, 500)
    pm10 = np.clip(f[:, :, 1]*s0[1] + m0[1], 0, 500)
    f[:, :, 0] = (np.log1p(pm25) - m25)/s25
    f[:, :, 1] = (np.log1p(pm10) - m10)/s10
    g = f.copy(); g[1:, :, :5] = f[:-1, :, :5]; g[0, :, :5] = 0.
    input_obs = np.zeros_like(data.observed_mask); input_obs[1:] = data.observed_mask[:-1]
    tier = data.imputation_tier.copy(); tier[1:] = data.imputation_tier[:-1]; tier[0] = 'M'
    y = data.observed_target; train = data.split_masks['train']
    with np.errstate(all='ignore'):
        smean = np.nanmean(y[train], axis=0)
    smean = np.where(np.isfinite(smean), smean, np.nanmean(y[train]))
    ffill = pd.DataFrame(y).ffill().to_numpy(np.float32)
    anchor = np.empty_like(y, dtype=np.float32); anchor[0] = smean
    anchor[1:] = np.where(np.isfinite(ffill[:-1]), ffill[:-1], smean[None, :])
    assert np.isfinite(g).all() and np.isfinite(anchor).all()
    # compare the rebuilt 2022+ rows with v4 (after the first 48 h, where forward fill can reach back into 2021)
    late = slice(T0 + 48, None)
    checks['rebuilt_2022plus_targets_identical'] = bool(np.array_equal(y[late], v4['observed_target'][48:], equal_nan=True))
    checks['rebuilt_2022plus_max_feature_diff_after_48h'] = float(np.abs(g[late] - v4['features'][48:]).max())
    checks['rebuilt_2022plus_max_anchor_diff_after_48h'] = float(np.abs(anchor[late] - v4['input_anchor'][48:]).max())
    b = slice(0, T0)
    out = dict(times_ns=np.concatenate((times[b].asi8, v4['times_ns'])), station_ids=v4['station_ids'],
               node_indices=v4['node_indices'], coordinates=v4['coordinates'], elevation_m=v4['elevation_m'],
               features=np.concatenate((g[b], v4['features'])),
               raw_wind_degrees=np.concatenate((data.raw_wind_degrees[b], v4['raw_wind_degrees'])),
               observed_target=np.concatenate((y[b], v4['observed_target'])),
               observed_mask=np.concatenate((data.observed_mask[b], v4['observed_mask'])),
               imputed_target=np.concatenate((pm25[b], v4['imputed_target'])),
               imputation_tier=np.concatenate((tier[b], v4['imputation_tier'])),
               input_observed_mask=np.concatenate((input_obs[b], v4['input_observed_mask'])),
               input_anchor=np.concatenate((anchor[b], v4['input_anchor'])))
    assert np.all(np.diff(out['times_ns']) == 3_600_000_000_000)
    arrays = D/'data_v4bc_causal_arrays.npz'; tmp = arrays.with_suffix('.tmp.npz')
    np.savez_compressed(tmp, **out); tmp.replace(arrays)
    res = dict(protocol='london/docs/PROTOCOL_V4_BACKCAST.md', config='configs/data_v4bc.yaml', arrays=str(arrays.relative_to(REPO_ROOT)),
               arrays_sha256=sha(arrays), v4_arrays_sha256=info['arrays_sha256'], backcast_rows=[str(times[0]), str(times[T0 - 1])],
               checks=checks, observed_station_hours_before_2022=int(data.observed_mask[b].sum()),
               observed_hours_by_station_before_2022=dict(zip(map(str, data.station_ids), map(int, data.observed_mask[b].sum(0)))),
               provenance=extra['provenance'])
    (D/'data_v4bc_fit.json').write_text(json.dumps(res, indent=2, default=str) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k != 'provenance'}, indent=1, default=str))


if __name__ == '__main__':
    main()
