#!/usr/bin/env python3
"""Model arrays for one new city in the London layout (london/model/build_arrays.py), so every existing model runs
unchanged with LONDON_PROTOCOL=v4_<city>. Rules: multicity/PROTOCOL.md. Every fitted statistic uses training hours only.
  python multicity/build_arrays.py delhi|mumbai|lucknow|jaipur
"""
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
LONDON = ROOT.parent/'london'
PERIODS = {'train': ('2020-01-01T00:00:00Z', '2025-06-29T23:00:00Z'),
           'validation': ('2025-07-01T00:00:00Z', '2026-03-28T23:00:00Z'),
           'test': ('2026-04-01T00:00:00Z', '2026-11-30T23:00:00Z')}
TRAIN_START = {'matsue': '2023-08-01T00:00:00Z', 'nagoya': '2023-08-01T00:00:00Z', 'tokyo': '2023-08-01T00:00:00Z', 'osaka': '2023-08-01T00:00:00Z', 'bangkok': '2023-08-01T00:00:00Z'}  # amendment 3
BOUNDS = {'pm25': (0, 999), 'pm10': (0, 999), 'no2': (0, 500)}  # accepted if low < value < high, µg/m³ (0: see keep_zero)
NO2_PPB = 1.88                                                 # µg/m³ per ppb at 25 °C
STUCK = 24                                                     # hours of one repeated value that mark a stuck monitor
AGE_CAP = 168.0
S3 = 'openmeteo/data/copernicus_era5'
WEATHER = ['cds_era5_u10_m_s', 'cds_era5_v10_m_s', 'cds_era5_temperature_2m_k', 'cds_era5_relative_humidity_pct',
           'cds_era5_surface_pressure_pa', 'cds_era5_precipitation_1h_mm']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def drop_stuck(x):
    """Remove runs of STUCK or more consecutive observed hours with exactly the same value."""
    s = pd.Series(x); obs = s.dropna()
    run = (obs != obs.shift()).cumsum(); bad = obs.index[obs.groupby(run).transform('size') >= STUCK]
    s[bad] = np.nan
    return s.to_numpy(np.float32), len(bad)


def keep_zero(d):
    """A city that reports PM2.5 in whole µg/m³ (at least 95% of its training readings) keeps 0, which then means below
    0.5. Elsewhere 0 is an outage code and is rejected (amendments 1 and 3)."""
    v = d.value[(d.parameter == 'pm25') & (d.value > 0) & (pd.to_datetime(d.datetime, utc=True, format='ISO8601') <= pd.Timestamp(PERIODS['train'][1]))]
    return bool(np.isclose(v, v.round()).mean() >= 0.95)


def pollutants(net, times):
    out = {k: np.full((len(times), len(net)), np.nan, np.float32) for k in BOUNDS}; log = []; tables = []
    for r in net.itertuples():
        fr = []
        for loc in str(r.ids).split():
            p = ROOT/f'data/raw/openaq/{loc}.csv.gz'
            if p.stat().st_size:
                fr.append(pd.read_csv(p, compression='gzip', usecols=['datetime', 'parameter', 'units', 'value'], dtype=str))
        d = pd.concat(fr); d = d[d.parameter.isin(list(BOUNDS))]
        d['value'] = pd.to_numeric(d.value, errors='coerce')
        assert d.units.isin(['µg/m³', 'ppb', 'ppm']).all(), d.units.unique()
        assert not ((d.units != 'µg/m³') & (d.parameter != 'no2')).any()
        d.loc[d.units == 'ppb', 'value'] *= NO2_PPB; d.loc[d.units == 'ppm', 'value'] *= 1000*NO2_PPB
        tables.append(d)
    zero = keep_zero(pd.concat([d[d.parameter == 'pm25'] for d in tables])); log.append(dict(zero_kept_for_pm=zero))
    for j, (r, d) in enumerate(zip(net.itertuples(), tables)):
        lo, hi = d.parameter.map(lambda k: BOUNDS[k][0]), d.parameter.map(lambda k: BOUNDS[k][1])
        ok = ((d.value > lo) | (zero & (d.value == lo) & (d.parameter != 'no2'))) & (d.value < hi); n = len(d); d = d[ok]
        d['hour'] = (pd.to_datetime(d.datetime, utc=True, format='ISO8601') - pd.Timedelta('15min')).dt.floor('h')
        g = d.groupby(['parameter', 'hour']).value.mean()
        for k in BOUNDS:
            if k in g.index.get_level_values(0):
                x, stuck = drop_stuck(g[k].reindex(times).to_numpy())
                out[k][:, j] = x; log.append(dict(site=int(r.site), parameter=k, hours=int(np.isfinite(x).sum()), stuck_removed=stuck))
        log.append(dict(site=int(r.site), readings=n, rejected=int((~ok).sum())))
    return out, log


