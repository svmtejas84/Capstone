#!/usr/bin/env python3
"""Protocol v4 dataset: the same cleaning as clean.py, but provisional (P) LAQN values count as valid too.

Why. A deployed forecaster only ever sees provisional data, and LAQN ratifies with a lag of
up to a year, so 2026 (the v4 test year) is about 92% provisional and 2025 about 34%.
Accepting both R and P is the only way to have an untouched test year at all. Every other
rule (plausibility, negatives, Fidas FINE fill, age cap, weather join) is unchanged.
Writes data/processed/cleaned/london_pm25_rp/ and leaves the ratified-only dataset
(protocols v1-v3) untouched. Run: python london/pipeline/clean_rp.py
"""
import copy
import json
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean import build  # noqa: E402
from common import ROOT, load_config, load_state  # noqa: E402

OUT = ROOT/'data/processed/cleaned/london_pm25_rp'


def main():
    config = copy.deepcopy(load_config())
    config['cleaning']['accepted_qa'] = ['R', 'P']
    out, files = build(config, load_state())
    rows = []
    for year, frame in out.groupby(out.utc_timestamp.dt.year):
        target = OUT/f'year={year}'/f'london_pm25_clean_{year}.parquet'
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + '.part')
        pq.write_table(pa.Table.from_pandas(frame, preserve_index=False), tmp, compression='zstd')
        tmp.replace(target)
        rows.append(dict(year=int(year), station_hours=len(frame), pm25_valid=int(frame.pm25_target_valid.sum()),
                         pm25_provisional=int((frame.PM25m_valid & (frame.PM25m_qa == 'P')).sum()),
                         last_hour_utc=str(frame.utc_timestamp.max())))
    manifest = dict(accepted_qa=['R', 'P'], base_config_sha256=config['_sha256'],
                    laqn_files=[e['file'] for _, _, e in files], laqn_sha256=[e['sha256'] for _, _, e in files], years=rows)
    (OUT/'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    print(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
