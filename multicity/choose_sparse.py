#!/usr/bin/env python3
"""Choose the Japanese data-sparse city by the rule of PROTOCOL.md amendment 4, from timestamps only (no value column is
loaded). Replaces the Jaipur rows of coverage/network.csv; writes coverage/sparse_jp_*.csv.  python multicity/choose_sparse.py"""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from choose_rich import PERIODS, SHARE
from coverage import ROOT, group_sites, hours

MIN_STATIONS = 5
C = ROOT/'coverage'


def main():
    cap = pd.read_csv(C/'japan_capitals.csv'); cities = cap[cap.hourly_checked].city
    st = pd.read_csv(ROOT/'candidate_stations.csv'); st = group_sites(st[st.city.isin(cities)])
    with ProcessPoolExecutor(4) as ex:
        H = dict(ex.map(hours, st.location_id, chunksize=4))
    rows = []
    for (city, site), g in st.groupby(['city', 'site']):
        u = pd.DatetimeIndex([]).tz_localize('UTC')
        for i in g.location_id:
            u = u.union(H[i].get('pm25', u[:0]))
        r = dict(city=city, site=site, name=g.name.iloc[-1], ids=' '.join(map(str, g.location_id)), lat=g.lat.iloc[-1], lon=g.lon.iloc[-1])
        for k, (s, e) in PERIODS.items():
            s, e = pd.Timestamp(s, tz='UTC'), pd.Timestamp(e, tz='UTC'); r[k] = int(((u >= s) & (u <= e)).sum())
            r[f'{k}_share'] = round(r[k]/((e - s)//pd.Timedelta('1h') + 1), 4)
        rows.append(r)
    d = pd.DataFrame(rows); d['qualifies'] = (d[[f'{k}_share' for k in PERIODS]] >= SHARE).all(axis=1)
    d.to_csv(C/'sparse_jp_station_hours.csv', index=False)
    q = d[d.qualifies]
    s = d.groupby('city').agg(stations=('site', 'size')).join(q.groupby('city').agg(qualifying=('site', 'size'), train_station_hours=('train', 'sum'),
        validation_station_hours=('validation', 'sum'), test_station_hours=('test', 'sum'))).fillna(0).astype(int).reset_index()
    s = s.sort_values(['qualifying', 'train_station_hours']); pick = s[s.qualifying >= MIN_STATIONS].city.iloc[0]
    s['chosen'] = s.city == pick; s.to_csv(C/'sparse_jp_city_summary.csv', index=False); print(s.to_string(index=False))
    net = pd.read_csv(C/'network.csv'); net = net[~net.city.isin(['Jaipur', *cities])]
    pd.concat([net, q[q.city == pick][net.columns]]).to_csv(C/'network.csv', index=False)


if __name__ == '__main__':
    main()
