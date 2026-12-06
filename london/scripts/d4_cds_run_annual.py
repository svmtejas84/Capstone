#!/usr/bin/env python3
"""Resume the bounded four-year CDS acquisition and processing, one year at a time."""
from pathlib import Path

from d4_cds_fetch import fetch
from d4_cds_process import ANNUAL_PLAN, INTEGRATED, process_annual, integrate_year
from d4_cds_audit import audit


def run():
    for year in range(2021,2025):
        target=INTEGRATED/f"year={year}"/f"london_retrospective_d4_{year}.parquet"
        if target.exists():
            print("INTEGRATED_EXISTS",year,target,flush=True)
            continue
        fetch(f"era5_{year}_annual",ANNUAL_PLAN)
        process_annual(year)
        integrate_year(year)
        audit()
    audit()


if __name__=="__main__":run()
