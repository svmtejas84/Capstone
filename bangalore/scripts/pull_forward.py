#!/usr/bin/env python3
"""Pull the Bengaluru forward window (london/docs/PROTOCOL_V4_FORWARD.md): stations and weather after 22 Dec 2026.

Run once, on or after 10 March 2027, by london/model/run_forward.sh. Stations: the public OpenAQ archive for the
15 v4 network locations (same reader and 15-minute correction as pull_stations_backcast.py), rows from
2026-12-23 00:00 UTC (the v4 API pull ends 22 Dec 23:30 UTC). Weather: Open-Meteo, same request as
pull_weather.py, local days 23 Dec 2026 to the day after --end. Nothing here summarises a value.
Run from bangalore/:  python scripts/pull_forward.py --end 2027-02-28
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pull_stations_backcast as B  # noqa: E402
import pull_weather as W  # noqa: E402

LOCATIONS = [5547, 5548, 5607, 6973, 6974, 6975, 6983, 6984, 2498781, 3409385, 3409388, 3409393, 6119271, 6146655, 6206921]
START = pd.Timestamp('2026-12-23T00:00:00Z')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--end', required=True); a = ap.parse_args()
    end = pd.Timestamp(a.end + 'T23:00:00Z')
    out = Path('data/raw/stations_forward'); B.PARTS = out/'archive_days'; B.PARTS.mkdir(parents=True, exist_ok=True)
    s = requests.Session(); meta = pd.read_parquet('data/raw/stations/meta.parquet'); names = dict(zip(meta.id.astype(int), meta.name))
    days = pd.date_range(START.tz_convert('Asia/Kolkata').normalize().tz_localize(None), end.tz_convert('Asia/Kolkata').tz_localize(None), freq='D')
    frames = []
    with ThreadPoolExecutor(8) as pool:
        for loc in LOCATIONS:
            ks = set()
            for y in sorted({d.year for d in days}):
                ks |= set(B.keys(s, loc, y))
            want = [k for k in ks if any(k.endswith(f'location-{loc}-{d:%Y%m%d}.csv.gz') for d in days)]
            frames += [B.to_layout(d, names) for d in pool.map(lambda k: B.day(s, k), sorted(want)) if len(d)]
            print(loc, len(want), 'days', flush=True)
    df = pd.concat(frames).sort_index(); t = df.index.tz_convert('UTC')
    df = df[(t >= START) & (t <= end + pd.Timedelta(minutes=59))]
    df.to_parquet(out/f"2026-12-23_to_{a.end}.parquet"); print('stations saved', len(df), flush=True)
    wend = (end.tz_convert('Asia/Kolkata') + pd.Timedelta(days=1)).strftime('%Y-%m-%d')
    w = W.fetch_year(0, '2026-12-23', wend); assert w is not None and w.notna().all().all(), 'weather incomplete'
    wd = Path('data/raw/weather_forward'); wd.mkdir(parents=True, exist_ok=True)
    W.save_parquet(w, wd/f'2026-12-23_to_{wend}.parquet')


if __name__ == '__main__':
    main()
