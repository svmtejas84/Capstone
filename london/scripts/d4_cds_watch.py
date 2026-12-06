#!/usr/bin/env python3
"""Continuously advance the bounded D4 ERA5 acquisition with live tqdm bars.

Run in a Jupyter terminal. Re-running after interruption resumes from the
ledger, provider request IDs and immutable source/processed files. No daemon,
tmux, model training or test access is involved.
"""
import argparse
import csv
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from tqdm import tqdm

from d4_cds_ledger import ROOT, LEDGER
from d4_cds_process import WEATHER, INTEGRATED

REPO=ROOT.parent
WATCH_LOGS=ROOT/'logs/runs/d4_cds_watch'
PHASE_FILE=WATCH_LOGS/'phase.json'
FINAL_MANIFEST=ROOT/'data/processed/candidate_datasets/London-Retrospective-D4-v2/manifest.json'
RAW_ERA5=ROOT/'data/raw/meteorology/reanalysis/cds_era5_single_levels'
YEARS=range(2021,2025)


def snapshot():
    """Read local metadata only; never contact CDS or inspect pollutant values."""
    with LEDGER.open(newline='') as handle:
        rows=list(csv.DictReader(handle))
    by_id={row['plan_id']:row for row in rows}
    raw_months=0
    for year in YEARS:
        annual=by_id.get(f'era5_{year}_annual')
        if annual and annual['last_observed_status']=='SAVED':
            raw_months+=12
        else:
            raw_months+=sum(by_id[f'era5_{year}{month:02d}']['last_observed_status']=='SAVED'
                            for month in range(1,13))
    processed={year:sum((WEATHER/f'year={year}'/f'month={month:02d}'/
                         f'era5_station_hour_{year}{month:02d}.parquet').is_file()
                        for month in range(1,13)) for year in YEARS}
    integrated=sum((INTEGRATED/f'year={year}'/f'london_retrospective_d4_{year}.parquet').is_file()
                   for year in YEARS)
    status=Counter(row['last_observed_status'] for row in rows)
    partials=list(RAW_ERA5.rglob('*.grib.part')) if RAW_ERA5.exists() else []
    active_part=max(partials,key=lambda path:path.stat().st_mtime) if partials else None
    return {'raw_months':raw_months,'processed_by_year':processed,
            'processed_months':sum(processed.values()),'integrated_years':integrated,
            'queued':status['QUEUED'],'running':status['RUNNING'],
            'completed_pending':status['COMPLETED'],'unknown':status['UNKNOWN']+status['SUBMITTED_UNKNOWN']+status['SUBMITTING'],
            'failed':status['FAILED']+status['EXPIRED'],
            'saved_raw_bytes':sum(int(row['bytes'] or 0) for row in rows if row['last_observed_status']=='SAVED'),
            'active_part_name':active_part.name if active_part else '',
            'active_part_bytes':active_part.stat().st_size if active_part else 0}


def phase_for(run_id):
    try:
        content=json.loads(PHASE_FILE.read_text())
        return content if content.get('run_id')==run_id else {}
    except (FileNotFoundError,ValueError,OSError):
        return {}


def set_bar(bar,value):
    if value>bar.n:bar.update(value-bar.n)
    elif value<bar.n:
        bar.n=value
        bar.refresh()


def update_bars(bars,state):
    set_bar(bars['processed'],state['processed_months'])
    set_bar(bars['raw'],state['raw_months'])
    for year in YEARS:set_bar(bars[year],state['processed_by_year'][year])
    set_bar(bars['integrated'],state['integrated_years'])
    bars['raw'].set_postfix_str(
        f"queued={state['queued']} running={state['running']} ready={state['completed_pending']}")
    bars['processed'].set_postfix_str(f"raw={state['saved_raw_bytes']/1048576:.1f} MiB")


def make_bars():
    common={'dynamic_ncols':True,'leave':True,'file':sys.stderr,'mininterval':0.5}
    bars={'processed':tqdm(total=48,desc='Processed months',position=0,**common),
          'raw':tqdm(total=48,desc='Acquired months ',position=1,**common)}
    for index,year in enumerate(YEARS,start=2):
        bars[year]=tqdm(total=12,desc=f'{year} weather    ',position=index,**common)
    bars['integrated']=tqdm(total=4,desc='Integrated years',position=6,**common)
    return bars


def wait_with_progress(seconds,bars,deadline=None):
    bar=tqdm(total=seconds,desc='Next CDS check ',position=7,dynamic_ncols=True,
             leave=False,file=sys.stderr,mininterval=0.5)
    try:
        for _ in range(seconds):
            if deadline and time.monotonic()>=deadline:return
            time.sleep(1)
            bar.update(1)
            update_bars(bars,snapshot())
    finally:
        bar.close()


