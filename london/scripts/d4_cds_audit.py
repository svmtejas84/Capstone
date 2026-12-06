#!/usr/bin/env python3
"""Verify D4 ERA5 source/processed hashes and compute 25-code mask coverage."""
import csv
import calendar
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/"results/d4_meteorology"
PLAN=RESULTS/"cds_era5_request_plan.csv"
ANNUAL_PLAN=RESULTS/"cds_era5_annual_request_plan.csv"
WEATHER=ROOT/"data/processed/meteorology/reanalysis/cds_era5_single_levels"
INTEGRATED=ROOT/"data/processed/integrated/retrospective_station_hour_d4"
FIELDS=["u10_m_s","v10_m_s","wind_speed_m_s","wind_from_degrees","temperature_2m_k",
        "dewpoint_2m_k","relative_humidity_pct","surface_pressure_pa","precipitation_1h_mm"]


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda:f.read(1048576),b""): h.update(part)
    return h.hexdigest()


def longest_false_run(values):
    longest=current=0
    for value in values:
        current=0 if value else current+1
        longest=max(longest,current)
    return longest


def primary_codes():
    with (ROOT/"results/gate_l0c/station_eligibility_l0c.csv").open(newline="") as f:
        rows=list(csv.DictReader(f))
    codes={r["site_code"] for r in rows if r["tier_A_plus_B_ratified_coverage_pass"]=="YES"}
    if len(codes)!=25:
        raise ValueError(f"historical L0C network changed: {len(codes)}")
    return codes


