#!/usr/bin/env python3
"""Derive corrected PM2.5 for hours where LAQN published only uncorrected Fidas output.

Before April 2022, BQ7 and BX2 (Bexley, Fidas 200) published PM2.5 only as
"FINE" = "PM2.5 (not reference equiv.) (by FDAS)". From 2022-04-20 LAQN also
publishes PM25m, which equals FINE / 1.06 to rounding: the UK Fidas 200
Method 11 PM2.5 equivalence correction
(https://www.gov.uk/guidance/uk-standards-for-air-quality-monitoring-instruments).

This script re-checks that relation on every overlap hour per station, then
writes FINE / 1.06 only for hours where PM25m is unobserved, into a separate
flagged file. The integrated views and D1-D4 manifests are not modified.
Using these values in the primary target is a supervisor decision.
"""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parents[1]
INTEGRATED=ROOT/'data/processed/integrated/retrospective_station_hour'
OUT=ROOT/'data/processed/derived/pm25_from_fidas_fine'
REPORT=ROOT/'results/derived_pm25_fidas'
FACTOR=1.06
FIDAS_LABEL='PM2.5 (not reference equiv.) (by FDAS) (ug/m3)'
TOLERANCE=0.15     # ug/m3; LAQN values are published to 0.1
MIN_OVERLAP=2000   # hours of overlap required to trust the relation per station
YEARS=range(2021,2025)


def primary_codes():
    with (ROOT/'results/gate_l0c/station_eligibility_l0c.csv').open(newline='') as f:
        codes=sorted(r['site_code'] for r in csv.DictReader(f) if r['tier_A_plus_B_ratified_coverage_pass']=='YES')
    if len(codes)!=25:
        raise ValueError(f'historical L0C network changed: {len(codes)}')
    return codes


def fidas_fine_codes(codes):
    with (ROOT/'results/historical_acquisition/station_species_inventory.csv').open(newline='') as f:
        return sorted(r['site_code'] for r in csv.DictReader(f)
                      if r['site_code'] in codes and r['source_species_code']=='FINE'
                      and r['source_form_species_label']==FIDAS_LABEL)


def load(codes):
    columns=['source_station_id','utc_timestamp','PM25m_value','PM25m_observed','PM25m_qa',
             'FINE_value','FINE_observed','FINE_qa','FINE_unit']
    frames=[]
    for year in YEARS:
        for path in sorted((INTEGRATED/f'year={year}').glob('*.parquet')):
            frames.append(pq.read_table(path,columns=columns,filters=[('source_station_id','in',codes)]).to_pandas())
    return pd.concat(frames,ignore_index=True)


def main():
    codes=fidas_fine_codes(primary_codes())
    data=load(codes)
    checks,derived=[],[]
    for code,group in data.groupby('source_station_id'):
        both=group[group.PM25m_observed&group.FINE_observed]
        residual=(both.PM25m_value-both.FINE_value/FACTOR).abs()
        within=float((residual<=TOLERANCE).mean()) if len(both) else 0.0
        trusted=len(both)>=MIN_OVERLAP and within>=0.999
        gap=group[~group.PM25m_observed&group.FINE_observed&(group.FINE_qa=='R')]
        checks.append({'station':code,'overlap_hours':int(len(both)),'fraction_within_tolerance':within,
                       'max_abs_residual':float(residual.max()) if len(both) else None,
                       'relation_confirmed':trusted,'fillable_ratified_hours':int(len(gap)) if trusted else 0,
                       'fillable_by_year':(gap.utc_timestamp.dt.year.value_counts().sort_index().to_dict()
                                           if trusted else {})})
        if trusted and len(gap):
            out=pd.DataFrame({'source_station_id':code,'utc_timestamp':gap.utc_timestamp,
                              'PM25_derived_value':(gap.FINE_value/FACTOR).round(1),
                              'PM25_derived_qa':gap.FINE_qa,'source_species':'FINE',
                              'derivation':f'FINE / {FACTOR} (UK Fidas 200 Method 11 PM2.5 correction)'})
            derived.append(out)
    OUT.mkdir(parents=True,exist_ok=True);REPORT.mkdir(parents=True,exist_ok=True)
    result={'status':'DERIVED_CANDIDATE; NOT_IN_INTEGRATED_VIEW; SUPERVISOR_DECISION_REQUIRED',
            'created_utc':datetime.now(timezone.utc).isoformat(),'factor':FACTOR,'tolerance_ug_m3':TOLERANCE,
            'years':list(YEARS),'stations_checked':checks}
    if derived:
        frame=pd.concat(derived,ignore_index=True).sort_values(['source_station_id','utc_timestamp'])
        target=OUT/'pm25_from_fidas_fine_2021_2024.parquet'
        pq.write_table(pa.Table.from_pandas(frame,preserve_index=False),target,compression='zstd')
        result.update(output=str(target.relative_to(ROOT)),rows=int(len(frame)),
                      sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    (REPORT/'derivation_check.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
    for c in checks:print(c)
    print('ROWS',result.get('rows',0),result.get('output',''))


if __name__=='__main__':main()