def run_cycle(bars,run_id,no_submit,max_cycle_seconds):
    WATCH_LOGS.mkdir(parents=True,exist_ok=True)
    log_path=WATCH_LOGS/f'cycle_{run_id}.log'
    cmd=[sys.executable,str(ROOT/'scripts/d4_cds_resume_once.py')]
    if no_submit:cmd.append('--no-submit')
    env=os.environ.copy()
    env['D4_WATCH_RUN_ID']=run_id
    start=time.monotonic()
    with log_path.open('w') as log:
        log.write(f'D4 cycle start {datetime.now(timezone.utc).isoformat()}\n')
        log.flush()
        process=subprocess.Popen(cmd,cwd=REPO,env=env,stdout=log,stderr=subprocess.STDOUT,
                                 start_new_session=True)
        active=tqdm(total=None,desc='Cycle starting',position=7,dynamic_ncols=True,
                    leave=False,file=sys.stderr,mininterval=0.5)
        try:
            while process.poll() is None:
                if time.monotonic()-start>max_cycle_seconds:
                    process.terminate()
                    try:process.wait(timeout=10)
                    except subprocess.TimeoutExpired:process.kill();process.wait()
                    log.write(f'Cycle timed out after {max_cycle_seconds} seconds; provider jobs retained.\n')
                    return 124,log_path,{'phase':'cycle_timeout','detail':'local cycle timeout'}
                phase=phase_for(run_id)
                label=phase.get('phase','starting')
                detail=phase.get('detail','')
                active.set_description_str(f'Cycle: {label} {detail}'[:70])
                state=snapshot()
                if state['active_part_name']:
                    active.set_postfix_str(f"{state['active_part_name']} {state['active_part_bytes']/1048576:.1f} MiB")
                else:
                    active.set_postfix_str(f"queued={state['queued']} running={state['running']}")
                active.update(1)
                update_bars(bars,state)
                time.sleep(1)
        except KeyboardInterrupt:
            if process.poll() is None:process.send_signal(signal.SIGINT)
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.terminate();process.wait(timeout=10)
            raise
        finally:
            active.close()
        return process.returncode,log_path,phase_for(run_id)


def watch(poll_seconds,no_submit,max_hours,max_cycle_minutes,max_errors):
    if poll_seconds<60:raise ValueError('poll interval must be at least 60 seconds')
    if max_cycle_minutes<1 or max_errors<1:raise ValueError('cycle limit and error budget must be positive')
    WATCH_LOGS.mkdir(parents=True,exist_ok=True)
    lock_handle=(WATCH_LOGS/'watch.lock').open('a+')
    try:
        fcntl.flock(lock_handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        lock_handle.close()
        print('A D4 watcher is already running; this invocation will not submit requests.',file=sys.stderr)
        return 2
    bars=make_bars()
    deadline=time.monotonic()+max_hours*3600 if max_hours else None
    errors=0
    try:
        update_bars(bars,snapshot())
        while True:
            if deadline and time.monotonic()>=deadline:
                tqdm.write('D4 watch time limit reached; ledger and downloaded files are preserved.')
                return 0
            run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+f'_{os.getpid()}'
            code,log_path,phase=run_cycle(bars,run_id,no_submit,max_cycle_minutes*60)
            state=snapshot()
            update_bars(bars,state)
            if code==0:errors=0
            else:
                errors+=1
                tqdm.write(f'D4 cycle failed ({phase.get("detail") or "see log"}); log: {log_path}')
            if FINAL_MANIFEST.is_file() and state['processed_months']==48 and state['integrated_years']==4:
                tqdm.write(f'D4 complete. Final manifest: {FINAL_MANIFEST}')
                return 0
            if state['failed'] or state['unknown'] or phase.get('phase') in ('stopped_failed_job','stopped_unresolved_job','no_planned_month'):
                tqdm.write(f'D4 stopped for job review; saved ledger: {LEDGER}; cycle log: {log_path}')
                return 2
            if errors>=max_errors:
                tqdm.write(f'D4 stopped after {errors} consecutive cycle errors; saved ledger: {LEDGER}')
                return 2
            delay=min(poll_seconds*(2**max(errors-1,0)),900)
            wait_with_progress(delay,bars,deadline)
    except KeyboardInterrupt:
        tqdm.write(f'D4 watch interrupted; rerun the same command to resume from {LEDGER}.')
        return 130
    finally:
        for bar in bars.values():bar.close()
        fcntl.flock(lock_handle,fcntl.LOCK_UN)
        lock_handle.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--poll-seconds',type=int,default=300,help='CDS status interval (minimum 60; default 300)')
    parser.add_argument('--no-submit',action='store_true',help='recover and process only')
    parser.add_argument('--max-hours',type=float,default=0,help='optional run time limit; 0 keeps running until completion')
    parser.add_argument('--max-cycle-minutes',type=int,default=60,help='local cycle timeout (default 60)')
    parser.add_argument('--max-errors',type=int,default=3,help='stop after this many consecutive cycle errors')
    args=parser.parse_args()
    raise SystemExit(watch(args.poll_seconds,args.no_submit,args.max_hours,args.max_cycle_minutes,args.max_errors))
