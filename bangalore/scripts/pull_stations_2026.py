#!/usr/bin/env python3
"""Pull 2026 station data (1 Jan to the given end date) for the protocol-v4 Bengaluru test, from the stations in
data/raw/stations/meta.parquet, with the same OpenAQ requests as pull_stations.py. Writes a new file and never
touches 2026_partial.parquet. Run from bangalore/:  python scripts/pull_stations_2026.py --end 2026-12-22
"""
import argparse
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pull_stations as ps  # noqa: E402


class Quiet:
    def update(self, *a, **k): pass
    def advance(self, *a, **k): pass
    def reset(self, *a, **k): pass


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--end', required=True); a = ap.parse_args()
    meta = pd.read_parquet(ps.META_PATH)
    out = ps.OUT_DIR/f"2026_to_{a.end.replace('-', '')}.parquet"
    frames = []
    for st in meta.to_dict('records'):
        st['sensors'] = {k: int(v) for k, v in (st['sensors'] or {}).items() if v is not None and v == v}
        df = ps.fetch_station_year(st, 2026, '2026-01-01', a.end, Quiet(), None, None)
        print(st['id'], st['name'], 0 if df is None else len(df), flush=True)
        if df is not None:
            frames.append(df)
        time.sleep(ps.RATE_DELAY)
    combined = pd.concat(frames).sort_index()
    ps.save_parquet(combined, out)
    print('saved', out, len(combined), combined.index.min(), combined.index.max())


if __name__ == '__main__':
    main()
