#!/usr/bin/env python3
"""London forward-window dataset (docs/PROTOCOL_V4_FORWARD.md).

LAQN: the 6 Dec 2026 station-year files that protocol v4 used are kept for every hour they cover; a new pull (run
once, on or after 10 March 2027, through pipeline/laqn.py's fetch) only adds the hours after them (2026 after the
6 Dec file's last row, and 2027 to the end of February). Rows up to 31 Oct 2026 therefore come from exactly the
raw values v4 used, which build_arrays_forward.py checks. ERA5: Nov 2026 - Feb 2027 with the v4 request
(era5_backcast.main with its own job file). Clean: clean.build, R and P accepted (the v4 rules), 2026-2027, into
data/processed/cleaned/london_pm25_rp_forward[_dry]/.
--dry-run: no new LAQN pull, ERA5 for Nov 2026 only, data to 30 Nov 2026 (no forward-window hour).
  cd london/pipeline && PYTHONPATH=../.deps python forward_data.py all [--dry-run]
"""
import copy
import csv
import io
import json
import sys
from datetime import date
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clean  # noqa: E402
import era5_backcast  # noqa: E402
from common import LAQN_RAW, ROOT, load_config, load_state, sha256  # noqa: E402
from laqn import HEADER, fetch_one, site_species  # noqa: E402

DRY = '--dry-run' in sys.argv
NETWORK = ROOT/'data/processed/model/protocol_v4/london_v4_fit.json'
OUT = ROOT/('data/processed/cleaned/london_pm25_rp_forward_dry' if DRY else 'data/processed/cleaned/london_pm25_rp_forward')
MERGED = ROOT/'data/raw/laqn_forward'
ENTRIES = ROOT/'data/pipeline/laqn_forward.json'
PULL_DAY = date(2027, 3, 1)  # fetch end (exclusive): the window ends 28 Feb 2027 23:00 UTC


def config():
    c = copy.deepcopy(load_config())
    c['stations'] = json.loads(NETWORK.read_text())['stations']; c['start_year'] = 2026; c['cleaning']['accepted_qa'] = ['R', 'P']
    return c


def v4_files(c):
    """The station-year 2026 files protocol v4 cleaned (the main pipeline checkpoint)."""
    st = load_state()['laqn']
    return {s: st[f'{s}:2026'] for s in c['stations'] if f'{s}:2026' in st}


def pull(c):
    entries = json.loads(ENTRIES.read_text()) if ENTRIES.exists() else {}
    for site, species in site_species(c).items():
        for year in (2026, 2027):
            key = f'{site}:{year}'
            if key not in entries:
                try:
                    entries[key] = fetch_one(site, species, year, c, PULL_DAY)
                except Exception as exc:
                    entries[key] = dict(error=repr(exc))
                ENTRIES.write_text(json.dumps(entries, indent=1)); print(key, entries[key].get('rows_with_value', entries[key].get('error')), flush=True)
    return entries


def merged_files(c, entries):
    """2026: the v4 file's rows, then the new pull's rows after the v4 file's end; 2027: the new pull."""
    old = v4_files(c); files = []
    MERGED.mkdir(parents=True, exist_ok=True)
    for site in c['stations']:
        if site in old:
            rows = list(csv.DictReader(io.StringIO((ROOT/old[site]['file']).read_text())))
            last = rows[-1]['ReadingDateTime'] if rows else None
            new = entries.get(f'{site}:2026', {})
            if 'file' in new:
                stamp = lambda r: (r['ReadingDateTime'][6:10], r['ReadingDateTime'][3:5], r['ReadingDateTime'][:2], r['ReadingDateTime'][11:])
                cut = stamp(rows[-1]); rows += [r for r in csv.DictReader(io.StringIO((ROOT/new['file']).read_text())) if stamp(r) > cut]
            target = MERGED/f'{site}_2026_{"dry" if DRY else "forward"}.csv'
            with target.open('w', newline='') as h:
                w = csv.DictWriter(h, fieldnames=HEADER.split(','), lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
            end = new['end_exclusive'] if 'file' in new else old[site]['end_exclusive']
            files.append((site, 2026, dict(file=str(target.relative_to(ROOT)), sha256=sha256(target), end_exclusive=end, v4_last=last)))
        e = entries.get(f'{site}:2027', {})
        if 'file' in e:
            files.append((site, 2027, e))
    return files


def build(c, files):
    clean.latest_laqn = lambda state, config: files
    out, _ = clean.build(c, {})
    end = clean.pd.Timestamp('2026-12-01' if DRY else '2027-03-01', tz='UTC')
    out = out[out.utc_timestamp < end]
    for year, frame in out.groupby(out.utc_timestamp.dt.year):
        target = OUT/f'year={year}'/f'london_pm25_clean_{year}.parquet'; target.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pandas(frame, preserve_index=False), target, compression='zstd')
        print(year, len(frame), 'station-hours, last', frame.utc_timestamp.max(), flush=True)


def main():
    c = config()
    era5_backcast.main({'2026_11': (2026, [11])} if DRY else {'2026_11-12': (2026, [11, 12]), '2027_01-02': (2027, [1, 2])},
                       ROOT/'data/pipeline/era5_forward_jobs.json', 'era5_forward')
    entries = {} if DRY else pull(c)
    build(c, merged_files(c, entries))


if __name__ == '__main__':
    main()