def weather(net, times, city):
    """ERA5 (Open-Meteo's public S3 copy), bilinear between the four nearest 0.25 degree cells, valid-time hours."""
    import fsspec
    import omfiles
    cache = ROOT/f'data/raw/era5_{city}.npz'
    names = ['wind_u_component_10m', 'wind_v_component_10m', 'temperature_2m', 'dew_point_2m', 'pressure_msl', 'precipitation']
    y, x = (net.lat.to_numpy() + 90)*4, (net.lon.to_numpy() + 180)*4
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int); wy, wx = y - y0, x - x0
    cells = sorted({(a + i, b + j) for a, b in zip(y0, x0) for i in (0, 1) for j in (0, 1)})
    if not cache.exists():
        epoch = lambda t: int(pd.Timestamp(t, tz='UTC').timestamp()//3600)
        files = [(f'year_{y}.om', epoch(f'{y}-01-01')) for y in (2020, 2021) if y >= times[0].year]
        files += [(f'chunk_{n}.om', n*504) for n in range(max(epoch('2022-01-01'), epoch(times[0].tz_localize(None)))//504, epoch(times[-1].tz_localize(None))//504 + 1)]
        t0 = epoch(times[0].tz_localize(None))

        def job(q):
            v, (f, start) = q
            for k in range(6):
                try:
                    r = omfiles.OmFileReader.from_fsspec(fsspec.filesystem('s3', anon=True), f'{S3}/{v}/{f}')
                    return v, start, np.stack([r[a, b, :] for a, b in cells], 1)
                except Exception as e:  # network hiccup: retry
                    err = e; time.sleep(2**k)
            raise err
        A = {v: np.full((len(times), len(cells)), np.nan, np.float32) for v in names}
        with ThreadPoolExecutor(16) as pool:  # year files first, so the chunks only fill the years after them
            for v, start, a in pool.map(job, [(v, f) for v in names for f in files]):
                i = np.arange(len(a)) + start - t0; ok = (i >= 0) & (i < len(times)); i, a = i[ok], a[ok]
                hole = ~np.isfinite(A[v][i]); A[v][i] = np.where(hole, a, A[v][i])
        tmp = cache.with_suffix('.tmp.npz'); np.savez_compressed(tmp, **A); tmp.replace(cache)
    A = dict(np.load(cache)); at = {c: k for k, c in enumerate(cells)}
    w = {}
    for v in names:
        w[v] = sum(A[v][:, [at[(a + i, b + j)] for a, b in zip(y0, x0)]]*((wy if i else 1 - wy)*(wx if j else 1 - wx))[None]
                   for i in (0, 1) for j in (0, 1))
        assert np.isfinite(w[v]).all(), f'{v}: ERA5 incomplete, {int((~np.isfinite(w[v])).any(1).sum())} hours'
    es = lambda c: np.exp(17.625*c/(243.04 + c))
    T = w['temperature_2m']; el = elevation(net, city)
    rh = np.clip(100*es(w['dew_point_2m'])/es(T), 0, 100)
    ps = w['pressure_msl']*(1 - 0.0065*el[None]/(T + 273.15 + 0.0065*el[None]))**5.257
    return dict(zip(WEATHER, (w['wind_u_component_10m'], w['wind_v_component_10m'], T + 273.15, rh, ps, w['precipitation']))), el


def elevation(net, city):
    """Copernicus DEM (90 m) at the station."""
    import fsspec
    import omfiles
    cache = ROOT/f'data/raw/dem_{city}.json'
    if not cache.exists():
        fs = fsspec.filesystem('s3', anon=True); out = []
        for r in net.itertuples():
            f = omfiles.OmFileReader.from_fsspec(fs, f'openmeteo/data/copernicus_dem90/static/lat_{int(np.floor(r.lat))}.om')
            out.append(float(f[int((r.lat % 1)*f.shape[0]), int((r.lon + 180)*f.shape[1]/360)]))
        cache.write_text(json.dumps(out))
    el = np.array(json.loads(cache.read_text()), np.float32); assert np.isfinite(el).all() and len(el) == len(net)
    return el


def main(city):
    PERIODS['train'] = (TRAIN_START.get(city, PERIODS['train'][0]), PERIODS['train'][1])
    from pyproj import Transformer
    net = pd.read_csv(ROOT/'coverage/network.csv'); net = net[net.city.str.lower() == city].sort_values('site').reset_index(drop=True)
    times = pd.date_range(PERIODS['train'][0], PERIODS['test'][1], freq='h')
    train = np.asarray(times <= pd.Timestamp(PERIODS['train'][1]))
    P, log = pollutants(net, times); W, el = weather(net, times, city)
    target = P['pm25']; observed = np.isfinite(target)
    chans, names, stats = [], [], {}
    for k in ('pm25', 'pm10', 'no2'):
        m = np.isfinite(P[k]); logv = np.log1p(P[k]); mu, sd = (float(np.nanmean(logv[train])), float(np.nanstd(logv[train]))) if m[train].any() else (0.0, 1.0)  # not measured
        stats[k] = dict(log1p_mean=mu, log1p_sd=sd)
        idx = np.maximum.accumulate(np.where(m, np.arange(len(times))[:, None], -10**6), 0)
        age = np.clip(np.arange(len(times))[:, None] - idx, 0, AGE_CAP)/AGE_CAP
        chans += [np.where(m, (logv - mu)/sd, 0.0), m.astype(np.float32), age]
        names += [f'{k}_value_z', f'{k}_valid', f'{k}_age_frac']
    lagged = len(chans)
    for k in WEATHER:
        w = W[k]; mu, sd = float(w[train].mean()), float(w[train].std())
        stats[k] = dict(mean=mu, sd=sd); chans.append((w - mu)/sd); names.append(k + '_z')
    chans.append(np.broadcast_to(((el - el.mean())/max(float(el.std()), 1e-6))[None], target.shape)); names.append('elevation_z')
    F = np.stack(chans, -1).astype(np.float32)
    F[1:, :, :lagged] = F[:-1, :, :lagged].copy(); F[0, :, :lagged] = 0.0      # row t holds the measurement of hour t-1
    input_observed = np.zeros_like(observed); input_observed[1:] = observed[:-1]
    smean = np.nanmean(target[train], 0).astype(np.float32)
    ff = pd.DataFrame(target).ffill().to_numpy(np.float32); anchor = np.empty_like(target); anchor[0] = smean
    anchor[1:] = np.where(np.isfinite(ff[:-1]), ff[:-1], smean[None])
    zone = int((net.lon.mean() + 180)//6) + 1
    x, y = Transformer.from_crs('EPSG:4326', f'EPSG:{32600 + zone}', always_xy=True).transform(net.lon.values, net.lat.values)
    assert np.isfinite(F).all() and np.isfinite(anchor).all()
    yt = target[train][observed[train]]; logy = np.log1p(yt)
    proto = f'v4_{city}'; out = LONDON/f'data/processed/model/protocol_{proto}'; runs = LONDON/f'results/protocol_{proto}'
    out.mkdir(parents=True, exist_ok=True); runs.mkdir(parents=True, exist_ok=True)
    A = dict(times_ns=times.as_unit('ns').asi8, station_ids=net.site.astype(str).to_numpy(str), coordinates=np.column_stack([x, y]).astype(np.float32),
             elevation_m=el, features=F, observed_target=target, observed_mask=observed, input_observed_mask=input_observed,
             input_anchor=anchor, wind_u=W[WEATHER[0]].astype(np.float32), wind_v=W[WEATHER[1]].astype(np.float32), feature_names=np.array(names))
    content = hashlib.sha256()
    for k in sorted(A):
        content.update(k.encode()); content.update(np.ascontiguousarray(A[k]).tobytes())
    arr = out/f'london_{proto}_causal_arrays.npz'; tmp = out/f'london_{proto}_causal_arrays.tmp.npz'
    np.savez_compressed(tmp, **A); tmp.replace(arr)
    fit = dict(protocol='multicity/PROTOCOL.md', periods=PERIODS, embargo_hours=24, history_hours=12, horizons=[1, 3, 6, 12, 24],
               feature_names=names, n_causally_lagged_channels=lagged, target_log1p_mean=float(logy.mean()), target_log1p_sd=float(logy.std()),
               target_train_sd=float(yt.std()), channel_stats_train_only=stats, stations=net.site.astype(str).tolist(),
               crs=f'EPSG:{32600 + zone}', scoring='every observed station-hour (Bengaluru rule)', arrays_sha256=sha(arr),
               content_sha256=content.hexdigest())
    (out/f'london_{proto}_fit.json').write_text(json.dumps(fit, indent=2) + '\n')
    # counts only: no summary of a validation or test value is printed or saved
    n = {k: int(observed[np.asarray((times >= pd.Timestamp(a)) & (times <= pd.Timestamp(b)))].sum()) for k, (a, b) in PERIODS.items()}
    s = dict(city=city, shape=list(F.shape), observed_station_hours=n, content_sha256=fit['content_sha256'], cleaning=log)
    (runs/'arrays_summary.json').write_text(json.dumps(s, indent=1) + '\n')
    print(json.dumps({k: v for k, v in s.items() if k != 'cleaning'}))


if __name__ == '__main__':
    main(sys.argv[1])
