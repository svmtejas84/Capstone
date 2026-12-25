#!/usr/bin/env python3
"""London backcast arrays (docs/PROTOCOL_V4_BACKCAST.md): protocol v4_bc = 2019-2020 rows in front of the v4 arrays.

The 2019-2020 rows come from data/processed/cleaned/london_pm25_rp_backcast (pipeline/backcast_data.py) and are
built with build_arrays.py's rules, scaled with the v4 training statistics (channel_stats_train_only); the station
mean behind the anchor fallback is the v4 training mean. Rows from 2021 on are copied from protocol_v4 unchanged.
'test' of this protocol is the backcast, 2019-01-15 to 2020-12-30. Scored stations: network stations with at least
50% valid PM2.5 hours in that period (the v4 rule, from the observation mask only). The frozen v4 boosters are
copied in after a hash check.
  LONDON_PROTOCOL=v4 python london/model/build_arrays_backcast.py
"""
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from build_arrays import AGE_CAP, POLLUTANT_INPUTS, WEATHER, grid

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT/'data/processed/cleaned/london_pm25_rp_backcast'
V4 = ROOT/'data/processed/model/protocol_v4'
OUT = ROOT/'data/processed/model/protocol_v4_bc'
RUNS = ROOT/'results/protocol_v4_bc'
BACKCAST = ('2019-01-15T00:00:00Z', '2020-12-30T23:00:00Z')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    v4 = np.load(V4/'london_v4_causal_arrays.npz', allow_pickle=True); fit = json.loads((V4/'london_v4_fit.json').read_text())
    stations = list(v4['station_ids']); stats = fit['channel_stats_train_only']
    cols = ['source_station_id', 'utc_timestamp'] + [c for _, v, m, a in POLLUTANT_INPUTS for c in (v, m, a)] + WEATHER + ['era5_available']
    frame = pd.concat([pq.read_table(CLEAN/f'year={y}'/f'london_pm25_clean_{y}.parquet', columns=cols,
                                     filters=[('source_station_id', 'in', stations)]).to_pandas() for y in (2019, 2020)])
    times = pd.date_range('2019-01-01', '2020-12-31 23:00', freq='h', tz='UTC')
    assert len(frame) == len(times)*len(stations) and not frame.duplicated(['source_station_id', 'utc_timestamp']).any()
    assert frame.era5_available.all(), 'ERA5 incomplete for 2019-2020'
    target = grid(frame, 'pm25_target', times, stations); observed = grid(frame, 'pm25_target_valid', times, stations, bool)
    target = np.where(observed, target, np.nan).astype(np.float32)
    ch = []
    for name, value, mask, age in POLLUTANT_INPUTS:
        v = grid(frame, value, times, stations); m = grid(frame, mask, times, stations, bool); a = grid(frame, age, times, stations)
        logv = np.where(m, np.log1p(np.clip(v, 0, None)), np.nan); mu, sd = stats[name]['log1p_mean'], stats[name]['log1p_sd']
        ch += [np.where(m, (logv - mu)/sd, 0.0), m.astype(np.float32), np.clip(a, 0, AGE_CAP)/AGE_CAP]
    n_lagged = len(ch)
    for column in WEATHER:
        ch.append((grid(frame, column, times, stations) - stats[column]['mean'])/stats[column]['sd'])
    ch.append(np.broadcast_to(v4['features'][0, :, -1][None, :], (len(times), len(stations))))   # elevation_z (static)
    feats = np.stack(ch, -1).astype(np.float32)
    feats[1:, :, :n_lagged] = feats[:-1, :, :n_lagged].copy(); feats[0, :, :n_lagged] = 0.0
    obs_in = np.zeros_like(observed); obs_in[1:] = observed[:-1]
    t4 = pd.to_datetime(v4['times_ns'], utc=True); tr = np.asarray((t4 >= fit['periods']['train'][0]) & (t4 <= fit['periods']['train'][1]))
    with np.errstate(all='ignore'):
        smean = np.nanmean(v4['observed_target'][tr], axis=0)
    smean = np.where(np.isfinite(smean), smean, np.nanmean(v4['observed_target'][tr])).astype(np.float32)
    assert np.allclose(smean, v4['input_anchor'][0])
    ff = pd.DataFrame(target).ffill().to_numpy(np.float32)
    anchor = np.empty_like(target); anchor[0] = smean; anchor[1:] = np.where(np.isfinite(ff[:-1]), ff[:-1], smean[None, :])
    u = grid(frame, 'cds_era5_u10_m_s', times, stations); w = grid(frame, 'cds_era5_v10_m_s', times, stations)
    assert np.isfinite(feats).all() and np.isfinite(anchor).all() and t4[0] == times[-1] + pd.Timedelta(hours=1)
    period = np.asarray((times >= BACKCAST[0]) & (times <= BACKCAST[1]))
    share = observed[period].mean(0)
    scored = sorted(s for s, x in zip(stations, share) if x >= 0.5)
    cat = lambda a, b: np.concatenate((a, b))
    OUT.mkdir(parents=True, exist_ok=True); RUNS.mkdir(parents=True, exist_ok=True)
    arr = OUT/'london_v4_bc_causal_arrays.npz'; tmp = OUT/'london_v4_bc_causal_arrays.tmp.npz'
    np.savez_compressed(tmp, times_ns=cat(times.asi8, v4['times_ns']), station_ids=v4['station_ids'], coordinates=v4['coordinates'],
                        elevation_m=v4['elevation_m'], features=cat(feats, v4['features']), observed_target=cat(target, v4['observed_target']),
                        observed_mask=cat(observed, v4['observed_mask']), input_observed_mask=cat(obs_in, v4['input_observed_mask']),
                        input_anchor=cat(anchor, v4['input_anchor']), wind_u=cat(u, v4['wind_u']), wind_v=cat(w, v4['wind_v']),
                        feature_names=v4['feature_names'])
    tmp.replace(arr)
    out = dict(fit, protocol='docs/PROTOCOL_V4_BACKCAST.md (London)', periods=dict(fit['periods'], test=list(BACKCAST)),
               scored_stations=dict(fit['scored_stations'], test=scored), v4_arrays_sha256=fit['arrays_sha256'], arrays_sha256=sha(arr),
               backcast_valid_share=dict(zip(stations, map(float, share))), note="'test' is the 2019-2020 backcast")
    (OUT/'london_v4_bc_fit.json').write_text(json.dumps(out, indent=2) + '\n')
    frozen = json.loads((ROOT/'results/protocol_v4_backcast/frozen_models.json').read_text())['models']
    for a in ('lgbm', 'lgbm_departure'):
        (OUT/a).mkdir(exist_ok=True)
        for name, h in frozen[f'protocol_v4/{a}'].items():
            assert sha(V4/a/name) == h; shutil.copy2(V4/a/name, OUT/a/name)
    for f in ('VALIDATION_SELECTION.json', 'lgbm_grid.json', 'lgbm_seeds.json'):
        shutil.copy2(ROOT/'results/protocol_v4'/f, RUNS/f)
    print(json.dumps(dict(sha256=out['arrays_sha256'], scored_backcast=len(scored), stations=scored), indent=1))


if __name__ == '__main__':
    main()
