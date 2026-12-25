#!/usr/bin/env python3
"""London forward arrays (docs/PROTOCOL_V4_FORWARD.md): protocol v4_fw = v4 arrays + rows from 1 Nov 2026.

Built from data/processed/cleaned/london_pm25_rp_forward (pipeline/forward_data.py) with build_arrays.py's rules over
the whole of 2026 onward, scaled with the v4 training statistics, so the causal shift, ages and the anchor's forward
fill run continuously into the new rows. Rows up to 31 Oct 2026 are copied from protocol_v4; the rebuilt rows from
15 Jan to 31 Oct 2026 (after the age cap has filled) must equal v4's exactly, since they come from the same raw files.
'test' = 23 Dec 2026 - 28 Feb 2027; scored stations: >= 50% valid PM2.5 hours in that window (v4 rule, mask only).
--dry-run: data to 30 Nov 2026; protocol v4_fwdry whose 'test' is 10-31 Oct 2026 (already scored in v4).
  LONDON_PROTOCOL=v4 python london/model/build_arrays_forward.py [--dry-run]
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from build_arrays import AGE_CAP, POLLUTANT_INPUTS, WEATHER, grid

DRY = '--dry-run' in sys.argv
ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT/('data/processed/cleaned/london_pm25_rp_forward_dry' if DRY else 'data/processed/cleaned/london_pm25_rp_forward')
V4 = ROOT/'data/processed/model/protocol_v4'
NAME = 'v4_fwdry' if DRY else 'v4_fw'
OUT, RUNS = ROOT/f'data/processed/model/protocol_{NAME}', ROOT/f'results/protocol_{NAME}'
WINDOW = ('2026-10-10T00:00:00Z', '2026-10-31T23:00:00Z') if DRY else ('2026-12-23T00:00:00Z', '2027-02-28T23:00:00Z')
END = '2026-11-30 23:00' if DRY else '2027-02-28 23:00'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    v4 = np.load(V4/'london_v4_causal_arrays.npz', allow_pickle=True); fit = json.loads((V4/'london_v4_fit.json').read_text())
    stations = list(v4['station_ids']); stats = fit['channel_stats_train_only']
    cols = ['source_station_id', 'utc_timestamp'] + [c for _, v, m, a in POLLUTANT_INPUTS for c in (v, m, a)] + WEATHER + ['era5_available']
    years = (2026,) if DRY else (2026, 2027)
    frame = pd.concat([pq.read_table(CLEAN/f'year={y}'/f'london_pm25_clean_{y}.parquet', columns=cols,
                                     filters=[('source_station_id', 'in', stations)]).to_pandas() for y in years])
    times = pd.date_range('2026-01-01', END, freq='h', tz='UTC'); frame = frame[frame.utc_timestamp <= times[-1]]
    assert len(frame) == len(times)*len(stations) and not frame.duplicated(['source_station_id', 'utc_timestamp']).any()
    t4 = pd.to_datetime(v4['times_ns'], utc=True); T4 = len(t4)
    k0 = int(np.flatnonzero(t4 == times[0])[0]); n_old = T4 - k0          # rows of 2026 already in v4
    assert frame[frame.utc_timestamp > t4[-1]].era5_available.all(), 'ERA5 incomplete for the new rows'
    target = grid(frame, 'pm25_target', times, stations); observed = grid(frame, 'pm25_target_valid', times, stations, bool)
    target = np.where(observed, target, np.nan).astype(np.float32)
    ch = []
    for name, value, mask, age in POLLUTANT_INPUTS:
        v = grid(frame, value, times, stations); m = grid(frame, mask, times, stations, bool); a = grid(frame, age, times, stations)
        logv = np.where(m, np.log1p(np.clip(v, 0, None)), np.nan)
        ch += [np.where(m, (logv - stats[name]['log1p_mean'])/stats[name]['log1p_sd'], 0.0), m.astype(np.float32), np.clip(a, 0, AGE_CAP)/AGE_CAP]
    n_lagged = len(ch)
    for column in WEATHER:
        ch.append((grid(frame, column, times, stations) - stats[column]['mean'])/stats[column]['sd'])
    ch.append(np.broadcast_to(v4['features'][0, :, -1][None, :], (len(times), len(stations))))
    feats = np.stack(ch, -1).astype(np.float32)
    feats[1:, :, :n_lagged] = feats[:-1, :, :n_lagged].copy(); feats[0, :, :n_lagged] = 0.0
    obs_in = np.zeros_like(observed); obs_in[1:] = observed[:-1]
    # continue the v4 anchor: forward fill from the last v4 row
    full_y = np.concatenate((v4['observed_target'][:k0], target)); ff = pd.DataFrame(full_y).ffill().to_numpy(np.float32)
    smean = v4['input_anchor'][0]
    anchor = np.where(np.isfinite(ff[k0 - 1:-1]), ff[k0 - 1:-1], smean[None, :]).astype(np.float32)
    u = grid(frame, 'cds_era5_u10_m_s', times, stations); w = grid(frame, 'cds_era5_v10_m_s', times, stations)
    # check: rebuilt rows 15 Jan - 31 Oct 2026 equal v4 (same raw files)
    s = int(np.flatnonzero(times == pd.Timestamp('2026-01-15', tz='UTC'))[0]); old = slice(s, n_old); o4 = slice(k0 + s, T4)
    checks = dict(targets=bool(np.array_equal(target[old], v4['observed_target'][o4], equal_nan=True)),
                  features_max_diff=float(np.abs(feats[old] - v4['features'][o4]).max()),
                  anchor_max_diff=float(np.abs(anchor[old] - v4['input_anchor'][o4]).max()),
                  wind_max_diff=float(np.abs(u[old] - v4['wind_u'][o4]).max()))
    print(json.dumps(checks), flush=True)
    assert checks['targets'] and checks['features_max_diff'] < 1e-5 and checks['anchor_max_diff'] == 0 and checks['wind_max_diff'] < 1e-5, checks
    new = slice(n_old, None); cat = lambda a, b: np.concatenate((a, b[new].astype(a.dtype)))
    allt = cat(v4['times_ns'], times.asi8); assert np.all(np.diff(allt) == 3_600_000_000_000)
    assert np.isfinite(feats[new]).all() and np.isfinite(anchor[new]).all()
    tt = pd.to_datetime(allt, utc=True); win = np.asarray((tt >= WINDOW[0]) & (tt <= WINDOW[1]))
    allobs = cat(v4['observed_mask'], observed); share = allobs[win].mean(0)
    scored = sorted(st for st, x in zip(stations, share) if x >= 0.5)
    OUT.mkdir(parents=True, exist_ok=True); RUNS.mkdir(parents=True, exist_ok=True)
    arr = OUT/f'london_{NAME}_causal_arrays.npz'; tmp = OUT/f'london_{NAME}_causal_arrays.tmp.npz'
    np.savez_compressed(tmp, times_ns=allt, station_ids=v4['station_ids'], coordinates=v4['coordinates'], elevation_m=v4['elevation_m'],
                        features=cat(v4['features'], feats), observed_target=cat(v4['observed_target'], target), observed_mask=allobs,
                        input_observed_mask=cat(v4['input_observed_mask'], obs_in), input_anchor=cat(v4['input_anchor'], anchor),
                        wind_u=cat(v4['wind_u'], u), wind_v=cat(v4['wind_v'], w), feature_names=v4['feature_names'])
    tmp.replace(arr)
    out = dict(fit, protocol='docs/PROTOCOL_V4_FORWARD.md (London)' + (' dry run' if DRY else ''), periods=dict(fit['periods'], test=list(WINDOW)),
               scored_stations=dict(fit['scored_stations'], test=scored), v4_arrays_sha256=fit['arrays_sha256'], arrays_sha256=sha(arr),
               rebuild_checks=checks, new_rows=int(len(times) - n_old))
    (OUT/f'london_{NAME}_fit.json').write_text(json.dumps(out, indent=2) + '\n')
    frozen = json.loads((ROOT/'results/protocol_v4_backcast/frozen_models.json').read_text())['models']
    for a in ('lgbm', 'lgbm_departure'):
        (OUT/a).mkdir(exist_ok=True)
        for name, h in frozen[f'protocol_v4/{a}'].items():
            assert sha(V4/a/name) == h; shutil.copy2(V4/a/name, OUT/a/name)
    for f in ('VALIDATION_SELECTION.json', 'lgbm_grid.json', 'lgbm_seeds.json'):
        shutil.copy2(ROOT/'results/protocol_v4'/f, RUNS/f)
    print(json.dumps(dict(sha256=out['arrays_sha256'], new_rows=out['new_rows'], scored=len(scored)), indent=1))


if __name__ == '__main__':
    main()
