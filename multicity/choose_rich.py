#!/usr/bin/env python3
"""Choose the data-rich pair by the rule of PROTOCOL.md amendment 3, from timestamps only (no value column is loaded).
Appends the pair to coverage/network.csv (Delhi and Mumbai rows removed); writes coverage/rich_*.csv.
  python multicity/choose_rich.py Tokyo Osaka Nagoya Bangkok"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from coverage import ROOT, group_sites, hours

PERIODS = {'train': ('2023-08-01', '2025-06-29 23:00'), 'validation': ('2025-07-01', '2026-03-28 23:00'), 'test': ('2026-04-01', '2026-11-30 23:00')}
CENTRE = {'Nagoya': (35.17, 136.90, 'JP'), 'Tokyo': (35.68, 139.70, 'JP'), 'Osaka': (34.68, 135.50, 'JP'), 'Bangkok': (13.75, 100.55, 'TH')}
SHARE, MIN_STATIONS, CAP = 0.75, 30, 50


def main(cities):
    st = pd.read_csv(ROOT/'candidate_stations.csv'); st = group_sites(st[st.city.isin(cities)])
    with ProcessPoolExecutor(4) as ex:
        H = dict(ex.map(hours, st.location_id, chunksize=4))
    rows = []
    for (city, site), g in st.groupby(['city', 'site']):
        u = pd.DatetimeIndex([]).tz_localize('UTC')
        for i in g.location_id:
            u = u.union(H[i].get('pm25', u[:0]))
        a, o, _ = CENTRE[city]; la, lo = g.lat.iloc[-1], g.lon.iloc[-1]
        r = dict(city=city, site=site, name=g.name.iloc[-1], ids=' '.join(map(str, g.location_id)), lat=la, lon=lo,
                 km=round(float(np.hypot((la - a)*111.2, (lo - o)*111.2*np.cos(np.radians(a)))), 2))
        for k, (s, e) in PERIODS.items():
            s, e = pd.Timestamp(s, tz='UTC'), pd.Timestamp(e, tz='UTC'); n = int(((u >= s) & (u <= e)).sum())
            r[k] = n; r[f'{k}_share'] = round(n/((e - s)//pd.Timedelta('1h') + 1), 4)
        rows.append(r)
    d = pd.DataFrame(rows); shares = [f'{k}_share' for k in PERIODS]
    d['qualifies'] = (d[shares] >= SHARE).all(axis=1)
    C = ROOT/'coverage'; d.to_csv(C/'rich_station_hours.csv', index=False)
    s = d.groupby('city').agg(stations=('site', 'size'), qualifying=('qualifies', 'sum'), **{f'median_{k}': (k, 'median') for k in shares}).reset_index()
    s['country'] = [CENTRE[c][2] for c in s.city]; s = s.sort_values('qualifying', ascending=False)
    ok = s[s.qualifying >= MIN_STATIONS]; first = ok.drop_duplicates('country')
    pick = list(first.city[:2]); pick += [c for c in ok.city if c not in pick][:2 - len(pick)]
    s['chosen'] = s.city.isin(pick); s.to_csv(C/'rich_city_summary.csv', index=False); print(s.to_string(index=False))
    n = d[d.qualifies & d.city.isin(pick)].sort_values('km').groupby('city').head(CAP).sort_values(['city', 'site'])
    old = pd.read_csv(C/'network.csv'); old = old[old.city.isin(['Jaipur', 'Lucknow'])]
    pd.concat([old, n[old.columns]]).to_csv(C/'network.csv', index=False)
    print(n.groupby('city').agg(stations=('site', 'size'), train=('train', 'sum'), validation=('validation', 'sum'), test=('test', 'sum'), max_km=('km', 'max')))


if __name__ == '__main__':
    main(sys.argv[1:])
