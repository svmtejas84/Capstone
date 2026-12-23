#!/usr/bin/env python3
"""Pull 2026 station data for the protocol-v4 Bengaluru test (london/docs/PROTOCOL_V4.md).

Two problems with reusing pull_stations.py, found on 23 Dec 2026:
  * OpenAQ v3 ignores `date_from`/`date_to`; the parameters are `datetime_from`/`datetime_to`. With the old names
    every request starts at the sensor's first record (2016-2018), so a capped pull never reaches 2026.
  * Several sensor ids in meta.parquet stopped reporting in 2018-2022. The current sensor of every location is
    listed in data/raw/stations/sensors_current_20261223.csv (from /v3/locations/{id}/sensors).
This script uses the current sensors and the correct parameter names, retries timeouts with backoff instead of
skipping pages, and writes a new file (never touching 2026_partial.parquet) in the pull_stations.py layout.
Run from bangalore/:  python scripts/pull_stations_2026.py --end 2026-12-22
"""
import argparse
import os
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

OUT_DIR = Path('data/raw/stations')
SENSORS = OUT_DIR/'sensors_current_20261223.csv'
PARAMS = ['no2', 'so2', 'pm25', 'pm10', 'co']
PAGE_LIMIT = 1000


def get(session, url, params, label, tries=8):
    for attempt in range(1, tries + 1):
        try:
            r = session.get(url, params=params, timeout=90)
            if r.status_code == 200:
                return r.json()
            print(f'  {label}: HTTP {r.status_code} (attempt {attempt})', flush=True)
            if r.status_code == 404:
                return None
        except requests.RequestException as e:
            print(f'  {label}: {type(e).__name__} (attempt {attempt})', flush=True)
        time.sleep(min(120, 5*2**attempt))
    raise RuntimeError(f'{label}: gave up after {tries} attempts')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--end', required=True); a = ap.parse_args()
    load_dotenv('.env')
    s = requests.Session(); s.headers['X-API-Key'] = os.environ['OPENAQ_API_KEY']
    sensors = pd.read_csv(SENSORS, dtype={'first': str, 'last': str})
    sensors = sensors[sensors.param.isin(PARAMS) & (sensors['last'].fillna('') >= '2026-01-01')]
    out = OUT_DIR/f"2026_to_{a.end.replace('-', '')}.parquet"
    parts = OUT_DIR/'pull_2026_parts'; parts.mkdir(exist_ok=True)
    months = pd.date_range('2026-01-01', a.end, freq='MS')
    for rec in sensors.to_dict('records'):
        for m0 in months:  # one month per request keeps page numbers low (deep pages time out)
            part = parts/f"{rec['sensor']}_{m0:%Y%m}.parquet"
            if part.exists():
                continue
            m1 = min(m0 + pd.offsets.MonthEnd(0), pd.Timestamp(a.end))
            rows, page = [], 1
            while True:
                q = dict(datetime_from=f'{m0:%Y-%m-%d}T00:00:00Z', datetime_to=f'{m1:%Y-%m-%d}T23:59:59Z', limit=PAGE_LIMIT, page=page)
                d = get(s, f"https://api.openaq.org/v3/sensors/{rec['sensor']}/measurements", q,
                        f"{rec['name']} {rec['param']} {m0:%Y-%m} p{page}")
                res = (d or {}).get('results', [])
                rows += [dict(time=r['period']['datetimeFrom']['local'], parameter=rec['param'], value=r.get('value'),
                              unit=r['parameter']['units'], station_id=rec['location'], station_name=rec['name']) for r in res]
                if len(res) < PAGE_LIMIT:
                    break
                page += 1; time.sleep(1)
            pd.DataFrame(rows, columns=['time', 'parameter', 'value', 'unit', 'station_id', 'station_name']).to_parquet(part)
            time.sleep(1)
        print(rec['location'], rec['name'], rec['param'], 'done', flush=True)
    rows = pd.concat([pd.read_parquet(f) for f in sorted(parts.glob('*.parquet'))]).to_dict('records')
    df = pd.DataFrame(rows)
    df['time'] = pd.to_datetime(df['time'], utc=True).dt.tz_convert('Asia/Kolkata')
    df = df.set_index('time').sort_index()
    assert df.index.min() >= pd.Timestamp('2026-01-01', tz='UTC'), df.index.min()
    df.to_parquet(out)
    print('saved', out, len(df), df.index.min(), df.index.max(), flush=True)


if __name__ == '__main__':
    main()
