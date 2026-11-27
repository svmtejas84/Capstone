#!/usr/bin/env python3
"""Write a versioned manifest only after all four D4 yearly views are verified."""
import csv
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parents[1]
LEDGER=ROOT/"results/d4_meteorology/cds_request_ledger.csv"
MONTHLY_PLAN=ROOT/"results/d4_meteorology/cds_era5_request_plan.csv"
ANNUAL_PLAN=ROOT/"results/d4_meteorology/cds_era5_annual_request_plan.csv"
OUT=ROOT/"data/processed/candidate_datasets/London-Retrospective-D4-v2/manifest.json"


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):h.update(chunk)
    return h.hexdigest()


def describe(path):
    return {"path":str(path.relative_to(ROOT)),"bytes":path.stat().st_size,"sha256":sha(path)}


def missing_source_months(by_id, years=range(2021,2025)):
    missing=[]
    for year in years:
        annual=by_id.get(f'era5_{year}_annual')
        for month in range(1,13):
            monthly=by_id.get(f'era5_{year}{month:02d}')
            if not (monthly and monthly['last_observed_status']=='SAVED') and not (
                    annual and annual['last_observed_status']=='SAVED'):
                missing.append(f'{year}-{month:02d}')
    return missing


def finalize():
    with LEDGER.open(newline="") as f: rows=list(csv.DictReader(f))
    by_id={r['plan_id']:r for r in rows}
    missing=missing_source_months(by_id)
    if missing:raise RuntimeError('missing validated source coverage: '+', '.join(missing[:5]))
    sources=[];processed=[];integrated=[];old=[]
    for r in rows:
        if r['last_observed_status']!='SAVED':continue
        source=ROOT/r['destination']
        if sha(source)!=r['sha256']:raise ValueError('source hash mismatch '+r['plan_id'])
        sources.append(describe(source))
    for year in range(2021,2025):
        for month in range(1,13):
            path=ROOT/f"data/processed/meteorology/reanalysis/cds_era5_single_levels/year={year}/month={month:02d}/era5_station_hour_{year}{month:02d}.parquet"
            if not path.exists():raise RuntimeError("missing processed weather "+str(path))
            processed.append(describe(path))
        path=ROOT/f"data/processed/integrated/retrospective_station_hour_d4/year={year}/london_retrospective_d4_{year}.parquet"
        prior=ROOT/f"data/processed/integrated/retrospective_station_hour/year={year}/london_retrospective_{year}.parquet"
        if not path.exists():raise RuntimeError("missing integrated year "+str(year))
        if pq.ParquetFile(path).metadata.num_rows!=pq.ParquetFile(prior).metadata.num_rows:
            raise ValueError("integrated row count differs from D1-D3 v1")
        integrated.append({**describe(path),"rows":pq.ParquetFile(path).metadata.num_rows})
        old.append(describe(prior))
    scripts=[ROOT/"scripts"/x for x in ("d4_cds_fetch.py","d4_cds_validate.py","d4_cds_process.py",
                                      "d4_cds_audit.py","d4_cds_finalize.py","d4_cds_recover.py",
                                      "d4_cds_submit.py","d4_cds_resume_once.py")]
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT.parent,text=True).strip()
    payload={"dataset_id":"London-Retrospective-D4-v2","created_utc":datetime.now(timezone.utc).isoformat(),
             "processing_repository_commit":commit,
             "information_policy":"retrospective ERA5 valid-time alignment; not operational or issue-time available",
             "station_identity_policy":"source site code retained; provisional coordinate location identifier from D1-D3 v1",
             "observation_quality_policy":"PM25 and all pollutant R/P/negative values and masks copied unchanged from D1-D3 v1",
             "feature_registry_version":"D4 source-specific weather extension; no model feature registry frozen",
             "weather_unit_policy":"native ecCodes K, Pa, m, m/s; derived RH %, wind speed m/s, wind-from degrees, precipitation mm",
             "precipitation_interval":"hour ending at source valid UTC; 00 UTC may begin on prior date",
             "spatial_mapping":"bilinear native 0.25-degree ERA5 grid; no extrapolation",
             "source_request_manifests":[describe(p) for p in (LEDGER,MONTHLY_PLAN,ANNUAL_PLAN)],
             "raw_sources":sources,
             "prior_integrated_v1":old,"processed_weather":processed,"integrated_v2":integrated,
             "processing_scripts":[describe(p) for p in scripts]}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    tmp=OUT.with_suffix(".json.part")
    tmp.write_text(json.dumps(payload,indent=2)+"\n")
    tmp.replace(OUT)
    print("FINALIZED",len(sources),len(processed),len(integrated),OUT,sha(OUT))


if __name__=="__main__":finalize()
