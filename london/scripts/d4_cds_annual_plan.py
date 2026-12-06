#!/usr/bin/env python3
"""Create a four-request alternative to the original 48-month CDS plan."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ORIGINAL=ROOT/"results/d4_meteorology/cds_era5_request_plan.csv"
ANNUAL=ROOT/"results/d4_meteorology/cds_era5_annual_request_plan.csv"


def create():
    with ORIGINAL.open(newline="") as f:
        rows=list(csv.DictReader(f))
    template=next(r for r in rows if r["request_id"]=="era5_202101")
    out=[]
    for year in range(2021,2025):
        request=json.loads(template["request_json"])
        request["year"]=[str(year)]
        request["month"]=[f"{m:02d}" for m in range(1,13)]
        request["day"]=[f"{d:02d}" for d in range(1,32)]
        row={k:"" for k in template}
        row.update(request_id=f"era5_{year}_annual",kind="ANNUAL",dataset=template["dataset"],
                   year=str(year),month="",utc_days="365 or 366",request_json=json.dumps(request,separators=(",",":")),
                   target_path=f"data/raw/meteorology/reanalysis/cds_era5_single_levels/annual/era5_{year}.grib",
                   status="PLANNED",note="alternative four-request plan; no transfer before two-sample validation")
        out.append(row)
    if ANNUAL.exists():
        with ANNUAL.open(newline="") as f: prior=list(csv.DictReader(f))
        if len(prior)!=len(out):
            raise ValueError("existing annual plan is incomplete; inspect and remove only the failed empty plan")
        for old,new in zip(prior,out):
            if old["request_json"]!=new["request_json"] or old["target_path"]!=new["target_path"]:
                raise ValueError("existing annual plan differs; refusing overwrite")
        print("EXISTS",ANNUAL)
        return
    with ANNUAL.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(template),lineterminator="\n")
        writer.writeheader();writer.writerows(out)
    print("CREATED",ANNUAL,len(out))


if __name__=="__main__":create()
