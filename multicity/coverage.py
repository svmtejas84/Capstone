#!/usr/bin/env python3
"""Hourly PM2.5 coverage of every candidate station, from timestamps only.

The value column is never loaded (usecols below), so no reading is seen before the protocol is committed. Hours are UTC,
floor(archive timestamp - 15 min), as for Bengaluru. Locations with the same site name and operator within 3 km are one
station (OpenAQ gave several monitors a new id over the years).
Writes coverage/station_hours.csv: valid hours per station and split.
"""
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
PERIODS = {'train': ('2020-01-01', '2025-06-29 23:00'), 'validation': ('2025-07-01', '2026-03-28 23:00'),
           'test': ('2026-04-01', '2026-11-30 23:00')}


def site_key(name):
    return re.sub(r'[^a-z0-9]', '', re.sub(r'-\s*\d+$', '', name.strip()).lower())


def group_sites(st):
    st = st.reset_index(drop=True); st['key'] = st.name.map(site_key); st['site'] = -1
    for i, r in st.iterrows():
        for j in range(i):
            q = st.loc[j]
            km = np.hypot((r.lat - q.lat)*111.2, (r.lon - q.lon)*111.2*np.cos(np.radians(r.lat)))
            if r.city == q.city and r.key == q.key and km <= 3:
                st.loc[i, 'site'] = q.site; break
        else:
            st.loc[i, 'site'] = r.location_id
    return st


def hours(loc):
    p = ROOT/f'data/raw/openaq/{loc}.csv.gz'
    if not p.stat().st_size:
        return loc, {}
    d = pd.read_csv(p, compression='gzip', usecols=['datetime', 'parameter'], dtype=str)
    d = d[d.parameter.isin(['pm25', 'pm10', 'no2'])]
    t = (pd.to_datetime(d.datetime, utc=True, format='ISO8601') - pd.Timedelta('15min')).dt.floor('h')
    return loc, {k: pd.DatetimeIndex(g.unique()) for k, g in t.groupby(d.parameter)}


def main():
    st = group_sites(pd.read_csv(ROOT/'candidate_stations.csv'))
    st = st[[(ROOT/f'data/raw/openaq/{i}.csv.gz').exists() for i in st.location_id]]
    with ProcessPoolExecutor(4) as ex:
        H = dict(ex.map(hours, st.location_id, chunksize=4))
    rows = []
    for (city, site), g in st.groupby(['city', 'site']):
        u = pd.DatetimeIndex([]).tz_localize('UTC')
        for i in g.location_id:
            u = u.union(H[i].get('pm25', u[:0]))
        r = dict(city=city, site=site, name=g.name.iloc[-1], ids=' '.join(map(str, g.location_id)), lat=g.lat.iloc[-1], lon=g.lon.iloc[-1])
        for k, (a, b) in PERIODS.items():
            r[k] = int(((u >= pd.Timestamp(a, tz='UTC')) & (u <= pd.Timestamp(b, tz='UTC'))).sum())
        rows.append(r)
    out = ROOT/'coverage'; out.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(out/'station_hours.csv', index=False)
    print(pd.DataFrame(rows).drop(columns=['ids', 'lat', 'lon']).to_string())


if __name__ == '__main__':
    main()
