#!/usr/bin/env python3
"""Apply the network and city rules of PROTOCOL.md to coverage/station_hours.csv (counts only, no readings).
Writes coverage/network.csv (the stations of the four chosen cities) and coverage/city_summary.csv."""
from pathlib import Path

import pandas as pd

C = Path(__file__).resolve().parent/'coverage'
MIN_TRAIN, MIN_VAL, MIN_TEST = 2000, 1626, 1464  # hours; the last two are 25% of the period
d = pd.read_csv(C/'station_hours.csv')
d['network'] = (d.train >= MIN_TRAIN) & (d.validation >= MIN_VAL) & (d.test >= MIN_TEST)
n = d[d.network]
s = n.groupby('city').agg(stations=('site', 'size'), train_station_hours=('train', 'sum'), validation_station_hours=('validation', 'sum'),
                          test_station_hours=('test', 'sum')).reset_index().sort_values(['stations', 'train_station_hours'])
s['candidate'] = ['rich' if k >= 30 else 'sparse' if 5 <= k <= 15 else 'excluded' for k in s.stations]
s['chosen'] = False
s.loc[s[s.candidate == 'sparse'].index[:2], 'chosen'] = True          # fewest stations; ties: fewest training station-hours
s.loc[s[s.candidate == 'rich'].index[::-1][:2], 'chosen'] = True      # most stations
s.to_csv(C/'city_summary.csv', index=False)
n[n.city.isin(s[s.chosen].city)].drop(columns='network').to_csv(C/'network.csv', index=False)
print(s.to_string(index=False))