def audit():
    plan=[]
    for manifest in [PLAN,ANNUAL_PLAN]:
        if manifest.exists():
            with manifest.open(newline="") as f: plan.extend(csv.DictReader(f))
    rows=[]
    for row in plan:
        if row["status"] not in ("SAVED","CACHED"): continue
        path=ROOT/row["target_path"]
        digest=sha(path)
        if digest!=row["sha256"] or path.stat().st_size!=int(row["bytes"]):
            raise ValueError(f"source manifest mismatch: {row['request_id']}")
        rows.append({"kind":"raw","year":row["year"],"month":row["month"],"relative_path":row["target_path"],
                     "bytes":path.stat().st_size,"sha256":digest,"source_request_id":row["request_id"]})
    for year in range(2021,2025):
        for month in range(1,13):
            path=WEATHER/f"year={year}"/f"month={month:02d}"/f"era5_station_hour_{year}{month:02d}.parquet"
            if path.exists():
                rows.append({"kind":"processed_weather","year":year,"month":month,"relative_path":str(path.relative_to(ROOT)),
                             "bytes":path.stat().st_size,"sha256":sha(path),"source_request_id":f"era5_{year}{month:02d}"})
        path=INTEGRATED/f"year={year}"/f"london_retrospective_d4_{year}.parquet"
        if path.exists():
            rows.append({"kind":"integrated_v2","year":year,"month":"","relative_path":str(path.relative_to(ROOT)),
                         "bytes":path.stat().st_size,"sha256":sha(path),"source_request_id":"D1-D3 v1 + CDS ERA5"})
    pd.DataFrame(rows).to_csv(RESULTS/"d4_file_manifest.csv",index=False)
    monthly=[]
    for year in range(2021,2025):
        for month in range(1,13):
            path=WEATHER/f"year={year}"/f"month={month:02d}"/f"era5_station_hour_{year}{month:02d}.parquet"
            if not path.exists():continue
            cols=['source_station_id','utc_timestamp','cds_era5_available','cds_era5_source_valid_utc',
                  'cds_era5_operational_issue_utc','cds_era5_precipitation_interval_start_utc']+['cds_era5_'+x for x in FIELDS]
            df=pq.ParquetFile(path).read(columns=cols).to_pandas()
            hours=calendar.monthrange(year,month)[1]*24
            if len(df)!=158*hours or df.duplicated(['source_station_id','utc_timestamp']).any():
                raise ValueError('processed ERA5 month has incomplete or duplicate station-hour keys')
            if df.source_station_id.nunique()!=158 or df.utc_timestamp.nunique()!=hours:
                raise ValueError('processed ERA5 month has wrong station or UTC-hour count')
            if not df.cds_era5_source_valid_utc.equals(df.utc_timestamp):
                raise ValueError('source valid UTC and station-hour key differ')
            if not df.cds_era5_operational_issue_utc.isna().all():
                raise ValueError('retrospective ERA5 was assigned a false operational issue time')
            if not (df.cds_era5_precipitation_interval_start_utc==df.utc_timestamp-pd.Timedelta(hours=1)).all():
                raise ValueError('precipitation interval is not the prior hour')
            row={'year':year,'month':month,'station_codes':158,'utc_hours':hours,'station_hours':len(df),
                 'weather_available_station_hours':int(df.cds_era5_available.fillna(False).sum()),
                 'first_utc':df.utc_timestamp.min().isoformat(),'last_utc':df.utc_timestamp.max().isoformat(),
                 'relative_path':str(path.relative_to(ROOT)),'sha256':sha(path),
                 'information_class':'RETROSPECTIVE_ONLY'}
            for field in FIELDS:
                row[field+'_nonmissing']=int(df['cds_era5_'+field].notna().sum())
            monthly.append(row)
    if monthly:
        pd.DataFrame(monthly).to_csv(RESULTS/'d4_monthly_weather_coverage.csv',index=False)
    codes=primary_codes(); coverage=[]
    for year in range(2021,2025):
        path=INTEGRATED/f"year={year}"/f"london_retrospective_d4_{year}.parquet"
        if not path.exists(): continue
        cols=["source_station_id","utc_timestamp","PM25m_observed","PM25m_qa","cds_era5_available"]+["cds_era5_"+x for x in FIELDS]
        table=pq.read_table(path,columns=cols)
        df=table.to_pandas()
        df=df[df.source_station_id.isin(codes)].copy()
        hours=8784 if year%4==0 else 8760
        if len(df)!=25*hours or df.duplicated(["source_station_id","utc_timestamp"]).any():
            raise ValueError("25-code station/hour grid incomplete or duplicated")
        weather=df["cds_era5_available"].fillna(False)
        pm=df["PM25m_observed"].fillna(False)
        rat=pm & df["PM25m_qa"].eq("R")
        row={"year":year,"station_codes":25,"potential_site_hours":len(df),
             "pm25_observed_site_hours":int(pm.sum()),"pm25_ratified_site_hours":int(rat.sum()),
             "era5_weather_site_hours":int(weather.sum()),"pm25_and_era5_site_hours":int((pm&weather).sum()),
             "ratified_pm25_and_era5_site_hours":int((rat&weather).sum()),
             "era5_source_type":"retrospective reanalysis; no forecast-origin availability established",
             "filter_rule":"L0C 25 source codes, observed mask and PM25 QA=R; no imputation"}
        for field in FIELDS:
            col="cds_era5_"+field
            row[field+"_site_hours"]=int(df[col].notna().sum())
        # Network-level zero-weather intervals and worst per-site outages.
        net=weather.groupby(df.utc_timestamp).any().sort_index()
        row["longest_network_weather_gap_hours"]=longest_false_run(net.to_numpy())
        row["longest_site_weather_gap_hours"]=max(longest_false_run(x["cds_era5_available"].fillna(False).to_numpy())
                                                 for _,x in df.sort_values("utc_timestamp").groupby("source_station_id"))
        coverage.append(row)
    if coverage:
        pd.DataFrame(coverage).to_csv(RESULTS/"d4_25_station_coverage.csv",index=False)
    print("HASHED",len(rows),"files; WEATHER_MONTHS",len(monthly),"COVERAGE_YEARS",len(coverage))


if __name__=="__main__": audit()
