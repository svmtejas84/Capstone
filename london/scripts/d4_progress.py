#!/usr/bin/env python3
"""Read-only live view of the D4 ERA5 download, for use while the watcher runs.

It only reads the local ledger, phase file and output folders. It never
contacts Copernicus, submits, downloads or takes the watcher lock, so it is
safe to open and close at any time. Ctrl-C exits.

    PYTHONPATH=london/.deps python london/scripts/d4_progress.py
"""
import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import datetime, timezone

from tqdm import tqdm

from d4_cds_watch import LEDGER, PHASE_FILE, YEARS, snapshot

# Copernicus job state -> short label for the per-year line.
LABEL={'SAVED':'saved','QUEUED':'queued at CDS','RUNNING':'running at CDS','COMPLETED':'ready, downloading',
       'PLANNED':'not yet requested','SUBMITTING':'submitting','FAILED':'FAILED','EXPIRED':'EXPIRED',
       'RESULTS_EXPIRED':'results expired'}


def year_jobs():
    """Per year: (label of the job that is fetching it, hours since it was submitted)."""
    with LEDGER.open(newline='') as handle:
        rows={r['plan_id']:r for r in csv.DictReader(handle)}
    now=datetime.now(timezone.utc)
    result={}
    for year in YEARS:
        annual=rows.get(f'era5_{year}_annual')
        months=[rows.get(f'era5_{year}{m:02d}') for m in range(1,13)]
        if annual and annual['last_observed_status']!='PLANNED':
            job=annual
        else:
            active=[m for m in months if m and m['last_observed_status'] in ('QUEUED','RUNNING','COMPLETED','SUBMITTING')]
            job=active[0] if active else annual
        status=job['last_observed_status'] if job else 'UNKNOWN'
        age=''
        if job and job['submitted_utc'] and status in ('QUEUED','RUNNING','COMPLETED'):
            hours=(now-datetime.fromisoformat(job['submitted_utc'])).total_seconds()/3600
            age=f' for {hours:.1f} h'
        result[year]=LABEL.get(status,status.lower())+age
    return result


def watcher_alive():
    try:
        out=subprocess.run(['pgrep','-f','d4_cds_watch.py'],capture_output=True,text=True).stdout.split()
    except FileNotFoundError:
        return None
    return bool(out)


def phase():
    try:
        content=json.loads(PHASE_FILE.read_text())
    except (OSError,ValueError):
        return 'unknown',''
    when=datetime.fromisoformat(content['utc'])
    ago=(datetime.now(timezone.utc)-when).total_seconds()/60
    return f"{content.get('phase','')} {content.get('detail','')}".strip(),f'{ago:.0f} min ago'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',type=int,default=5,help='seconds between screen refreshes')
    parser.add_argument('--once',action='store_true',help='print one snapshot and exit')
    args=parser.parse_args()
    common={'dynamic_ncols':True,'leave':True,'file':sys.stdout,
            'bar_format':'{desc}: {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt}{postfix}'}
    bars={'raw':tqdm(total=48,desc='Months downloaded ',position=0,unit='mo',**common),
          'processed':tqdm(total=48,desc='Months processed  ',position=1,unit='mo',**common)}
    for i,year in enumerate(YEARS,start=2):
        bars[year]=tqdm(total=12,desc=f'  {year}           ',position=i,unit='mo',**common)
    bars['integrated']=tqdm(total=4,desc='Years integrated  ',position=6,unit='yr',**common)
    status=tqdm(total=0,position=7,bar_format='{desc}',file=sys.stdout,leave=True)
    try:
        while True:
            state=snapshot()
            jobs=year_jobs()
            for key,value in (('raw',state['raw_months']),('processed',state['processed_months']),
                              ('integrated',state['integrated_years'])):
                bars[key].n=value
            for year in YEARS:
                bars[year].n=state['processed_by_year'][year]
                bars[year].set_postfix_str(jobs[year],refresh=False)
            left=48-state['raw_months']
            bars['raw'].set_postfix_str(f"{left} left | {state['saved_raw_bytes']/1048576:.1f} MiB saved",refresh=False)
            if state['active_part_name']:
                bars['processed'].set_postfix_str(
                    f"pulling {state['active_part_name']} {state['active_part_bytes']/1048576:.1f} MiB",refresh=False)
            else:
                bars['processed'].set_postfix_str(f"{48-state['processed_months']} left",refresh=False)
            current,ago=phase()
            alive=watcher_alive()
            alive_text={True:'running',False:'NOT RUNNING',None:'?'}[alive]
            status.set_description_str(
                f"Watcher {alive_text} | last step: {current} ({ago}) | jobs queued={state['queued']} "
                f"running={state['running']} ready={state['completed_pending']} | updated {datetime.now():%H:%M:%S}")
            for bar in bars.values():bar.refresh()
            if args.once:break
            time.sleep(args.refresh)
    except KeyboardInterrupt:
        pass
    finally:
        for bar in list(bars.values())+[status]:bar.close()


if __name__=='__main__':main()
