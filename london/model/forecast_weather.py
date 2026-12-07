#!/usr/bin/env python3
"""Protocol v3 weather sensitivity: replace ERA5 inputs with weather a forecaster could actually have had.

Every v3 model was trained with ERA5 reanalysis ("perfect weather"). ERA5 is
published about five days late and is a best estimate made with hindsight, so
in real use a model would see weather forecasts instead. This script builds two
alternative v3 arrays in which, for 2024-25, the six weather channels (and the
wind used for the penalty masks) come from ECMWF IFS 0.25° forecasts archived
by Open-Meteo (CC BY 4.0), interpolated to each station exactly like ERA5
(bilinear on the 0.25° grid, u/v interpolated as components):

  ifs_stitched  each hour from the most recent IFS run (lead 0-~6 h): the
                closest thing to a live analysis (Historical Forecast API).
  ifs_day1      each hour from the run made the previous day (lead 24-~30 h):
                a conservative "yesterday's forecast" (Previous Runs API).

Calibration: each station's mean IFS-minus-ERA5 offset on March-December 2024
is removed (all but precipitation), as an operator could do before 2025.

Nothing else changes: same pollutant channels, same scaling (2021-23 ERA5
statistics), same scored pairs. The frozen v3 models are then rescored on 2025
with LONDON_WEATHER=<name>; no model is refitted and no setting is re-chosen.

Usage: python london/model/forecast_weather.py            (fetch + build both)
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed/model/protocol_v3'
RAW = ROOT/'data/raw/meteorology/forecast_openmeteo'
NETWORK = ROOT/'results/protocol_v3/network.csv'
LATS, LONS = [51.25, 51.5, 51.75], [-0.5, -0.25, 0.0, 0.25]
START, END = '2024-01-01', '2025-12-31'
VARS = ['temperature_2m', 'relative_humidity_2m', 'surface_pressure', 'precipitation', 'wind_speed_10m', 'wind_direction_10m']
SOURCES = {
    'ifs_stitched': ('https://historical-forecast-api.open-meteo.com/v1/forecast', ''),
    'ifs_day1': ('https://previous-runs-api.open-meteo.com/v1/forecast', '_previous_day1'),
}
CHANNELS = ['cds_era5_u10_m_s', 'cds_era5_v10_m_s', 'cds_era5_temperature_2m_k', 'cds_era5_relative_humidity_pct',
            'cds_era5_surface_pressure_pa', 'cds_era5_precipitation_1h_mm']


def fetch(name):
    url, suffix = SOURCES[name]
    out = RAW/f'{name}_{START}_{END}.json'
    if out.exists():
        return json.loads(out.read_text())
    nodes = [(a, o) for a in LATS for o in LONS]
    params = dict(latitude=','.join(str(a) for a, _ in nodes), longitude=','.join(str(o) for _, o in nodes),
                  start_date=START, end_date=END, hourly=','.join(v + suffix for v in VARS), wind_speed_unit='ms',
                  models='ecmwf_ifs025', timezone='GMT')
    for attempt in range(4):
        r = requests.get(url, params=params, timeout=300, headers={'User-Agent': 'academic-research-client/1.0'})
        if r.ok:
            break
        time.sleep(10*2**attempt)
    r.raise_for_status()
    out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(r.content)
    return r.json()


def node_frames(payload, suffix):
    """One frame per grid node: u, v, T (K), RH, p (Pa), precip (mm), indexed by UTC hour."""
    frames = {}
    for loc in payload:
        h = loc['hourly']; t = pd.to_datetime(h['time'], utc=True)
        s, d = np.array(h['wind_speed_10m' + suffix], float), np.deg2rad(np.array(h['wind_direction_10m' + suffix], float))
        f = pd.DataFrame({'cds_era5_u10_m_s': -s*np.sin(d), 'cds_era5_v10_m_s': -s*np.cos(d),
                          'cds_era5_temperature_2m_k': np.array(h['temperature_2m' + suffix], float) + 273.15,
                          'cds_era5_relative_humidity_pct': np.array(h['relative_humidity_2m' + suffix], float),
                          'cds_era5_surface_pressure_pa': np.array(h['surface_pressure' + suffix], float)*100,
                          'cds_era5_precipitation_1h_mm': np.array(h['precipitation' + suffix], float)}, index=t)
        frames[(round(loc['latitude'], 2), round(loc['longitude'], 2))] = f
    return frames


def snap(frames):
    """Open-Meteo reports the grid cell it used; map each to the nominal 0.25° node."""
    out = {}
    for (a, o), f in frames.items():
        key = (min(LATS, key=lambda x: abs(x - a)), min(LONS, key=lambda x: abs(x - o)))
        assert abs(key[0] - a) < 0.13 and abs(key[1] - o) < 0.13 and key not in out, (a, o)
        out[key] = f
    assert len(out) == len(LATS)*len(LONS)
    return out


def to_stations(frames, lat, lon):
    """Bilinear weights on the 0.25° grid, as in scripts/d4_cds_process.bilinear_mapping."""
    j = min(max(int(np.searchsorted(LATS, lat)), 1), len(LATS) - 1); i = min(max(int(np.searchsorted(LONS, lon)), 1), len(LONS) - 1)
    y0, y1, x0, x1 = LATS[j-1], LATS[j], LONS[i-1], LONS[i]
    fy, fx = (lat - y0)/(y1 - y0), (lon - x0)/(x1 - x0)
    return (frames[(y0, x0)]*(1-fy)*(1-fx) + frames[(y0, x1)]*(1-fy)*fx + frames[(y1, x0)]*fy*(1-fx) + frames[(y1, x1)]*fy*fx)


def build(name):
    suffix = SOURCES[name][1]
    frames = snap(node_frames(fetch(name), suffix))
    base = np.load(DATA/'london_v3_causal_arrays.npz'); fit = json.loads((DATA/'london_v3_fit.json').read_text())
    z = {k: base[k] for k in base.files}
    times = pd.DatetimeIndex(pd.to_datetime(z['times_ns'], utc=True))
    net = pd.read_csv(NETWORK).set_index('site_code').loc[z['station_ids']]
    feats = z['features'].copy(); names = fit['feature_names']
    report = {}
    for s, code in enumerate(z['station_ids']):
        w = to_stations(frames, float(net.loc[code, 'latitude']), float(net.loc[code, 'longitude'])).reindex(times)
        rows = np.flatnonzero(w.notna().all(axis=1).to_numpy())  # hours with a complete forecast (2024 Feb on)
        for c in CHANNELS:
            st = fit['channel_stats_train_only'][c]
            feats[rows, s, names.index(c + '_z')] = (w[c].to_numpy()[rows] - st['mean'])/st['sd']
        z['wind_u'][rows, s] = w['cds_era5_u10_m_s'].to_numpy()[rows]; z['wind_v'][rows, s] = w['cds_era5_v10_m_s'].to_numpy()[rows]
        report[str(code)] = int(len(rows))
    test = np.asarray(times.year == 2025)
    # Calibration a real operator could do before 2025: remove each station's mean IFS-minus-ERA5 offset,
    # estimated on March-December 2024 (validation year, complete forecast coverage). This matters most for
    # surface pressure, where Open-Meteo reports pressure at its own terrain height, a constant shift of about
    # half a training SD. Precipitation is left as forecast (an additive shift would create negative rain).
    calib = np.asarray((times.year == 2024) & (times.month >= 3))
    offsets = {}
    for c in CHANNELS[:5]:
        k = names.index(c + '_z')
        off = (feats[calib, :, k] - base['features'][calib, :, k]).mean(0)
        rows = np.asarray(times.year >= 2024)
        feats[rows, :, k] -= off[None, :]
        if c in ('cds_era5_u10_m_s', 'cds_era5_v10_m_s'):
            wind = z['wind_u'] if c == 'cds_era5_u10_m_s' else z['wind_v']
            wind[rows] -= (off*fit['channel_stats_train_only'][c]['sd'])[None, :]
        offsets[c] = [round(float(x), 4) for x in off]
    replaced_2025 = {k: v for k, v in report.items()}
    # every 2025 hour must be replaced, or the test would silently mix weather sources
    n2025 = int(test.sum())
    hours_2025 = {code: int(np.isin(np.flatnonzero(test), np.flatnonzero(
        to_stations(frames, float(net.loc[code, 'latitude']), float(net.loc[code, 'longitude'])).reindex(times).notna().all(axis=1).to_numpy())).sum())
        for code in z['station_ids']}
    assert all(v == n2025 for v in hours_2025.values()), hours_2025
    z['features'] = feats
    out = DATA/f'london_v3_causal_arrays_{name}.npz'
    np.savez_compressed(out, **z)
    meta = dict(weather=name, source=SOURCES[name][0], model='ecmwf_ifs025 via Open-Meteo (CC BY 4.0)', period=[START, END],
                replaced_hours_per_station=replaced_2025, all_2025_hours_replaced=True,
                calibration='per-station mean offset vs ERA5 on 2024-03..12 removed (not precipitation), z units', offsets_z=offsets,
                sha256=hashlib.sha256(out.read_bytes()).hexdigest(), base_arrays_sha256=fit['arrays_sha256'])
    (DATA/f'london_v3_weather_{name}.json').write_text(json.dumps(meta, indent=2) + '\n')
    # how far each forecast is from ERA5 on 2025 (in training-SD units), for the report
    diff = {c: float(np.abs(feats[test][:, :, names.index(c + '_z')] - base['features'][test][:, :, names.index(c + '_z')]).mean())
            for c in CHANNELS}
    print(json.dumps(dict(weather=name, sha256=meta['sha256'][:16], mean_abs_diff_vs_era5_2025_sd_units=diff)))
    return meta


if __name__ == '__main__':
    for name in SOURCES:
        build(name)
