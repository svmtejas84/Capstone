"""Bengaluru forward arrays (london/docs/PROTOCOL_V4_FORWARD.md): rows after 22 Dec 2026 appended to the v4 arrays.

1. src.stpignn.data_v2.build with a config that is data_v4.yaml with test_end_utc = --end and raw folders that add
   the forward pulls (scripts/pull_forward.py). Every fit uses the 2022-25 train split.
2. All rows are rescaled with the v4 training fit, then the v4 transform and causal rule (build_data_v4.py); the
   causal shift and the anchor's forward fill run over the whole timeline, so the first forward row is correct.
3. Rows up to 22 Dec 2026 23:00 UTC are copied byte for byte from data_v4_causal_arrays.npz; only later rows are new.
Check (reads no forward value): rebuilt rows up to 22 Dec equal v4 (targets identical, features to float precision).
With --end 2026-12-22 nothing new is appended: a dry run of the whole chain.
Run from bangalore/:  PYTHONPATH=. python final_blr_results/journal_v4/build_data_v4_forward.py --end 2027-02-28
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.stpignn.data_v2 import build
from src.stpignn.paths import REPO_ROOT

D = REPO_ROOT/'final_blr_results/journal_v4/data'
LAST_V4 = pd.Timestamp('2026-12-22T23:00:00Z')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def links(name, sources):
    d = REPO_ROOT/'data/raw'/name; d.mkdir(parents=True, exist_ok=True)
    for f in d.glob('*.parquet'):
        f.unlink()
    for src in sources:
        for f in sorted(Path(REPO_ROOT/'data/raw'/src).glob('*.parquet')):
            (d/(f'{src}_{f.name}' if src.endswith('forward') else f.name)).symlink_to(Path('..')/src/f.name)
    return f'data/raw/{name}/*.parquet'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--end', required=True); a = ap.parse_args()
    end = pd.Timestamp(a.end + 'T23:00:00Z'); assert end >= LAST_V4
    cfg = yaml.safe_load((REPO_ROOT/'configs/data_v4.yaml').read_text())
    cfg['test_end_utc'] = end.strftime('%Y-%m-%dT%H:%M:%SZ')
    cfg['raw_stations_glob'] = links('stations_v4fw', ['stations_v4'] + (['stations_forward'] if end > LAST_V4 else []))
    cfg['raw_weather_glob'] = links('weather_v4fw', ['weather_v4'] + (['weather_forward'] if end > LAST_V4 else []))
    cfg['output_npz'] = 'final_blr_results/journal_v4/data/data_v4fw_arrays.npz'
    cpath = REPO_ROOT/'configs/data_v4fw.yaml'; cpath.write_text(yaml.safe_dump(cfg, sort_keys=False))
    v4 = np.load(D/'data_v4_causal_arrays.npz', allow_pickle=True); info = json.loads((D/'data_v4_fit.json').read_text())
    data, extra = build(cpath, weather_half_hour_rule=True, weather_cutoff_safe=True)
    assert list(data.station_ids) == list(v4['station_ids'])
    fit0, fit1 = info['fit'], data.fit
    assert np.allclose(fit0['feature_train_medians'], fit1['feature_train_medians'])
    assert np.allclose(np.asarray(fit0['imputation']['climatology'], float), np.asarray(fit1['imputation']['climatology'], float), equal_nan=True)
    m1, s1 = np.array(fit1['feature_means']), np.array(fit1['feature_stds']); m0, s0 = np.array(fit0['feature_means']), np.array(fit0['feature_stds'])
    f = (((data.features.astype(np.float64)*s1 + m1) - m0)/s0).astype(np.float32)
    pm25 = np.clip(data.imputed_target, 0, 500); pm10 = np.clip(f[:, :, 1]*s0[1] + m0[1], 0, 500)
    f[:, :, 0] = (np.log1p(pm25) - info['target_log1p_mean'])/info['target_log1p_sd']
    f[:, :, 1] = (np.log1p(pm10) - info['pm10_log1p_mean'])/info['pm10_log1p_sd']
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
    T4 = len(v4['times_ns']); assert np.array_equal(data.times.asi8[:T4], v4['times_ns'])
    checks = dict(old_rows_targets_identical=bool(np.array_equal(y[:T4], v4['observed_target'], equal_nan=True)),
                  old_rows_max_feature_diff=float(np.abs(g[:T4] - v4['features']).max()),
                  old_rows_max_anchor_diff=float(np.abs(anchor[:T4] - v4['input_anchor']).max()),
                  old_rows_imputation_identical=bool(np.array_equal(pm25[:T4], v4['imputed_target'])))
    assert checks['old_rows_targets_identical'] and checks['old_rows_max_feature_diff'] < 1e-3 and checks['old_rows_max_anchor_diff'] == 0, checks
    n = slice(T4, None)
    out = {k: v4[k] for k in ('station_ids', 'node_indices', 'coordinates', 'elevation_m')}
    for k, new in dict(times_ns=data.times.asi8, features=g, raw_wind_degrees=data.raw_wind_degrees, observed_target=y,
                       observed_mask=data.observed_mask, imputed_target=pm25, imputation_tier=tier,
                       input_observed_mask=input_obs, input_anchor=anchor).items():
        out[k] = np.concatenate((v4[k], new[n].astype(v4[k].dtype)))
    assert np.all(np.diff(out['times_ns']) == 3_600_000_000_000)
    if T4 < len(data.times):
        assert np.isfinite(out['features']).all() and np.isfinite(out['input_anchor']).all()
    arrays = D/'data_v4fw_causal_arrays.npz'; tmp = arrays.with_suffix('.tmp.npz'); np.savez_compressed(tmp, **out); tmp.replace(arrays)
    res = dict(protocol='london/docs/PROTOCOL_V4_FORWARD.md', config='configs/data_v4fw.yaml', arrays_sha256=sha(arrays),
               v4_arrays_sha256=info['arrays_sha256'], new_rows=int(len(data.times) - T4), end=str(end), checks=checks,
               provenance=extra['provenance'])
    (D/'data_v4fw_fit.json').write_text(json.dumps(res, indent=2, default=str) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k != 'provenance'}, indent=1, default=str))


if __name__ == '__main__':
    main()
