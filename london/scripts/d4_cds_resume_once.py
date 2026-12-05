#!/usr/bin/env python3
"""Run one restartable D4 CDS recovery/processing/submission cycle, then exit.

No sleeping, detached process, tmux, model training or test split is involved.
The official client and ledger enforce existing provider IDs and a three-job cap.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from d4_cds_ledger import ROOT, LEDGER, load_ledger, save_ledger
from d4_cds_recover import authenticated_client, sync, download_completed
from d4_cds_submit import reconcile_annual, submit_one
from d4_cds_process import WEATHER, INTEGRATED, process_annual, process_month, integrate_year
from d4_cds_audit import audit

PHASE_FILE=ROOT/'logs/runs/d4_cds_watch/phase.json'


def phase(name, detail=''):
    """Publish small, nonsecret progress state for the terminal watcher."""
    PHASE_FILE.parent.mkdir(parents=True,exist_ok=True)
    payload={'utc':datetime.now(timezone.utc).isoformat(),'run_id':os.environ.get('D4_WATCH_RUN_ID','manual'),
             'phase':name,'detail':detail}
    temporary=PHASE_FILE.with_suffix('.json.part')
    temporary.write_text(json.dumps(payload,sort_keys=True)+'\n')
    os.replace(temporary,PHASE_FILE)


def source_saved(rows, plan_id):
    return next(r for r in rows if r['plan_id']==plan_id)['last_observed_status']=='SAVED'


def cycle(allow_submit=True):
    phase('authenticate')
    client=authenticated_client()
    phase('sync_provider_jobs')
    rows=sync(client)
    phase('download_completed')
    download_completed(client,rows)
    rows=reconcile_annual(load_ledger())
    save_ledger(rows)

    samples=('sample_20220115','sample_20230715')
    if all(source_saved(rows,x) for x in samples):
        phase('validate_samples')
        from d4_cds_validate import run as validate_samples
        validate_samples()

    for year in range(2021,2025):
        if not source_saved(rows,f'era5_{year}_annual'):continue
        paths=[WEATHER/f'year={year}'/f'month={m:02d}'/f'era5_station_hour_{year}{m:02d}.parquet'
               for m in range(1,13)]
        if any(not p.exists() for p in paths):
            phase('process_annual',str(year))
            process_annual(year)
    for year in range(2021,2025):
        for month in range(1,13):
            plan_id=f'era5_{year}{month:02d}'
            if not source_saved(rows,plan_id):continue
            path=WEATHER/f'year={year}'/f'month={month:02d}'/f'era5_station_hour_{year}{month:02d}.parquet'
            if not path.exists():
                phase('process_month',f'{year}-{month:02d}')
                process_month(year,month)
        integrated=INTEGRATED/f'year={year}'/f'london_retrospective_d4_{year}.parquet'
        months=[WEATHER/f'year={year}'/f'month={m:02d}'/f'era5_station_hour_{year}{m:02d}.parquet'
                for m in range(1,13)]
        if all(p.exists() for p in months) and not integrated.exists():
            phase('integrate_year',str(year))
            integrate_year(year)
    phase('audit')
    audit()

    complete=all((INTEGRATED/f'year={year}'/f'london_retrospective_d4_{year}.parquet').exists()
                 for year in range(2021,2025))
    if complete:
        phase('finalize')
        from d4_cds_finalize import finalize
        finalize()
        phase('complete')
        return
    if not allow_submit:
        phase('no_submit')
        print('NO_NEW_SUBMISSION_REQUESTED')
        return
    rows=load_ledger()
    if any(r['last_observed_status'] in ('FAILED','EXPIRED') for r in rows):
        phase('stopped_failed_job')
        print('FAILED_OR_EXPIRED_CDS_JOB_REQUIRES_REVIEW')
        return
    outstanding=sum(r['last_observed_status'] in ('QUEUED','RUNNING') for r in rows)
    if outstanding>=3:
        phase('queue_full',str(outstanding))
        print('CDS_QUEUE_CAP_REACHED',outstanding)
        return
    if any(r['last_observed_status'] in ('SUBMITTING','UNKNOWN','SUBMITTED_UNKNOWN','COMPLETED') for r in rows):
        phase('stopped_unresolved_job')
        print('UNRESOLVED_CDS_JOB_BLOCKS_NEW_SUBMISSION')
        return
    planned=[r['plan_id'] for r in rows if r['plan_id'].startswith('era5_') and r['last_observed_status']=='PLANNED']
    # Annual jobs first: one queue wait per year instead of twelve.
    next_request=next((p for p in planned if p.endswith('_annual')),None) or next(iter(planned),None)
    if next_request:
        phase('submit_month',next_request)
        submit_one(next_request)
    elif outstanding:
        phase('waiting_for_queue',str(outstanding))
        print('NOTHING_NEW_TO_SUBMIT_WAITING_ON',outstanding)
    else:
        phase('no_planned_month')
        print('NO_PLANNED_MONTH_AVAILABLE')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--no-submit',action='store_true')
    args=parser.parse_args()
    try:
        cycle(allow_submit=not args.no_submit)
    except Exception as exc:
        phase('error',type(exc).__name__)
        print('D4_CYCLE_STOP',type(exc).__name__)
        raise SystemExit(2)
