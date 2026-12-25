#!/usr/bin/env python3
"""London 2019-2020 backcast dataset (docs/PROTOCOL_V4_BACKCAST.md, amendment 1).

pull:  LAQN station-year CSVs for 2019 and 2020 for the 46 protocol v4 network stations, with the pipeline's own
       fetch (pipeline/laqn.py: same request, validation and raw folder as the 2021+ data). Entries are kept in
       data/pipeline/laqn_backcast.json, never in the main pipeline state.
clean: clean.build (the protocol v4 rules: R and P accepted) on those files and the 2019-2020 ERA5 months, into
       data/processed/cleaned/london_pm25_rp_backcast/.
  cd london/pipeline && PYTHONPATH=../.deps python backcast_data.py pull|clean
"""
import copy
import json
import sys
import time
from datetime import date
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clean  # noqa: E402
from common import ROOT, load_config  # noqa: E402
from laqn import fetch_one, site_species  # noqa: E402

YEARS = (2019, 2020)
ENTRIES = ROOT/'data/pipeline/laqn_backcast.json'
OUT = ROOT/'data/processed/cleaned/london_pm25_rp_backcast'
NETWORK = ROOT/'data/processed/model/protocol_v4/london_v4_fit.json'


def config():
    c = copy.deepcopy(load_config())
    c['stations'] = json.loads(NETWORK.read_text())['stations']
    c['start_year'] = YEARS[0]; c['cleaning']['accepted_qa'] = ['R', 'P']
    return c


def pull():
    c = config(); entries = json.loads(ENTRIES.read_text()) if ENTRIES.exists() else {}
    today = date(2026, 12, 25)
    for site, species in site_species(c).items():
        for year in YEARS:
            key = f'{site}:{year}'
            if key in entries:
                continue
            try:
                entries[key] = fetch_one(site, species, year, c, today)
            except Exception as exc:  # station closed or no data that year
                entries[key] = dict(error=repr(exc))
            ENTRIES.write_text(json.dumps(entries, indent=1)); print(key, entries[key].get('rows_with_value', entries[key].get('error')), flush=True)
            time.sleep(c['laqn']['request_pause_seconds'])


def build():
    c = config(); entries = json.loads(ENTRIES.read_text())
    files = [(k.split(':')[0], int(k.split(':')[1]), e) for k, e in sorted(entries.items()) if 'file' in e]
    clean.latest_laqn = lambda state, config: files
    out, _ = clean.build(c, {})
    assert out.utc_timestamp.max() < clean.pd.Timestamp('2021-01-01', tz='UTC')
    for year, frame in out.groupby(out.utc_timestamp.dt.year):
        target = OUT/f'year={year}'/f'london_pm25_clean_{year}.parquet'; target.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pandas(frame, preserve_index=False), target, compression='zstd')
        print(year, len(frame), 'station-hours; era5 rows', int(frame.era5_available.sum()), flush=True)


if __name__ == '__main__':
    {'pull': pull, 'clean': build}[sys.argv[1]]()
