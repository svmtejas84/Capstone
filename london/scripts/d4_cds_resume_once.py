#!/usr/bin/env python3
"""Run one restartable D4 CDS recovery/processing/submission cycle, then exit.

No sleeping, detached process, tmux, model training or test split is involved.
The official client and ledger enforce existing provider IDs and a three-job cap.
"""
import csv
from pathlib import Path

from d4_cds_ledger import ROOT, LEDGER, load_ledger, save_ledger
from d4_cds_recover import authenticated_client, sync, download_completed
from d4_cds_submit import reconcile_2021, submit_one
from d4_cds_process import WEATHER, INTEGRATED, process_annual, process_month, integrate_year
from d4_cds_audit import audit


def source_saved(rows, plan_id):
    return next(r for r in rows if r['plan_id']==plan_id)['last_observed_status']=='SAVED'


def cycle(allow_submit=True):
    client=authenticated_client()
    rows=sync(client)
    download_completed(client,rows)
    rows=reconcile_2021(load_ledger())
    save_ledger(rows)

    samples=('sample_20220115','sample_20230715')
    if all(source_saved(rows,x) for x in samples):
        from d4_cds_validate import run as validate_samples
        validate_samples()

    if source_saved(rows,'era5_2021_annual'):
        paths=[WEATHER/f'year=2021'/f'month={m:02d}'/f'era5_station_hour_2021{m:02d}.parquet'
               for m in range(1,13)]
        if any(not p.exists() for p in paths):process_annual(2021)
    for year in range(2021,2025):
        for month in range(1,13):
            plan_id=f'era5_{year}{month:02d}'
            if not source_saved(rows,plan_id):continue
            path=WEATHER/f'year={year}'/f'month={month:02d}'/f'era5_station_hour_{year}{month:02d}.parquet'
            if not path.exists():process_month(year,month)
        integrated=INTEGRATED/f'year={year}'/f'london_retrospective_d4_{year}.parquet'
        months=[WEATHER/f'year={year}'/f'month={m:02d}'/f'era5_station_hour_{year}{m:02d}.parquet'
                for m in range(1,13)]
        if all(p.exists() for p in months) and not integrated.exists():integrate_year(year)
    audit()

    complete=all((INTEGRATED/f'year={year}'/f'london_retrospective_d4_{year}.parquet').exists()
                 for year in range(2021,2025))
    if complete:
        from d4_cds_finalize import finalize
        finalize()
        return
    if not allow_submit:
        print('NO_NEW_SUBMISSION_REQUESTED')
        return
    rows=load_ledger()
    outstanding=sum(r['last_observed_status'] in ('QUEUED','RUNNING') for r in rows)
    if outstanding>=3:
        print('CDS_QUEUE_CAP_REACHED',outstanding)
        return
    if any(r['last_observed_status'] in ('UNKNOWN','SUBMITTED_UNKNOWN','COMPLETED') for r in rows):
        print('UNRESOLVED_CDS_JOB_BLOCKS_NEW_SUBMISSION')
        return
    next_month=next((r['plan_id'] for r in rows if r['plan_id'].startswith('era5_') and
                     not r['plan_id'].endswith('_annual') and r['last_observed_status']=='PLANNED'),None)
    if next_month:
        submit_one(next_month)
    else:
        print('NO_PLANNED_MONTH_AVAILABLE')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--no-submit',action='store_true')
    args=parser.parse_args()
    cycle(allow_submit=not args.no_submit)
