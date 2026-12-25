#!/usr/bin/env python3
"""Pull Bengaluru 2019-2021 station data for the backcast confirmation (london/docs/PROTOCOL_V4_BACKCAST.md).

No earlier round used any Bengaluru value before 2022. On 25 Dec 2026 the OpenAQ v3 API rejected the project key
(HTTP 401), so this script reads the public OpenAQ archive instead (s3://openaq-data-archive, anonymous HTTPS, one
gzipped CSV per location-day). The archive holds the same measurements as the API with the timestamp 15 minutes
later (checked against the 2022 API pull before any pre-2022 file was read; see --check), so 15 minutes are
subtracted to reproduce the API's period start. On the rows both sources hold, 96.7% of values are identical
(January 2022); the archive also holds rows the API pull lacked, and the other way round. Only the eight network locations with sensors before 2022 are pulled.
Output: data/raw/stations_backcast/2019_2021.parquet in the pull_stations.py layout.
Run from bangalore/:  python scripts/pull_stations_backcast.py [--check]
"""
import argparse
import io
import re
import time
from pathlib import Path

import pandas as pd
import requests

BUCKET = 'https://openaq-data-archive.s3.amazonaws.com'
LOCATIONS = [5547, 5548, 5607, 6973, 6974, 6975, 6983, 6984]
PARAMS = ['no2', 'so2', 'pm25', 'pm10', 'co']
OUT = Path('data/raw/stations_backcast'); PARTS = OUT/'archive_days'
SHIFT = pd.Timedelta(minutes=15)


def get(session, url, params=None, tries=6):
    for attempt in range(1, tries + 1):
        try:
            r = session.get(url, params=params, timeout=90)
            if r.status_code in (200, 404):
                return r
        except requests.RequestException:
            pass
        time.sleep(min(60, 3*2**attempt))
    raise RuntimeError(f'gave up: {url}')


def keys(session, location, year):
    out, token = [], None
    while True:
        q = {'list-type': '2', 'prefix': f'records/csv.gz/locationid={location}/year={year}/'}
        if token:
            q['continuation-token'] = token
        x = get(session, BUCKET + '/', q).text
        out += re.findall(r'<Key>([^<]+)</Key>', x)
        m = re.search(r'<NextContinuationToken>([^<]+)</NextContinuationToken>', x)
        if not m:
            return out
        token = m.group(1)


def day(session, key):
    part = PARTS/Path(key).name.replace('.csv.gz', '.parquet')
    if not part.exists():
        r = get(session, f'{BUCKET}/{key}')
        df = pd.read_csv(io.BytesIO(r.content), compression='gzip') if r.status_code == 200 else pd.DataFrame()
        df.to_parquet(part)
    return pd.read_parquet(part)


def to_layout(df, names):
    df = df[df.parameter.isin(PARAMS)]
    t = pd.to_datetime(df.datetime, utc=True) - SHIFT
    return pd.DataFrame({'parameter': df.parameter.values, 'value': df.value.values, 'unit': df.units.values,
                         'station_id': df.location_id.values.astype('int64'),
                         'station_name': df.location_id.map(names).values,
                         'sensor_id': df.sensors_id.values.astype(float)},
                        index=pd.DatetimeIndex(t).tz_convert('Asia/Kolkata').rename('time'))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true'); a = ap.parse_args()
    s = requests.Session(); OUT.mkdir(parents=True, exist_ok=True); PARTS.mkdir(parents=True, exist_ok=True)
    meta = pd.read_parquet('data/raw/stations/meta.parquet'); names = dict(zip(meta.id.astype(int), meta.name))
    if a.check:  # January 2022 (training period, already pulled from the API): archive vs API, row by row
        api = pd.read_parquet('data/raw/stations_v4/2022.parquet').sort_index().loc[:'2022-01-31']
        arc = pd.concat([to_layout(day(s, k), names) for loc in LOCATIONS for k in keys(s, loc, 2022) if '/month=01/' in k])
        rows = lambda d: d[d.station_id.isin(LOCATIONS)].assign(t=lambda q: q.index.tz_convert('UTC')).set_index(
            ['station_id', 'parameter', 't']).value.pipe(lambda v: v[~v.index.duplicated()])
        x, y = rows(api), rows(arc); both = x.index.intersection(y.index)
        print(f'API rows {len(x)}, archive rows {len(y)}, shared {len(both)}, '
              f'identical {(abs(x[both] - y[both]) < 1e-6).mean():.4f}', flush=True)
        return
    from concurrent.futures import ThreadPoolExecutor
    frames = []
    with ThreadPoolExecutor(8) as pool:
        for loc in LOCATIONS:
            for year in (2019, 2020, 2021):
                ks = keys(s, loc, year)
                frames += [to_layout(d, names) for d in pool.map(lambda k: day(s, k), ks) if len(d)]
                print(loc, year, len(ks), 'days', flush=True)
    df = pd.concat(frames).sort_index()
    df = df.loc[(df.index >= pd.Timestamp('2019-01-01', tz='Asia/Kolkata')) & (df.index < pd.Timestamp('2022-01-01', tz='Asia/Kolkata'))]
    df.to_parquet(OUT/'2019_2021.parquet')
    print('saved', len(df), df.index.min(), df.index.max(), df.groupby(['station_id', 'parameter']).size().unstack(), flush=True)


if __name__ == '__main__':
    main()
