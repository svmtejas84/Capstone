#!/usr/bin/env python3
"""Protocol v3 network: which stations are model inputs and which are scored, from coverage masks only.

Reads only `pm25_target_valid` (and identity metadata) from the cleaned dataset,
never a concentration. Rules (docs/LONDON_PROTOCOL_V3.md, fixed before running):
  * in_network:        >= 25% valid ratified PM2.5 hours in train (2021-2023), so the
                       model has seen enough of a station to use it as an input.
  * scored_validation: in_network and >= 50% valid hours in 2024.
  * scored_test:       in_network and >= 50% valid hours in 2025.
  * Exact-coordinate aliases: only the one with more training coverage stays (v1 decision 3).
Writes results/protocol_<LONDON_PROTOCOL>/network.csv (v3 by default).
"""
import os
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = os.environ.get('LONDON_PROTOCOL', 'v3')  # v4 shifts every period one year later (docs/PROTOCOL_V4.md)
# v4 accepts provisional LAQN values too (pipeline/clean_rp.py)
CLEAN = ROOT/('data/processed/cleaned/london_pm25_rp' if PROTOCOL == 'v4' else 'data/processed/cleaned/london_pm25')
OUT = ROOT/f'results/protocol_{PROTOCOL}/network.csv'
PERIODS = {'v3': {'train': (2021, 2023), 'validation': (2024, 2024), 'test': (2025, 2025)},
           'v4': {'train': (2021, 2024), 'validation': (2025, 2025), 'test': (2026, 2026)}}[PROTOCOL]
LAST = {'v3': None, 'v4': '2026-10-31 23:00'}[PROTOCOL]  # v4 test ends with the last ERA5 month


def main():
    frames = [pq.read_table(CLEAN/f'year={y}'/f'london_pm25_clean_{y}.parquet',
                            columns=['source_station_id', 'utc_timestamp', 'pm25_target_valid']).to_pandas().assign(year=y)
              for y in range(2021, PERIODS['test'][1] + 1)]
    d = pd.concat(frames, ignore_index=True)
    if LAST:
        d = d[pd.to_datetime(d.utc_timestamp, utc=True) <= pd.Timestamp(LAST, tz='UTC')]
    cov = pd.DataFrame({k: d[d.year.between(a, b)].groupby('source_station_id').pm25_target_valid.mean()
                        for k, (a, b) in PERIODS.items()}).fillna(0).rename(columns=lambda k: f'valid_share_{k}')
    ident = pd.read_csv(ROOT/'results/l1a/station_identity_register.csv').set_index('source_site_code')
    cov = cov.join(ident[['site_name', 'site_type', 'latitude', 'longitude', 'provisional_coordinate_location_id']])
    cov['in_network'] = cov.valid_share_train >= 0.25
    # exact-coordinate aliases: keep the better-covered one
    for _, g in cov[cov.in_network].groupby('provisional_coordinate_location_id'):
        if len(g) > 1:
            drop = g.sort_values('valid_share_train', ascending=False).index[1:]
            cov.loc[drop, 'in_network'] = False; cov.loc[drop, 'note'] = 'coordinate alias of ' + g.valid_share_train.idxmax()
    cov['scored_validation'] = cov.in_network & (cov.valid_share_validation >= 0.5)
    cov['scored_test'] = cov.in_network & (cov.valid_share_test >= 0.5)
    cov.index.name = 'site_code'
    OUT.parent.mkdir(parents=True, exist_ok=True)
    net = cov[cov.in_network]
    net.round(4).to_csv(OUT)  # the array builder reads every row as a network station
    cov.round(4).to_csv(OUT.with_name('network_all_sites.csv'))
    print(f'{len(cov)} sites; network {len(net)}; scored validation {int(net.scored_validation.sum())}; '
          f'scored test {int(net.scored_test.sum())}')
    print(cov.sort_values('valid_share_train', ascending=False).round(2).to_string())


if __name__ == '__main__':
    main()
